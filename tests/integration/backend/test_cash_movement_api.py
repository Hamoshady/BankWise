"""Cash movement API integration on the opt-in disposable PostgreSQL fixture."""
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
import json
import os
from uuid import UUID, uuid4

import pytest
from sqlalchemy import event, select

from bankwise.agents.cash_movement import MovementType, VerifiedAdjustment, classify_movement
from bankwise.database.graph_schema import checkpoints, writes
from bankwise.database.models import (
    AssistantAudit, AssistantConversation, AssistantOperation, DemoAccount, DemoCustomer,
    DemoDeposit, DemoTransaction,
)

# The shared app fixture imports LangGraph and provisions PostgreSQL when enabled.
POSTGRES_ENABLED = os.environ.get('BANKWISE_TEST_POSTGRES') == '1'
if POSTGRES_ENABLED:
    from test_api import api, password_hash
    from test_assistant_api import assistant

MOVEMENTS = '/api/v1/assistant/spending/movements'
SPENDING = '/api/v1/assistant/spending'
CHAT = '/api/v1/assistant/chat'
JANUARY = {'start': '2026-01-01', 'end': '2026-02-01'}
JANUARY_POSTING = datetime.fromisoformat('2026-01-16T12:00:00+00:00')
LEDGER_TABLES = tuple(model.__table__ for model in (DemoAccount, DemoTransaction, DemoDeposit))
GRAPH_TABLES = (
    checkpoints, writes, AssistantConversation.__table__, AssistantOperation.__table__, AssistantAudit.__table__,
)


def ledger_entry(source, destination, amount, posted_at=JANUARY_POSTING):
    return DemoTransaction(
        id=uuid4(), operation_id=uuid4(), source_id=source, destination_id=destination,
        amount=amount, created_at=posted_at,
    )


def fingerprint(session, tables):
    contents = []
    for table in tables:
        rows = session.execute(select(table).order_by(*table.primary_key)).mappings().all()
        contents.append((table.name, [dict(row) for row in rows]))
    return sha256(json.dumps(contents, sort_keys=True, default=str).encode('utf-8')).hexdigest()


@pytest.mark.parametrize(('kind', 'linked'), [
    (MovementType.VERIFIED_REFUND, True),
    (MovementType.VERIFIED_REFUND, False),
    (MovementType.VERIFIED_REVERSAL, True),
    (MovementType.VERIFIED_REVERSAL, False),
])
def test_adjustment_types_require_trusted_evidence_and_keep_purpose_unknown(kind, linked):
    """The demo has no adjustment writer, so positive classifications use synthetic trusted facts."""
    facts = {'has_source': True, 'treasury_receipt': False}
    ordinary_credit = classify_movement('external_inflow', **facts)
    assert ordinary_credit.movement_type == MovementType.EXTERNAL_INFLOW
    verified = classify_movement(
        'external_inflow', **facts,
        adjustment=VerifiedAdjustment(movement_type=kind, verified_original_id=uuid4() if linked else None),
    )
    assert verified.movement_type == kind
    assert verified.verification_status == 'verified'
    assert verified.original_link_status == ('verified' if linked else 'unverified')
    assert verified.spending_purpose == 'UNKNOWN_PURPOSE'
    assert 'verified_original_id' not in verified.model_dump()


