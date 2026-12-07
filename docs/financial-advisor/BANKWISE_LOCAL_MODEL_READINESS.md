# BankWise local model readiness

**Readiness — blocked on local assets.** The source supports a real LLM-disabled startup through lexical mode. That path still requires EasyOCR weights and a separately approved, freshly migrated synthetic database. The Qwen-enabled path also requires the pinned GGUF, E5 files and llama.cpp runtime. The inventory did not locate these artifacts in the checked paths. No application, inference server or database was started or contacted.

## Versions, files and resources

| Component | Pinned artifact and expected path |
|---|---|
| Qwen | `ggml-org/Qwen3.5-4B-GGUF` at revision `8d43d974efc48399cb58957ad49c8b26bf5a109c`. GGUF with Q4_K_M quantization, file `models/llm/Qwen3.5-4B-Q4_K_M.gguf` for the source checkout or `/llm-models/Qwen3.5-4B-Q4_K_M.gguf` in the team container. Size 3,032,091,584 bytes. SHA-256 `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14`. The standalone Linux guide also documents `~/.local/share/bankwise/models/`. |
| Inference runtime | llama.cpp **b12359** Ubuntu x64 CPU archive `llama-b12359-bin-ubuntu-x64.tar.gz`, 23,311,084 bytes, SHA-256 `0bc1f091e8916102b6d8f2cf944233a620e90a0f856c72d0ce41150c65c2e72e`. The executable is `llama-server` with its companion libraries from the same archive. Team path `/opt/llama/llama-server`. Standalone Linux directory `~/.local/share/bankwise/llama-b12359/llama-b12359/`. The manifest pins a Linux artifact. A native Windows executable would need its own approved provenance. |
| Semantic encoder | `intfloat/multilingual-e5-small` at revision `614241f622f53c4eeff9890bdc4f31cfecc418b3`. Under `models/rag/`, use `manifest.json` and `embedding/{config.json,model.safetensors,modules.json,sentencepiece.bpe.model,sentence_bert_config.json,special_tokens_map.json,tokenizer.json,tokenizer_config.json,1_Pooling/config.json}`. |
| Default OCR | EasyOCR with CRAFT detector and Arabic/English recognition. `models/ocr/{craft_mlt_25k.pth,arabic.pth,english_g2.pth}` must match the team manifest. This is independent of Qwen. Experimental Paddle/YOLO/CRNN files in the repository are not a verified substitute for the default pipeline. |

The shipped CPU profile uses an 8,192-token context, one slot, four inference/batch threads, no GPU offload and a 1 GiB prompt-cache limit. **Dedicated VRAM required for this profile is 0.** The weight file is about 2.82 GiB, excluding context, runtime, and caches. No standalone minimum RAM or measured peak for either plan is specified in this checkout. The README recommends **24 GB RAM** for the full team stack, says 16 GB may work with other applications closed, and documents around 20 GB free disk for the initial full bundle. The lexical path avoids Qwen and E5 memory while retaining OCR, Python, PostgreSQL and the UI. [Model manifest](../../configs/team_models.json) · [Runtime manifest](../../configs/local_llm_manifest.json) · [Local Qwen guide](../local_llm.md) · [README](../../README.md)

Inventory was restricted to the checkout, neighboring BankWise paths, the documented BankWise home model locations, and the specific EasyOCR and Hugging Face cache locations. The model-seed directory contains experimental weights and the RAG manifest, but the required default weights and pinned runtime were not found. No `llama-server` command or host process was found. A read-only WSL registration query confirmed Ubuntu and Docker Desktop distributions. It did not start or inspect the Ubuntu filesystem. An approved local artifact path within Ubuntu can be verified later. Only configuration key names and presence were checked. The inherited database URL is set and must be cleared before future startup. OCR/RAG path and llama URL overrides were unset. [Example configuration](../../.env.example) · [Prior startup plan](BANKWISE_E2E_STARTUP_READINESS.md)

## Component dependencies

