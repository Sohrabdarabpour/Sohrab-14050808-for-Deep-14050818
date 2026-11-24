"""تضمین خروجی امن کنسول.

روی ویندوز، کنسول پیش‌فرض (cp1256 / cp437) نمی‌تواند حروف فارسی و ایموجی
را کدگذاری کند و هر ``print()`` با متن فارسی یک ``UnicodeEncodeError``
می‌دهد. این خطا هنگام اجرای migration داخل ``create_app()`` رخ می‌داد و
کل برنامه را از کار می‌انداخت.

راه‌حل: یک‌بار در شروع برنامه، جریان‌های استاندارد را روی UTF-8 با
``errors="replace"`` تنظیم می‌کنیم. نتیجه:

* هیچ ``print``ی برنامه را نمی‌ترکاند؛
* روی لینوکس/داکر (که از قبل UTF-8 است) هیچ تغییری رخ نمی‌دهد.

استفاده::

    from helpers.console import harden_console
    harden_console()
"""

import sys

_APPLIED = False


def _reconfigure(stream, errors: str = "replace") -> bool:
    """اگر جریان قابل تنظیم مجدد بود آن را UTF-8 می‌کند. خروجی: موفقیت."""
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is None:
        return False
    try:
        reconfigure(encoding="utf-8", errors=errors)
        return True
    except (OSError, ValueError):
        # جریان بسته یا غیرمتنی است
        return False


def _needs_fix(stream) -> bool:
    """آیا این جریان برای نوشتن متن فارسی مشکل دارد؟"""
    encoding = (getattr(stream, "encoding", None) or "").lower()
    return not encoding.startswith("utf")


def harden_console(force: bool = False) -> None:
    """جریان‌های stdout/stderr را برای نوشتن متن فارسی ایمن می‌کند.

    اجرای مکرر بی‌خطر است. با ``force=False`` فقط جریان‌هایی که
    کدگذاری‌شان UTF-8 نیست اصلاح می‌شوند.
    """
    global _APPLIED
    if _APPLIED and not force:
        return
    _APPLIED = True

    for stream in (sys.stdout, sys.stderr, sys.__stdout__, sys.__stderr__):
        if stream is None:
            continue
        if force or _needs_fix(stream):
            _reconfigure(stream)
