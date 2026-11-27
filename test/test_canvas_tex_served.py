"""The served application's tests of test_canvas_tex.py.

Split from test_canvas_tex.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_canvas_tex.py.
"""
import pytest  # noqa: F401

import test_canvas_tex as _src
from split_helpers import helpers_of
from test_canvas_tex import (  # noqa: F401
    _app_source, _fire, _lfit_spec, _live, _refs, _served, _sink_texts,
    _spec, _widgets_of, bm, dr, inspect, plot_for, re, textwrap)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_text_is_unchanged_by_a_move(self):
        doc, _ = _served(_lfit_spec(self._GO))

        def snap():
            out = []
            for m in _refs(doc.roots):
                if dr._dash_graph_text_props(m):
                    for t in _sink_texts(m):
                        out.append((type(m).__name__, t))
            return sorted(out)

        before = snap()
        assert before
        sel = [w for w in _widgets_of(doc) if isinstance(w, bm.Select)][0]
        raw = [v for v, lab in sel.options if lab == "Foreign"]
        _fire(sel, raw[0])
        assert snap() == before
        for _k, t in before:
            assert not _live(t), t


class TestTheServedApp(helpers_of(_src.TestTheServedApp)):
    def test_make_document_runs_the_pass_after_the_panels_and_before_the_widgets(  # noqa: E501
            self, tmp_path):
        src = _app_source(tmp_path, _spec(
            [plot_for("scatter")], {"filter": "foreign, type(dropdown)"},
            {"by": "foreign"}))
        call = src.find("\n    _dash_finish_graph_text(figures)\n")
        assert call > 0
        assert src.rfind("_dash_share_by_scales([figures[_f]") < call
        # Flipped (WP-30 P1.15a): the anchor was the panel-title join,
        # which is gone; the label row is drawn by _dash_by_panel_label.
        assert 0 < src.find("_dash_by_panel_label(fig, _fac_label") < call
        assert call < src.find(
            "# ---- Persist per-graph qualifier metadata")
        assert call < src.find("# ---- Filter widgets + Python callbacks ----")

    def test_the_pass_travels_by_source(self, tmp_path):
        src = _app_source(tmp_path, _spec([plot_for("scatter")]))
        for fn in ("_dash_finish_graph_text", "_dash_graph_text_models",
                   "_dash_graph_text_props", "_dash_finish_text_value"):
            body = textwrap.dedent(inspect.getsource(getattr(dr, fn)))
            assert body in src, fn
        assert re.search(r"^_DASH_GRAPH_TEXT_SINKS = ", src, re.M)
        assert re.search(r"^_DASH_GRAPH_TEXT_DONE = ", src, re.M)


class TestBothModes(helpers_of(_src.TestBothModes)):
    # Parametrized over both formats: written in test_canvas_tex.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_pair_formed_by_the_panel_join_is_broken = _src.TestBothModes.test_a_pair_formed_by_the_panel_join_is_broken
    test_every_canvas_model_is_finished = _src.TestBothModes.test_every_canvas_model_is_finished
    test_the_colour_key_text = _src.TestBothModes.test_the_colour_key_text
