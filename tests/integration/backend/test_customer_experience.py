"""Real PostgreSQL: mandatory evidence, recovery isolation and persisted budgets."""
import base64
from sqlalchemy import select
from bankwise.database.models import User, UserRole, DemoCustomer, DemoAccount, SignupChallenge
from bankwise.core.security import Principal
from test_api import api, password_hash, PASSWORD, full_login
from test_onboarding import setup, begin, ROOT, DATA, capture_selfie

def test_immutable_ocr_camera_and_unique_username(setup):
    a=setup; app,h=begin(a)
    assert a.client.post(ROOT+'/selfie/challenge',headers=h).status_code==409
    r=a.client.post(ROOT+'/images',headers={**h,'X-Evidence-Consent':'true'},files={'front':('f.png',a.image,'image/png'),'back':('b.png',a.image,'image/png')})
    assert r.status_code==200
    assert a.client.put(ROOT+'/details',headers=h,json={**DATA,'full_name':'Edited name'}).status_code==422
    assert a.client.put(ROOT+'/details',headers=h,json=DATA).status_code==200
    credentials={'username':'fresh_customer','password':PASSWORD,'confirmation':PASSWORD}
    assert a.client.post(ROOT+'/credentials',headers=h,json=credentials).status_code==409
    assert not a.client.get(ROOT+'/username-availability?username=ALICE',headers=h).json()['available']
    assert a.client.get(ROOT+'/username-availability?username=fresh_customer',headers=h).json()['available']
    nonce=a.client.post(ROOT+'/selfie/challenge',headers=h).json()['nonce']
    body={'nonce':nonce,'image':base64.b64encode(a.image).decode(),'consent':True}
    assert a.client.post(ROOT+'/selfie',headers=h,json=body).status_code==200
    assert a.client.post(ROOT+'/selfie',headers=h,json=body).status_code==409
    assert a.client.post(ROOT+'/credentials',headers=h,json=credentials).status_code==200

def test_refusing_camera_discards_application(setup):
    a=setup; app,h=begin(a)
    assert a.client.post(ROOT+'/selfie/refuse',headers=h).status_code==200
    assert a.client.get(ROOT+'/application',headers=h).status_code in (401,403,404,409)
    from datetime import timedelta
    with a.db.session() as s,s.begin():
        for row in s.scalars(select(SignupChallenge)): row.created_at-=timedelta(minutes=2)
    fresh,headers=begin(a)
    assert not fresh['has_images'] and not fresh['has_selfie']

def test_reset_phone_binding_single_use_and_immediate_token_revocation(api):
    a=api; old=full_login(a,'alice',PASSWORD)
    root='/api/v1/auth/password-reset'
    wrong=a.client.post(root,json={'username':'alice','phone':'01011111111'})
    assert wrong.status_code==200
    assert a.client.get(root+'/dev/otp/'+wrong.json()['challenge_id']).status_code==404
    r=a.client.post(root,json={'username':'alice','phone':'01055500001'})
    cid=r.json()['challenge_id']; code=a.client.get(root+'/dev/otp/'+cid).json()['otp']
    body={'challenge_id':cid,'otp':code,'password':'New-synthetic-password-123!','confirmation':'New-synthetic-password-123!'}
    invalid={**body,'otp':'000000' if code!='000000' else '111111'}
    assert a.client.post(root+'/complete',json=invalid).status_code==401
    assert a.client.post(root+'/complete',json=body).status_code==200
    assert a.client.post(root+'/complete',json=body).status_code==401
    assert a.client.get('/api/v1/identity/requests/00000000-0000-0000-0000-000000000001',headers={'Authorization':'Bearer '+old}).status_code==401
    assert a.client.post('/api/v1/auth/login',json={'username':'alice','password':PASSWORD}).status_code==401
    new=full_login(a,'alice',body['password'])
    assert a.client.get('/api/v1/identity/requests/00000000-0000-0000-0000-000000000001',headers={'Authorization':'Bearer '+new}).status_code==404

def test_profile_is_owner_scoped_and_reused_in_new_conversation(api):
    a=api;a.app.state.banking_demo=True
    with a.db.session() as s,s.begin():
        for name in ('alice','bob'):
            u=s.scalar(select(User).where(User.username==name))
            s.add(UserRole(user_id=u.id,role='customer'))
            a.users[name]=Principal(str(u.id),a.users[name].roles|{'customer'})
            s.add(DemoCustomer(owner_id=u.id,verified=True));s.add(DemoAccount(owner_id=u.id,balance=0,status='open'))
    h=a.headers('alice'); root='/api/v1/financial-profile'
    values={'monthly_income':'20000.00','monthly_expenses':'10000.00','existing_installments':'1000.00','emergency_buffer':'500.00'}
    assert a.client.put(root,headers=h,json=values).status_code==200
    assert a.client.get(root,headers=a.headers('bob')).json()['values']=={}
    r=a.client.post('/api/v1/assistant/chat',headers=h,json={'message':'plan','language':'en','tool':'plan_savings','arguments':{'goal_amount':'30000','months':6}})
    assert r.status_code==200,r.text
    assert r.json()['status']=='completed',r.text
    assert 'Goal:' in r.json()['answer']


