"""Read-only financial planning. All amounts come from Decimal tools, never an LLM.

The demo ledger has transfers, not a classified expense ledger. Budgets and goal
contributions are explicitly self-reported; cash balances remain server-owned.
"""
import calendar
from datetime import datetime
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
import re
from zoneinfo import ZoneInfo

from bankwise.rag.arabic import normalize

TOOLS = {'financial_summary', 'forecast_balance', 'plan_savings', 'review_savings_goal'}
PROFILE = {'monthly_income', 'monthly_expenses', 'expense_categories', 'cut_limits'}
CATEGORIES = {'purchases': 'مشتريات', 'dining': 'خروجات ومطاعم', 'bills': 'فواتير',
              'installments': 'أقساط', 'rent': 'إيجار', 'essentials': 'احتياجات أساسية', 'other': 'أخرى'}
CUTTABLE = {'purchases', 'dining'}
LABELS = {'goal_amount': 'المبلغ اللي عايز تحوشه بالجنيه', 'months': 'مدة الهدف بالشهور',
          'monthly_income': 'دخلك الشهري بالجنيه', 'monthly_expenses': 'إجمالي مصروفاتك الشهرية شامل الأقساط والفواتير',
          'income_received': 'الدخل اللي استلمته بالفعل هذا الشهر بالجنيه (اكتب 0 لو لسه)',
          'saved_so_far': 'إجمالي المبلغ المخصص فعلًا للهدف حتى الآن',
          'elapsed_months': 'عدد الشهور اللي عدّت من مدة الهدف',
          'expense_categories': 'توزيع المصروفات', 'cut_limits': 'التخفيضات الشهرية اللي وافقت عليها'}
CENT = Decimal('.01')


def today():
    return datetime.now(ZoneInfo('Africa/Cairo')).date()


def dec(value):
    return Decimal(str(value))


def money(value):
    return str(dec(value).quantize(CENT, rounding=ROUND_HALF_UP))


def display(value):
    return f'{dec(value):,.2f} جنيه'


def validate_budget(values):
    categories = values.get('expense_categories', {})
    if sum(map(dec, categories.values()), Decimal(0)) > dec(values['monthly_expenses']):
        raise ValueError('مجموع التصنيفات أكبر من إجمالي المصروفات. راجع الأرقام.')


def budget_summary(values):
    validate_budget(values)
    income, expenses = dec(values['monthly_income']), dec(values['monthly_expenses'])
    categories = {k: money(v) for k, v in values.get('expense_categories', {}).items()}
    return {'income': money(income), 'expenses': money(expenses), 'net_savings': money(income - expenses),
            'categories': categories, 'unclassified_expenses': money(expenses - sum(map(dec, categories.values()), Decimal(0))),
            'source': 'self_reported'}


def savings_plan(values):
    summary = budget_summary(values)
    goal = dec(values['goal_amount'])
    saved = dec(values.get('saved_so_far', 0))
    elapsed = values.get('elapsed_months', 0)
    duration = values['months']
    if elapsed > duration:
        raise ValueError('الشهور المنقضية أكبر من مدة الهدف. راجع مدة الهدف.')
    remaining_goal, remaining_months = max(Decimal(0), goal - saved), duration - elapsed
    cuts = {k: min(dec(v), dec(summary['categories'].get(k, 0)))
            for k, v in values.get('cut_limits', {}).items() if k in CUTTABLE}
    cuts = {k: v for k, v in cuts.items() if v > 0}
    monthly = dec(summary['net_savings']) + sum(cuts.values(), Decimal(0))
    projected = max(Decimal(0), monthly) * remaining_months
    target = (remaining_goal / remaining_months).quantize(CENT, rounding=ROUND_CEILING) if remaining_months else None
    gap = max(Decimal(0), remaining_goal - projected)
    status = 'reached' if remaining_goal == 0 else 'deadline_reached' if remaining_months == 0 else 'active'
    return {'summary': summary, 'goal_amount': money(goal), 'months': duration,
            'saved_so_far': money(saved), 'elapsed_months': elapsed, 'remaining_goal': money(remaining_goal),
            'remaining_months': remaining_months, 'monthly_target': money(target) if target is not None else None,
            'baseline_savings': summary['net_savings'], 'cuts': {k: money(v) for k, v in cuts.items()},
            'monthly_savings_after_cuts': money(monthly), 'projected_total': money(projected),
            'remaining_gap': money(gap), 'feasible': gap == 0, 'goal_status': status,
            'contributions_source': 'self_reported', 'currency': 'EGP', 'demo': True,
            'assumptions': 'الدخل والمصروفات وتقدم الهدف حسب بياناتك؛ الفائض ليس ادخارًا مؤكدًا. لا يتم حجز أو تحويل أموال.'}


