"""بسته جداول — ساختار دیتابیس.

هر جدول در فایل خودش قرار دارد و فقط DDL است (ساختار + ایندکس).
منطق خواندن/نوشتن در database/repositories/ است.
"""

# ═══════ ★★★ نقش و دسترسی (سیستم جدید) ★★★ ═══════
from . import roles
from . import user_roles

# ═══════ جداول قدیمی ═══════
from . import users
from . import document_statuses
from . import areas
from . import departments
from . import document_groups
from . import document_subgroups
from . import group_subgroups
from . import subgroup_departments
from . import contractors
from . import contract_types
from . import project_roles
from . import projects
from . import project_members
from . import notifications
from . import assistant_logs
from . import assistant_feedback
from . import calendar_holidays
from . import calendar_holiday_events

# ═══════ ★★★ جداول جدید: پکیج سند مستقل (Work Package) ★★★ ═══════
from . import work_package_stages  # ★ مراحل پویا — باید پیش از پکیج‌ها ساخته شود
from . import document_package_counters
from . import document_packages
from . import document_package_assignments
from . import document_package_events
from . import document_package_deficiencies
from . import document_package_attachments
from . import document_package_wp_links
from . import document_package_references
from . import document_package_steps
from . import document_package_scans
from . import document_package_alarms
from . import document_package_correspondence  # ★ جدید — مکاتبات/پیرو/پیگیری


TABLES = [
    # --- ★★★ نقش و دسترسی (سیستم جدید) ★★★ ---
    roles,
    user_roles,

    # --- جداول پایه (ترتیب وابستگی) ---
    users,
    document_statuses,
    areas,
    departments,
    document_groups,
    document_subgroups,
    group_subgroups,
    subgroup_departments,
    contractors,
    contract_types,
    project_roles,
    projects,
    project_members,
    notifications,
    assistant_logs,
    assistant_feedback,
    calendar_holidays,
    calendar_holiday_events,

    # --- ★★★ پکیج سند جدید (مستقل) ★★★ ---
    work_package_stages,  # ★ مراحل پویا + گراف انتقال
    document_package_counters,
    document_packages,
    document_package_assignments,
    document_package_events,
    document_package_deficiencies,
    document_package_attachments,
    document_package_wp_links,  # ★ جدید
    document_package_references,  # ★ جدید
    document_package_steps,  # ★ جدید
    document_package_scans,  # ★ جدید
    document_package_alarms,  # ★ جدید — هشدارها با dedupe
    document_package_correspondence,  # ★ جدید — مکاتبات/پیرو/پیگیری
]

__all__ = ["TABLES", "create_all", "create_indexes"]


def create_all(cursor):
    """ساخت همه جداول به ترتیب وابستگی."""
    for module in TABLES:
        module.create(cursor)


def create_indexes(cursor):
    """ساخت ایندکس‌ها — در همان فایل جدول تعریف شده‌اند."""
    for module in TABLES:
        for statement in module.INDEX_SQL:
            cursor.execute(statement)