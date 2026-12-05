"""Add ads table for platform and user ads.

Revision ID: add_ads_table_v1
Revises: e7f8a9b0c1d2
Create Date: 2026-11-28 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'add_ads_table_v1'
down_revision = '39eb936fe739'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create ads table
    op.create_table(
        'ads',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(), nullable=False),
        sa.Column('ad_type', sa.String(length=20), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('image_url', sa.String(length=500), nullable=True),
        sa.Column('cta_text', sa.String(length=100), nullable=True),
        sa.Column('cta_url', sa.String(length=500), nullable=True),
        sa.Column('platforms', sa.String(length=500), nullable=True),
        sa.Column('target_audience', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('published_at', sa.DateTime(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.Column('reviewed_by', sa.String(), nullable=True),
        sa.Column('review_note', sa.String(length=500), nullable=True),
        sa.Column('impressions', sa.Integer(), nullable=False),
        sa.Column('clicks', sa.Integer(), nullable=False),
        sa.Column('profile_name', sa.String(length=150), nullable=True),
        sa.Column('is_public', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes for common queries
    op.create_index('ix_ads_ad_type', 'ads', ['ad_type'], unique=False)
    op.create_index('ix_ads_status', 'ads', ['status'], unique=False)
    op.create_index('ix_ads_created_by', 'ads', ['created_by'], unique=False)
    op.create_index('ix_ads_created_at', 'ads', ['created_at'], unique=False)


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_ads_created_at', table_name='ads')
    op.drop_index('ix_ads_created_by', table_name='ads')
    op.drop_index('ix_ads_status', table_name='ads')
    op.drop_index('ix_ads_ad_type', table_name='ads')

    # Drop table
    op.drop_table('ads')
