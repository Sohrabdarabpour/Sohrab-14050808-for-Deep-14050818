"""تبدیل پیوست‌های اداری به HTML برای پیش‌نمایش در مرورگر.

مرورگرها PDF، تصویر، ویدیو، صدا و متن ساده را خودشان نشان می‌دهند؛ اما
``docx``/``xlsx``/``pptx`` را نه. چون در محیط استقرار نه LibreOffice هست و نه
``python-docx``، این ماژول قالب‌های OOXML را مستقیم و فقط با کتابخانهٔ
استاندارد می‌خواند:

* هر سه قالب در واقع یک آرشیو ZIP از فایل‌های XML هستند
  (``zipfile`` + ``xml.etree.ElementTree``).
* برای ``xlsx`` اگر ``openpyxl`` موجود باشد از آن استفاده می‌شود (سریع‌تر و
  دقیق‌تر)، وگرنه مسیر XML خام.

خروجی یک صفحهٔ HTML مستقل و خوانا است که داخل ``<iframe>`` مودال نمایش داده
می‌شود. پیش از بازگرداندن، HTML با ``services.ai.sanitizer`` پاک‌سازی می‌شود
تا محتوای فایل هرگز نتواند اسکریپت اجرا کند.
"""

from __future__ import annotations

import logging
import os
import zipfile
from html import escape
from xml.etree import ElementTree

from config import Config

logger = logging.getLogger(__name__)

#: حجم بیشینهٔ فایل XML داخلی که باز می‌کنیم (دفاع در برابر zip bomb)
MAX_INNER_BYTES = 25 * 1024 * 1024

#: حجم بیشینهٔ HTML خروجی
MAX_OUTPUT_CHARS = 900_000

#: سقف ردیف/ستون در جدول‌های اکسل
MAX_SHEET_ROWS = 400
MAX_SHEET_COLS = 40

#: حداکثر تعداد بلوک (پاراگراف/جدول) که از یک سند استخراج می‌شود
MAX_BLOCKS = 4000

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
S_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

_W = "{%s}" % W_NS
_A = "{%s}" % A_NS
_S = "{%s}" % S_NS

#: انواعی که در سمت سرور به HTML تبدیل می‌شوند
CONVERTIBLE_EXTS = frozenset({"docx", "xlsx", "xlsm", "pptx"})

#: انواعی که مرورگر بومی نمایش می‌دهد
NATIVE_EXTS = frozenset({
    "pdf", "txt", "csv", "json", "xml", "log", "md", "ini", "yml", "yaml",
    "jpg", "jpeg", "jfif", "png", "gif", "bmp", "webp", "svg", "tiff", "tif",
    "mp4", "webm", "mov", "m4a",
    "mp3", "wav", "ogg",
})

TEXT_EXTS = frozenset({"txt", "csv", "json", "xml", "log", "md", "ini", "yml", "yaml"})

#: پسوندهای مجاز که این سرویس نمی‌تواند پیش‌نمایش کند (بایگانی، CAD، ایمیل…)
NON_PREVIEWABLE_EXTS = frozenset({
    "zip", "rar", "7z", "tar", "gz", "dwg", "dxf", "step", "stp", "iges",
    "igs", "rvt", "ifc", "mpp", "vsd", "vsdx", "msg", "eml", "djvu",
    "doc", "xls", "ppt", "docm", "pptm", "rtf", "odt", "ods",
    "heic", "heif", "avi", "mkv", "mpg", "mpeg", "aac",
})

#: پسوندهایی که UI باید دکمهٔ پیش‌نمایش را برایشان نشان دهد.
#: از ``Config.PREVIEWABLE_EXTENSIONS`` مشتق می‌شود تا دو فهرست هرگز از هم
#: جدا نشوند؛ سپس با آنچه این ماژول واقعاً پشتیبانی می‌کند تلاقی می‌گیرد.
def previewable_exts() -> frozenset[str]:
    configured = frozenset(
        getattr(Config, "PREVIEWABLE_EXTENSIONS", frozenset()) or frozenset()
    )
    supported = CONVERTIBLE_EXTS | NATIVE_EXTS | TEXT_EXTS
    merged = (configured | supported) - NON_PREVIEWABLE_EXTS
    return frozenset(merged)


