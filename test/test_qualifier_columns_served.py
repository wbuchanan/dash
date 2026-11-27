"""The served application's tests of test_qualifier_columns.py.

Split from test_qualifier_columns.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_qualifier_columns.py.
"""
import pytest  # noqa: F401

import test_qualifier_columns as _src
from split_helpers import helpers_of
from test_qualifier_columns import (  # noqa: F401
    HoverTool, _boom, _graph, _plot, _with_quals, dr, exec_app, json,
    os, parity_quals, sfm, tp, warnings)


class TestTakingTheColumnsOut(helpers_of(_src.TestTakingTheColumnsOut)):
    def test_the_frame_is_selected_by_index_and_the_text_ignored(
            self, parity_quals):
        df, masks = dr._dash_take_qual_columns(parity_quals, self._spec())
        # A slice first, as a filter move or a by() panel hands one on.
        part = df.iloc[3:]
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            out = dr._dash_qualified_frame(part, "this is not Stata", "1/2",
                                           qual=masks["__dashq1"])
        assert list(out.index + 1) == [4, 6, 8, 10]
        lay = dr._dash_layer_frame(df, part, "nor this", "9/9",
                                   qual=masks["__dashq2"])
        assert list(lay.index) == []


class TestBothModesSelectByTheColumn(helpers_of(_src.TestBothModesSelectByTheColumn)):
    def test_the_served_app(self, parity_quals):
        # The app copies its helpers from this module's source, so the
        # translator is replaced in the app itself, in the next test.
        doc, msgs = tp._served(self._spec())
        (fig,) = sfm._figures(doc)
        prof = tp._figure_profile(fig)
        drawn = [g for g in prof["glyphs"] if g.get("coords")]
        rows = []
        for g in drawn:
            xs, ys = g["coords"]["x"][1], g["coords"]["y"][1]
            rows.append(sorted(
                int(tp._DF.index[(tp._DF["weight"] == x)
                                 & (tp._DF["mpg"] == y)][0]) + 1
                for x, y in zip(xs, ys)))
        assert rows == [[2, 4, 6, 8, 10], [2]]
        assert not [m for m in msgs if "skipped" in m]

    def test_the_served_app_has_no_translation_to_reach(self, parity_quals,
                                                       tmp_path):
        """The generated app's own copies: its translator replaced by one
        that fails, and the session still draws."""
        sp, dp = tp._write(self._spec())[1:]
        ap = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        attach = "if __name__ != '__main__':\n    make_document(curdoc())"
        ns = {"__name__": "_qc_app"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec_app(src.replace(attach, "pass"), "_qc_app.py", ns)
        ns["_stata_if_to_pandas"] = _boom
        ns["_validate_if_expr"] = _boom
        from bokeh.document import Document
        doc = Document()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ns["make_document"](doc)
        assert sfm._figures(doc)

    def test_a_kpi_reads_its_column_in_both_modes(self, parity_quals):
        # mean(mpg) over rows 1-3: (22 + 17 + 25) / 3.
        spec = self._spec(kpis=[tp._kpi(stat="mean", var="mpg",
                                        fmt="%9.4f",
                                        qual_col="__dashq2")])
        r, _ = tp._standalone(spec)
        saved = tp._kpi_card(r.kpi_divs["k1"].text)
        doc, _ = tp._served(spec)
        served = sfm._served_cards(doc)
        assert saved[1] == served["k1"] == "21.3333"


class TestAServedFilterMoveKeepsALayersColumn(helpers_of(_src.TestAServedFilterMoveKeepsALayersColumn)):
    def test_before_and_after_the_move(self):
        doc, msgs = tp._served(self._SPEC)
        (fig,) = sfm._figures(doc)
        before, _ = sfm.TestTheReportedCase._observations(
            tp._figure_profile(fig))
        assert before == list(range(40, 61))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sfm._move(doc, "Select", "Foreign")
        obs, ends = sfm.TestTheReportedCase._observations(
            tp._figure_profile(fig))
        assert obs == list(range(53, 61)), obs
        assert ends == ((2020.0, 2830.0), (27.1737, 19.352)), ends

    def test_the_graphs_column_survives_a_move_too(self, monkeypatch):
        spec = tp._spec(graphs=[_graph([_plot("scatter")], "__dashq1")],
                        build_options={"filter": "foreign, type(dropdown)"})
        doc, _ = tp._served(spec)
        (fig,) = sfm._figures(doc)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sfm._move(doc, "Select", "Foreign")
        sc = tp._figure_profile(fig)["glyphs"][0]
        auto = sfm._auto()
        obs = sorted(int(auto.index[(auto["weight"] == w)
                                    & (auto["mpg"] == m)][0]) + 1
                     for w, m in zip(sc["coords"]["x"][1],
                                     sc["coords"]["y"][1]))
        assert obs == list(range(53, 61)), obs


class TestATotalPanelReadsItsOwnColumn(helpers_of(_src.TestATotalPanelReadsItsOwnColumn)):
    def test_the_served_app(self):
        doc, _ = tp._served(self._spec())
        got = self._by_label(sfm._figures(doc))
        assert got == {"Domestic": [1], "Foreign": [2], "Total": [5, 6, 7]}

    def test_a_served_filter_move_keeps_the_total_column(self):
        doc, _ = tp._served(self._spec(
            build_options={"filter": "foreign, type(dropdown)"}))
        figs = sfm._figures(doc)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sfm._move(doc, "Select", "Foreign")
        got = self._by_label(figs)
        assert got["Total"] == [6], got
        assert got["Foreign"] == [2], got

    def test_a_total_panel_with_rows_when_no_group_has_one(self):
        """twoway draws the Total panel alone when the groups' column
        selects no row and the Total panel's does (RunGraph skips each
        empty group, then draws Total)."""
        df = _with_quals(tp._DF.drop(columns=["__dashq1", "__dashq2"]),
                         __dashq1=[], __dashq2=[5, 6, 7])
        tp._DF = df
        r, _ = tp._standalone(self._spec())
        assert self._by_label(r.figures.values()) == {"Total": [5, 6, 7]}
        doc, _ = tp._served(self._spec())
        assert self._by_label(sfm._figures(doc)) == {"Total": [5, 6, 7]}


class TestTheColumnsNeverReachTheUser(helpers_of(_src.TestTheColumnsNeverReachTheUser)):
    def test_not_in_a_tooltip(self, parity_quals):
        r, _m, _p = self._saved()
        doc, _ = tp._served(self._spec())
        tips = []
        for fig in list(r.figures.values()) + sfm._figures(doc):
            for t in fig.select({"type": HoverTool}):
                tips.append(json.dumps(t.tooltips, default=str))
        assert tips
        assert not [t for t in tips if "__dashq" in t]

    def test_not_among_a_filters_choices(self, parity_quals):
        doc, _ = tp._served(self._spec())
        wid = tp._widgets_of(doc)
        assert wid
        for w in wid:
            assert "__dashq" not in json.dumps(
                getattr(w, "options", []), default=str)
            assert not str(getattr(w, "_dash_var", "")).startswith("__dashq")

    def test_a_filter_on_a_qualifier_column_draws_no_widget(
            self, parity_quals):
        spec = self._spec()
        spec["build_options"]["filter"] = "__dashq1, type(dropdown)"
        r, _m, page = tp._standalone_page(spec)
        assert "__dashq" not in page
        doc, _ = tp._served(spec)
        assert not tp._widgets_of(doc)

    def test_not_in_the_csv_download(self, parity_quals):
        r, _m, _p = self._saved()
        meta = dr._dash_csv_meta(r.df.columns, r.formats, {}, {}, {})
        assert not [c for c in meta["columns"] if c.startswith("__dashq")]
        doc, _ = tp._served(self._spec())
        assert "__dashq" not in json.dumps(doc.to_json(), default=str)

    def test_not_in_the_served_document_at_all(self, parity_quals):
        doc, _ = tp._served(self._spec())
        assert "__dashq" not in json.dumps(doc.to_json(), default=str)

    def test_not_in_a_note_or_axis(self, parity_quals):
        r, msgs, _p = self._saved()
        doc, smsgs = tp._served(self._spec())
        assert not [m for m in msgs + smsgs if "__dashq" in m]
        for fig in list(r.figures.values()) + sfm._figures(doc):
            for ax in list(fig.xaxis) + list(fig.yaxis):
                assert "__dashq" not in str(ax.axis_label or "")


class TestAdversarialQualifierColumns(helpers_of(_src.TestAdversarialQualifierColumns)):
    @pytest.mark.parametrize("name", [
        "foreign",                       # a user's variable, read as a mask
        "__dashq1) | (foreign",          # an injection in the name
        "__dashq" + "9" * 5000,          # an exhausting name
    ])
    def test_both_modes_refuse_a_bad_name(self, parity_quals, name):
        spec = tp._spec(graphs=[_graph([_plot()], name)])
        with pytest.raises(ValueError, match="qualifier column"):
            tp._standalone(spec)
        with pytest.raises(ValueError, match="qualifier column"):
            tp._served(spec)

    def test_both_modes_refuse_a_value_other_than_0_and_1(self,
                                                          monkeypatch):
        df = _with_quals(tp._DF, __dashq1=[1, 2])
        df.loc[4, "__dashq1"] = 7.0
        monkeypatch.setattr(tp, "_DF", df)
        spec = tp._spec(graphs=[_graph([_plot()], "__dashq1")])
        with pytest.raises(ValueError, match="other than 0"):
            tp._standalone(spec)
        with pytest.raises(ValueError, match="other than 0"):
            tp._served(spec)
