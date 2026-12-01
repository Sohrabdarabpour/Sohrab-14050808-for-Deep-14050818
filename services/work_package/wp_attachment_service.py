"""سرویس پیوست‌های پکیج سند.

مسیر ذخیره: instance/uploads/packages/<dfc_code>/<uuid>.<ext>
"""

import hashlib
import mimetypes
import os
import uuid

from config import Config
from database.connection import get_connection
from services.work_package.wp_preview_service import (
    can_preview as _can_preview,
    preview_kind as preview_kind_of,
    previewable_exts,
)


# ============================================================
# ★ تنظیمات
# ============================================================
# اگر ALLOWED_UPLOAD_EXTENSIONS در Config نبود، از این استفاده می‌شود
_DEFAULT_ALLOWED = {
    "pdf", "doc", "docx", "docm", "xls", "xlsx", "xlsm",
    "ppt", "pptx", "pptm", "txt", "csv", "rtf", "odt", "ods",
    "jpg", "jpeg", "jfif", "png", "gif", "bmp", "webp", "svg",
    "heic", "heif", "tiff", "tif",
    "mp4", "mov", "avi", "mkv", "webm", "mpg", "mpeg",
    "mp3", "wav", "ogg", "m4a", "aac",
    "zip", "rar", "7z", "tar", "gz",
    "dwg", "dxf", "step", "stp", "iges", "igs", "rvt", "ifc",
    "mpp", "vsd", "vsdx",
    "msg", "eml",
    "djvu",
}

_DEFAULT_PREVIEWABLE = previewable_exts()


def _allowed_exts():
    return getattr(Config, "ALLOWED_UPLOAD_EXTENSIONS", _DEFAULT_ALLOWED)


def _previewable_exts():
    """فهرست پسوندهای قابل پیش‌نمایش.

    همیشه از ``wp_preview_service`` گرفته می‌شود تا فهرست پیکربندی، این
    ماژول و رفتار واقعی سرو کردن فایل یک منبع حقیقت داشته باشند.
    """
    return previewable_exts()


# ============================================================
# ★ مسیرهای امن
# ============================================================
def _package_dir(dfc_code: str, *, create: bool = True) -> str:
    """مسیر پوشه‌ی سند؛ در حالت پیش‌فرض ساخته می‌شود اگر نبود."""
    root = getattr(
        Config, "WORK_PACKAGE_UPLOAD_ROOT",
        os.path.join(Config.BASE_DIR, "instance", "uploads", "packages")
    )
    path = os.path.join(root, dfc_code)
    if create:
        os.makedirs(path, exist_ok=True)
    return path


def _safe_ext(filename: str) -> str:
    if not filename or "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def is_allowed(filename: str) -> bool:
    ext = _safe_ext(filename)
    return bool(ext) and ext in _allowed_exts()


def is_previewable(filename: str, mime: str | None = None) -> bool:
    """آیا می‌توان این فایل را در مرورگر پیش‌نمایش کرد؟

    منطق واحد در ``wp_preview_service`` است تا فهرست پسوندها و رفتار واقعی
    سرویس هرگز از هم جدا نشوند.
    """
    ext = _safe_ext(filename)
    if ext in _previewable_exts():
        return True
    return _can_preview(filename, mime)


def _guess_mime(filename: str) -> str:
    mime, _ = mimetypes.guess_type(filename)
    return mime or "application/octet-stream"


