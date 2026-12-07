# Financial Advisor deep audit

## Current implementation

The checkout has a spending intent and two financial data readers. Demo EGP spending uses the same reader as account statements, with the latest 100 transactions and an outgoing subtotal. The Berka CZK research reader calculates full-query incoming and outgoing totals and calendar-month buckets. The demo UI shows balances and rows. The historical workspace also renders totals and a chart. Neither path produces a personalized financial plan. Evidence below is from source inspection. Live outcomes are **NOT VERIFIED**.

## Inventory and integration

Paths in this table are relative to the repository root.

| Component and symbol | Caller, input, result and storage | Status and coverage |
|---|---|---|
| `ui/app.py:chat_page/send_chat/results_view/transactions`, `ui/client.py:Client.chat/request` | User selects dataset and sends up to 1,000 characters. The UI sends bearer auth, message, optional continuation ID and arguments. It renders the typed-by-convention tool envelope and keeps visible messages in Streamlit session state. No direct SQL. | **PARTIALLY IMPLEMENTED**. `tests/ui/test_streamlit.py:test_chat_response_renders` exercises general response rendering. |
| `ui/app.py:snapshot/dashboard` | Explicit `get_statement` call. Sums received balances with Decimal, displays open account count and displayed-row count, caches snapshot until refresh or invalidation. | **IMPLEMENTED** as overview. `test_login_dashboard_and_logout_clear_session` is UI stub coverage. |
| `src/bankwise/api/routers/assistant.py:service/chat`; `src/bankwise/agents/contracts.py:ChatInput/Arguments/ALLOWED` | Builds workflow with authenticated subject, SQLAlchemy session, local planner, knowledge callback and DB saver. Accepts explicit spending tool or natural language. Commits conversation and audit. Response is a dynamic dictionary. | **PARTIALLY IMPLEMENTED**. `tests/integration/backend/test_assistant_api.py:test_jwt_and_rbac_gate_precedes_graph` covers the shared gate. No dedicated spending contract test found. |
| `src/bankwise/agents/planner.py:plan_with_llm/validate_plan`; `src/bankwise/agents/workflow.py:route` | Natural-language path sends the current message and prompt examples to the model for tool-name selection. Explicit tool bypasses planning. The standalone lexical `route` helper recognizes spending terms, while production `chat.supervisor` requires the planner for tool-less input. No financial tables. | **IMPLEMENTED** as intent routing. `test_graph_persistence.py:test_plans_allow_only_known_tools_and_one_sensitive_action` covers validation. Recorded `evaluation/supervisor/cases.json` and model JSON include an Arabic spending case. |
| `src/bankwise/agents/workflow.py:AssistantWorkflow.conversation/chat/response` | Resolves or creates owner-scoped conversation, pins dataset, validates tool arguments, routes to the info specialist, calls the database reader and returns results. State and events use `assistant_conversations` and `assistant_audit`. Native `DatabaseSaver.put/put_writes` uses graph checkpoint tables. | **IMPLEMENTED** dispatch and persistence, **PARTIALLY IMPLEMENTED** as Advisor orchestration. `tests/unit/test_assistant.py` and `tests/unit/test_graph_persistence.py` cover generic safeguards. |
| `src/bankwise/agents/banking.py:DemoBanking.read/account/require_kyc/money` | Info specialist and demo PDF route consume this service. Reads `demo_customers`, `demo_accounts`, `demo_transactions`, `demo_deposits` directly through SQLAlchemy. Gets one owned account or all owned accounts, determines row direction, adds deposit/transfer label, returns accounts, rows and outgoing subtotal. | **DEFECTIVE** when advertised as period spending/cash-flow analysis. `tests/unit/test_assistant.py:test_ownership_on_state_gate_and_statements` covers statement ownership. No spending-specific arithmetic assertions found. |
| `src/bankwise/agents/historical.py:HistoricalBanking.accounts/read/money`; `api/routers/assistant.py:history/historical_pdf` | Info specialist, history HTTP route and PDF wrapper call the reader. `berka_research_grants` and `berka_disp` scope `berka_account`; selected ID filters `berka_trans` and `berka_loan`; `banking_dataset_imports` supplies counts. Result includes statement rows, full-query totals, months, latest balance and metadata. | **IMPLEMENTED** as research cash-flow display, **PARTIALLY IMPLEMENTED** as analysis. `tests/unit/test_historical.py` checks totals, grants, filters, pagination and empty windows. |
| `ui/app.py:historical_page/historical_result`, `agents/pdf.py:statement_pdf` | Research page requests selected account, optional dates and page. Shared renderer shows cards, chart and rows. PDF invokes unfiltered history with the selected account, separately from the date-filtered screen. | **IMPLEMENTED** research visualization with display limitations. `test_historical_workspace_and_date_validation` uses stubbed responses. |
| `src/bankwise/api/routers/rag.py:query`; `src/bankwise/rag/semantic.py:SemanticRuntime.answer/grounded_selection`; `knowledge/policies/expense_analysis.md` | Assistant knowledge callback and policy UI query eligible RAG documents/chunks. Policy describes previous Cairo calendar month, editable categories, status/refund treatment and limitations. Neither branch provides financial rows to RAG as evidence for analysis. | **IMPLEMENTED** general policy help. `tests/unit/test_rag_semantic.py:test_evidence_keeps_negation_and_financial_numbers_exact` covers source fidelity, independent of personal finance. |
| `src/bankwise/database/models/assistant.py:DemoCustomer/DemoAccount/DemoTransaction`; `database/models/onboarding.py:DemoDeposit`; `database/financial_schema.py`; `database/import_financial.py:import_data` | Producing paths are onboarding approval/deposit, confirmed transfers, and the separate checked historical import. Models supply shared ledger and grant data. No Advisor-specific model, categorized purchase ledger, goals, budget or recommendation table was found. | **IMPLEMENTED** as data sources. Backend integration tests cover account numbering, reference generation, transfer and deposit behavior. |

