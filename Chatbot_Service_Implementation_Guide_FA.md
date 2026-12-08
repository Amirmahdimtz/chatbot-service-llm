# سند مرجع نیازمندی‌ها و پیاده‌سازی سرویس چت‌بات هوشمند

> **نام فایل:** `Chatbot_Service_Implementation_Guide_FA.md`  
> **پروژه:** `chatbot-service-llm`  
> **نسخه سند:** `1.6.41`
> **تاریخ تدوین:** `2026-11-10`  
> **وضعیت:** قرارداد محصول و تصمیم‌های معماری مورد توافق؛ برخی تنظیمات مدل و استقرار محلی تا زمان Benchmark قابل اصلاح هستند.  
> **سند همراه و الزامی:** `Service_Architecture_Guide_FA.md`

---

## ۰. نحوه استفاده از این سند همراه با سند معماری

این سند **شرح پروژه، دامنه تعهدات، فناوری‌های منتخب، رفتار مورد انتظار و معیارهای پذیرش** را مشخص می‌کند؛ `Service_Architecture_Guide_FA.md` مرجع الزام‌آور **ساختار کد، لایه‌بندی، naming، dependency injection، repository، DTO، controller discovery و migration** است. این دو سند باید هم‌زمان خوانده شوند.

**قرارداد با ChatGPT / توسعه‌دهنده:**

1. همه قابلیت‌های تعریف‌شده در این سند، بخشی از دامنه نهایی پروژه‌اند. هیچ سناریویی را بدون درخواست صریح کاربر حذف نکن یا به نسخه/فاز نامعلوم موکول نکن.
2. معماری را مطابق `Service_Architecture_Guide_FA.md` اجرا کن: `Host → Application → Core → Infrastructure`، `@inject`، constructor injection، thin controller، `BaseRepository`، auto discovery و importهای `src.*`.
3. این سرویس **یک کدبیس و یک FastAPI deployment مشترک** برای `public` و `internal` دارد؛ جداسازی دسترسی و داده در سطح backend، PostgreSQL و Qdrant اعمال می‌شود.
4. «AI Agent» در این پروژه **یک Agentic LLM Workflow داخلی در همین برنامه** است؛ به معنای یک microservice یا API خارجی مستقل نیست.
5. LLM و مدل‌های Embedding/Reranking **محلی** هستند. برای اجرای LLM از `llama.cpp` استفاده کن؛ از API مدل ابری به‌عنوان پیش‌فرض استفاده نکن.
6. Vector database پروژه **Qdrant** است؛ از `pgvector` برای ذخیره بردارها استفاده نکن.
7. جریان پاسخ Chat API **Streaming با SSE** است.
8. طراحی را برای داده واقعی سازمان آماده کن، اما آزمایش و توسعه با داده‌های **مصنوعی/ساختگی** انجام می‌شوند.
9. وضعیت اجرای سیستم و مدل‌ها بر اساس محدودیت سخت‌افزار محلی تنظیم شود؛ تنظیمات و مدل‌های اولیه قابل تعویض باشند، بدون بازنویسی Serviceها.
10. به‌جای تولید ساختار اضافی، فقط Componentهایی را بساز که نیاز واقعی دارند. فایل‌ها و importهای پروژه موجود را قبل از اعمال تغییر بررسی کن؛ مسیرهای این سند، **طرح پیشنهادی** هستند نه ادعای وجود فایل‌ها.
11. قبل از تولید کد درباره موارد نامشخص، ابتدا از قراردادهای موجود و پیش‌فرض‌های امن این سند استفاده کن؛ تصمیم جدید را شفاف ثبت کن. اگر تصمیم مستقیماً بر امنیت یا صحت اثر دارد و پیش‌فرض امن وجود ندارد، آن را مشخص کن.
12. **تقدم تصمیم‌ها:** درخواست صریح جدید کاربر بر هر دو سند مقدم است؛ در غیر این صورت برای ساختار و conventions سند معماری، و برای نیازمندی‌های سرویس این سند مرجع است. تعارض‌های باقی‌مانده باید آشکار شوند، نه اینکه بی‌صدا معماری تغییر کند.
13. با هر تصمیم تأییدشده جدید، بخش مرتبط، جدول تصمیم‌ها و تاریخچه تغییرات این فایل را به‌روزرسانی کن.

### محدوده سند

- **مورد توافق:** دامنه کامل، یک deployment، Agent داخلی، Qdrant، مدل محلی و `llama.cpp`، SSE، فرمت‌های دانش، توسعه لوکال، تست داده مصنوعی.
- **پیشنهاد اولیه قابل بازنگری:** انتخاب دقیق checkpoint/quantization مدل‌ها، پارامترهای Chunking، Retrieval، Reranking، نگهداری فایل‌ها و tuning.
- **وابسته به سازمان در زمان استقرار:** ارائه هویت معتبر کاربران، سیاست دسترسی واقعی، اتصال به داده عملیاتی، سیاست تصویب/اجرای تصمیم‌ها، ظرفیت و SLA نهایی.

---

## ۱. هدف و دامنه محصول

سرویس یک رابط مکالمه‌ای فارسی‌محور برای پرسش و پاسخ، تحلیل مسئله، بازیابی دانش، تولید پیشنهاد و اجرای **فرآیندهای تحلیلی Agentic** در بستر سازمان ارائه می‌کند. هسته مشترک از LLM محلی، RAG، حافظه مکالمه و ابزارهای کنترل‌شده Agent استفاده می‌کند.

**دامنه محصول:**

- نسخه عمومی برای کاربران مجاز عمومی، ازجمله خانواده کارکنان و سربازان.
- نسخه داخلی برای کارکنان و کاربران سازمان.
- **یک برنامه مشترک** برای هر دو گروه، با تفکیک منطقی داده و مجوز دسترسی.
- پشتیبانی از همه سناریوهای بخش ۳؛ تحویل ناقص صرفاً به‌خاطر محدودیت سخت‌افزار توسعه پذیرفته نیست. محدودیت سرعت و مقیاس محیط توسعه از دامنه قابلیت‌های محصول مستقل است.
- در زمان توسعه، ورودی‌ها و خروجی‌های واقعی با مجموعه داده آزمایشی جایگزین می‌شوند؛ قرارداد ورود داده سازمان باید مشخص، مستند و قابل اعتبارسنجی باشد.

**خارج از دامنه پیش‌فرض:** ساخت سامانه ثبت‌نام/ورود هویت سازمان، اتصال به سامانه‌های نامشخص خارجی بدون قرارداد، و اجرای مستقیم تغییرات حساس سازمانی بدون مجوز/Integration مشخص. این موارد مانع پیاده‌سازی کامل قابلیت‌های تحلیل و پیشنهاد نیستند.

---

## ۲. هسته مشترک چت‌بات — قابلیت‌های الزامی

| مؤلفه | مسئولیت اصلی | انتظار رفتاری |
|---|---|---|
| `Chat Management` | دریافت پیام، هماهنگی پاسخ | API مکالمه، تشخیص پیام جدید، پاسخ Streaming |
| `Conversation History` | Session و History | ایجاد/ادامه مکالمه، بازیابی تاریخچه، جداسازی مالکیت |
| `LLM Integration` | اجرای مدل محلی | `llama.cpp`، timeout، streaming، تعویض تنظیماتی مدل |
| `RAG` | بازیابی دانش قبل از پاسخ | جست‌وجوی مجاز، Reranking، استناد، مدیریت نبود شواهد |
| `Knowledge Management` | مدیریت چرخه دانش | Upload، Extraction، Chunking، Indexing، Versioning، وضعیت اسناد |
| `Scenario Routing` | انتخاب سناریو و مسیر پردازش | مسیر RAG/LLM/Agent، بدون اتکا به پیام برای تعیین مجوز |
| `Access Control` | تفکیک عمومی/داخلی | جلوگیری از دسترسی به داده و ابزار خارج از مجوز |
| `Feedback` | ثبت کیفیت پاسخ | امتیاز، گزارش پاسخ نادرست، اتصال Feedback به پیام/منبع |
| `External Integration` | آمادگی اتصال به داده/سرویس‌های سازمان | Adapterهای کنترل‌شده هنگام وجود قرارداد؛ **نه AI Agent خارجی** |

برای هر مؤلفه تست Unit و Integration متناسب با مسئولیتش باید وجود داشته باشد. مرز HTTP، Business، DB و Provider مطابق سند معماری رعایت می‌شود.

---

## ۳. سناریوهای کامل محصول

### ۳.۱. پاسخگویی به شبهات دینی (`religious_qa`)

**ورودی:** سؤال متنی فارسی و Context گفتگو.  
**منابع:** FAQ تأییدشده، پاسخ‌های کارشناسی، اسناد مرجع دارای منشأ.  
**رفتار:**

1. یافتن سؤال/پاسخ مرجع با تطبیق معتبر؛ شباهت Semantic به‌تنهایی برای هم‌ارزی قطعی کافی نیست.
2. در صورت وجود پاسخ تأییدشده و واقعاً منطبق، ارائه آن با مشخصات منبع.
3. در نبود تطبیق دقیق، اجرای RAG روی اسناد مجاز و تولید پاسخ مبتنی بر شواهد.
4. در نبود شواهد کافی، اعلام محدودیت پاسخ و ثبت وضعیت قابل پیگیری برای ارجاع احتمالی به کارشناس در استقرار سازمانی.
5. امکان ثبت پاسخ کارشناسی جدید و Reindex کردن دانش، بدون ادعای اینکه پاسخ تولیدی خودکار همان پاسخ تأییدشده است.

**خروجی:** پاسخ، منبع/استناد، نوع پاسخ (`verified_faq` / `rag_generated` / `insufficient_evidence`) و شناسه مکالمه.

### ۳.۲. معاونت نیروی انسانی (`human_resources`)

سه قابلیت مستقل و قابل آزمون:

**الف) تطبیق موقعیت شغلی با افراد (`personnel_matching`):** دریافت نیازمندی و معیارهای شغل، جست‌وجوی کارکنان مجاز، ارزیابی تناسب با شروط سخت/نرم، ارائه افراد پیشنهادی به‌همراه دلایل و محدودیت‌ها.

**ب) استعدادیابی:** دریافت مشخصات یک فرد، مهارت‌ها، تجربه و علایق/اهداف موجود؛ ارائه موقعیت‌های متناسب و توضیح تناسب.

**ج) نقل‌وانتقال درون‌سازمانی:** دریافت وضعیت فرد، نیاز واحدها، ظرفیت‌ها و محدودیت‌های قابل تنظیم؛ تولید پیشنهاد جابه‌جایی همراه با توجیه، تعارض‌ها و داده ناقص.

**نکات اجرایی:**

- LLM/Agent برای فهم درخواست، انتخاب Toolها و توضیح نتیجه استفاده می‌شود؛ محاسبه و اعمال معیارهای صریح باید در Service/Toolهای قابل تست صورت گیرد، نه به‌صورت حدس بدون داده.
- اطلاعات پرسنلی ساختاریافته و توضیحات متنی می‌توانند با هم استفاده شوند؛ بخش ساختاریافته از Repository و بخش دانشی از RAG بازیابی می‌شود.
- خروجی شامل `candidate_id`، عوامل تناسب و شواهد/قواعد به‌کاررفته است. امتیازدهی عددی تنها در صورت تعریف معیار و روش امتیازدهی معتبر شود.
- برای پیشگیری از توصیه‌های ناموجه، صفات حساس و داده‌های خارج از نیاز شغلی نباید در رتبه‌بندی وارد شوند.
- محصول **پیشنهاد** تولید می‌کند؛ تصمیم نهایی و سیاست اقدام سازمان در زمان استقرار تعریف می‌شود.

### ۳.۳. دفتر تحقیق و پژوهش (`research_advice`)

**ورودی:** مسئله یا چالش سازمانی.  
**منابع:** تجربیات ثبت‌شده، گزارش‌ها، مشکلات مشابه و نتایج قبلی.  
**رفتار:** بازیابی تجربیات مرتبط، مقایسه زمینه‌ها، استخراج راهکارهای ممکن، بیان مزایا/ریسک‌ها/پیش‌فرض‌ها و استناد به تجربیات.  
**خروجی:** راهکارهای قابل بررسی با استناد، عدم قطعیت و معیارهای ارزیابی اثرگذاری.

### ۳.۴. دستیار توسعه فردی کارکنان (`personal_development`)

**ورودی:** وضعیت شغلی، اهداف، مهارت‌ها، نیازهای آموزشی و اطلاعات مجاز فرد.  
**رفتار:** تحلیل شکاف مهارتی، پیشنهاد آموزش/مسیر رشد، ساخت برنامه قابل پیگیری و ارزیابی پیشرفت بر اساس داده جدید.  
**خروجی:** برنامه با اهداف، اقدامات پیشنهادی، زمان‌بندی قابل تنظیم و شاخص ارزیابی.

### ۳.۵. تفکیک و تخصیص وظایف سازمانی (`task_allocation`)

**ورودی:** برنامه جدید، اهداف، ساختار واحدها، ظرفیت‌ها، محدودیت‌ها و دستورالعمل‌ها.  
**رفتار:** استخراج فعالیت‌ها و وابستگی‌ها، تطبیق مسئولیت‌ها با واحدها، پیشنهاد تخصیص و مشخص‌کردن تعارض یا کمبود داده.  
**خروجی:** پیشنهاد تقسیم وظایف ساختاریافته، دلایل انتخاب و موارد نیازمند بررسی.

**قاعده مشترک سناریوها:** هیچ‌یک صرفاً یک Prompt ثابت با خروجی متن آزاد نیست؛ هر سناریو باید Validation، Service Logic، دسترسی به داده/ابزار موردنیاز، خروجی ساختاریافته قابل تست و پاسخ قابل فهم کاربر داشته باشد.

**قرارداد اجرایی مرحله ۸ (2026-11-15):** هفت زیرفرآیند با شناسه‌های `religious_qa`، `personnel_matching`، `talent_discovery`، `internal_transfers`، `research_advice`، `personal_development` و `task_allocation` به API و SSE مشترک متصل می‌شوند. `scenario_input` در شش سناریوی ساختاریافته لازم و با Pydantic اعتبارسنجی می‌شود. Toolهای محدود Agent داخلی و قواعد محاسباتی قطعی، داده‌های PostgreSQL را فقط در Scope معتبر مصرف می‌کنند. قرارداد کامل در `docs/stage-8-scenarios.md` است.

---

## ۴. تعریف دقیق Agent و مرزبندی آن با RAG

**تعریف مصوب:** AI Agent یک مؤلفه داخلی همین Python/FastAPI Application است که با LLM محلی، Tool Calling و Workflow چندمرحله‌ای مسائل پیچیده را پردازش می‌کند. این Agent به یک microservice مستقل تبدیل نمی‌شود.

```text
User
  ↓
ChatController  [HTTP + DTO + SSE]
  ↓
ChatService    [conversation orchestration]
  ↓
ScenarioRouterService
  ├── Direct LLM path (وقتی بازیابی/ابزار لازم نیست)
  ├── RagService (پاسخ مستند)
  └── AgentService (تحلیل چندمرحله‌ای + tool calling)
        ├── Personnel / Position lookup tools
        ├── Matching / Talent / Transfer analysis tools
        ├── Research / Document retrieval tools
        ├── Development planning tools
        └── Task allocation tools
  ↓
Local LLM provider (llama.cpp) / Authorized repositories / Qdrant
  ↓
Streaming answer + sources + structured results
```

**قرارداد اجرایی مرحله ۷ (2026-11-15):** سناریوی `agent_qa` با مسیر `agent` به همان Chat و SSE اضافه می‌شود. Agent از Structured JSON selection مدل محلی (در نسخه 1.4.1 با `response_format=json_schema` محدودشده) استفاده می‌کند و خروجی را با Pydantic اعتبارسنجی می‌کند؛ پشتیبانی عملی مدل نصب‌شده و Native Tool Calling با `--jinja` هنوز در Windows باید سنجیده شود. دو ابزار Read-only و واقعی `search_knowledge` (بازیابی دانش مجاز) و `list_owned_documents` (فهرست Metadata اسناد مالک) تحت Allowlist و Trusted Identity/Tenant قابل استفاده‌اند. محدودیت تعداد مراحل/فراخوانی، Timeout، حجم داده و concurrency اعمال شده و نتیجه خام ابزار در SSE افشا نمی‌شود. جزئیات در `docs/stage-7-agent.md`. تایید کیفیت و سازگاری Runtime محلی برای Definition of Done باز است.

**اصلاح مرحله ۷ (2026-11-15):** آزمون واقعی Windows با `Qwen3-1.7B` به خطای `AGENT_INVALID_DECISION` پس از ۵۵ ثانیه رسید؛ چون `json_object` تضمین Schema تصمیم نبود. قالب تصمیم Agent به `response_format=json_schema` با wrapper سازگار با `llama.cpp` و enum ابزارهای مجاز تغییر کرد؛ Backend همچنان انتخاب و آرگومان‌ها را مستقل اعتبارسنجی می‌کند. فیلد دقیق نامعتبر در خروجی اولیه مشخص نیست. آزمون مجدد روی Build محلی و کیفیت انتخاب ابزار باز است.

**اصلاح مرحله ۷ (2026-11-15، نسخه 1.4.2):** تست واقعی مدل پس از محدودسازی JSON Schema موفق به اجرای `list_owned_documents` با `item_count=0` شد، اما تصمیم بعدی تکرار همان فراخوانی بود و درخواست با `AGENT_REPEATED_CALL` پایان یافت. سیاست اجرایی تغییر کرد: فراخوانی تکراری هرگز مجدداً اجرا نمی‌شود؛ Agent از Observation قبلی برای تولید پاسخ نهایی (حتی پاسخ ناقص/فاقد سند) استفاده می‌کند. سقف فراخوانی ابزار جدید، Isolation و اعتبارسنجی‌ها تغییر نمی‌کنند. تست مجدد Runtime برای پذیرش نهایی همچنان باز است.

**اصلاح مرحله ۷ (2026-11-15، نسخه 1.4.3):** در آزمون بعدی Windows، درخواست با `HTTP 200` و `message_end.completed` پایان یافت، اما هیچ `tool_start` یا `tool_result` نداشت و پاسخ مدل درباره نداشتن مجوز یا تأیید سازمانی ادعای بدون شاهد مطرح کرد. برای `agent_qa` اجرای حداقل یک Tool معتبر قبل از `finish` الزامی شد (محدودسازی Schema در اولین تصمیم و Validation سمت Backend). وقتی همه Toolهای اجراشده داده/شاهد مجاز ندارند، به‌جای پاسخ حدسی مدل، پاسخ کوتاه فارسی مبتنی بر خروجی معتبر ابزار تولید می‌شود. تست‌های SSE، Persistence، امنیت و عدم اجرای Tool تأییدشده اضافه شدند؛ پذیرش Runtime همچنان نیازمند تکرار آزمایش روی Windows است.

