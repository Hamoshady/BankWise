# FA-01 implementation report

**Acceptance verdict: PASS on the focused synthetic fixtures.** The new summary returned EGP 1,076.25 with separate previews of 10, 50 and 100 rows. Internal transfers were counted separately, owner isolation passed, and before/after ledger fingerprints matched. The full PostgreSQL, LangGraph and Streamlit regressions are unverified in this checkout. [Test evidence](FA-01_TEST_EVIDENCE.md)

## Entry point and contract

`GET /api/v1/assistant/spending?start=2026-01-01&end=2026-02-01` is a direct authenticated demo read route. Supply both dates as `YYYY-MM-DD`, with an exclusive end. Optional `account_id` accepts the existing UUID or 12-digit public reference. Omit it to summarize all accounts owned by the authenticated subject. The request schema rejects additional query fields, including `owner_id`.

The response includes requested start/end, `Africa/Cairo`, `EGP`, account scope, availability, inflows, outflows, internal transfer volume, net cash flow, and total/per-category transaction counts. Amounts serialize as exact decimal strings. A period without attributed transactions returns `no_transactions`, zero counts and null amounts. A period containing transactions returns `available` and can legitimately have `0.00` net or totals. The result describes records matched in the local demo ledger. The schema does not establish whether a ledger feed is complete or identify earned income or consumer purchases.

The route is registered in the normal API factory and uses the existing bearer guard, `assistant:use` permission, rate policy and KYC and account reads. The guard's authenticated subject owns the scope. The route runs only in demo mode, emits the existing style of access audit event, and returns a normal HTTP result without invoking the conversational graph. Callers needing period analysis use this endpoint. Legacy chat `analyze_spending` retains its recent statement behavior and does not call FA-01. [Router](../../src/bankwise/api/routers/cash_flow.py), [API factory](../../src/bankwise/api/main.py), [service and schema](../../src/bankwise/agents/cash_flow.py).

## Financial formulas and boundaries

The service resolves source and destination ownership independently by joining the ledger's endpoint IDs to accounts owned by the authenticated subject. Each qualifying ledger row contributes once:

| Category | Qualifying endpoints |
|---|---|
| External inflow | Destination owned by the subject and source outside the subject's accounts or null. |
| External outflow | Source owned by the subject and destination outside the subject's accounts or null. |
| Internal transfer | Both source and destination owned by the subject. The amount is reported once and excluded from external inflow and outflow. |

Net cash flow = external inflows − external outflows. The selected account, if any, limits eligible rows to movements touching that account. It does not redefine the owner of the other endpoint. An ordinary statement for the source or destination still shows the applicable debit or credit. Rows with neither endpoint owned are outside scope. Transfers are identified from ledger relationships rather than descriptions. The database aggregates all eligible rows in minor units in one SQL query. There is no preview limit, offset, float arithmetic or production ledger mutation.

Each boundary is the beginning of its Cairo calendar date, converted independently to UTC. The SQL filters `created_at >= start_utc AND created_at < end_utc`. The ledger uses timezone-aware timestamps in PostgreSQL. This uses IANA timezone data from the environment and fails closed if Cairo data is unavailable. Tests cover the January year/month boundary and both 2026 Cairo clock changes. On the spring transition, the boundary maps to the first valid instant of the shortened date.

The legacy statement reader returned a subtotal of EGP 1,025.00 over 100 of the 105 rows in the same synthetic fixture. The new summary returned EGP 1,076.25, a difference of EGP 51.25, at every preview size. [Ledger reader](../../src/bankwise/agents/banking.py), [stored timestamp and amount types](../../src/bankwise/database/models/assistant.py), [fixture](../../tests/unit/test_cash_flow.py).

## Berka display correction

`historical_result` now labels the existing latest balance as the latest in the **full historical account record** and displays its as-of date under that scope. Date-filtered inflow/outflow cards remain labeled as period totals. A missing balance displays “غير متاح” and a confirmed zero displays `0.00`. This follows the existing API query's semantics. It does not infer a period-end balance when the data does not supply one. Berka's SQL, CZK amounts, pagination and export behavior are preserved. [Historical display](../../ui/app.py), [historical SQL](../../src/bankwise/agents/historical.py).

## Exact file scope

| File | Change |
|---|---|
| [src/bankwise/agents/cash_flow.py](../../src/bankwise/agents/cash_flow.py) | Added validated request/result, Cairo period conversion and an owner-scoped aggregate. |
| [src/bankwise/api/routers/cash_flow.py](../../src/bankwise/api/routers/cash_flow.py) | Added the authenticated, read-only EGP summary endpoint. |
| [src/bankwise/api/main.py](../../src/bankwise/api/main.py) | Registered the route in the API factory. |
| [ui/app.py](../../ui/app.py) | Clarified the historical balance scope and unavailable display. |
| [tests/unit/test_cash_flow.py](../../tests/unit/test_cash_flow.py) | Added SQLite fixtures and focused service and authenticated API tests. |
| [tests/ui/test_streamlit.py](../../tests/ui/test_streamlit.py) | Added historical display assertions for observed and unavailable balances. |
| [FA-01_IMPLEMENTATION_REPORT.md](FA-01_IMPLEMENTATION_REPORT.md) and [FA-01_TEST_EVIDENCE.md](FA-01_TEST_EVIDENCE.md) | Recorded operation, outcomes, limits and preservation. |

No application dependency, migration, ledger model, confirmation implementation, chat route, checkpoint saver, policy retrieval or deployment file changed. Git staging and the pre-existing reports were preserved. [Preservation details](FA-01_TEST_EVIDENCE.md#repository-preservation)
