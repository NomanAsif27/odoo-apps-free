# User Access Rights Matrix

Replaces the generated access-rights drop-downs and checkboxes (`sel_groups_*` / `in_group_*`)
on the Odoo 18 user form with a checkbox matrix on `groups_id`, grouped by app.

- No Odoo core files are modified, and the standard `res.users` security model is unchanged.
- Apps and sections come from Odoo's own module categories (`get_groups_by_application`), so the
  groups of newly installed apps appear automatically.
- The matrix is used in both normal and debug mode. `base.user_groups_view` is kept as the empty
  placeholder Odoo uses during installs; Odoo rebuilds it when the app is uninstalled.

Technical notes: field widget `pro_user_group_matrix`, view `base.view_users_form`,
computed field `res.users.group_matrix_hierarchy` (not stored), asset bundle `web.assets_backend`.

Author: Noman Asif (pronauman.com, nauman6077@gmail.com). License: LGPL-3.
