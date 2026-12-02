"""Helpers of ``test/test_added_text.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_added_text`` takes
them back by name."""
import os
import re
import sys
import warnings
from bokeh.models import Label
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import join_order_helpers as jo  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import render_models  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402


def _at(y, x, lines, opts="", ya=1, xa=1, kind="text"):
    """One record as dash.ado's _dash_at_json writes it."""
    return {"at_kind": kind, "at_y": y, "at_x": x, "at_yaxis": ya,
            "at_xaxis": xa, "at_lines": list(lines), "at_opts": opts}


def _spec(records, plots=None, go=None, bo=None):
    g = dict(go or {})
    g["added_text"] = list(records)
    g["added_text_n"] = str(len(records))
    return tp._spec(plots or [plot_for("scatter")],
                    dict({"scheme": "stcolor"}, **(bo or {})), g)


def _saved(spec, df=None, caught=None):
    _, sp, dp = jo._write(spec, tp._DF if df is None else df,
                          tp._VALUE_LABELS, tp._LABEL_NAMES)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        r = render_models(dr.DashRenderer(sp, dp))
    if caught is not None:
        caught.extend(str(x.message) for x in w)
    return r


def _figs(spec, mode, df=None, caught=None):
    """The figures of *spec* built in *mode*; every warning raised goes to
    *caught* when given."""
    if mode == "saved":
        return jo._saved_figs(_saved(spec, df, caught))
    doc, msgs = jo._served(spec, tp._DF if df is None else df, msgs=True)
    if caught is not None:
        caught.extend(msgs)
    return jo._served_figs(doc)


def _labels(fig):
    return [m for m in fig.center
            if isinstance(m, Label) and "dash_added_text" in (m.tags or [])]


def _all_labels(spec, mode, df=None):
    return [lab for f in _figs(spec, mode, df) for lab in _labels(f)]


def _pt(size):
    m = re.fullmatch(r"([0-9.]+)(pt|px)", str(size))
    assert m, f"font size {size!r} is not a pt or px string"
    return float(m.group(1)) * (0.75 if m.group(2) == "px" else 1.0)
