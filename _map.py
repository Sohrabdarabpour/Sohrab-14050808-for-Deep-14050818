"""نقشهٔ وابستگی جدول‌ها: کدام جدول در کد استفاده می‌شود و کدام مرده است."""
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP = {"__pycache__", ".git", "instance", "node_modules", ".venv", "venv", "_archive"}

TABLES = [
    "areas", "assistant_feedback", "assistant_logs", "calendar_holiday_events",
    "calendar_holidays", "contract_types", "contractors", "departments",
    "document_alarms", "document_assignments", "document_attachments",
    "document_completion_items", "document_completion_requests",
    "document_counters", "document_events", "document_groups",
    "document_notes", "document_references", "document_statuses",
    "document_subgroups", "document_watchers", "documents", "group_subgroups",
    "note_events", "notifications", "project_members", "project_roles",
    "projects", "roles", "subgroup_departments", "user_roles", "users",
    "workflow_steps",
]

files = []
for base, dirs, names in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for n in names:
        if n.endswith((".py", ".html", ".js")):
            files.append(os.path.join(base, n))

contents = {}
for f in files:
    try:
        with open(f, encoding="utf-8", errors="ignore") as fh:
            contents[f] = fh.read()
    except OSError:
        pass

print("فایل‌های اسکن‌شده:", len(contents))
print()
print("%-34s %-6s %s" % ("جدول", "ارجاع", "نمونه فایل‌ها"))
print("-" * 100)

dead = []
for t in TABLES:
    pat = re.compile(r"\b" + re.escape(t) + r"\b")
    hits = []
    for f, txt in contents.items():
        c = len(pat.findall(txt))
        if c:
            hits.append((c, os.path.relpath(f, ROOT)))
    hits.sort(reverse=True)
    total = sum(c for c, _ in hits)
    if not hits:
        dead.append(t)
    sample = ", ".join(h[1] for h in hits[:3])
    print("%-34s %-6d %s" % (t, total, sample[:70]))

print()
print("═" * 100)
print("جدول‌های بدون هیچ ارجاع در کد:", dead if dead else "ندارد")
