"""سرویس هشدارها و اسکنر برای پکیج سند."""

import logging
from datetime import datetime

from database.connection import get_connection
from helpers.date_helper import now_tehran_str

from . import wp_sla_service

logger = logging.getLogger(__name__)


# ============================================================
# ★ انواع هشدار
# ============================================================
class AlarmType:
    ASSIGNMENT_DUE = "assignment_due"
    ASSIGNMENT_OVERDUE = "assignment_overdue"
    DOCUMENT_OVERDUE = "document_overdue"
    NO_ACTION = "no_action"


# ============================================================
# ★ ثبت هشدار (dedupe_key)
# ============================================================
ALARM_TITLES = {
    AlarmType.ASSIGNMENT_DUE: "نزدیک مهلت ارجاع",
    AlarmType.ASSIGNMENT_OVERDUE: "دیرکرد ارجاع",
    AlarmType.DOCUMENT_OVERDUE: "دیرکرد مهلت سند",
    AlarmType.NO_ACTION: "ارجاع بدون اقدام",
}

LEVEL_LABELS = {
    "info": "اطلاع",
    "warning": "هشدار",
    "critical": "بحرانی",
}


def _create_alarm(
    *, package_id: int, alarm_type: str, dedupe_key: str,
    target_user_id: int | None = None, assignment_id: int | None = None,
    level: str = "warning", due_at: str | None = None,
    title: str | None = None, message: str | None = None,
) -> int | None:
    """
    درج هشدار با dedupe در جدول document_package_alarms.

    اگر dedupe_key از قبل وجود داشته باشد، None برمی‌گرداند
    (یعنی این هشدار قبلاً ساخته شده و دوباره ساخته نمی‌شود).
    در صورت درج موفق، شناسه‌ی ردیف و همچنین یک اعلان در notifications
    برای همان کاربر ساخته می‌شود.
    """
    title = title or ALARM_TITLES.get(alarm_type, alarm_type)
    message = message or f"پکیج #{package_id} — {title}"

    connection = get_connection()
    try:
        existing = connection.execute(
            "SELECT id FROM document_package_alarms WHERE dedupe_key = ?",
            (dedupe_key,),
        ).fetchone()
        if existing:
            return None

        cursor = connection.execute("""
            INSERT INTO document_package_alarms
            (package_id, assignment_id, alarm_type, level, due_at,
             target_user_id, status, dedupe_key, title, message)
            VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?)
        """, (
            package_id, assignment_id, alarm_type, level, due_at,
            target_user_id, dedupe_key, title, message,
        ))
        alarm_id = cursor.lastrowid
        connection.commit()
    except Exception as e:  # noqa: BLE001 — نبود جدول/تکرار کلید نباید اسکن را متوقف کند
        connection.rollback()
        logger.warning("ثبت هشدار ناموفق (%s): %s", dedupe_key, e)
        return None
    finally:
        connection.close()

    # اعلان در کارتابل اعلان‌ها (خطای آن مانع ثبت هشدار نیست)
    _push_notification(
        alarm_id=alarm_id,
        user_id=target_user_id,
        title=f"[{LEVEL_LABELS.get(level, level)}] {title}",
        message=message,
        package_id=package_id,
        assignment_id=assignment_id,
    )
    return alarm_id


def _push_notification(
    *, user_id: int | None, title: str, message: str,
    package_id: int | None = None, alarm_id: int | None = None,
    assignment_id: int | None = None,
) -> int | None:
    """ثبت اعلان هشدار در جدول notifications با اتصال به پکیج/هشدار/ارجاع."""
    if not user_id:
        return None
    try:
        from database.repositories.notifications import create_notification
        notification_id = create_notification(
            user_id=user_id,
            title=title,
            message=message,
            link=f"/work-package/{package_id}" if package_id else None,
            notification_type="warning",
            category="alarm",
            document_id=package_id,
            assignment_id=assignment_id,
            alarm_id=alarm_id,
        )
    except Exception as e:  # noqa: BLE001 — اعلان نباید اسکن را متوقف کند
        logger.warning("ثبت اعلان هشدار ناموفق: %s", e)
        return None

    if alarm_id and notification_id:
        connection = get_connection()
        try:
            connection.execute("""
                UPDATE document_package_alarms
                SET status = 'sent', sent_at = ?
                WHERE id = ? AND status = 'pending'
            """, (now_tehran_str(), alarm_id))
            connection.commit()
        except Exception as e:  # noqa: BLE001
            connection.rollback()
            logger.warning("به‌روزرسانی وضعیت هشدار ناموفق: %s", e)
        finally:
            connection.close()

    return notification_id


