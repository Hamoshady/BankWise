"""Persisted goal-first advisory dialogue. Deterministic amounts; no generated rates."""
import re
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
from sqlalchemy import select
from bankwise.agents import finance, advisor_sources
from bankwise.agents.customer_finance import declared_values, automatic_values
from bankwise.database.models import DemoAccount
from bankwise.core.errors import InvalidInputError

D=Decimal

def amount(text):
    match=re.fullmatch(r'\s*'+finance.AMOUNT+r'\s*(?:جنيه|egp)?\s*',finance.normalized(text))
    if not match:return None
    return finance.parse_amount(*match.groups())


def bounded(value):
    number=D(str(value))
    if not number.is_finite() or not 0<=number<=100000000:raise InvalidInputError()
    return finance.money(number)


def balance(bank):
    bank.require_kyc()
    return finance.money(D(sum(bank.session.scalars(select(DemoAccount.balance).where(
        DemoAccount.owner_id==bank.owner,DemoAccount.status=='open'))))/100)


def compare_products(rows, values, principal):
    output=[]
    for raw in rows:
        row=deepcopy(raw); reasons=[]
        if not row['fresh']:reasons.append('المصدر يحتاج إعادة تحقق؛ لا يُستخدم العائد في الحساب')
        if not row['available']:reasons.append('غير متاح للاكتتاب حسب آخر مصدر')
        if row['term_months']>values['months']:reasons.append('مدة الربط أطول من موعد الهدف')
        if row.get('minimum') is not None and principal<D(row['minimum']):reasons.append('المبلغ المخصص أقل من الحد الأدنى')
        if row['kind'] in ('variable','fund') and values.get('risk')=='low':reasons.append('العائد متغير ولا يطابق تفضيلك للعائد الثابت')
        if values.get('liquidity')=='needed' and row['term_months']:reasons.append('تحتاج سيولة قبل الاستحقاق')
        if row.get('annual_rate') is None:reasons.append('لا يوجد عائد شخصي موثق لحساب توقع رقمي')
        row['reasons']=reasons;row['gross_interest']=None;row['scenario_total']=None
        # Only a fixed, verified rate, held to full maturity; no made-up reinvestment/rollover.
        if not reasons and row['kind']=='fixed':
            invested=(principal/D(row.get('multiple','1'))).to_integral_value(rounding='ROUND_FLOOR')*D(row.get('multiple','1'))
            row['invested_principal']=finance.money(invested)
            row['gross_interest']=finance.money(invested*D(row['annual_rate'])/100*D(row['term_months'])/12)
            row['scenario_total']=finance.money(principal+D(values['monthly_saving'])*values['months']+D(row['gross_interest']))
        output.append(row)
    return output


def projection(values, current_balance, products):
    reserve=D(values.get('emergency_buffer','0'))
    available=max(D(0),D(current_balance)-reserve)
    principal=min(D(values['allocation']),available)
    saving=D(values['monthly_saving']); months=values['months'];target=D(values['target'])
    total=principal+saving*months;gap=max(D(0),target-total)
    required=(max(D(0),target-principal)/months).quantize(D('.01'),rounding=ROUND_CEILING)
    duration=int((max(D(0),target-principal)/saving).to_integral_value(rounding=ROUND_CEILING)) if saving>0 else None
    return {'current_balance':current_balance,'allocated_balance':finance.money(principal),
        'allocation_reduced':principal<D(values['allocation']),'monthly_income':values.get('monthly_income'),
        'monthly_expenses':values.get('monthly_expenses'),'monthly_saving':finance.money(saving),
        'months':months,'target':finance.money(target),'projected_total':finance.money(total),
        'gap':finance.money(gap),'required_monthly':finance.money(required),'months_without_returns':duration,
        'products':compare_products(products,values,principal),
        'milestones':[{'month':m,'amount':finance.money(principal+saving*m)} for m in sorted({months,*range(6,months,6)})],
        'as_of':finance.today().isoformat(),'assumptions':'الأساس بلا عوائد: المبلغ الذي خصصته + الادخار الشهري × المدة. أسعار السيارات قد تتغير؛ الترخيص والتأمين والصيانة غير مشمولة. لا يتم حجز أو تحويل أموال.'}


