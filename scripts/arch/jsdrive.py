"""Hand-written calls into the page script's functions (ARCH-4 task 1).

No frozen move entry reaches some of the script's functions: date and
number formats run in a tick formatter, the CSV text in the download
button, weighted percentiles only under a weighted card.  `calls()' lists
calls of their entry points; scripts/arch/jsvec.py runs them through the
recorder, so the functions each one reaches are recorded with the
arguments the script itself hands them.

An argument is a tagged value as jsvec writes it: NAN, INF and UNDEF below,
obj() for an object.
"""

NAN = {"$n": "NaN"}
INF = {"$n": "Infinity"}
UNDEF = {"$u": 1}


def obj(**kw):
    return {"$o": [[k, v] for k, v in kw.items()]}


def tagged(v):
    """A Python value as a tagged one: a dict (and every dict inside it)
    as an object, a NaN as NAN."""
    if isinstance(v, dict):
        return {"$o": [[k, tagged(x)] for k, x in v.items()]}
    if isinstance(v, (list, tuple)):
        return [tagged(x) for x in v]
    if isinstance(v, float) and v != v:
        return NAN
    return v


_N = float("nan")
#: Twelve rows for the graph families' shapes (WP-52 SE-1): a category
#: with a missing value, a second category, two measures (one missing
#: once), weights and the rows' ids.
_SHAPE_ROWS = {
    "g": [1, 1, 1, 2, 2, 2, 3, 3, 3, 3, _N, 2],
    "h": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
    "y": [10, 12, 15, 20, 22, 21, 30, 35, 31, _N, 40, 25],
    "z": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
    "w": [1, 2, 1, 3, 1, 2, 2, 1, 1, 4, 1, 2],
    "_rid": list(range(12)),
}
_G = ["g", {"labels": {"1": "One", "2": "Two", "3": "Three"}}]
_H = ["h", {}]
#: What a build of mean y over g kept for its recounts.
_SHAPE_KEEP = {
    "axis": {"orient": "v", "levels": [{
        "var": "g", "title": "g", "ticks": [0.7, 2.37, 4.04],
        "labels": ["One", "Two", "Three"]}],
        "range": [0.0, 4.74], "width": 1.0, "slots": 3,
        "value_title": "mean of y", "value_min": 0.0, "value_max": 32.0,
        "stale": False, "notes": [],
        "series": {"src": "y", "var": "", "title": "variable",
                   "labels": ["mean of y"]}},
    "slots": {
        "__dash_key": ["1\x1f0", "2\x1f0", "3\x1f0"],
        "__dash_slot": [0, 1, 2], "__dash_series": [0, 0, 0],
        "__dash_pos": [0.7, 2.37, 4.04],
        "__dash_lo": [0.19999999999999996, 1.87, 3.54],
        "__dash_hi": [1.2, 2.87, 4.54],
        "__dash_g1": ["One", "Two", "Three"], "__dash_g2": ["", "", ""],
        "__dash_g3": ["", "", ""],
        "__dash_yvar": ["mean of y"] * 3, "__dash_stat": ["mean of y"] * 3},
}


