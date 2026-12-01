"""فهرست مرکزی گزارش‌ها — نقطه‌ی ورود همه‌ی گزارش‌های سیستم."""

from flask import render_template

from routes.reports import reports_bp
from security.decorators import login_required, permission_required

#: دسته‌بندی گزارش‌ها — تنها منبع حقیقت برای صفحه‌ی فهرست
#:
#: هر آیتم: title، desc، endpoint، icon، و به‌صورت اختیاری tag
#: (برچسب کوچک کنار عنوان) و tone (رنگ آیکون کارت).
REPORT_CATALOG = (
    {
        "key": "packages",
        "title": "پکیج‌های سند",
        "desc": "گزارش‌های چرخه‌ی عمر سند: دیرکرد، بار کاری، زمان پردازش و بایگانی.",
        "icon": "fa-folder-tree",
        "tone": "primary",
        "items": (
            {
                "title": "دیرکرد اسناد",
                "desc": "اسنادی که از مهلت پاسخ عبور کرده‌اند، به‌تفکیک شدت تأخیر و مرحله.",
                "endpoint": "reports.package_overdue_report",
                "icon": "fa-clock",
            },
            {
                "title": "بار کاری کارشناسان",
                "desc": "توزیع حجم اسناد در جریان میان کارشناسان و سرپرستان.",
                "endpoint": "reports.package_workload_report",
                "icon": "fa-scale-balanced",
            },
            {
                "title": "زمان چرخه‌ی پردازش",
                "desc": "میانگین زمان سپری‌شده در هر مرحله از چرخه‌ی عمر سند.",
                "endpoint": "reports.package_cycle_time_report",
                "icon": "fa-stopwatch",
            },
            {
                "title": "بایگانی و نگهداری",
                "desc": "اسناد پایانیافته، دلیل بایگانی و مدت نگهداری هر سند.",
                "endpoint": "reports.package_archive_report",
                "icon": "fa-box-archive",
            },
        ),
    },
    {
        "key": "correspondence",
        "title": "مکاتبات موضوع",
        "desc": "گردش نامه‌های هر موضوع: پیرو، رفع نواقص، استعلام نظر و پاسخ نهایی.",
        "icon": "fa-envelope-open-text",
        "tone": "warning",
        "items": (
            {
                "title": "گردش مکاتبات",
                "desc": "حجم و ترکیب نامه‌های هر موضوع به‌تفکیک نوع، جهت و وضعیت.",
                "endpoint": "reports.correspondence_flow_report",
                "icon": "fa-arrow-right-arrow-left",
            },
            {
                "title": "مکاتبات معوق",
                "desc": "نامه‌های بی‌پاسخ و استعلام‌هایی که مهلت پاسخ آن‌ها گذشته است.",
                "endpoint": "reports.correspondence_overdue_report",
                "icon": "fa-hourglass-half",
            },
        ),
    },
    {
        "key": "organization",
        "title": "سازمان و واحدها",
        "desc": "گزارش‌های سطح سازمان: واحدها، عملکرد دپارتمان‌ها و مسئولان رسیدگی.",
        "icon": "fa-building",
        "tone": "info",
        "items": (
            {
                "title": "گزارش واحدها",
                "desc": "تفکیک اسناد به‌ازای هر واحد سازمانی.",
                "endpoint": "reports.units_report",
                "icon": "fa-sitemap",
            },
            {
                "title": "عملکرد دپارتمان‌ها",
                "desc": "روند ماهانه، نرخ تکمیل و رتبه‌بندی عملکرد هر دپارتمان.",
                "endpoint": "reports.department_performance",
                "icon": "fa-chart-line",
            },
            {
                "title": "مسئول رسیدگی",
                "desc": "اسناد به‌تفکیک مسئول پیگیری و وضعیت اقدام.",
                "endpoint": "reports.responsible",
                "icon": "fa-user-check",
            },
        ),
    },
    {
        "key": "parties",
        "title": "طرفین قرارداد",
        "desc": "پیمانکاران، پروژه‌ها و تحلیل تأخیرهای ناشی از طرفین قرارداد.",
        "icon": "fa-handshake",
        "tone": "success",
        "items": (
            {
                "title": "گزارش پیمانکاران",
                "desc": "حجم و وضعیت اسناد هر پیمانکار و سهم آن در تأخیرها.",
                "endpoint": "reports.contractors_report",
                "icon": "fa-helmet-safety",
            },
            {
                "title": "گزارش پروژه‌ها",
                "desc": "اسناد به‌تفکیک پروژه و پیشرفت رسیدگی.",
                "endpoint": "reports.projects_report",
                "icon": "fa-diagram-project",
            },
            {
                "title": "تحلیل تأخیرها",
                "desc": "تحلیل تأخیرها در سطح سازمان و طرفین قرارداد.",
                "endpoint": "reports.delays_report",
                "icon": "fa-triangle-exclamation",
            },
        ),
    },
    {
        "key": "experts",
        "title": "کارشناسان",
        "desc": "عملکرد و حجم کاری کارشناسان رسیدگی‌کننده.",
        "icon": "fa-users-gear",
        "tone": "danger",
        "items": (
            {
                "title": "گزارش کارشناسان",
                "desc": "عملکرد و حجم اسناد هر کارشناس.",
                "endpoint": "reports.experts_report",
                "icon": "fa-user-tie",
            },
        ),
    },
)


@reports_bp.route("/")
@login_required
@permission_required("reports.view")
def reports_index():
    """صفحه‌ی فهرست گزارش‌ها."""
    total = sum(len(group["items"]) for group in REPORT_CATALOG)
    return render_template(
        "reports/index.html",
        catalog=REPORT_CATALOG,
        total_reports=total,
    )
