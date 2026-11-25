"""روت‌های تعریف نقش و تخصیص نقش به کاربران."""

from flask import (
    flash, redirect, render_template, request, session, url_for,
)

from security.decorators import (
    current_permissions, has_permission, reset_cache,
)
from security.pages import grouped_pages
from security.permissions import grouped_permissions
from services.roles import role_service

from . import roles_bp


def _uid():
    return session.get("user_id")


def _guard(permission="system.roles"):
    """بررسی ورود و مجوز؛ برمی‌گرداند پاسخ ریدایرکت یا None."""
    if not _uid():
        return redirect(url_for("auth.login"))
    if not has_permission(permission):
        flash("دسترسی غیرمجاز", "danger")
        return redirect(url_for("main.index"))
    return None


# ============================================================
# ★ تعریف نقش — فهرست
# ============================================================
@roles_bp.route("/", methods=["GET"])
def list_roles():
    guard = _guard()
    if guard:
        return guard

    roles = role_service.list_roles()
    return render_template(
        "roles/list.html",
        roles=roles,
        total_users=sum(r["user_count"] for r in roles),
        permission_groups=grouped_permissions(),
        page_groups=grouped_pages(),
    )


# ============================================================
# ★ تعریف نقش — ایجاد
# ============================================================
@roles_bp.route("/add", methods=["GET", "POST"])
def add_role():
    guard = _guard()
    if guard:
        return guard

    if request.method == "POST":
        data = _extract_form_data(request.form)
        result = role_service.create_role(data)
        if result.get("success"):
            flash("نقش با موفقیت ایجاد شد", "success")
            return redirect(url_for("roles.list_roles"))
        for msg in result.get("errors", {}).values():
            flash(msg, "danger")
        return render_template(
            "roles/form.html",
            role=data,
            mode="add",
            permission_groups=grouped_permissions(),
            page_groups=grouped_pages(data.get("pages")),
        )

    return render_template(
        "roles/form.html",
        role={"color": "#1b698b", "permissions": []},
        mode="add",
        permission_groups=grouped_permissions(),
        page_groups=grouped_pages(),
    )


# ============================================================
# ★ تعریف نقش — ویرایش
# ============================================================
@roles_bp.route("/<int:role_id>/edit", methods=["GET", "POST"])
def edit_role(role_id):
    guard = _guard()
    if guard:
        return guard

    role = role_service.get_role(role_id)
    if not role:
        flash("نقش یافت نشد", "danger")
        return redirect(url_for("roles.list_roles"))

    if request.method == "POST":
        data = _extract_form_data(request.form)
        result = role_service.update_role(role_id, data)
        if result.get("success"):
            reset_cache()
            flash("نقش با موفقیت ویرایش شد", "success")
            return redirect(url_for("roles.list_roles"))
        for msg in result.get("errors", {}).values():
            flash(msg, "danger")
        data["id"] = role_id
        data["is_system"] = role["is_system"]
        return render_template(
            "roles/form.html",
            role=data,
            mode="edit",
            permission_groups=grouped_permissions(),
            page_groups=grouped_pages(data.get("pages")),
        )

    return render_template(
        "roles/form.html",
        role=role,
        mode="edit",
        permission_groups=grouped_permissions(),
        page_groups=grouped_pages(role.get("pages")),
    )


# ============================================================
# ★ تعریف نقش — حذف و فعال/غیرفعال
# ============================================================
@roles_bp.route("/<int:role_id>/delete", methods=["POST"])
def delete_role(role_id):
    guard = _guard()
    if guard:
        return guard

    result = role_service.delete_role(role_id)
    if result.get("success"):
        flash("نقش حذف شد", "success")
    else:
        for msg in result.get("errors", {}).values():
            flash(msg, "danger")
    return redirect(url_for("roles.list_roles"))


@roles_bp.route("/<int:role_id>/toggle", methods=["POST"])
def toggle_role(role_id):
    guard = _guard()
    if guard:
        return guard

    result = role_service.toggle_role(role_id)
    if result.get("success"):
        flash("وضعیت نقش تغییر کرد", "success")
    else:
        for msg in result.get("errors", {}).values():
            flash(msg, "danger")
    return redirect(url_for("roles.list_roles"))


# ============================================================
# ★ تخصیص نقش — فهرست کاربران
# ============================================================
@roles_bp.route("/assign", methods=["GET"])
def assign_roles():
    guard = _guard()
    if guard:
        return guard

    search = request.args.get("q", "").strip()
    users = role_service.users_with_roles()
    if search:
        needle = search.lower()
        users = [
            u for u in users
            if needle in (u["full_name"] or "").lower()
            or needle in (u["username"] or "").lower()
        ]

    return render_template(
        "roles/assign.html",
        users=users,
        roles=role_service.list_roles(only_active=True),
        search=search,
    )


# ============================================================
# ★ تخصیص نقش — ذخیره برای یک کاربر
# ============================================================
@roles_bp.route("/assign/<int:user_id>", methods=["POST"])
def save_user_roles(user_id):
    guard = _guard()
    if guard:
        return guard

    role_ids = request.form.getlist("role_ids", type=int)
    primary = request.form.get("primary_role_id", type=int)

    result = role_service.set_user_roles(
        user_id, role_ids, primary_role_id=primary, assigned_by=_uid(),
    )
    if result.get("success"):
        reset_cache()
        flash("نقش‌های کاربر ذخیره شد", "success")
    else:
        for msg in result.get("errors", {}).values():
            flash(msg, "danger")

    return redirect(url_for("roles.assign_roles"))


# ============================================================
# ★ تخصیص نقش — افزودن یک نقش به چند کاربر
# ============================================================
@roles_bp.route("/assign/bulk", methods=["POST"])
def bulk_assign():
    guard = _guard()
    if guard:
        return guard

    role_id = request.form.get("role_id", type=int)
    user_ids = request.form.getlist("user_ids", type=int)

    result = role_service.assign_role_to_users(
        role_id, user_ids, assigned_by=_uid(),
    )
    if result.get("success"):
        reset_cache()
        flash(
            f"نقش به {result['added']} کاربر افزوده شد "
            f"(از {result['total']} کاربر انتخاب‌شده)",
            "success",
        )
    else:
        for msg in result.get("errors", {}).values():
            flash(msg, "danger")

    return redirect(url_for("roles.assign_roles"))


@roles_bp.route("/assign/<int:user_id>/remove/<int:role_id>", methods=["POST"])
def remove_user_role(user_id, role_id):
    guard = _guard()
    if guard:
        return guard

    role_service.remove_role_from_user(user_id, role_id)
    reset_cache()
    flash("نقش از کاربر حذف شد", "success")
    return redirect(url_for("roles.assign_roles"))


# ============================================================
# کمک‌کننده‌ها
# ============================================================
def _extract_form_data(form):
    """تبدیل فرم HTML به دیکشنری نقش."""
    return {
        "title": form.get("title", ""),
        "code": form.get("code", ""),
        "color": form.get("color", "#1b698b"),
        "description": form.get("description", ""),
        "sort_order": form.get("sort_order", 0) or 0,
        "is_active": form.get("is_active") == "1",
        "permissions": form.getlist("permissions"),
        "pages": form.getlist("pages"),
    }


def _can_manage_roles():
    """کمکی برای قالب — آیا کاربر مجاز به مدیریت نقش است؟"""
    return "system.roles" in current_permissions()


__all__ = [
    "list_roles", "add_role", "edit_role", "delete_role", "toggle_role",
    "assign_roles", "save_user_roles", "bulk_assign", "remove_user_role",
]
