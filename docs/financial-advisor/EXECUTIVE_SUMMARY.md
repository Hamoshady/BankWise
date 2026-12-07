# BankWise Financial Advisor executive summary

BankWise is an Arabic-first banking simulator with FastAPI, Streamlit, PostgreSQL, local LangGraph/Qwen assistance, policy retrieval, and Egyptian National ID OCR. Signup and identity review activate demo accounts. Confirmed transfers, staff deposits, loan requests and statements share the demo ledger. The Berka research workspace uses separately granted historical CZK data. [Project architecture](BANKWISE_PROJECT_ARCHITECTURE_AUDIT.md)

## What has been built

- The assistant can select the `analyze_spending` tool from Arabic or English requests. It reads an authenticated customer's demo EGP ledger or their granted Berka research sample. The demo path returns up to 100 recent rows and an outgoing subtotal. Berka calculates full-query inflows, outflows and monthly buckets, which its research UI displays. [Tool contracts](../../src/bankwise/agents/contracts.py), [demo reader](../../src/bankwise/agents/banking.py), [historical reader](../../src/bankwise/agents/historical.py), [UI](../../ui/app.py)
- The LLM selects tools. Money arithmetic uses integer minor units or SQL Numeric, and policy questions can return cited documents. The Advisor has no personalized planning model or transaction-backed recommendation engine. [Planner](../../src/bankwise/agents/planner.py), [graph](../../src/bankwise/agents/workflow.py), [policy router](../../src/bankwise/api/routers/rag.py)

## What needs attention

- The demo spending path accepts no dates and sums only the displayed slice, so it cannot answer a full-period spending or cash-flow question. The UI never displays that subtotal. An own-account transfer can appear as a debit when one account is selected, and the research UI renders an unavailable balance as zero. [Deep audit and defects](FINANCIAL_ADVISOR_DEEP_AUDIT.md#calculations-boundaries-and-verified-defects)
- The checkout lacks demo net cash flow, estimated income versus transfer classification, category totals, computed comparisons, recurring or unusual spending detection, budgets, goals and evidence-backed recommendations. Berka's chart is a research visualization. Rich tool output can persist in graph checkpoints even though the checkpoint API exposes summary metadata. [Feature matrix](FINANCIAL_ADVISOR_DEEP_AUDIT.md#feature-gap-matrix), [security findings](FINANCIAL_ADVISOR_DEEP_AUDIT.md#security-and-financial-safety)

## First implementation task

Build **FA-01**, an isolated, read-only demo cash-flow service with authenticated ownership, an explicit Cairo period, and exact EGP totals over every matching row. Return inflow, outflow and net with data coverage and clear handling of transfers between accounts owned by the same customer. Prove the result on a hand-calculated fixture with more than 100 transactions and another customer's activity, plus month-boundary and empty-period fixtures. Wire a typed API and UI after those checks. Add categorization, budgets and evidence-based insights when suitable data exists. This sequence preserves the team's statement, transfer confirmation, identity, database migration, RAG and OCR workflows. [Development roadmap](FINANCIAL_ADVISOR_DEVELOPMENT_ROADMAP.md)

## Verification

Static audit of branch `main`, HEAD `7352312e8a7785e72340685aa933c1fed063bb03`. Initial Git status was clean. The initial staged patch SHA-256 was `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. The initial content fingerprint covered 393 non-ignored files outside the report directory and was `9df3480906f5e070b1b9e825891f56278b356778d9ecc64bf31d8d0242598170`. Existing tests were inspected; execution, runtime behavior, deployment, and sensitive snapshot contents are **NOT VERIFIED**.

The post-audit branch, HEAD, staged patch fingerprint and 393-file content fingerprint matched the baseline. Final Git status contained only the four untracked audit reports. Both staged and working-tree comparisons for `src/`, `tests/` and `ui/` were empty. The content fingerprint hashes each sorted relative Git path together with its file's SHA-256 and includes tracked and non-ignored untracked paths outside the report directory.
