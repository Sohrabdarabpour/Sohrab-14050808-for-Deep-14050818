"""فهرست صفحات سیستم — منبع واحد حقیقت برای «چه نقشی چه صفحه‌ای را ببیند».

هر صفحه‌ی قابل مشاهده در سیستم دقیقاً یک شناسه‌ی متنی دارد و در اینجا با
عنوان فارسی، گروه و آیکون ثبت می‌شود. سه مصرف‌کننده از همین فهرست
استفاده می‌کنند تا هیچ‌گاه از هم جدا نیفتند:

۱. صفحه‌ی «تعریف نقش» — چک‌باکس‌های تب «صفحات قابل مشاهده»
۲. سایدبار — نمایش/پنهان‌سازی هر آیتم منو
۳. نگهبان سراسری درخواست‌ها — جلوگیری از تایپ مستقیم آدرس

قاعده‌ی دسترسی (مهم):
    اگر نقشی فهرست ``pages`` غیرخالی داشته باشد، همان دقیقاً تعیین می‌کند
    کاربر چه صفحاتی را می‌بیند. اگر خالی/تهی باشد، صفحات به‌صورت خودکار
    از روی مجوزهای نقش استنتاج می‌شوند (رفتار سازگار با گذشته).
    صفحاتی که ``always_visible`` دارند همیشه باز هستند تا هیچ کاربری با
    محیط کاملاً خالی روبه‌رو نشود.

★ همگام‌سازی خودکار با کد:
    فهرست ``PAGES`` فقط صفحه‌هایی را دارد که گروه/عنوان/مجوز دقیق برایشان
    تعیین کرده‌ایم. صفحه‌های تازه‌ای که در حین توسعه اضافه می‌شوند به‌صورت
    خودکار از روی ``app.url_map`` کشف می‌شوند (``security.page_registry``)،
    پس نه صفحه‌ای از قلم می‌افتد و نه صفحه‌ی حذف‌شده در فهرست می‌ماند.
    برای فعال‌سازی این همگام‌سازی، ``sync_with_app(app)`` هنگام ساخت
    برنامه صدا زده می‌شود.
"""

# ────────────────────────────────────────────────────────────
# گروه‌های صفحه — ترتیب نمایش در فرم تعریف نقش
# ────────────────────────────────────────────────────────────
PAGE_GROUPS = {
    "main": "صفحات اصلی",
    "work_package": "پکیج‌های سند",
    "documents": "اسناد و بایگانی",
    "reports": "گزارش‌ها",
    "data": "داده‌های پایه",
    "system": "مدیریت سیستم",
    "account": "حساب کاربری",
}

PAGE_GROUP_ICONS = {
    "main": "fa-solid fa-house",
    "work_package": "fa-solid fa-folder-tree",
    "documents": "fa-solid fa-file-lines",
    "reports": "fa-solid fa-chart-line",
    "data": "fa-solid fa-database",
    "system": "fa-solid fa-gears",
    "account": "fa-solid fa-user",
}

