import time
import streamlit as st
from client import Client,APIError
from i18n import t, localized_format

def page():
    st.title(t('استعادة كلمة المرور'))
    if st.button(t('العودة لتسجيل الدخول')):
        st.session_state.pop('forgot_password',None); st.session_state.pop('reset_challenge',None); st.session_state.pop('reset_sent_at',None); st.rerun()
    try:
        with st.form('recovery_start'):
            username=st.text_input(t('اسم المستخدم'))
            phone=st.text_input(t('رقم الموبايل المسجّل'))
            send=st.form_submit_button(t('إرسال كود الاستعادة'))
        if send:
            if time.time()-st.session_state.get('reset_sent_at',0)<60:
                st.warning(t('انتظر دقيقة قبل طلب كود جديد. استخدم الكود الحالي لو وصلك.'))
            else:
                st.session_state.reset_challenge=Client().request('POST','/api/v1/auth/password-reset',payload={'username':username.strip(),'phone':phone.strip()})
                st.session_state.reset_sent_at=time.time()
                st.info(t('لو اسم المستخدم والموبايل مطابقين، كود الاستعادة اتبعت للرقم المسجّل.'))
        challenge=st.session_state.get('reset_challenge')
        if not challenge:return
        st.caption(t('كود الاستعادة صالح 5 دقائق، ومتاح 5 محاولات فقط.'))
        if challenge['development_otp']:
            st.info(t('اضغط زر عرض الكود لاستكمال تغيير كلمة المرور.'))
        if challenge['development_otp'] and st.button(t('عرض الكود')):
            st.code(Client().request('GET','/api/v1/auth/password-reset/dev/otp/'+challenge['challenge_id'])['otp'])
        with st.form('recovery_complete',clear_on_submit=True):
            otp=st.text_input(t('كود الاستعادة · 6 أرقام'),max_chars=6)
            password=st.text_input(t('كلمة المرور الجديدة'),type='password')
            confirmation=st.text_input(t('تأكيد كلمة المرور الجديدة'),type='password')
            submit=st.form_submit_button(t('تغيير كلمة المرور'))
        if submit:
            if password!=confirmation or len(password)<12:
                st.warning(t('تأكد من تطابق كلمتي المرور وطولهما 12 حرفًا على الأقل.'));return
            Client().request('POST','/api/v1/auth/password-reset/complete',payload={'challenge_id':challenge['challenge_id'],'otp':otp,'password':password,'confirmation':confirmation})
            st.session_state.pop('reset_challenge',None)
            st.session_state.pop('reset_sent_at',None)
            st.session_state.pop('forgot_password',None)
            st.session_state.flash='تم تغيير كلمة المرور. سجّل الدخول بالكلمة الجديدة.'
            st.rerun()
    except APIError as error:st.error(t(str(error)))
