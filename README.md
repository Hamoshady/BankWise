# SAM-BANK

**Smart Automated Banking – Knowledge**

**An Arabic-first banking demo with local AI assistance and Egyptian National ID OCR.**

SAM-BANK combines a FastAPI backend, a Streamlit interface, PostgreSQL, document-based retrieval, and locally hosted language and OCR models. It is an educational banking simulation: balances and transactions are demo data, not connections to a live bank.

[Getting started بالعربي](docs/team_setup.md) · [Model weights](https://github.com/Hamoshady/BankWise/releases/tag/models-20261122-v1) · [API contract](docs/api_contract.md)

## Project demo | فيديو المشروع

[▶ Download the project demo (MP4) · تحميل فيديو شرح المشروع](https://github.com/Hamoshady/BankWise/releases/download/demo-20261218/SAM-BANK-demo.mp4)

Recorded on **18 December 2026**. The video is hosted in [GitHub Releases](https://github.com/Hamoshady/BankWise/releases/tag/demo-20261218) (about 115 MB). Download it to watch the walkthrough.

## What you can do

- Sign in with a username, password, and a single-use OTP. The shared development setup displays the OTP locally; it does not send a real SMS.
- Apply for an account using front/back National ID images, OCR-assisted data entry, and KYC review.
- Review applications and approve accounts. Newly approved accounts start at zero; authorized demo deposits are recorded as transactions.
- Transfer between 12-digit account numbers and view balances, transaction references, receipts, and statements.
- Ask an Arabic banking assistant questions backed by the project's document collection.
- Choose Arabic or English at entry; the assistant understands Arabic and Egyptian Arabic.
- Reset a forgotten password using a phone-bound, expiring, single-use code; old login sessions are revoked.
- Complete signup with locked OCR identity fields, a unique username and mandatory camera capture followed by manual identity review.
- Save an owner-scoped financial profile for budgeting, savings goals and loan comparisons across conversations.
- Compare three loan offers per product using saved income, expenses, commitments and reviewed age; see exclusion reasons and confirm eligible requests with OTP. These are modeled offers, not live bank approvals.
- Plan savings goals, monthly budgets and balance forecasts. Missing financial data is reported explicitly; a target-only savings calculation does not claim affordability.
- Run OCR experiments without changing the default production/development recognition backend.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit] --> API[FastAPI]
    API --> DB[(PostgreSQL)]
    API --> OCR[OpenCV + EasyOCR]
    API --> RAG[E5 retrieval]
    API --> LLM[Local Qwen3.5 via llama.cpp]
    RAG --> DOCS[Indexed banking documents]
```

EasyOCR remains the default. PaddleOCR, YOLO11n field/digit detectors, and CRNN-CTC are experimental components whose weights are included for reproducibility, but are not enabled by the normal launcher.

## Quick start

### Prerequisites

- An Intel/AMD x86-64 machine.
- Docker Desktop using **Linux containers / WSL2** on Windows, or Docker Engine with Compose on Linux.
- Python **3.11 or newer**, Git, and GitHub CLI (`gh`).
- Internet access for the initial download and Docker build.
- Around **20 GB free disk space**. **24 GB RAM is preferred**; 16 GB may work with other applications closed, but 8/16 GB memory limits have not been benchmarked. No NVIDIA GPU is required.

Official installers: [Docker Desktop](https://www.docker.com/products/docker-desktop/) · [Python](https://www.python.org/downloads/windows/) · [Git](https://git-scm.com/install/windows) · [GitHub CLI](https://cli.github.com/).

With Docker running, open PowerShell or a terminal:

```sh
gh auth login
gh repo clone Hamoshady/BankWise -- --branch main --single-branch
cd BankWise
python scripts/team.py start
```

On Linux, use `python3` if `python` is unavailable. Wait for **`SAM-BANK ready`**, then open **http://127.0.0.1:8501/**.

The launcher downloads the model release, verifies SHA-256 hashes, rebuilds the services from source, and restores the included database snapshot into a separate Docker volume on first startup. Initial downloads include about **3.86 GB of model files**, plus Docker/Python dependencies. Source ZIP downloads alone do not contain the large weights.

For a different port:

```sh
python scripts/team.py start --port 8502
```

### Stop, restart, and diagnose

Run these commands from the `BankWise` folder:

```sh
python scripts/team.py stop
python scripts/team.py start
python scripts/team.py status
python scripts/team.py logs
```

Each installation has its own database. Stopping the services preserves balances and transactions. Do not delete `.team.env` or Docker volumes if you want to retain that installation's data.

### Login and account approval

The snapshot retains existing accounts and password hashes. Obtain known login credentials from the project owner; passwords cannot be recovered from the hashes. A new signup request requires approval by an existing authorized reviewer. The reviewer account's stored plaintext credential was not confirmed against the snapshot; do not assume a default admin password exists.

## Update an existing Windows installation

Open PowerShell in your existing checkout, with Docker Desktop running:

```powershell
git status --short
git remote set-url origin https://github.com/Hamoshady/BankWise.git
git switch main
git pull --ff-only origin main
python scripts/team.py stop
python scripts/team.py start
```

If Git reports local changes or a divergent branch, stop and preserve those edits before updating; do not use `reset --hard`. The launcher rebuilds the services and applies migrations through `0014_customer_experience`. Existing Docker volumes, accounts and transactions remain in place. Keep the checkout folder, `.team.env`, and Compose project name unchanged. Updating code does not copy the owner's current database or financial profile into your installation. Each customer needs a saved financial profile and reviewed identity for a complete loan assessment.

## Current implementation and limits

The public product name is **SAM-BANK**. Internal Python imports (`bankwise`), environment variables (`BANKWISE_*`) and Docker resource names remain stable so upgrades retain existing installations and data. The repository URL remains `Hamoshady/BankWise`.

Camera capture is followed by manual review, not automated face matching or liveness detection. OCR may require a clearer image and reviewer correction. OTP uses the local development transport; deploying real phone recovery requires an SMS provider. The loan catalog contains project policies rather than live bank rates. The shipped snapshot is the existing distribution snapshot; private workstation databases, keys and newly captured identity images are not part of this code update.

See [customer experience](docs/customer_experience.md), [financial planning](docs/financial_planning.md) and [loan advisor](docs/loan_advisor.md).

## Included models

| Component | Model | Default |
|---|---|---|
| Assistant | Qwen3.5-4B, Q4_K_M GGUF | Yes |
| Retrieval | multilingual-e5-small | Yes |
| OCR | EasyOCR Arabic/English + CRAFT | Yes |
| Alternative OCR | Arabic PP-OCRv5 mobile recognition | No |
| Field localization | Trained YOLO11n field detector | No |
| Numeric OCR | YOLO11n digits and lightweight CRNN-CTC | No |

Weights are published under [Releases](https://github.com/Hamoshady/BankWise/releases). Qwen is split into release-sized parts and automatically reassembled. The package excludes unused historical Qwen2.5 weights and intermediate training checkpoints. Model origins, exact hashes, and license labels are in [the model manifest](configs/team_models.json); license notices are in [model-seed/licenses](distribution/team/model-seed/licenses).

## Repository guide

| Path | Purpose |
|---|---|
| `src/bankwise/` | API, authentication, banking demo, persistence, assistant, and retrieval |
| `src/id_ocr/` | OCR localization, preprocessing, recognition, validation, and experiments |
| `ui/` | Streamlit application |
| `scripts/team.py` | Docker launcher for a source checkout |
| `scripts/team_models.py` | Verified model download, packaging, and installation |
| `shared_snapshot/` | Database dump, runtime outputs/configuration, and supplied card examples |
| `test_data/` | Supplied OCR examples and reference data |
| `tests/` | Unit, integration, UI, and packaging checks |
| `evaluation/` | Benchmark protocols and recorded results |
| `docs/` | Setup, API, architecture, experiments, and limitations |

The shared snapshot includes real identity examples and runtime configuration at the owner's request. It is a local demo distribution, not a hardened public banking deployment. OCR formatting checks are not proof of document authenticity; OCR and model accuracy are not guaranteed across all cards.

## Documentation and verification

- [Arabic team setup](docs/team_setup.md)
- [Signup and review](docs/customer_onboarding.md)
- [Login OTP](docs/two_factor_login.md)
- [Account numbers](docs/account_numbers.md) and [transaction references](docs/transaction_references.md)
- [OCR backends](docs/ocr_backends.md) and [numeric OCR experiments](evaluation/numeric_ocr/README.md)
- [Local Qwen](docs/local_llm.md) and [semantic retrieval](docs/semantic_rag.md)
- [Backend development and tests](docs/backend_setup.md)
- [Previous development README](docs/README_previous.md)

The SAM-BANK update passed **736 unit/UI/model-packaging tests** and **136 backend integration tests** across the initial and follow-up runs, including disposable PostgreSQL, financial-profile isolation, recovery and database-bound loan comparison. Local API and UI startup also passed. Windows has not been directly tested. See [Actions](https://github.com/Hamoshady/BankWise/actions) for Docker build results; local results are not a claim that a new cloud run has completed.

```sh
python -m pytest tests/unit tests/ui tests/test_team_models.py -q
```

For backend integration tests on PowerShell, with Docker running and backend test dependencies installed:

```powershell
$env:BANKWISE_TEST_POSTGRES = "1"
python -m pytest tests/integration/backend -q
```

## Team

| Member | GitHub |
|---|---|
| Shady / repository owner | [@Hamoshady](https://github.com/Hamoshady) |
| Soliman | [@solimanmohamed7177-arch](https://github.com/solimanmohamed7177-arch) |
| Mohamed Nasser | [@mohamed-nasser170](https://github.com/mohamed-nasser170) |
| Mazen Samir | [@Mazen-samir1](https://github.com/Mazen-samir1) |
| Aya | [@aya205-elghon](https://github.com/aya205-elghon) |

Collaborator invitations are managed separately from this credits list; listing a member here does not itself grant repository access.

### Financial advisor / المستشار المالي

The advisor page is a persisted, goal-first Arabic conversation rather than a budget
form. It asks about the desired car or helps explore connected manufacturer sources,
then collects the deadline, income/spending, monthly saving, explicit allocation of
existing cash, risk preference and liquidity needs. Existing declared budgets and
complete classified-ledger evidence can prefill the conversation. Account balances
come only from the owner's open accounts, in EGP; numbers typed as account balances
never override the ledger. Registered emergency reserves remain outside the plan.

`POST /api/v1/financial-profile/advisor/chat` and
`GET /api/v1/financial-profile/advisor/latest` persist/reload owner-scoped dialogue
in `AssistantConversation`. Authentication, customer verification and ownership
checks precede access; updates lock existing conversation rows. No new migration is
required. Starting a new goal preserves prior conversations in the database. The
existing profile and planning APIs remain available, including their tests.

Market lookup currently covers **Nissan Sunny, Nissan Sentra and Chery Arrizo 5**,
using fixed manufacturer URLs. It returns published starting prices, the source URL,
retrieval date and the manufacturer's update date where available. This is not a
search of the entire Egyptian market. A blocked page, absent price or invalid data
produces an unavailable result, never a guessed price. The customer selects a quote
or can supply an explicitly approximate target. Registration, insurance, maintenance
and future changes in car prices are excluded from the base goal.

CIB product comparisons use the research sources in `configs/advisor_products.json`.
CIB is an external evidence source, **not the issuer of this educational app's demo
accounts**. CD tables are checked directly; if access is blocked, a clearly dated
reviewed snapshot is displayed. After seven days without verification, numeric
return scenarios are disabled. Changed/unrecognized live tables also disable them.
Only a verified fixed CD held to maturity can contribute an illustrative gross
return on the initially allocated principal. Monthly contributions earn no assumed
return, there is no reinvestment/rollover assumption, variable rates are not projected
as guaranteed, and products exceeding the goal horizon are excluded. The Savers
account has no client-specific rate assumed. Osoul is shown as unavailable according
to its reviewed subscription notice. No purchase, transfer or investment is executed.

Primary sources:
- [Nissan Sunny](https://en.nissan.com.eg/vehicles/new/sunny.html)
- [Nissan Sentra](https://en.nissan.com.eg/vehicles/new/sentra.html)
- [Chery Arrizo 5](https://www.chery-eg.com/en/car/arrizo-5)
- [CIB CDs](https://www.cibeg.com/en/personal/accounts-and-deposits/deposits/highest-cd)
- [CIB Savers](https://www.cibeg.com/en/personal/accounts-and-deposits/saving-accounts/savers)
- [CIB Osoul](https://www.cibeg.com/en/personal/funds/osoul)

Run the focused unit/UI tests with `python -m pytest tests/unit/test_goal_advisor.py
 tests/unit/test_finance.py tests/ui/test_goal_advisor_ui.py tests/ui/test_finance_ui.py`.
Run database/API tests with `BANKWISE_TEST_POSTGRES=1 python -m pytest
 tests/integration/backend/test_goal_advisor_api.py tests/integration/backend/test_finance_api.py`;
these create and remove an isolated PostgreSQL test container.

After source changes, refresh the local running images using
`python3 scripts/local_api.py up` and `python3 scripts/local_ui.py up`.
