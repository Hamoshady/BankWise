from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4,UUID
from sqlalchemy import select
import pytest
from test_api import api,password_hash
from bankwise.core.security import Principal
from bankwise.database.models import User,UserRole,DemoCustomer,DemoAccount,DemoTransaction,DemoLoan,DemoCard

ROOT='/api/v1/assistant'

@pytest.fixture
def shop(api):
    a=api;a.app.state.banking_demo=True
    a.accounts={}
    with a.db.session() as s,s.begin():
        for name in ('alice','bob'):
            user=s.scalar(select(User).where(User.username==name))
            s.add(UserRole(user_id=user.id,role='customer'))
            a.users[name]=Principal(str(user.id),a.users[name].roles|{'customer'})
            s.add(DemoCustomer(owner_id=user.id,verified=True))
            account=DemoAccount(owner_id=user.id,balance=20000000,status='open')
            s.add(account);s.flush();a.accounts[name]=str(account.id)
    return a


def prepare(a,name='alice',promotion='tech'):
    r=a.client.post(ROOT+'/chat',headers=a.headers(name),json={'message':'buy offer','tool':'purchase_offer',
        'arguments':{'account_id':a.accounts[name],'promotion_id':promotion}})
    assert r.status_code==200,r.text
    operation=r.json()['operation']
    code=a.client.get(ROOT+'/demo/otp/'+operation['id'],headers=a.headers(name)).json()['otp']
    return operation,code


def test_cards_owner_scope_limit_validation_and_replay(shop):
    a=shop;h=a.headers('alice')
    default=a.client.get(ROOT+'/cards',headers=h).json()['cards']
    assert len(default)==1 and default[0]['kind']=='debit' and len(default[0]['number'])==16
    body={'account_id':a.accounts['alice'],'kind':'credit','credit_limit':25000,'request_id':str(uuid4())}
    r=a.client.post(ROOT+'/cards',headers=h,json=body);assert r.status_code==200,r.text
    assert r.json()['credit_limit']=='25000.00'
    assert a.client.post(ROOT+'/cards',headers=h,json=body).json()['id']==r.json()['id']
    assert len(a.client.get(ROOT+'/cards',headers=a.headers('bob')).json()['cards'])==1
    assert a.client.post(ROOT+'/cards',headers=h,json={**body,'request_id':str(uuid4()),'account_id':a.accounts['bob']}).status_code==404
    assert a.client.post(ROOT+'/cards',headers=h,json={**body,'request_id':str(uuid4()),'credit_limit':999999}).status_code==422
    assert a.client.post(ROOT+'/cards',headers=h,json={**body,'request_id':str(uuid4()),'kind':'debit'}).status_code==422


def test_purchase_otp_atomic_replay_and_ledger(shop):
    a=shop;h=a.headers('alice');op,code=prepare(a)
    assert op['purchase']['charge_now']=='10000.00'
    with a.db.session() as s:assert s.get(DemoAccount,UUID(a.accounts['alice'])).balance==20000000
    path=ROOT+'/operations/'+op['id']+'/confirm'
    wrong='000000' if code!='000000' else '111111'
    assert a.client.post(path,headers=h,json={'approved':True,'otp':wrong}).json()['status']=='invalid_otp'
    assert a.client.post(path,headers=a.headers('bob'),json={'approved':True,'otp':code}).status_code==404
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:a.client.post(path,headers=h,json={'approved':True,'otp':code}),range(2)))
    assert all(r.status_code==200 and r.json()['status']=='completed' for r in results)
    with a.db.session() as s:
        assert s.get(DemoAccount,UUID(a.accounts['alice'])).balance==19000000
        tx=s.scalars(select(DemoTransaction).where(DemoTransaction.operation_id==UUID(op['id']))).all()
        assert len(tx)==1 and tx[0].flow_kind=='expense' and tx[0].destination_id is None
        loan=s.scalar(select(DemoLoan).where(DemoLoan.operation_id==UUID(op['id'])))
        assert loan.details['remaining']=='50000.00' and loan.details['months_remaining']==5
    assert a.client.get('/api/v1/financial-profile',headers=h).json()['values']['existing_installments']=='10000.00'
    rows=a.client.post(ROOT+'/chat',headers=h,json={'message':'statement','tool':'get_statement'}).json()['results'][0]['data']['transactions']
    assert rows[0]['direction']=='debit' and rows[0]['kind']=='purchase'


def test_insufficient_cancel_and_changed_balance(shop):
    a=shop;h=a.headers('alice');op,code=prepare(a,'alice','bmw')
    with a.db.session() as s,s.begin():s.get(DemoAccount,UUID(a.accounts['alice'])).balance=1
    path=ROOT+'/operations/'+op['id']+'/confirm'
    r=a.client.post(path,headers=h,json={'approved':True,'otp':code})
    assert r.status_code==409 and r.json()['error']['reason']=='insufficient_balance'
    assert a.client.post(path,headers=h,json={'approved':False,'otp':''}).json()['status']=='cancelled'
    with a.db.session() as s:
        assert s.get(DemoAccount,UUID(a.accounts['alice'])).balance==1
        assert not s.scalar(select(DemoTransaction.id))
    r=a.client.post(ROOT+'/chat',headers=h,json={'message':'buy','tool':'purchase_offer','arguments':{
        'account_id':a.accounts['alice'],'promotion_id':'tech'}})
    assert r.status_code==409 and r.json()['error']['reason']=='insufficient_balance'
    r=a.client.post(ROOT+'/chat',headers=h,json={'message':'buy','tool':'purchase_offer','arguments':{
        'account_id':a.accounts['alice'],'promotion_id':'tech','amount':'1'}})
    assert r.status_code==422
