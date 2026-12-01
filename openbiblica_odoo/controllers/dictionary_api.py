# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging
from urllib.parse import quote

from odoo import http
from odoo.http import request

from .common import MY_HOME, clean_direction, go_back, make_pager, slug, to_int, upload_to_binary

_logger = logging.getLogger(__name__)

# Odoo 14 validated the sort order with ``_generate_order_by`` (removed since); use a whitelist.
ALLOWED_SORTING = {
    'name': 'name asc',
    'name asc': 'name asc',
    'name desc': 'name desc',
    'total': 'total desc',
    'total desc': 'total desc',
    'total asc': 'total asc',
}


def _clean_sorting(sorting):
    return ALLOWED_SORTING.get((sorting or '').strip().lower(), 'name asc')


class WebsiteDictionary(http.Controller):
    _items_per_page = 20
    _word_per_page = 20

    def _can_edit(self, dictionary_id):
        user = request.env.user
        return dictionary_id.create_id == user or user in dictionary_id.team_ids

    @http.route('/dictionaries', type='http', auth="public", website=True)
    def dictionaries(self, **kwargs):
        values = {
            'dicts': request.env['openbiblica.dictionary'].sudo().search([]),
        }
        return request.render("openbiblica_odoo.dictionaries_template", values)

    @http.route('/create/dictionary', type='http', auth="user", website=True)
    def create_dictionary(self, **kwargs):
        values = {
            'source_langs': request.env['openbiblica.lang'].sudo().search([('allow_dictionary', '=', True)]),
            'langs': request.env['openbiblica.lang'].sudo().search([]),
        }
        return request.render("openbiblica_odoo.dictionary_editor", values)

    @http.route(['/save/dictionary'], type='http', auth="user", methods=['POST'], website=True)
    def save_dictionary(self, **kwargs):
        user_id = request.env.user
        Lang = request.env['openbiblica.lang'].sudo()
        source_lang_id = Lang.browse(to_int(kwargs.get('source_lang_id'))).exists()
        if not source_lang_id:
            return go_back()
        if kwargs.get('lang_name'):
            target_lang_id = Lang.search([("name", "=", kwargs['lang_name'])], limit=1)
            if not target_lang_id:
                target_lang_id = Lang.create({
                    'name': kwargs['lang_name'],
                    'direction': clean_direction(kwargs.get('direction')),
                })
        else:
            target_lang_id = Lang.browse(to_int(kwargs.get('target_lang_id'))).exists()
        if not target_lang_id:
            return go_back()

        Dictionary = request.env['openbiblica.dictionary'].sudo()
        name = (kwargs.get('name') or '').strip()
        # dictionary names are unique: refuse duplicates instead of failing with an IntegrityError
        if not name or Dictionary.search_count([('name', '=', name),
                                                ('id', '!=', to_int(kwargs.get('dictionary_id')))]):
            return go_back()
        kwargs['name'] = name
        if to_int(kwargs.get('dictionary_id')):
            dictionary_id = Dictionary.browse(to_int(kwargs['dictionary_id'])).exists()
            if not dictionary_id or dictionary_id.create_id != user_id:
                return request.redirect(MY_HOME)
            dictionary_id.write({
                'name': kwargs.get('name'),
                'source_lang_id': source_lang_id.id,
                'target_lang_id': target_lang_id.id,
            })
        else:
            dictionary_id = Dictionary.create({
                'name': kwargs.get('name'),
                'create_id': user_id.id,
                'source_lang_id': source_lang_id.id,
                'target_lang_id': target_lang_id.id,
            })

        upload = kwargs.get('file')
        if upload and getattr(upload, 'filename', None):
            dictionary_id.files = upload_to_binary(upload)

        return request.redirect('/dictionary/%s' % slug(dictionary_id))

    @http.route(['/remove/dictionary/<model("openbiblica.dictionary"):dictionary_id>'],
                type='http', auth="user", website=True, methods=['POST'])
    def remove_dictionary(self, dictionary_id=None, **kwargs):
        """Linked from the Odoo 14 templates but never implemented there."""
        dictionary_id = dictionary_id.sudo()
        if dictionary_id.create_id == request.env.user:
            Bible = request.env['openbiblica.bible'].sudo()
            Book = request.env['openbiblica.book'].sudo()
            Bible.search([('default_dictionary_id', '=', dictionary_id.id)]).default_dictionary_id = False
            Book.search([('dictionary_id', '=', dictionary_id.id)]).dictionary_id = False
            dictionary_id.search([('dict_reference_id', '=', dictionary_id.id)]).dict_reference_id = False
            dictionary_id.meaning_ids.unlink()
            dictionary_id.unlink()
        return request.redirect(MY_HOME)

    @http.route(['/dictionary/<model("openbiblica.dictionary"):dictionary_id>',
                 '/dictionary/<model("openbiblica.dictionary"):dictionary_id>/sorting/<string:sorting>',
                 '/dictionary/<model("openbiblica.dictionary"):dictionary_id>/page/<int:page>'],
                type='http', auth="public", website=True)
    def view_dictionary(self, dictionary_id=None, page=1, sorting=None, **kwargs):
        Word = request.env['openbiblica.word']
        domain = [('lang_id', '=', dictionary_id.source_lang_id.id)]
        sorting = _clean_sorting(sorting or kwargs.get('sorting'))

        total = Word.search_count(domain)
        pager = make_pager('/dictionary/%s' % slug(dictionary_id), total, page, self._word_per_page,
                           {'sorting': sorting})
        results = Word.search(domain, offset=(page - 1) * self._word_per_page, limit=self._word_per_page,
                              order=sorting)

        values = {
            'user_id': request.env.user,
            'dictionary_id': dictionary_id,
            'results': results,
            'pager': pager,
            'total': total,
            'page': page,
            'sorting': sorting,
        }
        return request.render("openbiblica_odoo.view_dictionary", values)

    @http.route('/edit/dictionary', type='http', auth="user", methods=['POST'], website=True)
    def edit_dictionary(self, **kwargs):
        dictionary_id = request.env['openbiblica.dictionary'].sudo().browse(
            to_int(kwargs.get('dictionary_id'))).exists()
        if dictionary_id and self._can_edit(dictionary_id):
            values = {
                'dictionary_id': dictionary_id,
                'source_langs': request.env['openbiblica.lang'].sudo().search([('allow_dictionary', '=', True)]),
                'langs': request.env['openbiblica.lang'].sudo().search([]),
            }
            return request.render("openbiblica_odoo.dictionary_editor", values)
        return go_back()

    @http.route(['/search/dictionary/'], type='http', auth="public", website=True, csrf=False)
    def search_dicti(self, **kwargs):
        dicti_id = to_int(kwargs.get('dicti_id'))
        if not dicti_id:
            return go_back()
        sorting = _clean_sorting(kwargs.get('sorting')) if kwargs.get('sorting') else None
        keyword = quote((kwargs.get('dict_keyword') or '').replace('/', ' ').strip(), safe='')
        if not keyword:
            if not sorting:
                return request.redirect('/dictionary/%s' % dicti_id)
            return request.redirect('/dictionary/%s/sorting/%s' % (dicti_id, quote(sorting)))
        if not sorting:
            return request.redirect('/search/dictionary/%s/keyword/%s' % (dicti_id, keyword))
        return request.redirect(
            '/search/dictionary/%s/keyword/%s/sorting/%s' % (dicti_id, keyword, quote(sorting)))

    @http.route(['/search/dictionary/<model("openbiblica.dictionary"):dictionary_id>/keyword/<string:keyword>',
                 '/search/dictionary/<model("openbiblica.dictionary"):dictionary_id>/keyword/<string:keyword>/page/<int:page>',
                 '/search/dictionary/<model("openbiblica.dictionary"):dictionary_id>/keyword/<string:keyword>/sorting/<string:sorting>',
                 '/search/dictionary/<model("openbiblica.dictionary"):dictionary_id>/keyword/<string:keyword>/sorting/<string:sorting>/page/<int:page>',
                 ], type='http', auth="public", website=True, csrf=False)
    def search_dictionary(self, dictionary_id=None, keyword=None, page=1, sorting=None, **kwargs):
        if not dictionary_id:
            return request.redirect(MY_HOME)
        if not keyword:
            return request.redirect('/dictionary/%s' % slug(dictionary_id))

        Word = request.env['openbiblica.word']
        keyword = keyword.replace('.', ' ')
        domain = [('lang_id', '=', dictionary_id.source_lang_id.id)]
        for srch in keyword.split():
            domain += [('name', 'ilike', srch)]
        url = '/search/dictionary/%s/keyword/%s' % (slug(dictionary_id), quote(keyword, safe=''))
        sorting = _clean_sorting(sorting or kwargs.get('sorting'))

        total = Word.search_count(domain)
        pager = make_pager(url, total, page, self._word_per_page, {'sorting': sorting})
        results = Word.search(domain, offset=(page - 1) * self._word_per_page, limit=self._word_per_page,
                              order=sorting)

        values = {
            'user_id': request.env.user,
            'results': results,
            'pager': pager,
            'total': total,
            'page': page,
            'keyword': keyword,
            'sorting': sorting,
            'dictionary_id': dictionary_id,
        }
        return request.render("openbiblica_odoo.view_dictionary_search", values)

    @http.route(['/remove/meaning/<model("openbiblica.meaning"):meaning_id>'], type='http', auth='user', website=True, methods=['POST'])
    def remove_meaning(self, meaning_id=None, **kwargs):
        meaning_id = meaning_id.sudo()
        if meaning_id.create_id == request.env.user or self._can_edit(meaning_id.dictionary_id):
            meaning_id.unlink()
        return go_back()

    @http.route(['/add/meaning/'], type='http', auth='user', methods=['POST'], website=True)
    def add_meaning(self, **kwargs):
        if not kwargs.get('meaning'):
            return go_back()
        word_id = request.env['openbiblica.word'].sudo().browse(to_int(kwargs.get('word_id'))).exists()
        dictionary_id = request.env['openbiblica.dictionary'].sudo().browse(
            to_int(kwargs.get('dictionary_id'))).exists()
        # only the dictionary owner and its team may add meanings (Odoo 14 allowed any logged-in user)
        if not word_id or not dictionary_id or not self._can_edit(dictionary_id):
            return go_back()
        meaning = kwargs['meaning'].strip().lower()
        Meaning = request.env['openbiblica.meaning'].sudo()
        if not Meaning.search([('name', '=', meaning), ("dictionary_id", "=", dictionary_id.id),
                               ("word_id", "=", word_id.id)], limit=1):
            Meaning.create({
                'name': meaning,
                'dictionary_id': dictionary_id.id,
                'word_id': word_id.id,
                'create_id': request.env.user.id,
            })
        return go_back()

    @http.route(['/word/<model("openbiblica.word"):word_id>',
                 '/word/<model("openbiblica.word"):word_id>/page/<int:page>'],
                type='http', auth="public", website=True)
    def view_word(self, word_id=None, page=1, **kwargs):
        """Verses containing the word (this page was broken in the Odoo 14 version)."""
        if not word_id:
            return request.redirect(MY_HOME)
        Verse = request.env['openbiblica.verse']
        domain = [('content', 'ilike', word_id.name), ('lang_id', '=', word_id.lang_id.id)]
        total = Verse.search_count(domain)
        pager = make_pager('/word/%s' % slug(word_id), total, page, self._items_per_page)
        results = Verse.search(domain, offset=(page - 1) * self._items_per_page, limit=self._items_per_page)

        values = {
            'user_id': request.env.user,
            'word_id': word_id,
            'results': results,
            'pager': pager,
            'total': total,
            'page': page,
        }
        return request.render("openbiblica_odoo.view_word", values)

    @http.route(['/meaning/<model("openbiblica.meaning"):meaning_id>',
                 '/meaning/<model("openbiblica.meaning"):meaning_id>/page/<int:page>'],
                type='http', auth="public", website=True)
    def view_meaning(self, meaning_id=None, page=1, **kwargs):
        if not meaning_id:
            return request.redirect(MY_HOME)
        Meaning = request.env['openbiblica.meaning']
        domain = [('dictionary_id', '=', meaning_id.dictionary_id.id), ('name', 'ilike', meaning_id.name)]
        total = Meaning.search_count(domain)
        pager = make_pager('/meaning/%s' % slug(meaning_id), total, page, self._items_per_page)
        results = Meaning.search(domain, offset=(page - 1) * self._items_per_page, limit=self._items_per_page)

        values = {
            'user_id': request.env.user,
            'meaning_id': meaning_id,
            'results': results,
            'pager': pager,
            'total': total,
            'page': page,
        }
        return request.render("openbiblica_odoo.view_meaning", values)

    @http.route(['/add/dictionaryteam'], type='http', auth="user", methods=['POST'], website=True)
    def add_dictionaryteam(self, **kwargs):
        dictionary_id = request.env['openbiblica.dictionary'].sudo().browse(
            to_int(kwargs.get('dictionary_id'))).exists()
        if dictionary_id and dictionary_id.create_id == request.env.user and kwargs.get('email'):
            team_id = request.env['res.users'].sudo().search([('email', '=', kwargs['email'])], limit=1)
            if team_id:
                dictionary_id.team_ids = [(4, team_id.id)]
        return go_back()

    @http.route(['/remove/dictionaryteam/<model("openbiblica.dictionary"):dictionary_id>/<model("res.users"):team_id>'],
                type='http', auth="user", website=True, methods=['POST'])
    def remove_dictionaryteam(self, dictionary_id=None, team_id=None, **kwargs):
        if dictionary_id.create_id == request.env.user:
            dictionary_id.sudo().team_ids = [(3, team_id.id)]
        return go_back()
