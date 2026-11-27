"""test_served_dates.py -- the served app reads a Stata date as the saved
page does, and a number given for a date axis is a Stata date (WP-27).

Two BUGS.md entries:

* "The generated server app has no date handling at all".  Measured
  23sep2026 at 4ede074: a line of mpg over a %td ``when`` drew a
  DatetimeAxis with the tooltip ``@{when}{%F}`` saved, and a LinearAxis over
  the raw day numbers 15340, 15341, ... with ``@{when}`` served.  The served
  loader coerced every column with ``pd.to_numeric`` and nothing converted
  the columns a figure draws; KPI cards showed the day number, a range or
  slider filter over a date was a plain RangeSlider/Slider over day numbers.
  The served app now loads its frame through the saved loader's own column
  reader (``_dash_load_columns``), so every figure, tooltip, card, widget
  and filter move is drawn from the same datetime64[ms] columns.

* "A number given for a date axis is read as epoch milliseconds".
  Measured 24sep2026 (WP-25): on a %td axis ``xline(14979)`` was drawn at
  1970-01-01 00:00:14.979 where Stata draws 04jan2001; ``xscale(range(14977
  14980))`` and ``xlabel(14977 14979)`` placed their bounds and ticks in
  1970 too.  twoway reads a number on a date axis as a value of the
  variable, in its unit: days for %td, milliseconds for %tc, periods for
  %tw/%tm/%tq/%th, years for %ty.

Every expected date is Stata's: ``display %tdCCYY-NN-DD 14979`` is
2001-01-04 (the BUGS.md measurement), and 492 (%tm), 164 (%tq), 82 (%th),
2132 (%tw) and 2001 (%ty) are each Stata's first period of 2001 by the
definitions ``_stata_dates_to_datetime`` holds to Stata's measured values
(test_date_range.py).  Epoch milliseconds are days after 01jan1970 times
86,400,000: 2001-01-01 is 978307200000 and 2001-01-04 978566400000.
"""
import json
import math
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
import pytest
from bokeh.models import (DatetimeAxis, Div, DateRangeSlider, DateSlider,
                          FixedTicker, GlyphRenderer, HoverTool, LinearAxis,
                          Plot, Range1d, RangeSlider, Select, Slider, Span)

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import drawn_renderers  # noqa: E402
from test_date_range import (_COMPUTED, _DATES, _HALF_GAP, _HI_MS,  # noqa: E402
                             _bounds_for,
                             _ISO, _LO_MS, _MS, _PAST, _card, _filter, _frame,
                             _iso, _kpi, _outside, _plot_for, _saved, _served,
                             _spec, _spread_frame, _x_extents)

_DAY = 86_400_000.0
_JAN1_2001 = 978307200000.0
_JAN4_2001 = 978566400000.0


def _figs(doc):
    # Flipped (WP-30 P1.15a): a by() grid's chrome cells (bare Plots that
    # hold its overall text, twoway's "Graphs by" note) are not figures.
    # Flipped (WP-42 CV-3): a colour key cell (a bare Plot holding the
    # key's z axis, beside the figure) is not a figure.
    from by_panel_probe import is_chrome
    return [p for p in doc.select({"type": Plot}) if not is_chrome(p)
            and "dash_key_cell" not in (p.tags or [])]


def _served_fig(doc):
    (fig,) = _figs(doc)
    return fig


def _hover_tooltips(fig):
    return [list(t.tooltips or []) for t in fig.tools
            if isinstance(t, HoverTool)]


def _hover_formatters(fig):
    return [dict(t.formatters or {}) for t in fig.tools
            if isinstance(t, HoverTool)]


def _served_widgets(doc, cls):
    return [w for w in doc.select({"type": cls})
            if hasattr(w, "_dash_var")]


def _fire(widget, value):
    """Set the widget and run the app's own change callbacks, as Bokeh does
    after a browser event (test_mode_parity.py's rule)."""
    widget.value = value
    for key in ("value", "value_throttled"):
        for cb in list(widget._callbacks.get(key, [])):
            cb("value", None, value)


def _drawn(fig, var="date"):
    """The ISO dates of every glyph source that carries *var*."""
    out = []
    for r in drawn_renderers(fig):
        if isinstance(r, GlyphRenderer) and var in r.data_source.data:
            out.append([_iso(v) for v in r.data_source.data[var]])
    return out