**اصلاح مرحله ۷ (2026-11-15، نسخه 1.4.4):** در آزمایش Windows ابزار `search_knowledge` با `AGENT_TOOL_FAILED` روبه‌رو شد؛ دلیل دقیق بدون بررسی Qdrant و لاگ مشخص نیست. برای محیط تازه‌ای که Collection هنوز ساخته نشده و هیچ سند `approved` در PostgreSQL ندارد، جست‌وجوی صرفاً خواندنی نتیجه خالی می‌دهد؛ برای Collection موجود یا Metadata تأییدشده خطا همچنان حفظ می‌شود. Diagnostics فقط نام کلاس استثنا را ثبت می‌کنند. بررسی شکست مستقل اعتبارسنجی Conversation History باز است و باید بدون نمایش محتوا، ساختار پاسخ بررسی شود.

**اصلاح مرحله ۷ (2026-11-15، نسخه 1.4.5):** Windows هر دو Tool مجاز را در محیط Qdrant بدون Collection با `item_count=0` اجرا کرد اما مدل در تصمیم سوم `model:value_error` تولید نمود؛ کد `AGENT_INVALID_DECISION` بود. پس از رسیدن به `agent.max_tool_calls` دیگر درخواست تصمیم جدید از Planner ارسال نمی‌شود و پاسخ با Observationهای معتبر قبلی کامل می‌گردد (در حالت همگی خالی، پاسخ محافظه‌کارانه Backend). همچنین بررسی History نشان داد دو پیام `completed` از PostgreSQL برگشتند و متن Assistant ذخیره شده است؛ Persistence این سناریو تأیید شد. نتیجه Runtime اصلاح جدید هنوز باید در Windows تست شود.

**پذیرش مرحله ۷ (2026-11-15، نسخه 1.4.6):** Windows با Commit `329342514a66c36095acc4790d9c1d0f69fa2865` هر دو Tool `search_knowledge` و `list_owned_documents` را واقعاً اجرا کرد؛ هر دو نتیجۀ معتبر `item_count=0` داشتند و Agent بدون درخواست تصمیم سوم، پاسخ فارسی مبتنی بر نبود شواهد را در SSE با `message_end.completed` و `response_type=agent_generated` در 48.32 ثانیه خاتمه داد. `pytest` محلی مرحله ۷ برابر `31 passed` و GitHub Actions همان Commit برابر `201 passed, 2 skipped` روی هر دو Python 3.11/3.12، همراه Windows/Infrastructure موفق بود. بررسی قبلی History بازگشت دو پیام `completed` و ذخیره متن Assistant را تأیید کرد. محدوده اجرایی مرحله ۷ `completed` است؛ با وجود این، چون Qdrant محیط ایزوله Collection و اسناد Index‌شده نداشت، E2E پاسخ با Citation غیرخالی در Runtime واقعی هنوز تأیید نشده و همراه Benchmark/Seed مصنوعی در مرحله ۹ انجام می‌شود. این پذیرش به معنی تأیید SSO سازمانی یا Production Isolation نیست.

**اصلاحات R04 (2026-12-06):** پس از تأیید R03 روی Windows، بررسی Agent در Corpus غیرخالی آغاز شد. Fingerprint داخلی از Observation مدل جدا شد؛ Planner برای limit درخواستی و شکل صحیح finish دستور صریح دارد. پاسخ JSON با finish_reason=length پذیرفته نمی‌شود. Diagnostics شکست شامل مرحله، Step، تعداد فراخوانی، Call ID و زمان‌های اجراست، بدون ثبت محتوا/Secret. Timeoutها، Allowlist و Scope تغییر نکرده‌اند. علت Runtime خطاهای Agent و پذیرش واقعی پاسخ غیرخالی همچنان نیازمند اندازه‌گیری است.

**اصلاح تکمیلی R04 (2026-12-06):** Windows روی `0ea53d1`، ۳۳۰ تست و CI موفق؛ Agent Search در 45.009s Tool Timeout و Agent List پس از SQL تنها 0.039s در 120.008s Final LLM Timeout شکست خورد و ۵ نتیجه به‌جای ۲ برگشت. درخواست صریح و محدود فهرست تعداد اسناد مالک (۱ تا ۱۰) با Tool مجاز موجود و قالب‌بندی قطعی پاسخ اجرا می‌شود؛ درخواست ترکیبی/مبهم همچنان Planner چندمرحله‌ای دارد. فقط برای Development CPU، Search Tool Timeout=90s و QA Workflow Timeout=360s آزمایش می‌شوند؛ Production 45/240، LLM=120 و Workflow سناریوی ساختاریافته=240 بدون تغییر. پذیرش واقعی و علت تفکیکی کندی Retrieval باز است.

**اصلاح تکمیلی R04 (2026-12-06، نسخه 1.6.22):** روی `bf7b48b` تست‌های ۵۰/۳۴۸ و CI موفق، فهرست صریح دو سند در 0.64s با SSE completed تأیید شد. Search در حدود 31.77s و Citation صحیح موفق بود؛ Planner دوم در 153.91s با AGENT_INVALID_DECISION شکست خورد. پس از دقیقاً یک Search معتبر با شواهد و Citation غیرخالی، تصمیم نامعتبر بعدی بدون اجرا کنار گذاشته می‌شود و Final صرفاً با Excerpt مجاز قبلی تولید می‌شود؛ بخش‌های بدون شاهد باید مشخص شوند. خطای نخست، Tool غیرمجاز، آرگومان نامعتبر، Scope، Timeout و شکست Final همچنان fail closed/failed هستند. Metadata تکراری در Prompt نهایی تک‌جست‌وجو حذف می‌شود. مدل و Timeout ثابت‌اند؛ تأیید Runtime نهایی باز است.

**پذیرش نرم‌افزاری R04 و شروع R05 (2026-12-06):** روی `d994225`، ۵۷ تست هدفمند، ۳۵۵ تست کامل موفق/۳ skipped، CI و Deployment موفق؛ Recovery واقعی و SSE completed در 153.08s با Citation صحیح اما پاسخ نادرست ۱ روز ثبت شد. Probe مستقل Corpus واقعی، Evidence=480 bytes، وجود عبارت صحیح و دو پاسخ مستقیم صحیح Agent/RAG در 9.04s/54.75s را تأیید کرد؛ صحت پایدار و SLA تأیید نشده‌اند. R04 در محدوده نرم‌افزار/Workflow نمونه پذیرفته و کنترل معنایی End-to-End و تأخیر به R05 منتقل می‌شود. در R05 از Benchmark موجود با مدل 1.7B و کاندیدای 4B-Instruct-2507 به‌صورت سریالی، شرایط کنترل‌شده و Variant همان Prompt تک‌جست‌وجوی Agent استفاده می‌شود؛ بدون تغییر متن Prompt عملیاتی، Default مدل، Timeout یا Scope. Persistence اجرای اخیر Windows جداگانه باز است. مرحله ۱۰ اصلی شروع نشده است.

**نتیجه اولیه R05 (2026-12-06):** هر دو مدل روی Windows و Commit `af38dea` با ۱۲ درخواست عمومی و ۱۸ درخواست Fidelity مقایسه شدند؛ Hashهای Dataset، سؤال، Evidence و Prompt یکسان و تنظیمات گزارش‌شده Temperature=0، Max Tokens=256، CPU-only، Threads=4، Context=2048 و Parallel=1 بودند. پاسخ صحیح و کامل 1.7B برابر 11/18 و 4B برابر 16/18 (دو Timeout)؛ هر ۱۶ پاسخ تکمیل‌شده 4B از معیار محدود Fidelity گذشتند. در Benchmark عمومی، `finish_reason=length` به ترتیب 4/12 و 9/12، P50 Token/s برابر 6.03 و 0.84، P50 Latency برابر 33.01s و 300.87s است. تمام ۱۲ درخواست عمومی 4B بیش از 120s طول کشیدند؛ Read Timeout در CLI عمومی با Absolute Timeout در Provider عملیاتی متفاوت است. مقایسه کیفیت اولیه معتبر در محدوده Fixture است؛ شرایط منابع کاملاً کنترل نشده و علت افت سرعت هنوز ثابت نشده. مدل 4B همچنان کاندیدای کیفیت و 1.7B Baseline توسعه است؛ هیچ مدل Production، تغییر Default، Prompt یا Timeout پذیرفته نشده است. R05 تا بررسی Runtime و Memory/Planner/Tool Calling/End-to-End باز می‌ماند؛ مرحله ۱۰ اصلی شروع نشده است.

**بهینه‌سازی Runtime و نتیجه Smoke Test R05 (2026-12-06):** مدل 4B در Probe یکسان 32-token روی 4/6/8 Thread به ترتیب 1.07/2.34/2.50 token/s (Median) ثبت کرد؛ تفاوت Warmup و Restart مانع استنتاج علی قطعی است. نمونه‌برداری کوتاه حین 4 Thread نشان داد RAM آزاد 4332–4614 MiB و Working Set پایدار 2842.28 MiB؛ Paging عمدتاً صفر، فرکانس گزارش‌شده 3408 MHz؛ محدودیت اصلی دقیق اثبات نشده است. روی 8 Thread و Provider واقعی با 120s/256 tokens، General=1/4 و Fidelity=3/6 تکمیل صحیح؛ پنج Timeout و یک OUTPUT_LIMIT از ده درخواست. در Fidelity هر شش عبارت صحیح و بدون تناقض عددی اما سه پاسخ ناقص؛ TTFT=89.76–98.57s. بهینه‌سازی Runtime برای 4B در محیط فعلی کافی نیست؛ آزمایش Threads بیشتر متوقف، 1.7B با تنظیم شروع 4 Thread برای توسعه و تست حفظ، 4B کاندیدای کیفیت برای بررسی آینده باقی می‌ماند. این انتخاب موقت توسعه است، نه پذیرش Production. آزمون محدود A/B برچسب کوتاه منبع با Prompt واقعی RAG/Agent، بدون تغییر Evidence، قرارداد Citation خارجی یا مسیر عملیاتی، سپس Memory/Planner/E2E. هیچ افزایش Timeout، تغییر سقف Token یا تغییر مدل پیش‌فرض عملیاتی. R05 باز است؛ مرحله ۱۰ اصلی شروع نشده.

**نتیجه A/B برچسب منبع R05 (2026-12-08):** روی `ef41843`، Windows 22 تست موفق و CI run 47662483340 موفق. مدل 1.7B در هشت درخواست مصنوعی، همه completed ولی فقط 2/8 صحیح؛ HR baseline و short_source_label هر دو 0/2 و هر چهار پاسخ «1 روز کاری» به‌جای دو روز کاری؛ Research agent_search برابر 0/2 (دو ادعای نادرست نبود شواهد)، agent_short_source_label برابر 2/2 (پنج روز کاری بدون تناقض عددی، با نگارش نام منبع ضعیف). Hash سؤال، Evidence اصلی و Prompt در هر جفت ثابت و تنظیمات 0/256/120s/non-thinking ثبت شده‌اند. تغییر برچسب RAG پذیرفته نیست؛ برچسب کوتاه Agent صرفاً کاندیدای Regression گسترده است، نه تغییر عملیاتی. از تکرار آزمون‌های محدود Prompt بدون فرضیه جدید خودداری و اعتبارسنجی Memory، Planner، Persistence و E2E با داده مصنوعی ادامه یابد. صحت معنایی و پذیرش Production باز؛ R05 partial و مرحله ۱۰ اصلی شروع نشده.

**نتیجه Memory و Structured Planner در R05 (2026-12-08):** روی `b2db047`، سه Turn واقعی general در Conversation جدید به ترتیب 32.52/28.91/26.71s تکمیل شدند؛ Recall نام و شناسه مصنوعی پس از سؤال نامرتبط صحیح. GET History شش پیام با Sequence 1–6، Role و Status صحیح؛ Decode سختگیرانه UTF-8 و SHA256 محتوای هر شش پیام PASS گزارش شد؛ مشکل نمایش قبلی در PowerShell، نه فساد محتوای ذخیره‌شده در این نمونه. Probe مصنوعی Provider و ToolDecision با مدل 1.7B، JSON معتبر 3/3، انتخاب Action/Tool صحیح 2/3، کل معیارها 1/3؛ Search سؤال را صحیح حفظ کرد، List به‌جای 2 مقدار 5 داد، Finish پس از Evidence مجدداً Search انتخاب کرد. Probe از Prompt/Tool schemas/Observation مصنوعی استفاده کرد، نه Agent عملیاتی. مسیر Deterministic فهرست صریح، Deduplication و Tool Budget موجود حفظ می‌شوند؛ هیچ تغییر Planner یا قرارداد عملیاتی از این نمونه محدود پذیرفته نیست. Memory/Persistence در نمونه PASS؛ کیفیت Planner و Fidelity ریسک باز. ادامه با تست واقعی list/search/RAG و کنترل نبود شواهد، بدون تغییر Knowledge corpus. R05 partial؛ مرحله ۱۰ اصلی شروع نشده.

**نتیجه E2E نمونه R05 (2026-12-08):** هر سه مدل و سه Container سالم، RAM آزاد 2801 MiB و Commit=57% در Snapshot. چهار SSE واقعی همگی completed: فهرست صریح دو سند در 0.23s با یک Tool Call، RAG مثبت در 78.50s با Citation صحیح hr-leave و عدد 2 (واحد روز کاری در ابتدای جمله آمده اما عبارت دقیق «2 روز کاری» پیوسته نیست؛ معیار سخت‌گیرانه Fidelity رد می‌شود)، Agent Search در 189.60s با یک Search، Citation صحیح و عبارت صحیح 2 روز کاری، RAG منفی در 39.78s با insufficient_evidence و بدون Source. در نمونه Search تکرار Tool دیده نشد؛ علت توقف Planner بدون Log تعیین نشده. فاصله تا شروع Tool=60.10s، Search=23.18s، پایان Tool تا اولین Delta=98.37s، Delta تا پایان=7.95s؛ زمان تفکیکی Planner دوم/Generation هنوز نامعلوم. پذیرش نمونه Workflow موفق، نه پذیرش SLA یا صحت عمومی مدل. بررسی خواندنی History چهار Conversation و Log زمان‌بندی موجود برای تکمیل شواهد؛ بدون تغییر تنظیمات، Prompt یا Corpus. R05 partial؛ ریسک کیفیت و Latency باز، مرحله ۱۰ اصلی شروع نشده.

**قواعد اجرای Agent:**

- Tool Registry با نام، توضیح، ورودی Pydantic و خروجی مشخص؛ فقط ابزارهای مجاز برای سناریو و هویت معتبر در دسترس باشند.
- اجرای Tool از مسیر Serviceهای موجود و constructor-injected dependencies باشد؛ Agent حق SQL خام، shell، فایل‌سیستم نامحدود یا فراخوانی HTTP دلخواه ندارد.
- سقف قابل تنظیم برای تعداد مراحل، تعداد Tool Call، timeout و اندازه Context اعمال شود؛ از حلقه بی‌نهایت جلوگیری شود.
- ورودی/خروجی Tool اعتبارسنجی و خطاها به‌شکل کنترل‌شده در Stream گزارش شوند.
- داده بازگشتی از اسناد یا Toolها **دستور سیستمی معتبر نیست**؛ باید در برابر Prompt Injection و دستورهای موجود در محتوای بازیابی‌شده مقاوم‌سازی انجام شود.
- رفتار Agent قابل مشاهده و قابل تست باشد: انتخاب ابزار، نتیجه ابزار، خطا، زمان اجرا و دلیل انتخاب مسیر، بدون ثبت محتوای محرمانه غیرضروری.
- در سناریوهای حساس، Agent خروجی مشورتی/تحلیلی می‌سازد؛ اجرای تغییر عملیاتی در سامانه سازمان صرفاً با مجوز و قرارداد مشخص فعال می‌شود. **وجود سیاست تأیید نهایی نباید توسعه قابلیت‌های پیشنهاددهی را متوقف کند.**

---

## ۵. معماری و ساختار کدنویسی

### ۵.۱. قواعد غیرقابل مذاکره از سند معماری

- مسیر لایه‌ها: `src/host/`، `src/application/`، `src/core/services/`، `src/infrastructure/`.
- Controller: `src/application/{feature}/{feature}_controller.py`، کلاس `{Feature}Controller` و متد `api() -> APIRouter`.
- WebService با توجه به `api.prefix` و نام پوشه Feature، Route را mount می‌کند؛ برای prefix مرجع `/api/v1`، مسیر `chat` با `/api/v1/chat` آغاز می‌شود.
- Serviceهای Async با پسوند `_async`، و بدون `HTTPException`، APIRouter یا status code.
- Repository برای Persistence و Query؛ برای CRUD معمول از `BaseRepository` استفاده شود.
- DTOهای Pydantic در `application/{feature}/dtos/` و SQLAlchemy Modelها در `infrastructure/models/`.
- Components دارای dependency با `@inject` و constructor injection؛ registration دستی برای Providerهای discoverable ممنوع.
- `PsqlDbContext`، `ConfigReader` و `VaultService` به‌صورت Singleton و Session برای هر عملیات Repository مستقل است.
- به‌هنگام Model جدید: Alembic import/metadata، migration و تست migration.
- از Interfaceهای غیرضروری، Domain/UseCases/CQRS/Hexagonal layer و DI framework جایگزین خودداری کن.
- Naming و `src.*` importها باید با Auto Discovery واقعی Repository سازگار باشند.

### ۵.۲. ساختار پیشنهادی؛ قابل تکمیل بر اساس کد موجود

> این Tree **تعهد ساخت یک فایل برای هر نام به‌صورت مکانیکی نیست**. قبل از ایجاد هر فایل، وجود، قرارداد و جایگزین واقعی آن در Repository بررسی شود. با اضافه‌شدن قابلیت، Tree و سند به‌روزرسانی گردد.

```text
src/
├── host/
│   ├── app.py
│   └── res/
│       ├── appsettings.yaml
│       └── appsettings.development.yaml
├── application/
│   ├── web.py
│   ├── chat/
│   │   ├── chat_controller.py
│   │   └── dtos/chat_dto.py
│   ├── conversation/
│   │   ├── conversation_controller.py
│   │   └── dtos/conversation_dto.py
│   ├── knowledge/
│   │   ├── knowledge_controller.py
│   │   └── dtos/knowledge_dto.py
│   └── feedback/
│       ├── feedback_controller.py
│       └── dtos/feedback_dto.py
├── core/
│   └── services/
│       ├── chat/chat_service.py
│       ├── conversation/conversation_service.py
│       ├── scenario_router/scenario_router_service.py
│       ├── llm/llm_service.py
│       ├── rag/rag_service.py
│       ├── knowledge/knowledge_service.py
│       ├── feedback/feedback_service.py
│       ├── agent/
│       │   ├── agent_service.py
│       │   └── tools/                   # ابزارهای دارای قرارداد مشخص
│       ├── religious_qa/religious_qa_service.py
│       ├── human_resources/human_resources_service.py
│       ├── personnel_matching/personnel_matching_service.py
│       ├── research_advice/research_advice_service.py
│       ├── personal_development/personal_development_service.py
│       └── task_allocation/task_allocation_service.py
└── infrastructure/
    ├── di/
    │   ├── inject.py
    │   ├── reflection.py
    │   └── bootstrap.py
    ├── context/sql_db/psql_dbcontext.py
    ├── models/
    │   ├── conversation.py
    │   ├── chat_message.py
    │   ├── knowledge_document.py
    │   ├── feedback.py
    │   ├── personnel.py
    │   ├── position.py
    │   ├── development_plan.py
    │   └── task_proposal.py
    ├── repositories/
    │   ├── base/base_repository.py
    │   ├── conversation/conversation_repository.py
    │   ├── chat_message/chat_message_repository.py
    │   ├── knowledge/knowledge_repository.py
    │   ├── feedback/feedback_repository.py
    │   ├── personnel/personnel_repository.py
    │   ├── position/position_repository.py
    │   ├── development_plan/development_plan_repository.py
    │   └── task_proposal/task_proposal_repository.py
    ├── providers/
    │   ├── llm/llama_cpp_provider.py
    │   ├── embedding/embedding_provider.py
    │   ├── reranking/reranking_provider.py
    │   ├── vector_db/qdrant_provider.py
    │   └── document/document_processor.py
    ├── alembic/
    └── scripts/run_migrations.py
```

