from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from bankwise.agents.banking import DemoBanking
from bankwise.agents.cash_flow import CashFlowQuery, summarize_cash_flow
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
from bankwise.database.models import DemoAccount, DemoCustomer, DemoDeposit, DemoTransaction


DEFAULT_PERIOD = CashFlowQuery(start='2026-01-01', end='2026-02-01')
LEDGER_MODELS = (DemoAccount, DemoTransaction, DemoDeposit)


@pytest.fixture
def ledger():
    engine = create_engine('sqlite://', poolclass=StaticPool, connect_args={'check_same_thread': False})
    with engine.begin() as connection:
        # SQLite stand-ins for the PostgreSQL sequence, reference trigger and regex constraints.
        connection.exec_driver_sql('CREATE TABLE users (id CHAR(32) PRIMARY KEY)')
        connection.exec_driver_sql('''CREATE TABLE demo_accounts (
            id CHAR(32) PRIMARY KEY, owner_id CHAR(32) NOT NULL,
            account_number VARCHAR(12) NOT NULL UNIQUE, balance BIGINT NOT NULL,
            status VARCHAR(16) NOT NULL)''')
        connection.exec_driver_sql('''CREATE TABLE demo_transactions (
            id CHAR(32) PRIMARY KEY, operation_id CHAR(32) UNIQUE,
            source_id CHAR(32), destination_id CHAR(32), amount BIGINT NOT NULL,
            created_at DATETIME NOT NULL, reference VARCHAR(24) NOT NULL UNIQUE)''')
        for model in (DemoCustomer, DemoDeposit):
            model.__table__.create(connection)

    with Session(engine, expire_on_commit=False) as session:
        alice, bob, unverified = uuid4(), uuid4(), uuid4()
        session.add_all([
            DemoCustomer(owner_id=alice, verified=True),
            DemoCustomer(owner_id=bob, verified=True),
            DemoCustomer(owner_id=unverified, verified=False),
        ])
        a, b, c = [
            DemoAccount(id=uuid4(), owner_id=owner, account_number=f'{number:012d}',
                        balance=100_000, status='open')
            for number, owner in enumerate((alice, alice, bob), 1)
        ]
        session.add_all([a, b, c])
        session.commit()
        yield SimpleNamespace(engine=engine, session=session, alice=alice, bob=bob,
                              unverified=unverified, a=a, b=b, c=c)
    engine.dispose()


def add_movements(ledger, *movements):
    for source, destination, minor_units, timestamp in movements:
        identifier = uuid4()
        ledger.session.add(DemoTransaction(
            id=identifier, operation_id=uuid4(), reference='TEST-' + identifier.hex[:16],
            source_id=source.id if source else None,
            destination_id=destination.id if destination else None,
            amount=minor_units,
            created_at=datetime.fromisoformat(timestamp).astimezone(timezone.utc),
        ))
    ledger.session.commit()


def fingerprint(session):
    rows = []
    for model in LEDGER_MODELS:
        table = model.__table__
        rows.append(session.execute(select(table).order_by(*table.primary_key)).all())
    return sha256(repr(rows).encode()).hexdigest()


