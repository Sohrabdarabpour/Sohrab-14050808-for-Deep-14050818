"""عملیات گروهی روی فهرست پکیج‌ها.

عملیات‌های گروهی به‌جای SQL مستقیم، از همان سرویس‌های تک‌سندی
(``wp_service.close_package`` / ``wp_service.archive_package``) استفاده می‌کنند
تا قواعد چرخه‌ی عمر، رویدادها و مجوزها یکسان بمانند.

هر سند جداگانه بررسی می‌شود؛ چون انتقال مرحله برای همه مجاز نیست،
نتیجه به‌صورت «موفق/ناموفق با دلیل» برگردانده می‌شود.
"""

import logging

from services.work_package import wp_service

logger = logging.getLogger(__name__)

#: نقش‌های مجاز — هم‌راستا با ``close_package_api`` و ``archive_package_api``
BULK_ROLES = ("admin", "manager", "supervisor")

BULK_ACTIONS = {
    "close": "بستن",
    "archive": "بایگانی",
}


def _load_targets(connection, package_ids):
    """خواندن کد و مرحله‌ی اسناد هدف (فقط برای پیام نتیجه)."""
    if not package_ids:
        return {}
    marks = ",".join("?" * len(package_ids))
    rows = connection.execute(
        f"SELECT id, dfc_code, stage, archived_at FROM document_packages "
        f"WHERE id IN ({marks})",
        list(package_ids),
    ).fetchall()
    return {r["id"]: dict(r) for r in rows}


def run_bulk(connection, action, package_ids, actor_id, *, reason=None):
    """اجرای عملیات گروهی روی اسناد انتخاب‌شده.

    Args:
        connection: اتصال باز (فقط برای خواندن متادیتای پیام).
        action: ``"close"`` یا ``"archive"``.
        package_ids: فهرست شناسه‌های انتخاب‌شده.
        actor_id: شناسه‌ی کاربر اجراکننده.
        reason: دلیل اختیاری (برای بایگانی).

    Returns:
        دیکشنری شامل ``ok``, ``action``, ``done`` (فهرست موفق),
        ``failed`` (فهرست ``{code, error}``), ``message``.
    """
    if action not in BULK_ACTIONS:
        return {
            "ok": False,
            "error": f"عملیات ناشناخته: {action}",
            "done": [],
            "failed": [],
        }

    # ★ شناسه‌های تکراری/نامعتبر حذف شوند
    unique_ids = []
    for raw in package_ids or []:
        try:
            value = int(raw)
        except (TypeError, ValueError):
            continue
        if value > 0 and value not in unique_ids:
            unique_ids.append(value)

    if not unique_ids:
        return {
            "ok": False,
            "error": "هیچ سندی انتخاب نشده است",
            "action": action,
            "done": [],
            "failed": [],
        }

    # ★ سقف ایمنی — از عملیات گروهی ناخواسته روی کل پایگاه جلوگیری می‌کند
    max_items = 200
    if len(unique_ids) > max_items:
        return {
            "ok": False,
            "error": f"حداکثر {max_items} سند در هر عملیات گروهی مجاز است.",
            "action": action,
            "done": [],
            "failed": [],
        }

    meta = _load_targets(connection, unique_ids)
    done = []
    failed = []

    for package_id in unique_ids:
        info = meta.get(package_id)
        if not info:
            failed.append({"id": package_id, "code": f"#{package_id}",
                           "error": "سند پیدا نشد"})
            continue

        code = info.get("dfc_code") or f"#{package_id}"

        if action == "close":
            result = wp_service.close_package(
                package_id, actor_id=actor_id,
                final_result=None,
                final_result_notes=None,
            )
        else:
            result = wp_service.archive_package(
                package_id, actor_id=actor_id,
                reason=reason or "بایگانی گروهی",
            )

        if result.get("ok"):
            done.append({"id": package_id, "code": code})
        else:
            failed.append({
                "id": package_id,
                "code": code,
                "error": result.get("error") or "خطای نامشخص",
            })

    label = BULK_ACTIONS[action]
    if not failed:
        message = f"{label} {len(done)} سند با موفقیت انجام شد."
    elif not done:
        message = (
            f"هیچ سندی {label} نشد — {len(failed)} مورد رد شد."
        )
    else:
        message = (
            f"{label} {len(done)} سند انجام شد؛ "
            f"{len(failed)} مورد رد شد."
        )

    return {
        "ok": bool(done),
        "action": action,
        "action_label": label,
        "done": done,
        "failed": failed,
        "message": message,
    }


__all__ = ["BULK_ACTIONS", "BULK_ROLES", "run_bulk"]
