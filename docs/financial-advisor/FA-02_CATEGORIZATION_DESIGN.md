# FA-02 Spending Intelligence design

## Proposed release scope

Build a separate, read-only extension that explains the cash movement already measured by FA-01. Start with deterministic movement labels and explicit unknown purpose. Enable consumer spending categories only when an authorized source supplies independently verifiable purchase evidence. The current demo can distinguish own-account transfers, some other movements and treasury deposits. It cannot establish what the customer bought. Berka analysis, if pursued, remains a separate CZK research projection over its raw codes. [Data audit](FA-02_DATA_AUDIT.md), [FA-01 contract](FA-01_IMPLEMENTATION_REPORT.md).

## Versioned taxonomy

**Proposed taxonomy `spending` v1.0.0.** Store locale-neutral immutable IDs and translate labels at the presentation boundary. Classify three independently interpretable attributes on a normalized transaction: FA-01 direction, evidence-backed movement kind, and spending purpose. Keep amounts and period scope on the evidence record. Each included row has one movement kind and at most one primary purpose. Structural zeroes and unknown amounts are distinct.

| Dimension | Proposed IDs and labels | Evidence requirement |
|---|---|---|
| Direction | `external_inflow` وارد خارجي, `external_outflow` صادر خارجي, `owner_internal` تحويل بين حساباتك | Exactly the existing FA-01 owner-endpoint rules. Source mode and scope are mandatory. |
| Movement | `owner_transfer` تحويل داخلي, `external_transfer` تحويل خارجي, `staff_deposit` إيداع تجريبي, `funding_unspecified` تمويل غير محدد, `cash_withdrawal` سحب نقدي, `purchase` شراء, `fee` رسوم, `refund` رد مبلغ, `reversal` إلغاء قيد, `unknown` غير معروف | Use owner endpoints, verified writer/receipt linkage, or approved source event codes. With the current demo, an untagged one-sided credit can be unidentified funding; its specific origin remains unknown. |
| Spending purpose | `groceries` بقالة ومواد غذائية, `dining` مطاعم ومقاهٍ, `retail` تسوق, `transport` مواصلات, `housing` سكن, `utilities_telecom` مرافق واتصالات, `health` صحة, `education` تعليم, `entertainment` ترفيه, `bank_fees` رسوم بنكية, `other_verified` مصروفات أخرى مؤكدة, `unknown` غرض غير معروف | Assign only for supported posted purchases, positively identified fees, or adjustments explicitly linked to those events. No merchant-category evidence means unknown. `other_verified` requires evidence that a genuine expense falls outside the named groups. |

Use `purpose_status` values `classified`, `unknown`, and `not_applicable`. Own transfers and verified funding have `not_applicable` purpose. An external transfer or cash withdrawal can have a known movement kind and unknown end use. It stays out of verified consumer spending and remains visible as movement with unverified purpose. Known loan principal, interest, insurance or debt service should be mapped by an approved separate product rule or left as unclassified purpose. Avoid implying a particular type of consumption from a recipient nickname, amount, recurrence, or transfer channel. General mixed retail should prefer a verified line-item split in a future version; v1 assigns one primary category only when the evidence resolves mixed purpose.

Return `taxonomy_version`, `ruleset_version`, optional `model_version`, `source_contract_version`, `as_of` or source revision, and `reason_code` such as `known_owner_endpoints`, `verified_code`, `merchant_match`, `missing_evidence`, `conflicting_signals`, `unsupported_source`, or `unlinked_adjustment`. Keep raw source labels in restricted provenance only. A major version changes meanings or grouping semantics, a minor version adds compatible labels, and a patch clarifies copy or mappings without changing category definitions. Pin revisions per result and evaluation. Publish a crosswalk of deprecated IDs when meanings change. Restatements across rulesets must identify the old and new versions and never silently rewrite posted ledger rows.

## Classification choices

