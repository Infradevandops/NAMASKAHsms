"""Area code affordability service — balance checking for area code selection."""

from decimal import Decimal
from typing import Tuple

from app.core.logging import get_logger

logger = get_logger(__name__)


class AreaCodeAffordabilityService:
    """Check if user can afford area code surcharge."""

    AREA_CODE_SURCHARGE = Decimal("0.25")  # $0.25 surcharge for area code selection

    @staticmethod
    def can_afford_area_code(
        current_balance: Decimal,
        service_price: Decimal,
    ) -> Tuple[bool, Decimal, Decimal]:
        """
        Check if user can afford service + area code surcharge.

        Args:
            current_balance: User's available wallet balance
            service_price: Base service price

        Returns:
            Tuple of (can_afford, total_cost, shortfall)
            - can_afford: True if balance >= total_cost
            - total_cost: service_price + surcharge
            - shortfall: 0 if affordable, else amount needed
        """
        total_cost = service_price + AreaCodeAffordabilityService.AREA_CODE_SURCHARGE
        current_balance = Decimal(str(current_balance))
        total_cost = Decimal(str(total_cost))

        if current_balance >= total_cost:
            return True, total_cost, Decimal("0")

        shortfall = total_cost - current_balance
        return False, total_cost, shortfall

    @staticmethod
    def get_area_code_cost(service_price: Decimal) -> Decimal:
        """Get total cost including area code surcharge."""
        return Decimal(str(service_price)) + AreaCodeAffordabilityService.AREA_CODE_SURCHARGE

    @staticmethod
    def validate_balance_for_area_code(
        current_balance: Decimal,
        service_price: Decimal,
    ) -> dict:
        """
        Validate balance and return detailed affordability info.

        Returns:
            {
                'can_afford': bool,
                'service_price': Decimal,
                'surcharge': Decimal,
                'total_cost': Decimal,
                'current_balance': Decimal,
                'shortfall': Decimal,
                'message': str
            }
        """
        current_balance = Decimal(str(current_balance))
        service_price = Decimal(str(service_price))
        surcharge = AreaCodeAffordabilityService.AREA_CODE_SURCHARGE
        total_cost = service_price + surcharge

        can_afford = current_balance >= total_cost
        shortfall = max(Decimal("0"), total_cost - current_balance)

        if can_afford:
            message = f"Balance sufficient for area code selection (${total_cost:.2f})"
        else:
            message = f"Insufficient balance. Need ${shortfall:.2f} more for area code selection"

        return {
            "can_afford": can_afford,
            "service_price": service_price,
            "surcharge": surcharge,
            "total_cost": total_cost,
            "current_balance": current_balance,
            "shortfall": shortfall,
            "message": message,
        }
