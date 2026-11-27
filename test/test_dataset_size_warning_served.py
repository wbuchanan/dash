"""The served application's tests of test_dataset_size_warning.py.

Split from test_dataset_size_warning.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dataset_size_warning.py.
"""
import pytest  # noqa: F401

from test_dataset_size_warning import (  # noqa: F401
    dr, json, make_data_json, np, pd, warnings)


class TestTheServedAppReportsItToo:
    @pytest.mark.release  # a dataset over the size threshold (WP-30 D)
    def test_the_builder_warns_on_the_same_data(self, tmp_path):
        rng = np.random.default_rng(3)
        n_rows = int(dr._LARGE_DATASET_CELLS // 4) + 5000
        df = pd.DataFrame({f"v{i}": rng.normal(size=n_rows)
                           for i in range(4)})
        sp = tmp_path / "ss.json"
        dp = tmp_path / "sd.json"
        sp.write_text(json.dumps({
            "graphs": [{"name": "g1", "graph_options": {"name": "g1"},
                        "options": {},
                        "plots": [{"type": "scatter", "yvar": "v0",
                                   "xvar": "v1", "options": {}}]}],
            "kpis": [],
            "build_options": {"layout": "auto", "registry": "g1",
                              "level": "95", "formats": {}, "theme": "",
                              "scheme": "", "session_scheme": ""}}))
        dp.write_text(json.dumps(make_data_json(df)))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(str(sp), str(dp)).build(str(tmp_path / "a.py"))
        msgs = [str(w.message) for w in caught]
        assert any("observations" in m for m in msgs), (
            f"`dash build, server' embeds the same data and says nothing: "
            f"{msgs}"
        )
