import pytest
from bankwise.rag.project_policies import answer, catalog


@pytest.mark.parametrize('question,topic', [
    ('ايه شروط فتح حساب؟', 'account_opening'),
    ('عايز اعرف شروط قفل الحساب', 'account_closure'),
    ('شروط القروض عندكم ايه', 'loans'),
    ('مصاريف الخدمات كام؟', 'service_fees'),
    ('What are the account closure requirements?', 'account_closure'),
])
def test_policy_answers_match_visible_catalog(question, topic):
    response = answer(question)
    document = next(p for p in catalog()['topics'] if p['id'] == topic)
    assert document['content'] in response['answer']
    assert any(c['excerpt'] == document['content'] for c in response['citations'])


@pytest.mark.parametrize('question', ['شروط القرض الشخصي في CIB', 'رسوم حساب بداية', 'رصيدي كام؟'])
def test_external_and_personal_questions_are_not_overridden(question):
    assert answer(question) is None


def test_current_rules_replace_legacy_assumptions():
    topics = {p['id']:p['content'] for p in catalog()['topics']}
    assert 'برصيد صفر' in topics['account_opening']
    assert '5 حسابات' in topics['account_opening']
    assert '50,000' in topics['service_fees']
    assert '300,000' in topics['loans']
    assert 'قيد المراجعة' in topics['account_closure']
