"""مکاتبات یک موضوع — نامه پیرو، پیگیری، رفع نقص، استعلام نظر و پاسخ.

یک «موضوع» یک نامه نیست؛ یک پرونده است که در طول عمرش ده‌ها گردش دارد.
این سرویس همان دفتر گردش موضوع است:

    ┌── نامه‌ی اصلی (ورودی) ────────────────────────────┐
    │   پاسخ: نامه خروجی                                 │
    ├── پیرو/پیگیری (چند بار، هر کدام با مهلت خودش) ────┤
    │   پاسخ: نامه دریافت‌شده                            │
    ├── رفع نقص (از پیمانکار) ──────────────────────────┤
    └── استعلام نظر (از واحد بیرونی + دریافت پاسخ) ─────┘

هر قلم می‌تواند به قلم والدش (``parent_id``) وصل شود تا زنجیره‌ی
«پیگیری ← پاسخ ← پیگیری بعدی» قابل ردیابی باشد. تأخیر هر قلم بر اساس
روزهای کاری محاسبه می‌شود (``working_days.count_working_days``) تا
تعطیلی‌ها در گزارش دیرکرد اثر نکنند.
"""

import logging

from database.connection import get_connection
from helpers.date_helper import DateHelper, now_tehran_str
from services.calendar import working_days
from services.work_package import wp_event_service, wp_stage_service

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════
# ★ انواع مکاتبه
# ════════════════════════════════════════════════════════════════
class Kind:
    PRIMARY = "primary"
    FOLLOWUP = "followup"
    DEFICIENCY = "deficiency"
    INQUIRY = "inquiry"
    INQUIRY_REPLY = "inquiry_reply"
    RESPONSE = "response"
    CIRCULAR = "circular"


KIND_LABELS = {
    Kind.PRIMARY: "نامه اصلی",
    Kind.FOLLOWUP: "نامه پیرو / پیگیری",
    Kind.DEFICIENCY: "رفع نواقص",
    Kind.INQUIRY: "استعلام نظر از واحد بیرونی",
    Kind.INQUIRY_REPLY: "دریافت پاسخ استعلام",
    Kind.RESPONSE: "پاسخ نهایی / نامه خروجی",
    Kind.CIRCULAR: "گردش موازی / اطلاع‌رسانی",
}

KIND_ICONS = {
    Kind.PRIMARY: "fa-file-lines",
    Kind.FOLLOWUP: "fa-share",
    Kind.DEFICIENCY: "fa-screwdriver-wrench",
    Kind.INQUIRY: "fa-circle-question",
    Kind.INQUIRY_REPLY: "fa-comment-dots",
    Kind.RESPONSE: "fa-reply",
    Kind.CIRCULAR: "fa-arrows-split-up-and-left",
}

KIND_BADGES = {
    Kind.PRIMARY: "secondary",
    Kind.FOLLOWUP: "info",
    Kind.DEFICIENCY: "warning",
    Kind.INQUIRY: "primary",
    Kind.INQUIRY_REPLY: "success",
    Kind.RESPONSE: "dark",
    Kind.CIRCULAR: "secondary",
}

#: انواعی که ماهیتاً «خروجی» هستند (از ما به بیرون)
OUTGOING_KINDS = frozenset(
    {Kind.FOLLOWUP, Kind.DEFICIENCY, Kind.INQUIRY, Kind.RESPONSE}
)

#: انواعی که ماهیتاً «ورودی» هستند (از بیرون به ما)
INCOMING_KINDS = frozenset({Kind.PRIMARY, Kind.INQUIRY_REPLY})


class Status:
    OPEN = "open"
    ANSWERED = "answered"
    CLOSED = "closed"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"


STATUS_LABELS = {
    Status.OPEN: "در انتظار پاسخ",
    Status.ANSWERED: "پاسخ داده شد",
    Status.CLOSED: "بسته‌شده",
    Status.OVERDUE: "دیرکرد",
    Status.CANCELLED: "لغوشده",
}