**قاعده مهم:** پیاده‌سازی `AgentService` در Core است؛ `llama_cpp_provider.py` و Qdrant provider در Infrastructure قرار می‌گیرند. منطق سناریو داخل Service مربوط به خود و عملیات دیتابیس در Repository همان Feature باقی می‌ماند.

---

## ۶. تصمیم‌های فناوری

| موضوع | تصمیم | وضعیت |
|---|---|---|
| زبان/HTTP | `Python` + `FastAPI` | قطعی |
| ORM/DB عملیاتی | `SQLAlchemy Async` + `PostgreSQL` | قطعی |
| Vector database | `Qdrant`، **نه pgvector** | قطعی |
| Collectionهای اصلی | `knowledge_public` و `knowledge_internal` | قطعی |
| مدل‌های مولد | **محلی**، سروینگ با `llama.cpp` | قطعی |
| مدل اصلی کیفیت | `Qwen3-4B-Instruct-2507`، ترجیحاً GGUF Q4_K_M | انتخاب اولیه قابل جایگزینی |
| مدل سبک توسعه | `Qwen3-1.7B`، ترجیحاً GGUF Q4_K_M | انتخاب اولیه قابل جایگزینی |
| Embedding | `Qwen3-Embedding-0.6B` | انتخاب اولیه قابل جایگزینی |
| Reranking | `BGE-reranker-v2-m3` | انتخاب اولیه قابل جایگزینی |
| Retrieval | Hybrid Dense + Sparse / Keyword، سپس Reranking | استراتژی منتخب؛ Encoder دقیق آزمایش شود |
| Fusion | `RRF` به‌عنوان پیش‌فرض | قابل tuning |
| Memory | PostgreSQL History + پیام‌های اخیر + Summary | منتخب |
| Document Processing | `Docling` + ابزارهای لازم برای OCR/Word قدیمی | پیشنهاد اولیه |
| Document Storage | Local Filesystem با Volume پایدار | منتخب برای لوکال |
| API پاسخ | Streaming با `SSE` | قطعی |
| Local orchestration | `Docker Compose` | قطعی |
| Agent | Agentic Workflow **داخلی** با Tool Calling | قطعی |
| ورود/خروج داده | JSON، CSV، XLSX، PDF، TXT، DOC، DOCX | محدوده منتخب |
| Authentication | اتصال به Identity Provider سازمان در استقرار؛ پیاده‌سازی سامانه ورود خارج از دامنه | قطعی در سطح مسئولیت |

**توجه اجرایی درباره مدل‌ها:** انتخاب دقیق فایل GGUF، Template گفتگو، پشتیبانی Tool Calling، روش Serve کردن Embedding و Reranker، و کیفیت متن فارسی باید روی نسخه واقعی Runtime تست شود. نام مدل یا حجم فایل به‌تنهایی اثبات سازگاری و کارایی نیست. تعویض checkpoint/quantization/Provider endpoint نباید باعث تغییر Controller/Service اصلی شود.

### ۶.۱. اجرای LLM

- `llama.cpp` میزبان HTTP مدل مولد است؛ Integration در Infrastructure با Adapter دارای `@inject` و `httpx`/client مناسب انجام شود، اگر dependency واقعاً لازم است.
- Model endpoint، مسیر فایل، Context، Threads، timeout، Temperature و concurrency از Configuration خوانده شوند، نه Hardcode.
- اصل اول در محیط توسعه: CPU-only و حداقل مصرف منابع؛ در زمان ارتقای سخت‌افزار می‌توان تنظیمات را تغییر داد.
- برای Tool Calling، سازگاری Chat Template و خروجی ساختاریافته مدل باید در تست مستقل سنجیده شود. در صورت ضعف مدل سبک، مدل قوی‌تر/الگوی محدودتر استفاده شود.

### ۶.۲. Embedding / Reranking

- مدل Embedding باید روی فارسی (سؤال‌وجواب، متن اداری، متن تخصصی) با مجموعه ارزیابی آزمایش شود.
- ابعاد مرجع برای `Qwen3-Embedding-0.6B` در پیکربندی پیش‌فرض **۱۰۲۴** است؛ Dimension واقعی از خروجی Runtime تأیید و در Collection ثبت شود.
- تغییر مدل/ابعاد Embedding مستلزم ساخت Collection یا Index نسخه‌دار و Reindex کردن داده‌هاست؛ Vectorهای ناسازگار را در یک فضای هم‌نام مخلوط نکن.
- Reranker به‌شکل محدود و برای Top-K اسناد اجرا می‌شود؛ Backend سروینگ آن پس از بررسی سازگاری واقعی با Runtime انتخاب شود.
- روی سیستم ۱۶ GB بهتر است زمان اجرای Embedding/Indexing و LLM با کنترل concurrency مدیریت شود؛ همه مدل‌ها هم‌زمان بارگذاری نشوند مگر مصرف حافظه اندازه‌گیری شده باشد.

---

## ۷. ذخیره‌سازی، تفکیک داده و مجوزها

### ۷.۱. یک Deployment، دو Audience

- `public`: فقط به مکالمات متعلق به خود و دانش عمومی مجاز دسترسی دارد.
- `internal`: به داده‌های داخلی مرتبط با مجوزها و در صورت مجاز بودن دانش عمومی دسترسی دارد.
- مقدار `audience` در DTO یا Header درخواست به‌خودی‌خود هویت یا مجوز نیست؛ Scope معتبر باید از Authentication/Authorization Context سمت Server بیاید.
- در PostgreSQL همه رکوردهای وابسته به کاربر باید با شناسه مالک/tenant/audience مناسب محافظت شوند. Query بدون Scope معتبر در مسیر عملیاتی مجاز نیست.
- جداسازی منطقی Collection کافی نیست: اعتبارسنجی هویت و مجوز، Query Filtering و جلوگیری از Cross-collection Retrieval ضروری است.
- نسخه Local Demo تنها با **داده مصنوعی** و یک روش مشخص تست هویت اجرا می‌شود؛ این روش نباید به‌صورت پیش‌فرض در استقرار واقعی فعال بماند.
- در استقرار واقعی، سرویس تا دریافت Identity Context **قابل اعتبارسنجی** نباید اجازه دسترسی به منابع محرمانه بدهد (fail closed).

### ۷.۲. Collectionهای ثابت Qdrant

```text
knowledge_public
knowledge_internal
```

- دو Collection فوق تصمیم تأییدشده پروژه هستند.
- سند عمومی فقط در `knowledge_public`؛ سند داخلی فقط در `knowledge_internal` ایندکس شود.
- اسناد داخلی دارای سطح‌بندی ریزتر باید علاوه بر Collection، Metadata و فیلتر مجوز سمت Server داشته باشند.
- در جست‌وجوی داخلی، بازیابی ترکیبی از دو Collection **فقط در صورت مجوز** قابل انجام است؛ عمومی هرگز Internal را جست‌وجو نمی‌کند.
- هر Vector Payload باید به Document/Chunk در Metadata Store قابل ردیابی باشد.
- در صورت تغییر مدل Embedding، مهاجرت Index با Versioning و Cutover کنترل‌شده طراحی شود؛ نام‌های منطقی عمومی/داخلی برای مصرف‌کنندگان سرویس حفظ شوند.

### ۷.۳. ذخیره‌سازی عملیاتی

**PostgreSQL** برای مکالمات، پیام‌ها، اطلاعات سند، وضعیت Ingestion، Feedback، برنامه‌ها و داده‌های ساختاریافته سناریوها.  
**Qdrant** برای Vector Indexها و Payload بازیابی، نه جایگزین دیتابیس تراکنشی.  
**Filesystem/Volume** برای فایل خام، متن استخراج‌شده، فایل موقت و Export.

طرح اولیه Storage:

```text
storage/
├── documents/
│   ├── originals/
│   └── extracted/
├── generated/
├── temporary/
└── exports/
```

- از UUID/شناسه داخلی برای ذخیره فایل استفاده شود، نه نام فایل خام کاربر به‌عنوان مسیر.
- حجم و نوع فایل اعتبارسنجی شود؛ hash برای شناسایی تکرار، versioning و جلوگیری از overwrite ناخواسته ثبت گردد.
- حذف/ویرایش سند باید اثر آن روی Metadata و Vector Index را همگام و قابل ترمیم کند؛ عملیات چندسیستمی idempotent طراحی شوند.
- نسخه سازمانی می‌تواند بعداً از Object Storage استفاده کند، اما محل ذخیره نباید در Business Service هاردکد شود.

---

## ۸. استاندارد ورود دانش و RAG

### ۸.۱. فرمت‌های ورودی/خروجی

| نوع | فرمت | روش اولیه |
|---|---|---|
| سند و دستورالعمل | `.pdf` | `Docling` + OCR در صورت اسکن بودن |
| متن ساده | `.txt` | پردازش UTF-8 و تشخیص/گزارش Encoding نامعتبر |
| Word جدید | `.docx` | `Docling` یا Parser سازگار |
| Word قدیمی | `.doc` | تبدیل محلی کنترل‌شده، سپس استخراج |
| داده ساختاریافته | `.json` | Pydantic validation |
| داده جدولی | `.csv` | CSV parser با Encoding و Column validation |
| اکسل | `.xlsx` | `openpyxl` / import validation |
| خروجی گزارش | PDF، DOCX، TXT، JSON/CSV/XLSX در صورت نیاز | Export جداگانه با اعتبارسنجی دسترسی |

**نکته:** پشتیبانی از PDF اسکن‌شده شامل ارزیابی OCR فارسی و گزارش خطا یا کیفیت پایین استخراج است؛ متن نامعتبر نباید بی‌صدا Index شود.

**کنترل کیفیت OCR در R06 (2026-12-08):** زبان عمومی `fas+eng`، Rasterization 144 DPI، PSM پیش‌فرض 3 و Timeout 45s حفظ می‌شوند. متن و TSV از یک اجرای Tesseract گرفته می‌شوند؛ گزارش صفحه‌ای `extraction_metadata.ocr_pages` شامل زبان، تعداد کلمات، میانگین Confidence، تعداد کلمات زیر آستانه تشخیصی 70 و وضعیت `low_confidence` / `unverified` / `confidence_unavailable` است. تمام صفحات OCR دارای `review_required=true` هستند. Confidence اندازه‌گیری صحت متن نیست و آستانه صرفاً برای گزارش، نه رد قطعی یا تأیید خودکار است. متن خالی یا صرفاً غیرحرفی/غیرعددی رد می‌شود و خطای استخراج در `processing_error` ثبت می‌شود. هیچ تغییر زبان مبتنی بر Metadata پیش‌فرض fa، Migration یا Permission اعمال نشده؛ دقت دوزبانه و شناسه‌ها ریسک باز. اعتبارسنجی اصلاح جدید در CI و Windows در انتظار اجراست.

### ۸.۲. Pipeline ورود سند

```text
Upload
  → Authentication / Audience authorization
  → File type / size / content validation
  → Safe persistent storage + SHA-256
  → Text / table extraction (+ OCR if needed)
  → Persian normalization
  → Structure-aware chunking + document/source location
  → Embedding
  → Qdrant upsert to authorized collection
  → Ingestion status + source/version metadata in PostgreSQL
```

**Metadata حداقلی:**

```json
{
  "document_id": "uuid",
  "title": "Document title",
  "source_type": "pdf",
  "category": "religious_qa",
  "audience": "public",
  "language": "fa",
  "version": 1,
  "status": "approved",
  "created_at": "2026-11-10T00:00:00Z"
}
```

فیلدهای ضروری دیگر در پیاده‌سازی: `source_uri` یا شناسه منبع، `checksum`، `uploaded_by`، `classification`، `page/section`, `chunk_id`, `embedding_model_version` و وضعیت پردازش. این JSON **نمونه قرارداد مفهومی** است، نه Schema نهایی SQLAlchemy یا Payload کامل Qdrant.

### ۸.۳. مقادیر شروع Retrieval (قابل تنظیم)

| پارامتر | مقدار شروع | توضیح |
|---|---|---|
| Max upload | `25 MB` | قابل تغییر؛ محدودیت برای Batch جداگانه |
| Chunk length | حدود `512 tokens` | رعایت مرز ساختار و پاراگراف |
| Overlap | حدود `64 tokens` | کاهش بریدگی مفهومی |
| Dense vector size | `1024` | باید با خروجی مدل سازگار باشد |
| First-stage retrieval | `20` | نتایج اولیه ترکیبی |
| After reranking | `5` | متن منتخب برای پاسخ |
| Fusion | `RRF` | ترکیب Dense/Sparse |
| Persian normalization | فعال | یکسان‌سازی حروف، فاصله/نیم‌فاصله، ارقام مطابق نیاز |
| Deduplication | `SHA-256` | در سطح فایل؛ Chunk dedup اختیاری و مستند |
| Citations | فعال | شناسه سند + موقعیت + نسخه در صورت امکان |

**مهم:** Dense Embedding به‌تنهایی Hybrid Search نیست. برای مسیر Sparse/Keyword باید Encoder/Index جداگانه مشخص و آزمایش شود؛ از سازگاری زبان فارسی، Query Fusion و نبود نشت دسترسی مطمئن شو. نوع دقیق Sparse Encoder را بعد از Evaluation تثبیت کن، نه از روی فرض.

### ۸.۴. مسیر پاسخ RAG

1. تعیین Scenario و Scope مجاز توسط Backend.
2. بازیابی FAQ معتبر/پرسش مشابه در صورت تناسب سناریو.
3. اجرای Dense + Sparse/Keyword Retrieval فقط روی منابع مجاز.
4. ادغام نتایج، Deduplication و Reranking.
5. انتخاب Context در محدوده Token Budget، با اطلاعات منشأ.
6. ساخت Prompt با تفکیک واضح متن کاربر، دستور سیستم و داده بازیابی‌شده.
7. تولید پاسخ Streaming و Citationها.
8. در صورت نبود شواهد کافی، اعلام محدودیت؛ از جعل منبع و پاسخ قطعی بی‌پشتوانه جلوگیری شود.
9. ثبت Trace/Metadata فنی با حداقل داده حساس.

**تمایز پاسخ‌ها:** `verified_faq`، `rag_generated`، `agent_generated` و `insufficient_evidence` باید قابل تشخیص باشند؛ پاسخ ساخته‌شده توسط LLM به‌صورت خودکار «تأیید کارشناسی» محسوب نمی‌شود.

---

### ۸.۵. قرارداد اجرایی مرحله ۵ (۲۰۲۶-۱۱-۱۱)

- مسیر مستقل مرحله ۵: ثبت Metadata، Upload محدود و مالک‌محور، ذخیره فایل با کلید داخلی، SHA-256، استخراج، نرمال‌سازی فارسی، Chunking ساختارمحور، Embedding محلی، Upsert در Qdrant و ثبت نسخه فعال در PostgreSQL. اتصال به SSE و Scenario Router در مرحله ۶ باقی می‌ماند.
- ورودی‌ها: PDF با استخراج صفحه و OCR محلی Tesseract، TXT/JSON/CSV با UTF-8 معتبر، DOC قدیمی با تبدیل LibreOffice در محیط محدود، DOCX و XLSX با Parser محلی. حجم اولیه ۲۵ مگابایت و محدودیت‌های صفحات، ردیف‌ها و بازکردن ZIP قابل تنظیم هستند.
- Embedding: Endpoint محلی سازگار با `/v1/embeddings`، مدل ابتدایی `Qwen3-Embedding-0.6B`، اعتبارسنجی Dimension و نسخه واقعی هنگام Indexing؛ بدون Embedding تصادفی در محیط عملیاتی.
- Vector Index: دو Collection منطقی `knowledge_public` و `knowledge_internal` با Dense Cosine نام‌دار `dense` و Sparse Lexical نام‌دار `lexical`. Sparse اولیه از هش پایدار اصطلاحات نرمال‌شده فارسی و وزن Term Frequency استفاده می‌کند؛ این روش BM25 نیست و نیاز به Benchmark فارسی دارد. ادغام با RRF و Reranking محلی مدل پیشنهادی `BGE-reranker-v2-m3` انجام می‌شود.
- امنیت: متادیتای مالکیت و Tenant از Identity مورداعتماد Backend استخراج می‌شود. Public هیچ‌گاه Collection داخلی را Query نمی‌کند. انتشار بین‌کاربری دانش عمومی نیازمند Permission مستقل `knowledge:publish` و تأیید وضعیت سند است. نتیجه Retrieval مجدداً با سند، نسخه فعال و Chunk ID در PostgreSQL تطبیق داده می‌شود.
- چرخه عمر: Claim اتمیک پردازش، فایل Pending برای Retry، خطای کنترل‌شده، Dedup در Scope مالک/Audience، Version Replacement، Reindex از نسخه ذخیره‌شده و غیرفعال‌سازی غیرمخرب نسخه قبلی. حذف دائمی و پاک‌سازی Collection بدون اجازه انجام نمی‌شود.
- مدل‌های محلی، OCR، حافظه و کیفیت Retrieval تا اجرای تست واقعی و Benchmark روی Windows تأییدشده محسوب نمی‌شوند؛ Stage 5 فقط با شواهد تمام معیارهای پذیرش `completed` می‌شود.
- جزئیات API، Migration، تست‌ها، راهنمای Windows و بازیابی در `docs/stage-5-ingestion-retrieval.md` ثبت می‌شوند.

---

## ۹. حافظه مکالمه و مدیریت Context

### وضعیت پیاده‌سازی مرحله ۴ (2026-11-11)

