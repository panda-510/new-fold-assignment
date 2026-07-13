"""add_streaming_and_subscriptions"""

revision = '95b76c0bcfcf'
down_revision = None
branch_labels = None
depends_on = None

from alembic import op
import sqlalchemy as sa


def upgrade() -> None:
    # 1. Add streaming_available to film
    op.add_column(
        'film',
        sa.Column('streaming_available', sa.Boolean(), nullable=False, server_default=sa.text('FALSE'))
    )

    # 2. Create streaming_subscription table
    op.create_table(
        'streaming_subscription',
        sa.Column('id', sa.Integer(), autoincrement=True, primary_key=True),
        sa.Column('customer_id', sa.Integer(), sa.ForeignKey('customer.customer_id', ondelete='CASCADE'), nullable=False),
        sa.Column('plan_name', sa.String(length=64), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=True),
        sa.Column('auto_renew', sa.Boolean(), nullable=False, server_default=sa.text('TRUE'))
    )

    # 3. Seed subscription data for customer 1
    op.execute(
        """
        INSERT INTO streaming_subscription (customer_id, plan_name, status, start_date, end_date, auto_renew)
        VALUES (1, 'Premium', 'active', '2026-01-01', '2026-12-31', TRUE)
        """
    )


def downgrade() -> None:
    op.drop_table('streaming_subscription')
    op.drop_column('film', 'streaming_available')

