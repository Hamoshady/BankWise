"""Exercise finance through JWT/RBAC, PostgreSQL persistence and graph checkpoints."""
from uuid import UUID

from sqlalchemy import func, select

from bankwise.database.models import AssistantConversation, AssistantOperation, DemoAccount
from test_assistant_api import assistant
from test_api import api, password_hash


def chat(api, message, **extra):
    result = api.client.post('/api/v1/assistant/chat', headers=api.headers(), json={'message': message, **extra})
    assert result.status_code == 200, result.text
    return result.json()


def test_financial_chat_revision_and_ownership(assistant):
    api = assistant
    first = chat(api, 'عايز أحوش ٥٠ ألف في ٦ شهور')
    assert first['planner'] == 'financial_rules'
    assert first['status'] == 'completed' and first['missing'] == []
    target = first['results'][0]['data']
    assert target['target_only'] and target['monthly_target'] == '8333.34'
    assert target['feasibility'] is None
    cid = first['conversation_id']
    result = chat(api, 'دخلي ٢٥ ألف ومصاريفي ١٩ ألف', conversation_id=cid,
                  arguments={'expense_categories': {'purchases': '8000', 'dining': '2500'},
                             'cut_limits': {'purchases': '1500', 'dining': '1000'}})
    assert result['results'][0]['data']['projected_total'] == '51000.00'
    assert result['operation'] is None
    reviewed = chat(api, 'حوشت ٤ آلاف وعدى شهر، عدل الخطة', conversation_id=cid,
                    arguments={'monthly_expenses': '21000'})
    assert reviewed['results'][0]['data']['remaining_gap'] == '13500.00'
    restored = api.client.get('/api/v1/assistant/conversations/' + cid, headers=api.headers())
    assert restored.json()['results'] == reviewed['results']
    assert api.client.get('/api/v1/assistant/conversations/' + cid, headers=api.headers('bob')).status_code == 404
    assert api.client.post('/api/v1/assistant/chat', headers=api.headers('bob'),
                           json={'message': 'راجع هدف الادخار', 'conversation_id': cid}).status_code == 404
    nodes = api.client.get('/api/v1/assistant/checkpoints?conversation_id=' + cid, headers=api.headers()).json()['checkpoints']
    assert any(r['node'] == 'finance' for r in nodes)
    with api.db.session() as session:
        assert session.scalar(select(func.count()).select_from(AssistantOperation)) == 0
        assert session.get(DemoAccount, UUID(api.demo_accounts['alice'])).balance == 1000000
        stored = session.get(AssistantConversation, UUID(cid)).state
        assert stored['finance']['goal'] == {'goal_amount': '50000', 'months': 6}
        assert stored['finance']['progress']['saved_so_far'] == '4000'


def test_finance_validation_auth_and_combined_followup(assistant):
    api = assistant
    payload = {'message': 'عايز احوش', 'tool': 'plan_savings', 'arguments': {'goal_amount': 'NaN'}}
    assert api.client.post('/api/v1/assistant/chat', headers=api.headers(), json=payload).status_code == 422
    assert api.client.post('/api/v1/assistant/chat', json={'message': 'حلل ميزانيتي'}).status_code == 401
    assert api.client.post('/api/v1/assistant/chat', headers=api.headers('reader'), json={'message': 'حلل ميزانيتي'}).status_code == 403
    response = chat(api, 'عايز احوش 50000 في 6 شهور وتوقع رصيدي آخر الشهر',
                    arguments={'monthly_income': '25000', 'monthly_expenses': '19000'})
    assert response['missing'] == ['income_received']
    result = chat(api, '٢٥ ألف', conversation_id=response['conversation_id'])
    assert result['status'] == 'completed' and result['results'][0]['tool'] == 'forecast_balance'
    again = chat(api, 'توقع رصيدي آخر الشهر', conversation_id=response['conversation_id'])
    assert again['missing'] == ['income_received']  # never reuse stale income receipts
    assert api.client.post('/api/v1/assistant/chat', headers=api.headers(), json={
        'message': 'خطة', 'dataset': 'berka', 'tool': 'plan_savings',
        'arguments': {'goal_amount': '1', 'months': 1, 'monthly_income': '2', 'monthly_expenses': '1'}}).status_code == 422


def test_advisor_profile_roundtrip_and_partial_validation(assistant):
    api = assistant
    root = '/api/v1/financial-profile'
    values = {'monthly_income': '20000.00', 'monthly_expenses': '15000.00',
              'existing_installments': '2000.00', 'emergency_buffer': '10000.00',
              'expense_categories': {'rent': '8000.00'}}
    saved = api.client.put(root, headers=api.headers(), json=values)
    assert saved.status_code == 200, saved.text
    restored = api.client.get(root, headers=api.headers()).json()
    assert restored['declared_values']['monthly_income'] == '20000.00'
    assert restored['health']['emergency_months'] == '7'
    assert api.client.get(root, headers=api.headers('bob')).json()['declared_values'] == {}
    assert api.client.put(root, headers=api.headers(), json={'monthly_expenses': '1000'}).status_code == 422
    assert api.client.get(root).status_code == 401