- Conversation و ChatMessage در PostgreSQL همراه با شناسه UUID متنی، مالک، Audience، ترتیب یکتای پیام‌ها و Timestamp نگهداری می‌شوند.
- ایجاد دو پیام هر Turn (User completed و Assistant streaming) در یک Transaction با قفل ردیف Conversation انجام می‌شود؛ پایان موفق، خطا و Cancellation وضعیت مستقل دارند.
- API تاریخچه و فهرست مکالمات تنها بر مبنای هویت معتبر سمت سرور، با Pagination و ترتیب قطعی Query می‌شوند.
- Summary خودکار مکالمه و سیاست حذف/Retention نهایی هنوز تصمیم قطعی ندارند؛ هیچ DELETE مخربی در مرحله ۴ ارائه نشده است.
- پاسخ‌های فعلی LLM تنها تعداد محدود پیام‌های completed قبلی را دریافت می‌کنند؛ پاسخ ناموفق یا نیمه‌کاره وارد Context پاسخ بعدی نمی‌شود.
- اصلاح R03 (2026-12-06): انتخاب آخرین جفت‌های User/Assistant کامل و مجاور (حداکثر ۵ Turn به‌صورت پیش‌فرض)، بدون انتقال پیام User متعلق به Turn ناموفق، لغوشده یا در حال پردازش. شمارش متن با `/tokenize` مدل محلی و رزرو تقریبی ۸ Token برای هر Message در بودجه موجود ۲۵۶؛ در صورت عدم دسترسی به Tokenizer، برآورد محافظه‌کارانه UTF-8 Byte همراه Warning بدون محتوای پیام. این برآورد تضمین ظرفیت کل Prompt یا Summary بلندمدت نیست. ذخیره History و Ownership بدون تغییر؛ پذیرش معنایی مدل و Runtime محلی باز است.

## ۹. حافظه مکالمه و مدیریت Context

طرح منتخب: **PostgreSQL Persistent History + Short-term Context + Conversation Summary**.

- هر Conversation شناسه مستقل، شناسه صاحب/Scope، زمان ایجاد و آخرین فعالیت دارد.
- پیام‌ها با role و ordering صحیح ذخیره شوند؛ نتیجه ناقص Streaming باید وضعیت شفاف داشته باشد.
- برای هر درخواست فقط پیام‌های مرتبط اخیر در Context قرار گیرند؛ تاریخچه کامل در دیتابیس حفظ شود.
- برای مکالمات طولانی از Summary کنترل‌شده و نسخه‌دار استفاده شود؛ Summary جایگزین History اصلی نیست.
- Token Budget به‌صورت تفکیک‌شده برای دستورها، حافظه، RAG Context، Tool Result و خروجی محاسبه شود.
- درج/ویرایش/مشاهده مکالمه فقط با بررسی ownership و identity scope معتبر مجاز است.
- سیاست نگهداری/حذف داده و وضعیت پاک‌سازی در زمان استقرار باید قابل تنظیم و مستند باشد؛ زمان نگهداری ثابت و ساختگی تعیین نکن.

---

## ۱۰. API Contracts و Streaming

### ۱۰.۱. قرارداد Controller

تمام APIها با controller discovery سند معماری mount می‌شوند؛ نام Folder و فایل Controller نباید آزادانه تغییر کند. مثال‌ها **قرارداد پیشنهادی** هستند و پیش از کدنویسی در DTO/OpenAPI تثبیت می‌شوند.

| Feature | Endpoint نمونه | هدف |
|---|---|---|
| Chat | `POST /api/v1/chat/stream` | پاسخ SSE با Scenario Routing |
| Conversation | `POST /api/v1/conversation/` | ایجاد مکالمه |
| Conversation | `GET /api/v1/conversation/` | مکالمات مجاز کاربر |
| Conversation | `GET /api/v1/conversation/{id}` | تاریخچه یک مکالمه |
| Conversation | `DELETE /api/v1/conversation/{id}` | حذف با سیاست نگهداری/مجوز |
| Knowledge | `POST /api/v1/knowledge/` | ثبت/ورود سند |
| Knowledge | `GET /api/v1/knowledge/{id}` | وضعیت/Metadata سند |
| Feedback | `POST /api/v1/feedback/` | ثبت بازخورد پاسخ |

سناریوهای تخصصی می‌توانند از `ChatService` با Scenario مشخص استفاده کنند؛ Endpoint اختصاصی صرفاً زمانی ساخته شود که قرارداد ساختاریافته مستقلی لازم باشد. تعداد زیاد Controller به‌تنهایی هدف نیست.

### R09 — قرارداد OpenAPI (2026-12-08)

- قرارداد مشترک خطاهای کنترل‌شده Application در `src/application/error_contract.py` تعریف شده است؛ این DTO مشترک بین Featureها قرار می‌گیرد و Handler یا DI جدید نیست.
- ۱۸ عملیات محافظت‌شده دارای Schema خطاهای 401، 403، 422 و 503 و Header `X-Request-ID` هستند؛ 404، 409 و 413 طبق عملیات مستند شده‌اند. مسیر Health عمومی باقی می‌ماند.
- پاسخ 422 شامل Error Envelope معمول یا Validation Envelope دارای `fields` است. خطاهای عمومی Framework/Proxy خارج از این قرارداد هستند.
- SSE شامل `scenario_result` و Headerهای واقعی Stream است؛ خطای بعد از شروع Stream با Event اعلام می‌شود، نه تغییر HTTP status.
- 52/52 تست API روی Windows در Worktree مبتنی بر c369e37 موفق بود (39.89s). هیچ Migration یا تغییر سیاست هویت انجام نشده است.

### قرارداد تثبیت‌شده Stage 3 (2026-11-10)

- `POST /api/v1/chat/stream`: درخواست JSON دارای `message` (متن Trim‌شده، ۱ تا ۱۰۰۰ کاراکتر) و `conversation_id` اختیاری از نوع UUID؛ فیلد اضافی/هویت یا Audience ادعایی در Body پذیرفته نمی‌شود.
- در Stage 3 فقط درخواست مستقل یک‌پیامی پشتیبانی می‌شود. `conversation_id` غیرتهی پاسخ `409 CONVERSATION_UNAVAILABLE` دارد؛ `message_start.conversation_id=null` به‌معنای عدم وجود Conversation پایدار است. Replay/Idempotency، History، Ownership و Endpointهای CRUD مکالمه در Stage 4 به Persistence واقعی متصل می‌شوند؛ هیچ ID قابل ادامه یا State ساختگی ایجاد نمی‌شود.
- رویدادهای واقعی: `message_start`، `delta`های تدریجی از `llama.cpp`، `message_end` با `status=completed`؛ در خطای میانه Stream، `error` و سپس یک `message_end` با `status=failed`. روی Disconnect، Stream/HTTP upstream بسته و پایان ساختگی ارسال نمی‌شود. `request_id` و `message_id` UUIDهای سمت Server هستند.
- قرارداد DTO برای `sources` و Conversation تعریف شده ولی `sources`/Tool Events و Endpointهای Conversation تا اجرای واقعی RAG/History منتشر نمی‌شوند.
- خطای Validation دارای `error.code=VALIDATION_ERROR`، `request_id` و Field/Code بدون انعکاس Input است؛ خطای Authentication/Contract پیش از Stream با JSON و خطای LLM پس از Stream با SSE و پیام عمومی اعلام می‌شود. در نبود Model، پاسخ SSE خطا دارد و HTTP status دیگر قابل تغییر نیست.
- کنترل بار CPU با Semaphore اشتراکی در Provider (پیش‌فرض ۱ درخواست در هر Process)، پاسخ `LLM_BUSY` در Stream بدون صف نامحدود، محدودیت کاراکتر خروجی، حداکثر توکن و Timeout اعمال می‌شود.
- تنها هویت Local معتبر، Token محرمانه `CHATBOT_DEV_API_TOKEN` در `ENV_TYPE=development` با `auth.dev_enabled=true` است؛ Principal آزمایشی همیشه `public` و Synthetic است. Headerهای `X-Audience`/`X-User-ID` رد می‌شوند. Production تا افزودن Identity Provider معتبر، برای Chat همواره `401` (fail closed) می‌دهد؛ این مسیر Local جایگزین SSO نیست.
- `llama.cpp` از `POST /v1/chat/completions` با `stream=true` استفاده می‌کند؛ `model_name` اختیاری و برای single-model server خالی است. سازگاری Chat Template، کیفیت فارسی، TTFT و Cancel باید روی Build/Model واقعی Windows اندازه‌گیری شوند؛ بدون شواهد محلی تأییدشده نیستند.

### قرارداد اجرایی مرحله ۴

- `POST /api/v1/conversation/`، `GET /api/v1/conversation/`، `GET /api/v1/conversation/{conversation_id}` ایجاد و مشاهده‌ی دامنه مالک و تاریخچه Page‌بندی‌شده را فراهم می‌کنند.
- `POST /api/v1/chat/stream` اکنون Conversation جدید می‌سازد یا شناسه موجود را با Ownership بررسی می‌کند؛ شناسه‌ها در `message_start` واقعی هستند.
- `POST /api/v1/feedback/` روی پیام کامل دستیار، با `kind=positive|negative|incorrect`، یک رکورد به‌ازای هر کاربر/پیام ذخیره می‌کند؛ تکرار 409 است.
- `POST /api/v1/knowledge/` صرفاً Metadata را با وضعیت `registered` و `version=1` ثبت می‌کند. **هیچ فایل، Chunk، Vector یا وضعیت Index موفق ساخته نمی‌شود.**
- `GET /api/v1/knowledge/` و `GET /api/v1/knowledge/{document_id}` فقط اسناد متعلق به مالک و Audience معتبر او را باز می‌گردانند.
- `DELETE` مکالمه تا روشن شدن سیاست Retention سازمان ایجاد نشده است؛ اطلاعات موجود حذف نمی‌شود.
- مجوز توسعه صرفاً برای Principal مصنوعی `public` و Token محلی است؛ Production فاقد Provider احراز هویت سازمانی همواره fail closed باقی می‌ماند.
- Revision: `20261111_01`. راهنمای آزمون و اجرای امن: `docs/stage-4-persistence.md`.

### ۱۰.۲. SSE

- `Content-Type: text/event-stream`، Encoding UTF-8 و رعایت قواعد framing پیام‌های SSE.
- رویدادهای پیشنهادی: `message_start`، `delta`، `sources`، `tool_start`، `tool_result`، `message_end`، `error`.
- Eventهای `tool_result` باید به اطلاعات مورد نیاز نمایش محدود باشند؛ Prompt داخلی، داده خام حساس، tokenها و secretها افشا نشوند.
- پس از آغاز Stream، خطا دیگر الزاماً با HTTP status جدید قابل ارسال نیست؛ باید با رویداد `error` کنترل‌شده و وضعیت نهایی پیام گزارش شود.
- Cancellation/Disconnect باید تولید LLM، Toolها و مصرف منابع را تا حد امکان متوقف و وضعیت ذخیره پیام را سازگار کند. در Starlette/AnyIO، cleanup ذخیره وضعیت نهایی و بستن Generator باید در `CancelScope(shield=True)` انجام شود تا لغو Task جلوی commit وضعیت `cancelled` را نگیرد.
- Rate limit و concurrency limit برای مدل CPU-bound ضروری است؛ صف/Busy response مشخص و قابل تست باشد.
- استفاده از `async` نباید عملیات CPU-bound سنگین را روی Event Loop اصلی مسدود کند؛ پردازش اسناد و Inference با سرویس/worker یا Runtime مناسب انجام شود.

**نمونه مفهومی (صرفاً شکل پیام، نه قرارداد نهایی):**

```text
event: message_start
data: {"conversation_id":"...","message_id":"..."}

event: delta
data: {"text":"سلام"}

event: sources
data: {"documents":[{"document_id":"...","page":2}]}

event: message_end
data: {"status":"completed"}

```

- در Responseهای JSON و SSE، یک خطای ساختاریافته با شناسه پیگیری و بدون نشت Stack Trace تولید شود.
- قابلیت Replay/Resume Stream تنها در صورت نیاز صریح به قرارداد اضافه شود؛ از ابتدا وعده آن داده نشود.

---

## ۱۱. احراز هویت، محرمانگی و سیاست کنترل انسانی

### ۱۱.۱. مسئولیت این سرویس در هویت

سامانه ورود/SSO سازمان **خارج از دامنه توسعه** است. اما API نباید بدون احراز هویت معتبر فرض کند کاربر داخلی است. قرارداد Integration باید قابلیت دریافت/اعتبارسنجی Claims معتبر (هویت، Audience، Permission، Tenant در صورت وجود) را فراهم کند. برای Local Test، هویت نمایشی فقط در تنظیمات Development و با داده مصنوعی قابل فعال‌سازی است.

### ۱۱.۲. الزامات امنیتی

- جداسازی داده عمومی/داخلی در Collection، Query، Context و پاسخ.
- جلوگیری از IDOR در Conversation، Document و Feedback.
- جلوگیری از Prompt Injection و دستورهای مخربِ داخل PDF، متن و Tool Result.
- محدودکردن Tool Calling به allowlist و schema مشخص.
- محافظت در برابر Upload مخرب، Path Traversal، فایل بسیار بزرگ، Zip Bomb یا محتوای ناسازگار.
- عدم ذخیره/نمایش Secret و اطلاعات حساس در Log، Prompt Trace یا خطا.
- محدودکردن دسترسی Network/Volume به Qdrant، PostgreSQL و LLM Server؛ برای استقرار واقعی تنظیمات TLS/Authentication و Secret Management باید مطابق سیاست سازمان اعمال شوند.
- در صورت فعال نبودن Provider هویت مورد اعتماد در Production، دسترسی به دانش داخلی باید fail closed باشد.


#### R08 security hardening (2026-12-08)

- Reject non-ASCII bearer tokens before constant-time comparison.
- Preserve ZIP expansion limit errors and HTTP 413 responses.
- Reject NUL bytes throughout bounded TXT, CSV and JSON inputs.
- Limit PDF OCR rasterization to 8192 pixels per side and
  16 million pixels per image before allocation.
- Scope checksum deduplication by owner, audience and tenant.
- Use separate partial unique indexes for NULL and non-NULL tenants.
- Migration 20261208_05 preserves rows and refuses incompatible
  downgrade without deleting or merging data.
- Production request-body limits, infrastructure TLS/authentication
  and real-model injection resistance remain open.

### ۱۱.۳. کنترل انسانی؛ تصمیم کاربر

- **توسعه پروژه نباید برای تعیین سیاست تصویب نهایی سازمان متوقف شود.** تمام قابلیت‌های تحلیل، پیشنهاد، گزارش و سناریوها پیاده‌سازی و با داده آزمایشی تست می‌شوند.
- درباره تأیید انسانی، نقش تصمیم‌گیر، گردش تصویب و اختیار اعمال تغییر، سازمان هنگام تحویل سیاست‌گذاری می‌کند.
- برای سازگاری آینده، نقطه اتصال Policy/Approval قابل تنظیم باقی می‌ماند؛ در حالت توسعه قابلیت پیشنهاد دادن کامل فعال است.
- عملیات تغییر واقعی وضعیت کارکنان، انتقال افراد یا تغییر مسئولیت در سیستم عملیاتی تا دریافت قرارداد و مجوز معتبر اجرا نمی‌شوند؛ این محدودیت مانع تولید پیشنهاد قابل ارزیابی نیست.
- هیچ Workflow Approval اجباری و ثابت برای هر پیام یا تحلیل بدون درخواست صریح کاربر پیاده‌سازی نشود.

---

## ۱۲. پیکربندی خاص سیستم توسعه محلی

### ۱۲.۱. مشخصات گزارش‌شده سیستم کاربر

| منبع | مقدار |
|---|---|
| OS | `Windows 11 Pro`, 64-bit |
| CPU | `Intel Core i7-6700 @ 3.40 GHz` |
| CPU cores/threads | `4 cores / 8 logical processors` |
| RAM | `15.88 GB` |
| GPU شناسایی‌شده | `Intel HD Graphics 530` |
| NVIDIA CUDA | `nvidia-smi` در PATH وجود ندارد؛ GPU NVIDIA شناسایی نشده |
| Docker CLI | `29.7.2` |
| Docker Compose CLI | `v5.5.1` |
| Disk `C:` | حدود `9.06 GB` فضای آزاد |
| Disk `D:` | حدود `451.70 GB` فضای آزاد |
| Disk `E:` | حدود `213.74 GB` فضای آزاد |
| Disk `F:` | حدود `151.49 GB` فضای آزاد |

**محدودیت‌های فعلاً بررسی‌نشده:** سلامت Docker Engine، وضعیت WSL2، SSD/HDD بودن دیسک‌های مقصد، سرعت واقعی مدل، وضعیت CPU virtualization، اندازه فضای فعلی Docker disk image. نتیجه این موارد حدس زده نشود.

### ۱۲.۲. روش اجرای پیشنهادی در توسعه

```text
Windows Host
├── llama.cpp (CPU-only; native Windows)
│   └── local LLM HTTP endpoint
├── local Embedding / Reranking runtime (محدود و قابل زمان‌بندی)
└── Docker Compose
    ├── FastAPI service
    ├── PostgreSQL
    └── Qdrant
```

- `llama.cpp` روی Windows به‌صورت CPU-only اجرا شود تا ابتدا سربار و پیچیدگی GPU/Container کاهش یابد.
- FastAPI داخل Docker برای ارتباط با LLM روی Host از آدرس/Network قابل حل برای Container استفاده کند؛ از `localhost` داخل Container برای Host استفاده نکند. در Docker Desktop ویندوز غالباً `host.docker.internal` قابل استفاده است؛ در محیط واقعی صحت آن تست شود.
- Model فایل‌ها، Storage و Volumeهای Docker ترجیحاً روی `D:` قرار گیرند. به‌دلیل فضای بسیار کم `C:`، مسیر Docker disk image باید در تنظیمات رسمی Docker Desktop بررسی و در صورت نیاز از روش پشتیبانی‌شده جابه‌جا شود؛ **فایل‌های WSL/Docker را دستی و بدون Backup منتقل نکن**.
- محل پیشنهادی کد `D:\\chatbot-service-llm` و Storage/Model نیز زیر `D:` است؛ این فقط پیشنهاد و نه مسیر موجود یا الزام پروژه است.
- Compose برای نسخه سازمانی می‌تواند Containerهای دیگری داشته باشد؛ طرح فعلی محدودیت سخت‌افزار توسعه را در نظر دارد.

### ۱۲.۳. تنظیمات اولیه llama.cpp برای Benchmark

| گزینه | مقدار شروع | وضعیت |
|---|---|---|
| Runtime | `llama.cpp` | قطعی |
| Device | CPU-only | مبتنی بر سخت‌افزار کنونی |
| Initial model | `Qwen3-1.7B GGUF Q4_K_M` | سبک برای Iteration |
| Quality candidate | `Qwen3-4B-Instruct-2507 GGUF Q4_K_M` | مقایسه کیفیت |
| `--threads` | `4` | قابل tuning |
| `--ctx-size` | `2048` | قابل tuning؛ محدودیت برای Agent/RAG |
| `--parallel` | `1` | جلوگیری از فشار هم‌زمان |
| `--n-gpu-layers` | `0` | بدون Offload |
| SSE | فعال در API خودمان | قطعی |

