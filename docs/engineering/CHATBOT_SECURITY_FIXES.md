# Chatbot Security Fixes - Implementation Guide

**Status**: Ready for Implementation
**Priority**: P0 - Critical
**Estimated Time**: 10-12 hours
**Target Completion**: December 3, 2026

---

## Phase 1: Session-Based Authentication (2-3 hours)

### 1.1 Implement Session Manager
```python
# app/services/chatbot_session_manager.py
from datetime import datetime, timedelta
from typing import Optional, Dict
import secrets
from app.core.cache import cache
from app.models.user import User

class ChatbotSessionManager:
    SESSION_TTL = 3600  # 1 hour
    SESSION_PREFIX = "chatbot_session:"
    
    @staticmethod
    async def create_session(user_id: str, email: str) -> str:
        """Create isolated session for user"""
        session_id = secrets.token_urlsafe(32)
        session_data = {
            "user_id": user_id,
            "email": email,
            "created_at": datetime.utcnow().isoformat(),
            "last_activity": datetime.utcnow().isoformat(),
            "conversation_history": []
        }
        await cache.setex(
            f"{SESSION_PREFIX}{session_id}",
            ChatbotSessionManager.SESSION_TTL,
            session_data
        )
        return session_id
    
    @staticmethod
    async def get_session(session_id: str) -> Optional[Dict]:
        """Retrieve session with isolation check"""
        session = await cache.get(f"{SESSION_PREFIX}{session_id}")
        if session:
            # Update last activity
            session["last_activity"] = datetime.utcnow().isoformat()
            await cache.setex(
                f"{SESSION_PREFIX}{session_id}",
                ChatbotSessionManager.SESSION_TTL,
                session
            )
        return session
    
    @staticmethod
    async def invalidate_session(session_id: str) -> bool:
        """Destroy session"""
        return await cache.delete(f"{SESSION_PREFIX}{session_id}")
```

### 1.2 Update Chatbot Service with Session Isolation
```python
# app/services/chatbot_service.py
from app.services.chatbot_session_manager import ChatbotSessionManager

class ChatbotService:
    def __init__(self, db_session):
        self.db = db_session
        self.session_manager = ChatbotSessionManager()
    
    async def get_user_balance(self, session_id: str) -> Decimal:
        """Get balance with session isolation"""
        session = await self.session_manager.get_session(session_id)
        if not session:
            raise ValueError("Invalid or expired session")
        
        user_id = session["user_id"]
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        return user.wallet_balance
    
    async def get_verification_history(self, session_id: str, limit: int = 10):
        """Get history with session isolation"""
        session = await self.session_manager.get_session(session_id)
        if not session:
            raise ValueError("Invalid or expired session")
        
        user_id = session["user_id"]
        verifications = self.db.query(Verification)\
            .filter(Verification.user_id == user_id)\
            .order_by(Verification.created_at.desc())\
            .limit(limit)\
            .all()
        
        return verifications
```

---

## Phase 2: Input Validation & Rate Limiting (2-3 hours)

### 2.1 Add Pydantic Validators
```python
# app/schemas/chatbot_schemas.py
from pydantic import BaseModel, EmailStr, validator, Field
from typing import Optional

class ChatbotMessageRequest(BaseModel):
    session_id: str = Field(..., min_length=32, max_length=64)
    message: str = Field(..., min_length=1, max_length=1000)
    
    @validator('message')
    def validate_message(cls, v):
        # Remove XSS attempts
        dangerous_chars = ['<', '>', 'javascript:', 'onerror=', 'onclick=']
        for char in dangerous_chars:
            if char.lower() in v.lower():
                raise ValueError('Invalid characters in message')
        return v.strip()

class SupportTicketRequest(BaseModel):
    session_id: str = Field(..., min_length=32, max_length=64)
    subject: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=5000)
    priority: str = Field(default="normal", regex="^(low|normal|high|urgent)$")
    
    @validator('subject', 'description')
    def sanitize_text(cls, v):
        # Remove XSS attempts
        dangerous_chars = ['<', '>', 'javascript:', 'onerror=', 'onclick=']
        for char in dangerous_chars:
            if char.lower() in v.lower():
                raise ValueError('Invalid characters')
        return v.strip()
```

