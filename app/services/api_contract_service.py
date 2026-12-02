"""API contract service for standardized purchase and payment responses.

Workstream G: API contracts and frontend error handling
- Standardizes structured purchase failure responses
- Ensures HTTP and SSE failure semantics are consistent
- Provides only required information to client
"""

from enum import Enum
from typing import Any, Dict, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


class PurchaseFailureReason(str, Enum):
    """Standardized purchase failure reason codes."""

    INSUFFICIENT_BALANCE = "insufficient_balance"
    PRICE_CHANGED = "price_changed"
    NO_INVENTORY = "no_inventory"
    PROVIDER_ERROR = "provider_error"
    PROVIDER_TIMEOUT = "provider_timeout"
    PROVIDER_UNKNOWN = "provider_unknown"
    AREA_CODE_UNAVAILABLE = "area_code_unavailable"
    TIER_REQUIRED = "tier_required"
    RATE_LIMITED = "rate_limited"
    VALIDATION_ERROR = "validation_error"
    DATABASE_ERROR = "database_error"
    DEBIT_FAILED = "debit_failed"
    RESERVATION_FAILED = "reservation_failed"


class PaymentFailureReason(str, Enum):
    """Standardized payment failure reason codes."""

    INVALID_AMOUNT = "invalid_amount"
    AMOUNT_TOO_LOW = "amount_too_low"
    AMOUNT_TOO_HIGH = "amount_too_high"
    CURRENCY_UNSUPPORTED = "currency_unsupported"
    PROVIDER_ERROR = "provider_error"
    PROVIDER_TIMEOUT = "provider_timeout"
    INVALID_METHOD = "invalid_method"
    METHOD_UNAVAILABLE = "method_unavailable"
    IDEMPOTENCY_CONFLICT = "idempotency_conflict"
    DATABASE_ERROR = "database_error"


