"""Customer cash movements. All financial values come from the read-only API."""
from datetime import datetime, timedelta
from hashlib import sha256
from html import escape
import re
from zoneinfo import ZoneInfo

from client import APIError

PAGE = 'حركة الأموال'

COPY = {
    'title': ('Cash movements', PAGE),
    'intro': ('Demo accounts · Egyptian pounds · Cairo dates', 'حسابات المحاكاة · الجنيه المصري · تواريخ القاهرة'),
    'language': ('Language / اللغة', 'اللغة / Language'),
    'account': ('Account scope', 'نطاق الحساب'),
    'all': ('All your accounts', 'كل حساباتك'),
    'no_accounts': ('Individual accounts are available when a current statement is already loaded.',
                    'يمكن اختيار حساب منفرد عند توفر كشف حساب حالي.'),
    'start': ('Start date (included)', 'تاريخ البداية (مشمول)'),
    'end': ('End date (excluded)', 'تاريخ النهاية (غير مشمول)'),
    'submit': ('Load movements', 'عرض الحركات'),
    'loading': ('Loading cash movements…', 'جارٍ تحميل حركة الأموال…'),
    'prompt': ('Select a period and load movements.', 'اختر الفترة ثم اعرض الحركات.'),
    'empty': ('No movements in this period', 'لا توجد حركات في هذه الفترة'),
    'zero': ('Net cash flow is zero for this period.', 'صافي التدفق النقدي صفر في هذه الفترة.'),
    'invalid': ('The service returned an invalid response.', 'أعادت الخدمة استجابة غير صالحة.'),
    'unavailable': ('Cash movements are unavailable. Try loading again later.',
                    'حركة الأموال غير متاحة. حاول التحميل مرة أخرى لاحقًا.'),
    'denied': ('Access denied. Check your account access and identity verification.',
               'تعذر الوصول. راجع صلاحية الحساب والتحقق من الهوية.'),
    'missing': ('Account unavailable. Choose an account scope and try again.',
                'الحساب غير متاح. اختر نطاق الحساب وحاول مرة أخرى.'),
    'input': ('Check the selected account and make sure the end date follows the start date.',
              'راجع الحساب المحدد وتأكد من أن تاريخ النهاية يلي تاريخ البداية.'),
    'rate': ('Too many requests. Wait briefly before loading again.', 'طلبات كثيرة. انتظر قليلًا قبل التحميل مجددًا.'),
    'auth': ('Session expired. Sign in to continue.', 'الجلسة انتهت. سجّل الدخول للمتابعة.'),
    'inflows': ('External inflows', 'الوارد الخارجي'),
    'outflows': ('External outflows', 'الصادر الخارجي'),
    'net_cash_flow': ('Net cash flow', 'صافي التدفق النقدي'),
    'internal_transfers': ('Transfers between your accounts', 'التحويلات بين حساباتك'),
    'verified_treasury_deposits': ('Verified treasury deposits', 'إيداعات الخزينة الموثقة'),
    'unknown_movements': ('Unknown movement', 'حركة غير معروفة'),
    'unknown_spending_purpose': ('Unknown purpose', 'غرض غير معروف'),
    'included': ('Treasury deposits are included in inflows. Unknown amounts are already included in their directions and can overlap.',
                 'إيداعات الخزينة ضمن الوارد. المبالغ غير المعروفة مشمولة في اتجاهاتها وقد تتداخل.'),
    'breakdown': ('Movement classification', 'تصنيف الحركات'),
    'coverage': ('Classified movements', 'الحركات المصنفة'),
    'count': ('Count', 'العدد'),
    'amount': ('Amount', 'المبلغ'),
    'direction': ('Direction', 'الاتجاه'),
    'purpose': ('Purpose', 'الغرض'),
    'verification': ('Verification', 'التوثيق'),
    'verified': ('Verified', 'موثق'),
    'unknown': ('Unknown', 'غير معروف'),
    'NOT_APPLICABLE': ('Not applicable', 'غير منطبق'),
    'VERIFIED_REFUND': ('Verified refund', 'استرداد موثق'),
    'VERIFIED_REVERSAL': ('Verified reversal', 'عكس قيد موثق'),
    'FOOD_GROCERIES': ('Food and groceries', 'الأغذية والبقالة'),
    'TRANSPORTATION': ('Transportation', 'المواصلات'),
    'SHOPPING': ('Shopping', 'التسوق'),
    'BILLS_UTILITIES': ('Bills and utilities', 'الفواتير والمرافق'),
    'HEALTHCARE': ('Healthcare', 'الرعاية الصحية'),
    'ENTERTAINMENT': ('Entertainment', 'الترفيه'),
    'OTHER': ('Other', 'أخرى'),
}

