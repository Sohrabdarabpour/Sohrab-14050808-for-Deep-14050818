"""افزودن ستون سرپرست مستقیم به جدول users.

اگر ``users.supervisor_id`` پر باشد، همان ملاک است؛ در غیر این صورت
سرپرست از روی ``departments.supervisor_id`` تشخیص داده می‌شود.
اجرای مکرر بی‌خطر است.
"""

import logging
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, PROJECT_ROOT)

from database.connection import get_connection

logger = logging.getLogger(__name__)

#: (نام ستون، نوع)
COLUMNS = [
    ("supervisor_id", "INTEGER"),
]

INDEX_SQL = [
    """CREATE INDEX IF NOT EXISTS idx_users_supervisor
       ON users(supervisor_id)""",
]


def add_user_supervisor_column():
    connection = get_connection()
    try:
        existing = {
            col["name"] for col in
            connection.execute("PRAGMA table_info(users)").fetchall()
        }
        added = []
        for name, col_type in COLUMNS:
            if name in existing:
                continue
            connection.execute(
                f"ALTER TABLE users ADD COLUMN {name} {col_type}"
            )
            added.append(name)
            logger.info("ستون %s به users اضافه شد", name)

        for stmt in INDEX_SQL:
            connection.execute(stmt)
        connection.commit()

        if added:
            logger.info("%s ستون به users اضافه شد", len(added))
    finally:
        connection.close()


if __name__ == "__main__":
    add_user_supervisor_column()
