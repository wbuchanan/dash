"""Shared by the command forms' tests (WP-54): Stata's plotted values
(test/fixtures/cmd_plotted_truth.json, scripts/extract_cmd_truth.do) as
numbers, and a command form's plots as dash.ado writes them."""
import json
import os
import re

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
#: Stata's %21x text: sign, hex mantissa, X, sign and a hex exponent.
_HX = re.compile(r"^([+-])([0-9a-f])\.([0-9a-f]+)X([+-])([0-9a-f]+)$")


def hex_value(text):
    """One %21x text as a float; NaN for a missing value's text."""
    m = _HX.match(str(text).strip())
    if not m:
        return float("nan")
    return float.fromhex("%s0x%s.%sp%s%d" % (
        m.group(1), m.group(2), m.group(3), m.group(4),
        int(m.group(5), 16)))


def plotted(case):
    """The sersets Stata drew *case* from: a list, one a plot, of
    ``{variable: values}`` in the serset's row order."""
    with open(os.path.join(_HERE, "fixtures", "cmd_plotted_truth.json"),
              encoding="utf-8") as fh:
        truth = json.load(fh)
    return [{v["name"]: np.array([hex_value(x) for x in s["hex"][v["name"]]])
             for v in s["variables"]} for s in truth[case]["sersets"]]


def quantile_plots(var="mpg", options=None, line=None):
    """``dash quantile var``'s two plots as _dash_cmd.ado writes them."""
    return [
        {"type": "c_quantile", "yvar": var, "xvar": var, "options": dict(
            options or {}, cm={
                "layer": 1, "base": "scatter", "var": var, "y": "q",
                "x": "f", "yname": "Quantiles of " + var,
                "xname": "Fraction of the data"})},
        {"type": "c_quantile", "yvar": var, "xvar": var, "options": dict(
            line or {"lstyle": "refline"}, cm={
                "layer": 2, "base": "line", "var": var, "y": "ref",
                "x": "f", "yname": "Reference",
                "xname": "Fraction of the data"})}]


def prob_plots(kind="qnorm", var="mpg", df=""):
    """``dash qnorm|pnorm|qchi|pchi var``'s two plots as _dash_cmd.ado
    writes them."""
    cm = {"var": var, "x": "x", "xname": "x of " + kind, "df": str(df)}
    return [
        {"type": "c_" + kind, "yvar": var, "xvar": var, "options": {
            "cm": dict(cm, layer=1, base="scatter", y="y",
                       yname="y of " + kind)}},
        {"type": "c_" + kind, "yvar": var, "xvar": var, "options": {
            "lstyle": "refline",
            "cm": dict(cm, layer=2, base="line", y="ref",
                       yname="Reference")}}]


def pair_plots(key, cm):
    """The points and the line of a command form that draws both
    (qqplot, symplot): *cm* is the member's own part."""
    var = cm["var"]
    return [
        {"type": key, "yvar": var, "xvar": cm.get("xvar", var), "options": {
            "cm": dict(cm, layer=1, base="scatter", y="y", x="x",
                       yname="y of " + key, xname="x of " + key)}},
        {"type": key, "yvar": var, "xvar": cm.get("xvar", var), "options": {
            "lstyle": "refline",
            "cm": dict(cm, layer=2, base="line", y="ref", x="x",
                       yname="Reference", xname="x of " + key)}}]


def spike_plots(var="mpg", **cm):
    """``dash spikeplot var``'s plot as _dash_cmd.ado writes it."""
    return [{"type": "c_spikeplot", "yvar": var, "xvar": var, "options": {
        "cm": dict({"layer": 1, "base": "spike", "var": var, "y": "y",
                    "x": "x", "yname": "Frequency", "xname": var,
                    "kind": "frequency", "round": "0"}, **cm)}}]


