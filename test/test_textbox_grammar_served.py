"""The served application's tests of test_textbox_grammar.py.

Split from test_textbox_grammar.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_textbox_grammar.py.
"""
import pytest  # noqa: F401

import test_textbox_grammar as _src
from split_helpers import helpers_of
from test_textbox_grammar import (  # noqa: F401
    _DF, _DUAL_Y, _HIST, _KDENS, _ONE, _PLOT, _axes, _both_modes, _in,
    _lone_figure, _second_axis, _y2_axis, dr, json, make_data_json,
    make_spec, truth, warnings)

pytestmark = pytest.mark.batch


class TestSecondAxisTitleIsATextbox(helpers_of(_src.TestSecondAxisTitleIsATextbox)):
    def test_styling_holds_in_either_renderer_order(self, mode):
        """The saved renderer adds the second axis AFTER
        _dash_style_axis_titles; the served template adds it BEFORE.
        Styling inside _dash_add_secondary_axes itself makes the order not
        matter: the font size must be the same string in both."""
        saved = _y2_axis("saved", '"P2", size(large)')
        served = _y2_axis("served", '"P2", size(large)')
        assert saved.axis_label_text_font_size == \
            served.axis_label_text_font_size

    # Parametrized over both formats: written in test_textbox_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_text_lines_size_colour = _src.TestSecondAxisTitleIsATextbox.test_text_lines_size_colour
    test_xtitle2_is_read_the_same_way = _src.TestSecondAxisTitleIsATextbox.test_xtitle2_is_read_the_same_way


class TestAbbreviationsAreSubOptions(helpers_of(_src.TestAbbreviationsAreSubOptions)):
    def test_c_red_is_a_red_title(self, tmp_path):
        saved, served, page = _both_modes(tmp_path, {"title": '"T", c(red)'})
        for got in (saved, served):
            assert got["title"] == "T"
            assert str(got["title_color"]).lower() in ("red", "#ff0000")

    def test_every_size_spelling(self, tmp_path):
        plain, _, _ = _both_modes(_in(tmp_path, "plain"), {"title": '"T"'})
        for i, spelling in enumerate(("si", "siz", "size")):
            saved, served, _ = _both_modes(
                _in(tmp_path, f"sz{i}"),
                {"title": f'"T", {spelling}(huge)'})
            # WP-30 P1.12a (Evidence E4, BR-08.4): twoway's size(large) is
            # 14 pt, the s2color title itself, so the spelling test uses
            # huge (twoway's 20 pt) to tell a styled title from a plain one.
            for got in (saved, served):
                assert got["title"] == "T"
                assert got["title_size"] != plain["title_size"]
                assert got["title_size"] == "20pt"

    def test_a_full_name_and_an_abbreviation_together(self, tmp_path):
        saved1, served1, _ = _both_modes(
            _in(tmp_path, "a"), {"title": '"T", size(large) c(red)'})
        saved2, served2, _ = _both_modes(
            _in(tmp_path, "b"), {"title": '"T", color(red) si(large)'})
        for got in (saved1, served1, saved2, served2):
            assert got["title"] == "T"
            assert str(got["title_color"]).lower() in ("red", "#ff0000")
        assert saved1["title_size"] == saved2["title_size"]


class TestAxisTwoRouting(helpers_of(_src.TestAxisTwoRouting)):
    def test_axis_2_titles_the_right_axis(self):
        for mode in ("saved", "served"):
            fig = _lone_figure(mode, _DUAL_Y,
                               {"name": "fig1",
                                "ytitle": '"Volume", axis(2)'})
            assert fig.yaxis[0].axis_label != "Volume"
            assert _second_axis(fig, "right").axis_label == "Volume"

    def test_lines_and_size_survive_the_route(self):
        for mode in ("saved", "served"):
            fig = _lone_figure(mode, _DUAL_Y,
                               {"name": "fig1",
                                "ytitle": '"a" "b", axis(2)'})
            assert _second_axis(fig, "right").axis_label == "a\nb"
            fig2 = _lone_figure(
                mode, _DUAL_Y,
                {"name": "fig1", "ytitle": '"P2", size(large) axis(2)'})
            ax2 = _second_axis(fig2, "right")
            assert ax2.axis_label == "P2"
            assert ax2.axis_label_text_font_size is not None

    def test_the_route_runs_before_the_lone_rewrite(self):
        for mode in ("saved", "served"):
            plots = [{"type": "scatter", "yvar": "y1", "xvar": "x",
                     "options": {"yaxis": "2"}}]
            fig = _lone_figure(mode, plots,
                               {"name": "fig1",
                                "ytitle": '"Lone", axis(2)'})
            assert len(_axes(fig.left)) == 1
            assert _axes(fig.right) == []
            assert [a.axis_label for a in _axes(fig.left)] == ["Lone"]


