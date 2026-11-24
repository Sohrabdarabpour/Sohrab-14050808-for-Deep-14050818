"""گزارش عملکرد عوامل (کارشناس/سرپرست)."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import role_required
from services.reports.package_report_service import ActorReportService


@reports_bp.route("/responsible")
@role_required("admin", "manager", "supervisor")
def responsible():
    role = request.args.get("role", "all")
    data = ActorReportService.get_report_data(role=role)
    return render_template("reports/responsible.html", **data)
