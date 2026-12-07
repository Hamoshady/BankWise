"""Session-local API client: no stored passwords, shared token cache or redirects."""
from datetime import date
from decimal import Decimal
import os
import re
from urllib.parse import urlencode
from uuid import UUID
import httpx


class APIError(Exception):
    def __init__(self, status, message, *, code=None, reason=None):
        self.status = status
        self.code = code
        self.reason = reason
        super().__init__(message)


OTP_MESSAGES = {
    'invalid_otp': 'رمز التحقق غير صحيح. حاول مرة تانية.',
    'expired': 'انتهت صلاحية الرمز. اطلب رمزًا جديدًا.',
    'exhausted': 'استهلكت محاولات التحقق. ابدأ تسجيل الدخول من جديد.',
    'challenge_consumed': 'تم استخدام هذا الرمز بالفعل. سجّل الدخول من جديد.',
    'invalid_challenge': 'انتهت صلاحية طلب التحقق. ابدأ تسجيل الدخول من جديد.',
    'superseded': 'تم استبدال هذا الرمز برمز أحدث. استخدم أحدث رمز.',
    'blocked': 'تم إيقاف طلب التحقق. ابدأ تسجيل الدخول من جديد.',
}


MESSAGES = {
    401: 'بيانات الدخول غير صحيحة أو الجلسة انتهت. سجّل الدخول مرة تانية.',
    403: 'هذه الخدمة تحتاج تفعيلًا لحسابك أو مراجعة حالة الهوية.',
    404: 'البيانات غير متاحة للحساب ده، أو كود التجربة لم يعد موجودًا.',
    409: 'حالة العملية لا تسمح بالتنفيذ. راجع الرصيد والحدود، وأكّد أو ألغِ الطلب المعلق.',
    413: 'حجم الملف أكبر من الحد المسموح.',
    422: 'راجع البيانات المدخلة: المبلغ ومعرّفات الحسابات والحقول المطلوبة.',
    429: 'وصلت لحد الطلبات المؤقت. انتظر دقيقة وجرب تاني.',
    500: 'حصل خطأ في الخدمة. لم نتمكن من تأكيد النتيجة؛ راجع حالة الطلب قبل إعادة تنفيذه.',
    503: 'الخدمة غير متاحة حاليًا. حاول مرة أخرى بعد قليل.',
}


_MOVEMENT_AMOUNTS = (
    'inflows', 'outflows', 'internal_transfers', 'net_cash_flow',
    'verified_treasury_deposits', 'unknown_movements', 'unknown_spending_purpose',
)
_MOVEMENT_COUNTS = ('transaction_count', 'inflow_count', 'outflow_count', 'internal_transfer_count')
_COVERAGE_COUNTS = (
    'eligible_count', 'classified_movement_count', 'verified_movement_count',
    'unknown_movement_count', 'unknown_purpose_count',
)
_BUCKET_CHOICES = {
    'direction': ('external_inflow', 'external_outflow', 'owner_internal'),
    'movement_type': (
        'EXTERNAL_INFLOW', 'EXTERNAL_OUTFLOW', 'INTERNAL_TRANSFER',
        'VERIFIED_TREASURY_DEPOSIT', 'VERIFIED_REFUND', 'VERIFIED_REVERSAL', 'UNKNOWN_MOVEMENT',
    ),
    'spending_purpose': (
        'FOOD_GROCERIES', 'TRANSPORTATION', 'SHOPPING', 'BILLS_UTILITIES',
        'HEALTHCARE', 'ENTERTAINMENT', 'OTHER', 'UNKNOWN_PURPOSE', 'NOT_APPLICABLE',
    ),
    'evidence_source': ('ledger_endpoints', 'treasury_receipt', 'verified_adjustment', 'insufficient_evidence'),
    'verification_status': ('verified', 'unknown'),
    'original_link_status': ('verified', 'unverified', 'not_applicable'),
}


def _exact_amount(value, *, signed=False):
    pattern = r'-?[0-9]+\.[0-9]{2}' if signed else r'[0-9]+\.[0-9]{2}'
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError('Invalid money string')
    return Decimal(value)


def _counts(data, keys):
    if not isinstance(data, dict):
        raise ValueError('Expected a count object')
    result = {key: data[key] for key in keys}
    if any(type(value) is not int or value < 0 for value in result.values()):
        raise ValueError('Invalid count')
    return result


