"""The served application's tests of test_layer_reports.py.

Split from test_layer_reports.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_layer_reports.py.
"""
import pytest  # noqa: F401

import test_layer_reports as _src
from split_helpers import helpers_of
from test_layer_reports import (  # noqa: F401
    _BY_NOTE, _BY_PANELS_EMPTY, _BY_PANELS_ONE, _BY_TOTAL_TYPES,
    _BY_TYPES, _FP, _NO_Y2, _REG, _ROWS, _SCATTER, _both, _by_both,
    _by_rows, _by_spec, _by_total_spec, _close, _col, _fit, _layer,
    _payload, _rows, _saved, _served, _served_figures, _sub, _xy_rows,
    make_spec)

pytestmark = pytest.mark.batch


class TestAnEmptyDatasetKeepsItsVariables(helpers_of(_src.TestAnEmptyDatasetKeepsItsVariables)):
    def test_the_served_frame_has_the_variables_as_columns(self, tmp_path):
        _doc, _notes, df = _served(tmp_path, make_spec([dict(_SCATTER)]),
                                   _payload(["mpg", "weight"], []), "ed1")
        assert list(df.columns) == ["mpg", "weight"]
        assert len(df) == 0

    def test_the_served_scatter_is_silent(self, tmp_path):
        doc, notes, _df = _served(tmp_path, make_spec([dict(_SCATTER)]),
                                  _payload(["mpg", "weight"], []), "ed2")
        assert not [n for n in notes if "not found in data source" in n], notes
        assert notes == [], notes
        figs = _served_figures(doc)
        assert figs and all(f.renderers for f in figs)


class TestARangeLayerWithNoSecondY(helpers_of(_src.TestARangeLayerWithNoSecondY)):
    @pytest.mark.parametrize("ptype", ["rscatter", "rarea", "rcap"])
    def test_the_served_app_names_the_missing_variable(self, tmp_path, ptype):
        spec = make_spec([{"type": ptype, "yvar1": "lo", "xvar": "x",
                           "options": {}}])
        _doc, notes, _df = _served(tmp_path, spec,
                                   _payload(["lo", "hi", "x"], _ROWS),
                                   "r2_" + ptype)
        assert not [n for n in notes if "no glyph mapper" in n], notes
        hit = [n for n in notes if _NO_Y2 in n]
        assert len(hit) == 1, notes
        assert ptype in hit[0]

    def test_both_modes_word_it_the_same(self, tmp_path):
        spec = make_spec([{"type": "rcap", "yvar1": "lo", "xvar": "x",
                           "options": {}}])
        _r, saved = _saved(tmp_path, spec, _payload(["lo", "hi", "x"], _ROWS))
        _d, served, _df = _served(tmp_path, spec,
                                  _payload(["lo", "hi", "x"], _ROWS), "r3")
        assert [n for n in saved if _NO_Y2 in n] == \
            [n for n in served if _NO_Y2 in n]


class TestAFitWithNothingToFitGivesTwowaysNote(helpers_of(_src.TestAFitWithNothingToFitGivesTwowaysNote)):
    @pytest.mark.parametrize("ptype", ["lfit", "qfit", "lfitci", "qfitci"])
    def test_served_no_observations(self, tmp_path, ptype):
        _d, notes, _df = _served(tmp_path, make_spec([_fit(ptype)]),
                                 _payload(["mpg", "weight"], []),
                                 "fit0_" + ptype)
        assert [n for n in notes if _REG in n] == [
            f"dash: graph 'g1' plot 1 ({ptype}): {_REG}"], notes
        assert not [n for n in notes if "drew nothing" in n], notes

    @pytest.mark.parametrize("ptype,note", [("qfit", _REG), ("qfitci", _REG),
                                            ("fpfit", _FP), ("fpfitci", _FP)])
    def test_one_observation(self, tmp_path, ptype, note):
        spec = make_spec([_fit(ptype)])
        _r, saved = _saved(tmp_path, spec, _payload(["mpg", "weight"],
                                                    _rows(1)))
        _d, served, _df = _served(tmp_path, spec,
                                  _payload(["mpg", "weight"], _rows(1)),
                                  "fit1_" + ptype)
        for notes in (saved, served):
            assert [n for n in notes if note in n] == [
                f"dash: graph 'g1' plot 1 ({ptype}): {note}"], notes
            assert not [n for n in notes if "drew nothing" in n], notes

    def test_a_layer_its_own_if_empties(self, tmp_path):
        """(scatter mpg weight) (lfit mpg weight if mpg < 0): the layer's
        own qualifier leaves no row; the note names that layer."""
        spec = make_spec([
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {}},
            _fit("lfit", if_expr="mpg < 0")])
        payload = _payload(["mpg", "weight"], _rows(6))
        _r, saved = _saved(tmp_path, spec, payload)
        _d, served, _df = _served(tmp_path, spec, payload, "fitif")
        want = [f"dash: graph 'g1' plot 2 (lfit): {_REG}"]
        assert [n for n in saved if _REG in n] == want, saved
        assert [n for n in served if _REG in n] == want, served


