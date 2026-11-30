"""Payment service for handling Paystack integration."""

import asyncio
import hashlib
import hmac
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import math
from typing import Any, Dict, Optional

import requests
from sqlalchemy.orm import Session

from app.core.cache import get_redis
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.transaction import PaymentLog, Transaction
from app.models.user import User

logger = get_logger(__name__)
settings = get_settings()


class PaymentService:
    """Service for handling payment operations."""

    def __init__(self, db: Session):
        self.db = db

    def _check_idempotency(self, idempotency_key: str) -> Optional[Dict]:
        """Check if operation already processed."""
        existing = self.db.query(PaymentLog).filter(PaymentLog.idempotency_key == idempotency_key).first()

        if existing and existing.state == "completed":
            return {
                "payment_id": existing.reference,
                "authorization_url": "",
                "access_code": "",
                "reference": existing.reference,
                "cached": True,
            }
        return None

    async def initialize_payment(
        self,
        user_id: str,
        email: str,
        amount_usd: float,
        idempotency_key: str = None,
        metadata: dict = None,
    ) -> Dict[str, Any]:
        """Initialize payment with Paystack."""
        try:
            try:
                amount_decimal = Decimal(str(amount_usd))
                rate_decimal = Decimal(str(settings.ngn_usd_rate))
                minimum_ngn = Decimal(str(settings.paystack_min_collection_ngn))
            except (InvalidOperation, TypeError, ValueError) as exc:
                raise ValueError("Invalid payment amount or currency conversion configuration") from exc

            if not amount_decimal.is_finite() or amount_decimal <= 0:
                raise ValueError("Payment amount must be a finite positive number")
            if amount_decimal > Decimal("10000.00"):
                raise ValueError("Maximum payment amount is USD 10,000")
            if not rate_decimal.is_finite() or rate_decimal <= 0:
                raise ValueError("Paystack NGN conversion rate is not configured correctly")
            if not minimum_ngn.is_finite() or minimum_ngn <= 0:
                raise ValueError("Paystack NGN collection minimum is not configured correctly")

            # Paystack currently receives NGN minor units; apply the NGN collection
            # minimum to the actual rounded charge, never a payout/transfer minimum.
            amount_kobo = int(
                (amount_decimal * rate_decimal * Decimal("100")).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
            minimum_kobo = int(
                (minimum_ngn * Decimal("100")).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
            if amount_kobo < minimum_kobo:
                raise ValueError(
                    f"Minimum Paystack collection is NGN {minimum_ngn:.2f}; "
                    f"the entered amount converts to NGN {Decimal(amount_kobo) / 100:.2f}."
                )

            # Check idempotency only after validating the submitted amount.
            if idempotency_key:
                cached = self._check_idempotency(idempotency_key)
                if cached:
                    return cached
            reference = f"namaskah_{user_id}_{int(datetime.now().timestamp())}"

            # Create PaymentLog with state='pending'
            payment_log = PaymentLog(
                user_id=user_id,
                email=email,
                reference=reference,
                amount_usd=float(amount_decimal),
                amount_ngn=amount_kobo / 100,
                namaskah_amount=float(amount_decimal),
                state="pending",
                idempotency_key=idempotency_key,
                processing_started_at=datetime.now(timezone.utc),
            )
            self.db.add(payment_log)
            self.db.commit()

            payload = {
                "email": email,
                "amount": amount_kobo,
                "currency": "NGN",
                "reference": reference,
                "metadata": {
                    "user_id": user_id,
                    "namaskah_amount": float(amount_decimal),
                    **(metadata or {}),
                },
            }

            headers = {
                "Authorization": f"Bearer {settings.paystack_secret_key}",
                "Content-Type": "application/json",
            }

            response = await asyncio.to_thread(
                requests.post,
                "https://api.paystack.co/transaction/initialize",
                json=payload,
                headers=headers,
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                if data.get("status"):
                    payment_log.state = "processing"
                    self.db.commit()
                    return {
                        "payment_id": data["data"]["reference"],
                        "authorization_url": data["data"]["authorization_url"],
                        "access_code": data["data"]["access_code"],
                        "reference": data["data"]["reference"],
                    }

            payment_log.state = "failed"
            payment_log.error_message = response.text
            self.db.commit()
            raise Exception(f"Payment initialization failed: {response.text}")

        except Exception as e:
            logger.error(f"Payment initialization error: {e}")
            raise

    async def verify_payment(self, reference: str) -> Dict[str, Any]:
        """Verify payment with Paystack."""
        try:
            headers = {
                "Authorization": f"Bearer {settings.paystack_secret_key}",
                "Content-Type": "application/json",
            }

            response = await asyncio.to_thread(
                requests.get,
                f"https://api.paystack.co/transaction/verify/{reference}",
                headers=headers,
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                return data

            raise Exception(f"Payment verification failed: {response.text}")

        except Exception as e:
            logger.error(f"Payment verification error: {e}")
            raise

    def credit_user(self, user_id: str, amount: float, reference: str) -> bool:
        """Credit user account after successful payment."""
        from sqlalchemy.exc import IntegrityError

        try:
            # Check if already credited with SELECT FOR UPDATE
            payment_log = self.db.query(PaymentLog).filter(PaymentLog.reference == reference).with_for_update().first()

            if not payment_log:
                raise ValueError(f"Payment log {reference} not found")

            if payment_log.credited:
                logger.warning(f"Payment {reference} already credited")
                return True

            # Atomic update with SELECT FOR UPDATE
            user = self.db.query(User).filter(User.id == user_id).with_for_update().first()

            if not user:
                raise ValueError(f"User {user_id} not found")

            # Update in transaction
            user.credits = type(user.credits)(float(user.credits or 0) + float(amount))
            payment_log.credited = True
            payment_log.state = "completed"
            payment_log.processing_completed_at = datetime.now(timezone.utc)

            # Create Transaction record (for history/analytics)
            transaction = Transaction(
                user_id=user_id,
                reference=reference,
                payment_log_id=payment_log.id,
                type="credit",
                amount=amount,
                description=f"Payment credit via Paystack - {reference}",
                status="completed",
                created_at=datetime.now(timezone.utc),
            )
            self.db.add(transaction)

            # Create BalanceTransaction (strict audit trail)
            from app.core.constants import TransactionType
            from app.models.balance_transaction import BalanceTransaction

            balance_tx = BalanceTransaction(
                user_id=user_id,
                amount=amount,
                type=TransactionType.CREDIT,
                description=f"Deposit: Paystack ({reference})",
                balance_after=float(user.credits),
                created_at=datetime.now(timezone.utc),
            )
            self.db.add(balance_tx)
            self.db.commit()

            # Apply tier upgrade from metadata if present (handles billing_period)
            try:
                upgrade_to = (
                    payment_log.metadata.get("upgrade_to")
                    if hasattr(payment_log, "metadata") and payment_log.metadata
                    else None
                )
                bp = (
                    payment_log.metadata.get("billing_period", "monthly")
                    if hasattr(payment_log, "metadata") and payment_log.metadata
                    else "monthly"
                )
                addon_type = (
                    payment_log.metadata.get("addon_type")
                    if hasattr(payment_log, "metadata") and payment_log.metadata
                    else None
                )

                # C-015: Activate SubscriptionAddon on successful addon payment
                if addon_type == "api_access":
                    from app.models.subscription_addon import SubscriptionAddon

                    existing = (
                        self.db.query(SubscriptionAddon)
                        .filter(
                            SubscriptionAddon.user_id == user_id,
                            SubscriptionAddon.addon_type == "api_access",
                            SubscriptionAddon.is_active.is_(True),
                        )
                        .first()
                    )
                    if not existing:
                        from datetime import timedelta

                        addon = SubscriptionAddon(
                            user_id=user_id,
                            addon_type="api_access",
                            is_active=True,
                            activated_at=datetime.now(timezone.utc),
                            expires_at=datetime.now(timezone.utc) + timedelta(days=30),
                        )
                        self.db.add(addon)
                        self.db.commit()
                        logger.info(f"API access addon activated for user {user_id}")

                if upgrade_to and upgrade_to in ("pro", "custom"):
                    from datetime import timedelta

                    user.subscription_tier = upgrade_to
                    days = 365 if bp == "annual" else 30
                    user.tier_expires_at = datetime.now(timezone.utc) + timedelta(days=days)
                    user.tier_upgraded_at = datetime.now(timezone.utc)
                    if bp == "annual":
                        user.annual_renewal_at = user.tier_expires_at
                        user.billing_period = "annual"
                    else:
                        user.billing_period = "monthly"
                    self.db.commit()
                    logger.info(f"Tier upgraded to {upgrade_to} ({bp}) for user {user_id}")
            except Exception as _te:
                logger.warning(f"Tier upgrade from webhook metadata failed: {_te}")

            logger.info(f"Credited {amount} to user {user_id}")

            # Bulk credit bonus — applied after successful deposit
            try:
                bonus = calculate_bonus_credits(float(amount))
                if bonus > 0:
                    user.credits = type(user.credits)(float(user.credits) + bonus)
                    bonus_tx = Transaction(
                        user_id=user_id,
                        reference=f"bonus_{reference}",
                        type="bonus",
                        amount=bonus,
                        description=f"Bulk deposit bonus ({int(bonus / float(amount) * 100)}%)",
                        status="completed",
                        created_at=datetime.now(timezone.utc),
                    )
                    self.db.add(bonus_tx)
                    self.db.commit()
                    logger.info(f"Bulk bonus ${bonus:.2f} applied to user {user_id}")
                    # C-019: in-app notification for bonus credits
                    try:
                        from app.services.notification_service import NotificationService

                        ns = NotificationService(self.db)
                        ns.create_notification(
                            user_id=user_id,
                            notification_type="bonus_credits",
                            title="Bonus credits applied!",
                            message=f"${bonus:.2f} bonus credits added for your ${amount:.0f}+ deposit.",
                            link="/billing-history",
                        )
                    except Exception:
                        pass
            except Exception as e:
                logger.warning(f"Bulk bonus application failed (non-critical): {e}")

            # Track payment event
            try:
                from app.services.event_tracking_service import EventTrackingService

                event_service = EventTrackingService(self.db)
                event_service.track_payment(
                    user_id=user_id,
                    amount=amount,
                    success=True,
                    event_data={"reference": reference, "payment_method": "paystack"},
                )
            except Exception as e:
                logger.warning(f"Failed to track payment event: {e}")

            def _fire(coro):
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        loop.create_task(coro)
                    else:
                        coro.close()
                except Exception:
                    coro.close()

            # Notify user
            try:
                from app.services.email_service import email_service
                from app.services.notification_dispatcher import NotificationDispatcher

                dispatcher = NotificationDispatcher(self.db)
                _fire(
                    dispatcher.notify_payment_completed(user_id=user_id, amount=amount, new_balance=float(user.credits))
                )

                # Send payment receipt email with user name
                display_name = getattr(user, "display_name", None) or user.email.split("@")[0]
                _fire(
                    email_service.send_payment_receipt(
                        user.email,
                        {
                            "reference": reference,
                            "amount_usd": amount,
                            "credits_added": amount,
                            "new_balance": float(user.credits),
                            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                            "user_name": display_name,
                        },
                    )
                )
            except Exception as e:
                logger.error(f"Failed to send payment notification: {e}")

            # Broadcast real-time payment event via WebSocket
            try:
                from app.services.event_broadcaster import event_broadcaster

                _fire(
                    event_broadcaster.broadcast_payment_event(
                        user_id=user_id,
                        event_type="completed",
                        amount=float(amount),
                        reference=reference,
                        status="success",
                    )
                )
            except Exception as e:
                logger.error(f"Failed to broadcast payment event: {e}")

            # Revenue recognition (GAAP)
            try:
                from app.services.revenue_recognition_service import RevenueRecognitionService

                _fire(
                    RevenueRecognitionService(self.db).recognize_revenue(
                        transaction_id=transaction.id,
                        gross_amount=float(amount),
                        provider_cost=0.0,
                        tax_jurisdiction="US",
                    )
                )
            except Exception as e:
                logger.error(f"Failed to recognize revenue: {e}")

            # Commission calculation for affiliates
            try:
                if getattr(user, "is_affiliate", False):
                    from app.services.commission_engine import get_commission_engine

                    _fire(
                        get_commission_engine(self.db).calculate_commission(
                            partner_id=user_id,
                            transaction_amount=float(amount),
                            transaction_id=transaction.id,
                        )
                    )
            except Exception as e:
                logger.error(f"Failed to calculate commission: {e}")

            return True

        except IntegrityError:
            # Concurrent request already committed the credit — idempotent success
            self.db.rollback()
            logger.warning(f"Payment {reference} already credited (concurrent request)")
            return True

        except Exception as e:
            logger.error(f"Credit user error: {e}")
            self.db.rollback()
            raise

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Verify Paystack webhook signature."""
        try:
            expected_signature = hmac.new(
                settings.paystack_secret_key.encode("utf-8"), payload, hashlib.sha512
            ).hexdigest()

            return hmac.compare_digest(expected_signature, signature)
        except Exception as e:
            logger.error(f"Webhook signature verification error: {e}")
            return False

    async def credit_user_with_lock(self, user_id: str, amount: float, reference: str) -> bool:
        """Credit user with distributed lock to prevent race conditions."""
        redis = get_redis()
        lock_key = f"payment_lock:{reference}"

        # Try to acquire lock (30 second timeout)
        lock = redis.lock(lock_key, timeout=30)

        if not lock.acquire(blocking=True, blocking_timeout=10):
            raise Exception(f"Could not acquire payment lock for {reference}")

        try:
            return self.credit_user(user_id, amount, reference)
        finally:
            try:
                lock.release()
            except Exception as e:
                logger.warning(f"Lock release error: {e}")

    async def process_webhook_with_retry(
        self, user_id: str, amount: float, reference: str, max_retries: int = 3
    ) -> bool:
        """Process webhook with retry logic and exponential backoff."""
        for attempt in range(max_retries):
            try:
                return await self.credit_user_with_lock(user_id, amount, reference)
            except Exception as e:
                if attempt == max_retries - 1:
                    # Log to dead letter queue
                    self._log_failed_webhook(user_id, amount, reference, str(e))
                    raise

                # Exponential backoff
                wait_time = 2**attempt
                logger.warning(f"Webhook retry {attempt + 1}/{max_retries} after {wait_time}s: {e}")
                await asyncio.sleep(wait_time)

    def _log_failed_webhook(self, user_id: str, amount: float, reference: str, error: str):
        """Log failed webhook to dead letter queue."""
        try:
            # Update PaymentLog with error
            payment_log = self.db.query(PaymentLog).filter(PaymentLog.reference == reference).first()

            if payment_log:
                payment_log.state = "failed"
                payment_log.error_message = f"Webhook processing failed after retries: {error}"
                self.db.commit()

            logger.error(f"Dead letter queue: {reference} - {error}")
        except Exception as e:
            logger.error(f"Failed to log dead letter: {e}")

    async def initiate_payment(self, user_id: str, amount_usd: float) -> Dict[str, Any]:
        """Alias for initialize_payment used by tests."""
        if amount_usd <= 0:
            raise ValueError("Amount must be positive")
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        return await self.initialize_payment(
            user_id=user_id,
            email=user.email,
            amount_usd=amount_usd,
        )

    async def process_webhook(self, event: str, payload: dict) -> Dict[str, Any]:
        """Process a Paystack webhook event."""
        if event == "charge.success":
            reference = payload.get("reference") or payload.get("data", {}).get("reference")
            if reference:
                return await self.verify_payment(reference)
            return {"status": "error", "message": "No reference"}
        return {"status": "ignored", "event": event}

    def get_payment_history(self, user_id: str, limit: int = 50) -> list:
        """Get payment history for a user."""
        logs = (
            self.db.query(PaymentLog)
            .filter(PaymentLog.user_id == user_id)
            .order_by(PaymentLog.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "reference": log.reference,
                "amount_usd": log.amount_usd,
                "status": log.status,
                "created_at": str(log.created_at),
            }
            for log in logs
        ]

    def get_payment_summary(self, user_id: str) -> Dict[str, Any]:
        """Get payment summary stats for a user."""
        logs = self.db.query(PaymentLog).filter(PaymentLog.user_id == user_id).all()
        total = sum(float(log.amount_usd or 0) for log in logs if log.status == "success")
        return {
            "total_paid": total,
            "transaction_count": len(logs),
            "successful": sum(1 for log in logs if log.status == "success"),
        }


def get_payment_service(db: Session) -> PaymentService:
    """Get payment service instance."""
    return PaymentService(db)


# Bulk credit bonus tiers — applied after successful Paystack webhook
BULK_BONUS_TIERS = [
    (200, 0.15),  # $200+ → 15% bonus
    (100, 0.10),  # $100+ → 10% bonus
    (50, 0.05),  # $50+  → 5% bonus
]


def calculate_bonus_credits(amount_usd: float) -> float:
    """Return bonus credit amount for a deposit. 0.0 if below threshold."""
    for threshold, rate in BULK_BONUS_TIERS:
        if amount_usd >= threshold:
            return round(amount_usd * rate, 2)
    return 0.0


# Alias used by tests
paystack_service = None
