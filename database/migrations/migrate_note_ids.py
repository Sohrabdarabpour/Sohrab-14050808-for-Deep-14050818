"""انتقال شناسه‌های یادداشت و اعلان از دامنه‌ی قدیمی به دامنه‌ی پکیج سند.

`document_notes.document_id` و `notifications.document_id` پیش‌تر به
`documents.id` (جدول قدیمی) اشاره می‌کردند. پس از حذف آن جدول، هر ردیف
از طریق `document_packages.legacy_id` به پکیج متناظر نگاشت می‌شود.

اجرای مکرر بی‌خطر است: ردیف‌هایی که شناسه‌شان از قبل شناسه‌ی پکیج است
(و در `legacy_id` وجود ندارد) دست‌نخورده می‌مانند.

★ اعلان‌های یادداشت حذف شده‌اند، اما `notifications` هنوز ردیف‌های
هشدار/ارجاع/پکیج دارد که `document_id` آن‌ها باید نگاشت شود.

⚠️ مهاجرت تاریخی — `document_notes` دیگر وجود ندارد. این اسکریپت با
`_table_exists` جداول غایب را رد می‌کند، پس اجرای دوباره بی‌خطر است؛
عملاً فقط `notifications` را نگاشت می‌کند.
"""

import logging

from database.connection import get_connection


logger = logging.getLogger(__name__)

#: جدول‌هایی که ستون `document_id` دارند و باید منتقل شوند.
#: ★ `document_notes` حذف شده؛ به‌عنوان یادگار نگه داشته شده و در زمان
#: اجرا نادیده گرفته می‌شود (نگاه کنید به `_table_exists`).
_TABLES = ("document_notes", "notifications")


def _table_exists(connection, table):
    return bool(
        connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
        ).fetchone()
    )


def migrate_note_ids(connection=None):
    """نگاشت `document_id` یادداشت‌ها و اعلان‌ها به شناسه‌ی پکیج سند.

    Returns:
        dict: تعداد ردیف‌های منتقل‌شده به‌ازای هر جدول.
    """
    own = connection is None
    if own:
        connection = get_connection()

    try:
        if not _table_exists(connection, "document_packages"):
            logger.warning("جدول document_packages وجود ندارد؛ مهاجرت انجام نشد")
            return {}

        # legacy_id → package id
        mapping = {
            row[0]: row[1]
            for row in connection.execute(
                "SELECT legacy_id, id FROM document_packages "
                "WHERE legacy_id IS NOT NULL AND legacy_id != id"
            ).fetchall()
        }
        logger.info("%s نگاشت قدیمی→جدید آماده شد", len(mapping))

        # شناسه‌هایی که از قبل شناسه‌ی معتبر پکیج هستند
        valid_ids = {
            row[0] for row in connection.execute("SELECT id FROM document_packages")
        }

        results = {}
        for table in _TABLES:
            if not _table_exists(connection, table):
                results[table] = 0
                continue

            rows = connection.execute(
                "SELECT id, document_id FROM %s WHERE document_id IS NOT NULL" % table
            ).fetchall()

            changed = 0
            unresolved = 0
            for row_id, doc_id in rows:
                if doc_id in valid_ids and doc_id not in mapping:
                    continue  # از قبل شناسه‌ی پکیج است
                new_id = mapping.get(doc_id)
                if new_id is None:
                    if doc_id not in valid_ids:
                        unresolved += 1
                    continue
                connection.execute(
                    "UPDATE %s SET document_id = ? WHERE id = ?" % table,
                    (new_id, row_id),
                )
                changed += 1

            results[table] = changed
            logger.info(
                "%s: %s ردیف منتقل شد، %s ردیف بدون نگاشت", table, changed, unresolved
            )

        connection.commit()
        return results

    except Exception:
        connection.rollback()
        logger.exception("مهاجرت شناسه‌های یادداشت ناموفق بود")
        raise
    finally:
        if own:
            connection.close()


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = migrate_note_ids()
    print("نتیجه مهاجرت شناسه‌ها:")
    for table, count in (result or {}).items():
        print("  %-20s %s ردیف" % (table, count))


if __name__ == "__main__":
    main()
