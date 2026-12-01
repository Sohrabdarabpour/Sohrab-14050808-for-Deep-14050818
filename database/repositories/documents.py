"""عملیات دیتابیس — پکیج‌های سند

یادداشت‌ها و رویدادهای جریان کاری در `document_notes` بر اساس شناسه‌ی
سند قدیمی (`document_id`) ذخیره شده‌اند. این ماژول آن شناسه را به
پکیج سند متناظر نگاشت می‌کند تا لایه‌های بالاتر بدون تغییر کار کنند.
"""

import logging

from ..connection import get_connection


logger = logging.getLogger(__name__)


def get_document(doc_id):
    """بازگرداندن پکیج سند بر اساس شناسه.

    `doc_id` معمولاً شناسه‌ی خود پکیج است؛ برای سازگاری با لینک‌های
    قدیمی، شناسه‌ی سند قدیمی (`documents.id`) هم پذیرفته می‌شود.
    اولویت با شناسه‌ی پکیج است چون دامنه‌ی مرجع کنونی همین است.
    """
    if not doc_id:
        return None

    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT p.*,
                   s.title AS status_title,
                   s.code AS status_code,
                   s.color AS status_color,
                   u.full_name AS user_full_name,
                   u.full_name AS expert_name,
                   dep.title AS department_title,
                   g.title AS document_group,
                   sg.title AS sub_group,
                   COALESCE(p.legacy_package_code, p.dfc_code) AS code_dfc,
                   p.current_expert_id AS user_id,
                   p.response_status_text AS doc_response_status
            FROM document_packages p
            LEFT JOIN document_statuses s ON s.id = p.status_id
            LEFT JOIN users u ON u.id = p.current_expert_id
            LEFT JOIN departments dep ON dep.id = p.department_id
            LEFT JOIN document_groups g ON g.id = p.group_id
            LEFT JOIN document_subgroups sg ON sg.id = p.subgroup_id
            WHERE p.id = ?
               OR p.legacy_id = ?
            ORDER BY CASE WHEN p.id = ? THEN 0 ELSE 1 END
            LIMIT 1
            """,
            (doc_id, doc_id, doc_id),
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def resolve_legacy_id(doc_id):
    """تبدیل هر شناسه‌ی سند/پکیج به شناسه‌ی پکیج سند.

    جدول‌های `document_notes` و `notifications` مقدار `document_id` را
    در دامنه‌ی شناسه‌ی پکیج سند نگه می‌دارند. اگر شناسه‌ی قدیمی
    (`documents.id`) ارسال شود، از طریق `legacy_id` به پکیج متناظر
    تبدیل می‌شود تا هر دو مسیر به یک ردیف اشاره کنند.
    """
    if not doc_id:
        return doc_id

    try:
        doc_id = int(doc_id)
    except (TypeError, ValueError):
        return doc_id

    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id FROM document_packages
            WHERE id = ?
               OR legacy_id = ?
            ORDER BY CASE WHEN id = ? THEN 0 ELSE 1 END
            LIMIT 1
            """,
            (doc_id, doc_id, doc_id),
        ).fetchone()
        return row["id"] if row else doc_id
    except Exception:
        logger.exception("خطا در تبدیل شناسه‌ی سند %s", doc_id)
        return doc_id
    finally:
        connection.close()


def get_department_supervisor(department_id):
    connection = get_connection()
    try:
        row = connection.execute("""
            SELECT u.id, u.full_name, u.username, u.avatar
            FROM departments d
            JOIN users u ON u.id = d.supervisor_id
            WHERE d.id = ?
        """, (department_id,)).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


__all__ = [
    "get_document",
    "resolve_legacy_id",
    "get_department_supervisor",
]
