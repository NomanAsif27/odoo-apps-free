{
    "name": "PRO User Group Matrix",
    "version": "19.0.1.0.0",
    "summary": "Checkbox-based access rights matrix for Odoo 19 users",
    "description": """
Render user access rights as grouped checkbox sections on the res.users form.
This keeps the standard Odoo security model while replacing the selector-style
widget with a clearer matrix layout for Community deployments.
""",
    "category": "Hidden",
    "author": "Nauman Asif",
    "website": "https://pronauman.com",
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
    },
    "installable": True,
    "application": False,
}
