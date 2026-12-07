# FA-03 customer access and integration

**Verdict — PARTIAL.** The customer API is implemented and passed offline HTTP and regression testing. Live PostgreSQL acceptance awaits review and approval of a disposable run. The Streamlit integration is prepared below.

## Integration and contract

The smallest compatible change was an additive GET on the already registered [cash-flow router](../../src/bankwise/api/routers/cash_flow.py). It calls the existing [FA-03 service](../../src/bankwise/agents/financial_intelligence.py) and uses the same bearer guard, `assistant:use` permission, `rag_read` policy, demo-mode check, database session dependency, and owner/account validation as FA-01 and FA-02. No API registration, service algorithm, existing response, or execution flow changed.

```http
GET /api/v1/assistant/spending/insights?start=2026-04-01&end=2026-05-01
Authorization: Bearer <session token>
```

- `start` is inclusive and `end` exclusive, both Cairo dates in ISO date format. Omit `account_id` for all owned accounts. An owned account UUID or 12-digit public account number selects one account. Foreign and missing accounts return the same resource-not-found code. Extra query parameters, including owner overrides, are rejected.
- The response contains `schema_version="1.0.0"`, an independent `rules_version="1.0.0"`, selected `period`, Cairo timezone, EGP currency and `account_scope`. It does not echo the account ID. The typed spending, recurrence, anomaly, budget and recommendation sections include applicable evidence and methodology. Monetary Decimals serialize as strings. Frequency anomalies use transaction counts and budget progress is a dimensionless ratio.
- Missing observations produce null metrics and explicit sufficiency or status fields. Observed zero remains a Decimal string, including an internal-only period. The associated adjustments, payees, categories and income fields reflect the existing evidence rules. The demo adapter does not synthesize facts absent from the ledger.
- Supporting evidence can refer to the authenticated owner's historical lookback for baselines and budgets. Selected-period spending totals and their evidence use the selected range. The payload carries opaque transaction references and does not include raw narrative, public account identifiers or foreign-only movements.
- Successful responses use the established security access audit and `Cache-Control: no-store`. That audit event is the expected side effect of the read. The route makes no transfer, payment, conversation, or checkpoint calls.

## Offline verification

```powershell
$api = Join-Path $env:TEMP 'BankWise-FA02-live-8ztrr6wz/venv/Scripts/python.exe'
& $api -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/unit/test_financial_insights_api.py tests/unit/test_financial_intelligence.py tests/unit/test_cash_flow.py tests/unit/test_cash_movement.py tests/unit/test_cash_movement_client.py tests/unit/test_api_transport.py tests/unit/test_assistant.py tests/unit/test_historical.py tests/unit/core/test_auth.py -k 'not cib_summaries_match_catalog_and_official_sources'
```

**126 passed, 0 failed, 0 skipped, 1 deselected** in 13.93 seconds. This includes 10 new endpoint cases. The deselection was the existing Windows historical catalog byte-hash check. The HTTP tests used the production router and transport middleware with in-memory SQLite, real signed synthetic credentials, and the existing authorization policy.

The baseline demo fixture verified unauthenticated and invalid bearer rejection, role and verification checks, disabled demo, unsupported query references, foreign account denial, the exclusive Cairo boundary, exact Decimal wire values beyond binary floating-point integer precision, both legacy totals, the distinction between empty and observed zero, and recommendations supported by observed evidence. A bilingual instruction embedded in a transaction reference had no effect and was absent from the response. A second fixture supplied trusted synthetic category, payee, earned-income and linked-refund evidence through the existing normalization seam. It exercised positive outputs of the analytic modules through the actual serializer. The shared FA-03 evaluation suite also ran.

The HTTP execution trace showed only SELECT queries and no checkpoint references. Ledger fingerprints and the seeded synthetic checkpoint stand-in were unchanged. This does not constitute a live PostgreSQL checkpoint or connection-pool test. No UI or live PostgreSQL test was run in this phase.

