"""تعریف Blueprint بخش اسناد / پکیج سند.

این فایل تنها محل ساخت ``documents_bp`` است تا ماژول‌های زیرمجموعه
(پیوست، ارجاع، تکمیل، پکیج، ...) بتوانند روت‌های خود را روی آن ثبت کنند
بدون آنکه به یک ماژول روتِ خاص وابسته باشند.
"""

from flask import Blueprint

documents_bp = Blueprint(
    "documents",
    __name__,
    url_prefix="/documents",
)

__all__ = ["documents_bp"]
