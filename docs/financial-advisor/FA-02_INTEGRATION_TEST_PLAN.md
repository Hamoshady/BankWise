# FA-02 integration test plan

**Status:** proposed execution plan. The audit reviewed source and prior results and inspected isolated OpenAPI. It performed no integration runs, migrations, database connections, package installation or Docker actions. The prior [FA-02 evidence](FA-02_TEST_EVIDENCE.md) reports 99 safe tests passed (including every FA-01 focused test) and a separate existing Windows catalog test failure. [FA-01 integration evidence](FA-01_INTEGRATION_REGRESSION.md) records partial checks and missing runtime dependencies.

## PostgreSQL isolation and safe execution

The repository fixture in [`tests/integration/backend/conftest.py`](../../tests/integration/backend/conftest.py) skips without `BANKWISE_TEST_POSTGRES=1`. Opt-in creates a new named, labeled PostgreSQL 16 Alpine Docker container, publishes a random localhost port, uses tmpfs and a generated password, waits for readiness, and disposes of that container. A per-test fixture sets its own URL, runs the checked-in migrations to head, then truncates tables in the disposable test database. It is not a driver for a supplied `BANKWISE_DATABASE_URL` or an already-running application. Never enable it against a production or shared environment.

For the next phase, obtain explicit approval for a local disposable runner and for its use of Docker, existing migrations and synthetic writes. Verify the Docker context is the approved local sandbox, not a remote or shared engine, and that the runner has no production credentials, access, imported snapshots or persistent DB volumes. Inspect the fixture on the exact tested revision. Treat container startup, migration or cleanup failure as a failed test run. Scope cleanup to the fixture's captured random container name; record whether it was removed. If available, use a separately approved pre-migrated throwaway PostgreSQL database with dedicated credentials and a reviewed harness that verifies target identity and an isolated namespace, and creates only synthetic fixtures. The current opt-in fixture cannot reuse that database. An environment URL or a listening PostgreSQL port is not authorization.

First add the proposed `tests/integration/backend/test_cash_movement_api.py`, reusing the real app-factory test path in [`test_api.py:api`](../../tests/integration/backend/test_api.py) and the customer seeding pattern in [`test_assistant_api.py:assistant`](../../tests/integration/backend/test_assistant_api.py). Keep existing migrations. Configure demo mode through the fixture or its established state seam; include a disabled-demo check. Use the fake OCR processor already used by the backend fixture, lexical planner test double only for legacy-tool tests, signed tokens and at least one real mocked-delivery OTP login/logout/revocation scenario. Seed two owners, two accounts for one owner, an unverified owner, a permitted verified owner without qualifying movements, and a role without `assistant:use`. Use only random synthetic values and never log auth tokens, credentials or balances beyond diagnostic assertions.

### Commands for the authorized next phase

Run from the BankWise repository root. Backend-focused and UI commands below name proposed files that do not yet exist. These commands were not executed during this audit.

```powershell
# Layer 1, offline service and client contract (add the proposed client test first)
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/unit/test_cash_movement.py tests/unit/test_cash_flow.py tests/unit/test_cash_movement_client.py tests/unit/test_api_transport.py tests/unit/test_historical.py -k 'not cib_summaries and not historical_mutations'

# Layer 2, approved local Docker fixture only after the explicit safety gate above
$fa02PreviousPostgresOptIn = [Environment]::GetEnvironmentVariable('BANKWISE_TEST_POSTGRES','Process')
try {
    $env:BANKWISE_TEST_POSTGRES = '1'
    python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/integration/backend/test_cash_movement_api.py tests/integration/backend/test_assistant_api.py tests/integration/backend/test_two_factor_login.py tests/integration/backend/test_database.py
    if ($LASTEXITCODE -ne 0) { throw 'FA-02 PostgreSQL integration failed or was unverified; inspect the test summary.' }
} finally {
    [Environment]::SetEnvironmentVariable('BANKWISE_TEST_POSTGRES',$fa02PreviousPostgresOptIn,'Process')
}

# Layer 3, pinned prepared Streamlit environment
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/ui/test_cash_movements.py tests/ui/test_streamlit.py tests/ui/test_onboarding_ui.py

# Layer 4, legacy graph under installed team runtime and no model download
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/unit/test_assistant.py tests/unit/test_graph_persistence.py tests/unit/test_historical.py -k 'not cib_summaries'
```

Preserve the exit code and total, failed, skipped and deselected counts. A zero exit code with skipped required cases is not a release pass. Reproduce the Windows catalog hash case separately when relevant; the [prior integration audit](FA-01_INTEGRATION_REGRESSION.md) documents the CRLF raw-byte mismatch and matching committed/normalized hashes. Do not change policy files to make this test green.

## Integration and acceptance matrix

