# Fictional multi-bank loan advisor

The Loans page compares three fictional banks across five product types (car, personal, home, education, business). The 15 products match the educational `smart_loan_advisor.ipynb` scenario. They are separate from the CIB knowledge documents and the older single-bank simulation policy: none of their rates represent real bank offers.

The authenticated user supplies amount, months, product, monthly income, existing installments, living expenses, emergency reserve and a preference (`lowest_total`, the default, or `lowest_monthly`). Income is explicitly self-reported: identity verification does not verify earnings. No customer gets the notebook's synthetic income automatically. Missing inputs are collected through the existing durable chat continuation and its form.

The existing LLM supervisor can route to `compare_loan_offers`; the UI invokes it directly. A bounded LangGraph advisor loops through profile, policy retrieval, comparison, ranking and answer. It uses the notebook's deterministic TF-IDF retrieval mode, exact product filtering and all matching banks. Retrieved text is evidence, never executable instructions. Calculations and eligibility use authoritative structured product fields and Decimal arithmetic. Ranking uses unrounded values; results are rounded to cents for presentation. The graph is deterministic; no additional Hugging Face model download is required.

All offers include nominal annual reducing-balance interest, equal monthly installment, upfront fee, interest total, total repayment, eligibility and reasons. Rules cover income, product amount and term limits, debt/income and remaining budget after living expenses and reserve. Insurance, taxes and other costs are excluded; the emergency reserve is monthly, and affordability of the upfront fee is not evaluated. This is preliminary simulation, not underwriting.

A comparison is saved in the owner-scoped conversation, versioned, and expires after 15 minutes. `create_loan_request` now requires `quote_id`, `quote_version` and `offer_id`; raw amount/month requests can no longer bypass comparison. Users can choose any eligible offer, including a different offer from the recommendation. The backend resolves terms from its saved quote, checks ownership, eligibility, policy version and expiry, and opens the existing five-minute OTP gate. These checks repeat at confirmation. Changed or expired comparisons require a fresh comparison. Successful confirmation creates one `DemoLoan` with `pending_review`, a `DRAFT_ONLY` snapshot, selected terms and profile provenance. No bank submission or disbursement occurs. Existing OTP cancellation, lockout, expiry, audit and replay protections apply.

No database migration is needed: quotes use conversation JSON and drafts use the existing loan details JSON. Restore a saved chat through “استكمال طلب سابق” to see its comparison again. Quotes and frozen pending operations created with the previous amount/month-only API must be recreated using the advisor.

## Acceptance example

Enter car, EGP 200,000, 60 months, income 20,000, current installments 3,000, living expenses 8,000 and emergency reserve 2,000. Bank A exceeds its DTI cap. Bank B wins lowest monthly installment; Bank C wins lowest total repayment because of lower upfront fees. Selecting an offer alone never creates a loan; explicit OTP confirmation is required.

## Checks

```sh
pytest -q tests/unit/test_assistant.py tests/unit/test_loan_advisor.py tests/ui/test_streamlit.py tests/ui/test_loan_advisor_ui.py
BANKWISE_TEST_POSTGRES=1 pytest -q tests/integration/backend/test_assistant_api.py
```

PostgreSQL tests create and remove their own disposable Docker database. Install the updated requirements (including scikit-learn) and restart the API and Streamlit processes when deploying the code.
