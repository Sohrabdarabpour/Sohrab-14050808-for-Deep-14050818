"""روت‌های پیوست پکیج سند."""

import base64
import os

from flask import (
    abort, current_app, jsonify, make_response,
    request, send_file, session,
)
from urllib.parse import quote

from database.connection import get_connection
from security.decorators import current_permissions, has_permission
from services.work_package import (
    wp_access_service, wp_attachment_service, wp_event_service,
    wp_preview_service,
)

from . import work_package_bp


def _uid():
    return session.get("user_id")


def _can_access(package_id):
    """بررسی دسترسی به سند — بر اساس سرویس مرکزی دامنه‌ی دید."""
    if not _uid():
        return False
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, registered_by FROM document_packages WHERE id = ?",
            (package_id,),
        ).fetchone()
        if not row:
            return False
        return wp_access_service.can_view_package(
            _uid(), dict(row), current_permissions()
        )
    finally:
        conn.close()


def _content_disposition(disposition: str, filename: str) -> str:
    """ساخت هدر Content-Disposition مطابق RFC 6266.

    نام فایل فارسی نمی‌تواند در بخش ASCII بیاید، پس:
    * ``filename=`` → نسخه‌ی ASCII امن (اگر خالی شد، ``download.<ext>``)
    * ``filename*=`` → نسخه‌ی کامل UTF-8 درصدگذاری‌شده

    مرورگرهای امروزی بخش دوم را ترجیح می‌دهند و نام اصلی را ذخیره می‌کنند.
    """
    import re

    stem, _, ext = filename.rpartition(".")
    if not stem:
        stem, ext = filename, ""

    ascii_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")
    ascii_ext = re.sub(r"[^A-Za-z0-9]+", "", ext)
    if not ascii_stem:
        ascii_stem = "download"
    ascii_name = f"{ascii_stem}.{ascii_ext}" if ascii_ext else ascii_stem

    quoted = quote(filename, safe="")
    return (
        f'{disposition}; filename="{ascii_name}"; '
        f"filename*=UTF-8''{quoted}"
    )


# ============================================================
# ★ آپلود
# ============================================================
@work_package_bp.route(
    "/<int:package_id>/attachments/upload", methods=["POST"]
)
def upload_attachment(package_id):
    if not _uid():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    if not _can_access(package_id):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    if "file" not in request.files:
        return jsonify({
            "ok": False, "error": "no_file",
            "message": "فایلی ارسال نشد",
        }), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({
            "ok": False, "error": "empty_filename",
            "message": "نام فایل خالی است",
        }), 400

    kind = request.form.get("kind", "other")
    description = request.form.get("description") or None

    try:
        info = wp_attachment_service.save_stream(
            package_id=package_id,
            file_storage=file,
            kind=kind,
            description=description,
            uploaded_by=_uid(),
        )
    except ValueError as exc:
        return jsonify({
            "ok": False, "error": "validation",
            "message": str(exc),
        }), 400
    except Exception:
        current_app.logger.exception("upload failed")
        return jsonify({
            "ok": False, "error": "internal",
            "message": "خطا در ذخیره فایل",
        }), 500

    try:
        wp_event_service.log_event(
            package_id=package_id,
            actor_id=_uid(),
            event_type=wp_event_service.EventType.ATTACHMENT_ADDED,
            summary=f"فایل پیوست شد: {info['original_name']}",
            payload={"attachment_id": info["id"], "size": info["size"]},
        )
    except Exception:
        pass

    return jsonify({
        "ok": True,
        "attachment": {
            "id": info["id"],
            "name": info["original_name"],
            "size": info["size"],
            "size_human": wp_attachment_service.human_size(info["size"]),
            "previewable": info["previewable"],
            "mime": info["mime"],
        },
    })


# ============================================================
# ★ لیست
# ============================================================
@work_package_bp.route(
    "/<int:package_id>/attachments.json", methods=["GET"]
)
def list_attachments_json(package_id):
    if not _uid():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    if not _can_access(package_id):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    items = wp_attachment_service.list_attachments(package_id)
    result = []
    for a in items:
        result.append({
            "id": a["id"],
            "name": a["original_name"],
            "size": a["size"],
            "size_human": wp_attachment_service.human_size(a["size"]),
            "mime": a["mime"],
            "kind": a["kind"],
            "description": a.get("description"),
            "previewable": bool(a["previewable"]),
            "uploaded_by_name": a.get("uploaded_by_name"),
            "created_at": a["created_at"],
        })
    return jsonify({"ok": True, "attachments": result})


# ============================================================
# ★ پیش‌نمایش
# ============================================================
def _preview_headers(resp):
    """جلوگیری از MIME sniffing و ایندکس شدن فایل داخل iframe."""
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "SAMEORIGIN"
    resp.headers["Cache-Control"] = "private, max-age=300"
    return resp


