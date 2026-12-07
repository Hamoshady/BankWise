# FA-02 transaction data audit

## Decision

BankWise has enough transaction evidence to describe **cash movements** in the EGP demo. It has insufficient evidence to classify actual consumer spending by merchant or purpose. A transfer to another customer might fund rent, repay a debt, reimburse a purchase or be a gift; the demo transaction row is the same in each case. Report the observed movement and an unknown purpose. Berka supplies native historical codes, but those codes are sparse and do not establish merchant identity or ground truth for the EGP demo. Preserve Berka as a separate grant-scoped CZK research source.

## Evidence and scope

Reviewed the local current source, migrations, test fixtures, FA-01 acceptance/integration reports, data handoff and reference docs. Profiled the existing local Berka `trans.csv.gz` and `order.csv.gz` offline, verifying each against its local manifest's SHA-256, CSV header and row count. Counts below describe those files, not a live import. The profiler read CSV/gzip with Python standard-library tools and reported source-code distributions, missingness and sign counts only. No identifiers, transactions, account values or raw exports were copied into these reports. The demo review uses models, real writer methods and synthetic fixtures. No PostgreSQL snapshot, identity material, production database or database service was opened. No tests ran because FA-02 is a design audit. [FA-01 verification](FA-01_INTEGRATION_REGRESSION.md), [Berka handoff](../real_banking_data.md), [importer](../../src/bankwise/database/import_financial.py).

## EGP demo | verified schema and writers

| Evidence | Fields or behavior | What can be classified |
|---|---|---|
| `DemoTransaction` | UUID `id`, unique `operation_id`, nullable `source_id` and `destination_id` account FKs, positive `BigInteger` amount in piastres, time-zone-aware `created_at`, and unique public `reference`. No structured transaction kind, merchant name/ID, MCC, purchase description, channel, posting status, refund link, reversal link, or per-row currency field. The simulator uses EGP. | Direction and ownership relationships determine observed cash movement. A generated reference such as `BW-20261120-000001` encodes Cairo-date and sequence, with no purchase semantics. |
| `DemoAccount` and `DemoCustomer` | Account `owner_id`, `account_number`, balance, account status; verified customer flag under owner ID. Account records are customer accounts. Beneficiary labels can expose account holder usernames in the demo workflow. | Verify both endpoints belong to the authenticated customer. A beneficiary name or account holder is not evidence of a merchant or purpose. |
| `DemoBanking.execute` | A confirmed transfer writes one row with positive amount and both account IDs, and updates source/destination balances. Other branches open/close accounts or manage demo loan requests. | A two-endpoint legacy row from this writer is a transfer. A transfer can be internal or external based on owner scope. External outflow is not necessarily an expense. |
| `onboarding.deposit` and `DemoDeposit` | A treasury-authored deposit writes an incoming row with null source and a destination account. The matching table has a unique `transaction_id` FK, idempotency key, `actor_id`, staff `note` and `created_at`. | The verified receipt linkage proves treasury demo funding. The deposit note is staff-entered metadata and neither a merchant description nor reliable purpose evidence. |
| `database.cli.main` `seed-demo` | Opening funds can be a one-sided incoming row without a linked `DemoDeposit`. | Null source alone cannot distinguish provenance of every legacy credit. No receipt must not make a seed credit a purchase, transfer from a verified payer, or a refund. |
| `AssistantOperation` | Owner, tool name, typed arguments, status, result and OTP-related fields for existing actions. The operation ID can be used for transfer/replay linkage, but `DemoTransaction.operation_id` is unique without a universal FK to this table. | Status tracks an action's authorization lifecycle. Pending/expired/locked/cancelled actions are not transaction states. Do not infer pending purchase, reversal or refund from an operation status. |

