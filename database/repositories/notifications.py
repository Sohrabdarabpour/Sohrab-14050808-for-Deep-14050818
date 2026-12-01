"""عملیات دیتابیس — اعلان‌ها

این فایل بخشی از تفکیک ماژول بزرگ init_db.py است؛ برای اصلاح هر موضوع
فقط همین فایل را باز کنید.
"""

import logging
import os
from datetime import datetime

from config import Config

from ..connection import get_connection
from helpers.date_helper import now_tehran, now_tehran_str


logger = logging.getLogger(__name__)


def create_notification(
    user_id,
    title,
    message=None,
    link=None,
    notification_type="info",
    category="system",
    document_id=None,
    assignment_id=None,
    alarm_id=None,
    created_at=None,
):
    """ایجاد اعلان — با اتصال به موجودیت مرتبط در مدل جدید."""
    created_at = created_at or now_tehran_str()

    connection = get_connection()
    try:
        cursor = connection.execute("""
            INSERT INTO notifications
            (user_id, title, message, link, notification_type, category,
             document_id, assignment_id, alarm_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, title, message, link, notification_type, category,
            document_id, assignment_id, alarm_id, created_at,
        ))
        connection.commit()
        return cursor.lastrowid
    except Exception as e:
        connection.rollback()
        logger.exception(f"خطا در ایجاد نوتیفیکیشن: {e}")
        return None
    finally:
        connection.close()


_CONTEXT_SQL = """
    SELECT n.*,
           p.id               AS package_id,
           p.subject          AS package_subject,
           COALESCE(p.legacy_package_code, p.dfc_code) AS package_code,
           p.stage            AS package_stage,
           p.is_overdue       AS package_is_overdue,
           a.status           AS assignment_status
    FROM notifications n
    LEFT JOIN document_packages p ON p.id = n.document_id
    LEFT JOIN document_package_assignments a ON a.id = n.assignment_id
"""


def get_user_notifications(user_id, unread_only=False, limit=50, offset=0, category=None):
    """اعلان‌های یک کاربر همراه با زمینهٔ پکیج/ارجاع."""
    connection = get_connection()
    try:
        sql = _CONTEXT_SQL + " WHERE n.user_id = ? AND n.is_dismissed = 0"
        params = [user_id]
        if unread_only:
            sql += " AND n.is_read = 0"
        if category:
            sql += " AND n.category = ?"
            params.append(category)
        sql += " ORDER BY n.created_at DESC, n.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        return [dict(r) for r in connection.execute(sql, params).fetchall()]
    finally:
        connection.close()


def get_notification(notification_id, user_id=None):
    """یک اعلان با زمینه — در صورت تعیین user_id فقط اگر مالک باشد."""
    connection = get_connection()
    try:
        sql = _CONTEXT_SQL + " WHERE n.id = ?"
        params = [notification_id]
        if user_id is not None:
            sql += " AND n.user_id = ?"
            params.append(user_id)
        row = connection.execute(sql, params).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def count_user_notifications(user_id, unread_only=False):
    connection = get_connection()
    try:
        sql = "SELECT COUNT(*) AS cnt FROM notifications WHERE user_id = ? AND is_dismissed = 0"
        if unread_only:
            sql += " AND is_read = 0"
        row = connection.execute(sql, (user_id,)).fetchone()
        return int(row["cnt"] or 0)
    finally:
        connection.close()


def get_unread_notifications_count(user_id):
    connection = get_connection()
    try:
        row = connection.execute("""
            SELECT COUNT(*) AS cnt
            FROM notifications
            WHERE user_id = ? AND is_read = 0 AND is_dismissed = 0
        """, (user_id,)).fetchone()
        return int(row["cnt"] or 0)
    finally:
        connection.close()


def mark_notification_read(notification_id):
    """علامت‌گذاری نوتیفیکیشن به عنوان خوانده‌شده"""
    connection = get_connection()
    try:
        connection.execute("""
            UPDATE notifications
            SET is_read = 1,
                read_at = ?
            WHERE id = ?
        """, (now_tehran_str(), notification_id))
        connection.commit()
        return True
    except Exception as e:
        connection.rollback()
        logger.exception(f"خطا در read notification: {e}")
        return False
    finally:
        connection.close()


def mark_all_notifications_read(user_id, category=None):
    connection = get_connection()
    try:
        sql = """
            UPDATE notifications
            SET is_read = 1,
                read_at = ?
            WHERE user_id = ? AND is_read = 0
        """
        params = [now_tehran_str(), user_id]
        if category:
            sql += " AND category = ?"
            params.append(category)
        connection.execute(sql, params)
        connection.commit()
        return True
    except Exception as e:
        connection.rollback()
        return False
    finally:
        connection.close()


def dismiss_notification(notification_id):
    connection = get_connection()
    try:
        connection.execute("""
            UPDATE notifications
            SET is_dismissed = 1, is_read = 1
            WHERE id = ?
        """, (notification_id,))
        connection.commit()
        return True
    except Exception as e:
        connection.rollback()
        return False
    finally:
        connection.close()


def mark_notification_unread(notification_id):
    """
    علامت‌گذاری نوتیفیکیشن به عنوان نخوانده
    
    - is_read = 0
    - read_at = NULL
    """
    connection = get_connection()
    try:
        connection.execute("""
            UPDATE notifications
            SET is_read = 0,
                read_at = NULL
            WHERE id = ?
        """, (notification_id,))
        connection.commit()
        return True
    except Exception as e:
        connection.rollback()
        logger.exception(f"خطا در unread notification: {e}")
        return False
    finally:
        connection.close()


__all__ = [
    "create_notification",
    "get_user_notifications",
    "get_notification",
    "count_user_notifications",
    "get_unread_notifications_count",
    "mark_notification_read",
    "mark_all_notifications_read",
    "dismiss_notification",
    "mark_notification_unread",
]
