"""افزودن ستون‌های پروفایل کاربر به جدول users.

اجرای مکرر بی‌خطر است (هر ستون فقط اگر نبود اضافه می‌شود).
"""

import logging
import sys
import os

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, PROJECT_ROOT)

from database.connection import get_connection

logger = logging.getLogger(__name__)


def add_user_profile_columns():
    connection = get_connection()
    try:
        columns = [
            ("email", "TEXT"),
            ("phone", "TEXT"),
            ("position", "TEXT"),
            ("bio", "TEXT"),
            ("avatar", "TEXT"),
        ]

        existing_names = {
            col["name"]
            for col in connection.execute("PRAGMA table_info(users)").fetchall()
        }

        for name, column_type in columns:
            if name in existing_names:
                logger.debug("ستون %s از قبل در users وجود دارد", name)
                continue
            connection.execute(
                f"ALTER TABLE users ADD COLUMN {name} {column_type}"
            )
            logger.info("ستون %s به users اضافه شد", name)

        connection.commit()
        logger.info("Migration ستون‌های پروفایل کاربر انجام شد")
    finally:
        connection.close()


if __name__ == "__main__":
    add_user_profile_columns()
