"""سرویس «تشخیص موضوع» — ورود سند و اتصال آن به پرونده‌ی موجود.

سناریوی واقعی سازمان:

    نامه‌ای با پست/اسکن به دست کارشناس می‌رسد، ولی نمی‌داند این نامه به
    کدام «موضوع» (پکیج سند) تعلق دارد. او باید بتواند:

    1. با ترفندهای مختلف (شماره نامه، شماره رفرنس، شماره قرارداد،
       ارجاع، خودرو، موضوع، متن آزاد) موضوع مرتبط را **پیدا** کند.
    2. اگر موضوع پیدا شد → نامه‌ی جدید را به‌عنوان یک قلم **مکاتبه** به
       همان پرونده اضافه کند و فایل اسکن‌شده‌اش را پیوست کند.
    3. اگر موضوع پیدا نشد → پرونده‌ی تازه بسازد و همان نامه را به‌عنوان
       نخستین قلم مکاتبه‌ی آن ثبت کند.

این ماژول دو کار انجام می‌دهد:

* ``detect_subject`` — موتور تطبیق؛ خروجی رتبه‌بندی‌شده با امتیاز و
  «دلیل تطبیق» تا کارشناس بتواند تصمیم بگیرد (نه یک جستجوی کور).
* ``intake_document`` — ثبت اتمی مکاتبه + پیوست‌ها روی پرونده‌ی موجود.
"""

import logging
import re

from database.connection import get_connection
from helpers.date_helper import DateHelper, now_tehran_str
from services.work_package import (
    wp_attachment_service,
    wp_correspondence_service,
    wp_event_service,
    wp_sla_service,
    wp_stage_service,
)

logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════
# ★ قواعد امتیازدهی تطبیق
# ════════════════════════════════════════════════════════════════
# هر قاعده یعنی «این نشانه چقدر به همان موضوع اشاره می‌کند». عددها با
# تجربه‌ی کارشناسان کالیبره شده‌اند: کد DFC یکتا است پس بالاترین وزن را
# دارد، موضوع کلامی پایین‌ترین وزن (چون در نامه‌های مختلف تکرار می‌شود).
_SCORES = {
    "dfc_code": 100,
    "work_package_code": 95,
    "contract_number": 60,
    "reference_no": 55,
    "sender_ref_no": 50,
    "automation_number": 45,
    "letter_no": 40,
    "subject": 30,
    "party": 22,
    "snippet": 15,
    "contractor_id": 25,
    "project_id": 20,
    "group_id": 12,
}

# قاعده‌هایی که اگر «دقیق» منطبق شوند یعنی قطعاً همان موضوع است.
_EXACT_RULES = {
    "dfc_code",
    "work_package_code",
    "contract_number",
    "reference_no",
    "sender_ref_no",
    "automation_number",
    "letter_no",
}

_RULE_LABELS = {
    "dfc_code": "کد سند (DFC)",
    "work_package_code": "کد موضوع (WP)",
    "contract_number": "شماره قرارداد",
    "reference_no": "شماره رفرنس",
    "sender_ref_no": "شماره نامه فرستنده",
    "automation_number": "شماره اتوماسیون",
    "letter_no": "شماره نامه در مکاتبات",
    "subject": "موضوع",
    "party": "طرف مکاتبه",
    "snippet": "متن مکاتبات",
    "contractor_id": "پیمانکار",
    "project_id": "پروژه",
    "group_id": "گروه سند",
}

# قاعده‌هایی که به‌صورت «شامل بودن» بررسی می‌شوند (نه برابری دقیق)
_FUZZY_RULES = ("subject", "party", "snippet")

# نشانه‌هایی که کارشناس در فرم وارد می‌کند → ستون‌های پرونده
_PROBE_FIELDS = (
    ("dfc_code", "dfc_code"),
    ("work_package_code", "work_package_code"),
    ("contract_number", "contract_number"),
    ("reference_no", "reference_no"),
    ("sender_ref_no", "sender_ref_no"),
    ("automation_number", "automation_number"),
    ("letter_no", "letter_no"),
    ("subject", "subject"),
    ("party", "sender_name"),
    ("snippet", "description"),
)

