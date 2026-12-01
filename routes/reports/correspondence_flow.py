"""گزارش گردش مکاتبات موضوع."""

from flask import render_template, request

from routes.reports import reports_bp
from security.decorators import login_required, permission_required
from services.reports.correspondence_report_service import (
    CorrespondenceFlowService,
)


@reports_bp.route("/correspondence/flow")
@login_required
@permission_required("reports.view")
def correspondence_flow_report():
    kind = request.args.get("kind", "all")
    direction = request.args.get("direction", "all")
    status = request.args.get("status", "all")
    data = CorrespondenceFlowService.get_report_data(
        kind=kind, direction=direction, status=status
    )
    return render_template("reports/correspondence_flow.html", **data)
