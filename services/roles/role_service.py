"""سرویس نقش و مجوز — منبع واحد حقیقت دسترسی‌ها.

جایگزین بررسی‌های پراکنده‌ی ``session.get("role")`` در کل برنامه.

قواعد:
    * هر کاربر می‌تواند چند نقش داشته باشد؛ مجوزهای مؤثر او **اجتماع**
      مجوزهای همه‌ی نقش‌های فعالش است.
    * اگر کاربری هیچ ردیفی در ``user_roles`` نداشته باشد، از نقش قدیمی
      ``users.role`` برای سازگاری عقب‌رو استفاده می‌شود.
    * نقش‌های سیستمی (``is_system=1``) قابل حذف نیستند.
    * صفحات قابل مشاهده هم مثل مجوزها اجتماع گرفته می‌شوند؛ نقشی که
      فهرست صفحاتش خالی است، صفحاتش از روی مجوزها استنتاج می‌شود.
"""

import json

from database.connection import get_connection
# ★ ماژول را import می‌کنیم نه نام‌ها را: فهرست صفحه‌ها هنگام بالا آمدن اپ
# با security.pages.sync_with_app() بازسازی می‌شود؛ binding با-مقدار
# ALWAYS_VISIBLE مقدار کهنه را نگه می‌داشت و صفحه‌های همیشه‌باز تازه‌کشف‌شده
# از دست می‌رفتند. pages_for_permissions/sanitize_pages تابع‌اند و globals
# را در زمان فراخوانی می‌خوانند، ولی برای یکدستی همه از ماژول می‌آیند.
from security import pages as pages_module
from security.permissions import ALL_PERMISSIONS, sanitize

# ────────────────────────────────────────────────────────────
# نقش‌های پیش‌فرض
# ────────────────────────────────────────────────────────────
#: (کد، عنوان، رنگ، ترتیب، شرح، مجوزها)
DEFAULT_ROLES = [
    (
        "admin",
        "مدیر نرم‌افزار",
        "#c53030",
        1,
        "دسترسی کامل به تمام بخش‌های سیستم",
        list(ALL_PERMISSIONS),
    ),
    (
        "manager",
        "مدیر",
        "#1b698b",
        2,
        "مدیریت پکیج‌ها، کاربران و گزارش‌ها",
        [
            "wp.view.all", "wp.create", "wp.edit", "wp.assign", "wp.close",
            "wp.archive", "wp.reopen", "wp.delete", "wp.bulk", "wp.export",
            "wp.alarms", "wp.manage_stages",
            "docs.view", "docs.search", "docs.groups", "docs.assign",
            "data.departments", "data.contractors", "data.contract_types",
            "data.calendar",
            "reports.view", "reports.export",
            "system.users", "system.users.manage", "system.roles",
        ],
    ),
    (
        "doc_controller",
        "کنترل مستندات",
        "#d69e2e",
        3,
        "ثبت، ارجاع و پیگیری پکیج‌های سند",
        [
            "wp.view.all", "wp.create", "wp.edit", "wp.assign", "wp.close",
            "wp.archive", "wp.reopen", "wp.bulk", "wp.export", "wp.alarms",
            "wp.manage_stages",
            "docs.view", "docs.search", "docs.assign",
            "reports.view", "reports.export",
        ],
    ),
    (
        "supervisor",
        "سرپرست",
        "#c05621",
        4,
        "سرپرستی کارشناسان: مشاهده و مدیریت کارهای تحت نظارت",
        [
            "wp.view.own", "wp.view.department", "wp.create", "wp.edit",
            "wp.assign", "wp.close", "wp.archive", "wp.bulk", "wp.export",
            "wp.alarms",
            "docs.view", "docs.search",
            "reports.view", "reports.export",
        ],
    ),
    (
        "expert",
        "کارشناس",
        "#805ad5",
        5,
        "کارشناس: فقط کارهای ارجاع‌شده به خود را می‌بیند",
        [
            "wp.view.own", "wp.create", "wp.edit", "wp.export", "wp.alarms",
            "docs.view", "docs.search",
        ],
    ),
]

#: نگاشت نقش قدیمی → مجوزها (برای کاربران بدون ردیف user_roles)
LEGACY_ROLE_MAP = {
    "admin": "admin",
    "manager": "manager",
    "doc_controller": "doc_controller",
    "supervisor": "supervisor",
    "expert": "expert",
}


