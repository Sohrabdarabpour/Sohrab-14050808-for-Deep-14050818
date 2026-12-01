# Sohrab/routes/search/__init__.py
"""Blueprint جستجوی پیشرفته اسناد (روی جدول پکیج سند)."""

from flask import Blueprint

search_bp = Blueprint(
    "search",
    __name__,
    url_prefix="/search",
    template_folder="../../templates/search",
)

from . import search_routes  # noqa: E402,F401  (ثبت مسیرها)

__all__ = ["search_bp"]
