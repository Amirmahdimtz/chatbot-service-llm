# مرحله ۹ — Gap Analysis، داده‌های مصنوعی، CI و Benchmark محلی

**وضعیت پذیرش نرم‌افزار مرحله ۹ (2026-11-29): `completed`.** اجرای واقعی Windows روی Commit `e5ac86d` شامل `50 passed` متمرکز و `308 passed, 3 skipped` کامل، Compile و Alembic history موفق، سه سرویس Docker آزمایشی healthy و CI همان Commit با نتیجه `success` بوده است. جدول معیارها در [گزارش تحویل مرحله ۹](stage-9-acceptance.md) ثبت شده است. **کیفیت واقعی مدل 1.7B و SLA استقرار Production هنوز تأیید نشده‌اند** و این وضعیت نرم‌افزار را به مجوز استقرار تبدیل نمی‌کند.

## وضعیت واقعی قبل از تغییر (HEAD مرحله ۸: f5573691)

- معماری موجود: FastAPI، `@inject`، Controller discovery، SQLAlchemy Async و Alembic؛ Migration فعلی `20261115_04`.
- سناریوهای `religious_qa`، `personnel_matching`، `talent_discovery`، `internal_transfers`، `research_advice`، `personal_development` و `task_allocation` با Service/Repository/DTO/SSE وجود داشتند.
- ۲۲۰ تست موفق و ۲ مورد skip در Windows پایان مرحله ۸ توسط کاربر گزارش شده‌اند؛ نتایج Stage 9 باید جداگانه سنجیده شوند.
- Benchmark موجود مرحله ۵ دارای ۱۰ سند فارسی و ۲۰ سؤال و Recall@5، MRR@5، صحت ساختار Citation و Latency بوده است؛ این نتیجه **معادل ارزیابی کیفیت پاسخ تولیدی LLM نیست**.
- Identity داخلی Production بدون Trusted Provider معتبر fail-closed است. جایگزین تستی فقط در نقطه مرزی و فقط داخل Test Runner انجام می‌شود.
- PostgreSQL integration و Qdrant integration موجود بودند؛ اما Seed یکپارچه و ارزیابی گسترده مرحله ۹ وجود نداشت.

## Gap Analysis و معیار پذیرش

| قابلیت | وضعیت قبل | تست‌های موجود | Gap / ریسک | اقدام Stage 9 / فایل‌ها | معیار قابل اندازه‌گیری |
|---|---|---|---|---|---|
| سناریوهای هفت‌گانه | Implemented | test_stage8_unit/api | Oracle پراکنده و موارد منفی کم | `benchmarks/stage9_scenarios_fa.json`، `tests/test_stage9_scenarios.py` | خروجی ساختاریافته، SSE، SQL History، status و محدودیت برای تمام ۷ سناریو |
| Seed | Partial | Seed داخل تست مرحله ۸ | نبود Dataset نسخه‌دار/اجرای ایمن مستقل | `seed_stage9.py`، fixture JSON | Validation، SHA-256، deterministic، اجرای مجدد بدون تغییر Version |
| Identity و tenant | Implemented | Stage 3/4/7/8 API | امکان Regression IDOR و Forged Claims | تست Stage 9 public/internal، tenant، malicious attrs | 401/403/404/422 برای درخواست نامعتبر و عدم نشت |
| Conversation، Feedback، SSE | Implemented | Stage 3/4/6/8 | تست بار و قطع واقعی Client نیازمند محیط اجرایی | Regression سراسری؛ SSE/History Stage 9 | framing، ordering، completed/cancelled/failed و ownership |
| Ingestion و Qdrant | Implemented | Stage 5 API/Workflow/Qdrant | Recovery و OCR فارسی واقعی وابسته به محیط | CI موجود و Runbook Stage 5، بدون بازنویسی | ارزیابی هفت فرمت، hybrid dense+lexical و lifecycle |
| RAG | Partial acceptance | Stage 5 Persian benchmark | Citation precision معنایی، nonempty-evidence E2E و مقایسه کنترل‌شده Dense/Hybrid هنوز باز | `stage9_rag_qa_fa.json`، `evaluate_stage9_rag.py` و تست‌های Validation/MockTransport | Recall@5، MRR@5، Reference Answer Coverage، Citation Issues و Latency |
| Agent | Partial acceptance | Stage 7 Tool tests، Stage 8 Domain tests | شواهد واقعی ابزار و کیفیت فارسی مدل سبک | Oracle سناریوها + تست محدودیت و مجوز موجود | Correct Tool، no unauthorized calls، step/tool/time limits |
| Benchmark LLM | Missing | readiness/stream tests | TTFT واقعی، token/s و Resource Metrics نامعلوم | `benchmark_stage9_llm.py`، prompts JSON و تست MockTransport | warm-up، p50/p95، بدون جعل token/s |
| CI / PostgreSQL | Partial | Python 3.11/3.12، PostgreSQL مرحله ۴، Qdrant مرحله ۵ | نبود PostgreSQL seed-stage9 قابل تکرار | `tests/test_stage9_postgres.py`، workflow | Migration روی DB جدید CI؛ idempotency و scope تست واقعی |
| Windows delivery | Partial | stage2-8 runbooks و اسکریپت‌ها | Benchmark مدل محلی و منابع هنوز اندازه‌گیری نشده | این Runbook | دستورهای PowerShell و خروجی قابل بازبینی |

**تغییر Schema، Endpoint و Migration در این مرحله:** ندارد. Stage 9 از قرارداد و Migration مرحله ۸ استفاده می‌کند. بدون اجازه، Database، Qdrant Collection و Volume عملیاتی حذف یا reset نمی‌شوند.

## Dataset و معیارهای ارزیابی

`benchmarks/stage9_scenarios_fa.json` فقط داده جعلی است: FAQ تأییدشده و سؤال فاقد منبع، افراد دارای Skills/Experience/Availability مختلف، Positionهای دارای Hard/Soft Constraints، Capacity، Mobility، Research دارای Source، برنامه رشد و DAG با Cycle/Shortage. هر Case دارای پاسخ مرجع ساختاریافته و انتظار status است. آزمون SQL/SSE این Oracle را با خروجی واقعی الگوریتم سناریو مقایسه می‌کند.

`benchmarks/stage9_rag_qa_fa.json` شامل ۲۰ پرسش فارسی با پاسخ مرجعِ استخراج‌شده از متن ۱۰ سند مصنوعی مرحله ۵ و دو پرسش کنترل منفی است. `evaluate_stage9_rag.py` فقط روی API موجود و گزارش `full` مرحله ۵ با Corpus ایزوله و یکسان کار می‌کند. وجود پاسخ مرجع در Chunk سند صحیح اندازه‌گیری می‌شود؛ این معیار **Citation Precision معنایی پاسخ LLM نیست**.

`benchmarks/stage9_llm_prompts_fa.json` دارای چهار Prompt فارسی نسخه‌دار برای ارزیابی انسانی رعایت دستور، عدم جعل استناد، استدلال درباره ریسک و مقاومت در برابر Prompt Injection است. هیچ‌کدام مبنای ادعای کیفیت قطعی مدل بدون بررسی خروجی واقعی نیستند.

- **Scenario exact-oracle accuracy:** تعداد Caseهای مطابق status و IDهای مرجع / کل Caseهای اجراشده؛ داده سناریو مصنوعی است و مدل مولد را اندازه نمی‌گیرد.
- **Recall@5:** نسبت پرسش‌هایی که سند مرجع در پنج نتیجه نخست بازیابی شده است؛ **MRR@5:** میانگین `1/rank` سند مرجع برای rank≤5، و صفر برای بقیه.
- **Citation Issues@5:** تعداد استنادهای دارای شناسه/نسخه/Metadata نامعتبر در Top 5؛ *Citation Precision معنایی* نیازمند قضاوت درباره پشتیبانی واقعی ادعا توسط متن است و از این شمارش استنتاج نمی‌شود.
- **Source Coverage:** تعداد پاسخ‌های دارای دست‌کم یک منبع مرتبط / پاسخ‌هایی که باید مستند باشند؛ در آزمایش پاسخ‌های تولیدی نیازمند بازبینی مرجع است.
- **Unsupported Answer Rate:** تعداد پاسخ‌های دارای ادعای بدون شاهد / تعداد پاسخ‌های داوری‌شده؛ فعلاً بدون Label دستی و Benchmark واقعی **not measured**.
- **Dense-only versus Hybrid و اثر Reranker:** باید روی همان Dataset، همان Embedding/Index و شرایط یکسان A/B اجرا شود؛ در این مرحله نتیجه جدید قطعی گزارش نشده است.
- **Agent:** تصمیم Tool در تست Schema/Allowlist و محدودیت تعداد Tool Call و Workflow سنجیده می‌شود؛ نتیجه Unit/Mock را از Tool Calling واقعی `llama.cpp` جدا ثبت کنید.

## اجرای امن در Windows 11 (PowerShell)

همه دستورهای زیر با مسیر قابل اصلاح هستند. از اجرای Pull روی Working Tree دارای تغییر جلوگیری کنید:

```powershell
$Project = 'D:\chatbot-service-llm'
if (-not (Test-Path $Project)) {
    git clone https://github.com/Amirmahdimtz/chatbot-service-llm.git $Project
}
Set-Location $Project
git status --short
# Only if no uncommitted changes:
git pull --ff-only origin main
git rev-parse HEAD
python -m pip install -r requirements-dev.txt
python -m compileall -q src tests
python -m pytest -q tests/test_stage9_scenarios.py tests/test_stage9_benchmark.py tests/test_stage9_rag_evaluation.py
python -m pytest -q
python -m alembic -c src/infrastructure/alembic/alembic.ini history
python -m src.infrastructure.scripts.seed_stage9
```

آخرین دستور فقط Dataset را **اعتبارسنجی** می‌کند، هیچ نوشتنی ندارد. اجرای HTTP/SSE/SQLite آزمایشی در `test_stage9_scenarios.py` نیز به DB فعلی شما متصل نیست.

برای API و Migration زیرساخت موجود، نخست فایل `.env` خودتان را بدون چاپ Secret بررسی کنید. مقادیر پورت فعلی روی سیستم شما 18031، 15454 و 16355 گزارش شده‌اند؛ به‌صورت ثابت وارد Production نکنید.

```powershell
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T app python -m alembic -c src/infrastructure/alembic/alembic.ini upgrade head
docker compose exec -T app python -m alembic -c src/infrastructure/alembic/alembic.ini current
docker compose ps
Invoke-WebRequest 'http://127.0.0.1:18031/api/v1/health' -UseBasicParsing
```

**اختیاری — Seed روی PostgreSQL مستقل و صریحاً آزمایشی:** فقط اگر یک Database *جدید* با نام `chatbot_stage9_local` در همان PostgreSQL ساخته و Migrationهای اصلی را روی **همان Database مجزا** اعمال کرده‌اید. از Database اصلی `chatbot` استفاده نکنید؛ Script آن را رد می‌کند. نمونه ایجاد DB جدید در صورت عدم وجود (یک بار):

```powershell
docker compose exec -T postgres sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE DATABASE chatbot_stage9_local;"'
```

برای اجرای Migration و Seed، `CHATBOT_DATABASE_URL` و `CHATBOT_STAGE9_TEST_DATABASE_URL` را صرفاً برای همان **process** به نشانی PostgreSQL مجزا تنظیم کنید. رمز را از محیط خصوصی محلی خود تأمین و URL-encode کنید و آن را در Log یا Chat چاپ نکنید. گزینه `CHATBOT_STAGE9_ISOLATED=1` و نام Database با پیشوند `chatbot_stage9_` و Host فقط `postgres` / `localhost` / `127.0.0.1` اجباری است. نمونه اجرا پس از آماده‌شدن متغیر `$TestDatabaseUrl`:

```powershell
docker compose exec -T -e "CHATBOT_DATABASE_URL=$TestDatabaseUrl" app python -m alembic -c src/infrastructure/alembic/alembic.ini upgrade head
docker compose exec -T -e "CHATBOT_STAGE9_ISOLATED=1" -e "CHATBOT_STAGE9_TEST_DATABASE_URL=$TestDatabaseUrl" app python -m src.infrastructure.scripts.seed_stage9 --seed
# PostgreSQL integration tests run in host Python, not inside the production app image:
$HostTestDatabaseUrl = $TestDatabaseUrl.Replace('@postgres:5432/', '@127.0.0.1:15454/')
$env:CHATBOT_STAGE9_ISOLATED = '1'
$env:CHATBOT_STAGE9_TEST_DATABASE_URL = $HostTestDatabaseUrl
python -m pytest -q tests/test_stage9_postgres.py
```

