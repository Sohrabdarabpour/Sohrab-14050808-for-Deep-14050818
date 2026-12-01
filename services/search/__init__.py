"""سرویس جستجوی پیشرفته روی پکیج‌های سند.

خروجی‌های عمومی:
    search_documents        جستجوی صفحه‌بندی‌شده روی document_packages
    get_search_suggestions  پیشنهادات autocomplete
"""

from .search_service import (
    ALLOWED_DATE_COLUMNS,
    SEARCHABLE_COLUMNS,
    SORTABLE_COLUMNS,
    get_search_suggestions,
    search_documents,
)

__all__ = [
    "ALLOWED_DATE_COLUMNS",
    "SEARCHABLE_COLUMNS",
    "SORTABLE_COLUMNS",
    "search_documents",
    "get_search_suggestions",
]
