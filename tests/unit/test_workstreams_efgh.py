"""Tests for Workstreams E-H: Idempotency, Transaction Integrity, API Contracts, Observability."""

import json
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.user import User
from app.models.verification import Verification
from app.services.api_contract_service import APIContractService, PaymentFailureReason, PurchaseFailureReason
from app.services.idempotency_service import IdempotencyService
from app.services.observability_service import (
    OperationalMonitoring,
    PaymentObservabilityService,
    PurchaseObservabilityService,
)
from app.services.transaction_integrity_service import TransactionIntegrityService

# ============================================================================
# WORKSTREAM E: IDEMPOTENCY TESTS
# ============================================================================


@pytest.mark.asyncio
async def test_idempotency_cache_hit_returns_cached_response():
    """Idempotency cache hit returns cached response without DB query."""
    db = MagicMock()
    user_id = "test-user"
    idempotency_key = "test-key-123"

    cached_response = {
        "success": True,
        "verification_id": "cached-verification-id",
        "phone_number": "+15551234567",
        "service": "telegram",
        "cost": 0.90,
    }

    with patch("app.services.idempotency_service.get_redis") as mock_redis:
        redis_instance = MagicMock()
        redis_instance.get.return_value = json.dumps(cached_response)
        mock_redis.return_value = redis_instance

        result = await IdempotencyService.check_verification_idempotency(user_id, idempotency_key, db)

        assert result == cached_response
        db.query.assert_not_called()  # Should not hit DB


@pytest.mark.asyncio
async def test_idempotency_db_hit_returns_existing_verification():
    """Idempotency DB hit returns existing verification."""
    db = MagicMock()
    user_id = "test-user"
    idempotency_key = "test-key-123"

    existing_verification = Verification(
        id="existing-id",
        user_id=user_id,
        service_name="telegram",
        phone_number="+15551234567",
        country="US",
        cost=0.90,
        status="pending",
        activation_id="activation-123",
        idempotency_key=idempotency_key,
    )

    db.query.return_value.filter.return_value.first.return_value = existing_verification

    with patch("app.services.idempotency_service.get_redis") as mock_redis:
        redis_instance = MagicMock()
        redis_instance.get.return_value = None  # Cache miss
        redis_instance.setex = MagicMock()
        mock_redis.return_value = redis_instance

        result = await IdempotencyService.check_verification_idempotency(user_id, idempotency_key, db)

        assert result is not None
        assert result["verification_id"] == "existing-id"
        assert result["duplicate"] is True


@pytest.mark.asyncio
async def test_idempotency_parameter_validation_rejects_mismatch():
    """Idempotency parameter validation rejects mismatched parameters."""
    db = MagicMock()
    user_id = "test-user"
    idempotency_key = "test-key-123"

    existing_verification = Verification(
        id="existing-id",
        user_id=user_id,
        service_name="telegram",
        country="US",
        capability="sms",
    )

    db.query.return_value.filter.return_value.first.return_value = existing_verification

    current_params = {
        "service_name": "whatsapp",  # Different!
        "country": "US",
        "capability": "sms",
    }

    valid, error = await IdempotencyService.validate_idempotency_parameters(
        user_id, idempotency_key, current_params, db
    )

    assert valid is False
    assert "service_name" in error


@pytest.mark.asyncio
async def test_idempotency_parameter_validation_accepts_match():
    """Idempotency parameter validation accepts matching parameters."""
    db = MagicMock()
    user_id = "test-user"
    idempotency_key = "test-key-123"

    existing_verification = Verification(
        id="existing-id",
        user_id=user_id,
        service_name="telegram",
        country="US",
        capability="sms",
    )

    db.query.return_value.filter.return_value.first.return_value = existing_verification

    current_params = {
        "service_name": "telegram",
        "country": "US",
        "capability": "sms",
    }

    valid, error = await IdempotencyService.validate_idempotency_parameters(
        user_id, idempotency_key, current_params, db
    )

    assert valid is True
    assert error is None


# ============================================================================
# WORKSTREAM F: TRANSACTION INTEGRITY TESTS
# ============================================================================


@pytest.mark.asyncio
async def test_record_provider_outcome_success():
    """Record provider outcome marks verification as pending."""
    db = MagicMock()
    verification = Verification(id="test-id", status="pending")
    user = User(id="user-id", email="test@example.com")

    success, error = await TransactionIntegrityService.record_provider_outcome(db, verification, user, "success")

    assert success is True
    assert error is None
    assert verification.status == "pending"
    assert verification.failure_reason is None


@pytest.mark.asyncio
async def test_record_provider_outcome_failure():
    """Record provider outcome marks verification as failed."""
    db = MagicMock()
    verification = Verification(id="test-id", status="pending")
    user = User(id="user-id", email="test@example.com")

    success, error = await TransactionIntegrityService.record_provider_outcome(
        db, verification, user, "failure", reason="no_inventory", refund_eligible=True
    )

    assert success is True
    assert error is None
    assert verification.status == "failed"
    assert verification.failure_reason == "no_inventory"
    assert verification.refund_eligible is True