@pytest.mark.skipif(not POSTGRES_ENABLED, reason='requires the approved disposable PostgreSQL fixture')
class TestCashMovementPostgres:
    def test_mixed_reconciliation_and_reads_preserve_ledger_and_checkpoint_rows(
        self, assistant, record_property,
    ):
        owner = UUID(assistant.users['alice'].subject_id)
        alice = UUID(assistant.demo_accounts['alice'])
        bob = UUID(assistant.demo_accounts['bob'])
        with assistant.db.session() as session, session.begin():
            secondary = DemoAccount(owner_id=owner, balance=0, status='open')
            session.add(secondary)
            session.flush()
            secondary_id = secondary.id
            treasury = ledger_entry(None, alice, 50000)
            conflicting_receipt = ledger_entry(alice, bob, 701)
            session.add_all([
                treasury, conflicting_receipt,
                ledger_entry(bob, alice, 30000),
                ledger_entry(alice, secondary_id, 10000),
                ledger_entry(alice, bob, 3000),
                ledger_entry(None, alice, 1),
                ledger_entry(None, bob, 99900),
            ])
            session.flush()
            for row in (treasury, conflicting_receipt):
                session.add(DemoDeposit(
                    id=row.operation_id, transaction_id=row.id,
                    actor_id=UUID(assistant.users['bob'].subject_id), note='Synthetic receipt fixture',
                ))

        headers = assistant.headers()
        statement = assistant.client.post(CHAT, headers=headers, json={
            'message': 'Show my statement', 'tool': 'get_statement',
        })
        assert statement.status_code == 200, statement.text
        conversation_id = UUID(statement.json()['conversation_id'])
        legacy_threads = select(checkpoints.c.thread_id).where(checkpoints.c.conversation_id == conversation_id)
        with assistant.db.session() as session:
            # Exercise preservation of existing checkpoint and write rows, not just empty tables.
            assert session.scalar(legacy_threads.limit(1)) is not None
            assert session.scalar(select(writes.c.task_id).where(writes.c.thread_id.in_(legacy_threads)).limit(1)) is not None
            ledger_before = fingerprint(session, LEDGER_TABLES)
            graph_before = fingerprint(session, GRAPH_TABLES)

        statements = []
        engine = assistant.app.state.database.engine

        def capture_sql(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement.lstrip().upper())

        event.listen(engine, 'before_cursor_execute', capture_sql)
        try:
            current = assistant.client.get(MOVEMENTS, params=JANUARY, headers=headers)
            base = assistant.client.get(SPENDING, params=JANUARY, headers=headers)
            selected = assistant.client.get(
                MOVEMENTS, params={**JANUARY, 'account_id': str(secondary_id)}, headers=headers,
            )
            other = assistant.client.get(MOVEMENTS, params=JANUARY, headers=assistant.headers('bob'))
        finally:
            event.remove(engine, 'before_cursor_execute', capture_sql)

        assert statements and all(sql.startswith('SELECT') for sql in statements)
        with assistant.db.session() as session:
            ledger_after = fingerprint(session, LEDGER_TABLES)
            graph_after = fingerprint(session, GRAPH_TABLES)
        for key, value in {
            'ledger_before': ledger_before, 'ledger_after': ledger_after,
            'checkpoints_before': graph_before, 'checkpoints_after': graph_after,
        }.items():
            record_property(key, value)
        assert ledger_before == ledger_after
        assert graph_before == graph_after
        assert current.status_code == base.status_code == selected.status_code == other.status_code == 200
        assert current.headers['cache-control'] == 'no-store'
        assert current.headers.get('x-request-id')
        result = current.json()
        assert base.json() == {
            **JANUARY, 'timezone': 'Africa/Cairo', 'currency': 'EGP',
            'account_scope': 'all_owned', 'availability': 'available',
            'inflows': '800.01', 'outflows': '37.01', 'internal_transfers': '100.00',
            'net_cash_flow': '763.00', 'transaction_count': 6, 'inflow_count': 3,
            'outflow_count': 2, 'internal_transfer_count': 1,
        }
        assert {key: result[key] for key in base.json()} == base.json()
        assert result['verified_treasury_deposits'] == '500.00'
        assert result['unknown_movements'] == '7.01'
        assert result['unknown_spending_purpose'] == '337.02'
        assert result['coverage'] == {
            'eligible_count': 6, 'classified_movement_count': 5, 'verified_movement_count': 5,
            'unknown_movement_count': 1, 'unknown_purpose_count': 4,
        }
        assert result['taxonomy_version'] == '1.0.0'
        buckets = result['movements']
        assert len(buckets) == 5
        assert {
            row['movement_type']: (row['direction'], row['amount'], row['transaction_count'], row['spending_purpose'])
            for row in buckets
        } == {
            'EXTERNAL_INFLOW': ('external_inflow', '300.01', 2, 'UNKNOWN_PURPOSE'),
            'EXTERNAL_OUTFLOW': ('external_outflow', '30.00', 1, 'UNKNOWN_PURPOSE'),
            'INTERNAL_TRANSFER': ('owner_internal', '100.00', 1, 'NOT_APPLICABLE'),
            'VERIFIED_TREASURY_DEPOSIT': ('external_inflow', '500.00', 1, 'NOT_APPLICABLE'),
            'UNKNOWN_MOVEMENT': ('external_outflow', '7.01', 1, 'UNKNOWN_PURPOSE'),
        }
        for direction, field in (('external_inflow', 'inflows'), ('external_outflow', 'outflows'),
                                 ('owner_internal', 'internal_transfers')):
            assert sum(Decimal(row['amount']) for row in buckets if row['direction'] == direction) == Decimal(result[field])
        assert selected.json()['account_scope'] == 'single_account'
        assert selected.json()['internal_transfers'] == '100.00'
        assert selected.json()['transaction_count'] == 1
        assert other.json()['inflows'] == '1036.01'
        assert other.json()['outflows'] == '300.00'
        assert str(bob) not in current.text
        assert assistant.users['bob'].subject_id not in current.text

    def test_otp_login_owner_denials_input_validation_and_logout(self, assistant):
        from test_api import PASSWORD, full_login_response

        client = assistant.client
        assert client.get(MOVEMENTS, params=JANUARY).status_code == 401
        token = full_login_response(assistant, 'alice', PASSWORD).json()['access_token']
        headers = {'Authorization': 'Bearer ' + token}
        with assistant.db.session() as session:
            foreign = session.get(DemoAccount, UUID(assistant.demo_accounts['bob']))
            foreign_ids = (str(foreign.id), foreign.account_number)
            owned_number = session.get(DemoAccount, UUID(assistant.demo_accounts['alice'])).account_number
        response = client.get(MOVEMENTS, params={**JANUARY, 'account_id': owned_number}, headers=headers)
        assert response.status_code == 200
        assert response.json()['account_scope'] == 'single_account'
        missing = client.get(MOVEMENTS, params={**JANUARY, 'account_id': str(uuid4())}, headers=headers)
        assert missing.status_code == 404
        for identifier in foreign_ids:
            foreign_result = client.get(MOVEMENTS, params={**JANUARY, 'account_id': identifier}, headers=headers)
            assert foreign_result.status_code == 404
            assert foreign_result.json()['error'] == missing.json()['error']
        assert client.get(MOVEMENTS, params=JANUARY, headers=assistant.headers('reader')).status_code == 403
        for params in (
            {'start': JANUARY['start']}, {**JANUARY, 'end': JANUARY['start']},
            {**JANUARY, 'start': '1767225600'}, {**JANUARY, 'account_id': 'not-an-account'},
            {**JANUARY, 'owner_id': assistant.users['bob'].subject_id},
            {**JANUARY, 'adjustment': 'refund'},
        ):
            assert client.get(MOVEMENTS, params=params, headers=headers).status_code == 422
        with assistant.db.session() as session, session.begin():
            session.get(DemoCustomer, UUID(assistant.users['bob'].subject_id)).verified = False
        assert client.get(MOVEMENTS, params=JANUARY, headers=assistant.headers('bob')).status_code == 403
        assistant.app.state.banking_demo = False
        assert client.get(MOVEMENTS, params=JANUARY, headers=headers).status_code == 503
        assert client.post('/api/v1/auth/logout', headers=headers).status_code == 204
        assert client.get(MOVEMENTS, params=JANUARY, headers=headers).status_code == 401

    @pytest.mark.parametrize(('start', 'end', 'utc_start', 'utc_end'), [
        ('2026-01-01', '2026-02-01', '2025-12-31T22:00:00+00:00', '2026-01-31T22:00:00+00:00'),
        ('2026-04-24', '2026-04-25', '2026-04-23T22:00:00+00:00', '2026-04-24T21:00:00+00:00'),
        ('2026-10-29', '2026-10-30', '2026-10-28T21:00:00+00:00', '2026-10-29T22:00:00+00:00'),
    ])
    def test_cairo_half_open_boundary(self, assistant, start, end, utc_start, utc_end):
        alice = UUID(assistant.demo_accounts['alice'])
        lower, upper = datetime.fromisoformat(utc_start), datetime.fromisoformat(utc_end)
        tick = timedelta(microseconds=1)
        with assistant.db.session() as session, session.begin():
            session.add_all([
                ledger_entry(None, alice, 100, lower - tick),
                ledger_entry(None, alice, 200, lower),
                ledger_entry(None, alice, 400, upper - tick),
                ledger_entry(None, alice, 800, upper),
            ])
        period = {'start': start, 'end': end}
        response = assistant.client.get(MOVEMENTS, params=period, headers=assistant.headers())
        assert response.status_code == 200
        result = response.json()
        assert (result['start'], result['end'], result['timezone']) == (start, end, 'Africa/Cairo')
        assert (result['inflow_count'], result['inflows']) == (2, '6.00')

    def test_empty_and_zero_net_and_no_inferred_adjustment(self, assistant):
        headers = assistant.headers()
        empty = assistant.client.get(MOVEMENTS, params=JANUARY, headers=headers)
        assert empty.status_code == 200
        empty_result = empty.json()
        assert empty_result['availability'] == 'no_transactions'
        assert empty_result['movements'] == [] and empty_result['transaction_count'] == 0
        assert all(empty_result[key] is None for key in (
            'inflows', 'outflows', 'internal_transfers', 'net_cash_flow',
            'verified_treasury_deposits', 'unknown_movements', 'unknown_spending_purpose',
        ))
        alice, bob = (UUID(assistant.demo_accounts[who]) for who in ('alice', 'bob'))
        with assistant.db.session() as session, session.begin():
            # Matching amount and timestamp in opposite directions are not adjustment evidence.
            session.add_all([ledger_entry(alice, bob, 1), ledger_entry(bob, alice, 1)])
        zero = assistant.client.get(MOVEMENTS, params=JANUARY, headers=headers)
        assert zero.status_code == 200
        result = zero.json()
        assert result['availability'] == 'available'
        assert (result['inflows'], result['outflows'], result['net_cash_flow']) == ('0.01', '0.01', '0.00')
        assert result['transaction_count'] == 2
        assert {row['movement_type'] for row in result['movements']} == {'EXTERNAL_INFLOW', 'EXTERNAL_OUTFLOW'}
        assert all(row['spending_purpose'] == 'UNKNOWN_PURPOSE' for row in result['movements'])

    def test_full_period_is_independent_of_previews_and_legacy_statement(self, assistant):
        alice, bob = (UUID(assistant.demo_accounts[who]) for who in ('alice', 'bob'))
        with assistant.db.session() as session, session.begin():
            session.add_all([ledger_entry(alice, bob, 1025) for _ in range(105)])
            session.add(ledger_entry(None, bob, 99900))
        headers = assistant.headers()
        for size in (10, 50, 100):
            with assistant.db.session() as session:
                preview = session.scalars(
                    select(DemoTransaction.id).where(DemoTransaction.source_id == alice)
                    .order_by(DemoTransaction.created_at.desc(), DemoTransaction.id.desc()).limit(size)
                ).all()
            assert len(preview) == size
            response = assistant.client.get(MOVEMENTS, params=JANUARY, headers=headers)
            assert response.status_code == 200
            result = response.json()
            assert (result['outflow_count'], result['outflows'], result['net_cash_flow']) == (105, '1076.25', '-1076.25')
        preview = assistant.client.post(CHAT, headers=headers, json={'message': 'statement', 'tool': 'get_statement'})
        assert preview.status_code == 200
        statement = preview.json()['results'][0]['data']
        assert len(statement['transactions']) == 100
        assert statement['outgoing_total'] == '1025.00'
        base = assistant.client.get(SPENDING, params=JANUARY, headers=headers)
        assert base.status_code == 200 and base.json()['outflows'] == '1076.25'

    def test_legacy_transfer_preparation_confirmation_and_replay(self, assistant):
        from test_assistant_api import prepare

        headers = assistant.headers()
        operation = prepare(assistant)['operation']['id']
        confirm_url = f'/api/v1/assistant/operations/{operation}/confirm'
        code = assistant.client.get(f'/api/v1/assistant/demo/otp/{operation}', headers=headers).json()['otp']
        with assistant.db.session() as session:
            assert session.scalar(select(DemoTransaction.id).limit(1)) is None
        wrong = '000000' if code != '000000' else '000001'
        invalid = assistant.client.post(confirm_url, headers=headers, json={'approved': True, 'otp': wrong})
        assert invalid.status_code == 200 and invalid.json()['status'] == 'invalid_otp'
        approval = {'approved': True, 'otp': code}
        first = assistant.client.post(confirm_url, headers=headers, json=approval)
        replay = assistant.client.post(confirm_url, headers=headers, json=approval)
        assert first.status_code == replay.status_code == 200
        assert first.json()['status'] == replay.json()['status'] == 'completed'
        assert first.json()['result'] == replay.json()['result']
        alice, bob = (UUID(assistant.demo_accounts[who]) for who in ('alice', 'bob'))
        with assistant.db.session() as session:
            assert session.scalars(select(DemoTransaction.amount)).all() == [10000]
            assert session.get(DemoAccount, alice).balance == 990000
            assert session.get(DemoAccount, bob).balance == 1010000