| ID / layer | Scenario and inputs | Acceptance criteria |
|---|---|---|
| PG-01 · full app | Main app factory, signed JWT after authorized mocked OTP, verified customer, both routes. | Both routes visible in OpenAPI and callable. Response has safe correlation/no-store headers. 401 before authentication and after logout/revocation. Route uses actual PostgreSQL session, enabled demo state and the expected synthetic owner. |
| PG-02 · ownership/RBAC | Owner A has A1/A2; owner B has B1. Try foreign UUID and public account number, missing account, extra `owner_id`, unverified customer and unauthorized role. | Same generic 404 for absent/foreign account; 422 for owner override. 403 for permission and KYC cases. B-only movement has no effect on A's counts/amounts. No response includes another subject or raw account identifier. |
| PG-03 · mixed reconciliation | Six A movements matching the current synthetic fixture, one valid treasury receipt and one contradictory receipt, and a B-only credit. Use real FK/unique constraints and timestamp types. | EGP 800.01 inflows, 37.01 outflows, 100.00 owner-internal, 763.00 net; treasury 500.00, unknown movement 7.01 and unknown purpose 337.02. Buckets sum by direction with 6 eligible, 5 verified, 1 unknown movement and 4 unknown purposes. Exact Decimal equality. |
| PG-04 · full period and account selection | 105 authorized debit rows × EGP 10.25, independent preview sizes 10/50/100 and a foreign distractor. Select A1 then A2. | Both FA-01 and FA-02 return 1,076.25 for the full outflow fixture without preview influence. No duplication from joins. When the mixed fixture selects one owned account, the transfer to the other remains internal. |
| PG-05 · real time semantics | Seed exactly at start, one microsecond before end, exactly at end, plus pre-start. Cover January month/year and both Cairo DST transitions. Repeat with two PostgreSQL session timezones in the isolated test. | Start included, end excluded, selected amount EGP 6.00 in the boundary fixture. Same UTC cutoff/authorized scope for both DB session settings. Present the caller's Cairo dates. |
| PG-06 · empty, zero, rate and availability | Empty period; one piastre in and out; internal-only period; disabled demo; force rate limit and handled database failure. | Null money/list empty vs exact 0.00 with counts; internal-only distinct from empty. 429 and 503 sanitized. No zero coercion. Legacy FA-01 schema unchanged. |
| PG-07 · read-only and rollback | Capture committed ledger/receipts and owner-visible graph/conversation/audit rows before and after several FA-02 GETs. Inject a read failure and retry in a new session. Exercise one legacy synthetic confirmation rollback and replay separately. | No application ledger, receipt, conversation, checkpoint or assistant-operation writes for this route. The expected security-sink read event is permitted. Fingerprints unchanged for tested tables; failed request rolls back/closes its session and retry sees the original state. Legacy confirmation rollback/replay produces at most one committed movement, with existing gates intact. |
| CL-01 · request and response | Capture outgoing request for both scopes, date ISO/URL encoding, no owner/dataset/offset inference, verify decoded contract. Supply non-JSON error/success, missing fields, taxonomy mismatch, and precision/malformed amounts. | Single canonical GET with correct bearer header and no body, redirects or fallback chat calls. Wrong currency/scope/dates or unreconciled amounts display unavailable. Preserve existing transport behavior for legacy callers. |
| CL-02 · errors and retry | Simulate 401, 403, 404, 422, 429 including Retry-After, 503, timeout and malformed HTML/JSON. | Typed/sanitized errors, no raw response or credential details, explicit retry for transient outcomes. Validate no automatic retry. A 401 clears state and returns to login. |
| UI-01 · lifecycle and requests | AppTest login→OTP→page→submit→filter change→rerun→logout; expired session and different next user. | No request before submit, one GET on submit/retry, no calls on locale/change-only rerenders, no visitor can see the previous session's result. Failures clear pending or stale amounts for the newly submitted filter. |
| UI-02 · amounts and states | Golden mixed, empty, zero, internal-only and unknown-heavy responses. Include same-value unknown plus treasury overlap with inflow. | External cards match server decimals, internal/verified treasury/unknown labels are separate, `UNKNOWN_PURPOSE` never renders as Other or Shopping, true zero and no data differ, exact coverage denominator and amounts. |
| UI-03 · bilingual and accessible | Equivalent Arabic/English results, browser narrow/wide scenarios, mobile overflow, keyboard and screen reader checks. | Panel direction switches RTL/LTR while sidebar/legacy pages remain RTL. Date spans, signed money and account numbers retain legible LTR order. Labels and disabled/error states accessible without color. No UI-only change modifies API values or makes another GET. |
| RC-01 · legacy | Existing FA-01 route contract and statement preview; account dashboard, legacy spending chat, loan/transfer/banking approvals, checkpoint isolation, and Berka CZK pagination and missing balance. | Legacy endpoint types and values unchanged. Chat confirmation and duplicate guards behave as before. Berka remains a separate grant-scoped CZK workspace with full-window totals, row page and unavailable balance handling. No FA-02 graph route, dataset merge or fallback interleaving. |

## Release evidence package

Record code revision and uncommitted diff fingerprint, approved runner identity without credentials, dependency lock/runtime versions, dataset fixture IDs and counts, Cairo timezone checks, test commands, per-layer outputs, categorized skipped/failed cases, and before/after non-secret ledger/checkpoint fingerprints. Include approved browser evidence for Arabic/English normal, empty, zero, unknown and error states with synthetic values only.

Release requires all named financial, security and compatibility gates to pass, with **zero minor-unit errors, zero counted-row mismatches, zero cross-owner disclosures and zero dashboard-triggered ledger or graph writes**. Any missing PostgreSQL, OTP/session, legacy, or RTL/LTR evidence remains an explicit open release gate. [Readiness and implementation order](FA-02_INTEGRATION_READINESS.md) · [Dashboard contract](FA-02_DASHBOARD_DESIGN.md)
