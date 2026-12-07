"""Exercise the customer dashboard through the real adapter with a synthetic transport."""
from datetime import date
from pathlib import Path
import sys
import time
from urllib.parse import parse_qs, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ui'))
from cash_movements import COPY, PAGE, _accounts, _result_html, sync_session
from client import APIError, Client


ACCOUNT = '100100000001'
OTHER_ACCOUNT = '100100000002'


def movement(direction, kind, amount, *, unknown=False, applicable=True):
    return {
        'direction': direction, 'movement_type': kind,
        'spending_purpose': 'UNKNOWN_PURPOSE' if applicable else 'NOT_APPLICABLE',
        'taxonomy_version': '1.0.0', 'rule_id': kind, 'explanation': 'Synthetic evidence',
        'evidence_source': ('insufficient_evidence' if unknown else 'treasury_receipt'
                            if kind == 'VERIFIED_TREASURY_DEPOSIT' else 'ledger_endpoints'),
        'verification_status': 'unknown' if unknown else 'verified',
        'original_link_status': 'not_applicable', 'amount': amount, 'transaction_count': 1,
    }


def response(params, scenario):
    base = {
        'start': params['start'][0], 'end': params['end'][0], 'timezone': 'Africa/Cairo',
        'account_scope': 'single_account' if 'account_id' in params else 'all_owned',
        'currency': 'EGP', 'taxonomy_version': '1.0.0', 'availability': 'available',
    }
    if scenario == 'empty':
        return {
            **base, 'availability': 'no_transactions', 'movements': [],
            **dict.fromkeys(('inflows', 'outflows', 'net_cash_flow', 'internal_transfers',
                            'verified_treasury_deposits', 'unknown_movements', 'unknown_spending_purpose')),
            **dict.fromkeys(('transaction_count', 'inflow_count', 'outflow_count', 'internal_transfer_count'), 0),
            'coverage': dict.fromkeys(('eligible_count', 'classified_movement_count', 'verified_movement_count',
                                       'unknown_movement_count', 'unknown_purpose_count'), 0),
        }
    if scenario in ('zero', 'internal'):
        internal = scenario == 'internal'
        return {
            **base, 'inflows': '0.00' if internal else '1.01', 'outflows': '0.00' if internal else '1.01',
            'net_cash_flow': '0.00', 'internal_transfers': '1.01' if internal else '0.00',
            'verified_treasury_deposits': '0.00', 'unknown_movements': '0.00',
            'unknown_spending_purpose': '0.00' if internal else '2.02',
            'transaction_count': 1 if internal else 2, 'inflow_count': 0 if internal else 1,
            'outflow_count': 0 if internal else 1, 'internal_transfer_count': 1 if internal else 0,
            'coverage': {'eligible_count': 1 if internal else 2, 'classified_movement_count': 1 if internal else 2,
                         'verified_movement_count': 1 if internal else 2, 'unknown_movement_count': 0,
                         'unknown_purpose_count': 0 if internal else 2},
            'movements': [movement('owner_internal', 'INTERNAL_TRANSFER', '1.01', applicable=False)] if internal else [
                movement('external_inflow', 'EXTERNAL_INFLOW', '1.01'),
                movement('external_outflow', 'EXTERNAL_OUTFLOW', '1.01'),
            ],
        }
    return {
        **base, 'inflows': '9007199254740993.01', 'outflows': '1.01', 'net_cash_flow': '9007199254740992.00',
        'internal_transfers': '2.10', 'verified_treasury_deposits': '9007199254740993.01',
        'unknown_movements': '1.01', 'unknown_spending_purpose': '1.01',
        'transaction_count': 3, 'inflow_count': 1, 'outflow_count': 1, 'internal_transfer_count': 1,
        'coverage': {'eligible_count': 3, 'classified_movement_count': 2, 'verified_movement_count': 2,
                     'unknown_movement_count': 1, 'unknown_purpose_count': 1},
        'movements': [
            movement('external_inflow', 'VERIFIED_TREASURY_DEPOSIT', '9007199254740993.01', applicable=False),
            movement('external_outflow', 'UNKNOWN_MOVEMENT', '1.01', unknown=True),
            movement('owner_internal', 'INTERNAL_TRANSFER', '2.10', applicable=False),
        ],
    }


