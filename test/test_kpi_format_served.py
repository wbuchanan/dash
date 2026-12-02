"""The served application's tests of test_kpi_format.py.

Split from test_kpi_format.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_kpi_format.py.
"""
import pytest  # noqa: F401

import test_kpi_format as _src
from split_helpers import helpers_of
from test_kpi_format import (
    _BY_ID,
    _IDS,
    _NAMES,
    _expected,
    _kpi,
    _spec,
    df,
    dr,
    render_models,
    served,
    served_cards,
    served_moved,
    warnings)
import help_claims_4_helpers as hc4  # noqa: E402


class TestFirstPaint(helpers_of(_src.TestFirstPaint)):
    @pytest.mark.parametrize("rid", _IDS)
    def test_every_kpi_row_of_the_fixture_served(self, served_cards, rid):
        assert served_cards[_NAMES[rid]] == _expected(_BY_ID[rid])


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    @pytest.mark.parametrize("rid", _IDS)
    def test_every_kpi_row_after_a_filter_move_served(self, served_moved,
                                                      rid):
        assert served_moved[_NAMES[rid]] == _expected(_BY_ID[rid])

    def test_a_move_that_removes_rows_recomputes_and_formats(self, tmp_path,
                                                             df):
        kpis = [_kpi("km", "mean", "price", "%10.0g"),
                _kpi("kd", "max", "when", "%td"),
                _kpi("kn", "mean", "price", "")]
        kept = df[df["mpg"] >= 25]
        want = {"km": dr._dash_fmt_text(kept["price"].mean(), "%10.0g"),
                "kd": dr._dash_fmt_text(kept["when"].max(), "%td"),
                "kn": dr._dash_fmt_text(kept["price"].mean(), "%8.0gc")}
        r = hc4._saved(tmp_path, _spec(kpis), df)
        got = hc4._saved_filter_move(r, 0, 25.0)
        assert {k: got[k] for k in want} == want
        ns = hc4._served_app(tmp_path, _spec(kpis), df)
        got = hc4._served_filter_move(ns, "mpg", 25.0)
        assert {k: got[k] for k in want} == want


class TestAfterABrush:

    def test_the_brushed_card_is_formatted_in_both_modes(self, tmp_path, df):
        kpis = [_kpi("km", "mean", "price", "%10.0g", update="brush"),
                _kpi("kd", "max", "when", "%tdCCYY-NN-DD", update="brush")]
        sel = df.iloc[[0, 1, 2]]
        want = {"km": dr._dash_fmt_text(sel["price"].mean(), "%10.0g"),
                "kd": dr._dash_fmt_text(sel["when"].max(), "%tdCCYY-NN-DD")}
        r = hc4._saved(tmp_path, _spec(kpis), df)
        got = hc4._saved_brush(r, "g1", [0, 1, 2])
        assert {k: got[k] for k in want} == want
        ns = hc4._served_app(tmp_path, _spec(kpis), df)
        got = hc4._served_brush(ns, [0, 1, 2])
        assert {k: got[k] for k in want} == want


class TestMissing:

    def test_a_missing_statistic_is_a_dot_everywhere(self, tmp_path, df):
        kpis = [_kpi("kp", "mean", "price", "", "price > 1e9", "both"),
                _kpi("kd", "max", "when", "", "price > 1e9", "both")]
        want = {"kp": ".", "kd": "."}
        r = hc4._saved(tmp_path, _spec(kpis), df)
        opened = hc4._cards(d.text for d in r.kpi_divs.values())
        moved = hc4._saved_filter_move(r, 0, float(df["mpg"].min()))
        brushed = hc4._saved_brush(r, "g1", [0, 1, 2])
        ns = hc4._served_app(tmp_path, _spec(kpis), df)
        s_open = hc4._served_cards(hc4._served_session(ns))
        s_moved = hc4._served_filter_move(ns, "mpg", float(df["mpg"].min()))
        s_brush = hc4._served_brush(ns, [0, 1, 2])
        for where, got in (("saved first paint", opened),
                           ("saved move", moved), ("saved brush", brushed),
                           ("served first paint", s_open),
                           ("served move", s_moved),
                           ("served brush", s_brush)):
            assert {k: got.get(k) for k in want} == want, where


class TestRefusedOnACard:

    def test_a_hand_edited_x_format_falls_back_with_one_note(self, tmp_path,
                                                             df):
        kpis = [_kpi("kx", "mean", "price", "%21x")]
        want = dr._dash_fmt_text(df["price"].mean(), "%9.0g")
        sp, dp = hc4._write_inputs(tmp_path, _spec(kpis), df)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            r = dr.DashRenderer(sp, dp)
            render_models(r)
        notes = [str(x.message) for x in w if "%21x" in str(x.message)]
        assert len(notes) == 1 and "kx" in notes[0], notes
        assert hc4._cards(d.text for d in r.kpi_divs.values())["kx"] == want
        ns = hc4._served_app(tmp_path, _spec(kpis), df)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            doc = hc4.Document()
            ns["make_document"](doc)
        notes = [str(x.message) for x in w if "%21x" in str(x.message)]
        assert len(notes) == 1 and "kx" in notes[0], notes
        assert hc4._served_cards(doc)["kx"] == want
