"""Loan advisor form and comparison, using the existing API and OTP gate."""
import streamlit as st

KINDS = {'car': 'سيارة', 'personal': 'شخصي', 'home': 'عقاري', 'education': 'تعليم', 'business': 'مشروع'}
PRIORITIES = {'lowest_total': 'أقل إجمالي سداد شامل الرسوم', 'lowest_monthly': 'أقل قسط شهري'}
PROFILE_LABELS = {'monthly_income': 'الدخل الشهري', 'existing_installments': 'الأقساط الشهرية الحالية',
                  'living_expenses': 'مصاريف المعيشة الشهرية', 'emergency_buffer': 'احتياطي الطوارئ الشهري'}


def comparison(data, submit_action, key):
    st.caption('٣ بنوك تجريبية · فوائد سنوية على الرصيد المتناقص · الرسوم تُدفع مقدمًا · لا يشمل التأمين أو الضرائب')
    st.caption('الدخل والالتزامات مدخلة من المستخدم وغير موثقة. الأهلية مبدئية وليست موافقة أو صرفًا للأموال.')
    rows = [{'البنك': o['bank'], 'العرض': o['policy_id'], 'الفائدة السنوية %': float(o['annual_rate']) * 100,
             'القسط الشهري': o['monthly_payment'], 'إجمالي الفائدة': o['total_interest'],
             'الرسوم المقدمة': o['upfront_fee'], 'إجمالي السداد': o['total_repayment'],
             'مطابق مبدئيًا': 'نعم' if o['eligible'] else 'لا', 'أسباب الاستبعاد': '؛ '.join(o['reasons'])}
            for o in data['offers']]
    st.dataframe(rows, hide_index=True, use_container_width=True)
    rec = data.get('recommendation')
    if rec:
        st.success(f"الترشيح: {rec['bank']} — {PRIORITIES[data['priority']]}")
        cols = st.columns(3)
        for column, label, field in zip(cols, ['القسط الشهري', 'الرسوم المقدمة', 'إجمالي السداد'],
                                        ['monthly_payment', 'upfront_fee', 'total_repayment']):
            column.metric(label, f"{float(rec[field]):,.2f} EGP")
        eligible = {o['policy_id']: o for o in data['offers'] if o['eligible']}
        options = [rec['policy_id']] + [identifier for identifier in eligible if identifier != rec['policy_id']]
        selected = st.selectbox('اختار العرض للتقديم', options, format_func=lambda identifier: eligible[identifier]['bank'] + ' · ' + identifier,
                                key='loan_offer_' + key)
        st.caption('المقارنة صالحة ١٥ دقيقة. اختيار العرض يفتح مراجعة التفاصيل؛ إنشاء الطلب يتطلب تأكيد OTP.')
        if st.button('مراجعة العرض وتأكيده بالـOTP', key='loan_apply_' + key, type='primary', disabled=bool(st.session_state.get('pending'))):
            submit_action('create_loan_request', {'quote_id': data['quote_id'], 'quote_version': data['quote_version'],
                                                 'offer_id': selected}, 'اختيار عرض قرض تجريبي')
    else:
        st.warning('لا يوجد عرض مطابق. عدّل المبلغ أو المدة أو راجع بياناتك ثم قارن من جديد.')
    with st.expander('مسار المقارنة ومصادر السياسات التجريبية'):
        st.write(' ← '.join(data['trace']))
        st.caption('استرجاع TF-IDF بعد تصفية نوع القرض؛ القواعد والحسابات تنفذ بالكود.')
        for source in data['citations']:
            st.write(source['source'])
            st.write(source['excerpt'])


def advisor_form(submit_action):
    st.info('قارن ١٥ منتجًا عبر Bank A وBank B وBank C. جميع البنوك والأسعار في هذه المقارنة افتراضية للتعليم.')
    with st.form('loan_advisor'):
        kind = st.selectbox('نوع القرض', list(KINDS), format_func=KINDS.get)
        amount = st.number_input('مبلغ القرض · EGP', min_value=1.0, max_value=1500000.0, value=200000.0)
        months = st.number_input('مدة القرض بالشهور', min_value=1, max_value=360, value=60)
        priority = st.selectbox('الأولوية', list(PRIORITIES), format_func=PRIORITIES.get)
        st.caption('أدخل بياناتك المالية للمحاكاة؛ لا تُعتبر هذه البيانات إثبات دخل.')
        profile = {field: st.number_input(label + ' · EGP', min_value=0.0, max_value=100000000.0, value=0.0, key='loan_' + field)
                   for field, label in PROFILE_LABELS.items()}
        compare = st.form_submit_button('قارن العروض', type='primary', disabled=bool(st.session_state.get('pending')))
    if compare:
        submit_action('compare_loan_offers', {'loan_type': kind, 'amount': f'{amount:.2f}', 'months': months,
                                            'priority': priority, **{k: f'{v:.2f}' for k, v in profile.items()}}, 'قارن عروض القروض التجريبية')
