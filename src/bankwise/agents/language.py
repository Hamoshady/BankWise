"""English financial replies formatted from trusted structured results."""
LABELS={'goal_amount':'savings goal in EGP','months':'duration in months','monthly_income':'monthly income',
'monthly_expenses':'total monthly expenses','living_expenses':'monthly living expenses','existing_installments':'existing instalments',
'emergency_buffer':'emergency buffer','income_received':'income already received this month','saved_so_far':'total saved for the goal',
'elapsed_months':'elapsed months','loan_type':'loan type','amount':'amount','birth_date':'reviewed date of birth'}
def answer(data,tool):
    if data.get('target_only'):
        target=data['monthly_target']
        return (f"Goal: {data['goal_amount']} EGP over {data['months']} months. "
                +(f"Required monthly savings: {target} EGP. " if target is not None else 'The deadline has passed; choose a new duration. ')
                +f"Current account balance: {data['current_balance']} EGP. "
                +'Your database records do not contain a complete monthly budget, so feasibility cannot yet be assessed. Balance is neither monthly income nor automatically allocated savings.')
    if tool in {'plan_savings','review_savings_goal'} and 'goal_status' in data:
        return (f"Goal: {data['goal_amount']} EGP. Confirmed savings: {data['saved_so_far']} EGP. "
                f"Remaining: {data['remaining_goal']} EGP over {data['remaining_months']} months. "
                f"Monthly target: {data['monthly_target'] or 'deadline reached'} EGP. "
                f"Monthly surplus after approved cuts: {data['monthly_savings_after_cuts']} EGP. "
                f"Projected shortfall: {data['remaining_gap']} EGP. "
                + ('Goal reached. ' if data['goal_status']=='reached' else 'Feasible under these assumptions. ' if data['feasible'] else 'Review your timeline or discretionary spending. ')
                +'Figures use your saved budget and declared contributions. No money is reserved or transferred.')
    if tool=='forecast_balance' and 'forecast_balance' in data:
        return (f"Current balance: {data['current_balance']} EGP. Estimated month-end balance: {data['forecast_balance']} EGP. "
                f"Remaining income: {data['remaining_income']} EGP; remaining expenses: {data['remaining_expenses']} EGP. "
                'Estimate assumes recurring income and evenly spread expenses; it is not a guarantee.')
    if tool=='financial_summary' and 'ledger' in data:
        ledger=data['ledger'];summary=data.get('summary')
        text=f"Combined demo balance: {ledger['current_balance']} EGP. Previous month: {ledger['month']}. "
        text+=f"Incoming transfers: {ledger['incoming_transfers']} EGP; outgoing: {ledger['outgoing_transfers']} EGP. " if ledger['has_records'] else 'No transactions recorded for the previous month. '
        if summary:text+=f"Saved monthly budget: income {summary['income']}, expenses {summary['expenses']}, surplus {summary['net_savings']} EGP. "
        return text+'Transfers are not automatically treated as income or expenses.'
    if tool=='analyze_spending' and 'spending_monthly' in data:
        return f"Average classified monthly expenses: {data['spending_monthly']} EGP. Unclassified transactions: {data['unclassified_transactions']}. Based on three completed calendar months, excluding internal transfers."
    if tool=='check_eligibility' and 'offers' not in data:
        if data.get('missing'):return 'Insufficient information for your loan allowance. Complete your saved financial profile and identity review: '+', '.join(LABELS.get(k,k) for k in data['missing'])+'.'
        return f"Loan allowance: {data['decision']}. Estimated maximum monthly payment: {data['max_installment']} EGP. Educational policy only (12% interest, 35% debt ratio). This is not bank approval."
    if 'offers' in data:
        rec=data.get('recommendation')
        return (f"Suggested offer: {rec['policy_id']}; monthly payment {rec['monthly_payment']} EGP, total repayment {rec['total_repayment']} EGP. " if rec else 'No offer matches the supplied profile. ')+ 'Fictional banks and policies. Preliminary assessment, not credit approval.'
    if data.get('validation_error'):return 'The budget is inconsistent. Category totals must not exceed total expenses, and elapsed months must not exceed the goal duration.'
    return data.get('answer')
