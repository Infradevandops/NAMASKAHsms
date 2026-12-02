"""Chatbot API Router - Updated with rate limiting and error handling"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.chatbot_service_updated import ChatbotService
from app.schemas.chatbot_schemas import (
    ChatbotMessageRequest,
    ChatbotMessageResponse,
    SupportTicketRequest,
    SupportTicketResponse,
    ChatbotAuthRequest,
    ChatbotAuthResponse,
    ConversationHistoryResponse,
)
from app.core.monitoring import logger
from slowapi import Limiter
from slowapi.util import get_remote_address
from pydantic import ValidationError

router = APIRouter(prefix="/api/chatbot", tags=["chatbot"])
limiter = Limiter(key_func=get_remote_address)


@router.post("/auth", response_model=ChatbotAuthResponse)
@limiter.limit("10/minute")
async def authenticate(
    request: ChatbotAuthRequest, db: Session = Depends(get_db)
):
    """Authenticate user by email and create session"""
    try:
        service = ChatbotService(db)
        result = await service.authenticate_user(request.email)
        return result
    except ValueError as e:
        logger.warning(f"Auth failed: {str(e)}")
        raise HTTPException(status_code=401, detail=str(e))
    except Exception as e:
        logger.error(f"Auth error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/message", response_model=ChatbotMessageResponse)
@limiter.limit("30/minute")
async def send_message(
    request: ChatbotMessageRequest, db: Session = Depends(get_db)
):
    """Send message to chatbot with rate limiting"""
    try:
        # Validate input
        validated = ChatbotMessageRequest(**request.dict())
    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

    try:
        service = ChatbotService(db)
        response = await service.process_message(
            validated.session_id, validated.message
        )
        return response
    except ValueError as e:
        logger.warning(f"Message processing failed: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Message error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/tickets", response_model=SupportTicketResponse)
@limiter.limit("5/hour")
async def create_ticket(
    request: SupportTicketRequest, db: Session = Depends(get_db)
):
    """Create support ticket with rate limiting"""
    try:
        # Validate input
        validated = SupportTicketRequest(**request.dict())
    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

    try:
        service = ChatbotService(db)
        ticket = await service.create_support_ticket(
            validated.session_id,
            validated.subject,
            validated.description,
            validated.priority,
        )
        return ticket
    except ValueError as e:
        logger.warning(f"Ticket creation failed: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Ticket error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/balance")
@limiter.limit("60/minute")
async def get_balance(session_id: str, db: Session = Depends(get_db)):
    """Get user balance"""
    try:
        service = ChatbotService(db)
        balance = await service.get_user_balance(session_id)
        return {"balance": float(balance)}
    except ValueError as e:
        logger.warning(f"Balance retrieval failed: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Balance error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/history")
@limiter.limit("60/minute")
async def get_history(
    session_id: str, limit: int = 10, offset: int = 0, db: Session = Depends(get_db)
):
    """Get verification history"""
    try:
        service = ChatbotService(db)
        history = await service.get_verification_history(session_id, limit, offset)
        return {"history": history}
    except ValueError as e:
        logger.warning(f"History retrieval failed: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"History error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/conversation", response_model=ConversationHistoryResponse)
@limiter.limit("60/minute")
async def get_conversation(
    session_id: str, limit: int = 50, db: Session = Depends(get_db)
):
    """Get conversation history"""
    try:
        service = ChatbotService(db)
        conversation = await service.get_conversation_history(session_id, limit)
        return conversation
    except ValueError as e:
        logger.warning(f"Conversation retrieval failed: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Conversation error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/logout")
@limiter.limit("10/minute")
async def logout(session_id: str, db: Session = Depends(get_db)):
    """Logout user and invalidate session"""
    try:
        service = ChatbotService(db)
        result = await service.logout(session_id)
        if result:
            return {"status": "logged_out"}
        raise HTTPException(status_code=400, detail="Logout failed")
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
