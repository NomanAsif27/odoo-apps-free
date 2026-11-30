from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestUserFormMatrix(TransactionCase):

    def _user_form_arch(self, user):
        view_id = self.env.ref("base.view_users_form").id
        return self.env["res.users"].with_user(user).get_view(view_id, "form")["arch"]

    def test_matrix_in_normal_mode(self):
        admin = self.env.ref("base.user_admin")
        admin.group_ids -= self.env.ref("base.group_no_one")
        arch = self._user_form_arch(admin)
        self.assertIn('widget="pro_user_group_matrix"', arch)
        self.assertNotIn('widget="res_user_group_ids"', arch)

    def test_matrix_in_debug_mode(self):
        admin = self.env.ref("base.user_admin")
        admin.group_ids |= self.env.ref("base.group_no_one")
        arch = self._user_form_arch(admin)
        self.assertIn('widget="pro_user_group_matrix"', arch)
        self.assertNotIn('widget="res_user_group_ids"', arch)
