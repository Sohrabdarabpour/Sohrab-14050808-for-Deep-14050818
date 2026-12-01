"""گزارش‌های سازمانی روی جدول document_packages.

این ماژول گزارش‌هایی را بازمی‌گرداند که پیش‌تر روی جدول قدیمی documents
محاسبه می‌شدند، اما اکنون تماماً از جدول پکیج سند تغذیه می‌شوند:

- واحد سازمانی (unit/department)
- کارشناس
- پروژه
- پیمانکار
- دیرکرد
- وضعیت پاسخ
- دپارتمان
- ناحیه
"""

import logging

from database.connection import get_connection

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════
# ★ ابزارهای مشترک
# ════════════════════════════════════════════════════════════════

def _years(connection):
    """سال‌های موجود در پکیج‌ها، نزولی."""
    rows = connection.execute(
        "SELECT DISTINCT package_year FROM document_packages "
        "WHERE package_year IS NOT NULL ORDER BY package_year DESC"
    ).fetchall()
    return [row[0] for row in rows]


def _year_clause(requested_year):
    """بند WHERE و پارامترهای فیلتر سال."""
    text = str(requested_year or "all").strip()
    if not text or text == "all":
        return "", []
    try:
        return " AND p.package_year = ?", [int(text)]
    except (TypeError, ValueError):
        return "", []


def _rows(connection, sql, params):
    return [dict(row) for row in connection.execute(sql, params).fetchall()]


def _grouped(connection, expr, label, alias="label", extra_where="", params=()):
    """گزارش گروه‌بندی‌شده‌ی عمومی."""
    sql = f"""
        SELECT {expr} AS {alias}, COUNT(*) AS total
        FROM document_packages p
        WHERE 1 = 1 {extra_where}
        GROUP BY {expr}
        HAVING {expr} IS NOT NULL AND TRIM(CAST({expr} AS TEXT)) <> ''
        ORDER BY total DESC
    """
    return _rows(connection, sql, list(params))


# ════════════════════════════════════════════════════════════════
# ★ ۱. گزارش واحد سازمانی
# ════════════════════════════════════════════════════════════════
class OrganizationalReportService:
    """گزارش‌های تجمیعی روی جدول پکیج سند."""

    @staticmethod
    def units(requested_year="all"):
        """توزیع اسناد بر اساس واحد سازمانی (دپارتمان)."""
        connection = get_connection()
        try:
            where, params = _year_clause(requested_year)
            sql = f"""
                SELECT COALESCE(dep.title, 'بدون واحد') AS unit,
                       COUNT(*) AS total
                FROM document_packages p
                LEFT JOIN departments dep ON dep.id = p.department_id
                WHERE 1 = 1 {where}
                GROUP BY COALESCE(dep.title, 'بدون واحد')
                ORDER BY total DESC
            """
            return _rows(connection, sql, params)
        finally:
            connection.close()

    @staticmethod
    def experts(requested_year="all"):
        """توزیع اسناد بر اساس کارشناس مسئول."""
        connection = get_connection()
        try:
            where, params = _year_clause(requested_year)
            sql = f"""
                SELECT COALESCE(u.full_name, 'بدون کارشناس') AS expert_name,
                       COUNT(*) AS total
                FROM document_packages p
                LEFT JOIN users u ON u.id = p.current_expert_id
                WHERE 1 = 1 {where}
                GROUP BY COALESCE(u.full_name, 'بدون کارشناس')
                ORDER BY total DESC
            """
            return _rows(connection, sql, params)
        finally:
            connection.close()

    @staticmethod
    def projects(requested_year="all"):
        """توزیع اسناد بر اساس پروژه."""
        connection = get_connection()
        try:
            where, params = _year_clause(requested_year)
            sql = f"""
                SELECT COALESCE(pr.name, 'بدون پروژه') AS project_name,
                       COUNT(*) AS total
                FROM document_packages p
                LEFT JOIN projects pr ON pr.id = p.project_id
                WHERE 1 = 1 {where}
                GROUP BY COALESCE(pr.name, 'بدون پروژه')
                ORDER BY total DESC
            """
            return _rows(connection, sql, params)
        finally:
            connection.close()

    @staticmethod
    def contractors(requested_year="all"):
        """توزیع اسناد بر اساس پیمانکار."""
        connection = get_connection()
        try:
            where, params = _year_clause(requested_year)
            sql = f"""
                SELECT COALESCE(cn.name, 'بدون پیمانکار') AS contractor,
                       COUNT(*) AS total
                FROM document_packages p
                LEFT JOIN contractors cn ON cn.id = p.contractor_id
                WHERE 1 = 1 {where}
                GROUP BY COALESCE(cn.name, 'بدون پیمانکار')
                ORDER BY total DESC
            """
            return _rows(connection, sql, params)
        finally:
            connection.close()

    @staticmethod
    def delays(requested_year="all", limit=500):
        """اسناد دارای دیرکرد."""
        connection = get_connection()
        try:
            where, params = _year_clause(requested_year)
            sql = f"""
                SELECT p.id, p.dfc_code, p.work_package_code, p.subject,
                       p.deadline, p.date_referral, p.response_due_date,
                       p.overdue_days, p.final_delay, p.is_overdue,
                       dep.title AS department_title,
                       ar.title AS area_title,
                       u.full_name AS expert_name,
                       cn.name AS contractor_name,
                       pr.name AS project_name
                FROM document_packages p
                LEFT JOIN departments dep ON dep.id = p.department_id
                LEFT JOIN areas ar ON ar.id = p.area_id
                LEFT JOIN users u ON u.id = p.current_expert_id
                LEFT JOIN contractors cn ON cn.id = p.contractor_id
                LEFT JOIN projects pr ON pr.id = p.project_id
                WHERE (
                    (p.overdue_days IS NOT NULL AND p.overdue_days > 0)
                    OR (p.final_delay IS NOT NULL AND TRIM(p.final_delay) <> ''
                        AND CAST(p.final_delay AS REAL) > 0)
                ) {where}
                ORDER BY p.overdue_days DESC, p.id DESC
                LIMIT ?
            """
            return _rows(connection, sql, params + [limit])
        finally:
            connection.close()

    @staticmethod
    def years():
        """سال‌های موجود برای فیلتر."""
        connection = get_connection()
        try:
            return _years(connection)
        finally:
            connection.close()

    @staticmethod
    def total(requested_year="all"):
        """تعداد کل اسناد در بازه انتخابی."""
        connection = get_connection()
        try:
            where, params = _year_clause(requested_year)
            sql = "SELECT COUNT(*) FROM document_packages p WHERE 1 = 1 %s" % where
            return connection.execute(sql, params).fetchone()[0]
        finally:
            connection.close()