def _ext(filename: str) -> str:
    if not filename or "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def preview_kind(filename: str, mime: str | None = None) -> str:
    """نوع پیش‌نمایش: image | video | audio | pdf | office | text | none."""
    ext = _ext(filename)
    mime = (mime or "").lower()

    if ext in {"jpg", "jpeg", "jfif", "png", "gif", "bmp", "webp", "svg",
               "tiff", "tif"} or mime.startswith("image/"):
        return "image"
    if ext in {"mp4", "webm", "mov", "m4a", "mkv", "avi"} or mime.startswith("video/"):
        return "video"
    if ext in {"mp3", "wav", "ogg", "aac"} or mime.startswith("audio/"):
        return "audio"
    if ext == "pdf" or mime == "application/pdf":
        return "pdf"
    if ext in CONVERTIBLE_EXTS:
        return "office"
    if ext in TEXT_EXTS or mime.startswith("text/"):
        return "text"
    return "none"


def can_preview(filename: str, mime: str | None = None) -> bool:
    return preview_kind(filename, mime) != "none"


# ============================================================
# ★ ابزارهای مشترک
# ============================================================
def _read_inner(zf: zipfile.ZipFile, name: str) -> bytes | None:
    """خواندن یک عضو ZIP با سقف حجم."""
    try:
        info = zf.getinfo(name)
    except KeyError:
        return None
    if info.file_size > MAX_INNER_BYTES:
        raise ValueError("حجم محتوای داخلی فایل بیش از حد مجاز است")
    with zf.open(info) as handle:
        return handle.read(MAX_INNER_BYTES)


def _decode_text(raw: bytes) -> str:
    """حدس کدگذاری متن؛ cp1256 برای فایل‌های قدیمی فارسی."""
    for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            return raw.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode("utf-8", "replace")


def _is_rtl(text: str) -> bool:
    """تشخیص متن راست‌به‌چپ بر پایهٔ بازهٔ یونیکد فارسی/عربی."""
    for ch in text:
        code = ord(ch)
        if 0x0600 <= code <= 0x06FF or 0xFB50 <= code <= 0xFDFF or 0xFE70 <= code <= 0xFEFF:
            return True
        if ch.isalpha():
            return False
    return True


# ============================================================
# ★ DOCX
# ============================================================
def _docx_runs_text(paragraph) -> str:
    """متن یک پاراگراف با حفظ بولد/ایتالیک."""
    parts = []
    for run in paragraph.findall(f"{_W}r"):
        chunk = "".join(t.text or "" for t in run.findall(f"{_W}t"))
        if not chunk:
            # شکست خط درون پاراگراف
            if run.find(f"{_W}br") is not None:
                parts.append("<br>")
            continue
        rpr = run.find(f"{_W}rPr")
        bold = italic = underline = False
        if rpr is not None:
            bold = rpr.find(f"{_W}b") is not None
            italic = rpr.find(f"{_W}i") is not None
            underline = rpr.find(f"{_W}u") is not None

        piece = escape(chunk, quote=False)
        if bold:
            piece = f"<strong>{piece}</strong>"
        if italic:
            piece = f"<em>{piece}</em>"
        if underline:
            piece = f"<u>{piece}</u>"
        parts.append(piece)

    text = "".join(parts)
    if not text.strip():
        return ""
    return text


def _docx_style_name(paragraph) -> str:
    pr = paragraph.find(f"{_W}pPr")
    if pr is None:
        return ""
    style = pr.find(f"{_W}pStyle")
    if style is None:
        return ""
    return (style.get(f"{_W}val") or "").lower()


def _docx_table_html(table) -> str:
    rows = []
    for tr in table.findall(f"{_W}tr")[:MAX_SHEET_ROWS]:
        cells = []
        for tc in tr.findall(f"{_W}tc"):
            inner = []
            for p in tc.findall(f"{_W}p"):
                text = _docx_runs_text(p)
                if text:
                    inner.append(text)
            cells.append("<td>%s</td>" % "<br>".join(inner))
        if cells:
            rows.append("<tr>%s</tr>" % "".join(cells))
    if not rows:
        return ""
    return "<table>%s</table>" % "".join(rows)


