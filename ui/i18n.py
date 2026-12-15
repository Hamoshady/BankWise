"""UI translation catalogue; API identifiers and stored values stay language neutral."""
import streamlit as st

EN = {'نظرة عامة': 'Overview',
 'المساعد الذكي': 'Smart assistant',
 'التحويلات': 'Transfers',
 'القروض': 'Loans',
 'إدارة الحسابات': 'Accounts',
 'المعرفة والسياسات': 'Knowledge and policies',
 'سجل العمليات': 'Activity log',
 'التخطيط والادخار': 'Financial planning and savings',
 'إدارة العملاء': 'Customer management',
 'طلبات فتح الحساب': 'Account applications',
 'إيداع تجريبي': 'Demo deposit',
 'خدماتك': 'Services',
 'التنقل': 'Navigation',
 'تسجيل الخروج': 'Sign out',
 'استكمال طلب سابق': 'Resume an earlier request',
 'اعرض آخر طلباتي': 'Show my recent requests',
 'فتح الطلب': 'Open request',
 'معرّف المحادثة': 'Conversation ID',
 'اسم المستخدم': 'Username',
 'كلمة المرور': 'Password',
 'تأكيد كلمة المرور': 'Confirm password',
 'دخول إلى حسابي  ←': 'Sign in  →',
 'إنشاء حساب جديد': 'Create an account',
 'نسيت كلمة المرور؟': 'Forgot password?',
 'العودة لتسجيل الدخول': 'Back to sign in',
 'استعادة كلمة المرور': 'Reset password',
 'رقم الموبايل المسجّل': 'Registered mobile number',
 'إرسال كود الاستعادة': 'Send reset code',
 'كلمة المرور الجديدة': 'New password',
 'تأكيد كلمة المرور الجديدة': 'Confirm new password',
 'تغيير كلمة المرور': 'Change password',
 'رمز التحقق · 6 أرقام': 'Verification code · 6 digits',
 'كود التسجيل · 6 أرقام': 'Registration code · 6 digits',
 'تأكيد وتسجيل الدخول  ←': 'Verify and sign in →',
 'إرسال رمز جديد': 'Resend code',
 'العودة': 'Back',
 'رقم الموبايل المصري': 'Egyptian mobile number',
 'إرسال كود التسجيل': 'Send registration code',
 'تأكيد الموبايل والمتابعة': 'Verify phone and continue',
 'طلب فتح حساب': 'Apply for an account',
 'متابعة طلب فتح الحساب': 'Track your application',
 'خطوات التسجيل': 'Registration steps',
 'رفع البطاقة': 'Upload ID card',
 'مراجعة البيانات': 'Review details',
 'بيانات الدخول': 'Sign-in credentials',
 'تقديم الطلب': 'Submit application',
 'التحقق بالكاميرا': 'Camera verification',
 'وش البطاقة': 'ID card front',
 'ظهر البطاقة': 'ID card back',
 'استخراج بيانات البطاقة': 'Read ID card',
 'الاسم الكامل': 'Full name',
 'الرقم القومي · 14 رقمًا': 'National ID · 14 digits',
 'تاريخ الميلاد': 'Date of birth',
 'النوع': 'Gender',
 'ذكر': 'Male',
 'أنثى': 'Female',
 'العنوان': 'Address',
 'المهنة': 'Occupation',
 'تاريخ انتهاء البطاقة': 'ID expiry date',
 'البريد الإلكتروني': 'Email',
 'الحالة الوظيفية': 'Employment status',
 'مصدر الدخل': 'Income source',
 'الغرض من فتح الحساب': 'Account purpose',
 'مصروفات يومية': 'Daily expenses',
 'ادخار': 'Savings',
 'تحويل راتب': 'Salary transfer',
 'عملة أجنبية': 'Foreign currency',
 'النشاط الشهري المتوقع': 'Expected monthly activity',
 'دولة / دول الإقامة الضريبية': 'Country/countries of tax residence',
 'حفظ البيانات والمتابعة': 'Save and continue',
 'حفظ بيانات الدخول': 'Save sign-in credentials',
 'تقديم طلب فتح الحساب': 'Submit account application',
 'تحديث حالة الطلب': 'Refresh status',
 'إلغاء الطلب': 'Cancel application',
 'إلغاء طلب فتح الحساب': 'Cancel account application',
 'بدء طلب جديد بنفس الرقم': 'Start again with the same number',
 'موظف': 'Employed',
 'عمل حر': 'Self-employed',
 'طالب': 'Student',
 'متقاعد': 'Retired',
 'بدون عمل': 'Unemployed',
 'مسودة': 'Draft',
 'قيد المراجعة': 'Under review',
 'مطلوب استكمال بيانات': 'More information required',
 'مرفوض': 'Rejected',
 'الحساب مفعّل': 'Account activated',
 'ملغي': 'Cancelled',
 'انتهت صلاحية الطلب': 'Application expired',
 'اسم المستخدم متاح': 'Username is available',
 'اسم المستخدم مستخدم بالفعل، جرّب اسمًا مختلفًا.': 'This username is already taken. Please try a different name.',
 'استخدم حروفًا إنجليزية وأرقامًا أو _ أو . أو -.': 'Use English letters, digits, underscores, dots or hyphens.',
 'بيانات البطاقة مستخرجة آليًا ولا يمكن تعديلها. لو فيها خطأ، ارفع صورًا أوضح ولا تكمل ببيانات غير صحيحة.': 'ID '
                                                                                                            'details '
                                                                                                            'are '
                                                                                                            'extracted '
                                                                                                            'automatically '
                                                                                                            'and '
                                                                                                            'cannot '
                                                                                                            'be '
                                                                                                            'edited. '
                                                                                                            'If '
                                                                                                            'anything '
                                                                                                            'is '
                                                                                                            'incorrect, '
                                                                                                            'upload '
                                                                                                            'clearer '
                                                                                                            'images '
                                                                                                            'before '
                                                                                                            'continuing.',
 'اختيار عملة أجنبية يعبّر عن الغرض فقط؛ الحساب المتاح حاليًا تجريبي بالجنيه.': 'Foreign currency is a stated '
                                                                                'purpose only; the available demo '
                                                                                'account is denominated in EGP.',
 '### صورة صاحب الحساب': '### Account holder photo',
 'افتح الكاميرا والتقط صورة الآن: إضاءة أمامية واضحة، الوجه كاملًا داخل الإطار، بدون نظارة شمسية أو قناع أو فلاتر، وشخص واحد فقط. لا تستخدم صورة شاشة أو صورة مطبوعة.': 'Enable '
                                                                                                                                                                        'your '
                                                                                                                                                                        'camera '
                                                                                                                                                                        'and '
                                                                                                                                                                        'take '
                                                                                                                                                                        'a '
                                                                                                                                                                        'photo '
                                                                                                                                                                        'now. '
                                                                                                                                                                        'Use '
                                                                                                                                                                        'clear '
                                                                                                                                                                        'front '
                                                                                                                                                                        'lighting, '
                                                                                                                                                                        'keep '
                                                                                                                                                                        'your '
                                                                                                                                                                        'entire '
                                                                                                                                                                        'face '
                                                                                                                                                                        'in '
                                                                                                                                                                        'frame, '
                                                                                                                                                                        'remove '
                                                                                                                                                                        'sunglasses '
                                                                                                                                                                        'and '
                                                                                                                                                                        'masks, '
                                                                                                                                                                        'use '
                                                                                                                                                                        'no '
                                                                                                                                                                        'filters, '
                                                                                                                                                                        'and '
                                                                                                                                                                        'include '
                                                                                                                                                                        'only '
                                                                                                                                                                        'one '
                                                                                                                                                                        'person. '
                                                                                                                                                                        'Do '
                                                                                                                                                                        'not '
                                                                                                                                                                        'photograph '
                                                                                                                                                                        'a '
                                                                                                                                                                        'screen '
                                                                                                                                                                        'or '
                                                                                                                                                                        'printed '
                                                                                                                                                                        'photo.',
 'تقديم بيانات مزورة أو انتحال هوية قد يعرضك للمساءلة القانونية. الصورة تُراجع مع البطاقة ولا تعني تحققًا آليًا من الهوية.': 'Submitting '
                                                                                                                             'forged '
                                                                                                                             'information '
                                                                                                                             'or '
                                                                                                                             'impersonating '
                                                                                                                             'someone '
                                                                                                                             'may '
                                                                                                                             'expose '
                                                                                                                             'you '
                                                                                                                             'to '
                                                                                                                             'legal '
                                                                                                                             'liability. '
                                                                                                                             'A '
                                                                                                                             'reviewer '
                                                                                                                             'compares '
                                                                                                                             'this '
                                                                                                                             'photo '
                                                                                                                             'with '
                                                                                                                             'the '
                                                                                                                             'ID; '
                                                                                                                             'it '
                                                                                                                             'is '
                                                                                                                             'not '
                                                                                                                             'automated '
                                                                                                                             'identity '
                                                                                                                             'verification.',
 'أوافق على التقاط صورتي وحفظها مشفرة لمراجعة الهوية وحذفها عند القرار النهائي': 'I consent to capturing and '
                                                                                 'storing my photo encrypted for '
                                                                                 'identity review and deleting it '
                                                                                 'after the final decision',
 'أرفض استخدام الكاميرا وألغي الطلب': 'Decline camera access and cancel application',
 'تجديد جلسة الكاميرا': 'Renew camera session',
 'لم يتم السماح بالكاميرا. تم إلغاء الطلب؛ اسمح بالكاميرا وابدأ التسجيل من جديد.': 'Camera access was not '
                                                                                   'granted. Your application was '
                                                                                   'cancelled. Enable the camera '
                                                                                   'and restart registration.',
 'صورة صاحب الحساب من الكاميرا': 'Account holder camera photo',
 'راجعت صورة الكاميرا مقابل صورة البطاقة وتأكدت من تطابق صاحب الطلب': 'I compared the camera photo with the ID '
                                                                      'portrait and confirmed the applicant '
                                                                      'matches',
 'أوافق على معالجة وحفظ صور البطاقة مشفّرة لمراجعة هذا الطلب': 'I consent to processing and encrypted storage of '
                                                               'my ID images for this application',
 'أقر بأن البيانات المدخلة صحيحة لأغراض طلب المحاكاة': 'I confirm these details are accurate for this demo '
                                                       'application',
 'راجعت بياناتي وأفهم أن هذا حساب محاكاة': 'I reviewed my details and understand this is a demo account',
 'أؤكد إلغاء الطلب وحذف مستنداته': 'I confirm cancellation and deletion of the application documents',
 'سماحيتي بالقرض': 'My loan allowance',
 'أهلية القرض': 'My loan allowance',
 'نوع القرض': 'Loan type',
 'سيارة': 'Car',
 'شخصي': 'Personal',
 'عقاري': 'Home',
 'تعليم': 'Education',
 'مشروع': 'Business',
 'مبلغ القرض · EGP': 'Loan amount · EGP',
 'مدة القرض بالشهور': 'Loan duration in months',
 'الأولوية': 'Priority',
 'أقل إجمالي سداد شامل الرسوم': 'Lowest total repayment including fees',
 'أقل قسط شهري': 'Lowest monthly instalment',
 'قارن العروض': 'Compare offers',
 'الدخل الشهري': 'Monthly income',
 'الأقساط الشهرية الحالية': 'Existing monthly instalments',
 'مصاريف المعيشة الشهرية': 'Monthly living expenses',
 'احتياطي الطوارئ الشهري': 'Monthly emergency buffer',
 'اختار العرض للتقديم': 'Select an offer to apply',
 'مراجعة العرض وتأكيده بالـOTP': 'Review offer and confirm with OTP',
 'القسط الشهري': 'Monthly instalment',
 'الرسوم المقدمة': 'Upfront fees',
 'إجمالي السداد': 'Total repayment',
 'مساعد التخطيط المالي والادخار': 'Financial planning and savings assistant',
 'الخدمة': 'Service',
 'ملخص الميزانية': 'Budget summary',
 'توقع رصيد نهاية الشهر': 'Forecast month-end balance',
 'خطة ادخار': 'Savings plan',
 'مراجعة هدف الادخار': 'Review savings goal',
 'هدف الادخار بالجنيه': 'Savings goal in EGP',
 'إجمالي المصروفات الشهرية شامل الأقساط والفواتير': 'Total monthly expenses including bills and instalments',
 'الدخل المستلم بالفعل هذا الشهر': 'Income already received this month',
 'إجمالي المبلغ المخصص فعلًا للهدف حتى الآن': 'Total actually set aside for this goal so far',
 'عدد الشهور المنقضية من مدة الهدف': 'Months elapsed since the goal began',
 'المدة بالشهور': 'Duration in months',
 'احسب الخطة': 'Calculate plan',
 'عرض النتيجة': 'Show result',
 'معرّف محادثة الهدف': 'Goal conversation ID',
 'مشتريات': 'Shopping',
 'خروجات ومطاعم': 'Dining and entertainment',
 'فواتير': 'Bills',
 'أقساط': 'Instalments',
 'إيجار': 'Rent',
 'احتياجات أساسية': 'Essentials',
 'أخرى': 'Other',
 'المتبقي للهدف': 'Remaining goal amount',
 'الفائض الشهري بعد التخفيضات': 'Monthly surplus after cuts',
 'العجز المتوقع عن الهدف': 'Projected goal shortfall',
 'رصيد نهاية الشهر التقديري': 'Estimated month-end balance',
 'توزيع المصروفات وتخفيضات تختارها بنفسك · اختياري': 'Expense categories and cuts you choose · optional',
 'مساعدك البنكي': 'Your banking assistant',
 'محادثة جديدة': 'New conversation',
 'اكتب سؤالك هنا…': 'Type your question…',
 'المساعد بيراجع طلبك…': 'The assistant is processing your request…',
 '### كمّل البيانات المطلوبة': '### Complete the missing details',
 '#### كمّل البيانات المطلوبة': '#### Complete the missing details',
 'متابعة الطلب': 'Continue request',
 'استكمال المحادثة لاحقًا': 'Resume this conversation later',
 'كيف عالج المساعد طلبك؟': 'How was your request handled?',
 'كشف الحساب': 'Account statement',
 'آخر السحوبات': 'Recent withdrawals',
 'آخر الإيداعات': 'Recent deposits',
 'تحليل الإنفاق': 'Spending analysis',
 'كشف PDF': 'PDF statement',
 'البحث في السياسات': 'Search policies',
 'حساب القسط': 'Calculate instalment',
 'حالة الهوية': 'Identity status',
 'شروط إغلاق الحساب': 'Account closure conditions',
 'تحويل مالي': 'Transfer',
 'فتح حساب': 'Open account',
 'إغلاق حساب': 'Close account',
 'طلب قرض': 'Loan application',
 'اختار حسابك': 'Select your account',
 'المستفيد': 'Beneficiary',
 'المبلغ بالجنيه': 'Amount in EGP',
 'الاحتفاظ بالميزانية في حسابك': 'Save budget to your account',
 'بياناتك المالية المحفوظة': 'Your saved financial profile',
 'حفظ الميزانية': 'Save budget',
 'تم حفظ الميزانية. المساعد سيستخدمها في محادثاتك القادمة.': 'Budget saved. The assistant will use it in future '
                                                             'conversations.',
 'تحديث بياناتي المالية': 'Update my financial profile',
 'نعم': 'Yes',
 'لا': 'No',
 'موافقة وتفعيل': 'Approve and activate',
 'رفض': 'Reject',
 'طلب استكمال': 'Request more information',
 'القرار': 'Decision',
 'سبب القرار': 'Decision reason',
 'تسجيل قرار الطلب': 'Record decision',
 'اختر الطلب': 'Select an application',
 'عرض طلب فتح الحساب': 'Show account application',
 'راجعت الصور والبيانات وأؤكد القرار': 'I reviewed the images and details and confirm this decision',
 'تمت مراجعة البيانات': 'Details reviewed',
 'صور البطاقة غير واضحة': 'ID images are unclear',
 'بيانات غير متطابقة': 'Inconsistent details',
 'البطاقة منتهية': 'ID card expired',
 'معلومات ناقصة': 'Missing information',
 'تم تغيير كلمة المرور. سجّل الدخول بالكلمة الجديدة.': 'Password changed. Sign in using your new password.',
 'لو اسم المستخدم والموبايل مطابقين، كود الاستعادة اتبعت للرقم المسجّل.': 'If the username and phone match, a '
                                                                          'reset code was sent to the registered '
                                                                          'number.',
 'تأكد من تطابق كلمتي المرور وطولهما 12 حرفًا على الأقل.': 'Passwords must match and contain at least 12 '
                                                           'characters.',
 'كود الاستعادة · 6 أرقام': 'Reset code · 6 digits',
 'عرض كود التجربة': 'Show demo code',
 'حساب محاكاة بالجنيه المصري · يبدأ بصفر بعد الموافقة · لا أموال حقيقية': 'Demo EGP account · starts at zero '
                                                                          'after approval · no real funds',
 '### 1 · رقم الموبايل': '### 1 · Mobile number',
 '### 2 · صور البطاقة': '### 2 · ID card images',
 '### 3 · مراجعة البيانات ومعلومات العميل': '### 3 · Review identity and customer details',
 '### 4 · بيانات الدخول': '### 4 · Sign-in credentials',
 '### 5 · مراجعة وتقديم الطلب': '### 5 · Review and submit',
 'ارفع صورًا واضحة تشمل البطاقة كاملة. تحفظ مشفّرة للمراجعة لمدة أقصاها 7 أيام، وتُحذف صورها عند القرار النهائي.': 'Upload '
                                                                                                                   'clear '
                                                                                                                   'images '
                                                                                                                   'showing '
                                                                                                                   'the '
                                                                                                                   'entire '
                                                                                                                   'card. '
                                                                                                                   'Images '
                                                                                                                   'are '
                                                                                                                   'encrypted '
                                                                                                                   'for '
                                                                                                                   'review '
                                                                                                                   'for '
                                                                                                                   'up '
                                                                                                                   'to '
                                                                                                                   '7 '
                                                                                                                   'days '
                                                                                                                   'and '
                                                                                                                   'deleted '
                                                                                                                   'at '
                                                                                                                   'the '
                                                                                                                   'final '
                                                                                                                   'decision.',
 'ارفع الصورتين ووافق على استخدامهما.': 'Upload both sides and consent to their use.',
 'جاري قراءة البطاقة بالموديل المحلي…': 'Reading your card with the local OCR model…',
 'المنتج المتاح: حساب شخصي تجريبي بالجنيه · الحد الأدنى للعمر 21 سنة كقاعدة للمحاكاة.': 'Available product: demo '
                                                                                        'personal EGP account · '
                                                                                        'minimum age 21 under the '
                                                                                        'demo rules.',
 'ستستخدم هذه البيانات لمتابعة طلبك. الحساب المالي لن يُنشأ الآن.': 'Use these credentials to track your '
                                                                    'application. A financial account will be '
                                                                    'created only after approval.',
 'اسم المستخدم 3–64 حرفًا إنجليزيًا أو رقمًا أو _ أو . أو -. كلمة المرور 12 حرفًا على الأقل.': 'Username: 3–64 '
                                                                                               'English letters, '
                                                                                               'digits, '
                                                                                               'underscores, dots '
                                                                                               'or hyphens. '
                                                                                               'Password: at '
                                                                                               'least 12 '
                                                                                               'characters.',
 'المراجعة يدوية. OCR لا يثبت الهوية. الحساب يبدأ بصفر بعد الموافقة.': 'Review is manual. OCR does not prove '
                                                                       'identity. The account starts at zero '
                                                                       'after approval.',
 'طلبك بانتظار مراجعة المسؤول. الخدمات البنكية غير متاحة حتى التفعيل.': 'Your application is waiting for staff '
                                                                        'review. Banking services are unavailable '
                                                                        'until activation.',
 'حسابك اتفعّل. سجّل الدخول من جديد لفتح الخدمات البنكية.': 'Your account is activated. Sign in again to access '
                                                            'banking services.',
 'وضع تجريبي — لم تُرسل رسالة SMS. هذا الاختبار لا يثبت ملكية الموبايل.': 'Demo mode — no SMS was sent. This test '
                                                                          'does not establish phone ownership.',
 'لا توجد طلبات تحتاج مراجعة.': 'No applications need review.',
 'لا توجد حسابات مفعّلة للإيداع.': 'No active accounts are available for deposits.',
 'العميل': 'Customer',
 'الحساب': 'Account',
 'الرصيد': 'Balance',
 'حالة الحساب': 'Account status',
 'إخفاء النتيجة': 'Hide result',
 'إخفاء الإشعار': 'Hide notification',
 'تأكيد التنفيذ': 'Confirm operation',
 'أؤكد تنفيذ العملية بعد مراجعة التفاصيل': 'I confirm the operation after reviewing its details',
 'تحديث': 'Refresh',
 'بحث': 'Search',
 'حفظ': 'Save',
 'إلغاء': 'Cancel',
 'مقارنة البنوك والتوصية': 'Bank comparison and recommendation',
 'حاسبة مستقلة': 'Standalone calculator',
 'مستشار القروض': 'Loan advisor',
 'احفظ ميزانيتك مرة واحدة. المساعد يقرأها من حسابك في كل محادثة.': 'Save your budget once. The assistant reads it '
                                                                   'from your account in each conversation.',
 'بيانات الدخول غير صحيحة أو الجلسة انتهت. سجّل الدخول مرة تانية.': 'Invalid credentials or expired session. '
                                                                    'Please sign in again.',
 'هذه الخدمة تحتاج تفعيلًا لحسابك أو مراجعة حالة الهوية.': 'This service requires account activation or identity '
                                                           'review.',
 'البيانات غير متاحة للحساب ده، أو كود التجربة لم يعد موجودًا.': 'Data is unavailable for this account or the '
                                                                 'demo code has expired.',
 'حالة العملية لا تسمح بالتنفيذ. راجع الرصيد والحدود، وأكّد أو ألغِ الطلب المعلق.': 'The operation cannot '
                                                                                    'proceed. Check the balance '
                                                                                    'and limits, and confirm or '
                                                                                    'cancel the pending request.',
 'راجع البيانات المدخلة: المبلغ ومعرّفات الحسابات والحقول المطلوبة.': 'Check the amount, account identifiers and '
                                                                      'required fields.',
 'حجم الملف أكبر من الحد المسموح.': 'The file exceeds the size limit.',
 'الخدمة غير متاحة حاليًا. حاول مرة أخرى بعد قليل.': 'Service temporarily unavailable. Try again shortly.',
 'الاتصال انقطع أو انتهت المهلة. راجع حالة العملية قبل إنشاء طلب جديد.': 'The connection was interrupted or timed '
                                                                         'out. Check the operation status before '
                                                                         'creating another request.',
 'رمز التحقق غير صحيح. حاول مرة تانية.': 'Incorrect verification code. Try again.',
 'انتهت صلاحية الرمز. اطلب رمزًا جديدًا.': 'Code expired. Request a new code.',
 'استهلكت محاولات التحقق. ابدأ تسجيل الدخول من جديد.': 'Verification attempts exhausted. Start again.',
 'تم استخدام هذا الرمز بالفعل. سجّل الدخول من جديد.': 'This code has already been used. Sign in again.',
 'قارن ١٥ منتجًا عبر Bank A وBank B وBank C. جميع البنوك والأسعار في هذه المقارنة افتراضية للتعليم.': 'Compare 15 '
                                                                                                      'products '
                                                                                                      'from Bank '
                                                                                                      'A, Bank B '
                                                                                                      'and Bank '
                                                                                                      'C. All '
                                                                                                      'banks and '
                                                                                                      'rates are '
                                                                                                      'fictional '
                                                                                                      'and '
                                                                                                      'educational.',
 'أدخل بياناتك المالية للمحاكاة؛ لا تُعتبر هذه البيانات إثبات دخل.': 'Enter your financial details for the '
                                                                     'simulation; they are not proof of income.',
 'لا يوجد عرض مطابق. عدّل المبلغ أو المدة أو راجع بياناتك ثم قارن من جديد.': 'No matching offer. Adjust the '
                                                                             'amount or duration, or review your '
                                                                             'profile, then compare again.',
 'المقارنة صالحة ١٥ دقيقة. اختيار العرض يفتح مراجعة التفاصيل؛ إنشاء الطلب يتطلب تأكيد OTP.': 'Comparison valid '
                                                                                             'for 15 minutes. '
                                                                                             'Selecting an offer '
                                                                                             'opens a review; '
                                                                                             'submitting requires '
                                                                                             'OTP confirmation.',
 'أدخل الدخل والمصروفات الشهرية المعتادة. الإيداعات والتحويلات في حسابك لا تحدد وحدها دخلك أو مشترياتك.': 'Enter '
                                                                                                          'your '
                                                                                                          'usual '
                                                                                                          'monthly '
                                                                                                          'income '
                                                                                                          'and '
                                                                                                          'expenses. '
                                                                                                          'Deposits '
                                                                                                          'and '
                                                                                                          'transfers '
                                                                                                          'alone '
                                                                                                          'do not '
                                                                                                          'establish '
                                                                                                          'salary '
                                                                                                          'or '
                                                                                                          'purchases.',
 'اكتب هدفك في المساعد الذكي أو استخدم النموذج. الحسابات بالجنيه، ولا يتم حجز أو تحويل فلوس.': 'Describe your '
                                                                                               'goal in the '
                                                                                               'assistant or use '
                                                                                               'the form. '
                                                                                               'Calculations use '
                                                                                               'EGP; no funds are '
                                                                                               'reserved or '
                                                                                               'transferred.',
 'التقدم حسب المبلغ الذي أكدته، وليس رصيد الحساب': 'Progress is based on the amount you confirmed, not your '
                                                   'account balance',
 'التخفيض لا يتجاوز مصروف الفئة. الفواتير والأقساط والإيجار والأساسيات محمية.': 'Cuts cannot exceed category '
                                                                                'spending. Bills, instalments, '
                                                                                'rent and essentials are '
                                                                                'protected.',
 'استخدم نفس محادثة الخطة الأصلية. المبلغ المدخر والشهور المنقضية إجماليان منذ بداية الهدف.': 'Use the original '
                                                                                              'goal conversation. '
                                                                                              'Savings and '
                                                                                              'elapsed months are '
                                                                                              'cumulative since '
                                                                                              'the goal began.',
 'معرّف المحادثة لمراجعة الهدف أو استكماله في المساعد الذكي:': 'Conversation ID for reviewing the goal or '
                                                               'continuing in the assistant:',
 'استخدم اسم المستخدم وكلمة المرور المخصصين لحسابك.': 'Use your account username and password.',
 'الأرصدة والتحويلات هنا تجريبية. رمز OTP المحلي لتجربة التأكيد فقط.': 'Balances and transfers are simulated. '
                                                                       'Local OTP codes are for demonstration '
                                                                       'only.',
 'الاسم': 'Name',
 'الاسم الأول': 'First name',
 'باقي الاسم': 'Remaining names',
 'الرقم القومي': 'National ID',
 'العنوان الأول': 'Address line 1',
 'العنوان الثاني': 'Address line 2',
 'تاريخ الانتهاء': 'Expiry date',
 'الميلاد': 'Date of birth',
 'انتهاء البطاقة': 'Card expiry',
 'العمل': 'Employment',
 'البريد': 'Email',
 'الإقامة الضريبية': 'Tax residency',
 'الغرض': 'Purpose',
 'النشاط المتوقع': 'Expected activity',
 'نوع الحساب': 'Account type',
 'أقل من 10,000 جنيه': 'Under 10,000 EGP',
 '10,000–50,000 جنيه': '10,000–50,000 EGP',
 'أكثر من 50,000 جنيه': 'Over 50,000 EGP',
 'أرسلنا كود التسجيل إلى الموبايل. صالح لمدة 5 دقائق و5 محاولات.': 'Registration code sent. Valid for 5 minutes '
                                                                   'and 5 attempts.',
 'لإعادة الإرسال، اضغط «إرسال كود التسجيل» بعد 60 ثانية. الكود الجديد يلغي القديم.': 'Resend after 60 seconds. A '
                                                                                     'new code replaces the old '
                                                                                     'code.',
 'لو عندك مسودة، استخدم نفس الرقم لاستكمالها بعد التحقق. لو أنشأت بيانات الدخول، يمكنك الدخول لمتابعة الطلب.': 'Use '
                                                                                                               'the '
                                                                                                               'same '
                                                                                                               'phone '
                                                                                                               'number '
                                                                                                               'to '
                                                                                                               'resume '
                                                                                                               'a '
                                                                                                               'draft. '
                                                                                                               'If '
                                                                                                               'you '
                                                                                                               'already '
                                                                                                               'created '
                                                                                                               'credentials, '
                                                                                                               'sign '
                                                                                                               'in '
                                                                                                               'to '
                                                                                                               'track '
                                                                                                               'your '
                                                                                                               'application.',
 'انتهت جلسة التسجيل. أكّد الموبايل مجددًا لاستكمال المسودة.': 'Registration session expired. Verify your phone '
                                                               'again to resume.',
 'راجع البيانات ثم وافق على الإقرار.': 'Review the details and accept the declaration.',
 'راجع التواريخ: العمر 21 سنة على الأقل والبطاقة غير منتهية. الصيغة YYYY-MM-DD.': 'Check the dates: minimum age '
                                                                                  '21 and an unexpired card. '
                                                                                  'Format YYYY-MM-DD.',
 'قراءة غير مكتملة أو غير مؤكدة — راجع مقابل البطاقة: ': 'Incomplete or uncertain OCR — compare with the card: ',
 '. يمكنك الرجوع لرفع صور أوضح. لا تعتمد على القيم المملوءة تلقائيًا دون مراجعة.': '. Upload clearer photos if '
                                                                                   'needed. Review all '
                                                                                   'automatically extracted '
                                                                                   'values.',
 'البيانات أو اسم المستخدم مستخدمون بالفعل، أو حالة الطلب تغيرت. راجع بياناتك وحدّث الطلب.': 'Details or username '
                                                                                             'already in use, or '
                                                                                             'application status '
                                                                                             'changed. Review and '
                                                                                             'refresh.',
 'الطلب السابق ملغي. يمكنك بدء طلب جديد بنفس الرقم بعد التحقق منه.': 'Previous application cancelled. Verify the '
                                                                     'same number to start again.',
 'العودة للتحقق': 'Back to verification',
 'انتهت مدة الاحتفاظ بالمسودة. ارجع لإنشاء حساب وأكّد نفس الموبايل لبدء الطلب مجددًا.': 'Draft expired. Start '
                                                                                        'registration and verify '
                                                                                        'the same phone again.',
 'بانتظار استكمال العميل وإعادة تقديم الطلب.': 'Waiting for the customer to complete and resubmit.',
 'التحقق الفعلي من الموبايل: ': 'Verified phone: ',
 'لا — تجربة محلية': 'No — local demonstration',
 'محفوظ': 'Saved',
 'حساب محفوظ': 'Saved account',
 'قراءة OCR الأصلية': 'Original OCR reading',
 'تجب مراجعة الهوية يدويًا': 'Manual identity review required',
 'العميل: ': 'Customer: ',
 'رقم الطلب: ': 'Application reference: ',
 'اسم المستخدم: ': 'Username: ',
 'الحساب: ': 'Account: ',
 'المبلغ: ': 'Amount: ',
 'أموال محاكاة فقط. كل إيداع يُسجّل في حركة الحساب مع هوية المسؤول وسبب الإيداع.': 'Simulated funds only. Each '
                                                                                   'deposit records the operator '
                                                                                   'and reason in the ledger.',
 'حساب العميل': 'Customer account',
 'سبب الإيداع التجريبي': 'Reason for simulated deposit',
 'مراجعة الإيداع': 'Review deposit',
 'إلغاء الإيداع': 'Cancel deposit',
 'تنفيذ الإيداع': 'Execute deposit',
 'أؤكد إضافة هذا المبلغ التجريبي إلى الحساب': 'I confirm adding this simulated amount to the account',
 'اكتب سبب الإيداع.': 'Enter a deposit reason.',
 'تم تسجيل الإيداع: ': 'Deposit recorded: ',
 'أكد مراجعة الطلب أولًا.': 'Confirm that you reviewed the application first.',
 'الموافقة تنشئ حسابًا بصفر. لا تعني هذه المراجعة تحققًا حكوميًا أو اعتمادًا بنكيًا حقيقيًا.': 'Approval creates '
                                                                                               'an account with '
                                                                                               'zero balance. '
                                                                                               'This is not '
                                                                                               'government '
                                                                                               'verification or '
                                                                                               'real bank '
                                                                                               'approval.',
 'اختر «تمت مراجعة البيانات» للموافقة، وسببًا آخر للاستكمال أو الرفض.': 'Choose “Details reviewed” to approve, or '
                                                                        'another reason to request information or '
                                                                        'reject.',
 'جديد هنا؟ إنشاء حساب': 'New here? Create an account',
 'عندي حساب · تسجيل الدخول': 'I have an account · Sign in',
 'اسم المستخدم الخاص بك': 'Your username',
 'اكتب اسم المستخدم وكلمة المرور.': 'Enter your username and password.',
 'ادخل إلى مساحتك الشخصية بأمان.': 'Sign in securely to your personal workspace.',
 'جلسة شخصية آمنة': 'Secure personal session',
 'حساباتك، معاملاتك، وخدماتك في مكان واحد.': 'Your accounts, transactions and services in one place.',
 '### أهلاً بيك في SAM-BANK': '### Welcome to SAM-BANK',
 '### أدخل رمز التحقق': '### Enter verification code',
 'أرسلنا رمز التحقق إلى رقم الهاتف المسجّل والموثّق لحسابك.': 'We sent a code to your registered, verified phone '
                                                              'number.',
 'وضع تجريبي — لم تُرسل رسالة SMS. اضغط زر OTP لعرض كود الاختبار.': 'Demo mode — no SMS was sent. Select OTP to '
                                                                    'view the test code.',
 'اكتب رمز التحقق المكوّن من 6 أرقام.': 'Enter the six-digit verification code.',
 'العودة إلى تسجيل الدخول': 'Back to sign in',
 'انتهت صلاحية الرمز. اطلب رمزًا جديدًا أو ارجع إلى تسجيل الدخول.': 'Code expired. Request a new code or return '
                                                                    'to sign in.',
 'جاري تسجيل الدخول…': 'Signing in…',
 'جاري التحقق…': 'Verifying…',
 'جاري إرسال رمز جديد…': 'Sending a new code…',
 'تم تسجيل الخروج.': 'Signed out.',
 'الجلسة انتهت. سجّل الدخول للمتابعة.': 'Session expired. Sign in to continue.',
 'انتهت الجلسة. سجّل الدخول مرة تانية.': 'Session expired. Sign in again.',
 'حسابك مفعّل. الخدمات المالية متاحة لك.': 'Your account is active. Financial services are available.',
 'حسابك غير مفعّل للخدمات المالية. تواصل مع المسؤول لمراجعة طلب فتح الحساب.': 'Financial services are not active. '
                                                                              'Contact the reviewer about your '
                                                                              'application.',
 'الخدمات المالية متاحة بعد الموافقة على طلب فتح الحساب.': 'Financial services become available after application '
                                                           'approval.',
 'طلبك قيد المراجعة. سيظهر قرار المسؤول هنا؛ لا تحتاج إلى إنشاء حساب جديد.': 'Application under review. The '
                                                                             'decision will appear here; you do '
                                                                             'not need another account.',
 'تابع طلب فتح الحساب مع المسؤول. الخدمات متاحة بعد الموافقة.': 'Follow up with the reviewer. Services are '
                                                                'available after approval.',
 'حدّث البيانات': 'Refresh details',
 'تحديث البيانات': 'Refresh details',
 'حالة الهوية في التطبيق: معتمدة': 'Identity status: approved in this app',
 'حالة الهوية: بانتظار المراجعة': 'Identity status: awaiting review',
 'حساباتك تحت إيدك': 'Your accounts at a glance',
 '### تحب تبدأ بإيه؟': '### What would you like to do?',
 '### أحدث المعاملات': '### Latest transactions',
 'آخر 100 معاملة في حسابك.': 'Latest 100 transactions in your account.',
 'لسه مفيش معاملات في الحساب ده. أي حركة جديدة هتظهر هنا.': 'No transactions yet. New activity will appear here.',
 'تعذر تحميل الأرصدة. لن نعرض أرقامًا قبل استلام البيانات من الخدمة.': 'Balances could not be loaded. Figures '
                                                                       'will appear after the service responds.',
 'إعادة محاولة تحميل البيانات': 'Retry loading',
 '↗  تحويل جديد': '↗  New transfer',
 '▤  استكشف القروض': '▤  Explore loans',
 '◈  اسأل المساعد': '◈  Ask the assistant',
 'الحسابات المفتوحة': 'Open accounts',
 'المعاملات المعروضة': 'Displayed transactions',
 'حسابات المحاكاة · EGP': 'Demo accounts · EGP',
 'حساب المستفيد': 'Beneficiary account',
 'الحساب المصدر': 'Source account',
 'مدة السداد بالشهور': 'Repayment duration in months',
 'الفائدة السنوية %': 'Annual interest %',
 'الفائدة السنوية المفترضة %': 'Assumed annual interest %',
 'معرّف المقارنة': 'Comparison ID',
 'نسخة المقارنة': 'Comparison version',
 'العرض المختار': 'Selected offer',
 'الترشيح: ': 'Recommendation: ',
 'قارن عروض القروض التجريبية': 'Compare simulated loan offers',
 'البنك': 'Bank',
 'العرض': 'Offer',
 'مطابق مبدئيًا': 'Preliminarily eligible',
 'أسباب الاستبعاد': 'Exclusion reasons',
 'إجمالي الفائدة': 'Total interest',
 'اختيار عرض قرض تجريبي': 'Select simulated loan offer',
 '٣ بنوك تجريبية · فوائد سنوية على الرصيد المتناقص · الرسوم تُدفع مقدمًا · لا يشمل التأمين أو الضرائب': '3 '
                                                                                                        'fictional '
                                                                                                        'banks · '
                                                                                                        'Reducing '
                                                                                                        'balance '
                                                                                                        'interest '
                                                                                                        '· '
                                                                                                        'Upfront '
                                                                                                        'fees · '
                                                                                                        'Insurance '
                                                                                                        'and '
                                                                                                        'taxes '
                                                                                                        'excluded',
 'الدخل والالتزامات مدخلة من المستخدم وغير موثقة. الأهلية مبدئية وليست موافقة أو صرفًا للأموال.': 'Income and '
                                                                                                  'commitments '
                                                                                                  'are '
                                                                                                  'self-reported '
                                                                                                  'and '
                                                                                                  'unverified. '
                                                                                                  'Eligibility is '
                                                                                                  'preliminary; '
                                                                                                  'no approval or '
                                                                                                  'disbursement.',
 'مسار المقارنة ومصادر السياسات التجريبية': 'Comparison process and simulated policy sources',
 'استرجاع TF-IDF بعد تصفية نوع القرض؛ القواعد والحسابات تنفذ بالكود.': 'Policy retrieval filters the loan type. '
                                                                       'Rules and calculations run '
                                                                       'deterministically.',
 'الفئة': 'Category',
 'المصروف الشهري': 'Monthly expense',
 'راجع أرقام الميزانية ثم أرسل التصحيح.': 'Review the budget figures and submit the correction.',
 'أدخل معرّف محادثة الهدف الأول.': 'Enter the original goal conversation ID.',
 'تاريخ التقدير: ': 'Estimate date: ',
 'مصروفات غير موزعة على التصنيفات: ': 'Unclassified expenses: ',
 'أوافق على تخفيض الجزء الاختياري من ': 'I approve reducing discretionary spending on ',
 ' شهريًا': ' monthly',
 'اسأل بالعربي. الإجابات من السياسات بتظهر معاها المصادر.': 'Ask in Arabic or English. Policy answers include '
                                                            'their sources.',
 'المساعد يفهم طلبك بالعربي، ويطلب أي تفاصيل ناقصة.': 'The assistant understands Arabic and English and asks for '
                                                      'missing details.',
 'اعرض كشف حسابي': 'Show my statement',
 'عايز أحوش ٥٠ ألف في ٦ شهور': 'I want to save 50,000 in 6 months',
 'ما شروط قفل الحساب؟': 'What are the account closure requirements?',
 'ما الحد اليومي لحساب بداية؟': 'What is the Bidaya account daily limit?',
 'إلغاء العملية': 'Cancel operation',
 'ألغيت العملية': 'Operation cancelled',
 'حوّل بثقة': 'Transfer with confidence',
 'حدّد الحساب والمستفيد، وبعدها راجع التفاصيل قبل تأكيد OTP.': 'Choose the accounts, then review the details '
                                                               'before OTP confirmation.',
 'الحد اليومي داخل التطبيق: 50,000 جنيه. التحويل بين حسابات التطبيق فقط.': 'Daily app limit: 50,000 EGP. '
                                                                           'Transfers are only between app '
                                                                           'accounts.',
 'اختار الحساب': 'Choose an account',
 'إلى مين؟': 'To whom?',
 'اختار حساب مستفيد متاح.': 'Choose an available beneficiary.',
 'لا يوجد مستفيد متاح الآن.': 'No beneficiary is currently available.',
 'مراجعة التحويل  ←': 'Review transfer →',
 'تجهيز تحويل تجريبي': 'Prepare simulated transfer',
 '### خطوة أخيرة · راجع وأكّد': '### Final step · Review and confirm',
 'راجع الحساب والمستفيد والمبلغ. لن يتم الخصم قبل تأكيدك.': 'Review the accounts and amount. Funds are debited '
                                                            'only after confirmation.',
 'راجعت التفاصيل وأوافق على التنفيذ': 'I reviewed the details and approve execution',
 'رمز التأكيد صالح لمدة 5 دقائق. الإلغاء لا يغيّر الرصيد.': 'Code valid for 5 minutes. Cancellation does not '
                                                            'change the balance.',
 'عرض رمز التأكيد': 'Show confirmation code',
 'فعّل الموافقة واكتب رمز التحقق المكوّن من 6 أرقام.': 'Approve the operation and enter the six-digit code.',
 'راجع العملية المعلقة وأكّدها أو ألغِها الأول.': 'Confirm or cancel the pending operation first.',
 'تم تنفيذ العملية بنجاح.': 'Operation completed successfully.',
 'تم إلغاء العملية بدون تنفيذ.': 'Operation cancelled without execution.',
 'تم إيقاف الطلب بعد محاولات تحقق غير صحيحة.': 'Request blocked after incorrect verification attempts.',
 'انتهت صلاحية الطلب. ابدأ طلبًا جديدًا.': 'Request expired. Start a new request.',
 'رمز التحقق غير صحيح': 'Incorrect verification code',
 'رمز داخل التطبيق للاختبار، لا يُرسل برسالة نصية.': 'In-app test code; no SMS is sent.',
 'تفاصيل واضحة لكل حساب، وفتح أو إغلاق بخطوة تأكيد.': 'View account details and confirm account opening or '
                                                      'closure.',
 'معلومات الحساب': 'Account information',
 'الحسابات': 'Accounts',
 'مفتوح': 'Open',
 'مغلق': 'Closed',
 '### حساب جديد': '### New account',
 'يبدأ برصيد صفر. حد أقصى 5 حسابات مفتوحة.': 'Starts with zero balance. Maximum 5 open accounts.',
 'فتح حساب تجريبي': 'Open demo account',
 '### إغلاق حساب': '### Close account',
 'يتطلب رصيد صفر وعدم وجود طلب قرض معلّق.': 'Requires zero balance and no pending loan request.',
 'مراجعة طلب الإغلاق': 'Review closure request',
 'إغلاق حساب تجريبي': 'Close demo account',
 'الحساب يستوفي شروط الإغلاق.': 'Account meets closure requirements.',
 'الحساب لا يستوفي شروط الإغلاق: راجع الرصيد والقروض المعلقة.': 'Check the account balance and pending loans '
                                                                'before closure.',
 'استكمال البيانات المطلوبة': 'Complete required information',
 'استكمل الطلب': 'Continue request',
 'اختار الطلب': 'Choose a request',
 'جاري فحص الطلب…': 'Checking request…',
 'احسب القسط': 'Calculate instalment',
 'القسط الشهري التقديري': 'Estimated monthly instalment',
 'تقدير بالسعر المدخل، بدون رسوم أو تأمين. ليس عرضًا ائتمانيًا.': 'Estimate at the supplied rate, excluding fees '
                                                                  'and insurance. Not a credit offer.',
 'التأكيد ينشئ طلبًا تجريبيًا للمراجعة فقط، دون صرف أو موافقة ائتمانية.': 'Confirmation creates a demo request '
                                                                          'for review, without disbursement or '
                                                                          'credit approval.',
 'يمكن تقديم طلب؛ الموافقة النهائية تحتاج مراجعة.': 'You may apply; final approval requires review.',
 'قارن البنوك التجريبية واختار العرض المناسب قبل تأكيد OTP.': 'Compare fictional banks and select an offer before '
                                                              'OTP confirmation.',
 'احتفظ بالمعرّف لو هتعيد فتح المتصفح. تاريخ الرسائل المعروض محفوظ في الجلسة الحالية فقط.': 'Keep the ID to '
                                                                                            'reopen your '
                                                                                            'conversation. '
                                                                                            'Displayed message '
                                                                                            'history is stored in '
                                                                                            'this browser session '
                                                                                            'only.',
 'استعادة الطلب': 'Restore request',
 'طلب سابق': 'Previous request',
 'عرض نتيجة عملية سابقة دون تكرارها': 'Display an earlier result without repeating the operation',
 'إجابات مرتبطة بمصادر مكتبة المشروع، بدون أرقام أو شروط مخترعة.': "Answers are grounded in the project's source "
                                                                   'library.',
 'المنتجات والمصادر الرسمية': 'Products and official sources',
 'المصدر الرسمي لدى CIB ↗': 'Official CIB source ↗',
 'تحميل دليل المصادر': 'Download source guide',
 'سؤالك عن سياسات الخدمات': 'Your question about service policies',
 'ابحث في السياسات': 'Search policies',
 'جاري البحث في المصادر…': 'Searching sources…',
 'إضافة مستند خاص إلى مكتبتك': 'Add a private document to your library',
 'اسم المصدر بالإنجليزية': 'Source name in English',
 'نص المستند': 'Document text',
 'حفظ المستند': 'Save document',
 'اكتب اسم مصدر صحيح ونص المستند.': 'Enter a valid source name and document text.',
 'تم حفظ المستند في مكتبتك الخاصة.': 'Document saved to your private library.',
 'راجع ما طلبته، وما تم تأكيده، والمراحل التي حفظها المساعد.': 'Review requests, confirmed operations and saved '
                                                               'processing stages.',
 'آخر 50 حدث خاص بحساب دخولك. تجهيز طلب أو حفظ مرحلة لا يعني تنفيذ تحويل.': 'Latest 50 events for your login. '
                                                                            'Preparing a request or saving a '
                                                                            'stage does not execute a transfer.',
 'آخر 100 checkpoint. لا يتم عرض نص المحادثة أو رموز التحقق هنا.': 'Latest 100 saved stages. Conversation text '
                                                                   'and verification codes are not shown.',
 'لسه مفيش عمليات مسجلة. ابدأ بسؤال للمساعد أو تجربة خدمة.': 'No operations yet. Ask the assistant or try a '
                                                             'service.',
 'تحديث السجل': 'Refresh log',
 'راجع سجل العمليات': 'View activity log',
 'مراحل المساعد المحفوظة': 'Saved assistant stages',
 'هنا تتابع مراحل معالجة طلبك. حفظ مرحلة لا يعني تنفيذ عملية مالية.': 'Track request processing stages. Saving a '
                                                                      'stage does not execute a financial '
                                                                      'operation.',
 'مراحل التنفيذ محفوظة ويمكن مراجعتها من سجل العمليات.': 'Processing stages can be reviewed in the activity log.',
 'التاريخ': 'Date',
 'التاريخ · UTC': 'Date · UTC',
 'الوقت · UTC': 'Time · UTC',
 'الاتجاه': 'Direction',
 'الحركة': 'Transaction',
 'نوع الحركة': 'Transaction type',
 'رقم المعاملة': 'Transaction reference',
 'المبلغ · EGP': 'Amount · EGP',
 'المبلغ · CZK': 'Amount · CZK',
 'الرصيد بعدها · CZK': 'Balance afterwards · CZK',
 'التصنيف الأصلي': 'Original classification',
 'الحدث': 'Event',
 'الطلب': 'Request',
 'المرحلة': 'Stage',
 'المعرف': 'ID',
 'الخطوة': 'Step',
 'المعلومات': 'Information',
 'الإجابة': 'Answer',
 'التحقق': 'Verification',
 'الشهر': 'Month',
 'السجل': 'Log',
 'وارد': 'Incoming',
 'صادر': 'Outgoing',
 'بين حساباتك': 'Between your accounts',
 'تحميل كشف الحساب': 'Download statement',
 'عرض كشف الحساب': 'View statement',
 'حمّل كشف الحساب من صفحة نظرة عامة.': 'Download your statement from Overview.',
 'تجهيز كشف حساب PDF': 'Prepare PDF statement',
 'تحديث حالة الحساب': 'Refresh account status',
 'العمليات والتأكيدات': 'Operations and confirmations',
 'طريقة الفهم': 'Interpretation method',
 'الموديل المحلي': 'Local model',
 'نموذج الخدمة': 'Service form',
 'طلب مباشر من نموذج الخدمة': 'Direct service request',
 'فهم طلب التخطيط المالي بالعربي والمصري': 'Arabic and Egyptian Arabic planning rules',
 'المشرف': 'Supervisor',
 'بوابة التأكيد': 'Confirmation gate',
 'التحقق من الطلب': 'Request validation',
 'فهم الطلب واختيار الأدوات': 'Interpret request and choose tools',
 'فهم الطلب بالموديل المحلي': 'Local model interpretation',
 'تجهيز الرد': 'Prepare response',
 'تسجيل الحدث': 'Record event',
 'حفظ الحالة': 'Save state',
 'حفظ الحالة النهائية': 'Save final state',
 'اكتمال حفظ الحالة': 'State saved',
 'بداية الطلب': 'Request start',
 'مراجعة الحسابات': 'Review accounts',
 'مراجعة معلومات الحساب': 'Review account information',
 'مراجعة القروض والمعرفة': 'Review loans and knowledge',
 'القروض والمعرفة': 'Loans and knowledge',
 'إدارة الحساب': 'Account management',
 'تجهيز التحويل': 'Prepare transfer',
 'التحويل': 'Transfer',
 'بانتظار تأكيدك': 'Awaiting confirmation',
 'ينتظر تأكيدك': 'Awaiting your confirmation',
 'بانتظار موافقتك — لم يتم التنفيذ بعد.': 'Awaiting approval — not executed yet.',
 'بيانات ناقصة': 'Missing information',
 'مكتمل': 'Completed',
 'تم تنفيذ العملية': 'Operation executed',
 'تم حفظ الطلب': 'Request saved',
 'تم قبول التأكيد': 'Confirmation accepted',
 'انتهت معالجة الطلب': 'Request processing ended',
 'انتهت مهلة التأكيد': 'Confirmation expired',
 'انتهت مهلة الطلب': 'Request expired',
 'انتهت صلاحيته': 'Expired',
 'البطاقة منتهية الصلاحية': 'Card expired',
 'الصور غير واضحة': 'Unclear images',
 'البيانات تحتاج مراجعة': 'Details need review',
 'راجع الصور والبيانات': 'Review images and details',
 'مبلغ التمويل · EGP': 'Principal · EGP',
 'عينة Berka التاريخية · CZK': 'Historical Berka sample · CZK',
 'آخر رصيد تاريخي · CZK': 'Last historical balance · CZK',
 'إجمالي الوارد في الفترة · CZK': 'Total incoming during period · CZK',
 'إجمالي الصادر في الفترة · CZK': 'Total outgoing during period · CZK',
 'حسابك. بكل وضوح.': 'Your account. Clearly.',
 'حساب بالجنيه المصري': 'Egyptian pound account',
 'لا توجد حسابات متاحة. راجع حالة هويتك أو افتح حسابًا من إدارة الحسابات.': 'No accounts available. Check '
                                                                            'identity status or open an account '
                                                                            'from Accounts.',
 'تم مسح الجلسة من الواجهة، لكن تعذر تأكيد إلغاء التوكن على الخدمة.': 'Browser session cleared, but server token '
                                                                      'revocation could not be confirmed.',
 'تغيّرت حالة الطلب أو انتهت الجلسة. سجّل الخروج ثم ادخل مجددًا؛ ربما تم تفعيل حسابك.': 'Application status '
                                                                                        'changed or session '
                                                                                        'expired. Sign out and '
                                                                                        'sign in again.',
 'حسابك يبدأ من هنا': 'Your account starts here',
 'كل تفاصيل حسابك.': 'All your account details.',
 'في مكان واحد.': 'In one place.',
 'مساحة واضحة لإدارة حساباتك، مراجعة معاملاتك، وسؤال مساعدك البنكي بالعربي.': 'Manage your accounts, review '
                                                                              'transactions, and ask your banking '
                                                                              'assistant in Arabic or English.',
 'إجابات من السياسات، ومعاها المصادر': 'Policy answers with sources',
 'تحويلات بخطوة مراجعة وتأكيد': 'Review and confirm each transfer',
 'كشف حساب جاهز للتحميل': 'Statements ready to download'}

