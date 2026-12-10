from uuid import uuid4

from bankwise.agents.loans import advise
from test_streamlit import app, button, login, Client, CONVERSATION


def test_comparison_selection_and_otp(app, monkeypatch):
    at, calls = app
    original = Client.chat

    def chat(self, message, *, tool=None, arguments=None, conversation_id=None):
        if tool == 'check_eligibility':
            calls.append(('chat', tool, arguments))
            quote = advise({**arguments, 'monthly_income':'20000','existing_installments':'3000','living_expenses':'8000','emergency_buffer':'2000'}, uuid4(), CONVERSATION)
            return {'status': 'completed', 'conversation_id': CONVERSATION, 'answer': quote['answer'],
                    'results': [{'tool': tool, 'data': quote}], 'missing': [], 'operation': None}
        return original(self, message, tool=tool, arguments=arguments, conversation_id=conversation_id)

    monkeypatch.setattr(Client, 'chat', chat)
    login(at)
    at.radio[0].set_value('القروض').run()
    assert not any(n.key and n.key.startswith('loan_monthly') for n in at.number_input)
    button(at, 'قارن العروض').click().run()
    assert not at.exception
    assert 'pending' not in at.session_state
    assert len(at.dataframe) == 1
    selection = next(s for s in at.selectbox if s.label == 'اختار العرض للتقديم')
    assert selection.value == 'C-car'
    assert len(selection.options) == 2
    selection.select('B-car').run()
    button(at, 'مراجعة العرض وتأكيده بالـOTP').click().run()
    assert not at.exception
    assert at.session_state['pending']['arguments']['offer_id'] == 'B-car'
    assert not any(path.endswith('/confirm') for _, path, _ in calls if isinstance(path, str))
    button(at, 'تأكيد التنفيذ').click().run()
    assert at.error
    next(t for t in at.text_input if 'رمز التحقق' in t.label).set_value('123456')
    at.checkbox[0].check()
    button(at, 'تأكيد التنفيذ').click().run()
    assert not at.exception and 'pending' not in at.session_state
    assert len([1 for _, path, _ in calls if isinstance(path, str) and path.endswith('/confirm')]) == 1


def test_no_match_has_reasons_and_no_application_button(app, monkeypatch):
    at, calls = app
    original = Client.chat
    def chat(self, message, *, tool=None, arguments=None, conversation_id=None):
        if tool == 'check_eligibility':
            quote = advise({**arguments, 'monthly_income':'0','existing_installments':'0','living_expenses':'0','emergency_buffer':'0'}, uuid4(), CONVERSATION)
            return {'status': 'completed', 'conversation_id': CONVERSATION, 'answer': quote['answer'],
                    'results': [{'tool': tool, 'data': quote}], 'missing': [], 'operation': None}
        return original(self, message, tool=tool, arguments=arguments, conversation_id=conversation_id)
    monkeypatch.setattr(Client, 'chat', chat)
    login(at)
    at.radio[0].set_value('القروض').run()
    button(at, 'قارن العروض').click().run()
    assert not at.exception and at.warning
    assert len(at.dataframe) == 1
    assert not any(b.label == 'مراجعة العرض وتأكيده بالـOTP' for b in at.button)
