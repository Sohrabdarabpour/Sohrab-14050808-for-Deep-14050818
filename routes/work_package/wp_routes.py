"""روت‌های نمایش پکیج سند."""

import logging

from flask import (
    abort, redirect, render_template, request, send_file, session, url_for,
)

from database.connection import get_connection
from helpers.date_helper import DateHelper, now_tehran_str
from security.decorators import (
    current_permissions, has_permission, has_any_permission,
)
from services.work_package import (
    wp_access_service, wp_alarm_service, wp_bulk_service, wp_correspondence_service,
    wp_event_service, wp_excel_service, wp_list_service, wp_service, wp_sla_service,
    wp_stage_service,
)

from . import work_package_bp


logger = logging.getLogger(__name__)


def _uid():
    return session.get("user_id")


# ============================================================
# ★ صفحه‌ی اصلی پکیج
# ============================================================
@work_package_bp.route("/<int:package_id>", methods=["GET"])
def view(package_id):
    if not _uid():
        return redirect(url_for("auth.login"))

    package = wp_service.get_package(package_id)
    if not package:
        abort(404)

    # ★ دسترسی بر اساس سرویس مرکزی — کارشناس فقط کارهای خودش،
    #   سرپرست کارهای کارشناسانش، مدیر همه.
    permissions = current_permissions()
    if not wp_access_service.can_view_package(_uid(), package, permissions):
        abort(403)

    # ★ وضعیت گرافیکی مهلت پاسخ — قبل از تبدیل تاریخ‌ها به شمسی محاسبه می‌شود
    sla_status = wp_sla_service.sla_progress(dict(package))

    # تبدیل تاریخ‌ها به شمسی
    date_fields = (
        "date_letter", "date_received", "sender_ref_date",
        "date_sent_to_management", "date_returned_from_management",
        "management_date_on_letter", "sla_start_date",
        "response_due_date", "response_letter_date", "date_sent_response",
        "supervisor_approved_at", "management_approved_at",
        "closed_at", "archived_at", "created_at", "updated_at",
        "registered_at",
    )
    for field in date_fields:
        if package.get(field):
            try:
                package[field] = DateHelper.format_jalali(package[field])
            except Exception:
                pass

    # ★ نام کاربران چرخه‌ی عمر (بسته‌کننده / بایگانی‌کننده)
    actor_ids = [
        package.get("closed_by"),
        package.get("archived_by"),
    ]
    actor_ids = [i for i in actor_ids if i]
    if actor_ids:
        conn = get_connection()
        try:
            marks = ",".join("?" * len(actor_ids))
            rows = conn.execute(
                f"SELECT id, full_name FROM users WHERE id IN ({marks})",
                actor_ids,
            ).fetchall()
            name_map = {r["id"]: r["full_name"] for r in rows}
        finally:
            conn.close()
        package["closed_by_name"] = name_map.get(package.get("closed_by"))
        package["archived_by_name"] = name_map.get(package.get("archived_by"))
    else:
        package["closed_by_name"] = None
        package["archived_by_name"] = None

    # رویدادها
    events = wp_event_service.list_events(package_id, limit=100)
    for e in events:
        if e.get("created_at"):
            try:
                e["created_at"] = DateHelper.format_jalali_datetime(e["created_at"])
            except Exception:
                pass

    # ارجاع‌ها
    from services.work_package import wp_assignment_service
    assignments = wp_assignment_service.get_package_assignments(package_id)
    assignment_summary = wp_assignment_service.assignment_delay_summary(assignments)
    _viewer_role = wp_assignment_service._get_user_role(_uid()) if _uid() else ""
    for a in assignments:
        # ★ اقدام‌های مجاز این کاربر روی این ردیف
        a["actions"] = wp_assignment_service.allowed_actions(a, _uid(), _viewer_role)
        for field in ("due_date", "created_at", "read_at",
                      "accepted_at", "completed_at"):
            if a.get(field):
                try:
                    a[field] = DateHelper.format_jalali(a[field])
                except Exception:
                    pass

    # پیوست‌ها
    from services.work_package import wp_attachment_service
    attachments = wp_attachment_service.list_attachments(package_id)
    for att in attachments:
        att["size_human"] = wp_attachment_service.human_size(att["size"])

    # نواقص
    from services.work_package import wp_deficiency_service
    deficiencies = wp_deficiency_service.list_deficiencies(package_id)
    for d in deficiencies:
        for field in ("request_date", "due_date", "fulfilled_at"):
            if d.get(field):
                try:
                    d[field] = DateHelper.format_jalali(d[field])
                except Exception:
                    pass

    # siblings
    siblings = wp_service.list_work_package_siblings(
        package["work_package_code"]
    )
    # ★ کاربران + گروه‌ها
    conn = get_connection()
    try:
        users = [dict(r) for r in conn.execute(
            "SELECT id, full_name, role FROM users WHERE is_active=1 ORDER BY full_name"
        ).fetchall()]
        all_groups = [dict(r) for r in conn.execute(
            "SELECT id, title FROM document_groups WHERE is_active=1 ORDER BY sort_order"
        ).fetchall()]
    finally:
        conn.close()

    # مراحل مجاز — از گراف انتقال پایگاه داده (قابل ویرایش توسط کاربر)
    current_stage = package.get("stage") or "registered"
    allowed_stages = wp_stage_service.allowed_targets(current_stage)
        # ★ رفرنس‌های چندگانه‌ی این سند
    package_references = wp_service.get_package_references(package_id)

    # ★ زنجیره‌ی ارتباطی سند (پاسخ/والد/هم‌ریشه/هم‌پکیج)
    document_chain = wp_service.get_document_chain(package_id)

    # ★ هشدارهای همین پکیج
    # ★ مکاتبات موضوع (پیرو، پیگیری، رفع نقص، استعلام، پاسخ)
    try:
        correspondence = wp_correspondence_service.list_correspondence(package_id)
        correspondence_summary = wp_correspondence_service.correspondence_summary(package_id)
    except Exception:  # noqa: BLE001 — خرابی مکاتبات نباید صفحه را بشکند
        correspondence = []
        correspondence_summary = {}

    try:
        package_alarms = wp_alarm_service.list_package_alarms(package_id)
    except Exception:  # noqa: BLE001 — خرابی هشدارها نباید صفحه‌ی پکیج را بشکند
        package_alarms = []

    return render_template(
        "work_package/view.html",
        package=package,
        events=events,
        assignments=assignments,
        assignment_summary=assignment_summary,
        attachments=attachments,
        deficiencies=deficiencies,
        siblings=siblings,
        document_chain=document_chain,   # ★ جدید
        package_alarms=package_alarms,   # ★ جدید
        correspondence=correspondence,                    # ★ مکاتبات موضوع
        correspondence_summary=correspondence_summary,    # ★ خلاصه‌ی مکاتبات
        correspondence_overdue=(correspondence_summary or {}).get("overdue", 0),
        correspondence_kinds=wp_correspondence_service.KIND_LABELS,
        correspondence_kind_icons=wp_correspondence_service.KIND_ICONS,
        correspondence_kind_badges=wp_correspondence_service.KIND_BADGES,
        correspondence_parties=wp_correspondence_service.PARTY_TYPE_LABELS,
        correspondence_channels=wp_correspondence_service.CHANNEL_LABELS,
        alarm_level_labels=wp_alarm_service.LEVEL_LABELS,
        alarm_type_labels=wp_alarm_service.ALARM_TITLES,
        users=users,
        all_users=users,          # ★ برای مودال بازگشت
        all_groups=all_groups,    # ★ برای مودال بازگشت
        package_references=package_references,  # ★ جدید
        current_stage=current_stage,
        allowed_stages=allowed_stages,
        sla_status=sla_status,
        stage_labels={code: meta["label"] for code, meta in wp_stage_service.stage_meta().items()},
        stage_flow=wp_stage_service.stage_flow(),
        stage_meta_map=wp_stage_service.stage_meta(),
        event_labels=wp_event_service.EVENT_LABELS,
        sla_source_labels=wp_event_service.SLA_SOURCE_LABELS,
    )


