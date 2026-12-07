"""Wire validation and bilingual presentation for the FA-03 customer report."""
from datetime import date
from decimal import Decimal
from html import escape
import re

PAGE = 'الرؤى المالية'
SECTIONS = {
    'spending': ('Spending patterns', 'أنماط الإنفاق'),
    'category': ('Spending by purpose', 'الإنفاق حسب الغرض'),
    'recurring': ('Recurring payments', 'المدفوعات المتكررة'),
    'anomalies': ('Unusual movements', 'الحركات غير المعتادة'),
    'budget': ('Budget suggestions', 'الميزانيات المقترحة'),
    'recommendations': ('Recommendations', 'التوصيات'),
}
LABELS = {
    'inflows': ('Inflows', 'الوارد'), 'outflows': ('Outflows', 'الصادر'),
    'net_cash_flow': ('Net cash flow', 'صافي التدفق النقدي'),
    'internal_transfers': ('Internal transfers', 'التحويلات الداخلية'),
    'verified_treasury_deposits': ('Verified treasury deposits', 'إيداعات الخزينة الموثقة'),
    'verified_adjustments_gross': ('Verified adjustments', 'التسويات الموثقة'),
    'UNKNOWN_PURPOSE': ('Unknown purpose', 'غرض غير معروف'),
    'FOOD_GROCERIES': ('Food and groceries', 'الطعام والبقالة'), 'SHOPPING': ('Shopping', 'التسوق'),
    'TRANSPORTATION': ('Transportation', 'المواصلات'), 'BILLS_UTILITIES': ('Bills and utilities', 'الفواتير والمرافق'),
    'HEALTHCARE': ('Healthcare', 'الرعاية الصحية'), 'ENTERTAINMENT': ('Entertainment', 'الترفيه'),
    'OTHER': ('Other', 'أخرى'),
    'conservative': ('Conservative', 'متحفظة'), 'balanced': ('Balanced', 'متوازنة'),
    'flexible': ('Flexible', 'مرنة'),
    'weekly': ('Weekly', 'أسبوعي'), 'biweekly': ('Every two weeks', 'كل أسبوعين'), 'monthly': ('Monthly', 'شهري'),
    'DETECTED': ('Detected pattern', 'نمط مرصود'), 'PROBABLE': ('Probable pattern', 'نمط محتمل'),
    'NOT_RECURRING': ('Irregular pattern', 'نمط غير منتظم'),
    'observed': ('Observed', 'مرصود'), 'complete': ('Complete evidence', 'أدلة كاملة'),
    'moderate': ('Moderate confidence', 'ثقة متوسطة'), 'high': ('High confidence', 'ثقة عالية'),
    'low': ('Low confidence', 'ثقة منخفضة'),
}


