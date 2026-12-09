from lxml import etree
from lxml.builder import E

from odoo import api, models

USER_TYPE_CATEGORY = 'base.module_category_user_type'


class ResGroups(models.Model):
    _inherit = 'res.groups'

    @api.model
    def _update_user_groups_view(self):
        """ Keep ``base.user_groups_view`` as the empty placeholder Odoo itself uses during installs.

        Odoo normally rebuilds that view with one ``in_group_*`` or ``sel_groups_*`` field per
        group, and those fields take the place of ``groups_id`` on the user form. The matrix
        edits ``groups_id`` directly, so the generated fields are left out. Once this app is
        uninstalled, Odoo rebuilds the view with its own method again.
        """
        view = self.env.ref('base.user_groups_view', raise_if_not_found=False)
        if not (view and view._name == 'ir.ui.view'):
            return
        arch = etree.tostring(E.field(name='groups_id', position='after'), pretty_print=True, encoding='unicode')
        if arch != view.arch:
            context = dict(view.env.context, lang=None)
            context.pop('install_filename', None)
            view.with_context(context).write({'arch': arch})

    @api.model
    def _get_matrix_hierarchy(self):
        """ Return the groups to show in the matrix, sorted into apps and sections.

        An app is a module category that holds groups (Sales, Point of Sale, ...), and a
        section is its parent category (Sales). Groups in the Technical, Extra Rights and
        Usability categories, and groups without a category, are listed under Extra Rights.
        ``groups`` holds every group, so that inherited rights can be worked out in the browser.
        """
        Groups = self.sudo()
        all_groups = Groups.search([])
        user_type_category = self.env.ref(USER_TYPE_CATEGORY, raise_if_not_found=False)
        user_type_groups = all_groups.filtered(
            lambda group: user_type_category and group.category_id == user_type_category)
        groups = {
            group.id: {
                'id': group.id,
                'name': group.name,
                'comment': group.comment or '',
                'privilege_id': False,
                # A user is either internal, portal or public: Odoo blocks any two of them together.
                'disjoint_ids': (user_type_groups - group).ids if group in user_type_groups else [],
                'implied_ids': group.implied_ids.ids,
                'all_implied_ids': (group | group.trans_implied_ids).ids,
            }
            for group in all_groups
        }

        # Technical Features follows debug mode, so Odoo keeps it off the user form as well.
        group_no_one = self.env.ref('base.group_no_one', raise_if_not_found=False) or Groups.browse()
        hidden_categories = Groups._get_hidden_extra_categories()
        privileges, sections, extra_group_ids = {}, {}, []
        for app, _kind, app_groups, _category_name in Groups.get_groups_by_application():
            app_groups -= group_no_one
            if not app_groups:
                continue
            if not app or app.xml_id in hidden_categories:
                extra_group_ids += app_groups.ids
                continue
            section = app.parent_id or app
            privileges[app.id] = {
                'id': app.id,
                'name': app.name,
                'category_id': section.id,
                'sequence': app.sequence,
                'group_ids': app_groups.ids,
            }
            for group in app_groups:
                groups[group.id]['privilege_id'] = app.id
            sections.setdefault(section, []).append(app.id)

        categories = [
            {
                'id': section.id,
                'name': section.name,
                'privilege_ids': privilege_ids,
            }
            for section, privilege_ids in sorted(
                sections.items(),
                key=lambda item: (item[0] != user_type_category, item[0].sequence or 0, item[0].name or ''),
            )
        ]
        return {
            'groups': groups,
            'privileges': privileges,
            'categories': categories,
            'extra_group_ids': extra_group_ids,
        }
