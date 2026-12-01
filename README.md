# SSPE — سامانه مدیریت اسناد و گزارش‌ها

برنامه وب مبتنی بر **Flask** برای مدیریت اسناد سازمانی، پروژه‌ها، پیمانکاران، کارشناسان، دپارتمان‌ها، ارجاع و کارتابل، هشدارها و دستیار هوش مصنوعی.

هستهٔ سیستم، **کنترل اسناد حرفه‌ای** است: هر سند یک کد ثابت `DFC` می‌گیرد، در یک
**پکیج کاری** (`WP-<سال>-<شماره>`) قرار می‌گیرد، از مراحل چرخهٔ عمر عبور می‌کند
(**۱۳ مرحله در دیتابیس، قابل مدیریت کامل از `/work-package/stages`**)،
مهلت پاسخ (SLA) روی روزهای کاری محاسبه می‌شود، زنجیرهٔ «ورود → پاسخ» و اسناد
هم‌پکیج قابل ردیابی است، و در پایان با ثبت دلیل بایگانی می‌شود.

هر **موضوع** می‌تواند شامل چندین نامهٔ رفت‌وبرگشتی باشد — نامهٔ پیرو، پیگیری از
کارفرما، رفع نواقص از پیمانکار، استعلام نظر از واحدهای بیرونی و دریافت پاسخ،
گردش موازی، و در نهایت یک پاسخ نهایی که موضوع را می‌بندد و با تمام سوابق گردش
و فایل‌های پیوست بایگانی می‌شود. صفحهٔ `/work-package/intake` سند تازه‌رسیده را
به موضوع موجود وصل می‌کند.

---

## پیش‌نیازها

- Python **3.11** یا بالاتر
- Windows / Linux
- (اختیاری) کلید API برای ماژول دستیار هوش مصنوعی

---

## راه‌اندازی

```bash
# ۱) محیط مجازی
python -m venv .venv
.venv\Scripts\activate        # ویندوز
# source .venv/bin/activate   # لینوکس

# ۲) نصب وابستگی‌ها
pip install -r requirements.txt
pip install -e ".[dev]"       # ابزارهای توسعه: pytest, black, ruff, isort

# ۳) متغیرهای محیطی
copy .env.example .env        # ویندوز
# cp .env.example .env        # لینوکس
#   سپس .env را باز کنید و کلیدهای واقعی را جایگذاری کنید

# ۴) اجرا
python run.py                  # فقط روی 127.0.0.1 و بدون debug
# برای توسعه (debug + auto-reload):
#   $env:FLASK_DEBUG = "1"   (ویندوز)
#   export FLASK_DEBUG=1     (لینوکس)
# یا برای production:
gunicorn "app:create_app()"

# ⚠️ محدودیت نرخ دستیار و تاریخچه گفتگو در حافظه‌ی هر پروسه نگه‌داری می‌شوند؛
# تا انتقال آن‌ها به دیتابیس/Redis، از یک worker با چند thread استفاده کنید:
#   gunicorn "app:create_app()" --workers 1 --threads 8
```

برنامه روی `http://127.0.0.1:5000` بالا می‌آید.

> ⚠️ فایل `.env` حاوی کلیدهای API است و در `.gitignore` قرار دارد.
> هیچ کلیدی نباید داخل کد پایتون نوشته شود — `tests/test_ai.py` این را بررسی می‌کند.

### متغیرهای محیطی

| متغیر | پیش‌فرض | توضیح |
|---|---|---|
| `SECRET_KEY` | مقدار توسعه‌ای | **در production حتماً ست شود** (وگرنه هشدار در لاگ) |
| `SSPE_DATABASE_PATH` | `instance/database.db` | مسیر فایل دیتابیس SQLite |
| `FLASK_DEBUG` | `0` | `1` فقط برای توسعه؛ در production خاموش بماند |
| `SSPE_HOST` | `127.0.0.1` | آدرس شنود؛ برای دسترسی شبکه `0.0.0.0` |
| `SSPE_PORT` | `5000` | پورت اجرا |
| `SESSION_COOKIE_SECURE` | `0` | پشت HTTPS مقدار `1` بدهید |
| `SSPE_WEEKEND_DAYS` | `4,5` | روزهای تعطیل هفتگی (ISO: دوشنبه=۱ … یکشنبه=۷)؛ پیش‌فرض پنجشنبه و جمعه |
| `SSPE_DEFAULT_SLA_DAYS` | `7` | مهلت پاسخ پیش‌فرض (روز کاری) وقتی گروه/زیرگروه مقدار ندارد |
| `SSPE_TRUSTED_ORIGINS` | — | میزبان‌های اضافی مجاز برای POST (پشت reverse proxy)، با کاما |
| `LLM_PROVIDER` | `deepseek` | `avalai` · `deepseek` · `ollama` · `groq` · `openai` |
| `LLM_ENABLED` | `true` | خاموش‌کردن کل مسیر LLM |
| `DEEPSEEK_API_KEY` | — | کلید DeepSeek |
| `AVALAI_API_KEY` | — | کلید AvalAI (بدون نیاز به VPN) |
| `LLM_MAX_TOKENS` | `1500` | سقف توکن پاسخ |
| `LLM_TEMPERATURE` | `0.3` | خلاقیت مدل |
| `LLM_TIMEOUT` | `60` | مهلت درخواست (ثانیه) |

اگر کلید provider فعال خالی باشد، دستیار بدون خطا به حالت **rule-based** (همان ۴۶ intent) برمی‌گردد.

---

## ساختار پروژه

