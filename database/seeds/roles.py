"""داده‌های پیش‌فرض — نقش‌ها و تخصیص نقش به کاربران.

نقش‌های سیستمی (مدیر نرم‌افزار، مدیر، کنترل مستندات، سرپرست، کارشناس)
با مجوزهای کامل درج می‌شوند و سپس کاربران بدون نقش بر اساس ستون قدیمی
``users.role`` به نقش متناظر خودشان وصل می‌شوند.
"""


def create_default_roles():
    """درج نقش‌های پیش‌فرض و تخصیص اولیه به کاربران."""
    from services.roles import role_service

    inserted = role_service.ensure_default_roles()
    if inserted:
        print(f"✅ {inserted} نقش پیش‌فرض ایجاد شد")

    synced = role_service.sync_system_role_permissions()
    if synced:
        print(f"✅ مجوزهای {synced} نقش سیستمی به‌روزرسانی شد")

    pages = role_service.sync_system_role_pages()
    if pages:
        print(f"✅ صفحات {pages} نقش سیستمی تعیین شد")

    assigned = role_service.backfill_user_roles()
    if assigned:
        print(f"✅ نقش به {assigned} کاربر تخصیص یافت")


def run():
    """اجرای seed این ماژول."""
    create_default_roles()
