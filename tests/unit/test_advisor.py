from datetime import date
from decimal import Decimal

from bankwise.agents import advisor

TODAY = date(2026, 12, 2)


def flow(income=2_000_000, spend=None):
    rows = [{'amount': income, 'direction': 'in'}] * 3
    for category, amount, merchant in (spend or [('entertainment', 300000, 'Cinema'), ('food', 900000, None)]):
        rows += [{'amount': amount, 'direction': 'out', 'category': category, 'merchant': merchant}] * 3
    return advisor.analyze_cashflow(rows)


def assess(**kw):
    base = dict(birth_date=date(1995, 5, 1), cashflow=flow(), existing_installments=0, has_open_account=True,
                kyc_verified=True, has_pending_loan=False, amount=Decimal(50000), months=24, today=TODAY)
    base.update(kw)
    return advisor.assess_loan(**base)


def failed(result):
    return {c['code'] for c in result['checks'] if not c['ok']}


def test_eligible_customer():
    result = assess()
    assert result['decision'] == 'eligible' and result['monthly_payment'] == '2353.67'


def test_age_limits_and_maturity():
    assert 'age_at_application' in failed(assess(birth_date=date(2010, 1, 1)))
    assert 'age_at_application' in failed(assess(birth_date=date(1960, 1, 1)))
    assert 'age_at_application' not in failed(assess(birth_date=date(1966, 6, 1)))
    # With the 21-60 and 6-36 month rules the 65 limit is a backstop; it is still reported.
    assert any(c['code'] == 'age_at_maturity' for c in assess(birth_date=date(1966, 6, 1), months=36)['checks'])


def test_income_floor_and_dti():
    assert 'monthly_income' in failed(assess(cashflow=flow(income=300000)))
    assert 'debt_to_income' in failed(assess(cashflow=flow(income=700000), amount=Decimal(100000), months=12))
    assert 'debt_to_income' in failed(assess(existing_installments=600000))


def test_amount_and_term_bounds_and_pending_loan():
    assert 'amount_range' in failed(assess(amount=Decimal(5000)))
    assert 'term_range' in failed(assess(months=60))
    assert 'no_pending_loan' in failed(assess(has_pending_loan=True))


def test_missing_birth_date_needs_data_and_empty_ledger_has_no_invented_numbers():
    assert assess(birth_date=None)['decision'] == 'needs_data'
    empty = assess(cashflow=advisor.analyze_cashflow([]))
    assert empty['decision'] == 'not_eligible' and empty['income_monthly'] == '0.00'


def test_savings_plan_picks_discretionary_categories_first():
    plan = advisor.savings_plan(100000, flow())
    assert plan['covered'] and plan['cuts'][0]['category'] in ('food', 'entertainment')
    assert all(c['category'] not in ('bills', 'health', 'education') for c in plan['cuts'])


def test_savings_plan_reports_gap_honestly():
    plan = advisor.savings_plan(100_000_000, flow())
    assert not plan['covered'] and Decimal(plan['remaining_gap']) > 0


def test_installment_and_max_principal_round_trip():
    payment = advisor.installment(Decimal(40000), 24)
    assert advisor.max_principal(payment, 24) >= Decimal('39999')
