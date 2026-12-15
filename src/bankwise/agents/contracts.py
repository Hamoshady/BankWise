"""Allowlisted tools and typed arguments: model/retrieved text never grants authority."""
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from bankwise.agents.loans import ADVICE_FIELDS
from bankwise.agents.finance import TOOLS as FINANCE_TOOLS, PROFILE as FINANCE_PROFILE

Tool = Literal['get_statement', 'get_last_withdrawals', 'get_last_deposits', 'analyze_spending',
    'export_statement_pdf', 'purchase_offer', 'execute_transfer', 'check_eligibility', 'calc_installments',
    'search_knowledge_base', 'create_loan_request', 'check_kyc_status', 'open_account',
    'check_closing_conditions', 'close_account', 'compare_loan_offers', 'financial_summary', 'forecast_balance', 'plan_savings', 'review_savings_goal']
GATED = {'purchase_offer', 'execute_transfer', 'create_loan_request', 'open_account', 'close_account'}
AGENTS = {
    'finance': FINANCE_TOOLS,
    'info': {'get_statement', 'get_last_withdrawals', 'get_last_deposits', 'analyze_spending', 'export_statement_pdf'},
    'transfer': {'execute_transfer', 'purchase_offer'},
    'loan': {'compare_loan_offers', 'check_eligibility', 'calc_installments', 'create_loan_request', 'search_knowledge_base'},
    'account': {'check_kyc_status', 'open_account', 'check_closing_conditions', 'close_account'},
}
REQUIRED = {
    'purchase_offer': {'account_id', 'promotion_id'},
    'execute_transfer': {'account_id', 'beneficiary_id', 'amount'},
    'create_loan_request': {'quote_id', 'quote_version', 'offer_id'},
    'calc_installments': {'amount', 'months', 'annual_rate'},
    'close_account': {'account_id'}, 'check_closing_conditions': {'account_id'},
}
REQUIRED.update({
    'plan_savings': {'goal_amount', 'months', 'monthly_income', 'monthly_expenses'},
    'review_savings_goal': {'goal_amount', 'months', 'monthly_income', 'monthly_expenses', 'saved_so_far', 'elapsed_months'},
    'forecast_balance': {'monthly_income', 'monthly_expenses', 'income_received'},
})
REQUIRED['compare_loan_offers'] = ADVICE_FIELDS
REQUIRED['check_eligibility'] = set()
ALLOWED = {tool: REQUIRED.get(tool, set()) for names in AGENTS.values() for tool in names}
for tool in ('compare_loan_offers', 'check_eligibility'):
    ALLOWED[tool] = ADVICE_FIELDS | {'priority'}
ALLOWED['check_eligibility'] |= {'monthly_expenses'}
for tool in AGENTS['info']:
    ALLOWED[tool] = {'account_id', 'historical_account_id'}

for tool in FINANCE_TOOLS:
    ALLOWED[tool] = FINANCE_PROFILE | REQUIRED.get(tool, set())


Money = Annotated[Decimal, Field(ge=0, le=100_000_000, decimal_places=2, allow_inf_nan=False)]
Category = Literal['purchases', 'dining', 'bills', 'installments', 'rent', 'essentials', 'other']

AccountReference = UUID | Annotated[str, Field(pattern=r'^[0-9]{12}$')]


class Arguments(BaseModel):
    model_config = ConfigDict(extra='forbid')
    promotion_id: Literal['bmw', 'home', 'tech'] | None = None
    goal_amount: Money | None = None
    monthly_expenses: Money | None = None
    income_received: Money | None = None
    saved_so_far: Money | None = None
    elapsed_months: int | None = Field(default=None, ge=0, le=360, strict=True)
    expense_categories: dict[Category, Money] | None = None
    cut_limits: dict[Category, Money] | None = None
    loan_type: Literal['car', 'personal', 'home', 'education', 'business'] | None = None
    priority: Literal['lowest_total', 'lowest_monthly'] | None = None
    monthly_income: Decimal | None = Field(default=None, ge=0, le=100_000_000, decimal_places=2, allow_inf_nan=False)
    existing_installments: Decimal | None = Field(default=None, ge=0, le=100_000_000, decimal_places=2, allow_inf_nan=False)
    living_expenses: Decimal | None = Field(default=None, ge=0, le=100_000_000, decimal_places=2, allow_inf_nan=False)
    emergency_buffer: Decimal | None = Field(default=None, ge=0, le=100_000_000, decimal_places=2, allow_inf_nan=False)
    quote_id: UUID | None = None
    quote_version: UUID | None = None
    offer_id: str | None = Field(default=None, pattern=r'^[ABC]-(car|personal|home|education|business)$')
    historical_account_id: int | None = Field(default=None, gt=0, strict=True)
    account_id: AccountReference | None = None
    beneficiary_id: AccountReference | None = None
    amount: Decimal | None = Field(default=None, gt=0, le=1_500_000, decimal_places=2, allow_inf_nan=False)
    months: int | None = Field(default=None, ge=1, le=360, strict=True)
    annual_rate: Decimal | None = Field(default=None, ge=0, le=100, decimal_places=4, allow_inf_nan=False)


class ChatInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    language: Literal['ar','en'] = 'ar'
    dataset: Literal['demo', 'berka'] = 'demo'
    message: str = Field(min_length=1, max_length=1000)
    conversation_id: UUID | None = None
    tool: Tool | None = None
    arguments: Arguments = Field(default_factory=Arguments)
    top_k: int = Field(default=5, ge=1, le=10, strict=True)


class ConfirmationInput(BaseModel):
    model_config = ConfigDict(extra='forbid')
    approved: bool = Field(strict=True)
    otp: str = Field(default='', pattern=r'^(?:[0-9]{6})?$')
