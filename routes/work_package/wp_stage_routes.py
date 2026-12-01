"""مدیریت مراحل چرخه‌ی عمر سند.

مراحل پیش‌تر در کد ثابت بودند؛ اکنون در جدول ``work_package_stages``
هستند و از این صفحه قابل افزودن، ویرایش، جابه‌جایی، فعال/غیرفعال کردن و
حذف‌اند. گراف انتقال (از هر مرحله به کدام مرحله) هم از همین‌جا ویرایش
می‌شود، چون گردش واقعی سازمان با گردش پیش‌فرض یکسان نیست.

مسیرها:
    GET  /work-package/stages
    POST /work-package/stages/save        (افزودن یا ویرایش)
    POST /work-package/stages/<id>/delete
    POST /work-package/stages/<id>/toggle
    POST /work-package/stages/reorder
    POST /work-package/stages/transitions
"""

import logging

from flask import (
    flash, jsonify, redirect, render_template, request, session, url_for,
)

from security.decorators import permission_required
from services.work_package import wp_stage_service

from . import work_package_bp

logger = logging.getLogger(__name__)


def _payload():
    data = request.get_json(silent=True) if request.is_json else None
    if isinstance(data, dict):
        return data
    return request.form.to_dict()


def _respond(result, redirect_endpoint="work_package.stage_manager"):
    """پاسخ یکسان برای AJAX و فرم معمولی."""
    if request.is_json:
        status = 200 if result.get("ok") else 400
        return jsonify(result), status

    if result.get("ok"):
        flash(result.get("message") or "تغییرات ذخیره شد.", "success")
    else:
        flash(result.get("error") or "خطا در ذخیره‌ی تغییرات.", "danger")

    return redirect(url_for(redirect_endpoint))


# ════════════════════════════════════════════════════════════════
# ★ صفحه‌ی مدیریت
# ════════════════════════════════════════════════════════════════
@work_package_bp.route("/stages")
@permission_required("wp.manage_stages")
def stage_manager():
    """جدول مراحل + گراف انتقال، با آمار استفاده‌ی هر مرحله."""
    stages = wp_stage_service.list_all(include_inactive=True)
    usage = wp_stage_service.usage_counts()
    for stage in stages:
        stage["usage"] = usage.get(stage["code"], 0)
        stage["is_protected"] = wp_stage_service.is_protected(stage["code"])

    # ★ گزینه‌های «به کدام مرحله» برای ویرایشگر انتقال
    active = [s for s in stages if s.get("is_active")]
    return render_template(
        "work_package/stages.html",
        stages=stages,
        active_stages=active,
        all_codes=[s["code"] for s in stages],
        badges=wp_stage_service.BADGES,
        total_usage=sum(usage.values()),
    )


# ════════════════════════════════════════════════════════════════
# ★ افزودن / ویرایش
# ════════════════════════════════════════════════════════════════
@work_package_bp.route("/stages/save", methods=["POST"])
@permission_required("wp.manage_stages")
def stage_save():
    data = _payload()
    stage_id = data.get("id") or None
    result = wp_stage_service.save_stage(data, stage_id)
    if result.get("ok") and not result.get("message"):
        result["message"] = (
            "مرحله ویرایش شد." if stage_id else "مرحله‌ی جدید افزوده شد."
        )
    return _respond(result)


@work_package_bp.route("/stages/<int:stage_id>/delete", methods=["POST"])
@permission_required("wp.manage_stages")
def stage_delete(stage_id):
    result = wp_stage_service.delete_stage(stage_id)
    if result.get("ok"):
        result["message"] = result.get("message") or "مرحله حذف شد."
    return _respond(result)


@work_package_bp.route("/stages/<int:stage_id>/toggle", methods=["POST"])
@permission_required("wp.manage_stages")
def stage_toggle(stage_id):
    active = str(_payload().get("is_active", "1")) not in ("0", "false", "")
    result = wp_stage_service.set_active(stage_id, active)
    if result.get("ok"):
        result["message"] = (
            "مرحله فعال شد." if active else "مرحله غیرفعال شد."
        )
    return _respond(result)


@work_package_bp.route("/stages/reorder", methods=["POST"])
@permission_required("wp.manage_stages")
def stage_reorder():
    data = _payload()
    ordered = data.get("ordered_ids") or data.get("ids") or []
    if isinstance(ordered, str):
        ordered = [x for x in ordered.split(",") if x.strip()]
    result = wp_stage_service.reorder(ordered)
    if result.get("ok"):
        result["message"] = "ترتیب مراحل ذخیره شد."
    return _respond(result)


@work_package_bp.route("/stages/transitions", methods=["POST"])
@permission_required("wp.manage_stages")
def stage_transitions():
    data = _payload()
    from_code = (data.get("from_code") or "").strip()
    targets = data.get("targets") or data.get("to_codes") or []
    if isinstance(targets, str):
        targets = [t for t in targets.replace(",", " ").split() if t]
    result = wp_stage_service.set_transitions(from_code, targets)
    if result.get("ok"):
        result["message"] = "گراف انتقال ذخیره شد."
    return _respond(result)


@work_package_bp.route("/stages/preview-code", methods=["POST"])
@permission_required("wp.manage_stages")
def stage_preview_code():
    """پیشنهاد شناسه‌ی یکتا از روی برچسب فارسی (برای فرم افزودن)."""
    data = _payload()
    label = (data.get("label") or "").strip()
    code = wp_stage_service.generate_code(label) if label else ""
    return jsonify({"ok": True, "code": code})