@pytest.fixture
def dashboard(monkeypatch):
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest

    calls = []
    behavior = {'scenario': 'mixed'}

    def request(self, method, path, **kwargs):
        if path == '/api/v1/auth/logout':
            return None
        parsed = urlsplit(path)
        assert method == 'GET' and parsed.path == '/api/v1/assistant/spending/movements'
        params = parse_qs(parsed.query)
        assert set(params) <= {'start', 'end', 'account_id'}
        calls.append((self.token, params))
        failure = behavior.get('status')
        if failure is not None:
            raise APIError(failure, 'raw error must stay private')
        result = response(params, behavior['scenario'])
        if behavior['scenario'] == 'invalid':
            result['currency'] = 'CZK'
        return result

    monkeypatch.setattr(Client, 'request', request)
    at = AppTest.from_file(str(ROOT / 'ui/app.py'))
    for key, value in {
        'token': 'synthetic-A', 'username': 'synthetic', 'roles': ['customer'],
        'expires': time.time() + 3600, 'page': PAGE,
    }.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception and not calls
    return at, calls, behavior


def results(at):
    return ''.join(node.value for node in at.markdown if '<section class="fa02-results"' in node.value)


def submit(at):
    next(button for button in at.button if button.label in ('عرض الحركات', 'Load movements')).click().run()
    assert not at.exception


def english(at):
    at.radio(key='fa02_language').set_value('en').run()
    assert not at.exception


def statement(at):
    at.session_state['statement'] = {'accounts': [{'account_number': n} for n in (ACCOUNT, OTHER_ACCOUNT)]}
    at.session_state['fa02_statement_binding'] = at.session_state['fa02_binding']
    at.run()


def test_one_get_per_submit_and_bilingual_exact_rendering(dashboard):
    at, calls, _ = dashboard
    assert at.selectbox(key='fa02_account').options == ['كل حساباتك']
    submit(at)
    assert len(calls) == 1
    assert 'lang="ar" dir="rtl"' in results(at) and 'غرض غير معروف' in results(at)
    english(at)
    assert 'lang="en" dir="ltr"' in results(at) and 'Unknown purpose' in results(at)
    assert '9,007,199,254,740,993.01 EGP' in results(at)
    assert 'Verified treasury deposits' in results(at) and 'Transfers between your accounts' in results(at)
    assert calls[0][1]['start'][0] in results(at) and calls[0][1]['end'][0] in results(at)
    at.run()
    assert len(calls) == 1
    submit(at)
    assert len(calls) == 2


def test_account_switch_discards_result_without_calling_api(dashboard):
    at, calls, _ = dashboard
    statement(at)
    at.selectbox(key='fa02_account').set_value(ACCOUNT).run()
    submit(at)
    assert ACCOUNT in results(at) and calls[0][1]['account_id'] == [ACCOUNT]
    at.selectbox(key='fa02_account').set_value(OTHER_ACCOUNT).run()
    assert not results(at) and len(calls) == 1
    submit(at)
    assert calls[1][1]['account_id'] == [OTHER_ACCOUNT]


@pytest.mark.parametrize('change', ['token', 'permission', 'expiry', 'logout'])
def test_session_or_permission_change_discards_result_and_statement_options(dashboard, change):
    at, calls, _ = dashboard
    statement(at)
    at.selectbox(key='fa02_account').set_value(ACCOUNT).run()
    submit(at)
    if change == 'token':
        at.session_state['token'] = 'synthetic-B'
        at.run()
        assert at.selectbox(key='fa02_account').options == ['كل حساباتك']
    elif change == 'permission':
        at.session_state['kyc_pending'] = True
        at.run()
        assert at.selectbox(key='fa02_account').options == ['كل حساباتك']
    elif change == 'expiry':
        at.session_state['expires'] = 0
        at.run()
    else:
        next(button for button in at.button if button.label == 'تسجيل الخروج').click().run()
    assert not at.exception and not results(at) and len(calls) == 1
    assert 'fa02_result' not in at.session_state


