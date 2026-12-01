"""جدول notifications — اعلان‌ها

این فایل بخشی از تفکیک ماژول بزرگ init_db.py است؛ برای اصلاح هر موضوع
فقط همین فایل را باز کنید.
"""
TABLE_NAME = "notifications"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT,
            link TEXT,
            notification_type TEXT DEFAULT 'info',
            category TEXT DEFAULT 'system',   -- ★ دسته‌ی رویداد: assignment|alarm|package|system
            document_id INTEGER,              -- ★ شناسه‌ی پکیج سند
            assignment_id INTEGER,            -- ★ ارجاع مرتبط
            alarm_id INTEGER,                 -- ★ هشدار مرتبط
            is_read INTEGER NOT NULL DEFAULT 0,
            is_dismissed INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP,             -- ★ بدون DEFAULT
            read_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE,
            FOREIGN KEY (document_id) REFERENCES document_packages(id)
                ON DELETE CASCADE,
            FOREIGN KEY (assignment_id) REFERENCES document_package_assignments(id)
                ON DELETE CASCADE,
            FOREIGN KEY (alarm_id) REFERENCES document_package_alarms(id)
                ON DELETE CASCADE
        )
    """

INDEX_SQL = [
    """
        CREATE INDEX IF NOT EXISTS idx_notif_user
        ON notifications(user_id)
    """,
    """
        CREATE INDEX IF NOT EXISTS idx_notif_unread
        ON notifications(user_id, is_read)
    """,
    """
        CREATE INDEX IF NOT EXISTS idx_notif_created
        ON notifications(created_at)
    """,
    """
        CREATE INDEX IF NOT EXISTS idx_notif_document
        ON notifications(document_id)
    """,
    """
        CREATE INDEX IF NOT EXISTS idx_notif_category
        ON notifications(user_id, category)
    """,
]

def create(cursor):
    """ساخت جدول و ایندکس‌های آن."""
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)
