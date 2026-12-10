"""Shared persisted profile plus Mazen's ledger analyzer; no inbound=salary assumption."""
from datetime import datetime, time, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo
from sqlalchemy import select, or_
from bankwise.database.models import FinancialProfile, DemoAccount, DemoTransaction, OnboardingApplication, DemoLoan
from bankwise.agents import advisor
from bankwise.agents.finance import today, money

FIELDS={'monthly_income','monthly_expenses','living_expenses','existing_installments','emergency_buffer','expense_categories','cut_limits'}
def ledger_analysis(bank):
    bank.require_kyc()
    ids=set(bank.session.scalars(select(DemoAccount.id).where(DemoAccount.owner_id==bank.owner)))
    end=today().replace(day=1)
    start=advisor.add_months(end,-3)
    zone=ZoneInfo('Africa/Cairo')
    a,b=[datetime.combine(d,time.min,zone).astimezone(timezone.utc) for d in (start,end)]
    transactions=bank.session.scalars(select(DemoTransaction).where(or_(DemoTransaction.source_id.in_(ids),DemoTransaction.destination_id.in_(ids)),DemoTransaction.created_at>=a,DemoTransaction.created_at<b)).all()
    rows=[]; unknown=0; periods=set()
    for tx in transactions:
        if tx.source_id in ids and tx.destination_id in ids: continue
        if tx.flow_kind not in {'income','expense','transfer'}:
            unknown+=1; continue
        if tx.flow_kind=='transfer': continue
        incoming=tx.destination_id in ids
        if (incoming and tx.flow_kind!='income') or (not incoming and tx.flow_kind!='expense'):
            unknown+=1; continue
        local = tx.created_at.replace(tzinfo=timezone.utc) if tx.created_at.tzinfo is None else tx.created_at
        local = local.astimezone(zone)
        periods.add((local.year,local.month))
        rows.append({'amount':tx.amount,'direction':'in' if incoming else 'out','category':tx.category,'merchant':tx.merchant})
    # Exactly three complete calendar months; the teaching analyzer's 90-day divisor equals 3 months.
    result=advisor.analyze_cashflow(rows,90)
    result.update({'period_start':str(start),'period_end':str(end),'source':'user_classified_demo_ledger',
                   'unclassified_transactions':unknown,'complete':unknown==0 and len(periods)==3,
                   'demo':True,'currency':'EGP','notice':'تحليل آخر 3 شهور مكتملة. التصنيفات يحددها العميل؛ ليست إثبات دخل. التحويلات الداخلية لا تُحسب.'})
    return result

def stored_values(bank):
    bank.require_kyc()
    row=bank.session.get(FinancialProfile,bank.owner)
    values=dict(row.values) if row else {}
    flow=ledger_analysis(bank)
    if flow['complete']:
        values.setdefault('monthly_income',flow['income_monthly'])
        values.setdefault('monthly_expenses',flow['spending_monthly'])
    if 'monthly_expenses' in values and 'existing_installments' in values:
        values.setdefault('living_expenses',money(max(Decimal(0),Decimal(values['monthly_expenses'])-Decimal(values['existing_installments']))))
    return values

def save_values(bank, values):
    subset={k:v for k,v in values.items() if k in FIELDS}
    if not subset: return
    row=bank.session.get(FinancialProfile,bank.owner)
    if row is None:
        row=FinancialProfile(owner_id=bank.owner,values={}); bank.session.add(row)
    merged={**row.values,**subset}
    if 'monthly_expenses' in subset and 'existing_installments' in merged:
        merged['living_expenses']=money(max(Decimal(0),Decimal(merged['monthly_expenses'])-Decimal(merged['existing_installments'])))
    elif 'living_expenses' in subset and 'existing_installments' in merged:
        merged['monthly_expenses']=money(Decimal(merged['living_expenses'])+Decimal(merged['existing_installments']))
    row.values=merged
    bank.session.flush()

