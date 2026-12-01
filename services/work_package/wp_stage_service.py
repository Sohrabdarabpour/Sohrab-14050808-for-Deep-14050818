"""ثبت و نگهداری مراحل سند — منبع واحد حقیقت مراحل در پایگاه داده.

پیش از این، مراحل به‌صورت ثابت در ``wp_service.STAGE_META`` تعریف شده
بودند و افزودن مرحله نیازمند تغییر کد بود. اکنون جدول
``work_package_stages`` مرجع است و این سرویس آن را در قالب همان
ساختار قدیمی (``{code: {label, badge, icon, open, sort, ...}}``) در
اختیار مصرف‌کننده‌ها می‌گذارد تا هیچ‌جای دیگری نیاز به تغییر نداشته باشد.

قواعد طراحی:
    * کش سطح ماژول با TTL کوتاه + ابطال صریح پس از هر تغییر (CRUD).
    * دسترسی به پایگاه داده هرگز در زمان import انجام نمی‌شود.
    * اگر جدول هنوز ساخته نشده باشد (اجرای تست‌های قدیمی)، به سید
      داخلی برمی‌گردیم تا سیستم هرگز بی‌مرحله نماند.
    * مراحلی که در پایگاه داده وجود دارند اما در سید نیستند (مراحل
      ساخته‌شده توسط کاربر) همیشه محترم شمرده می‌شوند.
"""

import logging
import re
import threading
import time

from database.connection import get_connection
from database.tables import work_package_stages as stage_table

logger = logging.getLogger(__name__)

#: طول عمر کش (ثانیه) — کوتاه تا تغییرات بیرونی سریع دیده شوند.
CACHE_TTL = 20.0

_CACHE = {"meta": None, "ordered": None, "transitions": None, "stamp": 0.0}
_LOCK = threading.RLock()

#: کدهای رنگی مجاز برای نشان مرحله
BADGES = ("primary", "secondary", "success", "info", "warning", "danger", "dark")

#: پیش‌فرض‌ها در صورت نبود جدول (همان ۱۳ مرحله‌ی سید)
_FALLBACK = {
    row[0]: {
        "label": row[1],
        "description": row[2],
        "badge": row[3],
        "icon": row[4],
        "open": bool(row[5]),
        "sort": row[6],
        "sla_days": row[7],
        "is_system": 1,
    }
    for row in stage_table.SEED_STAGES
}

_FALLBACK_TRANSITIONS = {}
for _f, _t in stage_table.SEED_TRANSITIONS:
    _FALLBACK_TRANSITIONS.setdefault(_f, []).append(_t)


# ════════════════════════════════════════════════════════════════
# ★ ابطال کش
# ════════════════════════════════════════════════════════════════
def invalidate_cache():
    """کش مراحل را پاک می‌کند تا تغییرات بعدی بلافاصله دیده شوند."""
    with _LOCK:
        _CACHE["meta"] = None
        _CACHE["ordered"] = None
        _CACHE["transitions"] = None
        _CACHE["stamp"] = 0.0


def _is_fresh():
    return _CACHE["meta"] is not None and (time.time() - _CACHE["stamp"]) < CACHE_TTL