def _row_to_dict(row):
    """تبدیل ردیف نقش به دیکشنری با مجوزها و صفحات پارس‌شده."""
    if not row:
        return None
    data = dict(row)
    for key, cleaner, fallback in (
        ("permissions", sanitize, []),
        ("pages", pages_module.sanitize_pages, []),
    ):
        raw = data.get(key) or "[]"
        try:
            codes = json.loads(raw)
        except (ValueError, TypeError):
            codes = []
        if not isinstance(codes, list):
            codes = []
        data[key] = cleaner(codes) if codes else fallback
    return data


# ════════════════════════════════════════════════════════════
# خواندن نقش‌ها
# ════════════════════════════════════════════════════════════
def list_roles(only_active=False):
    """فهرست نقش‌ها با تعداد کاربران هر نقش."""
    connection = get_connection()
    try:
        sql = """
            SELECT r.*,
                   (SELECT COUNT(*) FROM user_roles ur
                    WHERE ur.role_id = r.id) AS user_count
            FROM roles r
        """
        params = []
        if only_active:
            sql += " WHERE r.is_active = 1"
        sql += " ORDER BY r.sort_order, r.id"
        return [_row_to_dict(r) for r in connection.execute(sql, params).fetchall()]
    finally:
        connection.close()


def get_role(role_id):
    """یک نقش با شناسه."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT * FROM roles WHERE id = ?", (role_id,)
        ).fetchone()
        return _row_to_dict(row)
    finally:
        connection.close()


def get_role_by_code(code):
    """یک نقش با کد."""
    if not code:
        return None
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT * FROM roles WHERE code = ?", (code,)
        ).fetchone()
        return _row_to_dict(row)
    finally:
        connection.close()


# ════════════════════════════════════════════════════════════
# مجوزهای کاربر
# ════════════════════════════════════════════════════════════
def user_permissions(user_id):
    """مجموعه‌ی مجوزهای مؤثر کاربر.

    اجتماع مجوزهای همه‌ی نقش‌های فعال. اگر کاربر هیچ نقشی نداشته باشد،
    نقش قدیمی ``users.role`` ملاک است.
    """
    if not user_id:
        return set()

    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT r.permissions
            FROM user_roles ur
            JOIN roles r ON r.id = ur.role_id
            WHERE ur.user_id = ? AND r.is_active = 1
        """, (user_id,)).fetchall()

        if rows:
            codes = set()
            for row in rows:
                try:
                    codes.update(json.loads(row["permissions"] or "[]"))
                except (ValueError, TypeError):
                    continue
            return set(sanitize(codes))

        # ── سازگاری عقب‌رو: نقش قدیمی ──
        user = connection.execute(
            "SELECT role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not user:
            return set()

        legacy_code = LEGACY_ROLE_MAP.get(user["role"] or "expert", "expert")
        role = connection.execute(
            "SELECT permissions FROM roles WHERE code = ?", (legacy_code,)
        ).fetchone()
        if not role:
            return set()
        try:
            return set(sanitize(json.loads(role["permissions"] or "[]")))
        except (ValueError, TypeError):
            return set()
    finally:
        connection.close()


def user_pages(user_id, permissions=None):
    """مجموعه‌ی صفحات قابل مشاهده‌ی مؤثر کاربر.

    اجتماع صفحات همه‌ی نقش‌های فعال. نقشی که فهرست ``pages`` خالی دارد،
    صفحاتش از روی مجوزهای خودش استنتاج می‌شود.

    :param permissions: اگر از قبل محاسبه شده، برای صرفه‌جویی در کوئری
    """
    if not user_id:
        return set(pages_module.ALWAYS_VISIBLE)

    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT r.pages, r.permissions
            FROM user_roles ur
            JOIN roles r ON r.id = ur.role_id
            WHERE ur.user_id = ? AND r.is_active = 1
        """, (user_id,)).fetchall()

        if not rows:
            # ── سازگاری عقب‌رو: نقش قدیمی ──
            if permissions is None:
                permissions = user_permissions(user_id)
            return pages_module.pages_for_permissions(permissions)

        pages = set(pages_module.ALWAYS_VISIBLE)
        for row in rows:
            try:
                explicit = pages_module.sanitize_pages(json.loads(row["pages"] or "[]"))
            except (ValueError, TypeError):
                explicit = []

            if explicit:
                pages.update(explicit)
                continue

            # نقش بدون فهرست صریح → استنتاج از مجوزها
            try:
                perms = json.loads(row["permissions"] or "[]")
            except (ValueError, TypeError):
                perms = []
            pages.update(pages_module.pages_for_permissions(perms))

        return pages
    finally:
        connection.close()


def user_roles(user_id):
    """نقش‌های تخصیص‌یافته به یک کاربر."""
    if not user_id:
        return []
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT r.id, r.title, r.code, r.color, ur.is_primary
            FROM user_roles ur
            JOIN roles r ON r.id = ur.role_id
            WHERE ur.user_id = ?
            ORDER BY ur.is_primary DESC, r.sort_order
        """, (user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        connection.close()


def primary_role_code(user_id):
    """کد نقش اصلی کاربر (برای نمایش)."""
    roles = user_roles(user_id)
    if roles:
        return roles[0]["code"]
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return row["role"] if row else "expert"
    finally:
        connection.close()


# ════════════════════════════════════════════════════════════
# نوشتن نقش
# ════════════════════════════════════════════════════════════
def create_role(data):
    """ایجاد نقش جدید."""
    errors = validate_role(data)
    if errors:
        return {"success": False, "errors": errors}

    title = (data.get("title") or "").strip()
    code = (data.get("code") or "").strip()

    if get_role_by_code(code):
        return {"success": False,
                "errors": {"code": "این کد قبلاً استفاده شده است"}}

    connection = get_connection()
    try:
        dup = connection.execute(
            "SELECT id FROM roles WHERE title = ?", (title,)
        ).fetchone()
        if dup:
            return {"success": False,
                    "errors": {"title": "این عنوان قبلاً ثبت شده است"}}

        cursor = connection.execute("""
            INSERT INTO roles
            (title, code, color, description, permissions, pages,
             is_system, sort_order, is_active)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?)
        """, (
            title,
            code,
            data.get("color") or "#1b698b",
            (data.get("description") or "").strip() or None,
            json.dumps(sanitize(data.get("permissions") or []), ensure_ascii=False),
            json.dumps(pages_module.sanitize_pages(data.get("pages") or []), ensure_ascii=False),
            int(data.get("sort_order") or 0),
            1 if data.get("is_active", True) else 0,
        ))
        connection.commit()
        return {"success": True, "id": cursor.lastrowid}
    finally:
        connection.close()


def update_role(role_id, data):
    """به‌روزرسانی نقش موجود."""
    existing = get_role(role_id)
    if not existing:
        return {"success": False, "errors": {"general": "نقش یافت نشد"}}

    errors = validate_role(data)
    if errors:
        return {"success": False, "errors": errors}

    title = (data.get("title") or "").strip()
    code = (data.get("code") or "").strip()

    connection = get_connection()
    try:
        dup = connection.execute(
            "SELECT id FROM roles WHERE title = ? AND id <> ?",
            (title, role_id),
        ).fetchone()
        if dup:
            return {"success": False,
                    "errors": {"title": "این عنوان قبلاً ثبت شده است"}}

        dup = connection.execute(
            "SELECT id FROM roles WHERE code = ? AND id <> ?",
            (code, role_id),
        ).fetchone()
        if dup:
            return {"success": False,
                    "errors": {"code": "این کد قبلاً استفاده شده است"}}

        # ★ کد نقش‌های سیستمی قابل تغییر نیست (کلید سازگاری عقب‌رو)
        if existing["is_system"]:
            code = existing["code"]

        connection.execute("""
            UPDATE roles SET
                title = ?, code = ?, color = ?, description = ?,
                permissions = ?, pages = ?, sort_order = ?, is_active = ?
            WHERE id = ?
        """, (
            title,
            code,
            data.get("color") or "#1b698b",
            (data.get("description") or "").strip() or None,
            json.dumps(sanitize(data.get("permissions") or []), ensure_ascii=False),
            json.dumps(pages_module.sanitize_pages(data.get("pages") or []), ensure_ascii=False),
            int(data.get("sort_order") or existing["sort_order"] or 0),
            1 if data.get("is_active", existing["is_active"]) else 0,
            role_id,
        ))
        connection.commit()
        return {"success": True}
    finally:
        connection.close()


def delete_role(role_id):
    """حذف نقش — نقش سیستمی یا نقش دارای کاربر حذف نمی‌شود."""
    existing = get_role(role_id)
    if not existing:
        return {"success": False, "errors": {"general": "نقش یافت نشد"}}

    if existing["is_system"]:
        return {"success": False,
                "errors": {"general": "نقش‌های سیستمی قابل حذف نیستند"}}

    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT COUNT(*) AS c FROM user_roles WHERE role_id = ?",
            (role_id,),
        ).fetchone()
        if row and row["c"] > 0:
            return {"success": False, "errors": {
                "general": f"این نقش به {row['c']} کاربر تخصیص یافته "
                           f"و قابل حذف نیست"
            }}

        connection.execute("DELETE FROM roles WHERE id = ?", (role_id,))
        connection.commit()
        return {"success": True}
    finally:
        connection.close()


def toggle_role(role_id):
    """فعال/غیرفعال کردن نقش."""
    existing = get_role(role_id)
    if not existing:
        return {"success": False}

    if existing["is_system"] and existing["is_active"]:
        return {"success": False,
                "errors": {"general": "نقش‌های سیستمی غیرفعال نمی‌شوند"}}

    new_status = 0 if existing["is_active"] else 1
    connection = get_connection()
    try:
        connection.execute(
            "UPDATE roles SET is_active = ? WHERE id = ?",
            (new_status, role_id),
        )
        connection.commit()
        return {"success": True, "is_active": new_status}
    finally:
        connection.close()


def validate_role(data):
    """اعتبارسنجی داده‌های فرم نقش."""
    errors = {}

    title = (data.get("title") or "").strip()
    if not title:
        errors["title"] = "عنوان نقش الزامی است"
    elif len(title) > 100:
        errors["title"] = "عنوان نباید بیشتر از ۱۰۰ کاراکتر باشد"

    code = (data.get("code") or "").strip()
    if not code:
        errors["code"] = "کد نقش الزامی است"
    elif not code.replace("_", "").replace(".", "").isalnum():
        errors["code"] = "کد فقط می‌تواند شامل حرف، رقم، نقطه و زیرخط باشد"
    elif len(code) > 50:
        errors["code"] = "کد نباید بیشتر از ۵۰ کاراکتر باشد"
    elif not code.isascii():
        errors["code"] = "کد باید با حروف انگلیسی نوشته شود"

    return errors


# ════════════════════════════════════════════════════════════
# تخصیص نقش به کاربر
# ════════════════════════════════════════════════════════════
def set_user_roles(user_id, role_ids, primary_role_id=None, assigned_by=None):
    """جایگزینی کامل نقش‌های یک کاربر."""
    if not user_id:
        return {"success": False, "errors": {"general": "کاربر نامعتبر است"}}

    role_ids = [int(r) for r in (role_ids or []) if r]

    connection = get_connection()
    try:
        user = connection.execute(
            "SELECT id FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not user:
            return {"success": False, "errors": {"general": "کاربر یافت نشد"}}

        # اعتبارسنجی نقش‌ها
        if role_ids:
            marks = ",".join("?" * len(role_ids))
            found = {
                r["id"] for r in connection.execute(
                    f"SELECT id FROM roles WHERE id IN ({marks})", role_ids
                ).fetchall()
            }
            invalid = set(role_ids) - found
            if invalid:
                return {"success": False,
                        "errors": {"general": "نقش نامعتبر انتخاب شده است"}}

        connection.execute(
            "DELETE FROM user_roles WHERE user_id = ?", (user_id,)
        )

        if primary_role_id and primary_role_id in role_ids:
            primary = int(primary_role_id)
        else:
            primary = role_ids[0] if role_ids else None

        for rid in role_ids:
            connection.execute("""
                INSERT INTO user_roles
                (user_id, role_id, is_primary, assigned_by)
                VALUES (?, ?, ?, ?)
            """, (user_id, rid, 1 if rid == primary else 0, assigned_by))

        # ★ همگام‌سازی ستون قدیمی users.role
        if primary:
            row = connection.execute(
                "SELECT code FROM roles WHERE id = ?", (primary,)
            ).fetchone()
            if row:
                legacy = row["code"] if row["code"] in LEGACY_ROLE_MAP else "expert"
                connection.execute(
                    "UPDATE users SET role = ? WHERE id = ?", (legacy, user_id)
                )

        connection.commit()
        return {"success": True, "count": len(role_ids)}
    finally:
        connection.close()


def assign_role_to_users(role_id, user_ids, assigned_by=None):
    """افزودن یک نقش به چند کاربر هم‌زمان."""
    role = get_role(role_id)
    if not role:
        return {"success": False, "errors": {"general": "نقش یافت نشد"}}

    user_ids = [int(u) for u in (user_ids or []) if u]
    if not user_ids:
        return {"success": False,
                "errors": {"general": "هیچ کاربری انتخاب نشده است"}}

    connection = get_connection()
    try:
        added = 0
        for uid in user_ids:
            exists = connection.execute(
                "SELECT id FROM user_roles WHERE user_id = ? AND role_id = ?",
                (uid, role_id),
            ).fetchone()
            if exists:
                continue
            has_any = connection.execute(
                "SELECT COUNT(*) AS c FROM user_roles WHERE user_id = ?",
                (uid,),
            ).fetchone()["c"]
            connection.execute("""
                INSERT INTO user_roles
                (user_id, role_id, is_primary, assigned_by)
                VALUES (?, ?, ?, ?)
            """, (uid, role_id, 1 if not has_any else 0, assigned_by))
            added += 1
        connection.commit()
        return {"success": True, "added": added, "total": len(user_ids)}
    finally:
        connection.close()


def remove_role_from_user(user_id, role_id):
    """حذف یک نقش از یک کاربر."""
    connection = get_connection()
    try:
        connection.execute(
            "DELETE FROM user_roles WHERE user_id = ? AND role_id = ?",
            (user_id, role_id),
        )
        # اگر نقش اصلی حذف شد، اولین نقش باقی‌مانده اصلی شود
        remaining = connection.execute("""
            SELECT id, role_id FROM user_roles
            WHERE user_id = ? ORDER BY is_primary DESC, id
        """, (user_id,)).fetchall()
        if remaining:
            connection.execute(
                "UPDATE user_roles SET is_primary = 0 WHERE user_id = ?",
                (user_id,),
            )
            connection.execute(
                "UPDATE user_roles SET is_primary = 1 WHERE id = ?",
                (remaining[0]["id"],),
            )
            row = connection.execute(
                "SELECT code FROM roles WHERE id = ?",
                (remaining[0]["role_id"],),
            ).fetchone()
            if row:
                legacy = row["code"] if row["code"] in LEGACY_ROLE_MAP else "expert"
                connection.execute(
                    "UPDATE users SET role = ? WHERE id = ?", (legacy, user_id)
                )
        connection.commit()
        return {"success": True}
    finally:
        connection.close()


def users_with_roles(only_active=True):
    """فهرست کاربران همراه با نقش‌هایشان — برای صفحه‌ی تخصیص نقش."""
    connection = get_connection()
    try:
        sql = """
            SELECT u.id, u.username, u.full_name, u.role AS legacy_role,
                   u.is_active, u.department_id, d.title AS department_title
            FROM users u
            LEFT JOIN departments d ON d.id = u.department_id
        """
        if only_active:
            sql += " WHERE u.is_active = 1"
        sql += " ORDER BY u.full_name"

        users = [dict(r) for r in connection.execute(sql).fetchall()]
        if not users:
            return []

        marks = ",".join("?" * len(users))
        rows = connection.execute(f"""
            SELECT ur.user_id, r.id, r.title, r.code, r.color, ur.is_primary
            FROM user_roles ur
            JOIN roles r ON r.id = ur.role_id
            WHERE ur.user_id IN ({marks})
            ORDER BY ur.is_primary DESC, r.sort_order
        """, [u["id"] for u in users]).fetchall()

    finally:
        connection.close()

    by_user = {}
    for row in rows:
        by_user.setdefault(row["user_id"], []).append({
            "id": row["id"],
            "title": row["title"],
            "code": row["code"],
            "color": row["color"],
            "is_primary": row["is_primary"],
        })

    for user in users:
        user["roles"] = by_user.get(user["id"], [])
        user["role_ids"] = [r["id"] for r in user["roles"]]
        primary = [r["id"] for r in user["roles"] if r["is_primary"]]
        user["primary_role_id"] = primary[0] if primary else None

    return users


def ensure_default_roles():
    """درج نقش‌های پیش‌فرض اگر نبودند (بی‌خطر برای اجرای مکرر)."""
    connection = get_connection()
    try:
        inserted = 0
        for code, title, color, order, desc, perms in DEFAULT_ROLES:
            existing = connection.execute(
                "SELECT id FROM roles WHERE code = ?", (code,)
            ).fetchone()
            if existing:
                continue
            connection.execute("""
                INSERT INTO roles
                (title, code, color, description, permissions, pages,
                 is_system, sort_order, is_active)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?, 1)
            """, (
                title, code, color, desc,
                json.dumps(perms, ensure_ascii=False),
                json.dumps(sorted(pages_module.pages_for_permissions(perms)),
                           ensure_ascii=False),
                order,
            ))
            inserted += 1
        connection.commit()
        return inserted
    finally:
        connection.close()


def sync_system_role_permissions():
    """افزودن مجوزهای جدید به نقش‌های سیستمی موجود (فقط افزایشی).

    اگر نسخه‌ی جدید برنامه مجوز تازه‌ای اضافه کند، نقش‌های سیستمی که از قبل
    در دیتابیس هستند آن را نمی‌گیرند. این تابع فقط مجوزهای **غایب** را
    اضافه می‌کند و هیچ مجوزی را حذف نمی‌کند تا تنظیمات دستی ادمین حفظ شود.
    """
    connection = get_connection()
    try:
        updated = 0
        for code, _title, _color, _order, _desc, perms in DEFAULT_ROLES:
            row = connection.execute(
                "SELECT id, permissions FROM roles WHERE code = ?", (code,)
            ).fetchone()
            if not row:
                continue

            try:
                current = set(json.loads(row["permissions"] or "[]"))
            except (ValueError, TypeError):
                current = set()

            missing = [p for p in perms if p not in current]
            if not missing:
                continue

            merged = sorted(current | set(missing))
            connection.execute(
                "UPDATE roles SET permissions = ? WHERE id = ?",
                (json.dumps(merged, ensure_ascii=False), row["id"]),
            )
            updated += 1

        connection.commit()
        return updated
    finally:
        connection.close()


def sync_system_role_pages():
    """پر کردن فهرست صفحات نقش‌های سیستمی که هنوز خالی است.

    نقش‌هایی که ادمین فهرست صفحاتشان را دستی تنظیم کرده، دست‌نخورده
    می‌مانند؛ فقط نقش‌های خالی از روی مجوزهایشان پر می‌شوند.
    """
    connection = get_connection()
    try:
        updated = 0
        for code, _title, _color, _order, _desc, perms in DEFAULT_ROLES:
            row = connection.execute(
                "SELECT id, pages, permissions FROM roles WHERE code = ?", (code,)
            ).fetchone()
            if not row:
                continue

            try:
                current = pages_module.sanitize_pages(json.loads(row["pages"] or "[]"))
            except (ValueError, TypeError):
                current = []
            if current:
                continue

            try:
                role_perms = json.loads(row["permissions"] or "[]")
            except (ValueError, TypeError):
                role_perms = perms

            pages = sorted(pages_module.pages_for_permissions(role_perms or perms))
            connection.execute(
                "UPDATE roles SET pages = ? WHERE id = ?",
                (json.dumps(pages, ensure_ascii=False), row["id"]),
            )
            updated += 1

        connection.commit()
        return updated
    finally:
        connection.close()


def backfill_user_roles():
    """تخصیص نقش به کاربران بدون ردیف user_roles بر اساس users.role."""
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT u.id, u.role FROM users u
            WHERE NOT EXISTS (
                SELECT 1 FROM user_roles ur WHERE ur.user_id = u.id
            )
        """).fetchall()

        count = 0
        for row in rows:
            code = LEGACY_ROLE_MAP.get(row["role"] or "expert", "expert")
            role = connection.execute(
                "SELECT id FROM roles WHERE code = ?", (code,)
            ).fetchone()
            if not role:
                continue
            connection.execute("""
                INSERT INTO user_roles (user_id, role_id, is_primary)
                VALUES (?, ?, 1)
            """, (row["id"], role["id"]))
            count += 1
        connection.commit()
        return count
    finally:
        connection.close()


__all__ = [
    "DEFAULT_ROLES",
    "LEGACY_ROLE_MAP",
    "list_roles",
    "get_role",
    "get_role_by_code",
    "user_permissions",
    "user_pages",
    "user_roles",
    "primary_role_code",
    "create_role",
    "update_role",
    "delete_role",
    "toggle_role",
    "validate_role",
    "set_user_roles",
    "assign_role_to_users",
    "remove_role_from_user",
    "users_with_roles",
    "ensure_default_roles",
    "sync_system_role_permissions",
    "sync_system_role_pages",
    "backfill_user_roles",
]