def grmeanby_plots(var="mpg", factors="foreign", **cm):
    """``dash grmeanby factors, summarize(var)``'s two plots as
    _dash_cmd.ado writes them: the line, then the labelled points."""
    own = dict({"var": var, "factors": factors, "stat": "mean", "wvar": "",
                "also": factors, "vars": factors, "y": "y", "x": "x",
                "yname": var, "xname": "variable"}, **cm)
    return [
        {"type": "c_grmeanby", "yvar": var, "xvar": var, "options": {
            "pstyle": "p1", "cmissing": "n",
            "cm": dict(own, layer=1, base="line", part="line")}},
        {"type": "c_grmeanby", "yvar": var, "xvar": var, "options": {
            "pstyle": "p1", "mlabel": var,
            "cm": dict(own, layer=2, base="scatter", part="points")}}]


def dotplot_plots(var="mpg", **cm):
    """``dash dotplot var [, over() mean|median bar]``'s plots as
    _dash_cmd.ado writes them: the dots, with ``bar`` the two rows of
    "-", with ``stat`` the row of plus signs."""
    own = dict({"var": var, "list": var, "over": "", "also": "", "ny": "35",
                "nx": "0", "bounded": "0", "exact": "0", "centre": "0",
                "stat": "", "bar": "0", "ylog": "0", "xlog": "0", "x": "x",
                "xname": "x"}, **cm)
    own["also"] = own["vars"] = " ".join(
        own["list"].split()[1:] + own["over"].split())
    plots = [{"type": "c_dotplot", "yvar": var, "xvar": var, "options": {
        "cm": dict(own, layer=1, base="scatter", y="y", yname=var)}}]
    if own["bar"] == "1":
        plots += [{"type": "c_dotplot", "yvar": var, "xvar": var, "options": {
            "msymbol": "none", "mlabel": var, "mlabposition": "0",
            "cm": dict(own, layer=k, base="scatter", y="b%d" % (k - 1),
                       yname="bar %d" % (k - 1), pick="0")}}
                  for k in (2, 3)]
    if own["stat"]:
        plots.append({"type": "c_dotplot", "yvar": var, "xvar": var,
                      "options": {"msymbol": "plus", "cm": dict(
                          own, layer=len(plots) + 1, base="scatter", y="m",
                          yname=own["stat"], pick="0")}})
    return plots


#: The ladder of powers: (code, subtitle, the transformation), in
#: Stata's order.
LADDER = [
    ("cubic", "Cubic", lambda v: v ** 3),
    ("square", "Square", lambda v: v ** 2),
    ("identity", "Identity", lambda v: v),
    ("sqrt", "Square root", np.sqrt),
    ("log", "Log", np.log),
    ("isqrt", "1/Square root", lambda v: -1 / np.sqrt(v)),
    ("inverse", "Inverse", lambda v: -1 / v),
    ("isquare", "1/Square", lambda v: -1 / v ** 2),
    ("icubic", "1/Cubic", lambda v: -1 / v ** 3),
]


def ladder_plots(command, var, values, kind="density", bins=9, codes=None,
                 grid=None):
    """``dash gladder var`` / ``dash qladder var``'s plots as _dash_cmd.ado
    writes them (*command* "gladder" or "qladder"): each transformation's
    layers on the variable itself, its member naming the panel, the
    transformation and the command that draws it; a histogram's start,
    width and range are those of the float copy of *values*, as Stata's
    histogram counts them.  *grid*: the first layer's ``pg_`` members."""
    v = np.asarray(values, dtype="float64")
    plots = []
    for p, (code, sub, fn) in enumerate(
            [r for r in LADDER if codes is None or r[0] in codes], 1):
        tag = {"panel": str(p), "lad": code, "ladvar": var, "sub": sub}
        if command == "qladder":
            for k, (base, y) in enumerate((("scatter", "y"),
                                           ("line", "ref")), 1):
                plots.append({"type": "c_qladder", "yvar": var, "xvar": var,
                              "options": {"cm": dict(
                                  {"layer": k, "base": base, "var": var,
                                   "y": y, "x": "x", "yname": var,
                                   "xname": "Inverse normal", "df": "",
                                   "key": "c_qnorm"}, **tag)}})
            plots[-1]["options"]["lstyle"] = "refline"
            continue
        f = fn(v).astype("float32").astype("float64")
        lo, hi = float(f.min()), float(f.max())
        plots.append({"type": "histogram", "var": var, "options": {
            "cm": dict({"layer": 1, "base": "histogram", "own": "1",
                        "key": "c_histogram", "hstart": repr(lo)}, **tag),
            "bin": str(bins), kind: kind}})
        plots.append({"type": "c_gladder", "yvar": var, "xvar": var,
                      "options": {"cm": dict(
                          {"layer": 2, "base": "line", "var": var,
                           "part": "normal", "kind": kind,
                           "width": repr((hi - lo) / bins), "lo": repr(lo),
                           "hi": repr(hi), "y": "normal", "x": "gx",
                           "yname": "normal " + var, "xname": var,
                           "key": "c_histogram"}, **tag),
                          "lstyle": "refline"}})
    plots[0]["options"]["cm"].update(grid or {})
    return plots


