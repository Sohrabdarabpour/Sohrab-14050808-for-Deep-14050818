"""دستورات CLI — اجرا با `flask <command>` یا `python -m ...`."""

import click
from flask.cli import with_appcontext


def register_cli(app):
    """ثبت دستورات CLI روی app."""

    @app.cli.command("alarms-scan")
    @with_appcontext
    def alarms_scan():
        """اسکن هشدارهای پکیج‌های سند (ارجاع + مهلت کل)."""
        from services.work_package import wp_alarm_service

        result = wp_alarm_service.scan_all()
        click.echo("✅ اسکن هشدارهای پکیج سند کامل شد")
        click.echo(f"   ارجاع‌ها: {result['assignments']['total']}")
        click.echo(f"   پکیج‌ها: {result['packages']['total']}")
        click.echo(f"   مجموع:   {result['total_created']}")

    @app.cli.command("refresh-overdue")
    @with_appcontext
    def refresh_overdue():
        """به‌روزرسانی پرچم دیرکرد همه‌ی پکیج‌های سند."""
        from services.work_package import wp_sla_service

        result = wp_sla_service.refresh_overdue_flags()
        click.echo(f"✅ {result['total']} پکیج سند به‌روز شد")

    @app.cli.command("recalc-sla")
    @click.argument("package_id", type=int)
    @with_appcontext
    def recalc_sla(package_id):
        """محاسبه‌ی مجدد SLA یک پکیج سند."""
        from services.work_package import wp_sla_service

        result = wp_sla_service.recalculate_sla(package_id, actor_id=None)
        if result.get("ok"):
            click.echo(f"✅ مهلت: {result['sla_days']} روز ({result['sla_source']})")
            click.echo(f"   سررسید: {result['response_due_date']}")
            click.echo(f"   دیرکرد: {result['overdue_days']} روز")
        else:
            click.echo(f"❌ {result.get('error')}", err=True)

    @app.cli.command("pages-list")
    @click.option("--discovered", is_flag=True,
                  help="فقط صفحه‌های خودکار کشف‌شده")
    @with_appcontext
    def pages_list(discovered):
        """فهرست صفحه‌های سیستم و منبع هرکدام (دستی/خودکار)."""
        from security import pages as P

        auto = set(P.discovered_page_codes())
        rows = [
            (p[0], p[1], p[2], "خودکار" if p[0] in auto else "دستی")
            for p in P.all_pages()
            if not discovered or p[0] in auto
        ]
        if not rows:
            click.echo("(صفحه‌ای مطابق فیلتر نیست)")
            return

        click.echo(f"{'کد':<20} {'عنوان':<30} {'گروه':<14} منبع")
        click.echo("-" * 78)
        for code, title, group, src in sorted(rows, key=lambda r: (r[2], r[0])):
            click.echo(f"{code:<20} {title:<30} {group:<14} {src}")
        click.echo("-" * 78)
        click.echo(f"مجموع: {len(rows)} صفحه "
                   f"(دستی: {len(rows) - len(auto)}, خودکار: {len(auto)})")

    @app.cli.command("pages-sync")
    @with_appcontext
    def pages_sync():
        """کشف دوباره صفحه‌ها و گزارش تازه‌ها (بدون نیاز به ری‌استارت)."""
        from security import pages as P

        new = P.sync_with_app(app)
        if new:
            click.echo(f"✅ {len(new)} صفحه‌ی تازه کشف شد:")
            for code in new:
                click.echo(f"   • {code} — {P.PAGE_LABELS.get(code, '')}")
            click.echo()
            click.echo("برای دادن دسترسی، در «تعریف نقش» تیک صفحه را بزنید.")
        else:
            click.echo("✅ فهرست صفحه‌ها هم‌اکنون با کد هم‌گام است"
                       f" ({len(P.PAGE_CODES)} صفحه).")