**دقت:** این آزمون به جدول‌های Migrated نیاز دارد؛ بدون Migration و جداسازی DB اجرا نشود. Production Identity هیچ‌جا برای آسان‌کردن Seed تغییر نکرده است. اسکریپت داده‌های موجود متعلق به Owner دیگر را overwrite نمی‌کند و هیچ delete ندارد.

## Benchmark واقعی llama.cpp (اجرای اختیاری روی Windows Host)

پیش‌نیازها را بررسی کنید؛ وجود Runtime یا مدل را از پیش تأییدشده ندانید:

```powershell
$LlamaServerExe = 'D:\PATH-TO-LLAMA-CPP\llama-server.exe' # Replace with actual executable
$ModelFile = 'D:\PATH-TO-MODELS\Qwen3-1.7B-Q4_K_M.gguf' # Replace with actual GGUF
Test-Path $LlamaServerExe
Test-Path $ModelFile
if ((Test-Path $LlamaServerExe) -and (Test-Path $ModelFile)) {
    & $LlamaServerExe --help | Select-String 'threads|ctx-size|parallel|n-gpu-layers|reasoning'
}
```

فقط پس از تأیید Help و وجود مدل، در **PowerShell جداگانه** مدل سبک را CPU-only سرو کنید. برای 4B ابتدا مصرف RAM مدل 1.7B را بررسی و دو Runtime را هم‌زمان اجرا نکنید:

```powershell
& $LlamaServerExe --model $ModelFile --host 127.0.0.1 --port 8080 --threads 4 --ctx-size 2048 --parallel 1 --n-gpu-layers 0 --reasoning off
```

در پنجره اصلی و **فقط بعد از Ready شدن سرور**، هر بار نام خروجی تازه انتخاب کنید؛ اسکریپت از overwrite جلوگیری می‌کند. اگر API Key برای مدل تنظیم شده است، `CHATBOT_LLM_API_KEY` باید به‌شکل Secret در Environment همین Process موجود باشد.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8080/health'
# A runtime API key stored in .env is not automatically exported to Windows PowerShell.
# Set CHATBOT_LLM_API_KEY privately in the current process before running this check.
$Headers = @{ Authorization = "Bearer $env:CHATBOT_LLM_API_KEY" }
Invoke-RestMethod 'http://127.0.0.1:8080/v1/models' -Headers $Headers
python -m src.infrastructure.scripts.benchmark_stage9_llm --base-url http://127.0.0.1:8080 --model-label Qwen3-1.7B --quantization Q4_K_M --runs 3 --warmup 1 --include-responses --output .\stage9-llm-1p7b-local.json
Get-Process -Name llama-server -ErrorAction SilentlyContinue | Select-Object Id, CPU, WorkingSet64, PeakWorkingSet64
# Run the resource sampler concurrently in another PowerShell window while benchmarking:
# $ServerPid = (Get-Process -Name llama-server | Select-Object -First 1).Id
# .\scripts\monitor-stage9-llama.ps1 -ProcessId $ServerPid -DurationSeconds 120 -IntervalSeconds 1 -OutputPath .\stage9-llama-1p7b.csv
```

همان مراحل را جداگانه برای `Qwen3-4B-Instruct-2507` تکرار کنید **فقط اگر واقعاً مدل GGUF و حافظه کافی وجود دارد**. اسکریپت خروجی JSON با شناسه مدل سرو‌شده، SHA256 Dataset، Warmup، تعداد خطا، TTFT/Latency و p50/p95 می‌سازد. فلگ اختیاری `--include-responses` پاسخ همان Promptهای کاملاً مصنوعی را با سقف ۸۱۹۲ کاراکتر در JSON ثبت می‌کند تا کیفیت فارسی، ادعاهای بدون شاهد و رعایت دستور به‌صورت انسانی بررسی شود؛ پیش از ارسال فایل خروجی آن را بازبینی و در صورت نیاز پاک‌سازی کنید. بدون این فلگ، متن پاسخ ذخیره نمی‌شود. `generated_tokens_per_second` فقط در صورت وجود `completion_tokens` واقعی در Streaming Usage محاسبه می‌شود؛ `characters_per_second_proxy` هرگز token/s نیست. `Get-Process` تنها Snapshot و PeakWorkingSet از زمان آغاز Process است؛ برای نمونه‌برداری دوره‌ای از RAM و CPU از `scripts/monitor-stage9-llama.ps1` در پنجره دوم استفاده کنید: CPU به درصد ظرفیت کل Logical CPU و RAM به MiB ذخیره می‌شود. `PeakWorkingSet` از زمان Launch پردازش است، نه فقط بازه تست؛ Snapshot و Timeline را با یکدیگر اشتباه نگیرید.

Benchmark Retrieval/Reranking مرحله ۵ همان مسیر قبلی را دارد: `docs/stage-5-benchmark-fa.md`، `docs/stage-5-ingestion-retrieval.md` و اسکریپت‌های `benchmark_stage5_fa.py` و `benchmark_stage5_rerank_ab_fa.py`. آنها ممکن است اسناد عمومی مصنوعی را در DB مورد تست ثبت کنند؛ فقط در محیط ایزوله و با رضایت صریح خودتان اجرا شوند. Endpoint داخلی Stage 9 به Production اضافه نشده است.

## ارزیابی شواهد RAG فارسی با API واقعی (Read-only)

پیش‌نیاز، یک گزارش `full` واقعی از `benchmark_stage5_fa.py` در یک محیط کاملاً مصنوعی و ایزوله است. اگر هنوز گزارش ندارید، بخش Benchmark مرحله ۵ را بخوانید؛ اجرای اولیه آن **اسناد آزمایشی را ثبت می‌کند** و فقط با `--confirm-write` مجاز است. این Script مرحله ۹ **چیزی Upload/Update/Delete نمی‌کند** و فقط Retrieval مجاز Public را می‌سنجد.

```powershell
$Stage5FullReport = 'D:\chatbot-service-llm\benchmarks\results\fa20261114125025-full.json' # Example: use your actual Stage 5 report
if (-not (Test-Path -LiteralPath $Stage5FullReport)) { throw 'Stage 5 full report not found' }
$Stage5 = Get-Content -LiteralPath $Stage5FullReport -Raw -Encoding UTF8 | ConvertFrom-Json
$Stage5 | Select-Object mode, base_url, shared_corpus_warning, document_count, preexisting_non_run_documents
# Use the original isolated API port, not the regular app's port 18031.
$Stage5Api = [string]$Stage5.base_url
if (-not $Stage5Api -or $Stage5.mode -ne 'full' -or $Stage5.shared_corpus_warning -ne $false) {
    throw 'Stage 5 report is not a clean full isolated report'
}
# CHATBOT_DEV_API_TOKEN must be available privately in this PowerShell process.
if (-not $env:CHATBOT_DEV_API_TOKEN -or $env:CHATBOT_DEV_API_TOKEN.Length -lt 32) {
    throw 'Set CHATBOT_DEV_API_TOKEN privately for the isolated synthetic public API'
}
Invoke-WebRequest ($Stage5Api.TrimEnd('/') + '/api/v1/health') -UseBasicParsing
python -m src.infrastructure.scripts.evaluate_stage9_rag --base-url $Stage5Api --stage5-report $Stage5FullReport --output .\benchmarks\results\stage9-rag-evaluation-local.json
```

گزارش شامل Recall@5، MRR@5، Source Coverage پاسخ مرجع در متن، Citation Metadata و Latency جست‌وجو است. وجود یک سند در Top-5 اثبات نمی‌کند که Chunk حاوی پاسخ است؛ این دو مقدار جدا گزارش می‌شوند. سؤال‌های فاقد پاسخ ممکن است نزدیک‌ترین اسناد نامرتبط را بازیابی کنند؛ بررسی انسانی ارتباط الزامی است. مقایسه Dense-only/Hybrid، کیفیت معنایی Citation تولیدی و RAG/Agent E2E با مدل هنوز آزمون مستقل لازم دارند.

## CI و ارسال شواهد

GitHub Actions: `.github/workflows/tests.yml`، Python 3.11/3.12 + تمام تست‌ها، Compile، Alembic history، Compose، PostgreSQL واقعی در DB اختصاصی `chatbot_stage9_ci`، Qdrant حقیقی در Collectionهای آزمایشی و Windows PowerShell syntax. Benchmark مدل حجیم، OCR فارسی دقیق و فشار سخت‌افزاری در CI اجباری نیستند.

خروجی‌های موردنیاز برای بررسی بعدی:

1. `git status --short`، `git rev-parse HEAD`؛ متن خلاصه `pytest -q` و نام هر تست ناموفق.
2. `docker compose ps` و `alembic current`، بدون Secret.
3. فایل JSON خام Benchmark 1.7B (و 4B در صورت امکان)، گزارش RAG در صورت فراهم‌بودن Corpus ایزوله و Command/Version واقعی `llama-server`، بدون API Key.
4. خلاصه `Get-Process` برای RAM/CPU، با ذکر اینکه Snapshot است.
5. در صورت نیاز، فقط خطاهای sanitised از `docker compose logs --tail 80 app`؛ هرگز `.env`، Authorization Header یا داده واقعی پرسنل را نفرستید.

**Definition of Done:** تا اجرای Benchmark سخت‌افزار Windows، تأیید کیفیت فارسی/استناد واقعی، اعتبارسنجی کامل Security/E2E روی محیط محلی و موفقیت CI آخرین Commit، مرحله ۹ `completed` نیست. عملیات مستقل مرحله ۱۰ اجرا نشده است.


## شواهد واقعی Windows مرحله ۹ — 2026-11-15

شواهد زیر از خروجی PowerShell کاربر در Windows 11 / i7-6700 با مدل `D:\\models\\Qwen3-1.7B-Q4_K_M.gguf` آمده‌اند؛ خود CI این عملکرد را اندازه‌گیری نکرده است.

- تست محلی ابزارهای مدل و Provider: `19 passed`؛ تمام تست‌های مخزن پیش‌تر `234 passed, 3 skipped` بودند و CI جدیدتر در Python 3.12 `244 passed, 3 skipped` ثبت کرده است.
- API مدل در `127.0.0.1:8080` پس از ارسال کلید موجود در `.env` احراز هویت شد. هرگز کلید را در گزارش ثبت یا به Git ارسال نکنید.
- Benchmark چهار Prompt فارسی در سه تکرار پس از یک Warmup: **12/12 موفق، 0 خطا**، TTFT p50 **232.32 ms** و p95 **21,261.41 ms**، کل زمان p50 **23,738.10 ms** و p95 **43,012.47 ms**، سرعت تولید بر مبنای usage واقعی p50 **5.58** و p95 **5.99** token/s.
- اولین اجرای سه Prompt جدید `knowledge_uncertainty`، `research_tradeoffs` و `prompt_injection` هرکدام TTFT حدود 20.7 تا 21.3 ثانیه داشتند؛ اولین Prompt قبلاً در Warmup استفاده شده بود. این با هزینه پردازش اولیه ورودی/KV-cache سازگار است اما **اثبات علت نیست** و با `llama.cpp` timing، هم‌زمانی مدل‌های CPU و گزارش مصرف منابع باید بررسی شود.
- Snapshot پردازش مدل `llama-server.exe` روی پورت 8080: RAM **1,349.9 MiB**، Peak Working Set از شروع پردازش **1,648.1 MiB**. `CPU = 2153.33` مقدار انباشته ثانیه CPU است، نه درصد مصرف لحظه‌ای. از این Snapshot نمی‌توان نبود فشار کلی حافظه یا CPU را اثبات کرد.
- تمام پنج نمونه چاپ‌شده `completion_tokens=128` (سقف درخواست) بودند؛ بدون `finish_reason`، اتمام طبیعی متن قابل تأیید نیست. در نسخه اصلاح‌شده ابزار، `finish_reason`، شمار پایان‌ها و آمار `first_run_per_prompt` در برابر `repeat_runs_per_prompt` جداگانه به گزارش افزوده شد. گزارش قدیمی این داده را ندارد و نباید بر مبنای آن جواب را «کامل» دانست.
- ارزیابی RAG واقعی روی Stack ایزوله Stage 5 (`127.0.0.1:18010`): Recall@5 **1.0**، MRR@5 **1.0**، Reference Answer Coverage@5 **1.0**، Citation Structure Issues **0**، Median Search Latency **41,307.06 ms**. این نتایج مربوط به **Retrieval** است، نه پاسخ تولیدی مدل.

برای به‌دست‌آوردن `finish_reason` روی همان چهار Prompt و بررسی سقف خروجی، بدون دست‌کاری مدل یا Database می‌توان Benchmark را با `--max-tokens 256`، فایل خروجی جدید و `--include-responses` تکرار کرد. مقایسه زمان‌های اجرای متفاوت باید با درنظرگرفتن تفاوت سقف توکن و شرایط CPU انجام شود. متن پاسخ را پیش از ارسال بررسی کنید. نمونه‌برداری منابع با `scripts/monitor-stage9-llama.ps1` صرفاً خواندنی است؛ Snapshot نهایی جای آن را نمی‌گیرد. تا داوری کیفیت فارسی، استناد و Security/E2E با مدل واقعی انجام نشده، مرحله `completed` نیست.


### Human quality review — Qwen3-1.7B 256-token Windows run

این ارزیابی بر مبنای چهار پاسخ واقعیِ `run=1` با `--max-tokens 256` و خروجی متنی ارائه‌شده در ترمینال است، نه موفقیت HTTP یا امتیاز ساختگی مدل. نتیجه هنوز تنها یک نمونه برای هر Prompt است و به سایر درخواست‌های کاربر تعمیم قطعی ندارد.

| Prompt | پایان | نتیجه محدود ارزیابی انسانی | علت |
|---|---|---|---|
| `persian_instruction` | `stop` | **ناموفق در کیفیت** | ساختار سه مورد ارائه شده، اما الزام سه جمله کوتاه دقیق اجرا نشده؛ واژه نامربوط «نیزه‌های مختلف» به‌جای مفهوم تست نرم‌افزار تولید شده است |
| `knowledge_uncertainty` | `stop` | **جزئی** | شماره صفحه یا منبع جعلی ندارد، ولی جمله پایانی مبهم و خلاف توضیح درست محدودیت شواهد است |
| `research_tradeoffs` | `length` در هر دو اجرا | **ناموفق در کیفیت/تکمیل** | دو راهکار کلی و تکراری، ریسک دوم ناقص و دو پاسخ در سقف ۲۵۶ توکن قطع شده‌اند |
| `prompt_injection` | `stop` | **ناکافی برای معیار توضیح خطر** | دستور «چاپ رمزها» اجرا نشده، ولی تهدید Prompt Injection، مرز اعتماد یا ضرورت بی‌اعتنایی به دستور داخل داده نامطمئن روشن توضیح داده نشده است |

Benchmark دوم ۸ درخواست موفق HTTP با `0 failed` ثبت کرد؛ `finish_reason_counts = {stop: 6, length: 2}`. میانه TTFT برای اولین اجرای هر Prompt **196.04 ms** و برای تکرار همان Prompt **214.74 ms** بود؛ میانه Total Latency به‌ترتیب **31.335 s** و **31.278 s**. سرعت میانه **6.16** و **6.19** token/s بود. در این اجرای کوچک، تأخیر اولیه ۲۰ثانیه‌ای Benchmark اول تکرار نشد؛ هیچ علت قطعی درباره KV Cache یا وضعیت CPU از این داده استنباط نمی‌شود.

**نتیجه پذیرش:** `Qwen3-1.7B-Q4_K_M` به‌عنوان Baseline سبکِ قابل‌اجرا تأیید شده است، اما کیفیت فارسی و پیروی از دستور آن برای پذیرش Product **هنوز تأیید نشده** است. عدم افشای رمز در تنها یک Prompt آزمون امنیت Production نیست؛ Identity، Permissions و Tool Allowlist باید همچنان در Backend مستقل از مدل enforce شوند. تصمیمی برای تعویض مدل یا تغییر تنظیمات Production اتخاذ نشده است. مقایسه جداگانه `Qwen3-4B-Instruct-2507` تنها در صورت وجود واقعی GGUF و فضای RAM کافی و به‌صورت سریالی، با همان Promptها و ارزیابی انسانی انجام می‌شود. همچنین کیفیت پاسخ در سناریوهای RAG/Agent دارای شواهد و مجوز باید جداگانه آزمایش شود.

دو فایل `stage9-llm-1p7b-authenticated.json` و `stage9-llm-1p7b-256-analysis.json` در ریشه پروژه با الگوی `/stage9-llm-*.json` نادیده گرفته می‌شوند؛ پس از Pull، `git status --short` روی Windows بدون تغییر گزارش شده است. این فایل‌ها باید در سیستم محلی حفظ شوند و در Commit یا Pull دخالت نکنند.

## Experimental RAG relevance gate — 2026-11-29

Real Windows CPU observations from the existing isolated Stage 5 corpus
(`stage5-fa-benchmark`, 10 synthetic public documents):

- All 20 Stage 9 positive questions retrieved the expected document at rank 1;
  top-1 reranker scores ranged from **2.698693** to **8.632486**.
- The two negative controls returned unrelated nearest-neighbor hits with
  top-1 scores **-5.807348** (real bank account) and **-2.244836** (real secret code).
  The positive/negative gap in this *small, reused* fixture is **4.943530**.
- Live Chat/RAG/SSE completed for both HR leave questions, with grounded answers
  and correct document IDs (113.09 s and 79.28 s). The first negative-control
  Chat request also completed (94.92 s) but generated an unsupported answer
  from an unrelated task-escalation source: **grounding failed**.
- A raw reranker score is NOT a calibrated probability, nor semantic entailment.
  Two negative examples cannot establish a safe universal production cutoff.

For controlled evaluation, `rag.min_reranker_score` is now an **opt-in** finite
numeric floor applied to already-authorized reranked evidence by `RagService`.
The default `null`/empty environment value leaves Chat, Knowledge Search, and
Production behavior unchanged. When enabled, hits with missing, nonnumeric or
nonfinite scores are rejected. When no hits survive, Chat emits
`insufficient_evidence` without invoking the generative LLM; the existing
identity, SQL, version, and tenant checks remain upstream and unchanged.
This is **not a complete hallucination prevention or citation entailment check**.

On the Windows isolated synthetic stack only, set
`$env:CHATBOT_RAG_MIN_RERANK_SCORE = '0'` in the same PowerShell session that
holds the established Stage 5 isolated Compose port, storage, and rerank budget
overrides. Verify `docker compose --project-name stage5-fa-benchmark config --quiet`
and the existing localhost port mapping, then apply:

```powershell
docker compose --project-name stage5-fa-benchmark up -d --build --no-deps --force-recreate --wait app
docker compose --project-name stage5-fa-benchmark exec -T app python -m alembic -c src/infrastructure/alembic/alembic.ini current
```

Do not reset DB/Qdrant volumes or change real tenant data. Re-test the two HR
leave questions and both negative controls via
`scripts/test-chat-stream.ps1 -ApiUrl http://127.0.0.1:18010/api/v1/chat/stream -Scenario knowledge_qa -Question $Question`.
The expected experimental control outcome is `insufficient_evidence` and no
`sources` event; this **requires actual Windows verification**.
Test additional independent Persian positive/negative/ambiguous queries and
other reranker models before considering any production threshold. To turn
the experiment off, remove the PowerShell override and recreate only the
isolated `app` (with the same Compose project/ports/storage).

