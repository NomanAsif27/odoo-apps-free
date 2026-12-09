from lxml import etree

from odoo.addons.base.models.res_users import GroupsView
from odoo.tests import Form, tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestUserFormMatrix(TransactionCase):

    def _user_form_arch(self, user):
        view_id = self.env.ref("base.view_users_form").id
        return self.env["res.users"].with_user(user).get_view(view_id, "form")["arch"]

    def _assert_matrix(self, arch):
        self.assertIn('widget="pro_user_group_matrix"', arch)
        # Odoo's generated fields would edit the same groups behind the widget's back.
        self.assertNotIn('name="in_group_', arch)
        self.assertNotIn('name="sel_groups_', arch)
        self.assertEqual(arch.count('name="groups_id"'), 1)

    def test_matrix_in_normal_mode(self):
        admin = self.env.ref("base.user_admin")
        admin.groups_id -= self.env.ref("base.group_no_one")
        self._assert_matrix(self._user_form_arch(admin))

    def test_matrix_in_debug_mode(self):
        admin = self.env.ref("base.user_admin")
        admin.groups_id |= self.env.ref("base.group_no_one")
        self._assert_matrix(self._user_form_arch(admin))

    def test_generated_view_stays_a_placeholder(self):
        view = self.env.ref("base.user_groups_view")
        self.env["res.groups"].create({"name": "Matrix Test Group"})
        self.assertNotIn("in_group_", view.arch)
        self.assertNotIn("sel_groups_", view.arch)
        self.assertIn('position="after"', view.arch)

    def test_form_stays_valid_with_odoo_generated_fields(self):
        # What the user form looks like while Odoo rebuilds the view, for example on uninstall:
        # the generated fields replace groups_id and the form must still be valid.
        GroupsView._update_user_groups_view(self.env["res.groups"])
        arch = self._user_form_arch(self.env.ref("base.user_admin"))
        self.assertIn('name="sel_groups_', arch)
        self.env["res.groups"]._update_user_groups_view()
        self._assert_matrix(self._user_form_arch(self.env.ref("base.user_admin")))

    def test_create_user_through_the_form(self):
        with Form(self.env["res.users"], view="base.view_users_form") as form:
            form.name = "Matrix Form User"
            form.login = "matrix.form.user"
            form.groups_id.add(self.env.ref("base.group_system"))
        user = form.record
        self.assertTrue(user.has_group("base.group_system"))
        # Implied rights are added by Odoo on save.
        self.assertTrue(user.has_group("base.group_erp_manager"))
        self.assertTrue(user.has_group("base.group_user"))
        self.assertIn(self.env.ref("base.group_erp_manager"), user.groups_id)

    def test_set_command_from_the_widget(self):
        user = self.env["res.users"].create({"name": "Matrix Set User", "login": "matrix.set.user"})
        settings = self.env.ref("base.group_system")
        user.write({"groups_id": [(6, 0, (user.groups_id | settings).ids)]})
        self.assertIn(self.env.ref("base.group_erp_manager"), user.groups_id)
        # Unticking Settings and its lower level of the same app, as the widget does.
        user.write({"groups_id": [(6, 0, (user.groups_id - settings - self.env.ref("base.group_erp_manager")).ids)]})
        self.assertFalse(user.has_group("base.group_erp_manager"))
        self.assertTrue(user.has_group("base.group_user"))