def _shape_calls():
    """The shape engine's calls: one over() with a mean; two over()s and
    two measures stacked; a percent of rows; a weighted median; dots; a
    recount whose kept rows empty a group; one whose order changed;
    three box layers and a total category; four pies; and the rows-to-shapes lookup."""
    def spec(stats, over, **more):
        return dict({"kind": "bar", "stats": stats, "over": over,
                     "flags": {}, "prefix": "__dash", "row_id": "_rid"},
                    **more)
    mean = [["mean", "y", ""]]
    specs = [
        spec(mean, [_G]),
        spec([["sum", "y", ""], ["sum", "z", ""]], [_G, _H],
             flags={"stack": True}),
        spec([["percent", "", ""]], [_G], flags={"missing": True}),
        spec([["median", "y", ""]], [_G],
             weights={"var": "w", "kind": "aweight"}),
        spec([["mean", "y", ""], ["sd", "y", ""]], [_H], kind="dot"),
        spec(mean, [_G], rows=[0, 1, 2, 6, 7, 8], keep=_SHAPE_KEEP),
        spec(mean, [["g", dict(_G[1], sort={"by": "var", "var": "z"},
                               descending=True)]],
             keep=_SHAPE_KEEP),
    ]
    out = [("dash_agg_shapes", [tagged(_SHAPE_ROWS), tagged(s)])
           for s in specs]
    # Boxes (WP-53 BX-1): a value outside each box; an fweight; none
    # listed under nooutsides.
    box_rows = {"g": [1] * 7 + [2] * 5,
                "y": [1, 2, 3, 4, 5, 6, 40, 10, 11, 12, 13, -30],
                "w": [1, 2, 1, 3, 1, 2, 2, 1, 1, 4, 1, 2],
                "_rid": list(range(12))}
    med = [["median", "y", ""]]
    for s in (spec(med, [_G], kind="box"),
              spec(med, [_G], kind="box",
                   weights={"var": "w", "kind": "fweight"}),
              spec(med, [_G], kind="box", flags={"nooutsides": True})):
        out.append(("dash_agg_shapes", [tagged(box_rows), tagged(s)]))
    # over(g, total) (WP-53 BH-2): the extra category of every row, in
    # a layer and as the frame it is counted from, and its value.
    total = spec(med, [["g", dict(_G[1], total=True)]], kind="box")
    out.append(("dash_agg_shapes", [tagged(box_rows), tagged(total)]))
    out.append(("dash_shapes_total", [tagged(box_rows), tagged(total)]))
    out.append(("dash_shapes_total", [tagged(box_rows),
                                      tagged(spec(med, [_G], kind="box"))]))
    # yvaroptions(total): the pooled column, and under cw.
    pooled = [["median", "y", ""], ["median", "w", ""],
              ["median", "__dash_ytotal", "(total)"]]
    for flags in ({}, {"cw": True}):
        out.append(("dash_shapes_total", [
            tagged(dict(box_rows, y=[1, 2, None, 4, 5, 6, 40, 10, 11, 12,
                                     13, -30])),
            tagged(spec(pooled, [], kind="box", flags=flags,
                        yvar={"total": True}))]))
    out.append(("dash_shapes_total_value", []))
    # Pies (WP-53 PE-1): a frequency by category; sums of two
    # variables sorted; a weighted frequency over two variables; a pie
    # with slices pulled out and labels.
    pie = {"angle0": 90, "counter": False}
    for s in (spec([["count", "", ""]], [_G], kind="pie", pie=pie,
                   flags={"asyvars": True}),
              spec([["sum", "y", ""], ["sum", "z", ""]], [], kind="pie",
                   pie={"angle0": 45, "counter": True},
                   yvar={"sort": {"by": "index", "k": 1}}),
              spec([["percent", "", ""]],
                   [["g", {"title": "g, h", "vars": [["g", _G[1].get(
                       "labels")], ["h", None]]}]],
                   kind="pie", pie=pie, flags={"asyvars": True},
                   weights={"var": "w", "kind": "fweight"}),
              # WP-53 PO-2: slices pulled out and two labels.
              spec([["count", "", ""]], [_G], kind="pie",
                   pie={"angle0": 90, "counter": False,
                        "explode": {"all": 2, "by": {"2": 10}},
                        "labels": [
                            {"which": 0, "type": "percent", "texts": [],
                             "gap": 5, "turn": 1.5},
                            {"which": 2, "type": "text", "texts": ["a", "b"],
                             "outside": True},
                            {"which": 0, "type": "sum", "texts": [],
                             "fmt": "%9.2f"},
                            {"which": 1, "type": "name", "texts": []}]},
                   flags={"asyvars": True})):
        out.append(("dash_agg_shapes", [tagged(_SHAPE_ROWS), tagged(s)]))
    members = [[0, 1, 2], [3, 4, 5, 11], [6, 7, 8, 9]]
    rid = list(range(100, 112))
    for idx in ([], [0], [4, 9], [10]):
        out.append(("dash_shape_picks", [members, list(range(12)), idx]))
    out.append(("dash_shape_picks", [[[103], None, [100, 111]], rid, [3, 11]]))
    return out


_NUMBERS = [0, 1, -1, 0.5, -0.000123, 1e-7, 12.345, 1234567.891, 123456789012,
            1e15, 3.0e21, 99.995, 0.1 + 0.2, NAN, None]
