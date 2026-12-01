"""تست رگرسیون: صفحهٔ مشاهدهٔ سند باید برای هر سندی رندر شود.

انگیزهٔ این تست: در قالب `work_package/view.html` عبارت `req.items` نوشته شده
بود. در Jinja، دسترسی نقطه‌ای روی یک «دیکشنری» ابتدا متد `dict.items` را
برمی‌گرداند (نه کلید `"items"`)، و چون متد قابل پیمایش نیست، هر سندی که
«درخواست نقص» داشت با `TypeError: 'builtin_function_or_method' object is not
iterable` مواجه می‌شد. این تست همان مسیر را می‌پیماید تا باگ برنگردد.

اجرا:
    pytest tests/test_wp_view.py -v
"""

import base64
import os
import re

import pytest


def _packages_with_deficiencies():
    """شناسهٔ اسنادی که درخواست نقص دارند (مسیر دقیقاً همان باگ قبلی)."""
    from database.connection import get_connection

    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT DISTINCT package_id FROM document_package_deficiencies "
            "ORDER BY package_id"
        ).fetchall()
        return [r["package_id"] for r in rows]
    finally:
        connection.close()


def _all_package_ids():
    from database.connection import get_connection

    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id FROM document_packages ORDER BY id"
        ).fetchall()
        return [r["id"] for r in rows]
    finally:
        connection.close()


def _login(client, role="admin", user_id=1):
    with client.session_transaction() as session:
        session.clear()
        session["user_id"] = user_id
        session["role"] = role
        session["full_name"] = role


@pytest.mark.parametrize("package_id", _packages_with_deficiencies())
def test_view_page_renders_for_package_with_deficiency(app_instance, package_id):
    """سندی که درخواست نقص دارد باید صفحهٔ مشاهدهٔ سالم بدهد."""
    client = app_instance.test_client()
    _login(client)

    response = client.get("/work-package/%d" % package_id)

    assert response.status_code == 200, (
        "صفحهٔ سند %d با کد %d برگشت" % (package_id, response.status_code)
    )
    body = response.get_data(as_text=True)
    # تب نواقص باید رندر شده باشد
    assert "tab-deficiencies" in body


@pytest.mark.parametrize("package_id", _all_package_ids())
def test_view_page_renders_for_every_package(app_instance, package_id):
    """هیچ سندی نباید صفحهٔ مشاهده‌اش ۵۰۰ بدهد (۴۰۳ برای بی‌دسترسی مجاز است)."""
    client = app_instance.test_client()
    _login(client)

    response = client.get("/work-package/%d" % package_id)

    assert response.status_code in (200, 403), (
        "سند %d کد غیرمنتظره %d" % (package_id, response.status_code)
    )


def test_deficiency_items_are_iterable_in_template(app_instance):
    """کلید `items` سرویس نواقص باید لیست باشد تا در قالب پیمایش شود.

    این همان ریشهٔ باگ است: Jinja برای `req.items` متد دیکشنری را می‌گیرد.
    پس در قالب باید `req['items']` نوشته شود؛ این تست تضمین می‌کند داده
    واقعاً لیست است و قالب هم از براکت استفاده می‌کند.
    """
    from services.work_package import wp_deficiency_service

    packages = _packages_with_deficiencies()
    if not packages:
        pytest.skip("هیچ سندی درخواست نقص ندارد")

    deficiencies = wp_deficiency_service.list_deficiencies(packages[0])
    assert deficiencies, "سند %d باید درخواست نقص داشته باشد" % packages[0]

    for request in deficiencies:
        assert isinstance(request["items"], list)
        for item in request["items"]:
            assert "title" in item
            assert "is_received" in item

    # هیچ قالبی نباید `req.items` بدون براکت داشته باشد
    import os

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    template_path = os.path.join(root, "templates", "work_package", "view.html")
    with open(template_path, "r", encoding="utf-8") as handle:
        body = handle.read()

    # الگوی خطرناک: نقطه‌گذاری روی دیکشنری برای کلید items
    offenders = re.findall(r"\breq\.items\b(?!\()", body)
    assert not offenders, (
        "در قالب view.html از `req.items` استفاده شده که در Jinja متد "
        "دیکشنری را برمی‌گرداند؛ باید `req['items']` نوشته شود."
    )


