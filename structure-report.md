# ساختار پروژه SSPE (نسخه Sohrab 14050808)

> تحلیل خودکار ساختار پوشه‌ها و معماری برنامه — تاریخ: 1405/09/07
>
> **این نسخه پس از حذف زیرسیستم یادداشت و جدول قدیمی `documents` بازنویسی شده است.**

---

## ۱. خلاصه

این یک برنامه **وب Flask** (Python) برای مدیریت مستندات و گزارش‌های سازمانی (پروژه‌ها، پیمانکاران، کارشناسان، دپارتمان‌ها، ارجاع و کارتابل، هشدارها و دستیار هوش مصنوعی) است.

معماری آن **لایه‌ای بر پایه Blueprint** است:

```
app.py  →  routes/  →  services/  →  database/
                 ↘  forms/  (اعتبارسنجی)   ↘  helpers/ , security/  (کمکی)
                            ↕
                       templates/  +  static/
```

| مورد | مقدار |
|---|---|
| فایل‌های Python | ۲۶۴ (بدون فایل «copy» — همه پاک شده‌اند) |
| فایل‌های HTML (قالب) | ۷۹ |
| فایل‌های CSS | ۷۱ |
| فایل‌های JS | ۳۱ |
| مجموع فایل‌های کد | ۴۴۵ |
| خطوط Python | ~۴۴٫۸ هزار |
| خطوط کل کد (py+html+css+js) | ~۱۲۱٫۸ هزار |
| Blueprintهای ثبت‌شده | ۱۸ |
| مسیرهای ثبت‌شده | ۱۹۵ |
| جدول‌های دیتابیس | ۳۵ (+ `sqlite_sequence`) |
| صفحه‌های ثبت‌شده | ۳۶ |
| تست‌ها | ۳۵۸ (همه سبز) |

**توزیع فایل‌های Python بر اساس پوشه:**

| پوشه | تعداد |
|---|---|
| `services/` | ۸۷ |
| `database/` | ۷۰ |
| `routes/` | ۶۲ |
| `forms/` | ۲۲ |
| `tests/` | ۹ |
| `security/` | ۷ |
| `helpers/` | ۳ |
| ریشه (`app.py`، `run.py`، `config.py`) | ۳ |
| `scripts/` | ۱ |

---

## ۲. پشته فناوری (`requirements.txt`)

`Flask` · `Flask-SQLAlchemy` · `Flask-Migrate` · `Jinja2` · `Werkzeug` · `openpyxl` · `pandas` · `numpy` · `xlrd` · `python-pptx` · `openai` (دستیار AI) · `opencv-python` · `python-dotenv` · `gunicorn`

---

## ۳. لایه‌ها و مسئولیت هر پوشه

| پوشه | لایه | مسئولیت |
|---|---|---|
| `app.py` | نقطه ورود | `create_app()`، ثبت ۱۸ Blueprint، فیلترهای تاریخ جلالی، ردیابی فعالیت کاربر، context processor، هندلرهای خطای ۴۰۰–۵۰۰ |
| `run.py` | اجرا | فقط فراخوانی اپ |
| `config.py` | تنظیمات | کلاس `Config` (SECRET_KEY، مسیر دیتابیس و …) |
| `routes/` | کنترلر | تعریف Blueprintها و endpointها؛ زیرپوشه برای هر ماژول |
| `services/` | منطق کسب‌وکار | سرویس‌ها + خروجی/ورودی Excel و PowerPoint |
| `database/` | دسترسی داده | `connection.py`، `init_db.py`، `tables/`، `seeds/`، `repositories/` + `migrations/` |
| `forms/` | اعتبارسنجی | فرم‌های WTForms برای هر موجودیت |
| `helpers/` | کمکی | `date_helper.py` (تاریخ جلالی)، `console.py` |
| `security/` | امنیت | `decorators.py`، `passwords.py`، `permissions.py`، `pages.py`، `page_registry.py`، `page_guard.py` |
| `templates/` | نمایش | قالب‌های Jinja2، آینه‌ی ساختار `routes/` |
| `static/` | دارایی‌های سمت کلاینت | CSS چهارلایه، تصاویر، JS، آپلودهای کاربران |
| `instance/` | داده | فایل‌های SQLite |
| `uploads/` | خروجی موقت | خروجی‌های Excel |
| `scripts/` | ابزار | `seed_experts.py` (داده اولیه) |

---

## ۴. درخت کامل پوشه‌ها

