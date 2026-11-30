# User Access Rights Matrix

Replaces the selector-style `group_ids` widget on the Odoo 19 user form with a
checkbox matrix grouped by app.

- No Odoo core files are modified, and the standard `res.users` security model is unchanged.
- Categories and privileges come from Odoo's own `view_group_hierarchy`, so the groups of
  newly installed apps appear automatically.
- The matrix is used in both normal and debug mode.

Technical notes: field widget `pro_user_group_matrix`, view `base.view_users_form`,
asset bundle `web.assets_backend`.

Author: Noman Asif (pronauman.com, nauman6077@gmail.com). License: LGPL-3.