STATUS_BADGES = {
    Status.OPEN: "info",
    Status.ANSWERED: "success",
    Status.CLOSED: "dark",
    Status.OVERDUE: "danger",
    Status.CANCELLED: "secondary",
}


PARTY_TYPE_LABELS = {
    "employer": "کارفرما",
    "contractor": "پیمانکار",
    "design_unit": "واحد طراحی",
    "consultant": "مشاور",
    "external": "واحد بیرونی",
    "internal": "واحد داخلی",
    "other": "سایر",
}

CHANNEL_LABELS = {
    "letter": "نامه",
    "email": "ایمیل",
    "meeting": "جلسه",
    "phone": "تلفن",
    "system": "سامانه",
}


# ════════════════════════════════════════════════════════════════
# ★ ابزار تاریخ و تأخیر
# ════════════════════════════════════════════════════════════════
def _to_date(value):
    """تاریخ شمسی یا میلادی ذخیره‌شده را به ``date`` میلادی تبدیل می‌کند."""
    parsed = working_days.parse_date(value)
    if parsed:
        return parsed
    if not value:
        return None
    text = DateHelper.normalize_digits(str(value)).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y-%m-%dT%H:%M"):
        try:
            from datetime import datetime as _dt

            return _dt.strptime(text[: len(fmt) + 2], fmt).date()
        except ValueError:
            continue
    return None


def compute_delay(due_date, answered_at=None):
    """تأخیر یک مکاتبه به **روز کاری**.

    Args:
        due_date: مهلت پاسخ (شمسی یا میلادی).
        answered_at: تاریخ پاسخ؛ اگر خالی باشد «امروز» مبنای سنجش است.

    Returns:
        int: تعداد روز کاری تأخیر؛ صفر یا منفی یعنی پاسخ به‌موقع بوده است.
    """
    due = _to_date(due_date)
    if due is None:
        return 0
    end = _to_date(answered_at) or working_days.parse_date(now_tehran_str())
    if end is None:
        return 0
    if end <= due:
        return 0
    try:
        return max(0, working_days.count_working_days(due, end))
    except Exception:  # noqa: BLE001
        return (end - due).days


