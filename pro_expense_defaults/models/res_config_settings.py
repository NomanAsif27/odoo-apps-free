from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    expense_default_company_paid = fields.Boolean(
        related='company_id.expense_default_company_paid', readonly=False)
    expense_hide_paid_by = fields.Boolean(
        related='company_id.expense_hide_paid_by', readonly=False)
