# FA-04 conversational tests

The resumed backend command ran the new advisor cases with FA-01 to FA-03 service, endpoint, adapter, historical, authentication and assistant regressions. Result was 143 passed, 0 failed, 0 skipped and 1 deselected. The deselection was the documented historical catalog byte-hash check.

The 17 new cases include 12 bilingual intent fixtures, exact scoped financial evidence, clarification and foreign conversation denial, timeout and invalid tool outcomes, and action abstention. The separate disposable live case invoked the actual chat route with authenticated and unauthorized callers and passed. The dashboard/browser acceptance did not depend on an LLM.
