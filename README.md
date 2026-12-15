# Free Odoo 20 Apps by Noman Asif

Small, focused apps for **Odoo 20** (Community and Enterprise) that remove everyday friction for administrators, finance teams and users. All of them are free and licensed LGPL-3.

This is the `20.0` branch, for Odoo 20. Other Odoo versions are on their own branches (`19.0`, `18.0`).

**[See all my apps on the Odoo Apps Store](https://apps.odoo.com/apps/modules/browse?author=Noman%20Asif)**

| App | Technical name | What it does |
|---|---|---|
| **User Access Rights Matrix** | `pro_user_group_matrix` | Replaces the access-rights drop-downs on the user form with a checkbox matrix grouped by app. Inherited rights are ticked and labelled, and conflicting rights are flagged. |
| **Required Field Helper** | `pro_web_validation` | When a form can't be saved, names every missing required field, opens the tab that holds the first one, scrolls to it and puts the cursor in it. |
| **Expense ID & Defaults** | `pro_expense_defaults` | Gives every expense a sortable, searchable ID such as `EXP/00042`, and adds two per-company settings: start new expenses as company-paid, and hide the *Paid By* choice. |
| **WhatsApp Click to Chat** | `pro_whatsapp_click_to_chat` | A WhatsApp button on contacts and ready-made messages in the Action menu of any record. Opens WhatsApp with the customer's number and the message filled in from the record, and notes the chat in the chatter. No Meta account or API needed. |
| **Accounting Reports Lite for Community** | `pro_accounting_reports_lite` | The Profit and Loss, Balance Sheet and Trial Balance for Odoo Community: pick the period, unfold a section to its accounts and print it to PDF. The paid *Accounting Reports for Community* adds ledgers, aged balances, tax reports and bank reconciliation. |

## Install

1. Copy the app folders into your Odoo addons path, or add this repository to it.
2. Restart Odoo and update the apps list.
3. Install the apps from **Apps**.

Each app has its own description page in `static/description/index.html` and its own tests (`odoo-bin --test-enable --test-tags /<technical name>`).

## Also by the same author

**GST Tax Invoice Pro**: compliant GST tax invoices from Odoo, with posting checks and GST totals.

**WhatsApp Cloud API Connector**: send WhatsApp messages from inside Odoo, with a shared team Inbox for replies and approved templates with delivery and read ticks.

## Custom Odoo work

I build custom Odoo modules, integrations, reports and fixes for Odoo Community and Enterprise, at a fixed price.

- Email: nauman6077@gmail.com
- Portfolio: [pronauman.com](https://pronauman.com)
- Odoo Apps Store: [apps.odoo.com/apps/modules/browse?author=Noman Asif](https://apps.odoo.com/apps/modules/browse?author=Noman%20Asif)

## License

LGPL-3. See [LICENSE](LICENSE).
