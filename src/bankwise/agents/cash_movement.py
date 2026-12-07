"""Versioned structural classifications and exact rollups for the EGP demo ledger."""
from collections import Counter
from decimal import Decimal
from enum import Enum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from bankwise.agents.banking import money
from bankwise.agents.cash_flow import Amount, CashFlowQuery, CashFlowSummary, Count, scoped_cash_flow_rows
from bankwise.database.models import DemoDeposit

TAXONOMY_VERSION = '1.0.0'
ZERO = Decimal('0.00')


class MovementType(str, Enum):
    EXTERNAL_INFLOW = 'EXTERNAL_INFLOW'
    EXTERNAL_OUTFLOW = 'EXTERNAL_OUTFLOW'
    INTERNAL_TRANSFER = 'INTERNAL_TRANSFER'
    VERIFIED_TREASURY_DEPOSIT = 'VERIFIED_TREASURY_DEPOSIT'
    VERIFIED_REFUND = 'VERIFIED_REFUND'
    VERIFIED_REVERSAL = 'VERIFIED_REVERSAL'
    UNKNOWN_MOVEMENT = 'UNKNOWN_MOVEMENT'


class SpendingPurpose(str, Enum):
    FOOD_GROCERIES = 'FOOD_GROCERIES'
    TRANSPORTATION = 'TRANSPORTATION'
    SHOPPING = 'SHOPPING'
    BILLS_UTILITIES = 'BILLS_UTILITIES'
    HEALTHCARE = 'HEALTHCARE'
    ENTERTAINMENT = 'ENTERTAINMENT'
    OTHER = 'OTHER'
    UNKNOWN_PURPOSE = 'UNKNOWN_PURPOSE'
    NOT_APPLICABLE = 'NOT_APPLICABLE'


FlowDirection = Literal['external_inflow', 'external_outflow', 'owner_internal']


class VerifiedAdjustment(BaseModel):
    """Trusted source evidence only. No demo adapter or HTTP input populates this."""

    movement_type: Literal[MovementType.VERIFIED_REFUND, MovementType.VERIFIED_REVERSAL]
    # A source adapter must verify the original's ownership, currency and lineage first.
    verified_original_id: UUID | None = None


class MovementClassification(BaseModel):
    model_config = ConfigDict(frozen=True)

    movement_type: MovementType
    spending_purpose: SpendingPurpose = SpendingPurpose.UNKNOWN_PURPOSE
    rule_id: str
    taxonomy_version: str = TAXONOMY_VERSION
    evidence_source: Literal['ledger_endpoints', 'treasury_receipt', 'verified_adjustment', 'insufficient_evidence']
    verification_status: Literal['verified', 'unknown'] = 'verified'
    original_link_status: Literal['verified', 'unverified', 'not_applicable'] = 'not_applicable'
    explanation: str


def classify_movement(
    direction: FlowDirection | None,
    *,
    has_source: bool,
    treasury_receipt: bool,
    adjustment: VerifiedAdjustment | None = None,
) -> MovementClassification:
    """Classify only facts verified by the ledger adapter, never descriptive strings."""
    if direction is None or (treasury_receipt and (direction != 'external_inflow' or has_source or adjustment)):
        return MovementClassification(
            movement_type=MovementType.UNKNOWN_MOVEMENT, rule_id='CM-UNKNOWN',
            evidence_source='insufficient_evidence', verification_status='unknown',
            explanation='Ownership evidence is missing or receipt evidence conflicts with the movement.',
        )
    if direction == 'owner_internal':
        return MovementClassification(
            movement_type=MovementType.INTERNAL_TRANSFER, spending_purpose=SpendingPurpose.NOT_APPLICABLE,
            rule_id='CM-INTERNAL', evidence_source='ledger_endpoints',
            explanation='Both ledger accounts belong to the authenticated customer.',
        )
    if adjustment is not None:
        linked = adjustment.verified_original_id is not None
        return MovementClassification(
            movement_type=adjustment.movement_type,
            rule_id='CM-ADJUSTMENT-LINKED' if linked else 'CM-ADJUSTMENT-UNLINKED',
            evidence_source='verified_adjustment',
            original_link_status='verified' if linked else 'unverified',
            explanation=(
                'The source verified the adjustment and original linkage. Spending purpose is unknown.'
                if linked else 'The source verified the adjustment. Original linkage and spending purpose are unknown.'
            ),
        )
    if treasury_receipt:
        return MovementClassification(
            movement_type=MovementType.VERIFIED_TREASURY_DEPOSIT, spending_purpose=SpendingPurpose.NOT_APPLICABLE,
            rule_id='CM-TREASURY', evidence_source='treasury_receipt',
            explanation='An incoming ledger entry with no source account is linked to a treasury deposit receipt.',
        )
    if direction == 'external_inflow':
        return MovementClassification(
            movement_type=MovementType.EXTERNAL_INFLOW, rule_id='CM-INFLOW', evidence_source='ledger_endpoints',
            explanation='Only the destination is owned by the customer. Spending purpose is unknown.',
        )
    return MovementClassification(
        movement_type=MovementType.EXTERNAL_OUTFLOW, rule_id='CM-OUTFLOW', evidence_source='ledger_endpoints',
        explanation='Only the source is owned by the customer. Spending purpose is unknown.',
    )