**Actual flow.** `chat_page → send_chat → Client.chat/request → POST assistant.chat → service → AssistantWorkflow.chat → supervisor → info specialist → DemoBanking.read` or `HistoricalBanking.read → AssistantWorkflow.response → results_view`. The graph puts financial output under `results[].data`. Without a knowledge result, the answer is a generic Arabic completion message. With a knowledge result the workflow concatenates its answer text. The direct history path is `historical_page → assistant.history → HistoricalBanking.read → historical_result`. It bypasses LangGraph and the LLM.

## Calculations, boundaries and verified defects

| Finding | Static evidence | Impact |
|---|---|---|
| D1 · Spending tool dispatches to a statement reader | `agents/workflow.py:AssistantWorkflow.chat.specialist` calls `DemoBanking.read` for the tool. `agents/banking.py:DemoBanking.read` branches for withdrawals/deposits but has no spending branch. It orders by timestamp and ID and takes 100 rows before summing external outgoing amounts. `planner.py:DESCRIPTIONS` advertises spending and cash flow, including a month-specific example in `plan_with_llm`. | Requests can receive a success message for a different scope. A larger history or different period can yield a misleading subtotal if consumed as spending. No full-period credit total, net or category totals. |
| D2 · Selected-account direction is not owner-wide direction | `DemoBanking.read` builds `ids` from the selected account when supplied. Row direction is internal only when both endpoints are in that set. For the owner-wide path, both owned endpoints are in scope and the subtotal excludes those rows. | A transfer between the same customer's accounts appears as an outflow from one selected account and an inflow to the other. That is valid account movement, but insufficient for treating it as customer spending. The current response lacks the separate owner-wide transfer label needed to make that distinction explicit. |
| D3 · Demo UI hides the computed subtotal | `ui/app.py:results_view` displays the accounts and transaction table for the demo result. It never renders `outgoing_total`. | The tool label suggests analysis while the customer sees statement rows and generic completion. |
| D4 · Research totals and balance have different scopes | `HistoricalBanking.read` applies filters to rows, groupings and totals; latest balance comes from a separate unfiltered query. `historical_result` displays the actual as-of date but replaces a missing balance with zero. `period_start/end` are min/max matching row dates, and the response omits the requested date window. | A filtered report can show a balance outside the period. An account without historical balance data appears to have zero. Consumers cannot infer the requested boundaries from the matched dates alone. |
| D5 · Missing period in chat | `contracts.py:ALLOWED/Arguments` permit only the relevant account selector for spending. `HistoricalBanking.read` receives no date parameters via `workflow.py:specialist`. `history` uses typed inclusive dates, while demo chat has no dates at all. | A user asking for this month's finances receives an unbounded research result or latest demo rows. |
| D6 · Research missing and unknown data are under-described | `HistoricalBanking.read` sums only the known type groups and counts every matching row. Unknown direction is visible per row but has no subtotal or completeness field. `money` maps absent totals to `0.00`. Missing months are omitted. `historical_result` converts chart values to float and presents zero for missing latest balance. | Empty windows, missing amounts and unknown types can appear financially complete. Sparse charts can hide inactive or unavailable periods. Float conversion affects presentation only. |

