from odoo import models

from .accounting_report import PRO_MODULE

LITE_MENUS = (
    "pro_accounting_reports_lite.menu_profit_loss",
    "pro_accounting_reports_lite.menu_balance_sheet",
    "pro_accounting_reports_lite.menu_trial_balance",
)


class IrUiMenu(models.Model):
    _inherit = "ir.ui.menu"

    def _load_menus_blacklist(self):
        """Hide the Lite menus once the full Accounting Reports for Community is installed: it has
        the same reports and more, under the same menu."""
        result = super()._load_menus_blacklist()
        pro_installed = self.env["ir.module.module"].sudo().search_count(
            [("name", "=", PRO_MODULE), ("state", "=", "installed")], limit=1)
        if pro_installed:
            for xmlid in LITE_MENUS:
                menu = self.env.ref(xmlid, raise_if_not_found=False)
                if menu:
                    result.append(menu.id)
        return result
