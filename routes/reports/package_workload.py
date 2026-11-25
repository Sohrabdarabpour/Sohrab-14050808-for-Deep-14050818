"""گزارش بار کاری کارشناسان و سرپرستان."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import login_required, permission_required
from services.reports.package_report_service import WorkloadReportService


@reports_bp.route("/package/workload")
@login_required
@permission_required("reports.view")
def package_workload_report():
    role = request.args.get("role", "all")
    data = WorkloadReportService.get_report_data(role=role)
    return render_template("reports/package_workload.html", **data)
