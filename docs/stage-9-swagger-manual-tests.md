# تست دستی سرویس در Swagger UI — محیط Development

**محدوده:** فقط تست دستی پس از پایان مرحله ۹؛ شروع مرحله ۱۰ نیست.
**امنیت:** استفاده از داده ساختگی، توکن Development و سرویس متصل به loopback.
Swagger در این پروژه ابزار تست API است، نه یک رابط چت با نمایش زنده توکن‌ها.

## پیش‌نیاز

در Windows PowerShell، ابتدا Stack و پورت واقعی را بررسی کنید:

```powershell
Set-Location 'D:\chatbot-service-llm'
docker compose --project-name stage5-fa-benchmark ps
docker compose --project-name stage5-fa-benchmark port app 8000
Invoke-RestMethod 'http://127.0.0.1:18010/api/v1/health'
```

در آخرین خروجی کاربر، Stack مجزای `stage5-fa-benchmark` روی
`127.0.0.1:18010` و PostgreSQL/Qdrant همراه آن `healthy` بوده است.
اگر پورت متفاوت شد، URL واقعی را جایگزین کنید. Swagger:
`http://127.0.0.1:18010/docs`، OpenAPI JSON:
`http://127.0.0.1:18010/openapi.json`.
این URL به‌دلیل loopback فقط برای همین دستگاه مناسب است.

برای مشاهده دکمه **Authorize** لازم است Image جدید برنامه پس از Commit
مربوط به Swagger ساخته و روی Stack آزمایشی اجرا شود. قبل از Build از
تطابق کانفیگ Compose با همین Stack و پورت موجود مطمئن شوید؛ اگر
Compose و Stack موجود مطابق نیستند، آن را Recreate نکنید.

## احراز هویت Swagger

تنها توکن API در متغیر `CHATBOT_DEV_API_TOKEN` داخل `.env` خصوصی
و تنظیمات Container قرار دارد. آن را با `CHATBOT_LLM_API_KEY` اشتباه
نگیرید. مقدار توکن را در Chat، Terminal log، Screenshot یا GitHub قرار
ندهید. از فایل محلی خود توکن را در حافظه بخوانید و موقتاً داخل Clipboard
قرار دهید:

```powershell
$Line = Get-Content -LiteralPath '.env' |
    Where-Object { $_ -match '^CHATBOT_DEV_API_TOKEN=' } |
    Select-Object -First 1
if (-not $Line) { throw 'Development API token not set in .env' }
$DevToken = ($Line -split '=', 2)[1].Trim().Trim('"', "'")
if ($DevToken.Length -lt 32) { throw 'Development API token is invalid' }
Set-Clipboard -Value $DevToken
Remove-Variable DevToken, Line -ErrorAction SilentlyContinue
```

در Swagger دکمه `Authorize` را فشار دهید، **فقط Token بدون کلمه
`Bearer`** را Paste و `Authorize` کنید. Swagger به‌صورت خودکار
`Authorization: Bearer <token>` اضافه می‌کند. پس از استفاده Clipboard
را پاک کنید: `Set-Clipboard -Value ''`. Authorization فقط مختص
Development است؛ Identity داخلی Production عمداً `fail-closed` باقی می‌ماند.

## ترتیب آزمون

1. **Liveness (بدون توکن)**: `GET /api/v1/health`، گزینه `Try it out`
   و `Execute`. انتظار `200` و `{"status":"ok"}`؛ این فقط سلامت
   Process را نشان می‌دهد، نه مدل و DB.
2. **Conversation listing**: `GET /api/v1/conversation/`، بعد از
   `Authorize`. انتظار `200` و فهرست `items` (ممکن است خالی باشد).
   برای آزمون امنیت، `Logout` از Swagger و تکرار همان درخواست باید
   `401 UNAUTHENTICATED` بدهد.
3. **گفت‌وگوی فارسی**: `POST /api/v1/chat/stream` با JSON زیر.
   این درخواست پیام‌ها را در PostgreSQL آزمایشی ذخیره می‌کند:
   ```json
   {"message":"سلام، در یک جمله خودت را معرفی کن.","scenario":"general"}
   ```
   انتظار HTTP `200` با `text/event-stream` و رویدادهای
   `message_start`، `delta` و `message_end` با `status=completed`.
   اگر مدل Timeout/Error بدهد، به‌جای اعلام موفقیت، Event خطا و
   `failed` را ثبت و بررسی کنید. Swagger UI معمولاً Streaming را
   به‌صورت لحظه‌ای نشان نمی‌دهد و ممکن است کل SSE را در پایان نمایش دهد.
