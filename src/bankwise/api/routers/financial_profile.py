from typing import Literal
from uuid import UUID
from fastapi import APIRouter,Depends,Request
from pydantic import BaseModel,ConfigDict,Field
from bankwise.api.deps import get_session,get_security
from bankwise.api.routers.rag import principal_for
from bankwise.agents.banking import DemoBanking
from bankwise.agents.contracts import Arguments
from bankwise.agents.customer_finance import FIELDS,stored_values,save_values,ledger_analysis,declared_values,financial_health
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
    declared = declared_values(bank)
    return {'values':stored_values(bank),'declared_values':declared, 'health':financial_health(declared),
            'cashflow':ledger_analysis(bank),'source':'classified_ledger_and_loan_records'}

@router.put('')
def save(body:Arguments,request:Request,user=Depends(principal),session=Depends(get_session),security=Depends(get_security)):
    values=body.model_dump(mode='json',exclude_none=True)
    if set(values)-FIELDS: raise InvalidInputError()
    bank=bank_for(request,session,user); bank.require_kyc()
    merged={**declared_values(bank),**values}
    if 'monthly_expenses' in merged and 'expense_categories' in merged:
        from decimal import Decimal
        if sum(map(Decimal,merged['expense_categories'].values()))>Decimal(merged['monthly_expenses']): raise InvalidInputError()
    from decimal import Decimal
    if 'monthly_expenses' in merged and Decimal(merged.get('existing_installments',0))>Decimal(merged['monthly_expenses']):
        raise InvalidInputError('Total expenses must include instalments')
    save_values(bank,values); security.record_access('finance.profile_updated',user.subject_id); session.commit()
    return {'values':declared_values(bank),'health':financial_health(declared_values(bank)),'source':'self_reported'}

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


@router.put('/loan-collateral/{kind}')
async def save_collateral(kind: Literal['car', 'home', 'job'], request: Request,
                         user=Depends(principal), session=Depends(get_session), security=Depends(get_security)):
    """Store one encrypted collateral document per customer, never in chat/model context."""
    from io import BytesIO
    from datetime import datetime, timezone
    from cryptography.fernet import Fernet
    from pypdf import PdfReader
    from starlette.datastructures import UploadFile
    from bankwise.database.models import FinancialProfile
    from bankwise.core.errors import ServiceUnavailable
    bank = bank_for(request, session, user)
    bank.require_kyc()
    key = request.app.state.review_key
    if not key:
        raise ServiceUnavailable()
    async with request.form(max_files=1, max_fields=0) as form:
        document = form.get('document')
        if not isinstance(document, UploadFile):
            raise InvalidInputError('Upload a PDF document')
        raw = await document.read(5 * 1024 * 1024 + 1)
    if len(raw) > 5 * 1024 * 1024:
        from bankwise.core.errors import PayloadTooLarge
        raise PayloadTooLarge()
    if not raw:
        raise InvalidInputError('Upload a readable, unencrypted PDF')
    try:
        if not raw.startswith(b'%PDF-'):
            raise ValueError('not PDF')
        pdf = PdfReader(BytesIO(raw), strict=True)
        if pdf.is_encrypted or not 1 <= len(pdf.pages) <= 100:
            raise ValueError('PDF must be readable, unencrypted and at most 100 pages')
        for page in pdf.pages:
            _ = page.mediabox
    except Exception as exc:
        raise InvalidInputError('Upload a readable, unencrypted PDF') from exc
    row = session.get(FinancialProfile, bank.owner)
    if row is None:
        row = FinancialProfile(owner_id=bank.owner, values={})
        session.add(row)
    metadata = {'kind': kind, 'status': 'pending_review', 'uploaded_at': datetime.now(timezone.utc).isoformat(), 'content_type':'application/pdf', 'pages':len(pdf.pages)}
    encrypted = Fernet(key.encode() if isinstance(key, str) else key).encrypt(raw).decode()
    row.values = {**row.values, 'loan_collateral': {**metadata, 'encrypted_document': encrypted}}
    security.record_access('finance.collateral_uploaded', user.subject_id)
    session.commit()
    return metadata


class AdvisorMessage(BaseModel):
    model_config = ConfigDict(extra='forbid')
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: UUID | None = None


def advisor_response(row):
    return {'conversation_id': str(row.id), **row.state['goal_advisor']}


@router.get('/advisor/latest')
def latest_advisor(request: Request, user=Depends(principal), session=Depends(get_session)):
    from bankwise.database.models import AssistantConversation
    bank = bank_for(request, session, user); bank.require_kyc()
    row = session.scalar(select(AssistantConversation).where(
        AssistantConversation.owner_id == bank.owner,
        AssistantConversation.state['kind'].as_string() == 'goal_advisor'
    ).order_by(AssistantConversation.updated_at.desc()).limit(1))
    return advisor_response(row) if row else None


@router.get('/advisor/conversations')
def advisor_conversations(request: Request, user=Depends(principal), session=Depends(get_session)):
    from bankwise.database.models import AssistantConversation
    bank = bank_for(request, session, user); bank.require_kyc()
    rows = session.scalars(select(AssistantConversation).where(
        AssistantConversation.owner_id == bank.owner,
        AssistantConversation.state['kind'].as_string() == 'goal_advisor'
    ).order_by(AssistantConversation.updated_at.desc()).limit(100)).all()
    return {'conversations': [{'id': str(row.id), 'updated_at': row.updated_at.isoformat(),
        'title': next((m['content'][:80] for m in row.state['goal_advisor'].get('messages', [])
                       if m['role'] == 'user'), 'هدف سابق')} for row in rows]}


@router.get('/advisor/conversations/{conversation_id}')
def advisor_conversation(conversation_id: UUID, request: Request, user=Depends(principal), session=Depends(get_session)):
    from bankwise.database.models import AssistantConversation
    bank = bank_for(request, session, user); bank.require_kyc()
    row = session.scalar(select(AssistantConversation).where(
        AssistantConversation.id == conversation_id, AssistantConversation.owner_id == bank.owner))
    if row is None or row.state.get('kind') != 'goal_advisor': raise NotFound()
    return advisor_response(row)


@router.post('/advisor/chat')
def advisor_chat(body: AdvisorMessage, request: Request, user=Depends(principal),
                 session=Depends(get_session), security=Depends(get_security)):
    from bankwise.database.models import AssistantConversation
    from bankwise.agents.goal_advisor import advance
    bank = bank_for(request, session, user); bank.require_kyc()
    if not body.message.strip(): raise InvalidInputError()
    if body.conversation_id:
        row = session.scalar(select(AssistantConversation).where(
            AssistantConversation.id == body.conversation_id,
            AssistantConversation.owner_id == bank.owner).with_for_update())
        if row is None or row.state.get('kind') != 'goal_advisor': raise NotFound()
    else:
        row = AssistantConversation(owner_id=bank.owner, state={'kind':'goal_advisor'})
        session.add(row)
    result = advance(bank, row.state.get('goal_advisor'), body.message)
    row.state = {'kind':'goal_advisor','goal_advisor':result}
    session.flush()
    security.record_access('finance.advisor_message', user.subject_id)
    response = advisor_response(row)
    session.commit()
    return response
