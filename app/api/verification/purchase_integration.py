"""Sprint O Phase 3 — Backend integration for purchase endpoints."""

from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.logging import get_logger
from app.models.user import User
from app.services.area_code_service import AreaCodeAffordabilityService
from app.services.balance_service import BalanceService
from app.services.email_service import email_service
from app.services.pricing_calculator import PricingCalculator
from app.services.sms_service import SMSService

logger = get_logger(__name__)

router = APIRouter(prefix="/api/verification", tags=["verification"])


@router.post("/purchase-with-balance-check")
async def purchase_with_balance_check(
    service_id: str,
    country_code: str,
    capability: str = "sms",
    area_code: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Purchase verification with real-time balance checking.

    Workstream A: Normalize pricing
    Workstream B: Insufficient-balance recovery
    Workstream D: Concurrency protection
    """
    try:
        # Get user's current balance
        balance = await BalanceService.get_available_balance(current_user.id, db)

        # Calculate final price (includes tier, surcharges, etc.)
        pricing = PricingCalculator.calculate_price(
            service_id=service_id,
            country_code=country_code,
            capability=capability,
            user_tier=current_user.subscription_tier,
            area_code=area_code,
        )

        final_price = Decimal(str(pricing["total_price"]))
        balance = Decimal(str(balance))

        # Check affordability
        if balance < final_price:
            shortfall = final_price - balance

            # Send insufficient-balance email
            await email_service.send_insufficient_balance_email(
                user_email=current_user.email,
                current_balance=balance,
                required_amount=final_price,
                shortfall=shortfall,
                service_name=pricing.get("service_name", "SMS Verification"),
            )

            return {
                "status": "insufficient_balance",
                "current_balance": float(balance),
                "required_amount": float(final_price),
                "shortfall": float(shortfall),
                "message": f"Insufficient balance. Need ${shortfall:.2f} more.",
            }

        # Reserve balance (concurrency protection - Workstream D)
        reservation_id = await BalanceService.reserve_balance(
            user_id=current_user.id,
            amount=final_price,
            db=db,
        )

        try:
            # Proceed with SMS service purchase
            verification = await SMSService.create_verification(
                user_id=current_user.id,
                service_id=service_id,
                country_code=country_code,
                capability=capability,
                area_code=area_code,
                price=final_price,
                db=db,
            )

            # Debit balance
            await BalanceService.debit_balance(
                user_id=current_user.id,
                amount=final_price,
                reason=f"SMS verification - {pricing.get('service_name')}",
                verification_id=verification.id,
                db=db,
            )

            # Send confirmation email
            await email_service.send_verification_initiated_email(
                user_email=current_user.email,
                service_name=pricing.get("service_name", "SMS Verification"),
                verification_id=verification.id,
            )

            return {
                "status": "success",
                "verification_id": verification.id,
                "phone_number": verification.phone_number,
                "price": float(final_price),
                "message": "Verification initiated successfully.",
            }

        except Exception as e:
            # Release reservation on failure
            await BalanceService.release_reservation(reservation_id, db)
            logger.error(
                f"Purchase failed: {str(e)}",
                extra={"user_id": current_user.id},
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to initiate verification. Balance has been reserved.",
            )

    except Exception as e:
        logger.error(f"Purchase error: {str(e)}", extra={"user_id": current_user.id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during purchase.",
        )


@router.post("/check-area-code-affordability")
async def check_area_code_affordability(
    service_id: str,
    country_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Check if user can afford area code surcharge.

    Workstream C: Provider-specific minimums
    """
    try:
        # Get balance
        balance = await BalanceService.get_available_balance(current_user.id, db)

        # Calculate base price
        pricing = PricingCalculator.calculate_price(
            service_id=service_id,
            country_code=country_code,
            user_tier=current_user.subscription_tier,
        )

        service_price = Decimal(str(pricing["total_price"]))
        balance = Decimal(str(balance))

        # Check area code affordability
        can_afford, total_cost, shortfall = AreaCodeAffordabilityService.can_afford_area_code(
            current_balance=balance,
            service_price=service_price,
        )

        return {
            "can_afford": can_afford,
            "service_price": float(service_price),
            "area_code_surcharge": float(AreaCodeAffordabilityService.AREA_CODE_SURCHARGE),
            "total_cost": float(total_cost),
            "current_balance": float(balance),
            "shortfall": float(shortfall),
            "message": (
                f"Balance sufficient for area code selection"
                if can_afford
                else f"Need ${shortfall:.2f} more for area code selection"
            ),
        }

    except Exception as e:
        logger.error(f"Area code check error: {str(e)}", extra={"user_id": current_user.id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check area code affordability.",
        )


@router.get("/pricing-estimate")
async def get_pricing_estimate(
    service_id: str,
    country_code: str,
    capability: str = "sms",
    area_code: Optional[str] = None,
    current_user: User = Depends(get_current_user),
):
    """
    Get pricing estimate without purchasing.

    Workstream A: Normalize pricing
    """
    try:
        pricing = PricingCalculator.calculate_price(
            service_id=service_id,
            country_code=country_code,
            capability=capability,
            user_tier=current_user.subscription_tier,
            area_code=area_code,
        )

        return {
            "service_name": pricing.get("service_name"),
            "base_price": float(pricing.get("base_price", 0)),
            "tier_markup": float(pricing.get("tier_markup", 0)),
            "area_code_surcharge": float(pricing.get("area_code_surcharge", 0)),
            "total_price": float(pricing.get("total_price", 0)),
            "currency": "USD",
        }

    except Exception as e:
        logger.error(f"Pricing estimate error: {str(e)}", extra={"user_id": current_user.id})
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to calculate pricing estimate.",
        )
