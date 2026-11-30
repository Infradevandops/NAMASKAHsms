"""Financial regression tests for wallet funding credit accounting."""

from unittest.mock import Mock

from app.models.transaction import PaymentLog
from app.models.user import User
from app.services.payment_service import PaymentService


def test_verified_deposit_credits_requested_amount_without_platform_fee_deduction():
    db = Mock()
    db.query = Mock()
    db.add = Mock()
    db.commit = Mock()
    db.rollback = Mock()

    payment_log = Mock(spec=PaymentLog)
    payment_log.reference = "deposit-fee-accounting"
    payment_log.user_id = "funding-user"
    payment_log.credited = False
    payment_log.state = "processing"

    user = Mock(spec=User)
    user.id = "funding-user"
    user.credits = 0.0

    db.query.return_value.filter.return_value.with_for_update.return_value.first.side_effect = [
        payment_log,
        user,
    ]

    service = PaymentService(db)
    result = service.credit_user(
        user_id="funding-user",
        amount=10.00,
        reference="deposit-fee-accounting",
    )

    assert result is True
    assert user.credits == 10.00
    assert payment_log.credited is True
    assert payment_log.state == "completed"
    db.commit.assert_called_once()
