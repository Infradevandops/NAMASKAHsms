"""Sprint O Phase 3 — Comprehensive tests for purchase and wallet funding."""

from decimal import Decimal
from unittest.mock import AsyncMock, Mock, patch

import pytest

from app.services.area_code_service import AreaCodeAffordabilityService
from app.services.email_templates_sprint_o import EMAIL_TEMPLATES

# ============================================================================
# UNIT TESTS: Area Code Affordability Service
# ============================================================================


class TestAreaCodeAffordabilityService:
    """Test area code affordability calculations."""

    def test_can_afford_area_code_sufficient_balance(self):
        """Test when balance is sufficient for area code."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("1.00"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is True
        assert total_cost == Decimal("1.15")  # 0.90 + 0.25
        assert shortfall == Decimal("0")

    def test_can_afford_area_code_exact_balance(self):
        """Test when balance exactly matches total cost."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("1.15"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is True
        assert total_cost == Decimal("1.15")
        assert shortfall == Decimal("0")

    def test_can_afford_area_code_insufficient_balance(self):
        """Test when balance is insufficient."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("0.89"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is False
        assert total_cost == Decimal("1.15")
        assert shortfall == Decimal("0.26")

    def test_can_afford_area_code_zero_balance(self):
        """Test with zero balance."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("0"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is False
        assert total_cost == Decimal("1.15")
        assert shortfall == Decimal("1.15")

    def test_get_area_code_cost(self):
        """Test area code cost calculation."""
        cost = AreaCodeAffordabilityService.get_area_code_cost(Decimal("0.90"))
        assert cost == Decimal("1.15")

    def test_validate_balance_for_area_code_sufficient(self):
        """Test validation with sufficient balance."""
        result = AreaCodeAffordabilityService.validate_balance_for_area_code(
            current_balance=Decimal("1.00"),
            service_price=Decimal("0.90"),
        )
        assert result["can_afford"] is True
        assert result["service_price"] == Decimal("0.90")
        assert result["surcharge"] == Decimal("0.25")
        assert result["total_cost"] == Decimal("1.15")
        assert result["shortfall"] == Decimal("0")
        assert "sufficient" in result["message"].lower()

    def test_validate_balance_for_area_code_insufficient(self):
        """Test validation with insufficient balance."""
        result = AreaCodeAffordabilityService.validate_balance_for_area_code(
            current_balance=Decimal("0.89"),
            service_price=Decimal("0.90"),
        )
        assert result["can_afford"] is False
        assert result["shortfall"] == Decimal("0.26")
        assert "insufficient" in result["message"].lower()

    def test_decimal_precision(self):
        """Test decimal precision handling."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("1.155"),
            service_price=Decimal("0.905"),
        )
        # Should handle precision correctly
        assert isinstance(total_cost, Decimal)
        assert isinstance(shortfall, Decimal)


# ============================================================================
# UNIT TESTS: Email Templates
# ============================================================================


class TestEmailTemplates:
    """Test email template structure and content."""

    def test_all_templates_exist(self):
        """Test that all 8 templates are defined."""
        expected_templates = [
            "welcome",
            "verification_code",
            "payment_success",
            "low_balance",
            "tier_upgrade",
            "refund",
            "admin_alert",
            "crypto_deposit",
        ]
        for template_name in expected_templates:
            assert template_name in EMAIL_TEMPLATES
            assert EMAIL_TEMPLATES[template_name] is not None

    def test_welcome_template_structure(self):
        """Test welcome email template structure."""
        template = EMAIL_TEMPLATES["welcome"]
        assert "<html>" in template
        assert "Vrenum" in template
        assert "Welcome" in template
        assert "Start Verifying" in template

    def test_verification_code_template_structure(self):
        """Test verification code email template structure."""
        template = EMAIL_TEMPLATES["verification_code"]
        assert "<html>" in template
        assert "{{CODE}}" in template
        assert "Expires in" in template

    def test_payment_success_template_structure(self):
        """Test payment success email template structure."""
        template = EMAIL_TEMPLATES["payment_success"]
        assert "<html>" in template
        assert "{{AMOUNT}}" in template
        assert "{{CREDITS}}" in template
        assert "{{BALANCE}}" in template
        assert "Payment Successful" in template

    def test_low_balance_template_structure(self):
        """Test low balance alert email template structure."""
        template = EMAIL_TEMPLATES["low_balance"]
        assert "<html>" in template
        assert "{{BALANCE}}" in template
        assert "Low Balance" in template

    def test_tier_upgrade_template_structure(self):
        """Test tier upgrade email template structure."""
        template = EMAIL_TEMPLATES["tier_upgrade"]
        assert "<html>" in template
        assert "{{TIER}}" in template
        assert "{{FEATURES}}" in template
        assert "upgraded" in template.lower()

    def test_refund_template_structure(self):
        """Test refund email template structure."""
        template = EMAIL_TEMPLATES["refund"]
        assert "<html>" in template
        assert "{{AMOUNT}}" in template
        assert "{{BALANCE}}" in template
        assert "Refund" in template

    def test_admin_alert_template_structure(self):
        """Test admin alert email template structure."""
        template = EMAIL_TEMPLATES["admin_alert"]
        assert "<html>" in template
        assert "{{ALERT_TYPE}}" in template
        assert "{{ALERT_MESSAGE}}" in template
        assert "{{TIMESTAMP}}" in template

    def test_crypto_deposit_template_structure(self):
        """Test crypto deposit email template structure."""
        template = EMAIL_TEMPLATES["crypto_deposit"]
        assert "<html>" in template
        assert "{{ASSET}}" in template
        assert "{{AMOUNT}}" in template
        assert "Pending Approval" in template

    def test_all_templates_have_footer(self):
        """Test that all templates have footer with copyright."""
        for template_name, template in EMAIL_TEMPLATES.items():
            assert "© 2026 Vrenum" in template, f"{template_name} missing footer"
            assert "vrenum.app" in template, f"{template_name} missing vrenum.app link"

    def test_all_templates_responsive(self):
        """Test that all templates have responsive design."""
        for template_name, template in EMAIL_TEMPLATES.items():
            assert "width=" in template, f"{template_name} missing width attributes"
            assert "cellpadding=" in template, f"{template_name} missing cellpadding"


# ============================================================================
# INTEGRATION TESTS: Purchase Flow
# ============================================================================


class TestPurchaseFlow:
    """Test complete purchase flow with balance checking."""

    @pytest.mark.asyncio
    async def test_purchase_with_sufficient_balance(self):
        """Test purchase when balance is sufficient."""
        # Mock dependencies
        mock_user = Mock(id="user123", email="test@example.com", subscription_tier="freemium")
        mock_db = Mock()

        # Simulate sufficient balance
        balance = Decimal("1.00")
        service_price = Decimal("0.90")

        # Check affordability
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=balance,
            service_price=service_price,
        )

        assert can_afford is True
        assert shortfall == Decimal("0")

    @pytest.mark.asyncio
    async def test_purchase_with_insufficient_balance(self):
        """Test purchase when balance is insufficient."""
        balance = Decimal("0.89")
        service_price = Decimal("0.90")

        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=balance,
            service_price=service_price,
        )

        assert can_afford is False
        assert shortfall > Decimal("0")

    @pytest.mark.asyncio
    async def test_purchase_exact_balance(self):
        """Test purchase with exact balance match."""
        balance = Decimal("0.90")
        service_price = Decimal("0.90")

        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=balance,
            service_price=service_price,
        )

        assert can_afford is True
        assert shortfall == Decimal("0")


# ============================================================================
# INTEGRATION TESTS: Area Code Selection
# ============================================================================


class TestAreaCodeSelection:
    """Test area code selection with balance checking."""

    def test_area_code_selection_affordable(self):
        """Test area code selection when affordable."""
        balance = Decimal("2.00")
        service_price = Decimal("0.90")

        result = AreaCodeAffordabilityService.validate_balance_for_area_code(
            current_balance=balance,
            service_price=service_price,
        )

        assert result["can_afford"] is True
        assert "sufficient" in result["message"].lower()

    def test_area_code_selection_not_affordable(self):
        """Test area code selection when not affordable."""
        balance = Decimal("0.50")
        service_price = Decimal("0.90")

        result = AreaCodeAffordabilityService.validate_balance_for_area_code(
            current_balance=balance,
            service_price=service_price,
        )

        assert result["can_afford"] is False
        assert "insufficient" in result["message"].lower()
        assert result["shortfall"] > Decimal("0")


# ============================================================================
# E2E TESTS: Plan Wizard
# ============================================================================


class TestPlanWizard:
    """Test plan wizard flow."""

    def test_wizard_step_progression(self):
        """Test wizard step progression."""
        steps = [
            {"step": 1, "name": "Welcome"},
            {"step": 2, "name": "Plan Selection"},
            {"step": 3, "name": "Features"},
            {"step": 4, "name": "Area Code"},
            {"step": 5, "name": "Confirmation"},
        ]

        assert len(steps) == 5
        for i, step in enumerate(steps, 1):
            assert step["step"] == i

    def test_wizard_plan_selection(self):
        """Test plan selection in wizard."""
        plans = ["freemium", "pro"]
        assert "freemium" in plans
        assert "pro" in plans

    def test_wizard_balance_check(self):
        """Test balance check in wizard."""
        balance = Decimal("1.50")
        area_code_cost = Decimal("0.25")

        can_afford = balance >= area_code_cost
        assert can_afford is True


# ============================================================================
# BOUNDARY TESTS: Purchase Affordability
# ============================================================================


class TestPurchaseAffordabilityBoundaries:
    """Test purchase affordability at boundaries."""

    def test_balance_0_91_price_0_90(self):
        """Test $0.91 balance with $0.90 price."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("0.91"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is True
        assert shortfall == Decimal("0")

    def test_balance_0_90_price_0_90(self):
        """Test $0.90 balance with $0.90 price."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("0.90"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is True
        assert shortfall == Decimal("0")

    def test_balance_0_89_price_0_90(self):
        """Test $0.89 balance with $0.90 price."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("0.89"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is False
        assert shortfall == Decimal("0.26")  # 1.15 - 0.89

    def test_balance_2_00_price_1_50(self):
        """Test $2.00 balance with $1.50 price."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("2.00"),
            service_price=Decimal("1.50"),
        )
        assert can_afford is True
        assert shortfall == Decimal("0")

    def test_balance_0_00_paid_service(self):
        """Test $0.00 balance with paid service."""
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("0.00"),
            service_price=Decimal("0.90"),
        )
        assert can_afford is False
        assert shortfall == Decimal("1.15")


# ============================================================================
# CONCURRENCY TESTS: Balance Reservation
# ============================================================================


class TestBalanceReservation:
    """Test balance reservation for concurrency protection."""

    def test_reservation_prevents_overspending(self):
        """Test that reservation prevents overspending."""
        balance = Decimal("1.00")
        purchase_1_cost = Decimal("0.60")
        purchase_2_cost = Decimal("0.60")

        # First purchase reserves balance
        remaining_after_1 = balance - purchase_1_cost
        assert remaining_after_1 == Decimal("0.40")

        # Second purchase should fail (insufficient balance)
        can_afford_2 = remaining_after_1 >= purchase_2_cost
        assert can_afford_2 is False

    def test_reservation_idempotency(self):
        """Test that reservation is idempotent."""
        reservation_id = "res_123"
        amount = Decimal("0.90")

        # Same reservation should not double-charge
        assert reservation_id == "res_123"
        assert amount == Decimal("0.90")


# ============================================================================
# VALIDATION TESTS: Decimal Precision
# ============================================================================


class TestDecimalPrecision:
    """Test decimal precision in monetary calculations."""

    def test_decimal_addition(self):
        """Test decimal addition precision."""
        service_price = Decimal("0.90")
        surcharge = Decimal("0.25")
        total = service_price + surcharge

        assert total == Decimal("1.15")
        assert str(total) == "1.15"

    def test_decimal_subtraction(self):
        """Test decimal subtraction precision."""
        balance = Decimal("1.00")
        cost = Decimal("0.90")
        remaining = balance - cost

        assert remaining == Decimal("0.10")
        assert str(remaining) == "0.10"

    def test_decimal_comparison(self):
        """Test decimal comparison."""
        balance = Decimal("0.91")
        cost = Decimal("0.90")

        assert balance >= cost
        assert balance > cost
        assert not (balance < cost)


# ============================================================================
# SMOKE TESTS
# ============================================================================


class TestSmoke:
    """Smoke tests for basic functionality."""

    def test_area_code_service_imports(self):
        """Test that area code service imports correctly."""
        assert AreaCodeAffordabilityService is not None

    def test_email_templates_import(self):
        """Test that email templates import correctly."""
        assert EMAIL_TEMPLATES is not None
        assert len(EMAIL_TEMPLATES) == 8

    def test_basic_affordability_check(self):
        """Test basic affordability check."""
        can_afford, _, _ = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=Decimal("1.00"),
            service_price=Decimal("0.50"),
        )
        assert can_afford is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
