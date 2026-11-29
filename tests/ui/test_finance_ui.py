from uuid import uuid4

from bankwise.agents.finance import savings_plan, plan_answer
from test_streamlit import app, login, button, Client, CONVERSATION


def test_finance_form_is_read_only_and_shows_plan(app, monkeypatch):
    at, calls = app
    original = Client.chat
    def chat(self, message, *, tool=None, arguments=None, conversation_id=None):
        if tool == 'plan_savings':
            calls.append(('chat', tool, arguments))
            result = savings_plan(arguments)
            result['answer'] = plan_answer(result)
            return {'status': 'completed', 'conversation_id': CONVERSATION, 'answer': result['answer'],
                    'results': [{'tool': tool, 'data': result}], 'missing': [], 'operation': None}
        return original(self, message, tool=tool, arguments=arguments, conversation_id=conversation_id)
    monkeypatch.setattr(Client, 'chat', chat)
    login(at)
    at.radio[0].set_value('التخطيط والادخار').run()
    at.selectbox(key='finance_mode').select('plan_savings').run()
    for key, value in [('finance_income', 25000.0), ('finance_expenses', 19000.0),
                       ('finance_category_purchases', 8000.0), ('finance_category_dining', 2500.0),
                       ('finance_cut_purchases', 1500.0), ('finance_cut_dining', 1000.0)]:
        at.number_input(key=key).set_value(value)
    button(at, 'احسب الخطة').click().run()
    assert not at.exception
    assert 'pending' not in at.session_state
    assert at.session_state['finance_result']['results'][0]['data']['projected_total'] == '51000.00'
    assert len(at.metric) == 3
    assert len(at.dataframe) == 1
    assert not any('/confirm' in str(path) for _, path, _ in calls)
    at.selectbox(key='finance_mode').select('review_savings_goal').run()
    assert at.text_input(key='finance_review_id').value == CONVERSATION


def test_chat_missing_financial_fields_are_arabic_and_numeric(app, monkeypatch):
    at, calls = app
    login(at)
    at.session_state['missing'] = ['goal_amount', 'monthly_expenses', 'income_received', 'saved_so_far', 'elapsed_months']
    at.radio[0].set_value('المساعد الذكي').run()
    assert not at.exception
    labels = {n.label for n in at.number_input}
    assert 'هدف الادخار بالجنيه' in labels
    assert 'عدد الشهور المنقضية من مدة الهدف' in labels
    assert not any(n.label in at.session_state['missing'] for n in at.number_input)