```
SSPE/
├── app.py                  ← ساخت اپلیکیشن، ثبت Blueprintها، error handlerها
├── run.py                  ← اجرای ساده
├── config.py               ← تنظیمات (کلاس Config)
├── pyproject.toml          ← تنظیمات black / ruff / isort / pytest
├── requirements.txt        ← وابستگی‌های اجرا
│
├── routes/                 ← کنترلرها (۱۸ Blueprint، ۱۹۵ مسیر)
│   ├── __init__.py         ← ثبت و صادرات همه Blueprintها
│   ├── cli.py              ← دستورهای flask (pages-list، pages-sync)
│   └── <module>/           ← هر ماژول: __init__.py + <module>_routes.py
│       ai/ auth/ calendar/ contract_types/ contractors/
│       departments/ document_group/ inbox/ main/ panel/ profile/
│       project_roles/ projects/ reports/ roles/ search/ work_package/
│       workflow/           ← فقط اعلان‌ها (notification_routes.py)
│
├── services/               ← منطق کسب‌وکار، یک پوشه برای هر موجودیت
│   ├── users/              ← user_service, user_excel_service, avatar_service
│   ├── work_package/       ← ۱۶ سرویس: wp_service, wp_sla_service,
│   │                         wp_alarm_service, wp_event_service,
│   │                         wp_assignment_service, wp_step_service,
│   │                         wp_stage_service, wp_intake_service,
│   │                         wp_correspondence_service, …
│   ├── departments/        ← department_service و ۴ سرویس دیگر
│   ├── reports/            ← package_report_service, correspondence_report_service, …
│   ├── projects/           ← project_service, project_member_service, …
│   ├── roles/              ← role_service (نقش‌ها و صفحه‌های مجاز)
│   ├── contractors/  contract_types/  project_roles/  document_group/
│   ├── workflow/           ← فقط notification_service
│   ├── search/  profile/  calendar/
│   └── ai/                 ← NLU, registry, LLM, handlers/
│
├── database/               ← دسترسی به داده (سه لایه مجزا)
│   ├── connection.py       ← اتصال SQLite
│   ├── init_db.py          ← فقط هماهنگ‌کننده
│   ├── tables/             ← یک فایل برای هر جدول: DDL + ایندکس‌ها (۳۳ فایل)
│   │   └── users.py, document_packages.py, work_package_stages.py, …
│   ├── seeds/              ← داده‌های پیش‌فرض: statuses, areas, admin, stages, … (۱۰ فایل)
│   ├── repositories/       ← توابع CRUD: users, projects, documents, … (۱۱ فایل)
│   ├── users.py  ← کد قدیمی CRUD (فقط برای سازگاری)
│   └── migrations/         ← اسکریپت‌های یک‌بارمصرف تغییر schema
│
├── forms/                  ← اعتبارسنجی — یک پوشه برای هر موجودیت
│   └── auth/ calendar/ contract_types/ contractors/ departments/
│       document_group/ documents/ project_roles/ projects/ users/
├── helpers/                ← date_helper (تاریخ جلالی)، console
├── security/               ← دکوراتورها، رمز، مجوزها، ثبت صفحه‌ها
│   └── decorators.py  passwords.py  permissions.py
│       pages.py  page_registry.py  page_guard.py
│
├── templates/              ← قالب‌های Jinja2 — آینه ساختار routes
│   ├── base.html           ← قالب پایه
│   └── components/         ← header, sidebar, footer
│
├── static/                 ← دارایی‌های سمت کلاینت
│   ├── css/
│   │   ├── core/           ← variables (توکن‌های طراحی), reset, utilities
│   │   ├── base/base.css
│   │   ├── app-ui.css      ← چیدمان اصلی (هدر، سایدبار، محتوا)
│   │   ├── components/     ← header, sidebar و کامپوننت‌های مشترک
│   │   └── pages/          ← یک فایل CSS برای هر صفحه (آینه ساختار templates)
│   ├── js/
│   │   ├── app.js          ← رفتار سراسری
│   │   └── pages/          ← یک فایل JS برای هر صفحه
│   ├── images/
│   └── uploads/            ← فایل‌های آپلودشده کاربران
│
├── docs/DESIGN.md          ← سند طراحی: قواعد معماری، ترتیب CSS، قراردادها
├── docs/INCOMING-DOCUMENT-DESIGN.md  ← سند فنی «پکیج سند ورودی» (گردش پویا، ارجاع، مکاتبات، تشخیص موضوع، SLA، پیش‌نمایش فایل)
│
├── uploads/                ← خروجی‌های موقت Excel
├── instance/               ← دیتابیس SQLite (خارج از کنترل نسخه)
├── scripts/                ← اسکریپت‌های داده اولیه
├── tests/                  ← تست‌های pytest (۳۵۸ تست: دود، معماری، امنیت، دپارتمان، نمایش پکیج)
└── _archive/               ← فایل‌های تکراری/زائد منتقل‌شده (خارج از کد فعال)
```

### لایه‌ها

```
app.py  →  routes/  →  services/  →  database/
                ↘  forms/            helpers/ · security/
                     ↕
              templates/ + static/
```

**قاعده:** فایل route نباید SQL بنویسد؛ کوئری در `database/`، منطق در `services/`، اعتبارسنجی در `forms/`، و نمایش در `templates/`.

### دسترسی به دیتابیس — کجا چه چیزی را اصلاح کنم؟

| می‌خواهم… | فایل |
|---|---|
| ستون یا جدولی را عوض کنم | `database/tables/<table>.py` |
| داده پیش‌فرض (وضعیت، ناحیه، دپارتمان…) را عوض کنم | `database/seeds/<entity>.py` |
| کوئری یا منطق خواندن/نوشتن را عوض کنم | `database/repositories/<entity>.py` |
| ترتیب ساخت جداول یا seedها را عوض کنم | `database/init_db.py` |
| کل ساختار جداول را یک‌جا ببینم | `database/tables/__init__.py` |

> توابع CRUD برای سازگاری از `database.init_db` هم قابل import هستند
> (`from database.init_db import get_document`)، ولی محل تعریفشان `database/repositories/` است.

---

## افزودن یک ماژول جدید

الگوی ثابت پروژه (نمونهٔ مرجع: ماژول `calendar`):

