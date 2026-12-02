"""The same command must draw the same dashboard in both modes.

`dash` has two renderers. ``DashRenderer`` builds Bokeh models directly;
``ServerAppBuilder`` emits a ``.py`` file that builds them again, in generated
string literals. They drifted, and nothing could tell:

* ``scheme()`` reached one and not the other, so every served plot was
  ``#1f77b4`` on white
* ``msize(large)`` meant 15px in one and 12px in the other -- two size maps
  for one set of Stata keywords
* ``dash histogram mpg`` drew 8 bars in one and 20 in the other, and 20 is
  not the answer Stata gives
* ``layout()``, ``tabs()``, ``filterposition()`` and ``subtitle()`` were
  read by one and ignored by the other
* ``link()`` shared a source in one and silently did nothing in the other

Each of those has its own regression test. This file is the standing guard:
it renders a corpus through BOTH paths and compares the models, so the next
divergence fails here rather than being found by a user.

**What this file used to miss.** GAPS.md D8: the corpus covered 17 of 38
plot types, set none of ``by()``, ``link()``, ``filter()``, ``tabs()`` or a
KPI, and the profile collected seven glyph style properties and nothing
else -- not the rows a glyph draws, not the tools, not the tooltips, not the
legend, not the axes, not where a figure sits in the document.  Every
divergence GAPS.md D2-D6 records was invisible to it.  The corpus now covers
every plot type the code dispatches (``TestTheCorpusIsComplete`` derives the
list from the dispatch tables, so a type cannot be added without an entry)
and every cross-cutting feature, and the profile is the whole document:
layout tree, widgets, KPI cards, and for every figure its glyphs with the
rows and coordinates they draw, annotations, legend, tools with their
tooltips, axes and chrome.

**What the wider profile found the day it was written** (each is fixed in
WP-12 or enumerated below with its reason): the served legend hid a layer
on click and the saved one did not; ``legend(position(6) rows(1))`` was
horizontal saved and vertical served; a served histogram titled its y axis
with the variable and the saved one titled it nothing, where Stata writes
"Density"; ``xlabel(2000(1000)4000)`` fixed the ticks saved and was ignored
served; ``yaxis(2)`` built a second axis saved and none served;
``colorvar()`` coloured by the variable saved and by the scheme served; a
``level(90)`` band was drawn at 95% served; a dropdown's option values were
``0``/``1`` saved and ``0.0``/``1.0`` served; a threshold slider was titled
"price >=" saved and "price" served; a KPI card sat before its graph saved
and after it served; the title header was two classed Divs saved and one
inline-styled Div served; a faceted graph inside ``tabs()`` was two panels
saved and one nested grid served.

**Legitimate differences are listed explicitly**, not tolerated by a loose
comparison -- a test that accepts unknown differences passes the next drift
too. See ``ALLOWED``.
"""
import copy
import itertools
import json
import math
import os
import re
import sys
import tempfile
import warnings
from collections import Counter
from unittest import mock

import numpy as np
import pandas as pd
import pytest

# Run at batch ends and at release (make test-all, make test-batch), not in
# the default run of the whole suite (test/conftest.py, the batch tier).
pytestmark = pytest.mark.batch
from bokeh.document import Document
from bokeh.models import (Arrow, Band, BoxAnnotation, ColorBar,
                          ColumnDataSource, CustomJS, Div,
                          GridBox, GridPlot, HoverTool,
                          Label, LabelSet, Legend, Node, RangeSlider, Select,
                          Slider, Span, TabPanel, Tabs, Title, ToolProxy,
                          Widget)

import mode_parity_helpers  # noqa: E402
from mode_parity_helpers import (  # noqa: E402,F401
    ALLOWED, CORPUS, MOVE_CORPUS, _BS_CELL, _BS_FILTER_BAR_START,
    _BS_GRID_CELL_RE, _BS_ROW, _BS_SECTION_ROW, _BS_SUBTITLE_RE,
    _BS_TABS_CELL_START, _BS_TITLE_RE, _CACHE, _CARD_OPEN, _COORDS,
    _CVAR_MOVES, _CVAR_PREFIX, _DF, _EMPTIED_LAYERS, _EMPTYING_MOVES,
    _HERE, _LABEL_NAMES, _MISSING_X_DF, _MOVED_LAYERS, _MOVES, _MULTI_MOVE,
    _OWN_QUALIFIER_MOVES, _P123A_MOVES, _P123A_MOVE_SPECS, _P123A_W,
    _ROOT_ID_RE, _S03_DIR, _SEQ, _SLIDER_Y2_MOVE, _STYLE, _TMP,
    _TRIAL_NAMES, _VALUE_LABELS, _ado_supported_types, _allowed,
    _annotations, _arrow_heads, _arrows_of, _assert_heads_on_shafts, _axes,
    _bs_grid_cell_classes_from_doc, _bs_grid_cell_classes_from_markup,
    _bs_markup_page, _bs_markup_tree, _build_options, _case, _chrome,
    _colour_of, _css_color_of, _diff, _drawn, _drawn_text, _explain,
    _figure_profile, _figures_in, _fire, _glyph_profile, _grid_toolbar,
    _is_saved_only, _is_saved_status_chrome, _is_stale_status, _kpi,
    _kpi_card, _label_of, _layout_node, _layout_tree, _mata_expanded_types,
    _mlabel_renderers, _move_case, _move_widget_value, _num, _own,
    _plain_arg, _render_pair, _saved_js_after_move, _saved_with_qualifier,
    _sc, _script_heads, _served, _served_after_move, _served_build, _sides,
    _spec, _spec_of, _standalone, _standalone_page, _svg_action, _tools,
    _tr13_grid, _tr13_plot, _unwrap_columns, _walk_models, _widget_profile,
    _widgets_of, _write)
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr
from conftest import make_data_json, load_app
from server_layer_defects_helpers import plot_for


from conftest import render_models, trial_by_blocks  # noqa: E402
from conftest import is_key_proxy  # noqa: E402



# ---------------------------------------------------------------------------
# Spec construction
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Profiles: everything a document shows, as plain comparable data
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# One render per corpus entry, shared by every comparison
# ---------------------------------------------------------------------------


_SAVED_CACHE = {}


def _render_saved(name, spec):
    """The saved half of ``_render_pair``: ``{"tree", "figures",
    "warnings", "bs"}`` of the saved page alone, rendered once per entry.
    No served app is built."""
    if name in _SAVED_CACHE:
        return _SAVED_CACHE[name]
    with mock.patch.object(dr, "components", wraps=dr.components) as handed:
        r, std_w = _standalone(spec)
        page = None
        if getattr(r, "_last_layout_root", None) is None:
            handed.reset_mock()
            r, std_w, page = _standalone_page(spec)
    embedded = {m.id: m for call in handed.call_args_list
                for m in call.args[0]}
    std_figs = []
    root = getattr(r, "_last_layout_root", None)
    if root is None:
        _allowed("layout(bs) is standalone markup")
        std_tree = _bs_markup_page(r, page, std_figs, embedded)
        if len(std_tree) == 1:
            std_tree = std_tree[0]
    else:
        std_tree = _layout_tree(root, std_figs)
    out = {"tree": std_tree, "figures": std_figs, "warnings": std_w,
           "bs": root is None}
    _SAVED_CACHE[name] = out
    return out



# ---------------------------------------------------------------------------
# The corpus
# ---------------------------------------------------------------------------


_P123A_SPECS = [
    ("P1.23a: scatteri and function on a date axis",
     [plot_for("line", yvar="mpg", xvar="when"),
      {"type": "scatteri", "values": [[20.0, 15345.0]], "options": {}},
      {"type": "function", "expr": "20",
       "options": {"range": "15342 15344", "n": "3"}}], None),
    ("P1.23a: rarea of a date y",
     [{"type": "rarea", "yvar1": "when", "yvar2": "when", "xvar": "weight",
       "options": {}}], None),
    ("P1.23a: a date second axis with yline2 and yscale2 range",
     [plot_for("line", yvar="mpg", xvar="weight"),
      plot_for("line", {"yaxis": "2"}, yvar="when", xvar="weight")],
     {"yline2": "15345", "yscale2": "range(15330 15360)"}),
    ("P1.23a: a date beside a number",
     [plot_for("scatter", yvar="mpg", xvar="when"),
      plot_for("scatter", yvar="mpg", xvar="weight")], None),
    ("P1.23a: a date beside a number under by()",
     [plot_for("scatter", yvar="mpg", xvar="when"),
      plot_for("scatter", yvar="mpg", xvar="weight")], {"by": "foreign"}),
    ("P1.23a: an explicit base on a date axis",
     [plot_for("bar", {"base": "15330"}, yvar="when", xvar="weight")], None),
    ("P1.23a: an off-range scatteri on a date axis",
     [plot_for("line", yvar="mpg", xvar="when"),
      {"type": "scatteri", "values": [[20.0, 99999999.0]], "options": {}}],
     None),
    ("P1.23a: a literal past the browser's dates",
     [plot_for("line", yvar="mpg", xvar="when"),
      {"type": "scatteri", "values": [[20.0, 1e9]], "options": {}}], None),
]
_P123A_CASES = [_case(n, p, _P123A_W, go) for n, p, go in _P123A_SPECS]

for _f, _t in (("linepattern-zqpb.style", 'set pattern "4 1 .1 1"\n'),
               ("linewidth-zqw.style", "set val 2\n"),
               ("gsize-zqg.style", "set val     10\nset sztype  relative\n"),
               ("scheme-w45p.scheme", "#include s2color\nclockdir p 9\n"),
               ("scheme-w45n9.scheme",
                "#include s2color\nclockdir note_position 9\n")):
    with open(os.path.join(_S03_DIR, _f), "w", encoding="utf-8") as _fh:
        _fh.write(_t)



#: Dates.  The served app had no date handling at all (BUGS.md, "The
#: generated server app has no date handling at all"): measured 23sep2026 a
#: line over a %td ``when`` drew a DatetimeAxis with ``@{when}{%F}`` saved
#: and a LinearAxis over 15340, 15341, ... with ``@{when}`` served, and a
#: date-valued KPI read the day number.  These entries were a hand-made
#: strict xfail until WP-27 (24sep2026) loaded the served frame through the saved
#: loader's column reader; every comparison now runs, as for CORPUS.
_W = {"formats": {"when": "%td"}}
DATE_CORPUS = [
    _case("a date on the x axis",
          [plot_for("line", yvar="mpg", xvar="when")], _W),
    _case("a date-valued KPI", [_sc()], _W,
          kpis=[_kpi(stat="max", var="when")]),
    _case("a date KPI: min, median and count", [_sc()], _W,
          kpis=[_kpi(stat="min", var="when"),
                _kpi(name="k2", stat="median", var="when"),
                _kpi(name="k3", stat="count", var="when")]),
    _case("a date on the y axis",
          [plot_for("line", yvar="when", xvar="mpg")], _W),
    _case("a scatter and an lfit over a date",
          [plot_for("scatter", yvar="mpg", xvar="when"),
           plot_for("lfit", yvar="mpg", xvar="when")], _W),
    _case("a monthly date on the x axis",
          [plot_for("connected", yvar="mpg", xvar="when")],
          {"formats": {"when": "%tm"}}),
    _case("a clock on the x axis",
          [plot_for("scatter", yvar="mpg", xvar="when")],
          {"formats": {"when": "%tc"}}),
    _case("hover() of a date", [_sc()], _W, go={"hover": "when"}),
    # WP-29 P0.10: a variable named only in hover(), and one the data
    # does not hold.
    _case("hover() of a variable no layer plots, a dropdown filter",
          [_sc()], {"filter": "foreign, type(dropdown)"}, {"hover": "rep"}),
    _case("hover() naming a variable not in the data", [_sc()], None,
          {"hover": "rep nosuch"}),
    _case("mlabel() of a date",
          [plot_for("scatter", {"mlabel": "when"}, yvar="mpg",
                    xvar="when")], _W),
    _case("by() over a date axis",
          [plot_for("line", yvar="mpg", xvar="when")], _W,
          go={"by": "foreign"}),
    _case("a date range filter",
          [plot_for("line", yvar="mpg", xvar="when")],
          dict(_W, filter="when, type(range)")),
    _case("a date slider filter",
          [plot_for("line", yvar="mpg", xvar="when")],
          dict(_W, filter="when, type(slider)")),
    _case("a date dropdown filter",
          [plot_for("line", yvar="mpg", xvar="when")],
          dict(_W, filter="when, type(dropdown)")),
    _case("xline, xlabel and xscale(range()) on a date axis",
          [plot_for("line", yvar="mpg", xvar="when")], _W,
          go={"xline": "15342", "xlabel": "15340 15345 \"mid\" 15349",
              "xscale": "range(15339 15350)"}),
    # WP-29 P0.8 (section 05): computed layers of a date in its units.
    _case("a histogram of a date, width() and start() in days",
          [plot_for("histogram", {"width": "3", "start": "15340"},
                    var="when")], _W),
    _case("a kdensity of a monthly date",
          [plot_for("kdensity", {"bwidth": "1"}, var="when")],
          {"formats": {"when": "%tm"}}),
    _case("an lpoly over a date, bwidth() in days",
          [plot_for("scatter", yvar="mpg", xvar="when"),
           plot_for("lpoly", {"bwidth": "3"}, yvar="mpg", xvar="when")], _W),
    # Flipped (WP-44 AX-18): a lone fit's axis is labelled with the
    # date's numbers, as twoway labels it (was: keeps the date axis).
    _case("a lone lfit over a date labels its numbers",
          [plot_for("lfit", yvar="mpg", xvar="when")], _W),
    # D05-4's mixed axis (section 05 Evidence 8).
    _case("a date fit on an axis shared with a number",
          [plot_for("scatter", yvar="mpg", xvar="weight"),
           plot_for("lfit", yvar="mpg", xvar="when")], _W),
    # WP-29 P0.20 (section 05): KPI statistics of a date in its units.
    _case("spreads and a sum of a date", [_sc()], _W,
          kpis=[_kpi(stat="sd", var="when"),
                _kpi(name="k2", stat="iqr", var="when"),
                _kpi(name="k3", stat="sum", var="when")]),
    # WP-28 B2: the extent after the layers, the same in both modes.
    _case("yscale(range(100))", [_sc()], None, {"yscale": "range(100)"}),
    _case("yscale(r(0 100) rev)", [_sc()], None, {"yscale": "r(0 100) rev"}),
    _case("ylabel(0(20)100, norescale)", [_sc()], None,
          {"ylabel": "0(20)100, norescale"}),
    _case("yscale(range(abc))", [_sc()], None, {"yscale": "range(abc)"}),
    # WP-30 P1.4b: marker labels and the colour bar in the scheme's style.
    _case("mlabel, s1rcolor", [plot_for("scatter", {"mlabel": "mpg"})],
          {"scheme": "s1rcolor"}),
    _case("colour bar, s1rcolor", [plot_for("scatter", {"colorvar": "price"})],
          {"scheme": "s1rcolor"}),
    _case("mlabel on bar and pcarrow, sttrans",
          [plot_for("scatter"), plot_for("bar", {"mlabel": "mpg"}),
           plot_for("pcarrow", {"mlabel": "mpg"})], {"scheme": "sttrans"}),
    # WP-30 P1.23a (section 35): date positions on every axis.
    *_P123A_CASES,
    # WP-44 44-04 (AX-18): numbers where twoway labels numbers; log date
    # axes drawn.
    _case("kdensity date numbers",
          [plot_for("kdensity", var="when")], _W),
    _case("lfit first on date numbers",
          [plot_for("lfit", yvar="mpg", xvar="when"),
           plot_for("scatter", yvar="mpg", xvar="when")], _W),
    _case("function first on date numbers",
          [{"type": "function", "expr": "20",
            "options": {"range": "15340 15350"}},
           plot_for("scatter", yvar="mpg", xvar="when")], _W),
    _case("xscale log on date",
          [plot_for("line", yvar="mpg", xvar="when")], _W,
          go={"xscale": "log"}),
    # WP-44 44-04 (DG-6): a %tC axis ticked in raw units (price read as
    # %tC milliseconds: the corpus frame holds no 1972-or-later time).
    _case("tC ticks", [plot_for("scatter", yvar="mpg", xvar="price")],
          {"formats": {"price": "%tC"}}),
    # WP-44 44-03: scales.
    _case("yscale off fill (WP-44 44-03)", [_sc()],
          go={"yscale": "off fill"}),
    _case("yscale noatanh (WP-44 44-03)", [_sc()],
          go={"yscale": "noatanh"}),
    _case("yscale style vertical_nogrid (WP-44 44-03)", [_sc()],
          go={"yscale": "style(vertical_nogrid)"}),
    _case("ylabel minmax empty (WP-44 44-03)", [_sc()],
          go={"xlabel": "#5", "ylabel": "minmax"}, if_expr="price < 0"),
    # WP-44 WE (AX-20): an offset bar ticked over its x.  (AX-19's rows
    # need a missing value, which this frame has none of: both modes are
    # held to twoway in test_axis_rows_p9.py.)
    _case("bar baroffset (WP-44 AX-20)",
          [plot_for("bar", {"baroffset": "3"}, yvar="mpg", xvar="rep")]),
]

