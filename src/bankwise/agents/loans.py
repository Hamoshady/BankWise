"""Fictional multi-bank advisor: retrieval and graph orchestration, deterministic money rules."""
from contextvars import Context
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from functools import lru_cache
import re
from typing import TypedDict
from uuid import uuid4

from langgraph.graph import END, START, StateGraph

from bankwise.rag.arabic import normalize

VERSION = 'demo-loans-v1'
KINDS = {'car': 'سيارة', 'personal': 'شخصي', 'home': 'عقاري', 'education': 'تعليم', 'business': 'مشروع'}
PROFILE_FIELDS = {'monthly_income', 'existing_installments', 'living_expenses', 'emergency_buffer'}
ADVICE_FIELDS = {'loan_type', 'amount', 'months'} | PROFILE_FIELDS
KEYWORDS = {'car': ['car', 'vehicle', 'عربية', 'سيارة'], 'personal': ['personal', 'شخصي'],
            'home': ['home', 'mortgage', 'عقار', 'عقاري', 'منزل'],
            'education': ['education', 'tuition', 'تعليم'], 'business': ['business', 'مشروع']}


def identify_type(message):
    words = set(re.findall(r'[^\W_]+', normalize(message)))
    matches = [kind for kind, aliases in KEYWORDS.items() if words & {normalize(w) for w in aliases}]
    return matches[0] if len(matches) == 1 else None


def policies():
    products = [('car', ['.18', '.16', '.165'], 10000, 500000, 60),
                ('personal', ['.20', '.19', '.21'], 8000, 300000, 60),
                ('home', ['.14', '.15', '.16'], 15000, 1500000, 240),
                ('education', ['.13', '.14', '.15'], 7000, 200000, 48),
                ('business', ['.23', '.22', '.24'], 18000, 750000, 84)]
    rows = []
    for kind, rates, income, amount, months in products:
        for index, (bank, dti, fee) in enumerate([('A', '.40', '.01'), ('B', '.45', '.04'), ('C', '.50', '.005')]):
            row = dict(policy_id=f'{bank}-{kind}', bank=f'Bank {bank} (تجريبي)', loan_type=kind,
                       annual_rate=rates[index], fee_rate=fee, max_dti=dti, min_income=income,
                       min_amount=10000, max_amount=amount, min_months=12, max_months=months,
                       version=VERSION)
            row['text'] = (f"Bank {bank} fictional {kind} loan. Annual reducing balance rate {Decimal(rates[index]):.1%}; "
                           f"upfront fee {Decimal(fee):.1%}; income >= {income} EGP; amount 10000–{amount} EGP; "
                           f"12–{months} months; debt/income <= {Decimal(dti):.0%}. Preliminary simulation only.")
            rows.append(row)
    return rows


def retrieve_policies(loan_type):
    # Exact product filtering preserves every bank. TF-IDF is the notebook's default retrieval mode.
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    rows = [p for p in policies() if p['loan_type'] == loan_type]
    if not rows:
        return []
    vectors = TfidfVectorizer().fit_transform([f'{loan_type} loan income rate fee months'] + [p['text'] for p in rows])
    scores = cosine_similarity(vectors[:1], vectors[1:])[0]
    return sorted([{**p, 'retrieval_score': float(score)} for p, score in zip(rows, scores)],
                  key=lambda p: (-p['retrieval_score'], p['policy_id']))


def number(value):
    if isinstance(value, bool):
        raise ValueError('Expected a finite number')
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise ValueError('Expected a finite number') from None
    if not result.is_finite():
        raise ValueError('Expected a finite number')
    return result


def calculate_loan(amount, months, annual_rate, fee_rate):
    principal, annual, fee = map(number, (amount, annual_rate, fee_rate))
    if principal <= 0 or type(months) is not int or months <= 0 or annual < 0 or fee < 0:
        raise ValueError('Invalid loan inputs')
    r = annual / 12
    payment = principal / months if not r else principal * r / (1 - (1 + r) ** -months)
    return dict(monthly_payment=payment, total_interest=payment * months - principal,
                upfront_fee=principal * fee, total_repayment=payment * months + principal * fee)


def eligibility_reasons(profile, policy, amount, months, payment):
    income = number(profile['monthly_income'])
    existing, living, buffer = (number(profile[key]) for key in ('existing_installments', 'living_expenses', 'emergency_buffer'))
    if min(income, existing, living, buffer) < 0:
        raise ValueError('Negative financial profile')
    reasons = []
    if income < policy['min_income']:
        reasons.append('الدخل أقل من الحد الأدنى للمنتج')
    if not policy['min_amount'] <= number(amount) <= policy['max_amount']:
        reasons.append('المبلغ خارج حدود المنتج')
    if not policy['min_months'] <= months <= policy['max_months']:
        reasons.append('المدة خارج حدود المنتج')
    tolerance = Decimal('0.00000001')
    if income <= 0 or existing + payment > income * number(policy['max_dti']) + tolerance:
        reasons.append('الأقساط تتجاوز نسبة الالتزامات المسموحة من الدخل')
    if payment > income - existing - living - buffer + tolerance:
        reasons.append('القسط يتجاوز المتاح بعد الالتزامات والمعيشة والاحتياطي')
    return reasons