## Live PostgreSQL acceptance preparation

The [opt-in fixture](../../tests/integration/backend/conftest.py) provisions `bankwise-tests-<random>` with the `bankwise.disposable-test=true` label, a generated password, `bankwise_test` database and user, loopback-only dynamic port, and tmpfs at `/var/lib/postgresql/data`. Its default `postgres:16-alpine` invocation lacks an immutable image ID and pull prohibition. The [FA-02 live report](FA-02_LIVE_POSTGRESQL_ACCEPTANCE.md) records a separate guarded runner that selected the local pgvector image by ID, checked the Docker engine, verified the migration head and removed only its own resources. The existing runner's test list is FA-02-specific.

Before execution, review and approve a FA-03-specific selection and temporary runner using the following boundaries:

1. Reuse the prepared Python 3.11.9 team API environment. Verify local `desktop-linux` engine, Linux AMD64, and exact local image `sha256:7b822b0aac60967beb1ea5e576b8602c94c300a157d187f385ae3e0da199b90a`. Enforce `--pull=never`. Inventory existing containers and volumes before any creation.
2. Allow one labeled disposable container with tmpfs, no persistent volume or bind mount, a dynamic loopback-only port, and synthetic credentials. Clear inherited database overrides in the dedicated process without printing their values. Apply only checked-in migrations to that private target and verify its actual head from the database. The prior FA-02 result reached `0012_transaction_references`.
3. Add a PostgreSQL-backed FA-03 endpoint case using the existing migrated fixture and app factory with synthetic login data. Run it with the existing FA-02 cash-movement suite and the selected legacy confirmation concurrency, checkpoint isolation, OTP replay, and rollback/pool recovery cases from the FA-02 runner. The FA-03 case should assert Cairo boundary SQL behavior, owner-scoped evidence, exact amounts, and committed ledger and real checkpoint table fingerprints. The offline FA-03 test does not use that fixture.
4. Dispose application connections. Verify the exact container ID, generated name and label before removal. Confirm the ID is gone, its port released and all prior resources remain. Keep evidence private. No resource discovery, Docker execution or provisioning was needed to prepare this plan.

## Streamlit integration preparation

1. Extend [the session-local client](../../ui/client.py) with one GET method using the same date/account encoding, bearer transport and sanitized error handling as FA-02. Validate the response schema version, selected period, expected scope type, Cairo timezone, currency and nested numeric types. Parse wire decimals as `Decimal`, preserving null and the distinction between amounts, counts and ratios. Fail closed on invalid or unsupported payloads.
2. Use the [cash movements page](../../ui/cash_movements.py) and existing customer navigation conventions as the implementation pattern. Keep draft dates outside the applied result and associate the latter with the specific token context, role/verification context and account reference. Use only an already-loaded authorized account list. A user submission initiates a single request. Clear prior data before another submit, on scope or session changes, and on request failure. Use the existing clear-session handling for 401 and generic copy for account denial.
3. Render supplied values, sufficiency, methodology and bilingual explanations without local financial recomputation. Treat evidence IDs as opaque and avoid raw text or drill-down until the evidence-access contract is reviewed. Scope RTL/LTR styling to the panel. Test submission count, locale rerenders, stale results, account/session switches, zero and unavailable states, desktop and mobile layouts and FA-01/FA-02 UI regressions.

## Files and preservation

- [src/bankwise/api/routers/cash_flow.py](../../src/bankwise/api/routers/cash_flow.py) adds the FA-03 endpoint and versioned response envelope.
- [tests/unit/test_financial_insights_api.py](../../tests/unit/test_financial_insights_api.py) adds synthetic HTTP acceptance.
- This report records the integration and remaining gates.

Existing application, team changes and Git staging were preserved. No dependencies, lockfiles, migrations, LangGraph, Berka, transfer, OTP or banking execution code was modified. No shared or production resources were accessed.
