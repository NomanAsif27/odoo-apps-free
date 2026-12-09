from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestExpenseSettings(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.employee = cls.env['hr.employee'].create({'name': 'Expense Settings Employee'})
        cls.product = cls.env['product.product'].create({
            'name': 'Expense Settings Category', 'can_be_expensed': True, 'standard_price': 0.0,
            'supplier_taxes_id': False})

    def _create(self, **values):
        return self.env['hr.expense'].create({
            'name': 'Taxi', 'employee_id': self.employee.id, 'product_id': self.product.id,
            'total_amount_currency': 10.0, **values,
        })

    def test_defaults_keep_existing_behaviour(self):
        company = self.env['res.company'].create({'name': 'Fresh Company'})
        self.assertTrue(company.expense_default_company_paid)
        self.assertTrue(company.expense_hide_paid_by)

    def test_company_paid_by_default(self):
        self.company.expense_default_company_paid = True
        self.assertEqual(self._create().payment_mode, 'company_account')
        self.assertEqual(self._create(payment_mode='own_account').payment_mode, 'own_account')
        defaults = self.env['hr.expense'].default_get(['payment_mode'])
        self.assertEqual(defaults['payment_mode'], 'company_account')

    def test_employee_paid_when_setting_is_off(self):
        self.company.expense_default_company_paid = False
        self.assertEqual(self._create().payment_mode, 'own_account')
        defaults = self.env['hr.expense'].default_get(['payment_mode'])
        self.assertEqual(defaults.get('payment_mode'), 'own_account')

    def test_report_mode_from_context_wins(self):
        # Lines added to an expense report get the report's mode through the context.
        self.company.expense_default_company_paid = True
        Expense = self.env['hr.expense'].with_context(default_payment_mode='own_account')
        self.assertEqual(Expense.default_get(['payment_mode'])['payment_mode'], 'own_account')
        expense = Expense.create({
            'name': 'Taxi', 'employee_id': self.employee.id, 'product_id': self.product.id,
            'total_amount_currency': 10.0})
        self.assertEqual(expense.payment_mode, 'own_account')

    def test_report_from_company_paid_expenses(self):
        self.company.expense_default_company_paid = True
        expenses = self._create() | self._create()
        sheet = self.env['hr.expense.sheet'].create({
            'name': 'Company Paid Report', 'employee_id': self.employee.id,
            'expense_line_ids': [(6, 0, expenses.ids)]})
        self.assertEqual(sheet.payment_mode, 'company_account')

    def test_paid_by_visibility_follows_setting(self):
        expense = self._create()
        self.company.expense_hide_paid_by = True
        self.assertTrue(expense.expense_hide_paid_by)
        self.company.expense_hide_paid_by = False
        self.assertFalse(expense.expense_hide_paid_by)

    def test_form_view_hides_paid_by_with_the_setting(self):
        arch = self.env['hr.expense'].get_view(
            self.env.ref('hr_expense.hr_expense_view_form').id, 'form')['arch']
        self.assertIn('invisible="expense_hide_paid_by"', arch)
        self.assertLess(arch.index('name="expense_ref"'), arch.index('class="oe_title"'))

    def test_settings_form_saves_both_options(self):
        with Form(self.env['res.config.settings']) as settings:
            settings.expense_default_company_paid = False
            settings.expense_hide_paid_by = False
        self.assertFalse(self.company.expense_default_company_paid)
        self.assertFalse(self.company.expense_hide_paid_by)
