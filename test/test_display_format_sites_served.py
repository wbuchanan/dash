"""The served application's tests of test_display_format_sites.py.

Split from test_display_format_sites.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_display_format_sites.py.
"""
import pytest  # noqa: F401

import test_display_format_sites as _src
from split_helpers import helpers_of
from test_display_format_sites import (  # noqa: F401
    Div, F01, JsSession, RangeSlider, Slider, _DF, _fire, build, dr,
    mask_parity, pd, re, widget_for)


class TestDropdown(helpers_of(_src.TestDropdown)):
    def test_two_values_with_one_formatted_label_select_both(self):
        # %9.0g: a float-stored 0.1 and a double 0.1000000015 both read .1
        col = pd.Series([F01, 0.1000000015, 0.5])
        w, _ = dr._dash_filter_widget("dropdown", "y", col, "y",
                                      fmt="%9.0g", storage="")
        opts = [(v, lab) for v, lab in w.options if lab != "All"]
        assert [lab for _v, lab in opts] == [".1", ".5"], opts
        # %9.0f: 1.2 and 1.4 are one entry "1" selecting both
        df = pd.DataFrame({"x": [1.2, 1.4, 2.0]})
        w, _ = dr._dash_filter_widget("dropdown", "x", df["x"], "x",
                                      fmt="%9.0f")
        opts = [(v, lab) for v, lab in w.options if lab != "All"]
        assert opts == [(1.2, "1"), (2.0, "2")], opts
        assert w._dash_groups[1.2] == (1.2, 1.4)
        spec = {"varname": "x", "type": "dropdown", "sentinel": "__all__",
                "numeric": True,
                "groups": [list(m) for m in w._dash_groups.values()]}
        js_mask, _ = mask_parity(df, [spec], [1.2])
        assert js_mask == [True, True, False]
        w._dash_var = "x"
        w.value = 1.2
        assert dr._dash_frame_filter_mask(df, [w]).tolist() == [
            True, True, False]


class TestSliders(helpers_of(_src.TestSliders)):
    def test_a_period_column_with_one_value_or_none(self):
        empty = pd.Series(pd.to_datetime([None, None]))
        w, _ = dr._dash_filter_widget("range", "m", empty, "m",
                                      date_kind="tm", fmt="%tm")
        assert w.disabled
        one = pd.Series(pd.to_datetime(["2000-02-01", "2000-02-01"]))
        w, _ = dr._dash_filter_widget("range", "m", one, "m",
                                      date_kind="tm", fmt="%tm")
        assert (w.start, w.end) == (481, 482)
        w._dash_var = "m"
        df = pd.DataFrame({"m": one})
        w.value = (481, 481)
        assert dr._dash_frame_filter_mask(df, [w]).tolist() == [True, True]

    def test_the_masks_agree_on_a_period_slider_in_both_modes(self):
        df = pd.DataFrame({"m": pd.to_datetime(
            ["2000-01-01", "2000-02-01", "2000-02-01", None, "2000-03-01"])})
        spec = {"varname": "m", "type": "range", "sentinel": "__all__",
                "unit": "tm"}
        js_mask, _ = mask_parity(df, [spec], [{"value": (481, 481),
                                               "start": 480, "end": 482}])
        w = RangeSlider(start=480, end=482, value=(481, 481), step=1)
        w._dash_var, w._dash_ftype, w._dash_unit = "m", "range", "tm"
        py = dr._dash_frame_filter_mask(df, [w]).tolist()
        assert js_mask == py == [False, True, True, False, False]
        # At full extent nothing is dropped, a missing month included.
        js_full, _ = mask_parity(df, [spec], [{"value": (480, 482),
                                               "start": 480, "end": 482}])
        w.value = (480, 482)
        assert js_full == dr._dash_frame_filter_mask(df, [w]).tolist() == [
            True] * 5
        sspec = {"varname": "m", "type": "slider", "sentinel": "__all__",
                 "unit": "tm"}
        js_s, _ = mask_parity(df, [sspec], [{"value": 481, "start": 480,
                                             "end": 482}])
        s = Slider(start=480, end=482, value=481, step=1)
        s._dash_var, s._dash_ftype, s._dash_unit = "m", "slider", "tm"
        assert js_s == dr._dash_frame_filter_mask(df, [s]).tolist() == [
            False, True, True, False, True]

    def test_a_period_move_reaches_a_card_and_a_graph(self):
        b = build("standalone", self._move_spec())
        r = b.obj
        w = r.filter_widgets[0]
        s = JsSession(r.filter_callbacks)
        s.set(w, (481, 481))
        s.run(r.filter_callbacks[0])
        src = r.figures["g1"].renderers[0].data_source
        feb = sorted(p for p, m in zip(_DF["price"], _DF["whenm"])
                     if m == 481)
        assert sorted(src.data["price"]) == feb
        assert re.search(r'>\s*%d\s*<' % len(feb), r.kpi_divs["k1"].text)
        # served
        b = build("served", self._move_spec())
        w = widget_for(b, "whenm")
        _fire(w, (481, 481))
        figs = [m for m in b.models if type(m).__name__ == "figure"]
        rows = sorted(figs[0].renderers[0].data_source.data["price"])
        assert rows == feb
        divs = [d.text for d in b.obj.select({"type": Div})
                if 'kpi_val_k1' in (d.text or "")]
        assert divs and re.search(r'>\s*%d\s*<' % len(feb), divs[0])