# ============================================================
# ★ چاپ کد DFC
# ============================================================
@work_package_bp.route("/<int:package_id>/print-label", methods=["GET"])
def print_label(package_id):
    if not _uid():
        return redirect(url_for("auth.login"))

    package = wp_service.get_package(package_id)
    if not package:
        abort(404)

    if package.get("registered_at"):
        try:
            package["registered_at"] = DateHelper.format_jalali(
                package["registered_at"]
            )
        except Exception:
            pass

    return render_template("work_package/print_label.html", package=package)


# ============================================================
# ★ لیست پکیج‌ها
# ============================================================
@work_package_bp.route("/", methods=["GET"])
def list_packages():
    if not _uid():
        return redirect(url_for("auth.login"))

    stage = request.args.get("stage") or None
    scope = request.args.get("scope") or "all"
    search = request.args.get("search", "").strip()
    overdue_only = request.args.get("overdue") == "1"
    sort = request.args.get("sort") or "newest"
    page = max(1, request.args.get("page", 1, type=int))
    date_from = request.args.get("from", "").strip()
    date_to = request.args.get("to", "").strip()
    contractor_id = request.args.get("contractor", type=int)

    per_page = 30
    offset = (page - 1) * per_page

    # ★ دامنه‌ی دید کاربر — همان قاعده برای فهرست، آمار و شمارش
    viewer_id = _uid()
    permissions = current_permissions()
    scope_fragment, scope_params = wp_access_service.scope_sql(
        viewer_id, permissions
    )

    conn = get_connection()
    try:
        where_sql, params = wp_list_service.build_where(
            stage=stage,
            scope=scope,
            search=search,
            overdue_only=overdue_only,
            date_from=date_from,
            date_to=date_to,
            contractor_id=contractor_id,
            viewer_id=viewer_id,
            permissions=permissions,
        )

        total = wp_list_service.count_packages(conn, where_sql, params)
        packages = wp_list_service.fetch_packages(
            conn, where_sql, params, sort=sort,
            limit=per_page, offset=offset,
        )

        # ★ آمار کلی — مستقل از فیلتر ولی محدود به دامنه‌ی دید کاربر
        stat_rows = conn.execute(f"""
            SELECT p.stage, COUNT(*) AS c,
                   SUM(CASE WHEN p.is_overdue = 1 THEN 1 ELSE 0 END) AS overdue
            FROM document_packages p
            WHERE {scope_fragment}
            GROUP BY p.stage
        """, scope_params).fetchall()

        # ★ بایگانی با همان شرط فیلتر scope=archived محاسبه می‌شود
        #   (مرحله‌ی archived یا ثبت archived_at) تا آمار با فهرست هم‌خوان بماند.
        archived_count = conn.execute(
            "SELECT COUNT(*) AS c FROM document_packages p "
            f"WHERE (p.stage = ? OR p.archived_at IS NOT NULL) "
            f"AND {scope_fragment}",
            [wp_service.Stage.ARCHIVED] + scope_params,
        ).fetchone()["c"]

        # ★ پیمانکاران برای فیلتر
        contractor_rows = conn.execute(
            "SELECT id, name FROM contractors ORDER BY name"
        ).fetchall()
    finally:
        conn.close()

    by_stage = {r["stage"]: r["c"] for r in stat_rows}
    stats = {
        "total": sum(by_stage.values()),
        "open": sum(by_stage.get(s, 0) for s in wp_service.OPEN_STAGES),
        "closed": by_stage.get(wp_service.Stage.CLOSED, 0),
        "archived": archived_count,
        "cancelled": by_stage.get(wp_service.Stage.CANCELLED, 0),
        "overdue": sum(r["overdue"] or 0 for r in stat_rows),
    }

    # ★ داده‌ی نمودار — توزیع مراحل (بدون مراحل خالی)
    stage_breakdown = [
        {
            "code": code,
            "label": wp_service.STAGE_META.get(code, {}).get("label", code),
            "count": count,
        }
        for code, count in sorted(
            by_stage.items(), key=lambda kv: kv[1], reverse=True,
        )
        if count
    ]

    for pkg in packages:
        for field in ("date_received", "date_letter", "response_due_date",
                      "date_sent_response", "closed_at", "archived_at"):
            if pkg.get(field):
                try:
                    pkg[field] = DateHelper.format_jalali(pkg[field])
                except Exception:
                    logger.debug("list_packages: date format failed for %s", field)
        if pkg.get("registered_at"):
            try:
                pkg["registered_at"] = DateHelper.format_jalali_datetime(
                    pkg["registered_at"]
                )
            except Exception:
                logger.debug("list_packages: registered_at format failed")

    return render_template(
        "work_package/list.html",
        packages=packages,
        total=total,
        page=page,
        per_page=per_page,
        pages=(total + per_page - 1) // per_page,
        stage=stage,
        scope=scope,
        search=search,
        overdue_only=overdue_only,
        sort=sort,
        stats=stats,
        stage_breakdown=stage_breakdown,
        stage_meta=wp_service.STAGE_META,
        date_from=date_from,
        date_to=date_to,
        contractor_id=contractor_id,
        contractors=[dict(r) for r in contractor_rows],
        visibility_label=wp_access_service.visibility_label(
            viewer_id, permissions
        ),
    )


