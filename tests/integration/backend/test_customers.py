"""Administrative mutations run only against disposable PostgreSQL."""
from uuid import UUID, uuid4
import pytest
from sqlalchemy import select, func
from bankwise.core.security import Principal
from bankwise.core.passwords import verify_password
from bankwise.database.models import User, UserRole, DemoCustomer, DemoAccount, DemoTransaction, DemoDeposit
from test_onboarding import setup, api, password_hash, PASSWORD

ROOT='/api/v1/customers'

@pytest.fixture
def customers(setup, password_hash):
    api=setup
    with api.db.session() as s, s.begin():
        ids=[]; accounts=[]
        for i in range(2):
            u=User(username=f'client_{i}', password_hash=password_hash, roles=[UserRole(role='customer')])
            s.add(u);s.flush(); ids.append(u.id)
            s.add(DemoCustomer(owner_id=u.id,verified=True))
            a=DemoAccount(owner_id=u.id,balance=12300+i);s.add(a);s.flush();accounts.append(a.id)
        tx=DemoTransaction(operation_id=uuid4(),source_id=accounts[0],destination_id=accounts[1],amount=100)
        s.add(tx);s.flush()
        staff=s.scalar(select(User.id).where(User.username=='reader'))
        s.add(DemoDeposit(id=uuid4(),transaction_id=tx.id,actor_id=staff,note='Synthetic test receipt'))
    api.customer_ids=ids;api.account_ids=accounts
    return api

def test_search_permissions_and_protected_staff(customers):
    a=customers; uid=a.customer_ids[0]
    assert a.client.get(ROOT).status_code==401
    assert a.client.get(ROOT,headers=a.headers()).status_code==403
    r=a.client.get(ROOT+'?q=client_0',headers=a.staff)
    assert r.status_code==200 and len(r.json()['customers'])==1
    assert 'password_hash' not in r.text
    staff=a.users['reader'].subject_id
    r=a.client.request('DELETE',ROOT+'/'+staff,headers=a.staff,json={'confirmation':'reader','confirmed':True})
    assert r.status_code==403
    for method,path,payload in [('PATCH',f'/{uid}',{'username':'changed','phone':'','active':True}),('POST',f'/{uid}/password',{'password':PASSWORD,'confirmation':PASSWORD}),('DELETE',f'/{uid}',{'confirmation':'client_0','confirmed':True})]:
        assert a.client.request(method,ROOT+path,headers=a.headers(),json=payload).status_code==403

def test_edit_reset_disable_and_reenable(customers):
    a=customers;uid=a.customer_ids[0];path=ROOT+'/'+str(uid)
    token=a.app.state.runtime.service.issue_token(Principal(str(uid),frozenset({'customer'})))
    h={'Authorization':'Bearer '+token}
    r=a.client.patch(path,headers=a.staff,json={'username':'updated_customer','phone':'01012345678','active':False})
    assert r.status_code==200,r.text
    assert a.client.get('/api/v1/onboarding/mine',headers=h).status_code==401
    new='New-synthetic-password-123'
    assert a.client.post(path+'/password',headers=a.staff,json={'password':new,'confirmation':'Different-password-123'}).status_code==422
    r=a.client.post(path+'/password',headers=a.staff,json={'password':new,'confirmation':new})
    assert r.status_code==200,r.text
    with a.db.session() as s:
        u=s.get(User,uid);assert verify_password(u.password_hash,new)
        assert not u.active and u.phone_verified_at is None
        assert s.get(DemoAccount,a.account_ids[0]).balance==12300
    r=a.client.patch(path,headers=a.staff,json={'username':'updated_customer','phone':'01012345678','active':True})
    assert r.status_code==200
    assert a.client.get('/api/v1/onboarding/mine',headers=h).status_code==401

