"""Tests for provider-aware wallet funding minimums."""

from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from app.schemas.payment import PaymentInitialize
from app.services.payment_service import PaymentService


def test_payment_schema_accepts_positive_amount_below_legacy_five_dollar_floor():
    request = PaymentInitialize(amount_usd=0.04)
    assert request.amount_usd == 0.04


@pytest.mark.parametrize("amount", [float("nan"), float("inf"), float("-inf")])
def test_payment_schema_rejects_non_finite_amounts(amount):
    with pytest.raises(ValidationError):
        PaymentInitialize(amount_usd=amount)


@pytest.mark.asyncio
async def test_paystack_minimum_is_checked_against_actual_ngn_charge_before_checkout():
    db = MagicMock()
    service = PaymentService(db)

    with patch("app.services.payment_service.settings.ngn_usd_rate", 1650.0), patch(
        "app.services.payment_service.settings.paystack_min_collection_ngn", 50.0
    ):
        with pytest.raises(ValueError, match="Minimum Paystack collection"):
            await service.initialize_payment(
                user_id="wallet-user",
                email="wallet@example.com",
                amount_usd=0.03,
            )

    db.add.assert_not_called()
    db.commit.assert_not_called()


@pytest.mark.asyncio
async def test_paystack_accepts_amount_when_rounded_ngn_charge_meets_minimum():
    db = MagicMock()
    service = PaymentService(db)
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {
        "status": True,
        "data": {
            "reference": "paystack-minimum-test",
            "authorization_url": "https://checkout.example.test/pay",
            "access_code": "test-access-code",
        },
    }

    with patch("app.services.payment_service.settings.ngn_usd_rate", 1650.0), patch(
        "app.services.payment_service.settings.paystack_min_collection_ngn", 50.0
    ), patch("app.services.payment_service.requests.post", return_value=response) as post:
        result = await service.initialize_payment(
            user_id="wallet-user",
            email="wallet@example.com",
            amount_usd=0.04,
        )

    assert result["reference"] == "paystack-minimum-test"
    assert post.call_args.kwargs["json"]["currency"] == "NGN"
    assert post.call_args.kwargs["json"]["amount"] == 6600
    db.add.assert_called_once()
    db.commit.assert_called()
