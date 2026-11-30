"""Database-backed regression for single verification wallet spending."""

from decimal import Decimal
from unittest.mock import patch

import pytest

from app.models.balance_transaction import BalanceTransaction
from app.services.balance_service import BalanceService


@pytest.mark.asyncio
async def test_existing_wallet_balance_purchases_ninety_cent_service_without_top_up(
    db, test_user, test_verification
):
    test_user.credits = Decimal("0.91")
    test_verification.cost = Decimal("0.90")
    db.commit()

    affordability = await BalanceService.check_sufficient_balance(
        test_user.id, 0.90, db
    )
    assert affordability["sufficient"] is True

    def close_scheduled_coroutine(coroutine):
        coroutine.close()

    with patch("asyncio.create_task", side_effect=close_scheduled_coroutine):
        success, error = await BalanceService.deduct_credits_for_verification(
            db=db,
            user=test_user,
            verification=test_verification,
            cost=0.90,
            service_name="test-service",
            country_code="US",
        )

    assert success is True
    assert error is None
    db.commit()
    db.refresh(test_user)
    assert test_user.credits == Decimal("0.01")

    debit = (
        db.query(BalanceTransaction)
        .filter(
            BalanceTransaction.user_id == test_user.id,
            BalanceTransaction.type == "debit",
        )
        .one()
    )
    assert debit.amount == Decimal("-0.90")
    assert debit.balance_after == Decimal("0.01")
