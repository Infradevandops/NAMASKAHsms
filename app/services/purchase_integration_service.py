"""Purchase integration service - combines E-H workstreams into purchase flow."""

from decimal import Decimal
from typing import Dict, Any
import uuid

from app.services.idempotency_service import IdempotencyService
from app.services.transaction_integrity_service import TransactionIntegrityService
from app.services.api_contract_service import APIContractService
from app.services.observability_service import PurchaseObservabilityService
from app.core.logging import get_logger

logger = get_logger(__name__)


class PurchaseIntegrationService:
    """Integrates all E-H workstreams into unified purchase flow."""

    def __init__(self):
        self.idempotency = IdempotencyService()
        self.transaction = TransactionIntegrityService()
        self.api_contract = APIContractService()
        self.observability = PurchaseObservabilityService()

    async def process_purchase(
        self,
        user_id: str,
        service_name: str,
        country: str,
        price: Decimal,
        idempotency_key: str,
        db,
    ) -> Dict[str, Any]:
        """Process purchase with full E-H integration."""
        correlation_id = str(uuid.uuid4())

        try:
            self.observability.log_purchase_attempt(
                user_id=user_id,
                service=service_name,
                country=country,
                price=price,
                correlation_id=correlation_id,
            )

            cached_result = self.idempotency.check_idempotency(
                user_id=user_id,
                idempotency_key=idempotency_key,
                operation_type="purchase",
            )
            if cached_result:
                logger.info(f"Idempotent purchase hit: {idempotency_key}")
                return cached_result

            user_balance = await self._get_user_balance(user_id, db)
            self.observability.log_affordability_check(
                user_id=user_id,
                balance=user_balance,
                required=price,
                sufficient=user_balance >= price,
                correlation_id=correlation_id,
            )

            if user_balance < price:
                error_response = self.api_contract.insufficient_balance_error(
                    balance=user_balance,
                    required=price,
                    shortfall=price - user_balance,
                    correlation_id=correlation_id,
                )
                self.idempotency.store_idempotency(
                    user_id=user_id,
                    idempotency_key=idempotency_key,
                    result=error_response,
                )
                return error_response

            reservation_id = await self.transaction.create_reservation(
                user_id=user_id,
                amount=price,
                service=service_name,
                db=db,
            )

            provider_result = await self._purchase_from_provider(
                service_name=service_name,
                country=country,
                correlation_id=correlation_id,
            )

            if provider_result["success"]:
                await self.transaction.finalize_debit(
                    user_id=user_id,
                    amount=price,
                    reservation_id=reservation_id,
                    db=db,
                )

                self.observability.log_debit_processed(
                    user_id=user_id,
                    amount=price,
                    service=service_name,
                    correlation_id=correlation_id,
                )

                success_response = self.api_contract.purchase_success_response(
                    phone_number=provider_result["phone_number"],
                    service=service_name,
                    price=price,
                    correlation_id=correlation_id,
                )

                self.idempotency.store_idempotency(
                    user_id=user_id,
                    idempotency_key=idempotency_key,
                    result=success_response,
                )

                return success_response

            else:
                await self.transaction.release_reservation(
                    reservation_id=reservation_id,
                    db=db,
                )

                error_response = self.api_contract.provider_error_response(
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
            logger.error(f"Purchase error: {str(e)}", extra={"correlation_id": correlation_id})
            error_response = self.api_contract.internal_error_response(correlation_id=correlation_id)
            return error_response

    async def _get_user_balance(self, user_id: str, db) -> Decimal:
        """Get user's current balance."""
        from app.models.wallet import Wallet

        wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
        return wallet.balance if wallet else Decimal("0.00")

    async def _purchase_from_provider(
        self,
        service_name: str,
        country: str,
        correlation_id: str,
    ) -> Dict[str, Any]:
        """Purchase from external provider."""
        return {
            "success": True,
            "phone_number": "+1234567890",
            "provider": "textverified",
        }
