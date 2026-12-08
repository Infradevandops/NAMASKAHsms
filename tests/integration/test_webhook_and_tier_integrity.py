from decimal import Decimal

import pytest

from app.models.transaction import Transaction
from app.models.webhook_event import WebhookEvent
from app.services.webhook_service import WebhookService


@pytest.mark.asyncio
async def test_webhook_idempotency_prevents_duplicate_processing(db_session, user):
    """Verify webhook idempotency: same event ID processed only once."""
    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    webhook_id = "evt_12345"
    payload = {
        "event": "payment.success",
        "user_id": user.id,
        "amount": Decimal("50.00"),
    }

    # First webhook
    await WebhookService.process_webhook(event_id=webhook_id, payload=payload, db=db_session)

    user_after_first = db_session.query(User).filter_by(id=user.id).first()
    assert user_after_first.balance == Decimal("150.00")

    # Second webhook with same ID
    await WebhookService.process_webhook(event_id=webhook_id, payload=payload, db=db_session)

    user_after_second = db_session.query(User).filter_by(id=user.id).first()
    assert user_after_second.balance == Decimal("150.00")

    # Verify only one event recorded
    events = db_session.query(WebhookEvent).filter_by(event_id=webhook_id).all()
    assert len(events) == 1


@pytest.mark.asyncio
async def test_tier_downgrade_refunds_unused_quota(db_session, user):
    """Verify tier downgrade refunds unused monthly quota."""
    user.balance = Decimal("100.00")
    user.tier = "pro"
    user.monthly_quota = Decimal("25.00")
    user.monthly_used = Decimal("10.00")
    db_session.add(user)
    db_session.commit()

    unused_quota = user.monthly_quota - user.monthly_used

    # Downgrade tier
    await TierService.downgrade_tier(user_id=user.id, new_tier="freemium", db=db_session)

    user_after = db_session.query(User).filter_by(id=user.id).first()
    assert user_after.balance == Decimal("100.00") + unused_quota
    assert user_after.tier == "freemium"


@pytest.mark.asyncio
async def test_concurrent_verification_prevents_double_debit(db_session, user):
    """Verify concurrent verification requests don't double-debit balance."""
    import asyncio

    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    # Simulate concurrent requests
    async def create_verification():
        return await SMSService.create_verification(user_id=user.id, service="whatsapp", country="US", db=db_session)

    results = await asyncio.gather(create_verification(), create_verification(), return_exceptions=True)

    # One should succeed, one should fail (insufficient balance)
    successes = [r for r in results if not isinstance(r, Exception)]
    failures = [r for r in results if isinstance(r, Exception)]

    assert len(successes) == 1
    assert len(failures) == 1

    user_final = db_session.query(User).filter_by(id=user.id).first()
    assert user_final.balance == Decimal("95.00")


@pytest.mark.asyncio
async def test_payment_reversal_restores_balance(db_session, user):
    """Verify payment reversal restores user balance."""
    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    transaction = Transaction(user_id=user.id, type="credit", amount=Decimal("50.00"), status="completed")
    db_session.add(transaction)
    db_session.commit()

    user.balance += Decimal("50.00")
    db_session.commit()

    # Reverse transaction
    await PaymentService.reverse_transaction(transaction_id=transaction.id, db=db_session)

    user_after = db_session.query(User).filter_by(id=user.id).first()
    assert user_after.balance == Decimal("100.00")

    transaction_after = db_session.query(Transaction).filter_by(id=transaction.id).first()
    assert transaction_after.status == "reversed"