1. **`database/tables/<table>.py`** — DDL + ایندکس + در صورت نیاز `migrate()` برای ستون‌های جدید
2. **`database/repositories/<entity>.py`** — **تنها جای SQL**؛ بدون منطق کسب‌وکار و بدون پیام فارسی
3. **`database/seeds/<entity>.py`** — داده پیش‌فرض (در `seeds/__init__.py` ثبت شود)
4. **`services/<name>/<name>_service.py`** — منطق، اعتبارسنجی دامنه، پیام‌های فارسی
   (سرویس فقط repository را صدا می‌زند، نه `connection.execute`)
5. **`forms/<name>/forms.py`** — فرم‌های WTForms + `__init__.py` برای export
6. **`routes/<name>/__init__.py`** — ساخت Blueprint با `url_prefix` و import کردن routeها
   ```python
   from flask import Blueprint
   name_bp = Blueprint("name", __name__, url_prefix="/names")
   from . import name_routes  # noqa: E402,F401
   __all__ = ["name_bp"]
   ```
7. **`routes/<name>/<name>_routes.py`** — endpointها؛ **بدون SQL**، فقط سرویس/فرم
8. **`templates/<name>/`** — قالب‌های آینه‌ای (`index.html` / `form.html` / `view.html`)
9. **`static/css/pages/<name>.css`** (و در صورت نیاز `static/js/pages/<name>/`)
10. **ثبت Blueprint در دو جا**: `routes/__init__.py` و `app.py`
11. **`tests/test_<name>.py`** + به‌روزرسانی `test_smoke.py` (اگر Blueprint اضافه شده)

قواعد لایه‌ها:

| لایه | مجاز | ممنوع |
|---|---|---|
| `routes/` | request/response، فرم، فراخوانی سرویس | SQL، منطق دامنه |
| `services/` | منطق، هم‌آهنگی چند repository، پیام فارسی | SQL مستقیم، `request` |
| `database/repositories/` | SQL، تبدیل Row→dict | پیام کاربر، منطق ارجاع |
| `forms/` | اعتبارسنجی ورودی | دسترسی به دیتابیس |
| `templates/` | نمایش | کوئری/محاسبه |

سپس Blueprint را در **دو جا** ثبت کنید: `routes/__init__.py` و `app.py`.

> ⚠️ اگر ماژول route را در `routes/<name>/__init__.py` import نکنید، مسیرهایش ثبت نمی‌شوند
> و صفحه ۴۰۴ می‌دهد. تست `test_every_route_module_is_imported` این حالت را می‌گیرد.

### افزودن یک گزارش جدید

گزارش‌ها سه فایل دارند و الگوی ثابتی را دنبال می‌کنند:

1. **`services/reports/<name>_service.py`** — یک کلاس با
   `@staticmethod get_report_data(...)` که دیکشنری
   `{"items", "summary", "selected_*", "<فیلترها>"}` برمی‌گرداند.
   منطق فیلتر و محاسبه همین‌جاست؛ route هیچ محاسبه‌ای نمی‌کند.
2. **`routes/reports/<name>.py`** — ماژول نازک: `request.args` را می‌خواند،
   سرویس را صدا می‌زند و قالب را رندر می‌کند.
   ```python
   from routes.reports import reports_bp
   from security.decorators import role_required

   @reports_bp.route("/package/<name>")
   @role_required("admin", "manager", "supervisor")
   def package_<name>_report():
       ...
   ```
   سپس در `routes/reports/__init__.py` اضافه کنید: `from . import <name>`.
3. **`templates/reports/<name>.html`** — ساختار ثابت:
   `.pr-header` → `.pr-summary` → `.pr-filters` (فرم GET) →
   `.pr-card` > `.pr-table-wrap` > `.pr-table`.
   CSS مشترک: `static/css/pages/reports/_package_report.css`.

برای دیده‌شدن در فهرست مرکزی، آیتم را به `REPORT_CATALOG` در
`routes/reports/index.py` اضافه کنید (`{"title", "desc", "url", "icon"}`؛
`url` نام endpoint است، نه مسیر).

---

## تست

```bash
pytest                      # همه تست‌ها
pytest tests/test_smoke.py -v
pytest tests/test_architecture.py -v
```

`tests/conftest.py` یک کپی موقت از دیتابیس می‌سازد؛ **تست‌ها به دیتابیس واقعی دست نمی‌زنند.**

- **تست دود** (`test_smoke.py`): برابری مجموعهٔ ۱۸ Blueprint با `EXPECTED_BLUEPRINTS`، حداقل ۱۵۰ مسیر، رندر صفحه ورود، ریدایرکت صفحات محافظت‌شده، خطای ۴۰۴، کامپایل همه قالب‌ها، نبود فایل تکراری «copy».
- **تست معماری** (`test_architecture.py`): import شدن همه ماژول‌های routes، نبود فایل تخت در `services/` و `forms/`، یک فایل برای هر جدول، نازک ماندن `init_db.py`، حل شدن همه ارجاع‌های `static`، و نبود بلوک `<style>`/`<script>` درون صفحه.

| فایل تست | تعداد | موضوع |
|---|---|---|
| `test_wp_view.py` | ۱۹۰ | نمایش پکیج کار و پیش‌نمایش PDF |
| `test_ai.py` | ۴۸ | دستیار: intentها، NLU، امنیت |
| `test_calendar.py` | ۳۱ | تقویم کاری و محاسبهٔ SLA |
| `test_security.py` | ۲۰ | CSRF، رمز، هدرها |
| `test_ai_filters.py` | ۱۹ | فیلترهای پیشرفته و خروجی اکسل |
| `test_sanitizer.py` | ۱۲ | پاک‌سازی خروجی LLM |
| `test_page_registry.py` | ۱۱ | ثبت خودکار صفحه‌ها و مجوزها |
| `test_smoke.py` | ۱۰ | دود: Blueprintها، مسیرها، قالب‌ها |
| `test_architecture.py` | ۹ | قراردادهای ساختاری |
| `test_departments.py` | ۸ | صحت endpointها و استقلال از CDN |

