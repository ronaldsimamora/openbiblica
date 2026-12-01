# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging

from odoo import http
from odoo.http import request

from ..models.bible import split_words
from .common import JSONRPC, clean_direction, go_back, post_next, read_binary_text, slug, to_int, write_binary_text

_logger = logging.getLogger(__name__)

CHAPTER_MARK = '\\c'


class WebsiteInstaller(http.Controller):

    # ------------------------------------------------------------------
    # USFM import
    # ------------------------------------------------------------------
    def _install_content(self, content, book_id, user_id, chapter_id):
        """Import a chunk of USFM lines (the parser lives on ``openbiblica.book``)."""
        chapter = book_id._install_usfm_lines(content, user_id, chapter_id)
        return {
            'chapter': chapter,
            'book_id': book_id,
        }

    def _finish_or_continue(self, book_id, bible_id, rest, n_values):
        if rest:
            write_binary_text(book_id, 'rest', rest)
            if bible_id:
                return request.render("openbiblica_odoo.install_next_b", n_values)
            return request.render("openbiblica_odoo.install_next", n_values)
        book_id.write({'rest': False, 'is_installed': True})
        return None

    @http.route(['/install/usfm/<model("openbiblica.book"):book_id>',
                 '/install/usfm/<model("openbiblica.book"):book_id>/<model("openbiblica.bible"):bible_id>'
                 ], type='http', auth="user", website=True, methods=['POST'])
    def install_usfm(self, book_id=None, bible_id=None, **kwargs):
        user_id = request.env.user
        book_id = book_id.sudo()
        if book_id._can_edit(user_id) and book_id.files:
            if book_id.chapter_ids:
                if bible_id:
                    return request.redirect('/cleaning/%s/%s' % (slug(book_id), slug(bible_id)))
                return request.redirect('/cleaning/%s' % slug(book_id))
            content = read_binary_text(book_id, 'files')
            content, mid, rest = content.partition(CHAPTER_MARK)
            rest = mid + rest
            n_values = self._install_content(content.splitlines(), book_id, user_id, None)
            response = self._finish_or_continue(book_id, bible_id, rest, n_values)
            if response:
                return response
        if bible_id:
            return post_next('/install/b/usfm/%s' % slug(bible_id), 'Installing the next book...')
        return request.redirect('/book/%s' % slug(book_id))

    @http.route(['/install/continue/usfm/<model("openbiblica.book"):book_id>',
                 '/install/continue/usfm/<model("openbiblica.book"):book_id>/<model("openbiblica.bible"):bible_id>'
                 ], type='http', auth="user", website=True, methods=['POST'])
    def cont_install_usfm(self, book_id=None, bible_id=None, **kwargs):
        user_id = request.env.user
        book_id = book_id.sudo()
        if book_id._can_edit(user_id) and book_id.rest:
            text = read_binary_text(book_id, 'rest')
            _before, header, content = text.partition(CHAPTER_MARK)
            text, mid, rest = content.partition(CHAPTER_MARK)
            rest = mid + rest
            _c, _sep, temp = text.partition(" ")
            chapter, _sep, _temp = temp.partition(" ")
            lines = (header + text).splitlines()

            Chapter = request.env['openbiblica.chapter'].sudo()
            Verse = request.env['openbiblica.verse'].sudo()
            last_chapter_id = Chapter.search([('book_id', '=', book_id.id)])[-1:]
            if last_chapter_id:
                first_verse = Verse.search([('chapter_id', '=', last_chapter_id.id),
                                            ('chapter', '!=', False)], limit=1)
                # this chapter was (partially) imported already: re-import it
                if first_verse and chapter == first_verse.chapter:
                    last_chapter_id.verse_ids.unlink()
                    prev_chapter_id = Chapter.search([('book_id', '=', book_id.id),
                                                      ('sequence', '=', last_chapter_id.sequence - 1)], limit=1)
                    last_chapter_id.unlink()
                    last_chapter_id = prev_chapter_id

            n_values = self._install_content(lines, book_id, user_id, last_chapter_id or None)
            response = self._finish_or_continue(book_id, bible_id, rest, n_values)
            if response:
                return response
        if bible_id:
            return post_next('/install/b/usfm/%s' % slug(bible_id), 'Installing the next book...')
        return request.redirect('/book/%s' % slug(book_id))

    @http.route(['/cleaning/<model("openbiblica.book"):book_id>',
                 '/cleaning/<model("openbiblica.book"):book_id>/<model("openbiblica.bible"):bible_id>'
                 ], type='http', auth="user", website=True)
    def cleaning(self, book_id=None, bible_id=None, **kwargs):
        if book_id.sudo()._can_edit(request.env.user) and book_id.chapter_ids:
            values = {
                'chapter_id': book_id.chapter_ids[0].id,
                'book_id': book_id,
                'bible_id': bible_id,
            }
            return request.render("openbiblica_odoo.cleaning", values)
        return request.redirect('/book/%s' % slug(book_id))

    @http.route(['/cleaning/p/'], type=JSONRPC, auth="user", website=True)
    def cleaning_p(self, chapter_id=None, **kwargs):
        """Remove the chapters of a book one by one before re-installing its USFM file.

        The Odoo 14 JS called this route but it was never implemented.
        """
        chapter_id = request.env['openbiblica.chapter'].sudo().browse(to_int(chapter_id)).exists()
        if not chapter_id or not chapter_id._can_edit(request.env.user):
            return {}
        book_id = chapter_id.book_id
        chapter_id.verse_ids.unlink()
        chapter_id.unlink()
        if book_id.chapter_ids:
            return {'chapter_id': book_id.chapter_ids[0].id}
        book_id.write({'rest': False, 'is_installed': False})
        return {}

    @http.route(['/install/b/usfm/<model("openbiblica.bible"):bible_id>'], type='http', auth="user", website=True, methods=['POST'])
    def b_install_usfm(self, bible_id=None, **kwargs):
        bible_id = bible_id.sudo()
        if bible_id._can_edit(request.env.user):
            book_ids = request.env['openbiblica.book'].sudo().search([
                ('bible_id', '=', bible_id.id),
                ('is_installed', '=', False)]).filtered('files')
            if not book_ids:
                bible_id.is_installed = True
                return request.redirect('/bible/%s' % slug(bible_id))
            book_id = book_ids[0]
            if book_id.rest:
                return post_next('/install/continue/usfm/%s/%s' % (slug(book_id), slug(bible_id)), 'Installing %s...' % book_id.name)
            return post_next('/install/usfm/%s/%s' % (slug(book_id), slug(bible_id)), 'Installing %s...' % book_id.name)
        return request.redirect('/bible/%s' % slug(bible_id))

    # ------------------------------------------------------------------
    # sources
    # ------------------------------------------------------------------
    def _sourcing(self, object_id, source_id):
        object_id.write({
            'source_id': source_id.id,
            'source_ids': [(4, source_id.id)],
        })

    def _sourcing_b_c(self, bible_id, s_book_id):
        return request.env['openbiblica.book'].sudo().create({
            'name': s_book_id.name,
            'sequence': s_book_id.sequence,
            'bible_id': bible_id.id,
            'create_id': bible_id.create_id.id,
            'source_id': s_book_id.id,
            'source_ids': [(4, s_book_id.id)],
        })

    def _sourcing_c_p(self, book_id, s_chapter_id):
        return request.env['openbiblica.chapter'].sudo().create({
            'name': s_chapter_id.name,
            'sequence': s_chapter_id.sequence,
            'book_id': book_id.id,
            'create_id': book_id.create_id.id,
            'source_id': s_chapter_id.id,
            'source_ids': [(4, s_chapter_id.id)],
        })

    def _sourcing_p_l(self, chapter_id, s_verse_id):
        request.env['openbiblica.verse'].sudo().create({
            'content': ' ',
            'chapter': s_verse_id.chapter or False,
            'name': s_verse_id.name or False,
            'sequence': s_verse_id.sequence,
            'chapter_id': chapter_id.id,
            'create_id': chapter_id.create_id.id,
            'source_id': s_verse_id.id,
            'source_ids': [(4, s_verse_id.id)],
        })

    def _get_book(self, book_id):
        return request.env['openbiblica.book'].sudo().browse(to_int(book_id)).exists()

    def _get_chapter(self, chapter_id):
        return request.env['openbiblica.chapter'].sudo().browse(to_int(chapter_id)).exists()

    def _next_book_step(self, book_id, s_chapter_id, bible_id, create_book, sync_book):
        """Shared tail of the chapter-by-chapter sourcing / copying loops."""
        Chapter = request.env['openbiblica.chapter'].sudo()
        Book = request.env['openbiblica.book'].sudo()
        s_book_id = s_chapter_id.book_id
        if s_chapter_id.sequence < len(s_book_id.chapter_ids):
            return {
                's_chapter_id': Chapter.search([('book_id', '=', s_book_id.id),
                                                ('sequence', '=', s_chapter_id.sequence + 1)], limit=1).id,
                'book_id': book_id.id,
                'bible_id': bible_id,
            }
        if not bible_id:
            return {'book_id': book_id.id}

        while s_book_id.sequence < len(s_book_id.bible_id.book_ids):
            next_s_book_id = Book.search([('bible_id', '=', s_book_id.bible_id.id),
                                          ('sequence', '=', s_book_id.sequence + 1)], limit=1)
            if not next_s_book_id:
                break
            next_book_id = Book.search([('bible_id', '=', book_id.bible_id.id),
                                        ('sequence', '=', next_s_book_id.sequence)], limit=1)
            if not next_book_id:
                next_book_id = create_book(book_id.bible_id, next_s_book_id)
            else:
                sync_book(next_book_id, next_s_book_id)
            if not next_s_book_id.chapter_ids:
                s_book_id = next_s_book_id
                continue
            return {
                's_chapter_id': next_s_book_id.chapter_ids[0].id,
                'book_id': next_book_id.id,
                'bible_id': bible_id,
            }
        return {'bible_id': bible_id}

    @http.route(['/submit/sourcing/'], type=JSONRPC, auth="user", website=True)
    def submit_sourcing(self, book_id=None, s_chapter_id=None, bible_id=None, **kwargs):
        book_id = self._get_book(book_id)
        s_chapter_id = self._get_chapter(s_chapter_id)
        if not book_id or not s_chapter_id or not book_id._can_edit(request.env.user):
            return {}
        Chapter = request.env['openbiblica.chapter'].sudo()
        Verse = request.env['openbiblica.verse'].sudo()
        chapter_id = Chapter.search([('book_id', '=', book_id.id), ('sequence', '=', s_chapter_id.sequence)],
                                    limit=1)
        if not chapter_id:
            chapter_id = self._sourcing_c_p(book_id, s_chapter_id)
        elif chapter_id.source_id != s_chapter_id:
            self._sourcing(chapter_id, s_chapter_id)

        for s_verse_id in s_chapter_id.verse_ids:
            verse_id = Verse.search([('chapter_id', '=', chapter_id.id), ('sequence', '=', s_verse_id.sequence)],
                                    limit=1)
            if not verse_id:
                self._sourcing_p_l(chapter_id, s_verse_id)
            elif verse_id.source_id != s_verse_id:
                self._sourcing(verse_id, s_verse_id)

        def sync_book(target, source):
            if target.source_id != source:
                self._sourcing(target, source)

        return self._next_book_step(book_id, s_chapter_id, bible_id, self._sourcing_b_c, sync_book)

    @http.route(['/sourcing/c'], type='http', auth="user", methods=['POST'], website=True)
    def sourcing_c(self, **kwargs):
        book_id = self._get_book(kwargs.get('book_id'))
        if book_id and book_id._can_edit(request.env.user):
            s_book_id = self._get_book(kwargs.get('source_book_id'))
            if not s_book_id:
                return go_back()
            if book_id.source_id != s_book_id:
                self._sourcing(book_id, s_book_id)
            if to_int(kwargs.get('dictionary_id')):
                book_id.dictionary_id = to_int(kwargs['dictionary_id'])
            if not s_book_id.chapter_ids:
                return request.redirect('/book/%s' % slug(book_id))
            values = {
                's_chapter_id': s_book_id.chapter_ids[0].id,
                'book_id': book_id.id,
            }
            return request.render("openbiblica_odoo.sourcing", values)
        return request.redirect('/book/%s' % slug(book_id)) if book_id else go_back()

    @http.route(['/sourcing/b'], type='http', auth="user", methods=['POST'], website=True)
    def sourcing_b(self, **kwargs):
        Bible = request.env['openbiblica.bible'].sudo()
        Book = request.env['openbiblica.book'].sudo()
        bible_id = Bible.browse(to_int(kwargs.get('bible_id'))).exists()
        if not bible_id:
            return go_back()
        if bible_id._can_edit(request.env.user):
            s_bible_id = Bible.browse(to_int(kwargs.get('bible'))).exists()
            if not s_bible_id:
                return go_back()
            if bible_id.source_id != s_bible_id:
                self._sourcing(bible_id, s_bible_id)
            for s_book_id in s_bible_id.book_ids:
                book_id = Book.search([('bible_id', '=', bible_id.id), ('sequence', '=', s_book_id.sequence)],
                                      limit=1)
                if not book_id:
                    self._sourcing_b_c(bible_id, s_book_id)
                elif book_id.source_id != s_book_id:
                    self._sourcing(book_id, s_book_id)
            s_book_ids = s_bible_id.book_ids.filtered('chapter_ids')
            if not s_book_ids:
                return request.redirect('/bible/%s' % slug(bible_id))
            s_book_id = s_book_ids[0]
            values = {
                's_chapter_id': s_book_id.chapter_ids[0].id,
                'book_id': Book.search([('bible_id', '=', bible_id.id),
                                        ('sequence', '=', s_book_id.sequence)], limit=1).id,
                'bible_id': bible_id.id,
            }
            return request.render("openbiblica_odoo.sourcing", values)
        return request.redirect('/bible/%s' % slug(bible_id))

    @http.route('/source/c/<int:book>', type='http', auth="user", website=True)
    def source_book(self, book=0, **kwargs):
        values = {
            'book_id': self._get_book(book),
            'user_id': request.env.user,
        }
        return request.render("openbiblica_odoo.source_book", values)

    @http.route('/source/b/<int:bible>', type='http', auth="user", website=True)
    def source_bible(self, bible=0, **kwargs):
        values = {
            'bible_id': request.env['openbiblica.bible'].sudo().browse(bible).exists(),
            'user_id': request.env.user,
        }
        return request.render("openbiblica_odoo.source_bible", values)

    @http.route(['/main/c/source/<model("openbiblica.book"):book_id>/<model("openbiblica.book"):source_id>'],
                type='http', auth='user', website=True, methods=['POST'])
    def main_book_source(self, book_id=None, source_id=None, **kwargs):
        """'Make this main source' button (linked in Odoo 14 but never implemented)."""
        book_id = book_id.sudo()
        if book_id._can_edit(request.env.user):
            self._sourcing(book_id, source_id)
        return request.redirect('/book/%s' % slug(book_id))

    @http.route(['/transto/book'], type='http', auth='user', methods=['POST'], website=True)
    def transto_book(self, **kwargs):
        user_id = request.env.user
        Bible = request.env['openbiblica.bible'].sudo()
        Book = request.env['openbiblica.book'].sudo()
        Lang = request.env['openbiblica.lang'].sudo()
        if to_int(kwargs.get('book_id')):
            book_id = self._get_book(kwargs['book_id'])
            if not book_id or book_id.create_id != user_id:
                return go_back()
        elif to_int(kwargs.get('bible_id')):
            bible_id = Bible.browse(to_int(kwargs['bible_id'])).exists()
            if not bible_id or bible_id.create_id != user_id or not kwargs.get('book_name'):
                return go_back()
            book_id = Book.create({
                'name': kwargs['book_name'],
                'sequence': len(bible_id.book_ids) + 1,
                'bible_id': bible_id.id,
                'create_id': bible_id.create_id.id,
            })
        else:
            if to_int(kwargs.get('lang_id')):
                lang_id = Lang.browse(to_int(kwargs['lang_id'])).exists()
            elif kwargs.get('lang_name'):
                lang_id = Lang.create({
                    'name': kwargs['lang_name'],
                    'direction': clean_direction(kwargs.get('direction')),
                })
            else:
                return go_back()
            if not lang_id or not kwargs.get('name') or not kwargs.get('book_name'):
                return go_back()
            bible_id = Bible.create({
                'name': kwargs['name'],
                'description': kwargs.get('description'),
                'create_id': user_id.id,
                'lang_id': lang_id.id,
            })
            book_id = Book.create({
                'name': kwargs['book_name'],
                'sequence': 1,
                'bible_id': bible_id.id,
                'create_id': bible_id.create_id.id,
            })
        book_id.files = False
        source_id = self._get_book(kwargs.get('s_book_id'))
        if not source_id:
            return request.redirect('/book/%s' % slug(book_id))
        if book_id.source_id != source_id:
            self._sourcing(book_id, source_id)
        if not source_id.chapter_ids:
            return request.redirect('/book/%s' % slug(book_id))
        values = {
            's_chapter_id': source_id.chapter_ids[0].id,
            'book_id': book_id.id,
        }
        return request.render("openbiblica_odoo.sourcing", values)

    # ------------------------------------------------------------------
    # copy content from a source
    # ------------------------------------------------------------------
    def _copy_verse_source(self, verse_id, source_id):
        verse_id.write({
            'content': source_id.content,
            'chapter': source_id.chapter,
            'name': source_id.name,
            'style': source_id.style,
            'align': source_id.align,
            'insert_paragraph': source_id.insert_paragraph,
        })

    def _copy_chapter_source(self, chapter_id, source_id):
        chapter_id.write({'name': source_id.name})

    def _copy_book_source(self, book_id, source_id):
        book_id.write({
            'name': source_id.name,
            'description': source_id.description,
            'title_id': source_id.title_id,
            'title_ide': source_id.title_ide,
            'title_short': source_id.title_short,
            'title_abrv': source_id.title_abrv,
        })

    def _copy_bible_source(self, bible_id, source_id):
        bible_id.write({
            'name': source_id.name,
            'description': source_id.description,
        })

    def _copying_p_l(self, chapter_id, s_verse_id):
        request.env['openbiblica.verse'].sudo().create({
            'content': s_verse_id.content,
            'chapter': s_verse_id.chapter or False,
            'name': s_verse_id.name or False,
            'sequence': s_verse_id.sequence,
            'style': s_verse_id.style,
            'align': s_verse_id.align,
            'insert_paragraph': s_verse_id.insert_paragraph,
            'chapter_id': chapter_id.id,
            'create_id': chapter_id.create_id.id,
            'source_id': s_verse_id.id,
            'source_ids': [(4, s_verse_id.id)],
        })

    def _copying_c_p(self, book_id, s_chapter_id):
        return self._sourcing_c_p(book_id, s_chapter_id)

    def _copying_b_c(self, bible_id, s_book_id):
        return request.env['openbiblica.book'].sudo().create({
            'name': s_book_id.name,
            'sequence': s_book_id.sequence,
            'description': s_book_id.description,
            'title_id': s_book_id.title_id,
            'title_ide': s_book_id.title_ide,
            'title_short': s_book_id.title_short,
            'title_abrv': s_book_id.title_abrv,
            'bible_id': bible_id.id,
            'create_id': bible_id.create_id.id,
            'source_id': s_book_id.id,
            'source_ids': [(4, s_book_id.id)],
        })

    def _copy_chapter_verses(self, chapter_id, s_chapter_id):
        Verse = request.env['openbiblica.verse'].sudo()
        for s_verse_id in s_chapter_id.verse_ids:
            verse_id = Verse.search([('chapter_id', '=', chapter_id.id), ('sequence', '=', s_verse_id.sequence)],
                                    limit=1)
            if not verse_id:
                self._copying_p_l(chapter_id, s_verse_id)
            else:
                self._copy_verse_source(verse_id, s_verse_id)

    @http.route(['/copying/source/'], type=JSONRPC, auth="user", website=True)
    def copying_source(self, book_id=None, s_chapter_id=None, bible_id=None, **kwargs):
        book_id = self._get_book(book_id)
        s_chapter_id = self._get_chapter(s_chapter_id)
        if not book_id or not s_chapter_id or not book_id._can_edit(request.env.user):
            return {}
        chapter_id = request.env['openbiblica.chapter'].sudo().search([
            ('book_id', '=', book_id.id), ('sequence', '=', s_chapter_id.sequence)], limit=1)
        if not chapter_id:
            chapter_id = self._copying_c_p(book_id, s_chapter_id)
        else:
            self._copy_chapter_source(chapter_id, s_chapter_id)
        self._copy_chapter_verses(chapter_id, s_chapter_id)
        return self._next_book_step(book_id, s_chapter_id, bible_id, self._copying_b_c, self._copy_book_source)

    @http.route(['/copy/c/source/<model("openbiblica.book"):book_id>/<model("openbiblica.book"):source_id>'],
                type='http', auth='user', website=True, methods=['POST'])
    def copy_book_source(self, book_id=None, source_id=None, **kwargs):
        book_id = book_id.sudo()
        if book_id._can_edit(request.env.user):
            self._copy_book_source(book_id, source_id)
            if not source_id.chapter_ids:
                return request.redirect('/book/%s' % slug(book_id))
            values = {
                's_chapter_id': source_id.chapter_ids[0].id,
                'book_id': book_id.id,
            }
            return request.render("openbiblica_odoo.copying", values)
        return go_back()

    @http.route(['/copy/b/source/<model("openbiblica.bible"):bible_id>/<model("openbiblica.bible"):source_id>'],
                type='http', auth='user', website=True, methods=['POST'])
    def copy_bible_source(self, bible_id=None, source_id=None, **kwargs):
        bible_id = bible_id.sudo()
        Book = request.env['openbiblica.book'].sudo()
        if bible_id._can_edit(request.env.user):
            self._copy_bible_source(bible_id, source_id)
            for s_book_id in source_id.book_ids:
                book_id = Book.search([('bible_id', '=', bible_id.id), ('sequence', '=', s_book_id.sequence)],
                                      limit=1)
                if not book_id:
                    self._copying_b_c(bible_id, s_book_id)
                else:
                    self._copy_book_source(book_id, s_book_id)
            s_book_ids = source_id.book_ids.filtered('chapter_ids')
            if not s_book_ids:
                return request.redirect('/bible/%s' % slug(bible_id))
            s_book_id = s_book_ids[0]
            values = {
                's_chapter_id': s_book_id.chapter_ids[0].id,
                'book_id': Book.search([('bible_id', '=', bible_id.id),
                                        ('sequence', '=', s_book_id.sequence)], limit=1).id,
                'bible_id': bible_id.id,
            }
            return request.render("openbiblica_odoo.copying", values)
        return go_back()

    @http.route(['/copy/p/source/<model("openbiblica.chapter"):chapter_id>/<model("openbiblica.chapter"):source_id>'],
                type='http', auth='user', website=True, methods=['POST'])
    def copy_chapter_source(self, chapter_id=None, source_id=None, **kwargs):
        chapter_id = chapter_id.sudo()
        if chapter_id._can_edit(request.env.user):
            self._copy_chapter_source(chapter_id, source_id)
            self._copy_chapter_verses(chapter_id, source_id)
        return go_back()

    @http.route(['/copy/l/source/<model("openbiblica.verse"):verse_id>/<model("openbiblica.verse"):source_id>'],
                type='http', auth='user', website=True, methods=['POST'])
    def copy_verse_source(self, verse_id=None, source_id=None, **kwargs):
        verse_id = verse_id.sudo()
        if verse_id._can_edit(request.env.user):
            self._copy_verse_source(verse_id, source_id)
        return go_back()

    # ------------------------------------------------------------------
    # remove a source
    # ------------------------------------------------------------------
    def _remove_source(self, record, source_id):
        vals = {'source_ids': [(3, source_id.id)]}
        if record.source_id == source_id:
            vals['source_id'] = False
        record.write(vals)

    @http.route(['/remove/source/'], type=JSONRPC, auth="user", website=True)
    def remove_source(self, book_id=None, s_chapter_id=None, bible_id=None, **kwargs):
        book_id = self._get_book(book_id)
        s_chapter_id = self._get_chapter(s_chapter_id)
        if not book_id or not s_chapter_id or not book_id._can_edit(request.env.user):
            return {}
        Chapter = request.env['openbiblica.chapter'].sudo()
        Verse = request.env['openbiblica.verse'].sudo()
        Book = request.env['openbiblica.book'].sudo()

        for chapter_id in Chapter.search([('book_id', '=', book_id.id), ('source_ids', 'in', s_chapter_id.id)]):
            for s_verse_id in s_chapter_id.verse_ids:
                for verse_id in Verse.search([('chapter_id', '=', chapter_id.id),
                                              ('source_ids', 'in', s_verse_id.id)]):
                    self._remove_source(verse_id, s_verse_id)
            self._remove_source(chapter_id, s_chapter_id)

        s_book_id = s_chapter_id.book_id
        if s_chapter_id.sequence < len(s_book_id.chapter_ids):
            return {
                's_chapter_id': Chapter.search([('book_id', '=', s_book_id.id),
                                                ('sequence', '=', s_chapter_id.sequence + 1)], limit=1).id,
                'book_id': book_id.id,
                'bible_id': bible_id,
            }

        self._remove_source(book_id, s_book_id)
        if not bible_id:
            return {'book_id': book_id.id}

        while s_book_id.sequence < len(s_book_id.bible_id.book_ids):
            next_s_book_id = Book.search([('bible_id', '=', s_book_id.bible_id.id),
                                          ('sequence', '=', s_book_id.sequence + 1)], limit=1)
            if not next_s_book_id:
                break
            s_book_id = next_s_book_id
            next_book_id = Book.search([('bible_id', '=', book_id.bible_id.id),
                                        ('source_ids', 'in', next_s_book_id.id)], limit=1)
            if not next_book_id:
                continue
            if not next_s_book_id.chapter_ids:
                self._remove_source(next_book_id, next_s_book_id)
                continue
            return {
                's_chapter_id': next_s_book_id.chapter_ids[0].id,
                'book_id': next_book_id.id,
                'bible_id': bible_id,
            }
        self._remove_source(book_id.bible_id, s_book_id.bible_id)
        return {'bible_id': bible_id}

    @http.route(['/remove/c/source/<model("openbiblica.book"):book_id>/<model("openbiblica.book"):source_id>'],
                type='http', auth='user', website=True, methods=['POST'])
    def remove_book_source(self, book_id=None, source_id=None, **kwargs):
        book_id = book_id.sudo()
        if book_id._can_edit(request.env.user):
            if not source_id.chapter_ids:
                self._remove_source(book_id, source_id)
                return request.redirect('/book/%s' % slug(book_id))
            values = {
                's_chapter_id': source_id.chapter_ids[0].id,
                'book_id': book_id.id,
            }
            return request.render("openbiblica_odoo.remove_source", values)
        return go_back()

    @http.route(['/remove/b/source/<model("openbiblica.bible"):bible_id>/<model("openbiblica.bible"):source_id>'],
                type='http', auth='user', website=True, methods=['POST'])
    def remove_bible_source(self, bible_id=None, source_id=None, **kwargs):
        bible_id = bible_id.sudo()
        Book = request.env['openbiblica.book'].sudo()
        if bible_id._can_edit(request.env.user):
            for s_book_id in source_id.book_ids:
                for book_id in Book.search([('bible_id', '=', bible_id.id), ('source_ids', 'in', s_book_id.id)]):
                    if s_book_id.chapter_ids:
                        values = {
                            's_chapter_id': s_book_id.chapter_ids[0].id,
                            'book_id': book_id.id,
                            'bible_id': bible_id.id,
                        }
                        return request.render("openbiblica_odoo.remove_source", values)
                    self._remove_source(book_id, s_book_id)
            self._remove_source(bible_id, source_id)
            return request.redirect('/bible/%s' % slug(bible_id))
        return go_back()

    # ------------------------------------------------------------------
    # dictionaries
    # ------------------------------------------------------------------
    @http.route(['/remove/dict/<model("openbiblica.book"):book_id>'], type='http', auth='user', website=True, methods=['POST'])
    def remove_book_dictionary(self, book_id=None, **kwargs):
        book_id = book_id.sudo()
        if book_id._can_edit(request.env.user):
            book_id.dictionary_id = False
        return go_back()

    @http.route(['/select/dict/<model("openbiblica.book"):book_id>'], type='http', auth='user',
                methods=['POST'], website=True)
    def select_book_dictionary(self, book_id=None, **kwargs):
        book_id = book_id.sudo()
        if book_id._can_edit(request.env.user) and to_int(kwargs.get('dictio_id')):
            book_id.dictionary_id = to_int(kwargs['dictio_id'])
        return go_back()

    @http.route(['/select/default/dict/<model("openbiblica.bible"):bible_id>'], type='http', auth='user',
                methods=['POST'], website=True)
    def select_bible_dictionary(self, bible_id=None, **kwargs):
        bible_id = bible_id.sudo()
        if bible_id._can_edit(request.env.user):
            bible_id.default_dictionary_id = to_int(kwargs.get('dictionary_id')) or False
        return go_back()

    @http.route(['/install/dictionary/<model("openbiblica.dictionary"):dictionary_id>'],
                type='http', auth="user", website=True, methods=['POST'])
    def install_dictionary(self, dictionary_id=None, **kwargs):
        user_id = request.env.user
        dictionary_id = dictionary_id.sudo()
        if (dictionary_id.create_id == user_id or user_id in dictionary_id.team_ids) and dictionary_id.files:
            dictionary_id._install_dictionary_file()
        return request.redirect('/dictionary/%s' % slug(dictionary_id))

    @http.route(['/default/bible/<model("openbiblica.dictionary"):dictionary_id>'], type='http', auth='user',
                methods=['POST'], website=True)
    def select_default_dictionary(self, dictionary_id=None, **kwargs):
        user = request.env.user
        dictionary_id = dictionary_id.sudo()
        if dictionary_id.create_id == user or user in dictionary_id.team_ids:
            dictionary_id.default_bible_id = to_int(kwargs.get('biblica_id')) or False
        return go_back()

    @http.route(['/reference/<model("openbiblica.dictionary"):dict_lang_id>'], type='http', auth='user',
                methods=['POST'], website=True)
    def reference_dict(self, dict_lang_id=None, **kwargs):
        user = request.env.user
        dict_lang_id = dict_lang_id.sudo()
        if dict_lang_id.create_id == user or user in dict_lang_id.team_ids:
            dict_lang_id.dict_reference_id = to_int(kwargs.get('dict_reference_id')) or False
        return go_back()

    # ------------------------------------------------------------------
    # word mapping (counts word frequency verse by verse)
    # ------------------------------------------------------------------
    @http.route(['/wordmapping/'], type='http', auth='user', website=True)
    def wordmapping(self, **kwargs):
        return request.render("openbiblica_odoo.wordmapping", {'user_id': request.env.user})

    @http.route(['/wordmappingjs'], type=JSONRPC, auth="user", website=True)
    def wordmappingjs(self, tot=None, **kwargs):
        if not request.env.user.allow_word_mapping:
            return {}
        Verse = request.env['openbiblica.verse'].sudo()
        Word = request.env['openbiblica.word'].sudo()
        verse_id = Verse.search([('is_mapped', '=', False), ('bible_id', '!=', False)], limit=1)
        if not verse_id:
            return {'total': None}
        for word in split_words(verse_id.content, verse_id.lang_id.direction):
            word_id = Word.search([('name', '=', word), ('lang_id', '=', verse_id.lang_id.id)], limit=1)
            if not word_id:
                word_id = Word.create({'name': word, 'lang_id': verse_id.lang_id.id})
            word_id.total = word_id.total + 1
        verse_id.is_mapped = True
        return {'total_mapped': to_int(tot) + 1}