DIRECTIONS = {
    'external_inflow': 'inflows', 'external_outflow': 'outflows', 'owner_internal': 'internal_transfers',
}
MOVEMENTS = {
    'EXTERNAL_INFLOW': 'inflows', 'EXTERNAL_OUTFLOW': 'outflows', 'INTERNAL_TRANSFER': 'internal_transfers',
    'VERIFIED_TREASURY_DEPOSIT': 'verified_treasury_deposits', 'UNKNOWN_MOVEMENT': 'unknown_movements',
}
ERRORS = {403: 'denied', 404: 'missing', 422: 'input', 429: 'rate'}

STYLE = """
<style>
.st-key-fa02_panel_en, .st-key-fa02_panel_en [data-testid="stAlert"] {direction:ltr;text-align:start;}
.st-key-fa02_panel_ar, .st-key-fa02_panel_ar [data-testid="stAlert"] {direction:rtl;text-align:start;}
.st-key-fa02_panel_en input, .st-key-fa02_panel_ar input {direction:ltr;text-align:left;}
.fa02-results {color:#173b46;}
.fa02-results .fa02-totals {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.85rem;margin:1rem 0;}
.fa02-results .fa02-card {background:white;border:1px solid #dce4e7;border-radius:16px;padding:1rem;}
.fa02-results .fa02-net {background:#173b46;color:#fff;}
.fa02-results dt {font-weight:bold;}
.fa02-results dd {margin:0;overflow-wrap:anywhere;}
.fa02-results .fa02-card dd {font-size:1.35rem;font-weight:bold;margin-top:.35rem;}
.fa02-results .fa02-details {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,16rem),1fr));gap:.65rem;}
.fa02-results .fa02-table {overflow-x:auto;max-width:100%;}
.fa02-results .fa02-table:focus-visible {outline:2px solid #0e514b;outline-offset:-2px;}
.fa02-results table {width:100%;background:white;}
.fa02-results th, .fa02-results td {text-align:start;}
</style>
"""


def session_binding(state):
    """Identify the UI's authenticated context without storing another copy of the token."""
    token = state.get('token') or ''
    return (sha256(token.encode()).hexdigest(), state.get('username'),
            tuple(sorted(state.get('roles', ()))), bool(state.get('kyc_pending')))


def sync_session(state):
    binding = session_binding(state)
    if state.get('fa02_binding') != binding:
        for key in list(state):
            if key.startswith(('fa02_', 'fa03_')):
                del state[key]
        state['fa02_binding'] = binding


def _accounts(state):
    if state.get('fa02_statement_binding') != state['fa02_binding']:
        return []
    return list(dict.fromkeys(
        number for row in state.get('statement', {}).get('accounts', [])
        if isinstance(number := row.get('account_number'), str) and re.fullmatch(r'[0-9]{12}', number)
    ))


def _amount(value):
    return f'<bdi dir="ltr">{value:,.2f} EGP</bdi>'


def _result_html(data, account, language, labels):
    direction = 'rtl' if language == 'ar' else 'ltr'
    scope = f'<bdi dir="ltr">{escape(account)}</bdi>' if account else labels['all']
    period = f'<bdi dir="ltr">[{escape(data["start"])}, {escape(data["end"])})</bdi>'
    context = f'<p>{scope} · {period} · <bdi dir="ltr">Africa/Cairo</bdi></p>'
    section = f'<section class="fa02-results" lang="{language}" dir="{direction}">'
    if data['availability'] == 'no_transactions':
        return f'{section}{context}</section>'

    def entry(key, count=None):
        count_text = f' <small>({labels["count"]} <bdi>{count}</bdi>)</small>' if count is not None else ''
        return f'<dt>{labels[key]}{count_text}</dt><dd>{_amount(data[key])}</dd>'

    cards = ''.join(
        f'<div class="fa02-card{css}">{entry(key, count)}</div>'
        for key, count, css in (
            ('inflows', data['inflow_count'], ''), ('outflows', data['outflow_count'], ''),
            ('net_cash_flow', None, ' fa02-net'),
        )
    )
    coverage = data['coverage']
    details = ''.join(
        f'<div>{entry(key, count)}</div>'
        for key, count in (
            ('internal_transfers', data['internal_transfer_count']), ('verified_treasury_deposits', None),
            ('unknown_movements', coverage['unknown_movement_count']),
            ('unknown_spending_purpose', coverage['unknown_purpose_count']),
        )
    )
    headers = ''.join(f'<th scope="col">{labels[key]}</th>' for key in (
        'direction', 'breakdown', 'purpose', 'verification', 'count', 'amount',
    ))
    rows = []
    for bucket in sorted(data['movements'], key=lambda row: (row['direction'], row['rule_id'])):
        movement = bucket['movement_type']
        purpose = bucket['spending_purpose']
        cells = (
            labels[DIRECTIONS[bucket['direction']]], labels[MOVEMENTS.get(movement, movement)],
            labels['unknown_spending_purpose' if purpose == 'UNKNOWN_PURPOSE' else purpose],
            labels[bucket['verification_status']], f'<bdi>{bucket["transaction_count"]}</bdi>',
            _amount(bucket['amount']),
        )
        rows.append('<tr>' + ''.join(f'<td>{cell}</td>' for cell in cells) + '</tr>')

    return (
        f'{section}{context}'
        f'<dl class="fa02-totals">{cards}</dl><dl class="fa02-details">{details}</dl>'
        f'<p>{labels["included"]}</p><h2>{labels["breakdown"]}</h2>'
        f'<p>{labels["coverage"]} <bdi dir="ltr">{coverage["classified_movement_count"]}'
        f' / {coverage["eligible_count"]}</bdi></p>'
        f'<div class="fa02-table" role="region" tabindex="0" aria-label="{labels["breakdown"]}">'
        f'<table><thead><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>'
    )


