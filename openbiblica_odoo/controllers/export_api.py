# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import http
from odoo.http import request

from .common import read_binary_text, slug, write_binary_text


class WebsiteExport(http.Controller):

    @http.route('/export/usfm/<model("openbiblica.book"):book_id>', type='http', auth="user", website=True, methods=['POST'])
    def export_usfm(self, book_id=None, **kwargs):
        book_id = book_id.sudo()
        # nothing to export yet: never overwrite the uploaded (not yet installed) USFM file
        if not book_id._can_edit(request.env.user) or not book_id.chapter_ids:
            return request.redirect('/book/%s' % slug(book_id))
        rest = '\\id %s %s\n' % (book_id.title_id or '', book_id.bible_id.name or '')
        if book_id.title_ide:
            rest += '\\ide %s\n' % book_id.title_ide
        if book_id.title:
            rest += '\\toc1 %s\n' % book_id.title
        if book_id.title_short:
            rest += '\\toc2 %s\n' % book_id.title_short
        if book_id.title_abrv:
            rest += '\\toc3 %s\n' % book_id.title_abrv
        if book_id.name:
            rest += '\\mt %s\n' % book_id.name
        if book_id.description:
            rest += '\\h %s\n' % book_id.description
        write_binary_text(book_id, 'rest', rest)
        return request.render("openbiblica_odoo.export_usfm", {'chapter_id': book_id.chapter_ids[0]})

    @http.route('/export/continue/usfm/<model("openbiblica.chapter"):chapter_id>', type='http', auth="user",
                website=True)
    def cont_export_usfm(self, chapter_id=None, **kwargs):
        chapter_id = chapter_id.sudo()
        book_id = chapter_id.book_id
        if chapter_id._can_edit(request.env.user):
            rest = read_binary_text(book_id, 'rest')
            rest += '\\c %s\n\\p\n' % chapter_id.name
            for verse_id in chapter_id.verse_ids:
                rest += '\\v %s %s\n' % (verse_id.name or '', verse_id.content or '')

            next_chapter_id = request.env['openbiblica.chapter'].sudo().search([
                ('book_id', '=', book_id.id),
                ('sequence', '>', chapter_id.sequence)], limit=1)
            if next_chapter_id:
                write_binary_text(book_id, 'rest', rest)
                return request.render("openbiblica_odoo.export_usfm", {'chapter_id': next_chapter_id})

            write_binary_text(book_id, 'files', rest)
            book_id.rest = False
        return request.redirect('/book/%s' % slug(book_id))

    @http.route('/viewhtml/<model("openbiblica.book"):book_id>', type='http', auth="public", website=True)
    def view_html(self, book_id=None, **kwargs):
        return request.render("openbiblica_odoo.view_html", {'book_id': book_id})
