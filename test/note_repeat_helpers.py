"""Helpers of ``test/test_note_repeat.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_note_repeat`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))
import dash_render as dr  # noqa: E402
import option_validation_helpers as tov  # noqa: E402


def _saved_go(plots, go=None):
    """The saved page's warnings for *plots* under graph options *go*."""
    import warnings
    import mode_parity_helpers as tp
    from conftest import render_models
    _, sp, dp = tov._write(tp._spec(plots, None, go))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return sorted(str(w.message) for w in caught)


def _modes(plots, go, extra):
    """(saved, served): each mode's warnings in the order raised, for one
    graph with graph-level keys *extra* (``repeat_notes``, ``by_notes``)
    as dash.ado writes them.  The served app's are its document's."""
    import warnings
    from bokeh.document import Document
    import mode_parity_helpers as tp
    from conftest import load_app, render_models
    spec = tp._spec(graphs=[("g1", plots, go, extra)])
    _, sp, dp = tov._write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        render_models(dr.DashRenderer(sp, dp))
    saved = [str(w.message) for w in caught]
    tag, sp, dp = tov._write(spec)
    ap = os.path.join(tov._TMP, "app_nrep_%s.py" % tag)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(ap)
        mod = load_app(ap, "_nrep_%s" % tag, draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        mod.make_document(Document())
    return saved, [str(w.message) for w in caught]