def histogram_plots(var="mpg", kind="frequency", start="12", width="3.625",
                    bins="8", lo="12", hi="41", area="268.25"):
    """``dash histogram var, <kind> normal kdensity addlabels``'s four
    plots as _dash_cmd.ado writes them: twoway's own bars and kdensity
    curve, and the command's normal curve and bar labels."""
    names = {"yname": kind.capitalize(), "xname": var}
    return [
        {"type": "histogram", "var": var,
         "options": {"bin": bins, "start": start, kind: kind}},
        {"type": "kdensity", "var": var, "options": {
            "cm": {"layer": 2, "base": "kdensity", "own": "1",
                   "area_n": width},
            "lstyle": "refline", "range": "%s %s" % (lo, hi), "area": area}},
        {"type": "c_histogram", "yvar": var, "xvar": var, "options": {
            "cm": {"layer": 3, "base": "line", "var": var, "part": "normal",
                   "kind": kind, "width": width, "lo": lo, "hi": hi,
                   "y": "normal", "x": "gx", "yname": "normal " + var,
                   "xname": var},
            "lstyle": "refline"}},
        {"type": "c_histogram", "yvar": var, "xvar": var, "options": {
            "cm": dict({"layer": 4, "base": "scatter", "var": var,
                        "part": "labels", "kind": kind, "start": start,
                        "width": width, "bin": bins, "discrete": "0",
                        "pick": "0", "y": "h", "x": "bx"}, **names),
            "msymbol": "none", "mlabel": var, "mlabcolor": "black",
            "mlabposition": "12", "mlabformat": "%6.4g"}}]


def lpoly_plots(y="mpg", x="weight", wvar="price"):
    """``dash lpoly y x [aw=wvar], ci bwidth(800) pwidth(1200)``'s three
    plots as _dash_cmd.ado writes them: the command's band, twoway's own
    points and the command's smooth."""
    cm = {"var": y, "xvar": x, "degree": "0", "kernel": "epanechnikov",
          "n": "50", "level": "95", "wtype": "aw", "wvar": wvar,
          "bw": "800", "pw": "1200",
          "also": "%s %s" % (x, wvar), "vars": "%s %s" % (x, wvar)}
    return [
        {"type": "c_lpoly", "yvar1": y, "yvar2": y, "xvar": x, "options": {
            "cm": dict(cm, layer=1, base="rarea", part="ci", y="lo",
                       y2="hi", x="gx", yname="95% CI, lower",
                       y2name="95% CI, upper", xname=x),
            "pstyle": "ci", "cmissing": "n", "sort": "sort"}},
        {"type": "scatter", "yvar": y, "xvar": x,
         "options": {"pstyle": "p1"}},
        {"type": "c_lpoly", "yvar": y, "xvar": x, "options": {
            "cm": dict(cm, layer=3, base="line", part="at", y="s", x="gx",
                       yname="lpoly smooth", xname=x),
            "pstyle": "p2", "cmissing": "n", "sort": "sort"}}]


