# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Openbiblica - Bible Study & Translation',
    'version': '20.0.1.4.3',
    'category': 'Website',
    'summary': 'Read, study and translate the Bible on your Odoo website: Hebrew & Greek interlinear, '
               "Strong's dictionaries, USFM import/export, side-by-side sources and team translation projects.",
    'description': """
Openbiblica
===========
Bible study and translation platform for the Odoo website: bible projects with books, chapters and verses,
USFM import/export, side-by-side source texts, Hebrew/Greek interlinear with transliteration and word
frequencies, Strong's dictionaries, search, and team projects for translators.

Odoo 20 Community port of the Odoo 14 module Openbiblica 1.4 (https://www.openbiblica.com).
""",
    'website': 'https://github.com/ronaldsimamora/openbiblica',
    'sequence': 1,
    'author': 'Openbiblica, Ronald Simamora',
    'maintainer': 'Ronald Simamora',
    'support': 'mr.ronald.simamora@gmail.com',
    'license': 'LGPL-3',
    'images': ['static/description/banner.png', 'static/description/screenshot_hebrew_interlinear.png',
               'static/description/screenshot_translation_edit.png'],
    'depends': ['web', 'website', 'portal'],
    'external_dependencies': {'python': ['transliterate']},
    'data': [
        'security/ir.access.csv',
        'data/language_data.xml',
        'views/dictionary_views.xml',
        'views/bible_views.xml',
        'views/menus.xml',
        'web/portal_templates.xml',
        'web/bible_templates.xml',
        'web/book_templates.xml',
        'web/chapter_templates.xml',
        'web/installer_templates.xml',
        'web/verse_templates.xml',
        'web/dictionary_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'openbiblica_odoo/static/src/js/openbiblica.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
