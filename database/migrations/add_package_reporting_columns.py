"""افزودن ستون‌های گزارش‌گیری به جدول document_packages.

این ستون‌ها برای بازسازی گزارش‌های سازمانی (واحد، دپارتمان، ناحیه، وضعیت،
پیمانکار، پروژه، دیرکرد) روی جدول جدید لازم هستند و در مهاجرت تاریخی
از جدول قدیمی نیز پر می‌شوند.

اجرای مکرر بی‌خطر است (هر ستون فقط اگر نبود اضافه می‌شود).
"""

import logging

from database.connection import get_connection

logger = logging.getLogger(__name__)

#: (نام ستون، نوع)
COLUMNS = [
    # طبقه‌بندی سازمانی
    ("area_id", "INTEGER"),
    ("department_id", "INTEGER"),
    ("status_id", "INTEGER"),
    # تاریخ‌ها و ردیابی
    ("date_referral", "TEXT"),
    ("deadline", "TEXT"),
    ("contractor_letter_number", "TEXT"),
    ("final_letter_number", "TEXT"),
    ("final_delay", "TEXT"),
    ("request_complete_docs", "TEXT"),
    ("complete_docs_by_contractor", "TEXT"),
    ("colleague", "TEXT"),
    ("responsible_party", "TEXT"),
    ("response_status_text", "TEXT"),
    # ردیابی مهاجرت تاریخی
    ("legacy_id", "INTEGER"),
    ("legacy_package_code", "TEXT"),
]

INDEX_SQL = [
    "CREATE INDEX IF NOT EXISTS idx_dp_area ON document_packages(area_id)",
    "CREATE INDEX IF NOT EXISTS idx_dp_department ON document_packages(department_id)",
    "CREATE INDEX IF NOT EXISTS idx_dp_status ON document_packages(status_id)",
    "CREATE INDEX IF NOT EXISTS idx_dp_date_referral ON document_packages(date_referral)",
    "CREATE INDEX IF NOT EXISTS idx_dp_deadline ON document_packages(deadline)",
    "CREATE INDEX IF NOT EXISTS idx_dp_legacy_id ON document_packages(legacy_id)",
    "CREATE INDEX IF NOT EXISTS idx_dp_legacy_pkg ON document_packages(legacy_package_code)",
]


def add_package_reporting_columns():
    """ستون‌های گزارش‌گیری را در صورت نبود اضافه می‌کند."""
    connection = get_connection()
    try:
        existing = {
            col["name"]
            for col in connection.execute(
                "PRAGMA table_info(document_packages)"
            ).fetchall()
        }
        added = []
        for name, col_type in COLUMNS:
            if name in existing:
                continue
            connection.execute(
                "ALTER TABLE document_packages ADD COLUMN %s %s" % (name, col_type)
            )
            added.append(name)

        for statement in INDEX_SQL:
            connection.execute(statement)
        connection.commit()

        if added:
            logger.info("%s ستون گزارش‌گیری به document_packages اضافه شد", len(added))
        else:
            logger.debug("همه ستون‌های گزارش‌گیری از قبل وجود داشتند")
    finally:
        connection.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    add_package_reporting_columns()
    print("OK - reporting columns ensured")