_NUMBER_FORMATS = ["%9.0g", "%8.0g", "%12.0gc", "%9.2f", "%-8.1f", "%09.2f",
                   "%9,2f", "%12.2fc", "%10.3e", "%12.4e", "%5.0f", "%21x",
                   "%16H", "%16L", "%8s", "%4.1f", "%20.10g", "%3.0g",
                   "nonsense"]
#: (format, values): Stata dates in the format's own unit.
_DATES = [
    ("%td", [0, 15341, -5000, 21915, 2936549, -679350, 3000000, 60.5]),
    ("%tdDDmonCCYY", [15341, 22000]),
    ("%tdNN/DD/YY", [15341, -1]),
    ("%tdDayname,_Month_dd,_CCYY", [15341, 15342, 15347]),
    ("%tdJJJ_jjj_Dayna_Day_Da_Mon_mon_nn_DD_YY_cc", [15341, 18321]),
    ("%-td", [15341]),
    ("%tw", [0, 2200, 2251, -100]),
    ("%twCCYY!www", [2200]),
    ("%tm", [0, 504, 719, -13]),
    ("%tmMonth_CCYY", [504]),
    ("%tq", [0, 168, 239, -5]),
    ("%tqCCYY!Qq", [168]),
    ("%th", [0, 84, 119]),
    ("%ty", [1960, 2024, 99, 10000]),
    ("%tc", [0, 1325376000000, 1325376000123, -86400000, 1.7e12]),
    ("%tC", [0, 1325376000000, 1341100800000, 1.7e12]),
    ("%tcCCYY-NN-DD!THH:MM:SS.sss", [1325376000123]),
    ("%tcHh:MM_am", [1325376000000, 1325419200000]),
    ("%tcDDmonCCYY_hh:MM:SS.s_AM_a.m._A.M.", [1325419261500]),
    ("%tChh:MM:SS", [1341100800000, 1341100799000]),
]
_BCAL = obj(min=15341, td=[15341, 15342, None, 15345, 15346])


