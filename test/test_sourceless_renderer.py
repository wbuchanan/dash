"""A renderer installed without its source file writes a served app
(WP-32, BUGS.md "A renderer without its source file cannot write a served
app"; GAPS3 K2).

``ServerAppBuilder`` copies the renderer's functions and classes into the
app as their source text (``_dash_source_of``).  Imported from a ``.pyc``
with no ``.py`` beside it, ``inspect.getsource`` has nothing to read and
the build failed with "OSError: source code not available".  Such a build
now writes each copied object as a stub bound to its compiled code, which
travels in the app (``_dash_stub_source``, ``_dash_stub_prelude``): the
app draws the same document, runs only on the Python that wrote it, and a
renderer with its source writes the app as before.
"""
import importlib.util
import os
import py_compile
import shutil
import sys
import warnings

import pytest
from bokeh.document import Document

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import exec_app, load_app  # noqa: E402
from date_axis_residuals_helpers import _digest  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
from common_helpers import _copy_renderer  # noqa: E402


@pytest.fixture(scope="module")
def sourceless(tmp_path_factory):
    """dash_render and each of its parts compiled to a legacy .pyc, the
    .py removed, imported."""
    d = tmp_path_factory.mktemp("pyc")
    name = "dash_render_sourceless_probe"
    py = d / (name + ".py")
    _copy_renderer(d, name + ".py")
    for part in sorted(d.glob("dash_render_*.py")):
        if part != py:
            py_compile.compile(str(part), cfile=str(part) + "c", doraise=True)
            part.unlink()
    for f in os.listdir(_ROOT):
        if f.startswith("dash-") and f.endswith(".scheme"):
            shutil.copyfile(os.path.join(_ROOT, f), d / f)
    pyc = d / (name + ".pyc")
    py_compile.compile(str(py), cfile=str(pyc), doraise=True)
    py.unlink()
    spec = importlib.util.spec_from_file_location(name, str(pyc))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # as an import enters it
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        spec.loader.exec_module(mod)
    yield mod
    sys.modules.pop(name, None)


def _spec():
    return tp._spec(graphs=[
        ("g1", [plot_for("scatter"), plot_for("lfit"), plot_for("lowess")],
         None, {}),
        ("g2", [plot_for("histogram")], None, {})],
        build_options={"filter": "foreign, type(dropdown)"})


def _app(renderer, tmp_path, tag):
    _t, sp, dp = tp._write(_spec())
    out = tmp_path / ("app_%s.py" % tag)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        renderer.ServerAppBuilder(sp, dp).build(str(out))
    return out


def _document(path, tag):
    doc = Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        load_app(str(path), "_sourceless_app_%s" % tag, draw=False).make_document(doc)
    return doc


class TestASourcelessRendererWritesTheApp:

    def test_its_source_is_gone(self, sourceless):
        import inspect
        with pytest.raises(OSError):
            inspect.getsource(sourceless._fit_grid)


