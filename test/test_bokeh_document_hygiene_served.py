"""The served application's tests of test_bokeh_document_hygiene.py.

Split from test_bokeh_document_hygiene.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bokeh_document_hygiene.py.
"""
import pytest  # noqa: F401

from test_bokeh_document_hygiene import (  # noqa: F401
    _clear_bokeh_curdoc, _exec_generated_app, curdoc)


def test_the_fixture_clears_what_an_imported_app_leaves_behind(tmp_path, auto_df):
    _exec_generated_app(tmp_path, auto_df)
    assert curdoc().roots, (
        "importing a generated app no longer touches curdoc(); the fixture "
        "may be unnecessary, re-measure before removing it")
    gen = _clear_bokeh_curdoc.__wrapped__()   # drive the fixture by hand
    next(gen)                                 # set-up: nothing
    with pytest.raises(StopIteration):
        next(gen)                             # tear-down: clear
    assert list(curdoc().roots) == []


def test_the_fixture_clears_an_apps_document_callbacks(tmp_path, auto_df):
    """WP-30 P1.15c: a by() app attaches its stacked view to curdoc()'s
    document_ready, and Bokeh copies curdoc()'s callbacks into every
    document file_html() makes, so a later test's saved page carried the
    hook; the fixture clears them too."""
    _exec_generated_app(tmp_path, auto_df, {"by": "foreign"})
    assert curdoc().callbacks._js_event_callbacks.get("document_ready")
    gen = _clear_bokeh_curdoc.__wrapped__()
    next(gen)
    with pytest.raises(StopIteration):
        next(gen)
    assert not curdoc().callbacks._js_event_callbacks.get("document_ready")