```
SSPE/
├── app.py                     ← create_app()، ثبت ۱۸ Blueprint، فیلترهای جلالی
├── run.py  config.py  requirements.txt
├── database/
│   ├── connection.py          ← get_connection() (sqlite3.Row + foreign_keys)
│   ├── init_db.py             ← فقط هماهنگ‌کننده (۶۸ خط)
│   ├── users.py               ← CRUD قدیمی کاربران (سازگاری)
│   ├── migrations/            (۱۱ اسکریپت یک‌بارمصرف)
│   │   ├── add_management_action.py
│   │   ├── add_package_reporting_columns.py
│   │   ├── add_role_pages_column.py
│   │   ├── add_user_profile_columns.py
│   │   ├── add_user_supervisor_column.py
│   │   ├── drop_legacy_documents.py     ← حذف جدول قدیمی documents
│   │   ├── drop_note_notifications.py   ← حذف اعلان‌های یادداشت
│   │   ├── drop_note_tables.py          ← حذف document_notes / note_events / workflow_steps
│   │   ├── migrate_legacy_documents.py
│   │   ├── migrate_note_ids.py          ← تاریخی (با گارد _table_exists)
│   │   └── migrate_notification_events.py
│   ├── repositories/          ← ۱۱ ماژول CRUD
│   │   └── { areas, contract_types, contractors, document_groups, documents,
│   │         holidays, notifications, project_members, project_roles,
│   │         projects, users }.py
│   ├── seeds/                 ← ۱۰ ماژول داده پیش‌فرض
│   │   └── { admin, areas, contract_types, contractors, departments,
│   │         document_groups, holidays, project_roles, roles, statuses }.py
│   └── tables/                ← ۳۱ ماژول DDL
│       └── { areas, assistant_feedback, assistant_logs, calendar_holiday_events,
│             calendar_holidays, contract_types, contractors, departments,
│             document_groups, document_packages,
│             document_package_alarms, document_package_assignments,
│             document_package_attachments, document_package_counters,
│             document_package_deficiencies,   ← این فایل دو جدول می‌سازد
│             document_package_events, document_package_references,
│             document_package_scans, document_package_steps,
│             document_package_wp_links, document_statuses, document_subgroups,
│             group_subgroups, notifications, project_members, project_roles,
│             projects, roles, subgroup_departments, user_roles, users }.py
├── forms/                     ← ۱۰ پوشه، ۲۲ فایل
│   ├── auth/                  { __init__.py, forms.py }
│   ├── calendar/              { __init__.py, forms.py }
│   ├── contract_types/        { __init__.py, contract_type_form.py }
│   ├── contractors/           { __init__.py, contractor_form.py }
│   ├── departments/           { __init__.py, forms.py }
│   ├── document_group/        { __init__.py, forms.py }
│   ├── documents/             { __init__.py, forms.py, package_form.py }
│   ├── project_roles/         { __init__.py, project_role_form.py }
│   ├── projects/              { __init__.py, project_form.py }
│   └── users/                 { __init__.py, forms.py }
├── helpers/
│   ├── __init__.py
│   ├── console.py
│   └── date_helper.py         ← date_helper.py: now_tehran، format_jalali، parse_jalali_date
├── instance/
│   ├── database.db            ← دیتابیس فعال
│   └── database_backup_*.db   ← نسخه‌های پشتیبان پیش از حذف جدول‌ها
├── routes/                    ← ۱۸ Blueprint، ۱۹۵ مسیر، ۶۱ فایل
│   ├── cli.py                 ← دستورهای flask (pages-list، pages-sync)
│   ├── ai/                    { __init__.py, assistant.py, export_routes.py }      /assistant
│   ├── auth/                  { __init__.py, auth_routes.py }                      /auth
│   ├── calendar/              { __init__.py, calendar_routes.py }                  /calendar
│   ├── contract_types/        { __init__.py, contract_type_routes.py }             /contract-types
│   ├── contractors/           { __init__.py, contractor_routes.py }                /contractors
│   ├── departments/           { __init__.py, department_routes.py }                /departments
│   ├── document_group/        { __init__.py, group_routes.py, subgroup_routes.py,
│   │                            helpers.py }                                       /document-groups
│   ├── inbox/                 { __init__.py, inbox_routes.py }                     /inbox
│   ├── main/                  { __init__.py, main_routes.py }                      (بدون prefix)
│   ├── panel/                 { __init__.py, panel_routes.py }                     /panel
│   ├── profile/               { __init__.py, profile.py }                          /profile
│   ├── project_roles/         { __init__.py, project_role_routes.py }              /project-roles
│   ├── projects/              { __init__.py, project_routes.py }                   /projects
│   ├── reports/               (۱۶ فایل)                                             /reports
│   │   ├── index.py           ← REPORT_CATALOG (۴ دسته)
│   │   ├── details.py         ← صفحات ریزنگر (drill-down)
│   │   ├── package_overdue.py  package_workload.py
│   │   ├── package_cycle_time.py  package_archive.py  responsible.py
│   │   └── area.py  contractors.py  delays.py  department.py
│   │       department_performance.py  experts.py  projects.py  status.py  units.py
│   ├── roles/                 { __init__.py, role_routes.py }                      /roles
│   ├── search/                { __init__.py, search_routes.py }                    /search
│   ├── work_package/          { __init__.py, wp_routes.py, wp_alarm_routes.py,
│   │                            wp_api_routes.py, wp_attachment_routes.py,
│   │                            wp_step_routes.py }                                /work-package
│   ├── workflow/              { __init__.py, notification_routes.py }              /notifications
│   └── __init__.py            ← ثبت و صادرات همه Blueprintها
├── scripts/
│   └── seed_experts.py
├── security/                  ← ۷ ماژول
│   ├── decorators.py          ← @login_required، @role_required، @permission_required
│   ├── passwords.py           ← scrypt + ارتقای SHA-256
│   ├── permissions.py         ← ۲۸ کد مجوز در ۵ گروه
│   ├── pages.py               ← تاپل PAGES (۳۶ صفحه)
│   ├── page_registry.py       ← کشف endpointها و ثبت خودکار
│   └── page_guard.py          ← کنترل دید صفحه در before_request
├── services/                  ← ۸۹ فایل، ۱۶ پوشه
│   ├── ai/                    (۱۲ ماژول + ۱۲ handler)
│   │   ├── handlers/          { analytics, base, classification, expert_documents,
│   │   │                        filter, group, help, list, project, search,
│   │   │                        social, status }_handlers.py
│   │   ├── assistant_service.py  registry.py  nlu.py  context.py  formatters.py
│   │   ├── llm_service.py  llm_tools.py  llm_tools_extra.py  llm_config.py
│   │   ├── sanitizer.py  cache.py  search_filter_builder.py
│   ├── calendar/              { holiday_service.py, working_days.py }
│   ├── contract_types/        { contract_type_service.py }
│   ├── contractors/           { contractor_service.py, contractor_excel_service.py }
│   ├── departments/           { department_service.py, department_report_service.py,
│   │                            department_performance_service.py,
│   │                            department_expert_documents_service.py }
│   ├── document_group/        { group_service.py, subgroup_service.py,
│   │   │                        group_excel_service.py, subgroup_excel_service.py,
│   │   │                        subgroup_excel_flat_service.py }
│   │   └── report/            { ppt_service.py, excel_flat_service.py }
│   ├── profile/               { profile_service.py }
│   ├── project_roles/         { project_role_service.py }
│   ├── projects/              { project_service.py, project_member_service.py,
│   │                            project_excel_service.py }
│   ├── reports/               { package_report_service.py,
│   │                            organizational_report_service.py }
│   ├── roles/                 { role_service.py }
│   ├── search/                { search_service.py, search_filters.py,
│   │                            search_excel_service.py }
│   ├── users/                 { user_service.py, user_excel_service.py, avatar_service.py }
│   ├── work_package/          ← ۱۳ ماژول (قلب دامنه سند)
│   │   ├── wp_service.py      ← چرخه عمر، STAGE_META، create/close/archive/reopen
│   │   ├── wp_sla_service.py  ← محاسبه مهلت بر روز کاری
│   │   ├── wp_assignment_service.py  wp_step_service.py
│   │   ├── wp_alarm_service.py  wp_event_service.py (EventType)
│   │   ├── wp_deficiency_service.py  wp_attachment_service.py
│   │   ├── wp_list_service.py  wp_excel_service.py  wp_bulk_service.py
│   │   └── wp_access_service.py
│   └── workflow/              { notification_service.py }   ← تنها بازمانده
├── static/                    ← ۷۱ CSS + ۳۱ JS
│   ├── css/{app-ui.css, core/ (۳), base/ (۱), components/ (۲), pages/ (۶۴)}
│   ├── js/{app.js, components/ (۱), pages/ (۲۹)}
│   └── img/  fonts/
├── templates/                 ← ۷۹ قالب
│   ├── ai/assistant/index.html, ai/documents/view.html
│   ├── auth/logout.html
│   ├── calendar/index.html
│   ├── components/            { header, sidebar, footer }.html
│   ├── contract_types/        { form, list }.html
│   ├── contractors/           { form, list, view }.html
│   ├── departments/           { expert_breakdown, form, list, view }.html
│   ├── document_group/
│   │   ├── groups/            { detail, form, import, list }.html
│   │   └── subgroups/         { detail, form, import, list }.html
│   ├── errors/                { 400, 401, 403, 404, 500 }.html
│   ├── inbox/inbox.html
│   ├── notifications/         { list, notif_dropdown }.html
│   ├── panel/                 { users, add_user, edit_user, user_detail }.html
│   ├── profile/profile.html
│   ├── project_roles/         { form, list }.html
│   ├── projects/              { form, list, view }.html
│   ├── reports/               (۲۱ قالب)
│   │   ├── index.html         ← فهرست مرکزی گزارش‌ها
│   │   ├── _group_table.html  _year_filter.html   ← پارشال مشترک
│   │   ├── package_{archive, cycle_time, overdue, workload}.html
│   │   └── area, area_departments, contractor_report, delay_report,
│   │       department, department_documents, department_expert_documents,
│   │       department_performance, expert_report, project_report,
│   │       responsible, status, status_documents, unit_report
│   ├── roles/                 { assign, form, list }.html
│   ├── search/search.html
│   ├── work_package/          { list, view, new, alarms, print_label,
│   │                            print_list, bulk_result }.html
│   ├── access_denied.html  base.html  login.html  change_password.html
├── tests/
│   ├── conftest.py
│   ├── test_ai.py             (۴۸)   test_calendar.py        (۳۱)
│   ├── test_security.py       (۲۰)   test_ai_filters.py      (۱۹)
│   ├── test_sanitizer.py      (۱۲)   test_page_registry.py   (۱۱)
│   ├── test_smoke.py          (۱۰)   test_architecture.py    (۹)
│   ├── test_wp_view.py        (۱۹۰)           مجموع ۳۵۸
└── docs/
    ├── DESIGN.md
    └── INCOMING-DOCUMENT-DESIGN.md
```

---

## ۵. نقشه ماژول‌ها (Blueprint ↔ سرویس ↔ قالب)

| # | Blueprint | مسیر URL | کنترلر | سرویس | قالب |
|---|---|---|---|---|---|
| ۱ | `main_bp` | `/` | `routes/main/main_routes.py` | — (تغییرمسیر به فهرست اسناد) | `base.html`, `access_denied.html` |
| ۲ | `auth_bp` | `/auth` | `routes/auth/auth_routes.py` | `user_service`, `passwords` | `login.html`, `change_password.html`, `auth/logout.html` |
| ۳ | `departments_bp` | `/departments` | `routes/departments/` | `services/departments/` (۴ سرویس) | `departments/*` |
| ۴ | `panel_bp` | `/panel` | `routes/panel/panel_routes.py` | `user_service`, `user_excel_service`, `avatar_service` | `panel/*` |
| ۵ | `reports_bp` | `/reports` | `routes/reports/*` (۱۵ فایل) | `services/reports/` (۴ سرویس) | `reports/*` (۱۶ قالب) |
| ۶ | `profile_bp` | `/profile` | `routes/profile/profile.py` | `profile_service` | `profile/profile.html` |
| ۷ | `document_group_bp` | `/document-groups` | `routes/document_group/` | `services/document_group/` (۵ سرویس + `report/`) | `document_group/**` |
| ۸ | `assistant_bp` | `/assistant` | `routes/ai/assistant.py`, `export_routes.py` | `services/ai/` (۱۲ ماژول + ۱۲ handler) | `ai/assistant/index.html` |
| ۹ | `contractor_bp` | `/contractors` | `routes/contractors/` | `contractor_service`, `contractor_excel_service` | `contractors/*` |
| ۱۰ | `contract_types_bp` | `/contract-types` | `routes/contract_types/` | `contract_type_service.py` | `contract_types/*` |
| ۱۱ | `project_roles_bp` | `/project-roles` | `routes/project_roles/` | `project_role_service.py` | `project_roles/*` |
| ۱۲ | `projects_bp` | `/projects` | `routes/projects/` | `project_service`, `project_member_service`, `project_excel_service` | `projects/*` |
| ۱۳ | `work_package_bp` | `/work-package` | `routes/work_package/` (۸ فایل) | `services/work_package/` (۱۶ سرویس) | `work_package/*` |
| ۱۴ | `inbox_bp` | `/inbox` | `routes/inbox/inbox_routes.py` | `wp_access_service`, `wp_list_service` | `inbox/inbox.html` |
| ۱۵ | `notification_bp` | `/notifications` | `routes/workflow/notification_routes.py` | `notification_service.py` | `notifications/*` |
| ۱۶ | `search_bp` | `/search` | `routes/search/search_routes.py` | `search_service`, `search_filters`, `search_excel_service` | `search/search.html` |
| ۱۷ | `calendar_bp` | `/calendar` | `routes/calendar/calendar_routes.py` | `holiday_service`, `working_days` | `calendar/index.html` |
| ۱۸ | `roles_bp` | `/roles` | `routes/roles/role_routes.py` | `role_service`, `security/pages` | `roles/*` |

نکته: `services/work_package/` با ۱۶ سرویس بزرگ‌ترین دامنه است و `services/ai/` پیچیده‌ترین لایه را دارد
(NLU → registry → handlers). `routes/reports/` با ۱۵ فایل بزرگ‌ترین ماژول مسیریابی است.

---

## ۶. الگوی تکرارشونده در ماژول‌های جدید

ماژول‌هایی مثل `projects`، `contractors`، `contract_types`، `project_roles`، `roles` و `document_group`
دقیقاً یک الگوی ۵ پوشه‌ای دارند — این الگوی مرجع برای ساخت ماژول جدید است:

