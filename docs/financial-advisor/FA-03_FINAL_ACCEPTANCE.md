# FA-03 final acceptance

**Verdict — PARTIAL.** All six FA-03 modules are implemented and run through one internal, read-only EGP service using the accepted owner scope and Cairo boundaries. The tests demonstrate exact reconciliation and safe abstention in the demo. Customer-facing HTTP and UI delivery remain pending approval. The available demo evidence cannot validate merchant recurrence, purchase categorization, earned-income affordability or real adjustment attribution.

## Implementation and evaluation

- [Architecture and file inventory](FA-03_IMPLEMENTATION_REPORT.md)
- [Spending patterns](FA-03_SPENDING_PATTERN_REPORT.md), [recurrence](FA-03_RECURRING_DETECTION_REPORT.md), [anomalies](FA-03_ANOMALY_DETECTION_REPORT.md), [budgets](FA-03_BUDGET_PLANNING_REPORT.md), [recommendations](FA-03_RECOMMENDATION_REPORT.md)
- [Reproducible thresholds and measurements](FA-03_EVALUATION_REPORT.md)
- [Security acceptance and limits](FA-03_SECURITY_ACCEPTANCE.md)

## Regression execution

```powershell
$api = Join-Path $env:TEMP 'BankWise-FA02-live-8ztrr6wz/venv/Scripts/python.exe'
& $api -X utf8 -B -m pytest -p no:cacheprovider -q -rs -s tests/unit/test_financial_intelligence.py tests/unit/test_cash_flow.py tests/unit/test_cash_movement.py tests/unit/test_cash_movement_client.py tests/unit/test_api_transport.py tests/unit/test_assistant.py tests/unit/test_historical.py tests/unit/core/test_auth.py -k 'not cib_summaries_match_catalog_and_official_sources'

$ui = Join-Path $env:TEMP 'BankWise-FA02-ui-9c86d2210b31457ebc1166fe2d2461d8/venv/Scripts/python.exe'
$env:BANKWISE_API_URL = 'http://127.0.0.1:0'
& $ui -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/ui/test_cash_movements.py tests/ui/test_streamlit.py tests/ui/test_onboarding_ui.py
```

The backend suite returned **116 passed, 0 failed, 0 skipped, 1 deselected** in 8.31 seconds. The deselection was the previously documented historical catalog byte-hash check. The synthetic SQLite service call took **19.94 ms** in the final run, including setup of SQL expressions and first-query overhead. This is a single fixture timing.

The UI suite returned **53 passed, 0 failed, 0 skipped, 0 deselected** in 39.75 seconds. It exercised the accepted FA-02 adapter and dashboard path, including both locales, plus legacy navigation, auth/OTP, transfer UI and Berka. No new FA-03 browser surface exists. Arabic and English FA-03 templates were verified structurally in the synthetic suite.

## Remaining gates and preservation

A new public route needs explicit approval under the brief. The compatible design is a separate demo-only read endpoint using the existing security guard and query model, without changing the FA-01/FA-02 responses. Its endpoint-level authentication and disposable PostgreSQL regression would require an approved isolated execution plan. Browser and localized rendering acceptance for an FA-03 customer panel must follow delivery. The previous FA-02 PostgreSQL acceptance is prior baseline evidence only.

The nine reports, one service file and one test file are the only repository additions for FA-03. Existing FA-01/FA-02 and team changes are preserved. Git staging remained empty. No package installation, lock change, production connection, migration, container or graph modification was made.

