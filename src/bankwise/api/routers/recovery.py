"""Phone-bound, single-use password recovery, separate from login/signup OTPs."""
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import select, update
from bankwise.api.deps import client_key, get_security, get_session
from bankwise.api.routers.onboarding import normalized_phone
from bankwise.database.accounts import normalize_username
from bankwise.database.models import User, OtpChallenge, PasswordResetChallenge
from bankwise.core.otp import generate_otp, hash_otp, verify_otp
from bankwise.core.passwords import hash_password
from bankwise.core.errors import OtpError, InvalidInputError, NotFound

router = APIRouter(prefix='/api/v1/auth/password-reset', tags=['auth'])
def now(): return datetime.now(timezone.utc)
class Start(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: str = Field(min_length=3,max_length=64)
    phone: str = Field(min_length=10,max_length=20)
class Complete(BaseModel):
    model_config = ConfigDict(extra='forbid')
    challenge_id: UUID
    otp: str = Field(pattern=r'^[0-9]{6}$')
    password: SecretStr = Field(min_length=12,max_length=256)
    confirmation: SecretStr = Field(min_length=12,max_length=256)

@router.post('')
def start(body: Start, request: Request, session=Depends(get_session), security=Depends(get_security)):
    username, phone = normalize_username(body.username), normalized_phone(body.phone)
    security.limit_otp(client_key(request), username, 'otp_generation')
    challenge_id = uuid4()
    with session.begin():
        user = session.scalar(select(User).where(User.username==username).with_for_update())
        if user and user.active and user.phone_e164==phone and (user.phone_verified_at or request.app.state.dev_sms):
            previous = session.scalar(select(PasswordResetChallenge).where(PasswordResetChallenge.user_id==user.id).order_by(PasswordResetChallenge.created_at.desc()))
            if previous and (now()-previous.created_at).total_seconds()<60:
                # Same shape for a request suppressed by the cooldown.
                return {'challenge_id':str(challenge_id),'expires_in':300,'development_otp':request.app.state.dev_sms}
            session.execute(update(PasswordResetChallenge).where(PasswordResetChallenge.user_id==user.id).values(used=True))
            code=generate_otp()
            session.add(PasswordResetChallenge(id=challenge_id,user_id=user.id,phone=phone,otp_hash=hash_otp(code),expires_at=now()+timedelta(minutes=5)))
            request.app.state.sms.send(phone,code,reference='reset:'+str(challenge_id))
            security.record_access('auth.password_reset_requested',str(user.id))
    return {'challenge_id':str(challenge_id),'expires_in':300,'development_otp':request.app.state.dev_sms}

@router.get('/dev/otp/{challenge_id}')
def development_code(challenge_id: UUID, request: Request):
    if not request.app.state.dev_sms: raise NotFound()
    code=request.app.state.sms.code_for('reset:'+str(challenge_id))
    if not code: raise NotFound()
    return {'otp':code}

@router.post('/complete')
def complete(body: Complete, request: Request, session=Depends(get_session), security=Depends(get_security)):
    if body.password.get_secret_value()!=body.confirmation.get_secret_value(): raise InvalidInputError()
    security.limit_otp_challenge(client_key(request),str(body.challenge_id),'otp_verify')
    error=None
    with session.begin():
        stub=session.get(PasswordResetChallenge,body.challenge_id)
        user=session.scalar(select(User).where(User.id==stub.user_id).with_for_update()) if stub else None
        row=session.scalar(select(PasswordResetChallenge).where(PasswordResetChallenge.id==body.challenge_id).with_for_update().execution_options(populate_existing=True))
        if not row or not user or not user.active or row.used or row.phone!=user.phone_e164 or (not request.app.state.dev_sms and not user.phone_verified_at): error='invalid_challenge'
        elif row.expires_at<=now(): error='expired'
        elif row.attempts>=5: error='exhausted'
        elif not verify_otp(row.otp_hash,body.otp):
            row.attempts+=1; error='exhausted' if row.attempts>=5 else 'invalid_otp'
        else:
            user.password_hash=hash_password(body.password.get_secret_value())
            user.password_changed_at=now()
            session.execute(update(PasswordResetChallenge).where(PasswordResetChallenge.user_id==user.id).values(used=True))
            session.execute(update(OtpChallenge).where(OtpChallenge.user_id==user.id,OtpChallenge.status=='pending').values(status='superseded'))
            security.record_access('auth.password_reset_completed',str(user.id))
    if error: raise OtpError(reason=error)
    request.app.state.sms.forget('reset:'+str(body.challenge_id)) if request.app.state.dev_sms else None
    return {'status':'password_changed'}
