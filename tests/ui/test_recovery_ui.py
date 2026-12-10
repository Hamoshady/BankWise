import sys
from pathlib import Path
import pytest
pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'ui'))
from client import Client

def test_reset_flow_preserves_current_code_and_returns_to_login(monkeypatch):
    calls=[]
    def request(self,method,path,**kwargs):
        calls.append(path)
        if path.endswith('/password-reset'):return {'challenge_id':'test-reset','development_otp':True,'expires_in':300}
        if '/dev/otp/' in path:return {'otp':'123456'}
        if path.endswith('/complete'):
            assert kwargs['payload']['otp']=='123456'
            return {'status':'password_changed'}
        raise AssertionError(path)
    monkeypatch.setattr(Client,'request',request)
    at=AppTest.from_string('import streamlit as st\nimport recovery\nif "forgot_password" not in st.session_state and "flash" not in st.session_state: st.session_state.forgot_password=True\nif st.session_state.get("forgot_password"): recovery.page()\nelse: st.success(st.session_state.flash)').run()
    at.text_input[0].set_value('customer');at.text_input[1].set_value('01055555555')
    next(b for b in at.button if b.label=='إرسال كود الاستعادة').click().run()
    next(b for b in at.button if b.label=='إرسال كود الاستعادة').click().run()
    assert calls.count('/api/v1/auth/password-reset')==1
    for label,value in [('كود الاستعادة · 6 أرقام','123456'),('كلمة المرور الجديدة','Synthetic-new-password-123!'),('تأكيد كلمة المرور الجديدة','Synthetic-new-password-123!')]:
        next(x for x in at.text_input if x.label==label).set_value(value)
    next(b for b in at.button if b.label=='تغيير كلمة المرور').click().run()
    assert not at.exception and at.success
    assert 'reset_challenge' not in at.session_state and 'forgot_password' not in at.session_state
