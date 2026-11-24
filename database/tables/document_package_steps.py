"""مراحل چرخه حیات پکیج سند (۹ مرحله)."""

TABLE_NAME = "document_package_steps"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS document_package_steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id INTEGER NOT NULL,
            step_number INTEGER NOT NULL,
            step_title TEXT NOT NULL,
            step_status TEXT NOT NULL DEFAULT 'pending',
            started_at TEXT,
            completed_at TEXT,
            completed_by INTEGER,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (package_id) REFERENCES document_packages(id) ON DELETE CASCADE,
            FOREIGN KEY (completed_by) REFERENCES users(id) ON DELETE SET NULL
        )
    """

INDEX_SQL = [
    """CREATE INDEX IF NOT EXISTS idx_dps_package
       ON document_package_steps(package_id)""",
    """CREATE INDEX IF NOT EXISTS idx_dps_step_number
       ON document_package_steps(step_number)""",
]


def create(cursor):
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)
