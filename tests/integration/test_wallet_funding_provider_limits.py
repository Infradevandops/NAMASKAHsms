"""API integration tests for per-asset crypto collection minimums."""

from app.models.transaction import PaymentLog


def test_crypto_funding_below_configured_asset_minimum_creates_no_pending_record(
    client, regular_user_token, db_session, monkeypatch
):
    from app.api.billing import wallet_endpoints

    monkeypatch.setattr(wallet_endpoints.settings, "crypto_minimum_usd_btc", 2.0)
    headers = {"Authorization": f"Bearer {regular_user_token}"}

    response = client.post(
        "/api/wallet/crypto/intent",
        headers=headers,
        json={
            "amount_usd": 1.99,
            "currency": "btc",
            "crypto_amount": 0.00001,
            "address": "bc1q-test-address",
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "below_provider_minimum"
    pending = (
        db_session.query(PaymentLog)
        .filter(PaymentLog.payment_method == "crypto_btc")
        .count()
    )
    assert pending == 0
