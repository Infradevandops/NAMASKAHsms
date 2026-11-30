"""Balance management service with dual-mode support."""

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Dict, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.user import User
from app.models.verification import Verification
from app.services.textverified_service import TextVerifiedService

logger = get_logger(__name__)


class BalanceService:
    """Unified balance service for admin and regular users."""

    @staticmethod
    async def get_user_balance(user_id: str, db: Session) -> Dict[str, Any]:
        """Get user balance with source tracking.

        Returns:
            {
                "balance": float,
                "source": "textverified" | "local" | "cached",
                "is_admin": bool,
                "last_synced": datetime (admin only),
                "error": str (if sync failed)
            }
        """
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")

        if user.is_admin:
            # Admin: Always fetch from TextVerified with row-level locking for sync
            try:
                # Use a fresh lock-protected query for the update phase
                admin_user = db.query(User).filter(User.id == user_id).with_for_update().first()
                if not admin_user:
                    raise ValueError("Admin user lost during sync")

                tv_service = TextVerifiedService()
                if not tv_service.enabled:
                    logger.warning("TextVerified service not enabled for admin")
                    return {
                        "balance": float(admin_user.credits),
                        "source": "cached",
                        "is_admin": True,
                        "error": "TextVerified service not configured",
                        "last_synced": getattr(admin_user, "balance_last_synced", None),
                    }

                tv_balance = await tv_service.get_balance()
                live_balance = tv_balance.get("balance", 0.0)

                # Update local cache for analytics atomically
                admin_user.credits = live_balance
                admin_user.balance_last_synced = datetime.now(timezone.utc)
                db.commit()

                logger.info(f"Admin balance sync-locked: ${live_balance:.2f}")

                return {
                    "balance": live_balance,
                    "source": "textverified",
                    "is_admin": True,
                    "last_synced": admin_user.balance_last_synced,
                }
            except Exception as e:
                logger.error(f"TextVerified balance fetch failed: {e}")
                # Fallback to cached value with warning
                return {
                    "balance": float(user.credits),
                    "source": "cached",
                    "is_admin": True,
                    "error": str(e),
                    "last_synced": getattr(user, "balance_last_synced", None),
                }
        else:
            # Regular user: Use local balance
            return {
                "balance": float(user.credits),
                "source": "local",
                "is_admin": False,
            }

    @staticmethod
    async def check_sufficient_balance(user_id: str, required_amount: float, db: Session) -> Dict[str, Any]:
        """Check if user has sufficient balance.

        Returns:
            {
                "sufficient": bool,
                "current_balance": float,
                "required": float,
                "shortfall": float (if insufficient),
                "source": str
            }
        """
        balance_info = await BalanceService.get_user_balance(user_id, db)
        cent = Decimal("0.01")
        current_decimal = Decimal(str(balance_info["balance"])).quantize(cent, rounding=ROUND_HALF_UP)
        required_decimal = Decimal(str(required_amount)).quantize(cent, rounding=ROUND_HALF_UP)
        sufficient = current_decimal >= required_decimal

        result = {
            "sufficient": sufficient,
            "current_balance": float(current_decimal),
            "required": float(required_decimal),
            "source": balance_info["source"],
        }

        if not sufficient:
            result["shortfall"] = float((required_decimal - current_decimal).quantize(cent, rounding=ROUND_HALF_UP))

        return result

    @staticmethod
    async def deduct_credits_for_verification(
        db: Session,
        user: User,
        verification: Verification,
        cost: float,
        service_name: str,
        country_code: str,
    ) -> Tuple[bool, Optional[str]]:
        """Deduct credits and create transaction records with concurrency protection.

        Returns:
            Tuple of (success: bool, error_message: Optional[str])
        """
        import uuid

        from app.core.constants import FailureReason, TransactionType
        from app.core.unified_cache import cache
        from app.models.balance_transaction import BalanceTransaction
        from app.models.transaction import Transaction
        from app.services.verification_status_service import mark_verification_failed

        # Concurrency Protection: Use Redis reservation to prevent race conditions
        reservation_key = f"reservation:{user.id}:{verification.id}"
        reservation_ttl = 300  # 5 minutes

        try:
            reserved = await cache.set(reservation_key, "pending", ex=reservation_ttl, nx=True)
            if not reserved:
                return False, "Another purchase is in progress. Please wait."

            try:
                # Check sufficient balance
                cent = Decimal("0.01")
                current_credits = Decimal(str(user.credits or 0)).quantize(cent, rounding=ROUND_HALF_UP)
                debit_amount = Decimal(str(cost)).quantize(cent, rounding=ROUND_HALF_UP)
                if current_credits < debit_amount:
                    await mark_verification_failed(
                        db,
                        verification,
                        reason=FailureReason.INSUFFICIENT_BALANCE,
                        error_message=f"Insufficient balance. Required: ${cost:.2f}, Available: ${user.credits:.2f}",
                        refund_eligible=False,
                    )
                    await cache.delete(reservation_key)
                    return False, "Insufficient balance"

                # Update user credits
                user.credits = current_credits - debit_amount
                new_balance = float(user.credits)

                # 1. Create BalanceTransaction (for accounting)
                balance_tx = BalanceTransaction(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    amount=-debit_amount,
                    type=TransactionType.DEBIT,
                    description=f"SMS: {service_name} ({country_code})",
                    balance_after=user.credits,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(balance_tx)

                # 2. Create Transaction (for analytics/history - Legacy Parity)
                transaction = Transaction(
                    id=str(uuid.uuid4()),
                    user_id=user.id,
                    amount=-float(debit_amount),
                    type="sms_purchase",
                    description=f"SMS verification for {service_name}",
                    service=service_name,
                    status="completed",
                    reference=f"sms_{verification.id}",
                    created_at=datetime.now(timezone.utc),
                )
                db.add(transaction)
                transaction.payment_log_id = balance_tx.id

                # Flush balance_tx + transaction INSERTs first (without touching verification)
                # then use raw SQL to set the FK — avoids SQLAlchemy flush-order FK violation
                db.flush([balance_tx, transaction])
                from sqlalchemy import text as sa_text

                db.execute(
                    sa_text(
                        "UPDATE verifications SET debit_transaction_id = :tx_id, updated_at = :now WHERE id = :v_id"
                    ),
                    {
                        "tx_id": balance_tx.id,
                        "now": datetime.now(timezone.utc),
                        "v_id": str(verification.id),
                    },
                )
                verification.debit_transaction_id = balance_tx.id
                db.expire(verification)  # force reload on next access to stay consistent
                logger.info(f"Ledger Synced for {user.id}: -${cost:.2f} (Ref: {verification.id})")

                # Success - release reservation
                await cache.delete(reservation_key)

                # Notifications
                try:
                    from app.services.notification_dispatcher import NotificationDispatcher

                    dispatcher = NotificationDispatcher(db)
                    import asyncio

                    asyncio.create_task(
                        dispatcher.notify_balance_deducted(
                            user_id=user.id,
                            amount=cost,
                            service=service_name,
                            new_balance=new_balance,
                        )
                    )
                    asyncio.create_task(
                        dispatcher.notify_verification_started(
                            user_id=user.id,
                            verification_id=str(verification.id),
                            service=service_name,
                            phone_number=verification.phone_number or "assigned number",
                            cost=cost,
                        )
                    )
                except Exception as e:
                    logger.error(f"Failed to send verification notifications: {e}")

                # Low balance alert email (non-blocking)
                try:
                    if not user.is_admin:
                        from app.models.user import NotificationSettings

                        notif_settings = (
                            db.query(NotificationSettings).filter(NotificationSettings.user_id == user.id).first()
                        )
                        threshold = float(notif_settings.low_balance_threshold if notif_settings else 1.0)
                        alert_enabled = notif_settings.email_on_low_balance if notif_settings else True
                        if alert_enabled and new_balance <= threshold:
                            from app.services.email_service import email_service

                            display_name = getattr(user, "display_name", None) or user.email.split("@")[0]
                            asyncio.create_task(
                                email_service.send_low_balance_alert_email(
                                    user_email=user.email,
                                    current_balance=new_balance,
                                    threshold=threshold,
                                    user_name=display_name,
                                )
                            )
                except Exception as _e:
                    logger.warning(f"Low balance alert email failed (non-critical): {_e}")
                return True, None

            except Exception:
                await cache.delete(reservation_key)
                raise

        except Exception:
            logger.error("deduct_credits_for_verification failed", exc_info=True)
            return False, "Unknown error"