class TestPrefixSuffix(helpers_of(_src.TestPrefixSuffix)):
    def test_lone_suffix_and_prefix(self, truth):
        with warnings.catch_warnings(record=True) as rec:
            warnings.simplefilter("always")
            text, opts_ = dr._dash_textbox('"extra", suffix', "ytitle")
        assert text == "extra" and opts_.get("suffix") == "suffix"
        assert not [w for w in rec if "sub-option" in str(w.message)]

        text2, opts2 = dr._dash_textbox('"pre", prefix', "ytitle")
        assert text2 == "pre" and opts2.get("prefix") == "prefix"

        for mode in ("saved", "served"):
            fig = _lone_figure(
                mode, [{"type": "scatter", "yvar": "y1", "xvar": "x",
                       "options": {}}],
                {"name": "fig1", "ytitle": '"extra", suffix'})
            assert fig.yaxis[0].axis_label == "y1\nextra"
        for mode in ("saved", "served"):
            fig = _lone_figure(
                mode, [{"type": "scatter", "yvar": "y1", "xvar": "x",
                       "options": {}}],
                {"name": "fig1", "ytitle": '"pre", prefix'})
            assert fig.yaxis[0].axis_label == "pre\ny1"

        title_text, title_opts = dr._dash_textbox('"T", suffix', "title")
        assert title_text == "T" and title_opts.get("suffix") == "suffix"
        assert truth["probes"]["t_ytitle_suffix"]["added_texts"] == ["extra"]
        assert truth["probes"]["t_ytitle_prefix"]["added_texts"] == ["pre"]


class TestTheServedCopy(helpers_of(_src.TestTheServedCopy)):
    def test_the_names_are_copied(self, tmp_path):
        spec = make_spec([dict(_PLOT)])
        sp, dp, ap = (str(tmp_path / n)
                     for n in ("spec.json", "data.json", "app.py"))
        with open(sp, "w", encoding="utf-8") as fh:
            json.dump(spec, fh)
        with open(dp, "w", encoding="utf-8") as fh:
            json.dump(make_data_json(_DF), fh)
        dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        for name in ("_TEXTBOX_SUBOPTS", "_textbox_canon",
                     "_dash_route_axis_titles", "_DASH_TEXTBOX_HONOURED"):
            assert name in src, name


class TestEmptyTitles(helpers_of(_src.TestEmptyTitles)):
    def test_empty_text_removes_the_title(self, truth):
        for mode in ("saved", "served"):
            fig = _lone_figure(mode, _ONE, {"name": "fig1", "xtitle": '""',
                                            "ytitle": '""'})
            assert fig.xaxis[0].axis_label in ("", None)
            assert fig.yaxis[0].axis_label in ("", None)
        assert set(truth["probes"]["t_both_empty"]["removed_texts"]) == {
            "Mileage (mpg)", "Weight (lbs.)"}

    def test_empty_text_with_a_sub_option(self):
        for mode in ("saved", "served"):
            fig = _lone_figure(mode, _ONE, {"name": "fig1",
                                            "xtitle": '"", size(large)'})
            assert fig.xaxis[0].axis_label in ("", None)

    def test_defaults_stay_when_absent(self):
        for mode in ("saved", "served"):
            assert _lone_figure(mode, _HIST, {"name": "fig1"}) \
                .yaxis[0].axis_label == "Density"
            assert _lone_figure(mode, _KDENS, {"name": "fig1"}) \
                .yaxis[0].axis_label == "kdensity y1"
            assert _lone_figure(mode, _HIST, {"name": "fig1",
                                              "ytitle": '""'}) \
                .yaxis[0].axis_label in ("", None)

    def test_second_axis_empty(self):
        lone = [{"type": "scatter", "yvar": "y1", "xvar": "x",
                 "options": {"yaxis": "2"}}]
        for mode in ("saved", "served"):
            assert _y2_axis(mode, '""').axis_label in ("", None)
            fig = _lone_figure(mode, lone, {"name": "fig1", "ytitle2": '""'})
            assert [a.axis_label or "" for a in _axes(fig.left)] == [""]