# ============================================================
# ★ فیلترهای مشترک برای خروجی اکسل و نسخه‌ی چاپی
# ============================================================
def _current_filters():
    """خواندن فیلترهای فهرست از query string."""
    return {
        "stage": request.args.get("stage") or None,
        "scope": request.args.get("scope") or "all",
        "search": request.args.get("search", "").strip(),
        "overdue_only": request.args.get("overdue") == "1",
        "date_from": request.args.get("from", "").strip(),
        "date_to": request.args.get("to", "").strip(),
        "contractor_id": request.args.get("contractor", type=int),
        "sort": request.args.get("sort") or "newest",
    }


def _format_package_dates(pkg):
    """تبدیل تاریخ‌های میلادی ردیف به شمسی برای نمایش."""
    for field in ("date_received", "date_letter", "response_due_date",
                  "date_sent_response", "closed_at", "archived_at"):
        if pkg.get(field):
            try:
                pkg[field] = DateHelper.format_jalali(pkg[field])
            except Exception:
                logger.debug("_format_package_dates: %s failed", field)
    if pkg.get("registered_at"):
        try:
            pkg["registered_at"] = DateHelper.format_jalali_datetime(
                pkg["registered_at"]
            )
        except Exception:
            logger.debug("_format_package_dates: registered_at failed")
    return pkg


