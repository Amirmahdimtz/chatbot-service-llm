# chatbot-service-llm — Installation, Usage and Evaluation Guide

**Language:** English | [فارسی](README.fa.md)

A Persian-focused chatbot service built with FastAPI, fully local models, retrieval-augmented generation (RAG), and an internal agent. This guide is intended for evaluators who want to install the project from scratch on Windows 11, ingest knowledge, exercise the API, and evaluate every supported scenario.

> **Handoff scope:** Limited user acceptance testing (UAT) using entirely synthetic data on a local machine. This release is not production-ready. The development token grants Public access only. Positive tests of the six Internal scenarios use a controlled test harness, not an authentication bypass in Swagger. Stage 10 (organizational integration and deployment policies) has not started.

## 1. Features and architecture

| Feature | Behavior |
|---|---|
| Chat | Persian conversations, SSE responses, persistent history and context |
| Knowledge | Registration, upload, text/table extraction and OCR, versioning, replacement, retry, reindexing and permission-controlled publication |
| RAG | Dense and sparse retrieval, RRF, reranking and citations with ownership and scope enforcement |
| Agent | Restricted internal tools, knowledge search and listing authorized documents |
| Religious QA | Verified FAQ, RAG, or a pending request when evidence is insufficient |
| HR | Personnel-to-position matching, talent discovery and transfer recommendations |
| Research | Retrieval of previous experiences and proposed solutions |
| Development | Growth plans, skill gaps and progress tracking |
| Task Allocation | Proposed assignments, dependencies and capacity conflicts |
| Feedback | Positive and negative feedback and incorrect-answer reports |

Architecture: Host → Application → Core → Infrastructure. FastAPI uses constructor dependency injection and controller discovery. PostgreSQL stores conversation history, metadata and scenario data; Qdrant stores vectors; the filesystem stores documents. Public and Internal audiences share one backend, with separate logical collections named knowledge_public and knowledge_internal. The agent is not a separate microservice. Sensitive HR and allocation outputs are recommendations, not operational changes to the organization.

~~~text
Client / Swagger
    -> FastAPI (Docker)
        -> PostgreSQL (Docker)
        -> Qdrant (Docker)
        -> Persistent storage
        -> llama.cpp on Windows:
           8080 LLM | 8081 Embedding | 8082 Reranker
~~~

## 2. Prerequisites and obtaining the source code

