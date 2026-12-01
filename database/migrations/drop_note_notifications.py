"""حذف کامل اعلان‌های یادداشت از جدول `notifications`.

یادداشت‌های گردش‌کار دیگر اعلان تولید نمی‌کنند؛ رویدادهای یادداشت فقط در
کارتابل و صفحه‌ی خود یادداشت دیده می‌شوند. این ماژول:

    ۱) ردیف‌های `category = 'note'` را پاک می‌کند.
    ۲) ستون `note_id` و قید کلید خارجی آن را با بازسازی جدول برمی‌دارد.

اجرای مکرر بی‌خطر است (idempotent).

اجرا:
    python -m database.migrations.drop_note_notifications
"""

import logging
import re

from database.connection import get_connection


logger = logging.getLogger(__name__)

#: ستونی که باید حذف شود
_DROP_COLUMN = "note_id"

#: قید کلید خارجی به document_notes (ممکن است چندخطی باشد)
_NOTE_FK_RE = re.compile(
    r",?\s*FOREIGN\s+KEY\s*\(\s*note_id\s*\)\s*REFERENCES\s+document_notes\s*\([^)]*\)"
    r"(?:\s+ON\s+(?:DELETE|UPDATE)\s+[A-Za-z]+(?:\s+[A-Za-z]+)?)?",
    re.IGNORECASE,
)


def _table_exists(connection, name):
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def _columns_of(connection, table):
    return [r[1] for r in connection.execute("PRAGMA table_info([%s])" % table)]


def _rebuild_without_note_id(connection, columns):
    """بازسازی جدول `notifications` بدون ستون `note_id`."""
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='notifications'"
    ).fetchone()
    if not row:
        return False

    create_sql = row[0]

    # ۱) قید کلید خارجی note_id را حذف کن
    create_sql = _NOTE_FK_RE.sub("", create_sql)

    # ۲) تعریف ستون note_id را حذف کن (خط کامل با کاما/بدون کاما)
    create_sql = re.sub(
        r"\n\s*note_id\s+INTEGER\s*,?", "", create_sql, flags=re.IGNORECASE
    )

    # ۳) کاماهای سرگردان را پاک کن
    create_sql = re.sub(r",\s*,", ",", create_sql)
    create_sql = re.sub(r",(\s*\))", r"\1", create_sql)

    # ۴) جدول موقت
    tmp = "notifications__no_note"
    create_sql = re.sub(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[\"'\[]?notifications[\"'\]]?",
        'CREATE TABLE "%s"' % tmp,
        create_sql,
        count=1,
        flags=re.IGNORECASE,
    )

    if _DROP_COLUMN in [c.lower() for c in _new_columns(create_sql)]:
        raise RuntimeError("ستون note_id پس از بازنویسی DDL حذف نشد")

    connection.execute("DROP TABLE IF EXISTS [%s]" % tmp)
    connection.execute(create_sql)

    keep = [c for c in columns if c.lower() != _DROP_COLUMN]
    col_list = ", ".join('"%s"' % c for c in keep)
    connection.execute(
        'INSERT INTO "%s" (%s) SELECT %s FROM "notifications"'
        % (tmp, col_list, col_list)
    )
    connection.execute('DROP TABLE "notifications"')
    connection.execute('ALTER TABLE "%s" RENAME TO "notifications"' % tmp)
    return True


def _new_columns(create_sql):
    """استخراج نام ستون‌ها از یک دستور CREATE TABLE."""
    body = create_sql[create_sql.index("(") + 1:]
    names = []
    for line in body.splitlines():
        line = line.strip().rstrip(",")
        if not line or line.upper().startswith(("FOREIGN", "PRIMARY", "UNIQUE", "CHECK", "CONSTRAINT")):
            continue
        token = line.split()[0].strip('"[]\'')
        if token:
            names.append(token)
    return names


def drop_note_notifications(connection=None):
    """حذف ردیف‌ها و ستون اعلان‌های یادداشت.

    Returns:
        dict: `deleted` تعداد ردیف‌های حذف‌شده، `column_dropped` وضعیت ستون.
    """
    own = connection is None
    if own:
        connection = get_connection()

    result = {"ok": True, "deleted": 0, "column_dropped": False}
    try:
        if not _table_exists(connection, "notifications"):
            result["ok"] = False
            result["error"] = "جدول notifications وجود ندارد"
            return result

        # ۱) ردیف‌های یادداشت
        row = connection.execute(
            "SELECT COUNT(*) FROM notifications WHERE category = 'note'"
        ).fetchone()
        result["deleted"] = int(row[0] or 0)
        connection.execute("DELETE FROM notifications WHERE category = 'note'")

        # ۲) ستون note_id
        columns = _columns_of(connection, "notifications")
        if _DROP_COLUMN in [c.lower() for c in columns]:
            # ایندکس‌های وابسته را نگه می‌داریم و بعد بازسازی می‌کنیم
            indexes = connection.execute(
                "SELECT name, sql FROM sqlite_master "
                "WHERE type='index' AND tbl_name='notifications' AND sql IS NOT NULL"
            ).fetchall()

            connection.execute("PRAGMA foreign_keys = OFF")
            try:
                result["column_dropped"] = _rebuild_without_note_id(connection, columns)
                for _, sql in indexes:
                    connection.execute(sql)
            finally:
                connection.execute("PRAGMA foreign_keys = ON")

        connection.commit()
        logger.info(
            "%s ردیف یادداشت حذف شد، ستون note_id: %s",
            result["deleted"],
            "حذف شد" if result["column_dropped"] else "از قبل نبود",
        )
        return result

    except Exception as exc:  # noqa: BLE001
        connection.rollback()
        logger.exception("حذف اعلان‌های یادداشت ناموفق بود")
        return {"ok": False, "error": str(exc)}

    finally:
        if own:
            connection.close()


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = drop_note_notifications()
    if not result.get("ok"):
        print("❌ %s" % result.get("error"))
        return
    print("✅ %s ردیف اعلان یادداشت حذف شد" % result["deleted"])
    print(
        "✅ ستون note_id: %s"
        % ("حذف شد" if result["column_dropped"] else "از قبل وجود نداشت")
    )


if __name__ == "__main__":
    main()
