{
    'name': 'WhatsApp Click to Chat',
    'version': '19.0.1.0.0',
    'summary': 'Open a WhatsApp chat with a customer from any record, with the message already written',
    'description': """
WhatsApp Click to Chat
======================

Open a WhatsApp chat with the customer of a contact, quotation, invoice or any other record
in one click. The message is written for you from a template with placeholders such as
{{ object.name }}, and the chat is noted in the record's chatter.

Works with WhatsApp on the phone, WhatsApp Desktop and WhatsApp Web. No Meta account needed.
""",
    'category': 'Productivity/Discuss',
    'author': 'Noman Asif',
    'website': 'https://pronauman.com',
    'support': 'nauman6077@gmail.com',
    'license': 'LGPL-3',
    'depends': ['mail', 'contacts', 'phone_validation'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/whatsapp_chat_wizard_views.xml',
        'views/whatsapp_chat_template_views.xml',
        'views/res_partner_views.xml',
        'data/whatsapp_chat_template_data.xml',
    ],
    'images': ['static/description/banner.gif'],
    'installable': True,
    'application': False,
    'auto_install': False,
}
