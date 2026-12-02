"""Sprint O Phase 3 — Database migrations for purchase and wallet funding.

Revision ID: sprint_o_phase_3_001
Revises: (previous migration)
Create Date: 2026-12-01 23:15:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'sprint_o_phase_3_001'
down_revision = None  # Set to previous migration ID
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add columns for Sprint O Phase 3 purchase and wallet funding."""
    
    # 1. Add reservation_id to verifications table
    op.add_column('verifications', sa.Column(
        'reservation_id',
        sa.String(36),
        nullable=True,
        comment='Redis reservation ID for concurrency protection'
    ))
    
    # 2. Add area_code_surcharge to verifications table
    op.add_column('verifications', sa.Column(
        'area_code_surcharge',
        sa.Numeric(precision=10, scale=2),
        nullable=True,
        server_default='0.00',
        comment='Area code surcharge amount ($0.25 if selected)'
    ))
    
    # 3. Create balance_reservations table for concurrency protection
    op.create_table(
        'balance_reservations',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('reason', sa.String(255), nullable=True),
        sa.Column('verification_id', sa.String(36), sa.ForeignKey('verifications.id'), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='reserved'),  # reserved, finalized, released
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('finalized_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('released_at', sa.DateTime(timezone=True), nullable=True),
        sa.Index('ix_balance_reservations_user_id_status', 'user_id', 'status'),
        sa.Index('ix_balance_reservations_expires_at', 'expires_at'),
    )
    
    # 4. Add indexes for performance
    op.create_index(
        'ix_verifications_reservation_id',
        'verifications',
        ['reservation_id'],
        unique=False
    )
    
    op.create_index(
        'ix_verifications_area_code_surcharge',
        'verifications',
        ['area_code_surcharge'],
        unique=False
    )


def downgrade() -> None:
    """Rollback Sprint O Phase 3 migrations."""
    
    # Drop indexes
    op.drop_index('ix_verifications_area_code_surcharge', table_name='verifications')
    op.drop_index('ix_verifications_reservation_id', table_name='verifications')
    
    # Drop balance_reservations table
    op.drop_table('balance_reservations')
    
    # Drop columns from verifications
    op.drop_column('verifications', 'area_code_surcharge')
    op.drop_column('verifications', 'reservation_id')
