"""Owner-scoped saved conversation picker."""
import streamlit as st
from i18n import t


def history_picker(api, attempt, listing, namespace, detail=None, disabled=False):
    with st.expander(t('سجل المحادثات')):
        if st.button(t('عرض المحادثات المحفوظة'), key=namespace+'_history_load', disabled=disabled):
            result = attempt(lambda: api().request('GET', listing))
            if result is not None:
                st.session_state[namespace+'_saved_chats'] = result.get('conversations', [])
        rows = [r for r in st.session_state.get(namespace+'_saved_chats', []) if r.get('dataset') != 'berka']
        if rows:
            selected = st.selectbox(t('اختار محادثة'), range(len(rows)),
                format_func=lambda i: rows[i].get('title', t('محادثة سابقة'))+' · '+rows[i]['updated_at'][:16].replace('T', ' '),
                key=namespace+'_history_selection', disabled=disabled)
            if st.button(t('فتح المحادثة'), key=namespace+'_history_open', disabled=disabled):
                return attempt(lambda: api().request('GET', (detail or listing+'/')+rows[selected]['id']))
        elif namespace+'_saved_chats' in st.session_state:
            st.caption(t('لا توجد محادثات محفوظة بعد.'))
    return None