#: The entries a report is the point of, with the report each must make.
#: test_same_warnings compared the two modes' lists alone, so an entry
#: whose report both modes stopped making compared [] with [] and passed.
#: Measured 24sep2026: these eleven are every entry that reports anything
#: but a layer drawn empty (the lpoly entries' "drew nothing" is not what
#: they exist for).
_MUST_WARN = {
    "an unknown named style":
        "dash: named style bogus not found in class areastyle",
    # Flipped (18oct2026): an unknown colour is noted in twoway's words,
    # which name the colour, not the option.
    "line, an unknown colour drawn black":
        "dash: named style bogus not found in class color, default "
        "attributes used",
    "line, a colour clcolor() cannot name":
        "dash: named style notacolour not found in class color",
    "a format mlabformat() cannot reproduce":
        "dash: mlabformat(%12s) is not a display format dash reproduces",
    "scatteri with labels, clock positions and a missing point":
        "dash: scatteri clock position(s) 3.5 are not a whole number",
    "note, caption and subtitle with sub-options":
        "dash: subtitle() sub-option(s) not implemented and ignored: "
        "astextbox",
    "graph title with sub-options":
        "dash: title() sub-option(s) not implemented and ignored: drawview",
    # Flipped: WP-31 D4b draws colgap(); stacked is still named.
    # Flipped: WP-43 LT-21 draws stacked; symplacement() is still named.
    # Flipped (WP-43 LT-21): symplacement() is drawn
    # (test_legend_keys.py::TestSymplacement); orientation() is still
    # named.
    # Flipped (WP-49 basic:PT-12): orientation(vertical) is taken in
    # silence (twoway draws the same picture with it and prints nothing (noted_option_truth.json sub_probes legend(orientation(vertical)))); bexpand is still named.
    "legend with an unimplemented sub-option":
        "dash: legend() sub-option(s) not implemented and ignored: "
        "bexpand",
    "xscale(range()) and yscale with an unimplemented sub-option":
        "dash: yscale() sub-option(s) not implemented and ignored: "
        "logit",
    # Flipped (WP-44 AX-14): labstyle() is read from the scheme's text
    # styles; a name it has not got prints twoway's note (measured
    # 06nov2026: "named style bogus not found in class textstyle").
    "xlabel with an unimplemented sub-option":
        "dash: named style x not found in class textstyle, default "
        "attributes used",
    # Flipped (WP-31 D10c): style(econ) is drawn as its options, named in
    # its own line; bgcolor(red) is the sub-option still ignored.
    "by() with an unimplemented sub-option":
        # Flipped (WP-41 BY-7): spacers(ring(2)), bgcolor() being taken.
        # Flipped (WP-49 basic:PT-12): style(foo), spacers() being taken.
        # Flipped (WP-49 LT-25): style(foo) gets twoway's bygraphstyle note
        # (noted_option_truth.json lt25 by_style_foo); no by() sub-option is
        # left unimplemented.
        "dash: named style foo not found in class bygraphstyle, default "
        "attributes used",
    "filter() with an unknown type":
        "dash: filter(price, type(bogus)): type() must be one of",
    "yscale(range(abc))":
        "dash: yscale(range()) ignores abc, which is not a number",
    "hover() naming a variable not in the data":
        "dash: hover() of graph 'g1' names variable(s) not in the data -- "
        "'nosuch'",
    # WP-29 P0.2: raised at build time in both modes.
    "by(foreign, yrescale) yscale(range(0))":
        "dash: graph 'g1': by(, yrescale) draws each panel on its own y "
        "scale; yscale(range()) is not applied, as in twoway.",
    # WP-29 P0.5: raised at build time in both modes.
    "ylabel2 with no second-axis layer":
        "dash: graph 'g1': ylabel2() (ylabel(..., axis(2))) is not drawn: "
        "no layer is on yaxis(2).",
    # WP-30 P1.22: the fallback names what it needs, in both modes.
    "function without points needing Stata (WP-30 P1.22)":
        "dash: graph 'g1' plot 2 (function) drew nothing: it needs the "
        "points Stata computes for it when dash registers the graph",
    # WP-30 P1.11b: markup on part of a title is noted, in both modes.
    "SMCL graph text (WP-30 P1.11b)":
        "dash: graph 'g1': {bf:}, {it:} or a font tag on part of a title",
}

#: The filter types that build a widget (dash.sthlp); a filter() group of
#: any other type is reported and builds none.
_WIDGET_TYPES = ("dropdown", "range", "slider", "multi")


def _widgets_wanted(spec):
    """How many filter widgets *spec*'s filter() builds: one per group whose
    type() is one of _WIDGET_TYPES, or that names no type."""
    groups = [g for g in re.split(r"\|\||;",
                                  spec["build_options"].get("filter") or "")
              if g.strip()]
    n = 0
    for g in groups:
        t = re.search(r"\btype\((\w+)\)", g)
        n += (t is None) or (t.group(1) in _WIDGET_TYPES)
    # Flipped (WP-31 H2f): the groups alone were the count until a row
    # with a filter widget ended in its Reset filters button.
    return n + 1 if n else n


class _Agree:
    """The comparisons; parametrised by the classes below."""

    def test_same_document_tree(self, name, spec):
        """Where every figure, card and widget sits, in one tree.

        A ``layout(bs)`` page has no Bokeh tree: its whole page -- title,
        subtitle, filter bar, tabs and grid -- is read from its markup, in
        page order (``_bs_markup_page``, WP-28 E14), and compared with the
        served document's tree flattened the same way (``_unwrap_columns``,
        ``ALLOWED``).  What the markup does below the grid's 992px
        breakpoint has no served counterpart and stays outside this
        comparison, as does the recorded ``filterposition(left)``
        difference -- a ``layout(bs)`` entry never sets it.
        """
        pair = _render_pair(name, spec)
        diffs = _diff(pair["std"]["tree"], pair["srv"]["tree"])
        assert not diffs, _explain(name, "document trees", diffs)

    def test_same_number_of_figures(self, name, spec):
        pair = _render_pair(name, spec)
        assert len(pair["std"]["figures"]) == len(pair["srv"]["figures"]), (
            f"{name}: standalone {len(pair['std']['figures'])} figures, "
            f"server {len(pair['srv']['figures'])}")

    def _each(self, name, spec, key):
        pair = _render_pair(name, spec)
        std, srv = pair["std"]["figures"], pair["srv"]["figures"]
        assert len(std) == len(srv), f"{name}: figure counts differ"
        for i, (a, b) in enumerate(zip(std, srv)):
            diffs = _diff(a[key], b[key])
            assert not diffs, _explain(name, f"figure {i} {key}", diffs)

    def test_same_glyphs(self, name, spec):
        """Every glyph: type, style, rows drawn, coordinates drawn.

        This used to assert four of the seven collected properties, and only
        on Scatter glyphs, so the file was green while the served app drew
        area fills at 0.4 where standalone draws 1.0, histogram bars with a
        white 1.5px outline that standalone does not draw, and faceted
        markers at a fixed size 6 whatever the scheme asked for.
        """
        self._each(name, spec, "glyphs")

    def test_same_annotations(self, name, spec):
        self._each(name, spec, "annotations")

    def test_same_tools(self, name, spec):
        self._each(name, spec, "tools")

    def test_same_axes(self, name, spec):
        self._each(name, spec, "axes")

    def test_same_chrome(self, name, spec):
        pair = _render_pair(name, spec)
        std, srv = pair["std"]["figures"], pair["srv"]["figures"]
        assert len(std) == len(srv), f"{name}: figure counts differ"
        for i, (a, b) in enumerate(zip(std, srv)):
            # toolbar_location included under layout(bs) as well: the served
            # GridBox is not a gridplot, so a figure keeps its own toolbar
            # there, as it does embedded on its own in the saved page.
            diffs = _diff(a["chrome"], b["chrome"])
            assert not diffs, _explain(name, f"figure {i} chrome", diffs)

    def test_same_kpi_cards(self, name, spec):
        pair = _render_pair(name, spec)
        # One card per KPI the spec holds, found in the saved document:
        # a _kpi_card that stopped matching made every entry compare []
        # with [].
        cards = sorted(k[0] for k in pair["std"]["kpis"])
        assert cards == sorted(k["name"] for k in spec.get("kpis", [])), (
            f"{name}: the saved document's KPI cards are {cards}")
        assert pair["std"]["kpis"] == pair["srv"]["kpis"], (
            f"{name}: KPI cards differ\n  standalone {pair['std']['kpis']}"
            f"\n  server     {pair['srv']['kpis']}")

    def test_same_widgets(self, name, spec):
        pair = _render_pair(name, spec)
        # One widget per filter() group that builds one, likewise.
        got = len(pair["std"]["widgets"])
        assert got == _widgets_wanted(spec), (
            f"{name}: the saved document has {got} filter widget(s), its "
            f"filter() builds {_widgets_wanted(spec)}")
        diffs = _diff(pair["std"]["widgets"], pair["srv"]["widgets"])
        assert not diffs, _explain(name, "filter widgets", diffs)

    def test_same_warnings(self, name, spec):
        """A report one mode makes and the other does not is a divergence
        too: GAPS.md D6 was exactly that."""
        pair = _render_pair(name, spec)
        assert pair["std"]["warnings"] == pair["srv"]["warnings"], (
            f"{name}: warnings differ\n  standalone {pair['std']['warnings']}"
            f"\n  server     {pair['srv']['warnings']}")
        # ...and an entry that exists for a report makes it (_MUST_WARN).
        want = _MUST_WARN.get(name)
        if want is not None:
            assert [w for w in pair["std"]["warnings"] if want in w], (
                f"{name}: neither mode reported {want!r}: "
                f"{pair['std']['warnings']}")

    def test_the_profile_is_not_empty(self, name, spec):
        """Guards the guard: comparing two empty lists proves nothing."""
        pair = _render_pair(name, spec)
        figs = pair["std"]["figures"]
        assert figs, f"{name}: no figures collected, so nothing was compared"
        # WP-35 plot:PT-4: a graph with no plot draws a figure with no
        # glyph, as twoway draws it; its axes and title are what compare.
        if not any(g.get("plots") for g in spec.get("graphs", [])):
            assert all(not f["glyphs"] for f in figs), name
            return
        for f in figs:
            assert f["glyphs"], f"{name}: a figure with no glyphs"
            for g in f["glyphs"]:
                assert g["rows"] is not None and g["coords"], (
                    f"{name}: a glyph with no drawn rows or coordinates")


@pytest.mark.parametrize("name,spec", CORPUS)
class TestTheServedBuildNamesTheSavedNotes:
    """WP-30 P1.26b (A83): ``dash build, server`` raises the notes the
    saved build raises -- the planners' at build, then those of one trial
    drawing of the app it wrote -- for every entry."""


@pytest.mark.parametrize("name", ["scatter"])
def test_an_entrys_comparisons_share_one_group(request, name):
    """Every comparison of an entry carries the entry's xdist group: the
    mark always, and on a ``--dist loadgroup`` worker the group in its node
    id as well, which is what xdist schedules by.  The mark alone was there
    all along and grouped nothing (WP-30 test performance A1,
    test_xdist_groups.py)."""
    mark = request.node.get_closest_marker("xdist_group")
    assert mark is not None and mark.kwargs == {"name": "parity:" + name}
    if (getattr(request.config, "workerinput", None) is not None
            and request.config.getvalue("loadgroup")):
        assert request.node.nodeid.endswith("@parity:" + name), (
            request.node.nodeid)


class TestRangeLayersInALinkGroup:
    """WP-28 E14: a served rspike or rconnected in a link group draws the
    group's shared source, as the saved page does, so a selection on the
    group reaches it too."""


    def test_rspike_and_rconnected_draw_the_groups_source_in_both_modes(
            self):
        """The saved page's half (the served app's is in
        test_mode_parity_served.py)."""
        entry = next(c for c in CORPUS
                     if c.id == "rspike and rconnected in a link group")
        saved = _render_saved(*entry.values)
        for fig in saved["figures"]:
            for g in fig["glyphs"]:
                if g["type"] in ("Segment", "Scatter"):
                    assert g["on_link_source"], ("std", g["type"])
                elif g["type"] == "Line":
                    assert not g["on_link_source"], ("std", g["type"])


class TestThePagesHeads:
    """WP-28 E14: both pages declare the same viewport meta."""

    def test_both_pages_declare_one_viewport(self):
        from csp_helpers import _file_context
        _, sp, dp = _write(_spec([_sc()]))
        r = dr.DashRenderer(sp, dp)
        page = r.render()
        assert page.count(dr._DASH_VIEWPORT_META) == 1
        assert page.index("Content-Security-Policy") < page.index(
            dr._DASH_VIEWPORT_META)
        served_page = dr._dash_served_template().render(_file_context())
        assert served_page.count(dr._DASH_VIEWPORT_META) == 1
        assert served_page.index("Content-Security-Policy") < (
            served_page.index(dr._DASH_VIEWPORT_META))


def test_every_must_warn_entry_is_in_the_corpus():
    """A renamed entry would leave its _MUST_WARN line checking nothing."""
    names = {p.values[0] for p in CORPUS + DATE_CORPUS}
    assert set(_MUST_WARN) <= names, sorted(set(_MUST_WARN) - names)


# ---------------------------------------------------------------------------
# After a widget moves: the served document against the saved one given the
# same rows as a qualifier
# ---------------------------------------------------------------------------


def _legends_of(fig_profile):
    """The Legend annotations of a figure profile: items' labels and
    visibility, location and orientation (WP-31 H6)."""
    return [x for x in fig_profile["annotations"] if x["kind"] == "Legend"]


def _without_served_cue(legends):
    """*legends* (``_legends_of``) less the stale suffix the served page
    gives a fit drawn from Stata's points after a move (WP-32).  The move
    oracle is the saved renderer over the kept rows, which never marks a
    layer -- the saved page's cue is its script's -- so the cue is compared
    where both pages' own code draws it: ``_allowed("the move oracle draws
    no stale cue")``, TestTheRuntimeNotesAgree."""
    suffix = dr._DASH_STALE_SUFFIX["fit"]
    out = []
    for leg in legends:
        items = [(lab[:-len(suffix)] if isinstance(lab, str)
                  and lab.endswith(suffix) else lab, kinds)
                 for lab, kinds in leg["items"]]
        if items != leg["items"]:
            _allowed("the move oracle draws no stale cue")
        out.append(dict(leg, items=items))
    return out



# WP-31 B4b: contour and contourline refit by the served app after a move
# (their fill and line sources); the saved page refits them within the cap
# (WP-31 B4c, test_contour_js.py).


#: The plot types twoway draws mlabel() on (test_marker_label_parity.py's
#: measured partition; not imported, since that file imports this one).
_LABELLING_TYPES = ("scatter", "connected", "bar", "dot", "dropline",
                    "rcapsym", "rconnected", "rscatter", "pcscatter",
                    "pccapsym", "pcarrow", "pcbarrow")


def _labels_a_layer(spec):
    """Does *spec* hold a layer that twoway draws marker labels on?"""
    return any(p.get("type") in _LABELLING_TYPES
               and (p.get("options") or {}).get("mlabel")
               for g in spec["graphs"] for p in g.get("plots") or [])