def forecast_balance(values, current_balance, as_of):
    summary = budget_summary(values)
    total_days = calendar.monthrange(as_of.year, as_of.month)[1]
    days = total_days - as_of.day
    expenses = (dec(summary['expenses']) * days / total_days).quantize(CENT, rounding=ROUND_HALF_UP)
    income = max(Decimal(0), dec(summary['income']) - dec(values['income_received'])) if days else Decimal(0)
    return {'as_of': as_of.isoformat(), 'days_remaining': days, 'current_balance': money(current_balance),
            'remaining_income': money(income), 'remaining_expenses': money(expenses),
            'forecast_balance': money(dec(current_balance) + income - expenses), 'currency': 'EGP', 'demo': True,
            'source': 'demo_balance_and_self_reported_budget',
            'assumptions': 'تقدير يفترض دخلًا شهريًا متكررًا ومصروفات موزعة بالتساوي على الأيام؛ ليس نموذج تنبؤ متدربًا أو ضمانًا.'}


def plan_answer(plan):
    lines = [f"هدفك {display(plan['goal_amount'])}؛ خصصت له حسب تأكيدك {display(plan['saved_so_far'])}، والمتبقي {display(plan['remaining_goal'])} خلال {plan['remaining_months']} شهر."]
    if plan['goal_status'] == 'reached':
        lines.append('وصلت لهدف الادخار حسب المبلغ اللي أكدته.')
    elif plan['goal_status'] == 'deadline_reached':
        lines.append('مدة الهدف انتهت ولسه فيه مبلغ ناقص. ابدأ خطة بمدة جديدة.')
    else:
        lines.append(f"المطلوب شهريًا {display(plan['monthly_target'])}. الفائض قبل التخفيضات {display(plan['baseline_savings'])}.")
        if plan['cuts']:
            lines.append('التخفيضات ضمن الحدود اللي حددتها: ' + '، '.join(f'{CATEGORIES[k]}: {display(v)}' for k, v in plan['cuts'].items()) + '.')
        else:
            lines.append('لم أفترض أي تخفيضات. تقدر تحدد الجزء الاختياري من المشتريات والخروجات في نموذج التخطيط.')
        lines.append(f"الفائض الشهري بعد التخفيضات {display(plan['monthly_savings_after_cuts'])}، والمساهمات المتوقعة خلال المدة المتبقية {display(plan['projected_total'])}.")
        if dec(plan['monthly_savings_after_cuts']) < 0:
            lines.append('ميزانيتك فيها عجز؛ لا أعتبر العجز ادخارًا.')
        lines.append('الهدف ممكن تحت الافتراضات دي لو خصصت المبالغ فعلًا.' if plan['feasible'] else
                     f"الخطة ناقصها {display(plan['remaining_gap'])}. راجع المدة أو المصروفات الاختيارية، مع الحفاظ على الأساسيات والفواتير والأقساط.")
    return '\n\n'.join([*lines, plan['assumptions']])


