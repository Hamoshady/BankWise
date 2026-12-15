from test_streamlit import app, login, button, Client, CONVERSATION


def test_advisor_starts_with_conversation_not_budget_form(app,monkeypatch):
    at,calls=app
    original=Client.request
    def request(self,method,path,**kwargs):
        if path.endswith('/advisor/latest'):return None
        if path.endswith('/advisor/chat'):
            calls.append((method,path,kwargs))
            message=kwargs['payload']['message']
            return {'conversation_id':CONVERSATION,'waiting':'model','messages':[
                {'role':'user','content':message},
                {'role':'assistant','content':'هل عندك عربية معينة في بالك؟'}]}
        return original(self,method,path,**kwargs)
    monkeypatch.setattr(Client,'request',request)
    login(at)
    at.radio[0].set_value('المستشار المالي').run()
    assert not at.exception
    assert len(at.number_input)==0
    assert len(at.chat_input)==1
    button(at,'عايز أشتري عربية بعد سنتين').click().run()
    assert not at.exception
    assert any('عربية معينة' in m.value for m in at.markdown)
    assert at.session_state['advisor_dialogue']['conversation_id']==CONVERSATION
    button(at,'لسه، عايز عربية اقتصادية').click().run()
    assert calls[-1][2]['payload']['conversation_id']==CONVERSATION