# ============================================================
# ★ خروجی اکسل از فهرست پکیج‌ها
# ============================================================
@work_package_bp.route("/export/excel", methods=["GET"])
def export_excel():
    """خروجی .xlsx از فهرست پکیج‌ها با همان فیلترهای صفحه."""
    if not _uid():
        return redirect(url_for("auth.login"))

    filters = _current_filters()
    where_sql, params = wp_list_service.build_where(
        stage=filters["stage"],
        scope=filters["scope"],
        search=filters["search"],
        overdue_only=filters["overdue_only"],
        date_from=filters["date_from"],
        date_to=filters["date_to"],
        contractor_id=filters["contractor_id"],
        viewer_id=_uid(),
        permissions=current_permissions(),
    )

    conn = get_connection()
    try:
        packages = wp_list_service.fetch_packages(
            conn, where_sql, params, sort=filters["sort"], limit=10000,
        )
    finally:
        conn.close()

    try:
        stream = wp_excel_service.build_packages_excel(packages)
    except ImportError:
        return (
            "کتابخانه openpyxl نصب نیست. با دستور pip install openpyxl "
            "نصب کنید.",
            500,
        )

    filename = wp_excel_service.build_filename()
    return send_file(
        stream,
        mimetype=(
            "application/vnd.openxmlformats-officedocument"
            ".spreadsheetml.sheet"
        ),
        as_attachment=True,
        download_name=filename,
    )


