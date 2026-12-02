"""Chatbot Monitoring - Prometheus metrics and Sentry integration"""

from prometheus_client import Counter, Histogram, Gauge
from app.core.logging import get_logger

logger = get_logger(__name__)
import time
from functools import wraps


# Prometheus Metrics
chatbot_messages_total = Counter(
    "chatbot_messages_total",
    "Total chatbot messages processed",
    ["user_id", "message_type"],
)

chatbot_tickets_total = Counter(
    "chatbot_tickets_total",
    "Total support tickets created",
    ["priority", "status"],
)

chatbot_response_time = Histogram(
    "chatbot_response_time_seconds",
    "Chatbot response time in seconds",
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0),
)

chatbot_errors_total = Counter(
    "chatbot_errors_total",
    "Total chatbot errors",
    ["error_type"],
)

chatbot_sessions_active = Gauge(
    "chatbot_sessions_active",
    "Active chatbot sessions",
)

chatbot_authentication_total = Counter(
    "chatbot_authentication_total",
    "Total authentication attempts",
    ["status"],
)

chatbot_balance_queries = Counter(
    "chatbot_balance_queries_total",
    "Total balance queries",
)

chatbot_history_queries = Counter(
    "chatbot_history_queries_total",
    "Total history queries",
)

chatbot_conversation_length = Histogram(
    "chatbot_conversation_length",
    "Conversation message count",
    buckets=(1, 5, 10, 20, 50),
)


class ChatbotMetrics:
    """Chatbot metrics tracking"""

    @staticmethod
    def track_message(user_id: str, message_type: str):
        """Track message processing"""
        chatbot_messages_total.labels(user_id=user_id, message_type=message_type).inc()

    @staticmethod
    def track_ticket(priority: str, status: str):
        """Track ticket creation"""
        chatbot_tickets_total.labels(priority=priority, status=status).inc()

    @staticmethod
    def track_error(error_type: str):
        """Track error"""
        chatbot_errors_total.labels(error_type=error_type).inc()

    @staticmethod
    def track_authentication(status: str):
        """Track authentication attempt"""
        chatbot_authentication_total.labels(status=status).inc()

    @staticmethod
    def track_balance_query():
        """Track balance query"""
        chatbot_balance_queries.inc()

    @staticmethod
    def track_history_query():
        """Track history query"""
        chatbot_history_queries.inc()

    @staticmethod
    def track_conversation_length(length: int):
        """Track conversation length"""
        chatbot_conversation_length.observe(length)

    @staticmethod
    def set_active_sessions(count: int):
        """Set active sessions count"""
        chatbot_sessions_active.set(count)


def track_response_time(func):
    """Decorator to track response time"""

    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            duration = time.time() - start_time
            chatbot_response_time.observe(duration)

    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            duration = time.time() - start_time
            chatbot_response_time.observe(duration)

    # Return async wrapper if function is async
    if hasattr(func, "__await__"):
        return async_wrapper
    return sync_wrapper


class ChatbotMonitoring:
    """Chatbot monitoring and alerting"""

    @staticmethod
    def check_negative_balance_risk(user_id: str, balance: float):
        """Check for negative balance risk"""
        if balance < 0:
            logger.error(f"ALERT: Negative balance for user {user_id}: ${balance}")
            return True
        return False

    @staticmethod
    def check_stuck_reservations(reservation_age_seconds: int):
        """Check for stuck reservations"""
        if reservation_age_seconds > 3600:  # 1 hour
            logger.warning(
                f"ALERT: Stuck reservation detected (age: {reservation_age_seconds}s)"
            )
            return True
        return False

    @staticmethod
    def check_orphaned_records(orphan_count: int):
        """Check for orphaned records"""
        if orphan_count > 0:
            logger.warning(f"ALERT: {orphan_count} orphaned records detected")
            return True
        return False

    @staticmethod
    def check_high_error_rate(error_count: int, total_count: int):
        """Check for high error rate"""
        if total_count > 0:
            error_rate = error_count / total_count
            if error_rate > 0.05:  # 5% threshold
                logger.warning(f"ALERT: High error rate: {error_rate * 100:.1f}%")
                return True
        return False

    @staticmethod
    def check_slow_response_time(response_time_ms: float):
        """Check for slow response time"""
        if response_time_ms > 5000:  # 5 seconds
            logger.warning(f"ALERT: Slow response time: {response_time_ms}ms")
            return True
        return False

    @staticmethod
    def log_security_event(event_type: str, user_id: str, details: str):
        """Log security event"""
        logger.warning(
            f"SECURITY: {event_type} | User: {user_id} | Details: {details}"
        )

    @staticmethod
    def log_audit_event(action: str, user_id: str, resource: str, result: str):
        """Log audit event"""
        logger.info(
            f"AUDIT: {action} | User: {user_id} | Resource: {resource} | Result: {result}"
        )


# Sentry Integration
def setup_sentry_for_chatbot():
    """Setup Sentry for chatbot monitoring"""
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

        sentry_sdk.init(
            dsn="<SENTRY_DSN>",  # Set via environment variable
            integrations=[
                FastApiIntegration(),
                SqlalchemyIntegration(),
            ],
            traces_sample_rate=0.1,
            profiles_sample_rate=0.1,
            environment="production",
        )
        logger.info("Sentry initialized for chatbot monitoring")
    except Exception as e:
        logger.error(f"Failed to initialize Sentry: {str(e)}")
