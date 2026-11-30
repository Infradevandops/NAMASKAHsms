"""Webhook idempotency middleware to prevent duplicate processing."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import Request

from app.core.cache import cache_manager
from app.core.logging import get_logger

logger = get_logger(__name__)


class WebhookIdempotencyManager:
    """Manage webhook idempotency and replay detection."""

    CACHE_PREFIX = "webhook:idempotency"
    CACHE_TTL = 86400 * 7  # 7 days retention

    @staticmethod
    def get_idempotency_key(request: Request) -> Optional[str]:
        """Extract idempotency key from request headers."""
        # Check common header variations
        for header in ["Idempotency-Key", "X-Idempotency-Key", "X-Request-ID", "X-Idempotent-ID"]:
            value = request.headers.get(header)
            if value:
                return value.strip()
        return None

    @staticmethod
    def cache_key(webhook_id: str, request_id: str) -> str:
        """Generate cache key for idempotency tracking."""
        return f"{WebhookIdempotencyManager.CACHE_PREFIX}:{webhook_id}:{request_id}"

    @classmethod
    async def check_duplicate(cls, webhook_id: str, request_id: str) -> Optional[dict]:
        """
        Check if webhook has been processed before.

        Returns:
            None if not seen before (safe to process)
            dict with cached response if duplicate detected
        """
        if not request_id:
            return None

        try:
            cached = cache_manager.get(cls.cache_key(webhook_id, request_id))
            if cached:
                logger.info(f"Duplicate webhook detected: {webhook_id}:{request_id}")
                return cached
            return None
        except Exception as e:
            logger.warning(f"Idempotency check failed: {e}")
            return None

    @classmethod
    async def record_response(
        cls,
        webhook_id: str,
        request_id: str,
        response_data: dict,
        status_code: int,
    ) -> bool:
        """
        Cache webhook response for idempotency.

        Args:
            webhook_id: Unique webhook identifier
            request_id: Request/idempotency key
            response_data: Response body to cache
            status_code: HTTP status code
        """
        if not request_id:
            return True

        try:
            cache_value = {
                "status": status_code,
                "data": response_data,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            cache_manager.set(
                cls.cache_key(webhook_id, request_id),
                cache_value,
                ttl=cls.CACHE_TTL,
            )
            logger.debug(f"Recorded webhook response: {webhook_id}:{request_id}")
            return True
        except Exception as e:
            logger.warning(f"Failed to record webhook response: {e}")
            return False

    @classmethod
    async def clear_cache(cls, webhook_id: str, request_id: str) -> bool:
        """Clear cached response for a webhook."""
        try:
            cache_manager.delete(cls.cache_key(webhook_id, request_id))
            return True
        except Exception as e:
            logger.warning(f"Failed to clear webhook cache: {e}")
            return False


webhook_idempotency = WebhookIdempotencyManager()
