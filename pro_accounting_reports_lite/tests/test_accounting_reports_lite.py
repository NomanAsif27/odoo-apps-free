from datetime import date

from odoo import Command, release
from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.exceptions import UserError
from odoo.tests import tagged


@tagged("post_install", "-at_install")
class TestAccountingReportsLite(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Report = cls.env["pro.accounting.report.lite"]
        cls.revenue = cls.company_data["default_account_revenue"]
        cls.year = {"date_filter": "custom", "date_from": "2026-01-01", "date_to": "2026-12-31"}

    # ------------------------------------------------------------------ helpers
    def _invoice(self, move_type, amount, invoice_date, post=True):
        move = self.env["account.move"].create({
            "move_type": move_type,
            "partner_id": self.partner_a.id,
            "invoice_date": invoice_date,
            "invoice_date_due": invoice_date,
            "invoice_payment_term_id": False,
            "invoice_line_ids": [Command.create({
                "name": "Service", "quantity": 1, "price_unit": amount, "tax_ids": [Command.clear()],
            })],
        })
        if post:
            move.action_post()
        return move

    def _pay(self, invoice, payment_date, amount):
        return self.env["account.payment.register"].with_context(
            active_model="account.move", active_ids=invoice.ids).create(
            {"payment_date": payment_date, "amount": amount})._create_payments()

    def _report(self, key, **options):
        return self.Report.get_report(key, options)

    @staticmethod
    def _line(report, line_id):
        return next(line for line in report["lines"] if line["id"] == line_id)

    # ------------------------------------------------------------------ profit and loss
    def test_profit_loss_sections(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        self._invoice("in_invoice", 400, "2026-04-10")
        report = self._report("profit_loss", **self.year)
        self.assertEqual(self._line(report, "node:revenue")["values"], [1000.0])
        self.assertEqual(self._line(report, "node:operating_expenses")["values"], [400.0])
        self.assertEqual(self._line(report, "node:net_profit")["values"], [600.0])
        self.assertEqual(report["title"], "Profit and Loss")
        self.assertEqual(len(report["columns"]), 1)

    def test_profit_loss_unfold_by_account(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        report = self._report("profit_loss", **self.year)
        self.assertFalse(any(line["kind"] == "account" for line in report["lines"]))
        report = self._report("profit_loss", unfolded=["node:revenue"], **self.year)
        account_line = self._line(report, f"node:revenue|account:{self.revenue.id}")
        self.assertEqual(account_line["values"], [1000.0])
        # Opening the journal items is a feature of the full version.
        self.assertTrue(account_line["locked"])
        self.assertNotIn("action", account_line)
        report = self._report("profit_loss", unfold_all=True, **self.year)
        self._line(report, f"node:revenue|account:{self.revenue.id}")

    def test_draft_entries_only_when_asked(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        self._invoice("out_invoice", 70, "2026-03-11", post=False)
        self.assertEqual(self._line(self._report("profit_loss", **self.year), "node:revenue")["values"], [1000.0])
        report = self._report("profit_loss", include_draft=True, **self.year)
        self.assertEqual(self._line(report, "node:revenue")["values"], [1070.0])

    def test_hide_zero(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        self._invoice("out_invoice", 500, "2025-03-10")
        report = self._report("profit_loss", unfold_all=True, date_filter="custom",
                              date_from="2026-06-01", date_to="2026-06-30")
        self.assertEqual(self._line(report, "node:revenue")["values"], [0.0])
        self.assertFalse(self._line(report, "node:revenue")["unfoldable"])

    # ------------------------------------------------------------------ balance sheet
    def test_balance_sheet_balances(self):
        invoice = self._invoice("out_invoice", 1000, "2026-03-10")
        self._invoice("in_invoice", 400, "2026-04-10")
        self._invoice("out_invoice", 100, "2025-06-01")
        self._pay(invoice, "2026-03-20", 300)
        report = self._report("balance_sheet", date_filter="custom", date_to="2026-12-31")
        assets = self._line(report, "node:assets")["values"][0]
        total = self._line(report, "node:liabilities_equity")["values"][0]
        self.assertAlmostEqual(assets, total)
        self.assertEqual(self._line(report, "node:current_year_earnings")["values"], [600.0])
        self.assertEqual(self._line(report, "node:previous_years_earnings")["values"], [100.0])
        self.assertEqual(self._line(report, "node:receivables")["values"], [800.0])
        self.assertEqual(self._line(report, "node:payables")["values"], [400.0])

    def test_balance_sheet_as_of_earlier_date(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        self._invoice("out_invoice", 500, "2026-09-10")
        report = self._report("balance_sheet", date_filter="custom", date_to="2026-06-30")
        self.assertEqual(self._line(report, "node:receivables")["values"], [1000.0])
        self.assertIn("As of", report["subtitle"])
        self.assertFalse(report["options"]["date_from"])

    # ------------------------------------------------------------------ trial balance
    def test_trial_balance_is_balanced(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        self._invoice("out_invoice", 100, "2025-06-01")
        self._invoice("in_invoice", 400, "2026-04-10")
        report = self._report("trial_balance", **self.year)
        total = self._line(report, "total")["values"]
        self.assertAlmostEqual(total[0], 0.0)
        self.assertAlmostEqual(total[1], total[2])
        self.assertAlmostEqual(total[3], 0.0)
        # Income starts again in the new fiscal year: last year's 100 is not in its initial balance.
        revenue = self._line(report, f"account:{self.revenue.id}")["values"]
        self.assertEqual(revenue[0], 0.0)
        self.assertEqual(revenue[3], -1000.0)

    # ------------------------------------------------------------------ options
    def test_options_are_cleaned(self):
        report = self._report("balance_sheet", date_filter="this_year", comparison="previous_period",
                              journal_ids=[1])
        options = report["options"]
        self.assertEqual(options["date_filter"], "today")
        self.assertNotIn("comparison", options)
        self.assertNotIn("journal_ids", options)

    def test_full_version_reports_refused(self):
        for key in ("general_ledger", "partner_ledger", "aged_receivable", "tax_report", "not_a_report"):
            with self.assertRaises(UserError):
                self.Report.get_report(key, {})

    def test_preset_dates(self):
        today = date(2026, 5, 17)
        self.assertEqual(self.Report._preset_dates("this_quarter", today), (date(2026, 4, 1), date(2026, 6, 30)))
        self.assertEqual(self.Report._preset_dates("last_month", today), (date(2026, 4, 1), date(2026, 4, 30)))
        self.assertEqual(self.Report._preset_dates("last_year", today), (date(2025, 1, 1), date(2025, 12, 31)))

    def test_amounts_are_formatted(self):
        self._invoice("out_invoice", 1234.5, "2026-03-10")
        line = self._line(self._report("profit_loss", **self.year), "node:revenue")
        self.assertIn("1,234.50", line["display"][0])

    def test_every_report_runs(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        self._invoice("in_invoice", 400, "2026-04-10")
        for key in ("profit_loss", "balance_sheet", "trial_balance"):
            report = self._report(key, unfold_all=True, **self.year)
            for line in report["lines"]:
                self.assertEqual(len(line["values"]), len(report["columns"]), (key, line["id"]))
                self.assertEqual(len(line["display"]), len(report["columns"]), (key, line["id"]))

    # ------------------------------------------------------------------ full version link
    def test_pro_url_matches_series(self):
        report = self._report("profit_loss")
        self.assertEqual(report["pro_url"],
                         f"https://apps.odoo.com/apps/modules/{release.major_version}/pro_accounting_reports")

    def test_menus_hidden_when_full_version_installed(self):
        lite_menu = self.env.ref("pro_accounting_reports_lite.menu_profit_loss")
        Menu = self.env["ir.ui.menu"]
        self.assertNotIn(lite_menu.id, Menu._load_menus_blacklist())
        module = self.env["ir.module.module"].search([("name", "=", "pro_accounting_reports")])
        if module:
            module.state = "installed"
        else:
            self.env["ir.module.module"].create({"name": "pro_accounting_reports", "state": "installed"})
        self.assertIn(lite_menu.id, Menu._load_menus_blacklist())

    # ------------------------------------------------------------------ exports and access
    def test_pdf_renders(self):
        self._invoice("out_invoice", 1000, "2026-03-10")
        for key, title, total in (("profit_loss", "Profit and Loss", "Net Profit"),
                                  ("balance_sheet", "Balance Sheet", "LIABILITIES + EQUITY"),
                                  ("trial_balance", "Trial Balance", "Total")):
            action = self.Report.action_print_pdf(key, self.year)
            self.assertEqual(action["type"], "ir.actions.report")
            report = self.env["ir.actions.report"]._get_report(action["report_name"])
            self.assertEqual(report.name, title)
            html = self.env["ir.actions.report"]._render_qweb_html(
                action["report_name"], None, data=action["data"])[0].decode()
            self.assertIn(title, html)
            self.assertIn(total, html)

    def test_statement_menu_for_invoicing_admin(self):
        menu = self.env.ref("account.account_reports_legal_statements_menu")
        self.assertIn(self.env.ref("account.group_account_manager"), menu.group_ids)