وضعیت فعلی: **۳۵۸ تست، همه سبز** (~۱۱ ثانیه).

---

## استانداردهای کد

```bash
black .            # قالب‌بندی، طول خط ۱۰۰
isort .            # مرتب‌سازی importها (سازگار با black)
ruff check .       # لینت (E, F, W, I, UP, B)
```

- نام ماژول‌ها و فایل‌ها: `snake_case`
- نام Blueprintها: کوتاه و بدون پسوند (`projects`، `work_package`)
- فایل‌های آینه (route ↔ service ↔ form ↔ template) هم‌نام باشند
- مسیرهای فارسی/انکودینگ: همه فایل‌ها **UTF-8** (بدون BOM)

---

## نقش‌ها، مجوزها و صفحه‌ها

دسترسی سه لایه دارد:

| لایه | فایل | چه چیزی را تعیین می‌کند |
|---|---|---|
| نقش (قدیمی) | `users.role` | `admin` / `manager` / `supervisor` / `expert` — دکوراتور `@role_required` |
| مجوز (دانه‌ای) | `security/permissions.py` | ۲۸ کد نقطه‌ای در ۵ گروه (`wp.view.all`، `wp.assign`، `wp.manage_stages`، …) |
| دید صفحه | `security/pages.py` + `page_guard.py` | کدام آیتم سایدبار و کدام مسیر دیده شود |

**جدول‌های دخیل:** `roles` (ستون‌های `permissions` و `pages` به‌صورت JSON) و `user_roles`.

### ثبت خودکار صفحه‌ها

`security/pages.py` هر صفحه را با تاپل
`(code, title, group, icon, permission, endpoints, always_visible)` توصیف می‌کند.
`endpoints` مسیرهای Flask است؛ اگر با `.` تمام شود **پیشوند** است و بلندترین تطابق برنده می‌شود.

```bash
python -m flask --app app pages-list              # صفحه‌های ثبت‌شده
python -m flask --app app pages-list --discovered # endpointهای کشف‌شده ولی ثبت‌نشده
python -m flask --app app pages-sync              # هم‌گام‌سازی فهرست
```

> ⚠️ `sync_system_role_pages()` فقط نقش‌هایی را پر می‌کند که `pages` خالی دارند
> (ویرایش دستی مدیر را محترم می‌شمارد). پس **کد صفحهٔ حذف‌شده با sync پاک نمی‌شود**
> و باید صریحاً از `roles.pages` حذف شود.

**گروه‌های صفحه (۳۶ صفحه):**

| گروه | تعداد |
|---|---|
| `main` | ۳ |
| `work_package` | ۷ |
| `documents` | ۲ |
| `reports` | ۱۴ |
| `data` | ۵ |
| `system` | ۴ |
| `account` | ۱ |

`page_guard` دو راه عبور دارد: نقش `admin` (`BYPASS_ROLE_CODES`) یا مجوز `wp.view.all` (`BYPASS_PERMISSION`).

**افزودن صفحهٔ جدید:** یک رکورد در `PAGES` + یک کد مجوز در `permissions.py` (اگر لازم است)
+ اجرای `pages-sync`. تست `test_page_registry.py` ناهم‌گامی را می‌گیرد.

---

## دستیار هوش مصنوعی

دو لایهٔ مستقل پاسخ‌دهی:

| لایه | ظرفیت | نیازمندی |
|---|---|---|
| **rule-based** | ۴۶ intent در ۱۲ فایل handler | هیچ — آفلاین کار می‌کند |
| **LLM + tools** | ۱۷ ابزار (۱۶ برای کاربر عادی) | کلید API و شبکه |

اگر کلید provider خالی باشد، دستیار بی‌خطا به rule-based برمی‌گردد. LLM **بدون ابزار**
به داده‌های سیستم دسترسی ندارد؛ هر قابلیت جدید باید هم intent و هم tool بگیرد.

```
routes/ai/assistant.py        ← endpointها (ask, history, suggestions, export, …)
        ↓
services/ai/assistant_service.py   ← AssistantService.ask()  نقطهٔ ورود
        ├── nlu.py         نرمال‌سازی متن فارسی
        ├── registry.py    ثبت intent + تشخیص + اجرا
        ├── handlers/      ۱۲ فایل، یک فایل برای هر دستهٔ intent
        ├── formatters.py  ساخت پاسخ استاندارد
        ├── context.py     حافظهٔ گفتگو
        ├── sanitizer.py   پاک‌سازی خروجی (allowlist) پیش از نمایش
        └── llm_service.py + llm_tools.py + llm_tools_extra.py
```

> ⚠️ الگوهای احوال‌پرسی **باید** با `^` و `$` لنگر بیندازند، وگرنه جملهٔ واقعی را می‌بلعند:
> `r"^\s*(سلام|درود)[\s!؟?.]*$"` درست است، `r"(سلام|درود)"` غلط.

---

## پوشه `_archive/`

در بازآرایی ساختار، هیچ فایلی حذف نشد؛ موارد زیر به `_archive/` منتقل شدند:

| زیرپوشه | محتوا |
|---|---|
| `duplicates/` | ۲۴ فایل تکراری با نام «copy» |
| `dead_code/` | `routes/routes.py` و `routes/import_routes.py` (هیچ‌جا import نمی‌شدند) |
| `junk/` | فایل‌های بدون پسوند و خروجی‌های ابزار |
| `tools/` | ابزار تولید ساختار، طرح اولیه، اسکریپت بررسی موقت |
| `legacy_databases/` | دو دیتابیس بلااستفاده (`database all.db`، `database2.db`) |
| `refactor/` | نسخه اصلی `init_db.py` (۲۴۵۹ خط) + شواهد برابری schema |
| `migration/` | اسکریپت‌های یک‌بارمصرف تفکیک ساختار |

