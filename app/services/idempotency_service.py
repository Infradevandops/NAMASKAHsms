"""Idempotency service for purchase and payment operations.

Workstream E: Idempotency and duplicate-request protection
- Prevents duplicate provider purchases and wallet debits
- Stores request identity and outcome durably
- Rejects reuse with materially different parameters
"""

import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.cache import get_redis
from app.core.logging import get_logger
from app.models.transaction import PaymentLog
from app.models.verification import Verification

logger = get_logger(__name__)


class IdempotencyService:
    """Manage idempotent operations for purchases and payments."""

    CACHE_TTL = 86400  # 24 hours
    DB_RETENTION_DAYS = 90

    @staticmethod
    def _make_cache_key(user_id: str, idempotency_key: str) -> str:
        """Generate cache key for idempotency lookup."""
        return f"idempotency:{user_id}:{idempotency_key}"

    @staticmethod
    def _make_db_key(user_id: str, idempotency_key: str) -> str:
        """Generate database lookup key."""
        return f"{user_id}:{idempotency_key}"

    @staticmethod
    async def check_verification_idempotency(
        user_id: str, idempotency_key: str, db: Session
    ) -> Optional[Dict[str, Any]]:
        """Check if verification purchase already processed.

        Returns cached/DB response if found, None if new request.
        """
        if not idempotency_key:
            return None

        # Fast path: Redis cache
        try:
            redis = get_redis()
            cache_key = IdempotencyService._make_cache_key(user_id, idempotency_key)
            cached = redis.get(cache_key)
            if cached:
                logger.info(f"Idempotency cache hit: {idempotency_key}")
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Redis idempotency check failed: {e}")

        # Slow path: Database
        try:
            existing = (
                db.query(Verification)
                .filter(
                    Verification.user_id == user_id,
                    Verification.idempotency_key == idempotency_key,
                )
                .first()
            )
            if existing:
                logger.info(f"Idempotency DB hit: {idempotency_key}")
                response = {
                    "success": True,
                    "verification_id": str(existing.id),
                    "phone_number": existing.phone_number,
                    "service": existing.service_name,
                    "country": existing.country,
                    "cost": existing.cost,
                    "status": existing.status,
                    "activation_id": existing.activation_id,
                    "demo_mode": False,
                    "duplicate": True,
                }
                # Populate cache for next request
                try:
                    redis = get_redis()
                    cache_key = IdempotencyService._make_cache_key(user_id, idempotency_key)
                    redis.setex(cache_key, IdempotencyService.CACHE_TTL, json.dumps(response))
                except Exception:
                    pass
                return response
        except Exception as e:
            logger.warning(f"Database idempotency check failed: {e}")

        return None

    @staticmethod
    async def check_payment_idempotency(user_id: str, idempotency_key: str, db: Session) -> Optional[Dict[str, Any]]:
        """Check if payment already processed.

        Returns cached/DB response if found, None if new request.
        """
        if not idempotency_key:
            return None

        # Fast path: Redis cache
        try:
            redis = get_redis()
            cache_key = f"payment_idempotency:{user_id}:{idempotency_key}"
            cached = redis.get(cache_key)
            if cached:
                logger.info(f"Payment idempotency cache hit: {idempotency_key}")
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Redis payment idempotency check failed: {e}")

        # Slow path: Database
        try:
            existing = (
                db.query(PaymentLog)
                .filter(
                    PaymentLog.user_id == user_id,
                    PaymentLog.idempotency_key == idempotency_key,
                )
                .first()
            )
            if existing and existing.state == "completed":
                logger.info(f"Payment idempotency DB hit: {idempotency_key}")
                response = {
                    "payment_id": existing.reference,
                    "authorization_url": "",
                    "access_code": "",
                    "reference": existing.reference,
                    "cached": True,
                }
                # Populate cache for next request
                try:
                    redis = get_redis()
                    cache_key = f"payment_idempotency:{user_id}:{idempotency_key}"
                    redis.setex(cache_key, IdempotencyService.CACHE_TTL, json.dumps(response))
                except Exception:
                    pass
                return response
        except Exception as e:
            logger.warning(f"Database payment idempotency check failed: {e}")

        return None

    @staticmethod
    async def validate_idempotency_parameters(
        user_id: str,
        idempotency_key: str,
        current_params: Dict[str, Any],
        db: Session,
    ) -> tuple[bool, Optional[str]]:
        """Validate that reused idempotency key has same parameters.

        Returns (valid, error_message)
        """
        if not idempotency_key:
            return True, None

        try:
            existing = (
                db.query(Verification)
                .filter(
                    Verification.user_id == user_id,
                    Verification.idempotency_key == idempotency_key,
                )
                .first()
            )
            if not existing:
                return True, None

            # Check material parameters match
            material_params = {"service_name", "country", "capability"}
            for param in material_params:
                existing_val = getattr(existing, param, None)
                current_val = current_params.get(param)
                if existing_val != current_val:
                    logger.warning(
                        f"Idempotency parameter mismatch: {param} " f"(existing={existing_val}, current={current_val})"
                    )
                    return False, f"Idempotency key reused with different {param}"

            return True, None
        except Exception as e:
            logger.error(f"Idempotency parameter validation failed: {e}")
            return False, "Idempotency validation error"

    @staticmethod
    async def store_verification_outcome(
        user_id: str,
        idempotency_key: str,
        verification_id: str,
        outcome: Dict[str, Any],
        db: Session,
    ) -> bool:
        """Store verification outcome for idempotency.

        Called after successful purchase to cache the response.
        """
        if not idempotency_key:
            return True

        try:
            # Cache in Redis
            redis = get_redis()
            cache_key = IdempotencyService._make_cache_key(user_id, idempotency_key)
            redis.setex(cache_key, IdempotencyService.CACHE_TTL, json.dumps(outcome))
            logger.info(f"Stored verification outcome in cache: {idempotency_key}")
            return True
        except Exception as e:
            logger.warning(f"Failed to store verification outcome: {e}")
            return False

    @staticmethod
    async def store_payment_outcome(
        user_id: str,
        idempotency_key: str,
        reference: str,
        outcome: Dict[str, Any],
        db: Session,
    ) -> bool:
        """Store payment outcome for idempotency.

        Called after successful payment to cache the response.
        """
        if not idempotency_key:
            return True

        try:
            # Cache in Redis
            redis = get_redis()
            cache_key = f"payment_idempotency:{user_id}:{idempotency_key}"
            redis.setex(cache_key, IdempotencyService.CACHE_TTL, json.dumps(outcome))
            logger.info(f"Stored payment outcome in cache: {idempotency_key}")
            return True
        except Exception as e:
            logger.warning(f"Failed to store payment outcome: {e}")
            return False

    @staticmethod
    async def cleanup_expired_idempotency_keys(db: Session) -> int:
        """Clean up expired idempotency keys from database.

        Called by background worker. Returns count of deleted records.
        """
        try:
            from datetime import timedelta

            cutoff = datetime.now(timezone.utc) - timedelta(days=IdempotencyService.DB_RETENTION_DAYS)

            # Delete old verifications with idempotency keys
            deleted_verifications = (
                db.query(Verification)
                .filter(
                    Verification.idempotency_key.isnot(None),
                    Verification.created_at < cutoff,
                )
                .delete()
            )

            # Delete old payment logs with idempotency keys
            deleted_payments = (
                db.query(PaymentLog)
                .filter(
                    PaymentLog.idempotency_key.isnot(None),
                    PaymentLog.created_at < cutoff,
                )
                .delete()
            )

            db.commit()
            total = deleted_verifications + deleted_payments
            logger.info(f"Cleaned up {total} expired idempotency records")
            return total
        except Exception as e:
            logger.error(f"Idempotency cleanup failed: {e}")
            db.rollback()
            return 0
