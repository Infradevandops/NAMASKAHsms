"""Core configuration management using Pydantic Settings."""

from functools import lru_cache
from typing import List, Optional, Union

from pydantic import ConfigDict, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Basic app settings
    app_name: str = "VRENUM SMS"
    version: str = "4.9.9"
    environment: str = "development"
    debug: bool = False

    # Server settings
    host: str = "127.0.0.1"
    port: int = 8000
    base_url: str = "http://localhost:8000"

    # Security settings (must be set via environment variables in production)
    secret_key: str = ""
    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 15

    @property
    def jwt_expiration_hours(self) -> int:
        """Backward-compat — callers that read hours still work."""
        return max(1, self.jwt_expiration_minutes // 60)

    @property
    def jwt_expiry_hours(self) -> int:
        return self.jwt_expiration_hours

    @property
    def jwt_expiry_seconds(self) -> int:
        return self.jwt_expiration_minutes * 60

    # Database settings - prioritize DATABASE_URL env var
    database_url: str = ""
    database_echo: bool = False

    @field_validator("database_url", mode="before")
    @classmethod
    def set_database_url(cls, v):
        """Prioritize DATABASE_URL env var, fallback to SQLite only in dev."""
        import os

        # Check environment variable first
        env_url = os.getenv("DATABASE_URL")
        if env_url:
            return env_url
        # Use provided value if set
        if v:
            return v
        # Fallback to SQLite only in non-production
        if os.getenv("ENVIRONMENT") == "production":
            raise ValueError("DATABASE_URL must be set in production")
        return "sqlite:///./data/vrenum.db"

    # Redis settings
    redis_url: str = "redis://localhost:6379/0"
    redis_password: Optional[str] = None

    # Email settings
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    resend_api_key: Optional[str] = None
    smtp_use_tls: bool = True
    from_email_address: Optional[str] = None

    # Dedicated sending addresses — set these in .env.production
    # from_email_address  → the address that appears in the From: header (e.g. hello@vrenum.app)
    # support_email       → shown in email footers and error pages (e.g. support@vrenum.app)
    # admin_notify_email  → where system alerts go (revenue-zero, DB down, etc.)
    support_email: str = "support@vrenum.app"
    admin_notify_email: Optional[str] = None  # falls back to admin_email if not set

    @property
    def effective_admin_notify_email(self) -> Optional[str]:
        """Where to send system alerts — admin_notify_email or admin_email."""
        return self.admin_notify_email or self.admin_email

    # Backward-compat aliases
    @property
    def smtp_host(self) -> str:
        return self.smtp_server

    @property
    def smtp_user(self) -> Optional[str]:
        return self.smtp_username

    @property
    def from_email(self) -> str:
        return self.from_email_address or self.smtp_username or "onboarding@resend.dev"

    # External API settings
    textverified_api_key: Optional[str] = None
    textverified_user_id: Optional[str] = None
    textverified_email: Optional[str] = None  # used as api_username by TextVerifiedService
    textverified_webhook_secret: Optional[str] = None  # whsec_... from TV API Webhooks page
    paystack_secret_key: Optional[str] = None
    paystack_public_key: Optional[str] = None

    # Google OAuth settings
    google_client_id: Optional[str] = None
    google_client_secret: Optional[str] = None

    # Telegram Bot settings
    telegram_bot_token: Optional[str] = None
    telegram_webhook_secret: Optional[str] = None

    # Firebase Cloud Messaging settings
    fcm_server_key: Optional[str] = None
    fcm_vapid_key: Optional[str] = None
    firebase_service_account_json: Optional[str] = None

    # OneSignal Push Notification settings
    onesignal_app_id: Optional[str] = None
    onesignal_api_key: Optional[str] = None

    # Multi-provider SMS settings
    telnyx_api_key: Optional[str] = None
    telnyx_enabled: bool = False
    telnyx_timeout: int = 30
    fivesim_api_key: Optional[str] = None
    fivesim_enabled: bool = False
    fivesim_timeout: int = 30
    pvapins_api_key: Optional[str] = None
    pvapins_enabled: bool = False
    pvapins_timeout: int = 30
    enable_provider_failover: bool = True
    prefer_enterprise_provider: bool = False

    # Feature flags
    enable_registration: bool = True
    enable_email_verification: bool = False
    enable_sms_forwarding: bool = True
    enable_webhooks: bool = True

    # Rate limiting
    rate_limit_per_minute: int = 60
    rate_limit_burst: int = 100

    # Logging
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # CORS settings
    cors_origins: Union[str, List[str]] = "http://localhost:3000,http://localhost:8000"
    cors_allow_credentials: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        """Parse CORS origins — reject wildcard in production."""
        import os

        if value == "*" and os.getenv("ENVIRONMENT", "development") == "production":
            base = os.getenv("BASE_URL", "")
            return [base] if base else []
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",")]
        return value

    # File upload settings
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    upload_dir: str = "uploads"

    # Ads portal settings
    ads_require_review: bool = False  # Auto-publish user ads (no admin review)
    max_ad_image_size_mb: int = 5
    ad_image_allowed_types: str = "image/jpeg,image/png,image/webp"

    # Pagination
    default_page_size: int = 20
    max_page_size: int = 100

    # Cache settings
    cache_ttl: int = 300  # 5 minutes

    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    sentry_dsn: Optional[str] = None
    sentry_traces_sample_rate: float = 0.1
    sentry_profiles_sample_rate: float = 0.1

    # Security headers
    enable_security_headers: bool = True
    enable_csrf_protection: bool = True

    # Session settings
    session_timeout: int = 3600  # 1 hour

    # Webhook settings
    webhook_timeout: int = 30
    webhook_retry_attempts: int = 3

    # SMS settings
    sms_provider: str = "textverified"
    sms_timeout: int = 300  # 5 minutes
    price_markup: float = 1.1

    # Payment settings
    payment_provider: str = "paystack"
    payment_webhook_timeout: int = 30
    # NGN/USD rate — update this when rate drifts significantly.
    # Last updated: May 2026. Current market rate ~1650.
    ngn_usd_rate: float = 1650.0
    # Paystack customer collection floor for the currently integrated NGN route.
    # Override only from the merchant's verified Paystack account configuration.
    paystack_min_collection_ngn: float = 50.0
    # Crypto minima are intentionally unset by default. Enable each asset only
    # after its network, dust/fee and manual-settlement thresholds are approved.
    crypto_minimum_usd_btc: Optional[float] = None
    crypto_minimum_usd_eth: Optional[float] = None
    crypto_minimum_usd_sol: Optional[float] = None
    crypto_minimum_usd_ltc: Optional[float] = None

    # Crypto Settlement Addresses — must be set via environment variables in production
    btc_address: Optional[str] = None
    bitcoin_address: Optional[str] = None  # Alias for btc_address
    eth_address: Optional[str] = None
    ethereum_address: Optional[str] = None  # Alias for eth_address
    sol_address: Optional[str] = None
    solana_address: Optional[str] = None  # Alias for sol_address
    ltc_address: Optional[str] = None
    litecoin_address: Optional[str] = None  # Alias for ltc_address
    usdt_address: Optional[str] = None  # USDT (ERC-20)

    @property
    def effective_btc_address(self) -> Optional[str]:
        """Return BTC address from either btc_address or bitcoin_address."""
        return self.btc_address or self.bitcoin_address

    @property
    def effective_eth_address(self) -> Optional[str]:
        """Return ETH address from either eth_address or ethereum_address."""
        return self.eth_address or self.ethereum_address

    @property
    def effective_sol_address(self) -> Optional[str]:
        """Return SOL address from either sol_address or solana_address."""
        return self.sol_address or self.solana_address

    @property
    def effective_ltc_address(self) -> Optional[str]:
        """Return LTC address from either ltc_address or litecoin_address."""
        return self.ltc_address or self.litecoin_address

    # Admin settings
    admin_email: Optional[str] = None
    admin_password: Optional[str] = None

    # Tier settings
    default_tier: str = "freemium"
    enable_tier_upgrades: bool = True

    # Notification settings
    enable_push_notifications: bool = True
    enable_email_notifications: bool = True
    enable_sms_notifications: bool = False

    # Analytics
    enable_analytics: bool = True
    analytics_retention_days: int = 90

    # Backup settings
    backup_enabled: bool = False
    backup_interval_hours: int = 24

    # SMS polling
    sms_polling_initial_interval_seconds: float = 5.0
    sms_polling_later_interval_seconds: float = 10.0
    sms_polling_max_minutes: int = 10
    sms_polling_error_backoff_seconds: float = 15.0

    # Development settings
    reload: bool = False
    workers: int = 1

    @field_validator("secret_key", "jwt_secret_key")
    @classmethod
    def validate_key_length(cls, value):
        """Validate secret keys are at least 32 characters in production."""
        import os

        if os.getenv("ENVIRONMENT") == "production":
            if not value or len(value) < 32:
                raise ValueError("Secret keys must be at least 32 characters long and set in production")
        if value and len(value) < 32:
            raise ValueError("Secret keys must be at least 32 characters long")
        return value

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value):
        """Validate database URL format."""
        if not value:
            raise ValueError("Database URL is required")
        return value

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value):
        """Validate base URL format."""
        if not value.startswith(("http://", "https://")):
            raise ValueError("Base URL must start with http:// or https://")
        return value

    model_config = ConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Global settings instance
settings = get_settings()
