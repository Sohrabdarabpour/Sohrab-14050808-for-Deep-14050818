"""سرویس دامنه‌ی دید پکیج‌های سند — منبع واحد حقیقت.

قاعده‌ی دسترسی:
    * **کارشناس** (``wp.view.own``): فقط پکیج‌هایی که به او ارجاع شده یا
      خودش ثبت کرده است.
    * **سرپرست** (``wp.view.department``): کارهای خودش به‌علاوه‌ی کارهای
      همه‌ی کارشناسان تحت نظارتش.
    * **مدیر/کنترل مستندات** (``wp.view.all``): همه‌ی پکیج‌ها بدون محدودیت.

این ماژول هم برای صفحه‌ی فهرست و هم برای صفحه‌ی نمایش و هم برای
خروجی‌های اکسل/چاپ استفاده می‌شود تا هیچ مسیری از فیلتر جا نیفتد.
"""

from database.connection import get_connection
from services.roles import role_service

#: مجوزهای مربوط به دامنه‌ی دید پکیج
SCOPE_PERMISSIONS = ("wp.view.all", "wp.view.department", "wp.view.own")


def _supervisor_children(user_id):
    """شناسه‌ی کارشناسانی که تحت نظارت این سرپرست هستند.

    دو مسیر تشخیص داده می‌شود:
        ۱. ``users.supervisor_id`` که صریحاً همان سرپرست را نشان می‌دهد.
        ۲. ``departments.supervisor_id`` که سرپرستِ کل یک دپارتمان است؛
           در این حالت همه‌ی اعضای آن دپارتمان زیرمجموعه‌اند.
    """
    connection = get_connection()
    try:
        ids = set()

        # ── مسیر ۱: سرپرست مستقیم ──
        for row in connection.execute(
            "SELECT id FROM users WHERE supervisor_id = ?", (user_id,)
        ).fetchall():
            ids.add(row["id"])

        # ── مسیر ۲: سرپرست دپارتمان ──
        dept_rows = connection.execute(
            "SELECT id FROM departments WHERE supervisor_id = ?", (user_id,)
        ).fetchall()
        for dept in dept_rows:
            for row in connection.execute(
                "SELECT id FROM users WHERE department_id = ?", (dept["id"],)
            ).fetchall():
                ids.add(row["id"])

        ids.discard(user_id)
        return ids
    finally:
        connection.close()


def visible_user_ids(user_id, permissions=None):
    """شناسه‌ی کاربرانی که کارهایشان برای این کاربر دیدنی است.

    Returns:
        ``None`` یعنی بدون محدودیت (همه‌ی پکیج‌ها).
        در غیر این صورت یک ``set`` از شناسه‌ی کاربران.
    """
    if not user_id:
        return set()

    perms = permissions if permissions is not None else role_service.user_permissions(user_id)

    if "wp.view.all" in perms:
        return None

    visible = {user_id}

    if "wp.view.department" in perms:
        visible |= _supervisor_children(user_id)

    return visible


def has_full_visibility(user_id, permissions=None):
    """آیا کاربر همه‌ی پکیج‌ها را می‌بیند؟"""
    perms = permissions if permissions is not None else role_service.user_permissions(user_id)
    return "wp.view.all" in perms


# ════════════════════════════════════════════════════════════
# شرط SQL برای فیلتر فهرست
# ════════════════════════════════════════════════════════════
def scope_sql(user_id, permissions=None):
    """برگرداندن ``(where_fragment, params)`` برای محدود کردن فهرست پکیج‌ها.

    پکیج دیدنی است اگر:
        * ثبت‌کننده‌اش خود کاربر (یا یکی از زیرمجموعه‌ها) باشد، یا
        * ارجاعی به یکی از کاربران دیدنی داشته باشد.
    """
    visible = visible_user_ids(user_id, permissions)
    if visible is None:
        return "1=1", []

    if not visible:
        return "1=0", []

    ids = sorted(visible)
    marks = ",".join("?" * len(ids))
    fragment = (
        f"(p.registered_by IN ({marks}) "
        f"OR EXISTS (SELECT 1 FROM document_package_assignments a "
        f"WHERE a.package_id = p.id AND a.to_user_id IN ({marks})))"
    )
    return fragment, ids + ids


def can_view_package(user_id, package, permissions=None):
    """آیا این کاربر اجازه‌ی دیدن این پکیج را دارد؟

    ``package`` می‌تواند شناسه‌ی عددی، دیکشنری یا ``sqlite3.Row`` باشد.
    شناسه‌ی ناموجود → ``False`` (نه استثنا).
    """
    if not user_id or not package:
        return False

    is_dict = isinstance(package, dict)
    if is_dict:
        package_id = package.get("id")
        registered_by = package.get("registered_by")
    elif isinstance(package, int):
        package_id = package
        registered_by = None
    else:  # sqlite3.Row
        package_id = package["id"]
        registered_by = package["registered_by"]

    if not package_id:
        return False

    visible = visible_user_ids(user_id, permissions)

    connection = get_connection()
    try:
        # ── تأیید وجود سند وقتی فقط شناسه داریم ──
        if registered_by is None:
            row = connection.execute(
                "SELECT registered_by FROM document_packages WHERE id = ?",
                (package_id,),
            ).fetchone()
            if row is None:
                return False
            registered_by = row["registered_by"]

        # ── دید کامل: هر سند موجود ──
        if visible is None:
            return True

        # ── مالک سند ──
        if registered_by in visible:
            return True

        # ── ارجاع‌شده به یکی از مرئوسان ──
        row = connection.execute(
            "SELECT 1 FROM document_package_assignments "
            "WHERE package_id = ? AND to_user_id IN "
            f"({','.join('?' * len(visible))}) LIMIT 1",
            [package_id] + sorted(visible),
        ).fetchone()
        return row is not None
    finally:
        connection.close()


def visibility_label(user_id, permissions=None):
    """برچسب فارسی دامنه‌ی دید — برای نمایش در فهرست."""
    perms = permissions if permissions is not None else role_service.user_permissions(user_id)
    if "wp.view.all" in perms:
        return "همه پکیج‌ها"
    if "wp.view.department" in perms:
        return "کارهای من و کارشناسان تحت نظارت"
    return "فقط کارهای ارجاع‌شده به من"


__all__ = [
    "SCOPE_PERMISSIONS",
    "visible_user_ids",
    "has_full_visibility",
    "scope_sql",
    "can_view_package",
    "visibility_label",
]
