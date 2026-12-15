from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from bankwise.agents import finance
from bankwise.agents.contracts import ChatInput
from bankwise.agents.finance_service import ledger_snapshot
from bankwise.core.errors import InvalidInputError, NotFound, PermissionDenied, ServiceUnavailable
from bankwise.database.models import AssistantConversation, AssistantOperation, DemoAccount, DemoCustomer, DemoTransaction
from test_assistant import bank, workflow

BUDGET = {'monthly_income': '25000', 'monthly_expenses': '19000',
          'expense_categories': {'purchases': '8000', 'installments': '5000', 'bills': '3000', 'dining': '2500', 'other': '500'},
          'cut_limits': {'purchases': '1500', 'dining': '1000'}}
PLAN = {**BUDGET, 'goal_amount': '50000', 'months': 6}


def test_notebook_savings_and_revision():
    plan = finance.savings_plan(PLAN)
    assert plan['monthly_target'] == '8333.34'
    assert plan['monthly_savings_after_cuts'] == '8500.00'
    assert plan['projected_total'] == '51000.00' and plan['feasible']
    revised = finance.savings_plan({**PLAN, 'monthly_expenses': '21000', 'saved_so_far': '4000', 'elapsed_months': 1})
    assert revised['remaining_goal'] == '46000.00' and revised['remaining_months'] == 5
    assert revised['monthly_savings_after_cuts'] == '6500.00'
    assert revised['remaining_gap'] == '13500.00' and not revised['feasible']


def test_protected_categories_caps_deficit_and_zero_goal():
    p = finance.savings_plan({**PLAN, 'cut_limits': {'purchases': '100000', 'bills': '3000', 'installments': '5000', 'rent': '8000'}})
    assert p['cuts'] == {'purchases': '8000.00'}
    p = finance.savings_plan({**PLAN, 'monthly_income': '1000', 'cut_limits': {}})
    assert p['monthly_savings_after_cuts'] == '-18000.00' and p['projected_total'] == '0.00'
    assert 'عجز' in finance.plan_answer(p)
    assert finance.savings_plan({**PLAN, 'goal_amount': '0'})['goal_status'] == 'reached'
    assert finance.savings_plan({**PLAN, 'saved_so_far': '60000'})['remaining_goal'] == '0.00'
    p = finance.savings_plan({**PLAN, 'elapsed_months': 6})
    assert p['monthly_target'] is None and p['goal_status'] == 'deadline_reached'
    with pytest.raises(ValueError):
        finance.savings_plan({**PLAN, 'elapsed_months': 7})
    with pytest.raises(ValueError):
        finance.budget_summary({**BUDGET, 'monthly_expenses': '100'})


def test_forecast_notebook_and_calendar_boundaries():
    values = {**BUDGET, 'income_received': '25000'}
    f = finance.forecast_balance(values, '27500', date(2026, 11, 15))
    assert f['forecast_balance'] == '18000.00' and f['days_remaining'] == 15
    assert f['remaining_expenses'] == '9500.00' and f['remaining_income'] == '0.00'
    for day in (date(2024, 2, 29), date(2026, 2, 28), date(2026, 12, 31)):
        f = finance.forecast_balance({**values, 'income_received': 0}, '100', day)
        assert f['days_remaining'] == 0 and f['forecast_balance'] == '100.00'
    f = finance.forecast_balance({**values, 'income_received': 30000}, 0, date(2026, 11, 15))
    assert f['remaining_income'] == '0.00' and f['forecast_balance'] == '-9500.00'


@pytest.mark.parametrize('message, goal, months', [
    ('عايز أحوش ٥٠ ألف في ٦ شهور', '50000', 6),
    ('أريد ادخار 50,000 جنيه خلال ستة أشهر', '50000', 6),
    ('نفسي أوفر خمسين ألف في نص سنة', '50000', 6),
    ('I want to save 50,000 EGP in 6 months', '50000', 6),
    ('هدفي ۱۰۰۰۰ خلال شهرين', '10000', 2),
    ('عاوز ادخر 10000 في سنة', '10000', 12),
])
def test_arabic_egyptian_and_english(message, goal, months):
    assert finance.route_finance(message) == ['plan_savings']
    args = finance.extract_arguments(message)
    assert Decimal(args['goal_amount']) == Decimal(goal) and args['months'] == months


