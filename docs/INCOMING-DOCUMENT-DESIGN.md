# سند طراحی «پکیج سند ورودی» (Work Package) — نسخهٔ ۶

> **سند فنی زنده و جامع**
> مرجع کامل معماری، پیاده‌سازی و وضعیت پروژهٔ «پکیج سند ورودی»: ثبت، شماره‌گذاری `DFC-YYYY-NNNN`،
> ارجاع به سرپرست/کارشناس، تکمیل مدارک، بستهٔ نامه‌ها و رفرنس‌ها، کارتابل، هشدارها و پیش‌نمایش فایل.
>
> **وضعیت: پیاده‌سازی‌شده و سبز.** ساختار زنده روی `document_packages` (+۱۴ جدول ماهواره‌ای، شامل
> ۱۲ جدول `document_package_*` و ۲ جدول `work_package_stage*`) اجرا می‌شود؛
> جدول قدیمی `documents` و زیرسیستم یادداشت حذف شده‌اند. کل دیتابیس زنده ۳۵ جدول دارد.
>
> **آخرین به‌روزرسانی:** ۱۴۰۵/۰۹/۰۹ — گردش کار پویا (۱۳ مرحله در دیتابیس)، مکاتبات موضوع، تشخیص موضوع سند و ارجاعات با تأخیر روز کاری.
> همهٔ اعداد، مسیرها و شکل جداول در این نسخه **با اندازه‌گیری زنده** (کد و دیتابیس) تطبیق داده شده‌اند.

> این سند جای دو فایل قبلی `INCOMING-DOCUMENT-DESIGN.md` و `INCOMING-DOCUMENT-DESIGN2.md` را گرفته است.
> برای نقشهٔ کامل ساختار پروژه (فایل‌ها، پوشه‌ها، فهرست تست‌ها) به `structure-report.md` مراجعه کنید؛
> برای اصول عمومی معماری و لایه‌بندی کل برنامه به `docs/DESIGN.md` مراجعه کنید.

---

## 📌 فهرست مطالب

| # | بخش |
|---|---|
| ۱ | قاعدهٔ طلایی تاریخ‌ها |
| ۲ | تصمیم اصلی: «سند» همان «پکیج» است |
| ۳ | فاز ۱ — جداول دیتابیس |
| ۴ | فاز ۲ — سرویس‌ها |
| ۵ | فاز ۳ — روت‌ها و فرم ثبت |
| ۶ | فاز ۴ — صفحهٔ پکیج |
| ۷ | فاز ۵ — کارتابل |
| ۸ | فاز ۶ — گزارش‌ها |
| ۹ | گردش کار پویا (Stage Machine) |
| ۱۰ | منطق تخصیص کدها |
| ۱۱ | منطق رفرنس‌های چندگانه |
| ۱۲ | منطق SLA و تقویم کاری |
| ۱۳ | هشدارها و تشدید |
| ۱۴ | پیش‌نمایش فایل |
| ۱۵ | یکپارچگی با بخش‌های موجود |
| ۱۶ | دسترسی و مجوزها |
| ۱۷ | وضعیت پیاده‌سازی و آزمون پذیرش |
| ۱۸ | نکات مهم و درس‌های آموخته |
| ۲۶ | مکاتبات موضوع (Correspondence) |
| ۲۷ | تشخیص موضوع سند (Intake) |
| ۱۹ | لاگ پیاده‌سازی (قدم ۱ تا ۱۷) |
| ۲۰ | اصلاحات اخیر |
| ۲۱ | ایده‌ها و قابلیت‌های تکمیلی |
| ۲۲ | فازبندی تحویل |
| ۲۳ | تصمیم‌های باز |
| ۲۴ | قدم‌های باقی‌مانده |
| ۲۵ | دستورات مفید |

---

## ۱. قاعدهٔ طلایی تاریخ‌ها

> **در دیتابیس:** همهٔ تاریخ‌ها **میلادی** به فرمت `YYYY/MM/DD` ذخیره می‌شوند.
> **در فرم‌های ورودی (UI):** کاربر تاریخ را **شمسی** وارد می‌کند (`1405/01/01`).
> **تبدیل قبل از ذخیره:** با `DateHelper.convert_to_gregorian()`.
> **در نمایش:** با `DateHelper.format_jalali()` به شمسی تبدیل می‌شود.
> **در JSON/API:** تاریخ‌ها به شمسی برگردانده می‌شوند.
> **در قالب‌ها:** از فیلترهای `jalali_date` و `jalali_datetime` استفاده می‌شود.

تبدیل در `helpers/date_helper.py` متمرکز است. هیچ ماژولی نباید خودش تبدیل انجام دهد.

**ستون‌های تاریخ در `document_packages`:**

```
date_letter, date_received, sender_ref_date,
date_sent_to_management, date_returned_from_management, management_date_on_letter,
sla_start_date, response_due_date, response_letter_date, date_sent_response,
supervisor_approved_at, management_approved_at,
closed_at, archived_at, registered_at, created_at, updated_at,
date_referral, deadline
```

**در جدول‌های ماهواره‌ای:** `due_date`, `request_date`, `fulfilled_at`, `read_at`, `accepted_at`,
`completed_at`, `returned_at`, `cancelled_at`, `received_at`, `linked_at`, `sent_at`, `acked_at`.

---

## ۲. تصمیم اصلی: «سند» همان «پکیج» است

**جدول `document_packages` جایگزین کامل `documents` شد.**

| گزینه | نتیجه |
|---|---|
| ساخت جدول جدید در کنار جدول موجود | جستجوی پیشرفته، ابزارهای AI، گزارش‌ها و اکسل همه به یک جدول وابسته‌اند → دو منبع حقیقت و دوباره‌کاری |
| **افزودن ستون به `document_packages` + جدول‌های ماهواره‌ای** | جستجو/AI/گزارش‌ها بدون تغییر کار می‌کنند و همه‌چیز در یک دامنهٔ شناسه می‌ماند |

هر «موضوع» یک ردیف در `document_packages` است و نامه‌ها، ارجاع‌ها، درخواست تکمیل مدارک،
پیوست‌ها و رویدادها به آن آویزان می‌شوند. این دقیقاً همان «پکیج پیرامون موضوع» است.

دلایل انتخاب جدول مستقل:

- پکیج سند دو کد اختصاصی دارد: `DFC-YYYY-NNNN` و `WP-YYYY-NNNN`.
- منطق گردش، SLA و آرشیو کاملاً مستقل است.
- جداسازی ۸۱ ستون از جدول قدیمی، بدون بار میراث.

> این تصمیم در نهایت به **حذف کامل `documents`** انجامید: امروز تنها یک دامنهٔ شناسه وجود دارد
> و همهٔ گزارش‌ها، جستجو، اکسل و ابزارهای AI از `document_packages` تغذیه می‌شوند.

---

## ۳. فاز ۱ — جداول دیتابیس (✅ انجام شد)

**آمار زنده:** ۳۵ جدول در کل دیتابیس؛ ۱۲ جدول ماهواره‌ای با پیشوند `document_package_` و ۲ جدول `work_package_stage*`.

### ۳-۱. `document_packages` — جدول اصلی (۸۱ ستون)

#### شناسه‌ها و کدها

| ستون | نوع | توضیح |
|---|---|---|
| `id` | INTEGER PK | |
| `dfc_code` | TEXT UNIQUE | `DFC-1405-0001` — کد رسمی سند |
| `work_package_code` | TEXT | `WP-1405-0001` — کد پکیج کاری (WP اصلی) |
| `package_year` | INTEGER | سال شمسی |
| `dfc_sequence` | INTEGER | شمارهٔ ترتیبی |

#### اطلاعات سند

| ستون | توضیح |
|---|---|
| `subject` | موضوع نامه (اجباری) |
| `description` | توضیحات |
| `date_letter` | تاریخ نامه (میلادی) |
| `date_received` | تاریخ دریافت (میلادی) |
| `sender_ref_no` | شمارهٔ نامهٔ فرستنده |
| `sender_ref_date` | تاریخ نامهٔ فرستنده (میلادی) |
| `contract_number` | شمارهٔ قرارداد (کلید تشخیص WP) |
| `sender_name` | نام فرستنده |
| `sender_type` | `contractor` / `client` / `internal` / `other` |
| `source_type` | منبع |
| `direction` | `incoming` / `outgoing` / `internal` |
| `contractor_id` | FK → `contractors` |
| `project_id` | FK → `projects` |
| `automation_number` | شمارهٔ اتوماسیون |

#### ارسال به مدیریت

| ستون | توضیح |
|---|---|
| `date_sent_to_management` | تاریخ ارسال به مدیریت |
| `date_returned_from_management` | تاریخ بازگشت از دفتر مدیریت |
| `management_date_on_letter` | تاریخ درج‌شده روی سند |
| `management_instruction` | متن دستور مدیریت |
| `management_action` | `route_to_supervisor` / `archive` / `informational` / `urgent_action` |

#### دستور مدیریت و ارجاع

| ستون | توضیح |
|---|---|
| `group_id` | FK → `document_groups` |
| `subgroup_id` | FK → `document_subgroups` |
| `priority` | `low` / `normal` / `high` / `urgent` |
| `confidentiality` | `internal` / `confidential` |
| `supervisor_ids` | JSON — سرپرست‌های انتخابی |
| `direct_expert_ids` | JSON — کارشناسان مستقیم |
| `area_id`, `department_id`, `status_id` | FKهای سازمانی |
| `colleague`, `responsible_party` | همکار / طرف مسئول |

#### گردش کار

| ستون | توضیح |
|---|---|
| `stage` | مرحلهٔ چرخهٔ عمر (۱۱ مقدار — بخش ۹) |
| `current_supervisor_id` | سرپرست مسئول |
| `current_expert_id` | کارشناس متولی |

#### SLA

| ستون | توضیح |
|---|---|
| `sla_days` | مهلت مؤثر (روز کاری) |
| `sla_source` | `subgroup` / `group` / `default` |
| `sla_start_date` | مبدأ محاسبه |
| `sla_effective_days` | مهلت اعمال‌شده پس از بازمحاسبه |
| `response_due_date` | سررسید محاسبه‌شده (میلادی) |
| `is_overdue`, `overdue_days` | پرچم و شمار روزهای دیرکرد |
| `deadline`, `date_referral` | مهلت کل سند / تاریخ ارجاع |
| `final_delay` | تأخیر نهایی |

#### رفرنس

| ستون | توضیح |
|---|---|
| `reference_no` | رفرنس اصلی (اولین رفرنس) |
| `response_to_id` | FK → پاسخ به کدام سند |
| `parent_package_id` | FK → والد ریشه |
| `work_package_subject` | موضوع اصلی پکیج |

#### نتیجهٔ نهایی

| ستون | توضیح |
|---|---|
| `final_response`, `final_result`, `final_result_notes` | پاسخ و نتیجه |
| `response_letter_number`, `response_letter_date`, `date_sent_response` | نامهٔ پاسخ |
| `final_letter_number`, `contractor_letter_number` | شماره‌های نامه |
| `response_status_text`, `request_complete_docs`, `complete_docs_by_contractor` | وضعیت تکمیل مدارک |

#### تأییدات

| ستون | توضیح |
|---|---|
| `supervisor_approved_by`, `supervisor_approved_at` | تأیید سرپرست |
| `management_approved_by`, `management_approved_at` | تأیید مدیریت |

#### متادیتا و آرشیو

| ستون | توضیح |
|---|---|
| `registered_by`, `registered_at` | ثبت‌کننده |
| `closed_by`, `closed_at` | بستن |
| `archived_by`, `archived_at`, `archive_reason` | آرشیو |
| `reopen_count`, `created_at`, `updated_at` | بازگشایی و زمان‌ها |
| `tags`, `notes` | برچسب و یادداشت آزاد |
| `legacy_id`, `legacy_package_code` | کلیدهای مهاجرت |

---

### ۳-۲. `document_package_counters` — شمارندهٔ اتمیک

| ستون | توضیح |
|---|---|
| `kind` | `dfc` یا `wp` |
| `year` | سال شمسی |
| `last_value` | آخرین شماره |

