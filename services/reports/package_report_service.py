"""گزارش‌های تخصصی پکیج سند (Document Package).

چهار گزارش مدیریتی برای کنترل اسناد:
- دیرکرد (overdue): پکیج‌هایی که از مهلت پاسخ گذشته‌اند
- بار کاری (workload): حجم کار باز هر کارشناس/سرپرست
- زمان چرخه (cycle-time): مدت طی‌شده از ثبت تا بسته‌شدن، به تفکیک مرحله
- بایگانی (archive): اسناد بسته/لغو/بایگانی‌شده و سیاست نگهداری آن‌ها
"""

import logging
from datetime import datetime

from database.connection import get_connection
from helpers.date_helper import DateHelper, now_tehran
from services.work_package import wp_stage_service

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════
# ★ ابزارهای مشترک
# ════════════════════════════════════════════════════════════════
# ★ مراحل از سرویس مرحله (پایگاه داده) خوانده می‌شوند تا گزارش هرگز از
#   چرخه‌ی عمر سند عقب نماند و مراحلی که کاربر می‌سازد هم پوشش داده شوند.


def _stage_meta():
    """نگاشت تازه‌ی مراحل — در زمان فراخوانی خوانده می‌شود نه در import."""
    return wp_stage_service.stage_meta()


def _open_stages():
    return wp_stage_service.open_stages()


def _stage_labels():
    return {
        code: meta.get("label") or code for code, meta in _stage_meta().items()
    }


def _stage_order():
    return {
        code: meta.get("sort", 99) for code, meta in _stage_meta().items()
    }


def _parse_date(value):
    """تاریخ ذخیره‌شده (شمسی یا میلادی، با / یا -) را به date میلادی تبدیل می‌کند."""
    if not value:
        return None
    text = DateHelper.normalize_digits(str(value)).strip()
    if not text:
        return None
    text = text.replace("-", "/").split(" ")[0]
    parts = text.split("/")
    if len(parts) != 3:
        return None
    try:
        year, month, day = (int(part) for part in parts)
    except (TypeError, ValueError):
        return None
    try:
        if year < 1700:
            import jdatetime

            return jdatetime.date(year, month, day).togregorian()
        return datetime(year, month, day).date()
    except (ValueError, TypeError):
        return None


def _days_between(start, end):
    if start is None or end is None:
        return None
    return (end - start).days


def _stage_label(stage):
    return _stage_labels().get(stage, stage or "—")


def _placeholders(values):
    return ",".join("?" for _ in values)


