# FA-03.6 synthetic evaluation

Run the synthetic evaluation through the prepared team API environment.

```powershell
$api = Join-Path $env:TEMP 'BankWise-FA02-live-8ztrr6wz/venv/Scripts/python.exe'
& $api -X utf8 -B -m pytest -p no:cacheprovider -q -s tests/unit/test_financial_intelligence.py
```

The reproducible fixtures and assertions are in [test_financial_intelligence.py](../../tests/unit/test_financial_intelligence.py). Gates defined before the first execution were zero minor-unit errors or duplicate counts, at least 0.90 each for precision, recall and F1, at most 0.10 for false-positive and false-negative rates in the recurring labels and false-positive rate in anomaly labels, zero baseline and forecast error on the constant-rate example, and exact eligibility and evidence linkage on the recommendation example.

| Evaluation | Measured result |
|---|---|
| Spending | Zero piastre error and zero duplicate counts. Of two selected purchase candidates, one had verified purpose and one was unknown. An additional verified category had a credit linked to a prior-period purchase. |
| Recurring | 4 TP, 4 TN, 0 FP, 0 FN. Precision, recall and F1 1.00. FPR and FNR 0.00. |
| Unusual transactions | 2 TP, 4 TN, 0 FP, 0 FN. Precision, recall and F1 1.00. False alert rate 0.00 on the four controls. |
| Detection timing | Both transaction positives were flagged in the analysis whose exclusive end first included their Cairo date. Delay at date granularity was zero days in the synthetic replay. |
| Budget | Baseline and constant-rate scenario forecast absolute error EGP 0.00. Three of three suggested scenarios met the synthetic income ceiling. Incomplete history or absent verified income suppressed affordability claims. |
| Recommendations | Four of four expected eligible outputs, all linked to synthetic evidence and supplied with bilingual, nonempty next steps. No unsupported benefit or action claims were emitted among these four fixed-template outputs. Bilingual parity was checked structurally. |

The fixture set includes empty/incomplete history, unknown purposes, owner isolation, refunds, reversals, low/normal/high values, recurring and coincidence controls, a synthetic monthly spike, irregular income and an incomplete month. A bilingual malicious ledger reference exercises ignored user-authored content. There is no underlying trusted description corpus, real data or external held-out dataset. The labeled cases were authored in this task and are regression examples. The first run exposed missing calendar month-end handling and minor-unit normalization. These implementation defects were corrected without changing evaluation gates or classification thresholds. No prediction accuracy on deployment populations is established.