PK مرکب: (`kind`, `year`).

---

### ۳-۳. `document_package_assignments` — ارجاع‌ها (۲۴ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `parent_id` | |
| `from_user_id`, `to_user_id`, `to_department_id` | |
| `assignee_role` | `supervisor` / `expert` / `collaborator` / `manager` |
| `action` | `route` / `refer` / `return` / `forward` / `cc` |
| `instruction` | دستور |
| `is_primary` | 0/1 — متولی اصلی |
| `priority`, `due_date`, `due_days` | |
| `status` | `pending` / `accepted` / `in_progress` / `done` / `returned` / `cancelled` |
| `read_at`, `accepted_at`, `completed_at` | |
| `returned_at`, `cancelled_at`, `cancel_reason` | |
| `is_overdue`, `overdue_days`, `created_at`, `updated_at` | |

---

### ۳-۴. `document_package_events` — رخدادنگار (۸ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `actor_id` | |
| `event_type` | ۲۲ مقدار — بخش ۹-۳ |
| `summary`, `payload` | خلاصهٔ فارسی + دادهٔ ساختاریافته |
| `assignment_id`, `created_at` | |

**فقط append-only — UPDATE/DELETE ممنوع.**

---

### ۳-۵. `document_package_deficiencies` — نواقص و تکمیل مدارک (۱۴ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `assignment_id` | |
| `mode` | `verbal` / `written` / `email` / `phone` |
| `reference_no`, `request_date`, `due_date` | |
| `items` (JSON), `status`, `requested_by` | |
| `fulfilled_at`, `notes`, `created_at`, `updated_at` | |

### ۳-۶. `document_package_deficiency_items` — ردیف‌های چک‌لیست (۷ ستون)

| ستون | توضیح |
|---|---|
| `id`, `request_id`, `title` | |
| `is_received`, `received_at`, `note`, `sort_order` | |

---

### ۳-۷. `document_package_attachments` — پیوست‌ها (۱۳ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `parent_attachment_id` | |
| `original_name`, `stored_name`, `mime`, `size`, `sha256` | |
| `kind` | `scan` / `letter` / `attachment` / `evidence` / `response` / `other` |
| `description`, `previewable`, `uploaded_by`, `created_at` | |

**مسیر ذخیره:** `instance/uploads/packages/<dfc_code>/<uuid>.<ext>`
(نام فیزیکی UUID است؛ نام اصلی در دیتابیس می‌ماند.)

> ⚠️ این جدول **ستون `file_path` ندارد** — مسیر از `dfc_code` + `stored_name` ساخته می‌شود
> (`wp_attachment_service.absolute_path`).

---

### ۳-۸. `document_package_wp_links` — اتصال چندگانه به WP (۶ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `work_package_code` | |
| `is_primary` | 0/1 |
| `linked_by`, `linked_at` | |

---

### ۳-۹. `document_package_references` — رفرنس‌های چندگانه (۶ ستون)

| ستون | توضیح |
|---|---|
| `id` | — |
| `package_id` | FK → `document_packages.id` |
| `reference_no` | شمارهٔ رفرنس |
| `description` | توضیح |
| `created_by` | ثبت‌کننده |
| `created_at` | — |

**کاربرد:** یک سند می‌تواند چند رفرنس داشته باشد (عطف به، پیرو، در پاسخ به…).

> این جدول در نسخه‌های قدیمی این سند با ۱۷ ستون و کلید `document_id` توصیف شده بود؛
> **شکل زندهٔ آن ۶ ستون بالا است** و کلید خارجی‌اش `package_id` است.

---

### ۳-۱۰. `document_package_steps` — گام‌های چرخهٔ عمر (۱۰ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `step_number`, `step_title`, `step_status` | |
| `started_at`, `completed_at`, `completed_by`, `notes`, `created_at` | |

---

### ۳-۱۱. `document_package_scans` — تصاویر اسکن‌شده (۱۰ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `dfc_folder` | |
| `original_name`, `stored_name`, `file_path`, `size`, `mime` | |
| `uploaded_by`, `created_at` | |

---

### ۳-۱۲. `document_package_alarms` — هشدارها (۱۵ ستون)

| ستون | توضیح |
|---|---|
| `id`, `package_id`, `assignment_id` | |
| `alarm_type` | `assignment_due` / `assignment_overdue` / `document_overdue` / `no_action` |
| `level` | `info` / `warning` / `critical` |
| `due_at`, `target_user_id`, `status` | |
| `dedupe_key` | UNIQUE — جلوگیری از اسپم |
| `title`, `message`, `payload` | |
| `created_at`, `sent_at`, `acked_at` | |

---

## ۴. فاز ۲ — سرویس‌ها (✅ انجام شد)

### ساختار

```
services/work_package/
├── __init__.py
├── wp_event_service.py          ← رویدادها (EventType: ۲۲ نوع)
├── wp_service.py                ← ثبت + تخصیص + تغییر مرحله + رفرنس‌ها
├── wp_sla_service.py            ← SLA بر پایهٔ روز کاری
├── wp_assignment_service.py     ← ارجاع و کارتابل
├── wp_step_service.py           ← گام‌های چرخهٔ عمر
├── wp_attachment_service.py     ← آپلود و پیوست
├── wp_preview_service.py        ← تبدیل و پیش‌نمایش فایل
├── wp_deficiency_service.py     ← نواقص
├── wp_alarm_service.py          ← هشدارها
├── wp_list_service.py           ← فهرست و فیلتر و صفحه‌بندی
├── wp_excel_service.py          ← خروجی Excel
├── wp_bulk_service.py           ← عملیات گروهی
└── wp_access_service.py         ← قواعد دسترسی

services/reports/
├── package_report_service.py         ← گزارش‌های پکیج (get_report_data × ۵)
└── organizational_report_service.py  ← گزارش‌های سازمانی
```

### توابع کلیدی `wp_service.py` — ۲۰ تابع

| تابع | نقش |
|---|---|
| `stage_label` / `stage_meta` | برچسب و متادیتای مرحله |
| `_allocate_counter` | تخصیص اتمیک شمارندهٔ DFC / WP |
| `find_work_package` | تشخیص WP موجود از رفرنس/قرارداد |
| `register_package` | ثبت سند (با `references` و `all_refs`) |
| `change_stage` | تغییر مرحله با اعتبارسنجی انتقال |
| `close_package` / `reopen_package` / `archive_package` | بستن، بازگشایی، آرشیو |
| `get_package` | خواندن یک سند |
| `list_work_package_siblings` | همهٔ اسناد یک WP |
| `link_package_to_wps` / `get_package_wps` | اتصال چندگانه به WP |
| `suggest_wps_for_reference` / `_format_suggestion_rows` | پیشنهاد WP با منطق چندرفرنسی |
| `find_wps_by_references` | جستجو با مجموعهٔ رفرنس‌ها |
| `find_contractor_and_project_by_contract_number` | تشخیص پیمانکار/پروژه |
| `add_package_references` / `get_package_references` | ثبت و خواندن رفرنس‌ها |
| `get_document_chain` | زنجیرهٔ اسناد مرتبط |

---

## ۵. فاز ۳ — روت‌ها و فرم ثبت (✅ انجام شد)

### ساختار

```
routes/work_package/
├── __init__.py                 ← work_package_bp  (url_prefix="/work-package")
├── wp_routes.py                ← نمایش، ثبت، چاپ، ارجاع، مرحله، آرشیو
├── wp_step_routes.py           ← گام‌های چرخهٔ عمر
├── wp_api_routes.py            ← APIهای JSON (search، suggest-wps، preview-sla، …)
├── wp_alarm_routes.py          ← هشدارها
└── wp_attachment_routes.py     ← آپلود/preview/pdf-data/download/delete
```

> **۵۴ مسیر** زیر `/work-package` ثبت شده است (پیشوند مفرد است، نه `work-packages`).
> مجموع مسیرهای برنامه: **۱۹۵** در **۱۸** Blueprint.

### فهرست کامل ۵۴ مسیر

| مسیر | متد | نقطهٔ پایانی |
|---|---|---|
| `/work-package/` | GET | `work_package.list_packages` |
| `/work-package/new` | GET, POST | `work_package.new_package` |
| `/work-package/<int:package_id>` | GET | `work_package.view` |
| `/work-package/print` | GET | `work_package.print_list` |
| `/work-package/<int:package_id>/print-label` | GET | `work_package.print_label` |
| `/work-package/search` | POST | `work_package.search_packages` |
| `/work-package/search-users` | POST | `work_package.search_users_api` |
| `/work-package/suggest-wps` | POST | `work_package.suggest_wps_api` |
| `/work-package/lookup-contract` | POST | `work_package.lookup_contract_api` |
| `/work-package/preview-sla` | POST | `work_package.preview_sla_api` |
| `/work-package/export/excel` | GET | `work_package.export_excel` |
| `/work-package/bulk-action` | POST | `work_package.bulk_action` |
| `/work-package/<int:package_id>/route` | POST | `work_package.route_api` |
| `/work-package/<int:package_id>/change-stage` | POST | `work_package.change_stage_api` |
| `/work-package/<int:package_id>/return-from-management` | POST | `work_package.return_from_management_api` |
| `/work-package/<int:package_id>/close` | POST | `work_package.close_package_api` |
| `/work-package/<int:package_id>/reopen` | POST | `work_package.reopen_package_api` |
| `/work-package/<int:package_id>/archive` | POST | `work_package.archive_package_api` |
| `/work-package/<int:package_id>/recalc-sla` | POST | `work_package.recalc_sla_api` |
| `/work-package/<int:package_id>/deficiencies` | POST | `work_package.create_deficiency_api` |
| `/work-package/deficiency/items/<int:item_id>/toggle` | POST | `work_package.toggle_deficiency_item` |
| `/work-package/<int:package_id>/link-wps` | POST | `work_package.link_wps_api` |
| `/work-package/<int:package_id>/wps.json` | GET | `work_package.get_wps_api` |
| `/work-package/<int:package_id>/attachments.json` | GET | `work_package.list_attachments_json` |
| `/work-package/<int:package_id>/attachments/upload` | POST | `work_package.upload_attachment` |
| `/work-package/attachments/<int:attachment_id>/preview` | GET | `work_package.preview_attachment` |
| `/work-package/attachments/<int:attachment_id>/pdf-data.json` | GET | `work_package.attachment_pdf_data` |
| `/work-package/attachments/<int:attachment_id>/download` | GET | `work_package.download_attachment` |
| `/work-package/attachments/<int:attachment_id>/delete` | POST | `work_package.delete_attachment` |
| `/work-package/assignments/<int:aid>/read` | POST | `work_package.assignment_read` |
| `/work-package/assignments/<int:aid>/accept` | POST | `work_package.assignment_accept` |
| `/work-package/assignments/<int:aid>/start` | POST | `work_package.assignment_start` |
| `/work-package/assignments/<int:aid>/complete` | POST | `work_package.assignment_complete` |
| `/work-package/assignments/<int:aid>/return` | POST | `work_package.assignment_return` |
| `/work-package/assignments/<int:aid>/cancel` | POST | `work_package.assignment_cancel` |
| `/work-package/alarms` | GET | `work_package.alarms` |
| `/work-package/alarms/count` | GET | `work_package.alarms_count` |
| `/work-package/alarms/<int:alarm_id>/ack` | POST | `work_package.ack_alarm` |
| `/work-package/alarms/ack-all` | POST | `work_package.ack_all_alarms` |
| `/work-package/<int:package_id>/correspondence.json` | GET | `work_package.correspondence_json` |
| `/work-package/<int:package_id>/correspondence/add` | POST | `work_package.add_correspondence` |
| `/work-package/correspondence/<int:cor_id>/update` | POST | `work_package.update_correspondence` |
| `/work-package/correspondence/<int:cor_id>/answer` | POST | `work_package.answer_correspondence` |
| `/work-package/correspondence/<int:cor_id>/delete` | POST | `work_package.delete_correspondence` |
| `/work-package/intake` | GET | `work_package.intake` |
| `/work-package/intake/detect` | POST | `work_package.intake_detect` |
| `/work-package/intake/attach` | POST | `work_package.intake_attach` |
| `/work-package/stages` | GET | `work_package.stage_manager` |
| `/work-package/stages/save` | POST | `work_package.stage_save` |
| `/work-package/stages/preview-code` | POST | `work_package.stage_preview_code` |
| `/work-package/stages/<int:stage_id>/delete` | POST | `work_package.stage_delete` |
| `/work-package/stages/<int:stage_id>/toggle` | POST | `work_package.stage_toggle` |
| `/work-package/stages/reorder` | POST | `work_package.stage_reorder` |
| `/work-package/stages/transitions` | POST | `work_package.stage_transitions` |