@pytest.mark.parametrize(('scenario', 'message'), [
    ('empty', 'No movements in this period'),
    ('zero', 'Net cash flow is zero'),
    ('internal', 'Net cash flow is zero'),
])
def test_financial_states(dashboard, scenario, message):
    at, calls, behavior = dashboard
    behavior['scenario'] = scenario
    english(at)
    submit(at)
    assert message in at.info[0].value
    assert ('0.00 EGP' in results(at)) == (scenario != 'empty')
    assert ('1.01 EGP' in results(at)) == (scenario != 'empty')
    assert len(calls) == 1


@pytest.mark.parametrize(('status', 'scenario', 'message'), [
    (401, 'mixed', 'Session expired'),
    (403, 'mixed', 'Access denied'),
    (404, 'mixed', 'Account unavailable'),
    (422, 'mixed', 'Check the selected account'),
    (429, 'mixed', 'Too many requests'),
    (0, 'mixed', 'Cash movements are unavailable'),
    (503, 'mixed', 'Cash movements are unavailable'),
    (None, 'invalid', 'invalid response'),
])
def test_error_replaces_prior_result_without_automatic_retry(dashboard, status, scenario, message):
    at, calls, behavior = dashboard
    english(at)
    statement(at)
    at.selectbox(key='fa02_account').set_value(ACCOUNT).run()
    submit(at)
    assert results(at)
    behavior.update(status=status, scenario=scenario)
    submit(at)
    assert not results(at) and 'fa02_result' not in at.session_state
    if status == 401:
        assert message in at.info[0].value and 'token' not in at.session_state
    else:
        assert message in at.error[0].value and 'raw error' not in at.error[0].value
    if status in (403, 404):
        assert at.selectbox(key='fa02_account').value is None
    at.run()
    assert len(calls) == 2


def test_invalid_local_date_hides_previous_result_without_get(dashboard):
    at, calls, _ = dashboard
    english(at)
    submit(at)
    at.date_input(key='fa02_end').set_value(at.date_input(key='fa02_start').value)
    submit(at)
    assert not results(at) and len(calls) == 1
    assert 'end date follows the start date' in at.error[0].value


@pytest.mark.parametrize(('language', 'direction', 'unknown'), [
    ('ar', 'rtl', 'غرض غير معروف'), ('en', 'ltr', 'Unknown purpose'),
])
@pytest.mark.parametrize('scenario', ['mixed', 'empty', 'zero', 'internal'])
def test_result_markup_uses_exact_adapter_values(scenario, language, direction, unknown, monkeypatch):
    wire = response({'start': ['2026-01-01'], 'end': ['2026-02-01']}, scenario)
    labels = {key: pair[language == 'ar'] for key, pair in COPY.items()}
    client = Client('synthetic')
    monkeypatch.setattr(client, 'request', lambda *args, **kwargs: wire)
    data = client.cash_movements(date(2026, 1, 1), date(2026, 2, 1))
    markup = _result_html(data, None, language, labels)
    assert f'lang="{language}" dir="{direction}"' in markup
    assert '[2026-01-01, 2026-02-01)' in markup
    assert ('<table>' in markup) == (scenario != 'empty')
    assert ('9,007,199,254,740,993.01 EGP' in markup) == (scenario == 'mixed')
    assert ('0.00 EGP' in markup) == (scenario in ('zero', 'internal'))
    if scenario == 'mixed':
        assert unknown in markup
        assert '2 / 3' in markup


@pytest.mark.parametrize(('key', 'value'), [
    ('token', 'synthetic-B'), ('token', None), ('username', 'different'),
    ('roles', ['reviewer']), ('kyc_pending', True),
])
def test_binding_invalidation_preserves_legacy_state(key, value):
    state = {'token': 'synthetic-A', 'roles': ['customer'], 'username': 'first',
             'statement': {'accounts': [{'account_number': ACCOUNT}]}, 'receipt': 'legacy'}
    sync_session(state)
    state['fa02_statement_binding'] = state['fa02_binding']
    state['fa02_result'] = {'synthetic': True}
    assert _accounts(state) == [ACCOUNT]
    state[key] = value
    sync_session(state)
    assert not _accounts(state) and 'fa02_result' not in state
    assert state['receipt'] == 'legacy' and state['statement']['accounts']