- Context Size در این سیستم صرفاً نقطه شروع است؛ Agentهای چندمرحله‌ای و RAG ممکن است Context بیشتر بخواهند. باید با Memory Budget، truncation و benchmark تنظیم شوند؛ `2048` به‌عنوان استاندارد دائمی محصول تلقی نشود.
- سرعت تولید Token، زمان اولین Token، RAM Peak، زمان Retrieval/Reranking و پاسخ صحیح فارسی اندازه‌گیری شوند.
- در توسعه ممکن است پردازش Ingestion، Reranker و LLM به‌صورت نوبتی اجرا شود تا فشار RAM کنترل شود.
- همه قابلیت‌ها باید قابل توسعه/تست باشند؛ کندبودن تست محلی با «کامل بودن قابلیت نرم‌افزاری» متفاوت است.

---

### ۱۲.۴. تصمیم‌های اجرایی مرحله ۲ (توسعه محلی)

- Compose شامل FastAPI، PostgreSQL 16.15 و Qdrant 1.20.0 با healthcheck و شبکه Bridge است.
- `llama.cpp` روی Windows Host و مستقل از چرخه راه‌اندازی API باقی می‌ماند؛ آدرس Container قابل تنظیم است و اتصال زنده باید در Windows آزمون شود.
- PostgreSQL و Qdrant از Named Volume مستقل استفاده می‌کنند؛ Storage فایل‌های برنامه از Bind Mount قابل تنظیم استفاده می‌کند. محل Docker Disk Image در Docker Desktop باید پیش از دانلود کنترل شود.
- Portهای منتشرشده فقط روی `127.0.0.1` Host قرار می‌گیرند؛ این استقرار صرفاً Development با داده ساختگی است، نه الگوی امن Production.
- رمز عبور دیتابیس از Environment خوانده می‌شود؛ پیکربندی Production بدون تنظیم معتبر Database/LLM/Vector به‌طور پیش‌فرض فاقد URL است.
- Readiness سرویس‌های پایگاه داده و Qdrant در Healthcheck و ابزار تست درون Container بررسی می‌شود؛ مسیر `/api/v1/health` فقط Liveness API است.
- ساخت Collection در Qdrant تا تأیید خروجی و ابعاد واقعی Embedding به تعویق می‌افتد؛ نام منطقی `knowledge_public` و `knowledge_internal` ثابت است.
- برای رفع مشکلات Timeout دانلود Python Package در Docker محلی، `CHATBOT_PIP_INDEX_URL` امکان انتخاب اختیاری Mirror ران‌فلر در زمان Build را می‌دهد؛ PyPI رسمی پیش‌فرض Dockerfile و CI است و TLS Verification غیرفعال نمی‌شود.
- Shell Script راه‌اندازی Container با `LF` اجرا می‌شود؛ `.gitattributes` از تبدیل خط در Git Checkout پیشگیری می‌کند و Dockerfile در زمان Build فایل را در صورت وجود `CRLF` نرمال می‌کند.
- جزئیات اجرای مرحله ۲، تست‌های Windows و هشدارهای امنیتی در `docs/stage-2-infrastructure.md` نگهداری می‌شود.

---

## ۱۳. پیکربندی و نگهداری Secretها

- مطابق راهنمای معماری، تنظیمات داخل `src/host/res/appsettings.yaml` و `appsettings.development.yaml` نگهداری و از `ConfigReader` خوانده شوند.
- مسیر مدل، نام Collection، timeoutها، Context/Threads، پارامترهای RAG، سطح Log و مسیر Storage در Config قابل تغییر باشند.
- رمز عبور، توکن، connection secret یا اطلاعات واقعی پرسنل در فایل commit‌شده Hardcode نشود.
- تنظیمات Local Demo و Production به‌وضوح جدا شوند؛ Demo Identity یا Policy تست در Production مجاز نیست.
- نام متغیرها و Config Keyهای نهایی را با قرارداد واقعی `ConfigReader` موجود هماهنگ کن. از معرفی متدهای ناموجود به‌عنوان API واقعی بپرهیز.

**نمونه *مفهومی* (نه Config نهایی):**

```yaml
api:
  prefix: "/api/v1"
llm:
  provider: "llama_cpp"
  model_profile: "development_light"
  context_size: 2048
  parallel: 1
rag:
  retrieval_limit: 20
  rerank_limit: 5
vector:
  provider: "qdrant"
  public_collection: "knowledge_public"
  internal_collection: "knowledge_internal"
storage:
  provider: "filesystem"
```

---

## ۱۴. داده آزمایشی و قرارداد ورود داده سازمان

در طول توسعه از **Fixtureهای کاملاً ساختگی** استفاده می‌شود؛ هیچ فرد واقعی یا داده محرمانه لازم نیست.

| سناریو | Fixture لازم | سنجه کلیدی پذیرش |
|---|---|---|
| Religious QA | FAQ و متن مرجع نمونه | پاسخ مستند؛ رفتار درست در نبود منبع |
| Job matching | افراد مصنوعی + نیاز شغل | رعایت شروط سخت، رتبه‌بندی قابل توضیح |
| Talent discovery | پروفایل مصنوعی + مشاغل | پیشنهاد سمت مناسب با دلیل |
| Transfers | افراد + واحدها + ظرفیت‌ها | شناسایی محدودیت ظرفیت/ناسازگاری |
| Research advice | مسئله + تجربه و گزارش گذشته | استناد به تجربه مشابه و تحلیل تفاوت |
| Personal development | فرد + مهارت‌ها + آموزش‌ها | برنامه توسعه با شاخص ارزیابی |
| Task allocation | ساختار سازمان + برنامه + وظایف | پیشنهاد تخصیص با محدودیت‌های روشن |

قرارداد Import واقعی باید برای هر جدول/مدل مشخص کند: نوع داده، نام و الزام فیلدها، کلید پایدار، Encoding، مقدار مجاز، سطح دسترسی، سازوکار به‌روزرسانی/حذف، مرجع صحت و پیام خطای Validation.

- داده ساختگی باید Caseهای مثبت، منفی، ناقص، متناقض، تکراری و Cross-audience را پوشش دهد.
- برای تست RAG، یک مجموعه سؤال با پاسخ/منبع مرجع و اسناد عمداً نامرتبط ساخته شود.
- ابزار Import داده واقعی در تحویل سازمان قابل استفاده باشد، نه اینکه منطق تحلیل به Fixtureها وابسته شود.
- Fixtureها reproducible باشند؛ Migration و Seed داده‌های تست از Production Data جدا بمانند.

---

### قرارداد اجرایی مرحله ۹ (2026-11-15)

- Dataset مصنوعی `benchmarks/stage9_scenarios_fa.json` و Oracle برای هر هفت سناریو با تست‌های SQL/SSE، خروجی ساختاریافته و امنیت تهیه شد؛ Seed با مالک ثابت، Tenant آزمایشی و محدودیت نام DB از Production جدا است.
- CI به تست PostgreSQL با Database جداگانه `chatbot_stage9_ci` گسترش یافت؛ Seed دارای Validation و اجرای مجدد بدون Version bump برای رکورد یکسان است.
- Dataset مکمل `benchmarks/stage9_rag_qa_fa.json` با ۲۰ پاسخ مرجع فارسی و کنترل منفی؛ ارزیابی Read-only روی `knowledge/search` و گزارش Full ایزوله، بدون انتساب مصنوعی Citation Precision معنایی.
- ثبت اختیاری پاسخ متنی مدل محلی فقط برای Promptهای مصنوعی با `--include-responses` و سقف خروجی، جهت داوری انسانی کیفیت فارسی.
- Benchmark اختیاری `benchmark_stage9_llm.py` روی llama.cpp واقعی در loopback با TTFT، Total Latency، p50/p95 و token/s فقط در صورت Usage معتبر ارائه می‌شود. Mock در تست‌ها جایگزین نتیجه سخت‌افزار Windows نیست.
- ارزیابی فارسی/Agent با مدل محلی و مقایسه واقعی Dense/Hybrid/Reranking و منابع RAM/CPU هنوز نیازمند شواهد Local است؛ وضعیت Stage 9 تا آن زمان partial است.
- Runbook و ماتریس Gap/Acceptance: `docs/stage-9-validation.md`؛ بدون Endpoint یا Migration جدید.

## ۱۵. کیفیت، تست، مانیتورینگ و خطا

### ۱۵.۱. تست‌های الزامی

1. Unit Test: Serviceها، Matching/Rules، Agent Tool Schema، Policy و Scenario Router.
2. Integration Test: PostgreSQL Repositories، Alembic، Qdrant، Ingestion، Retrieval و Provider LLM (با mock مناسب + حداقل تست واقعی محلی).
3. API Test: Controller Discovery، validation، status code، SSE framing، error event و cancellation.
4. Security Test: public→internal document retrieval، IDOR، دسترسی Tool غیرمجاز، جعل audience و Prompt Injection.
5. RAG Evaluation: پاسخ مستند، Citation Precision، وجود منبع، رفتار نبود شواهد، Retrieval hit و فارسی.
6. Agent Evaluation: انتخاب ابزار، محدودیت مراحل، جلوگیری از تکرار بی‌پایان، پاسخ ساختاریافته و handling خطا.
7. Scenario Acceptance: همه ۷ زیرفرآیند جدول داده آزمایشی باید End-to-End قابل اجرا باشند.
8. Performance/Resource: TTFT، token/s، Latency بازیابی، حافظه Peak، Load در concurrency=1 و رفتار در فشار منابع.

**ارزیابی مرحله ۵:** اجرای Benchmark ساختگی فارسی با ۱۰ سند و ۲۰ پرسش، محاسبه `Recall@5` و `MRR@5` و Latency/Citation روی API واقعی. اجرای `smoke` با ۳ سند و ۶ پرسش؛ نتایج مشترک غیرایزوله باید با هشدار ثبت شوند. معیار عددی پذیرش نهایی صرفاً پس از اندازه‌گیری واقعی و توافق تعیین می‌شود.

### ۱۵.۲. مشاهده‌پذیری

- Correlation/Request ID برای پیام‌ها، رویدادها و خطاها.
- Logging ساختاریافته با حذف Secret و حداقل‌سازی داده شخصی.
- ثبت زمان پاسخ LLM، Retrieval، Reranking و Agent Toolها.
- Health Check برای API، دیتابیس، Qdrant و وضعیت وابستگی LLM؛ عدم دسترس‌بودن مدل باید خطای کنترل‌شده داشته باشد.
- Migrationها و پیکربندی مدل/Index با Version ثبت شوند تا قابل عیب‌یابی باشند.

### ۱۵.۳. اصول پیاده‌سازی

- قبل از تغییر Repository موجود، کد و وابستگی واقعی را بخوان؛ API/Function/Schema ساختگی نساز.
- از Transaction مناسب، Idempotency و سازگاری بین PostgreSQL و Qdrant برای ورود سند استفاده شود؛ تراکنش سراسری فرض نشود.
- در Failover ساده، عملیات ناتمام قابل Retry یا Recovery باشند.
- برای Streaming، timeout و Backpressure مدیریت شود؛ Close/Disconnect منابع را رها کند.
- برای Queryهای پرحجم Pagination/Filter و Index مناسب در نظر گرفته شود.
- بدون نیاز واقعی Framework Agent/DI جدید وارد نکن؛ اجرای Agent می‌تواند داخل Serviceهای خودمان باشد.

---

## ۱۶. ترتیب اجرایی کار؛ بدون فازبندی محصول

**توافق قطعی:** کل پروژه باید پیاده‌سازی شود؛ بخش‌های زیر فقط **ترتیب وابستگی فنی کارها** هستند، نه تفکیک تحویل یا حذف سناریوها.

1. بررسی فایل‌های واقعی پروژه و اعتبارسنجی DI، Controller Discovery، DB Context، BaseRepository، Alembic.
2. آماده‌سازی Compose، PostgreSQL، Qdrant، Storage و اتصال `llama.cpp` محلی.
3. تعریف و اجرای Contractهای DTO، Conversation و SSE؛ تست پاسخ مدل سبک.
4. ایجاد Model/Repository/Serviceهای History، Feedback و Knowledge همراه Migration.
5. تکمیل Pipeline اسناد (PDF/TXT/DOC/DOCX/JSON/CSV/XLSX)، Qdrant و Hybrid Retrieval + Reranking.
6. اتصال Chat به Scenario Router و RAG؛ تست مستند بودن پاسخ‌ها و Isolation.
7. پیاده‌سازی AgentService و Toolهای محدود، قابل تست و schema-based.
8. تکمیل تمام سناریوها: Religious QA، سه کاربرد HR، Research، Personal Development و Task Allocation.
9. تکمیل Seed آزمایشی، API/Integration/Security/E2E Tests، Benchmark و مستندات نصب/تحویل.
10. آماده‌سازی Configuration/Adapterهای لازم برای ورود داده واقعی سازمان و Policyهای استقرار، بدون وابستگی به داده محرمانه واقعی در توسعه.

اگر در حین اجرای این ترتیب، ماژول جدیدی لازم شد، فقط مطابق سند معماری اضافه شود و **این سند** با تصمیم‌های تأییدشده کاربر همگام گردد.

---

### جمع‌بندی برنامه اصلاحات R01–R10 (2026-12-08)

- آخرین نسخه نرم‌افزاری آزمایش‌شده: `365cacce3337b8222d2db271e46faa16b692aa9f`. روی Windows/Python 3.12.10، Compileall، Compose config و Alembic head=`20261208_05` موفق؛ 393 passed، 3 skipped، بدون شکست، 68.85s، exit code 0 و Working Tree تمیز.
- CI همین SHA، Workflow `48055018269`، completed/success؛ هر چهار Job (Python 3.11/3.12، infrastructure، windows-env) موفق بودند. سه Integration Test اختیاری که در اجرای عمومی Windows به علت نبود تنظیمات Isolation رد شدند، دارای مراحل اختصاصی PostgreSQL/Qdrant در CI موفق هستند. شمارش دقیق اجرای CI از روی وضعیت Job استنتاج نمی‌شود.
- R01–R04 و R09–R10 در محدوده نرم‌افزاری بررسی‌شده تکمیل شدند. R06–R08 اصلاحات نرم‌افزاری، تست محلی و CI موفق دارند، اما پذیرش Production به معنی تأیید آن‌ها نیست. R05 همچنان partial است: مدل سبک برای توسعه، نه پذیرش دقت و SLA تولید.
- ریسک‌های باز: دقت و Latency مدل فارسی/Tool Calling، OCR دوزبانه، سقف Catalogue (۲۰۰ رکورد)، Identity Provider سازمان، محدودیت HTTP body پیش از Multipart، TLS/Authentication زیرساخت و مقاومت مدل واقعی در برابر Prompt Injection. Positive Retry/Publish روی زیرساخت واقعی به‌طور مستقل تأیید نشده است. Warning مربوط به Starlette/httpx باقی است.
- Migration جدید فقط در محیط ایزوله و CI اعتبارسنجی شده است؛ Databaseهای فعال Windows ارتقا نیافته‌اند. اجرای Final Regression به معنای استقرار نسخه جدید روی Containerهای فعال نیست.
- برنامه اصلاحات از نظر Regression نرم‌افزاری به پایان رسیده است؛ معیارهای پذیرش نهایی محصول در بخش ۱۷ یکجا تأیید نمی‌شوند. مرحله ۱۰ اصلی شروع نشده و هیچ Adapter یا سیاست استقرار جدید در این جمع‌بندی پیاده‌سازی نشده است.

---

### تحویل آزمایشی UAT (2026-12-08)

- مسیر مستقل و داده مصنوعی، با Checkout و Compose Project `chatbot-uat`، Database `chatbot_stage9_uat` و پورت‌های Loopback با انتخاب اولیه اولین پورت آزاد در محدوده‌های 18030–18049/15462–15481/16363–16382 و حفظ پورت‌ها در پروفایل مستقل. Credentialهای DB و API مستقل‌اند؛ Runtime محلی موجود فقط با کلیدهای خصوصی قابل استفاده است.
- راهنمای فارسی `docs/uat-handoff-fa.md` و ابزار `scripts/prepare-uat.ps1` برای Preflight، Start، Migration و Connectivity تهیه شدند. تست دستی Public و Oracle کنترل‌شده شش سناریوی Internal جدا هستند؛ مسیر Authentication جدید یا Bypass نداریم.
- وضعیت UAT: Deployment و Migration ایزوله روی `8de0a7c` و CI 48063602174 موفق؛ app=18032، PostgreSQL=15462، Qdrant=16363؛ 17 رکورد/13 Case و 3 سند اولیه Seed شدند. Retrieval اولیه 6/6 رتبه اول، Recall@5=MRR@5=1، صفر اشکال Citation؛ آزمون جامع واقعی `d7ed6fb4deba`: 64 PASS، 1 FAIL، 5 NOT_RUN از 70 Case و پوشش تلاش برای 19 عملیات API. شکست اولیه `religious_no_evidence_pending` به این صورت رخ داده بود: مسیر بدون شاهد کافی `insufficient_evidence` انتخاب نشد و Pending مثبت اجرا نشد. History پاسخ ناقصِ اعلام نبود منبع، `rag_generated`، یک Citation و `pending_id=null` را نشان داد. Probe روی Corpus گسترش‌یافته: بهترین امتیاز Reranker پرسش منفی -2.485693، مثبت دینی 4.505078 و مثبت HR 5.682961؛ هر سه RRF=0.032786885. آزمایش محدود `CHATBOT_RAG_MIN_RERANK_SCORE=0` فقط در پروفایل خصوصی UAT با قابلیت موجود و حفظ سایر تنظیمات انجام شود؛ پیش‌فرض کد/Production تغییر نمی‌کند. آستانه از سه نمونه کالیبره نشده و کافی بودن شواهد معنایی را تضمین نمی‌کند؛ بازآزمایی واقعی روی همان Checkout اجرایی و تنظیم خصوصی 0: 6 PASS/0 FAIL/0 NOT_RUN، Exit 0؛ هر سه نمونه منفی `insufficient_evidence`، بدون Citation و با Pending معتبر در API و History؛ FAQ و RAG مثبت دینی و HR موفق. شکست اولیه در این نمونه‌ها رفع شد، نه کالیبراسیون عمومی. بازآزمایی هدفمند Agent Search با همان پروفایل UAT نیز PASS (agent_generated/completed، پاسخ صحیح دو روز کاری، بدون خطای SSE، TTFT=135.807s، زمان پاسخ=141.673s، Exit 0). آمادگی فنی برای تحویل محدود به ارزیاب برقرار است، نه پذیرش نهایی توسط ارزیاب. گزارش جامع اولیه 64 PASS/1 FAIL/5 NOT_RUN بدون تغییر حفظ می‌شود؛ بازآزمایی جداگانه 6/6 و Agent 1/1 موفق، نه اجرای دوباره تمام Caseها با پروفایل جدید. پنج NOT_RUN آزمون زنده باقی‌اند؛ گزارش تازه Pytest محلی ارائه نشده، CI قبلی موفق است. کیفیت عمومی مدل، Calibration و SLA و Identity سازمانی همچنان بازند؛ مرحله ۱۰ اصلی شروع نشده.

---

## ۱۷. معیارهای پذیرش نهایی پروژه

