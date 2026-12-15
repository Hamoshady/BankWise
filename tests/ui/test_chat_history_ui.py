from test_streamlit import app, login, Client, CONVERSATION


def test_saved_assistant_chat_restores_all_messages(app, monkeypatch):
    at, calls = app
    original = Client.request
    def request(self, method, path, **kwargs):
        if '/assistant/conversations/' in path:
            return {'conversation_id': CONVERSATION, 'missing': [], 'messages': [
                {'role': 'user', 'text': 'رسالة محفوظة'},
                {'role': 'assistant', 'response': {'answer': 'رد محفوظ', 'status': 'completed'}}]}
        return original(self, method, path, **kwargs)
    monkeypatch.setattr(Client, 'request', request)
    login(at)
    at.radio[0].set_value('المساعد الذكي').run()
    at.button(key='assistant_history_load').click().run()
    at.button(key='assistant_history_open').click().run()
    assert not at.exception
    assert len(at.session_state['history']) == 2
    assert at.session_state['conversation'] == CONVERSATION


def test_saved_advisor_can_be_reopened(app, monkeypatch):
    at, calls = app
    original = Client.request
    def request(self, method, path, **kwargs):
        if path.endswith('/advisor/latest'): return None
        if path.endswith('/advisor/conversations'):
            return {'conversations': [{'id': CONVERSATION, 'title': 'هدفي القديم', 'updated_at': '2026-12-15T10:00:00'}]}
        if '/advisor/conversations/' in path:
            return {'conversation_id': CONVERSATION, 'messages': [{'role': 'user', 'content': 'هدفي القديم'}]}
        return original(self, method, path, **kwargs)
    monkeypatch.setattr(Client, 'request', request)
    login(at)
    at.radio[0].set_value('المستشار المالي').run()
    at.button(key='advisor_history_load').click().run()
    at.button(key='advisor_history_open').click().run()
    assert not at.exception
    assert at.session_state['advisor_dialogue']['conversation_id'] == CONVERSATION
