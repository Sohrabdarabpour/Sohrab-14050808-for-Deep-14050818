"""کشف خودکار صفحه‌ها از روی نقشه‌ی مسیرهای برنامه.

مسئله‌ای که این ماژول حل می‌کند:
    فهرست صفحه‌ها در ``security.pages`` دستی نگه‌داری می‌شد. با اضافه شدن
    یک صفحه‌ی جدید در حین توسعه، باید یادمان می‌ماند که آن را در آن فهرست
    هم ثبت کنیم؛ وگرنه صفحه در فرم «چه نقشی چه صفحه‌ای را ببیند» ظاهر
    نمی‌شد و نگهبان هم آن را نمی‌شناخت. با حذف یک صفحه هم کد مرده در
    فهرست باقی می‌ماند.

راه‌حل — سه لایه:
    ۱. **صفحه‌های دستی** (``security.pages.PAGES``): جایی که گروه، عنوان،
       آیکون و مجوز دقیق را خودمان تعیین کرده‌ایم. همیشه اولویت دارد.
    ۲. **کشف در سطح بلوپرینت**: اگر بلوپرینتی وجود داشته باشد که هیچ
       صفحه‌ی دستی ندارد، یک صفحه‌ی خودکار برایش ساخته می‌شود تا در فرم
       نقش دیده شود.
    ۳. **اتصال در سطح endpoint**: اگر صفحه‌ی جدیدی به یک بلوپرینت شناخته‌شده
       اضافه شود، خودکار به همان صفحه‌ی آن بلوپرینت وصل می‌شود.

نتیجه:
    صفحه اضافه شود → خودکار ظاهر می‌شود.
    صفحه حذف شود → خودکار ناپدید می‌شود.
    هیچ فهرستی برای همگام نگه‌داشتن وجود ندارد.
"""

# ────────────────────────────────────────────────────────────
# بلوپرینت‌هایی که هرگز صفحه‌ی مستقل نمی‌شوند
# ────────────────────────────────────────────────────────────
SKIP_BLUEPRINTS = frozenset({
    "static",   # فایل‌های ایستا
    "auth",     # ورود/خروج — پیش از نشست
    "main",     # ریشه (تغییرمسیر) و صفحه‌ی عدم دسترسی — صفحه‌ی نقش‌پذیر نیستند
})

# ────────────────────────────────────────────────────────────
# نشانه‌های endpointهای «کمکی» — صفحه نیستند، هرگز مسدود نمی‌شوند
# (شمارنده، dropdown، JSON، نمودار، خروجی فایل، سلامت سرویس)
# ────────────────────────────────────────────────────────────
AUX_ENDPOINT_MARKERS = (
    "_api", "_json", "_data", "_count", "_stats", "_health",
    "_ping", "_list", "_dropdown", "_suggestions", "_options",
    "_export", "export_", "_for_forward", "_search_", "_preview",
    "_download", "_lookup", "_autocomplete", "_chart", "_check",
    "_bulk", "_import", "_template", "_status_json", "_online",
)

# ────────────────────────────────────────────────────────────
# عنوان، گروه و آیکون بلوپرینت‌های شناخته‌شده
# (برای بلوپرینت ناشناخته، نامش به‌صورت خودکار زیباسازی می‌شود)
# ────────────────────────────────────────────────────────────
BLUEPRINT_TITLES = {
    "inbox": "کارتابل",
    "notifications": "اعلان‌ها",
    "assistant": "دستیار هوشمند",
    "search": "جستجو",
    "document_group": "گروه‌های سند",
    "reports": "گزارش‌ها",
    "departments": "دپارتمان‌ها",
    "panel": "مدیریت کاربران",
    "profile": "پروفایل",
    "projects": "پروژه‌ها",
    "contractors": "پیمانکاران",
    "contract_types": "انواع قرارداد",
    "project_roles": "نقش‌های پروژه",
    "roles": "نقش‌ها",
    "workflow": "گردش کار",
    "work_package": "پکیج‌های سند",
    "calendar": "تقویم کاری",
    "main": "صفحه اصلی",
}

BLUEPRINT_ICONS = {
    "inbox": "fa-solid fa-inbox",
    "notifications": "fa-solid fa-bell",
    "assistant": "fa-solid fa-robot",
    "search": "fa-solid fa-magnifying-glass",
    "document_group": "fa-solid fa-layer-group",
    "reports": "fa-solid fa-chart-pie",
    "departments": "fa-solid fa-building",
    "panel": "fa-solid fa-users-gear",
    "profile": "fa-solid fa-user",
    "projects": "fa-solid fa-diagram-project",
    "contractors": "fa-solid fa-helmet-safety",
    "contract_types": "fa-solid fa-file-signature",
    "project_roles": "fa-solid fa-user-tag",
    "roles": "fa-solid fa-shield-halved",
    "workflow": "fa-solid fa-diagram-successor",
    "work_package": "fa-solid fa-folder-tree",
    "calendar": "fa-solid fa-calendar-days",
    "main": "fa-solid fa-house",
}

