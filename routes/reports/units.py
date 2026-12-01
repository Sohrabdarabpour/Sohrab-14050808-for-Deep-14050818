"""گزارش واحدهای سازمانی — تغذیه از جدول document_packages."""

from flask import render_template, request
from security.decorators import login_required, permission_required

from . import reports_bp
from services.reports.organizational_report_service import OrganizationalReportService


@reports_bp.route("/units")
@login_required
@permission_required("reports.view")
def units_report():
    requested_year = request.args.get("year", "all")
    return render_template(
        "reports/unit_report.html",
        units=OrganizationalReportService.units(requested_year),
        available_years=OrganizationalReportService.years(),
        selected_year=requested_year,
    )