@pytest.mark.asyncio
async def test_record_provider_outcome_timeout():
    """Record provider outcome marks verification as pending reconciliation on timeout."""
    db = MagicMock()
    verification = Verification(id="test-id", status="pending")
    user = User(id="user-id", email="test@example.com")

    success, error = await TransactionIntegrityService.record_provider_outcome(db, verification, user, "timeout")

    assert success is True
    assert error is None
    assert verification.status == "pending_reconciliation"
    assert verification.failure_reason == "provider_timeout"
    assert verification.refund_eligible is False  # Don't refund until outcome known


@pytest.mark.asyncio
async def test_process_refund_idempotent():
    """Process refund is idempotent - already refunded returns success."""
    db = MagicMock()
    verification = Verification(
        id="test-id",
        cost=0.90,
        refunded=True,
        refund_amount=0.90,
    )
    user = User(id="user-id", email="test@example.com", credits=Decimal("1.00"))

    success, error, amount = await TransactionIntegrityService.process_refund(db, verification, user, "test_reason")

    assert success is True
    assert error is None
    assert amount == 0.90


@pytest.mark.asyncio
async def test_process_refund_creates_transaction():
    """Process refund creates balance transaction and updates user."""
    db = MagicMock()
    verification = Verification(
        id="test-id",
        cost=0.90,
        refunded=False,
        debit_transaction_id="debit-123",
    )
    user = User(id="user-id", email="test@example.com", credits=Decimal("0.10"))

    with patch("app.services.transaction_integrity_service.BalanceTransaction"):
        success, error, amount = await TransactionIntegrityService.process_refund(
            db, verification, user, "provider_failure"
        )

        assert success is True
        assert error is None
        assert amount == 0.90
        assert verification.refunded is True
        assert verification.refund_reason == "provider_failure"


@pytest.mark.asyncio
async def test_release_reservation_deletes_redis_key():
    """Release reservation deletes Redis reservation key."""
    db = MagicMock()
    user_id = "test-user"
    verification_id = "test-verification"

    with patch("app.core.unified_cache.cache") as mock_cache:
        mock_cache.delete = AsyncMock()

        success, error = await TransactionIntegrityService.release_reservation(
            db, user_id, verification_id, "provider_failure"
        )

        assert success is True
        assert error is None
        mock_cache.delete.assert_called_once()


# ============================================================================
# WORKSTREAM G: API CONTRACT TESTS
# ============================================================================


def test_insufficient_balance_error_response():
    """Insufficient balance error response includes financial details."""
    error = APIContractService.insufficient_balance_error(
        current_balance=0.89,
        required_amount=0.90,
        correlation_id="corr-123",
    )

    response = error.to_dict()

    assert response["success"] is False
    assert response["error"] == PurchaseFailureReason.INSUFFICIENT_BALANCE.value
    assert response["current_balance"] == 0.89
    assert response["required"] == 0.90
    assert response["shortfall"] == pytest.approx(0.01)
    assert response["correlation_id"] == "corr-123"
    assert error.http_status == 402


def test_insufficient_balance_sse_event():
    """Insufficient balance SSE event includes financial details."""
    error = APIContractService.insufficient_balance_error(
        current_balance=0.89,
        required_amount=0.90,
    )

    event = error.to_sse_event()

    assert event["step"] == "failed"
    assert event["reason"] == PurchaseFailureReason.INSUFFICIENT_BALANCE.value
    assert event["current_balance"] == 0.89
    assert event["required"] == 0.90
    assert event["shortfall"] == pytest.approx(0.01)


def test_price_changed_error_response():
    """Price changed error response includes price details."""
    error = APIContractService.price_changed_error(
        expected_price=0.90,
        current_price=1.50,
    )

    response = error.to_dict()

    assert response["success"] is False
    assert response["error"] == PurchaseFailureReason.PRICE_CHANGED.value
    assert error.http_status == 409


def test_area_code_unavailable_error_includes_alternatives():
    """Area code unavailable error includes alternative area codes."""
    alternatives = ["212", "646", "718"]
    error = APIContractService.area_code_unavailable_error(
        area_code="415",
        alternatives=alternatives,
    )

    response = error.to_dict()

    assert response["error"] == PurchaseFailureReason.AREA_CODE_UNAVAILABLE.value
    assert response["alternatives"] == alternatives


def test_payment_amount_too_low_error_response():
    """Payment amount too low error includes method and currency details."""
    error = APIContractService.payment_amount_too_low_error(
        method="Paystack",
        currency="NGN",
        minimum_amount=50.0,
        submitted_amount=25.0,
    )

    response = error.to_dict()

    assert response["success"] is False
    assert response["error"] == PaymentFailureReason.AMOUNT_TOO_LOW.value
    assert response["method"] == "Paystack"
    assert response["currency"] == "NGN"
    assert response["minimum_amount"] == 50.0
    assert response["submitted_amount"] == 25.0


