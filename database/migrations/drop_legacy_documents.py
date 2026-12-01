"""حذف نهایی جدول قدیمی `documents` و جدول‌های وابسته.

پس از مهاجرت کامل به `document_packages` / `document_package_*`، جدول
`documents` و جدول‌های صرفاً قدیمیِ وابسته به آن دیگر کاربردی ندارند.
این ماژول حذف را به‌صورت idempotent انجام می‌دهد (اجرای دوباره بی‌خطر است).

جدول‌هایی که **باقی می‌مانند** (چون جریان کاری یادداشت روی آن‌ها زنده است):
    - document_notes   (فقط قید کلید خارجی به documents حذف می‌شود)
    - note_events
    - notifications    (فقط قید کلید خارجی به documents حذف می‌شود)

اجرا:
    python -m database.migrations.drop_legacy_documents
"""

import logging
import re
import sqlite3

from database.connection import get_connection


logger = logging.getLogger(__name__)


# قید کلید خارجی به documents، شامل ON DELETE/UPDATE که در خط بعد می‌آید.
# نکته: کامای پیش از قید **حفظ** می‌شود تا ستون قبلی به قید بعدی وصل بماند.
_DOC_FK_RE = re.compile(
    r"\s*FOREIGN\s+KEY\s*\([^)]*\)\s*REFERENCES\s+documents\s*\([^)]*\)"
    r"(?:\s+ON\s+(?:DELETE|UPDATE)\s+[A-Za-z]+(?:\s+[A-Za-z]+)?)?\s*,?",
    re.IGNORECASE,
)


# جدول‌هایی که باید حذف شوند — ترتیب: فرزندان قبل از والد.
LEGACY_TABLES = [
    "document_alarms",
    "document_completion_items",
    "document_completion_requests",
    "document_attachments",
    "document_references",
    "document_watchers",
    "document_assignments",
    "document_events",
    "document_counters",
    "documents",
]


def _table_exists(connection, name):
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (name,),
    ).fetchone()
    return row is not None


def _columns_of(connection, table):
    return [r[1] for r in connection.execute(f"PRAGMA table_info([{table}])")]


def _rebuild_without_documents_fk(connection, table, existing_columns):
    """بازسازی یک جدول بدون قید کلید خارجی به documents."""
    if not _table_exists(connection, table) or "document_id" not in existing_columns:
        return False

    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    if not row or "documents(" not in (row[0] or ""):
        return False

    tmp = f"{table}__no_doc_fk"
    create_sql = row[0]

    # حذف قید کلید خارجی به documents (ممکن است چندخطی باشد)
    create_sql = _DOC_FK_RE.sub("", create_sql)
    # پاک‌سازی کاماهای سرگردان پیش از پرانتز پایانی
    create_sql = re.sub(r",\s*,", ",", create_sql)
    create_sql = re.sub(r",(\s*\))", r"\1", create_sql)

    create_sql = re.sub(
        rf"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?\[?{table}\]?",
        f"CREATE TABLE [{tmp}]",
        create_sql,
        count=1,
        flags=re.IGNORECASE,
    )

    connection.execute(create_sql)
    cols = ", ".join(f"[{c}]" for c in existing_columns)
    connection.execute(f"INSERT INTO [{tmp}] ({cols}) SELECT {cols} FROM [{table}]")
    connection.execute(f"DROP TABLE [{table}]")
    connection.execute(f"ALTER TABLE [{tmp}] RENAME TO [{table}]")
    return True


def drop_legacy_documents(connection=None):
    """حذف جدول‌های قدیمی. خروجی: dict با شمارش‌ها."""
    own_connection = connection is None
    if own_connection:
        connection = get_connection()

    result = {"dropped": [], "rebuilt": [], "skipped": []}
    try:
        # FKs را موقتاً غیرفعال کن تا حذف‌ها مسدود نشوند
        connection.execute("PRAGMA foreign_keys = OFF")

        # ۱) قید کلید خارجی به documents را از جدول‌های باقی‌مانده بردار
        for table in ("document_notes", "notifications"):
            if _table_exists(connection, table):
                cols = _columns_of(connection, table)
                if _rebuild_without_documents_fk(connection, table, cols):
                    result["rebuilt"].append(table)

        # ۲) حذف جدول‌های قدیمی
        for table in LEGACY_TABLES:
            if _table_exists(connection, table):
                connection.execute(f"DROP TABLE IF EXISTS [{table}]")
                result["dropped"].append(table)
            else:
                result["skipped"].append(table)

        # پاک‌سازی ردیف‌های رهاشده در sqlite_sequence
        if _table_exists(connection, "sqlite_sequence"):
            for table in LEGACY_TABLES:
                connection.execute(
                    "DELETE FROM sqlite_sequence WHERE name = ?", (table,)
                )

        connection.execute("PRAGMA foreign_keys = ON")
        connection.commit()
    except Exception as exc:  # noqa: BLE001
        connection.rollback()
        logger.error("حذف جدول‌های قدیمی ناموفق: %s", exc)
        return {"ok": False, "error": str(exc)}
    finally:
        if own_connection:
            connection.close()

    result["ok"] = True
    return result


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = drop_legacy_documents()
    if not result.get("ok"):
        logger.error("❌ %s", result.get("error"))
        return
    logger.info("✅ حذف شد: %s", ", ".join(result["dropped"]) or "—")
    logger.info("✅ بازسازی شد: %s", ", ".join(result["rebuilt"]) or "—")
    logger.info("ℹ️  از قبل نبود: %s", ", ".join(result["skipped"]) or "—")


if __name__ == "__main__":
    main()
