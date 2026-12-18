"""Destructive administration of sandbox customers, separate from historical data."""
from uuid import UUID
from fastapi import APIRouter, Depends, Query, Request
from pydantic import Field, SecretStr
from sqlalchemy import delete, select, update, or_, text, func
from sqlalchemy.exc import IntegrityError
from bankwise.api.deps import get_session, get_security
from bankwise.api.routers.rag import principal_for
from bankwise.api.routers.onboarding import Input, sandbox, normalized_phone, decode, encode, private_digest
from bankwise.core.errors import Conflict, NotFound, PermissionDenied, InvalidInputError
from bankwise.core.passwords import hash_password
from bankwise.database.accounts import normalize_username
from bankwise.database.financial_schema import grants
from bankwise.database.graph_schema import checkpoints, writes
from bankwise.database.models import (User, UserRole, DemoCustomer, DemoAccount, DemoTransaction,
    DemoDeposit, DemoLoan, DemoCard, AssistantConversation, AssistantOperation, AssistantAudit,
    IdentityReview, IdentityRequest, OnboardingApplication, SignupChallenge, OtpChallenge)

router = APIRouter(prefix='/api/v1/customers', tags=['customers'])
manager = principal_for('customers:manage', 'staff_write')
reader = principal_for('customers:manage', 'staff_read')
CUSTOMER_ROLES = {'customer', 'applicant', 'identity_processor', 'operator', 'knowledge_user'}

def target(session, uid, actor):
    user = session.scalar(select(User).where(User.id == uid).with_for_update())
    if not user: raise NotFound()
    roles = {r.role for r in user.roles}
    if str(uid) == actor.subject_id or not roles.intersection({'customer', 'applicant'}) or not roles <= CUSTOMER_ROLES:
        raise PermissionDenied()
    return user

def details(session, user):
    from decimal import Decimal
    accounts = session.scalars(select(DemoAccount).where(DemoAccount.owner_id == user.id)).all()
    return {'id': str(user.id), 'username': user.username, 'phone': user.phone_e164 or '',
            'active': user.active, 'accounts': [{'account_number': a.account_number,
            'balance': str(Decimal(a.balance) / 100)} for a in accounts]}

def invalidate(session, security, actor, uid):
    session.execute(update(OtpChallenge).where(OtpChallenge.user_id == uid,
        OtpChallenge.status == 'pending').values(status='superseded'))
    security.revoke_subject(actor, str(uid), permission='customers:manage')

@router.get('')
def customers(request: Request, q: str = Query('', max_length=64), offset: int = Query(0, ge=0),
              actor=Depends(reader), session=Depends(get_session)):
    sandbox(request)
    eligible = select(UserRole.user_id).where(UserRole.role.in_(['customer','applicant']))
    privileged = select(UserRole.user_id).where(UserRole.role.not_in(CUSTOMER_ROLES))
    query = select(User).where(User.id.in_(eligible), User.id.not_in(privileged))
    if q:
        import unicodedata
        numeric = ''.join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in q.strip())
        identity_matches = []
        if len(numeric) == 14 and numeric.isascii() and numeric.isdigit():
            identity_matches = [User.id.in_(select(OnboardingApplication.user_id).where(
                OnboardingApplication.identity_digest == private_digest(request, 'identity', numeric)))]
        query = query.where(or_(*identity_matches,User.username.contains(q, autoescape=True),
            User.phone_e164.contains(q, autoescape=True), User.id.in_(select(DemoAccount.owner_id).where(DemoAccount.account_number == q))))
    rows = session.scalars(query.order_by(User.username).offset(offset).limit(50)).all()
    return {'customers': [details(session, u) for u in rows]}

class Search(Input):
    query: str = Field(default='', max_length=64)
    offset: int = Field(default=0, ge=0)

@router.post('/search')
def search(body: Search, request: Request, actor=Depends(reader), session=Depends(get_session), security=Depends(get_security)):
    # POST keeps a searched national ID out of URL/history/access logs.
    security.record_access('customers.searched', actor.subject_id)
    return customers(request, q=body.query, offset=body.offset, actor=actor, session=session)

@router.get('/{uid}/profile')
def profile(uid: UUID, request: Request, actor=Depends(reader), session=Depends(get_session), security=Depends(get_security)):
    sandbox(request)
    user = target(session, uid, actor)
    app = session.scalar(select(OnboardingApplication).where(OnboardingApplication.user_id == uid))
    security.record_access('customers.profile_read', actor.subject_id)
    result = details(session, user)
    if not app:
        return {**result, 'registration': None}
    data = decode(request, app)
    # Staff-only allowlist: never expose application tokens or OTPs.
    return {**result, 'registration': {
        'status': app.status, 'reference': 'BW-' + str(app.id).upper(),
        'created_at': app.created_at.isoformat(), 'phone_verified': app.phone_verified,
        'fields': data.get('fields', {}), 'kyc': data.get('kyc', {}),
        'front': data.get('front'), 'back': data.get('back'), 'selfie': data.get('selfie'),
        'signup_phone': data.get('phone'), 'reason': app.reason}}

class Edit(Input):
    username: str = Field(min_length=3, max_length=64)
    phone: str = Field(max_length=20)
    active: bool