def compare_offers(profile, policy_rows, amount, months):
    offers = []
    for policy in policy_rows:
        costs = calculate_loan(amount, months, policy['annual_rate'], policy['fee_rate'])
        reasons = eligibility_reasons(profile, policy, amount, months, costs['monthly_payment'])
        offers.append({**policy, **costs, 'amount': str(amount), 'months': months,
                       'eligible': not reasons, 'reasons': reasons})
    return offers


def recommend_offer(offers, priority):
    if priority not in ('lowest_total', 'lowest_monthly'):
        raise ValueError('Unknown priority')
    key = 'total_repayment' if priority == 'lowest_total' else 'monthly_payment'
    return min((o for o in offers if o['eligible']), key=lambda o: (o[key], o['policy_id']), default=None)


class AdvisorState(TypedDict, total=False):
    arguments: dict
    profile: dict
    policies: list
    offers: list
    recommendation: dict | None
    trace: list[str]
    next_tool: str
    ranked: bool


def legal_tools(state):
    missing = [name for name, field in [('read_profile', 'profile'), ('retrieve', 'policies')] if field not in state]
    if missing:
        return missing
    if 'offers' not in state:
        return ['compare']
    if not state.get('ranked'):
        return ['rank']
    return ['answer']


@lru_cache(maxsize=1)
def build_graph():
    def planner(state):
        tool = legal_tools(state)[0]
        return {'next_tool': tool, 'trace': state.get('trace', []) + ['planner:' + tool]}

    def profile(state):
        return {'profile': {key: state['arguments'][key] for key in PROFILE_FIELDS}}

    def retrieve(state):
        return {'policies': retrieve_policies(state['arguments']['loan_type'])}

    def compare(state):
        args = state['arguments']
        return {'offers': compare_offers(state['profile'], state['policies'], args['amount'], args['months'])}

    def rank(state):
        return {'ranked': True, 'recommendation': recommend_offer(state['offers'], state['arguments'].get('priority', 'lowest_total'))}

    graph = StateGraph(AdvisorState)
    graph.add_node('planner', planner)
    for name, func in [('read_profile', profile), ('retrieve', retrieve), ('compare', compare), ('rank', rank)]:
        graph.add_node(name, func)
        graph.add_edge(name, 'planner')
    graph.add_node('answer', lambda state: {})
    graph.add_edge(START, 'planner')
    graph.add_conditional_edges('planner', lambda state: state['next_tool'],
                                {name: name for name in ('read_profile', 'retrieve', 'compare', 'rank', 'answer')})
    graph.add_edge('answer', END)
    # The parent persists the completed quote and trace. Do not inherit its root-only
    # saver for transient Decimal-valued subgraph steps.
    return graph.compile(checkpointer=False)


def advise(arguments, customer_ref, quote_id):
    # Isolate this pure calculation graph from the caller's persistence/runtime context.
    # The parent checkpoints its JSON result, while transient Decimal states stay local.
    state = Context().run(build_graph().invoke, {'arguments': arguments, 'trace': []}, {'recursion_limit': 20})
    # Ranking and eligibility use unrounded Decimal amounts; only serialize after both finish.
    def serialized(offer):
        return {key: str(value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP)) if isinstance(value, Decimal) else value
                for key, value in offer.items()}
    rec = state['recommendation']
    priority = arguments.get('priority', 'lowest_total')
    reason = 'أقل إجمالي سداد شامل الرسوم' if priority == 'lowest_total' else 'أقل قسط شهري'
    answer = (f"الترشيح: {rec['bank']} — {rec['policy_id']}، لأنه يحقق {reason} بين العروض المطابقة مبدئيًا."
              if rec else 'لا يوجد عرض مطابق مبدئيًا. راجع أسباب الاستبعاد وجرّب مبلغًا أقل أو مدة مختلفة.')
    return dict(quote_id=str(quote_id), quote_version=str(uuid4()), policy_version=VERSION,
                expires_at=(datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat(),
                customer_ref=str(customer_ref), profile={**state['profile'], 'source': 'self_reported'},
                arguments=arguments, offers=[serialized(o) for o in state['offers']],
                recommendation=serialized(rec) if rec else None, priority=priority,
                status='offers_ready' if rec else 'no_match', demo=True, retrieval_mode='tfidf',
                trace=state['trace'], answer=answer + ' هذه محاكاة وليست موافقة ائتمانية؛ بيانات الدخل مدخلة منك وغير موثقة.',
                citations=[{'source': f"{p['policy_id']} · {VERSION} · بنك تجريبي", 'excerpt': p['text']} for p in state['policies']])
