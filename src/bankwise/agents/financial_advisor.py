"""A non-persistent LangGraph advisory branch driven by verified financial results."""
from datetime import date, datetime, timedelta
import re
from typing import TypedDict
from zoneinfo import ZoneInfo

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from bankwise.agents.cash_flow import CashFlowQuery
from bankwise.agents.financial_intelligence import IntelligenceReport, summarize_financial_intelligence
from bankwise.core.errors import InvalidInputError, ServiceUnavailable


_INTENTS = (
    ('financial_recurring', r'\b(?:recurr\w*|subscriptions?)\b|متكرر|اشتراك|دوري'),
    ('financial_anomalies', r'\b(?:unusual|anomal\w*|outliers?)\b|غير معتاد|غير طبيعي|شاذ'),
    ('financial_budget', r'\bbudget\w*\b|ميزاني[هة]'),
    ('financial_recommendations', r'\b(?:financial habits|financial recommendations?|what should i review|improve my spending)\b|عاداتي المالي|حسن عادات|راجع ايه|راجع إيه|توصيات مالي'),
    ('financial_categories', r'where does most of my money go|\bspending categor\w*|most money|اكتر حاج[هة]|أكتر حاج[هة]|اكثر شي|أكثر شي|فئات الإنفاق'),
    ('financial_spending', r'\b(?:how much did i spend|how much have i spent|spending increase|did i spend|spending this month|spending last month|compare my spending)\b|مصاريفي|كم صرفت|الإنفاق'),
)
_MUTATION = re.compile(
    r'\b(?:transfer|send|pay|move)\s+(?:the |my )?(?:money|funds|cash|egp|[0-9]+)|'
    r'\b(?:execute|initiate|make)\s+(?:a |the )?transfer\b|\b(?:block|close|open)\s+(?:my |an? |the )?(?:account|card)\b|'
    r'حو[ّ]?ل\s+(?:فلوس|اموال|أموال|مبلغ|[0-9]+)|ادفع\s|اقفل\s+(?:الحساب|الكارت)', re.I,
)
_PERIOD = re.compile(r'(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)')
_ACCOUNT = re.compile(r'(?<![\w-])(?:[0-9]{12}|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})(?![\w-])', re.I)
_SPECIFIC = re.compile(r'\b(?:this|that|specific|selected|savings|salary|one|my) account\b|الحساب ده|حساب معين|حساب محدد|حساب التوفير|حساب الراتب', re.I)
_ALL = re.compile(r'\ball (?:my |owned )?accounts\b|كل حساباتي|جميع حساباتي', re.I)
_THIS = re.compile(r'\bthis month\b|الشهر ده|الشهر الحالي|هذا الشهر', re.I)
_LAST = re.compile(r'\blast month\b|الشهر اللي فات|الشهر السابق|الشهر الماضي', re.I)
_COMPARISON = re.compile(r'\b(?:compared?|increase|more than)\b|مقارن|زادت', re.I)

_COPY = {
    'period': ('Which period should I analyze? Use two YYYY-MM-DD dates (start included, end excluded), or say this month or last month.',
               'ما الفترة التي تريد تحليلها؟ اذكر تاريخين بصيغة YYYY-MM-DD، الأول مشمول والثاني غير مشمول، أو قل هذا الشهر أو الشهر الماضي.'),
    'account': ('Which account should I analyze? Provide an account reference or say all accounts.',
                'أي حساب تريد تحليله؟ اذكر رقم الحساب أو قل جميع حساباتي.'),
    'abstain': ('This advisor can review financial evidence only. Ask a separate banking question for an action.',
                'يمكن للمستشار مراجعة الأدلة المالية فقط. اطرح طلبًا مصرفيًا منفصلًا لتنفيذ إجراء.'),
    'unavailable': ('Financial insights are unavailable. Try again later.',
                    'الرؤى المالية غير متاحة الآن. حاول مرة أخرى لاحقًا.'),
    'empty': ('There is insufficient evidence for this question in the selected scope.',
              'لا تتوفر أدلة كافية للإجابة عن هذا السؤال في النطاق المحدد.'),
    'no_findings': ('There are no eligible findings for this question in the selected scope.',
                   'لا توجد نتائج مستوفية للشروط في النطاق المحدد.'),
    'comparison': ('A comparison requires two equivalent complete months with verified coverage.',
                   'تتطلب المقارنة شهرين مكتملين ومتساويين في نطاق التحليل مع توفر أدلة كافية.'),
    'spending': ('External outflows', 'الصادر الخارجي'),
    'unknown': ('External outflows may include movements with unknown purpose.',
                'قد يشمل الصادر الخارجي حركات غير معروفة الغرض.'),
    'evidence': ('See the supporting evidence and methodology below.',
                 'راجع الأدلة الداعمة وطريقة التحليل أدناه.'),
}


def detect_tool(message):
    for tool, pattern in _INTENTS:
        if re.search(pattern, message, re.I):
            return tool
    return None


