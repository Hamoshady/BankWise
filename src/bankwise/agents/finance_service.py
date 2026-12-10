"""Owner-scoped ledger access and persistent, self-reported planning context."""
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import case, func, or_, select

from bankwise.agents import finance
from bankwise.database.models import DemoAccount, DemoTransaction


def ledger_snapshot(bank, as_of):
    bank.require_kyc()
    accounts = bank.session.scalars(select(DemoAccount).where(DemoAccount.owner_id == bank.owner)).all()
    ids = {a.id for a in accounts}
    first = as_of.replace(day=1)
    previous = (first - timedelta(days=1)).replace(day=1)
    zone = ZoneInfo('Africa/Cairo')
    start, end = (datetime.combine(day, time.min, zone).astimezone(timezone.utc) for day in (previous, first))
    incoming = DemoTransaction.destination_id.in_(ids) & or_(DemoTransaction.source_id.is_(None), DemoTransaction.source_id.not_in(ids))
    outgoing = DemoTransaction.source_id.in_(ids) & DemoTransaction.destination_id.not_in(ids)
    internal = DemoTransaction.source_id.in_(ids) & DemoTransaction.destination_id.in_(ids)
    count, credits, debits, transfers = bank.session.execute(select(
        func.count(), func.coalesce(func.sum(case((incoming, DemoTransaction.amount), else_=0)), 0),
        func.coalesce(func.sum(case((outgoing, DemoTransaction.amount), else_=0)), 0),
        func.coalesce(func.sum(case((internal, DemoTransaction.amount), else_=0)), 0),
    ).where(or_(DemoTransaction.source_id.in_(ids), DemoTransaction.destination_id.in_(ids)),
            DemoTransaction.created_at >= start, DemoTransaction.created_at < end)).one()
    return {'as_of': as_of.isoformat(), 'month': previous.strftime('%Y-%m'),
            'current_balance': finance.money(Decimal(sum(a.balance for a in accounts)) / 100),
            'incoming_transfers': finance.money(Decimal(credits) / 100),
            'outgoing_transfers': finance.money(Decimal(debits) / 100),
            'internal_transfers': finance.money(Decimal(transfers) / 100), 'transaction_count': count,
            'has_records': bool(count), 'account_count': len(ids), 'currency': 'EGP', 'source': 'demo_ledger',
            'notice': 'حركة كل حساباتك التجريبية للشهر السابق، بدون حد 100 معاملة. التحويلات الداخلية مستبعدة من الوارد والصادر. الوارد ليس بالضرورة دخلًا والصادر ليس بالضرورة مصروفًا.'}


def context_values(tool, old, incoming):
    """Reuse a budget, but never silently reuse stale progress or received income."""
    values = {**old.get('profile', {}), **incoming}
    if tool == 'review_savings_goal' and old.get('goal'):
        values = {**old['goal'], **values}
    # Forecast income must be confirmed in each new request.
    return values


def run(tool, values, old, bank, as_of=None):
    as_of = as_of or finance.today()
    ledger = ledger_snapshot(bank, as_of)
    context = dict(old)
    if {'monthly_income', 'monthly_expenses'} <= values.keys():
        summary = finance.budget_summary(values)
        context['profile'] = {k: v for k, v in values.items() if k in finance.PROFILE}
    else:
        summary = None
    if tool == 'financial_summary':
        answer = f"رصيد حساباتك التجريبية الحالي {finance.display(ledger['current_balance'])}. "
        answer += (f"في {ledger['month']} التحويلات الواردة {finance.display(ledger['incoming_transfers'])} والصادرة {finance.display(ledger['outgoing_transfers'])}." if ledger['has_records'] else
                   f"لا توجد معاملات مسجلة في {ledger['month']}؛ لا أفترض أن مصروفاتك كانت صفرًا.")
        if summary:
            answer += f"\n\nحسب ميزانيتك: الدخل {finance.display(summary['income'])}، المصروفات {finance.display(summary['expenses'])}، والفائض {finance.display(summary['net_savings'])}."
        else:
            answer += '\n\nلبناء ميزانية وخطة ادخار، حدّد دخلك الشهري وإجمالي مصروفاتك.'
        result = {'ledger': ledger, 'summary': summary, 'answer': answer + '\n\n' + ledger['notice'], 'currency': 'EGP', 'demo': True}
    elif tool == 'forecast_balance':
        result = finance.forecast_balance(values, ledger['current_balance'], as_of)
        result['answer'] = (f"رصيدك الحالي {finance.display(result['current_balance'])}. متبقي {result['days_remaining']} يوم؛ "
                            f"الدخل المتوقع المتبقي {finance.display(result['remaining_income'])} والمصروفات المتوقعة {finance.display(result['remaining_expenses'])}. "
                            f"رصيد نهاية الشهر التقديري {finance.display(result['forecast_balance'])}.\n\n" + result['assumptions'])
    else:
        if tool == 'review_savings_goal' and old.get('goal'):
            # A review tracks the original target; a replacement is a new plan.
            values = {**values, **old['goal']}
        result = finance.savings_plan(values)
        result['answer'] = finance.plan_answer(result)
        context['goal'] = {k: values[k] for k in ('goal_amount', 'months')}
        context['progress'] = {k: values.get(k, 0) for k in ('saved_so_far', 'elapsed_months')}
        context['updated_at'] = as_of.isoformat()
    context['last_result'] = {'tool': tool, 'data': result}
    return result, context


def target_without_budget(values, bank):
    """Return the calculable target without inventing a budget or spending cash balances."""
    from decimal import ROUND_CEILING
    goal=Decimal(values['goal_amount'])
    saved=Decimal(values.get('saved_so_far',0))
    months=values['months']
    elapsed=values.get('elapsed_months',0)
    if elapsed>months:
        raise ValueError('elapsed months exceed goal duration')
    remaining=max(Decimal(0),goal-saved)
    duration=months-elapsed
    target=(remaining/duration).quantize(Decimal('.01'),rounding=ROUND_CEILING) if duration else None
    ledger=ledger_snapshot(bank,finance.today())
    answer=(f"هدفك {finance.display(goal)} خلال {months} شهور. "
            +(f"المطلوب ادخاره شهريًا {finance.display(target)}." if target is not None else 'انتهت مدة الهدف؛ حدّد مدة جديدة للمبلغ المتبقي.')
            +f" رصيد حساباتك الحالي {finance.display(ledger['current_balance'])}. "
            +'قرأت بيانات حسابك، لكن لا توجد ميزانية شهرية مكتملة لتقييم إمكانية تحقيق الهدف. الرصيد ليس دخلًا شهريًا ولا يُعتبر مخصصًا للهدف تلقائيًا.')
    return {'target_only':True,'goal_amount':finance.money(goal),'months':months,
            'monthly_target':finance.money(target) if target is not None else None,
            'remaining_goal':finance.money(remaining),'current_balance':ledger['current_balance'],
            'feasibility':None,'source':'goal_and_account_ledger','answer':answer}
