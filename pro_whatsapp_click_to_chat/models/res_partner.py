from odoo import models


class ResPartner(models.Model):
    _inherit = "res.partner"

    def action_open_whatsapp_chat(self):
        """Open the WhatsApp chat dialog for this contact."""
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("pro_whatsapp_click_to_chat.action_whatsapp_chat_wizard")
        action["context"] = {"active_model": self._name, "active_id": self.id, "active_ids": self.ids}
        return action
