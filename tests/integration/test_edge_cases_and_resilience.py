from decimal import Decimal

import pytest

from app.models.user import User
from app.models.verification import Verification
from app.services.payment_service import PaymentService
from app.services.sms_service import SMSService


@pytest.mark.asyncio
async def test_rate_limiting_blocks_excessive_requests(db_session, user):
    """Verify rate limiting prevents abuse."""
    user.balance = Decimal("1000.00")
    db_session.add(user)
    db_session.commit()

    # Simulate 100 rapid requests
    for i in range(100):
        try:
            await SMSService.create_verification(user_id=user.id, service="whatsapp", country="US", db=db_session)
        except Exception as e:
            # Should hit rate limit before 100
            assert "rate_limit" in str(e).lower()
            break
    else:
        pytest.fail("Rate limiting not enforced")


@pytest.mark.asyncio
async def test_quota_exhaustion_prevents_verification(db_session, user):
    """Verify quota exhaustion blocks new verifications."""
    user.balance = Decimal("0.00")
    user.tier = "freemium"
    db_session.add(user)
    db_session.commit()

    with pytest.raises(Exception) as exc_info:
        await SMSService.create_verification(user_id=user.id, service="whatsapp", country="US", db=db_session)

    assert "insufficient_balance" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_provider_failover_retries_alternate_provider(db_session, user):
    """Verify failover to alternate provider on primary failure."""
    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    verification = Verification(
        user_id=user.id,
        service="whatsapp",
        country="US",
        cost=Decimal("2.50"),
        status="pending",
        provider="textverified",
    )
    db_session.add(verification)
    db_session.commit()

    # Simulate primary provider failure
    verification.provider_error = "provider_unavailable"

    # Trigger failover
    result = await SMSService.failover_verification(verification_id=verification.id, db=db_session)

    assert result.provider != "textverified"
    assert result.status in ["pending", "completed"]


@pytest.mark.asyncio
async def test_duplicate_verification_request_returns_existing(db_session, user):
    """Verify duplicate requests return existing verification."""
    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    # First request
    v1 = await SMSService.create_verification(user_id=user.id, service="whatsapp", country="US", db=db_session)

    # Duplicate request within 60 seconds
    v2 = await SMSService.create_verification(user_id=user.id, service="whatsapp", country="US", db=db_session)

    assert v1.id == v2.id
    assert v1.phone_number == v2.phone_number


@pytest.mark.asyncio
async def test_expired_verification_cleanup(db_session, user):
    """Verify expired verifications are cleaned up."""
    import datetime

    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    # Create old verification (30 days old)
    old_verification = Verification(
        user_id=user.id,
        service="whatsapp",
        country="US",
        cost=Decimal("2.50"),
        status="pending",
        created_at=datetime.datetime.utcnow() - datetime.timedelta(days=30),
    )
    db_session.add(old_verification)
    db_session.commit()

    # Run cleanup
    await SMSService.cleanup_expired_verifications(db=db_session)

    # Verify old verification is marked as expired
    expired = db_session.query(Verification).filter_by(id=old_verification.id).first()
    assert expired.status == "expired"


@pytest.mark.asyncio
async def test_payment_timeout_releases_reservation(db_session, user):
    """Verify payment timeout releases reserved balance."""
    import asyncio

    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    # Start payment with 1-second timeout
    try:
        await asyncio.wait_for(
            PaymentService.process_payment(user_id=user.id, amount=Decimal("50.00"), db=db_session), timeout=1
        )
    except asyncio.TimeoutError:
        pass

    # Verify balance is restored
    user_after = db_session.query(User).filter_by(id=user.id).first()
    assert user_after.balance == Decimal("100.00")


@pytest.mark.asyncio
async def test_service_unavailable_graceful_degradation(db_session, user):
    """Verify graceful degradation when service is unavailable."""
    user.balance = Decimal("100.00")
    db_session.add(user)
    db_session.commit()

    # Simulate service unavailable
    with pytest.raises(Exception) as exc_info:
        await SMSService.create_verification(
            user_id=user.id, service="whatsapp", country="US", db=db_session, timeout=0.001  # Force timeout
        )

    # Should return user-friendly error
    assert "service_unavailable" in str(exc_info.value).lower() or "timeout" in str(exc_info.value).lower()