# ════════════════════════════════════════════════════════════════
# ★ ۱. گزارش دیرکرد
# ════════════════════════════════════════════════════════════════
class OverdueReportService:
    """پکیج‌های دارای دیرکرد، مرتب‌شده بر اساس شدت تأخیر."""

    @staticmethod
    def get_report_data(stage="all", severity="all", limit=300):
        connection = get_connection()
        try:
            today = now_tehran().date()

            where = ["p.stage IN (%s)" % _placeholders(_open_stages())]
            params = list(_open_stages())

            if stage and stage != "all" and stage in _open_stages():
                where = ["p.stage = ?"]
                params = [stage]
            elif stage and stage != "all":
                # ★ مرحله‌ی ناشناخته یا پایانی: سند بسته/بایگانی/لغوشده دیرکرد
                #   ندارد، پس صریحاً نتیجه‌ی خالی برگردانده می‌شود. پیش‌تر این
                #   ورودی بی‌صدا به فهرست «باز» برمی‌گشت و آمار گمراه‌کننده بود.
                where = ["1 = 0"]
                params = []

            sql = f"""
                SELECT p.id, p.dfc_code, p.work_package_code, p.subject,
                       p.stage, p.priority, p.sla_days, p.sla_start_date,
                       p.response_due_date, p.is_overdue, p.overdue_days,
                       p.current_expert_id, p.current_supervisor_id,
                       p.registered_at, p.date_received,
                       c.contractor_name AS contractor_name,
                       ex.full_name AS expert_name,
                       sv.full_name AS supervisor_name
                FROM document_packages p
                LEFT JOIN (
                    SELECT id, name AS contractor_name FROM contractors
                ) c ON c.id = p.contractor_id
                LEFT JOIN users ex ON ex.id = p.current_expert_id
                LEFT JOIN users sv ON sv.id = p.current_supervisor_id
                WHERE {' AND '.join(where)}
                ORDER BY p.response_due_date ASC
                LIMIT ?
            """
            rows = connection.execute(sql, params + [limit]).fetchall()

            items = []
            for row in rows:
                due = _parse_date(row["response_due_date"])
                if due is None:
                    continue
                overdue_days = _days_between(due, today)
                if overdue_days is None or overdue_days <= 0:
                    continue

                if overdue_days <= 3:
                    bucket = "low"
                elif overdue_days <= 10:
                    bucket = "medium"
                else:
                    bucket = "high"

                if severity and severity != "all" and bucket != severity:
                    continue

                items.append(
                    {
                        "id": row["id"],
                        "dfc_code": row["dfc_code"],
                        "work_package_code": row["work_package_code"],
                        "subject": row["subject"],
                        "stage": row["stage"],
                        "stage_label": _stage_label(row["stage"]),
                        "priority": row["priority"],
                        "sla_days": row["sla_days"],
                        "response_due_date": row["response_due_date"],
                        "due_jalali": DateHelper.format_jalali(row["response_due_date"]),
                        "overdue_days": overdue_days,
                        "severity": bucket,
                        "contractor_name": row["contractor_name"],
                        "expert_name": row["expert_name"],
                        "supervisor_name": row["supervisor_name"],
                    }
                )

            items.sort(key=lambda item: item["overdue_days"], reverse=True)

            summary = {
                "total": len(items),
                "high": sum(1 for item in items if item["severity"] == "high"),
                "medium": sum(1 for item in items if item["severity"] == "medium"),
                "low": sum(1 for item in items if item["severity"] == "low"),
                "avg_days": (
                    round(sum(item["overdue_days"] for item in items) / len(items), 1)
                    if items
                    else 0
                ),
                "max_days": max((item["overdue_days"] for item in items), default=0),
            }

            return {
                "items": items,
                "summary": summary,
                "selected_stage": stage or "all",
                "selected_severity": severity or "all",
                "stages": [
                    {"code": code, "label": label}
                    for code, label in _stage_labels().items()
                    if code in _open_stages()
                ],
            }
        finally:
            connection.close()


# ════════════════════════════════════════════════════════════════
# ★ ۲. گزارش بار کاری
# ════════════════════════════════════════════════════════════════
class WorkloadReportService:
    """بار کاری باز هر کارشناس/سرپرست بر اساس ارجاع‌های فعال."""

    ACTIVE_STATUSES = ("pending", "read", "accepted", "in_progress", "started")

    @staticmethod
    def get_report_data(role="all", limit=200):
        connection = get_connection()
        try:
            today = now_tehran().date()
            active = WorkloadReportService.ACTIVE_STATUSES

            sql = f"""
                SELECT a.to_user_id,
                       u.full_name AS user_name,
                       u.role AS user_role,
                       COUNT(*) AS open_count,
                       SUM(
                           CASE WHEN a.due_date IS NOT NULL
                                 AND a.due_date != '' THEN 1 ELSE 0 END
                       ) AS with_due,
                       MIN(a.due_date) AS next_due,
                       SUM(CASE WHEN a.is_overdue = 1 THEN 1 ELSE 0 END) AS overdue_count,
                       MAX(a.priority) AS top_priority,
                       MAX(a.created_at) AS last_assigned
                FROM document_package_assignments a
                JOIN users u ON u.id = a.to_user_id
                JOIN document_packages p ON p.id = a.package_id
                WHERE a.status IN ({_placeholders(active)})
                  AND p.stage IN ({_placeholders(_open_stages())})
                GROUP BY a.to_user_id, u.full_name, u.role
                ORDER BY open_count DESC
                LIMIT ?
            """
            params = list(active) + list(_open_stages()) + [limit]
            rows = connection.execute(sql, params).fetchall()

            items = []
            for row in rows:
                if role and role != "all" and row["user_role"] != role:
                    continue
                next_due = _parse_date(row["next_due"])
                days_left = _days_between(today, next_due) if next_due else None
                open_count = row["open_count"] or 0
                if open_count >= 15:
                    load = "critical"
                elif open_count >= 8:
                    load = "high"
                elif open_count >= 3:
                    load = "normal"
                else:
                    load = "light"

                items.append(
                    {
                        "user_id": row["to_user_id"],
                        "user_name": row["user_name"],
                        "user_role": row["user_role"],
                        "open_count": open_count,
                        "overdue_count": row["overdue_count"] or 0,
                        "next_due": row["next_due"],
                        "next_due_jalali": DateHelper.format_jalali(row["next_due"]),
                        "days_left": days_left,
                        "load_level": load,
                        "last_assigned": row["last_assigned"],
                    }
                )

            summary = {
                "users": len(items),
                "open_total": sum(item["open_count"] for item in items),
                "overdue_total": sum(item["overdue_count"] for item in items),
                "avg_load": (
                    round(sum(item["open_count"] for item in items) / len(items), 1)
                    if items
                    else 0
                ),
                "critical": sum(1 for item in items if item["load_level"] == "critical"),
                "max_load": max((item["open_count"] for item in items), default=0),
            }

            return {
                "items": items,
                "summary": summary,
                "selected_role": role or "all",
                "roles": [
                    {"code": "expert", "label": "کارشناس"},
                    {"code": "supervisor", "label": "سرپرست"},
                    {"code": "manager", "label": "مدیر"},
                ],
            }
        finally:
            connection.close()


