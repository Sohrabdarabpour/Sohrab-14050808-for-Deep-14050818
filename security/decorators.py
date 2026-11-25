"""دکوراتورهای احراز هویت و مجوز — تنها نقطه‌ی کنترل دسترسی.

سه سطح دسترسی:
    * ``login_required`` — فقط ورود.
    * ``role_required("admin", ...)`` — داشتن یکی از این نقش‌ها.
    * ``permission_required("wp.create", ...)`` — داشتن مجوز؛ روش
      توصیه‌شده برای کد جدید.

مجوزهای مؤثر کاربر یک‌بار در هر درخواست محاسبه و در ``g`` کش می‌شوند
تا چندین بررسی در یک صفحه به دیتابیس فشار نیاورد.
"""

from functools import wraps

from flask import abort, g, redirect, session, url_for

from services.roles import role_service


# ════════════════════════════════════════════════════════════
# کمک‌کننده‌های کش‌شده در g
# ════════════════════════════════════════════════════════════
def current_user_id():
    """شناسه‌ی کاربر جاری یا None."""
    return session.get("user_id")


def current_permissions():
    """مجموعه‌ی مجوزهای کاربر جاری — در هر درخواست یک‌بار خوانده می‌شود."""
    if "_perms" in g:
        return g._perms

    user_id = session.get("user_id")
    if not user_id:
        g._perms = set()
        return g._perms

    try:
        g._perms = role_service.user_permissions(user_id)
    except Exception:
        g._perms = set()
    return g._perms


def current_role_codes():
    """کدهای نقش‌های تخصیص‌یافته به کاربر جاری."""
    if "_role_codes" in g:
        return g._role_codes

    user_id = session.get("user_id")
    if not user_id:
        g._role_codes = set()
        return g._role_codes

    try:
        codes = {r["code"] for r in role_service.user_roles(user_id)}
    except Exception:
        codes = set()

    if not codes:
        codes = {session.get("role") or "expert"}

    g._role_codes = codes
    return g._role_codes


def has_permission(code):
    """آیا کاربر جاری این مجوز را دارد؟"""
    return code in current_permissions()


def has_any_permission(*codes):
    """آیا کاربر جاری حداقل یکی از این مجوزها را دارد؟"""
    perms = current_permissions()
    return any(c in perms for c in codes)


def has_role(*codes):
    """آیا کاربر جاری یکی از این نقش‌ها را دارد؟"""
    return bool(current_role_codes() & set(codes))


def reset_cache():
    """پاک کردن کش — بعد از تغییر نقش‌های کاربر جاری."""
    for key in ("_perms", "_role_codes"):
        g.pop(key, None)


# ════════════════════════════════════════════════════════════
# دکوراتورها
# ════════════════════════════════════════════════════════════
def login_required(view):
    """اجبار به ورود."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped_view


def permission_required(*codes):
    """اجبار به داشتن همه‌ی مجوزهای داده‌شده."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("auth.login"))
            perms = current_permissions()
            if not all(code in perms for code in codes):
                abort(403)
            return view(*args, **kwargs)
        return wrapped_view
    return decorator


def permission_required_any(*codes):
    """اجبار به داشتن حداقل یکی از مجوزهای داده‌شده."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("auth.login"))
            perms = current_permissions()
            if not any(code in perms for code in codes):
                abort(403)
            return view(*args, **kwargs)
        return wrapped_view
    return decorator


def role_required(*roles):
    """اجبار به داشتن یکی از نقش‌ها (نام قدیمی، سازگار با کد موجود).

    ابتدا نقش‌های تخصیص‌یافته در سیستم جدید بررسی می‌شوند؛ اگر کاربر
    هیچ نقشی نداشته باشد، نقش قدیمی نشست ملاک است.
    """
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("auth.login"))

            if not (current_role_codes() & set(roles)):
                abort(403)

            return view(*args, **kwargs)
        return wrapped_view
    return decorator


__all__ = [
    "login_required",
    "permission_required",
    "permission_required_any",
    "role_required",
    "current_user_id",
    "current_permissions",
    "current_role_codes",
    "has_permission",
    "has_any_permission",
    "has_role",
    "reset_cache",
]
