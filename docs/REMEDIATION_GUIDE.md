# VRENUM CHATBOT - COMPREHENSIVE REMEDIATION GUIDE
**Date**: December 2, 2026
**Status**: Ready for execution
**Estimated Time**: 10-12 hours total

---

## PART 1: EMERGENCY SECURITY REMEDIATION (1-2 hours)

### STEP 1: Rotate All Credentials (30 minutes)

#### 1.1 Generate New Credentials
```bash
# Generate new SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Generate new JWT_SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Generate new ADMIN_PASSWORD
python3 -c "import secrets; print(secrets.token_urlsafe(16))"
```

#### 1.2 Update .env (LOCAL ONLY - DO NOT COMMIT)
```bash
# Edit .env file with new values
SECRET_KEY=<new-secret-key>
JWT_SECRET_KEY=<new-jwt-secret-key>
ADMIN_PASSWORD=<new-admin-password>
```

#### 1.3 Rotate TextVerified Webhook Secret
```bash
# Go to TextVerified dashboard
# Settings → API Webhooks → Regenerate Secret
# Copy new secret
TEXTVERIFIED_WEBHOOK_SECRET=<new-webhook-secret>
```

#### 1.4 Verify Credentials Updated
```bash
# Check .env has new values
grep -E "SECRET_KEY|JWT_SECRET_KEY|ADMIN_PASSWORD|TEXTVERIFIED_WEBHOOK_SECRET" .env
```

---

### STEP 2: Remove .env from Git (30 minutes)

#### 2.1 Remove from Git History
```bash
# Remove .env from git tracking
git rm --cached .env

# Add to .gitignore
echo ".env" >> .gitignore
echo ".env.local" >> .gitignore
echo ".env.*.local" >> .gitignore

# Commit changes
git add .gitignore
git commit -m "Remove .env from version control (security fix)"

# Push to remote
git push origin main
```

#### 2.2 Clean Git History (Optional but Recommended)
```bash
# Install BFG Repo-Cleaner
brew install bfg

# Remove .env from all commits
bfg --delete-files .env

# Clean up
git reflog expire --expire=now --all
git gc --prune=now --aggressive

# Force push (WARNING: This rewrites history)
git push origin --force --all
```

#### 2.3 Verify Removal
```bash
# Check .env is not in git
git ls-files | grep ".env"  # Should return nothing

# Check .gitignore has .env
cat .gitignore | grep ".env"  # Should show .env
```

---

### STEP 3: Invalidate All Sessions (30 minutes)

#### 3.1 Clear Redis Sessions
```bash
# Connect to Redis
redis-cli

# Clear all sessions
FLUSHDB

# Verify
DBSIZE  # Should return 0

# Exit
exit
```

#### 3.2 Clear Database Sessions
```bash
# Connect to database
psql $DATABASE_URL

# Clear sessions table
DELETE FROM sessions;
DELETE FROM jwt_blacklist;

# Verify
SELECT COUNT(*) FROM sessions;  # Should return 0

# Exit
\q
```

#### 3.3 Force Re-authentication
```bash
# Update all users to require password reset
UPDATE users SET password_reset_required = true;

# Verify
SELECT COUNT(*) FROM users WHERE password_reset_required = true;
```

---

### STEP 4: Audit Access Logs (1 hour)

#### 4.1 Check Admin Login History
```bash
# Query database for admin logins
SELECT * FROM audit_logs
WHERE action = 'login'
AND user_id = (SELECT id FROM users WHERE email = 'admin@vrenum.app')
ORDER BY created_at DESC
LIMIT 20;
```

#### 4.2 Check for Unauthorized Access
```bash
# Look for suspicious patterns
SELECT * FROM audit_logs
WHERE action IN ('login', 'create_ticket', 'update_user')
AND created_at > NOW() - INTERVAL '24 hours'
ORDER BY created_at DESC;
```

#### 4.3 Check Webhook Calls
```bash
# Look for webhook signature mismatches
SELECT * FROM webhook_logs
WHERE status = 'invalid_signature'
ORDER BY created_at DESC
LIMIT 20;
```

#### 4.4 Generate Report
```bash
# Export audit logs
SELECT * FROM audit_logs
WHERE created_at > NOW() - INTERVAL '7 days'
INTO OUTFILE '/tmp/audit_logs_7days.csv'
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n';
```

---

## PART 2: CHATBOT SECURITY FIXES (2-3 hours)

### STEP 5: Implement Session-Based Authentication

#### 5.1 Update Dependencies
```bash
pip install redis slowapi
```

