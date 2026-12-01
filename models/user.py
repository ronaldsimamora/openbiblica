# -*- coding: utf-8 -*-
from odoo import fields, models


class Users(models.Model):
    _inherit = "res.users"

    # only administrators may grant it (users can otherwise write some fields of their own record)
    allow_word_mapping = fields.Boolean(default=False, groups='base.group_system')
    my_bible_ids = fields.One2many('openbiblica.bible', 'create_id', 'My Bible Projects')
    my_dictionary_ids = fields.One2many('openbiblica.dictionary', 'create_id', 'My Dictionary Projects')

    # Same relation tables / columns as the Odoo 14 version, so existing data keeps working.
    dictionary_team_ids = fields.Many2many('openbiblica.dictionary', 'dictionary_team_rel', 'did', 'uid',
                                           string='Dictionaries Team')
    bible_team_ids = fields.Many2many('openbiblica.bible', 'dictionary_bible_rel', 'bid', 'uid',
                                      string='Bible Team')
