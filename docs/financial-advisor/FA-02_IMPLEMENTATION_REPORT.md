# FA-02 cash movement implementation

**Focused acceptance passed.** The EGP demo now has an authenticated read-only movement summary. It derives verified directions and treasury deposits, reports internal transfers separately, and explicitly returns unknown purpose where purchase evidence is unavailable. No ledger rows are written.

## API and UI integration

`GET /api/v1/assistant/spending/movements?start=2026-01-01&end=2026-02-01` uses the FA-01 date and optional account input. The existing `GET /api/v1/assistant/spending` response remains identical. The new route returns the base fields plus the taxonomy version, movement buckets, treasury and unknown subtotals, and coverage counts. A bucket includes direction, movement type, purpose, rule ID, taxonomy version, evidence source, verification and linkage statuses, explanation, amount and count. No transaction IDs, receipt metadata or counterparty identifiers are exposed.

The route is added to the already registered cash-flow router, uses its bearer/RBAC/rate dependency, and audits `assistant.spending_movements_read` in the existing security sink. It has no chat, checkpoint or Graph integration. The current Streamlit UI keeps its demo statement and Berka research views. The proposed minimal future UI binds an account/date form to the new direct endpoint and maps `UNKNOWN_PURPOSE` to “غرض غير معروف” / “Unknown purpose”, separate from “Not applicable”. Show the unknown amount alongside treasury and internal movements. No UI wiring is included in this layer. [Router](../../src/bankwise/api/routers/cash_flow.py), [UI](../../ui/app.py), [design](FA-02_CATEGORIZATION_DESIGN.md).

## Accounting and provenance

- `scoped_cash_flow_rows` gives both endpoints the same verified customer, owner-filtered account scope, and Cairo dates converted to UTC. Start is inclusive and end is exclusive. Selecting one account restricts rows touching it while preserving owner-wide detection of internal movements.
- SQL groups by owner membership, source presence and linked treasury receipt existence. The `DemoDeposit.transaction_id` uniqueness constraint means its left join yields at most one receipt per eligible transaction. The query reads neither receipt notes nor actor details. There is no statement limit and the service runs with autoflush disabled.
- All FA-02 base amounts come from one aggregate read, using integer piastres. Each row is allocated to one direction and one bucket. **External net = external inflow − external outflow.** Treasury deposits are a subset of inflow; owner-internal volume is separate. Unknown movement and unknown spending-purpose subtotals sum positive magnitudes across directions and may overlap other subtotals. They are never extra amounts to add to net or flow totals.
- Conflicting receipt evidence changes the movement verdict to unknown while leaving FA-01 direction and amount intact. Counts and amounts are preserved. An empty period has no buckets, zero counts, and null monetary totals. A populated period can have exact `0.00` values and zero net.
- There is no trusted refund/reversal schema in the demo. An optional pure classification boundary accepts only source-verified adjustment types. It marks a verified original link only when already established by a trusted adapter. An unlinked verified event retains its verified type with unknown purpose. Neither case assigns an original spending category. No HTTP input, database reader, or writer supplies this evidence in the demo. The adjustment branches are tested with synthetic trusted facts only.

Sources include the [shared scope and FA-01 query](../../src/bankwise/agents/cash_flow.py), [movement service](../../src/bankwise/agents/cash_movement.py), [ledger model](../../src/bankwise/database/models/assistant.py), [receipt model](../../src/bankwise/database/models/onboarding.py), and [data audit](FA-02_DATA_AUDIT.md).

## Exact file scope

| File | Change |
|---|---|
| [src/bankwise/agents/cash_flow.py](../../src/bankwise/agents/cash_flow.py) | Extracted the existing ownership/period relation for shared reads. Kept FA-01 response and formulas. |
| [src/bankwise/agents/cash_movement.py](../../src/bankwise/agents/cash_movement.py) | Added taxonomy v1.0.0, confidence status and evidence rules, exact rollup and coverage. |
| [src/bankwise/api/routers/cash_flow.py](../../src/bankwise/api/routers/cash_flow.py) | Added guarded `/spending/movements` without altering the prior handler. |
| [tests/unit/test_cash_movement.py](../../tests/unit/test_cash_movement.py) | Added 12 synthetic cases reusing the existing FA-01 fixture. |
| FA-02 implementation, [test evidence](FA-02_TEST_EVIDENCE.md), and [coverage](FA-02_CLASSIFICATION_COVERAGE.md) reports | Recorded the contract, tests, counts and environment limits. |

Berka schema, reader, pagination and UI were preserved. Ledger models, migrations, authentication implementation, OTP/confirmation flows, OCR, RAG, LangGraph and deployment files were untouched. No dependency was installed. [Git verification](FA-02_TEST_EVIDENCE.md#repository-preservation).
