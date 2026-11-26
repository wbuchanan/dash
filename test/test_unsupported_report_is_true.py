"""`dash` claimed to ignore options it actually honours.

The user's decision for this work was that an unsupported option is accepted
and **named in a note**, never silently dropped and never an abort. `dash.ado`
builds that note from a hand-written list — the ``_dash_pending`` blocks — and
the list went stale as later sections implemented the options on it. So

    . dash scatter mpg weight, level(90)
    dash: ignoring unsupported option(s): level()

while the confidence interval was in fact computed at 90. A note that names
the wrong options is worse than no note: it tells the user to stop using
something that works.

**Measured** before this test existed — comparing two different non-default
values of each option and diffing the rendered document:

    plot-level  (12): bin falpha fraction frequency kernel level mlcolor
                      mlwidth n percent start width
    graph-level  (5): scheme xsize xtick ysize ytick

This test cannot go stale, because it does not hold a list of its own. It
reads the ``_dash_pending`` blocks out of ``dash.ado`` and, for each option
there, renders twice with two different values and asserts the output does
**not** change. Implement an option and forget to take it off the list, and
this fails.

The values matter. An earlier version of this measurement compared each
option against a no-option baseline and used ``ysize(4)``, which is Stata's
default — so a live option looked dead. Two non-default values have no such
trap.
"""
import hashlib
import inspect
import json
import os
import re
import sys
import tempfile
import warnings

import pandas as pd
import pytest

import ado_reads

# WP-50 50-03: the batch tier (make test-batch, make release; make test-all until 22nov2026), ruled 13nov2026 at 50-01-04.
pytestmark = pytest.mark.batch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr
from conftest import make_data_json

_ADO = os.path.join(_HERE, "..", "dash.ado")

_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_PID = re.compile(r"\bp\d{3,6}\b")

_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0,
            20.0, 18.0, 26.0, 15.0, 24.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0, 2800.0, 3200.0, 2400.0, 3900.0, 2500.0],
    # For the converse tests: a category, a second numeric, an integer code
    # and a column with a missing value (colorvar, by, hover, mlabel,
    # colormissing).  Both renders of a pair share the data, so the
    # comparisons above are unaffected.
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0,
                0.0, 1.0, 0.0, 1.0, 0.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0, 6165.0, 3955.0, 7140.0, 4425.0,
              5079.0],
    "rep78": [3.0, 4.0, 3.0, 5.0, 4.0, 3.0, 5.0, 4.0, 3.0, 4.0,
              2.0, 3.0, 4.0, 5.0, 3.0],
    "pricemiss": [4099.0, None, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
                  10372.0, None, 11385.0, 6165.0, 3955.0, 7140.0, 4425.0,
                  5079.0],
})

# Two DIFFERENT non-default values per option, and the plot type the option
# belongs to. A new option on the pending list with no entry here fails
# test_every_pending_option_is_covered, which is the point.
PLOT_VALUES = {
    # twoway's fitarea options: drawn on a ci fit's band
    # (test_ci_band_style.py), accepted and named on every other type.
    "acolor": ("red", "blue", "scatter"),
    "alcolor": ("red", "blue", "scatter"),
    "alwidth": ("thick", "vthin", "scatter"),
    "alpattern": ("dash", "dot", "scatter"),
    # Flipped (WP-32): at(), blabel(), ciopts(), fitopts(), lineopts(),
    # mlabwidth(), filter() and link() -- named and inert -- left this
    # table: twoway refuses each on every type, r(198), and dash now does
    # (REFUSED; test/fixtures/noted_option_truth.json).
    # Flipped (WP-31 C3): ("20", "55", "kdensity") was wrong because twoway
    # refuses bands() on kdensity, r(198) "option bands() not allowed", and
    # dash now refuses it there (test_option_applicability.py).
    "bin": ("5", "9", "histogram"),
    "color": ("maroon", "navy", "scatter"),
    "density": ("density", "frequency", "histogram"),
    "falpha": ("30", "80", "area"),
    "fraction": ("fraction", "frequency", "histogram"),
    "frequency": ("frequency", "percent", "histogram"),
    "jitterseed": ("7", "99", "scatter"),
    "kernel": ("epan2", "gaussian", "kdensity"),
    "level": ("80", "99", "lfitci"),
    "mlcolor": ("navy", "maroon", "scatter"),
    # Flipped (WP-31 E2): mlpattern ("dash", "dot", "scatter") -- named
    # and inert -- left this table: twoway draws a marker's outline solid
    # whatever mlpattern() says, so dash takes it silently (NOT_IN_FILE).
    # WP-30 P1.14b: kept and named, not drawn (P2.8 marker back lines);
    # twoway accepts it on scatter (plan E9.7).
    # Flipped (WP-31 B5b): dstyle ("p3", "p5", "scatter") and dlstyle
    # ("p3", "p5", "scatter") -- named and inert -- were wrong because
    # twoway styles dot's rows of dots with them (dot_truth.json D08);
    # they are in LIVE_VALUES on dot.
    "bmlinestyle": ("p3", "p5", "scatter"),
    # Flipped (WP-47 basic:PT-5): dlalign ("inside", "outside", "dot") --
    # named and inert -- left this table: dlalign() is drawn, so it is no
    # longer pending; it is in LIVE_VALUES on dot.
    "mlwidth": ("thick", "vthin", "scatter"),
    "n": ("30", "70", "kdensity"),
    "nodraw": ("nodraw", "", "scatter"),
    "percent": ("percent", "frequency", "histogram"),
    "range": ("10 30", "12 28", "kdensity"),
    "scheme": ("economist", "s1mono", "scatter"),
    # Flipped (WP-32): outlines -- named and inert -- left this table:
    # dash draws it on contour as twoway does (test_noted_drawn.py
    # TestContourParts); _dash_contour_split reads it, so no syntax block
    # declares it.
    # Flipped (WP-29 P0.1): sort is honoured on line now -- twoway joins a
    # line in x order under it -- so the inert case is on scatter, where it
    # is still named and draws nothing.
    # Flipped (WP-32): scatter was wrong, because twoway draws a scatter's
    # marks in sort order and dash now does; on lfit sort changes nothing.
    "sort": ("sort", "", "lfit"),
    "start": ("8", "11", "histogram"),
    "width": ("2", "4", "histogram"),
    # Flipped (WP-31 D2): b1title .. t2title ("b1", "bA", "scatter") and
    # the rest -- named and inert -- were wrong because twoway draws the
    # eight edge titles (edge_title_truth.json); they are in LIVE_VALUES.
    # title2 ("T2", "TT") and subtitle2 ("S2", "SS") were wrong because
    # twoway refuses them, r(198), and dash now does (REFUSED).
    # Flipped (WP-31 D1): xmlabel, xmtick, tmlabel, tmtick, ymlabel and
    # ymtick left this table for LIVE_VALUES and ALIASES: minor ticks and
    # labels are drawn.
    # Flipped (WP-31 D5): fxsize ("50", "80"), fysize ("50", "80"), scale
    # ("1.5", "0.5"), xoverhangs and yoverhangs -- named and inert -- were
    # wrong because twoway draws them (sizing_truth.json); they are in
    # LIVE_VALUES.
    "xsize": ("3", "9", "scatter"),
    "xtick": ("5(5)40", "10(10)40", "scatter"),
    "ysize": ("2", "9", "scatter"),
    "ytick": ("5(5)40", "10(10)40", "scatter"),
}


def _pending(block_start_marker: str) -> "list[str]":
    """The option names one `_dash_pending` block lists."""
    with open(_ADO, encoding="utf-8") as fh:
        src = fh.read()
    i = src.index(block_start_marker)
    j = src.index("local _dash_unknown", i)
    return re.findall(r"_dash_pending' (\w+)\"", src[i:j])


