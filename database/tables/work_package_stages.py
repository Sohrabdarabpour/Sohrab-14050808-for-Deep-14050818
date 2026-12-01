"""مراحل چرخه‌ی عمر سند — تعریف‌شده در پایگاه داده (قابل افزودن/ویرایش/حذف).

پیش از این، مراحل به‌صورت ثابت در ``services/work_package/wp_service.py``
تعریف شده بودند و کاربر نمی‌توانست مرحله‌ی جدید اضافه کند. اکنون این جدول
منبع واحد حقیقت است و صفحه‌ی «مدیریت مراحل» آن را مدیریت می‌کند.

ستون‌های مهم:
    * ``code``       — شناسه‌ی لاتین پایدار که در ``document_packages.stage``
                       ذخیره می‌شود؛ پس از ایجاد قابل تغییر نیست.
    * ``label``      — عنوان فارسی نمایشی (قابل ویرایش).
    * ``badge``      — رنگ نشان: primary/success/warning/danger/info/dark/secondary.
    * ``icon``       — آیکون FontAwesome.
    * ``is_open``    — آیا مرحله «در جریان» است (۱) یا «پایانی» (۰).
    * ``sort_order`` — ترتیب نمایش در نوار مراحل و فهرست‌ها.
    * ``sla_days``   — مهلت پیش‌فرض این مرحله به روز کاری (اختیاری).
    * ``is_active``  — حذف نرم؛ مرحله‌های استفاده‌شده هرگز فیزیکی حذف نمی‌شوند.
"""

TABLE_NAME = "work_package_stages"

CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS work_package_stages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL UNIQUE,
            label TEXT NOT NULL,
            description TEXT,
            badge TEXT NOT NULL DEFAULT 'secondary',
            icon TEXT NOT NULL DEFAULT 'fa-circle',
            is_open INTEGER NOT NULL DEFAULT 1,
            sort_order INTEGER NOT NULL DEFAULT 0,
            sla_days INTEGER,
            is_active INTEGER NOT NULL DEFAULT 1,
            is_system INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """

INDEX_SQL = [
    """CREATE INDEX IF NOT EXISTS idx_wps_active_sort
       ON work_package_stages(is_active, sort_order)""",
    """CREATE INDEX IF NOT EXISTS idx_wps_code
       ON work_package_stages(code)""",
]


# ============================================================
# ★ انتقال‌های مجاز بین مراحل
#
# گراف انتقال در پایگاه داده نگهداری می‌شود تا کاربر بتواند آن را از
# صفحه‌ی مدیریت مراحل ویرایش کند. ردیف ``to_code='*'`` یعنی «از این مرحله
# به هر مرحله‌ی فعال دیگری می‌توان رفت» (برای مراحل انعطاف‌پذیر).
# ============================================================
TRANSITIONS_TABLE_NAME = "work_package_stage_transitions"

TRANSITIONS_CREATE_SQL = """
        CREATE TABLE IF NOT EXISTS work_package_stage_transitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_code TEXT NOT NULL,
            to_code TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (from_code, to_code)
        )
    """

TRANSITIONS_INDEX_SQL = [
    """CREATE INDEX IF NOT EXISTS idx_wpst_from
       ON work_package_stage_transitions(from_code)""",
]


# ============================================================
# ★ سید اولیه — ۱۳ مرحله‌ی چرخه‌ی عمر سند
# (code, label, description, badge, icon, is_open, sort, sla_days)
# ============================================================
SEED_STAGES = (
    (
        "registered",
        "ثبت اولیه",
        "سند در سیستم ثبت شده و کد DFC گرفته است.",
        "secondary", "fa-file-circle-plus", 1, 10, None,
    ),
    (
        "sent_to_management",
        "ارسال به مدیریت",
        "سند برای اعلام نظر مدیریت ارسال شده است.",
        "info", "fa-paper-plane", 1, 20, 3,
    ),
    (
        "returned_from_management",
        "بازگشت از مدیریت",
        "نظر مدیریت ثبت شده و سند آماده‌ی ارجاع است.",
        "warning", "fa-reply-all", 1, 30, None,
    ),
    (
        "routed",
        "ارجاع‌شده",
        "سند به کارشناس یا واحد مسئول ارجاع شده است.",
        "primary", "fa-share-nodes", 1, 40, None,
    ),
    (
        "in_progress",
        "در حال بررسی",
        "کارشناس در حال بررسی و تهیه‌ی پاسخ است.",
        "primary", "fa-spinner", 1, 50, None,
    ),
    (
        "awaiting_contractor",
        "در انتظار پیمانکار",
        "سند منتظر اقدام یا پاسخ پیمانکار است.",
        "warning", "fa-hourglass-half", 1, 60, None,
    ),
    (
        "in_design_unit",
        "در دست واحد طراحی",
        "سند برای اعلام نظر یا تهیه‌ی نقشه به واحد طراحی ارسال شده است.",
        "info", "fa-compass-drafting", 1, 70, None,
    ),
    (
        "awaiting_employer",
        "در دست اقدام کارفرما",
        "سند در اختیار کارفرماست و منتظر اقدام یا مصوبه‌ی او هستیم.",
        "warning", "fa-briefcase", 1, 80, None,
    ),
    (
        "under_review",
        "در حال بازبینی",
        "پاسخ تهیه‌شده در حال بازبینی سرپرست یا مدیریت است.",
        "info", "fa-magnifying-glass-chart", 1, 90, None,
    ),
    (
        "approved",
        "تأییدشده",
        "پاسخ تأیید نهایی شده و آماده‌ی ارسال است.",
        "success", "fa-circle-check", 1, 100, None,
    ),
    (
        "closed",
        "بسته‌شده",
        "موضوع خاتمه یافته و پاسخ نهایی ثبت شده است.",
        "dark", "fa-lock", 0, 110, None,
    ),
    (
        "archived",
        "بایگانی",
        "سند با تمام سوابق به بایگانی منتقل شده است.",
        "dark", "fa-box-archive", 0, 120, None,
    ),
    (
        "cancelled",
        "لغوشده",
        "موضوع بدون پاسخ خاتمه یافته است.",
        "danger", "fa-ban", 0, 130, None,
    ),
)


# ============================================================
# ★ سید اولیه — گراف انتقال‌ها
# ============================================================
SEED_TRANSITIONS = (
    ("registered", "sent_to_management"),
    ("registered", "cancelled"),
    ("sent_to_management", "returned_from_management"),
    ("sent_to_management", "cancelled"),
    ("sent_to_management", "archived"),
    ("returned_from_management", "routed"),
    ("returned_from_management", "cancelled"),
    ("routed", "in_progress"),
    ("routed", "cancelled"),
    ("in_progress", "awaiting_contractor"),
    ("in_progress", "in_design_unit"),
    ("in_progress", "awaiting_employer"),
    ("in_progress", "under_review"),
    ("in_progress", "cancelled"),
    ("awaiting_contractor", "in_progress"),
    ("awaiting_contractor", "cancelled"),
    ("in_design_unit", "in_progress"),
    ("in_design_unit", "awaiting_employer"),
    ("in_design_unit", "cancelled"),
    ("awaiting_employer", "in_progress"),
    ("awaiting_employer", "in_design_unit"),
    ("awaiting_employer", "under_review"),
    ("awaiting_employer", "cancelled"),
    ("under_review", "approved"),
    ("under_review", "in_progress"),
    ("approved", "closed"),
    ("approved", "in_progress"),
    ("closed", "archived"),
    ("cancelled", "archived"),
)


def _seed(cursor):
    """درج مراحل و انتقال‌های اولیه فقط در صورت خالی بودن جدول."""
    cursor.execute(f"SELECT COUNT(*) AS c FROM {TABLE_NAME}")
    row = cursor.fetchone()
    count = row["c"] if row is not None else 0
    if not count:
        cursor.executemany(
            f"""INSERT INTO {TABLE_NAME}
                (code, label, description, badge, icon, is_open,
                 sort_order, sla_days, is_active, is_system)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1)""",
            SEED_STAGES,
        )

    cursor.execute(f"SELECT COUNT(*) AS c FROM {TRANSITIONS_TABLE_NAME}")
    row = cursor.fetchone()
    count = row["c"] if row is not None else 0
    if not count:
        cursor.executemany(
            f"""INSERT INTO {TRANSITIONS_TABLE_NAME} (from_code, to_code)
                VALUES (?, ?)""",
            SEED_TRANSITIONS,
        )


def create(cursor):
    cursor.execute(CREATE_SQL)
    for statement in INDEX_SQL:
        cursor.execute(statement)

    cursor.execute(TRANSITIONS_CREATE_SQL)
    for statement in TRANSITIONS_INDEX_SQL:
        cursor.execute(statement)

    _seed(cursor)
