from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import func, select

from bankwise.agents.contracts import ChatInput, ConfirmationInput
from bankwise.agents.loans import (ADVICE_FIELDS, calculate_loan, compare_offers, eligibility_reasons,
                                  identify_type, legal_tools, policies, recommend_offer, retrieve_policies)
from bankwise.core.errors import Conflict, InvalidInputError, NotFound, PermissionDenied
from bankwise.database.models import AssistantConversation, AssistantOperation, DemoCustomer, DemoLoan
from test_assistant import bank, workflow

ARGS = dict(loan_type='car', amount='200000', months=60, priority='lowest_total',
            monthly_income='20000', existing_installments='3000', living_expenses='8000', emergency_buffer='2000')


def compare(bank, **changes):
    result = workflow(bank).chat(ChatInput(message='قارن قروض عربية', tool='compare_loan_offers', arguments={**ARGS, **changes}))
    bank[0].commit()
    return result['results'][0]['data']


def select_offer(bank, quote, offer='C-car'):
    service = workflow(bank)
    result = service.chat(ChatInput(message='اختيار العرض', tool='create_loan_request', arguments={
        'quote_id': quote['quote_id'], 'quote_version': quote['quote_version'], 'offer_id': offer}))
    bank[0].commit()
    return service, result


def test_notebook_acceptance_and_all_products():
    assert len(policies()) == 15
    for kind in ('car', 'personal', 'home', 'education', 'business'):
        rows = retrieve_policies(kind)
        assert len(rows) == 3 and len({p['bank'] for p in rows}) == 3
        assert all(p['loan_type'] == kind and isinstance(p['retrieval_score'], float) for p in rows)
    assert retrieve_policies('unknown') == []
    zero = calculate_loan(120000, 12, 0, '.01')
    assert zero['monthly_payment'] == 10000 and zero['total_repayment'] == 121200
    assert float(calculate_loan(200000, 60, '.18', '.01')['monthly_payment']) == pytest.approx(5078.685485421838)
    offers = compare_offers(ARGS, retrieve_policies('car'), 200000, 60)
    assert recommend_offer(offers, 'lowest_total')['policy_id'] == 'C-car'
    assert recommend_offer(offers, 'lowest_monthly')['policy_id'] == 'B-car'
    assert not next(o for o in offers if o['policy_id'] == 'A-car')['eligible']
    assert recommend_offer(compare_offers(ARGS, retrieve_policies('car'), 500000, 12), 'lowest_total') is None
    with pytest.raises(ValueError):
        recommend_offer(offers, 'unknown')
    assert legal_tools({'policies': []}) == ['read_profile']
    assert legal_tools({'policies': [], 'profile': {}}) == ['compare']


@pytest.mark.parametrize('values', [(0, 12, 0, 0), (100, 0, 0, 0), (100, True, 0, 0), (100, 1.5, 0, 0),
                                    (100, 12, -.1, 0), (100, 12, 0, -.1), ('NaN', 12, 0, 0), (100, 12, 'Infinity', 0)])
def test_invalid_calculations(values):
    with pytest.raises(ValueError):
        calculate_loan(*values)


def test_affordability_and_dti_boundaries():
    policy = retrieve_policies('car')[0]
    profile = dict(monthly_income=20000, existing_installments=0, living_expenses=10000, emergency_buffer=2000)
    policy['max_dti'] = '.4'
    assert eligibility_reasons(profile, policy, 10000, 12, Decimal('8000')) == []
    assert len(eligibility_reasons(profile, policy, 10000, 12, Decimal('8000.01'))) == 2
    assert eligibility_reasons({**profile, 'monthly_income': 0}, policy, 10000, 12, Decimal(1))
    assert identify_type('عايز قرض عربية') == 'car'
    assert identify_type('car or home') is None


