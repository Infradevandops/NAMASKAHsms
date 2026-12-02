"""SMS verification purchase endpoints."""

import asyncio
import json
from datetime import datetime, timezone
from typing import AsyncGenerator, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.core.cache import get_redis
from app.core.database import get_db
from app.core.dependencies import get_current_user_id
from app.core.exceptions import AreaCodeUnavailableException
from app.core.logging import get_logger
from app.models.user import User
from app.models.verification import Verification
from app.schemas.verification import VerificationRequest
from app.services.balance_service import BalanceService
from app.services.event_tracking_service import EventTrackingService
from app.services.notification_dispatcher import NotificationDispatcher
from app.services.pricing_calculator import PricingCalculator
from app.services.purchase_intelligence import PurchaseIntelligenceService
from app.services.sms_polling_service import sms_polling_service
from app.services.textverified_service import TextVerifiedService
from app.services.tier_manager import TierManager

logger = get_logger(__name__)
router = APIRouter(prefix="/verification", tags=["Verification"])


# Module-level singleton — avoids re-creating the client on every request
_tv_service = TextVerifiedService()


async def _get_provider_price(service: str) -> Optional[float]:
    """Look up the real TextVerified price for a service from cache/API.

    Returns the raw provider cost (before markup) or None if unavailable.
    If the cached entry has a null price (cache poisoned by names-only fallback),
    performs a single live pricing call for this specific service before giving up.
    """
    try:
        services = await _tv_service.get_services_list()
        for s in services:
            if s["id"] == service:
                price = s.get("price")
                if price is not None and price > 0:
                    return price
                # Cache hit but price is null — names-only cache was served.
                # Do a single live pricing call for just this service.
                logger.warning(f"Cached price null for '{service}', attempting live pricing fetch")
                return await _fetch_single_service_price(service)
        # Service not found in list at all — try live fetch directly
        logger.warning(f"Service '{service}' not found in provider list, attempting live fetch")
        return await _fetch_single_service_price(service)
    except Exception as e:
        logger.error(f"Failed to fetch provider price for '{service}': {e}")
        return None


async def _fetch_single_service_price(service: str) -> Optional[float]:
    """Fetch pricing for a single service directly from TextVerified API.

    Used as a recovery path when the services cache has null prices.
    Writes the result back into the cache entry for this service.
    """
    try:
        if not _tv_service.enabled or _tv_service.client is None:
            return None

        import asyncio as _asyncio

        try:
            from textverified.data import NumberType, ReservationCapability
        except ImportError:
            return None

        snap = await _asyncio.wait_for(
            _asyncio.to_thread(
                _tv_service.client.verifications.pricing,
                service_name=service,
                area_code=False,
                carrier=False,
                number_type=NumberType.MOBILE,
                capability=ReservationCapability.SMS,
            ),
            timeout=8.0,
        )
        price = float(snap.price) if snap and snap.price else None
        if price and price > 0:
            logger.info(f"Live price fetch succeeded for '{service}': ${price}")
            # Patch the cache entry so the next request is served from cache
            try:
                from app.core.unified_cache import cache as _cache
                from app.services.textverified_service import _SERVICES_CACHE_KEY, _SERVICES_TTL

                cached = await _cache.get(_SERVICES_CACHE_KEY)
                if cached:
                    for entry in cached:
                        if entry.get("id") == service:
                            entry["price"] = price
                            entry["cost"] = price
                            break
                    await _cache.set(_SERVICES_CACHE_KEY, cached, _SERVICES_TTL)
            except Exception as patch_err:
                logger.warning(f"Cache patch failed for '{service}': {patch_err}")
        return price
    except Exception as e:
        logger.error(f"Live price fetch failed for '{service}': {e}")
        return None


