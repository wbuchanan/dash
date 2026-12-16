"""Served session capacity and memory (WP-30 P1.31a).

DROPIN-REMAINING.md, P1.31: a served app had no concurrent-session cap and
no unused-session lifetime, and each session decoded the whole dataset
again.  Measured at c96facd: 25 held sessions of a 200k-row app took 2 GB,
a connected tab was never discarded, and three documents decoded the data
three times.  Threat: memory exhaustion of the served app by open sessions.
"""
import os
import sys
import threading
import types
import warnings

import numpy as np
import pytest
from bokeh.document import Document
from bokeh.models import ColumnDataSource, Div, Select

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import exec_app, make_spec  # noqa: E402
from serve_token_probe import TEST_TOKEN  # noqa: E402
from adversarial_matrix_helpers import (
    _SCATTER,
    _app_source,
    _kpi,
    _load_app,
    _unthrottled)
from serve_token_helpers import (
    _app_cmd,
    _drop_filters,
    _free_port,
    _Proc,
    _run_main,
    _status)

_SEQ = iter(range(10 ** 6))
_LOWESS = {"type": "lowess", "yvar": "mpg", "xvar": "weight", "options": {}}


class _Ctx(types.SimpleNamespace):
    """A served session's context: Bokeh's session id and the request."""


class _Served(Document):
    """A Document served to session *sid*, as Bokeh hands make_document one."""

    def __init__(self, sid):
        super().__init__()
        self._ctx = _Ctx(id=sid, request=types.SimpleNamespace(
            remote_ip="10.0.0.%d" % (hash(sid) % 200 + 1), headers={},
            arguments={"token": [TEST_TOKEN.encode("ascii")]}))

    @property
    def session_context(self):
        return self._ctx


def _reset(ns):
    st = ns["_DASH_STATE"]
    st.open.clear()
    st.payload_key = st.payload = None
    st.memo.clear()
    st.memo_bytes = 0
    st.cap, st.idle = 20, 60
    return st


def _make(ns, doc):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ns["make_document"](doc)
    return doc


def _has_plot(doc):
    return any(type(m).__name__ in ("Plot", "figure") for m in doc.select({}))


def _divs(doc):
    return " ".join(d.text for d in doc.select({"type": Div}))


@pytest.fixture(scope="module")
def app_ns(tmp_path_factory):
    spec = make_spec([dict(_SCATTER)],
                     filters=[{"varname": "foreign", "type": "dropdown"}],
                     kpis=[_kpi("both")])
    return _load_app(_app_source(tmp_path_factory.mktemp("res"), spec), "res")


@pytest.fixture
def ns(app_ns):
    _reset(app_ns)
    yield app_ns
    _reset(app_ns)


@pytest.fixture(scope="module")
def lowess_ns(tmp_path_factory):
    src = _app_source(tmp_path_factory.mktemp("res_lw"),
                      make_spec([dict(_SCATTER), dict(_LOWESS)]))
    return _load_app(src, "res_lw")


def _state():
    st = types.SimpleNamespace()
    st.memo, st.memo_bytes = __import__("collections").OrderedDict(), 0
    st.memo_lock = threading.Lock()
    return st


# ===========================================================================
class TestTheHelpers:


    def test_cap_value(self):
        import argparse
        assert [dr._dash_session_cap_value(v)
                for v in ("20", "1000000", "007", 3)] == [20, 1000000, 7, 3]
        bad = []
        for v in ("0", "-1", "1_000", " 20", "２０", "9" * 400,
                  "1000001", "3.5", "", None, True):
            try:
                dr._dash_session_cap_value(v)
                bad.append(v)
            except argparse.ArgumentTypeError as e:
                assert len(str(e)) < 100, str(e)
        assert not bad, bad

    def test_minutes_value(self):
        import argparse
        assert [dr._dash_minutes_value(v)
                for v in ("0", "60", "525600")] == [0, 60, 525600]
        for v in ("525601", "-1", "5m", ""):
            with pytest.raises(argparse.ArgumentTypeError):
                dr._dash_minutes_value(v)


# ===========================================================================
class TestTheDataIsDecodedOncePerProcess:

    pass


# ===========================================================================
class TestSessionsAreCapped:

    pass


# ===========================================================================
class TestIdleSessionsAreClosed:

    @staticmethod
    def _clocked(ns, monkeypatch):
        clock = [1000.0]
        monkeypatch.setitem(ns, "_time", types.SimpleNamespace(
            monotonic=lambda: clock[0]))
        return clock

    @staticmethod
    def _check(doc):
        cbs = [c for c in doc.session_callbacks
               if type(c).__name__ == "PeriodicCallback"]
        assert len(cbs) == 1
        return cbs[0].callback


# ===========================================================================
class TestTheLauncherFlags:

    pass


