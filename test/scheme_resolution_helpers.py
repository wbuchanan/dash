"""Helpers of ``test/test_scheme_resolution.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_scheme_resolution`` takes
them back by name."""
import ast
import inspect
import os
import re
import sys
import warnings
from bokeh.document import Document
from bokeh.io import curdoc
from bokeh.models import Div, Plot
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from conftest import load_app  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
MODES = ("standalone", "served")
_SENTINEL_BEGIN = "// BEGIN shipped schemes (WP-17)"


def each(argnames, values):
    """Run a check once per value inside ONE test, each value a subtest.

    The decorated function takes *argnames* (comma-separated, like
    ``pytest.mark.parametrize``) plus any fixtures; the test pytest sees
    takes the fixtures and ``subtests`` instead.  Every value is still
    checked and every mismatch reported, without a test item per value --
    for checks that run the same code path for every value."""
    names = [n.strip() for n in argnames.split(",")]

    def deco(check):
        sig = inspect.signature(check)
        params = [q for q in sig.parameters.values() if q.name not in names]
        if "subtests" not in sig.parameters:
            params.append(inspect.Parameter(
                "subtests", inspect.Parameter.POSITIONAL_OR_KEYWORD))

        def run(*args, **kwargs):
            sub = kwargs["subtests"]
            if "subtests" not in sig.parameters:
                del kwargs["subtests"]
            for v in values:
                vals = dict(zip(names, v if len(names) > 1 else (v,)))
                with sub.test(msg=", ".join(f"{k}={x!r}"
                                            for k, x in vals.items())):
                    check(*args, **vals, **kwargs)
        run.__name__ = check.__name__
        run.__qualname__ = check.__qualname__
        run.__doc__ = check.__doc__
        run.__signature__ = sig.replace(parameters=params)
        return run
    return deco
_SENTINEL_END = "// END shipped schemes (WP-17)"


def _standalone(spec):
    """(renderer, page html, warnings) from the saved-dashboard renderer.

    test_mode_parity's ``_standalone`` discards the page; the page is where
    the half-application showed (the css block is written into it)."""
    _, sp, dp = tp._write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        page = r.render()
    curdoc().clear()
    return r, page, sorted(str(w.message) for w in caught)


def _served(spec):
    """(document, module, warnings) from the generated server app, built
    the way test_scheme_rendered_output's ``_served_with_module`` builds it
    but with the build-time and document-time warnings kept."""
    tag, sp, dp = tp._write(spec)
    ap = os.path.join(tp._TMP, f"app_{tag}.py")
    with warnings.catch_warnings(record=True) as built:
        warnings.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mod = load_app(ap, f"_resolution_{tag}", draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        doc = Document()
        mod.make_document(doc)
    curdoc().clear()
    msgs = sorted(str(w.message) for w in list(built) + list(caught))
    return doc, mod, msgs


class _OneFigureAndCss:
    """What a drawn page answers from its ``figures`` and ``scheme``."""

    @property
    def fig(self):
        assert len(self.figures) == 1, f"{len(self.figures)} figures"
        return self.figures[0]

    @property
    def css(self):
        return self.scheme.css_block()


class _Drawn(_OneFigureAndCss):
    """What one mode drew: its figures, its scheme, its KPI Divs' inline
    stylesheets and (standalone) its page."""

    def __init__(self, figures, scheme, div_css, page, warnings_):
        self.figures = figures
        self.scheme = scheme
        self.div_css = div_css
        self.page = page
        self.warnings = warnings_


def _div_css(divs):
    return [ss.css for d in divs for ss in (d.stylesheets or [])
            if hasattr(ss, "css")]


def _draw(spec, mode):
    if mode == "standalone":
        r, page, msgs = _standalone(spec)
        return _Drawn(list(r.figures.values()), r.scheme,
                      _div_css(r.kpi_divs.values()), page, msgs)
    doc, mod, msgs = _served(spec)
    # WP-42 CV-3: a colour key cell is a Plot beside its figure, not one.
    figs = [p for p in doc.select(dict(type=Plot))
            if "dash_key_cell" not in (p.tags or [])]
    return _Drawn(figs, mod._DASH_SCHEME,
                  _div_css(doc.select(dict(type=Div))), None, msgs)


def _extractor_schemes():
    """The extractor's ``SCHEMES`` list, read from its source with ``ast``:
    executing the script would write scripts/__pycache__, which is not
    ignored, and the list is a literal."""
    path = os.path.join(_ROOT, "scripts", "extract_scheme_truth.py")
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "SCHEMES"):
            return ast.literal_eval(node.value)
    raise AssertionError("no module-level `SCHEMES = [...]' in the extractor")


def _ado_block():
    with open(os.path.join(_ROOT, "dash.ado"), encoding="utf-8") as fh:
        text = fh.read()
    i, j = text.find(_SENTINEL_BEGIN), text.find(_SENTINEL_END)
    if i < 0 or j < 0 or j < i:
        return None
    block = text[i + len(_SENTINEL_BEGIN):j]
    # Stata's `///' joins the next line; a list may be wrapped that way.
    return re.sub(r"\s*///[^\n]*\n\s*", " ", block)


def _ado_list(block, macro):
    m = re.search(r"c_local\s+%s\s+`?\"([^\"]*)\"'?" % macro, block)
    assert m, f"no `c_local {macro} \"...\"' between the WP-17 sentinels"
    return m.group(1).split()


def _props_scheme(props):
    """A SchemeParser rebuilt from a property dict with no file behind it,
    exactly as the generated server app rebuilds its scheme."""
    s = dr.SchemeParser.__new__(dr.SchemeParser)
    s._props = dict(props)
    s.name = "props"
    s.is_fallback = False
    s._init_properties()
    return s