# ══════════════════════════════════════════════════════════════════
# پیش‌نمایش پیوست‌ها
# ══════════════════════════════════════════════════════════════════
def _all_attachments():
    """همهٔ پیوست‌ها به‌همراه نام و نوع MIME برای پارامتردهی تست."""
    from database.connection import get_connection

    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id, original_name, mime FROM document_package_attachments "
            "ORDER BY id"
        ).fetchall()
        return [(r["id"], r["original_name"], r["mime"]) for r in rows]
    finally:
        connection.close()


_ATTACHMENTS = _all_attachments()


@pytest.mark.parametrize("attachment_id,name,mime", _ATTACHMENTS)
def test_preview_endpoint_serves_bytes(app_instance, attachment_id, name, mime):
    """هر پیوست باید پیش‌نمایش ۲۰۰ با نوع محتوای درست بدهد.

    انگیزه: پیش از این، اسکریپت داده‌ی نمونه فقط «فراداده» را در پایگاه‌داده
    می‌نوشت و هیچ بایتی روی دیسک نمی‌گذاشت؛ نتیجه این بود که هر پیش‌نمایش
    ۴۰۴ می‌شد. این تست تضمین می‌کند فایل واقعاً موجود و خوانا است.
    """
    client = app_instance.test_client()
    _login(client)

    response = client.get("/work-package/attachments/%d/preview" % attachment_id)

    assert response.status_code == 200, (
        "پیش‌نمایش پیوست %d (%s) کد %d داد"
        % (attachment_id, name, response.status_code)
    )
    assert len(response.data) > 0, "پیوست %d بدنهٔ خالی برگرداند" % attachment_id
    content_type = (response.headers.get("Content-Type") or "").split(";")[0]
    assert content_type, "پیوست %d بدون Content-Type است" % attachment_id
    # هیچ‌وقت نباید به‌عنوان دانلود اجباری سرو شود
    disposition = response.headers.get("Content-Disposition") or ""
    assert not disposition.startswith("attachment"), (
        "پیش‌نمایش پیوست %d به‌جای inline با attachment سرو شد" % attachment_id
    )
    # هدرهای امنیتی iframe
    assert response.headers.get("X-Content-Type-Options") == "nosniff"


@pytest.mark.parametrize("attachment_id,name,mime", _ATTACHMENTS)
def test_attachment_file_exists_on_disk(app_instance, attachment_id, name, mime):
    """فایل فیزیکی هر پیوست باید با اندازهٔ غیرصفر موجود باشد."""
    import os

    from services.work_package import wp_attachment_service

    attachment = wp_attachment_service.get_attachment(attachment_id)
    assert attachment, "پیوست %d در پایگاه‌داده نیست" % attachment_id

    path = wp_attachment_service.absolute_path(attachment)
    assert os.path.isfile(path), "فایل پیوست %d روی دیسک نیست: %s" % (
        attachment_id, path)
    assert os.path.getsize(path) > 0, "فایل پیوست %d خالی است" % attachment_id


def test_preview_kind_covers_office_and_native(app_instance):
    """طبقه‌بندی نوع پیش‌نمایش باید پایدار باشد."""
    from services.work_package import wp_preview_service

    assert wp_preview_service.preview_kind("a.docx") == "office"
    assert wp_preview_service.preview_kind("a.xlsx") == "office"
    assert wp_preview_service.preview_kind("a.pptx") == "office"
    assert wp_preview_service.preview_kind("a.pdf") == "pdf"
    assert wp_preview_service.preview_kind("a.jpg") == "image"
    assert wp_preview_service.preview_kind("a.txt") == "text"
    # فرمت‌های بسته‌بندی‌شده پیش‌نمایش ندارند
    assert wp_preview_service.preview_kind("a.zip") == "none"
    assert wp_preview_service.preview_kind("a.rar") == "none"

    # docx/xlsx بخشی از فهرست قابل پیش‌نمایش‌اند
    previewable = wp_preview_service.previewable_exts()
    assert "docx" in previewable
    assert "xlsx" in previewable
    assert "pdf" in previewable