# ════════════════════════════════════════════════════════════════
# ★ ثبت مکاتبه
# ════════════════════════════════════════════════════════════════
def add_correspondence(package_id, payload, actor_id=None):
    """افزودن یک قلم مکاتبه به پرونده‌ی سند.

    Args:
        package_id: شناسه‌ی سند (موضوع).
        payload: دیکشنری با کلیدهای ``kind``, ``direction``, ``subject``,
            ``letter_no``, ``letter_date``, ``party``, ``party_type``,
            ``channel``, ``summary``, ``body``, ``due_date``, ``sent_at``,
            ``status``, ``parent_id``, ``priority``.
        actor_id: کاربر ثبت‌کننده.

    Returns:
        dict: ``{"ok": bool, "id": int|None, "error": str|None}``.
    """
    kind = (payload.get("kind") or Kind.FOLLOWUP).strip()
    if kind not in KIND_LABELS:
        return {"ok": False, "id": None, "error": "نوع مکاتبه نامعتبر است."}

    direction = (payload.get("direction") or "").strip()
    if direction not in ("incoming", "outgoing"):
        direction = "outgoing" if kind in OUTGOING_KINDS else "incoming"

    subject = (payload.get("subject") or "").strip() or None
    summary = (payload.get("summary") or "").strip() or None
    if not subject and not summary:
        return {
            "ok": False,
            "id": None,
            "error": "موضوع یا خلاصه‌ی مکاتبه را وارد کنید.",
        }

    party_type = (payload.get("party_type") or "").strip() or None
    if party_type and party_type not in PARTY_TYPE_LABELS:
        party_type = "other"

    channel = (payload.get("channel") or "letter").strip()
    if channel not in CHANNEL_LABELS:
        channel = "letter"

    status = (payload.get("status") or "").strip() or None
    if status not in STATUS_LABELS:
        status = None

    parent_id = payload.get("parent_id")
    try:
        parent_id = int(parent_id) if parent_id else None
    except (TypeError, ValueError):
        parent_id = None

    connection = get_connection()
    try:
        if connection.execute(
            "SELECT 1 FROM document_packages WHERE id = ?", (package_id,)
        ).fetchone() is None:
            return {"ok": False, "id": None, "error": "سند پیدا نشد."}

        if parent_id and connection.execute(
            "SELECT 1 FROM document_package_correspondence "
            "WHERE id = ? AND package_id = ?",
            (parent_id, package_id),
        ).fetchone() is None:
            parent_id = None

        # ── وضعیت: اگر پاسخ داده شده باشد «پاسخ داده شد» ──
        answered_at = (payload.get("answered_at") or "").strip() or None
        if status is None:
            if answered_at:
                status = Status.ANSWERED
            else:
                status = Status.OPEN

        # ── شماره‌ی پیگیری خودکار در هر موضوع ──
        followup_no = payload.get("followup_no")
        if kind == Kind.FOLLOWUP:
            try:
                followup_no = int(followup_no)
            except (TypeError, ValueError):
                row = connection.execute(
                    "SELECT COALESCE(MAX(followup_no), 0) AS m "
                    "FROM document_package_correspondence "
                    "WHERE package_id = ? AND kind = ?",
                    (package_id, Kind.FOLLOWUP),
                ).fetchone()
                followup_no = (row["m"] or 0) + 1

        due_date = (payload.get("due_date") or "").strip() or None
        delay = compute_delay(due_date, answered_at)
        if not answered_at and delay > 0:
            status = Status.OVERDUE

        now = now_tehran_str()
        cursor = connection.execute(
            "INSERT INTO document_package_correspondence "
            "(package_id, parent_id, kind, direction, subject, letter_no, "
            " letter_date, party, party_type, channel, summary, body, "
            " stage_code, status, sent_at, due_date, answered_at, delay_days, "
            " followup_no, priority, created_by, updated_by, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                package_id,
                parent_id,
                kind,
                direction,
                subject,
                (payload.get("letter_no") or "").strip() or None,
                (payload.get("letter_date") or "").strip() or None,
                (payload.get("party") or "").strip() or None,
                party_type,
                channel,
                summary,
                (payload.get("body") or "").strip() or None,
                (payload.get("stage_code") or "").strip() or None,
                status,
                (payload.get("sent_at") or "").strip() or None,
                due_date,
                answered_at,
                delay,
                followup_no,
                (payload.get("priority") or "").strip() or None,
                actor_id,
                actor_id,
                now,
                now,
            ),
        )
        new_id = cursor.lastrowid
        connection.commit()
    except Exception:  # noqa: BLE001
        logger.exception("ثبت مکاتبه ناموفق بود")
        return {"ok": False, "id": None, "error": "خطا در ثبت مکاتبه."}
    finally:
        connection.close()

    # ★ ثبت در تایم‌لاین سند (خرابی آن نباید ثبت مکاتبه را بشکند)
    try:
        wp_event_service.log_event(
            package_id=package_id,
            actor_id=actor_id,
            event_type=wp_event_service.EventType.CORRESPONDENCE_ADDED,
            summary=f"{KIND_LABELS[kind]} ثبت شد",
            payload={
                "correspondence_id": new_id,
                "kind": kind,
                "direction": direction,
                "subject": subject,
                "party": (payload.get("party") or "").strip() or None,
                "due_date": due_date,
            },
        )
    except Exception:  # noqa: BLE001
        logger.warning("ثبت رویداد مکاتبه ناموفق بود", exc_info=True)

    return {"ok": True, "id": new_id, "error": None}


