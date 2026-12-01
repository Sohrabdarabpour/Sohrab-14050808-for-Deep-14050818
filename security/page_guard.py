"""نگهبان سراسری دسترسی به صفحات.

هر endpoint که در ``security.pages`` به یک صفحه نگاشت شده باشد، قبل از
اجرای ویو بررسی می‌شود: کاربر باید آن صفحه را در نقش‌های خود داشته باشد،
وگرنه با خطای ۴۰۳ (صفحه‌ی فارسی «دسترسی ندارید») روبه‌رو می‌شود.

قواعد:
    * endpointهای نگاشت‌نشده (شمارنده‌ها، dropdown، فایل‌های AJAX، خروجی‌های
      JSON و مسیرهای احراز هویت) آزاد می‌مانند تا رفتار فعلی نشکند.
    * صفحه‌های ``always_visible`` (داشبورد، کارتابل، اعلان‌ها، دستیار،
      پروفایل، یادداشت‌ها) هیچ‌گاه مسدود نمی‌شوند.
    * مدیر نرم‌افزار و دارنده‌ی ``wp.view.all`` همیشه عبور می‌کنند تا
      قفل‌شدن کامل سیستم رخ ندهد.
    * درخواست‌های بدون نشست (قبل از ورود) توسط ``login_required`` ویوها
      مدیریت می‌شوند؛ این نگهبان فقط کاربر وارد‌شده را بررسی می‌کند.
"""

from flask import abort, request, session

#: ★ توجه: اینجا ماژول را import می‌کنیم (نه نام‌ها را) تا هر بار مقدار
#: زنده‌ی ALWAYS_VISIBLE خوانده شود. فهرست صفحه‌ها هنگام بالا آمدن اپ با
#: sync_with_app() بازسازی می‌شود و یک binding با-مقدار، مقدار کهنه را
#: نگه می‌داشت — یعنی صفحه‌های همیشه‌باز تازه‌کشف‌شده مسدود می‌شدند.
from security import pages as pages_module
from security.decorators import current_permissions, reset_cache

#: نقش‌هایی که همیشه به همه‌ی صفحات دسترسی دارند
BYPASS_ROLE_CODES = frozenset({"admin"})

#: مجوزی که به‌تنهایی کل سیستم را باز می‌کند
BYPASS_PERMISSION = "wp.view.all"

#: endpointهایی که هرگز نباید مسدود شوند (ورود، خروج، خطا)
EXEMPT_ENDPOINTS = frozenset({
    "static",
    "auth.login",
    "auth.logout",
    "auth.change_password",
    "main.access_denied",
    "profile.profile",
})

#: پیشوندهای معاف از بررسی
EXEMPT_PREFIXES = ("static", "auth.")


def _is_exempt(endpoint):
    """آیا این endpoint از بررسی معاف است؟"""
    if endpoint in EXEMPT_ENDPOINTS:
        return True
    return any(endpoint.startswith(prefix) for prefix in EXEMPT_PREFIXES)


def _bypasses_pages(user_id):
    """آیا کاربر به‌دلیل نقش/مجوز، از بررسی صفحات معاف است؟"""
    from security.decorators import current_role_codes

    if BYPASS_ROLE_CODES.intersection(current_role_codes()):
        return True
    return BYPASS_PERMISSION in current_permissions()


def guard_page_access():
    """درخواست را با فهرست صفحات قابل مشاهده‌ی کاربر تطبیق می‌دهد.

    اگر مسیر به صفحه‌ای تعلق داشته باشد که کاربر آن را ندارد، ``abort(403)``
    صادر می‌شود. درخواست‌های OPTIONS و HEAD بررسی نمی‌شوند.
    """
    if request.method == "OPTIONS":
        return None

    endpoint = request.endpoint
    if not endpoint or _is_exempt(endpoint):
        return None

    user_id = session.get("user_id")
    if not user_id:
        # ویوهای محافظت‌شده خودشان به ورود هدایت می‌کنند
        return None

    page = pages_module.page_for_endpoint(endpoint)
    if not page or page in pages_module.ALWAYS_VISIBLE:
        return None

    if _bypasses_pages(user_id):
        return None

    from services.roles import role_service

    reset_cache()
    if page not in role_service.user_pages(user_id):
        abort(403)

    return None


def register(app):
    """ثبت نگهبان روی اپلیکیشن.

    ثبت با ``before_request`` و بدون نام است تا بعد از سایر
    ``before_request``ها (CSRF و ردیابی فعالیت) اجرا شود.
    """
    app.before_request(guard_page_access)


__all__ = [
    "BYPASS_ROLE_CODES",
    "BYPASS_PERMISSION",
    "EXEMPT_ENDPOINTS",
    "guard_page_access",
    "register",
]