#: Page JavaScript: choose the filter's second value (foreign == 1).
MOVE_FILTER = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const w = all.find(m => /Select|Choice|Checkbox/.test(m.type));
 if (w.type === 'CheckboxGroup' || w.type === 'CheckboxButtonGroup') w.active = [1];
 else if (w.type === 'MultiChoice' || w.type === 'MultiSelect')
   w.value = [w.options[1] instanceof Array ? w.options[1][0] : w.options[1]];
 else w.value = (w.options[2] instanceof Array ? w.options[2][0] : w.options[2]);
 return w.type; })()
"""


def model_points(case, graph=0):
    """The plots of *case* in test/fixtures/model_sersets_truth.json
    (scripts/extract_model_truth.do) as Stata drew them: a list, one a
    plot, of ``(type, {"x": [...], "y": [...]})`` -- the serset columns
    the plot's xvar and yvar name (and ``y2``, a range plot's y2var), in
    the serset's row order.  *graph* is the graph's place in the case: a
    combined graph's panels follow it (1, 2, ...)."""
    with open(os.path.join(_HERE, "fixtures", "model_sersets_truth.json"),
              encoding="utf-8") as fh:
        truth = json.load(fh)["cases"][case]
    out = []
    # Stata's serset ids are not consecutive.
    sers = {s["serset"]: s for s in truth["sersets"]}
    for p in truth["layers"][graph]["plots"]:
        hexes = sers[p["serset"]]["hex"]
        # The serset's own order: the file's keys are sorted.
        cols = [v["name"] for v in sers[p["serset"]]["variables"]]
        out.append((p["type"], {
            k[:-3]: [hex_value(v) for v in hexes[cols[p["vars"][k] - 1]]]
            for k in ("xvar", "yvar", "y2var") if k in p["vars"]}))
    return out


def points_plots(key, layers, var="mpg", names=("Y", "X")):
    """A command whose points Stata computed (WP-55), as _dash_cmd.ado
    writes its plots: *layers* is :func:`model_points`'s list; a missing
    value is written null."""
    def nulls(values):
        return [None if v != v else v for v in values]
    return [{"type": key, "yvar": var, "xvar": var, "options": {"cm": {
        "layer": i + 1, "base": base, "var": var,
        "points": {k: nulls(v) for k, v in pts.items()},
        "yname": names[0], "xname": names[1], "y2name": "Upper"}}}
        for i, (base, pts) in enumerate(layers)]


def counted_truth():
    """test/fixtures/cmd_counted_truth.json (scripts/
    extract_counted_truth.do): the graphs dash stored for the commands
    whose plots the page counts again under a filter (WP-56 56-07), and
    the data they were drawn from."""
    with open(os.path.join(_HERE, "fixtures", "cmd_counted_truth.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


def counted_build(tmp_path, case, filter=""):
    """``(figure, html)``: *case* of :func:`counted_truth` drawn by the
    saved-page renderer from the case's own data, with *filter* the
    page's filter."""
    import pandas as pd
    import server_layer_defects_helpers as sld
    truth = counted_truth()
    one = truth["cases"][case]
    was = sld._DF
    sld._DF = pd.DataFrame(truth["data"][one["data"]])
    try:
        figs, html, _said = sld.standalone(tmp_path, sld.make_spec(
            one["plots"], build_options={"filter": filter},
            graph_options=one["graph_options"]))
    finally:
        sld._DF = was
    return figs[0], html


def counted_layers(fig):
    """``(counted, kept)``: the figure's renderers the page counts again
    under a filter, and those that hold Stata's points and are marked."""
    counted = [r for r in fig.renderers if getattr(
        r, "_dash_agg_config", {}).get("type") == "cmd"]
    kept = [r for r in fig.renderers
            if getattr(r, "_dash_points_frozen", False)]
    return counted, kept
