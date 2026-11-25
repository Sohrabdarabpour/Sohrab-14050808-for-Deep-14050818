"""فهرست جدول‌ها و ویوهای دیتابیس."""
from database.connection import get_connection

c = get_connection()
try:
    rows = c.execute(
        "SELECT type, name FROM sqlite_master "
        "WHERE type IN ('table', 'view') ORDER BY type, name"
    ).fetchall()
    for t, n in rows:
        cnt = ""
        if t == "table":
            try:
                cnt = " rows=%d" % c.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0]
            except Exception as exc:  # noqa: BLE001
                cnt = " (خطا: %s)" % exc
        print("%-6s %-34s%s" % (t, n, cnt))
finally:
    c.close()