| Component | Behavior in lexical mode |
|---|---|
| FastAPI | Starts without Qwen, provided the database and real OCR startup checks pass. The app initializes OCR with downloads disabled and warms it during startup. |
| FA-01 and FA-02 | Work without Qwen. Authenticated owner-scoped requests call deterministic ledger aggregation and movement classification. |
| FA-03 Financial Insights API | Works without Qwen. Uses the same owner-scoped deterministic financial service. |
| Streamlit | Runs independently of Qwen; customer functionality requires the API. Overview uses the explicit statement tool. The cash-movement and financial insights dashboards call the direct read APIs. |
| FA-04 LangGraph advisor | Recognized Arabic and English advisory intents and explicit advisory tools use the deterministic read branch before the legacy language supervisor. Clarification and evidence rendering also work without Qwen. |
| Legacy free-form chat and semantic RAG | Free-form requests that fall through to the legacy planner report the language supervisor unavailable in lexical mode. Explicit tools and the existing lexical retrieval path remain. Semantic retrieval with the approved model needs E5 and a running Qwen server. |

In semantic mode with `BANKWISE_LLAMA_URL` set, API startup checks `/v1/models` for the exact alias `bankwise-qwen3.5-4b-q4`; load the inference server first. Later calls use `/v1/chat/completions`. Unsetting the URL in **semantic** mode would load the historical Qwen2.5 weights, so Plan A explicitly sets **lexical** mode. No model substitution or mock inference is planned. [API startup](../../src/bankwise/api/main.py) · [OCR adapter](../../src/bankwise/integration/id_ocr_adapter.py) · [Semantic runtime](../../src/bankwise/rag/semantic.py) · [Advisor dispatch](../../src/bankwise/agents/workflow.py)

## Plan A — real API and dashboard without an LLM

After separate startup approval, use the [isolated startup plan](BANKWISE_E2E_STARTUP_READINESS.md) for Docker identity and inventory gates, private runtime directory, fresh synthetic credentials and DB, migrations, seed users, and exact process-scoped shutdown. In its model preflight, replace full bundle verification and the llama executable requirement with the OCR-only check below. Check loopback API/UI ports **18541/18542** only; the database still gets a dynamically assigned loopback port. This plan has no inference port or reserved GPU memory.

```powershell
# In the dedicated PowerShell session with $repo and $models from the startup plan.
$pinned = Get-Content (Join-Path $repo 'configs/team_models.json') -Raw | ConvertFrom-Json
foreach ($file in $pinned.files | Where-Object path -like 'ocr/*') {
    $path = Join-Path $models $file.path
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Missing $($file.path)" }
    if ((Get-Item -LiteralPath $path).Length -ne $file.bytes -or
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $file.sha256) {
        throw "Integrity check failed for $($file.path)"
    }
}
# Apply after process environment setup, before starting the API.
Remove-Item Env:BANKWISE_LLAMA_URL,Env:BANKWISE_RAG_MODEL_DIR -ErrorAction SilentlyContinue
$env:BANKWISE_RAG_MODE = 'lexical'
$env:BANKWISE_OCR_BACKEND = 'easyocr'
$env:BANKWISE_OCR_MODEL_DIR = Join-Path $models 'ocr'
$env:BANKWISE_OCR_USE_GPU = '0'
# Use the private DB URL and BANKWISE_ENV=development, BANKWISE_BANKING_MODE=demo,
# JWT/PII/audit/review secrets, config path and private working directory from the startup plan.
$apiProc = Start-Process -FilePath $api -ArgumentList @('-B','-m','uvicorn','bankwise.api.main:create_app','--factory','--host','127.0.0.1','--port',18541,'--workers','1','--no-proxy-headers','--no-access-log') -WorkingDirectory $run -WindowStyle Hidden -PassThru
Wait-LocalReady 'http://127.0.0.1:18541/health/ready' $apiProc 180
Remove-Item Env:BANKWISE_DATABASE_URL,Env:BANKWISE_JWT_SECRET,Env:BANKWISE_AUDIT_HMAC_KEY,Env:BANKWISE_PII_HMAC_KEY,Env:BANKWISE_REVIEW_KEY
$env:BANKWISE_API_URL = 'http://127.0.0.1:18541'
$uiFile = Join-Path $repo 'ui/app.py'
$uiProc = Start-Process -FilePath $ui -ArgumentList @('-B','-m','streamlit','run',('"' + $uiFile + '"'),'--server.address=127.0.0.1','--server.port=18542','--server.headless=true','--browser.gatherUsageStats=false') -WorkingDirectory $run -WindowStyle Hidden -PassThru
Wait-LocalReady 'http://127.0.0.1:18542/_stcore/health' $uiProc 60
```

