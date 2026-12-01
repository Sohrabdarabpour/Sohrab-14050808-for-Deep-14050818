"""مسیرهای «تشخیص موضوع» و ورود سند تازه.

سه مسیر:

* ``GET  /work-package/intake``         → صفحه‌ی تشخیص موضوع
* ``POST /work-package/intake/detect``  → API رتبه‌بندی موضوع‌های مشابه
* ``POST /work-package/intake/attach``  → افزودن نامه + اسکن به موضوع موجود

منطق سنگین در ``services/work_package/wp_intake_service.py`` است؛ این
لایه فقط ورودی مرورگر را می‌خواند و خروجی را می‌سازد.
"""

from flask import (
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from routes.work_package import work_package_bp
from services.work_package import wp_attachment_service, wp_intake_service


def _uid():
    return session.get("user_id")


def _require_login():
    if not _uid():
        return redirect(url_for("auth.login"))
    return None


def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _collect_files():
    """همه‌ی فایل‌های ارسالی را از کلیدهای ممکن جمع می‌کند."""
    files = []
    for key in ("attachments", "attachments[]", "scan_files", "scan_files[]"):
        files.extend([f for f in request.files.getlist(key) if f and f.filename])
    return files


# ============================================================
# ★ تشخیص موضوع
# ============================================================
@work_package_bp.route("/intake", methods=["GET"])
def intake():
    """صفحه‌ی «تشخیص موضوع» — یافتن پرونده و افزودن نامه‌ی تازه به آن."""
    guard = _require_login()
    if guard:
        return guard

    context = wp_intake_service.form_context()
    return render_template(
        "work_package/intake.html",
        recent=wp_intake_service.recent_candidates(),
        groups=context.get("groups") or [],
        corr_kinds=context.get("corr_kinds") or [],
        party_types=context.get("party_types") or [],
        channels=context.get("channels") or [],
        stages=context.get("stages") or [],
    )


@work_package_bp.route("/intake/detect", methods=["POST"])
def intake_detect():
    """API تشخیص موضوع — خروجی JSON رتبه‌بندی‌شده."""
    if not _uid():
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401

    data = request.get_json(silent=True) or request.form.to_dict()
    result = wp_intake_service.detect_subject(
        dfc_code=data.get("dfc_code"),
        work_package_code=data.get("work_package_code"),
        contract_number=data.get("contract_number"),
        reference_no=data.get("reference_no"),
        sender_ref_no=data.get("sender_ref_no"),
        automation_number=data.get("automation_number"),
        letter_no=data.get("letter_no"),
        subject=data.get("subject"),
        party=data.get("party"),
        snippet=data.get("snippet"),
        contractor_id=data.get("contractor_id"),
        project_id=data.get("project_id"),
        group_id=data.get("group_id"),
    )
    return jsonify(result), (200 if result.get("ok") else 400)


@work_package_bp.route("/intake/attach", methods=["POST"])
def intake_attach():
    """افزودن نامه‌ی تازه (اطلاعات + اسکن) به موضوع انتخاب‌شده."""
    if not _uid():
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401

    package_id = _to_int(request.form.get("package_id"))
    if not package_id:
        return jsonify({
            "ok": False,
            "error": "موضوع مقصد را انتخاب کنید.",
        }), 400

    payload = {
        "kind": (request.form.get("kind") or "primary").strip(),
        "direction": (request.form.get("direction") or "").strip() or None,
        "subject": request.form.get("subject", "").strip() or None,
        "letter_no": request.form.get("letter_no", "").strip() or None,
        "letter_date": request.form.get("letter_date", "").strip() or None,
        "party": request.form.get("party", "").strip() or None,
        "party_type": request.form.get("party_type", "").strip() or None,
        "channel": (request.form.get("channel") or "letter").strip(),
        "summary": request.form.get("summary", "").strip() or None,
        "body": request.form.get("body", "").strip() or None,
        "due_date": request.form.get("due_date", "").strip() or None,
        "status": (request.form.get("status") or "").strip() or None,
        "attachment_names": request.form.getlist("attachment_names[]"),
        "attachment_descriptions": request.form.getlist("attachment_descriptions[]"),
    }

    result = wp_intake_service.intake_document(
        package_id=package_id,
        payload=payload,
        files=_collect_files(),
        actor_id=_uid(),
    )

    if not result.get("ok"):
        return jsonify({
            "ok": False,
            "error": (result.get("errors") or ["ثبت ناموفق بود."])[0],
        }), 400

    return jsonify({
        "ok": True,
        "package_id": package_id,
        "correspondence_id": result.get("correspondence_id"),
        "attachments": [
            {
                "id": item["id"],
                "name": item.get("display_name") or item["original_name"],
                "size_human": wp_attachment_service.human_size(item["size"]),
            }
            for item in result.get("attachments") or []
        ],
        "warnings": result.get("errors") or [],
        "redirect": url_for("work_package.view", package_id=package_id),
    }), 200
