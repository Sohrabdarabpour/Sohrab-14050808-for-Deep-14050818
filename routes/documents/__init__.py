"""routes/documents — روت‌های پکیج سند (اسناد).

ترتیب import مهم است:
1. ``bp`` → documents_bp ساخته می‌شود
2. ماژول‌های زیرمجموعه روت‌های خود را روی همان documents_bp ثبت می‌کنند
"""

from .bp import documents_bp

from . import archive_routes         # noqa: F401
from . import attachment_routes       # noqa: F401
from . import assignment_routes      # noqa: F401
from . import package_routes         # noqa: F401
from . import reference_routes       # noqa: F401
from . import completion_routes      # noqa: F401


__all__ = ["documents_bp"]
