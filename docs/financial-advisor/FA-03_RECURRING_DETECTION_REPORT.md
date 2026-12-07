# FA-03.2 recurring payment detection

Rules v1.0.0 require a stable verified payee key, at least three observations, adjacent weekly, biweekly or calendar-month intervals within two days, and an amount spread within 10% of the median for DETECTED. A calendar month can anchor at month end. Similar amounts without a verified payee do not form a candidate. Credited adjustments and internal transfers are excluded.

The result includes evidence count through the supporting IDs, intervals, amount spread, last occurrence, and material change from the preceding payment. Known complete observation history allows counting missing expected occurrences. An overdue gap or amount drift downgrades eligibility to PROBABLE. A cadence-inconsistent verified payee is NOT_RECURRING. Expected next dates are emitted only for DETECTED. The system describes recurrence evidence without claiming a subscription.

The demo ledger cannot supply verified payee keys and reports insufficient evidence. The synthetic evaluation used four positive and four negative sequences. It passed the declared thresholds. [Metrics](FA-03_EVALUATION_REPORT.md)