فهرست کامل انتقال‌ها: [`_archive/MOVED-FILES.tsv`](_archive/MOVED-FILES.tsv)

> نسخه پشتیبان با حفظ کامل ساختار پوشه‌ها در `_backup/SSPE-after-refactor-<timestamp>.zip`.
> برای بازگردانی، محتوای zip را روی ریشه پروژه استخراج کنید.

---

## نکات امنیتی

- **رمز عبور**: با `scrypt` نمک‌دار (Werkzeug) ذخیره می‌شود. رمزهای قدیمی
  `SHA-256` همچنان پذیرفته می‌شوند و **در اولین ورود موفق به‌طور خودکار ارتقا**
  می‌یابند؛ بنابراین مهاجرت بدون قفل‌شدن کاربران انجام می‌شود.
- **CSRF**: دو لایه — (۱) بررسی `Origin`/`Referer` برای همه‌ی
  `POST/PUT/PATCH/DELETE`؛ درخواست cross-site با `403` رد می‌شود.
  (۲) توکن Flask-WTF در تمام ۴۰ فرم و در هدر `X-CSRFToken` برای
  درخواست‌های AJAX (پچ خودکار `fetch`/`XHR` در `base.html`).
  اگر پشت reverse proxy هستید، `SSPE_TRUSTED_ORIGINS` را تنظیم کنید.
- **XSS**: خروجی مدل زبانی قبل از نمایش با allowlist پاک‌سازی می‌شود
  (`services/ai/sanitizer.py`) تا از طریق متن اسناد کد اجرا نشود.
- **هدرهای امنیتی**: `X-Frame-Options`، `X-Content-Type-Options`،
  `Referrer-Policy` و `Permissions-Policy` روی همه‌ی پاسخ‌ها ست می‌شوند.
- **نشست**: کوکی `HttpOnly` + `SameSite=Lax`، عمر ۱۲ ساعت
  (`PERMANENT_SESSION_LIFETIME`)؛ برای HTTPS پرچم `Secure` را با
  `SESSION_COOKIE_SECURE=1` فعال کنید.
- **debug**: به‌صورت پیش‌فرض خاموش است؛ `python run.py` هم فقط روی
  `127.0.0.1` گوش می‌دهد. `debug=True` روی `0.0.0.0` خطر اجرای کد دلخواه دارد.
- `SECRET_KEY` پیش‌فرض فقط برای توسعه است و در لاگ هشدار داده می‌شود؛ در
  production از `.env` مقدار تصادفی بدهید.
- فایل `.env` و پوشه‌های `instance/`، `uploads/` در `.gitignore` هستند.
- دسترسی‌ها با `security/decorators.py` (نقش)، `security/permissions.py` (۲۸ کد مجوز)
  و `security/page_guard.py` (دید صفحه‌ها) کنترل می‌شوند.
- **پیشنهاد**: پیش از انتشار، رمز پیش‌فرض `admin123` را عوض کنید و برای
  کاربرانی که از ورودی اکسل ساخته می‌شوند رمز موقت اجباری بگذارید.

---

## کنترل اسناد — چرخهٔ عمر، زنجیره و بایگانی

> **یک دامنهٔ شناسه.** «سند» همان «پکیج سند» است: هر ردیف در `document_packages`
> هم سند است و هم پکیج کاری. جدول قدیمی `documents` و زیرسیستم یادداشت
> (`document_notes`، `note_events`، `workflow_steps`) **حذف شده‌اند** — هیچ کد
> فعالی به آن‌ها ارجاع نمی‌دهد. همهٔ گزارش‌ها و صفحه‌ها از `document_packages`
> و جداول اقماری‌اش تغذیه می‌شوند.

### جداول پکیج سند

| جدول | نقش |
|---|---|
| `document_packages` | جدول اصلی (~۸۱ ستون: کد، تاریخ‌ها، مرحله، SLA، بایگانی) |
| `document_package_assignments` | ارجاع به سرپرست/کارشناس (درخت، مبنای کارتابل، گردش موازی) |
| `document_package_events` | تایم‌لاین و ممیزی (فقط افزودنی) |
| `document_package_alarms` | هشدارهای مهلت و تشدید |
| `document_package_references` | نامه‌ها و رفرنس‌های مرتبط |
| `document_package_wp_links` | اتصال چندگانهٔ اسناد هم‌پکیج |
| `document_package_attachments` | پیوست‌های آپلودشده (با `correspondence_id`) |
| `document_package_correspondence` | مکاتبات موضوع: پیرو، رفع نواقص، استعلام، پاسخ نهایی |
| `document_package_counters` | شمارندهٔ سالانهٔ `DFC` و `WP` |
| `document_package_steps` | گام‌های پردازش |
| `document_package_deficiencies` | نواقص مدارک |
| `document_package_deficiency_items` | اقلام چک‌لیست هر نقص |
| `document_package_scans` | اسکن‌های پیوست‌شده |
| `work_package_stages` | **جدول مراحل سند** — قابل مدیریت کامل از UI |
| `work_package_stage_transitions` | گراف انتقال مجاز میان مراحل |

### کدگذاری

| شناسه | قالب | توضیح |
|---|---|---|
| `dfc_code` | `DFC-<سال>-<شماره ۴ رقمی>` | شناسهٔ یکتای سند؛ یک‌بار صادر و هرگز تغییر نمی‌کند |
| `work_package_code` | `WP-<سال>-<شماره ۴ رقمی>` | پکیج کاری که سند در آن پردازش می‌شود |

شمارندهٔ هر دو کد با `BEGIN IMMEDIATE` و داخل یک تراکنش افزایش می‌یابد تا در
درخواست‌های هم‌زمان شمارهٔ تکراری صادر نشود.

### مراحل چرخهٔ عمر — پویا و قابل مدیریت