def test_delete_nonzero_account_and_shared_transaction(customers):
    a=customers; uid=a.customer_ids[0];path=ROOT+'/'+str(uid)
    r=a.client.get(path+'/deletion-preview',headers=a.staff)
    assert r.status_code==200 and r.json()['transactions_to_delete']==1
    r=a.client.request('DELETE',path,headers=a.staff,json={'confirmation':'wrong_name','confirmed':True})
    assert r.status_code==422
    with a.db.session() as s: assert s.get(User,uid) is not None
    r=a.client.request('DELETE',path,headers=a.staff,json={'confirmation':'client_0','confirmed':True})
    assert r.status_code==200,r.text
    assert r.json()['transactions_deleted']==1
    with a.db.session() as s:
        assert s.get(User,uid) is None
        assert s.get(DemoAccount,a.account_ids[0]) is None
        assert s.get(DemoAccount,a.account_ids[1]).balance==12301
        assert s.scalar(select(func.count()).select_from(DemoTransaction))==0
        assert s.scalar(select(func.count()).select_from(DemoDeposit))==0
    assert a.client.request('DELETE',path,headers=a.staff,json={'confirmation':'client_0','confirmed':True}).status_code==404

def test_delete_clears_deposit_receipts_and_research_grants(customers):
    from bankwise.database.financial_schema import client, district, grants
    a=customers; uid=a.customer_ids[0]
    grant_client=999999
    with a.db.session() as s, s.begin():
        s.execute(district.insert().values(district_id=grant_client))
        s.execute(client.insert().values(client_id=grant_client, district_id=grant_client))
        s.execute(grants.insert().values(owner_id=uid, client_id=grant_client))
        # A receipt the deleted user recorded for another customer's account: its transaction must
        # survive (the owner's balance is untouched) but the actor reference must not block deletion.
        tx=DemoTransaction(operation_id=uuid4(), destination_id=a.account_ids[1], amount=500)
        s.add(tx); s.flush()
        deposit_id=uuid4()
        s.add(DemoDeposit(id=deposit_id, transaction_id=tx.id, actor_id=uid, note='Synthetic staff receipt'))
    r=a.client.request('DELETE',ROOT+'/'+str(uid),headers=a.staff,json={'confirmation':'client_0','confirmed':True})
    assert r.status_code==200,r.text
    with a.db.session() as s:
        assert s.get(User,uid) is None
        assert s.get(DemoDeposit,deposit_id) is None
        assert s.scalar(select(func.count()).select_from(grants).where(grants.c.owner_id==uid))==0
        assert s.get(DemoAccount,a.account_ids[1]).balance==12301
        assert s.scalar(select(func.count()).select_from(DemoTransaction))==1

def test_unique_edit_rolls_back(customers):
    a=customers;uid=a.customer_ids[0]
    r=a.client.patch(ROOT+'/'+str(uid),headers=a.staff,json={'username':'client_1','phone':'','active':False})
    assert r.status_code==409
    with a.db.session() as s:
        assert s.get(User,uid).username=='client_0' and s.get(User,uid).active

def test_delete_onboarded_customer_and_application(setup):
    from test_onboarding import prepare, decision
    from bankwise.database.models import OnboardingApplication, SignupChallenge
    a=setup
    app,h=prepare(a)
    assert a.client.post('/api/v1/onboarding/submit',headers=h).status_code==200
    assert decision(a,app).status_code==200
    with a.db.session() as s:
        uid=s.scalar(select(User.id).where(User.username=='new_customer'))
    r=a.client.patch(ROOT+'/'+str(uid),headers=a.staff,json={'username':'renamed_customer','phone':'01012345678','active':True})
    assert r.status_code==200,r.text
    r=a.client.request('DELETE',ROOT+'/'+str(uid),headers=a.staff,json={'confirmation':'renamed_customer','confirmed':True})
    assert r.status_code==200,r.text
    with a.db.session() as s:
        assert s.get(OnboardingApplication,UUID(app['id'])) is None
        assert s.scalar(select(func.count()).select_from(SignupChallenge))==0


