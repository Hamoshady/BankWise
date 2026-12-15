"""Read-only financial evidence calculated by the backend."""
import streamlit as st
from i18n import t


def form(api, attempt):
    with st.expander(t('بياناتك المالية من المعاملات')):
        result = attempt(lambda: api().request('GET', '/api/v1/financial-profile'))
        if result is None:
            return
        values, flow = result['values'], result.get('cashflow', {})
        labels = {'monthly_income': 'متوسط الدخل الشهري', 'monthly_expenses': 'متوسط المصروفات الشهرية',
                  'existing_installments': 'الأقساط الشهرية بالقروض المسجلة'}
        for column, (field, label) in zip(st.columns(3), labels.items()):
            column.metric(t(label), values[field] + ' EGP' if field in values else t('بيانات غير كافية'))
        if flow.get('period_start'):
            st.caption(t('فترة التحليل: ') + flow['period_start'] + ' → ' + flow['period_end'] + t(' (نهاية الفترة غير مشمولة)'))
        st.caption(t('تُحسب تلقائيًا من آخر 3 شهور مكتملة من المعاملات المصنفة. الرصيد والتحويلات لا يُعتبران راتبًا. الأقساط تخص القروض المسجلة هنا فقط، ولا يتم افتراض احتياطي طوارئ.'))
        if not flow.get('complete'):
            st.info(t('السجل غير مكتمل أو يحتوي معاملات غير مصنفة؛ لا يمكن تقدير الدخل والمصروفات بدقة حتى تتوفر البيانات.'))