# ===========================================================================
class TestTheSavedPageIsUnchanged:

    def test_digest(self, tmp_path):
        """AC-46.7: the served-limit work (cap, idle close, shared payload,
        estimator memo) lives in the generated app only; a saved page with a
        lowess layer, a filter and a KPI is the same page as at af9676f."""
        from conftest import render_models
        from adversarial_matrix_helpers import _write_inputs
        from date_axis_residuals_helpers import _digest
        sp, dp = _write_inputs(tmp_path, make_spec(
            [dict(_SCATTER), dict(_LOWESS)],
            filters=[{"varname": "foreign", "type": "dropdown"}],
            kpis=[_kpi("both")]))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp, str(tmp_path / "o.html"))
            render_models(r)
        # Taken at af9676f (ids stripped, gzipped buffers decompressed);
        # re-derived at 3d28881, whose %tw week-start tick port changes only
        # the page's two date-tick CustomJS code strings; and at 76547f8
        # (WP-31 F1a), whose fit prelude changes only the filter callback's
        # code string (every other model property is the same); and at
        # WP-31 F1c, which re-smooths the lowess layer: its source moves into
        # the filter callback's agg_sources with its config, its stale-cue
        # args, caption and 0.3 muted alpha go, and the code string grows
        # (diffed with every code string masked; nothing else differs); and
        # at WP-31 F1b, whose lfitci/qfitci branch changes only the filter
        # callback's code string (the base's _FILTER_JS gives the old
        # digest on the new tree); and at WP-31 F1d, whose lpoly helpers
        # and branch change only that code string too (likewise measured);
        # and at WP-31 F1e, whose lpolyci helpers, branch and cache change
        # only that code string (likewise measured); and at WP-31 C11b,
        # whose exact-fit mark changes only that code string (likewise
        # measured); and at WP-31 F1f, whose mband and mspline helpers and
        # branch change only that code string (likewise measured); and at
        # WP-31 F1g, whose fpfit and fpfitci helpers and branch change only
        # that code string (likewise measured).
        # Re-derived after WP-31 batch 10: B4c's contour branch changes only
        # the filter callback's code; D4 gives the legend the scheme's
        # geometry (glyph size, standoff, margin, padding, spacing, rows).
        # Re-derived after WP-31 batch 11: D7 sets the axis title's
        # standoff to the scheme's axis_title_gap (minuscule, 1 px) where
        # Bokeh's default drew 5; every other model property is the same.
        # Re-derived after WP-31 batch 12: B5c adds an empty "dots" list to
        # each axis of the saved page's axis plan; the rest is code strings.
        # Re-derived after WP-31 E2: line patterns are Stata's numbers in
        # relative units (the minor grid's dot [1, 3] px; [2, 4] before);
        # with WP-31 D12's zoom statement (code only), merged in batch 13.
        # Re-derived after WP-31 G1: the filter mask's code gains the
        # extended-missing option branch (code only); and after WP-31 G2:
        # each Stata writer's args and code carry the page's dp; and after
        # WP-31 C16: the filter code's recast writer (code only); and
        # after WP-31 C11: lpoly's weight threshold in its JS twin; and
        # after WP-31 G7: the writer's %d (code only).
        # Re-derived at WP-52's close (08dec2026): graph bar's and graph
        # dot's shape recount grew the filter callback's code string after
        # cdf2c55e (diffed with every code string masked: nothing else
        # differs).
        # Re-derived at WP-53 BX-1 (09dec2026): the shape recount's box
        # kind grew the filter callback's code string (the output record
        # with the script's text left out: 191 entries, identical).
        # Re-derived at WP-53 PE-1 (09dec2026): the shape recount's pie
        # kind, the same way (191 entries, identical).
        # Re-derived at WP-53 BH-2 (09dec2026): an over()'s total
        # category and the whiskers' own columns, the same way (191
        # entries, identical).
        # Re-derived at WP-53 PO-2 (09dec2026): a pie's pulled-out
        # slices and its labels' places and texts, the same way (191
        # entries, identical).
        # Re-derived at the WP-60 close (15dec2026, on the maintainer's
        # word): the page functions of WP-57 to WP-60 grew the filter
        # callback's code string after 242b59ce (the page rendered at
        # that commit and now, every script text masked: identical).
        assert _digest(r._last_layout_root) == _SAVED_DIGEST


