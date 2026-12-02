"""Helpers of ``test/test_varlist_expansion.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_varlist_expansion`` takes
them back by name."""
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
# Bokeh mints a fresh "pNNNN" id for every model and a fresh document UUID on
# every render.  Nothing else about the page is random, so normalising those
# two token families makes two renders byte-comparable.
_BOKEH_ID_RE = re.compile(r"\b[pP]\d{3,7}\b")
_UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
    r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)
_DOC_VERSION_RE = re.compile(r'("UUID":\{"version":")[^"]*(")')
_DOC_JSON_RE = re.compile(
    r'<script type="application/json"[^>]*>(.*?)</script>', re.S
)


def normalise_bokeh_html(html: str) -> str:
    """Return the page's Bokeh document JSON with per-run ids normalised away.

    The bundled BokehJS blob is excluded deliberately: it is a copy of the
    installed library, so including it would turn this guard into a Bokeh
    version check instead of a check on what dash generates.
    """
    match = _DOC_JSON_RE.search(html)
    if match is None:
        raise AssertionError(
            "no Bokeh document JSON found in the generated HTML"
        )
    doc = match.group(1)
    doc = _BOKEH_ID_RE.sub("ID", doc)
    doc = _UUID_RE.sub("UUID", doc)
    # The document records the Bokeh version that wrote it, and that is
    # the only difference between this page under bokeh 3.8.0 (the version
    # Stata's Python ships) and 3.9.0 (the development interpreter's):
    # measured 24sep2026, WP-25, when the suite first ran under both.
    doc = _DOC_VERSION_RE.sub(r"\1VERSION\2", doc)
    return doc.strip()
