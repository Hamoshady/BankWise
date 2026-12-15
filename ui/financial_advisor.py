"""Goal-first conversational advisor; the server owns history, balances and quotes."""
import streamlit as st
from i18n import t

ROOT='/api/v1/financial-profile/advisor'


def send(api, attempt, message):
    previous=st.session_state.get('advisor_dialogue') or {}
    body={'message':message}
    if previous.get('conversation_id'):body['conversation_id']=previous['conversation_id']
    with st.spinner(t('براجع هدفك وبياناتك والمصادر...')):
        result=attempt(lambda:api().request('POST',ROOT+'/chat',payload=body))
    if result:
        st.session_state.advisor_dialogue=result
        st.rerun()


def page(api, attempt):
    st.title(t('المستشار المالي'))
    st.caption(t('من هدف في بالك إلى خطة قابلة للحساب. نقرأ رصيدك من البنك، ونسألك عن المعلومات الناقصة.'))
    if 'advisor_dialogue' not in st.session_state:
        saved=attempt(lambda:api().request('GET',ROOT+'/latest'))
        st.session_state.advisor_dialogue=saved or {}
    from chat_history import history_picker
    saved = history_picker(api, attempt, ROOT+'/conversations', 'advisor')
    if saved:
        st.session_state.advisor_dialogue=saved
        st.rerun()
    state=st.session_state.advisor_dialogue
    if st.button(t('ابدأ هدف جديد'),key='advisor_new'):
        st.session_state.advisor_dialogue={};st.rerun()
    if not state.get('messages'):
        with st.chat_message('assistant'):
            st.write(t('أهلاً! نفسك تحقق إيه وإمتى؟ ممكن تقول: عايز أشتري عربية بعد سنتين، أو عارف العربية وعايز نحسب خطتها.'))
        for index,label in enumerate(['عايز أشتري عربية بعد سنتين','عايز أشتري نيسان صني بعد سنتين']):
            if st.button(t(label),key=f'advisor_start_{index}'):
                send(api,attempt,label)
    for item in state.get('messages',[]):
        with st.chat_message(item['role']):st.write(item['content'])
    waiting=state.get('waiting')
    suggestions={'model':['لسه، عايز عربية اقتصادية'], 'budget':['ساعدني أختار'],
        'risk':['عائد ثابت ومخاطر أقل','أقبل عائد متغير'],
        'liquidity':['محتاج سيولة','أقدر أستنى لحد النهاية'], 'allocation':['كل المتاح','0']}
    for i,label in enumerate(suggestions.get(waiting,[])):
        if st.button(t(label),key=f'advisor_reply_{waiting}_{i}'):send(api,attempt,label)
    if waiting=='car_choice' or (waiting=='target' and state.get('cars')):
        for car in state.get('cars',[]):
            with st.container(border=True):
                st.write('**'+car['name']+'**')
                if car.get('price'):
                    st.write(f"{float(car['price']):,.0f} EGP · {car['trim']}")
                    st.caption(t('تاريخ التحقق: ')+car['checked_at']+((' · '+t('تاريخ المصدر: ')+car['source_date']) if car.get('source_date') else ''))
                    if st.button(t('اختار ')+car['name'],key='advisor_choose_'+car['id']):send(api,attempt,'اختار '+car['id'])
                else:st.caption(t('تعذّر التحقق من السعر الآن'))
                st.link_button(t('المصدر الأصلي'),car['source_url'])
    plan=state.get('plan') if waiting is None else None
    if plan:
        st.subheader(t('خطة الوصول لهدفك'))
        cols=st.columns(3)
        for col,label,key in zip(cols,['قيمة الهدف','المتوقع بدون عوائد','الفجوة المتبقية'],['target','projected_total','gap']):
            col.metric(t(label),f"{float(plan[key]):,.0f} EGP")
        st.caption(t('تاريخ حساب الخطة: ')+plan['as_of'])
        st.caption(plan['assumptions'])
        if st.button(t('حدّث الخطة من رصيدي الحالي'),key='advisor_refresh'):
            send(api,attempt,'راجع الخطة')
        if plan['allocation_reduced']:st.warning(t('الرصيد المتاح قل؛ اتحدثت الخطة بالمبلغ المتاح بعد احتياطي الطوارئ.'))
        st.dataframe([{'الشهر':p['month'],'المبلغ المتوقع بالجنيه':float(p['amount'])} for p in plan['milestones']],hide_index=True,use_container_width=True)
        st.subheader(t('مقارنة منتجات الادخار والاستثمار'))
        st.caption(t('منتجات CIB مصدر بحث خارجي؛ ليست منتجات صادرة من SAM-BANK. التحقق المباشر وآخر مراجعة موضحان لكل منتج.'))
        for product in plan['products']:
            with st.container(border=True):
                st.write('**'+product['name']+'**')
                rate=product.get('annual_rate')
                st.write((t('العائد السنوي المنشور: ')+rate+'%' if rate else t('لا يوجد عائد رقمي موثّق لهذا السيناريو'))+' · '+product['payout'])
                st.caption(t('آخر تحقق: ')+product['verified_at']+' · '+t('قراءة مباشرة' if product['verification']=='live' else 'المصدر تغيّر؛ يلزم مراجعة' if product['verification']=='source_changed' else 'مراجعة موثقة؛ تعذّر تأكيد تحديث مباشر'))
                st.write(product['risk'])
                if product['reasons']:st.info(' / '.join(product['reasons']))
                if product.get('gross_interest'):
                    st.write(t('عائد إجمالي للمبلغ الأولي عند الاستحقاق: ')+product['gross_interest']+' EGP')
                    st.caption(t('بدون إعادة استثمار العائد أو افتراض عائد للإيداعات الشهرية. إجمالي السيناريو: ')+product['scenario_total']+' EGP')
                st.link_button(t('شروط المنتج من المصدر'),product['source_url'])
    message=st.chat_input(t('احكي لي عن هدفك أو جاوب على السؤال...'),key='advisor_message',max_chars=2000)
    if message:send(api,attempt,message)
