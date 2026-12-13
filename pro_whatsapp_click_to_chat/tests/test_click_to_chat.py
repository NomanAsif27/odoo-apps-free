from urllib.parse import unquote

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged

from odoo.addons.pro_whatsapp_click_to_chat.tools.phone import wa_digits


@tagged("post_install", "-at_install")
class TestClickToChat(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.country_be = cls.env.ref("base.be")
        cls.env.company.country_id = cls.country_be
        cls.partner = cls.env["res.partner"].create({
            "name": "Lena Peeters",
            "phone": "+32 475 12 34 56",
            "country_id": cls.country_be.id,
        })
        cls.template = cls.env["whatsapp.chat.template"].create({
            "name": "Order ready",
            "model_id": cls.env["ir.model"]._get_id("res.partner"),
            "body": "Hi {{ object.name }}, your order is ready & waiting.",
            "sequence": 1,
        })
        cls.user = new_test_user(cls.env, login="ctc_user", groups="base.group_user")

    def _wizard(self, records, **context):
        ctx = {"active_model": records._name, "active_id": records[:1].id, "active_ids": records.ids, **context}
        return Form(self.env["whatsapp.chat.wizard"].with_context(ctx))

    # Phone numbers

    def test_wa_digits(self):
        self.assertEqual(wa_digits(self.env, "+32 475 12 34 56"), "32475123456")
        self.assertEqual(wa_digits(self.env, "0475 12 34 56", self.country_be), "32475123456")
        self.assertEqual(wa_digits(self.env, "0032 475 12 34 56"), "32475123456")
        with self.assertRaises(UserError):
            wa_digits(self.env, "12")
        with self.assertRaises(UserError):
            wa_digits(self.env, "  ")

    # The dialog

    def test_contact_opens_chat_with_message(self):
        form = self._wizard(self.partner)
        self.assertEqual(form.partner_id, self.partner)
        self.assertEqual(form.phone, "+32 475 12 34 56")
        self.assertEqual(form.template_id, self.template, "the first message for contacts is preselected")
        self.assertEqual(form.message, "Hi Lena Peeters, your order is ready & waiting.")
        wizard = form.save()
        action = wizard.action_open_chat()
        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertTrue(action["close"])
        self.assertTrue(action["url"].startswith("https://wa.me/32475123456?text="))
        self.assertNotIn(" ", action["url"])
        self.assertNotIn("&waiting", action["url"], "the text is fully encoded")
        self.assertEqual(unquote(action["url"].split("?text=", 1)[1]), "Hi Lena Peeters, your order is ready & waiting.")

    def test_message_can_be_changed(self):
        form = self._wizard(self.partner)
        form.message = "See you at 5"
        url = form.save().action_open_chat()["url"]
        self.assertTrue(url.endswith("?text=See%20you%20at%205"))

    def test_national_number_uses_contact_country(self):
        self.partner.phone = "0475 12 34 56"
        url = self._wizard(self.partner).save().action_open_chat()["url"]
        self.assertTrue(url.startswith("https://wa.me/32475123456?"))

    def test_no_number_lets_whatsapp_choose(self):
        self.partner.phone = False
        form = self._wizard(self.partner)
        self.assertFalse(form.phone)
        url = form.save().action_open_chat()["url"]
        self.assertTrue(url.startswith("https://wa.me/?text=Hi%20Lena"))

    def test_invalid_number_is_refused(self):
        form = self._wizard(self.partner)
        form.phone = "12345"
        with self.assertRaises(UserError):
            form.save().action_open_chat()

    def test_one_record_at_a_time(self):
        other = self.partner.copy({"name": "Tom Claes"})
        with self.assertRaises(UserError):
            self._wizard(self.partner | other)

    def test_chat_is_noted_in_chatter(self):
        self._wizard(self.partner).save().action_open_chat()
        note = self.partner.message_ids[:1]
        self.assertIn("WhatsApp chat opened with +32 475 12 34 56", note.body)
        self.assertIn("your order is ready &amp; waiting.", note.body)
        self.assertTrue(note.subtype_id == self.env.ref("mail.mt_note"))

    def test_note_can_be_skipped(self):
        before = len(self.partner.message_ids)
        form = self._wizard(self.partner)
        form.log_note = False
        form.save().action_open_chat()
        self.assertEqual(len(self.partner.message_ids), before)

    def test_contact_of_other_records(self):
        """Records with a customer field chat with that customer."""
        wizard_model = self.env["whatsapp.chat.wizard"]
        self.assertEqual(wizard_model._partner_of(self.user), self.user.partner_id)
        self.assertEqual(wizard_model._partner_of(self.partner), self.partner)
        self.assertFalse(wizard_model._partner_of(self.env.ref("base.be")))

    def test_record_without_contact_still_opens(self):
        country = self.env.ref("base.be")
        form = self._wizard(country)
        self.assertFalse(form.partner_id)
        self.assertFalse(form.can_log)
        form.message = "Hello"
        url = form.save().action_open_chat()["url"]
        self.assertEqual(url, "https://wa.me/?text=Hello")

    def test_contact_button(self):
        action = self.partner.action_open_whatsapp_chat()
        self.assertEqual(action["res_model"], "whatsapp.chat.wizard")
        self.assertEqual(action["target"], "new")
        wizard = Form(self.env["whatsapp.chat.wizard"].with_context(action["context"])).save()
        self.assertEqual(wizard.partner_id, self.partner)

    # Action menu entries

    def test_default_message_is_in_contacts_action_menu(self):
        hello = self.env.ref("pro_whatsapp_click_to_chat.template_contact_hello")
        self.assertTrue(hello.binding_action_id)
        self.assertEqual(hello.binding_action_id.binding_model_id.model, "res.partner")
        wizard = self._wizard(self.partner, **{"default_template_id": hello.id}).save()
        self.assertEqual(wizard.template_id, hello)
        self.assertIn("Hello Lena Peeters, this is", wizard.message)

    def test_add_and_remove_action_menu_entry(self):
        self.template.action_add_to_menu()
        action = self.template.binding_action_id
        self.assertEqual(action.name, "WhatsApp: Order ready")
        self.assertEqual(action.res_model, "whatsapp.chat.wizard")
        self.assertEqual(action.binding_model_id.model, "res.partner")
        self.template.action_add_to_menu()
        self.assertEqual(self.template.binding_action_id, action, "adding twice keeps one entry")
        self.template.name = "Order collected"
        self.assertEqual(action.name, "WhatsApp: Order collected")
        self.template.action_remove_from_menu()
        self.assertFalse(action.exists())

    def test_archive_and_delete_remove_the_entry(self):
        self.template.action_add_to_menu()
        action = self.template.binding_action_id
        self.template.active = False
        self.assertFalse(action.exists())
        self.template.active = True
        self.template.action_add_to_menu()
        action = self.template.binding_action_id
        self.template.unlink()
        self.assertFalse(action.exists())

    # Access

    def test_user_can_chat_but_not_edit_messages(self):
        env = self.env(user=self.user)
        partner = self.partner.with_env(env)
        form = Form(env["whatsapp.chat.wizard"].with_context(
            active_model="res.partner", active_id=partner.id, active_ids=partner.ids))
        self.assertEqual(form.message, "Hi Lena Peeters, your order is ready & waiting.")
        # Whether a plain user may post on a contact depends on the Odoo version; the chat opens
        # either way, and the note is only added when posting is allowed.
        can_log = form.can_log
        before = len(self.partner.message_ids)
        self.assertIn("wa.me/32475123456", form.save().action_open_chat()["url"])
        self.assertEqual(len(self.partner.message_ids), before + (1 if can_log else 0))
        with self.assertRaises(AccessError):
            env["whatsapp.chat.template"].create({
                "name": "Mine", "model_id": env["ir.model"]._get_id("res.partner"), "body": "Hi"})
        with self.assertRaises(AccessError):
            self.template.with_env(env).action_add_to_menu()