# ============================================================
# ★ اسکن ارجاع‌ها
# ============================================================
def scan_assignments() -> dict:
    """اسکن ارجاع‌های فعال برای نزدیک مهلت / دیرکرد / بدون اقدام."""
    today = datetime.now().strftime("%Y/%m/%d")
    created = []

    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT a.*, p.dfc_code, p.work_package_code, p.subject
            FROM document_package_assignments a
            JOIN document_packages p ON p.id = a.package_id
            WHERE a.status IN ('pending', 'accepted', 'in_progress')
        """).fetchall()
    finally:
        connection.close()

    for a in rows:
        pkg_id = a["package_id"]
        a_id = a["id"]
        assignee = a["to_user_id"]
        due = a["due_date"]

        # بدون اقدام (۴۸ ساعت)
        if not a["read_at"]:
            try:
                created_dt = datetime.strptime(
                    a["created_at"][:19], "%Y-%m-%d %H:%M:%S"
                )
                hours = (datetime.now() - created_dt).total_seconds() / 3600
                if hours > 48:
                    key = f"pkg_assign:{a_id}:no_action:48h"
                    code = a["dfc_code"] or f"#{pkg_id}"
                    new_id = _create_alarm(
                        package_id=pkg_id,
                        assignment_id=a_id,
                        target_user_id=assignee,
                        alarm_type=AlarmType.NO_ACTION,
                        dedupe_key=key,
                        level="warning",
                        message=(
                            f"ارجاع سند {code} بیش از ۴۸ ساعت خوانده نشده است"
                        ),
                    )
                    if new_id:
                        created.append(new_id)
            except Exception:
                pass

        if not due:
            continue

        # دیرکرد
        overdue_days = wp_sla_service._working_days_between(due, today)

        if overdue_days == 0:
            key = f"pkg_assign:{a_id}:due:0d"
            new_id = _create_alarm(
                package_id=pkg_id,
                assignment_id=a_id,
                target_user_id=assignee,
                alarm_type=AlarmType.ASSIGNMENT_DUE,
                dedupe_key=key,
                level="info",
                due_at=due,
                message=(
                    f"مهلت ارجاع سند {a['dfc_code'] or '#' + str(pkg_id)} امروز است"
                ),
            )
            if new_id:
                created.append(new_id)

        if overdue_days > 0:
            for milestone in (1, 3, 7):
                if overdue_days >= milestone:
                    key = f"pkg_assign:{a_id}:overdue:{milestone}d"
                    level = "critical" if milestone >= 7 else "warning"
                    new_id = _create_alarm(
                        package_id=pkg_id,
                        assignment_id=a_id,
                        target_user_id=assignee,
                        alarm_type=AlarmType.ASSIGNMENT_OVERDUE,
                        dedupe_key=key,
                        level=level,
                        due_at=due,
                        message=(
                            f"ارجاع سند {a['dfc_code'] or '#' + str(pkg_id)} "
                            f"{overdue_days} روز کاری دیرکرد دارد"
                        ),
                    )
                    if new_id:
                        created.append(new_id)

    return {"ok": True, "created": created, "total": len(created)}


# ============================================================
# ★ اسکن اسناد (مهلت کل)
# ============================================================
def scan_packages() -> dict:
    """اسکن پکیج‌های سند فعال برای دیرکرد مهلت کل."""
    wp_sla_service.refresh_overdue_flags()

    today = datetime.now().strftime("%Y/%m/%d")
    created = []

    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT id, dfc_code, work_package_code, subject,
                   response_due_date, is_overdue, overdue_days, registered_by,
                   current_supervisor_id
            FROM document_packages
            WHERE stage NOT IN ('closed', 'archived', 'cancelled')
              AND response_due_date IS NOT NULL
        """).fetchall()
    finally:
        connection.close()

    for doc in rows:
        pkg_id = doc["id"]
        due = doc["response_due_date"]
        overdue_days = wp_sla_service._working_days_between(due, today)

        if overdue_days > 0:
            for milestone in (1, 3, 7, 14):
                if overdue_days >= milestone:
                    key = f"pkg_doc:{pkg_id}:overdue:{milestone}d"
                    level = "critical" if milestone >= 7 else "warning"
                    # به سرپرست یا ثبت‌کننده
                    target = doc["current_supervisor_id"] or doc["registered_by"]
                    new_id = _create_alarm(
                        package_id=pkg_id,
                        target_user_id=target,
                        alarm_type=AlarmType.DOCUMENT_OVERDUE,
                        dedupe_key=key,
                        level=level,
                        due_at=due,
                        message=(
                            f"سند {doc['dfc_code']} — مهلت پاسخ "
                            f"{overdue_days} روز کاری گذشته است"
                        ),
                    )
                    if new_id:
                        created.append(new_id)

    return {"ok": True, "created": created, "total": len(created)}