def _plot_pending():
    # The plot parser's list is its stage _dash_ppo_pending (ARCH-2).
    return _pending("program define _dash_ppo_pending")


def _graph_pending():
    return _pending("program define _dash_parse_graph_opts")


# Flag-style options: `syntax' gives them their own name as the value, so
# two different values of the same key are the same flag. For these the only
# meaningful comparison is present against absent -- and a flag has no
# default value to be confused with, so that comparison has no trap.
FLAGS = {"colordiscrete", "coloruseplegend", "density", "fraction",
         # WP-31 C8b: the colorvar flags.
         "colorfillonly", "colorkeysrange", "colorkeysreverse",
         "colorallowmultiple",
         # WP-31 C4: the fit flags.
         "atobs", "nofit",
         "frequency", "horizontal", "nodraw", "percent", "sort", "vertical",
         # WP-22: twoway's advanced options, declared XOVERHANGs/YOVERHANGs.
         "xoverhangs", "yoverhangs",
         # WP-31 B4b: contour's band outlines, named.
         "outlines",
         # The seven statistical sub-options (WP-18): discrete on
         # histogram; stdp/stdf/stdr on lfitci and qfitci; mean, noweight,
         # adjust and logit on lowess.
         "discrete", "stdp", "stdf", "stdr", "mean", "noweight", "adjust",
         "logit",
         # WP-31 C5: kdensity's boundary, the area's nodropbase.
         "boundary", "nodropbase"}


# The CSP lists a sha256 of every inline script, and those scripts carry
# Bokeh's per-render ids: the hashes differ whenever the ids do (WP-30 P1.29).
_CSP_HASH = re.compile(r"'sha256-[A-Za-z0-9+/]{43}='")


def _norm(html: str) -> str:
    html = _CSP_HASH.sub("'HASH'", html)
    return hashlib.sha256(
        _PID.sub("PID", _UUID.sub("UUID", html)).encode()).hexdigest()


#: The paired-coordinate types, drawn from four variables (WP-31 C1).
_PC_PLOT = {"y1var": "mpg", "x1var": "weight", "y2var": "price",
            "x2var": "rep78"}


def _render(tmp_path, ptype, popts, gopts, tag):
    # A probe on another y (WP-31 C6: cmissing() on pricemiss, the column
    # with missing values) names it as _yvar, which is not an option.
    popts = dict(popts)
    yv = popts.pop("_yvar", "mpg")
    # A second layer, on price (WP-31 C8b: pcycle() numbers the second).
    twin = popts.pop("_twin", None)
    plot = ({"type": ptype, **_PC_PLOT, "options": popts}
            if ptype in ("pcarrow", "pcbarrow", "pcspike", "pccapsym",
                         "pcscatter")
            # WP-31 C5: a function layer is its expression (droplines()).
            else {"type": ptype, "expr": "x^2", "options": popts}
            if ptype == "function"
            else {"type": ptype, "yvar": yv, "xvar": "weight",
                  "options": popts})
    spec = {"graphs": [{"name": "g1",
                        "graph_options": dict(gopts, name="g1"),
                        "options": dict(gopts),
                        "plots": [dict(plot,
                                       # WP-31 C2: a range layer's bounds
                                       # (rarea's too, WP-31 C6).
                                       **({"yvar1": "mpg", "yvar2": "price"}
                                          if ptype in ("rbar", "rarea")
                                          # WP-31 B4b: contour's z.
                                          else {"zvar": "price"}
                                          if ptype in ("contour",
                                                       "contourline")
                                          else {}))]
                        + ([dict(plot, yvar="price")] if twin else [])}],
            "kpis": [],
            "build_options": {"layout": "auto", "registry": "g1",
                              "level": "95", "formats": {}, "theme": "",
                              "scheme": "", "session_scheme": ""}}
    sp = tmp_path / f"s_{tag}.json"
    dp = tmp_path / f"d_{tag}.json"
    sp.write_text(json.dumps(spec))
    dp.write_text(json.dumps(make_data_json(_DF)))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return _norm(dr.DashRenderer(str(sp), str(dp)).render())


class TestTheListIsCoveredAndHonest:
    def test_every_pending_option_is_covered_here(self):
        """A new entry on the list must come with values to test it."""
        missing = sorted(set(_plot_pending() + _graph_pending())
                         - set(PLOT_VALUES))
        assert not missing, (
            f"options reported as unsupported with no test values: {missing}"
        )

    def test_the_blocks_were_actually_found(self):
        """Guards the guard: the pending-list scanner still finds its blocks
        in dash.ado, so the tests that use its lists cannot pass on
        nothing."""
        # Exact counts, measured 24sep2026: _dash_parse_plot_opts names 48
        # pending options (44 before the S3 batch's four fitarea options)
        # and _dash_parse_graph_opts 23.  `> 5' passed after
        # a refactor dropped most of a block from the regex's reach, which
        # would turn every "reported unsupported really is" case below into
        # a silent no-op.
        # Flipped (WP-30 P1.14a): 48 -> 44: pstyle(), lstyle(), mstyle()
        # and mlstyle() are drawn (p1-p15), so they leave the list.
        # 44 -> 47: P1.14b dstyle dlstyle bmlinestyle declared and named
        # Flipped (WP-30 P1.24): 47 was wrong because twoway draws
        # mlabvposition() per row (mlabvpos_truth.json A).
        # 47 -> 46: P1.24 mlabvposition() honoured
        # 46 -> 45: P1.24 mlabtextstyle() honoured (part 2)
        # 45 -> 44: P1.8b recast() honoured
        # 44 -> 42: P1.9a horizontal drawn, vertical silent
        # 42 -> 44 and 23 -> 25: P1.6 tmlabel() and tmtick() declared and
        # named until minor ticks are drawn
        # 44 -> 43 and 25 -> 24: P1.10 text() drawn
        # 43 -> 44: A4 mlalign declared and named
        # 44 -> 42: C6 cmissing() and connect() drawn everywhere
        # 42 -> 40: C8b colorlist() and coloruseplegend drawn
        # 40 -> 39: B5b dstyle() dlstyle() drawn, dlalign() named
        # 39 -> 33 and 24 -> 18: D1 xmlabel xmtick tmlabel tmtick ymlabel
        # ymtick drawn (minor ticks and labels)
        # 33 -> 35: B4b two contour options named; 35 -> 25 and
        # 18 -> 8: D2 edge titles drawn, title2/subtitle2 refused
        # 25 -> 20 and 8 -> 3: D5 fxsize fysize scale xoverhangs
        # yoverhangs drawn; 20 -> 19: E3 mlalign() read by the renderer
        # 19 -> 18: E2 mlpattern() taken as twoway draws it (solid)
        # 18 -> 10 and 3 -> 1: WP-32 at blabel ciopts filter fitopts link
        # lineopts mlabwidth refused, as twoway refuses them
        # 10 -> 9 and 1 -> 0: WP-32 play() refused, as twoway refuses a
        # recording it cannot find or read
        # 9 -> 7: WP-32 two contour options drawn
        # 7 -> 6: WP-47 basic:PT-5 dlalign() drawn
        assert len(_plot_pending()) == 6, sorted(_plot_pending())
        assert len(_graph_pending()) == 0, sorted(_graph_pending())


@pytest.mark.parametrize("opt", sorted(set(_plot_pending())))
def test_a_plot_option_reported_unsupported_really_is(tmp_path, opt):
    a, b, ptype = PLOT_VALUES[opt]
    if opt in FLAGS:
        first = _render(tmp_path, ptype, {opt: opt}, {}, f"{opt}_on")
        second = _render(tmp_path, ptype, {}, {}, f"{opt}_off")
        how = f"writing {opt} rather than omitting it"
    else:
        first = _render(tmp_path, ptype, {opt: a}, {}, f"{opt}_a")
        second = _render(tmp_path, ptype, {opt: b}, {}, f"{opt}_b")
        how = f"changing it from {a!r} to {b!r}"
    assert first == second, (
        f"dash reports plot-level {opt}() as unsupported, but {how} changes "
        f"the rendered dashboard — the note names an option that works"
    )


