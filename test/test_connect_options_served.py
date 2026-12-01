"""The served application's tests of test_connect_options.py.

Split from test_connect_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_connect_options.py.
"""
import pytest  # noqa: F401

import test_connect_options as _src
from split_helpers import helpers_of

from test_connect_options import (  # noqa: F401
    Line, _MOVE_CASES, _T, _kept_rows, _moved_spec, _pl, _rule_runs,
    _runs, _served_figs, _served_move, _write, dr, re, warnings)


class TestAfterAServedMove:

    def test_moves(self):
        spec = _moved_spec([p for _, p in _MOVE_CASES])
        doc, _ = _served_move(spec, _T, ("Select", "Foreign"))
        fig = _served_figs(doc)[0]
        lines = [g for g in fig.renderers if isinstance(g.glyph, Line)]
        bad = []
        for (name, plot), g in zip(_MOVE_CASES, lines):
            kept = _kept_rows(_T, plot)
            st, cm = dr._dash_join_spec(plot["options"])
            want = _rule_runs(kept["x"].tolist(), kept["y"].tolist(), st, cm)
            d = g.data_source.data
            got = _runs(dr._dash_float_values(d["x"]),
                        dr._dash_float_values(d["y"]))
            if got != want:
                bad.append((name, got, want))
        assert not bad, bad


class TestTheServedCopy:

    def test_the_app_defines_the_names(self):
        spec = _moved_spec([_pl("line", connect="stairstep")])
        _, sp, dp = _write(spec, _T)
        ap = sp.replace(".json", "_app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            app = fh.read()
        for name in ("_dash_join_glyph", "_dash_vertex_rows",
                     "_dash_vertex_columns", "_dash_join_spec",
                     "_dash_join_hide"):
            assert re.search(r"^def %s\(" % name, app, re.M), name


class TestConnectNone(helpers_of(_src.TestConnectNone)):
    # Parametrized over both formats: written in test_connect_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_line_key_kept = _src.TestConnectNone.test_no_line_key_kept


class TestDrawnAsTwowayDrawsThem(helpers_of(_src.TestDrawnAsTwowayDrawsThem)):
    # Parametrized over both formats: written in test_connect_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_probe = _src.TestDrawnAsTwowayDrawsThem.test_every_probe


class TestFitsHonourConnect(helpers_of(_src.TestFitsHonourConnect)):
    # Parametrized over both formats: written in test_connect_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_fit = _src.TestFitsHonourConnect.test_fit
