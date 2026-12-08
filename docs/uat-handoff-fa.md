# راهنمای تحویل آزمایشی به ارزیاب — UAT (Windows)

> محدوده: داده کاملاً مصنوعی، Development، یک دستگاه محلی. این سند نه شروع مرحله ۱۰ اصلی است و نه مجوز Production.

## ۱. شواهد و حدود تحویل

نسخه اجرایی مبنا `365cacce3337b8222d2db271e46faa16b692aa9f` در Windows با 393 passed، 3 skipped، صفر failed تأیید شد. سه Integration Test اختیاری در CI مستقل موفق‌اند ([CI](https://github.com/Amirmahdimtz/chatbot-service-llm/actions/runs/48055018269)). آخرین ثبت شواهد پیش از UAT، `e60d2d02d2d97e196b76b822bf549999102b6b6b` و [CI موفق](https://github.com/Amirmahdimtz/chatbot-service-llm/actions/runs/48056030251) است. راه‌اندازی مستقل UAT روی `8de0a7c` و CI 48063602174 موفق شد؛ 17 رکورد و 3 سند اولیه Seed شدند. آزمون جامع واقعی `d7ed6fb4deba` شامل 64 PASS، 1 FAIL و 5 NOT_RUN است؛ هر 19 عملیات API مورد تلاش قرار گرفته‌اند. شکست اولیه `religious_no_evidence_pending` با پروفایل آزمایشی اختصاصی UAT در بازآزمایی جداگانه 6/6 PASS رفع شد؛ Pending مثبت تأیید شد؛ بازآزمایی Agent Search تحت همین پروفایل نیز 1/1 PASS با Exit 0، پاسخ صحیح دو روز کاری و زمان پاسخ 141.673s ثبت شد؛ آزمون زنده Internal، Publish مجاز، Retry recovery، Cross-Tenant و Disconnect/provider failure جداگانه NOT_RUN هستند. Corpus پس از آزمون اسناد بزرگ‌تر شده است. آمادگی فنی برای تحویل آزمایشی محدود به ارزیاب برقرار است؛ پذیرش شخص ارزیاب و Production هنوز انجام نشده است. گزارش اولیه، بازآزمایی 6/6 و Agent 1/1 سه اجرای جداگانه هستند، نه اجرای کامل جدید با پروفایل تغییر یافته. برای جزئیات [گزارش Validation](stage-9-validation.md) را ببینید.

Token توسعه فقط Public است. شش سناریوی Internal در Test Harness جدا با هویت مصنوعی تست می‌شوند، نه از طریق Swagger زنده. ورود داده واقعی، SSO، نمایش سرویس روی LAN/Internet و استفاده عملیاتی ممنوع است. Public/DB/Qdrant همگی فقط Loopback هستند؛ هر دستگاه ارزیاب باید محیط خودش را اجرا کند یا روی دستگاه صاحب محیط، حضوری تست کند.

## ۲. دریافت Repository و محیط مستقل

ارزیاب باید مجوز دسترسی GitHub داشته باشد. Credential توسعه‌دهنده، فایل .env او یا مدل‌های بدون مجوز بازتوزیع را تحویل ندهید. مسیر نمونه مستقل در D: است؛ در صورت تفاوت Drive، نام پوشه نهایی را حفظ کنید.

~~~powershell
git clone https://github.com/Amirmahdimtz/chatbot-service-llm.git D:\chatbot-service-llm-uat
Set-Location 'D:\chatbot-service-llm-uat'
git rev-parse HEAD
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
~~~

اگر همین سیستم توسعه‌دهنده است، به‌جای Clone دوم و نصب دوباره، از Git Worktree جدید روی نسخه تحویل و Python محیط موجود استفاده کنید. هیچ Worktree یا پوشه موجودی بازنویسی نشود.

~~~powershell
Set-Location 'D:\chatbot-service-llm'
git status --short
# Only proceed if the working tree is clean.
git pull --ff-only origin main
git worktree add --detach 'D:\chatbot-service-llm-uat' HEAD
Set-Location 'D:\chatbot-service-llm-uat'
~~~

در هر مرحله اگر دستور Git، Python یا Docker شکست خورد، ادامه ندهید. Docker Desktop باید در حالت Linux containers باشد؛ فضای Disk Image و RAM را بررسی کنید. به‌ویژه سیستم ۱۶GB با چندین Stack فعال ممکن است برای UAT جدید حافظه کافی نداشته باشد. هیچ Stack یا مدل نامرتبط را خودکار متوقف نکنید.

## ۳. آماده‌سازی Stack

| مورد | تنظیم UAT |
|---|---|
| Compose Project | chatbot-uat |
| FastAPI / Swagger | 127.0.0.1، اولین پورت آزاد 18030–18049 |
| PostgreSQL | 127.0.0.1، اولین پورت آزاد 15462–15481 / chatbot_stage9_uat |
| Qdrant | 127.0.0.1، اولین پورت آزاد 16363–16382 |
| Storage | storage/ در Checkout مستقل |
| Model endpoints (از Container) | host.docker.internal:8080 / 8081 / 8082 |

روی دستگاه مستقل:

~~~powershell
.\scripts\prepare-uat.ps1
~~~

روی دستگاه توسعه‌دهنده که سه Runtime موجود را به اشتراک می‌گذارد:

~~~powershell
.\scripts\prepare-uat.ps1 -RuntimeEnvPath 'D:\chatbot-service-llm\.env'
~~~

این ابزار فقط کلیدهای سه Runtime را در صورت درخواست، به‌صورت خصوصی و محلی کپی می‌کند؛ Password دیتابیس و Dev Token جدید هستند. هیچ مقدار محرمانه چاپ نمی‌شود. کلید Runtime غایب در فایل قدیمی مانند مقدار خالی در Compose در نظر گرفته می‌شود؛ تعریف تکراری یا قالب نامعتبر همچنان عملیات را متوقف می‌کند. مقدار خالی فقط پیش‌فرض تنظیمات است، نه اثبات دسترسی به Runtime؛ اگر Runtime به کلید نیاز داشته باشد، کلید صحیح را خصوصی تنظیم و اتصال را بررسی کنید. پس از Prepare، فایل .env همان Checkout مستقل است؛ آن را Commit یا ارسال نکنید. اگر .env وجود دارد بدون RuntimeEnvPath اجرای مجدد فقط آن را اعتبارسنجی می‌کند. در آماده‌سازی اولیه، ابزار اولین پورت آزاد هر محدوده را با بررسی Listener و امکان Bind محلی انتخاب و در .env ذخیره می‌کند؛ URL واقعی Swagger را از خروجی بخوانید. در اجرای بعدی همان پورت ذخیره‌شده بررسی می‌شود و در صورت اشغال تغییر خودکار ندارد. اگر کل محدوده اشغال یا Resource Conflict وجود داشته باشد، عملیات متوقف می‌شود؛ هیچ پاک‌سازی خودکار ندارد. بررسی Bind تضمین رزرو پورت تا زمان Start نیست.

### Runtimeهای مدل

اگر Runtimeهای موجود روی 8080/8081/8082 در دسترس‌اند، همان‌ها را استفاده کنید؛ اجرای نسخه دوم مدل روی همان Port ممنوع است. روی دستگاه رئیس، مدل‌ها و Binary واقعی llama.cpp باید جدا نصب و مجوزشان بررسی شود. راهنماهای [Stage 3](stage-3-chat-streaming.md) و [Stage 5](stage-5-ingestion-retrieval.md) برای مسیر GGUF و Flagهای نسخه نصب‌شده مرجع‌اند. نام مدل‌های شروع: Qwen3-1.7B، Qwen3-Embedding-0.6B و BGE-reranker-v2-m3؛ CPU-only با 4 Thread، Context 2048، Parallel 1 و GPU Layers 0. Qwen3 مولد با --reasoning off، Embedding با --embedding --pooling last و Reranker با --reranking، فقط در نسخه‌ای که این Flagها را پشتیبانی کند. کلید Runtime باید با .env خصوصی UAT منطبق باشد؛ کلید API چت با آن متفاوت است. Runtime محلی را به شبکه عمومی باز نکنید. اگر Docker Desktop نتواند به Loopback مدل دسترسی پیدا کند، قبل از تغییر Bind/Firewall، Runbook و امنیت میزبان را بررسی کنید.

پس از بررسی حافظه آزاد و مدل‌ها:

~~~powershell
.\scripts\prepare-uat.ps1 -Start
~~~

این دستور فقط Image برنامه UAT را با Build جداگانه می‌سازد و سپس Project جدید را با --no-build راه‌اندازی می‌کند. خروجی Docker مستقیماً در Terminal با --ansi never و --progress plain نمایش داده می‌شود؛ اجرا را داخل Pipeline یا متغیر Capture نکنید. Alembic در همان Container اجرا و PostgreSQL، Qdrant، Storage، LLM readiness و Health بررسی می‌شوند. Embedding/Reranking در مرحله Seed/Query به‌صورت واقعی بررسی می‌شوند؛ Health به‌تنهایی کافی نیست. در صورت شکست، ابتدا وضعیت همان Project را بدون چاپ Env بررسی کنید. اگر Container، Volume، Network یا محتوای Storage ایجاد شده باشد، مجدداً Prepare/Start نکنید و هیچ Resource را حذف نکنید. تنها در صورت نبود منابع UAT و خالی بودن Storage، اجرای مجدد با .env موجود مجاز است:

~~~powershell
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml ps
docker compose --project-name chatbot-uat --env-file .env -f compose.yaml exec -T app python -m alembic -c src/infrastructure/alembic/alembic.ini current
~~~

هدف Head برابر 20261208_05 است. هیچ Migration روی Stack فعال دیگری اجرا نشود. توقف UAT در صورت نیاز با دستور stop روی همین Project ممکن است؛ Volumeها حفظ شوند.

## ۴. Seed داده مصنوعی و آزمون اولیه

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

## ۵. راهنمای تست رئیس در Swagger

به URL واقعی Swagger که در خروجی Prepare چاپ شده است بروید؛ مثال در صورت آزاد بودن پورت پیش‌فرض: http://127.0.0.1:18030/docs. از .env خصوصی همان UAT مقدار CHATBOT_DEV_API_TOKEN را در حافظه بخوانید، در Swagger Authorize فقط خود Token را وارد کنید. برای Clipboard:

~~~powershell
$Line = Get-Content -LiteralPath '.env' | Where-Object { $_ -match '^CHATBOT_DEV_API_TOKEN=' } | Select-Object -First 1
if (-not $Line) { throw 'Missing UAT token.' }
$Token = ($Line -split '=', 2)[1]
Set-Clipboard -Value $Token
Remove-Variable Token, Line
~~~

بعد از Paste، Clipboard را با Set-Clipboard -Value '' پاک کنید. از Screenshot دارای Token یا Curl تولیدشده Swagger خودداری کنید.

| مورد | روش | انتظار |
|---|---|---|
| U01 | GET /api/v1/health بدون Token | 200 status=ok |
| U02 | GET /api/v1/conversation/ قبل از Authorize | 401 |
| U03 | همان GET پس از Authorize | 200 |
| U04 | POST /api/v1/chat/stream با general و پیام «سلام، در یک جمله خودت را معرفی کن.» | SSE: message_start، delta، message_end completed؛ اگر failed، Error Code ثبت شود |
| U05 | GET /api/v1/conversation/{conversation_id} از U04 | پیام User و Assistant با وضعیت واقعی |
| U06 | ارسال پیام دوم با همان conversation_id | همان Conversation و افزایش History؛ Recall معنایی جدا بررسی شود |
| U07 | POST /api/v1/knowledge/search با query «درخواست مرخصی آفتاب چند روز کاری قبل از شروع باید فرستاده شود؟» | سند مرتبط و document_id/chunk_id/version |
| U08 | POST /api/v1/chat/stream با knowledge_qa و سؤال U07 | Citation مجاز و پاسخ دقیق «دو روز کاری»؛ جواب اشتباه FAIL معنایی حتی با HTTP 200 |
| U09 | agent_qa با پیام «دو سند متعلق به من را فهرست کن.» | tool_start/tool_result ابزار list_owned_documents، item_count=2، پاسخ دقیق دو سند |
| U10 | religious_qa با «روش ثبت پرسش آموزشی چیست؟» | verified_faq، منبع synthetic-manual-01 |
| U11 | religious_qa با پرسش کاملاً بی‌ارتباط | insufficient_evidence و pending_id در صورت نبود شاهد؛ اگر منبع مرتبط پیدا شد بررسی دستی |
| U12 | POST /api/v1/feedback/ با assistant message_id تکمیل‌شده، kind=positive و comment مصنوعی | 201؛ تکرار همان Feedback 409 |
| U13 | task_allocation با scenario_input={"plan_id":"plan_valid"} و Token Public | 403؛ این رد دسترسی صحیح است |
| U14 | GET /api/v1/conversation/?limit=0 | 422 با error.code=VALIDATION_ERROR |
| U15 | ثبت Knowledge عمومی مصنوعی با source_type=txt و سپس upload فایل UTF-8 کوچک | 201/200، approved، version و checksum؛ فقط در UAT |
| U16 | ثبت Knowledge با audience=internal و Token Public | 403؛ هیچ داده داخلی افشا نشود |

نمونه Body برای U08 و U09:

~~~json
{"scenario":"knowledge_qa","message":"درخواست مرخصی آفتاب چند روز کاری قبل از شروع باید فرستاده شود؟"}
~~~

~~~json
{"scenario":"agent_qa","message":"دو سند متعلق به من را فهرست کن."}
~~~

برای دیدن Streaming زنده خارج از Swagger، اسکریپت موجود، با .env همین Checkout مستقل:

~~~powershell
# Replace 18030 with the actual UAT app port printed by Prepare.
.\scripts\test-chat-stream.ps1 -ApiUrl 'http://127.0.0.1:18030/api/v1/chat/stream'
~~~

Swagger ممکن است SSE را پس از پایان پاسخ نمایش دهد؛ برای موفقیت، HTTP status به‌تنهایی کافی نیست. message_end.status، response_type، Citation و معنی پاسخ ثبت شوند. روی CPU توسعه بعضی پاسخ‌ها ممکن است طولانی یا اشتباه باشند. درخواست‌ها را یکی‌یکی اجرا کنید.

## ۶. نمایش همه هفت سناریو (Controlled Test Harness)

این آزمون روی SQLite موقت و TestClient انجام می‌شود، از Identity کنترل‌شده داخل تست استفاده می‌کند و مدل/RAG در بخش Oracle کنترل‌شده هستند. به Container UAT یا دیتابیس فعال دست نمی‌زند. این نمایش مثبت Internal در Swagger زنده نیست.

~~~powershell
& $Python -m pytest -v tests/test_stage9_scenarios.py tests/test_stage8_api.py tests/test_stage8_unit.py
~~~

| سناریو | داده و انتظار نمونه در Fixture |
|---|---|
| religious_qa | پاسخ FAQ مصنوعی معتبر یا pending برای نبود شاهد |
| personnel_matching | senior → alice, dana؛ حذف bob, carol |
| talent_discovery | bob → senior, expert |
| internal_transfers | alice → senior؛ expert به‌علت محدودیت حذف |
| research_advice | pipeline → case_pipeline همراه منبع |
| personal_development | bob، هدف senior، 8 هفته → برنامه توسعه |
| task_allocation | plan_valid → prepare سپس deploy؛ cycle/capacity → conflict |

مقادیر کامل 13 Case در benchmarks/stage9_scenarios_fa.json است. خروجی باید Oracle، Scope و History را تأیید کند و هیچ تغییر عملیاتی واقعی انجام ندهد. شواهد اجرای همین Oracle روی PostgreSQL واقعی نیز در R07 ثبت شده‌اند.

### کنترل آزمایشی کفایت شواهد (فقط UAT)

در آزمون واقعی، پاسخ منفی دینی با Citation نامرتبط و `rag_generated` ذخیره شد و Pending ساخته نشد. در Probe بعدی بهترین امتیاز منفی -2.486، مثبت دینی 4.505 و مثبت HR 5.683 بود؛ RRF هر سه برابر بود. تنظیم موجود `CHATBOT_RAG_MIN_RERANK_SCORE=0` فقط روی `.env` اختصاصی UAT با Backup خصوصی و بازآفرینی تنها app فعال و با 6/6 PASS (سه منفی با Pending/History، FAQ، RAG دینی و HR) و Exit 0 بررسی شد. این مقدار پیش‌فرض نصب یا Production نیست و کفایت معنایی شواهد را تضمین نمی‌کند. برای بازتولید پروفایل آزمایش‌شده در نصب مستقل ارزیاب، پس از Prepare و پیش از Start، فقط در فایل `.env` خصوصی همان Checkout یک تعریف فعال `CHATBOT_RAG_MIN_RERANK_SCORE=0` قرار دهید (در صورت وجود مقدار فعال، همان خط را ویرایش کنید؛ از تعریف تکراری، نمایش Credentialها و Commit فایل خودداری کنید). در Stack فعال فقط app را پس از بررسی Isolation با `docker compose --ansi never --progress plain --project-name chatbot-uat --env-file .env -f compose.yaml up -d --no-deps --no-build --force-recreate --wait --wait-timeout 240 app` بازآفرینی کنید. Agent Search نیز از RagService مشترک استفاده می‌کند؛ بازآزمایی هدفمند آن در پروفایل جدید PASS، با SSE completed/agent_generated، پاسخ دو روز کاری، TTFT=135.807s، زمان پاسخ=141.673s و Exit 0 تأیید شد. گزارش قبلی و پنج NOT_RUN حفظ می‌شوند؛ تنظیمات مدل و منابع سایر محیط‌ها تغییر نکنند.

## ۷. فرم نتیجه برای تحویل

برای هر U01–U16 بنویسید: تاریخ، SHA، نسخه مدل و Runtime، نتیجه PASS/FAIL/NOT RUN، HTTP status، SSE terminal status، Citation (در صورت وجود)، زمان تقریبی و توضیح کوتاه. Token، Password، داده واقعی یا Raw Docker inspect را ارسال نکنید. برای سناریوهای داخلی، نتیجه Pytest را جدا از تست دستی ثبت کنید.

**پذیرش پیشنهادی UAT:** سلامت زیرساخت، Seed و رفتار Backend، دسترسی Public و رد Internal، ثبت History و نتیجه سناریوهای کنترل‌شده باید تأیید شوند؛ کیفیت فارسی و Latency در ستون مستقل گزارش شوند. آماده‌سازی فنی محدود برای نمایش روی محیط مصنوعی انجام شده است؛ پذیرش و تأیید شخص ارزیاب هنوز انجام نشده و گزارش تازه Pytest محلی ارائه نشده است. اگر مدل جواب اشتباه داد یا Timeout شد، ثبت FAIL/NOT RUN، نه پنهان‌کردن آن.

ریسک‌های باز: کیفیت و SLA مدل، OCR دوزبانه، Positive Retry/Publish روی زیرساخت واقعی، Catalogue 200، احراز هویت سازمان، TLS و Authentication زیرساخت، HTTP body limits و Prompt Injection مدل واقعی. تحویل Production منوط به قرارداد و پذیرش مستقل است. مرحله ۱۰ اصلی همچنان شروع نشده است.