def _convert_docx(filepath: str) -> str:
    with zipfile.ZipFile(filepath) as zf:
        raw = _read_inner(zf, "word/document.xml")
    if raw is None:
        raise ValueError("فایل document.xml در سند پیدا نشد")

    root = ElementTree.fromstring(raw)
    body = root.find(f"{_W}body")
    if body is None:
        raise ValueError("بدنهٔ سند خوانده نشد")

    blocks = []
    for child in body:
        if child.tag == f"{_W}p":
            text = _docx_runs_text(child)
            if not text:
                continue
            style = _docx_style_name(child)
            if style.startswith("heading") or style in {"title", "subtitle"}:
                level = "h2" if style in {"title", "subtitle"} else "h3"
                blocks.append(f"<{level}>{text}</{level}>")
            else:
                blocks.append(f"<p>{text}</p>")
        elif child.tag == f"{_W}tbl":
            table = _docx_table_html(child)
            if table:
                blocks.append(table)
        if len(blocks) >= MAX_BLOCKS:
            blocks.append("<p class='wnote'>… ادامهٔ سند نمایش داده نشد.</p>")
            break

    if not blocks:
        raise ValueError("سند متنی برای نمایش ندارد")
    return "\n".join(blocks)


# ============================================================
# ★ XLSX
# ============================================================
def _convert_xlsx_openpyxl(filepath: str) -> str:
    import openpyxl

    workbook = openpyxl.load_workbook(
        filepath, read_only=True, data_only=True
    )
    try:
        parts = []
        for sheet in workbook.worksheets[:10]:
            rows = []
            for row in sheet.iter_rows(
                max_row=MAX_SHEET_ROWS, max_col=MAX_SHEET_COLS, values_only=True
            ):
                values = list(row)
                # حذف ستون‌های خالی انتهایی هر ردیف تا جدول باریک بماند
                while values and values[-1] is None:
                    values.pop()
                if not values:
                    continue
                cells = []
                for value in values:
                    if value is None:
                        cells.append("<td></td>")
                    else:
                        cells.append("<td>%s</td>" % escape(str(value), quote=False))
                rows.append("<tr>%s</tr>" % "".join(cells))
            title = escape(sheet.title or "Sheet", quote=False)
            if rows:
                parts.append(
                    f"<h3 class='sheet'>{title}</h3>"
                    f"<table>{''.join(rows)}</table>"
                )
            else:
                parts.append(
                    f"<h3 class='sheet'>{title}</h3>"
                    "<p class='wnote'>این برگه خالی است.</p>"
                )
        if not parts:
            raise ValueError("کاربرگ خالی است")
        return "\n".join(parts)
    finally:
        workbook.close()


def _convert_xlsx_raw(filepath: str) -> str:
    """مسیر پشتیبان: خواندن مستقیم XML اکسل وقتی openpyxl نیست."""
    with zipfile.ZipFile(filepath) as zf:
        shared = []
        shared_raw = _read_inner(zf, "xl/sharedStrings.xml")
        if shared_raw:
            sroot = ElementTree.fromstring(shared_raw)
            for si in sroot.findall(f"{_S}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{_S}t")))

        names = [n for n in zf.namelist() if n.startswith("xl/worksheets/sheet")]
        names.sort()
        parts = []
        for index, name in enumerate(names[:10], start=1):
            raw = _read_inner(zf, name)
            if not raw:
                continue
            sroot = ElementTree.fromstring(raw)
            rows = []
            for row in sroot.iter(f"{_S}row"):
                cells = []
                for cell in row.findall(f"{_S}c"):
                    ctype = cell.get("t")
                    value_el = cell.find(f"{_S}v")
                    text = ""
                    if ctype == "s" and value_el is not None:
                        try:
                            text = shared[int(value_el.text)]
                        except (ValueError, IndexError):
                            text = ""
                    elif ctype == "inlineStr":
                        text = "".join(
                            t.text or "" for t in cell.iter(f"{_S}t")
                        )
                    elif value_el is not None:
                        text = value_el.text or ""
                    cells.append("<td>%s</td>" % escape(text, quote=False))
                if cells:
                    rows.append("<tr>%s</tr>" % "".join(cells))
                if len(rows) >= MAX_SHEET_ROWS:
                    break
            if rows:
                parts.append(
                    f"<h3 class='sheet'>برگه {index}</h3>"
                    f"<table>{''.join(rows)}</table>"
                )
        if not parts:
            raise ValueError("کاربرگ خالی است")
        return "\n".join(parts)