def language(): return st.session_state.get('language','ar')

def t(value):
    if isinstance(value,list): return [t(item) for item in value]
    if isinstance(value,dict): return {t(k):t(v) for k,v in value.items()}
    if not isinstance(value,str): return value
    if language()=='en':
        if value in EN:
            value=EN[value]
        else:
            for ar,en in sorted(EN.items(),key=lambda item:-len(item[0])):
                if len(ar)>=5 and ar in value: value=value.replace(ar,en)
    # Generic interface labels; source URLs retain their original destinations.
    import re
    return re.sub(r'https?://[^\s<>]+|\bCIB\b',
                  lambda match: match[0] if match[0].lower().startswith(('http://','https://')) else ('the source bank' if language()=='en' else 'البنك المصدر'),
                  value, flags=re.IGNORECASE)


def localized_format(formatter):
    return lambda value:t(formatter(value))

EN.update({'خطوة حماية إضافية': 'An extra layer of protection', 'رمز واحد فقط.': 'One verification code.', 'وأنت داخل حسابك.': 'Then access your account.', 'الرمز مكوّن من 6 أرقام وصالح لمدة 5 دقائق': 'The six-digit code is valid for five minutes', 'ولا يمكن استخدامه أكثر من مرة.': 'and can only be used once.', 'لا يمكن الوصول إلى حسابك قبل التحقق.': 'Account access requires verification.', 'طلب رمز جديد يُبطل الرمز السابق.': 'Requesting a new code invalidates the previous one.', 'الوقت المتبقي:': 'Time remaining:', 'يمكنك طلب رمز جديد بعد ': 'You can request a new code in ', 'يمكنك طلب كود جديد بعد ': 'You can request a new code in ', 'يمكنك المحاولة مجددًا بعد ': 'Try again in ', ' ثانية.': ' seconds.', 'مرحبًا، **': 'Welcome, **', 'الرقم المرجعي: ': 'Reference: ', 'رقم الحساب: ': 'Account number: ', 'الكود غير صحيح. باقي ': 'Incorrect code. Remaining attempts: ', ' محاولة.': ' attempts.', 'أهلاً، ': 'Welcome, ', 'الحساب ': 'Account ', 'القسط: ': 'Instalment: ', ' جنيه': ' EGP', ' شهر': ' months', ' شهريًا': ' monthly', 'حسابك ': 'Your account ', 'حساب ': 'Account '})