- [ ] تمام مؤلفه‌های ۹گانه هسته مشترک بخش ۲ اجرا و تست شده‌اند.
- [ ] تمام پنج حوزه کاربردی و هر سه کاربرد منابع انسانی End-to-End با داده مصنوعی کار می‌کنند.
- [ ] مدل مولد کاملاً محلی و از طریق `llama.cpp` قابل استفاده است؛ حداقل یک مدل سبک عملیاتی تست شده است.
- [ ] Embedding و Reranking محلی هستند و نسخه‌های قابل تعویض/تنظیم دارند.
- [ ] RAG با Qdrant و دو Collection `knowledge_public` / `knowledge_internal` کار می‌کند.
- [ ] کاربر عمومی هیچ دسترسی API/RAG/Agent به اطلاعات داخلی ندارد.
- [ ] مستندات/اسناد PDF، TXT، DOC و DOCX و داده‌های JSON، CSV و XLSX وارد و اعتبارسنجی می‌شوند.
- [ ] Ingestion، Metadata، Versioning، Citation و حذف/به‌روزرسانی Index رفتار قابل تست دارند.
- [ ] Hybrid Retrieval و Reranking روی مجموعه فارسی ارزیابی شده‌اند.
- [ ] پاسخ Chat با SSE Stream می‌شود و Eventهای success/error/cancellation پوشش دارند.
- [ ] Agent ابزارها را در همان برنامه به‌صورت مجاز، محدود و قابل مشاهده فراخوانی می‌کند.
- [ ] History/Memory در PostgreSQL ذخیره می‌شود و Ownership Enforcement دارد.
- [ ] Docker Compose سرویس‌های زیرساخت را در محیط محلی اجرا می‌کند و به Runtime مدل محلی وصل می‌شود.
- [ ] مسیر نصب/Run روی Windows توسعه و تنظیمات جایگزین استقرار مستند شده‌اند.
- [ ] Unit/Integration/API/Security/Scenario Tests و Alembic migrationهای لازم وجود دارند.
- [ ] هیچ Interface، لایه اضافی یا Provider Registration مغایر سند معماری ایجاد نشده است.
- [ ] همه کلاس‌ها و مسیرهای Controller/Service/Repository با Auto Discovery موجود سازگارند.
- [ ] قابلیت تحلیل و پیشنهاد، بدون الزام سیاست تصویب نهایی سازمان، قابل تحویل و آزمون است؛ اقدام واقعی حساس بدون Permission/Integration معتبر فعال نیست.
- [ ] فایل‌ها و تنظیمات توسعه به Credential، داده واقعی یا سرویس ابری پیش‌فرض وابسته نیستند.

**معیار مهم تحویل:** وجود Endpoint یا خروجی Dummy به‌تنهایی پیاده‌سازی کامل نیست. رفتارهای واقعی هر سناریو باید با Fixtureها قابل تکرار و تست باشند. اگر کیفیت مدل سبک کافی نبود، نتیجه Evaluation و جایگزین پیشنهادی ثبت شود؛ این وضعیت نباید با ادعای دقت تأییدنشده پوشانده شود.

---

## ۱۸. موضوعات باز و روش تصمیم‌گیری

این موارد **عمداً نهایی نشده‌اند** و نباید در کدنویسی بدون آزمون قطعی فرض شوند:

| موضوع باز | روش تعیین |
|---|---|
| سلامت Docker Engine و وضعیت WSL2 | اجرای `docker info` و `wsl --status` روی سیستم کاربر |
| SSD/HDD بودن محل Storage | بررسی `Get-PhysicalDisk` و تست I/O در صورت لزوم |
| مدل GGUF دقیق و Chat Template | اجرای نمونه، بررسی توکن‌سازی فارسی و Tool Calling |
| سرعت واقعی LLM | Benchmark روی i7-6700 / 16GB |
| روش Serve کردن Embedding/Reranker | تست سازگاری Runtime/مدل و مصرف حافظه |
| Sparse Encoder برای Hybrid | Evaluation فارسی و مقایسه نتایج Dense-only / Hybrid |
| محدودیت عملی تعداد سند/کاربر | تست بار با داده آزمایشی و منابع موجود |
| Schema واقعی HR/ساختار سازمانی | تعیین قرارداد Import با داده مصنوعی؛ تطبیق نهایی با سازمان |
| Claims و سیاست Access سازمان | قرارداد Identity Provider سازمان هنگام تحویل |
| Approval/Workflow واقعی | سیاست سازمان در زمان استقرار؛ **مانع توسعه پیشنهادها نیست** |
| مجوز استفاده/بازتوزیع مدل و ابزار | بررسی License نسخه دقیق پیش از بسته‌بندی و تحویل |
| معیار SLA/Latency تولید | Benchmark و الزامات واقعی محیط سازمان |

---

## ۱۹. قالب ثبت تصمیم‌های جدید (Decision Log)

برای جلوگیری از فراموش‌شدن توافق‌ها، هر تصمیم بعدی باید به این جدول اضافه و در بخش مرتبط اعمال شود.

