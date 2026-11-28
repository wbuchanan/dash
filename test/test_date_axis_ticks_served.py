"""The served application's tests of test_date_axis_ticks.py.

Split from test_date_axis_ticks.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_date_axis_ticks.py.
"""
import pytest  # noqa: F401

import test_date_axis_ticks as _src
from split_helpers import helpers_of

from test_date_axis_ticks import (  # noqa: F401
    _DF, _FMT, _L, _filter, _spec, dr, os, re)


class TestTheServedCopy:
    def test_names_and_constant(self, tmp_path):
        spec = _spec([_L("line", "close", "date")], formats=_FMT,
                     filters=[_filter("range", "v")])
        from test_date_range import _write
        sp, dp = _write(tmp_path, spec, _DF)
        ap = os.path.join(str(tmp_path), "app.py")
        dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert re.search(r"^def _dash_r_ts_pair\(", src, re.M)
        assert re.search(r"^_DASH_TSNATSCALE_JS = ", src, re.M)
        for s in (dr._DASH_AXIS_FINISH_JS, dr._FILTER_JS):
            assert s.count("function dash_tsnatscale(") == 1
            assert "__DASH_" not in s and "@@DASH" not in s
        js = dr._DASH_TSNATSCALE_JS
        # WP-30 P1.17b: 15,682 -> 16,798 with %td weekly steps on %tw week
        # starts (dash_ts_day_week).  ARCH-4: 16,988 -> 17,013 with the
        # model's parts generated from their one definition (dates.ticks).
        assert len(js) <= 17100
        for word in ("eval(", "Function(", "document", "window"):
            assert word not in js, word


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_date_axis_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestAfterAFilterMove.test_case
    test_empty_has_no_ticks = _src.TestAfterAFilterMove.test_empty_has_no_ticks


class TestDefaultDateAxes(helpers_of(_src.TestDefaultDateAxes)):
    # Parametrized over both formats: written in test_date_axis_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_build = _src.TestDefaultDateAxes.test_build


class TestTheRangeOption(helpers_of(_src.TestTheRangeOption)):
    # Parametrized over both formats: written in test_date_axis_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_default_ticks_the_data = _src.TestTheRangeOption.test_default_ticks_the_data