def _wire_date(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError('Invalid date')
    return value


def _period(value):
    if not isinstance(value, list) or len(value) != 2 or _wire_date(value[0]) >= _wire_date(value[1]):
        raise ValueError('Invalid period')


def _decimal(value, *, nullable=False, ratio=False):
    if value is None and nullable:
        return None
    pattern = r'-?[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?' if ratio else r'-?[0-9]+(?:\.[0-9]{1,2})?'
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError('Invalid exact value')
    return Decimal(value)


def _strings(values):
    if not isinstance(values, list) or any(not isinstance(item, str) or not item.strip() for item in values):
        raise ValueError('Invalid evidence or methodology')


def _choice(value, choices):
    if value not in choices:
        raise ValueError('Invalid status')


def _row(row, fields):
    if not isinstance(row, dict):
        raise ValueError('Invalid insight item')
    for field in fields:
        if not isinstance(row[field], str) or not row[field].strip():
            raise ValueError('Invalid insight text')
    _strings(row['evidence_ids'])


def validate_response(data, period, single):
    scope = 'single_account' if single else 'all_owned'
    expected = dict(schema_version='1.0.0', rules_version='1.0.0', timezone='Africa/Cairo',
                    currency='EGP', period=period, account_scope=scope)
    if not isinstance(data, dict) or any(data.get(key) != value for key, value in expected.items()):
        raise ValueError('Invalid insight context')
    for key in ('spending', 'recurring', 'anomalies', 'recommendations'):
        if not isinstance(data[key], list):
            raise ValueError('Invalid section')
    for field in ('recurring_status', 'anomaly_status'):
        _choice(data[field], ('evaluated', 'insufficient_evidence'))
    _choice(data['recommendation_status'], ('available', 'insufficient_evidence', 'no_eligible_recommendations'))
    seen = set()
    for row in data['spending']:
        _row(row, ('metric', 'methodology'))
        _period(row['period'])
        _choice(row['currency'], ('EGP',))
        _choice(row['sufficiency'], ('observed', 'complete', 'insufficient'))
        row['value'] = _decimal(row['value'], nullable=True)
        row['comparison_amount'] = _decimal(row['comparison_amount'], nullable=True)
        if (row['value'] is None) != (row['sufficiency'] == 'insufficient'):
            raise ValueError('Invalid financial sufficiency')
        if row['metric'] in ('inflows', 'outflows', 'net_cash_flow', 'internal_transfers'):
            if row['period'] != period or row['metric'] in seen:
                raise ValueError('Invalid summary')
            seen.add(row['metric'])
    if len(seen) != 4:
        raise ValueError('Incomplete summary')
    for row in data['recurring']:
        _row(row, ('status', 'limitations', 'confidence'))
        _choice(row['status'], ('DETECTED', 'PROBABLE', 'NOT_RECURRING'))
        _choice(row['cadence'], (None, 'weekly', 'biweekly', 'monthly'))
        _choice(row['confidence'], ('high', 'moderate', 'low'))
        _wire_date(row['last_observed'])
        if row['expected_next'] is not None:
            _wire_date(row['expected_next'])
        if not isinstance(row['intervals'], list) or any(type(x) is not int or x < 0 for x in row['intervals']):
            raise ValueError('Invalid recurring intervals')
        row['amount_variation'] = _decimal(row['amount_variation'])
    for row in data['anomalies']:
        _row(row, ('method', 'unit', 'confidence', 'evidence_sufficiency'))
        _period(row['historical_window'])
        _strings(row['baseline_evidence_ids'])
        _choice(row['unit'], ('EGP', 'transactions'))
        for field in ('observed', 'baseline', 'deviation'):
            row[field] = _decimal(row[field])
    budget = data['budget']
    _row(budget, ('status',))
    _choice(budget['status'], ('suggested', 'insufficient_evidence'))
    if budget['period'] != period:
        raise ValueError('Invalid budget period')
    _strings(budget['assumptions'])
    for field in ('verified_income', 'historical_outflow', 'historical_reconciled_cash_flow'):
        budget[field] = _decimal(budget[field], nullable=True)
    if not isinstance(budget['scenarios'], dict):
        raise ValueError('Invalid scenarios')
    groups = [(budget[field], field == 'progress') for field in ('average', 'median', 'remaining', 'progress', 'projected')]
    groups.extend((amounts, False) for amounts in budget['scenarios'].values())
    for group, progress in groups:
        if not isinstance(group, dict):
            raise ValueError('Invalid budget amounts')
        for key, value in group.items():
            group[key] = _decimal(value, nullable=progress, ratio=progress)
    for row in data['recommendations']:
        _row(row, ('recommendation_id', 'category', 'confidence'))
        if row['period'] != period or type(row['priority']) is not int:
            raise ValueError('Invalid recommendation context')
        for field in ('explanation', 'next_step'):
            if not isinstance(row[field], dict) or set(row[field]) != {'ar', 'en'}:
                raise ValueError('Invalid recommendation locale')
            _strings(list(row[field].values()))
        _strings(row['assumptions'])
        _strings(row['limitations'])
        row['expected_benefit'] = _decimal(row['expected_benefit'], nullable=True)
    return data


def result_html(data, account, language):
    ar = language == 'ar'

    def title(pair):
        return escape(pair[ar])

    def label(key):
        if key.startswith('gross_outflow.'):
            grain = {'day': ('Daily', 'يومي'), 'week': ('Weekly', 'أسبوعي'), 'month': ('Monthly', 'شهري')}
            return title(grain.get(key.split('.')[-1], (key, key)))
        if key == 'month_over_month_gross_outflow_change':
            return title(('Month-over-month change', 'التغير مقارنة بالشهر السابق'))
        return title(LABELS.get(key, (key, key)))

    def dates(value):
        return f'<bdi dir="ltr">[{escape(value[0])}, {escape(value[1])})</bdi>'

    def amount(value, unit='EGP'):
        return (title(('Unavailable', 'غير متاح')) if value is None else
                f'<bdi dir="ltr">{value:,.2f} {escape(unit)}</bdi>')

    def details(ids, method, confidence=None):
        refs = ', '.join(escape(ref) for ref in ids)
        status = label(confidence) if confidence else ''
        return (f'<details><summary>{title(("Evidence and methodology", "الأدلة والمنهجية"))}</summary>'
                f'<p>{escape(method)} {status}</p><bdi dir="ltr">{refs}</bdi></details>')

    sections = {name: [] for name in SECTIONS}
    for row in data['spending']:
        metric = row['metric']
        category = metric.startswith(('purpose.', 'dominant.'))
        label_key = metric.split('.', 1)[1] if category else metric
        comparison = (f' / {amount(row["comparison_amount"])}' if row['comparison_amount'] is not None else '')
        sections['category' if category else 'spending'].append(
            f'<p><strong>{label(label_key)}</strong> · {amount(row["value"])}{comparison} · {dates(row["period"])}</p>'
            + details(row['evidence_ids'], row['methodology'], row['sufficiency'])
        )
    for row in data['recurring']:
        cadence = label(row['cadence']) if row['cadence'] else ''
        expected = escape(row['expected_next'] or '')
        sections['recurring'].append(
            f'<p>{label(row["status"])} · {cadence} · <bdi dir="ltr">{escape(row["last_observed"])} {expected}</bdi>'
            f' · {amount(row["amount_variation"])}</p>' + details(row['evidence_ids'], row['limitations'], row['confidence'])
        )
    for row in data['anomalies']:
        unit = row['unit']
        observed = title(('Observed / baseline / deviation', 'المرصود / الأساس / الفرق'))
        sections['anomalies'].append(
            f'<p>{observed} · {amount(row["observed"], unit)} / {amount(row["baseline"], unit)}'
            f' / {amount(row["deviation"], unit)} · {dates(row["historical_window"])}</p>'
            + details(row['evidence_ids'] + row['baseline_evidence_ids'], row['method'], row['confidence'])
        )
    budget = data['budget']
    for scenario, amounts in budget['scenarios'].items():
        entries = ' · '.join(f'{label(purpose)} {amount(value)}' for purpose, value in amounts.items())
        sections['budget'].append(f'<p><strong>{label(scenario)}</strong> · {entries}</p>')
    for name, copy in (
        ('verified_income', ('Verified income ceiling', 'حد الدخل الموثق')),
        ('historical_outflow', ('Historical outflows', 'الصادر التاريخي')),
        ('historical_reconciled_cash_flow', ('Historical cash flow', 'التدفق النقدي التاريخي')),
    ):
        if budget[name] is not None:
            sections['budget'].append(f'<p>{title(copy)} · {amount(budget[name])}</p>')
    for field, copy in (
        ('average', ('Historical averages', 'المتوسطات التاريخية')),
        ('median', ('Historical medians', 'القيم الوسيطة التاريخية')),
        ('remaining', ('Remaining budget', 'المتبقي من الميزانية')),
        ('projected', ('Projected spending', 'الإنفاق المتوقع')),
    ):
        if budget[field]:
            entries = ' · '.join(f'{label(purpose)} {amount(value)}' for purpose, value in budget[field].items())
            sections['budget'].append(f'<p>{title(copy)} · {entries}</p>')
    if sections['budget']:
        sections['budget'].append(details(budget['evidence_ids'], ' '.join(budget['assumptions'])))
    for row in data['recommendations']:
        sections['recommendations'].append(
            f'<p><strong>{escape(row["explanation"][language])}</strong></p><p>{escape(row["next_step"][language])}</p>'
            + details(row['evidence_ids'], ' '.join(row['assumptions'] + row['limitations']), row['confidence'])
        )
    no_findings = title(('No eligible findings', 'لا توجد نتائج مستوفية للشروط'))
    insufficient = title(('Insufficient evidence', 'الأدلة غير كافية'))
    evaluated = {
        'recurring': data['recurring_status'] == 'evaluated',
        'anomalies': data['anomaly_status'] == 'evaluated',
        'recommendations': data['recommendation_status'] == 'no_eligible_recommendations',
    }
    scope = f'<bdi dir="ltr">{escape(account)}</bdi>' if account else title(('All owned accounts', 'جميع حساباتك'))
    return (f'<section class="fa03-results" lang="{language}" dir="{"rtl" if ar else "ltr"}">'
            f'<p>{scope} · {dates(data["period"])} · <bdi dir="ltr">Africa/Cairo</bdi></p>'
            + ''.join(f'<div class="fa03-card"><h2>{title(SECTIONS[name])}</h2>'
                      + (''.join(items) or f'<p>{no_findings if evaluated.get(name) else insufficient}</p>')
                      + '</div>' for name, items in sections.items()) + '</section>')


def render_chat_insights(st, advisor):
    """Render code-owned answers and server evidence without executing markup from the API."""
    answer = advisor.get('answer', '')
    ar = advisor.get('language') == 'ar' or bool(re.search(r'[\u0600-\u06ff]', answer))
    st.markdown(f'<p dir="{"rtl" if ar else "ltr"}" lang="{"ar" if ar else "en"}">{escape(answer)}</p>',
                unsafe_allow_html=True)
    if period := advisor.get('period'):
        st.text(f'[{period[0]}, {period[1]}) · Africa/Cairo · EGP')
    for row in advisor.get('items', []):
        if 'metric' in row:
            metric = row['metric'].split('.')[-1]
            name = LABELS.get(metric, (metric, metric))[ar]
            value = row.get('value')
            st.text(f'{name} · {value} EGP' if value is not None else name)
        elif 'observed' in row:
            st.text(f'{row["observed"]} / {row["baseline"]} / {row["deviation"]} {row["unit"]}')
        elif 'cadence' in row:
            cadence = row['cadence'] or row['status']
            st.text(f'{LABELS.get(cadence, (cadence, cadence))[ar]} · {row["last_observed"]}')
            if row.get('expected_next'):
                st.text(row['expected_next'])
        elif 'scenarios' in row:
            for scenario, values in row['scenarios'].items():
                st.text(f'{LABELS.get(scenario, (scenario, scenario))[ar]} · ' + ' · '.join(
                    f'{LABELS.get(purpose, (purpose, purpose))[ar]} {value} EGP' for purpose, value in values.items()))
        elif 'explanation' in row:
            language = 'ar' if ar else 'en'
            st.text(row['explanation'][language])
            st.text(row['next_step'][language])
        with st.expander('الأدلة والمنهجية' if ar else 'Evidence and methodology'):
            for field in ('methodology', 'method', 'confidence', 'sufficiency', 'evidence_sufficiency'):
                if row.get(field):
                    st.text(row[field])
            for field in ('assumptions', 'limitations'):
                text = row.get(field, [])
                if text:
                    st.text(text if isinstance(text, str) else '\n'.join(text))
            for field in ('evidence_ids', 'baseline_evidence_ids'):
                if row.get(field):
                    st.text(', '.join(row[field]))
