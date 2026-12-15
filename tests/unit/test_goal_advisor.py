from decimal import Decimal
from datetime import date
import pytest
from bankwise.agents.banking import DemoBanking
from bankwise.agents.goal_advisor import advance, projection
from bankwise.agents.advisor_sources import parse_car
from test_assistant import bank

CAR={'id':'sunny','name':'نيسان صني','price':'800000.00','trim':'Base AT','source_url':'https://en.nissan.com.eg/vehicles/new/sunny.html','checked_at':str(date.today()),'status':'live'}
PRODUCT={'id':'fixed','name':'Fixed','kind':'fixed','annual_rate':'10','minimum':'1000','multiple':'1000','term_months':36,'fresh':True,'available':True}

def turn(bank,state,message):
    return advance(DemoBanking(bank[0],bank[1]),state,message,car_search=lambda key:[CAR],product_source=lambda:[PRODUCT])


def test_goal_first_unknown_car_and_full_example(bank):
    bank[3].balance=10000000;bank[0].commit()
    s=turn(bank,None,'أنا عايز أشتري عربية بعد سنتين')
    assert s['waiting']=='model' and s['values']['months']==24
    s=turn(bank,s,'لسه، بس عايز عربية اقتصادية')
    assert s['waiting']=='budget'
    s=turn(bank,s,'ساعدني أختار')
    assert s['waiting']=='car_choice' and s['cars'][0]['price']=='800000.00'
    s=turn(bank,s,'اختار sunny')
    assert s['waiting']=='income'
    s=turn(bank,s,'مرتبي 20 ألف جنيه، وبقدر أوفر 5 آلاف كل شهر، وعندي 999 مليون في البنك')
    assert s['current_balance']=='100000.00'
    assert s['values']['monthly_expenses']=='15000.00'
    assert s['waiting']=='allocation'
    s=turn(bank,s,'كل المتاح');assert s['waiting']=='risk'
    s=turn(bank,s,'عائد ثابت ومخاطر أقل');assert s['waiting']=='liquidity'
    s=turn(bank,s,'أقدر أستنى لحد النهاية')
    assert s['waiting'] is None
    assert s['plan']['projected_total']=='220000.00'
    assert s['plan']['products'][0]['gross_interest'] is None
    assert s['plan']['gap']=='580000.00'
    bank[3].balance=5000000;bank[0].commit()
    s=turn(bank,s,'راجع الخطة')
    assert s['plan']['allocated_balance']=='50000.00' and s['plan']['allocation_reduced']


def test_known_car_search_precedes_price_and_budget_questions(bank):
    s=turn(bank,None,'عايز نيسان صني بعد سنتين')
    assert s['waiting']=='car_choice'
    assert 'target' not in s['values']
    assert s['values']['months']==24


def test_missing_source_does_not_make_up_price(bank):
    s=advance(DemoBanking(bank[0],bank[1]),None,'عايز صني بعد سنتين',car_search=lambda key:[])
    assert s['waiting']=='target' and 'target' not in s['values']


def test_fixed_product_no_reinvestment_and_stale_exclusion():
    values={'monthly_saving':'5000','months':36,'target':'500000','allocation':'100500','risk':'low','liquidity':'hold'}
    p=projection(values,'100500',[PRODUCT])
    assert p['products'][0]['invested_principal']=='100000.00'
    assert p['products'][0]['gross_interest']=='30000.00'
    assert p['products'][0]['scenario_total']=='310500.00'
    assert projection(values,'100500',[{**PRODUCT,'fresh':False}])['products'][0]['gross_interest'] is None
    assert projection({**values,'liquidity':'needed'},'100500',[PRODUCT])['products'][0]['gross_interest'] is None


def test_source_parsing_binds_model_and_rejects_challenges():
    html='<div>{"sunny":{"default":{"modelPrice":"820000"},"Updated_On":"2026.11.04.05.53.24"}}</div>'
    assert parse_car('sunny',html)['price']=='820000.00'
    assert parse_car('sunny',html)['source_date']=='2026-11-04'
    with pytest.raises(ValueError):parse_car('sunny','Access denied, 200 OK, 800000')


def test_invalid_or_unaffordable_input_does_not_produce_plan(bank):
    s=turn(bank,None,'هدفي 50000 بعد سنتين مرتبي 1000 مصاريفي 2000')
    assert s['waiting']=='saving' and 'plan' not in s
    s=turn(bank,s,'100')
    assert s['waiting']=='saving'


def test_live_bank_rates_are_parsed_not_invented():
    from bankwise.agents.advisor_sources import products
    page='<table><tr><td>3-Year Fixed Premium CD Minimum Booking Amount EGP 50,000 and multiples of 1,000.</td><td>Monthly</td><td>18.00%</td></tr></table>'
    rows=products(loader=lambda _:page)
    assert rows[0]['annual_rate']=='18.00' and rows[0]['verification']=='live'
    assert rows[1]['verification']=='source_changed' and not rows[1]['fresh']
    rows=products(loader=lambda _:'Access denied')
    assert all(row['verification']=='reviewed_snapshot' for row in rows)


def test_saving_preference_does_not_rewrite_known_expenses(bank):
    from bankwise.agents.customer_finance import save_values
    save_values(DemoBanking(bank[0],bank[1]),{'monthly_income':'20000','monthly_expenses':'10000'})
    s=turn(bank,None,'هدفي 50000 بعد سنتين وبقدر أوفر 5000 كل شهر')
    assert s['values']['monthly_expenses']=='10000'
    assert s['values']['monthly_saving']=='5000.00'