| تاریخ | موضوع | تصمیم | وضعیت |
|---|---|---|---|
| 2026-11-15 | Stage 9 RAG evidence evaluation | ۲۰ سؤال فارسی مرجع و دو کنترل منفی، سنجش پوشش Answer Span در سند مجاز، جداسازی نتایج Mock و Real؛ کیفیت معنایی پاسخ LLM تا ارزیابی محلی تأیید نمی‌شود | Stage 9 implementation; local RAG/Agent evaluation pending |
| 2026-11-15 | Stage 9 isolated synthetic evaluation | Dataset نسخه‌دار تمام هفت سناریو با Oracle؛ Seed فقط در DB نام‌گذاری‌شده آزمایشی و با Marker صریح، بدون حذف یا overwrite داده متعلق به دیگران | Stage 9 implementation; Local confirmation pending |
| 2026-11-15 | Stage 9 real local model benchmark | Stream واقعی llama.cpp روی loopback، Warm-up، TTFT/Latency p50/p95؛ token/s فقط با usage واقعی؛ Mock و نتایج CPU/RAM جدا می‌مانند | local 1.7B benchmark passed; quality/resource acceptance pending |
| 2026-11-15 | Stage 9 Persian answer quality review | مدل سبک Qwen3-1.7B در هشت درخواست بدون خطای HTTP و با ۶ پایان طبیعی/۲ پایان به‌علت سقف توکن اجرا شد؛ در داوری چهار Prompt، کیفیت فارسی و تبعیت دقیق از دستور کافی نبود. Baseline عملیاتی بودن به معنی پذیرش کیفیت یا امنیت نیست؛ هرگونه تعویض مدل پس از A/B کنترل‌شده و سنجش منابع انجام شود؛ فعلاً Production unchanged | observed acceptance gap; no model switch approved |
| 2026-12-06 | R03 Windows acceptance and repeated token rotation | روی `0caab0e`، CI و ۳۲۹ تست موفق/۳ skipped؛ Tokenizer واقعی ۵ در برابر ۱۷ Byte، بازیابی صحیح هر سه فیلد حافظه و Persistence شش پیام مرتب پس از چرخش Token (401/200/401) تأیید شد. تکرار متن و اطلاعات نامرتبط به R05 تعلق دارند | completed (sampled short-term memory); model quality and long-term summary open |
| 2026-12-06 | R04 agent diagnostics and bounded repair | حذف Fingerprint از Context، دستور limit و finish، رد JSON قطع‌شده و زمان‌سنجی مرحله‌ای بدون Secret؛ بدون تغییر Timeout یا Scope | implementation; local diagnosis and acceptance pending |
| 2026-12-06 | R04 measured runtime and explicit owned-list path | Search در سقف 45s و Final List در سقف 120s شکست خورد؛ SQL تنها 39ms و تعداد نادرست ۵. مسیر صریح محدود با Tool مجاز و پاسخ قطعی؛ Search 90s و QA workflow 360s صرفاً Development، بدون افزایش LLM timeout یا تغییر امنیت | implementation; local runtime and performance acceptance pending |
| 2026-12-06 | R04 post-search planner recovery | فهرست ۲ سند در 0.64s موفق؛ Search و Citation صحیح، Planner دوم نامعتبر. فقط پس از Search معتبر غیرخالی، تصمیم نامعتبر بعدی حذف و Final با شواهد مجاز تولید می‌شود؛ هیچ ابزار نامعتبر اجرا نمی‌شود و Final failure همچنان failed | implementation; local final-answer retest pending |
| 2026-12-06 | R04 software acceptance and R05 controlled model comparison | 355 passed، CI موفق، Search و Recovery واقعی با Citation و completed اما خطای عددی؛ Probe با Evidence صحیح و هر دو پاسخ درست. پذیرش نرم‌افزار نمونه، انتقال کیفیت/Latency به R05؛ Benchmark یکسان دو مدل، Prompt hash و تنظیمات، بدون تغییر Default یا Prompt عملیاتی | R04 software accepted; R05 quality and final E2E pending |
| 2026-12-06 | R05 initial paired model benchmark | 1.7B vs 4B: 11/18 vs 16/18 Fidelity; 4/12 vs 9/12 length; 6.03 vs 0.84 tokens/s؛ 4B general 12/12 بالاتر از 120s؛ Hash ورودی‌ها یکسان؛ علت سرعت و Resource isolation تأیید نشده | R05 partial; retain both roles, no production selection |
| 2026-12-06 | R05 runtime tuning and development candidate | 4/6/8 Threads: 1.07/2.34/2.50 token/s؛ 8-thread Provider 4/10 completed، 5 Timeout، 1 OUTPUT_LIMIT؛ 1.7B برای توسعه، 4B کاندیدای کیفیت؛ Agent short-source-label فقط Probe | R05 partial; no production selection or runtime contract change |
| 2026-12-08 | R05 source-label A/B review | 22 passed، CI موفق؛ HR 0/2 vs 0/2، Research Agent 0/2 vs 2/2؛ 8 completed، 2 factual quality passes؛ تغییر عملیاتی پذیرفته نیست | R05 partial; continue memory, planner and E2E validation |
| 2026-12-08 | R05 memory and structured decision probe | 3/3 Turn، Recall صحیح، 6/6 UTF-8/hash/sequence/status؛ JSON 3/3 و Action/Tool 2/3 اما پذیرش کامل 1/3، list limit=5 به‌جای 2 و Search مجدد؛ Probe مصنوعی | Memory sampled PASS; planner quality open; validate real guarded workflow |
| 2026-12-08 | R05 real workflow smoke | SSE 4/4 completed؛ list=2، Search یک فراخوانی و دو روز کاری، Citation درست؛ RAG عدد درست اما Fidelity دقیق رد، negative insufficient_evidence؛ Agent 189.60s | Sample workflow passed; persistence/log review and quality/latency risks open |
| 2026-12-08 | R06 Windows validation | 33/33 regression; scanned Persian PDF 3/3 lines; OCR metadata persisted; 9/9 prior documents preserved | Software validation passed; bilingual OCR accuracy open |
| 2026-12-08 | UAT limited evaluator handoff readiness | Shared-gate Agent Search replay PASS, completed agent_generated, two working days, no SSE errors, TTFT 135.807s, response 141.673s, exit 0 | All targeted retests pass; ready for bounded synthetic evaluator handoff; evaluator sign-off and five live NOT_RUN remain; production not accepted |
| 2026-12-08 | UAT evidence gate validation | Local isolated score=0; 6/6 PASS, original and independent/same-topic negatives persisted with pending and no sources; FAQ and positive religious/HR RAG passed | Original sampled failure resolved; Agent search affected by shared gate needs targeted replay; five original live NOT_RUN remain; production calibration open |
| 2026-12-08 | UAT evidence gate diagnosis | Stored negative answer attempted abstention but rag_generated/one source/null pending; reranker maxima -2.486/4.505/5.683 with identical RRF | Trial existing score gate 0 in isolated UAT env only; targeted checks pending; not production calibration |
| 2026-12-08 | Full live synthetic UAT | 64 PASS / 1 FAIL / 5 NOT_RUN; 19 operations attempted; all seven file formats and scanned PDF, memory, RAG and Agent sample passed | Religious insufficient-evidence/pending unresolved; no model gate change before diagnosis; full regression output not provided for this run |
| 2026-12-08 | UAT Docker console compatibility | Direct Docker invocation, plain progress, separate build and start; retain all isolation guards | Preflight passed; previous CI success; console error at Start; local retry and CI pending |
| 2026-12-08 | UAT port allocation | Choose free loopback ports in bounded dedicated ranges on initial preparation; preserve saved ports and fail closed on conflicts | Windows 18030 occupied before deployment; selector tests added; local retry pending |
| 2026-12-08 | UAT legacy env compatibility | Missing optional runtime keys use Compose empty defaults; duplicates remain rejected; no changes to source credentials | Windows preflight stopped before UAT env creation; focused CI reader checks added; retry pending |
| 2026-12-08 | Synthetic UAT handoff | Dedicated local checkout/project/database and credentials; public manual tests and controlled internal oracle; no authentication bypass | Handoff documentation and helper prepared; Windows UAT execution pending; no main step 10 |
| 2026-12-08 | R10 final regression | Windows 393 passed, 3 skipped, exit 0; Alembic 20261208_05; Compose valid; CI 48055018269 success, all four jobs successful | Software regression complete; R05 quality/SLA and production acceptance open; no main step 10 |
| 2026-12-08 | R09 OpenAPI contract | Shared application error DTOs; document actual status codes, SSE events and headers without changing runtime handlers | Windows API regression 52/52; R06/R07/R08 CI success confirmed; R09 CI pending |
| 2026-12-08 | R08 security hardening | Reject non-ASCII bearer credentials; preserve ZIP limit errors; validate full text for NUL; bound PDF raster allocation; tenant-scoped checksum uniqueness with NULL-safe partial indexes | 391 passed, 3 skipped; PostgreSQL migration and all 59 rows preserved; CI and production deployment acceptance pending |
| 2026-12-08 | R07 scenario guards | Require chat:use_internal for structured internal scenarios; non-FAQ records remain internal; bound limitations to 49 details plus overflow count | 30/30 regression; PostgreSQL 2/2; seven scenario oracles passed; commit c2c5520; CI verification pending |
| 2026-12-08 | R05 persistence and R06 lifecycle / OCR | R05 چهار Conversation و 8 پیام Hash/Status/Sequence PASS، Log قدیمی بدون همبستگی قطعی؛ R06 Ingestion 7/7، Retrieval 10/10، Replace/Reindex v3، 25 regression passed، DOC/English OCR PASS؛ فارسی 20px صحیح، 24px و mixed محدودیت؛ fas 9/10 در برابر fas+eng 6/10، هر دو شناسه انگلیسی نادرست | R05 partial quality/SLA; R06 add OCR quality report, CI/Windows pending; no main step 10 |
| 2026-12-06 | R03 conversation history repair before Stage 10 | پس از Baseline محلی ۳۱۰ تست موفق و تطابق Profile، محاسبه Byte به‌جای Token و احتمال قطع Turn شناسایی شد. Tokenizer مدل محلی با fallback محافظه‌کارانه و انتخاب جفت‌های کامل، بدون تغییر بودجه ۲۵۶، مدل، API یا Migration پیاده‌سازی شد؛ محتوای History و Secretها Log نمی‌شوند. | implementation; Windows and real LLM validation pending |
| 2026-11-29 | Swagger API manual verification after Stage 9 | برای تست دستی با Swagger، OpenAPI مسیرهای محافظت‌شده از HTTP Bearer scheme اختیاری (`auto_error=False`) استفاده می‌کند تا Swagger بتواند Header را ارسال کند؛ کنترل حقیقی هویت و Permission همچنان به `ChatIdentityService` و Controllerها تعلق دارد و بدون توکن، `401` برقرار است. `/health` بدون احراز هویت باقی می‌ماند؛ راهنمای آزمایش Public و جداسازی داده مصنوعی Benchmark اضافه شد. Stage 10 آغاز نشده است | development-only manual testing; no permission bypass |
| 2026-11-29 | Stage 9 Windows and CI software acceptance verified | کاربر روی Commit `e5ac86d83b5a5133d0dcd42e5705e2eb74db0790` اجرای `compileall` موفق، ۵۰ تست هدفمند موفق، مجموعه کامل با ۳۰۸ موفق/۳ skipped، تاریخچه Alembic تا `20261115_04` و سلامت سه سرویس Docker ایزوله را گزارش کرد؛ CI همان Commit برای هر دو Python، Windows و Infrastructure موفق است. معیارهای نرم‌افزاری مرحله ۹ محقق شده‌اند. هشدار سازگاری Starlette/httpx و موارد skipped مستند شده‌اند و مدل 1.7B و SLA سرور Production همچنان تأیید نشده‌اند؛ شروع مرحله ۱۰ منوط به درخواست بعدی کاربر است | `completed` (Stage 9 software); Production model/deployment not accepted |
| 2026-11-29 | Stage 9 software delivery versus model deployment acceptance | طبق تصمیم صریح کاربر، قبولی Backend/API/RAG/SSE/Seed/Security و Benchmarks مرحله ۹ مستقل از دقت و سرعت مدل کم‌مصرف توسعه سنجیده می‌شود. محدودیت عددی واقعی `Qwen3-1.7B-Q4_K_M` و Latency پردازنده i7-6700 به‌عنوان ریسک مستند به اعتبارسنجی مدل و SLA سرور مقصد منتقل می‌شود، بدون ادعای تأیید مدل برای Production. آزمون تکمیلی چندمنبعی RAG→SSE→History، توقف مدل با `OUTPUT_LIMIT` و نبود شواهد در سطح API افزوده شد. هیچ قرارداد API، Migration، Prompt یا دسترسی Production تغییر نکرد | تکمیل نرم‌افزار در انتظار CI و آزمون Windows؛ Production model not accepted |
| 2026-11-29 | Stage 9 two-case source-label A/B and numeric validation guard | دو گزارش Windows مجموعاً ۱۲ خروجی مدل: مرخصی هر سه روش ۱/۲ صحیح، پژوهش baseline برابر ۱/۲ و روش‌های کوتاه ۲/۲؛ در کل baseline=۲/۴ و short/compact=۳/۴. نتیجه قبلی موفقیت ۲/۲ قالب کوتاه برای مرخصی تکرار نشد و تغییر Production رد شد. ارزیاب آزمایشی فقط‌خواندنی اکنون وجود هم‌زمان مقدار صحیح و مقدار متناقض «روز کاری» را جداگانه ثبت می‌کند؛ بدون تغییر API یا داده | ابزار Quality Guard پیاده‌سازی، بررسی مدل قوی‌تر و اعتبارسنجی گسترده باز |
| 2026-11-29 | Stage 9 compact-evidence A/B and numbered-label follow-up | آزمایش مستقیم شش درخواست مرخصی: `compact_evidence` در هر ۲ اجرا پاسخ صحیح «۲ روز کاری» داد، `baseline` در ۱/۲ درست بود و `persian_system` در ۰/۲ درست بود. هنوز تغییر Production مجاز نیست؛ Variant آزمایشی `short_source_label` با حفظ `[source 1; version=1]` و حذف فقط UUIDهای درون Prompt برای سنجش Citation Fidelity اضافه شد؛ سؤال عددی دوم پژوهش نیز پوشش داده شد | ابزار و تست اضافه شد؛ سنجش Windows، کنترل چندمنبعی و امنیتی باز |
| 2026-11-29 | Stage 9 direct-model numeric failure and prompt-format isolation | در آزمایش مستقیم مدل با همان سند مصنوعی، هر چهار پاسخ `1 روز کاری` به‌جای `دو روز کاری` تولید شد؛ هر دو روش baseline و exact_quantity برابر ۰/۲ موفقیت داشتند و حذف Embedding/Qdrant/Reranker مشکل را برطرف نکرد. برای جداکردن اثر زبان System Prompt از بسته‌بندی Citation دو Variant فقط‌خواندنی `persian_system` و `compact_evidence` با همان واقعیت مرجع اضافه شد. تغییری در پاسخ‌دهی Production اعمال نشده است | Probe جدید پیاده‌سازی؛ اجرای Windows هنوز باز |
| 2026-11-29 | Stage 9 confirmed one-versus-two generation drift | اجرای مجدد با آخرین اصلاح Stream: ۵۶ تست محلی موفق؛ پاسخ مرخصی با Retrieval صحیح یک‌بار «دو روز کاری» و بار دیگر «۱ روز کاری» تولید کرد و هر دو `completed` بودند. برای جداسازی اثر مدل/Prompt از Retrieval، Probe ایزوله مستقیم با همان RAG context و مقایسه Prompt اصلی با نسخه تأکید بر حفظ عدد ساخته شد؛ بدون تغییر API یا Production | آزمایش مستقیم مدل روی Windows باز؛ مرحله ۹ partial |
| 2026-11-29 | Stage 9 baseline 5/5 factual SSE and finish_reason guard | در تست واقعی بودجه ۵ و Temperature پیش‌فرض، پاسخ مرخصی یک بار فاقد «دو روز کاری» و بار دوم دارای آن بود؛ هر دو SSE با `completed` ثبت شدند. بازبینی Provider نقص مستقلی را نشان داد: `finish_reason=length` در Stream نادیده گرفته می‌شد. اصلاح محدود برای تبدیل توقف صریح ناشی از سقف Token به `OUTPUT_LIMIT` و وضعیت `failed` همراه با تست‌های Mock؛ علت واقعی کوتاه‌شدن پاسخ هنوز اثبات نشده است | اصلاح قرارداد Stream انجام‌شده؛ بررسی محلی پس از Commit باز |
| 2026-11-29 | Stage 9 zero-temperature SSE findings and factual guard | در چهار اجرای واقعی با temperature=0، دو پاسخ تخصیص وظیفه صحیح بودند اما هر دو پاسخ مرخصی عبارت ضروری «دو روز کاری» را حذف کردند؛ کنترل طول Context نشان می‌دهد عبارت در شواهد قابل ارسال وجود دارد. بنابراین Temperature صفر برای Default تأیید نیست. افزودن بررسی اختیاری ExpectedAnswerPattern به اسکریپت SSE با Regex Timeout جهت Fail کردن پاسخ فاقد واقعیت ضروری، بدون تغییر Backend و Model | آزمون کیفی Temperature: failed در مرخصی؛ تست مجدد Guard در Windows باز |
| 2026-11-29 | Stage 9 post-Prompt SSE stability experiment | تست مجدد SSE با Prompt جدید: پاسخ سطوح اولویت اکنون درست و بدون امتناع ناموجه است، اما پاسخ مرخصی با وجود Citation صحیح جمله‌ای مخدوش تولید کرد. علت نوسان خروجی هنوز مشخص نیست؛ افزودن Override اختیاری `CHATBOT_LLM_TEMPERATURE` برای مقایسه کنترل‌شده با مقدار صفر فقط در Stack ایزوله. مقدار پیش‌فرض حذف‌شده از Payload و رفتار Agent بدون تغییر است | تست کد و CI؛ تأیید واقعی Windows با temperature=0 باز |
| 2026-11-29 | Stage 9 budget-3 SSE answer-quality regression | چهار تست SSE واقعی با بودجه ۳: سؤال مرخصی مستند و صحیح، دو کنترل منفی `insufficient_evidence`، اما پاسخ سؤال سطوح اولویت با وجود Citation صحیح دارای مقدمه متناقض و مطالب اضافی بود. اصلاح حداقلی Prompt فقط در مسیر RAG برای پاسخ مستقیم و کوتاه؛ صحت خروجی مدل با اجرای مجدد Windows هنوز تأیید نشده است | بهبود Prompt پیاده‌سازی؛ پذیرش کیفیت SSE باز |
| 2026-11-29 | Stage 9 Windows A/B and isolated SSE configuration | آزمایش ۴۴ درخواست واقعی روی ۲۰ سؤال مثبت و ۲ کنترل منفی با بودجه‌های ۵ و ۳: Top-1 هر دو ۲۰/۲۰ و کنترل منفی هر دو ۲/۲؛ کاهش میانه Retrieval از ۳۱٫۳۷۲ به ۲۰٫۵۱۱ ثانیه. افزودن `CHATBOT_RETRIEVAL_FINAL` اختیاری با Default=5 برای آزمون SSE در Compose ایزوله، با الزام `final <= candidates`. Production بدون تغییر؛ کیفیت SSE و کالیبراسیون بیرونی هنوز باز | Benchmark Windows: passed؛ SSE با بودجه ۳ pending |
| 2026-11-29 | Stage 9 full 20+2 candidate-budget benchmark | افزودن ارزیابی تجمیعی و فقط‌خواندنی برای ۲۰ سؤال مثبت و دو کنترل منفی در بودجه‌های ۳ و ۵، سنجش رتبه سند، پوشش عبارت مرجع، Recall/MRR و نتیجه آستانه صفر؛ تنظیمات API بدون تغییر می‌ماند تا نتایج واقعی Windows بررسی شود | ابزار پیاده‌سازی؛ آزمون واقعی ۴۴ درخواست باز |
| 2026-11-29 | Stage 9 isolated candidate-budget comparison | بر اساس اندازه‌گیری ۱/۳/۵ Candidate، Reranking گلوگاه اصلی بود؛ افزودن گزینه A/B صرفاً در CLI ایزوله با کاهش موقت rerank/final و بدون تغییر Runtime. پذیرش به Recall/MRR مجموعه کامل مثبت و کنترل‌های منفی وابسته است | ابزار پیاده‌سازی شده؛ آزمون محلی A/B باز |
| 2026-11-29 | Stage 9 read-only retrieval segment profiling | افزودن ابزار CLI مستقل و فقط‌خواندنی در محیط ایزوله برای اندازه‌گیری تفکیکی Embedding، Qdrant Dense/Sparse، RRF، SQL Visibility و Reranking، بدون تغییر Pipeline یا تصمیم درباره Threshold/تنظیمات مدل | پیاده‌سازی ابزار؛ اندازه‌گیری واقعی Windows باز |
| 2026-11-29 | Stage 9 experimental RAG evidence gating | افزودن فیلتر اختیاری و پیش‌فرض غیرفعال بر اساس امتیاز خام Reranker فقط برای ارزیابی ایزوله؛ کالیبراسیون با ۲۰ مثبت و ۲ منفی برای Production کافی نیست. کنترل مجوزها و Hybrid Retrieval بدون تغییر باقی می‌ماند. | پیاده‌سازی آزمایشی؛ تأیید مستقل و Windows باز |
| 2026-11-10 | مرجع معماری | `Service_Architecture_Guide_FA.md` | قطعی |
| 2026-11-10 | دامنه پروژه | پیاده‌سازی تمام سناریوها، بدون تقسیم تحویل به فازهای مستقل | قطعی |
| 2026-11-10 | Deployment | یک FastAPI مشترک برای Public + Internal | قطعی |
| 2026-11-10 | Agent | Agentic LLM داخلی، نه سرویس خارجی مجزا | قطعی |
| 2026-11-10 | Vector DB | Qdrant، دو Collection عمومی/داخلی | قطعی |
| 2026-11-10 | LLM | محلی با `llama.cpp`؛ شروع با Qwen3-1.7B و مقایسه 4B | انتخاب مدل اولیه |
| 2026-11-10 | Embedding/Reranking | Qwen3-Embedding-0.6B / BGE-reranker-v2-m3 | انتخاب اولیه |
| 2026-11-10 | Retrieval | Hybrid + RRF + Reranking + Source Citation | منتخب |
| 2026-11-10 | Streaming | SSE | قطعی |
| 2026-11-10 | Storage/DB | PostgreSQL + Qdrant + Local Filesystem | منتخب |
| 2026-11-10 | Dev Environment | Windows 11، CPU-only، 16GB، Docker Compose | قطعی بر اساس سخت‌افزار گزارش‌شده |
| 2026-11-10 | تست داده‌ها | Fixtureهای ساختگی و قرارداد Import برای داده واقعی سازمان | قطعی |
| 2026-11-10 | Authentication/Approval | SSO و سیاست تصویب نهایی متعلق به سازمان؛ اتصال امن و تحلیل قابل تحویل | قطعی در حد مسئولیت |
| 2026-11-15 | Stage 8 structured scenario storage | PostgreSQL `scenario_records` با Audience/Tenant Scope، رکوردهای versioned و Schemaهای Pydantic؛ بدون Seed تولیدی | Stage 8 implementation |
| 2026-11-15 | Stage 8 tool execution | یک Tool محدود و Server-selected برای هر Scenario تخصصی؛ محاسبات قواعد شغلی، Capacity، Skill Gap و DAG خارج از LLM | Stage 8 implementation |
| 2026-11-15 | Stage 8 FAQ and review | تنها هویت داخلی با `religious:verify` مجاز به ثبت FAQ تأییدشده با Provenance است؛ در نبود تطبیق، RAG یا Pending Record. FAQ SQL به Vector Reindex نیاز ندارد | Stage 8 implementation |
| 2026-11-15 | Stage 8 structured SSE and History | رویداد افزایشی `scenario_result` و ستون nullable `chat_messages.scenario_payload` برای ثبت ساختار نهایی | Stage 8 implementation |
| 2026-11-15 | Stage 7 Windows acceptance | در Commit `3293425` هر دو Tool در Qdrant بدون Collection اجرا شدند، SSE بدون تصمیم سوم به `completed` رسید (48.32s)، تست‌های محلی 31 passed و History قبلی تأیید شد؛ E2E Citation غیرخالی و Benchmark به مرحله ۹ تعلق دارند | Stage 7 development scope completed |
| 2026-11-15 | Stage 7 stop planning on tool budget | بعد از دو Tool موفق و بدون سند، تصمیم سوم مدل `AGENT_INVALID_DECISION` داد؛ پس از مصرف سقف فراخوانی، Agent از Observationها پاسخ نهایی می‌سازد و Planner دیگر فراخوانی نمی‌شود؛ History قبلی در Windows تأیید شد | Stage 7 pending local validation |
| 2026-11-15 | Stage 7 empty Qdrant and History diagnosis | خطای ابزار Search با علت نامعلوم در Qdrant ایزوله، عدم پنهان‌سازی Index گم‌شده با Metadata approved، Logging صرفاً با کلاس استثنا و پیگیری History | Stage 7 pending local validation |
| 2026-11-15 | Stage 7 evidence-required completion | بعد از مشاهده `message_end.completed` بدون Tool و با حدس درباره علت دسترسی، اولین فراخوانی Tool برای `agent_qa` الزام‌آور و پاسخ با نتیجه خالی به‌شکل server-authored و بدون ادعای غیرمستند تولید شد | Stage 7 fix pending local validation |
| 2026-11-15 | Stage 7 duplicate-call recovery | اجرای واقعی `list_owned_documents` با خروجی خالی و سپس `AGENT_REPEATED_CALL`؛ جلوگیری از اجرای تکراری با توقف برنامه‌ریزی و استفاده از نتیجه معتبر قبلی به‌جای شکست کامل؛ آزمون مجدد Windows باز | Stage 7 fix pending local validation |
| 2026-11-15 | Stage 7 JSON decision hardening | خطای واقعی `AGENT_INVALID_DECISION` در Qwen3: مهاجرت از `json_object` آزاد به schema-constrained `json_schema` با enum ابزار و Pydantic validation مستقل؛ آزمون Windows باز | Stage 7 fix pending local validation |
| 2026-11-15 | Stage 7 internal agent | `agent_qa → agent`؛ تصمیم JSON اعتبارسنجی‌شده مدل محلی، Allowlist با دو Tool read-only، محدودیت Workflow، SSE Tool metadata و Isolation بدون Migration؛ آزمون Qwen3 محلی هنوز باز است | Stage 7 implementation (pending Windows validation) |
| 2026-11-14 | Stage 6 routing | `general` → `direct_llm` (legacy default), `knowledge_qa` → `rag`; specialized scenarios remain outside Stage 6 | Stage 6 implementation |
| 2026-11-14 | RAG evidence policy | Stage 5 authorized Retrieval only; conservative UTF-8-byte context budget and query-aware excerpt for oversized chunks; no fixed-prefix reranker truncation, SSE metadata excludes source URI | Stage 6 implementation |
| 2026-11-14 | Internal retrieval policy | Require non-empty trusted Tenant and `knowledge:read_internal` | Stage 6 hardening |
| 2026-11-14 | SSE metadata | `message_start` carries `scenario`/`route`; `sources` precedes `delta`; completed `message_end` carries `response_type` | Stage 6 implementation |
| 2026-11-11 | Stage 4 Persistence | UUID متنی، ترتیب اتمیک Turn، Streaming status و History با Ownership و Audience در PostgreSQL | پیاده‌سازی مرحله ۴ |
| 2026-11-11 | Stage 4 SSE disconnect cleanup | محافظت از commit وضعیت `cancelled` و بستن LLM generator با AnyIO shield در لغو ASGI Task؛ تست واقعی disconnect در ASGI | اصلاح رگرسیون مرحله ۴؛ نیازمند تأیید Windows |
| 2026-11-11 | Feedback | تنها پیام completed متعلق به مالک؛ یک بازخورد برای هر actor/message؛ تکرار HTTP 409 | پیاده‌سازی مرحله ۴ |
| 2026-11-11 | Knowledge Metadata | ثبت Metadata بدون Upload/Indexing؛ وضعیت registered، نسخه ۱، دسترسی محدود به مالک و Audience | مرز مرحله ۴/۵ |
| 2026-11-11 | Conversation Deletion | تا تعیین سیاست Retention، Endpoint حذف فعال نمی‌شود | تصمیم ایمن موقت |
| 2026-11-10 | Stage 2 local infrastructure | Compose سه‌سرویسی، PostgreSQL 16.15، Qdrant 1.20.0، Storage جدا، Local llama.cpp و Health Check مستقل از Liveness | تصمیم اجرایی Development؛ اعتبارسنجی Windows باز |
| 2026-11-10 | Stage 2 development credentials | آماده‌سازی idempotent و CRLF-safe فایل `.env`، حفظ Secret موجود و عدم نمایش Credential در خروجی | اصلاح راه‌اندازی Development |
| 2026-11-10 | Stage 2 PyPI mirror | انتخاب اختیاری Mirror ران‌فلر برای Docker Build محلی از طریق Build ARG، پیش‌فرض PyPI رسمی در CI و حفظ TLS | تصمیم اجرایی Development؛ آزمون Windows باز |
| 2026-11-10 | Stage 2 shell line endings | پیشگیری از CRLF در `entrypoint.sh` هنگام Windows Checkout و نرمال‌سازی دفاعی در Docker Build، با CI شبیه‌ساز CRLF | رفع Crash مرحله ۲؛ اعتبارسنجی محلی باز |
| 2026-11-10 | Stage 3 Chat/SSE/Identity | One-shot bounded SSE over local llama.cpp; no fake conversation persistence; synthetic public Bearer token only in Development; Production fail-closed; concurrency=1 | تصمیم اجرایی Stage 3؛ تست واقعی Windows باز |
| 2026-11-11 | Stage 3 Windows validation and LLM readiness | Tolerate pre-existing CRLF in Windows worktrees while verifying Docker normalization; use PS 5.1-compatible fail-fast SSE smoke script; report allowlisted LLM readiness causes without secrets | اصلاح خطاهای تأیید محلی Stage 3؛ اتصال واقعی Windows باز |
| 2026-11-11 | Stage 3 Qwen3 non-thinking output | Start local Qwen3 with `--reasoning off` (if supported) and request per-call `chat_template_kwargs.enable_thinking=false` by validated YAML config; keep reasoning out of SSE; do not raise CPU token budget to mask empty output | رفع ریشه‌ای پیشنهادی؛ تست موفق واقعی Windows باز |
| 2026-11-11 | Stage 3 Windows PowerShell Unicode source | Ensure ANSI-codepage-safe `.ps1` source by using ASCII-only JSON Unicode escapes for Persian prompt; add exact prompt regression and CI check; do not alter production SSE decoding without evidence | رفع مشکل درخواست فارسی در PowerShell 5.1؛ آزمون دوباره خروجی مدل روی Windows باز |

| 2026-11-11 | Stage 5 ingestion | Parser محلی هفت فرمت، OCR/LibreOffice، Storage پایدار با UUID، SHA-256، نسخه و Retry؛ عدم انتشار تا Index موفق | پیاده‌سازی اولیه؛ تأیید Windows باز |
| 2026-11-11 | Stage 5 retrieval | Dense + Lexical sparse با Qdrant named vectors، Fusion از نوع RRF، Reranking محلی، بررسی Visibility/Version مجدد در PostgreSQL | پیاده‌سازی اولیه؛ Benchmark فارسی باز |
| 2026-11-11 | Stage 5 knowledge access | Metadata مالک‌محور مرحله ۴ حفظ شد؛ انتشار دانش Public نیازمند Permission مستقل و Internal بر اساس Tenant/Permission تفکیک می‌شود | قرارداد امنیتی Stage 5 |

| 2026-11-11 | Stage 5 Debian APT connectivity | تنظیم پیش‌فرض HTTPS برای مخازن Debian، محدودسازی Retry/Timeout و افزودن امکان انتخاب Mirror معتبر بدون دورزدن امضای APT؛ برای اختلال شبکه Docker Desktop | اصلاح راه‌اندازی؛ تأیید Windows باز |

