"""Helpers of ``test/test_by_text.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_by_text`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import types
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from by_panel_probe import by_grid
from conftest import load_app, memo_build  # noqa: E402
_FIXTURE = os.path.join(_HERE, "fixtures", "by_text_truth.json")
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_by_text_")
_TRUTH = None
#: {"<probe>": "<GAPS4 id>", "<probe>:text": ..., "<probe>:offset": ...}
#: (WP-33 BY-24, D-33-12.g as ruled in D44, D-33-10.a): a probe whose side
#: or alignment differs from twoway's (TestPlacementMatchesTwoway, plain
#: key), whose overall texts do (TestOverallTextMatchesTwoway, ":text") and
#: whose corner offset does
#: (test_legend_span_browser.py::TestByTitlesAtPosition, ":offset").
BY_POSITION_KNOWN = {
}
#: Differences a ruling keeps (D-33-10.a's companion dict; empty).
BY_POSITION_DELIBERATE = {}
from conftest import render_models  # noqa: E402


def _truth():
    global _TRUTH
    if _TRUTH is None:
        with open(_FIXTURE, encoding="utf-8") as fh:
            _TRUTH = json.load(fh)
    return _TRUTH


def _spec(go, if_expr="", scheme="", filt=""):
    go = dict(go)
    go["name"] = "g1"
    g = {"name": "g1", "graph_options": go, "options": dict(go),
         "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                    "options": {}}],
         "if_expr": if_expr, "in_expr": ""}
    return {"graphs": [g], "kpis": [],
            "build_options": {
                "layout": "auto", "link": "", "filter": filt, "theme": "",
                "scheme": scheme, "session_scheme": "", "title": "",
                "subtitle": "", "registry": "g1", "tabs": "",
                "filter_position": "top", "level": "95", "formats": {}}}


def _probe_spec(probe):
    """The dash spec of one fixture probe: `twoway scatter mpg weight
    <if>, <options>', its title/subtitle/note/caption/by as graph options
    and its scheme as the build's."""
    go, scheme = {}, ""
    for tok in dr._dash_by_tokens(probe["options"]):
        name, _, arg = tok.partition("(")
        arg = arg[:-1]
        if name == "scheme":
            scheme = arg
        else:
            go[name] = arg
    return _spec(go, probe["if"].replace("if ", "", 1), scheme)


def _write(spec):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, "spec_%d.json" % tag)
    dp = os.path.join(_TMP, "data_%d.json" % tag)
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(_truth()["data"], fh)
    return tag, sp, dp
_RING0_FIXTURE = os.path.join(_HERE, "fixtures", "by_ring0_truth.json")
_RING0 = None


def _ring0_truth():
    """test/fixtures/by_ring0_truth.json (scripts/extract_by_ring0_truth.do):
    by()'s ring(0) note at each clock (S3 batch 4)."""
    global _RING0
    if _RING0 is None:
        with open(_RING0_FIXTURE, encoding="utf-8") as fh:
            _RING0 = json.load(fh)
    return _RING0


@memo_build()
def _draw(mode, spec):
    """Namespace(panels=[fig], head, foot, notes, root) as *mode* draws
    *spec*; panels in grid order.  Kept per spec (memo_build): every
    caller only reads it."""
    tag, sp, dp = _write(spec)
    dr._dash_reset_notes()
    if mode == "saved":
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            r = dr.DashRenderer(sp, dp)
            render_models(r)
        roots, notes = [r._last_layout_root], [str(w.message) for w in caught]
        extra = r
    else:
        from bokeh.document import Document
        ap = os.path.join(_TMP, "app_%d.py" % tag)
        with warnings.catch_warnings(record=True) as built:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mod = load_app(ap, "_bt_app_%d" % tag, draw=False)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            doc = Document()
            mod.make_document(doc)
        roots = list(doc.roots)
        notes = [str(w.message) for w in built + caught]
        extra = doc
    panels, head, foot = [], None, None
    gridded = [r for r in roots if _has_panel_grid(r)]
    beside = []
    ring0 = None
    if gridded:
        p, head, foot = by_grid(gridded[0])
        panels = [f for _, _, f in p]
        # S3 batch 4: by()'s ring(0) row between the panels and the x
        # title (BUGS.md "by()'s note(, ring(0)) is drawn below the x
        # title; ...").
        ring0 = next((m for m in gridded[0].references()
                      if getattr(m, "name", None) == "dash_by_ring0"), None)
        # WP-41 BY-18: by()'s texts beside the panels, (text, side).
        for m in gridded[0].references():
            if getattr(m, "name", None) in ("dash_by_rtext",
                                            "dash_by_ltext"):
                for ax in list(m.right) + list(m.left):
                    for v in (ax.major_label_overrides or {}).values():
                        beside.append((str(v), "right" if m.name ==
                                       "dash_by_rtext" else "left"))
    return types.SimpleNamespace(panels=panels, head=head, foot=foot,
                                 notes=notes, roots=roots, extra=extra,
                                 beside=beside, ring0=ring0)


def _has_panel_grid(root):
    """True when *root* holds a GridPlot of figures (a by() grid)."""
    from bokeh.models import GridPlot
    return any(isinstance(m, GridPlot)
               and any(type(c[0]).__name__ == "figure" for c in m.children)
               for m in root.references())


def _known(check=""):
    """BY_POSITION_KNOWN's rows of one check: plain keys (placement),
    ":text" (overall texts) or ":offset" (the Chrome test's)."""
    return {k: v for k, v in BY_POSITION_KNOWN.items()
            if k.partition(":")[2] == check}
