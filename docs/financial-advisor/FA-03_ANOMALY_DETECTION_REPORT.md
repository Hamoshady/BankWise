# FA-03.3 unusual spending detection

The service requires at least eight prior candidate outflows spanning at least 90 Cairo days before evaluating selected transactions. Each transaction is compared against prior data excluding the analysis period. Where supported by sample count it uses verified-category peers, otherwise it uses the overall candidate-outflow baseline. The upper fence is the larger of median plus three MAD and the upper quartile plus 1.5 IQR, subject to a minimum EGP 25 excess above the median. Insufficient history abstains. Internal movements and verified adjustments are excluded from candidate outflows.

With complete history and a complete current month, the service also compares the selected month's frequency and gross candidate outflow against at least three preceding complete months. Frequency requires an excess above the median greater than the larger of three transactions and three MAD. Gross monthly outflow uses the larger of EGP 25 and three MAD. The alert carries observed value, baseline, deviation, comparison window, evidence IDs, method and sufficiency. Frequency is in transaction counts. Alerts use moderate confidence and imply review only.

The labeled transaction case included two positives and four non-alert controls. A separate synthetic month exercised aggregate growth and frequency. Seasonality adjustment and production calibration remain unmeasured. [Metrics](FA-03_EVALUATION_REPORT.md)