4. **تاریخچه**: از `message_start` شناسه `conversation_id` را
   بردارید و در `GET /api/v1/conversation/{conversation_id}` وارد کنید.
   انتظار `200`، پیام کاربر و پیام Assistant با وضعیت واقعی است.
5. **پرسش از دانش**: `POST /api/v1/chat/stream` با
   ```json
   {"message":"در اسناد موجود، برای مرخصی چه مدت زمان لازم است؟","scenario":"knowledge_qa"}
   ```
   انتظار `sources` همراه `delta` فقط در صورت وجود
   **شواهد مجاز و مرتبط**؛ در غیر این صورت `insufficient_evidence`.
   دریافت `200` به‌تنهایی به‌معنی صحت معنایی پاسخ نیست.
6. **تست دانش (بدون نوشتن)**:
   `POST /api/v1/knowledge/search` با JSON
   `{"query":"شرایط مرخصی چیست؟"}`.
   نتایج دارای `document_id`، `chunk_id` و `version` را
   بررسی کنید. اگر `items=[]` شد، این الزاماً نقص API نیست.

### محدودیت مهم Dataset

محیط `stage5-fa-benchmark` برای Corpus دقیق Benchmark مرحله ۵
نگهداری می‌شود؛ **در آن سند جدید ثبت یا Upload/Publish نکنید**،
زیرا مجموعه ۱۰ سند مصنوعی را تغییر داده و Benchmark را آلوده می‌کند.
برای آزمایش Upload PDF/TXT/DOCX و سناریوهای تخصصی از یک
Stack Development مستقل با Database/Collectionهای مخصوص داده ساختگی
استفاده کنید. از توقف Stackهای موجود، حذف Volume و پاک‌کردن داده
بدون بررسی و مجوز خودداری کنید.

`CHATBOT_DEV_API_TOKEN` تنها هویت Public مصنوعی می‌دهد.
در Swagger نمی‌توان صرفاً با Header ادعایی، Internal/tenant
تولید کرد؛ درخواست Internal باید با `403` رد شود. تست
Internal مثبت تا زمان فراهم‌شدن هویت معتبر آزمایشی جدا انجام می‌شود.

## جمع‌آوری نتایج

فقط URL و پورت، نام Endpoint، HTTP status، ترتیب SSE events،
`status` و `response_type` و Error Code را ارسال کنید؛
توکن، Cookie، متن اسناد خصوصی و نشانی فایل حساس را نفرستید.

## R02 — حفظ تنظیمات Benchmark و ثبت Baseline اصلاحات

این بخش ادامه اعتبارسنجی پایان مرحله ۹ است، نه شروع مرحله ۱۰.
در 2026-12-06 پس از Restart سیستم، Container با تنظیمات قبلی بالا آمد
ولی Compose تنظیمات متفاوتی برای Recreate داشت. مقایسه config-hash و
تنظیمات بدون نمایش Secret، اختلاف پورت app، Storage، تعداد Rerank
Candidates و حداقل امتیاز RAG را نشان داد. پس از بازیابی تنظیمات،
تطابق hash تأیید شد. تعویض توکن Development نیز با وضعیت‌های
old=401، new=200، anonymous=401 تأیید شد؛ فقط app بازآفرینی شد.

### Profile محلی پایدار