# ============================================================
# ★ خواندن و تأیید هشدارها
# ============================================================
def list_user_alarms(
    user_id: int, *, status: str | None = "pending",
    level: str | None = None, alarm_type: str | None = None,
    limit: int = 100,
) -> list[dict]:
    """هشدارهای یک کاربر (بحرانی‌ها اول).

    ``status`` می‌تواند ``'pending'``، ``'sent'``، ``'acked'``،
    ``'open'`` (یعنی pending+sent) یا ``None`` (همه) باشد.
    """
    sql = """
        SELECT a.*, p.subject, p.dfc_code, p.work_package_code, p.stage
        FROM document_package_alarms a
        JOIN document_packages p ON p.id = a.package_id
        WHERE a.target_user_id = ?
    """
    params: list = [user_id]

    if status == "open":
        sql += " AND a.status IN ('pending', 'sent')"
    elif status:
        sql += " AND a.status = ?"
        params.append(status)
    if level:
        sql += " AND a.level = ?"
        params.append(level)
    if alarm_type:
        sql += " AND a.alarm_type = ?"
        params.append(alarm_type)

    sql += """
        ORDER BY
          CASE a.status WHEN 'pending' THEN 1 WHEN 'sent' THEN 2 ELSE 3 END,
          CASE a.level
            WHEN 'critical' THEN 1
            WHEN 'warning' THEN 2
            ELSE 3
          END,
          a.created_at DESC
        LIMIT ?
    """
    params.append(limit)

    connection = get_connection()
    try:
        rows = connection.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        connection.close()


def alarm_stats(user_id: int) -> dict:
    """شمارش هشدارهای کاربر بر اساس وضعیت و سطح.

    ``open`` = شمار هشدارهای تأییدنشده (pending + sent).
    شمارنده‌های سطح فقط هشدارهای باز را می‌شمارند.
    """
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT status, level, COUNT(*) AS cnt
            FROM document_package_alarms
            WHERE target_user_id = ?
            GROUP BY status, level
        """, (user_id,)).fetchall()
    finally:
        connection.close()

    stats = {
        "total": 0, "open": 0,
        "pending": 0, "sent": 0, "acked": 0,
        "critical": 0, "warning": 0, "info": 0,
    }
    for r in rows:
        cnt = int(r["cnt"] or 0)
        stats["total"] += cnt
        if r["status"] in stats:
            stats[r["status"]] += cnt
        # شمارنده‌ی سطح فقط برای هشدارهای باز معنا دارد
        if r["status"] in ("pending", "sent") and r["level"] in stats:
            stats[r["level"]] += cnt
    stats["open"] = stats["pending"] + stats["sent"]
    return stats


def list_package_alarms(package_id: int, limit: int = 50) -> list[dict]:
    """همه‌ی هشدارهای یک پکیج (برای نمایش در صفحه‌ی پکیج)."""
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT a.*, u.full_name AS target_user_name
            FROM document_package_alarms a
            LEFT JOIN users u ON u.id = a.target_user_id
            WHERE a.package_id = ?
            ORDER BY a.created_at DESC
            LIMIT ?
        """, (package_id, limit)).fetchall()
        return [dict(r) for r in rows]
    finally:
        connection.close()


def ack_alarm(alarm_id: int, *, user_id: int | None = None) -> bool:
    """علامت‌گذاری هشدار به‌عنوان دیده‌شده."""
    connection = get_connection()
    try:
        sql = """
            UPDATE document_package_alarms
            SET status = 'acked', acked_at = ?
            WHERE id = ? AND status != 'acked'
        """
        params = [now_tehran_str(), alarm_id]
        if user_id:
            sql += " AND target_user_id = ?"
            params.append(user_id)
        cursor = connection.execute(sql, params)
        connection.commit()
        return cursor.rowcount > 0
    except Exception as e:  # noqa: BLE001
        connection.rollback()
        logger.warning("تأیید هشدار ناموفق: %s", e)
        return False
    finally:
        connection.close()


def count_user_alarms(user_id: int, *, status: str = "open") -> int:
    """تعداد هشدارهای باز یک کاربر (پیش‌فرض: pending + sent)."""
    connection = get_connection()
    try:
        if status == "open":
            row = connection.execute("""
                SELECT COUNT(*) AS cnt
                FROM document_package_alarms
                WHERE target_user_id = ? AND status IN ('pending', 'sent')
            """, (user_id,)).fetchone()
        else:
            row = connection.execute("""
                SELECT COUNT(*) AS cnt
                FROM document_package_alarms
                WHERE target_user_id = ? AND status = ?
            """, (user_id, status)).fetchone()
        return int(row["cnt"] or 0)
    finally:
        connection.close()


def ack_all_user_alarms(user_id: int, *, level: str | None = None) -> int:
    """تأیید گروهی همه‌ی هشدارهای باز یک کاربر. تعداد تغییر‌یافته را برمی‌گرداند."""
    sql = """
        UPDATE document_package_alarms
        SET status = 'acked', acked_at = ?
        WHERE target_user_id = ? AND status != 'acked'
    """
    params: list = [now_tehran_str(), user_id]
    if level:
        sql += " AND level = ?"
        params.append(level)

    connection = get_connection()
    try:
        cursor = connection.execute(sql, params)
        connection.commit()
        return cursor.rowcount
    except Exception as e:  # noqa: BLE001
        connection.rollback()
        logger.warning("تأیید گروهی هشدارها ناموفق: %s", e)
        return 0
    finally:
        connection.close()


# ============================================================
# ★ اسکنر کل
# ============================================================
def scan_all() -> dict:
    """اسکن کامل."""
    a = scan_assignments()
    p = scan_packages()
    return {
        "ok": True,
        "assignments": a,
        "packages": p,
        "total_created": a["total"] + p["total"],
    }