@work_package_bp.route(
    "/attachments/<int:attachment_id>/preview", methods=["GET"]
)
def preview_attachment(attachment_id):
    if not _uid():
        abort(401)
    attachment = wp_attachment_service.get_attachment(attachment_id)
    if not attachment:
        abort(404)
    if not _can_access(attachment["package_id"]):
        abort(403)

    filepath = wp_attachment_service.absolute_path(attachment)
    download_url = f"/work-package/attachments/{attachment_id}/download"
    original = attachment["original_name"]
    mime = attachment.get("mime") or ""

    # ---- فایل غایب: صفحهٔ خوانا به‌جای 404 خشک داخل مودال
    if not os.path.exists(filepath):
        current_app.logger.warning(
            "preview: فایل پیوست %s غایب است (%s)", attachment_id, filepath
        )
        return _preview_headers(make_response(
            wp_preview_service.error_page(
                "فایل این پیوست روی سرور موجود نیست. "
                "ممکن است حذف شده یا آپلود کامل نشده باشد.",
                download_url,
            ),
            404,
            {"Content-Type": "text/html; charset=utf-8"},
        ))

    # ---- آفیس: تبدیل به HTML در سرور
    if wp_preview_service.preview_kind(original, mime) == "office":
        payload = dict(attachment)
        payload["_filepath"] = filepath
        payload["size_human"] = wp_attachment_service.human_size(
            attachment.get("size") or 0
        )
        html_text = wp_preview_service.render_attachment_html(
            payload, download_url=download_url
        )
        if html_text is not None:
            return _preview_headers(make_response(
                html_text, 200, {"Content-Type": "text/html; charset=utf-8"}
            ))

    resp = make_response(send_file(
        filepath,
        mimetype=mime or "application/octet-stream",
        as_attachment=False,
        download_name=original,
        conditional=True,
        etag=attachment.get("sha256") or True,
        last_modified=os.path.getmtime(filepath),
    ))
    resp.headers["Content-Disposition"] = _content_disposition("inline", original)
    return _preview_headers(resp)


# ============================================================
# ★ بایت‌های PDF به‌صورت JSON (دور زدن مدیر دانلود)
# ============================================================
# چرا لازم است: افزونه‌های مدیریت دانلود (IDM و مانند آن) هر پاسخ با
# Content-Type: application/pdf را می‌قاپند و به‌جای فایل، «۲۰۴ بدون محتوا»
# به مرورگر برمی‌گردانند. نتیجه: PDF.js دهانه‌ی خالی می‌گیرد و مودال پیام
# «نمایش درون‌صفحه‌ای ممکن نشد» نشان می‌دهد — دقیقاً همان علامتی که کاربر
# گزارش کرد. اینجا فایل را در یک پاسخ JSON (که هیچ مدیر دانلودی نمی‌قاپد)
# با کدگذاری base64 می‌فرستیم تا پیش‌نمایش همیشه کار کند.
PDF_JSON_MAX_BYTES = 60 * 1024 * 1024


@work_package_bp.route(
    "/attachments/<int:attachment_id>/pdf-data.json", methods=["GET"]
)
def attachment_pdf_data(attachment_id):
    if not _uid():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    attachment = wp_attachment_service.get_attachment(attachment_id)
    if not attachment:
        return jsonify({"ok": False, "error": "not_found"}), 404
    if not _can_access(attachment["package_id"]):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    filepath = wp_attachment_service.absolute_path(attachment)
    if not os.path.exists(filepath):
        return jsonify({"ok": False, "error": "file_missing"}), 404

    try:
        size = os.path.getsize(filepath)
    except OSError:
        return jsonify({"ok": False, "error": "file_missing"}), 404

    if size > PDF_JSON_MAX_BYTES:
        # فایل بزرگ: مرورگر باید با تب جدید/دانلود پیش برود
        return jsonify({
            "ok": False,
            "error": "too_large",
            "size": size,
            "limit": PDF_JSON_MAX_BYTES,
        }), 413

    with open(filepath, "rb") as handle:
        raw = handle.read()

    # پاسخ JSON هرگز توسط مدیر دانلود گرفته نمی‌شود
    resp = jsonify({
        "ok": True,
        "name": attachment["original_name"],
        "mime": attachment.get("mime") or "application/pdf",
        "size": size,
        "data": base64.b64encode(raw).decode("ascii"),
    })
    resp.headers["Cache-Control"] = "private, max-age=300"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp

# ============================================================
# ★ دانلود
# ============================================================
@work_package_bp.route(
    "/attachments/<int:attachment_id>/download", methods=["GET"]
)
def download_attachment(attachment_id):
    if not _uid():
        abort(401)
    attachment = wp_attachment_service.get_attachment(attachment_id)
    if not attachment:
        abort(404)
    if not _can_access(attachment["package_id"]):
        abort(403)

    filepath = wp_attachment_service.absolute_path(attachment)
    if not os.path.exists(filepath):
        abort(404)

    resp = make_response(send_file(
        filepath,
        mimetype=attachment.get("mime") or "application/octet-stream",
        as_attachment=True,
        download_name=attachment["original_name"],
        conditional=True,
    ))
    # نام فارسی در بخش ASCII هدر گم می‌شد؛ نسخه‌ی کامل UTF-8 را هم می‌فرستیم
    resp.headers["Content-Disposition"] = _content_disposition(
        "attachment", attachment["original_name"]
    )
    return resp


# ============================================================
# ★ حذف
# ============================================================
@work_package_bp.route(
    "/attachments/<int:attachment_id>/delete", methods=["POST"]
)
def delete_attachment(attachment_id):
    if not _uid():
        return jsonify({"ok": False, "error": "unauthorized"}), 401
    attachment = wp_attachment_service.get_attachment(attachment_id)
    if not attachment:
        return jsonify({"ok": False, "error": "not_found"}), 404
    if not _can_access(attachment["package_id"]):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    # فقط آپلودکننده یا دارنده‌ی مجوز ویرایش پکیج
    if (not has_permission("wp.edit")
            and attachment.get("uploaded_by") != _uid()):
        return jsonify({"ok": False, "error": "forbidden"}), 403

    deleted = wp_attachment_service.delete_attachment(attachment_id)
    if not deleted:
        return jsonify({"ok": False, "error": "delete_failed"}), 500

    try:
        wp_event_service.log_event(
            package_id=attachment["package_id"],
            actor_id=_uid(),
            event_type=wp_event_service.EventType.ATTACHMENT_DELETED,
            summary=f"فایل حذف شد: {deleted['original_name']}",
            payload={"attachment_id": attachment_id},
        )
    except Exception:
        pass

    return jsonify({"ok": True, "message": "پیوست حذف شد"})