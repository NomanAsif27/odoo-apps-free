{
    "name": "User Access Rights Matrix",
    "version": "18.0.1.0.1",
    "summary": "Show user access rights as a clear checkbox matrix, grouped by app, with inherited and conflicting rights marked",
    "category": "Extra Tools",
    "author": "Noman Asif",
    "website": "https://pronauman.com",
    "support": "nauman6077@gmail.com",
    "license": "LGPL-3",
    "depends": [
        "base",
        "web",
    ],
    "data": [
        "views/res_users_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "pro_user_group_matrix/static/src/js/res_user_group_matrix_field.js",
            "pro_user_group_matrix/static/src/xml/res_user_group_matrix_field.xml",
            "pro_user_group_matrix/static/src/scss/res_user_group_matrix_field.scss",
        ],
        "web.assets_unit_tests": [
            "pro_user_group_matrix/static/tests/**/*",
        ],
    },
    "images": ["static/description/banner.png"],
    "installable": True,
    "application": False,
}
