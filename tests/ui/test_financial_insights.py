"""Streamlit acceptance for the financial insights customer page."""
from datetime import date
from pathlib import Path
import sys
import time

import pytest

pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ui'))
from client import APIError, Client
from financial_insights_view import PAGE


def payload(period, single, empty=False):
    ids = ['evidence-1']
    return dict(schema_version='1.0.0', rules_version='1.0.0', timezone='Africa/Cairo', currency='EGP',
                account_scope='single_account' if single else 'all_owned', period=period,
                spending=[dict(metric=name, value=None if empty else amount, currency='EGP', period=period,
                               evidence_ids=[] if empty else ids, sufficiency='insufficient' if empty else 'observed',
                               comparison_amount=None, methodology='Exact ledger aggregate')
                          for name, amount in (
                              ('inflows','9007199254740993.01'), ('outflows','9007199254740993.01'),
                              ('net_cash_flow','0.00'), ('internal_transfers','2.01'),
                              ('purpose.UNKNOWN_PURPOSE','9007199254740993.01'))],
                recurring_status='insufficient_evidence' if empty else 'evaluated',
                recurring=[] if empty else [dict(status='DETECTED', cadence='monthly', evidence_ids=ids,
                    intervals=[30, 31], amount_variation='0.00', last_observed=period[0], expected_next=period[1],
                    confidence='high', limitations='Synthetic recurring evidence')],
                anomaly_status='insufficient_evidence' if empty else 'evaluated',
                anomalies=[] if empty else [dict(observed='100.00', baseline='30.00', deviation='70.00', unit='EGP',
                    method='Median baseline', historical_window=period, evidence_ids=ids,
                    baseline_evidence_ids=ids, confidence='moderate', evidence_sufficiency='sufficient')],
                budget=dict(status='insufficient_evidence' if empty else 'suggested', period=period, evidence_ids=ids,
                    scenarios={} if empty else {'balanced': {'UNKNOWN_PURPOSE': '30.00'}},
                    assumptions=['Synthetic budget'], verified_income=None if empty else '50.00',
                    historical_outflow=None, historical_reconciled_cash_flow=None, average={}, median={},
                    remaining={}, progress={}, projected={}),
                recommendation_status='insufficient_evidence' if empty else 'available',
                recommendations=[] if empty else [dict(recommendation_id='FA03-TEST', category='budget_review',
                    confidence='moderate', period=period, priority=10, evidence_ids=ids,
                    explanation={'ar':'راجع الميزانية', 'en':'Review the budget'},
                    next_step={'ar':'راجع الأرقام', 'en':'Review the totals'},
                    assumptions=[], limitations=[], expected_benefit=None)])


@pytest.fixture
def page(monkeypatch):
    calls, behavior = [], {'mode': 'valid'}

    def request(self, method, url, **kwargs):
        parsed = urlsplit(url)
        assert method == 'GET' and parsed.path == '/api/v1/assistant/spending/insights'
        query = parse_qs(parsed.query)
        calls.append((self.token, query))
        if behavior['mode'] == 'unavailable':
            raise APIError(503, 'private upstream detail')
        result = payload([query['start'][0], query['end'][0]], 'account_id' in query, behavior['mode'] == 'empty')
        if behavior['mode'] == 'invalid':
            result['spending'][0]['value'] = 1.0
        return result

    monkeypatch.setattr(Client, 'request', request)
    at = AppTest.from_file(str(ROOT / 'ui/app.py'))
    for key, value in dict(token='synthetic', username='fixture', roles=['customer'],
                           expires=time.time() + 600, page=PAGE).items():
        at.session_state[key] = value
    at.run()
    assert not at.exception
    return at, calls, behavior


def submit(at):
    next(b for b in at.button if b.label in ('عرض الرؤى', 'Load insights')).click().run()
    assert not at.exception


def html(at):
    return ''.join(x.value for x in at.markdown if '<section class="fa03-results"' in x.value)


def test_full_report_single_get_and_bilingual_layout(page):
    at, calls, _ = page
    assert not calls and not html(at)
    submit(at)
    assert len(calls) == 1
    assert 'lang="ar" dir="rtl"' in html(at) and 'راجع الميزانية' in html(at)
    at.radio(key='fa03_language').set_value('en').run()
    assert not at.exception
    result = html(at)
    for label in ('Spending patterns', 'Spending by purpose', 'Recurring payments', 'Unusual movements',
                  'Budget suggestions', 'Review the budget', 'Evidence and methodology', '9,007,199,254,740,993.01'):
        assert label in result
    assert 'lang="en" dir="ltr"' in result and '0.00 EGP' in result
    assert len(calls) == 1


@pytest.mark.parametrize('mode', ['empty', 'unavailable', 'invalid'])
def test_refresh_replaces_previous_financial_result(page, mode):
    at, calls, behavior = page
    at.radio(key='fa03_language').set_value('en').run()
    submit(at)
    assert 'Review the budget' in html(at)
    behavior['mode'] = mode
    submit(at)
    assert 'Review the budget' not in html(at) and len(calls) == 2
    if mode == 'empty':
        assert 'Insufficient evidence' in html(at) and '0.00 EGP' not in html(at)
    else:
        assert not html(at) and at.error and 'private upstream detail' not in at.error[0].value


def test_account_change_and_auth_expiry_clear_report(page):
    at, calls, _ = page
    at.session_state['statement'] = {'accounts': [{'account_number': '100100000001'}]}
    at.session_state['fa02_statement_binding'] = at.session_state['fa02_binding']
    at.run()
    submit(at)
    at.selectbox(key='fa03_account').set_value('100100000001').run()
    assert not html(at) and len(calls) == 1
    submit(at)
    assert calls[-1][1]['account_id'] == ['100100000001']
    at.session_state['expires'] = 0
    at.run()
    assert not html(at) and 'fa03_result' not in at.session_state


def test_advisor_chat_render_preserves_values_evidence_and_escaping():
    script = """
import streamlit as st
from financial_insights_view import render_chat_insights
render_chat_insights(st, {
    'answer': '<strong>الصادر الخارجي</strong>', 'language': 'ar',
    'period': ['2026-04-01', '2026-05-01'],
    'items': [{'metric': 'outflows', 'value': '9007199254740993.01',
               'methodology': 'Exact ledger aggregate', 'evidence_ids': ['fixture-id']}],
})
"""
    at = AppTest.from_string(script).run()
    assert not at.exception
    assert 'dir="rtl"' in at.markdown[0].value
    assert '&lt;strong&gt;' in at.markdown[0].value
    assert '9007199254740993.01 EGP' in at.text[1].value
    assert any(item.value == 'fixture-id' for item in at.text)