```
routes/<name>/  __init__.py (Blueprint + url_prefix)  +  <name>_routes.py
forms/<name>/   __init__.py  +  <name>_form.py
services/<name>/ __init__.py +  <name>_service.py  (+ <name>_excel_service.py)
templates/<name>/ list.html , form.html , view.html
app.py + routes/__init__.py   ← ثبت Blueprint در دو جا
```

---

## ۷. وضعیت انضباط ساختاری (به‌روزشده)

همه مشکلات گزارش اولیه رفع شده‌اند:

| مشکل اولیه | وضعیت کنونی |
|---|---|
| ۲۴ فایل تکراری «copy» | **۰** — همه در `_archive/duplicates/` |
| کد مرده (`routes.py`، `import_routes.py`) | **۰** — در `_archive/dead_code/` |
| فایل `.py/.html` داخل `uploads/` | پاک شد |
| سه دیتابیس در `instance/` | فقط `database.db` فعال + پشتیبان‌های تاریخ‌دار |
| فایل‌های زائد ریشه | `threshold`، `erore`، `یی`، `project_structure.json` آرشیو شدند |
| نبود تست | `tests/` با **۳۵۸ تست سبز** |
| نبود مستندات | `README.md` + `docs/` + همین گزارش |
| نبود `.gitignore` / `pyproject.toml` | هر دو موجود |
| `__pycache__` با دو نسخه پایتون | پاک شد؛ فقط `cpython-311` |

**بدهی فنی باقی‌مانده:**

| مورد | توضیح |
|---|---|
| `static/css/app-ui.css` | فایل جامع قدیمی، موازی با ساختار ماژولار؛ نیازمند بازبینی بصری صفحه‌به‌صفحه |
| `routes/reports/` با ۱۶ فایل تخت | بازآرایی پکیجی نیازمند به‌روزرسانی importها |
| `database/users.py` | CRUD قدیمی موازی با `repositories/users.py` (دو پیاده‌سازی `get_user`) |
| `init_db()` در زمان import | پیشنهاد: دستور `flask init-db` |

---

## ۸. مقایسه با طرح اولیه (`stracher.txt`)

طرح اولیه «SSPE Rev 1» ساختاری تمیز با `tests/` و بدون نسخه‌های تکراری داشت. پیاده‌سازی فعلی
بسیار گسترده‌تر شده (**۱۸ Blueprint** در برابر ۸) و ماژول‌های `ai`، `work_package`، `inbox`،
`calendar`، `roles`، `search`، `document_group`، `projects`، `contractors` اضافه شده‌اند.
انضباط ساختاری طرح اولیه بازیابی شده است: صفر فایل تکراری، صفر کد مرده، یک دیتابیس.

---

# ۹. وضعیت پس از اصلاح

> این بخش پس از اجرای مرحله ۱ (پاکسازی و استانداردسازی ساختار) افزوده شده است.

## ۹-۱. کارهای انجام‌شده

| ردیف | مشکل | اقدام | وضعیت |
|---|---|---|---|
| ۱ | ۲۴ فایل تکراری «copy» | انتقال به `_archive/duplicates/` با حفظ مسیر اصلی | ✅ |
| ۲ | ۵ فایل کد مرده | انتقال `routes.py` و `import_routes.py` به `_archive/dead_code/` | ✅ |
| ۳ | فایل‌های `.py/.html` داخل `uploads/` | همراه گروه copy آرشیو شدند | ✅ |
| ۴ | سه دیتابیس هم‌اندازه | `database all.db` و `database2.db` به `_archive/legacy_databases/`؛ فقط `database.db` فعال است | ✅ |
| ۵ | فایل‌های زائد ریشه | `threshold`، `erore`، `یی`، `project_structure.json` به `_archive/junk/` | ✅ |
| ۶ | ابزارهای توسعه در ریشه | `show_structure.py`، `stracher.txt`، `check_doc_control_dept.py` به `_archive/tools/` | ✅ |
| ۷ | نبود تست | `tests/` با ۸ تست pytest (Blueprintها، مسیرها، رندر، ریدایرکت، ۴۰۴، کامپایل قالب‌ها، نبود فایل copy) | ✅ |
| ۸ | نبود مستندات | `README.md` (معماری، راه‌اندازی، الگوی ماژول جدید) + `_archive/README.md` | ✅ |
| ۹ | نبود ابزار کیفیت کد | `pyproject.toml` با تنظیمات black / ruff / isort / pytest | ✅ |
| ۱۰ | نبود `.gitignore` | `.gitignore` برای کش‌ها، دیتابیس، `uploads/`، `.env`، `_archive/`، `_backup/` | ✅ |
| ۱۱ | کش `__pycache__` (۳۳ پوشه) | حذف شد (بازتولیدشدنی) | ✅ |
| ۱۲ | مسیر دیتابیس غیرقابل‌تنظیم | `config.py`: افزودن متغیر محیطی `SSPE_DATABASE_PATH` با حفظ مقدار پیش‌فرض | ✅ |
| ۱۳ | `static/css/app-ui.css` موازی با ساختار ماژولار | نیازمند بازبینی بصری صفحه‌به‌صفحه | ⏳ بعدی |
| ۱۴ | `routes/reports/` با ۱۵ فایل تخت | نیازمند بازآرایی پکیجی و به‌روزرسانی importها | ⏳ بعدی |
| ۱۵ | `init_db()` در زمان import | پیشنهاد: دستور `flask init-db` | ⏳ بعدی |

## ۹-۲. آمار نهایی

| شاخص | مقدار |
|---|---|
| فایل‌های کد فعال | **۴۴۵** (۲۶۴ py + ۷۹ html + ۷۱ css + ۳۱ js) |
| فایل Python | **۲۶۴** (~۴۴٫۸ هزار خط) |
| فایل HTML | **۷۹** |
| فایل CSS | **۷۱** |
| فایل JS | **۳۱** |
| فایل‌های تکراری «copy» | **۰** |
| دیتابیس فعال در `instance/` | **۱** (`database.db`) |
| مسیرهای ثبت‌شده (routes) | **۱۹۵** |
| Blueprintها | **۱۹** |
| جدول‌های دیتابیس | **۳۲** |
| صفحه‌های ثبت‌شده | **۳۷** |
| تست | **۳۵۸ (همه سبز)** |

## ۹-۳. ریشه پروژه پس از اصلاح

```
SSPE/
├── app.py                  ← create_app، ثبت ۱۸ Blueprint
├── run.py
├── config.py               ← + پشتیبانی از SSPE_DATABASE_PATH
├── requirements.txt
├── pyproject.toml          ← black / ruff / isort / pytest
├── .gitignore
├── README.md
├── structure-report.md     ← همین گزارش
│
├── database/  forms/  helpers/  security/  services/  routes/
├── templates/  static/  scripts/  docs/
├── tests/                  ← جدید: conftest.py + test_smoke.py
├── instance/               ← فقط database.db
├── uploads/                ← خروجی‌های Excel
├── _archive/               ← ۳۶ فایل خارج‌شده از کد فعال + MOVED-FILES.tsv
└── _backup/                ← SSPE-20261031-1528.zip (۲۲٫۲ MB)
```

## ۹-۴. اعتبارسنجی

- `python -m pytest` → **۸ تست پاس**
- اجرای برنامه با دیتابیس واقعی → **۱۹۵ مسیر، ۱۸ Blueprint، بدون خطا**
- کامپایل همه ۶۶ قالب Jinja2 → **بدون خطا**
- هیچ فایل فعالی در `routes/`، `services/`، `forms/`، `helpers/`، `templates/`، `static/` به فایل‌های آرشیوشده ارجاع نمی‌دهد

**نقطه بازگشت:** استخراج `_backup/SSPE-20261031-1528.zip` روی ریشه پروژه، وضعیت قبل از تغییرات را کامل بازمی‌گرداند.

> ⚠️ **تصحیح:** این zip با `Compress-Archive` ساخته شده بود و **ساختار پوشه‌ها را حفظ نمی‌کند** (همه فایل‌ها در یک سطح قرار گرفتند). به‌همین دلیل حذف و با `_backup/SSPE-after-refactor-<timestamp>.zip` جایگزین شد که با `zipfile` ساخته شده و مسیرهای نسبی را کامل نگه می‌دارد (۳۸۶ فایل، ۳۷۳ مسیر تودرتو).

---

# ۱۰. مرحله ۲ — تفکیک `init_db.py` و پوشه‌بندی سرویس/فرم/روت

## ۱۰-۱. مسئله

`database/init_db.py` یک ماژول غول‌آسا بود: **۲۴۵۹ خط، ۸۷ KB** شامل هم‌زمان:

- ساخت جدول‌ها
- ایندکس‌ها
- توابع داده پیش‌فرض (`create_default_*`)
- توابع CRUD (`get_user`، `create_project`، `create_notification`، …)

یعنی برای اصلاح یک ستون در جدول `notifications` باید در فایلی با ۲۴۵۹ خط جست‌وجو می‌کردید — دقیقاً همان چیزی که قرار بود از آن پرهیز شود.

در کنار آن، `services/` و `forms/` و `routes/` هم فایل‌های تخت داشتند: `user_service.py`، `auth_forms.py`، `panel.py` و… که با پوشه‌های ماژول‌های دیگر (`projects/`، `contractors/`) ناهمگون بودند.

## ۱۰-۲. ساختار جدید دیتابیس