| Approach | Benefits | Failure modes and prerequisites | Decision |
|---|---|---|---|
| Deterministic rules | Explainable precedence, repeatable audit and precise movement handling. | Can be brittle for incomplete or inconsistent type codes. Requires documented field meaning, constraints and explicit unknown. | First release for demo movement kinds and eligibility rules. Berka codebook mapping only after research-owner verification. |
| Merchant/MCC dictionary | Strong anchor for common merchants and variant spellings. Reviewable and improves with coverage. | Current sources have no merchant identity or MCC. Merchant may sell across categories, an aggregator may hide the real seller, and Arabic/English aliases can collide. | Future when verified merchant ID, capture provenance and optionally MCC exist. Exact ID preferred. Require curated alias confidence and an abstention path. |
| Statistical baseline | A regularized logistic model on typed flags and character n-grams can provide interpretable sparse-text probabilities. Rates and recurrence can help triage data issues. | Weak features encode proxies, scope or language leakage. Frequency and values alone do not establish purchase purpose. Needs labeled data, calibration and holdout. | Evaluate after deterministic and merchant rules, with abstention and same evidence/privacy requirements. Use descriptive statistics separately for trends. |
| Supervised ML | A calibrated model might improve long-tail performance with sufficiently large diverse labeled data. | Synthetic transfer rules and Czech research tokens cannot validate a personal EGP classifier. Merchant memorization, drift and unsupported categories create confident errors. | Conditional only after a statistical baseline plus a real, consented and reviewed evidence set. Compare held-out groups and cost; there is no need for a deep or generative classifier in v1. |

Proposed precedence after eligibility and ledger validation: verified original linkage for an adjustment → approved exact event code → verified merchant identifier with non-conflicting event context → reviewed alias combination → calibrated model candidate if approved → unknown. An expert-approved correction can supersede interpretation through a versioned annotation with reason, audit trail and owner/permission checks. Corrections never change direction, transaction amounts or lifecycle. Apply Unicode normalization, Arabic-Indic digit normalization, and script-aware alias handling to allowlisted metadata only. Preserve and review Arabic variants and code-switched aliases. Do not use recipient/display names, actor metadata, transaction references, notes, customer text or inferred identity as categorized purchase evidence. 

### Confidence and unknown

| State | Decision and API behavior |
|---|---|
| `verified` | Direct evidence such as both verified owner endpoints, authoritative typed event/documented code, or verified original adjustment linkage. Publish exact reasoning. Verified movement alone does not imply verified purpose. |
| `high` | Curated and unambiguous merchant ID plus valid purchase event, with conflict and unknown checks. An optional calibrated model must meet evaluation gates and a threshold chosen on validation. No confidence percentage for deterministic rules. |
| `review` | Weak alias, covered but low model confidence, or plausible conflict. Default published purpose is unknown with a review reason. An approved review surface can hold the proposed candidate separately. |
| `unknown` | Missing, out-of-policy, ambiguous, unsupported or conflicting evidence. Include counts and amounts in coverage, and explain why a purpose was not published. |

Maintain separate confidence fields and reasons for the movement and purpose decisions. Do not publish a low-confidence label as known. Empty, unavailable, and zero-valued results follow the FA-01 availability contract, with an extra proposed categorization availability flag such as `insufficient_purpose_evidence` when there are transactions but no classifiable purchases.

## Exact aggregation and FA-01 preservation

Use an owner-scoped read adapter over the same ledger relation: authenticated subject, verified customer, optional currently owned account, exact owner membership on both endpoints, and Cairo `[start,end)` converted separately to UTC. Derive direction before joining enrichment. The selected account restricts which rows touch that account, while owner membership remains owner-wide. Within a consistent read snapshot choose one eligible enrichment record per source key, taxonomy and source revision. Assert one row per original transaction, avoid join fan-out, and treat missing enrichment as unknown. Keep cursor/limit only for optional supporting rows, never the rollup. Use integer piastres or fixed scale Decimal through conditional SQL sums. Do not reuse the preview or change FA-01 response fields.

In a proposed category response, return period/currency/account scope, FA-01 totals or their reconciliation base, classification and monetary coverage, version metadata, bucket counts, and aggregate-only amounts. Use these balances:

- External outflows = classified debit spend + verified debit reinstatements + unclassified spend candidates + other or undetermined movements. Allocation buckets are disjoint and sum to the full FA-01 outflow amount.
- External inflows = verified linked refund/reversal credits + funding/other inflows + unattributed inflows. Owner-internal movements have their own count and volume and are excluded from both equations.
- Gross category spend = eligible posted purchase and fee debits in that category. Category adjustments = verified posted credits reducing that spend minus verified posted debit reinstatements. Net category spend = gross category spend − category adjustments. In a later adjustment period it can be negative.
- FA-01 net remains external inflows minus external outflows. Category net measures a different quantity. Reconcile counts and amounts against each matched FA-01 side before rendering. Report exclusion amounts and unknowns, with no currency mixing or population of a missing amount as measured zero.