Sources: [demo models](../../src/bankwise/database/models/assistant.py), [deposit receipt](../../src/bankwise/database/models/onboarding.py), [deposit writer](../../src/bankwise/api/routers/onboarding.py), [demo seed command](../../src/bankwise/database/cli.py), [banking writer and reader](../../src/bankwise/agents/banking.py), [beneficiary endpoint](../../src/bankwise/api/routers/assistant.py), [reference migration](../../src/bankwise/database/migrations/versions/0012_transaction_references.py), [reference format](../transaction_references.md).

**Existing classification.** `DemoBanking.read` emits `kind='demo_deposit'` for rows with a deposit receipt, and labels other rows `transfer` by fallback. This can include a seed credit and is not proof of the underlying event type. It derives display direction from the requested account set. FA-01 instead resolves ownership independently for both endpoints, and then applies the optional selected-account filter. `summarize_cash_flow` computes owner-internal, external inflow and external outflow. It has no merchant or expense classifier and reads independently of the statement's 100-row preview. Streamlit's demo table localizes direction and demo deposit labels and displays the public reference. The legacy expense-analysis policy in the repository describes target categories and adjustment behavior; it is documentation/fixture material, not a transaction rule engine. [Reader](../../src/bankwise/agents/banking.py), [FA-01 aggregation](../../src/bankwise/agents/cash_flow.py), [UI](../../ui/app.py), [policy fixture](../../knowledge/policies/expense_analysis.md), [handoff](../real_banking_data.md).

### Demo decision examples

| Observation | Reliable label | Unknown or ambiguous |
|---|---|---|
| Both endpoint accounts owned by the subject | Owner-internal transfer, irrespective of which owned account is selected | Future cash use and purpose |
| Debit to a different customer's demo account | External outflow and two-party transfer | Merchant identity, purpose, whether this reimburses, pays for or funds spending |
| Credit with matching treasury receipt | Staff demo deposit | Economic income type or original source of the credited funds |
| One-sided credit without a receipt | External inflow for a verified destination owner | Specific writer, source person, refund, salary or bank interest |
| Ledger row with public reference only | Reference/time and any validated endpoint facts | Merchant, kind beyond validated facts, and purpose |

The synthetic FA-01 fixture covers two different owners, an owner-internal move, external transfers, a one-sided credit and exact EGP reconciliation. Those assertions validate the accounting relationship, not purpose labels or the frequency of any field in real demo records. [FA-01 fixtures](../../tests/unit/test_cash_flow.py)

## Berka | verified schema, code use and measured field coverage

`berka_trans` has integer `trans_id`, owning historical `account_id`, calendar `date`, source `type` and `operation`, exact `Numeric(18,2)` amount/balance, source `k_symbol`, and optional counterparty `bank` and `account`. There is no merchant name, merchant ID/MCC, free-text purchase description, explicit refund/reversal lineage, or transaction-to-order/card foreign key. `berka_order` has its own account association, counterparty bank/account, amount and symbol. Those fields do not uniquely tie a payment to a standing order. Loan/card/client tables are associated research entities, not merchant features.

`HistoricalBanking.accounts` binds the authenticated app subject to a research grant via a client/disposition join. A grant to view sample accounts does not establish legal ownership of the historical accounts. `read` treats `PRIJEM` as inflow and `VYDAJ/VYBER` as outflow, translates selected operation codes, exposes `k_symbol` as the original category, and otherwise may display unclassified. Its grouped and full-range totals do not depend on the current page. It uses source calendar dates and preserves CZK. It does not match peer transfer legs, classify merchants or infer source event lineage. [Berka schema](../../src/bankwise/database/financial_schema.py), [historical reader](../../src/bankwise/agents/historical.py), [UI](../../ui/app.py), [migration](../../src/bankwise/database/migrations/versions/0006_financial.py).

