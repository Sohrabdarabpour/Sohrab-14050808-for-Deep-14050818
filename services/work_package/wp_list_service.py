"""ساخت شرط‌های فیلتر فهرست پکیج‌ها — منبع واحد حقیقت.

صفحه‌ی فهرست، خروجی اکسل و نسخه‌ی چاپی هر سه از همین‌جا استفاده می‌کنند
تا فیلترها هرگز از هم جدا نشوند.
"""

from helpers.date_helper import DateHelper
from services.work_package import wp_access_service, wp_service

# ★ گزینه‌های مرتب‌سازی — فقط مقادیر مجاز (جلوگیری از SQL injection)
ORDER_MAP = {
    "newest": "p.id DESC",
    "oldest": "p.id ASC",
    "due": "CASE WHEN p.response_due_date IS NULL "
           "THEN 1 ELSE 0 END, p.response_due_date ASC",
    "overdue": "p.overdue_days DESC, p.id DESC",
}

SCOPE_LABELS = {
    "all": "همه",
    "open": "اسناد در جریان",
    "final": "پایان‌یافته",
    "archived": "بایگانی",
}


def build_where(*, stage=None, scope="all", search="", overdue_only=False,
                date_from="", date_to="", contractor_id=None, viewer_id=None,
                permissions=None):
    """برگرداندن ``(where_sql, params)`` بر اساس فیلترهای صفحه‌ی فهرست.

    اگر ``viewer_id`` داده شود، دامنه‌ی دید کاربر هم اعمال می‌شود:
    کارشناس فقط کارهای خودش و سرپرست کارهای کارشناسانش را می‌بیند.
    """
    where = ["1=1"]
    params = []

    # ★ دامنه‌ی دید کاربر — اول اعمال می‌شود تا هیچ فیلتری آن را نپوشاند
    if viewer_id:
        scope_fragment, scope_params = wp_access_service.scope_sql(
            viewer_id, permissions
        )
        where.append(scope_fragment)
        params.extend(scope_params)

    if stage:
        where.append("p.stage = ?")
        params.append(stage)
    elif scope == "open":
        marks = ",".join("?" * len(wp_service.OPEN_STAGES))
        where.append(f"p.stage IN ({marks})")
        params.extend(wp_service.OPEN_STAGES)
    elif scope == "final":
        marks = ",".join("?" * len(wp_service.FINAL_STAGES))
        where.append(f"p.stage IN ({marks})")
        params.extend(wp_service.FINAL_STAGES)
    elif scope == "archived":
        where.append("(p.stage = ? OR p.archived_at IS NOT NULL)")
        params.append(wp_service.Stage.ARCHIVED)

    if overdue_only:
        where.append("p.is_overdue = 1")

    if search:
        where.append("""
            (p.dfc_code LIKE ? OR p.subject LIKE ?
             OR p.contract_number LIKE ? OR p.sender_ref_no LIKE ?
             OR p.work_package_code LIKE ?)
        """)
        like = f"%{search}%"
        params += [like, like, like, like, like]

    if contractor_id:
        where.append("p.contractor_id = ?")
        params.append(contractor_id)

    # ★ تاریخ‌ها در پایگاه داده میلادی YYYY/MM/DD ذخیره می‌شوند؛
    #   ورودی کاربر شمسی است و باید تبدیل شود.
    g_from = DateHelper.convert_to_gregorian(date_from) if date_from else None
    g_to = DateHelper.convert_to_gregorian(date_to) if date_to else None
    if g_from and g_from[:1].isdigit():
        where.append("COALESCE(p.date_received, p.date_letter) >= ?")
        params.append(g_from)
    if g_to and g_to[:1].isdigit():
        where.append("COALESCE(p.date_received, p.date_letter) <= ?")
        params.append(g_to)

    return " AND ".join(where), params


def order_sql(sort):
    """SQL مرتب‌سازی برای کلید مرتب‌سازی داده‌شده."""
    return ORDER_MAP.get(sort, ORDER_MAP["newest"])


#: ستون‌های مشترک انتخاب + JOINها
SELECT_COLUMNS = """
    p.*,
    c.name AS contractor_name,
    u.full_name AS registered_by_name
"""

SELECT_JOINS = """
    FROM document_packages p
    LEFT JOIN contractors c ON c.id = p.contractor_id
    LEFT JOIN users u ON u.id = p.registered_by
"""


def fetch_packages(connection, where_sql, params, sort="newest",
                   limit=None, offset=0):
    """خواندن ردیف‌های پکیج با فیلتر و مرتب‌سازی داده‌شده."""
    sql = (
        f"SELECT {SELECT_COLUMNS} {SELECT_JOINS} "
        f"WHERE {where_sql} ORDER BY {order_sql(sort)}"
    )
    query_params = list(params)
    if limit is not None:
        sql += " LIMIT ? OFFSET ?"
        query_params += [limit, offset]
    return [dict(r) for r in connection.execute(sql, query_params).fetchall()]


def count_packages(connection, where_sql, params):
    """شمارش ردیف‌های منطبق با فیلتر."""
    return connection.execute(
        f"SELECT COUNT(*) AS c {SELECT_JOINS} WHERE {where_sql}",
        list(params),
    ).fetchone()["c"]


__all__ = [
    "ORDER_MAP",
    "SCOPE_LABELS",
    "build_where",
    "order_sql",
    "fetch_packages",
    "count_packages",
]