Open `http://127.0.0.1:18542/`, verify synthetic login and compare FA-02, FA-03 and a recognized FA-04 question using the same dates. Set `$llamaProc = $null` and use the startup plan's scoped stop block to stop the two recorded process objects and the verified synthetic-container ID only. No Compose project is required.

## Plan B — prepare and start the exact local Qwen runtime separately

Wait for approval and local paths to the model, the pinned archive and its trusted extracted runtime. Verify GGUF and archive bytes and SHA-256 on disk against the runtime manifest before starting Ubuntu or any server. This plan uses the registered Ubuntu distro and does not use or modify the Docker Desktop distro. If provenance of the extracted binary or its supporting libraries cannot be established, stop for review. This runbook does not install or extract the runtime.

```powershell
# $gguf and $archive are operator-supplied paths to approved existing local files.
$pin = Get-Content (Join-Path $repo 'configs/local_llm_manifest.json') -Raw | ConvertFrom-Json
if ((Get-Item -LiteralPath $gguf).Length -ne $pin.bytes -or
    (Get-FileHash -LiteralPath $gguf -Algorithm SHA256).Hash -ne $pin.sha256) { throw 'GGUF verification failed' }
if ((Get-Item -LiteralPath $archive).Length -ne $pin.runtime_archive_bytes -or
    (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $pin.runtime_archive_sha256) { throw 'Runtime archive verification failed' }
# Run this later in a dedicated foreground PowerShell terminal.
# $wslRuntime is the approved absolute Ubuntu directory holding llama-server and its libraries.
$wslModel = (wsl.exe -d Ubuntu --exec wslpath -a $gguf).Trim()
if ($LASTEXITCODE -ne 0 -or -not $wslModel.StartsWith('/')) { throw 'Model path conversion failed' }
wsl.exe -d Ubuntu --exec test -x "$wslRuntime/llama-server"
if ($LASTEXITCODE -ne 0) { throw 'Pinned llama-server missing or not executable' }
wsl.exe -d Ubuntu --exec env "LD_LIBRARY_PATH=$wslRuntime" "$wslRuntime/llama-server" `
    -m $wslModel --host 127.0.0.1 --port 8081 --alias bankwise-qwen3.5-4b-q4 `
    -c 8192 -np 1 -t 4 -tb 4 -ngl 0 --cache-ram 1024 --reasoning off --jinja --no-webui --log-disable
```

Before launch, check port 8081 in Windows and Ubuntu. After launch, verify from Windows, where the native API would run. If Windows cannot reach Ubuntu on `127.0.0.1`, stop at that networking gate. The API only accepts explicit loopback HTTP for llama.cpp. No public or broad bind is needed.

```powershell
# Before the foreground server command, after startup approval:
$probe = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,8081)
$probe.ExclusiveAddressUse = $true
try { $probe.Start() } finally { $probe.Stop() }
$ubuntuListener = wsl.exe -d Ubuntu --exec ss -H -ltn 'sport = :8081'
if ($LASTEXITCODE -ne 0 -or $ubuntuListener) { throw 'Ubuntu port 8081 preflight failed' }
# After the foreground server command, from the separate API terminal:
Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8081/health' | Select-Object StatusCode
$runningModels = Invoke-RestMethod 'http://127.0.0.1:8081/v1/models'
if ('bankwise-qwen3.5-4b-q4' -notin $runningModels.data.id) { throw 'Pinned model alias unavailable' }
# Only before an approved native API launch, after E5 and OCR verification:
$env:BANKWISE_RAG_MODE = 'semantic'
$env:BANKWISE_RAG_MODEL_DIR = Join-Path $models 'rag'
$env:BANKWISE_LLAMA_URL = 'http://127.0.0.1:8081'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
```

Verify the OCR and E5 files using the Plan A hash loop with `Where-Object { $_.path -like 'ocr/*' -or $_.path -like 'rag/*' }`. Use the API and UI process launch and health commands from Plan A, keeping the semantic settings above in place. Skip the native `Start-Process` llama block in the previous startup plan because the pinned server runs separately in Ubuntu. For shutdown, stop the UI/API and exact synthetic DB as in Plan A, then press Ctrl+C in the dedicated foreground inference terminal and confirm its loopback health port is released. Leave all other WSL processes and the release candidate untouched.

No model downloads, image pulls, installations, Docker provisioning, or database connections occurred during this review. Only this report was added and staging remained empty.