برای همین Stack موجود، تنظیمات غیرمحرمانه را در
`.env.stage5-fa-benchmark` نگه دارید (فایل‌های `.env.*` توسط Git
نادیده گرفته می‌شوند). Secretها فقط در `.env` بمانند. این نمونه
براساس پورت‌ها، مسیر Storage و تنظیمات تأییدشده همین سیستم است،
نه یک پیش‌فرض جدید برای سایر محیط‌ها. فایل موجود را بازنویسی نکنید.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    Set-Location 'D:\chatbot-service-llm'
    $Profile = '.env.stage5-fa-benchmark'
    git check-ignore -q -- $Profile
    if ($LASTEXITCODE -ne 0) { throw 'Profile must be ignored by Git.' }
    $Lines = @(
        'CHATBOT_APP_PORT=18010'
        'POSTGRES_HOST_PORT=15442'
        'QDRANT_HOST_PORT=16343'
        'CHATBOT_STORAGE_HOST_PATH=D:\chatbot-stage5-fa-storage'
        'CHATBOT_RERANK_CANDIDATES=5'
        'CHATBOT_RAG_MIN_RERANK_SCORE=0'
    )
    if (-not (Test-Path -LiteralPath $Profile)) {
        $Lines | Set-Content -LiteralPath $Profile -Encoding ASCII
    }
    elseif (((Get-Content -LiteralPath $Profile) -join "`n") -cne ($Lines -join "`n")) {
        throw 'Existing profile differs; review it locally before proceeding.'
    }
    foreach ($Line in $Lines) {
        $Name = ($Line -split '=', 2)[0]
        Remove-Item "Env:$Name" -ErrorAction SilentlyContinue
    }
    $ComposeArgs = @('--project-name', 'stage5-fa-benchmark',
                     '--env-file', '.env', '--env-file', $Profile)
    $Id = docker compose @ComposeArgs ps -q app
    if ($LASTEXITCODE -ne 0 -or -not $Id) { throw 'App not found.' }
    # Capture JSON locally; do not print raw inspection data (contains secrets).
    $Inspection = docker inspect $Id | Out-String
    if ($LASTEXITCODE -ne 0) { throw 'Inspect failed.' }
    $Running = @($Inspection | ConvertFrom-Json)[0].Config.Labels.'com.docker.compose.config-hash'
    if (-not $Running) { throw 'Running configuration hash unavailable.' }
    $Planned = docker compose @ComposeArgs config --hash app
    if ($LASTEXITCODE -ne 0 -or $Planned -notmatch '^app\s+([a-f0-9]{64})$') {
        throw 'Compose hash unavailable.'
    }
    if ($Matches[1] -cne $Running) {
        throw 'Profile hash mismatch. Do not recreate the app.'
    }
    Write-Host 'Benchmark profile: MATCH'
    docker compose @ComposeArgs ps
    if ($LASTEXITCODE -ne 0) { throw 'Compose status failed.' }
}
```

در PowerShell تازه نیز از همین ترتیب دو فایل env استفاده کنید:

```powershell
docker compose --project-name stage5-fa-benchmark --env-file .env --env-file .env.stage5-fa-benchmark ps
```

متغیرهای Process بر env-file مقدم‌اند؛ قبل از هر Recreate یا Build
تطابق تنظیمات را دوباره بررسی کنید. اگر hash متفاوت بود، عملیات
را متوقف کنید و بدون انتشار Secret اختلاف‌ها را بررسی کنید.
این Profile عمداً تنظیمات آزمایشی cap=5 و score=0 را حفظ می‌کند؛
امتیاز Reranker احتمال یا معیار عمومی اعتبار پاسخ نیست.
تغییر آن‌ها فقط پس از Benchmark کنترل‌شده مجاز است.
از عملیات write روی Corpus موجود یا حذف Volume خودداری کنید.

### Baseline نرم‌افزاری (بدون مدل محلی)

از محیط Python موجود استفاده کنید. در یک PowerShell بدون متغیرهای
opt-in دیتابیس/Qdrant آزمایشی، تست‌های عادی را اجرا کنید. هیچ تست
integration دارای write نباید روی Stack Benchmark فعال شود.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    Set-Location 'D:\chatbot-service-llm'
    $Python = '.\.venv\Scripts\python.exe'
    foreach ($Name in @('CHATBOT_TEST_DATABASE_URL',
                        'CHATBOT_TEST_DATABASE_ISOLATED',
                        'CHATBOT_TEST_QDRANT_URL',
                        'CHATBOT_TEST_QDRANT_ISOLATED',
                        'CHATBOT_STAGE9_TEST_DATABASE_URL',
                        'CHATBOT_STAGE9_ISOLATED')) {
        if (Test-Path "Env:$Name") {
            throw "Unexpected integration-test override: $Name"
        }
    }
    & $Python -m compileall -q src tests
    if ($LASTEXITCODE -ne 0) { throw 'Compile check failed.' }
    & $Python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw 'Baseline tests failed.' }
}
```

### شواهد اولیه برای R03 و R04

- `ChatService._recent_history` از `len(content.encode("utf-8"))`
  به‌عنوان هزینه پیام استفاده می‌کند و با اولین پیام خارج از بودجه
  متوقف می‌شود. `llm.history_token_budget=256` در فایل تنظیمات
  پایه/Development است. این یک اختلاف واحد قطعی در کد است؛ علت
  کامل پاسخ اشتباه حافظه هنوز با آزمایش Context و مدل اثبات نشده است.