> اعداد زیر وضعیت **کنونی** است (پس از حذف `documents`، `document_notes`، `note_events` و `workflow_steps`).

```
database/
├── connection.py           ← اتصال SQLite
├── init_db.py              ← ۶۸ خط: فقط هماهنگ‌کننده
├── users.py                ← CRUD قدیمی کاربران (سازگاری)
├── tables/                 ← ۳۳ فایل → ۳۵ جدول
│   ├── __init__.py         ← TABLES + create_all() + create_indexes()
│   ├── users.py            ← CREATE_SQL + INDEX_SQL + create()
│   ├── roles.py  user_roles.py  notifications.py
│   ├── document_statuses.py  areas.py  departments.py
│   ├── document_groups.py  document_subgroups.py
│   ├── group_subgroups.py  subgroup_departments.py
│   ├── document_packages.py             ← جدول اصلی (۸۱ ستون)
│   ├── document_package_assignments.py  document_package_events.py
│   ├── document_package_alarms.py       document_package_references.py
│   ├── document_package_wp_links.py     document_package_attachments.py
│   ├── document_package_correspondence.py ← مکاتبات موضوع
│   ├── document_package_counters.py     document_package_steps.py
│   ├── document_package_deficiencies.py ← دو جدول: deficiencies + deficiency_items
│   ├── document_package_scans.py
│   ├── work_package_stages.py           ← مراحل سند (پویا، ۱۳ ردیف)
│   ├── work_package_stage_transitions.py ← گراف انتقال (۲۹ یال)
│   ├── contractors.py  contract_types.py  project_roles.py  projects.py
│   ├── project_members.py
│   ├── calendar_holidays.py  calendar_holiday_events.py
│   └── assistant_logs.py  assistant_feedback.py
├── seeds/                  ← ۱۰ فایل، داده‌های پیش‌فرض
│   ├── __init__.py         ← SEED_STEPS + run_all()
│   └── statuses · areas · departments · document_groups · contract_types
│       · project_roles · admin · contractors · holidays · roles
└── repositories/           ← ۱۱ فایل، توابع CRUD
    ├── __init__.py
    ├── users.py · areas.py · contract_types.py · project_roles.py
    ├── projects.py · project_members.py · contractors.py
    └── holidays.py · notifications.py · document_groups.py · documents.py
```

`init_db.py` الان فقط این است:

```python
def init_db():
    os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
    connection = get_connection()
    cursor = connection.cursor()
    try:
        _create_tables(cursor)        # database/tables/
        _migrate_documents(cursor)    # ستون‌های جدید documents
        _create_indexes(cursor)       # ایندکس‌های هر جدول
        connection.commit()
    finally:
        connection.close()
    _run_seeds()                      # database/seeds/
```

## ۱۰-۳. سازگاری با کد موجود

۲۶ نقطه از کد، توابع را از `database.init_db` import می‌کردند (`from database.init_db import get_document`). همه آن‌ها **بدون تغییر کار می‌کنند**، چون `init_db.py` این توابع را از `database/repositories/` دوباره صادر می‌کند:

```python
from .repositories import *          # سازگاری
__all__ = ["init_db"] + list(_REPOSITORY_EXPORTS)
```

## ۱۰-۴. ساختار جدید سرویس / فرم / روت

| لایه | قبل | بعد |
|---|---|---|
| `services/` | ۱۶ سرویس تخت + ۸ پوشه | **۱۶ پوشه**، صفر فایل تخت |
| `forms/` | ۴ فرم تخت + ۶ پوشه | **۱۰ پوشه**، صفر فایل تخت |
| `routes/` | ۶ روت تخت + ۱۱ پوشه | **۱۹ پوشه**، صفر فایل تخت |

نمونه‌ها:

```
services/user_service.py     → services/users/user_service.py
services/avatar_service.py   → services/users/avatar_service.py
services/department_*.py (۵) → services/departments/
services/*_report_service.py → services/reports/
forms/auth_forms.py          → forms/auth/forms.py
forms/user_forms.py          → forms/users/forms.py
routes/panel.py              → routes/panel/panel_routes.py + __init__.py
routes/auth.py               → routes/auth/auth_routes.py + __init__.py
```

همه importها در **۲۲ فایل** بازنویسی شدند (`services.user_service` → `services.users.user_service` و …). برای روت‌ها هیچ بازنویسی import لازم نبود، چون `routes/<name>/__init__.py` همان `auth_bp`/`panel_bp` را صادر می‌کند و `from .auth import auth_bp` در `routes/__init__.py` دست‌نخورده کار می‌کند.

## ۱۰-۵. باگ واقعی که در همین مسیر پیدا شد

هنگام مقایسه فهرست مسیرها، تعداد از ۱۵۶ به ۱۵۷ رسید. علت:

> **`routes/reports/responsible.py` در `routes/reports/__init__.py` import نشده بود.**

نتیجه: مسیر `/reports/responsible` هرگز ثبت نمی‌شد و صفحه «مسئول رسیدگی» (همراه با `templates/reports/responsible.html` و `static/css/pages/responsible.css`) در برنامه واقعی **۴۰۴ می‌داد** — با اینکه فایل‌هایش کامل بودند.

این باگ با یک خط import اصلاح شد و برای اینکه تکرار نشود، تست `test_every_route_module_is_imported` اضافه شد.

## ۱۰-۶. اعتبارسنجی مرحله ۲

| بررسی | نتیجه |
|---|---|
| برابری ساختار دیتابیس (۱۸ جدول + ۴۲ ایندکس) | **۶۰ آبجکت، کاملاً یکسان** |
| برابری رکوردهای seed | **یکسان** (users=1، statuses=5، departments=11، document_groups=18، contract_types=12، project_roles=8) |
| توابع CRUD منتقل‌شده | **۷۶ از ۷۶** (بدون گم‌شدن) |
| import سالم همه ماژول‌ها | **۱۸۶ ماژول، بدون خطا** |
| مسیرهای ثبت‌شده | **۱۵۷** (۱۵۶ قبلی + مسیر responsible که تازه فعال شد) |
| Blueprintها | **۱۸** (بدون تغییر) |
| تست‌ها | **۱۳ پاس** (۸ دود + ۵ معماری) |

## ۱۰-۷. آمار نهایی

| شاخص | ابتدا | مرحله ۱ | مرحله ۲ |
|---|---|---|---|
| خطوط `init_db.py` | ۲۴۵۹ | ۲۴۵۹ | **۳۸** |
| فایل‌های تخت در `services/` | ۱۶ | ۱۶ | **۰** |
| فایل‌های تخت در `forms/` | ۴ | ۴ | **۰** |
| فایل‌های تخت در `routes/` | ۶ | ۶ | **۰** |
| ماژول‌های دیتابیس | ۴ | ۴ | **۴۱** (۱۸ جدول + ۹ seed + ۱۰ CRUD + ۴ پایه) |
| تست | ۰ | ۸ | **۱۳** |
| مسیرهای ثبت‌شده | ۱۵۶ | ۱۵۶ | **۱۵۷** |

**نقطه بازگشت مرحله ۲:** `_backup/SSPE-after-refactor-20261031-1543.zip` (۳۸۶ فایل، با حفظ ساختار پوشه‌ها) و نسخه اصلی `init_db.py` در `_archive/refactor/init_db.py.original`.

---

# ۱۱. مرحله ۳ — بازطراحی لایه‌ی نمایش (CSS و JS)

## ۱۱-۱. تشخیص

اندازه‌گیری اولیه نشان داد مشکل اصلی «کمبود استایل» نیست، بلکه **جای اشتباه استایل** است:

| شاخص | مقدار قبل |
|---|---|
| خطوط CSS داخل قالب‌ها | **۴۵٬۵۶۲** خط در ۶۱ قالب |
| خطوط CSS در فایل‌های واقعی | ۷٬۳۱۹ خط در ۳۵ فایل |
| فایل‌های CSS که **هیچ‌جا استفاده نمی‌شدند** | **۲۸ از ۳۵** |
| خطوط JS داخل قالب‌ها | **۱۲٬۲۴۰** خط در ۳۹ قالب |
| خطوط JS در فایل‌های واقعی | ۹۹ خط (`app.js`) |
| بلوک‌های استایل تکراری (کپی‌برداری) | ۰ |
| بلوک‌های استایل حاوی Jinja (مانع استخراج) | ۰ |

یعنی هر صفحه استایل خودش را در دل خودش حمل می‌کرد و ۸۰٪ فایل‌های CSS پروژه مرده بودند.

## ۱۱-۲. کاری که انجام شد

**CSS — ۵۵ قالب، ۴۵٬۴۴۲ خط:**
```
templates/reports/unit_report.html  →  static/css/pages/reports/unit.css
templates/components/sidebar.html → static/css/components/sidebar.css
```
- هر قالب دقیقاً یک فایل CSS با **مسیر آینه‌ای** دارد
- لینک در `{% block styles %}` قالب قرار گرفت (در انتهای head، مثل قبل)
- قالب‌های partial (بدون `{% extends %}`) در `base.html` لینک شدند — **بعد از** بلوک styles، چون قبلاً استایلشان در body و بعد از استایل صفحه بود؛ ترتیب آبشاری حفظ شد

**JS — ۲۲ قالب، ۶٬۲۹۸ خط:**
```
templates/search/search.html  →  static/js/pages/search/search.js
```
- جای تگ `<script>` **تغییر نکرد** (بدون `defer`)، فقط محتوا به فایل رفت → ترتیب اجرا و زمان‌بندی یکسان

