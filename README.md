# chatbot-service-llm — راهنمای نصب، اجرا و ارزیابی

**Language:** فارسی | [English](README.en.md)

سرویس چت‌بات فارسی‌محور مبتنی بر FastAPI، مدل‌های کاملاً محلی، RAG و Agent داخلی. این راهنما برای دریافت‌کننده‌ای نوشته شده که از صفر روی Windows 11 می‌خواهد پروژه را اجرا کند، دانش وارد کند، API را امتحان کند و همه سناریوها را ارزیابی کند.

> **محدوده تحویل:** UAT محدود با داده کاملاً مصنوعی، روی دستگاه محلی. این نسخه Production-ready نیست. توکن Development فقط Public است؛ آزمون مثبت شش سناریوی Internal با Test Harness کنترل‌شده انجام می‌شود، نه با دور زدن احراز هویت در Swagger. مرحله ۱۰ (Integration سازمانی و Policy استقرار) هنوز شروع نشده است.

## ۱. قابلیت‌ها و معماری

| قابلیت | رفتار |
|---|---|
| Chat | مکالمه فارسی، پاسخ SSE، ذخیره تاریخچه و Context |
| Knowledge | ثبت، Upload، استخراج متن/جدول و OCR، نسخه‌بندی، Replace، Retry، Reindex و Publish دارای مجوز |
| RAG | Dense + Sparse، RRF، Reranking و Citation با کنترل مالکیت و Scope |
| Agent | ابزارهای داخلی محدود، جست‌وجوی دانش و فهرست اسناد مجاز |
| Religious QA | FAQ تأییدشده، RAG یا Pending در نبود شواهد |
| HR | تطبیق افراد با شغل، استعدادیابی، پیشنهاد نقل‌وانتقال |
| Research | بازیابی تجربه و پیشنهاد راهکار |
| Development | برنامه رشد، شکاف مهارت و ثبت پیشرفت |
| Task Allocation | پیشنهاد تخصیص وظایف، وابستگی و تعارض ظرفیت |
| Feedback | بازخورد مثبت، منفی و گزارش پاسخ نادرست |

ساختار: Host → Application → Core → Infrastructure. FastAPI با Constructor DI و Controller Discovery، PostgreSQL برای تاریخچه/Metadata/داده سناریو، Qdrant برای بردارها و Filesystem برای فایل‌ها. Public و Internal یک Backend دارند و دو Collection منطقی knowledge_public و knowledge_internal جدا هستند. Agent یک Microservice جدا نیست. تصمیم‌های حساس HR و تخصیص، پیشنهاد هستند و تغییر واقعی سازمان انجام نمی‌دهند.

~~~text
Client / Swagger
    -> FastAPI (Docker)
        -> PostgreSQL (Docker)
        -> Qdrant (Docker)
        -> Persistent storage
        -> llama.cpp on Windows:
           8080 LLM | 8081 Embedding | 8082 Reranker
~~~

## ۲. پیش‌نیازها و دریافت کد

