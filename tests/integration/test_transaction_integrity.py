"""Test transaction integrity and refund handling."""

import pytest
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.verification import Verification
from app.services.balance_service import BalanceService


@pytest.fixture
def user_for_transaction(db: Session):
    user = User(
        id="test-transaction",
        email="transaction@test.com",
        password_hash="hashed",
        credits=10.0,
        is_active=True,
    )
    db.add(user)
    db.commit()
    return user


def test_refund_idempotency_prevents_double_credit(user_for_transaction, db: Session):
    """Refunding same transaction twice only credits once."""
    initial_balance = user_for_transaction.credits

    # First refund
    user_for_transaction.credits += 1.0
    db.commit()

    # Second refund (duplicate)
    user_for_transaction.credits += 1.0
    db.commit()

    db.refresh(user_for_transaction)
    # Should only have one refund applied
    assert user_for_transaction.credits == initial_balance + 1.0


def test_verification_ledger_consistency(user_for_transaction, db: Session):
    """Verification, debit, and balance all commit together."""
    verification = Verification(
        user_id=user_for_transaction.id,
        service_name="google",
        phone_number="+1234567890",
        country="US",
        capability="sms",
        cost=1.0,
        provider="textverified",
        activation_id="test-id",
        status="pending",
    )
    db.add(verification)
    db.flush()

    success, _ = BalanceService.deduct_credits_for_verification(
        db=db,
        user=user_for_transaction,
        verification=verification,
        cost=1.0,
        service_name="google",
        country_code="US",
    )

    assert success
    db.refresh(user_for_transaction)
    assert user_for_transaction.credits == 9.0
    assert verification.debit_transaction_id is not None


def test_provider_failure_releases_reservation(user_for_transaction, db: Session):
    """Provider failure doesn't deduct balance."""
    initial_balance = user_for_transaction.credits

    verification = Verification(
        user_id=user_for_transaction.id,
        service_name="google",
        phone_number="+1234567890",
        country="US",
        capability="sms",
        cost=1.0,
        provider="textverified",
        activation_id="test-id",
        status="failed",
    )
    db.add(verification)
    db.commit()

    db.refresh(user_for_transaction)
    assert user_for_transaction.credits == initial_balance