# ════════════════════════════════════════════════════════════════
# ★ بارگذاری از پایگاه داده
# ════════════════════════════════════════════════════════════════
def _load():
    """مراحل و گراف انتقال را از پایگاه داده می‌خواند و کش می‌کند."""
    with _LOCK:
        if _is_fresh():
            return

        meta = {}
        transitions = {}
        try:
            connection = get_connection()
            try:
                rows = connection.execute(
                    "SELECT code, label, description, badge, icon, is_open, "
                    "       sort_order, sla_days, is_active, is_system "
                    "FROM work_package_stages ORDER BY sort_order, id"
                ).fetchall()
                for row in rows:
                    # ★ مراحل حذف‌نرم‌شده در فهرست نمایش نمی‌آیند اما اگر
                    #   سندی در آن مرحله باشد، برچسبش از پایگاه خوانده می‌شود.
                    if not row["is_active"]:
                        continue
                    meta[row["code"]] = {
                        "label": row["label"],
                        "description": row["description"] or "",
                        "badge": row["badge"] or "secondary",
                        "icon": row["icon"] or "fa-circle",
                        "open": bool(row["is_open"]),
                        "sort": row["sort_order"],
                        "sla_days": row["sla_days"],
                        "is_system": row["is_system"],
                    }

                trows = connection.execute(
                    "SELECT from_code, to_code FROM work_package_stage_transitions"
                ).fetchall()
                for row in trows:
                    transitions.setdefault(row["from_code"], []).append(
                        row["to_code"]
                    )
            finally:
                connection.close()
        except Exception:  # noqa: BLE001
            logger.exception("بارگذاری مراحل از پایگاه داده ناموفق بود")
            meta, transitions = {}, {}

        if not meta:
            # جدول خالی یا در دسترس نیست → سید داخلی
            meta = {code: dict(value) for code, value in _FALLBACK.items()}
            transitions = {k: list(v) for k, v in _FALLBACK_TRANSITIONS.items()}

        _CACHE["meta"] = meta
        _CACHE["ordered"] = sorted(meta, key=lambda c: (meta[c]["sort"], c))
        _CACHE["transitions"] = transitions
        _CACHE["stamp"] = time.time()


def stage_meta():
    """نگاشت ``code → {label, badge, icon, open, sort, ...}`` همه‌ی مراحل فعال."""
    _load()
    return _CACHE["meta"]


def ordered_codes():
    """کد مراحل فعال به ترتیب ``sort_order``."""
    _load()
    return list(_CACHE["ordered"])


def transitions():
    """گراف انتقال: ``{from_code: [to_code, ...]}``."""
    _load()
    return _CACHE["transitions"]


def open_stages():
    """کد مراحل «در جریان» به ترتیب نمایش."""
    meta = stage_meta()
    return tuple(c for c in ordered_codes() if meta[c]["open"])


def final_stages():
    """کد مراحل «پایانی» (غیر در جریان) به ترتیب نمایش."""
    meta = stage_meta()
    return tuple(c for c in ordered_codes() if not meta[c]["open"])


def stage_label(code):
    """عنوان فارسی یک مرحله؛ برای کد ناشناخته خود کد برگردانده می‌شود."""
    meta = stage_meta()
    entry = meta.get(code)
    return entry["label"] if entry else code


def stage_icon(code):
    meta = stage_meta()
    entry = meta.get(code)
    return entry["icon"] if entry else "fa-circle"


def stage_badge(code):
    meta = stage_meta()
    entry = meta.get(code)
    return entry["badge"] if entry else "secondary"


def stage_sort(code):
    meta = stage_meta()
    entry = meta.get(code)
    return entry["sort"] if entry else 999


def allowed_targets(code):
    """مراحل مجاز برای رفتن از ``code``."""
    meta = stage_meta()
    graph = transitions()
    raw = graph.get(code) or []
    if "*" in raw:
        return [c for c in ordered_codes() if c != code]
    return [c for c in raw if c in meta and c != code]


def is_valid_stage(code):
    return code in stage_meta()


def active_stages():
    """همه‌ی مراحل فعال به صورت ردیف‌های کامل (برای صفحه‌ی مدیریت و نوار مراحل)."""
    meta = stage_meta()
    result = []
    for code in ordered_codes():
        entry = meta[code]
        result.append(
            {
                "code": code,
                "label": entry["label"],
                "description": entry.get("description") or "",
                "badge": entry["badge"],
                "icon": entry["icon"],
                "is_open": 1 if entry["open"] else 0,
                "sort_order": entry["sort"],
                "sla_days": entry.get("sla_days"),
                "is_system": entry.get("is_system", 0),
            }
        )
    return result


def stage_flow():
    """نوار مراحل برای نمایش گرافیکی، با نشانه‌گذاری مرحله‌ی جاری.

    Args:
        (بدون آرگومان) — فقط ساختار مراحل.

    Returns:
        list[dict]: ``[{code, label, badge, icon, sort_order, is_open}, ...]``.
    """
    return active_stages()


# ════════════════════════════════════════════════════════════════
# ★ مدیریت (CRUD) — از صفحه‌ی «مدیریت مراحل»
# ════════════════════════════════════════════════════════════════
_CODE_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")