def normalized(text):
    return normalize(text).translate(str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬', '01234567890123456789.,'))


# Deliberately bounded language parsing; ambiguous values stay missing.
WORDS = {'صفر': 0, 'واحد': 1, 'واحده': 1, 'اتنين': 2, 'اثنين': 2, 'ثلاثه': 3, 'تلاته': 3,
         'اربعه': 4, 'خمسه': 5, 'سته': 6, 'سبعه': 7, 'ثمانيه': 8, 'تمانيه': 8, 'تسعه': 9,
         'عشره': 10, 'عشرين': 20, 'ثلاثين': 30, 'تلاتين': 30, 'اربعين': 40, 'خمسين': 50,
         'ستين': 60, 'سبعين': 70, 'ثمانين': 80, 'تمانين': 80, 'تسعين': 90, 'ميه': 100, 'مائه': 100}
NUMBER = r'(?:-?\d+(?:,\d{3})*(?:\.\d+)?|' + '|'.join(WORDS) + r'|الفين)'
AMOUNT = r'(' + NUMBER + r')(?:\s*(الف|الاف|آلاف|k|thousand|مليون))?(?![\w.,])'


def parse_amount(number, unit=None):
    base = Decimal(2000) if number == 'الفين' else Decimal(WORDS[number]) if number in WORDS else dec(number.replace(',', ''))
    return str(base * (1000000 if unit == 'مليون' else 1000 if unit else 1))


def extract_arguments(message, missing=()):
    text = normalized(message)
    values = {}
    patterns = {
        'goal_amount': r'(?:احوش|اوفر|ادخر|توفير|ادخار|هدف(?:ي)?|save|saving|goal)(?:\s+(?:مبلغ|of|egp))?\s*',
        'monthly_income': r'(?:مرتبي|راتبي|دخلي|دخلي الشهري|الدخل الشهري|monthly income|income|salary)\s*',
        'monthly_expenses': r'(?:مصاريفي|مصروفاتي|بصرف|مصروفاتي الشهريه|المصروفات الشهريه|monthly expenses|expenses)\s*',
        'saved_so_far': r'(?:حوشت|وفرت|ادخرت|خصصت|saved(?: so far)?)\s*',
        'income_received': r'(?:استلمت(?: من (?:مرتبي|دخلي))?|الدخل المستلم|income received|received)\s*',
    }
    for key, prefix in patterns.items():
        matches = re.findall(r'(?<!\w)و?' + prefix + r'(?:هو\s+|هي\s+|is\s+|[:=]\s*)?' + AMOUNT, text)
        if len(matches) == 1:
            values[key] = parse_amount(*matches[0])
    durations = re.findall(r'(' + NUMBER + r')\s*(شهر|شهور|اشهر|سنه|سنين|سنوات|months?|years?)(?!\w)', text)
    if len(durations) == 1:
        number, unit = durations[0]
        number = dec(parse_amount(number))
        number *= 12 if unit in {'سنه', 'سنين', 'سنوات', 'year', 'years'} else 1
        if number == int(number):
            values['months'] = int(number)
    elif not durations:
        for phrase, duration in [('شهرين', 2), ('شهر واحد', 1), ('نص سنه', 6), ('نصف سنه', 6), ('سنتين', 24), ('خلال سنه', 12), ('في سنه', 12), ('بعد شهر', 1), ('عدي شهر', 1), ('عدت شهر', 1), ('فات شهر', 1)]:
            if re.search(r'(?<!\w)و?' + phrase + r'(?!\w)', text):
                values['months'] = duration
                break
    reviewing = bool(re.search(r'حوشت|وفرت|ادخرت|راجع|عدل|saved|review', text)) or 'elapsed_months' in missing
    if reviewing and re.search(r'(?:عدي|عدت|فات|بعد|elapsed|after)\s', text) and 'months' in values:
        values['elapsed_months'] = values.pop('months')
    if len(missing) == 1:
        key = next(iter(missing))
        match = re.fullmatch(AMOUNT + r'(?:\s*(?:جنيه|egp))?', text.strip())
        if match and key in {'goal_amount', 'monthly_income', 'monthly_expenses', 'saved_so_far', 'income_received', 'months', 'elapsed_months'}:
            value = parse_amount(*match.groups())
            if key in {'months', 'elapsed_months'}:
                if dec(value) == int(dec(value)):
                    values[key] = int(dec(value))
            else:
                values[key] = value
    category_labels = {'purchases': r'(?:المشتريات|مشتريات)', 'dining': r'(?:الخروجات|خروجات|المطاعم)',
                       'bills': r'(?:الفواتير|فواتير)', 'installments': r'(?:الاقساط|اقساط)',
                       'rent': r'(?:الايجار|ايجار)', 'essentials': r'(?:الاساسيات|اساسيات)'}
    for key, label in category_labels.items():
        # Explicit prefixes keep a proposed cut from becoming a recorded expense.
        expenses = re.findall(r'(?:مصاريف|مصروفات|بصرف علي)\s+' + label + r'\s*' + AMOUNT, text)
        cuts = re.findall(r'(?:اقلل|قلل|اخفض|خفض)\s+(?:من\s+)?' + label + r'\s*(?:بمقدار\s*)?' + AMOUNT, text)
        if len(expenses) == 1:
            values.setdefault('expense_categories', {})[key] = parse_amount(*expenses[0])
        if len(cuts) == 1:
            values.setdefault('cut_limits', {})[key] = parse_amount(*cuts[0])
    return values


def route_finance(message):
    text = normalized(message)
    # Mixed money-moving requests belong to the existing supervisor and OTP gate.
    if re.search(r'(?<!\w)(?:حول|ابعت|ارسل|transfer|send|افتح|اقفل)(?!\w)', text):
        return []
    if re.search(r'شروط|رسوم|فايده|فوائد|قرض|قروض|كشف حساب|حساب توفير|مش عايز احوش|لا اريد الادخار', text):
        return []
    savings = bool(re.search(r'(?<!\w)(?:احوش|اوفر|ادخر|ادخار|الادخار|تحويش|توفير|التوفير|حوش|هدف|هدفي|save|savings?|goal)(?!\w)', text))
    review = bool(re.search(r'حوشت|وفرت|ادخرت|راجع.*(?:خط|هدف)|عدل.*(?:خط|هدف)|review.*(?:goal|plan)|saved so far', text))
    forecast = bool(re.search(r'forecast|predict|توقع|متوقع|هيتبقي|هيفضل|حيتبقي|رصيد.*(?:اخر|نهايه)|balance.*(?:end|closing)', text))
    summary = bool(re.search(r'ميزاني|تخطيط مالي|التخطيط المالي|budget|financial summary|(?:حلل|تحليل).*(?:مصاريف|مصروف|انفاق)|فلوسي (?:بتروح|راحت) فين', text))
    result = []
    if review:
        result.append('review_savings_goal')
    elif savings:
        result.append('plan_savings')
    if forecast:
        result.append('forecast_balance')
    if summary and not result:
        result.append('financial_summary')
    return result