_MOVE_CORPUS_NAMES = frozenset(p.values[0] for p in MOVE_CORPUS)

#: The entries whose saved page's own filter script is run under node and
#: compared with the served app (WP-31 H6): every moved layer kind at the
#: slider move, three kinds at the dropdown and the range, by(), the
#: multi-select and the second axis -- one node run each.
_JS_ORACLE_CASES = frozenset(
    [f"{t}, slider to 4500" for t in _MOVED_LAYERS]
    + [f"{t}, {m[0]}" for t in ("scatter", "lfit", "histogram")
       for m in _MOVES[:2]]
    # WP-31 H6: a move that narrows a density's span (17-30 of 14-30).
    + ["kdensity, dropdown to Foreign"]
    + ["by(foreign) shared scale, price slider",
       "multi to 3 and 4 (WP-31 H2f)", "line yaxis(2), slider to 4500"]
    + [p.values[0] for p in _CVAR_MOVES]
    # WP-37 DG-5: rarea's outline sources rebuilt by the saved page.
    + ["DG-5: rarea cmissing(n) outline, dropdown move"]
    # WP-47 basic:PT-11: the saved page's dash_bar_span and keep_first.
    + ["bartype spanning after a move", "bartype obs after a move",
       "omitanymiss kdensity after a move", "back markers after a move"])
assert _JS_ORACLE_CASES <= _MOVE_CORPUS_NAMES, sorted(
    _JS_ORACLE_CASES - _MOVE_CORPUS_NAMES)

#: Differences the WP-31 H6 comparisons found (S60, 18oct2026), pinned so
#: each test fails the day its entry agrees (delete the name then), and
#: filed in BUGS.md "Found by the move-parity extension: axes of degenerate
#: or emptied layers after a move".  Never ALLOWED (R8): they are differences, not design.
#: Axes: after a move that leaves an lpoly/lpolyci layer one x value or a
#: layer no rows, the served app sets a Range1d around what is left where
#: the saved renderer given the kept rows draws an empty autorange.
# WP-32: every name agreed once an axis whose layers draw nothing took one
# empty form in the build, the served re-finish and the saved page's
# finish (no ticks, _DASH_EMPTY_SCALE written in place); emptied and
# kept empty, as BUGS.md's form for such a list asks.
_AXES_FOUND_AFTER_MOVE = frozenset()


@pytest.mark.parametrize("name,spec,action,oracle", MOVE_CORPUS)
class TestAFilterMoveAgrees:
    """The served document after one widget move is the saved document
    drawn from the rows the widget selected.

    The initial draw is compared by ``TestTheTwoModesAgree``; what a widget
    does afterwards is ``_allowed("aggregate layers recompute live")`` --
    the server refits, the saved page rescales in JS -- and this is where
    the refit is checked, since WP-09 left every served computed layer a
    row-index slice of its OLD curve after the first move.

    Each entry's served move and saved oracle are rendered once per process
    (``_once``) and shared by its four comparisons, which A1's xdist group
    keeps on one worker; each comparison rendered both, and the arrowhead
    one twice (WP-30 test performance A4).
    """

    #: (which, spec, move or oracle) -> (figures, cards), plain data.
    _RENDERED = {}

    @classmethod
    def _once(cls, render, spec, arg):
        """``render(spec, arg)`` -- ``_served_after_move`` or
        ``_saved_with_qualifier``, each ``(figures, cards)`` of plain data
        -- made once and handed out as copies, so no comparison sees
        another's changes."""
        key = (render.__name__, json.dumps(spec, sort_keys=True),
               json.dumps(arg))
        if key not in cls._RENDERED:
            cls._RENDERED[key] = render(spec, arg)
        return copy.deepcopy(cls._RENDERED[key])

    def _moved(self, spec, action, oracle):
        """``(served, saved)``: the document after the move, and the saved
        renderer given the move's rows as an ``if``."""
        return (self._once(_served_after_move, spec, action),
                self._once(_saved_with_qualifier, spec, oracle))


    def test_same_arrowheads_after_the_move(self, name, spec, action,
                                            oracle):
        """The saved page's half: the saved renderer given the move's rows
        draws one card per KPI, each a card (the arrowheads and the cards
        are compared with the served app's in test_mode_parity_served.py)."""
        _figs, std = self._once(_saved_with_qualifier, spec, oracle)
        # One card per KPI, each a card: [] == [] passed for a KPI both
        # modes stopped drawing.
        assert None not in std and sorted(c[0] for c in std) == sorted(
            k["name"] for k in spec.get("kpis", [])), (
            f"{name}: the saved cards are {std}")


#: WP-31 H6 (S60 D-60f): S51's brush(filter) after a dropdown move.  Two
#: linked scatters and an update(filter) card; the move keeps the five
#: foreign cars, then a box selection on g1 keeps the first three of them.
_BRUSH_MOVES = [
    ("brush(filter) on g1 after dropdown to Foreign",
     _spec(graphs=[("g1", [plot_for("scatter")]),
                   ("g2", [plot_for("scatter")])],
           build_options={"filter": "foreign, type(dropdown)",
                          "link": "_all", "brush": "filter"},
           kpis=[_kpi()]),
     ("Select", "Foreign"), [0, 1, 2]),
]


def _saved_js_brush(spec, move, picked):
    """The saved page after the move and then the selection, both run by
    the page's own scripts under node: the filter callback through
    ``js_runner.JsSession`` (which commits the sources it rewrites), then
    g1's brush callback through test_link_groups_brush's runner, which
    returns the brush views' indices and the cards.  Returns
    ``({figure name: [observation, ...]}, [card value, ...])``."""
    import js_runner
    import link_groups_brush_helpers as lb
    from bokeh.models import CDSView, IndexFilter
    r, _ = _standalone(spec)
    kind, want = move
    [(w, cb)] = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind]
    session = js_runner.JsSession(r.filter_callbacks)
    session.set(w, _move_widget_value(w, kind, want))
    session.run(cb)
    src = r.sources["g1"]
    out = lb._js_cb(lb._brush_callbacks(r)[id(src)], picked)
    rows = {}
    for name, fig in r.figures.items():
        for g in fig.renderers:
            if isinstance(getattr(g, "view", None), CDSView) and \
                    isinstance(g.view.filter, IndexFilter):
                ids = g.data_source.data[dr._ROW_ID_COLUMN]
                kept = out["flt"].get(g.view.filter.id)
                kept = range(len(ids)) if kept is None else kept
                rows[name] = sorted(int(ids[i]) for i in kept)
    return rows, [lb._card_value(t) for t in out["cards"]]


def _served_brush(spec, move, picked):
    """The served app after the same move and the same selection, made by
    its own Python callbacks; the same shape as ``_saved_js_brush``."""
    import link_groups_brush_helpers as lb
    from bokeh.models import CDSView, IndexFilter
    doc, _ = _served(spec)
    kind, want = move
    [w] = [w for w in _widgets_of(doc) if type(w).__name__ == kind]
    _fire(w, _move_widget_value(w, kind, want))
    # The served figures carry no name: they are paired with the graphs
    # by layout order, the registry's (as every parity comparison pairs
    # them).
    from bokeh.models import Plot
    plots = [m for m in _walk_models(doc) if isinstance(m, Plot)]
    names = [g["name"] for g in spec["graphs"]]
    assert len(plots) == len(names), (len(plots), names)
    by_name = dict(zip(names, plots))
    g1 = by_name["g1"]
    [src] = {id(g.data_source): g.data_source for g in g1.renderers
             if hasattr(g, "data_source")}.values()
    src.selected.indices = list(picked)
    rows = {}
    for nm, f in by_name.items():
        for g in f.renderers:
            if isinstance(getattr(g, "view", None), CDSView) and \
                    isinstance(g.view.filter, IndexFilter):
                ids = g.data_source.data["index"]
                kept = g.view.filter.indices
                kept = range(len(ids)) if kept is None else kept
                rows[nm] = sorted(int(ids[i]) for i in kept)
    cards = [lb._card_value(m.text) for m in _walk_models(doc)
             if isinstance(m, Div) and "kpi_val_k" in (m.text or "")]
    return rows, cards



@pytest.mark.parametrize("name,spec,move,picked", _BRUSH_MOVES,
                         ids=[b[0] for b in _BRUSH_MOVES])
class TestABrushAfterAMoveAgrees:
    def test_saved_js_agrees_with_served(self, name, spec, move, picked):
        """The saved page's half: the rows each figure draws and the
        card's value after a move and a brush, in the saved page's own
        scripts (WP-31 H6: no brush entry before).  The served app's are
        compared with them in test_mode_parity_served.py."""
        js_rows, js_cards = _saved_js_brush(spec, move, picked)
        foreign = sorted(int(i) for i in _DF.index[_DF["foreign"] == 1])
        want = foreign[:len(picked)]
        assert js_rows == {"g1": want, "g2": want}, js_rows
        mean = float(_DF["mpg"].iloc[want].mean())
        assert js_cards == pytest.approx([mean], abs=1e-3), js_cards



#: _DF's observation number (1-based) by weight, which no two share.
_OBS_OF_WEIGHT = {float(w): i + 1 for i, w in enumerate(_DF["weight"])}


def _observations(glyph):
    """The observations a glyph profile draws, read from its x (a range
    layer's x0), sorted."""
    coord = glyph["coords"].get("x") or glyph["coords"].get("x0")
    assert coord and coord[0] == "weight", glyph["coords"]
    return sorted(_OBS_OF_WEIGHT[float(w)] for w in coord[1])


def _own_spec(entry):
    _, filt, action, oracle = entry["move"]
    spec = _spec(entry["plots"], {"filter": filt}, entry["go"],
                 entry["graphs"], None, entry["if_expr"])
    return spec, action, oracle


@pytest.mark.parametrize("entry", _OWN_QUALIFIER_MOVES,
                         ids=[e["name"] for e in _OWN_QUALIFIER_MOVES])
class TestALayersOwnQualifierAfterAMove:
    """After a filter move each layer draws the observations Stata selects
    for it: its own if()/in() -- the in counted over the whole dataset --
    with the graph's qualifier, its by() group and the move's rows.  Both
    modes, held to Stata's answer (``_OWN_QUALIFIER_MOVES``); the parity
    entries are compared whole with the saved renderer in
    ``TestAFilterMoveAgrees`` as well."""

    def _check(self, figs, entry, mode):
        name = entry["name"]
        assert len(figs) == len(entry["truth"]), (
            f"{name}: {mode} drew {len(figs)} figure(s)")
        for fi, layers in entry["truth"].items():
            glyphs = figs[fi]["glyphs"]
            for gi, want in layers.items():
                got = _observations(glyphs[gi])
                assert got == want, (
                    f"{name}: {mode} figure {fi} glyph {gi} draws "
                    f"observations {got}; Stata selects {want}")
        if entry["fit"]:
            fi, gi, xs, ys = entry["fit"]
            c = figs[fi]["glyphs"][gi]["coords"]
            got = ((c["x"][1][0], c["x"][1][-1]), (c["y"][1][0], c["y"][1][-1]))
            assert got == (xs, ys), (
                f"{name}: {mode} fitted line ends at {got}; Stata's regress "
                f"on the rows gives {(xs, ys)}")


    def test_the_saved_page(self, entry):
        """The saved renderer given the move's rows as an ``if``: its own
        oracle for a move (TestAFilterMoveAgrees)."""
        spec, _, oracle = _own_spec(entry)
        std, _ = _saved_with_qualifier(spec, oracle)
        self._check(std, entry, "the saved page")
        if entry["labels"] is not None and entry["parity"]:
            (lab,) = [a for a in std[0]["annotations"]
                      if a["kind"] == "MarkerLabel"]
            assert lab["texts"] == entry["labels"], lab["texts"]


# ---------------------------------------------------------------------------
# TR-12.4: the corpus covers every plot type the CODE dispatches
# ---------------------------------------------------------------------------


def _every_case():
    return list(CORPUS) + list(DATE_CORPUS)


def _corpus_types():
    return {plot["type"] for p in _every_case() for g in p.values[1]["graphs"]
            for plot in g["plots"]}


class TestTheCorpusIsComplete:
    """A plot type cannot be added without a parity entry (AC-12.3).

    The canonical set is derived from the CODE -- ``_dash_plot_type_names``
    reads the dispatch tables and the literal-type constant both renderers
    branch on -- and cross-checked against the two other places a plot type
    is named: the Supported: list ``dash.ado`` prints, and the Mata table
    that expands abbreviations.  A name on one side and not another is
    reported as such.
    """

    def test_the_code_set_was_derived(self):
        names = dr._dash_plot_type_names()
        assert len(names) >= 38 and {"scatter", "pci", "function"} <= names

    def test_every_dispatched_type_has_a_bare_entry(self):
        ids = {p.id for p in CORPUS}
        missing = sorted(t for t in dr._dash_plot_type_names() if t not in ids)
        assert not missing, (
            f"plot types the code dispatches with no bare parity entry: "
            f"{missing}. Add `_case(<type>, [plot_for(<type>)])' to CORPUS.")

    def test_the_corpus_names_no_type_the_code_lacks(self):
        extra = sorted(_corpus_types() - dr._dash_plot_type_names())
        assert not extra, f"corpus entries for types the code cannot draw: {extra}"

    def test_dash_ado_promises_exactly_what_the_code_draws(self):
        code, ado = dr._dash_plot_type_names(), _ado_supported_types()
        assert code == ado, (
            f"only in dash_render.py: {sorted(code - ado)}; only in dash.ado "
            f"Supported: {sorted(ado - code)}")

    def test_the_mata_table_expands_exactly_those_names(self):
        code, mata = dr._dash_plot_type_names(), _mata_expanded_types()
        assert code == mata, (
            f"only in dash_render.py: {sorted(code - mata)}; only in "
            f"_dash_expand_plottype_str: {sorted(mata - code)}")

    def test_the_literal_types_are_the_ones_dispatched_by_name(self):
        """scatteri, pci, pcarrowi and function are branched on by name in
        both renderers; the constant is the one place they are listed."""
        assert dr._DASH_LITERAL_TYPES == {"scatteri", "pci", "pcarrowi",
                                          "function"}
        assert dr._DASH_LITERAL_TYPES <= dr._dash_plot_type_names()

    @pytest.mark.parametrize("feature,present", [
        ("by()", lambda s: any(g["graph_options"].get("by")
                               for g in s["graphs"])),
        ("link()", lambda s: bool(s["build_options"].get("link"))),
        ("filter(, type(dropdown))",
         lambda s: "dropdown" in s["build_options"].get("filter", "")),
        ("filter(, type(range))",
         lambda s: "range" in s["build_options"].get("filter", "")),
        ("filter(, type(slider))",
         lambda s: "slider" in s["build_options"].get("filter", "")),
        ("tabs()", lambda s: bool(s["build_options"].get("tabs"))),
        ("a KPI", lambda s: bool(s["kpis"])),
        ("a KPI with a qualifier",
         lambda s: any(k.get("if_expr") or k.get("in_expr")
                       for k in s["kpis"])),
        ("layout() placement",
         lambda s: ":" in s["build_options"].get("layout", "")),
        ("layout(bs)", lambda s: s["build_options"].get("layout") == "bs"),
        ("layout(bs: ...) spans",
         lambda s: s["build_options"].get("layout", "").startswith("bs:")),
        ("a graph-level qualifier",
         lambda s: any(g.get("if_expr") or g.get("in_expr")
                       for g in s["graphs"])),
        ("a per-plot qualifier",
         lambda s: any(p.get("if_expr") or p.get("in_expr")
                       for g in s["graphs"] for p in g["plots"])),
        ("mlabel()", lambda s: any("mlabel" in p.get("options", {})
                                   for g in s["graphs"] for p in g["plots"])),
        # WP-22 TR-22.3.
        ("mlabangle()", lambda s: any("mlabangle" in p.get("options", {})
                                      for g in s["graphs"]
                                      for p in g["plots"])),
        ("mlabformat()", lambda s: any("mlabformat" in p.get("options", {})
                                       for g in s["graphs"]
                                       for p in g["plots"])),
        ("clcolor() clpattern() clwidth()",
         lambda s: any({"clcolor", "clpattern", "clwidth"}
                       & set(p.get("options", {}))
                       for g in s["graphs"] for p in g["plots"])),
        ("hover()", lambda s: any(g["graph_options"].get("hover")
                                  for g in s["graphs"])),
        ("colorvar()", lambda s: any("colorvar" in p.get("options", {})
                                     for g in s["graphs"] for p in g["plots"])),
        ("a weight", lambda s: any("wexp" in p.get("options", {})
                                   for g in s["graphs"] for p in g["plots"])),
        ("a non-default scheme",
         lambda s: bool(s["build_options"].get("scheme"))),
        ("a %td variable", lambda s: bool(s["build_options"].get("formats"))),
        ("title and subtitle",
         lambda s: bool(s["build_options"].get("title"))),
        ("legend()", lambda s: any(g["graph_options"].get("legend")
                                   for g in s["graphs"])),
        ("a y-axis label angle",
         lambda s: any("angle(" in str(g["graph_options"].get("ylabel", ""))
                       for g in s["graphs"])),
        ("yaxis(2)", lambda s: any(p.get("options", {}).get("yaxis") == "2"
                                   for g in s["graphs"] for p in g["plots"])),
        ("level()", lambda s: s["build_options"].get("level") != "95"),
        ("an unnamed graph with no registry (the immediate path)",
         lambda s: ("registry" not in s["build_options"]
                    and any("name" not in g.get("graph_options", {})
                            for g in s["graphs"]))),
    ])
    def test_every_cross_cutting_feature_has_an_entry(self, feature, present):
        assert any(present(p.values[1]) for p in _every_case()), (
            f"no corpus entry exercises {feature}")


