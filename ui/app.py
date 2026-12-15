"""SAM-BANK local Streamlit workspace. All authority stays in the existing API."""
import base64
from decimal import Decimal
from html import escape
import json
from pathlib import Path
import sys
import time
from uuid import UUID, uuid4

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
from client import APIError, Client
from loans import comparison, KINDS, PRIORITIES, PROFILE_LABELS
import finance as finance_ui
from i18n import t, language, localized_format
import customer_profile as profile_ui
import commerce as commerce_ui

st.set_page_config(page_title='SAM-BANK | مساحة العميل', page_icon='◈', layout='wide', initial_sidebar_state='collapsed')
st.markdown(t('<style>' + Path(__file__).with_name('style.css').read_text() + '</style>'), unsafe_allow_html=True)
S = st.session_state
_, _lang_col = st.columns([5.2, 1.3])
with _lang_col:
    st.selectbox(t('اللغة / Language'), ['ar','en'],format_func=localized_format(lambda value:'العربية' if value=='ar' else 'English'),key='language')
_is_ar = language() == 'ar'
_dir = 'rtl' if _is_ar else 'ltr'
_align = 'right' if _is_ar else 'left'
_flex_dir = 'row'
_expand_pos = 'right:1rem!important;left:auto!important;' if _is_ar else 'left:1rem!important;right:auto!important;'
st.markdown(f'<style>[data-testid=stAppViewContainer]{{flex-direction:{_flex_dir}!important;}}[data-testid=stMain]{{flex:1 1 auto!important;min-width:0!important;}}[data-testid=stMainBlockContainer],[data-testid=stSidebar],[data-testid=stSidebar] [data-testid=stMarkdownContainer],[data-testid=stChatInput] textarea,[data-testid=stDataFrame],[data-testid=stAlert]{{direction:{_dir};}}[data-testid=stSidebar]:is([aria-expanded=true],[data-collapsed=false]){{width:260px!important;min-width:260px!important;max-width:260px!important;}}[data-testid=stExpandSidebarButton]{{position:fixed!important;top:0.75rem!important;{_expand_pos}z-index:9999!important;}}[data-testid=stTextInput] input,[data-testid=stNumberInput] input,[data-testid=stTextArea] textarea{{text-align:{_align};}}.eyebrow{{direction:ltr;text-align:{_align};}}</style>',unsafe_allow_html=True)

# Anchor the drawer explicitly: reversing the flex row breaks Streamlit's left-collapse offset.
_side = 'right' if _is_ar else 'left'
_other = 'left' if _is_ar else 'right'
st.markdown(f"""<style>
[data-testid=stSidebar] {{position:fixed!important;top:0;bottom:0;{_side}:0!important;{_other}:auto!important;margin:0!important;transform:none!important;z-index:999;}}
[data-testid=stSidebar]:is([aria-expanded=false],[data-collapsed=true]) {{width:0!important;min-width:0!important;max-width:0!important;visibility:hidden!important;overflow:hidden!important;box-shadow:none!important;}}
[data-testid=stSidebar]:is([aria-expanded=true],[data-collapsed=false]) {{visibility:visible!important;width:260px!important;min-width:260px!important;max-width:260px!important;}}
@media(min-width:769px) {{
[data-testid=stAppViewContainer]:has([data-testid=stSidebar]:is([aria-expanded=true],[data-collapsed=false])) [data-testid=stMain] {{margin-{_side}:260px!important;}}
}}
</style>""",unsafe_allow_html=True)

PAGES = ['نظرة عامة', 'المساعد الذكي', 'التحويلات', 'القروض', 'إدارة الحسابات', 'المعرفة والسياسات', 'سجل العمليات', 'المستشار المالي']
LABELS = {'account_id': 'الحساب المصدر', 'beneficiary_id': 'حساب المستفيد', 'amount': 'المبلغ بالجنيه', 'months': 'مدة السداد بالشهور', 'annual_rate': 'الفائدة السنوية %'}
LABELS.update({**PROFILE_LABELS, 'loan_type': 'نوع القرض', 'priority': 'الأولوية', 'quote_id': 'معرّف المقارنة', 'quote_version': 'نسخة المقارنة', 'offer_id': 'العرض المختار'})
LABELS.update(finance_ui.LABELS)
LABELS['promotion_id']='العرض'
TOOLS = {'purchase_offer':'شراء عرض بالقسط', 'execute_transfer': 'تحويل مالي', 'open_account': 'فتح حساب', 'close_account': 'إغلاق حساب', 'create_loan_request': 'طلب قرض'}


def brand():
    st.markdown(t('<div class="brand"><div class="brand-mark">S</div><div><div class="brand-name">SAM-BANK</div><div class="brand-sub">حسابك. بكل وضوح.</div></div></div>'), unsafe_allow_html=True)


def heading(title, subtitle, tag='SAM-BANK'):
    st.markdown(t(f'<div class="eyebrow">{escape(tag)}</div>'), unsafe_allow_html=True)
    st.title(t(title))
    st.caption(t(subtitle))


def clear_session(message=None):
    selected_language=language()
    for key in list(S):
        del S[key]
    S.language=selected_language
    if message:
        S.flash = message


def attempt(fn):
    try:
        return fn()
    except APIError as error:
        if error.status == 401 and S.get('token'):
            clear_session('الجلسة انتهت. سجّل الدخول للمتابعة.')
            st.rerun()
        st.error(t(str(error)))
        return None


def api():
    return Client(S.get('token'))