def update_correspondence(cor_id, payload, actor_id=None):
    """ویرایش یک قلم مکاتبه (تاریخ پاسخ، وضعیت، متن و…)."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT * FROM document_package_correspondence WHERE id = ?", (cor_id,)
        ).fetchone()
        if row is None:
            return {"ok": False, "error": "مکاتبه پیدا نشد."}

        fields = {}
        for key in (
            "subject", "letter_no", "letter_date", "party", "party_type",
            "channel", "summary", "body", "due_date", "sent_at", "priority",
        ):
            if key in payload:
                value = (payload.get(key) or "").strip() or None
                fields[key] = value

        if "status" in payload:
            status = (payload.get("status") or "").strip()
            if status in STATUS_LABELS:
                fields["status"] = status

        answered_at = row["answered_at"]
        if "answered_at" in payload:
            answered_at = (payload.get("answered_at") or "").strip() or None
            fields["answered_at"] = answered_at
            if answered_at and "status" not in fields:
                fields["status"] = Status.ANSWERED

        # ── بازمحاسبه‌ی تأخیر با مهلت و تاریخ پاسخ تازه ──
        due_date = fields.get("due_date", row["due_date"])
        fields["delay_days"] = compute_delay(due_date, answered_at)

        if not fields:
            return {"ok": False, "error": "تغییری برای ذخیره وجود ندارد."}

        sets = ", ".join(f"{key} = ?" for key in fields)
        values = list(fields.values()) + [now_tehran_str(), actor_id, cor_id]
        connection.execute(
            f"UPDATE document_package_correspondence SET {sets}, "
            "updated_at = ?, updated_by = ? WHERE id = ?",
            values,
        )
        connection.commit()
        package_id = row["package_id"]
    except Exception:  # noqa: BLE001
        logger.exception("ویرایش مکاتبه ناموفق بود")
        return {"ok": False, "error": "خطا در ویرایش مکاتبه."}
    finally:
        connection.close()

    try:
        wp_event_service.log_event(
            package_id=package_id,
            actor_id=actor_id,
            event_type=wp_event_service.EventType.CORRESPONDENCE_UPDATED,
            summary="مکاتبه به‌روزرسانی شد",
            payload={"correspondence_id": cor_id},
        )
    except Exception:  # noqa: BLE001
        logger.warning("ثبت رویداد ویرایش مکاتبه ناموفق بود", exc_info=True)

    return {"ok": True, "error": None}


def delete_correspondence(cor_id, actor_id=None):
    """حذف نرم یک قلم مکاتبه (سابقه پاک نمی‌شود)."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT package_id FROM document_package_correspondence WHERE id = ?",
            (cor_id,),
        ).fetchone()
        if row is None:
            return {"ok": False, "error": "مکاتبه پیدا نشد."}

        connection.execute(
            "UPDATE document_package_correspondence SET is_active = 0, "
            "updated_at = ?, updated_by = ? WHERE id = ?",
            (now_tehran_str(), actor_id, cor_id),
        )
        connection.commit()
        package_id = row["package_id"]
    except Exception:  # noqa: BLE001
        logger.exception("حذف مکاتبه ناموفق بود")
        return {"ok": False, "error": "خطا در حذف مکاتبه."}
    finally:
        connection.close()

    try:
        wp_event_service.log_event(
            package_id=package_id,
            actor_id=actor_id,
            event_type=wp_event_service.EventType.CORRESPONDENCE_DELETED,
            summary="مکاتبه حذف شد",
            payload={"correspondence_id": cor_id},
        )
    except Exception:  # noqa: BLE001
        logger.warning("ثبت رویداد حذف مکاتبه ناموفق بود", exc_info=True)

    return {"ok": True, "error": None}


