# FA-01 integration regression

**Verdict: focused regression passed. Full-stack compatibility remains unverified.** The authenticated FA-01 route and its service passed against a synthetic in-memory ledger. Isolated checks also passed for legacy intent selection, transfer confirmation and replay, and Arabic display logic. The local interpreter lacks the LangGraph and Streamlit dependencies for the full suites. No approved isolated PostgreSQL environment was identified.

Reviewed the [implementation report](FA-01_IMPLEMENTATION_REPORT.md), [test evidence](FA-01_TEST_EVIDENCE.md), [architecture audit](BANKWISE_PROJECT_ARCHITECTURE_AUDIT.md), [assistant](../assistant.md), [backend setup](../backend_setup.md), and [Streamlit test instructions](../streamlit.md).

## Commands and actual results

Run from the BankWise repository root. Pytest caching and Python bytecode writes were disabled. Counts distinguish assertions from deselections, module skips, and collection errors.

| Run | Passed | Failed | Skipped | Other |
|---|---:|---:|---:|---|
| A · Finance, authentication, guard, 2FA, transport and Berka | 87 | 0 | 0 | 2 deselected, 1 TestClient deprecation warning |
| B · Assistant, persistence, backend and login collection only | 0 | 0 | 0 | 2 schema tests collected and deliberately left unexecuted. 4 collection errors due to missing LangGraph. |
| C · Streamlit suites | 0 | 0 | 2 | Both modules skipped at import because Streamlit is absent. |
| D · CIB catalog check | 0 | 1 | 0 | 3 deselected. Existing Windows raw-byte hash failure. |
| E · Supplemental checks | 6 | 0 | 0 | Standalone groups, counted separately from pytest. |

```powershell
# A
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/unit/test_cash_flow.py tests/unit/core/test_auth.py tests/unit/core/test_guard.py tests/unit/core/test_two_factor.py tests/unit/test_api_transport.py tests/unit/test_historical.py -k 'not historical_mutations and not cib_summaries'
# B
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs --collect-only tests/unit/test_assistant.py tests/unit/test_graph_persistence.py tests/integration/backend/test_assistant_api.py tests/integration/backend/test_database_schema.py tests/integration/backend/test_two_factor_login.py
# C
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/ui
# D
python -X utf8 -B -m pytest -p no:cacheprovider -q -rs tests/unit/test_historical.py -k cib_summaries
```

## Compatibility findings