**Money and signs.** Demo `DemoTransaction.amount` is positive integer minor units. `DemoBanking.money` converts to fixed-decimal strings without binary floating-point aggregation. Endpoint membership determines debit/credit, and deposit metadata identifies staff-issued credits. Berka uses `Numeric(18,2)`; SQL sums raw amounts for `PRIJEM` credits and `VYDAJ/VYBER` debits. Unknown types contribute zero to the two sums. The importer parses decimals and retains original categories and types. The reader assumes source values follow the type-based convention, with no sign reconciliation. Data-level sign/null distribution is **NOT VERIFIED**. EGP and CZK stay separate. [Demo models](../../src/bankwise/database/models/assistant.py), [Berka schema](../../src/bankwise/database/financial_schema.py), [importer](../../src/bankwise/database/import_financial.py).

**Ledger behavior.** The demo ledger contains recorded transfers and staff deposits. It has positive amounts and unique operation/reference constraints, but lacks purchase/merchant details, posted/pending/reversed/refund status or refund linkage for analysis. `AssistantOperation.status` tracks authorization workflow, separate from ledger rows. Berka enforces transaction primary-key identity. Neither reader classifies economic duplicates, pending entries, reversals or refunds. Historical operation/type fields alone are insufficient to infer modern status semantics. Historical dates are calendar dates and the history route includes both selected endpoints. Demo timestamps are timezone-aware in the model and displayed as UTC in the UI. There is no Cairo-month aggregation in the demo path. Zero income and savings rates have no code path. Empty demo results return an empty row list and zero outgoing, with no data-completeness signal. Zero-denominator comparisons and missing-data behavior need explicit future contracts.

## Advisor-facing API

All paths below share prefix `/api/v1/assistant` and require a bearer JWT, `assistant:use` permission and the shared `rag_read` rate policy through `principal_for`. `service` passes `principal.subject_id`; the payload has no customer-owner override.

| Method and path | Contract and behavior |
|---|---|
| POST `/chat` | `ChatInput` requires trimmed message length 1–1000. Optional UUID `conversation_id`, `tool` allowlist, `dataset` demo or berka and strict `top_k` 1–10. Spending supports UUID/12-digit `account_id` in demo or strict positive `historical_account_id` in Berka. Both together and dataset-incompatible arguments are rejected by the specialist. Output contains `conversation_id,status,answer,planner,run_id,trace,dataset,results,missing,operation`, plus model label for model-routed chat. |
| GET `/history` | Optional integer `account_id > 0`, typed inclusive `start/end`, `offset` 0–100000. Defaults to first granted account and 100 rows at offset zero. Returns month buckets, totals, loans, rows, accounts, latest/as-of, dataset/source flags and pagination. `start > end` is invalid. |
| GET `/statement.pdf` and GET `/history/statement.pdf` | Optional demo account reference, or required positive research account ID. Uses existing reader plus `statement_pdf`. Returns PDF bytes. No date filtering on PDF routes. |
| GET `/conversations/{conversation_id}`, `/recent-conversations`, `/audit`, `/checkpoints` | Owner-scoped workflow and audit metadata. Conversation reopening returns continuation fields with an empty result list. Checkpoint list emits summaries, while the underlying saver persists richer state. |

