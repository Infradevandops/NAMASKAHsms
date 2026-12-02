"""Sprint P Phase 2 — Chatbot Database Migrations.

Revision ID: sprint_p_chatbot_001
Revises: (previous migration)
Create Date: 2026-12-02 01:55:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "sprint_p_chatbot_001"
down_revision = None  # Set to previous migration ID
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add chatbot tables for Sprint P Phase 2."""

    # 1. Create support_tickets table
    op.create_table(
        "support_tickets",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), onupdate=sa.func.now(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Index("ix_support_tickets_user_id", "user_id"),
        sa.Index("ix_support_tickets_status", "status"),
    )

    # 2. Create ticket_comments table
    op.create_table(
        "ticket_comments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("ticket_id", sa.String(36), sa.ForeignKey("support_tickets.id"), nullable=False, index=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("comment", sa.Text, nullable=False),
        sa.Column("is_internal", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Index("ix_ticket_comments_ticket_id", "ticket_id"),
    )

    # 3. Create chatbot_conversations table
    op.create_table(
        "chatbot_conversations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=True, index=True),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("session_id", sa.String(36), nullable=False, unique=True),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("message_count", sa.Integer, nullable=False, server_default="0"),
        sa.Index("ix_chatbot_conversations_user_id", "user_id"),
        sa.Index("ix_chatbot_conversations_session_id", "session_id"),
    )

    # 4. Create chatbot_messages table
    op.create_table(
        "chatbot_messages",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("conversation_id", sa.String(36), sa.ForeignKey("chatbot_conversations.id"), nullable=False, index=True),
        sa.Column("role", sa.String(20), nullable=False),  # 'user' or 'bot'
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Index("ix_chatbot_messages_conversation_id", "conversation_id"),
    )


def downgrade() -> None:
    """Rollback Sprint P Phase 2 migrations."""

    # Drop tables in reverse order
    op.drop_table("chatbot_messages")
    op.drop_table("chatbot_conversations")
    op.drop_table("ticket_comments")
    op.drop_table("support_tickets")
