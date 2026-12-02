"""Helpers of ``test/test_embedded_rows.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_embedded_rows`` takes
them back by name."""
import json
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
_JSON_SCRIPT = re.compile(
    r'<script type="application/json"[^>]*>(.*?)</script>', re.S)
_DOCS_JSON = re.compile(r"const docs_json = '(.*?)';\n", re.S)


def _page_docs(page):
    """Every Bokeh document a saved page embeds: the application/json
    scripts of ``file_html``, and the ``docs_json`` literal of the
    layout(bs) page's ``components``."""
    out = []
    for body in _JSON_SCRIPT.findall(page):
        try:
            out.append(json.loads(body))
        except ValueError:
            continue
    # Flipped (WP-30 P1.5): docs_json read as plain JSON was wrong once
    # every numeric axis carries Stata's writer, because it is a JavaScript
    # string literal and the writer's code holds escaped quotes; the
    # literal is unescaped first.
    for body in _DOCS_JSON.findall(page):
        try:
            out.append(json.loads(body.encode("latin-1", "backslashreplace")
                                   .decode("unicode_escape")))
        except ValueError:
            continue
    return out
