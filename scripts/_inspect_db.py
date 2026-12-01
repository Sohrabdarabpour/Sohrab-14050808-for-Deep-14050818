import sqlite3
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "instance/database.db"
c = sqlite3.connect(path)
c.row_factory = sqlite3.Row
rows = c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
print(f"{'TABLE':45s} {'ROWS':>8s}")
for r in rows:
    name = r[0]
    try:
        n = c.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    except Exception as e:
        n = f"ERR {e}"
    print(f"{name:45s} {n!s:>8s}")