class TestAnAliasIsNotAPlotType:
    """``sc``, ``li`` and ``hist`` draw nothing, and say so, in both modes.

    The shared dispatch table carried the three as aliases of scatter, line
    and histogram, and the saved page's univariate set and the served app's
    two re-spellings accepted ``hist``.  dash.ado never writes one: it
    expands a spelling to the full name (``_dash_expand_plottype_str``) before it
    writes a spec -- test_parser.cscript and test_abbreviations.cscript
    certify the expansion -- so only a spec written by hand names one, and
    no test or document did.  Measured on the code before WP-26
    (24sep2026): both modes drew all three as the full type, without a
    word.  WP-26 removed them (TR-26.5): such a layer draws nothing and is
    named in the same words in both modes, and the rest of its graph is
    drawn.  Not corpus entries: TestTheCorpusIsComplete refuses a type the
    code does not draw, which is the point here.
    """


    def test_the_tables_hold_full_names_only(self):
        """The control, on the tables themselves: every key names the
        method it dispatches to, so no entry is another type's alias."""
        class _Probe:
            def __getattr__(self, attr):
                if attr.startswith("map_"):
                    return attr
                raise AttributeError(attr)

        std, rng = dr._dash_glyph_dispatch(_Probe())
        pc = dr._dash_pc_dispatch(_Probe())
        for table in (std, rng, pc):
            for key, method in table.items():
                assert method == "map_" + key, (key, method)
        assert not {"sc", "li", "hist"} & set(std)
        assert "hist" not in dr._DASH_UNIVARIATE_TYPES


    @pytest.mark.parametrize("alias,full", [
        ("sc", "scatter"), ("li", "line"), ("hist", "histogram")])
    def test_the_same_note_and_nothing_drawn(self, alias, full):
        """The saved page's half (the served app's is in
        test_mode_parity_served.py)."""
        name = "an alias: " + alias
        layer = dict(plot_for(full), type=alias)
        saved = _render_saved(name, _spec([plot_for("scatter"), layer]))
        note = "no glyph mapper for plot type %r" % (alias,)
        assert [w for w in saved["warnings"] if note in w], (
            f"std did not refuse `{alias}': {saved['warnings']}")
        # The scatter layer is drawn, and nothing else.
        (fig,) = saved["figures"]
        assert [g["type"] for g in fig["glyphs"]] == ["Scatter"], (
            "std", fig["glyphs"])


class TestTheAllowanceListIsExplicit:
    def test_every_allowance_states_a_reason(self):
        assert ALLOWED, "an empty allowance list hides nothing, but says nothing"
        for key, why in ALLOWED.items():
            assert len(why) > 40, f"{key}: allowances must say why"

    def test_every_allowance_is_consulted_by_name(self):
        """An allowance nothing reads is a comment, not a rule: each key
        must be looked up with ``_allowed()`` at the place it is honoured."""
        # the code that honours an allowance is this file's and its
        # helper module's (mode_parity_helpers.py), after _build_options
        with open(mode_parity_helpers.__file__, encoding="utf-8") as fh:
            src = fh.read()
        body = src[src.find("def _build_options"):]
        with open(__file__, encoding="utf-8") as fh:
            body += fh.read()
        for key in ALLOWED:
            assert f'_allowed("{key}")' in body, (
                f"ALLOWED[{key!r}] is never looked up by the code that "
                f"tolerates it")


class TestTheCopiedHelpersBringTheirCallees:
    """A function copied into the app whose callee stays behind is a NameError.

    `_shared_stat_lines' copies the renderer's own statistical helpers into
    the generated app with `inspect.getsource', which copies the TEXT and not
    what the text calls. It has now happened three times:

      * `_stata_if_to_pandas' gained `_mask_string_literals' and the served
        page raised on every qualifier;
      * `_resolve_seed' gained `_jitter_seed' and the served lpolyci band
        raised on every session;
      * before either, a copied body referenced `_LPOLY_ROT_C' (lpoly's
        old rule-of-thumb constant, replaced in WP-29 P0.7 by
        `_LPOLY_ROT_GRID' and `_LPOLY_ROT_CONSTANTS'), which is why
        `_supply_missing_constants' exists -- but that pass supplies
        CONSTANTS, not functions.

    Each time, the failure surfaced on the served page rather than here. This
    imports the generated app and asks Python to resolve every global the
    copied block refers to.
    """

    @staticmethod
    def _app_module():
        tag = next(_SEQ)
        spec = _spec([plot_for("scatter")])
        sp = os.path.join(_TMP, f"cs_{tag}.json")
        dp = os.path.join(_TMP, f"cd_{tag}.json")
        ap = os.path.join(_TMP, f"ca_{tag}.py")
        with open(sp, "w") as fh:
            json.dump(spec, fh)
        with open(dp, "w") as fh:
            json.dump(make_data_json(_DF), fh)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mod = load_app(ap, f"_callee_{tag}")
        return mod


# ---------------------------------------------------------------------------
# The "tabs()" corpus entry really builds two tabs
# ---------------------------------------------------------------------------

def _glyph_kinds(layout):
    """The glyph type names each figure in *layout* draws, figure by figure."""
    from bokeh.models import GlyphRenderer, Plot
    return [sorted({type(r.glyph).__name__ for r in f.renderers
                    if isinstance(r, GlyphRenderer)})
            for f in layout.select({"type": Plot})]


def _tab_contents(root):
    """``[(title, [glyph kinds of each figure in the tab])]`` for every Tabs
    model under *root*."""
    return [(p.title, _glyph_kinds(p.child))
            for t in root.select({"type": Tabs}) for p in t.tabs]


class TestTheTabsEntryBuildsTwoTabs:
    """The corpus entry named "tabs()" wrote its groups as "A: g1; B: g2".
    tabs() separates groups with "/" (dash.sthlp, _dash_parse_tabs), so that
    string is ONE group, titled "A", whose words are "g1;", "B:" and "g2" --
    and of those only g2 is a registered name.  Measured 23sep2026 at
    ed41e8a: _dash_parse_tabs returned [("A", ["g2"])], both modes built one
    tab holding g2 and left g1 outside, and the parity checks compared two
    one-tab dashboards.  These pin the entry to what its name says: two
    tabs, A holding g1 (a scatter) and B holding g2 (a line), in both
    modes."""

    _WANT = [("A", [["Scatter"]]), ("B", [["Line"]])]

    @staticmethod
    def _spec():
        case = next(p for p in CORPUS if p.values[0] == "tabs()")
        return case.values[1]

    def test_the_string_parses_to_two_tabs(self):
        tabs = self._spec()["build_options"]["tabs"]
        # Flipped (WP-31 D14): each tab carries its own layout(), None
        # when it has none.
        assert dr._dash_parse_tabs(tabs, ["g1", "g2"]) == [
            ("A", ["g1"], None), ("B", ["g2"], None)]

    def test_the_saved_page_builds_two_tabs(self):
        r, _warns = _standalone(self._spec())
        assert _tab_contents(r._last_layout_root) == self._WANT


# ---------------------------------------------------------------------------
# The "ylabel(, angle(vertical))" corpus entry draws vertical y labels
# ---------------------------------------------------------------------------

class TestTheYLabelAngleEntry:
    """The entry's own value, in both modes.  The parity checks compare the
    two modes with each other, so they pass when both drop the angle; this
    pins what the entry exists for.  angle(vertical) is Stata's anglestyle
    vertical, 90 degrees (anglestyle-vertical.style; the reader is
    test_twoway_option_parity.py's TestTheAnglestyleReader), which a Bokeh
    axis draws as a major_label_orientation of pi/2 -- the y labels read
    upwards, as twoway draws them.  The control: the bare scatter entry's
    y axis reads "horizontal" through the same profile, so the reader
    tells the two apart."""

    @staticmethod
    def _axes(entry):
        case = next(p for p in CORPUS if p.values[0] == entry)
        pair = _render_pair(*case.values)
        out = {}
        for side in ("std", "srv"):
            figs = pair[side]["figures"]
            assert len(figs) == 1, (entry, side, len(figs))
            out[side] = figs[0]["axes"]
        return out


    @staticmethod
    def _saved_axes(entry):
        """The saved half of ``_axes``."""
        case = next(p for p in CORPUS if p.values[0] == entry)
        figs = _render_saved(*case.values)["figures"]
        assert len(figs) == 1, (entry, "std", len(figs))
        return figs[0]["axes"]

    def test_both_modes_turn_the_y_labels_vertical(self):
        """The saved page's half (the served app's is in
        test_mode_parity_served.py)."""
        axes = self._saved_axes("ylabel(, angle(vertical))")
        assert [a["orientation"] for a in axes["y"]] == [
            _num(math.pi / 2)], ("std", axes["y"])
        # ylabel() turns the y axis alone.
        assert [a["orientation"] for a in axes["x"]] == [
            "horizontal"], ("std", axes["x"])


# ---------------------------------------------------------------------------
# hover(): honoured on every layer whose rows are observations, and reported
# on every layer whose rows are not
# ---------------------------------------------------------------------------

#: Layers whose points twoway computes from the observations -- a fitted or
#: smoothed curve, a density, a histogram's bins, a function's grid.  A
#: point of one is not an observation, so no variable of the dataset has a
#: value there to show.
_HOVER_COMPUTED = frozenset({
    "fpfit", "fpfitci", "function", "histogram", "kdensity", "lfit",
    "lfitci", "lowess", "lpoly", "lpolyci", "mband", "mspline", "qfit",
    "qfitci",
    # WP-31 B4b: contour and contourline, cut from a surface.
    "contour", "contourline",
})

#: Layers drawn from values typed in the command: no observation at all.
_HOVER_LITERAL = frozenset({"scatteri", "pci", "pcarrowi"})

_ALL_PLOT_TYPES = sorted(dr._dash_plot_type_names())

#: Every other layer draws one mark (or one pair of marks) per observation,
#: and hover() reaches its tooltip.
_HOVER_HONOURED = frozenset(_ALL_PLOT_TYPES) - _HOVER_COMPUTED - _HOVER_LITERAL



def _hover_notes(caught):
    return [w for w in caught if "hover()" in w]


def _tools_showing(fig, var):
    return [t for t in fig.tools if isinstance(t, HoverTool)
            and isinstance(t.tooltips, list)
            and any(f"@{{{var}}}" in field for _, field in t.tooltips)]


def _assert_rows_align(fig, var="rep"):
    """Every renderer the tooltip reads *var* for carries it, and each row's
    value is the value of the observation that row draws -- identified by
    its weight, which no two observations of _DF share."""
    tools = _tools_showing(fig, var)
    assert tools, "no tooltip shows %r: %s" % (
        var, [t.tooltips for t in fig.tools if isinstance(t, HoverTool)])
    checked = 0
    for t in tools:
        for r in t.renderers:
            data = r.data_source.data
            assert var in data, (type(r.glyph).__name__, sorted(data))
            assert "weight" in data, (type(r.glyph).__name__, sorted(data))
            for w, v in zip(data["weight"], data[var]):
                if w is None or (isinstance(w, float) and math.isnan(w)):
                    continue
                want = _DF.loc[_DF["weight"] == float(w), var]
                assert len(want) == 1, w
                assert float(v) == float(want.iloc[0]), (
                    type(r.glyph).__name__, w, v, want.iloc[0])
                checked += 1
    assert checked, "no row was checked"


def _glyph_fields(r):
    """The variables of _DF a renderer's glyph draws: a column it draws
    that is the variable, or a copy of one (a spike's y1 holds price)."""
    out = set()
    g, data = r.glyph, r.data_source.data
    for name in g.properties_with_values(include_defaults=True):
        f = _spec_of(getattr(g, name, None))
        if f[0] != "field" or f[1] not in data:
            continue
        if f[1] in _DF.columns:
            out.add(f[1])
            continue
        col = [_num(float(v)) for v in data[f[1]]]
        for var in _DF.columns:
            if var in data and col == [_num(float(v)) for v in data[var]]:
                out.add(var)
    return out


class TestTheLayerVariables:
    """``_dash_hover_layer_vars``: what one layer's tooltip names."""

    @pytest.mark.parametrize("plot,want", [
        ({"type": "scatter", "yvar": "price", "xvar": "weight"},
         ["weight", "price"]),
        ({"type": "rcap", "yvar1": "mpg", "yvar2": "price",
          "xvar": "weight"}, ["weight", "mpg", "price"]),
        ({"type": "pcarrow", "y1var": "mpg", "x1var": "weight",
          "y2var": "price", "x2var": "foreign"},
         ["weight", "mpg", "foreign", "price"]),
        ({"type": "scatter", "yvar": "mpg", "xvar": "mpg"}, ["mpg"]),
        ({"type": "scatteri", "values": [[1, 2]]}, []),
        ({"type": "scatter", "yvar": ["x"], "xvar": None}, []),
        (None, []),
    ])
    def test_its_own_variables(self, plot, want):
        assert dr._dash_hover_layer_vars(plot) == want

    def test_a_hostile_name_is_left_out_of_every_layers_tooltip(self):
        """Injection: a name that could close a tooltip placeholder is
        refused in a second layer as in the first."""
        from bokeh.plotting import figure
        bad = "p}<img src=x onerror=alert(1)>"
        fig = figure()
        src = ColumnDataSource({"weight": [1.0], "mpg": [2.0], bad: [3.0]})
        r1 = fig.scatter(x="weight", y="mpg", source=src)
        r2 = fig.scatter(x="weight", y=bad, source=src)
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            dr._dash_build_hover(
                fig, "weight", "mpg", "", [],
                layers=[({"type": "scatter", "xvar": "weight",
                          "yvar": "mpg"}, [r1]),
                        ({"type": "scatter", "xvar": "weight",
                          "yvar": bad}, [r2])])
        for t in fig.tools:
            if isinstance(t, HoverTool):
                assert all(bad not in f for _, f in t.tooltips), t.tooltips

    def test_many_layers_of_one_variable_share_one_tool(self):
        """Resource exhaustion: two hundred layers plotting the same
        variables are one HoverTool, not two hundred."""
        from bokeh.plotting import figure
        fig = figure()
        src = ColumnDataSource({"weight": [1.0], "mpg": [2.0]})
        plot = {"type": "scatter", "xvar": "weight", "yvar": "mpg"}
        layers = [(plot, [fig.scatter(x="weight", y="mpg", source=src)])
                  for _ in range(200)]
        dr._dash_build_hover(fig, "weight", "mpg", "", [], layers=layers)
        tools = [t for t in fig.tools if isinstance(t, HoverTool)]
        assert len(tools) == 1 and len(tools[0].renderers) == 200


