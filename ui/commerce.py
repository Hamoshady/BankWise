"""Cards and fictional installment promotions on the account dashboard."""
import base64
from html import escape
from pathlib import Path
from uuid import uuid4
import streamlit as st
from i18n import t


def card_html(card, username):
    number=' '.join(card['number'][i:i+4] for i in range(0,16,4))
    credit=card['kind']=='credit'
    subtitle=('CREDIT LIMIT · '+card['credit_limit']+' EGP') if credit else 'LINKED TO YOUR ACCOUNT'
    return f'''<div class="sam-card {'credit-card' if credit else ''}" dir="ltr">
      <div class="card-head"><strong>SAM<span> / </span>BANK</strong><span class="card-type">{card['kind'].upper()}</span></div>
      <div class="card-orbit"></div><div class="chip">▦</div><div class="contactless">)))</div>
      <div class="card-number">{escape(number)}</div>
      <div class="card-bottom"><div><small>CARDHOLDER</small><b>{escape(username.upper())}</b></div><div><small>VIRTUAL CARD</small><b>DEMO / EGP</b></div></div>
      <div class="card-limit">{escape(subtitle)}</div></div>'''


def render(api,attempt,submit_action,accounts,username):
    st.markdown(t('### كروتك'))
    result=attempt(lambda:api().request('GET','/api/v1/assistant/cards'))
    if result is None: return
    cards=result['cards']
    left,right=st.columns([1.65,1])
    with left:
        if cards:
            if len(cards)>1:
                chosen=st.selectbox(t('اختار الكارت'),range(len(cards)),format_func=lambda i:cards[i]['kind'].upper()+' · '+cards[i]['number'][-4:],key='visible_card')
            else: chosen=0
            st.markdown(card_html(cards[chosen],username),unsafe_allow_html=True)
        else:
            st.info(t('افتح حسابًا أولًا لإظهار كارتك.'))
    with right:
        with st.container(key='add_card_tile'):
            if st.button('＋\n\n'+t('كارت جديد'),key='add_card',use_container_width=True,disabled=not cards or bool(st.session_state.get('pending'))):
                st.session_state.show_new_card=True
        
    if st.session_state.get('show_new_card'):
        with st.container(border=True):
            st.markdown(t('#### اختار الكارت المناسب ليك'))
            kind=st.radio(t('نوع الكارت'),['debit','credit'],format_func=lambda x:x.title(),horizontal=True,key='new_card_kind')
            opened={a['id']:a for a in accounts if a['status']=='open'}
            account=st.selectbox(t('الحساب المرتبط'),list(opened),format_func=lambda x:opened[x].get('account_number',x),key='new_card_account')
            limit=st.selectbox(t('الحد الائتماني · EGP'),result['credit_limits'],key='new_card_limit') if kind=='credit' else 0
            st.caption(t('الليميت لا يُضاف إلى رصيد الحساب. شراء العروض يُخصم من الحساب مباشرة.'))
            a,b=st.columns(2)
            if a.button(t('إنشاء الكارت'),key='create_card',type='primary',disabled=not opened):
                request_id=st.session_state.setdefault('card_request_id',str(uuid4()))
                created=attempt(lambda:api().request('POST','/api/v1/assistant/cards',payload={
                    'request_id':request_id,'account_id':account,'kind':kind,'credit_limit':limit}))
                if created:
                    st.session_state.pop('card_request_id',None)
                    st.session_state.show_new_card=False
                    st.session_state.flash=t('تم إنشاء الكارت بنجاح.')
                    st.rerun()
            if b.button(t('إلغاء'),key='cancel_card'):
                st.session_state.show_new_card=False
                st.session_state.pop('card_request_id',None)
                st.rerun()
    st.markdown(t('### اختار خطوتك الجاية'))
    
    catalog=attempt(lambda:api().request('GET','/api/v1/assistant/offers'))
    if not catalog:return
    offers={o['id']:o for o in catalog['offers']}
    for column,offer in zip(st.columns(3),offers.values()):
        identifier=offer['id']
        raw=(Path(__file__).parent/'assets'/'offers'/offer['image']).read_bytes()
        image='data:image/png;base64,'+base64.b64encode(raw).decode()
        duration={12:'12 شهر',36:'3 سنين',6:'6 شهور'}[offer['months']]
        with column, st.container(key='promo_'+identifier):
            st.markdown(f'''<div class="promo" style="background-image:linear-gradient(180deg,rgba(4,12,24,.3),transparent 55%,rgba(4,12,24,.94)),url('{image}')">
              <div class="promo-top"><span class="promo-tag">{offer['tag']}</span><h3>{escape(t(offer['title']))}</h3><div class="triple">TRIPLE <b>0</b></div><p>0 مقدم &nbsp;·&nbsp; 0 فوائد &nbsp;·&nbsp; 0 مصاريف إدارية</p></div>
              <div class="promo-bottom"><span>{t('على')} {duration}</span><strong>{float(offer['monthly_payment']):,.0f}<small> {t('جنيه / شهر')}</small></strong><div class="promo-total">{t('السعر الإجمالي')}: {float(offer['price']):,.0f} EGP</div></div></div>''',unsafe_allow_html=True)
            if st.button(t('اكتشف العرض')+' ↗',key='offer_'+identifier,use_container_width=True,disabled=bool(st.session_state.get('pending'))):
                st.session_state.selected_promotion=identifier
    selected=st.session_state.get('selected_promotion')
    if selected in offers and not st.session_state.get('pending'):
        offer=offers[selected]
        with st.container(border=True):
            st.markdown(t('### هل تريد حقًا الشراء؟'))
            st.write(t(offer['title']))
            st.info(t(f"سيُخصم القسط الأول فقط: {offer['charge_now']} جنيه. الإجمالي: {offer['price']} جنيه على {offer['months']} شهرًا، والباقي {offer['remaining']} جنيه بدون فوائد أو رسوم."))
            opened={a['id']:a for a in accounts if a['status']=='open'}
            account=st.selectbox(t('حساب الدفع'),list(opened),format_func=lambda x:opened[x].get('account_number',x)+' · '+opened[x]['balance']+' EGP',key='purchase_account')
            a,b=st.columns(2)
            if a.button(t('نعم، أرسل رمز OTP'),key='prepare_purchase',type='primary',disabled=not opened):
                submit_action('purchase_offer',{'account_id':account,'promotion_id':selected},'شراء عرض تجريبي بالقسط')
            if b.button(t('ليس الآن'),key='cancel_purchase'):
                st.session_state.pop('selected_promotion',None)
                st.rerun()
