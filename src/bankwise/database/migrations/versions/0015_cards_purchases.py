"""Demo cards and external purchase ledger entries."""
from alembic import op
import sqlalchemy as sa
revision='0015_cards_purchases'
down_revision='0014_customer_experience'
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('demo_cards',
        sa.Column('id',sa.Uuid(),primary_key=True),
        sa.Column('owner_id',sa.Uuid(),sa.ForeignKey('users.id'),nullable=False),
        sa.Column('account_id',sa.Uuid(),sa.ForeignKey('demo_accounts.id'),nullable=False),
        sa.Column('request_id',sa.Uuid(),nullable=False,unique=True),
        sa.Column('number',sa.String(16),nullable=False,unique=True),
        sa.Column('kind',sa.String(8),nullable=False),
        sa.Column('credit_limit',sa.BigInteger(),nullable=False),
        sa.CheckConstraint("kind IN ('debit','credit')",name='ck_card_kind'),
        sa.CheckConstraint("(kind='debit' AND credit_limit=0) OR (kind='credit' AND credit_limit IN (500000,1000000,2500000,5000000))",name='ck_card_limit'))
    op.create_index('ix_demo_cards_owner_id','demo_cards',['owner_id'])
    op.alter_column('demo_transactions','destination_id',nullable=True)
    op.create_check_constraint('ck_demo_tx_endpoint','demo_transactions','source_id IS NOT NULL OR destination_id IS NOT NULL')
    op.drop_constraint('ck_demo_tx_category','demo_transactions',type_='check')
    op.create_check_constraint('ck_demo_tx_category','demo_transactions',"category IS NULL OR category IN ('food','shopping','transport','bills','health','education','entertainment','other','installments')")


def downgrade():
    # External purchase history must not be deleted or fabricated to permit downgrade.
    op.alter_column('demo_transactions','destination_id',nullable=False)
    op.drop_constraint('ck_demo_tx_endpoint','demo_transactions',type_='check')
    op.execute("UPDATE demo_transactions SET category='other' WHERE category='installments'")
    op.drop_constraint('ck_demo_tx_category','demo_transactions',type_='check')
    op.create_check_constraint('ck_demo_tx_category','demo_transactions',"category IS NULL OR category IN ('food','shopping','transport','bills','health','education','entertainment','other')")
    op.drop_table('demo_cards')