#: گروه پیش‌فرض وقتی از نام بلوپرینت قابل حدس نیست
DEFAULT_GROUP = "system"

#: حدس گروه از روی نام بلوپرینت (اولین تطابق برنده است)
GROUP_HINTS = (
    ("report", "reports"),
    ("work_package", "work_package"),
    ("wp_", "work_package"),
    ("document", "documents"),
    ("docs", "documents"),
    ("search", "documents"),
    ("contract", "data"),
    ("project", "data"),
    ("department", "data"),
    ("area", "data"),
    ("calendar", "data"),
    ("role", "system"),
    ("panel", "system"),
    ("user", "system"),
    ("permission", "system"),
    ("setting", "system"),
    ("inbox", "main"),
    ("notification", "main"),
    ("assistant", "main"),
    ("main", "main"),
    ("profile", "account"),
    ("workflow", "account"),
    ("account", "account"),
)

DEFAULT_ICON = "fa-solid fa-circle"


def _blueprint_of(endpoint):
    """نام بلوپرینت یک endpoint (بخش پیش از اولین نقطه)."""
    return endpoint.split(".", 1)[0] if endpoint else ""


def is_auxiliary(endpoint):
    """آیا این endpoint یک صفحه‌ی واقعی است یا فقط یک سرویس کمکی؟

    endpointهای کمکی (JSON، شمارنده، dropdown، خروجی فایل) صفحه نیستند و
    نباید در فهرست صفحات یا زیر نگهبان بروند.
    """
    if not endpoint:
        return True
    name = endpoint.rsplit(".", 1)[-1].lower()
    if name.startswith("_"):
        return True
    return any(marker in name for marker in AUX_ENDPOINT_MARKERS)


def guess_group(blueprint):
    """گروه صفحه از روی نام بلوپرینت."""
    lowered = blueprint.lower()
    for hint, group in GROUP_HINTS:
        if hint in lowered:
            return group
    return DEFAULT_GROUP


def prettify_name(blueprint):
    """نام خوانا برای بلوپرینتی که عنوان فارسی ندارد."""
    words = blueprint.replace("_", " ").replace("-", " ").split()
    return " ".join(w.capitalize() for w in words) or blueprint


def blueprint_title(blueprint):
    """عنوان فارسی بلوپرینت با بازگشت خودکار."""
    return BLUEPRINT_TITLES.get(blueprint) or prettify_name(blueprint)


def blueprint_icon(blueprint):
    """آیکون بلوپرینت با بازگشت خودکار."""
    return BLUEPRINT_ICONS.get(blueprint, DEFAULT_ICON)


def discover_pages(app, curated_blueprints=()):
    """صفحه‌های تازه را از روی ``app.url_map`` پیدا می‌کند.

    :param curated_blueprints: بلوپرینت‌هایی که از قبل صفحه‌ی دستی دارند؛
        برای آن‌ها صفحه‌ی تازه ساخته نمی‌شود.
    :return: فهرست چندتایی‌های هم‌شکل ``PAGES`` برای صفحه‌های کشف‌شده
    """
    known = set(curated_blueprints)

    # بلوپرینت → endpointهای صفحه‌ای (کمکی‌ها حذف می‌شوند)
    found = {}
    for rule in app.url_map.iter_rules():
        if "GET" not in rule.methods:
            continue
        endpoint = rule.endpoint
        blueprint = _blueprint_of(endpoint)
        if not blueprint or blueprint in SKIP_BLUEPRINTS or blueprint in known:
            continue
        if is_auxiliary(endpoint):
            continue
        found.setdefault(blueprint, []).append(endpoint)

    pages = []
    for blueprint in sorted(found):
        pages.append((
            blueprint,                                  # کد صفحه = نام بلوپرینت
            blueprint_title(blueprint),                 # عنوان فارسی
            guess_group(blueprint),                     # گروه
            blueprint_icon(blueprint),                  # آیکون
            None,                                       # مجوز: از فهرست صفحات کنترل می‌شود
            sorted(set(found[blueprint])),              # endpointها
            False,                                      # همیشه‌باز نیست
        ))
    return pages


__all__ = [
    "SKIP_BLUEPRINTS",
    "AUX_ENDPOINT_MARKERS",
    "BLUEPRINT_TITLES",
    "BLUEPRINT_ICONS",
    "is_auxiliary",
    "guess_group",
    "blueprint_title",
    "blueprint_icon",
    "discover_pages",
]
