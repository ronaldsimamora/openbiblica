# Openbiblica: fill a database with every bible and dictionary of the module's data/ folder.
#
# Run through the Odoo shell (the module must already be installed in the database):
#   python.exe odoo-bin shell -c odoo.conf -d <db> --no-http < load_all_data.py
#
# Safe to re-run: bibles / books / dictionaries that already exist are skipped.
import os
import time

from odoo.modules.module import get_module_path
from odoo.tools.binary import BinaryBytes

DATA = os.path.join(get_module_path('openbiblica_odoo'), 'data')
LANG_XMLIDS = {'Hebrew': 'openbiblica_odoo.lang_1', 'Greek': 'openbiblica_odoo.lang_2',
               'English': 'openbiblica_odoo.lang_3', 'Indonesia': 'openbiblica_odoo.lang_4'}

BIBLES = [
    # (folder, bible name, language, description)
    ('hebrew', 'unfoldingWord Hebrew Bible', 'Hebrew', 'Old Testament in Hebrew (unfoldingWord Hebrew Bible, CC BY-SA 4.0).'),
    ('greek', 'unfoldingWord Greek New Testament', 'Greek', 'New Testament in Greek (unfoldingWord Greek New Testament, CC BY-SA 4.0).'),
    ('indonesia', 'Alkitab Indonesia', 'Indonesia', 'Perjanjian Lama dan Perjanjian Baru dalam bahasa Indonesia (data Openbiblica 1.4).'),
    ('WorldEnglishBible', 'World English Bible (WEB)', 'English', 'World English Bible, including the deuterocanonical books. Public domain.'),
    ('tanparagi', 'Alkitab Tanpa Ragi', 'Indonesia', 'Berita Baik berdasarkan Matius (data Openbiblica 1.4).'),
]
DICTIONARIES = [
    # (file, dictionary name, source language, target language, default bible folder)
    ('greek.js.txt', "Strong's Greek - English", 'Greek', 'English', 'greek'),
    ('hebrew.js.txt', "Strong's Hebrew - English", 'Hebrew', 'English', 'hebrew'),
]

t0 = time.time()
admin = env.ref('base.user_admin')
langs = {name: env.ref(xmlid) for name, xmlid in LANG_XMLIDS.items()}
Bible = env['openbiblica.bible']
Book = env['openbiblica.book']
Dictionary = env['openbiblica.dictionary']

admin.allow_word_mapping = True

bibles = {}
for folder, name, lang, description in BIBLES:
    if not os.path.isdir(os.path.join(DATA, folder)):
        continue  # bible not shipped with this copy of the module
    bible = Bible.search([('name', '=', name)], limit=1) or Bible.create({
        'name': name, 'description': description, 'lang_id': langs[lang].id, 'create_id': admin.id})
    bibles[folder] = bible
    files = sorted(f for f in os.listdir(os.path.join(DATA, folder)) if f.lower().endswith(('.usfm', '.sfm')))
    for sequence, filename in enumerate(files, start=1):
        if Book.search_count([('bible_id', '=', bible.id), ('sequence', '=', sequence)]):
            continue
        with open(os.path.join(DATA, folder, filename), 'rb') as fh:
            book = Book.create({
                'name': os.path.splitext(filename)[0], 'sequence': sequence, 'bible_id': bible.id,
                'create_id': admin.id, 'files': BinaryBytes(fh.read(), filename=filename)})
        book._install_usfm_file(admin)
        env.cr.commit()
        print('[%5.0fs] %-35s %-28s %4d chapters' % (time.time() - t0, name, book.name, len(book.chapter_ids)), flush=True)
    bible.is_installed = True
    env.cr.commit()

for filename, name, source, target, bible_folder in DICTIONARIES:
    dictionary = Dictionary.search([('name', '=', name)], limit=1)
    if not dictionary:
        with open(os.path.join(DATA, filename), 'rb') as fh:
            dictionary = Dictionary.create({
                'name': name, 'create_id': admin.id, 'source_lang_id': langs[source].id,
                'target_lang_id': langs[target].id, 'files': BinaryBytes(fh.read(), filename=filename)})
        dictionary._install_dictionary_file()
    dictionary.default_bible_id = bibles[bible_folder]
    bibles[bible_folder].default_dictionary_id = dictionary
    env.cr.commit()
    print('[%5.0fs] dictionary %s: %d meanings' % (time.time() - t0, name, len(dictionary.meaning_ids)), flush=True)

# word frequencies (the bulk version of /wordmapping/) for the languages that have dictionaries
mapped = env['openbiblica.verse']._map_words([('lang_id.allow_dictionary', '=', True)])
env.cr.commit()
print('[%5.0fs] word mapping: %d verses' % (time.time() - t0, mapped), flush=True)

for bible in Bible.search([]):
    print('  %-35s %-10s books=%3d verses=%6d' % (
        bible.name, bible.lang_id.name, len(bible.book_ids),
        env['openbiblica.verse'].search_count([('bible_id', '=', bible.id)])))
print('words=%d meanings=%d' % (env['openbiblica.word'].search_count([]), env['openbiblica.meaning'].search_count([])))
print('OPENBIBLICA DATA LOADED in %.0fs' % (time.time() - t0))
