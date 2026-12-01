# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging

from odoo import http
from odoo.http import request

from .common import JSONRPC, MY_HOME, clean_direction, go_back, make_pager, slug, to_int, upload_to_binary

_logger = logging.getLogger(__name__)


class WebsiteBiblica(http.Controller):
    _items_per_page = 20
    _verse_per_page = 10

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------
    def _english_lang_id(self):
        return request.env['openbiblica.lang'].sudo().search([("name", "=", "English")], limit=1).id

    def _get_or_create_lang(self, kwargs):
        Lang = request.env['openbiblica.lang'].sudo()
        if kwargs.get('lang_name'):
            lang = Lang.search([("name", "=", kwargs['lang_name'])], limit=1)
            if not lang:
                lang = Lang.create({
                    'name': kwargs['lang_name'],
                    'direction': clean_direction(kwargs.get('direction')),
                })
            return lang
        if to_int(kwargs.get('lang_id')):
            return Lang.browse(to_int(kwargs['lang_id'])).exists()
        return Lang

    # ------------------------------------------------------------------
    # my projects (replaces the Odoo 14 inheritance of portal.portal_my_home)
    # ------------------------------------------------------------------
    @http.route(MY_HOME, type='http', auth="user", website=True)
    def my_projects(self, **kwargs):
        return request.render("openbiblica_odoo.my_projects", {'user_id': request.env.user})

    # ------------------------------------------------------------------
    # bible
    # ------------------------------------------------------------------
    @http.route('/bibles', type='http', auth="public", website=True)
    def biblicas(self, **kwargs):
        values = {
            'biblicas': request.env['openbiblica.bible'].sudo().search([]),
        }
        return request.render("openbiblica_odoo.biblicas", values)

    @http.route('/create/bible', type='http', auth="user", website=True)
    def create_biblica(self, **kwargs):
        values = {
            'langs': request.env['openbiblica.lang'].sudo().search([]),
        }
        return request.render("openbiblica_odoo.bible_editor", values)

    @http.route(['/save/bible'], type='http', auth="user", methods=['POST'], website=True)
    def save_biblica(self, **kwargs):
        user_id = request.env.user
        lang_id = self._get_or_create_lang(kwargs)
        if not lang_id:
            return go_back()
        if to_int(kwargs.get('bible_id')):
            bible_id = request.env['openbiblica.bible'].sudo().browse(to_int(kwargs['bible_id'])).exists()
            if not bible_id or bible_id.create_id != user_id:
                return request.redirect(MY_HOME)
            bible_id.write({
                'name': kwargs.get('name'),
                'description': kwargs.get('description'),
                'lang_id': lang_id.id,
            })
        else:
            bible_id = request.env['openbiblica.bible'].sudo().create({
                'name': kwargs.get('name'),
                'description': kwargs.get('description'),
                'create_id': user_id.id,
                'lang_id': lang_id.id,
            })
        return request.redirect('/bible/%s' % slug(bible_id))

    @http.route('/edit/bible', type='http', auth="user", website=True)
    def edit_biblica(self, **kwargs):
        bible_id = request.env['openbiblica.bible'].sudo().browse(to_int(kwargs.get('bible_id'))).exists()
        if bible_id and bible_id._can_edit(request.env.user):
            values = {
                'bible_id': bible_id,
                'langs': request.env['openbiblica.lang'].sudo().search([]),
            }
            return request.render("openbiblica_odoo.bible_editor", values)
        return go_back()

    @http.route(['/remove/bible/<model("openbiblica.bible"):bible_id>'], type='http', auth='user', website=True, methods=['POST'])
    def remove_biblica(self, bible_id=None, **kwargs):
        bible_id = bible_id.sudo()
        if bible_id.create_id == request.env.user:
            while bible_id.book_ids:
                book_id = bible_id.book_ids[0]
                if not book_id.chapter_ids:
                    book_id.files = False
                    book_id.unlink()
                    continue
                values = {
                    'chapter_id': book_id.chapter_ids[0].id,
                    'bible_id': bible_id.id,
                }
                return request.render("openbiblica_odoo.remove", values)
            bible_id.unlink()
            return request.redirect(MY_HOME)
        return request.redirect('/')

    @http.route(['/bible/<model("openbiblica.bible"):bible_id>',
                 '/bible/<model("openbiblica.bible"):bible_id>/page/<int:page>'],
                type='http', auth="public", website=True)
    def view_biblica(self, bible_id=None, page=1, **kwargs):
        values = {
            'user_id': request.env.user,
            'bible_id': bible_id,
        }
        return request.render("openbiblica_odoo.view_biblica", values)

    # ------------------------------------------------------------------
    # book
    # ------------------------------------------------------------------
    @http.route(['/add/book'], type='http', auth="user", website=True)
    def add_book(self, **kwargs):
        bible_id = request.env['openbiblica.bible'].sudo().browse(to_int(kwargs.get('bible_id'))).exists()
        if bible_id and bible_id._can_edit(request.env.user):
            values = {
                'user_id': request.env.user,
                'bible_id': bible_id,
                'sequence': len(bible_id.book_ids) + 1,
                'name': kwargs.get('name'),
            }
            return request.render("openbiblica_odoo.book_form", values)
        return go_back()

    @http.route(['/save/book'], type='http', auth="user", methods=['POST'], website=True)
    def save_book(self, **kwargs):
        bible_id = request.env['openbiblica.bible'].sudo().browse(to_int(kwargs.get('bible_id'))).exists()
        user_id = request.env.user
        if not bible_id:
            return request.redirect('/bibles')
        if not bible_id._can_edit(user_id):
            return request.redirect('/bible/%s' % slug(bible_id))
        vals = {
            'name': kwargs.get('name'),
            'description': kwargs.get('description'),
            'title_id': kwargs.get('title_id'),
            'title_ide': kwargs.get('title_ide'),
            'title': kwargs.get('title'),
            'title_short': kwargs.get('title_short'),
            'title_abrv': kwargs.get('title_abrv'),
        }
        if to_int(kwargs.get('source_book_id')):
            vals['source_id'] = to_int(kwargs['source_book_id'])
        if to_int(kwargs.get('dictionary_id')):
            vals['dictionary_id'] = to_int(kwargs['dictionary_id'])
        book_id = request.env['openbiblica.book'].sudo().browse(to_int(kwargs.get('book_id'))).exists()
        if book_id:
            book_id.write(vals)
        else:
            vals.update({
                'sequence': to_int(kwargs.get('sequence')) or len(bible_id.book_ids) + 1,
                'create_id': user_id.id,
                'bible_id': bible_id.id,
            })
            book_id = request.env['openbiblica.book'].sudo().create(vals)
        upload = kwargs.get('files')
        if upload and getattr(upload, 'filename', None):
            book_id.files = upload_to_binary(upload)
        return request.redirect('/book/%s' % slug(book_id))

    def _swap_sequence(self, record, domain, new_seq):
        other = record.search(domain + [('sequence', '=', new_seq)])
        other.write({'sequence': record.sequence})
        record.write({'sequence': new_seq})

    @http.route(['/up/book/<model("openbiblica.book"):book_id>'], type='http', auth="user", website=True, methods=['POST'])
    def up_book(self, book_id=None, **kwargs):
        book_id = book_id.sudo()
        bible_id = book_id.bible_id
        if book_id._can_edit(request.env.user) and book_id.sequence != 1:
            self._swap_sequence(book_id, [('bible_id', '=', bible_id.id)], book_id.sequence - 1)
        return request.redirect('/bible/%s' % slug(bible_id))

    @http.route(['/down/book/<model("openbiblica.book"):book_id>'], type='http', auth="user", website=True, methods=['POST'])
    def down_book(self, book_id=None, **kwargs):
        book_id = book_id.sudo()
        bible_id = book_id.bible_id
        if book_id._can_edit(request.env.user) and book_id.sequence != len(bible_id.book_ids):
            self._swap_sequence(book_id, [('bible_id', '=', bible_id.id)], book_id.sequence + 1)
        return request.redirect('/bible/%s' % slug(bible_id))

    @http.route(['/edit/book/<model("openbiblica.book"):book_id>'], type='http', auth="user", website=True)
    def edit_book(self, book_id=None, **kwargs):
        bible_id = book_id.bible_id
        if book_id.sudo()._can_edit(request.env.user):
            values = {
                'user_id': request.env.user,
                'book_id': book_id,
                'bible_id': bible_id,
            }
            return request.render("openbiblica_odoo.book_form", values)
        return request.redirect('/bible/%s' % slug(bible_id))

    @http.route(['/remove/book/<model("openbiblica.book"):book_id>'], type='http', auth="user", website=True, methods=['POST'])
    def remove_book(self, book_id=None, **kwargs):
        book_id = book_id.sudo()
        if book_id._can_edit(request.env.user):
            bible_id = book_id.bible_id
            next_books = book_id.search([('bible_id', '=', bible_id.id), ('sequence', '>', book_id.sequence)])
            for book in next_books:
                book.sequence = book.sequence - 1
            if book_id.chapter_ids:
                values = {
                    'chapter_id': book_id.chapter_ids[0].id,
                }
                return request.render("openbiblica_odoo.remove", values)
            book_id.files = False
            book_id.unlink()
            return request.redirect('/bible/%s' % slug(bible_id))
        return request.redirect('/')

    @http.route(['/book/<model("openbiblica.book"):book_id>',
                 '/book/<model("openbiblica.book"):book_id>/page/<int:page>'],
                type='http', auth="public", website=True)
    def view_book(self, book_id=None, page=1, **kwargs):
        bible_id = book_id.bible_id
        Book = request.env['openbiblica.book'].sudo()
        seq = book_id.sequence
        values = {
            'user_id': request.env.user,
            'book_id': book_id,
            'bible_id': bible_id,
            'chapter_ids': book_id.chapter_ids,
            'prev_id': Book.search([('bible_id', '=', bible_id.id), ('sequence', '=', seq - 1)], limit=1),
            'next_id': Book.search([('bible_id', '=', bible_id.id), ('sequence', '=', seq + 1)], limit=1),
        }
        return request.render("openbiblica_odoo.view_book", values)

    # ------------------------------------------------------------------
    # chapter
    # ------------------------------------------------------------------
    @http.route(['/chapter/<model("openbiblica.chapter"):chapter_id>',
                 '/chapter/<model("openbiblica.chapter"):chapter_id>/<model("openbiblica.lang"):lg_id>',
                 '/chapter/<model("openbiblica.chapter"):chapter_id>/page/<int:page>',
                 '/chapter/<model("openbiblica.chapter"):chapter_id>/page/<int:page>/<model("openbiblica.lang"):lg_id>',
                 ], type='http', auth="public", website=True, csrf=False)
    def view_chapter(self, chapter_id=None, lg_id=None, page=1, **kwargs):
        Chapter = request.env['openbiblica.chapter'].sudo()
        seq = chapter_id.sequence
        prev_id = Chapter.search([('book_id', '=', chapter_id.book_id.id), ('sequence', '=', seq - 1)], limit=1)
        next_id = Chapter.search([('book_id', '=', chapter_id.book_id.id), ('sequence', '=', seq + 1)], limit=1)

        if to_int(kwargs.get('select_lang')):
            s_lang = to_int(kwargs['select_lang'])
        elif lg_id:
            s_lang = lg_id.id
        elif not chapter_id.source_id:
            s_lang = self._english_lang_id()
        else:
            s_lang = chapter_id.lang_id.id

        if to_int(kwargs.get('select_source')):
            source = Chapter.search([('book_id', '=', to_int(kwargs['select_source'])),
                                     ('sequence', '=', seq)], limit=1)
        else:
            source = chapter_id.source_id

        Verse = request.env['openbiblica.verse']
        if source and len(source.verse_ids) > len(chapter_id.verse_ids):
            verse_domain = [('chapter_id', '=', source.id)]
        else:
            verse_domain = [('chapter_id', '=', chapter_id.id)]

        verse_total = Verse.search_count(verse_domain)
        verse_pager = make_pager('/chapter/%s' % slug(chapter_id), verse_total, page, self._verse_per_page)
        verse_results = Verse.search(verse_domain, offset=(page - 1) * self._verse_per_page,
                                     limit=self._verse_per_page)

        values = {
            'user_id': request.env.user,
            's_lang': s_lang,
            'langs': request.env['openbiblica.lang'].sudo().search([]),
            'source_id': source,
            'chapter_id': chapter_id,
            'book_id': chapter_id.book_id,
            'bible_id': chapter_id.bible_id,
            'prev_id': prev_id,
            'next_id': next_id,
            'verse_results': verse_results,
            'verse_pager': verse_pager,
            'verse_total': verse_total,
            'page': page,
        }
        return request.render("openbiblica_odoo.view_chapter", values)

    @http.route(['/add/chapter'], type='http', auth='user', methods=['POST'], website=True)
    def add_chapter(self, **kwargs):
        user_id = request.env.user
        book_id = request.env['openbiblica.book'].sudo().browse(to_int(kwargs.get('book_id'))).exists()
        if book_id and book_id._can_edit(user_id):
            request.env['openbiblica.chapter'].sudo().create({
                'name': kwargs.get('name'),
                'sequence': len(book_id.chapter_ids) + 1,
                'book_id': book_id.id,
                'create_id': user_id.id,
            })
        return go_back()

    @http.route(['/up/chapter/<model("openbiblica.chapter"):chapter_id>'], type='http', auth="user", website=True, methods=['POST'])
    def up_chapter(self, chapter_id=None, **kwargs):
        chapter_id = chapter_id.sudo()
        book_id = chapter_id.book_id
        if chapter_id._can_edit(request.env.user) and chapter_id.sequence != 1:
            self._swap_sequence(chapter_id, [('book_id', '=', book_id.id)], chapter_id.sequence - 1)
        return request.redirect('/book/%s' % slug(book_id))

    @http.route(['/down/chapter/<model("openbiblica.chapter"):chapter_id>'], type='http', auth="user", website=True, methods=['POST'])
    def down_chapter(self, chapter_id=None, **kwargs):
        chapter_id = chapter_id.sudo()
        book_id = chapter_id.book_id
        if chapter_id._can_edit(request.env.user) and chapter_id.sequence != len(book_id.chapter_ids):
            self._swap_sequence(chapter_id, [('book_id', '=', book_id.id)], chapter_id.sequence + 1)
        return request.redirect('/book/%s' % slug(book_id))

    @http.route(['/edit/chapter'], type='http', auth="user", methods=['POST'], website=True)
    def edit_chapter(self, **kwargs):
        chapter_id = request.env['openbiblica.chapter'].sudo().browse(to_int(kwargs.get('chapter_id'))).exists()
        if not chapter_id:
            return go_back()
        if chapter_id._can_edit(request.env.user):
            chapter_id.name = kwargs.get('name')
        return request.redirect('/book/%s' % slug(chapter_id.book_id))

    @http.route(['/remove/chapter/<model("openbiblica.chapter"):chapter_id>'], type='http', auth="user", website=True, methods=['POST'])
    def remove_chapter(self, chapter_id=None, **kwargs):
        chapter_id = chapter_id.sudo()
        book_id = chapter_id.book_id
        if chapter_id._can_edit(request.env.user):
            next_chapters = chapter_id.search([('book_id', '=', book_id.id), ('sequence', '>', chapter_id.sequence)])
            for chapter in next_chapters:
                chapter.sequence = chapter.sequence - 1
            chapter_id.verse_ids.unlink()
            chapter_id.unlink()
        return request.redirect('/book/%s' % slug(book_id))

    # ------------------------------------------------------------------
    # verse
    # ------------------------------------------------------------------
    @http.route(['/verse/<model("openbiblica.verse"):verse_id>',
                 '/verse/<model("openbiblica.verse"):verse_id>/<int:lang_id>',
                 ], type='http', auth="public", website=True, csrf=False)
    def view_verse(self, verse_id=None, lang_id=None, **kwargs):
        if to_int(kwargs.get('select_lang')):
            s_lang = to_int(kwargs['select_lang'])
        elif lang_id:
            s_lang = lang_id
        elif not verse_id.source_id:
            s_lang = self._english_lang_id()
        else:
            s_lang = verse_id.lang_id.id

        Verse = request.env['openbiblica.verse'].sudo()
        seq = verse_id.sequence
        prev_id = Verse.search([('chapter_id', '=', verse_id.chapter_id.id), ('sequence', '=', seq - 1)], limit=1)
        next_id = Verse.search([('chapter_id', '=', verse_id.chapter_id.id), ('sequence', '=', seq + 1)], limit=1)

        if to_int(kwargs.get('select_source')):
            source = Verse.search([
                ('book_id', '=', to_int(kwargs['select_source'])),
                ('chapter_id.sequence', '=', verse_id.chapter_id.sequence),
                ('sequence', '=', seq)], limit=1)
        else:
            source = verse_id.source_id
        values = {
            'user_id': request.env.user,
            's_lang': s_lang,
            'langs': request.env['openbiblica.lang'].sudo().search([]),
            'source_id': source,
            'verse_id': verse_id,
            'chapter_id': verse_id.chapter_id,
            'book_id': verse_id.book_id,
            'bible_id': verse_id.bible_id,
            'prev_id': prev_id,
            'next_id': next_id,
        }
        return request.render("openbiblica_odoo.view_verse", values)

    @http.route(['/add/verse'], type='http', auth='user', methods=['POST'], website=True)
    def add_verse(self, **kwargs):
        user_id = request.env.user
        chapter_id = request.env['openbiblica.chapter'].sudo().browse(to_int(kwargs.get('chapter_id'))).exists()
        if chapter_id and chapter_id._can_edit(user_id):
            verse_id = request.env['openbiblica.verse'].sudo().create({
                'content': kwargs.get('content'),
                'chapter': kwargs.get('chapter'),
                # the add form posts "name", the Odoo 14 controller read "verse": accept both
                'name': kwargs.get('name') or kwargs.get('verse'),
                'sequence': len(chapter_id.verse_ids) + 1,
                'chapter_id': chapter_id.id,
                'create_id': user_id.id,
            })
            if chapter_id.is_interlinear:
                verse_id._interlinearing_verse(create=True)
        return go_back()

    @http.route(['/up/verse/<model("openbiblica.verse"):verse_id>'], type='http', auth="user", website=True, methods=['POST'])
    def up_verse(self, verse_id=None, **kwargs):
        verse_id = verse_id.sudo()
        chapter_id = verse_id.chapter_id
        if verse_id._can_edit(request.env.user) and verse_id.sequence != 1:
            self._swap_sequence(verse_id, [('chapter_id', '=', chapter_id.id)], verse_id.sequence - 1)
        return request.redirect('/chapter/%s' % slug(chapter_id))

    @http.route(['/down/verse/<model("openbiblica.verse"):verse_id>'], type='http', auth="user", website=True, methods=['POST'])
    def down_verse(self, verse_id=None, **kwargs):
        verse_id = verse_id.sudo()
        chapter_id = verse_id.chapter_id
        if verse_id._can_edit(request.env.user) and verse_id.sequence != len(chapter_id.verse_ids):
            self._swap_sequence(verse_id, [('chapter_id', '=', chapter_id.id)], verse_id.sequence + 1)
        return request.redirect('/chapter/%s' % slug(chapter_id))

    @http.route(['/edit/verse'], type='http', auth="user", methods=['POST'], website=True)
    def edit_verse(self, **kwargs):
        verse_id = request.env['openbiblica.verse'].sudo().browse(to_int(kwargs.get('verse_id'))).exists()
        if verse_id and verse_id._can_edit(request.env.user):
            verse_id.write({
                'content': kwargs.get('content'),
                'chapter': kwargs.get('chapter'),
                'name': kwargs.get('verse'),
            })
            if verse_id.is_interlinear:
                verse_id._interlinearing_verse(create=True)
        return go_back()

    @http.route(['/remove/verse/<model("openbiblica.verse"):verse_id>'], type='http', auth="user", website=True, methods=['POST'])
    def remove_verse(self, verse_id=None, **kwargs):
        verse_id = verse_id.sudo()
        chapter_id = verse_id.chapter_id
        if verse_id._can_edit(request.env.user):
            next_verses = verse_id.search([('chapter_id', '=', chapter_id.id), ('sequence', '>', verse_id.sequence)])
            for verse in next_verses:
                verse.sequence = verse.sequence - 1
            verse_id.unlink()
        return request.redirect('/chapter/%s' % slug(chapter_id))

    @http.route(['/remove/p/'], type=JSONRPC, auth="user", website=True)
    def remove_p(self, chapter_id=None, bible_id=None, **kwargs):
        """Delete a bible/book chapter by chapter (called repeatedly by the JS)."""
        user = request.env.user
        chapter_id = request.env['openbiblica.chapter'].sudo().browse(to_int(chapter_id)).exists()
        if not chapter_id or not chapter_id._can_edit(user):
            return {}
        book_id = chapter_id.book_id
        chapter_id.verse_ids.unlink()
        chapter_id.unlink()

        if book_id.chapter_ids:
            return {
                'chapter_id': book_id.chapter_ids[0].id,
                'bible_id': bible_id,
            }

        bible = book_id.bible_id
        book_id.files = False
        book_id.unlink()

        if not bible_id:
            return {'bible_id': bible.id}

        for book in bible.book_ids:
            if not book.chapter_ids:
                book.files = False
                book.unlink()
                continue
            return {
                'chapter_id': book.chapter_ids[0].id,
                'bible_id': bible_id,
            }

        if bible.create_id == user:
            bible.unlink()
        return {}

    # ------------------------------------------------------------------
    # search
    # ------------------------------------------------------------------
    @http.route(['/search/',
                 '/search/page/<int:page>',
                 '/search/word/<string:keyword>',
                 '/search/word/<string:keyword>/page/<int:page>',
                 '/search/bible/<model("openbiblica.bible"):bible_id>/word/<string:keyword>',
                 '/search/bible/<model("openbiblica.bible"):bible_id>/word/<string:keyword>/page/<int:page>',
                 '/search/lang/<int:s_lang>',
                 ], type='http', auth="public", website=True, csrf=False)
    def search(self, page=1, keyword=None, s_lang=None, bible_id=None, **kwargs):
        if kwargs.get('keyword'):
            keyword = kwargs.get('keyword')
        if not s_lang:
            s_lang = self._english_lang_id()

        Verse = request.env['openbiblica.verse']
        if to_int(kwargs.get('ver_id')):
            return request.redirect('/verse/%s' % slug(Verse.sudo().browse(to_int(kwargs['ver_id']))))

        if not keyword:
            if to_int(kwargs.get('chap_id')):
                return request.redirect('/chapter/%s' % slug(
                    request.env['openbiblica.chapter'].sudo().browse(to_int(kwargs['chap_id']))))
            if to_int(kwargs.get('boo_id')):
                return request.redirect('/book/%s' % slug(
                    request.env['openbiblica.book'].sudo().browse(to_int(kwargs['boo_id']))))
            if to_int(kwargs.get('bib_id')):
                return request.redirect('/bible/%s' % slug(
                    request.env['openbiblica.bible'].sudo().browse(to_int(kwargs['bib_id']))))
            return go_back()

        domain = []
        url_args = {}
        values = {}

        keyword = keyword.replace('.', ' ')
        url_args['keyword'] = keyword
        for srch in keyword.split():
            domain += [('content', 'ilike', srch)]

        if to_int(kwargs.get('chap_id')):
            chapter_id = request.env['openbiblica.chapter'].sudo().browse(to_int(kwargs['chap_id']))
            url_args['chap_id'] = chapter_id.id
            values.update(chapter_id=chapter_id, book_id=chapter_id.book_id, bible_id=chapter_id.bible_id)
            domain += [('chapter_id', '=', chapter_id.id)]
        elif to_int(kwargs.get('boo_id')):
            book_id = request.env['openbiblica.book'].sudo().browse(to_int(kwargs['boo_id']))
            url_args['boo_id'] = book_id.id
            values.update(book_id=book_id, bible_id=book_id.bible_id)
            domain += [('book_id', '=', book_id.id)]
        elif to_int(kwargs.get('bib_id')) or bible_id:
            bible_id = bible_id or request.env['openbiblica.bible'].sudo().browse(to_int(kwargs['bib_id']))
            url_args['bib_id'] = bible_id.id
            values['bible_id'] = bible_id
            domain += [('bible_id', '=', bible_id.id)]
        elif to_int(kwargs.get('langu_id')):
            lang_id = request.env['openbiblica.lang'].sudo().browse(to_int(kwargs['langu_id']))
            url_args['langu_id'] = lang_id.id
            values['lang_id'] = lang_id
            domain += [('lang_id', '=', lang_id.id)]

        total = Verse.search_count(domain)
        pager = make_pager('/search', total, page, self._items_per_page, url_args)
        results = Verse.search(domain, offset=(page - 1) * self._items_per_page, limit=self._items_per_page)

        values.update({
            'user': request.env.user,
            'results': results,
            'pager': pager,
            'keyword': keyword,
            'total': total,
            's_lang': s_lang,
        })
        return request.render("openbiblica_odoo.view_search", values)

    # ------------------------------------------------------------------
    # team
    # ------------------------------------------------------------------
    @http.route(['/add/bibleteam'], type='http', auth="user", methods=['POST'], website=True)
    def add_bibleteam(self, **kwargs):
        bible_id = request.env['openbiblica.bible'].sudo().browse(to_int(kwargs.get('bible_id'))).exists()
        if bible_id and bible_id.create_id == request.env.user and kwargs.get('email'):
            team_id = request.env['res.users'].sudo().search([('email', '=', kwargs['email'])], limit=1)
            if team_id:
                bible_id.team_ids = [(4, team_id.id)]
        return go_back()

    @http.route(['/remove/bibleteam/<model("openbiblica.bible"):bible_id>/<model("res.users"):team_id>'],
                type='http', auth="user", website=True, methods=['POST'])
    def remove_bibleteam(self, bible_id=None, team_id=None, **kwargs):
        if bible_id.create_id == request.env.user:
            bible_id.sudo().team_ids = [(3, team_id.id)]
        return go_back()
