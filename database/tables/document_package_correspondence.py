"""مکاتبات و گردش‌های یک موضوع (نامه پیرو، پیگیری، نواقص، استعلام نظر).

یک «موضوع» (پکیج سند) در طول عمرش ده‌ها گردش دارد:

    * **نامه‌ی اصلی** — نامه‌ی ورودی کارفرما/پیمانکار که سند با آن باز می‌شود.
    * **نامه پیرو** — پیمانکار یا کارفرما پس از نامه‌ی اصلی می‌فرستد و به
      همان موضوع الحاق می‌شود (نه سند جدید).
    * **پیگیری به کارفرما** — چند بار پشت سر هم، تا پاسخ برسد.
    * **رفع نقص** — از پیمانکار خواسته می‌شود و پاسخش ثبت می‌شود.
    * **استعلام نظر از واحد بیرونی** — ارسال به واحد طراحی/فنی و دریافت پاسخ.
    * **پاسخ نهایی** — نامه‌ی خروجی که موضوع را می‌بندد.

هر ردیف یک «قلم مکاتبه» است؛ ``direction`` مشخص می‌کند ورودی است یا خروجی
و ``parent_id`` امکان زنجیره‌سازی (پاسخِ یک پیگیری) را می‌دهد. فایل‌های
پیوست از طریق ``document_package_attachments`` با ``correspondence_id``
به قلم مکاتبه وصل می‌شوند تا سابقه‌ی هر گردش کامل باشد.
"""

TABLE_NAME = "document_package_correspondence"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS document_package_correspondence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            package_id INTEGER NOT NULL,
            parent_id INTEGER,
            kind TEXT NOT NULL DEFAULT 'followup',
            direction TEXT NOT NULL DEFAULT 'outgoing',
            subject TEXT,
            letter_no TEXT,
            letter_date TEXT,
            party TEXT,
            party_type TEXT,
            channel TEXT,
            summary TEXT,
            body TEXT,
            stage_code TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            sent_at TEXT,
            due_date TEXT,
            answered_at TEXT,
            delay_days INTEGER NOT NULL DEFAULT 0,
            followup_no INTEGER,
            priority TEXT,
            created_by INTEGER,
            updated_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (package_id) REFERENCES document_packages(id) ON DELETE CASCADE,
            FOREIGN KEY (parent_id) REFERENCES document_package_correspondence(id) ON DELETE SET NULL,
            FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
            FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
        )
    """

INDEX_SQL = [
    """CREATE INDEX IF NOT EXISTS idx_dpc_package
       ON document_package_correspondence(package_id, is_active)""",
    """CREATE INDEX IF NOT EXISTS idx_dpc_parent
       ON document_package_correspondence(parent_id)""",
    """CREATE INDEX IF NOT EXISTS idx_dpc_kind
       ON document_package_correspondence(kind)""",
    """CREATE INDEX IF NOT EXISTS idx_dpc_status
       ON document_package_correspondence(status)""",
    """CREATE INDEX IF NOT EXISTS idx_dpc_due
       ON document_package_correspondence(due_date)""",
]


def create(cursor):
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)