### 2.2 Add Rate Limiting
```python
# app/api/core/chatbot.py
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@router.post("/api/chatbot/message")
@limiter.limit("30/minute")  # 30 messages per minute
async def send_message(
    request: ChatbotMessageRequest,
    db: Session = Depends(get_db)
):
    """Send message with rate limiting"""
    # Validate input
    try:
        validated = ChatbotMessageRequest(**request.dict())
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Process message
    service = ChatbotService(db)
    response = await service.process_message(
        validated.session_id,
        validated.message
    )
    return response

@router.post("/api/chatbot/tickets")
@limiter.limit("5/hour")  # 5 tickets per hour
async def create_ticket(
    request: SupportTicketRequest,
    db: Session = Depends(get_db)
):
    """Create support ticket with rate limiting"""
    # Validate input
    try:
        validated = SupportTicketRequest(**request.dict())
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Create ticket
    service = ChatbotService(db)
    ticket = await service.create_support_ticket(
        validated.session_id,
        validated.subject,
        validated.description,
        validated.priority
    )
    return ticket
```

---

## Phase 3: Database Integration (3-4 hours)

### 3.1 Create Chatbot Models
```python
# app/models/chatbot.py
from sqlalchemy import Column, String, DateTime, Text, Integer, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base

class ChatbotConversation(Base):
    __tablename__ = "chatbot_conversations"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    session_id = Column(String(64), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    messages = relationship("ChatbotMessage", back_populates="conversation")
    user = relationship("User", back_populates="chatbot_conversations")

class ChatbotMessage(Base):
    __tablename__ = "chatbot_messages"
    
    id = Column(String(36), primary_key=True)
    conversation_id = Column(String(36), ForeignKey("chatbot_conversations.id"), nullable=False)
    sender = Column(String(10), nullable=False)  # "user" or "bot"
    message = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    conversation = relationship("ChatbotConversation", back_populates="messages")

class SupportTicket(Base):
    __tablename__ = "support_tickets"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    subject = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    priority = Column(String(20), default="normal")
    status = Column(String(20), default="open")  # open, in_progress, resolved, closed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="support_tickets")
```

### 3.2 Update Chatbot Service with Real Data
```python
# app/services/chatbot_service.py (updated)
from app.models.chatbot import ChatbotConversation, ChatbotMessage, SupportTicket
from sqlalchemy.orm import Session
import uuid

class ChatbotService:
    def __init__(self, db: Session):
        self.db = db
    
    async def process_message(self, session_id: str, message: str) -> Dict:
        """Process message and store in database"""
        session = await self.session_manager.get_session(session_id)
        if not session:
            raise ValueError("Invalid session")
        
        user_id = session["user_id"]
        
        # Get or create conversation
        conversation = self.db.query(ChatbotConversation)\
            .filter(ChatbotConversation.session_id == session_id)\
            .first()
        
        if not conversation:
            conversation = ChatbotConversation(
                id=str(uuid.uuid4()),
                user_id=user_id,
                session_id=session_id
            )
            self.db.add(conversation)
            self.db.commit()
        
        # Store user message
        user_msg = ChatbotMessage(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            sender="user",
            message=message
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
            message=bot_response
        )
        self.db.add(bot_msg)
        self.db.commit()
        
        return {
            "message": bot_response,
            "conversation_id": conversation.id,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def create_support_ticket(
        self,
        session_id: str,
        subject: str,
        description: str,
        priority: str
    ) -> Dict:
        """Create support ticket and persist to database"""
        session = await self.session_manager.get_session(session_id)
        if not session:
            raise ValueError("Invalid session")
        
        user_id = session["user_id"]
        
        ticket = SupportTicket(
            id=str(uuid.uuid4()),
            user_id=user_id,
            subject=subject,
            description=description,
            priority=priority
        )
        self.db.add(ticket)
        self.db.commit()
        
        return {
            "ticket_id": ticket.id,
            "status": "open",
            "created_at": ticket.created_at.isoformat()
        }
```

---

## Phase 4: Error Handling & Monitoring (2-3 hours)

### 4.1 Add Comprehensive Error Handling
```python
# app/services/chatbot_service.py (error handling)
from app.core.monitoring import logger
import traceback

class ChatbotService:
    async def process_message(self, session_id: str, message: str) -> Dict:
        """Process message with error handling"""
        try:
            session = await self.session_manager.get_session(session_id)
            if not session:
                logger.warning(f"Invalid session: {session_id}")
                raise ValueError("Invalid or expired session")
            
            # Process message...
            
        except ValueError as e:
            logger.error(f"Validation error: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}\n{traceback.format_exc()}")
            raise HTTPException(status_code=500, detail="Internal server error")
```

