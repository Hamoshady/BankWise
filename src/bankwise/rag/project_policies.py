"""Reviewed demo rules shared by the policy screen and assistant answers.

External bank questions remain in the external-source RAG library. Product numbers
come from the same policy provider used by the loan comparison engine.
"""
from decimal import Decimal
from bankwise.rag.arabic import normalize
from bankwise.agents.loans import policies, KINDS
from bankwise.agents.banking import DemoBanking

VERSION = 'sam-bank-2026-12-15'
NOTICE = 'سياسات SAM-BANK التجريبية داخل مشروع التخرج؛ ليست شروط بنك حقيقي أو عرض تمويل.'


def catalog():
    loan_rows = policies()
    table = ['| النوع | أقل دخل شهري | مبلغ القرض | مدة السداد | الفائدة السنوية المتناقصة A / B / C |',
             '|---|---:|---|---|---|']
    for kind, label in KINDS.items():
        rows = [r for r in loan_rows if r['loan_type'] == kind]
        row = rows[0]
        rates = ' / '.join(f"{Decimal(r['annual_rate'])*100:g}%" for r in rows)
        table.append(f"| {label} | {row['min_income']:,} جنيه | {row['min_amount']:,}–{row['max_amount']:,} جنيه | {row['min_months']}–{row['max_months']} شهر | {rates} |")
    fees = '، '.join(f"{r['bank']}: {Decimal(r['fee_rate'])*100:g}%" for r in loan_rows if r['loan_type']=='personal')
    dti = '، '.join(f"{r['bank']}: {Decimal(r['max_dti'])*100:g}%" for r in loan_rows if r['loan_type']=='personal')
    topics = [
        {'id':'account_opening', 'title':'شروط فتح حساب', 'question':'ما شروط فتح حساب في SAM-BANK؟', 'content':
         'لفتح حساب شخصي بالجنيه المصري في المشروع:\n\n'
         '- السن 21 سنة فأكثر، وبطاقة رقم قومي سارية.\n'
         '- تأكيد رقم الموبايل بكود OTP، ورفع صور وجهي البطاقة ومراجعة بيانات الهوية والعنوان والمهنة.\n'
         '- استكمال بيانات الطلب والصورة الشخصية وبيانات الدخول، ثم إرسال الطلب لمراجعة المسؤول. قراءة OCR وحدها ليست موافقة على الطلب.\n'
         '- بعد الموافقة يُفتح الحساب برصيد صفر؛ لا يشترط التطبيق إيداعًا افتتاحيًا ولا يخصم رسوم فتح.\n'
         '- العميل الموثق يستطيع فتح حساب إضافي من إدارة الحسابات بعد مراجعة العملية وتأكيد OTP، بحد أقصى 5 حسابات مفتوحة.\n'
         '- لا توجد مدة موافقة مضمونة داخل التطبيق؛ حالة الطلب تحددها المراجعة. اختيار غرض عملة أجنبية لا يفتح حسابًا بعملة أجنبية.'},
        {'id':'account_closure', 'title':'شروط قفل حساب', 'question':'ما شروط قفل الحساب في SAM-BANK؟', 'content':
         'لإغلاق أو قفل حساب في المشروع:\n\n'
         '- يجب أن تكون الهوية موثقة، والحساب مفتوحًا ومملوكًا للمستخدم الحالي.\n'
         '- يجب أن يكون رصيد الحساب صفرًا.\n'
         '- لا يُسمح بالإغلاق عند وجود طلب قرض قيد المراجعة أو قرض نشط أو معتمد أو مصروف باسم العميل.\n'
         '- راجع حالة الحساب من إدارة الحسابات، ثم اطلب الإغلاق وراجع العملية وأكدها بكود OTP. يتم فحص الشروط مرة أخرى عند التنفيذ.\n'
         '- لا تُخصم رسوم إغلاق في المحاكاة. بعد نجاح التأكيد تتحول الحالة إلى مغلق؛ لا توجد إعادة تفعيل للحساب نفسه في الواجهة.\n'
         '- السؤال عن شروط الإغلاق لا يغلق الحساب ولا ينقل الرصيد تلقائيًا.'},
        {'id':'loans', 'title':'شروط القروض', 'question':'ما شروط القروض المتاحة في SAM-BANK؟', 'content':
         'المشروع يقارن قروضًا افتراضية من Bank A وBank B وBank C: سيارة، شخصي، عقاري، تعليم، ومشروع.\n\n'
         '- يلزم توثيق الهوية وحساب مفتوح؛ السن من 21 إلى 60 عند التقديم، ولا يتجاوز 65 عند نهاية السداد.\n'
         '- حدّث الدخل الشهري والأقساط القائمة ومصروفات المعيشة والاحتياطي في ملفك المالي. هذه بيانات مصرح بها وليست إثبات دخل مصرفيًا.\n'
         '- القسط يجب أن يناسب المتاح بعد المصروفات والأقساط والاحتياطي. نسب إجمالي الأقساط إلى الدخل: '+dti+'.\n'
         '- الرصيد المتاح يجب أن يغطي الرسوم المقدمة، ولا يُقبل طلب جديد مع وجود طلب قرض قيد المراجعة.\n\n'+ '\n'.join(table)+
         '\n\nالرسوم المقدمة حسب البنك: '+fees+'. الفائدة سنوية على الرصيد المتناقص، وحساب القسط يتم بخدمة الحسابات في المشروع.\n\n'
         'من صفحة القروض اختار النوع والمبلغ والمدة، قارن العروض، ثم اختار العرض وأكد الطلب بـOTP. النتيجة طلب قيد المراجعة فقط؛ لا يُصرف مبلغ القرض ولا تُخصم رسومه بمجرد إرسال الطلب.'},
        {'id':'service_fees', 'title':'رسوم الخدمات', 'question':'ما رسوم الخدمات في SAM-BANK؟', 'content':
         '| الخدمة | التكلفة في النسخة الحالية |\n|---|---|\n'
         '| فتح أو قفل الحساب | لا تُخصم رسوم |\n'
         '| التحويل الداخلي | لا تُخصم رسوم؛ يُخصم مبلغ التحويل فقط |\n'
         '| عرض كشف الحساب وتنزيل PDF | لا تُخصم رسوم |\n'
         '| المساعد الذكي والمستشار المالي والاستعلام عن السياسات | لا تُخصم رسوم داخل التطبيق |\n'
         '| إصدار الكروت الافتراضية | لا تُخصم رسوم إصدار؛ الحد الائتماني ليس رصيدًا مضافًا للحساب |\n'
         '| عروض التقسيط التجريبية | صفر مقدم وفوائد ومصاريف إدارية؛ يُخصم القسط الأول عند تأكيد الشراء |\n'
         '| القروض الافتراضية | رسوم مقدمة حسب البنك: '+fees+'؛ تظهر في المقارنة وإجمالي التكلفة، ولا تُخصم عند إرسال طلب المراجعة |\n\n'
         f'التحويلات داخل المحاكاة فقط. الحد اليومي المطبق للإرسال {DemoBanking.DAILY_LIMIT/100:,.0f} جنيه، وهذا حد استخدام وليس رسم خدمة.\n\n'
         'لا يطبق المشروع خصم صيانة دورية للحساب. رسوم ATM والتحويل الدولي والتأخر والسداد المبكر للقرض غير منفذة في هذه النسخة؛ لا تُعتبر مجانية في بنك حقيقي.'},
    ]
    return {'version':VERSION, 'notice':NOTICE, 'topics':topics}


