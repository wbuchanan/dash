"""A served filter move reran every aggregated layer, and nothing throttled it.

BUGS.md, "lowess and fpfit cost more than they need to on large data, and a
served filter move reruns them unthrottled".  Measured: ``_stata_lowess``
takes 4.8 s at 20k rows and fpfit about 2 s at 1e6 rows, and the served app
reruns both -- per layer and per by() panel -- on every filter-widget change:

* a RangeSlider drag fires a ``value`` change on every mouse move, so one
  drag queued dozens of full recomputes;
* a scripted websocket client can send value changes as fast as it likes;
* the server is one process, so while a recompute runs every other session
  waits.

Two changes, tested here:

* a slider recomputes when the drag ENDS -- it is wired to
  ``value_throttled``, which changes once, on release -- and the dropdown
  keeps ``value``;
* every filter and brush callback goes through ``_dash_event_throttle``, a
  token bucket per callback per session: ``burst`` events run at once,
  refilled at ``rate`` per second, and whatever arrives while the bucket is
  empty is folded into ONE trailing call carrying the latest arguments.
"""
import importlib.util
import inspect
import itertools
import json
import os
import sys
import textwrap
import warnings

import numpy as np
import pandas as pd
import pytest
from bokeh.document import Document
from bokeh.models import ColumnDataSource, Div, RangeSlider, Select, Slider
from bokeh.server.callbacks import TimeoutCallback

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr
from conftest import make_data_json, make_spec

_SEQ = itertools.count()

#: Ten cars.  mean(mpg) is 21.50 overall, 19.60 domestic, 23.40 foreign and
#: 20.50 for price in [3799, 4500].
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
})
_SCATTER = {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}
_DROPDOWN = {"varname": "foreign", "type": "dropdown"}
_RANGE = {"varname": "price", "type": "range"}
_SLIDER = {"varname": "weight", "type": "slider"}


def _kpi(update="filter"):
    return {"name": "k1", "stat": "mean", "var": "mpg", "fmt": "%9.2f",
            "title": "Mean mpg", "subtitle": "", "color": "", "bgcolor": "",
            "update": update, "if_expr": "", "in_expr": ""}


# ---------------------------------------------------------------------------
# Unit tests of the bucket, with a fake document and a fake clock
# ---------------------------------------------------------------------------

class _FakeDoc:
    """Records ``add_timeout_callback(fn, ms)`` instead of scheduling it."""

    def __init__(self):
        self.scheduled = []

    def add_timeout_callback(self, fn, ms):
        self.scheduled.append((fn, ms))
        return object()


class _FakeClock:
    """A clock that moves only when the test moves it."""

    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


class _Recorder:
    """The callback being throttled: records every call, raises on request."""

    def __init__(self):
        self.calls = []
        self.fail = False

    def __call__(self, attr, old, new):
        self.calls.append((attr, old, new))
        if self.fail:
            raise RuntimeError("the recompute failed")


def _throttle(**kw):
    fn, doc, clock = _Recorder(), _FakeDoc(), _FakeClock()
    cb = dr._dash_event_throttle(doc, fn, clock=clock, **kw)
    return cb, fn, doc, clock


class TestTheDefaults:
    def test_the_defaults_are_two_per_second_and_a_burst_of_ten(self):
        assert dr._DASH_EVENT_RATE == 2.0
        assert dr._DASH_EVENT_BURST == 10


class TestAnExceptionInTheCallback:
    pass


# ---------------------------------------------------------------------------
# The generated app
# ---------------------------------------------------------------------------

def _app(tmp_path, filters=None, kpis=None):
    """(module, path): the generated app for one scatter of mpg on weight."""
    tag = next(_SEQ)
    spec = make_spec([dict(_SCATTER)], filters=filters, kpis=kpis)
    sp = tmp_path / f"s_{tag}.json"
    dp = tmp_path / f"d_{tag}.json"
    ap = tmp_path / f"a_{tag}.py"
    sp.write_text(json.dumps(spec))
    dp.write_text(json.dumps(make_data_json(_DF)))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
        ms = importlib.util.spec_from_file_location(f"_throttle_app_{tag}",
                                                    str(ap))
        mod = importlib.util.module_from_spec(ms)
        ms.loader.exec_module(mod)
    return mod, ap


def _session(mod, fake_clock=None, wrapped=None):
    """One served session: a fresh Document through the app's make_document.

    With *fake_clock*, every throttle make_document builds reads it -- the
    helper's ``clock`` argument exists for this -- so "at most ``burst`` at
    once" is exact instead of a race with the machine's speed.  With
    *wrapped*, every callback the throttle hands back is appended to it.
    make_document itself, and the rate and burst it asks for, are untouched.
    """
    real = mod._dash_event_throttle

    def _throttle_in_test(doc, fn, rate=None, burst=None, clock=None):
        cb = real(doc, fn, rate, burst,
                  fake_clock if fake_clock is not None else clock)
        if wrapped is not None:
            wrapped.append(cb)
        return cb

    mod._dash_event_throttle = _throttle_in_test
    doc = Document()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mod.make_document(doc)
    finally:
        mod._dash_event_throttle = real
    return doc


def _plain_session(mod):
    doc = Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod.make_document(doc)
    return doc


def _widget(doc, cls):
    found = [m for m in doc.select({"type": cls}) if type(m) is cls]
    assert len(found) == 1, f"expected one {cls.__name__}, found {len(found)}"
    return found[0]


def _timeouts(doc):
    return [c for c in doc.session_callbacks if isinstance(c, TimeoutCallback)]


def _kpi_text(doc):
    return " ".join(d.text for d in doc.select({"type": Div}))


def _rendered_sources(doc):
    out = []
    for m in doc.select({"type": object}):
        src = getattr(m, "data_source", None)
        if isinstance(src, ColumnDataSource) and src not in out:
            out.append(src)
    return out


def _count_recomputes(mod):
    """Every recompute, filter or brush, computes the one KPI once: count the
    calls from here on, through the app's own namespace."""
    calls = []
    real = mod._compute_kpi

    def _counting(*a, **k):
        calls.append(1)
        return real(*a, **k)

    mod._compute_kpi = _counting
    return calls


class TestAFloodOfFilterChangesIsThrottled:
    pass


class TestTheBrushIsThrottled:
    pass


