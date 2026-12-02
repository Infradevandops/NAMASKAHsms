# CHATBOT CRITICAL FIXES - QUICK REFERENCE

## 🔴 ISSUE #1: Session-Based Authentication

### Current (Broken)
```python
# Global singleton - shared across ALL users
chatbot_service = ChatbotService()

@router.post("/authenticate")
async def authenticate_user(auth: UserAuth, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == auth.email).first()
    chatbot_service.authenticate_user(auth.email, user_data)  # ← Shared state!
```

### Fixed
```python
import uuid
import json
from app.core.cache import redis_client

@router.post("/authenticate")
async def authenticate_user(auth: UserAuth, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == auth.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Create unique session
    session_id = str(uuid.uuid4())
    session_data = {
        "user_id": str(user.id),
        "email": user.email,
        "name": user.name,
        "tier": user.subscription_tier,
    }

    # Store in Redis (30-min TTL)
    redis_client.setex(
        f"chatbot_session:{session_id}",
        1800,
        json.dumps(session_data)
    )

    return {
        "status": "authenticated",
        "session_id": session_id,
        "user": session_data
    }

# Helper to get session
def get_chatbot_session(session_id: str = Header(...)) -> dict:
    session_data = redis_client.get(f"chatbot_session:{session_id}")
    if not session_data:
        raise HTTPException(status_code=401, detail="Invalid session")
    return json.loads(session_data)

# Use in endpoints
@router.post("/message")
async def send_message(
    message: ChatMessage,
    session: dict = Depends(get_chatbot_session),
    db: Session = Depends(get_db)
):
    # Now session is isolated per user
    user_id = session["user_id"]
    # ... rest of logic
```

---

## 🔴 ISSUE #2: Replace Mock Data with Real Database

### Current (Broken)
```python
def get_user_balance(self) -> Optional[Decimal]:
    if not self.authenticated_user:
        return None
    return Decimal("10.50")  # ← HARDCODED!

def get_verification_history(self, limit: int = 10) -> List[Dict[str, Any]]:
    if not self.authenticated_user:
        return []
    return [{"id": "verif_001", "service": "WhatsApp", ...}]  # ← HARDCODED!
```

### Fixed
```python
from app.models.user import User
from app.models.wallet import Wallet
from app.models.verification import Verification

class ChatbotService:
    def get_user_balance(self, user_id: str, db: Session) -> Optional[Decimal]:
        """Get real user balance from database."""
        wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
        return wallet.balance if wallet else Decimal("0.00")

    def get_verification_history(
        self,
        user_id: str,
        db: Session,
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get real verification history from database."""
        verifications = db.query(Verification)\
            .filter(Verification.user_id == user_id)\
            .order_by(Verification.created_at.desc())\
            .limit(limit)\
            .offset(offset)\
            .all()

        return [
            {
                "id": str(v.id),
                "service": v.service_name,
                "status": v.status,
                "phone_number": v.phone_number,
                "created_at": v.created_at.isoformat(),
                "completed_at": v.completed_at.isoformat() if v.completed_at else None,
            }
            for v in verifications
        ]

    def get_user_plan(self, user_id: str, db: Session) -> Optional[str]:
        """Get real user plan from database."""
        user = db.query(User).filter(User.id == user_id).first()
        return user.subscription_tier if user else None

# Usage in API
@router.get("/balance")
async def get_balance(
    session: dict = Depends(get_chatbot_session),
    db: Session = Depends(get_db)
):
    chatbot = ChatbotService()
    balance = chatbot.get_user_balance(session["user_id"], db)
    return {"balance": float(balance) if balance else 0}
```

---

## 🔴 ISSUE #3: Input Validation & Sanitization

### Current (Broken)
```python
class ChatMessage(BaseModel):
    content: str  # ← No validation!
    role: str = "user"

@router.post("/message")
async def send_message(message: ChatMessage):
    # Vulnerable to XSS, injection, etc.
    response = f"I received: {message.content}"
```

### Fixed
```python
from pydantic import BaseModel, Field, validator
import html
import re

class ChatMessage(BaseModel):
    content: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Chat message content"
    )
    role: str = "user"

    @validator('content')
    def sanitize_content(cls, v):
        """Remove HTML, limit special chars, trim whitespace."""
        # Remove HTML tags
        v = html.escape(v.strip())

        # Remove excessive whitespace
        v = re.sub(r'\s+', ' ', v)

        # Reject if too many special chars
        special_count = sum(1 for c in v if not c.isalnum() and c != ' ')
        if special_count > len(v) * 0.3:
            raise ValueError("Too many special characters")

        return v

class SupportTicket(BaseModel):
    subject: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=5000)
    category: str = Field(..., regex="^(Bug|Feature|Billing|Other)$")
    priority: str = Field(..., regex="^(Low|Medium|High)$")

    @validator('subject', 'description')
    def sanitize_text(cls, v):
        return html.escape(v.strip())

@router.post("/message")
async def send_message(
    message: ChatMessage,
    session: dict = Depends(get_chatbot_session),
    db: Session = Depends(get_db)
):
    # message.content is now validated & sanitized
    # Safe to use in responses
    pass
```

---

## 🔴 ISSUE #4: Rate Limiting

### Current (Broken)
```python
@router.post("/message")
async def send_message(message: ChatMessage):
    # No rate limiting - can be spammed
    pass
```

