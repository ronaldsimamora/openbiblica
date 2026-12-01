# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import json
from urllib.parse import quote

from odoo import fields, models

from .translit_packs import transliterate_text


class Dictionaries(models.Model):
    _name = "openbiblica.dictionary"
    _description = "Dictionary Project"

    name = fields.Char('Dictionary Name', required=True)
    create_id = fields.Many2one('res.users', string='Author', required=True)
    team_ids = fields.Many2many('res.users', 'dictionary_team_rel', 'uid', 'did', string='Team members')
    source_lang_id = fields.Many2one('openbiblica.lang', string='Source Language', required=True)
    target_lang_id = fields.Many2one('openbiblica.lang', string='Target Language', required=True)
    files = fields.Binary('File Attachment', attachment=True)
    default_bible_id = fields.Many2one('openbiblica.bible', string='Default Bible')
    dict_reference_id = fields.Many2one('openbiblica.dictionary', string='Dictionary Reference')
    meaning_ids = fields.One2many('openbiblica.meaning', 'dictionary_id', string='Meanings')

    _unique_name = models.Constraint('unique(name)', 'Dictionary name must be unique!')

    def _install_dictionary_file(self):
        """Import the attached Strong's-style JSON ({key: {lemma, kjv_def, ...}}) as words + meanings.

        Same rules as Odoo 14 (one meaning per kjv_def), done in batches. The file is cleared afterwards.
        """
        Word = self.env['openbiblica.word'].sudo()
        Meaning = self.env['openbiblica.meaning'].sudo()
        for dictionary in self.sudo():
            if not dictionary.files:
                continue
            contents = json.loads(dictionary.files.content.decode('utf-8-sig'))
            lang_id = dictionary.source_lang_id.id
            entries = [(v.get('lemma'), v.get('kjv_def')) for v in contents.values() if v.get('lemma')]

            words = {w.name: w.id for w in Word.search([('lang_id', '=', lang_id)])}
            missing = sorted({lemma for lemma, _def in entries if lemma not in words})
            for word in Word.create([{'name': lemma, 'lang_id': lang_id} for lemma in missing]):
                words[word.name] = word.id

            existing = {(m.word_id.id, m.name) for m in Meaning.search([('dictionary_id', '=', dictionary.id)])}
            vals_list = []
            for lemma, kjv_def in entries:
                key = (words[lemma], kjv_def)
                if kjv_def and key not in existing:
                    existing.add(key)
                    vals_list.append({'name': kjv_def, 'word_id': words[lemma], 'dictionary_id': dictionary.id})
            Meaning.create(vals_list)
            dictionary.files = False
        return True


class Word(models.Model):
    _name = "openbiblica.word"
    _description = "Word"
    _order = 'name asc, total desc'

    name = fields.Char('Word', required=True, index='trigram')
    lang_id = fields.Many2one('openbiblica.lang', string='Source Language', required=True, index=True)
    meaning_ids = fields.One2many('openbiblica.meaning', 'word_id', string='Meanings')
    total = fields.Integer(default=0)

    _unique_name = models.Constraint('unique(name,lang_id)', 'Word must be unique per lang!')

    def _transliterating(self):
        self.ensure_one()
        return transliterate_text(self.name, self.lang_id.name)

    def _url_keyword(self):
        """The word as a URL path segment ('/' would split the path, it is searched as a space)."""
        self.ensure_one()
        return quote((self.name or '').replace('/', ' '), safe='')

    def _dictionary_meanings(self, dictionary_id):
        self.ensure_one()
        # unsaved words (see verse._interlinearing_verse) have no meanings yet
        if not dictionary_id or not self._origin.id:
            return self.env['openbiblica.meaning']
        return self.env['openbiblica.meaning'].search([('dictionary_id', '=', int(dictionary_id)),
                                                       ('word_id', '=', self._origin.id)])

    def _frequency(self, bible_id):
        self.ensure_one()
        return self.env['openbiblica.verse'].sudo().search_count([('bible_id', '=', bible_id),
                                                                  ('content', 'ilike', self.name)])


class Meaning(models.Model):
    _name = "openbiblica.meaning"
    _description = "Meaning"
    _order = 'name'

    name = fields.Char('Meaning', required=True, index='trigram')
    create_id = fields.Many2one('res.users', string='Meaning Author')
    word_id = fields.Many2one('openbiblica.word', string='Word Meaning', required=True, ondelete='cascade', index=True)
    dictionary_id = fields.Many2one('openbiblica.dictionary', string='Dictionary', required=True,
                                    ondelete='cascade', index=True)
    lang_id = fields.Many2one(related='dictionary_id.target_lang_id')

    def _frequency(self):
        self.ensure_one()
        return self.env['openbiblica.meaning'].sudo().search_count([
            ('dictionary_id', '=', self.dictionary_id.id),
            ('name', 'ilike', self.name)])
