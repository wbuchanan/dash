"""Helpers of ``test/test_saved_stale_cue.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_saved_stale_cue`` takes
them back by name."""
import os
import sys
from bokeh.models import Legend, Select, Title
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
from js_runner import JsSession  # noqa: E402
from saved_filter_layers_helpers import _MOVES  # noqa: E402
#: A frozen ci layer: fpfitci whose band ciplot() draws as another type
#: (WP-31 F1b's rule, GlyphMapper._fitci_redrawn), since F1g refits it.
_FROZEN_CI_OPTS = {"ciplot": "rline"}


def _session(r):
    """One shared JsSession per render, which commits."""
    if not hasattr(r, "_stl_session"):
        r._stl_session = JsSession(r.filter_callbacks)
    return r._stl_session


def _widget(r, kind):
    ws = [w for w in r.filter_widgets if type(w).__name__ == kind]
    assert len(ws) == 1, f"{len(ws)} {kind} widgets on the page"
    return ws[0]


def _set(r, kind, raw):
    """Set a widget's RAW value and run its own callback under node."""
    w = _widget(r, kind)
    w.value = raw
    cb = r.filter_callbacks[r.filter_widgets.index(w)]
    assert cb.code == dr._FILTER_JS
    _session(r).run(cb)


def _act(r, action):
    """A ``_MOVES`` action: ``(kind, want)``, a Select by option label."""
    kind, want = action
    if kind == "Select":
        w = _widget(r, kind)
        raw = [v for v, lab in w.options if lab == want]
        assert raw, f"no option labelled {want!r}: {w.options}"
        want = raw[0]
    _set(r, kind, want)


def _legends(fig):
    return [m for side in (fig.center, fig.above, fig.below, fig.left,
                           fig.right) for m in side if isinstance(m, Legend)]


def _text(label):
    if isinstance(label, dict):
        return label.get("value")
    return getattr(label, "value", None)


def _one_cue(r, key="g1"):
    cues = [t for t in r.figures[key].above
            if "dash_stale_cue" in (getattr(t, "tags", None) or [])]
    assert len(cues) == 1, (
        f"no Title tagged dash_stale_cue on {key} ({len(cues)} found)")
    return cues[0]


def _layer_rends(r, key="g1", start=1):
    """The renderers of every layer from plot *start* on (the scatter is
    plot 0 in most specs)."""
    f = r.figures[key]
    return [x for x in f.renderers if hasattr(x, "_dash_frozen")]


def _items_of(fig, rends):
    # Flipped (WP-43 LT-21): a painted marker key holds its layer's
    # legend-only key proxy, which names its layer (_dash_key_for).
    ids = {id(x) for x in rends}
    return [i for L in _legends(fig) for i in L.items
            if any(id(getattr(x, "_dash_key_for", x)) in ids
                   for x in i.renderers)]
