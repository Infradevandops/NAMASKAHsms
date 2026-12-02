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
async def test_purchase_affordability_uses_exact_wallet_cents(balance, price, expected, shortfall):
    db = MagicMock()
    user = User(
        id="balance-boundary-user",
        email="boundary@example.com",
        is_admin=False,
        credits=Decimal(balance),
    )
    db.query.return_value.filter.return_value.first.return_value = user

    result = await BalanceService.check_sufficient_balance(user.id, float(Decimal(price)), db)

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


@pytest.mark.asyncio
async def test_deducting_ninety_cents_from_ninety_one_cents_leaves_one_cent():
    from unittest.mock import AsyncMock, MagicMock, patch

    db = MagicMock()
    user = User(
        id="debit-boundary-user",
        email="debit@example.com",
        is_admin=False,
        credits=Decimal("0.91"),
    )
    verification = MagicMock()
    verification.id = "verification-boundary"
    verification.phone_number = "+15550000000"

    # Mock the user query to return our user object
    db.query.return_value.filter.return_value.first.return_value = user

    # Mock the cache.set to return True (simulating first reservation attempt)
    # and cache.delete to do nothing
    cache_mock = MagicMock()
    cache_mock.set = AsyncMock(return_value=True)
    cache_mock.delete = AsyncMock()

    def close_scheduled_coroutine(coroutine):
        coroutine.close()

    with (
        patch(
            "app.services.verification_status_service.mark_verification_failed",
            new=AsyncMock(),
        ),
        patch("app.core.unified_cache.cache", cache_mock),
        patch("asyncio.create_task", side_effect=close_scheduled_coroutine),
    ):
        success, error = await BalanceService.deduct_credits_for_verification(
            db=db,
            user=user,
            verification=verification,
            cost=0.90,
            service_name="test-service",
            country_code="US",
        )

    assert success is True, f"Expected success, got error: {error}"
    assert error is None
    assert user.credits == Decimal("0.01")
    db.flush.assert_called_once()
    db.execute.assert_called_once()
