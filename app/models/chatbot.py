"""Chatbot Models - Database models for conversations, messages, and tickets"""

from sqlalchemy import Column, String, DateTime, Text, Integer, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.core.database import Base


class ChatbotConversation(Base):
    """Stores chatbot conversations per user"""

    __tablename__ = "chatbot_conversations"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    session_id = Column(String(64), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    messages = relationship("ChatbotMessage", back_populates="conversation", cascade="all, delete-orphan")
    user = relationship("User", back_populates="chatbot_conversations")

    def __repr__(self):
        return f"<ChatbotConversation {self.id}>"


class ChatbotMessage(Base):
    """Stores individual messages in conversations"""

    __tablename__ = "chatbot_messages"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(
        String(36), ForeignKey("chatbot_conversations.id"), nullable=False, index=True
    )
    sender = Column(String(10), nullable=False)  # "user" or "bot"
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    conversation = relationship("ChatbotConversation", back_populates="messages")

    def __repr__(self):
        return f"<ChatbotMessage {self.id}>"


class SupportTicket(Base):
    """Stores support tickets created via chatbot"""

    __tablename__ = "support_tickets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    subject = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(String(20), default="normal")  # low, normal, high, urgent
    status = Column(String(20), default="open")  # open, in_progress, resolved, closed
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="support_tickets")

    def __repr__(self):
        return f"<SupportTicket {self.id}>"


class ChatbotFeedback(Base):
    """Stores user feedback on chatbot responses"""

    __tablename__ = "chatbot_feedback"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    message_id = Column(String(36), ForeignKey("chatbot_messages.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    rating = Column(Integer, nullable=False)  # 1-5 stars
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<ChatbotFeedback {self.id}>"
