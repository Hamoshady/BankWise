"""Spending category and merchant on ledger rows, so the advisor can see where money goes."""
from alembic import op
import sqlalchemy as sa

revision = '0013_transaction_categories'
down_revision = '0012_transaction_references'
branch_labels = depends_on = None

CATEGORIES = "('food','shopping','transport','bills','health','education','entertainment','other')"


def upgrade():
    op.add_column('demo_transactions', sa.Column('category', sa.String(16), nullable=True))
    op.add_column('demo_transactions', sa.Column('merchant', sa.String(60), nullable=True))
    op.create_check_constraint('ck_demo_tx_category', 'demo_transactions',
                               f'category IS NULL OR category IN {CATEGORIES}')
    op.create_index('ix_demo_tx_source_created', 'demo_transactions', ['source_id', 'created_at'])
    op.create_index('ix_demo_tx_destination_created', 'demo_transactions', ['destination_id', 'created_at'])


def downgrade():
    op.drop_index('ix_demo_tx_destination_created', table_name='demo_transactions')
    op.drop_index('ix_demo_tx_source_created', table_name='demo_transactions')
    op.drop_constraint('ck_demo_tx_category', 'demo_transactions', type_='check')
    op.drop_column('demo_transactions', 'merchant')
    op.drop_column('demo_transactions', 'category')