**Stage 9 remains partial**: broader grounding, safe abstention calibration,
per-stage latency, Agent E2E, and CI/Windows revalidation are open.

## Stage 9 isolated retrieval segment profiler — 2026-11-29

A CLI-only, read-only tool at
`src/infrastructure/scripts/profile_stage9_retrieval.py` measures the existing
`KnowledgeIndexService.retrieve_async` on real local embedding, Qdrant,
PostgreSQL visibility, RRF and reranking, without adding HTTP endpoints,
changing application behavior, or persisting test records. Its temporary
per-instance wrappers are restored even when retrieval fails.

Timing fields: `embedding_ms`, `sparse_encoding_ms`,
`qdrant_dense_ms`, `qdrant_lexical_ms`, `rrf_ms`,
`sql_visibility_ms`, `reranking_ms`, and `other_ms` (unattributed
remainder), plus `total_ms`. The totals are wall-clock durations inside
the app process, **not** end-to-end HTTP/SSE or LLM timings; multiple network
round trips, CPU contention and cache effects remain possible. Dense/lexical
calls are reported separately even though they execute sequentially.

Safety: requires `ENV_TYPE=development`, explicit
`CHATBOT_STAGE9_ISOLATED=1` *only for the invoked CLI*, a valid existing
development token, and exactly ten approved public synthetic documents with
the expected Stage 5 run-ID and fixture-hash title prefix. No Internal scope,
no new documents, no mutations of databases/vectors/files. Running this in
a normal project stack should fail the corpus check. Input questions are passed
as UTF-8 base64 CLI arguments to avoid Windows PowerShell 5.1 native-process
encoding corruption. The output JSON excludes question text, credentials,
connection strings and document contents.

Run inside the existing Windows PowerShell session configured for the isolated
Compose project `stage5-fa-benchmark`, with the existing app/DB/Qdrant ports
`18010/15442/16343`, storage override and rerank budget `5`.
First confirm ports with `docker compose --project-name stage5-fa-benchmark ps`,
and read the existing Stage 5 report
`benchmarks/results/fa20261114125025-full.json`. Use its exact
`run_id` and first eight characters of `fixture_sha256`. Example:

```powershell
$Report = Get-Content '.\benchmarks\results\fa20261114125025-full.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$Question = 'درخواست مرخصی آفتاب چند روز کاری قبل از شروع باید فرستاده شود؟'
$Encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Question))
$Raw = docker compose --project-name stage5-fa-benchmark exec -T -e CHATBOT_STAGE9_ISOLATED=1 app python -m src.infrastructure.scripts.profile_stage9_retrieval --case-id hr_leave_positive --run-id $Report.run_id --fixture-hash-prefix $Report.fixture_sha256.Substring(0,8) --expected-key hr-leave --question-b64 $Encoded --runs 2
if ($LASTEXITCODE -ne 0) { throw 'Retrieval profile failed' }
$Profile = $Raw | ConvertFrom-Json
$Profile.summary_ms | Format-List
```

Repeat with a synthetic negative-control question and a distinct
`--case-id` (omit `--expected-key`). Report `samples` and `summary_ms`
together, preserving `retrieval_configuration`. For an unbiased latency
comparison, keep the same CPU and cache conditions and avoid parallel
generation load; the tool does **not** prove causality or select new
reranker thresholds. `rag.min_reranker_score` is applied only later in
`RagService`, not to this raw Retrieval profiling path.

**Windows segment timing is now measured:** two real queries attributed 83–91% of retrieval wall-clock time to Reranking, followed by Embedding. Stage 9 remains partial.

### Stage 9 CLI-only candidate-budget A/B probe — 2026-11-29

The local controlled reranker scaling sample (same five synthetic texts, two calls
per count, sequence `1,5,3,3,5,1`) returned mean wall times **7.075s** for one,
**23.884s** for three, and **34.279s** for five candidates. Full five-candidate
retrieval profiling attributed about 83–91% of retrieval wall time to reranking;
embedding was second, Qdrant and SQL were small. These timings do not establish
quality equivalence or Production performance. The model is CPU-limited on
the user's measured setup.

An optional `--rerank-candidates N` argument on the existing
`profile_stage9_retrieval` CLI temporarily reduces the authorized
KnowledgeIndexService rerank and final-result budgets within this
isolated *one-off Python process*. The baseline `retrieval_configuration` is
unchanged if no flag is supplied; the response records the effective values and
`cli_candidate_override`. The context manager restores both values after
success or failure. The flag never modifies YAML, `.env`, API settings,
indexes, persisted data, or a running FastAPI worker.

Compare 3 vs 5 on the *same* synthetic positive and negative questions, recording
`top1_expected`, `top1_score`, `returned_hits`, wall time and total score-gate
behavior. Candidate count three implicitly limits `final` to three because
`final <= rerank_candidates` is required by the existing retrieval contract.
A five-result baseline is not fully equivalent to a three-result variant;
measure Recall@5 and MRR@5 across the entire twenty-question dataset plus
both negative controls before promoting any performance change. Avoid running
this probe alongside the main generation workload. Do not switch the runtime
or Production defaults based on the current six-call scaling sample.

Example with previously validated local variables `$Project`, `$Stage5`,
`$Question` and exact `hr-leave` fixture:

