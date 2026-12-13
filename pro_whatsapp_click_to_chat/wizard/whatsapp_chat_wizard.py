from urllib.parse import quote

from markupsafe import Markup, escape

from odoo import api, fields, models
from odoo.exceptions import UserError

from ..tools.phone import wa_digits

WA_URL = "https://wa.me/"


class WhatsappChatWizard(models.TransientModel):
    """Write the message, check the number and open the chat in WhatsApp."""

    _name = "whatsapp.chat.wizard"
    _description = "Open a WhatsApp Chat"

    res_model = fields.Char("Document Model", readonly=True)
    res_id = fields.Many2oneReference("Document", model_field="res_model", readonly=True)
    record_name = fields.Char("Document Name", compute="_compute_record_name")
    template_id = fields.Many2one(
        "whatsapp.chat.template", string="Ready-made message",
        domain="[('model', '=', res_model)]")
    partner_id = fields.Many2one("res.partner", string="Contact")
    phone = fields.Char(
        "WhatsApp number", compute="_compute_phone", store=True, readonly=False,
        help="With its country code, for example +1 555 0100. Leave it empty to choose the chat in WhatsApp.")
    message = fields.Text(compute="_compute_message", store=True, readonly=False)
    can_log = fields.Boolean(compute="_compute_can_log")
    log_note = fields.Boolean(
        "Note it in the chatter", default=True,
        help="Adds a note with the number and the message to the record's chatter.")

    @api.model
    def default_get(self, fields_list):
        values = super().default_get(fields_list)
        context = self.env.context
        template = self.env["whatsapp.chat.template"].browse(values.get("template_id") or context.get("default_template_id"))
        res_model = context.get("active_model") or (template.model if template else False)
        res_ids = context.get("active_ids") or ([context["active_id"]] if context.get("active_id") else [])
        if len(res_ids) > 1:
            raise UserError(self.env._("A WhatsApp chat opens with one customer at a time. Select one record."))
        if res_model and res_model != self._name and res_model in self.env:
            values["res_model"] = res_model
            if res_ids:
                record = self.env[res_model].browse(res_ids[0]).exists()
                if record:
                    values["res_id"] = record.id
                    partner = self._partner_of(record)
                    if partner and "partner_id" not in values:
                        values["partner_id"] = partner.id
            if not template:
                template = self.env["whatsapp.chat.template"].search([("model", "=", res_model)], limit=1)
                if template:
                    values["template_id"] = template.id
        return values

    @api.model
    def _partner_of(self, record):
        """The contact to chat with for ``record``: the contact itself, or its partner_id."""
        if record._name == "res.partner":
            return record
        field = record._fields.get("partner_id")
        if field and field.type == "many2one" and field.comodel_name == "res.partner":
            return record.partner_id
        return self.env["res.partner"]

    @api.model
    def _phone_of(self, partner):
        # Odoo 19 has a single phone field; older versions also have mobile, which is the better
        # guess for WhatsApp when it is filled in.
        return (partner._fields.get("mobile") and partner.mobile) or partner.phone or ""

    def _record(self):
        self.ensure_one()
        if not self.res_model or not self.res_id or self.res_model not in self.env:
            return None
        return self.env[self.res_model].browse(self.res_id).exists() or None

    @api.depends("res_model", "res_id")
    def _compute_record_name(self):
        for wizard in self:
            record = wizard._record()
            wizard.record_name = record.display_name if record else False

    @api.depends("partner_id")
    def _compute_phone(self):
        for wizard in self:
            wizard.phone = wizard._phone_of(wizard.partner_id) if wizard.partner_id else False

    @api.depends("template_id")
    def _compute_message(self):
        for wizard in self:
            if not wizard.template_id:
                wizard.message = wizard.message or False
                continue
            wizard.message = wizard.template_id._render_for(wizard._record())

    @api.depends("res_model", "res_id")
    def _compute_can_log(self):
        for wizard in self:
            record = wizard._record()
            # Posting on a record needs the access the model asks for (write for most models),
            # so users who may only read the record chat without a note.
            wizard.can_log = bool(
                record
                and hasattr(record, "message_post")
                and record.has_access(getattr(record, "_mail_post_access", "write"))
            )

    def _chat_url(self):
        self.ensure_one()
        number = ""
        if self.phone and self.phone.strip():
            country = self.partner_id.country_id or self.env.company.country_id
            number = wa_digits(self.env, self.phone, country)
        url = WA_URL + number
        if self.message:
            url += "?text=" + quote(self.message, safe="")
        return url

    def action_open_chat(self):
        self.ensure_one()
        url = self._chat_url()
        record = self._record()
        if self.log_note and self.can_log:
            who = self.phone.strip() if self.phone and self.phone.strip() else self.env._("a chat chosen in WhatsApp")
            body = Markup("%s<br/>%s") % (
                self.env._("WhatsApp chat opened with %(who)s", who=who),
                Markup("<br/>").join(escape(line) for line in (self.message or "").splitlines()),
            )
            record.message_post(body=body, message_type="comment", subtype_xmlid="mail.mt_note")
        return {"type": "ir.actions.act_url", "url": url, "target": "new", "close": True}
