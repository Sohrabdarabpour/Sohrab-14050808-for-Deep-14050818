"""فرم ثبت سریع پکیج سند.

این مسیر سه کار انجام می‌دهد:

1. **ثبت پرونده** (``register_package``) با گروه/زیرگروه، اولویت، محرمانگی،
   کارشناسان و سرپرستان.
2. **پیوست اسکن نامه** — فایل‌های انتخاب‌شده همان لحظه ذخیره و به پرونده
   گره می‌خورند (بدون نیاز به رفتن به صفحه‌ی جزئیات).
3. **ثبت نخستین قلم مکاتبه** (اختیاری) تا چرخه‌ی موضوع از همان ابتدا
   کامل باشد؛ SLA هم بازمحاسبه می‌شود.
"""

import logging

from flask import (
    flash, redirect, render_template, request, session, url_for,
)

from database.connection import get_connection
from helpers.date_helper import DateHelper
from services.document_group.group_service import DocumentGroupService
from services.work_package import (
    wp_attachment_service, wp_correspondence_service,
    wp_service, wp_sla_service,
)

from . import work_package_bp

logger = logging.getLogger(__name__)


def _uid():
    return session.get("user_id")


def _require_login():
    if not _uid():
        return redirect(url_for("auth.login"))
    return None


def _choices():
    connection = get_connection()
    try:
        contractors = [dict(r) for r in connection.execute(
            "SELECT id, name FROM contractors WHERE is_active=1 ORDER BY name"
        ).fetchall()]
        projects = [dict(r) for r in connection.execute(
            "SELECT id, name FROM projects WHERE is_active=1 ORDER BY name"
        ).fetchall()]
        users = [dict(r) for r in connection.execute(
            "SELECT id, full_name, role, position FROM users "
            "WHERE is_active = 1 ORDER BY full_name"
        ).fetchall()]
    finally:
        connection.close()

    try:
        groups = DocumentGroupService.get_all_simple(active_only=True)
    except Exception:  # noqa: BLE001
        logger.warning("_choices: خواندن گروه‌ها ناموفق", exc_info=True)
        groups = []

    return {
        "contractors": contractors,
        "projects": projects,
        "groups": groups,
        "users": users,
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
    }


def _to_int(val):
    if val is None or val == "" or val == 0 or val == "0":
        return None
    try:
        v = int(val)
        return v if v > 0 else None
    except (ValueError, TypeError):
        return None


def _reply_target():
    """هدف پاسخ از ``?reply_to=<id>`` برای پیش‌پرکردن فرم.

    فقط اسناد موجود بازگردانده می‌شوند تا شناسه‌ی نامعتبر باعث خطا نشود.
    """
    reply_id = _to_int(request.args.get("reply_to"))
    if not reply_id:
        return None

    connection = get_connection()
    try:
        row = connection.execute(
            """SELECT id, dfc_code, subject, work_package_code
                 FROM document_packages WHERE id = ?""",
            (reply_id,),
        ).fetchone()
    finally:
        connection.close()
    return dict(row) if row else None


def _render_new(draft, status=200):
    return render_template(
        "work_package/new.html",
        draft=draft,
        reply_to=_reply_target(),
        **_choices(),
    ), status


def _split_ids(raw_values):
    """فهرست شناسه‌ها را از فرم می‌خواند (پشتیبانی از ``[]`` و بدون آن)."""
    out = []
    for value in raw_values or []:
        number = _to_int(str(value).strip())
        if number and number not in out:
            out.append(number)
    return out


def _collect_files():
    """فایل‌های ارسالی را از کلیدهای شناخته‌شده جمع می‌کند."""
    files = []
    for key in ("attachments", "attachments[]", "scan_files", "scan_files[]"):
        files.extend(request.files.getlist(key))
    return [f for f in files if f and getattr(f, "filename", "")]


def _save_attachments(package_id, files):
    """ذخیره‌ی فایل‌های اسکن روی پرونده. خطاها فقط هشدار می‌دهند."""
    saved, errors = [], []
    for file_storage in files:
        try:
            saved.append(wp_attachment_service.save_stream(
                package_id=package_id,
                file_storage=file_storage,
                kind="scan",
                description="اسکن نامه در زمان ثبت",
                uploaded_by=_uid(),
            ))
        except ValueError as exc:
            errors.append(f"{file_storage.filename}: {exc}")
        except Exception:  # noqa: BLE001
            logger.exception("new_package: attachment save failed")
            errors.append(f"{file_storage.filename}: خطا در ذخیره فایل")
    return saved, errors


def _maybe_correspondence(package_id):
    """اگر کارشناس داده‌های نامه را پر کرده باشد، یک قلم مکاتبه می‌سازد."""
    kind = (request.form.get("corr_kind") or "").strip()
    if not kind:
        return None

    payload = {
        "kind": kind,
        "subject": request.form.get("subject", "").strip() or None,
        "letter_no": request.form.get("automation_number", "").strip() or None,
        "letter_date": request.form.get("date_letter", "").strip() or None,
        "party": request.form.get("sender_name", "").strip() or None,
        "party_type": request.form.get("party_type", "").strip() or None,
        "channel": request.form.get("channel", "letter").strip() or "letter",
        "summary": request.form.get("description", "").strip() or None,
        "due_date": request.form.get("corr_due_date", "").strip() or None,
    }
    return wp_correspondence_service.add_correspondence(
        package_id, payload, actor_id=_uid()
    )