- Windows 11 x64، Git، Python 3.12 (CI روی 3.11 و 3.12)، Docker Desktop با WSL2 و Linux containers؛ [Git](https://git-scm.com/download/win)، [Python](https://www.python.org/downloads/windows/)، [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/).
- مبنای تست محلی CPU Intel i7-6700، حدود 16 GB RAM، بدون GPU NVIDIA. 16 GB تضمین اجرای هم‌زمان سه مدل نیست؛ برای اجرای راحت‌تر روی سیستم قوی‌تر Benchmark بگیرید. فضای کافی برای مدل‌ها، Docker image، Python و داده لازم است؛ ترجیحاً Drive با فضای آزاد مناسب. Docker Disk Image را از تنظیمات رسمی Docker Desktop مدیریت کنید.
- اینترنت برای دانلود اولیه و مجوز دسترسی Repository. پس از تهیه وابستگی‌ها و مدل‌ها، inference محلی است. مجوز توزیع مدل‌ها/ابزارها را قبل از تحویل سازمانی بررسی کنید.
- همه فرمان‌ها Windows PowerShell هستند. اگر Script Policy مانع اجرای اسکریپت شد، از پنجره PowerShell مورد اعتماد با Scope موقت Process و RemoteSigned استفاده کنید؛ Policy سیستم را غیرفعال نکنید. در هر خطای Git/Docker/Python توقف کنید.

~~~powershell
git --version
py -3.12 --version
wsl --status
docker info --format '{{.OSType}}'
docker compose version
Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory
~~~

انتظار Docker OSType برابر linux است. در این مثال مسیر D: قابل تغییر است، اما نام پوشه chatbot-service-llm-uat را برای Script حفظ کنید. از Clone مستقل استفاده کنید؛ هیچ پوشه موجودی بازنویسی نشود.

~~~powershell
git clone https://github.com/Amirmahdimtz/chatbot-service-llm.git D:\chatbot-service-llm-uat
Set-Location 'D:\chatbot-service-llm-uat'
git rev-parse HEAD
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
~~~

برای Clone موجود، فقط در working tree تمیز و شاخه main:

~~~powershell
git status --short
git branch --show-current
# Only proceed if clean and on main:
git pull --ff-only origin main
~~~

## ۳. دانلود مدل‌های محلی و Runtime

سه مدل برای اجرای کامل مسیرهای عمومی لازم‌اند. فایل‌ها در Git قرار ندارند.

| نقش | خانواده مدل | فایل/منبع دانلود | وضعیت |
|---|---|---|---|
| LLM | Qwen3-1.7B | [Qwen3-1.7B-Q4_K_M.gguf](https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF/blob/daeb8e2d528a760970442092f6bf1e55c3b659eb/Qwen3-1.7B-Q4_K_M.gguf) | Baseline واقعی توسعه؛ SHA256 مطابق گزارش Windows و فایل ناشر |
| Embedding | Qwen3-Embedding-0.6B | [Qwen3-Embedding-0.6B-Q8_0.gguf](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B-GGUF/blob/d20cf9c16f82914a21dbd9c645f56895fb1d7750/Qwen3-Embedding-0.6B-Q8_0.gguf) | خانواده آزموده‌شده، خروجی 1024؛ این فایل پیشنهادی برای نصب مستقل است |
| Reranker | BGE-reranker-v2-m3 | [GGUF files (gpustack)](https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF/tree/main) | خانواده آزموده‌شده؛ Q4_K_M پیشنهادی برای نصب مستقل، نیازمند Probe |
| LLM اختیاری | Qwen3-4B-Instruct-2507 | [مدل اصلی Qwen](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)، [GGUF Q4_K_M نمونه](https://huggingface.co/bartowski/Qwen_Qwen3-4B-Instruct-2507-GGUF) | در Benchmark مقایسه شده، نه پیش‌فرض CPU؛ GGUF نمونه الزاماً همان بایت‌های آزموده‌شده نیست |

Embedding و Reranker: گزارش‌های موجود خانواده مدل را تأیید می‌کنند، اما نام توزیع‌کننده، quantization دقیق و SHA256 فایل‌های محلی قبلی ثبت نشده‌اند؛ به همین دلیل نمی‌توان لینک‌های بالا را همان فایل بایت‌به‌بایت آزموده‌شده نامید. نسخه دقیق فایل انتخابی و هش را ثبت کرده و Seed/Smoke و ارزیابی فارسی را دوباره اجرا کنید. در تغییر Embedding، فضای برداری موجود را با بردارهای ناسازگار مخلوط نکنید؛ نصب تازه این مشکل را ندارد. 4B در مقایسه 16/18 پاسخ factual کامل در برابر 11/18 مدل 1.7B داشت، اما روی CPU قبلی حتی کوتاه‌ترین پاسخ عمومی 4B از سقف 120s Provider عبور کرد؛ برای UAT از 1.7B شروع کنید.

### ۳.۱. llama.cpp

از [Releases رسمی llama.cpp](https://github.com/ggml-org/llama.cpp/releases) یک بسته Windows x64 CPU متناسب با CPU دانلود، ZIP را کامل Extract و DLLها را کنار llama-server.exe نگه دارید. گزارش Benchmark مولد نسخه 0.9.0-dev، build 12242 (3b4d6ab3f) را ثبت کرده است؛ در صورت دسترسی نسخه معادل را انتخاب کنید. اگر Binary دیگری استفاده شد نسخه و Flagها را بررسی کنید؛ سازگاری خودکار تضمین نمی‌شود. مسیر پیشنهادی D:\models\llama.cpp\llama-server.exe.

~~~powershell
$Server = 'D:\models\llama.cpp\llama-server.exe'
& $Server --version
& $Server --help | Select-String 'reasoning|embedding|pooling|reranking|threads-batch|api-key'
~~~

### ۳.۲. دریافت GGUF

دانلود را از دکمه Download صفحه مدل یا با curl.exe انجام دهید. فایل‌ها را در D:\models نگه دارید؛ فایل ناقص یا موجود را بدون بررسی بازنویسی نکنید.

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

از [فهرست GGUF Reranker](https://huggingface.co/gpustack/bge-reranker-v2-m3-GGUF/tree/main) فایل Q4_K_M را دانلود کنید و مسیر واقعی آن را در مرحله اجرا قرار دهید. SHA256 فایل را با صفحه ناشر مقایسه و ثبت کنید. اگر Runtime فایل را در حالت reranking پشتیبانی نکرد، نسخه سازگار را پیدا و مجدداً Probe کنید؛ مدل عمومی Embedding را به جای Reranker استفاده نکنید. هش ثبت‌شده 4B در گزارش قبلی 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597 است؛ نمونه GGUF لینک‌شده هش متفاوت دارد و فقط جایگزین مقایسه‌ای است.

## ۴. ساخت محیط خصوصی UAT

این مسیر فقط برای نصب تازه است؛ روی Stack موجود مجدداً Prepare/Start اجرا نکنید.

~~~powershell
Set-Location 'D:\chatbot-service-llm-uat'
.\scripts\prepare-uat.ps1
~~~

اسکریپت .env خصوصی، Secret تصادفی و پورت آزاد ایجاد می‌کند؛ منابع قبلی را حذف نمی‌کند. مقادیر مهم:

| تنظیم | مقدار |
|---|---|
| Compose project | chatbot-uat |
| App | 127.0.0.1، اولین پورت آزاد 18030–18049 |
| PostgreSQL | 127.0.0.1، 15462–15481؛ DB chatbot_stage9_uat |
| Qdrant | 127.0.0.1، 16363–16382 |
| Storage | ./storage |
| Container model URLs | http://host.docker.internal:8080 / 8081 / 8082 |
| CHATBOT_DEV_API_TOKEN | فقط Public، تولیدشده محلی |
| CHATBOT_LLM_API_KEY | کلید مستقل مدل مولد |
| CHATBOT_EMBEDDING_API_KEY / CHATBOT_RERANKING_API_KEY | اختیاری؛ برای Runtime دارای کلید مقدار متناظر را تنظیم کنید |

برای بازتولید Evidence Gate آزمایش‌شده فقط در .env همین UAT، یک خط فعال CHATBOT_RAG_MIN_RERANK_SCORE=0 قرار دهید. پیش‌فرض عمومی null است؛ صفر روی Corpus مصنوعی و Reranker آزمایش‌شده 6/6 و Agent 1/1 را پاس کرد، اما score احتمال کالیبره‌شده نیست و روی quantization متفاوت باید دوباره ارزیابی شود. پیش‌فرض Rerank Candidates=20، Final=5 است؛ کاهش 5 یا 3 صرفاً آزمایش مستقل است.

در صورت نیاز به دانلود از PyPI رسمی، مقدار CHATBOT_PIP_INDEX_URL در .env خصوصی را به https://pypi.org/simple/ تغییر دهید؛ قالب فعلی Runflare دارد. TLS را غیرفعال نکنید. برای مشکلات APT به [Stage 2](docs/stage-2-infrastructure.md) مراجعه کنید.

## ۵. اجرای سه Runtime و Docker

سه پنجره PowerShell جدا باز کنید. هرکدام در مسیر Clone مستقل باشند. قبل از شروع با Get-NetTCPConnection -State Listen پورت‌های 8080 تا 8082 و مالک Process را بررسی کنید؛ نمونه دوم روی پورت اشغال اجرا نکنید.

ابتدا Bind روی 127.0.0.1 را امتحان کنید. اگر Docker Desktop به مدل Host دسترسی نداشت، فقط پس از بررسی Firewall و محدود کردن دسترسی به Docker bridge از Interface محدود یا 0.0.0.0 استفاده کنید؛ هرگز Runtime را بدون حفاظت روی LAN/Internet باز نکنید. مدل مولد دارای کلید است؛ Embedding/Reranker با کلید خالی فقط روی محیط ایزوله مجازند. اگر برای آن‌ها کلید تنظیم می‌کنید، LLAMA_API_KEY متناظر را در همان پنجره بخوانید؛ Secret را در Command line یا Log قرار ندهید.

**پنجره ۱ — LLM (8080)**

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

**پنجره ۲ — Embedding (8081)**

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

**پنجره ۳ — Reranker (8082)**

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

**پنجره ۴ — Health، تست مدل و اجرای Backend**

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

Probe باید دو نتیجه معتبر Rerank و بردار 1024 بدهد؛ در صورت تفاوت قرارداد یا عدم دسترسی ادامه ندهید. Prepare -Start فقط برای منابع تازه، App را Build، سه Container را Healthy، Alembic را Upgrade و اتصال LLM را بررسی می‌کند. نسخه Migration مورد انتظار در زمان تحویل 20261208_05 است.

~~~powershell
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml ps
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml exec -T app python -m alembic -c src/infrastructure/alembic/alembic.ini current
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml exec -T app python -m src.infrastructure.scripts.check_infrastructure --llm
$AppPort = (Get-Content .env | Where-Object { $_ -match '^CHATBOT_APP_PORT=' }) -replace '^CHATBOT_APP_PORT=', ''
$Api = "http://127.0.0.1:$AppPort"
Invoke-RestMethod "$Api/api/v1/health"
~~~

در صورت فشار RAM، هیچ مدل نامرتبطی را Kill نکنید. برای Seed دانش فقط Embedding/Reranker نیاز است، ولی Prepare -Start اتصال LLM را هم چک می‌کند و RAG/Agent زنده به هر سه نیاز دارند. اگر سیستم توان کافی ندارد، روی دستگاه قوی‌تر اجرا کنید یا تست کنترل‌شده را جدا انجام دهید. یک درخواست در هر زمان ارسال کنید.

## ۶. Seed داده مصنوعی و آزمون اولیه

Python را از venv همین Clone یا venv توسعه‌دهنده روی دستگاه مشترک انتخاب کنید. از داخل Checkout UAT اجرا کنید. قبل از Seed، خروجی ps و پورت‌های واقعی باید با پروفایل اختصاصی ذخیره‌شده و محدوده‌های جدول بالا تطابق داشته باشند؛ فایل خصوصی .env و Process env نباید Override ناخواسته داشته باشند. اجرای Seed فقط روی Database اختصاصی chatbot_stage9_uat مجاز است. اسکریپت اصلی Seed به Marker ایزوله و نام Database اختصاصی نیاز دارد.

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

انتظار: 17 رکورد سناریو (13 Case) از Fixture موجود و 3 سند Public ساختگی TXT همراه 6 Query. خروجی Seed تعداد created/unchanged/updated را گزارش می‌کند؛ خطای مدل یا Recall ضعیف را موفق معنایی حساب نکنید. Smoke همان Harness موجود است، Benchmark گسترده جدید نیست. فایل گزارش Git-ignored است. نام Run ID را هنگام Resume تغییر ندهید تا اسناد تکراری ثبت نشوند؛ اگر شکست رخ داد اول نتیجه را بررسی کنید. Public FAQهای Seed نیز داده آموزشی کاملاً فرضی‌اند، نه پاسخ دینی واقعی.


## ۷. استفاده عملی از API و Swagger

در PowerShell از ریشه Clone:

~~~powershell
$AppPort = (Get-Content .env | Where-Object { $_ -match '^CHATBOT_APP_PORT=' }) -replace '^CHATBOT_APP_PORT=', ''
$Api = "http://127.0.0.1:$AppPort"
Start-Process "$Api/docs"
$Line = Get-Content .env | Where-Object { $_ -match '^CHATBOT_DEV_API_TOKEN=' }
$Token = ($Line -split '=', 2)[1]
Set-Clipboard -Value $Token
Remove-Variable Token,Line
~~~

در Swagger روی Authorize کلیک و فقط Token (بدون Bearer) را Paste کنید؛ سپس Set-Clipboard -Value '' اجرا کنید. OpenAPI در $Api/openapi.json در دسترس است. URL محلی فقط از همان دستگاه قابل استفاده است. Swagger ممکن است SSE را پس از پایان نمایش دهد؛ برای مشاهده زنده، اسکریپت زیر را اجرا کنید:

~~~powershell
.\scripts\test-chat-stream.ps1 -ApiUrl "$Api/api/v1/chat/stream"
~~~

### ۷.۱. گفتگو، تاریخچه، RAG و Agent

در Swagger، POST /api/v1/chat/stream و Try it out را انتخاب کنید. هر JSON زیر یک درخواست مستقل است.

~~~json
{"scenario":"general","message":"سلام، در یک جمله خودت را معرفی کن."}
~~~

~~~json
{"scenario":"knowledge_qa","message":"درخواست مرخصی آفتاب چند روز کاری قبل از شروع باید فرستاده شود؟"}
~~~

انتظار در Corpus Seed: پاسخ «دو روز کاری» و Citation منطبق. ابتدا می‌توانید همین سؤال را در POST /api/v1/knowledge/search با فیلد query امتحان کنید.

~~~json
{"scenario":"agent_qa","message":"دو سند متعلق به من را فهرست کن."}
~~~

~~~json
{"scenario":"agent_qa","message":"در اسناد موجود جستجو کن: درخواست مرخصی آفتاب چند روز کاری قبل از شروع باید فرستاده شود؟"}
~~~

Agent ممکن است tool_start/tool_result و sources صادر کند؛ انتخاب ابزار و پاسخ واقعی را بررسی کنید، نه صرفاً HTTP 200.

~~~json
{"scenario":"religious_qa","message":"روش ثبت پرسش آموزشی چیست؟"}
~~~

انتظار verified_faq با منبع synthetic-manual-01. برای سؤال بی‌ارتباط، در صورت نبود شاهد انتظار insufficient_evidence و pending_id است؛ آن را با GET /api/v1/scenario/pending/{pending_id} بررسی کنید. اگر شاهد نامرتبط قبول یا پاسخ اشتباه شد، FAIL معنایی ثبت کنید.

Conversation: POST /api/v1/conversation/ با {"title":"Synthetic UAT"} اختیاری است؛ Chat بدون conversation_id مکالمه جدید می‌سازد. از message_start شناسه conversation_id را بردارید و در پیام دوم conversation_id واقعی را وارد کنید. GET /api/v1/conversation/ فهرست و GET /api/v1/conversation/{conversation_id} تاریخچه/وضعیت پیام‌ها را می‌دهد. limit و offset برای صفحه‌بندی؛ limit=0 باید 422 شود. Feedback تنها روی پیام Assistant تکمیل‌شده متعلق به کاربر:

~~~json
{"message_id":"00000000-0000-0000-0000-000000000000","kind":"positive","comment":"Synthetic test"}
~~~

UUID نمونه را با message_id واقعی از message_start یا History جایگزین کنید. POST /api/v1/feedback/ باید 201 بدهد؛ تکرار همان بازخورد 409. kind می‌تواند positive، negative یا incorrect باشد.

### ۷.۲. ورود دانش از هر هفت فرمت

فقط فایل ساختگی. PDF متنی/اسکن‌شده، TXT UTF-8، DOC قدیمی، DOCX، JSON معتبر، CSV دارای Header، XLSX بدون محتوای مخرب. Parser و OCR فارسی/انگلیسی داخل Docker image قرار دارند. تنظیمات فعلی 25 MiB، 300 صفحه، 100000 ردیف؛ OCR fas+eng. برای هر فایل یک Metadata جدید مطابق source_type واقعی بسازید.

۱. POST /api/v1/knowledge/:

~~~json
{"title":"Synthetic UAT manual","source_type":"txt","language":"fa","audience":"public"}
~~~

۲. id خروجی 201 را ذخیره کنید؛ status=registered یعنی هنوز Index نشده. یک فایل مصنوعی UTF-8 بسازید (در PowerShell 5.1 برای متن فارسی، فرمان را در پنجره Unicode وارد کنید):

~~~powershell
$DemoFile = Join-Path $env:TEMP ('chatbot-demo-' + [guid]::NewGuid().ToString() + '.txt')
[IO.File]::WriteAllText($DemoFile, 'در نمونه ساختگی، دفتر بهار ساعت ۹ باز می‌شود.', [Text.UTF8Encoding]::new($false))
~~~

۳. POST /api/v1/knowledge/{document_id}/upload با multipart field=file و انتخاب فایل بالا. انتظار approved، checksum و version. GET سند وضعیت را نشان می‌دهد. برای سایر فرمت‌ها، source_type را مطابق پسوند عوض کنید و فایل واقعی مصنوعی همان فرمت را انتخاب کنید (تغییر پسوند فایل TXT کافی نیست).

۴. POST /api/v1/knowledge/search:

~~~json
{"query":"دفتر بهار در نمونه ساختگی چه ساعتی باز می‌شود؟"}
~~~

۵. همان سؤال را با knowledge_qa بپرسید؛ document_id، chunk_id، version و متن مرجع باید با فایل هم‌خوان باشند.

۶. Lifecycle: روی سند آزمایشی خودتان، replace با فایل جدید همان فرمت، سپس GET و search برای مشاهده نسخه/محتوای جدید؛ reindex برای بازسازی Index همان سند؛ retry برای سند دارای وضعیت قابل بازیابی بعد از اصلاح علت Failure؛ publish فقط با مجوز معتبر. Public token مجوز Publish مدیریتی یا ثبت Internal ندارد؛ پاسخ رد مجوز/Conflict را مطابق وضعیت ثبت کنید. Retry مثبت و Publish مجاز در Live UAT قبلی NOT_RUN بودند؛ آن‌ها را Live PASS اعلام نکنید. Endpoint حذف سند یا مکالمه در Controllerهای نسخه فعلی وجود ندارد؛ از حذف دستی Vector/SQL خودداری کنید. فایل‌ها و رکوردهای مصنوعی را از Corpus Benchmark اصلی جدا نگه دارید.

### ۷.۳. قرارداد SSE

| Event | توضیح |
|---|---|
| message_start | request_id، message_id، conversation_id، scenario و route |
| delta | متن خروجی |
| sources | Citation با شناسه سند/Chunk، نسخه و موقعیت |
| tool_start / tool_result | نام ابزار و وضعیت/تعداد نتیجه بدون داده خام محرمانه |
| scenario_result | نتیجه ساختاریافته یا Pending مذهبی |
| error | خطای کنترل‌شده و request_id |
| message_end | completed / failed / cancelled و response_type |

response_type شامل direct_generated، rag_generated، agent_generated، verified_faq و insufficient_evidence است. HTTP 200 به معنی پاسخ صحیح نیست؛ terminal status و کیفیت متن/منابع مستقل بررسی شوند. message حداکثر 1000 کاراکتر است.

## ۸. استفاده از همه سناریوهای تخصصی

همه سناریوها از POST /api/v1/chat/stream عبور می‌کنند. JSONهای زیر مطابق DTO و Fixture واقعی هستند. به جز religious_qa، شش مسیر تخصصی نیازمند Internal Identity معتبر و Permissions سمت Backend هستند. در UAT عمومی، اجرای آن‌ها باید 403 بدهد. برای نمایش مثبت، Test Harness همین بخش را اجرا کنید. Header audience یا tenant و ساخت Token دستی مجوز ایجاد نمی‌کند. پس از Integration مورد اعتماد سازمان، همان قرارداد JSON قابل فراخوانی از Swagger/Client خواهد بود.

| سناریو | JSON درخواست (scenario_input) | انتظار Fixture / مجوز |
|---|---|---|
| personnel_matching | {"position_id":"senior"} | alice, dana؛ حذف افراد نامناسب؛ hr:analyze |
| talent_discovery | {"employee_id":"bob"} | senior, expert با شکاف مهارتی؛ hr:analyze |
| internal_transfers | {"employee_id":"alice"} | senior مجاز، expert محدود؛ hr:analyze |
| research_advice | {"context_tags":["pipeline"],"include_knowledge":false} | case_pipeline و منبع؛ research:analyze |
| personal_development | {"employee_id":"bob","target_position_id":"senior","weeks":8} | برنامه رشد هشت‌هفته‌ای؛ development:analyze و HR یا self معتبر |
| task_allocation | {"plan_id":"plan_valid"} | prepare قبل از deploy؛ tasks:analyze |

همه به chat:use_internal هم نیاز دارند. مثال Body کامل:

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

حالت منفی plan_cycle / plan_capacity برای تشخیص تعارض وجود دارد. پژوهش با include_knowledge=true تنها با knowledge:read_internal به RAG مجاز متصل می‌شود. نتیجه scenario_result و scenario_payload در History قابل بررسی‌اند.

**آزمون مثبت همه هفت سناریو روی داده مصنوعی:**

~~~powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pytest -v tests/test_stage9_scenarios.py tests/test_stage8_api.py tests/test_stage8_unit.py
~~~

Test Harness از SQLite موقت، TestClient و هویت مورد اعتماد شبیه‌سازی‌شده در مرز تست استفاده می‌کند. در بخش Oracle، LLM/RAG کنترل‌شده هستند؛ اجرای زنده واقعی Internal را ثابت نمی‌کند. Fixture کامل 17 رکورد و 13 Case در [benchmarks/stage9_scenarios_fa.json](benchmarks/stage9_scenarios_fa.json) موجود است. برای سناریوها، معیارهای سخت مهارت/ظرفیت در Service اعمال می‌شوند؛ مدل به تنهایی تصمیم‌گیر نیست.

**API مدیریت داده سناریو (فقط مجوز سازمانی):** PUT و GET /api/v1/scenario/records/{kind}/{key} برای personnel، position، unit، research، task_plan، faq و development_progress. PUT بدنه {"audience":"internal","payload":{...}} و schema هر kind در [scenario_contracts.py](src/core/services/scenarios/scenario_contracts.py) و نمونه payload در Fixture فوق است. FAQ نیازمند religious:verify و مرجع کارشناسی است؛ POST /api/v1/scenario/progress با employee_id، position_id، completed_skills و مجوز scenario:manage یا development:self. برای این مسیرها Live Internal مثبت هنوز قابل اجرا با Development Token نیست. جزئیات [Stage 8](docs/stage-8-scenarios.md).

## ۹. فهرست کامل عملیات API

Prefix همه مسیرها /api/v1 است. 19 عملیات در Controllerهای نسخه فعلی:

| Method | Path (after /api/v1) | کاربرد |
|---|---|---|
| GET | /health | Liveness بدون Token |
| POST | /chat/stream | SSE، 10 مقدار scenario |
| POST | /conversation/ | ایجاد مکالمه |
| GET | /conversation/ | فهرست |
| GET | /conversation/{conversation_id} | تاریخچه |
| POST | /feedback/ | بازخورد |
| POST | /knowledge/ | ثبت Metadata |
| GET | /knowledge/ | فهرست دانش مجاز |
| GET | /knowledge/{document_id} | وضعیت سند |
| POST | /knowledge/search | جست‌وجوی Hybrid |
| POST | /knowledge/{document_id}/upload | ورود فایل |
| POST | /knowledge/{document_id}/replace | نسخه جدید |
| POST | /knowledge/{document_id}/retry | بازیابی پردازش |
| POST | /knowledge/{document_id}/reindex | بازسازی Index |
| POST | /knowledge/{document_id}/publish | انتشار با مجوز |
| PUT | /scenario/records/{kind}/{key} | ثبت/به‌روزرسانی رکورد |
| GET | /scenario/records/{kind}/{key} | مشاهده رکورد |
| POST | /scenario/progress | ثبت پیشرفت |
| GET | /scenario/pending/{pending_id} | وضعیت Pending متعلق به درخواست‌کننده |

مرجع دقیق schema، HTTP codes و Query پارامترها OpenAPI همین نسخه است؛ پاسخ 401 بدون Token، 403 خارج Scope، 404 نبود/عدم دسترسی به رکورد، 409 تعارض، 413 فایل بزرگ، 422 Validation و 503 Dependency ممکن است رخ دهد.

## ۱۰. تست، Benchmark و پذیرش

در Clone مستقل و پنجره تازه PowerShell بدون opt-in integration environment overrides:

~~~powershell
$Python = '.\.venv\Scripts\python.exe'
& $Python -m pytest -q
~~~

- Regression ثبت‌شده Windows: 393 passed / 3 skipped؛ CI قبلی مستقل موفق بوده است.
- UAT اولیه: 64 PASS / 1 FAIL / 5 NOT_RUN؛ Evidence Gate replay: 6/6 PASS؛ Agent replay: 1/1 PASS. این‌ها اجرای جداگانه هستند، نه UAT کامل جدید.
- Agent Search: TTFT 135.807s، کل 141.673s روی CPU توسعه. کیفیت/سرعت مدل هنوز محدودیت دارد.
- Stage 5 Persian retrieval: 10 سند / 20 سؤال مصنوعی، Recall@5=1 و MRR@5=1 در اجرای ثبت‌شده؛ میانگین 68.769s؛ این نتیجه تضمین کیفیت روی داده جدید نیست.
- موارد Live NOT_RUN: Internal مثبت، Publish مجاز، Retry recovery، Cross-Tenant و Disconnect/provider failure. پذیرش UAT ارزیاب و Production باز هستند.

برای Benchmark کامل روی Corpus تازه و جداگانه، از [راهنمای Stage 5](docs/stage-5-benchmark-fa.md) استفاده کنید؛ روی UAT فعلی که Corpus آن پس از Seed تغییر می‌کند، امتیازها را مستقیم با مجموعه ایزوله مقایسه نکنید. [Stage 9 Validation](docs/stage-9-validation.md) شامل Benchmark مولد، Fidelity، Retrieval و نتایج A/B است. [Stage 9 Acceptance](docs/stage-9-acceptance.md) حدود پذیرش نرم‌افزاری را توضیح می‌دهد.

## ۱۱. مدیریت روزمره، توقف و عیب‌یابی

همیشه Project و env همین Checkout را انتخاب کنید. برای Restart پس از توقف، ابتدا سه مدل را بالا بیاورید و وضعیت پورت‌ها را بررسی کنید. prepare-uat.ps1 عمداً Stack موجود را Reuse نمی‌کند.

~~~powershell
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml ps
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml logs --tail 100 app
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml stop
# Resume the existing UAT only (models already running):
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml start
~~~

توقف مدل‌ها با Ctrl+C در پنجره مربوطه. Volumeها و فایل‌ها حفظ می‌شوند؛ down -v، prune، reset --hard یا حذف دستی داده انجام ندهید. پس از دریافت نسخه جدید، قبل از Build/Migration، وضعیت محلی و Release تغییرات را بررسی کنید. برای نسخه جدید روی همان UAT، ابتدا Backup سازگار و تأیید Migration لازم است؛ دستور Prepare مخصوص نصب تازه است.

| مشکل | اقدام |
|---|---|
| Docker Engine در دسترس نیست | Docker Desktop/WSL2 و Linux containers را بررسی کنید |
| Port conflict | Project جدید را Prepare کنید تا پورت آزاد انتخاب شود؛ Process نامرتبط را متوقف نکنید |
| llama.cpp connection_failed | Host bridge، Bind، Firewall و پورت مدل را بررسی کنید؛ localhost داخل Container خود Container است |
| 401 از مدل | کلید Runtime متناظر با .env و LLAMA_API_KEY پنجره مدل را بررسی کنید |
| 401 از API | CHATBOT_DEV_API_TOKEN و Swagger Authorize را بررسی کنید |
| 403 Internal | رفتار امنیتی مورد انتظار Public؛ از Test Harness استفاده کنید |
| Upload 422 یا 413 | فرمت واقعی، حجم، Encoding، OCR و error.code را بررسی کنید |
| 503 یا SSE error | PostgreSQL، Qdrant، مدل‌ها، Migration، Storage و Log را بررسی کنید |
| پاسخ کند/LLM_TIMEOUT/OUTPUT_LIMIT | درخواست سریالی، RAM و CPU، Benchmark؛ 4B روی CPU قبلی نامناسب بود |
| Citation نامرتبط | Evidence Gate و Rerank score را روی Corpus مصنوعی ارزیابی کنید؛ پاسخ را موفق حساب نکنید |
| Build pip/APT | دسترسی Mirror و TLS؛ راهنمای زیرساخت، بدون خاموش کردن بررسی Certificate |

برای گزارش نتیجه به تیم توسعه: SHA Git، نسخه llama.cpp، نام و SHA256 GGUFها، خروجی docker compose ps، alembic current، pytest summary، HTTP/SSE error code، زمان و Citation مصنوعی. فایل .env، Authorization، Raw docker inspect/config، داده واقعی یا Secret را ارسال نکنید.

## ۱۲. مراجع تکمیلی

- [UAT handoff و معیارهای نمایش](docs/uat-handoff-fa.md)
- [زیرساخت و نصب](docs/stage-2-infrastructure.md)
- [Chat SSE](docs/stage-3-chat-streaming.md)
- [Persistence](docs/stage-4-persistence.md)
- [Ingestion و Hybrid retrieval](docs/stage-5-ingestion-retrieval.md)
- [Benchmark فارسی](docs/stage-5-benchmark-fa.md)
- [RAG](docs/stage-6-rag-chat.md) و [Agent](docs/stage-7-agent.md)
- [سناریوها](docs/stage-8-scenarios.md)
- [Swagger manual tests](docs/stage-9-swagger-manual-tests.md)
- [Architecture Guide](Service_Architecture_Guide_FA.md) و [Implementation Guide](Chatbot_Service_Implementation_Guide_FA.md)

**Production:** اتصال Identity سازمان، Policy، آزمون‌های Live باقی‌مانده، TLS/Secret Management، محدودیت ورودی، Backup/Restore، ظرفیت، ارزیابی فارسی و SLA باید مستقل تکمیل و تأیید شوند. داده واقعی را به محیط UAT وارد نکنید.
