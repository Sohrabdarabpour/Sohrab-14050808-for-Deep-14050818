"""جدول user_roles — تخصیص نقش به کاربران.

هر کاربر می‌تواند چند نقش داشته باشد؛ مجموعه‌ی مجوزهای مؤثر او
اجتماع مجوزهای همه‌ی نقش‌های فعالش است. نقش اصلی (primary_role)
همان نقشی است که برای نمایش در فهرست کاربران استفاده می‌شود.
"""

TABLE_NAME = "user_roles"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS user_roles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role_id INTEGER NOT NULL,
            is_primary INTEGER NOT NULL DEFAULT 0,
            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            assigned_by INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id)
                ON DELETE CASCADE,
            FOREIGN KEY (role_id) REFERENCES roles(id)
                ON DELETE CASCADE,
            FOREIGN KEY (assigned_by) REFERENCES users(id)
                ON DELETE SET NULL,
            UNIQUE(user_id, role_id)
        )
    """

INDEX_SQL = [
    """
        CREATE INDEX IF NOT EXISTS idx_user_roles_user
        ON user_roles(user_id)
    """,
    """
        CREATE INDEX IF NOT EXISTS idx_user_roles_role
        ON user_roles(role_id)
    """,
    """
        CREATE INDEX IF NOT EXISTS idx_user_roles_primary
        ON user_roles(user_id, is_primary)
    """,
]


def create(cursor):
    """ساخت جدول و ایندکس‌های آن."""
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)
