# FA-02 customer cash movements dashboard

**Verdict — PARTIAL.** Customer navigation and the dashboard are implemented. The available Python checks passed in the prepared team API environment. Streamlit interaction and browser verification remain pending.

## Files changed

| File | Change |
|---|---|
| [ui/cash_movements.py](../../ui/cash_movements.py) | Customer dashboard, bilingual copy, scoped responsive layout, filter submission, financial states and session binding. |
| [ui/app.py](../../ui/app.py) | Registers the customer page beside the overview and tags the legacy statement snapshot with its authenticated context for the account selector. Existing page indexes and handlers remain in place. |
| [tests/ui/test_cash_movements.py](../../tests/ui/test_cash_movements.py) | Adds 13 executable markup and session-binding cases and 18 Streamlit interaction cases. |
| [FA-02_DASHBOARD_IMPLEMENTATION_REPORT.md](FA-02_DASHBOARD_IMPLEMENTATION_REPORT.md) | Records verification and limitations. |

The page uses the existing read-only adapter and formats its Decimal values directly. It shows external inflows, external outflows, signed net, internal transfers, treasury deposits, unknown movement and purpose, and movement classification. Separate copy identifies empty data, exact zero, authorization and session errors, unavailable service, invalid input, invalid responses and rate limiting. The selected period defaults to the last complete Cairo month, with an inclusive start and exclusive end. A valid submission calls the adapter once; account changes outside the form can discard prior results immediately. Account options require an already-loaded statement from the same authenticated context. Without that statement the page supports all owned accounts. No financial totals are recalculated and no additional endpoint is called to discover accounts.

## Verification

From the repository root, using the previously prepared Python environment and in-memory fixtures:

```powershell
$fa02Python = Join-Path $env:TEMP 'BankWise-FA02-live-8ztrr6wz/venv/Scripts/python.exe'
& $fa02Python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/ui/test_cash_movements.py tests/ui/test_streamlit.py tests/ui/test_onboarding_ui.py tests/unit/test_cash_movement_client.py tests/unit/test_cash_movement.py tests/unit/test_cash_flow.py tests/unit/test_api_transport.py tests/unit/test_assistant.py tests/unit/test_historical.py tests/unit/core/test_auth.py -k 'not cib_summaries_match_catalog_and_official_sources'
```

- **123 passed, 0 failed, 20 skipped, 1 deselected.** The passing checks cover dashboard result markup in both languages, exact large Decimal values, empty, zero and internal-only output, invalidation on local auth context changes, the existing adapter, FA-01/FA-02 unit contracts, legacy statements and transfer gates, auth, and focused Berka behavior.
- Streamlit was unavailable in the runnable Python environments. This accounted for 18 dashboard AppTest cases and two skipped legacy UI modules at collection. Actual widget events, one GET per submission in Streamlit, UI logout/expiry, 401 handling, OTP screens and legacy UI paths remain unverified in this phase. The previously accepted live backend tests were not rerun. The unrelated Windows catalog hash test was intentionally deselected.
- An earlier run under the host Python reported one existing FA-01 endpoint test failure during the security audit write. The same case passed in the prepared environment. The host also could not collect the assistant tests because it lacked LangGraph. No backend changes were made to address these results.
- No browser screenshots were captured. The responsive CSS, keyboard navigation and actual RTL/LTR widget layout still require a runnable Streamlit build and browser validation.

## Preservation

Git staging remained empty and `git diff --check` passed. The phase adds the dashboard, focused tests and this report plus the small navigation and statement-binding changes to the existing modified `ui/app.py`. The prior Berka changes in that file were preserved. No dependencies were installed and no database, backend financial logic, migration, chat or LangGraph files were changed.