def test_durable_followup_quote_and_confirmation(bank):
    response = workflow(bank).chat(ChatInput(message='عايز قرض عربية إيه أفضل اختيار؟'))
    bank[0].commit()
    assert 'loan_type' not in response['missing']
    assert set(response['missing']) == ADVICE_FIELDS - {'loan_type'}
    response = workflow(bank).chat(ChatInput(message='التفاصيل', conversation_id=response['conversation_id'], arguments=ARGS))
    bank[0].commit()
    quote = response['results'][0]['data']
    assert quote['recommendation']['policy_id'] == 'C-car'
    restored = workflow(bank).response(workflow(bank).conversation(UUID(quote['quote_id'])))
    assert restored['results'][0]['data']['quote_version'] == quote['quote_version']
    assert bank[0].scalar(select(func.count()).select_from(AssistantOperation)) == 0
    service, prepared = select_offer(bank, quote)
    assert prepared['operation']['loan_offer']['policy_id'] == 'C-car'
    assert bank[0].scalar(select(func.count()).select_from(DemoLoan)) == 0
    op = UUID(prepared['operation']['id'])
    wrong = '111111' if service.delivery[2] != '111111' else '222222'
    assert service.confirm(op, ConfirmationInput(approved=True, otp=wrong))['status'] == 'invalid_otp'
    result = service.confirm(op, ConfirmationInput(approved=True, otp=service.delivery[2]))
    bank[0].commit()
    assert result['result']['status'] == 'pending_review'
    assert service.confirm(op, ConfirmationInput(approved=True, otp=service.delivery[2]))['result'] == result['result']
    loan = bank[0].scalar(select(DemoLoan))
    assert loan.details['status'] == 'DRAFT_ONLY' and loan.details['offer']['policy_id'] == 'C-car'
    assert loan.details['profile']['source'] == 'self_reported'
    assert bank[3].balance == 1000000
    assert bank[0].scalar(select(func.count()).select_from(DemoLoan)) == 1


def test_select_other_eligible_offer_and_no_match(bank):
    quote = compare(bank)
    _, prepared = select_offer(bank, quote, 'B-car')
    assert prepared['operation']['loan_offer']['policy_id'] == 'B-car'
    assert compare(bank, priority='lowest_monthly')['recommendation']['policy_id'] == 'B-car'
    assert compare(bank, amount='500000', months=12)['status'] == 'no_match'
    with pytest.raises(Conflict):
        select_offer(bank, quote, 'A-car')


def test_quote_security_and_staleness(bank):
    quote = compare(bank)
    args = {'quote_id': quote['quote_id'], 'quote_version': quote['quote_version'], 'offer_id': 'C-car'}
    with pytest.raises(NotFound):
        workflow(bank, bank[2]).chat(ChatInput(message='اختيار', tool='create_loan_request', arguments=args))
    with pytest.raises(InvalidInputError):
        workflow(bank).chat(ChatInput(message='تجاوز', tool='create_loan_request', arguments={'amount': '10000', 'months': 12}))
    service, prepared = select_offer(bank, quote)
    conversation = bank[0].get(AssistantConversation, UUID(quote['quote_id']))
    conversation.state = {**conversation.state, 'loan_advice': {**quote, 'expires_at': (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()}}
    bank[0].commit()
    with pytest.raises(Conflict):
        service.confirm(UUID(prepared['operation']['id']), ConfirmationInput(approved=True, otp=service.delivery[2]))
    assert bank[0].scalar(select(func.count()).select_from(DemoLoan)) == 0


def test_quote_version_and_kyc_rechecked(bank):
    quote = compare(bank)
    service, prepared = select_offer(bank, quote)
    workflow(bank).chat(ChatInput(message='تغيير المبلغ', tool='compare_loan_offers', conversation_id=quote['quote_id'], arguments={**ARGS, 'amount': '150000'}))
    bank[0].commit()
    with pytest.raises(Conflict):
        service.confirm(UUID(prepared['operation']['id']), ConfirmationInput(approved=True, otp=service.delivery[2]))
    quote = compare(bank)
    service, prepared = select_offer(bank, quote)
    bank[0].get(DemoCustomer, bank[1]).verified = False
    bank[0].commit()
    with pytest.raises(PermissionDenied):
        service.confirm(UUID(prepared['operation']['id']), ConfirmationInput(approved=True, otp=service.delivery[2]))
