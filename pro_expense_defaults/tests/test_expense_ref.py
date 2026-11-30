from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestExpenseRef(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = cls.env['hr.employee'].create({'name': 'Expense Ref Employee'})
        cls.product = cls.env['product.product'].create({
            'name': 'Expense Ref Category', 'can_be_expensed': True, 'standard_price': 0.0,
            'supplier_taxes_id': False})

    def _create(self, name):
        return self.env['hr.expense'].create({
            'name': name, 'employee_id': self.employee.id, 'product_id': self.product.id,
            'total_amount_currency': 10.0,
        })

    def test_reference_is_built_from_the_id(self):
        expense = self._create('Taxi')
        self.assertEqual(expense.expense_ref, 'EXP/%05d' % expense.id)
        copy = expense.copy()
        self.assertEqual(copy.expense_ref, 'EXP/%05d' % copy.id)

    def test_new_form_has_no_reference_until_saved(self):
        with Form(self.env['hr.expense']) as form:
            form.name = 'Hotel'
            form.employee_id = self.employee
            form.product_id = self.product
        self.assertEqual(form.record.expense_ref, 'EXP/%05d' % form.record.id)

    def test_existing_expenses_have_a_reference(self):
        self.assertFalse(self.env['hr.expense'].search_count([('expense_ref', '=', False)]))

    def test_search_and_sort(self):
        first = self._create('First')
        second = self._create('Second')
        Expense = self.env['hr.expense']
        self.assertEqual(Expense.search([('expense_ref', 'ilike', str(second.id))]) & (first | second), second)
        domain = [('id', 'in', (first | second).ids)]
        self.assertEqual(Expense.search(domain, order='expense_ref desc').ids, [second.id, first.id])

    def test_list_view_shows_reference_after_employee_newest_first(self):
        arch = self.env['hr.expense'].get_view(
            self.env.ref('hr_expense.view_my_expenses_tree').id, 'list')['arch']
        self.assertIn('default_order="id desc"', arch)
        self.assertLess(arch.index('name="employee_id"'), arch.index('name="expense_ref"'))
        self.assertLess(arch.index('name="expense_ref"'), arch.index('name="name"'))