# Flipped (WP-33 D-33-11.b, batch 33.4 gate): parametrised over the
# graph-level pending list, which is empty today, so it only skipped.  One
# test now checks every listed option, none included, and never skips.
def test_a_graph_option_reported_unsupported_really_is(tmp_path):
    for opt in sorted(set(_graph_pending())):
        a, b, ptype = PLOT_VALUES[opt]
        if opt in FLAGS:
            first = _render(tmp_path, ptype, {}, {opt: opt}, f"g_{opt}_on")
            second = _render(tmp_path, ptype, {}, {}, f"g_{opt}_off")
            how = f"writing {opt} rather than omitting it"
        else:
            first = _render(tmp_path, ptype, {}, {opt: a}, f"g_{opt}_a")
            second = _render(tmp_path, ptype, {}, {opt: b}, f"g_{opt}_b")
            how = f"changing it from {a!r} to {b!r}"
        assert first == second, (
            f"dash reports graph-level {opt}() as unsupported, but {how} "
            f"changes the rendered dashboard — the note names an option "
            f"that works"
        )
    assert all(o in PLOT_VALUES for o in _graph_pending())


# ---------------------------------------------------------------------------
# A flag that NAMES the default cannot be measured by present-against-absent.
# ---------------------------------------------------------------------------
#
# `density' is the histogram's default y axis, so rendering with it and
# rendering without it give the same document -- and the comparisons above
# therefore certify it as ignored whatever the renderer does with it. That is
# how it stayed on the pending list while `_histogram_grid' was reading it, so
#
#     . dash histogram mpg, density
#     dash: ignoring unsupported option(s): density()
#
# drew a density and then said density() had been ignored. Its three siblings
# -- frequency, percent, fraction -- each change the output, so each was found
# and taken off the list; density alone was invisible to that method.
#
# The discriminating question is not whether the output moves but whether the
# renderer READS the option. This takes the y-axis family straight out of
# `_histogram_grid' rather than listing it here, so a fifth member cannot be
# added to the renderer and left off this guard.


def _ymode_flags() -> "list[str]":
    """The y-axis flags the renderer reads, read out of its own source.

    The loop lives in `_dash_histogram_ymode' now -- the one place the
    histogram's scale is decided, for the bars and for the y-axis title,
    in both render modes -- and `_histogram_grid' calls it.
    """
    src = inspect.getsource(dr._dash_histogram_ymode)
    m = re.search(r"for flag in \(([^)]*)\):", src)
    if not m:
        return []
    return sorted(re.findall(r'"(\w+)"', m.group(1)))


def test_the_y_axis_family_was_actually_found():
    """Guards the guard: a moved loop must fail here, not silently pass."""
    assert _ymode_flags() == ["density", "fraction", "frequency", "percent"], (
        "the y-axis flag tuple is no longer where _ymode_flags looks for it, "
        "so the checks below would vacuously pass"
    )


@pytest.mark.parametrize("flag", _ymode_flags() or ["NOT_FOUND"])
def test_a_histogram_y_axis_flag_is_never_reported_unsupported(flag):
    """A structural guard, deliberately: every flag the RENDERER reads,
    taken from its own source, is off dash.ado's pending list -- so a
    fifth flag added to the renderer cannot be left on it.  The behaviour
    for today's four is test_statistical_options.cscript SO-97..100, which
    runs `dash histogram mpg, <flag>' and requires no note and the flag in
    the registry (measured, WP-24: density put back on the list fails
    SO-97)."""
    assert flag not in _plot_pending(), (
        f"_histogram_grid reads {flag}() and sets the y axis from it, but "
        f"dash.ado still names {flag}() in the ignoring-unsupported note"
    )


# ===========================================================================
# The converse: an option NOT on the pending list must do something.
#
# ROADMAP WP-13 TR-13.5.  The tests above certify "pending => inert".  The
# other half of the contract -- "nothing is ever dropped without being named"
# (dash.sthlp) -- had no guard at all, and GAPS.md E2 lists what that
# allowed: link(), filter() and saving() written on a graph were stored,
# read by nothing, and named nowhere.  Every option the two syntax blocks
# declare is now classified: PENDING (reported, and inert by the tests
# above), an ALIAS (folded onto its target in dash.ado before the spec is
# written, so never a spec key; pinned in test_alias_semantics.cscript), one
# of the two options that choose a route or a path rather than a rendering
# (NOT_IN_FILE, pinned by reading the ado), or LIVE -- in which case
# rendering with two different values must give two different documents.
# A declared option in none of those is the failure that tells the next
# maintainer to decide: honour it, or put it on the list.
# ===========================================================================

from test_abbreviations import _program_body, _syntax_options  # noqa: E402


def _declared(prog):
    with open(_ADO, encoding="utf-8") as fh:
        src = fh.read()
    return [full for _, full in _syntax_options(_program_body(src, prog))]


def _declared_plot():
    return _declared("_dash_parse_plot_opts")


def _declared_graph():
    return _declared("_dash_parse_graph_opts")


#: Short forms dash.ado folds onto their target before the spec is written
#: (the t/b/l/r titles, bins(), bw(), mlg(), cv()/colv(), pbgc() and the
#: *2 axis abbreviations).  They never appear as a spec key, so neither
#: direction here can see them; test_alias_semantics.cscript pins them.
ALIASES = {"t", "b", "l", "r", "bins", "bw", "mlg", "cv", "colv", "pbgc",
           "xla2", "xsc2", "xti2", "yla2", "ysc2", "yti2",
           # sort(varlist).  Stata's -syntax- spells an option that may be
           # written bare or with an argument as a pair -- SORT SORT1() --
           # exactly as twoway_yxview_parse.class declares it; the argument
           # form is reported as sort() and never written to the spec
           # (WP-22, pinned in test_twoway_option_parity.cscript TP-06).
           "sort1",
           # cmissings() is twoway's other spelling of cmissing(), copied
           # onto it before the spec is written (WP-30 P1.8a).
           "cmissings",
           # recastas() and type() are twoway's other spellings of
           # recast(), resolved into it before the spec is written (WP-30
           # P1.8b; test_twoway_option_parity.cscript RC-05).
           "recastas", "type",
           # The time-axis options, folded at registration onto their x
           # twins (WP-30 P1.6; test_twoway_option_parity.cscript TA-01).
           "tlabel", "ttick", "tscale", "ttitle", "tline",
           # and their axis-2 forms, onto xlabel2() .. xtitle2() (part 2).
           "tlabel2", "ttick2", "tline2", "tscale2", "ttitle2",
           # tmlabel() and tmtick() fold onto xmlabel() and xmtick() the
           # same way, drawn since WP-31 D1 (test_minor_ticks.py).
           "tmlabel", "tmtick",
           # colorformissing() is twoway's spelling of colormissing(),
           # copied onto it before the spec is written (WP-31 C8b;
           # test_wp31_truth.cscript U17-03).
           "colorformissing",
           # TABLE2() is table's argument form, folded by _dash_table_fold
           # onto table before the spec is written (WP-31 H2t;
           # test_wp31_truth.cscript U48-1, U48-2).
           "table2"}