def _assert_each_layer_names_its_own(fig, mode, extra=()):
    """The tooltip of every renderer drawing mpg names weight and mpg and
    not price; of every one drawing price, weight and price and not mpg;
    each with *extra*."""
    tools = [t for t in fig.tools if isinstance(t, HoverTool)]
    seen = {"mpg": 0, "price": 0}
    for r in fig.renderers:
        # Flipped (WP-34 PIC-1): the outline is the area's whole polygon,
        # one ring rebuilt from the fill's source (A-6); like a ci band's
        # outline it answers for nothing, the fill does.
        if "dash_area_outline" in (getattr(r, "tags", None) or []):
            continue
        drawn = _glyph_fields(r) & {"mpg", "price"}
        if len(drawn) != 1:
            continue
        [own] = drawn
        other = ({"mpg", "price"} - {own}).pop()
        mine = [t for t in tools if r in list(t.renderers or [])]
        assert len(mine) == 1, (mode, type(r.glyph).__name__, own,
                                [t.tooltips for t in mine])
        fields = " ".join(f for _, f in mine[0].tooltips)
        for v in ["weight", own, *extra]:
            assert f"@{{{v}}}" in fields, (mode, own, mine[0].tooltips)
        assert f"@{{{other}}}" not in fields, (mode, own, mine[0].tooltips)
        seen[own] += 1
    assert seen["mpg"] and seen["price"], (mode, seen)


class TestHoverReachesEveryLayerOrIsReported:
    """BUGS.md "hover() is dropped by the mappers that rebuild their source
    from the plotted variables alone".  Measured 24sep2026 with hover(rep),
    a variable no layer plots: 30 of the 40 plot types left it out of the
    tooltip in both modes and said nothing -- the entry's own count of 26
    was taken with hover(foreign), which the pc family draws as a
    coordinate.  Every type now either shows it, row by row, or says why
    it cannot: a computed layer's points are not observations."""

    def test_the_forty_types_are_partitioned(self):
        # 40 -> 42 and 23 -> 25: WP-31 B1 rpcap and rpspike drawn, one
        # mark per observation.
        # 42 -> 44: WP-31 B4b contour and contourline drawn, computed.
        assert len(_ALL_PLOT_TYPES) == 44, _ALL_PLOT_TYPES
        assert _HOVER_COMPUTED | _HOVER_LITERAL <= set(_ALL_PLOT_TYPES)
        assert len(_HOVER_HONOURED) == 25, sorted(_HOVER_HONOURED)

    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("ptype", _ALL_PLOT_TYPES)
    def test_honoured_or_reported(self, mode, ptype):
        spec = _spec([plot_for(ptype)], None, {"hover": "rep"})
        figs, caught = _figures_in(mode, spec)
        notes = _hover_notes(caught)
        if ptype in _HOVER_HONOURED:
            _assert_rows_align(figs[0])
            assert not notes, notes
        else:
            assert not _tools_showing(figs[0], "rep")
            why = ("typed in the command" if ptype in _HOVER_LITERAL
                   else "computed from the observations")
            assert notes == [
                f"dash: hover() does not reach plot 1 ({ptype}) of graph "
                f"'g1': its points are {why}, not observations, so its "
                f"tooltip shows only what it draws."], notes


    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_a_mixed_graph_shows_it_on_the_points_and_names_the_fit(self,
                                                                    mode):
        spec = _spec([plot_for("scatter"), plot_for("lfit")], None,
                     {"hover": "rep"})
        figs, caught = _figures_in(mode, spec)
        _assert_rows_align(figs[0])
        assert _hover_notes(caught) == [
            "dash: hover() does not reach plot 2 (lfit) of graph 'g1': its "
            "points are computed from the observations, not observations, "
            "so its tooltip shows only what it draws."]


    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("hover", ["", "rep"])
    def test_each_layers_tooltip_names_its_own_variables(self, mode, hover):
        """``scatter mpg weight || scatter price weight``: the second
        layer's tooltip names weight and price, and the first's weight and
        mpg -- each plus hover()'s variables.  The saved renderer built one
        tooltip from the FIRST layer's variables and pointed it at both, so
        a point of price showed its mpg (BUGS.md, 24sep2026)."""
        spec = _spec([_sc(), plot_for("scatter", yvar="price",
                                      xvar="weight")],
                     None, {"hover": hover} if hover else None)
        figs, _ = _figures_in(mode, spec)
        _assert_each_layer_names_its_own(figs[0], mode,
                                         extra=[hover] if hover else [])

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_by_panels_report_it_once(self, mode):
        spec = _spec([plot_for("lfit")], None,
                     {"hover": "rep", "by": "foreign"})
        figs, caught = _figures_in(mode, spec)
        assert len(figs) >= 2
        assert len(_hover_notes(caught)) == 1, _hover_notes(caught)

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_no_hover_no_note(self, mode):
        _figs, caught = _figures_in(mode, _spec([plot_for("lfit")]))
        assert not _hover_notes(caught)

    # ---- adversarial ----------------------------------------------------

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_a_huge_hover_list_is_one_note(self, mode):
        """Resource exhaustion: thousands of names are one note per layer,
        and none of them is echoed.  Since WP-29 P0.10 the names the data
        does not hold get their own note, one per graph, naming three and
        counting the rest."""
        names = " ".join(["rep"] + [f"v{i}" for i in range(5000)])
        spec = _spec([plot_for("line"), plot_for("lfit")], None,
                     {"hover": names})
        figs, caught = _figures_in(mode, spec)
        notes = _hover_notes(caught)
        unreached = [n for n in notes if "does not reach" in n]
        missing = [n for n in notes if "not in the data" in n]
        assert len(unreached) == 1, notes
        assert missing == [
            "dash: hover() of graph 'g1' names variable(s) not in the data "
            "-- 'v0', 'v1', 'v2' and 4,997 more; the tooltip leaves them "
            "out."], missing
        assert len(notes) == 2, notes
        assert all("v4999" not in n for n in notes), notes
        _assert_rows_align(figs[0])

    # ---- WP-29 P0.10: a hover() name the data does not hold -------------

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_a_hover_variable_not_in_the_data_is_named(self, mode):
        spec = _spec([_sc()], None, {"hover": "rep nosuch"})
        figs, caught = _figures_in(mode, spec)
        assert [n for n in caught if "not in the data" in n] == [
            "dash: hover() of graph 'g1' names variable(s) not in the data "
            "-- 'nosuch'; the tooltip leaves them out."]
        assert _tools_showing(figs[0], "rep")
        _assert_rows_align(figs[0])

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_missing_hover_names_are_one_bounded_note(self, mode):
        names = " ".join(["rep"] + [f"v{i}" for i in range(5000)])
        spec = _spec([_sc()], None, {"hover": names})
        _figs, caught = _figures_in(mode, spec)
        missing = [n for n in caught if "not in the data" in n]
        assert missing == [
            "dash: hover() of graph 'g1' names variable(s) not in the data "
            "-- 'v0', 'v1', 'v2' and 4,997 more; the tooltip leaves them "
            "out."], missing
        assert "'v4999'" not in missing[0]
        assert len(missing[0]) <= 400

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_a_hostile_absent_hover_name_is_shown_bounded(self, mode):
        bad = "x" * 50000 + chr(27) + "<script>" + "y" * 50000
        spec = _spec([_sc()], None, {"hover": bad})
        figs, caught = _figures_in(mode, spec)
        missing = [n for n in caught if "not in the data" in n]
        assert len(missing) == 1, [n[:200] for n in missing]
        note = missing[0]
        assert "\n" not in note and chr(27) not in note
        assert len(note) <= 400
        m = re.search(r" -- ('.*?'); the tooltip", note)
        assert m is not None and len(m.group(1)) <= 82, note
        for f in figs:
            for t in f.tools:
                if isinstance(t, HoverTool) and isinstance(t.tooltips, list):
                    assert all("<script>" not in fld and "{safe}" not in fld
                               for _lab, fld in t.tooltips), t.tooltips

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_by_panels_name_a_missing_variable_once(self, mode):
        spec = _spec([_sc()], None, {"hover": "rep nosuch", "by": "foreign"})
        figs, caught = _figures_in(mode, spec)
        assert len(figs) >= 2
        assert len([n for n in caught if "not in the data" in n]) == 1, \
            caught

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_a_hostile_graph_name_is_quoted_not_obeyed(self, mode):
        """Injection: the graph's name reaches the note through repr(), one
        line, whatever it holds."""
        evil = "g1\n<script>alert(1)</script>'"
        spec = _spec(graphs=[(evil, [plot_for("kdensity")],
                              {"hover": "rep"})])
        _figs, caught = _figures_in(mode, spec)
        notes = _hover_notes(caught)
        assert len(notes) == 1 and "\n" not in notes[0], notes
        assert repr(evil) in notes[0], notes

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_a_markup_column_never_becomes_a_field(self, mode):
        """Injection: a hover() name that is not a plain name stays out of
        every tooltip on a carried source, as on a scatter's."""
        bad = "rep}<img src=x onerror=alert(1)>"
        df = _DF.assign(**{bad: _DF["rep"]})
        spec = _spec([plot_for("area")], None, {"hover": bad})
        tag = next(_SEQ)
        sp = os.path.join(_TMP, f"spec_mk_{tag}.json")
        dp = os.path.join(_TMP, f"data_mk_{tag}.json")
        with open(sp, "w") as fh:
            json.dump(spec, fh)
        with open(dp, "w") as fh:
            json.dump(make_data_json(df, _VALUE_LABELS, _LABEL_NAMES), fh)
        # the helpers read their own module's _write (ARCH-6)
        with mock.patch.object(sys.modules[__name__], "_write",
                               lambda _s: (tag, sp, dp)), \
                mock.patch.object(mode_parity_helpers, "_write",
                                  lambda _s: (tag, sp, dp)):
            figs, _caught = _figures_in(mode, spec)
        for t in figs[0].tools:
            if isinstance(t, HoverTool) and isinstance(t.tooltips, list):
                assert all("<img" not in f and "<img" not in lab
                           for lab, f in t.tooltips), t.tooltips


    @pytest.mark.parametrize("second", ["scatter", "bar", "spike", "line",
                                        "area", "dot"])
    def test_a_second_layer_of_other_variables_has_the_same_tooltip(
            self, second):
        """The saved page draws every layer from one source holding every
        variable; a served layer source held its own.  A second layer of
        price on weight beside a scatter of mpg was in the tooltip saved
        and out of it served (measured 24sep2026 on scatter and bar), and
        carrying hover()'s columns through line and area widened that.
        The saved page's half: its rows align and each layer names its
        own variables (the served tooltip is compared with the saved one
        in test_mode_parity_served.py)."""
        spec = _spec([_sc(), plot_for(second, yvar="price", xvar="weight")],
                     None, {"hover": "rep"})
        figs, _ = _figures_in("saved", spec)
        _assert_rows_align(figs[0])
        _assert_each_layer_names_its_own(figs[0], "saved")


# ---------------------------------------------------------------------------
# A linked by() graph's line and connected layers on a saved build
# ---------------------------------------------------------------------------

def _view_rows(r):
    """The row positions a renderer draws: its source's rows, through its
    view's filters when it has any."""
    n = max((len(v) for v in r.data_source.data.values()), default=0)
    keep = list(range(n))
    view = getattr(r, "view", None)
    for f in (getattr(view, "filters", None) or []) if view else []:
        booleans = getattr(f, "booleans", None)
        indices = getattr(f, "indices", None)
        if booleans is not None:
            keep = [i for i in keep if i < len(booleans) and booleans[i]]
        elif indices is not None:
            s = set(indices)
            keep = [i for i in keep if i in s]
    flt = getattr(view, "filter", None) if view else None
    for f in ([flt] if flt is not None else []):
        booleans = getattr(f, "booleans", None)
        indices = getattr(f, "indices", None)
        if booleans is not None:
            keep = [i for i in keep if i < len(booleans) and booleans[i]]
        elif indices is not None:
            s = set(indices)
            keep = [i for i in keep if i in s]
    return keep


class TestALinkedByGraphsLinesOnASavedBuild:
    """BUGS.md "A linked by() graph with a line or connected layer logs
    Bokeh's E-1024 error on every saved build" (measured 24sep2026 with
    Bokeh 3.9.0): each panel's Line got a CDSView with a BooleanFilter,
    which Bokeh refuses on a connected glyph.  The pin: no E-1024, and
    each panel's line holds its own panel's observations, in the data's
    order within its group, as twoway joins each by() panel (WP-29 P0.1;
    this pinned x order until then, which was wrong)."""

    _SPEC = staticmethod(lambda: _spec(
        build_options={"link": "g1 g2"},
        graphs=[("g1", [plot_for("line"), plot_for("connected")],
                 {"by": "foreign"}),
                ("g2", [_sc()])]))

    def test_no_e1024(self):
        """A handler on Bokeh's own validation logger: pytest's caplog did
        not see these records here (checked 24sep2026), and a guard that
        cannot see the error passes with it."""
        import logging
        seen = []

        class _Keep(logging.Handler):
            def emit(self, record):
                seen.append(record.getMessage())

        lg = logging.getLogger("bokeh.core.validation.check")
        h = _Keep(level=logging.WARNING)
        lg.addHandler(h)
        try:
            _standalone_page(self._SPEC())
        finally:
            lg.removeHandler(h)
        bad = [m for m in seen if "E-1024" in m
               or "CDSVIEW_FILTERS_WITH_CONNECTED" in m]
        assert not bad, bad

    def test_the_guard_sees_e1024(self):
        """The control: the same handler does see an E-1024 Bokeh logs."""
        import logging
        from bokeh.embed import file_html
        from bokeh.models import BooleanFilter, CDSView, ColumnDataSource
        from bokeh.plotting import figure as _fig
        from bokeh.resources import INLINE
        f = _fig()
        f.line("x", "y", source=ColumnDataSource({"x": [1, 2], "y": [1, 2]}),
               view=CDSView(filter=BooleanFilter([True, False])))
        seen = []

        class _Keep(logging.Handler):
            def emit(self, record):
                seen.append(record.getMessage())

        lg = logging.getLogger("bokeh.core.validation.check")
        h = _Keep(level=logging.WARNING)
        lg.addHandler(h)
        try:
            file_html(f, INLINE)
        finally:
            lg.removeHandler(h)
        assert any("E-1024" in m for m in seen), seen

    def test_each_panels_line_holds_its_own_rows(self):
        r, _caught = _standalone(self._SPEC())
        from bokeh.plotting import figure as _fig
        root = getattr(r, "_last_layout_root", None)
        figs = list(root.select({"type": _fig})) if root is not None else []
        panels = []
        for f in figs:
            lines = [x for x in f.renderers if type(x.glyph).__name__ == "Line"]
            if not lines:
                continue
            groups = set()
            for ln in lines:
                data = ln.data_source.data
                xs = [float(data["weight"][i]) for i in _view_rows(ln)]
                groups |= {float(_DF.loc[_DF["weight"] == x, "foreign"]
                                 .iloc[0]) for x in xs}
                # Flipped (WP-29 P0.1): _DF's weights of the panel's group
                # in the data's order, where this held xs == sorted(xs).
                grp = float(_DF.loc[_DF["weight"] == xs[0], "foreign"].iloc[0])
                assert xs == [float(w) for w in
                              _DF.loc[_DF["foreign"] == grp, "weight"]], (
                    "not joined in the data's order", xs)
                assert len(xs) == 5, xs
            assert len(groups) == 1, groups
            panels.append(groups.pop())
        assert sorted(panels) == [0.0, 1.0], panels


# ---------------------------------------------------------------------------
# WP-29 P0.2: a by() graph's panels share range objects the same way in
# both modes.
# ---------------------------------------------------------------------------
_BY_CASES = [c for c in CORPUS
             if any(str((g.get("graph_options") or {}).get("by") or "").strip()
                    for g in c.values[1]["graphs"])]


def _partition(figs, attr):
    """Which panels share a range object, as sorted groups of titles."""
    groups = {}
    for f in sorted(figs, key=lambda f: str(f.title.text if f.title else "")):
        groups.setdefault(id(getattr(f, attr)), []).append(
            str(f.title.text if f.title else ""))
    return sorted(groups.values())


