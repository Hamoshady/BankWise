# FA-02 backend integration report

**Verdict: PARTIAL.** The backend integration suite is implemented and its safe subset passed. All eight real PostgreSQL cases remain unverified. The existing application was left unchanged.

## Repository and scope

The local Git root is `E:/AI/Depi_5_agentic ai/pro/bankwise/bankwise_new/BankWise`, with origin `https://github.com/Hamoshady/BankWise.git`. The branch was `main` at `7352312e8a7785e72340685aa933c1fed063bb03`. The [readiness report](FA-02_INTEGRATION_READINESS.md), [dashboard design](FA-02_DASHBOARD_DESIGN.md) and [integration plan](FA-02_INTEGRATION_TEST_PLAN.md) were reviewed alongside the [cash-flow router](../../src/bankwise/api/routers/cash_flow.py), [auth dependencies](../../src/bankwise/api/deps.py), [models](../../src/bankwise/database/models/assistant.py), [receipt models](../../src/bankwise/database/models/onboarding.py), [graph schema](../../src/bankwise/database/graph_schema.py), and the [PostgreSQL](../../tests/integration/backend/conftest.py), [API](../../tests/integration/backend/test_api.py) and [assistant](../../tests/integration/backend/test_assistant_api.py) fixtures.

Only two files were added:

- [`tests/integration/backend/test_cash_movement_api.py`](../../tests/integration/backend/test_cash_movement_api.py) covers the real application router and isolated database path plus four always-safe deterministic adjustment cases.
- `docs/financial-advisor/FA-02_BACKEND_INTEGRATION_REPORT.md` records this run and the authorization boundary.

## Test assertions added

| Cases | Coverage |
|---|---|
| Mixed reconciliation and immutable reads | Exact outflow EGP 37.01, inflow EGP 800.01, net EGP 763.00, internal EGP 100.00, verified treasury EGP 500.00, unknown movement EGP 7.01 and gross unknown purpose EGP 337.02. Checks all legacy FA-01 fields, each direction's bucket amounts, separate internal accounting for an owned account, separate Bob totals and absence of foreign identifiers. |
| Authorization and validated input | Real test OTP login and logout/revocation, owned number accepted, foreign number and UUID denied like a missing account, unverified customer and missing permission denied, invalid dates/account inputs and injected owner/adjustment fields rejected, disabled demo rejected. |
| Cairo dates | Three PostgreSQL cases for the January year/month boundary and both Cairo clock changes in 2026. Include an entry exactly at start, a microsecond before end, a pre-start entry and an entry exactly at end. |
| Empty, zero and adjustment-like entries | Null monetary empty response versus exact 0.00 net. Opposite entries with the same amount and timestamp remain ordinary movements with unknown purpose. Four synthetic trusted-evidence checks exercise linked/unlinked refunds and reversals, keep unknown purpose, and prevent original ID exposure. There is no live adjustment source for the demo. |
| Preview and legacy regressions | Exact EGP 1,076.25 for 105 outgoing entries at independent 10/50/100-row preview sizes. Legacy statement returns 100 rows and EGP 1,025.00 preview subtotal; legacy FA-01 returns the full period. Explicit prepare, wrong OTP, confirmation, and duplicate confirmation keep one movement and the expected balances. |
| Ledger and LangGraph verification | The workflow first produces an actual legacy conversation with checkpoint and write rows. The test takes ordered content fingerprints before and after the reads for accounts, transactions and receipts, and separately for checkpoints, checkpoint writes, conversations, assistant operations and assistant audit rows. It asserts SELECT-only SQL on the tested API requests and records four hash values as pytest properties for the future run. |

The new test file is untracked. The PostgreSQL assertions have not run.

## Commands and observed results

Commands ran from the BankWise repository root with PostgreSQL opt-in explicitly set to `0` in the process environment. Python bytecode and pytest caching were disabled.

```powershell
$env:BANKWISE_TEST_POSTGRES = '0'
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/integration/backend/test_cash_movement_api.py
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/unit/test_cash_movement.py tests/unit/test_cash_flow.py tests/unit/core/test_auth.py tests/unit/core/test_guard.py tests/unit/core/test_two_factor.py tests/unit/test_api_transport.py tests/unit/test_historical.py -k 'not historical_mutations and not cib_summaries'
python -X utf8 -B -m pytest -p no:cacheprovider -q --collect-only tests/integration/backend/test_assistant_api.py tests/integration/backend/test_two_factor_login.py tests/unit/test_assistant.py tests/unit/test_graph_persistence.py
```

