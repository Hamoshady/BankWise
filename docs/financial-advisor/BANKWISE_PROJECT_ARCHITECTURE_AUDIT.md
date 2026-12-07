# BankWise project architecture audit

## Scope and product

Audited the local BankWise checkout on 2026-12-07 at `main`, `7352312e8a7785e72340685aa933c1fed063bb03`. The configured origin matches the repository named in the request. This was a static audit. Installed versions, running services, deployment behavior, and test results for this checkout are **NOT VERIFIED**. The evidence comes from this checkout.

BankWise is an Arabic-first graduation-project banking simulator for demo customers, reviewers, deposit staff, and team operators. It supports password and OTP sign-in, Egyptian National ID onboarding and review, demo EGP accounts and transfers, statements and receipts, loan estimates and application intake, cited banking policy help, and a separately granted historical CZK research workspace. Egyptian Arabic is the interface language. The supervisor prompt accepts Egyptian Arabic and English, RAG normalizes Arabic and has multilingual models, and the default OCR covers Arabic and English. A full English UI and live bank integration are absent. [README](../../README.md), [team setup](../team_setup.md), [research data design](../real_banking_data.md), [UI](../../ui/app.py), [planner](../../src/bankwise/agents/planner.py).

## Verified stack and runtime paths

Versions below are dependency declarations or team image pins. `pyproject.toml` declares package version 0.3.0 and Python >=3.10. Team Dockerfiles use Python 3.11 slim.

| Layer | Declared or pinned stack and verified usage |
|---|---|
| API and UI | Team API lock FastAPI 0.162.0, Uvicorn 0.54.0, Pydantic 2.14.2. `api/main.py:create_app` registers routers and lifespan. Team UI lock Streamlit 1.67.0 and HTTPX 0.28.1. `ui/client.py:Client.request` sends authenticated HTTP requests. `ui/app.py` selects page handlers and holds session state. |
| Database | PostgreSQL 16-alpine in both Compose files. Team API uses SQLAlchemy 2.0.55, psycopg 3.3.6 and Alembic 1.20.1. `database/session.py:Database` creates the engine and sessions and checks schema readiness. ORM models coexist with SQLAlchemy Core tables for Berka and checkpoints. `alembic.ini` points at `src/bankwise/database/migrations`, with migration files 0001–0012. |
| Identity and security | Team PyJWT 2.15.1 and argon2-cffi 25.1.0. `core/auth.py:TokenService` issues and authenticates JWTs. `core/passwords.py` verifies stored hashes through the account store. `core/guard.py:SecurityService` enforces authentication, permission checks and limits. `database/otp.py:OtpChallengeStore` persists login challenges. `core/sms.py` supplies delivery abstraction and development delivery. |
| Orchestration and inference | LangGraph 1.2.22 via `agents/workflow.py:AssistantWorkflow.chat` and a custom `agents/checkpoints.py:DatabaseSaver`. Team model Qwen3.5-4B Q4_K_M GGUF with loopback llama.cpp release b12359 from `configs/local_llm_manifest.json` and `distribution/windows-snapshot/serve.py`. `rag/semantic.py:SemanticRuntime` also has an in-process Qwen2.5-1.5B path when configured without an external LLM. Transformers is pinned to 4.57.6 in the team API lock. |
| RAG and vector search | `rag/semantic.py:SemanticRuntime.embed/answer` uses multilingual-e5-small and ranks eligible records and sentence evidence in Python. `rag/postgres_store.py:PostgresVectorStore` stores records in PostgreSQL, and `rag/vector_store.py:SQLiteVectorStore` supports the local path. `rag/retriever.py:Retriever.search` implements cosine scoring for the hashing path. No PostgreSQL vector extension or ANN index is used by these paths. |
| Documents and PDF | `rag/parser.py:DocumentParser` handles TXT/Markdown and has optional PDF text extraction via pypdf. The API ingests text. `rag/chunker.py:TextChunker` splits content. `agents/pdf.py:statement_pdf` creates statement PDF bytes with ReportLab 5.1.0 in the team lock. Identity image OCR is a separate pipeline. |
| OCR | Team EasyOCR 1.7.2, OpenCV headless 5.0.0.93 and NumPy 2.4.6. `id_ocr/pipeline.py:IdOcrPipeline` runs alignment, preprocessing, extraction, validation and decisions via `id_ocr/engine.py` by default. Optional requirements pin PaddlePaddle 3.2.2, PaddleOCR 3.3.2 and Ultralytics 8.3.228. `paddle_engine.py`, `field_detector.py`, `numeric.py`, and `numeric_crnn.py` contain alternate implementations. Actual accelerator availability is **NOT VERIFIED**. |
| Cache and maintenance | `SemanticRuntime.answer` bounds in-memory embedding, sentence and selection caches. `ui/app.py:snapshot` keeps statements in Streamlit session state. OTP demo inbox is process-local. `api/main.py:create_app` schedules `onboarding.purge_expired` in lifespan. No distributed cache, external queue worker or scheduled Advisor calculation is wired here. |
| Packaging and testing | `compose.yaml` runs database and API. `compose.team.yaml` adds the initialization and Streamlit services. `scripts/team.py`, `scripts/team_models.py` and `distribution/team/initialize.py` orchestrate the team setup and model/snapshot preparation. Root Dockerfiles cover API, UI, semantic and experimental OCR builds. Pytest >=7.4 is declared, with FastAPI/HTTPX tests, PostgreSQL integration fixtures, SQLite unit fixtures, Streamlit AppTest and separate OCR/model benchmarks. |