class TestAFitOnTwoObservationsIsDrawnAsTwowayDraws(helpers_of(_src.TestAFitOnTwoObservationsIsDrawnAsTwowayDraws)):
    @pytest.mark.parametrize("ptype,key,want", [
        ("qfit", "y", [2.0, 2.46875, 3.125, 3.96875, 5.0]),
        ("qfitci", "y_fit", [2.0, 2.46875, 3.125, 3.96875, 5.0]),
        ("lfitci", "y_fit", [2.0, 2.75, 3.5, 4.25, 5.0]),
    ])
    def test_two_observations(self, tmp_path, ptype, key, want):
        spec = make_spec([_layer(ptype, n=5)])
        for drawn, notes in _both(tmp_path, spec, _xy_rows([1, 3], [2, 5]),
                                  "two_" + ptype):
            _close(_col(drawn, key), want)
            xk = "x" if key == "y" else "x_fit"
            _close(_col(drawn, xk), [1.0, 1.5, 2.0, 2.5, 3.0])
            if ptype != "qfit":
                _close(_col(drawn, "y_lower"), [None] * 5)
                _close(_col(drawn, "y_upper"), [None] * 5)
            assert notes == [], notes

    def test_two_values_whose_sum_is_small_fit_the_line(self, tmp_path):
        spec = make_spec([_layer("qfit", n=5)])
        for drawn, notes in _both(tmp_path, spec, _xy_rows([-1, 2], [3, 1]),
                                  "two_neg"):
            _close(_col(drawn, "y"), [3.0, 2.5, 2.0, 1.5, 1.0])
            assert notes == [], notes

    @pytest.mark.parametrize("xs,ys,want", [
        ([1000, 3000], [10, 20], [10, 11.5625, 13.75, 16.5625, 20]),
        ([2, 5], [1, 4], [1, 1.508929, 2.178571, 3.008929, 4]),
        ([0, 1], [1, 2], [1, 1.25, 1.5, 1.75, 2]),
        ([-2, 2], [1, 5], [1, 2, 3, 4, 5]),
    ])
    def test_which_term_regress_omits(self, tmp_path, xs, ys, want):
        spec = make_spec([_layer("qfitci", n=5)])
        for drawn, notes in _both(tmp_path, spec, _xy_rows(xs, ys),
                                  "omit%d_%d" % (abs(xs[0]), xs[1])):
            _close(_col(drawn, "y_fit"), want)
            assert notes == [], notes

    @pytest.mark.parametrize("xs,ys,fit,lo,hi", [
        ([1, 1, 3], [2, 4, 5],
         [3, 3.3125, 3.75, 4.3125, 5],
         [-9.706204, -7.76992, -6.66502, -8.262742, -12.96929],
         [15.7062, 14.39492, 14.16502, 16.88774, 22.96929]),
        ([1, 3, 3], [2, 4, 5],
         [2, 2.390625, 2.9375, 3.640625, 4.5],
         [-6.984643, -5.254885, -3.162388, -1.547927, -1.853102],
         [10.98464, 10.03613, 9.037388, 8.829178, 10.8531]),
    ])
    def test_three_observations_on_two_values(self, tmp_path, xs, ys, fit,
                                              lo, hi):
        spec = make_spec([_layer("qfitci", n=5)])
        for drawn, notes in _both(tmp_path, spec, _xy_rows(xs, ys),
                                  "three%d" % xs[1]):
            _close(_col(drawn, "y_fit"), fit)
            _close(_col(drawn, "y_lower"), lo)
            _close(_col(drawn, "y_upper"), hi)
            assert notes == [], notes

    def test_lfitci_on_three_values_is_unchanged(self, tmp_path):
        """The control: three distinct values, lfitci's band has df 1."""
        spec = make_spec([_layer("lfitci", n=3)])
        for drawn, notes in _both(tmp_path, spec,
                                  _xy_rows([1, 3, 4], [2, 5, 3]), "ctl3"):
            _close(_col(drawn, "y_fit"), [2.5, 3.25, 4.0])
            _close(_col(drawn, "y_lower"), [-20.40644, -10.59627, -16.09027])
            assert notes == [], notes

    def test_qfit_reads_n3_as_its_default(self, tmp_path):
        """twoway_qfit_parse.class: `if .points == 3, .points = 100'."""
        spec = make_spec([_layer("qfit", n=3)])
        for drawn, _notes in _both(_sub(tmp_path, "q"), spec,
                                   _xy_rows([1, 3, 4], [2, 5, 3]), "q3"):
            ys = _col(drawn, "y")
            assert len(ys) == 100
            _close([ys[0], ys[1], ys[33], ys[-1]],
                   [2.0, 2.11509, 4.666667, 3.0])
        spec = make_spec([_layer("qfitci", n=3)])
        for drawn, _notes in _both(_sub(tmp_path, "qci"), spec,
                                   _xy_rows([1, 3, 4], [2, 5, 3]), "qci3"):
            _close(_col(drawn, "y_fit"), [2.0, 5.125, 3.0])

    @pytest.mark.parametrize("ptype", ["qfit", "qfitci"])
    def test_one_observation_keeps_twoways_note(self, tmp_path, ptype):
        """The boundary below: one observation is still regress's note."""
        spec = make_spec([_layer(ptype)])
        for _drawn, notes in _both(tmp_path, spec, _xy_rows([1], [2]),
                                   "one_" + ptype):
            assert notes == [
                f"dash: graph 'g1' plot 1 ({ptype}): {_REG}"], notes


