"""سرویس رویدادهای پکیج سند (document_package_events).

قاعده‌ی طلایی: هر عملیاتی که روی سند انجام می‌شود، باید یک ردیف اینجا بنویسد.
UPDATE و DELETE ممنوع است.
"""

import json

from database.connection import get_connection


# ============================================================
# ★ انواع رویداد
# ============================================================
class EventType:
    REGISTERED = "registered"
    SENT_TO_MANAGEMENT = "sent_to_management"
    RETURNED_FROM_MANAGEMENT = "returned_from_management"
    ROUTED_TO_SUPERVISOR = "routed_to_supervisor"
    ROUTED_TO_EXPERT = "routed_to_expert"
    EXPERT_ACCEPTED = "expert_accepted"
    DEFICIENCY_REQUESTED = "deficiency_requested"
    DEFICIENCY_FULFILLED = "deficiency_fulfilled"
    RESPONSE_PREPARED = "response_prepared"
    RESPONSE_APPROVED_BY_SUPERVISOR = "response_approved_by_supervisor"
    RESPONSE_APPROVED_BY_MANAGEMENT = "response_approved_by_management"
    RESPONSE_SENT = "response_sent"
    FINALIZED = "finalized"
    ARCHIVED = "archived"
    CANCELLED = "cancelled"
    ATTACHMENT_ADDED = "attachment_added"
    ATTACHMENT_DELETED = "attachment_deleted"
    SLA_RECALCULATED = "sla_recalculated"
    OVERDUE_DETECTED = "overdue_detected"
    STAGE_CHANGED = "stage_changed"
    RESPONSE_LINKED = "response_linked"
    REOPENED = "reopened"
    # ★ مکاتبات موضوع (پیرو/پیگیری/رفع نقص/استعلام)
    CORRESPONDENCE_ADDED = "correspondence_added"
    CORRESPONDENCE_UPDATED = "correspondence_updated"
    CORRESPONDENCE_ANSWERED = "correspondence_answered"
    CORRESPONDENCE_DELETED = "correspondence_deleted"


#: برچسب فارسی انواع رویداد — تنها منبع حقیقت برای نمایش در خط زمانی
EVENT_LABELS = {
    EventType.REGISTERED: "ثبت سند",
    EventType.SENT_TO_MANAGEMENT: "ارسال به مدیریت",
    EventType.RETURNED_FROM_MANAGEMENT: "بازگشت از مدیریت",
    EventType.ROUTED_TO_SUPERVISOR: "ارجاع به سرپرست",
    EventType.ROUTED_TO_EXPERT: "ارجاع به کارشناس",
    EventType.EXPERT_ACCEPTED: "پذیرش کارشناس",
    EventType.DEFICIENCY_REQUESTED: "درخواست رفع نقص",
    EventType.DEFICIENCY_FULFILLED: "رفع نقص",
    EventType.RESPONSE_PREPARED: "تهیه‌ی پاسخ",
    EventType.RESPONSE_APPROVED_BY_SUPERVISOR: "تأیید پاسخ توسط سرپرست",
    EventType.RESPONSE_APPROVED_BY_MANAGEMENT: "تأیید پاسخ توسط مدیریت",
    EventType.RESPONSE_SENT: "ارسال پاسخ",
    EventType.FINALIZED: "نهایی‌سازی",
    EventType.ARCHIVED: "بایگانی",
    EventType.CANCELLED: "لغو",
    EventType.ATTACHMENT_ADDED: "افزودن پیوست",
    EventType.ATTACHMENT_DELETED: "حذف پیوست",
    EventType.SLA_RECALCULATED: "بازمحاسبه‌ی مهلت",
    EventType.OVERDUE_DETECTED: "تشخیص تأخیر",
    EventType.STAGE_CHANGED: "تغییر مرحله",
    EventType.RESPONSE_LINKED: "اتصال پاسخ",
    EventType.REOPENED: "بازگشایی",
    EventType.CORRESPONDENCE_ADDED: "ثبت مکاتبه",
    EventType.CORRESPONDENCE_UPDATED: "ویرایش مکاتبه",
    EventType.CORRESPONDENCE_ANSWERED: "دریافت پاسخ مکاتبه",
    EventType.CORRESPONDENCE_DELETED: "حذف مکاتبه",
}

#: برچسب فارسی منبع محاسبه‌ی SLA
SLA_SOURCE_LABELS = {
    "default": "پیش‌فرض سیستم",
    "group": "گروه سند",
    "subgroup": "زیرگروه سند",
    "contractor": "پیمانکار",
    "project": "پروژه",
    "manual": "تنظیم دستی",
    "package": "پکیج سند",
}


def event_label(code: str) -> str:
    """برچسب فارسی نوع رویداد؛ در صورت ناشناس‌بودن خود کد."""
    return EVENT_LABELS.get(code) or code


def sla_source_label(code: str | None) -> str:
    """برچسب فارسی منبع SLA."""
    if not code:
        return "-"
    return SLA_SOURCE_LABELS.get(code) or code


# ============================================================
# ★ ثبت رویداد
# ============================================================
def log_event(
    package_id: int,
    actor_id: int | None,
    event_type: str,
    summary: str | None = None,
    payload: dict | None = None,
    assignment_id: int | None = None,
) -> int | None:
    """ثبت یک رویداد در تایم‌لاین."""
    if not package_id or not event_type:
        return None

    payload_json = None
    if payload:
        try:
            payload_json = json.dumps(payload, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            payload_json = None

    connection = get_connection()
    try:
        cursor = connection.execute("""
            INSERT INTO document_package_events
            (package_id, actor_id, event_type, summary, payload, assignment_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            package_id, actor_id, event_type,
            summary, payload_json, assignment_id,
        ))
        connection.commit()
        return cursor.lastrowid
    except Exception:
        connection.rollback()
        return None
    finally:
        connection.close()


# ============================================================
# ★ خواندن
# ============================================================
def list_events(package_id: int, limit: int = 200) -> list[dict]:
    """دریافت تایم‌لاین سند (جدیدترین اول)."""
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT e.*,
                   u.full_name AS actor_name,
                   u.avatar AS actor_avatar,
                   u.username AS actor_username
            FROM document_package_events e
            LEFT JOIN users u ON u.id = e.actor_id
            WHERE e.package_id = ?
            ORDER BY e.created_at DESC, e.id DESC
            LIMIT ?
        """, (package_id, limit)).fetchall()
        return [dict(r) for r in rows]
    finally:
        connection.close()