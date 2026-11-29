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
