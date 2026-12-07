from contextlib import contextmanager
from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from bankwise.agents.cash_flow import CashFlowQuery, CashFlowSummary, summarize_cash_flow
from bankwise.agents.cash_movement import (
    MovementType, SpendingPurpose, VerifiedAdjustment, classify_movement, summarize_cash_movements,
)
from bankwise.api.errors import install_error_handlers
from bankwise.api.routers.cash_flow import router
from bankwise.core.audit import InMemoryAuditSink
from bankwise.core.auth import AuthSettings, TokenService
from bankwise.core.config import load_rbac_policy
from bankwise.core.errors import NotFound, PermissionDenied
from bankwise.core.guard import SecurityService
from bankwise.core.pii import Sensitive
from bankwise.core.rate_limit import InMemoryRateLimiter, RateLimit
from bankwise.core.security import Authorizer, Principal
from bankwise.database.models import DemoDeposit, DemoTransaction
from test_cash_flow import DEFAULT_PERIOD, add_movements, fingerprint, ledger


@pytest.mark.parametrize(('kind', 'linked', 'rule'), [
    (MovementType.VERIFIED_REFUND, True, 'CM-ADJUSTMENT-LINKED'),
    (MovementType.VERIFIED_REFUND, False, 'CM-ADJUSTMENT-UNLINKED'),
    (MovementType.VERIFIED_REVERSAL, True, 'CM-ADJUSTMENT-LINKED'),
    (MovementType.VERIFIED_REVERSAL, False, 'CM-ADJUSTMENT-UNLINKED'),
])
def test_trusted_synthetic_adjustments_preserve_type_without_guessing_purpose(kind, linked, rule):
    evidence = VerifiedAdjustment(movement_type=kind, verified_original_id=uuid4() if linked else None)
    decision = classify_movement(
        'external_inflow', has_source=True, treasury_receipt=False, adjustment=evidence,
    )
    assert decision.movement_type == kind
    assert decision.original_link_status == ('verified' if linked else 'unverified')
    assert decision.spending_purpose == SpendingPurpose.UNKNOWN_PURPOSE
    assert decision.rule_id == rule
    assert decision.evidence_source == 'verified_adjustment'
    assert decision.verification_status == 'verified'
    assert 'verified_original_id' not in decision.model_dump()


def test_no_ownership_evidence_abstains():
    decision = classify_movement(None, has_source=False, treasury_receipt=False)
    assert decision.movement_type == MovementType.UNKNOWN_MOVEMENT
    assert decision.spending_purpose == SpendingPurpose.UNKNOWN_PURPOSE
    assert decision.verification_status == 'unknown'
    assert decision.rule_id == 'CM-UNKNOWN'