# ============================================================
# ★ آپلود استریمی
# ============================================================
def save_stream(
    package_id: int,
    file_storage,
    *,
    kind: str = "other",
    description: str | None = None,
    uploaded_by: int | None = None,
    parent_attachment_id: int | None = None,
    correspondence_id: int | None = None,
) -> dict:
    """
    ذخیره‌ی فایل به‌صورت استریمی.

    Args:
        package_id: شناسه پکیج سند
        file_storage: شیء werkzeug FileStorage
        kind: scan | letter | evidence | response | other
        description: توضیح
        uploaded_by: شناسه آپلودکننده
        parent_attachment_id: پیوست والد (برای نسخه‌ها)
        correspondence_id: قلم مکاتبه‌ای که این فایل به آن تعلق دارد

    Returns:
        dict با اطلاعات فایل

    Raises:
        ValueError: پسوند نامجاز یا حجم بیش از حد
    """
    # خواندن DFC_CODE از دیتابیس
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT dfc_code FROM document_packages WHERE id = ?",
            (package_id,),
        ).fetchone()
        if not row:
            raise ValueError("سند پیدا نشد")
        dfc_code = row["dfc_code"]
    finally:
        connection.close()

    original_name = (file_storage.filename or "").strip()
    if not original_name:
        raise ValueError("نام فایل خالی است")
    if not is_allowed(original_name):
        raise ValueError(
            f"پسوند فایل مجاز نیست: {_safe_ext(original_name) or 'بدون پسوند'}"
        )

    ext = _safe_ext(original_name)
    stored_name = f"{uuid.uuid4().hex}.{ext}" if ext else uuid.uuid4().hex
    folder = _package_dir(dfc_code)
    filepath = os.path.join(folder, stored_name)

    # نوشتن استریمی + SHA-256
    hasher = hashlib.sha256()
    total_size = 0
    chunk_size = 1024 * 1024
    max_size = getattr(Config, "MAX_UPLOAD_SIZE_BYTES", None)

    try:
        with open(filepath, "wb") as out:
            while True:
                chunk = file_storage.stream.read(chunk_size)
                if not chunk:
                    break
                hasher.update(chunk)
                out.write(chunk)
                total_size += len(chunk)

                if max_size is not None and total_size > max_size:
                    out.close()
                    os.remove(filepath)
                    raise ValueError(
                        f"حجم فایل بیش از حد مجاز ({max_size} بایت) است"
                    )
    except Exception:
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except OSError:
                pass
        raise

    mime = _guess_mime(original_name)
    previewable = 1 if is_previewable(original_name, mime) else 0

    # ثبت در دیتابیس
    connection = get_connection()
    try:
        cursor = connection.execute("""
            INSERT INTO document_package_attachments
            (package_id, parent_attachment_id, correspondence_id, original_name,
             stored_name, mime, size, sha256, kind, description, previewable,
             uploaded_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            package_id, parent_attachment_id, correspondence_id, original_name,
            stored_name, mime, total_size, hasher.hexdigest(), kind, description,
            previewable, uploaded_by,
        ))
        connection.commit()
        attachment_id = cursor.lastrowid
    finally:
        connection.close()

    return {
        "id": attachment_id,
        "package_id": package_id,
        "correspondence_id": correspondence_id,
        "dfc_code": dfc_code,
        "original_name": original_name,
        "stored_name": stored_name,
        "mime": mime,
        "size": total_size,
        "sha256": hasher.hexdigest(),
        "previewable": bool(previewable),
        "path": filepath,
    }


# ============================================================
# ★ خواندن / حذف
# ============================================================
_KIND_ICONS = {
    "image": "fa-file-image",
    "video": "fa-file-video",
    "audio": "fa-file-audio",
    "pdf": "fa-file-pdf",
    "office": "fa-file-lines",
    "text": "fa-file-lines",
    "none": "fa-file",
}


def _decorate(attachment: dict) -> dict:
    """
    پرکردن فیلدهای محاسبه‌شده روی یک پیوست.

    ``previewable`` در پایگاه داده هنگام آپلود ذخیره می‌شود، پس اگر فهرست
    پسوندهای قابل پیش‌نمایش بعداً گسترش یابد مقدار قدیمی کهنه می‌ماند (مثلاً
    ``docx`` که تازه پشتیبانی شده). اینجا همیشه از نو محاسبه می‌شود تا رکورد
    ذخیره‌شده و رفتار واقعی سرویس یکسان بمانند.
    """
    filename = attachment.get("original_name") or ""
    kind = preview_kind_of(filename, attachment.get("mime"))
    attachment["previewable"] = is_previewable(filename, attachment.get("mime"))
    attachment["preview_kind"] = kind
    attachment["icon"] = _KIND_ICONS.get(kind, "fa-file")
    if attachment.get("stored_name") and attachment.get("dfc_code"):
        folder = _package_dir(attachment["dfc_code"], create=False)
        attachment["file_exists"] = os.path.exists(
            os.path.join(folder, attachment["stored_name"])
        )
    else:
        attachment["file_exists"] = False
    return attachment


def get_attachment(attachment_id: int) -> dict | None:
    connection = get_connection()
    try:
        row = connection.execute("""
            SELECT a.*, p.dfc_code
            FROM document_package_attachments a
            JOIN document_packages p ON p.id = a.package_id
            WHERE a.id = ?
        """, (attachment_id,)).fetchone()
        return _decorate(dict(row)) if row else None
    finally:
        connection.close()


def list_attachments(package_id: int) -> list[dict]:
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT a.*, p.dfc_code, u.full_name AS uploaded_by_name
            FROM document_package_attachments a
            JOIN document_packages p ON p.id = a.package_id
            LEFT JOIN users u ON u.id = a.uploaded_by
            WHERE a.package_id = ?
            ORDER BY a.created_at DESC, a.id DESC
        """, (package_id,)).fetchall()
        items = [_decorate(dict(r)) for r in rows]

        # ★ برچسب مکاتبه‌ی متصل — تا کاربر بداند هر پیوست به کدام نامه تعلق دارد
        linked_ids = sorted({
            it["correspondence_id"] for it in items
            if it.get("correspondence_id")
        })
        labels = {}
        if linked_ids:
            placeholders = ",".join("?" * len(linked_ids))
            try:
                corr_rows = connection.execute(
                    f"""SELECT id, kind, letter_no, subject, direction
                        FROM document_package_correspondence
                        WHERE id IN ({placeholders})""",
                    linked_ids,
                ).fetchall()
                labels = {r["id"]: dict(r) for r in corr_rows}
            except Exception:  # noqa: BLE001 — برچسب اختیاری است
                labels = {}

        for it in items:
            cid = it.get("correspondence_id")
            meta = labels.get(cid) if cid else None
            it["correspondence_label"] = (
                (meta.get("subject") or meta.get("letter_no") or "") if meta else ""
            )
            it["correspondence_kind"] = (meta or {}).get("kind") or ""
            it["correspondence_letter_no"] = (meta or {}).get("letter_no") or ""
        return items
    finally:
        connection.close()


def absolute_path(attachment: dict) -> str:
    folder = _package_dir(attachment["dfc_code"], create=False)
    return os.path.join(folder, attachment["stored_name"])


def delete_attachment(attachment_id: int) -> dict | None:
    attachment = get_attachment(attachment_id)
    if not attachment:
        return None

    filepath = absolute_path(attachment)
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except OSError:
        pass

    connection = get_connection()
    try:
        connection.execute(
            "DELETE FROM document_package_attachments WHERE id = ?",
            (attachment_id,),
        )
        connection.commit()
    finally:
        connection.close()

    return attachment


def human_size(size: int) -> str:
    if size is None:
        return "-"
    size = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"