| Area | Verified | Verification boundary |
|---|---|---|
| Financial Advisor API | Real bearer token and existing RBAC against the FA-01 router in a test app. Exact EGP decimal strings, required date-only arguments, invalid range/owner override rejection, foreign account denial, disabled mode, and unchanged ledger fingerprints. Service fixtures covered Cairo midnight, year/month boundaries and both 2026 clock transitions. The 105-row fixture produced EGP 1,076.25 for 10/50/100-row previews. The EGP 100.00 internal transfer stayed separate, and zero net differed from an empty period. | Static inspection confirms the real factory mounts the FA-01 and legacy routers. Full application lifespan, deployment and HTTP calls to a running full app remain unverified. [API factory](../../src/bankwise/api/main.py), [FA-01 tests](../../tests/unit/test_cash_flow.py) |
| Statements, account information and authentication | Existing reader returned the established 100-row preview and EGP 1,025.00 subtotal on the 105-row fixture. Source/destination statements still showed debit/credit. Regressions covered owner/KYC controls, authentication, JWT revocation, guards, OTP and transport. | Full account screens, the login-route session flow and live database-backed principal validation remain unverified. [Demo banking](../../src/bankwise/agents/banking.py), [backend login suite](../../tests/integration/backend/test_two_factor_login.py) |
| Transfer preparation and explicit confirmation | On a synthetic in-memory ledger with a seeded pending proposal, preparation succeeded. The actual confirmation method rejected a wrong OTP and accepted a valid one. Rolling back the first valid confirmation restored pending state, original balances and zero ledger rows. A committed retry followed by duplicate confirmation returned the same result with one ledger row and a single 1,025-minor-unit debit and credit. | The proposal was seeded outside LangGraph. Graph-driven proposal creation, confirmation HTTP endpoints, PostgreSQL locking and concurrent confirmation remain unverified. [Confirmation method](../../src/bankwise/agents/workflow.py#L297), [API cases](../../tests/integration/backend/test_assistant_api.py) |
| LangGraph and tool selection | The lexical helper selected spending in English and Arabic. The actual plan validator ordered the financial read before a gated operation and rejected a second gated operation. The existing spending tool still maps to the info node and legacy read branch. The FA-01 endpoint is outside the graph. | Actual LangGraph execution, model-backed selection, checkpoints and end-to-end conversation behavior remain unverified. Collection failed on the LangGraph import. [Graph](../../src/bankwise/agents/workflow.py), [planner](../../src/bankwise/agents/planner.py), [contracts](../../src/bankwise/agents/contracts.py) |
| Streamlit, Arabic and Berka | Actual UI functions ran with a Streamlit stand-in. The checks covered the dashboard balance and open-account count, Arabic legacy spending label and empty message, safe service-error display, and historical CZK inflows/outflows with missing, zero and dated last balances. The Berka SQLite suite passed full-query totals, pagination, grant scoping and empty/invalid-period checks. | Streamlit AppTest, browser rendering, chart rendering, navigation and session reruns remain unverified. The current spending UI is statement-style chat. The direct FA-01 route has no date controls in this UI. [UI](../../ui/app.py), [UI tests](../../tests/ui/test_streamlit.py), [Berka tests](../../tests/unit/test_historical.py) |
| PostgreSQL | The actual aggregate captured while running the SQLite service compiled with SQLAlchemy's PostgreSQL dialect to filtered sums and Cairo-derived UTC boundaries, with no LIMIT/OFFSET. SQLite execution verified scoped totals and unchanged ledger fingerprints. | No PostgreSQL connection or SQL execution. Engine-specific numeric results, owner isolation, zero writes, rollback, locks and query plans remain unverified. A database URL environment variable was present, but its value was not inspected and its isolation was unestablished. The existing test fixture provisions Docker PostgreSQL, runs migrations and truncates test tables, so it was not enabled. [Fixture](../../tests/integration/backend/conftest.py), [aggregate](../../src/bankwise/agents/cash_flow.py) |

## Issues and outstanding risks

- **Windows catalog failure.** [`test_cib_summaries_match_catalog_and_official_sources`](../../tests/unit/test_historical.py#L62) hashes raw working-tree bytes at line 70. The check failed even in UTF-8 mode. All five committed blobs and all five LF-normalized working copies matched the [catalog](../../configs/cib_sources.json). This reproduces the failure recorded in the FA-01 test evidence.
- **Full-stack evidence gap.** Missing LangGraph and Streamlit and the absence of an approved, pre-provisioned PostgreSQL test environment leave graph orchestration, browser behavior, deployment and production-dialect execution open. The focused cases detected no new FA-01 behavioral regression.
- **Intended interface boundary.** Authenticated API callers can request a period summary. Existing Streamlit spending chat still shows recent statement rows; it does not exercise the new endpoint.

<details>
<summary>Exact supplemental command E</summary>

```powershell
@'
import ast
import hashlib
import json
from contextlib import nullcontext
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys

sys.path.insert(0, 'src')
from sqlalchemy import event
from sqlalchemy.dialects import postgresql
from bankwise.agents.cash_flow import CashFlowQuery, summarize_cash_flow
from bankwise.agents.contracts import AGENTS, ConfirmationInput
from bankwise.agents.planner import validate_plan
from bankwise.core.errors import ServiceUnavailable

def load(path, keep=lambda node: True, scope=None):
    path = Path(path)
    tree = ast.parse(path.read_text(encoding='utf-8'))
    tree.body = [node for node in tree.body if keep(node)]
    scope = {'__file__': str(path)} if scope is None else scope
    exec(compile(tree, str(path), 'exec'), scope)
    return scope

workflow = load('src/bankwise/agents/workflow.py',
    lambda node: not (isinstance(node, ast.ImportFrom) and node.module == 'langgraph.graph'))
assert workflow['route']('spending') == workflow['route']('\u0645\u0635\u0631\u0648\u0641\u0627\u062a') == ['analyze_spending']
assert 'analyze_spending' in AGENTS['info']
assert validate_plan(['execute_transfer', 'analyze_spending']) == ['analyze_spending', 'execute_transfer']
try:
    validate_plan(['execute_transfer', 'open_account'])
except ServiceUnavailable:
    pass
else:
    raise AssertionError('second gated tool accepted')
print('PASS 1: legacy intent and planner validation')

scope = load('tests/unit/test_assistant.py', lambda node: not (
    isinstance(node, ast.ImportFrom) and node.module == 'bankwise.agents.workflow'))
fixture = scope['bank'].__wrapped__()
bank = next(fixture)
try:
    session, owner, _, source, destination = bank
    service = workflow['AssistantWorkflow'](session, owner, demo=True, knowledge=None, audit=lambda *args: None)
    args = {'account_id': str(source.id), 'beneficiary_id': str(destination.id), 'amount': '10.25'}
    service.bank.prepare('execute_transfer', args)
    conversation = service.conversation()
    pending = workflow['AssistantOperation'](conversation_id=conversation.id, owner_id=owner,
        tool='execute_transfer', arguments=args, otp_hash=workflow['_hasher'].hash('123456'),
        expires_at=scope['datetime'].now(scope['timezone'].utc) + scope['timedelta'](minutes=5))
    session.add(pending)
    session.commit()
    def confirm(code):
        return service.confirm(pending.id, ConfirmationInput(approved=True, otp=code))
    assert confirm('000000')['status'] == 'invalid_otp'
    session.commit()
    assert (source.balance, destination.balance) == (1000000, 0)
    first = confirm('123456')
    assert first['status'] == 'completed'
    session.rollback()
    assert (source.balance, destination.balance) == (1000000, 0)
    assert pending.status == 'pending'
    assert session.query(scope['DemoTransaction']).count() == 0
    committed = confirm('123456')
    session.commit()
    assert confirm('123456')['result'] == committed['result']
    assert (source.balance, destination.balance) == (998975, 1025)
    assert session.query(scope['DemoTransaction']).count() == 1
finally:
    fixture.close()
print('PASS 2: legacy preparation, OTP rejection, confirmation, rollback and replay in SQLite memory')

calls = []
def capture(name, result=None):
    def run(*args, **kwargs):
        calls.append((name, args))
        return result
    return run
st = SimpleNamespace(**{name: capture(name) for name in
    ('metric','info','error','markdown','caption','dataframe','write','divider','button')})
column = SimpleNamespace(metric=st.metric, markdown=st.markdown, button=st.button)
class Column:
    def __enter__(self): return column
    def __exit__(self, *args): pass
    def __getattr__(self, key): return getattr(column, key)
st.columns = lambda spec: [Column() for _ in range(spec if isinstance(spec, int) else len(spec))]
st.expander = lambda _: nullcontext()
class State(dict):
    __getattr__ = dict.__getitem__
state = State(username='demo_user', statement=True)
class UIError(Exception): status = 503
ui = dict(__file__='ui/app.py', st=st, S=state, Decimal=Decimal, TOOLS={}, PAGES=list(range(9)),
          heading=capture('heading'), go=lambda _: None, APIError=UIError,
          identity_status=lambda: {'verified': True},
          snapshot=lambda: {'accounts': [{'balance':'42.00','status':'open'}], 'transactions': []})
load('ui/app.py', lambda n: isinstance(n, ast.FunctionDef) and n.name in
    {'attempt','money','dashboard','transactions','results_view','historical_result'}, ui)
ui['dashboard']()
assert ('metric', ('\u0627\u0644\u062d\u0633\u0627\u0628\u0627\u062a \u0627\u0644\u0645\u0641\u062a\u0648\u062d\u0629', 1)) in calls
assert any(name == 'markdown' and '42.00' in args[0] for name,args in calls)
assert any(name == 'info' for name,args in calls)
calls.clear()
ui['results_view']({'trace':['info'], 'results':[{'tool':'analyze_spending','data':
    {'accounts':[{'id':'A','balance':'42.00'}], 'transactions':[]}}]})
assert any(name == 'write' and '\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0625\u0646\u0641\u0627\u0642' in args[0] for name,args in calls)
assert any(name == 'info' for name,args in calls)
def unavailable(): raise UIError('synthetic service error')
assert ui['attempt'](unavailable) is None
assert ('error', ('synthetic service error',)) in calls
for balance, date, expected in [(None,None,'\u063a\u064a\u0631 \u0645\u062a\u0627\u062d'),('0.00','1998-01-31','0.00'),('75.05','1998-02-02','75.05')]:
    calls.clear()
    ui['historical_result'](dict(notice='research', latest_balance=balance, as_of=date,
        incoming_total='100.10', outgoing_total='20.05', monthly=[], transactions=[], total_transactions=0, offset=0))
    metrics = [args for name,args in calls if name=='metric']
    assert 'CZK' in metrics[0][0] and metrics[0][1] == expected
    assert [args[1] for args in metrics[1:]] == ['100.10','20.05']
    assert not date or any(date in args[0] for name,args in calls if name=='caption')
print('PASS 3: isolated Arabic dashboard, legacy spending display, error/empty and Berka rendering')

fixture = load('tests/unit/test_cash_flow.py')['ledger'].__wrapped__()
ledger = next(fixture)
statements = []
def record(state):
    statement = state.statement.compile(dialect=postgresql.dialect())
    statements.append((str(statement), statement.params))
event.listen(ledger.session, 'do_orm_execute', record)
try:
    summarize_cash_flow(ledger.session, str(ledger.alice), CashFlowQuery(start='2026-01-01',end='2026-02-01'))
    sql, params = statements[-1]
    assert 'sum(' in sql and 'FILTER (WHERE' in sql
    assert ' LIMIT ' not in sql and ' OFFSET ' not in sql
    assert {p.isoformat() for p in params.values() if hasattr(p,'tzinfo')} == {
        '2025-12-31T22:00:00+00:00','2026-01-31T22:00:00+00:00'}
finally:
    fixture.close()
print('PASS 4: PostgreSQL dialect compilation of the exercised aggregate (no connection)')

factory = ast.parse(Path('src/bankwise/api/main.py').read_text(encoding='utf-8'))
mounts = [ast.unparse(n) for n in ast.walk(factory) if isinstance(n, ast.Call)
          and isinstance(n.func, ast.Attribute) and n.func.attr == 'include_router']
assert 'app.include_router(assistant.router)' in mounts
assert 'app.include_router(cash_flow.router)' in mounts
print('PASS 5: static factory wiring retains legacy router and mounts FA-01')

catalog = json.loads(Path('configs/cib_sources.json').read_text(encoding='utf-8'))
for slug, meta in catalog['documents'].items():
    path = Path('knowledge/cib') / (slug+'.md')
    committed = subprocess.check_output(('git','-c','safe.directory='+Path.cwd().as_posix(),
        '--no-optional-locks','show','HEAD:'+path.as_posix()))
    assert hashlib.sha256(committed).hexdigest() == meta['sha256']
    assert hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest() == meta['sha256']
print('PASS 6: all five committed and LF-normalized policy hashes match the catalog')
'@ | python -X utf8 -B -
```

</details>

## Git preservation

Baseline branch `main`, HEAD `7352312e8a7785e72340685aa933c1fed063bb03`. Staged binary diff SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`. Unstaged binary diff SHA-256 `7914bc52b2b7d5e690538c5e5c0575fbadbecb032ef938d3316969b0980f4880`. Baseline status included three tracked FA-01 modifications and 13 untracked files.

The final branch, HEAD and both diff fingerprints matched the baseline. Content SHA-256 matched for all 406 existing paths, including the existing FA-01 files and earlier reports. Git status gained only this untracked report. No dependencies were installed and no migrations, Docker starts, external database connections, source edits, test edits or staging changes occurred. Synthetic fixture rows existed only in memory.
