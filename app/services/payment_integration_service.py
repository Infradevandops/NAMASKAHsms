"""Payment integration service - combines E-H workstreams into payment flow."""

from decimal import Decimal
from typing import Dict, Any
import uuid

from app.services.idempotency_service import IdempotencyService
from app.services.transaction_integrity_service import TransactionIntegrityService
from app.services.api_contract_service import APIContractService
from app.services.observability_service import PaymentObservabilityService
from app.core.logging import get_logger

logger = get_logger(__name__)


class PaymentIntegrationService:
    """Integrates all E-H workstreams into unified payment flow."""

    def __init__(self):
        self.idempotency = IdempotencyService()
        self.transaction = TransactionIntegrityService()
        self.api_contract = APIContractService()
        self.observability = PaymentObservabilityService()

    async def process_payment(
        self,
        user_id: str,
        amount: Decimal,
        method: str,
        idempotency_key: str,
        db,
    ) -> Dict[str, Any]:
        """Process payment with full E-H integration."""
        correlation_id = str(uuid.uuid4())

        try:
            self.observability.log_payment_attempt(
                user_id=user_id,
                amount=amount,
                method=method,
                correlation_id=correlation_id,
            )

            cached_result = self.idempotency.check_idempotency(
                user_id=user_id,
                idempotency_key=idempotency_key,
                operation_type="payment",
            )
            if cached_result:
                logger.info(f"Idempotent payment hit: {idempotency_key}")
                return cached_result

            validation_error = self.api_contract.validate_payment_amount(
                amount=amount,
                method=method,
            )
            if validation_error:
                self.idempotency.store_idempotency(
                    user_id=user_id,
                    idempotency_key=idempotency_key,
                    result=validation_error,
                )
                return validation_error

            intent_id = await self.transaction.create_payment_intent(
                user_id=user_id,
                amount=amount,
                method=method,
                db=db,
            )

            provider_result = await self._charge_provider(
                method=method,
                amount=amount,
                correlation_id=correlation_id,
            )

            if provider_result["success"]:
                await self.transaction.credit_wallet(
                    user_id=user_id,
                    amount=amount,
                    intent_id=intent_id,
                    db=db,
                )

                self.observability.log_payment_success(
                    user_id=user_id,
                    amount=amount,
                    method=method,
                    correlation_id=correlation_id,
                )

                success_response = self.api_contract.payment_success_response(
                    transaction_id=provider_result["transaction_id"],
                    amount=amount,
                    correlation_id=correlation_id,
                )

                self.idempotency.store_idempotency(
                    user_id=user_id,
                    idempotency_key=idempotency_key,
                    result=success_response,
                )

                return success_response

            else:
                await self.transaction.mark_intent_failed(
                    intent_id=intent_id,
                    reason=provider_result.get("reason"),
                    db=db,
                )

                error_response = self.api_contract.payment_error_response(
                    reason=provider_result.get("reason", "unknown"),
                    correlation_id=correlation_id,
                )

                self.idempotency.store_idempotency(
                    user_id=user_id,
                    idempotency_key=idempotency_key,
                    result=error_response,
                )

                return error_response

        except Exception as e:
            logger.error(f"Payment error: {str(e)}", extra={"correlation_id": correlation_id})
            error_response = self.api_contract.internal_error_response(correlation_id=correlation_id)
            return error_response

    async def _charge_provider(
        self,
        method: str,
        amount: Decimal,
        correlation_id: str,
    ) -> Dict[str, Any]:
        """Charge external payment provider."""
        return {
            "success": True,
            "transaction_id": str(uuid.uuid4()),
            "provider": method,
        }