def test_income_progress_and_missing_numbers():
    args = finance.extract_arguments('دخلي ٢٥ ألف ومصاريفي ١٩ ألف')
    assert args == {'monthly_income': '25000', 'monthly_expenses': '19000'}
    args = finance.extract_arguments('حوشت ٤ آلاف وعدى شهر، عدل الخطة')
    assert args == {'saved_so_far': '4000', 'elapsed_months': 1}
    assert finance.extract_arguments('الفين', ['saved_so_far']) == {'saved_so_far': '2000'}
    assert finance.extract_arguments('٣', ['elapsed_months']) == {'elapsed_months': 3}
    assert finance.extract_arguments('٦ شهور', ['months'])['months'] == 6
    assert finance.extract_arguments('5000', ['monthly_income', 'monthly_expenses']) == {}
    assert finance.extract_arguments('عايز احوش 1000 أو احوش 2000 في 6 شهور').get('goal_amount') is None
    assert finance.route_finance('متوقع يتبقى معايا كام آخر الشهر؟') == ['forecast_balance']
    assert finance.route_finance('عايز أحوش 50000 وتوقع رصيدي آخر الشهر') == ['plan_savings', 'forecast_balance']
    for message in ('شروط حساب توفير؟', 'حول 1000 عشان احوش', 'مش عايز احوش'):
        assert finance.route_finance(message) == []


@pytest.mark.parametrize('change', [{'goal_amount': '-1'}, {'goal_amount': 'NaN'}, {'monthly_expenses': 'Infinity'},
    {'monthly_income': '1.001'}, {'months': True}, {'months': 0}, {'elapsed_months': -1},
    {'cut_limits': {'purchases': '-1'}}, {'expense_categories': {'invalid': '100'}}, {'saved_so_far': '1.001'}])
def test_input_contract(change):
    with pytest.raises(ValidationError):
        ChatInput(message='خطة', arguments={**PLAN, **change})


def test_conversation_completion_persistence_and_review(bank):
    service = workflow(bank)
    service.planner = lambda _: pytest.fail('Explicit finance requests should work without the model')
    first = service.chat(ChatInput(message='عايز أحوش ٥٠ ألف في ٦ شهور'))
    bank[0].commit()
    assert first['status'] == 'completed' and first['missing'] == []
    assert first['results'][0]['data']['monthly_target'] == '8333.34'
    second = workflow(bank).chat(ChatInput(message='مرتبي ٢٥ ألف ومصاريفي ١٩ ألف', conversation_id=first['conversation_id']))
    bank[0].commit()
    assert second['results'][0]['data']['projected_total'] == '36000.00'  # no implied consent to cuts
    assert 'finance' in second['trace'] and second['operation'] is None
    third = workflow(bank).chat(ChatInput(message='راجع خطة الادخار، حوشت ٤ آلاف وعدى شهر', conversation_id=first['conversation_id'],
                                          arguments={'monthly_expenses': '21000'}))
    bank[0].commit()
    result = third['results'][0]['data']
    assert result['remaining_goal'] == '46000.00' and result['remaining_months'] == 5
    assert result['remaining_gap'] == '26000.00'
    restored = workflow(bank).response(workflow(bank).conversation(UUID(first['conversation_id'])))
    assert restored['results'][0]['data'] == result
    assert bank[0].scalar(select(func.count()).select_from(AssistantOperation)) == 0
    assert bank[3].balance == 1000000


def test_combined_request_retains_unfinished_tools(bank):
    first = workflow(bank).chat(ChatInput(message='عايز أحوش ٥٠ ألف في ٦ شهور وتوقع رصيدي آخر الشهر'))
    bank[0].commit()
    second = workflow(bank).chat(ChatInput(message='دخلي 25000 ومصاريفي 19000', conversation_id=first['conversation_id']))
    bank[0].commit()
    assert first['results'][0]['tool'] == 'plan_savings'
    assert second['missing'] == ['income_received'] and second['results'] == []
    last = workflow(bank).chat(ChatInput(message='٢٥ ألف', conversation_id=first['conversation_id']))
    assert last['status'] == 'completed' and last['results'][0]['tool'] == 'forecast_balance'