**CSS مرده — ۲۸ فایل، آرشیو شد:**
`static/css/components/*` و `pages/{dashboard3,responsible,status,users}.css` که هیچ قالبی به آن‌ها ارجاع نمی‌داد.

> **پاک‌سازی بعدی (نسخهٔ پویای مراحل):** سه فایل `pages/reports/{area,department,status}.css`
> هم که پس از حذف گزارش‌های «براساس ناحیه/دپارتمان/وضعیت» بی‌ارجاع مانده بودند به
> `_archive/dead_css/css/pages/reports/` منتقل شدند. پوشهٔ `static/css/pages/reports/`
> اکنون فقط `index.css`، `department_performance.css` و `_package_report.css` را دارد.
## ۱۱-۳. وضعیت بعد

| شاخص | قبل | بعد |
|---|---|---|
| CSS داخل قالب‌ها | ۴۵٬۵۶۲ | **۰** |
| فایل‌های CSS زنده | ۷ | **۷۱** |
| فایل‌های CSS مرده | ۲۸ | **۰** |
| JS داخل قالب‌ها | ۱۲٬۲۴۰ | **۳٬۵۸۷** (۱۷ قالب) |
| فایل‌های JS | ۱ | **۳۱** |
| ارجاع استاتیک شکسته | — | **۰ از ۱۳۹** |

## ۱۱-۴. باقی‌مانده: قالب‌های دارای JS درون‌خطی

> یادداشت: این جدول مقطع تاریخیِ مهاجرت را ثبت می‌کند. قالب‌های `dashboard/index.html`،
> `reports/department_expert_documents.html`، `reports/department_documents.html` و
> `reports/area_departments.html` پس از آن **حذف شده‌اند** (صفحه داشبورد و گزارش‌های
> براساس وضعیت/دپارتمان/ناحیه برداشته شدند).

| خط غیرخالی | قالب |
|---:|---|
| ۸۳۱ | `ai/assistant/index.html` |
| ۳۲۵ | `notifications/notif_dropdown.html` |
| ۲۹۴ | `components/header.html` |
| ۱۹۰ | `notifications/list.html` |
| ۳۶ | `auth/logout.html` |
| ۳۵ | `contractors/view.html` |
| ۳۵ | `base.html` |
| ۹ | `reports/department_performance.html` |
| ۶ | `work_package/view.html` |
| ۳ | `work_package/new.html` |
| ۳ | `search/search.html` |
| ۱ | `departments/view.html` |
| ۱ | `departments/expert_breakdown.html` |

جمع: **۳٬۵۸۷** خط JS درون‌خطی در **۱۷** قالب. این‌ها بلوک `<script>` بدون `src` دارند؛
بخشی با `{{ }}` ساخته می‌شود و بخشی مستقل است. الگوی مهاجرت در `docs/DESIGN.md` بخش ۵ آمده است.


## ۱۱-۵. تست‌های جدید معماری

| تست | چه چیزی را تضمین می‌کند |
|---|---|
| `test_static_references_resolve` | هیچ ارجاع CSS/JS به فایل ناموجود |
| `test_no_inline_page_styles` | استایل صفحه دوباره داخل قالب برنگردد |
| `test_css_is_linked_from_base` | ترتیب آبشاری core → base → app-ui |

**جمع تست‌های معماری: ۹ پاس از ۳۵۸ تست پروژه.**

کل تست‌ها (۳۵۸ مورد): `test_wp_view` ۱۹۰ (پارامتریک)، `test_ai` ۴۸، `test_calendar` ۳۱،
`test_security` ۲۰، `test_ai_filters` ۱۹، `test_sanitizer` ۱۲، `test_page_registry` ۱۱، `test_smoke` ۱۰، `test_architecture` ۹.

## ۱۱-۶. نکته‌ی بازبینی

محتوای CSS و JS **کلمه‌به‌کلمه** منتقل شد و جای منطقی بارگذاری حفظ شد؛ اما تغییر ترتیب واقعی در مرورگر را فقط چشم انسان می‌تواند تأیید کند. قبل از انتشار، این صفحه‌ها یک‌بار بازبینی شوند:

`/work-package/` · `/work-package/new` · `/work-package/intake` · `/work-package/stages` · `/reports` · `/search` · `/projects` · `/panel/users` · `/profile` · `/assistant`

---

# ۱۲. مرحله ۴ — بخش هوش مصنوعی: تست، امنیت، دو باگ

## ۱۲-۱. وضعیت اولیه

بخش AI از نظر حجم کامل بود (۹ ماژول سرویس، ۸ فایل handler، ۳۲ intent، ۱۱ مسیر)،
اما **صفر تست** داشت. یعنی هیچ سپری برای تغییرات آینده نداشت.

## ۱۲-۲. تست‌ها — `tests/test_ai.py` (۲۷ تست)

| گروه | تست‌ها |
|---|---|
| ثبت intentها | تعداد، ساختار `info()`، رد ثبت تکراری |
| تشخیص | سه intent پرکاربرد، سؤال نامفهوم، پنهان‌بودن intent ادمین |
| ساختار پاسخ | شکل `Formatters.response`، پاسخ استاندارد، پاسخ نامفهوم، سؤال خالی، برش سؤال بلند |
| محدودیت نرخ | قفل بعد از سقف، جدابودن شمارنده‌ی هر کاربر |
| HTTP | `ping` عمومی، ریدایرکت صفحه، ۴۰۱ برای API بدون لاگین، پاسخ JSON، رد سؤال خالی |
| امنیت | نبود کلید در سورس، خواندن از env، عدم افشای کلید در `describe()` |
| رگرسیون | خراب‌نشدن «تکمیل»، وجود intent راهنما |

LLM در fixture به‌صورت خودکار خاموش می‌شود تا هیچ تستی به شبکه درخواست نزند.

## ۱۲-۳. باگ ۱ — `NLU.clean` کلمه‌ها را می‌شکست

```python
# قبل
for w in sorted(cls.CONDITIONAL_FILLERS, key=len, reverse=True):
    text = text.replace(w, " ")       # بدون مرز کلمه
```

`CONDITIONAL_FILLERS` شامل «کمی» است و «تکمیل» هم شامل «کمی» است:

```
"چند سند تکمیل شده؟"  →  clean()  →  "چند سند ت ل شده"  →  intent: unknown
```

یعنی **intent شمارش اسناد تکمیل‌شده هرگز کار نمی‌کرد**. هر کلمه‌ای که «کمی»،
«یک» یا «یه» را در خود داشت (تکمیل، یکسان، یکی…) خراب می‌شد.

**اصلاح:** حذف با مرز کلمه (`NLU._strip_words`). چون `\b` برای فارسی کار
نمی‌کند، مرز با «فاصله یا ابتدا/انتهای رشته» تعریف شد.

## ۱۲-۴. باگ ۲ — «راهنما» حلقه بود

همه‌ی پاسخ‌های «نامفهوم» و «خالی» به کاربر پیشنهاد می‌دادند **«راهنما»**
بنویسد، ولی هیچ intentی این عبارت را نمی‌شناخت:

```
"راهنما"  →  unknown  →  پیشنهاد: راهنما  →  ...
```

**اصلاح:** `services/ai/handlers/help_handlers.py` با intent `help`
(اولویت ۹۹) که همان `_help_response` موجود را برمی‌گرداند. اکنون ۳۳ intent.

## ۱۲-۵. امنیت — کلیدهای API از سورس حذف شدند

| قبل | بعد |
|---|---|
| `AVALAI_API_KEY = "aa-Dl7Ex..."` در `llm_config.py` | فقط `os.environ.get("AVALAI_API_KEY", "")` |
| `DEEPSEEK_API_KEY = "sk-9824..."` در `llm_config.py` | فقط از `.env` |
| هیچ `.env` وجود نداشت | `.env` + `.env.example` |
| `python-dotenv` نصب بود ولی استفاده نمی‌شد | `config.py` بارگذاری می‌کند |

مقادیر واقعی به `.env` منتقل شدند، پس برنامه بدون تغییر کار می‌کند.

## ۱۲-۶. اعتبارسنجی

| بررسی | نتیجه |
|---|---|
| تست‌های AI | **۲۷ پاس** |
| کل تست‌ها | **۴۳ پاس** (۸ دود + ۸ معماری + ۲۷ AI) |
| تشخیص ۱۳ سؤال نمونه | **۱۲ درست** (قبل از اصلاح: ۱۱) |
| intentها | ۳۲ → **۳۳** |
| کلید در سورس | **۰** |

**نقطه بازگشت:** `_backup/SSPE-ai-<timestamp>.zip`

---

# ۱۳. مرحله ۵ — دستیار: پوشش پروژه/پیمانکار و احوال‌پرسی

## ۱۳-۱. تشخیص اولیه

پرسش: «آیا دستیار می‌تواند خودش به سؤالات پاسخ دهد یا باید کد نوشت؟»

بررسی نشان داد **باید کد نوشت**، به دو دلیل:

| لایه | وضعیت قبل |
|---|---|
| ابزارهای LLM | ۹ ابزار — همه درباره‌ی **اسناد**. هیچ ابزاری برای پروژه، پیمانکار یا ناحیه نبود |
| intentهای rule-based | ۳۳ intent — بدون احوال‌پرسی، بدون پروژه |

یعنی LLM بدون ابزار به داده‌ی پروژه‌ها دسترسی ندارد (و اگر بسازد، توهم است)،
و مسیر آفلاین هم «سلام» را نمی‌فهمید.

## ۱۳-۲. آنچه اضافه شد

### الف) `services/ai/handlers/social_handlers.py` — ۵ intent