Illustrative, abbreviated examples with synthetic data:

```json
{"message":"Analyze spending","tool":"analyze_spending","dataset":"demo","arguments":{}}
```

```json
{"status":"completed","dataset":"demo","results":[{"tool":"analyze_spending","data":{"accounts":[],"transactions":[],"currency":"EGP","demo":true,"limit":100,"outgoing_total":"0.00"}}]}
```

```json
{"dataset":"berka","currency":"CZK","historical":true,"selected_account_id":1,"incoming_total":"100.00","outgoing_total":"25.00","monthly":[{"month":"1998-01","credit":"100.00","debit":"25.00"}],"offset":0,"limit":100}
```

`api/errors.py:install_error_handlers/error_response` maps exceptions to sanitized envelopes with a request ID. Authentication 401, permission or KYC 403, unknown/unowned resources 404, frozen-state/dataset workflow conflicts as applicable, invalid args/date or dataset switches 422, throttling 429 and unavailable services or handled DB errors 503. The confirmed-operation pending conflict is 409. No dedicated Advisor endpoint or response schema, explicit date semantics in chat, financial provenance contract, or structured insufficient-data reason. [Routes](../../src/bankwise/api/routers/assistant.py), [contracts](../../src/bankwise/agents/contracts.py), [errors](../../src/bankwise/api/errors.py).

## UI and AI assessment

- **Demo:** Arabic chat and source selector, generic starters, loading spinner, error handling through `attempt`, empty transaction message, overview cards, statement drilldown and manual refresh. `results_view` has no financial plan, analysis-specific controls, category chart, comparison chart or recommendation view. `chat_page` has no spending-date fields. Session history is ephemeral in the UI and conversation restore returns continuation metadata. [UI](../../ui/app.py), [client](../../ui/client.py).
- **Research:** Account selector, date strings validated as ISO, page selector, source and currency labels, incoming/outgoing/latest-balance cards, monthly bar chart, transaction grid with original category and historical loans. No dedicated historical fetch spinner in `historical_page`. An unavailable initial fetch can display the no-assignment message after the generic error. CSS applies RTL and responsive rules. Mobile rendering and end-to-end bilingual behavior are **NOT VERIFIED**. No full English locale switch is present. [UI](../../ui/app.py), [CSS](../../ui/style.css).
- **Deterministic analytics:** Demo integer sums and Berka type-based SQL aggregations. `installments` is separately deterministic Decimal amortization, uses the supplied rate, rounds half up and marks fees and insurance excluded. It provides no underwriting.
- **Rules and statistics:** Direction, known Berka operation labels, raw category codes and KYC eligibility are rule-based. Monthly group-by buckets are descriptive aggregation. No behavioral scoring, anomaly model, trend estimator, forecasting or recommendation inference is wired.
- **LLM:** Bilingual system prompt, few-shot examples and finite vocabulary in `plan_with_llm`. Current message is the planner input. The llama.cpp path constrains output to allowed names and the in-process model uses greedy generation followed by JSON and allowlist checks. No independent confidence score. Busy runtime yields 429, missing/invalid supervisor yields 503; explicit tools remain usable. Policy Q&A can choose validated evidence and fall back to extractive behavior according to the RAG path. No Advisor-specific model training, transaction-feature engineering, financial narrative generation or evaluation found. [Planner](../../src/bankwise/agents/planner.py), [semantic runtime](../../src/bankwise/rag/semantic.py), [supervisor results](../../evaluation/supervisor/RESULTS.md), [RAG evaluation](../../evaluation/rag).

## Security and financial safety

