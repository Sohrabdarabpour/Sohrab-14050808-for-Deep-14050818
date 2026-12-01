"""سرویس‌های پکیج سند (Work Package).

این سرویس‌ها تنها منبع داده‌شان جدول‌های document_packages و
document_package_* است و به جدول قدیمی documents وابسته نیستند.
"""

from . import wp_event_service
from . import wp_service
from . import wp_sla_service
from . import wp_assignment_service
from . import wp_attachment_service
from . import wp_preview_service
from . import wp_deficiency_service
from . import wp_alarm_service
from . import wp_step_service
from . import wp_list_service
from . import wp_excel_service
from . import wp_bulk_service

__all__ = [
    "wp_event_service",
    "wp_service",
    "wp_sla_service",
    "wp_assignment_service",
    "wp_attachment_service",
    "wp_preview_service",
    "wp_deficiency_service",
    "wp_alarm_service",
    "wp_step_service",
    "wp_list_service",
    "wp_excel_service",
    "wp_bulk_service",
]