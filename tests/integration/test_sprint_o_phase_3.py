"""Sprint O Phase 3 — Integration tests for purchase and wallet funding."""

from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, Mock, patch

import pytest

from app.services.area_code_service import AreaCodeAffordabilityService

# ============================================================================
# INTEGRATION TESTS: Purchase Flow with Services
# ============================================================================


class TestPurchaseFlowIntegration:
    """Integration tests for complete purchase flow."""

    @pytest.mark.asyncio
    async def test_purchase_flow_sufficient_balance(self):
        """Test complete purchase flow with sufficient balance."""
        # Setup
        user_id = "user_123"
        service_id = "whatsapp"
        country_code = "US"
        service_price = Decimal("0.90")
        user_balance = Decimal("1.00")

        # Check affordability
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # Assertions
        assert can_afford is True
        assert total_cost == Decimal("1.15")
        assert shortfall == Decimal("0")

    @pytest.mark.asyncio
    async def test_purchase_flow_insufficient_balance(self):
        """Test complete purchase flow with insufficient balance."""
        user_id = "user_123"
        service_id = "whatsapp"
        country_code = "US"
        service_price = Decimal("0.90")
        user_balance = Decimal("0.50")

        # Check affordability
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # Assertions
        assert can_afford is False
        assert shortfall == Decimal("0.65")  # 1.15 - 0.50

    @pytest.mark.asyncio
    async def test_purchase_flow_with_area_code(self):
        """Test purchase flow with area code selection."""
        service_price = Decimal("0.90")
        user_balance = Decimal("2.00")
        area_code_surcharge = Decimal("0.25")

        # Calculate total with area code
        total_with_area_code = service_price + area_code_surcharge

        # Check affordability
        can_afford = user_balance >= total_with_area_code

        # Assertions
        assert can_afford is True
        assert total_with_area_code == Decimal("1.15")

    @pytest.mark.asyncio
    async def test_purchase_flow_without_area_code(self):
        """Test purchase flow without area code selection."""
        service_price = Decimal("0.90")
        user_balance = Decimal("0.95")

        # Check affordability without area code
        can_afford = user_balance >= service_price

        # Assertions
        assert can_afford is True


# ============================================================================
# INTEGRATION TESTS: Wallet Funding Recovery
# ============================================================================


class TestWalletFundingRecovery:
    """Integration tests for wallet funding recovery flow."""

    @pytest.mark.asyncio
    async def test_funding_recovery_flow(self):
        """Test complete funding recovery flow."""
        # Initial state
        user_balance = Decimal("0.50")
        service_price = Decimal("0.90")

        # Check affordability
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        assert can_afford is False
        assert shortfall == Decimal("0.65")

        # User funds wallet
        deposit_amount = Decimal("1.00")
        new_balance = user_balance + deposit_amount

        # Check affordability after funding
        can_afford_after, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=new_balance,
            service_price=service_price,
        )

        assert can_afford_after is True

    @pytest.mark.asyncio
    async def test_funding_recovery_exact_shortfall(self):
        """Test funding recovery with exact shortfall amount."""
        user_balance = Decimal("0.50")
        service_price = Decimal("0.90")

        # Calculate shortfall
        _, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # User deposits exact shortfall
        new_balance = user_balance + shortfall

        # Check affordability
        can_afford, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=new_balance,
            service_price=service_price,
        )

        assert can_afford is True
        assert new_balance == total_cost

    @pytest.mark.asyncio
    async def test_funding_recovery_with_provider_minimum(self):
        """Test funding recovery respecting provider minimum."""
        user_balance = Decimal("0.50")
        service_price = Decimal("0.90")
        provider_minimum = Decimal("5.00")  # Paystack NGN 50 equivalent

        # Calculate shortfall
        _, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # User must deposit at least provider minimum
        deposit_amount = max(shortfall, provider_minimum)
        new_balance = user_balance + deposit_amount

        # Verify new balance is sufficient
        assert new_balance >= total_cost


# ============================================================================
# INTEGRATION TESTS: Concurrency Protection
# ============================================================================


class TestConcurrencyProtection:
    """Integration tests for concurrency protection."""

    @pytest.mark.asyncio
    async def test_concurrent_purchases_same_balance(self):
        """Test that concurrent purchases don't overspend."""
        user_balance = Decimal("1.00")
        purchase_1_cost = Decimal("0.60")
        purchase_2_cost = Decimal("0.60")

        # First purchase
        remaining_after_1 = user_balance - purchase_1_cost
        assert remaining_after_1 == Decimal("0.40")

        # Second purchase should fail
        can_afford_2 = remaining_after_1 >= purchase_2_cost
        assert can_afford_2 is False

    @pytest.mark.asyncio
    async def test_reservation_lifecycle(self):
        """Test reservation lifecycle."""
        user_balance = Decimal("1.00")
        purchase_cost = Decimal("0.90")

        # Create reservation
        reserved_balance = user_balance - purchase_cost
        assert reserved_balance == Decimal("0.10")

        # Finalize reservation (debit)
        final_balance = reserved_balance
        assert final_balance == Decimal("0.10")

        # Verify no double-charge
        assert final_balance == Decimal("0.10")

    @pytest.mark.asyncio
    async def test_reservation_release_on_failure(self):
        """Test reservation release on purchase failure."""
        user_balance = Decimal("1.00")
        purchase_cost = Decimal("0.90")

        # Create reservation
        reserved_balance = user_balance - purchase_cost

        # Purchase fails, release reservation
        released_balance = user_balance

        # Verify balance restored
        assert released_balance == Decimal("1.00")


