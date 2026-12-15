from test_streamlit import app,button,login


def test_card_creation_and_offer_review(app):
    at,calls=app
    login(at)
    assert not at.exception
    assert 'DEBIT' in '\n'.join(m.value for m in at.markdown)
    assert len([b for b in at.button if b.key and b.key.startswith('offer_')])==3
    at.button(key='add_card').click().run()
    at.radio(key='new_card_kind').set_value('credit').run()
    at.selectbox(key='new_card_limit').select(25000).run()
    at.button(key='create_card').click().run()
    assert not at.exception
    created=[entry for entry in calls if entry[0]=='POST' and entry[1].endswith('/cards')]
    assert created[-1][2]['payload']['credit_limit']==25000
    at.button(key='offer_tech').click().run()
    assert not at.exception
    assert any('هل تريد حقًا الشراء' in m.value for m in at.markdown)
    assert any('10000.00' in info.value for info in at.info)
    assert not any(entry[1]=='purchase_offer' for entry in calls)
    at.button(key='prepare_purchase').click().run()
    assert not at.exception
    assert any(entry[0]=='chat' and entry[1]=='purchase_offer' for entry in calls)
