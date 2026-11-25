"""گزارش بایگانی و سیاست نگهداری اسناد."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import login_required, permission_required
from services.reports.package_report_service import ArchiveReportService


@reports_bp.route("/package/archive")
@login_required
@permission_required("reports.view")
def package_archive_report():
    scope = request.args.get("scope", "all")
    only_reason = request.args.get("reason", "all")
    data = ArchiveReportService.get_report_data(
        scope=scope, only_reason=only_reason
    )
    return render_template("reports/package_archive.html", **data)