def login():
    left, right = st.columns([1.15, 1], gap='large')
    with left:
        st.markdown(t('''<div class="login-intro"><span class="pill demo-pill">حسابك يبدأ من هنا</span>
        <div class="eyebrow">WELCOME TO SAM-BANK</div><h1>كل تفاصيل حسابك.<br>في مكان واحد.</h1>
        <p>مساحة واضحة لإدارة حساباتك، مراجعة معاملاتك، وسؤال مساعدك البنكي بالعربي.</p>
        <div class="feature">◈ &nbsp; إجابات من السياسات، ومعاها المصادر</div>
        <div class="feature">↗ &nbsp; تحويلات بخطوة مراجعة وتأكيد</div>
        <div class="feature">▤ &nbsp; كشف حساب جاهز للتحميل</div></div>'''), unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            st.markdown(t('### أهلاً بيك في SAM-BANK'))
            st.caption(t('ادخل إلى مساحتك الشخصية بأمان.'))
            if st.button(t('عندي حساب · تسجيل الدخول' if S.get('signup') else 'جديد هنا؟ إنشاء حساب')):
                S.signup = not S.get('signup', False)
                st.rerun()
            if S.get('signup'):
                signup_form()
                return
            with st.form('login', clear_on_submit=True):
                username = st.text_input(t('اسم المستخدم'), placeholder=t('اسم المستخدم الخاص بك'), max_chars=64)
                password = st.text_input(t('كلمة المرور'), type='password', max_chars=256)
                submit = st.form_submit_button(t('دخول إلى حسابي  ←'), type='primary', use_container_width=True)
            if submit:
                if not username.strip() or not password:
                    st.warning(t('اكتب اسم المستخدم وكلمة المرور.'))
                else:
                    with st.spinner(t('جاري تسجيل الدخول…')):
                        result = attempt(lambda: Client().request('POST', '/api/v1/auth/login', payload={'username': username.strip(), 'password': password}))
                    if result:
                        # Step 1 succeeded: no token yet, only an opaque OTP challenge.
                        S.username = username.strip()
                        S.otp_development = result.get('development_otp', False)
                        S.otp_challenge = result['challenge_id']
                        S.otp_deadline = time.time() + result['expires_in']
                        S.otp_resend_at = time.time() + result['resend_after_seconds']
                        S.pop('otp_error', None)
                        st.rerun()
            st.caption(t('استخدم اسم المستخدم وكلمة المرور المخصصين لحسابك.'))
            if st.button(t('نسيت كلمة المرور؟')):
                S.forgot_password=True; st.rerun()


def otp_screen():
    """Step 2: OTP challenge UI. The full token is stored only after the API verifies the code."""
    development = S.get('otp_development', False)
    delivery = 'اضغط زر OTP لعرض رمز الدخول.' if development else 'أرسلنا رمز التحقق إلى رقم الهاتف المسجّل والموثّق لحسابك.'
    left, right = st.columns([1.15, 1], gap='large')
    with left:
        st.markdown(t(f'''<div class="login-intro"><span class="pill demo-pill">خطوة حماية إضافية</span>
        <div class="eyebrow">TWO-FACTOR AUTHENTICATION</div><h1>رمز واحد فقط.<br>وأنت داخل حسابك.</h1>
        <p>{delivery} الرمز مكوّن من 6 أرقام وصالح لمدة 5 دقائق
        ولا يمكن استخدامه أكثر من مرة.</p>
        <div class="feature">◈ &nbsp; لا يمكن الوصول إلى حسابك قبل التحقق.</div>
        <div class="feature">↗ &nbsp; طلب رمز جديد يُبطل الرمز السابق.</div></div>'''), unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            st.markdown(t('### أدخل رمز التحقق'))
            st.caption(t(delivery))
            remaining = max(0, int(S.get('otp_deadline', 0) - time.time()))
            if remaining <= 0:
                st.warning(t('انتهت صلاحية الرمز. اطلب رمزًا جديدًا أو ارجع إلى تسجيل الدخول.'))
            else:
                st.markdown(t(f'<div class="pill">الوقت المتبقي: {remaining // 60:02d}:{remaining % 60:02d}</div>'),
                            unsafe_allow_html=True)
            if S.get('otp_error'):
                st.error(t(S.pop('otp_error')))
            if development and st.button(t('OTP'), disabled=remaining <= 0, use_container_width=True):
                result = attempt(lambda: Client().request('GET', '/api/v1/auth/dev/otp/' + S.otp_challenge))
                if result:
                    st.code(result['otp'], language=None)
            with st.form('otp_verify', clear_on_submit=True):
                code = st.text_input(t('رمز التحقق · 6 أرقام'), max_chars=6)
                verify = st.form_submit_button(t('تأكيد وتسجيل الدخول  ←'), type='primary', use_container_width=True)
            cooldown = max(0, int(S.get('otp_resend_at', 0) - time.time()))
            if st.button(t('إرسال رمز جديد'), disabled=cooldown > 0, use_container_width=True):
                with st.spinner(t('جاري إرسال رمز جديد…')):
                    try:
                        result = Client().request('POST', '/api/v1/auth/login/otp/resend',
                                                  payload={'challenge_id': S.otp_challenge})
                    except APIError as error:
                        S.otp_error = str(error)
                    else:
                        S.otp_development = result.get('development_otp', False)
                        S.otp_challenge = result['challenge_id']
                        S.otp_deadline = time.time() + result['expires_in']
                        S.otp_resend_at = time.time() + result['resend_after_seconds']
                    st.rerun()
            if cooldown > 0:
                st.caption(t(f'يمكنك طلب رمز جديد بعد {cooldown} ثانية.'))
            if st.button(t('العودة إلى تسجيل الدخول'), use_container_width=True):
                for key in ('otp_challenge', 'otp_deadline', 'otp_resend_at', 'otp_error', 'otp_development'):
                    S.pop(key, None)
                st.rerun()
            if verify:
                if len(code) != 6 or not code.isascii() or not code.isdigit():
                    st.warning(t('اكتب رمز التحقق المكوّن من 6 أرقام.'))
                elif remaining <= 0:
                    st.error(t('انتهت صلاحية الرمز. اطلب رمزًا جديدًا.'))
                else:
                    with st.spinner(t('جاري التحقق…')):
                        try:
                            result = Client().request('POST', '/api/v1/auth/login/otp/verify',
                                                      payload={'challenge_id': S.otp_challenge, 'otp': code})
                        except APIError as error:
                            S.otp_error = str(error)
                            st.rerun()
                    # Claims only customize navigation; API verifies every request independently.
                    claims = json.loads(base64.urlsafe_b64decode(result['access_token'].split('.')[1] + '==='))
                    import onboarding
                    onboarding.reset()
                    S.token = result['access_token']
                    S.roles = claims.get('roles', [])
                    S.expires = time.time() + result['expires_in']
                    S.kyc_pending = result.get('kyc_pending', False)
                    S.page = 'طلبات فتح الحساب' if 'identity_reviewer' in S.roles or 'admin' in S.roles else PAGES[0] if 'customer' in S.roles else 'المعرفة والسياسات'
                    for key in ('otp_challenge', 'otp_deadline', 'otp_resend_at', 'otp_error', 'otp_development'):
                        S.pop(key, None)
                    st.rerun()


def signup_form():
    import onboarding
    onboarding.wizard()
    if st.button(t('العودة إلى تسجيل الدخول'), key='signup_back_login'):
        onboarding.reset()
        S.signup = False
        st.rerun()


def go(page):
    S.page = page


def money(value):
    return f'{Decimal(str(value)):,.2f}'


def snapshot():
    if 'statement' not in S:
        result = attempt(lambda: api().chat('عرض كشف الحساب', tool='get_statement'))
        if result:
            S.statement = result['results'][0]['data']
    return S.get('statement', {'accounts': [], 'transactions': []})


def account_picker(label, key, *, only_open=True):
    accounts = snapshot()['accounts']
    rows = {a.get('account_number', a['id']): a for a in accounts if not only_open or a['status'] == 'open'}
    if not rows:
        st.info(t('لا توجد حسابات متاحة. راجع حالة هويتك أو افتح حسابًا من إدارة الحسابات.'))
        return None
    return st.selectbox(t(label), list(rows), key=key,
        format_func=localized_format(lambda value: f"حساب {value} · {money(rows[value]['balance'])} جنيه"))


def transactions(data):
    rows = data.get('transactions', [])
    if not rows:
        st.info(t('لسه مفيش معاملات في الحساب ده. أي حركة جديدة هتظهر هنا.'))
        return
    directions = {'debit': 'صادر', 'credit': 'وارد', 'internal': 'بين حساباتك'}
    st.dataframe(t([{'التاريخ · UTC': row['created_at'][:19].replace('T', ' '),
                   'نوع الحركة': 'إيداع تجريبي' if row.get('kind') == 'demo_deposit' else directions.get(row['direction'], row['direction']),
                   'المبلغ · EGP': money(row['amount']), 'رقم المعاملة': row.get('reference', 'حدّث البيانات')} for row in rows]),
                 use_container_width=True, hide_index=True)
    st.caption(t('آخر معاملات حسابك.'))


def results_view(response, *, context="result"):
    if response.get('trace'):
        labels = {'security':'التحقق', 'supervisor':'المشرف', 'info':'المعلومات', 'finance':'المستشار المالي', 'loan':'القروض والمعرفة', 'transfer':'التحويل', 'account':'الحسابات', 'confirmation_gate':'بوابة التأكيد', 'final_response':'الإجابة', 'audit_log':'السجل', 'checkpointed_state':'حفظ الحالة'}
        with st.expander(t('كيف عالج المساعد طلبك؟')):
            st.caption(t('فهم الطلب بالموديل المحلي' if response.get('planner') == 'local_llm' else 'فهم طلب التخطيط المالي بالعربي والمصري' if response.get('planner') == 'financial_rules' else 'طلب مباشر من نموذج الخدمة'))
            if response.get('model'): st.caption(t(response['model']))
            st.write(t(' ← '.join(labels.get(node, node) for node in response['trace'])))
            chosen = {'get_statement':'كشف الحساب','get_last_withdrawals':'آخر السحوبات','get_last_deposits':'آخر الإيداعات','analyze_spending':'تحليل الإنفاق','export_statement_pdf':'كشف PDF','search_knowledge_base':'البحث في السياسات','check_eligibility':'سماحيتي بالقرض','calc_installments':'حساب القسط','check_kyc_status':'حالة الهوية','check_closing_conditions':'شروط إغلاق الحساب', **TOOLS, **finance_ui.TOOLS}
            selected = [chosen.get(item['tool'], item['tool']) for item in response.get('results', [])]
            if selected: st.write(t('الخدمات المختارة: ' + '، '.join(selected)))
            st.caption(t('مراحل التنفيذ محفوظة ويمكن مراجعتها من سجل العمليات.'))
    _has_eligibility = any(isinstance(item.get('data'), dict) and 'can_apply' in item['data'] for item in response.get('results', []))
    if response.get('answer') and not _has_eligibility:
        st.markdown(t(response['answer']))
    for item in response.get('results', []):
        data = item['data']
        if item.get('tool') in finance_ui.TOOLS:
            finance_ui.render(data)
        elif 'offers' in data:
            comparison(data, submit_action, context + '_' + data['quote_version'])
        elif data.get('citations'):
            for index, source in enumerate(data['citations'], 1):
                with st.expander(t(f"المصدر {index} · {source['source']}")):
                    st.write(t(source['excerpt']))
                    if source.get('url'):
                        st.link_button(t('المصدر الرسمي ↗'), source['url'])
                        st.caption(t(str(source.get('locator', '')) + ' · مراجعة: ' + str(source.get('reviewed_at', ''))))
        elif data.get('historical') and 'transactions' in data:
            historical_result(data)
        elif 'accounts' in data:
            for account in data['accounts']:
                st.write(t(f"الحساب {account.get('account_number', account['id'])} — {money(account['balance'])} EGP"))
            transactions(data)
        elif 'can_apply' in data:
            clean_answer = str(data.get('answer') or '').split('محاكاة وفق سياسة')[0].strip().rstrip('.')
            if data.get('decision') == 'needs_data':
                st.warning(t(clean_answer or 'لا توجد بيانات كافية لتقدير سماحيتي بالقرض. حدّث ملفك المالي وأكمل مراجعة الهوية.'))
                if data.get('missing'):
                    missing_labels = {**LABELS, 'birth_date': 'تاريخ الميلاد'}
                    st.caption(t('البيانات الناقصة: ' + '، '.join(missing_labels.get(m, m) for m in data['missing'])))
            elif data.get('can_apply'):
                st.success(t(clean_answer or 'يمكن تقديم طلب؛ الموافقة النهائية تحتاج مراجعة.'))
            else:
                st.warning(t(clean_answer or 'غير مطابق حاليًا لشروط القرض.'))
            if 'max_installment' in data and 'max_affordable_amount' in data:
                a, b = st.columns(2)
                a.metric(t('أقصى قسط شهري تقديري'), money(data['max_installment']) + ' EGP')
                b.metric(t('أقصى مبلغ تمويل تقديري'), money(data['max_affordable_amount']) + ' EGP')
            if data.get('monthly_payment'):
                st.metric(t('القسط الشهري التقديري'), money(data['monthly_payment']) + ' EGP')
            if data.get('checks'):
                st.dataframe(
                    t([{'الحالة': '⏳ بيانات ناقصة' if check.get('ok') is None else ('✅ مطابق' if check['ok'] else '❌ غير مطابق'), 'السبب / الشرط': str(check.get('message', '')), 'المطلوب': {'verified': 'موثقة', 'open account': 'حساب مفتوح', 'none': 'لا يوجد'}.get(str(check.get('required', '')), str(check.get('required', ''))), 'بياناتك': {'verified': 'موثقة', 'unverified': 'غير موثقة', 'open': 'مفتوح', 'none': 'لا يوجد', 'pending': 'قيد المراجعة'}.get(str(check.get('actual', '')), str(check.get('actual', '')))} for check in data['checks']]),
                    hide_index=True,
                    use_container_width=True,
                )
        elif 'monthly_payment' in data:
            st.metric(t('القسط الشهري التقديري'), money(data['monthly_payment']) + ' EGP')
            st.caption(t('تقدير بالسعر المدخل، بدون رسوم أو تأمين. ليس عرضًا ائتمانيًا.'))
        elif 'verified' in data:
            st.info(t('حالة الهوية في التطبيق: معتمدة' if data['verified'] else 'حالة الهوية: بانتظار المراجعة'))
        elif 'can_close' in data:
            st.info(t('الحساب يستوفي شروط الإغلاق.' if data['can_close'] else 'الحساب لا يستوفي شروط الإغلاق: راجع الرصيد والقروض المعلقة.'))
        elif 'download_url' in data:
            st.info(t('حمّل كشف الحساب من صفحة نظرة عامة.'))


def submit_action(tool, arguments, message):
    if S.get('pending'):
        st.warning(t('راجع العملية المعلقة وأكّدها أو ألغِها الأول.'))
        return
    with st.spinner(t('جاري فحص الطلب…')):
        response = attempt(lambda: api().chat(message, tool=tool, arguments=arguments))
    if response:
        S.last_result = response
        if response.get('status') == 'needs_input':
            S.conversation = response['conversation_id']
            S.missing = response.get('missing', [])
            S.navigate_to = 'المساعد الذكي'
        if response.get('operation'):
            S.pending = response['operation']
            S.pending_conversation = response['conversation_id']
        st.rerun()


def confirmation():
    operation = S.get('pending')
    if not operation:
        return
    with st.container(border=True):
        st.markdown(t('### خطوة أخيرة · راجع وأكّد'))
        st.warning(t('بانتظار موافقتك — لم يتم التنفيذ بعد.'))
        st.write(t('**' + TOOLS.get(operation['tool'], operation['tool']) + '**'))
        for key, value in operation['arguments'].items():
            if key in {'account_id', 'beneficiary_id'}:
                labels = {ref: 'حسابك ' + a.get('account_number', a['id'])
                          for a in S.get('statement',{}).get('accounts', [])
                          for ref in (a['id'], a.get('account_number', a['id']))}
                labels.update({ref:a['label'] for a in S.get('beneficiaries',[])
                               for ref in (a['id'], a.get('account_number', a['id']))})
                value = labels.get(str(value), 'حساب ' + str(value) if len(str(value)) == 12 else 'حساب محفوظ')
            st.write(t(f"**{LABELS.get(key, key)}:** {value}"))
        if operation.get('purchase'):
            offer=operation['purchase']
            st.info(t(f"{offer['title']} — خصم الآن {offer['charge_now']} جنيه للقسط الأول فقط. باقي {offer['remaining']} جنيه على {offer['months']-1} قسطًا."))
        if operation.get('loan_offer'):
            offer = operation['loan_offer']
            st.info(t(f"{offer['bank']} · {offer['policy_id']} — {offer['amount']} جنيه على {offer['months']} شهر"))
            st.write(t(f"القسط: {offer['monthly_payment']} · الرسوم المقدمة: {offer['upfront_fee']} · إجمالي السداد: {offer['total_repayment']} EGP"))
            st.caption(t('التأكيد يرسل الطلب للمراجعة، ولا يعني الموافقة عليه أو صرف التمويل.'))
        st.caption(t('رمز التأكيد صالح لمدة 5 دقائق. الإلغاء لا يغيّر الرصيد.'))
        if st.button(t('عرض رمز التأكيد'), key='show_otp'):
            result = attempt(lambda: api().request('GET', '/api/v1/assistant/demo/otp/' + operation['id']))
            if result:
                S.demo_code = result['otp']
        if S.get('demo_code'):
            st.code(S.demo_code, language=None)
            st.caption(t('رمز داخل التطبيق للاختبار، لا يُرسل برسالة نصية.'))
        with st.form('confirmation_' + operation['id'], clear_on_submit=True):
            code = st.text_input(t('رمز التحقق · 6 أرقام'), max_chars=6)
            approval = st.checkbox(t('راجعت التفاصيل وأوافق على التنفيذ'))
            a, b = st.columns(2)
            confirm = a.form_submit_button(t('تأكيد التنفيذ'), type='primary', use_container_width=True)
            cancel = b.form_submit_button(t('إلغاء العملية'), use_container_width=True)
        if confirm or cancel:
            if confirm and (not approval or len(code) != 6 or not code.isascii() or not code.isdigit()):
                st.error(t('فعّل الموافقة واكتب رمز التحقق المكوّن من 6 أرقام.'))
            else:
                result = attempt(lambda: api().request('POST', '/api/v1/assistant/operations/' + operation['id'] + '/confirm',
                    payload={'approved': bool(confirm), 'otp': code if confirm else ''}))
                if result:
                    status = result['status']
                    if status == 'invalid_otp':
                        st.error(t(f"الكود غير صحيح. باقي {result['attempts_remaining']} محاولة."))
                    else:
                        S.receipt = result
                        for key in ('pending', 'demo_code', 'statement', 'pdf', 'last_result', 'selected_promotion'):
                            S.pop(key, None)
                        if S.get('conversation') == S.get('pending_conversation'):
                            S.pop('conversation', None)
                        st.rerun()
    st.divider()


def identity_status():
    result = attempt(lambda: api().request('GET', '/api/v1/identity/status'))
    if result:
        S.kyc_pending = not result['verified']
        S.identity_status = result
    return result


def review_status_view(status):
    if status.get('verified'):
        st.success(t('حسابك مفعّل. الخدمات المالية متاحة لك.'))
        return
    review = status.get('review')
    if not review:
        st.info(t('حسابك غير مفعّل للخدمات المالية. تواصل مع المسؤول لمراجعة طلب فتح الحساب.'))
    elif review['status'] == 'pending':
        st.info(t('طلبك قيد المراجعة. سيظهر قرار المسؤول هنا؛ لا تحتاج إلى إنشاء حساب جديد.'))
        st.caption(t('رقم الطلب: ' + review['id']))
    elif review['status'] == 'rejected':
        reasons = {'unclear_images':'الصور غير واضحة', 'inconsistent_data':'البيانات تحتاج مراجعة',
                   'expired_card':'البطاقة منتهية الصلاحية', 'expired':'انتهت مهلة الطلب'}
        st.warning(t('يحتاج طلبك إلى إعادة إرسال: ' + reasons.get(review['reason'], 'راجع الصور والبيانات')))


def dashboard():
    state = identity_status()
    if not state:
        return
    if not state['verified']:
        heading('أهلاً، ' + S.username.replace('_', ' '), 'الخدمات المالية متاحة بعد الموافقة على طلب فتح الحساب.')
        review_status_view(state)
        if st.button(t('تحديث حالة الحساب')):
            S.pop('statement', None)
            st.rerun()
        return
    heading('أهلاً، ' + S.username.replace('_', ' '), 'حساباتك، معاملاتك، وخدماتك في مكان واحد.')
    st.markdown(t('<div class="hero"><span class="pill">مساحتك البنكية الذكية</span><h2>ابدأ بسؤال أو اختار خدمة.</h2><p>حوّل إلى مستفيد، راجع آخر معاملاتك، أو اسأل المساعد عن خدماتك. كل خدمة بخطوات واضحة.</p></div>'), unsafe_allow_html=True)
    data = snapshot()
    if 'statement' not in S:
        st.info(t('تعذر تحميل الأرصدة. لن نعرض أرقامًا قبل استلام البيانات من الخدمة.'))
        if st.button(t('إعادة محاولة تحميل البيانات')):
            st.rerun()
        return
    total = sum((Decimal(a['balance']) for a in data['accounts']), Decimal(0))
    a, b, c = st.columns([1.5, 1, 1])
    with a:
        st.markdown(t(f'<div class="balance"><small>إجمالي الرصيد المتاح</small><div class="amount">{money(total)} <span style="font-size:15px">EGP</span></div><small>من {len(data["accounts"])} حساب</small></div>'), unsafe_allow_html=True)
    b.metric(t('الحسابات المفتوحة'), sum(a['status'] == 'open' for a in data['accounts']))
    c.metric(t('المعاملات المعروضة'), len(data['transactions']))
    commerce_ui.render(api,attempt,submit_action,data['accounts'],S.username)
    st.markdown(t('### تحب تبدأ بإيه؟'))
    a, b, c = st.columns(3)
    a.button(t('↗  تحويل جديد'), use_container_width=True, on_click=go, args=(PAGES[2],))
    b.button(t('◈  اسأل المساعد'), use_container_width=True, on_click=go, args=(PAGES[1],))
    c.button(t('▤  استكشف القروض'), use_container_width=True, on_click=go, args=(PAGES[3],))
    st.divider()
    a, b = st.columns([3, 1])
    a.markdown(t('### أحدث المعاملات'))
    if b.button(t('تحديث البيانات'), use_container_width=True):
        S.pop('statement', None)
        S.pop('pdf', None)
        st.rerun()
    transactions(data)
    if st.button(t('تجهيز كشف حساب PDF')):
        content = attempt(lambda: api().request('GET', '/api/v1/assistant/statement.pdf', binary=True))
        if content:
            S.pdf = content
    if S.get('pdf'):
        st.download_button(t('تحميل كشف الحساب'), S.pdf, 'sam-bank-demo-statement.pdf', 'application/pdf')


def chat_page():
    if S.get('policy_question') and not S.get('pending'):
        question = S.pop('policy_question')
        S.pop('conversation', None)
        S.pop('missing', None)
        S.history = []
        send_chat(question, tool='search_knowledge_base')
    profile_ui.form(api,attempt)
    heading('مساعدك البنكي', 'اسأل بالعربي، واحصل على إجابات موثوقة مدعومة بالمصادر والسياسات الرسمية.', 'YOUR BANKING COPILOT')
    if S.get('chat_dataset') == 'berka':
        S.history = []
        S.pop('conversation', None)
        S.pop('missing', None)
    S.chat_dataset = 'demo'
    S.setdefault('history', [])
    from chat_history import history_picker
    saved = history_picker(api, attempt, '/api/v1/assistant/recent-conversations', 'assistant',
                           '/api/v1/assistant/conversations/', disabled=bool(S.get('pending')))
    if saved:
        S.conversation = saved['conversation_id']
        S.history = saved.get('messages') or [{'role': 'assistant', 'response': saved}]
        S.missing = saved.get('missing', [])
        S.pending = saved.get('operation')
        S.pending_conversation = S.conversation
        S.pop('demo_code', None)
        st.rerun()
    a, b = st.columns([4, 1])
    
    if b.button(t('محادثة جديدة'), disabled=bool(S.get('pending'))):
        S.history = []
        S.pop('conversation', None)
        S.pop('missing', None)
        st.rerun()
    if not S.history:
        starters = st.columns(3)
        for column, prompt in zip(starters, ['اعرض كشف حسابي', 'ما الحد اليومي لحساب بداية؟', 'عايز أحوش ٥٠ ألف في ٦ شهور']):
            if column.button(t(prompt), use_container_width=True, disabled=bool(S.get('pending'))):
                send_chat(prompt)
    for history_index, item in enumerate(S.history):
        with st.chat_message(item['role'], avatar='🤖' if item['role'] == 'assistant' else None):
            if item['role'] == 'assistant':
                results_view(item['response'], context='chat_' + str(history_index))
            else:
                st.write(t(item['text']))
    missing = S.get('missing', [])
    if 'beneficiary_id' in missing:
        load_beneficiaries()
    if missing and not S.get('pending'):
        with st.form('missing_details'):
            st.markdown(t('#### كمّل البيانات المطلوبة'))
            values = {}
            for key in missing:
                if key == 'account_id':
                    values[key] = account_picker('اختار حسابك', 'chat_account')
                elif key == 'beneficiary_id':
                    values[key] = beneficiary_picker('المستفيد', 'chat_beneficiary')
                elif key == 'loan_type':
                    values[key] = st.selectbox(t(LABELS[key]), list(KINDS), format_func=localized_format(KINDS.get))
                elif key == 'priority':
                    values[key] = st.selectbox(t(LABELS[key]), list(PRIORITIES), format_func=localized_format(PRIORITIES.get))
                elif key in PROFILE_LABELS:
                    values[key] = str(st.number_input(t(LABELS[key]), min_value=0.0, max_value=100000000.0, value=0.0))
                elif key == 'elapsed_months':
                    values[key] = st.number_input(t(LABELS[key]), min_value=0, max_value=360, value=1)
                elif key in {'goal_amount', 'monthly_expenses', 'income_received', 'saved_so_far'}:
                    values[key] = str(st.number_input(t(LABELS[key]), min_value=0.0, max_value=100000000.0, value=0.0))
                elif key == 'months':
                    values[key] = st.number_input(t(LABELS[key]), min_value=1, max_value=360, value=12)
                else:
                    values[key] = st.text_input(t(LABELS.get(key, key)))
            complete = st.form_submit_button(t('متابعة الطلب'), type='primary')
        if complete:
            send_chat('استكمال البيانات المطلوبة', values)
    message = st.chat_input(t('اكتب سؤالك هنا…'), disabled=bool(S.get('pending')), max_chars=1000)
    if message:
        send_chat(message)


def send_chat(message, arguments=None, tool=None):
    with st.spinner(t('المساعد بيراجع طلبك…')):
        response = attempt(lambda: api().chat(message, tool=tool, arguments=arguments, conversation_id=S.get('conversation')))
    if response:
        S.setdefault('history', []).extend([{'role': 'user', 'text': message}, {'role': 'assistant', 'response': response}])
        S.conversation = response['conversation_id']
        S.missing = response.get('missing', [])
        if response.get('operation'):
            S.pending = response['operation']
            S.pending_conversation = response['conversation_id']
        st.rerun()


def transfer_page():
    heading('حوّل بثقة', 'حدّد الحساب والمستفيد، وبعدها راجع التفاصيل قبل تأكيد OTP.', 'MOVE WITH CONFIDENCE')
    load_beneficiaries()
    st.caption(t('راجع الحساب والمستفيد والمبلغ. لن يتم الخصم قبل تأكيدك.'))
    with st.form('transfer'):
        source = account_picker('من الحساب', 'transfer_source')
        destination = beneficiary_picker('إلى مين؟', 'transfer_beneficiary', exclude=source)
        amount = st.number_input(t('المبلغ · EGP'), min_value=0.01, max_value=50000.0, value=100.0, step=10.0, format='%.2f')
        st.caption(t('الحد اليومي داخل التطبيق: 50,000 جنيه. التحويل بين حسابات التطبيق فقط.'))
        submit = st.form_submit_button(t('مراجعة التحويل  ←'), type='primary', disabled=bool(S.get('pending')) or not source, use_container_width=True)
    if submit:
        if not destination:
            st.error(t('اختار حساب مستفيد متاح.'))
        else:
            submit_action('execute_transfer', {'account_id': source, 'beneficiary_id': destination, 'amount': f'{amount:.2f}'}, 'تجهيز تحويل تجريبي')


def collateral_form():
    labels = {'car': 'سيارة', 'home': 'منزل', 'job': 'وظيفة'}
    documents = {'car': 'ارفع عقد السيارة بصيغة PDF', 'home': 'ارفع عقد المنزل بصيغة PDF',
                 'job': 'ارفع مفردات مرتب بختم النسر بصيغة PDF'}
    kind = st.selectbox(t('ضمان القرض'), list(labels), format_func=lambda value: t(labels[value]),
                        index=None, placeholder=t('اختار نوع الضمان'), key='loan_collateral_kind')
    if kind:
        document = st.file_uploader(t(documents[kind]), type=['pdf'], key='collateral_pdf_' + kind)
        st.caption(t('ملف PDF بحد أقصى 5 ميجابايت. المستند يحتاج مراجعة.'))
        if st.button(t('حفظ مستند الضمان'), key='save_collateral', disabled=document is None):
            if document.size > 5 * 1024 * 1024:
                st.error(t('حجم الملف أكبر من الحد المسموح.'))
            else:
                saved = attempt(lambda: api().request('PUT', '/api/v1/financial-profile/loan-collateral/' + kind,
                    files={'document': (document.name, document.getvalue(), document.type)}))
                if saved:
                    st.success(t('تم حفظ مستند الضمان بحسابك، بانتظار المراجعة.'))


def loans_page():
    heading('سماحيتي بالقرض', 'راجع شروط القرض وسبب مطابقة أو عدم مطابقة كل شرط.', 'LOAN ELIGIBILITY')
    third, second = st.tabs([t('سماحيتي بالقرض'), t('حاسبة مستقلة')])
    with second:
        with st.form('calculator'):
            principal = st.number_input(t('مبلغ التمويل · EGP'), min_value=1.0, max_value=1500000.0, value=50000.0)
            months = st.slider('مدة السداد بالشهور', 1, 360, 24)
            rate = st.number_input(t('الفائدة السنوية المفترضة %'), min_value=0.0, max_value=100.0, value=15.0)
            calculate = st.form_submit_button(t('احسب القسط'), type='primary', disabled=bool(S.get('pending')))
        if calculate:
            submit_action('calc_installments', {'amount': f'{principal:.2f}', 'months': months, 'annual_rate': str(rate)}, 'حساب القسط')
    with third:
        st.info(t('تقدير سماحيتي بالقرض يعتمد تلقائيًا على المعاملات المصنفة والقروض المسجلة وتاريخ الميلاد المراجع في الهوية.'))
        collateral_form()
       
        with st.form('loan_allowance_form'):
            c1, c2 = st.columns(2)
            e_amount = c1.number_input(t('المبلغ المطلوب · EGP'), min_value=10000.0, max_value=1500000.0, value=20000.0, step=1000.0, key='allowance_amount')
            e_months = c2.number_input(t('مدة السداد بالشهور'), min_value=1, max_value=360, value=12, key='allowance_months')
            check = st.form_submit_button(t('سماحيتي بالقرض'), type='primary', disabled=bool(S.get('pending')))
        if check:
            with st.spinner(t('جاري فحص الطلب…')):
                response = attempt(lambda: api().chat('سماحيتي بالقرض', tool='check_eligibility', arguments={'amount': f'{e_amount:.2f}', 'months': int(e_months)}))
            if response:
                if response.get('status') == 'needs_input':
                    S.conversation = response['conversation_id']
                    S.missing = response.get('missing', [])
                    S.navigate_to = 'المساعد الذكي'
                    st.rerun()
                S.loan_allowance_result = response
        if any('offers' in item.get('data', {}) for item in S.get('loan_allowance_result', {}).get('results', [])):
            S.pop('loan_allowance_result', None)
        if S.get('loan_allowance_result'):
            with st.container(border=True):
                results_view(S.loan_allowance_result, context='loan_allowance')


def accounts_page():
    heading('حساباتك تحت إيدك', 'تفاصيل واضحة لكل حساب، وفتح أو إغلاق بخطوة تأكيد.')
    for account in snapshot()['accounts']:
        with st.container(border=True):
            a, b = st.columns([2, 1])
            a.write(t('**حساب بالجنيه المصري** · ' + ('مفتوح' if account['status'] == 'open' else 'مغلق')))
            a.caption(t('رقم الحساب: ' + account.get('account_number', account['id'])))
            b.metric(t('الرصيد'), money(account['balance']) + ' EGP')
    a, b = st.columns(2)
    with a:
        st.markdown(t('### حساب جديد'))
        st.caption(t('يبدأ برصيد صفر. حد أقصى 5 حسابات مفتوحة.'))
        if st.button(t('طلب فتح حساب'), disabled=bool(S.get('pending')), type='primary'):
            submit_action('open_account', {}, 'فتح حساب تجريبي')
    with b:
        st.markdown(t('### إغلاق حساب'))
        with st.form('close_account'):
            account = account_picker('اختار الحساب', 'closing_account')
            st.caption(t('يتطلب رصيد صفر وعدم وجود طلب قرض معلّق.'))
            close = st.form_submit_button(t('مراجعة طلب الإغلاق'), disabled=bool(S.get('pending')) or not account)
        if close:
            submit_action('close_account', {'account_id': account}, 'إغلاق حساب تجريبي')


def knowledge_page():
    heading('المعرفة والسياسات', 'إجابات مرتبطة بمصادر مكتبة المشروع، بدون أرقام أو شروط مخترعة.')
    policies = attempt(lambda: api().request('GET', '/api/v1/rag/project-policies'))
    if policies:
        st.caption(policies['notice'])
        for topic in policies['topics']:
            with st.expander(topic['title'], expanded=True):
                st.markdown(topic['content'])
                if st.button(t('اسأل المساعد عن التفاصيل'), key='policy_'+topic['id'],
                             disabled=bool(S.get('pending'))):
                    S.navigate_to = PAGES[1]
                    S.policy_question = topic['question']
                    st.rerun()
    st.caption(t('المراجع الخارجية التالية منفصلة عن قواعد SAM-BANK التجريبية.'))
    with st.expander(t('المنتجات والمصادر الرسمية')):
        if st.button(t('تحميل دليل المصادر')):
            S.cib_catalog = attempt(lambda: api().request('GET', '/api/v1/rag/catalog'))
        for source in (S.get('cib_catalog') or {}).get('documents', {}).values():
            st.link_button(t(source['title']), source['url'])
            st.caption(t(source['locator'] + ' · آخر مراجعة ' + source['reviewed_at']))
    with st.form('knowledge_query'):
        question = st.text_input(t('سؤالك عن سياسات الخدمات'), placeholder=t('ما شروط قفل الحساب؟'), max_chars=1000)
        ask = st.form_submit_button(t('ابحث في السياسات'), type='primary')
    if ask and question.strip():
        with st.spinner(t('جاري البحث في المصادر…')):
            answer = attempt(lambda: api().request('POST', '/api/v1/rag/query', payload={'query': question.strip()}))
        if answer:
            results_view({'answer': answer['answer'], 'results': [{'data': answer}]})
    if 'knowledge_user' in S.roles:
        with st.expander(t('إضافة مستند خاص إلى مكتبتك')):
            with st.form('ingest'):
                source = st.text_input(t('اسم المصدر بالإنجليزية'), placeholder=t('savings-policy'), max_chars=80)
                text = st.text_area('نص المستند', max_chars=8000, height=200)
                save = st.form_submit_button(t('حفظ المستند'))
            if save:
                import re
                if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}', source) or not text.strip():
                    st.error(t('اكتب اسم مصدر صحيح ونص المستند.'))
                else:
                    result = attempt(lambda: api().request('PUT', '/api/v1/rag/documents/' + source, payload={'text': text}))
                    if result:
                        st.success(t('تم حفظ المستند في مكتبتك الخاصة.'))



def historical_result(data):
    st.caption(t(data['notice']))
    a, b, c = st.columns(3)
    a.metric(t('آخر رصيد تاريخي · CZK'), money(data['latest_balance'] or 0))
    b.metric(t('إجمالي الوارد في الفترة · CZK'), money(data['incoming_total']))
    c.metric(t('إجمالي الصادر في الفترة · CZK'), money(data['outgoing_total']))
    st.caption(t('الرصيد بتاريخ ' + str(data['as_of']) + ' · إجماليات الفترة تشمل كل المعاملات المطابقة، وليس الصفحة الحالية فقط. الصادر يشمل التحويلات وليس كله إنفاقًا استهلاكيًا.'))
    if data['monthly']:
        import pandas as pd
        frame = pd.DataFrame([{'الشهر':m['month'], 'وارد':float(m['credit']), 'صادر':float(m['debit'])} for m in data['monthly']]).set_index('الشهر')
        st.bar_chart(frame, color=['#238777', '#d1a35a'])
    st.dataframe(t([{'التاريخ':r['created_at'], 'الحركة':r['operation'], 'الاتجاه':r['direction'], 'المبلغ · CZK':money(r['amount']), 'الرصيد بعدها · CZK':money(r['balance']), 'التصنيف الأصلي':r['category'], 'المعرف':r['id']} for r in data['transactions']]), hide_index=True, use_container_width=True)
    st.caption(t(f"{data['total_transactions']:,} معاملة مطابقة · عرض حتى 100 معاملة ابتداءً من {data['offset'] + 1}"))


def load_beneficiaries():
    if 'beneficiaries' not in S:
        result = attempt(lambda: api().request('GET', '/api/v1/assistant/demo/beneficiaries'))
        if result: S.beneficiaries = result['beneficiaries']


def beneficiary_picker(label, key, exclude=None):
    choices = {r.get('account_number', r['id']):r['label'] for r in S.get('beneficiaries',[])
               if r.get('account_number', r['id']) != exclude}
    if not choices:
        st.caption(t('لا يوجد مستفيد متاح الآن.'))
        return None
    return st.selectbox(t(label), list(choices), format_func=localized_format(choices.get), key=key)


def audit_page():
    heading('سجل العمليات', 'راجع ما طلبته، وما تم تأكيده، والمراحل التي حفظها المساعد.')
    if st.button(t('تحديث السجل'), type='primary'):
        S.pop('audit_events', None)
        S.pop('node_checkpoints', None)
    if 'audit_events' not in S:
        S.audit_events = attempt(lambda: api().request('GET', '/api/v1/assistant/audit'))
    if 'node_checkpoints' not in S:
        S.node_checkpoints = attempt(lambda: api().request('GET', '/api/v1/assistant/checkpoints'))
    events = (S.get('audit_events') or {}).get('events', [])
    snapshots = (S.get('node_checkpoints') or {}).get('checkpoints', [])
    first, second = st.tabs(['العمليات والتأكيدات', 'مراحل المساعد المحفوظة'])
    names = {'confirmation_requested':'بانتظار تأكيدك', 'execution_authorized':'تم قبول التأكيد',
             'completed':'تم تنفيذ العملية', 'cancelled':'ألغيت العملية', 'expired':'انتهت مهلة التأكيد',
             'otp_rejected':'رمز التحقق غير صحيح', 'confirmation_replayed':'عرض نتيجة عملية سابقة دون تكرارها',
             'checkpoint':'تم حفظ الطلب', 'checkpoint_read':'استعادة الطلب', 'graph_completed':'انتهت معالجة الطلب',
             'graph_checkpoint':'حفظ الحالة النهائية', 'node.info':'مراجعة معلومات الحساب', 'node.loan':'مراجعة القروض والمعرفة',
             'node.transfer':'تجهيز التحويل', 'node.account':'مراجعة الحسابات'}
    with first:
        if not events: st.info(t('لسه مفيش عمليات مسجلة. ابدأ بسؤال للمساعد أو تجربة خدمة.'))
        st.dataframe(t([{'الوقت · UTC':e['created_at'][:19].replace('T',' '), 'الحدث': names.get(e['event'], 'قراءة بيانات: ' + e['event'].removeprefix('tool.')), 'الطلب':e['conversation_id'][-8:]} for e in events]), hide_index=True, use_container_width=True)
        st.caption(t('آخر 50 حدث خاص بحساب دخولك. تجهيز طلب أو حفظ مرحلة لا يعني تنفيذ تحويل.'))
    with second:
        st.info(t('هنا تتابع مراحل معالجة طلبك. حفظ مرحلة لا يعني تنفيذ عملية مالية.'))
        nodes={'input':'بداية الطلب','security':'التحقق من الطلب','supervisor':'فهم الطلب واختيار الأدوات','info':'معلومات الحساب',
               'loan':'القروض والمعرفة','transfer':'تجهيز التحويل','account':'إدارة الحساب','confirmation_gate':'بوابة التأكيد',
               'final_response':'تجهيز الرد','audit_log':'تسجيل الحدث','checkpointed_state':'اكتمال حفظ الحالة'}
        st.dataframe(t([{'الوقت · UTC':r['created_at'][:19].replace('T',' '),'المرحلة':nodes.get(r['node'],r['node']),
                       'الخطوة':r['step'],'طريقة الفهم':'الموديل المحلي' if r.get('planner')=='local_llm' else 'نموذج الخدمة' if r.get('planner') else '—',
                       'الطلب':r['conversation_id'][-8:]} for r in snapshots]),hide_index=True,use_container_width=True)
        st.caption(t('آخر 100 checkpoint. لا يتم عرض نص المحادثة أو رموز التحقق هنا.'))


if S.get('token') and time.time() >= S.get('expires', 0):
    clear_session('انتهت الجلسة. سجّل الدخول مرة تانية.')
if S.get('flash'):
    st.info(t(S.pop('flash')))
if not S.get('token'):
    if S.get('forgot_password'):
        import recovery
        recovery.page()
    elif S.get('otp_challenge'):
        otp_screen()
    elif S.get('signup'):
        signup_form()
    else:
        login()
else:
    import onboarding
    if 'applicant' in S.roles:
        onboarding.wizard(authenticated=True)
        if st.button(t('تسجيل الخروج'), key='applicant_logout'):
            attempt(lambda: api().request('POST', '/api/v1/auth/logout'))
            clear_session('تم تسجيل الخروج.'); st.rerun()
        st.stop()
    with st.sidebar:
        brand()
        st.caption(t('خدماتك'))
        pages = PAGES if 'customer' in S.roles else ['المعرفة والسياسات']
        if 'identity_reviewer' in S.roles or 'admin' in S.roles:
            pages = ['إدارة العملاء', 'طلبات فتح الحساب'] + pages
        if 'demo_treasurer' in S.roles or 'admin' in S.roles:
            pages = ['إيداع تجريبي'] + pages
        if S.get('navigate_to'):
            S.page = S.pop('navigate_to')
        if S.get('page') not in pages:
            S.page = pages[0]
        st.radio(t('التنقل'), pages, key='page', label_visibility='collapsed', format_func=t)
        st.divider()
        st.write(t('مرحبًا، **' + S.username + '**'))
        st.caption(t('جلسة شخصية آمنة'))
        with st.expander(t('استكمال طلب سابق')):
            if st.button(t('اعرض آخر طلباتي')):
                result = attempt(lambda: api().request('GET', '/api/v1/assistant/recent-conversations'))
                if result: S.recent_conversations = result['conversations']
            recent = [r for r in S.get('recent_conversations', []) if r.get('dataset', 'demo') != 'berka']
            if recent:
                labels = {'completed':'مكتمل', 'needs_input':'بيانات ناقصة', 'awaiting_confirmation':'ينتظر تأكيدك', 'cancelled':'ملغي', 'expired':'انتهت صلاحيته'}
                selected = st.selectbox(t('اختار الطلب'), range(len(recent)), format_func=localized_format(lambda i: recent[i]['updated_at'][:16].replace('T',' ') + ' · ' + labels.get(recent[i]['status'], 'طلب سابق')))
                if st.button(t('استكمل الطلب')):
                    conversation = recent[selected]['id']
                    result = attempt(lambda: api().request('GET', '/api/v1/assistant/conversations/' + conversation))
                    if result:
                        S.conversation = conversation
                        S.history = result.get('messages') or [{'role': 'assistant', 'response': result}]
                        S.missing = result.get('missing', [])
                        S.pending = result.get('operation')
                        S.pending_conversation = conversation
                        S.chat_dataset = result.get('dataset', 'demo')
                        S['chat_source'] = 'عينة Berka التاريخية · CZK' if S.chat_dataset == 'berka' else 'حسابات المحاكاة · EGP'
                        S.navigate_to = PAGES[1]
                        S.pop('demo_code', None)
                        st.rerun()
        if st.button(t('تسجيل الخروج'), use_container_width=True):
            try:
                api().request('POST', '/api/v1/auth/logout', payload={})
                message = 'تم تسجيل الخروج.'
            except APIError:
                message = 'تم مسح الجلسة من الواجهة، لكن تعذر تأكيد إلغاء التوكن على الخدمة.'
            clear_session(message)
            st.rerun()
    confirmation()
    if S.get('receipt'):
        receipt = S.receipt
        status = receipt['status']
        text = {'completed': 'تم تنفيذ العملية بنجاح.', 'cancelled': 'تم إلغاء العملية بدون تنفيذ.',
                'expired': 'انتهت صلاحية الطلب. ابدأ طلبًا جديدًا.', 'locked': 'تم إيقاف الطلب بعد محاولات تحقق غير صحيحة.'}.get(status, status)
        if status == 'completed':
            st.success(t(text))
        else:
            st.info(t(text))
        if receipt.get('result', {}).get('charged'):
            result=receipt['result']
            st.info(t(f"تم شراء {result['title']}. خُصم {result['charged']} جنيه للقسط الأول، والمتبقي {result['remaining']} جنيه على {result['months_remaining']} قسطًا."))
        if receipt.get('result'):
            st.caption(t('الرقم المرجعي: ' + receipt['result'].get('reference', receipt['result'].get('account_number', 'راجع سجل العمليات')) + (' · طلب قرض قيد المراجعة' if receipt['result'].get('status') == 'pending_review' else '')))
        if st.button(t('إخفاء الإشعار')):
            S.pop('receipt', None)
            st.rerun()
    handlers = dict(zip(PAGES, [dashboard, chat_page, transfer_page, loans_page, accounts_page, knowledge_page, audit_page, lambda: finance_ui.page(api, attempt, results_view)]))
    import customers
    handlers['إدارة العملاء'] = lambda: customers.page(api())
    handlers['طلبات فتح الحساب'] = lambda: onboarding.staff_reviews(api())
    handlers['إيداع تجريبي'] = lambda: onboarding.deposits(api())
    if 'customer' in S.roles and S.page in [PAGES[2], PAGES[3], PAGES[4]]:
        state = identity_status()
        if state and state['verified']:
            handlers[S.page]()
        elif state:
            review_status_view(state)
            st.caption(t('تابع طلب فتح الحساب مع المسؤول. الخدمات متاحة بعد الموافقة.'))
    else:
        handlers[S.page]()
    if S.get('last_result') and not S.get('pending'):
        with st.container(border=True):
            results_view(S.last_result)
            if st.button(t('إخفاء النتيجة')):
                S.pop('last_result', None)
                st.rerun()
