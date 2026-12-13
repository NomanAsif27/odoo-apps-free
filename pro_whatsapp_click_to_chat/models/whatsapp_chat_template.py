from odoo import api, fields, models


class WhatsappChatTemplate(models.Model):
    """A ready-made message for a WhatsApp chat, with placeholders such as {{ object.name }}."""

    _name = "whatsapp.chat.template"
    _description = "WhatsApp Chat Message"
    _inherit = ["mail.render.mixin"]
    _order = "sequence, name, id"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    model_id = fields.Many2one(
        "ir.model", string="Applies to", required=True, ondelete="cascade",
        domain=[("transient", "=", False)],
        help="The kind of record this message is written for, for example Contact or Invoice.")
    model = fields.Char(related="model_id.model", string="Model Name", store=True, readonly=True)
    body = fields.Text(
        string="Message", required=True, translate=True,
        help="The text WhatsApp opens with. Placeholders such as {{ object.name }} are filled in "
             "from the record, and the user can still change the text before opening the chat.")
    binding_action_id = fields.Many2one(
        "ir.actions.act_window", string="Action menu entry", readonly=True, copy=False,
        help="The entry in the Action menu of the records that opens this message.")

    @api.depends("model")
    def _compute_render_model(self):
        for template in self:
            template.render_model = template.model

    def action_add_to_menu(self):
        """Add "WhatsApp: <name>" to the Action menu of the template's model."""
        view = self.env.ref("pro_whatsapp_click_to_chat.whatsapp_chat_wizard_form")
        for template in self.filtered(lambda t: not t.binding_action_id):
            action = self.env["ir.actions.act_window"].sudo().create({
                "name": self.env._("WhatsApp: %(name)s", name=template.name),
                "res_model": "whatsapp.chat.wizard",
                "view_mode": "form",
                "view_id": view.id,
                "target": "new",
                "context": repr({"default_template_id": template.id}),
                "binding_model_id": template.model_id.id,
                "binding_view_types": "form,list",
            })
            template.binding_action_id = action
        return True

    def action_remove_from_menu(self):
        actions = self.binding_action_id
        self.binding_action_id = False
        actions.sudo().unlink()
        return True

    def write(self, vals):
        result = super().write(vals)
        if "name" in vals:
            for template in self.filtered("binding_action_id"):
                template.binding_action_id.sudo().name = self.env._("WhatsApp: %(name)s", name=template.name)
        if "model_id" in vals:
            for template in self.filtered("binding_action_id"):
                template.binding_action_id.sudo().binding_model_id = template.model_id
        if vals.get("active") is False:
            self.action_remove_from_menu()
        return result

    def unlink(self):
        self.binding_action_id.sudo().unlink()
        return super().unlink()

    def _render_for(self, record):
        """Return the message filled in for ``record``."""
        self.ensure_one()
        if not record:
            return self.body or ""
        rendered = self._render_field("body", record.ids, engine="inline_template")
        return rendered.get(record.id) or ""