def test_delete_rollback_on_audit_failure(customers, monkeypatch):
    a=customers;uid=a.customer_ids[0]
    def fail(*args): raise RuntimeError('synthetic audit failure')
    monkeypatch.setattr(a.app.state.runtime.service,'record_access',fail)
    r=a.client.request('DELETE',ROOT+'/'+str(uid),headers=a.staff,json={'confirmation':'client_0','confirmed':True})
    assert r.status_code==500
    with a.db.session() as s:
        assert s.get(User,uid) is not None
        assert s.get(DemoAccount,a.account_ids[0]).balance==12300
        assert s.scalar(select(func.count()).select_from(DemoTransaction))==1

def test_national_id_search_and_saved_registration(setup):
    from test_onboarding import prepare, decision, DATA
    a=setup;app,h=prepare(a)
    assert a.client.post('/api/v1/onboarding/submit',headers=h).status_code==200
    assert decision(a,app).status_code==200
    for query in [DATA['national_id'], DATA['national_id'].translate(str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩'))]:
        result=a.client.post(ROOT+'/search',headers=a.staff,json={'query':query})
        assert result.status_code==200,result.text
        assert len(result.json()['customers'])==1
        uid=result.json()['customers'][0]['id']
    result=a.client.get(ROOT+'/'+uid+'/profile',headers=a.staff)
    assert result.status_code==200,result.text
    data=result.json()['registration']
    assert data['fields']['national_id']==DATA['national_id']
    assert data['kyc']['email']==DATA['email']
    assert all(data.get(key) for key in ('front', 'back', 'selfie'))
    assert 'ocr' not in data and 'flags' not in data and 'session_digest' not in data
    assert a.client.get(ROOT+'/'+uid+'/profile',headers=a.headers()).status_code==403
    assert a.client.post(ROOT+'/search',headers=a.headers(),json={'query':DATA['national_id']}).status_code==403
    assert a.client.post(ROOT+'/search',headers=a.staff,json={'query':'29901010101011'}).json()['customers']==[]


def test_legacy_missing_registration_and_ocr(customers):
    from bankwise.api.routers.onboarding import now, encode
    from datetime import timedelta
    from starlette.requests import Request
    from bankwise.database.models import OnboardingApplication
    a=customers;uid=a.customer_ids[0]
    assert a.client.get(ROOT+'/'+str(uid)+'/profile',headers=a.staff).json()['registration'] is None
    request=Request({'type':'http','app':a.app,'headers':[]})
    with a.db.session() as s,s.begin():
        s.add(OnboardingApplication(user_id=uid,phone_digest='synthetic-digest',status='active',
            expires_at=now()+timedelta(days=7),encrypted_data=encode(request,{'fields':{'full_name':'Synthetic'}})))
    data=a.client.get(ROOT+'/'+str(uid)+'/profile',headers=a.staff).json()['registration']
    assert data['front'] is None and data['fields']['full_name']=='Synthetic'


def test_staff_reads_do_not_exhaust_deposit_budget(customers):
    a=customers
    for _ in range(12):
        assert a.client.post(ROOT+'/search',headers=a.staff,json={'query':'client'}).status_code==200
        assert a.client.get('/api/v1/onboarding/deposit/accounts',headers=a.staff).status_code==200
    operation=str(uuid4())
    payload={'account_id':str(a.account_ids[1]),'amount':'12.34','operation_id':operation,'note':'Synthetic deposit','confirmed':True}
    for _ in range(2):
        response=a.client.post('/api/v1/onboarding/deposit',headers=a.staff,json=payload)
        assert response.status_code==201,response.text
    with a.db.session() as s:
        assert s.get(DemoAccount,a.account_ids[1]).balance==12301+1234
        assert s.scalar(select(func.count()).select_from(DemoTransaction).where(DemoTransaction.operation_id==UUID(operation)))==1

def test_mixed_customer_deletion_clears_graph_and_phone_drafts(customers):
    from bankwise.database.graph_schema import checkpoints,writes
    from bankwise.database.models import OnboardingApplication
    from bankwise.api.routers.onboarding import now, private_digest
    from starlette.requests import Request
    from datetime import timedelta
    a=customers;uid=a.customer_ids[0]
    request=Request({'type':'http','app':a.app,'headers':[]})
    phone='+201055555001'
    with a.db.session() as s,s.begin():
        u=s.get(User,uid);u.phone_e164=phone;u.roles.append(UserRole(role='operator'))
        s.add(OnboardingApplication(phone_digest=private_digest(request,'phone',phone),status='cancelled',expires_at=now()+timedelta(days=1)))
        s.execute(checkpoints.insert().values(thread_id='synthetic-thread',checkpoint_ns='',checkpoint_id='1',owner_id=uid,conversation_id=uuid4(),checkpoint={},meta={}))
        s.execute(writes.insert().values(thread_id='synthetic-thread',checkpoint_ns='',checkpoint_id='1',task_id='t',idx=0,channel='test',value={}))
    assert any(r['id']==str(uid) for r in a.client.post(ROOT+'/search',headers=a.staff,json={'query':'client_0'}).json()['customers'])
    r=a.client.request('DELETE',ROOT+'/'+str(uid),headers=a.staff,json={'confirmation':'client_0','confirmed':True})
    assert r.status_code==200,r.text
    with a.db.session() as s:
        assert s.scalar(select(func.count()).select_from(checkpoints))==0
        assert s.scalar(select(func.count()).select_from(writes))==0
        assert s.scalar(select(func.count()).select_from(OnboardingApplication))==0
    ch=a.client.post('/api/v1/onboarding/phone',json={'phone':phone})
    assert ch.status_code==201,ch.text
    cid=ch.json()['challenge_id']
    code=a.client.get('/api/v1/onboarding/dev/otp/'+cid).json()['otp']
    result=a.client.post('/api/v1/onboarding/phone/verify',json={'challenge_id':cid,'otp':code})
    assert result.status_code==200 and result.json()['status']=='draft'


def test_delete_cards_and_cascaded_customer_data(customers):
    from datetime import datetime, timedelta, timezone
    from bankwise.database.models import DemoCard, FinancialProfile, PasswordResetChallenge, RagDocument, RagChunk
    a = customers
    uid, other = a.customer_ids
    expires = datetime.now(timezone.utc) + timedelta(minutes=5)
    with a.db.session() as s, s.begin():
        for owner, account, number in [(uid, a.account_ids[0], '4000000000000001'), (other, a.account_ids[1], '4000000000000002')]:
            s.add(DemoCard(owner_id=owner, account_id=account, request_id=uuid4(), number=number, kind='debit', credit_limit=0))
            document = RagDocument(owner_id=owner, source='synthetic', model_id='synthetic')
            s.add(document); s.flush()
            s.add(RagChunk(document_id=document.id, chunk_id='1', text='Synthetic knowledge', embedding=[0.0]*16, dimension=16))
            s.add(FinancialProfile(owner_id=owner, values={'income': 100}))
            s.add(PasswordResetChallenge(user_id=owner, phone='+201055555001', otp_hash='synthetic', expires_at=expires))
    token = a.app.state.runtime.service.issue_token(Principal(str(uid), frozenset({'customer'})))
    response = a.client.request('DELETE', ROOT+'/'+str(uid), headers=a.staff, json={'confirmation':'client_0','confirmed':True})
    assert response.status_code == 200, response.text
    with a.db.session() as s:
        assert s.get(User, uid) is None
        for model, column in [(RagDocument, RagDocument.owner_id), (DemoCard, DemoCard.owner_id), (FinancialProfile, FinancialProfile.owner_id), (PasswordResetChallenge, PasswordResetChallenge.user_id)]:
            assert s.scalar(select(func.count()).select_from(model).where(column == uid)) == 0
            assert s.scalar(select(func.count()).select_from(model).where(column == other)) == 1
        assert s.scalar(select(func.count()).select_from(RagChunk)) == 1
    assert a.client.get('/api/v1/onboarding/mine', headers={'Authorization':'Bearer '+token}).status_code == 401
