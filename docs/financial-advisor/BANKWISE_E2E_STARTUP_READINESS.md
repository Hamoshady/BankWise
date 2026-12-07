# BankWise manual E2E startup readiness

**Startup held for review.** The documented team launcher is unsuitable for this isolated, no-pull run. A fresh synthetic database and native API/UI launch can use the current checkout and existing Python environments once the local OCR weights are available and verified. Full semantic and legacy natural-language acceptance also needs the local E5 weights, Qwen GGUF and compatible llama.cpp server. None of the documented model directories exists in this checkout, and `llama-server` was not found on PATH. No application service was started, no image was pulled, and no database was contacted.

## Supported launch paths

### Final Windows EasyOCR inventory

The earlier inventory below records the state before the approved download. Download evidence is being collected in `%LOCALAPPDATA%\BankWise-PlanA-OCR-__p9xlie`. The downloader retains the approved ZIPs in `archives` and publishes the model folder only after all three checks pass. The Arabic weight matched the manifest at 215,400,714 bytes. The slow CRAFT transfer resumed from its existing 9,437,184-byte prefix using byte ranges from the same approved URL. English verification follows CRAFT verification.

**BLOCKED.** The targeted Windows inventory found none of the three files in the checked paths. EasyOCR 1.7.2 is installed in the prepared API environment and an adjacent BankWise checkout's virtual environment. Their package model directories contained no required weights, including in the scoped nested search. EasyOCR was absent from the inspected prepared UI, host Python 3.11 and current checkout virtual environment locations. The inventory covered EasyOCR's default `%USERPROFILE%\.EasyOCR\model`, conventional EasyOCR/BankWise cache locations under the Windows user profile and app data, repository asset paths and the relevant Python environments. OCR path overrides `BANKWISE_OCR_MODEL_DIR`, `EASYOCR_MODULE_PATH` and `MODULE_PATH` were unset at process, user and machine scope. No packages or models were imported.

The expected values below apply to the extracted `.pth` files. The official archives are the URLs recorded in the [team model manifest](../../configs/team_models.json).

