"""Database migration for chatbot security fixes

Revision ID: chatbot_security_001
Revises: sprint_p_chatbot_migrations
Create Date: 2026-12-02 02:45:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "chatbot_security_001"
down_revision = "sprint_p_chatbot_migrations"
branch_labels = None
depends_on = None


def upgrade():
    """Create chatbot tables with security features"""

    # Create chatbot_conversations table
    op.create_table(
        "chatbot_conversations",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("session_id", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id"),
    )
    op.create_index("ix_chatbot_conversations_user_id", "chatbot_conversations", ["user_id"])
    op.create_index("ix_chatbot_conversations_session_id", "chatbot_conversations", ["session_id"])
    op.create_index("ix_chatbot_conversations_created_at", "chatbot_conversations", ["created_at"])

    # Create chatbot_messages table
    op.create_table(
        "chatbot_messages",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("conversation_id", sa.String(36), nullable=False),
        sa.Column("sender", sa.String(10), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["chatbot_conversations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chatbot_messages_conversation_id", "chatbot_messages", ["conversation_id"])
    op.create_index("ix_chatbot_messages_created_at", "chatbot_messages", ["created_at"])

    # Create support_tickets table
    op.create_table(
        "support_tickets",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_support_tickets_user_id", "support_tickets", ["user_id"])
    op.create_index("ix_support_tickets_status", "support_tickets", ["status"])
    op.create_index("ix_support_tickets_created_at", "support_tickets", ["created_at"])

    # Create chatbot_feedback table
    op.create_table(
        "chatbot_feedback",
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("message_id", sa.String(36), nullable=False),
        sa.Column("user_id", sa.String(36), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["message_id"], ["chatbot_messages.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chatbot_feedback_message_id", "chatbot_feedback", ["message_id"])
    op.create_index("ix_chatbot_feedback_user_id", "chatbot_feedback", ["user_id"])
    op.create_index("ix_chatbot_feedback_created_at", "chatbot_feedback", ["created_at"])


def downgrade():
    """Drop chatbot tables"""
    op.drop_index("ix_chatbot_feedback_created_at", table_name="chatbot_feedback")
    op.drop_index("ix_chatbot_feedback_user_id", table_name="chatbot_feedback")
    op.drop_index("ix_chatbot_feedback_message_id", table_name="chatbot_feedback")
    op.drop_table("chatbot_feedback")

    op.drop_index("ix_support_tickets_created_at", table_name="support_tickets")
    op.drop_index("ix_support_tickets_status", table_name="support_tickets")
    op.drop_index("ix_support_tickets_user_id", table_name="support_tickets")
    op.drop_table("support_tickets")

    op.drop_index("ix_chatbot_messages_created_at", table_name="chatbot_messages")
    op.drop_index("ix_chatbot_messages_conversation_id", table_name="chatbot_messages")
    op.drop_table("chatbot_messages")

    op.drop_index("ix_chatbot_conversations_created_at", table_name="chatbot_conversations")
    op.drop_index("ix_chatbot_conversations_session_id", table_name="chatbot_conversations")
    op.drop_index("ix_chatbot_conversations_user_id", table_name="chatbot_conversations")
    op.drop_table("chatbot_conversations")
