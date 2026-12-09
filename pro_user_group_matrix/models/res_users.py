from odoo import fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    def _default_group_matrix_hierarchy(self):
        return self.env['res.groups']._get_matrix_hierarchy()

    # Computed for saved users; the default fills it on a new user's form.
    group_matrix_hierarchy = fields.Json(
        string='Access Rights Matrix Layout',
        compute='_compute_group_matrix_hierarchy',
        default=_default_group_matrix_hierarchy,
    )

    def _compute_group_matrix_hierarchy(self):
        hierarchy = self.env['res.groups']._get_matrix_hierarchy()
        for user in self:
            user.group_matrix_hierarchy = hierarchy
