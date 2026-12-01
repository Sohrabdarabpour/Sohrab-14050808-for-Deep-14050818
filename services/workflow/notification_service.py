"""
سرویس اعلان‌ها — مدل رویدادمحور

هر اعلان یک «رویداد» است که به یکی از موجودیت‌های مدل جدید وصل می‌شود:

    category = assignment  → assignment_id (ارجاع پکیج)
    category = alarm       → alarm_id      (هشدار پکیج)
    category = package     → document_id   (رویداد روی خود پکیج)
    category = system      → بدون اتصال

★ یادداشت‌های گردش‌کار اعلان ندارند: رویدادهای یادداشت فقط در خود کارتابل و
صفحه‌ی یادداشت دیده می‌شوند، نه در مرکز اعلان‌ها.

قواعد طراحی:
  * هیچ اعلانی بدون `user_id` ساخته نمی‌شود.
  * لینک مقصد فقط در `resolve_link()` تعیین می‌شود — تنها یک منبع حقیقت.
  * شناسه‌ی سند همیشه شناسه‌ی `document_packages.id` است.
"""
import logging

from database.repositories.notifications import (
    create_notification,
    get_user_notifications,
    get_notification,
    count_user_notifications,
    get_unread_notifications_count,
    mark_notification_read,
    mark_notification_unread,
    mark_all_notifications_read,
    dismiss_notification,
)
from database.repositories.documents import get_document
from helpers.date_helper import DateHelper


logger = logging.getLogger(__name__)


# ============================================================
# ★ دسته‌های رویداد — تنها منبع حقیقت
# ============================================================
CATEGORIES = {
    "assignment": {
        "label": "ارجاع‌ها",
        "icon": "fa-solid fa-share-nodes",
        "color": "#7c5cbf",
    },
    "alarm": {
        "label": "هشدارها",
        "icon": "fa-solid fa-triangle-exclamation",
        "color": "#e0a020",
    },
    "package": {
        "label": "پکیج‌ها",
        "icon": "fa-solid fa-file-circle-check",
        "color": "#1b698b",
    },
    "system": {
        "label": "سیستمی",
        "icon": "fa-solid fa-gear",
        "color": "#6b7280",
    },
}

DEFAULT_CATEGORY = "system"

# نوع ظاهری مجاز — برای کلاس‌های رنگ در قالب‌ها
NOTIFICATION_TYPES = ("info", "success", "warning", "danger")