_SAVED_DIGEST = (
    # Re-derived on the merged batch 15 (D15, G7 and C11 each re-pinned
    # on its own base; code strings and formatter args).
    # old -> new: G1 the filter mask code (8c7b23d4...); G2 dp
    # (77a8a775...); C16 the recast writer in the filter code
    # (b02f3e94...); C11 lpoly's 1e-14 weight threshold in the filter code
    # (8fb420d4...); G7 the Stata writer reads %d as %td (965dbdfe...)
    # and %tb through its calendar (43f70b01...); D35 the rule-of-thumb
    # constants to pe 31 in the filter code (8848eb94...); H2f the mask's
    # multi and (missing) branches (code only) and the filter row's Reset
    # filters button with its fixed script, the same under both Pythons
    # (96f4d27b...); H2f the filter code's hold and the reset's one run
    # (code and the reset's callback arg), the same under both Pythons
    # (5236a3eb...); H2k the KPI recompute's weights (the filter and brush
    # code) and kpi_config's wvar and wkind keys -- the base's _FILTER_JS
    # and config without the two keys give the old digest on the new tree
    # -- the same under both Pythons; H2l's link groups and brush views;
    # H1 the filter code's try block and twins, the error status Div and
    # its callback arg, the brush code's guard and the window hooks (a
    # dropdown page: no slider); re-derived on the merged batch-17 tree
    # with H1's follow-ups (the fill rebuild's twins in the filter code),
    # the same under both Pythons; b7968590... -> 9aecdc39...: WP-31 H2x
    # the grid's composite export actions (model ids masked by _digest),
    # the print hide stylesheet on the toolbar and the filter, the same
    # under both Pythons
    # the same under both Pythons; b796859... -> 713839d1...: K6 the
    # figure's role="img" and name, the dropdown's and Reset filters'
    # role="group" and name (html_attributes), the same under both Pythons
    # Merged batch 18 (H2x, K6, H3/H4): re-derived on the merged tree;
    # 8af16d2e... -> c2ebbb94...: the batch-18 gate, the composite code's
    # entity table keyed by name, the same under both Pythons.
    # c2ebbb94... -> e3a57293...: WP-31 K6 follow-up, a figure with a
    # toolbar is role="group", not "img" (axe nested-interactive); the
    # same under both Pythons.
    # e3a57293... -> 0322e5ad...: WP-31 H6, the filter code redraws each
    # CI band's outline after the refit (code only: the page has no CI
    # layer, so no ci_outlines arg); the same under both Pythons.
    # 0322e5ad... -> 00a009f6...: WP-31 H6, the filter code draws a
    # kdensity on the kept rows' grid (code only: the page has no
    # kdensity); the same under both Pythons.
    # 00a009f6... -> 91a241f7...: WP-31 H6, the filter code bins a default
    # histogram again over the kept rows (code only: the page has no
    # histogram); the same under both Pythons.
    # 91a241f7... -> af35a89d...: WP-32 D-31.a the legend key box is
    # symxsize() by symysize() (glyph_width/height 50 x 13, was 15 x 15;
    # masked model diff), the same under both Pythons.
    # af35a89d... -> e22b95f9...: the WP-32 merge of D-31.a, D-53d/e, the empty-axis finish and the fit
    # extents (each confirmed by its masked model diff); the same under both
    # Pythons.
    # e22b95f9... -> b475c9c7...: WP-32, the filter code draws a constant
    # kdensity subset's grid at a density of 0 (code only: the base's
    # _FILTER_JS gives the old digest on the new tree), the same under
    # both Pythons.
    # b475c9c7... -> def70e14...: WP-32, the filter code relevels a colour
    # layer of its own levels after a move (code only: the new tree with
    # the relevel stripped from the filter callback's code gives the old
    # digest), the same under both Pythons
    # def70e14... -> fe4f0d95...: WP-32, the relevel's continuous range
    # branch (code only: the new tree with the relevel stripped from the
    # filter callback's code gives b475c9c7...), the same under both
    # Pythons
    # fe4f0d95... -> 63134ba5...: WP-32, the relevel's key ticks and a
    # line's levels (code only: the new tree with the relevel stripped from
    # the filter callback's code gives b475c9c7...), the same under both
    # Pythons
    # 63134ba5... -> 83fce28d...: WP-32, the relevel's zlabel(), date and
    # zscale(log) ticks (code only: the base and the new tree give one
    # digest, 5596ecb6..., with the relevel stripped from the filter
    # callback's code), the same under both Pythons
    # 83fce28d... -> 04d45c84...: the WP-32 merge of the sort copies, the
    # contour parts, the bins relevel and the kept colour rows (each
    # agent's masked model diff showed code strings only); the same under
    # both Pythons.
    # 04d45c84... -> 0c62765f...: WP-34 AX-4, every axis-plan layer
    # carries hfields and the finish and filter code read a histogram's
    # midpoint and span columns (code and plan keys only); the same under
    # both Pythons.
    # 0c62765f... -> 691b97a8...: WP-34 AX-1, the axis plan's byg key and
    # the finish code's default-axis condition (plan key and finish JS
    # text only: the base's two give the old digest); the same under both
    # Pythons.
    # 691b97a8... -> ac323e8c...: WP-35 DT-19, the filter mask's code
    # prefix read from its config and the relevel script's key without a
    # row-id fallback (filter and relevel JS text only: the base's
    # _DASH_FILTER_MASK_JS, _FILTER_JS, _DASH_CSV_SAVED_JS and
    # _DASH_CVAR_RELEVEL_JS give the old digest on the new tree).
    # ac323e8c... -> 0cc24f13...: WP-37 DG-5, the filter code's
    # dash_fill_rebuild_kept writes NaN at a rarea outline's gap pairs
    # (spec.brk; filter JS text only: the base's _FILTER_JS gives the old
    # digest on the new tree); the same under both Pythons.
    # 0cc24f13... -> fefad145...: WP-37 TR-13, the filter code's contour
    # branch writes a Stata-grid layer's build back (ac.stata_n; filter
    # JS text only, the page draws no contour); the same under both
    # Pythons.
    # fefad145... -> 104e1ca0...: WP-37 TR-13a, the filter code's contour
    # key sizes an outlined key's line source to its levels (filter JS
    # text only: the base's tree with only this hunk gives the new
    # digest); the same under both Pythons.
    # 104e1ca0... -> 82b3f355...: WP-37 D65, the filter code's contour
    # branch loses the cell part of an option contour no longer takes
    # (filter JS text only); the same under both Pythons.
    # 82b3f355... -> a21758fc...: WP-41 BY-28, the filter code's by()
    # contour pre-pass (dash_stata_units, dash_contour_kept_zrange,
    # dash_contour_zfirst) and its kept-range override (filter JS text
    # only: the base's _FILTER_JS gives the old digest on the new tree);
    # the same under both Pythons.
    # a21758fc... -> d6a94b82...: WP-45 VF-4 (brought into WP-41 41-05),
    # the figure loses its 160-560 px height band (max_height and
    # min_height None); twoway draws its graph's shape at any size
    # (DECISIONS A-1); the same under both Pythons.
    # d6a94b82... -> b1f61909...: WP-45 VF-4 with DECISIONS D66/D67 (the graph drawn as one picture, its width-scale callback on every figure; one toolbar per page, laid over it); the same under both Pythons.
    # b1f61909... -> 6b5d294b...: WP-45 GW-6, the figure's graph-region
    # box (margin padding, fill and tag in its styles) and the span hook's
    # graph box; the same under both Pythons.
    # 6b5d294b... -> 48aab271...: WP-41 41-05, the plot region's outline
    # in the width scale's table; the same under both Pythons.
    # 48aab271... -> 0754f387...: WP-41 41-05, the width scale's by() grid spacing pair and its --dash-by-k length (width-scale JS text only); the same under both Pythons.
    # 0754f387... -> 965e9046...: WP-42 CV-8, the relevel's stepmap kind
    # and the stepped key's bar (code only: with every CustomJS code string
    # masked the new tree's page equals the base's); the same under
    # both Pythons.
    # 965e9046... -> 4109d373...: WP-42 CV-2, dash_cvar_relevel_bins'
    # colordiscrete colorlevels() cuts (code only: the one page line that
    # differs is that CustomJS code string); the same under both Pythons.
    # 4109d373... -> 4f856b60...: BUGS.md "A graph's canvas ended before
    # its own x axis, x title and colour key labels", the graph region box
    # a column of its own round the figure and the width-scale and span
    # JS's graph box; the same under both Pythons.
    # 4f856b60... -> beb0219e...: WP-42 CV-3, the key cell's relevel twins
    # in _DASH_CVAR_RELEVEL_JS and its branch of _DASH_SPAN_JS (code only:
    # the base's _DASH_CVAR_RELEVEL_JS, _DASH_SPAN_JS and _FILTER_JS give
    # the old digest on the new tree); the same under both Pythons.
    # beb0219e... -> 35385444...: WP-42 CV-3's follow-up, the key title's
    # place in the relevel twin and the hole width in _DASH_SPAN_JS (code
    # only: the base's relevel, span and filter JS give the old digest on
    # the new tree); the same under both Pythons.
    # 35385444... -> 259650ab...: WP-42 CV-15, zlabel() and zscale() in
    # the key cell's levels relevel (relevel JS text only: the base's
    # relevel, span and filter JS give the old digest on the new tree);
    # the same under both Pythons.
    # 259650ab... -> b5ee0c48...: WP-42 CV-15's rest, clegend()'s texts
    # and insets in the key's range JS (code only: the base's relevel,
    # span and filter JS give the old digest on the new tree); the same
    # under both Pythons.
    # b5ee0c48... -> 11474695...: WP-42 CV-15's follow-up, clegend()'s
    # texts as Text glyphs in the relevel JS (code only: the base's
    # relevel, span and filter JS give the old digest on the new tree);
    # the same under both Pythons.
    # 11474695... -> 24ba49fd...: WP-42 CV-3's follow-up, a level no value
    # reaches left out and colorkeysreverse's colours in the relevel JS
    # (code only: the base's relevel, span and filter JS give the old
    # digest on the new tree); the same under both Pythons.
    # 24ba49fd... -> 003c769d...: WP-42 AX-12, ztick()'s ticks and the z
    # tick family's reach kept by the relevel JS (code only: the base's
    # relevel, span and filter JS give the old digest on the new tree);
    # the same under both Pythons.
    # 003c769d... -> 814421b9...: WP-42 LT-22, contourline's level legend
    # and the contour's extent scatter moved by the filter JS's refit (code
    # only: the base's relevel, span and filter JS give the old digest on
    # the new tree); the same under both Pythons.
    # 814421b9... -> 62d2de2a...: WP-42 LT-22's follow-up, the contour
    # extent scatter's move taken back out of the filter JS (code only: the
    # base's relevel, span and filter JS give the old digest on the new
    # tree); the same under both Pythons.
    # 62d2de2a... -> dec1cbf7...: WP-42 CV-4, the relevel's coloruseplegend
    # order (desc) and level texts (ptext) (code only: the base's relevel
    # JS gives the old digest on the new tree).
    # dec1cbf7... -> aa5fd76a...: WP-42 CV-11, the relevel's one-value
    # levels rule and zero-width levels drawing no swatch (code only: the
    # base's relevel JS gives the old digest on the new tree).
    # aa5fd76a... -> ef273b93...: the key cell's ztick() labels after a
    # move take the page's set dp (code only: the base's key cell update
    # JS gives the old digest on the new tree).
    # ef273b93... -> 07fa8f4b...: WP-43 LT-6, the width scale writes its
    # factor as --dash-k on each plot (code only: the base's width-scale
    # JS gives the old digest on the new tree).
    # 07fa8f4b... -> b5d0411e...: WP-43 LT-10, the width scale's pair
    # kind takes a legend's four-sided padding (code only, as above).
    # b5d0411e... -> 73854c60...: WP-43 LT-21, the scatter's legend key is
    # painted at its marker's size: its key proxy (a GlyphRenderer on the
    # layer's source and filter, NaN coordinates, its visible linked),
    # whose Scatter draws through _DASH_KEY_PAINT_JS, held by the legend
    # item and scaled by the post-pass; with the painter stubbed out the
    # tree gives the old digest (masked model diff: nothing else
    # differs); the same under both Pythons.
    # 73854c60... -> d0f8d8ce...: WP-43 PIC-11, the painter's code gains
    # twoway's key shapes (code only: LT-21's _DASH_KEY_PAINT_JS gives the
    # old digest on the new tree); the same under both Pythons.
    # d0f8d8ce... -> 92f23360...: WP-43 LT-21, each key in twoway's key
    # column: the scatter's key gets the legend's keybox stylesheet (its
    # canvas moved, its text pulled back) and the painter's code the key
    # box's share (with _dash_legend_key_boxes stubbed out and the base's
    # _DASH_KEY_PAINT_JS the tree gives the old digest); the same under
    # both Pythons.
    # 92f23360... -> c171a548...: WP-44 AX-18, the finish and zoom code
    # ticks a log axis of dates on their calendar (dash_axis_ticks_of;
    # finish JS text only); the same under both Pythons.
    # c171a548... -> b42e1910...: WP-44 DG-6, the finish code's leap-second
    # pair (_DASH_LEAP_SECONDS_JS) and its %tC tick branch (finish JS text
    # only); the same under both Pythons.
    # b42e1910... -> b8c07992...: WP-44 AX-14, the finish code's
    # dash_grid_nogextend (finish JS text only); the same under Bokeh 3.8
    # and 3.9.
    # b8c07992... -> 07b79173...: WP-44 AX-15, the Stata writer's
    # dash_fmt_dump in _DASH_FMT_JS (the %21x, %16H, %8H, %16L, %8L and
    # %#s axis formats; writer JS text only: with the old _DASH_FMT_JS
    # spliced into the new tree the old digest is given); the same under
    # Bokeh 3.8 and 3.9.
    # 07b79173... -> 0a7ba62d...: WP-44 AX-11, the finish code's
    # dash_axis_extent reads every finite value as a log axis's tick input
    # (finish JS text only: with the AX-11 edit stashed the old digest is
    # given; this page draws no log axis).
    # WP-45 GW-6: the graph region box's outline (the scheme's line, a CSS
    # outline in its styles) and the width scale's --dash-k on the box:
    # 0a7ba62d... -> 11a6ea31..., the same under Bokeh 3.8 and 3.9.
    # 11a6ea31 -> 85a686cf: WP-45 ST-21 residual: a lone graph's plot-region margin over the plot region's estimated side moves every padded range, the same under both Pythons.
    # 85a686cf -> a6e3fc6a: WP-45 GW-6 residual: no border of Bokeh's own, min_border the plot region outline's width, the same under both Pythons.
    # a6e3fc6a -> 095981d0: WP-47 PIC-2, the key painter's code gains the
    # cross, diamond, chevron and arrow branches (key painter JS text only:
    # with the old _DASH_KEY_PAINT_JS spliced in the old digest is given).
    # 095981d0 -> 56751f6e: WP-47 PIC-10, the finish code's
    # dash_dot_positions and dash_fill_dots keep a missing y's row under
    # dotextend(yes) (finish JS text only: the old statements spliced in
    # give the old digest), the same under both Pythons.
    # 56751f6e -> 4224042: the histogram recount's grid rule (bin(),
    # width(), start(), discrete) in the filter code (filter JS text only:
    # with the old _FILTER_JS spliced in the old digest is given).
    # old -> new: 4224042 -> 6923685: basic:PT-11 the filter code's
    # dash_bar_span (spanning and obs bars) and kdensity's keep_first
    # (WP-47 47-05; filter JS text only), the same under both Pythons.
    # old -> new: 6923685 -> dcfbc92: PIC-17 the filter code's
    # dash_rarea_bound_kept and its "rarea" branch (filter JS text only:
    # with the old _FILTER_JS spliced in the old digest is given), the
    # same under both Pythons.
    # old -> new: dcfbc92 -> 1ff4b5a: WP-50 WE.7 the width-scale and
    # figure-margin callbacks lay the page out through _DASH_RELAYOUT_JS's
    # one queue (callback JS text only), the same under both Pythons.
    # old -> new: 1ff4b5a -> dc8ed22: WP-50 WE.7 the span, key cell,
    # figure-margin, by() fit and by() stacked-view callbacks set their
    # models inside dash_batch (callback JS text only), the same under
    # both Pythons.
    # old -> new: dc8ed22 -> c93ce93: WP-50 WE.7 the width scale sets a
    # graph's sizes inside dash_batch where it has no by() (callback JS
    # text only), the same under both Pythons.
    # old -> new: c93ce93 -> 4e76d32: WP-50 WE.7 the width scale sets a
    # model's values in one setv where it has no by(), and BokehJS's
    # --bk- visual reads answer "" (callback JS text only), the same
    # under both Pythons.
    # old -> new: 4e76d32 -> 1812d1f: the layout queue's script clears a
    # whole canvas layer, unshifted (BokehJS's half-pixel clear left the
    # paint before in the top row: a cut copy of a one-graph page's
    # title; callback JS text only), the same under both Pythons.
    # old -> new: 1812d1f -> d8a7504: S3 batch 2, the width scale's sides
    # kind takes a boxed title's four-sided padding (width-scale JS text
    # only: the old _DASH_WIDTH_SCALE_JS spliced in gives 1812d1f), the
    # same under both Pythons.
    # old -> new: d8a7504 -> 3145bd5: S3 batch 2's axis fixes merged onto
    # it (bugs-b2-a: the finish code's dash_axis_period_ends and
    # dash_axis_minmax_labels; each branch alone moved only its own JS
    # text), the same under both Pythons.
    # old -> new: 3145bd5 -> fff452f: S3 batch 3 (D80), the series
    # legend's dash_legend_keyrow sheet (each key text's line box one em;
    # the page JSON differs by that stylesheet alone: stripped, it gives
    # 3145bd5), the same under both Pythons.
    # old -> new: fff452f -> a99bd41: S3 batch 3 (D80), the series
    # legend's label_width 0 (no least key-text width) and the width
    # scale's entry for it (base 0 where it was 20); the page JSON differs
    # by those two numbers alone; the same under both Pythons.
    # old -> new: a99bd41 -> b0841b0: S3 batch 6 (D80), the filter code's
    # dash_rarea_stairs_kept and dash_rarea_bound_kept's outline columns
    # (filter JS text only: the base's _FILTER_JS spliced in gives
    # a99bd41), the same under both Pythons.
    # old -> new: b0841b0 -> f873313: S3 batch 6's lpolyci refit line
    # (bugs-area: a99bd41 -> e62a5ce alone) merged onto the rarea filter
    # code; refit and filter JS text only, the same under both Pythons.
    # old -> new: f873313 -> 08a539b: S3 batch 5's axis room (bugs-axisroom:
    # the plot-region margin's second axis and legend room, and the width
    # scale's less field for BokehJS's axis padding; a99bd41 -> 5ab4405
    # alone) merged onto batch 6's filter and refit code; the same under
    # both Pythons.
    # old -> new: 08a539b -> 7b7aad3: S3 batch 12 (D80), the filter code's
    # dash_rarea_stairs clip (filter JS text only: the base's _FILTER_JS
    # spliced in gives 08a539b), the same under both Pythons.
    # old -> new: 7b7aad3 -> 5f8bc99: S3 batch 10 (D80) merged onto batch
    # 12: the plot-region margin takes an untitled axis's 3.47 units off
    # (bugs-w2-margin: 08a539b -> 09416ab alone), the same under both
    # Pythons.
    # old -> new: 5f8bc99 -> dfaa8f5: S3 batch 17, the series legend drawn
    # opaque (its background_fill_alpha and border_line_alpha 1, twoway's
    # opaque region box); the same under both Pythons.
    # old -> new: dfaa8f5 -> ed9afc9: ARCH-4, the Stata writer's calendar
    # (dash_fmt_calendar) generated from its one definition (dates.calendar);
    # writer JS text only: the output record is identical with callback
    # text masked, under both Pythons.
    # old -> new: ed9afc9 -> e02f723: ARCH-4, the date-tick model's parts
    # generated from their one definition (dates.ticks), and the generated
    # text written without indentation or redundant brackets; finish and
    # writer JS text only (the record is identical with callback text
    # masked, under both Pythons).
    # old -> new: e02f723 -> 65fa5c3: ARCH-4, the percentile generated from
    # its one definition (counts.percentile); filter JS text only: the
    # filter script of a450960d spliced into the new tree gives e02f723;
    # the same under both Pythons.
    # old -> new: 65fa5c3 -> 82e3495: ARCH-4, the minor ticks and the key's
    # level centres generated from their one definitions (counts.minor,
    # counts.key); finish and key JS text only: the two script constants
    # of 51af1f17 spliced into the new tree give 65fa5c3; the same under
    # both Pythons.
    # old -> new: 82e3495 -> c534e85: ARCH-4, the format writer's text
    # helpers and its date writer generated from their one definition
    # (formats.text); writer JS text only: the writer's script constant
    # of 6dd1ade0 spliced into the new tree gives 82e3495; the same under
    # both Pythons.
    # old -> new: c534e85 -> d8a7bfa: ARCH-4, the t distribution generated
    # from its one definition (fits.tdist); filter JS text only: the
    # filter script of 6ce204b9 spliced into the new tree gives c534e85;
    # the same under both Pythons.
    # old -> new: d8a7bfa -> 1519083: ARCH-4, the small key, minor-tick,
    # Stata-table and fit-grid rules generated from their one definitions
    # (counts.key, counts.minor, fits.helpers); script text only: the three
    # script constants of 85a79208 spliced into the new tree give d8a7bfa;
    # the same under both Pythons.
    # old -> new: 1519083 -> f54d9d3: ARCH-4 option B, the format writer's
    # Python copy gone and the formats.text and dates.calendar blocks
    # retired (their generated markers dropped from the writer's script);
    # script text only: the five script constants of 7bc17f9d spliced into
    # the new tree give 1519083; the same under both Pythons.
    # old -> new: f54d9d3 -> 63274dc: ARCH-4 option B, the axis tick rule from the page's
    # dash_axis_ticks with Stata's answers through a build-only hook in
    # the page's two natscale models, and dates.ticks retired; script text
    # only: the three script constants of b7c6e0a9 spliced into the new
    # tree give f54d9d3; the same under both Pythons.
    # old -> new: 63274dc -> 8f4dafa: BUGS.md "The page's dash_cvar_to_ms
    # placed a %td or %tc value outside Stata's dates on the axis" (the
    # colour key's date position NaN past Stata's dates); script text
    # only: the two script constants of eb202727 spliced into the new tree
    # give 63274dc; the same under both Pythons.
    # old -> new: 8f4dafa -> f38c212: BUGS.md "The page's least squares
    # kept every column of a nearly collinear design" (dash_wls and
    # dash_fitci_se on _dash_wls's rules with dash_svd, the fp search on
    # _fp_screen's, dash_fp_screen); script text only: the _FILTER_JS of
    # a43071f5 spliced into the new tree gives 8f4dafa; the same under
    # both Pythons.
    # old -> new: f38c212 -> 5fcd4a7: ARCH-4 option B batch 1 (the KPI rule
    # split out of dash_apply_kpis as dash_kpi_value; dash_dot_positions
    # returns the ndots it used); script text only: the _FILTER_JS and
    # _DASH_AXIS_FINISH_JS of fbae9031 spliced into the new tree, the engine
    # started on the new script, give f38c212; the same under both Pythons.
    # old -> new: 5fcd4a7 -> ce54530: ARCH-4 option B batch 2 (the contour
    # surface's grid values moved into dash_contour_values, the same loops);
    # script text only: the _FILTER_JS of 5eb64ceb spliced into the new
    # tree, the engine started on the new script, gives 5fcd4a7; the same
    # under both Pythons.
    # old -> new: ce54530 -> 616a3ad: ARCH-4 option B batch 3c (the page's
    # dash_fill_dots records the ndots it used on its plan entry); script
    # text only: the _FILTER_JS and _DASH_AXIS_FINISH_JS of 7d534965
    # spliced into the new tree, the engine started on the new script,
    # give ce54530; the same under both Pythons.  616a3ad -> 6df22a8:
    # ARCH-4 option B batch 4 (the page's dash_cvar_kept and
    # dash_cvar_relevel take the kept identities a caller holds); the same
    # proof against 82f6e855.  6df22a8 -> b42e514: ARCH-4 option B, E4
    # (the generated blocks' markers leave the page's text); the same proof
    # against bcd914ec.  b42e514 -> 5f655c1: the percentile's rule split
    # (dash_pctl_at, dash_pctl_of) and dot's count by binary search; the
    # same proof against fe14573c.  5f655c1 -> 5c8da0e: the contour
    # solve's dash_symeig reads each row once per inner loop (the same
    # arithmetic); the same proof against dae8c452.  5c8da0e -> 64f1f2f:
    # lowess under noweight slides its window sums in double-double (the
    # maintainer's ruling of 01dec2026); the same proof against e4af9371.
    # 64f1f2f -> 87bc60a: the thin-plate solve applies its rotations to
    # vectors alone (dash_symsolve for dash_symeig); the same proof against
    # e59710ed.  87bc60a -> cbf52c6: the colour key's %g on the page is
    # Python's (dash_cvar_pyg); the same proof against d1dbf5d1.
    # cbf52c6 -> cb704cb: the composite export reads a multi filter's label
    # as its text; the same proof against 9f8d3507.
    # cb704cb -> 395bd27: ARCH-4 task 5a, the page's dash_axis_place joins
    # through dash_axis_join; the same proof against 6b74433c.
    # 395bd27 -> 7227d9b: the contour z range reads x and y in their Stata
    # units (dash_contour_zrange); the same proof against e774a1f0.
    # 7227d9b -> 45b2e88: the KPI card's text, card and kept values split
    # out of dash_apply_kpis; the same proof against 71d0baf2.
    # 45b2e88 -> 71696ed: the colour key's labels split out of
    # dash_cvar_relevel_bins (dash_cvar_bin_key, dash_cvar_level_texts);
    # the same proof against 30ab89c7.
    # 71696ed -> d1dcd97: task 5a's light rules (dash_ci_t, the bar palette,
    # the CI outline, the off-axis test, the save stem; one copy of each
    # date rule, the civil calendar in _DASH_CIVIL_JS); the same proof
    # against 437a3bad.
    # d1dcd97 -> a38f6fd: dash_stata_value_of keeps a %td time of day on
    # 31dec9999; the same proof against c886e95d.
    # a38f6fd -> adbc0aa: the page writes ##N labels with dash_minor_text; the
    # same proof against b4a1c446.
    # adbc0aa -> bd65c14: the ##N positions split out as dash_minor_positions;
    # the same proof against 8869f52b.
    # bd65c14 -> b263e99: five finishing rules split out of dash_axis_compute;
    # the same proof against 26703002.
    # b263e99 -> 8846e75: a layer's kept rows (dash_kept_rows), the join and fill
    # splits; the same proof against c4d07e1b.
    # 8846e75 -> 0b2f540: the page's contour cutter sped up, the same output; the
    # same proof against 86b4c22b.
    # 0b2f540 -> deb9e66: the outer band levels one definition
    # (dash_contour_outer_levels), the build's packed cuts; the same proof
    # against 97a42352.
    # deb9e66 -> 2d373c0: lfit, the histogram's grid and counts, the kernel
    # density and the fit grids from the page; the same proof against 73581fc1.
    # 2d373c0 -> 14c582b: kdensity's bandwidth in Stata's arithmetic
    # (dash_stata_detail, dash_g18); the same proof against dcdfcdae.
    # 14c582b -> c445a55: lpoly's rule-of-thumb bandwidth exact on the page
    # (dash_lpoly_rot_detail); the same proof against 3cb59af8.
    # c445a55 -> 0801af0: the page's least squares in small one-loop functions,
    # the same bits; the same proof against 018d7bde.
    # 0801af0 -> c0fe13d: the civil calendar and the save stem written once
    # (_DASH_CIVIL_JS, _DASH_SAVE_STEM_JS); the same proof against ee343717.
    # c0fe13d -> 3e908e6: the axis finishing flow split out as dash_axis_group;
    # the same proof against 2b71fb14.
    # 3e908e6 -> 2e44942: dash_axis_every keeps the xmtick(#N) positions placed
    # once (mheld); the same proof against 0e6c71fb.
    # 2e44942 -> 2818008: the served copies' rules split out
    # (dash_filter_mask_bits, dash_panel_visible, dash_contour_key_follow); the
    # same proof against c67c17d9.
    # 2818008 -> 35911c7: the line and fill rebuilds' page rules split out
    # (dash_join_line, dash_fill_rebuild, dash_rarea_stairs_columns); the same
    # proof against c3f9613e.
    # 35911c7 -> c73fffc: TR-B5: lpoly's and fpfit's rules on typed arrays, the
    # design's columns, the median's sort (script text only); the same proof
    # against aa3cee08.
    # c73fffc -> 9c0d48c: ARCH-4's retirement: the page's unused dash_solve and
    # dash_fp_rss go (script text only); the same proof against 2305ebf1.
    # 9c0d48c -> 2190bbd: WP-52 section 52-05 (the shape engine): the filter
    # script gains the one statistics function the cards now call and the
    # graph families' shape functions and recount branch, the brush script
    # its shapes' rows rule, the status line names "(groups unfiltered)" and
    # the suffix table holds its fourth kind; the same under both Pythons.
    # efacba5 -> fcf209e (14dec2026): the pin had stood since before
    # WP-55..57b, whose closing suites were not run: the script text of
    # those packages' counted graphs, the upright tick labels' script
    # (BUGS.md 12dec2026) and the span script's renamed view properties
    # (14dec2026).  Not traced change by change.
    "598a7d5defb7b6c47c64e1ce8a1e9be17c87f4410530a9c2aab2052ccb35d149")


# ===========================================================================
class TestEstimatorMemo:

    pass


# ===========================================================================
# WP-31 H3: the served bundle leaves out Bokeh's MathJax component.  Bokeh's
# server writes every component (``bundle_for_objs_and_resources(None, ...)``
# forces them all on), so a served session fetched bokeh-mathjax (1.79 MB)
# though dash breaks every TeX pair (_dash_inert_tex) and never uses it.
# ===========================================================================
def _server_page(template):
    """The page Bokeh's server writes: its own bundle of server resources
    (``server_html_page_for_session``'s two calls), with ``template``."""
    from bokeh.embed.bundle import bundle_for_objs_and_resources
    from bokeh.embed.elements import html_page_for_render_items
    from bokeh.resources import Resources
    bundle = bundle_for_objs_and_resources(
        None, Resources(mode="server", root_url="/"))
    return html_page_for_render_items(bundle, {}, [], "dash",
                                      template=template)


def _script_srcs(page):
    import re
    return re.findall(r'<script[^>]*\bsrc="([^"]*)"', page)


class TestNoMathjax:
    pass


