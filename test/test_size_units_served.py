"""The served application's tests of test_size_units.py.

Split from test_size_units.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_size_units.py.
"""
import pytest  # noqa: F401

import test_size_units as _src
from split_helpers import helpers_of
from test_size_units import (  # noqa: F401
    _OFFSET_PARAMS, _SIZE_PARAMS, _every_probe, _is_figure, _sizes, dr,
    render_models, warnings)

pytestmark = pytest.mark.batch


class TestBothModesAfterAMove(helpers_of(_src.TestBothModesAfterAMove)):
    def test_sizes_survive_a_move(self, tmp_path):
        from test_served_linked_views import _served_doc, _fire
        from test_adversarial_matrix import _write_inputs
        graph = {"plots": [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {"msize": "large"}},
            {"type": "scatter", "yvar": "price", "xvar": "weight",
             "options": {"mlabel": "foreign", "mlabgap": "5",
                         "yaxis": "2"}}],
            "graph_options": {"name": "g1", "title": '"T", size(*2)',
                              "ylabel": ", labsize(5)",
                              "legend": "size(large)"},
            "if_expr": "", "in_expr": ""}
        spec = {"graphs": [graph], "kpis": [],
                "build_options": {"layout": "auto", "link": "", "theme": "",
                                  "title": "", "subtitle": "",
                                  "filter": "weight, type(range)",
                                  "registry": "g1"}}
        doc = _served_doc(tmp_path, spec)
        [fig] = [m for root in doc.roots for m in root.references()
                 if _is_figure(m)]
        before = _sizes(fig)
        _fire(doc, "weight", (2000.0, 3500.0))
        assert _sizes(fig) == before
        sp, dp = _write_inputs(tmp_path, spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp)
            render_models(r)
        [saved] = list(r.figures.values())
        assert _sizes(saved) == before
        # twoway's values: msize(large) 2.4306 units, the second layer's
        # label (medium marker) radius 2.933 + 5 units 19.2 px, title 2 x
        # 14pt, labsize(5) 14.4pt, legend large 14pt.
        assert before["markers"][0] == pytest.approx(9.3335, abs=1e-3)
        [lab] = before["labels"]
        assert lab[0] == pytest.approx(22.133, abs=0.01)
        assert before["title"] == "28pt"
        assert before["ticks"][0] == "14.4pt"
        assert before["legend"] and set(before["legend"]) == {"14pt"}


class TestStataRatios(helpers_of(_src.TestStataRatios)):
    @pytest.mark.parametrize("mode,group", _SIZE_PARAMS)
    def test_sizes(self, mode, group, tmp_path):
        """Every size probe of the group; the failing probe ids are listed
        together."""
        _every_probe(group, self._one_size, mode, tmp_path)

    @pytest.mark.parametrize("mode,group", _OFFSET_PARAMS)
    def test_label_offsets(self, mode, group, tmp_path):
        """Every label-offset probe of the group, listed together on
        failure."""
        _every_probe(group, self._one_offset, mode, tmp_path)