def slugify(text):
    """تبدیل متن فارسی/انگلیسی به کد لاتین پایدار."""
    base = (text or "").strip().lower()
    base = re.sub(r"[^a-z0-9_]+", "_", base).strip("_")
    return base[:40]


def code_taken(code):
    """آیا کد در پایگاه داده (حتی حذف‌نرم‌شده) وجود دارد؟"""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT 1 FROM work_package_stages WHERE code = ?", (code,)
        ).fetchone()
        return row is not None
    finally:
        connection.close()


def generate_code(label):
    """ساخت کد یکتا از روی عنوان، با پسوند عددی در صورت تکرار."""
    base = slugify(label) or "stage"
    if not _CODE_RE.match(base):
        base = f"stage_{base}"[:40]
    if not code_taken(base):
        return base
    index = 2
    while True:
        candidate = f"{base[:36]}_{index}"
        if not code_taken(candidate):
            return candidate
        index += 1


def usage_counts():
    """تعداد اسناد در هر مرحله — برای جلوگیری از حذف مرحله‌ی در حال استفاده."""
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT stage, COUNT(*) AS c FROM document_packages GROUP BY stage"
        ).fetchall()
        return {row["stage"]: row["c"] for row in rows if row["stage"]}
    finally:
        connection.close()


def list_all(include_inactive=True):
    """همه‌ی مراحل برای صفحه‌ی مدیریت (پیش‌فرض: شامل غیرفعال‌ها)."""
    connection = get_connection()
    try:
        where = "" if include_inactive else " WHERE is_active = 1"
        rows = connection.execute(
            "SELECT * FROM work_package_stages" + where + " ORDER BY sort_order, id"
        ).fetchall()
        counts = usage_counts()
        result = []
        for row in rows:
            item = dict(row)
            item["usage"] = counts.get(item["code"], 0)
            item["targets"] = []
            result.append(item)

        trans = connection.execute(
            "SELECT from_code, to_code FROM work_package_stage_transitions "
            "ORDER BY from_code, to_code"
        ).fetchall()
        by_code = {item["code"]: item for item in result}
        for row in trans:
            host = by_code.get(row["from_code"])
            if host is not None:
                host["targets"].append(row["to_code"])
        return result
    finally:
        connection.close()


