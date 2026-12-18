from test_streamlit import app, login


def test_native_sidebar_keeps_navigation_available(app):
    at, _ = app
    login(at)
    assert not at.exception
    assert len(at.sidebar.radio) == 1
    at.sidebar.radio[0].set_value('القروض').run()
    assert not at.exception
    assert at.sidebar.radio[0].value == 'القروض'
    assert not any(b.key == 'navigation_toggle' for b in at.button)
