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
