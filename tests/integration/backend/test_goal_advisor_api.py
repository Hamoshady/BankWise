from test_assistant_api import assistant
from test_api import api, password_hash
from bankwise.agents import advisor_sources

ROOT='/api/v1/financial-profile/advisor'


def test_dialogue_roundtrip_owner_isolation_and_plan(assistant,monkeypatch):
    a=assistant
    monkeypatch.setattr(advisor_sources,'search_cars',lambda key=None:[{
        'id':'sunny','name':'نيسان صني','price':'800000.00','trim':'Base AT',
        'source_url':'https://en.nissan.com.eg/vehicles/new/sunny.html','status':'live','checked_at':'2026-12-15'}])
    monkeypatch.setattr(advisor_sources,'products',lambda:[])
    assert a.client.post(ROOT+'/chat',json={'message':'عربية'}).status_code==401
    assert a.client.post(ROOT+'/chat',headers=a.headers('reader'),json={'message':'عربية'}).status_code==403
    assert a.client.get(ROOT+'/latest',headers=a.headers()).json() is None
    r=a.client.post(ROOT+'/chat',headers=a.headers(),json={'message':'عايز صني بعد سنتين مرتبي 20000 وبقدر أوفر 5000 كل شهر'})
    assert r.status_code==200,r.text
    cid=r.json()['conversation_id']
    assert r.json()['waiting']=='car_choice'
    for message in ['اختار sunny','كل المتاح','عائد ثابت','أقدر أستنى لحد النهاية']:
        r=a.client.post(ROOT+'/chat',headers=a.headers(),json={'message':message,'conversation_id':cid})
        assert r.status_code==200,r.text
    assert r.json()['plan']['projected_total']=='130000.00'
    restored=a.client.get(ROOT+'/latest',headers=a.headers()).json()
    assert restored['plan']==r.json()['plan']
    assert len(restored['messages'])==10
    history=a.client.get(ROOT+'/conversations',headers=a.headers()).json()['conversations']
    assert history[0]['id']==cid
    assert a.client.get(ROOT+'/conversations/'+cid,headers=a.headers()).json()==restored
    assert a.client.get(ROOT+'/conversations',headers=a.headers('bob')).json()['conversations']==[]
    assert a.client.get(ROOT+'/conversations/'+cid,headers=a.headers('bob')).status_code==404
    assert a.client.get('/api/v1/assistant/conversations/'+cid,headers=a.headers()).status_code==404
    assert a.client.get('/api/v1/assistant/recent-conversations',headers=a.headers()).json()['conversations']==[]
    assert a.client.get(ROOT+'/latest',headers=a.headers('bob')).json() is None
    assert a.client.post(ROOT+'/chat',headers=a.headers('bob'),json={'message':'راجع','conversation_id':cid}).status_code==404
    assert a.client.post(ROOT+'/chat',headers=a.headers(),json={'message':'راجع','current_balance':'1000000'}).status_code==422