def test_allowance_uses_reviewed_identity_and_saved_budget_without_disbursement(setup):
    from test_onboarding import prepare,decision,login
    a=setup;app,h=prepare(a)
    assert a.client.post(ROOT+'/submit',headers=h).status_code==200
    assert a.client.post(ROOT+'/reviews/'+app['id']+'/decision',headers=a.staff,json={'decision':'approved','reason':'checked','confirmed':True}).status_code==409
    assert decision(a,app).status_code==200
    headers=login(a,'new_customer')
    endpoint='/api/v1/financial-profile'
    profile={'monthly_income':'20000','monthly_expenses':'8000','existing_installments':'1000','emergency_buffer':'1000'}
    assert a.client.put(endpoint,headers=headers,json=profile).status_code==200
    r=a.client.post('/api/v1/assistant/chat',headers=headers,json={'message':'سماحيتي بالقرض','tool':'check_eligibility'})
    assert r.status_code==200,r.text
    data=r.json()['results'][0]['data']
    assert data['can_apply'] and data['max_installment']=='6000.00'
    assert data['source']=='stored_declared_budget_and_reviewed_identity'
    assert a.client.put(endpoint,headers=headers,json={**profile,'monthly_expenses':'19500'}).status_code==200
    r=a.client.post('/api/v1/assistant/chat',headers=headers,json={'message':'loan allowance','language':'en','tool':'check_eligibility'})
    assert r.status_code==200,r.text
    data=r.json()['results'][0]['data']
    assert not data['can_apply'] and data['max_installment']=='0.00'
    assert 'Loan allowance:' in r.json()['answer']
    with a.db.session() as s:
        u=s.scalar(select(User).where(User.username=='new_customer'))
        assert s.scalar(select(DemoAccount.balance).where(DemoAccount.owner_id==u.id))==0


def test_selfie_upload_accepts_realistic_size_and_cannot_precede_details(setup):
    import cv2,numpy as np
    a=setup;app,h=begin(a)
    a.client.post(ROOT+'/images',headers={**h,'X-Evidence-Consent':'true'},files={'front':('f.png',a.image,'image/png'),'back':('b.png',a.image,'image/png')})
    assert a.client.put(ROOT+'/details',headers=h,json=DATA).status_code==200
    nonce=a.client.post(ROOT+'/selfie/challenge',headers=h).json()['nonce']
    _,photo=cv2.imencode('.png',np.random.default_rng(42).integers(0,256,(400,640,3),dtype=np.uint8))
    encoded=base64.b64encode(photo).decode();assert len(encoded)>16384
    assert a.client.post(ROOT+'/selfie',headers=h,json={'nonce':nonce,'image':encoded,'consent':True}).status_code==200


def test_database_loan_comparison_and_changed_profile_cannot_apply(setup):
    from test_onboarding import prepare,decision,login
    a=setup;app,h=prepare(a)
    assert a.client.post(ROOT+'/submit',headers=h).status_code==200
    assert decision(a,app).status_code==200
    headers=login(a,'new_customer')
    with a.db.session() as s,s.begin():
        u=s.scalar(select(User).where(User.username=='new_customer'))
        account=s.scalar(select(DemoAccount).where(DemoAccount.owner_id==u.id));account.balance=1_000_000
    budget={'monthly_income':'30000','monthly_expenses':'14000','existing_installments':'2000','emergency_buffer':'1000'}
    assert a.client.put('/api/v1/financial-profile',headers=headers,json=budget).status_code==200
    body={'message':'سماحيتي بالقرض','tool':'check_eligibility','arguments':{'amount':'20000','months':12,'loan_type':'personal'}}
    r=a.client.post('/api/v1/assistant/chat',headers=headers,json=body)
    assert r.status_code==200,r.text
    data=r.json()['results'][0]['data']
    assert len(data['offers'])==3 and data['recommendation'] and data['customer_snapshot']['age']>=21
    assert data['database_bound'] and data['customer_snapshot']['monthly_income']=='30000'
    # Injected income must not override the stored profile in this route.
    bad=a.client.post('/api/v1/assistant/chat',headers=headers,json={**body,'arguments':{**body['arguments'],'amount':'1000000','monthly_income':'999999'}})
    assert bad.status_code==200,bad.text
    denied=bad.json()['results'][0]['data']
    assert denied['recommendation'] is None and all(o['reasons'] for o in denied['offers'])
    assert denied['customer_snapshot']['monthly_income']=='30000'
    # Quotes remain valid only while the financial profile is unchanged.
    assert a.client.put('/api/v1/financial-profile',headers=headers,json={**budget,'monthly_income':'1000'}).status_code==200
    apply=a.client.post('/api/v1/assistant/chat',headers=headers,json={'message':'apply','tool':'create_loan_request','arguments':{
        'quote_id':data['quote_id'],'quote_version':data['quote_version'],'offer_id':data['recommendation']['policy_id']}})
    assert apply.status_code==409,apply.text
