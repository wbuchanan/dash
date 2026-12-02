"""The served application's tests of test_dropdown_values.py.

Split from test_dropdown_values.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dropdown_values.py.
"""
import pytest  # noqa: F401

import test_dropdown_values as _src
from split_helpers import helpers_of
from test_dropdown_values import (
    JsSession,
    _write_inputs,
    dr,
    json,
    make_spec,
    mask_parity,
    np,
    os,
    pd,
    render_models,
    warnings)
import mode_parity_helpers as tp  # noqa: E402
import filter_exclude_helpers as tfe  # noqa: E402


class TestOneRule(helpers_of(_src.TestOneRule)):
    def test_node_and_pandas_agree(self):
        df = self._df()
        s_spec = {"varname": "s", "type": "dropdown", "sentinel": "__all__",
                  "numeric": False}
        x_spec = {"varname": "x", "type": "dropdown", "sentinel": "__all__",
                  "numeric": True}
        for text in ["01", "1", "1.0", " 2", "None", "nan", "NaT", ""]:
            js_mask, py_mask = mask_parity(df, [s_spec], [text])
            want = [v == text for v in df["s"]]
            assert js_mask == want, (text, js_mask, want)
            assert py_mask == want, (text, py_mask, want)
        for val in [5e-05, 1e21, float(np.float32(0.1))]:
            js_mask, py_mask = mask_parity(df, [x_spec], [val])
            want = [v == val for v in df["x"]]
            assert js_mask == want, (val, js_mask, want)
            assert py_mask == want, (val, py_mask, want)

    def test_two_values_sharing_a_label_select_both(self):
        # mask_parity's synthetic Select carries no _dash_groups (S03's
        # helper is groups-agnostic); the served side of THIS rule is
        # exercised directly through _dash_frame_filter_mask with a widget
        # that carries them (per test/js_runner.py's own note: wrap a
        # missing accessor in a test-local helper rather than editing a
        # section this one does not own).
        class W:
            _dash_var, _dash_ftype, _dash_sentinel = None, "dropdown", "__all__"

            def __init__(self, var, value, groups):
                self._dash_var, self.value = var, value
                self._dash_groups = groups

        x = pd.DataFrame({"x": [1.2, 1.4, 2.0]})
        groups = [[1.2, 1.4], [2.0]]
        spec = {"varname": "x", "type": "dropdown", "sentinel": "__all__",
                "numeric": True, "groups": groups}
        js_mask, _ = mask_parity(x, [spec], [1.2])
        assert js_mask == [True, True, False]
        py_direct = dr._dash_frame_filter_mask(
            x, [W("x", 1.2, {1.2: (1.2, 1.4), 2.0: (2.0,)})])
        assert py_direct.tolist() == [True, True, False]

        y = pd.DataFrame({
            "y": [float(np.float32(0.1)), 0.1000000015, 0.5]})
        ygroups = [[float(np.float32(0.1)), 0.1000000015], [0.5]]
        yspec = {"varname": "y", "type": "dropdown", "sentinel": "__all__",
                 "numeric": True, "groups": ygroups}
        js_mask, _ = mask_parity(y, [yspec], [float(np.float32(0.1))])
        assert js_mask == [True, True, False]
        py_direct = dr._dash_frame_filter_mask(y, [W(
            "y", float(np.float32(0.1)),
            {float(np.float32(0.1)): (float(np.float32(0.1)), 0.1000000015),
             0.5: (0.5,)})])
        assert py_direct.tolist() == [True, True, False]

    def test_a_hostile_text_value_is_data(self):
        df = pd.DataFrame({"s": ["__proto__", "<script>", 'a"b']})
        for text in ["__proto__", "<script>", 'a"b']:
            spec = {"varname": "s", "type": "dropdown",
                    "sentinel": "__all__", "numeric": False}
            js_mask, py_mask = mask_parity(df, [spec], [text])
            want = [v == text for v in df["s"]]
            assert js_mask == want
            assert py_mask == want


class TestBothModes:

    def _spec_and_data(self, tmp_path):
        df = pd.DataFrame({
            "y": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "s": ["01", "nan", "", "01", "01", "nan"],
            "x": [5e-05, 1e21, 1.0, 5e-05, 2.0, 1e21],
        })
        spec = make_spec(
            [{"type": "scatter", "yvar": "y", "xvar": "y", "options": {}}],
            filters=[{"varname": "s", "type": "dropdown"},
                    {"varname": "x", "type": "dropdown"}])
        sp, dp = _write_inputs(tmp_path, spec, df)
        data = json.load(open(dp))
        data["StataJSON"]["variableIsString"]["s"] = True
        data["StataJSON"]["variableTypeIsString"]["s"] = True
        with open(dp, "w") as fh:
            json.dump(data, fh)
        return sp, dp

    def test_both_modes_select_the_same_rows(self, tmp_path):
        sp, dp = self._spec_and_data(tmp_path)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr.DashRenderer(sp, dp)
            render_models(r)
        [w_s, w_x] = r.filter_widgets
        cb_of = dict(zip(r.filter_widgets, r.filter_callbacks))
        [gsrc] = list(r.sources.values())

        cases = [(w_s, "01", 3), (w_s, "nan", 2), (w_s, "", 1),
                 (w_x, 5e-05, 2), (w_x, 1e21, 2)]
        for w, val, n in cases:
            other = w_x if w is w_s else w_s
            other.value = other._dash_sentinel
            sess = JsSession(r.filter_callbacks)
            sess.set(w, val)
            sess.run(cb_of[w])
            assert sess.rows(gsrc) == n, (val, sess.rows(gsrc))

        app = os.path.join(str(tmp_path), "app_both.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            from adversarial_matrix_helpers import _load_app
            ns = _load_app(fh.read(), "dropdown_both")
        from bokeh.document import Document
        from bokeh.models import Select
        doc = Document()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ns["make_document"](doc)
        served_widgets = list(doc.select({"type": Select}))
        varname_of = {w_s: "s", w_x: "x"}
        for w_val, val, n in cases:
            var = varname_of[w_val]
            [sw] = [w for w in served_widgets if w._dash_var == var]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tp._fire(sw, val)
            [fig] = [f for f in tp._walk_models(doc)
                     if type(f).__name__ == "figure"]
            src = tfe._renderer_source(fig)
            assert tfe._rows(src) == n, (var, val, n, tfe._rows(src))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tp._fire(sw, sw._dash_sentinel)
