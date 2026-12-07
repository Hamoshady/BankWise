# FA-03 implementation report

FA-03 runs one read-only pipeline over an authenticated owner's Cairo EGP ledger. The database entry point accepts the existing `CashFlowQuery` and a subject supplied by its trusted caller. It reuses FA-01's ownership and period query and FA-02's movement classifier. The SQLite acceptance case invokes that entry point directly.

```mermaid
flowchart LR
    A[Authenticated subject and Cairo period] --> B[FA-01 owner scope]
    B --> C[FA-02 movement classification]
    C --> D[Typed evidence ledger]
    D --> S[Spending patterns]
    D --> R[Recurring detection]
    D --> U[Anomaly detection]
    D --> P[Budget planning]
    R --> P
    S --> E[Recommendation eligibility and prioritization]
    R --> E
    U --> E
    P --> E
    E --> F[Bilingual typed report]
```

The service reads six months of history from the first day of the selected start month and the selected date range. The report models serialize Decimal values as strings through Pydantic. A separate computation entry point accepts already authorized normalized evidence for reproducible tests. The demo adapter derives direction and treasury receipts from ledger relationships. Merchant, purchase category, earned income, source completeness and verified adjustment linkage are absent in demo storage and stay unavailable. The normalized model supports trusted evidence for those facts; there is no client-supplied evidence path.

The baseline inventory was recorded before edits at `7352312e8a7785e72340685aa933c1fed063bb03` on `main`, with origin `https://github.com/Hamoshady/BankWise.git` and no staged changes. Existing changes were in `src/bankwise/api/main.py`, `tests/ui/test_streamlit.py`, `ui/app.py` and `ui/client.py`. Existing untracked work included the financial advisor docs, FA-01/FA-02 agents and router, backend and adapter tests, and dashboard. This phase adds only the [service](../../src/bankwise/agents/financial_intelligence.py), [evaluation tests](../../tests/unit/test_financial_intelligence.py) and the nine FA-03 reports.

The service is integrated with the real ledger access layer. No public route, dashboard panel or graph tool was added. A public endpoint requires approval under the master brief. The new module has no dependency additions or migrations. [Final acceptance](FA-03_FINAL_ACCEPTANCE.md)

