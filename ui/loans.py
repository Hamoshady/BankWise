from i18n import t, localized_format
"""Loan advisor form and comparison, using the existing API and OTP gate."""
import streamlit as st

KINDS = {'car': 'سيارة', 'personal': 'شخصي', 'home': 'عقاري', 'education': 'تعليم', 'business': 'مشروع'}
PRIORITIES = {'lowest_total': 'أقل إجمالي سداد شامل الرسوم', 'lowest_monthly': 'أقل قسط شهري'}
PROFILE_LABELS = {'monthly_income': 'الدخل الشهري', 'existing_installments': 'الأقساط الشهرية الحالية',
                  'living_expenses': 'مصاريف المعيشة الشهرية', 'emergency_buffer': 'احتياطي الطوارئ الشهري'}


def comparison(data, submit_action, key):
    st.caption(t('فوائد سنوية على الرصيد المتناقص · الرسوم تُدفع مقدمًا · لا يشمل التأمين أو الضرائب'))
    if data.get('database_bound'):
        snapshot=data['customer_snapshot']
        st.caption(t('التقييم باستخدام بيانات حسابك المحفوظة.'))
        cols=st.columns(3)
        cols[0].metric(t('الدخل الشهري'),snapshot['monthly_income']+' EGP')
        cols[1].metric(t('الرصيد المتاح'),snapshot['available_balance']+' EGP')
        cols[2].metric(t('السن'),str(snapshot['age']))
    else:
        st.caption(t('الدخل والالتزامات مدخلة من المستخدم وغير موثقة. الأهلية مبدئية وليست موافقة أو صرفًا للأموال.'))
    rows = [{'البنك': o['bank'], 'العرض': o['policy_id'], 'الفائدة السنوية %': float(o['annual_rate']) * 100,
             'القسط الشهري': o['monthly_payment'], 'إجمالي الفائدة': o['total_interest'],
             'الرسوم المقدمة': o['upfront_fee'], 'إجمالي السداد': o['total_repayment'],
             'مطابق مبدئيًا': 'نعم' if o['eligible'] else 'لا', 'سبب القبول المبدئي / الرفض': '؛ '.join(o['reasons']) if not o['eligible'] else 'الدخل والمبلغ والمدة والقسط ضمن الشروط' + ('؛ السن والحساب والرصيد المتاح مطابقون' if data.get('database_bound') else ''),
             'حدود المبلغ': f"{o['min_amount']} – {o['max_amount']}", 'حدود الشهور': f"{o['min_months']} – {o['max_months']}"}
            for o in data['offers']]
    st.dataframe(t(rows), hide_index=True, use_container_width=True)
    rec = data.get('recommendation')
    if rec:
        st.success(t(f"الترشيح: {rec['bank']} — {PRIORITIES[data['priority']]}"))
        cols = st.columns(3)
        for column, label, field in zip(cols, ['القسط الشهري', 'الرسوم المقدمة', 'إجمالي السداد'],
                                        ['monthly_payment', 'upfront_fee', 'total_repayment']):
            column.metric(t(label), f"{float(rec[field]):,.2f} EGP")
        eligible = {o['policy_id']: o for o in data['offers'] if o['eligible']}
        options = [rec['policy_id']] + [identifier for identifier in eligible if identifier != rec['policy_id']]
        selected = st.selectbox(t('اختار العرض للتقديم'), options, format_func=localized_format(lambda identifier: eligible[identifier]['bank'] + ' · ' + identifier),
                                key='loan_offer_' + key)
        st.caption(t('المقارنة صالحة ١٥ دقيقة. اختيار العرض يفتح مراجعة التفاصيل؛ إنشاء الطلب يتطلب تأكيد OTP.'))
        if st.button(t('مراجعة العرض وتأكيده بالـOTP'), key='loan_apply_' + key, type='primary', disabled=bool(st.session_state.get('pending'))):
            submit_action('create_loan_request', {'quote_id': data['quote_id'], 'quote_version': data['quote_version'],
                                                 'offer_id': selected}, 'اختيار عرض قرض تجريبي')
    else:
        st.warning(t('لا يوجد عرض مطابق. عدّل المبلغ أو المدة أو راجع بياناتك ثم قارن من جديد.'))
    with st.expander(t('مسار المقارنة ومصادر السياسات التجريبية')):
        st.write(t(' ← '.join(data['trace'])))
        st.caption(t('استرجاع TF-IDF بعد تصفية نوع القرض؛ القواعد والحسابات تنفذ بالكود.'))
        for source in data['citations']:
            st.write(t(source['source']))
            st.write(t(source['excerpt']))


def advisor_form(submit_action):
    with st.form('loan_advisor'):
        kind = st.selectbox(t('نوع القرض'), list(KINDS), format_func=localized_format(KINDS.get))
        amount = st.number_input(t('مبلغ القرض · EGP'), min_value=1.0, max_value=1500000.0, value=200000.0)
        months = st.number_input(t('مدة القرض بالشهور'), min_value=1, max_value=360, value=60)
        priority = st.selectbox(t('الأولوية'), list(PRIORITIES), format_func=localized_format(PRIORITIES.get))
        compare = st.form_submit_button(t('قارن العروض'), type='primary', disabled=bool(st.session_state.get('pending')))
    if compare:
        submit_action('check_eligibility', {'loan_type': kind, 'amount': f'{amount:.2f}', 'months': months,
                                            'priority': priority}, 'قارن عروض القروض التجريبية')
