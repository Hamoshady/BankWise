"""Loan eligibility and savings advice computed from the customer's own ledger.

Pure functions only (no database/session imports) so every rule is unit-testable.
Rules mirror knowledge/policies/loans.md (simulation policy, not a real bank's).
Amounts are in piastres (1 EGP = 100) on the way in and EGP strings on the way out.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

# --- Policy constants (single source of truth; keep in sync with knowledge/policies/loans.md) ---
MIN_AGE, MAX_AGE_APPLY, MAX_AGE_END = 21, 60, 65
MIN_AMOUNT, MAX_AMOUNT = 10_000, 100_000
MIN_MONTHS, MAX_MONTHS = 6, 36
MIN_INCOME = 5_000
MAX_DTI = Decimal('0.35')       # total instalments / monthly income
ANNUAL_RATE = Decimal('12')     # nominal, reducing balance
STATEMENT_DAYS = 90             # policy asks for a 3-month statement

CATEGORIES = ('food', 'shopping', 'transport', 'bills', 'health', 'education', 'entertainment', 'other')
CATEGORY_AR = {'food': 'الطعام', 'shopping': 'المشتريات', 'transport': 'المواصلات', 'bills': 'الفواتير',
               'health': 'الصحة', 'education': 'التعليم', 'entertainment': 'الترفيه', 'other': 'أخرى'}
# Categories a person can realistically cut. Bills/health/education are treated as essential.
DISCRETIONARY = ('entertainment', 'shopping', 'food', 'transport', 'other')
# Share of a category we suggest trimming first (entertainment is easiest to cut, food hardest).
CUT_RATIO = {'entertainment': Decimal('0.6'), 'shopping': Decimal('0.5'), 'other': Decimal('0.4'),
             'transport': Decimal('0.2'), 'food': Decimal('0.2')}

D = Decimal


def egp(piastres):
    return str((D(int(piastres)) / 100).quantize(D('.01'), rounding=ROUND_HALF_UP))


def age_on(birth, today):
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def add_months(day, months):
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    last = [31, 29 if year % 4 == 0 and (year % 100 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
    return date(year, month, min(day.day, last))


def installment(amount, months, annual_rate=ANNUAL_RATE):
    """Reducing-balance monthly payment (EGP Decimal)."""
    principal, rate = D(amount), D(annual_rate) / 1200
    payment = principal / months if not rate else principal * rate / (1 - (1 + rate) ** -months)
    return payment.quantize(D('.01'), rounding=ROUND_HALF_UP)


def max_principal(payment, months, annual_rate=ANNUAL_RATE):
    """Largest principal whose monthly payment is <= payment."""
    rate = D(annual_rate) / 1200
    if payment <= 0:
        return D(0)
    value = D(payment) * months if not rate else D(payment) * (1 - (1 + rate) ** -months) / rate
    return value.quantize(D('.01'))


def analyze_cashflow(rows, days=STATEMENT_DAYS):
    """rows: dicts with amount (piastres), direction 'in'|'out', category (str|None), merchant (str|None).

    Only external money counts: callers must already exclude transfers between the customer's own accounts.
    """
    months = D(days) / 30
    income = sum(r['amount'] for r in rows if r['direction'] == 'in')
    by_category, by_merchant = {}, {}
    for row in rows:
        if row['direction'] != 'out':
            continue
        key = row.get('category') if row.get('category') in CATEGORIES else 'other'
        by_category[key] = by_category.get(key, 0) + row['amount']
        if row.get('merchant'):
            slot = by_merchant.setdefault((key, row['merchant']), 0)
            by_merchant[(key, row['merchant'])] = slot + row['amount']
    spending = sum(by_category.values())
    monthly = lambda total: int((D(total) / months).to_integral_value(rounding=ROUND_HALF_UP))
    categories = [{'category': c, 'label': CATEGORY_AR[c], 'monthly': egp(monthly(v)), 'monthly_minor': monthly(v),
                   'share': float(round(D(v) / spending, 3)) if spending else 0.0}
                  for c, v in sorted(by_category.items(), key=lambda item: -item[1])]
    merchants = [{'category': c, 'merchant': m, 'monthly': egp(monthly(v)), 'monthly_minor': monthly(v)}
                 for (c, m), v in sorted(by_merchant.items(), key=lambda item: -item[1])[:5]]
    return {'window_days': days, 'transactions': len(rows), 'income_monthly_minor': monthly(income),
            'spending_monthly_minor': monthly(spending), 'income_monthly': egp(monthly(income)),
            'spending_monthly': egp(monthly(spending)), 'net_monthly': egp(monthly(income) - monthly(spending)),
            'categories': categories, 'top_merchants': merchants,
            'has_data': bool(rows)}


def savings_plan(needed_minor, cashflow):
    """Greedy plan: which discretionary categories to trim to free `needed_minor` per month."""
    needed = int(needed_minor)
    if needed <= 0:
        return {'needed_monthly': egp(0), 'covered': True, 'cuts': [], 'remaining_gap': egp(0)}
    cuts, freed = [], 0
    by_category = {c['category']: c for c in cashflow['categories']}
    for category in sorted((c for c in DISCRETIONARY if c in by_category),
                           key=lambda c: -by_category[c]['monthly_minor'] * CUT_RATIO[c]):
        if freed >= needed:
            break
        item = by_category[category]
        possible = int((D(item['monthly_minor']) * CUT_RATIO[category]).to_integral_value(rounding=ROUND_HALF_UP))
        take = min(possible, needed - freed)
        if take <= 0:
            continue
        top = next((m for m in cashflow['top_merchants'] if m['category'] == category), None)
        cuts.append({'category': category, 'label': item['label'], 'current_monthly': item['monthly'],
                     'cut_by': egp(take), 'merchant': top['merchant'] if top else None})
        freed += take
    return {'needed_monthly': egp(needed), 'covered': freed >= needed, 'cuts': cuts,
            'remaining_gap': egp(max(needed - freed, 0))}


def assess_loan(*, birth_date, cashflow, existing_installments, has_open_account, kyc_verified,
                has_pending_loan, amount=None, months=None, today=None):
    """Return {'decision', 'checks', ...}. decision: eligible | not_eligible | needs_data.

    amount/months are EGP Decimal/int and optional: without them we evaluate the person's general
    capacity (age, income, headroom) and return the largest loan they could take.
    """
    today = today or date.today()
    income = D(cashflow['income_monthly_minor']) / 100
    obligations = D(existing_installments) / 100
    checks, missing = [], []

    def check(code, ok, required, actual, ar):
        checks.append({'code': code, 'ok': ok, 'required': required, 'actual': actual, 'message': ar})

    check('kyc', bool(kyc_verified), 'verified', 'verified' if kyc_verified else 'unverified', 'توثيق الهوية')
    check('active_account', bool(has_open_account), 'open account', 'open' if has_open_account else 'none', 'حساب نشط')
    if birth_date is None:
        missing.append('birth_date')
        age = None
    else:
        age = age_on(birth_date, today)
        check('age_at_application', MIN_AGE <= age <= MAX_AGE_APPLY, f'{MIN_AGE}-{MAX_AGE_APPLY}', age,
              f'السن وقت التقديم من {MIN_AGE} إلى {MAX_AGE_APPLY}')
        if months:
            end_age = age_on(birth_date, add_months(today, int(months)))
            check('age_at_maturity', end_age <= MAX_AGE_END, f'<= {MAX_AGE_END}', end_age,
                  f'السن عند نهاية السداد لا يتجاوز {MAX_AGE_END}')
    check('monthly_income', income >= MIN_INCOME, f'>= {MIN_INCOME}', str(income.quantize(D('.01'))),
          f'دخل شهري موثق (متوسط آخر {STATEMENT_DAYS} يوم) لا يقل عن {MIN_INCOME} جنيه')
    check('no_pending_loan', not has_pending_loan, 'none', 'pending' if has_pending_loan else 'none', 'لا يوجد طلب قرض قيد المراجعة')

    headroom = max(income * MAX_DTI - obligations, D(0))
    reference_months = int(months) if months else MAX_MONTHS
    affordable = min(max_principal(headroom, reference_months), D(MAX_AMOUNT))
    affordable = (affordable // 100 * 100) if affordable >= MIN_AMOUNT else D(0)

    new_payment = None
    if amount is not None:
        check('amount_range', MIN_AMOUNT <= D(amount) <= MAX_AMOUNT, f'{MIN_AMOUNT}-{MAX_AMOUNT}', str(amount),
              f'مبلغ القرض من {MIN_AMOUNT} إلى {MAX_AMOUNT} جنيه')
    if months is not None:
        check('term_range', MIN_MONTHS <= int(months) <= MAX_MONTHS, f'{MIN_MONTHS}-{MAX_MONTHS}', int(months),
              f'مدة السداد من {MIN_MONTHS} إلى {MAX_MONTHS} شهر')
    if amount is not None and months is not None:
        new_payment = installment(amount, int(months))
        total = obligations + new_payment
        ratio = (total / income) if income else D(1)
        check('debt_to_income', income > 0 and ratio <= MAX_DTI, f'<= {MAX_DTI * 100:.0f}%',
              f'{(ratio * 100).quantize(D(".1"))}%', f'إجمالي الأقساط لا يتجاوز {MAX_DTI * 100:.0f}% من الدخل')

    failed = [c for c in checks if not c['ok']]
    decision = 'not_eligible' if failed else ('needs_data' if missing else 'eligible')
    result = {'decision': decision, 'can_apply': decision == 'eligible', 'approval': 'requires_manual_review',
              'checks': checks, 'missing': missing, 'age': age, 'income_monthly': egp(cashflow['income_monthly_minor']),
              'existing_installments': str(obligations.quantize(D('.01'))),
              'max_installment': str(headroom.quantize(D('.01'))), 'max_affordable_amount': str(affordable),
              'annual_rate': str(ANNUAL_RATE), 'demo': True}
    if new_payment is not None:
        result['monthly_payment'] = str(new_payment)
    result['advice'] = advise(result, cashflow, amount, months, new_payment, headroom)
    return result


def advise(result, cashflow, amount, months, new_payment, headroom):
    """Arabic, data-backed guidance. Never invents numbers: every figure comes from the ledger."""
    failed = {c['code'] for c in result['checks'] if not c['ok']}
    lines = []
    if not cashflow['has_data']:
        return ['لا توجد حركات كافية في حسابك آخر 90 يومًا لتقدير الدخل. بعد إيداع الراتب وتسجيل مصروفاتك أقدر أحلل وضعك بدقة.']
    if 'monthly_income' in failed:
        lines.append(f"متوسط دخلك الشهري المسجل {cashflow['income_monthly']} جنيه، وده أقل من الحد الأدنى {MIN_INCOME}. "
                     'الدخل بيتحسب من الإيداعات والتحويلات الواردة، فمحتاج تنتظم الإيداعات لحد ما المتوسط يوصل للحد المطلوب.')
    if 'debt_to_income' in failed and new_payment is not None:
        lines.append(f'القسط المتوقع {new_payment} جنيه، والمسموح لك حتى {headroom.quantize(D(".01"))} جنيه شهريًا '
                     f'(35% من الدخل بعد أقساطك الحالية).')
        if result['max_affordable_amount'] != '0':
            lines.append(f"المبلغ اللي يناسب دخلك حاليًا بنفس المدة تقريبًا: {result['max_affordable_amount']} جنيه.")
    if new_payment is not None and not failed:
        # Eligible: check the budget can really absorb the payment, otherwise show what to cut.
        free = int(cashflow['income_monthly_minor']) - int(cashflow['spending_monthly_minor'])
        pay_minor = int((new_payment * 100).to_integral_value())
        free = max(free, 0)
        if free < pay_minor:
            plan = savings_plan(pay_minor - free, cashflow)
            result['savings_plan'] = plan
            lines.append(f"بعد مصروفاتك الحالية بيفضلك حوالي {egp(free)} جنيه شهريًا، والقسط {new_payment} جنيه. "
                         f"عشان تقدر تسدد من غير ضغط محتاج توفر {plan['needed_monthly']} جنيه شهريًا.")
            lines.extend(plan_lines(plan))
    if not new_payment and result['max_affordable_amount'] != '0' and not failed:
        lines.append(f"أقصى قرض يناسب دخلك حاليًا حوالي {result['max_affordable_amount']} جنيه "
                     f"(قسط حتى {headroom.quantize(D('.01'))} جنيه شهريًا).")
    if 'age_at_maturity' in failed:
        lines.append('جرّب مدة سداد أقصر عشان سنك عند نهاية القرض يبقى ضمن الحد.')
    return lines


def plan_lines(plan):
    lines = []
    for cut in plan['cuts']:
        where = f" (خصوصًا {cut['merchant']})" if cut['merchant'] else ''
        lines.append(f"لو قللت {cut['label']}{where} بحوالي {cut['cut_by']} جنيه في الشهر (حاليًا {cut['current_monthly']}).")
    if not plan['covered']:
        lines.append(f"ولسه ناقص {plan['remaining_gap']} جنيه شهريًا؛ جرّب مبلغًا أقل أو مدة أطول.")
    return lines


def saving_goal_advice(goal_minor, months, cashflow):
    """Savings target: monthly amount needed and which categories to cut to reach it."""
    monthly_needed = int((D(goal_minor) / months).to_integral_value(rounding=ROUND_HALF_UP))
    free = int(cashflow['income_monthly_minor']) - int(cashflow['spending_monthly_minor'])
    plan = savings_plan(monthly_needed - max(free, 0), cashflow)
    return {'goal': egp(goal_minor), 'months': months, 'monthly_needed': egp(monthly_needed),
            'free_now': egp(max(free, 0)), 'plan': plan, 'lines': plan_lines(plan)}
