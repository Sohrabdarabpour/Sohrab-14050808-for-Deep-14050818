"""روت‌های صفحه‌ی «هشدارها» — مرکز هشدارهای پکیج سند.

مسیرها:
    GET  /work-package/alarms                     → فهرست هشدارهای کاربر
    POST /work-package/alarms/<id>/ack            → تأیید یک هشدار
    POST /work-package/alarms/ack-all             → تأیید گروهی
    GET  /work-package/alarms/count               → شمارش (برای badge)

این صفحه مستقل است تا هشدارها فقط از طریق اعلان‌های عمومی دیده نشوند.
"""

import logging

from flask import (
    flash, jsonify, redirect, render_template, request, session, url_for,
)

from services.work_package import wp_alarm_service

from . import work_package_bp


logger = logging.getLogger(__name__)


PAGE_SIZE = 50


def _uid():
    return session.get("user_id")


# ============================================================
# ★ فهرست هشدارها
# ============================================================
@work_package_bp.route("/alarms", methods=["GET"])
def alarms():
    """صفحه‌ی هشدارهای کاربر جاری با فیلتر وضعیت/سطح/نوع."""
    user_id = _uid()
    if not user_id:
        return redirect(url_for("auth.login"))

    # فیلتر وضعیت — پیش‌فرض: همه‌ی بازها (pending + sent)
    status = (request.args.get("status") or "open").strip()
    if status not in ("open", "pending", "sent", "acked", "all"):
        status = "open"

    level = (request.args.get("level") or "").strip() or None
    if level and level not in wp_alarm_service.LEVEL_LABELS:
        level = None

    alarm_type = (request.args.get("type") or "").strip() or None
    if alarm_type and alarm_type not in wp_alarm_service.ALARM_TITLES:
        alarm_type = None

    rows = wp_alarm_service.list_user_alarms(
        user_id,
        status=None if status == "all" else status,
        level=level,
        alarm_type=alarm_type,
        limit=PAGE_SIZE,
    )

    # ─── غنی‌سازی هر ردیف برای نمایش ───
    for row in rows:
        row["type_label"] = wp_alarm_service.ALARM_TITLES.get(
            row.get("alarm_type"), row.get("alarm_type") or "—",
        )
        row["level_label"] = wp_alarm_service.LEVEL_LABELS.get(
            row.get("level"), row.get("level") or "—",
        )
        row["created_jalali"] = _jalali_datetime(row.get("created_at"))
        row["due_jalali"] = _jalali_date(row.get("due_at"))
        row["acked_jalali"] = _jalali_datetime(row.get("acked_at"))

    stats = wp_alarm_service.alarm_stats(user_id)

    return render_template(
        "work_package/alarms.html",
        alarms=rows,
        stats=stats,
        status=status,
        level=level or "",
        alarm_type=alarm_type or "",
        level_labels=wp_alarm_service.LEVEL_LABELS,
        alarm_titles=wp_alarm_service.ALARM_TITLES,
        page_size=PAGE_SIZE,
    )


# ============================================================
# ★ تأیید یک هشدار
# ============================================================
@work_package_bp.route("/alarms/<int:alarm_id>/ack", methods=["POST"])
def ack_alarm(alarm_id):
    """علامت‌گذاری یک هشدار به‌عنوان «تأیید کردم»."""
    user_id = _uid()
    if not user_id:
        return redirect(url_for("auth.login"))

    ok = wp_alarm_service.ack_alarm(alarm_id, user_id=user_id)

    # پاسخ JSON برای فراخوانی AJAX
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or \
            request.is_json:
        return jsonify({
            "ok": ok,
            "alarm_id": alarm_id,
            "count": wp_alarm_service.count_user_alarms(user_id),
        })

    if ok:
        flash("هشدار تأیید شد.", "success")
    else:
        flash("این هشدار یافت نشد یا قبلاً تأیید شده است.", "warning")

    return redirect(_back_to_list(status=request.form.get("status")))


# ============================================================
# ★ تأیید گروهی
# ============================================================
@work_package_bp.route("/alarms/ack-all", methods=["POST"])
def ack_all_alarms():
    """تأیید همه‌ی هشدارهای باز کاربر."""
    user_id = _uid()
    if not user_id:
        return redirect(url_for("auth.login"))

    level = (request.form.get("level") or "").strip() or None
    if level and level not in wp_alarm_service.LEVEL_LABELS:
        level = None

    count = wp_alarm_service.ack_all_user_alarms(user_id, level=level)

    if count:
        flash(f"{count} هشدار تأیید شد.", "success")
    else:
        flash("هشدار بازی برای تأیید وجود ندارد.", "info")

    return redirect(_back_to_list(status=request.form.get("status")))


# ============================================================
# ★ شمارش (badge)
# ============================================================
@work_package_bp.route("/alarms/count", methods=["GET"])
def alarms_count():
    """تعداد هشدارهای باز کاربر — برای به‌روزرسانی badge."""
    user_id = _uid()
    if not user_id:
        return jsonify({"ok": False, "count": 0})

    return jsonify({
        "ok": True,
        "count": wp_alarm_service.count_user_alarms(user_id),
    })


# ============================================================
# ★ کمکی‌های نمایش
# ============================================================
def _back_to_list(status=None):
    """بازگشت به فهرست با حفظ فیلتر وضعیت."""
    if status and status in ("open", "pending", "sent", "acked", "all"):
        return url_for("work_package.alarms", status=status)
    return url_for("work_package.alarms")


def _jalali_date(value):
    if not value:
        return "—"
    try:
        from helpers.date_helper import DateHelper
        return DateHelper.format_jalali(value)
    except Exception:
        return str(value)


def _jalali_datetime(value):
    if not value:
        return "—"
    try:
        from helpers.date_helper import DateHelper
        return DateHelper.format_jalali_datetime(value)
    except Exception:
        return str(value)
