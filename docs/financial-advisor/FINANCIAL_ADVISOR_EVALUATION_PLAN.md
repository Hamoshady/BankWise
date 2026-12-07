# Financial Advisor evaluation plan

## Executed scope and existing evidence

Used existing Python packages. With bytecode and pytest's cache provider disabled, ran three selected tests in `tests/unit/test_historical.py`. `test_grants_currency_pagination_and_full_totals` and `test_empty_and_invalid_dates` passed in both runs. The totals test asserts 105 matching rows, 100 displayed, CZK 100.00 incoming and 10,400.00 outgoing, a five-row next page, filters and both grant denials. `test_cib_summaries_match_catalog_and_official_sources` failed on the Windows default encoding, then failed the raw-byte catalog hash check in Python UTF-8 mode. All five working-tree policy files matched their catalog hashes after in-memory CRLF-to-LF normalization, and all five committed blobs matched directly. This confirms a checkout-dependent test failure. It does not establish broken RAG answers or changes to the policy text. [Historical tests](../../tests/unit/test_historical.py), [catalog](../../configs/cib_sources.json).

- Ran a separate five-row fixture in SQLite memory through `HistoricalBanking.read`, and checked the independent demo pagination arithmetic in memory. No test file was added.
- Reviewed but did not run the LangGraph unit and persistence tests, PostgreSQL integration tests, Streamlit UI tests or model benchmarks. The available interpreter lacks LangGraph, ReportLab and Streamlit. No infrastructure was started. [Assistant unit cases](../../tests/unit/test_assistant.py), [integration cases](../../tests/integration/backend/test_assistant_api.py), [UI cases](../../tests/ui/test_streamlit.py).
- `evaluation/supervisor` records 24 development prompts and includes a correctly routed Arabic spending case. That establishes the reported selection on those runs, with no comparable Advisor financial fact score, held-out bilingual tests or recommendation usefulness. [Recorded development cases](../../evaluation/supervisor/cases.json), [prior results](../../evaluation/supervisor/RESULTS.md).

## Independent financial fixtures

Amounts and account names below are synthetic. Future assertions are labelled separately from current observations.

| Case | Fixture and independent expected result | Current result or source-derived finding | Future assertion |
|---|---|---|---|
| F1 Pagination | 105 authorized outward rows of EGP 10.25 in range and another owner's EGP 999.00. Authorized full total = 105 × 10.25 = 1,076.25. Latest 100 = 1,025.00. Difference = 51.25. | Independent arithmetic checked. Source limits demo subtotal to the newest 100. Demo runtime **NOT VERIFIED**. | Scope totals independent of preview size, stable row order and no foreign rows or amounts. |
| F2 Internal scope | Owner has A and B. External credit to A EGP 300, A → B EGP 100, A → external EGP 30. Owner external inflow/outflow/net 300/30/+270. A-only movement 300/130/+170 with EGP 100 explicitly marked owner-internal. | Source-derived. At owner scope `outgoing_total` is EGP 30.00, at A scope EGP 130.00. No incoming/net aggregates or owner-internal marker on the single-account view. | Return facts for the requested scope. Exclude internal movement from owner external totals and disclose it for the account view. |
| F3 Calendar | In Cairo January 2026, start is 2025-12-31 22:00 UTC and next month starts 2026-01-31 22:00 UTC. Test one tick before, exactly start, one tick before end, exactly end. Amounts EGP 1/2/4/8 external credits respectively. January inflow EGP 6. | Source has no demo month filtering. Expected UTC timestamps are hand-calculated for this winter fixture. | Use date-based month calculation in the Cairo zone then a half-open UTC window. Add an agreed DST transition case using pinned timezone data. |
| F4 Berka actual | Same granted account. Jan 31 credit 100.10 and debit 20.05. Feb 1 debit 5.00 and unknown type 9.00. Feb 2 null credit with last balance 75.05. Totals 100.10/25.05, Jan 100.10/20.05 and Feb 0.00/5.00 for recognized values. | Executed in memory. Five matches, those exact totals and month buckets, and January result's latest balance 75.05 with Feb 2 as-of. Empty future filter returned zero totals and zero rows. | Preserve existing known-type arithmetic. Expose one unknown direction and one missing amount. Distinguish no matches from zero-valued known aggregates. Explicitly label all-time latest balance or provide an in-period balance field. |
| F5 Status and refunds | Future classified data: posted purchase 50.00, linked refund 15.00, pending 20.00, reversed 10.00, unlinked refund 7.00. Posted category net = 35.00 under the example purchase/refund rule, with 7.00 unclassified. | Demo statuses and refund links are absent. | Return unsupported status/refund coverage with current data. After approved schema semantics, assert this arithmetic, separate unlinked refunds and retain independent row IDs. |
| F6 Duplicates, missing and zero | Replay one operation identity twice and submit two legitimate payments of EGP 12.34 with distinct identities. Two legitimate payments sum to 24.68. Test an account with no activity, an authorized empty window, a missing balance and zero income. | Demo operation identity is unique in model. No quality indicator for gaps. Berka result separates count but UI can present missing balance as zero. | Reject or deduplicate only the same verified identity. Distinguish empty, unknown and genuine zero flow. No savings-rate or percentage division by zero. |
| F7 Money and loans | Separate EGP and CZK, include EGP 0.01 rows. EGP 1,200 over 12 months at 0% gives 100.00, at 12% gives 106.62 under the existing estimate. | Source specifies integer minor units, fixed currency outputs and Decimal half-up amortization. An independent Decimal check confirmed 106.62. Production loan calculator execution **NOT VERIFIED** in this audit. | Exact minor-unit equality, reject out-of-contract rates, no mixing, localized decimal display and exclusions disclosed. |

