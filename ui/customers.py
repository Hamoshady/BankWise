from i18n import t, localized_format
"""Customer administration: each mutation is explicitly submitted by staff."""
import base64
import streamlit as st
from client import APIError
ROOT = '/api/v1/customers'

def page(client):
    st.title(t('إدارة العملاء'))
    if st.session_state.get('customer_notice'):
        st.success(t(st.session_state.pop('customer_notice')))
    try:
        with st.form('customer_search'):
            search = st.text_input(t('بحث بالرقم القومي أو اسم المستخدم أو الموبايل أو رقم الحساب'), max_chars=64)
            number = st.number_input(t('صفحة النتائج'), min_value=1, value=1, step=1)
            st.form_submit_button(t('بحث'))
        rows = client.request('POST', ROOT + '/search', payload={'query':search, 'offset':(number-1)*50})['customers']
        if not rows: st.info(t('لا يوجد عملاء في هذه الصفحة.')); return
        selected = st.selectbox(t('العميل'), rows, format_func=localized_format(lambda u: u['username'] + (' · مفعّل' if u['active'] else ' · معطّل')))
        uid = selected['id']; endpoint = ROOT + '/' + uid
        if selected['accounts']: st.dataframe(t(selected['accounts']), hide_index=True)
        if st.button(t('عرض بيانات التسجيل وKYC'), key='customer_profile_' + uid):
            registration = client.request('GET', endpoint + '/profile')['registration']
            if registration is None:
                st.info(t('لا توجد بيانات تسجيل محفوظة لهذا العميل؛ قد يكون حسابًا تجريبيًا قديمًا.'))
            else:
                from onboarding import display_details, STATUS
                st.subheader('بيانات التسجيل النهائية وKYC')
                st.write(t('حالة الطلب: ' + STATUS.get(registration['status'], registration['status'])))
                st.write(t('مرجع الطلب: ' + registration['reference']))
                st.write(t('تاريخ التسجيل: ' + registration['created_at']))
                st.write(t('موبايل التسجيل: ' + str(registration.get('signup_phone') or 'غير محفوظ')))
                display_details(registration)
                left, right = st.columns(2)
                for key, column, caption in [('front', left, 'وش البطاقة'), ('back', right, 'ظهر البطاقة')]:
                    if registration.get(key):
                        column.image(base64.b64decode(registration[key]), caption=t(caption))
                if registration.get('selfie'):
                    st.image(base64.b64decode(registration['selfie']), caption=t('صورة صاحب الحساب من الكاميرا'), width=360)
                if not all(registration.get(key) for key in ('front', 'back', 'selfie')):
                    st.info(t('بعض صور التسجيل غير محفوظة لهذا العميل.'))
        with st.form('customer_edit_' + uid):
            username = st.text_input(t('اسم المستخدم'), value=selected['username'], max_chars=64)
            phone = st.text_input(t('الموبايل'), value=selected['phone'], max_chars=20)
            active = st.checkbox(t('السماح بتسجيل الدخول'), value=selected['active'])
            st.caption(t('تغيير الموبايل يلغي التحقق السابق من ملكيته. التعديل يلغي جلسات الدخول الحالية.'))
            save = st.form_submit_button(t('حفظ التعديلات'))
        if save:
            client.request('PATCH', endpoint, payload={'username':username, 'phone':phone, 'active':active})
            st.session_state.customer_notice = 'تم حفظ التعديلات.'; st.rerun()
        with st.expander(t('إعادة تعيين كلمة المرور')):
            with st.form('customer_password_' + uid):
                password = st.text_input(t('كلمة المرور الجديدة — 12 حرفًا على الأقل'), type='password', max_chars=256)
                confirmation = st.text_input(t('تأكيد كلمة المرور'), type='password', max_chars=256)
                reset = st.form_submit_button(t('تغيير كلمة المرور'))
            if reset:
                client.request('POST', endpoint + '/password', payload={'password':password,'confirmation':confirmation})
                st.session_state.customer_notice = 'تم تغيير كلمة المرور وإلغاء الجلسات الحالية.'; st.rerun()
        with st.expander(t('حذف العميل نهائيًا')):
            info = client.request('GET', endpoint + '/deletion-preview')
            st.warning(t('سيُحذف المستخدم وحساباته وأرصدته وطلبات التسجيل والمعاملات المرتبطة به. المعاملات المشتركة ستختفي من سجل العملاء الآخرين أيضًا، لكن أرصدتهم لن تتغير ولن يتم رد أي مبلغ. لا يمكن التراجع من هنا. النسخ الاحتياطية والملفات السابقة خارج قاعدة البيانات لا تُحذف.'))
            st.write(t(f"الحسابات: {len(info['accounts'])} · المعاملات: {info['transactions_to_delete']}"))
            with st.form('customer_delete_' + uid):
                typed = st.text_input(t('اكتب اسم المستخدم للتأكيد: ' + selected['username']))
                yes = st.checkbox(t('أوافق على حذف البيانات والمعاملات الموضحة حتى لو كان هناك رصيد'))
                remove = st.form_submit_button(t('حذف نهائي'))
            if remove:
                if not yes or typed != selected['username']:
                    st.warning(t('اكتب اسم المستخدم كما هو ووافق على أثر الحذف.')); return
                client.request('DELETE', endpoint, payload={'confirmation':typed,'confirmed':True})
                st.session_state.customer_notice = 'تم حذف العميل وحساباته ومعاملاته المرتبطة.'; st.rerun()
    except APIError as error: st.error(t(str(error)))
