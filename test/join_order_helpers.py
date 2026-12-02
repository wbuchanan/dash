"""Helpers of ``test/test_join_order.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_join_order`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import warnings
from bokeh.document import Document
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402
from saved_filter_layers_helpers import _move  # noqa: E402
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_join_order_")


def _data_json(df, value_labels=None, label_names=None):
    d = make_data_json(df, value_labels, label_names)
    # Labels named explicitly (index.md A7): each variable labelled by its
    # name, whatever the helper's default.
    d["StataJSON"]["variableLabels"] = {c: c for c in df.columns}
    return d


def _write(spec, df, value_labels=None, label_names=None):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(_data_json(df, value_labels, label_names), fh)
    return tag, sp, dp


def _saved(spec, df, labels=False, page=False):
    vl, ln = (tp._VALUE_LABELS, tp._LABEL_NAMES) if labels else (None, None)
    _, sp, dp = _write(spec, df, vl, ln)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        html = r.render()
    if page:
        return r, sorted(str(w.message) for w in caught), html
    return r


def _served_module(spec, df, labels=False):
    vl, ln = (tp._VALUE_LABELS, tp._LABEL_NAMES) if labels else (None, None)
    tag, sp, dp = _write(spec, df, vl, ln)
    ap = os.path.join(_TMP, f"app_{tag}.py")
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, f"_join_order_{tag}")
    return mod, [str(w.message) for w in built]


def _served(spec, df, labels=False, msgs=False):
    mod, built = _served_module(spec, df, labels)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    if msgs:
        return doc, sorted(built + [str(w.message) for w in caught])
    return doc


def _saved_move(spec, df, action):
    r = _saved(spec, df, labels=True)
    _move(r, action)
    return r


def _served_move(spec, df, action):
    """The served document after one widget move, and every warning the
    move raised."""
    doc = _served(spec, df, labels=True)
    kind, want = action
    ws = [w for w in tp._widgets_of(doc) if type(w).__name__ == kind]
    assert ws, f"no {kind} widget in the served document"
    w = ws[0]
    raw = [v for v, lab in w.options if lab == want]
    assert raw, f"no option labelled {want!r}: {w.options}"
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        tp._fire(w, raw[0])
    return doc, [str(m.message) for m in caught]


def _figs_of(root):
    out = []

    def visit(m):
        if isinstance(m, (list, tuple)):
            for x in m:
                visit(x)
            return
        if m is None:
            return
        if type(m).__name__ == "figure":
            out.append(m)
            return
        for attr in ("children", "tabs", "child"):
            k = getattr(m, attr, None)
            if k is not None:
                visit(k)
    visit(root)
    return out


def _saved_figs(r):
    return _figs_of(r._last_layout_root)


def _served_figs(doc):
    out = []
    for root in doc.roots:
        out.extend(_figs_of(root))
    return out
_FOREIGN = ("Select", "Foreign")