#: Options that decide where a command goes rather than what it draws.
#: Declared so the spelling binds, and refused as twoway refuses it: no
#: page is ever written with them (WP-31 D2; test_option_validation.cscript
#: U27-6 .. U27-8, edge_title_truth.json refuse_*).
REFUSED = {
    "title2": "refused r(198), \"option title2() not allowed\", as twoway "
              "refuses it (WP-31 D2)",
    "subtitle2": "refused r(198), \"option subtitle2() not allowed\", as "
                 "twoway refuses it (WP-31 D2)",
}
# WP-32: options dash declares that twoway refuses on every type, r(198),
# "option at() not allowed" (test/fixtures/noted_option_truth.json;
# test_option_validation.cscript U52).
# WP-32: play(), refused as twoway refuses a recording it cannot find,
# r(601), or read, r(198) (test_option_validation.cscript U54).
REFUSED["play"] = ("refused as twoway's gr_play refuses a recording it "
                   "cannot find or read (WP-32)")
for _nm in ("at", "blabel", "ciopts", "fitopts", "lineopts", "mlabwidth",
            "filter", "link"):
    REFUSED[_nm] = ("refused r(198), \"option %s() not allowed\", as twoway "
                    "refuses it on every type (WP-32)" % _nm)

NOT_IN_FILE = {
    "name": "routes the spec to the registry instead of the renderer",
    "saving": "chooses the output path on the immediate route; on a named "
              "graph it is named in the note (dash.ado, the route decision)",
    "nodraw": "keeps the browser window shut, at the launch decision; the "
              "file is the same with or without it, so it is pinned by "
              "reading the ado (test_nodraw_is_still_read_by_the_launch_"
              "decision) and certified by test_nodraw_honoured.cscript",
    "smoothplot": "lpolyci's, declared by twoway_lpolyci_parse.class and "
                  "never read: twoway draws the graph without it "
                  "(fit_options_truth.json; WP-31 C4), so dash takes it "
                  "and writes nothing (test_wp31_truth.cscript U11-04)",
    "colorallowmultiple": "decides whether dash.ado refuses a second "
                          "colorvar() layer, as twoway does (WP-31 C8b); the "
                          "renderer draws each layer's key either way, so it "
                          "is certified by test_wp31_truth.cscript U17-04",
    # Flipped (WP-31 E3): mlalign() was named whatever its value
    # (PLOT_VALUES), which was wrong because twoway's center is how Bokeh
    # strokes an outline and its inside is the picture without the option.
    "mlalign": "the marker outline's alignment: center and inside draw "
               "the page without it, as twoway draws inside; outside and "
               "an unknown word are noted by the renderer "
               "(test_msangle_mlabstyle.py::TestMlalign::test_notes)",
    # WP-31 E2: twoway sets the outline's pattern and draws it solid
    # (symbol_pattern_truth.json mlp.*), so the page is the one without it.
    "mlpattern": "the marker outline's pattern: twoway draws the outline "
                 "solid whatever it says, so the page is the one without "
                 "it; a name twoway does not know is noted by the renderer "
                 "(test_line_patterns.py::TestMlpattern)",
    "replace": "lets saving() write over a file that exists (WP-27); the "
               "page is the same with or without it, so it is certified by "
               "test_path_validation.cscript PV-22..27",
    # Flipped (WP-30 P1.9a): vertical was named and inert on bar
    # (PLOT_VALUES), which was wrong because twoway takes it silently as
    # its default orientation (horizontal_truth.json accept bar).
    "vertical": "twoway's default orientation, taken in silence (WP-30 "
                "P1.9a); the page is the one without it, pinned by "
                "test_horizontal.py::TestUprightIsUntouched and refused "
                "where twoway refuses it by test_option_validation.cscript "
                "HZ-02",
}

