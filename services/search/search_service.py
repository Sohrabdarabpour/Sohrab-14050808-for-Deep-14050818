# Sohrab/services/search/search_service.py
"""سرویس جستجوی پیشرفته روی جدول پکیج‌های سند.

★ نکته مهم:
    تمام جستجوها روی `document_packages` انجام می‌شود (نه جدول قدیمی documents).

★ تاریخ‌ها:
    تاریخ‌های دیتابیس میلادی ذخیره می‌شوند (مثل "2024/08/15")
    ورودی کاربر جلالی است (مثل "1403/05/25")
    قبل از مقایسه در SQL با DateHelper.convert_to_gregorian() تبدیل می‌شوند.

★ دو نوع جستجو:
    1) query            → جستجو در همه ستون‌ها (OR بین ستون‌ها)
    2) subject_keywords → فقط ستون subject (AND یا OR بین کلیدواژه‌ها)
"""

from datetime import datetime

from database.connection import get_connection
from helpers.date_helper import DateHelper


# ================================================================
# ستون‌های قابل جستجو (فیلدهای پکیج + JOIN ها)
# ================================================================
SEARCHABLE_COLUMNS = {
    # ---- فیلدهای مستقیم document_packages ----
    "d.dfc_code": "کد DFC",
    "d.legacy_package_code": "کد پکیج قدیمی",
    "d.work_package_code": "کد پکیج کار",
    "d.work_package_subject": "موضوع پکیج کار",
    "d.subject": "موضوع",
    "d.description": "توضیحات",
    "d.date_letter": "تاریخ نامه",
    "d.automation_number": "شماره اتوماسیون",
    "d.contractor_letter_number": "شماره نامه پیمانکار",
    "d.contract_number": "شماره قرارداد",
    "d.sender_name": "فرستنده",
    "d.sender_ref_no": "شماره نامه فرستنده",
    "d.date_received": "تاریخ دریافت",
    "d.date_referral": "تاریخ ارجاع",
    "d.deadline": "مهلت پاسخ",
    "d.request_complete_docs": "درخواست تکمیل مدارک",
    "d.complete_docs_by_contractor": "تکمیل مدارک توسط پیمانکار",
    "d.final_letter_number": "شماره نامه نهایی",
    "d.response_letter_number": "شماره نامه پاسخ",
    "d.final_delay": "تاخیر نهایی",
    "d.colleague": "همکار",
    "d.responsible_party": "مسئول پاسخ",
    "d.reference_no": "شماره ارجاع",
    "d.final_result_notes": "توضیح نتیجه نهایی",
    "d.notes": "یادداشت",
    "d.tags": "برچسب‌ها",

    # ---- JOIN: users (کارشناس جاری) ----
    "u.full_name": "نام کاربر",
    "u.username": "نام کاربری",
    "u.position": "سمت کاربر",
    "u.email": "ایمیل کاربر",
    "u.phone": "تلفن کاربر",

    # ---- JOIN: document_statuses ----
    "s.title": "وضعیت سند",
    "s.code": "کد وضعیت",

    # ---- JOIN: areas ----
    "a.title": "ناحیه",

    # ---- JOIN: departments ----
    "dep.title": "دپارتمان",

    # ---- JOIN: document_groups ----
    "g.title": "گروه مدرک",
    "g.code": "کد گروه",

    # ---- JOIN: document_subgroups ----
    "sg.title": "زیرگروه مدرک",
    "sg.code": "کد زیرگروه",

    # ---- JOIN: contractors ----
    "c.name": "نام پیمانکار",
    "c.code": "کد پیمانکار",
    "c.manager_name": "مدیر پیمانکار",
    "c.phone": "تلفن پیمانکار",
    "c.mobile": "موبایل پیمانکار",
    "c.national_id": "شناسه ملی پیمانکار",

    # ---- JOIN: projects ----
    "p.name": "نام پروژه",
    "p.code": "کد پروژه",
    "p.project_number": "شماره پروژه",
    "p.contract_number": "شماره قرارداد پروژه",
    "p.location": "موقعیت پروژه",
}


