from odoo.tests import HttpCase, tagged


def _hoot_hash(text):
    value = 0
    for char in text:
        value = (value << 5) - value + ord(char)
        value &= 0xFFFFFFFF
    return "%08x" % value


@tagged("post_install", "-at_install")
class TestAccountingReportsLiteJs(HttpCase):
    """Runs the Hoot tests of the report screen (static/tests) in a headless browser."""

    def test_report_hoot(self):
        self.browser_js(
            "/web/tests?headless&loglevel=2&preset=desktop&timeout=15000&id=%s" % _hoot_hash("@pro_accounting_reports_lite"),
            "", "", login="admin", timeout=900,
            success_signal="[HOOT] Test suite succeeded",
            error_checker=lambda message: "[HOOT]" not in message,
        )