### فرم ثبت (`templates/work_package/new.html`)

فرم تک‌مرحله‌ای با بخش‌بندی بصری:

- **چند رفرنس** با `name="references[]"`.
- **دکمهٔ «جستجوی رفرنس»** (به‌جای جستجوی خودکار هنگام تایپ).
- **دکمه‌های «انتخاب همه» / «لغو انتخاب همه»**.
- **شمارندهٔ «X مورد انتخاب شده»**.
- **نمایش رفرنس‌های منطبق** زیر کد DFC در هر کارت WP.
- **پر شدن خودکار پیمانکار/پروژه** از شمارهٔ قرارداد (با `TRIM` و `setTimeout` 800ms).
- **استایل مدرن** با گرادیانت و ریسپانسیو (حداکثر عرض ۱۴۰۰px).

---

## ۶. فاز ۴ — صفحهٔ پکیج (✅ انجام شد)

### `templates/work_package/view.html`

- **نوار پیشرفت مرحله‌ای** (ثبت اولیه → آپلود → ارسال به مدیریت → بازگشت → ارجاع)
- **۹ تب:**

| # | تب | شناسه | محتوا |
|---:|---|---|---|
| ۱ | خلاصه | `tab-summary` | اطلاعات + SLA + مدیریت + نتیجهٔ نهایی |
| ۲ | ارجاع‌ها | `tab-assignments` | فرم ارجاع + درخت |
| ۳ | رفرنس‌ها | `tab-references` | همهٔ رفرنس‌ها از `document_package_references` |
| ۴ | زنجیرهٔ سند | `tab-chain` | اسناد والد/فرزند |
| ۵ | نواقص | `tab-deficiencies` | درخواست + چک‌لیست |
| ۶ | پیوست‌ها | `tab-attachments` | آپلود + لیست + پیش‌نمایش |
| ۷ | اسناد مرتبط | `tab-siblings` | همهٔ اسناد یک WP |
| ۸ | هشدارها | `tab-alarms` | هشدارهای همین سند |
| ۹ | تایم‌لاین | `tab-timeline` | `document_package_events` |

- **مودال بازگشت از مدیریت** (کامل): تاریخ بازگشت، تاریخ درج‌شده روی سند، دستور مدیریت،
  نوع اقدام (ارجاع / بایگانی / جهت اطلاع / اقدام فوری)، گروه + زیرگروه با پیش‌نمایش زندهٔ SLA،
  و **انتخاب‌گر پیشرفتهٔ سرپرستان** (با جستجو و chips). اگر `archive` → مستقیم آرشیو؛
  اگر `route_to_supervisor` → ارجاع + تغییر مرحله.
- **مودال ویرایش WPها** (اتصال چندگانه).
- **مودال پیش‌نمایش فایل** — بخش ۱۴.

> ⚠️ **درس آموخته:** در تب‌های Jinja همیشه از `req['items']` استفاده کنید، نه `req.items`.
> برای `sqlite3.Row` نام `.items` با متد دیکشنری تداخل می‌کند و صفحه با ۵۰۰ می‌افتد.
> این باگ در مرحلهٔ `awaiting_contractor` رخ داد و رفع شد.

---

## ۷. فاز ۵ — کارتابل (✅ انجام شد)

### `routes/inbox/inbox_routes.py`

- `get_inbox_merged` — ترکیب ارجاع‌های پکیج جدید + ارجاع‌های قدیمی.
- ۵ تب: اقدام من، خوانده‌نشده، دیرکرد، در انتظار دیگران، انجام‌شده.
- تفکیک بصری با برچسب «پکیج» (سبز) و «قدیمی» (خاکستری).

### کوئری هر تب

| تب | کوئری |
|---|---|
| اقدام من | `assignments.to_user_id = me AND status IN ('pending','accepted','in_progress')` |
| خوانده‌نشده | همان + `read_at IS NULL` |
| دیرکرد | همان + `due_date < today` |
| در انتظار دیگران | `assignments.from_user_id = me AND status NOT IN ('done','cancelled')` |
| انجام‌شده | `status = 'done'` در ۳۰ روز گذشته |

هر ردیف: کد پکیج، موضوع، منبع (کارفرما/پیمانکار/داخلی)، اولویت، از چه کسی، مهلت، وضعیت،
نقطهٔ خوانده‌نشده و دکمه‌های سریع (خواندم / پذیرش / شروع / انجام شد).

### `templates/inbox/inbox.html`

- نمایش با badge نوع، اولویت‌بندی خودکار، دکمه‌های اقدام inline.
- شمارندهٔ کارتابل در هدر (کنار زنگ اعلان‌ها) با polling هر ۶۰ ثانیه — همان الگوی نوتیفیکیشن‌ها.
- «کارتابل من» و «ارجاع‌های من» در سایدبار زیر منوی اسناد.

---

## ۸. فاز ۶ — گزارش‌ها (✅ انجام شد)

### `services/reports/package_report_service.py`

پنج کلاس سرویس، هر یک با نقطهٔ ورود `get_report_data(...)`:

| کلاس | گزارش |
|---|---|
| `OverdueReportService` | اسناد دیرکرد |
| `WorkloadReportService` | بار کاری کارشناسان |
| `CycleTimeReportService` | زمان چرخهٔ سند |
| `ActorReportService` | عملکرد مسئولان (گزارش «مسئولان») |
| `ArchiveReportService` | بایگانی |

توابع کمکی ماژول: `_parse_date`، `_days_between`، `_stage_label`، `_placeholders`.

### `routes/reports/`

| فایل | مسیر | سرویس |
|---|---|---|
| `package_overdue.py` | `/reports/package/overdue` | `OverdueReportService` |
| `package_workload.py` | `/reports/package/workload` | `WorkloadReportService` |
| `package_cycle_time.py` | `/reports/package/cycle-time` | `CycleTimeReportService` |
| `package_archive.py` | `/reports/package/archive` | `ArchiveReportService` |
| `responsible.py` | `/reports/responsible` | `ActorReportService` |
| `correspondence_flow.py` | `/reports/correspondence/flow` | گردش مکاتبات موضوع |
| `correspondence_overdue.py` | `/reports/correspondence/overdue` | مکاتبات معوق |

### قالب‌ها

`templates/reports/package_overdue.html` · `package_workload.html` · `package_cycle_time.html` ·
`package_archive.html` · `responsible.html` · `correspondence_flow.html` ·
`correspondence_overdue.html`

### فهرست گزارش‌ها (`REPORT_CATALOG`)

فهرست صفحهٔ `/reports/` داده‌محور است: `routes/reports/index.py` یک `REPORT_CATALOG` دارد و
تعداد کل از `sum(len(group["items"]) for group in REPORT_CATALOG)` محاسبه می‌شود — یعنی با
افزودن یک گزارش جدید، هیچ عددی دستی به‌روز نمی‌شود.

| گروه | گزارش‌ها | تعداد |
|---|---|---:|
| پکیج‌های سند | `package_overdue_report`، `package_workload_report`، `package_cycle_time_report`، `package_archive_report` | ۴ |
| مکاتبات موضوع | `correspondence_flow_report`، `correspondence_overdue_report` | ۲ |
| سازمان و واحدها | `units_report`، `department_performance`، `responsible` | ۳ |
| طرفین قرارداد | `contractors_report`، `projects_report`، `delays_report` | ۳ |
| کارشناسان | `experts_report` | ۱ |
| **مجموع** | **۵ گروه** | **۱۲** |

> مسیر «در انتظار مدیریت» و «در انتظار تکمیل مدارک» به‌صورت گزارش مستقل وجود ندارد؛
> هر دو با فیلترهای فهرست `/work-package/` و کارتابل `/inbox/` پوشش داده می‌شوند.

### رفتار فیلتر مرحله در گزارش‌ها

فهرست مراحل گزارش از `wp_stage_service` مشتق می‌شود (نه فهرست دستی)، بنابراین
هر مرحله‌ای که در چرخهٔ عمر اضافه شود خودکار در گزارش‌ها دیده می‌شود:

```python
OPEN_STAGES  = [code for code, m in STAGE_META.items() if m["open"]]   # ۱۰ مرحلهٔ باز از ۱۳
STAGE_LABELS = {code: m["label"] for code, m in STAGE_META.items()}    # ۱۳ مرحله
```

- **گزارش دیرکرد** فقط مراحل باز را می‌پذیرد؛ سند بسته/بایگانی/لغوشده دیرکرد ندارد،
  پس `stage=closed` صریحاً نتیجهٔ خالی می‌دهد (نه بازگشت بی‌صدای فهرست «باز»).
- **گزارش زمان چرخه** همهٔ ۱۳ مرحله را می‌پذیرد؛ هر مقدار ناشناخته نتیجهٔ خالی می‌دهد.
- مجموع ردیف‌های تک‌تک مراحل باز باید با ردیف‌های `stage=all` برابر باشد.

---

## ۹. گردش کار (Stage Machine) — پویا و قابل مدیریت

منبع واحد حقیقت: **جدول `work_package_stages`** + `services/work_package/wp_stage_service.py`.
مرحله‌ها دیگر در کد ثابت نیستند؛ در دیتابیس ذخیره می‌شوند و از رابط کاربری
`/work-package/stages` قابل **افزودن، ویرایش، حذف، فعال/غیرفعال، جابه‌جایی و تعریف گراف انتقال** هستند.

### ۹-۱. معماری رجیستری مرحله

| جزء | نقش |
|---|---|
| `work_package_stages` | جدول حقیقت — `code`, `label`, `description`, `badge`, `icon`, `is_open`, `sort_order`, `sla_days`, `is_active`, `is_system` |
| `work_package_stage_transitions` | یال‌های گراف — `from_code`, `to_code` |
| `wp_stage_service.stage_meta()` | خروجی هم‌شکل `STAGE_META` از روی جدول، با کش |
| `wp_stage_service.ensure_seeded()` | بذرکاری idempotent ۱۳ مرحله + ۲۹ انتقال |
| `wp_stage_service.save_stage/delete_stage/set_active/reorder/set_transitions` | عملیات CRUD + ابطال کش |

> **نکتهٔ فنی:** `wp_service.py` با `__getattr__` (PEP 562) نام‌های `STAGE_META`،
> `STAGE_TRANSITIONS`، `OPEN_STAGES` و `FINAL_STAGES` را به رجیستری پویا alias می‌کند.
> اما `__getattr__` ماژول برای globalهایی که **داخل توابع همان ماژول** خوانده می‌شوند
> فراخوانی نمی‌شود؛ به همین دلیل کد داخلی مستقیماً `wp_stage_service` را صدا می‌زند
> (همین‌طور `package_report_service.py` از طریق `_stage_meta()`، `_open_stages()` و …).

### ۹-۲. سیزده مرحلهٔ بذرکاری‌شده

