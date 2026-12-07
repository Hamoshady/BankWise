# FA-02 classification coverage

## Taxonomy v1.0.0 and executable rules

Movement and purpose are independent enums. Candidate purpose IDs are `FOOD_GROCERIES`, `TRANSPORTATION`, `SHOPPING`, `BILLS_UTILITIES`, `HEALTHCARE`, `ENTERTAINMENT`, `OTHER`, `UNKNOWN_PURPOSE` and `NOT_APPLICABLE`. This release emits only the last two. No production purchase classifier or inferred confidence score exists. The compound classifications include exact rule ID, version, evidence source, verification status and explanation.

| Rule | Structural evidence | Movement | Purpose | Exercised |
|---|---|---|---|---|
| `CM-INTERNAL` | Both endpoint accounts belong to the authenticated customer | `INTERNAL_TRANSFER` | `NOT_APPLICABLE` | Demo adapter fixture |
| `CM-TREASURY` | Incoming to owned destination, absent source account, and unique matching treasury receipt | `VERIFIED_TREASURY_DEPOSIT` | `NOT_APPLICABLE` | Demo adapter fixture |
| `CM-INFLOW` | Only destination owned, without stronger non-conflicting evidence | `EXTERNAL_INFLOW` | `UNKNOWN_PURPOSE` | Demo adapter fixture |
| `CM-OUTFLOW` | Only source owned, without stronger non-conflicting evidence | `EXTERNAL_OUTFLOW` | `UNKNOWN_PURPOSE` | Demo adapter fixture |
| `CM-UNKNOWN` | Conflicting treasury receipt or missing ownership evidence | `UNKNOWN_MOVEMENT` | `UNKNOWN_PURPOSE` | Demo adapter conflict and direct classifier abstention |
| `CM-ADJUSTMENT-LINKED` | Trusted external refund/reversal event and verified original linkage supplied by a trusted adapter | `VERIFIED_REFUND` or `VERIFIED_REVERSAL` | `UNKNOWN_PURPOSE` | Direct synthetic adjustment fixtures only |
| `CM-ADJUSTMENT-UNLINKED` | Trusted external refund/reversal event with no verified original link | `VERIFIED_REFUND` or `VERIFIED_REVERSAL` | `UNKNOWN_PURPOSE` | Direct synthetic adjustment fixtures only |

The current adapter only reads ledger and treasury receipt relationships. No source can promote an EGP row to a verified adjustment. `original_link_status` distinguishes verified and unverified input when called with synthetic trusted evidence. A conflicting receipt is classified as unknown before any adjustment rule. These rules never expose the original ID in a classification.

## Measured synthetic coverage

The mixed fixture contains six qualifying movements for Alice, plus Bob-only activity outside Alice's scope. The summary returns coverage counts, allowing exact fractions without arbitrary percentage rounding. Empty periods return zero counts and yield N/A rates.

| Metric | Denominator and result | Limit |
|---|---|---|
| Movement classification coverage | 5 classified movements / 6 eligible movements = **83.33%** | Synthetic mixed fixture only. |
| Verified classification rate | 5 structurally verified movements / 6 eligible = **83.33%** | No inferred class is emitted; the rates coincide in this fixture. |
| Unknown movement rate | 1 / 6 = **16.67%**, gross EGP 7.01 | The contradictory receipt was retained in outflow, not silently dropped. |
| Unknown purpose rate | 4 / 6 = **66.67%**, gross EGP 337.02 | Remaining 2 are N/A, not classified consumer purposes. Both outflows are unknown purpose. |
| Financial reconciliation error | **0 piastres and 0 rows** across base FA-01 fields and bucket reconciliation | The sum of absolute gross flow amounts was EGP 937.02 and all six eligible movements were counted once. |
| Cross-owner leakage | **0** foreign-only rows or counterparty identifiers in the asserted service/HTTP fixture | Not a claim about all deployment environments. |
| Rule-level fixture coverage | **7/7** rule IDs exercised, including **5/5** reachable through the demo adapter | This is rule exercise coverage, not instrumented line coverage and not a prediction score. |
| Live coverage, classifier accuracy, calibration, production reconciliation and leakage | **NOT MEASURED** | Synthetic structural expectations do not establish production rates or consumer-category ground truth. |

The 105-row all-outgoing fixture independently returned full EGP 1,076.25 and classified the purpose of all 105 rows as unknown. Berka source codes were not used. [Source and tests](../../tests/unit/test_cash_movement.py) · [Test evidence](FA-02_TEST_EVIDENCE.md)
