"""پیوست‌های سند (فایل‌های اسکن‌شده و پاسخ‌ها)."""

TABLE_NAME = "document_package_attachments"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS document_package_attachments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id INTEGER NOT NULL,
            parent_attachment_id INTEGER,
            correspondence_id INTEGER,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            mime TEXT,
            size INTEGER NOT NULL DEFAULT 0,
            sha256 TEXT,
            kind TEXT DEFAULT 'other',
            description TEXT,
            previewable INTEGER DEFAULT 0,
            uploaded_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (package_id) REFERENCES document_packages(id) ON DELETE CASCADE,
            FOREIGN KEY (correspondence_id)
                REFERENCES document_package_correspondence(id) ON DELETE SET NULL,
            FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE SET NULL
        )
    """

INDEX_SQL = [
    """CREATE INDEX IF NOT EXISTS idx_dpatt_package
       ON document_package_attachments(package_id)""",
    """CREATE INDEX IF NOT EXISTS idx_dpatt_parent
       ON document_package_attachments(parent_attachment_id)""",
    """CREATE INDEX IF NOT EXISTS idx_dpatt_corr
       ON document_package_attachments(correspondence_id)""",
]


def _ensure_column(cursor):
    """ستون ``correspondence_id`` را در جداول قدیمی اضافه می‌کند.

    ``CREATE TABLE IF NOT EXISTS`` روی دیتابیس موجود اثری ندارد؛ پس اگر
    ستون نباشد، ساخت ایندکس شکست می‌خورد. این تابع پیش از ایندکس‌سازی
    اجرا می‌شود تا هم دیتابیس تازه و هم قدیمی سالم بمانند.
    """
    try:
        columns = {
            col["name"]
            for col in cursor.execute(
                "PRAGMA table_info(document_package_attachments)"
            ).fetchall()
        }
    except Exception:  # noqa: BLE001
        return
    if "correspondence_id" in columns:
        return
    try:
        cursor.execute(
            "ALTER TABLE document_package_attachments "
            "ADD COLUMN correspondence_id INTEGER"
        )
    except Exception as exc:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).warning(
            "افزودن ستون correspondence_id ناموفق: %s", exc
        )


def create(cursor):
    cursor.execute(CREATE_SQL)
    _ensure_column(cursor)
    for statement in INDEX_SQL:
        cursor.execute(statement)


def migrate(cursor):
    """افزودن ستون اتصال پیوست به قلم مکاتبه در دیتابیس‌های قدیمی."""
    _ensure_column(cursor)
    try:
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_dpatt_corr "
            "ON document_package_attachments(correspondence_id)"
        )
    except Exception as exc:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).warning(
            "ایندکس idx_dpatt_corr ساخته نشد: %s", exc
        )