#: option -> (options A, options B, plot type, extra graph options).  Two
#: renders that must DIFFER.  Both sides carry the same extra options, so
#: an option that only means something in context (colpalette without
#: colorvar, xlabel2 without a layer on the second axis) is probed in it.
_CV = {"colorvar": "price"}
_CVD = {"colorvar": "foreign", "colordiscrete": "colordiscrete"}
_ML = {"mlabel": "foreign"}
_FP_A = {"x": [2000.0, 3000.0], "y": [20.0, 25.0], "nobs": 10}
_FP_B = {"x": [2000.0, 3000.0], "y": [18.0, 27.0], "nobs": 10}
LIVE_VALUES = {
    # WP-47 basic:PT-5: dlalign() sizes the dots' outline as twoway does.
    "dlalign": ({"dlalign": "center"}, {"dlalign": "inside"}, "dot", {}),
    # Flipped (WP-31 C6): PLOT_VALUES cmissing ("n", "y", "area") -- "named
    # and inert on area" -- was wrong because twoway splits the area at a
    # missing row (area_cmissing_truth.json A01); probed on pricemiss, the
    # column with missing values.
    "cmissing": ({"cmissing": "n", "_yvar": "pricemiss"},
                 {"cmissing": "y", "_yvar": "pricemiss"}, "area", {}),
    # Flipped (WP-31 C6): PLOT_VALUES connect ("direct", "stairstep",
    # "rarea") was wrong because twoway draws rarea's bounds stepped
    # (area_cmissing_truth.json R01).
    "connect": ({"connect": "stairstep"}, {"connect": "direct"}, "rarea",
                {}),
    # WP-31 C4: the fit options, drawn (test_fit_options.py).  atobs and
    # nofit are flags; estopts(), predopts() and estcmd() change the page
    # through the points Stata computed for them, which dash.ado writes.
    "atobs": ({"atobs": "atobs"}, {}, "lfit", {}),
    "nofit": ({"nofit": "nofit"}, {}, "lfitci", {}),
    "fitplot": ({"fitplot": "scatter"}, {"fitplot": "line"}, "lfitci", {}),
    "ciplot": ({"ciplot": "rcap"}, {"ciplot": "rarea"}, "lfitci", {}),
    "estopts": ({"estopts": "noconstant", "points": _FP_A},
                {"estopts": "noconstant", "points": _FP_B}, "lfit", {}),
    "predopts": ({"predopts": "stdp", "points": _FP_A},
                 {"predopts": "stdp", "points": _FP_B}, "lfit", {}),
    "estcmd": ({"estcmd": "glm", "points": _FP_A},
               {"estcmd": "glm", "points": _FP_B}, "fpfit", {}),
    # WP-31 C1: the arrowhead's half-angle, barb depth and label place,
    # drawn on pcarrow (test_arrowheads.py).
    "mangle": ({"mangle": "45"}, {}, "pcarrow", {}),
    "barbsize": ({"barbsize": "medium"}, {}, "pcarrow", {}),
    "headlabel": ({**_ML, "headlabel": "headlabel"}, dict(_ML), "pcarrow", {}),
    # ---- plot-level -------------------------------------------------------
    # WP-30 P1.14a: drawn, p1-p15 (each pair of styles differs on its type).
    "alstyle": ({"alstyle": "p3"}, {"alstyle": "p7"}, "bar", {}),
    "astyle": ({"astyle": "p3"}, {"astyle": "p7"}, "area", {}),
    "bands": ({"bands": "3"}, {"bands": "6"}, "mband", {}),
    # Flipped (WP-30 P1.8b): recast() was named and inert on scatter
    # (PLOT_VALUES), which was wrong because twoway draws the target
    # (recast_truth.json); a derived layer draws its points as it.
    "recast": ({"recast": "scatter"}, {"recast": "line"}, "lfit", {}),
    # Flipped (WP-30 P1.9a): horizontal was named and inert on bar
    # (PLOT_VALUES), which was wrong because twoway turns the bars
    # (horizontal_truth.json draw bar).
    "horizontal": ({"horizontal": "horizontal"}, {}, "bar", {}),
    # WP-31 C2: mwidth draws each rbar as wide as a marker of its msize().
    "mwidth": ({"mwidth": "mwidth", "msize": "large"},
               {"mwidth": "mwidth", "msize": "tiny"}, "rbar", {}),
    "barwidth": ({"barwidth": "50"}, {"barwidth": "150"}, "bar", {}),
    # WP-31 B5b: dot's rows of dots and their look (test_dot_rows.py;
    # dot_truth.json D02, D03, D07, D08, D12, D14, D15).
    "dotextend": ({"dotextend": "no"}, {"dotextend": "yes"}, "dot", {}),
    "ndots": ({"ndots": "10"}, {"ndots": "40"}, "dot", {}),
    "dstyle": ({"dstyle": "p3"}, {"dstyle": "p7"}, "dot", {}),
    "dlstyle": ({"dlstyle": "p3"}, {"dlstyle": "p7"}, "dot", {}),
    "dsymbol": ({"dsymbol": "square"}, {"dsymbol": "triangle"}, "dot", {}),
    "dcolor": ({"dcolor": "red"}, {"dcolor": "blue"}, "dot", {}),
    "dfcolor": ({"dfcolor": "red"}, {"dfcolor": "blue"}, "dot", {}),
    "dlcolor": ({"dlcolor": "red"}, {"dlcolor": "blue"}, "dot", {}),
    "dsize": ({"dsize": "small"}, {"dsize": "large"}, "dot", {}),
    "dlwidth": ({"dlwidth": "thin"}, {"dlwidth": "thick"}, "dot", {}),
    # WP-31 C5: drawn (test_distribution_odds.py).
    "gap": ({"gap": "10"}, {"gap": "60"}, "histogram", {}),
    "baroffset": ({"baroffset": ".5"}, {"baroffset": "-.5"}, "bar", {}),
    "area": ({"area": "2"}, {"area": "5"}, "kdensity", {}),
    "boundary": ({"boundary": "boundary"}, {}, "kdensity", {}),
    "droplines": ({"droplines": ".5", "range": "0 1"},
                  {"droplines": ".25", "range": "0 1"}, "function", {}),
    "nodropbase": ({"nodropbase": "nodropbase"}, {}, "area", {}),
    "base": ({"base": "10"}, {"base": "15"}, "bar", {}),
    "bfcolor": ({"bfcolor": "red"}, {"bfcolor": "blue"}, "bar", {}),
    "bin": ({"bin": "4"}, {"bin": "8"}, "histogram", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "blstyle": ({"blstyle": "p3"}, {"blstyle": "p7"}, "bar", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "bstyle": ({"bstyle": "p3"}, {"bstyle": "p7"}, "bar", {}),
    "blcolor": ({"blcolor": "red"}, {"blcolor": "blue"}, "bar", {}),
    "bwidth": ({"bwidth": "300"}, {"bwidth": "700"}, "lpoly", {}),
    "color": ({"color": "red"}, {"color": "blue"}, "scatter", {}),
    "colorcuts": ({**_CV, "colorcuts": "4000 6000"},
                  {**_CV, "colorcuts": "5000 9000"}, "scatter", {}),
    "colordiscrete": ({"colorvar": "foreign", "colordiscrete": "colordiscrete"},
                      {"colorvar": "foreign"}, "scatter", {}),
    "colormissing": ({"colorvar": "pricemiss", "colormissing": "red"},
                     {"colorvar": "pricemiss", "colormissing": "blue"},
                     "scatter", {}),
    "colornlevels": ({**_CV, "colornlevels": "3"}, {**_CV, "colornlevels": "7"},
                     "scatter", {}),
    "colorlevels": ({**_CV, "colorlevels": "3"}, {**_CV, "colorlevels": "7"},
                    "scatter", {}),
    "colorvarminmax": ({**_CV, "colorvarminmax": "colorvarminmax"}, dict(_CV),
                       "scatter", {}),
    "colorvar": ({"colorvar": "foreign"}, {"colorvar": "price"}, "scatter", {}),
    # WP-31 C8b: twoway's colorvar options, drawn (test_colorvar_options.py).
    "colorlist": ({**_CVD, "colorlist": "red blue"},
                  {**_CVD, "colorlist": "navy maroon"}, "scatter", {}),
    # coloruseplegend: the flag itself is dash's default key form (a
    # Legend); it decides that plegend(), not clegend(), places the key.
    "coloruseplegend": ({**_CVD, "coloruseplegend": "coloruseplegend"},
                        dict(_CVD), "scatter", {"plegend": "off"}),
    "colorstart": ({**_CV, "colorstart": "green"},
                   {**_CV, "colorstart": "navy"}, "scatter", {}),
    "colorend": ({**_CV, "colorend": "green"},
                 {**_CV, "colorend": "navy"}, "scatter", {}),
    "colorrule": ({**_CV, "colorrule": "linear"},
                  {**_CV, "colorrule": "chue"}, "scatter", {}),
    "colorfillonly": ({**_CV, "colorfillonly": "colorfillonly"}, dict(_CV),
                      "scatter", {}),
    "colorkeysrange": ({**_CVD, "colorkeysrange": "colorkeysrange"},
                       dict(_CVD), "scatter", {}),
    "colorkeysreverse": ({**_CVD, "colorkeysreverse": "colorkeysreverse"},
                         dict(_CVD), "scatter", {}),
    # Flipped (WP-42 CV-3): twoway's axis-style colour key draws no
    # "Other" entry (colorvar_key_truth.json K8: 3, 4 and the title), so
    # colorotherlabel() is seen where twoway draws it, the plot legend's
    # gray entry under coloruseplegend (C8b).
    "colorotherlabel": ({**_CVD, "colorcuts": "0", "colorotherlabel": "rest",
                         "coloruseplegend": "coloruseplegend"},
                        {**_CVD, "colorcuts": "0", "colorotherlabel": "other",
                         "coloruseplegend": "coloruseplegend"},
                        "scatter", {}),
    # ---- graph-level (WP-31 C8b) ------------------------------------------
    "clegend": (dict(_CV), dict(_CV), "scatter",
                ("clegend", "position(6)", "position(9)")),
    "plegend": ({**_CVD, "coloruseplegend": "coloruseplegend"},
                {**_CVD, "coloruseplegend": "coloruseplegend"}, "scatter",
                ("plegend", "off", "on")),
    "pcycle": ({"_twin": 1}, {"_twin": 1}, "scatter", ("pcycle", "1", "2")),
    "colpalette": ({**_CV, "colpalette": "viridis"},
                   {**_CV, "colpalette": "magma"}, "scatter", {}),
    "degree": ({"degree": "0"}, {"degree": "2"}, "lpoly", {}),
    # The histogram scale flags: each against a DIFFERENT flag, because
    # density names the default and present-against-absent cannot see it.
    "density": ({"density": "density"}, {"frequency": "frequency"},
                "histogram", {}),
    "fraction": ({"fraction": "fraction"}, {"density": "density"},
                 "histogram", {}),
    "frequency": ({"frequency": "frequency"}, {"percent": "percent"},
                  "histogram", {}),
    "percent": ({"percent": "percent"}, {"fraction": "fraction"},
                "histogram", {}),
    "falpha": ({"falpha": "30"}, {"falpha": "80"}, "area", {}),
    "fcolor": ({"fcolor": "red"}, {"fcolor": "blue"}, "area", {}),
    "fintensity": ({"fintensity": "20"}, {"fintensity": "80"}, "area", {}),
    "jitter": ({"jitter": "3"}, {"jitter": "7"}, "scatter", {}),
    "jitterseed": ({"jitter": "5", "jitterseed": "7"},
                   {"jitter": "5", "jitterseed": "99"}, "scatter", {}),
    "jseed": ({"jitter": "5", "jseed": "7"}, {"jitter": "5", "jseed": "99"},
              "scatter", {}),
    "kernel": ({"kernel": "epan2"}, {"kernel": "gaussian"}, "kdensity", {}),
    "lalpha": ({"lalpha": "20"}, {"lalpha": "80"}, "line", {}),
    "lcolor": ({"lcolor": "red"}, {"lcolor": "blue"}, "line", {}),
    # WP-22: the connecting-line options, on a type that draws the line.
    "clcolor": ({"clcolor": "red"}, {"clcolor": "blue"}, "line", {}),
    "clpattern": ({"clpattern": "dash"}, {"clpattern": "dot"}, "line", {}),
    "clwidth": ({"clwidth": "vthin"}, {"clwidth": "vthick"}, "line", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "clstyle": ({"clstyle": "p3"}, {"clstyle": "p7"}, "line", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "lstyle": ({"lstyle": "p3"}, {"lstyle": "p7"}, "line", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "mlstyle": ({"mlstyle": "p1"}, {"mlstyle": "p5"}, "scatter", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "mstyle": ({"mstyle": "p1"}, {"mstyle": "p5"}, "scatter", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "p": ({"p": "p2"}, {"p": "p6"}, "scatter", {}),
    # WP-30 P1.14a: drawn, p1-p15
    "pstyle": ({"pstyle": "p2"}, {"pstyle": "p6"}, "scatter", {}),
    "mlabangle": ({**_ML, "mlabangle": "45"}, {**_ML, "mlabangle": "90"},
                  "scatter", {}),
    "mlabformat": ({"mlabel": "price", "mlabformat": "%9.1f"},
                   {"mlabel": "price", "mlabformat": "%9.2f"}, "scatter", {}),
    "xvarformat": ({"xvarformat": "%9.2f"}, {"xvarformat": "%9.1f"},
                   "scatter", {}),
    "yvarformat": ({"yvarformat": "%9.2f"}, {"yvarformat": "%9.1f"},
                   "scatter", {}),
    "level": ({"level": "80"}, {"level": "99"}, "lfitci", {}),
    "lpattern": ({"lpattern": "dash"}, {"lpattern": "dot"}, "line", {}),
    "lwidth": ({"lwidth": "vthin"}, {"lwidth": "vthick"}, "line", {}),
    "malpha": ({"malpha": "20"}, {"malpha": "80"}, "scatter", {}),
    "marker": ({"marker": "O"}, {"marker": "T"}, "scatter", {}),
    "mcolor": ({"mcolor": "red"}, {"mcolor": "blue"}, "scatter", {}),
    "mfcolor": ({"mfcolor": "red"}, {"mfcolor": "blue"}, "scatter", {}),
    "mlabcolor": ({**_ML, "mlabcolor": "red"}, {**_ML, "mlabcolor": "blue"},
                  "scatter", {}),
    "mlabel": ({"mlabel": "foreign"}, {"mlabel": "rep78"}, "scatter", {}),
    "mlabgap": ({**_ML, "mlabgap": "tiny"}, {**_ML, "mlabgap": "vlarge"},
                "scatter", {}),
    "mlabposition": ({**_ML, "mlabposition": "3"},
                     {**_ML, "mlabposition": "9"}, "scatter", {}),
    "mlabsize": ({**_ML, "mlabsize": "tiny"}, {**_ML, "mlabsize": "vlarge"},
                 "scatter", {}),
    # Flipped (WP-30 P1.24): mlabvposition() was reported unsupported,
    # which was wrong because twoway draws it per row
    # (mlabvpos_truth.json A).
    # Flipped (WP-30 P1.24, part 2): mlabtextstyle() was reported
    # unsupported, which was wrong because twoway draws the scheme's text
    # box style (mlabtextstyle_truth.json).
    "mlabtextstyle": ({**_ML, "mlabtextstyle": "heading"},
                      {**_ML, "mlabtextstyle": "body"}, "scatter", {}),
    "mlabvposition": ({**_ML, "mlabvposition": "rep78"},
                      {**_ML, "mlabvposition": "foreign"}, "scatter", {}),
    "mlcolor": ({"mlcolor": "navy"}, {"mlcolor": "maroon"}, "scatter", {}),
    "mlwidth": ({"mlwidth": "thick"}, {"mlwidth": "vthin"}, "scatter", {}),
    "msangle": ({"msymbol": "T", "msangle": "0"},
                {"msymbol": "T", "msangle": "45"}, "scatter", {}),
    "msize": ({"msize": "tiny"}, {"msize": "vlarge"}, "scatter", {}),
    "msymbol": ({"msymbol": "O"}, {"msymbol": "T"}, "scatter", {}),
    "n": ({"n": "30"}, {"n": "70"}, "kdensity", {}),
    # ---- the statistical sub-options (WP-18) ----------------------------
    # Flags: present against absent, except stdp, which NAMES the default
    # band (the density trap above), so it is paired against a sibling.
    # mpg has 15 distinct values in _DF, so `discrete' draws 15 unit-width
    # bars where the default bin rule for N=15 draws fewer; stdf and stdr
    # widen and narrow the band; the lowess four each change the smooth
    # (Stata's own smoother, in the renderer since WP-18: statsmodels'
    # lowess had none of these switches, so before it the flag rendered
    # byte-identical and this test failed, which is what it is for).
    "discrete": ({"discrete": "discrete"}, {}, "histogram", {}),
    "stdf": ({"stdf": "stdf"}, {}, "lfitci", {}),
    "stdr": ({"stdr": "stdr"}, {}, "lfitci", {}),
    "stdp": ({"stdp": "stdp"}, {"stdf": "stdf"}, "lfitci", {}),
    "mean": ({"mean": "mean"}, {}, "lowess", {}),
    "noweight": ({"noweight": "noweight"}, {}, "lowess", {}),
    "adjust": ({"adjust": "adjust"}, {}, "lowess", {}),
    "logit": ({"logit": "logit"}, {}, "lowess", {}),
    "range": ({"range": "10 30"}, {"range": "12 28"}, "kdensity", {}),
    "start": ({"start": "8"}, {"start": "11"}, "histogram", {}),
    "width": ({"width": "2"}, {"width": "4"}, "histogram", {}),
    # A lone layer on the second axis is drawn on the one axis twoway
    # draws, styled by the second axis's options (BUGS.md, S3): alone it
    # renders as the first axis does, so the probe gives the graph a
    # second-axis title, which only yaxis(2)/xaxis(2) reads.
    "xaxis": ({"xaxis": "1"}, {"xaxis": "2"}, "line",
              {"xtitle2": "Second"}),
    "yaxis": ({"yaxis": "1"}, {"yaxis": "2"}, "line",
              {"ytitle2": "Second"}),
    # ---- graph-level --------------------------------------------------------
    "aspectratio": ({}, {}, "scatter", ("aspectratio", "0.5", "2")),
    # Flipped (WP-30 P1.20a): two lone bgcolor() pages differing was wrong
    # because twoway paints bgcolor() under the graph region (region_truth.json D26-D29); under graphregion(color(none))
    # the canvas shows.
    "bgcolor": ({}, {}, "scatter", ("bgcolor", "red", "blue",
                                    {"graphregion": "color(none)"})),
    "by": ({}, {}, "scatter", ("by", "foreign", "rep78")),
    "caption": ({}, {}, "scatter", ("caption", "A", "B")),
    # WP-31 D2: the eight edge titles, drawn (test_edge_titles.py).
    # WP-31 D5: scale(), fxsize()/fysize() and the overhangs, drawn
    # (test_sizing.py; sizing_truth.json).
    "scale": ({}, {}, "scatter", ("scale", "1.5", "0.5")),
    "fxsize": ({}, {}, "scatter", ("fxsize", "50", "80")),
    "fysize": ({}, {}, "scatter", ("fysize", "50", "80")),
    "xoverhangs": ({}, {}, "scatter", ("xoverhangs", "xoverhangs", "")),
    "yoverhangs": ({}, {}, "scatter", ("yoverhangs", "yoverhangs", "")),
    "b1title": ({}, {}, "scatter", ("b1title", "A", "B")),
    "b2title": ({}, {}, "scatter", ("b2title", "A", "B")),
    "l1title": ({}, {}, "scatter", ("l1title", "A", "B")),
    "l2title": ({}, {}, "scatter", ("l2title", "A", "B")),
    "r1title": ({}, {}, "scatter", ("r1title", "A", "B")),
    "r2title": ({}, {}, "scatter", ("r2title", "A", "B")),
    "t1title": ({}, {}, "scatter", ("t1title", "A", "B")),
    "t2title": ({}, {}, "scatter", ("t2title", "A", "B")),
    "graphregion": ({}, {}, "scatter", ("graphregion", "color(red)",
                                         "color(blue)")),
    "hover": ({}, {}, "scatter", ("hover", "price", "rep78")),
    # One key: position() alone stays hidden under Stata's rule, so the
    # pair is on/off.
    "legend": ({}, {}, "scatter", ("legend", "on", "off")),
    "note": ({}, {}, "scatter", ("note", "A", "B")),
    "plotbgcolor": ({}, {}, "scatter", ("plotbgcolor", "red", "blue")),
    "plotregion": ({}, {}, "scatter", ("plotregion", "color(red)",
                                        "color(blue)")),
    "scheme": ({}, {}, "scatter", ("scheme", "economist", "s1mono")),
    "subtitle": ({}, {}, "scatter", ("subtitle", "A", "B")),
    "title": ({}, {}, "scatter", ("title", "A", "B")),
    "xlabel": ({}, {}, "scatter", ("xlabel", "2000(1000)4000",
                                    "1800 2400 3000")),
    "xlabel2": ({"xaxis": "2"}, {"xaxis": "2"}, "scatter",
                ("xlabel2", "2000 3000", "2500 3500")),
    "xline": ({}, {}, "scatter", ("xline", "3000", "3500")),
    "xscale": ({}, {}, "scatter", ("xscale", "log", "reverse")),
    "xscale2": ({"xaxis": "2"}, {"xaxis": "2"}, "scatter",
                ("xscale2", "log", "reverse")),
    "xsize": ({}, {}, "scatter", ("xsize", "3", "9")),
    "xtick": ({}, {}, "scatter", ("xtick", "2000 3000", "2500 3500")),
    "xtitle": ({}, {}, "scatter", ("xtitle", "A", "B")),
    "xtitle2": ({"xaxis": "2"}, {"xaxis": "2"}, "scatter",
                ("xtitle2", "A", "B")),
    "ylabel": ({}, {}, "scatter", ("ylabel", "10(10)30", "15 25")),
    "ylabel2": ({"yaxis": "2"}, {"yaxis": "2"}, "scatter",
                ("ylabel2", "15 25", "18 28")),
    # WP-29 P0.5: dash's own spellings of ytick(..., axis(2)) and
    # yline(..., axis(2)) (and the x forms), drawn on the second axis.
    "ytick2": ({"yaxis": "2"}, {"yaxis": "2"}, "scatter",
               ("ytick2", "15 25", "18 28")),
    "yline2": ({"yaxis": "2"}, {"yaxis": "2"}, "scatter",
               ("yline2", "20", "25")),
    "xtick2": ({"xaxis": "2"}, {"xaxis": "2"}, "scatter",
               ("xtick2", "2000 3000", "2500 3500")),
    "xline2": ({"xaxis": "2"}, {"xaxis": "2"}, "scatter",
               ("xline2", "3000", "3500")),
    # Flipped (WP-31 D1): PLOT_VALUES xmlabel/xmtick/ymlabel/ymtick --
    # "named and inert" -- was wrong because twoway draws minor ticks and
    # labels (minor_tick_truth.json); the axis(2) forms are dash's keys for
    # their axis(2) copies (test_minor_ticks.py).
    "xmtick": ({}, {}, "scatter", ("xmtick", "1500 2500", "2000")),
    "xmlabel": ({}, {}, "scatter", ("xmlabel", "1500 2500", "2000")),
    "ymtick": ({}, {}, "scatter", ("ymtick", "15 25", "20")),
    "ymlabel": ({}, {}, "scatter", ("ymlabel", "15 25", "20")),
    "xmtick2": ({"xaxis": "2"}, {"xaxis": "2"}, "scatter",
                ("xmtick2", "2500 3500", "3000")),
    "xmlabel2": ({"xaxis": "2"}, {"xaxis": "2"}, "scatter",
                 ("xmlabel2", "2500 3500", "3000")),
    "ymtick2": ({"yaxis": "2"}, {"yaxis": "2"}, "scatter",
                ("ymtick2", "15 25", "20")),
    "ymlabel2": ({"yaxis": "2"}, {"yaxis": "2"}, "scatter",
                 ("ymlabel2", "15 25", "20")),
    "yline": ({}, {}, "scatter", ("yline", "20", "25")),
    # Flipped (WP-30 P1.10): text() was named and inert (PLOT_VALUES),
    # which was wrong because twoway draws it (added_text_truth.json); the
    # renderer reads the records dash.ado writes for it.
    "text": ({}, {}, "scatter", (
        "added_text",
        [{"at_kind": "text", "at_y": 20, "at_x": 3000, "at_yaxis": 1,
          "at_xaxis": 1, "at_lines": ["hi"], "at_opts": ""}],
        [{"at_kind": "text", "at_y": 25, "at_x": 2500, "at_yaxis": 1,
          "at_xaxis": 1, "at_lines": ["yo"], "at_opts": ""}])),
    # WP-30 P1.10 part 2: ttext() writes the same records (at_kind ttext),
    # its x converted by dash.ado.
    "ttext": ({}, {}, "scatter", (
        "added_text",
        [{"at_kind": "ttext", "at_y": 20, "at_x": 3000, "at_yaxis": 1,
          "at_xaxis": 1, "at_lines": ["hi"], "at_opts": ""}],
        [{"at_kind": "ttext", "at_y": 25, "at_x": 2500, "at_yaxis": 1,
          "at_xaxis": 1, "at_lines": ["yo"], "at_opts": ""}])),
    "yscale": ({}, {}, "scatter", ("yscale", "log", "reverse")),
    "yscale2": ({"yaxis": "2"}, {"yaxis": "2"}, "scatter",
                ("yscale2", "log", "reverse")),
    "ysize": ({}, {}, "scatter", ("ysize", "3", "9")),
    "ytick": ({}, {}, "scatter", ("ytick", "15 25", "18 28")),
    "ytitle": ({}, {}, "scatter", ("ytitle", "A", "B")),
    "ytitle2": ({"yaxis": "2"}, {"yaxis": "2"}, "scatter",
                ("ytitle2", "A", "B")),
    # GAPS2 X2: the colour key's own axis options, drawn on the ColorBar.
    "zlabel": (dict(_CV), dict(_CV), "scatter",
               ("zlabel", "4000(4000)16000", "#3")),
    "zscale": (dict(_CV), dict(_CV), "scatter", ("zscale", "log", "reverse")),
    "ztitle": (dict(_CV), dict(_CV), "scatter", ("ztitle", "A", "B")),
    # WP-42 AX-12: the z tick family, drawn on the key cell's axis.
    "ztick": (dict(_CV), dict(_CV), "scatter",
              ("ztick", "2500 7500", "12500")),
    "zmlabel": (dict(_CV), dict(_CV), "scatter",
                ("zmlabel", "7500", "12500")),
    "zmtick": (dict(_CV), dict(_CV), "scatter",
               ("zmtick", "2500(5000)17500", "1000")),
    # WP-31 H2t: dash's own data table, drawn under the figure
    # (test_data_table.py); "" is no table.
    "table": ({}, {}, "scatter", ("table", "rows(5) open", "")),
}


def _live_pair(opt):
    """``(popts_a, gopts_a, popts_b, gopts_b, ptype)`` for one live option."""
    pa, pb, ptype, g = LIVE_VALUES[opt]
    if isinstance(g, tuple):
        key, a, b, *extra = g
        more = dict(extra[0]) if extra else {}
        return dict(pa), {**more, key: a}, dict(pb), {**more, key: b}, ptype
    return dict(pa), dict(g), dict(pb), dict(g), ptype


def _plot_live():
    return sorted(set(_declared_plot()) - set(_plot_pending()) - ALIASES
                  - set(NOT_IN_FILE) - set(REFUSED) - set(_declared_graph()))


def _graph_live():
    return sorted(set(_declared_graph()) - set(_graph_pending()) - ALIASES
                  - set(NOT_IN_FILE) - set(REFUSED))


class TestEveryDeclaredOptionIsClassified:
    def test_the_syntax_blocks_were_actually_found(self):
        """Guards the guard: the syntax-block scanner still finds dash.ado's
        declarations, so the classification below cannot pass on
        nothing."""
        # Exact, measured 24sep2026: the plot syntax block declares 160
        # (165 since GAPS2 X2 declared colorlevels(), colorvarminmax and
        # the three z options; the graph block 68 with the z options)
        # options (156 before the S3 batch declared acolor(), alcolor(),
        # alwidth() and alpattern()) and the graph block 65 (replace,
        # WP-27).  The `>= 130'/`>= 60' floors let a
        # syntax block shrink by twenty options -- silently un-classifying
        # them -- and still pass.
        # Flipped (WP-29 P0.5): 169 and 72, with ytick2(), xtick2(),
        # yline2() and xline2() declared in both blocks.
        # 169 -> 171: P1.5 xvarformat() and yvarformat() declared
        # Flipped (WP-30 P1.14a): 171 -> 177: astyle(), alstyle(),
        # bstyle(), blstyle(), clstyle() and p() declared.
        # 177 -> 180: P1.14b dstyle dlstyle bmlinestyle declared and named
        # 180 -> 181: P1.8a cmissings() declared
        # 181 -> 183: P1.8b recastas() and type() declared
        # 183 -> 190 and 72 -> 79: P1.6 the seven time-axis options
        # declared in both blocks; 190 -> 195 and 79 -> 84: part 2's five
        # axis-2 forms
        # 195 -> 196 and 84 -> 85: P1.10 ttext declared
        # 196 -> 199: C1 mangle barbsize headlabel declared; 199 -> 200: C2
        # mwidth declared
        # 200 -> 201: A4 mlalign declared
        # 201 -> 209: C4 atobs estopts predopts estcmd fitplot ciplot
        # smoothplot nofit declared; 209 -> 215: C5 gap baroffset area
        # boundary droplines nodropbase declared
        # 215 -> 227 and 85 -> 88: C8b colorstart colorend colorrule
        # colorfillonly colorformissing colorkeysrange colorkeysreverse
        # colorallowmultiple colorotherlabel, and clegend plegend pcycle in
        # both blocks, declared
        # 227 -> 236: B5b the nine dot options declared
        # 236 -> 240 and 88 -> 92: D1 axis(2) minor forms xmlabel2
        # ymlabel2 xmtick2 ymtick2 declared in both blocks
        # 92 -> 94: H2t table and table2() declared in the graph block (the
        # plot block reads them through _dash_label_split)
        # 240 -> 243 and 94 -> 97: AX-12 ztick zmlabel zmtick declared in
        # both blocks (the z tick family drawn)
        assert len(_declared_plot()) == 243, len(_declared_plot())
        assert len(_declared_graph()) == 97, len(_declared_graph())

    def test_every_declared_option_is_classified(self):
        """Pending, alias, route, or live -- a declared option with no
        classification is one the next maintainer must decide about."""
        declared = set(_declared_plot()) | set(_declared_graph())
        unclassified = sorted(declared - set(_plot_pending())
                              - set(_graph_pending()) - ALIASES
                              - set(NOT_IN_FILE) - set(LIVE_VALUES)
                              - set(REFUSED))
        assert not unclassified, (
            f"dash.ado declares {unclassified} and nothing here says whether "
            f"each is honoured (add LIVE_VALUES) or reported (add it to a "
            f"_dash_pending block and PLOT_VALUES)")

    def test_no_option_is_both_pending_and_live(self):
        """A structural guard over dash.ado's text and this file's tables,
        deliberately: no option is both named as ignored and expected to
        work.  For density -- the default, so a render cannot tell --
        this and test_a_histogram_y_axis_flag_is_never_reported_unsupported
        are the text-level half of SO-97."""
        both = sorted(set(LIVE_VALUES)
                      & (set(_plot_pending()) | set(_graph_pending())))
        assert not both, f"reported as ignored AND expected to work: {both}"

    def test_every_live_option_is_still_declared(self):
        """Table hygiene, deliberately over text: LIVE_VALUES names only
        options dash.ado still declares, so the render-diff tests driven by
        it are not probing options that no longer exist."""
        declared = set(_declared_plot()) | set(_declared_graph())
        gone = sorted(set(LIVE_VALUES) - declared)
        assert not gone, f"LIVE_VALUES names options dash.ado no longer declares: {gone}"


@pytest.mark.parametrize("opt", _plot_live())
def test_a_plot_option_not_reported_unsupported_really_works(tmp_path, opt):
    pa, ga, pb, gb, ptype = _live_pair(opt)
    first = _render(tmp_path, ptype, pa, ga, f"live_{opt}_a")
    second = _render(tmp_path, ptype, pb, gb, f"live_{opt}_b")
    assert first != second, (
        f"dash accepts plot-level {opt}() without naming it in the "
        f"ignored-option note, but {pa} and {pb} render byte-identical "
        f"dashboards -- it is silently dropped (or the probe values collide)")


@pytest.mark.parametrize("opt", _graph_live())
def test_a_graph_option_not_reported_unsupported_really_works(tmp_path, opt):
    pa, ga, pb, gb, ptype = _live_pair(opt)
    first = _render(tmp_path, ptype, pa, ga, f"glive_{opt}_a")
    second = _render(tmp_path, ptype, pb, gb, f"glive_{opt}_b")
    assert first != second, (
        f"dash accepts graph-level {opt}() without naming it in the "
        f"ignored-option note, but {ga} and {gb} render byte-identical "
        f"dashboards -- it is silently dropped (or the probe values collide)")


# ---------------------------------------------------------------------------
# The two route options, pinned by reading the ado, since no rendering can
# see them.  nodraw is the third: honoured at the browser-launch decision,
# so it must NOT be on the pending list -- it was, and the note said
# "ignoring unsupported option(s): nodraw()" for an option it had applied.
# ---------------------------------------------------------------------------

def _ado_program(name):
    with open(_ADO, encoding="utf-8") as fh:
        # With its stages put back in place (ARCH-2).
        return ado_reads.inlined(fh.read(), name)


def test_nodraw_is_never_reported_unsupported():
    assert "nodraw" not in _plot_pending() and "nodraw" not in _graph_pending(), (
        "dash.ado honours nodraw at the browser-launch decision and must not "
        "name it in the ignoring-unsupported note")


def test_nodraw_is_still_read_by_the_launch_decision():
    assert '"nodraw":"nodraw"' in _ado_program("_dash_browser_wanted"), (
        "the browser-launch decision no longer reads the graph's nodraw")


def test_saving_is_still_extracted_by_the_immediate_render():
    assert '_dash_json_get_str(st_local("json_spec"), "saving"' in \
        _ado_program("_dash_render_immediate")