# ════════════════════════════════════════════════════════════════
# ★ خواندن
# ════════════════════════════════════════════════════════════════
def list_correspondence(package_id, include_inactive=False):
    """همه‌ی مکاتبات یک موضوع، مرتب بر اساس تاریخ، با تأخیر بازمحاسبه‌شده."""
    connection = get_connection()
    try:
        active_sql = "" if include_inactive else " AND c.is_active = 1"
        rows = connection.execute(
            "SELECT c.*, u.full_name AS creator_name "
            "FROM document_package_correspondence c "
            "LEFT JOIN users u ON u.id = c.created_by "
            "WHERE c.package_id = ?" + active_sql +
            " ORDER BY COALESCE(c.letter_date, c.created_at), c.id",
            (package_id,),
        ).fetchall()

        items = []
        for row in rows:
            item = dict(row)
            # ★ تأخیر همیشه تازه محاسبه می‌شود؛ ستون ذخیره‌شده فقط برای
            #   مرتب‌سازی/گزارش سریع است و ممکن است با گذر روز کهنه شود.
            live_delay = compute_delay(item.get("due_date"), item.get("answered_at"))
            item["delay_days"] = live_delay
            if live_delay > 0 and not item.get("answered_at"):
                if item.get("status") == Status.OPEN:
                    item["status"] = Status.OVERDUE
            item["kind_label"] = KIND_LABELS.get(item.get("kind"), item.get("kind"))
            item["kind_icon"] = KIND_ICONS.get(item.get("kind"), "fa-file")
            item["kind_badge"] = KIND_BADGES.get(item.get("kind"), "secondary")
            item["status_label"] = STATUS_LABELS.get(
                item.get("status"), item.get("status") or "—"
            )
            item["status_badge"] = STATUS_BADGES.get(
                item.get("status"), "secondary"
            )
            item["party_type_label"] = PARTY_TYPE_LABELS.get(
                item.get("party_type"), item.get("party_type") or "—"
            )
            item["channel_label"] = CHANNEL_LABELS.get(
                item.get("channel"), item.get("channel") or "—"
            )
            item["is_incoming"] = item.get("direction") == "incoming"
            items.append(item)

        _attach_files(connection, items)
        return items
    finally:
        connection.close()


def _attach_files(connection, items):
    """افزودن فایل‌های اسکن‌شده‌ی هر قلم مکاتبه به همان قلم.

    پیوست‌ها در ``document_package_attachments`` با ``correspondence_id``
    به مکاتبه گره خورده‌اند. اینجا یک‌جا خوانده و به آیتم‌ها چسبانده
    می‌شوند تا قالب بتواند زیر هر نامه، اسکن‌های همان نامه را نشان دهد
    (به‌جای فهرست تخت و بی‌ارتباط در انتهای صفحه).
    """
    if not items:
        return
    ids = [i["id"] for i in items if i.get("id")]
    if not ids:
        return

    placeholders = ",".join("?" * len(ids))
    try:
        rows = connection.execute(
            f"""SELECT id, correspondence_id, original_name, stored_name,
                       mime, size, kind, description, created_at
                FROM document_package_attachments
                WHERE correspondence_id IN ({placeholders})
                ORDER BY id ASC""",
            ids,
        ).fetchall()
    except Exception:  # noqa: BLE001 — اگر ستون نبود، تب باید کار کند
        for item in items:
            item["attachments"] = []
            item["attachment_count"] = 0
        return

    grouped = {}
    for row in rows:
        grouped.setdefault(row["correspondence_id"], []).append(dict(row))

    for item in items:
        files = grouped.get(item.get("id"), [])
        item["attachments"] = files
        item["attachment_count"] = len(files)


