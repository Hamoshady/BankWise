# FA-03 security acceptance

| Check | Evidence |
|---|---|
| Owner scope | Other-owner-only entry was excluded; a foreign account selection failed; the selected owner's internal movement remained internal. |
| Authorization | Unverified demo customer rejected. The existing subject guard is covered by FA-01 and auth regression tests. A new FA-03 HTTP authentication surface is pending endpoint approval. |
| Unsupported references | The common query schema rejected an external-bank reference. |
| Prompt injection and identifier exposure | An injected English/Arabic reference never entered the returned report. Counterparty public account numbers and the foreign-only transaction ID were absent. Templates do not consume arbitrary text or use a language model. |
| Retrieved content and action prevention | The service has no retrieval, graph, assistant action, or mutation dependency. The SQLite execution trace contained only SELECT statements. There is no retrieved-content ingestion route to exercise. |
| Ledger and checkpoint integrity | Committed synthetic ledger fingerprints were identical. No checkpoint table was accessed in the SQL trace. A live FA-03 PostgreSQL checkpoint fingerprint was not measured. |

The service's subject argument is a trusted application identity. It must never be set from a user-controlled endpoint parameter. The normalized evidence entry point is for authorized internal sources and tests. No demo handler can promote merchant text, an arbitrary external inflow or a reference into a verified fact. [Tests](../../tests/unit/test_financial_intelligence.py)

