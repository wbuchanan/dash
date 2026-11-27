"""The served application's tests of test_scheme_quoted_values.py.

Split from test_scheme_quoted_values.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_quoted_values.py.
"""
import pytest  # noqa: F401

import test_scheme_quoted_values as _src
from split_helpers import helpers_of
from test_scheme_quoted_values import (  # noqa: F401
    GlyphRenderer, _build_doc, _first_glyph_colour,
    _served_build_options, _write_scheme, dr, json, make_data_json, pd,
    render_models, warnings)


class TestQuotedValuesAreRead(helpers_of(_src.TestQuotedValuesAreRead)):
    def test_both_modes_draw_the_quoted_background_and_p1(self, tmp_path,
                                                           monkeypatch):
        monkeypatch.chdir(tmp_path)
        _write_scheme(tmp_path)
        plots = [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                  "options": {}}]
        df = pd.DataFrame({"mpg": [22.0, 18.0, 25.0],
                           "weight": [2930.0, 3350.0, 2200.0]})
        spec = {"graphs": [{"name": "g1", "graph_options": {"name": "g1"},
                            "plots": plots, "options": {}}],
                "kpis": [],
                "build_options": _served_build_options({"scheme": "myquoted"})}
        sp_path = tmp_path / "spec.json"
        dp_path = tmp_path / "data.json"
        sp_path.write_text(json.dumps(spec))
        dp_path.write_text(json.dumps(make_data_json(df)))

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            renderer = dr.DashRenderer(str(sp_path), str(dp_path))
            render_models(renderer)
        assert caught == [], [str(w.message) for w in caught]
        assert renderer.scheme.background_color == "#ff0000"
        assert renderer.scheme.p_colors[0] == "#1a476f"
        fig = renderer.figures["g1"]
        colours = [getattr(r.glyph, "fill_color", None).lower()
                   for r in fig.renderers if isinstance(r, GlyphRenderer)
                   and isinstance(getattr(r.glyph, "fill_color", None), str)]
        assert "#1a476f" in colours, colours

        doc = _build_doc(tmp_path, {"scheme": "myquoted"}, plots=plots)
        assert _first_glyph_colour(doc) == "#1a476f"

        app_path = tmp_path / "app_probe.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(str(sp_path), str(dp_path)).build(str(app_path))
        app_src = app_path.read_text(encoding="utf-8")
        import importlib.util
        mspec = importlib.util.spec_from_file_location("_s06_app", str(app_path))
        mod = importlib.util.module_from_spec(mspec)
        mspec.loader.exec_module(mod)
        assert mod._SCHEME_PROPS["color p1"] == "26 71 111 %20"
        del app_src