class TestTheGlyphProfile:

    def test_it_records_muted(self):
        from bokeh.plotting import figure
        fig = figure()
        a = fig.line([1, 2], [1, 2])
        fig.line([1, 2], [2, 1])
        a.muted = True
        prof = _glyph_profile(fig)
        assert [e["muted"] for e in prof] == [True, False]


class TestTheStaleStatusSkip:
    """D12-1: only the saved page's status Div tagged dash_stale_status is
    skipped, through the existing allowance."""

    def test_the_error_line_has_its_own_exemption(self):
        """WP-31 H1: the saved page's hidden error line is skipped as
        saved-only status chrome, not under the recompute allowance."""
        err = Div(text="", tags=["dash_error_status"])
        assert not _is_stale_status(err)
        assert _is_saved_status_chrome(err)
        assert not _is_saved_status_chrome(Div(text="", tags=["other"]))
        assert _layout_tree([err], []) == []

    def test_only_a_div_tagged_dash_stale_status_is_skipped(self):
        keep = Div(text="x", tags=["other"])
        skip = Div(text="", tags=["dash_stale_status"])
        figs = []
        assert _layout_tree([keep, skip], figs) == [("Div", ("text", "x"))]
        assert _is_stale_status(skip) and not _is_stale_status(keep)


    def test_a_saved_page_with_a_fit_and_a_filter_compares_equal_to_its_served_twin(
            self):
        """The saved page's half: the page carries the status Div the
        skip is for (its tree is compared with the served one in
        test_mode_parity_served.py)."""
        from server_layer_defects_helpers import plot_for
        # fpfit recast(line): a fit the saved page still marks (lfit is
        # refitted since WP-31 F1a and fpfit since F1g, and their pages have
        # no status Div; a recast fit is not refitted, GAPS3 C16).
        spec = _spec([_sc(), plot_for("fpfit", {"recast": "line"})],
                     {"filter": "foreign, type(dropdown)"})
        r, _ = _standalone(spec)
        assert any(_is_stale_status(m)
                   for m in r._last_layout_root.references())


# ---------------------------------------------------------------------------
# WP-30 P1.23a (section 35): the transform per coordinate property
# ---------------------------------------------------------------------------

def _p123a_units(figs):
    """``(model type, property, date-units kind)`` of every coordinate
    property of every glyph variant, LabelSet and Arrow of *figs*, in
    renderer order: ``_spec_of`` drops a spec's transform, and both modes
    keep epoch ms in the source, so no profile sees a missing one."""
    from bokeh.models import Arrow, Glyph, LabelSet
    out = []
    for f in figs:
        for r in f.renderers:
            for attr in ("glyph", "selection_glyph", "nonselection_glyph",
                         "hover_glyph", "muted_glyph"):
                g = getattr(r, attr, None)
                if not isinstance(g, Glyph):
                    continue
                for p in dr._DASH_X_COORDS + dr._DASH_Y_COORDS:
                    if p in g.properties():
                        out.append((type(g).__name__, attr + "." + p,
                                    dr._dash_spec_units(getattr(g, p))))
        for a in f.center:
            props = (("x", "y") if isinstance(a, LabelSet) else
                     ("x_start", "x_end", "y_start", "y_end")
                     if isinstance(a, Arrow) else ())
            for p in props:
                out.append((type(a).__name__, p,
                            dr._dash_spec_units(getattr(a, p))))
    return out


def _p123a_figs(models):
    from bokeh.plotting import figure as _Fig
    seen, out = set(), []
    for root in models:
        for m in root.references():
            if isinstance(m, _Fig) and id(m) not in seen:
                seen.add(id(m))
                out.append(m)
    return sorted(out, key=lambda f: str(getattr(f.title, "text", "")))


@pytest.mark.parametrize(
    "name", [n for n, _p, _g in _P123A_SPECS + _P123A_MOVE_SPECS
             if "a date beside a number" in n])
class TestTheTwoModesAgreeOnDateUnits:

    def test_the_same_properties_carry_the_same_units(self, name):
        """The saved page's half: a date beside a number carries the date
        units on the saved page (every property's units are compared with
        the served app's, over every entry, in
        test_mode_parity_served.py)."""
        specs = {n: (p, g, False) for n, p, g in _P123A_SPECS}
        specs.update({n: (p, g, True) for n, p, g in _P123A_MOVE_SPECS})
        plots, go, move = specs[name]
        _, filt, _action, oracle = _MOVES[1]
        bo = dict(_P123A_W, filter=filt) if move else dict(_P123A_W)
        spec = _spec(plots, bo, go)
        if move:
            q = json.loads(json.dumps(spec))
            q["build_options"]["filter"] = ""
            for g in q["graphs"]:
                g["if_expr"] = oracle
            r, _ = _standalone(q)
        else:
            r, _ = _standalone(spec)
        std = _p123a_units(_p123a_figs([r._last_layout_root]))
        assert any(k == "td" for _t, _p, k in std), std


# ---------------------------------------------------------------------------
# WP-31 H2f: a dropdown set to "(missing)", over a frame of this test's own
# whose rep is missing in two rows (_DF has no missing value).
# ---------------------------------------------------------------------------

_MISSING_DF = _DF.assign(rep=[3.0, 4.0, None, 5.0, 4.0, None, 5.0, 4.0, 3.0,
                              4.0])


# ---------------------------------------------------------------------------
# WP-32 (GAPS3 H6, BUGS.md "Parity guard: the surfaces it does not
# compare"): a sequence of moves, compared after each one.
# ---------------------------------------------------------------------------

def _multi(name, plots, filt, steps, kpis=None):
    """A sequence entry: ``steps`` is ``[(move, if), ...]``, each move made
    on the page the previous one left."""
    spec = _spec(plots, {"filter": filt}, kpis=kpis)
    return pytest.param(name, spec, [s[0] for s in steps],
                        [s[1] for s in steps], id=name)


#: Two or more successive moves: one widget moved back and forth, a slider
#: narrowed then widened to every row, two widgets of one filter() moved in
#: turn (the second keeps the first's value), and a range then a narrower
#: range.  The ``if`` of each step is the rows every widget leaves then.
_MULTI_MOVES = [
    _multi("scatter and lfit, dropdown to Foreign then Domestic",
           [_sc(), plot_for("lfit")], "foreign, type(dropdown)",
           [(("Select", "Foreign"), "foreign == 1"),
            (("Select", "Domestic"), "foreign == 0")], kpis=[_kpi()]),
    _multi("histogram, slider to 4500 then 5000 then 3799",
           [plot_for("histogram")], "price, type(slider)",
           [(("Slider", 4500.0), "price >= 4500"),
            (("Slider", 5000.0), "price >= 5000"),
            (("Slider", 3799.0), "price >= 3799")]),
    _multi("scatter and lfit, dropdown then slider then dropdown",
           [_sc(), plot_for("lfit")],
           "foreign, type(dropdown) || price, type(slider)",
           [(("Select", "Foreign"), "foreign == 1"),
            (("Slider", 4500.0), "foreign == 1 & price >= 4500"),
            (("Select", "Domestic"), "foreign == 0 & price >= 4500")],
           kpis=[_kpi()]),
    _multi("kdensity, range to 4500-11385 then 3799-5000",
           [plot_for("kdensity")], "price, type(range)",
           [(("RangeSlider", (4500.0, 11385.0)),
             "price >= 4500 & price <= 11385"),
            (("RangeSlider", (3799.0, 5000.0)),
             "price >= 3799 & price <= 5000")]),
]


def _served_after_moves(spec, moves):
    """``[(figures, cards), ...]``: the served document after each move of
    *moves*, made one after another on ONE document by the app's own
    callbacks (``_served_after_move`` makes one move on a fresh one)."""
    doc, _ = _served(spec)
    out = []
    for kind, want in moves:
        widgets = [w for w in _widgets_of(doc) if type(w).__name__ == kind]
        assert widgets, f"no {kind} widget in the served document"
        _fire(widgets[0], _move_widget_value(widgets[0], kind, want))
        figs = []
        _layout_tree(doc.roots[0], figs)
        cards = [_kpi_card(m.text) for m in _walk_models(doc)
                 if isinstance(m, Div) and _kpi_card(m.text or "")]
        out.append((figs, cards))
    return out


def _saved_js_after_moves(spec, moves):
    """``[glyph profiles, ...]``: the saved page after each move of *moves*,
    each made by the page's own filter script under node in ONE
    ``js_runner.JsSession``, so a move starts from the sources and widget
    values the previous one left (``_saved_js_after_move`` makes one)."""
    import js_runner
    r, _ = _standalone(spec)
    session = js_runner.JsSession(r.filter_callbacks)
    out = []
    for kind, want in moves:
        pairs = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind]
        assert pairs, f"no {kind} widget on the saved page"
        w, cb = pairs[0]
        value = _move_widget_value(w, kind, want)
        session.set(w, list(value) if kind == "RangeSlider" else value)
        session.run(cb)
        figs = []
        _layout_tree(r._last_layout_root, figs)
        out.append([f["glyphs"] for f in figs])
    return out


# ---------------------------------------------------------------------------
# WP-32 (GAPS3 H6): the notes a page shows at run time, after a move.
# ---------------------------------------------------------------------------

def _shown_notes(models):
    """Every text the page SHOWS beside its data, as sorted plain data: a
    visible Title (a figure's title, the stale cue's caption), a visible
    Label, a visible Div that is no KPI card (a header, a status line) and
    a visible legend item's label.  KPI cards are compared by the move
    entries (TestAFilterMoveAgrees), hidden models show nothing."""
    out = []
    models = list(models)
    # A legend item the page shows is one a legend on a plot holds (WP-32):
    # the saved page's colour relevel keeps every level's item, and by()'s
    # panels their detached keys, in its callback's plan, where a model
    # walk reaches them.
    placed = {id(a) for p in models if hasattr(p, "renderers")
              and hasattr(p, "above")
              for sd in ("center", "left", "right", "above", "below")
              for a in (getattr(p, sd, None) or [])}
    held = {id(it) for lg in models if type(lg).__name__ == "Legend"
            and id(lg) in placed for it in (lg.items or [])}
    for m in models:
        if isinstance(m, Title) and m.text and m.visible:
            out.append(("Title", m.text))
        elif (type(m).__name__ == "Label" and isinstance(m.text, str)
              and m.text and m.visible):
            out.append(("Label", m.text))
        elif (isinstance(m, Div) and m.text and m.visible
              and not _kpi_card(m)):
            out.append(("Div", m.text))
        elif type(m).__name__ == "LegendItem" and m.visible \
                and id(m) in held:
            out.append(("Legend", str(_label_of(m))))
    return sorted(out, key=repr)


def _served_notes_after_move(spec, move):
    """``(notes, warnings)``: what the served page shows after *move*, and
    what the app's own callbacks report while making it."""
    doc, _ = _served(spec)
    kind, want = move
    widgets = [w for w in _widgets_of(doc) if type(w).__name__ == kind]
    assert widgets, f"no {kind} widget in the served document"
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _fire(widgets[0], _move_widget_value(widgets[0], kind, want))
    return (_shown_notes(list(doc.models)),
            sorted(str(w.message) for w in caught))


def _saved_notes_after_move(spec, move):
    """What the saved page shows after *move*, made by its own filter
    script under node (``js_runner.JsSession`` writes each Div's text and
    each Title's, Label's and Div's visibility back)."""
    import js_runner
    r, _ = _standalone(spec)
    kind, want = move
    pairs = [(w, cb) for w, cb in zip(r.filter_widgets, r.filter_callbacks)
             if type(w).__name__ == kind]
    assert pairs, f"no {kind} widget on the saved page"
    w, cb = pairs[0]
    value = _move_widget_value(w, kind, want)
    session = js_runner.JsSession(r.filter_callbacks)
    session.set(w, list(value) if kind == "RangeSlider" else value)
    session.run(cb)
    return _shown_notes(r._last_layout_root.references())


def _without_stale_cue(notes):
    """*notes* less the saved page's stale cue: its caption, its status
    line and each legend key's suffix (WP-29 P0.17)."""
    out = []
    for kind, text in notes:
        if kind == "Title" and text == dr._DASH_STALE_CUE_TEXT:
            continue
        if kind == "Div" and text == dr._DASH_STALE_STATUS_HTML:
            continue
        if kind == "Legend":
            for suffix in dr._DASH_STALE_SUFFIX.values():
                if text.endswith(suffix):
                    text = text[:-len(suffix)]
        out.append((kind, text))
    return sorted(out, key=repr)


#: The move entries whose notes are compared: every _JS_ORACLE_CASES entry
#: (one per moved layer kind) and the entries where the saved page shows
#: its stale cue after the move, plus two of this section's own.
_NOTE_CASES = _JS_ORACLE_CASES | {
    "lpoly, dropdown to Foreign", "lpoly emptied, slider to 10000",
    "lfit recast scatter, dropdown (WP-30 P1.8b)",
    "lfit with points after a move (WP-31 C4)",
    "TR-13: contour from Stata's polygons, dropdown to Foreign"}
_NOTE_MOVES = [p for p in MOVE_CORPUS if p.values[0] in _NOTE_CASES] + [
    _move_case("lpoly degree(8), slider to 4500", _MOVES[2],
               [plot_for("lpoly", {"degree": "8"})]),
    _move_case("lfitci with points, slider to 4500", _MOVES[2],
               [plot_for("lfitci", {"estopts": "noconstant", "points": {
                   "x": [2000.0, 3000.0, 4000.0], "y": [11.0, 21.0, 31.0],
                   "lo": [1.0, 2.0, 3.0], "hi": [20.0, 30.0, 40.0],
                   "nobs": 10}})]),
]


#: Differences this comparison found, pinned so the test fails the day an
#: entry agrees (delete its name then).  Never ALLOWED (R8).  Emptied
#: (WP-32, 18oct2026): the two fits drawn from Stata's own points were
#: marked by the saved page alone; the served page now shows the same cue
#: (BUGS.md "Found by the runtime-notes parity entry: a fit drawn from
#: Stata's points is stale after a move and the served page does not say
#: so").
_NOTES_FOUND_AFTER_MOVE = frozenset()


@pytest.mark.parametrize("name,spec,action,oracle", _NOTE_MOVES)
class TestTheRuntimeNotesAgree:
    pass


# ---------------------------------------------------------------------------
# WP-32 (GAPS3 H6): the layout(bs) grid below 992 px.
# ---------------------------------------------------------------------------

#: The two narrow widths: the md band (768-991 px), where a cell takes its
#: md span, and a phone, under 768 px, where every cell takes a line.
_BS_NARROW = {"md": 800, "phone": 375}


def _with_figures(tree, figures):
    """*tree* with each ``("figure", i)`` replaced by the figure's profile,
    so two trees whose figures were visited in different orders compare
    by what each figure draws."""
    if isinstance(tree, tuple) and len(tree) == 2 and tree[0] == "figure" \
            and isinstance(tree[1], int):
        return ("figure", figures[tree[1]])
    if isinstance(tree, (list, tuple)):
        return type(tree)(_with_figures(t, figures) for t in tree)
    return tree


def _reflow(cells):
    """``[(line, column, span, content), ...]``: *cells* -- ``(starts_row,
    span, content)`` in reading order -- placed as a 12-column flex-wrap row
    places them, which is what both the saved markup (a db-row is a flex
    row, each starting a line) and the served grid's md stylesheet (each
    cell ``grid-column: auto / span N``, the first of a row
    ``grid-column-start: 1``, dense placement off) do."""
    out, line, used = [], -1, 12
    for starts_row, span, content in cells:
        if starts_row or used + span > 12:
            line, used = line + 1, 0
        out.append((line, used, span, content))
        used += span
    return out


def _bs_saved_narrow(page, embedded, width):
    """Where the saved ``layout(bs)`` page puts each grid cell at *width*
    px, read from its markup and its stylesheet: under 768 every cell is
    ``db-col-12`` (one per line), from 768 to 991 it takes its
    ``db-col-md-N`` span, a db-row starting a line."""
    assert ".db-col-12{flex:0 0 100%;max-width:100%}" in page
    assert "@media(min-width:768px){" in page
    body = page[page.index('<div class="db-container">'):]
    figures, cells = [], []
    for chunk in body.split(_BS_ROW)[1:]:
        first = True
        for cls, root in _BS_GRID_CELL_RE.findall(chunk):
            md = int(re.search(r"db-col-md-(\d+)", cls).group(1))
            assert ".db-col-md-%d{flex:0 0 " % md in page, md
            span = md if width >= dr._DASH_BS_STACK_BELOW_PX else 12
            cells.append((first, span, _layout_tree(embedded[root],
                                                    figures)))
            first = False
    return [c[:3] + (_with_figures(c[3], figures),) for c in _reflow(cells)]