# ستون‌های مجاز برای مرتب‌سازی
SORTABLE_COLUMNS = {
    "id": "d.id",
    "code_dfc": "d.legacy_package_code",
    "dfc_code": "d.dfc_code",
    "subject": "d.subject",
    "date_letter": "d.date_letter",
    "date_received": "d.date_received",
    "deadline": "d.deadline",
    "status": "s.title",
    "contractor": "c.name",
    "project": "p.name",
    "department": "dep.title",
    "created_at": "d.id",
}


# ستون‌های مجاز تاریخ
ALLOWED_DATE_COLUMNS = {
    "date_letter",
    "date_received",
    "date_referral",
    "deadline",
}


# ================================================================
# JOIN مشترک
# ================================================================
def _build_joins():
    """JOIN مشترک برای همه کوئری‌ها"""
    return """
        FROM document_packages d
        LEFT JOIN users u               ON u.id = d.current_expert_id
        LEFT JOIN document_statuses s   ON s.id = d.status_id
        LEFT JOIN areas a               ON a.id = d.area_id
        LEFT JOIN departments dep       ON dep.id = d.department_id
        LEFT JOIN document_groups g     ON g.id = d.group_id
        LEFT JOIN document_subgroups sg ON sg.id = d.subgroup_id
        LEFT JOIN contractors c         ON c.id = d.contractor_id
        LEFT JOIN projects p            ON p.id = d.project_id
    """


# ================================================================
# Helper — تبدیل امن sqlite3.Row به dict
# ================================================================
def _row_to_dict(row):
    """تبدیل sqlite3.Row به dict به صورت امن."""
    if row is None:
        return None
    try:
        return dict(row)
    except (TypeError, ValueError):
        return None


def _rows_to_dicts(rows):
    """تبدیل لیست sqlite3.Row به لیست dict"""
    if not rows:
        return []
    result = []
    for r in rows:
        d = _row_to_dict(r)
        if d:
            result.append(d)
    return result


# ================================================================
# Helper — نرمال‌سازی کلیدواژه‌های موضوع (جداکننده: +)
# ================================================================
def _normalize_subject_keywords(subject_keywords):
    """ورودی می‌تواند None، رشته با + یا لیست باشد. خروجی: لیست تمیز."""
    if not subject_keywords:
        return []

    if isinstance(subject_keywords, str):
        raw = subject_keywords.split("+")
    elif isinstance(subject_keywords, (list, tuple, set)):
        raw = subject_keywords
    else:
        raw = [str(subject_keywords)]

    return [str(k).strip() for k in raw if str(k).strip()]


