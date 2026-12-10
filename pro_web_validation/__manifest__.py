{
    'name': 'Required Field Helper',
    'version': '18.0.1.0.1',
    'summary': 'Name the missing required fields when a form cannot be saved, and jump straight to the first one',
    'category': 'Extra Tools',
    'author': 'Noman Asif',
    'website': 'https://pronauman.com',
    'support': 'nauman6077@gmail.com',
    'license': 'LGPL-3',
    'depends': ['web'],
    'assets': {
        'web.assets_backend': [
            'pro_web_validation/static/src/js/required_fields_validation.js',
        ],
        'web.assets_unit_tests': [
            'pro_web_validation/static/tests/**/*',
        ],
    },
    'images': ['static/description/banner.gif'],
    'installable': True,
    'application': False,
    'auto_install': False,
}