class NotificationService:
    """سرویس اعلان‌ها — فقط از مدل جدید تغذیه می‌شود."""

    CATEGORIES = CATEGORIES
    TYPES = NOTIFICATION_TYPES

    # ============================================================
    # ★ ایجاد رویداد
    # ============================================================
    @staticmethod
    def emit(
        user_id,
        title,
        message=None,
        *,
        category=None,
        document_id=None,
        assignment_id=None,
        alarm_id=None,
        link=None,
        notification_type="info",
    ):
        """
        ثبت یک اعلان.

        `document_id` باید شناسه‌ی پکیج سند باشد؛ اگر شناسه‌ی قدیمی داده شود
        به پکیج متناظر تبدیل می‌شود.

        ★ اعلان یادداشت پذیرفته نمی‌شود: یادداشت‌ها در کارتابل خودشان
        دیده می‌شوند و مرکز اعلان‌ها را اشغال نمی‌کنند.
        """
        if not user_id or not title:
            return None

        # ★ دسته از نوع اتصال استنتاج می‌شود — نه از متن عنوان
        if category is None:
            if alarm_id:
                category = "alarm"
            elif assignment_id:
                category = "assignment"
            elif document_id:
                category = "package"
            else:
                category = DEFAULT_CATEGORY

        if category not in CATEGORIES:
            category = DEFAULT_CATEGORY

        if notification_type not in NOTIFICATION_TYPES:
            notification_type = "info"

        # ★ شناسه‌ی سند همیشه پکیج است
        package_id = None
        if document_id:
            package = get_document(document_id) or {}
            package_id = package.get("id")

        if not link:
            link = NotificationService._derive_link(
                assignment_id=assignment_id,
                package_id=package_id,
                alarm_id=alarm_id,
            )

        try:
            return create_notification(
                user_id=user_id,
                title=title,
                message=message,
                link=link,
                notification_type=notification_type,
                category=category,
                document_id=package_id,
                assignment_id=assignment_id,
                alarm_id=alarm_id,
            )
        except Exception as exc:  # noqa: BLE001 — اعلان نباید عملیات اصلی را بشکند
            logger.warning("ثبت اعلان ناموفق (کاربر %s): %s", user_id, exc)
            return None

    # سازگاری با فراخوانی‌های موجود
    create = emit

    # ============================================================
    # ★ تعیین مقصد — تنها منبع حقیقت برای لینک
    # ============================================================
    @staticmethod
    def _derive_link(*, assignment_id=None, package_id=None, alarm_id=None):
        """ساخت لینک مقصد بر اساس نوع اتصال."""
        if assignment_id:
            return "/inbox/"
        if package_id:
            return "/work-package/%s" % package_id
        if alarm_id:
            return "/work-package/alarms"
        return None

    @staticmethod
    def resolve_link(notification):
        """
        مقصد نهایی کلیک روی اعلان.

        ابتدا لینک ذخیره‌شده (اگر به دستیار اشاره نکند)، سپس اتصال‌های
        مدل جدید، و در نهایت صفحه‌ی فهرست اعلان‌ها.
        """
        if not notification:
            return "/notifications/"

        link = notification.get("link") or ""
        if link and "/assistant" not in link:
            return link

        if notification.get("package_id"):
            return "/work-package/%s" % notification["package_id"]
        if notification.get("assignment_id"):
            return "/inbox/"
        if notification.get("alarm_id"):
            return "/work-package/alarms"

        return "/notifications/"

    # ============================================================
    # ★ خواندن
    # ============================================================
    @staticmethod
    def list_for_user(user_id, unread_only=False, limit=50, offset=0, category=None):
        """
        فهرست اعلان‌های کاربر، جدیدترین اول.

        `category` اختیاری است و در صورت تعیین فقط همان دسته برگردانده می‌شود.
        """
        if not user_id:
            return []

        rows = get_user_notifications(
            user_id=user_id,
            unread_only=unread_only,
            limit=limit,
            offset=offset,
            category=category,
        )
        return [NotificationService._decorate(n) for n in rows]

    @staticmethod
    def get_unread_count(user_id):
        if not user_id:
            return 0
        return get_unread_notifications_count(user_id)

    @staticmethod
    def get_total_count(user_id, unread_only=False):
        if not user_id:
            return 0
        return count_user_notifications(user_id, unread_only=unread_only)

    @staticmethod
    def get_by_id(notification_id, user_id=None):
        row = get_notification(notification_id, user_id=user_id)
        return NotificationService._decorate(row) if row else None

    @staticmethod
    def get_category_counts(user_id):
        """
        آمار هر دسته برای نوار فیلتر.

        شکلی که برمی‌گردد: [{code, label, icon, color, total, unread}, ...]
        """
        if not user_id:
            return []

        defaults = [
            {
                "code": code,
                "label": meta["label"],
                "icon": meta["icon"],
                "color": meta["color"],
                "total": 0,
                "unread": 0,
            }
            for code, meta in CATEGORIES.items()
        ]

        from database.connection import get_connection

        connection = get_connection()
        try:
            rows = connection.execute("""
                SELECT category,
                       COUNT(*) AS total,
                       SUM(CASE WHEN is_read = 0 THEN 1 ELSE 0 END) AS unread
                FROM notifications
                WHERE user_id = ? AND is_dismissed = 0
                GROUP BY category
            """, (user_id,)).fetchall()
        finally:
            connection.close()

        seen = {}
        for row in rows:
            seen[row["category"] or DEFAULT_CATEGORY] = {
                "total": int(row["total"] or 0),
                "unread": int(row["unread"] or 0),
            }

        for bucket in defaults:
            stats = seen.pop(bucket["code"], None)
            if stats:
                bucket["total"] = stats["total"]
                bucket["unread"] = stats["unread"]

        # دسته‌های ناشناخته (داده‌ی قدیمی) به‌عنوان «سیستمی» گزارش می‌شوند
        if seen:
            for bucket in defaults:
                if bucket["code"] == DEFAULT_CATEGORY:
                    for stats in seen.values():
                        bucket["total"] += stats["total"]
                        bucket["unread"] += stats["unread"]

        return defaults

    # ============================================================
    # ★ علامت‌گذاری
    # ============================================================
    @staticmethod
    def mark_read(notification_id, user_id=None):
        """علامت خوانده‌شده — در صورت تعیین user_id فقط برای مالک."""
        if user_id is not None and not get_notification(notification_id, user_id=user_id):
            return False
        return mark_notification_read(notification_id)

    @staticmethod
    def mark_unread(notification_id, user_id=None):
        if user_id is not None and not get_notification(notification_id, user_id=user_id):
            return False
        return mark_notification_unread(notification_id)

    @staticmethod
    def mark_all_read(user_id, category=None):
        """همه‌ی اعلان‌های کاربر را خوانده کن — با امکان محدود کردن به یک دسته."""
        if not user_id:
            return False
        return mark_all_notifications_read(user_id, category=category)

    @staticmethod
    def dismiss(notification_id, user_id=None):
        if user_id is not None and not get_notification(notification_id, user_id=user_id):
            return False
        return dismiss_notification(notification_id)

    @staticmethod
    def mark_all_read_for_package(user_id, package_id):
        """همه‌ی اعلان‌های یک پکیج را خوانده کن."""
        if not user_id or not package_id:
            return False

        from database.connection import get_connection
        from helpers.date_helper import now_tehran_str

        connection = get_connection()
        try:
            connection.execute("""
                UPDATE notifications
                SET is_read = 1, read_at = ?
                WHERE user_id = ? AND document_id = ?
                  AND is_read = 0 AND is_dismissed = 0
            """, (now_tehran_str(), user_id, package_id))
            connection.commit()
            return True
        except Exception as exc:
            connection.rollback()
            logger.exception("خواندن اعلان‌های پکیج ناموفق: %s", exc)
            return False
        finally:
            connection.close()

    # ============================================================
    # ★ غنی‌سازی رکورد برای نمایش
    # ============================================================
    @staticmethod
    def _decorate(notif):
        """افزودن فیلدهای نمایشی به یک ردیف اعلان."""
        if not notif:
            return notif

        if not isinstance(notif, dict):
            try:
                notif = dict(notif)
            except (TypeError, ValueError):
                return notif

        created = notif.get("created_at")
        notif["created_at_jalali"] = (
            DateHelper.format_jalali_datetime(created, show_time=True) if created else ""
        )

        category = notif.get("category") or DEFAULT_CATEGORY
        meta = CATEGORIES.get(category, CATEGORIES[DEFAULT_CATEGORY])
        notif["category"] = category
        notif["category_label"] = meta["label"]
        notif["category_icon"] = meta["icon"]
        notif["category_color"] = meta["color"]

        notif["target_url"] = NotificationService.resolve_link(notif)

        return notif
