"""فرم‌های مدیریت کاربران.

★ نقش‌ها دیگر به‌صورت ثابت در کد نوشته نمی‌شوند؛ از جدول `roles` خوانده
می‌شوند تا هر نقشی که در صفحه‌ی «تعریف نقش» ساخته شود، بلافاصله در فرم
کاربر هم قابل انتخاب باشد.
"""

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, BooleanField
from wtforms.validators import DataRequired, Length, Optional

from services.roles import role_service

# ★ نقش پیش‌فرض اگر جدول نقش‌ها خالی باشد
FALLBACK_ROLES = [
    ("expert", "کارشناس"),
    ("supervisor", "سرپرست"),
    ("manager", "مدیر"),
    ("admin", "مدیر نرم افزار"),
]

GENDER_CHOICES = [
    ("male", "آقا"),
    ("female", "خانم"),
]


def role_choices(include_empty=False):
    """گزینه‌های کشویی نقش — از جدول `roles`."""
    try:
        roles = role_service.list_roles(only_active=True)
    except Exception:
        roles = []

    choices = [(r["code"], r["title"]) for r in roles] or list(FALLBACK_ROLES)

    if include_empty:
        choices.insert(0, ("", "— فقط نقش‌های تخصیص‌یافته —"))

    return choices


def role_id_choices(include_empty=False):
    """گزینه‌های کشویی نقش بر اساس شناسه (برای فرم نقش اصلی)."""
    try:
        roles = role_service.list_roles(only_active=True)
    except Exception:
        roles = []

    choices = [(r["id"], r["title"]) for r in roles]

    if include_empty:
        choices.insert(0, (0, "— هیچ‌کدام —"))

    return choices


class UserForm(FlaskForm):
    username = StringField(
        "نام کاربری",
        validators=[DataRequired(), Length(min=3, max=50)]
    )
    password = PasswordField(
        "رمز عبور",
        validators=[Optional(), Length(min=4, max=100)]
    )
    full_name = StringField(
        "نام و نام خانوادگی",
        validators=[DataRequired(), Length(min=2, max=100)]
    )
    role = SelectField(
        "نقش",
        choices=FALLBACK_ROLES,
        validators=[DataRequired()]
    )
    department_id = SelectField(
        "دپارتمان",
        coerce=int,
        choices=[(0, "بدون دپارتمان")],
        validators=[Optional()]
    )

    # ★ فیلدهای جدید
    gender = SelectField(
        "جنسیت",
        choices=GENDER_CHOICES,
        validators=[Optional()]
    )
    is_active = BooleanField(
        "کاربر فعال باشد",
        default=True
    )

    submit = SubmitField("ذخیره")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # ★ نقش‌ها را در زمان ساخت فرم از دیتابیس می‌خوانیم
        self.role.choices = role_choices()


class UserRoleForm(FlaskForm):
    role = SelectField(
        "نقش",
        choices=FALLBACK_ROLES,
        validators=[DataRequired()]
    )
    submit = SubmitField("ذخیره نقش")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.role.choices = role_choices()