def _month(day, offset=0):
    month = day.month - 1 + offset
    return date(day.year + month // 12, month % 12 + 1, 1)


def _period(message, explicit, today):
    if explicit.start or explicit.end:
        return (explicit.start, explicit.end) if explicit.start and explicit.end else None
    dates = _PERIOD.findall(message)
    if dates:
        if len(dates) != 2:
            return None
        try:
            return tuple(date.fromisoformat(value) for value in dates)
        except ValueError:
            return None
    if _THIS.search(message) or (_LAST.search(message) and _COMPARISON.search(message)):
        return _month(today), today + timedelta(days=1)
    if _LAST.search(message):
        return _month(today, -1), _month(today)
    return None


class AdvisorState(TypedDict, total=False):
    query: CashFlowQuery
    tool: str
    comparison: bool
    result: dict


def _projection(report, tool, lang, comparison):
    spending = report.spending
    if tool == 'financial_categories':
        rows = [item for item in spending if item.metric.startswith(('purpose.', 'dominant.'))]
    elif tool == 'financial_spending':
        rows = [item for item in spending if item.metric == 'month_over_month_gross_outflow_change'] if comparison else [
            item for item in spending if item.metric in ('outflows', 'internal_transfers', 'purpose.UNKNOWN_PURPOSE')]
    elif tool == 'financial_recurring':
        rows = list(report.recurring)
    elif tool == 'financial_anomalies':
        rows = list(report.anomalies)
    elif tool == 'financial_recommendations':
        rows = list(report.recommendations)
    else:
        rows = [report.budget] if report.budget.status == 'suggested' else []

    insufficient = (not rows or all(getattr(row, 'sufficiency', None) == 'insufficient' for row in rows))
    evaluated = (
        tool == 'financial_recurring' and report.recurring_status == 'evaluated'
        or tool == 'financial_anomalies' and report.anomaly_status == 'evaluated'
        or tool == 'financial_recommendations' and report.recommendation_status == 'no_eligible_recommendations'
    )
    if insufficient:
        key = 'comparison' if comparison else 'no_findings' if evaluated else 'empty'
        return _COPY[key][lang], 'no_findings' if evaluated else 'insufficient_evidence', []
    if tool == 'financial_spending' and not comparison and rows[0].value is not None:
        primary = next(row for row in rows if row.metric == 'outflows')
        answer = f'{_COPY["spending"][lang]} · {primary.value:,.2f} EGP. {_COPY["unknown"][lang]}'
    elif tool == 'financial_recommendations':
        answer = rows[0].explanation['ar' if lang else 'en']
    else:
        answer = _COPY['evidence'][lang]
    return answer, 'available', [item.model_dump(mode='json') for item in rows]


def run_advisor(session, owner, body, tool, context, *, today=None):
    """The authorized workflow owns this branch. No saver, planner, retrieval or write nodes."""
    today = today or datetime.now(ZoneInfo('Africa/Cairo')).date()
    lang = 1 if re.search(r'[\u0600-\u06ff]', body.message) else context.get('lang', 0) if context else 0
    comparison = bool((context or {}).get('comparison') or
                      tool == 'financial_spending' and _COMPARISON.search(body.message))
    explicit = body.advisor
    if '\x00' in body.message or body.arguments.model_dump(exclude_none=True):
        raise InvalidInputError()
    if _MUTATION.search(body.message):
        return {'answer': _COPY['abstain'][lang], 'status': 'abstained'}, None
    period = _period(body.message, explicit, today)
    accounts = _ACCOUNT.findall(body.message)
    all_owned = explicit.scope == 'all_owned' or bool(_ALL.search(body.message))
    account = explicit.account_id or (accounts[0] if len(accounts) == 1 else None)
    conflicting_account = bool(explicit.account_id and accounts and str(explicit.account_id).lower() != accounts[0].lower())
    if (len(accounts) > 1 or conflicting_account or all_owned and account is not None
            or account is None and not all_owned and (_SPECIFIC.search(body.message) or explicit.scope == 'single_account')):
        field = 'account'
    elif period is None:
        field = 'period'
    else:
        field = None
    previous = context or {}
    if previous.get('field') == 'account' and not (account or all_owned):
        field = 'account'
    if period is None and previous.get('period') and not (_PERIOD.search(body.message) or explicit.start or explicit.end):
        period = tuple(date.fromisoformat(value) for value in previous['period'])
        if field == 'period':
            field = None
    if not account and not all_owned and previous.get('account_id'):
        account = previous['account_id']
    if field:
        return {'answer': _COPY[field][lang], 'status': 'clarification'}, {
            'tool': tool, 'field': field, 'lang': lang, 'comparison': comparison,
            'period': [value.isoformat() for value in period] if period else None,
            'account_id': str(account) if account and field != 'account' else None,
        }
    try:
        query = CashFlowQuery(start=period[0], end=period[1], account_id=account)
    except ValidationError:
        return {'answer': _COPY['period'][lang], 'status': 'clarification'}, {
            'tool': tool, 'field': 'period', 'lang': lang, 'comparison': comparison,
            'account_id': str(account) if account else None,
        }

    def read(state):
        query = state['query']
        try:
            report = summarize_financial_intelligence(session, str(owner), query)
            if not isinstance(report, IntelligenceReport):
                raise ServiceUnavailable()
            report = IntelligenceReport.model_validate(report.model_dump())
            scope = 'single_account' if query.account_id else 'all_owned'
            if report.account_scope != scope or report.period != (query.start, query.end) or report.rules_version != '1.0.0':
                raise ServiceUnavailable()
            answer, status, items = _projection(report, state['tool'], lang, state['comparison'])
            return {'result': {'answer': answer, 'status': status, 'items': items, 'period': [
                query.start.isoformat(), query.end.isoformat()], 'scope': scope, 'currency': 'EGP',
                'timezone': 'Africa/Cairo', 'rules_version': report.rules_version,
                'language': 'ar' if lang else 'en'}}
        except (TimeoutError, ServiceUnavailable, ValidationError):
            return {'result': {'answer': _COPY['unavailable'][lang], 'status': 'unavailable'}}

    graph = StateGraph(AdvisorState)
    graph.add_node('read_financial_insights', read)
    graph.add_edge(START, 'read_financial_insights')
    graph.add_edge('read_financial_insights', END)
    outcome = graph.compile().invoke({'query': query, 'tool': tool, 'comparison': comparison})['result']
    return outcome, None
