# FA-01 test evidence

## Executed acceptance cases

The new service and the authenticated HTTP route ran with a synthetic in-memory SQLite ledger using the real SQLAlchemy models for queries and SQLite-compatible table definitions for PostgreSQL-specific defaults/constraints. SQLite fixture timestamps were normalized to UTC before insertion. No production database, migration, model download or Docker service was used.

| Case | Actual evidence |
|---|---|
| A · Pagination independence | The existing statement returned 100 rows and an EGP 1,025.00 outgoing subtotal. All three independent previews had the requested 10, 50 or 100 rows. The summary counted 105 debits and returned EGP 1,076.25 outflow and −1,076.25 net for all three. |
| B · Internal transfer | A EGP 100.00 own-account movement remained a debit in its source statement and a credit in its destination statement. The owner summary returned inflow 300.00, outflow 30.00, internal 100.00 and net 270.00. Single-account summary reclassified neither end as external. |
| C · Ownership | A second owner received inflow 30.01, outflow 300.00, internal 0.00 and net −269.99. Service and HTTP checks returned not found for another owner's requested account. Missing JWT was 401, a role without assistant permission was 403, and supplied `owner_id` was rejected with 422. Unverified KYC was denied and disabled demo returned 503. |
| D · Boundaries | January UTC bounds were 2025-12-31 22:00 and 2026-01-31 22:00. The 2026-04-24 Cairo business date was 23 hours and the 2026-10-29 business date was 25. Each fixture included the start and the final microsecond before end, excluded the row just before start and the row at end, and returned EGP 6.00 from EGP 2.00 + 4.00. |
| E · Empty versus zero | No qualifying rows returned null amounts and `no_transactions`. A debit and credit of one piastre each returned exact `0.00` net with `available`. |
| F · Exact money | Amount assertions used Decimal equality. The HTTP assertion checked decimal strings and EGP. No floating tolerance was used. |
| G · No ledger modifications | SQL capture around the summary and separate preview reads observed only SELECTs. Fixture ledger fingerprint covered all account, transaction and deposit rows ordered by primary key. A repeated acceptance execution had SHA-256 `05d31236ff88aa1b303b2913cc18d1db6bfbefb5f55ffcf87bd4261a2d3f41af` both before and after. The HTTP test independently asserted matching before/after fingerprints. The route's security event went to the in-memory audit sink. |

See [focused test source](../../tests/unit/test_cash_flow.py). UUIDs in fixtures are randomized, so absolute digests vary across runs.

## Commands and regressions

Commands used the Windows checkout and Python 3.11 with FastAPI 0.142.2, Pydantic 2.13.5 and SQLAlchemy 2.1.3 installed. Bytecode and pytest's cache provider were disabled. Reproducible final passing command:

```powershell
python -X utf8 -B -m pytest -p no:cacheprovider -q tests/unit/test_cash_flow.py tests/unit/core/test_auth.py tests/unit/core/test_guard.py tests/unit/core/test_two_factor.py tests/unit/test_historical.py -k 'not historical_mutations and not cib_summaries'
```

**85 passed, 2 deselected.** The passing set includes 7 new focused tests, 76 existing authentication/guard/OTP tests, and 2 existing Berka totals, pagination, grant, and date tests. Starlette reported an HTTPX TestClient deprecation warning. The narrower cash-flow and Berka command returned **9 passed, 2 deselected**. Direct regression checks also exercised the existing statement reader in the fixture, the actual `DemoBanking.prepare` method on a valid transfer request, and the existing lexical `route` helper for English and Arabic spending. The route-helper check ran the function in isolation from LangGraph.

```powershell
python -X utf8 -B -m pytest -p no:cacheprovider -q tests/unit/test_assistant.py tests/unit/test_graph_persistence.py tests/integration/backend/test_assistant_api.py tests/ui/test_streamlit.py
python -X utf8 -B -m pytest -p no:cacheprovider -q tests/ui/test_streamlit.py -k historical_workspace
```

The combined command encountered three collection errors because LangGraph is absent. The Streamlit module was skipped because Streamlit is absent, including the separate historical UI run. The actual `historical_result` function was separately executed with a Streamlit stand-in and passed for missing balance, verified zero and a February balance explicitly labeled as latest in the full record. This checks rendering logic only. Transfer confirmation via LangGraph, the full app factory runtime, PostgreSQL execution plans and Streamlit AppTest remain **NOT VERIFIED**. The existing PostgreSQL suite's opt-in fixture requires a disposable Docker database and runs migrations, so it was not enabled.

### Windows policy catalog check

```powershell
python -X utf8 -B -m pytest -p no:cacheprovider -q tests/unit/test_historical.py -k 'grants_currency or empty_and_invalid or cib_summaries'
```

Two Berka reader tests passed. The unchanged CIB catalog test failed on the raw hash of the CRLF checkout. The previous audit reproduced the default-encoding error without UTF-8 mode and verified that all five committed blobs and LF-normalized working copies match the manifest. It is separate from Berka SQL and FA-01. [Prior provenance evidence](FINANCIAL_ADVISOR_EVALUATION_PLAN.md#executed-scope-and-existing-evidence)

## Repository preservation

Baseline branch `main`, HEAD `7352312e8a7785e72340685aa933c1fed063bb03`, staged binary diff SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. The unstaged tracked diff was empty. Status listed the eight pre-existing audit reports under `docs/financial-advisor/` as untracked.

The final branch, HEAD and staged diff fingerprint matched the baseline. Git showed three unstaged tracked files and five new untracked FA-01 files in the [implementation file list](FA-01_IMPLEMENTATION_REPORT.md#exact-file-scope), plus the eight pre-existing reports. SHA-256 comparisons covered 401 existing paths from Git and the inspected source, test, UI and report directories. All 398 paths outside the three planned edits matched. The Python files parsed, the two reports' local links resolved, and `git diff --check` passed.
