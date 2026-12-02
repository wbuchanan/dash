"""The served application's tests of test_ts_operators.py.

Split from test_ts_operators.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_ts_operators.py.
"""
import pytest  # noqa: F401

import test_ts_operators as _src
from split_helpers import helpers_of
from test_ts_operators import (
    Plot,
    _RANGE,
    _TMP,
    _drawn_pairs,
    _inputs,
    _kept,
    _line_off_twoways,
    _moved_spec,
    _served,
    _served_module,
    _write,
    dr,
    os,
    warnings)
import mode_parity_helpers as tp  # noqa: E402

pytestmark = pytest.mark.batch


class TestTakingTheColumnsIn(helpers_of(_src.TestTakingTheColumnsIn)):
    def test_served_build_refuses_a_bad_map(self):
        spec, data = _inputs("T04")
        spec["build_options"]["ts_cols"]["__dasht1"]["expr"] = "L.close;x"
        tag, sp, dp = _write(spec, data)
        with pytest.raises(ValueError, match="ts_cols"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr.ServerAppBuilder(sp, dp).build(
                    os.path.join(_TMP, "bad_%d.py" % tag))


class TestAFilterMoveKeepsTheComputedSeries(helpers_of(_src.TestAFilterMoveKeepsTheComputedSeries)):
    @pytest.mark.parametrize("pid", ["T04", "V02"], ids=["line", "lfit"])
    def test_served(self, pid):
        if pid == "V02":
            # lfit close L.close if t>100: the qualifier column taken out,
            # and a slider keeping t >= 101 in its place.
            spec, data = _moved_spec(pid, "t, type(slider)")
            for g in spec["graphs"]:
                for o in [g] + g["plots"]:
                    o["qual_col"] = ""
            # The probe's data hold no t; t is _n in the extractor's data.
            data["variableNames"].remove("__dashq1")
            data["variableNames"].append("t")
            if "columns" in data:
                # WP-34 TR-4: the regenerated fixture's data are the
                # column layout dash writes now (dataFormat dash-columns-1).
                # The export embeds the rows the graph draws (WP-29
                # P0.11; regenerated 07nov2026): t > 100, the last of
                # sp500's 248 rows, so the first is row 249 - n.
                n = data["numberOfRecords"]
                first = 249 - n if n < 248 else 1
                data["columns"].pop("__dashq1")
                data["columns"]["t"] = dr._dash_pack_column(
                    [float(first + i) for i in range(n)])
            else:
                data["values"] = [dict({k: v for k, v in r.items()
                                        if k != "__dashq1"}, t=float(i + 1))
                                  for i, r in enumerate(data["values"])]
            move = ("Slider", 101.0)
        else:
            spec, data = _moved_spec(pid, "t, type(range)")
            move = _RANGE
        doc = _served(spec, data)
        w = [w for w in tp._widgets_of(doc) if type(w).__name__ == move[0]]
        assert len(w) == 1
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tp._fire(w[0], move[1])
        figs = [m for root in doc.roots for m in root.select({"type": Plot})]
        if pid == "V02":
            assert _line_off_twoways(pid, figs) == []
        else:
            got = _drawn_pairs(figs, dr._dash_tsop_cols_named(spec))
            assert got[("t", "D_close")] == _kept(pid, "t", "D_close",
                                                  50, 100)


class TestTheServedCopy(helpers_of(_src.TestTheServedCopy)):
    def test_the_app_defines_the_names(self):
        mod = _served_module(*_inputs("T04"))
        for name in ("_dash_tsop_cols_named", "_dash_take_tsop_columns",
                     "_dash_tsop_labels"):
            assert callable(getattr(mod, name)), name
        for name in ("_DASH_TSOP_PREFIX", "_DASH_TSOP_NAME_RE",
                     "_DASH_TSOP_EXPR_RE", "_DASH_TSOP_LABEL_MAX"):
            assert getattr(mod, name) == getattr(dr, name), name


class TestBothModesMatchTwoway(helpers_of(_src.TestBothModesMatchTwoway)):
    # Parametrized over both formats: written in test_ts_operators.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_probe = _src.TestBothModesMatchTwoway.test_every_probe


class TestTheCsv(helpers_of(_src.TestTheCsv)):
    # Parametrized over both formats: written in test_ts_operators.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_header_is_the_expression = _src.TestTheCsv.test_the_header_is_the_expression


class TestTheDateAxisTicks(helpers_of(_src.TestTheDateAxisTicks)):
    # Parametrized over both formats: written in test_ts_operators.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_tick_probe = _src.TestTheDateAxisTicks.test_every_tick_probe


class TestTheTsColumnNamesNeverReachTheUser(helpers_of(_src.TestTheTsColumnNamesNeverReachTheUser)):
    # Parametrized over both formats: written in test_ts_operators.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestTheTsColumnNamesNeverReachTheUser.test_case
