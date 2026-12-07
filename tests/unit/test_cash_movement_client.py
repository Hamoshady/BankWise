from datetime import date
from decimal import Decimal

import httpx
import pytest

from ui import client as transport


START, END = date(2026, 1, 1), date(2026, 2, 1)


def payload():
    return {
        'start': START.isoformat(), 'end': END.isoformat(), 'timezone': 'Africa/Cairo',
        'account_scope': 'all_owned', 'currency': 'EGP', 'taxonomy_version': '1.0.0',
        'availability': 'available',
        'inflows': '0.00', 'outflows': '9007199254740993.01', 'internal_transfers': '0.00',
        'net_cash_flow': '-9007199254740993.01', 'verified_treasury_deposits': '0.00',
        'unknown_movements': '0.00', 'unknown_spending_purpose': '9007199254740993.01',
        'transaction_count': 1, 'inflow_count': 0, 'outflow_count': 1, 'internal_transfer_count': 0,
        'coverage': {'eligible_count': 1, 'classified_movement_count': 1, 'verified_movement_count': 1,
                     'unknown_movement_count': 0, 'unknown_purpose_count': 1},
        'movements': [{
            'movement_type': 'EXTERNAL_OUTFLOW', 'spending_purpose': 'UNKNOWN_PURPOSE',
            'rule_id': 'CM-OUTFLOW', 'taxonomy_version': '1.0.0', 'evidence_source': 'ledger_endpoints',
            'verification_status': 'verified', 'original_link_status': 'not_applicable',
            'explanation': 'Synthetic fixture', 'direction': 'external_outflow',
            'transaction_count': 1, 'amount': '9007199254740993.01',
        }],
    }


@pytest.fixture
def connect(monkeypatch):
    real_client = httpx.Client

    def setup(handler):
        def build(**kwargs):
            assert kwargs['follow_redirects'] is False and kwargs['trust_env'] is False
            return real_client(transport=httpx.MockTransport(handler), **kwargs)

        monkeypatch.setattr(transport.httpx, 'Client', build)
        return transport.Client(token='synthetic-bearer')

    return setup


@pytest.mark.parametrize('account_id', [None, '000000000112', '729b5665-c60b-4e3a-b29d-a12bb2356b08'])
def test_authenticated_get_scope_and_exact_money(connect, account_id):
    def handler(request):
        assert request.url.path == '/api/v1/assistant/spending/movements'
        assert request.method == 'GET' and not request.content
        assert request.headers['Authorization'] == 'Bearer synthetic-bearer'
        expected = {'start': START.isoformat(), 'end': END.isoformat()}
        if account_id:
            expected['account_id'] = account_id
        assert dict(request.url.params) == expected
        data = payload()
        data['account_scope'] = 'single_account' if account_id else 'all_owned'
        return httpx.Response(200, json=data)

    result = connect(handler).cash_movements(START, END, account_id=account_id)
    assert result['outflows'] == result['movements'][0]['amount'] == Decimal('9007199254740993.01')
    assert result['net_cash_flow'] == Decimal('-9007199254740993.01')
    assert result['movements'][0]['spending_purpose'] == 'UNKNOWN_PURPOSE'


def test_empty_and_available_zero_are_distinct(connect):
    empty = payload()
    for key in transport._MOVEMENT_AMOUNTS:
        empty[key] = None
    for key in transport._MOVEMENT_COUNTS:
        empty[key] = 0
    empty.update(availability='no_transactions', movements=[], coverage=dict.fromkeys(empty['coverage'], 0))
    zero_net = payload()
    zero_net.update(net_cash_flow='0.00', inflows=zero_net['outflows'], transaction_count=2, inflow_count=1)
    zero_net['coverage'].update(eligible_count=2, classified_movement_count=2,
                                verified_movement_count=2, unknown_purpose_count=2)
    zero_net['movements'].append({
        **zero_net['movements'][0], 'direction': 'external_inflow',
        'movement_type': 'EXTERNAL_INFLOW', 'rule_id': 'CM-INFLOW',
    })
    results = iter((empty, zero_net))
    client = connect(lambda _: httpx.Response(200, json=next(results)))
    assert client.cash_movements(START, END)['net_cash_flow'] is None
    assert client.cash_movements(START, END)['net_cash_flow'] == Decimal('0.00')


@pytest.mark.parametrize(('key', 'value'), [
    ('currency', 'CZK'), ('start', '2026-01-02'), ('end', '2026-02-02'),
    ('timezone', 'UTC'), ('account_scope', 'single_account'),
    ('taxonomy_version', '9.0.0'), ('availability', 'no_transactions'),
    ('outflows', 1.3), ('outflows', '1.001'), ('outflows', 'NaN'),
    ('net_cash_flow', '1e2'), ('outflows', '-1.00'),
    ('coverage', {'eligible_count': 1}), ('transaction_count', True),
    ('movements', [{}]), ('movements', []),
])
def test_invalid_contract(connect, key, value):
    client = connect(lambda _: httpx.Response(200, json={**payload(), key: value}))
    with pytest.raises(transport.APIError, match='invalid response') as exc:
        client.cash_movements(START, END)
    assert exc.value.code == 'invalid_cash_movements_response'


def test_network_failure_after_success_never_returns_previous_result(connect):
    responses = iter((httpx.Response(200, json=payload()), httpx.ConnectError('test')))

    def handler(_):
        result = next(responses)
        if isinstance(result, Exception):
            raise result
        return result

    client = connect(handler)
    assert client.cash_movements(START, END)['availability'] == 'available'
    with pytest.raises(transport.APIError) as exc:
        client.cash_movements(START, END)
    assert exc.value.code == 'cash_movements_unavailable'


@pytest.mark.parametrize(('status', 'expected'), [
    (200, (502, 'invalid_cash_movements_response')),
    (401, (401, None)), (503, (503, 'cash_movements_unavailable')),
])
def test_invalid_json_preserves_auth_and_unavailability(connect, status, expected):
    client = connect(lambda _: httpx.Response(status, content=b'{bad', headers={'Content-Type': 'application/json'}))
    with pytest.raises(transport.APIError) as exc:
        client.cash_movements(START, END)
    assert (exc.value.status, exc.value.code) == expected


def test_invalid_inputs_do_not_send_request(connect):
    client = connect(lambda _: pytest.fail('Invalid filter must not send a request'))
    with pytest.raises(ValueError):
        client.cash_movements(END, START)
    with pytest.raises(ValueError):
        client.cash_movements(START, END, account_id='1&owner_id=other')