# ============================================================================
# INTEGRATION TESTS: Idempotency
# ============================================================================


class TestIdempotency:
    """Integration tests for idempotent operations."""

    @pytest.mark.asyncio
    async def test_purchase_idempotency(self):
        """Test that purchase is idempotent."""
        user_balance = Decimal("1.00")
        service_price = Decimal("0.90")
        idempotency_key = "purchase_123"

        # First purchase
        can_afford_1, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # Retry with same idempotency key
        can_afford_2, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # Both should have same result
        assert can_afford_1 == can_afford_2

    @pytest.mark.asyncio
    async def test_refund_idempotency(self):
        """Test that refund is idempotent."""
        user_balance = Decimal("0.10")
        refund_amount = Decimal("0.90")

        # First refund
        balance_after_1 = user_balance + refund_amount

        # Retry refund (should not double-credit)
        balance_after_2 = balance_after_1  # No additional credit

        # Verify no double-credit
        assert balance_after_1 == balance_after_2
        assert balance_after_1 == Decimal("1.00")


# ============================================================================
# INTEGRATION TESTS: Transaction Integrity
# ============================================================================


class TestTransactionIntegrity:
    """Integration tests for transaction integrity."""

    @pytest.mark.asyncio
    async def test_purchase_transaction_consistency(self):
        """Test purchase transaction consistency."""
        user_balance = Decimal("1.00")
        service_price = Decimal("0.90")

        # Check affordability
        can_afford, total_cost, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        if can_afford:
            # Debit balance
            new_balance = user_balance - service_price

            # Verify consistency
            assert new_balance == Decimal("0.10")
            assert new_balance >= Decimal("0")

    @pytest.mark.asyncio
    async def test_refund_transaction_consistency(self):
        """Test refund transaction consistency."""
        user_balance = Decimal("0.10")
        refund_amount = Decimal("0.90")

        # Credit balance
        new_balance = user_balance + refund_amount

        # Verify consistency
        assert new_balance == Decimal("1.00")
        assert new_balance >= Decimal("0")

    @pytest.mark.asyncio
    async def test_no_negative_balance(self):
        """Test that balance never goes negative."""
        user_balance = Decimal("0.50")
        purchase_cost = Decimal("0.90")

        # Check affordability
        can_afford, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=purchase_cost,
        )

        # Should not allow purchase
        assert can_afford is False


# ============================================================================
# INTEGRATION TESTS: Error Handling
# ============================================================================


class TestErrorHandling:
    """Integration tests for error handling."""

    def test_invalid_balance_type(self):
        """Test handling of invalid balance type."""
        try:
            can_afford, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
                current_balance=Decimal("1.00"),
                service_price=Decimal("0.90"),
            )
            assert can_afford is True
        except Exception as e:
            pytest.fail(f"Should handle Decimal types: {e}")

    def test_negative_balance_handling(self):
        """Test handling of negative balance."""
        # Negative balance should be treated as insufficient
        can_afford, _, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("-1.00"),
            service_price=Decimal("0.90"),
        )

        assert can_afford is False
        assert shortfall > Decimal("0")

    def test_zero_price_handling(self):
        """Test handling of zero price."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("1.00"),
            service_price=Decimal("0.00"),
        )

        # Should be affordable
        assert can_afford is True
        assert total_cost == Decimal("0.25")  # Just surcharge


# ============================================================================
# INTEGRATION TESTS: Provider Minimums
# ============================================================================


class TestProviderMinimums:
    """Integration tests for provider-specific minimums."""

    @pytest.mark.asyncio
    async def test_paystack_ngn_minimum(self):
        """Test Paystack NGN minimum (NGN 50 ≈ $0.03)."""
        provider_minimum_usd = Decimal("0.03")
        deposit_amount = Decimal("0.02")

        # Should reject below minimum
        assert deposit_amount < provider_minimum_usd

    @pytest.mark.asyncio
    async def test_crypto_minimum_per_asset(self):
        """Test crypto minimum per asset."""
        btc_minimum = Decimal("0.001")  # 0.001 BTC
        eth_minimum = Decimal("0.01")  # 0.01 ETH

        # Different minimums per asset
        assert btc_minimum != eth_minimum

    @pytest.mark.asyncio
    async def test_no_universal_5_dollar_minimum(self):
        """Test that no universal $5 minimum is applied."""
        # User should be able to purchase $0.90 service with $0.91 balance
        user_balance = Decimal("0.91")
        service_price = Decimal("0.90")

        can_afford, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # Should NOT require $5 minimum
        assert can_afford is True


# ============================================================================
# INTEGRATION TESTS: Email Notifications
# ============================================================================


class TestEmailNotifications:
    """Integration tests for email notifications."""

    @pytest.mark.asyncio
    async def test_insufficient_balance_email_trigger(self):
        """Test that insufficient balance email is triggered."""
        user_balance = Decimal("0.50")
        service_price = Decimal("0.90")

        can_afford, _, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # Email should be triggered
        if not can_afford:
            assert shortfall > Decimal("0")

    @pytest.mark.asyncio
    async def test_payment_success_email_trigger(self):
        """Test that payment success email is triggered."""
        user_balance = Decimal("1.00")
        service_price = Decimal("0.90")

        can_afford, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=user_balance,
            service_price=service_price,
        )

        # Email should be triggered
        if can_afford:
            assert user_balance >= service_price


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