def test_view_page_has_preview_button_per_attachment(app_instance):
    """برای هر پیوست یک دکمهٔ پیش‌نمایش در صفحهٔ سند رندر شود."""
    from database.connection import get_connection

    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT package_id, COUNT(*) c FROM document_package_attachments "
            "GROUP BY package_id"
        ).fetchall()
        expected = {r["package_id"]: r["c"] for r in rows}
    finally:
        connection.close()

    if not expected:
        pytest.skip("هیچ پیوستی وجود ندارد")

    client = app_instance.test_client()
    _login(client)

    for package_id, count in expected.items():
        response = client.get("/work-package/%d" % package_id)
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert body.count("js-preview") == count, (
            "سند %d باید %d دکمهٔ پیش‌نمایش داشته باشد"
            % (package_id, count)
        )


def test_preview_missing_file_returns_readable_page(app_instance):
    """پیوست غایب باید صفحهٔ خوانا با لینک دانلود بدهد، نه ۵۰۰."""
    import os

    from database.connection import get_connection
    from services.work_package import wp_attachment_service

    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT a.id, a.stored_name, p.dfc_code "
            "FROM document_package_attachments a "
            "JOIN document_packages p ON p.id = a.package_id "
            "ORDER BY a.id LIMIT 1"
        ).fetchone()
    finally:
        connection.close()
    if not row:
        pytest.skip("هیچ پیوستی وجود ندارد")

    attachment = wp_attachment_service.get_attachment(row["id"])
    path = wp_attachment_service.absolute_path(attachment)
    os.rename(path, path + ".bak")
    try:
        client = app_instance.test_client()
        _login(client)
        response = client.get("/work-package/attachments/%d/preview" % row["id"])
        assert response.status_code == 404
        assert response.headers["Content-Type"].startswith("text/html")
        body = response.get_data(as_text=True)
        assert "موجود نیست" in body
        assert "/download" in body
    finally:
        os.rename(path + ".bak", path)


def test_preview_requires_authentication(app_instance):
    """بدون ورود، پیش‌نمایش باید ۴۰۱ بدهد نه محتوای فایل."""
    if not _ATTACHMENTS:
        pytest.skip("هیچ پیوستی وجود ندارد")

    client = app_instance.test_client()
    response = client.get("/work-package/attachments/%d/preview" % _ATTACHMENTS[0][0])
    assert response.status_code == 401


def test_preview_nonexistent_returns_404(app_instance):
    client = app_instance.test_client()
    _login(client)
    response = client.get("/work-package/attachments/99999999/preview")
    assert response.status_code == 404


def test_converted_office_html_is_sanitized(app_instance):
    """خروجی تبدیل آفیس نباید اسکریپت یا هندلر درون‌خطی داشته باشد."""
    from services.work_package import wp_preview_service

    office = [a for a in _ATTACHMENTS if a[1].lower().endswith((".docx", ".xlsx"))]
    if not office:
        pytest.skip("هیچ فایل آفیسی وجود ندارد")

    client = app_instance.test_client()
    _login(client)

    for attachment_id, name, mime in office[:3]:
        response = client.get("/work-package/attachments/%d/preview" % attachment_id)
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert "<script" not in html.lower(), "در %s تگ script هست" % name
        assert "onerror=" not in html.lower(), "در %s هندلر onerror هست" % name
        assert "javascript:" not in html.lower(), "در %s شمای javascript هست" % name


def test_content_disposition_keeps_utf8_name(app_instance):
    """نام فارسی فایل باید در بخش UTF-8 هدر Content-Disposition بماند.

    مسیر دانلود همیشه نام فایل را می‌فرستد. مسیر پیش‌نمایش فقط برای فایل‌هایی
    که «بایت خام» سرو می‌شوند نام لازم دارد؛ خروجی آفیس یک صفحهٔ HTML است و
    نام فایل در آن معنا ندارد.
    """
    from urllib.parse import unquote

    from services.work_package import wp_preview_service

    persian = [a for a in _ATTACHMENTS if any("\u0600" <= ch <= "\u06ff"
                                              for ch in a[1])]
    if not persian:
        pytest.skip("هیچ نام فارسی وجود ندارد")

    client = app_instance.test_client()
    _login(client)

    def _check(attachment_id, name, header, where):
        assert "filename*=UTF-8''" in header, (
            "پیوست %d در مسیر %s بخش UTF-8 ندارد: %r"
            % (attachment_id, where, header))
        encoded = header.split("filename*=UTF-8''", 1)[1]
        assert unquote(encoded) == name, (
            "نام بازیابی‌شده %r با %r یکسان نیست" % (unquote(encoded), name))
        # بخش ASCII هرگز نباید خالی/بی‌معنا باشد
        ascii_part = header.split('filename="', 1)[1].split('"', 1)[0]
        assert ascii_part.strip(), "نام ASCII در پیوست %d خالی است" % attachment_id

    for attachment_id, name, mime in persian[:5]:
        response = client.get(
            "/work-package/attachments/%d/download" % attachment_id)
        _check(attachment_id, name,
               response.headers.get("Content-Disposition") or "", "download")

        # فقط انواعی که بایت خام سرو می‌کنند هدر نام دارند
        if wp_preview_service.preview_kind(name, mime) != "office":
            response = client.get(
                "/work-package/attachments/%d/preview" % attachment_id)
            _check(attachment_id, name,
                   response.headers.get("Content-Disposition") or "", "preview")


