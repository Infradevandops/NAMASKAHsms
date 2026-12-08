"""Test idempotency of purchase requests."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User
from main import app

client = TestClient(app)


@pytest.fixture
def user_balance(db: Session):
    user = User(
        id="test-idempotent",
        email="idempotent@test.com",
        password_hash="hashed",
        credits=10.0,
        is_active=True,
    )
    db.add(user)
    db.commit()
    return user


def test_duplicate_idempotency_key_returns_cached(user_balance, authenticated_regular_client):
    """Same idempotency key returns same verification ID."""
    key = str(uuid.uuid4())

    response1 = authenticated_regular_client.post(
        "/api/verification/request",
        json={
            "service": "google",
            "country": "US",
            "capability": "sms",
            "idempotency_key": key,
        },
        headers={"X-Idempotency-Key": key},
    )

    if response1.status_code == 201:
        data1 = response1.json()
        vid1 = data1.get("verification_id")

        response2 = authenticated_regular_client.post(
            "/api/verification/request",
            json={
                "service": "google",
                "country": "US",
                "capability": "sms",
                "idempotency_key": key,
            },
            headers={"X-Idempotency-Key": key},
        )

        assert response2.status_code == 201
        data2 = response2.json()
        vid2 = data2.get("verification_id")
        assert vid1 == vid2