مراحل **در دیتابیس** ذخیره می‌شوند، نه در کد. `services/work_package/wp_stage_service.py`
یک رجیستری کش‌شده است که هر تغییر در آن کش را باطل می‌کند؛ هر جای برنامه که به
`STAGE_META` نیاز دارد همین سرویس را می‌خواند.

۱۳ مرحلهٔ بذرکاری‌شده (به‌ترتیب `sort_order`):

| # | کد | برچسب | نوع |
|---|---|---|---|
| ۱ | `registered` | ثبت‌شده | باز (سیستمی — قابل حذف نیست) |
| ۲ | `sent_to_management` | ارسال به مدیریت | باز |
| ۳ | `returned_from_management` | برگشتی از مدیریت | باز |
| ۴ | `routed` | ارجاع‌شده | باز |
| ۵ | `in_progress` | در دست اقدام | باز |
| ۶ | `awaiting_contractor` | **در دست اقدام پیمانکار** | باز |
| ۷ | `in_design_unit` | **در دست واحد طراحی** | باز |
| ۸ | `awaiting_employer` | **در دست اقدام کارفرما** | باز |
| ۹ | `under_review` | در حال بررسی | باز |
| ۱۰ | `approved` | تأییدشده | باز |
| ۱۱ | `closed` | بسته‌شده | پایانی |
| ۱۲ | `archived` | بایگانی‌شده | پایانی (سیستمی) |
| ۱۳ | `cancelled` | لغوشده | پایانی |

- **بستن** فقط از مرحلهٔ `approved` مجاز است (`close_package`).
- **بایگانی** فقط از `closed` یا `cancelled` (`archive_package`).
- **لغو** از هر مرحلهٔ باز.
- **بازگشایی** از `archived` / `closed` / `cancelled` → `in_progress`، با
  `reopen_count += 1` و **بازتنظیم کامل SLA از امروز**.
- گراف انتقال (۲۹ یال) نیز در `work_package_stage_transitions` است و از
  صفحهٔ مدیریت مراحل ویرایش می‌شود.
- برچسب فارسی مراحل تنها از `wp_stage_service.stage_meta()` می‌آید و به‌صورت
  `stage_labels` به قالب پاس داده می‌شود؛ هیچ نسخهٔ دومی در template نوشته نمی‌شود.

**صفحهٔ مدیریت مراحل — `/work-package/stages`** (مجوز `wp.manage_stages`):

| عمل | مسیر | توضیح |
|---|---|---|
| فهرست | `GET /work-package/stages` | جدول ۱۳ مرحله + نقشهٔ گراف انتقال |
| افزودن/ویرایش | `POST /work-package/stages/save` | کد در ویرایش قفل است (`fCode.readOnly`) |
| حذف | `POST /work-package/stages/<id>/delete` | مرحلهٔ دارای سند فقط غیرفعال می‌شود |
| فعال/غیرفعال | `POST /work-package/stages/<id>/toggle` | مراحل `registered`/`archived` محافظت‌شده‌اند |
| تغییر ترتیب | `POST /work-package/stages/reorder` | `sort_order` را بازنویسی می‌کند |
| ویرایش گراف | `POST /work-package/stages/transitions` | یال‌های مجاز از یک مرحله |

### مکاتبات موضوع (Correspondence)

هر موضوع اغلب یک نامه نیست؛ زنجیره‌ای از نامه‌های رفت‌وبرگشتی است.
`document_package_correspondence` این زنجیره را نگه می‌دارد:

| `kind` | معنا | جهت |
|---|---|---|
| `primary` | نامهٔ اصلی | وارده |
| `followup` | نامهٔ پیرو / پیگیری | صادره |
| `deficiency` | رفع نواقص | صادره |
| `inquiry` | استعلام نظر از واحد بیرونی | صادره |
| `inquiry_reply` | دریافت پاسخ استعلام | وارده |
| `response` | پاسخ نهایی | صادره |
| `circular` | گردش موازی | صادره |

- `party_type`: `employer` / `contractor` / `design_unit` / `consultant` / `external` / `internal` / `other`
- `channel`: `letter` / `email` / `meeting` / `phone` / `system`
- `status`: `open` / `answered` / `overdue` / `closed`
- `compute_delay()` تأخیر را **بر حسب روز کاری** حساب می‌کند.
- `correspondence_summary()` شمارندهٔ وارده/صادره/باز/دیرکرد/پیرو/نواقص/استعلام می‌دهد؛
  «باز» شامل `open` و `overdue` است.
- پیوست‌ها با `correspondence_id` به مکاتبه وصل می‌شوند و در صفحهٔ سند با
  برچسب «اسکن» و نشان مکاتبه نمایش داده می‌شوند (`ON DELETE SET NULL`).

### تشخیص موضوع سند — `/work-package/intake`

وقتی سندی تازه به دست می‌رسد، پیش از ثبت باید معلوم شود به کدام موضوع تعلق دارد.
این صفحه سه گام دارد:

1. **تشخیص** — فرم `#detect-form` با `dfc_code`، `wp_code`، `letter_no`،
   `reference_no`، `sender_ref_no`، `automation`، `contract`، `party`، `subject`، `group`.
   موتور تطبیق امتیازدهی می‌کند (تطابق دقیق ← امتیاز بالاتر، سپس فازی) و کارت‌های
   `.intake-result` را با درصد تطابق، کد، موضوع، مرحله و دلیل‌های تطابق نشان می‌دهد.
2. **انتخاب** — کاربر روی نتیجهٔ درست کلیک می‌کند.
3. **پیوست** — فرم `#attach-form` باز می‌شود؛ اطلاعات مکاتبهٔ جدید (نوع، جهت،
   شمارهٔ نامه، تاریخ، طرف، کانال، مهلت، موضوع، خلاصه، متن) و فایل‌های اسکن
   (`attachments[]` / `scan_files[]`) ثبت و به همان موضوع وصل می‌شوند.