| intent | نمونه |
|---|---|
| `greeting` | سلام، صبح بخیر، درود |
| `how_are_you` | چطوری، چه خبر |
| `thanks` | ممنون، مرسی، سپاس |
| `goodbye` | خداحافظ، فعلاً |
| `who_are_you` | تو کی هستی |

پاسخ‌ها با نام کوچک کاربر و سلام متناسب با ساعت روز شخصی‌سازی می‌شوند:
`صبح بخیر` تا ۱۲، `وقت بخیر` تا ۱۷، `عصر بخیر` تا ۲۱، سپس `شب بخیر`.

**نکته‌ی حیاتی:** الگوها با `^` و `$` لنگر انداخته‌اند. بدون این کار:

```
«سلام چند سند تکمیل شده؟»  →  greeting  ❌  (سؤال واقعی بلعیده می‌شود)
«سلام چند سند تکمیل شده؟»  →  count_completed  ✅
```

### ب) `services/ai/handlers/project_handlers.py` — ۶ intent

| intent | نمونه |
|---|---|
| `count_projects` | چند پروژه داریم؟ |
| `list_projects` | لیست پروژه‌ها |
| `project_details` | وضعیت پروژه خط ۲ |
| `count_contractors` | چند پیمانکار داریم |
| `list_contractors` | لیست پیمانکارها |
| `list_areas` | نواحی |

این handlerها همان repositoryهای موجود را صدا می‌زنند
(`database/repositories/projects.py` و …) — نه SQL تازه.

### ج) `services/ai/llm_tools.py` — ۶ ابزار جدید (۹ → ۱۵)

| ابزار | کار |
|---|---|
| `list_projects` | لیست پروژه با فیلتر وضعیت |
| `get_projects_summary` | آمار پروژه‌ها |
| `search_projects` | جستجو با نام/کد |
| `list_contractors` | لیست/جستجوی پیمانکار |
| `list_areas` | لیست نواحی |
| `get_contractor_documents` | اسناد یک پیمانکار |

## ۱۳-۳. تست‌های اضافه‌شده (۲۷ → ۴۸)

- تشخیص ۱۱ intent جدید (پارامتری)
- لنگرگذاری احوال‌پرسی (سؤال واقعی بلعیده نشود)
- «وضعیت پروژه X» → `project_details` نه `count_projects`
- پاسخ صمیمانه برای سلام/تشکر/خداحافظی
- پوشش ابزارهای LLM و اجرای واقعی آن‌ها

## ۱۳-۴. تعارض امتیاز که پیدا و رفع شد

`detect()` بر اساس «اولویت × اطمینان» انتخاب می‌کند، نه فقط اولویت:

```
count_projects   : 88 × 0.90 = 79.2   ← «وضعیت پروژه تست» را می‌برد
project_details  : 89 × 0.85 = 75.65
```

اصلاح: الگوی شمارش با `$` لنگر انداخت (تا وقتی نام پروژه دنبالش است فعال نشود)
و اولویت `project_details` به ۹۳ رسید.

## ۱۳-۵. اعتبارسنجی

| بررسی | نتیجه |
|---|---|
| intentها | ۳۳ → **۴۴** |
| ابزارهای LLM | ۹ → **۱۵** |
| تست‌های AI | ۲۷ → **۴۸** |
| کل تست‌ها | ۴۳ → **۶۴ پاس** |
| تشخیص ۱۲ پیام نمونه | **۱۲ درست** |
| داده‌ی واقعی برگشتی | ۱۰۴ پروژه · ۴۲ پیمانکار · ۱۲ ناحیه |
| مسیرها | ۱۵۷ (بدون تغییر) |

**نقطه بازگشت:** `_backup/SSPE-assistant-<timestamp>.zip`

---

# ۱۴. مرحله ۶ — سؤال با فیلترهای پیشرفته + خروجی اکسل

## ۱۴-۱. هدف

کاربر بتواند به زبان طبیعی سؤال فیلترشده بپرسد و خروجی اکسل بگیرد:

> «اسناد پیمانکار آبسان پالایش در ناحیه سیالات با وضعیت تکمیل از ماه گذشته»
> «خروجی اکسل اسناد پیمانکار MMTE»

## ۱۴-۲. اجزای ساخته‌شده

| فایل | نقش |
|---|---|
| `services/search/search_excel_service.py` | ساخت فایل اکسل از رکوردها (استایل، RTL، عرض ستون‌ها) |
| `services/search/search_filters.py` | نگاشت نام پارامترها + ساخت URL دانلود + توضیح انسانی فیلترها |
| `services/ai/search_filter_builder.py` | تبدیل جمله‌ی فارسی به فیلتر (وضعیت، موجودیت، بازه تاریخ، متن آزاد) |
| `services/ai/handlers/filter_handlers.py` | intentهای `filtered_search` و `filtered_export` |
| `routes/ai/export_routes.py` | مسیر `/assistant/export/search` برای دانلود xlsx |
| `services/ai/llm_tools_extra.py` | ۸ ابزار LLM (پروژه/پیمانکار/ناحیه/جستجو/اکسل) |

## ۱۴-۳. معماری

```
سؤال → SearchFilterBuilder → search_documents() → FilterHandlers → پاسخ + لینک
                                                        ↓
                              /assistant/export/search → build_search_excel() → xlsx
```

`search_documents()` **منبع واحد حقیقت** است؛ هیچ کوئری فیلتر دستی نوشته نشد.

## ۱۴-۴. نکته‌ی داده‌ای مهم

تاریخ‌ها در دیتابیس **میلادی** (`YYYY/MM/DD`) ذخیره شده‌اند ولی کاربر شمسی
می‌نویسد. `SearchFilterBuilder` تبدیل را انجام می‌دهد:

| عبارت کاربر | بازه‌ی تولیدشده |
|---|---|
| ماه گذشته | `2026/09/23` تا `2026/10/22` (مهر ۱۴۰۵) |
| امسال | `2026/03/21` تا امروز |
| ۱۴۰۵/۰۱/۰۱ | `2026/03/21` |

## ۱۴-۵. ⚠️ حادثه‌ی انکودینگ (مهم)

در جریان این مرحله، `services/ai/llm_tools.py` **بی‌صدا خراب شد**:

```python
# قبل
"description": "شمارش اسناد بر اساس وضعیت"
# بعد از نوشتن با PowerShell
"description": "ط´ظ…ط§ط±ط´ ط§ط³ظ†ط§ط¯ ط¨ط± ط§ط³ط§ط³ ظˆط¶ط¹غŒطھ"
```

**علت:** `Get-Content -Raw` در PowerShell 5.1 فایل را با کدپیج سیستم (cp1256)
می‌خواند و `Set-Content -Encoding UTF8` نتیجه را دوباره می‌نویسد → UTF-8 فارسی
به mojibake تبدیل می‌شود، **بدون هیچ خطا یا هشداری**.

**تأثیر:** توضیحات ابزارهای LLM خراب شد؛ در نتیجه مدل نمی‌توانست ابزار درست را
انتخاب کند (کار می‌کرد، ولی با توضیح بی‌معنی).

**بازیابی:** فایل از پشتیبان سالم `SSPE-display-refactor-20261031-1555.zip`
بازگردانده شد. (پشتیبان بعدی هم چون بعد از خرابی گرفته شده بود، خراب بود.)

**پیشگیری:** تست `test_source_files_are_not_mojibake` اضافه شد که الگوهای
mojibake را در همه‌ی فایل‌های سورس تشخیص می‌دهد.

## ۱۴-۶. تغییر معماری ابزارهای LLM

به‌جای ادامه‌دادن به فایل ۵۰۰ خطی `llm_tools.py`، ابزارهای جدید در
`llm_tools_extra.py` قرار گرفتند و با Mixin ترکیب شدند:

```python
class LLMTools(ExtraToolsMixin):
    ...
    tools.extend(EXTRA_TOOL_SCHEMAS)
```

ابزارهای LLM: **۹ → ۱۷**

## ۱۴-۷. اعتبارسنجی

| بررسی | نتیجه |
|---|---|
| تست‌ها | **۸۴ پاس** (۲۱ تست جدید برای فیلتر و اکسل) |
| مسیرها | ۱۵۷ → **۱۵۸** (`/assistant/export/search`) |
| ابزارهای LLM | ۹ → **۱۷** |
| اکسل خروجی | ۳۰۱ ردیف، ۱۷ ستون، RTL، هدر فارسی |
| بدون لاگین | ۳۰۲ (ریدایرکت) |
| بدون نتیجه | 404 با کد `no_results` |
| استخراج فیلتر | پیمانکار، پروژه، ناحیه، وضعیت، بازه نسبی و شمسی — همه درست |

**نقطه بازگشت:** `_backup/SSPE-search-export-<timestamp>.zip`

---

# ۱۵. مرحله ۷ — سخت‌سازی امنیت و درست‌کردن داده‌های دستیار

## ۱۵-۱. مسئله

سه ایراد در بازبینی امنیتی تأیید شد:

| # | مشکل | شواهد |
|---|---|---|
| ۱ | رمزها با **SHA-256 بدون نمک** ذخیره می‌شدند | `database/users.py` — دو کاربر با رمز یکسان، هش یکسان |
| ۲ | **CSRF** روی اکثر POSTها وجود نداشت | ساخت دپارتمان با یک POST بدون توکن، پاسخ ۳۰۲ |
| ۳ | جدول‌های `assistant_logs` و `assistant_feedback` ساخته نمی‌شدند | `log_query` بی‌صدا شکست می‌خورد؛ آمار همیشه صفر؛ بازخورد «ثبت شد» بدون ذخیره |