| Severity | Finding or verified protection | Impact and follow-up |
|---|---|---|
| High · correctness | D1/D5. Generic success pairs a spending intent with a truncated or unbounded statement. | Require explicit data coverage and validated date scope before calling the response analysis. |
| High · sensitive data retention | `AssistantWorkflow.chat` keeps only continuation fields in `assistant_conversations`, yet native checkpoints include graph state and writes with `results`; `DatabaseSaver.put/put_writes` stores JSON in graph tables. `node_checkpoints` returns owner-filtered metadata. | Balance and transaction payloads can survive in database checkpoints and backups. Audit the shared retention policy and redact or replace payloads before expanding analytics. An actual disclosure or deployed retention period is **NOT VERIFIED**. |
| Medium · interpretation | D2/D4/D6. Personal spending semantics, stale/as-of balance and completeness can be misread. | Explicitly separate account movement from spending, and a measured zero from unavailable data. |
| Medium · model boundaries | `validate_plan`, `ALLOWED`, dataset enforcement and the confirmation gate constrain LLM routing. The planner handles raw user text, so a wrong allowed tool selection remains possible. The policy response is separate from financial facts. | Test multilingual misrouting and injection resistance. Preserve independent approval for existing mutation tools and require grounded output only if future narratives are added. |
| Verified owner controls | `DemoBanking.account/read` uses owner UUID plus KYC. `HistoricalBanking.accounts/read` uses a principal-to-client grant and account membership. Conversation and audit lookups are owner-filtered. SQLAlchemy expressions bind IDs and dates on reviewed paths. | No owner bypass or raw concatenated Advisor SQL was found in these flows. Runtime isolation, database roles, RLS and infrastructure boundaries are **NOT VERIFIED**. |
| Scope and logging | No bank ID tenant predicate is present in the financial readers. Dataset and per-user boundaries provide separation within this demo. Standard assistant audit events record event/subject metadata, while financial data persists via graph state as above. | Separate bank isolation is **MISSING** if multi-bank deployment is introduced. Effective log destinations, backup controls and retention are **NOT VERIFIED**. |

Architectural rules for any follow-on work:

1. Calculate from authorized, verified ledger data with an explicit dataset, currency and period.
2. Keep money arithmetic deterministic and have the server validate totals independently of inference.
3. Generate balances and transactions exclusively from read services.
4. Attach customer-specific insights to measurable evidence, coverage and relevant row references.
5. Derive identity and grant checks from the authenticated principal for each request. Treat conversation and model output as data.
6. Give Advisor code read-only ledger access. Existing account and money actions retain their independent permission, OTP, revalidation and audit workflows.

## Test coverage

| Suite | Reviewed assertions and gaps |
|---|---|
| `tests/unit/test_historical.py` | `test_grants_currency_pagination_and_full_totals` asserts 105 matches, first 100 displayed, incoming 100.00, outgoing 10400.00, remaining 5, type-specific counts and grant denials. `test_empty_and_invalid_dates` asserts zero incoming on no data and rejects reversed bounds. `test_historical_mutations_rejected_before_prepare` guards read-only dispatch. No assertion for per-month numbers, missing months, unknown type amounts, inclusivity across a month boundary, or chart totals. |
| `tests/unit/test_assistant.py` | Covers conversation and statement ownership, intent helpers, numeric validation, follow-up, retrieved instruction isolation, approval and replay, ledger rechecks, limits, disabled demo and rollback. Has numeric balance assertions for transfers. No Advisor-specific period, full-history, transfer classification or cash-flow assertions found. |
| `tests/integration/backend/test_assistant_api.py`, `tests/unit/test_graph_persistence.py` | Covers JWT/RBAC, concurrent operations, owner-scoped checkpoint and audit metadata, statement PDF, public account/transaction references and checkpoint failure persistence. Advisor response schema, result minimization, period behavior and date/account isolation across both Advisor datasets lack dedicated end-to-end coverage. |
| `tests/ui/test_streamlit.py` | Stubbed chat/UI rendering, login, approval, session isolation, research selection and invalid date feedback. No demo spending output, locale parity, mobile or chart precision assertions identified. |
| `evaluation/supervisor`, `evaluation/rag` | Saved tool-selection and policy-answer evaluations. Neither measures personalized recommendation accuracy, advisor grounding, unsafe recommendations, or financial calculations. |