# ================================================================
# جستجوی پیشرفته
# ================================================================
def search_documents(
    query=None,
    subject_keywords=None,
    keywords_mode="OR",
    status_code=None,
    department_id=None,
    area_id=None,
    group_id=None,
    subgroup_id=None,
    contractor_id=None,
    project_id=None,
    user_id=None,
    date_from=None,
    date_to=None,
    date_column="date_letter",
    page=1,
    per_page=20,
    sort_by="id",
    sort_dir="DESC",
):
    """جستجوی پیشرفته در پکیج‌های سند با فیلترهای چندگانه.

    Returns:
        dict با کلیدهای: records, total, page, per_page, pages, has_more, query
    """
    connection = get_connection()
    try:
        where_clauses = ["1=1"]
        params = []

        # ---- جستجوی متنی در همه ستون‌ها (OR بین ستون‌ها) ----
        if query and str(query).strip():
            search_term = f"%{str(query).strip()}%"
            search_parts = []
            for col in SEARCHABLE_COLUMNS.keys():
                search_parts.append(f"IFNULL({col}, '') LIKE ?")
                params.append(search_term)
            where_clauses.append("(" + " OR ".join(search_parts) + ")")

        # ---- فیلتر کلیدواژه‌های موضوع ----
        keywords = _normalize_subject_keywords(subject_keywords)

        if keywords:
            mode = "AND" if str(keywords_mode).upper() == "AND" else "OR"

            if mode == "AND":
                for kw in keywords:
                    where_clauses.append("IFNULL(d.subject, '') LIKE ?")
                    params.append(f"%{kw}%")
            else:
                keyword_parts = []
                for kw in keywords:
                    keyword_parts.append("IFNULL(d.subject, '') LIKE ?")
                    params.append(f"%{kw}%")
                where_clauses.append("(" + " OR ".join(keyword_parts) + ")")

        # ---- فیلترهای دقیق ----
        if status_code:
            where_clauses.append("s.code = ?")
            params.append(status_code)
        if department_id:
            where_clauses.append("d.department_id = ?")
            params.append(department_id)
        if area_id:
            where_clauses.append("d.area_id = ?")
            params.append(area_id)
        if group_id:
            where_clauses.append("d.group_id = ?")
            params.append(group_id)
        if subgroup_id:
            where_clauses.append("d.subgroup_id = ?")
            params.append(subgroup_id)
        if contractor_id:
            where_clauses.append("d.contractor_id = ?")
            params.append(contractor_id)
        if project_id:
            where_clauses.append("d.project_id = ?")
            params.append(project_id)
        if user_id:
            where_clauses.append("d.current_expert_id = ?")
            params.append(user_id)

        # ---- فیلتر تاریخ (جلالی → میلادی) ----
        if date_column not in ALLOWED_DATE_COLUMNS:
            date_column = "date_letter"

        if date_from and str(date_from).strip():
            greg_from = DateHelper.convert_to_gregorian(date_from)
            if greg_from:
                where_clauses.append(f"d.{date_column} >= ?")
                params.append(greg_from)

        if date_to and str(date_to).strip():
            greg_to = DateHelper.convert_to_gregorian(date_to)
            if greg_to:
                where_clauses.append(f"d.{date_column} <= ?")
                params.append(greg_to)

        where_sql = " AND ".join(where_clauses)
        joins_sql = _build_joins()

        # ---- شمارش کل ----
        count_sql = f"""
            SELECT COUNT(DISTINCT d.id) AS total
            {joins_sql}
            WHERE {where_sql}
        """
        total_row = connection.execute(count_sql, params).fetchone()
        total = 0
        if total_row:
            total_dict = _row_to_dict(total_row) or {}
            total = int(total_dict.get("total") or 0)

        # ---- مرتب‌سازی ----
        sort_column = SORTABLE_COLUMNS.get(sort_by, "d.id")
        sort_direction = "DESC" if str(sort_dir).upper() == "DESC" else "ASC"

        # ---- صفحه‌بندی (حداکثر ۱۰۰۰۰ برای خروجی اکسل) ----
        page = max(1, int(page))
        per_page = max(1, min(int(per_page), 10000))
        offset = (page - 1) * per_page

        data_sql = f"""
            SELECT
                d.*,
                s.title     AS status_title,
                s.code      AS status_code,
                s.color     AS status_color,
                s.title     AS doc_response_status,
                u.full_name AS user_full_name,
                u.username  AS user_username,
                a.title     AS area_title,
                dep.title   AS department_title,
                g.title     AS group_title,
                g.color     AS group_color,
                sg.title    AS subgroup_title,
                sg.color    AS subgroup_color,
                c.name      AS contractor_name,
                c.code      AS contractor_code,
                p.name      AS project_title,
                p.code      AS project_code
            {joins_sql}
            WHERE {where_sql}
            ORDER BY {sort_column} {sort_direction}
            LIMIT ? OFFSET ?
        """
        data_params = params + [per_page, offset]
        rows = connection.execute(data_sql, data_params).fetchall()

        records = _rows_to_dicts(rows)

        # ---- تاریخ‌های جلالی + days_left برای هر رکورد ----
        for rec in records:
            # ★ سازگاری با قالب‌های قدیمی: کد DFC
            if not rec.get("code_dfc"):
                rec["code_dfc"] = rec.get("legacy_package_code") or rec.get("dfc_code") or ""

            rec["deadline_jalali"] = DateHelper.format_jalali(rec.get("deadline"))
            rec["date_letter_jalali"] = DateHelper.format_jalali(rec.get("date_letter"))
            rec["date_received_jalali"] = DateHelper.format_jalali(rec.get("date_received"))
            rec["date_referral_jalali"] = DateHelper.format_jalali(rec.get("date_referral"))
            rec["response_announce_date_jalali"] = DateHelper.format_jalali(
                rec.get("response_letter_date")
            )
            rec["final_send_date_jalali"] = DateHelper.format_jalali(
                rec.get("date_sent_response")
            )
            rec["days_left"] = _calc_days_left(rec.get("deadline"))

        # ---- تعداد صفحات ----
        pages = (total + per_page - 1) // per_page if per_page > 0 else 0

        return {
            "records": records,
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": pages,
            "has_more": (page * per_page) < total,
            "query": query or "",
        }

    finally:
        connection.close()