EN.update({'انتظر دقيقة قبل طلب كود جديد. استخدم الكود الحالي لو وصلك.': 'Wait one minute before requesting another code. Use the current code if received.', 'كود الاستعادة صالح 5 دقائق، ومتاح 5 محاولات فقط.': 'The recovery code expires in 5 minutes and allows 5 attempts.', 'وضع تجريبي: لا يتم إرسال SMS حقيقية. استخدم زر عرض كود التجربة.': 'Demo mode: no real SMS is sent. Use Show demo code.'})

EN.update({'عن التطبيق': 'About the app', 'SAM-BANK مشروع تعليمي يحاكي الخدمات المصرفية، ولا يتعامل بأموال حقيقية. عروض القروض افتراضية، وفي التشغيل المحلي تظهر أكواد التحقق داخل التطبيق بدل إرسال SMS.': 'SAM-BANK is an educational banking simulation with no real funds. Loan offers are fictional. In local mode, verification codes appear in the app instead of being sent by SMS.', 'حساب بالجنيه المصري · يبدأ بصفر بعد الموافقة': 'EGP account · Starts with zero balance after approval', 'اضغط OTP لعرض كود التسجيل.': 'Select OTP to view your registration code.', 'حساب شخصي بالجنيه · الحد الأدنى للعمر 21 سنة.': 'Personal EGP account · Minimum age 21.', 'اختيار عملة أجنبية يعبّر عن الغرض فقط؛ الحساب المتاح حاليًا بالجنيه.': 'Foreign currency describes the account purpose only; the available account is in EGP.', 'كل إيداع يُسجّل في حركة الحساب مع هوية المسؤول وسبب الإيداع.': 'Each deposit records the operator and reason in the account ledger.', 'فوائد سنوية على الرصيد المتناقص · الرسوم تُدفع مقدمًا · لا يشمل التأمين أو الضرائب': 'Reducing-balance annual interest · Upfront fees · Insurance and taxes excluded', 'راجع دخلك والتزاماتك الشهرية قبل المقارنة.': 'Review your monthly income and commitments before comparing.', 'قارن العروض واختار المناسب قبل تأكيد OTP.': 'Compare offers and choose one before OTP confirmation.', 'اضغط زر OTP لعرض رمز الدخول.': 'Select OTP to view your sign-in code.', 'التأكيد يرسل الطلب للمراجعة، ولا يعني الموافقة عليه أو صرف التمويل.': 'Confirmation submits the request for review; it does not approve or disburse the loan.', 'اضغط زر عرض الكود لاستكمال تغيير كلمة المرور.': 'Select Show code to continue resetting your password.', 'عرض الكود': 'Show code'})