def allowance(bank, review_key, values):
    """Mazen's allowance scenario, with missing-data and budget checks added."""
    import json
    from cryptography.fernet import Fernet
    from datetime import date
    bank.require_kyc()
    profile={**stored_values(bank),**{k:v for k,v in values.items() if k in FIELDS}}
    flow=ledger_analysis(bank)
    missing=[k for k in ('monthly_income','monthly_expenses','existing_installments') if k not in profile]
    if not missing and Decimal(profile['monthly_expenses']) < Decimal(profile['existing_installments']):
        missing.append('monthly_expenses')
    birth=None
    app=bank.session.scalar(select(OnboardingApplication).where(OnboardingApplication.user_id==bank.owner,OnboardingApplication.status=='active'))
    if app and app.encrypted_data and review_key:
        data=json.loads(Fernet(review_key.encode() if isinstance(review_key,str) else review_key).decrypt(app.encrypted_data))
        raw=data.get('fields',{}).get('birth_date')
        if raw: birth=date.fromisoformat(raw)
    if birth is None:missing.append('birth_date')
    if missing:
        return {'decision':'needs_data','can_apply':False,'missing':missing,'demo':True,'answer':'لا توجد بيانات كافية لتقدير سماحيتي بالقرض. حدّث ملفك المالي وأكمل مراجعة الهوية.','cashflow':flow}
    flow={**flow,'income_monthly_minor':int(Decimal(profile['monthly_income'])*100),
          'spending_monthly_minor':int(Decimal(profile['monthly_expenses'])*100),'has_data':True}
    accounts=bank.session.scalars(select(DemoAccount).where(DemoAccount.owner_id==bank.owner)).all()
    pending=bank.session.scalar(select(DemoLoan.id).where(DemoLoan.owner_id==bank.owner,DemoLoan.status=='pending_review').limit(1))
    result=advisor.assess_loan(birth_date=birth,cashflow=flow,existing_installments=int(Decimal(profile['existing_installments'])*100),
        has_open_account=any(a.status=='open' for a in accounts),kyc_verified=bank.verified(),has_pending_loan=bool(pending),
        amount=values.get('amount'),months=values.get('months'),today=today())
    free=max(Decimal(0),Decimal(profile['monthly_income'])-Decimal(profile['monthly_expenses'])-Decimal(profile.get('emergency_buffer',0)))
    permitted=min(Decimal(result['max_installment']),free)
    result['max_installment']=money(permitted)
    result['max_affordable_amount']=money(min(advisor.max_principal(permitted,values.get('months') or advisor.MAX_MONTHS),Decimal(advisor.MAX_AMOUNT)))
    if result.get('monthly_payment') and Decimal(result['monthly_payment'])>permitted:
        result['decision']='not_eligible';result['can_apply']=False
        result['checks'].append({'code':'budget','ok':False,'message':'القسط يتجاوز الفائض بعد المصروفات والاحتياطي'})
    for check in result['checks']:
        if check['code']=='monthly_income': check['message']='الدخل الشهري المحفوظ الذي صرّح به العميل'
    if Decimal(result['max_affordable_amount']) < advisor.MIN_AMOUNT:
        result['max_affordable_amount']='0.00'
        result['decision']='not_eligible'; result['can_apply']=False
    result['advice'] = []  # Do not retain eligibility promises based on hypothetical cuts.
    if permitted <= 0:
        result['decision']='not_eligible'; result['can_apply']=False
    # Suggested cuts are not consent and must never make the application eligible.
    result['source']='stored_declared_budget_and_reviewed_identity'
    result['answer']=('سماحيتي بالقرض: '+ ('مطابق مبدئيًا' if result['can_apply'] else 'غير مطابق حاليًا')+
        '. الحد التقديري للقسط '+result['max_installment']+' جنيه. محاكاة وفق سياسة Mazen التعليمية (12%، نسبة التزامات 35%)؛ ليست عرضًا بنكيًا. البيانات المالية المحفوظة ليست إثبات دخل.')
    result['cashflow']=flow
    return result


def database_loan_offers(bank, review_key, values, quote_id):
    """Compare products against the owner's stored budget, reviewed identity and available cash."""
    import json
    from datetime import date
    from cryptography.fernet import Fernet
    from bankwise.agents.loans import advise, PROFILE_FIELDS
    bank.require_kyc()
    profile=stored_values(bank)
    missing=sorted(PROFILE_FIELDS-profile.keys())
    app=bank.session.scalar(select(OnboardingApplication).where(
        OnboardingApplication.user_id==bank.owner,OnboardingApplication.status=='active'))
    birth=None
    if app and app.encrypted_data and review_key:
        key=review_key.encode() if isinstance(review_key,str) else review_key
        raw=json.loads(Fernet(key).decrypt(app.encrypted_data)).get('fields',{}).get('birth_date')
        if raw: birth=date.fromisoformat(raw)
    if birth is None: missing.append('birth_date')
    if missing:
        return {'decision':'needs_data','can_apply':False,'missing':missing,
                'answer':'التقييم غير مكتمل: بعض بيانات الملف المالي أو الهوية غير مسجلة. هذا ليس رفضًا للقرض.'}
    args={k:profile[k] for k in PROFILE_FIELDS}
    args.update(amount=values['amount'],months=values['months'],loan_type=values.get('loan_type','personal'),priority=values.get('priority','lowest_total'))
    result=advise(args,bank.owner,quote_id)
    accounts=bank.session.scalars(select(DemoAccount).where(DemoAccount.owner_id==bank.owner,DemoAccount.status=='open')).all()
    balance=Decimal(sum(a.balance for a in accounts))/100
    age=advisor.age_on(birth,today())
    end_age=advisor.age_on(birth,advisor.add_months(today(),values['months']))
    common=[]
    if not advisor.MIN_AGE<=age<=advisor.MAX_AGE_APPLY: common.append('السن خارج الحدود المسموحة: من 21 إلى 60 سنة')
    if end_age>advisor.MAX_AGE_END: common.append('السن عند نهاية السداد يتجاوز 65 سنة')
    if not accounts: common.append('لا يوجد حساب مفتوح')
    if bank.session.scalar(select(DemoLoan.id).where(DemoLoan.owner_id==bank.owner,DemoLoan.status=='pending_review').limit(1)):
        common.append('يوجد طلب قرض قيد المراجعة')
    for offer in result['offers']:
        offer['reasons']+=common
        if Decimal(offer['upfront_fee'])>balance: offer['reasons'].append('الرصيد المتاح لا يغطي الرسوم المقدمة')
        offer['eligible']=not offer['reasons']
    field='monthly_payment' if args['priority']=='lowest_monthly' else 'total_repayment'
    eligible=[o for o in result['offers'] if o['eligible']]
    rec=min(eligible,key=lambda o:(Decimal(o[field]),o['policy_id'])) if eligible else None
    result.update(recommendation=rec,status='offers_ready' if rec else 'no_match',
        source='database_profile_and_reviewed_identity',database_bound=True,
        customer_snapshot={'age':age,'available_balance':money(balance),**{k:profile[k] for k in PROFILE_FIELDS}},
        answer=(f"العرض الأنسب: {rec['policy_id']}، القسط الشهري {rec['monthly_payment']} جنيه، وإجمالي السداد {rec['total_repayment']} جنيه."
                if rec else 'لا يوجد عرض مناسب للمبلغ والمدة المطلوبين. أسباب استبعاد كل عرض موضحة في الجدول.'))
    result['profile']['source']='saved_customer_profile'
    return result
