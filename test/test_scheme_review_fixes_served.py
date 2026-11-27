"""The served application's tests of test_scheme_review_fixes.py.

Split from test_scheme_review_fixes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_review_fixes.py.
"""
import pytest  # noqa: F401

from test_scheme_review_fixes import (  # noqa: F401
    MODES, _figures, plot_for, tp)


@pytest.mark.parametrize("title, want", [
    ('"By"', "By"),
    ('"Sales & <returns>"', "Sales & <returns>"),
    ("T", "T"),
])
def test_both_modes_title_a_by_panel_the_same(title, want):
    """The served app html-escaped the RAW option, so ``title("By")`` was
    served as ``&quot;By&quot; -- Domestic``.  Bokeh draws a Title on
    the canvas: there is nothing to escape.  Flipped (WP-30 P1.15a):
    "<title> — Domestic" was wrong because twoway keeps the parsed title
    on every panel and draws the label as a row of its own."""
    from by_panel_probe import is_chrome, panel_label
    spec = tp._spec([plot_for("scatter")], {"scheme": "s2color"},
                    {"title": title, "by": "foreign"})
    titles = {}
    for mode in MODES:
        titles[mode] = sorted((f.title.text, panel_label(f))
                              for f in _figures(spec, mode)
                              if not is_chrome(f))
    assert titles["standalone"] == [(want, "Domestic"),
                                    (want, "Foreign")], titles
    assert titles["served"] == titles["standalone"], titles
