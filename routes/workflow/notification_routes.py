"""
روت‌های اعلان‌ها — مدل رویدادمحور

هر اعلان یک رویداد است و به پکیج/یادداشت/ارجاع/هشدار وصل می‌شود.
دسته‌بندی و مقصد کلیک از `NotificationService` خوانده می‌شود؛ این فایل
هیچ منطق تجاری تکراری ندارد.
"""
from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify,
)

from . import notification_bp
from services.workflow import NotificationService
from services.roles import role_service
from security.decorators import login_required, current_role_codes


PAGE_SIZE = 40


# ============================================================
# ★ کمکی — کاربر جاری
# ============================================================
def _user():
    """کاربر جاری — نقش اصلی از جدول نقش‌های جدید خوانده می‌شود."""
    codes = sorted(current_role_codes())
    primary = role_service.primary_role_code(session.get("user_id"))
    return {
        "id": session.get("user_id"),
        "role": primary or (codes[0] if codes else None),
        "roles": codes,
        "full_name": session.get("full_name"),
    }


def _valid_category(value):
    if value and value in NotificationService.CATEGORIES:
        return value
    return None


# ============================================================
# ★ فهرست اعلان‌ها
# ============================================================
@notification_bp.route("/", methods=["GET"])
@login_required
def list_notifications():
    """فهرست کامل اعلان‌های کاربر با فیلتر دسته و صفحه‌بندی."""
    user = _user()
    unread_only = request.args.get("unread") in ("1", "true", "on")
    category = _valid_category(request.args.get("category"))

    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1

    total = NotificationService.get_total_count(user["id"], unread_only=unread_only)
    total_pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, total_pages)

    notifications = NotificationService.list_for_user(
        user["id"],
        unread_only=unread_only,
        limit=PAGE_SIZE,
        offset=(page - 1) * PAGE_SIZE,
        category=category,
    )

    return render_template(
        "notifications/list.html",
        notifications=notifications,
        categories=NotificationService.get_category_counts(user["id"]),
        active_category=category,
        unread_only=unread_only,
        unread_count=NotificationService.get_unread_count(user["id"]),
        total=total,
        page=page,
        total_pages=total_pages,
    )


# ============================================================
# ★ API — کشوی اعلان‌ها
# ============================================================
@notification_bp.route("/dropdown", methods=["GET"])
@login_required
def dropdown():
    """آخرین اعلان‌های نخوانده برای کشوی سربرگ."""
    user = _user()
    try:
        limit = min(50, max(1, int(request.args.get("limit", 15))))
    except (TypeError, ValueError):
        limit = 15

    from datetime import datetime

    items = NotificationService.list_for_user(user["id"], unread_only=True, limit=limit)
    return jsonify({
        "notifications": items,
        "count": NotificationService.get_unread_count(user["id"]),
        "server_time": datetime.now().strftime("%Y/%m/%d %H:%M"),
    })


@notification_bp.route("/unread-count", methods=["GET"])
@login_required
def unread_count():
    user = _user()
    return jsonify({"count": NotificationService.get_unread_count(user["id"])})


# ============================================================
# ★ کلیک روی اعلان — مقصد از سرویس خوانده می‌شود
# ============================================================
@notification_bp.route("/<int:notification_id>/click", methods=["GET"])
@login_required
def click(notification_id):
    """خواندن اعلان و هدایت به مقصد نهایی."""
    user = _user()

    notif = NotificationService.get_by_id(notification_id, user_id=user["id"])
    if not notif:
        flash("اعلان یافت نشد.", "warning")
        return redirect(url_for("notifications.list_notifications"))

    NotificationService.mark_read(notification_id, user_id=user["id"])
    return redirect(notif["target_url"])


# ============================================================
# ★ علامت‌گذاری
# ============================================================
@notification_bp.route("/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_read(notification_id):
    user = _user()
    ok = NotificationService.mark_read(notification_id, user_id=user["id"])
    return jsonify({
        "success": bool(ok),
        "unread_count": NotificationService.get_unread_count(user["id"]),
    }), (200 if ok else 404)


@notification_bp.route("/<int:notification_id>/unread", methods=["POST"])
@login_required
def mark_unread(notification_id):
    user = _user()
    ok = NotificationService.mark_unread(notification_id, user_id=user["id"])
    return jsonify({
        "success": bool(ok),
        "unread_count": NotificationService.get_unread_count(user["id"]),
    }), (200 if ok else 404)


@notification_bp.route("/<int:notification_id>/dismiss", methods=["POST"])
@login_required
def dismiss(notification_id):
    user = _user()
    ok = NotificationService.dismiss(notification_id, user_id=user["id"])
    return jsonify({
        "success": bool(ok),
        "unread_count": NotificationService.get_unread_count(user["id"]),
    }), (200 if ok else 404)


@notification_bp.route("/read-all", methods=["POST"])
@login_required
def read_all():
    """خواندن همه اعلان‌ها — با امکان محدود کردن به یک دسته."""
    user = _user()
    payload = request.get_json(silent=True) or {}
    category = _valid_category(payload.get("category") or request.args.get("category"))

    NotificationService.mark_all_read(user["id"], category=category)
    return jsonify({
        "success": True,
        "unread_count": NotificationService.get_unread_count(user["id"]),
    })


@notification_bp.route("/package/<int:package_id>/read-all", methods=["POST"])
@login_required
def read_all_for_package(package_id):
    """خواندن همه اعلان‌های یک پکیج."""
    user = _user()
    ok = NotificationService.mark_all_read_for_package(user["id"], package_id)
    return jsonify({
        "success": bool(ok),
        "unread_count": NotificationService.get_unread_count(user["id"]),
    }), (200 if ok else 400)