- نرمال‌سازی پیش از تطبیق: حذف نویسه‌های صفرعرض (ZWNJ و مشابه)، یکسان‌سازی
  ارقام فارسی/عربی، `ي→ی`، `ك→ک` و جمع‌کردن فاصله‌های تکراری.
- درج در موضوعی که مرحلهٔ آن `closed` / `archived` / `cancelled` است مسدود می‌شود.
- توابع اصلی: `detect_subject(**fields)`، `intake_document(package_id=…, payload=…, files=…)`،
  `recent_candidates(limit=8)`، `form_context()`.

### زنجیرهٔ اسناد مرتبط

هر سند دو نوع ارتباط دارد:

| ستون | معنا |
|---|---|
| `response_to_id` | سندی که **این سند دقیقاً به آن پاسخ داده** |
| `parent_package_id` | ریشهٔ زنجیره؛ همهٔ پاسخ‌ها به یک سطح نرمال می‌شوند |

`get_document_chain(package_id)` پنج مجموعهٔ **جدا** برمی‌گرداند و هر سند در
دقیقاً یکی از آن‌ها ظاهر می‌شود (بدون تکرار):

1. `parent` — سندی که این سند پاسخ آن است
2. `root` — ریشهٔ زنجیره
3. `replies` — پاسخ‌های ثبت‌شده
4. `siblings` — اسناد هم‌ریشه
5. `related_wps` — سایر اسناد همان پکیج کاری

> ثبت پاسخ سریع: از صفحهٔ سند دکمهٔ **«ثبت پاسخ»** فرم ثبت را با
> `?reply_to=<id>` باز می‌کند و هدف پاسخ از پیش پر می‌شود.

### بایگانی

- `archive_package(package_id, actor_id, reason=None)` ستون‌های `archived_at`،
  `archived_by` و `archive_reason` را می‌نویسد و رخداد `ARCHIVED` ثبت می‌کند.
- بایگانی دو رخداد تولید می‌کند: `STAGE_CHANGED` (تغییر مرحله) و `ARCHIVED`
  (دلیل و کنشگر) — رد پای دوگانه، عمدی.
- صفحهٔ سند در حالت بایگانی یک **نوار بایگانی** (تاریخ، بایگانی‌کننده، دلیل)
  نشان می‌دهد.
- در فهرست اسناد، سند بایگانی‌شده با نشان «بایگانی‌شده» و دلیل کوتاه‌شده
  متمایز می‌شود؛ `?scope=archived` فقط اسناد بایگانی را نشان می‌دهد.
- سیاست نگهداری: `ArchiveReportService.RETENTION_DAYS = 365` — اسناد
  پایان‌یافته‌ای که بیش از این مدت نگه داشته شده‌اند به‌عنوان «مشمول بایگانی»
  علامت می‌خورند.

### مهلت پاسخ (SLA)

روزهای کاری از تقویم سازمان کسر می‌شوند (پنجشنبه/جمعه + تعطیلات رسمی ثبت‌شده):

1. `document_subgroups.days_review` — اولویت اول
2. `document_groups.days_review`
3. `SSPE_DEFAULT_SLA_DAYS`

`recalculate_sla` مقدار را در `sla_days`، `sla_source`، `sla_start_date` و
`response_due_date` می‌نویسد و رخداد `SLA_RECALCULATED` ثبت می‌کند.
`refresh_overdue_flags()` اسناد `closed` / `archived` / `cancelled` را نادیده
می‌گیرد تا سند پایان‌یافته دیرکرد کاذب نگیرد.

### رخدادنگار (Audit Trail)

هر تغییر مهم در `document_package_events` ثبت می‌شود: کنشگر، زمان، نوع رخداد و
payload. ۲۲ نوع رخداد در `wp_event_service.EventType` تعریف شده‌اند
(`STAGE_CHANGED`، `ARCHIVED`، `REOPENED`، `SLA_RECALCULATED`، `ASSIGNED`، …).

### گزارش‌های کنترل اسناد

`/reports/` مرکز گزارش‌ها است: **۵ گروه و ۱۲ گزارش**. گزارش‌های مربوط به پکیج سند:

| گزارش | مسیر | کاربرد |
|---|---|---|
| دیرکرد اسناد | `/reports/package/overdue` | اسناد عبورکرده از مهلت، به‌تفکیک شدت |
| بار کاری کارشناسان | `/reports/package/workload` | توزیع کار باز میان کارشناسان |
| زمان چرخهٔ پردازش | `/reports/package/cycle-time` | مدت هر مرحله و انطباق با SLA |
| بایگانی و نگهداری | `/reports/package/archive` | دلیل بایگانی، مدت نگهداری، اسناد در انتظار |

گزارش‌های مکاتبات موضوع: **گردش مکاتبات** (`/reports/correspondence/flow`) و
**مکاتبات معوق** (`/reports/correspondence/overdue`).

> گزارش‌های «بر اساس وضعیت»، «بر اساس دپارتمان» و «بر اساس ناحیه» همراه با صفحهٔ
> قدیمی داشبورد و صفحهٔ «دپارتمان من» **حذف شده‌اند**؛ فهرست مرکزی `/reports/`
> تنها مرجع گزارش‌ها است.

### تاریخ‌ها — قرارداد ذخیره و نمایش

| نوع ستون | ذخیره | نمایش |
|---|---|---|
| `date_letter`، `date_received`، `response_due_date` | میلادی `YYYY/MM/DD` | `|jalali_date` |
| `*_at` (زمان رخداد) | `YYYY-MM-DD HH:MM:SS` | `|jalali_datetime` |

ورودی شمسی کاربر **باید** پیش از بایند شدن در SQL از
`DateHelper.convert_to_gregorian` بگذرد. این تابع هرگز استثنا پرتاب نمی‌کند؛
در صورت نامعتبر بودن، رشتهٔ ورودی را بدون تغییر برمی‌گرداند — پس هنگام
ساخت `WHERE` مقدار را با `text[:1].isdigit()` اعتبارسنجی کنید.

