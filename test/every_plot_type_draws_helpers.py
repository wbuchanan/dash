"""Helpers of ``test/test_every_plot_type_draws.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_every_plot_type_draws`` takes
them back by name."""
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
_ADO = os.path.join(_HERE, "..", "dash.ado")
# One tsset-style panel, wide enough for every smoother to have something to
# fit and every range type to have two bounds.
_N = 24
_DATA = {
    "variableNames": ["y", "x", "y2", "x2", "lo", "hi", "t", "g"],
    "values": [
        {"y": 10.0 + i * 1.5 + (i % 3), "x": float(100 + 10 * i),
         "y2": 12.0 + i * 1.4, "x2": float(105 + 10 * i),
         "lo": 8.0 + i * 1.5, "hi": 12.0 + i * 1.5,
         "t": float(i), "g": float(i % 2)}
        for i in range(_N)
    ],
}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _ado_families():
    """``{family: frozenset(types)}`` from dash.ado's _dash_plottype_families.

    Code, not prose: the program's own ``c_local`` word lists, each read
    whole.  test_plottype_families.py holds the same lists to the
    renderer's ``_DASH_*_TYPES``.
    """
    with open(_ADO, encoding="utf-8") as fh:
        src = fh.read()
    m = re.search(r"^program define _dash_plottype_families\b(.*?)^end\b",
                  src, re.S | re.M)
    assert m, "dash.ado defines no _dash_plottype_families program"
    return {name: frozenset(words.split())
            for name, words in re.findall(
                r'^\s*c_local\s+(_pt_\w+)\s+"([^"]*)"', m.group(1), re.M)}
_FAMILIES = _ado_families()


def _advertised_plot_types():
    """The list dash.ado prints when it rejects an unknown plot type.

    The user-facing promise, parsed out of a message.  Nothing here is
    parametrized over it: test_mode_parity.py compares it, as a set, with
    ``_dash_plot_type_names()``, so a message that stops parsing fails that
    comparison instead of dropping a type unseen.
    """
    with open(_ADO, encoding="utf-8") as fh:
        src = fh.read()
    # Start at the "Supported:" literal, not at the message above it: the
    # message ends mid-string, so pairing quotes from there shifts every
    # pair by one and the plot-type lines are never matched.
    i = src.index('"Supported:')
    j = src.index("exit(198)", i)
    block = src[i:j]
    names = []
    skip = {"dash", "supported", "unrecognised", "plot", "type", "n"}
    for line in re.findall(r'"([^"]*)"', block):
        for tok in line.split():
            tok = tok.strip(":.,'").lower()
            if re.fullmatch(r"[a-z][a-z0-9]*", tok) and tok not in skip:
                names.append(tok)
    return list(dict.fromkeys(names))


def _plot_for(ptype):
    """A one-layer plot spec for *ptype*, in the shape dash.ado writes it:
    its varlist keys chosen by the family dash.ado routes it through."""
    if ptype in _FAMILIES["_pt_univar"]:
        return {"type": ptype, "yvar": "y", "xvar": "", "options": {}}
    if ptype in _FAMILIES["_pt_range"]:
        # tsrline is a range type whose x is the time variable.
        xvar = "t" if ptype in _FAMILIES["_pt_ts"] else "x"
        return {"type": ptype, "yvar1": "lo", "yvar2": "hi", "xvar": xvar,
                "options": {}}
    if ptype in _FAMILIES["_pt_pc"]:
        return {"type": ptype, "y1var": "y", "x1var": "x",
                "y2var": "y2", "x2var": "x2", "options": {}}
    if ptype in _FAMILIES["_pt_contour"]:
        # WP-31 B4b: z y x.
        return {"type": ptype, "zvar": "y2", "yvar": "y", "xvar": "x",
                "options": {}}
    if ptype in _FAMILIES["_pt_rangept"]:
        # WP-31 B1: y1 y2 y3 x.
        return {"type": ptype, "yvar1": "lo", "yvar2": "hi", "yvar": "y",
                "xvar": "x", "options": {}}
    if ptype in _FAMILIES["_pt_literal"]:
        # Literal values or an expression, a shape per type; a literal type
        # added to the family without one here fails rather than being
        # drawn from a variable spec it would never be given.
        if ptype == "scatteri":
            return {"type": ptype, "values": [[20.0, 3000.0], [30.0, 4000.0]],
                    "options": {}}
        if ptype in ("pci", "pcarrowi"):
            # One record per segment or arrow, y1 x1 y2 x2, as dash.ado
            # writes `pci 20 3000 30 4000' and `pcarrowi 20 3000 30 4000'.
            return {"type": ptype, "values": [[20.0, 3000.0, 30.0, 4000.0]],
                    "options": {}}
        if ptype == "function":
            return {"type": ptype, "expr": "x", "options": {"range": "0 10"}}
        raise AssertionError(
            f"{ptype} is a literal type with no spec shape in _plot_for")
    xvar = "t" if ptype in _FAMILIES["_pt_ts"] else "x"
    return {"type": ptype, "yvar": "y", "xvar": xvar, "options": {}}
