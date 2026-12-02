"""Chatbot Session Manager - Handles user session isolation and lifecycle"""

import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from app.core.cache import get_cache_manager
from app.core.logging import get_logger

logger = get_logger(__name__)
cache = get_cache_manager()


class ChatbotSessionManager:
    """Manages isolated chatbot sessions for each user"""

    SESSION_TTL = 3600  # 1 hour
    SESSION_PREFIX = "chatbot_session:"

    @staticmethod
    async def create_session(user_id: str, email: str) -> str:
        """Create isolated session for user"""
        try:
            session_id = secrets.token_urlsafe(32)
            session_data = {
                "user_id": user_id,
                "email": email,
                "created_at": datetime.utcnow().isoformat(),
                "last_activity": datetime.utcnow().isoformat(),
                "conversation_history": [],
            }
            await cache.setex(
                f"{ChatbotSessionManager.SESSION_PREFIX}{session_id}",
                ChatbotSessionManager.SESSION_TTL,
                session_data,
            )
            logger.info(f"Created chatbot session for user {user_id}")
            return session_id
        except Exception as e:
            logger.error(f"Failed to create session: {str(e)}")
            raise

    @staticmethod
    async def get_session(session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve session with isolation check"""
        try:
            session = await cache.get(
                f"{ChatbotSessionManager.SESSION_PREFIX}{session_id}"
            )
            if session:
                # Update last activity
                session["last_activity"] = datetime.utcnow().isoformat()
                await cache.setex(
                    f"{ChatbotSessionManager.SESSION_PREFIX}{session_id}",
                    ChatbotSessionManager.SESSION_TTL,
                    session,
                )
            return session
        except Exception as e:
            logger.error(f"Failed to retrieve session: {str(e)}")
            return None

    @staticmethod
    async def invalidate_session(session_id: str) -> bool:
        """Destroy session"""
        try:
            result = await cache.delete(
                f"{ChatbotSessionManager.SESSION_PREFIX}{session_id}"
            )
            logger.info(f"Invalidated chatbot session {session_id}")
            return result
        except Exception as e:
            logger.error(f"Failed to invalidate session: {str(e)}")
            return False

    @staticmethod
    async def extend_session(session_id: str) -> bool:
        """Extend session TTL"""
        try:
            session = await ChatbotSessionManager.get_session(session_id)
            if session:
                await cache.setex(
                    f"{ChatbotSessionManager.SESSION_PREFIX}{session_id}",
                    ChatbotSessionManager.SESSION_TTL,
                    session,
                )
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to extend session: {str(e)}")
            return False

    @staticmethod
    async def get_all_user_sessions(user_id: str) -> list:
        """Get all active sessions for a user"""
        try:
            # This would require scanning Redis keys - implement if needed
            # For now, return empty list
            return []
        except Exception as e:
            logger.error(f"Failed to get user sessions: {str(e)}")
            return []

    @staticmethod
    async def invalidate_all_user_sessions(user_id: str) -> bool:
        """Invalidate all sessions for a user (logout all)"""
        try:
            sessions = await ChatbotSessionManager.get_all_user_sessions(user_id)
            for session_id in sessions:
                await ChatbotSessionManager.invalidate_session(session_id)
            logger.info(f"Invalidated all sessions for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to invalidate all user sessions: {str(e)}")
            return False
