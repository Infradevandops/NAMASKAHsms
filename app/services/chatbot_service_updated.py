"""Chatbot Service - Updated with session isolation and real data integration"""

import uuid
from datetime import datetime
from typing import Dict, Optional, List
from decimal import Decimal
from sqlalchemy.orm import Session
from app.services.chatbot_session_manager import ChatbotSessionManager
from app.models.chatbot import (
    ChatbotConversation,
    ChatbotMessage,
    SupportTicket,
)
from app.models.user import User
from app.models.verification import Verification
from app.core.logging import get_logger
from app.core.cache import get_cache_manager

logger = get_logger(__name__)


class ChatbotService:
    """Chatbot service with session isolation and real data"""

    def __init__(self, db: Session):
        self.db = db
        self.session_manager = ChatbotSessionManager()

    async def authenticate_user(self, email: str) -> Dict:
        """Authenticate user by email and create session"""
        try:
            user = self.db.query(User).filter(User.email == email).first()
            if not user:
                logger.warning(f"User not found: {email}")
                raise ValueError("User not found")

            session_id = await self.session_manager.create_session(user.id, email)
            logger.info(f"User authenticated: {email}")

            return {
                "session_id": session_id,
                "user_id": user.id,
                "email": email,
                "created_at": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Authentication failed: {str(e)}")
            raise

    async def get_user_balance(self, session_id: str) -> Decimal:
        """Get user balance with session isolation"""
        try:
            session = await self.session_manager.get_session(session_id)
            if not session:
                raise ValueError("Invalid or expired session")

            user_id = session["user_id"]
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")

            return user.wallet_balance
        except Exception as e:
            logger.error(f"Failed to get balance: {str(e)}")
            raise

    async def get_verification_history(
        self, session_id: str, limit: int = 10, offset: int = 0
    ) -> List[Dict]:
        """Get verification history with session isolation and pagination"""
        try:
            session = await self.session_manager.get_session(session_id)
            if not session:
                raise ValueError("Invalid or expired session")

            user_id = session["user_id"]
            verifications = (
                self.db.query(Verification)
                .filter(Verification.user_id == user_id)
                .order_by(Verification.created_at.desc())
                .limit(limit)
                .offset(offset)
                .all()
            )

            return [
                {
                    "id": v.id,
                    "service": v.service_name,
                    "status": v.status,
                    "created_at": v.created_at.isoformat(),
                    "cost": float(v.cost),
                }
                for v in verifications
            ]
        except Exception as e:
            logger.error(f"Failed to get history: {str(e)}")
            raise

    async def process_message(self, session_id: str, message: str) -> Dict:
        """Process message and store in database"""
        try:
            session = await self.session_manager.get_session(session_id)
            if not session:
                raise ValueError("Invalid session")

            user_id = session["user_id"]

            # Get or create conversation
            conversation = (
                self.db.query(ChatbotConversation)
                .filter(ChatbotConversation.session_id == session_id)
                .first()
            )

            if not conversation:
                conversation = ChatbotConversation(
                    id=str(uuid.uuid4()), user_id=user_id, session_id=session_id
                )
                self.db.add(conversation)
                self.db.commit()

            # Store user message
            user_msg = ChatbotMessage(
                id=str(uuid.uuid4()),
                conversation_id=conversation.id,
                sender="user",
                message=message,
            )
            self.db.add(user_msg)
            self.db.commit()

            # Generate bot response
            bot_response = await self._generate_response(message, user_id)

            # Store bot message
            bot_msg = ChatbotMessage(
                id=str(uuid.uuid4()),
                conversation_id=conversation.id,
                sender="bot",
                message=bot_response,
            )
            self.db.add(bot_msg)
            self.db.commit()

            logger.info(f"Message processed for user {user_id}")

            return {
                "message": bot_response,
                "conversation_id": conversation.id,
                "timestamp": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Failed to process message: {str(e)}")
            raise

    async def create_support_ticket(
        self, session_id: str, subject: str, description: str, priority: str
    ) -> Dict:
        """Create support ticket and persist to database"""
        try:
            session = await self.session_manager.get_session(session_id)
            if not session:
                raise ValueError("Invalid session")

            user_id = session["user_id"]

            ticket = SupportTicket(
                id=str(uuid.uuid4()),
                user_id=user_id,
                subject=subject,
                description=description,
                priority=priority,
            )
            self.db.add(ticket)
            self.db.commit()

            logger.info(f"Support ticket created: {ticket.id}")

            return {
                "ticket_id": ticket.id,
                "status": "open",
                "priority": priority,
                "created_at": ticket.created_at.isoformat(),
            }
        except Exception as e:
            logger.error(f"Failed to create ticket: {str(e)}")
            raise

    async def get_conversation_history(
        self, session_id: str, limit: int = 50
    ) -> Dict:
        """Get full conversation history"""
        try:
            session = await self.session_manager.get_session(session_id)
            if not session:
                raise ValueError("Invalid session")

            conversation = (
                self.db.query(ChatbotConversation)
                .filter(ChatbotConversation.session_id == session_id)
                .first()
            )

            if not conversation:
                return {
                    "conversation_id": None,
                    "messages": [],
                    "created_at": None,
                }

            messages = (
                self.db.query(ChatbotMessage)
                .filter(ChatbotMessage.conversation_id == conversation.id)
                .order_by(ChatbotMessage.created_at.asc())
                .limit(limit)
                .all()
            )

            return {
                "conversation_id": conversation.id,
                "messages": [
                    {
                        "sender": m.sender,
                        "message": m.message,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in messages
                ],
                "created_at": conversation.created_at.isoformat(),
                "updated_at": conversation.updated_at.isoformat(),
            }
        except Exception as e:
            logger.error(f"Failed to get conversation history: {str(e)}")
            raise

    async def _generate_response(self, message: str, user_id: str) -> str:
        """Generate bot response based on message"""
        message_lower = message.lower()

        # Balance query
        if "balance" in message_lower or "credit" in message_lower:
            user = self.db.query(User).filter(User.id == user_id).first()
            if user:
                return f"Your current balance is ${user.wallet_balance:.2f}"
            return "Unable to retrieve balance"

        # History query
        if "history" in message_lower or "verification" in message_lower:
            verifications = (
                self.db.query(Verification)
                .filter(Verification.user_id == user_id)
                .order_by(Verification.created_at.desc())
                .limit(5)
                .all()
            )
            if verifications:
                history = "\n".join(
                    [
                        f"- {v.service_name}: {v.status} (${v.cost})"
                        for v in verifications
                    ]
                )
                return f"Your recent verifications:\n{history}"
            return "No verification history found"

        # Help query
        if "help" in message_lower or "support" in message_lower:
            return (
                "I can help you with:\n"
                "- Check your balance\n"
                "- View verification history\n"
                "- Create a support ticket\n"
                "- Answer questions about services\n"
                "Type 'ticket' to create a support ticket"
            )

        # Default response
        return (
            "I'm here to help! You can ask me about your balance, "
            "verification history, or create a support ticket. "
            "Type 'help' for more options."
        )

    async def logout(self, session_id: str) -> bool:
        """Logout user and invalidate session"""
        try:
            result = await self.session_manager.invalidate_session(session_id)
            logger.info(f"User logged out: {session_id}")
            return result
        except Exception as e:
            logger.error(f"Logout failed: {str(e)}")
            return False