def _movement_response(data, expected):
    if not isinstance(data, dict) or any(data.get(key) != value for key, value in expected.items()):
        raise ValueError('Unexpected movement scope')
    availability = data['availability']
    if availability not in ('available', 'no_transactions') or not isinstance(data['movements'], list):
        raise ValueError('Unexpected movement availability')
    counts = _counts(data, _MOVEMENT_COUNTS)
    coverage = _counts(data['coverage'], _COVERAGE_COUNTS)
    total = counts['transaction_count']
    if coverage['eligible_count'] != total or any(value > total for value in (*counts.values(), *coverage.values())):
        raise ValueError('Inconsistent movement counts')
    empty = availability == 'no_transactions'
    if empty:
        if (data['movements'] or any(counts.values()) or any(coverage.values())
                or any(data[key] is not None for key in _MOVEMENT_AMOUNTS)):
            raise ValueError('Invalid empty result')
        amounts = dict.fromkeys(_MOVEMENT_AMOUNTS)
    else:
        if not data['movements'] or counts['transaction_count'] == 0:
            raise ValueError('Missing available movements')
        amounts = {key: _exact_amount(data[key], signed=key == 'net_cash_flow') for key in _MOVEMENT_AMOUNTS}

    movements = []
    for bucket in data['movements']:
        if not isinstance(bucket, dict) or any(bucket.get(key) not in choices for key, choices in _BUCKET_CHOICES.items()):
            raise ValueError('Invalid movement category')
        if (bucket.get('taxonomy_version') != expected['taxonomy_version']
                or any(not isinstance(bucket.get(key), str) or not bucket[key].strip()
                       for key in ('rule_id', 'explanation'))):
            raise ValueError('Invalid movement evidence')
        movements.append({
            **{key: bucket[key] for key in (*_BUCKET_CHOICES, 'taxonomy_version', 'rule_id', 'explanation')},
            **_counts(bucket, ('transaction_count',)),
            'amount': _exact_amount(bucket['amount']),
        })
    return {**expected, **counts, **amounts, 'availability': availability, 'coverage': coverage, 'movements': movements}


class Client:
    def __init__(self, token=None):
        self.token = token
        self.base = os.environ.get('BANKWISE_API_URL', 'http://127.0.0.1:8000').rstrip('/')

    def request(self, method, path, *, payload=None, files=None, headers=None, binary=False,
                safe_error_json=False):
        auth = {'Authorization': 'Bearer ' + self.token} if self.token else {}
        try:
            with httpx.Client(timeout=180, follow_redirects=False, trust_env=False) as client:
                response = client.request(method, self.base + path, json=payload, files=files,
                                          headers={**auth, **(headers or {})})
        except httpx.RequestError:
            raise APIError(0, 'الاتصال انقطع أو انتهت المهلة. راجع حالة العملية قبل إنشاء طلب جديد.') from None
        if response.status_code >= 300:
            try:
                body = response.json() if response.content and response.headers.get('content-type', '').startswith('application/json') else {}
            except ValueError:
                if not safe_error_json:
                    raise
                body = {}
            error = body.get('error', {}) if isinstance(body, dict) else {}
            reason = error.get('reason') if isinstance(error, dict) else None
            code = error.get('code') if isinstance(error, dict) else None
            if safe_error_json:
                reason = reason if isinstance(reason, str) else None
                code = code if isinstance(code, str) else None
            message = OTP_MESSAGES.get(reason) or MESSAGES.get(response.status_code, 'تعذر إتمام الطلب.')
            raise APIError(response.status_code, message, code=code, reason=reason)
        if binary:
            return response.content
        return response.json() if response.content else None

    def cash_movements(self, start: date, end: date, *, account_id: str | UUID | None = None):
        """Fetch one period without caching results. Monetary values are Decimal or None."""
        if type(start) is not date or type(end) is not date or start >= end:
            raise ValueError('Expected increasing Cairo calendar dates')
        params = {'start': start.isoformat(), 'end': end.isoformat()}
        scope = 'all_owned'
        if account_id is not None:
            reference = str(account_id)
            params['account_id'] = reference if re.fullmatch(r'[0-9]{12}', reference) else str(UUID(reference))
            scope = 'single_account'
        expected = {
            'start': params['start'], 'end': params['end'], 'account_scope': scope,
            'timezone': 'Africa/Cairo', 'currency': 'EGP', 'taxonomy_version': '1.0.0',
        }
        try:
            result = self.request('GET', '/api/v1/assistant/spending/movements?' + urlencode(params),
                                  safe_error_json=True)
            return _movement_response(result, expected)
        except APIError as error:
            if error.status == 0 or error.status >= 500:
                raise APIError(error.status, 'Cash movements are currently unavailable.',
                               code='cash_movements_unavailable') from None
            raise
        except (KeyError, ValueError):
            raise APIError(502, 'Cash movements returned an invalid response.',
                           code='invalid_cash_movements_response') from None

    def financial_insights(self, start: date, end: date, *, account_id: str | UUID | None = None):
        """Read one versioned financial report with exact decimal values."""
        if __package__:
            from .financial_insights_view import validate_response
        else:
            from financial_insights_view import validate_response

        if type(start) is not date or type(end) is not date or start >= end:
            raise ValueError('Expected increasing Cairo calendar dates')
        params = {'start': start.isoformat(), 'end': end.isoformat()}
        if account_id is not None:
            reference = str(account_id)
            params['account_id'] = reference if re.fullmatch(r'[0-9]{12}', reference) else str(UUID(reference))
        try:
            payload = self.request('GET', '/api/v1/assistant/spending/insights?' + urlencode(params),
                                   safe_error_json=True)
            return validate_response(payload, [params['start'], params['end']], account_id is not None)
        except APIError as error:
            if error.status == 0 or error.status >= 500:
                raise APIError(error.status, 'Financial insights unavailable.', code='cash_movements_unavailable') from None
            raise
        except (KeyError, TypeError, ValueError):
            raise APIError(502, 'Invalid financial insights response.', code='invalid_cash_movements_response') from None

    def chat(self, message, *, tool=None, arguments=None, conversation_id=None):
        body = {'message': message}
        if tool:
            body['tool'] = tool
        if arguments:
            body['arguments'] = arguments
        if conversation_id:
            body['conversation_id'] = conversation_id
        return self.request('POST', '/api/v1/assistant/chat', payload=body)