Version sources include [API lock](../../distribution/team/requirements-api.lock), [UI lock](../../distribution/team/requirements-ui.lock), [project metadata](../../pyproject.toml), [base requirements](../../requirements.txt), [UI requirements](../../requirements-ui.txt), [semantic requirements](../../requirements-semantic.txt), [Paddle requirements](../../requirements-ocr-paddle.txt), [YOLO requirements](../../requirements-ocr-yolo.txt), [team deployment](../../compose.team.yaml), [local deployment](../../compose.yaml), and [Alembic configuration](../../alembic.ini).

## Application architecture

```mermaid
flowchart LR
    UI["Streamlit app and onboarding"] --> Client["HTTPX Client"]
    Client --> API["FastAPI create_app and routers"]
    API --> Guard["SecurityService and RBAC"]
    Guard --> Auth["JWT, password and login OTP"]
    API --> KYC["Identity and onboarding services"]
    KYC --> OCR["IdOcrAdapter and IdOcrPipeline"]
    API --> Graph["AssistantWorkflow / LangGraph"]
    Graph --> Planner["Validated tool plan"]
    Planner --> LLM["Local Qwen inference"]
    API --> Demo["Owner-scoped DemoBanking"]
    Graph --> Demo
    API --> Hist["Grant-scoped HistoricalBanking"]
    Graph --> Hist
    API --> RAG["Policy query and document routes"]
    Graph --> RAG
    RAG --> LLM
    RAG --> Embed["E5 or hashing retrieval"]
    API --> Retention["Onboarding expiry task"]
    Auth --> DB[("PostgreSQL")]
    KYC --> DB
    Demo --> DB
    Hist --> DB
    Graph --> DB
    RAG --> DB
    Retention --> DB
    Embed --> Policy["Eligible policy chunks"]
    RAG --> Policy
```

Verified wiring in [API factory](../../src/bankwise/api/main.py), [assistant router](../../src/bankwise/api/routers/assistant.py), [workflow](../../src/bankwise/agents/workflow.py), [RAG router](../../src/bankwise/api/routers/rag.py), and [database session](../../src/bankwise/database/session.py).

## Workflow trace

| Workflow | Source-level call sequence and result |
|---|---|
| Sign-in and logout | `ui/app.py:login/otp_screen` → `api/routers/auth.py:login` → `SecurityService.login` with database-backed account authentication → `OtpChallengeStore` and configured SMS delivery → `auth.verify_otp` → `SecurityService.issue_token` → `TokenService.issue`. Protected routes use bearer dependencies and `SecurityService.guard`. `auth.logout` revokes the token. |
| Identification and onboarding | `ui/onboarding.py:wizard/_wizard` → `api/routers/onboarding.py:phone/phone_verify` → `images/details/credentials/submit`. `own` checks the application grant. Staff use `reviews/review_detail/decide`. Approval activates the user, creates a verified demo customer and creates a zero-balance account in one transaction. Earlier identity review remains in `api/routers/identity_review.py:status/submit/queue/detail/decide`. |
| Account and balance | `ui/app.py:snapshot/dashboard/accounts_page` → `Client.chat` with `get_statement` → `assistant.chat` → `AssistantWorkflow.chat` → `DemoBanking.read/account/require_kyc` → owner-scoped demo accounts and ledger rows. Open and close use the confirmation path. |
| Transactions and statements | `get_statement/get_last_withdrawals/get_last_deposits` dispatch through the graph's info node to `DemoBanking.read`. `assistant.pdf` calls the same statement read before `statement_pdf`. `assistant.history` and `historical_pdf` call `HistoricalBanking.read` with research grants. |
| Transfer and staff deposit | `ui/app.py:transfer_page/submit_action/confirmation` → graph → `DemoBanking.prepare` → pending operation → `assistant.confirm` → `AssistantWorkflow.confirm` → `DemoBanking.execute`, which rechecks and records the ledger mutation. `ui/onboarding.py:deposits` → `onboarding.deposit_accounts/deposit` provides a distinct staff-only, idempotency-checked credit workflow. |
| Loan | `ui/app.py:loans_page` → assistant → `agents/banking.py:installments` for a Decimal estimate, or `DemoBanking.read` for KYC-based permission to apply. A confirmed `create_loan_request` records `pending_review`. Underwriting, approval and disbursement were not found in the registered paths. |
| Card services | `financial_schema.py:card` and `import_financial.py:import_data` model/import research cards. Historical transaction labels include card withdrawals. No live card service, card-management route, or card action tool was found in `api/main.py`, `agents/contracts.py` or `ui/app.py`. Identity-card OCR is a separate workflow. |
| Complaints | No complaint router, ticket model, tool or UI handler was found in the app factory, database models, tool contracts or UI. `docs/roadmap.md` describes planned complaint tickets. |
| Knowledge | `ui/app.py:knowledge_page` or assistant `search_knowledge_base` → `api/routers/rag.py:query` → eligible shared/private records from `PostgresVectorStore` → lexical/extractive or semantic evidence selection. API `ingest` uses text chunking. `rag/import_policies.py` imports policy documents, including simulated policies and reviewed Arabic CIB summaries from `knowledge/`. |
| Advisor | `ui/app.py:chat_page/send_chat/results_view` → assistant chat → explicit tool or `plan_with_llm` → `analyze_spending` dispatched to ordinary demo read or historical read. `historical_page` separately calls the history API to graph research flows. See the [deep audit](FINANCIAL_ADVISOR_DEEP_AUDIT.md). |
| OCR | `identity.verify/verify_request`, `identity.extract_own` or `onboarding.images` → `IdentityProcessingService.process_upload/extract_own_upload/extract_application_upload` → `IdOcrAdapter.process` → `IdOcrPipeline.process` → field extraction, parsing and decision summaries. Verification and onboarding use different persistence and authorization paths. `src/id_ocr/cli.py` and `scripts/benchmark_ocr.py` provide independent CLI and evaluation paths. |