def _cmd_calls():
    """The command forms' columns (WP-54 TR-54.6): dash_cmd_data for each
    command with a function, over rows with ties, a missing value and
    ids, all of them and a subset."""
    rows = {"v": [22, 17, 22, 20, 15, _N, 18, 26, 20, 17.5],
            "_rid": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]}
    out = []
    for key in ("c_quantile",):
        for keep in (None, [0, 2, 3, 5, 8], []):
            spec = {"var": "v", "row_id": "_rid", "prefix": "__dash",
                    "rows": keep}
            out.append(("dash_cmd_data", [key, tagged(rows), tagged(spec)]))
    # WP-54 54-04, 54-05: the histogram command's normal curve and bar
    # labels and the kdensity command's curves and at() layer, with and
    # without a weight, over all the rows, a subset and none.
    wrows = dict(rows, w=[1, 2, 1, 3, 1, 2, _N, 1, 2, 1],
                 a=[14, 16, _N, 20, 22, 24, 26, 18, 30, 15])
    base = {"var": "v", "row_id": "_rid", "prefix": "__dash"}
    parts = [
        ("c_histogram", {"part": "normal", "kind": "density", "width": "2.75",
                         "lo": "15", "hi": "26"}),
        ("c_histogram", {"part": "normal", "kind": "frequency",
                         "width": "2.75", "wvar": "w"}),
        ("c_histogram", {"part": "normal", "kind": "percent", "width": "1",
                         "lo": "14.5", "hi": "26.5"}),
        ("c_histogram", {"part": "labels", "kind": "fraction", "start": "15",
                         "width": "2.75", "bin": "4", "discrete": "0"}),
        ("c_histogram", {"part": "labels", "kind": "frequency", "start": "15",
                         "width": "2.75", "bin": "4", "discrete": "0",
                         "wvar": "w", "fit": "1", "tstart": "", "twidth": "",
                         "tbin": "3"}),
        ("c_kdensity", {"part": "curves", "lo": "12", "hi": "29", "df": "5",
                        "wtype": ""}),
        ("c_kdensity", {"part": "curves", "lo": "12", "hi": "29", "df": "0",
                        "wtype": "iw", "wvar": "w"}),
        ("c_kdensity", {"part": "at", "at": "a", "kernel": "epanechnikov",
                        "wtype": ""}),
        ("c_kdensity", {"part": "at", "at": "a", "kernel": "gaussian",
                        "wtype": "aw", "wvar": "w", "bw": "1.5"}),
        ("c_kdensity", {"part": "at", "at": "a", "kernel": "biweight",
                        "wtype": "iw", "wvar": "w"}),
    ]
    # WP-54 54-06: the lpoly command's smooth (on its grid and at a
    # variable's values) and its band (rows ready for an area: a gap
    # where the smooth is missing), with and without a weight.
    lp = {"xvar": "a", "degree": "0", "kernel": "epanechnikov", "n": "8",
          "level": "95", "wtype": ""}
    parts += [
        ("c_lpoly", dict(lp, part="at")),
        ("c_lpoly", dict(lp, part="at", at="a", degree="1", bw="6")),
        ("c_lpoly", dict(lp, part="ci", bw="1.5")),
        ("c_lpoly", dict(lp, part="ci", kernel="gaussian", wtype="aw",
                         wvar="w", level="90", pw="9", varv="4")),
    ]
    # WP-54 54-08: the probability and quantile plots.
    parts += [("c_qnorm", {}), ("c_pnorm", {}), ("c_qchi", {"df": "1"}),
              ("c_qchi", {"df": "3"}), ("c_pchi", {"df": "1"}),
              ("c_pchi", {"df": "2.5"})]
    # WP-54 54-09: qqplot (a as the second variable, one value fewer),
    # symplot, spikeplot and grmeanby (w's values as a variable's).
    parts += [("c_qqplot", {"xvar": "a"}), ("c_symplot", {}),
              ("c_spikeplot", {"kind": "frequency", "round": "0"}),
              ("c_spikeplot", {"kind": "fraction", "round": "5",
                               "wvar": "w"}),
              ("c_spikeplot", {"kind": "root", "round": "0"}),
              ("c_grmeanby", {"part": "points", "factors": "w a",
                              "stat": "mean", "f1v": "1 2 3",
                              "f1l1": "one", "f1l2": "two"}),
              ("c_grmeanby", {"part": "line", "factors": "w a",
                              "stat": "median", "wvar": "w"})]
    # WP-54 54-10: dotplot (w's values as over()'s, v and a as a list).
    parts += [("c_dotplot", {"ny": "35"}),
              ("c_dotplot", {"over": "w", "ny": "3", "stat": "mean",
                             "bar": "1"}),
              ("c_dotplot", {"list": "v a", "ny": "35", "centre": "1",
                             "stat": "median", "bar": "1"}),
              ("c_dotplot", {"over": "w", "bounded": "1", "ny": "4"})]
    for key, part in parts:
        for keep in (None, [0, 2, 3, 5, 8], []):
            spec = dict(base, rows=keep, **part)
            out.append(("dash_cmd_data", [key, tagged(wrows), tagged(spec)]))
    # WP-55 55-05: the ROC curve of roctab and roccomp (d the reference,
    # v the classification, a a second one a counted row must hold).
    rrows = dict(wrows, d=[0, 1, 0, 1, 1, 0, 0, 1, _N, 0])
    for part in ({"kind": "roc"}, {"kind": "spec", "need": "v a"},
                 {"kind": "lorenz", "wvar": "w"},
                 {"kind": "roc", "wvar": "w", "need": "a"}):
        for keep in (None, [0, 1, 2, 3, 5, 7], []):
            spec = dict(base, var="d", part="v", rows=keep, **part)
            out.append(("dash_c_roc", [tagged(rrows), tagged(spec)]))
    # WP-56 56-07: sts graph's curves, bands, at-risk numbers and risk
    # table (t the time, t0 the entry, d the failure, s the sample, g a
    # group, w a weight).
    srows = {"t": [3, 5, 5, 8, 12, 12, 15, 20, 20, 26],
             "t0": [0, 0, 0, 2, 0, 0, 4, 0, 0, 0],
             "d": [1, 0, 1, 1, 1, 0, 1, 1, 0, 1],
             "s": [1, 1, 1, 1, 1, 1, 1, 1, 0, 1],
             "g": [1, 1, 2, 2, 1, 2, 1, 2, 1, 2],
             "w": [1, 2, 1, 1, 3, 1, 1, 2, 1, 1],
             "_rid": list(range(10))}
    sbase = dict(base, var="t", t0="t0", d="d", st="s", level=95)
    two = {"by": "g", "gv": [2], "gall": [[1], [2]]}
    for part in ({"kind": "s"}, {"kind": "f", "stairs": "line"},
                 {"kind": "na", "level": 90, "stairs": "band"},
                 dict(two, kind="s", stairs="band"),
                 dict(two, kind="s", part="atrisk"),
                 {"kind": "f", "part": "atrisk", "wvar": "w"},
                 dict(two, kind="s", rt=[[0, 0], [10, 0], [20, 0], [30, 0]]),
                 {"kind": "s", "wvar": "w",
                  "rt": [[0, 1], [10, 1], [20, 1], [30, 1]]},
                 {"kind": "s", "tmin": 5}, {"kind": "na", "tmax": 15},
                 {"kind": "s", "noorigin": 1}):
        for keep in (None, [0, 2, 3, 4, 6, 9], []):
            spec = dict(sbase, rows=keep, **part)
            out.append(("dash_c_sts", [tagged(srows), tagged(spec)]))
    # WP-56 56-07: ac, pac and xcorr (v a series with a gap in its time
    # index and a missing value, u a second series).
    crows = {"t": [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14, 15, 16, 17],
             "v": [2.1, 2.9, 1.7, 3.4, 4.0, 2.2, _N, 3.9, 4.4, 2.8, 3.1,
                   5.0, 4.2, 3.3, 4.8, 5.5],
             "u": [1.0, 1.4, 2.2, 1.1, 2.9, 3.3, 2.0, 2.4, 3.8, 3.0, 2.1,
                   3.6, 4.4, 3.9, 3.2, 4.7],
             "_rid": list(range(16))}
    cbase = dict(base, var="v", tvar="t", delta=1, level=95)
    for part in ({"kind": "ac"}, {"kind": "ac", "lags": 3, "level": 90},
                 {"kind": "pac"}, {"kind": "pac", "lags": 4},
                 {"kind": "yw", "lags": 4},
                 {"kind": "xcorr", "part": "u"},
                 {"kind": "xcorr", "part": "u", "lags": 3}):
        for keep in (None, [0, 1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13], []):
            spec = dict(cbase, rows=keep, **part)
            out.append(("dash_c_corr", [tagged(crows), tagged(spec)]))
    # WP-57 57-08: the control charts, serrbar and cusum (u a unit, c a
    # count, n a sample's size, a to d a row's values, m and s a mean
    # and its error, b a 0/1 value, f a fitted value, o Stata's order of
    # equal x's, tv the rows read).
    qrows = {"u": [1, 2, 3, 4, 5, 6, 7, 8],
             "c": [4, 7, 3, 12, 5, 2, 6, 4],
             "n": [90, 100, 110, 80, 90, 100, 110, 80],
             "a": [9.8, 10.4, 9.1, 10.9, 10.2, 9.6, 10.0, 11.3],
             "b2": [10.1, 9.7, 10.6, 9.9, 8.8, 10.3, 10.7, 9.5],
             "c2": [9.4, 10.8, 10.0, 10.5, 9.9, 10.1, 9.2, 10.6],
             "d": [10.6, 9.9, 9.7, 11.2, 10.4, 9.0, 10.3, 10.0],
             "m": [21.0, 19.1, 19.4, 21.7, 27.4, 20.2, 18.8, 23.5],
             "s": [3.0, 1.3, 0.8, 1.2, 2.6, 0.9, 1.1, 2.0],
             "b": [1, 0, 0, 1, 1, 0, 1, 0],
             "f": [0.8, 0.3, 0.2, 0.6, 0.7, 0.4, 0.5, 0.1],
             "x": [3.0, 1.0, 2.0, 2.0, 5.0, 4.0, 4.0, 6.0],
             "o": [4, 1, 3, 2, 7, 6, 5, 8],
             "tv": [1, 2, 3, 4, 5, 6, _N, 8],
             "_rid": list(range(8))}
    qbase = dict(base, tvar="tv")
    four = {"var": "a", "set": "a b2 c2 d"}
    for part in ({"kind": "c", "var": "c", "xv": "u"},
                 {"kind": "p", "var": "c", "xv": "u", "nv": "n"},
                 {"kind": "p", "var": "c", "xv": "u", "nv": "n", "stab": "1"},
                 dict(four, kind="r"), dict(four, kind="r", std="0.8"),
                 dict(four, kind="x"),
                 dict(four, kind="x", mean="10", std="0.8"),
                 dict(four, kind="x", lower="9", upper="11"),
                 {"kind": "x", "var": "a", "set": "a b2"},
                 {"kind": "serr", "var": "m", "sv": "s", "xv": "u"},
                 {"kind": "serr", "var": "m", "sv": "s", "xv": "u",
                  "scale": "2"},
                 {"kind": "cusum", "var": "b", "xv": "x"},
                 {"kind": "cusum", "var": "b", "xv": "x", "ord": "o"},
                 {"kind": "cusum", "var": "b", "xv": "x", "yfit": "f"}):
        for keep in (None, [0, 2, 3, 4, 7], []):
            spec = dict(qbase, rows=keep, **part)
            out.append(("dash_c_qc", [tagged(qrows), tagged(spec)]))
    return out