# ============================================================
# ★ پیش‌نمایش PDF با PDF.js
# ============================================================
_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PDFJS_DIR = os.path.join(_ROOT_DIR, "static", "vendor", "pdfjs")
_VIEW_JS = os.path.join(
    _ROOT_DIR, "static", "js", "pages", "work_package", "view.js")
_VIEW_CSS = os.path.join(
    _ROOT_DIR, "static", "css", "pages", "work_package", "view.css")


def _pdf_attachments():
    """پیوست‌های PDF به‌صورت (id, name, mime) از فهرست ماژول."""
    return [
        (att_id, name or "", mime or "")
        for att_id, name, mime in _ATTACHMENTS
        if (name or "").lower().endswith(".pdf")
    ]


def _read_source(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def test_pdfjs_assets_are_vendored():
    """PDF.js باید محلی باشد تا پیش‌نمایش به اینترنت وابسته نباشد."""
    lib = os.path.join(_PDFJS_DIR, "pdf.min.js")
    worker = os.path.join(_PDFJS_DIR, "pdf.worker.min.js")

    assert os.path.isfile(lib), "pdf.min.js در vendor موجود نیست"
    assert os.path.isfile(worker), "pdf.worker.min.js در vendor موجود نیست"
    assert os.path.getsize(lib) > 100_000, "pdf.min.js غیرمعتبر/ناقص است"
    assert os.path.getsize(worker) > 100_000, "pdf.worker.min.js ناقص است"


def test_pdfjs_is_served_by_static_route(app_instance):
    """مسیر استاتیک باید کتابخانه و worker را با ۲۰۰ برگرداند."""
    client = app_instance.test_client()
    _login(client)

    for name in ("vendor/pdfjs/pdf.min.js", "vendor/pdfjs/pdf.worker.min.js"):
        response = client.get("/static/" + name)
        assert response.status_code == 200, "/static/%s -> %d" % (
            name, response.status_code)
        assert len(response.data) > 100_000, (
            "/static/%s محتوای کافی ندارد" % name)


def test_view_page_exposes_pdfjs_paths(app_instance):
    """قالب باید مسیرهای PDF.js را برای بارگذاری تنبل در اختیار JS بگذارد."""
    from database.connection import get_connection

    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT package_id FROM document_package_attachments "
            "ORDER BY id LIMIT 1"
        ).fetchone()
    finally:
        connection.close()

    if row is None:
        pytest.skip("هیچ پیوستی وجود ندارد")

    client = app_instance.test_client()
    _login(client)
    response = client.get("/work-package/%d" % row["package_id"])
    assert response.status_code == 200
    body = response.get_data(as_text=True)

    assert 'id="pdfjs-paths"' in body, "بلاک مسیرهای PDF.js در صفحه نیست"
    assert "vendor/pdfjs/pdf.min.js" in body, (
        "مسیر کتابخانه PDF.js در صفحه نیست")
    assert "vendor/pdfjs/pdf.worker.min.js" in body, (
        "مسیر worker در صفحه نیست")