# ────────────────────────────────────────────────────────────
# صفحات — (کد، عنوان، گروه، آیکون، مجوز، endpointها، همیشه‌باز)
#
# «مجوز» = مجوزی که این صفحه را به‌صورت خودکار باز می‌کند. اگر چندتایی
#   باشد، داشتن **هر یک** کافی است (مثلاً wp.view.all هم لیست را باز می‌کند).
# «endpointها» = نام دقیق endpoint یا پیشوندی که به «.» ختم می‌شود.
# ────────────────────────────────────────────────────────────
PAGES = [
    # ── صفحات اصلی ──
    ("inbox",
     "کارتابل من",
     "main", "fa-solid fa-inbox",
     None,
     ["inbox."],
     True),
    ("notifications",
     "اعلان‌ها",
     "main", "fa-solid fa-bell",
     None,
     ["notifications.list_notifications", "notifications.click"],
     True),
    ("assistant",
     "دستیار هوشمند",
     "main", "fa-solid fa-robot",
     None,
     ["assistant.index", "assistant.history", "assistant.document_details"],
     True),

    # ── پکیج‌های سند ──
    ("wp_list",
     "لیست پکیج‌ها",
     "work_package", "fa-solid fa-list",
     ("wp.view.own", "wp.view.department", "wp.view.all"),
     ["work_package.list_packages"],
     False),
    ("wp_detail",
     "جزئیات پکیج سند",
     "work_package", "fa-solid fa-file-circle-check",
     ("wp.view.own", "wp.view.department", "wp.view.all"),
     ["work_package.view", "work_package.download_attachment",
      "work_package.preview_attachment", "work_package.list_attachments_json",
      "work_package.get_wps_api"],
     False),
    ("wp_new",
     "ثبت پکیج جدید",
     "work_package", "fa-solid fa-plus-circle",
     "wp.create",
     ["work_package.new_package"],
     False),
    ("wp_intake",
     "تشخیص موضوع سند",
     "work_package", "fa-solid fa-magnifying-glass-chart",
     "wp.create",
     ["work_package.intake", "work_package.intake_detect",
      "work_package.intake_attach"],
     False),
    ("wp_alarms",
     "هشدارها",
     "work_package", "fa-solid fa-bell-concierge",
     ("wp.alarms", "wp.view.own", "wp.view.all"),
     ["work_package.alarms", "work_package.alarms_count"],
     False),
    ("wp_export",
     "خروجی اکسل و چاپ",
     "work_package", "fa-solid fa-file-export",
     ("wp.export", "wp.view.own", "wp.view.all"),
     ["work_package.export_excel", "work_package.print_list",
      "work_package.print_label"],
     False),
    ("wp_stages",
     "مدیریت مراحل سند",
     "work_package", "fa-solid fa-diagram-project",
     "wp.manage_stages",
     ["work_package.stage_manager"],
     False),

    # ── اسناد و بایگانی ──
    ("search",
     "جستجوی پیشرفته",
     "documents", "fa-solid fa-magnifying-glass-chart",
     "docs.search",
     ["search."],
     False),
    ("doc_groups",
     "گروه‌های سند",
     "documents", "fa-solid fa-layer-group",
     "docs.groups",
     ["document_group."],
     False),

    # ── گزارش‌ها ──
    ("reports_hub",
     "مرکز گزارش‌ها",
     "reports", "fa-solid fa-chart-pie",
     "reports.view",
     ["reports.reports_index"],
     False),
    ("report_units",
     "گزارش واحدها",
     "reports", "fa-solid fa-building",
     "reports.view",
     ["reports.units_report"],
     False),
    ("report_experts",
     "گزارش کارشناسان",
     "reports", "fa-solid fa-user-tie",
     "reports.view",
     ["reports.experts_report"],
     False),
    ("report_projects",
     "گزارش پروژه‌ها",
     "reports", "fa-solid fa-diagram-project",
     "reports.view",
     ["reports.projects_report"],
     False),
    ("report_contractors",
     "گزارش پیمانکاران",
     "reports", "fa-solid fa-helmet-safety",
     "reports.view",
     ["reports.contractors_report"],
     False),
    ("report_delays",
     "اسناد دیرکرد",
     "reports", "fa-solid fa-hourglass-end",
     "reports.view",
     ["reports.delays_report"],
     False),
    ("report_dept_perf",
     "تحلیل عملکرد دپارتمان‌ها",
     "reports", "fa-solid fa-chart-column",
     "reports.view",
     ["reports.department_performance", "reports.department_performance_data"],
     False),
    ("report_responsible",
     "گزارش مسئول رسیدگی",
     "reports", "fa-solid fa-user-check",
     "reports.view",
     ["reports.responsible"],
     False),
    ("report_overdue",
     "گزارش دیرکرد پکیج‌ها",
     "reports", "fa-solid fa-clock-rotate-left",
     "reports.view",
     ["reports.package_overdue_report"],
     False),
    ("report_corr_flow",
     "گردش مکاتبات موضوع",
     "reports", "fa-solid fa-arrow-right-arrow-left",
     "reports.view",
     ["reports.correspondence_flow_report"],
     False),
    ("report_corr_overdue",
     "مکاتبات معوق",
     "reports", "fa-solid fa-hourglass-half",
     "reports.view",
     ["reports.correspondence_overdue_report"],
     False),
    ("report_workload",
     "بار کاری کارشناسان",
     "reports", "fa-solid fa-scale-balanced",
     "reports.view",
     ["reports.package_workload_report"],
     False),
    ("report_cycle",
     "زمان چرخه",
     "reports", "fa-solid fa-arrows-spin",
     "reports.view",
     ["reports.package_cycle_time_report"],
     False),
    ("report_archive",
     "گزارش بایگانی و نگهداری",
     "reports", "fa-solid fa-box-archive",
     "reports.view",
     ["reports.package_archive_report"],
     False),

    # ── داده‌های پایه ──
    ("contractors",
     "مدیریت پیمانکاران",
     "data", "fa-solid fa-helmet-safety",
     "data.contractors",
     ["contractors."],
     False),
    ("projects",
     "مدیریت پروژه‌ها",
     "data", "fa-solid fa-diagram-project",
     "data.departments",
     ["projects."],
     False),
    ("contract_types",
     "انواع قرارداد",
     "data", "fa-solid fa-file-contract",
     "data.contract_types",
     ["contract_types."],
     False),
    ("departments",
     "دپارتمان‌ها",
     "data", "fa-solid fa-sitemap",
     "data.departments",
     ["departments.department_list", "departments.add_department",
      "departments.edit_department", "departments.delete_department"],
     False),
    ("calendar",
     "تقویم کاری",
     "data", "fa-solid fa-calendar-days",
     "data.calendar",
     ["calendar."],
     False),

    # ── مدیریت سیستم ──
    ("project_roles",
     "نقش‌های پروژه",
     "system", "fa-solid fa-users-gear",
     "system.roles",
     ["project_roles."],
     False),
    ("roles",
     "تعریف نقش",
     "system", "fa-solid fa-key",
     "system.roles",
     ["roles.list_roles", "roles.add_role", "roles.edit_role",
      "roles.delete_role", "roles.toggle_role"],
     False),
    ("roles_assign",
     "تخصیص نقش",
     "system", "fa-solid fa-user-check",
     "system.roles",
     ["roles.assign_roles", "roles.save_user_roles",
      "roles.bulk_assign", "roles.remove_user_role"],
     False),
    ("users",
     "مدیریت کاربران",
     "system", "fa-solid fa-user-shield",
     "system.users",
     ["panel.users", "panel.add_user", "panel.edit_user",
      "panel.user_detail", "panel.delete_user", "panel.users_export_excel",
      "panel.users_import_template", "panel.users_online_status",
      "panel.panel", "panel.change_user_role"],
     False),

    # ── حساب کاربری ──
    ("profile",
     "پروفایل من",
     "account", "fa-solid fa-user-circle",
     None,
     ["profile."],
     True),
]

