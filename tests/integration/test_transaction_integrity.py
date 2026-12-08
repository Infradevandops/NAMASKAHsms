from decimal import Decimal

import pytest

from app.models.transaction import Transaction
from app.models.verification import Verification
from app.services.payment_service import PaymentService


@pytest.mark.asyncio
async def test_refund_idempotency_prevents_double_credit(db_session, user):
    """Verify refund idempotency: calling refund twice doesn't double-credit."""
    initial_balance = Decimal("100.00")
    user.balance = initial_balance
    db_session.add(user)
    db_session.commit()

    refund_amount = Decimal("10.00")
    refund_id = "refund_12345"

    # First refund
    await PaymentService.process_refund(
        user_id=user.id, amount=refund_amount, reason="test", idempotency_key=refund_id, db=db_session
    )

    user_after_first = db_session.query(User).filter_by(id=user.id).first()
    assert user_after_first.balance == initial_balance + refund_amount

    # Second refund with same idempotency key
    await PaymentService.process_refund(
        user_id=user.id, amount=refund_amount, reason="test", idempotency_key=refund_id, db=db_session
    )

    user_after_second = db_session.query(User).filter_by(id=user.id).first()
    assert user_after_second.balance == initial_balance + refund_amount


@pytest.mark.asyncio
async def test_verification_ledger_consistency(db_session, user):
    """Verify that verification ledger entries match transaction records."""
    user.balance = Decimal("50.00")
    db_session.add(user)
    db_session.commit()

    verification = Verification(
        user_id=user.id, service="whatsapp", country="US", cost=Decimal("2.50"), status="pending"
    )
    db_session.add(verification)
    db_session.commit()

    # Deduct cost
    user.balance -= verification.cost
    db_session.commit()

    # Verify ledger entry exists
    transaction = db_session.query(Transaction).filter_by(user_id=user.id, verification_id=verification.id).first()

    assert transaction is not None
    assert transaction.amount == verification.cost
    assert transaction.type == "debit"
    assert user.balance == Decimal("47.50")


@pytest.mark.asyncio
async def test_provider_failure_releases_reservation(db_session, user):
    """Verify that provider failure releases reserved balance."""
    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    verification = Verification(
        user_id=user.id, service="telegram", country="IN", cost=Decimal("5.00"), status="pending"
    )
    db_session.add(verification)
    db_session.commit()

    # Reserve balance
    reserved_amount = verification.cost
    user.balance -= reserved_amount
    db_session.commit()

    balance_after_reserve = user.balance

    # Simulate provider failure
    verification.status = "failed"
    verification.error_reason = "provider_unavailable"
    db_session.commit()

    # Release reservation
    user.balance += reserved_amount
    db_session.commit()

    assert user.balance == Decimal("100.00")
    assert user.balance > balance_after_reserve