#### 5.2 Create Session Manager
**File**: `app/core/chatbot_session.py`
```python
import uuid
import json
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Any
from app.core.cache import redis_client

class ChatbotSessionManager:
    """Manage chatbot sessions with Redis."""

    SESSION_TTL = 1800  # 30 minutes

    @staticmethod
    def create_session(user_id: str, email: str, name: str, tier: str) -> str:
        """Create new session and return session ID."""
        session_id = str(uuid.uuid4())
        session_data = {
            "user_id": user_id,
            "email": email,
            "name": name,
            "tier": tier,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        redis_client.setex(
            f"chatbot_session:{session_id}",
            ChatbotSessionManager.SESSION_TTL,
            json.dumps(session_data)
        )

        return session_id

    @staticmethod
    def get_session(session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data."""
        session_data = redis_client.get(f"chatbot_session:{session_id}")
        if not session_data:
            return None
        return json.loads(session_data)

    @staticmethod
    def delete_session(session_id: str) -> bool:
        """Delete session."""
        return redis_client.delete(f"chatbot_session:{session_id}") > 0

    @staticmethod
    def refresh_session(session_id: str) -> bool:
        """Refresh session TTL."""
        session_data = redis_client.get(f"chatbot_session:{session_id}")
        if not session_data:
            return False

        redis_client.setex(
            f"chatbot_session:{session_id}",
            ChatbotSessionManager.SESSION_TTL,
            session_data
        )
        return True
```

#### 5.3 Update API Router
**File**: `app/api/core/chatbot.py`
```python
from fastapi import APIRouter, Depends, HTTPException, Header, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from app.core.chatbot_session import ChatbotSessionManager

limiter = Limiter(key_func=get_remote_address)
router = APIRouter(prefix="/api/chatbot", tags=["chatbot"])

def get_chatbot_session(session_id: str = Header(...)) -> dict:
    """Get session from header."""
    session = ChatbotSessionManager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid session")
    return session

@router.post("/authenticate")
@limiter.limit("5/minute")
async def authenticate_user(
    auth: UserAuth,
    request: Request,
    db: Session = Depends(get_db)
):
    """Authenticate user and create session."""
    user = db.query(User).filter(User.email == auth.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    session_id = ChatbotSessionManager.create_session(
        user_id=str(user.id),
        email=user.email,
        name=user.name,
        tier=user.subscription_tier
    )

    return {
        "status": "authenticated",
        "session_id": session_id,
        "user": {
            "id": str(user.id),
            "email": user.email,
            "name": user.name,
            "tier": user.subscription_tier,
        }
    }

@router.post("/message")
@limiter.limit("10/minute")
async def send_message(
    message: ChatMessage,
    request: Request,
    session: dict = Depends(get_chatbot_session),
    db: Session = Depends(get_db)
):
    """Send message with rate limiting."""
    # Refresh session TTL
    ChatbotSessionManager.refresh_session(request.headers.get("session_id"))

    # Process message
    response = await process_message(message.content, session["user_id"], db)

    return {"status": "success", "response": response}

@router.post("/logout")
async def logout(
    session_id: str = Header(...),
):
    """Logout and delete session."""
    ChatbotSessionManager.delete_session(session_id)
    return {"status": "logged_out"}
```

---

### STEP 6: Add Input Validation

**File**: `app/api/core/chatbot.py`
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
```

---

### STEP 7: Add Rate Limiting

**File**: `app/api/core/chatbot.py`
```python
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)

# In main.py
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)

# Apply to endpoints
@router.post("/authenticate")
@limiter.limit("5/minute")
async def authenticate_user(...):
    pass

@router.post("/message")
@limiter.limit("10/minute")
async def send_message(...):
    pass

@router.post("/ticket")
@limiter.limit("3/hour")
async def create_ticket(...):
    pass
```

---

## PART 3: DATA INTEGRATION (3-4 hours)

### STEP 8: Replace Mock Data with Real Queries

**File**: `app/services/chatbot_service.py`
```python
from app.models.user import User
from app.models.wallet import Wallet
from app.models.verification import Verification
from sqlalchemy.orm import Session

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

    def create_support_ticket(
        self,
        user_id: str,
        subject: str,
        description: str,
        category: str = "Other",
        priority: str = "Medium",
        db: Session = None
    ) -> Dict[str, Any]:
        """Create support ticket and persist to database."""
        from app.models.support_ticket import SupportTicket

        ticket = SupportTicket(
            id=str(uuid.uuid4()),
            user_id=user_id,
            subject=subject,
            description=description,
            category=category,
            priority=priority,
            status="open",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )

        if db:
            db.add(ticket)
            db.commit()
            db.refresh(ticket)

        return ticket.dict()
