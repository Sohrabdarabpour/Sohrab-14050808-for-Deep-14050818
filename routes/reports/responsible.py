"""گزارش عملکرد عوامل (کارشناس/سرپرست)."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import login_required, permission_required
from services.reports.package_report_service import ActorReportService


@reports_bp.route("/responsible")
@login_required
@permission_required("reports.view")
def responsible():
    role = request.args.get("role", "all")
    data = ActorReportService.get_report_data(role=role)
    return render_template("reports/responsible.html", **data)
