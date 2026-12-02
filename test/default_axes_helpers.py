"""Helpers of ``test/test_default_axes.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_default_axes`` takes
them back by name."""
import json
import os
import sys
import warnings
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import js_runner  # noqa: E402
from conftest import load_app  # noqa: E402
import by_scales_helpers as tb_h  # noqa: E402
from conftest import make_data_json  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "default_axes_truth.json")
P = tb_h._plot
from conftest import render_models  # noqa: E402


def _truth():
    with open(_FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _frame(which="auto"):
    df = tb_h._frame("auto")
    if which.startswith("g"):
        g = int(which[1:])
        df = df.assign(g=[float((i + 1) % g) for i in range(len(df))])
    elif which == "c5":
        df = df.assign(c=[5.0] * len(df))
    elif which == "tc":
        base = (pd.Timestamp("2001-01-01") - pd.Timestamp("1960-01-01")
                ).total_seconds() * 1000.0
        df = df.assign(t=[base + (i + 1) * 7 * 3600000.0
                          for i in range(len(df))])
    return df


def _write(spec, which="auto"):
    tag = next(tb_h._SEQ)
    sp = os.path.join(tb_h._TMP, "ns_spec_%d.json" % tag)
    dp = os.path.join(tb_h._TMP, "ns_data_%d.json" % tag)
    d = tb_h._truth()["data"]
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(_frame(which), d["auto_value_labels"],
                                 d["auto_value_label_names"], tb_h._LABELS), fh)
    return tag, sp, dp


def _spec(plots, go=None, scheme="", filt="", if_expr="", formats=None):
    s = tb_h._spec(plots, go, filt=filt, formats=formats, if_expr=if_expr)
    s["build_options"]["scheme"] = scheme
    return s


def _saved(spec, which="auto"):
    """The rendered saved page's renderer (figures, callbacks, widgets)."""
    _tag, sp, dp = _write(spec, which)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return r


def _served(spec, which="auto"):
    """The served app's document, drawn once and outside any warning
    capture of its own: its session notes reach the caller's capture
    (test_axis_look_options reads them), as the import-time draw's did."""
    from bokeh.document import Document
    tag, sp, dp = _write(spec, which)
    ap = os.path.join(tb_h._TMP, "ns_app_%d.py" % tag)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(ap)
    mod = load_app(ap, "_ns_app_%d" % tag, draw=False)
    doc = Document()
    mod.make_document(doc)
    return doc


def _figs(mode, spec, which="auto"):
    if mode == "saved":
        return tb_h._panels(list(_saved(spec, which).figures.values()))
    return tb_h._panels(tb_h._figs_of(_served(spec, which).roots))


def _axis(f, letter, name="default"):
    from bokeh.models.axes import ContinuousAxis
    sides = (f.left + f.right) if letter == "y" else (f.below + f.above)
    attr = letter + "_range_name"
    return [a for a in sides if isinstance(a, ContinuousAxis)
            and getattr(a, attr, "default") == name][0]


def _range(f, letter, name="default"):
    return (getattr(f, letter + "_range") if name == "default"
            else getattr(f, "extra_%s_ranges" % letter)[name])


def _ticks(f, letter, name="default"):
    return tb_h._major_ticks(_axis(f, letter, name))


def _inner(f, letter, name="default"):
    ax = _axis(f, letter, name)
    kind = "log" if type(ax).__name__ == "LogAxis" else None
    return dr._dash_range_hull(_range(f, letter, name), kind,
                               margin=f._dash_margin[letter])


def _steps(major):
    lo, d, hi = major
    if d is None or d == 0:
        return [lo] if lo == hi else [lo, hi]
    return [round(v, 9) for v in tb_h._steps(lo, hi, d)]


def _near(a, b, span, tol=1e-6):
    return abs(float(a) - float(b)) <= tol * max(abs(span), 1e-12)
_SC = [P("scatter", "mpg", "weight")]


def _pick(w, value):
    from bokeh.models import Select
    if isinstance(w, Select):
        return [v for v, lab in w.options if lab == value][0]
    return value


def _move_saved(r, kind, value):
    """Set the saved page's widget and run its filter callback under node."""
    w = [x for x in r.filter_widgets if type(x).__name__ == kind][0]
    w.value = _pick(w, value)
    js_runner.JsSession(r.filter_callbacks).run(
        r.filter_callbacks[r.filter_widgets.index(w)])
    return tb_h._panels(list(r.figures.values()))


def _move_served(doc, kind, value):
    import mode_parity_helpers as mp
    w = [x for x in mp._widgets_of(doc) if type(x).__name__ == kind][0]
    mp._fire(w, _pick(w, value))
    return tb_h._panels(tb_h._figs_of(doc.roots))


def _after(mode, spec, kind, value, which="auto"):
    if mode == "saved":
        return _move_saved(_saved(spec, which), kind, value)
    return _move_served(_served(spec, which), kind, value)
_RANGE = ("price, type(range)", "RangeSlider", (3291.0, 7075.5))
_DROP = ("foreign, type(dropdown)", "Select", "Foreign")


def _axes_of(figs):
    out = []
    for f in figs:
        for letter, name in (("y", "default"), ("x", "default")) + tuple(
                ("y", k) for k in f.extra_y_ranges):
            rng = _range(f, letter, name)
            out.append((letter, name, _ticks(f, letter, name),
                        float(rng.start), float(rng.end)))
    return out


def _same_axes(a, b, rel=1e-9):
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x[:3] != y[:3]:
            return False
        for u, v in zip(x[3:], y[3:]):
            if abs(u - v) > rel * max(abs(u), abs(v), 1.0):
                return False
    return True


# ---------------------------------------------------------------------------
def _zoom_cb(rng):
    cbs = (rng.js_property_callbacks or {}).get("change:start", [])
    return [c for c in cbs if dr._DASH_AXIS_ZOOM_JS in c.code][0]