# ════════════════════════════════════════════════════════════════
# ★ ۳. گزارش زمان چرخه
# ════════════════════════════════════════════════════════════════
class CycleTimeReportService:
    """زمان چرخه پکیج از ثبت تا بسته‌شدن، همراه با گلوگاه‌ها."""

    @staticmethod
    def get_report_data(stage="all", limit=300):
        connection = get_connection()
        try:
            where = []
            params = []
            if stage and stage != "all":
                if stage in _stage_labels():
                    where.append("p.stage = ?")
                    params.append(stage)
                else:
                    # ★ مرحله‌ی ناشناخته نباید بی‌صدا «همه» را برگرداند
                    where.append("1 = 0")
            where_sql = ("WHERE " + " AND ".join(where)) if where else ""

            sql = f"""
                SELECT p.id, p.dfc_code, p.work_package_code, p.subject,
                       p.stage, p.registered_at, p.closed_at, p.archived_at,
                       p.sla_days, p.response_due_date, p.overdue_days,
                       p.reopen_count, p.date_received,
                       ex.full_name AS expert_name
                FROM document_packages p
                LEFT JOIN users ex ON ex.id = p.current_expert_id
                {where_sql}
                ORDER BY p.registered_at DESC
                LIMIT ?
            """
            rows = connection.execute(sql, params + [limit]).fetchall()

            items = []
            by_stage = {}
            for row in rows:
                start = DateHelper.parse_db_datetime(row["registered_at"])
                end_source = row["closed_at"] or row["archived_at"]
                end = DateHelper.parse_db_datetime(end_source) if end_source else None
                is_open = end is None

                days = _days_between(
                    start.date() if start else None,
                    (end.date() if end else now_tehran().date()),
                )

                stage_code = row["stage"]
                bucket = by_stage.setdefault(
                    stage_code,
                    {"code": stage_code, "label": _stage_label(stage_code), "count": 0, "days": []},
                )
                bucket["count"] += 1
                if days is not None:
                    bucket["days"].append(days)

                sla = row["sla_days"] or 0
                items.append(
                    {
                        "id": row["id"],
                        "dfc_code": row["dfc_code"],
                        "work_package_code": row["work_package_code"],
                        "subject": row["subject"],
                        "stage": stage_code,
                        "stage_label": _stage_label(stage_code),
                        "expert_name": row["expert_name"],
                        "registered_jalali": DateHelper.format_jalali(row["registered_at"]),
                        "closed_jalali": DateHelper.format_jalali(end_source),
                        "cycle_days": days,
                        "sla_days": sla,
                        "is_open": is_open,
                        "reopen_count": row["reopen_count"] or 0,
                        "within_sla": (days is not None and sla > 0 and days <= sla),
                        "delay_vs_sla": (days - sla) if (days is not None and sla > 0) else None,
                    }
                )

            stage_stats = []
            for bucket in by_stage.values():
                day_values = bucket.pop("days")
                bucket["avg_days"] = (
                    round(sum(day_values) / len(day_values), 1) if day_values else 0
                )
                bucket["max_days"] = max(day_values, default=0)
                stage_stats.append(bucket)
            order = _stage_order()
            stage_stats.sort(key=lambda item: order.get(item["code"], 99))

            closed_items = [item for item in items if not item["is_open"] and item["cycle_days"] is not None]
            within = sum(1 for item in closed_items if item["within_sla"])

            summary = {
                "total": len(items),
                "open": sum(1 for item in items if item["is_open"]),
                "closed": len(closed_items),
                "avg_cycle": (
                    round(sum(item["cycle_days"] for item in closed_items) / len(closed_items), 1)
                    if closed_items
                    else 0
                ),
                "max_cycle": max((item["cycle_days"] for item in closed_items), default=0),
                "within_sla": within,
                "sla_rate": round(within * 100 / len(closed_items)) if closed_items else 0,
                "reopened": sum(1 for item in items if item["reopen_count"] > 0),
            }

            return {
                "items": items,
                "stage_stats": stage_stats,
                "summary": summary,
                "selected_stage": stage or "all",
                "stages": [
                    {"code": code, "label": label}
                    for code, label in _stage_labels().items()
                ],
            }
        finally:
            connection.close()


