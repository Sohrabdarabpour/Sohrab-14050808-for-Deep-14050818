"""نمایش فقط‌خواندنی سند بایگانی (جدول قدیمی `documents`).

این صفحه تنها بازمانده‌ی مسیر اسناد قدیمی است و عمداً نگه داشته شده،
چون نتایج «جستجوی پیشرفته»، اعلان‌ها، کارتابل و داشبورد به آن لینک می‌دهند
و ۸۷۸۹ سند تاریخی هنوز در جدول `documents` قرار دارند.

مسیر ثبت/گردش/بایگانی اسناد جدید در بخش «پکیج‌های سند» است.
"""

import logging

from flask import (
    current_app, flash, redirect, render_template, session, url_for,
)

from database.connection import get_connection
from helpers.date_helper import DateHelper
from security.decorators import has_any_permission

from .bp import documents_bp


logger = logging.getLogger(__name__)


# ============================================================
# ★ مجوزهای مشاهده‌ی همه‌ی اسناد بایگانی
# ============================================================
PRIVILEGED_PERMISSIONS = ("wp.view.all", "wp.view.department")


# ============================================================
# ★ مشاهده کامل سند بایگانی (فقط‌خواندنی)
# ============================================================
@documents_bp.route("/view/<int:doc_id>", methods=["GET"])
def view_document(doc_id):
    """صفحه‌ی کامل مشاهده یک سند بایگانی.

    ★ دسترسی:
      ─────────────────────────────────────────────────
      دارندگان wp.view.all / wp.view.department → همه اسناد
      expert → فقط اسناد خودش + اسنادی که یادداشت دارد
      ─────────────────────────────────────────────────
    """
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("auth.login"))

    is_privileged = has_any_permission(*PRIVILEGED_PERMISSIONS)

    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT d.*,
                   s.title AS status_title, s.color AS status_color,
                   a.title AS area_title,
                   dep.title AS department_title,
                   g.title AS group_title,
                   sg.title AS subgroup_title,
                   u.full_name AS user_full_name,
                   u.username AS user_username,
                   u.avatar AS user_avatar
            FROM documents d
            LEFT JOIN document_statuses s ON s.id = d.status_id
            LEFT JOIN areas a ON a.id = d.area_id
            LEFT JOIN departments dep ON dep.id = d.department_id
            LEFT JOIN document_groups g ON g.id = d.group_id
            LEFT JOIN document_subgroups sg ON sg.id = d.subgroup_id
            LEFT JOIN users u ON u.id = d.user_id
            WHERE d.id = ?
        """, (doc_id,)).fetchone()

        if not row:
            flash("سند مورد نظر پیدا نشد.", "danger")
            return redirect(url_for("search.index"))

        doc = dict(row)

        # ─── چک دسترسی ───
        has_access = False
        if is_privileged:
            has_access = True
        elif doc.get("user_id") == user_id:
            has_access = True
        else:
            note_row = conn.execute("""
                SELECT 1 FROM document_notes
                WHERE document_id = ?
                  AND (user_id = ? OR assigned_to = ?)
                LIMIT 1
            """, (doc_id, user_id, user_id)).fetchone()
            has_access = bool(note_row)

        if not has_access:
            flash("دسترسی به این سند ندارید.", "danger")
            return redirect(url_for("search.index"))
    finally:
        conn.close()

    # ─── تبدیل تاریخ‌ها به شمسی ───
    for field in (
        "date_letter", "date_received", "date_referral", "deadline",
        "response_announce_date", "created_at", "updated_at",
    ):
        if doc.get(field):
            try:
                doc[field] = DateHelper.format_jalali(doc[field])
            except Exception:
                logger.debug("view_document: تبدیل تاریخ %s ناموفق", field)

    if current_app.debug:
        logger.debug(
            "view_document doc_id=%s user_id=%s role=%s",
            doc_id, user_id, role,
        )

    return render_template(
        "documents/view.html",
        doc=doc,
        is_admin=is_privileged,
    )


__all__ = ["view_document", "PRIVILEGED_PERMISSIONS"]
