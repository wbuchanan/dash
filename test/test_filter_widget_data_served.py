"""The served application's tests of test_filter_widget_data.py.

Split from test_filter_widget_data.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_filter_widget_data.py.
"""
import pytest  # noqa: F401

import test_filter_widget_data as _src
from split_helpers import helpers_of
from filter_widget_data_helpers import _div_texts_after
from test_filter_widget_data import (
    ColumnDataSource,
    Div,
    _DM_FIRST_MS,
    _DM_LAST_MS,
    _SAVED_DATE_TYPE,
    _SHAPES,
    _WANT_M,
    _WIDGETS,
    _both,
    _card_value,
    _report,
    _saved,
    _served,
    _spec,
    dr,
    warnings)


class TestOneWidgetWhateverTheGraphsSelect(helpers_of(_src.TestOneWidgetWhateverTheGraphsSelect)):
    @pytest.mark.parametrize("ftype", ["range", "slider", "dropdown"])
    def test_a_numeric_variable(self, tmp_path, ftype):
        want = {"saved": [_WANT_M[ftype]], "served": [_WANT_M[ftype]],
                "saved refused": [], "served refused": []}
        wrong = {}
        for shape in _SHAPES:
            got = _both(tmp_path, shape, "m", ftype)
            if got != want:
                wrong[shape] = got
        assert not wrong, ("filter(m, type(%s)) wanted %s in both modes; "
                           "got\n%s" % (ftype, _WANT_M[ftype], _report(wrong)))

    @pytest.mark.parametrize("ftype", ["range", "slider", "dropdown"])
    def test_a_date_variable(self, tmp_path, ftype):
        """Both modes against the saved page's answer for the unqualified
        dashboard.  Each was held to its own until WP-27 gave the served
        app date handling (BUGS.md, "The generated server app has no date
        handling at all")."""
        want = _both(tmp_path, "unqualified", "dm", ftype)
        [saved] = want["saved"]
        assert want["served"] == want["saved"], want
        assert saved["type"] == _SAVED_DATE_TYPE[ftype]
        if ftype != "dropdown":
            assert (saved["start"], saved["end"]) == (_DM_FIRST_MS,
                                                      _DM_LAST_MS)
        assert len(want["served"]) == 1
        assert want["saved refused"] == want["served refused"] == []
        wrong = {}
        for shape in _SHAPES:
            got = _both(tmp_path, shape, "dm", ftype)
            if got != want:
                wrong[shape] = got
        assert not wrong, ("filter(dm, type(%s)) wanted %s; got\n%s"
                           % (ftype, want, _report(wrong)))

    @pytest.mark.parametrize("ftype", ["range", "slider"])
    def test_a_string_variable_is_refused_by_both(self, tmp_path, ftype):
        """Kept: a string variable gets no range or slider, and the reason
        given is its type, in both modes."""
        refusal = ["dash: filter 'make' type '%s' requires numeric data; "
                   "skipping widget (use type(dropdown) for string "
                   "columns)." % ftype]
        want = {"saved": [], "served": [],
                "saved refused": refusal, "served refused": refusal}
        wrong = {}
        for shape in _SHAPES:
            got = _both(tmp_path, shape, "make", ftype)
            if got != want:
                wrong[shape] = got
        assert not wrong, _report(wrong)


class TestADashboardOfKpisAlone:
    """The KPI is `mean(mpg)`, fmt %9.2f.  On _DF: price in [4000, 5000]
    keeps rows 0, 1, 3, 5, 8 (mpg 22, 17, 30, 19, 16); price >= 5000 keeps
    rows 4, 6, 7, 9 (21, 14, 28, 23); foreign == 1 keeps rows 1, 3, 5, 7, 9
    (17, 30, 19, 28, 23)."""

    @pytest.mark.parametrize("ftype, fvar, value, want", [
        ("range", "price", (4000.0, 5000.0), "20.80"),
        ("slider", "price", 5000.0, "21.50"),
        ("dropdown", "foreign", "1", "23.40"),
    ])
    def test_the_filter_recomputes_the_card_in_both_modes(
            self, tmp_path, ftype, fvar, value, want):
        spec = _spec("no graph, the KPI alone", fvar, ftype)

        _, _, r = _saved(tmp_path, spec)
        assert len(r.filter_widgets) == 1, "the saved page built no widget"
        [w], [cb] = r.filter_widgets, r.filter_callbacks
        assert cb.code == dr._FILTER_JS
        # Not null: the script writes its `source' when no graph owns it.
        assert isinstance(cb.args["source"], ColumnDataSource)
        w.value = value
        texts = _div_texts_after(cb.args, cb.code)
        saved_card = _card_value(texts.get(r.kpi_divs["k1"].id))

        _, _, doc = _served(tmp_path, spec)
        [sw] = [m for m in doc.select({"type": object})
                if isinstance(m, _WIDGETS)]
        old = sw.value
        sw.value = value
        fired = 0
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # A Select recomputes on "value", a slider on "value_throttled".
            for attr in ("value", "value_throttled"):
                for scb in sw._callbacks.get(attr, []):
                    scb(attr, old, value)
                    fired += 1
        assert fired == 1
        [served_card] = [_card_value(d.text) for d in doc.select({"type": Div})
                         if _card_value(d.text) is not None]

        assert (saved_card, served_card) == (want, want)
