"""Regression tests for wallet purchase affordability at cent boundaries."""

from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from app.models.user import User
from app.services.balance_service import BalanceService


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("balance", "price", "expected", "shortfall"),
    [
        ("0.91", "0.90", True, None),
        ("0.90", "0.90", True, None),
        ("0.89", "0.90", False, 0.01),
        ("0.00", "0.90", False, 0.90),
    ],
)
async def test_purchase_affordability_uses_exact_wallet_cents(
    balance, price, expected, shortfall
):
    db = MagicMock()
    user = User(
        id="balance-boundary-user",
        email="boundary@example.com",
        is_admin=False,
        credits=Decimal(balance),
    )
    db.query.return_value.filter.return_value.first.return_value = user

    result = await BalanceService.check_sufficient_balance(
        user.id, float(Decimal(price)), db
    )

    assert result["sufficient"] is expected
    assert result["current_balance"] == float(Decimal(balance))
    assert result["required"] == float(Decimal(price))
    if shortfall is None:
        assert "shortfall" not in result
    else:
        assert result["shortfall"] == pytest.approx(shortfall)


@pytest.mark.asyncio
async def test_purchase_affordability_does_not_consult_payment_provider_minimums():
    """Purchase eligibility depends on spendable balance, not deposit rail rules."""
    db = MagicMock()
    user = User(
        id="existing-balance-user",
        email="existing@example.com",
        is_admin=False,
        credits=Decimal("0.91"),
    )
    db.query.return_value.filter.return_value.first.return_value = user

    result = await BalanceService.check_sufficient_balance(user.id, 0.90, db)

    assert result["sufficient"] is True
    assert result["current_balance"] == 0.91
    assert result["required"] == 0.90