def advance(bank, previous, message, car_search=None, product_source=None):
    car_search=car_search or advisor_sources.search_cars;product_source=product_source or advisor_sources.products
    state=deepcopy(previous or {})
    text=finance.normalized(message); waiting=state.get('waiting');values=state.setdefault('values',{})
    current=balance(bank)
    if not state.get('initialized'):
        declared=declared_values(bank);automatic=automatic_values(bank)
        values.update({k:v for k,v in declared.items() if k in {'monthly_income','monthly_expenses','emergency_buffer'}})
        if {'monthly_income','monthly_expenses'}<=automatic.keys():
            values.update({k:automatic[k] for k in ('monthly_income','monthly_expenses')});state['budget_source']='classified_ledger'
        else:state['budget_source']='declared_profile' if values else 'missing'
        state['initialized']=True
    def finish(answer, waiting=None, **extra):
        state.update(waiting=waiting,current_balance=current,**extra)
        state['answer']=answer
        state['messages']=[*state.get('messages',[]),{'role':'user','content':message},{'role':'assistant','content':answer}][-100:]
        return state
    parsed=finance.extract_arguments(message)
    for field in ('monthly_income','monthly_expenses'):
        if field in parsed:
            values[field]=bounded(parsed[field]);state['budget_source']='customer_confirmed'
            if field=='monthly_expenses':state['expenses_inferred']=False
    if 'months' in parsed:
        if not 1<=parsed['months']<=360:return finish('اختار مدة من شهر إلى 360 شهر.','months')
        values['months']=parsed['months']
    save_match=re.search(r'(?:بقدر\s+)?(?:اوفر|احوش|ادخر|ادخار(?:ي)?|monthly saving)\s*'+finance.AMOUNT+r'\s*(?:جنيه\s*)?(?:كل شهر|شهريا|في الشهر|monthly)',text)
    if save_match:values['monthly_saving']=bounded(finance.parse_amount(*save_match.groups()))
    price_match=re.search(r'(?:ميزانيتي|ميزانيه|ميزانية|بسعر|سعرها|هدف(?:ي)?|target)\s*'+finance.AMOUNT,text)
    if parsed.get('goal_amount') and not save_match and not state.get('goal_kind')=='car':
        values['target']=bounded(parsed['goal_amount']);state['target_source']='customer_estimate'
    if price_match:values['target']=bounded(finance.parse_amount(*price_match.groups()));state['target_source']='customer_estimate'
    single=amount(message)
    if single is not None:
        fields={'target':'target','budget':'target','income':'monthly_income','saving':'monthly_saving','expenses':'monthly_expenses','allocation':'allocation'}
        if waiting in fields:values[fields[waiting]]=bounded(single)
        elif waiting=='months':
            if not 1<=D(single)<=360 or D(single)!=int(D(single)):return finish('اكتب عدد شهور صحيح من 1 إلى 360.','months')
            values['months']=int(D(single))
    if 'monthly_saving' in values and 'monthly_income' in values and ('monthly_expenses' not in values or state.get('expenses_inferred')):
        if D(values['monthly_saving'])>D(values['monthly_income']):return finish('الادخار أكبر من الدخل؛ وضّح المصروفات أو صحح الادخار الشهري.','saving')
        values['monthly_expenses']=finance.money(D(values['monthly_income'])-D(values['monthly_saving']))
        state['expenses_inferred']=True
    if {'monthly_income','monthly_expenses'}<=values.keys():
        surplus=max(D(0),D(values['monthly_income'])-D(values['monthly_expenses']))
        if 'monthly_saving' in values and D(values['monthly_saving'])>surplus:
            return finish('المبلغ المقترح للادخار يتجاوز فائض الميزانية. تقدر تخصص كام شهريًا بعد كل المصروفات والأقساط؟','saving')
    # Resolve a selection only against prices obtained by the server in this conversation.
    selected=None
    if text.startswith('اختار ') or text.startswith('choose '):
        selected=next((c for c in state.get('cars',[]) if c['id'] in text or finance.normalized(c['name']) in text),None)
        if selected and selected.get('price'):
            values['target']=selected['price'];state['selected_car']=selected;state['target_source']='manufacturer_quote'
        elif selected:return finish('لم أتمكن من قراءة سعر موثوق لهذا الموديل. اختار موديلًا آخر أو اكتب ميزانية تقريبية.','target')
    key=next((k for k,(_,_,aliases) in advisor_sources.CARS.items() if any(finance.normalized(a) in text for a in aliases)),None)
    is_car=state.get('goal_kind')=='car' or key or re.search(r'عربيه|سياره|سيارة|\bcar\b',text)
    if is_car:state['goal_kind']='car'
    explore=bool(re.search(r'ساعدني|استكشف|ابحث|دور|خيارات|اختيارات|explore|search',text))
    if is_car and (key or explore) and not selected:
        cars=car_search(key);state['cars']=cars
        valid=[c for c in cars if c.get('price')]
        if valid:
            lines=['دي أسعار البداية للسيارات الجديدة اللي قدرت أقرأها من مواقع الشركات الآن. البحث محدود بالمصادر المتصلة، وليس مسحًا لكل السوق:']
            lines += [f"- {c['name']}: {D(c['price']):,.0f} جنيه — {c['trim']}." for c in valid]
            lines.append('اختار العربية من الأزرار، أو اكتب «اختار sunny» مثلًا. السعر بداية للهدف؛ نراجع الفئة ومصاريف الشراء قبل القرار.')
            return finish('\n\n'.join(lines),'car_choice',cars=cars)
        return finish('المصادر لم تُرجع أسعارًا قابلة للتحقق الآن. مش هخمن سعر. ممكن تكتب ميزانية تقريبية للهدف، أو تعيد البحث لاحقًا.','target',cars=cars)
    if is_car and 'target' not in values:
        if waiting=='model' or re.search(r'لسه|اقتصادي|مش عارف',text):
            return finish('تحب تحدد ميزانية تقريبية للعربية، ولا أساعدك نستكشف موديلات وأسعار من مواقع الشركات؟','budget')
        if waiting in ('budget','car_choice','target'):
            return finish('اكتب «ساعدني أختار» للبحث عن موديلات، أو اكتب ميزانية تقريبية بالجنيه.','budget')
        return finish('تمام، هل عندك عربية معينة في بالك ولا لسه بتحدد النوع؟','model')
    if not is_car and 'target' not in values:
        return finish('تحب تحقق إيه وإمتى؟ لو هدفك عربية اكتب نوعها أو «عايز عربية بعد سنتين». ولو هدف آخر اكتب قيمته التقريبية والمدة.','target')
    if D(values['target'])<=0:return finish('قيمة الهدف لازم تكون أكبر من صفر. ميزانيتك التقريبية كام؟','target')
    if 'months' not in values:return finish('حابب توصل للهدف بعد قد إيه؟ مثلًا «بعد سنتين» أو عدد الشهور.','months')
    if 'monthly_income' not in values:return finish(f'رصيد حساباتك المفتوحة {D(current):,.2f} جنيه، قرأته من البنك. دخلك الشهري المعتاد كام؟','income')
    if 'monthly_expenses' not in values and 'monthly_saving' not in values:
        return finish('بتقدر توفّر كام كل شهر بعد مصاريفك وأقساطك؟ أو اكتب «مصاريفي ...».','saving')
    if 'monthly_saving' not in values:
        surplus=D(values['monthly_income'])-D(values['monthly_expenses'])
        if surplus<=0:return finish('ميزانيتك الحالية مفيهاش فائض للادخار. صحح الدخل أو المصروفات لو اتغيروا؛ مش هفترض تخفيضات أو عائد يعالج العجز.','saving')
        return finish(f'حسب الميزانية المتاحة، الفائض {surplus:,.2f} جنيه شهريًا. تحب تخصص كام منه للهدف؟','saving')
    if waiting=='allocation' and re.search(r'كل|كله|المتاح|all',text):
        values['allocation']=finance.money(max(D(0),D(current)-D(values.get('emergency_buffer','0'))))
    if 'allocation' not in values:
        return finish(f"رصيدك الحالي {D(current):,.2f} جنيه. هتخصص كام منه للهدف؟ اكتب مبلغًا، أو «كل المتاح»، أو 0 للحفاظ على الرصيد. احتياطي الطوارئ المسجل {D(values.get('emergency_buffer','0')):,.2f} جنيه هيفضل خارج الخطة.",'allocation')
    available=max(D(0),D(current)-D(values.get('emergency_buffer','0')))
    if D(values['allocation'])>available and waiting=='allocation':
        values.pop('allocation');return finish(f'المتاح بعد الاحتياطي {available:,.2f} جنيه. اختار مبلغًا في حدود المتاح.','allocation')
    if waiting=='risk':
        if re.search(r'ثابت|منخفض|محافظ|امان|مخاطر قليله|low',text):values['risk']='low'
        elif re.search(r'متغير|تقبل|اعلي|عالي|variable',text):values['risk']='variable'
    if 'risk' not in values:return finish('تفضّل عائد ثابت ومخاطر أقل، ولا تقبل عائدًا متغيرًا؟','risk')
    if waiting=='liquidity':
        if re.search(r'مش محتاج|لا احتاج|لحد|استني|نهاية|نهايه|no',text):values['liquidity']='hold'
        elif re.search(r'محتاج|ايوه|نعم|سيوله|yes',text):values['liquidity']='needed'
    if 'liquidity' not in values:return finish('ممكن تحتاج الفلوس قبل موعد الهدف؟ اكتب «محتاج سيولة» أو «أقدر أستنى لحد النهاية».','liquidity')
    result=projection(values,current,product_source());state['plan']=result
    answer=(f"خطتك خلال {values['months']} شهر: دخلك {D(values['monthly_income']):,.0f} ومصروفاتك {D(values['monthly_expenses']):,.0f} جنيه، وهتدخر {D(values['monthly_saving']):,.0f} شهريًا.\n\n"
        f"من رصيدك الفعلي خصصنا حسابيًا {D(result['allocated_balance']):,.0f} جنيه. المتوقع بدون عوائد {D(result['projected_total']):,.0f} جنيه مقابل هدف {D(result['target']):,.0f}.\n\n")
    if D(result['gap']):
        answer+=f"الفجوة {D(result['gap']):,.0f} جنيه. للوصول في نفس المدة تحتاج {D(result['required_monthly']):,.2f} شهريًا. "
        if result['months_without_returns'] is not None:answer+=f"بالادخار الحالي تحتاج تقريبًا {result['months_without_returns']} شهر، أو تختار هدفًا أقل تكلفة. "
    else:answer+='الادخار الحالي يغطي الهدف حسابيًا بدون الاعتماد على عائد استثماري. '
    answer+='\n\nقارنت منتجات CIB كمصدر بحث خارجي للمشروع. راجع الجدول: أي منتج مدته أطول من هدفك مستبعد من حساب الوصول، والعائد المتغير لا يُعامل كأنه مضمون.\n\nالخطوة العملية: خصص مبلغ الادخار شهريًا، احتفظ بالطوارئ، وراجع السعر والتقدم كل 3 شهور. تقدر تعدّل الخطة بكتابة «مصاريفي ...» أو «بعد 3 سنوات».'
    return finish(answer,None)
