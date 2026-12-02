"""Area code affordability service - checks balance for area code selection."""

from decimal import Decimal
from typing import Dict, Any

from app.core.logging import get_logger

logger = get_logger(__name__)

AREA_CODE_CHARGE = Decimal("0.25")


class AreaCodeAffordabilityService:
    """Checks if user can afford area code selection."""

    @staticmethod
    async def check_area_code_affordability(
        user_balance: Decimal,
        service_price: Decimal,
    ) -> Dict[str, Any]:
        """Check if user can afford area code selection."""
        total_required = service_price + AREA_CODE_CHARGE

        if user_balance >= total_required:
            return {
                "allowed": True,
                "charge_area_code": True,
                "total_charge": total_required,
                "service_charge": service_price,
                "area_code_charge": AREA_CODE_CHARGE,
                "remaining_balance": user_balance - total_required,
            }

        elif user_balance >= service_price:
            return {
                "allowed": True,
                "charge_area_code": False,
                "total_charge": service_price,
                "service_charge": service_price,
                "area_code_charge": Decimal("0.00"),
                "remaining_balance": user_balance - service_price,
                "message": "Area code selection available at no charge",
            }

        else:
            shortfall = service_price - user_balance
            return {
                "allowed": False,
                "charge_area_code": False,
                "total_charge": Decimal("0.00"),
                "service_charge": service_price,
                "area_code_charge": Decimal("0.00"),
                "remaining_balance": Decimal("0.00"),
                "shortfall": shortfall,
                "message": f"Insufficient balance. Need ${shortfall:.2f} more.",
            }

    @staticmethod
    def get_area_code_charge() -> Decimal:
        """Get area code selection charge."""
        return AREA_CODE_CHARGE

    @staticmethod
    def format_affordability_response(
        affordability: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Format affordability response for API."""
        return {
            "area_code_allowed": affordability["allowed"],
            "charge_area_code": affordability.get("charge_area_code", False),
            "total_charge": float(affordability.get("total_charge", 0)),
            "service_charge": float(affordability.get("service_charge", 0)),
            "area_code_charge": float(affordability.get("area_code_charge", 0)),
            "remaining_balance": float(affordability.get("remaining_balance", 0)),
            "shortfall": float(affordability.get("shortfall", 0)),
            "message": affordability.get("message", ""),
        }