### 4.2 Add Monitoring & Alerts
```python
# app/core/monitoring.py (add chatbot metrics)
from prometheus_client import Counter, Histogram

chatbot_messages = Counter(
    'chatbot_messages_total',
    'Total chatbot messages',
    ['user_id', 'message_type']
)

chatbot_tickets = Counter(
    'chatbot_tickets_total',
    'Total support tickets created',
    ['priority', 'status']
)

chatbot_response_time = Histogram(
    'chatbot_response_time_seconds',
    'Chatbot response time'
)

chatbot_errors = Counter(
    'chatbot_errors_total',
    'Total chatbot errors',
    ['error_type']
)
```

---

## Phase 5: Testing & Validation (2-3 hours)

### 5.1 Add Integration Tests
```python
# tests/integration/test_chatbot_security.py
import pytest
from app.services.chatbot_session_manager import ChatbotSessionManager
from app.services.chatbot_service import ChatbotService

@pytest.mark.asyncio
async def test_session_isolation():
    """Test that sessions are properly isolated"""
    manager = ChatbotSessionManager()
    
    # Create two sessions
    session1 = await manager.create_session("user1", "user1@example.com")
    session2 = await manager.create_session("user2", "user2@example.com")
    
    # Verify isolation
    data1 = await manager.get_session(session1)
    data2 = await manager.get_session(session2)
    
    assert data1["user_id"] == "user1"
    assert data2["user_id"] == "user2"
    assert data1["user_id"] != data2["user_id"]

@pytest.mark.asyncio
async def test_input_validation():
    """Test XSS prevention"""
    from app.schemas.chatbot_schemas import ChatbotMessageRequest
    from pydantic import ValidationError
    
    # Should reject XSS attempts
    with pytest.raises(ValidationError):
        ChatbotMessageRequest(
            session_id="a" * 32,
            message="<script>alert('xss')</script>"
        )

@pytest.mark.asyncio
async def test_rate_limiting():
    """Test rate limiting"""
    # Send 31 messages in 1 minute
    # Should fail on 31st
    pass

@pytest.mark.asyncio
async def test_ticket_persistence():
    """Test tickets are persisted to database"""
    service = ChatbotService(db)
    
    ticket = await service.create_support_ticket(
        session_id="valid_session",
        subject="Test ticket",
        description="Test description",
        priority="normal"
    )
    
    # Verify ticket exists in database
    db_ticket = db.query(SupportTicket).filter(
        SupportTicket.id == ticket["ticket_id"]
    ).first()
    
    assert db_ticket is not None
    assert db_ticket.subject == "Test ticket"
```

---

## Implementation Checklist

- [ ] Phase 1: Session-based authentication (2-3h)
  - [ ] Create ChatbotSessionManager
  - [ ] Update ChatbotService with session isolation
  - [ ] Test session creation/retrieval/invalidation

- [ ] Phase 2: Input validation & rate limiting (2-3h)
  - [ ] Add Pydantic validators
  - [ ] Implement rate limiting decorators
  - [ ] Test XSS prevention

- [ ] Phase 3: Database integration (3-4h)
  - [ ] Create ChatbotConversation model
  - [ ] Create ChatbotMessage model
  - [ ] Create SupportTicket model
  - [ ] Update service to use real database

- [ ] Phase 4: Error handling & monitoring (2-3h)
  - [ ] Add try/catch blocks
  - [ ] Add Prometheus metrics
  - [ ] Add Sentry integration

- [ ] Phase 5: Testing & validation (2-3h)
  - [ ] Write integration tests
  - [ ] Achieve 80%+ coverage
  - [ ] Run full test suite

---

## Deployment Checklist

- [ ] All tests passing (80%+ coverage)
- [ ] Security audit complete
- [ ] Performance benchmarks met
- [ ] Database migrations applied
- [ ] Monitoring alerts configured
- [ ] Rollback plan documented
- [ ] Production deployment approved

---

**Total Estimated Time**: 10-12 hours
**Target Completion**: December 3, 2026
**Status**: Ready for Implementation
