"""سرویس‌های پکیج سند (جریان جدید).

شامل:
- package_service    — ثبت، شماره‌گذاری، تغییر مرحله
- assignment_service — ارجاع به کارشناسان
- reference_service  — ارجاع‌های مرتبط
- completion_service — تکمیل مدارک
- event_service      — تایم‌لاین رویدادها
- storage_service    — آپلود و پیش‌نمایش پیوست‌ها

★ سرویس‌های اسناد قدیمی (DocumentService / sla_service / alarm_service) حذف شدند.
   جایگزین آن‌ها: ``services.work_package.wp_sla_service`` و
   ``services.work_package.wp_alarm_service``.
"""

from . import assignment_service
from . import completion_service
from . import event_service
from . import package_service
from . import reference_service
from . import storage_service

__all__ = [
    "assignment_service",
    "completion_service",
    "event_service",
    "package_service",
    "reference_service",
    "storage_service",
]