class TestASmootherTwowayDrawsInSilenceIsSilent(helpers_of(_src.TestASmootherTwowayDrawsInSilenceIsSilent)):
    @pytest.mark.parametrize("ptype", ["lowess", "mspline", "mband"])
    def test_one_observation(self, tmp_path, ptype):
        spec = make_spec([_layer(ptype)])
        for drawn, notes in _both(tmp_path, spec, _xy_rows([1], [2]),
                                  "one_" + ptype):
            assert notes == [], notes
            if ptype != "lowess":
                xk, yk = (("x_sp", "y_sp") if ptype == "mspline"
                          else ("x_mb", "y_mb"))
                assert _col(drawn, xk) == [1.0]
                assert _col(drawn, yk) == [2.0]

    @pytest.mark.parametrize("ptype,xk,yk", [("mspline", "x_sp", "y_sp"),
                                             ("mband", "x_mb", "y_mb")])
    def test_a_constant_x_is_its_one_cross_median(self, tmp_path, ptype, xk,
                                                  yk):
        spec = make_spec([_layer(ptype)])
        for drawn, notes in _both(tmp_path, spec,
                                  _xy_rows([5, 5, 5], [2, 4, 6]),
                                  "const_" + ptype):
            assert _col(drawn, xk) == [5.0]
            assert _col(drawn, yk) == [4.0]
            assert notes == [], notes

    @pytest.mark.parametrize("ptype", ["lowess", "lpoly", "lpolyci"])
    @pytest.mark.parametrize("n", [2, 3])
    def test_two_or_three_observations(self, tmp_path, ptype, n):
        spec = make_spec([_layer(ptype)])
        rows = _xy_rows([1, 3, 4][:n], [2, 5, 3][:n])
        for _drawn, notes in _both(tmp_path, spec, rows,
                                   "few%d_%s" % (n, ptype)):
            assert notes == [], notes

    @pytest.mark.parametrize("ptype", ["lpoly", "lpolyci"])
    def test_lpoly_whose_smooth_is_missing_everywhere(self, tmp_path, ptype):
        """y = 20 + mod(7(i-1), 5), x = 2000 + 150(i-1), i = 1..8: twoway
        lpoly's and lpolyci's smooth is missing at every grid point
        (measured), and neither says anything."""
        rows = _xy_rows([2000 + 150 * i for i in range(8)],
                        [20 + (7 * i) % 5 for i in range(8)])
        spec = make_spec([_layer(ptype)])
        for _drawn, notes in _both(tmp_path, spec, rows, "miss_" + ptype):
            assert notes == [], notes


