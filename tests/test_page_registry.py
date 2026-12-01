"""تست‌های فهرست صفحات — تضمین هم‌گام‌ماندن فرم نقش با کد.

این تست‌ها تضمین می‌کنند صفحه‌ای در سیستم وجود نداشته باشد که در فرم
«چه نقشی چه صفحه‌ای را ببیند» غایب باشد. اگر توسعه‌دهنده Blueprint جدیدی
اضافه کند و آن را جایی ثبت نکند، این تست‌ها شکست می‌خورند — نه اینکه
بی‌صدا از دید نقش‌ها پنهان بماند.
"""

from security import page_registry as R
from security import pages as P


def test_every_page_blueprint_reaches_the_form(app_instance):
    """هر Blueprint صفحه‌ای باید در فهرست فرم نقش حاضر باشد."""
    covered = set(P.CURATED_BLUEPRINTS) | set(P.discovered_page_codes())

    missing = []
    for rule in app_instance.url_map.iter_rules():
        if "GET" not in rule.methods:
            continue
        endpoint = rule.endpoint
        blueprint = endpoint.split(".", 1)[0]

        if blueprint in R.SKIP_BLUEPRINTS:
            continue
        if R.is_auxiliary(endpoint):
            continue
        if blueprint not in covered:
            missing.append(endpoint)

    assert not missing, (
        "این endpointها صفحه‌اند ولی هیچ صفحه‌ای در فرم نقش ندارند: "
        f"{sorted(set(missing))}"
    )


def test_page_codes_are_unique():
    """کد صفحه‌ها نباید تکراری باشد."""
    codes = [p[0] for p in P.all_pages()]
    duplicates = {c for c in codes if codes.count(c) > 1}
    assert not duplicates, f"کد صفحه‌ی تکراری: {sorted(duplicates)}"


def test_every_page_has_group_and_label():
    """هر صفحه باید گروه معتبر و عنوان غیرخالی داشته باشد."""
    for code, title, group, icon, _perm, _eps, _always in P.all_pages():
        assert title and title.strip(), f"صفحه‌ی «{code}» عنوان ندارد"
        assert group in P.PAGE_GROUPS, (
            f"صفحه‌ی «{code}» گروه ناشناخته دارد: {group!r}"
        )
        assert icon and icon.strip(), f"صفحه‌ی «{code}» آیکون ندارد"


def test_grouped_pages_show_all_pages():
    """همه‌ی صفحه‌ها باید در خروجی گروه‌بندی‌شده ظاهر شوند."""
    shown = {
        item["code"]
        for grp in P.grouped_pages()
        for item in grp["items"]
    }
    assert shown == set(P.PAGE_CODES), (
        "صفحه‌ها در فرم نقش جا افتاده‌اند: "
        f"{sorted(set(P.PAGE_CODES) - shown)}"
    )


def test_discovery_finds_new_blueprint():
    """Blueprint تازه باید خودکار به فهرست صفحه‌ها اضافه شود."""
    from werkzeug.routing import Map, Rule

    class FakeApp:
        def __init__(self, rules):
            self.url_map = Map(rules)

    rules = [
        Rule("/brand-new/", endpoint="brand_new.index", methods=["GET"]),
        Rule("/brand-new/<int:i>/", endpoint="brand_new.detail", methods=["GET"]),
    ]
    found = R.discover_pages(FakeApp(rules), set())
    codes = [p[0] for p in found]
    assert "brand_new" in codes, f"صفحه‌ی تازه کشف نشد: {codes}"


def test_discovery_skips_auxiliary_endpoints():
    """endpointهای کمکی (JSON/شمارنده/خروجی) صفحه نیستند."""
    from werkzeug.routing import Map, Rule

    class FakeApp:
        def __init__(self, rules):
            self.url_map = Map(rules)

    rules = [
        Rule("/x/api", endpoint="brand_new.api_list", methods=["GET"]),
        Rule("/x/pending-count", endpoint="brand_new.pending_count", methods=["GET"]),
        Rule("/x/export", endpoint="brand_new.export_excel", methods=["GET"]),
    ]
    found = R.discover_pages(FakeApp(rules), set())
    assert not found, f"endpoint کمکی اشتباهاً صفحه شد: {[p[0] for p in found]}"


def test_curated_page_wins_over_discovery():
    """Blueprint دارای صفحه‌ی دستی نباید دوباره کشف شود."""
    from werkzeug.routing import Map, Rule

    class FakeApp:
        def __init__(self, rules):
            self.url_map = Map(rules)

    rules = [
        Rule("/dashboard/", endpoint="dashboard.index", methods=["GET"]),
        Rule("/dashboard/x", endpoint="dashboard.other", methods=["GET"]),
    ]
    found = R.discover_pages(FakeApp(rules), {"dashboard"})
    assert not found, "صفحه‌ی دستی دوباره کشف شد (باید نادیده گرفته شود)"


def test_sanitize_drops_unknown_page_codes():
    """کد صفحه‌ی ناشناخته در ذخیره‌سازی نقش حذف می‌شود."""
    result = P.sanitize_pages(["inbox", "ghost_page", "wp_list"])
    assert "ghost_page" not in result
    assert "inbox" in result and "wp_list" in result


def test_page_for_endpoint_resolves_prefixes():
    """نگهبان باید endpointهای شناخته‌شده را به صفحه نگاشت کند."""
    assert P.page_for_endpoint("work_package.list_packages") == "wp_list"
    assert P.page_for_endpoint("work_package.view") == "wp_detail"
    assert P.page_for_endpoint("work_package.intake") == "wp_intake"
    assert P.page_for_endpoint("work_package.stage_manager") == "wp_stages"
    assert P.page_for_endpoint("") is None
    assert P.page_for_endpoint("totally.unknown") is None


def test_always_visible_pages_are_never_locked_out():
    """صفحه‌های همیشه‌باز باید در استنتاج مجوز هم حاضر باشند."""
    inferred = P.pages_for_permissions(set())
    for code in P.ALWAYS_VISIBLE:
        assert code in inferred, f"صفحه‌ی همیشه‌باز «{code}» در استنتاج غایب است"


def test_rebuild_reaches_all_consumers():
    """بازسازی فهرست باید در نگهبان و سرویس نقش هم دیده شود.

    رگرسیون: اگر مصرف‌کننده‌ها نام را با-مقدار import کنند، فهرست
    بازسازی‌شده به آن‌ها نمی‌رسد و صفحه‌ی همیشه‌باز تازه‌کشف‌شده
    اشتباهاً مسدود می‌شود.
    """
    from security import page_guard
    from services.roles import role_service

    assert page_guard.pages_module is P
    assert role_service.pages_module is P

    probe = (
        "_probe_always",
        "صفحه‌ی آزمون",
        "main",
        "fa-solid fa-flask",
        None,
        ("_probe_always.",),
        True,
    )
    saved = P._DISCOVERED
    try:
        P._DISCOVERED = (probe,)
        P._rebuild()

        assert "_probe_always" in P.ALWAYS_VISIBLE
        assert "_probe_always" in page_guard.pages_module.ALWAYS_VISIBLE
        assert "_probe_always" in role_service.pages_module.ALWAYS_VISIBLE
        assert "_probe_always" in P.PAGE_CODES
        assert P.page_for_endpoint("_probe_always.index") == "_probe_always"
    finally:
        P._DISCOVERED = saved
        P._rebuild()

    assert "_probe_always" not in P.ALWAYS_VISIBLE
    assert "_probe_always" not in P.PAGE_CODES
