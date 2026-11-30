from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    expense_default_company_paid = fields.Boolean(
        string='Company-Paid by Default',
        default=True,
        help='New expenses start as paid by the company unless another value is given.',
    )
    expense_hide_paid_by = fields.Boolean(
        string='Hide Paid By',
        default=True,
        help='Hide the Paid By choice on the expense form.',
    )