class TestAByPanelIsAnsweredAsTwowayAnswersIt(helpers_of(_src.TestAByPanelIsAnsweredAsTwowayAnswersIt)):
    @pytest.mark.parametrize("ptype", ["lfit", "qfit", "lfitci", "qfitci",
                                       "lowess", "lpoly", "lpolyci",
                                       "kdensity", "histogram"])
    def test_a_panel_the_plot_draws_nothing_in(self, tmp_path, ptype):
        lay = _layer(ptype)
        lay["if_expr"] = "g == 0"
        spec = _by_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                          "options": {}}, lay])
        for panels, notes in _by_both(tmp_path, spec, _by_rows(2),
                                      "by0_" + ptype):
            assert panels == _BY_PANELS_EMPTY.get(ptype, 2), (ptype, panels)
            want = _BY_NOTE.get(ptype)
            if want:
                assert len(notes) == 1 and notes[0].endswith(
                    f"plot 2 ({ptype}): {want}"), notes
            else:
                assert notes == [], notes

    @pytest.mark.parametrize("ptype", _BY_TYPES)
    def test_a_panel_of_one_observation(self, tmp_path, ptype):
        spec = _by_spec([_layer(ptype)])
        for panels, notes in _by_both(tmp_path, spec, _by_rows(1),
                                      "by1_" + ptype):
            assert panels == _BY_PANELS_ONE.get(ptype, 2), (ptype, panels)
            want = _BY_NOTE.get(ptype)
            if not want:
                assert notes == [], notes
                continue
            got = [n.split(f"plot 1 ({ptype}): ", 1)[-1] for n in notes]
            if ptype in ("lfit", "lfitci"):
                assert got == [want, "insufficient observations"], notes
            else:
                assert got == [want], notes

    @pytest.mark.parametrize("ptype", ["qfit", "lfitci", "qfitci", "lpoly",
                                       "lfit", "kdensity"])
    def test_a_panel_of_two_observations_is_drawn(self, tmp_path, ptype):
        spec = _by_spec([_layer(ptype)])
        for panels, notes in _by_both(tmp_path, spec, _by_rows(2),
                                      "by2_" + ptype):
            assert panels == 2
            assert notes == [], notes

    def test_the_first_plot_that_cannot_draw_decides(self, tmp_path):
        """(lpoly if g==0) (lfit if g==0 | one==1): the empty lpoly leaves
        the second panel out before lfit's one observation is counted, so
        no note is given for it (twoway: P1A-83 "lpoly first")."""
        rows = _by_rows(3)
        for r in rows:
            r["one"] = 0.0
        rows[-1]["one"] = 1.0
        lp = _layer("lpoly")
        lp["if_expr"] = "g == 0"
        lf = _layer("lfit")
        lf["if_expr"] = "g == 0 | one == 1"
        spec = _by_spec([lp, lf])
        for panels, notes in _by_both(tmp_path, spec, rows, "byfirst",
                                      ("y", "x", "g", "one")):
            assert panels == 1
            assert notes == [], notes

    def test_a_weight_not_above_zero_leaves_the_row_out(self, tmp_path):
        rows = _by_rows(3)
        for r in rows:
            r["w"] = 0.0 if r["g"] == 1.0 else 1.0
        rows[-1]["w"] = 2.0
        lay = _layer("lpoly", weight="aweight", wexp="w")
        spec = _by_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                          "options": {}}, lay])
        for panels, _notes in _by_both(tmp_path, spec, rows, "byw",
                                       ("y", "x", "g", "w")):
            assert panels == 1

    def test_every_panel_left_out_draws_one_empty_panel_and_says_so(
            self, tmp_path):
        """dash.ado refuses it, "nothing to graph", r(198); a spec that
        reaches the renderer keeps the page and names it."""
        rows = [{"y": 1.0, "x": 1.0, "g": 0.0},
                {"y": 2.0, "x": 2.0, "g": 1.0}]
        spec = _by_spec([_layer("lpoly")])
        for panels, notes in _by_both(tmp_path, spec, rows, "byall"):
            assert panels == 1
            assert "dash: graph 'g1': nothing to graph." in notes, notes