| # | slug | برچسب | badge | آیکون | SLA | باز؟ | قفل؟ |
|---:|---|---|---|---|---:|---|---|
| ۱ | `registered` | ثبت اولیه | `secondary` | `fa-file-circle-plus` | — | ✅ | 🔒 |
| ۲ | `sent_to_management` | ارسال به مدیریت | `info` | `fa-paper-plane` | ۳ روز | ✅ | |
| ۳ | `returned_from_management` | بازگشت از مدیریت | `warning` | `fa-reply-all` | — | ✅ | |
| ۴ | `routed` | ارجاع‌شده | `primary` | `fa-share-nodes` | — | ✅ | |
| ۵ | `in_progress` | در حال بررسی | `primary` | `fa-spinner` | — | ✅ | |
| ۶ | `awaiting_contractor` | در انتظار پیمانکار | `warning` | `fa-hourglass-half` | — | ✅ | |
| ۷ | `in_design_unit` | **در دست واحد طراحی** | `info` | `fa-compass-drafting` | — | ✅ | |
| ۸ | `awaiting_employer` | **در دست اقدام کارفرما** | `warning` | `fa-briefcase` | — | ✅ | |
| ۹ | `under_review` | در حال بازبینی | `info` | `fa-magnifying-glass-chart` | — | ✅ | |
| ۱۰ | `approved` | تأییدشده | `success` | `fa-circle-check` | — | ✅ | |
| ۱۱ | `closed` | بسته‌شده | `dark` | `fa-lock` | — | ❌ | |
| ۱۲ | `archived` | بایگانی | `dark` | `fa-box-archive` | — | ❌ | |
| ۱۳ | `cancelled` | لغوشده | `danger` | `fa-ban` | — | ❌ | |

`sort_order` با گام ۱۰ (۱۰، ۲۰، …، ۱۳۰). `OPEN_STAGES` از پرچم `is_open` ساخته می‌شود (۱۰ مرحله)؛
`FINAL_STAGES = (closed, archived, cancelled)`.
مرحلهٔ `registered` **قفل** است (`is_protected`): نه حذف می‌شود نه غیرفعال — چون نقطهٔ ورود همهٔ اسناد است.

### ۹-۳. گراف انتقال (۲۹ یال)

```python
STAGE_TRANSITIONS = {
    "registered":               ["sent_to_management", "cancelled"],
    "sent_to_management":       ["returned_from_management", "cancelled"],
    "returned_from_management": ["routed", "cancelled"],
    "routed":                   ["in_progress", "cancelled"],
    "in_progress":              ["awaiting_contractor", "awaiting_employer",
                                 "in_design_unit", "under_review", "cancelled"],
    "awaiting_contractor":      ["in_progress", "cancelled"],
    "in_design_unit":           ["awaiting_employer", "in_progress"],
    "awaiting_employer":        ["cancelled", "in_design_unit", "in_progress"],
    "under_review":             ["approved", "in_progress"],
    "approved":                 ["closed", "in_progress"],
    "closed":                   ["archived"],
    "cancelled":                ["archived"],
    "archived":                 [],
}
```

```
registered ─> sent_to_management ─> returned_from_management ─> routed ─> in_progress
   │                │                       │                                │
   └> cancelled     └> cancelled            └> cancelled        ┌────────────┼────────────┐
                                                                ▼            ▼            ▼
                                                     awaiting_contractor  in_design_unit  awaiting_employer
                                                                │            │   ▲             │
                                                                │            ▼   │             │
                                                                └────────> in_progress <───────┘
                                                                             │
                                                                       under_review ─> approved ─> closed ─> archived
                                                                             │                      │
                                                                             └──> in_progress <─────┘

cancelled ─> archived
```

`change_stage()` هر انتقال خارج از این گراف را رد می‌کند (مثلاً `routed → archived` نامجاز است).
از UI می‌توان گراف را تغییر داد: در هر ردیف دکمهٔ «گراف انتقال» پنجره‌ای از مرحله‌های هدف را باز می‌کند.

### ۹-۴. صفحهٔ مدیریت مرحله‌ها — `/work-package/stages`

| مسیر | متد | نقش |
|---|---|---|
| `/work-package/stages` | GET | جدول مرحله‌ها + نقشهٔ گردش |
| `/work-package/stages/save` | POST | افزودن/ویرایش (`id` خالی = ایجاد) |
| `/work-package/stages/<id>/delete` | POST | حذف (یا غیرفعال‌سازی اگر سند دارد) |
| `/work-package/stages/<id>/toggle` | POST | فعال/غیرفعال |
| `/work-package/stages/reorder` | POST | جابه‌جایی ردیف‌ها (`ordered_ids`) |
| `/work-package/stages/transitions` | POST | ذخیرهٔ گراف یک مرحله |
| `/work-package/stages/preview-code` | POST | پیشنهاد `code` از روی برچسب |

همه با `@permission_required("wp.manage_stages")` محافظت می‌شوند و در فهرست صفحه‌ها
با کد `wp_stages` ثبت شده‌اند.

قواعد ویرایش: `code` پس از ایجاد **تغییرناپذیر** است (کلید گراف)؛ `label` تا ۸۰ و
`description` تا ۲۰۰ نویسه؛ `sla_days` بین ۰ و ۳۶۵؛ حذف مرحله‌ای که سند دارد به
**غیرفعال‌سازی نرم** تبدیل می‌شود تا سابقه حفظ گردد (`soft: true`).

### ۹-۵. انواع `event_type` — ۲۲ مقدار

### ۹-۳. انواع `event_type` — ۲۲ مقدار

منبع حقیقت: `services/work_package/wp_event_service.py` → `EventType` و `EVENT_LABELS`
(برچسب فارسی برای خط زمانی).

| گروه | مقادیر |
|---|---|
| چرخهٔ اصلی | `registered` · `sent_to_management` · `returned_from_management` · `routed_to_supervisor` · `routed_to_expert` · `expert_accepted` |
| نواقص | `deficiency_requested` · `deficiency_fulfilled` |
| پاسخ | `response_prepared` · `response_approved_by_supervisor` · `response_approved_by_management` · `response_sent` · `response_linked` |
| پایان | `finalized` · `archived` · `cancelled` · `reopened` |
| سیستمی | `attachment_added` · `attachment_deleted` · `sla_recalculated` · `overdue_detected` · `stage_changed` |

---

## ۱۰. منطق تخصیص کدها

### تخصیص DFC (اتمیک)

- سال از `DateHelper.now_tehran()` (شمسی).
- `_allocate_counter("dfc", year)` با `BEGIN IMMEDIATE`.

```python
connection.execute("BEGIN IMMEDIATE")
row = connection.execute(
    "SELECT last_value FROM document_package_counters WHERE kind = ? AND year = ?",
    (kind, year)).fetchone()
next_value = (row["last_value"] if row else 0) + 1
connection.execute("""
    INSERT INTO document_package_counters (kind, year, last_value)
    VALUES (?, ?, ?)
    ON CONFLICT(kind, year) DO UPDATE SET last_value = excluded.last_value
""", (kind, year, next_value))
connection.commit()
```

- فرمت: `DFC-YYYY-NNNN` و `WP-YYYY-NNNN`.
- `UNIQUE` روی `dfc_code`؛ در صورت برخورد، یک بار retry.
- شماره **هرگز بازاستفاده یا حذف نمی‌شود**؛ سند لغوشده هم شماره‌اش را نگه می‌دارد (برای حسابرسی).

### تخصیص WP (تشخیص هوشمند)

اولویت تشخیص در `find_work_package`:

1. جستجو در `document_package_references` با رفرنس
2. `sender_ref_no` + `contract_number`
3. `sender_ref_no` + `contractor_id`
4. `contract_number` + `contractor_id`
5. `contract_number` + `project_id`
6. `automation_number`

> اگر `force_new_wp=True` باشد → همیشه WP جدید.

---

## ۱۱. منطق رفرنس‌های چندگانه

### ثبت (در `register_package`)

- رفرنس‌ها از `request.form.getlist("references[]")` خوانده می‌شوند.
- `all_refs` = ترکیب `reference_no` + `references` (بدون تکراری).
- اولین رفرنس در `document_packages.reference_no` و همه در
  `document_package_references` ذخیره می‌شوند (داخل `try`، قبل از `commit`).

### پیشنهاد WP (در `suggest_wps_for_reference`)

- اگر `all_references` داده شد → همهٔ رفرنس‌ها جستجو می‌شوند.
- اگر فقط `reference_no` → همان یک رفرنس.
- جستجو در دو مرحله: اول `sender_ref_no` سندها (شمارهٔ نامهٔ خود سند)، بعد
  `document_package_references` (رفرنس دستی).
- اگر هم رفرنس و هم قرارداد موجود بود: اول تطابق دقیق (هر دو)، بعد فقط رفرنس.

برچسب‌های منبع تطابق:

| مقدار | برچسب |
|---|---|
| `sender_ref+contract` | «سند مرجع + تطابق قرارداد» |
| `reference+contract` | «تطابق دقیق» |
| `sender_ref` | «سند مرجع» |
| `reference` | «همان رفرنس» |

> روت `suggest_wps_api` همهٔ رفرنس‌ها را به‌عنوان `all_references` پاس می‌دهد، نه فقط اولی.
> اگر رفرنس خالی باشد → هیچ پیشنهادی برنمی‌گردد.

### نمایش در صفحهٔ پکیج

تب «رفرنس‌ها» در `templates/work_package/view.html` همهٔ رفرنس‌های سند را از
`document_package_references` نشان می‌دهد؛ `package_references` از `wp_routes.py` پاس داده می‌شود:

```python
package_references = wp_service.get_package_references(package_id)
return render_template(..., package_references=package_references)
```

### اتصال چندگانه به WP

- یک سند می‌تواند به چند WP متصل باشد (`document_package_wp_links`).
- یکی از آن‌ها `is_primary = 1` است (نمایش پیش‌فرض).
- ستون `work_package_code` در `document_packages` = WP اصلی.

---

## ۱۲. منطق SLA و تقویم کاری (✅ پیاده‌سازی شد)

### اولویت تعیین مهلت

مهلت پاسخ از قبل در `document_subgroups.days_review` تعریف شده بود ولی هیچ‌جا استفاده نمی‌شد.

| اولویت | منبع | ستون |
|---|---|---|
| ۱ | زیرگروه سند | `document_subgroups.days_review` |
| ۲ | گروه سند (مقدار پیش‌فرض گروه) | `document_groups.days_review` |
| ۳ | سامانه | `SSPE_DEFAULT_SLA_DAYS` (پیش‌فرض ۷) |

منبع انتخابی در `sla_source` ذخیره می‌شود: `subgroup` / `group` / `default`.

### محاسبه

- `sla_start_date = date_received`
- `response_due_date = sla_start_date + N` **روز کاری**
- `is_overdue = 1` اگر `today > response_due_date` و مرحله باز باشد
- `overdue_days` = روزهای کاری دیرکرد

**فرمول:** روز شروع روز صفر است؛ پنجشنبه و جمعه (یا هر روزِ `SSPE_WEEKEND_DAYS`) و
تعطیلات جدول `calendar_holidays` کسر می‌شوند.

```
دریافت شنبه ۱۴۰۵/۰۱/۰۱، مهلت ۳ روز کاری، ۲ تا ۴ فروردین تعطیل، پنجشنبه/جمعه تعطیل:
یکشنبه ۲(تعطیل) → دوشنبه ۳(تعطیل) → سه‌شنبه ۴(تعطیل) → چهارشنبه ۵ (۱)
→ پنجشنبه ۶(آخر هفته) → جمعه ۷(آخر هفته) → شنبه ۸ (۲) → یکشنبه ۹ (۳)
⇒ سررسید = ۱۴۰۵/۰۱/۰۹
```

پیاده‌سازی در `services/calendar/working_days.py` با توابع
`_add_working_days()` / `_working_days_between()` / `working_days_left()`.

### محاسبهٔ مجدد

- هنگام تغییر گروه/زیرگروه → `POST /work-package/<id>/recalc-sla`
- هنگام تغییر تاریخ دریافت
- دوره‌ای با `flask recalc-sla <id>` و `flask refresh-overdue`

### جدول تعطیلات