def get_correspondence(cor_id):
    """یک قلم مکاتبه (یا ``None``) — برای بررسی مالکیت و دسترسی در روت‌ها."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT * FROM document_package_correspondence WHERE id = ?", (cor_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


def correspondence_summary(package_id):
    """خلاصه‌ی آماری مکاتبات برای کارت‌های بالای تب."""
    items = list_correspondence(package_id)
    open_items = [i for i in items if i["status"] in (Status.OPEN, Status.OVERDUE)]
    overdue_items = [i for i in items if i["status"] == Status.OVERDUE]
    delays = [i["delay_days"] for i in items if i["delay_days"]]
    return {
        "total": len(items),
        "incoming": sum(1 for i in items if i["is_incoming"]),
        "outgoing": sum(1 for i in items if not i["is_incoming"]),
        "open": len(open_items),
        "overdue": len(overdue_items),
        "followups": sum(1 for i in items if i["kind"] == Kind.FOLLOWUP),
        "deficiencies": sum(1 for i in items if i["kind"] == Kind.DEFICIENCY),
        "inquiries": sum(1 for i in items if i["kind"] == Kind.INQUIRY),
        "max_delay": max(delays) if delays else 0,
        "avg_delay": round(sum(delays) / len(delays), 1) if delays else 0,
    }


def threads(package_id):
    """مکاتبات را به صورت رشته‌های والد/فرزند (زنجیره‌ی پاسخ‌ها) برمی‌گرداند."""
    items = list_correspondence(package_id)
    by_id = {item["id"]: item for item in items}
    for item in items:
        item["replies"] = []
    roots = []
    for item in items:
        parent = by_id.get(item.get("parent_id"))
        if parent is not None:
            parent["replies"].append(item)
        else:
            roots.append(item)
    return roots


def overdue_items(package_id=None):
    """اقلام باز و دیرکرددار — برای هشدارها و کارت داشبورد."""
    connection = get_connection()
    try:
        sql = (
            "SELECT c.*, p.dfc_code, p.subject AS package_subject "
            "FROM document_package_correspondence c "
            "JOIN document_packages p ON p.id = c.package_id "
            "WHERE c.is_active = 1 AND c.answered_at IS NULL "
            "  AND c.due_date IS NOT NULL AND c.due_date <> ''"
        )
        params = []
        if package_id:
            sql += " AND c.package_id = ?"
            params.append(package_id)
        sql += " ORDER BY c.due_date"
        rows = connection.execute(sql, params).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            delay = compute_delay(item.get("due_date"), None)
            if delay <= 0:
                continue
            item["delay_days"] = delay
            item["kind_label"] = KIND_LABELS.get(item.get("kind"), item.get("kind"))
            result.append(item)
        return result
    finally:
        connection.close()


# ════════════════════════════════════════════════════════════════
# ★ کارت‌های کمکی برای فرم ثبت مکاتبه
# ════════════════════════════════════════════════════════════════
def form_context(package_id):
    """داده‌های لازم برای ساخت فرم «ثبت مکاتبه» در صفحه‌ی سند."""
    items = list_correspondence(package_id)
    return {
        "kind_labels": KIND_LABELS,
        "kind_icons": KIND_ICONS,
        "status_labels": STATUS_LABELS,
        "party_type_labels": PARTY_TYPE_LABELS,
        "channel_labels": CHANNEL_LABELS,
        "open_parents": [
            {"id": i["id"], "label": f"{i['kind_label']} — {i.get('subject') or '—'}"}
            for i in items
            if i["status"] in (Status.OPEN, Status.OVERDUE, Status.ANSWERED)
        ],
        "stage_choices": [
            {"code": code, "label": meta["label"]}
            for code, meta in wp_stage_service.stage_meta().items()
        ],
    }


__all__ = [
    "Kind",
    "Status",
    "KIND_LABELS",
    "KIND_ICONS",
    "KIND_BADGES",
    "STATUS_LABELS",
    "STATUS_BADGES",
    "PARTY_TYPE_LABELS",
    "CHANNEL_LABELS",
    "add_correspondence",
    "update_correspondence",
    "delete_correspondence",
    "list_correspondence",
    "get_correspondence",
    "correspondence_summary",
    "threads",
    "overdue_items",
    "form_context",
    "compute_delay",
]