def test_exact_period_totals_independent_of_statement_preview_and_no_writes(ledger):
    movement = (ledger.a, ledger.c, 1025, '2026-01-16T12:00:00+00:00')
    add_movements(ledger, *([movement] * 105),
                  (ledger.c, None, 99900, '2026-01-16T12:00:00+00:00'))
    session = ledger.session
    before = fingerprint(session)
    statements = []

    def record_sql(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(ledger.engine, 'before_cursor_execute', record_sql)
    try:
        legacy_statement = DemoBanking(session, ledger.alice).read('get_statement', {})
        assert len(legacy_statement['transactions']) == 100
        assert legacy_statement['outgoing_total'] == '1025.00'
        for size in (10, 50, 100):
            preview = session.execute(
                select(DemoTransaction.id)
                .where(DemoTransaction.source_id == ledger.a.id)
                .order_by(DemoTransaction.created_at.desc(), DemoTransaction.id.desc())
                .limit(size)
            ).all()
            assert len(preview) == size
            summary = summarize_cash_flow(session, str(ledger.alice), DEFAULT_PERIOD)
            assert summary.outflows == Decimal('1076.25')
            assert summary.net_cash_flow == Decimal('-1076.25')
            assert summary.inflows == summary.internal_transfers == Decimal('0.00')
            assert summary.transaction_count == summary.outflow_count == 105
            assert summary.inflow_count == summary.internal_transfer_count == 0
    finally:
        event.remove(ledger.engine, 'before_cursor_execute', record_sql)
    assert statements and all(sql.lstrip().upper().startswith('SELECT') for sql in statements)
    assert fingerprint(session) == before


def test_internal_transfers_and_owner_scope_preserve_account_statements(ledger):
    timestamp = '2026-01-16T12:00:00+00:00'
    add_movements(
        ledger, (ledger.c, ledger.a, 30000, timestamp),
        (ledger.a, ledger.b, 10000, timestamp), (ledger.a, ledger.c, 3000, timestamp),
        (None, ledger.c, 1, timestamp),
    )
    bank = DemoBanking(ledger.session, ledger.alice)
    source = bank.read('get_statement', {'account_id': ledger.a.id})
    destination = bank.read('get_statement', {'account_id': ledger.b.account_number})
    assert any(row['amount'] == '100.00' and row['direction'] == 'debit' for row in source['transactions'])
    assert [(row['amount'], row['direction']) for row in destination['transactions']] == [('100.00', 'credit')]

    alice = summarize_cash_flow(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
    assert (alice.inflows, alice.outflows, alice.internal_transfers, alice.net_cash_flow) == (
        Decimal('300.00'), Decimal('30.00'), Decimal('100.00'), Decimal('270.00'))
    assert (alice.inflow_count, alice.outflow_count, alice.internal_transfer_count, alice.transaction_count) == (1, 1, 1, 3)

    account_period = CashFlowQuery(start=DEFAULT_PERIOD.start, end=DEFAULT_PERIOD.end,
                                   account_id=ledger.a.account_number)
    account = summarize_cash_flow(ledger.session, str(ledger.alice), account_period)
    assert account.account_scope == 'single_account'
    assert account.outflows == Decimal('30.00')
    assert account.internal_transfers == Decimal('100.00')

    bob = summarize_cash_flow(ledger.session, str(ledger.bob), DEFAULT_PERIOD)
    assert (bob.inflows, bob.outflows, bob.internal_transfers, bob.net_cash_flow) == (
        Decimal('30.01'), Decimal('300.00'), Decimal('0.00'), Decimal('-269.99'))
    with pytest.raises(NotFound):
        summarize_cash_flow(ledger.session, str(ledger.bob), account_period)
    with pytest.raises(PermissionDenied):
        summarize_cash_flow(ledger.session, str(ledger.unverified), DEFAULT_PERIOD)


@pytest.mark.parametrize(('start', 'end', 'utc_start', 'utc_end'), [
    ('2026-01-01', '2026-02-01', '2025-12-31T22:00:00+00:00', '2026-01-31T22:00:00+00:00'),
    ('2026-04-24', '2026-04-25', '2026-04-23T22:00:00+00:00', '2026-04-24T21:00:00+00:00'),
    ('2026-10-29', '2026-10-30', '2026-10-28T21:00:00+00:00', '2026-10-29T22:00:00+00:00'),
])
def test_cairo_boundaries_at_month_year_and_dst_transitions(ledger, start, end, utc_start, utc_end):
    tick = timedelta(microseconds=1)
    add_movements(
        ledger, (None, ledger.a, 100, (datetime.fromisoformat(utc_start) - tick).isoformat()),
        (None, ledger.a, 200, utc_start),
        (None, ledger.a, 400, (datetime.fromisoformat(utc_end) - tick).isoformat()),
        (None, ledger.a, 800, utc_end),
    )
    summary = summarize_cash_flow(ledger.session, str(ledger.alice), CashFlowQuery(start=start, end=end))
    assert summary.inflow_count == 2
    assert summary.inflows == Decimal('6.00')


def test_empty_period_is_distinct_from_available_zero_net(ledger):
    empty = summarize_cash_flow(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
    assert empty.availability == 'no_transactions'
    assert empty.transaction_count == 0
    assert (empty.inflows, empty.outflows, empty.internal_transfers, empty.net_cash_flow) == (None, None, None, None)

    timestamp = '2026-01-16T12:00:00+00:00'
    add_movements(ledger, (ledger.c, ledger.a, 1, timestamp), (ledger.a, ledger.c, 1, timestamp))
    zero = summarize_cash_flow(ledger.session, str(ledger.alice), DEFAULT_PERIOD)
    assert zero.availability == 'available'
    assert zero.transaction_count == 2
    assert (zero.inflows, zero.outflows, zero.net_cash_flow) == (Decimal('0.01'), Decimal('0.01'), Decimal('0.00'))


def test_spending_api_enforces_authentication_ownership_and_query_contract(ledger):
    @contextmanager
    def db_session():
        with Session(ledger.engine) as session:
            yield session

    tokens = TokenService(AuthSettings(issuer='bankwise', audience='bankwise-api'),
                          Sensitive('test-only-cash-flow-token-signing-material'))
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
    url = '/api/v1/assistant/spending'
    dates = {'start': '2026-01-01', 'end': '2026-02-01'}

    def headers(owner, role='customer'):
        token = tokens.issue(Principal(str(owner), frozenset({role})))
        return {'Authorization': 'Bearer ' + token}

    with TestClient(app) as client:
        assert client.get(url, params=dates).status_code == 401
        alice_headers = headers(ledger.alice)
        response = client.get(url, params=dates, headers=alice_headers)
        assert response.status_code == 200
        assert response.json() == {
            **dates, 'timezone': 'Africa/Cairo', 'currency': 'EGP',
            'account_scope': 'all_owned', 'availability': 'available',
            'inflows': '0.00', 'outflows': '10.25', 'internal_transfers': '0.00',
            'net_cash_flow': '-10.25', 'transaction_count': 1, 'inflow_count': 0,
            'outflow_count': 1, 'internal_transfer_count': 0,
        }
        bob_headers = headers(ledger.bob)
        foreign_account = client.get(url, params={**dates, 'account_id': str(ledger.a.id)}, headers=bob_headers)
        assert foreign_account.status_code == 404
        assert client.get(url, params=dates, headers=headers(ledger.alice, 'operator')).status_code == 403
        for params in ({**dates, 'owner_id': str(ledger.alice)}, {'start': dates['start']},
                       {**dates, 'end': dates['start']}, {**dates, 'start': '1767225600'}):
            assert client.get(url, params=params, headers=bob_headers).status_code == 422
        app.state.banking_demo = False
        assert client.get(url, params=dates, headers=alice_headers).status_code == 503
    assert any(e.event_type == 'assistant.spending_read' for e in sink.events)
    assert fingerprint(ledger.session) == before
