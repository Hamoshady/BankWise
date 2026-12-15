from i18n import t, localized_format
"""Planning controls share the assistant API and its owner-scoped conversations."""
import streamlit as st

CATEGORIES = {'purchases': 'مشتريات', 'dining': 'خروجات ومطاعم', 'bills': 'فواتير',
              'installments': 'أقساط', 'rent': 'إيجار', 'essentials': 'احتياجات أساسية', 'other': 'أخرى'}
LABELS = {'goal_amount': 'هدف الادخار بالجنيه', 'monthly_expenses': 'إجمالي المصروفات الشهرية شامل الأقساط والفواتير',
          'income_received': 'الدخل المستلم بالفعل هذا الشهر', 'saved_so_far': 'إجمالي المبلغ المخصص فعلًا للهدف حتى الآن',
          'elapsed_months': 'عدد الشهور المنقضية من مدة الهدف', 'months': 'المدة بالشهور'}
TOOLS = {'financial_summary': 'ملخص الميزانية', 'forecast_balance': 'توقع رصيد نهاية الشهر',
         'plan_savings': 'خطة ادخار', 'review_savings_goal': 'مراجعة هدف الادخار'}


def render(data):
    if data.get('validation_error'):
        st.warning(t('راجع أرقام الميزانية ثم أرسل التصحيح.'))
    if 'goal_status' in data:
        cols = st.columns(3)
        cols[0].metric(t('المتبقي للهدف'), f"{float(data['remaining_goal']):,.2f} EGP")
        cols[1].metric(t('الفائض الشهري بعد التخفيضات'), f"{float(data['monthly_savings_after_cuts']):,.2f} EGP")
        cols[2].metric(t('العجز المتوقع عن الهدف'), f"{float(data['remaining_gap']):,.2f} EGP")
        total = float(data['goal_amount'])
        st.progress(min(1.0, float(data['saved_so_far']) / total) if total else 1.0,
                    text=t('التقدم حسب المبلغ الذي أكدته، وليس رصيد الحساب'))
    elif 'forecast_balance' in data:
        st.metric(t('رصيد نهاية الشهر التقديري'), f"{float(data['forecast_balance']):,.2f} EGP")
        st.caption(t('تاريخ التقدير: ' + data['as_of']))
    summary = data.get('summary')
    if summary and summary.get('categories'):
        st.dataframe(t([{'الفئة': CATEGORIES.get(k, k), 'المصروف الشهري': float(v)} for k, v in summary['categories'].items()]),
                     hide_index=True, use_container_width=True)
        st.caption(t('مصروفات غير موزعة على التصنيفات: ' + summary['unclassified_expenses'] + ' EGP'))