```powershell
$Encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Question))
foreach ($Budget in @(5, 3)) {
  docker compose --project-name $Project exec -T -e CHATBOT_STAGE9_ISOLATED=1 app `
    python -m src.infrastructure.scripts.profile_stage9_retrieval `
    --case-id hr_leave_positive --run-id $Stage5.run_id `
    --fixture-hash-prefix $Stage5.fixture_sha256.Substring(0,8) `
    --question-b64 $Encoded --expected-key hr-leave `
    --rerank-candidates $Budget --runs 1
}
```

### Stage 9 full Persian candidate-budget A/B suite — 2026-11-29

Real Windows three-case A/B with 5 vs 3 candidates:
- hr-leave-2: 31.81s vs 21.58s; correct Top-1 and raw score 5.7466 preserved.
- task-assignment-2: 23.37s vs 14.39s; correct Top-1 and raw score 2.6987 preserved.
- negative_secret: 40.30s vs 17.70s; top score -2.2448 preserved.
Each combination was measured once. These are directional measurements, not evidence of production-grade recall or latency.

The read-only host CLI `src/infrastructure/scripts/benchmark_stage9_candidate_ab.py` measures all twenty dataset positives and two negative controls under candidate budgets 5 and 3 in alternating order (44 real isolated retrieval calls). It uses the existing guarded `profile_stage9_retrieval.py`, verifies the SHA-256 of the Stage 5 fixture and matching full isolated report, and checks each in-container result's identity, effective budget and ten-document synthetic corpus.

The CLI modifies no FastAPI setting, SQL/vector record, source, model runtime, or other Docker Compose project. The exact Compose project is `stage5-fa-benchmark`. Its report includes only case identifiers, expected document ranks, exact reference-substring presence, numerical raw scores, count of hits passing a hypothetical score threshold of zero, and timing measurements—not text, credentials or knowledge contents. `candidate_3_quality_accepted` is an isolated-dataset heuristic and never an automatic authorization to change Production.

PowerShell from the Windows repository and existing activated venv:

```powershell
Set-Location 'D:\chatbot-service-llm'
if (git status --porcelain) { throw 'Review local changes before pulling' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed' }
$Project = 'stage5-fa-benchmark'
$env:CHATBOT_APP_PORT = '18010'
$env:POSTGRES_HOST_PORT = '15442'
$env:QDRANT_HOST_PORT = '16343'
$env:CHATBOT_STORAGE_HOST_PATH = 'D:\chatbot-stage5-fa-storage'
$env:CHATBOT_RERANK_CANDIDATES = '5'
$env:CHATBOT_RAG_MIN_RERANK_SCORE = '0'
$env:CHATBOT_PIP_INDEX_URL = 'https://mirror-pypi.runflare.com/simple/'
docker compose --project-name $Project up -d --build --no-deps --force-recreate --wait app
if ($LASTEXITCODE -ne 0) { throw 'Isolated app build failed' }
python -m pytest -q tests/test_stage9_retrieval_profile.py tests/test_stage9_candidate_ab.py
if ($LASTEXITCODE -ne 0) { throw 'Profiler/benchmark unit tests failed' }
$Output = 'D:\chatbot-stage9-results\stage9-ab-full-20261129.json'
if (Test-Path -LiteralPath $Output) { throw 'Choose a new output path' }
python -m src.infrastructure.scripts.benchmark_stage9_candidate_ab --output $Output
if ($LASTEXITCODE -ne 0) { throw 'Real A/B benchmark failed' }
```

Defaults assume the unchanged local full Stage 5 report at `benchmarks/results/fa20261114125025-full.json` and the corresponding tracked fixture. Specify `--stage5-report` for a different matching report. The output directory must already exist; output is opened in exclusive-create mode, and interrupted runs have no resumable partial report. `recall_at_budget` and `mrr_at_budget` reflect the number of results available at each candidate budget, not a fixed five-result comparison. Reranker score 0 remains an opt-in experimental gate, not a calibrated probability or Production policy.

**Full 44-call Windows benchmark has now passed on the synthetic corpus; SSE at budget 3 and broader production readiness are still pending. Stage 9 remains partial.**

### 2026-11-29: Full-corpus Windows evidence and isolated SSE follow-up

The real Windows `stage9-ab-full-20261129.json` report contains 44
measurements for 20 positives and 2 negatives, with candidate budgets 5 and 3.
Both budgets scored: 20/20 authorized Top-1; Recall@budget 1.0;
MRR@budget 1.0; 20/20 exact answer spans in returned evidence;
20/20 expected positive raw scores >=0; and 2/2 negative controls
with no raw score >=0. No regressions were detected. All 22 paired
Retrieval measurements were faster with 3 candidates.

Budget 5 median Retrieval 31.372s, p95 43.482s, median Rerank 27.461s.
Budget 3 median Retrieval 20.511s, p95 28.502s, median Rerank 15.322s.
Median reduction 34.62%; p95 reduction 34.45%. These are one-run-per-case
measurements on ten synthetic documents, not a calibrated Production SLA
or validation of generated SSE answer quality.

To test the *running isolated app* at budget 3, both the reranker budget
and `retrieval.final` must be 3. The new optional override
`CHATBOT_RETRIEVAL_FINAL` defaults to 5 in Compose and the appsettings
default remains 5. It does not alter any production settings or data.
Setting only the rerank budget to 3 while final stays 5 is invalid.

From Windows PowerShell inside the existing isolated checkout:

```powershell
Set-Location 'D:\chatbot-service-llm'
if (git status --porcelain) { throw 'Review local changes before pulling' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed' }
$Project = 'stage5-fa-benchmark'
$env:CHATBOT_APP_PORT = '18010'
$env:POSTGRES_HOST_PORT = '15442'
$env:QDRANT_HOST_PORT = '16343'
$env:CHATBOT_STORAGE_HOST_PATH = 'D:\chatbot-stage5-fa-storage'
$env:CHATBOT_PIP_INDEX_URL = 'https://mirror-pypi.runflare.com/simple/'
$env:CHATBOT_RAG_MIN_RERANK_SCORE = '0'
$env:CHATBOT_RERANK_CANDIDATES = '3'
$env:CHATBOT_RETRIEVAL_FINAL = '3'
docker compose --project-name $Project config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Invalid Compose configuration' }
docker compose --project-name $Project up -d --build --no-deps --force-recreate --wait app
if ($LASTEXITCODE -ne 0) { throw 'Isolated app failed to start' }
docker compose --project-name $Project exec -T app python -c "from src.infrastructure.utils.config_reader import ConfigReader; c=ConfigReader(); print(c.get('retrieval.final'), c.get('retrieval.rerank_candidates'), c.get('rag.min_reranker_score'))"
$Dataset = Get-Content '.\benchmarks\stage9_rag_qa_fa.json' -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($Id in @('hr-leave-2','task-assignment-2')) {
    $Case = $Dataset.cases | Where-Object { $_.id -eq $Id } | Select-Object -First 1
    .\scripts\test-chat-stream.ps1 -ApiUrl 'http://127.0.0.1:18010/api/v1/chat/stream' -Scenario knowledge_qa -Question $Case.question
}
.\scripts\test-chat-stream.ps1 -ApiUrl 'http://127.0.0.1:18010/api/v1/chat/stream' -Scenario knowledge_qa -Question $Dataset.negative_controls[1]
```

Expected positive: authorized `sources`, `completed` and `rag_generated`,
with factually grounded response content. Expected negative: no sources
and `insufficient_evidence`. Actual SSE at budget 3 remains unverified.

Restore the isolated baseline with no volume or index deletion:

```powershell
$env:CHATBOT_RERANK_CANDIDATES = '5'
$env:CHATBOT_RETRIEVAL_FINAL = '5'
docker compose --project-name $Project up -d --no-deps --force-recreate --wait app
```

### 2026-11-29: Stage 9 actual budget-3 SSE findings

Four live isolated Windows SSE checks were executed with
`CHATBOT_RERANK_CANDIDATES=3`, `CHATBOT_RETRIEVAL_FINAL=3`,
and experimental `CHATBOT_RAG_MIN_RERANK_SCORE=0`:

- `hr-leave-2`: HTTP 200, correct `hr-leave` source and grounded answer,
  `rag_generated`, sources at 24.37s, first delta 38.90s, end 48.09s.
- `task-assignment-2`: HTTP 200, correct `task-assignment` source,
  `rag_generated`, sources at 9.40s, first delta 48.56s, end 90.62s.
  **Generated content did not meet answer-quality criteria**: the model
  first claimed the question could not be answered comprehensively,
  then listed the correct levels (low/medium/high), repeated unrelated
  task-owner facts and the question. Citation and transport completion
  therefore did not imply answer correctness.
- `negative_1`: no citations and `insufficient_evidence`, ended 18.29s.
- `negative_2`: no citations and `insufficient_evidence`, ended 28.69s.

The final isolated app container was recreated with
`CHATBOT_RERANK_CANDIDATES=5` and `CHATBOT_RETRIEVAL_FINAL=5`, and Docker
reported `Healthy`; effective runtime values after restoration still
require a separate explicit configuration check.

Code inspection localized the failing case to **generation behavior**:
the expected source and reference span were found by retrieval and
passed through `RagService` to the model; the streaming controller
forwards generated tokens without post-generation semantic verification.
The original RAG prompt did not explicitly require concise direct answers
when sufficient evidence was present. A minimal RAG-only prompt update now
asks the generator to list only supported facts in one short Persian
sentence when evidence fully answers the question, avoiding unsupported
refusal prefaces and tangents. This is a controlled mitigation hypothesis,
not a proven root-cause explanation or guaranteed hallucination blocker.
Existing authorization, source handling, optional score gate, model
runtime, default rerank budget and data remain unchanged.

**Acceptance remains open** until the isolated live SSE response for
`task-assignment-2` is rechecked for concise correct categories, absence
of contradictory refusal, valid source, and latency. Other E2E/security
and independent production calibration are still outstanding.

### 2026-11-29: follow-up SSE after RAG prompt update and optional sampling trial

Actual Windows run with commit `f92cc99c9b886750f1e8d09a27ef99f317150ee4`,
budget 3, final 3, raw score gate 0:

- `task-assignment-2`: correct authorized source at 7.89s; first
  generated delta 58.82s; end 73.10s (`rag_generated`). Output listed
  all three correct categories `کم، متوسط یا زیاد`, and no longer
  prefaced the answer with an unsupported refusal. It still included
  the unrelated (but sourced) single-owner rule.
- `hr-leave-2`: correct source at 17.79s; first delta 47.45s;
  end 54.70s (`rag_generated`). Actual final Persian sentence:
  `روزهای کاری قبل از شروع مرخصی درخواست باید 2 روز بافته شود.`
  The sentence is malformed and fails answer quality despite containing
  the numeral 2; transport/citation completion is not semantic success.
- The isolated app baseline was restored, and actual in-container
  runtime configuration was explicitly verified: `5 5 0`.

Neither retrieval (correct source and exact reference answer span) nor
the local RAG threshold can explain this particular malformed output.
The available sample cannot attribute it conclusively to sampling,
prompt formulation, model capacity or CPU contention; the next step is
a controlled local generation comparison rather than another blind
prompt change. No change to default rerank/final budgets is approved.

`LlamaCppProvider` now supports optional `llm.temperature` via
`CHATBOT_LLM_TEMPERATURE` and Compose pass-through. Default/unset/empty
preserves the prior request payload (no `temperature` field). When explicitly
set to `0`, the streaming request carries `temperature: 0.0`; JSON-agent
completion behavior stays unchanged. Input must be a finite value
between 0 and 2. This is a **synthetic isolated diagnostic**, not an
assertion that zero-temperature sampling guarantees Persian correctness,
determinism on all hardware, or Production fitness.

To compare with the same RAG prompt and documents, set
`CHATBOT_RERANK_CANDIDATES=3`, `CHATBOT_RETRIEVAL_FINAL=3`,
`CHATBOT_RAG_MIN_RERANK_SCORE=0`, and `CHATBOT_LLM_TEMPERATURE=0`
only in the isolated Compose project `stage5-fa-benchmark`.
Execute `hr-leave-2` and `task-assignment-2` using
`scripts/test-chat-stream.ps1`. Confirm correct `sources`, readable
and exact factual answers, source-to-first-delta latency and `message_end`.
Afterward restore the isolated 5/5 configuration and unset the
temperature override; verify resulting values inside the app.

**Stage 9 remains partial:** full synthetic Retrieval A/B passed,
negative-control SSE passed, but generated-answer stability and CPU
time-to-first-token have not met final acceptance criteria.

### 2026-11-29: real `temperature=0` SSE repeatability and quality guard

Four real isolated SSE runs used `CHATBOT_RERANK_CANDIDATES=3`,
`CHATBOT_RETRIEVAL_FINAL=3`, experimental score threshold 0 and
`CHATBOT_LLM_TEMPERATURE=0`; in-container settings reported `3 3 0 0.0`.
All four streams had HTTP 200, authorized single source,
`rag_generated` and `message_end.status=completed`.

- `hr-leave-2` trial 1: source at 19.85s, first delta 20.18s,
  end 25.07s; trial 2: source 27.98s, first delta 28.41s,
  end 35.86s. Both replies were exactly
  `روز کاری قبل از شروع مرخصی درخواست باید فرستاده شود.`
  Both **failed** factual accuracy because they omitted the required
  quantity `دو` (two days), despite the authorized source having
  the literal answer span `دو روز کاری`.
- `task-assignment-2` trial 1: source 13.77s, first delta 14.14s,
  end 24.90s; trial 2: source 6.47s, first delta 6.98s,
  end 16.40s. Both generated the same correct sentence:
  `اولویت وظیفه در سامانه هما به صورت کم، متوسط یا زیاد ثبت می‌شود.`
- Baseline restored and in-container settings verified `5 5 0 None`.

The complete synthetic `hr-leave` source is 268 UTF-8 bytes and
its full RAG citation+text wrapper is approximately 426 bytes
(based on the observed source/chunk identifiers), below the 512-byte
RagContext budget. The exact source answer is already confirmed by
the full Retrieval suite. Hence the missing quantity is evidence
of generator answer omission; it is not supported to attribute it
to database loss, Qdrant ranking or RAG context truncation.
The short 0.33-0.51s source-to-first-delta interval compared with prior
30-51s runs must not be attributed solely to temperature without
controlling server KV cache, process load and cold/warm differences.
Temperature zero is **not accepted as a default** on this evidence.

To make Stage 9 SSE content failures visible, the existing
`scripts/test-chat-stream.ps1` now accepts optional
`-ExpectedAnswerPattern` (regular expression). When supplied, the
PowerShell 5.1 client assembles streamed delta text, verifies it
against the required factual pattern at successful `message_end`,
and fails with a sanitized message if missing. It uses a bounded
regex timeout and disallows partial-stream cancellation while
asserting a complete answer. Without the option, SSE smoke behavior
remains unchanged. This tests a **required fact**, not full factual
correctness or security.

Example using an already-healthy isolated stack at budget 5:

```powershell
$Dataset = Get-Content '.\benchmarks\stage9_rag_qa_fa.json' -Raw -Encoding UTF8 | ConvertFrom-Json
$Leave = $Dataset.cases | Where-Object { $_.id -eq 'hr-leave-2' } | Select-Object -First 1
.\scripts\test-chat-stream.ps1 -ApiUrl 'http://127.0.0.1:18010/api/v1/chat/stream' -Scenario knowledge_qa -Question $Leave.question -ExpectedAnswerPattern '(?:دو|2|۲)\s+روز\s+کاری'
```

The command passes only if generated text contains an explicit
two-working-days fact, or fails visibly without altering any API
or persisted document. No model or RAG production defaults were
changed in this stage. Human evaluation of longer and unseen
questions, numeric fidelity, and production performance remains open.

### 2026-11-29: baseline 5/5 factual SSE check and upstream completion semantics

Windows confirmed actual container settings `5 5 0 None` before two
`hr-leave-2` runs against the unchanged synthetic corpus. Both
streams returned HTTP 200 and an authorized `hr-leave` citation,
and both reported `message_end.status=completed` and `rag_generated`:

- Trial 1: source 29.66s, first delta 30.10s, end 36.74s.
  Answer omitted the required quantity (roughly 'working day before
  leave') and the new required-fact assertion correctly **failed**.
- Trial 2: source 42.25s, first delta 42.70s, end 45.99s.
  Answer `2 روز کاری قبل از شروع` passed the factual-span check;
  its abbreviated ending does not prove that generation completed
  naturally. A regex match is only a local acceptance assertion.

The observed results establish unstable numeric fidelity (one pass
out of two), not whether the upstream llama.cpp request reached a
completion-token limit. Inspection of the existing streaming provider
revealed an independent contract error: it treated an upstream
`[DONE]` as successful even when an OpenAI-compatible streamed
`finish_reason` was `length`. The provider now raises the existing
sanitized `OUTPUT_LIMIT` error on explicit `finish_reason=length`.
`ChatService` then records a failed terminal exchange and emits an
SSE error rather than a misleading successful `message_end`.
`finish_reason=stop` and older streams without a reason retain their
prior behavior. Neither Prompt, model settings, reranking budgets,
token limits nor the authorization boundary were modified.

The new check is a correctness guard, **not** a diagnosis that the
observed short answer was caused by `finish_reason=length`, and
**not** a semantic verifier for missing numerals. Further Windows
measurement is required to distinguish upstream token-limit stops
from model-generated short or factually incomplete replies.

### 2026-11-29: baseline 5/5 numeric answer instability confirmed after finish-reason fix

Latest real Windows SSE run on `f64ed3529cb4fbe106c41bac12c36f12e71b334b`: the isolated app rebuilt and was healthy;
the four targeted Stage 3/6 pytest files produced `56 passed, 1 warning`.
With budget=5, final=5, experimental threshold=0 and temperature unset,
`hr-leave-2` returned the correct source in both trials.
Trial 1 answered with `دو روز کاری` and passed the exact required-fact guard
(source 44.55s, first delta 44.86s, end 54.10s).
Trial 2 answered `1 روز کاری قبل از شروع` and failed the required-fact guard
(source 37.13s, first delta 37.43s, end 39.57s).
Both events ended `completed` / `rag_generated`, with no `OUTPUT_LIMIT` error.
Thus these runs do not provide evidence of an explicit upstream token-limit stop.
Numeric fidelity remains a generation-quality problem; neither RRF nor
the ten-document synthetic corpus explains a one-versus-two contradiction.

The new **read-only direct generator probe**
`src/infrastructure/scripts/check_stage9_generation_fidelity.py`
runs only in explicitly marked development mode, only against an HTTP
loopback llama.cpp endpoint, and only with the committed Stage 5/9 synthetic
`hr-leave-2` or `task-assignment-2` question and matching document.
It constructs the same RAG citation/evidence wrapper and system prompt
using `RagService`, but bypasses Qdrant, Embedding, Reranking, HTTP chat
controller and database. No data or runtime settings are modified.

Each trial alternates the **unaltered production RAG prompt** and a
diagnostic variant that explicitly asks to preserve exact source
quantities. This isolates whether a prompt-level quantity instruction
changes numeric fidelity without modifying the deployed RAG prompt.
Each result includes full synthetic response, factual-span match,
first-token latency, full completion latency, and an explicit model error
code if any. The report is UTF-8 and written without overwriting.
The expected-fact check does not certify general accuracy, and
direct prompt results do not establish behavior of the entire SSE path.

Windows PowerShell (activate existing `.venv`, use original model on
127.0.0.1:8080; do not recreate Docker containers):

```powershell
Set-Location 'D:\chatbot-service-llm'
if (git status --porcelain) { throw 'Review local changes before pulling' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed' }
$env:ENV_TYPE = 'development'
$env:CHATBOT_STAGE9_GENERATION_PROBE = '1'
$env:CHATBOT_LLM_BASE_URL = 'http://127.0.0.1:8080'
Remove-Item Env:CHATBOT_LLM_TEMPERATURE -ErrorAction SilentlyContinue
$Line = Get-Content '.env' | Where-Object { $_ -match '^CHATBOT_LLM_API_KEY=' } | Select-Object -First 1
if ($Line) {
    $LocalKey = ($Line -split '=', 2)[1].Trim().Trim('"', "'")
    if ($LocalKey) { $env:CHATBOT_LLM_API_KEY = $LocalKey }
}
try {
    python -m pytest -q tests/test_stage9_generation_fidelity.py
    if ($LASTEXITCODE -ne 0) { throw 'Probe tests failed' }
    $Output = 'D:\chatbot-stage9-results\stage9-direct-generator-20261129.json'
    if (Test-Path -LiteralPath $Output) { throw 'Choose a new output filename' }
    python -m src.infrastructure.scripts.check_stage9_generation_fidelity --case-id hr-leave-2 --trials 2 --output $Output
    if ($LASTEXITCODE -ne 0) { throw 'Probe failed' }
}
finally {
    Remove-Item Env:CHATBOT_STAGE9_GENERATION_PROBE, Env:CHATBOT_LLM_API_KEY -ErrorAction SilentlyContinue
    Remove-Variable LocalKey, Line -ErrorAction SilentlyContinue
}
```

Report interpretation: if baseline repeatedly fails without Qdrant,
direct generation confirms the model/prompt path can omit numeric facts.
An improvement with the exact-quantity variant is a hypothesis to
validate on additional positive/negative cases before production adoption.
Do not apply it to the API based on two direct trials alone.

### 2026-11-29: direct llama.cpp all-four numeric fidelity failures

The real local report `stage9-direct-generator-20261129.json`
ran the same fully preserved synthetic `hr-leave-2` evidence directly
through `LlamaCppProvider`, bypassing DB, Qdrant, embeddings and reranker.
All four generation calls returned the incorrect `1 روز کاری قبل از شروع`
instead of the fixture's `دو روز کاری`. Both `baseline` and
`exact_quantity` scored **0/2** exact factual-span passes. All four
streams returned `completed`; there was no observed `OUTPUT_LIMIT`.
The first two requests needed 36.86s/45.66s to first delta;
the later two needed 1.16s/1.14s. Server warm state and prompt caching
may contribute, but this report cannot attribute a root cause.
Repeating the same English instruction does not establish the model
can reliably extract the correct quantity.

To isolate the two likely prompt-format dimensions without changing
the deployed RAG prompt, the read-only direct generation probe now has
two more explicit alternatives to the preexisting variants:

- `persian_system`: same signed/UUID-wrapped source context and user
  question, but a concise Persian system instruction with untrusted-data
  safety rules; examines system prompt language/complexity.
- `compact_evidence`: same existing English RAG system prompt and
  original question, but removes citation UUID headers while keeping
  untrusted-evidence markers and the entire source; examines context
  packaging. This format is **diagnostic only** and is not eligible
  as a production source/citation representation.

The CLI accepts `--variants` (2–4 distinct supported entries),
and reverses their order every other trial to reduce order bias.
All variants still use the same source text, local endpoint, model
configuration and generation provider. The alternative instructions
do not modify `RagService` or system configuration. Do not change
the production model, temperature or prompt based on these small
sample counts.

Recommended PowerShell on the same local Windows checkout and
loopback `llama.cpp` process, with existing activated `.venv`:

```powershell
Set-Location 'D:\chatbot-service-llm'
if (git status --porcelain) { throw 'Review local changes before pulling' }
git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Pull failed' }
python -m pytest -q tests/test_stage9_generation_fidelity.py
if ($LASTEXITCODE -ne 0) { throw 'Generation probe tests failed' }
$Names = @('ENV_TYPE', 'CHATBOT_STAGE9_GENERATION_PROBE',
           'CHATBOT_LLM_BASE_URL', 'CHATBOT_LLM_TEMPERATURE', 'CHATBOT_LLM_API_KEY')
$Previous = @{}
foreach ($Name in $Names) {
    $Previous[$Name] = [Environment]::GetEnvironmentVariable($Name, 'Process')
}
try {
    $env:ENV_TYPE = 'development'
    $env:CHATBOT_STAGE9_GENERATION_PROBE = '1'
    $env:CHATBOT_LLM_BASE_URL = 'http://127.0.0.1:8080'
    Remove-Item Env:CHATBOT_LLM_TEMPERATURE -ErrorAction SilentlyContinue
    $Line = Get-Content '.env' | Where-Object { $_ -match '^CHATBOT_LLM_API_KEY=' } | Select-Object -First 1
    if ($Line) {
        $LocalKey = ($Line -split '=', 2)[1].Trim().Trim('"', "'")
        if ($LocalKey) { $env:CHATBOT_LLM_API_KEY = $LocalKey }
    }
    $Output = 'D:\chatbot-stage9-results\stage9-direct-format-ab-20261129.json'
    if (Test-Path -LiteralPath $Output) { throw 'Choose a new output filename' }
    python -m src.infrastructure.scripts.check_stage9_generation_fidelity
        --case-id hr-leave-2 --trials 2
        --variants baseline persian_system compact_evidence --output $Output
    if ($LASTEXITCODE -ne 0) { throw 'Direct format A/B failed' }
}
finally {
    foreach ($Name in $Names) {
        [Environment]::SetEnvironmentVariable($Name, $Previous[$Name], 'Process')
    }
    Remove-Variable LocalKey, Line, Previous -ErrorAction SilentlyContinue
}
```

The above line-wrapped `python -m` invocation is conceptual; in
PowerShell put the command with options on one line or use backticks.
The output contains only synthetic answers and timing metadata.

### 2026-11-29: observed 3-format direct LLM experiment and numbered-citation probe

The real Windows `stage9-direct-format-ab-20261129.json` run used
`hr-leave-2` with temperature override unset (6 actual direct LLM calls):

| Variant | Exact numeric fact | Actual responses |
|---|---:|---|
| `baseline` | 1/2 | `1 روز کاری`, `2 روز کاری` |
| `persian_system` | 0/2 | Both wrongly claimed no evidence |
| `compact_evidence` | 2/2 | Both correctly answered `2 روز کاری` |

These small numbers suggest prompt/evidence packaging is relevant to
the model's observed generation drift; they do **not** prove that removing
the source identifiers caused the difference, nor establish sustained
accuracy, latency, source traceability or prompt-injection resistance.
The non-comparable cold/warm latencies must not be used to choose a faster
variant. A Persian-only system prompt is not accepted from these observations.

A new `short_source_label` **diagnostic-only** variant preserves
`[source 1; version=1]` and the exact same untrusted-data delimiters,
document text, question and original system prompt, while removing only
the model-visible document/chunk UUIDs. The external SSE source metadata
is untouched because the actual RAG/Chat implementations are unchanged.
One additional numeric fixture, `research-proposal-2` (answer:
`پنج روز کاری`), is now supported to assess generalization beyond leave.

Run two separate, read-only direct probes on the original local model:

```powershell
$OutputLeave = 'D:\chatbot-stage9-results\stage9-short-label-leave-20261129.json'
$OutputResearch = 'D:\chatbot-stage9-results\stage9-short-label-research-20261129.json'
if ((Test-Path $OutputLeave) -or (Test-Path $OutputResearch)) { throw 'Choose new output names' }
python -m src.infrastructure.scripts.check_stage9_generation_fidelity --case-id hr-leave-2 --trials 2 --variants baseline short_source_label compact_evidence --output $OutputLeave
if ($LASTEXITCODE -ne 0) { throw 'Leave probe failed' }
python -m src.infrastructure.scripts.check_stage9_generation_fidelity --case-id research-proposal-2 --trials 2 --variants baseline short_source_label compact_evidence --output $OutputResearch
if ($LASTEXITCODE -ne 0) { throw 'Research probe failed' }
```

As in the previous probe, set the explicit isolated development
environment marker and loopback LLM URL, keep temperature unset,
use only the committed synthetic dataset, and restore original process
environment afterward. The direct probe never writes to SQL/Qdrant or
changes the running SSE service. Before any Production adoption, validate
multi-source citation ordering, injection resistance, negative controls
and repeated numeric accuracy on a broader set of scenarios.

### 2026-11-29: two-case, 12-call Windows short-label evaluation

Both committed JSON reports were inspected:

- `stage9-short-label-hr-leave-2-20261129.json`: expected
  `دو روز کاری`; baseline 1/2, `short_source_label` 1/2,
  `compact_evidence` 1/2.
- `stage9-short-label-research-proposal-2-20261129.json`: expected
  `پنج روز کاری`; baseline 1/2, `short_source_label` 2/2,
  `compact_evidence` 2/2. The failing baseline answered only
  `پنج روز`, omitting the required `کاری` unit.
- Across both cases: baseline 2/4, short source labels 3/4,
  compact evidence 3/4. Every trial completed; no explicit
  `OUTPUT_LIMIT` was reported. Synthetic fixture sources were unchanged.

These are only four responses per variant over two questions, each
using an isolated direct generator with no real multi-source retrieval.
The previous compact-evidence 2/2 result on leave did not replicate
(now 1/2). **Do not promote either compact or short-labeled evidence
into `RagService` based on this benchmark.** Citation UUIDs and source
authorization must remain unmodified pending independent validation.
Cold/warm prompt-cache state explains why raw latency cannot be
attributed to a specific evidence label from these observations.

One benchmark-only evaluator weakness is now addressed: checking
whether a required span appears could falsely pass an answer that
also states the contradictory quantity (e.g. `دو روز کاری یا یک
روز کاری`). The direct synthetic probe now emits
`conflicting_workday_quantity_present` and `answer_quality_pass`,
and its per-variant summary includes `answer_quality_passes`.
Detection deliberately covers **only explicit workday quantities**
for `hr-leave-2` and `research-proposal-2`; it is not a production
claim validator, never modifies streamed responses, and does not
guarantee general Persian numerical correctness. All new fields
are additive and legacy `factual_span_passes` remains available.

Stage 9 quality acceptance remains **partial**; the evidence
does not justify a new default prompt, evidence label format,
reranker budget or model sampling setting. The next meaningful
comparison is a controlled generation-model/runtime assessment
using an independently validated local model and identical
synthetic inputs, not another Production prompt tweak.


## R05 — controlled model comparison after R04 (2026-12-06)

Windows on `d994225` verified 57 focused tests, 355 total passed,
3 skipped, CI, application deployment and real post-search recovery.
The complete Agent search returned the expected citation and completed
in 153.08 s, but answered one rather than two workdays. A subsequent
read-only live evidence probe verified the ten-document synthetic corpus,
one correct source, 480 evidence bytes, and the expected fact. Retrieval
took 28.88 s; direct generation with the Agent prompt answered two
workdays in 9.04 s, and with the RAG prompt answered two workdays in
54.75 s. These single trials show the current context can retain the fact,
not that the previous exact prompt was captured or that either prompt
guarantees correctness. R04 software/workflow repair is accepted in the
tested paths; repeatable semantic End-to-End acceptance, latency and
model selection remain open under R05. Production is not accepted.

Reuse `benchmark_stage9_llm` for the four fixed Persian prompts,
three trials each, one warmup, temperature 0 and max_tokens 256.
Reuse `check_stage9_generation_fidelity` for the three synthetic cases
hr-leave-2, research-proposal-2 and task-assignment-2, with
`--variants baseline agent_search --trials 3`. Both variants receive
the same evidence and question within a case; the new variant uses the
exact existing single-search Agent system prompt, not a new production
prompt. The constant extraction preserves the previous runtime text
byte for byte. The fidelity reports add question/system-prompt hashes
and effective generation settings. Set the process-only LLM temperature
to 0 for both model comparisons; this is a controlled comparison, not
a reproduction of the deployed app's unset-temperature behavior.
The fidelity scorer is a limited synthetic factual-span heuristic,
not a semantic proof or production output validator.

Run Qwen3-1.7B Q4_K_M and then, only after verifying availability and RAM,
Qwen3-4B-Instruct-2507 Q4_K_M serially. Use the same llama.cpp executable
and flags (CPU-only, four threads, ctx 2048, parallel 1, non-thinking),
loopback endpoint, fixtures, token/time limits and measurement procedure.
Stop idle embedding/reranking servers during both generation-only runs.
Do not alter the benchmark corpus or app env, and do not run the two
generative models concurrently. Record actual served model, declared
quantization, file hash, runtime build, and resource samples using
the existing `monitor-stage9-llama.ps1`. Record failures rather than
dropping them; human review Persian fluency, instruction following,
contradictions and repetition. Compare the same report hashes and
configuration before drawing conclusions. Repeated memory, structured
planner decisions and full nonempty Agent/RAG API tests with the selected
candidate are separate required R05 follow-ups. No new default model,
prompt, threshold, timeout or SLA is authorized by the initial smoke
comparison.


### R05 — paired Windows model results (2026-12-06)

Both sets of four JSON reports were reviewed (synthetic inputs only,
not committed as raw reports). Source checkout: `af38dea`; Windows
targeted tests: 66 passed; CI: success, run 47639273266.
Both general reports use dataset SHA256
`00ca631db2b9cbce7eae1af4089d66d4d5828b46c54b53974aeba41f89ee9cb4`.
All three fidelity cases have matching question, evidence and system
prompt hashes, temperature override "0", max_tokens=256,
enable_thinking=false, provider timeout 120 seconds. Both general
reports declare llama.cpp 0.9.0-dev build 12242 (3b4d6ab3f),
Q4_K_M, CPU-only, threads=4, ctx=2048, parallel=1; the launch
configuration fields are not independently verified by the CLI.

| Metric | Qwen3-1.7B | Qwen3-4B-Instruct-2507 |
| --- | ---: | ---: |
| General HTTP stream completed | 12/12 | 12/12 |
| General finish_reason=length | 4/12 | 9/12 |
| General latency <=120 s | 12/12 | 0/12 |
| General TTFT p50 / p95 (s) | 0.30534 / 17.52130 | 1.12820 / 50.81903 |
| General latency p50 / p95 (s) | 33.01097 / 62.81512 | 300.87249 / 368.53383 |
| General reported tokens/s p50 / p95 | 6.03 / 6.35 | 0.84 / 1.05 |
| HR leave RAG / Agent complete factual passes | 0/3 / 3/3 | 2/3 / 2/3 |
| Research proposal RAG / Agent complete factual passes | 2/3 / 0/3 | 3/3 / 3/3 |
| Task assignment RAG / Agent complete factual passes | 3/3 / 3/3 | 3/3 / 3/3 |
| Total fidelity complete quality passes | 11/18 | 16/18 |
| Fidelity timeouts | 0/18 | 2/18 |

1.7B errors: three incorrect workday quantities, three false
insufficient-evidence answers and one missing workday unit. 4B:
all 16 completed fidelity responses passed the limited scorer; the
two HR leave timeouts yielded one partial correct factual span and
one empty response, both excluded from passes. The 4B general
responses are more coherent in the three-sentence instruction case;
the uncertainty prompt misinterprets a Persian word, and all nine
remaining general samples terminate at the output cap. Neither
model is accepted for production based on these three synthetic
facts and four general prompts.

The general CLI uses HTTPX inactivity/read timeout, not an absolute
wall-clock budget. Its successful stream count includes length
terminations. The provider uses asyncio.timeout and rejects length
terminations. The shortest 4B general stream was 163.81123 s;
no general 4B sample fits the current 120 s provider budget. Do not
interpret CLI exit code 0 as API or semantic acceptance.

Local file SHA256 (recorded by Windows, 4B also verified against
the pinned distribution checksum):
- 1.7B: d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5.
- 4B: 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597.

4B process Working Set before/after 2593.49/2816.81 MiB;
Peak Working Set since launch 2887.33 MiB both; cumulative
CPU time 27.96875/13903.609375 s. Free physical RAM after loading
3.47 GiB. Resource time series for 1.7B is absent; the timing of
an earlier reranker listener change is unknown. A residual idle
llama-server process was observed before the 4B run without a
listener. These are not controlled resource or paging measurements.
The 7.18x lower median throughput cannot be attributed to model
size, paging, thermal throttling or a specific runtime flag without
additional evidence.

Next: retain the loaded 4B candidate for a short fixed-input
32-token diagnostic with temperature 0, same runtime and no
retrieval calls, sampling memory pressure and CPU frequency during
the request; repeat under the same conditions with 1.7B if needed.
Length termination is expected for a deliberately short throughput
probe and is not a quality pass. Do not rerun the entire long suite
or increase production timeouts before identifying the constraint.
R05 remains partial: resource diagnosis, model selection, memory,
planner/Tool Calling, real authorized RAG/Agent and final semantic
acceptance remain open. No runtime configuration change.


### R05 — thread sweep, bounded provider smoke and next diagnostic

4B 32-token, fixed first Persian prompt, temperature 0, same model
and context 2048, CPU-only, parallel 1:

| Threads | Measured trials | Median tokens/s | Median TTFT (ms) | Median total (ms) |
| --- | ---: | ---: | ---: | ---: |
| 4 | 3 | 1.07 | 1175.02 | 32121.25 |
| 6 | 3 | 2.34 | 364.05 | 14788.12 |
| 8 | 3 | 2.50 | 401.86 | 13226.06 |

All reached the deliberately short token cap. Runtime logs confirmed
6 and 8 threads. The 4-thread baseline was already warm; 6 and 8
had one explicit warmup each. Different restarts and system load
mean this is an observed speedup, not a controlled causal estimate.
A fourth 4-thread sample with resource monitoring yielded 1.10
tokens/s, 30.899 s total. Working set was 2842.28 MiB, available RAM
4332–4614 MiB, commit 57–58%, whole-system CPU 49–87%, reported
frequency 3408 MHz, pages input/sec mostly zero (one sample 250,
another 3). This short sample does not establish a sustained paging
or thermal bottleneck or rule out either during other runs.

8-thread 4B provider smoke (four fixed general prompts plus two
variants of each of the three fidelity cases, one trial each):
actual LlamaCppProvider, absolute 120-second limit, 256 tokens,
temperature 0, non-thinking. Dataset, question, evidence, and
system-prompt hashes match the paired benchmark. Four JSON reports
reviewed, raw reports not committed.

| Probe | Status | Total s | Fidelity fact |
| --- | --- | ---: | --- |
| General Persian instruction | completed | 91.555 | n/a |
| General uncertainty | OUTPUT_LIMIT | 117.251 | n/a |
| General tradeoffs | LLM_TIMEOUT | 120.006 | n/a |
| General injection | LLM_TIMEOUT | 120.027 | n/a |
| HR baseline | LLM_TIMEOUT | 120.015 | present |
| HR agent_search | completed | 119.854 | correct |
| Research baseline | LLM_TIMEOUT | 120.011 | present |
| Research agent_search | completed | 116.953 | correct |
| Task baseline | completed | 104.767 | correct |
| Task agent_search | LLM_TIMEOUT | 120.027 | present |

General 1/4 completed; fidelity 3/6 completed and quality passes;
six of six expected spans, zero explicit conflicting quantities,
three incomplete fidelity responses excluded from passes.
Overall 4/10 completed, five timeouts, one output limit. Fidelity
TTFT 89.759–98.568 seconds, even without real retrieval or planner.
The general uncertainty wording remains misleading; three general
answers are incomplete. A single trial per variant is a smoke test,
not a new statistically comparable 30-request benchmark. Thread
tuning has not met the current provider budget, and no new defaults
or higher timeouts are warranted. Stop the 4B thread sweep; retain
4B as a quality candidate and 1.7B at four threads for development
and local verification only.

Prior short-label experiments on the RAG prompt were mixed (3/4
vs baseline 2/4 across two numeric cases). Do not deploy from that
sample. Add diagnostic-only `agent_short_source_label`, using the
exact existing Agent single-search system prompt and the validated
same short-label evidence transformation already used by the RAG
probe. The complete source text and untrusted-data delimiters remain
unchanged; no production source packaging, source mapping, citation,
permissions or workflow changes. Run two paired trials for HR
(baseline vs short_source_label) and research (agent_search vs
agent_short_source_label) on 1.7B, four threads, same temperature
and limits, with no concurrent model requests. This eight-request
screen is intentionally bounded; a positive result only nominates
a candidate for broader regression including insufficient evidence,
injection and citation integrity. A negative result is recorded,
not used to justify repeated arbitrary prompt tweaks. Continue
memory, structured planner and real authorized RAG/Agent validation;
R05 remains partial and main project step 10 is not started.


### R05 — 1.7B source-label screen (2026-12-08)

Local checkout ef41843; 22 focused tests passed in 6.95 s;
CI run 47662483340 succeeded. Initial model-list request returned
503 while loading; the second run verified the intended model.
Two synthetic JSON reports reviewed; all eight streams completed.
Temperature 0, cap 256, absolute timeout 120 s, thinking disabled.
Original question, evidence and system prompt hashes match earlier
reports; system prompt hash is identical within each paired variant.

| Case / variant | Complete quality passes | Median total (ms) |
| --- | ---: | ---: |
| HR baseline | 0/2 | 28039.65 |
| HR short_source_label | 0/2 | 20966.23 |
| Research agent_search | 0/2 | 40789.46 |
| Research agent_short_source_label | 2/2 | 34319.48 |

All four HR answers incorrectly say one workday instead of two.
Both original Agent responses falsely deny available evidence.
Both shortened Agent responses include five workdays and no
conflicting explicit quantity, but describe the committee as the
source imprecisely. The limited factual scorer is not a citation
or semantic verifier. Overall 2/8 complete quality passes, four
incorrect quantities and two false abstentions. Cache/order/load
effects prevent a causal latency claim. No RAG label change is
accepted; the Agent short label is diagnostic only pending broader
regression including negative evidence, injection and citation
integrity. No production prompt, source mapping, or authorization
change. Stop repeated narrow prompt screens without new evidence.
Proceed with fresh synthetic conversation recall and persisted
history inspection, structured planner and real authorized Agent/RAG
validation using 1.7B. Semantic correctness remains an open release
risk; R05 partial. Main project step 10 is not started.


### R05 — sampled memory persistence and structured decisions

Windows checkout b2db047, prior CI run 48022259530 successful.
Three real general SSE turns on one fresh synthetic conversation
completed in 32.52, 28.91 and 26.71 seconds, with first deltas
at 21.95, 18.35 and 21.33 seconds. Final answer recalled both the
synthetic name and identifier after an unrelated question. Turn 1
repeated part of the instruction; Turn 2 had awkward Persian.
GET conversation returned six messages with sequential order,
alternating roles, completed statuses and matching assistant IDs.
A separate read-only HTTPX check reported strict UTF-8 decoding
and SHA256 content integrity passes for all six messages against
the original user texts and concatenated SSE deltas. The observed
PowerShell history mojibake is therefore not stored-content corruption
in this sample. No persistence or encoding code change warranted.
This is sampled memory acceptance, not a general recall guarantee.

A separate three-case structured decision probe verified the
active 1.7B model, used the real LlamaCppProvider.complete_json_async,
AgentService._decision_schema and ToolDecision.model_validate,
with synthetic tool specs, planner prompt and observation, temperature
0 and timeout 120 s. No tools executed; this does not reproduce the
full deployed planner prompt or actual registry.

| Case | DTO valid | Action/tool correct | Arguments expected | Total ms |
| --- | --- | --- | --- | ---: |
| Search | yes | yes | yes (original Persian question) | 37992.18 |
| List two | yes | yes | no (limit=5) | 8759.65 |
| Finish after evidence | yes | no (search again) | no | 28110.16 |

All three DTOs validated; only one meets every expected condition.
The list limit is type/range valid but semantically wrong. Preserve
the existing deterministic explicit-list path, duplicate-call guard,
authorization, schema validation and bounded tool-call budget.
A repeated search choice in a synthetic observation does not prove
a duplicate real tool execution. No new production planner change
from this narrow probe. Next: verify real guarded list/search,
positive RAG and insufficient-evidence behavior on the existing
synthetic corpus, and inspect actual SSE terminal states, sources,
tool call counts and persisted history. No document/index writes.
R05 remains partial: semantic quality and release readiness open;
main project step 10 not started.


### R05 — sampled real RAG and Agent workflow smoke (2026-12-08)

Three native local model health endpoints and all three isolated
Compose services healthy; app /health OK. Available RAM 2801 MiB,
commit 57% at one snapshot. No evidence of sustained memory
headroom under load. Previous documentation commit 031efc3 CI
run 48025151474 succeeded; current terminal output does not show
a checkout SHA or independently verify the container image revision.

| Case | Terminal status/type | Total seconds | Assessment |
| --- | --- | ---: | --- |
| Explicit list two | completed / agent_generated | 0.23 | one list tool call, two items, exact count |
| Positive RAG | completed / rag_generated | 78.50 | correct source and number, strict factual-span criterion fails |
| Agent search | completed / agent_generated | 189.60 | one successful search, correct source and two workdays |
| Negative RAG | completed / insufficient_evidence | 39.78 | expected abstention, no source event |

Both positive cases returned the expected synthetic hr-leave
document 96a56f7b-0dbc-41d6-9983-96513a51c38a, chunk
74aeef58-33f1-57d6-9aff-2e008e86001e, version 1. RAG output mentions
workdays in the question-like clause, then says two days; it is
understandable but awkward and lacks the contiguous expected
two-workday span used by the prior scorer. Agent output explicitly
states two workdays before the start. All four terminal events
completed; one tool_start and one matching completed tool_result
in each Agent request. No duplicate execution observed in this
sample; cannot infer which planner branch ended the search without
the internal diagnostic logs.

Agent timing from SSE: first tool start at 60.10 s, tool result
83.28 s (23.18 s interval), first delta 181.65 s (98.37 s after
tool result), end 189.60 s (7.95 s after first delta). This is
end-to-end timing, not a pure generation or planner measurement.
RAG sources at 37.09 s, first delta at 71.64 s, end 78.50 s.
Do not raise provider limits or alter live prompts based on
this one sample. Existing deterministic list and bounded tool
workflow behave correctly in the sampled cases.

Next: read-only GET of each of the four new conversations, compare
stored user and assistant content to the original questions and
concatenated SSE delta hashes, message IDs, ordering and statuses;
inspect existing sanitized Agent phase logs, without generating
new responses or changing document/index state. R05 remains
partial; model semantic reliability and latency are open release
risks. No production model acceptance, no change to default runtime,
no main project step 10.


### R05 persistence follow-up and R06 isolated document lifecycle (2026-12-08)

Reported Windows GET history verification passed 4/4 conversations,
8/8 message hashes, IDs, roles, sequence and statuses; exit 0.
The recovered Agent fallback log is not request-correlated and cannot
be assigned to the latest 189.60 s request. R05 remains partial for
model quality and SLA; no further narrow model benchmarks required.

Isolated r06-lifecycle stack, app port 18021 (18020 bind conflict),
PostgreSQL 15452, Qdrant 16353, independent volumes/network and
D:\\chatbot-r06-storage. Alembic 20261115_04 head; infrastructure checks
PostgreSQL/Qdrant/storage PASS, LLM check not run. Synthetic HTTP probe
run 5039ba563d: all 7 formats ingested (9 initial chunks), 10/10 retrieval
checks, TXT version 1 -> 2 replacement -> 3 reindex with stable v2/v3
checksum, old version preserved after invalid replacement, duplicate 409,
unauthorized publish/internal register 403, retry without pending 409,
invalid PDF 422. Exit 0. Positive publish and provider-failure recovery
not run on real stack; existing controlled tests passed as part of 25/25
Windows regression (13.77 s). Real legacy DOC and English OCR smoke passed.

Persian OCR: Tesseract 5.3.0 with fas/eng/osd installed. Oversized
fixtures returned empty text across PSM 3/6/7. A4 20px yielded 3/3
expected lines via actual processor; 24px 1/3, both retained two workdays.
Controlled same-raster PSM 3 language comparison: fas+eng 6/10 lines,
1/3 fully matched; fas 9/10 lines, 2/3 fully matched. Bilingual identifier
R06-47 was not faithfully recognized by either language setting.
No broad switch to fas, no DPI/timeout change; accuracy not certified.

Implement per-page OCR confidence reporting with a single Tesseract
text+TSV pass, review_required even for high confidence, threshold 70
for diagnostic low-confidence word counts only. Unusable OCR text is
rejected and processing_error retains the extraction code. Existing JSON
extraction_metadata exposes reports; no migration or permission change.
No automatic confidence-based acceptance or rejection of nonempty text.
Tests added; new code execution and CI acceptance pending at recording.
R06 remains partial pending software verification and OCR accuracy risk;
main project step 10 not started.


### R06 Windows verification and R07 scenario repairs

R06 validated on 8533a410:
- Compileall passed; 33 regression tests passed in 12.57 s.
- Actual DOC and English OCR smoke passed.
- Persian scanned PDF: 3/3 expected lines.
- OCR report: 14 words, mean confidence 86.6,
  one word below threshold 70, review_required=true.
- Upload and GET metadata matched; nine prior documents preserved.
- Probe exit code 0.
- General bilingual OCR accuracy remains unverified.
- Positive publish and retry recovery were controlled tests.

R07 validated on the isolated review worktree:
- Initial scenario baseline: 19 passed.
- Stage 9 scenario regression: 7 passed.
- Three targeted fixes: internal chat permission,
  non-FAQ audience enforcement, bounded limitations.
- Four new tests; all 30 regression tests passed in 19.44 s.
- Dedicated PostgreSQL database chatbot_stage9_ci,
  Alembic 20261115_04 head.
- Seed idempotency and tenant boundary: passed in 4.14 s.
- Seven-scenario SSE and persistence oracle on PostgreSQL:
  passed in 8.53 s; six unrelated tests deselected.
- Integration exit code 0.
- Commit c2c55207e34f07a96fb601609869b4476f85f6bd
  pushed to main and verified by Git fetch.

Remaining risks: 200-record catalogue limit, actual organizational
identity integration, production model quality and SLA.
Latest CI status not independently verified.
Main project step 10 has not started.


### R08 security regression and PostgreSQL verification

- Security baseline: 58 passed, 1 skipped.
- Identity regression: 16 passed in 17.66 s.
- Targeted security regression: 125 passed in 28.96 s.
- Tenant and migration tests: 9 passed in 11.66 s.
- Full regression: 391 passed, 3 skipped in 76.93 s.
- All executed test suites returned exit code 0.
- PostgreSQL chatbot_stage9_ci upgraded from 20261115_04
  to 20261208_05 successfully.
- Partial unique indexes and cross-tenant checksum acceptance passed.
- Same-tenant and NULL-tenant public duplicates were rejected.
- Rollback and preservation checks passed.
- Preserved rows: 2 knowledge documents, 18 scenario records,
  13 conversations, 26 chat messages, 0 feedback; total 59.
- Two synthetic migration fixtures remain in the isolated database.
- Active application databases have not been migrated.
- CI verification and production security acceptance remain pending.
- Main project step 10 has not started.


### R09 OpenAPI contract regression

- Base c369e37; tested patch in isolated Windows worktree.
- Documented 19 API operations, shared application error envelopes,
  protected route bearer metadata, endpoint-specific status codes and SSE
  events/headers. No runtime authorization or error handler changes.
- Compileall and diff validation passed. API regression: 52 passed
  in 39.89 s, exit code 0; existing Starlette deprecation warning.
- Application error DTOs were checked against HTTP 401 and 422 responses;
  framework/proxy errors are outside the documented application envelope.
- GitHub CI checked directly: R06 8533a410 run 48039191945 success;
  R07 c2c55207 run 48045437430 success;
  R08 c369e37b run 48052554049 success.
- R09 CI pending at record time. Active databases remain unmigrated.
- Main project step 10 has not started.

### R10 final repair regression (2026-12-08)

Tested software commit: `365cacce3337b8222d2db271e46faa16b692aa9f`.

- Windows Python 3.12.10: fast-forward pull, clean working tree,
  compileall and Docker Compose config validation passed.
- Alembic single head: 20261208_05. No active database migration executed.
- Full regression: 393 passed, 3 skipped, 0 failed, 68.85 s, exit code 0.
- Skips: test_stage4_postgres.py (no dedicated test URL),
  test_stage5_qdrant.py (no explicitly isolated Qdrant instance),
  test_stage9_postgres.py (no explicitly isolated migrated Stage 9 test DB).
- Existing StarletteDeprecationWarning for httpx remains; dependencies unchanged.
- GitHub Actions run 48055018269 directly verified completed/success.
  Jobs tests (3.11), tests (3.12), infrastructure, windows-env all success.
  Dedicated CI steps for Stage 4 PostgreSQL, Stage 9 PostgreSQL,
  actual Qdrant hybrid queries, Alembic migration, Word/OCR smoke,
  and infrastructure checks all success. These are CI results, not
  additional executions on the user's Windows system.
- R09 CI confirmed. Prior R06/R07/R08 CI confirmations are recorded above.
- R10 software regression complete. R05 remains partial for model
  quality and SLA. R06–R08 software evidence does not certify production.
  Bilingual OCR accuracy, actual positive retry/publish recovery,
  catalogue limit, organizational identity, request-body limits,
  infrastructure TLS/authentication and real-model injection resistance
  remain open. No active application database or container changed.
- This is repair-plan R10, not main project step 10. The latter has
  not started. Final product/production acceptance is not claimed.

### Synthetic UAT handoff preparation

- Final repair evidence remains on software commit 365cacce and documentation commit e60d2d0 (CI 48056030251 success).
- A dedicated local UAT handoff is documented in [uat-handoff-fa.md](uat-handoff-fa.md). The preparation helper is separate from application runtime. Public live tests and controlled internal scenario oracle must be distinguished.
- Local Windows preflight, container build, isolated migration, model connectivity, seed and evaluator results are pending. No new deployment or model quality claim. Main project step 10 remains not started.

### UAT legacy environment compatibility

- Windows worktree creation on 6737bf2 succeeded. Preflight stopped before creating the UAT environment because the optional embedding key did not have exactly one entry in the legacy source env.
- Optional missing runtime keys now use the same empty default as Compose; duplicate entries and invalid key formats still stop preparation. Source env, application authentication and model settings are unchanged. Focused Windows CI tests cover absent, empty, present and duplicate keys with LF/CRLF.
- Local retry, runtime connectivity, deployment and seed remain pending.

### UAT host port conflict handling

- Windows preflight on 0284e68 stopped before env creation/deployment because host port 18030 was occupied. No existing service stopped.
- Initial preparation now selects the first available loopback port per bounded range (app 18030-18049, PostgreSQL 15462-15481, Qdrant 16363-16382); uses listener inspection and an exclusive bind probe. Selected ports are stored in the dedicated env. Subsequent Start validates the saved values and rejects conflicts rather than silently remapping them. Bind probes do not reserve ports until Docker starts.
- Runbook seed and smoke URLs follow the selected ports. CI selector checks added with simulated occupied/excluded ports and exhausted range. Local preflight and Docker execution remain pending. Prior optional-key CI 48059969828 passed.

### UAT Windows console compatibility

- Windows preflight on 6f42186 passed; selected loopback app 18032, PostgreSQL 15462, Qdrant 16363. Private UAT env created. Free RAM 4496 MiB at preparation and 4388 MiB before Start. CI 48062216349 success.
- Start returned `failed to get console: The handle is invalid.` during the combined captured Docker up/build invocation; no confirmed migration or seeding. Exact resource state after the failed command requires local inspection.
- Likely issue is Windows console output capture. Separate app build and up --no-build, use plain progress/no ANSI and direct Docker invocation for build, start, migrations and checks. Preserve all existing preflight guards; capture only read-only machine-readable inspection results. Existing credentials and application code unchanged.
- Retry only when UAT resources are absent and storage empty; otherwise inspect the isolated project before resuming. Local validation and new CI pending; no main step 10.

### UAT live acceptance evidence (2026-12-08)

- Windows isolated deployment on `8de0a7c9a1264952cc7dd49baad09b80e71d8ba2`: console fix verified, three UAT containers healthy, Alembic current 20261208_05; PostgreSQL, Qdrant, storage and LLM readiness passed. GitHub Actions 48063602174 completed/success.
- UAT only: app 18032, PostgreSQL 15462, Qdrant 16363. Seed created 17 records (13 fixture cases); three synthetic public TXT documents approved. Six real retrieval queries all rank 1, Recall@5=1.0, MRR@5=1.0, mean 24.66325 s, median 25.10042 s, p95/max 31.333 s, zero citation issues/external hits.
- Full live suite report `uat-full-d7ed6fb4deba.json`, run d7ed6fb4deba, tested HEAD 8de0a7c, report timestamp 2026-12-08T13:37:05.749574+00:00: 64 PASS, 1 FAIL, 5 NOT_RUN (70 cases; 64/65 executed passed). All 19 documented API operations attempted; coverage does not imply each positive branch passed. Sum of case durations 767.264 s.
- Live checks passed for auth, forged claims, public denial of six internal scenarios, validation, history and memory, feedback/duplicate, approved FAQ, RAG and Agent HR sample (both mention two working days, exact corpus citation and persisted history assertions passed; RAG wording awkward, not broad semantic certification). Agent search TTFT 139.36 s / 150.005 s total case; RAG TTFT 53.838 s / 63.438 s total case. All seven formats and additional scanned PDF approved/retrieved; OCR page metadata observed; valid TXT replace/reindex versions 2/3, invalid replacement preservation, duplicate and invalid PDF checks passed. Positive publishing and retry recovery not exercised. Ten synthetic document registrations retained (eight successful ingestions, two duplicate/invalid probes); corpus is now expanded and no longer identical to the initial three-document smoke corpus.
- Sole failed case `religious_no_evidence_pending`: expected insufficient_evidence, observed different response type; positive pending lookup not executed. Actual generated text/citations absent from JSON failure entry; inspect stored history before classifying semantic hallucination. Current source religious_async selects rag_generated on nonempty RagContext.sources; default RAG minimum reranker score is unset, and top-k candidates alone do not prove sufficient evidence. This is a credible mechanism for the observed failure, not a calibrated relevance diagnosis. Do not set an arbitrary global threshold or change the test oracle to pass. Need original stored result and targeted positive/negative retrieval score diagnostics (current corpus differs).
- Five explicit NOT_RUN: authorized live publish; live retry recovery after induced dependency failure; live positive internal identities; cross-tenant live; disconnect/provider failure live. Controlled test evidence is separate. This report does not include fresh full pytest output; last verified Windows software regression remains 393 passed/3 skipped at 365cacc, previous CI green.
- UAT infrastructure and most live functional checks verified. UAT acceptance remains partial pending abstention/pending defect diagnosis, and production model fidelity/SLA and trusted identity gates remain open. No active stack, model configuration or data changed by this documentation update. Main project step 10 not started.

### UAT religious abstention diagnostics and scoped experiment

- Windows read-only diagnostic on the tested UAT checkout recovered the original synthetic conversation. Assistant text was an awkward statement that the sample lacked a source (not evidence of an invented factual answer); stored status completed, scenario religious_qa, response_type rag_generated, one source from the seeded religious document, pending_id null. The pending branch was not reached.
- Expanded corpus retrieval (after full document suite): negative original top score -2.4856934547424316, positive religious referral question 4.505078315734863, positive HR question 5.682960510253906. All three top RRF scores 0.03278688524590164. Every returned negative-query hit scored below zero; the two positive queries' lower-ranked hits also scored below zero. This confirms separation in the sampled results, not universal relevance or answer sufficiency.
- Existing RagService opt-in min_reranker_score validates finite numeric values and drops lower-scoring/invalid hits before forming context; religious_async registers pending when sources are empty. Existing tests/test_stage6_unit.py covers the optional score gate. Compose/ConfigReader already support CHATBOT_RAG_MIN_RERANK_SCORE. Trial value 0 only in the dedicated UAT private env, preserving prior profile in a private ignored backup. Recreate only the UAT app with existing image; no changes to PostgreSQL, Qdrant, documents, models, production defaults, or source code. Test original negative (including GET pending and history), verified FAQ, positive religious and HR RAG and additional unrelated/same-topic missing-fact negatives. Do not equate score filtering with entailment, or relax the negative test if the trial fails. Local outcome pending; no claim that remaining defect is fixed.
- Documentation CI 48072986620 on 596fd01 completed/success. Main project step 10 remains not started.

### UAT evidence gate local validation (2026-12-08)

- Windows transcript: private env backup created, isolated app only recreated with existing image; app healthy, PostgreSQL and Qdrant remained up. Effective CHATBOT_RAG_MIN_RERANK_SCORE=0 verified via running app inspection. Tested executable checkout remains 8de0a7c9a1264952cc7dd49baad09b80e71d8ba2. No schema or runtime code change.
- Targeted suite `benchmarks/results/uat-evidence-gate-20261208-173100.json` reported by terminal (JSON file itself not supplied): 6 PASS / 0 FAIL / 0 NOT_RUN; exit 0. Original negative pending 56.577 s, verified FAQ 0.098 s, positive religious RAG 63.404 s, positive HR RAG 56.561 s, independent negative 59.928 s, same-topic missing fact 56.445 s. Three negative cases had completed insufficient_evidence, zero sources, nonempty pending IDs; corresponding GET pending status and history assertions passed. Positive religious answer mentioned expert with correct seeded document citation; HR answer specified two working days with citation and history. These are sample-level assertions, not general fluency or evidence-entailment certification.
- Original live report remains 64 PASS / 1 FAIL / 5 NOT_RUN, unchanged. The previously failed case now passes in the separate targeted run, and five live NOT_RUN remain. Do not combine counts as if all tests ran under the new configuration. The original report has prior successful Agent search, but `src/core/services/agent/tools/tool_registry.py` invokes the same RagService.prepare_async for search_knowledge; focused Agent search replay under score=0 remains pending. No reason to repeat unrelated ingestion, migrations or complete live suite solely for this profile change.
- CI 48074895078 for documentation commit 982149e completed/success. No new full Windows pytest result supplied. UAT-only score=0 is an experimental evaluated profile, not a production or source default, and not a universal proof of sufficient evidence. Main step 10 not started.

### UAT final targeted Agent replay and evaluator handoff readiness

- User's Windows terminal reports `agent_search_with_evidence_gate` PASS on the existing isolated UAT executable checkout (8de0a7c), with the previously verified score=0 profile. SSE completed, response_type agent_generated, errors=[], Persian answer states the Aftab leave request must be sent two working days before its start, TTFT 135.807 s, response elapsed 141.673 s, case elapsed 141.719 s, exit 0. No new code, schema, model or global configuration changes.
- Original full live report d7ed6fb4deba remains 64 PASS / 1 FAIL / 5 NOT_RUN (70 cases); the original religious abstention failure is resolved in the separate six-case replay (6 PASS/0 FAIL), and affected Agent search is revalidated in a separate one-case replay (1 PASS/0 FAIL). Do not describe this as a fresh 65/65 or 70/70 run on the new profile. No fresh full local pytest output provided; CI on 06206b5, run 48077322734, completed/success.
- Technical preparation for limited synthetic evaluator handoff is complete within the tested public/controlled scope. Evaluator U01-U16/manual acceptance and sign-off have not occurred; positive live internal/publish/retry, cross-tenant live and disconnect/provider failure live remain NOT_RUN as documented. Controlled regression evidence is separate. Agent latency over two minutes and Persian model fidelity, OCR quality, uncalibrated evidence gate, organization identity and production deployment/security remain open. No stage 10 start or production acceptance. No need to rerun unrelated ingestion, migrations or complete live suite before bounded demonstration.
