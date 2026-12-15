from test_streamlit import app, login


def test_drawer_can_open_close_and_stays_closed_after_rerun(app):
    at, _ = app
    login(at)
    assert not at.session_state['navigation_open']
    at.button(key='navigation_toggle').click().run()
    assert not at.exception and at.session_state['navigation_open']
    assert at.button(key='navigation_toggle').label == 'إغلاق القائمة'
    at.button(key='navigation_toggle').click().run()
    assert not at.exception and not at.session_state['navigation_open']
    at.run()
    assert not at.session_state['navigation_open']
    assert at.button(key='navigation_toggle').label == 'فتح القائمة'
