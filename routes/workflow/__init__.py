"""
Blueprint اعلان‌ها

★ زیرسیستم یادداشت (workflow_bp) حذف شده است؛ فقط اعلان‌ها باقی مانده‌اند.
"""

from flask import Blueprint

notification_bp = Blueprint(
    "notifications",
    __name__,
    url_prefix="/notifications",
)

# ★ ایمپورت روت‌ها بعد از تعریف Blueprint
from . import notification_routes  # noqa: E402, F401

__all__ = ["notification_bp"]