def save_stage(payload, stage_id=None):
    """ایجاد یا ویرایش یک مرحله.

    Args:
        payload: دیکشنری شامل ``label`` و اختیاری‌ها: ``code``, ``description``,
            ``badge``, ``icon``, ``is_open``, ``sla_days``, ``is_active``.
        stage_id: شناسه‌ی مرحله برای ویرایش؛ ``None`` برای ایجاد.

    Returns:
        dict: ``{"ok": bool, "id": int|None, "code": str, "error": str|None}``.
    """
    label = (payload.get("label") or "").strip()
    if not label:
        return {"ok": False, "error": "عنوان مرحله الزامی است.", "id": None, "code": None}

    badge = (payload.get("badge") or "secondary").strip()
    if badge not in BADGES:
        badge = "secondary"
    icon = (payload.get("icon") or "fa-circle").strip() or "fa-circle"
    if not icon.startswith("fa-"):
        icon = f"fa-{icon}"

    try:
        is_open = 1 if int(payload.get("is_open", 1)) else 0
    except (TypeError, ValueError):
        is_open = 1

    sla_raw = payload.get("sla_days")
    sla_days = None
    if sla_raw not in (None, "", 0, "0"):
        try:
            sla_days = max(0, int(sla_raw))
        except (TypeError, ValueError):
            sla_days = None

    description = (payload.get("description") or "").strip() or None

    connection = get_connection()
    try:
        if stage_id:
            row = connection.execute(
                "SELECT * FROM work_package_stages WHERE id = ?", (stage_id,)
            ).fetchone()
            if row is None:
                return {"ok": False, "error": "مرحله پیدا نشد.", "id": None, "code": None}

            code = row["code"]
            if code in _PROTECTED_CODES and is_open != row["is_open"]:
                return {
                    "ok": False,
                    "error": "نوع «در جریان/پایانی» مرحله‌ی سیستمی قابل تغییر نیست.",
                    "id": stage_id,
                    "code": code,
                }

            connection.execute(
                "UPDATE work_package_stages SET label = ?, description = ?, "
                "badge = ?, icon = ?, is_open = ?, sla_days = ?, "
                "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (label, description, badge, icon, is_open, sla_days, stage_id),
            )
            connection.commit()
            invalidate_cache()
            return {"ok": True, "id": stage_id, "code": code, "error": None}

        # ── ایجاد مرحله‌ی جدید ──
        requested = (payload.get("code") or "").strip().lower()
        if requested:
            if not _CODE_RE.match(requested):
                return {
                    "ok": False,
                    "error": "کد مرحله باید با حرف کوچک شروع شود و فقط a-z، 0-9 و _ داشته باشد.",
                    "id": None,
                    "code": None,
                }
            if code_taken(requested):
                return {
                    "ok": False,
                    "error": f"کد «{requested}» قبلاً استفاده شده است.",
                    "id": None,
                    "code": None,
                }
            code = requested
        else:
            code = generate_code(label)

        row = connection.execute(
            "SELECT COALESCE(MAX(sort_order), 0) AS m FROM work_package_stages"
        ).fetchone()
        next_sort = (row["m"] or 0) + 10

        cursor = connection.execute(
            "INSERT INTO work_package_stages "
            "(code, label, description, badge, icon, is_open, sort_order, "
            " sla_days, is_active, is_system) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 0)",
            (code, label, description, badge, icon, is_open, next_sort, sla_days),
        )
        new_id = cursor.lastrowid
        connection.commit()
        invalidate_cache()
        return {"ok": True, "id": new_id, "code": code, "error": None}
    except Exception:  # noqa: BLE001
        logger.exception("ذخیره‌ی مرحله ناموفق بود")
        return {"ok": False, "error": "خطا در ذخیره‌ی مرحله.", "id": None, "code": None}
    finally:
        connection.close()


def is_protected(code):
    """آیا این مرحله‌ی سیستمی است (قابل حذف/غیرفعال‌سازی نیست)؟"""
    return code in _PROTECTED_CODES


def delete_stage(stage_id):
    """حذف یک مرحله.

    مرحله‌ای که سندی در آن هست هرگز حذف نمی‌شود؛ به‌جای حذف فیزیکی
    «غیرفعال» می‌شود تا سابقه‌ی اسناد قدیمی سالم بماند.
    """
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT code FROM work_package_stages WHERE id = ?", (stage_id,)
        ).fetchone()
        if row is None:
            return {"ok": False, "error": "مرحله پیدا نشد."}

        code = row["code"]
        if code in _PROTECTED_CODES:
            return {"ok": False, "error": "مرحله‌ی سیستمی قابل حذف نیست."}

        used = usage_counts().get(code, 0)
        if used:
            connection.execute(
                "UPDATE work_package_stages SET is_active = 0, "
                "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (stage_id,),
            )
            connection.execute(
                "DELETE FROM work_package_stage_transitions "
                "WHERE from_code = ? OR to_code = ?",
                (code, code),
            )
            connection.commit()
            invalidate_cache()
            return {
                "ok": True,
                "soft": True,
                "message": (
                    f"این مرحله در {used} سند استفاده شده، بنابراین به‌جای حذف "
                    "غیرفعال شد؛ سوابق اسناد دست‌نخورده می‌ماند."
                ),
            }

        connection.execute(
            "DELETE FROM work_package_stage_transitions WHERE from_code = ? OR to_code = ?",
            (code, code),
        )
        connection.execute("DELETE FROM work_package_stages WHERE id = ?", (stage_id,))
        connection.commit()
        invalidate_cache()
        return {"ok": True, "soft": False, "message": "مرحله حذف شد."}
    except Exception:  # noqa: BLE001
        logger.exception("حذف مرحله ناموفق بود")
        return {"ok": False, "error": "خطا در حذف مرحله."}
    finally:
        connection.close()


