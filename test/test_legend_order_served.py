"""The served application's tests of test_legend_order.py.

Split from test_legend_order.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_order.py.
"""
import pytest  # noqa: F401

from test_legend_order import (  # noqa: F401
    P2, _PROBES, _build, _drawn, _page_rows, _rows, _series_legend,
    _write, dr, os, truth, warnings, wd)


class TestBothModes:
    @pytest.mark.parametrize("pid,plots,legend", _PROBES,
                             ids=[p[0] for p in _PROBES])
    def test_the_page_and_the_app_agree(self, pid, plots, legend, wd,
                                        truth):
        sfig, _, page = _build("saved", plots, legend, wd)
        vfig, _, _ = _build("served", plots, legend, wd)
        slg, vlg = _series_legend(sfig), _series_legend(vfig)
        assert _rows(slg) == _rows(vlg) == _page_rows(page)
        assert slg.visible == vlg.visible
        want = truth["probes"][pid]["keys_in_drawn_order"]
        got = _drawn(slg)
        if pid == "l_label_two_lines":
            # Two lines beside one: the heights interleave in the SVG.
            got, want = sorted(got), sorted(want)
        assert got == want, (pid, got, want)


class TestTheServedCopy:
    def test_the_names_are_copied(self, wd):
        tag, sp, dp = _write(wd, P2, "")
        ap = os.path.join(str(wd), "app_%d.py" % tag)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        for name in ("_dash_parse_legend_order", "_dash_legend_keys"):
            assert "def %s(" % name in src, name