The entry points and cross-checks are in [routers](../../src/bankwise/api/routers), [database](../../src/bankwise/database), [identity integration](../../src/bankwise/integration), [UI](../../ui), and [OCR implementation](../../src/id_ocr).

## Dependency map and coordination

| Boundary | Upstream dependency and consumers | Coordinate changes with |
|---|---|---|
| Session and authorization | JWT subject → RBAC → customer identity, owner-scoped conversation, or research grant. Shared by banking, OCR and RAG. | Backend and security |
| Demo ledger | `DemoBanking` directly queries the shared SQLAlchemy models. Transfer, deposit, onboarding and statements share those tables and account numbering. There is no separate transaction microservice. | Banking backend and database |
| Research history | `HistoricalBanking` directly queries `berka_account/disp/trans/loan`, grants and import metadata. Account selection uses the grant join and remains separate from demo KYC. | Database and research data owners |
| AI and policy | The graph's supervisor and semantic RAG share local inference resources. Policy documents describe policy, while ledger reads provide customer-keyed financial data. | AI and policy maintainers |
| UI and schema | Streamlit consumes assistant contracts and dynamic result dictionaries. Auth, confirmation, onboarding, policy and research all share the UI client and session lifecycle. | UI and backend |
| Snapshot and deployment | Compose, model manifests, migration history and deployment scripts govern the shared demo setup. | Delivery and database maintainers |

Named module ownership is **NOT VERIFIED**. The README lists team members but does not assign ownership. Treat `src/bankwise/core/`, authentication/identity/onboarding routers, ledger models and migrations, `DemoBanking.prepare/execute`, `AssistantWorkflow.confirm`, shared RAG, the shared UI client, and deployment/snapshot files as coordination boundaries.

## Repository conventions

- Python packages live under `src/`. Typed API inputs reject unexpected fields where configured. Shared handlers sanitize validation and database errors. Database work uses request-scoped SQLAlchemy sessions and explicit commits or transaction contexts. [Project metadata](../../pyproject.toml), [API dependencies](../../src/bankwise/api/deps.py), [error handlers](../../src/bankwise/api/errors.py).
- Demo money uses integer minor units and EGP. Historical money uses SQL Numeric and explicit CZK. Conversations pin the dataset. Confirmed mutations require OTP and revalidation. Native checkpoints are diagnostic state. [Banking](../../src/bankwise/agents/banking.py), [historical](../../src/bankwise/agents/historical.py), [assistant docs](../assistant.md).
- `docs/` contains current and older handoffs. For example, the opening status in `docs/api_contract.md` predates current loan and UI wiring. `SHARE.md` describes a source-only archive, whereas the team checkout includes a snapshot. Distribution templates and model provenance belong under `distribution/` and `configs/`. [Source sharing](../../SHARE.md), [snapshot description](../../shared_snapshot/README.md).
- `tests/` defines expectations. `evaluation/` and `scripts/` distinguish prior benchmark outputs from running features. Supplied identity images, snapshots and audit payloads were excluded from content inspection. [Tests](../../tests), [evaluation](../../evaluation), [scripts](../../scripts).