def set_active(stage_id, active):
    """فعال/غیرفعال کردن یک مرحله."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT code FROM work_package_stages WHERE id = ?", (stage_id,)
        ).fetchone()
        if row is None:
            return {"ok": False, "error": "مرحله پیدا نشد."}
        if not active and row["code"] in _PROTECTED_CODES:
            return {"ok": False, "error": "مرحله‌ی سیستمی قابل غیرفعال‌سازی نیست."}

        connection.execute(
            "UPDATE work_package_stages SET is_active = ?, "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (1 if active else 0, stage_id),
        )
        connection.commit()
        invalidate_cache()
        return {"ok": True}
    finally:
        connection.close()


def reorder(ordered_ids):
    """بازچینش مراحل بر اساس فهرست شناسه‌ها."""
    if not ordered_ids:
        return {"ok": False, "error": "فهرست مراحل خالی است."}
    connection = get_connection()
    try:
        for index, stage_id in enumerate(ordered_ids, start=1):
            connection.execute(
                "UPDATE work_package_stages SET sort_order = ?, "
                "updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (index * 10, int(stage_id)),
            )
        connection.commit()
        invalidate_cache()
        return {"ok": True}
    except Exception:  # noqa: BLE001
        logger.exception("بازچینش مراحل ناموفق بود")
        return {"ok": False, "error": "خطا در بازچینش مراحل."}
    finally:
        connection.close()


def set_transitions(from_code, to_codes):
    """جایگزینی کامل انتقال‌های مجاز یک مرحله."""
    connection = get_connection()
    try:
        known = {
            row["code"]
            for row in connection.execute(
                "SELECT code FROM work_package_stages WHERE is_active = 1"
            ).fetchall()
        }
        if from_code not in known:
            return {"ok": False, "error": "مرحله‌ی مبدأ پیدا نشد."}

        wanted = []
        for code in to_codes or []:
            code = (code or "").strip()
            if code == "*":
                wanted.append("*")
                break
            if code and code != from_code and code in known and code not in wanted:
                wanted.append(code)

        connection.execute(
            "DELETE FROM work_package_stage_transitions WHERE from_code = ?",
            (from_code,),
        )
        connection.executemany(
            "INSERT INTO work_package_stage_transitions (from_code, to_code) VALUES (?, ?)",
            [(from_code, code) for code in wanted],
        )
        connection.commit()
        invalidate_cache()
        return {"ok": True, "count": len(wanted)}
    except Exception:  # noqa: BLE001
        logger.exception("ذخیره‌ی انتقال‌های مرحله ناموفق بود")
        return {"ok": False, "error": "خطا در ذخیره‌ی انتقال‌ها."}
    finally:
        connection.close()


#: مراحلی که حذف/غیرفعال‌سازی‌شان جریان اصلی سند را می‌شکند
_PROTECTED_CODES = frozenset({"registered", "archived"})


def ensure_seeded():
    """اگر جدول مراحل خالی است، سید اولیه را می‌نویسد (برای نصب‌های قدیمی)."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT COUNT(*) AS c FROM work_package_stages"
        ).fetchone()
        if row is not None and row["c"]:
            return False
        connection.executemany(
            "INSERT INTO work_package_stages "
            "(code, label, description, badge, icon, is_open, sort_order, "
            " sla_days, is_active, is_system) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1)",
            stage_table.SEED_STAGES,
        )
        connection.executemany(
            "INSERT INTO work_package_stage_transitions (from_code, to_code) "
            "VALUES (?, ?)",
            stage_table.SEED_TRANSITIONS,
        )
        connection.commit()
        invalidate_cache()
        return True
    except Exception:  # noqa: BLE001
        logger.exception("سید مراحل ناموفق بود")
        return False
    finally:
        connection.close()


__all__ = [
    "BADGES",
    "invalidate_cache",
    "stage_meta",
    "ordered_codes",
    "transitions",
    "open_stages",
    "final_stages",
    "stage_label",
    "stage_icon",
    "stage_badge",
    "stage_sort",
    "allowed_targets",
    "is_valid_stage",
    "active_stages",
    "stage_flow",
    "list_all",
    "is_protected",
    "save_stage",
    "delete_stage",
    "set_active",
    "reorder",
    "set_transitions",
    "usage_counts",
    "generate_code",
    "slugify",
    "ensure_seeded",
]
