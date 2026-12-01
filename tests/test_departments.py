"""تست‌های رگرسیون دپارتمان‌ها.

این تست‌ها از دو خطای واقعی که رخ داده بود محافظت می‌کنند:

۱) خطای ۵۰۰ روی /departments/ به‌دلیل ارجاع الگو به endpointای که وجود ندارد
   (`url_for` در Jinja در زمان رندر با BuildError شکست می‌خورد و کل صفحه
   را ۵۰۰ می‌کند). تست `test_no_template_references_missing_endpoint` کل
   پوشه templates را می‌گردد، پس هر endpoint حذف‌شده‌ای را می‌گیرد.

۲) وابستگی الگوها به CDN بیرونی (fontawesome / chart.js) که در حالت
   آفلاین صفحه را خراب می‌کرد. تست `test_department_templates_are_offline`
   این را می‌گیرد.
"""

import os
import re

import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(PROJECT_ROOT, "templates")

# پوشه‌هایی که همیشه باید به‌صورت محلی بارگذاری شوند
CDN_MARKERS = (
    "cdn.jsdelivr.net",
    "cdnjs.cloudflare.com",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "unpkg.com",
)

_URL_FOR_RE = re.compile(r"url_for\(\s*['\"]([A-Za-z_][\w.]*)['\"]")


def _iter_templates():
    for root, _dirs, files in os.walk(TEMPLATE_DIR):
        for name in files:
            if not name.endswith(".html"):
                continue
            full = os.path.join(root, name)
            with open(full, "r", encoding="utf-8", errors="replace") as handle:
                yield os.path.relpath(full, TEMPLATE_DIR).replace("\\", "/"), handle.read()


def test_no_template_references_missing_endpoint(app_instance):
    """هر `url_for` در الگوها باید به endpoint واقعی اشاره کند.

    Jinja در زمان رندر `BuildError` می‌دهد و نتیجه‌اش خطای ۵۰۰ کامل صفحه است؛
    بنابراین یک endpoint حذف‌شده نباید در هیچ الگویی باقی بماند.
    """
    existing = {rule.endpoint for rule in app_instance.url_map.iter_rules()}

    missing = {}
    for rel, text in _iter_templates():
        for endpoint in _URL_FOR_RE.findall(text):
            if endpoint == "static":
                continue
            if endpoint not in existing:
                missing.setdefault(endpoint, []).append(rel)

    report = "\n".join(
        f"{endpoint}: {', '.join(sorted(files))}"
        for endpoint, files in sorted(missing.items())
    )
    assert not missing, "الگوها به endpointهای ناموجود ارجاع می‌دهند:\n" + report


@pytest.mark.parametrize(
    "template",
    [
        "departments/list.html",
        "departments/view.html",
        "departments/form.html",
    ],
)
def test_department_templates_are_offline(template):
    """الگوهای دپارتمان نباید به CDN بیرونی وابسته باشند."""
    path = os.path.join(TEMPLATE_DIR, template.replace("/", os.sep))
    assert os.path.exists(path), f"الگوی {template} وجود ندارد"

    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read()

    found = [marker for marker in CDN_MARKERS if marker in text]
    assert not found, f"{template} به CDN وابسته است: {', '.join(found)}"


def test_department_blueprint_routes_registered(app_instance):
    """مسیرهای اصلی دپارتمان باید ثبت شده باشند."""
    endpoints = {rule.endpoint for rule in app_instance.url_map.iter_rules()}

    for endpoint in (
        "departments.department_list",
        "departments.add_department",
        "departments.edit_department",
        "departments.delete_department",
        "departments.view_department",
    ):
        assert endpoint in endpoints, f"{endpoint} ثبت نشده است"


def test_department_list_renders_for_admin(admin_client):
    """صفحه فهرست دپارتمان‌ها باید بدون خطا رندر شود."""
    response = admin_client.get("/departments/")
    assert response.status_code == 200
    body = response.data.decode("utf-8", "ignore")
    assert "dp-card" in body


def test_department_view_renders_for_admin(admin_client):
    """صفحه مشاهده دپارتمان باید بدون خطا رندر شود."""
    response = admin_client.get("/departments/view/1")
    assert response.status_code == 200
    body = response.data.decode("utf-8", "ignore")
    assert "dv-wrap" in body
    assert "expertsDataJson" in body


def test_department_view_missing_id_returns_404(admin_client):
    """شناسه ناموجود باید ۴۰۴ بدهد، نه ۵۰۰."""
    assert admin_client.get("/departments/view/999999").status_code == 404


@pytest.fixture()
def admin_client(app_instance):
    """کلاینت وارد‌شده با کاربر admin."""
    client = app_instance.test_client()

    page = client.get("/auth/login")
    match = re.search(
        r'name="csrf-token" content="([^"]+)"',
        page.data.decode("utf-8", "ignore"),
    )
    payload = {"username": "admin", "password": "admin123"}
    if match:
        payload["csrf_token"] = match.group(1)

    client.post("/auth/login", data=payload, follow_redirects=True)
    return client