EN.update({'التقييم باستخدام بيانات حسابك المحفوظة.':'Assessment using your saved account details.','السن':'Age','الرصيد المتاح':'Available balance','السن خارج الحدود المسموحة: من 21 إلى 60 سنة':'Age must be between 21 and 60','السن عند نهاية السداد يتجاوز 65 سنة':'Age at maturity exceeds 65','الرصيد المتاح لا يغطي الرسوم المقدمة':'Available balance does not cover upfront fees','لا يوجد حساب مفتوح':'No open account','يوجد طلب قرض قيد المراجعة':'A loan request is already under review'})

EN.update({
 'المستشار المالي': 'Financial advisor',
 'تقييم ميزانيتك المحفوظة': 'Your saved budget assessment',
 'التقييم مبني على ميزانيتك المصرح بها؛ احتياطي الطوارئ هدف استرشادي يعادل 3 شهور من المصروفات.': 'Based on your declared budget; the emergency reserve is an illustrative target of three months of expenses.',
 'الفائض الشهري: ': 'Monthly surplus: ',
 'هدف احتياطي الطوارئ: ': 'Emergency reserve target: ',
 'المتبقي لاحتياطي الطوارئ: ': 'Emergency reserve gap: ',
 'شهور تغطية الطوارئ عند تخصيص كل الفائض: ': 'Months to fund the reserve using all surplus: ',
 'نسبة الأقساط إلى الدخل: ': 'Instalments as a share of income: ',
 'المصروفات تتجاوز الدخل؛ راجع الإنفاق الاختياري قبل الالتزام بهدف جديد.': 'Expenses exceed income; review discretionary spending before committing to a new goal.',
 'احفظ ميزانيتك لتظهر عند العودة. احتياطي الطوارئ مبلغ مخصص فعلًا وليس رصيد الحساب.': 'Save your budget for your next visit. The emergency reserve is explicitly allocated money, not your account balance.',
 'الأقساط الشهرية': 'Monthly instalments',
 'احتياطي الطوارئ المخصص': 'Allocated emergency reserve',
 'حفظ الميزانية': 'Save budget',
})

EN.update({
 'سجل المحادثات': 'Chat history',
 'عرض المحادثات المحفوظة': 'Show saved conversations',
 'اختار محادثة': 'Choose a conversation',
 'فتح المحادثة': 'Open conversation',
 'محادثة سابقة': 'Previous conversation',
 'لا توجد محادثات محفوظة بعد.': 'No saved conversations yet.',
 'اكتشف العرض': 'Explore offer',
})

EN.update({'اسأل المساعد عن التفاصيل': 'Ask the assistant for details', 'المراجع الخارجية التالية منفصلة عن قواعد SAM-BANK التجريبية.': 'The external references below are separate from SAM-BANK demo rules.'})

# Navigation drawer controls.
EN.update({'فتح القائمة': 'Open menu', 'إغلاق القائمة': 'Close menu'})
