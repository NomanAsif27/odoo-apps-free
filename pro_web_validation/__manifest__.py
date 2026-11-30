{
    'name': 'Pro Web Validation',
    'summary': 'Clear required-field feedback in backend forms',
    'description': 'Improves the Odoo backend form validation message with required field labels.',
    'version': '19.0.1.0.0',
    'category': 'Productivity',
    'author': 'Nauman Asif',
    'website': 'https://pronauman.com',
    'license': 'LGPL-3',
    'depends': ['web'],
    'assets': {
        'web.assets_backend': [
            'pro_web_validation/static/src/js/required_fields_validation.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