# ────────────────────────────────────────────────────────────
# ★ ثبت پویا — فهرست دستی + صفحه‌های کشف‌شده از کد
#
# ``PAGES`` بالا فقط جایی است که گروه/عنوان/مجوز دقیق را تعیین کرده‌ایم.
# بقیه‌ی صفحه‌ها هنگام ساخت برنامه از ``app.url_map`` کشف و به همین
# فهرست اضافه می‌شوند تا فرم نقش و نگهبان هر دو خودکار هم‌گام بمانند.
# ────────────────────────────────────────────────────────────
CURATED_PAGES = tuple(PAGES)

#: بلوپرینت‌هایی که صفحه‌ی دستی دارند (بقیه کشف می‌شوند)
CURATED_BLUEPRINTS = frozenset(
    ep.split(".", 1)[0]
    for _c, _t, _g, _i, _p, endpoints, _a in PAGES
    for ep in endpoints
)

#: صفحه‌های کشف‌شده که پس از sync پر می‌شود
_DISCOVERED = ()

#: نگاشت‌های سریع — پس از sync بازسازی می‌شوند
PAGE_CODES = ()
PAGE_LABELS = {}
PAGE_GROUP_OF = {}
PAGE_ICONS = {}
PAGE_PERMISSION = {}
ALWAYS_VISIBLE = ()

_ENDPOINT_EXACT = {}
_ENDPOINT_PREFIXES = []


def _rebuild():
    """بازسازی همه‌ی نگاشت‌ها از CURATED_PAGES + صفحه‌های کشف‌شده."""
    global PAGE_CODES, PAGE_LABELS, PAGE_GROUP_OF, PAGE_ICONS
    global PAGE_PERMISSION, ALWAYS_VISIBLE
    global _ENDPOINT_EXACT, _ENDPOINT_PREFIXES

    # صفحه‌ی دستی همیشه بر صفحه‌ی کشف‌شده اولویت دارد
    curated_codes = {p[0] for p in CURATED_PAGES}
    merged = list(CURATED_PAGES) + [
        p for p in _DISCOVERED if p[0] not in curated_codes
    ]

    PAGE_CODES = tuple(p[0] for p in merged)
    PAGE_LABELS = {p[0]: p[1] for p in merged}
    PAGE_GROUP_OF = {p[0]: p[2] for p in merged}
    PAGE_ICONS = {p[0]: p[3] for p in merged}
    PAGE_PERMISSION = {p[0]: p[4] for p in merged}
    ALWAYS_VISIBLE = tuple(p[0] for p in merged if p[6])

    exact = {}
    prefixes = []
    for code, _title, _g, _i, _perm, endpoints, _always in merged:
        for ep in endpoints:
            if ep.endswith("."):
                prefixes.append((ep, code))
            else:
                # صفحه‌ی دستی اول می‌آید، پس بازنویسی نمی‌شود
                exact.setdefault(ep, code)
    prefixes.sort(key=lambda x: len(x[0]), reverse=True)
    _ENDPOINT_EXACT = exact
    _ENDPOINT_PREFIXES = prefixes


