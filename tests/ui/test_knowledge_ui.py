from test_streamlit import app, login


def test_policy_sections_and_assistant_handoff(app):
    at, calls = app
    login(at)
    at.radio[0].set_value('المعرفة والسياسات').run()
    assert not at.exception
    labels = [e.label for e in at.expander]
    for title in ['شروط فتح حساب', 'شروط قفل حساب', 'شروط القروض', 'رسوم الخدمات']:
        assert title in labels
    at.button(key='policy_account_opening').click().run()
    assert not at.exception
    assert at.session_state['page'] == 'المساعد الذكي'
    assert any(c[0] == 'chat' and c[1] == 'search_knowledge_base' for c in calls)
    assert 'برصيد صفر' in at.session_state['history'][-1]['response']['answer']
    assert 'pending' not in at.session_state or not at.session_state['pending']