- `AgentService`: تنظیمات پایه tool timeout=45s، workflow timeout=240s،
  LLM timeout=120s؛ embedding/reranking timeout=180s. زمان ابزار
  شامل تمام retrieval است و می‌تواند پیش از timeout provider تمام شود.
  هیچ‌یک از این مقادیر در R02 تغییر نمی‌کند.
- در آزمایش دستی `search_knowledge` یک بار اجرا شد و سپس
  `AGENT_TIMEOUT` رخ داد؛ در تکرار فیلم `AGENT_TOOL_TIMEOUT` رخ داد.
  `list_owned_documents` ابزار صحیح را اجرا کرد (5 نتیجه برای
  درخواست 2 سند)، ولی `AGENT_INVALID_DECISION` رخ داد.
  Arguments دقیق و علت تصمیم نامعتبر هنوز تأیید نشده‌اند.
- برای تشخیص R04، ابتدا زمان جست‌وجوی مستقیم همان سؤال و زمان
  SSE تا tool_start/tool_result/error و زمان فراخوانی LLM را
  با مدل‌ها و Corpus ثابت اندازه بگیرید. اگر کافی نبود، Logging
  محدود به زمان‌ها، مرحله، نوع خطا و شناسه پیگیری اضافه کنید؛
  Prompt، متن سند، مدل خروجی خام و Secretها را Log نکنید.

وضعیت R02 (2026-12-06): بررسی کد و CI روی `ae9d1a1` موفق؛
Windows Python 3.12.10: compileall موفق، `310 passed, 3 skipped,
1 warning in 59.89s`. Warning مربوط به StarletteDeprecationWarning
در TestClient است؛ فعلاً Dependencyها تغییر نمی‌کنند. Profile محلی
ایجاد شد، اما بررسی اولیه hash با خطای Go Template در PowerShell
متوقف شد. به‌جای template از JSON در حافظه استفاده می‌شود؛ تطابق
Profile هنوز نیاز به تأیید محلی دارد.


### تأیید محلی R02 (2026-12-06)

کاربر روی `caa9b59` تطابق hash فایل Profile با Container فعال، سلامت
سه سرویس و Git Working Tree تمیز را گزارش کرد؛ CI همین Commit نیز موفق
بود. Baseline محلی `310 passed, 3 skipped` ثبت شده است. R02 در محدوده
Profile و Baseline تکمیل شد؛ عیب‌یابی تکمیلی Agent و زمان‌های Runtime در
R04 انجام می‌شود. از این پس برای Compose همین Stack از هر دو فایل env
استفاده شود. هیچ مرحله‌ای از استقرار واقعی سازمان (مرحله ۱۰) شروع نشده است.

### R03 — آزمون مجدد حافظه (پس از Build نسخه اصلاحی)

ابتدا مدل مولد محلی را با همان مدل و تنظیمات CPU قبلی اجرا کنید؛
Embedding/Reranker برای تست `general` لازم نیستند. تست‌های خودکار
مرحله ۳/۴/۶، سپس Full Regression را بدون اتصال به دیتابیس/Qdrant
آزمایشی دارای write اجرا کنید. در Swagger با هویت Public معتبر سه پیام
زیر را با یک Conversation ID جدید ارسال کنید:

1. «سلام، خودت را در دو جمله به زبان فارسی معرفی کن.»
2. «نام من آرمان است، ۳۰ سال دارم و برنامه‌نویس پایتون هستم. این اطلاعات را به خاطر بسپار.»
3. «نام من چیست، چند سال دارم و شغل من چیست؟»

انتظار: SSE completed، پاسخ شامل نام آرمان، سن ۳۰ و شغل برنامه‌نویس
پایتون، و شش پیام مرتب در API تاریخچه. اگر پاسخ معنایی نادرست بود،
تفاوت نقص Backend و ضعف مدل جدا ثبت شود؛ Mockها فقط ارسال Context را
تأیید می‌کنند، نه صحت مدل. Warning مربوط به tokenizer fallback باید
بررسی شود. Summary بلندمدت و محاسبه دقیق کل Chat Template همچنان بازند.


### پذیرش R03 (2026-12-06)

