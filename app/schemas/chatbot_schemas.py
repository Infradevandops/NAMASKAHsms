"""Chatbot Schemas - Input validation with XSS prevention"""

from pydantic import BaseModel, EmailStr, validator, Field
from typing import Optional
from datetime import datetime


class ChatbotMessageRequest(BaseModel):
    """Validate chatbot message input"""

    session_id: str = Field(..., min_length=32, max_length=64)
    message: str = Field(..., min_length=1, max_length=1000)

    @validator("message")
    def validate_message(cls, v):
        """Remove XSS attempts"""
        dangerous_patterns = [
            "<script",
            "</script>",
            "javascript:",
            "onerror=",
            "onclick=",
            "onload=",
            "<iframe",
            "<img",
            "eval(",
            "expression(",
        ]
        v_lower = v.lower()
        for pattern in dangerous_patterns:
            if pattern in v_lower:
                raise ValueError("Invalid characters in message")
        return v.strip()

    class Config:
        schema_extra = {
            "example": {
                "session_id": "a" * 32,
                "message": "What is my current balance?",
            }
        }


class SupportTicketRequest(BaseModel):
    """Validate support ticket creation"""

    session_id: str = Field(..., min_length=32, max_length=64)
    subject: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=5000)
    priority: str = Field(default="normal")

    @validator("subject", "description")
    def sanitize_text(cls, v):
        """Remove XSS attempts"""
        dangerous_patterns = [
            "<script",
            "</script>",
            "javascript:",
            "onerror=",
            "onclick=",
            "onload=",
            "<iframe",
            "<img",
            "eval(",
            "expression(",
        ]
        v_lower = v.lower()
        for pattern in dangerous_patterns:
            if pattern in v_lower:
                raise ValueError("Invalid characters in text")
        return v.strip()

    @validator("priority")
    def validate_priority(cls, v):
        """Validate priority level"""
        valid_priorities = ["low", "normal", "high", "urgent"]
        if v.lower() not in valid_priorities:
            raise ValueError(f"Priority must be one of {valid_priorities}")
        return v.lower()

    class Config:
        schema_extra = {
            "example": {
                "session_id": "a" * 32,
                "subject": "Cannot verify phone number",
                "description": "I'm getting an error when trying to verify my phone number",
                "priority": "high",
            }
        }


class ChatbotMessageResponse(BaseModel):
    """Chatbot message response"""

    message: str
    conversation_id: str
    timestamp: datetime
    session_id: str

    class Config:
        schema_extra = {
            "example": {
                "message": "Your current balance is $10.50",
                "conversation_id": "conv_123",
                "timestamp": "2026-12-02T10:30:00",
                "session_id": "a" * 32,
            }
        }


class SupportTicketResponse(BaseModel):
    """Support ticket response"""

    ticket_id: str
    status: str
    priority: str
    created_at: datetime
    subject: str

    class Config:
        schema_extra = {
            "example": {
                "ticket_id": "ticket_123",
                "status": "open",
                "priority": "high",
                "created_at": "2026-12-02T10:30:00",
                "subject": "Cannot verify phone number",
            }
        }


class ChatbotAuthRequest(BaseModel):
    """Chatbot authentication request"""

    email: EmailStr

    class Config:
        schema_extra = {"example": {"email": "user@example.com"}}


class ChatbotAuthResponse(BaseModel):
    """Chatbot authentication response"""

    session_id: str
    user_id: str
    email: str
    created_at: datetime

    class Config:
        schema_extra = {
            "example": {
                "session_id": "a" * 32,
                "user_id": "user_123",
                "email": "user@example.com",
                "created_at": "2026-12-02T10:30:00",
            }
        }


class ConversationHistoryResponse(BaseModel):
    """Conversation history response"""

    conversation_id: str
    messages: list
    created_at: datetime
    updated_at: datetime

    class Config:
        schema_extra = {
            "example": {
                "conversation_id": "conv_123",
                "messages": [
                    {"sender": "user", "message": "What is my balance?"},
                    {"sender": "bot", "message": "Your balance is $10.50"},
                ],
                "created_at": "2026-12-02T10:30:00",
                "updated_at": "2026-12-02T10:35:00",
            }
        }
