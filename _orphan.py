"""جدول‌های یتیم + فایل‌های قالبی بی‌استفاده."""
import os
import re

from database.connection import get_connection

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP = {"__pycache__", ".git", "instance", "node_modules", "_archive"}

# ── جدول‌های دیتابیس ──
conn = get_connection()
try:
    db_tables = {
        r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }
    counts = {}
    for t in db_tables:
        counts[t] = conn.execute('SELECT COUNT(*) FROM "%s"' % t).fetchone()[0]
    fks = conn.execute("SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall()
finally:
    conn.close()

mods = {
    n[:-3] for n in os.listdir(os.path.join(ROOT, "database", "tables"))
    if n.endswith(".py") and n != "__init__.py"
}

print("═" * 84)
print("۱) جدول‌های موجود در دیتابیس که ماژول تعریف ندارند (یتیم)")
print("═" * 84)
orphan = sorted(db_tables - mods)
for t in orphan:
    print("  %-38s rows=%-5d" % (t, counts[t]))
if not orphan:
    print("  ندارد")

print()
print("═" * 84)
print("۲) ماژول‌هایی که جدولشان در دیتابیس نیست")
print("═" * 84)
missing = sorted(mods - db_tables)
print("  ", missing if missing else "ندارد")

# آیا جدول یتیم در CREATE_SQL ماژول دیگری ساخته می‌شود؟
print()
print("═" * 84)
print("۳) منشأ جدول‌های یتیم در CREATE_SQL ها")
print("═" * 84)
for t in orphan:
    found = []
    for base, dirs, names in os.walk(os.path.join(ROOT, "database")):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for n in names:
            if not n.endswith(".py"):
                continue
            p = os.path.join(base, n)
            txt = open(p, encoding="utf-8", errors="ignore").read()
            if re.search(r"CREATE TABLE (IF NOT EXISTS )?" + re.escape(t) + r"\b", txt):
                found.append(os.path.relpath(p, ROOT).replace("\\", "/"))
    print("  %-38s %s" % (t, found or "◄ هیچ تعریفی در کد نیست"))

# ── قالب‌های بی‌استفاده ──
print()
print("═" * 84)
print("۴) قالب‌های پوشه documents و search")
print("═" * 84)
tpl_dir = os.path.join(ROOT, "templates")
all_py = []
for base, dirs, names in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for n in names:
        if n.endswith((".py", ".html")):
            all_py.append(os.path.join(base, n))
corpus = ""
for p in all_py:
    corpus += open(p, encoding="utf-8", errors="ignore").read()

for folder in ("documents", "search", "inbox"):
    d = os.path.join(tpl_dir, folder)
    if not os.path.isdir(d):
        print("  %-12s (پوشه نیست)" % folder)
        continue
    for n in sorted(os.listdir(d)):
        if not n.endswith(".html"):
            continue
        rel = "%s/%s" % (folder, n)
        used = len(re.findall(re.escape(rel), corpus))
        print("  %-34s ارجاع=%-3d %s" % (rel, used, "" if used else "◄ بی‌استفاده"))
