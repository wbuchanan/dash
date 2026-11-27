"""The served application's tests of test_fast_defaults.py.

Split from test_fast_defaults.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_fast_defaults.py.
"""
import pytest  # noqa: F401

import test_fast_defaults as _src
from split_helpers import helpers_of
from test_fast_defaults import (  # noqa: F401
    PropertyDescriptor, dr, sys)


class TestThePatchIsOn(helpers_of(_src.TestThePatchIsOn)):
    def test_the_descriptor_is_patched_once(self):
        assert PropertyDescriptor._dash_fast_defaults is True
        real = PropertyDescriptor._dash_real_defaults
        assert dr._dash_fast_defaults() is True
        # A second call (dash_render.py runs again on every dash call)
        # leaves the first patch, wrapping nothing twice.
        assert PropertyDescriptor._dash_real_defaults is real
        assert PropertyDescriptor._get_default is not real[0]
        assert PropertyDescriptor.has_unstable_default is not real[1]

    def test_a_bokeh_without_the_methods_is_left_alone(self, monkeypatch):
        class _Bare:
            pass

        fake = type(sys)("bokeh.core.property.descriptors")
        fake.PropertyDescriptor = _Bare
        monkeypatch.setitem(sys.modules, "bokeh.core.property.descriptors",
                            fake)
        assert dr._dash_fast_defaults() is False
        assert not hasattr(_Bare, "_get_default")
        assert not hasattr(_Bare, "_dash_fast_defaults")

    def test_a_bokeh_that_cannot_be_imported_is_left_alone(self, monkeypatch):
        monkeypatch.setitem(sys.modules, "bokeh.core.property.descriptors",
                            None)
        assert dr._dash_fast_defaults() is False


class TestTheServedAppCarriesIt:
    def test_the_app_copies_the_function_and_calls_it(self, tmp_path):
        import inspect
        import json
        import subprocess
        import textwrap
        import numpy as np
        import pandas as pd
        from conftest import make_data_json, make_spec
        df = pd.DataFrame({"mpg": np.linspace(12.0, 41.0, 12),
                           "weight": np.linspace(1760.0, 4840.0, 12)})
        spec = make_spec([{"type": "scatter", "yvar": "mpg",
                           "xvar": "weight", "options": {}}])
        sp, dp = tmp_path / "spec.json", tmp_path / "data.json"
        ap = tmp_path / "app.py"
        sp.write_text(json.dumps(spec))
        dp.write_text(json.dumps(make_data_json(df)))
        dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
        src = ap.read_text(encoding="utf-8")
        body = textwrap.dedent(inspect.getsource(dr._dash_fast_defaults))
        assert body.strip() in src
        call = "\n_dash_fast_defaults()\n"
        assert call in src
        # After the bokeh imports, so the descriptor it patches is loaded.
        assert src.index("_dash_dep_fail('bokeh', _dash_e)") < src.index(call)
        # The app's own process, with no dash_render, is patched by it.
        probe = (
            "import importlib.util, sys\n"
            "s = importlib.util.spec_from_file_location('dash_app', sys.argv[1])\n"
            "m = importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
            "from bokeh.core.property.descriptors import PropertyDescriptor as P\n"
            "assert 'dash_render' not in sys.modules\n"
            "print(P._dash_fast_defaults, len(m.curdoc().roots) > 0)\n")
        proc = subprocess.run([sys.executable, "-c", probe, str(ap)],
                              capture_output=True, text=True, timeout=120,
                              cwd=str(tmp_path))
        assert proc.returncode == 0, proc.stderr[-2000:]
        assert proc.stdout.split() == ["True", "True"], proc.stdout
