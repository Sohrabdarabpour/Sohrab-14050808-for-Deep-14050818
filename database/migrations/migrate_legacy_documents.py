"""مهاجرت یک‌باره اسناد تاریخی از جدول قدیمی documents به document_packages.

قواعد کلیدی:
  * هر ردیف قدیمی یک سند است؛ کد قدیمی `code_dfc` (مثل «1404-3389») در واقع
    کد پکیج کاری بود، پس به `legacy_package_code` و `work_package_code` منتقل
    می‌شود و برای هر سند یک `dfc_code` یکتا ساخته می‌شود.
  * ردیف‌های کاملاً تکراری (همه ستون‌های کسب‌وکار یکسان) فقط یک بار منتقل
    می‌شوند؛ شناسه قدیمی در `legacy_id` نگه داشته می‌شود.
  * اجرای مکرر بی‌خطر است: هر سند قدیمی که قبلاً با `legacy_id` منتقل شده
    دوباره درج نمی‌شود.

این ماژول فقط تا زمانی لازم است که جدول `documents` وجود داشته باشد.
"""

import logging
import re

from database.connection import get_connection

logger = logging.getLogger(__name__)

#: ستون‌های کسب‌وکار برای تشخیص ردیف‌های کاملاً تکراری.
_DEDUPE_COLUMNS = (
    "code_dfc", "subject", "date_letter", "date_received", "date_referral",
    "deadline", "contract_number", "contractor_letter_number", "project_name",
    "contractor", "area", "unit", "expert_name", "document_group", "sub_group",
    "doc_response_status", "final_letter_number", "final_delay", "colleague",
    "request_complete_docs", "complete_docs_by_contractor", "status_id",
    "area_id", "department_id", "user_id", "contractor_id", "project_id",
    "group_id", "subgroup_id", "sla_days", "response_due_date", "is_overdue",
    "overdue_days", "automation_number", "sender_name", "sender_ref_no",
    "sender_ref_date",
)

_DFC_RE = re.compile(r"^\s*(\d{4})\s*-\s*(\d+)\s*$")


def _table_exists(connection, name):
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _columns_of(connection, table):
    return {
        row["name"] if not isinstance(row, tuple) else row[1]
        for row in connection.execute("PRAGMA table_info(%s)" % table).fetchall()
    }


def _to_int(value):
    """تبدیل امن به عدد صحیح."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(float(text))
    except (TypeError, ValueError):
        return None


def _clean(value):
    """رشته‌های خالی را به NULL تبدیل می‌کند."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _split_legacy_code(code):
    """کد قدیمی را به (سال، شماره) می‌شکند؛ در صورت نامعتبر بودن None."""
    if not code:
        return None
    match = _DFC_RE.match(str(code))
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _status_to_stage(status_id):
    """وضعیت قدیمی را به مرحله چرخه عمر جدید نگاشت می‌کند."""
    mapping = {
        1: "closed",          # تکمیل
        2: "routed",          # در حال بررسی
        3: "routed",          # جهت اطلاع
        4: "routed",          # متوقف شده
        5: "cancelled",       # ابطال شده
    }
    return mapping.get(_to_int(status_id), "closed")