def _bs_served_narrow(doc, width):
    """Where the served ``layout(bs)`` GridBox puts each child at *width*
    px, read from its children's classes and its own stylesheets: under
    768 the stack rule (_dash_reflow) makes it one flex column in children
    order; from 768 to 991 ``_dash_bs_grid_css`` gives each child its md
    span, ``db-bs-first`` starting a line."""
    boxes = list(doc.select({"type": GridBox}))
    assert boxes, "no served GridBox"
    grid = boxes[0]
    css = " ".join(getattr(s, "css", "") for s in grid.stylesheets
                   if not isinstance(s, str))
    assert dr._dash_bs_grid_css() in css, css
    assert ("@media (max-width: %.2fpx) { :host { display: flex !important;"
            " flex-direction: column !important; } }"
            % (dr._DASH_BS_STACK_BELOW_PX - 0.02)) in css, css
    figures, cells = [], []
    for m, _r, _c, _rs, _cs in grid.children:
        md = int(next(c for c in m.css_classes
                      if c.startswith("db-col-md-"))[len("db-col-md-"):])
        span = md if width >= dr._DASH_BS_STACK_BELOW_PX else 12
        cells.append(("db-bs-first" in m.css_classes or
                      width < dr._DASH_BS_STACK_BELOW_PX, span,
                      _layout_tree(m, figures)))
    return [c[:3] + (_with_figures(c[3], figures),) for c in _reflow(cells)]


@pytest.mark.parametrize("width", sorted(_BS_NARROW))
@pytest.mark.parametrize(
    "name,spec", [c for c in CORPUS if c.id.startswith("layout(bs")])
class TestTheBsGridBelow992Agrees:
    def test_same_cells_at_the_narrow_width(self, name, spec, width):
        """The saved page's half: below 992 px its grid cells are read
        from its markup's db-col-md-N classes and _DASH_GRID_CSS, whose
        rules ``_bs_saved_narrow`` asserts, and placed by the flex-wrap
        rule; on a phone every cell starts its line.  No browser is run.
        The served grid is compared with it in
        test_mode_parity_served.py."""
        with mock.patch.object(dr, "components",
                               wraps=dr.components) as handed:
            r, _w, page = _standalone_page(spec)
        embedded = {m.id: m for call in handed.call_args_list
                    for m in call.args[0]}
        px = _BS_NARROW[width]
        std = _bs_saved_narrow(page, embedded, px)
        assert std, f"{name}: no grid cell read from the saved page"
        if width == "phone":
            assert [c[1] for c in std] == [0] * len(std), std


# ---------------------------------------------------------------------------
# WP-32 (GAPS3 H6): the export outputs -- the CSV download's bytes, and the
# whole-dashboard PNG's layout and SVG's text -- at build and after moves.
# ---------------------------------------------------------------------------

#: A dashboard with every part the exports draw: a title and subtitle, a
#: dropdown and a range, a tab strip, a KPI card, a %td date column and a
#: labelled one, and the CSV download (``csv``).
_EXPORT_SPEC = _spec(graphs=[("g1", [_sc()]), ("g2", [plot_for("line")])],
                     build_options={
                         "title": "Cars & co", "subtitle": "1978",
                         "filter": "foreign, type(dropdown) || "
                                   "price, type(range)",
                         "tabs": "A: g1 / B: g2", "csv": "1",
                         "formats": {"when": "%td"}},
                     kpis=[_kpi()])

#: (name, moves): the export's state, each move made after the last.
_EXPORT_STATES = [
    ("at build", []),
    ("after dropdown to Foreign", [("Select", "Foreign")]),
    ("after dropdown to Foreign then range to 4500-11385",
     [("Select", "Foreign"), ("RangeSlider", (4500.0, 11385.0))]),
]


def _composite_plain(models, args):
    """The composite action's models (``dash_composite_models``), looked up
    by the ids its args hold, as plain objects carrying the properties the
    page's ``_DASH_COMPOSITE_JS`` reads -- a Div's text and visibility, a
    widget's type, title, value and options, the tab strip's titles and
    active tab, a table toggle's state."""
    import js_runner

    def div(m):
        return {"text": m.text, "visible": bool(m.visible)}

    def widget(w):
        out = {"type": type(w).__name__, "title": w.title,
               "value": js_runner.encode(w.value, {}, {})}
        if hasattr(w, "options"):
            out["options"] = [list(o) if isinstance(o, (list, tuple)) else o
                              for o in w.options]
        return out

    head = [models[i] if i else str(t or "")
            for i, t in zip(args["header_ids"], args["header"])]
    tabs = models.get(args["tabs_id"]) if args["tabs_id"] else None
    return {
        "header": [div(h) if not isinstance(h, str) else h for h in head],
        "widgets": [widget(models[i]) for i in args["widget_ids"]],
        "tabs": ({"tabs": [{"title": p.title} for p in tabs.tabs],
                  "active": tabs.active} if tabs is not None else None),
        "kpis": [div(models[i]) for i in args["kpi_ids"]],
        # Flipped: WP-32 D-53d replaced toggle_ids with table_ids; a
        # table's drawn rows are measured from its view (a browser), so
        # both modes get none here, as the grid image is a stand-in.
        "tables": [] if all(i in models for i in args["table_ids"])
        else None}


#: The grid's own image in the composite: BokehJS's export, which needs a
#: browser, so both modes are given this one.
_EXPORT_GRID_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="1200" '
                    'height="600"><path d="M0 0"/></svg>')


def _composite_outputs(models):
    """``[(layout, svg), ...]``, one per top-level grid's "Save dashboard"
    action (tag dash_composite_png) among *models*: the layout the PNG is
    painted from and the SVG text, from ``_DASH_COMPOSITE_JS`` under node
    with a fixed text measure (7 px a character)."""
    import js_runner
    from bokeh.models import CustomAction
    by_id = {m.id: m for m in models}
    acts = [m for m in models if isinstance(m, CustomAction)
            and "dash_composite_png" in (m.tags or [])]
    assert acts, "no Save dashboard action"
    plains = [_composite_plain(by_id, a.callback.args) for a in acts]
    src = dr._DASH_COMPOSITE_JS + r"""
const out = %s.map((m) => {
  const lay = dash_composite_layout(m, 1200, 600, (t, f) => 7 * t.length);
  return [lay, dash_composite_svg(lay, %s)];
});
console.log(JSON.stringify(out));
""" % (json.dumps(plains), json.dumps(_EXPORT_GRID_SVG))
    return js_runner.run_js(src)


def _saved_exports(spec, moves):
    """``(csv text, composites)`` of the saved page after *moves*, each
    made by its own filter script under node; the CSV is its Download CSV
    button's script run under node (test_export._saved_file)."""
    import js_runner
    import export_helpers as te
    r, _ = _standalone(spec)
    session = js_runner.JsSession(r.filter_callbacks)
    for kind, want in moves:
        [(w, cb)] = [(w, cb) for w, cb in zip(r.filter_widgets,
                                              r.filter_callbacks)
                     if type(w).__name__ == kind]
        value = _move_widget_value(w, kind, want)
        session.set(w, list(value) if kind == "RangeSlider" else value)
        session.run(cb)
    return (te._saved_file(r, {}),
            _composite_outputs(list(r._last_layout_root.references())))


def _served_exports(spec, moves):
    """The same of the served app after *moves*, made by its callbacks;
    the CSV is its button's click and page-side writer under node
    (test_export._served_file)."""
    import export_helpers as te
    doc, _ = _served(spec)
    for kind, want in moves:
        [w] = [w for w in _widgets_of(doc) if type(w).__name__ == kind]
        _fire(w, _move_widget_value(w, kind, want))
    return te._served_file(doc, {}), _composite_outputs(list(doc.models))


@pytest.mark.parametrize("state,moves", _EXPORT_STATES,
                         ids=[s[0] for s in _EXPORT_STATES])
class TestTheExportsAgree:
    """WP-32: the bytes each mode's exports write.  The CSV file is
    compared whole; the whole-dashboard PNG by the layout it is painted
    from (its pixels need a browser canvas) and the SVG by its text, with
    the grid's own image -- BokehJS's, browser-only -- the same stand-in
    in both.  The export code itself is not this file's."""


    def test_the_moves_reach_the_exports(self, state, moves):
        """Guards the guard: the state after a move is not the build's
        (at the build's own state, which has no move, the state the
        guard compares against is deterministic)."""
        # Flipped (WP-33 TR-23): the build state skipped ("the build state
        # has no move"); it checks that two saved exports of the build agree.
        if not moves:
            assert (_saved_exports(_EXPORT_SPEC, [])
                    == _saved_exports(_EXPORT_SPEC, []))
            return
        built = _saved_exports(_EXPORT_SPEC, [])
        moved = _saved_exports(_EXPORT_SPEC, moves)
        assert built[0] != moved[0] and built[1] != moved[1]


    def test_same_csv_bytes(self, state, moves):
        """The saved page's half: its CSV holds a header and rows, each
        ended CRLF (the bytes are compared with the served app's in
        test_mode_parity_served.py)."""
        saved, _ = _saved_exports(_EXPORT_SPEC, moves)
        assert saved.count("\r\n") >= 2, saved

    def test_same_composite_png_layout_and_svg(self, state, moves):
        """The saved page's half: its composite draws the title (the
        layout and SVG are compared with the served app's in
        test_mode_parity_served.py)."""
        _, saved = _saved_exports(_EXPORT_SPEC, moves)
        assert saved and any(i["kind"] == "text" and i["text"] == "Cars & co"
                             for i in saved[0][0]["items"]), saved


# ---------------------------------------------------------------------------
# WP-32 (GAPS3 H6): a scheme found on the ado-path, not shipped.
# ---------------------------------------------------------------------------

#: An ado-path of this process's own, as dash.ado hands it over
#: (build_options["scheme_dirs"], Stata's order): a PLUS directory whose
#: letter subdirectory holds a prefixed scheme file, and a PERSONAL one
#: holding an unprefixed file that includes the first (test_scheme_lookup
#: measures the walk itself).
_ADO = {k: os.path.join(_TMP, "ado", k) for k in ("personal", "plus")}
os.makedirs(os.path.join(_ADO["plus"], "s"), exist_ok=True)
os.makedirs(_ADO["personal"], exist_ok=True)
with open(os.path.join(_ADO["plus"], "s", "scheme-wp32ado.scheme"), "w",
          encoding="utf-8") as _fh:
    _fh.write('#include s2color\ncolor background "255 240 220"\n'
              'color p1 "200 30 30"\ncolor p2 green\n'
              'color plotregion "240 240 255"\nsymbol p1 diamond\n'
              'gsize heading large\n')
with open(os.path.join(_ADO["personal"], "wp32own.scheme"), "w",
          encoding="utf-8") as _fh:
    _fh.write('#include wp32ado\ncolor background "220 255 220"\n'
              'color p1 navy\n')
_ADO_DIRS = [_ADO["personal"], _ADO["plus"]]
#: Each scheme's background; wp32none is on no path, so s2color's.
_ADO_BACKGROUND = {"wp32ado": "#fff0dc", "wp32own": "#dcffdc",
                   "wp32none": "#eaf2f3"}

_ADO_PLOTS = [_sc(), plot_for("line"), plot_for("lfit")]
ADO_SCHEME_CORPUS = [
    _case("ado-path scheme(wp32ado)", _ADO_PLOTS,
          {"scheme": "wp32ado", "scheme_dirs": _ADO_DIRS}),
    _case("ado-path set scheme wp32own", _ADO_PLOTS,
          {"session_scheme": "wp32own", "scheme_dirs": _ADO_DIRS}),
    _case("ado-path graph-level scheme(wp32own) beside scheme(wp32ado)",
          bo={"scheme": "wp32ado", "scheme_dirs": _ADO_DIRS,
              "filter": "foreign, type(dropdown)"},
          graphs=[("g1", _ADO_PLOTS, {"scheme": "wp32own"}),
                  ("g2", [plot_for("histogram")])]),
    # Looked for along the ado-path and found nowhere: one note in each
    # mode.  The served build gave it twice (WP-32): the style-row walk
    # resolved the dashboard's scheme name a second time outside its
    # warning guard (SchemeParser.style_rows_for_spec).
    _case("ado-path scheme(wp32none), found nowhere", _ADO_PLOTS,
          {"scheme": "wp32none", "scheme_dirs": _ADO_DIRS}),
]


# ---------------------------------------------------------------------------
# WP-32 (GAPS3 H6): the launched process -- the generated app running
# itself, as dash serve runs it (test_server_serves._Launched), read the
# way a browser reads it, over its websocket.
# ---------------------------------------------------------------------------

def _wire_value(v):
    """A property value as plain data: numbers through ``_num``, arrays as
    lists, a ``Value`` spec as its value."""
    import numpy as np
    if hasattr(v, "value") and type(v).__name__ == "Value":
        v = v.value
    if isinstance(v, np.ndarray):
        v = v.tolist()
    if isinstance(v, (list, tuple)):
        return [_wire_value(x) for x in v]
    if isinstance(v, (np.floating, np.integer)):
        v = v.item()
    return _num(v)


def _wire_profile(doc):
    """What a launched app's document shows, as plain data a deserialised
    document gives as well as a built one (the parity profile reads
    property objects a document read off the wire spells differently):
    for each figure in layout order, its title, ranges, axis labels and
    each renderer's glyph type and the rows and columns it draws; every
    filter widget's title and value; every Div's text and visibility."""
    from bokeh.models import GlyphRenderer, Plot
    out = {"figures": [], "widgets": [], "divs": []}
    for m in _walk_models(doc):
        if isinstance(m, Plot):
            fig = {"title": getattr(m.title, "text", None),
                   "x": [_wire_value(getattr(m.x_range, k, None))
                         for k in ("start", "end")],
                   "y": [_wire_value(getattr(m.y_range, k, None))
                         for k in ("start", "end")],
                   "axes": [a.axis_label for a in m.below + m.left
                            if hasattr(a, "axis_label")],
                   "glyphs": []}
            for r in m.renderers:
                if not isinstance(r, GlyphRenderer):
                    continue
                data, rows = _drawn(r)
                fig["glyphs"].append(
                    (type(r.glyph).__name__, rows,
                     sorted((c, _wire_value(v)) for c, v in data.items()
                            if c in _COORDS)))
            out["figures"].append(fig)
        elif isinstance(m, Div):
            if m.name == "dash_updating":
                _allowed("a served session's recompute cue")
                continue
            out["divs"].append((m.text, bool(m.visible)))
        elif isinstance(m, Widget) and hasattr(m, "value"):
            out["widgets"].append((type(m).__name__, getattr(m, "title", None),
                                   _wire_value(m.value)))
    return out


#: (name, spec, moves): what the launched app is compared on.
_LAUNCHED = [
    ("scatter and lfit with a dropdown and a card",
     _spec([_sc(), plot_for("lfit")],
           {"filter": "foreign, type(dropdown)", "title": "Cars"},
           kpis=[_kpi()]),
     [("Select", "Foreign"), ("Select", "Domestic")]),
]