# ستون‌هایی که «ققنوس‌وار» در جستجوی متن آزاد گشته می‌شوند
_FREE_TEXT_COLUMNS = (
    "dfc_code",
    "work_package_code",
    "subject",
    "work_package_subject",
    "sender_ref_no",
    "contract_number",
    "reference_no",
    "automation_number",
    "sender_name",
    "description",
    "contractor_letter_number",
    "final_letter_number",
)


def _norm(value) -> str:
    """نرمال‌سازی رشته برای مقایسه: ارقام فارسی، فاصله‌های اضافی، ی/ک."""
    if value is None:
        return ""
    text = DateHelper.normalize_digits(str(value))
    text = text.replace("ي", "ی").replace("ك", "ک")
    # نیم‌فاصله (ZWNJ) در تایپ کاربران گاهی هست و گاهی نیست
    # («صورت‌وضعیت» / «صورتوضعیت») — هر دو را یکی می‌کنیم.
    text = re.sub(r"[\u200b\u200c\u200d\u200e\u200f\u2060\ufeff]", "", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text


#: کاراکترهایی که در سمت SQL هم باید حذف شوند تا با ``_norm`` هم‌تراز باشد.
_SQL_STRIP_CHARS = ("\u200b", "\u200c", "\u200d", "\u200e", "\u200f", "\u2060", "\ufeff")


def _sql_norm(column: str) -> str:
    """بیان SQL هم‌ارز ``_norm`` تا جستجوی «شامل بودن» واقعاً کار کند.

    SQLite تابع نرمال‌ساز فارسی ندارد؛ پس زنجیره‌ای از ``REPLACE`` می‌سازیم
    که نیم‌فاصله‌ها را حذف و «ي/ك» عربی را به «ی/ک» فارسی تبدیل می‌کند.
    """
    expr = f"COALESCE({column}, '')"
    for ch in _SQL_STRIP_CHARS:
        expr = f"REPLACE({expr}, char({ord(ch)}), '')"
    expr = f"REPLACE({expr}, 'ي', 'ی')"
    expr = f"REPLACE({expr}, 'ك', 'ک')"
    return f"LOWER(TRIM({expr}))"


def _to_int(value):
    try:
        number = int(value)
        return number if number > 0 else None
    except (TypeError, ValueError):
        return None


def _like(value: str) -> str:
    return f"%{value}%"


# ════════════════════════════════════════════════════════════════
# ★ موتور تشخیص موضوع
# ════════════════════════════════════════════════════════════════
def detect_subject(
    *,
    dfc_code: str | None = None,
    work_package_code: str | None = None,
    contract_number: str | None = None,
    reference_no: str | None = None,
    sender_ref_no: str | None = None,
    automation_number: str | None = None,
    letter_no: str | None = None,
    subject: str | None = None,
    party: str | None = None,
    snippet: str | None = None,
    contractor_id: int | None = None,
    project_id: int | None = None,
    group_id: int | None = None,
    limit: int = 15,
) -> dict:
    """پیدا کردن موضوع‌های محتمل برای سندی که تازه رسیده است.

    هر پرونده‌ی نامزد یک **امتیاز** و فهرست **دلایل** می‌گیرد تا کارشناس
    بتواند سریع تصمیم بگیرد. مرتب‌سازی نهایی: امتیاز نزولی، سپس آخرین
    به‌روزرسانی نزولی.

    Returns:
        dict: ``{"ok", "probes", "matches", "total", "query"}``.
        ``probes`` نشانه‌های مؤثرِ استفاده‌شده است (برای نمایش چیپ‌های
        «با چه چیزی جستجو شد»).
    """
    probes = {}
    for rule, probe in (
        ("dfc_code", dfc_code),
        ("work_package_code", work_package_code),
        ("contract_number", contract_number),
        ("reference_no", reference_no),
        ("sender_ref_no", sender_ref_no),
        ("automation_number", automation_number),
        ("letter_no", letter_no),
        ("subject", subject),
        ("party", party),
        ("snippet", snippet),
    ):
        text = _norm(probe)
        if len(text) >= 2:
            probes[rule] = text

    contractor_id = _to_int(contractor_id)
    project_id = _to_int(project_id)
    group_id = _to_int(group_id)

    if not probes and not contractor_id and not project_id:
        return {
            "ok": True,
            "matches": [],
            "probes": [],
            "total": 0,
            "query": "",
            "error": None,
        }

    scores: dict[int, int] = {}
    reasons: dict[int, list[dict]] = {}
    matched_values: dict[int, dict] = {}

    def _hit(package_id, rule, matched_value, score):
        scores[package_id] = scores.get(package_id, 0) + score
        reasons.setdefault(package_id, []).append(
            {
                "rule": rule,
                "label": _RULE_LABELS.get(rule, rule),
                "value": matched_value,
                "score": score,
            }
        )
        matched_values.setdefault(package_id, {}).setdefault(rule, [])
        if matched_value and matched_value not in matched_values[package_id][rule]:
            matched_values[package_id][rule].append(matched_value)

    connection = get_connection()
    try:
        # ── مرحله ۱: تطبیق روی ستون‌های پرونده ──
        for rule, column in _PROBE_FIELDS:
            value = probes.get(rule)
            if not value:
                continue

            fuzzy = rule in _FUZZY_RULES
            if fuzzy:
                clause = f"{_sql_norm('p.' + column)} LIKE ?"
                param = _like(value)
            elif rule == "work_package_code":
                clause = "UPPER(TRIM(p.work_package_code)) = ?"
                param = value.upper()
            elif rule == "dfc_code":
                clause = "UPPER(TRIM(p.dfc_code)) = ?"
                param = value.upper()
            else:
                clause = f"LOWER(TRIM(COALESCE(p.{column}, ''))) = ?"
                param = value

            rows = connection.execute(
                f"SELECT p.id, p.{column} AS matched FROM document_packages p "
                f"WHERE {clause} LIMIT 200",
                (param,),
            ).fetchall()
            for row in rows:
                _hit(row["id"], rule, row["matched"], _SCORES[rule])

        # ── مرحله ۲: تطبیق روی شماره نامه‌های ثبت‌شده در مکاتبات ──
        letter_no_value = probes.get("letter_no")
        if letter_no_value:
            rows = connection.execute(
                "SELECT c.package_id, c.letter_no "
                "FROM document_package_correspondence c "
                "WHERE c.is_active = 1 AND LOWER(TRIM(COALESCE(c.letter_no, ''))) = ? "
                "LIMIT 200",
                (letter_no_value,),
            ).fetchall()
            for row in rows:
                _hit(
                    row["package_id"],
                    "letter_no",
                    row["letter_no"],
                    _SCORES["letter_no"],
                )

        # ── مرحله ۳: تطبیق روی رفرنس‌های چندگانه ──
        reference_value = probes.get("reference_no")
        if reference_value:
            rows = connection.execute(
                "SELECT r.package_id, r.reference_no "
                "FROM document_package_references r "
                "WHERE LOWER(TRIM(r.reference_no)) = ? LIMIT 200",
                (reference_value,),
            ).fetchall()
            for row in rows:
                _hit(
                    row["package_id"],
                    "reference_no",
                    row["reference_no"],
                    _SCORES["reference_no"],
                )

        # ── مرحله ۴: تطبیق روی متن مکاتبات (متن آزاد) ──
        if probes:
            free_terms = list(probes.values())[:4]
            for term in free_terms:
                if len(term) < 4:
                    continue
                rows = connection.execute(
                    "SELECT c.package_id, c.subject, c.body "
                    "FROM document_package_correspondence c "
                    "WHERE c.is_active = 1 "
                    f"  AND ({_sql_norm('c.subject')} LIKE ? "
                    f"       OR {_sql_norm('c.body')} LIKE ?) "
                    "LIMIT 200",
                    (_like(term), _like(term)),
                ).fetchall()
                for row in rows:
                    snippet_value = row["subject"] or (row["body"] or "")[:60]
                    _hit(
                        row["package_id"],
                        "snippet",
                        snippet_value,
                        _SCORES["snippet"],
                    )

        # ── مرحله ۵: فیلترهای ساختاری ──
        for rule, column, value in (
            ("contractor_id", "contractor_id", contractor_id),
            ("project_id", "project_id", project_id),
            ("group_id", "group_id", group_id),
        ):
            if not value:
                continue
            rows = connection.execute(
                f"SELECT p.id FROM document_packages p WHERE p.{column} = ? LIMIT 300",
                (value,),
            ).fetchall()
            for row in rows:
                _hit(row["id"], rule, str(value), _SCORES[rule])

        # ── مرحله ۶: متن آزاد — اگر هیچ نشانه‌ای نبود ──
        free_query = ""
        if not scores and probes:
            free_query = max(probes.values(), key=len)
            clauses = " OR ".join(
                f"{_sql_norm('p.' + col)} LIKE ?" for col in _FREE_TEXT_COLUMNS
            )
            params = [_like(free_query)] * len(_FREE_TEXT_COLUMNS)
            rows = connection.execute(
                f"SELECT p.id, p.subject FROM document_packages p "
                f"WHERE {clauses} LIMIT 100",
                params,
            ).fetchall()
            for row in rows:
                _hit(row["id"], "subject", row["subject"], _SCORES["subject"])

        if not scores:
            return {
                "ok": True,
                "matches": [],
                "probes": [
                    {"rule": key, "label": _RULE_LABELS.get(key, key), "value": val}
                    for key, val in probes.items()
                ],
                "total": 0,
                "query": free_query,
                "error": None,
            }

        # ── مرحله ۷: غنی‌سازی نتایج ──
        ids = list(scores.keys())
        placeholders = ",".join("?" * len(ids))
        stage_map = wp_stage_service.stage_meta()

        rows = connection.execute(
            f"""
            SELECT p.id, p.dfc_code, p.work_package_code, p.work_package_subject,
                   p.subject, p.stage, p.sender_name, p.sender_ref_no,
                   p.contract_number, p.date_letter, p.date_received,
                   p.updated_at, p.registered_at,
                   COALESCE(c.name, '') AS contractor_name,
                   COALESCE(pr.name, '') AS project_name,
                   (SELECT COUNT(*) FROM document_packages x
                     WHERE x.work_package_code = p.work_package_code) AS wp_docs,
                   (SELECT COUNT(*) FROM document_package_correspondence cc
                     WHERE cc.package_id = p.id AND cc.is_active = 1) AS corr_count,
                   (SELECT COUNT(*) FROM document_package_attachments a
                     WHERE a.package_id = p.id) AS attach_count,
                   (SELECT COUNT(*) FROM document_package_correspondence cc
                     WHERE cc.package_id = p.id AND cc.is_active = 1
                       AND cc.status IN ('open', 'overdue')) AS open_corr
            FROM document_packages p
            LEFT JOIN contractors c ON c.id = p.contractor_id
            LEFT JOIN projects pr ON pr.id = p.project_id
            WHERE p.id IN ({placeholders})
            """,
            ids,
        ).fetchall()

        matches = []
        for row in rows:
            meta = stage_map.get(row["stage"]) or {}
            item = dict(row)
            item["stage_label"] = meta.get("label") or row["stage"]
            item["stage_badge"] = meta.get("badge") or "secondary"
            item["subject_label"] = (
                row["work_package_subject"] or row["subject"] or ""
            )
            item["score"] = scores.get(row["id"], 0)
            item["reasons"] = sorted(
                reasons.get(row["id"], []),
                key=lambda r: r["score"],
                reverse=True,
            )
            item["confidence"] = (
                "high" if item["score"] >= 90
                else "medium" if item["score"] >= 45
                else "low"
            )
            item["exact"] = any(
                r["rule"] in _EXACT_RULES and r["score"] >= _SCORES["letter_no"]
                for r in item["reasons"]
            )
            matches.append(item)

        matches.sort(
            key=lambda m: (m["score"], m["updated_at"] or m["registered_at"] or ""),
            reverse=True,
        )
        total = len(matches)
        matches = matches[: max(1, limit)]

        return {
            "ok": True,
            "matches": matches,
            "probes": [
                {"rule": key, "label": _RULE_LABELS.get(key, key), "value": val}
                for key, val in probes.items()
            ],
            "total": total,
            "query": free_query,
            "error": None,
        }
    except Exception:  # noqa: BLE001
        logger.exception("detect_subject failed")
        return {
            "ok": False,
            "matches": [],
            "probes": [],
            "total": 0,
            "query": "",
            "error": "خطا در تشخیص موضوع.",
        }
    finally:
        connection.close()


# ════════════════════════════════════════════════════════════════
# ★ ثبت سند در موضوع موجود
# ════════════════════════════════════════════════════════════════
def intake_document(
    *,
    package_id: int,
    payload: dict,
    files: list | None = None,
    actor_id: int | None = None,
) -> dict:
    """نامه‌ی تازه‌رسیده را داخل موضوع موجود ثبت می‌کند.

    سه گام:

    1. یک قلم **مکاتبه** روی پرونده درج می‌شود (نوع/جهت/مهلت از فرم).
    2. فایل‌های اسکن‌شده به پیوست‌های همان پرونده افزوده می‌شوند.
    3. SLA پرونده بازمحاسبه می‌شود تا نامه‌ی تازه در شمارش دیرکرد دیده شود.

    Args:
        package_id: موضوع مقصد.
        payload: داده‌های مکاتبه (کلیدهای ``add_correspondence``).
        files: فهرست ``FileStorage``؛ برای هر فایل نام و توضیح در
            ``payload`` زیر ``attachment_names`` و
            ``attachment_descriptions`` آمده است.
        actor_id: کاربر ثبت‌کننده.

    Returns:
        dict: ``{"ok", "correspondence_id", "attachments", "errors"}``.
    """
    errors: list[str] = []
    package_id = _to_int(package_id)
    if not package_id:
        return {
            "ok": False,
            "correspondence_id": None,
            "attachments": [],
            "errors": ["سند مقصد مشخص نیست."],
        }

    result = wp_correspondence_service.add_correspondence(
        package_id, payload, actor_id=actor_id
    )
    if not result.get("ok"):
        return {
            "ok": False,
            "correspondence_id": None,
            "attachments": [],
            "errors": [result.get("error") or "ثبت مکاتبه ناموفق بود."],
        }

    correspondence_id = result["id"]
    kind = (payload.get("kind") or "").strip() or wp_correspondence_service.Kind.PRIMARY

    stored = []
    names = payload.get("attachment_names") or []
    descriptions = payload.get("attachment_descriptions") or []
    for index, file_storage in enumerate(files or []):
        if not file_storage or not getattr(file_storage, "filename", ""):
            continue
        original = file_storage.filename
        # نامی که کارشناس در فرم وارد کرده اولویت دارد
        label = (names[index] if index < len(names) else "") or original
        description = descriptions[index] if index < len(descriptions) else None
        try:
            info = wp_attachment_service.save_stream(
                package_id=package_id,
                file_storage=file_storage,
                kind="scan",
                description=(description or label or None),
                uploaded_by=actor_id,
                correspondence_id=correspondence_id,
            )
            info["display_name"] = label
            stored.append(info)
        except ValueError as exc:
            errors.append(f"{original}: {exc}")
        except Exception:  # noqa: BLE001
            logger.exception("intake attachment failed")
            errors.append(f"{original}: خطا در ذخیره فایل")

    # مهلت پاسخ: اگر کارشناس وارد نکرده باشد، از SLA گروه گرفته می‌شود
    _ensure_due_date(package_id, correspondence_id, actor_id=actor_id)

    try:
        wp_sla_service.recalculate_sla(package_id, actor_id=actor_id)
    except Exception:  # noqa: BLE001
        logger.warning("intake: SLA recalculation failed", exc_info=True)

    try:
        wp_event_service.log_event(
            package_id=package_id,
            actor_id=actor_id,
            event_type=wp_event_service.EventType.CORRESPONDENCE_ADDED,
            summary="سند تازه در موضوع تشخیص داده و ثبت شد",
            payload={
                "correspondence_id": correspondence_id,
                "kind": kind,
                "attachments": [a["id"] for a in stored],
                "source": "intake",
            },
        )
    except Exception:  # noqa: BLE001
        logger.debug("intake: event logging failed", exc_info=True)

    return {
        "ok": True,
        "correspondence_id": correspondence_id,
        "attachments": stored,
        "errors": errors,
    }


def _ensure_due_date(package_id: int, correspondence_id: int, actor_id=None) -> None:
    """اگر مکاتبه‌ی تازه مهلت ندارد، از SLA گروه سند پر می‌شود."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT c.id, c.due_date, c.letter_date, p.group_id, p.subgroup_id, "
            "       p.date_received, p.date_letter "
            "FROM document_package_correspondence c "
            "JOIN document_packages p ON p.id = c.package_id "
            "WHERE c.id = ?",
            (correspondence_id,),
        ).fetchone()
        if row is None or row["due_date"]:
            return

        start = (
            row["letter_date"]
            or row["date_received"]
            or row["date_letter"]
            or now_tehran_str()[:10]
        )
        preview = wp_sla_service.preview_sla(
            group_id=row["group_id"],
            subgroup_id=row["subgroup_id"],
            start_date=DateHelper.convert_to_gregorian(start),
        )
        due = (preview or {}).get("response_due_date")
        if not due:
            return
        # استورِ due_date در جدول مکاتبات همیشه شمسی است
        due_jalali = preview.get("response_due_date_jalali") or due
        connection.execute(
            "UPDATE document_package_correspondence SET due_date = ?, "
            "updated_at = ? WHERE id = ?",
            (due_jalali, now_tehran_str(), correspondence_id),
        )
        connection.commit()
    except Exception:  # noqa: BLE001
        logger.debug("_ensure_due_date skipped", exc_info=True)
    finally:
        connection.close()


# ════════════════════════════════════════════════════════════════
# ★ دادهٔ فرم
# ════════════════════════════════════════════════════════════════
def form_context() -> dict:
    """گزینه‌های مورد نیاز فرم تشخیص موضوع."""
    from services.document_group.group_service import DocumentGroupService

    return {
        "corr_kinds": [
            {"code": code, "label": label}
            for code, label in wp_correspondence_service.KIND_LABELS.items()
        ],
        "party_types": [
            {"code": code, "label": label}
            for code, label in wp_correspondence_service.PARTY_TYPE_LABELS.items()
        ],
        "channels": [
            {"code": code, "label": label}
            for code, label in wp_correspondence_service.CHANNEL_LABELS.items()
        ],
        "groups": DocumentGroupService.get_all_simple(active_only=True),
        "stages": wp_stage_service.stage_flow(),
    }


def recent_candidates(limit: int = 8) -> list[dict]:
    """آخرین موضوع‌های در جریان — برای شروع سریع بدون جستجو."""
    connection = get_connection()
    try:
        open_codes = tuple(wp_stage_service.open_stages()) or ("__none__",)
        placeholders = ",".join("?" * len(open_codes))
        stage_map = wp_stage_service.stage_meta()
        rows = connection.execute(
            f"""
            SELECT p.id, p.dfc_code, p.work_package_code, p.subject,
                   p.work_package_subject, p.stage, p.sender_name,
                   p.updated_at, p.registered_at
            FROM document_packages p
            WHERE p.stage IN ({placeholders})
            ORDER BY COALESCE(p.updated_at, p.registered_at) DESC, p.id DESC
            LIMIT ?
            """,
            list(open_codes) + [limit],
        ).fetchall()
        items = []
        for row in rows:
            meta = stage_map.get(row["stage"]) or {}
            item = dict(row)
            item["stage_label"] = meta.get("label") or row["stage"]
            item["stage_badge"] = meta.get("badge") or "secondary"
            item["subject_label"] = row["work_package_subject"] or row["subject"]
            items.append(item)
        return items
    except Exception:  # noqa: BLE001
        logger.debug("recent_candidates failed", exc_info=True)
        return []
    finally:
        connection.close()


__all__ = [
    "detect_subject",
    "intake_document",
    "form_context",
    "recent_candidates",
]
