"""Sprint P Phase 2 — Chatbot Service Tests."""

import pytest
from decimal import Decimal
from datetime import datetime

from app.services.chatbot_service import ChatbotService


class TestChatbotService:
    """Test chatbot service."""

    def setup_method(self):
        """Setup test fixtures."""
        self.chatbot = ChatbotService()

    def test_authenticate_user_valid_email(self):
        """Test user authentication with valid email."""
        user_data = {
            "id": "user_123",
            "name": "John Doe",
            "subscription_tier": "pro",
        }

        result = self.chatbot.authenticate_user("john@example.com", user_data)

        assert result is True
        assert self.chatbot.is_authenticated() is True

    def test_authenticate_user_invalid_email(self):
        """Test user authentication with invalid email."""
        user_data = {"id": "user_123", "name": "John Doe"}

        result = self.chatbot.authenticate_user("invalid-email", user_data)

        assert result is False
        assert self.chatbot.is_authenticated() is False

    def test_get_user_balance_authenticated(self):
        """Test getting balance when authenticated."""
        user_data = {"id": "user_123", "name": "John Doe"}
        self.chatbot.authenticate_user("john@example.com", user_data)

        balance = self.chatbot.get_user_balance()

        assert balance is not None
        assert isinstance(balance, Decimal)

    def test_get_user_balance_not_authenticated(self):
        """Test getting balance when not authenticated."""
        balance = self.chatbot.get_user_balance()

        assert balance is None

    def test_get_user_plan_authenticated(self):
        """Test getting plan when authenticated."""
        user_data = {"id": "user_123", "name": "John Doe", "subscription_tier": "pro"}
        self.chatbot.authenticate_user("john@example.com", user_data)

        plan = self.chatbot.get_user_plan()

        assert plan == "pro"

    def test_get_user_plan_not_authenticated(self):
        """Test getting plan when not authenticated."""
        plan = self.chatbot.get_user_plan()

        assert plan is None

    def test_create_support_ticket(self):
        """Test creating support ticket."""
        user_data = {"id": "user_123", "name": "John Doe"}
        self.chatbot.authenticate_user("john@example.com", user_data)

        ticket = self.chatbot.create_support_ticket(
            subject="Test Issue",
            description="This is a test issue",
            category="Bug",
            priority="High",
        )

        assert ticket["id"] is not None
        assert ticket["subject"] == "Test Issue"
        assert ticket["status"] == "open"

    def test_get_ticket_status(self):
        """Test getting ticket status."""
        ticket_status = self.chatbot.get_ticket_status("ticket_123")

        assert ticket_status is not None
        assert ticket_status["status"] == "open"

    def test_get_service_info(self):
        """Test getting service information."""
        service_info = self.chatbot.get_service_info("WhatsApp")

        assert service_info is not None
        assert service_info["name"] == "WhatsApp"
        assert service_info["price"] == Decimal("0.90")

    def test_process_command_help(self):
        """Test processing /help command."""
        response = self.chatbot.process_command("/help")

        assert "/help" in response or "Available" in response

    def test_process_command_balance(self):
        """Test processing /balance command."""
        user_data = {"id": "user_123", "name": "John Doe"}
        self.chatbot.authenticate_user("john@example.com", user_data)

        response = self.chatbot.process_command("/balance")

        assert "balance" in response.lower() or "$" in response

    def test_process_command_services(self):
        """Test processing /services command."""
        response = self.chatbot.process_command("/services")

        assert "WhatsApp" in response or "Services" in response

    def test_process_command_pricing(self):
        """Test processing /pricing command."""
        response = self.chatbot.process_command("/pricing")

        assert "Pricing" in response or "$" in response

    def test_add_message_to_history(self):
        """Test adding message to history."""
        self.chatbot.add_message_to_history("user", "Hello")
        self.chatbot.add_message_to_history("bot", "Hi there!")

        history = self.chatbot.get_conversation_history()

        assert len(history) == 2
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "bot"

    def test_clear_conversation_history(self):
        """Test clearing conversation history."""
        self.chatbot.add_message_to_history("user", "Hello")
        self.chatbot.clear_conversation_history()

        history = self.chatbot.get_conversation_history()

        assert len(history) == 0

    def test_get_verification_history_authenticated(self):
        """Test getting verification history when authenticated."""
        user_data = {"id": "user_123", "name": "John Doe"}
        self.chatbot.authenticate_user("john@example.com", user_data)

        history = self.chatbot.get_verification_history()

        assert isinstance(history, list)

    def test_get_verification_history_not_authenticated(self):
        """Test getting verification history when not authenticated."""
        history = self.chatbot.get_verification_history()

        assert history == []

    def test_is_authenticated_true(self):
        """Test is_authenticated returns True when authenticated."""
        user_data = {"id": "user_123", "name": "John Doe"}
        self.chatbot.authenticate_user("john@example.com", user_data)

        assert self.chatbot.is_authenticated() is True

    def test_is_authenticated_false(self):
        """Test is_authenticated returns False when not authenticated."""
        assert self.chatbot.is_authenticated() is False

    def test_get_authenticated_user(self):
        """Test getting authenticated user info."""
        user_data = {"id": "user_123", "name": "John Doe"}
        self.chatbot.authenticate_user("john@example.com", user_data)

        user = self.chatbot.get_authenticated_user()

        assert user is not None
        assert user["email"] == "john@example.com"

    def test_commands_available(self):
        """Test that all commands are available."""
        commands = ChatbotService.COMMANDS

        assert "/help" in commands
        assert "/balance" in commands
        assert "/history" in commands
        assert "/plan" in commands

    def test_services_available(self):
        """Test that all services are available."""
        services = ChatbotService.SERVICES

        assert "social" in services
        assert "tech" in services
        assert "finance" in services


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
