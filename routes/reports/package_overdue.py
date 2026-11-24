"""گزارش دیرکرد پکیج‌های سند."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import role_required
from services.reports.package_report_service import OverdueReportService


@reports_bp.route("/package/overdue")
@role_required("admin", "manager", "supervisor")
def package_overdue_report():
    stage = request.args.get("stage", "all")
    severity = request.args.get("severity", "all")
    data = OverdueReportService.get_report_data(stage=stage, severity=severity)
    return render_template("reports/package_overdue.html", **data)
