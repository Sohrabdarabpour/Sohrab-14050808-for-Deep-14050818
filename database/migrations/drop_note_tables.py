"""حذف کامل زیرسیستم یادداشت از دیتابیس.

جداول حذف‌شده (به ترتیب وابستگی):
    1. `note_events`      ← به `document_notes` وابسته است
    2. `document_notes`   ← والد `note_events`
    3. `workflow_steps`   ← فقط توسط دو جدول بالا استفاده می‌شد

ایندکس‌ها و triggerهای وابسته همراه جداول حذف می‌شوند. اجرای مکرر بی‌خطر
است: جدولی که وجود نداشته باشد نادیده گرفته می‌شود.

★ پیش از اجرا از دیتابیس پشتیبان بگیرید؛ این عملیات بازگشت‌ناپذیر است.
"""

import logging
import sys

from database.connection import get_connection

logger = logging.getLogger(__name__)

#: ترتیب حذف — فرزند پیش از والد
_DROP_ORDER = (
    "note_events",
    "document_notes",
    "workflow_steps",
)


def _table_exists(connection, table):
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def _count_rows(connection, table):
    row = connection.execute("SELECT COUNT(*) FROM [%s]" % table).fetchone()
    return int(row[0] or 0)


def drop_note_tables(connection=None):
    """حذف جداول زیرسیستم یادداشت.

    Returns:
        dict: `ok`, `dropped` (نگاشت جدول→تعداد ردیف حذف‌شده),
        `missing` (جدول‌هایی که از قبل نبودند).
    """
    own = connection is None
    if own:
        connection = get_connection()

    result = {"ok": True, "dropped": {}, "missing": []}
    try:
        # ★ کلیدهای خارجی باید موقتاً خاموش شوند تا حذف والد مسدود نشود
        connection.execute("PRAGMA foreign_keys = OFF")
        try:
            for table in _DROP_ORDER:
                if not _table_exists(connection, table):
                    result["missing"].append(table)
                    logger.info("جدول %s از قبل وجود نداشت", table)
                    continue

                count = _count_rows(connection, table)
                connection.execute("DROP TABLE IF EXISTS [%s]" % table)
                result["dropped"][table] = count
                logger.info("جدول %s حذف شد (%d ردیف)", table, count)

            # پاک‌سازی جدول داخلی توالی برای شناسه‌های خودافزا
            if _table_exists(connection, "sqlite_sequence"):
                for table in _DROP_ORDER:
                    connection.execute(
                        "DELETE FROM sqlite_sequence WHERE name = ?", (table,)
                    )

            connection.commit()
        finally:
            connection.execute("PRAGMA foreign_keys = ON")

        # ── اعتبارسنجی ──
        remaining = [t for t in _DROP_ORDER if _table_exists(connection, t)]
        if remaining:
            result["ok"] = False
            result["error"] = "این جداول هنوز باقی مانده‌اند: %s" % ", ".join(remaining)
            logger.error(result["error"])
        else:
            check = connection.execute("PRAGMA integrity_check").fetchone()[0]
            result["integrity"] = check
            fk = connection.execute("PRAGMA foreign_key_check").fetchall()
            result["foreign_key_ok"] = not fk
            if check != "ok":
                result["ok"] = False
                result["error"] = "integrity_check: %s" % check

        return result

    except Exception as exc:  # noqa: BLE001
        connection.rollback()
        logger.exception("حذف جداول یادداشت ناموفق بود")
        return {"ok": False, "error": str(exc)}

    finally:
        if own:
            connection.close()


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 60)
    print("حذف جداول زیرسیستم یادداشت")
    print("=" * 60)

    result = drop_note_tables()

    if not result.get("ok"):
        print("\n❌ ناموفق: %s" % result.get("error"))
        return 1

    print()
    for table, count in result.get("dropped", {}).items():
        print("  ✅ %-18s حذف شد (%d ردیف)" % (table, count))
    for table in result.get("missing", []):
        print("  ⏭️  %-18s از قبل نبود" % table)

    print()
    print("  integrity_check: %s" % result.get("integrity"))
    print("  کلیدهای خارجی: %s" % ("سالم" if result.get("foreign_key_ok") else "خطا"))
    print("\n✅ حذف جداول یادداشت کامل شد.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