_rebuild()


def sync_with_app(app):
    """صفحه‌های تازه را از روی ``app.url_map`` کشف و ثبت می‌کند.

    این تابع هنگام ساخت برنامه صدا زده می‌شود. اگر توسعه‌دهنده صفحه‌ی
    جدیدی اضافه کند و آن را در ``PAGES`` ثبت نکند، صفحه باز هم در فرم
    «چه نقشی چه صفحه‌ای را ببیند» ظاهر می‌شود. صفحه‌ی حذف‌شده هم خودکار
    از فهرست می‌افتد.

    :return: فهرست کد صفحه‌های تازه‌کشف‌شده
    """
    global _DISCOVERED

    from security.page_registry import discover_pages

    _DISCOVERED = tuple(discover_pages(app, CURATED_BLUEPRINTS))
    _rebuild()
    return [p[0] for p in _DISCOVERED]


def discovered_page_codes():
    """کد صفحه‌هایی که خودکار کشف شده‌اند (نه دستی)."""
    return tuple(p[0] for p in _DISCOVERED)


def page_for_endpoint(endpoint):
    """کد صفحه‌ای که این endpoint به آن تعلق دارد، یا None."""
    if not endpoint:
        return None
    code = _ENDPOINT_EXACT.get(endpoint)
    if code:
        return code
    for prefix, code in _ENDPOINT_PREFIXES:
        if endpoint.startswith(prefix):
            return code
    return None


def _permission_text(perm):
    """نمایش متنی مجوز یک صفحه (برای راهنمای فرم نقش)."""
    if not perm:
        return ""
    if isinstance(perm, str):
        return perm
    return " یا ".join(perm)


def pages_for_permissions(permissions):
    """صفحه‌هایی که با داشتن این مجوزها به‌صورت خودکار باز می‌شوند."""
    if not permissions:
        return set(ALWAYS_VISIBLE)
    held = set(permissions)
    result = set(ALWAYS_VISIBLE)
    for code in PAGE_CODES:
        perm = PAGE_PERMISSION.get(code)
        if not perm:
            continue
        needed = (perm,) if isinstance(perm, str) else tuple(perm)
        if held.intersection(needed):
            result.add(code)
    return result


def all_pages():
    """همه‌ی صفحه‌ها — دستی + کشف‌شده (پس از sync)."""
    curated_codes = {p[0] for p in CURATED_PAGES}
    return tuple(CURATED_PAGES) + tuple(
        p for p in _DISCOVERED if p[0] not in curated_codes
    )


def grouped_pages(selected=None):
    """صفحه‌ها به تفکیک گروه برای ساخت ماتریس تعریف نقش."""
    chosen = set(selected or ())
    result = []
    for group, label in PAGE_GROUPS.items():
        items = [
            {
                "code": p[0],
                "title": p[1],
                "icon": p[3],
                "permission": _permission_text(p[4]),
                "always": p[6],
                "checked": p[0] in chosen or p[6],
            }
            for p in all_pages()
            if p[2] == group
        ]
        if not items:
            continue
        result.append({
            "code": group,
            "label": label,
            "icon": PAGE_GROUP_ICONS.get(group, "fa-solid fa-circle"),
            "items": items,
        })
    return result


def sanitize_pages(codes):
    """حذف کدهای ناشناخته از فهرست صفحات."""
    if not codes:
        return []
    seen = []
    for code in codes:
        if code in PAGE_LABELS and code not in seen:
            seen.append(code)
    return seen


__all__ = [
    "PAGE_GROUPS",
    "PAGE_GROUP_ICONS",
    "PAGES",
    "CURATED_PAGES",
    "CURATED_BLUEPRINTS",
    "PAGE_CODES",
    "PAGE_LABELS",
    "PAGE_GROUP_OF",
    "PAGE_ICONS",
    "PAGE_PERMISSION",
    "ALWAYS_VISIBLE",
    "all_pages",
    "sync_with_app",
    "discovered_page_codes",
    "page_for_endpoint",
    "pages_for_permissions",
    "grouped_pages",
    "sanitize_pages",
]
