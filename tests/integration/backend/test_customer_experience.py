"""Real PostgreSQL: mandatory evidence, recovery isolation and persisted budgets."""
import base64
from sqlalchemy import select
from bankwise.database.models import User, UserRole, DemoCustomer, DemoAccount, SignupChallenge
from bankwise.core.security import Principal
from test_api import api, password_hash, PASSWORD, full_login
from test_onboarding import setup, begin, ROOT, DATA, capture_selfie

def seed_financial_records(a, username, income, expenses, installment):
    from datetime import datetime, timezone
    from uuid import uuid4
    from sqlalchemy import delete
    from bankwise.agents import advisor
    from bankwise.agents.finance import today
    from bankwise.database.models import DemoTransaction, DemoLoan
    with a.db.session() as session, session.begin():
        owner=session.scalar(select(User).where(User.username==username))
        account=session.scalar(select(DemoAccount).where(DemoAccount.owner_id==owner.id))
        recipient=session.scalar(select(User).where(User.username=='processor'))
        external=DemoAccount(owner_id=recipient.id, balance=0, status='open')
        session.add(external); session.flush()
        session.execute(delete(DemoTransaction).where((DemoTransaction.source_id==account.id)|(DemoTransaction.destination_id==account.id)))
        session.execute(delete(DemoLoan).where(DemoLoan.owner_id==owner.id))
        for offset in (1,2,3):
            day=advisor.add_months(today().replace(day=1),-offset).replace(day=15)
            stamp=datetime.combine(day,datetime.min.time(),timezone.utc)
            session.add(DemoTransaction(operation_id=uuid4(),source_id=None,destination_id=account.id,
                amount=income*100,flow_kind='income',created_at=stamp))
            session.add(DemoTransaction(operation_id=uuid4(),source_id=account.id,destination_id=external.id,
                amount=expenses*100,flow_kind='expense',category='bills',created_at=stamp))
        if installment:
            session.add(DemoLoan(operation_id=uuid4(),owner_id=owner.id,status='active',details={'monthly_payment':str(installment)}))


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
    assert a.client.get(root,headers=a.headers('bob')).json()['values']=={'existing_installments':'0.00'}
    seed_financial_records(a,'alice',20000,10000,1000)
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
    seed_financial_records(a,'new_customer',20000,8000,1000)
    r=a.client.post('/api/v1/assistant/chat',headers=headers,json={'message':'سماحيتي بالقرض','tool':'check_eligibility'})
    assert r.status_code==200,r.text
    data=r.json()['results'][0]['data']
    assert data['can_apply'] and data['max_installment']=='6000.00'
    assert data['source']=='classified_ledger_and_loan_records'
    assert a.client.put(endpoint,headers=headers,json={**profile,'monthly_expenses':'19500'}).status_code==200
    seed_financial_records(a,'new_customer',20000,19500,1000)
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


def test_database_allowance_checks_amount_term_and_stored_profile(setup):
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
    seed_financial_records(a,'new_customer',30000,14000,2000)
    body={'message':'سماحيتي بالقرض','tool':'check_eligibility','arguments':{'amount':'20000','months':12,'loan_type':'personal'}}
    r=a.client.post('/api/v1/assistant/chat',headers=headers,json=body)
    assert r.status_code==200,r.text
    data=r.json()['results'][0]['data']
    assert 'offers' not in data and data['can_apply']
    checks = {c['code']: c for c in data['checks']}
    assert checks['age_at_application']['ok'] and checks['age_at_application']['actual'] >= 21
    assert checks['monthly_income']['actual'] == '30000.00'
    assert checks['amount_range']['ok'] and checks['term_range']['ok']
    bad=a.client.post('/api/v1/assistant/chat',headers=headers,json={**body,'arguments':{
        **body['arguments'],'amount':'1000000','months':60,'monthly_income':'999999'}})
    assert bad.status_code==200,bad.text
    denied=bad.json()['results'][0]['data']
    checks = {c['code']: c for c in denied['checks']}
    assert not denied['can_apply'] and not checks['amount_range']['ok'] and not checks['term_range']['ok']
    assert checks['monthly_income']['actual'] == '30000.00'
    assert a.client.put('/api/v1/financial-profile',headers=headers,json={**budget,'monthly_income':'1000'}).status_code==200
    seed_financial_records(a,'new_customer',1000,14000,2000)
    updated=a.client.post('/api/v1/assistant/chat',headers=headers,json=body).json()['results'][0]['data']
    assert not updated['can_apply']
    assert not next(c for c in updated['checks'] if c['code']=='monthly_income')['ok']


