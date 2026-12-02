"""Integration tests for Phase 3 - Purchase, Payment, Area Code, Wizard."""

import pytest
from decimal import Decimal
from unittest.mock import patch, AsyncMock

from app.services.purchase_integration_service import PurchaseIntegrationService
from app.services.payment_integration_service import PaymentIntegrationService
from app.services.area_code_affordability_service import AreaCodeAffordabilityService


class TestPurchaseIntegration:
    """Test purchase integration with E-H workstreams."""

    @pytest.mark.asyncio
    async def test_purchase_with_sufficient_balance(self):
        """Test purchase succeeds with sufficient balance."""
        service = PurchaseIntegrationService()

        with patch.object(service, "_get_user_balance", return_value=Decimal("10.00")):
            with patch.object(
                service, "_purchase_from_provider", return_value={"success": True, "phone_number": "+1234567890"}
            ):
                result = await service.process_purchase(
                    user_id="user_123",
                    service_name="WhatsApp",
                    country="US",
                    price=Decimal("0.90"),
                    idempotency_key="key_123",
                    db=None,
                )

                assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_purchase_with_insufficient_balance(self):
        """Test purchase fails with insufficient balance."""
        service = PurchaseIntegrationService()

        with patch.object(service, "_get_user_balance", return_value=Decimal("0.50")):
            result = await service.process_purchase(
                user_id="user_123",
                service_name="WhatsApp",
                country="US",
                price=Decimal("0.90"),
                idempotency_key="key_123",
                db=None,
            )

            assert result["reason"] == "insufficient_balance"

    @pytest.mark.asyncio
    async def test_purchase_idempotency(self):
        """Test purchase idempotency prevents duplicates."""
        service = PurchaseIntegrationService()

        with patch.object(service.idempotency, "check_idempotency", return_value={"status": "success"}):
            result = await service.process_purchase(
                user_id="user_123",
                service_name="WhatsApp",
                country="US",
                price=Decimal("0.90"),
                idempotency_key="key_123",
                db=None,
            )

            assert result["status"] == "success"


class TestPaymentIntegration:
    """Test payment integration with E-H workstreams."""

    @pytest.mark.asyncio
    async def test_payment_success(self):
        """Test successful payment processing."""
        service = PaymentIntegrationService()

        with patch.object(service, "_charge_provider", return_value={"success": True, "transaction_id": "txn_123"}):
            result = await service.process_payment(
                user_id="user_123",
                amount=Decimal("25.00"),
                method="paystack",
                idempotency_key="key_123",
                db=None,
            )

            assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_payment_invalid_amount(self):
        """Test payment with invalid amount."""
        service = PaymentIntegrationService()

        result = await service.process_payment(
            user_id="user_123",
            amount=Decimal("0.00"),
            method="paystack",
            idempotency_key="key_123",
            db=None,
        )

        assert result["reason"] == "invalid_amount"

    @pytest.mark.asyncio
    async def test_payment_idempotency(self):
        """Test payment idempotency."""
        service = PaymentIntegrationService()

        with patch.object(service.idempotency, "check_idempotency", return_value={"status": "success"}):
            result = await service.process_payment(
                user_id="user_123",
                amount=Decimal("25.00"),
                method="paystack",
                idempotency_key="key_123",
                db=None,
            )

            assert result["status"] == "success"


class TestAreaCodeAffordability:
    """Test area code affordability checking."""

    @pytest.mark.asyncio
    async def test_afford_both_service_and_area_code(self):
        """Test user can afford both service and area code."""
        result = await AreaCodeAffordabilityService.check_area_code_affordability(
            user_balance=Decimal("10.00"),
            service_price=Decimal("0.90"),
        )

        assert result["allowed"] is True
        assert result["charge_area_code"] is True
        assert result["total_charge"] == Decimal("1.15")

    @pytest.mark.asyncio
    async def test_afford_service_only(self):
        """Test user can afford service but not area code."""
        result = await AreaCodeAffordabilityService.check_area_code_affordability(
            user_balance=Decimal("0.95"),
            service_price=Decimal("0.90"),
        )

        assert result["allowed"] is True
        assert result["charge_area_code"] is False
        assert result["total_charge"] == Decimal("0.90")

    @pytest.mark.asyncio
    async def test_cannot_afford_service(self):
        """Test user cannot afford service."""
        result = await AreaCodeAffordabilityService.check_area_code_affordability(
            user_balance=Decimal("0.50"),
            service_price=Decimal("0.90"),
        )

        assert result["allowed"] is False
        assert result["shortfall"] == Decimal("0.40")

    def test_area_code_charge_constant(self):
        """Test area code charge is correct."""
        charge = AreaCodeAffordabilityService.get_area_code_charge()
        assert charge == Decimal("0.25")
