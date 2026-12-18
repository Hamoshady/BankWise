"""UI checks use a fake client, never the running banking API."""
from pathlib import Path
import sys
import pytest
pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'ui'))

def harness():
    import streamlit as st
    import customers
    class Fake:
        def request(self, method, path, **kwargs):
            if 'calls' not in st.session_state: st.session_state.calls=[]
            st.session_state.calls.append((method,path,kwargs))
            row={'id':'synthetic','username':'test_customer','phone':'','active':True,'accounts':[{'account_number':'100100000001','balance':'100'}]}
            if method=='POST' and path.endswith('/search'):
                return {'customers':[] if st.session_state.get('deleted') else [row]}
            if path.endswith('/profile'): return {'registration':st.session_state.get('registration')}
            if method=='GET': return {**row,'transactions_to_delete':2}
            if method=='DELETE': st.session_state.deleted=True
            return {'updated':True}
    customers.page(Fake())

def test_confirmation_and_delete():
    at=AppTest.from_function(harness).run()
    assert not at.exception
    button=next(b for b in at.button if b.label=='حذف نهائي')
    button.click().run()
    assert not any(c[0]=='DELETE' for c in at.session_state.calls)
    next(t for t in at.text_input if t.label.startswith('اكتب اسم')).set_value('test_customer')
    next(c for c in at.checkbox if c.label.startswith('أوافق')).check()
    next(b for b in at.button if b.label=='حذف نهائي').click().run()
    assert not at.exception
    assert len([c for c in at.session_state.calls if c[0]=='DELETE'])==1


def test_edit_submission():
    at=AppTest.from_function(harness).run()
    next(t for t in at.text_input if t.label=='اسم المستخدم').set_value('renamed_customer')
    next(b for b in at.button if b.label=='حفظ التعديلات').click().run()
    assert not at.exception
    writes=[c for c in at.session_state.calls if c[0]=='PATCH']
    assert len(writes)==1 and writes[0][2]['payload']['username']=='renamed_customer'


def test_search_national_id_and_profile():
    at=AppTest.from_function(harness).run()
    next(t for t in at.text_input if t.label.startswith('بحث بالرقم')).set_value('29901010101010')
    next(b for b in at.button if b.label=='بحث').click().run()
    searches=[c for c in at.session_state.calls if c[1].endswith('/search')]
    assert searches[-1][2]['payload']['query']=='29901010101010'
    assert not any('29901010101010' in c[1] for c in at.session_state.calls)
    next(b for b in at.button if b.label=='عرض بيانات التسجيل وKYC').click().run()
    assert not at.exception
    assert any('لا توجد بيانات تسجيل' in i.value for i in at.info)

def deposit_harness():
    import streamlit as st
    import onboarding
    class Fake:
        def request(self, method, path, **kwargs):
            if 'calls' not in st.session_state: st.session_state.calls=[]
            st.session_state.calls.append((method,path,kwargs))
            if method=='GET':
                return {'accounts':[{'id':'synthetic','account_number':'100100000001','username':'customer','balance':'0'}]}
            return {'amount':kwargs['payload']['amount'],'reference':'BW-20261125-000001'}
    onboarding.deposits(Fake())


def test_deposit_confirmation_and_single_write():
    at=AppTest.from_function(deposit_harness).run()
    next(t for t in at.text_input if t.label=='سبب الإيداع التجريبي').set_value('Synthetic funding')
    next(b for b in at.button if b.label=='مراجعة الإيداع').click().run()
    assert not at.exception
    reads=len([c for c in at.session_state.calls if c[0]=='GET'])
    next(c for c in at.checkbox if c.label=='أؤكد إضافة هذا المبلغ التجريبي إلى الحساب').check().run()
    assert len([c for c in at.session_state.calls if c[0]=='GET'])==reads
    next(b for b in at.button if b.label=='تنفيذ الإيداع').click().run()
    assert not at.exception
    assert len([c for c in at.session_state.calls if c[0]=='POST'])==1
    assert any('BW-20261125-000001' in s.value for s in at.success)

def phone_harness():
    import onboarding
    onboarding.phone_form()


def test_phone_cooldown_without_red_error(monkeypatch):
    from client import Client, APIError
    calls=[]
    def request(*args, **kwargs):
        calls.append(1)
        raise APIError(429, 'rate limited', retry_after_seconds=61)
    monkeypatch.setattr(Client,'request',request)
    at=AppTest.from_function(phone_harness).run()
    at.text_input[0].set_value('01012345678')
    at.button[0].click().run()
    assert not at.exception and not at.error
    assert at.button[0].disabled
    assert any('يمكنك طلب كود جديد بعد' in c.value for c in at.caption)
    assert len(calls)==1
    at.session_state['ob_send_available_at']=0
    at.run()
    assert not at.button[0].disabled
    assert len(calls)==1


def test_registration_shows_kyc_and_images_without_raw_ocr():
    import base64
    from io import BytesIO
    from PIL import Image
    buffer = BytesIO()
    Image.new('RGB', (10, 10), 'white').save(buffer, format='PNG')
    encoded = base64.b64encode(buffer.getvalue()).decode()
    at = AppTest.from_function(harness)
    at.session_state['registration'] = {
        'status': 'active', 'reference': 'BW-SYNTHETIC', 'created_at': '2026-12-16',
        'fields': {'full_name': 'Synthetic Customer'}, 'kyc': {'email': 'synthetic@example.com'},
        'front': encoded, 'back': encoded, 'selfie': encoded,
        'ocr': {'request_id': 'should-not-render'}, 'flags': ['manual_identity_review_required'],
    }
    at.run()
    next(b for b in at.button if b.label == 'عرض بيانات التسجيل وKYC').click().run()
    assert not at.exception and not at.get('json')
    assert len(at.get('image')) == 3
    rendered = ' '.join(item.value for item in at.markdown)
    assert 'Synthetic Customer' in rendered and 'synthetic@example.com' in rendered
    assert 'manual_identity_review_required' not in rendered and 'should-not-render' not in rendered