| Filename | Expected bytes | Expected SHA-256 | Official source | Actual Windows path, SHA-256 and match |
|---|---:|---|---|---|
| `arabic.pth` | 215,400,714 | `2a9afd42c374deb98aed0b53c9b77d75e1d00d4e0501f3b0276c54190c89b1a8` | [EasyOCR arabic.zip](https://github.com/JaidedAI/EasyOCR/releases/download/pre-v1.1.6/arabic.zip) | File not found. No path or hash; match unverified. |
| `english_g2.pth` | 15,143,997 | `e2272681d9d67a04e2dff396b6e95077bc19001f8f6d3593c307b9852e1c29e8` | [EasyOCR english_g2.zip](https://github.com/JaidedAI/EasyOCR/releases/download/v1.3/english_g2.zip) | File not found. No path or hash; match unverified. |
| `craft_mlt_25k.pth` | 83,152,330 | `4a5efbfb48b4081100544e75e1e2b57f8de3d84f213004b14b85fd4b3748db17` | [EasyOCR craft_mlt_25k.zip](https://github.com/JaidedAI/EasyOCR/releases/download/pre-v1.1.6/craft_mlt_25k.zip) | File not found. No path or hash; match unverified. |

The previous Ubuntu WSL inventory likewise found no candidate. If a verified directory containing all three files is later supplied, the native Windows API can read it in place through `BANKWISE_OCR_MODEL_DIR`. Ubuntu would use the corresponding accessible Linux path, such as `/mnt/c/…` for a Windows C: path. Point `EASYOCR_MODULE_PATH` at the private run directory before importing EasyOCR so its separate `user_network` directory stays out of existing caches. Keep `BANKWISE_OCR_BACKEND=easyocr`, `BANKWISE_OCR_USE_GPU=0` and `BANKWISE_RAG_MODE=lexical` for Plan A. No candidate directory was verified, so this inventory does not lift the startup gate. [API OCR configuration](../../src/bankwise/api/config.py) · [OCR model path wiring](../../src/id_ocr/engine.py)

No files other than this report were changed. No download, copy, package installation, launch, Docker change, database operation or staging change was made.

### Plan A follow-up

**BLOCKED on the default OCR weights.** A read-only Ubuntu WSL inventory checked the documented BankWise data/config locations, the EasyOCR and pinned E5 cache paths, two BankWise checkout model paths, and the runtime mount paths `/models`, `/rag-models`, and `/llm-models`. None existed in that inventory. No expected EasyOCR weight, BankWise OCR configuration, E5 weight, Qwen GGUF, or `llama-server` command was found. The checkout's OCR configuration and manifest are available. The required default model files are `arabic.pth`, `english_g2.pth` and `craft_mlt_25k.pth`. Verify their sizes and SHA-256 values against the manifest before requesting startup approval. [Pinned model manifest](../../configs/team_models.json)

The API lifespan constructs the configured OCR adapter before marking the app initialized. The default adapter disables model downloads and warms the readers during startup. A warm-up failure aborts the lifespan. `/health/ready` requires both a ready database and a successfully initialized app. The only supported OCR backend values are `easyocr` and `paddle`. CPU selection and CPU fallback control the device. Neither disables OCR. The `processor_factory` argument injects a processor for tests. There is no supported OCR-disabled product configuration. [API startup](../../src/bankwise/api/main.py) · [OCR settings](../../src/bankwise/api/config.py) · [OCR adapter](../../src/bankwise/integration/id_ocr_adapter.py) · [Readiness route](../../src/bankwise/api/routers/health.py)

OCR is called for official identity-document extraction/verification and onboarding image submission. Login, OTP, transfers and the financial read paths do not call the OCR engine for their normal operations, but they share the API lifespan and are unavailable if that lifespan fails. Existing source tests inject a processor to verify readiness and shutdown, and verify that processor construction failure aborts startup with sanitized errors. The opt-in real-OCR suite tests the pipeline with weights. These are test seams and coverage, with no product OCR-disabled mode to exercise. No tests were executed in this review. [API tests](../../tests/integration/backend/test_api.py) · [Identity routes](../../src/bankwise/api/routers/identity.py) · [Onboarding routes](../../src/bankwise/api/routers/onboarding.py) · [Real OCR tests](../../tests/integration/test_real_ocr_pipeline.py)

Once verified OCR files are available and launch is separately approved, use the OCR-only hash check and **lexical** launch commands from [Plan A](BANKWISE_LOCAL_MODEL_READINESS.md#plan-a--real-api-and-dashboard-without-an-llm). Skip the full model bundle check, port 8081 check and llama startup in the general sequence below. Use a fresh, uniquely named PostgreSQL instance from the existing approved immutable image, with no pull, tmpfs, synthetic credentials and a dynamically assigned loopback port. The earlier pytest run proves that the image and migrations worked in a disposable environment. Its DB was cleaned up and is unavailable for reuse. No database is needed to review this plan. At execution time verify the new container's identity and mounts, apply only the checked-in Alembic chain to its freshly initialized catalog, and check actual revision `0012_transaction_references` before seeding. The supplied PowerShell plan checks the bound address, database readiness and revision. [Existing fixture and migration flow](../../tests/integration/backend/conftest.py) · [FA-03 live evidence](FA-03_LIVE_POSTGRESQL_ACCEPTANCE.md)

For future manual checks after launch, sign in with the synthetic user and development OTP. Use the same inclusive start, exclusive end and owned-account scope throughout. Check FA-01 `GET /api/v1/assistant/spending` against FA-02 `GET /api/v1/assistant/spending/movements` and FA-03 `GET /api/v1/assistant/spending/insights` using an authenticated session, with no token printed. Confirm equivalent EGP totals in the dashboards, including zero versus unavailable. In chat use `How much did I spend from YYYY-MM-DD to YYYY-MM-DD?` and `كم صرفت من YYYY-MM-DD إلى YYYY-MM-DD؟`, using a period covering the synthetic seed entries. Compare the chat outflow and evidence with FA-03. A recurrence or budget question without sufficient verified evidence should abstain. The legacy free-form supervisor is outside lexical acceptance.

This follow-up ran only read-only inspection commands. It started no BankWise service, provisioned no Docker resources, and made no database connection. No code or existing release-candidate resource was changed.

### Existing launch documentation

The README and team runbook document `python scripts/team.py start`, then Streamlit at `http://127.0.0.1:8501/`. The launcher verifies or downloads model assets, writes or updates `.team.env`, builds images and starts the fixed-name `bankwise-team` project. The team stack contains PostgreSQL, a one-shot snapshot initializer, one FastAPI worker with a supervised local llama.cpp subprocess, and Streamlit. The snapshot includes existing account data and supplied identity material. Do not use this launcher or the snapshot for this run. [README](../../README.md) · [Team runbook](../team_setup.md) · [Team Compose](../../compose.team.yaml) · [Team entry point](../../distribution/windows-snapshot/serve.py)

Root `compose.yaml` builds the API and starts PostgreSQL, publishes API port 8000 and uses named data/output volumes. It defaults to production with demo banking disabled and does not include the UI or a migration service. The separate UI runbook documents native loopback Streamlit and a server-side `BANKWISE_API_URL`. The older local helpers use fixed resource names. The isolated plan below combines the native source entry points with a dedicated PostgreSQL container. Neither root Compose file declares a separate application worker service or reverse proxy. The API's retention task runs inside its one worker. [Root Compose](../../compose.yaml) · [API runbook](../local_api.md) · [Streamlit runbook](../streamlit.md)

## Read-only preflight

| Check | Observed |
|---|---|
| Docker engine | `desktop-linux`, local Docker Desktop Linux named pipe |
| Inventory | 32 containers and 19 volumes listed. Local pgvector/pgvector:pg16 image ID starts `7b822b0aac60`. No local `postgres:16-alpine`, `bankwise-team:api` or `bankwise-team:ui` tag was listed. |
| Running BankWise services | Existing release-candidate project has healthy API, Nginx web/proxy, maintenance and PostgreSQL containers. Only Nginx publishes a host port, `127.0.0.1:18005` to container port 8080. The API and DB use container-network ports 8000 and 5432. Its release web/proxy and maintenance services are separate from the current checkout launch topology. No requests were sent to the release project. |
| Other listeners | Host port 5432 is occupied. No listeners were seen on candidate ports 18541/18542, or the checked ports 5433, 8000, 8080, 8081 and 8501. Recheck immediately before launch. |
| Environment | No root `.env` or `.team.env` was found. The team snapshot runtime file exists and was left unread. An inherited `BANKWISE_DATABASE_URL` is set and must be discarded in the dedicated shell. The other keys named by `.env.example` were unset in the inspected process. Values were not printed. |
| Database | The current local source and previous acceptance identify migration head `0012_transaction_references`. A new DB must be migrated and verified before the API starts. No existing database migration state was queried. |

Reuse only the already installed Python environments and the verified local PostgreSQL image. Do not reuse running services, existing container names, volumes, credentials, the restored snapshot, or the older disposable DBs. Current FA-03/FA-04 results establish the synthetic baseline and do not establish acceptance of the release-candidate image. [FA-03/FA-04 final acceptance](FA-03_FA-04_FINAL_ACCEPTANCE.md)

## Proposed PowerShell sequence after review

Use a new PowerShell session. Start with the gates below. If verified models are absent, stop at verification and obtain the local artifact location or separate approval to acquire them. The native product run needs the OCR weights even before an OCR test. Use locally verified artifacts with no model or package download during startup.

```powershell
$repo = (Resolve-Path 'E:\AI\Depi_5_agentic ai\pro\bankwise\bankwise_new\BankWise').Path
$api = Join-Path $env:TEMP 'BankWise-FA02-live-8ztrr6wz/venv/Scripts/python.exe'
$ui = Join-Path $env:TEMP 'BankWise-FA02-ui-9c86d2210b31457ebc1166fe2d2461d8/venv/Scripts/python.exe'
$models = Join-Path $repo 'models'
$image = 'sha256:7b822b0aac60967beb1ea5e576b8602c94c300a157d187f385ae3e0da199b90a'
$apiPort = 18541
$uiPort = 18542
$llamaPort = 8081
function Assert-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE)" } }

if ($env:DOCKER_HOST -or $env:DOCKER_CONTEXT) { throw 'Inherited Docker target override' }
if ((docker context show) -ne 'desktop-linux') { throw 'Unexpected Docker context' }
if ((docker context inspect desktop-linux --format '{{.Endpoints.docker.Host}}') -ne 'npipe:////./pipe/dockerDesktopLinuxEngine') { throw 'Unexpected Docker endpoint' }
$platform = docker --context desktop-linux version --format '{{.Server.Os}}/{{.Server.Arch}}'
Assert-Exit
if ($platform -ne 'linux/amd64') { throw 'Unexpected engine platform' }
$found = docker --context desktop-linux image inspect $image --format '{{.Id}} {{.Os}}/{{.Architecture}}'
Assert-Exit
if ($found -ne "$image linux/amd64") { throw 'Approved image missing or incompatible' }
$beforeContainers = @(docker --context desktop-linux ps -aq --no-trunc)
Assert-Exit
$beforeVolumes = @(docker --context desktop-linux volume ls -q)
Assert-Exit

foreach ($port in @($apiPort,$uiPort,$llamaPort)) {
    $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$port)
    $listener.ExclusiveAddressUse = $true
    try { $listener.Start() } finally { $listener.Stop() }
}
& $api -I -B -m pip check
Assert-Exit
& $ui -I -B -m pip check
Assert-Exit
& $api -B (Join-Path $repo 'scripts/team_models.py') verify --models $models
Assert-Exit
$llama = (Get-Command llama-server -CommandType Application -ErrorAction Stop).Source
```

After the gates pass, create a separate private runtime directory and remove inherited BankWise, PostgreSQL and Python path overrides in this shell. The directory isolates the audit chain and secure request outputs from existing runs. Generate new JWT, PII HMAC, audit HMAC, review and database credentials. Mock OTP requires development mode and unset SMS URL/key. Semantic inference uses only a local model, and the source OCR adapter disables automatic downloads.

```powershell
$sessionName = 'bankwise-e2e-' + [guid]::NewGuid().ToString('N').Substring(0,12)
$run = (New-Item -ItemType Directory -Path (Join-Path $env:LOCALAPPDATA $sessionName)).FullName
Get-ChildItem Env: | Where-Object Name -match '^(BANKWISE_|POSTGRES_|PG[A-Z]+$|PYTHONPATH$)' |
    ForEach-Object { Remove-Item -LiteralPath "Env:$($_.Name)" }
$env:PYTHONPATH = Join-Path $repo 'src'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:BANKWISE_CONFIG_DIR = Join-Path $repo 'configs'
$env:BANKWISE_ENV = 'development'
$env:BANKWISE_BANKING_MODE = 'demo'
$env:BANKWISE_DATABASE_SCHEMA = 'public'
$env:BANKWISE_OCR_MODEL_DIR = Join-Path $models 'ocr'
$env:BANKWISE_OCR_BACKEND = 'easyocr'
$env:BANKWISE_OCR_USE_GPU = '0'
$env:BANKWISE_RAG_MODE = 'semantic'
$env:BANKWISE_RAG_MODEL_DIR = Join-Path $models 'rag'
$env:BANKWISE_LLAMA_URL = "http://127.0.0.1:$llamaPort"
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
foreach ($key in @('BANKWISE_JWT_SECRET','BANKWISE_PII_HMAC_KEY','BANKWISE_AUDIT_HMAC_KEY','POSTGRES_PASSWORD')) {
    $secret = & $api -I -B -c "import secrets; print(secrets.token_hex(32))"
    Assert-Exit
    if ($secret -notmatch '^[0-9a-f]{64}$') { throw 'Secret generation failed' }
    [Environment]::SetEnvironmentVariable($key,$secret,'Process')
}
$env:BANKWISE_REVIEW_KEY = & $api -I -B -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
Assert-Exit
$dbId = docker --context desktop-linux run --pull=never --detach --name $sessionName `
    --label "bankwise.manual-e2e=$sessionName" --tmpfs /var/lib/postgresql/data `
    -p '127.0.0.1::5432' -e POSTGRES_PASSWORD -e POSTGRES_USER=bankwise_e2e `
    -e POSTGRES_DB=bankwise_e2e $image
Assert-Exit
if ($dbId -notmatch '^[0-9a-f]{64}$' -or $dbId -in $beforeContainers) { throw 'Unexpected container identity' }
$mounts = docker --context desktop-linux inspect $dbId --format '{{json .Mounts}}'
Assert-Exit
if (@(($mounts | ConvertFrom-Json) | Where-Object Type -ne 'tmpfs').Count) { throw 'Unexpected mount' }
$tmpfs = docker --context desktop-linux inspect $dbId --format '{{json .HostConfig.Tmpfs}}'
Assert-Exit
if (-not ($tmpfs | ConvertFrom-Json).PSObject.Properties['/var/lib/postgresql/data']) { throw 'Missing DB tmpfs' }
$binding = @(docker --context desktop-linux port $dbId 5432/tcp)
Assert-Exit
if ($binding.Count -ne 1 -or $binding[0] -notmatch '^127\.0\.0\.1:(\d+)$') { throw 'Unsafe DB binding' }
$dbPort = [int]$Matches[1]
$ready = $false
for ($i=0; $i -lt 60; $i++) {
    docker --context desktop-linux exec $dbId pg_isready -h 127.0.0.1 -U bankwise_e2e -d bankwise_e2e | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Milliseconds 500
}
if (-not $ready) { throw 'Disposable PostgreSQL failed readiness' }
$env:BANKWISE_DATABASE_URL = "postgresql+psycopg://bankwise_e2e:$($env:POSTGRES_PASSWORD)@127.0.0.1:$dbPort/bankwise_e2e"
Remove-Item Env:POSTGRES_PASSWORD
Push-Location $run
try {
    & $api -B -m alembic -c (Join-Path $repo 'alembic.ini') upgrade head
    Assert-Exit
    $head = docker --context desktop-linux exec $dbId psql -X -Atq -v ON_ERROR_STOP=1 -U bankwise_e2e -d bankwise_e2e -c 'SELECT version_num FROM public.alembic_version'
    Assert-Exit
    if ($head -ne '0012_transaction_references') { throw 'Unexpected installed migration revision' }
    foreach ($customer in @(@('e2e_alice','+12025550101'),@('e2e_bob','+12025550102'))) {
        & $api -B -m bankwise.database.cli create-user --username $customer[0] --roles customer
        Assert-Exit
        & $api -B -m bankwise.database.cli set-phone --username $customer[0] --phone $customer[1]
        Assert-Exit
        & $api -B -m bankwise.database.cli seed-demo --username $customer[0] --balance 1000.00 --verified
        Assert-Exit
    }
} finally { Pop-Location }
```

Enter fresh synthetic passwords at the hidden prompts. Use the development OTP inbox from the login screen. This plan seeds synthetic funding and permits manually testing transfers between the two synthetic users only. A full policy retrieval test needs the checked-in knowledge import into the fresh DB, with the API stopped, after checking the CLI's source and model settings. Berka needs separately scoped synthetic CZK rows and a grant to exercise data-bearing views. Never restore the shared snapshot to populate it. Those optional fixture steps are outside the startup commands above.

```powershell
function Wait-LocalReady($url, $process, $seconds) {
    for ($i=0; $i -lt $seconds; $i++) {
        if ($process.HasExited) { throw "Process exited before readiness on $url" }
        try {
            if ((Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 2 -ErrorAction Stop).StatusCode -eq 200) { return }
        } catch { }
        Start-Sleep -Seconds 1
    }
    throw "Readiness timeout on $url"
}
$model = Join-Path $models 'llm/Qwen3.5-4B-Q4_K_M.gguf'
$llamaProc = Start-Process -FilePath $llama -ArgumentList @('-m',('"' + $model + '"'),'--host','127.0.0.1','--port',$llamaPort,'--alias','bankwise-qwen3.5-4b-q4','-c','8192','-np','1','-ngl','0','--reasoning','off','--jinja','--no-webui','--log-disable') -WorkingDirectory $run -WindowStyle Hidden -PassThru
Wait-LocalReady "http://127.0.0.1:$llamaPort/health" $llamaProc 180
$apiProc = Start-Process -FilePath $api -ArgumentList @('-B','-m','uvicorn','bankwise.api.main:create_app','--factory','--host','127.0.0.1','--port',$apiPort,'--workers','1','--no-proxy-headers','--no-access-log') -WorkingDirectory $run -WindowStyle Hidden -PassThru
Wait-LocalReady "http://127.0.0.1:$apiPort/health/ready" $apiProc 180
Remove-Item Env:BANKWISE_DATABASE_URL,Env:BANKWISE_JWT_SECRET,Env:BANKWISE_AUDIT_HMAC_KEY,Env:BANKWISE_PII_HMAC_KEY,Env:BANKWISE_REVIEW_KEY
$env:BANKWISE_API_URL = "http://127.0.0.1:$apiPort"
$uiFile = Join-Path $repo 'ui/app.py'
$uiProc = Start-Process -FilePath $ui -ArgumentList @('-B','-m','streamlit','run',('"' + $uiFile + '"'),'--server.address=127.0.0.1',"--server.port=$uiPort",'--server.headless=true','--browser.gatherUsageStats=false') -WorkingDirectory $run -WindowStyle Hidden -PassThru
Wait-LocalReady "http://127.0.0.1:$uiPort/_stcore/health" $uiProc 60
Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$uiPort/" | Select-Object StatusCode
```

Open `http://127.0.0.1:18542/` manually. Check the login screen and browser WebSocket session, sign in as a synthetic customer, then verify overview, cash movements, insights and advisory chat against the same period. HTTP 200 alone does not verify the interactive UI.

## Controlled stop

Run from the same dedicated PowerShell session. Stop these exact process objects, then verify the container ID, name and label before stopping it. Do not remove any container or volume. The disposable database uses tmpfs and loses its data on stop. Keep private logs or screenshots only as required by the acceptance review.

```powershell
foreach ($process in @($uiProc,$apiProc,$llamaProc)) {
    if ($null -ne $process -and -not $process.HasExited) {
        Stop-Process -InputObject $process
        $process.WaitForExit()
    }
}
if ($dbId) {
    $identity = @(docker --context desktop-linux ps -a --no-trunc --filter "id=$dbId" --filter "label=bankwise.manual-e2e=$sessionName" --format '{{.ID}}|{{.Names}}')
    Assert-Exit
    if ($identity.Count -ne 1 -or $identity[0] -ne "$dbId|$sessionName" -or $dbId -in $beforeContainers) {
        throw 'Refusing to stop an unverified container'
    }
    docker --context desktop-linux stop $dbId
    Assert-Exit
}
$afterContainers = @(docker --context desktop-linux ps -aq --no-trunc)
Assert-Exit
$afterVolumes = @(docker --context desktop-linux volume ls -q)
Assert-Exit
if (@($beforeContainers | Where-Object { $_ -notin $afterContainers }).Count -or
    @($beforeVolumes | Where-Object { $_ -notin $afterVolumes }).Count) {
    throw 'Existing Docker inventory differs'
}
```

Nothing in this sequence was executed during readiness review. Git staging remained empty.