```

---

## PART 4: TESTING (2-3 hours)

### STEP 9: Add Comprehensive Tests

**File**: `tests/integration/test_chatbot_api.py`
```python
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

class TestChatbotAPI:
    def test_authenticate_user(self, db):
        """Test user authentication."""
        response = client.post(
            "/api/chatbot/authenticate",
            json={"email": "test@example.com"}
        )
        assert response.status_code == 200
        assert "session_id" in response.json()

    def test_send_message_with_session(self, db):
        """Test sending message with valid session."""
        # Create session
        auth_response = client.post(
            "/api/chatbot/authenticate",
            json={"email": "test@example.com"}
        )
        session_id = auth_response.json()["session_id"]

        # Send message
        response = client.post(
            "/api/chatbot/message",
            json={"content": "Hello", "role": "user"},
            headers={"session_id": session_id}
        )
        assert response.status_code == 200

    def test_rate_limiting(self, db):
        """Test rate limiting."""
        auth_response = client.post(
            "/api/chatbot/authenticate",
            json={"email": "test@example.com"}
        )
        session_id = auth_response.json()["session_id"]

        # Send 11 messages (limit is 10/minute)
        for i in range(11):
            response = client.post(
                "/api/chatbot/message",
                json={"content": f"Message {i}", "role": "user"},
                headers={"session_id": session_id}
            )
            if i < 10:
                assert response.status_code == 200
            else:
                assert response.status_code == 429  # Too Many Requests

    def test_input_validation(self, db):
        """Test input validation."""
        auth_response = client.post(
            "/api/chatbot/authenticate",
            json={"email": "test@example.com"}
        )
        session_id = auth_response.json()["session_id"]

        # Try to send message with HTML
        response = client.post(
            "/api/chatbot/message",
            json={"content": "<script>alert('xss')</script>", "role": "user"},
            headers={"session_id": session_id}
        )
        assert response.status_code == 200
        # Content should be escaped
        assert "<script>" not in response.json()["response"]
```

---

## PART 5: OPTIMIZATION (1-2 hours)

### STEP 10: Fix Performance Issues

#### 10.1 Fix String Concatenation
```python
def _format_help(self) -> str:
    """Format help message efficiently."""
    lines = ["📚 Available Commands:\n"]
    lines.extend(f"{cmd} - {desc}" for cmd, desc in self.COMMANDS.items())
    return "\n".join(lines)
```

#### 10.2 Add Timezone-Aware Datetimes
```python
from datetime import datetime, timezone

"created_at": datetime.now(timezone.utc),  # ← Timezone-aware
```

#### 10.3 Implement Caching
```python
from functools import lru_cache

@lru_cache(maxsize=2000)
def get_service_info(self, service_name: str) -> Optional[Dict]:
    # Cache service lookups
    pass
```

---

## EXECUTION CHECKLIST

### Phase 1: Security (1-2 hours)
- [ ] Generate new credentials
- [ ] Update .env
- [ ] Rotate TextVerified secret
- [ ] Remove .env from git
- [ ] Clear Redis sessions
- [ ] Clear database sessions
- [ ] Force re-authentication
- [ ] Audit access logs

### Phase 2: Chatbot Security (2-3 hours)
- [ ] Create session manager
- [ ] Update API router
- [ ] Add input validation
- [ ] Add rate limiting
- [ ] Test all endpoints

### Phase 3: Data Integration (3-4 hours)
- [ ] Replace mock balance
- [ ] Replace mock history
- [ ] Replace mock plan
- [ ] Persist support tickets
- [ ] Test database queries

### Phase 4: Testing (2-3 hours)
- [ ] Add integration tests
- [ ] Add API endpoint tests
- [ ] Add error handling tests
- [ ] Achieve 80%+ coverage
- [ ] Integrate Sentry

### Phase 5: Optimization (1-2 hours)
- [ ] Fix string concatenation
- [ ] Add timezone-aware datetimes
- [ ] Implement caching
- [ ] Add pagination

---

## VERIFICATION STEPS

After each phase, verify:
1. [ ] All tests passing
2. [ ] No new errors in logs
3. [ ] Performance improved
4. [ ] Security hardened
5. [ ] Documentation updated

---

## DEPLOYMENT

After all phases complete:
1. [ ] Run full test suite
2. [ ] Security audit
3. [ ] Load testing
4. [ ] User acceptance testing
5. [ ] Deploy to production

---

**Total Time**: 10-12 hours
**Status**: Ready for execution
**Next Step**: Start Phase 1 (Security)
