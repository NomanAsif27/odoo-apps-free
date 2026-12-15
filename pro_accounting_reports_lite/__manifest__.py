{
    "name": "Accounting Reports Lite for Community",
    "version": "18.0.1.0.0",
    "category": "Accounting/Accounting",
    "summary": "Free Profit and Loss, Balance Sheet and Trial Balance for Odoo Community, on screen and as PDF, "
               "with date presets, unfold by account and search",
    "author": "Noman Asif",
    "website": "https://pronauman.com",
    "support": "nauman6077@gmail.com",
    "license": "LGPL-3",
    "images": ["static/description/banner.gif"],
    "depends": ["account"],
    "data": [
        "report/accounting_report_pdf.xml",
        "views/accounting_report_menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pro_accounting_reports_lite/static/src/**/*",
        ],
        "web.assets_unit_tests": [
            "pro_accounting_reports_lite/static/tests/**/*",
        ],
    },
    "installable": True,
    "application": False,
}
