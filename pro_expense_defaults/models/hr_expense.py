from odoo import api, fields, models

EXPENSE_REF_PREFIX = 'EXP/'
EXPENSE_REF_DIGITS = 5


class HrExpense(models.Model):
    _inherit = 'hr.expense'

    # Built from the database id, so it always matches the number in the URL and the Google Sheet.
    # Zero-padded so that sorting the column gives the same order as the id.
    expense_ref = fields.Char(
        string='Expense ID',
        index=True,
        copy=False,
        readonly=True,
    )

    def init(self):
        super().init()
        # Fills the expenses that existed before this field, and is a no-op afterwards.
        self._set_expense_ref(where='expense_ref IS NULL')

    def _set_expense_ref(self, where):
        # SQL, so the approval flow's write protection on non-draft expenses cannot block it.
        self.env.cr.execute(
            "UPDATE hr_expense SET expense_ref = %s || lpad(id::text, greatest(%s, length(id::text)), '0') "
            "WHERE " + where,
            [EXPENSE_REF_PREFIX, EXPENSE_REF_DIGITS] + ([tuple(self.ids)] if '%s' in where else []),
        )

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        if 'payment_mode' in fields_list:
            values['payment_mode'] = 'company_account'
        return values

    @api.model_create_multi
    def create(self, vals_list):
        for values in vals_list:
            if not values.get('payment_mode'):
                values['payment_mode'] = 'company_account'
        expenses = super().create(vals_list)
        if expenses:
            expenses._set_expense_ref(where='id IN %s')
            expenses.invalidate_recordset(['expense_ref'])
        return expenses
