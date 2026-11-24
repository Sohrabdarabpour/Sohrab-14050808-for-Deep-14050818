"""گزارش زمان چرخه پکیج‌های سند."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import role_required
from services.reports.package_report_service import CycleTimeReportService


@reports_bp.route("/package/cycle-time")
@role_required("admin", "manager", "supervisor")
def package_cycle_time_report():
    stage = request.args.get("stage", "all")
    data = CycleTimeReportService.get_report_data(stage=stage)
    return render_template("reports/package_cycle_time.html", **data)
