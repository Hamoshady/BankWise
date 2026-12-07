"""FA-03 real-PostgreSQL API acceptance on the guarded disposable fixture."""
from datetime import datetime
from uuid import UUID

import pytest
from sqlalchemy import event

from test_cash_movement_api import (
    CHAT, GRAPH_TABLES, JANUARY, LEDGER_TABLES, MOVEMENTS, POSTGRES_ENABLED, SPENDING,
    fingerprint, ledger_entry,
)

if POSTGRES_ENABLED:
    from test_api import api, password_hash
    from test_assistant_api import assistant


@pytest.mark.skipif(not POSTGRES_ENABLED, reason='requires approved disposable PostgreSQL')
def test_financial_insights_live(assistant, record_property):
    endpoint = '/api/v1/assistant/spending/insights'
    alice, bob = (UUID(assistant.demo_accounts[name]) for name in ('alice', 'bob'))
    with assistant.db.session() as session, session.begin():
        first, last, excluded, foreign = [
            ledger_entry(source, destination, amount, datetime.fromisoformat(timestamp))
            for source, destination, amount, timestamp in (
                (alice, bob, 900719925474099301, '2026-01-01T00:00:00+02:00'),
                (bob, alice, 17, '2026-01-31T23:59:59.999999+02:00'),
                (alice, bob, 23, '2026-02-01T00:00:00+02:00'),
                (None, bob, 52, '2026-01-04T12:00:00+02:00'),
            )
        ]
        session.add_all((first, last, excluded, foreign))
        excluded_ids = (str(excluded.id), str(foreign.id))
        first_id = str(first.id)
    headers = assistant.headers()
    legacy = assistant.client.post(CHAT, headers=headers, json={'message': 'Statement', 'tool': 'get_statement'})
    assert legacy.status_code == 200
    with assistant.db.session() as session:
        ledger_before = fingerprint(session, LEDGER_TABLES)
        graph_before = fingerprint(session, GRAPH_TABLES)
    statements = []
    engine = assistant.app.state.database.engine

    def capture(conn, cursor, sql, params, context, many):
        statements.append(sql.lstrip().upper())

    event.listen(engine, 'before_cursor_execute', capture)
    try:
        response = assistant.client.get(endpoint, params=JANUARY, headers=headers)
        assert response.status_code == 200, response.text
        body = response.json()
        metrics = {item['metric']: item for item in body['spending']}
        assert metrics['outflows']['value'] == '9007199254740993.01'
        assert metrics['net_cash_flow']['value'] == '-9007199254740992.84'
        assert metrics['outflows']['evidence_ids'] == [first_id]
        assert all(identifier not in response.text for identifier in excluded_ids)
        for path in (SPENDING, MOVEMENTS):
            baseline = assistant.client.get(path, params=JANUARY, headers=headers)
            assert baseline.status_code == 200
            for name in ('inflows', 'outflows', 'net_cash_flow', 'internal_transfers'):
                assert baseline.json()[name] == metrics[name]['value']
        denied = assistant.client.get(endpoint, params={**JANUARY, 'account_id': str(bob)}, headers=headers)
        assert denied.status_code == 404
        assert body['recurring_status'] == body['anomaly_status'] == body['budget']['status'] == 'insufficient_evidence'
        assert body['budget']['verified_income'] is None
        assert metrics['verified_adjustments_gross']['value'] == '0.00'
        assert {item['category'] for item in body['recommendations']} == {'cash_flow', 'outflow_awareness'}
        assert statements and all(statement.startswith('SELECT') for statement in statements)
        assert not any('CHECKPOINT' in statement for statement in statements)
    finally:
        event.remove(engine, 'before_cursor_execute', capture)
    with assistant.db.session() as session:
        ledger_after = fingerprint(session, LEDGER_TABLES)
        graph_after = fingerprint(session, GRAPH_TABLES)
    for key, value in dict(ledger_before=ledger_before, ledger_after=ledger_after,
                           checkpoints_before=graph_before, checkpoints_after=graph_after).items():
        record_property(key, value)
    assert ledger_before == ledger_after
    assert graph_before == graph_after


@pytest.mark.skipif(not POSTGRES_ENABLED, reason='requires approved disposable PostgreSQL')
def test_advisor_matches_insights_without_persisting_financial_results(assistant, record_property):
    alice, bob = (UUID(assistant.demo_accounts[name]) for name in ('alice', 'bob'))
    with assistant.db.session() as session, session.begin():
        session.add(ledger_entry(alice, bob, 1025))
    headers = assistant.headers()
    legacy = assistant.client.post(CHAT, headers=headers, json={'message': 'Statement', 'tool': 'get_statement'})
    assert legacy.status_code == 200
    conversation = legacy.json()['conversation_id']
    with assistant.db.session() as session:
        before = (fingerprint(session, LEDGER_TABLES), fingerprint(session, GRAPH_TABLES))
    endpoint = assistant.client.get('/api/v1/assistant/spending/insights', params=JANUARY, headers=headers)
    assert endpoint.status_code == 200
    message = {
        'message': 'كم صرفت من 2026-01-01 إلى 2026-02-01؟',
        'conversation_id': conversation,
    }
    assert assistant.client.post(CHAT, json=message).status_code == 401
    assert assistant.client.post(CHAT, headers=assistant.headers('bob'), json=message).status_code == 404
    response = assistant.client.post(CHAT, headers=headers, json=message)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['conversation_id'] == conversation and body['operation'] is None
    assert body['advisor']['language'] == 'ar'
    expected = next(row for row in endpoint.json()['spending'] if row['metric'] == 'outflows')
    assert next(row for row in body['advisor']['items'] if row['metric'] == 'outflows') == expected
    assert expected['value'] == '10.25'
    with assistant.db.session() as session:
        after = (fingerprint(session, LEDGER_TABLES), fingerprint(session, GRAPH_TABLES))
    for key, value in zip(('ledger_before', 'checkpoints_before', 'ledger_after', 'checkpoints_after'), (*before, *after)):
        record_property(key, value)
    assert before == after