def test_goal_progress_is_absolute_and_not_carried_into_new_plan(bank):
    first = workflow(bank).chat(ChatInput(message='هدف', tool='plan_savings', arguments=PLAN))
    bank[0].commit()
    kwargs = {'conversation_id': first['conversation_id'], 'tool': 'review_savings_goal',
              'message': 'مراجعة', 'arguments': {'saved_so_far': '4000', 'elapsed_months': 1}}
    for _ in range(2):
        result = workflow(bank).chat(ChatInput(**kwargs))
        bank[0].commit()
        assert result['results'][0]['data']['remaining_goal'] == '46000.00'
    result = workflow(bank).chat(ChatInput(message='راجع هدفي', conversation_id=first['conversation_id']))
    bank[0].commit()
    assert set(result['missing']) == {'saved_so_far', 'elapsed_months'}
    result = workflow(bank).chat(ChatInput(message='خطة جديدة', tool='plan_savings', conversation_id=first['conversation_id'], arguments=PLAN))
    assert result['results'][0]['data']['saved_so_far'] == '0.00'


def test_owner_isolation_kyc_dataset_and_tool_boundaries(bank):
    result = workflow(bank).chat(ChatInput(message='خطة', tool='plan_savings', arguments=PLAN))
    bank[0].commit()
    with pytest.raises(NotFound):
        workflow(bank, bank[2]).chat(ChatInput(message='راجع هدفي', conversation_id=result['conversation_id']))
    with pytest.raises(InvalidInputError):
        workflow(bank).chat(ChatInput(message='خطة', tool='plan_savings', dataset='berka', arguments=PLAN))
    with pytest.raises(InvalidInputError):
        workflow(bank).chat(ChatInput(message='خطة', tool='plan_savings', arguments={**PLAN, 'account_id': bank[4].id}))
    with pytest.raises(ServiceUnavailable):
        workflow(bank, demo=False).chat(ChatInput(message='خطة', tool='plan_savings', arguments=PLAN))
    bank[0].get(DemoCustomer, bank[1]).verified = False
    bank[0].commit()
    with pytest.raises(PermissionDenied):
        workflow(bank).chat(ChatInput(message='خطة', tool='plan_savings', arguments=PLAN))


def test_summary_full_month_internal_transfers_and_no_history(bank):
    service = workflow(bank)
    empty = ledger_snapshot(service.bank, date(2026, 11, 15))
    assert not empty['has_records']
    extra = DemoAccount(owner_id=bank[1], balance=100, status='open')
    bank[0].add(extra)
    bank[0].flush()
    stamp = datetime(2026, 10, 15, 12, tzinfo=timezone.utc)
    rows = [DemoTransaction(operation_id=uuid4(), source_id=bank[3].id, destination_id=bank[4].id,
                            amount=100, created_at=stamp) for _ in range(120)]
    rows += [DemoTransaction(operation_id=uuid4(), source_id=bank[3].id, destination_id=extra.id, amount=200000, created_at=stamp),
             DemoTransaction(operation_id=uuid4(), source_id=None, destination_id=bank[3].id, amount=2500000, created_at=stamp),
             DemoTransaction(operation_id=uuid4(), source_id=None, destination_id=bank[4].id, amount=9999999, created_at=stamp),
             DemoTransaction(operation_id=uuid4(), source_id=bank[3].id, destination_id=bank[4].id, amount=500000, created_at=datetime(2026, 12, 1))]
    bank[0].add_all(rows)
    bank[0].commit()
    result = ledger_snapshot(service.bank, date(2026, 11, 15))
    assert result['transaction_count'] == 122
    assert result['outgoing_transfers'] == '120.00' and result['incoming_transfers'] == '25000.00'
    assert result['internal_transfers'] == '2000.00' and result['current_balance'] == '10001.00'


def test_invalid_budget_does_not_replace_saved_goal(bank):
    response = workflow(bank).chat(ChatInput(message='خطة', tool='plan_savings', arguments=PLAN))
    bank[0].commit()
    bad = workflow(bank).chat(ChatInput(message='خطة', tool='plan_savings', conversation_id=response['conversation_id'],
                                        arguments={**PLAN, 'monthly_expenses': '100'}))
    assert bad['results'][0]['data']['validation_error']
    saved = workflow(bank).conversation(UUID(response['conversation_id'])).state['finance']['last_result']
    assert saved['data']['projected_total'] == '51000.00'


