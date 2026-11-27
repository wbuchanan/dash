"""The served application's tests of test_textbox_no_text.py.

Split from test_textbox_no_text.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_textbox_no_text.py.
"""
import pytest  # noqa: F401

import test_textbox_no_text as _src
from split_helpers import helpers_of
from test_textbox_no_text import (  # noqa: F401
    LARGE, MODES, _AUTO, _AUTO_LABELS, _DF, _DUAL, _GONE, _ONE, _PINNED,
    _axis_of, _document, _fig, _figs, _fire, _paths, _records, _right,
    _spec, _y, dr, make_data_json, warnings)


class TestSecondAxisDefaultTitle(helpers_of(_src.TestSecondAxisDefaultTitle)):
    def test_parity_under_ylabel_labsize(self, tmp_path):
        got = []
        for mode in MODES:
            fig, _ = _fig(mode, tmp_path, _DUAL,
                          {"ylabel": ", labsize(large)"})
            a = _right(fig)
            got.append([a.axis_label, a.axis_label_text_font_size,
                        a.axis_label_text_color,
                        a.major_label_text_font_size,
                        a.major_label_text_color])
        assert got[0] == got[1]

    # Parametrized over both formats: written in test_textbox_no_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_default_title = _src.TestSecondAxisDefaultTitle.test_default_title
    test_histogram_on_axis_two = _src.TestSecondAxisDefaultTitle.test_histogram_on_axis_two
    test_no_default_under_by = _src.TestSecondAxisDefaultTitle.test_no_default_under_by
    test_scheme_style = _src.TestSecondAxisDefaultTitle.test_scheme_style
    test_suffix_alone = _src.TestSecondAxisDefaultTitle.test_suffix_alone


class TestEndToEnd(helpers_of(_src.TestEndToEnd)):
    def test_served_app_after_a_filter_move(self, tmp_path):
        spec = _spec(_ONE, {"ytitle": ", size(large)"},
                     filters=[{"var": "y1", "varname": "y1", "type": "range",
                               "exclude": [], "label": ""}])
        doc, _ = _document("served", tmp_path, spec)
        (fig,) = _figs("served", doc)
        assert (_y(fig).axis_label,
                _y(fig).axis_label_text_font_size) == ("y1", LARGE)
        _fire(doc, "y1", (3.0, 12.0))
        assert (_y(fig).axis_label,
                _y(fig).axis_label_text_font_size) == ("y1", LARGE)


class TestTheServedCopy:
    def test_names(self, tmp_path):
        sp, dp, ap = _paths(tmp_path, _spec(_DUAL), make_data_json(_DF))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert "def _textbox_has_text(" in src
        assert "def _dash_textbox_or_default(" in src
        import re as _re
        assert _re.search(r"_dash_add_secondary_axes\(fig, plots, go, g_df,"
                          r"\s*_reported_subopts, gname,\s*var_labels, "
                          # WP-30 P1.23a: date_axes and more may follow.
                          # WP-32 H3: a session's own scheme copy.
                          r"(?:_DASH_SCHEME|_dash_cur_scheme\(\))[,)]", src)


class TestTheFixtureIsPinned:
    @pytest.mark.parametrize("pid", sorted(_PINNED))
    def test_dash_draws_what_twoway_draws(self, pid, tmp_path):
        plots, go, side, want, rot, style = _PINNED[pid]
        probe, recs = _records(pid)
        assert probe["rc"] == 0, probe
        # (1) the fixture: twoway's drawing of the probe.
        first = (want or "").split("\n")[0]
        if want is None:
            gone = [r for r in recs if r[3] == rot and r[0] == _GONE[pid]]
            assert not gone, (pid, gone)
            _c, crecs = _records(probe["control"])
            assert [r for r in crecs if r[3] == rot and r[0] == _GONE[pid]]
        else:
            mine = [r for r in recs if r[0] == first and r[3] == rot]
            assert mine, (pid, first, recs)
            if style == "size":
                crecs = (_records(probe["control"])[1] if probe["control"]
                         else [])
                ctl_sizes = [r[1] for r in crecs
                             if r[0] == first and r[3] == rot]
                # No control (the lone axis probe): the scheme's default
                # title size, measured on every other control.
                base = max(ctl_sizes) if ctl_sizes else 112.56
                assert max(r[1] for r in mine) > base, (pid, mine, ctl_sizes)
            if style == "red":
                assert any(r[2] == "#ff0000" for r in mine), (pid, mine)
            if "\n" in want:
                for line in want.split("\n"):
                    assert any(r[0] == line for r in recs), (pid, line)
        # (2) dash, both modes.
        data = make_data_json(_AUTO, variable_labels=_AUTO_LABELS)
        for mode in MODES:
            obj, _ = _document(mode, tmp_path, _spec(plots, go), data)
            figs = _figs(mode, obj)
            assert figs, (pid, mode)
            for fig in figs:
                label, size, colour = _axis_of(fig, side)
                if want is None:
                    assert not label, (pid, mode, label)
                    continue
                assert label == want, (pid, mode, label)
                if style == "size":
                    assert size == LARGE, (pid, mode, size)
                if style == "red":
                    assert colour == "#ff0000", (pid, mode, colour)


class TestSubOptionsKeepTheDefault(helpers_of(_src.TestSubOptionsKeepTheDefault)):
    # Parametrized over both formats: written in test_textbox_no_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unlabelled_variable_is_styled = _src.TestSubOptionsKeepTheDefault.test_an_unlabelled_variable_is_styled
    test_by_panels = _src.TestSubOptionsKeepTheDefault.test_by_panels
    test_colour_keeps_the_x_title = _src.TestSubOptionsKeepTheDefault.test_colour_keeps_the_x_title
    test_empty_text_with_suffix = _src.TestSubOptionsKeepTheDefault.test_empty_text_with_suffix
    test_every_spelling = _src.TestSubOptionsKeepTheDefault.test_every_spelling
    test_histogram_kdensity = _src.TestSubOptionsKeepTheDefault.test_histogram_kdensity
    test_lone_second_axis = _src.TestSubOptionsKeepTheDefault.test_lone_second_axis
    test_merged_values = _src.TestSubOptionsKeepTheDefault.test_merged_values
    test_size_keeps_the_y_title = _src.TestSubOptionsKeepTheDefault.test_size_keeps_the_y_title
    test_unhonoured_suboption_keeps_title_and_is_named = _src.TestSubOptionsKeepTheDefault.test_unhonoured_suboption_keeps_title_and_is_named


class TestTrailingComma(helpers_of(_src.TestTrailingComma)):
    # Parametrized over both formats: written in test_textbox_no_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_double_comma = _src.TestTrailingComma.test_double_comma
    test_facet_title_keeps_its_panel = _src.TestTrailingComma.test_facet_title_keeps_its_panel
    test_title_family_both_modes = _src.TestTrailingComma.test_title_family_both_modes
