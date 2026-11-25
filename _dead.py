"""تشخیص کد و جدول مرده — با حذف ارجاع‌های خودارجاع."""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP = {"__pycache__", ".git", "instance", "node_modules", "_archive"}

files = []
for base, dirs, names in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for n in names:
        if n.endswith((".py", ".html", ".js")):
            p = os.path.join(base, n)
            if os.path.basename(p).startswith("_"):
                continue
            files.append(p)

contents = {}
for f in files:
    try:
        with open(f, encoding="utf-8", errors="ignore") as fh:
            contents[f] = fh.read()
    except OSError:
        pass

def refs(word, exclude_self=None):
    pat = re.compile(r"\b" + re.escape(word) + r"\b")
    out = []
    for f, txt in contents.items():
        rel = os.path.relpath(f, ROOT).replace("\\", "/")
        if exclude_self and (rel == exclude_self or rel.startswith(exclude_self)):
            continue
        n = len(pat.findall(txt))
        if n:
            out.append((rel, n))
    return out

print("═" * 90)
print("۱) ماژول‌های جدول: آیا تابعشان جایی صدا زده می‌شود؟")
print("═" * 90)

# توابع کلیدی هر ماژول جدول
for name in ("document_watchers", "document_alarms", "document_counters"):
    mod = "database/tables/%s.py" % name
    p = os.path.join(ROOT, mod)
    exists = os.path.exists(p)
    r = refs(name, exclude_self=mod)
    # حذف ارجاع در __init__ فهرست‌ها
    real = [(f, n) for f, n in r if not f.endswith("tables/__init__.py")]
    print("%-22s ماژول=%-5s ارجاع خارجی=%d %s"
          % (name, exists, len(real), [f for f, _ in real][:4]))

print()
print("═" * 90)
print("۲) ماژول‌های لایهٔ قدیمی دیتابیس — آیا import می‌شوند؟")
print("═" * 90)

for modname, imp in (
    ("database.documents", "database.documents"),
    ("database.reports", "database.reports"),
    ("database.repositories.documents", "repositories.documents"),
):
    pat = re.compile(r"(from|import)\s+" + re.escape(imp))
    hits = []
    for f, txt in contents.items():
        rel = os.path.relpath(f, ROOT).replace("\\", "/")
        if rel in ("database/__init__.py", "database/y" + "documents.py"):
            continue
        if pat.search(txt):
            hits.append(rel)
    print("%-34s import=%d %s" % (modname, len(hits), hits[:5]))

print()
print("═" * 90)
print("۳) توابع داخل database/documents.py و database/reports.py")
print("═" * 90)
for rel in ("database/documents.py", "database/reports.py"):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        print(rel, "— وجود ندارد")
        continue
    txt = open(p, encoding="utf-8", errors="ignore").read()
    fns = re.findall(r"^def\s+(\w+)", txt, re.M)
    print(rel)
    for fn in fns:
        r = refs(fn, exclude_self=rel)
        print("   %-28s ارجاع خارجی=%d %s" % (fn, len(r), [f for f, _ in r][:3]))
