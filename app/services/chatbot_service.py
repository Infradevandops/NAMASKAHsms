"""Sprint P Phase 2 — Chatbot Service."""

from typing import Dict, List, Optional, Any
from datetime import datetime
from decimal import Decimal

from app.core.logging import get_logger

logger = get_logger(__name__)


class ChatbotService:
    """Chatbot service for user support and account management."""

    # Preset commands
    COMMANDS = {
        "/help": "Show available commands",
        "/balance": "Check account balance",
        "/history": "View verification history",
        "/plan": "View current plan",
        "/upgrade": "Upgrade plan",
        "/add_credits": "Add credits",
        "/create_ticket": "Create support ticket",
        "/status": "Check ticket status",
        "/services": "View supported services",
        "/pricing": "View pricing",
        "/contact": "Contact support",
    }

    # Service categories
    SERVICES = {
        "social": ["WhatsApp", "Telegram", "Instagram", "Facebook", "Twitter", "TikTok"],
        "tech": ["Google", "Discord", "Microsoft", "Apple"],
        "finance": ["PayPal", "Coinbase", "Binance", "Amazon"],
        "delivery": ["Uber", "DoorDash", "Airbnb"],
        "streaming": ["Netflix", "Spotify"],
    }

    def __init__(self):
        """Initialize chatbot service."""
        self.authenticated_user = None
        self.conversation_history = []

    def authenticate_user(self, email: str, user_data: Dict[str, Any]) -> bool:
        """Authenticate user by email."""
        if email and "@" in email:
            self.authenticated_user = {
                "email": email,
                "user_id": user_data.get("id"),
                "name": user_data.get("name"),
                "tier": user_data.get("subscription_tier"),
            }
            logger.info(f"User authenticated: {email}")
            return True
        return False

    def get_user_balance(self) -> Optional[Decimal]:
        """Get authenticated user's balance."""
        if not self.authenticated_user:
            return None
        # Would fetch from database
        return Decimal("10.50")

    def get_user_plan(self) -> Optional[str]:
        """Get authenticated user's current plan."""
        if not self.authenticated_user:
            return None
        return self.authenticated_user.get("tier", "freemium")

    def get_verification_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get user's verification history."""
        if not self.authenticated_user:
            return []
        # Would fetch from database
        return [
            {
                "id": "verif_001",
                "service": "WhatsApp",
                "status": "completed",
                "created_at": datetime.utcnow(),
            }
        ]

    def create_support_ticket(
        self,
        subject: str,
        description: str,
        category: str = "Other",
        priority: str = "Medium",
    ) -> Dict[str, Any]:
        """Create support ticket."""
        ticket = {
            "id": "ticket_123",
            "user_id": self.authenticated_user.get("user_id") if self.authenticated_user else None,
            "email": self.authenticated_user.get("email") if self.authenticated_user else None,
            "subject": subject,
            "description": description,
            "category": category,
            "priority": priority,
            "status": "open",
            "created_at": datetime.utcnow(),
        }
        logger.info(f"Support ticket created: {ticket['id']}")
        return ticket

    def get_ticket_status(self, ticket_id: str) -> Optional[Dict[str, Any]]:
        """Get support ticket status."""
        # Would fetch from database
        return {
            "id": ticket_id,
            "status": "open",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

    def get_service_info(self, service_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a service."""
        service_info = {
            "name": service_name,
            "category": "social",
            "price": Decimal("0.90"),
            "availability": True,
            "description": f"Verify {service_name} account",
        }
        return service_info

    def process_command(self, command: str) -> str:
        """Process user command."""
        if command == "/help":
            return self._format_help()
        elif command == "/balance":
            balance = self.get_user_balance()
            return f"💰 Your balance: ${balance:.2f}" if balance else "Not authenticated"
        elif command == "/history":
            history = self.get_verification_history()
            return f"📋 Recent verifications: {len(history)} found"
        elif command == "/plan":
            plan = self.get_user_plan()
            return f"📊 Current plan: {plan}"
        elif command == "/services":
            return self._format_services()
        elif command == "/pricing":
            return self._format_pricing()
        else:
            return "Unknown command. Type /help for available commands."

    def _format_help(self) -> str:
        """Format help message."""
        help_text = "📚 Available Commands:\n\n"
        for cmd, desc in self.COMMANDS.items():
            help_text += f"{cmd} - {desc}\n"
        return help_text

    def _format_services(self) -> str:
        """Format services list."""
        services_text = "🌐 Supported Services:\n\n"
        for category, services in self.SERVICES.items():
            services_text += f"<b>{category.title()}</b>: {', '.join(services)}\n"
        return services_text

    def _format_pricing(self) -> str:
        """Format pricing information."""
        pricing_text = """
💳 Pricing:

<b>Freemium</b>: $0/mo - $2.63/SMS
<b>Pro</b>: $25/mo - $1.80/SMS
<b>Custom</b>: $35/mo - $1.50/SMS

Use /upgrade to upgrade your plan.
        """.strip()
        return pricing_text

    def add_message_to_history(self, role: str, content: str) -> None:
        """Add message to conversation history."""
        self.conversation_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow(),
        })

    def get_conversation_history(self) -> List[Dict[str, Any]]:
        """Get conversation history."""
        return self.conversation_history

    def clear_conversation_history(self) -> None:
        """Clear conversation history."""
        self.conversation_history = []

    def is_authenticated(self) -> bool:
        """Check if user is authenticated."""
        return self.authenticated_user is not None

    def get_authenticated_user(self) -> Optional[Dict[str, Any]]:
        """Get authenticated user info."""
        return self.authenticated_user