# ============================================================
# ★ نسخه‌ی چاپی فهرست پکیج‌ها
# ============================================================
@work_package_bp.route("/print", methods=["GET"])
def print_list():
    """نسخه‌ی قابل چاپ فهرست پکیج‌ها با همان فیلترهای صفحه."""
    if not _uid():
        return redirect(url_for("auth.login"))

    filters = _current_filters()
    where_sql, params = wp_list_service.build_where(
        stage=filters["stage"],
        scope=filters["scope"],
        search=filters["search"],
        overdue_only=filters["overdue_only"],
        date_from=filters["date_from"],
        date_to=filters["date_to"],
        contractor_id=filters["contractor_id"],
        viewer_id=_uid(),
        permissions=current_permissions(),
    )

    conn = get_connection()
    try:
        packages = wp_list_service.fetch_packages(
            conn, where_sql, params, sort=filters["sort"], limit=5000,
        )
    finally:
        conn.close()

    for pkg in packages:
        _format_package_dates(pkg)

    return render_template(
        "work_package/print_list.html",
        packages=packages,
        total=len(packages),
        stage=filters["stage"],
        scope=filters["scope"],
        scope_label=wp_list_service.SCOPE_LABELS.get(
            filters["scope"], filters["scope"],
        ),
        search=filters["search"],
        overdue_only=filters["overdue_only"],
        date_from=filters["date_from"],
        date_to=filters["date_to"],
        stage_meta=wp_service.STAGE_META,
        printed_at=DateHelper.format_jalali_datetime(now_tehran_str()),
    )


# ============================================================
# ★ عملیات گروهی روی فهرست پکیج‌ها
# ============================================================
@work_package_bp.route("/bulk-action", methods=["POST"])
def bulk_action():
    """بستن یا بایگانی دسته‌ای اسنادِ انتخاب‌شده در فهرست."""
    if not _uid():
        return redirect(url_for("auth.login"))

    if not has_permission("wp.bulk"):
        return (
            render_template(
                "work_package/bulk_result.html",
                ok=False,
                message="شما مجوز انجام این عملیات را ندارید.",
                done=[],
                failed=[],
                action="",
                action_label="",
            ),
            403,
        )

    action = (request.form.get("action") or "").strip()
    package_ids = request.form.getlist("package_ids")
    reason = (request.form.get("reason") or "").strip() or None

    conn = get_connection()
    try:
        result = wp_bulk_service.run_bulk(
            conn, action, package_ids, _uid(), reason=reason,
        )
    finally:
        conn.close()

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return result, (200 if result.get("ok") else 400)

    # ★ بازگشت به همان فیلترها پس از عملیات
    redirect_args = {
        k: v for k, v in request.form.items()
        if k in ("scope", "stage", "search", "sort", "from", "to",
                 "contractor", "overdue")
        and v not in (None, "")
    }
    return render_template(
        "work_package/bulk_result.html",
        ok=result.get("ok"),
        message=result.get("message") or result.get("error"),
        done=result.get("done") or [],
        failed=result.get("failed") or [],
        action=action,
        action_label=result.get("action_label") or "",
        back_args=redirect_args,
    )

