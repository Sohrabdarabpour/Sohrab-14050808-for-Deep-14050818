"""سرویس ارجاع پکیج سند.

- ارجاع به یک یا چند نفر (سرپرست/کارشناس)
- متولی اصلی (is_primary=1)
- رسید خواندن، پذیرش، انجام، بازگشت
- کارتابل شخصی
"""

from datetime import datetime, timedelta

import logging

from config import Config
from database.connection import get_connection
from helpers.date_helper import now_tehran_str

from . import wp_event_service

logger = logging.getLogger(__name__)


# ============================================================
# ★ وضعیت‌های ارجاع
# ============================================================
class AssignmentStatus:
    PENDING = "pending"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    RETURNED = "returned"
    CANCELLED = "cancelled"


ACTIVE_STATUSES = (
    AssignmentStatus.PENDING,
    AssignmentStatus.ACCEPTED,
    AssignmentStatus.IN_PROGRESS,
)


class AssigneeRole:
    SUPERVISOR = "supervisor"
    EXPERT = "expert"
    COLLABORATOR = "collaborator"
    MANAGER = "manager"


class Action:
    ROUTE = "route"
    REFER = "refer"
    RETURN = "return"
    FORWARD = "forward"
    CC = "cc"


# ============================================================
# ★ ارجاع
# ============================================================
def route_package(
    *,
    package_id: int,
    from_user_id: int,
    to_user_ids: list[int],
    assignee_role: str = AssigneeRole.EXPERT,
    action: str = Action.ROUTE,
    instruction: str | None = None,
    due_days: int | None = None,
    priority: str = "normal",
    parent_id: int | None = None,
    primary_user_id: int | None = None,
) -> dict:
    """
    ارجاع سند به یک یا چند کاربر.

    Args:
        primary_user_id: اگر مشخص باشد، این کاربر متولی اصلی (is_primary=1) می‌شود.
                         اگر None باشد، اولین گیرنده متولی اصلی می‌شود.
    """
    if not package_id:
        return {"ok": False, "error": "شناسه سند الزامی است"}
    if not from_user_id:
        return {"ok": False, "error": "ارجاع‌دهنده الزامی است"}
    if not to_user_ids:
        return {"ok": False, "error": "حداقل یک گیرنده لازم است"}

    # حذف تکراری‌ها
    to_user_ids = list(dict.fromkeys(int(x) for x in to_user_ids if x))

    connection = get_connection()
    try:
        # خواندن سند
        doc = connection.execute(
            "SELECT * FROM document_packages WHERE id = ?", (package_id,)
        ).fetchone()
        if not doc:
            return {"ok": False, "error": "سند پیدا نشد"}

        # محاسبه مهلت
        if due_days is None:
            due_days = doc["sla_effective_days"] or doc["sla_days"] or Config.DEFAULT_SLA_DAYS

        due_date = _add_working_days(_today(), due_days)
        now = now_tehran_str()

        created = []
        errors = []

        # تعیین متولی اصلی
        if primary_user_id:
            primary_id = int(primary_user_id)
        else:
            primary_id = to_user_ids[0] if to_user_ids else None

        for i, to_user_id in enumerate(to_user_ids):
            # بررسی وجود کاربر
            u = connection.execute(
                "SELECT id, full_name FROM users WHERE id = ? AND is_active = 1",
                (to_user_id,),
            ).fetchone()
            if not u:
                errors.append(f"کاربر {to_user_id} پیدا نشد")
                continue

            is_primary = 1 if to_user_id == primary_id else 0

            try:
                cursor = connection.execute("""
                    INSERT INTO document_package_assignments
                    (package_id, parent_id, from_user_id, to_user_id,
                     assignee_role, action, instruction, is_primary,
                     priority, due_date, due_days, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    package_id, parent_id, from_user_id, to_user_id,
                    assignee_role, action, instruction, is_primary,
                    priority, due_date, due_days,
                    AssignmentStatus.PENDING, now, now,
                ))
                assignment_id = cursor.lastrowid
                created.append({
                    "assignment_id": assignment_id,
                    "to_user_id": to_user_id,
                    "to_user_name": u["full_name"],
                    "is_primary": bool(is_primary),
                    "due_date": due_date,
                    "due_days": due_days,
                })
            except Exception as exc:
                errors.append(f"خطا برای {to_user_id}: {exc}")

        # ★ به‌روزرسانی فیلدهای اصلی سند
        # current_expert_id = متولی اصلی (اگر نقش کارشناس است)
        if created and assignee_role == AssigneeRole.EXPERT:
            connection.execute("""
                UPDATE document_packages
                SET current_expert_id = ?, updated_at = ?
                WHERE id = ?
            """, (primary_id, now, package_id))
        elif created and assignee_role == AssigneeRole.SUPERVISOR:
            connection.execute("""
                UPDATE document_packages
                SET current_supervisor_id = ?, updated_at = ?
                WHERE id = ?
            """, (primary_id, now, package_id))

        connection.commit()
    except Exception as exc:
        connection.rollback()
        return {"ok": False, "error": f"خطا: {exc}"}
    finally:
        connection.close()

    # ★ ثبت رویداد
    for item in created:
        try:
            event_type = (
                wp_event_service.EventType.ROUTED_TO_SUPERVISOR
                if assignee_role == AssigneeRole.SUPERVISOR
                else wp_event_service.EventType.ROUTED_TO_EXPERT
            )
            wp_event_service.log_event(
                package_id=package_id,
                actor_id=from_user_id,
                event_type=event_type,
                summary=f"ارجاع به {item['to_user_name']}"
                        + (" (متولی اصلی)" if item["is_primary"] else ""),
                payload={
                    "to_user_id": item["to_user_id"],
                    "is_primary": item["is_primary"],
                    "due_date": item["due_date"],
                    "due_days": item["due_days"],
                    "role": assignee_role,
                    "action": action,
                },
                assignment_id=item["assignment_id"],
            )
        except Exception:
            pass

    # ★ اطلاع به گیرندگان ارجاع
    _notify_assignees(
        package_id=package_id,
        subject=(doc["subject"] or "") if doc else "",
        created=created,
        from_user_id=from_user_id,
    )

    return {
        "ok": bool(created),
        "created": created,
        "errors": errors,
    }


def _notify_assignees(*, package_id, subject, created, from_user_id):
    """ثبت اعلان «ارجاع جدید» برای هر گیرنده — خطا نباید ارجاع را بشکند."""
    if not created:
        return
    try:
        from services.workflow import NotificationService
    except Exception:  # noqa: BLE001
        return

    for item in created:
        try:
            NotificationService.emit(
                user_id=item["to_user_id"],
                title="ارجاع سند جدید به شما",
                message='سند «%s» به شما ارجاع شد.' % subject,
                category="assignment",
                document_id=package_id,
                assignment_id=item["assignment_id"],
                notification_type="info",
            )
        except Exception:  # noqa: BLE001 — اعلان هرگز ارجاع را متوقف نمی‌کند
            logger.warning("اعلان ارجاع برای کاربر %s ثبت نشد", item["to_user_id"])


# ============================================================
# ★ اقدامات گیرنده
# ============================================================
def mark_read(assignment_id: int, user_id: int) -> dict:
    return _update_assignment(
        assignment_id, user_id,
        allowed_statuses=ACTIVE_STATUSES,
        updates={"read_at": now_tehran_str()},
        event_type="assignment_read",
        summary="ارجاع خوانده شد",
    )


def accept(assignment_id: int, user_id: int) -> dict:
    return _update_assignment(
        assignment_id, user_id,
        allowed_statuses=(AssignmentStatus.PENDING,),
        updates={
            "status": AssignmentStatus.ACCEPTED,
            "accepted_at": now_tehran_str(),
        },
        event_type=wp_event_service.EventType.EXPERT_ACCEPTED,
        summary="ارجاع پذیرفته شد",
    )


def start(assignment_id: int, user_id: int) -> dict:
    return _update_assignment(
        assignment_id, user_id,
        allowed_statuses=(AssignmentStatus.PENDING, AssignmentStatus.ACCEPTED),
        updates={"status": AssignmentStatus.IN_PROGRESS},
        event_type="assignment_started",
        summary="شروع انجام",
    )


def complete(assignment_id: int, user_id: int, note: str | None = None) -> dict:
    return _update_assignment(
        assignment_id, user_id,
        allowed_statuses=ACTIVE_STATUSES,
        updates={
            "status": AssignmentStatus.DONE,
            "completed_at": now_tehran_str(),
        },
        event_type="assignment_completed",
        summary=note or "ارجاع انجام شد",
    )


def return_to_sender(assignment_id: int, user_id: int, reason: str) -> dict:
    if not reason or not reason.strip():
        return {"ok": False, "error": "دلیل بازگشت الزامی است"}

    return _update_assignment(
        assignment_id, user_id,
        allowed_statuses=ACTIVE_STATUSES,
        updates={
            "status": AssignmentStatus.RETURNED,
            "returned_at": now_tehran_str(),
        },
        event_type="assignment_returned",
        summary=f"بازگشت: {reason.strip()}",
        payload={"reason": reason.strip()},
    )


def cancel(assignment_id: int, user_id: int, reason: str | None = None) -> dict:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT * FROM document_package_assignments WHERE id = ?",
            (assignment_id,),
        ).fetchone()
        if not row:
            return {"ok": False, "error": "ارجاع پیدا نشد"}

        # فقط ارجاع‌دهنده یا ادمین
        role = _get_user_role(user_id)
        if row["from_user_id"] != user_id and role not in ("admin", "manager"):
            return {"ok": False, "error": "اجازه لغو ندارید"}

        now = now_tehran_str()
        connection.execute("""
            UPDATE document_package_assignments
            SET status = ?, cancelled_at = ?, cancel_reason = ?, updated_at = ?
            WHERE id = ?
        """, (
            AssignmentStatus.CANCELLED, now, reason, now, assignment_id,
        ))
        connection.commit()
    finally:
        connection.close()

    try:
        wp_event_service.log_event(
            package_id=row["package_id"],
            actor_id=user_id,
            event_type="assignment_cancelled",
            summary=f"ارجاع لغو شد" + (f": {reason}" if reason else ""),
            payload={"assignment_id": assignment_id, "reason": reason},
            assignment_id=assignment_id,
        )
    except Exception:
        pass

    return {"ok": True}


# ============================================================
# ★ کارتابل
# ============================================================
def get_inbox(user_id: int, tab: str = "active",
              limit: int = 100, offset: int = 0) -> dict:
    """
    کارتابل کاربر.

    tab: active | unread | overdue | waiting | done
    """
    connection = get_connection()
    try:
        where_parts = []
        params = []

        if tab == "active":
            where_parts.append("a.to_user_id = ?")
            where_parts.append("a.status IN (?, ?, ?)")
            params += [user_id, *ACTIVE_STATUSES]

        elif tab == "unread":
            where_parts.append("a.to_user_id = ?")
            where_parts.append("a.status IN (?, ?, ?)")
            where_parts.append("a.read_at IS NULL")
            params += [user_id, *ACTIVE_STATUSES]

        elif tab == "overdue":
            today = _today()
            where_parts.append("a.to_user_id = ?")
            where_parts.append("a.status IN (?, ?, ?)")
            where_parts.append("a.due_date IS NOT NULL AND a.due_date < ?")
            params += [user_id, *ACTIVE_STATUSES, today]

        elif tab == "waiting":
            where_parts.append("a.from_user_id = ?")
            where_parts.append("a.status IN (?, ?, ?)")
            params += [user_id, *ACTIVE_STATUSES]

        elif tab == "done":
            where_parts.append("a.to_user_id = ?")
            where_parts.append("a.status = ?")
            params += [user_id, AssignmentStatus.DONE]

        else:
            return {"ok": False, "error": f"تب نامعتبر: {tab}"}

        where_clause = " AND ".join(where_parts)

        sql = f"""
            SELECT a.*,
                   p.dfc_code, p.work_package_code, p.subject,
                   p.priority AS pkg_priority, p.stage AS pkg_stage,
                   p.source_type, p.sender_name, p.response_due_date,
                   p.is_overdue AS pkg_overdue,
                   fu.full_name AS from_user_name,
                   tu.full_name AS to_user_name
            FROM document_package_assignments a
            JOIN document_packages p ON p.id = a.package_id
            LEFT JOIN users fu ON fu.id = a.from_user_id
            LEFT JOIN users tu ON tu.id = a.to_user_id
            WHERE {where_clause}
            ORDER BY
              CASE a.priority
                WHEN 'urgent' THEN 1
                WHEN 'high' THEN 2
                WHEN 'normal' THEN 3
                ELSE 4
              END,
              COALESCE(a.due_date, '9999') ASC,
              a.created_at DESC
            LIMIT ? OFFSET ?
        """
        params += [limit, offset]

        rows = connection.execute(sql, params).fetchall()
        items = [dict(r) for r in rows]

        count_sql = f"SELECT COUNT(*) AS c FROM document_package_assignments a WHERE {where_clause}"
        total = connection.execute(count_sql, params[:-2]).fetchone()["c"]

        return {"ok": True, "items": items, "total": total}
    finally:
        connection.close()


def get_package_assignments(package_id: int) -> list[dict]:
    """درخت ارجاع‌های یک پکیج — همراه با تاریخ ارجاع و تأخیر محاسبه‌شده."""
    connection = get_connection()
    try:
        rows = connection.execute("""
            SELECT a.*,
                   fu.full_name AS from_user_name,
                   tu.full_name AS to_user_name,
                   tu.avatar AS to_user_avatar,
                   dep.title AS to_department_title
            FROM document_package_assignments a
            LEFT JOIN users fu ON fu.id = a.from_user_id
            LEFT JOIN users tu ON tu.id = a.to_user_id
            LEFT JOIN departments dep ON dep.id = a.to_department_id
            WHERE a.package_id = ?
            ORDER BY a.created_at ASC, a.id ASC
        """, (package_id,)).fetchall()
        items = [dict(r) for r in rows]
    finally:
        connection.close()

    return _decorate_assignments(items)


#: وضعیت‌هایی که «کار تمام‌شده» تلقی می‌شوند و تأخیرشان ثابت می‌ماند.
_CLOSED_ASSIGNMENT_STATUSES = frozenset({
    AssignmentStatus.DONE,
    AssignmentStatus.RETURNED,
    AssignmentStatus.CANCELLED,
})


def _decorate_assignments(items: list[dict]) -> list[dict]:
    """افزودن «تاریخ ارجاع»، «تاریخ پایان» و «تأخیر به روز کاری».

    برای هر ارجاع محاسبه می‌شود:

    * ``referral_date_jalali`` — تاریخ شمسی ثبت ارجاع.
    * ``closed_at`` — زمانی که ارجاع بسته شد (انجام/بازگشت/لغو).
    * ``worked_days`` — روزهای کاری سپری‌شده از ارجاع تا پایان (یا امروز).
    * ``delay_days`` — اگر از مهلت گذشته باشد، تعداد روز کاری تأخیر.
    * ``remaining_days`` — اگر مهلت باقی است، روز کاری باقی‌مانده.
    * ``overdue_flag`` — بولین نمایشی (سرویس و قالب هر دو استفاده می‌کنند).
    """
    from helpers.date_helper import DateHelper

    today = _today()
    for item in items:
        created = item.get("created_at")
        referral_date = str(created)[:10] if created else ""
        item["referral_date"] = referral_date
        item["referral_date_jalali"] = (
            DateHelper.format_jalali(referral_date) if referral_date else ""
        )

        closed_at = (
            item.get("completed_at")
            or item.get("returned_at")
            or item.get("cancelled_at")
        )
        item["closed_at"] = closed_at
        is_closed = item.get("status") in _CLOSED_ASSIGNMENT_STATUSES

        due = item.get("due_date")
        end = str(closed_at)[:10] if closed_at else today

        worked = 0
        if referral_date and end:
            worked = max(0, _working_days_between(referral_date, end))
        item["worked_days"] = worked

        delay = 0
        remaining = 0
        if due:
            if is_closed and end:
                delay = max(0, _working_days_between(due, end))
            else:
                delay = max(0, _working_days_between(due, today))
                if delay == 0:
                    remaining = max(0, _working_days_between(today, due))
        item["delay_days"] = delay
        item["remaining_days"] = remaining
        item["overdue_flag"] = bool(delay > 0 and not is_closed)
        item["is_closed"] = is_closed
        item["due_date_jalali"] = (
            DateHelper.format_jalali(due) if due else ""
        )
    return items


def _working_days_between(start_str, end_str) -> int:
    """روزهای کاری در بازه‌ی ``(start, end]`` — **علامت‌دار**.

    مقدار مثبت یعنی ``end`` بعد از ``start`` است، منفی یعنی قبل از آن.
    بر پایه‌ی تقویم رسمی (تعطیلات + آخر هفته)؛ در صورت خطا تقریب تقویمی.
    """
    try:
        from services.calendar.working_days import count_working_days
        return int(count_working_days(start_str, end_str))
    except Exception:  # noqa: BLE001
        try:
            start = datetime.strptime(str(start_str)[:10], "%Y/%m/%d")
            end = datetime.strptime(str(end_str)[:10], "%Y/%m/%d")
            return (end - start).days
        except Exception:  # noqa: BLE001
            return 0


def assignment_delay_summary(items: list[dict]) -> dict:
    """خلاصه‌ی تأخیر کل ارجاع‌های یک پرونده (برای هدر تب)."""
    total = len(items)
    overdue = [i for i in items if i.get("overdue_flag")]
    closed = [i for i in items if i.get("is_closed")]
    delays = [i.get("delay_days") or 0 for i in items]
    return {
        "total": total,
        "open": total - len(closed),
        "closed": len(closed),
        "overdue": len(overdue),
        "max_delay": max(delays) if delays else 0,
        "total_delay": sum(delays),
    }


def get_assignment(assignment_id: int) -> dict | None:
    connection = get_connection()
    try:
        row = connection.execute("""
            SELECT a.*,
                   p.dfc_code, p.work_package_code, p.subject,
                   fu.full_name AS from_user_name,
                   tu.full_name AS to_user_name
            FROM document_package_assignments a
            JOIN document_packages p ON p.id = a.package_id
            LEFT JOIN users fu ON fu.id = a.from_user_id
            LEFT JOIN users tu ON tu.id = a.to_user_id
            WHERE a.id = ?
        """, (assignment_id,)).fetchone()
        return dict(row) if row else None
    finally:
        connection.close()


# ============================================================
# ★ کمکی داخلی
# ============================================================
def _update_assignment(assignment_id, user_id, *,
                       allowed_statuses, updates, event_type,
                       summary, payload=None) -> dict:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT * FROM document_package_assignments WHERE id = ?",
            (assignment_id,),
        ).fetchone()
        if not row:
            return {"ok": False, "error": "ارجاع پیدا نشد"}

        if row["to_user_id"] != user_id:
            return {"ok": False, "error": "این ارجاع به شما تعلق ندارد"}

        if row["status"] not in allowed_statuses:
            return {
                "ok": False,
                "error": f"وضعیت فعلی ({row['status']}) اجازه این اقدام را نمی‌دهد",
            }

        set_parts = []
        values = []
        for k, v in updates.items():
            set_parts.append(f"{k} = ?")
            values.append(v)
        set_parts.append("updated_at = ?")
        values.append(now_tehran_str())
        values.append(assignment_id)

        connection.execute(
            f"UPDATE document_package_assignments SET {', '.join(set_parts)} WHERE id = ?",
            values,
        )
        connection.commit()
    finally:
        connection.close()

    try:
        wp_event_service.log_event(
            package_id=row["package_id"],
            actor_id=user_id,
            event_type=event_type,
            summary=summary,
            payload=payload,
            assignment_id=assignment_id,
        )
    except Exception:
        pass

    return {"ok": True, "status": updates.get("status", row["status"])}


# ============================================================
# ★ کارتابل (تمرکز روی document_package_assignments)
# ============================================================
def get_inbox_merged(user_id: int, tab: str = "active",
                     limit: int = 100, offset: int = 0) -> dict:
    """
    کارتابل کاربر — تک‌منبع: document_package_assignments.

    فیلدهای `_type` و `_link` برای سازگاری با قالب‌ها حفظ شده‌اند.
    برای هر ردیف، `actions` محاسبه می‌شود تا قالب فقط دکمه‌های مجاز را نشان دهد.
    """
    data = get_inbox(user_id, tab=tab, limit=limit, offset=offset)
    if not data.get("ok"):
        return data

    role = _get_user_role(user_id)
    items = data.get("items", [])
    for item in items:
        item["_type"] = "package"
        item["_link"] = f"/work-package/{item['package_id']}"
        item["dfc_code"] = item.get("dfc_code") or item.get("work_package_code")
        item["is_assignee"] = item.get("to_user_id") == user_id
        item["is_sender"] = item.get("from_user_id") == user_id
        item["actions"] = allowed_actions(item, user_id, role)

    items.sort(
        key=lambda i: (
            {"urgent": 0, "high": 1, "normal": 2, "low": 3}.get(
                i.get("priority") or "normal", 2
            ),
            i.get("due_date") or "9999",
        )
    )

    total = data.get("total", len(items))
    return {
        "ok": True,
        "items": items[:limit],
        "total": total,
        "package_count": total,
        "legacy_count": 0,
    }


# ============================================================
# ★ دسترسی‌ها — مرجع واحد تصمیم‌گیری
# ============================================================
CANCELLER_ROLES = ("admin", "manager")


def allowed_actions(item: dict, user_id: int, role: str = "") -> list[str]:
    """
    فهرست اقدام‌های مجاز برای یک ارجاع.

    گیرنده (to_user_id) → پذیرش/شروع/اتمام/بازگشت/خواندن
    ارجاع‌دهنده (from_user_id) → فقط لغو
    مدیر/ادمین → لغو
    هیچ‌کس دیگری → هیچ اقدامی
    """
    status = item.get("status")
    is_assignee = item.get("to_user_id") == user_id
    is_sender = item.get("from_user_id") == user_id

    actions = []

    if is_assignee:
        if status == AssignmentStatus.PENDING:
            actions.append("accept")
        if status in (AssignmentStatus.PENDING, AssignmentStatus.ACCEPTED):
            actions.append("start")
        if status in ACTIVE_STATUSES:
            actions.append("complete")
            actions.append("return")
        if not item.get("read_at") and status in ACTIVE_STATUSES:
            actions.append("read")

    if (is_sender or role in CANCELLER_ROLES) and status in ACTIVE_STATUSES:
        actions.append("cancel")

    return actions


# ============================================================
# ★ کمکی‌های تاریخ
# ============================================================
def _today() -> str:
    return datetime.now().strftime("%Y/%m/%d")


def _get_user_role(user_id: int) -> str:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return row["role"] if row else ""
    finally:
        connection.close()


def _add_working_days(start_date_str: str, days: int) -> str:
    try:
        from services.calendar.working_days import add_working_days
        result = add_working_days(start_date_str, days)
        if hasattr(result, "strftime"):
            return result.strftime("%Y/%m/%d")
        return str(result)
    except Exception:
        try:
            d = datetime.strptime(start_date_str, "%Y/%m/%d")
        except ValueError:
            d = datetime.now()
        return (d + timedelta(days=days)).strftime("%Y/%m/%d")