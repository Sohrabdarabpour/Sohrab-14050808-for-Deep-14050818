from flask import Blueprint

reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/reports"
)

from . import responsible                  # ★ مسئول رسیدگی
from . import package_overdue              # ★ گزارش دیرکرد پکیج
from . import package_workload             # ★ گزارش بار کاری
from . import package_cycle_time           # ★ گزارش زمان چرخه
from . import package_archive              # ★ گزارش بایگانی و نگهداری
from . import correspondence_flow          # ★ گردش مکاتبات موضوع
from . import correspondence_overdue       # ★ مکاتبات معوق موضوع

# ★★★ گزارش‌های سازمانی — تغذیه از document_packages
from . import units                        # واحد سازمانی
from . import experts                      # کارشناسان
from . import projects                     # پروژه‌ها
from . import contractors                  # پیمانکاران
from . import delays                       # دیرکرد
from . import department_performance       # تحلیل عملکرد دپارتمان‌ها

from . import index                        # ★ فهرست مرکزی گزارش‌ها


__all__ = ["reports_bp"]
