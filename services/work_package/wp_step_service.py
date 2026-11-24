"""سرویس مراحل پکیج سند (9 مرحله چرخه حیات).

جدول ``document_package_steps`` برای ثبت پیشرفت هر پکیج در چرخه کاری
۹ مرحله‌ای استفاده می‌شود و مبنای نمایش تایم‌لاین و محاسبه پیشرفت است.
"""

import logging

from database.connection import get_connection
from helpers.date_helper import now_tehran_str
from services.work_package import wp_event_service

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════
# ★ عناوین مراحل — مرجع واحد نمایش در همه صفحات
# ════════════════════════════════════════════════════════════════
STEP_TITLES = {
    1: "ثبت اطلاعات اولیه",
    2: "اسکن و آپلود",
    3: "ارسال به مدیریت",
    4: "بازگشت از مدیریت",
    5: "ارجاع به کارشناسان",
    6: "تهیه پاسخ کارشناس",
    7: "تایید سرپرست",
    8: "تایید مدیریت",
    9: "ثبت نتیجه نهایی",
}

TOTAL_STEPS = len(STEP_TITLES)


def _title_for(step_number):
    """عنوان مرحله را برمی‌گرداند و در صورت ناشناخته بودن مقدار پیش‌فرض می‌سازد."""
    return STEP_TITLES.get(step_number, f"مرحله {step_number}")


# ════════════════════════════════════════════════════════════════
# ★ ثبت / به‌روزرسانی مرحله
# ════════════════════════════════════════════════════════════════
def log_step(
    package_id,
    step_number,
    status="done",
    user_id=None,
    notes=None,
    started_at=None,
    completed_at=None,
):
    """مرحله‌ای را برای پکیج ثبت یا به‌روزرسانی می‌کند.

    Args:
        package_id: شناسه پکیج سند.
        step_number: شماره مرحله (۱ تا ۹).
        status: وضعیت مرحله (``pending`` / ``in_progress`` / ``done``).
        user_id: شناسه کاربری که مرحله را انجام داده است.
        notes: یادداشت اختیاری.
        started_at: زمان شروع؛ در صورت خالی‌بودن از زمان جاری استفاده می‌شود.
        completed_at: زمان پایان؛ برای وضعیت ``done`` به‌صورت خودکار پر می‌شود.

    Returns:
        bool: ``True`` در صورت موفقیت.
    """
    if not package_id or not step_number:
        logger.warning("log_step: پارامترهای ناقص package_id=%s step=%s", package_id, step_number)
        return False

    connection = get_connection()
    try:
        now_value = now_tehran_str()
        existing = connection.execute(
            "SELECT id, started_at FROM document_package_steps "
            "WHERE package_id = ? AND step_number = ?",
            (package_id, step_number),
        ).fetchone()

        start_value = started_at or (existing["started_at"] if existing else None) or now_value
        complete_value = completed_at
        if status == "done" and not complete_value:
            complete_value = now_value

        if existing:
            connection.execute(
                "UPDATE document_package_steps "
                "SET step_status = ?, completed_by = ?, notes = ?, "
                "    started_at = ?, completed_at = ? "
                "WHERE id = ?",
                (status, user_id, notes, start_value, complete_value, existing["id"]),
            )
        else:
            connection.execute(
                "INSERT INTO document_package_steps "
                "(package_id, step_number, step_title, step_status, "
                " started_at, completed_at, completed_by, notes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    package_id,
                    step_number,
                    _title_for(step_number),
                    status,
                    start_value,
                    complete_value,
                    user_id,
                    notes,
                    now_value,
                ),
            )

        connection.commit()
        logger.debug(
            "مرحله %s برای پکیج %s با وضعیت %s ثبت شد", step_number, package_id, status
        )

        # ثبت رویداد در تایم‌لاین پکیج (در صورت موفقیت، خطا نباید کل عملیات را بشکند)
        try:
            wp_event_service.log_event(
                package_id=package_id,
                event_type="step_changed",
                summary=f"{_title_for(step_number)} — {status}",
                actor_id=user_id,
                payload={"step_number": step_number, "status": status},
            )
        except Exception:  # noqa: BLE001
            logger.exception("log_step: ثبت رویداد مرحله ناموفق بود (package=%s)", package_id)

        return True
    except Exception:  # noqa: BLE001
        logger.exception("log_step failed (package=%s step=%s)", package_id, step_number)
        return False
    finally:
        connection.close()


# ════════════════════════════════════════════════════════════════
# ★ خواندن مراحل
# ════════════════════════════════════════════════════════════════
def get_steps(package_id):
    """همه مراحل ثبت‌شده یک پکیج را مرتب برمی‌گرداند."""
    if not package_id:
        return []

    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT s.*, u.full_name AS completed_by_name "
            "FROM document_package_steps s "
            "LEFT JOIN users u ON u.id = s.completed_by "
            "WHERE s.package_id = ? "
            "ORDER BY s.step_number ASC",
            (package_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    except Exception:  # noqa: BLE001
        logger.exception("get_steps failed (package=%s)", package_id)
        return []
    finally:
        connection.close()


def get_current_step(package_id):
    """شماره آخرین مرحله تکمیل‌شده را برمی‌گرداند (۰ اگر چیزی ثبت نشده باشد)."""
    if not package_id:
        return 0

    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT MAX(step_number) AS last_step "
            "FROM document_package_steps "
            "WHERE package_id = ? AND step_status = 'done'",
            (package_id,),
        ).fetchone()
        return (row["last_step"] or 0) if row else 0
    except Exception:  # noqa: BLE001
        logger.exception("get_current_step failed (package=%s)", package_id)
        return 0
    finally:
        connection.close()
