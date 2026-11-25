"""فهرست مرکزی گزارش‌ها — نقطه‌ی ورود همه‌ی گزارش‌های سیستم."""

from flask import render_template

from routes.reports import reports_bp
from security.decorators import login_required, permission_required

#: دسته‌بندی گزارش‌ها — تنها منبع حقیقت برای صفحه‌ی فهرست
REPORT_CATALOG = (
    {
        "title": "گزارش‌های پکیج سند",
        "icon": "fa-folder-tree",
        "tone": "primary",
        "items": (
            {
                "title": "دیرکرد اسناد",
                "desc": "اسنادی که از مهلت پاسخ عبور کرده‌اند، به‌تفکیک شدت تأخیر.",
                "url": "reports.package_overdue_report",
                "icon": "fa-clock",
            },
            {
                "title": "بار کاری کارشناسان",
                "desc": "توزیع حجم اسناد در جریان میان کارشناسان و سرپرستان.",
                "url": "reports.package_workload_report",
                "icon": "fa-scale-balanced",
            },
            {
                "title": "زمان چرخه‌ی پردازش",
                "desc": "میانگین زمان سپری‌شده در هر مرحله از چرخه‌ی عمر سند.",
                "url": "reports.package_cycle_time_report",
                "icon": "fa-stopwatch",
            },
            {
                "title": "بایگانی و نگهداری",
                "desc": "اسناد پایان‌یافته، دلیل بایگانی و مدت نگهداری هر سند.",
                "url": "reports.package_archive_report",
                "icon": "fa-box-archive",
            },
        ),
    },
    {
        "title": "گزارش‌های سازمانی",
        "icon": "fa-building",
        "tone": "info",
        "items": (
            {
                "title": "وضعیت اسناد",
                "desc": "نمای کلی وضعیت اسناد در واحدهای سازمان.",
                "url": "reports.status_report",
                "icon": "fa-chart-pie",
            },
            {
                "title": "عملکرد واحدها",
                "desc": "مقایسه‌ی عملکرد واحدها بر پایه‌ی حجم و سرعت رسیدگی.",
                "url": "reports.department_performance",
                "icon": "fa-gauge-high",
            },
            {
                "title": "گزارش واحدها",
                "desc": "تفکیک اسناد به‌ازای هر واحد سازمانی.",
                "url": "reports.department_report",
                "icon": "fa-sitemap",
            },
            {
                "title": "گزارش نواحی",
                "desc": "تفکیک اسناد به‌ازای نواحی عملیاتی.",
                "url": "reports.area_report",
                "icon": "fa-map-location-dot",
            },
            {
                "title": "مسئول رسیدگی",
                "desc": "اسناد به‌تفکیک مسئول پیگیری و وضعیت اقدام.",
                "url": "reports.responsible",
                "icon": "fa-user-check",
            },
        ),
    },
    {
        "title": "گزارش‌های طرفین قرارداد",
        "icon": "fa-handshake",
        "tone": "success",
        "items": (
            {
                "title": "گزارش پیمانکاران",
                "desc": "حجم و وضعیت اسناد هر پیمانکار.",
                "url": "reports.contractors_report",
                "icon": "fa-helmet-safety",
            },
            {
                "title": "گزارش پروژه‌ها",
                "desc": "اسناد به‌تفکیک پروژه و پیشرفت رسیدگی.",
                "url": "reports.projects_report",
                "icon": "fa-diagram-project",
            },
            {
                "title": "تأخیرها",
                "desc": "تحلیل تأخیرها در سطح سازمان و طرفین قرارداد.",
                "url": "reports.delays_report",
                "icon": "fa-triangle-exclamation",
            },
        ),
    },
    {
        "title": "گزارش‌های کارشناسان",
        "icon": "fa-users-gear",
        "tone": "warning",
        "items": (
            {
                "title": "گزارش کارشناسان",
                "desc": "عملکرد و حجم اسناد هر کارشناس.",
                "url": "reports.experts_report",
                "icon": "fa-user-tie",
            },
            {
                "title": "گزارش واحدها (تفصیلی)",
                "desc": "نمای تفصیلی اسناد هر واحد.",
                "url": "reports.units_report",
                "icon": "fa-list-check",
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
