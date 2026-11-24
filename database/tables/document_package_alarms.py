"""جدول document_package_alarms — هشدارهای پکیج سند (با dedupe).

هر هشدار فقط یک‌بار با کلید یکتا (dedupe_key) ساخته می‌شود تا اسکن‌های
مکرر باعث انبوه‌شدن اعلان‌ها نشوند.

چرخه‌ی وضعیت:
    pending → sent → acked
"""

TABLE_NAME = "document_package_alarms"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS document_package_alarms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id INTEGER NOT NULL,
            assignment_id INTEGER,

            alarm_type TEXT NOT NULL,
            level TEXT NOT NULL DEFAULT 'warning',
            due_at TEXT,

            target_user_id INTEGER,

            status TEXT NOT NULL DEFAULT 'pending',
            dedupe_key TEXT NOT NULL,

            title TEXT,
            message TEXT,
            payload TEXT,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            sent_at TEXT,
            acked_at TEXT,

            FOREIGN KEY (package_id) REFERENCES document_packages(id) ON DELETE CASCADE,
            FOREIGN KEY (assignment_id) REFERENCES document_package_assignments(id) ON DELETE CASCADE,
            FOREIGN KEY (target_user_id) REFERENCES users(id) ON DELETE SET NULL
        )
    """

INDEX_SQL = [
    """CREATE UNIQUE INDEX IF NOT EXISTS idx_dpal_dedupe
       ON document_package_alarms(dedupe_key)""",
    """CREATE INDEX IF NOT EXISTS idx_dpal_status_due
       ON document_package_alarms(status, due_at)""",
    """CREATE INDEX IF NOT EXISTS idx_dpal_package
       ON document_package_alarms(package_id)""",
    """CREATE INDEX IF NOT EXISTS idx_dpal_target
       ON document_package_alarms(target_user_id, status)""",
]


def create(cursor):
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)
