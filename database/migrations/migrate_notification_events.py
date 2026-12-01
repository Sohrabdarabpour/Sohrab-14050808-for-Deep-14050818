"""مهاجرت اعلان‌ها به مدل رویدادمحور

ستون‌های `category`, `assignment_id`, `alarm_id` را اضافه می‌کند و
`category` را برای ردیف‌های موجود بر اساس منبعشان مقدار می‌دهد.

ایمن و تکرارپذیر است.
"""
import logging
import sqlite3
import sys

from database.connection import get_connection

logger = logging.getLogger(__name__)

_COLUMNS = (
    ("category", "TEXT DEFAULT 'system'"),
    ("assignment_id", "INTEGER"),
    ("alarm_id", "INTEGER"),
)

_INDEXES = (
    "CREATE INDEX IF NOT EXISTS idx_notif_document ON notifications(document_id)",
    "CREATE INDEX IF NOT EXISTS idx_notif_category ON notifications(user_id, category)",
)


_LEVEL_LABELS = {
    "info": "اطلاع",
    "warning": "هشدار",
    "critical": "بحرانی",
}


def _link_alarms(connection):
    """
    اتصال اعلان‌های هشدار به ردیف‌های document_package_alarms.

    عنوان اعلان هشدار به شکل «[برچسب سطح] عنوان» ساخته می‌شود، پس کلید
    تطبیق باید از برچسب سطح ساخته شود نه از کد خام آن.
    """
    alarms = connection.execute("""
        SELECT id, package_id, target_user_id, level, title
        FROM document_package_alarms
        ORDER BY id
    """).fetchall()

    buckets = {}
    for alarm in alarms:
        level = alarm["level"] or ""
        label = _LEVEL_LABELS.get(level, level)
        key = (alarm["package_id"], alarm["target_user_id"], "[%s] %s" % (
            label, alarm["title"] or ""
        ))
        buckets.setdefault(key, []).append(alarm["id"])

    linked = 0
    candidates = connection.execute("""
        SELECT id, user_id, document_id, title
        FROM notifications
        WHERE alarm_id IS NULL AND document_id IS NOT NULL
        ORDER BY id
    """).fetchall()

    for row in candidates:
        key = (row["document_id"], row["user_id"], row["title"])
        queue = buckets.get(key)
        if not queue:
            continue
        alarm_id = queue.pop(0)
        connection.execute(
            "UPDATE notifications SET alarm_id = ? WHERE id = ?", (alarm_id, row["id"])
        )
        linked += 1

    logger.info("اعلان‌های هشدار متصل‌شده: %d", linked)
    return linked


def migrate_notification_events(connection=None):
    """افزودن ستون‌های رویدادی به جدول notifications."""
    own = connection is None
    if own:
        connection = get_connection()
    connection.row_factory = sqlite3.Row

    try:
        existing = {
            row["name"] for row in connection.execute("PRAGMA table_info(notifications)")
        }
        if not existing:
            logger.warning("جدول notifications وجود ندارد")
            return 0

        added = 0
        for name, ddl in _COLUMNS:
            if name not in existing:
                connection.execute("ALTER TABLE notifications ADD COLUMN %s %s" % (name, ddl))
                added += 1

        for statement in _INDEXES:
            connection.execute(statement)

        # ── ۱) پر کردن document_id از لینک /work-package/<id> ──
        connection.execute("""
            UPDATE notifications
            SET document_id = CAST(SUBSTR(link, 15) AS INTEGER)
            WHERE document_id IS NULL
              AND link LIKE '/work-package/%'
              AND CAST(SUBSTR(link, 15) AS INTEGER) IN (SELECT id FROM document_packages)
        """)

        # ── ۲) وصل کردن اعلان‌های هشدار به alarm_id (یک‌به‌یک) ──
        _link_alarms(connection)

        # ── ۳) مقداردهی category بر اساس منبع هر ردیف ──
        # ★ ستون note_id حذف شده است؛ اعلان یادداشت دیگر وجود ندارد.
        connection.execute("""
            UPDATE notifications
            SET category = CASE
                WHEN alarm_id IS NOT NULL THEN 'alarm'
                WHEN assignment_id IS NOT NULL THEN 'assignment'
                WHEN document_id IS NOT NULL THEN 'package'
                ELSE 'system'
            END
        """)

        connection.commit()

        counts = {
            row["category"]: row["cnt"]
            for row in connection.execute(
                "SELECT category, COUNT(*) AS cnt FROM notifications GROUP BY category"
            )
        }
        logger.info("مهاجرت اعلان‌ها: %d ستون افزوده شد — %s", added, counts)
        return added
    except Exception as exc:
        connection.rollback()
        logger.exception("مهاجرت اعلان‌ها ناموفق: %s", exc)
        raise
    finally:
        if own:
            connection.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.stdout.reconfigure(encoding="utf-8")
    migrate_notification_events()
    print("OK")
