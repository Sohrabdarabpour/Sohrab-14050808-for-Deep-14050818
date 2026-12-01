"""گزارش تحلیل عملکرد دپارتمان‌ها — تغذیه از document_packages."""

from flask import jsonify, render_template, request

from routes.reports import reports_bp
from security.decorators import login_required, permission_required
from services.departments.department_performance_service import (
    DepartmentPerformanceService,
)


def _normalize_int(value):
    """ورودی رو به int یا None تبدیل می‌کنه (all/خالی → None)."""
    if value in (None, "", "all"):
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def _normalize_year(value):
    """سال رو نرمال می‌کنه (all/خالی → 'all')."""
    if value in (None, "", "all"):
        return "all"
    return str(value)


def _collect(year, department_id, area_id):
    """داده‌های کامل صفحه رو جمع می‌کنه."""
    data = DepartmentPerformanceService.get_dashboard_data(
        year=year,
        department_id=department_id,
        area_id=area_id,
    )
    data["monthly_per_department"] = (
        DepartmentPerformanceService.get_monthly_per_department(
            year=year,
            department_id=department_id,
            area_id=area_id,
        )
    )
    return data


@reports_bp.route("/department-performance")
@login_required
@permission_required("reports.view")
def department_performance():
    """صفحه تحلیل عملکرد دپارتمان‌ها."""
    year = _normalize_year(request.args.get("year"))
    department_id = _normalize_int(request.args.get("department_id"))
    area_id = _normalize_int(request.args.get("area_id"))

    return render_template(
        "reports/department_performance.html",
        **_collect(year, department_id, area_id)
    )


@reports_bp.route("/department-performance/data.json")
@login_required
@permission_required("reports.view")
def department_performance_data():
    """داده‌های صفحه به صورت JSON برای تغییر فیلتر بدون رفرش."""
    year = _normalize_year(request.args.get("year"))
    department_id = _normalize_int(request.args.get("department_id"))
    area_id = _normalize_int(request.args.get("area_id"))

    return jsonify(_collect(year, department_id, area_id))
