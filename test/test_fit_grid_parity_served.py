"""The served application's tests of test_fit_grid_parity.py.

Split from test_fit_grid_parity.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_fit_grid_parity.py.
"""
import pytest  # noqa: F401

from test_fit_grid_parity import (  # noqa: F401
    ColumnDataSource, Document, _M, _SEQ, _W, _grid, dr, gm, importlib,
    json, make_data_json, np, src, warnings)


class TestTheServedFitUsesTheSameGrid:
    @staticmethod
    def _served(tmp_path, ptype, options=None):
        tag = next(_SEQ)
        sp = tmp_path / f"s_{tag}.json"
        dp = tmp_path / f"d_{tag}.json"
        sp.write_text(json.dumps({
            "graphs": [{"name": "g1", "graph_options": {"name": "g1"},
                        "options": {},
                        "plots": [{"type": ptype, "yvar": "mpg",
                                   "xvar": "weight",
                                   "options": options or {}}]}],
            "kpis": [],
            "build_options": {"layout": "auto", "registry": "g1",
                              "level": "95", "formats": {}, "theme": "",
                              "scheme": "", "session_scheme": ""}}))
        import pandas as pd
        dp.write_text(json.dumps(make_data_json(
            pd.DataFrame({"mpg": _M, "weight": _W}))))
        ap = tmp_path / f"a_{tag}.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
        ms = importlib.util.spec_from_file_location(f"_fg_{tag}", str(ap))
        mod = importlib.util.module_from_spec(ms)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ms.loader.exec_module(mod)
            doc = Document()
            mod.make_document(doc)
        for m in doc.select({"type": ColumnDataSource}):
            if "x" in m.data and len(m.data["x"]) > 2:
                return np.asarray(m.data["x"], dtype=float)
        raise AssertionError(f"no fitted-line source found for {ptype}")

    @pytest.mark.parametrize("ptype", ["lfit", "qfit"])
    def test_the_two_modes_draw_at_the_same_x(self, gm, src, tmp_path, ptype):
        np.testing.assert_allclose(
            self._served(tmp_path, ptype), _grid(gm, ptype, src),
            err_msg=f"served {ptype} is drawn at different x values from the "
                    f"saved one")

    @pytest.mark.parametrize("ptype", ["lfit", "qfit"])
    def test_n_reaches_the_served_fit(self, gm, src, tmp_path, ptype):
        assert len(self._served(tmp_path, ptype, {"n": "25"})) == 25, (
            f"n() does not reach the served {ptype}"
        )
