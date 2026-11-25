"""جدول roles — نقش‌های سیستم و مجوزهای هر نقش.

هر نقش مجموعه‌ای از مجوزهای عملیاتی و فهرست صفحات قابل مشاهده را به
صورت JSON نگه می‌دارد. این جدول منبع واحد حقیقت برای دسترسی‌هاست و
جای بررسی‌های پراکنده‌ی ``session["role"]`` را می‌گیرد.
"""

TABLE_NAME = "roles"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            code TEXT NOT NULL UNIQUE,
            color TEXT DEFAULT '#1b698b',
            description TEXT,
            permissions TEXT NOT NULL DEFAULT '[]',
            pages TEXT NOT NULL DEFAULT '[]',
            is_system INTEGER NOT NULL DEFAULT 0,
            sort_order INTEGER NOT NULL DEFAULT 0,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """

INDEX_SQL = [
    """
        CREATE INDEX IF NOT EXISTS idx_roles_code
        ON roles(code)
    """,
    """
        CREATE INDEX IF NOT EXISTS idx_roles_active
        ON roles(is_active)
    """,
]


def create(cursor):
    """ساخت جدول و ایندکس‌های آن."""
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)