def render(client, clear_session, *, insights=False):
    import streamlit as st

    state = st.session_state
    prefix = 'fa03' if insights else 'fa02'
    def key(name):
        return f'{prefix}_{name}'

    language = state.get(key('language'), 'ar')
    labels = {key: pair[language == 'ar'] for key, pair in COPY.items()}
    if insights:
        from financial_insights_view import PAGE as INSIGHTS_PAGE, result_html

        labels['title'] = INSIGHTS_PAGE if language == 'ar' else 'Financial insights'
        labels['submit'] = 'عرض الرؤى' if language == 'ar' else 'Load insights'
        st.markdown("""<style>
        .st-key-fa03_panel_en, .st-key-fa03_panel_en [data-testid="stAlert"] {direction:ltr;text-align:start;}
        .st-key-fa03_panel_ar, .st-key-fa03_panel_ar [data-testid="stAlert"] {direction:rtl;text-align:start;}
        .fa03-results {display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,25rem),1fr));}
        .fa03-results > p {grid-column:1/-1;}
        .fa03-card {padding:1rem;border:1px solid #dce4e7;border-radius:16px;background:white;min-width:0;overflow-wrap:anywhere;}
        .fa03-card details {margin-block:.4rem;}
        </style>""", unsafe_allow_html=True)
    st.markdown(STYLE, unsafe_allow_html=True)
    with st.container(key=key(f'panel_{language}')):
        st.title(labels['title'])
        st.caption(labels['intro'])
        st.radio(labels['language'], ['ar', 'en'], format_func={'ar': 'العربية', 'en': 'English'}.__getitem__,
                 key=key('language'), horizontal=True)
        accounts = _accounts(state)
        if state.pop(key('reset_account'), False) or state.get(key('account')) not in [None, *accounts]:
            state.pop(key('account'), None)
        account = st.selectbox(labels['account'], [None, *accounts], key=key('account'),
                               format_func=lambda value: value or labels['all'], disabled=not accounts)
        if not accounts:
            st.caption(labels['no_accounts'])
        if state.get(key('last_account')) != account:
            state.pop(key('result'), None)
            state.pop(key('error'), None)
        state[key('last_account')] = account

        end_default = datetime.now(ZoneInfo('Africa/Cairo')).date().replace(day=1)
        start_default = (end_default - timedelta(days=1)).replace(day=1)
        with st.form(key('filters')):
            start = st.date_input(labels['start'], start_default, key=key('start'), format='YYYY-MM-DD')
            end = st.date_input(labels['end'], end_default, key=key('end'), format='YYYY-MM-DD')
            submitted = st.form_submit_button(labels['submit'], type='primary')
        output = st.empty()
        if submitted:
            output.empty()
            state.pop(key('result'), None)
            state.pop(key('error'), None)
            if not start or not end or start >= end:
                state[key('error')] = 'input'
            else:
                try:
                    with st.spinner(labels['loading']):
                        fetch = client.financial_insights if insights else client.cash_movements
                        state[key('result')] = fetch(start, end, account_id=account)
                except APIError as error:
                    if error.status == 401:
                        clear_session(labels['auth'])
                        st.rerun()
                    state[key('error')] = ('invalid' if error.code == 'invalid_cash_movements_response'
                                           else ERRORS.get(error.status, 'unavailable'))
                    if error.status in (403, 404):
                        state.pop('fa02_statement_binding', None)
                        state.pop('fa02_result' if insights else 'fa03_result', None)
                    if error.status in (403, 404) and account is not None:
                        state[key('reset_account')] = True
                        state[key('last_account')] = None
                        st.rerun()

        with output.container():
            if state.get(key('error')):
                st.error(labels[state[key('error')]])
            elif (data := state.get(key('result'))) and insights:
                st.markdown(result_html(data, account, language), unsafe_allow_html=True)
            elif data:
                if data['availability'] == 'no_transactions':
                    st.info(labels['empty'])
                elif data['net_cash_flow'] == 0:
                    st.info(labels['zero'])
                st.markdown(_result_html(data, account, language, labels), unsafe_allow_html=True)
            else:
                st.info(labels['prompt'])
