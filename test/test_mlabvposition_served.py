"""The served application's tests of test_mlabvposition.py.

Split from test_mlabvposition.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_mlabvposition.py.
"""
import pytest  # noqa: F401

import test_mlabvposition as _src
from split_helpers import helpers_of

from mlabvposition_helpers import _DATA, _FIX, _TMP, _plot, _write
from test_mlabvposition import (
    Document,
    _clocks_of,
    _models,
    _spec,
    _want,
    dr,
    load_app,
    os,
    warnings)


class TestTheImmediateTypes:
    def test_scatteri_ignores_it(self):
        assert _FIX["probes"]["SI"]["equal_to_ref"] is True
        vals = [[1.0, 1.0, "a"], [2.0, 2.0, "b"]]
        for mode in ("saved", "served"):
            a = _clocks_of(_models(mode, [{"type": "scatteri", "values": vals,
                                           "options": {"mlabvposition":
                                                       "p9"}}]))
            b = _clocks_of(_models(mode, [{"type": "scatteri", "values": vals,
                                           "options": {}}]))
            assert a == b, mode


class TestAfterAFilterMove:
    @pytest.mark.parametrize("case", ["linked", "unlinked", "pcarrow"])
    def test_served_moves(self, case):
        import served_filter_move_helpers as sfm
        df = _DATA.assign(rep=_DATA["pos"])
        ptype = "pcarrow" if case == "pcarrow" else "scatter"
        plots = [_plot(ptype, {"mlabel": "lab", "mlabvposition": "pos"})]
        bo = {"filter": "g, type(dropdown)"}
        if case == "unlinked":
            bo["link"] = "none"
        spec = _spec(plots, None, bo)
        tag, sp, dp = _write(spec, df)
        ap = os.path.join(_TMP, f"app_{tag}.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
            mod = load_app(ap, f"_mlabvpos_mv_{tag}", draw=False)
            doc = Document()
            mod.make_document(doc)
            sfm._move(doc, "Select", "1")
        ms = [m for root in doc.roots for m in root.references()]
        got = _clocks_of(ms)
        want = _want("A")
        kept = {f"R{i + 1}" for i in range(18) if _DATA["g"][i] == 1}
        assert set(got) == kept, sorted(got)
        assert all(got[t] == want[t] for t in got), got


class TestTheServedCopy:
    def test_the_app_defines_the_names(self):
        spec = _spec([_plot("scatter", {"mlabel": "lab",
                                        "mlabvposition": "pos"})])
        tag, sp, dp = _write(spec, _DATA)
        ap = os.path.join(_TMP, f"app_{tag}.py")
        dr.ServerAppBuilder(sp, dp).build(ap)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mod = load_app(ap, f"_mlabvpos_copy_{tag}")
        assert callable(mod._dash_mlabvpos_name)
        assert mod.GlyphMapper._MLABVPOS_VALUES == "__dash_mlabvpos_values"


class TestEveryLabellingType(helpers_of(_src.TestEveryLabellingType)):
    # Parametrized over both formats: written in test_mlabvposition.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_variable_named_like_a_derived_column = _src.TestEveryLabellingType.test_a_variable_named_like_a_derived_column
    test_a_view_keeps_the_rows_clocks = _src.TestEveryLabellingType.test_a_view_keeps_the_rows_clocks
    test_the_range_quirk_is_drawn_per_row = _src.TestEveryLabellingType.test_the_range_quirk_is_drawn_per_row
    test_type = _src.TestEveryLabellingType.test_type


class TestTheSavedAndServedPages(helpers_of(_src.TestTheSavedAndServedPages)):
    # Parametrized over both formats: written in test_mlabvposition.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestTheSavedAndServedPages.test_case
