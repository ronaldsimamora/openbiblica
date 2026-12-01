# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request
from odoo.http.stream import content_disposition

from .common import JSONRPC, to_int


class WebsiteBiblicaAjax(http.Controller):

    @http.route(['/download/<int:book_id>'], type='http', auth="public", website=True)
    def download_file(self, book_id=0):
        book = request.env['openbiblica.book'].sudo().browse(book_id).exists()
        if not book or not book.files:
            return request.not_found()
        content = book.files.content
        filename = '%s.usfm' % (book.name or 'book')
        return request.make_response(content, headers=[
            ('Content-Type', 'text/plain; charset=utf-8'),
            ('Content-Disposition', content_disposition(filename)),
        ])

    @http.route(['/get/langs'], type=JSONRPC, auth="public", website=True)
    def langs_data(self, **kwargs):
        bibs = request.env['openbiblica.bible'].sudo().search([])
        return [{'id': lang.id, 'name': lang.name} for lang in bibs.mapped('lang_id').sorted('name')]

    @http.route(['/get/bibles'], type=JSONRPC, auth="public", website=True)
    def bibles_data(self, lang_id=None, **kwargs):
        if not to_int(lang_id):
            return []
        bibs = request.env['openbiblica.bible'].sudo().search([('lang_id', '=', to_int(lang_id))])
        return [{'id': bible.id, 'name': bible.name} for bible in bibs]

    @http.route(['/get/book'], type=JSONRPC, auth="public", website=True)
    def books_data(self, bible_id=None, **kwargs):
        if not to_int(bible_id):
            return []
        books = request.env['openbiblica.book'].sudo().search([('bible_id', '=', to_int(bible_id))])
        return [{'id': book.id, 'name': book.name} for book in books]

    @http.route(['/get/chapter'], type=JSONRPC, auth="public", website=True)
    def chapters_data(self, book_id=None, **kwargs):
        if not to_int(book_id):
            return []
        chapters = request.env['openbiblica.chapter'].sudo().search([('book_id', '=', to_int(book_id))])
        return [{'id': chapter.id, 'name': chapter.name} for chapter in chapters]

    @http.route(['/get/verse'], type=JSONRPC, auth="public", website=True)
    def verses_data(self, chapter_id=None, **kwargs):
        if not to_int(chapter_id):
            return []
        verses = request.env['openbiblica.verse'].sudo().search([('chapter_id', '=', to_int(chapter_id)),
                                                                 ('name', '!=', False),
                                                                 ('name', '!=', ' ')])
        return [{'id': verse.id, 'name': verse.name} for verse in verses]

    @http.route(['/get/dictionary'], type=JSONRPC, auth="public", website=True)
    def dictionary_data(self, word_id=None, lang_id=None, **kwargs):
        meanings = request.env['openbiblica.meaning'].sudo().search([
            ('word_id', '=', to_int(word_id)),
            ('lang_id', '=', to_int(lang_id)),
        ])
        return [{'name': meaning.name} for meaning in meanings]

    @http.route(['/get/source_langs'], type=JSONRPC, auth="public", website=True)
    def source_langs_data(self, **kwargs):
        dicts = request.env['openbiblica.dictionary'].sudo().search([])
        return [{'id': lang.id, 'name': lang.name} for lang in dicts.mapped('source_lang_id').sorted('name')]

    @http.route(['/get/target_langs'], type=JSONRPC, auth="public", website=True)
    def target_langs_data(self, source_lang_id=None, **kwargs):
        if not to_int(source_lang_id):
            return []
        dicts = request.env['openbiblica.dictionary'].sudo().search([('source_lang_id', '=', to_int(source_lang_id))])
        return [{'id': lang.id, 'name': lang.name} for lang in dicts.mapped('target_lang_id').sorted('name')]

    @http.route(['/get/dictionaries'], type=JSONRPC, auth="public", website=True)
    def dictionaries_data(self, source_lang_id=None, target_lang_id=None, **kwargs):
        if not to_int(source_lang_id) or not to_int(target_lang_id):
            return []
        dicts = request.env['openbiblica.dictionary'].sudo().search([
            ('source_lang_id', '=', to_int(source_lang_id)),
            ('target_lang_id', '=', to_int(target_lang_id))])
        return [{'id': d.id, 'name': d.name} for d in dicts]

    @http.route(['/get/dict_ref'], type=JSONRPC, auth="public", website=True)
    def dictionary_reference(self, dict_lang_id=None, **kwargs):
        if not to_int(dict_lang_id):
            return []
        dicts = request.env['openbiblica.dictionary'].sudo().search([('source_lang_id', '=', to_int(dict_lang_id))])
        return [{'id': dic.id, 'name': dic.name} for dic in dicts]
