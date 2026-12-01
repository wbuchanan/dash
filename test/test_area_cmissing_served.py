"""The served application's tests of test_area_cmissing.py.

Split from test_area_cmissing.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_area_cmissing.py.
"""
import pytest  # noqa: F401

import test_area_cmissing as _src
from split_helpers import helpers_of
from test_area_cmissing import (  # noqa: F401
    _area, _auto, _fill_runs, _outline_runs, _rarea, _same_extents,
    _saved_figs, _saved_move, _served_figs, _served_move, _vareas,
    _write, dr, re, tp, warnings)


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_served_split(self):
        """The served app redraws a split area through the mapper after a
        filter move: the kept rows' runs, still split (the saved page's
        re-bridging after a move is S52's, DECISIONS A23)."""
        df = _auto(20)
        spec = tp._spec(graphs=[("g1", [_area(cmissing="n", sort="sort")],
                                 {}, {})],
                        build_options={"filter": "foreign, type(dropdown)"})
        doc, _ = _served_move(spec, df, ("Select", "Foreign"))
        fig = _served_figs(doc)[0]
        [r] = _vareas(fig)
        kept = df[df["foreign"] == 1].sort_values("weight", kind="stable")
        ok = kept["mpg"].notna().to_numpy()
        # Runs of present rows in the kept rows' x order.
        want, cur = [], []
        for w, o in zip(kept["weight"], ok):
            if o:
                cur.append(w)
            elif cur:
                want.append([min(cur), max(cur)])
                cur = []
        if cur:
            want.append([min(cur), max(cur)])
        assert _same_extents(_fill_runs(r), want, tol=1e-6), (
            _fill_runs(r), want)

    def test_the_rarea_outline_follows_a_move(self):
        """rarea cmissing(n) after a dropdown move to Foreign: the saved
        page's own filter script (under node) leaves each outline Line
        the runs the served app redraws, one per run of kept present rows
        (WP-37 DG-5)."""
        df = _auto(20)
        spec = tp._spec(graphs=[("g1", [_rarea(cmissing="n", sort="sort")],
                                 {}, {})],
                        build_options={"filter": "foreign, type(dropdown)"})
        saved = _outline_runs(_saved_figs(
            _saved_move(spec, df, ("Select", "Foreign")))[0])
        doc, _ = _served_move(spec, df, ("Select", "Foreign"))
        served = _outline_runs(_served_figs(doc)[0])
        kept = df[df["foreign"] == 1].sort_values("weight", kind="stable")
        want, cur = [], []
        for w, o in zip(kept["weight"], kept["mpg"].notna()):
            if o:
                cur.append(float(w))
            elif cur:
                want.append(cur)
                cur = []
        if cur:
            want.append(cur)
        assert len(want) > 1
        assert served == [want, want], served
        assert saved == served, (saved, served)


class TestTheServedCopy:

    def test_name(self):
        """The served app carries the fill's helpers (R2's functions
        tuple)."""
        spec = tp._spec(graphs=[("g1", [_area(cmissing="n")], {}, {})])
        _, sp, dp = _write(spec, _auto(20))
        ap = sp.replace(".json", "_app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            app = fh.read()
        for n in ("_dash_fill_rebuild", "_dash_vertex_rows",
                  "_dash_vertex_columns"):
            assert re.search(r"^def %s\(" % n, app, re.M), n


class TestAreaSplit(helpers_of(_src.TestAreaSplit)):
    # Parametrized over both formats: written in test_area_cmissing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_default_bridges = _src.TestAreaSplit.test_default_bridges
    test_fill_collapses_at_the_gap = _src.TestAreaSplit.test_fill_collapses_at_the_gap
    test_matches_twoway_extents = _src.TestAreaSplit.test_matches_twoway_extents
    test_the_outline_breaks = _src.TestAreaSplit.test_the_outline_breaks


class TestEstimatorsBreak(helpers_of(_src.TestEstimatorsBreak)):
    # Parametrized over both formats: written in test_area_cmissing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ci = _src.TestEstimatorsBreak.test_ci
    test_default_bridges = _src.TestEstimatorsBreak.test_default_bridges
    test_each = _src.TestEstimatorsBreak.test_each
    test_no_missing_point = _src.TestEstimatorsBreak.test_no_missing_point


class TestRareaConnect(helpers_of(_src.TestRareaConnect)):
    # Parametrized over both formats: written in test_area_cmissing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_outline_spike_at_a_lone_point = _src.TestRareaConnect.test_no_outline_spike_at_a_lone_point
    test_split = _src.TestRareaConnect.test_split
    test_stairs = _src.TestRareaConnect.test_stairs
    test_the_outline_breaks = _src.TestRareaConnect.test_the_outline_breaks
    test_the_stepstair_outline_breaks = _src.TestRareaConnect.test_the_stepstair_outline_breaks