@tagged("post_install", "-at_install")
class TestUserGroupMatrixHierarchy(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hierarchy = cls.env["res.groups"]._get_matrix_hierarchy()
        cls.group_user = cls.env.ref("base.group_user")
        cls.group_portal = cls.env.ref("base.group_portal")
        cls.group_public = cls.env.ref("base.group_public")

    def _shown_group_ids(self):
        shown = []
        for category in self.hierarchy["categories"]:
            for privilege_id in category["privilege_ids"]:
                shown += self.hierarchy["privileges"][privilege_id]["group_ids"]
        return shown + self.hierarchy["extra_group_ids"]

    def test_user_form_reads_the_hierarchy(self):
        user = self.env.ref("base.user_admin")
        self.assertEqual(user.group_matrix_hierarchy["categories"], self.hierarchy["categories"])
        values = user.web_read({"group_matrix_hierarchy": {}})[0]
        self.assertIn("groups", values["group_matrix_hierarchy"])

    def test_new_user_form_gets_the_hierarchy(self):
        values = self.env["res.users"].onchange({}, [], {"group_matrix_hierarchy": {}, "groups_id": {}})["value"]
        self.assertEqual(values["group_matrix_hierarchy"]["categories"], self.hierarchy["categories"])

    def test_user_types_come_first_and_conflict(self):
        first = self.hierarchy["categories"][0]
        self.assertEqual(first["id"], self.env.ref("base.module_category_user_type").id)
        user_types = self.hierarchy["privileges"][first["privilege_ids"][0]]["group_ids"]
        self.assertEqual(set(user_types), {self.group_user.id, self.group_portal.id, self.group_public.id})
        groups = self.hierarchy["groups"]
        self.assertEqual(
            set(groups[self.group_portal.id]["disjoint_ids"]), {self.group_user.id, self.group_public.id})
        self.assertEqual(
            set(groups[self.group_user.id]["disjoint_ids"]), {self.group_portal.id, self.group_public.id})
        self.assertEqual(groups[self.env.ref("base.group_system").id]["disjoint_ids"], [])

    def test_apps_grouped_under_their_parent_category(self):
        settings_app = self.env.ref("base.group_system").category_id
        privilege = self.hierarchy["privileges"][settings_app.id]
        self.assertEqual(privilege["category_id"], (settings_app.parent_id or settings_app).id)
        # Lower level first, as in Odoo's own drop-down.
        self.assertEqual(
            privilege["group_ids"],
            [self.env.ref("base.group_erp_manager").id, self.env.ref("base.group_system").id])
        section = next(c for c in self.hierarchy["categories"] if c["id"] == privilege["category_id"])
        self.assertIn(settings_app.id, section["privilege_ids"])

    def test_inherited_rights_are_transitive(self):
        groups = self.hierarchy["groups"]
        system = self.env.ref("base.group_system")
        all_implied = groups[system.id]["all_implied_ids"]
        self.assertIn(system.id, all_implied)
        self.assertIn(self.env.ref("base.group_erp_manager").id, all_implied)
        self.assertIn(self.group_user.id, all_implied)
        self.assertEqual(set(groups[system.id]["implied_ids"]), set(system.implied_ids.ids))

    def test_each_group_shown_once_and_technical_features_hidden(self):
        shown = self._shown_group_ids()
        self.assertEqual(len(shown), len(set(shown)))
        self.assertNotIn(self.env.ref("base.group_no_one").id, shown)
        self.assertIn(self.env.ref("base.group_multi_company").id, self.hierarchy["extra_group_ids"])
        # Every group is described, so inherited rights can be worked out for hidden ones too.
        self.assertEqual(set(self.hierarchy["groups"]), set(self.env["res.groups"].search([]).ids))

    def test_new_group_appears_automatically(self):
        category = self.env["ir.module.category"].create({"name": "Matrix Test App", "sequence": 3})
        group = self.env["res.groups"].create({"name": "Matrix Test Manager", "category_id": category.id})
        hierarchy = self.env["res.groups"]._get_matrix_hierarchy()
        self.assertEqual(hierarchy["privileges"][category.id]["group_ids"], [group.id])
        self.assertIn(category.id, [c["id"] for c in hierarchy["categories"]])
        self.assertEqual(hierarchy["groups"][group.id]["privilege_id"], category.id)

    def test_view_field_has_the_widget(self):
        arch = self.env["res.users"].get_view(self.env.ref("base.view_users_form").id, "form")["arch"]
        node = etree.fromstring(arch).xpath("//page[@name='access_rights']//field[@name='groups_id']")[0]
        self.assertEqual(node.get("widget"), "pro_user_group_matrix")
