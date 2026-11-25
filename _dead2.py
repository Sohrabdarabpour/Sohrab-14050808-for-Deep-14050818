"""تحلیل دقیق لایهٔ دیتابیس قدیمی اسناد — با تفکیک import واقعی."""
import ast
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP = {"__pycache__", ".git", "instance", "node_modules", "_archive"}

py = []
for base, dirs, names in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for n in names:
        if n.endswith(".py") and not n.startswith("_"):
            py.append(os.path.join(base, n))

def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")

# ── ۱) چه کسی repository اسناد را import می‌کند؟ ──
print("═" * 88)
print("۱) database/repositories/documents.py — واردکننده‌ها")
print("═" * 88)
targets = {
    "database.repositories.documents": [],
    "repositories.documents": [],
}
for f in py:
    if rel(f) == "database/repositories/documents.py":
        continue
    txt = open(f, encoding="utf-8", errors="ignore").read()
    for key in targets:
        if ("from " + key) in txt or ("import " + key) in txt:
            targets[key].append(rel(f))
for k, v in targets.items():
    print("  %-36s %d %s" % (k, len(v), v))

# ── ۲) توابع database/documents.py: فراخوانی واقعی (نه هم‌نام) ──
print()
print("═" * 88)
print("۲) توابع database/documents.py — فراخوانی از طریق import همین ماژول")
print("═" * 88)
MOD = "database/documents.py"
src = open(os.path.join(ROOT, MOD), encoding="utf-8", errors="ignore").read()
tree = ast.parse(src)
funcs = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
print("  توابع:", len(funcs))

# ببینیم چه فایل‌هایی از database.documents چیزی import می‌کنند
importers = {}
for f in py:
    if rel(f) == MOD:
        continue
    txt = open(f, encoding="utf-8", errors="ignore").read()
    try:
        t = ast.parse(txt)
    except SyntaxError:
        continue
    for node in ast.walk(t):
        if isinstance(node, ast.ImportFrom) and node.module in (
            "database.documents", "documents"
        ) and node.level == 0:
            for a in node.names:
                importers.setdefault(a.name, []).append(rel(f))

for fn in funcs:
    who = importers.get(fn, [])
    mark = "◄ مرده" if not who else "زنده"
    print("  %-26s %-6s %s" % (fn, mark, who[:3]))

print()
print("  کل نام‌های import‌شده از database.documents:",
      {k: v for k, v in importers.items()})

# ── ۳) database/reports.py ──
print()
print("═" * 88)
print("۳) توابع database/reports.py — واردکننده‌ها")
print("═" * 88)
MOD2 = "database/reports.py"
src2 = open(os.path.join(ROOT, MOD2), encoding="utf-8", errors="ignore").read()
tree2 = ast.parse(src2)
funcs2 = [n.name for n in tree2.body if isinstance(n, ast.FunctionDef)]
imp2 = {}
for f in py:
    if rel(f) == MOD2:
        continue
    txt = open(f, encoding="utf-8", errors="ignore").read()
    try:
        t = ast.parse(txt)
    except SyntaxError:
        continue
    for node in ast.walk(t):
        if isinstance(node, ast.ImportFrom) and node.module in ("database.reports", "reports") and node.level == 0:
            for a in node.names:
                imp2.setdefault(a.name, []).append(rel(f))
for fn in funcs2:
    who = imp2.get(fn, [])
    print("  %-26s %-6s %s" % (fn, "◄ مرده" if not who else "زنده", who[:3]))