def calls():
    """[(function key, [arguments])] in a fixed order."""
    out = []
    for fmt in _NUMBER_FORMATS:
        for v in _NUMBERS:
            out.append(("dash_fmt", [v, fmt, None, True, "period", None]))
    for fmt in ("%9.2f", "%12.0gc", "%9.0g"):
        for v in (1234.5, 0.1, 16777217, -2.5):
            out.append(("dash_fmt", [v, fmt, "float", False, "comma", None]))
            out.append(("dash_fmt_text", [v, fmt, None, "comma", None]))
            out.append(("dash_fmt_dump", [fmt, v, "period"]))
    for fmt, values in _DATES:
        for v in values:
            out.append(("dash_fmt", [v, fmt, None, True, "period", None]))
            out.append(("dash_fmt", [v, fmt, None, False, "period", None]))
    # a date past Stata's largest double is padded to its picture's width
    for fmt, _values in _DATES:
        out.append(("dash_fmt", [1e308, fmt, None, False, "period", None]))
        out.append(("dash_r_picture_width", [fmt[fmt.index("t") + 2:]]))
    for v in (0, 1, 2, 3, 4, 7, -1, 1.5):
        out.append(("dash_fmt", [v, "%tbcal", None, True, "period", _BCAL]))
        out.append(("dash_fmt", [v, "%tbcal:NN/DD/CCYY", None, True, "period",
                                 _BCAL]))
    for fmt in _NUMBER_FORMATS + [f for f, _ in _DATES] + ["%tbcal", "%tx", ""]:
        out.append(("dash_fmt_refusal", [fmt]))
        out.append(("dash_fmt_kind", [fmt]))
        out.append(("dash_fmt_parse", [fmt]))
    for a in ("0", "7", "12345", "1e21", "0.00123", "123456789012345678901"):
        out.append(("dash_fmt_int_digit_count", [a]))
    for v in (0, -0.0, 0.1, 1 / 3, 16777217, 1e-45, 3.4e38, 123456.789):
        out.append(("dash_float32_text", [v]))

    # the CSV text
    data = obj(price=[4099, 4749.5, None, 1e21, -0.5, NAN],
               when=[1325376000000, 1325462400000, None, 0, -86400000, NAN],
               month=[1325376000000, 1328054400000, None, 0, 1, 2],
               rep=[1, 2, 3, None, 5, 1],
               wt=[0.1, 2.5, 16777217, None, 1, 2])
    text = obj(make=["AMC Concord", 'Buick "Regal"', "a,b", "=SUM(A1)", "", None],
               note=["+1", "-2", "@x", "\tt", "line\nbreak", " plain "])
    meta = obj(columns=["make", "price", "when", "month", "rep", "wt", "note",
                        "absent"],
               strings=["make", "note"],
               dates=obj(when="td", month="tm"),
               labels=obj(rep=obj(**{"1": "Poor", "2": "Fair, ok", "5": "=Best"})),
               storage=obj(wt="float"),
               headers=obj(price="Price ($)", make='The "make"'))
    out.append(("dash_csv_text", [data, text, [0, 1, 2, 3, 4, 5], meta]))
    out.append(("dash_csv_text", [data, None, [4, 0], meta]))
    for kind in ("td", "tw", "tm", "tq", "th", "ty", "tc", "tC"):
        for ms in (1325376000000, 0, -86400000, 1341100800000):
            out.append(("dash_csv_date", [ms, kind]))
            out.append(("dash_stata_number_of", [ms, kind]))
            out.append(("dash_stata_value_of", [ms, kind]))
            out.append(("dash_ms_to_ts_unit", [ms, kind[1:]]))

    # time-axis ticks
    for unit, spans in (("d", [(15341, 15349), (0, 20000), (15000, 15400),
                               (15341, 15341.5), (-700000, 3000000)]),
                        ("w", [(2600, 2700), (0, 3000), (2600, 2603)]),
                        ("m", [(480, 720), (100, 104), (0, 2000), (500, 500.2)]),
                        ("q", [(160, 240), (0, 12), (200, 201)]),
                        ("h", [(80, 120), (0, 4)]),
                        ("y", [(1960, 2020), (2000, 2003), (1000, 9000)])):
        for lo, hi in spans:
            for n in (5, 3, 10):
                out.append(("dash_tsnatscale", [lo, hi, n, unit]))
    for j in (0, 1, 11, 12, 503, 504, 719, -1, -13):
        out.append(("dash_r_ts_month_week", [j]))
    for kind in ("td", "tw", "tm", "tq", "th", "ty", "tc"):
        for c in (1325376000000, 1328054400000, 0):
            out.append(("dash_axis_period_ends", [c, kind, 0.5]))
            out.append(("dash_axis_period_ends", [c, kind, 1]))
        out.append(("dash_axis_pad", [1325376000000, 1356998400000, kind, False,
                                      [0.04, 0.04]]))
    for ms in (1325376000000, 1330473600000, 951782400000):
        out.append(("dash_axis_shift", [ms, 1, 0]))
        out.append(("dash_axis_shift", [ms, 13, 0]))
        out.append(("dash_axis_shift", [ms, 0, 3]))

    # a stepped colour key's bar (dash_cvar_step_bar's rule, WP-42 CV-8):
    # within the cuts' axis range, a zscale(range()) end beyond it, both
    # ends beyond it, an end inside it, and the bins given
    pal = ["#2d2c7d", "#3d71a4", "#5aaa9c", "#e2c34b"]
    for cuts, step, zr, nb in (([10, 20, 30], 5, None, None),
                               ([10, 20, 30], 5, [0, None], None),
                               ([10, 20, 30], 5, [-20, 70], 16),
                               ([10, 20, 30], 5, [12, 28], 8),
                               ([1.5, 2.5, 3.5], 0.25, [None, 9], 5)):
        out.append(("dash_cvar_bar_palette", [pal, cuts, step, zr, nb]))

    # a ##N minor label's text (dash_minor_text, WP-31 D1): a value label
    # met exactly or at 15 digits, the label's format() under the comma,
    # the axis writer's format and storage, a date read through its kind
    vl = [[1.0, "Domestic", 1], [2.5, "two and a half", 1],
          [0.30000000000000004, "near", 0]]
    for v, t in ((1.0, obj(valuelabel=True, vl=vl)),
                 (2.5, obj(valuelabel=True, vl=vl, lfmt="%9.1f")),
                 (0.1 + 0.2, obj(valuelabel=True, vl=vl)),
                 (3.0, obj(valuelabel=True, vl=vl)),
                 (2500.0, obj(lfmt="%9.1f", dp="comma")),
                 (2500.0, obj(afmt="%9.0gc", storage="float")),
                 (1e-7, obj()),
                 (1325376000000, obj(kind="td", afmt="%td")),
                 (1325376000000, obj(kind="tm", afmt="%tm", dp="comma"))):
        out.append(("dash_minor_text", [v, t]))

    # Stata's own ticks, picked from a page's table by range (WP-31 D15)
    rows = [[0.0, 10.0, "", [0, 5, 10]], [15341.0, 15371.0, "d", [15341, 15371]],
            [1.5, 2.5, "", [1.5, 2, 2.5]], "not a row", [1, 2, 3]]
    for lo, hi, u in ((0.0, 10.0, ""), (10.0, 0.0, ""), (0.0, 10.0 + 1e-10, ""),
                      (0.0, 10.1, ""), (15341.0, 15371.0, "d"),
                      (15341.0, 15371.0, ""), (1.5, 2.5, ""), (3.0, 4.0, "m")):
        out.append(("dash_stata_pick", [rows, lo, hi, u]))
    out.append(("dash_stata_pick", [None, 0.0, 1.0, ""]))

    # weighted statistics
    v = [14, 17, 21, 23, 28, 30]
    for w in ([1, 1, 1, 1, 1, 1], [3, 1, 2, 5, 1, 4], [0.5, 0.25, 2, 1.5, 1, 0.75],
              [0, 0, 0, 0, 0, 0]):
        for p in (25, 50, 75, 10, 100, 0):
            out.append(("dash_wpctl", [v, w, p]))
        out.append(("dash_wmean", [v, w]))
        for kind in ("", "aweight", "fweight", "iweight", "pweight"):
            out.append(("dash_kpi_moments", [v, w, kind]))
        if any(w):
            for wtype in (None, "aw", "fw", "pw", "iw"):
                out.append(("dash_weight_norm", [w, wtype, len(v)]))
    out.append(("dash_wpctl", [[], [], 50]))
    X = [[1, 4.48, 13.45], [1, 5.15, 16.87], [1, 3.2, 9.9], [1, 6.01, 20.5],
         [1, 2.25, 7.75]]
    y = [28, 23, 30, 17, 33]
    for w, wtype in ((None, None), ([2, 1, 3, 1, 2], "fw"),
                     ([4099, 4749, 3799, 10372, 4453], "aw"),
                     ([0.5, 1.5, 1, 2, 0.25], "pw"),
                     ([0.5, 1.5, 1, 2, 0.25], "iw")):
        out.append(("dash_wls", [X, y, w, wtype]))
        out.append(("dash_wls", [[r[:2] for r in X], y, w, wtype]))
    out.append(("dash_wls", [[[1, 2], [1, 2], [1, 2]], [1, 2, 3], None, None]))
    out.append(("dash_wls", [[[1, 2]], [1], None, None]))
    for w in ([4099, 4749, 3799, 10372, 4453], [1, 1, 1], [0, 2, NAN, 5]):
        out.append(("dash_weighted_sizes", [w, 5.8666751999999995, 10]))

    # surfaces
    px, py, pz = [3350, 1800, 3100, 2010, 2650, 2930], [17, 30, 19, 28, 23, 22], \
        [4749, 4816, 4453, 10372, 11385, 4099]
    for interp in ("shepard", "thinplatespline", "none"):
        out.append(("dash_contour_surface", [px, py, pz, interp, 1000]))
    out.append(("dash_shepard", [px, py, pz, 2500, 24]))
    out.append(("dash_shepard", [px, py, pz, 3350, 17]))

    # text of the composite image
    for s in ("<b>Mean</b> price &amp; <i>mpg</i>", "a &lt; b &#x27;c&#39; &nbsp;d",
              "plain", "", "<span style=\"color:red\">x</span><br>y"):
        out.append(("dash_text_of_html", [s]))
    for c in ("#1a476f", "rgb(26, 71, 111)", "rgba(26,71,111,0.5)", "navy",
              "", None, "transparent", "#fff"):
        out.append(("dash_svg_colour", [c, "#000000"]))
        out.append(("dash_svg_attr", [c, "fill"]))
        out.append(("dash_svg_attr", [c, "color"]))
    for x in (1, "12.5", "x", NAN, 'a"b<c>&'):
        out.append(("dash_svg_attr", [x, "number"]))
        out.append(("dash_svg_attr", [x, "text"]))
        out.append(("dash_composite_number", [x]))
    for x in (0.1 + 0.2, 1234567.891, 1e21, 1e-9, INF):
        out.append(("dash_composite_number", [x]))
    style = "color: #333; font-size:14px;background : white ;width:120px"
    for prop in ("color", "font-size", "background", "width", "height"):
        out.append(("dash_css_value", [style, prop]))
    out.append(("dash_css_value", [None, "color"]))
    out.extend(_shape_calls())
    out.extend(_cmd_calls())
    return out
