from typing import Literal
from uuid import UUID
from fastapi import APIRouter,Depends,Request
from pydantic import BaseModel,ConfigDict,Field
from bankwise.api.deps import get_session,get_security
from bankwise.api.routers.rag import principal_for
from bankwise.agents.banking import DemoBanking
from bankwise.agents.contracts import Arguments
from bankwise.agents.customer_finance import FIELDS,stored_values,save_values,ledger_analysis
from bankwise.database.models import DemoTransaction
from bankwise.core.errors import InvalidInputError,NotFound
from sqlalchemy import select

router=APIRouter(prefix='/api/v1/financial-profile',tags=['assistant'])
principal=principal_for('assistant:use','rag_read')
def bank_for(request,session,user):
    if not request.app.state.banking_demo: raise NotFound()
    return DemoBanking(session,user.subject_id)

@router.get('')
def read(request:Request,user=Depends(principal),session=Depends(get_session)):
    bank=bank_for(request,session,user)
    return {'values':stored_values(bank),'cashflow':ledger_analysis(bank),'source':'declared_profile_or_classified_ledger'}

@router.put('')
def save(body:Arguments,request:Request,user=Depends(principal),session=Depends(get_session),security=Depends(get_security)):
    values=body.model_dump(mode='json',exclude_none=True)
    if set(values)-FIELDS: raise InvalidInputError()
    bank=bank_for(request,session,user); bank.require_kyc()
    merged={**stored_values(bank),**values}
    if 'monthly_expenses' in merged and 'expense_categories' in merged:
        from decimal import Decimal
        if sum(map(Decimal,merged['expense_categories'].values()))>Decimal(merged['monthly_expenses']): raise InvalidInputError()
    from decimal import Decimal
    if 'monthly_expenses' in merged and Decimal(merged.get('existing_installments',0))>Decimal(merged['monthly_expenses']):
        raise InvalidInputError('Total expenses must include instalments')
    save_values(bank,values); security.record_access('finance.profile_updated',user.subject_id); session.commit()
    return {'values':stored_values(bank),'source':'self_reported'}

class Classification(BaseModel):
    model_config=ConfigDict(extra='forbid')
    flow_kind:Literal['income','expense','transfer']
    category:Literal['food','shopping','transport','bills','health','education','entertainment','other']|None=None
    merchant:str|None=Field(default=None,max_length=60)

@router.put('/transactions/{transaction_id}')
def classify(transaction_id:UUID,body:Classification,request:Request,user=Depends(principal),session=Depends(get_session),security=Depends(get_security)):
    bank=bank_for(request,session,user); bank.require_kyc()
    tx=session.scalar(select(DemoTransaction).where(DemoTransaction.id==transaction_id).with_for_update())
    if not tx: raise NotFound()
    # Shared ledger transfers cannot be relabelled as salary or spending by either party.
    if tx.source_id is not None and tx.destination_id is not None and body.flow_kind != 'transfer':
        raise InvalidInputError('Account transfers must remain transfers')
    # Only the sender can classify an outgoing payment; income can only be tagged by its recipient.
    bank.account(tx.destination_id if body.flow_kind=='income' else tx.source_id or tx.destination_id)
    if body.flow_kind=='expense' and tx.source_id is None: raise InvalidInputError()
    tx.flow_kind=body.flow_kind; tx.category=body.category; tx.merchant=body.merchant
    security.record_access('finance.transaction_classified',user.subject_id); session.commit()
    return {'status':'saved'}
