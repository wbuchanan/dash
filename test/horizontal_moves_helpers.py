"""Helpers of ``test/test_horizontal_moves.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_horizontal_moves`` takes
them back by name."""
import json
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import join_order_helpers as jo  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
import saved_filter_layers_helpers as sf  # noqa: E402


def _figs(spec, mode, df=None):
    df = tp._DF if df is None else df
    if mode == "saved":
        return jo._saved_figs(jo._saved(spec, df))
    return jo._served_figs(jo._served(spec, df))


def _qualified(spec, if_expr):
    q = json.loads(json.dumps(spec))
    q["build_options"]["filter"] = ""
    for g in q["graphs"]:
        own = (g.get("if_expr") or "").strip()
        g["if_expr"] = f"({own}) & ({if_expr})" if own else if_expr
    return q


def _saved_moved(spec, action, df=None):
    df = tp._DF if df is None else df
    r = jo._saved(spec, df, labels=True)
    sf._move(r, action)
    return r, jo._saved_figs(r)


def _served_moved(spec, action, df=None):
    df = tp._DF if df is None else df
    doc = jo._served(spec, df, labels=True)
    kind, want = action
    [w] = [w for w in tp._widgets_of(doc) if type(w).__name__ == kind]
    if kind == "Select":
        want = [v for v, lab in w.options if lab == want][0]
    tp._fire(w, want)
    return doc, jo._served_figs(doc)


def _moved(spec, action, mode, df=None):
    return (_saved_moved if mode == "saved" else _served_moved)(
        spec, action, df)[1]


def _kept(spec, oracle, mode, df=None):
    df = tp._DF if df is None else df
    q = _qualified(spec, oracle)
    if mode == "saved":
        return jo._saved_figs(jo._saved(q, df, labels=True))
    return jo._served_figs(jo._served(q, df, labels=True))
