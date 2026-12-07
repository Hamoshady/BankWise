"""Deterministic financial intelligence over an authenticated EGP ledger scope."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_EVEN
from statistics import median
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from bankwise.agents.banking import money
from bankwise.agents.cash_flow import CashFlowQuery, scoped_cash_flow_rows
from bankwise.agents.cash_movement import FlowDirection, MovementType, SpendingPurpose, classify_movement
from bankwise.core.errors import InvalidInputError, ServiceUnavailable
from bankwise.database.models import DemoDeposit, DemoTransaction

ZERO = Decimal('0.00')
CENT = Decimal('0.01')
UNKNOWN = SpendingPurpose.UNKNOWN_PURPOSE
ADJUSTMENTS = {MovementType.VERIFIED_REFUND, MovementType.VERIFIED_REVERSAL}


@dataclass(frozen=True)
class Rules:
    version: Literal['1.0.0'] = '1.0.0'
    history_months: int = 6
    min_budget_months: int = 3
    min_baseline_rows: int = 8
    min_anomaly_days: int = 90
    recurring_occurrences: int = 3
    interval_tolerance_days: int = 2
    amount_tolerance: Decimal = Decimal('0.10')
    anomaly_multiplier: Decimal = Decimal('3')
    minimum_deviation: Decimal = Decimal('25.00')


DEFAULT_RULES = Rules()


@dataclass(frozen=True)
class Movement:
    """Normalized trusted evidence. Free text and counterparty identifiers are omitted."""
    evidence_id: str
    day: date
    amount: Decimal
    direction: FlowDirection
    kind: MovementType
    verified_purpose: SpendingPurpose = UNKNOWN
    verified_payee_key: str | None = None
    verified_original_id: str | None = None
    verified_income: bool = False


@dataclass(frozen=True)
class Ledger:
    start: date
    end: date
    movements: tuple[Movement, ...]
    complete: bool


class Insight(BaseModel):
    metric: str
    value: Decimal | None
    currency: Literal['EGP'] = 'EGP'
    period: tuple[date, date]
    evidence_ids: tuple[str, ...]
    methodology: str
    sufficiency: Literal['observed', 'complete', 'insufficient']
    comparison_amount: Decimal | None = None


class Recurrence(BaseModel):
    status: Literal['DETECTED', 'PROBABLE', 'NOT_RECURRING']
    cadence: Literal['weekly', 'biweekly', 'monthly'] | None
    evidence_ids: tuple[str, ...]
    intervals: tuple[int, ...]
    amount_variation: Decimal
    last_observed: date
    expected_next: date | None
    missing_expected_occurrences: int | None
    amount_changed: bool
    confidence: Literal['high', 'moderate', 'low']
    limitations: str


class Anomaly(BaseModel):
    observed: Decimal
    baseline: Decimal
    deviation: Decimal
    method: str
    historical_window: tuple[date, date]
    evidence_ids: tuple[str, ...]
    baseline_evidence_ids: tuple[str, ...]
    unit: Literal['EGP', 'transactions'] = 'EGP'
    confidence: Literal['moderate'] = 'moderate'
    evidence_sufficiency: Literal['sufficient'] = 'sufficient'


class Budget(BaseModel):
    status: Literal['suggested', 'insufficient_evidence']
    period: tuple[date, date]
    scenarios: dict[str, dict[SpendingPurpose, Decimal]]
    average: dict[SpendingPurpose, Decimal]
    median: dict[SpendingPurpose, Decimal]
    verified_income: Decimal | None
    historical_outflow: Decimal | None
    historical_reconciled_cash_flow: Decimal | None
    recurring_obligations: tuple[tuple[str, ...], ...]
    remaining: dict[SpendingPurpose, Decimal]
    progress: dict[SpendingPurpose, Decimal | None]
    projected: dict[SpendingPurpose, Decimal]
    evidence_ids: tuple[str, ...]
    assumptions: tuple[str, ...]


class Recommendation(BaseModel):
    recommendation_id: str
    category: str
    priority: int
    explanation: dict[Literal['en', 'ar'], str]
    next_step: dict[Literal['en', 'ar'], str]
    evidence_ids: tuple[str, ...]
    period: tuple[date, date]
    expected_benefit: Decimal | None = None
    assumptions: tuple[str, ...]
    confidence: Literal['observed', 'moderate']
    limitations: tuple[str, ...]


class IntelligenceReport(BaseModel):
    rules_version: str
    currency: Literal['EGP'] = 'EGP'
    timezone: Literal['Africa/Cairo'] = 'Africa/Cairo'
    period: tuple[date, date]
    account_scope: Literal['all_owned', 'single_account']
    spending: tuple[Insight, ...]
    recurring_status: Literal['evaluated', 'insufficient_evidence']
    recurring: tuple[Recurrence, ...]
    anomaly_status: Literal['evaluated', 'insufficient_evidence']
    anomalies: tuple[Anomaly, ...]
    budget: Budget
    recommendation_status: Literal['available', 'insufficient_evidence', 'no_eligible_recommendations']
    recommendations: tuple[Recommendation, ...]


def _month(day: date, offset: int = 0) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + offset, 12)
    return date(year, month + 1, 1)


def _history_start(period: CashFlowQuery, rules: Rules) -> date:
    try:
        return _month(period.start, -rules.history_months)
    except ValueError:
        raise InvalidInputError() from None


def _ledger(session: Session, subject: str, period: CashFlowQuery, start: date) -> Ledger:
    """Borrow the accepted Cairo and ownership query, adding dates and receipt evidence."""
    scope = scoped_cash_flow_rows(session, subject, CashFlowQuery(
        start=start, end=period.end, account_id=period.account_id,
    ))
    try:
        cairo = ZoneInfo('Africa/Cairo')
    except ZoneInfoNotFoundError:
        raise ServiceUnavailable('Cairo time zone unavailable') from None
    query = (
        select(scope, DemoTransaction.created_at, DemoDeposit.transaction_id.is_not(None).label('receipt'))
        .join(DemoTransaction, DemoTransaction.id == scope.c.id)
        .outerjoin(DemoDeposit, DemoDeposit.transaction_id == scope.c.id)
        .order_by(DemoTransaction.created_at, scope.c.id)
    )
    movements = []
    with session.no_autoflush:
        for row in session.execute(query):
            direction = ('owner_internal' if row.owned_source and row.owned_destination else
                         'external_outflow' if row.owned_source else 'external_inflow')
            decision = classify_movement(direction, has_source=row.has_source, treasury_receipt=row.receipt)
            timestamp = row.created_at
            if timestamp.tzinfo is None:  # SQLite's synthetic fixtures store UTC without an offset.
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            movements.append(Movement(
                str(row.id), timestamp.astimezone(cairo).date(), Decimal(money(row.amount)), direction,
                decision.movement_type, decision.spending_purpose,
            ))
    return Ledger(start, period.end, tuple(movements), complete=False)


def _ids(rows):
    return tuple(row.evidence_id for row in rows)


def _total(rows):
    return sum((row.amount for row in rows), ZERO)


def _purpose(row: Movement) -> SpendingPurpose:
    return UNKNOWN if row.verified_purpose == SpendingPurpose.NOT_APPLICABLE else row.verified_purpose


def _purchase_candidates(rows):
    return tuple(row for row in rows if row.direction == 'external_outflow' and row.kind not in ADJUSTMENTS)


def _verified_credits(rows, originals):
    credits = {}
    remaining = {}
    for row in rows:
        if row.kind not in ADJUSTMENTS or row.direction != 'external_inflow':
            continue
        original = originals.get(row.verified_original_id)
        if (original is None or original.day > row.day or original.direction != 'external_outflow'
                or original.kind in ADJUSTMENTS):
            continue
        remaining.setdefault(original.evidence_id, original.amount)
        credit = min(remaining[original.evidence_id], row.amount)
        remaining[original.evidence_id] -= credit
        if credit:
            credits[row.evidence_id] = (original, credit)
    return credits


def _category_totals(rows, credits):
    categories = defaultdict(lambda: ZERO)
    evidence = defaultdict(list)
    for row in _purchase_candidates(rows):
        category = _purpose(row)
        categories[category] += row.amount
        evidence[category].append(row)
    for row in rows:
        if row.evidence_id in credits:
            original, credit = credits[row.evidence_id]
            category = _purpose(original)
            categories[category] -= credit
            evidence[category].extend((original, row))
    return dict(categories), evidence


def _insight(name, value, interval, rows, method, complete=False):
    return Insight(metric=name, value=value, period=interval, evidence_ids=tuple(dict.fromkeys(_ids(rows))),
                   methodology=method, sufficiency='insufficient' if value is None else
                   'complete' if complete else 'observed')


def _spending(ledger, interval, selected, credits):
    result = []
    for name, direction in (('inflows', 'external_inflow'), ('outflows', 'external_outflow'),
                            ('internal_transfers', 'owner_internal')):
        group = tuple(row for row in selected if row.direction == direction)
        result.append(_insight(name, _total(group) if selected else None, interval, group,
                               'Sum of attributed ledger movements', ledger.complete))
    inflow, outflow = result[:2]
    result.append(_insight('net_cash_flow', inflow.value - outflow.value if selected else None, interval,
                           [r for r in selected if r.direction != 'owner_internal'],
                           'External inflows less external outflows', ledger.complete))
    for label, kinds in (('verified_treasury_deposits', {MovementType.VERIFIED_TREASURY_DEPOSIT}),
                         ('verified_adjustments_gross', ADJUSTMENTS)):
        group = [r for r in selected if r.kind in kinds]
        result.append(_insight(label, _total(group) if selected else None, interval, group,
                               'Gross total for verified movement types', ledger.complete))
    totals, evidence = _category_totals(selected, credits)
    for category in sorted(set(totals) | {UNKNOWN}, key=str):
        result.append(_insight(f'purpose.{category.value}', totals.get(category, ZERO) if selected else None,
                               interval, evidence[category], 'Net candidate outflows with verified linked credits'))
    known = [c for c, amount in totals.items() if c != UNKNOWN and amount > ZERO]
    if known:
        dominant = max(sorted(known, key=str), key=totals.__getitem__)
        positive = [category for category in totals if totals[category] > ZERO]
        denominator = sum((totals[category] for category in positive), ZERO)
        result.append(_insight(
            f'dominant.{dominant.value}', totals[dominant], interval,
            (row for category in positive for row in evidence[category]),
            'Largest verified category relative to all positive net candidate outflows',
        ).model_copy(update={'comparison_amount': denominator}))
    candidates = _purchase_candidates(selected)
    for label, bucket in (
        ('day', lambda d: d), ('week', lambda d: d - timedelta(days=d.weekday())), ('month', _month),
    ):
        groups = defaultdict(list)
        for row in candidates:
            groups[bucket(row.day)].append(row)
        for start, group in sorted(groups.items()):
            end = _month(start, 1) if label == 'month' else start + timedelta(days=7 if label == 'week' else 1)
            result.append(_insight(f'gross_outflow.{label}', _total(group),
                                   (max(start, interval[0]), min(end, interval[1])), group,
                                   'Observed gross candidate outflows in occupied local calendar buckets'))
    start, end = interval
    if start.day == end.day == 1 and _month(start, 1) == end and ledger.complete:
        previous_start = _month(start, -1)
        previous = _purchase_candidates(row for row in ledger.movements if previous_start <= row.day < start)
        if previous_start >= ledger.start:
            result.append(_insight('month_over_month_gross_outflow_change', _total(candidates) - _total(previous),
                                   (previous_start, end), (*previous, *candidates),
                                   'Difference across two equivalent complete Cairo calendar months', True))
    return tuple(result)


def _cadence(left, right, days, tolerance):
    if days == 30:
        month = _month(left, 1)
        month_end = _month(month, 1) - timedelta(days=1)
        expected = month.replace(day=min(left.day, month_end.day))
        anchored = left == month - timedelta(days=1) and abs((right - month_end).days) <= tolerance
        return anchored or abs((right - expected).days) <= tolerance
    return abs((right - left).days - days) <= tolerance


def _expected(day, days):
    if days != 30:
        return day + timedelta(days=days)
    next_month = _month(day, 1)
    month_end = _month(day, 2) - timedelta(days=1)
    if day == next_month - timedelta(days=1):
        return month_end
    return next_month.replace(day=min(day.day, month_end.day))


def _recurring(ledger, rules):
    payees = defaultdict(list)
    for row in _purchase_candidates(ledger.movements):
        if row.verified_payee_key:
            payees[row.verified_payee_key].append(row)

    result = []
    for group in payees.values():
        if len(group) < rules.recurring_occurrences:
            continue
        neighbours = tuple(zip(group, group[1:]))
        intervals = tuple((right.day - left.day).days for left, right in neighbours)
        cadence = next(((name, days) for name, days in (('weekly', 7), ('biweekly', 14), ('monthly', 30))
                        if all(_cadence(left.day, right.day, days, rules.interval_tolerance_days)
                               for left, right in neighbours)), None)
        variation = max(row.amount for row in group) - min(row.amount for row in group)
        similar = variation <= median(row.amount for row in group) * rules.amount_tolerance
        last = group[-1].day
        expected = _expected(last, cadence[1]) if cadence and ledger.complete and similar else None
        missing = None
        if expected:
            missing = 0
            occurrence = expected
            while occurrence + timedelta(days=rules.interval_tolerance_days) < ledger.end:
                missing += 1
                occurrence = _expected(occurrence, cadence[1])
        status = ('NOT_RECURRING' if not cadence else 'DETECTED' if expected and not missing else 'PROBABLE')
        result.append(Recurrence(
            status=status, cadence=cadence[0] if cadence else None, evidence_ids=_ids(group),
            intervals=intervals, amount_variation=variation, last_observed=last,
            expected_next=expected if status == 'DETECTED' else None, missing_expected_occurrences=missing,
            amount_changed=abs(group[-1].amount - group[-2].amount) > group[-2].amount * rules.amount_tolerance,
            confidence={'DETECTED': 'high', 'PROBABLE': 'moderate', 'NOT_RECURRING': 'low'}[status],
            limitations='Observed payee and cadence evidence. A recurring payment may have several explanations.',
        ))
    return tuple(result)


def _robust(values, rules):
    center = median(values)
    mad = median(abs(value - center) for value in values)
    ordered = sorted(values)
    half = len(ordered) // 2
    lower, upper = median(ordered[:half]), median(ordered[-half:])
    fence = max(center + rules.anomaly_multiplier * mad, upper + Decimal('1.5') * (upper - lower))
    return center, max(fence, center + rules.minimum_deviation)


def _anomalies(ledger, interval, selected, rules):
    window = (ledger.start, interval[0])
    if (interval[0] - ledger.start).days < rules.min_anomaly_days:
        return 'insufficient_evidence', ()
    prior = _purchase_candidates(row for row in ledger.movements if row.day < interval[0])
    if (len(prior) < rules.min_baseline_rows or (prior[-1].day - prior[0].day).days < rules.min_anomaly_days):
        return 'insufficient_evidence', ()
    by_purpose = defaultdict(list)
    for row in prior:
        by_purpose[_purpose(row)].append(row)
    overall = _robust([row.amount for row in prior], rules)
    category_baselines = {
        purpose: _robust([row.amount for row in peers], rules)
        for purpose, peers in by_purpose.items() if purpose != UNKNOWN and len(peers) >= rules.min_baseline_rows
    }
    result = []
    for row in _purchase_candidates(selected):
        purpose = _purpose(row)
        specific = purpose in category_baselines
        baseline_rows = by_purpose[purpose] if specific else prior
        center, fence = category_baselines.get(purpose, overall)
        if row.amount > fence:
            result.append(Anomaly(
                observed=row.amount, baseline=center, deviation=row.amount - center,
                method=('verified purpose' if specific else 'all candidate outflows') + ' median/MAD and IQR',
                historical_window=window, evidence_ids=(row.evidence_id,), baseline_evidence_ids=_ids(baseline_rows),
            ))
    if ledger.complete and interval[0].day == interval[1].day == 1 and _month(interval[0], 1) == interval[1]:
        groups = defaultdict(list)
        for row in prior:
            groups[_month(row.day)].append(row)
        months = []
        month = _month(ledger.start)
        if month != ledger.start:
            month = _month(month, 1)
        while month < interval[0]:
            months.append(groups[month])
            month = _month(month, 1)
        current = _purchase_candidates(selected)
        if len(months) >= 3 and current:
            for method, unit, observed, values, minimum in (
                ('monthly transaction frequency', 'transactions', Decimal(len(current)),
                 [Decimal(len(g)) for g in months], Decimal(3)),
                ('monthly gross outflow', 'EGP', _total(current), [_total(g) for g in months], rules.minimum_deviation),
            ):
                center = median(values)
                mad = median(abs(value - center) for value in values)
                if observed > center + max(minimum, rules.anomaly_multiplier * mad):
                    result.append(Anomaly(observed=observed, baseline=center, deviation=observed - center,
                                          method=method, unit=unit, historical_window=window, evidence_ids=_ids(current),
                                          baseline_evidence_ids=_ids(prior)))
    return 'evaluated', tuple(result)


def _rounded(value):
    return value.quantize(CENT, rounding=ROUND_HALF_EVEN)


def _budget(ledger, interval, selected, credits, recurring, rules):
    start, end = interval
    groups = defaultdict(list)
    for row in ledger.movements:
        if row.day < _month(start):
            groups[_month(row.day)].append(row)
    months = []
    month = _month(ledger.start)
    if month != ledger.start:
        month = _month(month, 1)
    while month < _month(start):
        months.append(groups[month])
        month = _month(month, 1)
    all_history = tuple(row for group in months for row in group)
    categories = [_category_totals(group, credits)[0] for group in months]
    purposes = sorted({purpose for totals in categories for purpose in totals}, key=str)
    samples = {purpose: [max(ZERO, values.get(purpose, ZERO)) for values in categories] for purpose in purposes}
    average = {purpose: _rounded(sum(values, ZERO) / len(values)) for purpose, values in samples.items()}
    medians = {purpose: _rounded(median(values)) for purpose, values in samples.items()}
    incomes = [_total(r for r in group if r.verified_income and r.direction == 'external_inflow'
                      and r.kind == MovementType.EXTERNAL_INFLOW) for group in months]
    complete = ledger.complete and len(months) >= rules.min_budget_months
    supported_income = min(incomes) if complete and all(incomes) else None
    historical_outflow = _rounded(sum((_total(r for r in g if r.direction == 'external_outflow')
                                       for g in months), ZERO) / len(months)) if complete else None
    historical_net = _rounded(sum((r.amount if r.direction == 'external_inflow' else -r.amount
                                   for r in all_history if r.direction != 'owner_internal'), ZERO)
                              / len(months)) if complete else None
    obligations = []
    by_id = {row.evidence_id: row for row in ledger.movements}
    minimums = defaultdict(lambda: ZERO)
    for item in recurring:
        if item.status != 'DETECTED':
            continue
        obligations.append(item.evidence_ids)
        last = by_id[item.evidence_ids[-1]]
        # Upper monthly occurrence counts supported by the cadence.
        minimums[_purpose(last)] += last.amount * {'monthly': 1, 'weekly': 5, 'biweekly': 3}[item.cadence]
    scenarios = {}
    if supported_income is not None and samples:
        # Existing average outflow also includes any cash movements outside candidate spending.
        if historical_outflow <= supported_income:
            for name, factor in (('conservative', Decimal('0.90')), ('balanced', Decimal('1.00')),
                                 ('flexible', Decimal('1.10'))):
                proposal = {purpose: max(minimums[purpose], _rounded(medians.get(purpose, ZERO) * factor))
                            for purpose in sorted(set(purposes) | set(minimums), key=str)}
                noncandidate = max((_total(r for r in group if r.direction == 'external_outflow'
                                            and r.kind in ADJUSTMENTS) for group in months), default=ZERO)
                if sum(proposal.values(), noncandidate) <= supported_income:
                    scenarios[name] = proposal
    current, _ = _category_totals(selected, credits)
    balanced = scenarios.get('balanced', {})
    month_aligned = start.day == 1 and end <= _month(start, 1)
    remaining = {purpose: limit - current.get(purpose, ZERO) for purpose, limit in balanced.items()} if month_aligned else {}
    progress = {purpose: (current.get(purpose, ZERO) / limit if limit else None)
                for purpose, limit in balanced.items()} if month_aligned else {}
    elapsed = (end - start).days
    days = (_month(start, 1) - start).days
    projected = {purpose: _rounded(amount * days / elapsed) for purpose, amount in current.items()
                 if amount >= ZERO} if complete and month_aligned and 14 <= elapsed < days and scenarios else {}
    return Budget(
        status='suggested' if scenarios else 'insufficient_evidence', period=interval, scenarios=scenarios,
        average=average if complete else {}, median=medians if complete else {}, verified_income=supported_income,
        historical_outflow=historical_outflow, historical_reconciled_cash_flow=historical_net,
        recurring_obligations=tuple(obligations), remaining=remaining, progress=progress, projected=projected,
        evidence_ids=tuple(dict.fromkeys((*_ids(all_history), *_ids(selected), *(i for group in obligations for i in group)))),
        assumptions=('Suggested monthly targets without stored commitments.',
                     'The income ceiling is the lowest verified income across complete observed months.',
                     'Partial-month projection assumes the observed daily rate continues and is an estimate.',
                     'Unknown-purpose candidate outflows remain unallocated.'),
    )


# Code-owned bilingual templates never interpolate untrusted text or invoke an action.
_TEMPLATES = {
    'outflow_awareness': (('Some outgoing movements have unknown purpose.', 'بعض الحركات الصادرة غير معروفة الغرض.'),
                          ('Review those entries in your statement.', 'راجع هذه الحركات في كشف الحساب.')),
    'cash_flow': (('Outflows exceeded inflows in the selected period.', 'تجاوز الصادر الوارد في الفترة المحددة.'),
                  ('Compare the timing of incoming and outgoing movements.', 'قارن توقيت الحركات الواردة والصادرة.')),
    'concentration': (('One verified category leads observed spending.', 'تتصدر فئة موثقة الإنفاق المرصود.'),
                      ('Review the leading category in the breakdown.', 'راجع الفئة المتصدرة في تفاصيل التصنيف.')),
    'recurring_review': (('A payee has a recurring pattern in the ledger.', 'يظهر نمط متكرر لجهة دفع في السجل.'),
                         ('Review the observed schedule in your statement.', 'راجع الجدول المرصود في كشف الحساب.')),
    'unusual_review': (('An observed amount differs from its historical baseline.', 'يختلف مبلغ مرصود عن مستواه التاريخي.'),
                       ('Review the movement and its comparison period.', 'راجع الحركة وفترة المقارنة.')),
    'budget_review': (('Historical evidence supports a suggested budget.', 'تدعم البيانات التاريخية ميزانية مقترحة.'),
                      ('Review the suggested amounts before deciding on targets.', 'راجع المبالغ المقترحة قبل اختيار الأهداف.')),
}


def _recommend(interval, spending, recurring, anomalies, budget):
    candidates = []
    for item in spending:
        if not item.evidence_ids or item.value is None:
            continue
        if item.metric == 'purpose.UNKNOWN_PURPOSE' and item.value > ZERO:
            candidates.append((30, 'outflow_awareness', item.evidence_ids, 'observed'))
        elif item.metric == 'net_cash_flow' and item.value < ZERO:
            candidates.append((20, 'cash_flow', item.evidence_ids, 'observed'))
        elif item.metric.startswith('dominant.'):
            candidates.append((35, 'concentration', item.evidence_ids, 'observed'))
    if anomalies:
        candidates.append((10, 'unusual_review', anomalies[0].evidence_ids + anomalies[0].baseline_evidence_ids, 'moderate'))
    supported = next((item for item in recurring if item.status == 'DETECTED'), None)
    if supported:
        candidates.append((25, 'recurring_review', supported.evidence_ids, 'moderate'))
    if budget.scenarios:
        candidates.append((40, 'budget_review', budget.evidence_ids, 'moderate'))
    recommendations = []
    for priority, key, evidence, confidence in sorted(candidates):
        explanation, action = _TEMPLATES[key]
        recommendations.append(Recommendation(
            recommendation_id=f'FA03-{key}', category=key, priority=priority,
            explanation=dict(zip(('en', 'ar'), explanation)), next_step=dict(zip(('en', 'ar'), action)),
            evidence_ids=tuple(dict.fromkeys(evidence)), period=interval, confidence=confidence,
            assumptions=('Based on the selected owner-scoped evidence and historical window.',),
            limitations=('Review guidance only. No savings estimate or banking action.',),
        ))
    return tuple(recommendations)


def analyze_ledger(ledger: Ledger, period: CashFlowQuery, rules: Rules = DEFAULT_RULES) -> IntelligenceReport:
    """Evaluate an already normalized, authorized ledger with no external side effects."""
    if (not ledger.start <= period.start < period.end <= ledger.end
            or ledger.start.year < 2 or period.end.year > 9998):
        raise InvalidInputError()
    unique = {}
    for row in ledger.movements:
        if (not ledger.start <= row.day < ledger.end or not row.amount.is_finite() or row.amount <= ZERO
                or row.amount.as_tuple().exponent < -2):
            raise InvalidInputError()
        if row.evidence_id in unique and unique[row.evidence_id] != row:
            raise InvalidInputError()
        unique[row.evidence_id] = row
    # Cap the information available for any analysis at the selected exclusive boundary.
    rows = tuple(sorted((row for row in unique.values() if row.day < period.end),
                        key=lambda row: (row.day, row.evidence_id)))
    ledger = Ledger(ledger.start, period.end, rows, ledger.complete)
    selected = tuple(row for row in rows if period.start <= row.day)
    interval = (period.start, period.end)
    originals = {row.evidence_id: row for row in rows}
    credits = _verified_credits(rows, originals)
    spending = _spending(ledger, interval, selected, credits)
    recurring = _recurring(ledger, rules)
    anomaly_status, anomalies = _anomalies(ledger, interval, selected, rules)
    budget = _budget(ledger, interval, selected, credits, recurring, rules)
    recommendations = _recommend(interval, spending, recurring, anomalies, budget)
    return IntelligenceReport(
        rules_version=rules.version, period=interval,
        account_scope='single_account' if period.account_id else 'all_owned', spending=spending,
        recurring_status='evaluated' if recurring else 'insufficient_evidence', recurring=recurring,
        anomaly_status=anomaly_status, anomalies=anomalies, budget=budget,
        recommendation_status=('available' if recommendations else 'no_eligible_recommendations'
                               if selected and ledger.complete else 'insufficient_evidence'),
        recommendations=recommendations,
    )


def summarize_financial_intelligence(session: Session, subject_id: str, period: CashFlowQuery) -> IntelligenceReport:
    """Application entry point. Use the subject from the authenticated security context."""
    return analyze_ledger(_ledger(session, subject_id, period, _history_start(period, DEFAULT_RULES)), period)