# ================================================================
# محاسبه روزهای باقی‌مانده تا مهلت
# ================================================================
def _calc_days_left(deadline_str):
    """محاسبه روزهای باقی‌مانده تا مهلت (منفی = گذشته از مهلت)"""
    if not deadline_str or str(deadline_str).strip() == "":
        return None

    try:
        from datetime import date as date_type

        today = datetime.now().date()
        value = str(deadline_str).strip()
        value = DateHelper.normalize_digits(value).replace("-", "/")

        parts = value.split("/")
        if len(parts) != 3:
            return None

        try:
            year = int(parts[0])
            month = int(parts[1])
            day = int(parts[2].split(" ")[0])
        except (ValueError, TypeError):
            return None

        if year >= 1700:
            deadline_date = date_type(year, month, day)
        else:
            import jdatetime
            gregorian = jdatetime.date(year, month, day).togregorian()
            deadline_date = gregorian

        return (deadline_date - today).days

    except Exception:
        return None


# ================================================================
# پیشنهادات جستجو (Autocomplete)
# ================================================================
def get_search_suggestions(query, limit=10):
    """پیشنهادات جستجو بر اساس موضوع، کد DFC و نام پیمانکار."""
    if not query or len(str(query).strip()) < 2:
        return {"subjects": [], "codes": [], "contractors": []}

    connection = get_connection()
    try:
        term = f"%{str(query).strip()}%"

        subject_rows = connection.execute("""
            SELECT DISTINCT subject AS value
            FROM document_packages
            WHERE subject IS NOT NULL
              AND TRIM(subject) != ''
              AND subject LIKE ?
            ORDER BY subject ASC
            LIMIT ?
        """, (term, limit)).fetchall()
        subjects = _rows_to_dicts(subject_rows)

        code_rows = connection.execute("""
            SELECT DISTINCT legacy_package_code AS value
            FROM document_packages
            WHERE legacy_package_code IS NOT NULL
              AND TRIM(legacy_package_code) != ''
              AND legacy_package_code LIKE ?
            ORDER BY legacy_package_code ASC
            LIMIT ?
        """, (term, limit)).fetchall()
        codes = _rows_to_dicts(code_rows)

        contractor_rows = connection.execute("""
            SELECT DISTINCT name AS value
            FROM contractors
            WHERE name IS NOT NULL
              AND TRIM(name) != ''
              AND is_active = 1
              AND name LIKE ?
            ORDER BY name ASC
            LIMIT ?
        """, (term, limit)).fetchall()
        contractors = _rows_to_dicts(contractor_rows)

        return {
            "subjects": subjects,
            "codes": codes,
            "contractors": contractors,
        }

    except Exception:
        import traceback
        traceback.print_exc()
        return {"subjects": [], "codes": [], "contractors": []}
    finally:
        connection.close()


__all__ = [
    "SEARCHABLE_COLUMNS",
    "SORTABLE_COLUMNS",
    "ALLOWED_DATE_COLUMNS",
    "search_documents",
    "get_search_suggestions",
]
