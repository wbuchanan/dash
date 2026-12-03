"""dash_render_formats.py -- a part of dash's renderer: Stata display formats and dates.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


# ======================================================================
# Stata display formats
# ======================================================================
# Stata's display formats never leave Stata on their own: jsonio cannot emit
# them (its metaprint() branch is gated on a concatenation of `metaprint' and
# `filenm', so a non-empty filenm() makes it unmatchable, and StataAllToJSON
# has no format field at all -- it holds Variables.getDisplayFmt() internally
# and never serializes it).  dash therefore carries them itself, in its own
# master JSON, under build_options["formats"].  jsonio is not modified.
#
# What jsonio DOES do with a %t* variable is worse than dropping the format:
# it renders the variable THROUGH the format and emits a JSON string, while
# still reporting variableIsString=false.  sp500's `date` arrived as
# "02jan2001", _load_data coerced it to NaN, every row was dropped, and
# `dash line close date` produced a dashboard with zero data points.
# dash.ado now swaps a date variable to a plain numeric format for the
# duration of the jsonio call so the SIF value is transported intact.

_STATA_DATE_KINDS = frozenset({"tc", "tC", "td", "th", "tm", "tq", "tw", "ty"})

# %t or %-t, then exactly one kind letter, CASE SENSITIVELY -- %tc and %tC are
# different formats -- optionally followed by a custom date picture.
_DATE_FMT_RE = re.compile(r"^%-?t([cCdhmqwy])")
_STATA_MS_MIN = -58_695_840_000_000     # tc(01jan0100 00:00:00)
_STATA_MS_MAX = 253_717_919_999_999     # tc(31dec9999 23:59:59.999)
# 01jan1960 in milliseconds after 01jan1970, the epoch numpy, pandas and
# Bokeh count from: 3,653 days.
_STATA_EPOCH_UNIX_MS = -315_619_200_000


def _stata_date_kind(fmt: "str | None") -> "str | None":
    """Classify a Stata display format as one of the eight date kinds.

    Args:
        fmt: A Stata format string such as ``"%td"``, ``"%tdCCYY-NN-DD"`` or
             ``"%9.0fc"``.

    Returns:
        ``"td"``, ``"tc"``, ``"tC"``, ``"tw"``, ``"tm"``, ``"tq"``, ``"th"``
        or ``"ty"``; ``None`` when the format is not a date format.
    """
    if not fmt or not isinstance(fmt, str):
        return None
    # %d is %td's old name (WP-31 G7).
    m = _DATE_FMT_RE.match(re.sub(r"^%(-?)d", r"%\1td", fmt.strip(),
                                  count=1))
    if not m:
        return None
    return "t" + m.group(1)


def _dash_tc_from_tC(values):
    """%tc milliseconds of %tC values, as Stata's cofC() gives them (WP-31
    G2): the page's ``dash_tc_from_tC``, a column in one call (one second
    subtracted per leap second at or before the instant; NaN and the
    infinities stay as they are).  A float64 array."""
    return np.asarray(_dash_js_map("dash_tc_from_tC",
                                   np.asarray(values, dtype=float).ravel(),
                                   arrays="numpy"), dtype=float)


def _stata_dates_to_datetime(values: "pd.Series", kind: str,
                             fractions: bool = False) -> "pd.Series":
    """Convert Stata SIF values of a given date *kind* to datetime64[ms].

    ``%tw``, ``%tm``, ``%tq`` and ``%th`` count CALENDAR periods, not
    fixed-length intervals, so they cannot be converted by multiplication;
    the timestamp is built from the period index.  ``%ty`` is the year
    itself and is not offset from 1960 at all (verified: ``display %ty 38``
    prints ``38``).

    Element by element: each value is converted, or found unconvertible, on
    its own, with numpy arithmetic and a mask rather than one pandas call
    over the column -- under pandas 2.3 a single date past 2262 made
    ``pd.to_timedelta`` raise, and the handler emptied every date of the
    column (a 31dec9999 "no end date" placeholder took the whole axis, its
    tooltips and its filter with it).  The result is millisecond datetime64
    under pandas 2.3 and 3.0 alike, which holds Stata's whole range,
    01jan0100 to 31dec9999.  As Stata displays them (measured 24sep2026): a
    fraction is floored to the millisecond (%tc 1.9999 is .001, -0.5 is
    23:59:59.999) or to the period that holds it (%tm 745.5 is 2022m2); a
    %td fraction keeps its time of day, as the value's place on an axis;
    and the calendar is proleptic Gregorian, as numpy's is
    (``mdy(10,15,1582) - mdy(10,4,1582)`` is 11).

    With *fractions* (the data loader's columns; WP-31 G6) a period
    kind's fraction is placed where twoway draws it, linearly between its
    period's start and the next (measured: %tm 745.5 halfway between
    2022m2 and 2022m3); without it, the period's start, as the axis code
    and its JavaScript twin convert period numbers.

    Args:
        values: Numeric Stata values.
        kind:   One of :data:`_STATA_DATE_KINDS`.
        fractions: Place a period's fraction between periods.

    Returns:
        A datetime64[ms] Series with a fresh RangeIndex.  A missing value is
        ``NaT``, and so, alone, is a value outside Stata's date range, which
        Stata itself prints as a bare number; those are counted in a
        warning.
    """
    series = pd.Series(values).reset_index(drop=True)
    try:
        raw = pd.to_numeric(series, errors="coerce").to_numpy(
            dtype="float64", na_value=np.nan)
    except (OverflowError, TypeError, ValueError):
        # pandas raises for the whole column on one integer too large for a
        # double (errors="coerce" does not cover it).  Such an integer is a
        # value, not a missing one: it becomes an infinity, which fails the
        # range test below and is counted.
        floats = []
        for x in series.tolist():
            try:
                floats.append(float(x))
            except OverflowError:
                floats.append((math.inf if x > 0 else -math.inf)
                              if isinstance(x, int) else math.nan)
            except (TypeError, ValueError):
                floats.append(math.nan)
        raw = np.array(floats, dtype="float64")
    n = len(raw)

    if kind == "tC":
        # Stata's own leap-second table (WP-31 G2): the axis holds %tc
        # milliseconds, so a %tC value is cofC()'s first.
        raw = _dash_tc_from_tC(raw)

    # Milliseconds after 01jan1960, NaN where there is no date.  A %td
    # value and a period's start are the page's dash_ts_unit_to_ms (epoch
    # milliseconds, a column in one call); numpy's own warnings for NaN, an
    # infinity or 1e300 are the mask's business.
    ms = np.full(n, np.nan)
    with np.errstate(invalid="ignore", over="ignore"):
        if kind in ("tc", "tC"):
            ms = np.floor(raw)
        elif kind == "td" or kind in ("tw", "tm", "tq", "th", "ty"):
            def _start_ms(v):
                return np.asarray(_dash_js_map(
                    "dash_ts_unit_to_ms", v, kind, arrays="numpy"),
                    dtype=float) - _STATA_EPOCH_UNIX_MS
            idx = raw if kind == "td" else np.floor(raw)
            ms = _start_ms(idx)
            if kind != "td" and fractions:
                # The data loader's columns (WP-31 G6): a period's fraction
                # placed linearly between its start and the next, floored
                # to the millisecond, where twoway draws it.
                frac = raw - idx
                part = np.isfinite(ms) & np.isfinite(frac) & (frac > 0)
                if part.any():
                    nxt = _start_ms(idx + 1.0)
                    part &= np.isfinite(nxt)
                    ms[part] = np.floor(ms[part] + frac[part]
                                        * (nxt[part] - ms[part]))
    ok = np.isfinite(ms) & (ms >= _STATA_MS_MIN) & (ms <= _STATA_MS_MAX)
    unix_ms = np.zeros(n, dtype=np.int64)
    unix_ms[ok] = ms[ok].astype(np.int64) + _STATA_EPOCH_UNIX_MS
    stamps = unix_ms.astype("datetime64[ms]")
    stamps[~ok] = np.datetime64("NaT", "ms")
    out = pd.Series(stamps)

    lost = int((~np.isnan(raw) & ~ok).sum()) if kind in _STATA_DATE_KINDS \
        else 0
    if lost:
        # Coerce rather than raise, but never silently, and count only the
        # values that are not dates: a missing value was never one.
        warnings.warn(
            f"dash: {lost} value(s) of a %{kind} variable fall outside "
            f"Stata's date range, 01jan0100 to 31dec9999, where Stata shows "
            f"the number rather than a date; they are shown as missing.",
            UserWarning, stacklevel=3,
        )
    return out


def _dash_date_units(column, kind):
    """A date column (datetimes, or epoch milliseconds) in its Stata units:
    the page's ``dash_date_units``, a column in one call.  twoway computes
    every layer from a date in the variable's own units -- days for ``%td``
    (the time of day kept as a fraction), milliseconds after 01jan1960 for
    ``%tc``/``%tC``, and period numbers for ``%tw``, ``%tm``, ``%tq``,
    ``%th`` and ``%ty`` -- where dash holds the column in epoch
    milliseconds, the unit its axis is drawn in (WP-29 P0.8).  Any other
    *kind* leaves the milliseconds unchanged.  A missing value, or one
    outside Stata's dates (01jan0100 to 31dec9999), is NaN.  Returns a
    float64 array."""
    ms = _dash_float_values(column, coerce=True)
    if kind not in _DASH_DATE_UNIT_KINDS:
        return ms
    return np.asarray(_dash_js_map("dash_date_units",
                                   np.asarray(ms, dtype=float), kind,
                                   arrays="numpy"), dtype=float)


#: The kinds whose units _dash_date_units reads (the page's dash_date_units).
_DASH_DATE_UNIT_KINDS = ("td", "tc", "tC", "tw", "tm", "tq", "th", "ty")


#: The tag of dash's one date-units transform per kind (WP-30 P1.23a).
_DASH_DATE_UNITS_TAG = "dash_date_units:"

#: The page's civil calendar (ARCH-4 task 5a: one definition): days since
#: 1970-01-01 of a proleptic-Gregorian y-m-d and back, by integer era
#: arithmetic that holds every integer year (no Date object), the first
#: of the next month, epoch ms in a Stata date unit with the fraction of
#: the period elapsed (None outside Stata's dates), the Stata period a
#: day falls in and the first day of a period; with the floor division
#: and modulus they and their callers read (dash_r_fdiv, dash_r_pmod).
#: Every script that reads a date holds this one text: the date units
#: (_DASH_DATE_UNITS_JS, shipped alone in every date column's transform,
#: and first in _DASH_AXIS_FINISH_JS, whose date ticks and period starts
#: read it) and the date writers (_DASH_FMT_JS, shipped alone in every
#: formatter).  _FILTER_JS, which holds both, declares it twice, the same
#: text, once outside its try block and once inside.
#: _dash_unix_ms_to_unit calls dash_ms_to_ts_unit.
_DASH_CIVIL_JS = r"""function dash_r_fdiv(a, b) { return Math.floor(a / b); }
function dash_r_pmod(a, b) { return a - b * Math.floor(a / b); }
function dash_r_days_from_civil(y, m, d) {
let yy, mp, era, yoe, doy, doe;
yy = y;
mp = m - 3;
if (m <= 2) {
yy = y - 1;
mp = m + 9;
}
era = dash_r_fdiv(yy, 400);
yoe = yy - era * 400;
doy = dash_r_fdiv(153 * mp + 2, 5) + d - 1;
doe = yoe * 365 + dash_r_fdiv(yoe, 4) - dash_r_fdiv(yoe, 100) + doy;
return era * 146097 + doe - 719468;
}
function dash_r_civil_from_days(days) {
let z, era, doe, yoe, doy, mp, d, m, y;
z = days + 719468;
era = dash_r_fdiv(z, 146097);
doe = z - era * 146097;
yoe = dash_r_fdiv(doe - dash_r_fdiv(doe, 1460) + dash_r_fdiv(doe, 36524) - dash_r_fdiv(doe, 146096), 365);
doy = doe - (365 * yoe + dash_r_fdiv(yoe, 4) - dash_r_fdiv(yoe, 100));
mp = dash_r_fdiv(5 * doy + 2, 153);
d = doy - dash_r_fdiv(153 * mp + 2, 5) + 1;
m = mp - 9;
if (mp < 10) {
m = mp + 3;
}
y = yoe + era * 400;
if (m <= 2) {
y += 1;
}
return [y, m, d];
}
function dash_r_ts_next_month(y, m) {
if (m === 12) {
return dash_r_days_from_civil(y + 1, 1, 1);
}
return dash_r_days_from_civil(y, m + 1, 1);
}
// Epoch ms in a Stata date unit ("d", "w", "m", "q", "h" or "y"), with
// the fraction of the current period elapsed; null outside Stata's dates
// (01jan0100 to 31dec9999), for a value that is not a number, and for an
// unknown unit.  _dash_unix_ms_to_unit calls it; dash_stata_value_of and
// the date ticks (dash_ts_axis_ticks) too.
function dash_ms_to_ts_unit(ms, unit) {
    if (ms === null || ms === undefined || typeof ms === "boolean") return null;
    ms = Number(ms);
    const E = @@DASH_TS_EPOCH@@;
    if (!(isFinite(ms) && @@DASH_TS_MSMIN@@ + E <= ms && ms <= @@DASH_TS_MSMAX@@ + E)) return null;
    if (unit === "d") return (ms - E) / 86400000.0;
    const day = Math.floor(ms / 86400000.0);
    const frac_day = ms / 86400000.0 - day;
    const c = dash_r_civil_from_days(day);
    const y = c[0], mon = c[1] - 1;
    const first = dash_r_days_from_civil(y, c[1], 1);
    const nxt = dash_r_ts_next_month(y, c[1]);
    const in_month = (day - first + frac_day) / (nxt - first);
    if (unit === "w") {
        const jan1 = dash_r_days_from_civil(y, 1, 1);
        return (y - 1960) * 52 + Math.min(51.999, (day - jan1 + frac_day) / 7.0);
    }
    const months = (y - 1960) * 12 + mon + in_month;
    const per = {m: 1, q: 3, h: 6, y: 12}[unit];
    if (per === undefined) return null;
    if (unit === "y") return 1960 + months / 12.0;
    return months / per;
}
// The Stata period of a period kind (%tw-%ty) that day z (days since
// 1970-01-01) falls in: its year for %ty, else the number of its month,
// quarter, half or week since 1960's first (week 52 of a year holds its
// last 8 or 9 days); null for any other kind.  Whole days only, by the
// civil calendar above.  The periods of dash_date_units (the build's
// _dash_date_units) and dash_stata_number_of (_dash_stata_number_of), and
// the date ticks' week of a day (dash_r_ts_day_week, dash_r_ts_month_week).
function dash_period_of_day(z, kind) {
    const c = dash_r_civil_from_days(z);
    const y = c[0], m = c[1];
    if (kind === "ty") return y;
    if (kind === "tm") return (y - 1960) * 12 + m - 1;
    if (kind === "tq") return (y - 1960) * 4 + Math.floor((m - 1) / 3);
    if (kind === "th") return (y - 1960) * 2 + Math.floor((m - 1) / 6);
    if (kind === "tw") {
        return (y - 1960) * 52
            + Math.min(51, Math.floor((z - dash_r_days_from_civil(y, 1, 1)) / 7));
    }
    return null;
}
// Days since 1970-01-01 of the start of whole period p of a period kind
// (%tw-%ty: Jan 1 + 7k of its year, the first of its month, quarter or
// half, Jan 1), by civil-calendar arithmetic (dash_r_days_from_civil)
// that holds every integer year; NaN for any other kind.  The page's one
// rule for a period's start (ARCH-4 task 5a): the period starts of
// dash_axis_period_start, dash_literal_to_ms, dash_axis_value_of, the
// date ticks' (dash_ts_unit_to_ms, dash_r_ts_month_day).
function dash_period_start_days(p, kind) {
    if (kind === "ty") return dash_r_days_from_civil(p, 1, 1);
    const per = kind === "tm" ? 12 : kind === "tq" ? 4 : kind === "th" ? 2
        : kind === "tw" ? 52 : 0;
    if (!per) return NaN;
    const y = 1960 + Math.floor(p / per), k = p - (y - 1960) * per;
    if (kind === "tw") return dash_r_days_from_civil(y, 1, 1) + 7 * k;
    return dash_r_days_from_civil(y, k * (12 / per) + 1, 1);
}
"""
for _tok, _val in (("@@DASH_TS_EPOCH@@", _STATA_EPOCH_UNIX_MS),
                   ("@@DASH_TS_MSMIN@@", _STATA_MS_MIN),
                   ("@@DASH_TS_MSMAX@@", _STATA_MS_MAX)):
    _DASH_CIVIL_JS = _DASH_CIVIL_JS.replace(_tok, "(%s)" % json.dumps(_val))
del _tok, _val

#: The page-side twin of ``_dash_date_units``: epoch ms to a date kind's
#: Stata units (a period floored, dash_period_of_day), NaN outside Stata's
#: dates.  Fixed code after the civil calendar (_DASH_CIVIL_JS), which it
#: carries into every date column's transform; the kind is data in args.
#: No Date object (WP-30 P1.23a, TR-35.8).
_DASH_DATE_UNITS_JS = _DASH_CIVIL_JS + """
function dash_date_units(v, kind) {
    var E = @EPOCH@;
    var ms = Number(v);
    if (!isFinite(ms) || ms < @MS_MIN@ + E
        || ms > @MS_MAX@ + E) { return NaN; }
    if (kind === "td") { return (ms - E) / 86400000; }
    if (kind === "tc" || kind === "tC") { return ms - E; }
    var p = dash_period_of_day(Math.floor(ms / 86400000), kind);
    return p === null ? ms : p;
}
""".replace("@EPOCH@", repr(float(_STATA_EPOCH_UNIX_MS))).replace(
    "@MS_MIN@", repr(float(_STATA_MS_MIN))).replace(
    "@MS_MAX@", repr(float(_STATA_MS_MAX)))


#: The data file's column layout (WP-32, GAPS3 G3b): the writer's
#: ``dataFormat``.  A file without the key is the row layout jsonio wrote
#: (``values``, one object per observation), still read; any other value is
#: refused.
_DASH_DATA_FORMAT = "dash-columns-1"

#: The binary column types a column-layout file may hold: little-endian
#: float64, and float32 for a column every value of which is exactly one.
_DASH_COLUMN_DTYPES = ("<f8", "<f4")


def _dash_decode_columns(sj):
    """Decode a column-layout data file's ``columns`` in place (WP-32, G3b).

    Nothing is done for a file without ``dataFormat`` (the row layout).
    Otherwise every name in ``variableNames`` must have its column -- a
    string variable a list of ``numberOfRecords`` texts, any other a
    ``{"dtype", "base64"}`` pair of a type in :data:`_DASH_COLUMN_DTYPES`
    holding exactly ``numberOfRecords`` values -- or ``ValueError`` is
    raised, as for a file that is not JSON.  A numeric column becomes a
    float64 array of its own (writable), each value no double holds
    (NaN, an infinity) missing, as the row reader reads them; a column
    already decoded is kept.  Columns no variable names are dropped.
    """
    if not isinstance(sj, dict) or "dataFormat" not in sj:
        return
    if sj["dataFormat"] != _DASH_DATA_FORMAT:
        raise ValueError("dash: the data file's layout is not one this "
                         "renderer reads.")
    n = sj.get("numberOfRecords")
    names = sj.get("variableNames")
    cols = sj.get("columns")
    if (type(n) is not int or n < 0 or not isinstance(names, list)
            or not all(isinstance(v, str) for v in names)
            or len(set(names)) != len(names) or not isinstance(cols, dict)):
        raise ValueError("dash: the data file's columns are malformed.")
    flags = dict(sj.get("variableTypeIsString") or {})
    flags.update(sj.get("variableIsString") or {})
    out = {}
    for v in names:
        c = cols.get(v)
        if flags.get(v):
            if (not isinstance(c, list) or len(c) != n
                    or not all(isinstance(x, str) for x in c)):
                raise ValueError(f"dash: the data file's column {v!r} is "
                                 f"malformed.")
            out[v] = c
            continue
        if (isinstance(c, np.ndarray) and c.dtype == np.float64
                and c.shape == (n,)):
            out[v] = c
            continue
        if (not isinstance(c, dict) or c.get("dtype") not in
                _DASH_COLUMN_DTYPES or not isinstance(c.get("base64"), str)):
            raise ValueError(f"dash: the data file's column {v!r} is "
                             f"malformed.")
        dt = np.dtype(c["dtype"])
        # binascii.Error, a bad character or length, is a ValueError.
        raw = base64.b64decode(c["base64"], validate=True)
        if len(raw) != n * dt.itemsize:
            raise ValueError(f"dash: the data file's column {v!r} does not "
                             f"hold {n} values.")
        a = np.frombuffer(raw, dtype=dt).astype(np.float64)
        a[~np.isfinite(a)] = np.nan
        out[v] = a
    sj["columns"] = out


#: The layer types whose axis twoway labels with numbers when its format
#: comes from them, a date variable's included (WP-44 AX-18): their serset
#: column is twoway's own ``%9.0g`` (measured on sysuse sp500,
#: test/fixtures/date_axis_rule_truth.json ``ax18.first_<type>``: these
#: label ``(<type> close date) (scatter close date)`` 15000 ... 15400;
#: fpfit, fpfitci, lowess, mspline, mband and histogram keep the dates).
_DASH_NUMBER_FIRST_TYPES = frozenset({
    # BEGIN table _DASH_NUMBER_FIRST_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lfit", "qfit", "lfitci", "qfitci", "kdensity", "lpoly", "lpolyci",
    "scatteri", "pci", "pcarrowi", "function",
    # END table _DASH_NUMBER_FIRST_TYPES
})


def _dash_figure_date_kind(plots, key, fallback, date_vars, axis_no=1):
    """The date kind of a figure's x (``key="xvar"``) or y axis number
    *axis_no*, or None.

    Every layer drawn on that axis must agree: a date series and a numeric
    one cannot share a date axis, and picking the first plot's answer would
    misplace the other.  The saved renderer's rule, in both modes.  A layer
    counts only on its own axis (``xaxis(2)``/``yaxis(2)`` is axis 2), so a
    second axis of numbers leaves the first axis's dates (WP-30 P1.23a,
    D-35a); with no layer on axis 1, every layer counts there (D-35g).
    Range bounds (``yvar1``, ``yvar2``) and paired coordinates (``y1var``
    ... ``x2var``) count; ``scatteri``, ``pci``, ``pcarrowi`` and
    ``function`` name no variable and never count.  A layer that names
    nothing on *key* counts *fallback*.

    A univariate layer (histogram, kdensity) draws its variable on x, as
    twoway does, so its ``var`` counts on the ``"xvar"`` key and nothing on
    ``"yvar"`` (WP-29 P0.8); a horizontal one on ``"yvar"`` (WP-30 P1.9a,
    through :func:`_dash_layer_axis_names`).
    twoway labels an axis in the format of the layer its format comes
    from (:func:`_dash_axis_format_layer`); when that layer is one of
    :data:`_DASH_NUMBER_FIRST_TYPES`, the format is ``%9.0g`` and the axis
    is a numeric one labelled with the variable's numbers (WP-44 AX-18,
    measured: test/fixtures/date_axis_rule_truth.json ``ax18.first_*``,
    ``ax18.ygrp_*``), so the kind is None.
    """
    if not date_vars:
        return None
    layers = [_dash_layer_axis_names(p, key)
              for p in (plots or []) if isinstance(p, dict)]
    layers = [(a, names) for a, names in layers if a is not None]
    on = [names for a, names in layers if a == axis_no]
    if not on and axis_no == 1:
        on = [names for _a, names in layers]
    kinds = set()
    for names in on:
        for name in (names or [fallback]):
            if name:
                kinds.add(date_vars.get(name))
    if not kinds or len(kinds) > 1 or None in kinds:
        return None
    chosen = _dash_axis_format_layer(plots, "x" if key == "xvar" else "y",
                                     str(axis_no))
    if isinstance(chosen, dict) \
            and str(chosen.get("type", "")).lower() \
            in _DASH_NUMBER_FIRST_TYPES:
        return None
    return kinds.pop()


def _dash_mlabel_varformat(options, mlabel_var, layer_vars):
    """The format a layer's marker labels of *mlabel_var* are written in
    (WP-47 MS-5): ``mlabformat()`` when given; else the layer's
    ``yvarformat()`` when *mlabel_var* is one of its y variables, or its
    ``xvarformat()`` when it is its x variable -- read as the axis reads
    them (:func:`_dash_axis_format_text`, the first word) and only a
    ``%f``, ``%g`` or ``%e`` number format; else ``""``.  *layer_vars* is
    ``((y, ...), x)`` (varlabel_mlabel_truth.json varformat.y 22.00,
    varformat.x 2930.0, varformat.other price's own 4,099, varformat.both
    mlabformat()'s 22.0).  Never raises."""
    opts = options if isinstance(options, dict) else {}
    own = str(opts.get("mlabformat", "") or "").strip()
    if own:
        return own
    if not (isinstance(layer_vars, (tuple, list)) and len(layer_vars) == 2
            and mlabel_var):
        return ""
    ys, x = layer_vars
    ys = tuple(ys) if isinstance(ys, (tuple, list)) else (ys,)
    if mlabel_var in ys:
        fmt = _dash_axis_format_text(opts.get("yvarformat"), first=True)
    elif mlabel_var == x:
        fmt = _dash_axis_format_text(opts.get("xvarformat"), first=True)
    else:
        return ""
    return fmt if re.match(r"^%-?\d*\.?\d*[fge]c?$", fmt or "") else ""


def _dash_format_layer_of(layers, dim, n):
    """The layer axis *n* (a string) of *dim* takes its format from, of
    *layers* (``(index, plot, xaxes, yaxes)``), or None: the first layer
    of the group (by the axis used in the other dimension) whose first
    layer comes last (:func:`_dash_axis_tick_formats`)."""
    on = [(i, p, (ya if dim == "x" else xa)[0])
          for i, p, xa, ya in layers if n in (xa if dim == "x" else ya)]
    if not on:
        return None
    firsts = {}
    for i, p, oth in on:
        firsts.setdefault(oth, (i, p))
    return max(firsts.values(), key=lambda t: t[0])[1]


def _dash_log_date(kind, log):
    """``(kind, None)``, or ``(None, kind)`` for a date axis (*kind* set)
    with a log scale (*log*): twoway draws it as a log scale in the
    variable's units, ticked and labelled as its date axis (measured:
    test/fixtures/date_axis_rule_truth.json ``ax18.log_*``), so the figure
    makes a numeric log axis whose layers draw the dates in Stata units
    (WP-44 AX-18)."""
    if kind and log:
        return (None, kind)
    return (kind, None)


def _dash_note_not_dates(option, texts, kind):
    """Name the numbers an axis option gave a date axis that are no date."""
    if not texts:
        return
    shown = ", ".join(_dash_display(str(t), 40) for t in texts[:5])
    more = "" if len(texts) <= 5 else f" and {len(texts) - 5:,} more"
    warnings.warn(
        f"dash: {option}(): {shown}{more} is not a date a %{kind} axis can "
        f"show (Stata's range is 01jan0100 to 31dec9999); not drawn.",
        UserWarning, stacklevel=3)


def _dash_date_transform(kind, cache=None):
    """The one ``CustomJSTransform`` per date *kind* (and per document,
    through *cache*) that draws an epoch-ms date field in its Stata units
    on an axis that is no date axis (WP-30 P1.23a, D-35d).  Its code is the
    fixed ``_DASH_DATE_UNITS_JS``; the kind, checked against the fixed set
    first (a hostile kind raises ValueError), is data in ``args``."""
    from bokeh.models import CustomJSTransform
    if not isinstance(kind, str) or kind not in _STATA_DATE_KINDS:
        raise ValueError("dash: not a Stata date kind")
    key = ("date-units", kind)
    if cache is not None and key in cache:
        return cache[key]
    model = CustomJSTransform(
        args={"kind": kind},
        func=_DASH_DATE_UNITS_JS + "return dash_date_units(x, kind);",
        v_func=(_DASH_DATE_UNITS_JS
                + "var out = new Float64Array(xs.length); "
                "for (var i = 0; i < xs.length; i++) { "
                "out[i] = dash_date_units(xs[i], kind); } return out;"),
        tags=[_DASH_DATE_UNITS_TAG + kind])
    if cache is not None:
        cache[key] = model
    return model

# Milliseconds in a day.  Bokeh transports datetimes as epoch milliseconds,
# but DateSlider.step and DateRangeSlider.step are in units of DAYS.
_MS_PER_DAY = 86_400_000.0
# Stata date formats whose values are whole calendar days or coarser.  A
# fraction of a day is not a value these can take, so their slider step is
# floored at one day.  %tc and %tC are clock values and are not in this set.
_CALENDAR_DATE_KINDS = frozenset({"td", "tw", "tm", "tq", "th", "ty"})


def _is_clock_kind(kind: str) -> bool:
    """True for Stata's clock formats, whose values are finer than a day."""
    return str(kind or "").lstrip("%") in ("tc", "tC")
_DASH_COMPASS_CLOCK = ("c", "ne", "ne", "e", "se", "se", "s", "sw", "sw",
                       "w", "nw", "nw", "n")


def _dash_fallback_format(var, axis_kind, formats, date_vars, cache):
    """The ``CustomJSHover`` a computed layer's tooltip writes *var*'s
    values with, or None (WP-30 P1.23b).

    A date variable is written in its date format: from epoch
    milliseconds when the figure draws it on its own date axis
    (*axis_kind* equal to its kind), else from the Stata value.  A
    variable with a numeric display format (``f``, ``g`` or ``e``) is
    written in it.  Anything else, and a name that is not a Stata name,
    keeps the tooltip's own precision.  The column is computed in double,
    so no storage type applies.
    """
    if not var or not _dash_is_stata_name(var):
        return None
    formats = formats or {}
    kind = (date_vars or {}).get(var)
    if kind in _STATA_DATE_KINDS:
        return _dash_fmt_hover(_dash_date_fmt(formats.get(var, ""), kind),
                               kind if axis_kind == kind else "", "", cache)
    fmt = formats.get(var)
    if fmt and _dash_fmt_kind(fmt) in ("f", "g", "e"):
        return _dash_fmt_hover(fmt, "", "", cache)
    return None


#: The Stata display-format writer's JavaScript twin (WP-28 S04): every
#: function in this string is a line-for-line transliteration of the
#: Python writer above it (dash_fmt_parse .. dash_html_escape), same
#: branch order, same rounding rule, same narrow-width and comma
#: corrections, checked row for row against the SAME
#: test/fixtures/format_truth.json
#: (test/test_display_format_writer.py::TestJavaScriptTwin).  Numbers are
#: never rounded through float division or toFixed/toPrecision (both use
#: the *platform's* rounding, not Stata's): every rounding decision is
#: made on the value's EXACT decimal expansion, extracted from its IEEE
#: 754 bits with BigInt (dash_fmt_exact_decimal), the same technique
#: Python's Decimal(a_float) gives for free.  It is prepended exactly
#: once to each shipped script (04-10): _DASH_FILTER_MASK_JS (so
#: _FILTER_JS and _DASH_CSV_SAVED_JS carry it), _DASH_CSV_SERVED_JS, and
#: the brush wiring -- never to _DASH_CSV_JS itself, which would define
#: dash_fmt twice.
_DASH_FMT_JS = """
// ===========================================================================
// The Stata display-format writer (WP-28 S04).  Python original:
// dash_render.py's _dash_fmt_parse .. _dash_html_escape (module scope).
// ===========================================================================

var _DASH_FMT_NUM_RE = /^%(-)?(0)?(\\d{1,4})([.,])(\\d{1,4})(f|g|e)(c)?$/;
var _DASH_FMT_DATE_RE = /^%(-)?t([cCdhmqwy])(.*)$/;
var _DASH_FMT_TB_RE = /^%tb([A-Za-z_][A-Za-z0-9_]{0,31})(?::(.*))?$/;
var _DASH_FMT_X_RE = /^%-?\\d*x$/;
var _DASH_FMT_H_RE = /^%-?\\d*[HL]$/;

function dash_fmt_parse(fmt) {
    // _dash_fmt_parse
    if (fmt === null || fmt === undefined || typeof fmt !== "string") {
        return null;
    }
    fmt = fmt.trim();
    if (!/^[\\x00-\\x7F]*$/.test(fmt) || fmt.length > 60) {
        return null;
    }
    var m = _DASH_FMT_NUM_RE.exec(fmt);
    if (m) {
        if (m[3].length > 4 || m[5].length > 4) {
            return null;
        }
        var width = parseInt(m[3], 10), dec = parseInt(m[5], 10);
        if (!(width >= 1 && width <= 2045) || dec >= width) {
            return null;
        }
        return {kind: m[6], width: width, dec: dec, left: !!m[1],
                zero: !!m[2], group: !!m[7], comma_dec: m[4] === ",",
                tkind: null, picture: null};
    }
    // %d is %td's old name (WP-31 G7).
    m = _DASH_FMT_DATE_RE.exec(fmt.replace(/^%(-?)d/, "%$1td"));
    if (m) {
        return {kind: "t", width: null, dec: null, left: !!m[1],
                zero: false, group: false, comma_dec: false,
                tkind: m[2], picture: m[3]};
    }
    m = _DASH_FMT_TB_RE.exec(fmt);
    if (m) {
        return {kind: "t", width: null, dec: null, left: false, zero: false,
                group: false, comma_dec: false, tkind: "b",
                picture: m[2] || "", bcal: m[1]};
    }
    if (_DASH_FMT_X_RE.test(fmt)) {
        return {kind: "x", width: null, dec: null, left: false,
                zero: false, group: false, comma_dec: false,
                tkind: null, picture: null};
    }
    if (_DASH_FMT_H_RE.test(fmt)) {
        return {kind: "H", width: null, dec: null, left: false,
                zero: false, group: false, comma_dec: false,
                tkind: null, picture: null};
    }
    return null;
}

function dash_fmt_kind(fmt) {
    // _dash_fmt_kind
    var parsed = dash_fmt_parse(fmt);
    return parsed ? parsed.kind : null;
}

function dash_fmt_refusal(fmt) {
    // _dash_fmt_refusal
    var kind = dash_fmt_kind(fmt);
    if (kind === "x") {
        return fmt + " is a hexadecimal display format the dashboard cannot write";
    }
    if (kind === "H") {
        return fmt + " is an IEEE byte-dump display format the dashboard cannot write";
    }
    if (kind === null) {
        return fmt + " is not a display format dash writes";
    }
    return null;
}

// ---- Exact decimal arithmetic on a double's own IEEE 754 bits ------------
// _dash_stata_round's JS twin: BigInt-exact, never toFixed/toPrecision
// (platform rounding) and never plain float division for a scientific
// mantissa (20.5 / 10.0 is 2.0499999999999998 in IEEE 754, not 2.05).

function dash_fmt_exact_decimal(x) {
    // x: a non-negative finite number.  {int, frac}: digit strings; the
    // decimal point sits between them (frac may be "").
    if (x === 0) {
        return {int: "0", frac: ""};
    }
    var buf = new ArrayBuffer(8);
    var dv = new DataView(buf);
    dv.setFloat64(0, x, false);
    var hi = dv.getUint32(0, false), lo = dv.getUint32(4, false);
    var expBits = (hi >>> 20) & 0x7FF;
    var mantissa = BigInt(hi & 0xFFFFF) * 4294967296n + BigInt(lo);
    var exponent;
    if (expBits === 0) {
        exponent = -1074;
    } else {
        mantissa = mantissa + (1n << 52n);
        exponent = expBits - 1075;
    }
    var intPart, frac = "";
    if (exponent >= 0) {
        intPart = (mantissa << BigInt(exponent)).toString();
    } else {
        var denom = 1n << BigInt(-exponent);
        intPart = (mantissa / denom).toString();
        var rem = mantissa % denom;
        var digits = [];
        var maxDigits = 1100;
        while (rem !== 0n && digits.length < maxDigits) {
            rem *= 10n;
            digits.push((rem / denom).toString());
            rem = rem % denom;
        }
        frac = digits.join("");
    }
    return {int: intPart, frac: frac};
}

function dash_fmt_shift_decimal(ed, shift) {
    // ed's value / 10**shift, exact (a decimal-point shift): the
    // scientific mantissa a / 10**exp, with no float division.
    var digits = ed.int + ed.frac;
    var pointPos = ed.int.length - shift;
    if (pointPos <= 0) {
        digits = "0".repeat(1 - pointPos) + digits;
        pointPos = 1;
    }
    if (pointPos >= digits.length) {
        digits = digits + "0".repeat(pointPos - digits.length);
    }
    var intPart = digits.slice(0, pointPos).replace(/^0+(?=\\d)/, "");
    var fracPart = digits.slice(pointPos);
    return {int: intPart || "0", frac: fracPart};
}

function dash_fmt_bigint_add1(s) {
    var r = (BigInt(s) + 1n).toString();
    return r.length < s.length ? r.padStart(s.length, "0") : r;
}

function dash_fmt_round_digits(ed, ndigits, halfEven) {
    // ed (exact {int, frac}) rounded to ndigits decimal places: {int, frac}
    // with frac.length === ndigits.  _dash_stata_round's core.
    if (ndigits < 0) {
        ndigits = 0;
    }
    var frac = ed.frac;
    while (frac.length < ndigits + 1) {
        frac += "0";
    }
    var kept = frac.slice(0, ndigits);
    var nextDigit = frac.charAt(ndigits);
    var rest = frac.slice(ndigits + 1);
    var restNonZero = /[1-9]/.test(rest);
    var nd = nextDigit === "" ? 0 : parseInt(nextDigit, 10);
    var roundUp = false;
    if (nd > 5 || (nd === 5 && restNonZero)) {
        roundUp = true;
    } else if (nd === 5 && !restNonZero) {
        var lastKeptChar = ndigits > 0
            ? kept.charAt(ndigits - 1)
            : ed.int.charAt(ed.int.length - 1);
        var lastDigit = lastKeptChar === "" ? 0 : parseInt(lastKeptChar, 10);
        roundUp = halfEven ? ((lastDigit % 2) === 1) : true;
    }
    var combined = ed.int + kept;
    if (roundUp) {
        combined = dash_fmt_bigint_add1(combined);
    }
    var splitAt = combined.length - ndigits;
    var newInt = (splitAt > 0 ? combined.slice(0, splitAt) : "0")
        .replace(/^0+(?=\\d)/, "");
    var newFrac = ndigits > 0 ? combined.slice(splitAt) : "";
    return {int: newInt || "0", frac: newFrac};
}

function dash_fmt_decimal_text(ed, decimals) {
    // _dash_decimal_text: ed already rounded to `decimals` places.
    var frac = (ed.frac + "0".repeat(decimals)).slice(0, decimals);
    return decimals ? ed.int + "." + frac : ed.int;
}

function dash_fmt_int_digit_count(a) {
    // _dash_int_digit_count
    if (a < 1) {
        return 0;
    }
    return dash_fmt_exact_decimal(Math.floor(a)).int.length;
}

function dash_r_group_thousands(digits) {
let out, n, i;
out = "";
n = digits.length;
for (i = 0; i < n; i += 1) {
if ((i > 0) && (dash_r_pmod(n - i, 3) === 0)) {
out += ",";
}
out += digits[i];
}
return out;
}
function dash_r_swap_decimal_comma(text) {
let out, i, c;
out = "";
for (i = 0; i < text.length; i += 1) {
c = text[i];
if (c === ".") {
out += ",";
} else {
if (c === ",") {
out += ".";
} else {
out += c;
}
}
}
return out;
}
function dash_r_sci_decimals(width, exp_digits, dec, sig_digits) {
let base, floor, cap;
base = width - 8;
floor = 0;
if (exp_digits === 2) {
base = width - 7;
floor = 1;
}
if (dec === 0) {
return floor > base ? floor : base;
}
cap = dec;
if (sig_digits === true) {
cap = (2 > dec ? 2 : dec) - 1;
}
return floor > (base < cap ? base : cap) ? floor : (base < cap ? base : cap);
}
function dash_r_tokenize_picture(picture) {
let tokens, i, n, c, matched, code;
tokens = [];
i = 0;
n = picture.length;
while (i < n) {
c = picture[i];
if ((c === "!") && (i + 1 < n)) {
tokens.push(["lit", picture[i + 1]]);
i += 2;
continue;
}
if (c === "+") {
tokens.push(["lit", ""]);
i += 1;
continue;
}
if (c === "_") {
tokens.push(["lit", " "]);
i += 1;
continue;
}
matched = null;
for (code of _DASH_FMT_CODES) {
if ((matched === null) && picture.startsWith(code, i)) {
matched = code;
}
}
if (matched !== null) {
tokens.push(["code", matched]);
i += matched.length;
} else {
tokens.push(["lit", c]);
i += 1;
}
}
return tokens;
}
function dash_r_picture_width(picture) {
let width, token;
width = 0;
for (token of dash_r_tokenize_picture(picture)) {
if (token[0] === "code") {
width += _DASH_FMT_WIDTHS[token[1]];
} else {
if (token[1].length > 0) {
width += 1;
}
}
}
return width;
}
function dash_r_pad(n, width) {
let text;
text = String(n);
while (text.length < width) {
text = "0" + text;
}
return text;
}
function dash_r_render_code(code, ctx) {
let y, mo, w, h, twelve, pm, doy;
y = ctx["year"];
mo = ctx["month"];
if (code === "CC") {
return dash_r_pad(dash_r_pmod(dash_r_fdiv(y, 100), 100), 2);
}
if (code === "cc") {
return String(dash_r_fdiv(y, 100));
}
if (code === "YY") {
return dash_r_pad(dash_r_pmod(y, 100), 2);
}
if (code === "yy") {
return String(dash_r_pmod(y, 100));
}
if (code === "NN") {
return dash_r_pad(mo, 2);
}
if (code === "nn") {
return String(mo);
}
if (code === "DD") {
return dash_r_pad(ctx["day"], 2);
}
if (code === "dd") {
return String(ctx["day"]);
}
if (code === "Month") {
return _DASH_FMT_MONTHS[mo][0];
}
if (code === "month") {
return _DASH_FMT_MONTHS[mo][0].toLowerCase();
}
if (code === "Mon") {
return _DASH_FMT_MONTHS[mo][1];
}
if (code === "mon") {
return _DASH_FMT_MONTHS[mo][1].toLowerCase();
}
if ((code === "Dayname") || (code === "DAYNAME")) {
return _DASH_FMT_DAYS[ctx["weekday"]][0];
}
if (code === "Day") {
return _DASH_FMT_DAYS[ctx["weekday"]][1];
}
if (code === "day") {
return _DASH_FMT_DAYS[ctx["weekday"]][1].toLowerCase();
}
if (code === "Da") {
return _DASH_FMT_DAYS[ctx["weekday"]][2];
}
if (code === "da") {
return _DASH_FMT_DAYS[ctx["weekday"]][2].toLowerCase();
}
if ((code === "WW") || (code === "ww")) {
w = 0;
if (ctx["week"] !== null) {
w = ctx["week"];
}
if (code === "WW") {
return dash_r_pad(w, 2);
}
return String(w);
}
if ((code === "HH") || (code === "hh") || (code === "Hh") || (code === "hH")) {
h = ctx["hour"];
twelve = dash_r_pmod(h, 12);
if (twelve === 0) {
twelve = 12;
}
if (code === "HH") {
return dash_r_pad(h, 2);
}
if (code === "hH") {
return String(h);
}
if (code === "hh") {
return dash_r_pad(twelve, 2);
}
return String(twelve);
}
if (code === "MM") {
return dash_r_pad(ctx["minute"], 2);
}
if (code === "mm") {
return String(ctx["minute"]);
}
if (code === "SS") {
return dash_r_pad(ctx["second"], 2);
}
if (code === "ss") {
return String(ctx["second"]);
}
if (code === ".s") {
return "." + String(dash_r_fdiv(ctx["ms"], 100));
}
if (code === ".ss") {
return "." + dash_r_pad(dash_r_fdiv(ctx["ms"], 10), 2);
}
if (code === ".sss") {
return "." + dash_r_pad(ctx["ms"], 3);
}
if ((code === "am") || (code === "AM") || (code === "a.m.") || (code === "A.M.")) {
pm = ctx["hour"] >= 12;
if (code === "am") {
return (pm === true) ? "pm" : "am";
}
if (code === "AM") {
return (pm === true) ? "PM" : "AM";
}
if (code === "a.m.") {
return (pm === true) ? "p.m." : "a.m.";
}
return (pm === true) ? "P.M." : "A.M.";
}
if ((code === "JJJ") || (code === "jjj")) {
doy = 1;
if (ctx["doy"] !== null) {
if (ctx["doy"] !== 0) {
doy = ctx["doy"];
}
}
if (code === "JJJ") {
return dash_r_pad(doy, 3);
}
return String(doy);
}
if (code === "h") {
return String(ctx["half"]);
}
if (code === "q") {
return String(ctx["quarter"]);
}
return code;
}
function dash_r_date_text(picture, ctx, left) {
let text, width, token, pad;
text = "";
width = 0;
for (token of dash_r_tokenize_picture(picture)) {
if (token[0] === "code") {
text += dash_r_render_code(token[1], ctx);
width += _DASH_FMT_WIDTHS[token[1]];
} else {
text += token[1];
if (token[1].length > 0) {
width += 1;
}
}
}
pad = " ".repeat(width - text.length > 0 ? width - text.length : 0);
if (left === true) {
return text + pad;
}
return pad + text;
}
function dash_fmt_sci_text(a, exp, decimals, halfEven) {
    // _dash_sci_text
    var mant = dash_fmt_shift_decimal(dash_fmt_exact_decimal(a), exp);
    var r = dash_fmt_round_digits(mant, decimals, !!halfEven);
    if (r.int.length > 1) {
        exp += r.int.length - 1;
        r = {int: r.int.slice(0, 1), frac: r.int.slice(1) + r.frac};
    }
    var mantText = dash_fmt_decimal_text(r, decimals);
    if (decimals === 0 && mantText.indexOf(".") === -1) {
        mantText += ".";
    }
    var expDigits = Math.abs(exp) >= 100 ? 3 : 2;
    var expText = String(Math.abs(exp));
    while (expText.length < expDigits) {
        expText = "0" + expText;
    }
    return mantText + "e" + (exp >= 0 ? "+" : "-") + expText;
}

function dash_fmt_f_sci_fallback(a, width, dec) {
    // _dash_f_sci_fallback
    var exp = Math.floor(Math.log10(a));
    var expDigits = Math.abs(exp) >= 100 ? 3 : 2;
    var decimals = dash_r_sci_decimals(width, expDigits, dec, false);
    return dash_fmt_sci_text(a, exp, decimals, false);
}

function dash_fmt_f_text(a, dec, width, group, signlen) {
    // _dash_f_text
    signlen = signlen || 0;
    var ed = dash_fmt_exact_decimal(a);
    var r = dash_fmt_round_digits(ed, dec, true);
    var plain = dash_fmt_decimal_text(r, dec);
    if (group) {
        var parts = plain.split(".");
        var grouped = dash_r_group_thousands(parts[0])
            + (parts.length > 1 ? "." + parts[1] : "");
        if (grouped.length + signlen <= width) {
            return grouped;
        }
    }
    if (plain.length + signlen <= Math.max(width, 8)) {
        return plain;
    }
    return dash_fmt_f_sci_fallback(a, width, dec);
}

function dash_fmt_g_text_explicit(a, dec, width, group, signlen) {
    // _dash_g_text_explicit (WP-30 P1.5.7)
    if (a === 0) {
        return "0";
    }
    var ed = dash_fmt_exact_decimal(a);
    var exp;
    if (ed.int !== "0") {
        exp = ed.int.length - 1;
    } else {
        var nz = 0;
        while (nz < ed.frac.length && ed.frac.charAt(nz) === "0") {
            nz++;
        }
        exp = -(nz + 1);
    }
    var expDigits = Math.abs(exp) >= 100 ? 3 : 2;
    var p = Math.max(dec, 2);
    var pu = Math.max(width, 4) - 2;
    var sciDec = dash_r_sci_decimals(width, expDigits, dec, true);
    var text, r;
    if (a >= 1) {
        var nInt = exp + 1;
        if (nInt > pu) {
            return dash_fmt_sci_text(a, exp, sciDec, false);
        }
        var top = Math.max(p, nInt);
        var decimals = Math.min(top - nInt, pu - nInt);
        r = dash_fmt_round_digits(ed, decimals, false);
        var nInt2 = r.int === "0" ? 0 : r.int.length;
        if (nInt2 > nInt && (nInt2 > top || nInt2 > pu)) {
            var ed2 = Math.abs(nInt2 - 1) >= 100 ? 3 : 2;
            return dash_fmt_sci_text(a, exp, ed2 === 2 ? 1 : 0, false);
        }
        text = dash_fmt_decimal_text(r, decimals);
        if (text.indexOf(".") !== -1) {
            text = text.replace(/0+$/, "").replace(/[.]$/, "");
        }
        if (group && nInt2 < pu) {
            var parts = text.split(".");
            var grouped = dash_r_group_thousands(parts[0])
                + (parts.length > 1 ? "." + parts[1] : "");
            if (grouped.length + signlen <= width) {
                text = grouped;
            }
        }
        return text;
    }
    var lz = -exp - 1;
    var fs = Math.min(p, pu - lz);
    if (exp < -5 || fs < 1 + sciDec) {
        return dash_fmt_sci_text(a, exp, sciDec, false);
    }
    r = dash_fmt_round_digits(ed, lz + fs, false);
    text = dash_fmt_decimal_text(r, lz + fs);
    if (text.indexOf(".") !== -1) {
        text = text.replace(/0+$/, "").replace(/[.]$/, "");
    }
    if (text.slice(0, 2) === "0.") {
        text = text.slice(1);
    }
    return text || "0";
}

function dash_fmt_g_text(a, dec, width, group, signlen) {
    // _dash_g_text
    signlen = signlen || 0;
    if (dec > 0) {
        return dash_fmt_g_text_explicit(a, dec, width, group, signlen);
    }
    var exp = a === 0 ? 0 : Math.floor(Math.log10(a));
    var intDigits = a === 0 ? 1 : Math.max(exp + 1, 0);
    var pUpper = width - 2;

    var useSci = intDigits > pUpper;
    if (!useSci && intDigits === 0) {
        if (dec === 0) {
            var leadingZeros = -exp - 1;
            var sigFixed = Math.max(pUpper - leadingZeros, 0);
            var sciSig = 1 + dash_r_sci_decimals(
                width, Math.abs(exp) >= 100 ? 3 : 2, 0, false);
            useSci = sigFixed < sciSig;
        } else {
            useSci = exp < -4;
        }
    }
    var text, decimals;
    if (!useSci) {
        if (intDigits >= 1) {
            var sig = dec === 0 ? pUpper : Math.max(dec, intDigits);
            if (sig > pUpper) {
                useSci = true;
            } else {
                decimals = sig - intDigits;
                if (dec === 0 && decimals === 0) {
                    var sciSig2 = 1 + dash_r_sci_decimals(
                        width, Math.abs(exp) >= 100 ? 3 : 2, 0, false);
                    useSci = intDigits < sciSig2;
                }
            }
        } else {
            decimals = dec === 0 ? pUpper : dec + (-exp - 1);
        }
        if (!useSci) {
            var ed0 = a === 0 ? {int: "0", frac: ""}
                               : dash_fmt_exact_decimal(a);
            var r = dash_fmt_round_digits(ed0, decimals, false);
            var newDigits = r.int === "0" ? 0 : r.int.length;
            if (newDigits > intDigits && intDigits >= 1) {
                intDigits = newDigits;
                sig = dec === 0 ? pUpper : Math.max(dec, intDigits);
                decimals = Math.max(sig - intDigits, 0);
                r = dash_fmt_round_digits(ed0, decimals, false);
            }
            text = dash_fmt_decimal_text(r, decimals);
            if (group && intDigits >= 1) {
                var nCommas = Math.floor((intDigits - 1) / 3);
                var decimalsC, groupingOk;
                if (dec === 0) {
                    decimalsC = decimals - nCommas;
                    groupingOk = decimalsC >= 0;
                } else {
                    decimalsC = decimals;
                    groupingOk = true;
                }
                if (groupingOk) {
                    var r2 = dash_fmt_round_digits(ed0, decimalsC, false);
                    var text2 = dash_fmt_decimal_text(r2, decimalsC);
                    var parts2 = text2.split(".");
                    var grouped2 = dash_r_group_thousands(parts2[0])
                        + (parts2.length > 1 ? "." + parts2[1] : "");
                    if (grouped2.length + signlen <= width) {
                        text = grouped2;
                    }
                }
            }
            if (text.indexOf(".") !== -1) {
                text = text.replace(/0+$/, "").replace(/\\.$/, "");
            }
            if (intDigits === 0 && text.slice(0, 2) === "0.") {
                text = text.slice(1);
            }
        }
    }
    if (useSci) {
        var expDigits = Math.abs(exp) >= 100 ? 3 : 2;
        decimals = dash_r_sci_decimals(width, expDigits, dec, true);
        text = dash_fmt_sci_text(a, exp, decimals, false);
    }
    return text;
}

function dash_fmt_number(parsed, value) {
    // _dash_fmt_number
    var width = parsed.width, dec = parsed.dec, kind = parsed.kind,
        comma = parsed.comma_dec, group = parsed.group, zero = parsed.zero,
        left = parsed.left;
    var sign = value < 0 ? "-" : "";
    var a = Math.abs(value);
    var signlen = sign.length;
    var text;
    if (kind === "e") {
        var exp = a ? Math.floor(Math.log10(a)) : 0;
        var expDigits = Math.abs(exp) >= 100 ? 3 : 2;
        var decimals = dash_r_sci_decimals(width, expDigits, dec, false);
        text = dash_fmt_sci_text(a, exp, decimals, false);
    } else if (kind === "f") {
        text = dash_fmt_f_text(a, dec, width, group, signlen);
    } else {
        text = dash_fmt_g_text(a, dec, width, group, signlen);
    }
    if (comma) {
        text = dash_r_swap_decimal_comma(text);
    }
    var body = sign + text;
    var padWidth = text.indexOf("e") !== -1 ? Math.max(width, 8) : width;
    if (kind === "g" && dec > 0 && text.indexOf("e") === -1) {
        padWidth = Math.max(width, 4);
    }
    if (left) {
        padWidth = (kind === "g" && dec > 0) ? Math.max(width, 4) : width;
    }
    if (zero && kind === "f" && text.indexOf("e") === -1 && body.length < width) {
        body = sign + "0".repeat(width - body.length) + text;
        return left ? body : body.padStart(width, " ");
    }
    return left ? body.padEnd(padWidth, " ") : body.padStart(padWidth, " ");
}

function dash_float32_text(value) {
    // _dash_float32_text
    var v = Math.fround(value);
    if (v === 0) {
        return (1 / v) < 0 ? "-0" : "0";
    }
    var text = "";
    for (var prec = 1; prec <= 17; prec++) {
        var candidate = Number(v.toPrecision(prec));
        if (Math.fround(candidate) === v) {
            text = v.toPrecision(prec);
            break;
        }
    }
    if (!text) {
        text = String(v);
    }
    var num = Number(text);
    var exp = num === 0 ? 0 : Math.floor(Math.log10(Math.abs(num)));
    if (exp < -6 || exp >= 21) {
        // JS's own exponential form, trimmed of trailing mantissa zeros.
        var es = num.toExponential();
        var m = es.split("e");
        var mant = m[0];
        if (mant.indexOf(".") !== -1) {
            mant = mant.replace(/0+$/, "").replace(/\\.$/, "");
        }
        var e2 = parseInt(m[1], 10);
        text = mant + "e" + (e2 >= 0 ? "+" : "") + e2;
    } else if (text.indexOf(".") !== -1 && text.indexOf("e") === -1) {
        text = text.replace(/0+$/, "").replace(/\\.$/, "");
    }
    return text;
}

// ---- The date writer -------------------------------------------------------

var _DASH_FMT_MONTHS = [null,
    ["January", "Jan"], ["February", "Feb"], ["March", "Mar"],
    ["April", "Apr"], ["May", "May"], ["June", "Jun"],
    ["July", "Jul"], ["August", "Aug"], ["September", "Sep"],
    ["October", "Oct"], ["November", "Nov"], ["December", "Dec"]];

var _DASH_FMT_DAYS = [
    ["Monday", "Mon", "Mo"], ["Tuesday", "Tue", "Tu"],
    ["Wednesday", "Wed", "We"], ["Thursday", "Thu", "Th"],
    ["Friday", "Fri", "Fr"], ["Saturday", "Sat", "Sa"],
    ["Sunday", "Sun", "Su"]];

var _DASH_FMT_CODES = [
    "DAYNAME", "Dayname", "Month", "month", "a.m.", "A.M.", ".sss",
    "JJJ", "jjj", "Mon", "mon", "Day", "day", ".ss",
    "CC", "cc", "YY", "yy", "NN", "nn", "DD", "dd", "Da", "da",
    "WW", "ww", "HH", "Hh", "hH", "hh", "MM", "mm", "SS", "ss",
    "am", "AM", ".s",
    "h", "q"];

var _DASH_FMT_WIDTHS = {
    "DAYNAME": 9, "Dayname": 9, "Month": 9, "month": 9,
    "a.m.": 4, "A.M.": 4, ".sss": 4,
    "JJJ": 3, "jjj": 3, "Mon": 3, "mon": 3, "Day": 4, "day": 4, ".ss": 3,
    "CC": 2, "cc": 2, "YY": 2, "yy": 2, "NN": 2, "nn": 2, "DD": 2, "dd": 2,
    "Da": 2, "da": 2, "WW": 2, "ww": 2, "HH": 2, "Hh": 2, "hH": 2, "hh": 2,
    "MM": 2, "mm": 2, "SS": 2, "ss": 2, "am": 2, "AM": 2, ".s": 2,
    "h": 1, "q": 1};

var _DASH_FMT_RANGE = {
    d: [-679350, 2936549], w: [-96720, 418079], m: [-22320, 96479],
    q: [-7440, 32159], h: [-3720, 16079], y: [100, 9999]};
var _DASH_FMT_FALLBACK_WIDTH = {d: 9, c: 18, C: 18, w: 7, m: 7, q: 6, h: 6, y: 4};
var _DASH_FMT_DEFAULT_PICTURE = {
    d: "DDmonCCYY", c: "DDmonCCYY_HH:MM:SS", C: "DDmonCCYY_HH:MM:SS",
    w: "CCYY!www", m: "CCYY!mnn", q: "CCYY!qq", h: "CCYY!hh", y: "CCYY"};

const _DASH_R_MS_RANGE = [-58695840000000, 253717919999999];
const _DASH_R_CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
// [year, month, day, weekday (0 Sunday), day of the year] of a day (days
// since 1970-01-01): its date by the civil calendar (dash_r_civil_from_days,
// _DASH_CIVIL_JS below), for the date writer's calendar (dash_r_calendar).
function dash_r_ymd(days) {
let c, day, month, year, leap, yday;
c = dash_r_civil_from_days(days);
year = c[0];
month = c[1];
day = c[2];
leap = 0;
if ((dash_r_pmod(year, 4) === 0) && ((dash_r_pmod(year, 100) !== 0) || (dash_r_pmod(year, 400) === 0))) {
leap = 1;
}
yday = _DASH_R_CUM[month - 1] + day;
if (month > 2) {
yday += leap;
}
return [year, month, day, dash_r_pmod(days + 3, 7), yday];
}
// The weekday (0 Sunday) of the first of month (1-12) of year: its day
// by the civil calendar (dash_r_days_from_civil), as dash_r_ymd's.
function dash_r_first_weekday(year, month) {
return dash_r_pmod(dash_r_days_from_civil(year, month, 1) + 3, 7);
}
function dash_r_calendar(v, tkind) {
let ms, unix, days, p, rest, n, year, month, quarter, half;
if (!Number.isFinite(v)) {
return null;
}
if ((tkind === "c") || (tkind === "C")) {
if (!((v >= _DASH_R_MS_RANGE[0]) && (v <= _DASH_R_MS_RANGE[1]))) {
return null;
}
ms = Math.floor(v);
unix = ms - 315619200000;
days = dash_r_fdiv(unix, 86400000);
p = dash_r_ymd(days);
rest = unix - days * 86400000;
return {"year": p[0], "month": p[1], "day": p[2], "hour": dash_r_fdiv(rest, 3600000), "minute": dash_r_fdiv(dash_r_pmod(rest, 3600000), 60000), "second": dash_r_fdiv(dash_r_pmod(rest, 60000), 1000), "ms": dash_r_pmod(ms, 1000), "weekday": p[3], "doy": p[4], "quarter": dash_r_fdiv(p[1] - 1, 3) + 1, "half": dash_r_fdiv(p[1] - 1, 6) + 1, "week": null};
}
if (tkind === "d") {
if (!((v >= _DASH_FMT_RANGE["d"][0]) && (v <= _DASH_FMT_RANGE["d"][1]))) {
return null;
}
n = Math.floor(v);
p = dash_r_ymd(n - 3653);
return {"year": p[0], "month": p[1], "day": p[2], "hour": 0, "minute": 0, "second": 0, "ms": 0, "weekday": p[3], "doy": p[4], "quarter": dash_r_fdiv(p[1] - 1, 3) + 1, "half": dash_r_fdiv(p[1] - 1, 6) + 1, "week": dash_r_pmod(dash_r_fdiv(n, 7), 52) + 1};
}
if (tkind === "w") {
if (!((v >= _DASH_FMT_RANGE["w"][0]) && (v <= _DASH_FMT_RANGE["w"][1]))) {
return null;
}
n = Math.floor(v);
p = dash_r_ymd(n * 7 - 3653);
return {"year": 1960 + dash_r_fdiv(n, 52), "month": p[1], "day": p[2], "hour": 0, "minute": 0, "second": 0, "ms": 0, "weekday": p[3], "doy": p[4], "quarter": dash_r_fdiv(p[1] - 1, 3) + 1, "half": dash_r_fdiv(p[1] - 1, 6) + 1, "week": dash_r_pmod(n, 52) + 1};
}
if (tkind === "m") {
if (!((v >= _DASH_FMT_RANGE["m"][0]) && (v <= _DASH_FMT_RANGE["m"][1]))) {
return null;
}
n = Math.floor(v);
year = 1960 + dash_r_fdiv(n, 12);
month = dash_r_pmod(n, 12) + 1;
return {"year": year, "month": month, "day": 1, "hour": 0, "minute": 0, "second": 0, "ms": 0, "weekday": dash_r_first_weekday(year, month), "doy": null, "quarter": dash_r_fdiv(month - 1, 3) + 1, "half": dash_r_fdiv(month - 1, 6) + 1, "week": null};
}
if (tkind === "q") {
if (!((v >= _DASH_FMT_RANGE["q"][0]) && (v <= _DASH_FMT_RANGE["q"][1]))) {
return null;
}
n = Math.floor(v);
year = 1960 + dash_r_fdiv(n, 4);
quarter = dash_r_pmod(n, 4) + 1;
month = (quarter - 1) * 3 + 1;
return {"year": year, "month": month, "day": 1, "hour": 0, "minute": 0, "second": 0, "ms": 0, "weekday": dash_r_first_weekday(year, month), "doy": null, "quarter": quarter, "half": dash_r_fdiv(month - 1, 6) + 1, "week": null};
}
if (tkind === "h") {
if (!((v >= _DASH_FMT_RANGE["h"][0]) && (v <= _DASH_FMT_RANGE["h"][1]))) {
return null;
}
n = Math.floor(v);
year = 1960 + dash_r_fdiv(n, 2);
half = dash_r_pmod(n, 2) + 1;
month = (half - 1) * 6 + 1;
return {"year": year, "month": month, "day": 1, "hour": 0, "minute": 0, "second": 0, "ms": 0, "weekday": dash_r_first_weekday(year, month), "doy": null, "quarter": dash_r_fdiv(month - 1, 3) + 1, "half": half, "week": null};
}
if (tkind === "y") {
if (!((v >= _DASH_FMT_RANGE["y"][0]) && (v <= _DASH_FMT_RANGE["y"][1]))) {
return null;
}
year = Math.floor(v);
return {"year": year, "month": 1, "day": 1, "hour": 0, "minute": 0, "second": 0, "ms": 0, "weekday": dash_r_first_weekday(year, 1), "doy": 1, "quarter": 1, "half": 1, "week": null};
}
return null;
}
function dash_fmt_calendar(value, tkind) {
    // _dash_fmt_calendar
    return dash_r_calendar(Number(value), tkind);
}

""" + _DASH_CIVIL_JS + """
function dash_fmt_picture_width(parsed) {
    // _dash_fmt_picture_width
    var tkind = parsed.tkind;
    var picture = parsed.picture || _DASH_FMT_DEFAULT_PICTURE[tkind] || "";
    return dash_r_picture_width(picture);
}

function dash_fmt_date(parsed, value) {
    // _dash_fmt_date
    var tkind = parsed.tkind;
    var ctx = dash_fmt_calendar(value, tkind);
    var picture = parsed.picture || _DASH_FMT_DEFAULT_PICTURE[tkind];
    if (ctx === null) {
        var v = Number(value);
        if (!isFinite(v)) { return "."; }
        var w = _DASH_FMT_FALLBACK_WIDTH[tkind];
        // Past Stata's largest double (2**1023) a value is missing: .z_
        // above, . below, padded to the picture's width (measured, S12).
        if (Math.abs(v) >= Math.pow(2, 1023)) {
            var mtext = v > 0 ? ".z_" : ".";
            var mw = dash_fmt_picture_width(parsed);
            return parsed.left ? mtext.padEnd(mw, " ") : mtext.padStart(mw, " ");
        }
        // A clock writes %12.0g's digits in its 18 columns (measured).
        var gw = (tkind === "c" || tkind === "C") ? 12 : w;
        var sign = v < 0 ? "-" : "";
        var text = dash_fmt_g_text(Math.abs(v), 0, gw, false, sign.length);
        var body = sign + text;
        return body.length >= w ? body : body.padStart(w, " ");
    }
    return dash_r_date_text(picture, ctx, !!parsed.left);
}

function dash_stata_value_of(columnValue, dateKind) {
    // _dash_stata_value_of
    var ms = Number(columnValue);
    if (!isFinite(ms)) { return null; }
    var STATA_EPOCH_UNIX_MS = -315619200000;
    if (dateKind === "tc" || dateKind === "tC") {
        var v = ms - STATA_EPOCH_UNIX_MS;
        return (v >= -58695840000000 && v <= 253717919999999) ? v : null;
    }
    if (dateKind === "td") {
        // a day's time of day is still that day: 31dec9999 at noon,
        // 2936549.5, is a date, as dash_date_units reads it
        var v2 = (ms - STATA_EPOCH_UNIX_MS) / 86400000.0;
        var r = _DASH_FMT_RANGE.d;
        var d2 = Math.floor(v2);
        return (d2 >= r[0] && d2 <= r[1]) ? v2 : null;
    }
    var unitMap = {tw: "w", tm: "m", tq: "q", th: "h", ty: "y"};
    var unit = unitMap[dateKind];
    if (!unit) { return null; }
    var u = dash_ms_to_ts_unit(ms, unit);
    if (u === null || u === undefined || !isFinite(u)) { return null; }
    var vfloor = Math.floor(u);
    var range = _DASH_FMT_RANGE[unit];
    return (vfloor >= range[0] && vfloor <= range[1]) ? vfloor : null;
}

function dash_bcal_td(v, table) {
    // _dash_bcal_td (WP-31 G7)
    if (!table || !Array.isArray(table.td) || !isFinite(v)) { return null; }
    var i = Math.floor(v) - Number(table.min);
    if (!(i >= 0 && i < table.td.length)) { return null; }
    var t = table.td[i];
    return (t === null || t === undefined) ? null : Number(t);
}

function dash_fmt(value, fmt, storage, strip, dp, bcal) {
    // _dash_fmt
    var v = Number(value);
    if (isNaN(v) && value !== null && value !== undefined
        && typeof value !== "number") {
        v = NaN;
    }
    if (storage === "float" && isFinite(v)) {
        v = Math.fround(v);
        if (!isFinite(v)) { v = NaN; }
    }
    var parsed = dash_fmt_parse(fmt);
    if (parsed && parsed.tkind === "b") {
        var td = dash_bcal_td(v, bcal);
        if (td === null) { return dash_fmt(v, "%9.0g", null, strip, dp); }
        return dash_fmt(td, "%td" + parsed.picture, null, strip, dp);
    }
    var dump = dash_fmt_dump(fmt, v, dp);
    if (dump !== null) { return strip ? dump.trim() : dump; }
    var kind = parsed ? parsed.kind : null;
    if (kind === null || kind === "x" || kind === "H") {
        parsed = {kind: "g", width: 9, dec: 0, left: false, zero: false,
                  group: false, comma_dec: false};
        kind = "g";
    }
    // set dp comma (WP-31 G2): a numeric format's decimal mark is a comma.
    if (dp === "comma" && (kind === "f" || kind === "g" || kind === "e")) {
        parsed = Object.assign({}, parsed, {comma_dec: true});
    }
    var result;
    if (!isFinite(v)) {
        var width = kind === "t" ? dash_fmt_picture_width(parsed) : parsed.width;
        var text = ".";
        result = parsed.left ? text.padEnd(width, " ") : text.padStart(width, " ");
    } else if (kind === "t") {
        result = dash_fmt_date(parsed, v);
    } else {
        result = dash_fmt_number(parsed, v);
    }
    return strip ? result.trim() : result;
}

// WP-44 AX-15: _dash_fmt_dump_writes and _dash_fmt_dump.
var _DASH_FMT_DUMP_RE = /^%(-)?(\\d{1,4})([xHLs])$/;

function dash_fmt_dump_writes(fmt) {
    // _dash_fmt_dump_writes
    var m = typeof fmt === "string" ? _DASH_FMT_DUMP_RE.exec(fmt.trim()) : null;
    if (!m) { return false; }
    var w = parseInt(m[2], 10), ch = m[3];
    return (ch === "x" && w === 21) || ((ch === "H" || ch === "L")
        && (w === 16 || w === 8)) || (ch === "s" && w >= 1 && w <= 2045);
}

function dash_fmt_dump(fmt, v, dp) {
    // _dash_fmt_dump
    if (!dash_fmt_dump_writes(fmt)) { return null; }
    var m = _DASH_FMT_DUMP_RE.exec(fmt.trim());
    var left = !!m[1], w = parseInt(m[2], 10), ch = m[3];
    if (ch === "s") { return dash_fmt(v, "%10.0g", null, true, dp); }
    if (left) { return dash_fmt(v, "%-" + w + "." + (w - 7) + "e", null, false, dp); }
    if (!isFinite(v)) { v = Math.pow(2, 1023); }
    var dv = new DataView(new ArrayBuffer(8));
    var hex = function (n, k) { return n.toString(16).padStart(k, "0"); };
    if (ch === "x") {
        dv.setFloat64(0, v, false);
        var hi = dv.getUint32(0, false), lo = dv.getUint32(4, false);
        var exp = (hi >>> 20) & 0x7ff;
        var e = exp === 0 ? -0x3ff : exp - 1023;
        return (hi >>> 31 ? "-" : "+") + (exp === 0 ? "0" : "1") + "."
            + hex(hi & 0xfffff, 5) + hex(lo, 8) + "X"
            + (e < 0 ? "-" : "+") + hex(Math.abs(e), 3);
    }
    var n = w === 16 ? 8 : 4, out = "";
    if (n === 8) { dv.setFloat64(0, v, ch === "L"); }
    else { dv.setFloat32(0, v, ch === "L"); }
    for (var i = 0; i < n; i++) { out += hex(dv.getUint8(i), 2); }
    return out;
}

function dash_fmt_text(value, fmt, storage, dp, bcal) {
    // _dash_fmt_text
    return dash_fmt(value, fmt, storage, true, dp, bcal);
}

function dash_html_escape(s) {
    // dash_html_escape: html.escape(s, quote=True)'s five characters.
    if (s === null || s === undefined) { return ""; }
    if (typeof s !== "string") { s = String(s); }
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;")
        .replace(/>/g, "&gt;").replace(/"/g, "&quot;")
        .replace(/'/g, "&#x27;");
}

function dash_stata_number_of(ms, kind) {
    // _dash_stata_number_of: the Stata number of kind at a position, for
    // every position a browser can draw; null past it.  A period kind's is
    // the period of its day (dash_period_of_day, _DASH_CIVIL_JS).
    var x = Number(ms);
    if (!isFinite(x) || Math.abs(x) > 8640000000000000) { return null; }
    var E = -315619200000;
    if (kind === "td") { return (x - E) / 86400000.0; }
    if (kind === "tc" || kind === "tC") { return x - E; }
    return dash_period_of_day(Math.floor(x / 86400000.0), kind);
}
"""


def _dash_stata_date_texts(values, fmt):
    """``[_dash_stata_date_text(v, fmt) for v in values]``: the engine is
    called once for the column's numbers, and once more for its dates'
    Stata values."""
    fmt = str(fmt or "")
    if fmt and not fmt.startswith("%"):
        fmt = "%" + fmt
    kind = _stata_date_kind(fmt) or "td"
    out, nums, at, ms = [], [], [], []
    for i, value in enumerate(values):
        if value is None:
            out.append(".")
        elif isinstance(value, bool):
            out.append(str(value))
        elif GlyphMapper._mlabel_missing(value):
            out.append(".")
        elif isinstance(value, (int, float, np.integer, np.floating)):
            out.append(None)
            nums.append((i, float(value)))
        else:
            v = _dash_json_value(value)
            if isinstance(v, float):
                out.append(None)
                at.append(i)
                ms.append(v)
            else:
                out.append(str(value))
    if ms:
        nums += list(zip(at, _dash_stata_values_of(ms, kind)))
    if nums:
        for (i, _), t in zip(nums, _dash_fmt_texts([v for _, v in nums],
                                                   fmt)):  # no dp: a %t picture
            out[i] = t
    return out

# ===========================================================================
# One implementation, two callers
#
# Everything below runs in BOTH render modes: the saved renderer calls it
# directly and the generated server app copies it in by name (see
# ServerAppBuilder._glyph_layer_lines).  Each helper closes a place where
# test/test_mode_parity.py measured the two renderers drawing the same
# spec two ways.
# ===========================================================================

# ===========================================================================
# The Stata display-format writer (WP-28 S04, E1/E3/G6 foundation).
#
# One writer, in Python, with a byte-identical JavaScript twin
# (_DASH_FMT_JS, further below).  Both reproduce Stata's `display %fmt
# (value)' text -- decimal places, comma grouping, the width-driven
# fixed/scientific choice, and every %t picture -- against
# test/fixtures/format_truth.json, which holds what a real `display'
# actually printed for about 1,500 numeric rows and 220 date rows.  The
# rule below is the plan's hypothesis, corrected wherever a measured row
# disagreed with it (each such correction is called out where it applies).
# %x, %H and %L (hexadecimal and IEEE dumps) are refused: a variable
# carrying one is drawn in %9.0g with one note (BR-04.5).
# ===========================================================================

_DASH_FMT_NUM_RE = re.compile(
    r"^%(-)?(0)?(\d{1,4})([.,])(\d{1,4})(f|g|e)(c)?$")
_DASH_FMT_DATE_RE = re.compile(r"^%(-)?t([cCdhmqwy])(.*)$")
_DASH_FMT_X_RE = re.compile(r"^%-?\d*x$")
#: %tb<cal>[:picture], a business-calendar format (WP-31 G7): written as
#: the calendar's %td date with the picture (help datetime business).
_DASH_FMT_TB_RE = re.compile(r"^%tb([A-Za-z_][A-Za-z0-9_]{0,31})(?::(.*))?$")
_DASH_FMT_H_RE = re.compile(r"^%-?\d*[HL]$")


def _dash_fmt_parse(fmt):
    """Split a Stata display format into its pieces, or ``None``: the page's
    ``dash_fmt_parse`` (one definition, ARCH-4 option B), its width and
    decimals as Python's ints.

    Returns a dict with keys ``kind`` (``"f"|"g"|"e"|"t"|"x"|"H"``),
    ``width``, ``dec``, ``left``, ``zero``, ``group``, ``comma_dec``,
    ``tkind``, ``picture`` (and ``bcal`` for ``%tb``); or ``None`` when
    *fmt* is not a format dash recognises at all (still written, in %9.0g,
    by the caller)."""
    if not fmt or not isinstance(fmt, str):
        return None
    parsed = _dash_js_memo("dash_fmt_parse", fmt)
    if parsed:
        for k in ("width", "dec"):
            if parsed.get(k) is not None:
                parsed[k] = int(parsed[k])
    return parsed


def _dash_fmt_kind(fmt):
    """``"f"|"g"|"e"|"t"|"x"|"H"``, or ``None`` for a format dash does not
    recognise at all: the page's ``dash_fmt_kind``."""
    if not fmt or not isinstance(fmt, str):
        return None
    return _dash_js_memo("dash_fmt_kind", fmt)


def _dash_fmt_refusal(fmt):
    """Why the dashboard cannot write *fmt*, or ``None`` when it can (kinds
    f, g, e, t): the page's ``dash_fmt_refusal``.  The text names the
    format so a caller can echo it (dash.ado's TR-04.7, and BR-04.5's
    one-per-variable note); anything not a text is named as Python writes
    it."""
    return _dash_js_memo("dash_fmt_refusal",
                         fmt if isinstance(fmt, str) else str(fmt))


#: A double's magnitude needs at most about 309 integer digits plus up to
#: 2044 decimals (WP-20's bound); the default Decimal context (28 digits)
#: raises InvalidOperation quantizing that, so each rounding builds a
#: Context(prec=2400) of its own (built in place, not a module constant:
#: the served app copies constants by repr, which a Context has not got).


# ---- The date writer -------------------------------------------------------

#: Full and three-letter month names, 1-indexed (index 0 unused).
_DASH_FMT_MONTHS = (
    None,
    ("January", "Jan"), ("February", "Feb"), ("March", "Mar"),
    ("April", "Apr"), ("May", "May"), ("June", "Jun"),
    ("July", "Jul"), ("August", "Aug"), ("September", "Sep"),
    ("October", "Oct"), ("November", "Nov"), ("December", "Dec"),
)

#: Full, three-letter and two-letter weekday names, Monday-first (Python's
#: ``date.weekday()`` order).
_DASH_FMT_DAYS = (
    ("Monday", "Mon", "Mo"), ("Tuesday", "Tue", "Tu"),
    ("Wednesday", "Wed", "We"), ("Thursday", "Thu", "Th"),
    ("Friday", "Fri", "Fr"), ("Saturday", "Sat", "Sa"),
    ("Sunday", "Sun", "Su"),
)

#: Every code token dash's date picture parser recognises, LONGEST first
#: so e.g. "Dayname" is not read as "Day" + "name".  Paired with its
#: reserved column width in _DASH_FMT_WIDTHS.  "Day"/"day" (the 3-letter
#: weekday abbreviation) reserve 4 columns, one more than their own text
#: -- measured (format_truth.json, %tdDayname_Day_Da_day_da): every row of
#: that picture carries two spare columns no code individually accounts
#: for at 3; the fixture, not the grammar, sets the reserved width.
_DASH_FMT_CODES = (
    "DAYNAME", "Dayname", "Month", "month", "a.m.", "A.M.", ".sss",
    "JJJ", "jjj", "Mon", "mon", "Day", "day", ".ss",
    "CC", "cc", "YY", "yy", "NN", "nn", "DD", "dd", "Da", "da",
    "WW", "ww", "HH", "Hh", "hH", "hh", "MM", "mm", "SS", "ss",
    "am", "AM", ".s",
    "h", "q",
)

_DASH_FMT_WIDTHS = {
    "DAYNAME": 9, "Dayname": 9, "Month": 9, "month": 9,
    "a.m.": 4, "A.M.": 4, ".sss": 4,
    "JJJ": 3, "jjj": 3, "Mon": 3, "mon": 3, "Day": 4, "day": 4, ".ss": 3,
    "CC": 2, "cc": 2, "YY": 2, "yy": 2, "NN": 2, "nn": 2, "DD": 2, "dd": 2,
    "Da": 2, "da": 2, "WW": 2, "ww": 2, "HH": 2, "Hh": 2, "hH": 2, "hh": 2,
    "MM": 2, "mm": 2, "SS": 2, "ss": 2, "am": 2, "AM": 2, ".s": 2,
    "h": 1, "q": 1,
    ".": 1, ",": 1, ":": 1, "-": 1, "_": 1, "/": 1, "\\": 1, "+": 0,
}
_DASH_FMT_FALLBACK_WIDTH = {
    "d": 9, "c": 18, "C": 18, "w": 7, "m": 7, "q": 6, "h": 6, "y": 4,
}
#: A kind's own default picture (DISCOVERY Q6, datetime_display_formats.sthlp).
_DASH_FMT_DEFAULT_PICTURE = {
    "d": "DDmonCCYY", "c": "DDmonCCYY_HH:MM:SS", "C": "DDmonCCYY_HH:MM:SS",
    "w": "CCYY!www", "m": "CCYY!mnn", "q": "CCYY!qq", "h": "CCYY!hh",
    "y": "CCYY",
}


def _dash_fmt(value, fmt, storage=None, strip=False, dp="period",
              bcal=None):
    """*value* (a Stata numeric value -- for a ``%t`` format, the Stata
    date/period NUMBER itself, never epoch milliseconds) written exactly
    as Stata's ``display %fmt (value)`` writes it, right-aligned to the
    format's own width: the page's ``dash_fmt`` (one definition, ARCH-4
    option B).  ``None``/``NaN`` is a missing value, ``"."``, padded;
    ``storage="float"`` widens *value* to the double a float holds; a
    format dash cannot place is written in ``%9.0g`` (naming the refusal
    is the caller's job, :func:`_dash_fmt_refusal`); *dp* is the page's
    ``set dp``; *bcal* is a ``%tb`` format's calendar table ``{"min": k0,
    "td": [...]}`` (WP-31 G7)."""
    args = ("dash_fmt", _dash_fmt_value(value), _dash_fmt_arg(fmt), storage,
            bool(strip), dp)
    if bcal is None:
        return _dash_js_memo(*args, None)
    return _dash_js(*args, bcal)


#: WP-44 AX-15: the dump and string formats twoway accepts on a number
#: (``confirm format``; the others are refused, "invalid format, %10x"):
#: %21x, %16H, %8H, %16L, %8L, their left-aligned forms, and %#s.
_DASH_FMT_DUMP_RE = re.compile(r"^%(-)?(\d{1,4})([xHLs])$")


def _dash_fmt_dump_writes(fmt):
    """True when *fmt* is a hexadecimal, IEEE-byte or string format the
    page writes as Stata does (WP-44 AX-15): the page's
    ``dash_fmt_dump_writes``."""
    if not isinstance(fmt, str):
        return False
    return _dash_js_memo("dash_fmt_dump_writes", fmt)


def _dash_fmt_writes_number(fmt):
    """True when *fmt* writes a plain number column: a numeric ``%f``,
    ``%g`` or ``%e`` format, or a ``%tb<cal>`` business-calendar format,
    held as its business-day numbers and written through its calendar
    (WP-31 G7)."""
    if not isinstance(fmt, str):
        return False
    return (_dash_fmt_kind(fmt) in ("f", "g", "e")
            or bool(_DASH_FMT_TB_RE.fullmatch(fmt)))


def _dash_fmt_value(value):
    """*value* as the double a format writes: Python's ``float()`` of it,
    NaN (a missing value) when it has none.  Python's own reading, kept
    in Python: the page's ``Number()`` reads text otherwise (``"0x10"``)."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return math.nan


def _dash_fmt_arg(fmt):
    """*fmt* as the page's format functions take it: a text, or null for
    anything else (which they write in %9.0g)."""
    return fmt if isinstance(fmt, str) else None


def _dash_fmt_texts(values, fmt, storage=None, dp="period", bcal=None):
    """``[_dash_fmt_text(v, fmt, storage, dp, bcal) for v in values]`` in one
    call to the engine: a column's labels."""
    vals = np.array([_dash_fmt_value(v) for v in values], dtype=float)
    if not len(vals):
        return []
    return _dash_js_map("dash_fmt_text", vals, _dash_fmt_arg(fmt), storage,
                        dp, bcal)


#: The body of every page-side Stata formatter (WP-28 S12, GAPS2 E3/G6):
#: _DASH_FMT_JS's dash_fmt_text under the args fmt, kind and storage.  A
#: date column reaches BokehJS as epoch milliseconds, so *kind* turns it
#: back into Stata's value first.  The format is DATA in args, never code.
_DASH_FMT_MODEL_JS = """
var _dash_v = kind ? dash_stata_value_of(%s, kind) : %s;
if ((_dash_v === null || _dash_v === undefined) && kind) { _dash_v = dash_stata_number_of(%s, kind); }
if (_dash_v === null || _dash_v === undefined) { return "."; }
return dash_fmt_text(_dash_v, fmt, storage, dp, typeof bcal === "undefined" ? null : bcal);
"""


def _dash_fmt_model_args(fmt, kind, storage, dp="period", bcals=None):
    """The args of a page-side formatter: *fmt* (``%9.0g`` when empty),
    the date *kind* (``""`` for a number), the *storage* type and the
    page's decimal mark *dp* (WP-31 G2); for a ``%tb<cal>`` format, the
    calendar's table from *bcals* (``build_options["bcal"]``, WP-31 G7)
    as ``bcal``."""
    args = {"fmt": str(fmt or "%9.0g"), "kind": str(kind or ""),
            "storage": str(storage or ""),
            "dp": "comma" if dp == "comma" else "period"}
    m = _DASH_FMT_TB_RE.fullmatch(args["fmt"])
    if m and isinstance(bcals, dict) and isinstance(bcals.get(m.group(1)),
                                                     dict):
        args["bcal"] = bcals[m.group(1)]
    return args


def _dash_dp_fmt(fmt, dp):
    """*fmt* in the page's decimal mark (WP-31 G2): under ``"comma"`` a
    numeric ``%w.d`` format becomes ``%w,d`` -- what ``display`` writes
    under ``set dp comma`` -- for a writer handed a format, not a mark
    (the saved page's KPI and colour-key rebuilds).  Any other format, and
    any format under ``"period"``, unchanged."""
    fmt = str(fmt or "")
    if dp == "comma" and re.fullmatch(r"%-?0?\d+\.\d+[fge]c?", fmt):
        return fmt.replace(".", ",", 1)
    return fmt


def _dash_fmt_hover(fmt, kind, storage, cache):
    """The ``CustomJSHover`` twin of :func:`_dash_fmt_tick_formatter`, for
    a ``@{col}{custom}`` tooltip field: it writes BokehJS's ``value``."""
    from bokeh.models import CustomJSHover
    args = _dash_fmt_model_args(fmt, kind, storage, _dash_cache_dp(cache),
                                (cache or {}).get("bcal"))
    key = ("hover", args["fmt"], args["kind"], args["storage"], args["dp"])
    if cache is not None and key in cache:
        return cache[key]
    model = CustomJSHover(
        args=args,
        code=_DASH_FMT_JS + _DASH_FMT_MODEL_JS % (("value",) * 3))
    if cache is not None:
        cache[key] = model
    return model


def _dash_date_fmt(fmt, kind):
    """*fmt* when it is a date format of *kind*, else the kind's default
    ``%t?`` -- the full picture of a date variable (``%tdCCYY-NN-DD``)
    wherever it is written, and never a numeric format on a date."""
    if kind and _stata_date_kind(fmt) == kind:
        return str(fmt).strip()
    return "%" + str(kind or "td")


# ---- The legend -----------------------------------------------------------

#: Stata's clock positions grouped into Bokeh's four side panels.  12 is
#: straight up, 3 right, 6 down, 9 left; ring(0) keeps the legend inside
#: the plot region at the matching inside location instead.
_DASH_CLOCK_SIDE = {
    11: "above", 12: "above", 1: "above",
    2: "right", 3: "right", 4: "right",
    5: "below", 6: "below", 7: "below",
    8: "left", 9: "left", 10: "left",
}
_DASH_CLOCK_INSIDE = {
    11: "top_left", 12: "top_center", 1: "top_right",
    2: "top_right", 3: "center_right", 4: "bottom_right",
    5: "bottom_right", 6: "bottom_center", 7: "bottom_left",
    8: "bottom_left", 9: "center_left", 10: "top_left",
    # position(0): the centre of the plot region (WP-31 D4; measured,
    # legend_geometry_truth.json clock_0).
    0: "center",
}
#: Where a ring > 0 legend sits inside its side panel (WP-31 D4): twoway
#: puts a corner clock at that end of the side (box_alignment neast,
#: seast, swest, nwest: 1 and 2 at the top right, 4 and 5 at the bottom
#: right, 7 and 8 at the bottom left, 10 and 11 at the top left) and
#: 12/3/6/9 in the middle (legend_geometry_truth.json clock_1..clock_12).
_DASH_CLOCK_PANEL_LOCATION = {
    11: "top_left", 12: "center", 1: "top_right",
    2: "top_right", 3: "center", 4: "bottom_right",
    5: "bottom_right", 6: "center", 7: "bottom_left",
    8: "bottom_left", 9: "center", 10: "top_left",
}


def _dash_unix_ms_to_unit(ms, unit):
    """The value of epoch milliseconds *ms* in a Stata date *unit* ("d",
    "w", "m", "q", "h" or "y"), with the fraction of the period elapsed;
    None outside Stata's dates: the page's ``dash_ms_to_ts_unit`` (one
    definition with its date ticks and its dash_stata_value_of, ARCH-4
    task 5a)."""
    try:
        ms = float(ms)
    except (TypeError, ValueError, OverflowError):
        return None
    return _dash_js_memo("dash_ms_to_ts_unit", ms,
                         unit if isinstance(unit, str) else None)


def _dash_off_date_answer(lo, hi, n, kind, table=None):
    """The build's ticks for ``#n`` over *lo* to *hi* (epoch ms) on a date
    axis of *kind* the page's rule gave none (its ``dash_axis_ticks``
    asks while :func:`_dash_js_stata` runs it): :func:`_dash_off_date_ticks`
    when an end lies past Stata's dates (WP-30 P1.23a, D-35k), else None
    (no tick, as the page)."""
    if kind not in _DASH_TS_UNITS:
        return None
    unit = _DASH_TS_UNITS[kind]
    if _dash_unix_ms_to_unit(lo, unit) is None \
            or _dash_unix_ms_to_unit(hi, unit) is None:
        return _dash_off_date_ticks(lo, hi, n, kind, table=table)
    return None


def _fmt_num(v):
    """A number as a note echoes it: 14979, not 14979.0."""
    try:
        f = float(v)
    except (TypeError, ValueError, OverflowError):
        return str(v)
    return f"{f:.15g}"


def _dash_varformat_writable(fmt, by_option, dim):
    """*fmt*, or ``%9.0g`` with one note when it came from a layer's
    ``xvarformat()``/``yvarformat()`` (*by_option*) and is no format the
    writer writes exactly (WP-30 P1.5: twoway accepts any text there)."""
    if not fmt or not by_option:
        return fmt
    _fk = _dash_fmt_kind(fmt) if fmt.isascii() else None
    if _fk in ("f", "g", "e", "t") or _dash_fmt_dump_writes(fmt):
        # WP-44 AX-15 residual: xvarformat(%21x), %16H, %8H, %16L, %8L
        # and their left-aligned forms are written as twoway writes them.
        return fmt
    shown = fmt[:80] + ("..." if len(fmt) > 80 else "")
    if not fmt.startswith("%"):
        # twoway's words for a name that is no format, and it draws
        # (WP-31 G7, measured: xvarformat(bogus) prints "bogus not found",
        # rc 0).
        _dash_warn_once(("axis-format", f"{dim}varformat", fmt[:80]),
                        f"{shown} not found")
        return "%9.0g"
    _dash_warn_once(
        ("axis-format", f"{dim}varformat", fmt[:80]),
        f"dash: {dim}varformat({shown}) is written in %9.0g on the "
        f"dashboard; twoway's text can differ.")
    return "%9.0g"


#: Statistics of a DATE variable whose RESULT is itself a date, and so is
#: shown as one.  ``dash kpi max(date)`` on sp500 used to read 15340.  Every
#: percentile is one too (_dash_kpi_date_valued); these are the named ones.
_DASH_DATE_VALUED_STATS = frozenset({"mean", "min", "max", "median", "p50",
                                     "p25", "p75"})


def _dash_kpi_date_valued(stat):
    """Is this statistic of a date variable itself a date?

    mean, min, max, median and every percentile are; a count, a distinct
    count, a spread (sd, var, iqr, cv) and skewness are not, and a sum of
    dates means nothing.  Only p25, p50 and p75 used to count, so on the
    saved page ``dash kpi p97.5(date)`` read 1.58622e+12 -- epoch
    milliseconds -- where p50 read a date.

    Args:
        stat: The KPI's statistic.

    Returns:
        True when the result is a date.
    """
    s = str(stat).lower().strip()
    return s in _DASH_DATE_VALUED_STATS or _dash_kpi_pctile(s) is not None


def _dash_effective_kpi_fmt(kpi, varname, formats=None, stat="",
                            date_vars=None):
    """The format a KPI card is actually displayed with (WP-28, GAPS2 E1).

    ``fmt()`` if given, ``%9.0g`` for one the page cannot write (the
    builders name it once; WP-44 AX-15: the writer now writes ``%21x``
    and ``%16H`` on an axis, so a card's refused one is resolved here, as
    it shows ``%9.0g``); else, for
    a date variable, its own ``%t`` picture when the statistic is itself a
    date (``_dash_kpi_date_valued``) and ``%9.0g`` for a count, a spread or
    a sum of dates; else the variable's own display format when the writer
    places it (kinds f, g, e); else Stata's default ``%9.0g``.

    Args:
        kpi:       The KPI spec.
        varname:   The variable the statistic is taken of.
        formats:   ``{varname: Stata display format}``, the full map (the
                   saved renderer's ``self.formats``, the served
                   ``_FORMATS``).
        stat:      The statistic.
        date_vars: ``{varname: "td"|"tm"|...}``.

    Returns:
        A Stata format string.
    """
    explicit = str(kpi.get("fmt", "") or "").strip()
    if explicit:
        return explicit if _dash_fmt_refusal(explicit) is None else "%9.0g"
    own = str((formats or {}).get(varname, "") or "").strip()
    if (date_vars or {}).get(varname):
        if own and _dash_kpi_date_valued(stat):
            return own
        return "%9.0g"
    if own and _dash_fmt_kind(own) in ("f", "g", "e"):
        return own
    return "%9.0g"


def _dash_format_kpi_value(value, fmt_str, varname="", stat="",
                           date_vars=None, storage=None, dp=None):
    """A KPI card's text: Stata's ``display`` of the statistic under
    *fmt_str*, trimmed (``_dash_fmt_text``), the text
    ``test/fixtures/format_truth.json``'s ``kpi`` block records.

    A date-valued statistic of a date variable reaches here as its Stata
    value -- every statistic of a date is taken in its Stata units (WP-29
    P0.20) -- and is written in the date's picture; a missing statistic is
    ``.``.  The saved card, the served card and the
    page's ``dash_apply_kpis`` (through ``dash_fmt_text``) write the same
    text.  Python's ``format()`` wrote ``fmt(%10.0g)`` of 6165.2567 as
    ``6e+03`` until WP-28 (GAPS2 E1).

    Args:
        value:     The statistic.
        fmt_str:   A Stata format string, already resolved by
                   ``_dash_effective_kpi_fmt``.
        varname:   The variable the statistic was taken of.
        stat:      The statistic, which decides whether a date variable
                   produces a date.
        date_vars: ``{varname: "td"|"tc"|...}``.
        storage:   The variable's storage type (``"float"`` widens).

    Returns:
        The card's text: the page's ``dash_kpi_text``, given what the
        page's kpi_config gives it (``DashRenderer._kpi_callback_config``):
        the decimal comma inside the format (``_dash_dp_fmt``), the date
        kind only for a date-valued statistic.
    """
    fmt = str(fmt_str or "").strip() or "%9.0g"
    try:
        v = float(value)
    except (TypeError, ValueError):
        return "."
    kind = (date_vars or {}).get(varname)
    return _dash_js("dash_kpi_text", v, _dash_dp_fmt(fmt, _dash_page_dp(dp)),
                    kind if kind and _dash_kpi_date_valued(stat) else "",
                    storage)