### Fixed
```python
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)

# In main.py
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)

# In chatbot.py
@router.post("/message")
@limiter.limit("10/minute")
async def send_message(
    message: ChatMessage,
    request: Request,
    session: dict = Depends(get_chatbot_session),
    db: Session = Depends(get_db)
):
    pass

@router.post("/ticket")
@limiter.limit("3/hour")
async def create_ticket(
    ticket: SupportTicket,
    request: Request,
    session: dict = Depends(get_chatbot_session),
    db: Session = Depends(get_db)
):
    pass

@router.post("/authenticate")
@limiter.limit("5/minute")
async def authenticate_user(
    auth: UserAuth,
    request: Request,
    db: Session = Depends(get_db)
):
    pass
```

---

## 🟡 ISSUE #5: String Concatenation Performance

### Current (Inefficient)
```python
def _format_help(self) -> str:
    help_text = "📚 Available Commands:\n\n"
    for cmd, desc in self.COMMANDS.items():
        help_text += f"{cmd} - {desc}\n"  # ← O(n²) complexity
    return help_text

def _format_services(self) -> str:
    services_text = "🌐 Supported Services:\n\n"
    for category, services in self.SERVICES.items():
        services_text += f"<b>{category.title()}</b>: {', '.join(services)}\n"
    return services_text
```

### Fixed
```python
def _format_help(self) -> str:
    """Format help message efficiently."""
    lines = ["📚 Available Commands:\n"]
    lines.extend(f"{cmd} - {desc}" for cmd, desc in self.COMMANDS.items())
    return "\n".join(lines)

def _format_services(self) -> str:
    """Format services list efficiently."""
    lines = ["🌐 Supported Services:\n"]
    for category, services in self.SERVICES.items():
        line = f"<b>{category.title()}</b>: {', '.join(services)}"
        lines.append(line)
    return "\n".join(lines)

def _format_pricing(self) -> str:
    """Format pricing information efficiently."""
    lines = [
        "💳 Pricing:\n",
        "<b>Freemium</b>: $0/mo - $2.63/SMS",
        "<b>Pro</b>: $25/mo - $1.80/SMS",
        "<b>Custom</b>: $35/mo - $1.50/SMS",
        "\nUse /upgrade to upgrade your plan.",
    ]
    return "\n".join(lines)
```

---

## 🟡 ISSUE #6: Timezone-Aware Datetimes

### Current (Broken)
```python
from datetime import datetime

"created_at": datetime.utcnow(),  # ← Naive datetime!
"timestamp": datetime.utcnow(),   # ← Naive datetime!
```

### Fixed
```python
from datetime import datetime, timezone

# Option 1: UTC timezone
"created_at": datetime.now(timezone.utc),

# Option 2: Using pytz (if needed for specific timezones)
import pytz
"created_at": datetime.now(pytz.UTC),

# In service methods
def add_message_to_history(self, role: str, content: str) -> None:
    """Add message to conversation history."""
    self.conversation_history.append({
        "role": role,
        "content": content,
        "timestamp": datetime.now(timezone.utc),  # ← Timezone-aware
    })

def create_support_ticket(
    self,
    user_id: str,
    subject: str,
    description: str,
    category: str = "Other",
    priority: str = "Medium",
    db: Session = None
) -> Dict[str, Any]:
    """Create support ticket."""
    ticket = SupportTicket(
        id=str(uuid.uuid4()),
        user_id=user_id,
        subject=subject,
        description=description,
        category=category,
        priority=priority,
        status="open",
        created_at=datetime.now(timezone.utc),  # ← Timezone-aware
        updated_at=datetime.now(timezone.utc),
    )

    if db:
        db.add(ticket)
        db.commit()

    return ticket.dict()
```

---

## 🟡 ISSUE #7: Caching Strategy

### Current (No Caching)
```python
def get_service_info(self, service_name: str) -> Optional[Dict[str, Any]]:
    # Queries database every time (1,800+ services)
    service_info = {
        "name": service_name,
        "category": "social",
        "price": Decimal("0.90"),
        ...
    }
    return service_info
```

### Fixed
```python
from functools import lru_cache
from app.core.cache import redis_client
import json

class ChatbotService:
    # In-memory cache for frequently accessed data
    @lru_cache(maxsize=2000)
    def get_service_info(self, service_name: str) -> Optional[Dict[str, Any]]:
        """Get service info with caching."""
        # Check Redis first
        cache_key = f"service_info:{service_name}"
        cached = redis_client.get(cache_key)

        if cached:
            return json.loads(cached)

        # Query database
        service = db.query(Service).filter(
            Service.name == service_name
        ).first()

        if not service:
            return None

        service_info = {
            "name": service.name,
            "category": service.category,
            "price": float(service.price),
            "availability": service.is_available,
            "description": service.description,
        }

        # Cache for 1 hour
        redis_client.setex(cache_key, 3600, json.dumps(service_info))

        return service_info
```

---

## IMPLEMENTATION CHECKLIST

- [ ] **Phase 1: Security (2-3 hours)**
  - [ ] Implement session-based auth with Redis
  - [ ] Add input validation & sanitization
  - [ ] Add rate limiting
  - [ ] Add error handling

- [ ] **Phase 2: Data Integration (3-4 hours)**
  - [ ] Replace mock data with real queries
  - [ ] Integrate User/Wallet models
  - [ ] Persist support tickets
  - [ ] Store conversation history

- [ ] **Phase 3: Testing (2-3 hours)**
  - [ ] Add integration tests
  - [ ] Add API endpoint tests
  - [ ] Add error handling tests
  - [ ] Add Sentry integration

- [ ] **Phase 4: Optimization (1-2 hours)**
  - [ ] Fix string concatenation
  - [ ] Add timezone-aware datetimes
  - [ ] Implement caching
  - [ ] Add pagination

---

**Total Implementation Time**: ~10 hours
**Estimated Completion**: December 3, 2026