- Windows 11 x64, Git, Python 3.12 (CI covers 3.11 and 3.12), and Docker Desktop with WSL2 and Linux containers. Downloads: [Git](https://git-scm.com/download/win), [Python](https://www.python.org/downloads/windows/), [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/).
- The local test baseline was an Intel i7-6700 CPU with approximately 16 GB of RAM and no NVIDIA GPU. 16 GB does not guarantee that all three models can run simultaneously. Benchmark on more capable hardware for a smoother experience. Allow sufficient disk space for models, Docker images, Python and data, preferably on a drive with ample free space. Manage the Docker disk image through Docker Desktop's supported settings.
- Internet access is required for initial downloads, and repository access permission is required. Inference is local after dependencies and models have been obtained. Review model and tool redistribution licenses before organizational handoff.
- All commands use Windows PowerShell. If script execution policy blocks a script, use a trusted PowerShell session with temporary Process scope and RemoteSigned policy; do not disable system-wide policy. Stop if a Git, Docker or Python command fails.

~~~powershell
git --version
py -3.12 --version
wsl --status
docker info --format '{{.OSType}}'
docker compose version
Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory
~~~

Docker OSType should be linux. The example D: drive can be changed, but keep the final directory name chatbot-service-llm-uat for the preparation script. Use a dedicated clone and do not overwrite existing directories.

~~~powershell
git clone https://github.com/Amirmahdimtz/chatbot-service-llm.git D:\chatbot-service-llm-uat
Set-Location 'D:\chatbot-service-llm-uat'
git rev-parse HEAD
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
~~~

For an existing clone, proceed only with a clean working tree on the main branch:

~~~powershell
git status --short
git branch --show-current
# Only proceed if clean and on main:
git pull --ff-only origin main
~~~

## 3. Downloading local models and the runtime

Three models are required for the full Public workflow. Model files are not tracked in Git.

| Role | Model family | Download file/source | Validation status |
|---|---|---|---|
| LLM | Qwen3-1.7B | [Qwen3-1.7B-Q4_K_M.gguf](https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF/blob/daeb8e2d528a760970442092f6bf1e55c3b659eb/Qwen3-1.7B-Q4_K_M.gguf) | Actual development baseline; SHA256 matches the recorded Windows result and distributor file |
| Embedding | Qwen3-Embedding-0.6B | [Qwen3-Embedding-0.6B-Q8_0.gguf](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF/blob/d20cf9c16f82914a21dbd9c645f56895fb1d7750/Qwen3-Embedding-0.6B-Q8_0.gguf) | Tested model family, 1024-dimensional output; this file is suggested for an independent installation |
| Reranker | BGE-reranker-v2-m3 | [GGUF files (gpustack)](https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF/tree/main) | Tested model family; Q4_K_M is suggested for an independent installation and requires a compatibility probe |
| Optional LLM | Qwen3-4B-Instruct-2507 | [Original Qwen model](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), [Example Q4_K_M GGUF](https://huggingface.co/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF) | Benchmarked comparison candidate, not the CPU default; the example GGUF is not necessarily byte-identical to the tested file |

Embedding and reranker: existing reports establish the model families, but do not record the distributor, exact quantization or SHA256 of the previous local files. The links above therefore cannot be described as byte-identical copies of the tested artifacts. Record the exact selected files and their hashes, then rerun the seed/smoke checks and Persian evaluation. When changing the embedding model, do not mix incompatible vectors in an existing index; this is not an issue for a fresh installation. In the comparison, 4B achieved 16/18 complete factual passes versus 11/18 for 1.7B, but even its shortest general response exceeded the 120-second provider budget on the previous CPU. Start UAT with 1.7B.

### 3.1. llama.cpp

Download a Windows x64 CPU package compatible with your processor from the [official llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases). Extract the entire ZIP archive and keep the DLLs alongside llama-server.exe. The generative benchmark report records version 0.9.0-dev, build 12242 (3b4d6ab3f); select the equivalent build if available. If using another binary, check its version and supported flags; compatibility is not guaranteed. Suggested executable path: D:\models\llama.cpp\llama-server.exe.

~~~powershell
$Server = 'D:\models\llama.cpp\llama-server.exe'
& $Server --version
& $Server --help | Select-String 'reasoning|embedding|pooling|reranking|threads-batch|api-key'
~~~

### 3.2. Downloading GGUF files

Use the Download button on each model page or curl.exe. Store the files in D:\models. Do not overwrite existing or incomplete files without reviewing them.

~~~powershell
New-Item -ItemType Directory -Force 'D:\models' | Out-Null
$Llm = 'D:\models\Qwen3-1.7B-Q4_K_M.gguf'
$Embedding = 'D:\models\Qwen3-Embedding-0.6B-Q8_0.gguf'
if (-not (Test-Path $Llm)) {
    curl.exe --fail --location --retry 3 --output "$Llm.part" 'https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF/resolve/daeb8e2d528a760970442092f6bf1e55c3b659eb/Qwen3-1.7B-Q4_K_M.gguf'
    if ($LASTEXITCODE -ne 0) { throw 'LLM download failed' }
    Move-Item -LiteralPath "$Llm.part" -Destination $Llm
}
if ((Get-FileHash $Llm -Algorithm SHA256).Hash -ine 'd2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5') { throw 'LLM SHA256 mismatch' }
if (-not (Test-Path $Embedding)) {
    curl.exe --fail --location --retry 3 --output "$Embedding.part" 'https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF/resolve/d20cf9c16f82914a21dbd9c645f56895fb1d7750/Qwen3-Embedding-0.6B-Q8_0.gguf'
    if ($LASTEXITCODE -ne 0) { throw 'Embedding download failed' }
    Move-Item -LiteralPath "$Embedding.part" -Destination $Embedding
}
Get-FileHash $Embedding -Algorithm SHA256
~~~

Download the Q4_K_M file from the [reranker GGUF file list](https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF/tree/main) and supply its actual path during startup. Compare its SHA256 with the distributor's file page and record it. If the runtime cannot load it in reranking mode, locate a compatible version and repeat the probe; do not substitute a general embedding model for the reranker. The recorded SHA256 of the previously tested 4B file is 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597. The linked example GGUF has a different hash and is a comparison alternative only.

## 4. Preparing a private UAT environment

This procedure is for a fresh installation only. Do not rerun Prepare/Start against an existing stack.

~~~powershell
Set-Location 'D:\chatbot-service-llm-uat'
.\scripts\prepare-uat.ps1
~~~

The script prepares a private .env file, random credentials and available ports without deleting existing resources. Important settings:

| Setting | Value |
|---|---|
| Compose project | chatbot-uat |
| App | 127.0.0.1, first available port in 18030–18049 |
| PostgreSQL | 127.0.0.1, 15462–15481; database chatbot_stage9_uat |
| Qdrant | 127.0.0.1, 16363–16382 |
| Storage | ./storage |
| Container model URLs | http://host.docker.internal:8080 / 8081 / 8082 |
| CHATBOT_DEV_API_TOKEN | Public-only token, generated locally |
| CHATBOT_LLM_API_KEY | Separate generative-model API key |
| CHATBOT_EMBEDDING_API_KEY / CHATBOT_RERANKING_API_KEY | Optional; configure matching values for authenticated runtimes |

To reproduce the tested experimental evidence gate, add exactly one active CHATBOT_RAG_MIN_RERANK_SCORE=0 entry to this UAT's private .env only. The general default is null. A threshold of zero passed six out of six evidence-gate replays and one out of one Agent replay on the synthetic corpus with the tested reranker, but the score is not a calibrated probability and must be reevaluated for different quantizations. The defaults are 20 reranking candidates and 5 final hits; reducing the candidate budget to 5 or 3 is a separate experiment only.

To download from official PyPI, change CHATBOT_PIP_INDEX_URL in the private .env to https://pypi.org/simple/; the current template uses Runflare. Do not disable TLS verification. For APT issues, see [Stage 2](docs/stage-2-infrastructure.md).

## 5. Starting the three model runtimes and Docker

Open three separate PowerShell windows, each in the dedicated clone. Before startup, use Get-NetTCPConnection -State Listen to check ports 8080–8082 and their owning processes. Do not launch a second instance on an occupied port.

Try binding to 127.0.0.1 first. If Docker Desktop cannot reach the host runtime, use a restricted interface or 0.0.0.0 only after reviewing the firewall and limiting access to the Docker bridge. Never expose an unprotected runtime to the LAN or internet. The generative model uses an API key; empty embedding/reranker keys are acceptable only in an isolated environment. If configuring keys for those runtimes, read the corresponding LLAMA_API_KEY into their own PowerShell session. Do not include secrets in command-line arguments or logs.

**Window 1 — LLM (8080)**

~~~powershell
Set-Location 'D:\chatbot-service-llm-uat'
$Server = 'D:\models\llama.cpp\llama-server.exe'
$Model = 'D:\models\Qwen3-1.7B-Q4_K_M.gguf'
if (-not (Test-Path $Server) -or -not (Test-Path $Model)) { throw 'Missing runtime/model' }
$Line = Get-Content .env | Where-Object { $_ -match '^CHATBOT_LLM_API_KEY=' }
if (@($Line).Count -ne 1) { throw 'Invalid key entry' }
$env:LLAMA_API_KEY = ($Line -split '=', 2)[1]
if (-not $env:LLAMA_API_KEY) { throw 'Missing runtime key' }
Remove-Variable Line
& $Server -m $Model --host 127.0.0.1 --port 8080 --threads 4 --ctx-size 2048 --parallel 1 --n-gpu-layers 0 --reasoning off
~~~

**Window 2 — Embedding (8081)**

~~~powershell
Set-Location 'D:\chatbot-service-llm-uat'
$Server = 'D:\models\llama.cpp\llama-server.exe'
$Model = 'D:\models\Qwen3-Embedding-0.6B-Q8_0.gguf'
if (-not (Test-Path $Server) -or -not (Test-Path $Model)) { throw 'Missing runtime/model' }
$Line = Get-Content .env | Where-Object { $_ -match '^CHATBOT_EMBEDDING_API_KEY=' }
$env:LLAMA_API_KEY = ($Line -split '=', 2)[1]
Remove-Variable Line
& $Server -m $Model --host 127.0.0.1 --port 8081 --embedding --pooling last --threads 4 --ctx-size 2048 --parallel 1 --n-gpu-layers 0
~~~

**Window 3 — Reranker (8082)**

~~~powershell
Set-Location 'D:\chatbot-service-llm-uat'
$Server = 'D:\models\llama.cpp\llama-server.exe'
# Set the actual downloaded file path:
$Model = Read-Host 'Full path to BGE reranker GGUF'
if (-not (Test-Path $Server) -or -not (Test-Path -LiteralPath $Model -PathType Leaf)) { throw 'Missing runtime/model' }
$Line = Get-Content .env | Where-Object { $_ -match '^CHATBOT_RERANKING_API_KEY=' }
$env:LLAMA_API_KEY = ($Line -split '=', 2)[1]
Remove-Variable Line
& $Server -m $Model --host 127.0.0.1 --port 8082 --reranking --threads 4 --threads-batch 4 --ctx-size 2048 --parallel 1 --n-gpu-layers 0
~~~

**Window 4 — Health checks, model probes and backend startup**

~~~powershell
Set-Location 'D:\chatbot-service-llm-uat'
function Get-RuntimeHeaders([string]$Name) {
    $Line = Get-Content .env | Where-Object { $_ -match ('^' + $Name + '=') }
    if (@($Line).Count -ne 1) { throw 'Invalid runtime key entry' }
    $Key = ($Line -split '=', 2)[1]
    if ($Key) { return @{ Authorization = 'Bearer ' + $Key } }
    return @{}
}
$L = Get-RuntimeHeaders 'CHATBOT_LLM_API_KEY'
$E = Get-RuntimeHeaders 'CHATBOT_EMBEDDING_API_KEY'
$R = Get-RuntimeHeaders 'CHATBOT_RERANKING_API_KEY'
Invoke-RestMethod 'http://127.0.0.1:8080/health' -Headers $L
Invoke-RestMethod 'http://127.0.0.1:8081/health' -Headers $E
Invoke-RestMethod 'http://127.0.0.1:8082/health' -Headers $R
$EmbeddingResponse = Invoke-RestMethod 'http://127.0.0.1:8081/v1/embeddings' -Method Post -Headers $E -ContentType 'application/json' -Body '{"input":["synthetic sample"]}'
if ($EmbeddingResponse.data[0].embedding.Count -ne 1024) { throw 'Embedding dimension mismatch' }
$Rank = Invoke-RestMethod 'http://127.0.0.1:8082/v1/rerank' -Method Post -Headers $R -ContentType 'application/json' -Body '{"query":"leave policy","documents":["leave policy: two workdays","office furniture"],"top_n":2}'
$Rank.results | Select-Object index,relevance_score
Remove-Variable L,E,R,EmbeddingResponse,Rank
.\scripts\prepare-uat.ps1 -Start
~~~

The probes should return two valid reranking results and a 1024-dimensional embedding. Do not proceed if the contract differs or a runtime is unreachable. Prepare -Start is for fresh resources only: it builds the app, starts three healthy containers, upgrades Alembic and checks LLM connectivity. The expected migration revision at handoff is 20261208_05.

~~~powershell
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml ps
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml exec -T app python -m alembic -c src/infrastructure/alembic/alembic.ini current
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml exec -T app python -m src.infrastructure.scripts.check_infrastructure --llm
$AppPort = (Get-Content .env | Where-Object { $_ -match '^CHATBOT_APP_PORT=' }) -replace '^CHATBOT_APP_PORT=', ''
$Api = "http://127.0.0.1:$AppPort"
Invoke-RestMethod "$Api/api/v1/health"
~~~

If RAM is constrained, do not kill unrelated model processes. Knowledge seeding needs embedding and reranking; Prepare -Start also checks LLM connectivity, and live RAG/Agent calls need all three models. If resources are insufficient, use a more capable machine or run the controlled tests separately. Submit one request at a time.

## 6. Seeding synthetic data and running the initial checks

Use the Python virtual environment from this clone, or the developer's existing virtual environment when sharing the same machine. Run from the UAT checkout. Before seeding, the output of ps and the actual ports must match the saved dedicated profile and the ranges above. Ensure there are no unintended overrides from the private .env or process environment. Seed only the dedicated chatbot_stage9_uat database. The seed script requires an isolation marker and the dedicated database name.

~~~powershell
# For a fresh evaluator clone:
$Python = '.\.venv\Scripts\python.exe'
# On the developer machine, use instead:
# $Python = 'D:\chatbot-service-llm\.venv\Scripts\python.exe'
$ErrorActionPreference = 'Stop'
$Names = @('CHATBOT_STAGE9_ISOLATED','CHATBOT_STAGE9_TEST_DATABASE_URL','CHATBOT_DEV_API_TOKEN')
foreach ($Name in $Names) {
    if (Test-Path "Env:$Name") { throw "Unexpected override: $Name" }
}
$Config = (docker compose --project-name chatbot-uat --env-file .env -f compose.yaml config --format json | Out-String) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $Config.name -ne 'chatbot-uat' -or
    $Config.services.postgres.environment.POSTGRES_DB -ne 'chatbot_stage9_uat' -or
    $Config.services.postgres.ports[0].host_ip -ne '127.0.0.1' -or
    $Config.services.app.ports[0].host_ip -ne '127.0.0.1') {
    throw 'UAT configuration mismatch.'
}
$PgPort = [int]$Config.services.postgres.ports[0].published
$AppPort = [int]$Config.services.app.ports[0].published
if ($PgPort -lt 15462 -or $PgPort -gt 15481 -or
    $AppPort -lt 18030 -or $AppPort -gt 18049) {
    throw 'UAT port outside permitted range.'
}
$Api = "http://127.0.0.1:$AppPort"
$PgId = docker compose --project-name chatbot-uat --env-file .env -f compose.yaml ps -q postgres
if ($LASTEXITCODE -ne 0 -or -not $PgId) { throw 'UAT PostgreSQL is not running.' }
$AppId = docker compose --project-name chatbot-uat --env-file .env -f compose.yaml ps -q app
if ($LASTEXITCODE -ne 0 -or -not $AppId) { throw 'UAT app is not running.' }
foreach ($Id in @($PgId, $AppId)) {
    $Details = @(docker inspect $Id | ConvertFrom-Json)[0]
    if ($LASTEXITCODE -ne 0 -or $Details.Config.Labels.'com.docker.compose.project' -ne 'chatbot-uat') {
        throw 'Wrong running project.'
    }
}
$PgBinding = docker port $PgId 5432/tcp
if ($LASTEXITCODE -ne 0 -or $PgBinding -ne "127.0.0.1:$PgPort") { throw 'Wrong PostgreSQL binding.' }
$AppBinding = docker port $AppId 8000/tcp
if ($LASTEXITCODE -ne 0 -or $AppBinding -ne "127.0.0.1:$AppPort") { throw 'Wrong app binding.' }
$Password = $Config.services.postgres.environment.POSTGRES_PASSWORD
if ($Password -cnotmatch '^[A-Za-z0-9_-]{32,}$') { throw 'Invalid UAT database credential.' }
try {
    $env:CHATBOT_STAGE9_ISOLATED = '1'
    $env:CHATBOT_STAGE9_TEST_DATABASE_URL = "postgresql+asyncpg://chatbot:${Password}@127.0.0.1:${PgPort}/chatbot_stage9_uat"
    & $Python -m src.infrastructure.scripts.seed_stage9 --seed
    if ($LASTEXITCODE -ne 0) { throw 'Scenario seed failed.' }
    $env:CHATBOT_DEV_API_TOKEN = $Config.services.app.environment.CHATBOT_DEV_API_TOKEN
    $Report = 'benchmarks/results/uat-smoke-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.json'
    & $Python -m src.infrastructure.scripts.benchmark_stage5_fa --base-url $Api --mode smoke --run-id uat-demo-v1 --output $Report --confirm-write
    if ($LASTEXITCODE -ne 0) { throw 'Public document seed or retrieval failed.' }
}
finally {
    foreach ($Name in $Names) { Remove-Item "Env:$Name" -ErrorAction SilentlyContinue }
    Remove-Variable Password, Config, Details -ErrorAction SilentlyContinue
}
~~~

Expected: 17 scenario records (13 test cases) from the existing fixture, and three synthetic Public TXT documents with six queries. The seed reports created, unchanged and updated counts. Do not treat model errors or poor recall as semantic success. The smoke check is the existing harness, not a new full benchmark. Its report file is ignored by Git. Keep the same run ID when resuming to avoid duplicate documents; inspect failures before retrying. Seeded Public FAQs are entirely fictional educational examples, not real religious guidance.


## 7. Using the API and Swagger

In PowerShell, from the clone root:

~~~powershell
$AppPort = (Get-Content .env | Where-Object { $_ -match '^CHATBOT_APP_PORT=' }) -replace '^CHATBOT_APP_PORT=', ''
$Api = "http://127.0.0.1:$AppPort"
Start-Process "$Api/docs"
$Line = Get-Content .env | Where-Object { $_ -match '^CHATBOT_DEV_API_TOKEN=' }
$Token = ($Line -split '=', 2)[1]
Set-Clipboard -Value $Token
Remove-Variable Token,Line
~~~

In Swagger, click Authorize and paste only the token (without the Bearer prefix). Then run Set-Clipboard -Value '' to clear the clipboard. OpenAPI is available at $Api/openapi.json. The loopback URL is accessible only on the same machine. Swagger may display SSE after the response finishes; to observe live streaming, run the following script:

~~~powershell
.\scripts\test-chat-stream.ps1 -ApiUrl "$Api/api/v1/chat/stream"
~~~

### 7.1. Chat, conversation history, RAG and Agent

In Swagger, select POST /api/v1/chat/stream, then Try it out. Each JSON example below is a separate request. Persian prompt strings are intentionally preserved so the examples match the synthetic Persian fixtures and validation workflow.

~~~json
{"scenario":"general","message":"سلام، در یک جمله خودت را معرفی کن."}
~~~

~~~json
{"scenario":"knowledge_qa","message":"درخواست مرخصی آفتاب چند روز کاری قبل از شروع باید فرستاده شود؟"}
~~~

Expected result on the seeded corpus: "two working days" (دو روز کاری), with a matching citation. You can first submit the same Persian question to POST /api/v1/knowledge/search using the query field.

~~~json
{"scenario":"agent_qa","message":"دو سند متعلق به من را فهرست کن."}
~~~

~~~json
{"scenario":"agent_qa","message":"در اسناد موجود جستجو کن: درخواست مرخصی آفتاب چند روز کاری قبل از شروع باید فرستاده شود؟"}
~~~

The agent may emit tool_start/tool_result and sources events. Check the actual tool selection and answer, not just HTTP 200.

~~~json
{"scenario":"religious_qa","message":"روش ثبت پرسش آموزشی چیست؟"}
~~~

Expect verified_faq with source synthetic-manual-01. For an unrelated question, expect insufficient_evidence and a pending_id when evidence is absent. Check the pending request using GET /api/v1/scenario/pending/{pending_id}. If unrelated evidence is accepted or the answer is incorrect, record a semantic FAIL.

Conversation: POST /api/v1/conversation/ with {"title":"Synthetic UAT"} is optional; Chat creates a new conversation when conversation_id is omitted. Copy conversation_id from message_start and supply the actual value in a follow-up message. GET /api/v1/conversation/ lists conversations; GET /api/v1/conversation/{conversation_id} returns history and message statuses. Use limit and offset for pagination; limit=0 should return 422. Feedback is available only for completed assistant messages owned by the caller:

~~~json
{"message_id":"00000000-0000-0000-0000-000000000000","kind":"positive","comment":"Synthetic test"}
~~~

Replace the example UUID with the actual message_id from message_start or history. POST /api/v1/feedback/ should return 201; repeating the same feedback should return 409. Valid kind values are positive, negative and incorrect.

### 7.2. Knowledge ingestion in all seven supported formats

Use synthetic files only: text-based or scanned PDF, UTF-8 TXT, legacy DOC, DOCX, valid JSON, CSV with a header row and XLSX without malicious content. Parsers and Persian/English OCR are included in the Docker image. Current limits are 25 MiB, 300 pages and 100000 rows; OCR languages are fas+eng. Create a separate metadata record for each file using its actual source_type.

1. POST /api/v1/knowledge/:

~~~json
{"title":"Synthetic UAT manual","source_type":"txt","language":"fa","audience":"public"}
~~~

2. Save the id from the 201 response. status=registered means the document has not been indexed yet. Create a synthetic UTF-8 file (in PowerShell 5.1, enter the Persian text in a Unicode-capable console):

~~~powershell
$DemoFile = Join-Path $env:TEMP ('chatbot-demo-' + [guid]::NewGuid().ToString() + '.txt')
[IO.File]::WriteAllText($DemoFile, 'در نمونه ساختگی، دفتر بهار ساعت ۹ باز می‌شود.', [Text.UTF8Encoding]::new($false))
~~~

3. POST /api/v1/knowledge/{document_id}/upload using multipart field=file, selecting the file created above. Expect approved status, a checksum and a version. Use GET to check the document status. For other formats, change source_type to match the extension and select an actual synthetic file in that format; renaming a TXT file is not sufficient.

4. POST /api/v1/knowledge/search:

~~~json
{"query":"دفتر بهار در نمونه ساختگی چه ساعتی باز می‌شود؟"}
~~~

5. Submit the same question using knowledge_qa. The document_id, chunk_id, version and reference text should agree with the uploaded file.

6. Lifecycle: on your own synthetic document, use replace with a new file in the same format, then GET and search to verify the new version and content. Use reindex to rebuild that document's index. Use retry for a recoverable document after resolving the original failure. Publish requires a valid permission. The Public token cannot perform administrative publication or register Internal documents; record authorization denials or conflicts according to the actual state. Positive retry and authorized publication were NOT_RUN in the previous live UAT; do not claim a live PASS for them. The current controllers do not expose document or conversation deletion endpoints; do not delete vectors or SQL records manually. Keep synthetic uploads and records separate from the original benchmark corpus.

### 7.3. SSE contract

| Event | Description |
|---|---|
| message_start | request_id, message_id, conversation_id, scenario and route |
| delta | Generated text |
| sources | Citations with document/chunk identifiers, version and source location |
| tool_start / tool_result | Tool name, status and result count without raw confidential data |
| scenario_result | Structured scenario result or religious QA pending request |
| error | Controlled error with request_id |
| message_end | completed / failed / cancelled and response_type |

Valid response_type values include direct_generated, rag_generated, agent_generated, verified_faq and insufficient_evidence. HTTP 200 does not establish answer correctness; validate the terminal status, answer quality and sources independently. The message field is limited to 1000 characters.

## 8. Using all specialized scenarios

Every scenario is accessed through POST /api/v1/chat/stream. The JSON examples below match the actual DTO and fixture. Except for religious_qa, the six specialized paths require a trusted Internal identity and backend-enforced permissions. With the Public UAT token, these requests should return 403. Use the test harness in this section for positive demonstrations. Supplying an audience or tenant header, or constructing a token manually, does not grant authorization. Once trusted organizational integration is in place, the same JSON contracts can be called from Swagger or a client.

| Scenario | Request JSON (scenario_input) | Expected fixture result / permission |
|---|---|---|
| personnel_matching | {"position_id":"senior"} | alice, dana; exclude unsuitable candidates; hr:analyze |
| talent_discovery | {"employee_id":"bob"} | senior, expert, with skill gaps; hr:analyze |
| internal_transfers | {"employee_id":"alice"} | senior allowed, expert restricted; hr:analyze |
| research_advice | {"context_tags":["pipeline"],"include_knowledge":false} | case_pipeline with source; research:analyze |
| personal_development | {"employee_id":"bob","target_position_id":"senior","weeks":8} | Eight-week growth plan; development:analyze and valid HR or self permission |
| task_allocation | {"plan_id":"plan_valid"} | prepare before deploy; tasks:analyze |

All six also require chat:use_internal. Complete request body examples:

~~~json
{"message":"افراد مناسب موقعیت را پیشنهاد بده.","scenario":"personnel_matching","scenario_input":{"position_id":"senior"}}
~~~

~~~json
{"message":"موقعیت‌های مناسب را پیشنهاد بده.","scenario":"talent_discovery","scenario_input":{"employee_id":"bob"}}
~~~

~~~json
{"message":"امکان جابه‌جایی را بررسی کن.","scenario":"internal_transfers","scenario_input":{"employee_id":"alice"}}
~~~

~~~json
{"message":"راهکار پژوهشی پیشنهاد بده.","scenario":"research_advice","scenario_input":{"context_tags":["pipeline"],"include_knowledge":false}}
~~~

~~~json
{"message":"برنامه توسعه فردی بساز.","scenario":"personal_development","scenario_input":{"employee_id":"bob","target_position_id":"senior","weeks":8}}
~~~

~~~json
{"message":"وظایف برنامه را تخصیص بده.","scenario":"task_allocation","scenario_input":{"plan_id":"plan_valid"}}
~~~

Negative fixtures plan_cycle and plan_capacity exercise conflict detection. Research with include_knowledge=true uses authorized RAG only with knowledge:read_internal. Inspect scenario_result events and scenario_payload in conversation history.

**Positive tests of all seven scenarios using synthetic data:**

~~~powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pytest -v tests/test_stage9_scenarios.py tests/test_stage8_api.py tests/test_stage8_unit.py
~~~

The test harness uses temporary SQLite, TestClient and a simulated trusted identity at the test boundary. LLM/RAG behavior is controlled in the oracle tests; this does not establish live Internal execution. The complete fixture of 17 records and 13 cases is available in [benchmarks/stage9_scenarios_fa.json](benchmarks/stage9_scenarios_fa.json). Hard skill and capacity constraints are enforced in the service; the model is not the sole decision-maker.

**Scenario data management API (organizational permissions only):** PUT and GET /api/v1/scenario/records/{kind}/{key} support personnel, position, unit, research, task_plan, faq and development_progress. The PUT body is {"audience":"internal","payload":{...}}; schemas for each kind are defined in [scenario_contracts.py](src/core/services/scenarios/scenario_contracts.py), and example payloads appear in the fixture above. FAQ requires religious:verify and an expert reference. POST /api/v1/scenario/progress accepts employee_id, position_id and completed_skills, and requires scenario:manage or development:self. Positive live Internal calls are not available with the development token. See [Stage 8](docs/stage-8-scenarios.md).

## 9. Complete API operation reference

All routes use the /api/v1 prefix. The current controllers expose 19 operations:

| Method | Path (after /api/v1) | Purpose |
|---|---|---|
| GET | /health | Liveness without a token |
| POST | /chat/stream | SSE, 10 supported scenario values |
| POST | /conversation/ | Create a conversation |
| GET | /conversation/ | List conversations |
| GET | /conversation/{conversation_id} | Conversation history |
| POST | /feedback/ | Submit feedback |
| POST | /knowledge/ | Register document metadata |
| GET | /knowledge/ | List authorized knowledge |
| GET | /knowledge/{document_id} | Document status |
| POST | /knowledge/search | Hybrid retrieval |
| POST | /knowledge/{document_id}/upload | Upload a file |
| POST | /knowledge/{document_id}/replace | Create a new version |
| POST | /knowledge/{document_id}/retry | Recover document processing |
| POST | /knowledge/{document_id}/reindex | Rebuild the document index |
| POST | /knowledge/{document_id}/publish | Publish with permission |
| PUT | /scenario/records/{kind}/{key} | Create or update a scenario record |
| GET | /scenario/records/{kind}/{key} | Retrieve a scenario record |
| POST | /scenario/progress | Record development progress |
| GET | /scenario/pending/{pending_id} | Pending status for the original requester |

The running version's OpenAPI specification is authoritative for schemas, HTTP codes and query parameters. Possible responses include 401 (missing authentication), 403 (outside the authorized scope), 404 (missing or inaccessible record), 409 (conflict), 413 (file too large), 422 (validation) and 503 (dependency unavailable).

## 10. Tests, benchmarks and acceptance

From the dedicated clone in a fresh PowerShell session without opt-in integration environment overrides:

~~~powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pytest -q
~~~

- Recorded Windows regression: 393 passed / 3 skipped; previous independent CI succeeded.
- Initial UAT: 64 PASS / 1 FAIL / 5 NOT_RUN; evidence-gate replay: 6/6 PASS; Agent replay: 1/1 PASS. These were separate runs, not a new complete UAT run.
- Agent Search: TTFT 135.807s and total latency 141.673s on the development CPU. Model quality and latency remain limited.
- Stage 5 Persian retrieval: 10 documents / 20 synthetic questions, Recall@5=1 and MRR@5=1 in the recorded run; mean latency 68.769s. This does not guarantee quality on new data.
- Live NOT_RUN cases: positive Internal access, authorized publication, retry recovery, Cross-Tenant isolation and disconnect/provider failure. Evaluator UAT acceptance and production acceptance remain open.

For a full benchmark against a fresh, separate corpus, follow the [Stage 5 guide](docs/stage-5-benchmark-fa.md). Do not directly compare scores from the current UAT corpus, which changes after seeding, with those from the isolated benchmark. [Stage 9 Validation](docs/stage-9-validation.md) covers generative-model benchmarks, fidelity, retrieval and A/B results. [Stage 9 Acceptance](docs/stage-9-acceptance.md) documents the software acceptance boundaries.

## 11. Routine operations, shutdown and troubleshooting

Always select the project and environment file belonging to this checkout. To restart after stopping, first start all three model runtimes and check their ports. prepare-uat.ps1 intentionally does not reuse an existing stack.

~~~powershell
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml ps
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml logs --tail 100 app
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml stop
# Resume the existing UAT only (models already running):
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml start
~~~

Stop models with Ctrl+C in their respective windows. Volumes and files are preserved. Do not use down -v, prune, reset --hard or manually delete data. After obtaining a newer revision, review local changes and release changes before building or migrating. For an upgrade of the same UAT stack, first obtain a consistent backup and approve the migration. Prepare is intended for fresh installations only.

| Problem | Action |
|---|---|
| Docker Engine unavailable | Check Docker Desktop, WSL2 and Linux container mode |
| Port conflict | Prepare a dedicated fresh project to select available ports; do not stop unrelated processes |
| llama.cpp connection_failed | Check the host bridge, bind address, firewall and model port; localhost inside a container refers to that container |
| 401 from a model | Check the matching runtime key in .env and LLAMA_API_KEY in that model's session |
| 401 from the API | Check CHATBOT_DEV_API_TOKEN and Swagger authorization |
| 403 Internal | Expected security behavior for Public; use the test harness |
| Upload 422 or 413 | Check actual file format, size, encoding, OCR and error.code |
| 503 or SSE error | Check PostgreSQL, Qdrant, models, migration, storage and logs |
| Slow responses / LLM_TIMEOUT / OUTPUT_LIMIT | Run requests serially, inspect RAM and CPU, and benchmark; 4B did not fit the previous CPU's response budget |
| Unrelated citation | Evaluate the evidence gate and reranking scores on the synthetic corpus; do not count the response as successful |
| pip/APT build failure | Check mirror access and TLS; consult the infrastructure guide without disabling certificate validation |

When reporting results to the development team, include the Git SHA, llama.cpp version, GGUF filenames and SHA256 hashes, docker compose ps, alembic current, pytest summary, HTTP/SSE error code, timing and synthetic citations. Never send .env, Authorization headers, raw Docker inspect/config output, real data or secrets.

## 12. Further documentation

- [UAT handoff and demonstration criteria (Persian)](docs/uat-handoff-fa.md)
- [Infrastructure and setup](docs/stage-2-infrastructure.md)
- [Chat SSE](docs/stage-3-chat-streaming.md)
- [Persistence](docs/stage-4-persistence.md)
- [Ingestion and hybrid retrieval](docs/stage-5-ingestion-retrieval.md)
- [Persian retrieval benchmark](docs/stage-5-benchmark-fa.md)
- [RAG](docs/stage-6-rag-chat.md) and [Agent](docs/stage-7-agent.md)
- [Specialized scenarios](docs/stage-8-scenarios.md)
- [Swagger manual tests](docs/stage-9-swagger-manual-tests.md)
- [Architecture Guide (Persian)](Service_Architecture_Guide_FA.md) and [Implementation Guide (Persian)](Chatbot_Service_Implementation_Guide_FA.md)

**Production:** Organizational identity integration, policies, remaining live tests, TLS and secret management, input limits, backup/restore, capacity, Persian evaluation and SLA must be completed and accepted independently. Do not introduce real data into the UAT environment.