class MovementBucket(MovementClassification):
    direction: FlowDirection
    transaction_count: Count
    amount: Amount


class ClassificationCoverage(BaseModel):
    # Counts and denominator expose exact rates without rounding or empty-period ambiguity.
    eligible_count: Count
    classified_movement_count: Count
    verified_movement_count: Count
    unknown_movement_count: Count
    unknown_purpose_count: Count


class CashMovementSummary(CashFlowSummary):
    taxonomy_version: str = TAXONOMY_VERSION
    movements: list[MovementBucket]
    verified_treasury_deposits: Amount | None
    unknown_movements: Amount | None
    unknown_spending_purpose: Amount | None
    coverage: ClassificationCoverage


def summarize_cash_movements(session: Session, subject_id: str, period: CashFlowQuery) -> CashMovementSummary:
    rows = scoped_cash_flow_rows(session, subject_id, period)
    receipt = DemoDeposit.transaction_id.is_not(None).label('treasury_receipt')
    evidence = (rows.c.owned_source, rows.c.owned_destination, rows.c.has_source, receipt)
    with session.no_autoflush:
        groups = session.execute(
            select(*evidence, func.count().label('entry_count'), func.sum(rows.c.amount).label('minor_units'))
            .select_from(rows)
            .outerjoin(DemoDeposit, DemoDeposit.transaction_id == rows.c.id)
            .group_by(*evidence)
        ).all()

    counts = Counter()
    amounts = Counter()
    bucket_counts = Counter()
    bucket_amounts = Counter()
    for group in groups:
        if group.owned_source and group.owned_destination:
            direction = 'owner_internal'
        elif group.owned_source:
            direction = 'external_outflow'
        else:
            direction = 'external_inflow'

        decision = classify_movement(direction, has_source=group.has_source, treasury_receipt=group.treasury_receipt)
        key = (direction, decision)
        bucket_counts[key] += group.entry_count
        bucket_amounts[key] += int(group.minor_units)
        counts[direction] += group.entry_count
        amounts[direction] += int(group.minor_units)

    movements = [
        MovementBucket(
            **decision.model_dump(),
            direction=direction,
            transaction_count=bucket_counts[(direction, decision)],
            amount=money(bucket_amounts[(direction, decision)]),
        )
        for direction, decision in sorted(bucket_counts, key=lambda key: (key[0], key[1].rule_id))
    ]
    total = sum(counts.values())
    unknown = [bucket for bucket in movements if bucket.movement_type == MovementType.UNKNOWN_MOVEMENT]
    unknown_purpose = [bucket for bucket in movements if bucket.spending_purpose == SpendingPurpose.UNKNOWN_PURPOSE]
    treasury = [bucket for bucket in movements if bucket.movement_type == MovementType.VERIFIED_TREASURY_DEPOSIT]
    unknown_count = sum(bucket.transaction_count for bucket in unknown)
    return CashMovementSummary(
        start=period.start,
        end=period.end,
        account_scope='single_account' if period.account_id is not None else 'all_owned',
        availability='available' if total else 'no_transactions',
        inflows=money(amounts['external_inflow']) if total else None,
        outflows=money(amounts['external_outflow']) if total else None,
        internal_transfers=money(amounts['owner_internal']) if total else None,
        net_cash_flow=money(amounts['external_inflow'] - amounts['external_outflow']) if total else None,
        transaction_count=total,
        inflow_count=counts['external_inflow'],
        outflow_count=counts['external_outflow'],
        internal_transfer_count=counts['owner_internal'],
        movements=movements,
        verified_treasury_deposits=sum((bucket.amount for bucket in treasury), ZERO) if total else None,
        unknown_movements=sum((bucket.amount for bucket in unknown), ZERO) if total else None,
        unknown_spending_purpose=sum((bucket.amount for bucket in unknown_purpose), ZERO) if total else None,
        coverage=ClassificationCoverage(
            eligible_count=total,
            classified_movement_count=total - unknown_count,
            verified_movement_count=sum(bucket.transaction_count for bucket in movements
                                        if bucket.verification_status == 'verified'),
            unknown_movement_count=unknown_count,
            unknown_purpose_count=sum(bucket.transaction_count for bucket in unknown_purpose),
        ),
    )