## ۱۵-۲. تغییرات

| فایل | تغییر |
|---|---|
| `security/passwords.py` | **جدید** — هش `scrypt` + بررسی هش قدیمی + `needs_rehash` |
| `database/users.py` | ورود با بررسی رمز (به‌جای مقایسه در SQL) + **ارتقای خودکار هش** + یکسان‌سازی زمان پاسخ |
| `services/profile/profile_service.py` | حذف منطق تکراری هش؛ استفاده از ماژول مشترک |
| `app.py` | بررسی `Origin`/`Referer` برای متدهای ناامن + هدرهای امنیتی + هشدار SECRET_KEY |
| `config.py` | کوکی `HttpOnly`/`SameSite=Lax`/`Secure` اختیاری، عمر ۱۲ ساعته، DEBUG پیش‌فرض خاموش |
| `run.py` | پیش‌فرض `127.0.0.1` بدون debug؛ قابل تنظیم با `SSPE_HOST`/`SSPE_PORT` |
| `routes/auth/auth_routes.py` | `session.permanent = True` |
| `database/tables/assistant_logs.py` · `assistant_feedback.py` | **جدید** — DDL + ایندکس (تعداد جداول ۱۸ → ۲۰) |
| `routes/ai/assistant.py` | بازخورد دیگر دروغ نمی‌گوید؛ خطای لاگ ثبت می‌شود |
| `services/users/avatar_service.py` | OpenCV اختیاری شد؛ برش مرکزی با Pillow به‌عنوان جایگزین |
| `requirements.txt` · `pyproject.toml` | افزودن `Flask-WTF`، `WTForms`، `jdatetime`، `Pillow`؛ حذف وابستگی‌های بلااستفاده |
| `.env.example` · `README.md` | مستندسازی متغیرهای جدید و رفتار امنیتی |
| `tests/test_security.py` | **جدید** — ۱۵ تست |

## ۱۵-۳. مهاجرت رمز بدون قطعی

```
رمز قدیمی (SHA-256) → ورود موفق → بازنویسی با scrypt → ورودهای بعدی
```

رمزهای قدیمی همچنان پذیرفته می‌شوند؛ هیچ کاربری قفل نمی‌شود و نیازی به
اسکریپت مهاجرت جداگانه نیست.

## ۱۵-۴. اعتبارسنجی

| بررسی | نتیجه |
|---|---|
| تست‌ها | **۹۹ پاس** (۸۴ قبلی + ۱۵ جدید) |
| ورود با `admin/admin123` | ۳۰۲ → هش در دیتابیس به `scrypt:` ارتقا یافت |
| POST هم‌مبدأ | ۳۰۲ (پذیرفته) |
| POST با `Origin: https://evil.example` | **۴۰۳** |
| کوکی نشست | `HttpOnly; SameSite=Lax` + انقضای ۱۲ ساعته |
| جدول‌های دستیار | ساخته شدند؛ `stats` و `feedback` واقعی شدند |
| صفحات کلیدی | `/work-package/` `/work-package/new` `/work-package/intake` `/work-package/stages` `/search` `/projects` `/assistant` `/reports` `/profile` همه ۲۰۰ |

## ۱۵-۵. باقی‌مانده (مرحله بعد)

1. **توکن CSRF فرم‌های دستی**: بررسی Origin جلوی CSRF کلاسیک را می‌گیرد؛ توکن
   هم‌اکنون در **۴۰ قالب** تزریق می‌شود، ولی سخت‌گیری کامل روی همه فرم‌ها باقی است.
2. **XSS در خروجی LLM**: `formatBotText` پاسخ را خام در `innerHTML` می‌گذارد؛
   پاسخ handlerها escape می‌شود ولی خروجی مدل نه.
3. **صفحه‌بندی `/work-package/`**: دو بار خواندن کل رکوردها و آمار در پایتون.
4. **کنترل نسخه**: مخزن git ساخته شده (HEAD `67ad0a7`) اما تغییرات جاری commit نشده‌اند.
5. **رمز پیش‌فرض کاربران اکسل** (`123456`) باید به رمز موقت تصادفی تغییر کند.

---

# ۱۶. مرحله ۸ — لایه دوم CSRF، امن‌سازی خروجی AI و بازسازی صفحه اسناد

## ۱۶-۱. سه مسئله‌ای که در بازبینی تازه پیدا شد

| # | مسئله | شواهد |
|---|---|---|
| ۱ | قالب صفحه اسناد **صفر بایت** بود | `/documents/` با کد ۲۰۰ اما بدنه‌ی خالی؛ فایل در همه‌ی پشتیبان‌ها هم خالی بود |
| ۲ | فیلتر سال اسناد **هیچ نتیجه‌ای نداشت** | `get_jalali_year("2026/04/25")` عدد `2026` برمی‌گرداند؛ فیلتر سال ۱۴۰۵ بازه‌ی ۲۶۴۷ را می‌ساخت |
| ۳ | خروجی مدل خام در `innerHTML` | `formatBotText` هیچ پاک‌سازی‌ای نداشت |

## ۱۶-۲. تغییرات

| فایل | تغییر |
|---|---|
| `app.py` | فعال‌سازی `CSRFProtect` + هندلر `CSRFError` (JSON/HTML) + فیلتر `fa_digits` |
| `templates/*` | توکن CSRF در **۴۰ قالب** (فرم‌های دستی + WTForms) |
| `templates/base.html` | متا تگ توکن + پچ خودکار `fetch`/`XHR` برای هدر `X-CSRFToken` |
| `config.py` | `WTF_CSRF_TIME_LIMIT=None` (اعتبار تا پایان نشست) |
| `services/ai/sanitizer.py` | **جدید** — پاک‌سازی HTML با allowlist (تگ/صفت/`style`/`href`) |
| `services/ai/assistant_service.py` | خروجی LLM پیش از نمایش sanitize می‌شود |
| `helpers/date_helper.py` | اصلاح `get_jalali_year` برای ورودی میلادی |
| ~~`services/documents/document_service.py`~~ | **حذف شد** — جایگزین: `services/work_package/wp_package_service.py` |
| ~~`routes/documents/documents_routes.py`~~ | **حذف شد** — جایگزین: `routes/work_package/wp_routes.py` |
| ~~`templates/documents/index.html`~~ | **حذف شد** — جایگزین: `templates/work_package/list.html` |
| `routes/documents/archive_routes.py` | نگه داشته شد: فقط نمای سند بایگانی `/documents/view/<id>` برای لینک‌های جستجو/گزارش‌ها/اعلان‌ها |
| `static/css/pages/documents.css` | استایل صفحه‌بندی، لینک کارت و لینک جستجو |
| `tests/test_sanitizer.py` | **جدید** — تست sanitizer |

## ۱۶-۳. کارایی صفحه اسناد

| شاخص | قبل | بعد |
|---|---|---|
| پاسخ `/documents/` | ۳۷۰ms (بدنه خالی) | **۱۳۸ms سرد / ۵۵ms گرم** |
| بارگذاری رکورد | دو بار کل ۸٬۷۸۲ سند با ۵ join | یک کوئری `COUNT` + یک صفحه ۲۴ ردیفی |
| آمار | حلقه پایتون روی ۸٬۷۸۲ رکورد | سه کوئری `GROUP BY` |
| حجم پاسخ | ۰ KB | ۱۲۹ KB (۲۴ کارت) |

## ۱۶-۴. اعتبارسنجی

| بررسی | نتیجه |
|---|---|
| تست‌ها | **۱۳۶ پاس** (۹۹ مرحله قبل + ۳۷ جدید) |
| POST فرم بدون توکن | ۴۰۰ |
| POST فرم با توکن | ۳۰۲ |
| `POST /assistant/ask` بدون هدر | ۴۰۰ (`csrf_error`) |
| `POST /assistant/ask` با هدر | ۲۰۰ |
| فیلتر سال | ۱۴۰۵ → ۱٬۶۶۷ · ۱۴۰۴ → ۷٬۱۱۲ · ۱۴۰۳ → ۳ (جمع = ۸٬۷۸۲) |
| جمع آمار با جمع صفحات | برابر در هر سه سال |
| صفحه ۱ و ۲ | رکوردهای متفاوت، ۲۴ کارت در هر صفحه |
| صفحه خارج از بازه | به آخرین صفحه محدود می‌شود |

## ۱۶-۵. باقی‌مانده

1. **کنترل نسخه**: `git` روی این ماشین نصب نیست.
2. **رمز موقت تصادفی** برای کاربران ورودی اکسل (به‌جای `123456`).
3. **CSP**: با وجود پاک‌سازی، هدر `Content-Security-Policy` به‌دلیل اسکریپت‌های inline فعلاً قابل فعال‌سازی نیست.
4. **دو منبع حقیقت داده** (ستون متنی و FK پیمانکار/پروژه) و `PRAGMA foreign_keys=0`.
5. **حالت سراسری در حافظه** (محدودیت نرخ/تاریخچه) مانع اجرای چند worker است.

---

# ۱۷. مرحله ۹ — تقویم کاری و مهلت پاسخ بر اساس گروه سند

## ۱۷-۱. مسئله

`document_subgroups.days_review` («بازه بررسی») از قبل وجود داشت ولی هیچ‌جا در محاسبهٔ
مهلت استفاده نمی‌شد؛ مهلت‌ها دستی و تقویمی بودند و تعطیلات در آن‌ها لحاظ نمی‌شد.