def test_mixed_movements_reconcile_with_fa01_and_keep_owner_scope(ledger):
    stamp = '2026-01-16T12:00:00+00:00'
    add_movements(
        ledger, (None, ledger.a, 50000, stamp), (ledger.c, ledger.a, 30000, stamp),
        (ledger.a, ledger.b, 10000, stamp), (ledger.a, ledger.c, 3000, stamp),
        (ledger.a, ledger.c, 701, stamp), (None, ledger.c, 99900, stamp),
        (None, ledger.a, 1, stamp),
    )
    for amount in (50000, 701):
        row = ledger.session.scalar(select(DemoTransaction).where(DemoTransaction.amount == amount))
        ledger.session.add(DemoDeposit(
            id=uuid4(), transaction_id=row.id, actor_id=ledger.bob, note='synthetic note, never used',
        ))
    ledger.session.commit()
    before = fingerprint(ledger.session)
    summary = summarize_cash_movements(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
    base = summarize_cash_flow(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
    assert summary.model_dump(include=set(CashFlowSummary.model_fields)) == base.model_dump()
    assert (summary.inflows, summary.outflows, summary.net_cash_flow, summary.internal_transfers) == (
        Decimal('800.01'), Decimal('37.01'), Decimal('763.00'), Decimal('100.00'),
    )
    assert summary.verified_treasury_deposits == Decimal('500.00')
    assert summary.unknown_movements == Decimal('7.01')
    assert summary.unknown_spending_purpose == Decimal('337.02')
    assert summary.coverage.model_dump() == {
        'eligible_count': 6, 'classified_movement_count': 5, 'verified_movement_count': 5,
        'unknown_movement_count': 1, 'unknown_purpose_count': 4,
    }
    expected = {
        'CM-INFLOW': ('external_inflow', '300.01', 2, SpendingPurpose.UNKNOWN_PURPOSE),
        'CM-OUTFLOW': ('external_outflow', '30.00', 1, SpendingPurpose.UNKNOWN_PURPOSE),
        'CM-INTERNAL': ('owner_internal', '100.00', 1, SpendingPurpose.NOT_APPLICABLE),
        'CM-TREASURY': ('external_inflow', '500.00', 1, SpendingPurpose.NOT_APPLICABLE),
        'CM-UNKNOWN': ('external_outflow', '7.01', 1, SpendingPurpose.UNKNOWN_PURPOSE),
    }
    assert {
        row.rule_id: (row.direction, str(row.amount), row.transaction_count, row.spending_purpose)
        for row in summary.movements
    } == expected
    assert sum(row.amount for row in summary.movements) == Decimal('937.02')
    assert sum(row.transaction_count for row in summary.movements) == 6
    for bucket in summary.movements:
        assert bucket.taxonomy_version == summary.taxonomy_version == '1.0.0'
        assert bucket.explanation and bucket.evidence_source
        assert bucket.verification_status == ('unknown' if bucket.rule_id == 'CM-UNKNOWN' else 'verified')

    bob = summarize_cash_movements(ledger.session, str(ledger.bob), DEFAULT_PERIOD)
    assert (bob.inflows, bob.outflows, bob.internal_transfers, bob.transaction_count) == (
        Decimal('1036.01'), Decimal('300.00'), Decimal('0.00'), 4,
    )
    assert bob.verified_treasury_deposits == Decimal('0.00')
    for account in (ledger.a, ledger.b):
        period = CashFlowQuery(start=DEFAULT_PERIOD.start, end=DEFAULT_PERIOD.end, account_id=account.account_number)
        selected = summarize_cash_movements(ledger.session, str(ledger.alice), period)
        assert selected.internal_transfers == Decimal('100.00')
        assert selected.outflows == Decimal('37.01' if account == ledger.a else '0.00')
        with pytest.raises(NotFound):
            summarize_cash_movements(ledger.session, str(ledger.bob), period)
    with pytest.raises(PermissionDenied):
        summarize_cash_movements(ledger.session, str(ledger.unverified), DEFAULT_PERIOD)
    assert fingerprint(ledger.session) == before


@pytest.mark.parametrize(('start', 'end', 'utc_start', 'utc_end'), [
    ('2026-01-01', '2026-02-01', '2025-12-31T22:00:00+00:00', '2026-01-31T22:00:00+00:00'),
    ('2026-04-24', '2026-04-25', '2026-04-23T22:00:00+00:00', '2026-04-24T21:00:00+00:00'),
    ('2026-10-29', '2026-10-30', '2026-10-28T21:00:00+00:00', '2026-10-29T22:00:00+00:00'),
])
def test_cairo_boundaries(ledger, start, end, utc_start, utc_end):
    tick = timedelta(microseconds=1)
    add_movements(
        ledger, (None, ledger.a, 100, (datetime.fromisoformat(utc_start) - tick).isoformat()),
        (None, ledger.a, 200, utc_start),
        (None, ledger.a, 400, (datetime.fromisoformat(utc_end) - tick).isoformat()),
        (None, ledger.a, 800, utc_end),
    )
    result = summarize_cash_movements(ledger.session, str(ledger.alice), CashFlowQuery(start=start, end=end))
    assert result.inflows == Decimal('6.00')
    assert result.movements[0].transaction_count == 2
    assert result.movements[0].movement_type == MovementType.EXTERNAL_INFLOW


def test_full_history_and_select_only(ledger):
    add_movements(ledger, *[(ledger.a, ledger.c, 1025, '2026-01-16T12:00:00+00:00')] * 105)
    before = fingerprint(ledger.session)
    sql = []

    def record(conn, cursor, statement, parameters, context, executemany):
        sql.append(statement.lstrip().upper())

    event.listen(ledger.engine, 'before_cursor_execute', record)
    try:
        for limit in (10, 50, 100):
            assert len(ledger.session.scalars(select(DemoTransaction.id).limit(limit)).all()) == limit
            result = summarize_cash_movements(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
            assert result.transaction_count == 105
            assert result.outflows == result.unknown_spending_purpose == result.movements[0].amount == Decimal('1076.25')
        grouped = [statement for statement in sql if 'GROUP BY' in statement]
        assert len(grouped) == 3
        assert all('LIMIT' not in statement and 'OFFSET' not in statement for statement in grouped)
    finally:
        event.remove(ledger.engine, 'before_cursor_execute', record)
    assert all(statement.startswith('SELECT') for statement in sql)
    assert fingerprint(ledger.session) == before


def test_empty_and_zero_net_remain_distinct(ledger):
    empty = summarize_cash_movements(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
    assert empty.availability == 'no_transactions'
    assert not empty.movements and empty.coverage.eligible_count == 0
    assert empty.net_cash_flow is empty.unknown_movements is empty.unknown_spending_purpose is None
    stamp = '2026-01-16T12:00:00+00:00'
    add_movements(ledger, (None, ledger.a, 1, stamp), (ledger.a, ledger.c, 1, stamp))
    zero = summarize_cash_movements(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
    assert zero.availability == 'available' and zero.coverage.eligible_count == 2
    assert zero.net_cash_flow == zero.unknown_movements == Decimal('0.00')
    assert zero.unknown_spending_purpose == Decimal('0.02')


def test_http_endpoint_is_additive_guarded_and_aggregate_only(ledger):
    @contextmanager
    def db_session():
        with Session(ledger.engine) as session:
            yield session

    tokens = TokenService(AuthSettings(issuer='bankwise', audience='bankwise-api'),
                          Sensitive('test-only-cash-movement-token-signing-material'))
    sink = InMemoryAuditSink()
    security = SecurityService(tokens, Authorizer(load_rbac_policy()), InMemoryRateLimiter({
        'auth_attempt': RateLimit(5, 60), 'rag_read': RateLimit(20, 60),
    }), sink)
    app = FastAPI()
    install_error_handlers(app)
    app.include_router(router)
    app.state.database = SimpleNamespace(session=db_session)
    app.state.runtime = SimpleNamespace(service=security)
    app.state.banking_demo = True

    add_movements(ledger, (ledger.a, ledger.c, 1025, '2026-01-16T12:00:00+00:00'))
    before = fingerprint(ledger.session)
    params = {'start': '2026-01-01', 'end': '2026-02-01'}
    legacy = '/api/v1/assistant/spending'
    new = legacy + '/movements'

    def headers(owner, role='customer'):
        return {'Authorization': 'Bearer ' + tokens.issue(Principal(str(owner), frozenset({role})))}

    alice = headers(ledger.alice)
    with TestClient(app) as client:
        assert client.get(new, params=params).status_code == 401
        assert client.get(new, params=params, headers=headers(ledger.alice, 'operator')).status_code == 403
        assert client.get(new, params={**params, 'account_id': str(ledger.c.id)}, headers=alice).status_code == 404
        assert client.get(new, params={**params, 'owner_id': str(ledger.bob)}, headers=alice).status_code == 422
        assert client.get(new, params={**params, 'adjustment': 'refund'}, headers=alice).status_code == 422
        old_response = client.get(legacy, params=params, headers=alice)
        response = client.get(new, params=params, headers=alice)
        assert old_response.status_code == response.status_code == 200
        original = old_response.json()
        assert {key: response.json()[key] for key in original} == original
        assert 'movements' not in original
        assert response.json()['movements'][0]['spending_purpose'] == 'UNKNOWN_PURPOSE'
        assert str(ledger.c.id) not in response.text
        assert str(ledger.bob) not in response.text
        app.state.banking_demo = False
        assert client.get(new, params=params, headers=alice).status_code == 503
    assert any(e.event_type == 'assistant.spending_movements_read' for e in sink.events)
    assert fingerprint(ledger.session) == before
