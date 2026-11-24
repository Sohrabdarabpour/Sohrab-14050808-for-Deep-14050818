"""خروجی اکسل از فهرست پکیج‌های سند.

از همان فیلترهای صفحه‌ی فهرست استفاده می‌کند (``wp_list_service``) تا
فایل خروجی دقیقاً همان چیزی باشد که کاربر روی صفحه می‌بیند.
"""

import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from helpers.date_helper import DateHelper
from services.work_package import wp_service

DEFAULT_SHEET_TITLE = "پکیج‌های سند"

HEADERS = [
    "کد DFC",
    "کد WP",
    "موضوع",
    "پیمانکار",
    "مرحله",
    "ثبت‌کننده",
    "تاریخ ثبت",
    "تاریخ نامه",
    "مهلت پاسخ (SLA)",
    "سررسید",
    "دیرکرد (روز)",
    "وضعیت",
    "نتیجه",
]


def _status_label(pkg):
    """برچسب وضعیت — همان منطق قالب ``list.html``."""
    if pkg.get("archived_at") or pkg.get("stage") == wp_service.Stage.ARCHIVED:
        return "بایگانی‌شده"
    if pkg.get("stage") == wp_service.Stage.CANCELLED:
        return "لغوشده"
    if pkg.get("stage") == wp_service.Stage.CLOSED or pkg.get("closed_at"):
        return "بسته‌شده"
    if pkg.get("is_overdue"):
        return f"{pkg.get('overdue_days') or 0} روز تأخیر"
    return "در موعد"


def _jalali(value):
    """تبدیل تاریخ میلادی به شمسی؛ مقدار خالی → رشته‌ی خالی."""
    if not value:
        return ""
    try:
        return DateHelper.format_jalali(value)
    except Exception:  # noqa: BLE001
        return str(value)


def _jalali_datetime(value):
    if not value:
        return ""
    try:
        return DateHelper.format_jalali_datetime(value)
    except Exception:  # noqa: BLE001
        return str(value)


def build_workbook(packages, sheet_title=DEFAULT_SHEET_TITLE):
    """ساخت Workbook از ردیف‌های پکیج."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_title
    sheet.sheet_view.rightToLeft = True
    sheet.append(HEADERS)

    header_font = Font(bold=True, color="FFFFFF", size=11, name="Tahoma")
    header_fill = PatternFill("solid", fgColor="1B698B")
    header_align = Alignment(horizontal="center", vertical="center",
                             wrap_text=True)
    for cell in sheet[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align
    sheet.row_dimensions[1].height = 30

    body_font = Font(size=10, name="Tahoma")
    body_align = Alignment(horizontal="right", vertical="center",
                           wrap_text=False)
    center_align = Alignment(horizontal="center", vertical="center")

    for pkg in packages:
        sheet.append([
            pkg.get("dfc_code") or "",
            pkg.get("work_package_code") or "",
            pkg.get("subject") or "",
            pkg.get("contractor_name") or "",
            wp_service.STAGE_META.get(
                pkg.get("stage"), {},
            ).get("label") or pkg.get("stage") or "",
            pkg.get("registered_by_name") or "",
            _jalali_datetime(pkg.get("registered_at")),
            _jalali(pkg.get("date_letter") or pkg.get("date_received")),
            pkg.get("sla_effective_days") or pkg.get("sla_days") or "",
            _jalali(pkg.get("response_due_date")),
            pkg.get("overdue_days") or 0,
            _status_label(pkg),
            pkg.get("final_result") or "",
        ])

    for row in sheet.iter_rows(min_row=2, max_row=sheet.max_row):
        for cell in row:
            cell.font = body_font
            cell.alignment = body_align
        # ستون‌های عددی وسط‌چین
        row[10].alignment = center_align

    for index, column_cells in enumerate(sheet.columns, start=1):
        longest = 10
        for cell in column_cells:
            if cell.value:
                longest = max(longest, len(str(cell.value)))
        sheet.column_dimensions[get_column_letter(index)].width = min(
            longest + 4, 45,
        )

    sheet.freeze_panes = "A2"
    return workbook


def build_packages_excel(packages, sheet_title=DEFAULT_SHEET_TITLE):
    """برگرداندن فایل اکسل به‌صورت جریان بایت (برای send_file)."""
    workbook = build_workbook(packages, sheet_title=sheet_title)
    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


def build_filename(prefix="work_packages"):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.xlsx"


__all__ = [
    "HEADERS",
    "build_workbook",
    "build_packages_excel",
    "build_filename",
]