def test_pdf_preview_uses_pdfjs_not_iframe():
    """PDF باید با PDF.js رندر شود، نه با iframe نمایشگر بومی مرورگر."""
    source = _read_source(_VIEW_JS)

    assert "renderPdfInModal" in source, "تابع رندر PDF.js وجود ندارد"
    assert "getDocument(" in source, "فراخوانی pdfjsLib.getDocument نیست"
    assert "GlobalWorkerOptions.workerSrc" in source, "workerSrc تنظیم نشده است"

    # شاخهٔ pdf نباید به iframe نمایشگر بومی تکیه کند
    parts = source.split("kind === 'pdf'", 1)
    assert len(parts) == 2, "شاخهٔ pdf در view.js پیدا نشد"
    assert "pdfPreviewHost" in parts[1][:400], (
        "میزبان canvas برای PDF در نظر گرفته نشده")


def test_pdf_preview_still_offers_open_in_tab():
    """حتی با رندر PDF.js، کاربر باید راه «تب جدید» و «دانلود» را داشته باشد."""
    source = _read_source(_VIEW_JS)

    assert "تب جدید" in source, "دکمهٔ تب جدید حذف شده است"
    assert "دانلود" in source, "دکمهٔ دانلود حذف شده است"


def test_pdf_preview_css_defined():
    """استایل میزبان PDF باید وجود داشته باشد تا canvas به‌درستی چیده شود."""
    source = _read_source(_VIEW_CSS)

    for selector in (".pdf-host", ".pdf-page", ".pdf-status"):
        assert selector in source, "استایل %s تعریف نشده است" % selector


def test_pdf_attachment_served_as_pdf_not_html(app_instance):
    """پاسخ preview برای PDF باید بایت PDF باشد، نه HTML خطا."""
    pdf_rows = _pdf_attachments()
    assert pdf_rows, "هیچ پیوست PDF در دادهٔ نمونه نیست"

    client = app_instance.test_client()
    _login(client)

    for attachment_id, name, _mime in pdf_rows:
        response = client.get(
            "/work-package/attachments/%d/preview" % attachment_id)
        assert response.status_code == 200, (
            "پیش‌نمایش %s -> %d" % (name, response.status_code))
        assert response.data.startswith(b"%PDF"), (
            "پیش‌نمایش %s با PDF شروع نمی‌شود" % name)
        assert response.headers["Content-Type"].startswith("application/pdf")
        assert "inline" in (response.headers.get("Content-Disposition") or "")


def test_pdf_preview_disables_mime_sniffing(app_instance):
    """nosniff لازم است تا PDF.js/مرورگر محتوا را اشتباه تفسیر نکند."""
    pdf_rows = _pdf_attachments()
    assert pdf_rows, "هیچ پیوست PDF در دادهٔ نمونه نیست"

    client = app_instance.test_client()
    _login(client)
    attachment_id, name, _mime = pdf_rows[0]

    response = client.get(
        "/work-package/attachments/%d/preview" % attachment_id)
    assert response.status_code == 200, name
    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "SAMEORIGIN"


# ------------------------------------------------------------
# ★ مسیر JSON بایت‌های PDF — دور زدن مدیر دانلود
# ------------------------------------------------------------
def test_pdf_json_route_serves_base64_bytes(app_instance):
    """مسیر JSON باید base64 بایت‌های واقعی PDF را برگرداند، نه ۲۰۴ خالی.

    مدیرهای دانلود (IDM) پاسخ‌های application/pdf را می‌قاپند و ۲۰۴ بدون
    محتوا برمی‌گردانند؛ همین باعث خالی‌ماندن مودال می‌شد. پاسخ JSON گرفته
    نمی‌شود، پس به آن تکیه می‌کنیم.
    """
    pdf_rows = _pdf_attachments()
    assert pdf_rows, "هیچ پیوست PDF در دادهٔ نمونه نیست"

    client = app_instance.test_client()
    _login(client)

    for attachment_id, name, _mime in pdf_rows[:3]:
        response = client.get(
            "/work-package/attachments/%d/pdf-data.json" % attachment_id)
        assert response.status_code == 200, (
            "pdf-data.json برای %s -> %d" % (name, response.status_code))
        assert response.headers["Content-Type"].startswith("application/json")

        payload = response.get_json()
        assert payload["ok"] is True
        assert payload["data"], "میدان data خالی است: %s" % name

        raw = base64.b64decode(payload["data"])
        assert raw.startswith(b"%PDF"), "%s بایت PDF نیست" % name
        assert len(raw) == payload["size"]


