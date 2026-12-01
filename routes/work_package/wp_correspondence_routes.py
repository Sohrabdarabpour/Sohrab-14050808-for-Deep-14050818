"""مسیرهای مکاتبات موضوع — پیرو، پیگیری، رفع نقص، استعلام و پاسخ.

مسیرها:
    POST /work-package/<id>/correspondence/add
    POST /work-package/correspondence/<cid>/update
    POST /work-package/correspondence/<cid>/answer
    POST /work-package/correspondence/<cid>/delete
    GET  /work-package/<id>/correspondence.json
"""

import logging

from flask import jsonify, redirect, request, session, url_for

from services.work_package import (
    wp_access_service, wp_correspondence_service, wp_service,
)

from . import work_package_bp

logger = logging.getLogger(__name__)


def _uid():
    return session.get("user_id")


def _payload():
    """ورودی فرم یا JSON را به یک دیکشنری یکسان تبدیل می‌کند."""
    data = request.get_json(silent=True) if request.is_json else None
    if isinstance(data, dict):
        return data
    return request.form.to_dict()


def _back(package_id):
    return redirect(url_for("work_package.view_package", package_id=package_id))


# ════════════════════════════════════════════════════════════════
# ★ ثبت مکاتبه
# ════════════════════════════════════════════════════════════════
@work_package_bp.route("/<int:package_id>/correspondence/add", methods=["POST"])
def add_correspondence(package_id):
    """افزودن نامه‌ی پیرو/پیگیری/رفع نقص/استعلام به موضوع."""
    actor_id = _uid()
    if not actor_id:
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401

    if not wp_access_service.can_view_package(actor_id, package_id):
        return jsonify({"ok": False, "error": "دسترسی به این سند ندارید."}), 403

    result = wp_correspondence_service.add_correspondence(
        package_id, _payload(), actor_id
    )

    if request.is_json:
        return jsonify(result), (200 if result["ok"] else 400)

    if not result["ok"]:
        from flask import flash

        flash(result["error"], "danger")
    return _back(package_id)


# ════════════════════════════════════════════════════════════════
# ★ ویرایش / پاسخ / حذف
# ════════════════════════════════════════════════════════════════
def _owner_package(cor_id):
    """شناسه‌ی سند میزبان یک مکاتبه و بررسی دسترسی."""
    item = wp_correspondence_service.get_correspondence(cor_id)
    if item is None:
        return None
    return item


@work_package_bp.route("/correspondence/<int:cor_id>/update", methods=["POST"])
def update_correspondence(cor_id):
    actor_id = _uid()
    if not actor_id:
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401

    item = _owner_package(cor_id)
    if item is None:
        return jsonify({"ok": False, "error": "مکاتبه پیدا نشد."}), 404

    if not wp_access_service.can_view_package(actor_id, item["package_id"]):
        return jsonify({"ok": False, "error": "دسترسی ندارید."}), 403

    result = wp_correspondence_service.update_correspondence(
        cor_id, _payload(), actor_id
    )

    if request.is_json:
        return jsonify(result), (200 if result["ok"] else 400)

    if not result["ok"]:
        from flask import flash

        flash(result["error"], "danger")
    return _back(item["package_id"])


@work_package_bp.route("/correspondence/<int:cor_id>/answer", methods=["POST"])
def answer_correspondence(cor_id):
    """ثبت دریافت پاسخ برای یک نامه (بستن چرخه‌ی آن قلم)."""
    actor_id = _uid()
    if not actor_id:
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401

    item = _owner_package(cor_id)
    if item is None:
        return jsonify({"ok": False, "error": "مکاتبه پیدا نشد."}), 404
    if not wp_access_service.can_view_package(actor_id, item["package_id"]):
        return jsonify({"ok": False, "error": "دسترسی ندارید."}), 403

    data = _payload()
    payload = {
        "answered_at": data.get("answered_at") or "",
        "summary": data.get("summary") or item.get("summary"),
        "status": wp_correspondence_service.Status.ANSWERED,
    }
    if data.get("letter_no"):
        payload["letter_no"] = data["letter_no"]

    result = wp_correspondence_service.update_correspondence(cor_id, payload, actor_id)

    if request.is_json:
        return jsonify(result), (200 if result["ok"] else 400)
    return _back(item["package_id"])


@work_package_bp.route("/correspondence/<int:cor_id>/delete", methods=["POST"])
def delete_correspondence(cor_id):
    actor_id = _uid()
    if not actor_id:
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401

    item = _owner_package(cor_id)
    if item is None:
        return jsonify({"ok": False, "error": "مکاتبه پیدا نشد."}), 404
    if not wp_access_service.can_view_package(actor_id, item["package_id"]):
        return jsonify({"ok": False, "error": "دسترسی ندارید."}), 403

    result = wp_correspondence_service.delete_correspondence(cor_id, actor_id)

    if request.is_json:
        return jsonify(result), (200 if result["ok"] else 400)
    return _back(item["package_id"])


# ════════════════════════════════════════════════════════════════
# ★ خواندن (JSON برای تازه‌سازی تب بدون رفرش)
# ════════════════════════════════════════════════════════════════
@work_package_bp.route("/<int:package_id>/correspondence.json")
def correspondence_json(package_id):
    actor_id = _uid()
    if not actor_id:
        return jsonify({"ok": False, "error": "ابتدا وارد شوید."}), 401
    if not wp_access_service.can_view_package(actor_id, package_id):
        return jsonify({"ok": False, "error": "دسترسی ندارید."}), 403

    items = wp_correspondence_service.list_correspondence(package_id)
    summary = wp_correspondence_service.correspondence_summary(package_id)
    return jsonify({"ok": True, "items": items, "summary": summary})