class TestAByTotalPanelIsAnsweredAsTwowayAnswersIt(helpers_of(_src.TestAByTotalPanelIsAnsweredAsTwowayAnswersIt)):
    @pytest.mark.parametrize("ptype", _BY_TOTAL_TYPES)
    def test_a_one_observation_total_panel_is_left_out(self, tmp_path,
                                                       ptype):
        """One observation in all: its group and the Total panel are both
        left out, and nothing is left to graph."""
        rows = [{"y": 20.0, "x": 2000.0, "g": 0.0}]
        spec = _by_total_spec([_layer(ptype)])
        for panels, notes in _by_both(tmp_path, spec, rows,
                                      "bytot1_" + ptype):
            assert panels == 1, (ptype, panels)
            assert "dash: graph 'g1': nothing to graph." in notes, notes
            ins = [n for n in notes if n.endswith("insufficient observations")]
            assert len(ins) == (2 if ptype in ("lfit", "lfitci") else 0), notes

    @pytest.mark.parametrize("ptype", _BY_TOTAL_TYPES)
    def test_the_total_panel_is_drawn_when_every_group_is_left_out(
            self, tmp_path, ptype):
        rows = [{"y": 20.0, "x": 2000.0, "g": 0.0},
                {"y": 25.0, "x": 3000.0, "g": 1.0}]
        spec = _by_total_spec([_layer(ptype)])
        for panels, notes in _by_both(tmp_path, spec, rows,
                                      "bytot2_" + ptype):
            assert panels == 1, (ptype, panels)
            assert not [n for n in notes if "nothing to graph" in n], notes
            ins = [n for n in notes if n.endswith("insufficient observations")]
            assert len(ins) == (2 if ptype in ("lfit", "lfitci") else 0), notes

    def test_the_total_panel_leaves_out_rows_whose_by_value_is_missing(
            self, tmp_path):
        """lpoly on one row of g 0 and three of g missing: the group and
        the Total panel, which holds the rows whose by() value is not
        missing, are both left out; under missing the missing group and
        the Total panel, of four, are drawn."""
        rows = [{"y": 20.0, "x": 2000.0, "g": 0.0}] + [
            {"y": 25.0 + i, "x": 3000.0 + 100 * i, "g": None}
            for i in range(3)]
        spec = _by_total_spec([_layer("lpoly")])
        for panels, notes in _by_both(tmp_path, spec, rows, "bytotmiss"):
            assert panels == 1
            assert "dash: graph 'g1': nothing to graph." in notes, notes
        spec["graphs"][0]["graph_options"]["by"] = "g, total missing"
        for panels, notes in _by_both(_sub(tmp_path, "m"), spec, rows,
                                      "bytotmiss2"):
            assert panels == 2
            assert not [n for n in notes if "nothing to graph" in n], notes