### دارایی‌های سمت کلاینت — همه محلی

هیچ قالبی نباید CSS/JS/فونت را از CDN بگیرد. همهٔ دارایی‌ها در
`static/vendor/` نگهداری می‌شوند:

| مسیر | نسخه | اندازه |
|---|---|---|
| `vendor/bootstrap/bootstrap.bundle.min.js` | 5.3.3 | ۷۹ KB |
| `vendor/bootstrap/bootstrap.rtl.min.css` | 5.3.3 | ۲۲۷ KB |
| `vendor/bootstrap-icons/` | 1.11.3 | ۲۱۱ KB |
| `vendor/fontawesome/` | 6.5.2 | ۹۸۹ KB |
| `vendor/vazirmatn/` | 33.003 | ۲۰۰ KB |
| `vendor/chartjs/` | 4.4.4 | ۲۱۴ KB |
| `vendor/pdfjs/` | — | ۱٫۳ MB |

**چرا؟** وابستگی به CDN یک رگرسیون واقعی ساخت: وقتی jsdelivr در دسترس
نبود، `bootstrap` تعریف نمی‌شد و `_previewModalInstance` در
`static/js/pages/work_package/view.js` پیش از رسیدن به PDF.js استثنا
می‌داد — مودال پیش‌نمایش برای همیشه روی «در حال آماده‌سازی پیش‌نمایش…»
می‌ماند. کتابخانهٔ PDF.js از قبل محلی بود، ولی مودالی که آن را نمایش
می‌داد از CDN می‌آمد.

سه تست این را قفل می‌کنند: `test_bootstrap_assets_are_vendored`،
`test_no_template_depends_on_icon_cdn` و `test_vendored_assets_are_served`.

---

## تقویم کاری و مهلت پاسخ

مهلت پاسخ هر سند از «گروه/زیرگروه سند» گرفته می‌شود و بر اساس **روز کاری** محاسبه می‌شود:

1. `document_subgroups.days_review` (اگر بزرگ‌تر از صفر باشد)
2. `document_groups.days_review`
3. `SSPE_DEFAULT_SLA_DAYS`

پنجشنبه‌ها و جمعه‌ها (یا هر روزی که در `SSPE_WEEKEND_DAYS` تعریف شود) و تعطیلات ثبت‌شده کسر می‌شوند.
مثال: شروع چهارشنبه با مهلت ۱ روز کاری → شنبه؛ اگر شنبه تعطیل رسمی باشد → یکشنبه.

- مدیریت تعطیلات: صفحهٔ `/calendar` (فقط admin/manager) — با **کلیک روی هر روز** می‌توانید آن را
  تعطیل یا غیرتعطیل کنید؛ افزودن/حذف با فرم هم هست. ماشین‌حساب سررسید هم در همین صفحه است.
- تعطیلات ثابت شمسی (نوروز، ۱۲ و ۱۳ فروردین، ۱۴ و ۱۵ خرداد، ۲۲ بهمن، ۲۹ اسفند) به‌صورت
  seed برای ۱۴۰۴ تا ۱۴۰۶ اضافه می‌شوند.
- تعطیلات قمری هر سال جابه‌جا می‌شوند و باید از همان صفحه ثبت شوند.
- ستون‌های `sla_days`، `sla_source` و `response_due_date` روی `document_packages` ذخیره می‌شوند
  (`services/work_package/wp_sla_service.py`).

---

## نقشه راه پیشنهادی

- [x] تفکیک `init_db.py` به `tables/` ، `seeds/` ، `repositories/`
- [x] پوشه‌بندی `services/` ، `forms/` و `routes/` بر اساس موجودیت
- [x] افزودن تست معماری برای جلوگیری از import نشدن ماژول‌های route
- [x] چرخهٔ عمر سند با رخدادنگار کامل — **اکنون پویا (۱۳ مرحله در دیتابیس)**
- [x] مدیریت کامل مراحل از UI: افزودن، ویرایش، حذف، فعال/غیرفعال، ترتیب، گراف انتقال
- [x] مکاتبات موضوع (پیرو، رفع نواقص، استعلام، پاسخ) با تأخیر روز کاری
- [x] تشخیص موضوع سند و پیوست فایل‌های اسکن به موضوع موجود
- [x] زنجیرهٔ «ورود → پاسخ» و اسناد هم‌پکیج بدون تکرار
- [x] بایگانی با دلیل، بازگشایی با بازتنظیم SLA و گزارش نگهداری
- [x] فهرست مرکزی گزارش‌ها + گزارش‌های تخصصی پکیج سند
- [ ] ادغام `static/css/app-ui.css` با ساختار ماژولار `core/base/components/pages`
- [ ] ادغام `database/documents.py` و `database/repositories/documents.py` (دو پیاده‌سازی `get_document`)
- [ ] افزودن تست برای سرویس‌های کلیدی (`wp_service`، `wp_assignment_service`، `wp_stage_service`، `wp_intake_service`، `wp_correspondence_service`، `search_service`)
- [ ] جایگزینی `init_db()` در زمان import با دستور `flask init-db`
- [ ] انتقال خروجی‌های تولیدشده از `uploads/` به مسیر `instance/exports/`
- [ ] جایگزینی `print("✅ ...")` با `logging` (روی کنسول با کدپیج غیر UTF-8 خطا می‌دهد)
- [ ] انتقال ۴۸ لاگ f-string باقی‌مانده به پارامترگذاری `logging`
- [ ] انتقال بلوک‌های `<script>` درون‌صفحه‌ای بزرگ (search، ai، assistant) به فایل‌های `static/js/pages/`
- [ ] رابط کاربری سیاست نگهداری (تعیین مدت نگهداری هر گروه سند)