No tests ran during this audit. Runtime, numerical behavior against the supplied snapshot and deployed accuracy are **NOT VERIFIED**.

## Feature gap matrix

| Feature | Status | Evidence, impact and remaining work |
|---|---|---|
| Income analysis | PARTIALLY IMPLEMENTED | `agents/historical.py:read` calculates CZK inflows by type. Demo credits are rows only. Recognize earned income only with suitable evidence and report generic inflows separately. |
| Expense analysis | DEFECTIVE | `agents/banking.py:read` caps outgoing subtotal at 100 and includes movement unsuitable as consumption. Scope a full-period amount and separate spending from transfers/cash. |
| Net cash flow | MISSING | Both readers omit an explicit net. Calculate inflows minus outflows with an agreed scope. |
| Monthly summaries | PARTIALLY IMPLEMENTED | Historical SQL groups by year/month; demo has no month grouping. Add explicit coverage and calendar semantics. |
| Category spending and high categories | MISSING | Historical `category` is a row-level source code. No aggregate or ranking. Add validated category totals from suitable data. |
| Transaction classification | PARTIALLY IMPLEMENTED | `DemoBanking.read` labels transfer/deposit and direction. Historical labels use source type/operation. Add economic categories, unknowns and corrections once data supports them. |
| Monthly comparison | PARTIALLY IMPLEMENTED | `ui/app.py:historical_result` plots monthly amounts side by side. No deltas, baseline checks or demo comparison. |
| Spending trends | PARTIALLY IMPLEMENTED | Historical visualization enables inspection of past movement. No computed trend or personal habit profile. |
| Recurring payments | MISSING | `financial_schema.py` models historical orders, but readers do not infer recurrence. Requires counterparty and cadence evidence. |
| Unusual spending | MISSING | No detector in either reader or graph. Requires usable baseline and abstention. |
| Budget planning and tracking | MISSING | No stored budgets, planning algorithm or tracking UI in models/contracts/UI. Add opt-in limits after category coverage is reliable. |
| Savings analysis and opportunities | MISSING | No denominator, verified surplus, or evidence-linked suggestions. Add reliable net-flow and recurring discretionary evidence. |
| Financial goals | MISSING | No goal state or progress calculation. Add explicit customer targets and authorized contribution history. |
| Personalized insights | PARTIALLY IMPLEMENTED | Authenticated scoped activity is personalized data; `AssistantWorkflow.response` supplies generic text. Add measurements and explanations tied to evidence. |
| AI explanations | MISSING | `plan_with_llm` selects tools. RAG explains policy. Personal financial output is structured reader data. Add fact-bound rendering first. |
| Financial recommendations | MISSING | Neither reader returns actions derived from spending. `installments` is an estimate. Evaluate traceable, limited guidance before exposure. |
| UI visualization | PARTIALLY IMPLEMENTED | Historical bars and demo overview work in code. Demo spending lacks summary cards, charts and filters. |
| Arabic support | PARTIALLY IMPLEMENTED | Arabic chat, messages, RTL styles and supervisor examples exist. Advisor-specific copy, quality and full English locale are incomplete. |
| API integration | PARTIALLY IMPLEMENTED | Assistant and history endpoints exist. Typed analysis response, completeness, scopes and date semantics are missing. |
| Security and isolation | PARTIALLY IMPLEMENTED | Source verifies owner and grant filters, RBAC and distinct datasets. Bank tenancy and checkpoint minimization are missing. Runtime isolation is **NOT VERIFIED**. |

The closest next step is an isolated, read-only demo cash-flow summary with a typed period and full-ledger aggregation. The [roadmap](FINANCIAL_ADVISOR_DEVELOPMENT_ROADMAP.md) defines how to ship that without changing shared statement or mutation behavior.