_LINE = [{"type": "line", "yvar": "close", "xvar": "date", "options": {}}]
_SCATTER = [{"type": "scatter", "yvar": "close", "xvar": "date",
             "options": {}}]


# ===========================================================================
# 1. The served figure: a date axis, date coordinates, a date tooltip
# ===========================================================================


# ===========================================================================
# 2. KPI cards
# ===========================================================================


# ===========================================================================
# 3. Filters over a date, and a move of each
# ===========================================================================

class TestTheServedDateFilter:

    pass


class TestHostileDateFilterValues:
    """A client sets a widget's value; whatever it sends, the move runs to
    the end and the document still writes."""


# ===========================================================================
# 4. One loader for both modes
# ===========================================================================

class TestOneColumnReader:


    def test_the_reader_converts_dates_and_numbers(self):
        df = pd.DataFrame({"d": [14977.0, None], "n": ["1", "x"],
                           "s": ["a", "b"]})
        dvars, nfmts = dr._dash_load_columns(
            df, {"d": "%td", "n": "%9.2fc", "s": "%td"}, {"s"})
        assert dvars == {"d": "td"} and nfmts == {"n": "%9.2fc"}
        assert [_iso(v) for v in df["d"]] == ["2001-01-02", None]
        assert str(df["d"].dtype) == "datetime64[ms]"
        assert df["n"].tolist()[0] == 1.0 and math.isnan(df["n"].tolist()[1])
        assert df["s"].tolist() == ["a", "b"]

    def test_a_hostile_format_is_no_date(self):
        df = pd.DataFrame({"d": [1.0]})
        dvars, _ = dr._dash_load_columns(
            df, {"d": "%tq" + "x" * 100000}, set())
        # Any %t<kind> prefix is the kind, as _stata_date_kind reads it.
        assert dvars == {"d": "tq"}
        df = pd.DataFrame({"d": [1.0]})
        dvars, _ = dr._dash_load_columns(df, {"d": ["%td"]}, set())
        assert dvars == {}

    def test_a_million_dates_load_in_bounded_time(self):
        """Vectorised: no Python loop per row."""
        df = pd.DataFrame({"d": np.arange(1_000_000, dtype=float)})
        t0 = time.perf_counter()
        dr._dash_load_columns(df, {"d": "%td"}, set())
        assert time.perf_counter() - t0 < 5.0
        assert str(df["d"].dtype) == "datetime64[ms]"


# ===========================================================================
# 5. A number given for a date axis is a Stata date in the variable's unit
# ===========================================================================

#: (kind, the Stata value of the first period of 2001, its epoch ms).
_KIND_POINTS = [
    ("td", 14979.0, _JAN4_2001),
    ("tc", 14979 * _DAY, _JAN4_2001),
    ("tw", 2132.0, _JAN1_2001),
    ("tm", 492.0, _JAN1_2001),
    ("tq", 164.0, _JAN1_2001),
    ("th", 82.0, _JAN1_2001),
    ("ty", 2001.0, _JAN1_2001),
]


def _both(tmp_path, spec, df):
    r, sw = _saved(tmp_path, spec, df)
    doc, vw = _served(tmp_path, spec, df)
    return [("saved", r.figures["g1"], sw), ("served", _served_fig(doc), vw)]


def _kind_frame(kind, value):
    step = _DAY if kind == "tc" else 1.0
    return _frame([value - step, value, value + step])


def _spans(fig, dim):
    return [s.location for s in fig.center
            if isinstance(s, Span) and s.dimension == dim]


class TestANumberOnADateAxisIsAStataDate:


    def test_a_thousand_positions_convert_at_once(self, tmp_path):
        vals = " ".join(str(14977 + i) for i in range(1000))
        spec = _spec(_LINE, graph_options={"xline": vals})
        r, _w = _saved(tmp_path, spec, _frame())
        spans = _spans(r.figures["g1"], "height")
        assert len(spans) == 1000 and spans[2] == _JAN4_2001

    def test_the_axis_reader(self):
        assert dr._dash_axis_positions([14979, "x", None, 2936550], "td") == [
            _JAN4_2001, None, None, None]
        assert dr._dash_axis_positions([14979.5], None) == [14979.5]
        assert dr._dash_axis_positions([], "td") == []
