"""Helpers of ``test/test_saved_filter_layers.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_saved_filter_layers`` takes
them back by name."""
import copy
import itertools
import json
import os
import sys
import tempfile
import warnings
from bokeh.models import (
    BooleanFilter,
    ColumnDataSource,
    Div,
    LabelSet,
    Select)
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from js_runner import JsSession  # noqa: E402
from conftest import make_data_json  # noqa: E402
from mode_parity_helpers import (
    _DF,
    _LABEL_NAMES,
    _VALUE_LABELS,
    _arrows_of,
    _layout_tree)
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_saved_moves_")
#: (label, filter(), widget kind, the value the widget is moved to -- a
#: Select by its option's LABEL --, the rows it keeps as an ``if``).  Each
#: keeps five of _DF's ten observations (2, 4, 6, 8, 10 for Foreign; 2, 4,
#: 5, 6, 7, 8, 10 by price >= 4500 ...), so every layer has rows to lose.
_MOVES = [
    ("dropdown to Foreign", "foreign, type(dropdown)", ("Select", "Foreign"),
     "foreign == 1"),
    ("range to 4500-11385", "price, type(range)",
     ("RangeSlider", (4500.0, 11385.0)), "price >= 4500 & price <= 11385"),
    ("slider to 4500", "price, type(slider)", ("Slider", 4500.0),
     "price >= 4500"),
]
from conftest import memo_build, render_models  # noqa: E402


def _run(code, args, cb_obj=None):
    """Run *code* under node with *args*; write what it left in every
    ColumnDataSource, BooleanFilter and Div back into the Python models."""
    return JsSession([]).run_code(code, args, cb_obj)


def _write(spec, df):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(df, _VALUE_LABELS, _LABEL_NAMES), fh)
    return sp, dp


def _render(spec, df=_DF):
    sp, dp = _write(spec, df)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return r


def _profile(r):
    figs = []
    _layout_tree(r._last_layout_root, figs)
    # The arrowheads too: they were one fixed Arrow annotation per row,
    # outside the profile, so a move left them where they were drawn and
    # every pcarrow case here passed (BUGS.md, 24sep2026).
    return [{"glyphs": f["glyphs"],
             "labels": [a for a in f["annotations"]
                        if a["kind"] in ("LabelSet", "MarkerLabel")],
             "arrows": _arrows_of(f["annotations"])} for f in figs]


def _move(r, action):
    """Move the page's widget and run the page's own callback for it."""
    kind, want = action
    ws = [w for w in r.filter_widgets if type(w).__name__ == kind]
    assert len(ws) == 1, f"{len(ws)} {kind} widgets on the page"
    w = ws[0]
    if isinstance(w, Select):
        raw = [v for v, lab in w.options if lab == want]
        assert raw, f"no option labelled {want!r}: {w.options}"
        w.value = raw[0]
    else:
        w.value = want
    cb = r.filter_callbacks[r.filter_widgets.index(w)]
    assert cb.code == dr._FILTER_JS
    _run(cb.code, cb.args)


@memo_build()
def _saved_move(spec, action, df=_DF):
    """``(before, after)``: the page's profile as drawn and after the move,
    from one render (WP-50 50-03: TestEveryLayerFollowsAMove's two checks
    drew the page twice); *before* is a copy, so the move cannot reach it."""
    r = _render(spec, df)
    before = copy.deepcopy(_profile(r))
    _move(r, action)
    return before, _profile(r)


def _saved_after_move(spec, action, df=_DF):
    return _saved_move(spec, action, df)[1]


@memo_build()
def _saved_of_rows(spec, if_expr, df=_DF):
    """The saved page drawn from the rows the move keeps."""
    q = json.loads(json.dumps(spec))
    q["build_options"]["filter"] = ""
    for g in q["graphs"]:
        own = (g.get("if_expr") or "").strip()
        g["if_expr"] = f"({own}) & ({if_expr})" if own else if_expr
    for k in q["kpis"]:
        own = (k.get("if_expr") or "").strip()
        k["if_expr"] = f"({own}) & ({if_expr})" if own else if_expr
    return _profile(_render(q, df))
