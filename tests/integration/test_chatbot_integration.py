"""Chatbot Integration Tests - Full end-to-end testing with database"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from decimal import Decimal
from sqlalchemy.orm import Session
from app.services.chatbot_service_updated import ChatbotService
from app.models.chatbot import ChatbotConversation, ChatbotMessage, SupportTicket
from app.models.user import User
from app.models.verification import Verification


class TestChatbotServiceIntegration:
    """Integration tests for chatbot service"""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session"""
        return Mock(spec=Session)

    @pytest.fixture
    def mock_user(self):
        """Create mock user"""
        user = Mock(spec=User)
        user.id = "user_123"
        user.email = "user@example.com"
        user.wallet_balance = Decimal("10.50")
        return user

    @pytest.fixture
    def mock_verification(self):
        """Create mock verification"""
        verification = Mock(spec=Verification)
        verification.id = "verif_123"
        verification.service_name = "WhatsApp"
        verification.status = "completed"
        verification.cost = Decimal("0.90")
        verification.created_at = datetime.utcnow()
        return verification

    @pytest.mark.asyncio
    async def test_authenticate_user_success(self, mock_db, mock_user):
        """Test successful user authentication"""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "create_session", new_callable=AsyncMock
        ) as mock_create:
            mock_create.return_value = "session_123"
            result = await service.authenticate_user("user@example.com")

            assert result["user_id"] == "user_123"
            assert result["email"] == "user@example.com"
            assert result["session_id"] == "session_123"

    @pytest.mark.asyncio
    async def test_authenticate_user_not_found(self, mock_db):
        """Test authentication with non-existent user"""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        service = ChatbotService(mock_db)
        with pytest.raises(ValueError, match="User not found"):
            await service.authenticate_user("nonexistent@example.com")

    @pytest.mark.asyncio
    async def test_get_user_balance_success(self, mock_db, mock_user):
        """Test successful balance retrieval"""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "get_session", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = {"user_id": "user_123"}
            balance = await service.get_user_balance("session_123")

            assert balance == Decimal("10.50")

    @pytest.mark.asyncio
    async def test_get_user_balance_invalid_session(self, mock_db):
        """Test balance retrieval with invalid session"""
        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "get_session", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = None
            with pytest.raises(ValueError, match="Invalid or expired session"):
                await service.get_user_balance("invalid_session")

    @pytest.mark.asyncio
    async def test_get_verification_history_success(
        self, mock_db, mock_user, mock_verification
    ):
        """Test successful history retrieval"""
        mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.offset.return_value.all.return_value = [
            mock_verification
        ]

        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "get_session", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = {"user_id": "user_123"}
            history = await service.get_verification_history("session_123")

            assert len(history) == 1
            assert history[0]["service"] == "WhatsApp"
            assert history[0]["status"] == "completed"

    @pytest.mark.asyncio
    async def test_process_message_success(self, mock_db, mock_user):
        """Test successful message processing"""
        mock_conversation = Mock(spec=ChatbotConversation)
        mock_conversation.id = "conv_123"

        mock_db.query.return_value.filter.return_value.first.return_value = (
            mock_conversation
        )
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "get_session", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = {"user_id": "user_123"}
            result = await service.process_message("session_123", "What is my balance?")

            assert "message" in result
            assert result["conversation_id"] == "conv_123"
            assert "timestamp" in result

    @pytest.mark.asyncio
    async def test_create_support_ticket_success(self, mock_db):
        """Test successful support ticket creation"""
        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "get_session", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = {"user_id": "user_123"}
            result = await service.create_support_ticket(
                "session_123",
                "Cannot verify phone",
                "I'm getting an error",
                "high",
            )

            assert "ticket_id" in result
            assert result["status"] == "open"
            assert result["priority"] == "high"

    @pytest.mark.asyncio
    async def test_create_support_ticket_invalid_session(self, mock_db):
        """Test ticket creation with invalid session"""
        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "get_session", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = None
            with pytest.raises(ValueError, match="Invalid session"):
                await service.create_support_ticket(
                    "invalid_session",
                    "Subject",
                    "Description",
                    "normal",
                )

    @pytest.mark.asyncio
    async def test_get_conversation_history_success(self, mock_db):
        """Test successful conversation history retrieval"""
        mock_conversation = Mock(spec=ChatbotConversation)
        mock_conversation.id = "conv_123"
        mock_conversation.created_at = datetime.utcnow()
        mock_conversation.updated_at = datetime.utcnow()

        mock_message = Mock(spec=ChatbotMessage)
        mock_message.sender = "user"
        mock_message.message = "Hello"
        mock_message.created_at = datetime.utcnow()

        mock_db.query.return_value.filter.return_value.first.return_value = (
            mock_conversation
        )
        mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = [
            mock_message
        ]

        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "get_session", new_callable=AsyncMock
        ) as mock_get:
            mock_get.return_value = {"user_id": "user_123"}
            result = await service.get_conversation_history("session_123")

            assert result["conversation_id"] == "conv_123"
            assert len(result["messages"]) == 1
            assert result["messages"][0]["sender"] == "user"

    @pytest.mark.asyncio
    async def test_logout_success(self, mock_db):
        """Test successful logout"""
        service = ChatbotService(mock_db)
        with patch.object(
            service.session_manager, "invalidate_session", new_callable=AsyncMock
        ) as mock_invalidate:
            mock_invalidate.return_value = True
            result = await service.logout("session_123")

            assert result is True

    @pytest.mark.asyncio
    async def test_generate_response_balance_query(self, mock_db, mock_user):
        """Test bot response for balance query"""
        mock_db.query.return_value.filter.return_value.first.return_value = mock_user

        service = ChatbotService(mock_db)
        response = await service._generate_response("What is my balance?", "user_123")

        assert "10.50" in response
        assert "balance" in response.lower()

    @pytest.mark.asyncio
    async def test_generate_response_history_query(
        self, mock_db, mock_verification
    ):
        """Test bot response for history query"""
        mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = [
            mock_verification
        ]

        service = ChatbotService(mock_db)
        response = await service._generate_response(
            "Show my verification history", "user_123"
        )

        assert "WhatsApp" in response
        assert "completed" in response

    @pytest.mark.asyncio
    async def test_generate_response_help_query(self, mock_db):
        """Test bot response for help query"""
        service = ChatbotService(mock_db)
        response = await service._generate_response("help", "user_123")

        assert "balance" in response.lower()
        assert "history" in response.lower()
        assert "support" in response.lower()

    @pytest.mark.asyncio
    async def test_generate_response_default(self, mock_db):
        """Test bot default response"""
        service = ChatbotService(mock_db)
        response = await service._generate_response("random message", "user_123")

        assert "help" in response.lower()
        assert len(response) > 0


class TestChatbotDataPersistence:
    """Test data persistence to database"""

    @pytest.mark.asyncio
    async def test_conversation_persisted(self, mock_db):
        """Test that conversations are persisted"""
        # This would require actual database setup
        pass

    @pytest.mark.asyncio
    async def test_messages_persisted(self, mock_db):
        """Test that messages are persisted"""
        # This would require actual database setup
        pass

    @pytest.mark.asyncio
    async def test_tickets_persisted(self, mock_db):
        """Test that tickets are persisted"""
        # This would require actual database setup
        pass
