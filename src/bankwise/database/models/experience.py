"""Owner scoped declared budget and purpose-specific recovery challenges."""
from datetime import datetime
from uuid import UUID
from sqlalchemy import DateTime, ForeignKey, JSON, String, func, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from bankwise.database.models import Base
from bankwise.core.identifiers import new_opaque_uuid

class FinancialProfile(Base):
    __tablename__ = 'financial_profiles'
    owner_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    values: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class PasswordResetChallenge(Base):
    __tablename__ = 'password_reset_challenges'
    __table_args__ = (CheckConstraint('attempts BETWEEN 0 AND 5', name='ck_reset_attempts'),)
    id: Mapped[UUID] = mapped_column(primary_key=True, default=new_opaque_uuid)
    user_id: Mapped[UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    phone: Mapped[str] = mapped_column(String(20))
    otp_hash: Mapped[str] = mapped_column(String(512))
    attempts: Mapped[int] = mapped_column(default=0)
    used: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

# Existing ledger reference counter, introduced in migration 0012.
from sqlalchemy import Table, Column, Date, Integer
transaction_reference_counters = Table("transaction_reference_counters", Base.metadata,
    Column("reference_date", Date, primary_key=True),
    Column("last_value", Integer, nullable=False),
    CheckConstraint("last_value BETWEEN 1 AND 999999"))
