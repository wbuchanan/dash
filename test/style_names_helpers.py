"""Helpers of ``test/test_style_names.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_style_names`` takes
them back by name."""
from __future__ import annotations
import os
import sys
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
T = dr.OptionTranslator


def _hex(c):
    return c.lower() if isinstance(c, str) else c


def _one(rs, kind, k=0):
    gs = [r.glyph for r in rs if type(r.glyph).__name__ == kind]
    assert len(gs) > k, f"no {kind} drawn"
    return gs[k]


def _notes(fn):
    """The ``dash: named style`` notes *fn* raises, with the per-render
    de-duplication reset first."""
    dr._dash_reset_notes()
    with warnings.catch_warnings(record=True) as got:
        warnings.simplefilter("always")
        fn()
    return [str(w.message) for w in got
            if "named style" in str(w.message)
            or "not found in scheme" in str(w.message)]


def _op(v):
    return None if v is None or v >= 100 else round(v / 100.0, 2)


def _alpha(a):
    return None if a is None or a >= 1.0 else round(a, 2)


def _want(rec, role):
    """twoway's record for *role* in dash's units."""
    if role == "line":
        r = rec["line"]
        return {"line": None if r["none"] else r["color"],
                "line_alpha": None if r["none"] else _op(r["opacity"]),
                "line_width": round(T.translate_lwidth(str(r["width"])), 3),
                "line_dash": list(T.translate_lpattern(r["pattern"]))}
    if role == "area":
        r = rec["area"]
        out = {"fill": None if r["fill_none"] else r["fill"],
               "fill_alpha": None if r["fill_none"] else _op(
                   r["fill_opacity"]),
               "intensity": round(r["intensity"] / 100.0, 3),
               "line": None if r["line_none"] else r["line"]}
        if not r["line_none"]:
            out["line_width"] = round(
                T.translate_lwidth(str(r["line_width"])), 3)
        return out
    r = rec["marker"]
    if r["symbol"] == "none":
        return {"symbol": "none"}
    return {"fill": None if r["fill_none"] else r["fill"],
            "line": None if r["line_none"] else r["line"],
            "line_width": round(T.translate_lwidth(str(r["line_width"])), 3),
            "symbol": T.translate_msymbol(r["symbol"]),
            "size": round(T.translate_msize(str(r["size"])), 3)}


def _got(b, role, want):
    if role == "marker" and want == {"symbol": "none"}:
        return {"symbol": "none" if b["fill"] is None and b["line"] is None
                else b["symbol"]}
    out = {}
    for k in want:
        v = b.get(k)
        if k in ("line", "fill"):
            v = _hex(v)
        elif k in ("line_alpha", "fill_alpha"):
            v = _alpha(v)
        elif k in ("line_width", "size", "intensity"):
            v = round(float(v or 0.0), 3)
        elif k == "line_dash":
            v = list(v or [])
        out[k] = v
    return out