### Adjustments and ambiguous events

| Event | Proposed accounting |
|---|---|
| Posted linked full or partial refund | Reduce the original expense category on the refund posting date. Use an authorized stable original ID, source verification, currency match and known original category, even across periods. Check cumulative refund bounds and explicitly support a provider-documented exception or quarantine conflicts. Do not expose an original outside the caller's account scope or ownership. |
| Unlinked or ambiguous refund | Keep its proven flow direction and show as unattributed adjustment if source type proves refund. With ordinary demo credit there is no refund proof. Never match by amount, timestamp or text alone. |
| Posted reversal | Keep an auditable pair. Apply the compensating amount in the reversal posting period after validating lineage, sign and lifecycle. If original and reversal are in one period, gross and adjustment can both be visible while net cancels. |
| Void before posting / pending / rejected | No spend or adjustment in the proposed categorized posted ledger. A source that represents retroactive replacements needs a documented as-of supersession policy. Do not use both replacement and posted reversal on the same event. Existing demo operations status is pre-ledger. Existing FA-01 reading remains as implemented. |
| Owner-internal transfer | Exclude from consumer spending, regardless of selected account or description, and reconcile its separate volume/count. External transfer and cash withdrawal are observable movement with undetermined end use. |
| Duplicate IDs or repeated values | Deduplicate verified replay identity at the source-enrichment boundary; same amount/date across distinct IDs is insufficient. Flag duplicates, reversals without lineage, currency mismatches or inconsistent signs for review. Preserve FA-01's base rows and accounting even when classification abstains. |

**Capability gate:** The present ledger has no posting status, authoritative refund record or original-transaction link. A first release cannot claim refund or reversal identification. Activate the adjustment rules only for a separately approved enriched source. Berka uses its own grant and calendar-date model and original codes. Avoid inferring same-owner transfer pairing from historical counterparty account fields or copying Cairo policy to research dates. [Demo ledger](../../src/bankwise/database/models/assistant.py), [research schema](../../src/bankwise/database/financial_schema.py).

## Likely future files and integration points

| File(s) | Proposed change and coordination |
|---|---|
| Proposed `src/bankwise/agents/spending_taxonomy.py`, `spending_classifier.py`, `spending_intelligence.py` | Define typed taxonomy, deterministic decisions, evidence, confidence and exact rollup. Banking data and Advisor owners approve codebook. |
| [FA-01 service](../../src/bankwise/agents/cash_flow.py), [DemoBanking](../../src/bankwise/agents/banking.py) | Reuse `CashFlowQuery`, date/owner semantics and KYC/account lookup. If query scope is extracted later, preserve FA-01 shapes, numbers, permissions and no-write tests. Existing statement and transfer methods remain compatibility fixtures. |
| Proposed `src/bankwise/api/routers/spending_intelligence.py`; [API factory](../../src/bankwise/api/main.py) | Add an independently typed read endpoint and registration. Inherit auth/rate/audit patterns. Keep FA-01 route unchanged, and keep sensitive category evidence out of `AssistantWorkflow` checkpoint state. Backend/security review. |
| Proposed separately approved enrichment source or adapter | Requires stable source ID, owner-bound data, posted lifecycle, curated merchant IDs/MCC/category, refund/reversal lineage and evidence provenance. A new model or migration requires separate approval. Do not retrofit fake values into `DemoTransaction`. |
| [Berka reader](../../src/bankwise/agents/historical.py), [research schema](../../src/bankwise/database/financial_schema.py) | Optional separate, read-only research adaptation with a validated Czech codebook. Retain source code visibility, grants, CZK, row limits and existing SQL aggregations. No shared EGP classifier training labels. |
| [Streamlit app](../../ui/app.py), [client](../../ui/client.py), proposed `ui/spending.py` | Add a standalone date-filtered categories view after contract approval, with visible unknown/excluded amounts and evidence. Continue to display the historical dashboard and legacy chat as today. UI and language review. |
| Proposed `tests/unit/test_spending_intelligence.py`, `tests/integration/backend/test_spending_intelligence.py`, optional `tests/ui/test_spending_intelligence.py` | Implement the synthetic plan and run FA-01 regression gates when approved. [Evaluation plan](FA-02_EVALUATION_PLAN.md) |

The suggested implementation order is structural labels and unknown states, then an approved enriched data source and deterministic purpose rules, then evaluated statistical or ML trials. The EGP movement view remains useful before those later stages.