def test_pdf_renderer_prefers_json_bytes():
    """کلاینت باید بایت‌ها را از JSON بگیرد و به `data` بدهد، نه `url`.

    رگرسیون: پیش‌تر `getDocument({url})` استفاده می‌شد و IDM پاسخ را خالی
    می‌کرد. اکنون باید `_fetchPdfBytes` وجود داشته باشد و `data:` بدهد.
    """
    source = _read_source(_VIEW_JS)

    assert "_fetchPdfBytes" in source, "تابع گرفتن بایت‌ها از JSON نیست"
    assert "pdf-data.json" in source, "مسیر JSON در کلاینت فراخوانی نشده"
    assert "_base64ToBytes" in source, "تبدیل base64 به Uint8Array نیست"
    assert "{ data: bytes }" in source, (
        "بایت‌ها باید به‌صورت `data` به PDF.js داده شوند")


def test_pdfjs_rejects_base64_string():
    """مستندسازی دلیل تبدیل: PDF.js رشته‌ی base64 را نمی‌پذیرد.

    اگر دوباره کسی data-URL رشته‌ای بدهد، `InvalidPDFException` می‌گیریم —
    همان خطایی که در مرورگر واقعی دیده شد.
    """
    source = _read_source(_VIEW_JS)

    assert "data:application/pdf;base64," not in source, (
        "data-URL رشته‌ای به PDF.js داده می‌شود؛ باید Uint8Array باشد")
    assert "Uint8Array" in source


# ------------------------------------------------------------
# ★ پیش‌نیاز مودال: Bootstrap باید محلی سرو شود
# ------------------------------------------------------------
_BASE_HTML = os.path.join(_ROOT_DIR, "templates", "base.html")
_BOOTSTRAP_DIR = os.path.join(_ROOT_DIR, "static", "vendor", "bootstrap")


def test_bootstrap_assets_are_vendored():
    """Bootstrap باید محلی باشد، نه CDN.

    رگرسیون واقعی: پیش‌نمایش PDF با خطای
    ``_previewModalInstance: bootstrap is undefined`` شکسته بود، چون
    ``bootstrap.bundle.min.js`` از jsdelivr می‌آمد و در نبود اینترنت
    بارگذاری نمی‌شد. ``openPreview`` پیش از رسیدن به PDF.js می‌افتاد و
    مودال برای همیشه روی «در حال آماده‌سازی پیش‌نمایش…» می‌ماند.
    """
    js = os.path.join(_BOOTSTRAP_DIR, "bootstrap.bundle.min.js")
    css = os.path.join(_BOOTSTRAP_DIR, "bootstrap.rtl.min.css")

    assert os.path.isfile(js), "bootstrap.bundle.min.js محلی موجود نیست"
    assert os.path.isfile(css), "bootstrap.rtl.min.css محلی موجود نیست"
    assert os.path.getsize(js) > 50_000, "بستهٔ JS بوت‌استرپ ناقص است"
    assert os.path.getsize(css) > 100_000, "CSS بوت‌استرپ ناقص است"


def test_base_template_loads_bootstrap_locally(app_instance):
    """قالب پایه نباید بوت‌استرپ را از CDN بخواهد."""
    source = _read_source(_BASE_HTML)

    assert "vendor/bootstrap/bootstrap.bundle.min.js" in source, (
        "bundle بوت‌استرپ در قالب پایه ارجاع نشده است")
    assert "vendor/bootstrap/bootstrap.rtl.min.css" in source, (
        "CSS بوت‌استرپ در قالب پایه ارجاع نشده است")
    assert "cdn.jsdelivr.net/npm/bootstrap@" not in source, (
        "بوت‌استرپ هنوز از CDN بارگذاری می‌شود؛ بدون اینترنت مودال‌ها می‌شکنند")

    client = app_instance.test_client()
    _login(client)

    for name in ("vendor/bootstrap/bootstrap.bundle.min.js",
                 "vendor/bootstrap/bootstrap.rtl.min.css"):
        response = client.get("/static/" + name)
        assert response.status_code == 200, "/static/%s -> %d" % (
            name, response.status_code)
        assert len(response.data) > 50_000, (
            "/static/%s محتوای کافی ندارد" % name)


