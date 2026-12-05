from fastapi import APIRouter

from app.api.core.ads import router as ads_router
from app.api.core.ads_upload import router as ads_upload_router
from app.api.core.affiliate_endpoints import router as affiliate_router
from app.api.core.analytics_enhanced import router as analytics_enhanced_router
from app.api.core.api_key_endpoints import router as api_key_router
from app.api.core.auth import router as auth_router
from app.api.core.balance_sync import router as balance_sync_router
from app.api.core.blacklist import router as blacklist_router
from app.api.core.countries import router as countries_router
from app.api.core.dashboard_activity import router as dashboard_activity_router
from app.api.core.forwarding import router as forwarding_router
from app.api.core.gdpr import router as gdpr_router
from app.api.core.notification_endpoints import router as notification_router
from app.api.core.onesignal import router as onesignal_router
from app.api.core.preferences import router as preferences_router
from app.api.core.push_notifications import router as push_router
from app.api.core.referrals import router as referrals_router
from app.api.core.services import router as services_router
from app.api.core.system import router as system_router
from app.api.core.telegram import router as telegram_router
from app.api.core.textverified_balance import router as textverified_balance_router
from app.api.core.user_insights import router as user_insights_router
from app.api.core.user_profile import router as user_profile_router
from app.api.core.user_settings import router as user_settings_router
from app.api.core.user_settings_endpoints import router as user_settings_endpoints_router
from app.api.core.wallet import router as wallet_router
from app.api.core.webhooks import router as webhooks_router
from app.api.core.whitelabel_endpoints import router as whitelabel_router

router = APIRouter()

# router.include_router(auth_router, prefix="/api")  # Disabled - using auth_standalone
router.include_router(gdpr_router, prefix="/api")  # prefix=/gdpr → /api/gdpr
router.include_router(notification_router)  # prefix=/api/notifications (self-contained)
router.include_router(dashboard_activity_router)  # prefix=/api/dashboard (self-contained)
router.include_router(textverified_balance_router)  # prefix=/api/textverified (self-contained)
router.include_router(user_profile_router, prefix="/api")  # prefix=/user → /api/user
router.include_router(countries_router)  # prefix=/api/countries (self-contained)
router.include_router(services_router)
router.include_router(system_router)
router.include_router(api_key_router)  # prefix=/api/keys (self-contained)
router.include_router(user_settings_router, prefix="/api")  # prefix=/user → /api/user
router.include_router(user_settings_endpoints_router)  # prefix=/api/user (self-contained)
router.include_router(preferences_router)  # prefix=/api/user/preferences (self-contained)
router.include_router(affiliate_router)  # prefix=/api/affiliate (self-contained)
router.include_router(analytics_enhanced_router)  # prefix=/api/analytics (self-contained)
router.include_router(user_insights_router)  # prefix=/api/analytics (self-contained)
router.include_router(balance_sync_router)  # prefix=/api/balance (self-contained)
router.include_router(wallet_router)  # prefix=/wallet (mounted via billing_router)
router.include_router(blacklist_router)  # prefix=/api/blacklist (self-contained)
router.include_router(forwarding_router, prefix="/api")  # prefix=/forwarding → /api/forwarding
router.include_router(webhooks_router, prefix="/api")  # prefix=/webhooks → /api/webhooks
router.include_router(referrals_router, prefix="/api")  # prefix=/referrals → /api/referrals
router.include_router(telegram_router)  # prefix=/api/telegram (self-contained)
router.include_router(onesignal_router)
router.include_router(push_router)  # prefix=/api/push (self-contained)
router.include_router(whitelabel_router)  # prefix=/api/whitelabel (self-contained)
router.include_router(ads_router)  # prefix=/api/ads (self-contained)
router.include_router(ads_upload_router)  # prefix=/api/ads (self-contained)
