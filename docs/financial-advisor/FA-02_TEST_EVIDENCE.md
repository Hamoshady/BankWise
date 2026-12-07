# FA-02 test evidence

## Exact commands and outcomes

```powershell
python -X utf8 -B -m pytest -p no:cacheprovider -q tests/unit/test_cash_movement.py tests/unit/test_cash_flow.py
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/unit/test_cash_movement.py tests/unit/test_cash_flow.py tests/unit/core/test_auth.py tests/unit/core/test_guard.py tests/unit/core/test_two_factor.py tests/unit/test_api_transport.py tests/unit/test_historical.py -k 'not historical_mutations and not cib_summaries'
python -X utf8 -B -m pytest -p no:cacheprovider -q tests/unit/test_historical.py -k cib_summaries
```

| Run | Actual result |
|---|---|
| Focused FA-02 and FA-01 | **19 passed** (12 new and 7 existing). TestClient issued one dependency deprecation warning. |
| Broader safe regression | **99 passed, 2 deselected**, with the same dependency warning. This includes the 19 focused tests, existing auth/guard/OTP/transport and Berka reader cases. |
| Standalone CIB catalog | **1 failed, 3 deselected**. The known raw-byte Windows checkout hash mismatch reproduced at [the catalog test](../../tests/unit/test_historical.py#L70). The [earlier audit](FA-01_INTEGRATION_REGRESSION.md#issues-and-outstanding-risks) validated committed and LF-normalized bytes. No policy code or content changed here. |

Synthetic fixtures used in-memory SQLite. Full PostgreSQL execution, the full application lifespan, deployed latency, and LangGraph/Streamlit regressions were **NOT MEASURED**. The local interpreter does not provide LangGraph or Streamlit. No Docker, migration, dependency installation or live database connection was used. A supplemental in-memory rerun compiled the actual grouped SQL for the PostgreSQL dialect and verified the `LEFT OUTER JOIN demo_deposits` and absence of `LIMIT` or `OFFSET`, with no PostgreSQL connection.

## Acceptance evidence

| Requirement | Actual evidence |
|---|---|
| Direction, purpose, treasury and conflict | Mixed Alice fixture produced EGP 800.01 external inflow, EGP 37.01 external outflow, EGP 100.00 internal volume, and EGP 763.00 net, with all base fields equal to FA-01. The EGP 500.00 valid treasury receipt was within inflow. A conflicting receipt stayed in the external outflow totals and was reported as EGP 7.01 unknown movement. Gross amount with unknown purpose was EGP 337.02. The five buckets held six transactions and summed to EGP 937.02. |
| Adjustments with/without linkage | Four pure synthetic classifier cases exercised linked and unlinked verified refunds and reversals, preserved source-verified movement type, and kept purpose unknown. The endpoint rejected caller-supplied adjustment fields. A demo ledger refund/reversal source is unavailable, so production detection was **NOT MEASURED**. |
| Multiple owned accounts and isolation | The owner-internal EGP 100.00 remained internal in both single-account scopes. Another customer's disjoint funding was excluded from Alice's results. Bob had his own EGP 1,036.01 inflow and EGP 300.00 outflow. The HTTP route returned 401 for missing bearer auth, 403 for a role without assistant permission, 404 for another owner's account and 422 for owner override. Unverified KYC was denied, disabled demo returned 503, and no counterparty/account identity appeared in the tested payload. |
| Date boundaries and full history | January month/year transition and both 2026 Cairo DST transitions returned EGP 6.00 from the inclusive-start and just-before-end rows. Just-before-start and end rows were excluded. The 105-row fixture returned EGP 1,076.25 at separate preview limits 10/50/100. |
| Empty versus zero | Empty period returned null amounts and zero counts. One piastre in and one out gave an available EGP 0.00 net and EGP 0.02 gross unknown-purpose amount. |
| No ledger writes | All captured FA-02 aggregate/preview statements were SELECTs. Mixed, preview and HTTP fixtures had matching ledger hashes before and after. One independent mixed-fixture run recorded SHA-256 `fdddc9b204fbf5ff8ba55fe9c2d52185f03a765666295e596a8f233f29b7f4fe` before and after. Fixture UUIDs vary per run. Access audit used the in-memory audit sink in HTTP tests. |

[New fixture source](../../tests/unit/test_cash_movement.py) · [Existing FA-01 fixtures](../../tests/unit/test_cash_flow.py) · [Classification denominators](FA-02_CLASSIFICATION_COVERAGE.md)

## Repository preservation

Baseline branch `main`, HEAD `7352312e8a7785e72340685aa933c1fed063bb03`. Staged binary diff SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. Unstaged tracked binary diff SHA-256 `7914bc52b2b7d5e690538c5e5c0575fbadbecb032ef938d3316969b0980f4880`. The baseline included the two existing, untracked FA-01 implementation files that now contain the shared scope extraction and additive route. No team or audit files were overwritten.

The final branch, HEAD and both diff fingerprints matched. Hashes matched for all 408 existing paths outside the two planned FA-01 edits. Git status added only the classifier, the FA-02 test file and the three reports. Python syntax, report links, whitespace and `git diff --check` passed.