def _launched_profiles(spec, moves):
    """``[profile at build, profile after each move]`` of the generated app
    LAUNCHED in its own process (``python app.py --port``, no browser),
    read through ``bokeh.client.pull_session`` -- the document its
    websocket hands a browser -- with each move set on that client
    document, so it reaches the app as a browser's would and the app's
    patches come back the same way."""
    import time
    from bokeh.client import pull_session
    import server_serves_helpers as ss
    tag, sp, dp = _write(spec)
    ap = os.path.join(_TMP, f"launched_{tag}.py")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(ap)
    out = []
    with ss._Launched(ap) as srv:
        session = pull_session(url=srv.url("/", token=False),
                               arguments={"token": srv.token})
        try:
            doc = session.document
            out.append(_wire_profile(doc))
            for step, (kind, want) in enumerate(moves):
                [w] = [m for m in doc.models if type(m).__name__ == kind
                       and "dash_filter_reset" not in (m.tags or [])]
                # The drawing, not the widget: the widget's value changes
                # here at once, the drawing when the app's patch arrives.
                before = json.dumps(out[-1]["figures"], default=str)
                w.value = _move_widget_value(w, kind, want)
                deadline = time.time() + 30
                last = {"seen": None, "at": time.time()}
                conn = session._connection

                def poll():
                    # Settled: the drawing moved, the recompute cue is
                    # down, and nothing has changed for a second.
                    now = json.dumps(_wire_profile(doc), default=str)
                    if now != last["seen"]:
                        last["seen"], last["at"] = now, time.time()
                    cue = [m for m in doc.models
                           if getattr(m, "name", None) == "dash_updating"]
                    moved = json.dumps(_wire_profile(doc)["figures"],
                                       default=str) != before
                    if time.time() > deadline or (
                            moved and not (cue and cue[0].visible)
                            and time.time() - last["at"] > 1.0):
                        conn._loop.stop()
                    else:
                        conn._loop.call_later(0.2, poll)

                # The client's own loop sends the patch and applies the
                # app's replies (bokeh.client runs it only when asked).
                # Its state machine is started once (_loop_until); a later
                # move restarts the loop it is still waiting in.
                conn._loop.call_later(0.2, poll)
                if step == 0:
                    conn._loop_until(lambda: False)
                else:
                    conn._loop.start()
                assert time.time() <= deadline, (
                    f"the launched app did not answer {kind} {want!r}")
                out.append(_wire_profile(doc))
        finally:
            session.close()
    return out


def _by_keys_of(models):
    """by()'s discrete colour key's labels among *models*."""
    from bokeh.models import Legend
    # Flipped (WP-42 CV-3): by()'s key is panel 1's key cell (twoway's
    # axis-style key): its z axis's labels, lowest first.
    cells = [[str(dict(a.major_label_overrides)[k]) for k in sorted(
        dict(a.major_label_overrides))]
        for m in models if "dash_key_cell" in (getattr(m, "tags", None) or [])
        and getattr(m, "name", None) == "dash_by_clegend"
        for a in (list(m.right) + list(m.left))[:1]]
    return cells + [[_label_of(i) for i in m.items] for m in models
                    if isinstance(m, Legend)
                    and m.name == "dash_by_clegend_key"]


class TestTheByColourKeyAfterAMove:
    """BUGS.md "A colordiscrete key and its colours keep the build's levels
    after a filter move": by()'s key holds the first panel's levels over
    the rows a move keeps -- the served app's, the saved page's own script
    under node, and the saved renderer given the kept rows (measured
    19oct2026: twoway's `if rep78==3' key holds the one level)."""


    def test_the_key_follows_the_first_panel(self):
        """The saved page's half: the saved renderer given the kept rows,
        and the saved page's own script under node (the served app's key
        is in test_mode_parity_served.py)."""
        import js_runner
        case = [c for c in MOVE_CORPUS if c.values[0]
                == "by(foreign) colordiscrete clegend, rep dropdown to 3"][0]
        _name, spec, action, oracle = case.values
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = _standalone(q)
        want = _by_keys_of(r0._last_layout_root.references())
        # Flipped (WP-42 CV-3): by()'s key is panel 1's key cell, its one
        # level (3) on its z axis, ticked by natscale about it (2 4); the
        # served app and the saved script draw the same cell.
        assert want == [["2", "4"]], want
        r, _ = _standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == "Select"][0]
        session = js_runner.JsSession(r.filter_callbacks)
        session.set(w, _move_widget_value(w, "Select", "3"))
        session.run(cb)
        assert _by_keys_of(r._last_layout_root.references()) == want


def _key_ticks_of(models):
    """Every colour bar's (ticks, labels) among *models*, sorted: a by()
    panel's label box excluded."""
    out = []
    for m in models:
        if type(m).__name__ != "ColorBar" or m.name == "dash_by_label_box":
            continue
        t = list(getattr(m.ticker, "ticks", None) or [])
        out.append(([_num(v) for v in t],
                    sorted((str(_num(float(k))), str(v)) for k, v in
                           dict(m.major_label_overrides or {}).items())))
    # Flipped (WP-42 CV-3): dash's colour key was a Legend or ColorBar;
    # twoway draws swatches beside a z axis (CV-3): each key cell's axis
    # ticks and labels, and its swatches (centre, colour).
    for m in models:
        if "dash_key_cell" not in (getattr(m, "tags", None) or []) \
                or type(m).__name__ != "Plot":
            continue
        ax = (list(m.right) + list(m.left))[0]
        d = m.renderers[0].data_source.data if m.renderers else {}
        out.append(([_num(v) for v in (ax.ticker.ticks or [])],
                    sorted((str(_num(float(k))), str(v)) for k, v in
                           dict(ax.major_label_overrides or {}).items()),
                    sorted((round(float(y), 6), str(c)) for y, c in
                           zip(d.get("y", []), d.get("c", [])))))
    return sorted(out, key=repr)


@pytest.mark.parametrize("name", [
    "scatter colorvar continuous, rep dropdown to 3",
    "line colorvar levels (D-15f), rep dropdown to 3",
    "scatter colorvar zlabel(#3), rep dropdown to 3",
    "scatter colorvar stepped price, rep dropdown to 3",
    "scatter colorvar date, rep dropdown to 3",
    "line colorvar zscale(log), rep dropdown to 3"])
class TestTheColourKeyTicksAfterAMove:
    """BUGS.md "A continuous colour key's labels and a line's colour levels
    keep the build's after a filter move": twoway ticks the key by natscale
    over the rows it draws, written in %8.0gc (measured 19oct2026: 10 20
    30 40 over every car, 15 20 25 30 35 40 over the foreign ones).  The
    served app, the saved page's own script under node and the saved
    renderer over the kept rows draw the same key."""


    def test_the_key_is_ticked_over_the_kept_rows(self, name):
        """The saved page's half: the saved renderer over the kept rows,
        and the saved page's own script under node (the served app's key
        is in test_mode_parity_served.py)."""
        import js_runner
        case = [c for c in MOVE_CORPUS if c.values[0] == name][0]
        _name, spec, action, oracle = case.values
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = _standalone(q)
        want = _key_ticks_of(r0._last_layout_root.references())
        before, _ = _standalone(spec)
        assert want and want != _key_ticks_of(
            before._last_layout_root.references())
        kind, label = action
        r, _ = _standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind][0]
        session = js_runner.JsSession(r.filter_callbacks)
        session.set(w, _move_widget_value(w, kind, label))
        session.run(cb)
        assert _key_ticks_of(r._last_layout_root.references()) == want


# ---------------------------------------------------------------------------
# WP-32 (BUGS.md "After a filter move a colour key leaves out the kept rows
# whose x or y is missing"): a colour key after a move counts the kept rows
# whose x or y is missing, as twoway's key under the move's `if' does.
# ---------------------------------------------------------------------------

_RANGE_MOVE = ("RangeSlider", (4500.0, 11385.0))
_RANGE_IF = "price >= 4500 & price <= 11385"
_REP3 = ("Select", "3")


def _key_case(name, plots, filt, move, oracle, truth, go=None, df=None):
    """One entry: ``truth`` is ``(kind, values)`` -- the colour bar's
    ``ticks`` or the colour key's legend ``labels`` -- read from twoway's
    SVG under the move's ``if``."""
    spec = _spec(plots, {"filter": filt}, go, None, None, "")
    return pytest.param(name, spec, move, oracle, truth,
                        _MISSING_X_DF if df is None else df, id=name)


#: Measured 19oct2026 (StataNow 19.5, the console binary, the SVG's texts
#: right of the plot region) on _MISSING_X_DF under `if price>=4500 &
#: price<=11385' (cars 2 4 5 7 8 10; 4 and 7 have no weight): colorvar(mpg)
#: is ticked 15 20 25 30 (mpg 14-30), colorlevels(4) cut at 18 22 26 (17.5
#: 21 24.5 would be 14-28), colorcuts(15 18 21) keeps 15 (the minimum is
#: 14, car 7's), line colorlevels(4) cuts at 18 22 26 and line colorvar()
#: is ticked 15 20 25 30; under `if foreign==1' colorvar(rep) colordiscrete
#: keys rep 3 to 5 (car 4's 5 counted; 3 to 4 without it).  On _DF:
#: colorcuts(20 30) colorvarminmax is cut at 14 20 30 over every car and at
#: 16 20 25 30 under `if rep==3' (one bin more); a layer's own `if
#: foreign==0' colorlevels(4) is cut at 16.75 19.5 22.25, and under `&
#: rep==3' at 18.25 20.5 22.75.  by(foreign, clegend(on)) colorlevels(4)
#: under the range keys the domestic panel (cars 5 and 7) at 15.75 17.5
#: 19.25.
_MISSING_X_KEYS = [
    _key_case("scatter colorvar, missing x, range", [_sc(colorvar="mpg")],
              "price, type(range)", _RANGE_MOVE, _RANGE_IF,
              ("ticks", [15.0, 20.0, 25.0, 30.0])),
    _key_case("scatter colorlevels(4), missing x, range",
              [_sc(colorvar="mpg", colorlevels="4")], "price, type(range)",
              _RANGE_MOVE, _RANGE_IF,
              ("labels", ["14–18", "18–22", "22–26", "26–30"])),
    _key_case("scatter colorcuts(), missing x, range",
              [_sc(colorvar="mpg", colorcuts="15 18 21")],
              "price, type(range)", _RANGE_MOVE, _RANGE_IF,
              ("labels", ["≤15", "15–18", "18–21", ">21"])),
    _key_case("scatter colordiscrete, missing x, dropdown",
              [_sc(colorvar="rep", colordiscrete="colordiscrete")],
              "foreign, type(dropdown)", ("Select", "Foreign"),
              "foreign == 1", ("labels", ["3", "4", "5"])),
    _key_case("line colorlevels(4), missing x, range",
              [plot_for("line", {"colorvar": "mpg", "colorlevels": "4"})],
              "price, type(range)", _RANGE_MOVE, _RANGE_IF,
              ("labels", ["14–18", "18–22", "22–26", "26–30"])),
    _key_case("line colorvar, missing x, range",
              [plot_for("line", {"colorvar": "mpg"})],
              "price, type(range)", _RANGE_MOVE, _RANGE_IF,
              ("ticks", [15.0, 20.0, 25.0, 30.0])),
    _key_case("scatter colorcuts(20 30) colorvarminmax, rep dropdown to 3",
              [_sc(colorvar="mpg", colorcuts="20 30",
                   colorvarminmax="colorvarminmax")],
              "rep, type(dropdown)", _REP3, "rep == 3",
              ("labels", ["≤16", "16–20", "20–25", "25–30", ">30"]),
              df=_DF),
    _key_case("line colorcuts(20 30) colorvarminmax, rep dropdown to 3",
              [plot_for("line", {"colorvar": "mpg", "colorcuts": "20 30",
                                 "colorvarminmax": "colorvarminmax"})],
              "rep, type(dropdown)", _REP3, "rep == 3",
              ("labels", ["≤16", "16–20", "20–25", "25–30", ">30"]),
              df=_DF),
    _key_case("rconnected colorcuts(20 30) colorvarminmax, rep dropdown "
              "to 3",
              [plot_for("rconnected", {"colorvar": "mpg",
                                       "colorcuts": "20 30",
                                       "colorvarminmax": "colorvarminmax"})],
              "rep, type(dropdown)", _REP3, "rep == 3",
              ("labels", ["≤16", "16–20", "20–25", "25–30", ">30"]),
              df=_DF),
    _key_case("by(foreign) colorlevels(4), missing x, range",
              [_sc(colorvar="mpg", colorlevels="4")], "price, type(range)",
              _RANGE_MOVE, _RANGE_IF,
              ("labels", ["14–15.75", "15.75–17.5", "17.5–19.25",
                          "19.25–21"]), go={"by": "foreign, clegend(on)"}),
    _key_case("a layer's own if colorlevels(4), rep dropdown to 3",
              [plot_for("scatter", {"colorvar": "mpg", "colorlevels": "4"},
                        if_expr="foreign == 0"),
               plot_for("scatter", if_expr="foreign == 1")],
              "rep, type(dropdown)", _REP3, "rep == 3",
              ("labels", ["16–18.25", "18.25–20.5", "20.5–22.75",
                          "22.75–25"]), df=_DF),
]


def _colour_key_profile(figs, models):
    """Each figure's glyphs, legends and colour bars, every colour bar's
    ticks and labels, and by()'s key's labels."""
    # WP-42 CV-6: a colorvar layer keeps its plot-legend item, and a
    # one-key plot legend is hidden (twoway's two-key rule); a hidden
    # legend draws no key, so only the drawn legends are compared.
    return ([{"glyphs": f["glyphs"],
              "legends": [x for x in _legends_of(f)
                          if x.get("visible") is not False],
              "bars": [x for x in f["annotations"]
                       if x["kind"] == "ColorBar"]} for f in figs],
            _key_ticks_of(models), _by_keys_of(models))


def _key_truth_of(profile, kind):
    """The visible colour key's ticks (the first bar's) or legend labels
    of *profile* (``_colour_key_profile``)."""
    figs, ticks, by_keys = profile
    if kind == "ticks":
        return ticks[0][0] if ticks else None
    # Flipped (WP-42 CV-3): dash's discrete and binned keys were Legends of
    # level or interval texts; twoway draws swatches beside a z axis
    # labelled at the cuts (CV-3): a key cell's levels (its swatches'
    # values) and its axis labels, lowest first.
    cells = [t for t in ticks if len(t) == 3]
    if cells:
        _t, labs, sw = cells[0]
        lab = dict(labs)
        return {"labels": [lab[k] for k in sorted(lab, key=float)],
                "levels": ["%g" % y for y, _c in sw]}
    if by_keys:
        return by_keys[0]
    for f in figs:
        for leg in f["legends"]:
            labs = [lab for lab, _k in leg["items"]]
            if labs:
                return labs
    return None



@pytest.mark.parametrize("name,spec,move,oracle,truth,df", _MISSING_X_KEYS)
class TestAColourKeyCountsTheKeptRowsMissingXOrY:
    """After a move the saved page's colour key (its range, ticks, levels
    and bins) is the saved renderer's over the kept rows, which counts a
    kept row whose x or y is missing as twoway does; a colorvarminmax key
    may draw one bin more than the build, and a layer drawn through its
    own view is cut again too.  The served app's key is compared in
    test_mode_parity_served.py."""

    _DONE = {}

    def _saved_two(self, monkeypatch, spec, move, oracle, df):
        """The saved part of the served file's ``_three``: the saved
        renderer over the kept rows, and the saved page after the move
        made by its own script under node."""
        import js_runner
        key = json.dumps([spec, move, oracle], sort_keys=True) + str(id(df))
        if key in self._DONE:
            return self._DONE[key]
        monkeypatch.setattr(sys.modules[__name__], "_DF", df)
        # the helpers read their own module's _DF (ARCH-6)
        monkeypatch.setattr(mode_parity_helpers, "_DF", df)
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = _standalone(q)
        figs0 = []
        _layout_tree(r0._last_layout_root, figs0)
        want = _colour_key_profile(figs0,
                                   r0._last_layout_root.references())
        kind, value = move
        r, _ = _standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind][0]
        session = js_runner.JsSession(r.filter_callbacks)
        v = _move_widget_value(w, kind, value)
        session.set(w, list(v) if kind == "RangeSlider" else v)
        session.run(cb)
        figs2 = []
        _layout_tree(r._last_layout_root, figs2)
        js = _colour_key_profile(figs2, r._last_layout_root.references())
        self._DONE[key] = (want, js)
        return want, js

    def test_the_saved_scripts_key_is_the_kept_rows(self, monkeypatch, name,
                                                    spec, move, oracle,
                                                    truth, df):
        want, js = self._saved_two(monkeypatch, spec, move, oracle, df)
        diffs = _diff(want, js)
        assert not diffs, _explain(name, "saved page's colour key", diffs)
