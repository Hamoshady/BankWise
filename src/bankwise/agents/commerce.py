"""Server-owned fictional promotions and account-scoped demo cards."""
import secrets
from uuid import UUID
from sqlalchemy import select
from bankwise.database.models import DemoAccount, DemoCard, DemoLoan, DemoTransaction
from bankwise.agents.banking import money
from bankwise.core.errors import Conflict, InvalidInputError, NotFound

LIMITS=(5000,10000,25000,50000)
OFFERS={
    'bmw': {'id':'bmw','title':'BMW · انطلق بطريقتك','price_minor':120000000,'months':12,'image':'bmw.png','tag':'DRIVE YOUR NEXT'},
    'home': {'id':'home','title':'بيتك الجديد يبدأ هنا','price_minor':180000000,'months':36,'image':'home.png','tag':'ROOM FOR MORE'},
    'tech': {'id':'tech','title':'طوّر يومك. بالكامل.','price_minor':6000000,'months':6,'image':'tech.png','tag':'UPGRADE YOUR EVERYDAY'},
}

class InsufficientBalance(Conflict):
    def to_public(self):
        return {**super().to_public(), 'reason':'insufficient_balance'}


def offer(identifier):
    if identifier not in OFFERS:
        raise NotFound()
    row=OFFERS[identifier]
    payment=row['price_minor']//row['months']
    return {**row,'price':money(row['price_minor']),'monthly_payment':money(payment),
            'charge_now':money(payment),'remaining':money(row['price_minor']-payment),'demo':True}


def cards(bank):
    bank.require_kyc()
    accounts=bank.session.scalars(select(DemoAccount).where(DemoAccount.owner_id==bank.owner,DemoAccount.status=='open').order_by(DemoAccount.id)).all()
    # The standard virtual debit card is a stable view of an existing account.
    rows=[{'id':'debit-'+str(a.id),'number':'9900'+a.account_number,'kind':'debit',
           'account_id':str(a.id),'credit_limit':'0.00','default':True} for a in accounts]
    rows += [card_data(c) for c in bank.session.scalars(select(DemoCard).where(
        DemoCard.owner_id==bank.owner,DemoCard.account_id.in_([a.id for a in accounts])).order_by(DemoCard.id))]
    return {'cards':rows,'credit_limits':list(LIMITS),'demo':True}


def card_data(c):
    return {'id':str(c.id),'number':c.number,'kind':c.kind,'account_id':str(c.account_id),'credit_limit':money(c.credit_limit),'default':False}


def create_card(bank, body):
    bank.require_kyc()
    old=bank.session.scalar(select(DemoCard).where(DemoCard.request_id==body.request_id))
    if old:
        if old.owner_id!=bank.owner: raise NotFound()
        if str(old.account_id)!=str(body.account_id) or old.kind!=body.kind or old.credit_limit!=body.credit_limit*100: raise Conflict()
        return card_data(old)
    account=bank.account(body.account_id,lock=True)
    if account.status!='open': raise Conflict()
    if (body.kind=='credit' and body.credit_limit not in LIMITS) or (body.kind=='debit' and body.credit_limit!=0): raise InvalidInputError()
    if len(bank.session.scalars(select(DemoCard.id).where(DemoCard.owner_id==bank.owner)).all())>=5: raise Conflict()
    while True:
        number='9910'+''.join(str(secrets.randbelow(10)) for _ in range(12))
        if not bank.session.scalar(select(DemoCard.id).where(DemoCard.number==number)): break
    card=DemoCard(owner_id=bank.owner,account_id=account.id,request_id=body.request_id,number=number,kind=body.kind,credit_limit=body.credit_limit*100)
    bank.session.add(card);bank.session.flush()
    return card_data(card)


def prepare_purchase(bank,args):
    details=offer(args['promotion_id'])
    account=bank.account(args['account_id'],lock=True)
    if account.status!='open': raise Conflict()
    if account.balance<details['price_minor']//details['months']: raise InsufficientBalance()
    return account,details


def purchase(bank,args,operation_id):
    account,details=prepare_purchase(bank,args)
    payment=details['price_minor']//details['months']
    account.balance-=payment
    tx=DemoTransaction(operation_id=operation_id,source_id=account.id,destination_id=None,
        amount=payment,flow_kind='expense',category='installments',merchant=details['title'])
    loan=DemoLoan(operation_id=operation_id,owner_id=bank.owner,status='active',details={
        'promotion_id':details['id'],'title':details['title'],'account_id':str(account.id),
        'total':details['price'],'monthly_payment':details['monthly_payment'],
        'remaining':details['remaining'],'months_remaining':details['months']-1,
        'payments_made':1,'interest_rate':'0','fees':'0','source':'demo_promotion'})
    bank.session.add_all([tx,loan]);bank.session.flush()
    return {'id':str(tx.id),'reference':tx.reference,'status':'completed','title':details['title'],
            'charged':money(payment),'remaining':details['remaining'],'months_remaining':details['months']-1,'demo':True}