@router.patch('/{uid}')
def edit(uid: UUID, body: Edit, request: Request, actor=Depends(manager), session=Depends(get_session), security=Depends(get_security)):
    sandbox(request)
    name = normalize_username(body.username)
    phone = normalized_phone(body.phone) if body.phone else None
    try:
        with session.begin():
            user = target(session, uid, actor)
            phone_changed = user.phone_e164 != phone
            if phone_changed: user.phone_verified_at = None
            user.username, user.phone_e164, user.active = name, phone, body.active
            app = session.scalar(select(OnboardingApplication).where(OnboardingApplication.user_id == uid).with_for_update())
            if app:
                data = decode(request, app); data['username'] = name
                if phone_changed:
                    if not phone: raise InvalidInputError('onboarded customer requires a phone')
                    data['phone'] = phone
                    app.phone_digest = private_digest(request, 'phone', phone)
                    app.phone_verified = False
                app.encrypted_data = encode(request, data)
                app.session_digest = None
            invalidate(session, security, actor, uid)
            session.flush()
            security.record_access('customers.updated', actor.subject_id)
            return details(session, user)
    except IntegrityError: raise Conflict() from None

class Password(Input):
    password: SecretStr = Field(min_length=12, max_length=256)
    confirmation: SecretStr = Field(min_length=12, max_length=256)

@router.post('/{uid}/password')
def password(uid: UUID, body: Password, request: Request, actor=Depends(manager), session=Depends(get_session), security=Depends(get_security)):
    sandbox(request)
    if body.password.get_secret_value() != body.confirmation.get_secret_value(): raise InvalidInputError()
    hashed = hash_password(body.password.get_secret_value())
    with session.begin():
        user = target(session, uid, actor)
        user.password_hash = hashed
        invalidate(session, security, actor, uid)
        security.record_access('customers.password_reset', actor.subject_id)
    return {'updated': True}

class Removal(Input):
    confirmation: str = Field(min_length=3, max_length=64)
    confirmed: bool

def transaction_filter(uid):
    ids = select(DemoAccount.id).where(DemoAccount.owner_id == uid)
    return or_(DemoTransaction.source_id.in_(ids), DemoTransaction.destination_id.in_(ids))

@router.get('/{uid}/deletion-preview')
def preview(uid: UUID, request: Request, actor=Depends(reader), session=Depends(get_session)):
    sandbox(request)
    user = target(session, uid, actor)
    count = session.scalar(select(func.count()).select_from(DemoTransaction).where(transaction_filter(uid)))
    return {**details(session, user), 'transactions_to_delete': count}

@router.delete('/{uid}')
def remove(uid: UUID, body: Removal, request: Request, actor=Depends(manager), session=Depends(get_session), security=Depends(get_security)):
    sandbox(request)
    with session.begin():
        # Serialize demo maintenance with banking writes; never lock historical dataset tables.
        session.execute(text('LOCK TABLE users, demo_customers, demo_accounts, demo_cards, demo_transactions, demo_deposits, onboarding_applications, assistant_conversations, assistant_operations, identity_reviews, assistant_graph_checkpoints, assistant_graph_writes IN SHARE ROW EXCLUSIVE MODE'))
        user = target(session, uid, actor)
        if not body.confirmed or body.confirmation != user.username: raise InvalidInputError()
        accounts = list(session.scalars(select(DemoAccount.id).where(DemoAccount.owner_id == uid)))
        txs = list(session.scalars(select(DemoTransaction.id).where(transaction_filter(uid))))
        convs = list(session.scalars(select(AssistantConversation.id).where(AssistantConversation.owner_id == uid)))
        app_filter = OnboardingApplication.user_id == uid
        if user.phone_e164:
            app_filter = or_(app_filter, (OnboardingApplication.user_id.is_(None)) &
                (OnboardingApplication.phone_digest == private_digest(request, 'phone', user.phone_e164)))
        apps = list(session.scalars(select(OnboardingApplication.id).where(app_filter)))
        threads = list(session.scalars(select(checkpoints.c.thread_id).where(checkpoints.c.owner_id == uid).distinct()))
        session.execute(delete(writes).where(writes.c.thread_id.in_(threads)))
        session.execute(delete(checkpoints).where(checkpoints.c.owner_id == uid))
        invalidate(session, security, actor, uid)
        for model, condition in (
            # Also remove receipts this user recorded as staff for other customers; otherwise the
            # demo_deposits.actor_id foreign key blocks the final users delete and rolls everything back.
            (DemoDeposit, or_(DemoDeposit.transaction_id.in_(txs), DemoDeposit.actor_id == uid)),
            (DemoTransaction, DemoTransaction.id.in_(txs)),
            (AssistantAudit, AssistantAudit.conversation_id.in_(convs)),
            (AssistantOperation, or_(AssistantOperation.owner_id == uid, AssistantOperation.conversation_id.in_(convs))),
            (AssistantConversation, AssistantConversation.owner_id == uid),
            (DemoLoan, DemoLoan.owner_id == uid),
            (SignupChallenge, SignupChallenge.application_id.in_(apps)),
            (OnboardingApplication, OnboardingApplication.id.in_(apps)),
            (IdentityReview, IdentityReview.owner_id == uid),
            (IdentityRequest, IdentityRequest.owner_id == uid),
            # Cards reference both the user and account and must be removed first.
            (DemoCard, or_(DemoCard.owner_id == uid, DemoCard.account_id.in_(accounts))),
            (DemoAccount, DemoAccount.owner_id == uid),
            (DemoCustomer, DemoCustomer.owner_id == uid),
            (OtpChallenge, OtpChallenge.user_id == uid),
            (UserRole, UserRole.user_id == uid),
            # Research sample grants also reference users.id without ON DELETE CASCADE.
            (grants, grants.c.owner_id == uid),
        ): session.execute(delete(model).where(condition))
        session.execute(update(OnboardingApplication).where(OnboardingApplication.reviewer_id == uid).values(reviewer_id=None))
        session.execute(update(IdentityReview).where(IdentityReview.reviewer_id == uid).values(reviewer_id=None))
        session.execute(delete(User).where(User.id == uid))
        security.record_access('customers.deleted', actor.subject_id)
    return {'deleted': True, 'accounts_deleted': len(accounts), 'transactions_deleted': len(txs)}
