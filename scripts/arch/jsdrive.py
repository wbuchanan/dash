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
    return out