# ════════════════════════════════════════════════════════════════
# ★ ۴. گزارش عوامل (کارشناس/سرپرست)
# ════════════════════════════════════════════════════════════════

#: مراحلی که در آن‌ها توپ در زمین طرف مقابل است، نه کارشناس ما.
#: پیش‌تر این فهرست ثابت بود و مراحل تازه («در دست اقدام کارفرما»، «در دست
#: واحد طراحی») را جا می‌انداخت؛ اکنون از خود جدول مراحل مشتق می‌شود.
AWAITING_STAGE_CODES = (
    "awaiting_contractor",
    "awaiting_employer",
    "in_design_unit",
    "routed",
    "under_review",
)


def _awaiting_stages():
    """زیرمجموعه‌ی مراحل فعال که «منتظر دیگری» هستند."""
    valid = _stage_meta()
    return tuple(code for code in AWAITING_STAGE_CODES if code in valid)


class ActorReportService:
    """عملکرد عوامل: کارشناسان و سرپرستانِ درگیر در اسناد.

    هر عامل بر اساس نقش جاری‌اش روی سند (current_expert_id /
    current_supervisor_id) و نیز ارجاع‌های جدول assignments شمرده می‌شود.
    """

    @staticmethod
    def get_report_data(role="all", limit=200):
        connection = get_connection()
        try:
            today = now_tehran().date()
            active = ("pending", "in_progress", "accepted")

            # ── سندهایی که هر کاربر به‌عنوان کارشناس یا سرپرست جاری دارد ──
            sql = """
                SELECT u.id                AS user_id,
                       u.full_name         AS user_name,
                       u.role              AS user_role,
                       COUNT(DISTINCT p.id) AS total_docs,
                       SUM(CASE WHEN p.stage IN ({open_ph}) THEN 1 ELSE 0 END)  AS open_docs,
                       SUM(CASE WHEN p.stage IN ({await_ph}) THEN 1 ELSE 0 END) AS awaiting,
                       SUM(CASE WHEN p.stage IN ('closed','archived') THEN 1 ELSE 0 END) AS closed_docs,
                       SUM(CASE WHEN p.is_overdue = 1 THEN 1 ELSE 0 END) AS overdue_docs,
                       MAX(p.registered_at) AS last_doc
                FROM users u
                JOIN document_packages p
                  ON p.current_expert_id = u.id OR p.current_supervisor_id = u.id
                WHERE u.role IN ('expert', 'supervisor', 'admin')
                GROUP BY u.id, u.full_name, u.role
                ORDER BY total_docs DESC, u.full_name
                LIMIT ?
            """.format(
                open_ph=_placeholders(_open_stages()),
                await_ph=_placeholders(_awaiting_stages()),
            )
            params = list(_open_stages()) + list(_awaiting_stages()) + [limit]
            rows = connection.execute(sql, params).fetchall()

            # ── ارجاع‌های باز از جدول assignments (منبع دوم شمارش) ──
            assign_sql = """
                SELECT a.to_user_id AS user_id,
                       COUNT(*) AS assigned_open,
                       SUM(CASE WHEN a.is_overdue = 1 THEN 1 ELSE 0 END) AS assigned_overdue
                FROM document_package_assignments a
                JOIN document_packages p ON p.id = a.package_id
                WHERE a.status IN ({active_ph})
                  AND p.stage IN ({open_ph})
                GROUP BY a.to_user_id
            """.format(
                active_ph=_placeholders(active),
                open_ph=_placeholders(_open_stages()),
            )
            assign_rows = connection.execute(
                assign_sql, list(active) + list(_open_stages())
            ).fetchall()
            assign_map = {
                row["user_id"]: {
                    "assigned_open": row["assigned_open"] or 0,
                    "assigned_overdue": row["assigned_overdue"] or 0,
                }
                for row in assign_rows
            }

            items = []
            for row in rows:
                if role and role != "all" and row["user_role"] != role:
                    continue
                extra = assign_map.get(row["user_id"], {})
                total = row["total_docs"] or 0
                closed = row["closed_docs"] or 0
                items.append(
                    {
                        "user_id": row["user_id"],
                        "user_name": row["user_name"],
                        "user_role": row["user_role"],
                        "role_label": {
                            "expert": "کارشناس",
                            "supervisor": "سرپرست",
                            "admin": "مدیر سیستم",
                            "manager": "مدیر",
                        }.get(row["user_role"], row["user_role"] or "—"),
                        "total_docs": total,
                        "open_docs": row["open_docs"] or 0,
                        "awaiting": row["awaiting"] or 0,
                        "closed_docs": closed,
                        "overdue_docs": row["overdue_docs"] or 0,
                        "assigned_open": extra.get("assigned_open", 0),
                        "assigned_overdue": extra.get("assigned_overdue", 0),
                        "completion_rate": round(closed * 100 / total) if total else 0,
                        "last_doc": row["last_doc"],
                        "last_doc_jalali": DateHelper.format_jalali(row["last_doc"]),
                    }
                )

            summary = {
                "actors": len(items),
                "total_docs": sum(item["total_docs"] for item in items),
                "open_total": sum(item["open_docs"] for item in items),
                "awaiting_total": sum(item["awaiting"] for item in items),
                "closed_total": sum(item["closed_docs"] for item in items),
                "overdue_total": sum(item["overdue_docs"] for item in items),
                "avg_docs": (
                    round(sum(item["total_docs"] for item in items) / len(items), 1)
                    if items
                    else 0
                ),
                "busiest": max(
                    items, key=lambda item: item["open_docs"], default=None
                ),
            }

            return {
                "items": items,
                "summary": summary,
                "selected_role": role or "all",
                "roles": [
                    {"code": "all", "label": "همه"},
                    {"code": "expert", "label": "کارشناس"},
                    {"code": "supervisor", "label": "سرپرست"},
                ],
                "generated_at": DateHelper.format_jalali_datetime(now_tehran()),
                "_today": today,
            }
        finally:
            connection.close()

