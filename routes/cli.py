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
        click.echo(f"   پکیج‌ها: {result['documents']['total']}")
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
