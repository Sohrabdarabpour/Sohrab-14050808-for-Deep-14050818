"""گزارش کارشناسان — تغذیه از جدول document_packages."""

from flask import render_template, request
from security.decorators import login_required, permission_required

from . import reports_bp
from services.reports.organizational_report_service import OrganizationalReportService


@reports_bp.route("/experts")
@login_required
@permission_required("reports.view")
def experts_report():
    requested_year = request.args.get("year", "all")
    return render_template(
        "reports/expert_report.html",
        experts=OrganizationalReportService.experts(requested_year),
        available_years=OrganizationalReportService.years(),
        selected_year=requested_year,
    )