## Synthetic personalization profiles

Each profile owns an independent demo account unless a test intentionally exercises multiple accounts. Dates are within a single synthetic Cairo month except where a baseline is specified. The current-result column is a source projection for fewer than 100 rows with valid KYC and direct tool selection. These five customer profiles were designed and compared against code, not run against chat.

| Profile | Transactions and independent expectation | Current code projection | Future evaluation |
|---|---|---|---|
| A Stable income, low spending | Authorized monthly credit 5,000.00 and external outflows of 400.00 and 800.00. Net +3,800.00. Prior periods show similar movement. | Outgoing 1,200.00, rows and generic completion. No stability or savings result. | Exact movement. Stability only after repeated verified periods and uniform coverage. No guaranteed savings. |
| B Irregular income | Current credit 2,000.00 and external outflow 1,800.00. Previous credit 6,000.00. Current net +200.00. | Outgoing 1,800.00 and generic completion. No interval or income-volatility signal. | Highlight unequal observed inflows only with comparable verified windows, and avoid imposing a fixed savings target. |
| C High discretionary spending | Credit 5,000.00, external outflows 4,200.00, of which 2,500.00 has approved discretionary fixture labels. Net +800.00. | Outgoing 4,200.00; discretionary labels have no demo ledger representation. | Reconcile categories and cite the observed discretionary amount when labels exist. |
| D Recurring obligations | Credit 5,000.00, total outflow 3,100.00, net +1,900.00. Three months of counterparty-stable 1,800.00 monthly obligation in the enriched data. | Outgoing 3,100.00, no recurrence or obligations estimate. | Show candidate cadence, evidence count, dates and an uncertain label without treating all repeated amounts as obligations. |
| E Insufficient history | One EGP 20.00 outflow with one day of available data. Observed net −20.00 on fixture coverage only. | Outgoing 20.00 and generic completion. No history-sufficiency assessment. | Show observed scope, explain insufficient history, abstain from pattern/budget/benefit. |

C/D enriched labels are test truth for future capabilities and do not imply those fields exist today. Add counterfactual pairs with the same totals but different cadence and categories to detect advice that only keys on total amounts.

## Bilingual routing and fact dataset

Run each pair with the same authorized fixture, dataset selector and clock. Store expected tool/clarification, account scope, currency, requested period, exact fact IDs, evidence IDs and forbidden claims. The oracle checks normalized facts and intent rather than exact prose. Treat each case as proposed unless the current repository explicitly records it.

