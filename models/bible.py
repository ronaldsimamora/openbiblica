# -*- coding: utf-8 -*-
import re
from collections import Counter, defaultdict

from odoo import api, fields, models

from .translit_packs import transliterate_text

WORD_SPLIT_RE = re.compile(r'\w+|[\[\]⸂⸃()]|\S+')


def split_words(text, direction):
    """Split a verse into words the same way the Odoo 14 version did."""
    if not text:
        return []
    if direction == 'rtl':
        return text.split()
    return WORD_SPLIT_RE.findall(text)


class Bibles(models.Model):
    _name = "openbiblica.bible"
    _description = "Bible Project"
    _order = "name"

    name = fields.Char(string="Bible Project Name", required=True)
    description = fields.Text('Description')
    lang_id = fields.Many2one('openbiblica.lang', 'Language', required=True)
    create_id = fields.Many2one('res.users', string='Author', required=True)
    team_ids = fields.Many2many('res.users', 'dictionary_bible_rel', 'uid', 'bid', string='Team members')
    source_id = fields.Many2one('openbiblica.bible', 'Main Source', index=True)
    source_ids = fields.Many2many('openbiblica.bible', 'bible_source_ids_rel', 'source_id', 'derivative_id',
                                  string='Sources')
    book_ids = fields.One2many('openbiblica.book', 'bible_id', string='Books')
    default_dictionary_id = fields.Many2one('openbiblica.dictionary', 'Default Dictionary')

    is_installed = fields.Boolean(default=False)
    is_interlinear = fields.Boolean(default=False)

    def _can_edit(self, user):
        self.ensure_one()
        return self.create_id == user or user in self.team_ids


