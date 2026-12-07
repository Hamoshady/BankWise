# FA-03 and FA-04 integration

Customer navigation opens a dashboard that calls the authenticated read-only FA-03 endpoint. Chat uses the same financial intelligence service with the same authenticated subject and Cairo period contract. The live integration case compared the complete outflow metric between both layers including evidence and methodology. The UI retains no cross-session advisory history and presents the results as supplied by the service.

Changed tracked files are src/bankwise/agents/contracts.py, src/bankwise/agents/workflow.py, ui/app.py and ui/client.py. The master workflow also added or changed src/bankwise/agents/financial_advisor.py, ui/cash_movements.py, ui/financial_insights_view.py, tests/ui/test_financial_insights.py, tests/unit/test_financial_advisor.py and tests/integration/backend/test_financial_insights_postgres.py. The nine checkpoint and acceptance reports document the work. Pre-existing team modifications, including the Berka behavior, were preserved.