class PurchaseErrorResponse:
    """Standardized purchase error response."""

    def __init__(
        self,
        reason: PurchaseFailureReason,
        message: str,
        http_status: int = 400,
        current_balance: Optional[float] = None,
        required_amount: Optional[float] = None,
        shortfall: Optional[float] = None,
        correlation_id: Optional[str] = None,
        alternatives: Optional[list] = None,
    ):
        self.reason = reason
        self.message = message
        self.http_status = http_status
        self.current_balance = current_balance
        self.required_amount = required_amount
        self.shortfall = shortfall
        self.correlation_id = correlation_id
        self.alternatives = alternatives or []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to response dictionary."""
        response = {
            "success": False,
            "error": self.reason.value,
            "message": self.message,
        }

        # Include financial details for balance-related errors
        if self.reason == PurchaseFailureReason.INSUFFICIENT_BALANCE:
            response["current_balance"] = self.current_balance
            response["required"] = self.required_amount
            response["shortfall"] = self.shortfall

        # Include alternatives for area code errors
        if self.reason == PurchaseFailureReason.AREA_CODE_UNAVAILABLE:
            response["alternatives"] = self.alternatives

        # Include correlation ID for support
        if self.correlation_id:
            response["correlation_id"] = self.correlation_id

        return response

    def to_sse_event(self) -> Dict[str, Any]:
        """Convert to SSE event format."""
        event = {
            "step": "failed",
            "reason": self.reason.value,
            "message": self.message,
        }

        # Include financial details for balance-related errors
        if self.reason == PurchaseFailureReason.INSUFFICIENT_BALANCE:
            event["current_balance"] = self.current_balance
            event["required"] = self.required_amount
            event["shortfall"] = self.shortfall

        # Include alternatives for area code errors
        if self.reason == PurchaseFailureReason.AREA_CODE_UNAVAILABLE:
            event["alternatives"] = self.alternatives

        # Include correlation ID for support
        if self.correlation_id:
            event["correlation_id"] = self.correlation_id

        return event


class PaymentErrorResponse:
    """Standardized payment error response."""

    def __init__(
        self,
        reason: PaymentFailureReason,
        message: str,
        http_status: int = 400,
        method: Optional[str] = None,
        currency: Optional[str] = None,
        minimum_amount: Optional[float] = None,
        submitted_amount: Optional[float] = None,
        correlation_id: Optional[str] = None,
    ):
        self.reason = reason
        self.message = message
        self.http_status = http_status
        self.method = method
        self.currency = currency
        self.minimum_amount = minimum_amount
        self.submitted_amount = submitted_amount
        self.correlation_id = correlation_id

    def to_dict(self) -> Dict[str, Any]:
        """Convert to response dictionary."""
        response = {
            "success": False,
            "error": self.reason.value,
            "message": self.message,
        }

        # Include method details for method-related errors
        if self.method:
            response["method"] = self.method

        # Include currency and amount details for amount-related errors
        if self.reason in (
            PaymentFailureReason.AMOUNT_TOO_LOW,
            PaymentFailureReason.AMOUNT_TOO_HIGH,
        ):
            if self.currency:
                response["currency"] = self.currency
            if self.minimum_amount is not None:
                response["minimum_amount"] = self.minimum_amount
            if self.submitted_amount is not None:
                response["submitted_amount"] = self.submitted_amount

        # Include correlation ID for support
        if self.correlation_id:
            response["correlation_id"] = self.correlation_id

        return response


class APIContractService:
    """Service for standardized API responses."""

    @staticmethod
    def insufficient_balance_error(
        current_balance: float,
        required_amount: float,
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create insufficient balance error response."""
        shortfall = required_amount - current_balance
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.INSUFFICIENT_BALANCE,
            message=(f"Insufficient balance. Available: ${current_balance:.2f}, " f"Required: ${required_amount:.2f}"),
            http_status=402,
            current_balance=current_balance,
            required_amount=required_amount,
            shortfall=max(0, shortfall),
            correlation_id=correlation_id,
        )

    @staticmethod
    def price_changed_error(
        expected_price: float,
        current_price: float,
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create price changed error response."""
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.PRICE_CHANGED,
            message=(
                f"Price changed: expected ${expected_price:.2f}, "
                f"current price is ${current_price:.2f}. Please refresh and try again."
            ),
            http_status=409,
            correlation_id=correlation_id,
        )

    @staticmethod
    def no_inventory_error(
        service: str,
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create no inventory error response."""
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.NO_INVENTORY,
            message=(f"No numbers available for '{service}' right now. " "Please try another service."),
            http_status=422,
            correlation_id=correlation_id,
        )

    @staticmethod
    def provider_error(
        message: str,
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create provider error response."""
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.PROVIDER_ERROR,
            message=message or "Provider temporarily unavailable. Your credits were not charged.",
            http_status=503,
            correlation_id=correlation_id,
        )

    @staticmethod
    def provider_timeout_error(
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create provider timeout error response."""
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.PROVIDER_TIMEOUT,
            message=("Verification is taking longer than expected. " "Please do not close this tab."),
            http_status=504,
            correlation_id=correlation_id,
        )

    @staticmethod
    def area_code_unavailable_error(
        area_code: str,
        alternatives: Optional[list] = None,
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create area code unavailable error response."""
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.AREA_CODE_UNAVAILABLE,
            message=f"Area code {area_code} is not available. Please try another area code.",
            http_status=422,
            alternatives=alternatives or [],
            correlation_id=correlation_id,
        )

    @staticmethod
    def tier_required_error(
        feature: str,
        required_tier: str,
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create tier required error response."""
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.TIER_REQUIRED,
            message=(f"{feature} requires {required_tier} tier or higher. " "Upgrade your plan."),
            http_status=402,
            correlation_id=correlation_id,
        )

    @staticmethod
    def validation_error(
        message: str,
        correlation_id: Optional[str] = None,
    ) -> PurchaseErrorResponse:
        """Create validation error response."""
        return PurchaseErrorResponse(
            reason=PurchaseFailureReason.VALIDATION_ERROR,
            message=message,
            http_status=400,
            correlation_id=correlation_id,
        )

    @staticmethod
    def payment_amount_too_low_error(
        method: str,
        currency: str,
        minimum_amount: float,
        submitted_amount: float,
        correlation_id: Optional[str] = None,
    ) -> PaymentErrorResponse:
        """Create payment amount too low error response."""
        return PaymentErrorResponse(
            reason=PaymentFailureReason.AMOUNT_TOO_LOW,
            message=(
                f"Minimum {method} collection is {currency} {minimum_amount:.2f}; "
                f"the entered amount is {currency} {submitted_amount:.2f}."
            ),
            http_status=400,
            method=method,
            currency=currency,
            minimum_amount=minimum_amount,
            submitted_amount=submitted_amount,
            correlation_id=correlation_id,
        )

    @staticmethod
    def payment_amount_too_high_error(
        method: str,
        currency: str,
        maximum_amount: float,
        submitted_amount: float,
        correlation_id: Optional[str] = None,
    ) -> PaymentErrorResponse:
        """Create payment amount too high error response."""
        return PaymentErrorResponse(
            reason=PaymentFailureReason.AMOUNT_TOO_HIGH,
            message=(
                f"Maximum {method} transaction is {currency} {maximum_amount:.2f}; "
                f"the entered amount is {currency} {submitted_amount:.2f}."
            ),
            http_status=400,
            method=method,
            currency=currency,
            minimum_amount=maximum_amount,
            submitted_amount=submitted_amount,
            correlation_id=correlation_id,
        )

    @staticmethod
    def payment_invalid_amount_error(
        message: str,
        correlation_id: Optional[str] = None,
    ) -> PaymentErrorResponse:
        """Create payment invalid amount error response."""
        return PaymentErrorResponse(
            reason=PaymentFailureReason.INVALID_AMOUNT,
            message=message,
            http_status=400,
            correlation_id=correlation_id,
        )

    @staticmethod
    def payment_provider_error(
        message: str,
        correlation_id: Optional[str] = None,
    ) -> PaymentErrorResponse:
        """Create payment provider error response."""
        return PaymentErrorResponse(
            reason=PaymentFailureReason.PROVIDER_ERROR,
            message=message or "Payment provider temporarily unavailable.",
            http_status=503,
            correlation_id=correlation_id,
        )

    @staticmethod
    def payment_method_unavailable_error(
        method: str,
        correlation_id: Optional[str] = None,
    ) -> PaymentErrorResponse:
        """Create payment method unavailable error response."""
        return PaymentErrorResponse(
            reason=PaymentFailureReason.METHOD_UNAVAILABLE,
            message=f"Payment method '{method}' is not available right now.",
            http_status=422,
            method=method,
            correlation_id=correlation_id,
        )

    @staticmethod
    def idempotency_conflict_error(
        message: str,
        correlation_id: Optional[str] = None,
    ) -> PaymentErrorResponse:
        """Create idempotency conflict error response."""
        return PaymentErrorResponse(
            reason=PaymentFailureReason.IDEMPOTENCY_CONFLICT,
            message=message,
            http_status=409,
            correlation_id=correlation_id,
        )