## ۱۷-۲. آنچه اضافه شد

| فایل | تغییر |
|---|---|
| `database/tables/calendar_holidays.py` | **جدید** — تعطیلات با تاریخ میلادی، معادل شمسی و سال |
| `database/repositories/holidays.py` | **جدید** — CRUD تعطیلات (لایهٔ داده) |
| `database/repositories/document_groups.py` | **جدید** — خوانش مهلت گروه/زیرگروه برای SLA |
| `database/tables/document_groups.py` | ستون `days_review` + `migrate()` |
| `database/tables/document_packages.py` | ستون‌های `sla_days`, `sla_source`, `response_due_date` |
| `database/seeds/holidays.py` | **جدید** — ۱۰ تعطیل رسمی ثابت × ۳ سال (۳۰ رکورد) |
| `services/calendar/working_days.py` | **جدید** — روز کاری، جمع/تفریق، شمارش، وضعیت ماه |
| `services/calendar/holiday_service.py` | **جدید** — منطق تعطیلات روی repository |
| `services/work_package/wp_sla_service.py` | **جدید** — اولویت زیرگروه → گروه → پیش‌فرض + ذخیره روی سند (جایگزین `services/documents/sla.py`) |
| `forms/calendar/forms.py` | **جدید** — فرم WTForms با اعتبارسنجی تاریخ شمسی |
| `routes/calendar/` | **جدید** — صفحهٔ تقویم، افزودن/حذف تعطیلی |
| `templates/calendar/index.html` + `static/css/pages/calendar.css` | **جدید** — ماه شمسی، آمار، ماشین‌حساب، کلیک روی روز |
| `templates/components/sidebar.html` | آیتم «تقویم کاری» در منوی اصلی (فقط admin/manager) با حالت active |
| `tests/test_calendar.py` | **جدید** — ۳۳ تست |

قاعدهٔ محاسبه: **سررسید = تاریخ شروع + N روز کاری**؛ پنجشنبه و جمعه (قابل تغییر با
`SSPE_WEEKEND_DAYS`)، تعطیلات رسمی و تعطیلات سازمانی کسر می‌شوند. مهلت مؤثر:
`زیرگروه.days_review` → `گروه.days_review` → `SSPE_DEFAULT_SLA_DAYS` (۷).

نمایش تقویم بر اساس **روز شمسی** است (قبلاً اشتباهاً شمارهٔ روز میلادی نمایش داده می‌شد) و با
کلیک روی هر روز، وضعیت تعطیل/غیرتعطیل آن تغییر می‌کند (POST به `/calendar/toggle`).

## ۱۷-۳. اعتبارسنجی

| بررسی | نتیجه |
|---|---|
| تست‌ها | **۳۱ تست تقویم** (از ۳۵۸ تست کل، همه سبز) |
| تعطیلات seed‌شده | ۳۰ رکورد (۱۴۰۴، ۱۴۰۵، ۱۴۰۶) |
| صفحهٔ `/calendar` | ۲۰۰؛ فروردین ۱۴۰۵: ۳۱ روز شمسی ۱ تا ۳۱، ۶ تعطیل، ۷ آخر هفته |
| کلیک روی روز | ۳۱ فرم toggle؛ تعطیل→غیرتعطیل و برعکس با ریدایرکت به همان ماه |
| ماشین‌حساب واقعی | زیرگروه «لایحه ضرر و زیان» با ۲۰ روز کاری از ۱۴۰۵/۰۱/۰۱ → سررسید **۱۴۰۵/۰۲/۰۲** |
| منبع مهلت | «زیرگروه سند» به‌درستی نمایش داده شد |
| افزودن تعطیلی با CSRF | ۳۰۲ و در فهرست سال ظاهر شد |
| جدول‌ها / مسیرها | ۳۵ جدول، ۱۸ Blueprint، ۱۹۵ مسیر |

## ۱۷-۴. باقی‌مانده

- تعطیلات قمری هر سال دستی ثبت شود (یا ورودی گروهی در فاز بعد).
- ستون `days_review` گروه هنوز فرم ویرایش ندارد؛ مقدارش فعلاً از seed/دیتابیس تنظیم می‌شود.

---

# ۱۸. زیرسیستم پکیج سند (دامنهٔ اصلی پس از حذف `documents`)

جدول قدیمی `documents` و همهٔ ماهیت‌های وابسته به یادداشت حذف شدند. اکنون **کل چرخهٔ عمر سند**
روی `document_packages` و ۱۴ جدول ماهواره‌ای آن اجرا می‌شود.

## ۱۸-۱. جدول‌های دامنه

| جدول | نقش |
|---|---|
| `document_packages` | موجودیت اصلی سند (۸۲ ستون) |
| `document_package_assignments` | ارجاع‌ها (کارتابل، وضعیت، مهلت پاسخ) |
| `document_package_events` | رخدادنگار (Audit Trail) |
| `document_package_alarms` | هشدارهای مهلت (نزدیک/دیرکرد/بحرانی) |
| `document_package_references` | زنجیرهٔ اسناد مرتبط |
| `document_package_wp_links` | پیوندهای پکیج |
| `document_package_attachments` | پیوست‌ها |
| `document_package_counters` | شمارندهٔ شماره سند |
| `document_package_steps` | گام‌های چرخهٔ عمر |
| `document_package_deficiencies` | نواقص سند |
| `document_package_deficiency_items` | ردیف‌های هر نقص |
| `document_package_scans` | تصاویر اسکن‌شده |

## ۱۸-۲. سرویس‌های `services/work_package/` (۱۶ فایل)

| سرویس | مسئولیت |
|---|---|
| `wp_service.py` | چرخهٔ عمر: create / update / close / archive / reopen، `STAGE_META` |
| `wp_sla_service.py` | محاسبهٔ مهلت پاسخ بر پایهٔ روز کاری |
| `wp_assignment_service.py` | ارجاع، کارتابل، رسید خواندن، پذیرش/انجام/برگشت |
| `wp_step_service.py` | گام‌های چرخهٔ عمر |
| `wp_alarm_service.py` | تولید و پاک‌سازی هشدارها |
| `wp_event_service.py` | ثبت رخداد + `EventType` (۲۲ نوع) |
| `wp_deficiency_service.py` | نواقص و ردیف‌های آن |
| `wp_attachment_service.py` | آپلود/حذف پیوست |
| `wp_list_service.py` | فهرست، فیلتر و صفحه‌بندی |
| `wp_excel_service.py` | خروجی Excel |
| `wp_bulk_service.py` | عملیات گروهی |
| `wp_access_service.py` | قواعد دسترسی (بر پایهٔ `wp.view.all` و نقش) |
| `__init__.py` | صادرات |

## ۱۸-۳. کنترلرها و قالب‌ها

```
routes/work_package/  wp_routes.py · wp_alarm_routes.py · wp_api_routes.py
                      wp_attachment_routes.py · wp_step_routes.py     → /work-package
routes/inbox/         inbox_routes.py                                 → /inbox
templates/work_package/  list · view · new · alarms · print_label · print_list · bulk_result
templates/inbox/inbox.html
forms/documents/      package_form.py · forms.py
```

## ۱۸-۴. حذف زیرسیستم یادداشت

| مورد حذف‌شده | توضیح |
|---|---|
| جدول‌های `document_notes`، `note_events`، `workflow_steps` | اجرای `database/migrations/drop_note_tables.py` — ۳۳ رکورد |
| `services/workflow/note_service.py` | ۱۰۲۲ خط |
| `routes/workflow/note_routes.py` | ۵۸۹ خط + Blueprint `workflow_bp` |
| `database/repositories/workflow.py` | CRUD یادداشت |
| `helpers/workflow/`، `templates/workflow/`، `forms/workflow/` | پوشه‌های کامل |
| `static/css/pages/workflow/` | ۵ فایل |
| ستون `note_id` از `notifications` | بازسازی جدول با `PRAGMA foreign_keys = OFF` |
| صفحه‌های `workflow_inbox`، `my_notes` | از `security/pages.py` (۳۹ → ۳۶ صفحه) |

بازمانده‌ها:
- `routes/workflow/` فقط `notification_routes.py` را نگه داشت (پیشوند `/notifications`).
- `services/workflow/` فقط `notification_service.py` را نگه داشت.
- «کارتابل من» از `/workflow/inbox` به `/inbox/` منتقل شد.
- ۱۴۷ اعلان مربوط به یادداشت حذف شد؛ ۶ اعلان دامنه‌ای باقی است.

## ۱۸-۵. اعتبارسنجی نهایی

| بررسی | نتیجه |
|---|---|
| تست‌ها | **۳۵۸ پاس** (`test_ai` ۴۸، `test_ai_filters` ۱۹، `test_architecture` ۹، `test_calendar` ۳۱، `test_page_registry` ۱۱، `test_sanitizer` ۱۲، `test_security` ۲۰، `test_smoke` ۱۰، `test_wp_view` ۱۹۰، `test_departments` ۸) |
| یکپارچگی دیتابیس | `PRAGMA integrity_check` = `ok`، `foreign_key_check` بدون خطا |
| جدول‌های باقی‌مانده | ۳۲ |
| Blueprintها / مسیرها | ۱۸ / ۱۹۵ |
| صفحه‌ها | ۳۷ |
| گزارش‌های تغذیه‌شده از `document_packages` | ۴ دسته (پکیج، سازمانی، طرفین قرارداد، کارشناسان) |
| دستیار هوش مصنوعی | ۴۶ intent، ۱۷ ابزار LLM برای ادمین و ۱۶ برای غیرادمین |
