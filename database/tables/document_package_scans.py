"""فایل‌های اسکن‌شده پکیج سند (نسخه تصویری نامه)."""

TABLE_NAME = "document_package_scans"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS document_package_scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id INTEGER NOT NULL,
            dfc_folder TEXT NOT NULL,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            size INTEGER DEFAULT 0,
            mime TEXT,
            uploaded_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (package_id) REFERENCES document_packages(id) ON DELETE CASCADE,
            FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE SET NULL
        )
    """

INDEX_SQL = [
    """CREATE INDEX IF NOT EXISTS idx_dpscans_package
       ON document_package_scans(package_id)""",
    """CREATE INDEX IF NOT EXISTS idx_dpscans_dfc_folder
       ON document_package_scans(dfc_folder)""",
]


def create(cursor):
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)