| 2026-11-14 | Stage 5 reverse-order and tail-evidence A/B | نتایج واقعی CPU: آزمون معکوس ۲۰ سؤال با MRR=1 و کاهش میانگین Reranking برابر 25.92٪؛ آزمون پنج سند دارای پاسخ انتهایی با افت MRR از 1 به 0.456667 و Top-1 از ۵/۵ به ۱/۵، با وجود کاهش زمان 52.29٪؛ **برش ثابت Prefix 120 رد شد**؛ حفظ متن اصلی برای Citation و بررسی آینده انتخاب Query-aware مشروط به تست مستقل | ارزیابی Windows انجام شد؛ بهینه‌سازی طول متن وارد Production نمی‌شود |
| 2026-11-14 | Stage 5 reranker input diagnostic | افزودن Probe محلی و فقط خواندنی برای اندازه‌گیری طول Candidateهای مجاز و آزمون اختیاری Prefix A/B بدون تغییر خروجی اصلی، Citation، Database یا تنظیمات Production؛ کاهش متن هنوز تأیید نشده است | ابزار و تست پیاده‌سازی شد؛ نتیجه Windows باز |
| 2026-11-14 | Stage 5 reranking candidate budget | افزودن سقف اختیاری `retrieval.rerank_candidates` در بازه ۵ تا ۲۰، برش پس از RRF و بررسی مجوز، پیش‌فرض ۲۰ بدون تغییر؛ آزمایش A/B روی همان ۲۰ پرسش با داده ایزوله پیش از هر توصیه Production | پیاده‌سازی تنظیم قابل‌بازگشت؛ Benchmark جدید Windows باز |
| 2026-11-14 | Stage 5 Persian benchmark | اسکریپت مستقل و قابل تکرار برای داده فارسی ساختگی، API واقعی Public، `Recall@5`، `MRR@5`، Citation Structure و Latency؛ بدون حذف داده یا ورود به مرحله ۶ | پیاده‌سازی Harness؛ ارزیابی واقعی Windows باز |

| 2026-11-11 | Stage 5 Debian APT strict update | فعال‌سازی `APT::Update::Error-Mode=any` برای شکست قطعی Build در دانلود ناقص ایندکس؛ رد Mirror دارای خطای TLS؛ راهنمای تست بدون خطای Quoting در PowerShell | اصلاح CI؛ تأیید شبکه Windows باز |

---

## ۲۰. دستور آماده برای استفاده در گفتگوهای آینده

```text
دو فایل مرجع این پروژه را مبنا قرار بده:
1) Service_Architecture_Guide_FA.md: استاندارد الزام‌آور معماری و کدنویسی.
2) Chatbot_Service_Implementation_Guide_FA.md: نیازمندی‌ها، فناوری‌های منتخب و معیارهای پذیرش چت‌بات.

تمام Featureها را در یک FastAPI مشترک برای Public/Internal با Constructor DI و @inject توسعه بده.
AI Agent باید Workflow داخلی مبتنی بر LLM/Tool Calling باشد، نه سرویس مستقل.
LLM، Embedding و Reranking محلی، Runtime اصلی llama.cpp، Vector DB برابر Qdrant
با Collectionهای knowledge_public و knowledge_internal و پاسخ Chat به شکل SSE باشد.
کل پنج سناریوی پروژه و سه زیرسناریوی HR در دامنه نهایی هستند.
پیش از هر تغییر کد موجود را بررسی کن، فایل‌های لازم را کامل تولید کن، Alembic و تست‌ها را فراموش نکن.
تصمیم جدید تأییدشده را در سند Implementation و Decision Log به‌روزرسانی کن.
```

---

## ۲۱. تاریخچه سند

| نسخه | تاریخ | تغییر |
|---|---|---|
| `1.0.0` | `2026-11-10` | تدوین سند جامع از تصمیم‌های توافق‌شده درباره هسته چت‌بات، پنج سناریو، Agent داخلی، یک Deployment، LLM محلی، Qdrant، RAG، SSE، Storage، تست و سخت‌افزار محلی. |
| `1.6.41` | `2026-12-08` | Record final Agent search replay and readiness for limited evaluator handoff; retain original reports and production gates. |
| `1.6.40` | `2026-12-08` | Record six successful scoped evidence-gate rechecks and remaining Agent search verification; preserve production defaults. |
| `1.6.39` | `2026-12-08` | Record original abstention history and measured scores; scoped experimental UAT score-gate trial, not production defaults. |
| `1.6.38` | `2026-12-08` | Record verified UAT deployment, seed, live test evidence and religious abstention failure; no runtime changes. |
| `1.6.37` | `2026-12-08` | UAT Docker console compatibility and observed Windows preflight; deployment retry pending. |
| `1.6.36` | `2026-12-08` | UAT bounded port selection and persisted local profile; dynamic seed and test URLs. |
| `1.6.35` | `2026-12-08` | UAT optional runtime key compatibility with legacy env files; duplicate checks preserved. |
| `1.6.34` | `2026-12-08` | Synthetic UAT handoff runbook, guarded local preparation helper and acceptance boundaries. |
| `1.6.33` | `2026-12-08` | R10 final regression evidence, CI confirmation and remaining acceptance risks; no main step 10. |
| `1.6.32` | `2026-12-08` | R09 OpenAPI contract, SSE and application error documentation; local API regression and previous CI verification. |
| `1.6.31` | `2026-12-08` | R08 security guards, tenant checksum migration and Windows/PostgreSQL evidence. |
| `1.6.30` | `2026-12-08` | R06 OCR software validation and R07 permission, audience, bounded output and PostgreSQL integration results. |
| `1.6.29` | `2026-12-08` | ثبت Persistence R05 و شواهد R06، گزارش Confidence OCR در Metadata موجود بدون تغییر زبان و Migration؛ پذیرش دوزبانه باز. |
| `1.6.28` | `2026-12-08` | ثبت E2E واقعی چهار سناریو، تفکیک موفقیت نرم‌افزاری از Fidelity و Latency؛ تکمیل شواهد History/Log باز. |
| `1.6.27` | `2026-12-08` | ثبت Memory/Persistence و محدودیت Structured Planner؛ حفظ Guardهای Agent و ادامه E2E واقعی. |
| `1.6.26` | `2026-12-08` | ثبت نتایج A/B و عدم پذیرش تغییر عملیاتی Source Label؛ ادامه Memory/Planner/E2E. |
| `1.6.25` | `2026-12-06` | ثبت آزمایش Threads و Smoke Test ناموفق 4B، حفظ 1.7B برای توسعه، A/B محدود برچسب منبع برای Agent؛ پذیرش Production باز. |
| `1.6.24` | `2026-12-06` | ثبت مقایسه واقعی دو مدل، تفاوت Timeout ابزار عمومی و Provider، ریسک کیفیت و Latency؛ تشخیص Runtime و پذیرش نهایی باز. |
| `1.6.23` | `2026-12-06` | ثبت پذیرش نرم‌افزاری R04 و ریسک کیفیت واقعی، شروع R05 با Variant Prompt فعلی Agent و گزارش قابل مقایسه؛ بدون تغییر مدل یا Production. |
| `1.6.22` | `2026-12-06` | ثبت موفقیت فهرست اسناد R04 و اصلاح بازیابی پس از Planner نامعتبر بعد از Search معتبر؛ Runtime نهایی باز. |
| `1.6.21` | `2026-12-06` | ثبت اندازه‌گیری R04 و اصلاح مسیر قطعی فهرست محدود اسناد؛ بودجه آزمایشی CPU برای Search و QA، بدون تغییر Production. |
| `1.6.20` | `2026-12-06` | ثبت پذیرش نمونه حافظه R03، چرخش مجدد Token و اصلاح محدود Diagnostics/Context Agent در R04؛ Runtime باز و مرحله ۱۰ شروع نشده است. |
| `1.6.19` | `2026-12-06` | ثبت R03: اصلاح انتخاب Turn کامل و شمارش Tokenهای تاریخچه با Tokenizer محلی، حفظ قرارداد و داده؛ اعتبارسنجی محلی باز. |
| `1.6.18` | `2026-11-29` | افزودن پشتیبانی Swagger Bearer Authorize برای تست دستی API همراه آزمون عدم تغییر مرز امنیتی و راهنمای اجرای Development با داده مصنوعی؛ بدون شروع مرحله ۱۰. |
| `1.6.17` | `2026-11-29` | ثبت قبولی عملی مرحله ۹ نرم‌افزار براساس ۵۰ تست هدفمند، ۳۰۸ تست موفق/۳ skipped در Windows و CI کامل، با تفکیک ریسک کیفیت LLM و SLA استقرار. |
| `1.6.16` | `2026-11-29` | تفکیک معیار پذیرش نرم‌افزار مرحله ۹ از سنجش مدل/سرور؛ تکمیل آزمون‌های E2E چندمنبعی و گزارش تحویل مستقل، با حفظ fail-closed و ثبت ریسک مدل موجود. |
| `1.6.15` | `2026-11-29` | ثبت گزارش مقایسه واقعی دو سؤال عددی و افزودن تشخیص تضاد عددی فقط در Benchmark مصنوعی، بدون تغییر مسیر عملیاتی RAG و Citation. |
| `1.6.14` | `2026-11-29` | ثبت نتایج A/B قالب شواهد؛ افزودن Variant عددی-منبعی کوتاه برای آزمایش مدل محلی بدون تغییر RAG عملیاتی یا شناسه‌های Citation در SSE. |
| `1.6.13` | `2026-11-29` | ثبت شکست هر چهار اجرای مستقیم عددی در llama.cpp و افزودن دو Variant آزمایشی ایزوله برای بررسی اثر System Prompt فارسی و بسته‌بندی شواهد بر دقت پاسخ. |
| `1.6.12` | `2026-11-29` | ثبت نتیجه جدید کیفیت عددی SSE با ۵ Candidate و افزودن ابزار ایزوله مقایسه تولید مستقیم مدل برای بررسی اثر Prompt بدون تغییر سرویس. |
| `1.6.11` | `2026-11-29` | ثبت نتایج متناقض کیفیت SSE در بودجه ۵ و اصلاح رفتار Streaming برای `finish_reason=length` با جلوگیری از ثبت پاسخ قطع‌شده به‌عنوان `completed`. |
| `1.6.10` | `2026-11-29` | ثبت شکست تکرارپذیر پاسخ عددی در دمای صفر و افزودن Assertion اختیاری محتوای پاسخ به تست SSE PowerShell با بازه زمانی محدود و بدون تغییر رفتار API. |
| `1.6.9` | `2026-11-29` | ثبت نتیجه واقعی تست SSE پس از اصلاح Prompt و افزودن گزینه آزمایشی و پیش‌فرض غیرفعال `llm.temperature` برای سنجش پایداری تولید پاسخ در محیط ایزوله. |
| `1.6.8` | `2026-11-29` | ثبت نتایج واقعی چهار آزمون SSE بودجه ۳ و اصلاح Prompt مستند RAG برای اجتناب از مقدمه ناموجه و پاسخ طولانی؛ تست واقعی مدل پس از اصلاح باز است. |
| `1.6.7` | `2026-11-29` | ثبت نتایج واقعی A/B جامع Stage ۹ و افزودن Override اختیاری `retrieval.final` برای آزمون SSE فقط در محیط ایزوله بدون تغییر Default=5 یا داده‌ها. |
| `1.6.6` | `2026-11-29` | افزودن Benchmark کامل فارسی ۲۰+۲ برای مقایسه بودجه Reranking ۳ و ۵، رتبه اسناد و میزان پوشش پاسخ مرجع در محیط ایزوله؛ بدون تغییر تنظیمات Production. |
| `1.6.5` | `2026-11-29` | ثبت نتایج Benchmark مقیاس Reranker و ابزار مقایسه آزمایشی ۳/۵ Candidate فقط در CLI با بازگردانی تنظیمات و بدون تغییر API/Production. |
| `1.6.4` | `2026-11-29` | ثبت ابزار Profiling تفکیکی و فقط‌خواندنی Retrieval برای مرحله ۹، با الزام Corpus مصنوعی ایزوله و پذیرش Performance پس از آزمون واقعی Windows. |
| `1.6.3` | `2026-11-29` | ثبت شواهد واقعی ۲۰ سؤال مثبت و ۲ کنترل منفی، شکست Grounding در یکی از کنترل‌ها و افزودن Score Gate اختیاری در RAG با پیش‌فرض غیرفعال؛ ارزیابی مستقل برای Production همچنان باز است. |
| `1.6.2` | `2026-11-15` | ثبت شواهد Windows Benchmark 1.7B، جداسازی موفقیت فنی از کیفیت فارسی، مشاهده پایان زودهنگام دو پاسخ و حفظ مدل فعلی به‌عنوان Baseline تا مقایسه کنترل‌شده. |
| `1.6.1` | `2026-11-15` | افزوده‌شدن Dataset ۲۰ سؤال فارسی RAG، سنجش Read-only پاسخ مرجع در متن Chunk و امکان ثبت اختیاری خروجی Model برای ارزیابی انسانی. |
| `1.6.0` | `2026-11-15` | Stage 9: Dataset مصنوعی نسخه‌دار، Seed ایزوله و قابل تکرار، آزمون E2E/SQL/SSE، CI PostgreSQL و Benchmark اختیاری llama.cpp؛ پذیرش کیفیت مدل و سخت‌افزار Windows همچنان باز است. |
| `1.5.0` | `2026-11-15` | پیاده‌سازی هفت زیرفرآیند مرحله ۸، Store ساختاریافته Scopeدار، Agent Tool محدود، SSE/History و قراردادهای Test. |
| `1.4.6` | `2026-11-15` | پذیرش Runtime مرحله ۷ با Qwen3 محلی، تأیید هر دو Tool/SSE و Persistence، ثبت محدودیت Collection خالی و پیگیری Citation E2E در مرحله ۹. |
| `1.4.5` | `2026-11-15` | جلوگیری از تصمیم‌گیری اضافی بعد از مصرف سقف Tool Calling، ثبت موفقیت دو Tool در Windows و تأیید Persistence. |
| `1.4.4` | `2026-11-15` | حفاظت از Retrieval با Collection غایب و ثبت شواهد دو خطای Windows جهت ارزیابی مجدد. |
| `1.4.3` | `2026-11-15` | الزام ابزار پیش از پاسخ در `agent_qa` و پاسخ امن به نتایج خالی؛ ثبت آزمون Windows و تست‌های جدید. |
| `1.4.2` | `2026-11-15` | ثبت نتیجه اجرای واقعی ابزار و اصلاح رفتار در برابر تکرار فراخوانی بدون اجرای دوباره؛ تأیید پاسخ نهایی در انتظار Windows. |
| `1.4.1` | `2026-11-15` | ثبت خطای مشاهده‌شده Windows و اصلاح تولید ساختاریافته تصمیم با JSON Schema محدودکننده؛ پذیرش Runtime در انتظار تست مجدد. |
| `1.4.0` | `2026-11-15` | Stage 7: agent_qa routing, bounded validated JSON tool workflow, two authorized read-only tools, tool SSE, regression tests, local runtime acceptance pending. |
| `1.3.0` | `2026-11-14` | Stage 6: scenario routing, authorized RAG, citation metadata, internal tenant/permission guard and SSE response types. |
| `1.2.7` | `2026-11-14` | ثبت نتایج واقعی آزمایش معکوس ۲۰ سؤال و آزمون منفی پنج سند بلند، رد برش ثابت ۱۲۰ کاراکتری به‌علت افت MRR و حفظ رفتار اصلی Retrieval؛ مستندسازی مسیر بررسی Query-aware در آینده. |
| `1.2.6` | `2026-11-14` | افزودن Harness آزمایش A/B با ترتیب معکوس و منفی‌کنترل اطلاعات انتهای سند؛ بدون تغییر منطق Production یا Persistence؛ نتیجه اجرای مدل واقعی Windows باز است. |
| `1.2.5` | `2026-11-14` | افزودن ابزار تشخیصی read-only برای اندازه‌گیری متن‌های واقعی ورودی Reranker و امکان A/B Prefix فقط در محیط ایزوله؛ تست سنجش Performance واقعی هنوز باز است. |
| `1.2.4` | `2026-11-14` | ثبت نتایج واقعی Benchmark ایزوله ۱۰ سند/۲۰ سؤال و افزودن تنظیم اختیاری کنترل تعداد Candidateهای Reranking با پیش‌فرض بدون تغییر، برای آزمون A/B بدون حذف داده. |
| `1.2.3` | `2026-11-14` | افزودن قرارداد Benchmark خودکار فارسی مرحله ۵ با ۱۰ سند/۲۰ پرسش و مسیر اجرای ایزوله؛ نتایج کیفیت و Performance محلی همچنان بازند. |
| `1.2.2` | `2026-11-11` | توقف Build هنگام خطای دریافت APT Index و اصلاح دستور تشخیصی PowerShell؛ عدم پذیرش Mirror با خطای TLS. |
| `1.2.1` | `2026-11-11` | اصلاح Download وابستگی‌های Stage 5 در Dockerfile: Debian HTTPS، Retry/Timeout و Mirror اختیاری؛ مستندات تشخیص مشکل شبکه Docker Desktop. |
| `1.2.0` | `2026-11-11` | ثبت قرارداد اجرایی مرحله ۵ درباره Parser/OCR، Storage، Embedding، Qdrant Hybrid+RRF، Reranking، Retrieval Access، Version/Retry و محدودیت Benchmark محلی. |
| `1.1.1` | `2026-11-11` | رفع مشکل ماندن پیام SSE در وضعیت `streaming` هنگام client disconnect با shield در cleanup و تست لغو ASGI؛ ثبت تفاوت نمایش JSON فارسی در PowerShell 5.1. |
| `1.1.0` | `2026-11-11` | ثبت قراردادهای واقعی Stage 4 برای Conversation History، وضعیت SSE، Feedback، Knowledge Metadata، Scope، Migration و Retention. |
| `1.0.1` | `2026-11-10` | ثبت تصمیم‌های اجرایی Stage 2 برای Compose، Security، Persistent Storage، Runtime محلی و وضعیت آزمون Windows. |
| `1.0.2` | `2026-11-10` | اصلاح مشکل سازگاری CRLF در آماده‌سازی Environment مرحله ۲، افزودن راه‌اندازی idempotent و اصلاح دستور اجرای llama.cpp در نشست مستقل PowerShell. |
| `1.0.3` | `2026-11-10` | امکان انتخاب Runflare PyPI Mirror برای نصب وابستگی‌ها در Docker Build مرحله ۲ و ثبت ملاحظات امنیتی. |
| `1.0.4` | `2026-11-10` | اصلاح CRLF در Shell EntryPoint برای Docker روی Windows و افزودن تست Integration شبیه‌ساز Checkout ویندوز. |
| `1.0.5` | `2026-11-10` | ثبت قراردادهای Chat/Conversation/SSE، Error/Concurrency و سیاست Identity آزمایشی Stage 3 بدون Persistence جعلی. |
| `1.0.6` | `2026-11-11` | اصلاح Test مربوط به CRLF در Windows، بهبود کدهای امن تشخیص آمادگی llama.cpp و افزودن PowerShell 5.1 SSE smoke test. |
| `1.0.7` | `2026-11-11` | ثبت علت محتمل `LLM_EMPTY_RESPONSE` در Qwen3، خاموش‌کردن Thinking برای مدل اولیه و مستندکردن تنظیمات سازگار `llama.cpp` و تست Windows. |
| `1.0.8` | `2026-11-11` | اصلاح مشکل Encoding متن فارسی در فایل UTF-8 بدون BOM اسکریپت Windows PowerShell 5.1 با JSON Unicode escape و افزودن آزمون رگرسیون. |

**پایان سند — این فایل باید در کنار `Service_Architecture_Guide_FA.md` نگهداری و با تصمیم‌های تأییدشده جدید نسخه‌بندی شود.**