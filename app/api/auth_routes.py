"""
Consolidated Authentication System - Single Source of Truth
"""

import asyncio
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.core.logging import get_logger
from app.core.session_manager import create_session, get_session, invalidate_session
from app.models.user import User
from app.services.event_tracking_service import EventTrackingService

logger = get_logger(__name__)
router = APIRouter(prefix="/api/auth", tags=["Authentication"])
security = HTTPBearer()
settings = get_settings()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    mfa_token: Optional[str] = None
    turnstile_token: Optional[str] = None


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    username: Optional[str] = None
    terms_accepted: bool = False
    turnstile_token: Optional[str] = None


class OnboardingStatusUpdateRequest(BaseModel):
    step: int


def _build_access_token(user: User) -> str:
    """Create a short-lived JWT access token."""
    payload = {
        "user_id": str(user.id),
        "email": user.email,
        "iat": datetime.now(timezone.utc),
        "jti": str(uuid.uuid4()),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiration_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


@router.post("/login")
async def login(login_data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate user. Returns access token in body, refresh token in HttpOnly cookie."""
    from app.core.turnstile import verify_turnstile

    if login_data.turnstile_token:
        if not await verify_turnstile(login_data.turnstile_token):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bot verification failed.")

    try:
        user = db.query(User).filter(User.email == login_data.email).first()
        if not user or not user.password_hash:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

        try:
            password_match = bcrypt.checkpw(
                login_data.password.encode("utf-8"),
                user.password_hash.encode("utf-8") if isinstance(user.password_hash, str) else user.password_hash,
            )
        except Exception:
            try:
                from passlib.context import CryptContext

                password_match = CryptContext(schemes=["bcrypt"], deprecated="auto").verify(
                    login_data.password, user.password_hash
                )
            except Exception:
                password_match = False

        if not password_match:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")

        if getattr(user, "mfa_enabled", False):
            if not login_data.mfa_token:
                return JSONResponse(content={"mfa_required": True, "user": {"email": user.email}})
            from app.services.mfa_service import MFAService

            if not MFAService.verify_token(user.mfa_secret, login_data.mfa_token):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA token")

        access_token = _build_access_token(user)
        refresh_token = secrets.token_urlsafe(32)

        user.last_login = datetime.now(timezone.utc)
        db.commit()

        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent")

        try:
            create_session(db, str(user.id), ip_address, user_agent, refresh_token, expires_days=30)
        except Exception as e:
            logger.warning(f"Session creation failed (non-fatal): {e}")

        try:
            EventTrackingService(db).track_login(user_id=str(user.id), ip_address=ip_address, user_agent=user_agent)
        except Exception as e:
            logger.warning(f"Failed to track login event: {e}")

        response = JSONResponse(
            content={
                "access_token": access_token,
                "token_type": "bearer",
                "redirect": "/dashboard",
                "user": {
                    "id": str(user.id),
                    "email": user.email,
                    "username": user.email.split("@")[0],
                    "credits": float(user.credits) if user.credits else 0.0,
                    "is_active": user.is_active,
                    "is_admin": user.is_admin,
                },
            }
        )
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,
            samesite="lax",
            max_age=30 * 86400,
        )
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Login failed")


# ---------------------------------------------------------------------------
# Refresh
# ---------------------------------------------------------------------------


@router.post("/refresh")
async def refresh_token(request: Request, db: Session = Depends(get_db)):
    """Issue a new access token using the HttpOnly refresh_token cookie."""
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token")

    session = get_session(db, token)
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")

    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    return {"access_token": _build_access_token(user), "token_type": "bearer"}


@router.post("/token/refresh")
async def token_refresh_native(request: Request, db: Session = Depends(get_db)):
    """Refresh tokens for native clients (body-based, returns both tokens)."""
    body = await request.json()
    token = body.get("refresh_token", "")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No refresh token")

    session = get_session(db, token)
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")

    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    new_token = secrets.token_urlsafe(32)
    create_session(db, user.id, new_token)
    invalidate_session(db, token)

    return {
        "access_token": _build_access_token(user),
        "refresh_token": new_token,
        "token_type": "bearer",
    }


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------


@router.post("/register")
async def register(register_data: RegisterRequest, db: Session = Depends(get_db)):
    """Register a new user."""
    from app.core.turnstile import verify_turnstile

    if register_data.turnstile_token:
        if not await verify_turnstile(register_data.turnstile_token):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Bot verification failed.")

    try:
        if db.query(User).filter(User.email == register_data.email).first():
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

        if not register_data.terms_accepted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You must accept the Terms of Service and Privacy Policy",
            )

        from passlib.context import CryptContext

        password_hash = CryptContext(schemes=["bcrypt"], deprecated="auto").hash(register_data.password)

        user = User(
            email=register_data.email,
            password_hash=password_hash,
            is_active=True,
            credits=0.0,
            terms_accepted=True,
            terms_accepted_at=datetime.now(timezone.utc),
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        try:
            EventTrackingService(db).track_signup(user_id=str(user.id), event_data={"email": user.email})
        except Exception as e:
            logger.warning(f"Failed to track signup event: {e}")

        try:
            from app.services.email_service import email_service

            verification_token = uuid.uuid4().hex
            user.verification_token = verification_token
            db.commit()
            base_url = settings.base_url or "https://vrenum.app"
            asyncio.create_task(email_service.send_verification_email(user.email, verification_token, base_url))
            asyncio.create_task(
                email_service.send_welcome_email(user.email, user_name=user.email.split("@")[0], base_url=base_url)
            )
        except Exception as e:
            logger.warning(f"Registration emails failed: {e}")

        return {
            "access_token": _build_access_token(user),
            "token_type": "bearer",
            "redirect": "/dashboard",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.email.split("@")[0],
                "credits": 0.0,
                "is_active": True,
            },
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Registration failed")


# ---------------------------------------------------------------------------
# Me
# ---------------------------------------------------------------------------


@router.get("/me")
async def get_current_user(user_id: str = Depends(get_current_user_id), db: Session = Depends(get_db)):
    """Get current user info."""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        return {
            "id": str(user.id),
            "email": user.email,
            "username": user.email.split("@")[0],
            "credits": float(user.credits) if user.credits else 0.0,
            "tier": getattr(user, "subscription_tier", "freemium") or "freemium",
            "free_verifications": int(user.free_verifications) if getattr(user, "free_verifications", None) else 0,
            "is_active": user.is_active,
            "onboarding_completed": bool(user.onboarding_completed),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get user error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to get user info")


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


@router.post("/logout")
async def logout(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: Session = Depends(get_db),
):
    """Revoke JWT + invalidate refresh session + clear cookie."""
    from app.services.auth_service import AuthService

    if credentials:
        AuthService(db).revoke_token(credentials.credentials)

    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        try:
            invalidate_session(db, refresh_token)
        except Exception as e:
            logger.warning(f"Session invalidation failed (non-fatal): {e}")

    response = JSONResponse(content={"message": "Successfully logged out"})
    response.delete_cookie("refresh_token")
    return response


# ---------------------------------------------------------------------------
# OTP
# ---------------------------------------------------------------------------


class OTPRequestModel(BaseModel):
    email: EmailStr


class OTPVerifyModel(BaseModel):
    email: EmailStr
    otp: str


@router.post("/otp/request")
async def request_otp(data: OTPRequestModel, db: Session = Depends(get_db)):
    """Send a 6-digit OTP. Rate-limited to 3/15min per email."""
    import random
    import string

    from app.core.cache import get_redis

    redis = get_redis()
    rate_key = f"otp_rate:{data.email}"
    count = redis.incr(rate_key)
    if count == 1:
        redis.expire(rate_key, 900)
    if count > 3:
        raise HTTPException(status_code=429, detail="Too many OTP requests. Try again in 15 minutes.")

    user = db.query(User).filter(User.email == data.email).first()
    if not user or not user.is_active:
        return {"message": "If that email exists, a code has been sent."}

    otp = "".join(random.choices(string.digits, k=6))
    redis.setex(f"otp:{data.email}", 600, otp)

    try:
        from app.services.email_service import email_service

        asyncio.create_task(email_service.send_otp_email(data.email, otp))
    except Exception as e:
        logger.warning(f"OTP email failed: {e}")

    return {"message": "If that email exists, a code has been sent."}


@router.post("/otp/verify")
async def verify_otp(data: OTPVerifyModel, db: Session = Depends(get_db)):
    """Verify OTP — returns access token in body, refresh token in HttpOnly cookie."""
    from app.core.cache import get_redis

    redis = get_redis()
    stored = redis.get(f"otp:{data.email}")

    if not stored or stored != data.otp.strip():
        raise HTTPException(status_code=401, detail="Invalid or expired code.")

    redis.delete(f"otp:{data.email}")

    user = db.query(User).filter(User.email == data.email).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid or expired code.")

    if not user.email_verified:
        user.email_verified = True

    user.last_login = datetime.now(timezone.utc)
    db.commit()

    access_token = _build_access_token(user)
    refresh_token = secrets.token_urlsafe(32)

    try:
        create_session(db, str(user.id), None, None, refresh_token, expires_days=30)
    except Exception as e:
        logger.warning(f"OTP session creation failed (non-fatal): {e}")

    try:
        EventTrackingService(db).track_login(user_id=str(user.id), ip_address=None, user_agent=None)
    except Exception as e:
        logger.warning(f"Failed to track OTP login event: {e}")

    response = JSONResponse(
        content={
            "access_token": access_token,
            "token_type": "bearer",
            "redirect": "/dashboard",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.email.split("@")[0],
                "credits": float(user.credits) if user.credits else 0.0,
                "is_active": user.is_active,
                "is_admin": user.is_admin,
            },
        }
    )
    response.set_cookie(
        key="refresh_token", value=refresh_token, httponly=True, secure=True, samesite="lax", max_age=30 * 86400
    )
    return response


# ---------------------------------------------------------------------------
# Onboarding helpers
# ---------------------------------------------------------------------------


def _get_user_from_token(token: str, db: Session) -> User:
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        user_id = payload.get("user_id")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.get("/onboarding-status")
async def get_onboarding_status(
    credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)
):
    user = _get_user_from_token(credentials.credentials, db)
    return {"completed": bool(user.onboarding_completed), "step": int(user.onboarding_step or 0)}


@router.put("/onboarding-status")
async def update_onboarding_status(
    data: OnboardingStatusUpdateRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    user = _get_user_from_token(credentials.credentials, db)
    user.onboarding_step = data.step
    db.commit()
    return {"status": "success", "step": user.onboarding_step}


@router.put("/onboarding-complete")
async def complete_onboarding(
    credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)
):
    user = _get_user_from_token(credentials.credentials, db)
    user.onboarding_completed = True
    user.onboarding_step = 6
    db.commit()
    return {"status": "completed"}
