🇬🇧 **English** · 🇮🇩 [Bahasa Indonesia](README.id.md)

# Openbiblica - Bible Study & Translation (Odoo 20)

Read, study and translate the Bible on your Odoo website. Bible projects with books, chapters and verses,
USFM import/export, side-by-side source texts, Hebrew and Greek interlinear with transliteration and word
frequencies, Strong's dictionaries, full-text search, and team projects for translators.

Odoo 20 Community port of the Odoo 14 module **Openbiblica 1.4** ([openbiblica.com](https://www.openbiblica.com)),
published with the permission of its authors. Free, LGPL-3. Bahasa Indonesia: [README.id.md](README.id.md).

Video tutorial: [English](https://www.youtube.com/watch?v=HEne-0YYgac) · [Bahasa Indonesia](https://www.youtube.com/watch?v=9PK0p9n2ybM)

Step-by-step installation and user guide (Bahasa Indonesia, Windows and Ubuntu): [PANDUAN.md](PANDUAN.md)

[![Openbiblica for Odoo 20 - video tutorial](https://i.ytimg.com/vi/HEne-0YYgac/hqdefault.jpg)](https://www.youtube.com/watch?v=HEne-0YYgac)

## Features
- **Bible projects** on the website (`/bibles`): books, chapters and verses, with an owner and a team of editors.
- **USFM import / export**: upload a `.usfm` / `.sfm` file per book and install it chapter by chapter; export a
  project back to USFM and download it.
- **Sources side by side**: link a book to a source book (for example the Greek New Testament); chapter and
  verse pages show both texts, and editors can copy the source text as a starting point.
- **Interlinear Hebrew & Greek**: each word with its Latin transliteration, its frequency in the bible and the
  meanings from the dictionary linked to the project.
- **Dictionaries**: Strong's Greek and Hebrew dictionaries included; create your own dictionaries and meanings.
- **Search**: verses by keyword (per language, bible, book or chapter) and dictionary words, with trigram indexes.
- **My Projects** (`/my/openbiblica`): the bible and dictionary projects you own or edit as a team member.
- **Back office**: an Openbiblica app with bibles, books, chapters, verses, words, meanings, languages and user settings.

## Included texts (openbiblica_odoo/data/)
| Text | Books | License |
|---|---|---|
| unfoldingWord® Hebrew Bible | 39 (Old Testament) | CC BY-SA 4.0 |
| unfoldingWord® Greek New Testament | 27 (New Testament) | CC BY-SA 4.0 |
| World English Bible (WEB) | 81 (incl. deuterocanonical) | Public domain |
| Alkitab Indonesia | 66 (Old & New Testament) | From Openbiblica 1.4, with the authors' permission |
| Alkitab Tanpa Ragi | 1 (Matthew) | From Openbiblica 1.4, with the authors' permission |
| Strong's Greek & Hebrew dictionaries (Open Scriptures) | - | CC BY-SA |

Sources and attribution: [openbiblica_odoo/data/README.md](openbiblica_odoo/data/README.md).

## Installation
1. Copy the `openbiblica_odoo` folder into your Odoo 20 addons path.
2. Install the Python package in Odoo's Python: `pip install transliterate`.
   With the Windows installer, run PowerShell as administrator:
   `& "C:\Program Files\Odoo 20.0.xxxxxxxx\python\python.exe" -m pip install --no-user transliterate`
3. Restart Odoo, click **Apps > Update Apps List**, search for "Openbiblica" (technical name `openbiblica_odoo`) and click **Install**
   (Website and Portal are installed with it).

## Loading the bibles and dictionaries
**From the website** (any logged-in user, for their own projects):
1. **My Projects > Create New** (Bible): name and language, then **Add New** book and upload its USFM file.
2. On the book page click **Install USFM**; the page installs the book chapter by chapter.
3. **My Projects > Create New** (Dictionary): source and target language, upload `openbiblica_odoo/data/greek.js.txt` or
   `openbiblica_odoo/data/hebrew.js.txt`, then **Install Dictionary**.

**Everything at once** (about 3 minutes for ~101,000 verses and both dictionaries), from the Odoo shell:

```
python odoo-bin shell -c odoo.conf -d <database> --no-http < openbiblica_odoo/scripts/load_all_data.py
```

With the Windows installer, `openbiblica_odoo/scripts/create_ready_db.ps1` (PowerShell as administrator) creates a new database,
installs the module and loads all data in one go. It asks for the admin password of the new database.

## Using it
- **Read**: `/bibles` > a bible > a book > a chapter (10 verses per page) > a verse. Hebrew and Greek verses show
  the interlinear words; the toolbar shows or hides the source column.
- **Translate**: create a bible project, then on a book page use **Add New Source** to pick the source book (and a
  dictionary). Empty verses are created next to the source; click **Edit Mode** to write the translation, copy the
  source text, or reorder and remove verses.
- **Team**: the owner adds team members by email on the project page. Team members can edit; only the owner can
  remove the project or manage the team.
- **Word frequencies**: an administrator ticks *Allow Word Mapping* in **Openbiblica > Configuration > User
  Settings** and opens `/wordmapping/` (the bulk loader already maps the Hebrew and Greek texts).

## Users and access
- Visitors and portal users can read everything; opening pages never writes to the database.
- Changes on the website (add, edit, remove, install, copy, reorder) are checked against the project owner and
  team, and are POST requests protected by Odoo's CSRF token.
- Portal users cannot change data through the API; internal (back-office) users have full access to the
  Openbiblica menus.

## Changes from Odoo 14
Ported to the Odoo 20 APIs (`ir.access`, `models.Constraint`, `BinaryBytes`, `jsonrpc` routes, `t-out`,
Bootstrap 5, `<list>` views, plain JavaScript frontend). The port also fixes routes and templates that were
missing or crashing in 1.4, the verse order on chapters with titles, cross-site request forgery on state-changing
links, API write access for portal users and word records created on page views; and it adds database indexes
(fast chapter pages and deletes with 100,000+ verses) and a bulk loader.

## Support
Questions and bug reports: mr.ronald.simamora@gmail.com or the issues of this repository.

## License
Code: LGPL-3 ([LICENSE](LICENSE)). Original module © Openbiblica; Odoo 20 port by Ronald Simamora.
Bible texts and dictionaries keep their own licenses: see [openbiblica_odoo/data/README.md](openbiblica_odoo/data/README.md).