def migrate_legacy_documents(connection=None):
    """انتقال اسناد تاریخی به document_packages. تعداد درج‌شده را برمی‌گرداند."""
    own = connection is None
    if own:
        connection = get_connection()
    connection.row_factory = __import__("sqlite3").Row

    try:
        if not _table_exists(connection, "documents"):
            logger.debug("جدول documents وجود ندارد؛ مهاجرت لازم نیست")
            return 0

        new_columns = _columns_of(connection, "document_packages")
        old_columns = _columns_of(connection, "documents")

        # ── ۱) شناسه‌هایی که قبلاً منتقل شده‌اند ─────────────────────────
        already = {
            row[0]
            for row in connection.execute(
                "SELECT legacy_id FROM document_packages WHERE legacy_id IS NOT NULL"
            ).fetchall()
        }

        # ── ۲) حذف ردیف‌های کاملاً تکراری (اولین id حفظ می‌شود) ─────────
        dedupe_cols = [c for c in _DEDUPE_COLUMNS if c in old_columns]
        group_expr = ", ".join("[%s]" % c for c in dedupe_cols)
        keep_ids = [
            row[0]
            for row in connection.execute(
                "SELECT MIN(id) FROM documents GROUP BY %s" % group_expr
            ).fetchall()
        ]

        # ── ۳) شمارنده‌ی توالی برای ساخت dfc_code یکتا ──────────────────
        used_codes = {
            row[0]
            for row in connection.execute(
                "SELECT dfc_code FROM document_packages"
            ).fetchall()
        }
        seq_by_year = {}
        for code in used_codes:
            parts = _split_legacy_code(str(code).replace("DFC-", ""))
            if parts:
                year, seq = parts
                seq_by_year[year] = max(seq_by_year.get(year, 0), seq)

        base_work_package = "WP-LEGACY-%d"
        work_packages = {
            row[0]
            for row in connection.execute(
                "SELECT DISTINCT work_package_code FROM document_packages"
            ).fetchall()
        }

        rows = connection.execute("SELECT * FROM documents ORDER BY id").fetchall()
        insert_sql = None
        inserted = 0

        for row in rows:
            record = dict(row)
            legacy_id = record.get("id")
            if legacy_id in already:
                continue
            if legacy_id is not None and legacy_id not in keep_ids:
                continue

            legacy_code = _clean(record.get("code_dfc"))
            parsed = _split_legacy_code(legacy_code)

            # ── ساخت dfc_code یکتا ──────────────────────────────────────
            if parsed:
                year, _ = parsed
            else:
                year = _to_int(record.get("package_year")) or 1405

            seq = seq_by_year.get(year, 0) + 1
            dfc_code = "DFC-%d-%04d" % (year, seq)
            while dfc_code in used_codes:
                seq += 1
                dfc_code = "DFC-%d-%04d" % (year, seq)
            used_codes.add(dfc_code)
            seq_by_year[year] = seq

            # ── کد پکیج کاری ────────────────────────────────────────────
            # کد قدیمی در واقع کد پکیج کاری بود؛ همه اسناد یک پکیج قدیمی
            # باید همان کد پکیج کاری را در سیستم جدید داشته باشند.
            legacy_pkg = _clean(record.get("package_code"))
            if legacy_pkg and not legacy_pkg.startswith("DFC-"):
                work_package_code = legacy_pkg
            elif legacy_code:
                work_package_code = "WP-%s" % legacy_code
            else:
                work_package_code = base_work_package % legacy_id
            work_packages.add(work_package_code)

            subject = _clean(record.get("subject")) or "بدون موضوع"
            date_letter = _clean(record.get("date_letter"))
            date_referral = _clean(record.get("date_referral"))
            deadline = _clean(record.get("deadline"))
            status_id = _to_int(record.get("status_id"))

            payload = {
                "dfc_code": dfc_code,
                "work_package_code": work_package_code,
                "package_year": year,
                "dfc_sequence": seq,
                "subject": subject,
                "description": _clean(record.get("description")),
                "date_letter": date_letter,
                "date_received": _clean(record.get("date_received")),
                "sender_ref_no": _clean(record.get("sender_ref_no")),
                "sender_ref_date": _clean(record.get("sender_ref_date")),
                "contract_number": _clean(record.get("contract_number")),
                "sender_name": _clean(record.get("sender_name")),
                "sender_type": _clean(record.get("sender_type")) or "other",
                "source_type": _clean(record.get("source_type")) or "other",
                "direction": _clean(record.get("direction")) or "incoming",
                "contractor_id": _to_int(record.get("contractor_id")),
                "project_id": _to_int(record.get("project_id")),
                "automation_number": _clean(record.get("automation_number")),
                "group_id": _to_int(record.get("group_id")),
                "subgroup_id": _to_int(record.get("subgroup_id")),
                "priority": _clean(record.get("priority")) or "normal",
                "confidentiality": _clean(record.get("confidentiality")) or "internal",
                "stage": _status_to_stage(status_id),
                "current_expert_id": _to_int(record.get("user_id")),
                "sla_days": _to_int(record.get("sla_days")),
                "sla_source": _clean(record.get("sla_source")),
                "sla_start_date": _clean(record.get("sla_start_date")),
                "sla_effective_days": _to_int(record.get("sla_effective_days")),
                "response_due_date": _clean(record.get("response_due_date")) or deadline,
                "is_overdue": _to_int(record.get("is_overdue")) or 0,
                "overdue_days": _to_int(record.get("overdue_days")) or 0,
                "registered_by": _to_int(record.get("registered_by")),
                "registered_at": _clean(record.get("registered_at")),
                "closed_by": _to_int(record.get("closed_by")),
                "closed_at": _clean(record.get("closed_at")),
                "archived_by": _to_int(record.get("archived_by")),
                "archived_at": _clean(record.get("archived_at")),
                "archive_reason": _clean(record.get("archive_reason")),
                "reopen_count": _to_int(record.get("reopen_count")) or 0,
                # ستون‌های گزارش‌گیری
                "area_id": _to_int(record.get("area_id")),
                "department_id": _to_int(record.get("department_id")),
                "status_id": status_id,
                "date_referral": date_referral,
                "deadline": deadline,
                "contractor_letter_number": _clean(record.get("contractor_letter_number")),
                "final_letter_number": _clean(record.get("final_letter_number")),
                "final_delay": _clean(record.get("final_delay")),
                "request_complete_docs": _clean(record.get("request_complete_docs")),
                "complete_docs_by_contractor": _clean(record.get("complete_docs_by_contractor")),
                "colleague": _clean(record.get("colleague")),
                "responsible_party": _clean(record.get("Responsible_Party"))
                or _clean(record.get("responsible_party")),
                "response_status_text": _clean(record.get("doc_response_status")),
                "legacy_id": legacy_id,
                "legacy_package_code": legacy_code,
            }

            payload = {k: v for k, v in payload.items() if k in new_columns}
            cols = list(payload.keys())
            if insert_sql is None:
                insert_sql = "INSERT INTO document_packages (%s) VALUES (%s)" % (
                    ", ".join(cols),
                    ", ".join("?" for _ in cols),
                )
            connection.execute(insert_sql, [payload[c] for c in cols])
            inserted += 1

        connection.commit()
        logger.info("%d سند تاریخی به document_packages منتقل شد", inserted)
        return inserted
    finally:
        if own:
            connection.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = migrate_legacy_documents()
    print("OK - migrated rows: %d" % count)
