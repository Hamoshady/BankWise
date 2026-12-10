"""Persistent budgets, classified cash flow and isolated password recovery."""
from alembic import op
import sqlalchemy as sa
revision = '0014_customer_experience'
down_revision = '0013_transaction_categories'
branch_labels = depends_on = None

def upgrade():
    op.add_column('users', sa.Column('password_changed_at', sa.DateTime(timezone=True)))
    op.add_column('demo_transactions', sa.Column('flow_kind', sa.String(16)))
    op.create_check_constraint('ck_demo_flow_kind', 'demo_transactions', "flow_kind IS NULL OR flow_kind IN ('income','expense','transfer')")
    op.create_table('financial_profiles', sa.Column('owner_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
                    sa.Column('values', sa.JSON(), nullable=False), sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table('password_reset_challenges', sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('phone', sa.String(20), nullable=False), sa.Column('otp_hash', sa.String(512), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False), sa.Column('used', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False), sa.CheckConstraint('attempts BETWEEN 0 AND 5', name='ck_reset_attempts'))
    op.create_index('ix_password_reset_challenges_user_id', 'password_reset_challenges', ['user_id'])

def downgrade():
    op.drop_table('password_reset_challenges'); op.drop_table('financial_profiles')
    op.drop_constraint('ck_demo_flow_kind','demo_transactions',type_='check')
    op.drop_column('demo_transactions','flow_kind'); op.drop_column('users','password_changed_at')
