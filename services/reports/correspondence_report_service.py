"""گزارش‌های گردش مکاتبات موضوع.

دو گزارش مدیریتی که چرخه‌ی «نامه‌های رفت و برگشتی» یک موضوع را قابل
پایش می‌کند:

* **گردش مکاتبات** — ترکیب نامه‌های هر موضوع به‌تفکیک نوع (پیرو، رفع
  نواقص، استعلام، پاسخ نهایی)، جهت (ورودی/خروجی) و وضعیت.
* **مکاتبات معوق** — نامه‌های بی‌پاسخ و استعلام‌هایی که مهلت پاسخ آن‌ها
  گذشته است، با محاسبه‌ی تأخیر به **روز کاری**.

همه‌ی برچسب‌ها از سرویس مکاتبات خوانده می‌شوند تا با رابط کاربری صفحه‌ی
مشاهده‌ی موضوع یکسان بمانند.
"""

from database.connection import get_connection
from helpers.date_helper import DateHelper, now_tehran
from services.work_package import wp_correspondence_service as corr
from services.work_package import wp_stage_service


# ════════════════════════════════════════════════════════════════
# ★ ابزارهای مشترک
# ════════════════════════════════════════════════════════════════
def _stage_labels():
    """نگاشت تازه‌ی کد مرحله → برچسب (هرگز در import کش نمی‌شود)."""
    return {
        code: meta.get("label") or code
        for code, meta in wp_stage_service.stage_meta().items()
    }


def _kind_label(kind):
    return corr.KIND_LABELS.get(kind, kind or "—")


def _status_label(status):
    return corr.STATUS_LABELS.get(status, status or "—")


def _party_label(party_type):
    return corr.PARTY_TYPE_LABELS.get(party_type, party_type or "—")


def _direction_label(direction):
    return "ورودی" if direction == "incoming" else "خروجی"


def _kind_filters():
    """فهرست انواع مکاتبه برای فیلتر صفحه."""
    return [
        {"code": "all", "label": "همه"},
        *[
            {"code": code, "label": label}
            for code, label in corr.KIND_LABELS.items()
        ],
    ]


def _status_filters():
    return [
        {"code": "all", "label": "همه"},
        *[
            {"code": code, "label": label}
            for code, label in corr.STATUS_LABELS.items()
        ],
    ]


_BASE_SQL = """
    SELECT c.id, c.package_id, c.parent_id, c.kind, c.direction, c.subject,
           c.letter_no, c.letter_date, c.party, c.party_type, c.channel,
           c.summary, c.stage_code, c.status, c.sent_at, c.due_date,
           c.answered_at, c.delay_days, c.followup_no, c.priority,
           c.created_at,
           p.dfc_code, p.subject AS package_subject, p.stage AS package_stage,
           p.priority AS package_priority
    FROM document_package_correspondence c
    LEFT JOIN document_packages p ON p.id = c.package_id
    WHERE c.is_active = 1
"""


def _row_to_item(row, stage_labels):
    """تبدیل یک ردیف پایگاه داده به قلم آماده‌ی نمایش."""
    due_date = row["due_date"]
    answered_at = row["answered_at"]
    delay_days = row["delay_days"] or corr.compute_delay(due_date, answered_at)
    stage_code = row["stage_code"] or row["package_stage"]

    return {
        "id": row["id"],
        "package_id": row["package_id"],
        "parent_id": row["parent_id"],
        "dfc_code": row["dfc_code"],
        "package_subject": row["package_subject"],
        "kind": row["kind"],
        "kind_label": _kind_label(row["kind"]),
        "kind_icon": corr.KIND_ICONS.get(row["kind"], "fa-file-lines"),
        "kind_badge": corr.KIND_BADGES.get(row["kind"], "secondary"),
        "direction": row["direction"],
        "direction_label": _direction_label(row["direction"]),
        "is_outgoing": row["direction"] != "incoming",
        "subject": row["subject"],
        "letter_no": row["letter_no"],
        "letter_date_jalali": DateHelper.format_jalali(row["letter_date"]),
        "party": row["party"],
        "party_type": row["party_type"],
        "party_type_label": _party_label(row["party_type"]),
        "channel": row["channel"],
        "summary": row["summary"],
        "stage_code": stage_code,
        "stage_label": stage_labels.get(stage_code, stage_code or "—"),
        "status": row["status"],
        "status_label": _status_label(row["status"]),
        "status_badge": corr.STATUS_BADGES.get(row["status"], "secondary"),
        "sent_at_jalali": DateHelper.format_jalali(row["sent_at"]),
        "due_date_jalali": DateHelper.format_jalali(due_date),
        "answered_at_jalali": DateHelper.format_jalali(answered_at),
        "delay_days": delay_days,
        "is_overdue": bool(delay_days and delay_days > 0),
        "followup_no": row["followup_no"],
        "priority": row["priority"],
        "created_at_jalali": DateHelper.format_jalali(row["created_at"]),
    }