def test_future_duration_and_explicit_category_cuts():
    assert finance.extract_arguments('عايز احوش 50000 بعد 6 شهور')['months'] == 6
    args = finance.extract_arguments('مصاريف المشتريات 8000 ومصاريف الخروجات 2500، موافق اقلل المشتريات 1500 وقلل الخروجات 1000')
    assert args['expense_categories'] == {'purchases': '8000', 'dining': '2500'}
    assert args['cut_limits'] == {'purchases': '1500', 'dining': '1000'}
    assert finance.route_finance('حلل مصاريفي') == ['financial_summary']
    assert finance.route_finance('عايز أحوش وقارن قروض') == []


def test_one_missing_field_at_a_time_and_correction(bank):
    first = workflow(bank).chat(ChatInput(message='عايز احوش'))
    bank[0].commit()
    first = workflow(bank).chat(ChatInput(message='عايز احوش 50000 في 6 شهور، مرتبي 25000', conversation_id=first['conversation_id']))
    bank[0].commit()
    assert first['missing'] == [] and first['results'][0]['data']['target_only']
    last = workflow(bank).chat(ChatInput(message='مصاريفي ١٩ ألف', conversation_id=first['conversation_id']))
    bank[0].commit()
    assert last['results'][0]['data']['baseline_savings'] == '6000.00'
    bad = workflow(bank).chat(ChatInput(message='خطة', tool='plan_savings', arguments={**PLAN, 'monthly_expenses': '100'}))
    bank[0].commit()
    assert bad['status'] == 'needs_input'
    fixed = workflow(bank).chat(ChatInput(message='19000', conversation_id=bad['conversation_id']))
    assert fixed['results'][0]['data']['projected_total'] == '51000.00'


def test_model_selected_finance_and_no_stale_result_on_other_request(bank):
    service = workflow(bank)
    service.planner = lambda _: ['plan_savings']
    first = service.chat(ChatInput(message='help me reach a target', arguments=PLAN))
    bank[0].commit()
    assert first['planner'] == 'local_llm' and first['results'][0]['data']['feasible']
    other = workflow(bank).chat(ChatInput(message='شروط القرض', conversation_id=first['conversation_id']))
    bank[0].commit()
    assert not workflow(bank).response(workflow(bank).conversation(UUID(first['conversation_id'])))['results']
    assert other['results'][0]['tool'] == 'search_knowledge_base'


def test_pending_forecast_does_not_carry_income_into_another_month(bank, monkeypatch):
    monkeypatch.setattr(finance, 'today', lambda: date(2026, 11, 15))
    first = workflow(bank).chat(ChatInput(message='توقع رصيدي', arguments={'income_received': '25000', 'monthly_income': '25000'}))
    bank[0].commit()
    assert first['missing'] == ['monthly_expenses']
    monkeypatch.setattr(finance, 'today', lambda: date(2026, 12, 1))
    second = workflow(bank).chat(ChatInput(message='19000', conversation_id=first['conversation_id']))
    assert second['missing'] == ['income_received']


def test_advisor_profile_persistence_isolation_and_private_fields(bank):
    from bankwise.agents.banking import DemoBanking
    from bankwise.agents.customer_finance import save_values, declared_values, financial_health
    from bankwise.database.models import FinancialProfile
    session, alice, bob, *_ = bank
    owner = DemoBanking(session, alice)
    save_values(owner, {'monthly_income': '20000', 'monthly_expenses': '15000',
                        'emergency_buffer': '10000', 'existing_installments': '2000'})
    row = session.get(FinancialProfile, alice)
    row.values = {**row.values, 'loan_collateral': {'encrypted_document': 'secret'}}
    session.commit()
    session.expire_all()
    values = declared_values(DemoBanking(session, alice))
    assert 'loan_collateral' not in values
    assert declared_values(DemoBanking(session, bob)) == {}
    health = financial_health(values)
    assert health['monthly_surplus'] == '5000.00'
    assert health['emergency_target'] == '45000.00'
    assert health['emergency_gap'] == '35000.00'
    assert health['emergency_months'] == '7'
    assert health['installment_ratio'] == '10.00'


def test_advisor_missing_and_deficit_do_not_invent_reserves():
    from bankwise.agents.customer_finance import financial_health
    assert financial_health({})['status'] == 'needs_data'
    result = financial_health({'monthly_income': '0', 'monthly_expenses': '100'})
    assert result['status'] == 'deficit'
    assert result['savings_rate'] is None
    assert result['emergency_gap'] is None
    assert result['emergency_months'] is None
