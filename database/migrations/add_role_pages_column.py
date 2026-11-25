"""افزودن ستون ``pages`` به جدول roles.

هر نقش فهرست صفحات قابل مشاهده‌ی خود را به صورت JSON نگه می‌دارد.
اگر خالی باشد، صفحات از روی مجوزهای نقش استنتاج می‌شوند تا رفتار
سیستم‌های موجود تغییر نکند. اجرای مکرر بی‌خطر است.
"""

import logging
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, PROJECT_ROOT)

from database.connection import get_connection

logger = logging.getLogger(__name__)

#: (نام ستون، تعریف کامل ستون)
COLUMNS = [
    ("pages", "TEXT NOT NULL DEFAULT '[]'"),
]


def add_role_pages_column():
    """ستون pages را در صورت نبود اضافه می‌کند."""
    connection = get_connection()
    try:
        existing = {
            col["name"] for col in
            connection.execute("PRAGMA table_info(roles)").fetchall()
        }
        added = []
        for name, ddl in COLUMNS:
            if name in existing:
                continue
            connection.execute(f"ALTER TABLE roles ADD COLUMN {name} {ddl}")
            added.append(name)
            logger.info("ستون %s به roles اضافه شد", name)

        connection.commit()

        if added:
            logger.info("%s ستون به roles اضافه شد", len(added))
    finally:
        connection.close()


if __name__ == "__main__":
    add_role_pages_column()