def matching_topics(question):
    text = normalize(question).lower()
    # Keep named external products within their official-source library.
    if any(name in text for name in ('cib', 'بدايه', 'التجاري الدولي', 'classic', 'كلاسيك')):
        return []
    selected = []
    if any(word in text for word in ('فتح', 'افتح', 'opening', 'open account')):
        selected.append('account_opening')
    if any(word in text for word in ('قفل', 'اغلاق', 'اقفل', 'closing', 'close account', 'closure')):
        selected.append('account_closure')
    if any(word in text for word in ('قرض', 'قروض', 'loan', 'تمويل')):
        selected.append('loans')
    if any(word in text for word in ('رسوم', 'مصاريف', 'تكلفه', 'fees', 'charges')):
        selected.append('service_fees')
    return [topic for topic in catalog()['topics'] if topic['id'] in selected]


def answer(question):
    topics = matching_topics(question)
    if not topics:
        return None
    return {'answer': NOTICE+'\n\n'+'\n\n'.join('### '+p['title']+'\n\n'+p['content'] for p in topics),
            'mode':'project_policy', 'citations':[
                {'source':'SAM-BANK · '+p['title'], 'chunk_id':VERSION+':'+p['id'],
                 'score':1.0, 'excerpt':p['content'], 'reviewed_at':'2026-12-15'} for p in topics]}
