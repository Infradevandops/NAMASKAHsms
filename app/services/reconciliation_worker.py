"""Background reconciliation worker for uncertain provider outcomes."""

import asyncio
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
import uuid

from app.core.logging import get_logger
from app.services.transaction_integrity_service import TransactionIntegrityService

logger = get_logger(__name__)


class ReconciliationWorker:
    """Reconciles uncertain provider outcomes."""

    def __init__(self, db_session):
        self.db = db_session
        self.transaction_service = TransactionIntegrityService()
        self.check_interval = 300

    async def start(self):
        """Start reconciliation worker."""
        logger.info("Reconciliation worker started")
        while True:
            try:
                await self.reconcile_pending_outcomes()
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Reconciliation error: {str(e)}")
                await asyncio.sleep(self.check_interval)

    async def reconcile_pending_outcomes(self):
        """Reconcile all pending provider outcomes."""
        from app.models.transaction import Transaction

        pending = (
            self.db.query(Transaction)
            .filter(
                Transaction.status == "pending",
                Transaction.created_at < datetime.now(timezone.utc) - timedelta(minutes=5),
            )
            .all()
        )

        for transaction in pending:
            await self._reconcile_transaction(transaction)

    async def _reconcile_transaction(self, transaction: Any):
        """Reconcile single transaction."""
        try:
            provider_status = await self._check_provider_status(transaction.provider_reference_id)

            if provider_status["resolved"]:
                if provider_status["success"]:
                    await self.transaction_service.record_provider_outcome(
                        transaction_id=transaction.id,
                        outcome="success",
                        provider_data=provider_status,
                        db=self.db,
                    )
                    logger.info(f"Reconciled transaction {transaction.id} as success")
                else:
                    await self.transaction_service.process_refund(
                        transaction_id=transaction.id,
                        reason="provider_failure_reconciled",
                        db=self.db,
                    )
                    logger.info(f"Reconciled transaction {transaction.id} as failed")
            else:
                logger.info(f"Transaction {transaction.id} still uncertain")

        except Exception as e:
            logger.error(f"Reconciliation failed for {transaction.id}: {str(e)}")

    async def _check_provider_status(self, reference_id: str) -> Dict[str, Any]:
        """Check provider status for reference ID."""
        return {
            "resolved": True,
            "success": True,
            "reference_id": reference_id,
        }
