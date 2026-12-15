"""Report engine of Accounting Reports Lite.

Profit and Loss, Balance Sheet and Trial Balance as lists of rows that the screen and the PDF
render the same way:

    {"id": str, "parent_id": str|False, "name": str, "level": int, "kind": str,
     "values": [raw value per column], "display": [formatted text per column],
     "unfoldable": bool, "unfolded": bool, "locked": bool}

Amounts are in the company currency. Every query goes through the ORM, so record rules and
access rights of the user apply.
"""
from datetime import date, timedelta

from odoo import api, fields, models, release
from odoo.exceptions import UserError
from odoo.tools import date_utils
from odoo.tools.misc import format_date, formatLang

REPORT_KEYS = ("profit_loss", "balance_sheet", "trial_balance")
SINGLE_DATE_REPORTS = ("balance_sheet",)
RANGE_FILTERS = ("this_month", "this_quarter", "this_year", "last_month", "last_quarter", "last_year", "custom")
SINGLE_FILTERS = ("today", "last_month", "last_quarter", "last_year", "custom")

PRO_MODULE = "pro_accounting_reports"


class ProAccountingReportLite(models.AbstractModel):
    _name = "pro.accounting.report.lite"
    _description = "Accounting Reports Lite"

    # ------------------------------------------------------------------
    # Public API (called by the screen and the PDF)
    # ------------------------------------------------------------------
    @api.model
    def get_report(self, key, options=None):
        self._check_key(key)
        options = self._init_options(key, options or {})
        columns, lines = getattr(self, f"_build_{key}")(options)
        currency = self._currency()
        for line in lines:
            line.setdefault("parent_id", False)
            line.setdefault("unfoldable", False)
            line.setdefault("unfolded", False)
            line.setdefault("locked", False)
            line["display"] = [self._format_value(value, column["type"], currency)
                               for value, column in zip(line["values"], columns)]
        return {
            "key": key,
            "title": self._report_title(key),
            "options": options,
            "columns": columns,
            "lines": lines,
            "subtitle": self._subtitle(key, options),
            "companies": ", ".join(self._companies().mapped("name")),
            "filters": {
                "date": list(SINGLE_FILTERS if key in SINGLE_DATE_REPORTS else RANGE_FILTERS),
                "single_date": key in SINGLE_DATE_REPORTS,
            },
            "pro_url": self._pro_url(),
        }

    @api.model
    def action_print_pdf(self, key, options=None):
        self._check_key(key)
        report = self.env.ref(f"pro_accounting_reports_lite.action_report_pdf_{key}")
        # config=False: the report uses the internal layout, so skip the document layout wizard.
        return report.report_action(None, data={"report_key": key, "options": options or {}}, config=False)

    @api.model
    def _pro_url(self):
        """Store page of the full version for this Odoo series."""
        return f"https://apps.odoo.com/apps/modules/{release.major_version}/{PRO_MODULE}"

    # ------------------------------------------------------------------
    # Options
    # ------------------------------------------------------------------
    def _check_key(self, key):
        if key not in REPORT_KEYS:
            raise UserError(self.env._("This report is part of Accounting Reports for Community."))

    def _report_title(self, key):
        _ = self.env._
        return {
            "profit_loss": _("Profit and Loss"),
            "balance_sheet": _("Balance Sheet"),
            "trial_balance": _("Trial Balance"),
        }[key]

    def _init_options(self, key, previous):
        single = key in SINGLE_DATE_REPORTS
        allowed = SINGLE_FILTERS if single else RANGE_FILTERS
        date_filter = previous.get("date_filter")
        if date_filter not in allowed:
            date_filter = "today" if single else "this_year"
        if date_filter == "custom":
            date_to = self._parse_date(previous.get("date_to")) or fields.Date.context_today(self)
            date_from = self._parse_date(previous.get("date_from")) or date_to.replace(day=1)
            if date_from > date_to:
                date_from, date_to = date_to, date_from
        else:
            date_from, date_to = self._preset_dates(date_filter)
        if single:
            date_from = False
        return {
            "date_filter": date_filter,
            "date_from": fields.Date.to_string(date_from) if date_from else False,
            "date_to": fields.Date.to_string(date_to),
            "include_draft": bool(previous.get("include_draft")),
            "hide_zero": previous.get("hide_zero", True) is not False,
            "unfold_all": bool(previous.get("unfold_all")),
            "unfolded": [str(u) for u in previous.get("unfolded") or []],
        }

    @staticmethod
    def _parse_date(value):
        if not value:
            return False
        try:
            return fields.Date.to_date(value)
        except (TypeError, ValueError):
            return False

    def _preset_dates(self, date_filter, today=None):
        today = today or fields.Date.context_today(self)
        company = self.env.company
        if date_filter == "today":
            return today, today
        if date_filter == "this_month":
            return date_utils.start_of(today, "month"), date_utils.end_of(today, "month")
        if date_filter == "last_month":
            last = date_utils.start_of(today, "month") - timedelta(days=1)
            return date_utils.start_of(last, "month"), last
        if date_filter == "this_quarter":
            return date_utils.get_quarter(today)
        if date_filter == "last_quarter":
            return date_utils.get_quarter(date_utils.get_quarter(today)[0] - timedelta(days=1))
        if date_filter == "this_year":
            fiscal = company.compute_fiscalyear_dates(today)
            return fiscal["date_from"], fiscal["date_to"]
        if date_filter == "last_year":
            this_start = company.compute_fiscalyear_dates(today)["date_from"]
            fiscal = company.compute_fiscalyear_dates(this_start - timedelta(days=1))
            return fiscal["date_from"], fiscal["date_to"]
        raise UserError(self.env._("Unknown date filter: %s", date_filter))

    def _period_label(self, date_from, date_to):
        if not date_from:
            return self.env._("As of %s", format_date(self.env, date_to))
        return f"{format_date(self.env, date_from)} - {format_date(self.env, date_to)}"

    def _subtitle(self, key, options):
        date_to = self._parse_date(options["date_to"])
        if key in SINGLE_DATE_REPORTS:
            return self.env._("As of %s", format_date(self.env, date_to))
        return self._period_label(self._parse_date(options["date_from"]), date_to)

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------
    def _companies(self):
        companies = self.env.companies
        if len(companies.currency_id) > 1:
            raise UserError(self.env._(
                "The selected companies use different currencies. Select companies that share "
                "one currency to run this report."))
        return companies

    def _currency(self):
        return self._companies()[:1].currency_id

    def _base_domain(self, options):
        states = ["posted", "draft"] if options["include_draft"] else ["posted"]
        return [
            ("company_id", "in", self._companies().ids),
            ("parent_state", "in", states),
            ("account_id", "!=", False),
        ]

    @staticmethod
    def _date_domain(date_from=None, date_to=None, before=None):
        domain = []
        if date_from:
            domain.append(("date", ">=", date_from))
        if date_to:
            domain.append(("date", "<=", date_to))
        if before:
            domain.append(("date", "<", before))
        return domain

    def _sums_by_account(self, options, extra_domain=()):
        """{account: (debit, credit, balance)} over journal items."""
        domain = self._base_domain(options) + list(extra_domain)
        return {account: (debit, credit, balance) for account, debit, credit, balance in
                self.env["account.move.line"]._read_group(
                    domain, ["account_id"], ["debit:sum", "credit:sum", "balance:sum"])}

    def _fiscal_year_start(self, day):
        return self.env.company.compute_fiscalyear_dates(day)["date_from"]

    def _is_zero(self, amount):
        return self._currency().is_zero(amount or 0.0)

    @staticmethod
    def _account_name(account):
        return f"{account.code} {account.name}" if account.code else account.name

    @staticmethod
    def _account_sort_key(account):
        return (account.code or "", account.name or "")

    def _format_value(self, value, kind, currency):
        if value is None or value is False or value == "":
            return ""
        if kind == "monetary":
            if currency.is_zero(value):
                value = 0.0
            return formatLang(self.env, value, currency_obj=currency)
        if isinstance(value, date):
            return format_date(self.env, value)
        return str(value)

    def _money_column(self, name, subname=""):
        return {"name": name, "subname": subname, "type": "monetary"}

    def _is_unfolded(self, options, line_id):
        return options["unfold_all"] or line_id in options["unfolded"]

    # ------------------------------------------------------------------
    # Profit and Loss / Balance Sheet (account types)
    # ------------------------------------------------------------------
    def _account_types(self):
        return dict(self.env["account.account"]._fields["account_type"].selection)

    def _type_node(self, node_id, name, types, sign):
        known = self._account_types()
        return {"id": node_id, "name": name, "types": [t for t in types if t in known], "sign": sign}

    def _profit_loss_layout(self):
        _ = self.env._
        return [
            self._type_node("revenue", _("Revenue"), ["income"], -1),
            self._type_node("cost_of_revenue", _("Less Cost of Revenue"), ["expense_direct_cost"], 1),
            {"id": "gross_profit", "name": _("Gross Profit"), "formula": [("revenue", 1), ("cost_of_revenue", -1)]},
            self._type_node("operating_expenses", _("Less Operating Expenses"), ["expense"], 1),
            {"id": "operating_income", "name": _("Operating Income"),
             "formula": [("gross_profit", 1), ("operating_expenses", -1)]},
            self._type_node("other_income", _("Plus Other Income"), ["income_other"], -1),
            self._type_node("other_expenses", _("Less Other Expenses"),
                            ["expense_other", "expense_depreciation"], 1),
            {"id": "net_profit", "name": _("Net Profit"),
             "formula": [("operating_income", 1), ("other_income", 1), ("other_expenses", -1)]},
        ]

    def _balance_sheet_layout(self):
        _ = self.env._
        return [
            {"id": "assets", "name": _("ASSETS"), "children": [
                {"id": "current_assets", "name": _("Current Assets"), "children": [
                    self._type_node("bank_cash", _("Bank and Cash Accounts"), ["asset_cash"], 1),
                    self._type_node("receivables", _("Receivables"), ["asset_receivable"], 1),
                    self._type_node("other_current_assets", _("Current Assets"), ["asset_current"], 1),
                    self._type_node("prepayments", _("Prepayments"), ["asset_prepayments"], 1),
                ]},
                self._type_node("fixed_assets", _("Plus Fixed Assets"), ["asset_fixed"], 1),
                self._type_node("non_current_assets", _("Plus Non-current Assets"), ["asset_non_current"], 1),
            ]},
            {"id": "liabilities", "name": _("LIABILITIES"), "children": [
                {"id": "current_liabilities", "name": _("Current Liabilities"), "children": [
                    self._type_node("other_current_liabilities", _("Current Liabilities"), ["liability_current"], -1),
                    self._type_node("payables", _("Payables"), ["liability_payable"], -1),
                    self._type_node("credit_cards", _("Credit Cards"), ["liability_credit_card"], -1),
                ]},
                self._type_node("non_current_liabilities", _("Plus Non-current Liabilities"),
                                ["liability_non_current"], -1),
            ]},
            {"id": "equity", "name": _("EQUITY"), "children": [
                {"id": "unallocated_earnings", "name": _("Unallocated Earnings"), "children": [
                    {"id": "current_year_earnings", "name": _("Current Year Unallocated Earnings"),
                     "special": "current_year_earnings"},
                    {"id": "previous_years_earnings", "name": _("Previous Years Unallocated Earnings"),
                     "special": "previous_years_earnings"},
                ]},
                self._type_node("retained_earnings", _("Retained Earnings"), ["equity", "equity_retained"], -1),
            ]},
            {"id": "liabilities_equity", "name": _("LIABILITIES + EQUITY"),
             "formula": [("liabilities", 1), ("equity", 1)]},
        ]

    def _type_balances(self, options, types, date_from, date_to):
        """{account: balance} for accounts of the given types in a period."""
        if not types:
            return {}
        domain = [("account_id.account_type", "in", types)] + self._date_domain(date_from, date_to)
        return {account: sums[2] for account, sums in self._sums_by_account(options, domain).items()}

    def _earnings(self, options, special, date_to):
        """Signed (credit positive) unallocated earnings for the balance sheet."""
        fiscal_start = self._fiscal_year_start(date_to)
        pl_types = [t for t in self._account_types() if t.startswith(("income", "expense"))]
        if special == "current_year_earnings":
            balances = self._type_balances(options, pl_types + ["equity_unaffected"], fiscal_start, date_to)
        else:
            balances = self._type_balances(options, pl_types + ["equity_unaffected"], None,
                                           fiscal_start - timedelta(days=1))
        return -sum(balances.values())

    def _build_statement(self, options, layout, single_date):
        date_from = False if single_date else self._parse_date(options["date_from"])
        date_to = self._parse_date(options["date_to"])
        columns = [self._money_column(self.env._("Balance"), self._period_label(date_from, date_to))]
        values = {}       # node id -> amount
        accounts = {}     # node id -> {account: amount}

        def compute(node):
            if "children" in node:
                for child in node["children"]:
                    compute(child)
                values[node["id"]] = sum(values[c["id"]] for c in node["children"])
            elif "types" in node:
                per_account = {account: node["sign"] * balance for account, balance in
                               self._type_balances(options, node["types"], date_from, date_to).items()}
                accounts[node["id"]] = per_account
                values[node["id"]] = sum(per_account.values())
            elif "special" in node:
                values[node["id"]] = self._earnings(options, node["special"], date_to)
            else:
                values[node["id"]] = sum(sign * values[ref] for ref, sign in node["formula"])

        for node in layout:
            compute(node)

        lines = []

        def emit(node, level, parent_id):
            line_id = f"node:{node['id']}"
            per_account = accounts.get(node["id"], {})
            if options["hide_zero"]:
                per_account = {a: v for a, v in per_account.items() if not self._is_zero(v)}
            is_total = "formula" in node
            line = {
                "id": line_id, "parent_id": parent_id, "name": node["name"], "level": level,
                "kind": "total" if is_total else ("section" if level == 0 or "children" in node else "group"),
                "values": [values[node["id"]]],
                "unfoldable": bool(per_account),
                "unfolded": bool(per_account) and self._is_unfolded(options, line_id),
            }
            lines.append(line)
            for child in node.get("children", []):
                emit(child, level + 1, line_id)
            if line["unfolded"]:
                for account in sorted(per_account, key=self._account_sort_key):
                    lines.append({
                        "id": f"{line_id}|account:{account.id}", "parent_id": line_id,
                        "name": self._account_name(account), "level": level + 1, "kind": "account",
                        "values": [per_account[account]], "locked": True,
                    })

        for node in layout:
            emit(node, 0, False)
        return columns, lines

    def _build_profit_loss(self, options):
        return self._build_statement(options, self._profit_loss_layout(), single_date=False)

    def _build_balance_sheet(self, options):
        return self._build_statement(options, self._balance_sheet_layout(), single_date=True)

    # ------------------------------------------------------------------
    # Trial Balance
    # ------------------------------------------------------------------
    def _initial_balances(self, options, date_from):
        """{account: initial balance at date_from}.

        Balance sheet accounts carry their balance forward from the beginning. Income and
        expense accounts start again at the beginning of the fiscal year; their result of
        earlier years is shown on the Current Year Earnings account, so the trial balance
        still balances.
        """
        fiscal_start = self._fiscal_year_start(date_from)
        before = self._sums_by_account(options, self._date_domain(before=date_from))
        current_year = self._sums_by_account(options, self._date_domain(fiscal_start, before=date_from))
        result = {}
        previous_years = 0.0
        for account, (_debit, _credit, balance) in before.items():
            if account.internal_group in ("income", "expense"):
                current = current_year.get(account, (0.0, 0.0, 0.0))[2]
                previous_years += balance - current
                if not self._is_zero(current):
                    result[account] = current
            else:
                result[account] = balance
        if not self._is_zero(previous_years):
            unaffected = self.env["account.account"].search(
                [("account_type", "=", "equity_unaffected"), ("company_ids", "in", self.env.company.id)], limit=1)
            key = unaffected or "previous_years"
            result[key] = result.get(key, 0.0) + previous_years
        return result

    def _build_trial_balance(self, options):
        _ = self.env._
        date_from = self._parse_date(options["date_from"])
        date_to = self._parse_date(options["date_to"])
        columns = [
            self._money_column(_("Initial Balance"), format_date(self.env, date_from)),
            self._money_column(_("Debit")),
            self._money_column(_("Credit")),
            self._money_column(_("End Balance"), format_date(self.env, date_to)),
        ]
        initial = self._initial_balances(options, date_from)
        period = self._sums_by_account(options, self._date_domain(date_from, date_to))
        lines = []
        totals = [0.0, 0.0, 0.0, 0.0]
        for key in sorted(set(initial) | set(period),
                          key=lambda k: self._account_sort_key(k) if not isinstance(k, str) else ("", "")):
            debit, credit, balance = period.get(key, (0.0, 0.0, 0.0))
            start = initial.get(key, 0.0)
            row = [start, debit, credit, start + balance]
            if options["hide_zero"] and all(self._is_zero(v) for v in row):
                continue
            totals = [t + v for t, v in zip(totals, row)]
            if isinstance(key, str):
                lines.append({"id": "account:previous_years", "name": _("Undistributed Profits/Losses"),
                              "level": 1, "kind": "account", "values": row})
            else:
                lines.append({"id": f"account:{key.id}", "name": self._account_name(key), "level": 1,
                              "kind": "account", "values": row, "locked": True})
        lines.append({"id": "total", "name": _("Total"), "level": 0, "kind": "total", "values": totals})
        return columns, lines
