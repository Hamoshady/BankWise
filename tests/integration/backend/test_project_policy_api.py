import pytest
from test_assistant_api import assistant
from test_api import api, password_hash


@pytest.mark.parametrize('question,topic', [
    ('ما شروط فتح حساب؟', 'account_opening'),
    ('ما شروط قفل حساب؟', 'account_closure'),
    ('ما شروط القروض؟', 'loans'),
    ('ما رسوم الخدمات؟', 'service_fees'),
])
def test_same_policy_in_catalog_search_and_chat(assistant, question, topic):
    a = assistant
    root = '/api/v1/rag'
    assert a.client.get(root+'/project-policies').status_code == 401
    catalog = a.client.get(root+'/project-policies', headers=a.headers()).json()
    text = next(p['content'] for p in catalog['topics'] if p['id'] == topic)
    query = a.client.post(root+'/query', headers=a.headers(), json={'query':question})
    assert query.status_code == 200, query.text
    assert text in query.json()['answer']
    response = a.client.post('/api/v1/assistant/chat', headers=a.headers(), json={'message':question})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data['status'] == 'completed'
    assert data['operation'] is None
    assert text in data['answer']
    assert data['results'][0]['data']['citations']
