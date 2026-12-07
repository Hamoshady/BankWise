"""Read-only EGP cash flow over a Cairo business-date interval."""
from datetime import date, datetime, time, timezone
from decimal import Decimal
import re
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from bankwise.agents.banking import DemoBanking, money
from bankwise.agents.contracts import AccountReference
from bankwise.core.errors import InvalidInputError, PermissionDenied, ServiceUnavailable
from bankwise.database.models import DemoAccount, DemoTransaction


class CashFlowQuery(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

    start: date = Field(description='Inclusive Cairo date (YYYY-MM-DD)')
    end: date = Field(description='Exclusive Cairo date (YYYY-MM-DD)')
    account_id: AccountReference | None = None

    @field_validator('start', 'end', mode='before')
    @classmethod
    def calendar_date(cls, value):
        if type(value) is date or (
            isinstance(value, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value)
        ):
            return value
        raise ValueError('Use a date in YYYY-MM-DD format')

    @model_validator(mode='after')
    def ordered_period(self):
        if self.start >= self.end:
            raise ValueError('End date must be after start date')
        return self


Count = Annotated[int, Field(ge=0)]
Amount = Annotated[Decimal, Field(decimal_places=2, allow_inf_nan=False)]


class CashFlowSummary(BaseModel):
    start: date
    end: date
    timezone: Literal['Africa/Cairo'] = 'Africa/Cairo'
    currency: Literal['EGP'] = 'EGP'
    account_scope: Literal['all_owned', 'single_account']
    availability: Literal['available', 'no_transactions']
    inflows: Amount | None
    outflows: Amount | None
    internal_transfers: Amount | None
    net_cash_flow: Amount | None
    transaction_count: Count
    inflow_count: Count
    outflow_count: Count
    internal_transfer_count: Count


def scoped_cash_flow_rows(session: Session, subject_id: str, period: CashFlowQuery):
    """Build the unpaginated ledger scope shared by the two demo read summaries."""
    try:
        cairo = ZoneInfo('Africa/Cairo')
    except ZoneInfoNotFoundError:
        raise ServiceUnavailable('Cairo time zone unavailable') from None
    try:
        start = datetime.combine(period.start, time.min, cairo).astimezone(timezone.utc)
        end = datetime.combine(period.end, time.min, cairo).astimezone(timezone.utc)
    except OverflowError:
        raise InvalidInputError() from None

    bank = DemoBanking(session, subject_id)
    tx = DemoTransaction
    source = aliased(DemoAccount)
    destination = aliased(DemoAccount)
    owned_source = source.id.is_not(None)
    owned_destination = destination.id.is_not(None)
    with session.no_autoflush:
        if not bank.verified():
            raise PermissionDenied()
        scope = or_(owned_source, owned_destination)
        if period.account_id is not None:
            account = bank.account(period.account_id)
            scope = scope & or_(tx.source_id == account.id, tx.destination_id == account.id)

    return (
        select(
            tx.id,
            tx.amount,
            tx.source_id.is_not(None).label('has_source'),
            owned_source.label('owned_source'),
            owned_destination.label('owned_destination'),
        )
        .select_from(tx)
        .outerjoin(source, (source.id == tx.source_id) & (source.owner_id == bank.owner))
        .outerjoin(destination, (destination.id == tx.destination_id) & (destination.owner_id == bank.owner))
        .where(scope, tx.created_at >= start, tx.created_at < end)
        .subquery()
    )


def summarize_cash_flow(session: Session, subject_id: str, period: CashFlowQuery) -> CashFlowSummary:
    """Sum each ledger row once, classifying internal transfers by owner on both ends."""
    rows = scoped_cash_flow_rows(session, subject_id, period)
    inflow = rows.c.owned_destination & ~rows.c.owned_source
    outflow = rows.c.owned_source & ~rows.c.owned_destination
    internal = rows.c.owned_source & rows.c.owned_destination

    with session.no_autoflush:
        totals = session.execute(
            select(
                func.count().label('transaction_count'),
                func.count().filter(inflow).label('inflow_count'),
                func.count().filter(outflow).label('outflow_count'),
                func.count().filter(internal).label('internal_transfer_count'),
                func.coalesce(func.sum(rows.c.amount).filter(inflow), 0).label('inflows'),
                func.coalesce(func.sum(rows.c.amount).filter(outflow), 0).label('outflows'),
                func.coalesce(func.sum(rows.c.amount).filter(internal), 0).label('internal_transfers'),
            )
            .select_from(rows)
        ).one()

    available = totals.transaction_count > 0
    return CashFlowSummary(
        start=period.start,
        end=period.end,
        account_scope='single_account' if period.account_id is not None else 'all_owned',
        availability='available' if available else 'no_transactions',
        inflows=money(totals.inflows) if available else None,
        outflows=money(totals.outflows) if available else None,
        internal_transfers=money(totals.internal_transfers) if available else None,
        net_cash_flow=money(totals.inflows - totals.outflows) if available else None,
        transaction_count=totals.transaction_count,
        inflow_count=totals.inflow_count,
        outflow_count=totals.outflow_count,
        internal_transfer_count=totals.internal_transfer_count,
    )
