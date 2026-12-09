from odoo import api, fields, models

EXPENSE_REF_PREFIX = 'EXP/'
EXPENSE_REF_DIGITS = 5


class HrExpense(models.Model):
    _inherit = 'hr.expense'

    # Built from the database id, so it always matches the record number in the URL.
    # Zero-padded so that sorting the column gives the same order as the id.
    expense_ref = fields.Char(
        string='Expense ID',
        index=True,
        copy=False,
        readonly=True,
    )
    expense_hide_paid_by = fields.Boolean(related='company_id.expense_hide_paid_by')

    def init(self):
        super().init()
        # Fills the expenses that existed before this field, and is a no-op afterwards.
        self._set_expense_ref(where='expense_ref IS NULL')

    def _set_expense_ref(self, where):
        # Plain SQL, so write restrictions on submitted or approved expenses cannot block it.
        self.env.cr.execute(
            "UPDATE hr_expense SET expense_ref = %s || lpad(id::text, greatest(%s, length(id::text)), '0') "
            "WHERE " + where,
            [EXPENSE_REF_PREFIX, EXPENSE_REF_DIGITS] + ([tuple(self.ids)] if '%s' in where else []),
        )

    def _company_paid_by_default(self, company_id=False):
        # A mode given by the context wins: a line added to an expense report must keep the
        # report's mode, because Odoo does not allow both modes in one report.
        if self.env.context.get('default_payment_mode'):
            return False
        company = self.env['res.company'].browse(company_id) if company_id else self.env.company
        return company.expense_default_company_paid

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        if 'payment_mode' in fields_list and self._company_paid_by_default(values.get('company_id')):
            values['payment_mode'] = 'company_account'
        return values

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if not values.get('payment_mode') and self._company_paid_by_default(values.get('company_id')):
                values['payment_mode'] = 'company_account'
        expenses = super().create(vals_list)
        if expenses:
            expenses._set_expense_ref(where='id IN %s')
            expenses.invalidate_recordset(['expense_ref'])
        return expenses