def _convert_xlsx(filepath: str) -> str:
    try:
        return _convert_xlsx_openpyxl(filepath)
    except ImportError:
        return _convert_xlsx_raw(filepath)


# ============================================================
# ★ PPTX
# ============================================================
def _convert_pptx(filepath: str) -> str:
    with zipfile.ZipFile(filepath) as zf:
        slides = [n for n in zf.namelist() if n.startswith("ppt/slides/slide")]
        slides.sort(key=lambda n: int("".join(c for c in n if c.isdigit()) or 0))
        parts = []
        for number, name in enumerate(slides[:60], start=1):
            raw = _read_inner(zf, name)
            if not raw:
                continue
            root = ElementTree.fromstring(raw)
            lines = []
            for paragraph in root.iter(f"{_A}p"):
                text = "".join(t.text or "" for t in paragraph.iter(f"{_A}t"))
                if text.strip():
                    lines.append(escape(text, quote=False))
            if lines:
                parts.append(
                    f"<section class='slide'><h3>اسلاید {number}</h3>"
                    + "".join(f"<p>{line}</p>" for line in lines)
                    + "</section>"
                )
        if not parts:
            raise ValueError("اسلاید متنی برای نمایش پیدا نشد")
        return "\n".join(parts)


# ============================================================
# ★ HTML نهایی
# ============================================================
_PAGE_CSS = """
*,*::before,*::after{box-sizing:border-box}
html,body{margin:0;padding:0;background:#f5f6f8}
body{
  font-family:"Vazirmatn","IRANSans","Segoe UI",Tahoma,sans-serif;
  font-size:14px;line-height:1.9;color:#25303b;
  padding:18px 20px 40px;
}
/* جهت متن از dir روی <html> ارث می‌رسد (سند فارسی rtl، سند لاتین ltr) */
html[dir="rtl"] body{font-family:"Vazirmatn","IRANSans","Segoe UI",Tahoma,sans-serif}
html[dir="ltr"] body{font-family:"Segoe UI","Calibri",Tahoma,sans-serif}
.doc{max-width:1000px;margin:0 auto;background:#fff;border-radius:12px;
  box-shadow:0 2px 14px rgba(16,32,48,.09);padding:26px 30px 34px}
h1{font-size:1.15rem;margin:0 0 4px;color:#0f2b40;font-weight:700}
.meta{font-size:.78rem;color:#7b8794;border-bottom:1px solid #e6eaee;
  padding-bottom:10px;margin-bottom:18px}
h2{font-size:1.05rem;margin:20px 0 8px;color:#123c56}
h3{font-size:.95rem;margin:18px 0 6px;color:#123c56}
p{margin:0 0 10px;text-align:justify}
table{border-collapse:collapse;width:100%;margin:12px 0 18px;
  font-size:.85rem;display:block;overflow-x:auto}
th,td{border:1px solid #dde3e9;padding:6px 9px;text-align:start;
  vertical-align:top;white-space:pre-wrap;word-break:break-word}
thead th{background:#f2f6f9;font-weight:700}
tbody tr:nth-child(even){background:#fafbfc}
h3.sheet{background:#eef4f8;border-inline-start:4px solid #3d8499;
  padding:7px 11px;border-radius:4px;margin-top:24px}
pre{margin:0;white-space:pre-wrap;word-break:break-word;
  font-family:"Consolas","Courier New",monospace;font-size:.82rem;
  line-height:1.75;direction:ltr;text-align:left;background:#fafbfc;
  border:1px solid #e6eaee;border-radius:8px;padding:14px 16px}
.slide{border:1px solid #e6eaee;border-radius:10px;padding:12px 18px;
  margin-bottom:14px;background:#fcfdfe}
.wnote{color:#8b98a5;font-size:.82rem;font-style:italic}
.wrap-text{text-align:start}
.err{max-width:640px;margin:60px auto;background:#fff;border-radius:12px;
  border:1px solid #f0d7d7;padding:32px;text-align:center}
.err i{font-size:2.6rem;color:#d64545}
.err h2{margin:14px 0 6px;color:#b93a3a;font-size:1rem}
.err p{color:#7b8794;font-size:.85rem}
"""