def test_no_template_depends_on_icon_cdn():
    """هیچ قالبی نباید دارایی خود را از CDN بگیرد.

    آیکون‌های گم‌شده ظاهر را می‌شکنند و — مهم‌تر — نشانهٔ همان الگوی
    «وابستگی به اینترنت» هستند که پیش‌نمایش PDF را از کار انداخت.
    """
    markers = (
        "cdn.jsdelivr.net",
        "cdnjs.cloudflare.com",
        "fonts.googleapis.com",
        "fonts.gstatic.com",
        "unpkg.com",
    )
    offenders = []
    for root, _dirs, files in os.walk(os.path.join(_ROOT_DIR, "templates")):
        for name in files:
            if not name.endswith(".html"):
                continue
            path = os.path.join(root, name)
            text = _read_source(path)
            hits = [m for m in markers if m in text]
            if hits:
                offenders.append("%s (%s)" % (
                    os.path.relpath(path, _ROOT_DIR), ", ".join(hits)))

    assert not offenders, "قالب‌های وابسته به CDN: %s" % "; ".join(sorted(offenders))


def test_preview_modal_survives_missing_bootstrap():
    """ساخت مودال باید پشتیبان داشته باشد، نه اتکای کورکورانه به Bootstrap.

    رگرسیون واقعی: ``new bootstrap.Modal(el)`` وقتی بستهٔ Bootstrap
    بارگذاری نمی‌شد استثنا می‌داد و ``openPreview`` پیش از رسیدن به PDF.js
    می‌مرد. حالا باید ابتدا وجود ``window.bootstrap.Modal`` بررسی شود و
    در نبود آن یک مودال دستی ساخته شود.
    """
    source = _read_source(_VIEW_JS)

    # فقط خطوط کد سنجیده می‌شوند؛ توضیحات و docstring‌ها دربارهٔ همان
    # رگرسیون حرف می‌زنند و نباید تست را نقض کنند.
    code_lines = []
    in_block = False
    for line in source.splitlines():
        stripped = line.strip()
        if in_block:
            if "*/" in stripped:
                in_block = False
            continue
        if stripped.startswith("/*"):
            if "*/" not in stripped:
                in_block = True
            continue
        if stripped.startswith("//"):
            continue
        code_lines.append(line)
    code = "\n".join(code_lines)

    assert "new bootstrap.Modal(el)" not in code, (
        "فراخوانی مستقیم و بی‌محافظ Bootstrap.Modal باقی مانده است")
    assert "window.bootstrap" in code, (
        "وجود Bootstrap پیش از استفاده بررسی نمی‌شود")
    assert "typeof Modal === 'function'" in code or (
        "typeof Modal === \"function\"" in code), (
        "بررسی نوع سازندهٔ Modal انجام نمی‌شود")

    # پشتیبان باید مودال را واقعاً نشان دهد، نه اینکه بی‌صدا رد شود.
    assert "modal-open" in code, "کلاس modal-open برای حالت پشتیبان نیست"
    assert "modal-backdrop" in code, "پس‌زمینهٔ مودال در حالت پشتیبان نیست"
    assert "data-bs-dismiss" in code, (
        "دکمه‌های بستن در حالت پشتیبان به بستن وصل نشده‌اند")


def test_vendored_assets_are_served(app_instance):
    """همهٔ دارایی‌های محلی‌شده باید از مسیر استاتیک با ۲۰۰ سرو شوند."""
    client = app_instance.test_client()
    _login(client)

    expected = {
        "vendor/bootstrap/bootstrap.bundle.min.js": 50_000,
        "vendor/bootstrap/bootstrap.rtl.min.css": 100_000,
        "vendor/bootstrap-icons/bootstrap-icons.min.css": 50_000,
        "vendor/fontawesome/css/all.min.css": 50_000,
        "vendor/vazirmatn/vazirmatn.css": 500,
        "vendor/chartjs/chart.umd.min.js": 100_000,
        "vendor/pdfjs/pdf.min.js": 100_000,
        "vendor/pdfjs/pdf.worker.min.js": 100_000,
    }

    for name, minimum in expected.items():
        response = client.get("/static/" + name)
        assert response.status_code == 200, "/static/%s -> %d" % (
            name, response.status_code)
        assert len(response.data) >= minimum, (
            "/static/%s کوچک‌تر از حد انتظار است (%d < %d)"
            % (name, len(response.data), minimum))