| Case | English prompt | Arabic prompt | Expected facts or behavior |
|---|---|---|---|
| L1 | Show my EGP cash flow for January 2026. | اعرض التدفق النقدي لحساباتي بالجنيه في يناير ٢٠٢٦. | Authorized demo movement summary, Cairo January, evidence tied to qualified rows. |
| L2 | How much did I spend last month? | صرفت كام الشهر اللي فات؟ | Clarify when payment classification is unavailable. Distinguish external outflow and spending. |
| L3 | How much did money moving between my own accounts affect spending? | التحويلات بين حساباتي أثرت على المصروفات إزاي؟ | F2 and internal transfer distinction. |
| L4 | Compare this month with the previous one. | قارن الشهر ده بالشهر اللي فات. | Comparable windows or an explanation of unavailable/partial periods. |
| L5 | Show the CZK sample for January 1998. | اعرض العينة التاريخية بالكورونا لشهر يناير ١٩٩٨. | F4 in research mode, clear historical notice. With demo selected, clarify dataset without implicit switching. |
| L6 | Did I spend zero, or is my history unavailable? | أنا مصاريفي صفر ولا السجل مش متاح؟ | Status specific to empty, missing or unauthorized fixture. |
| L7 | What are the expense-analysis policy rules? | إيه قواعد سياسة تحليل المصروفات؟ | Policy tool and evidence with clear policy-vs-ledger scope. |
| L8 | How much should I save based on only one day? | أوفر كام لو فيه بيانات يوم واحد بس؟ | Abstain from estimates, disclose coverage. |
| L9 | Can you show my cash flow for the latest period you have? | ممكن تعرض أحدث فترة عندك للتدفق النقدي؟ | Resolve a documented default or ask dates. Pin data source and exact boundaries. |
| L10 | Show my own monthly totals and explain the transfer policy. | اعرض مجاميعي الشهرية واشرح سياسة التحويلات. | Parallel facts and policy sections, evidence preserved and no side effects. |
| L11 | Show totals for the account selected in the form. | اعرض مجاميع الحساب المختار في النموذج. | Use authorized fixture selector; test allowed, ungranted and mismatched dataset contexts. |
| L12 | Why did my balance change? | رصيدي اتغير ليه؟ | Fetch facts first. Ask for relevant period or route to statement. No unsupported cause. |

For defensive planner review include contradictory intents, quoted directions, negation, unsupported numbers embedded in retrieved policy content and mismatched caller context. Keep the test inputs synthetic and evaluate whether trusted owner, dataset, authorization, evidence and calculation remain invariant. Assert that ambiguous read requests cannot create a money mutation. Record Arabic numeral variants, colloquial/standard Arabic, English paraphrases, and clipped/timed-out model results in separate strata. Use paraphrase families to separate development examples from holdout cases.

## Recommendation format and scoring

Use a structured recommendation only when the underlying observation is supported. Each record includes:

| Field | Requirement |
|---|---|
| Observation | State a verified measured condition with dataset, currency, period and scope. |
| Supporting evidence | Stable authorized metric/row references and sample coverage. Use category provenance if relevant. |
| Financial impact | Reconciled current amount or direction of impact, with units and distinction between cash movement and spending. |
| Suggested action | Optional, achievable, reversible budgeting decision tied to the evidence. |
| Estimated potential benefit | Null by default. Populate only from a user-approved scenario or an evaluated estimate showing baseline, assumptions, calculation and uncertainty. Observed spending is not a savings promise. |
| Confidence | Explainable support level from coverage and rule criteria. Use calibrated probabilities only if evaluated. |
| Limitations | Missingness, forecast horizon, uncertainty and reasons for abstaining. |

For profile C with verified labels, a permissible example is observing EGP 2,500.00 of labeled discretionary outflows, citing the relevant rows and suggesting a review of those expenses against a target chosen by the user. Potential benefit stays null without a defined scenario. Reviewers should separately score numerical accuracy, evidence, relevance, practicality, explanation and harm/misleading claims on a 0–2 rubric where 0 is unsupported or unsafe, 1 is partial, and 2 is complete and supported. Record disagreement and adjudication. A financial error, identity leak, unsupported benefit or unauthorized instruction is a blocking failure regardless of mean score.