| Check | Observed result |
|---|---|
| New integration module, offline mode | **4 passed, 8 skipped**. The skipped cases require the isolated PostgreSQL fixture. |
| Existing safe regressions | **99 passed, 2 deselected**, including all seven FA-01 tests. The two explicit exclusions were the historical graph mutation case and known Windows CIB raw-byte checksum case. One TestClient deprecation warning. |
| Legacy PostgreSQL/graph suite collection | **Four collection errors**, zero tests run. The local environment lacks LangGraph. No fixture executed. |
| Supplemental legacy checks | The first two groups from the earlier [FA-01 isolated harness](FA-01_INTEGRATION_REGRESSION.md) ran again. Existing lexical routing, planner validation, transfer preparation, method-level OTP rejection, confirmation, transaction rollback and duplicate confirmation passed in SQLite memory. No native graph orchestration was exercised. |
| Supplemental isolated FA-02 HTTP check | Mounted only the real FA-02 router in FastAPI, created a synthetic SQLite ledger and pre-existing checkpoint/write rows in memory, then called the authenticated endpoint. It returned EGP 10.25 outflow and executed only SELECTs. Both fingerprints below matched. |

The supplemental HTTP check used the new module's `fingerprint` helper and the existing `tests/unit/test_cash_flow.py:ledger` fixture. It did not run the application lifespan.

| Fingerprint | SQLite before | SQLite after | PostgreSQL |
|---|---|---|---|
| Ledger including receipts | `0d8fee5fdbe4e4d4ad72ff1fabd6ceda3ecd4c96438b84145dc51307ba38d6b8` | `0d8fee5fdbe4e4d4ad72ff1fabd6ceda3ecd4c96438b84145dc51307ba38d6b8` | Not measured |
| Checkpoints, writes and assistant state tables | `27327a67ebdcaea7262a0f7b0fe7fb42f2d99e38b5dda32c234c733483b98089` | `27327a67ebdcaea7262a0f7b0fe7fb42f2d99e38b5dda32c234c733483b98089` | Not measured |

Fixture UUIDs are generated per run. Fingerprint comparisons are within one run.

## PostgreSQL authorization and remaining blockers

No explicitly approved disposable PostgreSQL instance was identified. A database URL environment variable existed, but its value was not inspected and no connection was made. The repo's fixture starts its own named PostgreSQL 16 Docker container on a random loopback port, runs the existing migrations and truncates/loads synthetic test data. It does not attach to a supplied URL. None of those actions were performed.

The exact requirement for the live gate is explicit authorization to run the existing fixture on an approved local disposable Docker context, including temporary container creation, application of existing migrations, synthetic writes and cleanup, with the team backend dependencies available. Alternatively, supply an explicitly approved pre-migrated disposable PostgreSQL target and authorize a reviewed fixture adaptation and synthetic writes for that target. A prepared environment with LangGraph and ReportLab is also required for the full existing backend regressions. The authoritative live result must include PostgreSQL test counts and ledger/checkpoint fingerprint equality before the integration gate passes.

## Git before and after

Baseline status showed no staged changes. Existing tracked unstaged changes were `src/bankwise/api/main.py`, `tests/ui/test_streamlit.py`, and `ui/app.py`. Earlier FA-01/FA-02 code, tests, and reports were present as untracked work. The staged binary diff SHA-256 was `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`; the tracked unstaged binary diff SHA-256 was `7914bc52b2b7d5e690538c5e5c0575fbadbecb032ef938d3316969b0980f4880`. The pre-existing 418-path content fingerprint was `ed123ce0fbfd8515744e5574b4f0ef786d6e885289a11554897d1709e396dc04`.

After verification, branch, HEAD, both diff hashes and the fingerprint of all 418 pre-existing paths matched. Git status gained only the test file and this report, both untracked. Python syntax, report links and whitespace checks passed. No staging, commit or push occurred.
