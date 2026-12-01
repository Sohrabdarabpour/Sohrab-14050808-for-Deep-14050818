"""فهرست مجوزهای سیستم — منبع واحد حقیقت.

هر دسترسی در سیستم دقیقاً یک شناسه‌ی متنی دارد و در اینجا با عنوان
فارسی، گروه و توضیح ثبت می‌شود. صفحات تعریف نقش و تخصیص نقش هر دو
از همین فهرست ساخته می‌شوند تا مجوزی از قلم نیفتد.
"""

# ────────────────────────────────────────────────────────────
# گروه‌های مجوز — ترتیب نمایش در صفحه‌ی تعریف نقش
# ────────────────────────────────────────────────────────────
GROUP_LABELS = {
    "work_package": "پکیج‌های سند",
    "documents": "اسناد و بایگانی",
    "data": "داده‌های پایه",
    "reports": "گزارش‌ها",
    "system": "مدیریت سیستم",
}

GROUP_ICONS = {
    "work_package": "fa-solid fa-folder-tree",
    "documents": "fa-solid fa-file-lines",
    "data": "fa-solid fa-database",
    "reports": "fa-solid fa-chart-line",
    "system": "fa-solid fa-gears",
}

# ────────────────────────────────────────────────────────────
# مجوزها — (کد، عنوان، گروه، توضیح)
# ────────────────────────────────────────────────────────────
PERMISSIONS = [
    # ── پکیج‌های سند ──
    ("wp.view.own",
     "مشاهده کارهای ارجاع‌شده به خود",
     "work_package",
     "فقط پکیج‌های سندی که به کاربر ارجاع شده یا خودش ثبت کرده است"),
    ("wp.view.department",
     "مشاهده کارهای هم‌دپارتمان",
     "work_package",
     "علاوه بر کارهای خود، پکیج‌های هم‌کارشناسان همان دپارتمان"),
    ("wp.view.all",
     "مشاهده همه پکیج‌ها",
     "work_package",
     "دیدن تمام پکیج‌های سند بدون محدودیت"),
    ("wp.create",
     "ثبت پکیج جدید",
     "work_package",
     "دسترسی به فرم ثبت پکیج سند جدید"),
    ("wp.edit",
     "ویرایش پکیج",
     "work_package",
     "ویرایش اطلاعات پکیج و تغییر مرحله"),
    ("wp.assign",
     "ارجاع به دیگران",
     "work_package",
     "ارجاع پکیج به کارشناسان دیگر یا دپارتمان‌ها"),
    ("wp.close",
     "بستن و مختومه کردن",
     "work_package",
     "بستن پکیج، ثبت پاسخ و پایان دادن به چرخه"),
    ("wp.archive",
     "بایگانی پکیج",
     "work_package",
     "انتقال پکیج‌های مختومه به بایگانی"),
    ("wp.reopen",
     "بازگشایی پکیج",
     "work_package",
     "بازگرداندن پکیج بایگانی‌شده به جریان"),
    ("wp.delete",
     "حذف پکیج",
     "work_package",
     "حذف کامل پکیج سند از سیستم"),
    ("wp.bulk",
     "عملیات گروهی",
     "work_package",
     "اجرای عملیات دسته‌ای روی چند پکیج هم‌زمان"),
    ("wp.export",
     "خروجی اکسل و چاپ",
     "work_package",
     "گرفتن خروجی اکسل، نسخه‌ی چاپی و برچسب DFC"),
    ("wp.alarms",
     "مشاهده هشدارها",
     "work_package",
     "دیدن صفحه‌ی هشدارهای پکیج‌های سند"),
    ("wp.manage_stages",
     "مدیریت مراحل سند",
     "work_package",
     "افزودن، ویرایش، حذف و جابه‌جایی مراحل چرخه‌ی عمر سند و گراف انتقال"),

    # ── اسناد ──
    ("docs.view",
     "مشاهده اسناد",
     "documents",
     "دیدن جزئیات و پیوست‌های اسناد"),
    ("docs.search",
     "جستجوی پیشرفته",
     "documents",
     "استفاده از صفحه‌ی جستجوی پیشرفته اسناد"),
    ("docs.groups",
     "مدیریت گروه‌های سند",
     "documents",
     "تعریف و ویرایش گروه و زیرگروه اسناد"),
    ("docs.assign",
     "ارجاع اسناد",
     "documents",
     "ارجاع اسناد به کاربران دیگر"),

    # ── داده‌های پایه ──
    ("data.departments",
     "مدیریت دپارتمان‌ها",
     "data",
     "افزودن، ویرایش و حذف دپارتمان‌ها"),
    ("data.contractors",
     "مدیریت پیمانکاران",
     "data",
     "افزودن، ویرایش و حذف پیمانکاران"),
    ("data.contract_types",
     "مدیریت انواع قرارداد",
     "data",
     "تعریف انواع قرارداد"),
    ("data.calendar",
     "مدیریت تقویم کاری",
     "data",
     "تعریف تعطیلات و رویدادهای تقویم"),

    # ── گزارش‌ها ──
    ("reports.view",
     "مشاهده گزارش‌ها",
     "reports",
     "دسترسی به گزارش‌های وضعیت اسناد"),
    ("reports.export",
     "خروجی گزارش",
     "reports",
     "گرفتن خروجی از گزارش‌ها"),

    # ── مدیریت سیستم ──
    ("system.users",
     "مدیریت کاربران",
     "system",
     "افزودن، ویرایش و غیرفعال‌سازی کاربران"),
    ("system.users.manage",
     "ویرایش و حذف کاربران",
     "system",
     "تغییر نقش، حذف کاربر و ورود گروهی کاربران"),
    ("system.roles",
     "مدیریت نقش‌ها",
     "system",
     "تعریف نقش و تخصیص آن به کاربران"),
    ("system.assistant",
     "دستیار هوشمند — مدیریت",
     "system",
     "دسترسی مدیریتی به تنظیمات دستیار هوشمند"),
]

#: نگاشت سریع کد → عنوان
PERMISSION_LABELS = {code: title for code, title, _g, _d in PERMISSIONS}

#: نگاشت سریع کد → گروه
PERMISSION_GROUPS = {code: group for code, _t, group, _d in PERMISSIONS}

#: همه‌ی کدهای مجاز
ALL_PERMISSIONS = tuple(code for code, _t, _g, _d in PERMISSIONS)


def grouped_permissions():
    """مجوزها به تفکیک گروه برای ساخت ماتریس تعریف نقش."""
    result = []
    for group, label in GROUP_LABELS.items():
        items = [
            {"code": code, "title": title, "description": desc}
            for code, title, g, desc in PERMISSIONS
            if g == group
        ]
        if not items:
            continue
        result.append({
            "code": group,
            "label": label,
            "icon": GROUP_ICONS.get(group, "fa-solid fa-circle"),
            "items": items,
        })
    return result


def sanitize(codes):
    """حذف کدهای ناشناخته از فهرست مجوزها."""
    if not codes:
        return []
    return [c for c in codes if c in PERMISSION_LABELS]


__all__ = [
    "GROUP_LABELS",
    "GROUP_ICONS",
    "PERMISSIONS",
    "PERMISSION_LABELS",
    "PERMISSION_GROUPS",
    "ALL_PERMISSIONS",
    "grouped_permissions",
    "sanitize",
]