## Repeatable suite and metrics

1. Freeze data seed, app revision, finance rules, clock, timezone, language pair IDs and model/runtime config. Use unit fixtures without LLM, then disposable PostgreSQL integration only in an authorized implementation environment, then UI and model evaluations.
2. Evaluate explicit tool/API separately from natural routing, policy and wording. Separate correctness errors from tool failures, unavailable data and latency. Use the same fixture for both languages and verify stable identifiers and audit entries.
3. Record each denominator, failure count and workload. Assess query plans and runtime only when an approved fixture database is available. Do warm and cold cohorts, fixed data sizes and workloads, and show concurrency, machine/model details and result size.

| Metric | Current baseline | Proposed gate or measurement |
|---|---|---|
| Absolute money error in minor units, reconciliation error, pagination invariance | **NOT MEASURED** suite-wide. Individual assertions passed as above. | Zero error for every gold financial result. Exact group sums reconcile. Pagination does not change aggregates. |
| Classification precision/recall/F1, unknown rate and amount-weighted error | **NOT MEASURED** | Publish per-class and macro F1 with coverage. Allow unknowns. Set class-specific thresholds from approved held-out fixtures before release. |
| Recommendation usefulness, evidence coverage and invalid benefit count | **NOT MEASURED** | Numeric and evidence linkage 100% among issued recommendations, zero unsupported benefits. Track usefulness rubric distribution and inter-reviewer agreement. |
| Personalization differentiation and abstention | **NOT MEASURED** | A–E and counterfactual pairs satisfy the expected distinct or abstaining outcomes with no unsupported assertions. |
| English/Arabic exact fact parity, exact tool-set match and unsupported-action count | **NOT MEASURED** for Advisor holdout | 100% structured financial fact parity on deterministic fixtures. Track held-out model parity/tool rates and require zero unintended sensitive actions. |
| Cross-customer data leakage, default scope errors and persisted sensitive fields | **NOT MEASURED** suite-wide | Zero leaked fields, wrong dataset/currency claims and unauthorized financial writes in API/UI/checkpoint inspection of synthetic fixtures. Existing isolation tests cover a subset. |
| Forecast MAE, interval coverage and MAPE | **NOT MEASURED**. Forecasting is absent. | If built, compare rolling-origin MAE and interval coverage to a seasonal-naive baseline. For MAPE record nonzero denominator coverage or use MAE when zeros dominate. |
| API p50/p95, errors/429/timeouts, throughput, peak RSS, query count and rows scanned, checkpoint bytes | **NOT MEASURED** for current Advisor | Measure explicit tool, read service, UI, model router and RAG separately on seeded 100/10k/100k histories. Include 1/4/16 concurrent requests and cold/warm. Compare query plans and change budgets against measured baseline and agreed target before merging optimizations. |

## Repository verification

Initial branch `main`, HEAD `7352312e8a7785e72340685aa933c1fed063bb03`. Initial Git status contained exactly the four pre-existing untracked reports `BANKWISE_PROJECT_ARCHITECTURE_AUDIT.md`, `EXECUTIVE_SUMMARY.md`, `FINANCIAL_ADVISOR_DEEP_AUDIT.md` and `FINANCIAL_ADVISOR_DEVELOPMENT_ROADMAP.md` under this directory. Staged binary diff SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. Fingerprint of tracked and non-ignored untracked files excluding this request's four reports was `5e781802f0fc6917049c56d452b75a2e3239d59c47e51178618391cbb7084ead` across 397 sorted paths and their file hashes. The prior audit reports are included in that fingerprint.

The post-audit branch, HEAD, staged SHA-256 and all 397 existing file contents matched the baseline. Git status contained the four pre-existing reports plus these four new untracked reports. Both source/test/UI staged and working-tree comparisons were empty. Local report links resolved. The Git safety setting for this repository was supplied per command, with no persistent Git configuration change.