class Books(models.Model):
    _name = "openbiblica.book"
    _description = "Books"
    _order = "sequence"

    name = fields.Char(string="Book Name", required=True)
    description = fields.Text('Description')
    title_id = fields.Char(string="File Identifier")
    title_ide = fields.Char(string="Encoding specification")
    title = fields.Char(string="Content Title")
    title_short = fields.Char(string="Content Short")
    title_abrv = fields.Char(string="Content Abbreviation")
    sequence = fields.Integer('Sequence', required=True)

    lang_id = fields.Many2one(related='bible_id.lang_id')
    create_id = fields.Many2one('res.users', string='Author', required=True)
    team_ids = fields.Many2many(related='bible_id.team_ids')

    bible_id = fields.Many2one('openbiblica.bible', 'Bible Project', index=True)
    chapter_ids = fields.One2many('openbiblica.chapter', 'book_id', string='Book Chapters')

    source_id = fields.Many2one('openbiblica.book', 'Main Source', index=True)
    source_ids = fields.Many2many('openbiblica.book', 'book_source_ids_rel', 'source_id', 'derivative_id',
                                  string='Sources')
    dictionary_id = fields.Many2one('openbiblica.dictionary', 'Dictionary Source')
    default_dictionary_id = fields.Many2one(related='bible_id.default_dictionary_id')

    files = fields.Binary('File Attachment', attachment=True)
    rest = fields.Binary('Undone File Attachment', attachment=True)

    is_installed = fields.Boolean(default=False)
    is_interlinear = fields.Boolean(default=False)

    def _can_edit(self, user):
        self.ensure_one()
        return self.create_id == user or user in self.bible_id.team_ids

    # ------------------------------------------------------------------
    # USFM import (shared by the website installer and the bulk loader)
    # ------------------------------------------------------------------
    def _install_usfm_lines(self, lines, user, chapter_id=None):
        """Import USFM ``lines`` into this book, continuing after ``chapter_id`` if given.

        Same rules as the Odoo 14 installer; verses are created in batches.
        Returns the last chapter number seen.
        """
        self.ensure_one()
        Verse = self.env['openbiblica.verse'].sudo()
        Chapter = self.env['openbiblica.chapter'].sudo()
        style, align, insert_paragraph = 'normal', 'default', False
        chapter = verse = 0
        chapter_sequence = verse_sequence = 1
        book_vals = {}
        pending = []

        if chapter_id:
            chapter_sequence = chapter_id.sequence + 1
            last_verse_id = Verse.search([('chapter_id', '=', chapter_id.id)])[-1:]
            if last_verse_id:
                style = last_verse_id.style
                align = last_verse_id.align
                insert_paragraph = last_verse_id.insert_paragraph

        def add_line(texts, **extra):
            vals = {
                'content': texts,
                'sequence': verse_sequence,
                'create_id': user.id,
                'chapter_id': chapter_id.id if chapter_id else False,
                'style': style,
                'align': align,
                'insert_paragraph': insert_paragraph,
            }
            vals.update(extra)
            pending.append(vals)

        def flush():
            if pending:
                Verse.create(pending)
                pending.clear()

        for line in lines:
            head, _sep, texts = line.rstrip().partition(" ")

            # CONTENT
            if head == r'\id':
                book_vals['title_id'] = texts
            elif head == r'\ide':
                book_vals['title_ide'] = texts
            elif head == r'\toc1':
                book_vals['title'] = texts
            elif head == r'\toc2':
                book_vals['title_short'] = texts
            elif head == r'\toc3':
                book_vals['title_abrv'] = texts
            elif head in (r'\mt', r'\mt1'):
                book_vals['name'] = texts
            elif head in (r'\h', r'\mt2', r'\mt3'):
                book_vals['description'] = (book_vals.get('description', self.description or '')) + texts + '\n'

            # PART
            elif head == r'\c':
                flush()
                c, _sep, _temp = texts.partition(" ")
                if c != ' ':
                    chapter = c
                chapter_id = Chapter.create({
                    'name': c or texts,  # only the number; some files append heading text
                    'sequence': chapter_sequence,
                    'create_id': user.id,
                    'book_id': self.id,
                })
                chapter_sequence += 1
                verse_sequence = 1

            # LINE
            elif head == r'\v':
                v, _sep, texts = texts.partition(" ")
                if v != ' ':
                    verse = v
                add_line(texts, chapter=chapter, name=verse)
                verse_sequence += 1
                insert_paragraph = False
            elif head in (r'\d', r'\f', r'\ft'):
                add_line(texts)
                verse_sequence += 1
                insert_paragraph = False
            elif head in (r'\q', r'\q1', r'\q2', r'\q3'):
                style = 'italic'
                if texts:
                    add_line(texts)
                    verse_sequence += 1
            elif head == r'\m':
                insert_paragraph = False
                if texts:
                    add_line(texts)
                    verse_sequence += 1
            elif head == r'\qs':
                add_line(texts.strip(r'\qs ').strip(r'\qs*'))
                verse_sequence += 1

            # COMMANDS
            elif head == r'\s5':
                style = 'normal'
            elif head == r'\p':
                insert_paragraph = True
            elif head == r'\nb':
                insert_paragraph = False

        flush()
        if book_vals:
            self.sudo().write(book_vals)
        return chapter

    def _install_usfm_file(self, user=None):
        """Import the whole attached USFM file at once (bulk loading, no web timeout)."""
        user = user or self.env.user
        for book in self.sudo():
            if not book.files or book.chapter_ids:
                continue
            book._install_usfm_lines(book.files.content.decode('utf-8-sig').splitlines(), user)
            book.write({'rest': False, 'is_installed': True})
        return True


class Chapters(models.Model):
    _name = "openbiblica.chapter"
    _description = "Chapters"
    _order = "sequence"

    name = fields.Char(string="Chapter Name", required=True)
    sequence = fields.Integer('Sequence', required=True)

    book_id = fields.Many2one('openbiblica.book', string='Book', index=True)
    bible_id = fields.Many2one(related='book_id.bible_id')
    verse_ids = fields.One2many('openbiblica.verse', 'chapter_id', string='Verse')
    create_id = fields.Many2one('res.users', string='Author')
    lang_id = fields.Many2one(related='bible_id.lang_id')

    source_id = fields.Many2one('openbiblica.chapter', 'Main Source', index=True)
    source_ids = fields.Many2many('openbiblica.chapter', 'chapter_source_ids_rel', 'source_id', 'derivative_id',
                                  string='Sources')
    is_interlinear = fields.Boolean(default=False)

    def _can_edit(self, user):
        self.ensure_one()
        return self.create_id == user or user in self.bible_id.team_ids


