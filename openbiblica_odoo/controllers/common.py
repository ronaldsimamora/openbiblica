# -*- coding: utf-8 -*-
"""Small helpers shared by the Openbiblica controllers (Odoo 20)."""
from odoo.http import request
from odoo.tools.binary import BinaryBytes
from odoo.addons.portal.controllers.portal import pager as portal_pager

# Routes that answer to the JS frontend. Odoo 19+ names this route type 'jsonrpc'
# (the old 'json' name is deprecated).
JSONRPC = 'jsonrpc'

MY_HOME = '/my/openbiblica'


def slug(record):
    """Replacement for the removed ``odoo.addons.http_routing.models.ir_http.slug``."""
    return request.env['ir.http']._slug(record)


def to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def go_back(default='/'):
    """Redirect to the referring page, or ``default`` when there is none."""
    return request.redirect(request.httprequest.referrer or default)


def make_pager(url, total, page, step, url_args=None):
    return portal_pager(url=url, total=total, page=page, step=step, url_args=url_args or {})


def read_binary_text(record, field_name):
    """Return the decoded (utf-8) text stored in a Binary field, or '' when empty.

    Odoo 20: Binary fields return a ``BinaryValue``; ``.content`` holds the raw bytes.
    """
    value = record.sudo()[field_name]
    if not value:
        return ''
    return value.content.decode('utf-8')


def write_binary_text(record, field_name, text):
    # Odoo 20: write raw bytes wrapped in BinaryBytes (base64 bytes are rejected)
    record[field_name] = BinaryBytes(text.encode('utf-8')) if text else False


def upload_to_binary(upload):
    """Convert an uploaded werkzeug FileStorage to a Binary field value."""
    return BinaryBytes(upload.read(), filename=upload.filename or '')


def post_next(url, message=None):
    """Render a page that POSTs (with CSRF token) to ``url``: the next step of a multi-step job.

    Used instead of redirects, because every state-changing route is POST-only.
    """
    return request.render('openbiblica_odoo.auto_post', {'url': url, 'message': message})


def clean_direction(value):
    """Text direction from a form; anything unexpected falls back to left-to-right (no 500)."""
    return value if value in ('ltr', 'rtl') else 'ltr'