def _summary(items, packages_count):
    """شاخص‌های کلیدی گزارش گردش."""
    outgoing = sum(1 for i in items if i["is_outgoing"])
    incoming = len(items) - outgoing
    answered = sum(1 for i in items if i["status"] == "answered")
    open_items = sum(1 for i in items if i["status"] == "open")
    overdue = [i for i in items if i["is_overdue"]]
    delays = [i["delay_days"] for i in items if i["delay_days"]]

    by_kind = {}
    for item in items:
        bucket = by_kind.setdefault(
            item["kind"],
            {"code": item["kind"], "label": item["kind_label"],
             "icon": item["kind_icon"], "count": 0},
        )
        bucket["count"] += 1

    return {
        "total": len(items),
        "outgoing": outgoing,
        "incoming": incoming,
        "answered": answered,
        "open": open_items,
        "overdue": len(overdue),
        "followups": sum(1 for i in items if i["kind"] == corr.Kind.FOLLOWUP),
        "inquiries": sum(1 for i in items if i["kind"] == corr.Kind.INQUIRY),
        "deficiencies": sum(
            1 for i in items if i["kind"] == corr.Kind.DEFICIENCY
        ),
        "packages": packages_count,
        "avg_delay_days": round(sum(delays) / len(delays)) if delays else 0,
        "max_delay_days": max(delays) if delays else 0,
        "answer_rate": (
            round(answered * 100 / len(items)) if items else 0
        ),
        "by_kind": sorted(by_kind.values(), key=lambda b: -b["count"]),
    }


# ════════════════════════════════════════════════════════════════
# ★ ۱. گزارش گردش مکاتبات
# ════════════════════════════════════════════════════════════════
class CorrespondenceFlowService:
    """ترکیب نامه‌های رفت و برگشتی همه‌ی موضوع‌ها."""

    @staticmethod
    def get_report_data(kind="all", direction="all", status="all", limit=400):
        connection = get_connection()
        try:
            where = []
            params = []

            if kind != "all":
                where.append("c.kind = ?")
                params.append(kind)
            if direction in ("incoming", "outgoing"):
                where.append("c.direction = ?")
                params.append(direction)
            if status != "all":
                where.append("c.status = ?")
                params.append(status)

            sql = _BASE_SQL
            if where:
                sql += " AND " + " AND ".join(where)
            sql += " ORDER BY COALESCE(c.sent_at, c.created_at) DESC LIMIT ?"

            rows = connection.execute(sql, params + [limit]).fetchall()
            stage_labels = _stage_labels()
            items = [_row_to_item(row, stage_labels) for row in rows]

            packages_count = connection.execute(
                "SELECT COUNT(DISTINCT package_id) "
                "FROM document_package_correspondence WHERE is_active = 1"
            ).fetchone()[0]

            return {
                "items": items,
                "summary": _summary(items, packages_count),
                "kinds": _kind_filters(),
                "statuses": _status_filters(),
                "directions": [
                    {"code": "all", "label": "همه"},
                    {"code": "outgoing", "label": "خروجی"},
                    {"code": "incoming", "label": "ورودی"},
                ],
                "selected_kind": kind or "all",
                "selected_direction": direction or "all",
                "selected_status": status or "all",
                "generated_at": DateHelper.format_jalali_datetime(
                    now_tehran()
                ),
            }
        finally:
            connection.close()


# ════════════════════════════════════════════════════════════════
# ★ ۲. گزارش مکاتبات معوق
# ════════════════════════════════════════════════════════════════
class CorrespondenceOverdueService:
    """نامه‌های بی‌پاسخ که از مهلت گذشته‌اند، مرتب بر اساس شدت تأخیر."""

    #: آستانه‌های شدت تأخیر (روز کاری)
    SEVERITIES = (
        {"code": "all", "label": "همه"},
        {"code": "light", "label": "تا ۳ روز"},
        {"code": "medium", "label": "۴ تا ۱۰ روز"},
        {"code": "heavy", "label": "بیش از ۱۰ روز"},
    )

    @staticmethod
    def get_report_data(severity="all", kind="all", limit=300):
        connection = get_connection()
        try:
            where = [
                "c.is_active = 1",
                "c.status IN ('open', 'overdue')",
                "c.due_date IS NOT NULL",
                "c.due_date <> ''",
            ]
            params = []

            if kind != "all":
                where.append("c.kind = ?")
                params.append(kind)

            sql = _BASE_SQL + " AND " + " AND ".join(where)
            sql += " ORDER BY c.due_date ASC LIMIT ?"

            rows = connection.execute(sql, params + [limit]).fetchall()
            stage_labels = _stage_labels()

            items = []
            for row in rows:
                item = _row_to_item(row, stage_labels)
                if not item["delay_days"]:
                    continue
                item["severity"] = CorrespondenceOverdueService._severity_of(
                    item["delay_days"]
                )
                if severity != "all" and item["severity"] != severity:
                    continue
                items.append(item)

            items.sort(key=lambda i: -i["delay_days"])

            summary = {
                "total": len(items),
                "light": sum(1 for i in items if i["severity"] == "light"),
                "medium": sum(1 for i in items if i["severity"] == "medium"),
                "heavy": sum(1 for i in items if i["severity"] == "heavy"),
                "avg_delay_days": (
                    round(sum(i["delay_days"] for i in items) / len(items))
                    if items
                    else 0
                ),
                "max_delay_days": (
                    max(i["delay_days"] for i in items) if items else 0
                ),
                "packages": len({i["package_id"] for i in items}),
                "inquiries": sum(
                    1 for i in items if i["kind"] == corr.Kind.INQUIRY
                ),
                "followups": sum(
                    1 for i in items if i["kind"] == corr.Kind.FOLLOWUP
                ),
            }

            return {
                "items": items,
                "summary": summary,
                "severities": CorrespondenceOverdueService.SEVERITIES,
                "kinds": _kind_filters(),
                "selected_severity": severity or "all",
                "selected_kind": kind or "all",
                "generated_at": DateHelper.format_jalali_datetime(
                    now_tehran()
                ),
            }
        finally:
            connection.close()

    @staticmethod
    def _severity_of(delay_days):
        if delay_days <= 3:
            return "light"
        if delay_days <= 10:
            return "medium"
        return "heavy"


__all__ = [
    "CorrespondenceFlowService",
    "CorrespondenceOverdueService",
]
