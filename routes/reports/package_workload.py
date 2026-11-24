"""گزارش بار کاری کارشناسان و سرپرستان."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import role_required
from services.reports.package_report_service import WorkloadReportService


@reports_bp.route("/package/workload")
@role_required("admin", "manager", "supervisor")
def package_workload_report():
    role = request.args.get("role", "all")
    data = WorkloadReportService.get_report_data(role=role)
    return render_template("reports/package_workload.html", **data)
