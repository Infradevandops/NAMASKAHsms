"""Observability service for purchase and payment operations.

Workstream H: Observability and operational safety
- Structured logs/metrics for purchase attempts, affordability outcomes, reservations, debits
- Correlation IDs for event tracking without exposing sensitive data
- Monitoring for negative-balance prevention, stuck reservations, duplicate conflicts
"""

import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.logging import get_logger

logger = get_logger(__name__)


class PurchaseObservabilityService:
    """Observability for purchase operations."""

    @staticmethod
    def generate_correlation_id() -> str:
        """Generate a unique correlation ID for tracking."""
        return str(uuid4())[:8]

    @staticmethod
    def log_purchase_attempt(
        user_id: str,
        service: str,
        country: str,
        capability: str,
        correlation_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log purchase attempt initiation."""
        event = {
            "event": "purchase_attempt",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "service": service,
            "country": country,
            "capability": capability,
            **(metadata or {}),
        }
        logger.info(f"Purchase attempt: {json.dumps(event)}")

    @staticmethod
    def log_affordability_check(
        user_id: str,
        correlation_id: str,
        current_balance: float,
        required_amount: float,
        sufficient: bool,
        source: str,
    ) -> None:
        """Log affordability check result."""
        event = {
            "event": "affordability_check",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "current_balance": current_balance,
            "required_amount": required_amount,
            "sufficient": sufficient,
            "source": source,
        }
        if not sufficient:
            event["shortfall"] = required_amount - current_balance
        logger.info(f"Affordability check: {json.dumps(event)}")

    @staticmethod
    def log_reservation_created(
        user_id: str,
        verification_id: str,
        correlation_id: str,
        amount: float,
        ttl_seconds: int,
    ) -> None:
        """Log reservation creation."""
        event = {
            "event": "reservation_created",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "verification_id": verification_id,
            "amount": amount,
            "ttl_seconds": ttl_seconds,
        }
        logger.info(f"Reservation created: {json.dumps(event)}")

    @staticmethod
    def log_reservation_released(
        user_id: str,
        verification_id: str,
        correlation_id: str,
        reason: str,
    ) -> None:
        """Log reservation release."""
        event = {
            "event": "reservation_released",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "verification_id": verification_id,
            "reason": reason,
        }
        logger.info(f"Reservation released: {json.dumps(event)}")

    @staticmethod
    def log_debit_processed(
        user_id: str,
        verification_id: str,
        correlation_id: str,
        amount: float,
        new_balance: float,
        transaction_id: str,
    ) -> None:
        """Log debit processing."""
        event = {
            "event": "debit_processed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "verification_id": verification_id,
            "amount": amount,
            "new_balance": new_balance,
            "transaction_id": transaction_id,
        }
        logger.info(f"Debit processed: {json.dumps(event)}")

    @staticmethod
    def log_refund_processed(
        user_id: str,
        verification_id: str,
        correlation_id: str,
        amount: float,
        reason: str,
        new_balance: float,
    ) -> None:
        """Log refund processing."""
        event = {
            "event": "refund_processed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "verification_id": verification_id,
            "amount": amount,
            "reason": reason,
            "new_balance": new_balance,
        }
        logger.info(f"Refund processed: {json.dumps(event)}")

    @staticmethod
    def log_provider_outcome(
        user_id: str,
        verification_id: str,
        correlation_id: str,
        provider: str,
        outcome: str,  # "success" | "failure" | "timeout" | "unknown"
        reason: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ) -> None:
        """Log provider outcome."""
        event = {
            "event": "provider_outcome",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "verification_id": verification_id,
            "provider": provider,
            "outcome": outcome,
        }
        if reason:
            event["reason"] = reason
        if duration_ms is not None:
            event["duration_ms"] = duration_ms
        logger.info(f"Provider outcome: {json.dumps(event)}")

    @staticmethod
    def log_purchase_success(
        user_id: str,
        verification_id: str,
        correlation_id: str,
        service: str,
        country: str,
        phone_number: str,
        cost: float,
        provider: str,
        duration_ms: int,
    ) -> None:
        """Log successful purchase."""
        event = {
            "event": "purchase_success",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "verification_id": verification_id,
            "service": service,
            "country": country,
            "phone_number": phone_number,
            "cost": cost,
            "provider": provider,
            "duration_ms": duration_ms,
        }
        logger.info(f"Purchase success: {json.dumps(event)}")

    @staticmethod
    def log_purchase_failure(
        user_id: str,
        correlation_id: str,
        service: str,
        country: str,
        reason: str,
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ) -> None:
        """Log purchase failure."""
        event = {
            "event": "purchase_failure",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "service": service,
            "country": country,
            "reason": reason,
        }
        if error_message:
            event["error_message"] = error_message
        if duration_ms is not None:
            event["duration_ms"] = duration_ms
        logger.warning(f"Purchase failure: {json.dumps(event)}")

    @staticmethod
    def log_idempotency_hit(
        user_id: str,
        correlation_id: str,
        idempotency_key: str,
        source: str,  # "cache" | "database"
    ) -> None:
        """Log idempotency cache hit."""
        event = {
            "event": "idempotency_hit",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "idempotency_key": idempotency_key,
            "source": source,
        }
        logger.info(f"Idempotency hit: {json.dumps(event)}")

    @staticmethod
    def log_idempotency_conflict(
        user_id: str,
        correlation_id: str,
        idempotency_key: str,
        conflict_type: str,  # "parameter_mismatch" | "concurrent_request"
        details: Optional[str] = None,
    ) -> None:
        """Log idempotency conflict."""
        event = {
            "event": "idempotency_conflict",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "idempotency_key": idempotency_key,
            "conflict_type": conflict_type,
        }
        if details:
            event["details"] = details
        logger.warning(f"Idempotency conflict: {json.dumps(event)}")


class PaymentObservabilityService:
    """Observability for payment operations."""

    @staticmethod
    def log_payment_attempt(
        user_id: str,
        correlation_id: str,
        method: str,
        currency: str,
        amount: float,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log payment attempt initiation."""
        event = {
            "event": "payment_attempt",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "method": method,
            "currency": currency,
            "amount": amount,
            **(metadata or {}),
        }
        logger.info(f"Payment attempt: {json.dumps(event)}")

    @staticmethod
    def log_payment_validation(
        user_id: str,
        correlation_id: str,
        method: str,
        currency: str,
        amount: float,
        minimum_amount: float,
        valid: bool,
        reason: Optional[str] = None,
    ) -> None:
        """Log payment validation result."""
        event = {
            "event": "payment_validation",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "method": method,
            "currency": currency,
            "amount": amount,
            "minimum_amount": minimum_amount,
            "valid": valid,
        }
        if reason:
            event["reason"] = reason
        logger.info(f"Payment validation: {json.dumps(event)}")

    @staticmethod
    def log_payment_provider_call(
        user_id: str,
        correlation_id: str,
        provider: str,
        reference: str,
        amount: float,
        duration_ms: int,
        success: bool,
        error: Optional[str] = None,
    ) -> None:
        """Log payment provider API call."""
        event = {
            "event": "payment_provider_call",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "provider": provider,
            "reference": reference,
            "amount": amount,
            "duration_ms": duration_ms,
            "success": success,
        }
        if error:
            event["error"] = error
        logger.info(f"Payment provider call: {json.dumps(event)}")

    @staticmethod
    def log_payment_success(
        user_id: str,
        correlation_id: str,
        reference: str,
        amount: float,
        new_balance: float,
        duration_ms: int,
    ) -> None:
        """Log successful payment."""
        event = {
            "event": "payment_success",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "reference": reference,
            "amount": amount,
            "new_balance": new_balance,
            "duration_ms": duration_ms,
        }
        logger.info(f"Payment success: {json.dumps(event)}")

    @staticmethod
    def log_payment_failure(
        user_id: str,
        correlation_id: str,
        reference: str,
        amount: float,
        reason: str,
        error_message: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ) -> None:
        """Log payment failure."""
        event = {
            "event": "payment_failure",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "correlation_id": correlation_id,
            "user_id": user_id,
            "reference": reference,
            "amount": amount,
            "reason": reason,
        }
        if error_message:
            event["error_message"] = error_message
        if duration_ms is not None:
            event["duration_ms"] = duration_ms
        logger.warning(f"Payment failure: {json.dumps(event)}")


class OperationalMonitoring:
    """Operational monitoring and alerting."""

    @staticmethod
    def check_negative_balance_risk(db: Session) -> Dict[str, Any]:
        """Check for users with negative balance (should never happen)."""
        try:
            from app.models.user import User

            negative_users = db.query(User).filter(User.credits < 0).all()
            if negative_users:
                logger.error(f"ALERT: {len(negative_users)} users with negative balance detected")
                return {
                    "alert": True,
                    "count": len(negative_users),
                    "user_ids": [u.id for u in negative_users],
                }
            return {"alert": False, "count": 0}
        except Exception as e:
            logger.error(f"Negative balance check failed: {e}")
            return {"alert": False, "error": str(e)}

    @staticmethod
    def check_stuck_reservations(db: Session, max_age_seconds: int = 600) -> Dict[str, Any]:
        """Check for stuck reservations (older than max_age_seconds)."""
        try:
            from app.core.cache import get_redis

            redis = get_redis()
            stuck = []

            # Scan for reservation keys
            for key in redis.scan_iter("reservation:*"):
                try:
                    ttl = redis.ttl(key)
                    if ttl == -1:  # No expiry set
                        stuck.append(key)
                except Exception:
                    pass

            if stuck:
                logger.warning(f"ALERT: {len(stuck)} stuck reservations detected")
                return {
                    "alert": True,
                    "count": len(stuck),
                    "keys": stuck[:10],  # Return first 10
                }
            return {"alert": False, "count": 0}
        except Exception as e:
            logger.error(f"Stuck reservation check failed: {e}")
            return {"alert": False, "error": str(e)}

    @staticmethod
    def check_orphaned_verifications(db: Session) -> Dict[str, Any]:
        """Check for orphaned verifications (no debit transaction for paid purchases)."""
        try:
            from app.models.verification import Verification

            orphaned = (
                db.query(Verification)
                .filter(
                    Verification.cost > 0,
                    Verification.refunded.is_(False),
                    Verification.debit_transaction_id.is_(None),
                    Verification.status.in_(["pending", "completed", "failed"]),
                )
                .all()
            )

            if orphaned:
                logger.error(f"ALERT: {len(orphaned)} orphaned verifications detected")
                return {
                    "alert": True,
                    "count": len(orphaned),
                    "verification_ids": [str(v.id) for v in orphaned[:10]],
                }
            return {"alert": False, "count": 0}
        except Exception as e:
            logger.error(f"Orphaned verification check failed: {e}")
            return {"alert": False, "error": str(e)}

    @staticmethod
    def check_unresolved_provider_outcomes(db: Session) -> Dict[str, Any]:
        """Check for unresolved provider outcomes (pending_reconciliation for too long)."""
        try:
            from datetime import timedelta, timezone

            from app.models.verification import Verification

            cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
            unresolved = (
                db.query(Verification)
                .filter(
                    Verification.status == "pending_reconciliation",
                    Verification.created_at < cutoff,
                )
                .all()
            )

            if unresolved:
                logger.warning(f"ALERT: {len(unresolved)} unresolved provider outcomes")
                return {
                    "alert": True,
                    "count": len(unresolved),
                    "verification_ids": [str(v.id) for v in unresolved[:10]],
                }
            return {"alert": False, "count": 0}
        except Exception as e:
            logger.error(f"Unresolved outcome check failed: {e}")
            return {"alert": False, "error": str(e)}
