"""Background worker for reconciliation of uncertain provider outcomes."""

import asyncio
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.user import User
from app.models.verification import Verification
from app.services.observability_service import OperationalMonitoring
from app.services.transaction_integrity_service import TransactionIntegrityService

logger = get_logger(__name__)


async def reconcile_pending_verifications(db: Session) -> int:
    """Reconcile verifications with pending_reconciliation status.

    Returns count of reconciled verifications.
    """
    try:
        pending = db.query(Verification).filter(Verification.status == "pending_reconciliation").all()

        reconciled = 0
        for verification in pending:
            try:
                user = db.query(User).filter(User.id == verification.user_id).first()
                if not user:
                    logger.warning(f"User {verification.user_id} not found for reconciliation")
                    continue

                success, error = await TransactionIntegrityService.reconcile_uncertain_outcome(
                    db=db, verification=verification, user=user
                )

                if success:
                    reconciled += 1
                    logger.info(f"Reconciled verification {verification.id}")
                else:
                    logger.warning(f"Reconciliation failed for {verification.id}: {error}")

                db.commit()
            except Exception as e:
                logger.error(f"Reconciliation error for {verification.id}: {e}")
                db.rollback()

        return reconciled
    except Exception as e:
        logger.error(f"Reconciliation worker failed: {e}")
        return 0


async def run_operational_monitoring(db: Session) -> None:
    """Run operational monitoring checks."""
    try:
        checks = {
            "negative_balance": OperationalMonitoring.check_negative_balance_risk(db),
            "stuck_reservations": OperationalMonitoring.check_stuck_reservations(db),
            "orphaned_verifications": OperationalMonitoring.check_orphaned_verifications(db),
            "unresolved_outcomes": OperationalMonitoring.check_unresolved_provider_outcomes(db),
        }

        for check_name, result in checks.items():
            if result.get("alert"):
                logger.warning(f"ALERT [{check_name}]: {result}")
    except Exception as e:
        logger.error(f"Operational monitoring failed: {e}")


async def worker_main():
    """Main worker loop."""
    db = SessionLocal()
    try:
        while True:
            # Run reconciliation every 5 minutes
            reconciled = await reconcile_pending_verifications(db)
            if reconciled > 0:
                logger.info(f"Reconciled {reconciled} verifications")

            # Run monitoring every 10 minutes
            await run_operational_monitoring(db)

            # Sleep 5 minutes
            await asyncio.sleep(300)
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(worker_main())