# ════════════════════════════════════════════════════════════════
# ★ ۴. گزارش بایگانی و سیاست نگهداری
# ════════════════════════════════════════════════════════════════
class ArchiveReportService:
    """اسناد پایان‌یافته و بایگانی‌شده با سنجش سیاست نگهداری.

    شاخص‌های کنترل اسناد حرفه‌ای:
    - بایگانی‌شده با دلیل مشخص در برابر بدون دلیل
    - مدت نگهداری از تاریخ بسته‌شدن تا امروز
    - اسناد بسته‌شده‌ای که هنوز بایگانی نشده‌اند (مشمول سیاست)
    """

    # آستانه‌ی پیش‌فرض نگهداری (روز) پیش از بایگانی
    RETENTION_DAYS = 365

    @staticmethod
    def get_report_data(scope="all", only_reason="all", limit=300):
        connection = get_connection()
        try:
            today = now_tehran().date()

            where = ["p.stage IN ('closed', 'archived', 'cancelled')"]
            params = []

            if scope == "archived":
                where.append("p.archived_at IS NOT NULL")
            elif scope == "closed":
                where.append("p.stage = 'closed'")
            elif scope == "cancelled":
                where.append("p.stage = 'cancelled'")
            elif scope == "pending":
                # بسته‌شده ولی هنوز بایگانی‌نشده
                where.append(
                    "p.stage IN ('closed', 'cancelled') "
                    "AND p.archived_at IS NULL"
                )

            sql = f"""
                SELECT p.id, p.dfc_code, p.work_package_code, p.subject,
                       p.stage, p.priority, p.closed_at, p.archived_at,
                       p.archive_reason, p.reopen_count,
                       p.response_letter_number, p.final_result,
                       c.name AS contractor_name,
                       cls.full_name AS closed_by_name,
                       arc.full_name AS archived_by_name
                FROM document_packages p
                LEFT JOIN contractors c ON c.id = p.contractor_id
                LEFT JOIN users cls ON cls.id = p.closed_by
                LEFT JOIN users arc ON arc.id = p.archived_by
                WHERE {' AND '.join(where)}
                ORDER BY COALESCE(p.archived_at, p.closed_at) DESC
                LIMIT ?
            """
            rows = connection.execute(sql, params + [limit]).fetchall()

            items = []
            for row in rows:
                has_reason = bool((row["archive_reason"] or "").strip())
                end_date = _parse_date(
                    (row["archived_at"] or row["closed_at"] or "")[:10]
                    .replace("-", "/")
                )
                held_days = _days_between(end_date, today)

                if only_reason == "with_reason" and not has_reason:
                    continue
                if only_reason == "without_reason" and has_reason:
                    continue

                items.append(
                    {
                        "id": row["id"],
                        "dfc_code": row["dfc_code"],
                        "work_package_code": row["work_package_code"],
                        "subject": row["subject"],
                        "stage": row["stage"],
                        "stage_label": _stage_label(row["stage"]),
                        "priority": row["priority"],
                        "closed_at_jalali": DateHelper.format_jalali(row["closed_at"]),
                        "archived_at_jalali": DateHelper.format_jalali(
                            row["archived_at"]
                        ),
                        "archive_reason": row["archive_reason"],
                        "has_reason": has_reason,
                        "reopen_count": row["reopen_count"] or 0,
                        "response_letter_number": row["response_letter_number"],
                        "final_result": row["final_result"],
                        "contractor_name": row["contractor_name"],
                        "closed_by_name": row["closed_by_name"],
                        "archived_by_name": row["archived_by_name"],
                        "held_days": held_days or 0,
                        "due_for_archive": (
                            held_days is not None
                            and held_days >= ArchiveReportService.RETENTION_DAYS
                            and not row["archived_at"]
                        ),
                    }
                )

            archived = [i for i in items if i["archived_at_jalali"]]
            summary = {
                "total": len(items),
                "archived": len(archived),
                "pending_archive": sum(
                    1 for i in items if not i["archived_at_jalali"]
                ),
                "with_reason": sum(1 for i in items if i["has_reason"]),
                "without_reason": sum(1 for i in items if not i["has_reason"]),
                "reopened": sum(1 for i in items if i["reopen_count"] > 0),
                "overdue_for_archive": sum(
                    1 for i in items if i["due_for_archive"]
                ),
                "avg_held_days": (
                    round(sum(i["held_days"] for i in archived) / len(archived))
                    if archived
                    else 0
                ),
                "retention_days": ArchiveReportService.RETENTION_DAYS,
            }

            return {
                "items": items,
                "summary": summary,
                "selected_scope": scope or "all",
                "selected_reason": only_reason or "all",
                "scopes": [
                    {"code": "all", "label": "همه"},
                    {"code": "archived", "label": "بایگانی‌شده"},
                    {"code": "closed", "label": "بسته‌شده"},
                    {"code": "cancelled", "label": "لغو‌شده"},
                    {"code": "pending", "label": "در انتظار بایگانی"},
                ],
                "reasons": [
                    {"code": "all", "label": "همه"},
                    {"code": "with_reason", "label": "با دلیل ثبت‌شده"},
                    {"code": "without_reason", "label": "بدون دلیل"},
                ],
                "generated_at": DateHelper.format_jalali_datetime(now_tehran()),
            }
        finally:
            connection.close()
