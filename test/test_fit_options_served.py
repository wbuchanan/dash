"""The served application's tests of test_fit_options.py.

Split from test_fit_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_fit_options.py.
"""
import pytest  # noqa: F401

import test_fit_options as _src
from split_helpers import helpers_of
from test_fit_options import (  # noqa: F401
    GlyphRenderer, Plot, _MOVES, _PTS, _fire, _pts_plot, _served, _spec,
    _widgets_of, _ys, dr, drawn_renderers, plot_for, warnings)


class TestEstoptsPoints(helpers_of(_src.TestEstoptsPoints)):
    def test_served_move_keeps_points(self):
        doc, _ = _served(_spec([plot_for("scatter"), _pts_plot("lfit")],
                               {"filter": _MOVES[0][1]}))
        sel = [w for w in _widgets_of(doc) if type(w).__name__ == "Select"]
        raw = [v for v, lab in sel[0].options if lab == "Foreign"][0]
        dr._DASH_NOTED.clear()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            _fire(sel[0], raw)
            _fire(sel[0], raw)
        figs = [m for m in doc.models if isinstance(m, Plot)
                and any(isinstance(x, GlyphRenderer) for x in drawn_renderers(m))]
        lines = [x for x in drawn_renderers(figs[0])
                 if type(getattr(x, "glyph", None)).__name__ == "Line"]
        assert _ys(lines[-1]) == _PTS["y"]
        # Flipped (WP-32, BUGS.md "Found by the runtime-notes parity
        # entry: a fit drawn from Stata's points is stale after a move and
        # the served page does not say so"): the app wrote one note to the
        # server's log, which no reader of the page sees; the page now
        # shows the saved page's cue -- the key's suffix, the caption and a
        # status line worded for dash serve -- and the log says nothing.
        notes = [str(c.message) for c in caught
                 if "is drawn as registered" in str(c.message)]
        assert notes == [], notes
        keys = [str(it.label.get("value") if isinstance(it.label, dict)
                    else getattr(it.label, "value", it.label))
                for m in doc.models if type(m).__name__ == "LegendItem"
                for it in [m]]
        assert "Fitted values" + dr._DASH_STALE_SUFFIX["fit"] in keys, keys
        cues = [m for m in doc.models if type(m).__name__ == "Title"
                and m.text == dr._DASH_STALE_CUE_TEXT]
        assert [c.visible for c in cues] == [True], cues
        status = [m for m in doc.models if type(m).__name__ == "Div"
                  and m.text == dr._DASH_STALE_SERVED_HTML]
        assert [d.visible for d in status] == [True], status

    def test_served_move_back_clears_the_cue(self):
        """Every row kept again: the layer is Stata's fit of them, so the
        served cue is taken off (the saved page's rule, P0.17)."""
        doc, _ = _served(_spec([plot_for("scatter"), _pts_plot("lfit")],
                               {"filter": _MOVES[0][1]}))
        sel = [w for w in _widgets_of(doc) if type(w).__name__ == "Select"]
        raw = [v for v, lab in sel[0].options if lab == "Foreign"][0]
        first = sel[0].value
        _fire(sel[0], raw)
        _fire(sel[0], first)
        cues = [m for m in doc.models if type(m).__name__ == "Title"
                and m.text == dr._DASH_STALE_CUE_TEXT]
        assert cues and not any(c.visible for c in cues)
        keys = [str(m.label.get("value") if isinstance(m.label, dict)
                    else getattr(m.label, "value", m.label))
                for m in doc.models if type(m).__name__ == "LegendItem"]
        assert "Fitted values" in keys, keys

    # Parametrized over both formats: written in test_fit_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_points_are_drawn_as_stored = _src.TestEstoptsPoints.test_points_are_drawn_as_stored


class TestTheServedStaleCue(helpers_of(_src.TestTheServedStaleCue)):
    def test_models_give_one_caption_per_figure_and_one_status(self):
        fig, _l, _d, aggs = self._agg()
        aggs[("g1", 2)] = {"frozen": [_l], "fig": fig}
        status = dr._dash_points_stale_models(aggs)
        assert status.text == dr._DASH_STALE_SERVED_HTML
        assert status.visible is False
        assert fig.above[0] is aggs[("g1", 1)]["cue"] \
            is aggs[("g1", 2)]["cue"]
        assert len([m for m in fig.above
                    if m.text == dr._DASH_STALE_CUE_TEXT]) == 1
        assert "cue" not in aggs[("g1", 0)]

    def test_models_are_none_without_a_points_layer(self):
        assert dr._dash_points_stale_models({("g", 0): {"sources": []}}) \
            is None

    def test_follow_marks_a_stale_layer_and_clears_it(self):
        fig, _l, _d, aggs = self._agg()
        status = dr._dash_points_stale_models(aggs)
        aggs[("g1", 1)]["stale"] = True
        dr._dash_points_stale_follow(aggs)
        assert self._keys(fig) == ["Fitted values (unfiltered)", "Mileage"]
        assert fig.above[0].visible and status.visible
        dr._dash_points_stale_follow(aggs)   # twice: one suffix
        assert self._keys(fig)[0] == "Fitted values (unfiltered)"
        aggs[("g1", 1)]["stale"] = False
        dr._dash_points_stale_follow(aggs)
        assert self._keys(fig) == ["Fitted values", "Mileage"]
        assert not fig.above[0].visible and not status.visible


class TestTheServedCopy:

    def test_names_defined(self):
        from mode_parity_helpers import _write
        _, sp, dp = _write(_spec([plot_for("lfit")]))
        ap = sp[:-5] + "_app.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert "def _dash_fit_points_of(" in src


class TestAtobs(helpers_of(_src.TestAtobs)):
    # Parametrized over both formats: written in test_fit_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_layer_is_drawn_at_the_observed_x = _src.TestAtobs.test_the_layer_is_drawn_at_the_observed_x


class TestFitplotCiplot(helpers_of(_src.TestFitplotCiplot)):
    # Parametrized over both formats: written in test_fit_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ciplot_rcap_draws_caps = _src.TestFitplotCiplot.test_ciplot_rcap_draws_caps
    test_ciplot_yx_type_draws_the_lower_limit = _src.TestFitplotCiplot.test_ciplot_yx_type_draws_the_lower_limit
    test_each_ci_type = _src.TestFitplotCiplot.test_each_ci_type
    test_fitplot_scatter = _src.TestFitplotCiplot.test_fitplot_scatter


class TestNofit(helpers_of(_src.TestNofit)):
    # Parametrized over both formats: written in test_fit_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_line_hidden_band_kept = _src.TestNofit.test_line_hidden_band_kept
