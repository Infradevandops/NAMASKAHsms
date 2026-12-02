"""Sprint P Phase 2 — Chatbot API Router."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services.chatbot_service import ChatbotService
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/chatbot", tags=["chatbot"])

# Pydantic models
class ChatMessage(BaseModel):
    """Chat message model."""
    content: str
    role: str = "user"


class SupportTicket(BaseModel):
    """Support ticket model."""
    subject: str
    description: str
    category: str = "Other"
    priority: str = "Medium"


class UserAuth(BaseModel):
    """User authentication model."""
    email: str


# Global chatbot service instance
chatbot_service = ChatbotService()


@router.post("/authenticate")
async def authenticate_user(auth: UserAuth, db: Session = Depends(get_db)):
    """Authenticate user by email."""
    try:
        # Find user by email
        user = db.query(User).filter(User.email == auth.email).first()

        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        # Authenticate in chatbot service
        user_data = {
            "id": user.id,
            "name": user.name,
            "subscription_tier": user.subscription_tier,
        }

        authenticated = chatbot_service.authenticate_user(auth.email, user_data)

        if not authenticated:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication failed",
            )

        return {
            "status": "authenticated",
            "user_id": user.id,
            "email": auth.email,
            "name": user.name,
        }

    except Exception as e:
        logger.error(f"Authentication error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication error",
        )


@router.post("/message")
async def send_message(message: ChatMessage):
    """Send message to chatbot."""
    try:
        # Add user message to history
        chatbot_service.add_message_to_history("user", message.content)

        # Process message
        if message.content.startswith("/"):
            # Command
            response = chatbot_service.process_command(message.content)
        else:
            # Regular message
            response = f"I received your message: {message.content}"

        # Add bot response to history
        chatbot_service.add_message_to_history("bot", response)

        return {
            "status": "success",
            "response": response,
            "authenticated": chatbot_service.is_authenticated(),
        }

    except Exception as e:
        logger.error(f"Message processing error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Message processing error",
        )


@router.get("/balance")
async def get_balance():
    """Get user balance."""
    if not chatbot_service.is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    balance = chatbot_service.get_user_balance()
    return {"balance": float(balance) if balance else 0}


@router.get("/plan")
async def get_plan():
    """Get user plan."""
    if not chatbot_service.is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    plan = chatbot_service.get_user_plan()
    return {"plan": plan}


@router.get("/history")
async def get_history():
    """Get verification history."""
    if not chatbot_service.is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    history = chatbot_service.get_verification_history()
    return {"history": history}


@router.post("/ticket")
async def create_ticket(ticket: SupportTicket):
    """Create support ticket."""
    if not chatbot_service.is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    try:
        created_ticket = chatbot_service.create_support_ticket(
            subject=ticket.subject,
            description=ticket.description,
            category=ticket.category,
            priority=ticket.priority,
        )

        return {
            "status": "success",
            "ticket_id": created_ticket["id"],
            "message": "Support ticket created successfully",
        }

    except Exception as e:
        logger.error(f"Ticket creation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ticket creation error",
        )


@router.get("/ticket/{ticket_id}")
async def get_ticket_status(ticket_id: str):
    """Get ticket status."""
    if not chatbot_service.is_authenticated():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )

    ticket = chatbot_service.get_ticket_status(ticket_id)

    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found",
        )

    return ticket


@router.get("/service/{service_name}")
async def get_service_info(service_name: str):
    """Get service information."""
    service_info = chatbot_service.get_service_info(service_name)

    if not service_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )

    return service_info


@router.get("/commands")
async def get_commands():
    """Get available commands."""
    return {"commands": ChatbotService.COMMANDS}


@router.get("/services")
async def get_services():
    """Get supported services."""
    return {"services": ChatbotService.SERVICES}


@router.post("/logout")
async def logout():
    """Logout from chatbot."""
    chatbot_service.authenticated_user = None
    chatbot_service.clear_conversation_history()
    return {"status": "logged_out"}
