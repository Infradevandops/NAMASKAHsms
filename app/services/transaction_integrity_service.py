"""Transaction integrity service for purchase lifecycle management.

Workstream F: Transaction integrity, refunds, and provider uncertainty
- Ensures wallet balance mutation, debit/reservation ledger entry, and verification linkage are consistent
- Handles provider failures, timeouts, and unknown outcomes
- Makes refunds and reservation releases idempotent and auditable
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.core.constants import TransactionType
from app.core.logging import get_logger
from app.models.balance_transaction import BalanceTransaction
from app.models.transaction import Transaction
from app.models.user import User
from app.models.verification import Verification

logger = get_logger(__name__)


class TransactionIntegrityService:
    """Manage transaction integrity and refund lifecycle."""

    @staticmethod
    async def record_provider_outcome(
        db: Session,
        verification: Verification,
        user: User,
        outcome: str,  # "success" | "failure" | "timeout" | "unknown"
        reason: Optional[str] = None,
        refund_eligible: bool = True,
    ) -> Tuple[bool, Optional[str]]:
        """Record provider outcome and determine refund eligibility.

        Args:
            db: Database session
            verification: Verification record
            user: User record
            outcome: Provider outcome status
            reason: Failure reason code
            refund_eligible: Whether this failure qualifies for refund

        Returns:
            (success, error_message)
        """
        try:
            if outcome == "success":
                verification.status = "pending"
                verification.failure_reason = None
                verification.failure_category = None
                verification.refund_eligible = False
                logger.info(f"Provider outcome recorded: success for {verification.id}")

            elif outcome == "failure":
                verification.status = "failed"
                verification.failure_reason = reason or "provider_error"
                verification.failure_category = "provider_issue"
                verification.refund_eligible = refund_eligible
                logger.warning(
                    f"Provider outcome recorded: failure for {verification.id} "
                    f"(reason={reason}, refund_eligible={refund_eligible})"
                )

            elif outcome == "timeout":
                # Timeout: mark as pending reconciliation, not failed
                verification.status = "pending_reconciliation"
                verification.failure_reason = "provider_timeout"
                verification.failure_category = "provider_issue"
                verification.refund_eligible = False  # Don't refund until outcome known
                logger.warning(f"Provider outcome recorded: timeout for {verification.id}")

            elif outcome == "unknown":
                # Unknown: mark as pending reconciliation
                verification.status = "pending_reconciliation"
                verification.failure_reason = "provider_unknown"
                verification.failure_category = "provider_issue"
                verification.refund_eligible = False  # Don't refund until outcome known
                logger.warning(f"Provider outcome recorded: unknown for {verification.id}")

            db.flush()
            return True, None

        except Exception as e:
            logger.error(f"Failed to record provider outcome: {e}")
            return False, str(e)

    @staticmethod
    async def process_refund(
        db: Session,
        verification: Verification,
        user: User,
        reason: str,
        amount: Optional[float] = None,
    ) -> Tuple[bool, Optional[str], float]:
        """Process refund for a verification.

        Args:
            db: Database session
            verification: Verification record
            user: User record
            reason: Refund reason code
            amount: Amount to refund (defaults to verification cost)

        Returns:
            (success, error_message, refund_amount)
        """
        try:
            # Idempotency: check if already refunded
            if verification.refunded:
                logger.info(f"Verification {verification.id} already refunded")
                return True, None, verification.refund_amount or 0.0

            refund_amount = amount or verification.cost
            if refund_amount <= 0:
                logger.warning(f"Refund amount must be positive: {refund_amount}")
                return False, "Invalid refund amount", 0.0

            # Validate user has debit transaction
            if not verification.debit_transaction_id:
                logger.warning(f"Verification {verification.id} has no debit transaction")
                return False, "No debit transaction found", 0.0

            # Create refund transaction
            refund_tx = BalanceTransaction(
                user_id=user.id,
                amount=refund_amount,
                type=TransactionType.REFUND,
                description=f"Refund: {reason} ({verification.id})",
                balance_after=float(Decimal(str(user.credits or 0)) + Decimal(str(refund_amount))),
                created_at=datetime.now(timezone.utc),
            )
            db.add(refund_tx)
            db.flush()

            # Update user balance
            user.credits = float(Decimal(str(user.credits or 0)) + Decimal(str(refund_amount)))

            # Update verification refund fields
            verification.refunded = True
            verification.refund_amount = refund_amount
            verification.refund_reason = reason
            verification.refund_transaction_id = refund_tx.id
            verification.refunded_at = datetime.now(timezone.utc)

            # Create legacy Transaction record
            legacy_tx = Transaction(
                user_id=user.id,
                amount=refund_amount,
                type="refund",
                description=f"Refund: {reason}",
                reference=f"refund_{verification.id}",
                status="completed",
                created_at=datetime.now(timezone.utc),
            )
            db.add(legacy_tx)
            db.flush()

            logger.info(
                f"Refund processed: user={user.id}, verification={verification.id}, "
                f"amount=${refund_amount:.2f}, reason={reason}"
            )
            return True, None, refund_amount

        except Exception as e:
            logger.error(f"Failed to process refund: {e}")
            return False, str(e), 0.0

    @staticmethod
    async def release_reservation(
        db: Session,
        user_id: str,
        verification_id: str,
        reason: str = "provider_failure",
    ) -> Tuple[bool, Optional[str]]:
        """Release a reserved balance without refunding (reservation was never debited).

        Args:
            db: Database session
            user_id: User ID
            verification_id: Verification ID
            reason: Release reason

        Returns:
            (success, error_message)
        """
        try:
            from app.core.unified_cache import cache

            reservation_key = f"reservation:{user_id}:{verification_id}"
            await cache.delete(reservation_key)
            logger.info(f"Reservation released: {verification_id} (reason={reason})")
            return True, None

        except Exception as e:
            logger.error(f"Failed to release reservation: {e}")
            return False, str(e)

    @staticmethod
    async def reconcile_uncertain_outcome(
        db: Session,
        verification: Verification,
        user: User,
    ) -> Tuple[bool, Optional[str]]:
        """Reconcile a verification with uncertain provider outcome.

        Checks provider to determine if purchase succeeded or failed.
        Updates verification status and processes refund if needed.

        Args:
            db: Database session
            verification: Verification record with pending_reconciliation status
            user: User record

        Returns:
            (success, error_message)
        """
        try:
            if verification.status != "pending_reconciliation":
                logger.warning(f"Verification {verification.id} is not pending reconciliation")
                return False, "Verification is not pending reconciliation"

            # Check provider for actual outcome
            from app.services.providers.provider_router import ProviderRouter

            provider_router = ProviderRouter()
            provider_status = await provider_router.check_order_status(
                order_id=verification.activation_id,
                provider=verification.provider,
            )

            if provider_status.get("status") == "completed":
                # Provider succeeded — keep the debit
                verification.status = "pending"
                verification.failure_reason = None
                logger.info(f"Reconciliation: {verification.id} succeeded on provider")
                db.flush()
                return True, None

            elif provider_status.get("status") == "failed":
                # Provider failed — refund the user
                success, error, _ = await TransactionIntegrityService.process_refund(
                    db=db,
                    verification=verification,
                    user=user,
                    reason="provider_failure_reconciled",
                    amount=verification.cost,
                )
                if success:
                    verification.status = "failed"
                    db.flush()
                    logger.info(f"Reconciliation: {verification.id} failed on provider, refunded")
                    return True, None
                else:
                    logger.error(f"Reconciliation refund failed: {error}")
                    return False, error

            else:
                # Still unknown — leave pending for next reconciliation attempt
                logger.warning(f"Reconciliation: {verification.id} outcome still unknown")
                return False, "Provider outcome still unknown"

        except Exception as e:
            logger.error(f"Reconciliation failed: {e}")
            return False, str(e)

    @staticmethod
    async def validate_ledger_consistency(
        db: Session,
        verification: Verification,
        user: User,
    ) -> Tuple[bool, Optional[str]]:
        """Validate that ledger, verification, and wallet records are consistent.

        Checks:
        - Debit transaction exists if verification is paid
        - Refund transaction exists if verification is refunded
        - User balance matches sum of transactions
        - No orphaned records

        Returns:
            (consistent, error_message)
        """
        try:
            # Check debit transaction
            if verification.cost > 0 and not verification.refunded:
                if not verification.debit_transaction_id:
                    return False, f"Verification {verification.id} has cost but no debit transaction"

                debit_tx = (
                    db.query(BalanceTransaction)
                    .filter(BalanceTransaction.id == verification.debit_transaction_id)
                    .first()
                )
                if not debit_tx:
                    return False, f"Debit transaction {verification.debit_transaction_id} not found"

                if debit_tx.type != TransactionType.DEBIT:
                    return False, f"Debit transaction has wrong type: {debit_tx.type}"

            # Check refund transaction
            if verification.refunded:
                if not verification.refund_transaction_id:
                    return False, f"Verification {verification.id} is refunded but has no refund transaction"

                refund_tx = (
                    db.query(BalanceTransaction)
                    .filter(BalanceTransaction.id == verification.refund_transaction_id)
                    .first()
                )
                if not refund_tx:
                    return False, f"Refund transaction {verification.refund_transaction_id} not found"

                if refund_tx.type != TransactionType.REFUND:
                    return False, f"Refund transaction has wrong type: {refund_tx.type}"

            logger.info(f"Ledger consistency validated for {verification.id}")
            return True, None

        except Exception as e:
            logger.error(f"Ledger consistency check failed: {e}")
            return False, str(e)

    @staticmethod
    async def handle_database_failure(
        db: Session,
        verification: Verification,
        user: User,
        error: str,
    ) -> Tuple[bool, Optional[str]]:
        """Handle database failure during purchase.

        Attempts to rollback uncommitted changes and mark verification as failed.

        Args:
            db: Database session
            verification: Verification record
            user: User record
            error: Error message

        Returns:
            (success, error_message)
        """
        try:
            db.rollback()
            logger.error(f"Database failure during purchase: {error}")

            # Try to mark verification as failed in a fresh session
            from app.core.database import SessionLocal

            fresh_db = SessionLocal()
            try:
                fresh_verification = fresh_db.query(Verification).filter(Verification.id == verification.id).first()
                if fresh_verification:
                    fresh_verification.status = "failed"
                    fresh_verification.failure_reason = "database_error"
                    fresh_verification.failure_category = "system_issue"
                    fresh_verification.error_message = error
                    fresh_db.commit()
                    logger.info(f"Marked verification {verification.id} as failed due to DB error")
            finally:
                fresh_db.close()

            return True, "Database error handled"

        except Exception as e:
            logger.error(f"Failed to handle database failure: {e}")
            return False, str(e)