def _page(title: str, meta: str, inner: str, *, rtl: bool = True) -> str:
    lang = "fa" if rtl else "en"
    direction = "rtl" if rtl else "ltr"
    return f"""<!DOCTYPE html>
<html lang="{lang}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title, quote=False)}</title>
<style>{_PAGE_CSS}</style>
</head>
<body>
<div class="doc">
  <h1>{escape(title, quote=False)}</h1>
  <div class="meta">{escape(meta, quote=False)}</div>
  {inner}
</div>
</body>
</html>"""


def error_page(message: str, download_url: str = "") -> str:
    """صفحهٔ خطای خوانا داخل همان iframe."""
    link = ""
    if download_url:
        link = (
            f'<p><a href="{escape(download_url)}" '
            'style="display:inline-block;margin-top:8px;padding:8px 20px;'
            'background:#2f7d95;color:#fff;border-radius:8px;'
            'text-decoration:none;font-size:.85rem">دانلود فایل اصلی</a></p>'
        )
    inner = (
        '<div class="err">'
        "<h2>پیش‌نمایش ممکن نشد</h2>"
        f"<p>{escape(message, quote=False)}</p>"
        f"{link}</div>"
    )
    return _page("پیش‌نمایش", "", inner)


def render_attachment_html(
    attachment: dict, *, download_url: str = ""
) -> str | None:
    """
    تبدیل پیوست به یک صفحهٔ HTML کامل.

    Returns:
        HTML آماده برای ``<iframe>`` — یا ``None`` اگر نوع فایل پشتیبانی نشود.
    """
    original = attachment.get("original_name") or ""
    filepath = attachment.get("_filepath") or ""
    ext = _ext(original)
    kind = preview_kind(original, attachment.get("mime"))

    title = original or "پیش‌نمایش"
    size = attachment.get("size_human") or ""
    meta = " • ".join(x for x in (ext.upper() if ext else "", size) if x)

    try:
        if kind == "text":
            with open(filepath, "rb") as handle:
                raw = handle.read(2_000_000)
            text = _decode_text(raw)
            if len(raw) >= 2_000_000:
                text += "\n\n… فایل بزرگ‌تر از حد نمایش است."
            inner = "<pre>%s</pre>" % escape(text, quote=False)
            return _page(title, meta, inner, rtl=False)

        if ext in CONVERTIBLE_EXTS:
            if ext == "docx":
                inner = _convert_docx(filepath)
            elif ext == "pptx":
                inner = _convert_pptx(filepath)
            else:
                inner = _convert_xlsx(filepath)

            if len(inner) > MAX_OUTPUT_CHARS:
                inner = inner[:MAX_OUTPUT_CHARS] + (
                    "<p class='wnote'>… بخشی از محتوا برای سرعت نمایش حذف شد.</p>"
                )
            # مارک‌آپ این‌جا کاملاً سمت سرور ساخته می‌شود و هر متن با
            # ``html.escape`` فرار کرده است؛ پس هیچ گره اجرایی وارد خروجی
            # نمی‌شود و نیازی به پاک‌ساز عمومی (که تگ‌های h1..h6 و pre را
            # حذف می‌کند) نیست.
            return _page(title, meta, inner, rtl=_is_rtl(inner))

        return None
    except zipfile.BadZipFile:
        logger.warning("preview: فایل ZIP معیوب %s", filepath)
        return error_page("فایل آسیب‌دیده یا با پسوند نادرست ذخیره شده است.",
                          download_url)
    except ElementTree.ParseError:
        logger.warning("preview: XML نامعتبر %s", filepath)
        return error_page("ساختار داخلی فایل قابل خواندن نیست.", download_url)
    except ValueError as exc:
        return error_page(str(exc), download_url)
    except OSError:
        logger.warning("preview: خطای دسترسی %s", filepath)
        return error_page("فایل روی سرور قابل خواندن نیست.", download_url)
    except Exception:  # noqa: BLE001 - پیش‌نمایش نباید هرگز صفحه را بشکند
        logger.exception("preview: خطای پیش‌بینی‌نشده %s", filepath)
        return error_page("خطای پیش‌بینی‌نشده در تبدیل فایل.", download_url)
