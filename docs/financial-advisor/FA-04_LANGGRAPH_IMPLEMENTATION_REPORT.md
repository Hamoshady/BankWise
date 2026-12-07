# FA-04 LangGraph implementation

Six typed tool choices are supported for spending, categories, recurring payments, anomalies, budgets and recommendations. The authenticated owner is resolved by the existing assistant security boundary and the demo/account ledger guards. The advisory graph includes one read node with no banking tools, retrieval, writable step, or checkpointer. Timeout and invalid-result tests verify no financial values are emitted on those failures.

Completed stand-alone answers need no persistent conversation. A clarification stores only its typed continuation fields. A completed advisory turn removes its clarification metadata while preserving any existing banking conversation fields. A supplied foreign conversation is denied before the report executes. The Streamlit chat renders escaped bilingual answers and exact wire values with evidence and methodology.