def calculator_page(api, attempt, results_view):
    st.title(t('المستشار المالي'))
    st.caption(t('اكتب هدفك في المساعد الذكي أو استخدم النموذج. الحسابات بالجنيه، ولا يتم حجز أو تحويل فلوس.'))
    st.info(t('أدخل الدخل والمصروفات الشهرية المعتادة. الإيداعات والتحويلات في حسابك لا تحدد وحدها دخلك أو مشترياتك.'))
    mode = st.selectbox(t('الخدمة'), list(TOOLS), format_func=localized_format(TOOLS.get), key='finance_mode')
    conversation = st.session_state.get('finance_conversation')
    if mode == 'review_savings_goal':
        st.caption(t('استخدم نفس محادثة الخطة الأصلية. المبلغ المدخر والشهور المنقضية إجماليان منذ بداية الهدف.'))
        conversation = st.text_input(t('معرّف محادثة الهدف'), value=conversation or '', key='finance_review_id')
    from customer_profile import form
    form(api,attempt)
    saved_response=attempt(lambda:api().request('GET','/api/v1/financial-profile'))
    saved=(saved_response or {}).get('declared_values') or (saved_response or {}).get('values',{})
    health=(saved_response or {}).get('health',{})
    if health.get('monthly_surplus') is not None:
        st.subheader(t('تقييم ميزانيتك المحفوظة'))
        st.caption(t('التقييم مبني على ميزانيتك المصرح بها؛ احتياطي الطوارئ هدف استرشادي يعادل 3 شهور من المصروفات.'))
        st.write(t('الفائض الشهري: ') + health['monthly_surplus'] + ' EGP')
        st.write(t('هدف احتياطي الطوارئ: ') + health['emergency_target'] + ' EGP')
        if health.get('emergency_gap') is not None:
            st.write(t('المتبقي لاحتياطي الطوارئ: ') + health['emergency_gap'] + ' EGP')
        if health.get('emergency_months') is not None:
            st.caption(t('شهور تغطية الطوارئ عند تخصيص كل الفائض: ') + health['emergency_months'])
        if health.get('installment_ratio') is not None:
            st.write(t('نسبة الأقساط إلى الدخل: ') + health['installment_ratio'] + '%')
        if health.get('status') == 'deficit':
            st.warning(t('المصروفات تتجاوز الدخل؛ راجع الإنفاق الاختياري قبل الالتزام بهدف جديد.'))
    saved_profile=saved
    with st.form('advisor_profile'):
        st.caption(t('احفظ ميزانيتك لتظهر عند العودة. احتياطي الطوارئ مبلغ مخصص فعلًا وليس رصيد الحساب.'))
        declared = {}
        for field, label in [('monthly_income','الدخل الشهري'), ('monthly_expenses',LABELS['monthly_expenses']), ('existing_installments','الأقساط الشهرية'), ('emergency_buffer','احتياطي الطوارئ المخصص')]:
            declared[field] = f"{st.number_input(t(label), min_value=0.0, max_value=100000000.0, value=float(saved.get(field,0)), key='advisor_'+field):.2f}"
        if st.form_submit_button(t('حفظ الميزانية')):
            result=attempt(lambda:api().request('PUT','/api/v1/financial-profile',payload=declared))
            if result:
                for key in list(st.session_state):
                    if key.startswith('finance_category_') or key in {'finance_income','finance_expenses'}:
                        del st.session_state[key]
                st.rerun()
    with st.form('finance_form'):
        income = st.number_input(t('الدخل الشهري'), min_value=0.0, max_value=100000000.0, value=float(saved.get('monthly_income',0)), key='finance_income')
        expenses = st.number_input(t(LABELS['monthly_expenses']), min_value=0.0, max_value=100000000.0, value=float(saved.get('monthly_expenses',0)), key='finance_expenses')
        values = {'monthly_income': f'{income:.2f}', 'monthly_expenses': f'{expenses:.2f}'}
        if mode == 'plan_savings':
            goal = st.number_input(t(LABELS['goal_amount']), min_value=0.0, max_value=100000000.0, value=50000.0, key='finance_goal')
            values['goal_amount'] = f'{goal:.2f}'
            values['months'] = st.number_input(t(LABELS['months']), min_value=1, max_value=360, value=6, key='finance_months')
        if mode == 'review_savings_goal':
            saved = st.number_input(t(LABELS['saved_so_far']), min_value=0.0, max_value=100000000.0, value=0.0, key='finance_saved')
            values['saved_so_far'] = f'{saved:.2f}'
            values['elapsed_months'] = st.number_input(t(LABELS['elapsed_months']), min_value=0, max_value=360, value=1, key='finance_elapsed')
        if mode == 'forecast_balance':
            received = st.number_input(t(LABELS['income_received']), min_value=0.0, max_value=100000000.0, value=0.0, key='finance_received')
            values['income_received'] = f'{received:.2f}'
        with st.expander(t('توزيع المصروفات وتخفيضات تختارها بنفسك · اختياري')):
            categories = {k: st.number_input(t(label + ' شهريًا'), min_value=0.0, max_value=100000000.0, value=float(saved_profile.get('expense_categories',{}).get(k,0)), key='finance_category_' + k)
                          for k, label in CATEGORIES.items()}
            values['expense_categories'] = {k: f'{v:.2f}' for k, v in categories.items() if v}
            cuts = {k: st.number_input(t('أوافق على تخفيض الجزء الاختياري من ' + CATEGORIES[k]), min_value=0.0,
                                      max_value=100000000.0, value=float(saved_profile.get('cut_limits',{}).get(k,0)), key='finance_cut_' + k) for k in ('purchases', 'dining')}
            values['cut_limits'] = {k: f'{v:.2f}' for k, v in cuts.items() if v}
            st.caption(t('التخفيض لا يتجاوز مصروف الفئة. الفواتير والأقساط والإيجار والأساسيات محمية.'))
        submit = st.form_submit_button(t('احسب الخطة' if mode == 'plan_savings' else 'عرض النتيجة'), type='primary',
                                       disabled=bool(st.session_state.get('pending')))
    if submit:
        if mode == 'review_savings_goal' and not conversation:
            st.error(t('أدخل معرّف محادثة الهدف الأول.'))
        else:
            response = attempt(lambda: api().chat(TOOLS[mode], tool=mode, arguments=values,
                conversation_id=conversation if mode == 'review_savings_goal' else None))
            if response:
                st.session_state.finance_result = response
                if mode in {'plan_savings', 'review_savings_goal'}:
                    st.session_state.finance_conversation = response['conversation_id']
    if st.session_state.get('finance_result'):
        response = st.session_state.finance_result
        results_view(response, context='finance_page')
        st.caption(t('معرّف المحادثة لمراجعة الهدف أو استكماله في المساعد الذكي:'))
        st.code(response['conversation_id'], language=None)


def page(api, attempt, results_view):
    from financial_advisor import page as advisor_page
    advisor_page(api, attempt)