def test_collateral_encrypted_owner_scoped_and_missing_table(api):
    from cryptography.fernet import Fernet
    from bankwise.database.models import FinancialProfile
    import io
    from pypdf import PdfWriter
    a = api
    a.app.state.banking_demo = True
    a.app.state.review_key = Fernet.generate_key().decode()
    with a.db.session() as s, s.begin():
        for name in ('alice', 'bob'):
            u = s.scalar(select(User).where(User.username == name))
            s.add(UserRole(user_id=u.id, role='customer'))
            a.users[name] = Principal(str(u.id), a.users[name].roles | {'customer'})
            s.add(DemoCustomer(owner_id=u.id, verified=True))
    stream = io.BytesIO()
    writer = PdfWriter(); writer.add_blank_page(width=200, height=200)
    writer.add_metadata({'/Title': 'x' * 20000}); writer.write(stream)
    raw = stream.getvalue()
    root = '/api/v1/financial-profile'
    for kind in ('car', 'home', 'job'):
        r = a.client.put(root + '/loan-collateral/' + kind, headers=a.headers('alice'),
                         files={'document': ('document.pdf', raw, 'application/pdf')})
        assert r.status_code == 200, r.text
        assert r.json()['kind'] == kind and r.json()['status'] == 'pending_review'
    with a.db.session() as s:
        u = s.scalar(select(User).where(User.username == 'alice'))
        stored = s.get(FinancialProfile, u.id).values['loan_collateral']
        assert stored['kind'] == 'job'
        assert Fernet(a.app.state.review_key.encode()).decrypt(stored['encrypted_document'].encode()) == raw
        bob = s.scalar(select(User).where(User.username == 'bob'))
        assert s.get(FinancialProfile, bob.id) is None
    for name in ('alice', 'bob'):
        assert a.client.get(root, headers=a.headers(name)).json()['values'] == {'existing_installments':'0.00'}
    assert a.client.put(root + '/loan-collateral/car', headers=a.headers('alice'),
        files={'document': ('bad.png', b'not an image', 'image/png')}).status_code == 422
    assert a.client.put(root + '/loan-collateral/invalid', headers=a.headers('alice'),
        files={'document': ('bad.pdf', b'bad pdf', 'application/pdf')}).status_code == 422
    assert a.client.put(root + '/loan-collateral/car', headers=a.headers('alice'),
        files={'document': ('large.pdf', b'x' * (5 * 1024 * 1024 + 1), 'application/pdf')}).status_code == 413
    for arguments in ({}, {'amount': '20000', 'months': 12, 'loan_type': 'personal'}):
        r = a.client.post('/api/v1/assistant/chat', headers=a.headers('alice'), json={
            'message': 'سماحيتي بالقرض', 'tool': 'check_eligibility', 'arguments': arguments})
        assert r.status_code == 200, r.text
        data = r.json()['results'][0]['data']
        assert data['decision'] == 'needs_data' and data['checks']
        assert all(c['ok'] is None for c in data['checks'] if c['code'] in data['missing'])
        assert any(c['code']=='kyc' and c['ok'] for c in data['checks'])
        assert 'encrypted_document' not in r.text


def test_automatic_finances_ignore_manual_budget_and_isolate_owner(api):
    from datetime import datetime, timezone
    from uuid import uuid4
    from bankwise.agents import advisor
    from bankwise.agents.finance import today
    from bankwise.database.models import DemoTransaction, DemoLoan
    a = api
    a.app.state.banking_demo = True
    with a.db.session() as s, s.begin():
        owners, accounts = {}, {}
        for name in ('alice', 'bob'):
            u = s.scalar(select(User).where(User.username == name))
            owners[name] = u.id
            s.add(UserRole(user_id=u.id, role='customer'))
            a.users[name] = Principal(str(u.id), a.users[name].roles | {'customer'})
            s.add(DemoCustomer(owner_id=u.id, verified=True))
            account = DemoAccount(owner_id=u.id, balance=10000000, status='open')
            s.add(account); s.flush(); accounts[name] = account.id
        end = today().replace(day=1)
        for offset in (1, 2, 3):
            day = advisor.add_months(end, -offset).replace(day=15)
            stamp = datetime.combine(day, datetime.min.time(), timezone.utc)
            s.add(DemoTransaction(operation_id=uuid4(), source_id=None, destination_id=accounts['alice'],
                amount=3000000, flow_kind='income', created_at=stamp))
            s.add(DemoTransaction(operation_id=uuid4(), source_id=accounts['alice'], destination_id=accounts['bob'],
                amount=800000, flow_kind='expense', category='bills', created_at=stamp))
            s.add(DemoTransaction(operation_id=uuid4(), source_id=accounts['bob'], destination_id=accounts['alice'],
                amount=9000000, flow_kind='transfer', created_at=stamp))
        s.add(DemoLoan(operation_id=uuid4(), owner_id=owners['alice'], status='active', details={'monthly_payment':'1000.00'}))
        s.add(DemoLoan(operation_id=uuid4(), owner_id=owners['alice'], status='pending_review', details={'monthly_payment':'9000.00'}))
        s.add(DemoLoan(operation_id=uuid4(), owner_id=owners['bob'], status='active', details={'monthly_payment':'2500.00'}))
    h=a.headers('alice'); root='/api/v1/financial-profile'
    assert a.client.put(root, headers=h, json={'monthly_income':'999999','monthly_expenses':'0','existing_installments':'0'}).status_code == 200
    result = a.client.get(root, headers=h).json()
    assert result['values'] == {'monthly_income':'30000.00', 'monthly_expenses':'8000.00', 'existing_installments':'1000.00'}
    assert result['source'] == 'classified_ledger_and_loan_records'
    bob = a.client.get(root, headers=a.headers('bob')).json()['values']
    assert 'monthly_income' not in bob and bob['existing_installments'] == '2500.00'
    with a.db.session() as s, s.begin():
        s.add(DemoTransaction(operation_id=uuid4(), source_id=None, destination_id=accounts['alice'],
            amount=500000, created_at=stamp))
    incomplete = a.client.get(root, headers=h).json()
    assert 'monthly_income' not in incomplete['values']
    assert incomplete['cashflow']['unclassified_transactions'] == 1
