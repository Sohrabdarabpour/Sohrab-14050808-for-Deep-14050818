"""گزارش مکاتبات معوق و بی‌پاسخ موضوع‌ها."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import login_required, permission_required
from services.reports.correspondence_report_service import (
    CorrespondenceOverdueService,
)


@reports_bp.route("/correspondence/overdue")
@login_required
@permission_required("reports.view")
def correspondence_overdue_report():
    severity = request.args.get("severity", "all")
    kind = request.args.get("kind", "all")
    data = CorrespondenceOverdueService.get_report_data(
        severity=severity, kind=kind
    )
    return render_template("reports/correspondence_overdue.html", **data)
