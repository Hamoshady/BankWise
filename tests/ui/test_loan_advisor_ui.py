from test_streamlit import app, button, login, Client, CONVERSATION


def test_allowance_shows_condition_checks_without_bank_comparison(app, monkeypatch):
    from datetime import date
    from bankwise.agents.advisor import assess_loan, analyze_cashflow
    at, calls = app
    original = Client.chat
    def chat(self, message, *, tool=None, arguments=None, conversation_id=None):
        if tool == 'check_eligibility':
            calls.append(('chat', tool, arguments))
            data = assess_loan(birth_date=date(1995, 1, 1),
                cashflow=analyze_cashflow([{'amount': 6000000, 'direction': 'in'}]),
                existing_installments=0, has_open_account=True, kyc_verified=True,
                has_pending_loan=False, amount=arguments['amount'], months=arguments['months'])
            return {'status': 'completed', 'conversation_id': CONVERSATION,
                    'results': [{'tool': tool, 'data': data}]}
        return original(self, message, tool=tool, arguments=arguments, conversation_id=conversation_id)
    monkeypatch.setattr(Client, 'chat', chat)
    login(at)
    at.radio[0].set_value('القروض').run()
    assert [tab.label for tab in at.tabs] == ['سماحيتي بالقرض', 'حاسبة مستقلة']
    button(at, 'سماحيتي بالقرض').click().run()
    assert not at.exception and len(at.dataframe) == 1
    table = at.dataframe[0].value
    assert table['السبب / الشرط'].str.contains('السن وقت التقديم').any()
    assert all(table['الحالة'] == '✅ مطابق')
    at.number_input(key='allowance_amount').set_value(200000.0)
    at.number_input(key='allowance_months').set_value(60)
    button(at, 'سماحيتي بالقرض').click().run()
    assert not at.exception and len(at.dataframe) == 1
    assert '❌ غير مطابق' in str(at.dataframe[0].value)
    assert not any('قارن' in b.label for b in at.button)


def test_allowance_missing_data_keeps_table_and_collateral_prompt(app, monkeypatch):
    from bankwise.agents.customer_finance import missing_checks
    at, calls = app
    original = Client.chat
    def chat(self, message, *, tool=None, arguments=None, conversation_id=None):
        if tool == 'check_eligibility':
            missing = ['monthly_income', 'birth_date']
            return {'status': 'completed', 'conversation_id': CONVERSATION,
                    'results': [{'tool': tool, 'data': {'decision': 'needs_data', 'can_apply': False,
                        'missing': missing, 'checks': missing_checks(missing)}}]}
        return original(self, message, tool=tool, arguments=arguments, conversation_id=conversation_id)
    monkeypatch.setattr(Client, 'chat', chat)
    login(at)
    at.radio[0].set_value('القروض').run()
    button(at, 'سماحيتي بالقرض').click().run()
    assert not at.exception and len(at.dataframe) == 1
    assert 'بيانات ناقصة' in str(at.dataframe[0].value)
    for kind, label in [('car', 'عقد السيارة'), ('home', 'عقد المنزل'), ('job', 'مفردات مرتب بختم النسر')]:
        at.selectbox(key='loan_collateral_kind').set_value(kind).run()
        assert not at.exception and len(at.dataframe) == 1
        assert label in at.get('file_uploader')[0].proto.label
        assert 'PDF' in at.get('file_uploader')[0].proto.label
        assert list(at.get('file_uploader')[0].proto.type) == ['.pdf']


def test_financial_profile_is_read_only(app):
    at, calls = app
    login(at)
    at.radio[0].set_value('المساعد الذكي').run()
    assert not at.exception
    assert not any(b.label == 'حفظ الميزانية' for b in at.button)
    assert not any(n.key and n.key.startswith('profile_') for n in at.number_input)
    assert any(e.label == 'بياناتك المالية من المعاملات' for e in at.expander)
    assert all(m.value == 'بيانات غير كافية' for m in at.metric)
