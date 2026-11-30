# PRO User Group Matrix

## Purpose

This addon replaces the default selector-style `group_ids` widget on the Odoo 19
user form with a grouped checkbox matrix.

## Scope

- No Odoo core files are modified.
- The standard `res.users` security model remains unchanged.
- Group categories and privileges continue to come from Odoo's native
  `view_group_hierarchy` structure, so newly installed module groups can appear
  automatically in the same access-rights page.

## Technical Notes

- Custom field widget: `pro_user_group_matrix`
- View inheritance target: `base.view_users_form`
- Asset bundle: `web.assets_backend`

## Upgrade

```powershell
./odoo-bin -c odoo.conf -d odoo_dev -u pro_user_group_matrix --stop-after-init
```
