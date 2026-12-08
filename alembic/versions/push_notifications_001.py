"""Add push notification preference fields to users table.

Revision ID: push_notifications_001
Revises: 
Create Date: 2026-12-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'push_notifications_001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add push notification preference columns to users table
    op.add_column('users', sa.Column('push_enabled', sa.Boolean(), nullable=False, server_default='true'))
    op.add_column('users', sa.Column('push_verification_alerts', sa.Boolean(), nullable=False, server_default='true'))
    op.add_column('users', sa.Column('push_payment_alerts', sa.Boolean(), nullable=False, server_default='true'))
    op.add_column('users', sa.Column('push_promotional_alerts', sa.Boolean(), nullable=False, server_default='false'))


def downgrade() -> None:
    # Remove push notification preference columns
    op.drop_column('users', 'push_promotional_alerts')
    op.drop_column('users', 'push_payment_alerts')
    op.drop_column('users', 'push_verification_alerts')
    op.drop_column('users', 'push_enabled')