# ============================================================
# ★ ثبت سریع
# ============================================================
@work_package_bp.route("/new", methods=["GET", "POST"])
def new_package():
    guard = _require_login()
    if guard:
        return guard

    if request.method == "POST":
        subject = request.form.get("subject", "").strip()

        if not subject:
            flash("موضوع سند الزامی است", "danger")
            return _render_new(request.form)

        # ★ خواندن رفرنس‌ها — هر دو حالت با براکت و بدون براکت
        references_with_bracket = request.form.getlist("references[]")
        references_without_bracket = request.form.getlist("references")

        all_references = references_with_bracket + references_without_bracket
        references = [r.strip() for r in all_references if r and r.strip()]
        # حذف تکراری‌ها با حفظ ترتیب
        references = list(dict.fromkeys(references))

        # اولین رفرنس به‌عنوان reference_no اصلی
        reference_no = references[0] if references else None

        # WPهای انتخاب‌شده
        selected_wps = request.form.getlist("selected_wps[]")
        selected_wps = [w.strip() for w in selected_wps if w and w.strip()]
        force_new = request.form.get("force_new_wp") == "1"
        use_force_new = force_new or (len(selected_wps) == 0)

        supervisor_ids = _split_ids(
            request.form.getlist("supervisor_ids[]")
            + request.form.getlist("supervisor_ids")
        )
        expert_ids = _split_ids(
            request.form.getlist("direct_expert_ids[]")
            + request.form.getlist("direct_expert_ids")
        )

        try:
            result = wp_service.register_package(
                subject=subject,
                registered_by=_uid(),
                date_letter=DateHelper.convert_to_gregorian(
                    request.form.get("date_letter", "").strip()
                ),
                date_received=DateHelper.convert_to_gregorian(
                    request.form.get("date_received", "").strip()
                ),
                sender_ref_no=request.form.get("sender_ref_no", "").strip() or None,
                contract_number=request.form.get("contract_number", "").strip() or None,
                reference_no=reference_no,
                references=references,
                automation_number=request.form.get("automation_number", "").strip() or None,
                sender_name=request.form.get("sender_name", "").strip() or None,
                sender_type=request.form.get("sender_type", "other"),
                source_type=request.form.get("sender_type", "other"),
                description=request.form.get("description", "").strip() or None,
                contractor_id=_to_int(request.form.get("contractor_id")),
                project_id=_to_int(request.form.get("project_id")),
                group_id=_to_int(request.form.get("group_id")),
                subgroup_id=_to_int(request.form.get("subgroup_id")),
                priority=(request.form.get("priority") or "normal").strip(),
                confidentiality=(
                    request.form.get("confidentiality") or "internal"
                ).strip(),
                supervisor_ids=supervisor_ids or None,
                direct_expert_ids=expert_ids or None,
                response_to_id=_to_int(request.form.get("response_to_id")),
                force_new_wp=use_force_new,
            )
        except Exception as exc:
            logger.exception("new_package: register_package failed")
            flash(f"خطا در ثبت: {exc}", "danger")
            return _render_new(request.form)

        if not result["ok"]:
            flash(result.get("error", "خطا در ثبت"), "danger")
            return _render_new(request.form)

        package_id = result.get("package_id")

        # ── پیوند به موضوع‌های موجود ──
        if selected_wps and package_id:
            try:
                wp_service.link_package_to_wps(
                    package_id=package_id,
                    wp_codes=selected_wps,
                    linked_by=_uid(),
                    primary_wp=selected_wps[0],
                )
            except Exception as exc:
                logger.warning("new_package: link_package_to_wps failed: %s", exc)

        # ── اسکن‌های نامه ──
        files = _collect_files()
        saved_files = []
        file_errors = []
        if package_id and files:
            saved_files, file_errors = _save_attachments(package_id, files)
            for message in file_errors:
                flash(message, "warning")

        # ── نخستین قلم مکاتبه ──
        correspondence_id = None
        if package_id:
            try:
                corr = _maybe_correspondence(package_id)
                if corr and corr.get("ok"):
                    correspondence_id = corr.get("id")
                    if saved_files:
                        _attach_correspondence(saved_files, correspondence_id)
                elif corr and corr.get("error"):
                    flash(corr["error"], "warning")
            except Exception as exc:
                logger.warning("new_package: correspondence failed: %s", exc)

        # ── مهلت پاسخ ──
        try:
            if package_id:
                wp_sla_service.recalculate_sla(package_id, actor_id=_uid())
        except Exception as exc:
            logger.warning("new_package: recalculate_sla failed: %s", exc)

        message = (
            f"سند با کد {result['dfc_code']} در پکیج "
            f"{result['work_package_code']} ثبت شد."
        )
        if saved_files:
            message += f" ({len(saved_files)} فایل پیوست شد)"
        flash(message, "success")

        if package_id:
            return redirect(f"/work-package/{package_id}")
        return redirect("/work-package/")

    return render_template(
        "work_package/new.html",
        draft={},
        reply_to=_reply_target(),
        **_choices(),
    )


def _attach_correspondence(saved_files, correspondence_id):
    """پیوست‌های همان ثبت را به قلم مکاتبه گره می‌زند."""
    if not correspondence_id:
        return
    connection = get_connection()
    try:
        for info in saved_files:
            connection.execute(
                "UPDATE document_package_attachments SET correspondence_id = ? "
                "WHERE id = ?",
                (correspondence_id, info["id"]),
            )
        connection.commit()
    except Exception:  # noqa: BLE001
        logger.debug("_attach_correspondence skipped", exc_info=True)
    finally:
        connection.close()