روی `0caab0e` تست Cancellation مستقل، ۷۷ تست هدفمند و مجموعه کامل
`329 passed, 3 skipped, 1 warning` در Windows و CI موفق بودند.
Build و اجرای app با حفظ PostgreSQL/Qdrant موفق؛ Tokenizer واقعی برای
«سلام دنیا» ۵ Token در برابر ۱۷ UTF-8 Byte گزارش کرد.
در مکالمه مصنوعی `120018ac-7193-4cf6-a35e-9f56ef865628` هر سه
درخواست HTTP 200 و SSE completed داشتند و پاسخ سوم نام آرمان،
سن ۳۰ و شغل برنامه‌نویس پایتون را درست بازیابی کرد؛ متن نامربوط و
تکرار نیز داشت. این فقط پذیرش نمونه حافظه کوتاه‌مدت است؛ کیفیت مدل،
Summary بلندمدت و بودجه دقیق کل Prompt هنوز بازند.
پس از چرخش مجدد Development Token، وضعیت‌های old=401/new=200/
anonymous=401 و باقی‌ماندن هر شش پیام مرتب completed تأیید شد.
R01 تا R03 در محدوده اصلاحات پذیرفته شدند. از این پس تست‌های
Runtime با PowerShell یا Python و خروجی پاک‌سازی‌شده انجام شوند؛
Curl تولیدشده Swagger نباید ارسال شود. هیچ Secret در این سند ثبت نشده است.


### R04 — اندازه‌گیری Runtime روی Windows (2026-12-06)

Commit `0ea53d1`: CI و ۳۳۰ تست موفق/۳ skipped؛ هر سه مدل HTTP 200،
Direct Retrieval = 32.43s با سند صحیح رتبه اول. Agent Search:
Planner=77.244s، Tool=45.009s، `AGENT_TOOL_TIMEOUT`؛ علت توقف سقف
Tool تأیید شد اما توزیع زمان بین Embedding/Rerank هنوز نامشخص است.
Agent List: Planner=7.410s، SQL=0.039s، Planner 2=56.682s،
Final=120.008s، `LLM_TIMEOUT`؛ ۵ سند به‌جای ۲. مسیر قطعی محدود
فهرست صریح و بودجه آزمایشی search=90s و qa workflow=360s فقط در
Development برای بررسی مجدد اعمال شد. Production، LLM timeout،
Scope و مدل‌ها بدون تغییر؛ پذیرش Runtime باز.



### R04 — تأیید فهرست اسناد و خطای Planner دوم (2026-12-06)

روی `bf7b48b`: CI موفق، ۵۰ تست هدفمند، ۳۴۸ تست موفق/۳ skipped،
Build و تنظیمات 45/90/240/360/120 تأیید شدند. فهرست صریح دو سند با
item_count=2 و completed در 0.64s پایان یافت (قبل 184.38s/failed).
جست‌وجو در 31.77s Tool موفق و Citation صحیح hr-leave داشت ولی
Planner دوم در 153.91s مجموع با AGENT_INVALID_DECISION شکست خورد؛
فیلد دقیق نامعتبر مشخص نیست. در اصلاح بعدی فقط پس از یک Search معتبر
با شواهد و Citation غیرخالی، تصمیم نامعتبر بعدی کنار گذاشته می‌شود و
Final از شواهد قبلی تولید می‌شود. هیچ Tool نامعتبر اجرا نمی‌شود.
Prompt نهایی Search تکرار Metadata را حذف می‌کند. Timeout و مدل ثابت
می‌مانند؛ تأیید پاسخ واقعی، Persistence و زمان نهایی هنوز باز است.


### R04 — تأیید Recovery و تفکیک کیفیت مدل (2026-12-06)

روی `d994225`: ۵۷ تست هدفمند و ۳۵۵ تست موفق/۳ skipped، CI و Build
موفق. Agent Search با Citation درست و Recovery ثبت‌شده در 153.08s
به completed رسید، اما پاسخ «۱ روز کاری» نادرست بود. Probe مستقل
Read-only روی Corpus مصنوعی واقعی: Retrieval=28.88s، یک منبع درست،
Evidence=480 bytes و عبارت «دو روز کاری» موجود؛ تولید مستقیم Agent
در 9.04s و RAG در 54.75s هر دو پاسخ صحیح دادند. این دو اجرای منفرد
تضمین صحت نیستند؛ Prompt دقیق اجرای قبلی ثبت نشده است.
اصلاح نرم‌افزاری R04 در محدوده آزمون‌شده پذیرفته است؛ کیفیت پایدار،
زمان پاسخ و پذیرش معنایی کامل End-to-End به R05 منتقل شدند.
Persistence اجرای اخیر در Windows هنوز جداگانه بررسی نشده؛ تست
API/Persistence در CI موفق است. مرحله ۱۰ اصلی شروع نشده است.