| Export field | Observed data | Interpretation |
|---|---|---|
| Range and magnitude | 1,056,320 transaction rows from 1993-01-01 through 1998-12-31. 1,056,158 positive amounts and 162 zeros, with no negative or missing amounts in this export. | Direction comes from the source type even with positive recorded amounts. Zero-value entries are observed data. |
| `type` | `PRIJEM` 405,083, `VYDAJ` 634,571, `VYBER` 16,666. No missing values in this file. | Sufficient for the reader's structural inflow/outflow grouping. Not sufficient for identifying income or consumption. |
| `operation` | 156,743 `VKLAD`, 65,226 incoming transfer codes, 208,283 outgoing transfer codes, 434,918 `VYBER`, 8,036 `VYBER KARTOU`, and 183,114 missing (17.34%). | Channel/operation information such as cash movement does not identify what was purchased. Missing operations are all on credit rows in this export. |
| `k_symbol` | 535,314 missing/blank (50.68%), including 53,433 blank values. 343,683 of 651,237 outflows have no usable symbol (52.77%). | Even a verified codebook could cover at most 47.23% of outflow rows using the symbol alone. Codes present may refer to finance or administrative events rather than consumption. |
| Populated symbols | `SLUZBY` 155,832, `SIPO` 118,065, `UVER` 13,580, `POJISTNE` 18,500, `DUCHOD` 30,338, `UROK` 183,114, `SANKC. UROK` 1,577. | These are raw source code frequencies. Translations, official definitions, grouping, and fitness as labels are unverified. Preserve raw codes until a codebook is reviewed. |
| Counterparty hints | `bank` missing on 782,812 rows (74.11%) and `account` missing on 760,931 (72.04%). | The source columns are routing-level hints. Even when populated, they do not establish merchant identity or owner-internal transfer. |
| Orders | 6,471 ordered-payment rows. `k_symbol` missing on 1,379 (21.31%). All amounts positive. | Standing instructions differ from posted transactions. No safe one-to-one order attribution is implied by an amount or symbol. |

The importer checks shape, hashes, row counts and types, and converts the `\N` sentinel to null. Empty strings are separate from sentinel values. The reader's `k_symbol or 'غير مصنف'` fallback handles null/empty; an eventual categorization normalizer should treat whitespace-only values as missing as well. No codebook mapping into a consumer taxonomy, purpose accuracy or live database parity is established here. The manifest's [source caveats](../real_banking_data.md#sources-and-limitations) apply.

## Assumptions and future data gate

- A future source may supply a merchant ID, curated merchant metadata/MCC, posted lifecycle and origination/adjustment linkage. Feasibility, access rights, coverage, and representativeness are **NOT VERIFIED**. Existing identifiers, reference and optional staff note cannot substitute for these fields.
- The release can publish only structural classifications on the current demo data. Category-level budgeting, precise expense refunds, and personalized merchant insights require approved enriched input. Pilot the proposed taxonomy on independently reviewed synthetic data before evaluating any real source.
- Berka would need a documented codebook, labels for ambiguous codes and source approval before any research categorization. Keep it distinct from demo FA-01 eligibility, periods, grants and currency, and retain source code provenance. Its distributions have no verified applicability to modern EGP use.

See [categorization design](FA-02_CATEGORIZATION_DESIGN.md) and [evaluation plan](FA-02_EVALUATION_PLAN.md).

## Workspace preservation

Baseline branch `main`, HEAD `7352312e8a7785e72340685aa933c1fed063bb03`. Staged binary diff SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`, unstaged binary diff SHA-256 `7914bc52b2b7d5e690538c5e5c0575fbadbecb032ef938d3316969b0980f4880`, and 407 existing paths fingerprint `eaffe2f5970d6987dabfe8e5e7086c22020399612fbaa2f1602e93e242ff9651`. Baseline status contained three tracked modifications and 14 untracked files from FA-01 and earlier audits.

The post-audit branch, HEAD, both diff fingerprints, and the 407-path fingerprint matched. Git status gained only the three FA-02 reports. Local links in the reports resolved.
