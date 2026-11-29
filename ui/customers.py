"""Customer administration: each mutation is explicitly submitted by staff."""
import streamlit as st
from client import APIError
ROOT = '/api/v1/customers'

def page(client):
    st.title('إدارة العملاء')
    if st.session_state.get('customer_notice'):
        st.success(st.session_state.pop('customer_notice'))
    try:
        with st.form('customer_search'):
            search = st.text_input('بحث بالرقم القومي أو اسم المستخدم أو الموبايل أو رقم الحساب', max_chars=64)
            number = st.number_input('صفحة النتائج', min_value=1, value=1, step=1)
            st.form_submit_button('بحث')
        rows = client.request('POST', ROOT + '/search', payload={'query':search, 'offset':(number-1)*50})['customers']
        if not rows: st.info('لا يوجد عملاء في هذه الصفحة.'); return
        selected = st.selectbox('العميل', rows, format_func=lambda u: u['username'] + (' · مفعّل' if u['active'] else ' · معطّل'))
        uid = selected['id']; endpoint = ROOT + '/' + uid
        if selected['accounts']: st.dataframe(selected['accounts'], hide_index=True)
        if st.button('عرض بيانات التسجيل والـOCR', key='customer_profile_' + uid):
            registration = client.request('GET', endpoint + '/profile')['registration']
            if registration is None:
                st.info('لا توجد بيانات تسجيل محفوظة لهذا العميل؛ قد يكون حسابًا تجريبيًا قديمًا.')
            else:
                from onboarding import display_details, STATUS
                st.subheader('بيانات التسجيل النهائية وKYC')
                st.write('حالة الطلب: ' + STATUS.get(registration['status'], registration['status']))
                st.write('مرجع الطلب: ' + registration['reference'])
                st.write('تاريخ التسجيل: ' + registration['created_at'])
                st.write('موبايل التسجيل: ' + str(registration.get('signup_phone') or 'غير محفوظ'))
                display_details(registration)
                st.subheader('نتيجة OCR الأصلية')
                if registration.get('ocr') is None:
                    st.info('نتيجة OCR الأصلية غير محفوظة لهذا الطلب القديم. البيانات المعروضة أعلاه هي بيانات التسجيل النهائية، وقد تتضمن تصحيحات العميل.')
                else:
                    st.json(registration['ocr'])
                if registration.get('flags'):
                    st.caption('ملاحظات المراجعة')
                    st.write(registration['flags'])
        with st.form('customer_edit_' + uid):
            username = st.text_input('اسم المستخدم', value=selected['username'], max_chars=64)
            phone = st.text_input('الموبايل', value=selected['phone'], max_chars=20)
            active = st.checkbox('السماح بتسجيل الدخول', value=selected['active'])
            st.caption('تغيير الموبايل يلغي التحقق السابق من ملكيته. التعديل يلغي جلسات الدخول الحالية.')
            save = st.form_submit_button('حفظ التعديلات')
        if save:
            client.request('PATCH', endpoint, payload={'username':username, 'phone':phone, 'active':active})
            st.session_state.customer_notice = 'تم حفظ التعديلات.'; st.rerun()
        with st.expander('إعادة تعيين كلمة المرور'):
            with st.form('customer_password_' + uid):
                password = st.text_input('كلمة المرور الجديدة — 12 حرفًا على الأقل', type='password', max_chars=256)
                confirmation = st.text_input('تأكيد كلمة المرور', type='password', max_chars=256)
                reset = st.form_submit_button('تغيير كلمة المرور')
            if reset:
                client.request('POST', endpoint + '/password', payload={'password':password,'confirmation':confirmation})
                st.session_state.customer_notice = 'تم تغيير كلمة المرور وإلغاء الجلسات الحالية.'; st.rerun()
        with st.expander('حذف العميل نهائيًا'):
            info = client.request('GET', endpoint + '/deletion-preview')
            st.warning('سيُحذف المستخدم وحساباته وأرصدته وطلبات التسجيل والمعاملات المرتبطة به. المعاملات المشتركة ستختفي من سجل العملاء الآخرين أيضًا، لكن أرصدتهم لن تتغير ولن يتم رد أي مبلغ. لا يمكن التراجع من هنا. النسخ الاحتياطية والملفات السابقة خارج قاعدة البيانات لا تُحذف.')
            st.write(f"الحسابات: {len(info['accounts'])} · المعاملات: {info['transactions_to_delete']}")
            with st.form('customer_delete_' + uid):
                typed = st.text_input('اكتب اسم المستخدم للتأكيد: ' + selected['username'])
                yes = st.checkbox('أوافق على حذف البيانات والمعاملات الموضحة حتى لو كان هناك رصيد')
                remove = st.form_submit_button('حذف نهائي')
            if remove:
                if not yes or typed != selected['username']:
                    st.warning('اكتب اسم المستخدم كما هو ووافق على أثر الحذف.'); return
                client.request('DELETE', endpoint, payload={'confirmation':typed,'confirmed':True})
                st.session_state.customer_notice = 'تم حذف العميل وحساباته ومعاملاته المرتبطة.'; st.rerun()
    except APIError as error: st.error(str(error))
