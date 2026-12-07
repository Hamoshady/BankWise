"""Authenticated demo cash flow without conversational state."""
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from bankwise.agents.cash_flow import CashFlowQuery, CashFlowSummary, summarize_cash_flow
from bankwise.agents.cash_movement import CashMovementSummary, summarize_cash_movements
from bankwise.agents.financial_intelligence import IntelligenceReport, summarize_financial_intelligence
from bankwise.api.deps import bearer_scheme, get_security, get_session
from bankwise.api.routers.rag import principal_for
from bankwise.core.errors import ServiceUnavailable

router = APIRouter(prefix='/api/v1/assistant', tags=['assistant'], dependencies=[Depends(bearer_scheme)])
principal_dependency = principal_for('assistant:use', 'rag_read')


class FinancialInsightsResponse(IntelligenceReport):
    schema_version: Literal['1.0.0'] = '1.0.0'


@router.get('/spending', response_model=CashFlowSummary)
def spending(
    period: Annotated[CashFlowQuery, Query()],
    request: Request,
    principal=Depends(principal_dependency),
    session: Session = Depends(get_session),
    security=Depends(get_security),
):
    if not request.app.state.banking_demo:
        raise ServiceUnavailable('banking demo is disabled')
    summary = summarize_cash_flow(session, principal.subject_id, period)
    security.record_access('assistant.spending_read', principal.subject_id)
    return summary


@router.get('/spending/movements', response_model=CashMovementSummary)
def spending_movements(
    period: Annotated[CashFlowQuery, Query()],
    request: Request,
    principal=Depends(principal_dependency),
    session: Session = Depends(get_session),
    security=Depends(get_security),
):
    if not request.app.state.banking_demo:
        raise ServiceUnavailable('banking demo is disabled')
    summary = summarize_cash_movements(session, principal.subject_id, period)
    security.record_access('assistant.spending_movements_read', principal.subject_id)
    return summary


@router.get('/spending/insights', response_model=FinancialInsightsResponse)
def spending_insights(
    period: Annotated[CashFlowQuery, Query()],
    request: Request,
    principal=Depends(principal_dependency),
    session: Session = Depends(get_session),
    security=Depends(get_security),
):
    if not request.app.state.banking_demo:
        raise ServiceUnavailable('banking demo is disabled')
    report = summarize_financial_intelligence(session, principal.subject_id, period)
    security.record_access('assistant.spending_insights_read', principal.subject_id)
    return FinancialInsightsResponse.model_validate(report, from_attributes=True)