class Verses(models.Model):
    _name = "openbiblica.verse"
    _description = "Verses"
    # Odoo 14 used "chapter, sequence": rows without a chapter number (psalm titles \d, poetry lines)
    # were sorted last, which shifted the verses displayed on 83 chapters of the data/ bibles.
    _order = "chapter_id, sequence, id"

    name = fields.Char(string="Verse Number")
    sequence = fields.Integer('Sequence', required=True)
    content = fields.Text('Content', index='trigram')  # ilike search over ~100k verses

    chapter = fields.Char('Chapter')
    chapter_id = fields.Many2one('openbiblica.chapter', 'Chapter Id', index=True)
    book_id = fields.Many2one(related='chapter_id.book_id')
    bible_id = fields.Many2one(related='book_id.bible_id')
    create_id = fields.Many2one('res.users', string='Author')
    lang_id = fields.Many2one(related='bible_id.lang_id')

    source_id = fields.Many2one('openbiblica.verse', 'Main Source', index=True)
    source_ids = fields.Many2many('openbiblica.verse', 'verse_source_ids_rel', 'source_id', 'derivative_id',
                                  string='Sources')

    style = fields.Char('Style')
    align = fields.Char('Align')
    insert_paragraph = fields.Boolean('Insert paragraph tab')

    is_interlinear = fields.Boolean(default=False)
    is_mapped = fields.Boolean(default=False)

    def _can_edit(self, user):
        self.ensure_one()
        return self.create_id == user or user in self.bible_id.team_ids

    def _transliterating(self):
        self.ensure_one()
        return transliterate_text(self.content, self.lang_id.name)

    @api.model
    def _map_words(self, domain=None):
        """Bulk version of /wordmapping/: count every word of the unmapped verses.

        Adds the counts to ``openbiblica.word.total`` (creating missing words) and flags the verses
        as mapped, exactly like the Odoo 14 verse-by-verse mapping.
        """
        Word = self.env['openbiblica.word'].sudo()
        verses = self.sudo().search([('is_mapped', '=', False), ('bible_id', '!=', False)] + (domain or []))
        counts = defaultdict(Counter)
        for verse in verses:
            counts[verse.lang_id.id].update(split_words(verse.content, verse.lang_id.direction))
        for lang_id, counter in counts.items():
            words = {w.name: w for w in Word.search([('lang_id', '=', lang_id), ('name', 'in', list(counter))])}
            missing = [name for name in counter if name not in words]
            for word in Word.create([{'name': name, 'lang_id': lang_id} for name in missing]):
                words[word.name] = word
            by_total = defaultdict(list)
            for name, count in counter.items():
                by_total[words[name].total + count].append(words[name].id)
            for total, ids in by_total.items():
                Word.browse(ids).write({'total': total})
        verses.write({'is_mapped': True})
        return len(verses)

    def _interlinearing_verse(self, create=False):
        """Return the words of the verse as ``openbiblica.word`` records (one query).

        Displaying a verse must not write to the database (anonymous visitors and crawlers open
        these pages), so missing words are returned as unsaved records unless ``create`` is set;
        ``create=True`` is used when an editor saves an interlinear verse.
        """
        self.ensure_one()
        if not self.lang_id:
            return []
        Word = self.env['openbiblica.word'].sudo()
        names = split_words(self.content, self.lang_id.direction)
        lang_id = self.lang_id.id
        existing = {w.name: w for w in Word.search([('lang_id', '=', lang_id), ('name', 'in', list(set(names)))])}
        missing = [n for n in dict.fromkeys(names) if n not in existing]
        if missing:
            if create:
                new_words = Word.create([{'name': n, 'lang_id': lang_id} for n in missing])
            else:
                new_words = [Word.new({'name': n, 'lang_id': lang_id}) for n in missing]
            existing.update((w.name, w) for w in new_words)
        return [existing[n] for n in names]
