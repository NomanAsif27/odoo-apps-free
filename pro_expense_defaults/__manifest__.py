{
    'name': 'Expense ID & Defaults',
    'version': '19.0.1.2.0',
    'category': 'Human Resources/Expenses',
    'summary': 'Sortable Expense ID on every expense, company-paid by default and an optional hidden Paid By',
    'author': 'Noman Asif',
    'website': 'https://pronauman.com',
    'support': 'nauman6077@gmail.com',
    'license': 'LGPL-3',
    'depends': ['hr_expense'],
    'data': [
        'views/hr_expense_views.xml',
        'views/res_config_settings_views.xml',
    ],
    'images': ['static/description/banner.png'],
    'installable': True,
    'application': False,
}
