"""User - related database models."""

from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class User(BaseModel):
    """User account model."""

    __tablename__ = "users"

    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=True)  # Nullable for OAuth users
    credits = Column(Numeric(10, 4), default=0.0, nullable=False)
    free_verifications = Column(Numeric(10, 4), default=1.0, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    is_moderator = Column(Boolean, default=False, nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    verification_token = Column(String)
    reset_token = Column(String)
    reset_token_expires = Column(DateTime)

    # Subscription tier (Task: Versioning)
    subscription_tier = Column(String(20), default="freemium", nullable=False, index=True)
    tier_upgraded_at = Column(DateTime)  # When user last upgraded
    tier_expires_at = Column(DateTime)  # For subscription expiration

    # Pricing enforcement fields
    bonus_sms_balance = Column(Numeric(10, 4), default=0.0, nullable=False)  # Freemium bonus SMS
    monthly_quota_used = Column(Numeric(10, 4), default=0.0, nullable=False)  # Current month usage
    monthly_quota_reset_date = Column(DateTime, nullable=True)  # Last reset date

    referral_code = Column(String, unique=True, index=True)
    referred_by = Column(String)
    referral_earnings = Column(Numeric(10, 4), default=0.0, nullable=False)

    # Terms acceptance
    terms_accepted = Column(Boolean, default=False, nullable=False)
    terms_accepted_at = Column(DateTime, nullable=True)

    # MFA
    mfa_secret = Column(String(64), nullable=True)
    mfa_enabled = Column(Boolean, default=False, nullable=False)

    # Push notifications (iOS + web)
    push_enabled = Column(Boolean, default=True, nullable=False)
    push_verification_alerts = Column(Boolean, default=True, nullable=False)
    push_payment_alerts = Column(Boolean, default=True, nullable=False)
    push_promotional_alerts = Column(Boolean, default=False, nullable=False)

    # Google OAuth fields
    google_id = Column(String(255), nullable=True, index=True)
    provider = Column(String(50), default="email", nullable=False)
    avatar_url = Column(String(500), nullable=True)

    # Token management fields (Task 1.2)
    refresh_token = Column(String, nullable=True, unique=True, index=True)
    refresh_token_expires = Column(DateTime, nullable=True)
    last_login = Column(DateTime, nullable=True)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    subscription_start_date = Column(DateTime, nullable=True)
    annual_renewal_at = Column(DateTime, nullable=True)  # Next annual renewal date
    billing_period = Column(String(20), nullable=True, default="monthly")  # monthly | annual

    # User preferences (language/currency)
    language = Column(String(10), default="en", nullable=False)
    currency = Column(String(10), default="USD", nullable=False)

    # Onboarding wizard
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    onboarding_step = Column(Integer, default=0, nullable=False)

    # Affiliate fields
    affiliate_id = Column(String(50), nullable=True)
    partner_type = Column(String(50), nullable=True)
    commission_tier = Column(String(50), nullable=True)
    is_affiliate = Column(Boolean, default=False, nullable=False)

    # Credit hold for failed refunds
    credit_hold_amount = Column(Numeric(10, 4), default=0.0, nullable=False)
    credit_hold_reason = Column(String, nullable=True)
    credit_hold_until = Column(DateTime, nullable=True)
    last_reconciliation_at = Column(DateTime, nullable=True)

    # Admin management fields

    is_active = Column(Boolean, default=True, nullable=False)
    is_suspended = Column(Boolean, default=False, nullable=False)
    suspended_at = Column(DateTime, nullable=True)
    suspension_reason = Column(String(500), nullable=True)
    is_banned = Column(Boolean, default=False, nullable=False)
    banned_at = Column(DateTime, nullable=True)
    ban_reason = Column(String(500), nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    deletion_reason = Column(String(500), nullable=True)

    # Relationships
    notifications = relationship("Notification", back_populates="user")
    notification_preferences = relationship("NotificationPreference", back_populates="user")
    device_tokens = relationship("DeviceToken", back_populates="user")
    activities = relationship("Activity", back_populates="user", lazy="select")
    balance_transactions = relationship("BalanceTransaction", back_populates="user")
    commissions = relationship("AffiliateCommission", back_populates="affiliate")
    enterprise_account = relationship("EnterpriseAccount", back_populates="user", uselist=False)
    revenue_shares = relationship("RevenueShare", back_populates="partner")
    payout_requests = relationship("PayoutRequest", back_populates="affiliate")
    reseller_account = relationship("ResellerAccount", back_populates="user", uselist=False)
    # OLD whitelabel relationship removed
    # partner_features = relationship("PartnerFeature", back_populates="partner")
    telegram_connection = relationship("TelegramConnection", back_populates="user", uselist=False)
    telegram_forwarding_rule = relationship("TelegramForwardingRule", back_populates="user", uselist=False)
    whitelabel_domains = relationship("WhitelabelDomain", back_populates="user")
    whitelabel_branding = relationship("WhitelabelBranding", back_populates="user", uselist=False)
    whitelabel_email_templates = relationship("WhitelabelEmailTemplate", back_populates="user")

    def __repr__(self) -> str:
        return f"<User email={self.email}>"


# APIKey is defined in app/models/api_key.py to avoid duplication


class Webhook(BaseModel):
    """Webhook configuration for notifications."""

    __tablename__ = "webhooks"

    user_id = Column(String, nullable=False, index=True)
    name = Column(String(100), nullable=False, default="Unnamed Webhook")
    url = Column(String, nullable=False)
    secret = Column(String(100), nullable=True)
    events = Column(String, nullable=False, default="*")  # Comma-separated events or *
    is_active = Column(Boolean, default=True, nullable=False)
    last_delivery_at = Column(DateTime, nullable=True)
    last_success = Column(DateTime, nullable=True)
    last_failure = Column(DateTime, nullable=True)
    last_error = Column(String(500), nullable=True)

    def __repr__(self) -> str:
        return f"<Webhook name={self.name}>"


class NotificationSettings(BaseModel):
    """User notification preferences."""

    __tablename__ = "notification_settings"

    user_id = Column(String, unique=True, nullable=False, index=True)
    email_on_sms = Column(Boolean, default=True, nullable=False)
    email_on_low_balance = Column(Boolean, default=True, nullable=False)
    low_balance_threshold = Column(Numeric(10, 4), default=1.0, nullable=False)

    def __repr__(self) -> str:
        return f"<NotificationSettings id={self.id}>"


class Referral(BaseModel):
    """Referral tracking."""

    __tablename__ = "referrals"

    referrer_id = Column(String, nullable=False, index=True)
    referred_id = Column(String, nullable=False, index=True)
    reward_amount = Column(Numeric(10, 4), default=1.0, nullable=False)

    def __repr__(self) -> str:
        return f"<Referral id={self.id}>"


class Subscription(BaseModel):
    """User subscription plans."""

    __tablename__ = "subscriptions"

    user_id = Column(String, unique=True, nullable=False, index=True)
    plan = Column(String, nullable=False)
    status = Column(String, default="active", nullable=False)
    price = Column(Numeric(10, 4), nullable=False)
    discount = Column(Numeric(10, 4), default=0.0, nullable=False)
    duration = Column(Numeric(10, 4), default=0, nullable=False)
    expires_at = Column(DateTime)
    cancelled_at = Column(DateTime)

    def __repr__(self) -> str:
        return f"<Subscription id={self.id}>"


# InAppNotification is defined in system.py to avoid duplication