```sql
CREATE TABLE calendar_holidays (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    holiday_date TEXT NOT NULL UNIQUE,   -- میلادی YYYY/MM/DD
    jalali_date TEXT NOT NULL,           -- شمسی (نمایش)
    jalali_year INTEGER NOT NULL,        -- فیلتر سال
    title TEXT NOT NULL,
    kind TEXT DEFAULT 'official',        -- official | company | other
    is_active INTEGER DEFAULT 1,
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

- تعطیلات ثابت شمسی (نوروز، ۱۲/۱۳ فروردین، ۱۴/۱۵ خرداد، ۲۲ بهمن، ۲۹ اسفند) برای ۱۴۰۴–۱۴۰۶
  به‌صورت seed اضافه می‌شوند.
- تعطیلات قمری هر سال جابه‌جا می‌شوند → از صفحهٔ `/calendar` ثبت می‌شوند.
- کش ۶۰ ثانیه‌ای + `invalidate` بعد از هر تغییر، تا هر درخواست به دیتابیس نزند.

### صفحهٔ `/calendar`

- تقویم ماه شمسی با رنگ‌بندی روز کاری / تعطیل / جمعه و برجسته‌کردن امروز.
- آمار ماه: تعداد روز کاری، تعطیل رسمی، آخر هفته.
- مدیریت تعطیلات سال (افزودن/حذف) — فقط admin/manager.
- **ماشین‌حساب مهلت:** انتخاب گروه/زیرگروه + تاریخ شروع → مهلت مؤثر، منبع آن و سررسید شمسی.
- در فرم ثبت سند همین محاسبه هنگام انتخاب زیرگروه به‌صورت زنده نمایش داده می‌شود و
  `sla_days` / `sla_source` / `response_due_date` روی سند ذخیره می‌شوند.

### اثر بر هشدارها

همهٔ هشدارهای بخش ۱۳ به‌جای «روز تقویمی» با «روز کاری باقی‌مانده» سنجیده می‌شوند
(`working_days.working_days_left`) تا تعطیلات، مهلت را واقعی‌تر کند.

---

## ۱۳. هشدارها و تشدید (Escalation)

### چهار نوع هشدار در `services/work_package/wp_alarm_service.py`

| نوع (`alarm_type`) | شرط فعال‌سازی | سطح | گیرنده |
|---|---|---|---|
| `assignment_due` | مهلت ارجاع امروز است (`overdue_days == 0`) | `info` | مسئول ارجاع |
| `assignment_overdue` | ۱ / ۳ / ۷ روز کاری دیرکرد ارجاع | `warning` (۱ و ۳ روز)، `critical` (۷ روز) | مسئول ارجاع |
| `document_overdue` | ۱ / ۳ / ۷ / ۱۴ روز کاری دیرکرد مهلت کل سند | `warning` (۱ و ۳)، `critical` (۷ و ۱۴) | سرپرست، و اگر نبود ثبت‌کننده |
| `no_action` | ارجاع بیش از ۴۸ ساعت خوانده نشده (`read_at IS NULL`) | `warning` | مسئول ارجاع |

### ماتریس تشدید (طراحی مرجع)

| رخداد | زمان | گیرنده |
|---|---|---|
| مهلت ارجاع نزدیک | ۱ روز قبل | مسئول ارجاع |
| دیرکرد ارجاع | ۱ روز بعد | مسئول + سرپرست دپارتمان |
| دیرکرد ۳ روز | ۳ روز | سرپرست دپارتمان |
| دیرکرد ۷ روز | ۷ روز | مدیر/ادمین + علامت «بحرانی» روی پکیج |
| بدون اقدام (حتی خوانده‌نشده) | ۴۸ ساعت | مسئول + سرپرست |
| مهلت تکمیل مدارک | ۲ روز قبل / روز موعد | مسئول تکمیل + سرپرست |
| دیرکرد تکمیل مدارک | ۳ روز | سرپرست + هشدار «پیگیری پیمانکار» |
| مهلت کل سند (`deadline`) | ۳ روز قبل، روز موعد، هر ۷ روز بعد | مسئول پکیج + مدیر |

### اجرا

- دستور `flask alarms-scan` هر ۱۵ دقیقه با Task Scheduler ویندوز.
  هر دو تابع `scan_assignments()` و `scan_packages()` را اجرا می‌کند.
- بررسی «تنبل» هنگام باز کردن کارتابل: اگر هشدارِ ارسال‌نشده باشد همان لحظه ساخته می‌شود
  (تا بدون scheduler هم چیزی از دست نرود).
- جلوگیری از اسپم: هر هشدار یک `dedupe_key` یکتا دارد و در صورت تکرار ثبت نمی‌شود
  (`_create_alarm` وجود کلید را بررسی و `None` برمی‌گرداند). الگوی کلید:
  - ارجاع: `pkg_assign:<assignment_id>:<due|overdue>:<0d|1d|3d|7d>`
  - سند: `pkg_doc:<package_id>:overdue:<1d|3d|7d|14d>`
  - بدون اقدام: `pkg_assign:<assignment_id>:no_action:48h`
- پس از ثبت هر هشدار، اعلان متناظر در دستهٔ `alarm` برای همان کاربر ساخته می‌شود.
- ارسال ایمیل/SMS اختیاری و در فاز بعد؛ فعلاً اعلان داخلی.
- صفحهٔ مستقل: `GET /work-package/alarms` (فهرست، فیلتر سطح/نوع، تأیید تکی و گروهی).

---

## ۱۴. پیش‌نمایش فایل

پیش‌نمایش **درون مودال همان صفحه** انجام می‌شود (بدون ترک صفحه) و بر پایهٔ سه لایه است.

### ۱۴-۱. سه لایه

| لایه | فرمت‌ها | نحوهٔ سرو | نمایش |
|---|---|---|---|
| **بومی مرورگر** | `pdf`، `jpg/jpeg/png/gif/webp/bmp/svg`، `mp4/webm`، `mp3/wav/ogg`، `txt/csv/log/md` | بایت خام با همان MIME | `<canvas>` (PDF)، `<img>`، `<video>`، `<audio>`، `<iframe>` |
| **تبدیل سمت سرور** | `docx`، `xlsx`، `xlsm`، `pptx` | تبدیل به HTML و سرو با `text/html` | `<iframe>` |
| **بدون پیش‌نمایش** | آرشیوها، `dwg`، `step`، `rvt`، `msg`، فرمت‌های قدیمی آفیس (`doc/xls/ppt`) | — | پیام + دکمهٔ دانلود |

**منبع یکتای فرمت‌ها:** `wp_preview_service.previewable_exts()` که
`Config.PREVIEWABLE_EXTENSIONS` را با مجموعه‌های پشتیبانی‌شده ادغام و `NON_PREVIEWABLE_EXTS`
را کم می‌کند؛ `wp_attachment_service` همین را به‌کار می‌برد (نه یک فهرست موازی).

`preview_kind(filename, mime)` یکی از `image | video | audio | pdf | office | text | none` را
برمی‌گرداند و `can_preview(...)` معادل `preview_kind(...) != "none"` است.

### ۱۴-۲. مسیرها و هدرها

| مسیر | کاربرد |
|---|---|
| `GET /work-package/attachments/<id>/preview` | سرو مستقیم فایل (تصویر، متن، تبدیل آفیس) |
| `GET /work-package/attachments/<id>/pdf-data.json` | انتقال بایت‌های PDF به‌صورت JSON + base64 |
| `GET /work-package/attachments/<id>/download` | دانلود با نام اصلی |

**هدرهای `preview`:** `Content-Disposition: inline; filename="<ascii>"; filename*=UTF-8''<pct>`،
`X-Content-Type-Options: nosniff`، `X-Frame-Options: SAMEORIGIN`.

### ۱۴-۳. چرا PDF با PDF.js رندر می‌شود (تصمیم نهایی)

> این بخش جای یادداشت قدیمیِ «❌ دیگر نیازی به PDF.js نیست» را گرفته است. آن نتیجه‌گیری **غلط بود**
> و در مرورگر واقعی نقض شد.

**علت واقعی مشکل:** مدیر دانلود نصب‌شده روی سیستم کاربر (Internet Download Manager) پاسخ‌های
`application/pdf` را **قبل از رسیدن به مرورگر رهگیری می‌کند** و به‌جای بدنه،
`204 No Content` با بدنهٔ خالی برمی‌گرداند:

```
RESP 204 Intercepted by the IDM Advanced Integration
headers: Pragma, Cache-Control, Connection     ← بدون Content-Type، بدون بدنه
```

این رفتار فقط روی PDF رخ می‌داد؛ تصویر (`200 image/jpeg`) و متن (`200 text/plain; charset=utf-8`)
سالم می‌رسیدند. سرور از سمت خودش درست بود و با `requests` هم
`200 application/pdf` با بدنهٔ `%PDF-1.4` و همچنین `206` برای Range تأیید شد.
پس مشکل **سمت کلاینت** بود، نه سمت سرور؛ و «رندر بومی مرورگر» دقیقاً همان مسیری بود که
رهگیری می‌شد.

**راه‌حل نهایی:** بایت‌های PDF به‌صورت **JSON + base64** از یک مسیر غیر-PDF منتقل می‌شوند و
رندر با **PDF.js** روی `<canvas>` انجام می‌شود. مدیر دانلود به `application/json` کاری ندارد.

```
view.js
  ├── _fetchPdfBytes(id)
  │     GET /work-package/attachments/<id>/pdf-data.json   (credentials: same-origin)
  │     → { ok, name, mime, size, data: "<base64>" }
  │
  ├── _base64ToBytes(b64)          ← atob + Uint8Array (charCodeAt)
  │
  └── renderPdfInModal(url, bytes)
        const source = bytes ? { data: bytes } : { url: url };
        pdfjsLib.getDocument(source).promise → canvas
```

**دو نکتهٔ فنی حیاتی:**

1. PDF.js مقدار `data` را **فقط به‌صورت `TypedArray` یا `ArrayBuffer`** می‌پذیرد.
   اگر رشتهٔ base64 یا `data:application/pdf;base64,…` بدهید، `InvalidPDFException` می‌دهد.
   لذا رمزگشایی به `Uint8Array` اجباری است. (یک بار این اشتباه رخ داد و `canvasCount: 0` شد.)
2. اگر دریافت JSON شکست بخورد، `_fetchPdfBytes` مقدار `null` برمی‌گرداند و
   `renderPdfInModal` به `{ url }` برمی‌گردد؛ یعنی **مسیر جایگزین همیشه زنده است**.
   دکمهٔ «باز کردن در تب جدید» و «دانلود» هم در مودال باقی می‌مانند.

**PDF.js نسخه ۳.۱۱.۱۷۴ به‌صورت محلی vendor شده است** (بدون CDN، تا آفلاین هم کار کند):

```
static/vendor/pdfjs/pdf.min.js          (~۳۲۰ KB)
static/vendor/pdfjs/pdf.worker.min.js   (~۱٫۰۹ MB)
```

مسیرها در `templates/work_package/view.html` به‌صورت JSON تزریق می‌شوند:

```html
<script id="pdfjs-paths" type="application/json">
  {"worker": "{{ url_for('static', filename='vendor/pdfjs/pdf.worker.min.js') }}"}