def test_tier_required_error_response():
    """Tier required error includes feature and tier details."""
    error = APIContractService.tier_required_error(
        feature="Voice verification",
        required_tier="PAYG",
    )

    response = error.to_dict()

    assert response["error"] == PurchaseFailureReason.TIER_REQUIRED.value
    assert "Voice verification" in response["message"]
    assert "PAYG" in response["message"]
    assert error.http_status == 402


# ============================================================================
# WORKSTREAM H: OBSERVABILITY TESTS
# ============================================================================


def test_generate_correlation_id():
    """Generate correlation ID creates unique ID."""
    id1 = PurchaseObservabilityService.generate_correlation_id()
    id2 = PurchaseObservabilityService.generate_correlation_id()

    assert id1 != id2
    assert len(id1) == 8
    assert len(id2) == 8


def test_log_purchase_attempt():
    """Log purchase attempt creates structured log."""
    with patch("app.services.observability_service.logger") as mock_logger:
        PurchaseObservabilityService.log_purchase_attempt(
            user_id="user-123",
            service="telegram",
            country="US",
            capability="sms",
            correlation_id="corr-123",
            metadata={"area_code": "415"},
        )

        mock_logger.info.assert_called_once()
        call_args = mock_logger.info.call_args[0][0]
        assert "purchase_attempt" in call_args
        assert "user-123" in call_args
        assert "telegram" in call_args


def test_log_affordability_check_sufficient():
    """Log affordability check for sufficient balance."""
    with patch("app.services.observability_service.logger") as mock_logger:
        PurchaseObservabilityService.log_affordability_check(
            user_id="user-123",
            correlation_id="corr-123",
            current_balance=0.91,
            required_amount=0.90,
            sufficient=True,
            source="local",
        )

        mock_logger.info.assert_called_once()
        call_args = mock_logger.info.call_args[0][0]
        assert "affordability_check" in call_args
        assert "true" in call_args.lower()  # sufficient=True


def test_log_affordability_check_insufficient():
    """Log affordability check for insufficient balance includes shortfall."""
    with patch("app.services.observability_service.logger") as mock_logger:
        PurchaseObservabilityService.log_affordability_check(
            user_id="user-123",
            correlation_id="corr-123",
            current_balance=0.89,
            required_amount=0.90,
            sufficient=False,
            source="local",
        )

        mock_logger.info.assert_called_once()
        call_args = mock_logger.info.call_args[0][0]
        assert "affordability_check" in call_args
        assert "false" in call_args.lower()  # sufficient=False
        assert "shortfall" in call_args


def test_log_debit_processed():
    """Log debit processed creates structured log."""
    with patch("app.services.observability_service.logger") as mock_logger:
        PurchaseObservabilityService.log_debit_processed(
            user_id="user-123",
            verification_id="verif-123",
            correlation_id="corr-123",
            amount=0.90,
            new_balance=0.10,
            transaction_id="tx-123",
        )

        mock_logger.info.assert_called_once()
        call_args = mock_logger.info.call_args[0][0]
        assert "debit_processed" in call_args
        assert "0.9" in call_args  # amount


def test_log_refund_processed():
    """Log refund processed creates structured log."""
    with patch("app.services.observability_service.logger") as mock_logger:
        PurchaseObservabilityService.log_refund_processed(
            user_id="user-123",
            verification_id="verif-123",
            correlation_id="corr-123",
            amount=0.90,
            reason="provider_failure",
            new_balance=1.00,
        )

        mock_logger.info.assert_called_once()
        call_args = mock_logger.info.call_args[0][0]
        assert "refund_processed" in call_args
        assert "provider_failure" in call_args


def test_log_payment_success():
    """Log payment success creates structured log."""
    with patch("app.services.observability_service.logger") as mock_logger:
        PaymentObservabilityService.log_payment_success(
            user_id="user-123",
            correlation_id="corr-123",
            reference="ref-123",
            amount=10.0,
            new_balance=15.0,
            duration_ms=1500,
        )

        mock_logger.info.assert_called_once()
        call_args = mock_logger.info.call_args[0][0]
        assert "payment_success" in call_args
        assert "10.0" in call_args  # amount


def test_check_negative_balance_risk():
    """Check negative balance risk detects negative balances."""
    db = MagicMock()
    negative_user = User(id="negative-user", email="test@example.com", credits=Decimal("-1.00"))
    db.query.return_value.filter.return_value.all.return_value = [negative_user]

    result = OperationalMonitoring.check_negative_balance_risk(db)

    assert result["alert"] is True
    assert result["count"] == 1
    assert "negative-user" in result["user_ids"]


def test_check_negative_balance_risk_none():
    """Check negative balance risk returns no alert when all balances positive."""
    db = MagicMock()
    db.query.return_value.filter.return_value.all.return_value = []

    result = OperationalMonitoring.check_negative_balance_risk(db)

    assert result["alert"] is False
    assert result["count"] == 0
