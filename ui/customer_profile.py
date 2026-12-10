import streamlit as st
from client import APIError
from i18n import t, localized_format
LABELS={'monthly_income':'الدخل الشهري','monthly_expenses':'إجمالي المصروفات الشهرية شامل الأقساط والفواتير',
        'existing_installments':'الأقساط الشهرية الحالية','emergency_buffer':'احتياطي الطوارئ الشهري'}

def form(api,attempt):
    with st.expander(t('بياناتك المالية المحفوظة')):
        result=attempt(lambda:api().request('GET','/api/v1/financial-profile'))
        if result is None:return
        saved=result['values']
        st.caption(t('احفظ ميزانيتك مرة واحدة. المساعد يقرأها من حسابك في كل محادثة.'))
        with st.form('saved_financial_profile'):
            values={k:f"{st.number_input(t(label),min_value=0.0,max_value=100000000.0,value=float(saved.get(k,0)),key='profile_'+k):.2f}" for k,label in LABELS.items()}
            save=st.form_submit_button(t('حفظ الميزانية'))
        if save and attempt(lambda:api().request('PUT','/api/v1/financial-profile',payload=values)):
            st.success(t('تم حفظ الميزانية. المساعد سيستخدمها في محادثاتك القادمة.'))