</script>
```

`app.py` هر فایل `.js` را با `?v=<mtime>` نسخه‌گذاری می‌کند، پس به‌روزرسانی PDF.js
نیازمند hard-refresh نیست.

**آزمون پذیرش (مرورگر واقعی، از طریق Chrome DevTools Protocol):**
۱۳ فایل PDF در ۱۲ پکیج، همه رندر شدند — `pass=13 fail=0`، بدون هشدار کنسول، بدون شکست شبکه.
هر مودال یک `<canvas>` با محتوای واقعی داشت (پیکسل غیرسفید در بازهٔ ۴٬۵۶۴ تا ۶۳٬۹۹۵).

> ⚠️ **درس آموخته:** «رندر بومی مرورگر کافی است» یک فرض بود، نه یک اندازه‌گیری.
> تا وقتی رفتار در مرورگر واقعی با ابزار رهگیری‌کننده دیده نشود، نباید «حل شد» اعلام شود.

### ۱۴-۴. تبدیل آفیس

در `services/work_package/wp_preview_service.py` و فقط با کتابخانهٔ استاندارد پایتون انجام می‌شود
(`zipfile` + `ElementTree` روی `word/document.xml`، `xl/worksheets/*.xml` +
`xl/sharedStrings.xml`، `ppt/slides/*.xml`)؛ `openpyxl` در صورت وجود استفاده و در غیر این صورت
مسیر XML خام جایگزین می‌شود. هر گرهٔ متنی با `html.escape` امن می‌شود، پس خروجی **به‌طور ساختاری**
بدون اسکریپت و هندلر درون‌خطی است.

> به همین دلیل از `services/ai/sanitizer.py` استفاده **نمی‌شود**: آن سانیتایزر `h1..h6` و `pre` را
> حذف می‌کرد (سرتیترهای DOCX ناپدید می‌شدند) و ورودی را در ۲۰٬۰۰۰ کاراکتر می‌برید.

**جهت متن:** `dir` و `lang` روی `<html>` از روی محتوا تشخیص داده می‌شود
(فارسی → `rtl`، لاتین → `ltr`). CSS صفحه با logical properties نوشته شده تا هر دو جهت سالم بماند.

**خطاها:** پیوست غایب → صفحهٔ HTML خوانا با لینک دانلود (کد ۴۰۴)، نه ۵۰۰.

> ⚠️ **درس آموخته:** اگر دادهٔ نمونه فقط فرادادهٔ پیوست را در پایگاه‌داده بنویسد و بایت‌ها را روی
> دیسک نگذارد، همهٔ پیش‌نمایش‌ها ۴۰۴ می‌شوند. اسکریپت `_reseed_documents.py` با `_sample_files.py`
> فایل‌های واقعی و معتبر تولید می‌کند و `size`/`sha256` واقعی را ذخیره می‌کند.
> بررسی یکپارچگی: ۶۱ ردیف / ۶۱ فایل / ۰ یتیم / ۰ مفقود.

### ۱۴-۵. آپلود

- استریمی + SHA-256، بدون محدودیت حجم (`MAX_CONTENT_LENGTH = None`).
- مسیر: `instance/uploads/packages/<dfc_code>/<uuid>.<ext>`.
- نام اصلی در دیتابیس، نام فیزیکی UUID.
- حذف: هم ردیف دیتابیس، هم فایل دیسک، هم رویداد `attachment_deleted`.

---

## ۱۵. یکپارچگی با بخش‌های موجود

- **جستجو:** `dfc_code`، `reference_no`، `sender_ref_no`، `source_type`، `stage` در ستون‌های
  جستجو و فیلترها حضور دارند.
- **AI:** سه ابزار مرتبط: «کارتابل من»، «اسناد دیرکرد»، «در انتظار تکمیل مدارک».
- **گزارش‌ها/اکسل:** خروجی پکیج شامل نامه‌ها و ارجاع‌ها.
- **یادداشت‌های گردش‌کار (`document_notes`):** ⚠️ **این جدول حذف شده است.**
  زیرسیستم یادداشت به‌طور کامل برداشته شد (جدول‌ها، سرویس، روت، قالب و CSS).
  اکنون تنها مسیر ثبت توضیح، **`document_package_deficiencies`** (نواقص و تکمیل مدارک) و
  فیلد `notes` در همان جدول است. برای تاریخچهٔ رخداد به `document_package_events` مراجعه کنید.
- **داده‌های قدیمی:** `source_type` و `stage` بر اساس وضعیت فعلی نگاشت شده‌اند.

---

## ۱۶. دسترسی و مجوزها

| اقدام | ثبت‌کننده (`doc_controller`) | سرپرست | کارشناس | مدیر/ادمین |
|---|---|---|---|---|
| ثبت سند و شماره | ✅ | — | — | ✅ |
| ارسال به یک/چند سرپرست | ✅ | — | — | ✅ |
| پذیرش/ارجاع به کارشناس | — | ✅ (دپارتمان خودش) | — | ✅ |
| افزودن نامه/رفرنس | ✅ | ✅ | ✅ (سند خودش) | ✅ |
| درخواست تکمیل مدارک | ✅ | ✅ | ⚠️ قابل تنظیم | ✅ |
| تأیید دریافت مدارک | ✅ | ✅ | — | ✅ |
| بستن پکیج | ✅ | ✅ | — | ✅ |
| بازگشایی/لغو | — | — | — | ✅ |
| مشاهده | همه | دپارتمان + ارجاع‌ها | فقط ارجاع‌های خودش | همه |

**قاعده:** همهٔ بررسی‌ها **سمت سرور** انجام می‌شوند (نه فقط مخفی‌کردن دکمه).

منطق در `services/work_package/wp_access_service.py`:

```
BYPASS_ROLE_CODES = frozenset({"admin"})
BYPASS_PERMISSION = "wp.view.all"
```

دسترسی سه‌لایه: ادمین/مدیر/سرپرست/کنترل‌مستندات → کامل؛ ثبت‌کننده → سند خودش؛
مسئول ارجاع فعال → سند ارجاع‌شده.

---

## ۱۷. وضعیت پیاده‌سازی و آزمون پذیرش

### ۱۷-۱. وضعیت فازها

| فاز | بخش | وضعیت |
|---|---|---|
| ۱ | جداول دیتابیس (`document_packages` ۸۱ ستون + ۱۴ جدول ماهواره‌ای) | ✅ |
| ۲ | سرویس‌ها (`services/work_package/` — ۱۶ فایل) | ✅ |
| ۳ | روت‌ها و فرم (۵۴ مسیر زیر `/work-package`) | ✅ |
| ۴ | صفحهٔ پکیج (۹ تب شامل رفرنس‌ها، هشدارها، پیوست‌ها) | ✅ |
| ۵ | کارتابل ترکیبی (`/inbox/`) | ✅ |
| ۶ | گزارش‌ها (۴ گزارش پکیج + ۲ گزارش مکاتبات زیر `/reports/`) | ✅ |
| ۷ | پیش‌نمایش فایل (بومی + تبدیل آفیس + PDF.js) | ✅ |
| ۸ | تست نهایی | ✅ |

موارد خارج از فازهای بالا که انجام شده‌اند:

- حذف جدول قدیمی `documents` — همه‌چیز روی `document_packages` است.
- حذف زیرسیستم یادداشت (`document_notes`، `note_events`، `workflow_steps`).
- ماژول کارتابل و هشدار (`inbox_bp`، `wp_alarm_routes.py`).
- تقویم کاری و تعطیلات (`/calendar`، `calendar_holidays`).
- **گردش کار پویا** — جدول `work_package_stages` (۱۳ ردیف) و
  `work_package_stage_transitions` (۲۹ یال)، با صفحهٔ مدیریت `/work-package/stages`.
- **مکاتبات موضوع** — `document_package_correspondence` + `wp_correspondence_service.py`
  + دو گزارش گردش/معوق.
- **تشخیص موضوع سند** — صفحهٔ `/work-package/intake` + `wp_intake_service.py`.

### ۱۷-۲. آزمون پذیرش ساختاری

| بررسی | نتیجه |
|---|---|
| `PRAGMA integrity_check` | `ok` |
| `PRAGMA foreign_key_check` | بدون خطا |
| جدول‌های دیتابیس | ۳۵ |
| Blueprintها | ۱۸ |
| مسیرها | ۱۹۵ |
| مسیرهای `work_package` | ۵۴ |
| تست‌ها | **۳۴۵ پاس** |

تفکیک تست‌ها:

| فایل | تعداد |
|---|---:|
| `tests/test_ai.py` | ۴۸ |
| `tests/test_ai_filters.py` | ۱۹ |
| `tests/test_architecture.py` | ۹ |
| `tests/test_calendar.py` | ۳۱ |
| `tests/test_page_registry.py` | ۱۱ |
| `tests/test_sanitizer.py` | ۱۲ |
| `tests/test_security.py` | ۲۰ |
| `tests/test_smoke.py` | ۱۰ |
| `tests/test_wp_view.py` | ۱۸۵ |
| **مجموع** | **۳۴۵** |

### ۱۷-۳. آزمون پذیرش دستی (چرخهٔ کامل)

- [x] ثبت سند جدید با چند رفرنس
- [x] آپلود اسکن
- [x] ارسال به مدیریت
- [x] بازگشت از مدیریت (با ارجاع)
- [x] پذیرش در کارتابل
- [x] تهیه پاسخ
- [x] تأیید سرپرست
- [x] تأیید مدیریت
- [x] بستن سند
- [x] آرشیو
- [x] `flask alarms-scan` و بررسی هشدارها
- [x] تب رفرنس‌ها (نمایش همه)
- [x] پیش‌نمایش PDF/تصویر/متن/آفیس در مودال

**دادهٔ نمونهٔ زنده:** ۳۱ پکیج، توزیع مرحله‌ها
`in_progress ۷` · `closed ۴` · `registered ۳` · `under_review ۳` · `approved ۲` ·
`archived ۲` · `awaiting_contractor ۲` · `cancelled ۲` ·
`returned_from_management ۲` · `routed ۲` · `sent_to_management ۲` —
یعنی **۱۱ مرحله از ۱۳ مرحله** در دادهٔ نمونه ردیف دارد (دو مرحلهٔ `in_design_unit` و
`awaiting_employer` هنوز سندی نگرفته‌اند، ولی در جدول و در فهرست انتخاب‌های UI حاضرند).
۶۴ پیوست، ۲۴۷ رویداد، ۶۷ ارجاع، ۵۷ هشدار، ۵۰ رفرنس، ۲۷۰ گام، ۷ درخواست تکمیل مدارک،
۱۹ ردیف چک‌لیست، ۴۱ اتصال WP، ۱۵ اسکن و ۳۱ ردیف مکاتبه.

---

## ۱۸. نکات مهم و درس‌های آموخته

### ۱۸-۱. یک دامنهٔ شناسه

جدول `documents` قدیمی **حذف شده است**. تنها منبع حقیقت برای اسناد، `document_packages` است و
همهٔ گزارش‌ها، جستجو، اکسل و ابزارهای AI از همین جدول تغذیه می‌شوند.

### ۱۸-۲. قاعدهٔ طلایی تاریخ‌ها

- همهٔ تاریخ‌ها در دیتابیس میلادی، در UI شمسی.
- تبدیل فقط در `helpers/date_helper.py`.

### ۱۸-۳. اتمیک بودن شماره‌گذاری

- `BEGIN IMMEDIATE` + `ON CONFLICT` روی `document_package_counters`.
- شماره هرگز بازاستفاده نمی‌شود.

### ۱۸-۴. `document_package_assignments` یک دامنهٔ مستقل است

زیرسیستم یادداشت (که زمانی موازی با آن کار می‌کرد) **حذف شده**؛ اکنون ارجاع‌ها تنها مسیر
گردش سند هستند و رخدادنگار آن `document_package_events` است.

### ۱۸-۵. `document_package_events` فقط append-only

هر عملیات باید یک ردیف اینجا بنویسد. UPDATE/DELETE ممنوع.

### ۱۸-۶. آپلود استریمی

فایل تکه‌تکه (chunk 1MB) خوانده می‌شود، در RAM بارگذاری نمی‌شود.

### ۱۸-۷. فایل‌ها با UUID ذخیره می‌شوند

نام اصلی در DB می‌ماند، نام فیزیکی UUID است.

### ۱۸-۸. جهت متن و CSS منطقی

`dir` و `lang` فقط روی `<html>` گذاشته می‌شوند؛ برای هر بلوک جداگانه `direction` ننویسید.
در CSS از logical properties (`margin-inline-start`، `padding-inline-end`) استفاده کنید.

### ۱۸-۹. انکودینگ فارسی

- فایل‌های منبع **UTF-8 بدون BOM**.
- هنگام نوشتن متن فارسی، هرگز از `Set-Content` یا here-string پاورشل استفاده نکنید
  (خرابی cp1256 و از دست رفتن ZWNJ). از نویسندهٔ UTF-8 استفاده کنید.
- برای خروجی فارسی در کنسول: `$env:PYTHONUTF8=1` و
  `sys.stdout.reconfigure(encoding='utf-8')`.

---

## ۱۹. لاگ پیاده‌سازی (قدم ۱ تا ۱۷)

این بخش تاریخچهٔ اجرا را ثبت می‌کند تا در آینده بدانید چه کارهایی انجام شده و چرا.
مسیرهای نسل اول (`/documents/...`) بعداً به `/work-package/...` منتقل شدند و
`services/documents/` جای خود را به `services/work_package/` داد؛ در متن هر قدم نام زنده ذکر شده است.

### قدم ۱ — فایل‌های جدول (✅)

| فایل | جدول |
|---|---|
| `database/tables/document_packages.py` | `document_packages` |
| `database/tables/document_package_assignments.py` | `document_package_assignments` |
| `database/tables/document_package_counters.py` | `document_package_counters` |
| `database/tables/document_package_events.py` | `document_package_events` |
| `database/tables/document_package_references.py` | `document_package_references` |
| `database/tables/document_package_deficiencies.py` | `document_package_deficiencies` + `items` |
| `database/tables/document_package_attachments.py` | `document_package_attachments` |
| `database/tables/document_package_alarms.py` | `document_package_alarms` |

### قدم ۲ — Migration ستون‌ها (✅)

فایل: `database/migrations/add_document_package_columns.py` — ۲۳ ستون جدید به
`document_packages` اضافه شد.

### قدم ۳ — ثبت جداول (✅)

فایل: `database/tables/__init__.py` ویرایش شد.

### قدم ۴ — هماهنگی `init_db` (✅)

فایل: `database/init_db.py` ویرایش شد — migration جدید اضافه شد.
**تست:** `python check_package_setup.py` → همه‌چیز OK (۲۳ ستون، ۹ جدول، ۲۳ ایندکس).

### قدم ۵ — تنظیمات آپلود (✅)

فایل `config.py`: `MAX_CONTENT_LENGTH = None`، `DOCUMENT_UPLOAD_ROOT`،
`ALLOWED_UPLOAD_EXTENSIONS`، `PREVIEWABLE_EXTENSIONS`، `MAX_UPLOAD_SIZE_BYTES = None`.

### قدم ۶ — سرویس رویدادها (✅)

فایل زنده: `services/work_package/wp_event_service.py`
(`log_event()`، `list_events()`، `EventType` — ۲۲ نوع).

### قدم ۷ — سرویس پیوست و ذخیره‌سازی (✅)

فایل زنده: `services/work_package/wp_attachment_service.py`
(آپلود استریمی، SHA-256، نام‌گذاری UUID، ذخیره در `instance/uploads/packages/<dfc>/`،
تشخیص `previewable`، حذف امن).

### قدم ۸ — تست سرویس‌ها (✅)

فایل موقت `test_services.py` — همه سبز. امروز این پوشش در `tests/test_wp_view.py` ادغام شده است.

### قدم ۹ — روت‌های آپلود/preview/download (✅)

فایل زنده: `routes/work_package/wp_attachment_routes.py`.

| مسیر | متد |
|---|---|
| `/work-package/<id>/attachments/upload` | POST |
| `/work-package/<id>/attachments.json` | GET |
| `/work-package/attachments/<id>/preview` | GET |
| `/work-package/attachments/<id>/pdf-data.json` | GET |
| `/work-package/attachments/<id>/download` | GET |
| `/work-package/attachments/<id>/delete` | POST |

**نکات فنی:** `send_file(..., conditional=True)` برای پشتیبانی Range/ETag/Last-Modified در دانلود؛
دسترسی: `admin/manager/supervisor/doc_controller` + ثبت‌کننده + مسئول ارجاع فعال.

### قدم ۱۰ — سرویس پکیج سند (✅)

فایل زنده: `services/work_package/wp_service.py`
(`_allocate_counter`، `register_package`، `change_stage`، `get_package`، `Stage`،
`STAGE_TRANSITIONS`).

**تست موفق:** ثبت سند اول → `DFC-1405-0001`؛ ثبت دوم → `DFC-1405-0002` (اتمیک)؛
`routed → archived` رد شد؛ تایم‌لاین ۲ رویداد ثبت کرد.

### قدم ۱۱ — سرویس ارجاع (✅)

فایل زنده: `services/work_package/wp_assignment_service.py`
(`route_document()`، `mark_read()`/`accept()`/`start()`/`complete()`/`return_to_sender()`/`cancel()`،
`get_inbox()`، `get_document_package_assignments()`، `AssignmentStatus`/`AssignmentAction`).

**تست موفق:** ارجاع به کارشناس با مهلت ۳ روز کاری؛ کارتابل ۱ مورد active؛
چرخهٔ کامل read → accept → start → complete؛ کارتابل بعد از انجام: active=۰، done=۱.

### قدم ۱۲ — روت‌های ارجاع و کارتابل (✅)

فایل‌ها: `routes/work_package/wp_routes.py`، `routes/inbox/__init__.py`،
`routes/inbox/inbox_routes.py`، `templates/inbox/inbox.html`،
ثبت `inbox_bp` در `routes/__init__.py` و `app.py`.

**تست:** کارتابل ۵ تب، شمارنده‌ها، اقدامات inline.

### قدم ۱۳ — صفحهٔ تست ارجاع (❌ حذف شد)

`assignment_test_routes.py` حذف شد؛ ارجاع از خود صفحهٔ پکیج (`/work-package/<id>`) انجام می‌شود.

### قدم ۱۴ — سرویس SLA (✅)

فایل: `services/work_package/wp_sla_service.py`
(`recalculate_sla()`، `refresh_overdue_flags()`، `preview_sla()`،
`_add_working_days()` / `_working_days_between()` با fallback).

**تست:** سند با مهلت ۷ روز، سررسید محاسبه‌شده، دیرکرد ۰.

### قدم ۱۵ — سرویس هشدار (✅)

فایل: `services/work_package/wp_alarm_service.py`
(`scan_assignments()`، `scan_packages()`، `scan_all()`، `list_user_alarms()`، `alarm_stats()`،
`ack_alarm()`، `ack_all_user_alarms()`؛ `dedupe_key` یکتا؛ اتصال به `notifications`).

صفحهٔ مستقل: `GET /work-package/alarms`.

### قدم ۱۶ — CLI (✅)

فایل: `routes/cli.py` + ثبت در `app.py` — `flask alarms-scan`، `flask refresh-overdue`،
`flask recalc-sla <id>`.

### قدم ۱۷ — صفحهٔ کامل پکیج (✅)

فایل‌ها: `routes/work_package/wp_routes.py` + `templates/work_package/view.html`.
آدرس: `GET /work-package/<id>` — ۹ تب (بخش ۶).

**تست:** صفحه لود شد، ارجاع از این صفحه، تایم‌لاین، آپلود و حذف پیوست.

---

## ۲۰. اصلاحات اخیر

- حذف ستون تکراری `management_instruction` از `CREATE_SQL`.
- افزودن `migrate()` به `document_packages.py`.
- رفع تکرار خطای `lookup_contract_api`.
- افزودن `package_references` به `view.html` برای تب رفرنس‌ها.
- استایل مدرن‌تر برای فرم ثبت (`max-width: 1400px`).
- انتخاب‌گر پیشرفتهٔ کارشناس/سرپرست (با جستجو و chips).
- **حذف جدول `documents`** — یک دامنهٔ شناسه.
- **حذف زیرسیستم یادداشت** — `document_notes`، `note_events`، `workflow_steps`، سرویس، روت،
  قالب و CSS آن، و ستون `note_id` از `notifications` (۳۹ → ۳۷ صفحه در آن مقطع؛ سپس
  با حذف صفحهٔ داشبورد و سه گزارش وضعیت/دپارتمان/ناحیه به ۳۶ صفحه رسید).
- **رفع باگ ۵۰۰ در مرحلهٔ `awaiting_contractor`** — `req['items']` به‌جای `req.items`.
- **بازنویسی مسیر پیش‌نمایش PDF** — انتقال بایت‌ها با JSON + base64 به‌جای سرو مستقیم
  (دور زدن رهگیری مدیر دانلود) و رندر با PDF.js روی `<canvas>`.
- **رفع اشتباه `InvalidPDFException`** — `data` باید `Uint8Array` باشد، نه رشتهٔ base64.
- **vendor کردن PDF.js 3.11.174** در `static/vendor/pdfjs/` — بدون وابستگی به CDN.
- **بازسازی دادهٔ نمونه** با `_reseed_documents.py` + `_sample_files.py` — ۳۰ پکیج و ۶۱ پیوست
  با بایت واقعی و پوشش کامل ۱۱ مرحله (اعداد همان مقطع تاریخی؛ وضعیت کنونی در بخش ۱۷ آمده است:
  ۳۱ پکیج، ۶۴ پیوست و ۱۳ مرحلهٔ تعریف‌شده).
- **افزودن ۳ تست رگرسیون** برای مسیر JSON بایت‌های PDF (در آن مقطع `test_wp_view.py` → ۱۷۸ تست؛
  اکنون ۱۸۵ تست و مجموع پروژه ۳۴۵).
- **یکپارچه‌سازی مستندات** — سه فایل `docs/` به دو فایل کاهش یافت؛ این سند جای دو نسخهٔ
  قبلی طراحی سند ورودی را گرفت.

---

## ۲۱. ایده‌ها و قابلیت‌های تکمیلی

فهرست مواردی که در نسخهٔ اول طراحی شناسایی شدند و وضعیت امروزشان:

| مورد | چرا لازم است | وضعیت |
|---|---|---|
| **رسید خواندن** (`read_at`) | «فرستادم ولی ندید» رایج‌ترین شکایت کارتابل است | ✅ پیاده شد |
| **مهلت در سطح هر ارجاع** | یک مهلت کلی برای چند کارشناس هم‌زمان کار نمی‌کند | ✅ پیاده شد (`due_date`/`due_days` در `_assignments`) |
| **جانشین/واگذاری موقت** | مرخصی سرپرست نباید گردش را بخواباند | ⏳ باقی‌مانده |
| **جلوگیری از ثبت تکراری** | هشدار بر اساس `sender_ref_no + source_type` («این نامه قبلاً ثبت شده») | ⏳ باقی‌مانده |
| **شمارهٔ باطل‌شده** | شمارهٔ مصرف‌شده حذف نمی‌شود؛ فقط سند لغو می‌شود | ✅ پیاده شد (شمارنده هرگز بازاستفاده نمی‌شود) |
| **درصد تکمیل چک‌لیست** | پاسخ به «چقدر مانده» بدون تماس تلفنی | ✅ پیاده شد (`_deficiency_items.is_received`) |
| **اسناد «در جریان» (CC)** | مدیر بدون اینکه مسئول شود، مطلع باشد | ✅ پیاده شد (`action = cc`) |
| **محرمانگی** | محدودکردن مشاهدهٔ اسناد خاص به نقش‌های مشخص | ✅ ستون `confidentiality` موجود؛ اعمال کامل ⏳ |
| **نگهداشت/آرشیو** | بستن پکیج بعد از N سال و خارج‌کردن از کارتابل | ✅ پیاده شد (مرحله‌های `closed`/`archived`) |
| **چاپ برگهٔ سند + QR** | گردش فیزیکی و برچسب‌گذاری پرونده | 🟡 چاپ پیاده شد؛ QR باقی‌مانده |
| **گزارش زمان چرخه** | تنها معیار واقعی بهبود فرآیند | ✅ پیاده شد (`/reports/package/cycle-time`) |
| **لاگ تغییرات (event)** | پاسخ به «چه کسی چه زمانی چه کرد» | ✅ پیاده شد (`document_package_events`، append-only) |
| **بکاپ قبل از مهاجرت** | تغییر ستون‌ها بدون نقطهٔ بازگشت ریسک است | ✅ قبل از مهاجرت انجام شد |

---

## ۲۲. فازبندی تحویل

برنامهٔ اولیه و آنچه واقعاً تحویل شد:

| فاز | تحویل | تخمین اولیه | نتیجه |
|---|---|---|---|
| **۱ — پایه** | ستون‌ها + ۴ جدول اصلی (`refs`, `assignments`, `events`, `counters`) + شماره‌گذاری + فرم ثبت + صفحهٔ پکیج + مجوزها + تست | ۲ تا ۳ روز کاری | ✅ کامل (در واقع ۱۴ جدول ماهواره‌ای) |
| **۲ — مسیر و کارتابل** | ارجاع چندسرپرستی/چندکارشناس + پذیرش + کارتابل + badge + اعلان + رسید خواندن | ۲ روز | ✅ کامل |
| **۳ — تکمیل مدارک و نامه‌ها** | رفرنس‌ها + پیوست‌ها + درخواست کتبی/شفاهی + چک‌لیست + هشدارها + `alarms-scan` | ۲ تا ۳ روز | ✅ کامل |
| **۴ — یکپارچگی** | فیلترهای جستجو + ابزارهای AI + گزارش‌ها/اکسل + چاپ/QR + مهاجرت داده قدیمی | ۲ روز | ✅ کامل به‌جز QR |

**قاعدهٔ تحویل:** هر فاز با تست تحویل می‌شود و نباید هیچ مسیر موجودی را بشکند.
امروز ۱۹۵ مسیر در ۱۸ Blueprint و ۳۴۵ تست سبز وجود دارد.

---

## ۲۳. تصمیم‌های باز

هفت پرسش طراحی که در نسخهٔ اول مطرح شد و پاسخ امروزشان:

1. **همان `documents` پکیج باشد؟** → ✅ بله؛ در نهایت `documents` کاملاً حذف شد و
   `document_packages` تنها منبع حقیقت است.
2. **ارجاع به چند دپارتمان هم‌زمان لازم است؟** → ✅ بله؛ `to_department_id` در
   `_assignments` وجود دارد و هر دو حالت چندسرپرست/چنددپارتمان پشتیبانی می‌شود.
3. **نامه‌های فیزیکی اسکن می‌شوند؟ OCR لازم است؟** → اسکن ✅ (`kind = scan`، جدول `_scans`)؛
   OCR ⏳ باقی‌مانده.
4. **تکمیل مدارک شفاهی را چه کسی ثبت می‌کند؟** → ✅ ثبت‌کننده و سرپرست؛ مدرک در
   `_deficiencies.mode = verbal` + `notes` نگه داشته می‌شود.
5. **اعلان فقط داخلی یا ایمیل/SMS؟** → فعلاً ✅ داخلی (`notifications` + دستهٔ `alarm`)؛
   ایمیل/SMS ⏳.
6. **امضای نهایی مدیر قبل از بستن لازم است؟** → ✅ بله؛ دو مرحله تأیید
   (`supervisor_approved_*` و `management_approved_*`) قبل از `closed`.
7. **شمارهٔ دستی مجاز است؟** → ❌ نه؛ شمارهٔ سیستم اجباری و اتمیک است و هر سند
   دقیقاً یک `dfc_code` یکتا دارد.

---

## ۲۴. قدم‌های باقی‌مانده

### بهبودهای آینده

- [x] پیش‌نمایش درون مودال (PDF/تصویر/ویدیو/صدا/متن + تبدیل DOCX/XLSX/PPTX)
- [x] نمایش‌گر PDF مبتنی بر PDF.js با انتقال JSON
- [ ] پیش‌نمایش اسناد اسکن‌شده با OCR (جستجوپذیر کردن PDF تصویری)
- [ ] ایمیل / SMS برای هشدارها
- [ ] امضای دیجیتال
- [ ] OCR اسناد فیزیکی
- [ ] گزارش‌های پیشرفته‌تر (PPT)
- [ ] گراف ارتباط اسناد (visualization)
- [ ] QR/بارکد روی برگهٔ چاپی که به `/work-package/<id>` اشاره کند
- [ ] استقرار `flask alarms-scan` روی Task Scheduler در محیط عملیاتی

---

## ۲۵. دستورات مفید

اجرای تست‌ها:

```powershell
python -m pytest -q
```

شمارش تست‌ها به تفکیک فایل:

```powershell
python -m pytest --collect-only -q
```

بررسی ستون‌های `document_packages` و کشف تکرار:

```powershell
python -c "from database.connection import get_connection; from collections import Counter; c = get_connection(); cols = [r['name'] for r in c.execute('PRAGMA table_info(document_packages)')]; print('تعداد:', len(cols)); dup = [k for k, v in Counter(cols).items() if v > 1]; print('تکراری:', dup if dup else 'هیچ'); c.close()"
```

بازسازی دادهٔ نمونه:

```powershell
python _reseed_documents.py
```

اجرای اسکنر هشدارها:

```powershell
flask alarms-scan
```

شمارش مسیرها و Blueprintها:

```powershell
python -c "from app import create_app; a = create_app(); rs = list(a.url_map.iter_rules()); print('routes:', len(rs)); print('blueprints:', len(a.blueprints))"
```

---

## ۲۶. مکاتبات موضوع (Correspondence)

یک **موضوع** (`document_packages`) هرگز فقط یک نامه نیست: مجموعه‌ای است از نامه‌های
رفت‌وبرگشتی که تا بسته‌شدن و بایگانی گردش می‌کنند. هر قلم مکاتبه در
`document_package_correspondence` ثبت می‌شود و می‌تواند فایل پیوست مستقل داشته باشد.

### ۲۶-۱. انواع مکاتبه (`Kind`)

| نوع | برچسب | جهت پیش‌فرض |
|---|---|---|
| `primary` | نامه اصلی | وارده |
| `followup` | نامه پیرو / پیگیری | صادره |
| `deficiency` | رفع نواقص | صادره |
| `inquiry` | استعلام نظر از واحد بیرونی | صادره |
| `inquiry_reply` | دریافت پاسخ استعلام | وارده |
| `response` | پاسخ نهایی / نامه خروجی | صادره |
| `circular` | گردش موازی / اطلاع‌رسانی | صادره |

> رگرسیون حل‌شده: پیش‌تر `kind='letter'` از فرم پذیرفته می‌شد و با
> `{"ok": false, "error": "نوع مکاتبه نامعتبر است."}` رد می‌شد — چون `letter` در
> `Kind` وجود ندارد. مقدار درست `primary` یا `response` است.

### ۲۶-۲. طرف مکاتبه، کانال و وضعیت

| فیلد | مقادیر |
|---|---|
| `party_type` | `employer` (کارفرما) · `contractor` (پیمانکار) · `design_unit` (واحد طراحی) · `consultant` (مشاور) · `external` (واحد بیرونی) · `internal` (واحد داخلی) · `other` |
| `channel` | `letter` (نامه) · `email` · `meeting` (جلسه) · `phone` · `system` (سامانه) |
| `status` | `open` · `answered` · `overdue` · `closed` |

`compute_delay()` تأخیر را با **روز کاری** می‌سنجد (`due_date` → امروز، منفی‌ها صفر می‌شوند).
`correspondence_summary()` شمارنده‌های `total/incoming/outgoing/open/overdue/followups/
deficiencies/inquiries/max_delay/avg_delay` را برمی‌گرداند — `open_items` اجتماع
`OPEN` و `OVERDUE` است.

### ۲۶-۳. پیوند فایل‌ها با مکاتبات

`document_package_attachments.correspondence_id` (کلید خارجی `ON DELETE SET NULL`) هر فایل را
به قلم مکاتبه‌اش می‌چسباند. `list_attachments()` سه فیلد کمکی اضافه می‌کند:
`correspondence_label`، `correspondence_kind`، `correspondence_letter_no`؛ و در تب مکاتبات
زیر هر نامه فهرست `.corr-file` با برچسب «اسکن» برای فایل‌های `kind='scan'` نمایش داده می‌شود.
`save_stream(..., correspondence_id=...)` و `_attach_files()` این پیوند را می‌سازند.

قواعد پایه:

- `document_package_correspondence.is_active` پرچم نرم‌حذف است؛ تاریخچه پاک نمی‌شود.
- فایل‌ها از مسیر `instance/uploads/packages/<dfc_code>/<uuid>.<ext>` سرو می‌شوند.
- هر افزودن مکاتبه یک رویداد `correspondence_added` در خط زمانی می‌نویسد.

---

## ۲۷. تشخیص موضوع سند (Intake)

صفحهٔ `/work-package/intake` برای وقتی است که **سند کاغذی/اسکن‌شده** به دست کاربر می‌رسد و
او باید سریع بفهمد سند به کدام موضوع موجود تعلق دارد، یا موضوع تازه بسازد.

### ۲۷-۱. جریان سه‌مرحله‌ای

| پنل | کار |
|---|---|
| ۱ — ورودی | فرم `#detect-form`: `dfc_code`، `wp_code`، `letter_no`، `reference_no`، `sender_ref_no`، `automation`، `contract`، `party`، `subject`، `group` |
| ۲ — نتایج | هر موضوع کاندید به‌صورت کارت `button.intake-result` با امتیاز، دلایل تطبیق و دکمهٔ انتخاب |
| ۳ — پیوست | هدف انتخاب می‌شود، فرم `#attach-form` باز می‌شود و سند + اسکن‌ها به آن اضافه می‌گردد |

### ۲۷-۲. خدمات

`services/work_package/wp_intake_service.py`:

| تابع | نقش |
|---|---|
| `detect_subject(**fields)` | برمی‌گرداند `{ok, matches, probes, total, query, error}` |
| `intake_document(package_id=…, payload=…, files=…)` | مکاتبه + پیوست‌ها را روی موضوع موجود درج می‌کند |
| `recent_candidates(limit=8)` | کاندیدهای اخیر برای شروع سریع |
| `form_context()` | دادهٔ آمادهٔ رندر فرم |

`routes/work_package/wp_intake_routes.py` دو مسیر دارد:

- `POST /work-package/intake/detect` → JSON، کد `200` در موفقیت و `400` در خطا
- `POST /work-package/intake/attach` → مکاتبه (+ فایل‌ها) را درج می‌کند

### ۲۷-۳. موتور تطبیق

پنج خانواده قاعده با وزن‌دهی تجمعی:

| گروه | نمونه قاعده | امتیاز |
|---|---|---|
| `_EXACT_RULES` | تطابق کامل `dfc_code`، `wp_code`، `letter_no`، `automation_number` | بالاترین |
| `_SCORES` | وزن هر فیلد در امتیازدهی تجمعی | متغیر |
| `_FUZZY_RULES` | تشابه موضوعی و نام طرف | متوسط |
| `_PROBE_FIELDS` | فیلدهایی که برای تحلیل به سند «کاوش» می‌شوند | — |
| `_FREE_TEXT_COLUMNS` | ستون‌های متنی آزاد برای جستجوی موضوع | — |

هر تطابق با ساختار `{"rule", "label", "value", "score"}` گزارش می‌شود و در کارت به شکل
«برچسب — مقدار» نمایش داده می‌شود (رگرسیون پیشین: `[object Object]` چاپ می‌شد).

> **درس نرمال‌سازی:** موضوع‌های فارسی شامل ZWNJ (`\u200c`) و شکل‌های عربی `ي`/`ك` هستند.
> `_norm()` نویسه‌های عرض‌صفر (`\u200b\u200c\u200d\u200e\u200f\u2060\ufeff`) را حذف،
> ارقام را یکسان و `ي→ی` و `ك→ک` را جایگزین می‌کند و `\s+` را به یک فاصله تبدیل می‌کند.
> در سمت SQL هم `_sql_norm()` همان پاک‌سازی را انجام می‌دهد. بدون این کار
> جستجوی «صورت‌وضعیت» صفر نتیجه می‌داد.

### ۲۷-۴. راهنما و بایگانی

- فرم می‌تواند همزمان چند فایل بگیرد (`attachments[]`، `scan_files[]`، …).
- فایل‌های اسکن با `kind='scan'` ذخیره و در تب مکاتبات با برچسب «اسکن» مشخص می‌شوند.
- اگر موضوع مقصد مرحلهٔ `closed`/`archived`/`cancelled` باشد، امکان درج مکاتبه مسدود است.

---

## 📌 نتیجه‌گیری

این سند مرجع کامل پروژهٔ «پکیج سند» است. هر توسعه‌دهنده یا مدل زبانی که به این پروژه نگاه کند،
با مطالعهٔ این فایل:

- معماری کامل را می‌فهمد،
- می‌داند چه چیزی پیاده شده،
- می‌داند چه چیزی باقی مانده،
- قواعد تاریخ، شماره‌گذاری، SLA و مسیر پیش‌نمایش فایل را می‌داند.

> برای وضعیت دقیق و به‌روز ساختار پروژه (تعداد فایل‌ها، مسیرها، تست‌ها)، `structure-report.md` مرجع است.
> برای اصول عمومی معماری و لایه‌بندی کل برنامه، `docs/DESIGN.md` مرجع است.
