"""Test insufficient balance recovery UI flow."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User
from main import app

client = TestClient(app)


@pytest.fixture
def user_low_balance(db: Session):
    user = User(
        id="test-low",
        email="low@test.com",
        password_hash="hashed",
        credits=0.89,
        is_active=True,
    )
    db.add(user)
    db.commit()
    return user


def test_insufficient_balance_returns_shortfall(user_low_balance, authenticated_regular_client):
    """POST /verification/request with $0.89, $0.90 service returns shortfall."""
    response = authenticated_regular_client.post(
        "/api/verification/request",
        json={"service": "google", "country": "US", "capability": "sms"},
    )
    assert response.status_code == 402
    data = response.json()
    assert "Insufficient balance" in data["detail"]
