# FA-03.1 spending patterns

The analyzer returns inflow, outflow, net, internal transfer volume, treasury receipts and verified adjustment gross totals as separate typed insights. Money uses Decimal EGP. An empty selected period produces null cash totals. An internal-only period remains observed with zero external flow. The owner-scoped database check matched all four baseline FA-01 and FA-02 totals.

External debits without verified purchase evidence remain UNKNOWN_PURPOSE and are described as candidate outflows. Verified category attribution is supported for trusted normalized evidence. The dominant category is reported against the positive net candidate outflow denominator, with unknown-purpose amounts retained in that denominator. Gross daily, Cairo Monday-week and monthly trends cover occupied buckets. Rows from partial buckets retain their clipped date range. Month-over-month gross change requires consecutive complete Cairo calendar months and completeness evidence.

Attribution reduces the original category only for a verified credit with a present eligible original. Credit caps are allocated once in date order across history and the selected period. An unlinked adjustment remains in gross movement and cash totals. The fixture includes duplicate rows, unlinked adjustments, a partial prior-month credit, a later reversal, and an internal movement. [Tests](../../tests/unit/test_financial_intelligence.py)

