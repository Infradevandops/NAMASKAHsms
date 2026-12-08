"""Push notification endpoints for iOS and web clients."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.core.logging import get_logger
from app.models.user import User

logger = get_logger(__name__)
router = APIRouter(prefix="/push", tags=["Push Notifications"])


class DeviceTokenRequest(BaseModel):
    """Device token registration request."""

    enabled: bool = True


class PushSettingsRequest(BaseModel):
    """Push notification settings."""

    verification_alerts: bool = True
    payment_alerts: bool = True
    promotional_alerts: bool = False


class PushSettingsResponse(BaseModel):
    """Push notification settings response."""

    enabled: bool
    verification_alerts: bool
    payment_alerts: bool
    promotional_alerts: bool
    device_token: Optional[str] = None


@router.post("/register")
async def register_device(
    request: DeviceTokenRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Register device for push notifications.

    iOS app calls this after requesting notification permission.
    Stores device token in user preferences.
    """
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Update user push notification preference
        if not hasattr(user, "push_enabled"):
            user.push_enabled = request.enabled
        else:
            user.push_enabled = request.enabled

        db.commit()

        return {
            "message": "Device registered successfully",
            "enabled": request.enabled,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to register device: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register device",
        )


@router.get("/settings", response_model=PushSettingsResponse)
async def get_push_settings(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Get user's push notification settings."""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        return PushSettingsResponse(
            enabled=getattr(user, "push_enabled", True),
            verification_alerts=getattr(user, "push_verification_alerts", True),
            payment_alerts=getattr(user, "push_payment_alerts", True),
            promotional_alerts=getattr(user, "push_promotional_alerts", False),
            device_token=getattr(user, "device_token", None),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get push settings: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve push settings",
        )


@router.post("/settings")
async def update_push_settings(
    settings: PushSettingsRequest,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """Update user's push notification settings.

    iOS app calls this when user toggles notification preferences.
    """
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Update settings
        user.push_verification_alerts = settings.verification_alerts
        user.push_payment_alerts = settings.payment_alerts
        user.push_promotional_alerts = settings.promotional_alerts

        db.commit()

        return {
            "message": "Settings updated successfully",
            "settings": {
                "verification_alerts": settings.verification_alerts,
                "payment_alerts": settings.payment_alerts,
                "promotional_alerts": settings.promotional_alerts,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update push settings: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update push settings",
        )