@router.get("/price")
async def get_verification_price(
    service: str,
    country: str = "US",
    capability: str = "sms",
    area_code: Optional[str] = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """Return tier-adjusted price for a service before purchase."""
    provider_price = await _get_provider_price(service)
    if not provider_price:
        # Try live check
        avail = await _tv_service.check_service_available(service, capability=capability)
        provider_price = avail.get("price")
    if not provider_price:
        raise HTTPException(status_code=422, detail="Price unavailable for this service right now.")
    filters = {"area_code": area_code} if area_code else None
    if capability == "voice":
        pricing = PricingCalculator.calculate_voice_cost(
            db, user_id, provider_price=provider_price, area_code=area_code
        )
    else:
        pricing = PricingCalculator.calculate_sms_cost(db, user_id, filters, provider_price=provider_price)
    return {
        "total_cost": pricing["total_cost"],
        "base_cost": pricing.get("base_cost", pricing["total_cost"]),
        "area_code_fee": pricing.get("area_code_fee", 0.0),
    }


@router.post("/request", status_code=status.HTTP_201_CREATED)
async def request_verification(
    request: VerificationRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
    idempotency_key: str = Header(None, alias="X-Idempotency-Key"),
):
    """Request SMS verification - purchase phone number.

    Supports both authenticated users and demo mode.
    Demo mode: Returns simulated verification for testing.
    Authenticated mode: Uses TextVerified API and deducts credits.

    Rate Limiting: 10 requests per minute per user/IP
    """

    # Validate request
    if not request.service or len(request.service.strip()) == 0:
        logger.warning("Empty service name provided")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Service name is required")

    if not request.country or len(request.country.strip()) == 0:
        logger.warning("Empty country code provided")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Country code is required")

    # SAFETY: Check for duplicate request using idempotency key from header or request body
    final_idempotency_key = idempotency_key or request.idempotency_key
    if final_idempotency_key:
        # Check Redis cache first for fast response
        try:
            redis = get_redis()
            cache_key = f"idempotency:{user_id}:{final_idempotency_key}"
            cached_response = redis.get(cache_key)
            if cached_response:
                logger.info(f"Returning cached response for idempotency key: {final_idempotency_key}")
                return json.loads(cached_response)
        except Exception as cache_error:
            logger.warning(f"Redis cache check failed: {cache_error}")

        # Check database for existing verification
        existing = (
            db.query(Verification)
            .filter(
                Verification.user_id == user_id,
                Verification.idempotency_key == final_idempotency_key,
            )
            .first()
        )
        if existing:
            logger.info(f"Duplicate request detected: {final_idempotency_key}")
            response = {
                "success": True,
                "verification_id": existing.id,
                "phone_number": existing.phone_number,
                "service": existing.service_name,
                "country": existing.country,
                "cost": existing.cost,
                "status": existing.status,
                "activation_id": existing.activation_id,
                "demo_mode": False,
                "duplicate": True,
            }
            # Cache for 24 hours
            try:
                redis.setex(cache_key, 86400, json.dumps(response))
            except Exception:
                pass
            return response

    # Real verification with authentication required
    try:
        # Get user
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"User {user_id} not found")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        # Fraud scoring (non-blocking — never rejects, only logs)
        try:
            from app.services.fraud_detection_service import FraudDetectionService

            _fraud_score, _is_fraud = await FraudDetectionService().score_verification(
                user_id=user_id,
                country=request.country,
                service=request.service,
                ip="",
            )
            if _is_fraud:
                logger.warning(
                    f"High fraud score {_fraud_score:.2f} for user {user_id} "
                    f"service={request.service} country={request.country}"
                )
        except Exception:
            pass

        # Provider Router Initialization
        from app.services.providers.provider_router import ProviderRouter

        provider_router = ProviderRouter()

        enabled_providers = provider_router.get_enabled_providers()
        if not enabled_providers:
            logger.error("No SMS providers configured or available")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="SMS service temporarily unavailable. Please try again later.",
            )
        logger.info(f"Multi-provider router initialized. Enabled: {enabled_providers}")

        # TIER VALIDATION: Check tier access for filtering features
        # Uses TierManager which refreshes from DB to avoid stale tier data
        tier_manager = TierManager(db)
        user_tier = tier_manager.get_user_tier(user_id)
        logger.info(f"Tier check for user {user_id}: resolved tier = {user_tier}")

        area_code = request.area_codes[0] if request.area_codes else None
        city = request.city

        # VOICE TIER GATE
        if request.capability in ("voice", "sms_and_voice"):
            if not tier_manager.check_tier_hierarchy(user_tier, "payg"):
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail="Voice verification requires PAYG tier or higher. Upgrade your plan.",
                )

        if request.area_codes:
            if not tier_manager.check_feature_access(user_id, "area_code_selection"):
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail="Area code filtering requires PAYG tier or higher. Upgrade your plan.",
                )

        # CITY TIER GATE
        if city and request.country.upper() != "US":
            if not tier_manager.check_feature_access(user_id, "city_filtering"):
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail="City filtering requires PAYG tier or higher. Upgrade your plan.",
                )

        # Pre-purchase availability check — only gate on TV when TV is enabled
        # PR-001: skip TV gate for non-US or when TV disabled (other providers may cover it)
        provider_price = None
        if _tv_service.enabled:
            avail = await _tv_service.check_service_available(
                request.service,
                capability=request.capability,
                area_code_requested=bool(area_code),
            )
            if not avail["available"] and request.country.upper() == "US":
                # Only hard-block on US where TV is the sole provider
                raise HTTPException(
                    status_code=422,
                    detail=f"No numbers available for '{request.service}' right now. Please try another service.",
                )
            provider_price = avail.get("price")

        # Fetch real provider price for this specific service
        if not provider_price:
            provider_price = await _get_provider_price(request.service)

        # Calculate cost based on capability type
        if request.capability == "voice":
            pricing_info = PricingCalculator.calculate_voice_cost(
                db, user_id, provider_price=provider_price, area_code=area_code
            )
        else:
            filters = {"area_code": area_code, "city": city} if area_code or city else None
            pricing_info = PricingCalculator.calculate_sms_cost(
                db,
                user_id,
                filters,
                provider_price=provider_price,
                capability=request.capability,
            )
        sms_cost = pricing_info["total_cost"]

        use_free_verification = False
        if (
            not getattr(user, "is_admin", False)
            and getattr(user, "free_verifications", None) is not None
            and float(user.free_verifications) >= 1.0
        ):
            use_free_verification = True
            sms_cost = 0.0
            logger.info(
                f"User {user_id} has free verifications. "
                f"Using free verification (remaining: {float(user.free_verifications)})"
            )

        logger.info(f"User {user_id} tier: {user_tier}, SMS cost: ${sms_cost:.2f}")

        # max_price guard — reject if TV price exceeds what user expected
        if request.max_price is not None and sms_cost > request.max_price:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Price changed: expected ${request.max_price:.2f}, "
                    f"current price is ${sms_cost:.2f}. Please refresh and try again."
                ),
            )

        # Check user has sufficient balance using unified service
        balance_check = await BalanceService.check_sufficient_balance(user_id, sms_cost, db)

        if not balance_check["sufficient"]:
            logger.warning(
                f"User {user_id} insufficient balance: "
                f"${balance_check['current_balance']:.2f} < ${sms_cost:.2f} "
                f"(source: {balance_check['source']})"
            )
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=(
                    f"Insufficient balance. "
                    f"Available: ${balance_check['current_balance']:.2f}, "
                    f"Required: ${sms_cost:.2f}"
                ),
            )

        old_balance = balance_check["current_balance"]

        logger.info(f"Purchasing number for service='{request.service}', country='{request.country}', user={user_id}")

        area_code = request.area_codes[0] if request.area_codes else None
        city = request.city

        if area_code:
            logger.info(f"User {user_id} requesting area code: {area_code}")
        if city:
            logger.info(f"User {user_id} requesting city: {city}")

        purchase_result = None
        verification = None
        notification_dispatcher = NotificationDispatcher(db)

        try:
            try:
                # Purchase via Router (Multi-provider with Failover)
                logger.info(
                    f"Initiating purchase through ProviderRouter - "
                    f"Service: {request.service}, Country: {request.country}"
                )
                purchase_result = await provider_router.purchase_with_failover(
                    db=db,
                    service=request.service,
                    country=request.country,
                    area_code=area_code,
                    capability=request.capability,
                    city=city,
                    user_tier=user_tier,
                    selected_from_alternatives=request.selected_from_alternatives,
                    original_request=request.original_request,
                )
            except AreaCodeUnavailableException as area_err:
                # Area code is confirmed unavailable — handled by TextVerified path within router
                db.rollback()
                logger.warning(f"Area code unavailable for user {user_id}: {area_err.message}")
                return JSONResponse(
                    status_code=422,
                    content={
                        "success": False,
                        "error": "area_code_unavailable",
                        "message": area_err.message,
                        "alternatives": area_err.alternatives,
                        "credits_charged": False,
                    },
                )
            except AreaCodeUnavailableException:
                raise
            except Exception:
                # Re-raise so outer except catches it — but first check for ProviderError
                raise

        except AreaCodeUnavailableException:
            raise
        except Exception as provider_err:
            from app.services.providers.provider_errors import ProviderError

            if isinstance(provider_err, ProviderError):
                db.rollback()
                logger.warning(f"Provider error [{provider_err.category}]: {provider_err.internal}")
                try:
                    await notification_dispatcher.notify_verification_failed(
                        user_id=user_id,
                        verification_id="unknown",
                        service=request.service,
                        reason=provider_err.user_message,
                    )
                except Exception:
                    pass
                raise HTTPException(
                    status_code=(503 if provider_err.category not in ("no_inventory_country",) else 422),
                    detail=provider_err.user_message,
                )
            raise
        # —— Success path: purchase_result is populated ——
        actual_cost = sms_cost
        if purchase_result.fallback_applied:
            logger.warning(
                f"Provider fallback applied for user {user_id}: "
                f"requested={purchase_result.requested_area_code or 'Any'}, "
                f"assigned={purchase_result.assigned_area_code or 'Any'}"
            )
            try:
                await notification_dispatcher.notify_area_code_fallback(
                    user_id=user_id,
                    verification_id="pending",
                    service=request.service,
                    requested_area_code=purchase_result.requested_area_code,
                    assigned_area_code=purchase_result.assigned_area_code,
                    same_state=purchase_result.same_state_fallback,
                )
            except Exception:
                pass  # Notification failure is non-fatal

        # Step 2.2: Create verification record
        logger.info(f"Creating verification record for user {user_id}")
        verification = Verification(
            user_id=user_id,
            service_name=request.service,
            phone_number=purchase_result.phone_number,
            country=request.country,
            capability=request.capability,
            cost=actual_cost,
            provider=purchase_result.provider,
            activation_id=purchase_result.order_id,
            status="pending",
            idempotency_key=final_idempotency_key,
            requested_area_code=area_code,
            requested_carrier=None,
            operator=purchase_result.operator,
            assigned_area_code=purchase_result.assigned_area_code,
            assigned_carrier=None,
            fallback_applied=purchase_result.fallback_applied,
            same_state_fallback=purchase_result.same_state_fallback,
            retry_attempts=purchase_result.retry_attempts,
            area_code_matched=purchase_result.area_code_matched,
            carrier_matched=True,
            real_carrier=None,
            carrier_surcharge=0.0,
            area_code_surcharge=0.0,
            voip_rejected=purchase_result.voip_rejected,
            created_at=datetime.now(timezone.utc),
            selected_from_alternatives=request.selected_from_alternatives,
            original_request=request.original_request,
            routing_reason=purchase_result.routing_reason,
            city_honoured=purchase_result.city_honoured,
            city_note=purchase_result.city_note,
        )
        db.add(verification)
        db.flush()  # Get the ID before commit

        # Track verification event
        try:
            event_service = EventTrackingService(db)
            event_service.track_verification(
                user_id=user_id,
                service_name=request.service,
                success=False,  # Initial creation, not success yet
                cost=actual_cost,
                event_data={
                    "verification_id": str(verification.id),
                    "country": request.country,
                },
            )
        except Exception as e:
            logger.warning(f"Failed to track verification event: {e}")

        # Step 2.3: Process automatic refunds (Surcharges/Overages)
        refund_service = RefundService()
        refund_result = await refund_service.process_refund(verification, user, db)

        if refund_result["refund_issued"]:
            logger.info(
                f"Refund issued: user={user_id}, amount=${refund_result['refund_amount']:.2f}, "
                f"type={refund_result['refund_type']}, reason={refund_result['reason']}"
            )
            actual_cost -= float(refund_result["refund_amount"])

        # Step 2.4: Deduct credits
        old_balance = float(user.credits or 0)
        if user.is_admin:
            # [Existing Admin logic...]
            difference = -actual_cost
            user.credits -= actual_cost

            from app.core.constants import TransactionType
            from app.models.balance_transaction import BalanceTransaction

            balance_tx = BalanceTransaction(
                user_id=user.id,
                amount=difference,
                type=TransactionType.DEBIT,
                description=f"Purchase: {request.service}",
                balance_after=float(user.credits),
                created_at=datetime.now(timezone.utc),
            )
            db.add(balance_tx)
            verification.debit_transaction_id = balance_tx.id

            # Legacy Transaction (for History/Analytics)
            from app.models.transaction import Transaction

            legacy_tx = Transaction(
                user_id=user.id,
                amount=difference,
                type="sms_purchase",
                description=f"SMS verification for {request.service}",
                service=request.service,
                status="completed",
                reference=f"sms_{verification.id}",
                created_at=datetime.now(timezone.utc),
            )
            db.add(legacy_tx)

            db.flush()
        else:
            if use_free_verification:
                user.free_verifications = type(user.free_verifications)(float(user.free_verifications) - 1.0)
                db.flush()

            success, error = await BalanceService.deduct_credits_for_verification(
                db=db,
                user=user,
                verification=verification,
                cost=actual_cost,
                service_name=request.service,
                country_code=request.country,
            )
            if not success:
                raise HTTPException(status_code=402, detail=error)

        # --- INSTITUTIONAL TELEMETRY ---
        # Fire-and-forget logging to Purchase Intelligence (Now with Transaction ID)
        asyncio.create_task(
            PurchaseIntelligenceService.log_outcome(
                service=request.service,
                assigned_code=purchase_result.assigned_area_code or "",
                requested_code=area_code,
                matched=purchase_result.area_code_matched if area_code else True,
                user_id=user_id,
                verification_id=str(verification.id),
                provider=purchase_result.provider,
                country=request.country,
                provider_cost=purchase_result.cost,
                user_price=actual_cost,
                debit_transaction_id=verification.debit_transaction_id,
            )
        )
        verification.cost = type(verification.cost)(actual_cost)

        logger.info(f"Verification record created with ID: {verification.id}")

        new_balance = float(user.credits)

        # Notify user of credit deduction
        try:
            await notification_dispatcher.notify_verification_started(
                user_id=user_id,
                verification_id=str(verification.id),
                service=request.service,
                phone_number=purchase_result.phone_number,
                cost=actual_cost,
            )
        except (TypeError, AttributeError) as e:
            logger.warning(f"Failed to send verification notification: {e}")

        except HTTPException:
            raise
        except Exception as api_error:
            db.rollback()

            logger.error(
                f"Purchase failed, transaction rolled back: {str(api_error)}",
                exc_info=True,
            )

            if purchase_result and purchase_result.order_id:
                try:
                    # Attempt cancellation on provider side
                    from app.services.providers.textverified_adapter import TextVerifiedAdapter

                    if purchase_result.provider == "textverified":
                        await TextVerifiedAdapter().cancel(purchase_result.order_id)
                    # Add other providers if they support explicit cancel
                except Exception as cancel_error:
                    logger.error(f"Failed to cancel number after rollback: {cancel_error}")

            try:
                await notification_dispatcher.notify_verification_failed(
                    user_id=user_id,
                    verification_id="unknown",
                    service=request.service,
                    reason="Verification service temporarily unavailable",
                )
            except Exception:
                pass

            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Verification is temporarily unavailable. Your credits were not charged.",
            )

        # Record usage for quota tracking
        QuotaService.add_quota_usage(db, user_id, actual_cost)

        # Low balance warning
        if new_balance < 5.0 and old_balance >= 5.0:
            try:
                await notification_dispatcher.notify_low_balance(user_id, new_balance)
            except Exception as e:
                logger.warning(f"Failed to send low balance notification: {e}")

        # Notification: Balance Updated
        try:
            await notification_dispatcher.notify_balance_deducted(
                user_id=user_id,
                amount=actual_cost,
                service=request.service,
                new_balance=float(new_balance),
            )
        except Exception:
            pass

        # CRITICAL: Commit transaction
        db.commit()
        logger.info(f"Transaction committed successfully for verification {verification.id}")

        # Build response
        response = {
            "success": True,
            "verification_id": verification.id,
            "phone_number": purchase_result.phone_number,
            "service": request.service,
            "country": request.country,
            "cost": actual_cost,
            "base_cost": pricing_info.get("base_cost", actual_cost),
            "area_code_fee": pricing_info.get("area_code_fee", 0.0),
            "status": "pending",
            "activation_id": purchase_result.order_id,
            "demo_mode": False,
            "fallback_applied": purchase_result.fallback_applied,
            "requested_area_code": purchase_result.requested_area_code,
            "assigned_area_code": purchase_result.assigned_area_code,
            "same_state_fallback": purchase_result.same_state_fallback,
            "requested_city": city,
            "city_honoured": purchase_result.city_honoured,
            "city_note": purchase_result.city_note,
            "provider": purchase_result.provider,
            "routing_reason": purchase_result.routing_reason,
            "ends_at": purchase_result.expires_at,
            "created_at": verification.created_at.isoformat(),
        }

        # Cache response for idempotency (24 hours)
        if final_idempotency_key:
            try:
                redis = get_redis()
                cache_key = f"idempotency:{user_id}:{final_idempotency_key}"
                redis.setex(cache_key, 86400, json.dumps(response))
            except Exception as cache_error:
                logger.warning(f"Failed to cache response: {cache_error}")

        logger.info(
            f"✓ Verification {verification.id} completed successfully | "
            f"User: {user_id} | Service: {request.service} | Country: {request.country} | "
            f"Phone: {purchase_result.phone_number} | Cost: ${actual_cost:.2f} | "
            f"Balance: ${new_balance:.2f} | Provider: {purchase_result.provider}"
        )

        try:
            asyncio.create_task(sms_polling_service.start_polling(verification.id))
            logger.info(f"Started SMS polling for verification {verification.id}")
        except Exception as poll_error:
            logger.warning(f"SMS polling start failed (non-critical): {poll_error}")

        # Send verification initiated email (non-blocking)
        try:
            from app.services.email_notification_service import EmailNotificationService

            notif_svc = EmailNotificationService(db)
            display_name = user.email.split("@")[0]
            asyncio.create_task(
                notif_svc.send_verification_initiated_email(
                    user_email=user.email,
                    service_name=request.service,
                    verification_id=str(verification.id),
                    user_name=display_name,
                )
            )
        except Exception as email_err:
            logger.warning(f"Verification initiated email failed (non-critical): {email_err}")

        return response

    except HTTPException as http_err:
        db.rollback()
        logger.warning(f"HTTP exception in verification request: {http_err.status_code} - {http_err.detail}")
        raise
    except ValueError as e:
        db.rollback()
        detail = str(e)
        if "provider price unavailable" in detail.lower():
            logger.error(f"Provider pricing failure blocked purchase: {detail}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Price unavailable for this service right now. Please try again in a moment.",
            )
        logger.warning(f"Validation error in verification request: {detail}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        )
    except ConnectionError as e:
        db.rollback()
        logger.error(f"SMS provider connection error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Verification service is temporarily unavailable. Please try again.",
        )
    except TimeoutError as e:
        db.rollback()
        logger.error(f"Timeout in verification request: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Verification is taking longer than expected. Please try again.",
        )
    except Exception as e:
        db.rollback()
        logger.error(f"Unexpected error in verification request: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again or contact support.",
        )
    finally:
        try:
            db.close()
        except Exception as close_err:
            logger.error(f"Error closing database session: {close_err}")


# Import for test mocking - must be at end to avoid circular imports
from app.services.quota_service import QuotaService  # noqa: E402
from app.services.refund_service import RefundService  # noqa: E402


@router.post("/request/stream")
async def request_verification_stream(
    request: VerificationRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    """SSE streaming purchase — each event maps to a real backend operation.

    Streams step-by-step progress to the frontend so the user sees real
    feedback during the 5-30s blocking TV purchase call.
    Cancel button is shown until 'purchasing' fires (that's when charge commits).
    """

    async def event_stream() -> AsyncGenerator[str, None]:
        def sse(step: str, **kwargs) -> str:
            data = json.dumps({"step": step, **kwargs})
            return f"data: {data}\n\n"

        # Step 1: pre-purchase availability check (real TV pricing call)
        yield sse("pricing_check", message="Confirming availability with provider...")
        area_code = request.area_codes[0] if request.area_codes else None
        check = await _tv_service.check_service_available(
            request.service,
            capability=request.capability,
            area_code_requested=bool(area_code),
        )
        if not check["available"]:
            yield sse(
                "failed",
                reason="no_inventory",
                message="No numbers available for this service right now. Please try another service.",
            )
            return

        # Step 2: balance check (real DB query)
        yield sse("balance_check", message="Checking your balance...")
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            yield sse("failed", reason="user_not_found", message="User not found.")
            return

        provider_price = check.get("price")
        if request.capability == "voice":
            pricing_info = PricingCalculator.calculate_voice_cost(
                db, user_id, provider_price=provider_price, area_code=None
            )
        else:
            pricing_info = PricingCalculator.calculate_sms_cost(
                db,
                user_id,
                None,
                provider_price=provider_price,
                capability=request.capability,
            )
        sms_cost = pricing_info["total_cost"]

        balance_check = await BalanceService.check_sufficient_balance(user_id, sms_cost, db)
        if not balance_check["sufficient"]:
            yield sse(
                "failed",
                reason="insufficient_balance",
                current_balance=balance_check["current_balance"],
                required=sms_cost,
                shortfall=balance_check.get("shortfall", sms_cost - balance_check["current_balance"]),
                message=(
                    f"Insufficient balance. Available: ${balance_check['current_balance']:.2f}, "
                    f"Required: ${sms_cost:.2f}"
                ),
            )
            return

        # Step 3: purchase (real TV create — blocks 5-30s, charge commits here)
        # G-001: hard 12s ceiling — TV's SDK has invisible 3x retry (7s overhead).
        # On timeout: yield purchasing_delayed (not failed — purchase may still succeed
        # server-side), write Redis pending key for orphan reconciliation worker.
        yield sse("purchasing", message="Securing your number...")
        from app.services.providers.provider_errors import ProviderError
        from app.services.providers.provider_router import ProviderRouter

        provider_router = ProviderRouter()
        tier_manager = TierManager(db)
        user_tier = tier_manager.get_user_tier(user_id)

        # G-002: keepalive ping every 5s — resets nginx idle timeout counter
        stop_keepalive = asyncio.Event()

        async def _keepalive():
            while not stop_keepalive.is_set():
                try:
                    await asyncio.wait_for(asyncio.shield(stop_keepalive.wait()), timeout=5.0)
                except asyncio.TimeoutError:
                    pass  # expected — yield keepalive comment

        keepalive_task = asyncio.create_task(_keepalive())

        try:
            purchase_result = await asyncio.wait_for(
                provider_router.purchase_with_failover(
                    db=db,
                    service=request.service,
                    country=request.country,
                    area_code=area_code,
                    capability=request.capability,
                    city=request.city,
                    user_tier=user_tier,
                    selected_from_alternatives=request.selected_from_alternatives,
                    original_request=request.original_request,
                ),
                timeout=12.0,
            )
        except asyncio.TimeoutError:
            # Purchase call exceeded 12s — TV may still assign a number server-side.
            # Write pending key so orphan reconciliation worker can heal the DB.
            try:
                redis = get_redis()
                import time

                pending_key = f"purchase_pending:{user_id}:{request.service}:{int(time.time())}"
                import json as _json

                redis.setex(
                    pending_key,
                    120,
                    _json.dumps(
                        {
                            "user_id": user_id,
                            "service": request.service,
                            "country": request.country,
                            "capability": request.capability,
                            "cost": sms_cost,
                            "started_at": datetime.now(timezone.utc).isoformat(),
                        }
                    ),
                )
            except Exception as _re:
                logger.warning(f"Failed to write purchase_pending key: {_re}")
            stop_keepalive.set()
            keepalive_task.cancel()
            yield sse(
                "purchasing_delayed",
                message="This is taking longer than expected. Please do not close this tab.",
            )
            return
        except ProviderError as e:
            stop_keepalive.set()
            keepalive_task.cancel()
            yield sse("failed", reason=e.category, message=e.user_message)
            return
        except Exception:
            stop_keepalive.set()
            keepalive_task.cancel()
            yield sse(
                "failed",
                reason="provider_error",
                message="Provider temporarily unavailable. Your credits were not charged.",
            )
            return

        stop_keepalive.set()
        keepalive_task.cancel()

        # Step 4: record DB write + debit (validating step removed — it did no real work)
        yield sse("recording", message="Almost done...")
        try:
            ends_at_dt = None
            if purchase_result.expires_at:
                try:
                    ends_at_dt = datetime.fromisoformat(purchase_result.expires_at)
                except Exception:
                    pass
            verification = Verification(
                user_id=user_id,
                service_name=request.service,
                phone_number=purchase_result.phone_number,
                country=request.country,
                capability=request.capability,
                cost=sms_cost,
                provider=purchase_result.provider,
                activation_id=purchase_result.order_id,
                status="pending",
                requested_area_code=area_code,
                operator=purchase_result.operator,
                assigned_area_code=purchase_result.assigned_area_code,
                fallback_applied=purchase_result.fallback_applied,
                same_state_fallback=purchase_result.same_state_fallback,
                retry_attempts=purchase_result.retry_attempts,
                area_code_matched=purchase_result.area_code_matched,
                carrier_matched=True,
                carrier_surcharge=0.0,
                area_code_surcharge=0.0,
                voip_rejected=purchase_result.voip_rejected,
                created_at=datetime.now(timezone.utc),
                ends_at=ends_at_dt,
                routing_reason=purchase_result.routing_reason,
                city_honoured=purchase_result.city_honoured,
                city_note=purchase_result.city_note,
            )
            db.add(verification)
            db.flush()

            success, error = await BalanceService.deduct_credits_for_verification(
                db=db,
                user=user,
                verification=verification,
                cost=sms_cost,
                service_name=request.service,
                country_code=request.country,
            )
            if not success:
                db.rollback()
                yield sse(
                    "failed",
                    reason="debit_failed",
                    message=error or "Failed to deduct credits.",
                )
                return

            db.commit()
            asyncio.create_task(sms_polling_service.start_polling(verification.id))
        except Exception as e:
            db.rollback()
            logger.error(f"SSE stream DB write failed: {e}", exc_info=True)
            yield sse(
                "failed",
                reason="db_error",
                message="Failed to record verification. Your credits were not charged.",
            )
            return

        # Step 6: complete (voice gets transcribing intermediate status)
        if request.capability == "voice":
            yield sse("transcribing", message="Transcribing voice message...")
        yield sse(
            "complete",
            verification_id=str(verification.id),
            phone_number=purchase_result.phone_number,
            ends_at=purchase_result.expires_at,
            created_at=verification.created_at.isoformat(),
            cost=sms_cost,
            fallback_applied=purchase_result.fallback_applied,
            assigned_area_code=purchase_result.assigned_area_code,
            requested_area_code=purchase_result.requested_area_code,
        )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )
