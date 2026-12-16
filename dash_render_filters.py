"""dash_render_filters.py -- a part of dash's renderer: FilterBuilder, the filter script and the CSV download.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


def _dash_widget_number(v):
    """A filter widget's value as a number: a date or datetime as epoch
    milliseconds, the unit a date column is compared in; NaN when it
    cannot be read.  A client sets a widget's value, so nothing here
    raises."""
    import datetime as _dt
    try:
        if isinstance(v, (pd.Timestamp, np.datetime64, _dt.datetime,
                          _dt.date)):
            ts = pd.Timestamp(v)
            if pd.isna(ts):
                return math.nan
            return float(ts.to_datetime64().astype("datetime64[ms]")
                         .astype(np.int64))
        if isinstance(v, bool):
            return math.nan
        return float(v)
    except (TypeError, ValueError, OverflowError):
        return math.nan
#: WP-31 K6: the filter sliders' handles named for assistive technology, a
#: document_ready CustomJS (``_dash_slider_names_hook``) with ``sliders``,
#: the page's slider and range widgets.  BokehJS draws each handle as a
#: noUiSlider ``div.noUi-handle`` with ``role="slider"`` and no name (axe
#: aria-input-field-name); each gets the widget's title, a range's two
#: ", lower end" and ", upper end".  The title is set with setAttribute
#: (inert); the script is fixed text.
_DASH_SLIDER_NAMES_JS = (
    "for (const s of sliders) {\n"
    "  let v = null;\n"
    "  try { v = Bokeh.index.find_one(s); } catch (e) { v = null; }\n"
    "  if (!v || !v.shadow_el) continue;\n"
    "  const name = () => {\n"
    "    const hs = Array.from(v.shadow_el.querySelectorAll('.noUi-handle'));\n"
    "    const t = String(s.title || 'Filter');\n"
    "    hs.forEach((h, i) => h.setAttribute('aria-label', hs.length > 1\n"
    "      ? t + (i === 0 ? ', lower end' : ', upper end') : t));\n"
    "  };\n"
    "  name();\n"
    "  s.connect(s.properties.title.change, name);\n"
    "}\n")

#: WP-31 H2f: the saved page's "Reset filters" script.  Each widget whose
#: value differs from its opening one (``initial_json``, one entry per
#: widget) is set back under ``globalThis.__dash_filter_hold``, which
#: _FILTER_JS returns early under, so no widget's own callback runs; then
#: ``callback`` -- a filter callback, which reads every widget -- runs
#: once.  A slider's value_throttled is set too (DECISIONS A28), since a
#: programmatic value write does not set it.
_DASH_FILTER_RESET_JS = (
    "const init = JSON.parse(initial_json);\n"
    "let moved = false;\n"
    "globalThis.__dash_filter_hold = true;\n"
    "try {\n"
    "    for (let i = 0; i < widgets.length; i++) {\n"
    "        const w = widgets[i];\n"
    "        const v = init[i];\n"
    "        if (JSON.stringify(w.value) !== JSON.stringify(v)) {\n"
    "            w.value = v;\n"
    "            if (w.properties.value_throttled !== undefined) "
    "{ w.value_throttled = v; }\n"
    "            moved = true;\n"
    "        }\n"
    "    }\n"
    "} finally {\n"
    "    globalThis.__dash_filter_hold = false;\n"
    "}\n"
    "if (moved && callback) { callback.execute(widgets[0], {}); }\n")


def _dash_cap_filters(filter_specs, limit):
    """At most *limit* filter specs, in the order written, and say so."""
    specs = list(filter_specs or [])
    if len(specs) <= limit:
        return specs
    _dash_warn_once(
        ("limit", "filters"),
        f"dash: {len(specs):,} filters, more than the {limit:,} a dashboard "
        f"builds; the first {limit:,} are built. "
        f"{_dash_limit_hint('filters', 'build more', start=True)}.",
        stacklevel=3)
    return specs[:limit]


def _dash_dropdown_values(series):
    """The dropdown's option values for *series*, sorted (GAPS2 X1).

    A numeric or datetime column (:func:`_dash_filter_numeric`) lists each
    distinct value as a FLOAT (a date's own epoch milliseconds), ascending
    by value; a numeric missing value (Stata's ``.``) is never listed.
    Any other column lists each distinct TEXT exactly -- '01', '1' and
    '1.0' are three different values, and 'nan', 'None' and 'NaT' are
    ordinary categories, not missing -- ascending as plain text.  Python's
    own ``None`` and a float NaN inside such a column, which never occur
    in data dash itself writes but can reach here from a hostile or
    hand-built frame, fold into ONE blank ``""`` entry alongside Stata's
    own missing string.
    """
    series = pd.Series(series)
    if _dash_filter_numeric(series):
        out = set()
        for v in series.tolist():
            if v is None or pd.isna(v):
                continue
            ov = _dash_option_value(v)
            if isinstance(ov, float) and math.isfinite(ov):
                out.add(ov)
        return sorted(out)
    out = set()
    for v in series.tolist():
        if v is None or (isinstance(v, float) and math.isnan(v)):
            out.add("")
        else:
            out.add(str(v))
    return sorted(out)


def _dash_filter_effective_type(ftype, varname, column, limit):
    """The widget ``filter(varname, type(ftype))`` gets under the option limit.

    A dropdown lists every distinct value, and on a continuous variable that
    is one option per observation: 200,000 observations gave 200,001
    options and a 38.8 MB page.  Over *limit*, a numeric or date variable is
    drawn as ``range`` -- the widget a continuous variable wants -- and a
    string variable keeps its dropdown with the first *limit* values listed
    (``_dash_filter_widget`` truncates it).  Either way the user is told,
    with the limit and the global that raises it.  A ``multi`` (WP-31 H2f)
    follows the same rule: drawn as ``range`` on a numeric or date
    variable, truncated with the note on a string one.
    """
    if ftype not in ("dropdown", "multi") or column is None:
        return ftype
    series = pd.Series(column)
    # nunique first: since GAPS2 X1, an option is a value through
    # _dash_option_value, which keeps a string's exact text and never
    # merges two distinct values, so a column within the limit by its raw
    # count is within it as options too, and only a column over it pays
    # for the exact count.
    if int(series.nunique(dropna=True)) <= limit:
        return ftype
    n = len(_dash_dropdown_values(series))
    if n <= limit:
        return ftype
    numeric = _dash_filter_numeric(series)
    shown = _dash_display(str(varname))
    if numeric:
        _dash_warn_once(
            ("limit", "filter_options", str(varname)),
            f"dash: filter({shown}) has {n:,} distinct values, more than "
            f"the {limit:,} a dropdown lists; it is drawn as type(range). "
            f"Write type(range) or type(slider) to choose the widget "
            f"yourself, or "
            f"{_dash_limit_hint('filter_options', 'list more')}.",
            stacklevel=3)
        return "range"
    _dash_warn_once(("limit", "filter_options", str(varname)),
                    _dash_filter_truncation_note(varname, n, limit),
                    stacklevel=3)
    return ftype


def _dash_filter_truncation_note(varname, n, limit):
    """The note for a dropdown that lists only its first *limit* values."""
    return (f"dash: filter({_dash_display(str(varname))}) has {n:,} distinct "
            f"values, more than the {limit:,} a dropdown lists; the first "
            f"{limit:,} in sort order are listed. Filter on a variable with "
            f"fewer values, or "
            f"{_dash_limit_hint('filter_options', 'list more')}.")


def _date_slider_step_days(vmin: float, vmax: float) -> int:
    """Whole-day step for a calendar-date slider over ``vmin``..``vmax`` ms.

    Bokeh's ``DateSlider.step`` and ``DateRangeSlider.step`` are typed
    ``Int`` and documented "in units of days", and default to 1.  dash
    computed a step and never passed it, so a ten-year monthly series was
    stepped one day at a time -- two orders of magnitude finer than any value
    in the data, and a thousand drags to cross.

    Targets the same hundred notches the numeric path gives, floored at one
    whole day because these widgets cannot express less and because a
    fraction of a day is not a value a %td variable can take.

    Args:
        vmin: Lowest value, in epoch milliseconds.
        vmax: Highest value, in epoch milliseconds.

    Returns:
        A whole number of days, at least 1.
    """
    span_days = max(0.0, (float(vmax) - float(vmin)) / _MS_PER_DAY)
    return max(1, int(round(span_days / 100.0)))


def _clock_slider_step_ms(vmin: float, vmax: float) -> int:
    """Millisecond step for a clock slider over ``vmin``..``vmax`` ms.

    A ``%tc`` variable is why ``DateRangeSlider`` is the wrong widget: its
    step is a whole number of DAYS, so a clock series spanning one day had a
    single reachable notch.  ``DatetimeRangeSlider`` steps in milliseconds.

    Args:
        vmin: Lowest value, in epoch milliseconds.
        vmax: Highest value, in epoch milliseconds.

    Returns:
        A whole number of milliseconds, at least 1.
    """
    return max(1, int(round(max(0.0, float(vmax) - float(vmin)) / 100.0)))


# ===========================================================================
# CSV download (WP-21)
# ===========================================================================
# `dash build, csv' offers a download of the rows the dashboard's filters
# leave, in both render modes, through ONE formatter written in JavaScript:
# the saved page masks its full-frame snapshot in the browser; the served
# app masks its frame on the server and hands the rows to the page, where the
# same formatter writes them.  Two writers, one per language, would have to
# agree on every number and date to the character; one cannot disagree with
# itself.
#
# It is opt-in because it hands any viewer every row of every variable the
# dashboard uses.  A served dashboard otherwise sends the browser only what
# it plots: a variable a KPI card only summarises stays on the server.
#
# What a file holds, and why:
#   - a header of variable names, then the rows, in the data's order;
#   - numbers as JavaScript spells them (the shortest decimal that reads back
#     as the same double; an integer has no decimal point), a missing value
#     as an empty field;
#   - a value-labelled number as its label, as Stata's `export delimited'
#     writes it and as the dashboard shows it;
#   - a date as ISO 8601 -- 2020-01-16; 2020-01-15 13:45:30.25 for %tc, the
#     fraction only when it is not zero; the year alone for %ty; the first
#     day of the period for %tw %tm %tq %th -- as the tooltips show it, and
#     as Excel, R, pandas and Stata's date() read it;
#   - a string variable's own text, never read as a number (GAPS2 X1: the
#     filter snapshot itself now keeps a string column as text too, so the
#     saved page's raw text source and the snapshot agree);
#   - a text cell that begins = + - @, a tab or a carriage return with a
#     leading apostrophe, which a spreadsheet hides: it would otherwise run
#     the cell as a formula (OWASP, "CSV injection");
#   - RFC 4180 quoting, CRLF line ends, and UTF-8 with a byte-order mark,
#     which Excel needs to read UTF-8 and Stata's `import delimited' reads
#     through (measured 23sep2026).

#: The downloaded file's name.
_DASH_CSV_FILENAME = "dashboard.csv"
#: The served download's token bucket: a click serialises the filtered frame
#: and sends it down the websocket, so a session gets two at once and then
#: one every five seconds; clicks in between fold into one trailing download
#: (_dash_event_throttle).
_DASH_CSV_RATE = 0.2
_DASH_CSV_BURST = 2
#: The button's width, in pixels, in either mode's filter bar.
_DASH_CSV_BUTTON_WIDTH = 150


def _dash_csv_wanted(build_options):
    """Whether the build asked for the CSV download.

    dash.ado writes ``"csv":"1"`` or ``"csv":"0"``; a hand-written spec may
    say true, 1 or yes.  Anything else -- absent, empty, "0" -- is no.
    """
    if not isinstance(build_options, dict):
        return False
    v = build_options.get("csv", "")
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("1", "true", "yes", "csv")


def _dash_csv_text_value(v):
    """A string variable's value as the download writes it: its own text.

    Never read as a number (``_dash_json_value`` would make "007" 7.0 and
    "nan" missing).  Missing -- None, NaN, or Stata's empty string -- is
    None, an empty field.
    """
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    s = str(v)
    return s if s != "" else None


def _dash_csv_meta(columns, formats, string_flags, value_labels,
                   value_label_names, filename=_DASH_CSV_FILENAME,
                   storage_types=None, display_names=None):
    """What the CSV formatter needs to know about each column.

    The same for both render modes: the saved renderer passes its frame's
    columns, the spec's formats and its string, label and label-set maps;
    the served app passes its own, read from the same data JSON and spec.

    Returns:
        ``{"columns": [...], "strings": [...], "dates": {var: kind},
        "labels": {var: {code: label}}, "storage": {var: type},
        "filename": str}``.  The row identity column is never a column of
        the file.  *storage_types* (WP-28 S12, GAPS2 G6): a float-stored
        column is written with its float32 digits (``0.1``, not
        ``0.10000000149011612``).  *display_names* (WP-30 P1.7):
        ``{column: header}`` for the columns the file heads by another
        name -- a time-series column ``__dasht1`` by its expression
        ``D.close`` -- carried as ``"headers"``; absent, no key is added.
    """
    formats = formats if isinstance(formats, dict) else {}
    string_flags = string_flags if isinstance(string_flags, dict) else {}
    value_labels = value_labels if isinstance(value_labels, dict) else {}
    value_label_names = (value_label_names
                         if isinstance(value_label_names, dict) else {})
    # A data table's text columns (WP-31 H2t) are no data columns.
    cols = [str(c) for c in columns if str(c) != _ROW_ID_COLUMN
            and not str(c).startswith(_DASH_TABLE_PREFIX)]
    strings = [c for c in cols if string_flags.get(c)]
    dates = {}
    labels = {}
    for c in cols:
        if c in strings:
            continue
        kind = _stata_date_kind(formats.get(c))
        if kind:
            dates[c] = kind
            continue
        vmap = _dash_value_labels_for(c, value_labels, value_label_names)
        if vmap:
            labels[c] = {str(k): str(v) for k, v in vmap.items()}
    storage_types = (storage_types if isinstance(storage_types, dict)
                     else {})
    storage = {c: str(storage_types[c]) for c in cols
               if c not in strings and c not in dates and c in storage_types}
    out = {"columns": cols, "strings": strings, "dates": dates,
           "labels": labels, "storage": storage, "filename": str(filename)}
    if isinstance(display_names, dict):
        out["headers"] = {c: display_names[c] for c in cols
                          if isinstance(display_names.get(c), str)}
    return out


def _dash_csv_payload(frame, meta):
    """The served download's rows: *frame*'s columns as JSON-safe lists.

    String columns keep their text (``_dash_csv_text_value``); a date column
    the served frame still holds as Stata's numbers is converted here, as the
    saved loader converts it (``_stata_dates_to_datetime``), so the page's
    formatter reads epoch milliseconds in both modes.
    """
    out = {}
    strings = set(meta.get("strings", []))
    dates = meta.get("dates", {})
    for c in meta.get("columns", []):
        if c not in frame.columns:
            continue
        col = frame[c]
        if c in strings:
            out[c] = [_dash_csv_text_value(v) for v in col.tolist()]
            continue
        kind = dates.get(c)
        if kind and not pd.api.types.is_datetime64_any_dtype(col):
            with warnings.catch_warnings():
                # pandas warns casting a missing date's NaN; it becomes NaT,
                # which is what is wanted, and the app would log it per click.
                warnings.simplefilter("ignore", RuntimeWarning)
                col = _stata_dates_to_datetime(
                    pd.to_numeric(col, errors="coerce"), kind)
        out[c] = [_dash_json_value(v) for v in col.tolist()]
    return out


def _dash_frame_filter_mask(df, widgets):
    """The served filters' row mask over *df*, from each widget's value: a
    boolean Series on *df*'s index.

    The served recompute's own rule, shared with the download so a file
    holds the rows the dashboard shows, and the saved page's: the page's
    ``dash_filter_mask`` (ARCH-4 option B), run in the engine through
    ``dash_filter_mask_bits`` on what the saved page would hold -- the
    widgets' columns, a spec and a value for each widget.  A column a
    dropdown or multi compares as numbers (:func:`_dash_filter_numeric`)
    goes as floats, a date as epoch milliseconds, a missing value NaN; any
    other such column as text, a None or float NaN in it as None (missing,
    as the page reads ``""``); a column only ranges and sliders read as
    ``pd.to_numeric`` reads it; an extended missing code column as its
    letters.  A range's or slider's value goes as numbers
    (:func:`_dash_widget_number`), a bound that is not a number as unknown,
    so the widget filters.  A widget without ``_dash_var`` (the download
    button), or naming a column *df* lacks, is not handed over.
    """
    ws = [w for w in widgets
          if getattr(w, "_dash_var", None) is not None
          and getattr(w, "_dash_var") in df.columns]
    if not ws:
        return pd.Series(np.ones(len(df), dtype=bool), index=df.index)
    num_types = (int, float, np.integer, np.floating)
    cols, texts, specs, values = {}, {}, [], []
    for w in ws:
        wvar = w._dash_var
        kind = getattr(w, "_dash_ftype", "")
        if str(wvar) not in cols:
            col = df[wvar]
            listed = [o for o in ws if o._dash_var == wvar and getattr(
                o, "_dash_ftype", "") in ("dropdown", "multi")]
            if _dash_filter_numeric(col) or not listed:
                cols[str(wvar)] = _dash_float_values(col, coerce=True)
            else:
                # Text as its distinct texts and each row's place among
                # them (dash_filter_mask_bits' texts), -1 a missing value.
                if pd.api.types.infer_dtype(col, skipna=False) == "string":
                    at, uniq = pd.factorize(col.to_numpy(dtype=object))
                else:
                    at, uniq = pd.factorize(np.asarray([
                        None if v is None or (isinstance(v, float) and v != v)
                        else (v if type(v) is str else str(v))
                        for v in col.tolist()], dtype=object))
                cols[str(wvar)] = at.astype(float)
                texts[str(wvar)] = [str(u) for u in uniq]
            # The extended missing codes, when a chosen value may name one.
            code = _DASH_CODE_PREFIX + str(wvar)
            if code in df.columns and any(
                    isinstance(v, str) and v.startswith(_DASH_CODE_PREFIX)
                    for o in listed
                    for v in (list(getattr(o, "value", None) or [])
                              if getattr(o, "_dash_ftype", "") == "multi"
                              else [getattr(o, "value", None)])):
                at, uniq = pd.factorize(np.asarray(
                    [v if isinstance(v, str) else None
                     for v in df[code].tolist()], dtype=object))
                cols[code] = at.astype(float)
                texts[code] = [str(u) for u in uniq]
        spec = {"varname": str(wvar), "type": kind,
                "sentinel": getattr(w, "_dash_sentinel", "__all__"),
                "code_prefix": _DASH_CODE_PREFIX}
        if getattr(w, "_dash_unit", ""):
            spec["unit"] = w._dash_unit
        if getattr(w, "_dash_missing", None) is not None:
            spec["missing_sentinel"] = w._dash_missing
        if kind == "multi":
            spec["multi_values"] = dict(
                getattr(w, "_dash_multi_values", None) or {})
        if kind in ("dropdown", "multi"):
            spec["numeric"] = _dash_filter_numeric(df[wvar])
            groups = getattr(w, "_dash_groups", None)
            if groups:
                spec["groups"] = [list(m) for m in groups.values()]
        specs.append(spec)
        val = getattr(w, "value", None)
        if kind == "range":
            try:
                lo, hi = val
            except (TypeError, ValueError):
                lo = hi = math.nan
            val = [_dash_widget_number(lo), _dash_widget_number(hi)]
        elif kind == "slider":
            val = _dash_widget_number(val)
        elif kind in ("dropdown", "multi"):
            # a value as a number on a numeric column, else its text
            keep = (str,) + (num_types if spec["numeric"] else ())
            vs = [v if isinstance(v, keep) else str(v)
                  for v in (list(val or []) if kind == "multi" else [val])]
            val = vs if kind == "multi" else vs[0]
        one = {"value": val}
        if kind in ("range", "slider"):
            for end in ("start", "end"):
                b = getattr(w, end, None)
                one[end] = b if isinstance(b, num_types) else None
        values.append(one)
    bits = _dash_js("dash_filter_mask_bits", cols, specs, values, None,
                    texts, arrays="numpy")
    return pd.Series(np.asarray(bits, dtype=float) != 0, index=df.index)


#: The two functions a script outside _DASH_FILTER_MASK_JS needs to report
#: (WP-31 H1), declared outside its try block so its catch sees them.
_DASH_JS_REPORT_JS = (
    _DASH_FMT_JS[_DASH_FMT_JS.index("function dash_html_escape("):
                 _DASH_FMT_JS.index("function dash_stata_number_of(")]
    + _DASH_JS_ERROR_JS)


_DASH_CSV_JS = """
function dash_csv_missing(v) {
    return v === null || v === undefined ||
        (typeof v === "number" && Number.isNaN(v));
}
function dash_csv_number(v, storage) {
    // A float-stored value as the shortest text that reads back as the
    // same float32 (GAPS2 G6); a double as JavaScript's shortest spelling.
    if (storage === "float" && Number.isFinite(Math.fround(v)) &&
        !Object.is(v, -0) && v !== 0)
        return dash_float32_text(v);
    return Object.is(v, -0) ? "0" : String(v);
}
function dash_csv_date(ms, kind) {
    const d = new Date(ms);
    if (Number.isNaN(d.getTime())) return "";
    const iso = d.toISOString();
    if (kind === "ty") return iso.slice(0, 4);
    if (kind === "tc" || kind === "tC") {
        let t = iso.slice(11, 23);
        if (t.endsWith(".000")) t = t.slice(0, 8);
        else t = t.replace(/0+$/, "");
        return iso.slice(0, 10) + " " + t;
    }
    return iso.slice(0, 10);
}
function dash_csv_guard(s) {
    return /^[=+\\-@\\t\\r]/.test(s) ? "'" + s : s;
}
function dash_csv_quote(s) {
    return /[",\\r\\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}
function dash_csv_cell(v, is_text, kind, labels, storage) {
    if (dash_csv_missing(v)) return "";
    if (is_text || typeof v === "string")
        return dash_csv_quote(dash_csv_guard(String(v)));
    if (kind) return dash_csv_date(v, kind);
    if (labels) {
        const lab = labels[dash_csv_number(v)];
        if (lab !== undefined) return dash_csv_quote(dash_csv_guard(String(lab)));
    }
    return Number.isFinite(v) ? dash_csv_number(v, storage) : "";
}
function dash_csv_text(data, text, rows, meta) {
    const strings = new Set(meta.strings || []);
    const cols = meta.columns.filter(
        (c) => (strings.has(c) && text && c in text) || c in data);
    const srcs = cols.map((c) => (strings.has(c) && text && c in text) ? text[c] : data[c]);
    const text_col = cols.map((c) => strings.has(c));
    const kinds = cols.map((c) => (meta.dates || {})[c] || "");
    const labels = cols.map((c) => (meta.labels || {})[c] || null);
    const storage = cols.map((c) => (meta.storage || {})[c] || "");
    const out = [cols.map((c) => dash_csv_quote(dash_csv_guard(
        (meta.headers && Object.prototype.hasOwnProperty.call(meta.headers, c))
            ? meta.headers[c] : c))).join(",")];
    for (const i of rows) {
        const cells = new Array(cols.length);
        for (let j = 0; j < cols.length; j++)
            cells[j] = dash_csv_cell(srcs[j][i], text_col[j], kinds[j], labels[j],
                                     storage[j]);
        out.push(cells.join(","));
    }
    return out.join("\\r\\n") + "\\r\\n";
}
function dash_csv_download(text, filename) {
    const blob = new Blob(["\\ufeff" + text], {type: "text/csv;charset=utf-8"});
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.dispatchEvent(new MouseEvent("click"));
    setTimeout(() => URL.revokeObjectURL(url), 60000);
}
"""

# The served page's download: the server has put the filtered rows in the
# source and then bumped its tags, which is what fires this -- a new tag each
# click, so the same rows twice are two downloads.
_DASH_CSV_SERVED_JS = _DASH_FMT_JS + _DASH_CSV_JS + """
const meta = JSON.parse(meta_json);
const data = src.data;
const cols = meta.columns.filter((c) => c in data);
const n = cols.length > 0 ? data[cols[0]].length : 0;
const rows = [];
for (let i = 0; i < n; i++) rows.push(i);
dash_csv_download(dash_csv_text(data, data, rows, meta), meta.filename);
"""


# ===========================================================================
# FilterBuilder
# ===========================================================================

# ---------------------------------------------------------------------------
# Shared JavaScript for filter callbacks (all filter widget types)
# ---------------------------------------------------------------------------
# The callback re-applies ALL active filter conditions on the original data
# then replaces source.data (which reliably triggers Bokeh 3.x re-renders),
# clears any lingering selection, and updates KPI Div text via the DOM.
# The row mask every saved-page filter callback computes, and the CSV
# download too (WP-21), so the rows a download holds are the rows the
# filters leave.  A missing value -- JSON null, as _to_serialisable writes
# NaN, or NaN itself -- fails every range and slider filter, as it fails
# the served app's pandas comparisons and dash's own `if' translation
# (x >= 5 is false for NaN).  It used to be compared as JavaScript compares
# null, as 0, so range(-1, 10) kept every missing row and range(5, 10)
# dropped it, and the two modes' KPI cards disagreed (test_export.py).
_DASH_FILTER_MASK_JS = _DASH_FMT_JS + _DASH_JS_ERROR_JS + """
// The ONE rule a dropdown value is compared by, the served app's too
// (_dash_frame_filter_mask runs it, through dash_filter_mask_bits), pinned by
// test/test_dropdown_values.py::TestOneRule::test_node_and_pandas_agree and
// ::test_two_values_sharing_a_label_select_both (GAPS2 X1): a numeric or
// datetime column's spec carries spec.numeric, and a value is a NUMBER,
// never text -- ECMAScript writes 5e-05 as "0.00005" and Python writes
// "5e-05", so no string comparison of the two could ever agree.  An entry
// that stands for several values sharing one display-format label
// (DISCOVERY Q26) is spec.groups: [[value, member, ...], ...], and
// selecting it keeps every member's rows.  Any other column compares its
// EXACT text: 'nan', 'None', 'NaT', '01' and '1' are different values.
function dash_filter_mask(orig, filter_specs, all_widgets, use) {
    const keys = Object.keys(orig);
    const n_rows = keys.length > 0 ? orig[keys[0]].length : 0;
    const active = new Array(n_rows).fill(true);
    const present = (v) => v !== null && v !== undefined && !Number.isNaN(v);
    // A %tw/%tm/%tq/%th/%ty slider moves over Stata's period numbers
    // (WP-28 S12): a date's epoch milliseconds are its period first, as
    // _dash_period_values reads it; null (missing) fails the filter.
    const at = (v, unit) => (unit && present(v))
        ? dash_stata_value_of(v, unit) : v;
    // `use': the filter indices that apply to one target (GAPS2 E2); every
    // filter, when omitted -- the CSV button's three-argument call and
    // every other caller before this section.
    const idx = (use === undefined || use === null)
        ? filter_specs.map((_v, _i) => _i) : use;

    // Re-apply every applicable filter widget's current value
    for (const fi of idx) {
        const spec = filter_specs[fi];
        const w    = all_widgets[fi];
        const fvar = spec.varname;
        const ftype = spec.type;

        // Defensive guard: skip if widget ref is missing or column absent from data.
        // In practice filter_specs_json is built only from successfully-built specs
        // so this should never fire, but it prevents a runtime TypeError if the
        // callback is ever invoked with stale or partially-constructed args.
        if (!w || !(fvar in orig)) continue;
        const col = orig[fvar];
        // A missing value (WP-31 H2f): a number's null or NaN, a string's
        // "" -- the rows the "(missing)" option keeps.
        const ismiss = (v) => v === null || v === undefined || v === '' ||
            (typeof v === 'number' && Number.isNaN(v));
        const cpre = (spec.code_prefix || '__dashm_') + fvar + '=';

        if (ftype === 'multi') {
            // WP-31 H2f: nothing chosen keeps every row; chosen values
            // keep the rows equal to any of them, each value by the
            // dropdown's own rule (a number as a number, spec.groups'
            // members, an extended missing code by its letter), and
            // "(missing)" the missing rows.
            const chosen = Array.isArray(w.value) ? w.value : [];
            if (chosen.length === 0) continue;
            const msent = spec.missing_sentinel;
            const mv = spec.multi_values || {};
            const miss = !!msent && chosen.includes(msent);
            const nums = new Set(), texts = new Set(), letters = new Set();
            for (const s of chosen) {
                if (s === msent) continue;
                if (typeof s === 'string' && s.startsWith(cpre)) {
                    letters.add(s.slice(cpre.length));
                } else if (spec.numeric) {
                    const want = Number(Object.prototype.hasOwnProperty
                        .call(mv, s) ? mv[s] : s);
                    let members = [want];
                    if (spec.groups) {
                        const grp = spec.groups.find((g) => g[0] === want);
                        if (grp) members = grp;
                    }
                    for (const m of members) nums.add(m);
                } else {
                    texts.add(String(s));
                }
            }
            const cc = orig[(spec.code_prefix || '__dashm_') + fvar] || [];
            for (let i = 0; i < n_rows; i++) {
                if (!active[i]) continue;
                const v = col[i];
                if (miss && ismiss(v)) continue;
                if (letters.size && letters.has(cc[i])) continue;
                if (!ismiss(v) && (spec.numeric ? nums.has(Number(v))
                                   : texts.has(String(v)))) continue;
                active[i] = false;
            }
        } else if (ftype === 'dropdown') {
            const val = w.value;
            // Use per-widget sentinel (may differ from '__all__' when data contains
            // the literal '__all__' value — sentinel is then '__all__' + extra '_').
            const sentinel = spec.sentinel || '__all__';
            if (val === sentinel) continue;
            if (spec.missing_sentinel && val === spec.missing_sentinel) {
                // "(missing)" (WP-31 H2f): exactly the missing rows.
                for (let i = 0; i < n_rows; i++) {
                    if (active[i] && !ismiss(col[i])) active[i] = false;
                }
                continue;
            }
            // An extended missing value's option (WP-31 G1): the rows
            // whose code column holds its letter.
            if (typeof val === 'string' && val.startsWith(cpre)) {
                const letter = val.slice(cpre.length);
                const cc = orig[(spec.code_prefix || '__dashm_') + fvar] || [];
                for (let i = 0; i < n_rows; i++) {
                    if (active[i] && cc[i] !== letter) active[i] = false;
                }
            } else if (spec.numeric) {
                const want = Number(val);
                let members = [want];
                if (spec.groups) {
                    const grp = spec.groups.find((g) => g[0] === want);
                    if (grp) members = grp;
                }
                for (let i = 0; i < n_rows; i++) {
                    if (!active[i]) continue;
                    if (!present(col[i]) || !Number.isFinite(want) ||
                        !members.includes(Number(col[i]))) {
                        active[i] = false;
                    }
                }
            } else {
                for (let i = 0; i < n_rows; i++) {
                    if (!active[i]) continue;
                    const cell = (col[i] === null || col[i] === undefined)
                        ? '' : String(col[i]);
                    if (cell !== String(val)) active[i] = false;
                }
            }
        } else if (ftype === 'slider') {
            const val = w.value;
            // At its start a slider restricts nothing, a missing value
            // included, as a dropdown at "All" restricts nothing.
            if (present(w.start) && val <= w.start) continue;
            for (let i = 0; i < n_rows; i++) {
                const x = at(col[i], spec.unit);
                if (active[i] && !(present(x) && x >= val))
                    active[i] = false;
            }
        } else if (ftype === 'range') {
            const lo = w.value[0];
            const hi = w.value[1];
            // Nor does a range at its full extent.
            if (present(w.start) && present(w.end) && lo <= w.start && hi >= w.end)
                continue;
            for (let i = 0; i < n_rows; i++) {
                const x = at(col[i], spec.unit);
                if (active[i] && !(present(x) && x >= lo && x <= hi))
                    active[i] = false;
            }
        }
    }
    return active;
}
// The served app's row mask (_dash_frame_filter_mask, which passes the
// widgets' columns, specs and values as the saved page holds them): a
// text column comes as its distinct texts (texts[name]) and each row's
// place among them in orig[name] (-1 for a missing value, null), and the
// rows go back as 1 (kept) and 0, a typed array, so that 100,000 rows
// cross in one buffer each way, not one value at a time.  The page itself
// calls dash_filter_mask.
function dash_filter_mask_bits(orig, filter_specs, all_widgets, use, texts) {
    const cols = Object.fromEntries(Object.entries(orig));
    for (const k of Object.keys(texts || {})) {
        const t = texts[k], at = orig[k], col = new Array(at.length);
        for (let i = 0; i < at.length; i++) col[i] = at[i] < 0 ? null : t[at[i]];
        cols[k] = col;
    }
    const active = dash_filter_mask(cols, filter_specs, all_widgets, use);
    const out = new Uint8Array(active.length);
    for (let i = 0; i < active.length; i++) if (active[i]) out[i] = 1;
    return out;
}
"""

# The saved page's button: mask the snapshot as the filters do, write the
# rows that pass.
_DASH_CSV_SAVED_JS = _DASH_FILTER_MASK_JS + _DASH_CSV_JS + """
const meta = JSON.parse(meta_json);
const orig = orig_source.data;
const active = dash_filter_mask(orig, JSON.parse(filter_specs_json), all_widgets);
const rows = [];
for (let i = 0; i < active.length; i++) if (active[i]) rows.push(i);
dash_csv_download(dash_csv_text(orig, text_source.data, rows, meta), meta.filename);
"""

_FILTER_JS = (_DASH_FILTER_MASK_JS + """
// Bokeh 3.x serialises Python dicts as JavaScript Map objects, not plain {}.
// All structured args (orig_data, filter_specs, kpi_config) are therefore
// passed as JSON strings and parsed here to avoid Map-vs-object mismatches.
const orig        = orig_source.data;
const filter_specs = JSON.parse(filter_specs_json);
const kpi_config  = JSON.parse(kpi_config_json);

const n_rows = orig[Object.keys(orig)[0]].length;
const active = dash_filter_mask(orig, filter_specs, all_widgets);

// Build new data arrays containing only active rows from the primary source.
// This snapshot is used for KPI value updates and for the primary `source`
// fallback path (a source render() registered under no graph's name).
// WP-31 H2f: the Reset filters button writes every widget under this hold
// and then runs one filter callback itself, so a widget's own run waits.
if (globalThis.__dash_filter_hold) { return; }
const new_data = {};
const cols = Object.keys(orig);
for (const col of cols) { dash_own_col(new_data, col); }
for (let i = 0; i < n_rows; i++) {
    if (active[i]) {
        for (const col of cols) { new_data[col].push(orig[col][i]); }
    }
}

// Replace source data in ALL non-excluded graph sources, using each source's
// own per-source original snapshot so that unlinked graphs with different
// column schemas are not corrupted when a single new_data payload is broadcast
// to all sources.  The active[] row-mask is computed from the primary source
// above.  Sources do NOT share a row universe -- a by() graph has one
// source per facet and a qualified graph a pre-filtered one -- so the mask
// applies correctly to every source regardless of column differences.
const _srcs = all_graph_sources;
const _srcs_orig = all_graph_sources_orig;
// A column as an OWN property, whatever its name.  A variable is a
// Stata name, and `__proto__' is one: `o[col] = []' set the object's
// prototype instead of adding the column, and the column was lost --
// a line on such a variable lost its x at the first move (WP-27).  Declared
// here, and hoisted, so a test running this loop alone has it.
function dash_own_col(o, col) {
    Object.defineProperty(o, col, {value: [], writable: true,
                                   enumerable: true, configurable: true});
}

// connect() and cmissing() after a move (WP-30 P1.8a): the kept rows of a
// line, in join order, rebuilt into the vertices twoway draws -- as the
// build's _dash_join_glyph draws every row.  spec is {x, y, style, cmiss}
// as _dash_join_glyph recorded it; a JSON null in x or y is NaN (a JSON
// snapshot holds a missing value as null, and null * k + b is a finite
// 0), so a cmissing(n) break stays a break.  Every column is rebuilt:
// x from each vertex's x row, y from its y row, every other column from
// its row when the vertex is an observation and null otherwise (a
// stair's corner, an ascending break), so a synthetic vertex never
// enters a keep set, a brush or a KPI.  Column names are read as keys
// only.  Hoisted, so a test can run it alone.
// The twin of _dash_bar_span (WP-47 basic:PT-11): nd's centre and width
// columns (spec.c, spec.w) from the rows spec.ids lists in their order
// (spec.xs, spec.ys their values, null for missing) that keep (a Set of
// row identities) holds.  spanning: a kept row's bar runs from its x to
// the next kept row's x; none for the last, a missing x or y, or a next
// x missing.  obs: centred on its x, (max - min) / (n - 1) wide over the
// kept rows with both.  NaN draws no bar.
function dash_bar_span(nd, spec, rowId, keep) {
    const ids = spec.ids || [], xs = spec.xs || [], ys = spec.ys || [];
    const fin = (v) => v !== null && v !== undefined && isFinite(v);
    const seq = [];
    for (let i = 0; i < ids.length; i++) if (keep.has(ids[i])) seq.push(i);
    const C = new Map(), W = new Map();
    if (spec.mode === "obs") {
        let lo = Infinity, hi = -Infinity, k = 0;
        for (const i of seq) {
            if (fin(xs[i]) && fin(ys[i])) {
                k++; if (xs[i] < lo) lo = xs[i]; if (xs[i] > hi) hi = xs[i];
            }
        }
        if (k >= 2) for (const i of seq) {
            if (fin(xs[i]) && fin(ys[i])) { C.set(ids[i], xs[i]); W.set(ids[i], (hi - lo) / (k - 1)); }
        }
    } else {
        for (let j = 0; j + 1 < seq.length; j++) {
            const a = seq[j], b = seq[j + 1];
            if (fin(xs[a]) && fin(xs[b]) && fin(ys[a])) {
                C.set(ids[a], (xs[a] + xs[b]) / 2);
                W.set(ids[a], Math.abs(xs[b] - xs[a]));
            }
        }
    }
    const rid = nd[rowId] || [];
    nd[spec.c] = rid.map((r) => C.has(r) ? C.get(r) : NaN);
    nd[spec.w] = rid.map((r) => W.has(r) ? W.get(r) : NaN);
    return nd;
}
function dash_join_rebuild(nd, spec, rowId) {
    const xc = spec.x, yc = spec.y;
    const X = nd[xc] || [], Y = nd[yc] || [];
    const n = Math.min(X.length, Y.length);
    const xs = new Array(n), ys = new Array(n);
    for (let i = 0; i < n; i++) {
        xs[i] = (X[i] === null || X[i] === undefined) ? NaN : Number(X[i]);
        ys[i] = (Y[i] === null || Y[i] === undefined) ? NaN : Number(Y[i]);
    }
    return dash_join_columns(nd, xc, yc,
                             dash_join_line(xs, ys, spec.style, spec.cmiss, rowId));
}
// connect() and cmissing()'s line over its points (WP-30 P1.8a;
// dash_join_rebuild's after a move, and the build's first draw of every
// row through _dash_join_glyph, which carries every other column by own):
// for points xs, ys (numbers, NaN missing) in join order, the vertices
// twoway draws (dash_join_vertices) as x and y -- x from each vertex's x
// row, y from its y row, NaN at a break -- and own, the row every other
// column takes its value from at each vertex: the row of an observation
// that owns it (its x row and y row are one row; on a source with no row
// identity, rowId null, its y row), or -1 for a stair's corner or a break,
// where those columns hold null, so a synthetic vertex never enters a keep
// set, a brush or a KPI.  twoway measured: test/fixtures/connect_truth.json.
function dash_join_line(xs, ys, style, cmiss, rowId) {
    const v = dash_join_vertices(xs, ys, style, cmiss);
    const xi = v.xi, yi = v.yi, n = xi.length;
    const x = new Array(n), y = new Array(n), own = new Array(n);
    for (let k = 0; k < n; k++) {
        const a = xi[k], b = yi[k];
        x[k] = a >= 0 ? xs[a] : NaN;
        y[k] = b >= 0 ? ys[b] : NaN;
        own[k] = (rowId === null ? b >= 0 : (a >= 0 && a === b)) ? b : -1;
    }
    return {x: x, y: y, own: own};
}
// connect() and cmissing()'s vertices (WP-30 P1.8a; dash_join_line's
// vertex walk, after a move and on the build's first draw): for points
// xs, ys (numbers, NaN missing) in join order, the row each vertex takes
// its x from and the row it takes its y from, -1 in both for a break.  A
// row not finite in x or y is left out under cmissing "y" (bridged) and
// kept as itself under "n" (its own NaN breaks the line); between finite
// neighbours a, b ascending inserts a break where x drops, stairstep the
// corner (b, a) and stepstair (a, b); a style outside the five names is
// direct, and none joins as direct.
// twoway's connectstyles, measured: test/fixtures/connect_truth.json.
function dash_join_vertices(xs, ys, style, cmiss) {
    const st = ["direct", "ascending", "stairstep", "stepstair", "none"]
        .indexOf(style) >= 0 ? style : "direct";
    const cm = cmiss === "n" ? "n" : "y";
    const n = Math.min(xs.length, ys.length);
    const fin = new Array(n);
    for (let i = 0; i < n; i++) fin[i] = isFinite(xs[i]) && isFinite(ys[i]);
    const xi = [], yi = [];
    let prev = -1;
    for (let b = 0; b < n; b++) {
        if (cm !== "n" && !fin[b]) continue;
        const a = prev;
        prev = b;
        if (a >= 0 && fin[a] && fin[b]) {
            if (st === "ascending") {
                if (xs[b] < xs[a]) { xi.push(-1); yi.push(-1); }
            } else if (st === "stairstep") {
                xi.push(b); yi.push(a);
            } else if (st === "stepstair") {
                xi.push(a); yi.push(b);
            }
        }
        xi.push(b); yi.push(b);
    }
    return {xi: xi, yi: yi};
}
// A joined line's columns over its vertices (dash_join_rebuild's column
// loop): ln is dash_join_line's line; the x column (xc) is ln.x, the y
// column (yc) ln.y, and every other column of nd takes the value of the
// row ln.own names at each vertex, null where it names none.
function dash_join_columns(nd, xc, yc, ln) {
    const out = {};
    const own = ln.own, n = own.length;
    for (const col of Object.keys(nd)) {
        dash_own_col(out, col);
        const o = out[col];
        if (col === xc || col === yc) {
            const s = col === xc ? ln.x : ln.y;
            for (let k = 0; k < n; k++) o.push(s[k]);
        } else {
            const v = nd[col];
            for (let k = 0; k < n; k++) { const r = own[k]; o.push(r >= 0 ? v[r] : null); }
        }
    }
    return out;
}

// An area's or rarea's fill after a move (WP-31 H1, DECISIONS A23):
// dash_fill_rebuild over the kept rows, as the build draws every row.
// od is the copy as built (each drawn row's own vertex carries its row
// id; a corner or a zero-height vertex carries none); spec is
// _dash_fill_join's record: every row's id in join order (spec.order) and
// the x of each row not drawn (spec.miss), the connect() style and
// cmissing().  The kept rows, in join order, are joined again: x from
// each vertex's x row, spec.ycols from its y row or, at a zero-height
// vertex, the spec.pin column; every other column from its row where an
// observation owns the vertex, else null.  Hoisted.
function dash_fill_vertices(xfin, ok, style, cmiss) {
    const ox = [], oy = [], oc = [];
    let gap = false, prev = -1, pending = null;
    const emit = (a, b) => {
        if (gap && ox.length) { ox.push(ox[ox.length - 1], a); oy.push(oy[oy.length - 1], b); oc.push(true, true); }
        gap = false;
        ox.push(a); oy.push(b); oc.push(false);
    };
    for (let b = 0; b < ok.length; b++) {
        if (prev >= 0) {
            const a = prev;
            if (style === "stairstep" && ok[a] && xfin[b]) {
                if (ok[b]) emit(b, a); else pending = [b, a];
            } else if (style === "stepstair" && ok[b] && xfin[a]) {
                emit(a, b);
            }
        }
        if (ok[b]) {
            if (pending !== null) { emit(pending[0], pending[1]); pending = null; }
            emit(b, b);
        } else if (cmiss === "n") {
            gap = true;
            pending = null;
        }
        prev = b;
    }
    return {xi: ox, yi: oy, col: oc};
}
function dash_fill_rebuild_kept(od, spec, rowId, keep) {
    const cols = Object.keys(od);
    const vid = od[rowId] || [];
    const at = new Map();
    for (let i = 0; i < vid.length; i++) {
        if (vid[i] !== null && vid[i] !== undefined && !at.has(vid[i])) at.set(vid[i], i);
    }
    const missx = new Map();
    for (const m of (spec.miss || [])) missx.set(m[0], m[1] === null ? NaN : Number(m[1]));
    // The kept rows in join order: the vertex each drawn one owns, or -1.
    const rows = [], xs = [], ok = [];
    for (const id of (spec.order || [])) {
        if (!keep.has(id)) continue;
        if (at.has(id)) {
            const v = at.get(id);
            rows.push(v); ok.push(true);
            const xv = od[spec.x][v];
            xs.push((xv === null || xv === undefined) ? NaN : Number(xv));
        } else if (missx.has(id)) {
            rows.push(-1); ok.push(false); xs.push(missx.get(id));
        }
    }
    return dash_fill_rebuild(od, cols, spec, rows, xs, ok).data;
}
// A filled layer (area, rarea, an outline of rarea) over its rows in join
// order (WP-31 C6; dash_fill_rebuild_kept's after a move, and the build's
// first draw of every row through _dash_fill_rebuild, map_area and
// map_rarea): xs the rows' x, ok whether each is present in x and every
// spec.ycols, rows[r] where row r's values are in od's columns (-1 for a
// row od does not hold).  The rows are joined by spec.style (stairstep,
// stepstair, else direct) and spec.cmiss (dash_fill_vertices; an x is
// present when it is a finite number) and cols are written over the
// vertices (dash_fill_columns): each vertex no row owns -- a corner, a
// zero-height one -- takes null in a column other than x and spec.ycols.
// Returns {data: the columns, own: per vertex the row whose own vertex it
// is, or -1 (dash_fill_owners), by which the build carries the columns it
// does not hand over}.  twoway measured: test/fixtures/area_cmissing_truth.json.
function dash_fill_rebuild(od, cols, spec, rows, xs, ok) {
    const xfin = xs.map(v => isFinite(v));
    const st = (spec.style === "stairstep" || spec.style === "stepstair") ? spec.style : "direct";
    const vt = dash_fill_vertices(xfin, ok, st, spec.cmiss === "n" ? "n" : "y");
    // rarea's outline under cmissing(n) (WP-37 DG-5, spec.brk): the
    // zero-height pairs are breaks, NaN in spec.ycols, not the pin.
    return {data: dash_fill_columns(od, cols, spec.x, xs, rows, vt,
                                    spec.ycols || [], spec.pin, spec.brk === true),
            own: dash_fill_owners(vt)};
}
// A filled layer's owners (WP-31 C6; dash_fill_columns' after a move, and
// dash_fill_rebuild's for the build's _dash_fill_rebuild, which carries
// the columns it keeps by them): per vertex of vt, dash_fill_vertices'
// {xi, yi, col}, the joined row whose own vertex it is -- an observation
// owns a vertex whose x row and y row are one row and that is not
// zero-height -- or -1 for a stair's corner or a zero-height vertex.
// twoway measured: test/fixtures/area_cmissing_truth.json.
function dash_fill_owners(vt) {
    const xi = vt.xi, yi = vt.yi, zc = vt.col, n = xi.length, own = new Array(n);
    for (let k = 0; k < n; k++) own[k] = (xi[k] === yi[k] && !zc[k]) ? yi[k] : -1;
    return own;
}
// A filled layer's columns over its vertices (WP-31 C6; the column loop of
// dash_fill_rebuild, after a move and on the build's first draw):
// vt is dash_fill_vertices' {xi, yi, col} over the joined rows, rows[r]
// the row r's values are at in od's columns (-1 for a row od does not
// hold), xs the joined rows' x.  The x column (xc) takes each vertex's x
// row's x; each column of yc its y row's value or, at a zero-height
// vertex (col), the pin column's (NaN under brk); every other column of
// cols its row's value where an observation owns the vertex
// (dash_fill_owners), null elsewhere.  twoway measured:
// test/fixtures/area_cmissing_truth.json.
function dash_fill_columns(od, cols, xc, xs, rows, vt, yc, pin, brk) {
    const out = {};
    // Each column's kind is read once, not at each vertex (ARCH-4 5a: the
    // build runs this over every row).
    const xi = vt.xi, yi = vt.yi, zc = vt.col, n = xi.length, pv = od[pin];
    let own = null;
    for (const c of cols) {
        dash_own_col(out, c);
        const o = out[c], src = od[c];
        if (c === xc) {
            for (let k = 0; k < n; k++) o.push(xs[xi[k]]);
        } else if (yc.indexOf(c) >= 0) {
            for (let k = 0; k < n; k++) {
                o.push(zc[k] ? (brk ? NaN : pv[rows[yi[k]]]) : src[rows[yi[k]]]);
            }
        } else {
            if (own === null) own = dash_fill_owners(vt);
            for (let k = 0; k < n; k++) { const r = own[k]; o.push(r >= 0 ? src[rows[r]] : null); }
        }
    }
    return out;
}

// rarea's rows that miss one bound after a move (WP-47 PIC-17), the twin
// of _dash_rarea_one_bound over the kept rows nd (join order): each row
// spec.raw names takes its own values back, then the span from the first
// to the last kept row with x and spec.y1 is drawn, a missing bound on the
// straight line between that bound's neighbours, y1's end points standing
// in for a y2 the span's ends lack; every other row is left out.  Hoisted.
function dash_rarea_bound_kept(nd, spec, rowId) {
    const num = (v) => (v === null || v === undefined) ? NaN : Number(v);
    const raw = new Map();
    for (const r of (spec.raw || [])) raw.set(r[0], r);
    const ids = nd[rowId] || [];
    const n = ids.length;
    const x = [], y1 = [], y2 = [];
    for (let i = 0; i < n; i++) {
        const r = raw.get(ids[i]);
        x.push(num(nd[spec.x][i]));
        y1.push(r ? num(r[1]) : num(nd[spec.y1][i]));
        y2.push(r ? num(r[2]) : num(nd[spec.y2][i]));
    }
    const keep = new Array(n).fill(false);
    const oc = {};
    const h1 = [];
    for (let i = 0; i < n; i++) if (isFinite(x[i]) && isFinite(y1[i])) h1.push(i);
    if (h1.length) {
        const a = h1[0], b = h1[h1.length - 1];
        const h2 = [];
        for (let i = a; i <= b; i++) {
            keep[i] = isFinite(x[i]) && (isFinite(y1[i]) || isFinite(y2[i]));
            if (isFinite(x[i]) && isFinite(y2[i])) h2.push(i);
        }
        const c1 = h1.map(i => [i, x[i], y1[i]]);
        const c2 = h2.map(i => [i, x[i], y2[i]]);
        if (!h2.length || h2[0] !== a) c2.unshift([a, x[a], y1[a]]);
        if (!h2.length || h2[h2.length - 1] !== b) c2.push([b, x[b], y1[b]]);
        for (const [yb, ch] of [[y1, c1], [y2, c2]]) {
            let j = 0;
            for (let i = 0; i < n; i++) {
                while (j < ch.length && ch[j][0] < i) j++;
                if (!keep[i] || isFinite(yb[i])) continue;
                if (j < ch.length && ch[j][0] === i) { yb[i] = ch[j][2]; continue; }
                const p = ch[j - 1], q = ch[j];
                yb[i] = (q[1] === p[1]) ? p[2] : p[2] + (x[i] - p[1]) * (q[2] - p[2]) / (q[1] - p[1]);
            }
        }
        // D80 batch 6 (spec.oc): each bound's outline over its own chain,
        // the chain's point before a row it has none at.
        if (spec.oc) {
            for (let b = 0; b < 2; b++) {
                const ch = b ? c2 : c1, ox = new Array(n).fill(NaN), oy = new Array(n).fill(NaN);
                const at = new Map();
                for (const p of ch) if (!at.has(p[0])) at.set(p[0], p);
                let last = null;
                for (let i = 0; i < n; i++) {
                    if (!keep[i]) continue;
                    if (at.has(i)) last = at.get(i);
                    if (last) { ox[i] = last[1]; oy[i] = last[2]; }
                }
                oc[spec.oc[2 * b]] = ox; oc[spec.oc[2 * b + 1]] = oy;
            }
        }
    }
    const out = {};
    for (const c of Object.keys(nd)) {
        dash_own_col(out, c);
        const src = c === spec.y1 ? y1 : (c === spec.y2 ? y2
            : (Object.prototype.hasOwnProperty.call(oc, c) ? oc[c] : nd[c]));
        for (let i = 0; i < n; i++) if (keep[i]) out[c].push(src[i]);
    }
    return out;
}

// rarea's stairs under cmissing(y) after a move (D80 batch 6),
// dash_rarea_stairs_columns over the kept rows: spec.rows holds every row
// in join order as [id, x, y1, y2] (null for missing); the kept ones are
// merged again into one VArea's vertices, each bound stepped through its
// own rows (dash_fill_vertices), y2 over the span of rows with x and y1.
// od is the copy as built; each column of it is rebuilt: x, spec.y1,
// spec.y2 and spec.oc (each bound's outline over its own chain) from the
// merge, every other column from the row whose own vertex it is (found in
// od by its row id), else null.
// spec.clip (D80 batch 12): the outline is aligned inside, so a stepstair
// corner before y1's first row strokes nothing (dash_rarea_stairs' clip).
// Hoisted.
function dash_rarea_chain_at(ch, g, xg) {
    let j = 0;
    while (j < ch.length && ch[j][0] < g) j++;
    const p = ch[j - 1], q = ch[j];
    return (q[1] === p[1]) ? p[2] : p[2] + (xg - p[1]) * (q[2] - p[2]) / (q[1] - p[1]);
}
function dash_rarea_stairs(x, y1, y2, style, clip) {
    const n = Math.min(x.length, y1.length, y2.length);
    const xf = [], ok1 = [], ok2 = [];
    for (let i = 0; i < n; i++) {
        xf.push(isFinite(x[i])); ok1.push(xf[i] && isFinite(y1[i])); ok2.push(xf[i] && isFinite(y2[i]));
    }
    const res = {x: [], y1: [], y2: [], o: [[], [], [], []], owner: []};
    let s = -1, e = -1;
    for (let i = 0; i < n; i++) if (ok1[i]) { if (s < 0) s = i; e = i; }
    if (s < 0) return res;
    const va = dash_fill_vertices(xf, ok1, style, "y");
    const A = va.xi.map((a, k) => [a, x[a], y1[va.yi[k]], a === va.yi[k] ? a : -1]);
    const vb = dash_fill_vertices(xf.slice(s, e + 1), ok2.slice(s, e + 1), style, "y");
    let B = vb.xi.map((a, k) => [a + s, x[a + s], y2[vb.yi[k] + s], a === vb.yi[k] ? a + s : -1]);
    if (style === "stairstep") {
        let t = -1;
        for (let i = s; i <= e; i++) if (ok2[i]) t = i;
        if (t >= 0 && t < e && xf[t + 1]) B.push([t + 1, x[t + 1], y2[t], -1]);
    }
    const pre = !B.length || B[0][0] !== s || A[0][0] < s;
    if (pre) B = [[s, x[s], y1[s], -1]].concat(B);
    const AL = A[A.length - 1];
    if (B[B.length - 1][0] !== AL[0]) B.push([AL[0], AL[1], AL[2], -1]);
    const ag = new Map(), bg = new Map();
    A.forEach((v, k) => { if (!ag.has(v[0])) ag.set(v[0], []); ag.get(v[0]).push(k); });
    B.forEach((v, k) => { if (!bg.has(v[0])) bg.set(v[0], []); bg.get(v[0]).push(k); });
    const b0 = B[0][0];
    const groups = Array.from(new Set([...ag.keys(), ...bg.keys()])).sort((p, q) => p - q);
    let la = null, lb = null;
    for (const g of groups) {
        const ka = ag.get(g) || [], kb = bg.get(g) || [];
        let av = ka.length ? ka.map(k => A[k][2]) : [dash_rarea_chain_at(A, g, x[g])];
        let bv = kb.length ? kb.map(k => B[k][2])
            : (g < b0 ? av.slice() : [dash_rarea_chain_at(B, g, x[g])]);
        const m = Math.max(av.length, bv.length);
        const front = g === s && pre && av.length < m;
        const shift = front ? m - av.length : 0;
        if (av.length < m) {
            const fill = new Array(m - av.length).fill(front ? av[0] : av[av.length - 1]);
            av = front ? fill.concat(av) : av.concat(fill);
        }
        if (bv.length < m) bv = bv.concat(new Array(m - bv.length).fill(bv[bv.length - 1]));
        let own = -1;
        for (let j = 0; j < ka.length; j++) if (A[ka[j]][3] === g) { own = j + shift; break; }
        if (own < 0) for (let j = 0; j < kb.length; j++) if (B[kb[j]][3] === g) { own = j; break; }
        for (let k = 0; k < m; k++) {
            res.x.push(x[g]); res.y1.push(av[k]); res.y2.push(bv[k]);
            res.owner.push(k === own ? g : -1);
            // D80 batch 12: under clip a corner before y1's first row
            // (a spike of no area) repeats y1's first own point.
            const pa = ka.length ? ((clip && g < s) ? [x[s], y1[s]] : [x[g], av[k]]) : la;
            const pb = kb.length ? [x[g], bv[k]] : (g < b0 ? [B[0][1], B[0][2]] : lb);
            res.o[0].push(pa[0]); res.o[1].push(pa[1]); res.o[2].push(pb[0]); res.o[3].push(pb[1]);
        }
        if (ka.length) la = (clip && g < s) ? [x[s], y1[s]] : [x[g], av[av.length - 1]];
        if (kb.length) lb = [x[g], bv[bv.length - 1]];
    }
    return res;
}
function dash_rarea_stairs_kept(od, spec, rowId, keep) {
    const num = (v) => (v === null || v === undefined) ? NaN : Number(v);
    const vid = od[rowId] || [];
    const at = new Map();
    for (let i = 0; i < vid.length; i++) {
        if (vid[i] !== null && vid[i] !== undefined && !at.has(vid[i])) at.set(vid[i], i);
    }
    const ids = [], rows = [], xs = [], a = [], b = [];
    for (const r of (spec.rows || [])) {
        if (!keep.has(r[0])) continue;
        ids.push(r[0]); rows.push(at.has(r[0]) ? at.get(r[0]) : -1);
        xs.push(num(r[1])); a.push(num(r[2])); b.push(num(r[3]));
    }
    return dash_rarea_stairs_columns(od, spec, rowId, ids, rows, xs, a, b);
}
// rarea's stairs under cmissing(y) over its rows in join order (D80 batch
// 6; dash_rarea_stairs_kept's after a move, and the build's first draw of
// every row through _dash_rarea_stairs_columns, map_rarea): ids[r] row r's
// identity, rows[r] where its values are in od's columns (-1 for a row od
// does not hold), xs, a, b its x, y1 and y2 (NaN for missing).  The rows
// are merged into one VArea's vertices by spec.style and spec.clip
// (dash_rarea_stairs) and each column of od is written over them: x,
// spec.y1, spec.y2 and spec.oc from the merge, the row identity column
// (rowId) the identity of the row whose own vertex it is, every other
// column that row's value, null at a vertex no row owns.  twoway measured:
// test/fixtures/rarea_gap_truth.json G12, G19, S01-S14.
function dash_rarea_stairs_columns(od, spec, rowId, ids, rows, xs, a, b) {
    const st = spec.style === "stepstair" ? "stepstair" : "stairstep";
    const res = dash_rarea_stairs(xs, a, b, st, !!spec.clip);
    const oc = spec.oc || [];
    const out = {};
    for (const c of Object.keys(od)) {
        dash_own_col(out, c);
        const o = out[c], src = od[c];
        const k = oc.indexOf(c);
        for (let v = 0; v < res.x.length; v++) {
            const w = res.owner[v];
            if (c === spec.x) o.push(res.x[v]);
            else if (c === spec.y1) o.push(res.y1[v]);
            else if (c === spec.y2) o.push(res.y2[v]);
            else if (k >= 0) o.push(res.o[k][v]);
            else if (c === rowId) o.push(w >= 0 ? ids[w] : null);
            else o.push(w >= 0 && rows[w] >= 0 ? src[rows[w]] : null);
        }
    }
    return out;
}

// The zero-height pairs of a split area (a null row id; spec.repin) after
// the axis finish refilled its default base: each spec.ycols column takes the
// spec.pin column's value there again, as _dash_finish_auto_bases keeps
// the build's _dash_base_pin rows.  Hoisted.
function dash_fill_repin(src, spec, rowId) {
    const d = src.data, has = (c) => Object.prototype.hasOwnProperty.call(d, c);
    // Only a layer whose default base the finish refills (map_area): a
    // rarea's stair corners also carry no row id.
    if (!spec.repin || !has(rowId) || !has(spec.pin)) return;
    const rid = d[rowId], pv = d[spec.pin];
    let changed = false;
    for (const c of (spec.ycols || [])) {
        if (c === spec.pin || !has(c)) continue;
        const col = d[c];
        for (let i = 0; i < rid.length; i++) {
            if ((rid[i] === null || rid[i] === undefined) && col[i] !== pv[i]) { col[i] = pv[i]; changed = true; }
        }
    }
    if (changed) src.change.emit();
}

const ROW_ID = __DASH_ROW_ID__;

// The set of row identities that survived every active filter, taken from
// the PRIMARY snapshot.  Masking on identity rather than on position is what
// makes a shorter source -- a by() facet, or a qualified graph -- mask
// correctly; `active[i]` for such a source used to mean the primary's row i,
// a different observation entirely.
const _primary_ids = orig[ROW_ID];
const _active_ids = new Set();
if (_primary_ids) {
    for (let i = 0; i < _primary_ids.length; i++) {
        if (active[i]) _active_ids.add(_primary_ids[i]);
    }
}

// GAPS2 E2: a per-target mask/id-set/data, memoised by its "use" list --
// the indices of the filters that apply to that ONE target -- so every
// graph, link group, aggregate, derived layer and KPI is masked by
// exactly the filters whose exclude() does not name it, on every move,
// whichever widget triggered it.  `use === null/undefined` (an older
// caller, or the primary fallback) means every filter, and reuses `active`
// itself rather than recomputing it.
const _dash_use_key = (use) => JSON.stringify(
    (use === undefined || use === null) ? null : use);
const _mask_cache = {[_dash_use_key(null)]: active};
function dash_mask_for(use) {
    const key = _dash_use_key(use);
    if (!(key in _mask_cache)) {
        _mask_cache[key] = dash_filter_mask(
            orig, filter_specs, all_widgets, (use === undefined) ? null : use);
    }
    return _mask_cache[key];
}
const _ids_cache = {[_dash_use_key(null)]: _active_ids};
function dash_ids_for(use) {
    const key = _dash_use_key(use);
    if (!(key in _ids_cache)) {
        const m = dash_mask_for(use);
        const s = new Set();
        if (_primary_ids) {
            for (let i = 0; i < _primary_ids.length; i++) {
                if (m[i]) s.add(_primary_ids[i]);
            }
        }
        _ids_cache[key] = s;
    }
    return _ids_cache[key];
}
function dash_masked_data(mask) {
    const nd = {};
    for (const col of cols) { dash_own_col(nd, col); }
    for (let i = 0; i < mask.length; i++) {
        if (mask[i]) { for (const col of cols) { nd[col].push(orig[col][i]); } }
    }
    return nd;
}
const _data_cache = {[_dash_use_key(null)]: new_data};
function dash_data_for(use) {
    const key = _dash_use_key(use);
    if (!(key in _data_cache)) {
        _data_cache[key] = dash_masked_data(dash_mask_for(use));
    }
    return _data_cache[key];
}
// A per-source "use": which filters apply to it, parallel to
// all_graph_sources; `typeof' because an older caller (a hand-built
// test's args) may pass none, meaning every filter applies to every
// source, as before this section.
const _graph_use = (typeof graph_use_json !== "undefined")
    ? JSON.parse(graph_use_json) : _srcs.map(() => null);

// Row identities each source kept, so a CDSView over it can be rebuilt.
const _kept_ids_by_src = [];

for (let _si = 0; _si < _srcs.length; _si++) {
    // This source's own snapshot — preserves its unique column set.
    const _orig_i = _srcs_orig[_si].data;
    const _cols_i = Object.keys(_orig_i);
    const _n_i    = _cols_i.length > 0 ? _orig_i[_cols_i[0]].length : 0;
    const _ids_i  = _orig_i[ROW_ID];
    const _nd_i   = {};
    const _kept_i = [];
    for (const col of _cols_i) { dash_own_col(_nd_i, col); }
    // This source's OWN mask -- the filters that apply to it, not every
    // widget (GAPS2 E2) -- by row identity; positional only when a source
    // predates the row identity, so an older spec still filters as it did.
    const _keep_ids = _ids_i ? dash_ids_for(_graph_use[_si]) : null;
    for (let i = 0; i < _n_i; i++) {
        const keep = _keep_ids
            ? _keep_ids.has(_ids_i[i])
            : (i < active.length && active[i]);
        if (keep) {
            for (const col of _cols_i) { _nd_i[col].push(_orig_i[col][i]); }
            if (_ids_i) _kept_i.push(_ids_i[i]);
        }
    }
    _kept_ids_by_src.push(_kept_i);
    _srcs[_si].data = _nd_i;
    _srcs[_si].selected.indices = [];
    _srcs[_si].change.emit();
}

// A linked by() graph draws its panels as CDSViews over ONE shared source,
// with a BooleanFilter built at render time and sized to the unfiltered
// frame.  Replacing the source's data above leaves those booleans the wrong
// length, so every panel would mask the wrong rows.  Rebuild each one
// against the rows its source actually kept.
for (const vf of (view_filters || [])) {
    const _si = vf.src_index;
    if (_si === undefined || _si === null) continue;
    const kept = _kept_ids_by_src[_si] || [];
    const member = new Set(vf.member_ids || []);
    vf.filter.booleans = kept.map(id => member.has(id));
    vf.filter.change.emit();
}

// A layer that draws from a copy its mapper built -- a line in its join order, an
// area, a bar, a spike, a range or paired-coordinate layer, a scatter
// without its missing values, a layer's own marker labels -- holds its rows
// in the order it draws them, each with its row identity.  The move keeps
// the rows of that copy that survived every filter, in that order, so a
// line and an area keep their join order (WP-29 P0.1).  These copies were
// in no list this script wrote, so each of those layers stayed as it was
// drawn while the scatter beside it followed the move (BUGS.md, measured
// 24sep2026 under node).  `typeof' because an older caller passes no such
// argument.
const _dsrcs = (typeof derived_sources !== "undefined" && derived_sources)
    ? derived_sources : [];
const _dsrcs_orig = (typeof derived_sources_orig !== "undefined" &&
                     derived_sources_orig) ? derived_sources_orig : [];
// Parallel to _dsrcs: which filters apply to each derived copy (GAPS2 E2).
const _derived_use = (typeof derived_use_json !== "undefined")
    ? JSON.parse(derived_use_json) : _dsrcs.map(() => null);
// Parallel to _dsrcs: each copy's connect()/cmissing() spec, or null
// (WP-30 P1.8a); absent on a page that draws neither.
const _djoin = (typeof derived_join_json !== "undefined")
    ? JSON.parse(derived_join_json) : _dsrcs.map(() => null);
if (_primary_ids) {
    for (let _di = 0; _di < _dsrcs.length && _di < _dsrcs_orig.length; _di++) {
        const _od = _dsrcs_orig[_di].data;
        const _did = _od[ROW_ID];
        if (!_did) continue;
        const _dc = Object.keys(_od);
        const _nd = {};
        for (const col of _dc) { dash_own_col(_nd, col); }
        // This layer's OWN mask, by the filters that apply to it (GAPS2 E2).
        const _dkeep_ids = dash_ids_for(_derived_use[_di]);
        for (let i = 0; i < _did.length; i++) {
            if (!_dkeep_ids.has(_did[i])) continue;
            for (const col of _dc) { _nd[col].push(_od[col][i]); }
        }
        // A line drawn by connect() or cmissing(n): its breaks and stairs
        // rebuilt from the kept rows (WP-30 P1.8a).
        const _jn = _djoin[_di];
        if (_jn && _jn.kind === "span") {
            // bartype(spanning)/bartype(obs) (WP-47 basic:PT-11): the
            // widths from the kept rows (dash_bar_span).
            dash_bar_span(_nd, _jn, ROW_ID, _dkeep_ids);
            _dsrcs[_di].data = _nd;
        } else if (_jn && _jn.kind === "area") {
            // A filled layer split under cmissing(n) (WP-31 H1).
            _dsrcs[_di].data = dash_fill_rebuild_kept(_od, _jn, ROW_ID, _dkeep_ids);
        } else if (_jn && _jn.kind === "rarea") {
            // rarea's rows missing one bound (WP-47 PIC-17).
            _dsrcs[_di].data = dash_rarea_bound_kept(_nd, _jn, ROW_ID);
        } else if (_jn && _jn.kind === "rarea_stairs") {
            // rarea's stairs, each bound through its own rows (D80 batch 6).
            _dsrcs[_di].data = dash_rarea_stairs_kept(_od, _jn, ROW_ID, _dkeep_ids);
        } else if (_jn && (_jn.x in _nd) && (_jn.y in _nd)) {
            _dsrcs[_di].data = dash_join_rebuild(_nd, _jn, ROW_ID);
        } else {
            _dsrcs[_di].data = _nd;
        }
        _dsrcs[_di].selected.indices = [];
        _dsrcs[_di].change.emit();
    }
}
// Weighted markers sized from the rows each source now holds (WP-31 H1,
// DECISIONS A23), as the served app's _dash_rescale_wsizes does.
for (const _ws of [..._srcs, ..._dsrcs]) dash_rescale_wsizes(_ws);
// A by() panel a move leaves without rows is hidden, and shown again when
// rows return (WP-31 D10); the grid keeps its cell.  The pairs are index
// pairs into by_panel_figs and by_panel_sources, never names.
if (typeof by_panels_json !== "undefined" && by_panels_json)
    dash_panels_visibility(JSON.parse(by_panels_json), by_panel_sources,
                           by_panel_figs);
// Also update the primary `source', when it is no graph's source at all.
// render() puts every graph's source in all_graph_sources, written above, or,
// when an exclude() names the graph (or the by() graph a panel belongs to),
// in excluded_sources, and a source an exclude() protects is never written.
// The primary is the first source render() registered -- the first graph's,
// the link group's when there is one, a later one when the first graph is an
// unlinked by() graph, whose own source gives way to its panels' -- so this
// fallback used to write the whole dataset's filtered rows into an excluded
// graph whenever its source held that place: measured 23sep2026, exclude(g1)
// took g1 from 74 rows to 22 on the saved page while the served app left it
// at 74 (test_filter_exclude.py).
if (!_srcs.includes(source) && !(excluded_sources || []).includes(source)) {
    source.data = new_data;
    source.selected.indices = [];
    source.change.emit();
}

// Update KPI card values by setting the Bokeh Div model's text property.
//
// WHY NOT document.getElementById:
//   Bokeh 3.x stores the document JSON inside <script type="application/json">.
//   HTML entities (&lt; &gt;) in that block are NOT decoded by the browser
//   before JavaScript reads them, so the Div HTML is stored with literal
//   "&lt;div id=..." strings.  When Bokeh renders innerHTML those become
//   visible text, not DOM nodes — document.getElementById always returns null.
//
// WHY kpi_div.text works:
//   Assigning to a Bokeh model property from CustomJS triggers Bokeh's own
//   change-detection and re-renders the widget with fresh innerHTML, bypassing
//   the serialisation issue entirely.
// ---- KPI recompute, shared by the filter path and the brush path ----
//
// ONE function on purpose.  It carries Stata's percentile rule, the
// date-valued-statistic branch and the %9.0g general format, all of which
// have to agree with the build's first draw (_effective_kpi_fmt in Python).
// A second copy for the brush path would drift from this one, which is the
// failure test_kpi_values.py exists to catch.
//
// `data_obj' is a column->array map already restricted to the rows that
// should count: the filter path passes the rows that survived every widget,
// the brush path passes the rows the user selected.

function dash_apply_kpis(data_obj, kpi_config, kpi_divs, ROW_ID) {
    for (let ki = 0; ki < kpi_config.length; ki++) {
        const k      = kpi_config[ki];
        const kpi_div = kpi_divs[ki];
        if (!kpi_div) continue;

        const col = data_obj[k.varname];
        if (!col) continue;
        // WP-31 H2k: a weighted card's weights travel as their own column
        // beside its variable; without it the card cannot be recomputed.
        const wcol = k.wvar ? data_obj[k.wvar] : null;
        if (k.wvar && !wcol) continue;
        const wkind = wcol ? (k.wkind || '') : '';
        // A KPI with its own if/in qualifier is restricted to the rows that
        // qualifier selects, intersected with the rows the filters kept.  Without
        // this the card opens on the conditional value and silently becomes the
        // unconditional one the first time any widget moves.
        const qset = k.has_qual ? new Set(k.qual_ids || []) : null;
        const rids = data_obj[ROW_ID];
        // The statistic over the kept rows (dash_kpi_of), its text and the
        // complete Div HTML, assigned to the Bokeh model property: the
        // rules the build's first card is written by.
        const result = dash_kpi_of(col, wcol, qset, rids, k.stat, k.unitkind,
                                   wkind);
        kpi_div.text = dash_kpi_card(
            k, dash_kpi_text(result, k.fmt, k.datekind, k.storage));
    }
}

// GAPS2 E2: kpi_config.use is the indices of the filters that apply to
// EACH card, so a card excluded from one filter is still recomputed by
// the ones that do apply to it, grouped by "use" so a shared group of
// cards is recomputed once, not once per card.  A KPI helper elsewhere
// slices this script up to the first call below, so it is kept as a
// harmless statement (empty lists) rather than a comment quoting its own
// text, which would leave that slice ending mid-comment and swallow
// whatever followed it.
dash_apply_kpis(new_data, [], [], ROW_ID);  // superseded below
{
    const _kpi_groups = new Map();
    for (let _ki = 0; _ki < kpi_config.length; _ki++) {
        const _k = kpi_config[_ki];
        const _key = _dash_use_key(_k.use);
        if (!_kpi_groups.has(_key)) {
            _kpi_groups.set(_key, {use: _k.use, config: [], divs: []});
        }
        const _grp = _kpi_groups.get(_key);
        _grp.config.push(_k);
        _grp.divs.push(kpi_divs[_ki]);
    }
    for (const _grp of _kpi_groups.values()) {
        const _grp_data = dash_data_for(_grp.use);
        dash_apply_kpis(_grp_data, _grp.config, _grp.divs, ROW_ID);
    }
}

// --- Recompute aggregate plots (histogram, kdensity) ---
// STATA's percentile ([R] summarize), not numpy's: with i = n*p/100 the
// percentile is (x_(i)+x_(i+1))/2 for integer i and x_(ceil(i)) otherwise.
// The KDE bandwidth is derived from it (dash_kde_bandwidth, which the build
// runs too), so the first curve and the curve after a move coincide.  i is
// an integer when it is within a RELATIVE 1e-15 of one, as Stata's _pctile
// decides (measured, test/fixtures/kpi_pctile_truth.json).  `sorted` must
// be ascending.
function dash_pctl(sorted, p) { return dash_r_pctl(sorted, p); }
// Stata's percentile of n ascending values ([R] summarize): the order
// statistics it takes, [a, b] (0-based): x_a when a === b, else the mean
// of x_a and x_b (dash_pctl_of); null for no value.  i = n*p/100 counts
// as whole within a RELATIVE 1e-15 of one, as Stata's _pctile decides
// (measured on 1,643,898 cases, test/fixtures/kpi_pctile_truth.json).
function dash_pctl_at(n, p) {
let i, r, k, m;
if (n === 0) {
return null;
}
i = n * p / 100;
r = Math.floor(i + 0.5);
if (Math.abs(i - r) <= 1e-15 * Math.abs(i)) {
if (r >= n) {
return [n - 1, n - 1];
}
if (r <= 0) {
return [0, 0];
}
return [r - 1, r];
}
k = Math.ceil(i);
m = (n < (1 > k ? 1 : k) ? n : (1 > k ? 1 : k)) - 1;
return [m, m];
}
// The percentile from the order statistics dash_pctl_at names.
function dash_pctl_of(a, b, same) {
return same ? a : (a + b) / 2;
}
function dash_r_pctl(xs, p) {
const at = dash_pctl_at(xs.length, p);
if (at === null) {
return NaN;
}
return dash_pctl_of(xs[at[0]], xs[at[1]], at[0] === at[1]);
}
// Stata's WEIGHTED percentile ([R] summarize): with W_j the running sum of
// the weights of the sorted values and P = p/100 * W, the first j with
// W_j >= P gives x_j, or the mean of x_j and x_(j+1) when W_j == P exactly.
// The weighted KDE bandwidth's (dash_kde_bandwidth); with unit weights it
// is dash_pctl.  `sorted' and `w' are aligned and sorted by value.
function dash_wpctl(sorted, w, p) {
    const n = sorted.length;
    if (n === 0) return NaN;
    let total = 0;
    for (const v of w) total += v;
    if (!(total > 0)) return NaN;
    const P = total * p / 100;
    let cum = 0;
    for (let j = 0; j < n; j++) {
        cum += w[j];
        if (cum >= P - 1e-12 * Math.max(total, 1)) {
            if (Math.abs(cum - P) <= 1e-12 * Math.max(total, 1) && j + 1 < n) {
                return (sorted[j] + sorted[j + 1]) / 2;
            }
            return sorted[j];
        }
    }
    return sorted[n - 1];
}

// WP-31 H2k: summarize's weighted sums over a card's kept values and
// weights (unit weights when the card has none), the twin of
// DashRenderer._kpi_statistic: an aweight is scaled to sum to the
// observation count, so W is n for it and the weights' sum otherwise.
// Returns the count n, the weights' raw sum, W, the weighted mean and the
// weighted sums of the 2nd, 3rd and 4th powers of the deviations.
function dash_kpi_moments(vals, ws, kind) {
    const n = vals.length;
    let tot = 0;
    for (let i = 0; i < n; i++) tot += ws[i];
    const scale = kind === 'aweight' ? n / tot : 1;
    const bigW = kind === 'aweight' ? n : tot;
    let sx = 0;
    for (let i = 0; i < n; i++) sx += ws[i] * scale * vals[i];
    const mean = sx / bigW;
    let s2 = 0, s3 = 0, s4 = 0;
    for (let i = 0; i < n; i++) {
        const d = vals[i] - mean;
        const w = ws[i] * scale;
        s2 += w * d * d;
        s3 += w * d * d * d;
        s4 += w * d * d * d * d;
    }
    return {n: n, tot: tot, bigW: bigW, mean: mean, s2: s2, s3: s3, s4: s4};
}
// The one statistics rule (WP-52 SE-1, ruled 06dec2026): every statistic
// a card or a graph family's shape shows is computed here, over the kept
// values vals and their weights ws (unit weights when there are none; a
// string is kept for count and dcount alone).  Held to Stata's measured
// answers: collapse's where collapse has the statistic
// (test/fixtures/gbar_stats_truth.json), summarize's for the rest
// (kpi_weights_truth.json).  count is the rows kept, or the weights' sum
// under an fweight or a pweight; dcount the distinct values; sum the
// weighted sum, an aweight scaled to sum to the rows kept; rawsum the sum
// with no weight; percent the weights' sum, which the caller turns into a
// share; every other statistic missing over no rows; the moments through
// dash_kpi_moments; percentiles by Stata's rule, the weighted rule
// (dash_wpctl) when weighted; first and last the first and last kept
// value; sebinomial sqrt(p(1-p)/N) and sepoisson sqrt(round(total))/N, N
// the rows or an fweight's sum.  NaN where collapse refuses the weight (sd
// and semean under a pweight, sebinomial and sepoisson under an aweight
// or a pweight) and for a statistic it does not know.
function dash_stat_value(vals, ws, wkind, stat, weighted) {
    // Stata's answers on few rows: the count, distinct count and sum of
    // no rows are 0 and every other statistic is missing, and sd, var,
    // cv and skewness of one row are missing too.  This started at 0 and
    // printed "0" for all of them, where Stata and the served app print
    // "." (test_help_claims_4.py, scopes empty and one).
    let result = NaN;
    const _wsum = ws.reduce((a, b) => a + b, 0);
    // The N a standard error divides by: an fweight's sum, else the rows.
    const _bigN = wkind === 'fweight' ? _wsum : vals.length;
    if (stat === 'count') {
        result = (wkind === 'fweight' || wkind === 'pweight')
            ? _wsum : vals.length;
    } else if (stat === 'percent') {
        result = _wsum;
    } else if (stat === 'dcount') {
        result = new Set(vals.map(String)).size;
    } else if (stat === 'sum') {
        let _sum = 0;
        for (let i = 0; i < vals.length; i++) _sum += ws[i] * vals[i];
        result = (wkind === 'aweight' && _wsum)
            ? _sum * vals.length / _wsum : _sum;
    } else if (stat === 'rawsum') {
        let _sum = 0;
        for (let i = 0; i < vals.length; i++) _sum += vals[i];
        result = _sum;
    } else if (vals.length > 0) {
        const mo = dash_kpi_moments(vals, ws, wkind);
        // One row has no variance, unless an fweight makes it several
        // (measured: sd 0 for one row of fweight 2 and more).
        const _var = ((vals.length > 1 || wkind === 'fweight') && mo.bigW > 1)
            ? mo.s2 / (mo.bigW - 1) : NaN;
        const _sd = _var >= 0 ? Math.sqrt(_var) : NaN;
        const _m2 = mo.s2 / mo.bigW;
        const _count_se = (wkind === 'aweight' || wkind === 'pweight');
        if (stat === 'mean') {
            result = mo.mean;
        } else if (stat === 'min') {
            // Iterative reduction avoids RangeError: Maximum call stack
            // size exceeded that spread-based Math.min would hit on large arrays.
            result = vals.reduce((a, b) => a < b ? a : b, vals[0]);
        } else if (stat === 'max') {
            result = vals.reduce((a, b) => a > b ? a : b, vals[0]);
        } else if (stat === 'range') {
            result = vals.reduce((a, b) => a > b ? a : b, vals[0])
                     - vals.reduce((a, b) => a < b ? a : b, vals[0]);
        } else if (stat === 'first' || stat === 'firstnm') {
            result = vals[0];
        } else if (stat === 'last' || stat === 'lastnm') {
            result = vals[vals.length - 1];
        } else if (stat === 'sd') {
            result = wkind === 'pweight' ? NaN : _sd;
        } else if (stat === 'var') {
            result = _var;
        } else if (stat === 'cv') {
            result = mo.mean ? _sd / mo.mean : NaN;
        } else if (stat === 'semean') {
            // tabstat's se(mean), r(sd)/sqrt(r(N)).
            result = wkind === 'pweight' ? NaN : _sd / Math.sqrt(_bigN);
        } else if (stat === 'sepoisson') {
            // collapse rounds the total to a whole count first
            // (measured on nlsw88's wage).
            result = _count_se ? NaN
                : Math.sqrt(Math.round(mo.mean * _bigN)) / _bigN;
        } else if (stat === 'sebinomial') {
            result = (_count_se || vals.some(v => v !== 0 && v !== 1))
                ? NaN : Math.sqrt(mo.mean * (1 - mo.mean) / _bigN);
        } else if (stat === 'skewness' && vals.length > 1) {
            // Stata's biased m3 / m2^1.5, matching the Python side.
            result = _m2 > 0 ? (mo.s3 / mo.bigW) / Math.pow(_m2, 1.5) : NaN;
        } else if (stat === 'kurtosis' && vals.length > 1) {
            // Stata's m4 / m2^2, summarize, detail's r(kurtosis).
            result = _m2 > 0 ? (mo.s4 / mo.bigW) / (_m2 * _m2) : NaN;
        } else {
            // median, p50, p25, p75 and any other pNN.  dash_pctl is
            // STATA's percentile rule, the one the build's first draw
            // calls too -- p25/p75 used to have no branch at all
            // here and fell through to result = 0 on the first filter move,
            // and a rule that merely looked reasonable would disagree with
            // the initial render.  A weighted card sorts its pairs and
            // takes the weighted rule, dash_wpctl (WP-31 H2k).
            const ord = vals.map((v, i) => i);
            ord.sort((a, b) => vals[a] - vals[b] || a - b);
            const s = ord.map(i => vals[i]);
            const sw = ord.map(i => ws[i]);
            const pc = weighted ? (p => dash_wpctl(s, sw, p))
                            : (p => dash_pctl(s, p));
            if (stat === 'median') {
                result = pc(50);
            } else if (stat === 'iqr') {
                result = pc(75) - pc(25);
            } else {
                const mp = /^p(\\d{1,2}(?:\\.\\d+)?)$/.exec(stat);
                if (mp) result = pc(parseFloat(mp[1]));
            }
        }
    }

    return result;
}
// A card's statistic (WP-31 H2k): dash_stat_value, the one rule, held to
// collapse's answers (WP-52 SE-1; the maintainer's ruling of 06dec2026).
// Under an aweight the sum is collapse's, weights scaled to sum to the
// rows kept, where summarize's r(sum) is weight times value under the raw
// weights (measured, gbar_stats_truth.json).
function dash_kpi_value(vals, ws, wkind, stat, weighted) {
    return dash_stat_value(vals, ws, wkind, stat, weighted);
}

// (Below dash_kpi_value, so the brush callback's slice from dash_pctl
// carries the card's rules too.)
// A card's statistic over a column (WP-31 H2k): the values kept, pair by
// pair with their weights (dash_kpi_kept), then dash_kpi_value.  The
// build's DashRenderer._kpi_statistic calls it (ARCH-4 option B).
function dash_kpi_of(col, wcol, qset, rids, stat, unitkind, wkind) {
    const [vals, ws] = dash_kpi_kept(col, wcol, qset, rids, stat, unitkind);
    return dash_kpi_value(vals, ws, wkind, stat, !!wcol);
}
// The values a card's statistic is taken of and their weights, pair by
// pair, as summarize keeps them: rows outside qset (the card's own if/in,
// by identity in rids) and missing values are dropped; a string
// variable's missing value is "", and a string is no number: count and
// dcount keep the strings that are not "", every other statistic numbers
// only (dash kpi refuses a string variable for those) -- isNaN() dropped
// EVERY string, so count(make) read 0 from the first filter move on; a
// date is read in its Stata values under unitkind (WP-29 P0.20: summarize
// takes every statistic but count and dcount of them), a value with no
// Stata date dropped (after the null test: Number(null) is 0); a row
// with a missing or zero weight is dropped.  [vals, ws].
function dash_kpi_kept(col, wcol, qset, rids, stat, unitkind) {
    const _cnt = (stat === 'count' || stat === 'dcount');
    const vals = [];
    const ws = [];
    for (let qi = 0; qi < col.length; qi++) {
        if (qset && !(rids && qset.has(rids[qi]))) continue;
        let v = col[qi];
        if (v === null || v === undefined) continue;
        if (typeof v === 'string' ? !(_cnt && v !== '') : isNaN(v)) continue;
        if (unitkind) {
            v = dash_stata_value_of(v, unitkind);
            if (v === null) continue;
        }
        let w = 1;
        if (wcol) {
            w = wcol[qi];
            if (w === null || w === undefined || typeof w !== 'number' ||
                    !isFinite(w) || w === 0) continue;
        }
        vals.push(v);
        ws.push(w);
    }
    return [vals, ws];
}
// A card's text (_dash_format_kpi_value on the first draw): a missing
// statistic is ".", as Stata displays one; a date-valued statistic of a
// date (datekind, WP-29 P0.20), already a Stata date, is written in its
// picture; anything else in the effective format with its storage type
// (WP-28, GAPS2 E1; the decimal comma travels in fmt, _dash_dp_fmt).
function dash_kpi_text(result, fmt, datekind, storage) {
    if (result === null || result === undefined ||
            Number.isNaN(result)) {
        return '.';
    } else if (datekind) {
        return dash_fmt_text(result, fmt);
    }
    return dash_fmt_text(result, fmt, storage);
}
// A card's markup (_dash_kpi_card_html on the first draw): the scheme's
// card colours are the .db-kpi-card rule on the Div, so no background is
// written unless the KPI has an explicit bgcolor().  The value div keeps
// its id (the name travels HTML-escaped as name_html): the rebuild used
// to drop it, so the card changed shape on the first filter move.  k's
// title and subtitle arrive escaped and its colours sanitised; the text
// is escaped here.  test_scheme_review_fixes diffs this template against
// the card the build writes.
function dash_kpi_card(k, text) {
    return (
        '<div class="db-kpi-card" style="' +
        (k.bgcolor ? 'background:' + k.bgcolor + '; ' : '') +
        'border-radius:8px; padding:20px; ' +
        'text-align:center; min-height:110px; min-width:min(160px,100%)">' +
        '<div style="font-size:13px; color:' + k.text_color + '; margin-bottom:6px;">' + k.title + '</div>' +
        '<div id="kpi_val_' + k.name_html + '" style="font-size:36px; font-weight:bold; color:' + k.color + ';">' + dash_html_escape(text) + '</div>' +
        '<div style="font-size:11px; color:' + k.text_color + '; margin-top:4px;">' + k.subtitle + '</div>' +
        '</div>'
    );
}

// Stata's kernels ([R] kdensity), the one definition: _KERNELS in
// dash_render.py calls it (_dash_kernel), as kdensity's first draw does
// (dash_kde_density).  Zero outside the strict support (|z| < support).
// (Below dash_wpctl and dash_kpi_moments, so the brush callback's slice
// from dash_pctl to this line carries what a weighted KPI card takes;
// WP-31 H2k.)
function dash_kernel(name) {
    const S5 = Math.sqrt(5);
    switch (name) {
        case 'gaussian':
            return z => Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI);
        case 'epan2':
            return z => (Math.abs(z) < 1 ? 0.75 * (1 - z * z) : 0);
        case 'biweight':
            return z => (Math.abs(z) < 1 ? (15 / 16) * Math.pow(1 - z * z, 2) : 0);
        case 'cosine':
            return z => (Math.abs(z) < 0.5 ? 1 + Math.cos(2 * Math.PI * z) : 0);
        case 'rectangle':
            return z => (Math.abs(z) < 1 ? 0.5 : 0);
        case 'triangle':
            return z => (Math.abs(z) < 1 ? 1 - Math.abs(z) : 0);
        case 'parzen':
            return z => {
                const a = Math.abs(z);
                if (a >= 1) return 0;
                return a <= 0.5 ? (4 / 3) - 8 * z * z + 8 * a * a * a
                                : (8 / 3) * Math.pow(1 - a, 3);
            };
        default:  // epanechnikov -- Stata's default
            return z => (Math.abs(z) < S5 ? 0.75 * (1 - z * z / 5) / S5 : 0);
    }
}
// Stata's default kernel-density bandwidth (DASH_KDE_RULE:
// silverman-0.9-min-sd-iqr/1.349; [R] kdensity): 0.9 m N^-0.2, m =
// min(sd, IQR/1.349) -- the sd where the IQR is 0, and the sd again where
// that m is not above 0 --, the IQR by Stata's percentiles.  A weighted
// layer (w, the kept rows' weights) takes the weighted sd and Stata's
// weighted percentiles, N the weight total for an fweight and the row
// count for an aweight (kdensity.ado:184-201: summarize x [w], detail);
// null when that N is at most 1.  Measured against Stata on auto/mpg:
// r(bwidth) 1.9746142001, [fw=rep78] 1.5671661, [aw=price] 1.9746142.
// The kdensity branch's rule; GlyphMapper.map_kdensity draws first with it
// (_stata_kde_bandwidth).  The arithmetic is Stata's, measured against
// Stata 19 on 1,500 datasets (01dec2026): the sd is summarize, detail's
// (dash_stata_detail); the width passes through kdensity.ado's local
// macros (lines 195-200), each holding the %18.0g text of its number
// (dash_g18); 0.9*`w'/(r(N)^.20) is 0.9 * (w / N^.2), Stata's / binding
// before its *, and N^.2 is exp(.2 * log(N)) -- here V8's exp and log,
// not the system's Stata calls, which differ in the last digit for a few
// N (about 3 widths in 100, 4.6e-15 at most).  On a variable whose values
// are all equal the sd is round-off, and Stata's decides between its
// spike and the flat 0.
function dash_kde_bandwidth(vals, wv, wtype) {
    const n = vals.length;
    const st = dash_stata_detail(vals, wv, wv ? wtype : null);
    if (!(st.N > 1)) return null;
    let iqr;
    if (wv) {
        const order = vals.map((v, i) => i).sort((a, b) => vals[a] - vals[b]);
        const sx = order.map(i => vals[i]);
        const sw = order.map(i => wv[i]);
        iqr = dash_wpctl(sx, sw, 75) - dash_wpctl(sx, sw, 25);
    } else {
        // Ascending, as a typed array sorts numbers (the comparator sort's
        // order; only a 0 and a -0 may change places, which neither
        // percentile's value nor the IQR's test can tell apart), faster.
        const sorted = Float64Array.from(vals).sort();
        iqr = dash_pctl(sorted, 75) - dash_pctl(sorted, 25);
    }
    let s = dash_g18(Math.min(st.sd, iqr / 1.349));
    if (!(s > 0)) s = dash_g18(st.sd);
    return dash_g18(0.9 * (s / Math.exp(0.2 * Math.log(st.N))));
}
// A sum as summarize adds it: each term (a double, already rounded) into
// a double-double accumulator, the total rounded once.  Stata's quad
// accumulator gives the same on any data whose terms lie within 2^100 of
// each other (measured against Stata 19 on 1,500 datasets, 01dec2026).
function dash_qsum(t) {
    let hi = 0, lo = 0;
    for (let i = 0; i < t.length; i++) {
        const x = t[i], s = hi + x, bp = s - hi;
        lo += (hi - (s - bp)) + (x - bp);
        hi = s;
    }
    return hi + lo;
}
// summarize x [w], detail as Stata 19 computes it (w null: unweighted;
// wtype "aw" or "fw"): W = sum w, the mean sum(w x) / W, m2 = sum((w d) d)
// / W with d = x - mean, the variance m2 * (n / (n - 1)) for an aweight
// and m2 * (W / (W - 1)) otherwise, every sum dash_qsum's; N is W for an
// fweight, else the row count.  {N, W, mean, v, sd}, each bit for bit
// Stata's r(N), r(sum_w), r(mean), r(Var), r(sd) on 1,500 datasets
// (01dec2026).  Plain summarize's variance brackets w (d d) instead.
function dash_stata_detail(x, w, wtype) {
    const n = x.length;
    const t = new Float64Array(n);
    let W = n;
    if (w) {
        for (let i = 0; i < n; i++) t[i] = w[i];
        W = dash_qsum(t);
    }
    for (let i = 0; i < n; i++) t[i] = w ? w[i] * x[i] : x[i];
    const mean = dash_qsum(t) / W;
    for (let i = 0; i < n; i++) {
        const d = x[i] - mean;
        t[i] = (w ? w[i] * d : d) * d;
    }
    const m2 = dash_qsum(t) / W;
    const v = m2 * (wtype === 'aw' ? n / (n - 1) : W / (W - 1));
    return {N: wtype === 'fw' ? W : n, W: W, mean: mean, v: v, sd: Math.sqrt(v)};
}
// The number a Stata local macro holds after `local m = v`: the text
// string(v, "%18.0g") read back.  The value's 19 significant digits,
// correctly rounded, are rounded half up to 16 in fixed form (a decimal
// exponent from -5 to 15; 16 decimals at most) or to 12 in exponent form
// (11 when the exponent has three digits).  Matched Stata's own text on
// 30,084 values (01dec2026).
function dash_g18(v) {
    if (v === 0 || !isFinite(v)) return v;
    const sg = v < 0 ? '-' : '';
    const [mt, et] = Math.abs(v).toExponential(18).split('e');
    const g = mt.replace('.', '');
    const X = Number(et);
    const r = (k) => {
        const d = g.slice(0, k).split('').map(Number);
        let ex = X;
        if (g[k] >= '5') {
            let i = k - 1;
            while (i >= 0 && d[i] === 9) d[i--] = 0;
            if (i < 0) { d.unshift(1); d.pop(); ex++; } else d[i]++;
        }
        return [d.join(''), ex];
    };
    let text;
    if (X >= -5 && X <= 15) {
        const [d, ex] = r(X >= 0 ? 16 : 17 + X);
        text = ex >= 0 ? d.slice(0, ex + 1) + '.' + d.slice(ex + 1)
            : '.' + '0'.repeat(-ex - 1) + d;
    } else {
        const [d, ex] = r(Math.abs(X) < 100 ? 12 : 11);
        text = d[0] + '.' + d.slice(1) + 'e' + (ex < 0 ? '-' : '+')
            + String(Math.abs(ex)).padStart(2, '0');
    }
    return Number(sg + text);
}
// The kernel density at each point x of grid, sum w K((x - x_i)/h) /
// (sum w * h) (kdensity.ado _KDE), unit weights when w is null (sum w is
// then the count), K dash_kernel's kernel; 0 at every point when h is not
// above 0 -- every value equal, where twoway draws its grid at a density
// of 0 (EC-05, WP-32).  The kdensity branch's density; GlyphMapper.
// map_kdensity draws first with it (_kde_curve).
// Speed, the sum's terms and their order unchanged: a term past the
// kernel's support is 0, as dash_kernel gives it there, without the call;
// and a term depends on the row's value alone, so where the values repeat
// (at most half the rows distinct) each distinct value's term is worked
// out once a point and the terms are added row by row in the rows' order;
// typed arrays throughout.
function dash_kde_density(vals, grid, h, kernel, w) {
    const n = vals.length;
    const wsum = w ? w.reduce((a, b) => a + b, 0) : n;
    const _hzero = !(h > 0);
    if (_hzero) h = 0;
    const kfn = dash_kernel(kernel || 'epanechnikov');
    if (_hzero) return grid.map(() => 0);
    const sup = Object.prototype.hasOwnProperty.call(_DASH_LPOLY_SUPPORT, kernel)
        ? _DASH_LPOLY_SUPPORT[kernel] : _DASH_LPOLY_SUPPORT.epanechnikov;
    const wv = w ? Float64Array.from(w) : null;
    const at = new Map(), u = [], row = new Int32Array(n);
    for (let i = 0; i < n && u.length * 2 <= n; i++) {
        let k = at.get(vals[i]);
        if (k === undefined) { k = u.length; at.set(vals[i], k); u.push(vals[i]); }
        row[i] = k;
    }
    if (u.length * 2 > n) {
        const v = Float64Array.from(vals);
        return grid.map(x => {
            let s = 0;
            if (wv) {
                for (let i = 0; i < n; i++) {
                    const z = (x - v[i]) / h;
                    s += wv[i] * ((sup !== null && Math.abs(z) >= sup) ? 0 : kfn(z));
                }
                return s / (wsum * h);
            }
            for (let i = 0; i < n; i++) {
                const z = (x - v[i]) / h;
                s += (sup !== null && Math.abs(z) >= sup) ? 0 : kfn(z);
            }
            return s / (n * h);
        });
    }
    const nu = u.length, uv = Float64Array.from(u), term = new Float64Array(nu);
    return grid.map(x => {
        for (let k = 0; k < nu; k++) {
            const z = (x - uv[k]) / h;
            term[k] = (sup !== null && Math.abs(z) >= sup) ? 0 : kfn(z);
        }
        let s = 0;
        if (wv) {
            for (let i = 0; i < n; i++) s += wv[i] * term[row[i]];
            return s / (wsum * h);
        }
        for (let i = 0; i < n; i++) s += term[row[i]];
        return s / (n * h);
    });
}
// ---- WP-31 H1 (DECISIONS A23, A28): the saved move's twins ----
// _dash_bin_members (S51's text, verbatim): Stata's bar rule, as
// GlyphMapper._histogram_counts counts -- value x is bar floor((x -
// start)/h) over the equal-width edges, an index below 0 folded into bar
// 0 and one past the last bar into the last; a missing x is in no bar.
function dash_bin_members(edges, xs, ids) { const nb = edges.length - 1; const out = []; for (let j = 0; j < nb; j++) out.push([]); if (nb < 1) return out; const start = edges[0], h = (edges[nb] - start) / nb; for (let i = 0; i < xs.length; i++) { const x = xs[i]; if (x === null || x === undefined || !Number.isFinite(x)) continue; let j = h > 0 ? Math.floor((x - start) / h) : 0; if (j < 0) j = 0; if (j > nb - 1) j = nb - 1; out[j].push(ids[i]); } return out; }
// GlyphMapper._cmiss_gap_x without distinct (lowess under cmissing(n)):
// the sorted x of the layer's kept rows with an x and no y, one per row.
function dash_lw_gap_x(ac, data, pick) {
    const xc = pick(data[ac.xvar]), yc = pick(data[ac.yvar]);
    if (!xc || !yc) return [];
    const fin = (v) => typeof v === "number" && isFinite(v);
    const out = [];
    for (let i = 0; i < xc.length; i++) {
        let xv = xc[i], yv = yc[i];
        if (!fin(xv)) continue;
        if (ac.xdatekind) { xv = dash_stata_value_of(xv, ac.xdatekind); if (xv === null) continue; }
        if (fin(yv) && ac.ydatekind) { yv = dash_stata_value_of(yv, ac.ydatekind); if (yv === null) yv = NaN; }
        if (!fin(yv)) out.push(xv);
    }
    return out.sort((a, b) => a - b);
}
// ---- WP-52 SE-1: the graph families' shapes (graph bar, hbar, dot) ----
// One rule, run by the build through the engine (_dash_agg_shapes) and by
// the saved page after a filter move: Stata's (stat) list per group, one
// row per drawn shape and the category axis that carries them.  Measured:
// test/fixtures/gbar_stats_truth.json (collapse, graph bar's orders) and
// graph_family_geometry_truth.json (the places).
// A value Stata calls missing: a number's NaN, a string's "".
function dash_shapes_missing(v) {
    return v === null || v === undefined || v === '' ||
        (typeof v === 'number' && isNaN(v));
}
// A category's identity as text: the value, "." for a missing number.
function dash_shapes_key(v) {
    return dash_shapes_missing(v) ? (v === '' ? '' : '.') : String(v);
}
// The statistic with its name, as Stata words a value axis: "mean of
// price"; "percent" and "frequency" for (percent) and (count) of no
// variable; a meanci is its mean.
function dash_shapes_stat_text(s) {
    let stat = s[0] === 'meanci' ? 'mean' : s[0];
    if (!s[1]) return stat === 'count' ? 'frequency' : stat;
    // Stata names a percentile "p 25" and the median "p 50" (measured).
    if (stat === 'median') stat = 'p 50';
    else if (/^p[1-9][0-9]?$/.test(String(stat))) stat = 'p ' + String(stat).slice(1);
    return stat + ' of ' + s[1];
}
// One statistic of graph bar's (stat) list over a group's kept values and
// weights: {value, n, ci_lo, ci_hi}.  The value is dash_stat_value's, the
// rule the cards use; n the rows behind it; a meanci is the mean with
// ends mean -/+ t(level, N - 1) * semean.  Throws for a word that is no
// statistic of graph bar.
function dash_shape_stat(vals, ws, stat, wkind, level) {
    const known = ['mean', 'median', 'sd', 'semean', 'sebinomial',
        'sepoisson', 'sum', 'rawsum', 'count', 'percent', 'max', 'min',
        'iqr', 'first', 'last', 'firstnm', 'lastnm', 'meanci'];
    if (known.indexOf(stat) < 0 && !/^p[1-9][0-9]?$/.test(String(stat))) {
        throw new Error('(' + stat + ') invalid statistic');
    }
    const kind = wkind || '';
    const out = {value: NaN, n: vals.length, ci_lo: NaN, ci_hi: NaN};
    out.value = dash_stat_value(vals, ws, kind,
        stat === 'meanci' ? 'mean' : stat, !!kind);
    if (stat === 'meanci' && vals.length > 1) {
        const se = dash_stat_value(vals, ws, kind, 'semean', !!kind);
        const big = kind === 'fweight'
            ? ws.reduce((a, b) => a + b, 0) : vals.length;
        const t = dash_ci_t((level === null || level === undefined)
            ? 95 : level, big - 1);
        out.ci_lo = out.value - t * se;
        out.ci_hi = out.value + t * se;
    }
    return out;
}
// One box of graph box (WP-53 BX-1) over a group's kept values, weights
// and row ids: {q1, med, q3, lo, hi, out_v, out_id}.  The quartiles and
// the median are the one statistics rule's p25, p50 and p75
// (dash_stat_value: summarize's rule, the weighted rule under a weight;
// measured for no weight, aweight, fweight and pweight,
// test/fixtures/box_stats_truth.json).  lo and hi are the adjacent
// values: the smallest and largest value within 1.5 times the box's
// height of its ends; out_v and out_id the values beyond them, one per
// row, in row order, with the rows' ids.  No row: every number NaN.
function dash_box_stat(vals, ws, wkind, ids) {
    const kind = wkind || '';
    const q = (s) => dash_stat_value(vals, ws, kind, s, !!kind);
    const out = {q1: q('p25'), med: q('median'), q3: q('p75'),
                 lo: NaN, hi: NaN, out_v: [], out_id: []};
    if (!vals.length || isNaN(out.q1) || isNaN(out.q3)) return out;
    const step = 1.5 * (out.q3 - out.q1);
    const lf = out.q1 - step, uf = out.q3 + step;
    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < vals.length; i++) {
        const v = vals[i];
        if (v < lf || v > uf) {
            out.out_v.push(v); out.out_id.push(ids[i]);
        } else {
            if (v < lo) lo = v;
            if (v > hi) hi = v;
        }
    }
    out.lo = lo === Infinity ? NaN : lo;
    out.hi = hi === -Infinity ? NaN : hi;
    return out;
}
// The value of an over level's extra category under its `total' (graph
// box's over(v, total)): a text no data holds.
function dash_shapes_total_value() {
    return String.fromCharCode(30) + '(total)';
}
// frame with every row a second time, its value of the over level that
// asks for `total' the extra category's, so that the level gains a last
// category of every row, "(total)" (measured: graph box price, over(rep78,
// total) over(foreign) draws it inside each outer group).  A row keeps
// its id, so a click on the total box selects every row of its group.
// Under spec.yvar.total (a box graph's yvaroptions(total): a last box of
// every y variable's values together, measured 09dec2026) the frame also
// gains the column <prefix>_ytotal, which the spec's last statistic names.
// frame itself when no level asks; a frame with no row-id column gains
// one (spec.row_id is set to its name).
function dash_shapes_total(frame, spec) {
    const over = spec.over || [];
    const at = over.findIndex(o => o[1] && o[1].total);
    const yt = (spec.yvar && spec.yvar.total) ? spec.prefix + '_ytotal' : null;
    if (at < 0 && !yt) return frame;
    let out = {};
    const names = Object.keys(frame);
    const n = names.length ? frame[names[0]].length : 0;
    for (const c of names) out[c] = Array.from(frame[c]);
    if (!spec.row_id || !frame[spec.row_id]) {
        spec.row_id = spec.prefix + '_total_rid';
        out[spec.row_id] = [];
        for (let i = 0; i < n; i++) out[spec.row_id].push(i);
    }
    if (at >= 0) {
        // A row with no value of the level is in no category of it, the
        // total's included, unless missing values are a category.
        const T = dash_shapes_total_value();
        const lev = out[over[at][0]] || [];
        const keep = (spec.flags || {}).missing;
        const next = {};
        for (const c of Object.keys(out)) {
            next[c] = out[c].concat(c === over[at][0]
                ? out[c].map((v, i) => (keep || !dash_shapes_missing(lev[i])) ? T : v)
                : out[c]);
        }
        out = next;
    }
    if (yt) {
        // yvaroptions(total): the column yt holds every y variable's
        // values, one copy of the rows a variable, on which the
        // variables themselves are missing; the rows as they were hold
        // none of it.  Under cw a row missing a variable is in no copy.
        const ys = (spec.stats || []).map(s => s[1]).filter(v => v && v !== yt && out[v]);
        const cw = (spec.flags || {}).cw;
        const cols = Object.keys(out);
        const m = cols.length ? out[cols[0]].length : 0;
        const rows = [];
        for (let i = 0; i < m; i++) {
            if (!cw || ys.every(v => !dash_shapes_missing(out[v][i]))) rows.push(i);
        }
        const next = {};
        for (const c of cols) {
            const own = rows.map(i => out[c][i]);
            const copy = ys.indexOf(c) >= 0 ? own.map(() => NaN) : own;
            let all = own;
            for (let k = 0; k < ys.length; k++) all = all.concat(copy);
            next[c] = all;
        }
        let pooled = rows.map(() => NaN);
        for (const v of ys) pooled = pooled.concat(rows.map(i => out[v][i]));
        next[yt] = pooled;
        out = next;
    }
    return out;
}
// The positions of the rows a layer counts: inside spec.rows (null for
// all); a missing or zero weight dropped; a missing over value dropped
// unless flags.missing; under flags.cw a row missing any y variable.
function dash_shapes_rows(frame, spec) {
    const flags = spec.flags || {};
    const rid = frame[spec.row_id];
    const names = Object.keys(frame);
    const n = rid ? rid.length : (names.length ? frame[names[0]].length : 0);
    const only = spec.rows ? new Set(spec.rows) : null;
    const wv = spec.weights ? frame[spec.weights.var] : null;
    const overs = (spec.over || []).map(o => frame[o[0]]);
    // (Under yvaroptions(total) dash_shapes_total has left the rows cw
    // drops out already.)
    const ys = (flags.cw && !(spec.yvar && spec.yvar.total))
        ? (spec.stats || []).filter(s => s[1]).map(s => frame[s[1]]) : [];
    const out = [];
    for (let i = 0; i < n; i++) {
        if (only && !only.has(rid ? rid[i] : i)) continue;
        if (wv && (dash_shapes_missing(wv[i]) || wv[i] === 0)) continue;
        if (!flags.missing && overs.some(c => dash_shapes_missing(c[i]))) continue;
        if (ys.some(c => dash_shapes_missing(c[i]))) continue;
        out.push(i);
    }
    return out;
}
// The categories of each over level in the kept rows, ascending (numbers
// by value, strings by code point, missing last), with their labels (the
// value labels opt.labels, then opt.relabel by 1-based place), and how
// the levels are laid out: `cats' the category levels, innermost first,
// and `series' what the colours tell apart -- the y variables, or the
// first over level under asyvars (three over levels make it so, as Stata
// does) and under groupyvars, where the y variables are the innermost
// category level, or nothing under ascategory and assecondcategory, where
// the y variables are the innermost category level or the one outside
// the first over().  A y variable's text is its statistic's, or
// spec.yvar.relabel's by 1-based place; a category's number is written
// in opt.format when the level has one (catlabelformat()).
function dash_shapes_groups(frame, spec, rows) {
    const flags = spec.flags || {};
    const over = spec.over || [];
    const stats = spec.stats || [];
    const formats = spec.formats || {};
    if (over.length > 3) {
        throw new Error('over() may be specified at most three times');
    }
    const lev = over.map(function (o, k) {
        const col = frame[o[0]], opt = o[1] || {};
        const seen = new Map();
        for (const i of rows) {
            const key = dash_shapes_key(col[i]);
            if (!seen.has(key)) seen.set(key, col[i]);
        }
        const cats = Array.from(seen, e => ({key: e[0], value: e[1]}));
        const T = dash_shapes_total_value();
        cats.sort(function (a, b) {
            // The extra category of `total' is the last, after a missing.
            if (a.value === T || b.value === T) return (a.value === T ? 1 : 0) - (b.value === T ? 1 : 0);
            const ma = dash_shapes_missing(a.value), mb = dash_shapes_missing(b.value);
            if (ma || mb) return (ma ? 1 : 0) - (mb ? 1 : 0);
            return a.value < b.value ? -1 : (a.value > b.value ? 1 : 0);
        });
        cats.forEach(function (c, at) {
            const named = opt.labels && opt.labels[c.key];
            c.text = c.value === T ? '(total)'
                : (named !== undefined && named !== null && opt.labels) ? String(named)
                : dash_shapes_missing(c.value) ? c.key
                : (typeof c.value === 'number' && (opt.format || formats[o[0]]))
                    ? dash_fmt_text(c.value, opt.format || formats[o[0]]).trim()
                    : String(c.value);
            const re = opt.relabel && opt.relabel[String(at + 1)];
            if (re !== undefined && re !== null && opt.relabel) c.text = String(re);
        });
        return {src: 'over', k: k, 'var': o[0], title: opt.title || o[0],
                opt: opt, cats: cats};
    });
    const yopt = spec.yvar || {};
    const ylev = {src: 'y', k: -1, 'var': '', title: 'variable', opt: yopt,
        cats: stats.map(function (s, j) {
            const re = yopt.relabel && yopt.relabel[String(j + 1)];
            return {key: String(j), value: j,
                text: (re !== undefined && re !== null && yopt.relabel)
                    ? String(re) : (s[2] || dash_shapes_stat_text(s))};
        })};
    const ytext = ylev.cats.map(c => c.text);
    const none = {src: 'none', 'var': '', title: '', opt: {},
                  cats: [{key: '0', value: 0, text: ''}]};
    // `ypos' is the y variables' place among the category levels, -1
    // when they are the series.
    if (flags.ascategory) {
        return {cats: [ylev].concat(lev), series: none, ypos: 0, ytext: ytext};
    }
    if (flags.assecondcategory) {
        // The y variables are the level outside the first over().
        return {cats: lev.length ? [lev[0], ylev].concat(lev.slice(1)) : [ylev],
                series: none, ypos: lev.length ? 1 : 0, ytext: ytext};
    }
    if (flags.groupyvars && lev.length) {
        // The y variables are the groups and the first over() the series.
        return {cats: [ylev].concat(lev.slice(1)), series: lev[0], ypos: 0,
                ytext: ytext};
    }
    if ((flags.asyvars || over.length === 3) && stats.length <= 1 && lev.length) {
        return {cats: lev.slice(1), series: lev[0], ypos: -1, ytext: ytext};
    }
    return {cats: lev, series: ylev, ypos: -1, ytext: ytext};
}
// One record per (over combination, statistic) seen in the kept rows:
// {key, over, y, cat, s, value, n, ci_lo, ci_hi, members}.  A statistic
// uses its own variable's non-missing rows; (percent) is the share of
// the weights among every record of its statistic; flags.percentages
// replaces a value by its share of its category's values across the
// series.  `cat' and `s' place the record in groups' layout; `key' (the
// over values, then the statistic's index) is its identity under a
// filter.
function dash_shapes_table(frame, spec, groups, rows) {
    const SEP = String.fromCharCode(31);
    const flags = spec.flags || {};
    const over = spec.over || [], stats = spec.stats || [];
    const kinds = spec.datekinds || {};
    const cols = over.map(o => frame[o[0]]);
    const rid = frame[spec.row_id];
    const wk = spec.weights ? spec.weights.kind : '';
    const wv = spec.weights ? frame[spec.weights.var] : null;
    const by = new Map();
    for (const i of rows) {
        const ks = cols.map(c => dash_shapes_key(c[i]));
        const k = ks.join(SEP);
        let b = by.get(k);
        if (!b) { b = {over: ks, rows: []}; by.set(k, b); }
        b.rows.push(i);
    }
    const ssrc = groups.series.src;
    const yp = (groups.ypos === undefined || groups.ypos === null) ? -1 : groups.ypos;
    const withy = function (keys, j) {
        if (yp < 0) return keys;
        const c = keys.slice();
        c.splice(yp, 0, String(j));
        return c;
    };
    const sat = new Map(groups.series.cats.map((c, at) => [c.key, at]));
    const recs = [];
    const totals = stats.map(() => 0);
    by.forEach(function (b) {
        stats.forEach(function (s, j) {
            const col = s[1] ? frame[s[1]] : null;
            const kind = s[1] ? kinds[s[1]] : null;
            const vals = [], ws = [], mem = [];
            let edge0 = false, edge1 = false;
            b.rows.forEach(function (i, at) {
                let v = col ? col[i] : 1;
                if (!dash_shapes_missing(v) && kind) v = dash_stata_value_of(v, kind);
                if (dash_shapes_missing(v)) {
                    if (at === 0) edge0 = true;
                    if (at === b.rows.length - 1) edge1 = true;
                    return;
                }
                vals.push(v);
                ws.push(wv ? wv[i] : 1);
                mem.push(rid ? rid[i] : i);
            });
            const r = dash_shape_stat(vals, ws, s[0], wk, spec.level);
            // first and last are the first and last ROW's value, missing
            // or not; firstnm and lastnm the first and last value.
            if ((s[0] === 'first' && edge0) || (s[0] === 'last' && edge1)) r.value = NaN;
            if (s[0] === 'percent') totals[j] += r.value;
            recs.push({
                key: b.over.concat([String(j)]).join(SEP), over: b.over, y: j,
                cat: withy(ssrc === 'over' ? b.over.slice(1) : b.over, j),
                s: ssrc === 'none' ? 0 : (ssrc === 'over' ? sat.get(b.over[0]) : j),
                value: r.value, n: r.n, ci_lo: r.ci_lo, ci_hi: r.ci_hi,
                members: mem});
            // A box's own numbers, on a box layer's records alone.
            if (spec.kind === 'box') {
                recs[recs.length - 1].box = dash_box_stat(vals, ws, wk, mem);
            }
        });
    });
    for (const r of recs) {
        if (stats[r.y][0] === 'percent') {
            r.value = totals[r.y] ? 100 * r.value / totals[r.y] : NaN;
        }
    }
    if (flags.percentages) {
        const sums = new Map();
        for (const r of recs) {
            const k = r.cat.join(SEP);
            if (isFinite(r.value)) sums.set(k, (sums.get(k) || 0) + r.value);
        }
        for (const r of recs) {
            const tot = sums.get(r.cat.join(SEP));
            r.value = (isFinite(r.value) && tot) ? 100 * r.value / tot : NaN;
        }
    }
    return recs;
}
// groups with each over level's categories in drawn order: its sort()
// -- {by: "var", var}: the mean of var over the category's rows;
// {by: "stat", stat, var}: that statistic; {by: "index", k}: the summed
// heights of the kth y variable's shapes in the category (measured:
// or13 of the fixture) -- ascending, ties in value order; `descending'
// and `reverse' each turn the order round.
function dash_shapes_sort(frame, spec, groups, rows, table) {
    const wk = spec.weights ? spec.weights.kind : '';
    const wv = spec.weights ? frame[spec.weights.var] : null;
    const order = function (lv, series) {
        if (lv.src === 'y') {
            // yvaroptions(): sort(#) orders the y variables by their
            // summed heights; descending turns them round; reverse does
            // too when they are a category level (as the series it turns
            // the whole axis round: dash_shapes_place_bar).
            const yo = lv.opt || {};
            let ys = lv.cats.slice();
            if (yo.sort && yo.sort.by === 'index') {
                const sum = new Map(ys.map(c => [c.key, 0]));
                for (const r of table) {
                    if (isFinite(r.value)) sum.set(String(r.y), (sum.get(String(r.y)) || 0) + r.value);
                }
                const was = new Map(ys.map((c, i) => [c.key, i]));
                ys.sort((a, b) => sum.get(a.key) - sum.get(b.key) || was.get(a.key) - was.get(b.key));
            }
            if (yo.descending) ys.reverse();
            if (yo.reverse && !series) ys.reverse();
            return Object.assign({}, lv, {cats: ys});
        }
        if (lv.src !== 'over') return lv;
        const opt = lv.opt || {}, sort = opt.sort;
        let cats = lv.cats.slice();
        if (sort) {
            const col = frame[lv['var']];
            const m = new Map();
            for (const c of cats) {
                let val = NaN;
                if (sort.by === 'index') {
                    val = 0;
                    for (const r of table) {
                        if (r.over[lv.k] === c.key && r.y === sort.k - 1 &&
                                isFinite(r.value)) val += r.value;
                    }
                } else {
                    const sc = frame[sort['var']];
                    const vals = [], ws = [];
                    for (const i of rows) {
                        if (dash_shapes_key(col[i]) !== c.key ||
                                dash_shapes_missing(sc[i])) continue;
                        vals.push(sc[i]);
                        ws.push(wv ? wv[i] : 1);
                    }
                    val = dash_shape_stat(vals, ws,
                        sort.by === 'stat' ? sort.stat : 'mean', wk,
                        spec.level).value;
                }
                m.set(c.key, val);
            }
            const at = new Map(cats.map((c, i) => [c.key, i]));
            cats.sort(function (a, b) {
                const va = m.get(a.key), vb = m.get(b.key);
                const na = !isFinite(va), nb = !isFinite(vb);
                if (na || nb) return (na ? 1 : 0) - (nb ? 1 : 0) || at.get(a.key) - at.get(b.key);
                return va - vb || at.get(a.key) - at.get(b.key);
            });
        }
        if (opt.descending) cats.reverse();
        if (opt.reverse) cats.reverse();
        return Object.assign({}, lv, {cats: cats});
    };
    return Object.assign({}, groups, {cats: groups.cats.map(c => order(c, false)),
                                      series: order(groups.series, true)});
}
// The shapes' columns over a layout: `slots' holds one row per shape with
// its place (key, slot, series, pos, lo, hi, labels), and each row takes
// its record's value, text, row count and members, or nothing (NaN, "",
// 0, []) when the table has no record of its key.  Under flags.stack the
// shapes of a slot pile up in row order, positive values upward from 0
// and negative ones downward; a dot's base and end are its value, or
// under flags.stack the top of its pile (Stata's graph dot, stack: a
// marker at the sum of its value and those before it on the line).
function dash_shapes_fill(slots, table, spec) {
    const SEP = String.fromCharCode(31);
    const P = spec.prefix + '_';
    const flags = spec.flags || {}, stats = spec.stats || [];
    const formats = spec.formats || {}, storage = spec.storage || {};
    const dot = spec.kind === 'dot';
    const hasci = stats.some(s => s[0] === 'meanci');
    const byKey = new Map(table.map(r => [r.key, r]));
    const keys = slots[P + 'key'], n = keys.length;
    const base = [], end = [], value = [], text = [], cnt = [], lo = [],
        hi = [], cil = [], cih = [], members = [];
    const up = new Map(), down = new Map();
    // A box (WP-53 BX-1): its quartiles, adjacent values, the ends of
    // its caps along the category axis (geometry.cap percent of the
    // box's width, centred), how many values lie outside and their
    // reach, and each number as the tooltip writes it.
    const isbox = spec.kind === 'box';
    const BOXN = ['q1', 'med', 'q3', 'adj_lo', 'adj_hi'];
    const bx = {};
    if (isbox) {
        for (const c of BOXN) { bx[c] = []; bx[c + '_text'] = []; }
        for (const c of ['cap_lo', 'cap_hi', 'wh_lo', 'wh_hi', 'n_out', 'out_lo', 'out_hi']) bx[c] = [];
    }
    const capw = ((spec.geometry || {}).cap === undefined
        ? 67 : (spec.geometry || {}).cap) / 200;
    for (let r = 0; r < n; r++) {
        const rec = byKey.get(keys[r]);
        const s = stats[Number(keys[r].split(SEP).pop())] || ['', ''];
        const v = (rec && typeof rec.value === 'number' && isFinite(rec.value))
            ? rec.value : NaN;
        value.push(v);
        cnt.push(rec ? rec.n : 0);
        members.push(rec ? rec.members : []);
        cil.push(rec ? rec.ci_lo : NaN);
        cih.push(rec ? rec.ci_hi : NaN);
        const plain = (s[0] === 'count' || s[0] === 'percent' ||
            flags.percentages || !s[1]);
        const say = (x) => (typeof x !== 'number' || isNaN(x)) ? '' : dash_kpi_text(x,
            plain ? '%9.0g' : (formats[s[1]] || '%9.0g'), null,
            plain ? undefined : storage[s[1]]);
        text.push(say(v));
        if (isbox) {
            const b = (rec && rec.box) || {q1: NaN, med: NaN, q3: NaN,
                lo: NaN, hi: NaN, out_v: []};
            const five = [b.q1, b.med, b.q3, b.lo, b.hi];
            BOXN.forEach(function (c, k) {
                bx[c].push(five[k]); bx[c + '_text'].push(say(five[k]));
            });
            const shown = flags.nooutsides ? [] : b.out_v;
            bx.n_out.push(b.out_v.length);
            bx.out_lo.push(shown.length ? Math.min.apply(null, shown) : NaN);
            bx.out_hi.push(shown.length ? Math.max.apply(null, shown) : NaN);
            bx.cap_lo.push(slots[P + 'pos'][r] - capw);
            bx.cap_hi.push(slots[P + 'pos'][r] + capw);
            // A whisker and its cap are drawn only beyond the box
            // (measured: graph box price, over(rep78) cwhiskers
            // lines(lcolor(red)) draws no cap on a box's own end).
            bx.wh_lo.push(b.lo < b.q1 ? b.lo : NaN);
            bx.wh_hi.push(b.hi > b.q3 ? b.hi : NaN);
        }
        if (isNaN(v)) {
            base.push(NaN); end.push(NaN);
        } else if (isbox) {
            base.push(rec.box.q1); end.push(rec.box.q3);
        } else if (flags.stack) {
            const slot = slots[P + 'slot'][r];
            const acc = v >= 0 ? up : down;
            const from = acc.get(slot) || 0;
            base.push(dot ? from + v : from); end.push(from + v);
            acc.set(slot, from + v);
        } else if (dot) {
            base.push(v); end.push(v);
        } else {
            base.push(0); end.push(v);
        }
        lo.push(dot ? slots[P + 'pos'][r] : slots[P + 'lo'][r]);
        hi.push(dot ? slots[P + 'pos'][r] : slots[P + 'hi'][r]);
    }
    const out = {};
    out[P + 'pos'] = slots[P + 'pos'].slice();
    out[P + 'lo'] = lo;
    out[P + 'hi'] = hi;
    out[P + 'base'] = base;
    out[P + 'end'] = end;
    out[P + 'mid'] = base.map((b, i) => (b + end[i]) / 2);
    out[P + 'value'] = value;
    out[P + 'text'] = text;
    out[P + 'stat'] = slots[P + 'stat'].slice();
    out[P + 'n'] = cnt;
    for (const g of ['g1', 'g2', 'g3', 'yvar', 'series', 'slot', 'key']) {
        out[P + g] = slots[P + g].slice();
    }
    if (hasci) { out[P + 'ci_lo'] = cil; out[P + 'ci_hi'] = cih; }
    if (isbox) { for (const c in bx) out[P + c] = bx[c]; }
    out[P + 'members'] = members;
    return out;
}
// A box layer's second table (WP-53 BX-1, D105): one row per value
// outside the adjacent values, in the shapes' row order -- where it is
// drawn (pos on the category axis, value), its text, its box's series,
// key, group labels and series label, and the one data row behind it
// (members, so a click on the marker selects that row).  No row under
// flags.nooutsides.
function dash_shapes_outside(shapes, table, spec) {
    const P = spec.prefix + '_';
    const flags = spec.flags || {}, stats = spec.stats || [];
    const formats = spec.formats || {}, storage = spec.storage || {};
    const SEP = String.fromCharCode(31);
    const byKey = new Map(table.map(r => [r.key, r]));
    const carried = ['pos', 'series', 'key', 'slot', 'g1', 'g2', 'g3', 'yvar', 'stat'];
    const out = {};
    for (const c of carried.concat(['value', 'text', 'n', 'members'])) out[P + c] = [];
    if (flags.nooutsides) return out;
    const keys = shapes[P + 'key'];
    for (let r = 0; r < keys.length; r++) {
        const rec = byKey.get(keys[r]);
        if (!rec || !rec.box) continue;
        const s = stats[Number(keys[r].split(SEP).pop())] || ['', ''];
        for (let k = 0; k < rec.box.out_v.length; k++) {
            for (const c of carried) out[P + c].push(shapes[P + c][r]);
            out[P + 'value'].push(rec.box.out_v[k]);
            out[P + 'text'].push(dash_kpi_text(rec.box.out_v[k],
                formats[s[1]] || '%9.0g', null, storage[s[1]]));
            out[P + 'n'].push(1);
            out[P + 'members'].push([rec.box.out_id[k]]);
        }
    }
    return out;
}
// The value axis's reach over the shapes: their bases and ends, and 0
// unless spec.exclude0.  [min, max]; [0, 0] when nothing is drawn.
function dash_shapes_reach(shapes, spec) {
    const P = spec.prefix + '_';
    let lo = Infinity, hi = -Infinity;
    for (const c of [P + 'base', P + 'end', P + 'ci_lo', P + 'ci_hi',
                     P + 'adj_lo', P + 'adj_hi', P + 'out_lo', P + 'out_hi']) {
        for (const v of (shapes[c] || [])) {
            if (typeof v === 'number' && isFinite(v)) {
                if (v < lo) lo = v;
                if (v > hi) hi = v;
            }
        }
    }
    if ((!spec.exclude0 && spec.kind !== 'box') || lo === Infinity) {
        if (0 < lo) lo = 0;
        if (0 > hi) hi = 0;
    }
    return [lo, hi];
}
// Bars' places (PD-52.8), in bar widths, and their columns: {shapes,
// axis}.  Every combination of the category levels has a slot for each
// series, drawn or not; under flags.nofill only the combinations the
// table holds.  The first shape's centre is at outer_gap + 0.5; the next
// is 1 further plus the gap of what changed: bar_gap between the series
// of one category, group_gap between innermost categories, supgroup_gap
// between outer ones (a level's own gap() replaces or multiplies its
// gap); under flags.stack the series of a category share one slot.  A
// category's tick is midway between its first and last slot.
function dash_shapes_place_bar(table, groups, spec) {
    const SEP = String.fromCharCode(31);
    const P = spec.prefix + '_';
    const flags = spec.flags || {}, stats = spec.stats || [];
    const geo = Object.assign(spec.kind === 'box'
        ? {bar_gap: 33, group_gap: 100, supgroup_gap: 200, outer_gap: 20}
        : {bar_gap: 0, group_gap: 67, supgroup_gap: 200, outer_gap: 20},
        spec.geometry || {});
    const C = groups.cats, S = groups.series, L = C.length;
    const yp = (groups.ypos === undefined || groups.ypos === null) ? -1 : groups.ypos;
    const ytext = groups.ytext || [];
    const gap_of = function (lv, dflt) {
        const g = lv && lv.opt ? lv.opt.gap : null;
        if (!g) return dflt / 100;
        return g[0] === 'mul' ? dflt / 100 * g[1] : g[1] / 100;
    };
    const sgap = gap_of(S, geo.bar_gap);
    const cgap = C.map((lv, h) => gap_of(lv, h === 0 ? geo.group_gap : geo.supgroup_gap));
    const have = new Set(), haveS = new Set();
    for (const r of table) {
        have.add(r.cat.join(SEP));
        haveS.add(r.cat.concat([String(r.s)]).join(SEP));
    }
    // The category combinations, outermost level varying slowest.
    let combos = [[]];
    for (let h = L - 1; h >= 0; h--) {
        const next = [];
        for (const c of combos) {
            for (let a = 0; a < C[h].cats.length; a++) {
                const w = c.slice();
                w[h] = a;
                next.push(w);
            }
        }
        combos = next;
    }
    const slots = {};
    for (const c of ['key', 'slot', 'series', 'pos', 'lo', 'hi', 'g1', 'g2',
                     'g3', 'yvar', 'stat']) slots[P + c] = [];
    const outer = geo.outer_gap / 100;
    let pos = 0, slot = -1, prev = null, any = false;
    const centres = [];
    for (const combo of combos) {
        const ck = combo.map((a, h) => C[h].cats[a].key);
        if (flags.nofill && L && !have.has(ck.join(SEP))) continue;
        let first = true;
        for (let si = 0; si < S.cats.length; si++) {
            if (flags.nofill && S.src === 'over' &&
                    !haveS.has(ck.concat([String(si)]).join(SEP))) continue;
            if (!any) {
                pos = outer + 0.5; slot = 0; any = true;
            } else if (first) {
                let h = 0;
                for (let q = L - 1; q >= 0; q--) {
                    if (prev[q] !== combo[q]) { h = q; break; }
                }
                pos += 1 + (L ? cgap[h] : sgap); slot += 1;
            } else if (!flags.stack) {
                pos += 1 + sgap; slot += 1;
            }
            first = false;
            // The y variable is the series' own (in the order typed, so a
            // variable keeps its colour when yvaroptions() moves it), or
            // the category level at ypos, or the only one.
            let y = S.src === 'y' ? Number(S.cats[si].key) : 0, okeys = ck;
            if (yp >= 0) { y = Number(ck[yp]); okeys = ck.filter((_k, q) => q !== yp); }
            if (S.src === 'over') okeys = [S.cats[si].key].concat(okeys);
            const st = stats[y] || ['', '', ''];
            slots[P + 'key'].push(okeys.concat([String(y)]).join(SEP));
            slots[P + 'slot'].push(slot);
            slots[P + 'series'].push(S.src === 'y' ? y : si);
            slots[P + 'pos'].push(pos);
            slots[P + 'lo'].push(pos - 0.5);
            slots[P + 'hi'].push(pos + 0.5);
            for (let h = 0; h < 3; h++) {
                slots[P + 'g' + (h + 1)].push(h < L ? C[h].cats[combo[h]].text : '');
            }
            slots[P + 'yvar'].push(S.src === 'over' ? S.cats[si].text
                : (ytext[y] !== undefined ? ytext[y]
                    : (st[2] || dash_shapes_stat_text(st))));
            slots[P + 'stat'].push(dash_shapes_stat_text(st));
            centres.push({combo: combo, pos: pos});
        }
        prev = combo;
    }
    const levels = C.map(function (lv, h) {
        const ticks = [], labels = [];
        let run = null;
        const same = (a, b) => { for (let q = h; q < L; q++) { if (a[q] !== b[q]) return false; } return true; };
        for (const c of centres) {
            if (run && same(run.combo, c.combo)) { run.b = c.pos; continue; }
            if (run) { ticks.push((run.a + run.b) / 2); labels.push(lv.cats[run.combo[h]].text); }
            run = {combo: c.combo, a: c.pos, b: c.pos};
        }
        if (run) { ticks.push((run.a + run.b) / 2); labels.push(lv.cats[run.combo[h]].text); }
        // catlabellist(): only the labels at these 1-based places.
        const only = lv.opt && lv.opt.only;
        return {'var': lv['var'], title: lv.title, ticks: ticks,
                labels: only ? labels.map((t, i) => only.indexOf(i + 1) >= 0 ? t : '') : labels,
                src: lv.src, k: lv.k};
    });
    // showyvars: every bar named by its series, a row inside the levels'.
    const bar_row = (flags.showyvars && !flags.stack)
        ? {ticks: slots[P + 'pos'].slice(), labels: slots[P + 'yvar'].slice()}
        : null;
    // The axis turned round: yvaroptions(reverse) with the y variables
    // as the series turns bars and labels, and so does an over()'s
    // axis(reverse) (gbar_option_geometry_truth.json o_axrev, o_yvrev).
    const turn = C.some(lv => lv.opt && lv.opt.axis_reverse);
    const mirror = turn !== !!(S.src === 'y' && S.opt && S.opt.reverse);
    const shapes = dash_shapes_fill(slots, table, spec);
    const texts = Array.from(new Set(slots[P + 'stat']));
    const reach = dash_shapes_reach(shapes, spec);
    return {shapes: shapes, axis: {
        orient: spec.orient === 'h' ? 'h' : 'v', levels: levels,
        bar_row: bar_row, mirror: mirror,
        range: [0, any ? pos + 0.5 + outer : 1 + 2 * outer], width: 1,
        slots: slot + 1,
        // Stata titles the value axis with the one statistic drawn,
        // "percent" under percentages, and not at all for several.
        value_title: flags.percentages ? 'percent'
            : (texts.length === 1 ? texts[0] : ''),
        value_min: reach[0], value_max: reach[1], stale: false, notes: [],
        series: {src: S.src, 'var': S['var'], title: S.title,
                 labels: S.src === 'y' ? ytext.slice() : S.cats.map(c => c.text)}}};
}
// ---- WP-53 PE-1: a pie's slices (graph pie) ----
// The slices' columns over a layout: `slots' holds one row per slice
// (key, slot, series, the label yvar, the statistic's name) and each row
// takes its record's sum or frequency, text, row count and members; a
// slice with no record, or with a sum that is no positive number, is 0.
// A slice's share is its value over the slices' total, `pct' the share as
// Stata's plabel(, percent) writes it ("2.899%").  The angles are Bokeh's,
// radians counter-clockwise from three o'clock: the first slice starts at
// pie.angle0 degrees (90, twelve o'clock; any number, read modulo 360)
// and the slices run clockwise, or counter-clockwise under pie.counter
// (noclockwise); a0 < a1 are a slice's two edges and amid its middle.
// Every slice has the centre (cx, cy) = (0, 0) and the radius rad = 1
// (measured: test/fixtures/pie_geometry_truth.json).  Stata draws each
// edge at a whole degree; these are the exact shares (D110).  wsum is
// what a weighted frequency sums to (dash_shapes_pie).
// pie.explode ({all: e, by: {"<place>": e}}, e in percent of the
// unexploded pie's diameter) pulls slices out: the radius shrinks by the
// largest distance and an exploded slice's centre moves its distance
// along its middle angle.  pie.labels ([{which, type, texts, fmt, gap,
// outside}], which 0 for every slice or a drawn place from 1) writes for
// label k the columns lx<k>, ly<k> and lt<k>: the text's centre, 2/3 of
// the radius (outside: the radius) plus gap from the slice's own centre
// along its middle angle, and the text -- the slice's sum or percent in
// fmt (%6.4g of the value as a float, as Stata writes it), its name, or
// the texts as lines; '' and no place for a slice the label is not for
// and for a slice of nothing.  A label's `turn' (radians) is the angle
// of its first text, column la<k>, 0 for the others.
// pie.hole (dash donut: a share of the radius, 0 to under 1) adds the
// column rin, each slice's inner radius, and a label that is not
// outside then stands in the middle of the ring.  pie.total ({text})
// adds the one text of the hole, columns tx, ty and tt, on the first
// slice's row at the unexploded centre: the text typed, or with none
// the slices' total as a slice's value is written.
function dash_shapes_pie_fill(slots, table, spec, wsum) {
    const SEP = String.fromCharCode(31);
    const P = spec.prefix + '_';
    const pie = spec.pie || {};
    const stats = spec.stats || [];
    const formats = spec.formats || {}, storage = spec.storage || {};
    const byKey = new Map(table.map(r => [r.key, r]));
    const keys = slots[P + 'key'], n = keys.length;
    const value = [], text = [], cnt = [], members = [];
    let total = 0;
    for (let r = 0; r < n; r++) {
        const rec = byKey.get(keys[r]);
        const s = stats[Number(keys[r].split(SEP).pop())] || ['', ''];
        // A weighted frequency is the record's share of the weights
        // (the engine's percent) of their sum.
        const raw = !rec ? NaN : s[0] === 'percent' ? rec.value * wsum / 100
            : rec.value;
        const v = (typeof raw === 'number' && isFinite(raw) && raw > 0) ? raw : 0;
        value.push(v);
        total += v;
        cnt.push(rec ? rec.n : 0);
        members.push(rec ? rec.members : []);
        text.push(dash_kpi_text(v, s[1] ? (formats[s[1]] || '%9.0g') : '%9.0g',
            null, s[1] ? storage[s[1]] : undefined));
    }
    const deg = Number((pie.angle0 === undefined || pie.angle0 === null)
        ? 90 : pie.angle0);
    const from0 = ((((isFinite(deg) ? deg : 90) % 360) + 360) % 360) * Math.PI / 180;
    const dir = pie.counter ? 1 : -1;
    const share = [], pct = [], a0 = [], a1 = [], amid = [];
    let cum = 0;
    for (let r = 0; r < n; r++) {
        const sh = total > 0 ? value[r] / total : 0;
        const from = from0 + dir * 2 * Math.PI * cum;
        const to = from0 + dir * 2 * Math.PI * (cum + sh);
        share.push(sh);
        pct.push(dash_fmt_text(Math.fround(100 * sh), '%6.4g').trim() + '%');
        a0.push(Math.min(from, to));
        a1.push(Math.max(from, to));
        amid.push((from + to) / 2);
        cum += sh;
    }
    const out = {};
    for (const g of ['pos', 'lo', 'hi', 'g1', 'g2', 'g3', 'yvar', 'stat',
                     'series', 'slot', 'key']) out[P + g] = slots[P + g].slice();
    out[P + 'value'] = value;
    out[P + 'text'] = text;
    out[P + 'n'] = cnt;
    out[P + 'share'] = share;
    out[P + 'pct'] = pct;
    out[P + 'a0'] = a0;
    out[P + 'a1'] = a1;
    out[P + 'amid'] = amid;
    const ex = pie.explode || {};
    const exOf = function (r) {
        const own = ex.by ? ex.by[String(r + 1)] : undefined;
        const v = Number(own === undefined || own === null ? ex.all : own);
        return v > 0 ? v / 50 : 0;
    };
    let far = 0;
    for (let r = 0; r < n; r++) far = Math.max(far, exOf(r));
    const R = Math.max(0, 1 - far);
    const cx = amid.map((a, r) => exOf(r) * Math.cos(a));
    const cy = amid.map((a, r) => exOf(r) * Math.sin(a));
    out[P + 'cx'] = cx;
    out[P + 'cy'] = cy;
    out[P + 'rad'] = value.map(() => R);
    const hole = (pie.hole === undefined || pie.hole === null) ? 0
        : Math.min(0.99, Math.max(0, Number(pie.hole) || 0));
    if (pie.hole !== undefined && pie.hole !== null) out[P + 'rin'] = value.map(() => R * hole);
    if (pie.total) {
        const s0 = stats[0] || ['', ''];
        const whole = pie.total.text ? String(pie.total.text)
            : dash_kpi_text(total, s0[1] ? (formats[s0[1]] || '%9.0g') : '%9.0g',
                null, s0[1] ? storage[s0[1]] : undefined);
        out[P + 'tx'] = value.map((v, r) => r === 0 ? 0 : NaN);
        out[P + 'ty'] = value.map((v, r) => r === 0 ? 0 : NaN);
        out[P + 'tt'] = value.map((v, r) => r === 0 ? whole : '');
    }
    (pie.labels || []).forEach(function (L, k) {
        const d = (L.outside ? R : hole > 0 ? R * (1 + hole) / 2 : R * 2 / 3) + (Number(L.gap) || 0) / 50;
        const fmt = L.fmt || '%6.4g';
        const lt = [];
        for (let r = 0; r < n; r++) {
            const on = (!L.which || L.which === r + 1) && value[r] > 0;
            lt.push(!on ? ''
                : L.type === 'sum' ? dash_fmt_text(Math.fround(value[r]), fmt).trim()
                : L.type === 'percent' ? dash_fmt_text(Math.fround(100 * share[r]), fmt).trim() + '%'
                : L.type === 'name' ? String(slots[P + 'yvar'][r])
                : (L.texts || []).join(String.fromCharCode(10)));
        }
        // orientation() turns the first label alone (measured).
        if (L.turn) {
            const first = lt.findIndex(t => t !== '');
            out[P + 'la' + k] = lt.map((t, r) => r === first ? Number(L.turn) : 0);
        }
        // No text, no place: a box round nothing is not drawn.
        out[P + 'lx' + k] = amid.map((a, r) => lt[r] === '' ? NaN : cx[r] + d * Math.cos(a));
        out[P + 'ly' + k] = amid.map((a, r) => lt[r] === '' ? NaN : cy[r] + d * Math.sin(a));
        out[P + 'lt' + k] = lt;
    });
    out[P + 'members'] = members;
    return out;
}
// over() of several variables (graph pie, over(rep78 foreign): one slice
// a combination that has rows, in the variables' order, named by the
// values' texts with a space between, as Stata keys them).  The level's
// `vars' are [[name, labels or null], ...]; the answer is [frame, spec]
// with one column more, the combination's text key of every row (the
// values' keys joined, so a slice keeps its identity under a filter),
// and the level turned into one over() of that column whose `order' and
// `labels' the pie reads.  A row missing one of the variables has no
// combination unless flags.missing.  A spec of one variable an over()
// comes back as it is.
function dash_shapes_pie_over(frame, spec) {
    const o = (spec.over || [])[0];
    const vars = o && o[1] && o[1].vars;
    if (!vars || vars.length < 2) return [frame, spec];
    const SEP = String.fromCharCode(30);
    const formats = spec.formats || {};
    const cols = vars.map(v => frame[v[0]]);
    const n = cols[0].length, col = new Array(n), seen = new Map();
    const keep = !!(spec.flags || {}).missing;
    for (let i = 0; i < n; i++) {
        const vals = cols.map(c => c[i]);
        if (!keep && vals.some(dash_shapes_missing)) { col[i] = null; continue; }
        const key = vals.map(dash_shapes_key).join(SEP);
        col[i] = key;
        if (!seen.has(key)) seen.set(key, vals);
    }
    const cmp = function (a, b) {
        const ma = dash_shapes_missing(a), mb = dash_shapes_missing(b);
        if (ma || mb) return (ma ? 1 : 0) - (mb ? 1 : 0);
        return a < b ? -1 : (a > b ? 1 : 0);
    };
    const keys = Array.from(seen.keys()).sort(function (a, b) {
        const va = seen.get(a), vb = seen.get(b);
        for (let k = 0; k < va.length; k++) {
            const c = cmp(va[k], vb[k]);
            if (c) return c;
        }
        return 0;
    });
    const labels = {};
    for (const key of keys) {
        labels[key] = seen.get(key).map(function (v, k) {
            const lab = vars[k][1], kk = dash_shapes_key(v);
            if (lab && lab[kk] !== undefined && lab[kk] !== null) return String(lab[kk]);
            if (dash_shapes_missing(v)) return kk;
            return (typeof v === 'number' && formats[vars[k][0]])
                ? dash_fmt_text(v, formats[vars[k][0]]).trim() : String(v);
        }).join(' ');
    }
    const name = spec.prefix + '_over';
    const f2 = Object.assign({}, frame);
    f2[name] = col;
    const opt = Object.assign({}, o[1], {labels: labels, order: keys});
    delete opt.vars;
    return [f2, Object.assign({}, spec, {over: [[name, opt]]})];
}
// A pie's slices and what names them: {shapes, axis} as dash_agg_shapes
// answers.  One slice a series of the shape rule -- a y variable's sum
// (graph pie v1 v2 ...), or a category of the one over() with the sum of
// the one variable or, with no variable, its frequency -- in the
// series' drawn order (dash_shapes_sort: sort and descending are the
// over()'s or the y variables' sort {by: "index"} and descending).  A
// slice's colour and legend key go by its drawn place (`series').  The
// axis holds no level: series.labels are the keys' texts, value_title the
// one statistic's name.  With spec.keep the slices, their order and
// their labels are the build's, a slice with no row left kept at 0
// (D107), and axis.stale says whether a fresh pie of these rows would
// show other slices or another order.
function dash_shapes_pie(frame0, spec0) {
    const SEP = String.fromCharCode(31);
    const both = dash_shapes_pie_over(frame0, spec0);
    const frame = both[0], spec = both[1];
    const P = spec.prefix + '_';
    const stats = spec.stats || [];
    const rows = dash_shapes_rows(frame, spec);
    // A weighted frequency: Stata's sum of the weights, an aweight's
    // scaled to sum to the rows counted (measured, pie_rules_truth.json).
    let wsum = rows.length;
    if (spec.weights && spec.weights.kind !== 'aweight') {
        const wv = frame[spec.weights['var']] || [];
        wsum = 0;
        for (const i of rows) wsum += Number(wv[i]) || 0;
    }
    const found = dash_shapes_groups(frame, spec, rows);
    const table = dash_shapes_table(frame, spec, found, rows);
    const S = dash_shapes_sort(frame, spec, found, rows, table).series;
    const first = spec.over && spec.over[0] && spec.over[0][1];
    if (first && first.order && !first.sort) {
        // Combinations stand in their variables' order, not their keys'.
        const at = new Map(first.order.map((k, i) => [k, i]));
        S.cats.sort((a, b) => at.get(a.key) - at.get(b.key));
        if (first.descending) S.cats.reverse();
    }
    const slots = {};
    for (const c of ['key', 'slot', 'series', 'pos', 'lo', 'hi', 'g1', 'g2',
                     'g3', 'yvar', 'stat']) slots[P + c] = [];
    S.cats.forEach(function (c, i) {
        const y = S.src === 'y' ? Number(c.key) : 0;
        const st = stats[y] || ['', '', ''];
        slots[P + 'key'].push(S.src === 'over' ? c.key + SEP + '0' : String(y));
        slots[P + 'slot'].push(i);
        slots[P + 'series'].push(i);
        for (const g of ['pos', 'lo', 'hi']) slots[P + g].push(i);
        for (const g of ['g1', 'g2', 'g3']) slots[P + g].push('');
        slots[P + 'yvar'].push(c.text);
        slots[P + 'stat'].push(st[1] ? dash_shapes_stat_text(st) : 'frequency');
    });
    const texts = Array.from(new Set(slots[P + 'stat']));
    const fresh = {shapes: dash_shapes_pie_fill(slots, table, spec, wsum), axis: {
        orient: 'v', levels: [], bar_row: null, mirror: false,
        range: [0, 1], width: 1, slots: S.cats.length,
        value_title: texts.length === 1 ? texts[0] : '',
        value_min: 0, value_max: 1, stale: false, notes: [],
        series: {src: S.src, 'var': S['var'], title: S.title,
                 labels: S.cats.map(c => c.text)}}};
    if (!spec.keep) return fresh;
    const K = P + 'key';
    const shapes = dash_shapes_pie_fill(spec.keep.slots, table, spec, wsum);
    const a = fresh.shapes[K], b = shapes[K];
    let stale = a.length !== b.length;
    for (let i = 0; !stale && i < a.length; i++) stale = a[i] !== b[i];
    return {shapes: shapes,
            axis: Object.assign({}, spec.keep.axis, {stale: stale})};
}
// The columns of one command form's layers (WP-54 TR-54.6): the function
// of DASH_CMD for key over frame (equal-length columns by variable name,
// with the row-id column spec.row_id) for spec.  The build and the filter
// callback both call this, so a page's first picture and its picture
// after a filter move are one calculation.  Throws for a key with no
// function.
function dash_cmd_data(key, frame, spec) {
    const fn = DASH_CMD[key];
    if (typeof fn !== "function") throw new Error("dash: no command form " + key);
    return fn(frame, spec);
}
// The positions of the rows a command form counts, in the order of
// spec.var's value and then of the rows: those whose value is a number,
// and, with spec.rows (row ids), are among them.
function dash_cmd_rows(frame, spec) {
    const y = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const keep = spec.rows ? new Set(spec.rows) : null;
    const idx = [];
    for (let i = 0; i < y.length; i++) {
        const v = y[i];
        if (v === null || v === undefined || !Number.isFinite(v)) continue;
        if (keep && !keep.has(rid[i])) continue;
        idx.push(i);
    }
    idx.sort((a, b) => (y[a] - y[b]) || (a - b));
    return idx;
}
// Stata's quantile (quantile.ado): the values in order, held as floats,
// against the fraction of the data (i - 0.5)/N, and the reference line
// through the first and the last, first + i (last - first)/N.  Columns
// P_q, P_f, P_ref, P_members (the one row behind each point) and the
// variable's own.
function dash_c_quantile(frame, spec) {
    const P = spec.prefix + "_";
    const y = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const idx = dash_cmd_rows(frame, spec), n = idx.length;
    const out = {};
    const q = [], f = [], ref = [], members = [], own = [];
    const lo = n ? Math.fround(y[idx[0]]) : 0, hi = n ? Math.fround(y[idx[n - 1]]) : 0;
    for (let k = 0; k < n; k++) {
        q.push(Math.fround(y[idx[k]]));
        f.push(Math.fround((k + 1 - 0.5) / n));
        ref.push(Math.fround(lo + (k + 1) * ((hi - lo) / n)));
        members.push([rid[idx[k]]]);
        own.push(y[idx[k]]);
    }
    out[P + "q"] = q; out[P + "f"] = f; out[P + "ref"] = ref;
    out[P + "members"] = members; out[spec.var] = own;
    return out;
}
// Stata's invchi2(df, p): the value whose chi-squared distribution
// function is p, by bisection on dash_gammainc_p(df/2, x/2); 0 for
// p <= 0, NaN for p >= 1 or df <= 0.
function dash_invchi2(df, p) {
    if (!(df > 0) || !(p < 1)) return NaN;
    if (!(p > 0)) return 0;
    const a = df / 2;
    let lo = 0, hi = Math.max(1, df);
    while (dash_gammainc_p(a, hi / 2) < p) { lo = hi; hi *= 2; if (hi > 1e300) break; }
    for (let i = 0; i < 2000; i++) {
        const mid = 0.5 * (lo + hi);
        if (mid === lo || mid === hi) break;
        if (dash_gammainc_p(a, mid / 2) < p) lo = mid; else hi = mid;
    }
    return 0.5 * (lo + hi);
}
// Stata's probability and quantile plots (qnorm.ado, pnorm.ado, qchi.ado,
// pchi.ado), kind one of qnorm, pnorm, qchi, pchi.  The values in order,
// i = 1..N, P = i/(N + 1); every plotted number held as a float:
//   qnorm  the value against invnormal(P) sd + mean
//   pnorm  normal((value - mean)/sd) against P
//   qchi   the value against invchi2(df, P)
//   pchi   chi2(df, value) against P
// with the mean and sd of the values counted.  The reference line is
// y = x over the points' x.  Columns P_y, P_x, P_ref, P_members (the one
// row behind each point) and the variable's own.
function dash_c_prob(frame, spec, kind) {
    const P = spec.prefix + "_";
    const v = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const idx = dash_cmd_rows(frame, spec), n = idx.length;
    const df = Number(spec.df);
    let mean = 0, sd = NaN;
    if (kind === "qnorm" || kind === "pnorm") {
        for (let k = 0; k < n; k++) mean += v[idx[k]];
        mean = n ? mean / n : NaN;
        let ss = 0;
        for (let k = 0; k < n; k++) ss += (v[idx[k]] - mean) * (v[idx[k]] - mean);
        sd = n > 1 ? Math.sqrt(ss / (n - 1)) : NaN;
    }
    const y = [], x = [], members = [], own = [];
    for (let k = 0; k < n; k++) {
        const val = v[idx[k]], p = (k + 1) / (n + 1);
        let yy = val, xx = p;
        if (kind === "qnorm") xx = dash_invnormal(Math.fround(p)) * sd + mean;
        else if (kind === "pnorm") yy = dash_norm_cdf((val - mean) / sd);
        else if (kind === "qchi") xx = dash_invchi2(df, p);
        else yy = val > 0 ? dash_gammainc_p(df / 2, val / 2) : (val === 0 ? 0 : NaN);
        yy = Math.fround(yy); xx = Math.fround(xx);
        y.push(Number.isFinite(yy) ? yy : null);
        x.push(Number.isFinite(xx) ? xx : null);
        members.push([rid[idx[k]]]);
        own.push(val);
    }
    const out = {};
    out[P + "y"] = y; out[P + "x"] = x; out[P + "ref"] = x.slice();
    out[P + "members"] = members; out[spec.var] = own;
    return out;
}
function dash_c_qnorm(frame, spec) { return dash_c_prob(frame, spec, "qnorm"); }
function dash_c_pnorm(frame, spec) { return dash_c_prob(frame, spec, "pnorm"); }
function dash_c_qchi(frame, spec) { return dash_c_prob(frame, spec, "qchi"); }
function dash_c_pchi(frame, spec) { return dash_c_prob(frame, spec, "pchi"); }
// Stata's qqplot (qqplot.ado): the two variables' values among the kept
// rows, each in order and held as a float, paired rank by rank.  The
// variable with more values is read at the other's positions: at rank k
// of n its place among its N values is (k - 0.5) N/n + 0.5, whose whole
// part is the lower neighbour and whose rest, a float, the share of the
// upper.  The reference line is y = x over the points' x.  Columns P_y,
// P_x, P_ref, P_members (the rows behind each point) and spec.var's own.
function dash_c_qqplot(frame, spec) {
    const P = spec.prefix + "_";
    const rid = frame[spec.row_id] || [];
    const keep = spec.rows ? new Set(spec.rows) : null;
    const side = function (col) {
        const idx = [];
        for (let i = 0; i < col.length; i++) {
            const v = col[i];
            if (v === null || v === undefined || !Number.isFinite(v)) continue;
            if (keep && !keep.has(rid[i])) continue;
            idx.push(i);
        }
        idx.sort((a, b) => (col[a] - col[b]) || (a - b));
        return idx;
    };
    const yc = frame[spec.var] || [], xc = frame[spec.xvar] || [];
    const yi = side(yc), xi = side(xc);
    const n = Math.min(yi.length, xi.length);
    const at = function (col, idx, k) {
        const old = idx.length;
        if (old === n) return [Math.fround(col[idx[k - 1]]), [rid[idx[k - 1]]]];
        const pos = (k - 0.5) * old / n + 0.5, lo = Math.trunc(pos);
        const frac = Math.fround(0.5 + (k - 0.5) * old / n - lo);
        const a = Math.fround(col[idx[lo - 1]]);
        const b = lo < old ? Math.fround(col[idx[lo]]) : NaN;
        return [Math.fround((1 - frac) * a + frac * b),
                lo < old ? [rid[idx[lo - 1]], rid[idx[lo]]] : [rid[idx[lo - 1]]]];
    };
    const y = [], x = [], members = [];
    for (let k = 1; k <= n; k++) {
        const a = at(yc, yi, k), b = at(xc, xi, k);
        y.push(Number.isFinite(a[0]) ? a[0] : null);
        x.push(Number.isFinite(b[0]) ? b[0] : null);
        members.push(a[1].concat(b[1]));
    }
    const out = {};
    out[P + "y"] = y; out[P + "x"] = x; out[P + "ref"] = x.slice();
    out[P + "members"] = members; out[spec.var] = y.slice();
    return out;
}
// Stata's symplot (symplot.ado): with the N values in order and their
// median, point i of the first half (i up to (N + 1)/2) is the distance
// of value N + 1 - i above the median against that of value i below it,
// each a float.  The reference line is y = x over the points' x.
// Columns P_y, P_x, P_ref, P_members (the two rows behind each point)
// and the variable's own.
function dash_c_symplot(frame, spec) {
    const P = spec.prefix + "_";
    const v = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const idx = dash_cmd_rows(frame, spec), n = idx.length;
    const y = [], x = [], members = [], own = [];
    if (n) {
        const h = Math.floor(n / 2);
        const med = n % 2 === 0 ? (v[idx[h - 1]] + v[idx[h]]) / 2 : v[idx[h]];
        const half = Math.floor((n + 1) / 2);
        for (let i = 1; i <= half; i++) {
            x.push(Math.abs(Math.fround(v[idx[i - 1]] - med)));
            y.push(Math.fround(v[idx[n - i]] - med));
            members.push(i - 1 === n - i ? [rid[idx[i - 1]]] : [rid[idx[i - 1]], rid[idx[n - i]]]);
            own.push(v[idx[i - 1]]);
        }
    }
    const out = {};
    out[P + "y"] = y; out[P + "x"] = x; out[P + "ref"] = x.slice();
    out[P + "members"] = members; out[spec.var] = own;
    return out;
}
// Stata's round(x, y): x in units of y, a half away from zero; x itself
// for y of 0.
function dash_round_to(x, y) {
    if (!y) return x;
    const q = x / y;
    return y * (q < 0 ? -Math.floor(-q + 0.5) : Math.floor(q + 0.5));
}
// Stata's spikeplot (spikeplot.ado): a spike for each distinct value
// (rounded to spec.round when that is not 0) of the kept rows, as high
// as the rows that hold it are many -- the sum of their weights with
// spec.wvar, a row of missing or zero weight left out.  spec.kind
// "fraction" divides by the sum over every row counted, "root" takes the
// square root.  Columns P_y, P_x (ascending), P_members (the rows behind
// each spike) and the variable's own (the spike's value).
function dash_c_spikeplot(frame, spec) {
    const P = spec.prefix + "_";
    const v = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const wc = spec.wvar ? (frame[spec.wvar] || []) : null;
    const keep = spec.rows ? new Set(spec.rows) : null;
    const unit = Number(spec.round) || 0;
    const at = new Map();
    let total = 0;
    for (let i = 0; i < v.length; i++) {
        const val = v[i];
        if (val === null || val === undefined || !Number.isFinite(val)) continue;
        if (keep && !keep.has(rid[i])) continue;
        let w = 1;
        if (wc) {
            w = wc[i];
            if (w === null || w === undefined || !Number.isFinite(w) || w === 0) continue;
        }
        const d = dash_round_to(val, unit);
        if (!at.has(d)) at.set(d, {w: 0, m: []});
        const g = at.get(d);
        g.w += w; g.m.push(rid[i]);
        total += w;
    }
    const xs = Array.from(at.keys()).sort((a, b) => a - b);
    const y = [], members = [];
    for (const d of xs) {
        const g = at.get(d);
        let h = g.w;
        if (spec.kind === "fraction") h = h / total;
        else if (spec.kind === "root") h = Math.sqrt(h);
        y.push(Number.isFinite(h) ? h : null);
        members.push(g.m);
    }
    const out = {};
    out[P + "y"] = y; out[P + "x"] = xs; out[P + "members"] = members;
    out[spec.var] = xs.slice();
    return out;
}
// Stata's grmeanby (grmeanby.ado): for each variable of spec.factors (a
// list; number i of it is at x = i) and each of its values among the kept
// rows, the mean -- the median with spec.stat "median" -- of spec.var
// over the rows that hold it, weighted by spec.wvar (a row of missing or
// zero weight is left out), held as a float.  A value's label is the
// text Stata wrote for it at the build (spec.f<i>v lists the values,
// spec.f<i>l<j> is the j-th's), its first eight characters when the
// variable is text.  spec.part "points": a row a value, the last
// variable's first; columns P_y, P_x, P_members and, under spec.var's
// name, the labels.  spec.part "line": the same rows with a row of no
// value between two variables', so the line joins one variable's means
// alone; columns P_y, P_x.
function dash_c_grmeanby(frame, spec) {
    const P = spec.prefix + "_";
    const v = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const wc = spec.wvar ? (frame[spec.wvar] || []) : null;
    const keep = spec.rows ? new Set(spec.rows) : null;
    const facs = String(spec.factors || "").split(" ").filter(s => s !== "");
    const rows = [];
    for (let i = 0; i < v.length; i++) {
        if (keep && !keep.has(rid[i])) continue;
        if (wc) {
            const w = wc[i];
            if (w === null || w === undefined || !Number.isFinite(w) || w === 0) continue;
        }
        rows.push(i);
    }
    const y = [], x = [], lab = [], members = [];
    const ly = [], lx = [];
    for (let f = facs.length; f >= 1; f--) {
        const col = frame[facs[f - 1]] || [];
        const at = new Map();
        for (const i of rows) {
            const g = col[i];
            if (g === null || g === undefined || g === "" || (typeof g === "number" && !Number.isFinite(g))) continue;
            if (!at.has(g)) at.set(g, []);
            at.get(g).push(i);
        }
        const levels = Array.from(at.keys()).sort((a, b) =>
            (typeof a === "number" && typeof b === "number") ? a - b : (String(a) < String(b) ? -1 : (String(a) > String(b) ? 1 : 0)));
        const known = String(spec["f" + f + "v"] === undefined ? "" : spec["f" + f + "v"]).split(" ").filter(s => s !== "").map(Number);
        if (lx.length && levels.length) { ly.push(null); lx.push(null); }
        for (const g of levels) {
            const vals = [], ws = [];
            for (const i of at.get(g)) {
                const val = v[i];
                if (val === null || val === undefined || !Number.isFinite(val)) continue;
                vals.push(val);
                if (wc) ws.push(wc[i]);
            }
            let m = NaN;
            if (vals.length) {
                if (spec.stat === "median") {
                    const o = vals.map((_, k) => k).sort((a, b) => (vals[a] - vals[b]) || (a - b));
                    const sv = o.map(k => vals[k]);
                    m = wc ? dash_wpctl(sv, o.map(k => ws[k]), 50) : dash_r_pctl(sv, 50);
                }
                else {
                    let sw = 0, sv = 0;
                    for (let k = 0; k < vals.length; k++) { const w = wc ? ws[k] : 1; sw += w; sv += w * vals[k]; }
                    m = sv / sw;
                }
            }
            m = Math.fround(m);
            let text = typeof g === "number" ? String(g) : String(g).slice(0, 8);
            if (typeof g === "number") {
                for (let j = 0; j < known.length; j++) {
                    if (known[j] === g || Math.abs(known[j] - g) <= 1e-12 * Math.abs(g)) {
                        const t = spec["f" + f + "l" + (j + 1)];
                        if (t !== undefined) text = String(t);
                        break;
                    }
                }
            }
            y.push(Number.isFinite(m) ? m : null); x.push(f); lab.push(text);
            members.push(at.get(g).map(i => rid[i]));
            ly.push(Number.isFinite(m) ? m : null); lx.push(f);
        }
    }
    const out = {};
    if (spec.part === "line") { out[P + "y"] = ly; out[P + "x"] = lx; return out; }
    out[P + "y"] = y; out[P + "x"] = x; out[P + "members"] = members;
    out[spec.var] = lab;
    return out;
}
// A number as a Stata macro holds it ("local x = <number>"): sixteen
// significant digits.
function dash_macro_num(x) {
    return Number.isFinite(x) ? Number(x.toPrecision(16)) : x;
}
// Stata's autocode(x, n, x0, x1): the upper end of the one of n equal
// parts of x0 to x1 that holds x; the first part's below x0, x1 above it.
function dash_autocode(x, n, x0, x1) {
    const step = (x1 - x0) / n;
    for (let i = 1; i < n; i++) {
        const b = x0 + i * step;
        if (x <= b) return b;
    }
    return x1;
}
// Stata's dotplot (dotplot.ado): a dot a value, stacked sideways where
// values share a place.  The columns are spec.list's variables (number k
// at x = k), or the one variable spec.var at the values of spec.over
// (a text variable's by the build's codes, spec.o<code> its texts) or at
// 1.  A value is held as a float and grouped (Group_y): to the unit
// (max - min)/ny rounded to the smallest gap between two values, the
// values as they are when that unit is below the gap or with spec.exact;
// spec.bounded takes autocode()'s ny parts instead; spec.ylog groups the
// logs.  Dot k of the N at one place stands k - 1 steps to the right of
// its column, or about it with spec.centre (k - (N + 1)/2), a step being
// the x range over nx; nx is spec.nx or int(columns x (largest step +
// columns^.3)).  One column that is not centred is drawn at k, the
// count.  spec.stat "mean" or "median": that of each column's values at
// every dot of it (P_m); spec.bar: the mean less and plus the standard
// deviation, or the quartiles (P_b1, P_b2).  Columns P_y, P_x, P_m,
// P_b1, P_b2, P_members (the row behind each dot) and, under spec.var's
// name, the bars' text "-".
function dash_c_dotplot(frame, spec) {
    const P = spec.prefix + "_";
    const rid = frame[spec.row_id] || [];
    const keep = spec.rows ? new Set(spec.rows) : null;
    const list = String(spec.list || spec.var).split(" ").filter(s => s !== "");
    const many = list.length > 1;
    const ov = (!many && spec.over) ? (frame[spec.over] || []) : null;
    const num = (v) => !(v === null || v === undefined || !Number.isFinite(v));
    let code = null;
    if (ov && spec.otext === "1") {
        code = new Map();
        for (const k in spec) {
            const m = /^o([0-9]+)$/.exec(k);
            if (m) code.set(String(spec[k]), Number(m[1]));
        }
    }
    const ys = [], xs = [], ids = [];
    for (let k = 0; k < list.length; k++) {
        const col = frame[list[k]] || [];
        for (let i = 0; i < col.length; i++) {
            if (!num(col[i])) continue;
            if (keep && !keep.has(rid[i])) continue;
            let x = many ? k + 1 : 1;
            if (ov) {
                const g = ov[i];
                if (code) {
                    x = (g === null || g === undefined) ? undefined : code.get(String(g));
                    if (x === undefined) continue;
                }
                else {
                    if (!num(g)) continue;
                    x = Math.fround(g);
                }
            }
            ys.push(Math.fround(col[i])); xs.push(x); ids.push(rid[i]);
        }
    }
    const n = ys.length;
    const centre = spec.centre === "1";
    const ylog = spec.ylog === "1", xlog = spec.xlog === "1";
    const cols = many ? list.length : new Set(xs).size;
    let xmin = Infinity, xmax = -Infinity, ymin = Infinity, ymax = -Infinity;
    for (let i = 0; i < n; i++) {
        if (xs[i] < xmin) xmin = xs[i];
        if (xs[i] > xmax) xmax = xs[i];
        if (ys[i] < ymin) ymin = ys[i];
        if (ys[i] > ymax) ymax = ys[i];
    }
    let xrange = xlog ? Math.log(xmax) - Math.log(xmin) : xmax - xmin;
    if (!(Math.abs(xrange) >= 1e-6)) xrange = 1;
    xrange = dash_macro_num(xrange);
    // The grouped values.
    let yc = ys.slice();
    if (spec.exact !== "1" && n) {
        const t = ylog ? Math.log : (v => v);
        const o = ys.slice().sort((a, b) => a - b);
        let gap = Infinity;
        for (let i = 1; i < n; i++) {
            const d = Math.fround(t(o[i]) - t(o[i - 1]));
            if (d > 0 && d < gap) gap = d;
        }
        const ny = Number(spec.ny);
        const lo = dash_macro_num(ymin), hi = dash_macro_num(ymax);
        const unit = ylog ? dash_macro_num((Math.log(hi) - Math.log(lo)) / ny) : (hi - lo) / ny;
        let prec = gap < Infinity ? dash_macro_num(gap) : 0;
        if (unit < prec) prec = 0;
        else prec = dash_macro_num(dash_round_to(unit, prec));
        const cut = spec.bounded === "1" && prec > 0;
        yc = ys.map(function (v) {
            let g;
            if (ylog) g = Math.exp(cut ? dash_autocode(Math.log(v), ny, Math.log(lo), Math.log(hi)) - unit / 2
                : dash_round_to(Math.log(v), prec));
            else g = cut ? dash_autocode(v, ny, lo, hi) - (hi - lo) / (2 * ny) : dash_round_to(v, prec);
            return Math.fround(g);
        });
    }
    // Each dot's number at its place.
    const count = new Map(), pos = new Array(n);
    for (let i = 0; i < n; i++) {
        const k = xs[i] + "|" + yc[i];
        const c = (count.get(k) || 0) + 1;
        count.set(k, c); pos[i] = c;
    }
    const step = new Array(n);
    let far = -Infinity;
    for (let i = 0; i < n; i++) {
        const N = count.get(xs[i] + "|" + yc[i]);
        step[i] = centre ? pos[i] - (N + 1) / 2 : pos[i] - 1;
        if (Number.isFinite(yc[i]) && step[i] > far) far = step[i];
    }
    let nx = Number(spec.nx) || 0;
    if (!nx) nx = Math.trunc(cols * ((centre ? 2 : 1) * far + Math.pow(cols, 0.3)));
    const per = dash_macro_num(nx / xrange);
    const one = !centre && cols === 1;
    const x = new Array(n);
    for (let i = 0; i < n; i++) {
        const v = one ? pos[i] : Math.fround(xlog ? Math.exp(Math.log(xs[i]) + step[i] / per) : xs[i] + step[i] / per);
        x[i] = Number.isFinite(v) ? v : null;
    }
    // The mean or median of a column, and its bars.
    const m = new Array(n).fill(null), b1 = new Array(n).fill(null), b2 = new Array(n).fill(null);
    if (spec.stat || spec.bar === "1") {
        const by = new Map();
        for (let i = 0; i < n; i++) {
            if (!by.has(xs[i])) by.set(xs[i], []);
            by.get(xs[i]).push(i);
        }
        const put = (a, i, v) => { a[i] = Number.isFinite(v) ? v : null; };
        for (const rows of by.values()) {
            const vals = rows.map(i => ys[i]).sort((a, b) => a - b);
            let sum = 0;
            for (const v of vals) sum += v;
            const mean = sum / vals.length;
            let mid = NaN, lo = NaN, hi = NaN;
            // average()'s egen function of the column (measured against
            // Stata's serset, dotplot_average_truth.json): one value a
            // column, or for pc, rank and std one a dot (own).
            const nv = vals.length;
            let own = null;
            const dev = (p) => { let t = 0; for (const v of vals) t += Math.pow(v - mean, p); return t; };
            const sdv = nv > 1 ? Math.sqrt(dev(2) / (nv - 1)) : NaN;
            const st = spec.stat;
            if (st === "mean") mid = mean;
            else if (st === "median" || st === "pctile") mid = dash_r_pctl(vals, 50);
            else if (st === "max") mid = vals[nv - 1];
            else if (st === "min") mid = vals[0];
            else if (st === "count") mid = nv;
            else if (st === "total") mid = sum;
            else if (st === "sd") mid = sdv;
            else if (st === "iqr") mid = dash_r_pctl(vals, 75) - dash_r_pctl(vals, 25);
            else if (st === "mdev") { let t = 0; for (const v of vals) t += Math.abs(v - mean); mid = t / nv; }
            else if (st === "mad") {
                const md = dash_r_pctl(vals, 50);
                mid = dash_r_pctl(vals.map(v => Math.abs(v - md)).sort((a, b) => a - b), 50);
            }
            else if (st === "skew") mid = (dev(3) / nv) * Math.pow(dev(2) / nv, -1.5);
            else if (st === "kurt") mid = (dev(4) / nv) * Math.pow(dev(2) / nv, -2);
            else if (st === "mode") {
                // The value met most often; none when two share the most.
                let best = 0, run = 0, tie = false;
                for (let j = 0; j < nv; j++) {
                    run = (j && vals[j] === vals[j - 1]) ? run + 1 : 1;
                    if (j + 1 < nv && vals[j + 1] === vals[j]) continue;
                    if (run > best) { best = run; mid = vals[j]; tie = false; }
                    else if (run === best) tie = true;
                }
                if (tie) mid = NaN;
            }
            else if (st === "pc") own = (v) => 100 * v / sum;
            else if (st === "std") own = (v) => (v - mean) / sdv;
            else if (st === "rank") {
                // A value's rank among the column's, the mean of the
                // places equal values hold.
                const at = new Map();
                for (let j = 0; j < nv; j++) {
                    const e = at.get(vals[j]);
                    if (e) e[1] = j + 1; else at.set(vals[j], [j + 1, j + 1]);
                }
                own = (v) => { const e = at.get(v); return (e[0] + e[1]) / 2; };
            }
            mid = Math.fround(mid);
            if (spec.bar === "1" && spec.stat === "mean") {
                let ss = 0;
                for (const v of vals) ss += (v - mean) * (v - mean);
                const sd = Math.fround(vals.length > 1 ? Math.sqrt(ss / (vals.length - 1)) : NaN);
                lo = Math.fround(mid - sd); hi = Math.fround(mid + sd);
            }
            else if (spec.bar === "1") {
                lo = Math.fround(dash_r_pctl(vals, 25)); hi = Math.fround(dash_r_pctl(vals, 75));
            }
            for (const i of rows) { put(m, i, own ? Math.fround(own(ys[i])) : mid); put(b1, i, lo); put(b2, i, hi); }
        }
    }
    const out = {};
    out[P + "y"] = yc.map(v => Number.isFinite(v) ? v : null);
    out[P + "x"] = x; out[P + "m"] = m; out[P + "b1"] = b1; out[P + "b2"] = b2;
    out[P + "members"] = ids.map(i => [i]);
    out[P + "nx"] = new Array(n).fill(nx);
    out[spec.var] = new Array(n).fill("-");
    return out;
}
// The rows a command form's curve is fitted to: spec.var's values that
// are numbers, among spec.rows when given, with spec.wvar's weights
// (a row whose weight is missing or not above 0 is left out); {x, w}
// in the rows' order, w null without a weight.
function dash_cmd_sample(frame, spec) {
    const y = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const wc = spec.wvar ? (frame[spec.wvar] || []) : null;
    const keep = spec.rows ? new Set(spec.rows) : null;
    const x = [], w = [];
    for (let i = 0; i < y.length; i++) {
        const v = y[i];
        if (v === null || v === undefined || !Number.isFinite(v)) continue;
        if (keep && !keep.has(rid[i])) continue;
        if (wc) {
            const wi = wc[i];
            if (wi === null || wi === undefined || !Number.isFinite(wi) || !(wi > 0)) continue;
            w.push(wi);
        }
        x.push(v);
    }
    return {x: x, w: wc ? w : null};
}
// Student's t density with df degrees of freedom at t (Stata's tden).
function dash_tden(df, t) {
    return Math.exp(dash_r_lgamma((df + 1) / 2) - dash_r_lgamma(df / 2)
        - 0.5 * Math.log(df * Math.PI) - ((df + 1) / 2) * Math.log(1 + t * t / df));
}
// The normal density of mean m and standard deviation s at each point of
// grid times area (Stata's normalden; a point is null when s is not above
// 0 or not a number, where Stata draws nothing).
function dash_cmd_normal(grid, m, s, area) {
    const ok = Number.isFinite(m) && Number.isFinite(s) && s > 0;
    return grid.map(v => ok
        ? area * Math.exp(-0.5 * ((v - m) / s) * ((v - m) / s)) / (s * Math.sqrt(2 * Math.PI))
        : null);
}
// Stata's histogram, normal (histogram.ado: fn_normden over the bars'
// range, scaled by area()): the normal density of the rows' mean and
// standard deviation (summarize, with the command's fweight spec.wvar)
// at 300 points from spec.lo to spec.hi -- the rows' own least and
// greatest value when those are not given (binrescale) -- times the
// bars' area: 1 for spec.kind density, the bin width spec.width for
// fraction, 100 times it for percent and the count times it for
// frequency.  Columns P_gx and P_normal.
// spec.part "labels" (addlabels): each bar's of some rows middle and height, P_bx and
// P_h, and the height again under the variable's own name, which the
// layer's marker labels read.  The bars are the build's -- spec.start,
// spec.width, spec.bin, counted as the bars are (dash_hist_counts) up to
// the bar that holds the rows' greatest value -- or, with spec.fit
// (binrescale under by()), the rows' own (dash_hist_grid over what was
// typed).
function dash_c_histogram(frame, spec) {
    const P = spec.prefix + "_";
    const s = dash_cmd_sample(frame, spec);
    const out = {};
    if (spec.part === "labels") {
        const num = (t) => (t === undefined || t === "") ? null : Number(t);
        let g0 = num(spec.start), gw = num(spec.width), nb = num(spec.bin);
        const bx = [], bh = [];
        if (s.x.length) {
            if (spec.fit) {
                const g = dash_hist_grid(s.x, s.w, spec.discrete === "1", num(spec.twidth), num(spec.tstart), num(spec.tbin));
                g0 = g.start; gw = g.width; nb = g.bin;
            } else {
                let hi = -Infinity;
                for (const v of s.x) if (v > hi) hi = v;
                nb = Math.max(1, Math.min(nb, Math.floor((hi - g0) / gw) + 1));
            }
            const c = dash_hist_counts(s.x, s.w, g0, gw, nb);
            let N = 0;
            for (const v of c) N += v;
            for (let b = 0; b < nb; b++) {
                // A bar of no rows has no label (Stata generates no bar).
                if (!(c[b] > 0)) continue;
                bx.push(g0 + gw * (b + 0.5));
                bh.push(spec.kind === "frequency" ? c[b] : spec.kind === "fraction" ? c[b] / N
                    : spec.kind === "percent" ? 100 * c[b] / N : c[b] / (N * gw));
            }
        }
        out[P + "bx"] = bx; out[P + "h"] = bh; out[spec.var] = bh.slice();
        return out;
    }
    let lo = Number(spec.lo), hi = Number(spec.hi);
    if (spec.lo === undefined || spec.lo === "" || !Number.isFinite(lo) || !Number.isFinite(hi)) {
        lo = Infinity; hi = -Infinity;
        for (const v of s.x) { if (v < lo) lo = v; if (v > hi) hi = v; }
    }
    if (!s.x.length || !(lo <= hi)) { out[P + "gx"] = []; out[P + "normal"] = []; return out; }
    const st = dash_stata_detail(s.x, s.w, s.w ? "fw" : null);
    const wd = Number(spec.width);
    const area = spec.kind === "frequency" ? st.N * wd : spec.kind === "fraction" ? wd
        : spec.kind === "percent" ? 100 * wd : 1;
    const grid = dash_linspace(lo, hi, 300);
    out[P + "gx"] = grid;
    out[P + "normal"] = dash_cmd_normal(grid, st.mean, st.sd, area);
    return out;
}
// Stata's kdensity command (kdensity.ado), the layers twoway's kdensity
// type does not draw.  spec.part "curves": the normal density (normal)
// and Student's t density with spec.df degrees of freedom (student()) of
// the rows' mean and standard deviation -- summarize with the command's
// weight, unweighted under an iweight -- at 300 points from spec.lo to
// spec.hi; columns P_gx, P_normal, P_student.  spec.part "at": the
// kernel density at the values of the variable spec.at (at()), every
// row's that is a number, in their order; the bandwidth is spec.bw when
// typed, else the rule's (dash_kde_bandwidth), the kernel spec.kernel;
// under an iweight the density is not divided by the weights' sum
// (_KDE).  Columns P_x, P_d.
function dash_c_kdensity(frame, spec) {
    const P = spec.prefix + "_";
    const s = dash_cmd_sample(frame, spec);
    const wt = spec.wtype || "";
    const out = {};
    if (spec.part === "at") {
        const a = (frame[spec.at] || []).filter(v => v !== null && v !== undefined && Number.isFinite(v));
        a.sort((p, q) => p - q);
        let h = (spec.bw === undefined || spec.bw === "") ? null : Number(spec.bw);
        if (h === null) h = dash_kde_bandwidth(s.x, wt === "iw" ? null : s.w, wt === "iw" ? null : (s.w ? wt : null));
        let d = [];
        if (s.x.length && h !== null) {
            d = dash_kde_density(s.x, a, h, spec.kernel || "epanechnikov", s.w);
            if (wt === "iw" && s.w) {
                let W = 0;
                for (const v of s.w) W += v;
                d = d.map(v => v * W);
            }
        } else {
            d = a.map(() => null);
        }
        out[P + "x"] = a; out[P + "d"] = Array.from(d);
        return out;
    }
    const lo = Number(spec.lo), hi = Number(spec.hi);
    if (!s.x.length || !(lo <= hi)) {
        out[P + "gx"] = []; out[P + "normal"] = []; out[P + "student"] = [];
        return out;
    }
    const st = dash_stata_detail(s.x, wt === "iw" ? null : s.w, (wt === "iw" || !s.w) ? null : wt);
    const grid = dash_linspace(lo, hi, 300);
    const df = Number(spec.df);
    const ok = Number.isFinite(st.mean) && Number.isFinite(st.sd) && st.sd > 0;
    out[P + "gx"] = grid;
    out[P + "normal"] = dash_cmd_normal(grid, st.mean, st.sd, 1);
    out[P + "student"] = grid.map(v => (ok && df > 0) ? dash_tden(df, (v - st.mean) / st.sd) / st.sd : null);
    return out;
}
// Stata's lpoly (lpoly.ado, _lpoly_work), the layers twoway's lpoly type
// does not draw: the smooth at a variable's values (spec.at, in order)
// and the confidence band, smooth -/+ invnormal(.5 (1 - level/100) +
// level/100) se.  The rows are spec.var (y) against spec.xvar that are
// both numbers, with spec.wvar's weights of spec.wtype (fw, aw).  The
// grid is at()'s values, else spec.n points from the least x to the
// greatest.  The bandwidth is spec.bw, else the rule of thumb; a
// variable's (spec.bwvar, with at()) is each point's own.  The pilot
// width is spec.pw, else 1.5 times the rule of thumb; the residual
// variance the pilot fit's, else spec.varv or spec.varvar's.  Columns
// P_gx, P_s, P_lo, P_hi; a point with no smooth or no standard error is
// null (a gap, cmissing(no)).
function dash_c_lpoly(frame, spec) {
    const P = spec.prefix + "_";
    const num = (v) => typeof v === "number" && Number.isFinite(v);
    const rid = frame[spec.row_id] || [];
    const keep = spec.rows ? new Set(spec.rows) : null;
    const col = (name) => {
        const c = (name && frame[name]) || [];
        if (!keep) return c;
        const o = [];
        for (let i = 0; i < c.length; i++) if (keep.has(rid[i])) o.push(c[i]);
        return o;
    };
    const wtype = spec.wtype || null;
    const r = dash_kept_rows([col(spec.xvar), col(spec.var)], [null, null],
        spec.wvar ? col(spec.wvar) : null, null, null, wtype);
    let x = r.cols[0], y = r.cols[1], w = r.w;
    if (w) {
        // marksample leaves out a row of weight zero or below
        const k = [];
        for (let i = 0; i < w.length; i++) if (w[i] > 0) k.push(i);
        x = k.map(i => x[i]); y = k.map(i => y[i]); w = k.map(i => w[i]);
    }
    const out = {};
    out[P + "gx"] = []; out[P + "s"] = []; out[P + "lo"] = []; out[P + "hi"] = [];
    if (x.length < 2) return out;
    const lw = dash_lpoly_weights(w, wtype);
    const degree = Number(spec.degree) || 0, kernel = spec.kernel || "epanechnikov";
    const given = (v) => v !== undefined && v !== null && v !== "";
    // the grid, and each point's own bandwidth and variance
    let grid = [], hs = null, vs = null;
    if (spec.at) {
        const a = col(spec.at), b = spec.bwvar ? col(spec.bwvar) : null, v = spec.varvar ? col(spec.varvar) : null;
        const idx = [];
        for (let i = 0; i < a.length; i++) {
            if (num(a[i]) && (!b || num(b[i])) && (!v || num(v[i]))) idx.push(i);
        }
        idx.sort((p, q) => (a[p] - a[q]) || (p - q));
        grid = idx.map(i => a[i]);
        if (b) hs = idx.map(i => b[i]);
        if (v) vs = idx.map(i => v[i]);
    } else {
        let lo = Infinity, hi = -Infinity;
        for (const t of x) { if (t < lo) lo = t; if (t > hi) hi = t; }
        grid = dash_linspace(lo, hi, Math.max(2, Number(spec.n) || 50));
    }
    const needRot = !(given(spec.bw) || hs) || (spec.part === "ci" && !given(spec.pw));
    const rot = needRot ? dash_lpoly_rot(x, y, lw, degree, kernel) : NaN;
    const h0 = given(spec.bw) ? Number(spec.bw) : rot;
    const hp = given(spec.pw) ? Number(spec.pw) : 1.5 * rot;
    const z = dash_invnormal(0.5 * (1 - Number(spec.level || 95) / 100) + Number(spec.level || 95) / 100);
    const v0 = given(spec.varv) ? Number(spec.varv) : null;
    const fit = (g, h, vv) => {
        const s = dash_lpoly_fit(x, y, h, degree, kernel, lw, g);
        const se = spec.part === "ci" ? dash_lpoly_se(x, y, g, h, hp, degree, kernel, lw, vv) : null;
        return [s, se];
    };
    let S = [], SE = [];
    if (hs || vs) {
        for (let i = 0; i < grid.length; i++) {
            const f = fit([grid[i]], hs ? hs[i] : h0, vs ? vs[i] : v0);
            S.push(f[0][0]); SE.push(f[1] ? f[1][0] : NaN);
        }
    } else if (Number.isFinite(h0)) {
        const f = fit(grid, h0, v0);
        S = Array.from(f[0]); SE = f[1] ? Array.from(f[1]) : grid.map(() => NaN);
    } else {
        S = grid.map(() => NaN); SE = grid.map(() => NaN);
    }
    if (spec.part === "ci") {
        // The band's rows, ready for an area glyph, which joins across a
        // missing row: each run of rows with a band ends on a row of no
        // height at the smooth, and a missing row parts the runs (the
        // outline breaks there, the fill between has no area).
        const gx = [], s = [], lo = [], hi = [];
        let open = false, gap = null;
        for (let i = 0; i < grid.length; i++) {
            if (!(num(S[i]) && num(SE[i]))) {
                if (open) { gx.push(grid[i - 1]); s.push(S[i - 1]); lo.push(S[i - 1]); hi.push(S[i - 1]); gap = grid[i]; }
                open = false;
                continue;
            }
            if (!open && gap !== null) {
                // the missing row keeps its place on the grid
                gx.push(gap); s.push(null); lo.push(null); hi.push(null);
                gx.push(grid[i]); s.push(S[i]); lo.push(S[i]); hi.push(S[i]);
            }
            gx.push(grid[i]); s.push(S[i]); lo.push(S[i] - z * SE[i]); hi.push(S[i] + z * SE[i]);
            open = true;
        }
        out[P + "gx"] = gx; out[P + "s"] = s; out[P + "lo"] = lo; out[P + "hi"] = hi;
        return out;
    }
    out[P + "gx"] = grid;
    out[P + "s"] = S.map(v => num(v) ? v : null);
    out[P + "lo"] = S.map(() => null);
    out[P + "hi"] = S.map(() => null);
    return out;
}
// Stata's roctab and roccomp curves (WP-55 TR-55.8, A-72): the rows whose
// reference (spec.var, 0 or not 0) and classification (spec.part) are
// numbers, with every variable of spec.need (names, blank-separated) a
// number and, with spec.wvar, a weight above 0; a row counts as its
// weight.  spec.kind:
//   "roc"     a point for each distinct classification value c: the
//             share of the reference's 0 rows at or above c against the
//             share of its 1 rows at or above c (1 - specificity,
//             sensitivity), from (0, 0)
//   "spec"    the same against specificity (1 less the first)
//   "lorenz"  the shares at or below c, from (0, 0)
// each plotted number held as a float.  The area under the "roc" points
// by trapezoids is every row's P_area (NaN for a Lorenz curve).  No
// point when the reference's 0 rows or its 1 rows are none.  Columns
// P_y, P_x, P_area.
function dash_c_roc(frame, spec) {
    const P = spec.prefix + "_";
    const d = frame[spec.var] || [], c = frame[spec.part] || [], rid = frame[spec.row_id] || [];
    const need = String(spec.need || "").split(" ").filter(s => s).map(s => frame[s] || []);
    const wc = spec.wvar ? (frame[spec.wvar] || []) : null;
    const keep = spec.rows ? new Set(spec.rows) : null;
    const ok = v => v !== null && v !== undefined && Number.isFinite(v);
    const at = new Map();
    let n0 = 0, n1 = 0;
    for (let i = 0; i < d.length; i++) {
        if (!ok(d[i]) || !ok(c[i])) continue;
        if (keep && !keep.has(rid[i])) continue;
        if (need.some(col => !ok(col[i]))) continue;
        const w = wc ? wc[i] : 1;
        if (!ok(w) || !(w > 0)) continue;
        let e = at.get(c[i]);
        if (!e) { e = [0, 0]; at.set(c[i], e); }
        if (d[i] !== 0) { e[1] += w; n1 += w; } else { e[0] += w; n0 += w; }
    }
    const vals = Array.from(at.keys()).sort((a, b) => a - b);
    if (spec.kind !== "lorenz") vals.reverse();
    let x = [], y = [], area = NaN;
    if (n0 > 0 && n1 > 0) {
        let a0 = 0, a1 = 0;
        x.push(0); y.push(0);
        for (const v of vals) {
            const e = at.get(v);
            a0 += e[0]; a1 += e[1];
            x.push(Math.fround(a0 / n0)); y.push(Math.fround(a1 / n1));
        }
        if (spec.kind !== "lorenz") {
            area = 0;
            for (let k = 1; k < x.length; k++) area += (x[k] - x[k - 1]) * (y[k] + y[k - 1]) / 2;
        }
        if (spec.kind === "spec") x = x.map(v => Math.fround(1 - v));
    }
    const out = {};
    out[P + "y"] = y; out[P + "x"] = x; out[P + "area"] = x.map(() => area);
    return out;
}
// Stata's sts graph, counted from the st variables (WP-56 56-07, D124):
// the Kaplan-Meier survivor ("s") or failure ("f") function or the
// Nelson-Aalen cumulative hazard ("na", spec.kind) of the rows that are
// st's (spec.st not 0, an analysis time spec.var, a weight above 0 with
// spec.wvar), a row counted as its weight and at risk from its entry
// (spec.t0) to its time.  With spec.by (names, blank-separated) the
// groups are the rows whose by values are spec.gv (this layer's) or one
// of spec.gall (every group's).  At each distinct time t of a group:
// n = the weight with t0 < t <= time, d = that of the failures (spec.d
// not 0) at t; S = prod(1 - d/n), with Greenwood's sum d/(n(n-d)) the
// limits S^exp(+-z sqrt(sum)/|ln S|); H = sum d/n with the limits
// H exp(-+z sqrt(sum d/n^2)/H); z from spec.level.
// spec.part "atrisk": the at-risk numbers of every group, one between
// each two of 0, the failure times and the last time: at the middle,
// under the curve by a thirtieth of the curves' range, the weight still
// at risk after the first of the two (columns P_x, P_y, P_lab).
// Any other part: the group's curve, a row a distinct time from
// spec.tmin to spec.tmax, after the origin (0: S = 1) unless
// spec.noorigin or the cumulative hazard is drawn (columns P_x, P_y,
// P_lo, P_hi; with spec.stairs the rows of the steps, their corners
// too, to be joined by straight lines) and, with spec.rt (the risk table's places, [x, 1 for a
// count of failures]), every row's P_risk: the table's texts, the
// weight at risk at each place and, in parentheses, that of the
// failures from the place before to the place after.
function dash_c_sts(frame, spec) {
    const P = spec.prefix + "_";
    const ok = v => v !== null && v !== undefined && Number.isFinite(v);
    const T = frame[spec.var] || [], T0 = frame[spec.t0] || [], D = frame[spec.d] || [];
    const ST = spec.st ? (frame[spec.st] || []) : null, rid = frame[spec.row_id] || [];
    const W = spec.wvar ? (frame[spec.wvar] || []) : null;
    const keep = spec.rows ? new Set(spec.rows) : null;
    const by = String(spec.by || "").split(" ").filter(s => s).map(s => frame[s] || []);
    const kind = String(spec.kind || "s");
    const lev = ok(Number(spec.level)) ? Number(spec.level) : 95;
    const z = dash_invnormal(1 - (1 - lev / 100) / 2);
    const tmin = ok(spec.tmin) ? spec.tmin : -Infinity, tmax = ok(spec.tmax) ? spec.tmax : Infinity;
    const same = (a, b) => (typeof a === "number" && typeof b === "number") ? a === b : String(a) === String(b);
    const base = [];
    for (let i = 0; i < T.length; i++) {
        if (!ok(T[i])) continue;
        if (ST && !(ok(ST[i]) && ST[i] !== 0)) continue;
        if (keep && !keep.has(rid[i])) continue;
        if (W && !(ok(W[i]) && W[i] > 0)) continue;
        if (by.some(c => c[i] === null || c[i] === undefined || (typeof c[i] === "number" && !Number.isFinite(c[i])))) continue;
        base.push(i);
    }
    // One group's rows and its estimates at each distinct time.
    function group(gv) {
        const idx = (gv && by.length) ? base.filter(i => by.every((c, k) => same(c[i], gv[k]))) : base.slice();
        const t = idx.map(i => T[i]), t0 = idx.map(i => ok(T0[i]) ? T0[i] : 0);
        const d = idx.map(i => (ok(D[i]) && D[i] !== 0) ? 1 : 0), w = idx.map(i => W ? W[i] : 1);
        const o = t.map((_v, i) => i).sort((a, b) => t[a] - t[b]);
        const e = t0.map((_v, i) => i).sort((a, b) => t0[a] - t0[b]);
        const out = {t: t, t0: t0, d: d, w: w, x: [], s: [], lo: [], hi: [], H: [], hlo: [], hhi: [], fail: []};
        let s = 1, g = 0, H = 0, V = 0, gone = 0, come = 0, a = 0, b = 0;
        while (a < o.length) {
            const tt = t[o[a]];
            while (b < e.length && t0[e[b]] < tt) { come += w[e[b]]; b++; }
            const n = come - gone;
            let dd = 0;
            while (a < o.length && t[o[a]] === tt) { if (d[o[a]]) dd += w[o[a]]; gone += w[o[a]]; a++; }
            if (n > 0) {
                s *= 1 - dd / n;
                if (dd > 0) g = (n - dd > 0) ? g + dd / (n * (n - dd)) : NaN;
                H += dd / n; V += dd / (n * n);
            }
            let lo = NaN, hi = NaN, hlo = NaN, hhi = NaN;
            if (s > 0 && s < 1 && Number.isFinite(g)) {
                const q = z * Math.sqrt(g) / Math.abs(Math.log(s));
                lo = Math.pow(s, Math.exp(q)); hi = Math.pow(s, Math.exp(-q));
            }
            if (H > 0) { const f = Math.exp(z * Math.sqrt(V) / H); hlo = H / f; hhi = H * f; }
            out.x.push(tt); out.s.push(s); out.lo.push(lo); out.hi.push(hi);
            out.H.push(H); out.hlo.push(hlo); out.hhi.push(hhi); out.fail.push(dd > 0);
        }
        return out;
    }
    const val = (G, k) => kind === "na" ? G.H[k] : (kind === "f" ? 1 - G.s[k] : G.s[k]);
    const start = kind === "s" ? 1 : 0;
    const out = {};
    if (spec.part === "atrisk") {
        const all = (Array.isArray(spec.gall) && spec.gall.length && by.length) ? spec.gall.map(group) : [group(null)];
        let lo = start, hi = start;
        for (const G of all) for (let k = 0; k < G.x.length; k++) { const v = val(G, k); if (v < lo) lo = v; if (v > hi) hi = v; }
        const off = (hi - lo) / 30;
        const x = [], y = [], lab = [];
        for (const G of all) {
            if (!G.x.length) continue;
            const at = [0], here = [start];
            for (let k = 0; k < G.x.length; k++) if (G.fail[k]) { at.push(G.x[k]); here.push(val(G, k)); }
            const last = G.x[G.x.length - 1];
            if (last > at[at.length - 1]) at.push(last);
            for (let k = 0; k + 1 < at.length; k++) {
                let n = 0;
                for (let i = 0; i < G.t.length; i++) if (G.t0[i] <= at[k] && G.t[i] > at[k]) n += G.w[i];
                x.push((at[k] + at[k + 1]) / 2); y.push(here[k] - off); lab.push(String(n));
            }
        }
        out[P + "x"] = x; out[P + "y"] = y; out[P + "lab"] = lab;
        return out;
    }
    const G = group(Array.isArray(spec.gv) ? spec.gv : null);
    const x = [], y = [], lo = [], hi = [];
    if (G.x.length && kind !== "na" && !spec.noorigin && tmin === -Infinity) { x.push(0); y.push(start); lo.push(NaN); hi.push(NaN); }
    let before = -1;
    for (let k = 0; k < G.x.length; k++) {
        if (G.x[k] < tmin) { before = k; continue; }
        if (G.x[k] > tmax) break;
        x.push(G.x[k]); y.push(val(G, k));
        lo.push(kind === "na" ? G.hlo[k] : (kind === "f" ? 1 - G.hi[k] : G.lo[k]));
        hi.push(kind === "na" ? G.hhi[k] : (kind === "f" ? 1 - G.lo[k] : G.hi[k]));
    }
    if (x.length && tmax < Infinity && x[x.length - 1] < tmax && G.x[G.x.length - 1] > tmax) {
        x.push(tmax); y.push(y[y.length - 1]); lo.push(lo[lo.length - 1]); hi.push(hi[hi.length - 1]);
    }
    if (spec.stairs) {
        // Drawn as stairs: the rows (a band's: those with both limits;
        // "line": every row), each after the first behind a row at its
        // time with the values before it.
        const sx = [], sy = [], sl = [], sh = [];
        for (let k = 0; k < x.length; k++) {
            if (spec.stairs !== "line" && !(Number.isFinite(lo[k]) && Number.isFinite(hi[k]))) continue;
            if (sx.length) { sx.push(x[k]); sy.push(sy[sy.length - 1]); sl.push(sl[sl.length - 1]); sh.push(sh[sh.length - 1]); }
            sx.push(x[k]); sy.push(y[k]); sl.push(lo[k]); sh.push(hi[k]);
        }
        x.length = 0; y.length = 0; lo.length = 0; hi.length = 0;
        for (let k = 0; k < sx.length; k++) { x.push(sx[k]); y.push(sy[k]); lo.push(sl[k]); hi.push(sh[k]); }
    }
    out[P + "x"] = x; out[P + "y"] = y; out[P + "lo"] = lo; out[P + "hi"] = hi;
    if (Array.isArray(spec.rt)) {
        const rt = spec.rt, first = G.t0.length ? Math.min.apply(null, G.t0) : 0;
        const texts = rt.map((r, j) => {
            let n = 0;
            if (!r[1]) {
                for (let i = 0; i < G.t.length; i++) {
                    if (G.t[i] >= r[0] && (G.t0[i] < r[0] || (G.t0[i] === r[0] && r[0] === first))) n += G.w[i];
                }
                return String(n);
            }
            let a = -Infinity, b = Infinity;
            for (let k = j - 1; k >= 0; k--) if (!rt[k][1]) { a = rt[k][0]; break; }
            for (let k = j + 1; k < rt.length; k++) if (!rt[k][1]) { b = rt[k][0]; break; }
            for (let i = 0; i < G.t.length; i++) if (G.d[i] && G.t[i] >= a && G.t[i] < b) n += G.w[i];
            return "(" + String(n) + ")";
        });
        out[P + "risk"] = x.map(() => texts);
    }
    return out;
}
// Stata's ac, pac and xcorr, counted from a series (WP-56 56-07, D124):
// spec.var's values (and, for xcorr, spec.part's) by their time
// (spec.tvar, in steps of spec.delta), the rows with a number in each;
// n their count.  The lags are spec.lags or min(floor(n/2) - 2, 40),
// 20 for xcorr.  spec.kind:
//   "ac"     r_j = sum (x_t - m)(x_t+j - m) / sum (x_t - m)^2 over the
//            pairs both present, with Bartlett's limits
//            z sqrt((1 + 2 sum_{i<j} r_i^2)/n)
//   "pac"    the last coefficient of the regression of x_t on its j
//            lags over the rows with every lag present, the limits
//            z/sqrt(n), and P_srv: the regression's residual variance
//            over the series' sum of squares, each by its degrees
//   "yw"     the same from the autocorrelations (Durbin-Levinson)
//   "xcorr"  for lags -L to L, sum (a_t - ma)(b_t+j - mb) over
//            sqrt(sum (a - ma)^2 sum (b - mb)^2)
// Columns P_x (the lag), P_y, P_lo, P_hi (-P_hi), P_srv.
function dash_c_corr(frame, spec) {
    const P = spec.prefix + "_";
    const ok = v => v !== null && v !== undefined && Number.isFinite(v);
    const A = frame[spec.var] || [], B = spec.part ? (frame[spec.part] || []) : null;
    const TV = frame[spec.tvar] || [], rid = frame[spec.row_id] || [];
    const keep = spec.rows ? new Set(spec.rows) : null;
    const delta = (ok(Number(spec.delta)) && Number(spec.delta) > 0) ? Number(spec.delta) : 1;
    const kind = String(spec.kind || "ac");
    const lev = ok(Number(spec.level)) ? Number(spec.level) : 95;
    const z = dash_invnormal(1 - (1 - lev / 100) / 2);
    const idx = [];
    let t0 = Infinity, t1 = -Infinity;
    for (let i = 0; i < A.length; i++) {
        if (!ok(A[i]) || !ok(TV[i]) || (B && !ok(B[i]))) continue;
        if (keep && !keep.has(rid[i])) continue;
        idx.push(i);
        if (TV[i] < t0) t0 = TV[i];
        if (TV[i] > t1) t1 = TV[i];
    }
    const n = idx.length;
    const out = {};
    const x = [], y = [], hi = [], srv = [];
    const done = () => {
        out[P + "x"] = x; out[P + "y"] = y; out[P + "lo"] = hi.map(v => -v); out[P + "hi"] = hi;
        out[P + "srv"] = x.map((_v, i) => i < srv.length ? srv[i] : NaN);
        return out;
    };
    const given = (spec.lags !== null && spec.lags !== undefined && spec.lags !== "") ? Number(spec.lags) : NaN;
    const L = ok(given) ? Math.floor(given) : Math.min(Math.floor(n / 2) - 2, kind === "xcorr" ? 20 : 40);
    if (n < 2 || !(L >= 1)) return done();
    const span = Math.round((t1 - t0) / delta) + 1;
    if (!(span >= n) || span > 50 * n + 1000) return done();
    const a = new Array(span).fill(NaN), b = B ? new Array(span).fill(NaN) : null;
    let ma = 0, mb = 0;
    for (const i of idx) {
        const k = Math.round((TV[i] - t0) / delta);
        a[k] = A[i]; ma += A[i];
        if (B) { b[k] = B[i]; mb += B[i]; }
    }
    ma /= n; mb /= n;
    let sa = 0, sb = 0;
    for (let k = 0; k < span; k++) {
        if (a[k] === a[k]) { a[k] -= ma; sa += a[k] * a[k]; }
        if (B && b[k] === b[k]) { b[k] -= mb; sb += b[k] * b[k]; }
    }
    // sum u_t v_t+j over the pairs both present.
    const cross = (u, v, j) => {
        let s = 0;
        for (let k = Math.max(0, -j); k < span && k + j < span; k++) {
            const p = u[k] * v[k + j];
            if (p === p) s += p;
        }
        return s;
    };
    if (kind === "xcorr") {
        const den = Math.sqrt(sa * sb);
        for (let j = -L; j <= L; j++) { x.push(j); y.push(cross(a, b, j) / den); hi.push(NaN); }
        return done();
    }
    const r = [];
    for (let j = 1; j <= L; j++) r.push(cross(a, a, j) / sa);
    if (kind === "ac") {
        let s2 = 0;
        for (let j = 1; j <= L; j++) {
            x.push(j); y.push(r[j - 1]); hi.push(z * Math.sqrt((1 + 2 * s2) / n));
            s2 += r[j - 1] * r[j - 1];
        }
        return done();
    }
    if (kind === "yw") {
        let prev = [];
        for (let j = 1; j <= L; j++) {
            let num = r[j - 1], den = 1;
            for (let i = 1; i < j; i++) { num -= prev[i - 1] * r[j - i - 1]; den -= prev[i - 1] * r[i - 1]; }
            const f = num / den, cur = [];
            for (let i = 1; i < j; i++) cur.push(prev[i - 1] - f * prev[j - i - 1]);
            cur.push(f); prev = cur;
            x.push(j); y.push(f); hi.push(z / Math.sqrt(n));
        }
        return done();
    }
    for (let j = 1; j <= L; j++) {
        // The regression on the constant and j lags, by its normal
        // equations (the series is centred, so they are well scaled).
        const m = j + 1, M = [];
        for (let p = 0; p < m; p++) M.push(new Array(m + 1).fill(0));
        let N = 0, yy = 0;
        for (let t = j; t < span; t++) {
            let all = a[t] === a[t];
            for (let i = 1; all && i <= j; i++) all = a[t - i] === a[t - i];
            if (!all) continue;
            N++; yy += a[t] * a[t];
            for (let p = 0; p < m; p++) {
                const vp = p === 0 ? 1 : a[t - p];
                for (let q = p; q < m; q++) M[p][q] += vp * (q === 0 ? 1 : a[t - q]);
                M[p][m] += vp * a[t];
            }
        }
        let coef = NaN, sse = NaN;
        if (N >= j + 2) {
            const rhs = M.map(row => row[m]);
            for (let p = 0; p < m; p++) for (let q = 0; q < p; q++) M[p][q] = M[q][p];
            let fine = true;
            for (let c = 0; c < m && fine; c++) {
                let piv = c;
                for (let p = c + 1; p < m; p++) if (Math.abs(M[p][c]) > Math.abs(M[piv][c])) piv = p;
                if (!(Math.abs(M[piv][c]) > 1e-12 * Math.max(1, Math.abs(M[c][c])))) { fine = false; break; }
                const tmp = M[c]; M[c] = M[piv]; M[piv] = tmp;
                for (let p = c + 1; p < m; p++) {
                    const f = M[p][c] / M[c][c];
                    if (f !== 0) for (let q = c; q <= m; q++) M[p][q] -= f * M[c][q];
                }
            }
            if (fine) {
                const beta = new Array(m).fill(0);
                for (let p = m - 1; p >= 0; p--) {
                    let s = M[p][m];
                    for (let q = p + 1; q < m; q++) s -= M[p][q] * beta[q];
                    beta[p] = s / M[p][p];
                }
                coef = beta[m - 1];
                sse = yy;
                for (let p = 0; p < m; p++) sse -= beta[p] * rhs[p];
            }
        }
        x.push(j); y.push(coef); hi.push(z / Math.sqrt(n));
        srv.push(N > j + 1 ? sse / (N - j - 1) * (N - 1) / sa : NaN);
    }
    return done();
}
// Stata's control charts, serrbar and cusum, counted from the rows
// (WP-57 57-08, D132).  The rows counted are those with a number in
// spec.tvar (the observation's number where the command read it) and,
// with spec.rows, among them.  spec.kind:
//   "c"     cchart: y the count spec.var at spec.xv; the centre its
//           mean c, the limits c -+ 3 sqrt(c), none under 0
//   "p"     pchart: y = spec.var / spec.nv at spec.xv; the centre p
//           the mean of the rows' y, the limits p -+ 3 s_i,
//           s_i = sqrt(p (1 - p) / n_i), none under 0 (none is held
//           to 1: Stata's is not); with spec.stab y = (y - p) / s_i,
//           the centre 0 and the limits -+3
//   "r"     rchart: y the range of the row's values of spec.set (names,
//           blank-separated: n of them) at the observation's number;
//           the centre their mean R and the limits D3 R, D4 R; with
//           spec.std (s) the centre d2 s and the limits
//           s (1 -+ 9 / (D4 - 1)), as Stata draws them
//   "x"     xchart: y the row's mean; the centre their mean (spec.mean
//           when given), the limits -+ A2 R, or -+ 3 s / sqrt(n) with
//           spec.std; spec.lower and spec.upper replace a limit
//   "serr"  serrbar: y = spec.var at spec.xv, the limits
//           y -+ spec.scale spec.sv (scale 1 when not given)
//   "cusum" cusum: the rows in the order of spec.xv (equal values in
//           the order of spec.ord, the places Stata drew them in --
//           it orders them at random -- and then in the rows' order),
//           y the running sum of (m - spec.var), m the mean of
//           spec.var, or of (spec.yfit - spec.var)
// d2, D3, D4 and A2 are Stata's for 2 to 25 values a row, measured
// from its charts (A2 for 23: Stata draws none).
// Columns P_x, P_y, P_lo, P_hi, P_mid (the centre) and P_out (the count
// of rows outside their limits), a row a drawn row, in x's order.
const DASH_QC_D2 = [1.128, 1.693, 2.059, 2.326, 2.534, 2.704, 2.847, 2.97, 3.078, 3.173, 3.258, 3.336, 3.407, 3.472, 3.532, 3.588, 3.64, 3.689, 3.735, 3.778, 3.819, 3.858, 3.895, 3.931];
const DASH_QC_D3 = [0, 0, 0, 0, 0, 0.076, 0.136, 0.184, 0.223, 0.256, 0.284, 0.308, 0.329, 0.348, 0.364, 0.379, 0.392, 0.404, 0.414, 0.425, 0.434, 0.443, 0.452, 0.459];
const DASH_QC_D4 = [3.267, 2.575, 2.282, 2.115, 2.004, 1.924, 1.864, 1.816, 1.777, 1.744, 1.716, 1.692, 1.671, 1.652, 1.636, 1.621, 1.608, 1.596, 1.586, 1.575, 1.566, 1.557, 1.548, 1.541];
const DASH_QC_A2 = [1.88, 1.023, 0.729, 0.577, 0.483, 0.419, 0.373, 0.337, 0.308, 0.285, 0.266, 0.249, 0.235, 0.223, 0.212, 0.203, 0.194, 0.187, 0.18, 0.173, 0.167, NaN, 0.157, 0.153];
function dash_c_qc(frame, spec) {
    const P = spec.prefix + "_";
    const ok = v => v !== null && v !== undefined && Number.isFinite(v);
    const num = v => (v === null || v === undefined || v === "") ? NaN : Number(v);
    const kind = String(spec.kind || "");
    const V = frame[spec.var] || [], TV = frame[spec.tvar] || [], rid = frame[spec.row_id] || [];
    const XV = spec.xv ? (frame[spec.xv] || []) : TV;
    const keep = spec.rows ? new Set(spec.rows) : null;
    const set = String(spec.set || "").split(" ").filter(c => c !== "").map(c => frame[c] || []);
    const second = kind === "p" ? (frame[spec.nv] || []) : (kind === "serr" ? (frame[spec.sv] || [])
        : ((kind === "cusum" && spec.yfit) ? (frame[spec.yfit] || []) : null));
    let idx = [];
    for (let i = 0; i < TV.length; i++) {
        if (!ok(TV[i]) || !ok(XV[i])) continue;
        if (keep && !keep.has(rid[i])) continue;
        if (set.length ? !set.every(c => ok(c[i])) : !ok(V[i])) continue;
        if (second && !ok(second[i])) continue;
        idx.push(i);
    }
    const ORD = spec.ord ? (frame[spec.ord] || []) : null;
    const place = i => (ORD && ok(ORD[i])) ? ORD[i] : Infinity;
    idx = idx.map((i, k) => [i, k]).sort((a, b) => (XV[a[0]] - XV[b[0]])
        || ((place(a[0]) === place(b[0])) ? 0 : (place(a[0]) < place(b[0]) ? -1 : 1)) || (a[1] - b[1])).map(a => a[0]);
    const n = idx.length;
    const x = idx.map(i => XV[i]), y = [], lo = [], hi = [], mid = [];
    const mean = a => a.reduce((t, v) => t + v, 0) / a.length;
    const done = () => {
        let out = 0;
        for (let k = 0; k < y.length; k++) if (y[k] < lo[k] || y[k] > hi[k]) out++;
        const o = {};
        o[P + "x"] = x; o[P + "y"] = y; o[P + "lo"] = lo; o[P + "hi"] = hi; o[P + "mid"] = mid;
        o[P + "out"] = x.map(() => out);
        return o;
    };
    const flat = (l, m, h) => { for (let k = 0; k < n; k++) { lo.push(l); mid.push(m); hi.push(h); } };
    if (!n) return done();
    if (kind === "c") {
        for (const i of idx) y.push(V[i]);
        const c = mean(y);
        flat(Math.max(0, c - 3 * Math.sqrt(c)), c, c + 3 * Math.sqrt(c));
    } else if (kind === "p") {
        const p = mean(idx.map(i => V[i] / second[i]));
        for (const i of idx) {
            const s = Math.sqrt(p * (1 - p) / second[i]), f = V[i] / second[i];
            if (spec.stab) { y.push((f - p) / s); lo.push(-3); mid.push(0); hi.push(3); }
            else { y.push(f); lo.push(Math.max(0, p - 3 * s)); mid.push(p); hi.push(p + 3 * s); }
        }
    } else if (kind === "r" || kind === "x") {
        const m = set.length, R = [], M = [];
        for (const i of idx) {
            let a = Infinity, b = -Infinity, t = 0;
            for (const c of set) { a = Math.min(a, c[i]); b = Math.max(b, c[i]); t += c[i]; }
            R.push(b - a); M.push(t / m);
        }
        const t = (m >= 2 && m <= 25) ? m - 2 : -1;
        const d2 = t < 0 ? NaN : DASH_QC_D2[t], D3 = t < 0 ? NaN : DASH_QC_D3[t];
        const D4 = t < 0 ? NaN : DASH_QC_D4[t], A2 = t < 0 ? NaN : DASH_QC_A2[t];
        const rbar = mean(R), std = num(spec.std);
        if (kind === "r") {
            for (const v of R) y.push(v);
            if (ok(std)) flat(std * (1 - 9 / (D4 - 1)), d2 * std, std * (1 + 9 / (D4 - 1)));
            else flat(D3 * rbar, rbar, D4 * rbar);
        } else {
            for (const v of M) y.push(v);
            const c = ok(num(spec.mean)) ? num(spec.mean) : mean(M);
            const h = ok(std) ? 3 * std / Math.sqrt(m) : A2 * rbar;
            flat(ok(num(spec.lower)) ? num(spec.lower) : c - h, c, ok(num(spec.upper)) ? num(spec.upper) : c + h);
        }
    } else if (kind === "serr") {
        const k = ok(num(spec.scale)) ? num(spec.scale) : 1;
        for (const i of idx) { y.push(V[i]); lo.push(V[i] - k * second[i]); mid.push(V[i]); hi.push(V[i] + k * second[i]); }
    } else if (kind === "cusum") {
        const m = mean(idx.map(i => V[i]));
        let t = 0;
        for (const i of idx) { t += (second ? second[i] : m) - V[i]; y.push(t); lo.push(NaN); mid.push(NaN); hi.push(NaN); }
    } else {
        for (let k = 0; k < n; k++) y.push(NaN);
        flat(NaN, NaN, NaN);
    }
    return done();
}
// ---- The graph types Stata does not have (WP-59) ----
// Each is counted by one function of DASH_CMD under its type's name, as a
// command form is: over frame (equal-length columns by variable name,
// with the row-id column spec.row_id) for spec, at the build and again
// after every filter move (D137).
// The positions of the rows a type counts: those whose value is a number
// in every column of names and, with spec.rows (row ids), are among them;
// with spec.wvar, those whose weight is above zero.
function dash_x_rows(frame, spec, names) {
    const rid = frame[spec.row_id] || [];
    const keep = spec.rows ? new Set(spec.rows) : null;
    const cols = names.map(c => frame[c] || []);
    const w = spec.wvar ? (frame[spec.wvar] || []) : null;
    const n = cols.length ? cols[0].length : rid.length, idx = [];
    for (let i = 0; i < n; i++) {
        let ok = true;
        for (const c of cols) {
            const v = c[i];
            if (v === null || v === undefined || !Number.isFinite(v)) { ok = false; break; }
        }
        if (!ok || (w && !(w[i] > 0))) continue;
        if (keep && !keep.has(rid[i])) continue;
        idx.push(i);
    }
    return idx;
}
// A number rounded to the nearest whole one, a half away from zero, as
// Mata's round() rounds (the count Stata returns is the page's).
function dash_x_round(v) {
    return (v < 0 ? -1 : 1) * Math.floor(Math.abs(v) + 0.5);
}
// The hexagon a point falls in, as Bokeh's cartesian_to_axial and its
// rounding place it: axial [q, r] for hexagons of size (centre to
// vertex, in y units upright and in x units lying), asp the y units a
// pixel over the x units a pixel.
function dash_x_hex_of(x, y, size, asp, flat) {
    const a = x / size * (flat ? 1 : asp), b = -y / size / (flat ? asp : 1);
    const s3 = Math.sqrt(3);
    const q = flat ? 2 / 3 * a : s3 / 3 * a - b / 3;
    const r = flat ? -a / 3 + s3 / 3 * b : 2 / 3 * b;
    const rx = dash_x_round(q), rz = dash_x_round(r), ry = dash_x_round(-q - r);
    const dx = Math.abs(rx - q), dy = Math.abs(ry + q + r), dz = Math.abs(rz - r);
    const first = dx > dy && dx > dz;
    return [first ? -(ry + rz) : rx, (!first && !(dy > dz)) ? -(rx + ry) : rz];
}
// dash hexbin: one row a hexagon that holds a counted row.  Columns P_q,
// P_r (axial), P_x, P_y (its centre), P_x0, P_x1, P_y0, P_y1 (the box
// around it, which the axes cover), P_n (rows), P_count (the rows, or
// their weights' sum by the statistics rule), P_value (the count, or
// spec.stat of spec.zvar over the hexagon's rows), P_members.  A hexagon
// whose count is under spec.mincount is left out.  The grid is spec's
// (size, asp, orientation), so a recount keeps the build's hexagons'
// places.
function dash_x_hexbin(frame, spec) {
    const P = spec.prefix + "_";
    const X = frame[spec.x] || [], Y = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const W = spec.wvar ? (frame[spec.wvar] || []) : null;
    const Z = spec.zvar ? (frame[spec.zvar] || []) : null;
    const size = Number(spec.size), asp = Number(spec.asp);
    const flat = spec.orientation === "flattop";
    const minc = Number(spec.mincount) || 1, s3 = Math.sqrt(3);
    const cells = new Map();
    for (const i of dash_x_rows(frame, spec, [spec.var, spec.x])) {
        const h = dash_x_hex_of(X[i], Y[i], size, asp, flat);
        const k = h[0] + "," + h[1];
        let c = cells.get(k);
        if (!c) { c = {q: h[0], r: h[1], rows: []}; cells.set(k, c); }
        c.rows.push(i);
    }
    const out = {};
    for (const c of ["q", "r", "x", "y", "x0", "x1", "y0", "y1", "n", "count", "value", "members"]) out[P + c] = [];
    const hx = flat ? size : size * s3 / 2 / asp, hy = flat ? size * s3 / 2 * asp : size;
    const list = Array.from(cells.values()).sort((a, b) => (a.r - b.r) || (a.q - b.q));
    for (const c of list) {
        const ws = c.rows.map(i => W ? W[i] : 1);
        const count = dash_stat_value(c.rows.map(() => 1), ws, spec.wkind || "", "count", !!W);
        if (count < minc) continue;
        let value = count;
        if (Z) {
            const zi = c.rows.filter(i => Z[i] !== null && Z[i] !== undefined && Number.isFinite(Z[i]));
            value = dash_stat_value(zi.map(i => Z[i]), zi.map(i => W ? W[i] : 1), spec.wkind || "", spec.stat, !!W);
            if (value === null || value === undefined || !Number.isFinite(value)) continue;
        }
        out[P + "q"].push(c.q);
        out[P + "r"].push(c.r);
        const cx = flat ? size * 1.5 * c.q : size * s3 * (c.q + c.r / 2) / asp;
        const cy = flat ? -size * s3 * (c.r + c.q / 2) * asp : -size * 1.5 * c.r;
        out[P + "x"].push(cx);
        out[P + "y"].push(cy);
        out[P + "x0"].push(cx - hx);
        out[P + "x1"].push(cx + hx);
        out[P + "y0"].push(cy - hy);
        out[P + "y1"].push(cy + hy);
        out[P + "n"].push(c.rows.length);
        out[P + "count"].push(count);
        out[P + "value"].push(value);
        out[P + "members"].push(c.rows.map(i => rid[i]));
    }
    return out;
}
// The cell an axis gives a value: ax is {levels, miss} (the value's
// place 1..k among the sorted levels; k + 1 for a missing value under
// miss) or {lo, w, n} (n bins of width w from lo, the last closed);
// null for a value the axis has no cell for.
function dash_x_axis_cell(v, ax) {
    const ok = v !== null && v !== undefined && Number.isFinite(v);
    if (ax.levels) {
        const L = ax.levels;
        if (!ok) return ax.miss ? L.length + 1 : null;
        let lo = 0, hi = L.length - 1;
        while (lo < hi) {
            const mid = (lo + hi) >> 1;
            if (L[mid] < v) lo = mid + 1; else hi = mid;
        }
        let best = null;
        for (const k of [lo - 1, lo]) {
            if (k < 0 || k >= L.length) continue;
            if (Math.abs(L[k] - v) <= 1e-6 * Math.max(1, Math.abs(v))
                && (best === null || Math.abs(L[k] - v) < Math.abs(L[best] - v))) best = k;
        }
        return best === null ? null : best + 1;
    }
    if (!ok) return null;
    const k = Math.floor((v - ax.lo) / ax.w + 1e-9);
    if (k < 0 || k > ax.n) return null;
    return Math.min(k, ax.n - 1);
}
// A cell's centre, its size and its name on an axis.
function dash_x_axis_place(k, ax) {
    if (ax.levels) {
        const lab = k > ax.levels.length ? "." : String((ax.labels || [])[k - 1] ?? ax.levels[k - 1]);
        return [k, 1, lab];
    }
    const a = ax.lo + k * ax.w;
    return [a + ax.w / 2, ax.w, dash_x_num(a) + " to " + dash_x_num(a + ax.w)];
}
// A number as a cell's text: whole as it is, else to three digits.
function dash_x_num(v) {
    if (v === null || v === undefined || !Number.isFinite(v)) return "";
    return Number.isInteger(v) ? String(v) : String(parseFloat(v.toPrecision(3)));
}
// dash heatmap: one row a cell of spec.xax by spec.yax that holds a
// counted row.  Columns P_x, P_y (its centre), P_w, P_h, P_x0, P_x1,
// P_y0, P_y1 (its edges, which the axes cover), P_n (rows), P_value (the
// rows' count by the statistics rule, or spec.stat of spec.zvar),
// P_text (the value as text), P_tc (the text's colour: white in the
// upper half of the values drawn, black in the lower), P_xl, P_yl (the
// cell's names), P_members.
// The cells are spec's, so a recount keeps their places.
function dash_x_heatmap(frame, spec) {
    const P = spec.prefix + "_";
    const X = frame[spec.x] || [], Y = frame[spec.var] || [], rid = frame[spec.row_id] || [];
    const W = spec.wvar ? (frame[spec.wvar] || []) : null;
    const Z = spec.zvar ? (frame[spec.zvar] || []) : null;
    const cells = new Map();
    for (const i of dash_x_rows(frame, spec, spec.zvar ? [spec.zvar] : [])) {
        const cx = dash_x_axis_cell(X[i], spec.xax), cy = dash_x_axis_cell(Y[i], spec.yax);
        if (cx === null || cy === null) continue;
        const k = cx + "," + cy;
        let c = cells.get(k);
        if (!c) { c = {x: cx, y: cy, rows: []}; cells.set(k, c); }
        c.rows.push(i);
    }
    const out = {};
    for (const c of ["x", "y", "w", "h", "x0", "x1", "y0", "y1", "n", "value", "text", "tc", "xl", "yl", "members"]) out[P + c] = [];
    const list = Array.from(cells.values()).sort((a, b) => (a.y - b.y) || (a.x - b.x));
    for (const c of list) {
        const ws = c.rows.map(i => W ? W[i] : 1);
        const value = Z
            ? dash_stat_value(c.rows.map(i => Z[i]), ws, spec.wkind || "", spec.stat, !!W)
            : dash_stat_value(c.rows.map(() => 1), ws, spec.wkind || "", "count", !!W);
        if (value === null || value === undefined || !Number.isFinite(value)) continue;
        const px = dash_x_axis_place(c.x, spec.xax), py = dash_x_axis_place(c.y, spec.yax);
        out[P + "x"].push(px[0]);
        out[P + "y"].push(py[0]);
        out[P + "w"].push(px[1]);
        out[P + "h"].push(py[1]);
        out[P + "x0"].push(px[0] - px[1] / 2);
        out[P + "x1"].push(px[0] + px[1] / 2);
        out[P + "y0"].push(py[0] - py[1] / 2);
        out[P + "y1"].push(py[0] + py[1] / 2);
        out[P + "n"].push(c.rows.length);
        out[P + "value"].push(value);
        out[P + "text"].push(dash_x_num(value));
        out[P + "xl"].push(px[2]);
        out[P + "yl"].push(py[2]);
        out[P + "members"].push(c.rows.map(i => rid[i]));
    }
    // The scale the cells are coloured on: by()'s panels together
    // (spec.dom), else the cells' own.
    const vs = out[P + "value"], dom = spec.dom || [];
    const lo = dom.length === 2 ? dom[0] : Math.min(...vs);
    const hi = dom.length === 2 ? dom[1] : Math.max(...vs);
    out[P + "tc"] = vs.map(v => (hi > lo && (v - lo) / (hi - lo) > 0.55) ? "#ffffff" : "#000000");
    return out;
}
// The group each row of a grouped type is in: the index of its level of
// spec.over among spec.levels (texts; spec.otype "num" or "str"), the
// index after the last for a row with no level under spec.miss, 0 for
// every row without spec.over; -1 for a row not drawn (not among
// spec.rows, a weight under spec.wvar not above zero, no level without
// spec.miss, a level not listed).  One number a row of the frame.
function dash_x_row_levels(frame, spec) {
    const rid = frame[spec.row_id] || [];
    const keep = spec.rows ? new Set(spec.rows) : null;
    const w = spec.wvar ? (frame[spec.wvar] || []) : null;
    const levels = spec.over ? (spec.levels || []) : [null];
    const str = spec.otype === "str";
    const at = new Map();
    levels.forEach((l, i) => at.set(str ? String(l) : Number(l), i));
    const oc = spec.over ? (frame[spec.over] || []) : null;
    const n = rid.length;
    const out = new Array(n);
    for (let i = 0; i < n; i++) {
        let li = 0;
        if ((keep && !keep.has(rid[i])) || (w && !(w[i] > 0))) li = -1;
        else if (oc) {
            const o = oc[i];
            const none = o === null || o === undefined || (str ? o === "" : !Number.isFinite(o));
            if (none) li = spec.miss ? levels.length : -1;
            else {
                li = at.get(str ? String(o) : Number(o));
                if (li === undefined) li = -1;
            }
        }
        out[i] = li;
    }
    return out;
}
// How many groups spec.over makes: its levels, and one more for the rows
// with no level under spec.miss; 1 without spec.over.
function dash_x_level_count(spec) {
    return spec.over ? (spec.levels || []).length + (spec.miss ? 1 : 0) : 1;
}
// The groups a type of one value a group draws (ridgeline, violin,
// strip): the rows of each variable of spec.vars with a number there,
// split by their group (dash_x_row_levels); without spec.over a variable
// is one group.  [{li, vi, vals, w, ids}], the levels in order and the
// variables within a level; a level no row has is there with no value.
function dash_x_groups(frame, spec) {
    const rid = frame[spec.row_id] || [];
    const w = spec.wvar ? (frame[spec.wvar] || []) : null;
    const vars = spec.vars || [];
    const lv = dash_x_row_levels(frame, spec);
    const nl = dash_x_level_count(spec);
    const out = [];
    for (let li = 0; li < nl; li++) {
        for (let vi = 0; vi < vars.length; vi++) {
            out.push({li: li, vi: vi, vals: [], w: w ? [] : null, ids: []});
        }
    }
    const n = rid.length;
    for (let i = 0; i < n; i++) {
        const li = lv[i];
        if (li < 0) continue;
        for (let vi = 0; vi < vars.length; vi++) {
            const v = (frame[vars[vi]] || [])[i];
            if (v === null || v === undefined || !Number.isFinite(v)) continue;
            const g = out[li * vars.length + vi];
            g.vals.push(v); g.ids.push(rid[i]);
            if (w) g.w.push(w[i]);
        }
    }
    return out;
}
// How far past a group's least and greatest value a density is drawn,
// in bandwidths: to where the kernel's density ends (three bandwidths
// for the gaussian kernel, which has no end).
function dash_x_kernel_reach(kernel) {
    return kernel === "gaussian" ? 3 : kernel === "cosine" ? 0.5
        : (kernel === "epanechnikov" || !kernel) ? Math.sqrt(5) : 1;
}
// Each group's kernel density, as dash kdensity draws it for the same
// rows: the bandwidth is spec.bw when above zero, else the rule's
// (dash_kde_bandwidth) for the group's rows -- under spec.common, for
// the rows of every group of the variable together --, the kernel
// spec.kernel, at spec.n points from the kernel's reach below the least
// value to its reach above the greatest.  Adds to each group h (null
// when the rule gives none: fewer than two rows), grid and d (empty
// then), n (the rows, or the weights' sum under an fweight) and med (the
// median); returns the groups.
function dash_x_densities(groups, spec) {
    const kern = spec.kernel || "epanechnikov";
    const wk = spec.wkind === "fweight" ? "fw" : "aw";
    const typed = Number(spec.bw) > 0 ? Number(spec.bw) : null;
    const reach = dash_x_kernel_reach(kern);
    const m = Math.max(2, Math.trunc(Number(spec.n) || 100));
    const pooled = new Map();
    if (typed === null && spec.common) {
        for (const g of groups) {
            const p = pooled.get(g.vi) || {vals: [], w: g.w ? [] : null};
            for (let i = 0; i < g.vals.length; i++) {
                p.vals.push(g.vals[i]);
                if (g.w) p.w.push(g.w[i]);
            }
            pooled.set(g.vi, p);
        }
        for (const p of pooled.values()) {
            p.h = p.vals.length ? dash_kde_bandwidth(p.vals, p.w, p.w ? wk : null) : null;
        }
    }
    for (const g of groups) {
        g.n = g.vals.length;
        if (g.w && spec.wkind === "fweight") g.n = g.w.reduce((a, b) => a + b, 0);
        // (The statistics rule reads a weight a row: ones for none.)
        g.ws = g.w || g.vals.map(() => 1);
        g.med = g.vals.length ? dash_stat_value(g.vals, g.ws, g.w ? spec.wkind : "", "median", !!g.w) : NaN;
        g.h = !g.vals.length ? null : typed !== null ? typed
            : spec.common ? pooled.get(g.vi).h
            : dash_kde_bandwidth(g.vals, g.w, g.w ? wk : null);
        g.grid = []; g.d = [];
        if (g.h === null || !(g.h > 0)) continue;
        let lo = Infinity, hi = -Infinity;
        for (const v of g.vals) { if (v < lo) lo = v; if (v > hi) hi = v; }
        g.grid = dash_linspace(lo - reach * g.h, hi + reach * g.h, m);
        g.d = Array.from(dash_kde_density(g.vals, g.grid, g.h, kern, g.w));
    }
    return groups;
}
// The label of level li of a density type: spec.labels' text, "." for
// the group of rows with no level.
function dash_x_level_label(spec, li) {
    const labs = spec.labels || [];
    return li < labs.length ? String(labs[li]) : ".";
}
// dash ridgeline: one ridge a group, a closed outline of the group's
// density standing on its row.  The rows are the levels of spec.over, or
// the variables of spec.vars without it, the first at the top (row k of
// k); the densities are drawn on one scale, the tallest of all spec.
// overlap rows high (each of several variables on a scale of its own,
// their units differing).  One row a ridge, top first, so that a lower ridge
// is drawn over the one above it: P_xs, P_ys (the outline), P_pos (its
// row), P_label, P_n, P_bw, P_med, P_members (its rows' ids) and its box
// P_x0, P_x1, P_y0, P_y1.  A group with no density (fewer than two
// rows) has an empty outline.
function dash_x_ridgeline(frame, spec) {
    const P = spec.prefix + "_";
    const gs = dash_x_densities(dash_x_groups(frame, spec), spec);
    const names = ["xs", "ys", "pos", "label", "n", "bw", "med", "members", "x0", "x1", "y0", "y1"];
    const out = {};
    for (const c of names) out[P + c] = [];
    const k = gs.length;
    const over = !!spec.over;
    // One scale a variable: the ridges of over()'s levels share it, and
    // each of several variables, whose units differ, has its own.
    const tops = new Map();
    for (const g of gs) for (const v of g.d) if (v > (tops.get(g.vi) || 0)) tops.set(g.vi, v);
    const lift = Number(spec.overlap) > 0 ? Number(spec.overlap) : 1.5;
    gs.forEach((g, i) => {
        const base = k - i;
        const top = tops.get(g.vi) || 0;
        const xs = [], ys = [];
        let peak = base;
        for (let j = 0; j < g.grid.length; j++) {
            const y = base + (top > 0 ? g.d[j] / top * lift : 0);
            xs.push(g.grid[j]); ys.push(y);
            if (y > peak) peak = y;
        }
        if (xs.length) {
            xs.push(g.grid[g.grid.length - 1], g.grid[0]);
            ys.push(base, base);
        }
        let lo = Infinity, hi = -Infinity;
        for (const v of g.vals) { if (v < lo) lo = v; if (v > hi) hi = v; }
        out[P + "xs"].push(xs); out[P + "ys"].push(ys);
        out[P + "pos"].push(base);
        out[P + "label"].push(over ? dash_x_level_label(spec, g.li) : String((spec.labels || [])[g.vi]));
        out[P + "n"].push(g.n);
        out[P + "bw"].push(g.h === null ? NaN : g.h);
        out[P + "med"].push(g.med);
        out[P + "members"].push(g.ids);
        out[P + "x0"].push(xs.length ? xs[0] : (g.vals.length ? lo : NaN));
        out[P + "x1"].push(xs.length ? g.grid[g.grid.length - 1] : (g.vals.length ? hi : NaN));
        out[P + "y0"].push(base);
        out[P + "y1"].push(peak);
    });
    return out;
}
// Where the groups of a type with a group axis stand (violin, strip).
// The places are the levels of spec.over at 1, 2, ... (under spec.
// horizontal the first at the highest), the variables of spec.vars side
// by side within a level; without spec.over each variable has a place.
// {of(li, vi) the centre of level li's variable vi, half the half-width
// one group may take}.
function dash_x_places(spec) {
    const nv = (spec.vars || []).length;
    const over = !!spec.over;
    const nl = over ? dash_x_level_count(spec) : nv;
    const slots = over ? nv : 1;
    const hz = !!spec.horizontal;
    return {
        half: 0.4 / slots * (slots > 1 ? 0.92 : 1),
        of: (li, vi) => {
            const k = over ? li : vi;
            const place = hz ? nl - k : k + 1;
            return place + (over ? (vi - (nv - 1) / 2) * (0.8 / slots) * (hz ? -1 : 1) : 0);
        },
    };
}
// dash violin: one violin a group and variable, the group's density
// mirrored about its place.  The places are the levels of spec.over (1,
// 2, ...; under spec.horizontal the first at the top), the variables of
// spec.vars side by side within a level; without spec.over each variable
// has a place.  spec.scale: "area" (every violin of a variable on one
// density scale, so equal areas), "count" (the density times the group's rows) or
// "width" (every violin as wide as its place allows); spec.side "both",
// "left" or "right" (a half).  One row a violin: P_xs, P_ys (the
// outline, x the place and y the value; swapped under spec.horizontal),
// P_c (its place), the box's P_q1, P_med, P_q3 and the adjacent values
// P_lo, P_hi (dash_box_stat), P_label, P_series (the variable's index),
// P_n, P_bw, P_members and its box P_x0, P_x1, P_y0, P_y1; P_fill and
// P_line, its variable's colours of spec.paint ({fill, line}, a list a
// variable; with no spec.over every violin takes the first).
function dash_x_violin(frame, spec) {
    const P = spec.prefix + "_";
    const gs = dash_x_densities(dash_x_groups(frame, spec), spec);
    const at = dash_x_places(spec);
    const names = ["xs", "ys", "c", "q1", "med", "q3", "lo", "hi", "label", "series", "n", "bw", "members", "x0", "x1", "y0", "y1", "fill", "line"];
    const paint = spec.paint || {};
    const tint = (list, i) => (list && list.length) ? list[i % list.length] : "#0072B2";
    const out = {};
    for (const c of names) out[P + c] = [];
    const over = !!spec.over;
    const half = at.half;
    const how = spec.scale || "area";
    const tall = (g) => {
        let t = 0;
        for (const v of g.d) if (v > t) t = v;
        return t * (how === "count" ? g.n : 1);
    };
    // One scale a variable (the units of two variables differ).
    const tops = new Map();
    for (const g of gs) { const t = tall(g); if (t > (tops.get(g.vi) || 0)) tops.set(g.vi, t); }
    const side = spec.side || "both";
    const hz = !!spec.horizontal;
    for (const g of gs) {
        const c = at.of(g.li, g.vi);
        const own = tall(g);
        const unit = how === "width" ? own : (tops.get(g.vi) || 0);
        const k = (how === "count" ? g.n : 1);
        const cs = [], vs = [];
        const m = g.grid.length;
        if (m) {
            const wd = g.d.map(v => unit > 0 ? v * k / unit * half : 0);
            // Up the left side and down the right (a half: its straight
            // edge at the place).
            for (let j = 0; j < m; j++) {
                cs.push(side === "right" ? c : c - wd[j]); vs.push(g.grid[j]);
            }
            for (let j = m - 1; j >= 0; j--) {
                cs.push(side === "left" ? c : c + wd[j]); vs.push(g.grid[j]);
            }
        }
        const b = dash_box_stat(g.vals, g.ws, g.w ? spec.wkind : "", g.ids);
        let lo = Infinity, hi = -Infinity;
        for (const v of g.vals) { if (v < lo) lo = v; if (v > hi) hi = v; }
        const v0 = m ? g.grid[0] : (g.vals.length ? lo : NaN);
        const v1 = m ? g.grid[m - 1] : (g.vals.length ? hi : NaN);
        out[P + "xs"].push(hz ? vs : cs); out[P + "ys"].push(hz ? cs : vs);
        out[P + "c"].push(c);
        out[P + "q1"].push(b.q1); out[P + "med"].push(b.med); out[P + "q3"].push(b.q3);
        out[P + "lo"].push(b.lo); out[P + "hi"].push(b.hi);
        out[P + "label"].push(over ? dash_x_level_label(spec, g.li) : String((spec.labels || [])[g.vi]));
        out[P + "series"].push(g.vi);
        out[P + "fill"].push(tint(paint.fill, over ? g.vi : 0));
        out[P + "line"].push(tint(paint.line, over ? g.vi : 0));
        out[P + "n"].push(g.n);
        out[P + "bw"].push(g.h === null ? NaN : g.h);
        out[P + "members"].push(g.ids);
        out[P + (hz ? "y0" : "x0")].push(c - half);
        out[P + (hz ? "y1" : "x1")].push(c + half);
        out[P + (hz ? "x0" : "y0")].push(v0);
        out[P + (hz ? "x1" : "y1")].push(v1);
    }
    return out;
}
// dash ellipse: one ellipse a group of rows with a number in spec.var
// (y) and spec.x, the groups dash_x_row_levels'.  The ellipse is the
// set of points z with (z - m)' S^-1 (z - m) = c2, m the means and S the
// covariance matrix of the group's rows as correlate reckons them (a
// weight under spec.wvar: an fweight's sum is the rows, an aweight is
// scaled to them).  c2 for the data's ellipse at spec.level percent is
// the chi-squared quantile with 2 degrees of freedom, -2 ln(1 - p); under
// spec.mean, the ellipse of the means, Hotelling's (n - 1) / n *
// ((1 - p)^(-2 / (n - 2)) - 1).  One row a group: P_xs, P_ys (spec.n
// vertices; empty for fewer than two rows, or three under spec.mean),
// P_label, P_series (the group's index), P_n, P_mx, P_my, P_sdx, P_sdy,
// P_rho, P_level, P_members, the box P_x0, P_x1, P_y0, P_y1 and P_fill,
// P_line, the group's colours of spec.paint ({fill, line}).  With
// spec.points, instead, one number a row of the frame: P_g the row's
// group (0 for a row not drawn) and P_px its x (NaN for a row not
// drawn), for the points under the ellipses.
function dash_x_ellipse(frame, spec) {
    const P = spec.prefix + "_";
    const rid = frame[spec.row_id] || [];
    const yc = frame[spec.var] || [], xc = frame[spec.x] || [];
    const w = spec.wvar ? (frame[spec.wvar] || []) : null;
    const lv = dash_x_row_levels(frame, spec);
    const nl = dash_x_level_count(spec);
    if (spec.points) {
        const g = [], px = [];
        for (let i = 0; i < rid.length; i++) {
            const on = lv[i] >= 0 && xc[i] !== null && Number.isFinite(xc[i]);
            g.push(on ? lv[i] : 0); px.push(on ? xc[i] : NaN);
        }
        return {[P + "g"]: g, [P + "px"]: px};
    }
    const gs = [];
    for (let li = 0; li < nl; li++) gs.push({x: [], y: [], w: [], ids: []});
    for (let i = 0; i < rid.length; i++) {
        if (lv[i] < 0 || !Number.isFinite(xc[i]) || !Number.isFinite(yc[i])
            || xc[i] === null || yc[i] === null) continue;
        const g = gs[lv[i]];
        g.x.push(xc[i]); g.y.push(yc[i]); g.w.push(w ? w[i] : 1); g.ids.push(rid[i]);
    }
    const names = ["xs", "ys", "label", "series", "n", "mx", "my", "sdx", "sdy", "rho", "level", "members", "x0", "x1", "y0", "y1", "fill", "line"];
    const out = {};
    for (const c of names) out[P + c] = [];
    const paint = spec.paint || {};
    const tint = (list, i) => (list && list.length) ? list[i % list.length] : "#0072B2";
    const level = Number(spec.level) > 0 ? Number(spec.level) : 95;
    const p = Math.min(0.999999, level / 100);
    const m = Math.max(8, Math.trunc(Number(spec.n) || 100));
    gs.forEach((g, li) => {
        const k = g.x.length;
        let W = 0, mx = 0, my = 0;
        for (let j = 0; j < k; j++) { W += g.w[j]; mx += g.w[j] * g.x[j]; my += g.w[j] * g.y[j]; }
        mx = k ? mx / W : NaN; my = k ? my / W : NaN;
        let sxx = 0, syy = 0, sxy = 0;
        for (let j = 0; j < k; j++) {
            const dx = g.x[j] - mx, dy = g.y[j] - my;
            sxx += g.w[j] * dx * dx; syy += g.w[j] * dy * dy; sxy += g.w[j] * dx * dy;
        }
        const n = (w && spec.wkind === "fweight") ? W : k;
        const f = n > 1 ? n / (n - 1) / W : NaN;
        const sx = Math.sqrt(sxx * f), sy = Math.sqrt(syy * f);
        const rho = (sx > 0 && sy > 0) ? Math.max(-1, Math.min(1, sxy * f / (sx * sy))) : 0;
        const c2 = spec.mean
            ? (n > 2 ? (n - 1) / n * (Math.pow(1 - p, -2 / (n - 2)) - 1) : NaN)
            : -2 * Math.log(1 - p);
        const xs = [], ys = [];
        let x0 = mx, x1 = mx, y0 = my, y1 = my;
        if (Number.isFinite(c2) && Number.isFinite(sx) && Number.isFinite(sy)) {
            const c = Math.sqrt(c2), t = Math.sqrt(1 - rho * rho);
            for (let j = 0; j < m; j++) {
                const a = 2 * Math.PI * j / m, u = Math.cos(a), v = Math.sin(a);
                const x = mx + c * sx * u, y = my + c * sy * (rho * u + t * v);
                xs.push(x); ys.push(y);
                if (x < x0) x0 = x; if (x > x1) x1 = x;
                if (y < y0) y0 = y; if (y > y1) y1 = y;
            }
        }
        out[P + "xs"].push(xs); out[P + "ys"].push(ys);
        out[P + "label"].push(spec.over ? dash_x_level_label(spec, li) : "");
        out[P + "series"].push(li);
        out[P + "n"].push(n);
        out[P + "mx"].push(mx); out[P + "my"].push(my);
        out[P + "sdx"].push(sx); out[P + "sdy"].push(sy);
        out[P + "rho"].push(k > 1 ? rho : NaN);
        out[P + "level"].push(level);
        out[P + "members"].push(g.ids);
        out[P + "x0"].push(x0); out[P + "x1"].push(x1);
        out[P + "y0"].push(y0); out[P + "y1"].push(y1);
        out[P + "fill"].push(tint(paint.fill, li));
        out[P + "line"].push(tint(paint.line, li));
    });
    return out;
}
// dash strip.  With spec.points, where each row's point stands on the
// group axis: one column a variable of spec.vars, P_p0, P_p1, ..., a
// number a row of the frame -- the place of its group (dash_x_places),
// NaN for a row not drawn -- and P_half, the half-width a group may take
// (one number).  Under spec.stack the rows of one group with one value
// stand side by side about the place, P_step apart (one number: a
// twentieth of a place, less when the longest pile would not fit).
// Without spec.points, the marks: one row a group and variable, P_c (its
// place), P_a0 and P_a1 (the ends of a mark across the place), P_mean,
// P_med, P_label, P_series (the variable's index), P_n, P_members and
// the box P_x0, P_x1, P_y0, P_y1 (swapped under spec.horizontal).
function dash_x_strip(frame, spec) {
    const P = spec.prefix + "_";
    const at = dash_x_places(spec);
    const vars = spec.vars || [];
    const out = {};
    if (spec.points) {
        const rid = frame[spec.row_id] || [];
        const lv = dash_x_row_levels(frame, spec);
        const piles = [];
        let longest = 1;
        vars.forEach((v, vi) => {
            const col = frame[v] || [];
            const pos = new Array(rid.length).fill(NaN);
            const ties = new Map();
            for (let i = 0; i < rid.length; i++) {
                if (lv[i] < 0 || col[i] === null || !Number.isFinite(col[i])) continue;
                pos[i] = at.of(lv[i], vi);
                if (!spec.stack) continue;
                const key = lv[i] + "|" + col[i];
                const pile = ties.get(key) || [];
                pile.push(i); ties.set(key, pile);
                if (pile.length > longest) longest = pile.length;
            }
            out[P + "p" + vi] = pos;
            piles.push(ties);
        });
        const step = Math.min(0.05, 2 * at.half * 0.95 / longest);
        piles.forEach((ties, vi) => {
            for (const pile of ties.values()) {
                pile.forEach((i, j) => { out[P + "p" + vi][i] += (j - (pile.length - 1) / 2) * step; });
            }
        });
        out[P + "half"] = [at.half];
        out[P + "step"] = [step];
        return out;
    }
    const gs = dash_x_groups(frame, spec);
    const names = ["c", "a0", "a1", "mean", "med", "label", "series", "n", "members", "x0", "x1", "y0", "y1"];
    for (const c of names) out[P + c] = [];
    const hz = !!spec.horizontal;
    const over = !!spec.over;
    for (const g of gs) {
        const c = at.of(g.li, g.vi);
        const ws = g.w || g.vals.map(() => 1);
        const wk = g.w ? spec.wkind : "";
        let lo = Infinity, hi = -Infinity;
        for (const v of g.vals) { if (v < lo) lo = v; if (v > hi) hi = v; }
        out[P + "c"].push(c);
        out[P + "a0"].push(c - at.half * 0.9); out[P + "a1"].push(c + at.half * 0.9);
        out[P + "mean"].push(g.vals.length ? dash_stat_value(g.vals, ws, wk, "mean", !!g.w) : NaN);
        out[P + "med"].push(g.vals.length ? dash_stat_value(g.vals, ws, wk, "median", !!g.w) : NaN);
        out[P + "label"].push(over ? dash_x_level_label(spec, g.li) : String((spec.labels || [])[g.vi]));
        out[P + "series"].push(g.vi);
        out[P + "n"].push((g.w && spec.wkind === "fweight") ? g.w.reduce((a, b) => a + b, 0) : g.vals.length);
        out[P + "members"].push(g.ids);
        out[P + (hz ? "y0" : "x0")].push(c - at.half);
        out[P + (hz ? "y1" : "x1")].push(c + at.half);
        out[P + (hz ? "x0" : "y0")].push(g.vals.length ? lo : NaN);
        out[P + (hz ? "x1" : "y1")].push(g.vals.length ? hi : NaN);
    }
    return out;
}
// A curve through the points (xs[j], ys[j]), xs rising, at the places
// at: the cubic of Fritsch and Carlson, which is monotone wherever the
// points are (so it never passes above the higher or below the lower of
// two neighbours).  A place outside xs takes the end's value.
function dash_x_monotone(xs, ys, at) {
    const n = xs.length;
    if (n < 2) return at.map(() => (n ? ys[0] : NaN));
    const h = [], d = [];
    for (let j = 0; j < n - 1; j++) { h.push(xs[j + 1] - xs[j]); d.push((ys[j + 1] - ys[j]) / h[j]); }
    const m = new Array(n);
    m[0] = d[0]; m[n - 1] = d[n - 2];
    for (let j = 1; j < n - 1; j++) m[j] = d[j - 1] * d[j] <= 0 ? 0 : (d[j - 1] + d[j]) / 2;
    for (let j = 0; j < n - 1; j++) {
        if (d[j] === 0) { m[j] = 0; m[j + 1] = 0; continue; }
        const a = m[j] / d[j], b = m[j + 1] / d[j];
        const q = a * a + b * b;
        if (q > 9) { const t = 3 / Math.sqrt(q); m[j] = t * a * d[j]; m[j + 1] = t * b * d[j]; }
    }
    let j = 0;
    return at.map(x => {
        if (x <= xs[0]) return ys[0];
        if (x >= xs[n - 1]) return ys[n - 1];
        while (j < n - 2 && x > xs[j + 1]) j++;
        while (j > 0 && x < xs[j]) j--;
        const t = (x - xs[j]) / h[j], t2 = t * t, t3 = t2 * t;
        return (2 * t3 - 3 * t2 + 1) * ys[j] + (t3 - 2 * t2 + t) * h[j] * m[j]
            + (-2 * t3 + 3 * t2) * ys[j + 1] + (t3 - t2) * h[j] * m[j + 1];
    });
}
// dash stackarea and dash streamgraph: the series stacked along x.  The
// series are the variables of spec.vars, or under spec.over the levels
// of that variable (dash_x_row_levels) of the one variable; under
// spec.reverse in the other order.  A series' value at an x is the sum
// of its rows there (a row with no number adds nothing); the x are
// spec.grid when given (the build's, kept when a filter moves), else the
// distinct x of the rows, rising.  Under spec.percent a value is its
// share, in percent, of the sum of the sizes of all values at that x.
// spec.baseline "" (stackarea): values of zero or more are stacked up
// from zero and values below zero down from it.  "silhouette": the
// stack is centred, its foot at minus half the total; "wiggle": its foot
// at -(1 / (k + 1)) * sum over series i = 1..k of (k - i + 1) * value i
// (Byron and Wattenberg's); a value below zero counts as zero under
// either.  Under spec.smooth each series is first drawn through its
// values by dash_x_monotone at eight places an interval (never below
// zero where no value is).
//
// One row a series: P_xs, P_ys (the outline: its upper edge, then its
// lower edge back), P_label, P_series (its index as drawn), P_total (the
// sum of its rows' values), P_n (its rows), P_members, P_fill (its colour of
// spec.paint.fill) and the box P_x0, P_x1, P_y0, P_y1.  With spec.flat,
// instead, one row an x: P_x, and for series k P_t<k> (its upper edge),
// P_v<k> (its value) and P_s<k> (its share of the x's total, percent).
function dash_x_stack(frame, spec) {
    const P = spec.prefix + "_";
    const rid = frame[spec.row_id] || [];
    const xc = frame[spec.x] || [];
    const lv = dash_x_row_levels(frame, spec);
    const vars = spec.vars || [];
    const over = !!spec.over;
    const k = over ? dash_x_level_count(spec) : vars.length;
    let grid = spec.grid;
    if (!grid) {
        const seen = new Set();
        for (let i = 0; i < rid.length; i++) {
            if (lv[i] >= 0 && xc[i] !== null && Number.isFinite(xc[i])) seen.add(xc[i]);
        }
        grid = Array.from(seen).sort((a, b) => a - b);
    }
    const at = new Map();
    grid.forEach((x, j) => at.set(x, j));
    let ser = [];
    for (let s = 0; s < k; s++) {
        ser.push({v: new Array(grid.length).fill(0), ids: [],
                  label: over ? dash_x_level_label(spec, s) : String((spec.labels || [])[s]), fill: s});
    }
    for (let i = 0; i < rid.length; i++) {
        if (lv[i] < 0) continue;
        const j = at.get(xc[i]);
        if (j === undefined) continue;
        for (let s = 0; s < k; s++) {
            if (over && s !== lv[i]) continue;
            const y = (frame[over ? vars[0] : vars[s]] || [])[i];
            if (y === null || y === undefined || !Number.isFinite(y)) continue;
            ser[s].v[j] += y; ser[s].ids.push(rid[i]);
        }
    }
    if (spec.reverse) ser = ser.reverse();
    for (const q of ser) q.total = q.v.reduce((a, b) => a + b, 0);
    const base = spec.baseline || "";
    let xs = grid;
    if (spec.smooth && grid.length > 2) {
        xs = [];
        for (let j = 0; j < grid.length - 1; j++) {
            for (let t = 0; t < 8; t++) xs.push(grid[j] + (grid[j + 1] - grid[j]) * t / 8);
        }
        xs.push(grid[grid.length - 1]);
        for (const q of ser) {
            const floor = Math.min(0, ...q.v);
            q.v = dash_x_monotone(grid, q.v, xs).map(v => Math.max(floor, v));
        }
    }
    const m = xs.length;
    if (base) for (const q of ser) q.v = q.v.map(v => Math.max(0, v));
    const size = new Array(m).fill(0), sum = new Array(m).fill(0);
    for (const q of ser) for (let j = 0; j < m; j++) { size[j] += Math.abs(q.v[j]); sum[j] += q.v[j]; }
    for (const q of ser) q.share = q.v.map((v, j) => size[j] > 0 ? 100 * v / size[j] : 0);
    if (spec.percent) for (const q of ser) q.v = q.share.slice();
    const up = new Array(m).fill(0), down = new Array(m).fill(0);
    if (base) {
        for (let j = 0; j < m; j++) {
            let foot = 0;
            if (base === "wiggle") {
                ser.forEach((q, i) => { foot -= (k - i) * q.v[j]; });
                foot /= (k + 1);
            } else {
                for (const q of ser) foot -= q.v[j] / 2;
            }
            up[j] = foot;
        }
    }
    for (const q of ser) {
        q.lo = new Array(m); q.hi = new Array(m);
        for (let j = 0; j < m; j++) {
            if (q.v[j] >= 0 || base) { q.lo[j] = up[j]; up[j] += q.v[j]; q.hi[j] = up[j]; }
            else { q.hi[j] = down[j]; down[j] += q.v[j]; q.lo[j] = down[j]; }
        }
    }
    const out = {};
    if (spec.flat) {
        out[P + "x"] = xs.slice();
        ser.forEach((q, i) => {
            out[P + "t" + i] = q.hi; out[P + "v" + i] = q.v; out[P + "s" + i] = q.share;
        });
        return out;
    }
    const names = ["xs", "ys", "label", "series", "total", "n", "members", "fill", "x0", "x1", "y0", "y1"];
    for (const c of names) out[P + c] = [];
    const fills = (spec.paint || {}).fill || [];
    ser.forEach((q, i) => {
        let y0 = Infinity, y1 = -Infinity;
        for (let j = 0; j < m; j++) { if (q.lo[j] < y0) y0 = q.lo[j]; if (q.hi[j] > y1) y1 = q.hi[j]; }
        out[P + "xs"].push(xs.concat(xs.slice().reverse()));
        out[P + "ys"].push(q.hi.concat(q.lo.slice().reverse()));
        out[P + "label"].push(q.label);
        out[P + "series"].push(i);
        out[P + "total"].push(q.total);
        out[P + "n"].push(q.ids.length);
        out[P + "members"].push(q.ids);
        out[P + "fill"].push(fills.length ? fills[q.fill % fills.length] : "#0072B2");
        out[P + "x0"].push(m ? xs[0] : NaN); out[P + "x1"].push(m ? xs[m - 1] : NaN);
        out[P + "y0"].push(m ? y0 : NaN); out[P + "y1"].push(m ? y1 : NaN);
    });
    return out;
}
// Round marks over lo to hi, about n of them: steps of 1, 2 or 5 times a
// power of ten, from the last mark at or below lo to the first at or
// above hi.
function dash_x_marks(lo, hi, n) {
    if (!(hi > lo)) hi = lo + 1;
    const raw = (hi - lo) / Math.max(1, n);
    const p = Math.pow(10, Math.floor(Math.log10(raw)));
    const m = raw / p;
    const step = (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * p;
    const out = [];
    const a = Math.floor(lo / step + 1e-9), b = Math.ceil(hi / step - 1e-9);
    for (let i = a; i <= b; i++) out.push(Number((i * step).toPrecision(12)));
    return out;
}
// The rows of a type that draws one statistic a category (radialbar,
// treemap, waterfall), gathered by category: a level of spec.over
// (dash_x_row_levels), within a level of spec.group ({over, levels,
// labels, otype, miss}: a second grouping read the same way) when there
// is one.  A row counts when it has a number in spec.y; with no spec.y
// (a count of rows) every row does.  Answers {cells, gspec, value_of}:
// cells maps "<group>:<level>" to {g, l, vals, ws, ids}; gspec is the
// group's spec as dash_x_row_levels and dash_x_level_label read it (null
// without one); value_of(cell) is spec.stat over the cell's rows
// (dash_stat_value under spec.wvar's weight; "count" counts them), NaN
// for no cell and for no rows.
function dash_x_cells(frame, spec) {
    const rid = frame[spec.row_id] || [];
    const y = spec.y ? (frame[spec.y] || []) : null;
    const w = spec.wvar ? (frame[spec.wvar] || []) : null;
    const lv = dash_x_row_levels(frame, spec);
    const G = spec.group || null;
    const gspec = G ? Object.assign({}, G, {row_id: spec.row_id, rows: spec.rows}) : null;
    const gl = G ? dash_x_row_levels(frame, gspec) : null;
    const count = spec.stat === "count" || !y;
    const cells = new Map();
    for (let i = 0; i < rid.length; i++) {
        if (lv[i] < 0 || (gl && gl[i] < 0)) continue;
        if (y && (y[i] === null || y[i] === undefined || !Number.isFinite(y[i]))) continue;
        const key = (gl ? gl[i] : 0) + ":" + lv[i];
        let c = cells.get(key);
        if (!c) { c = {g: gl ? gl[i] : 0, l: lv[i], vals: [], ws: [], ids: []}; cells.set(key, c); }
        c.vals.push(count ? 1 : y[i]); c.ws.push(w ? w[i] : 1); c.ids.push(rid[i]);
    }
    const value_of = function (c) {
        if (!c || !c.vals.length) return NaN;
        const v = dash_stat_value(c.vals, c.ws, w ? (spec.wkind || "") : "", count ? "count" : spec.stat, !!w);
        return (v === null || v === undefined || !Number.isFinite(v)) ? NaN : v;
    };
    return {cells: cells, gspec: gspec, value_of: value_of};
}
// The text of a statistic's value: in fmt (a variable's format) when
// there is one and the statistic is no count, else as dash_x_num writes
// a number; "" for no number.
function dash_x_value_text(v, spec) {
    if (!Number.isFinite(v)) return "";
    return (spec.fmt && spec.stat !== "count" && spec.y)
        ? String(dash_kpi_text(v, spec.fmt, null, spec.storage)).trim() : dash_x_num(v);
}
// dash radialbar: one bar a category, standing round a circle.  A bar is
// a category of dash_x_cells and its value the statistic there.  The bars are spec.slots when given ([[group,
// level], ...]: the build's, kept when a filter moves, a bar with no row
// then having no value), else those with a row: by group, then by level,
// or under spec.sort by value, least first; spec.descending turns the
// order round.
//
// The circle: the bars start spec.angle0 degrees counter-clockwise from
// three o'clock (90: twelve o'clock) and run clockwise, each in a slot
// of equal angle of which it fills four fifths; one slot is left empty
// at the start, where the rings' values are written, and half a slot
// between two groups.  A bar runs from the ring of zero out to its value
// between the radii .62 * spec.inner / 100 and .62 (the rest of the
// circle of radius 1 is the bands' and the labels'); a value below zero
// runs inward.  The scale is spec.scale: "linear" over dash_x_marks of
// the values and zero; "sqrt" the root, from zero; "log" over the whole
// powers of ten round the values; under the last two a value that is
// not above zero has no bar.
//
// One row a bar: P_a0 < P_a1 its edges (radians), P_r0 < P_r1 its radii
// (NaN with no value), P_label, P_group (its group's label), P_series
// (its group's index), P_slot ([group, level]), P_value, P_text (the
// value in spec.fmt, the variable's format; a count as it is), P_n,
// P_members, P_fill (spec.paint.fill by group), and its label's place
// outside the circle: P_lx, P_ly, P_la (its angle, read left to right)
// and P_lal ("left" or "right").  spec.flat "rings": one row a mark of
// the scale (one too near the next one out is left out), P_rr its
// radius, P_rt its text, P_rx, P_ry the text's place and P_ra its
// angle, across the radius.  spec.flat "bands": one row a group, P_b0 < P_b1 its edges,
// P_bl its label, P_bfill, P_bx, P_by, P_ba, the label's place and angle.
function dash_x_radialbar(frame, spec) {
    const P = spec.prefix + "_";
    const tally = dash_x_cells(frame, spec);
    const cells = tally.cells, G = spec.group || null, gspec = tally.gspec;
    const value_of = tally.value_of;
    let slots = spec.slots;
    if (!slots) {
        const list = Array.from(cells.values());
        for (const c of list) c.v = value_of(c);
        list.sort((a, b) => (a.g - b.g) || (spec.sort ? ((a.v - b.v) || (a.l - b.l)) : (a.l - b.l)));
        if (spec.descending) {
            // The groups keep their order; the bars turn within each.
            list.reverse();
            list.sort((a, b) => a.g - b.g);
        }
        slots = list.map(c => [c.g, c.l]);
    }
    const k = slots.length;
    const vals = slots.map(s => value_of(cells.get(s[0] + ":" + s[1])));
    // The scale.
    const scale = spec.scale || "linear";
    const drawn = vals.filter(v => Number.isFinite(v) && (scale === "linear" || v > 0));
    let marks, at;
    if (scale === "log") {
        const lo = drawn.length ? Math.min(...drawn) : 1, hi = drawn.length ? Math.max(...drawn) : 10;
        let a = Math.floor(Math.log10(lo) + 1e-12), b = Math.ceil(Math.log10(hi) - 1e-12);
        if (b <= a) b = a + 1;
        marks = [];
        for (let e = a; e <= b; e++) marks.push(Math.pow(10, e));
        at = v => v > 0 ? (Math.log10(v) - a) / (b - a) : NaN;
    } else if (scale === "sqrt") {
        marks = dash_x_marks(0, drawn.length ? Math.max(...drawn) : 1, 4);
        const top = Math.sqrt(marks[marks.length - 1]);
        at = v => v >= 0 ? Math.sqrt(v) / top : NaN;
    } else {
        marks = dash_x_marks(Math.min(0, ...drawn), Math.max(0, ...drawn), 4);
        const a = marks[0], b = marks[marks.length - 1];
        at = v => (v - a) / (b - a);
    }
    const RB = 0.62, R0 = RB * Math.min(95, Math.max(0, Number(spec.inner) || 0)) / 100;
    const rad = f => R0 + (RB - R0) * Math.min(1, Math.max(0, f));
    const zero = scale === "linear" ? at(0) : 0;
    // The slots: one empty at the start, half a one between two groups.
    let breaks = 0;
    for (let s = 1; s < k; s++) if (slots[s][0] !== slots[s - 1][0]) breaks++;
    if (G && k > 1 && slots[0][0] !== slots[k - 1][0]) breaks++;
    const unit = 2 * Math.PI / (k + 1 + breaks / 2);
    const deg = Number(spec.angle0);
    const from = (Number.isFinite(deg) ? deg : 90) * Math.PI / 180;
    const mid = [];
    let pos = 1;
    for (let s = 0; s < k; s++) {
        if (s > 0 && slots[s][0] !== slots[s - 1][0]) pos += 0.5;
        mid.push(from - (pos + 0.5) * unit);
        pos += 1;
    }
    const turn = a => {
        // A text along angle a, read left to right.
        const c = Math.cos(a);
        return c < -1e-9 ? [a + Math.PI, "right"] : [a, "left"];
    };
    const out = {};
    if (spec.flat === "rings") {
        // From the outermost in, a mark too near the last one kept is
        // left out (the root and the logarithm crowd them).
        const shown = [];
        let last = Infinity;
        for (let i = marks.length - 1; i >= 0; i--) {
            const r = rad(at(marks[i]));
            if (last - r >= 0.06 || last === Infinity) { shown.unshift(marks[i]); last = r; }
        }
        out[P + "rr"] = shown.map(m => rad(at(m)));
        out[P + "rt"] = shown.map(m => dash_x_num(m));
        out[P + "rx"] = out[P + "rr"].map(r => r * Math.cos(from - unit * 0.5));
        out[P + "ry"] = out[P + "rr"].map(r => r * Math.sin(from - unit * 0.5));
        // Written across the radius, so two marks never run together.
        let across = from - unit * 0.5 - Math.PI / 2;
        if (Math.cos(across) < -1e-9) across += Math.PI;
        out[P + "ra"] = shown.map(() => across);
        return out;
    }
    const fills = (spec.paint || {}).fill || ["#0072B2"];
    if (spec.flat === "bands") {
        for (const c of ["b0", "b1", "bl", "bfill", "bx", "by", "ba"]) out[P + c] = [];
        if (!G) return out;
        let s = 0;
        while (s < k) {
            let e = s;
            while (e + 1 < k && slots[e + 1][0] === slots[s][0]) e++;
            const hi = mid[s] + unit * 0.45, lo = mid[e] - unit * 0.45, m = (hi + lo) / 2;
            out[P + "b0"].push(lo); out[P + "b1"].push(hi);
            out[P + "bl"].push(dash_x_level_label(gspec, slots[s][0]));
            out[P + "bfill"].push(fills[slots[s][0] % fills.length]);
            out[P + "bx"].push(0.675 * Math.cos(m)); out[P + "by"].push(0.675 * Math.sin(m));
            // Along the band, upright: across the radius.
            let t = m - Math.PI / 2;
            if (Math.sin(m) < 0) t += Math.PI;
            out[P + "ba"].push(t);
            s = e + 1;
        }
        return out;
    }
    const names = ["a0", "a1", "r0", "r1", "label", "group", "series", "slot", "value", "text", "n",
                   "members", "fill", "lx", "ly", "la", "lal"];
    for (const c of names) out[P + c] = [];
    const LR = G ? 0.725 : 0.645;
    for (let s = 0; s < k; s++) {
        const c = cells.get(slots[s][0] + ":" + slots[s][1]);
        const v = vals[s], f = Number.isFinite(v) ? at(v) : NaN;
        const ok = Number.isFinite(f);
        const ra = ok ? rad(zero) : NaN, rb = ok ? rad(f) : NaN;
        out[P + "a0"].push(mid[s] - unit * 0.4); out[P + "a1"].push(mid[s] + unit * 0.4);
        out[P + "r0"].push(Math.min(ra, rb)); out[P + "r1"].push(Math.max(ra, rb));
        out[P + "label"].push(dash_x_level_label(spec, slots[s][1]));
        out[P + "group"].push(G ? dash_x_level_label(gspec, slots[s][0]) : "");
        out[P + "series"].push(slots[s][0]);
        out[P + "slot"].push([slots[s][0], slots[s][1]]);
        out[P + "value"].push(v);
        out[P + "text"].push(dash_x_value_text(v, spec));
        out[P + "n"].push(c ? c.ids.length : 0);
        out[P + "members"].push(c ? c.ids : []);
        out[P + "fill"].push(fills[slots[s][0] % fills.length]);
        const t = turn(mid[s]);
        out[P + "lx"].push(LR * Math.cos(mid[s])); out[P + "ly"].push(LR * Math.sin(mid[s]));
        out[P + "la"].push(t[0]); out[P + "lal"].push(t[1]);
    }
    return out;
}
// The squarified layout of Bruls, Huizing and van Wijk: items ([{v}],
// each v above zero) laid in the rectangle from (x, y), w wide and h
// high (y grows downward), largest first, in rows along the shorter
// side, a row closed when one more item would make its worst rectangle
// less square.  Sets x0, y0, x1, y1 on each item; the areas are in
// proportion to v and fill the rectangle.
function dash_x_squarify(items, x, y, w, h) {
    const list = items.slice().sort((a, b) => b.v - a.v);
    let sum = 0;
    for (const it of list) sum += it.v;
    if (!(sum > 0) || !(w > 0) || !(h > 0)) {
        for (const it of list) { it.x0 = x; it.x1 = x; it.y0 = y; it.y1 = y; }
        return;
    }
    const k = w * h / sum;
    const worst = function (row, s, side) {
        // The least square rectangle of a row of total area s along a
        // side of that length.
        let big = 0, small = Infinity;
        for (const a of row) { if (a > big) big = a; if (a < small) small = a; }
        return Math.max(side * side * big / (s * s), s * s / (side * side * small));
    };
    let i = 0;
    while (i < list.length) {
        const side = Math.min(w, h);
        const row = [list[i].v * k];
        let s = row[0], j = i + 1;
        while (j < list.length) {
            const a = list[j].v * k;
            if (worst(row.concat([a]), s + a, side) > worst(row, s, side)) break;
            row.push(a); s += a; j++;
        }
        const deep = s / side;
        let at = 0;
        for (let m = i; m < j; m++) {
            const len = row[m - i] / deep;
            if (w >= h) {
                list[m].x0 = x; list[m].x1 = x + deep; list[m].y0 = y + at; list[m].y1 = y + at + len;
            } else {
                list[m].y0 = y; list[m].y1 = y + deep; list[m].x0 = x + at; list[m].x1 = x + at + len;
            }
            at += len;
        }
        if (w >= h) { x += deep; w -= deep; } else { y += deep; h -= deep; }
        i = j;
    }
}
// Black or white, whichever reads on the colour css ("#rrggbb").
function dash_x_ink(css) {
    const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(String(css));
    if (!m) return "#000000";
    const l = (0.299 * parseInt(m[1], 16) + 0.587 * parseInt(m[2], 16) + 0.114 * parseInt(m[3], 16)) / 255;
    return l > 0.6 ? "#000000" : "#ffffff";
}
// dash treemap: one rectangle a category of dash_x_cells, its area the
// statistic there; a category whose value is not above zero is left
// out.  The rectangles fill the region from (0, 0) to (spec.shape, 1)
// (its width over its height as drawn) by dash_x_squarify; under
// spec.group the groups are laid out first, each by the sum of its
// categories, and a group's categories within its rectangle less
// spec.pad percent of the region's height on every side.
//
// One row a rectangle: P_x0, P_x1, P_y0 < P_y1 (y upward), P_label,
// P_group (its group's label), P_series (its group's index, its own
// level's without groups), P_value, P_text, P_share (its percent of all,
// one decimal), P_n, P_members, P_fill (spec.paint.fill by P_series),
// P_ink (black or white, to read on the fill), and its label: P_cx,
// P_cy the middle and P_lt the text of spec.show ("name", "value",
// "percent" or "none"), "" when the text has no room in the rectangle
// at spec.px ([the region's width, its height] in pixels) in letters of
// spec.font pixels.
function dash_x_treemap(frame, spec) {
    const P = spec.prefix + "_";
    const tally = dash_x_cells(frame, spec);
    const G = spec.group || null, gspec = tally.gspec;
    const W = Number(spec.shape) > 0 ? Number(spec.shape) : 1.45, H = 1;
    const items = [];
    for (const c of tally.cells.values()) {
        const v = tally.value_of(c);
        if (v > 0) items.push({v: v, c: c});
    }
    let total = 0;
    for (const it of items) total += it.v;
    if (G) {
        const groups = new Map();
        for (const it of items) {
            let g = groups.get(it.c.g);
            if (!g) { g = {v: 0, kids: []}; groups.set(it.c.g, g); }
            g.v += it.v; g.kids.push(it);
        }
        const gs = Array.from(groups.values());
        dash_x_squarify(gs, 0, 0, W, H);
        const pad = Math.max(0, Number(spec.pad) || 0) / 100;
        for (const g of gs) {
            const p = Math.min(pad, (g.x1 - g.x0) / 4, (g.y1 - g.y0) / 4);
            dash_x_squarify(g.kids, g.x0 + p, g.y0 + p, g.x1 - g.x0 - 2 * p, g.y1 - g.y0 - 2 * p);
        }
    } else {
        dash_x_squarify(items, 0, 0, W, H);
    }
    items.sort((a, b) => (a.c.g - b.c.g) || (a.c.l - b.c.l));
    const names = ["x0", "x1", "y0", "y1", "label", "group", "series", "value", "text", "share", "n",
                   "members", "fill", "ink", "cx", "cy", "lt"];
    const out = {};
    for (const n of names) out[P + n] = [];
    const fills = (spec.paint || {}).fill || ["#0072B2"];
    const px = spec.px || [500, 345], font = Number(spec.font) || 11;
    for (const it of items) {
        const c = it.c, si = G ? c.g : c.l;
        const label = dash_x_level_label(spec, c.l);
        const text = dash_x_value_text(it.v, spec);
        const share = (total > 0 ? (100 * it.v / total).toFixed(1) : "0.0") + "%";
        const fill = fills[si % fills.length];
        out[P + "x0"].push(it.x0); out[P + "x1"].push(it.x1);
        out[P + "y0"].push(H - it.y1); out[P + "y1"].push(H - it.y0);
        out[P + "label"].push(label);
        out[P + "group"].push(G ? dash_x_level_label(gspec, c.g) : "");
        out[P + "series"].push(si);
        out[P + "value"].push(it.v);
        out[P + "text"].push(text);
        out[P + "share"].push(share);
        out[P + "n"].push(c.ids.length);
        out[P + "members"].push(c.ids);
        out[P + "fill"].push(fill);
        out[P + "ink"].push(dash_x_ink(fill));
        out[P + "cx"].push((it.x0 + it.x1) / 2);
        out[P + "cy"].push(H - (it.y0 + it.y1) / 2);
        const lt = spec.show === "none" ? "" : spec.show === "value" ? text
            : spec.show === "percent" ? share : label;
        const wide = (it.x1 - it.x0) / W * px[0], high = (it.y1 - it.y0) / H * px[1];
        out[P + "lt"].push((lt.length * font * 0.6 + 6 <= wide && font * 1.4 <= high) ? lt : "");
    }
    return out;
}
// dash waterfall: one bar a step -- a level of spec.over -- from the
// running total before it to the running total after, the step's change
// the statistic of dash_x_cells there (0 for a step with no row).  The
// steps are spec.order when given (level indices: the build's, kept
// when a filter moves), else the levels with a row in their own order,
// or under spec.sort by change, least first (spec.descending: greatest
// first).  After each step whose level index is in spec.subtotals a bar
// from zero to the running total is added, and after the last step,
// unless spec.nototal, the bar of the total (spec.total_text, "Total").
//
// One row a bar, at the places 1, 2, ...: P_pos, P_p0 and P_p1 (its
// edges, .35 either side), P_lo < P_hi (its ends on the value axis),
// P_label, P_kind ("rise", "fall", "total" or "subtotal"), P_change,
// P_run (the running total after it), P_ctext and P_rtext (the two as
// texts), P_n, P_members (a total's: every row so far), P_fill
// (spec.paint: rise, fall, total), the connector to the next bar P_k0,
// P_k1 (places) at P_ky (NaN on the last bar and under spec.noconnect),
// and its label P_bt -- spec.blabel "bar" the change, "total" the
// running total, else "" -- at P_by, the bar's upper end, and ending
// at P_be, which the value axis holds so the label is not cut off.  Under
// spec.horizontal the places run the other way, the first bar at the
// highest.
function dash_x_waterfall(frame, spec) {
    const P = spec.prefix + "_";
    const tally = dash_x_cells(frame, spec);
    const byLevel = new Map();
    for (const c of tally.cells.values()) byLevel.set(c.l, c);
    let order = spec.order;
    if (!order) {
        const list = Array.from(byLevel.values()).map(c => ({l: c.l, v: tally.value_of(c)}));
        list.sort((a, b) => spec.sort ? ((a.v - b.v) || (a.l - b.l)) : (a.l - b.l));
        if (spec.sort && spec.descending) list.reverse();
        order = list.map(e => e.l);
    }
    const out = {};
    const names = ["pos", "p0", "p1", "lo", "hi", "label", "kind", "change", "run", "ctext", "rtext",
                   "n", "members", "fill", "k0", "k1", "ky", "bt", "by", "be"];
    for (const n of names) out[P + n] = [];
    const paint = spec.paint || {};
    const subs = new Set(spec.subtotals || []);
    let run = 0, pos = 0;
    const sofar = [];
    const push = function (label, kind, from, to, change, n, ids) {
        pos += 1;
        out[P + "pos"].push(pos); out[P + "p0"].push(pos - 0.35); out[P + "p1"].push(pos + 0.35);
        out[P + "lo"].push(Math.min(from, to)); out[P + "hi"].push(Math.max(from, to));
        out[P + "label"].push(label); out[P + "kind"].push(kind);
        out[P + "change"].push(change); out[P + "run"].push(to);
        out[P + "ctext"].push(dash_x_value_text(change, spec));
        out[P + "rtext"].push(dash_x_value_text(to, spec));
        out[P + "n"].push(n); out[P + "members"].push(ids);
        out[P + "fill"].push(kind === "rise" ? (paint.rise || "#0072B2")
            : kind === "fall" ? (paint.fall || "#E69F00") : (paint.total || "#999999"));
        out[P + "bt"].push(spec.blabel === "bar" ? dash_x_value_text(change, spec)
            : spec.blabel === "total" ? dash_x_value_text(to, spec) : "");
        out[P + "by"].push(Math.max(from, to));
    };
    for (const l of order) {
        const c = byLevel.get(l);
        const raw = tally.value_of(c);
        const v = Number.isFinite(raw) ? raw : 0;
        if (c) for (const id of c.ids) sofar.push(id);
        push(dash_x_level_label(spec, l), v < 0 ? "fall" : "rise", run, run + v, v, c ? c.ids.length : 0, c ? c.ids : []);
        run += v;
        if (subs.has(l)) push(spec.subtotal_text || "Subtotal", "subtotal", 0, run, run, sofar.length, sofar.slice());
    }
    if (!spec.nototal) push(spec.total_text || "Total", "total", 0, run, run, sofar.length, sofar.slice());
    const m = pos;
    // P_be: where a bar's label ends, which the value axis must hold: the
    // label's height past the bar's end (7% of the bars' span) or, lying,
    // its width (2% and 1.8% a character).
    const span = m ? Math.max.apply(null, out[P + "hi"]) - Math.min.apply(null, out[P + "lo"]) : 0;
    for (let i = 0; i < m; i++) {
        const t = out[P + "bt"][i];
        out[P + "be"].push(out[P + "by"][i] + (t === "" ? 0
            : (spec.horizontal ? 0.02 + 0.018 * t.length : 0.07) * span));
    }
    for (let i = 0; i < m; i++) {
        const last = i === m - 1 || spec.noconnect;
        out[P + "k0"].push(last ? NaN : i + 1 + 0.35);
        out[P + "k1"].push(last ? NaN : i + 2 - 0.35);
        out[P + "ky"].push(last ? NaN : out[P + "run"][i]);
    }
    if (spec.horizontal) {
        for (const n of ["pos", "p0", "p1", "k0", "k1"]) out[P + n] = out[P + n].map(v => m + 1 - v);
        const lo = out[P + "p1"], hi = out[P + "p0"];
        out[P + "p0"] = lo; out[P + "p1"] = hi;
    }
    return out;
}
// dash network and dash map (WP-60): the rows of one of a network's or a
// map's tables (spec.table: the links', the arrowheads' or the nodes'
// columns; the areas' or the points') that the kept rows leave drawn.  spec.keys holds, a table row, the ids of the data rows it
// stands on (null: on none, always drawn); with spec.need "all" a row is
// drawn when every one of them is kept, else when any is.  The places
// are the build's: nothing moves.  The column <prefix>_members holds each
// drawn row's kept data rows.
function dash_x_network(frame, spec) {
    const have = new Set(frame[spec.row_id] || []);
    const keys = spec.keys || [], all = spec.need === "all";
    const keep = [], members = [];
    for (let i = 0; i < keys.length; i++) {
        const k = keys[i];
        if (!k) { keep.push(i); members.push([]); continue; }
        const got = k.filter(v => have.has(v));
        if (all ? got.length === k.length : got.length > 0) { keep.push(i); members.push(got); }
    }
    const out = {};
    for (const c of Object.keys(spec.table)) {
        const col = spec.table[c];
        out[c] = keep.map(i => col[i]);
    }
    out[spec.prefix + "_members"] = members;
    return out;
}
const DASH_CMD = {network: dash_x_network, map: dash_x_network, treemap: dash_x_treemap, waterfall: dash_x_waterfall, radialbar: dash_x_radialbar, hexbin: dash_x_hexbin, heatmap: dash_x_heatmap, ridgeline: dash_x_ridgeline, violin: dash_x_violin, ellipse: dash_x_ellipse, strip: dash_x_strip, stackarea: dash_x_stack, streamgraph: dash_x_stack, c_cchart: dash_c_qc, c_pchart: dash_c_qc, c_rchart: dash_c_qc, c_xchart: dash_c_qc, c_shewhart: dash_c_qc, c_serrbar: dash_c_qc, c_cusum: dash_c_qc, c_sts_graph: dash_c_sts, c_sts: dash_c_sts, c_ac: dash_c_corr, c_pac: dash_c_corr, c_xcorr: dash_c_corr, c_roctab: dash_c_roc, c_roccomp: dash_c_roc, c_quantile: dash_c_quantile, c_histogram: dash_c_histogram, c_kdensity: dash_c_kdensity, c_lpoly: dash_c_lpoly, c_qnorm: dash_c_qnorm, c_pnorm: dash_c_pnorm, c_qchi: dash_c_qchi, c_pchi: dash_c_pchi, c_qqplot: dash_c_qqplot, c_symplot: dash_c_symplot, c_spikeplot: dash_c_spikeplot, c_grmeanby: dash_c_grmeanby, c_dotplot: dash_c_dotplot};
// The shapes of one aggregated layer and its category axis (WP-52 SE-1):
// {shapes, axis} over frame (equal-length columns by variable name, with
// the row-id column spec.row_id) for spec (kind, stats, over, flags,
// weights and the optional keys the helpers read).  With spec.keep (the
// build's {axis, slots}) the places, labels and order are the build's
// and only the values are counted afresh; axis.stale then says whether a
// fresh graph of these rows would show other categories or another
// order.  A box layer also answers `outside', its second table
// (dash_shapes_outside).  A pie's slices are dash_shapes_pie's.  An over
// level's `total' adds its extra category (dash_shapes_total).  Throws
// for a kind that is not bar, dot, box or pie.
function dash_agg_shapes(frame0, spec) {
    const kind = spec.kind;
    if (kind === 'pie') return dash_shapes_pie(frame0, spec);
    if (kind !== 'bar' && kind !== 'dot' && kind !== 'box') {
        throw new Error('kind ' + kind + ' unknown');
    }
    const frame = dash_shapes_total(frame0, spec);
    const rows = dash_shapes_rows(frame, spec);
    const found = dash_shapes_groups(frame, spec, rows);
    const table = dash_shapes_table(frame, spec, found, rows);
    const groups = dash_shapes_sort(frame, spec, found, rows, table);
    const fresh = dash_shapes_place_bar(table, groups, spec);
    if (!spec.keep) {
        if (kind === 'box') fresh.outside = dash_shapes_outside(fresh.shapes, table, spec);
        return fresh;
    }
    const K = spec.prefix + '_key';
    const shapes = dash_shapes_fill(spec.keep.slots, table, spec);
    const a = fresh.shapes[K], b = shapes[K];
    let stale = a.length !== b.length;
    for (let i = 0; !stale && i < a.length; i++) stale = a[i] !== b[i];
    const reach = dash_shapes_reach(shapes, spec);
    const kept = {shapes: shapes, axis: Object.assign({}, spec.keep.axis, {
        value_min: reach[0], value_max: reach[1], stale: stale})};
    if (kind === 'box') kept.outside = dash_shapes_outside(shapes, table, spec);
    return kept;
}
// A histogram's bin -> rows after a move: the kept rows' values (and ids)
// as the histogram branch keeps them -- a missing value, a missing or
// non-positive weight, a value with no Stata date dropped -- binned over
// the full grid the branch counts on (ac.start, ac.width, ac.bin bars)
// and sliced to the drawn bars (ac.bin_first on), as the counts are.
function dash_hist_bin_rows(ac, xc, rid, wc, n_bins) {
    const xs = [], ids = [];
    for (let i = 0; i < xc.length; i++) {
        let v = xc[i];
        if (v === null || v === undefined || isNaN(v)) continue;
        let w = wc ? wc[i] : 1;
        if (wc && (w === null || w === undefined || isNaN(w))) continue;
        if (ac.datekind) { v = dash_stata_value_of(v, ac.datekind); if (v === null) continue; }
        if (wc && ac.wdatekind) { w = dash_stata_value_of(w, ac.wdatekind); if (w === null) continue; }
        if (wc && !(w > 0)) continue;
        xs.push(v); ids.push(rid ? rid[i] : null);
    }
    const first = ac.bin_first || 0, n_grid = ac.bin || n_bins;
    const grid = [];
    for (let k = 0; k <= n_grid; k++) grid.push(ac.start + k * ac.width);
    return dash_bin_members(grid, xs, ids).slice(first, first + n_bins);
}
// A histogram's or a kdensity's kept values after a move, {vals, wts}:
// with a weight column wc, PAIRS, a row kept only when its value and its
// weight are numbers (each read in its Stata units under ac.datekind and
// ac.wdatekind, a value with no Stata date dropped with its row) and the
// weight is above 0; without one, the values that are numbers (in Stata
// units under ac.datekind) and wts null.  The rows GlyphMapper.
// _layer_weights keeps for the first draw (through _layer_units).
function dash_agg_rows(ac, raw_col, wc) {
    let vals, wts = null;
    if (wc) {
        vals = []; wts = [];
        for (let i = 0; i < raw_col.length; i++) {
            let v = raw_col[i], w = wc[i];
            if (v === null || v === undefined || isNaN(v)) continue;
            if (w === null || w === undefined || isNaN(w)) continue;
            // WP-29 P0.8: a date (and a date weight) in its Stata units,
            // as the Python mapper reads it; a value with no Stata date is
            // dropped with its row.  After the null tests: Number(null) is
            // 0, a 1960 date.
            if (ac.datekind) {
                v = dash_stata_value_of(v, ac.datekind);
                if (v === null) continue;
            }
            if (ac.wdatekind) {
                w = dash_stata_value_of(w, ac.wdatekind);
                if (w === null) continue;
            }
            if (!(w > 0)) continue;
            vals.push(v); wts.push(w);
        }
    } else {
        vals = raw_col.filter(v => v !== null && v !== undefined && !isNaN(v));
        if (ac.datekind) {
            vals = vals.map(v => dash_stata_value_of(v, ac.datekind))
                       .filter(v => v !== null);
        }
    }
    return {vals: vals, wts: wts};
}
// Stata's default bar count for N observations (the frequency weights'
// sum): trunc(min(sqrt N, 10 log10 N)), 1 when N < 1 (measured: auto/mpg,
// N 74, gives 8 and nlsw88/wage, N 2246, 33, both truncated;
// test/fixtures/stat_truth.json).
function dash_hist_bin_count(nw) {
    return nw < 1 ? 1 : Math.max(1, Math.trunc(Math.min(Math.sqrt(nw), 10 * Math.log(nw) / Math.log(10))));
}
// twoway's histogram grid over the kept values (vals, and their frequency
// weights wts or null; twoway__histogram_gen.ado): discrete, each distinct
// value a bar of width or the smallest spacing (1 for one value), from min
// - width/2, int((max - start)/width + .5) bars; else from start or the
// minimum, width() bars to the maximum, or bin (else dash_hist_bin_count
// of the weights' sum, rounded) bars over it; one bar of width 1 when
// every value is equal and no width is given; at most 1000 bars (a width
// that needs more is dropped).  width, start, bin: the options' numbers or
// null.  {start, width, bin, edges, over: the bar count the cap cut, or
// null; dropped: whether width was dropped}; the edges start + width * k.
// The histogram branch's rebin; GlyphMapper._histogram_grid draws first
// with it.
function dash_hist_grid(vals, wts, discrete, width, start, bin) {
    let glo = Infinity, ghi = -Infinity;
    for (const v of vals) { if (v < glo) glo = v; if (v > ghi) ghi = v; }
    let nw = vals.length;
    if (wts) { let t = 0; for (const x of wts) t += x; nw = Math.round(t); }
    let gw = (typeof width === 'number') ? width : null;
    let gs, nb, over = null, dropped = false;
    if (discrete) {
        if (gw === null) {
            const u = Array.from(new Set(vals)).sort((a, b) => a - b);
            let m = Infinity;
            for (let k = 1; k < u.length; k++) { const d = u[k] - u[k - 1]; if (d > 0 && d < m) m = d; }
            gw = isFinite(m) ? m : 1;
        }
        gs = glo - gw / 2;
        nb = Math.max(1, Math.trunc((ghi - gs) / gw + 0.5));
        if (nb > 1000) { over = nb; nb = 1000; gw = (ghi - gs) / nb; }
    } else {
        gs = (typeof start === 'number') ? start : glo;
        if (ghi === glo && gw === null) gw = 1;
        let span = ghi - gs;
        if (span <= 0) span = gw !== null ? 0 : (Math.abs(ghi) || 1);
        if (gw !== null) {
            const r = gw ? span / gw : Infinity;
            if (!isFinite(r) || r > 1000) { gw = null; nb = dash_hist_bin_count(nw); dropped = true; }
            else nb = Math.ceil(r);
        } else {
            nb = (typeof bin === 'number') ? Math.trunc(bin) : dash_hist_bin_count(nw);
        }
        nb = Math.max(1, nb);
        if (nb > 1000) { over = nb; nb = 1000; gw = null; }
        if (gw === null) gw = span / nb;
    }
    const ge = [];
    for (let k = 0; k <= nb; k++) ge.push(gs + gw * k);
    return {start: gs, width: gw, bin: nb, edges: ge, over: over, dropped: dropped};
}
// Each bar's count over n_grid bars of width from start: value v is bar
// floor((v - start)/width), an index below 0 folded into bar 0 and one at
// or past the last edge into the last bar (twoway__histogram_gen.ado:
// 200-203, for the discrete grid and the continuous one alike), counted
// its frequency weight's times (wts, or 1 each when null); every count 0
// when width is not above 0.  The histogram branch's count;
// GlyphMapper._histogram_counts draws first with it.
function dash_hist_counts(vals, wts, start, width, n_grid) {
    const counts = new Array(n_grid).fill(0);
    if (width > 0) {
        for (let vi = 0; vi < vals.length; vi++) {
            const v = vals[vi];
            // An fweight counts its observation that many times; the
            // density then divides by the weight total, as Stata's
            // `tabulate midbin [fw]' does.
            const wv = wts ? wts[vi] : 1;
            let b = Math.floor((v - start) / width);
            if (b < 0) b = 0;
            if (b > n_grid - 1) b = n_grid - 1;
            counts[b] += wv;
        }
    }
    return counts;
}
// _dash_weighted_sizes (WP-31 C9): marker i at base * scale * sqrt(w_i),
// scale = 1.5 / sqrt(w_min), cut to cap / sqrt(w_max) when
// scale * sqrt(w_max) would pass cap; a weight at or below zero anywhere
// leaves 1.5 / sqrt(w_min) infinite, so the cut's scale is used.  A
// missing weight's marker is 0, a negative one's NaN (not drawn); with
// no weight above zero every entry is NaN.
function dash_weighted_sizes(w, base, cap) {
    const n = w.length;
    const out = new Array(n).fill(NaN);
    const fin = (v) => typeof v === "number" && isFinite(v);
    let wmin = Infinity, wmax = -Infinity, any = false;
    for (const v of w) if (fin(v)) { any = true; if (v < wmin) wmin = v; if (v > wmax) wmax = v; }
    if (!any || !(wmax > 0)) return out;
    let scale = wmin > 0 ? 1.5 / Math.sqrt(wmin) : Infinity;
    if (scale * Math.sqrt(wmax) > cap) scale = cap / Math.sqrt(wmax);
    for (let i = 0; i < n; i++) {
        const v = w[i];
        if (!fin(v)) out[i] = 0;
        else if (v >= 0) out[i] = base * scale * Math.sqrt(v);
    }
    return out;
}
// _dash_rescale_wsizes: each size column a "dash_wsize=" tag names
// (GlyphMapper._weight_markers: column|weight|x field|y field|base|cap|
// view column) recomputed over the rows the source now holds that its
// renderer draws -- finite x and y, and marked in the view column when
// the renderer has a view -- so the kept rows' weights set the scale.
function dash_rescale_wsizes(src) {
    const d = src.data;
    let done = false;
    for (const t of (src.tags || [])) {
        if (typeof t !== "string" || !t.startsWith("dash_wsize=")) continue;
        const p = t.slice(11).split("|");
        if (p.length !== 6 && p.length !== 7) continue;
        const [col, wexp, xf, yf] = p;
        // The rows a renderer drawn through a view draws (WP-31 H1).
        const inc = (p.length === 7 && p[6]
                     && Object.prototype.hasOwnProperty.call(d, p[6])) ? d[p[6]] : null;
        const base = Number(p[4]), cap = Number(p[5]);
        if (!Object.prototype.hasOwnProperty.call(d, col)
            || !Object.prototype.hasOwnProperty.call(d, wexp)) continue;
        const W = d[wexp], n = W.length;
        const num = (v) => (v === null || v === undefined) ? NaN : Number(v);
        // The x and y fields the source holds, looked up once, not at
        // every row (ARCH-4 5a: the build runs this over every row).
        const fs = [];
        for (const f of [xf, yf]) {
            if (f && Object.prototype.hasOwnProperty.call(d, f)) fs.push(d[f]);
        }
        const idx = [];
        for (let i = 0; i < n; i++) {
            let ok = !inc || inc[i] === true || inc[i] === 1;
            for (let j = 0; j < fs.length; j++) if (!isFinite(num(fs[j][i]))) ok = false;
            if (ok) idx.push(i);
        }
        const sz = dash_weighted_sizes(idx.map(i => num(W[i])), base, cap);
        const out = new Array(n).fill(NaN);
        for (let k = 0; k < idx.length; k++) out[idx[k]] = sz[k];
        d[col] = out;
        done = true;
    }
    if (done) src.change.emit();
}
// ---- WP-31 F1: the fit layers' shared helpers (S10) ----
// Every later estimator port (lfitci..fpfitci, contour) builds on these.
// Named function declarations, hoisted, so js_runner.run_fit_js_block's
// helper slice carries them; later sections insert theirs before the
// helpers' end marker below.
// The kept rows of a fit layer: x, y (and a weight) as PAIRS, a row
// surviving only when every one is a finite number (a date read in its
// Stata units, dash_stata_value_of) -- the joint drop
// GlyphMapper._layer_units applies.  Then the weight's rules, in
// _layer_weights' order: a negative weight empties the layer when
// ac.wneg is "empty" (twoway refuses it), a non-integer fweight empties
// it (regress cannot use it), and a weight of zero or below leaves the
// sample with its row.  null when a column is missing.
function dash_fit_rows(ac, data, pick) {
    const xc = pick(data[ac.xvar]), yc = pick(data[ac.yvar]);
    if (!xc || !yc) return null;
    const wc = ac.wvar ? pick(data[ac.wvar]) : null;
    if (ac.wvar && !wc) return null;
    const r = dash_kept_rows([xc, yc], [ac.xdatekind, ac.ydatekind], wc,
                             ac.wdatekind, ac.wneg, ac.wtype);
    return {x: r.cols[0], y: r.cols[1], w: r.w};
}
// A layer's kept rows and weights (WP-29 P0.8, P0.17; GlyphMapper._masked,
// _layer_weights and _layer_weight_values_state call it, dash_fit_rows is
// its form for a fit's x and y): cols, one column per variable over the
// rows the layer counts, and its weight's column wc (or null).  A row
// survives only when each of its values, the weight's too, is a finite
// number and, read in its Stata units (kinds[k], wkind:
// dash_stata_value_of), a date that has one -- the joint drop, as
// marksample drops a row.  Then the weight's rules, in their order: a
// negative weight empties the layer when wneg is "empty" (twoway refuses
// it, r(402), or fracpoly cannot fit it), a non-integer fweight (wtype
// "fw") empties it (regress cannot use it), and a weight of zero or below
// leaves the sample with its row, as regress, fracpoly and the smoothers
// leave it.  Returns {cols, w (null without a weight), state ("negative",
// "nonint", or null when the layer is not emptied), rows (the rows the
// joint drop kept), neg (their negative weights)}.  Measured on twoway:
// weighted_markers_truth.json, the WP-18 review (_DASH_WEIGHT_NEG_EXCLUDED).
function dash_kept_rows(cols, kinds, wc, wkind, wneg, wtype) {
    const m = cols.length, n = m ? cols[0].length : (wc ? wc.length : 0);
    const fin = (v) => typeof v === "number" && isFinite(v);
    const kept = [], w = [], row = new Array(m);
    for (let k = 0; k < m; k++) kept.push([]);
    for (let i = 0; i < n; i++) {
        let ok = true;
        for (let k = 0; k < m; k++) if (!fin(cols[k][i])) { ok = false; break; }
        let wv = wc ? wc[i] : 1;
        if (!ok || !fin(wv)) continue;
        for (let k = 0; k < m; k++) {
            let v = cols[k][i];
            if (kinds[k]) { v = dash_stata_value_of(v, kinds[k]); if (v === null) { ok = false; break; } }
            row[k] = v;
        }
        if (!ok) continue;
        if (wc && wkind) { wv = dash_stata_value_of(wv, wkind); if (wv === null) continue; }
        for (let k = 0; k < m; k++) kept[k].push(row[k]);
        w.push(wv);
    }
    if (!wc) return {cols: kept, w: null, state: null, rows: w.length, neg: 0};
    let neg = 0, frac = false;
    for (const v of w) { if (v < 0) neg++; if (v !== Math.floor(v)) frac = true; }
    const state = (neg && wneg === "empty") ? "negative"
        : ((frac && wtype === "fw") ? "nonint" : null);
    if (state !== null) {
        return {cols: kept.map(() => []), w: [], state: state, rows: w.length, neg: neg};
    }
    const out = kept.map(() => []), kw = [];
    for (let i = 0; i < w.length; i++) {
        if (w[i] > 0) { for (let k = 0; k < m; k++) out[k].push(kept[k][i]); kw.push(w[i]); }
    }
    return {cols: out, w: kw, state: null, rows: w.length, neg: neg};
}
// Weights as regress uses them (_dash_weight_norm): aweights and
// pweights scaled to sum to n, fweights raw, unit weights when none.
function dash_weight_norm(w, wtype, n) {
    if (!w) return new Array(n).fill(1);
    if (wtype === "fw") return w.slice();
    let s = 0;
    for (const v of w) s += v;
    return w.map(v => v * (w.length / s));
}
// Stata's grid (_fit_grid, _dash_range_bounds): n points from the kept
// rows' min to max, or over range() -- [lo, hi] as written, null for a
// "." (the data's own bound), read in either order -- as numpy's
// linspace places them (i * step + lo, the last point exactly hi); one
// point, at the low end, for n(1).  atobs (WP-31 C9, S11's key): the kept
// rows' distinct x, sorted, as np.unique gives them.
function dash_fit_grid(x, n, range, atobs) {
    if (atobs) return Array.from(new Set(x)).sort((a, b) => a - b);
    let lo = Infinity, hi = -Infinity;
    for (const v of x) { if (v < lo) lo = v; if (v > hi) hi = v; }
    if (!(lo <= hi)) { lo = 0; hi = 0; }
    if (range) {
        const a = (range[0] === null) ? lo : range[0];
        const b = (range[1] === null) ? hi : range[1];
        if (isFinite(a) && isFinite(b)
                && isFinite(Math.max(a, b) - Math.min(a, b))) {
            lo = Math.min(a, b); hi = Math.max(a, b);
        }
    }
    const k = Math.max(1, Math.floor(n));
    if (k === 1) return [lo];
    const step = (hi - lo) / (k - 1);
    const out = new Array(k);
    for (let i = 0; i < k; i++) out[i] = (step === 0) ? lo : i * step + lo;
    out[k - 1] = hi;
    return out;
}
// _dash_units_to_axis: a Stata value of date kind as epoch ms on the
// axis (a period kind at its period's start, a fraction of a period
// linearly toward the next one's); the value itself when kind is null (a
// date sharing a numeric axis, _on_axis); NaN when not a number, outside
// Stata's dates (01jan0100 to 31dec9999), or of an unknown kind.  The
// page's one definition of a date's axis position (ARCH-4 task 5a):
// _dash_units_to_axis calls it, and dash_on_axis, dash_fit_write and
// the colour key's ticks (dash_cvar_key_ticks).
function dash_axis_value_of(v, kind) {
    if (!(typeof v === "number" && isFinite(v))) return NaN;
    if (!kind) return v;
    const E = -315619200000, LO = -58695840000000, HI = 253717919999999;
    let out;
    if (kind === "td") out = v * 86400000 + E;
    else if (kind === "tc" || kind === "tC") out = v + E;
    else if (kind === "tw" || kind === "tm" || kind === "tq" || kind === "th"
             || kind === "ty") {
        if (!(Math.abs(v) < 1e7)) return NaN;
        // Whole period u at its first day (dash_period_start_days); none
        // outside Stata's dates, a bound that holds the first day of every
        // period of the years 100 to 9999 and of no other.
        const start = (u) => {
            const ms = dash_period_start_days(u, kind) * 86400000 - E;
            return (ms >= LO && ms <= HI) ? ms + E : NaN;
        };
        const f = Math.floor(v);
        const a = start(f);
        out = (v === f) ? a : a + (v - f) * (start(f + 1) - a);
    } else return NaN;
    return (isFinite(out) && out >= LO + E && out <= HI + E) ? out : NaN;
}
// The first n of a computed layer's values (Stata units) placed on an
// axis of date kind `kind` (null: an axis that is no date axis), as
// [drawn, off]: each value's position (dash_axis_value_of), and 1 where a
// finite value has no position there (a date outside Stata's dates),
// else 0.  dash_fit_write drops a point any of whose values is off, as
// GlyphMapper._on_axis marks them for _drop_off_dates on the first draw
// (whose note is the build's own).
function dash_on_axis(vals, kind, n) {
    const drawn = new Array(n), off = new Array(n);
    for (let i = 0; i < n; i++) {
        const v = vals[i], d = dash_axis_value_of(v, kind);
        drawn[i] = d;
        off[i] = (isFinite(v) && !isFinite(d)) ? 1 : 0;
    }
    return [drawn, off];
}
// The weighted mean, np.average(v, weights=w).
function dash_wmean(v, w) {
    let s = 0, sw = 0;
    for (let i = 0; i < v.length; i++) { s += w[i] * v[i]; sw += w[i]; }
    return s / sw;
}
// One-sided Jacobi SVD (Hestenes) of an n x k matrix given as rows, for
// the few columns of a fitted line's design: {U: k columns of n values
// (unit length where the singular value is not 0), S: the k singular
// values, largest first, V: k columns of k}.  Each singular value is found
// to its own relative precision, which the rank cut below needs.
function dash_svd(A) {
    const n = A.length, k = n ? A[0].length : 0;
    const U = [];
    for (let j = 0; j < k; j++) {
        const c = new Float64Array(n);
        for (let i = 0; i < n; i++) c[i] = A[i][j];
        U.push(c);
    }
    return dash_svd_cols(U, n);
}
// The kernels of the page's least squares (dash_svd_rot, dash_wls_cols,
// dash_lfit_line): each one loop over the rows, small, so that the engine
// compiles it once and every fit after reuses it (one function holding
// every loop was compiled again at each loop, measured 01dec2026: 45 ms
// for lfit's first fit on 100,000 rows, 4 ms once compiled).  Each takes
// its sums from 0 in row order, as the loops they came from did.
//
// A Jacobi pair's three sums into out: [sum up^2, sum uq^2, sum up uq].
function dash_svd_sums(up, uq, n, out) {
    let a = 0, b = 0, c = 0;
    for (let i = 0; i < n; i++) {
        const e = up[i], f = uq[i];
        a += e * e; b += f * f; c += e * f;
    }
    out[0] = a; out[1] = b; out[2] = c;
}
// A Jacobi rotation of the rows of the columns up and uq by (cs, sn).
function dash_svd_turn(up, uq, cs, sn, n) {
    for (let i = 0; i < n; i++) {
        const x = up[i], y = uq[i];
        up[i] = cs * x - sn * y; uq[i] = sn * x + cs * y;
    }
}
// dash_svd_turn with the next pair's (wp, wq) three sums into out, each
// row's terms taken after that row is rotated: the sums dash_svd_sums
// gives on the rotated columns.
function dash_svd_turn_sums(up, uq, cs, sn, n, wp, wq, out) {
    let a = 0, b = 0, c = 0;
    for (let i = 0; i < n; i++) {
        const x = up[i], y = uq[i];
        up[i] = cs * x - sn * y; uq[i] = sn * x + cs * y;
        const e = wp[i], f = wq[i];
        a += e * e; b += f * f; c += e * f;
    }
    out[0] = a; out[1] = b; out[2] = c;
}
// dash_svd_cols's rotations (one-sided Jacobi, Hestenes): the k columns of
// n values U (typed arrays) rotated in place, a pair at a time, until a
// sweep finds every pair orthogonal to eps of its norms (at most 100
// sweeps), V the same rotations of the identity.  A pair's three sums are
// taken in one pass, and after a rotation in the pass that rotates (the
// same sums of the same values, in the same order); the sweep that rotates
// nothing has summed each column's squares, so its norms are not summed
// again.  {S: the singular values (the columns' norms), largest first, V:
// V's columns in that order, ord: U's columns in that order}; U's columns
// are left unscaled (dash_svd_cols scales them to unit length,
// dash_wls_cols reads them as they are).  Page-only: the build reaches it
// through dash_wls and dash_lfit_line (_dash_wls, _dash_lfit_line).
function dash_svd_rot(U, n) {
    const k = U.length;
    const V = [];
    for (let j = 0; j < k; j++) {
        const v = new Float64Array(k);
        v[j] = 1;
        V.push(v);
    }
    const eps = 2.220446049250313e-16;
    // each column's sum of squares as the last pair that read it summed it
    const sq = new Float64Array(k), abc = new Float64Array(3);
    let ready = false, quiet = false;
    for (let sweep = 0; sweep < 100; sweep++) {
        let rotated = false;
        for (let p = 0; p < k - 1; p++) {
            for (let q = p + 1; q < k; q++) {
                const up = U[p], uq = U[q];
                if (!ready) dash_svd_sums(up, uq, n, abc);
                ready = false;
                const a = abc[0], b = abc[1], c = abc[2];
                sq[p] = a; sq[q] = b;
                if (!(a > 0) || !(b > 0) || Math.abs(c) <= eps * Math.sqrt(a * b)) continue;
                rotated = true;
                const zeta = (b - a) / (2 * c);
                const t = (zeta >= 0 ? 1 : -1) / (Math.abs(zeta) + Math.hypot(1, zeta));
                const cs = 1 / Math.sqrt(1 + t * t), sn = cs * t;
                // the pair after this one: (p, q + 1), (p + 1, p + 2), or
                // the next sweep's (0, 1) -- none after the last sweep
                let np = p, nq = q + 1;
                if (nq >= k) { np = p + 1; nq = p + 2; }
                if (nq >= k) { np = sweep < 99 ? 0 : -1; nq = 1; }
                if (np < 0) dash_svd_turn(up, uq, cs, sn, n);
                else {
                    dash_svd_turn_sums(up, uq, cs, sn, n, U[np], U[nq], abc);
                    ready = true;
                }
                const vp = V[p], vq = V[q];
                for (let i = 0; i < k; i++) {
                    const x = vp[i], y = vq[i];
                    vp[i] = cs * x - sn * y; vq[i] = sn * x + cs * y;
                }
            }
        }
        if (!rotated) { quiet = true; break; }
    }
    // the norms: the quiet sweep's sums (every column of length n), else
    // each column's squares summed over its own length
    let summed = quiet && k > 1;
    for (let j = 0; summed && j < k; j++) if (U[j].length !== n) summed = false;
    const S = new Array(k);
    for (let j = 0; j < k; j++) {
        const col = U[j];
        S[j] = Math.sqrt(summed ? sq[j] : dash_ls_dot(col, col, col.length));
    }
    const ord = S.map((_, j) => j).sort((x, y) => S[y] - S[x] || x - y);
    return {S: ord.map((j) => S[j]), V: ord.map((j) => V[j]), ord: ord};
}
// dash_svd of the matrix whose k columns of n values are U (typed arrays,
// rotated in place, dash_svd_rot): {U: the columns largest first, each
// scaled to unit length where its singular value is not 0, S, V}.
function dash_svd_cols(U, n) {
    const r = dash_svd_rot(U, n);
    const S = r.S, ord = r.ord, out = [];
    for (let m = 0; m < ord.length; m++) {
        const col = U[ord[m]], d = S[m];
        if (d > 0) {
            const o = new col.constructor(col.length);
            for (let i = 0; i < col.length; i++) o[i] = col[i] / d;
            out.push(o);
        } else out.push(col);
    }
    return {U: out, S: S, V: r.V};
}
// regress y X [w], as Stata reports it (D-10.c; _dash_wls's rules): X is
// an array of rows [1, x1, ...] with its constant column, the weights
// normalised as regress uses them.  A column whose residual on the earlier
// kept ones is below 1e-12 of its own norm is omitted, its coefficient 0
// (twice-orthogonalised Gram-Schmidt, in column order).  The rank is the
// raw design's, cut as lstsq cuts it (a singular value above eps *
// max(n, k) of the largest): where regress drops a nearly collinear term
// (hourly %tc data, df N - 2; BUGS.md "The page's least squares kept every
// column of a nearly collinear design").  At full rank the arithmetic runs
// on a centred and scaled copy of the column space (Z = X T), as a
// date-time x needs; the fit and its covariance are held in SVD form.
// Returns {beta (length k), keep, T (null below full rank), basis (V
// S^-1, kept columns x rank), meat (pweights: the HC1 sandwich's middle on
// the SVD's U, else null), resid, rss, N, df, s2, rank}, or null when no
// column is usable.  The rows' columns are made once and fitted by
// dash_wls_cols; X may be {cols, n}, its n rows' columns (TR-B5).
function dash_wls(X, y, w, wtype) {
    if (X && !Array.isArray(X) && Array.isArray(X.cols)) {
        const m = X.n;
        if (!m) return null;
        return dash_wls_cols(X.cols.map(c => Float64Array.from(c)), m, y,
                             dash_weight_norm(w, wtype, m), wtype, true);
    }
    const n = X.length;
    if (!n) return null;
    const k = X[0].length;
    const C = [];
    for (let j = 0; j < k; j++) C.push(new Float64Array(n));
    for (let i = 0; i < n; i++) {
        const r = X[i];
        for (let j = 0; j < k; j++) C[j][i] = r[j];
    }
    return dash_wls_cols(C, n, y, dash_weight_norm(w, wtype, n), wtype, true);
}
// dash_wls_cols's weights: wv[i] the weight ww[i] as a number and sw[i]
// its square root (ww.map(Math.sqrt)) for i < n; returns their sum, added
// in ww's order over all of ww (W).
function dash_ls_weights(ww, n, wv, sw) {
    let W = 0;
    for (let i = 0; i < n; i++) {
        const v = ww[i];
        wv[i] = v; sw[i] = Math.sqrt(v);
        W += v;
    }
    if (ww.length !== n) {
        W = 0;
        for (const v of ww) W += v;
    }
    return W;
}
// A design column's weighted copy: v[i] and sc[i] = c[i] * sw[i]; returns
// the sum of their squares.
function dash_ls_scale(c, sw, n, v, sc) {
    let s = 0;
    for (let i = 0; i < n; i++) {
        const t = c[i] * sw[i];
        v[i] = t; sc[i] = t;
        s += t * t;
    }
    return s;
}
// The sum of q[i] * v[i] over the first n rows.
function dash_ls_dot(q, v, n) {
    let d = 0;
    for (let i = 0; i < n; i++) d += q[i] * v[i];
    return d;
}
// A Gram-Schmidt step, v[i] -= d * q[i], with the next step's dot product
// sum q2[i] * v[i] (each row's after its step) returned.
function dash_ls_sub_dot(v, d, q, q2, n) {
    let s = 0;
    for (let i = 0; i < n; i++) {
        v[i] -= d * q[i];
        s += q2[i] * v[i];
    }
    return s;
}
// The last Gram-Schmidt step, v[i] -= d * q[i], with v's sum of squares
// after it returned.
function dash_ls_sub_sq(v, d, q, n) {
    let s = 0;
    for (let i = 0; i < n; i++) {
        v[i] -= d * q[i];
        s += v[i] * v[i];
    }
    return s;
}
// v[i] = v[i] / d: a kept column's unit vector.
function dash_ls_unit(v, d, n) {
    for (let i = 0; i < n; i++) v[i] = v[i] / d;
}
// The greatest less the least of the first n values (by < and >, so a
// NaN is passed over): 0 for a constant column.
function dash_ls_spread(x, n) {
    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < n; i++) {
        const v = x[i];
        if (v < lo) lo = v;
        if (v > hi) hi = v;
    }
    return hi - lo;
}
// The weighted sum of a column, sum wv[i] * x[i].
function dash_ls_wsum(wv, x, n) {
    let s = 0;
    for (let i = 0; i < n; i++) s += wv[i] * x[i];
    return s;
}
// The weighted sum of squares about mu, sum wv[i] * (x[i] - mu)^2.
function dash_ls_wss(wv, x, mu, n) {
    let s = 0;
    for (let i = 0; i < n; i++) {
        const e = x[i] - mu;
        s += wv[i] * e * e;
    }
    return s;
}
// Z = Xk T at full rank, row by row (row i's z[c] the sum over m of
// x_im T[m][c], added from 0 in m's order; tf holds T[m][c] at m * kk + c):
// into Z's columns (where Z is not null) and into B's, z * sw[i].
function dash_ls_design(Xk, tf, kk, sw, n, Z, B) {
    const xr = new Float64Array(kk);
    for (let i = 0; i < n; i++) {
        for (let m = 0; m < kk; m++) xr[m] = Xk[m][i];
        const s = sw[i];
        for (let c = 0; c < kk; c++) {
            let z = 0;
            for (let m = 0; m < kk; m++) z += xr[m] * tf[m * kk + c];
            if (Z !== null) Z[c][i] = z;
            B[c][i] = z * s;
        }
    }
}
// dz[a] = sum U[a][i] * y[i] * sw[i] for a < rk, U[a] the unit column
// uc[a] / S[a] (uc[a] itself where S[a] is 0), as dash_svd_cols writes it.
function dash_ls_uty(uc, S, rk, y, sw, n, dz) {
    for (let i = 0; i < n; i++) {
        const yi = y[i], s = sw[i];
        for (let a = 0; a < rk; a++) {
            const sa = S[a], u = sa > 0 ? uc[a][i] / sa : uc[a][i];
            dz[a] += u * yi * s;
        }
    }
}
// The residuals y[i] - sum Z[c][i] bz[c] into resid; returns rss, the
// sum of wv[i] * resid[i]^2.
function dash_ls_resid(Z, bz, kk, y, wv, n, resid) {
    let rss = 0;
    for (let i = 0; i < n; i++) {
        let p = 0;
        for (let c = 0; c < kk; c++) p += Z[c][i] * bz[c];
        const e = y[i] - p;
        resid[i] = e;
        rss += wv[i] * e * e;
    }
    return rss;
}
// The HC1 sandwich's middle (pweights) before its factor: mt[a * rk + b] =
// sum U[a][i] * wv[i] * resid[i]^2 * U[b][i], U as dash_ls_uty reads it.
function dash_ls_meat(uc, S, rk, wv, resid, n, mt) {
    const u = new Float64Array(rk);
    for (let i = 0; i < n; i++) {
        const wi = wv[i], e = resid[i];
        for (let a = 0; a < rk; a++) {
            const sa = S[a];
            u[a] = sa > 0 ? uc[a][i] / sa : uc[a][i];
        }
        for (let a = 0; a < rk; a++) {
            const t = u[a] * wi * e * e;
            for (let b = 0; b < rk; b++) mt[a * rk + b] += t * u[b];
        }
    }
}
// dash_wls on the design's k columns C (typed arrays of n values; Xk[m][i]
// is row i's value of column keep[m]) and the weights ww as regress uses
// them (dash_weight_norm's): the same fit, bit for bit, every sum and
// quotient in the same order, without an array a row, each pass over the
// rows a kernel above.  A column's first pass also keeps it scaled for the
// singular values; a projection is taken off in the pass that takes the
// next one's dot product; the last column's unit vector, unused, is not
// made; below full rank the second SVD is the first (the same matrix);
// U's unit columns are read as dash_svd_cols writes them, not made.  With
// full false the fit is {beta} alone (resid, rss, basis and meat are not
// computed): dash_lfit_line's line.  Page-only: the build reaches it
// through dash_wls and dash_lfit_line (_dash_wls, _dash_lfit_line).
function dash_wls_cols(C, n, y, ww, wtype, full) {
    if (!n) return null;
    const k = C.length;
    const wv = new Float64Array(n), sw = new Float64Array(n);
    const W = dash_ls_weights(ww, n, wv, sw);
    const keep = [], Q = [], A = [];
    for (let j = 0; j < k; j++) {
        const v = new Float64Array(n), sc = new Float64Array(n);
        const nv0 = Math.sqrt(dash_ls_scale(C[j], sw, n, v, sc));
        if (!(nv0 > 0) || !isFinite(nv0)) continue;
        // twice over the kept columns' unit vectors, in order (with none
        // the column is unchanged and its norm is nv0)
        let nv = nv0;
        const m = Q.length;
        if (m) {
            let q = Q[0], d = dash_ls_dot(q, v, n);
            for (let s = 1; s < 2 * m; s++) {
                const q2 = Q[s % m];
                d = dash_ls_sub_dot(v, d, q, q2, n);
                q = q2;
            }
            nv = Math.sqrt(dash_ls_sub_sq(v, d, q, n));
        }
        if (nv > 1e-12 * nv0) {
            keep.push(j);
            A.push(sc);
            if (j < k - 1) {
                dash_ls_unit(v, nv, n);
                Q.push(v);
            }
        }
    }
    if (!keep.length) return null;
    const kk = keep.length;
    const Xk = [];
    for (let m = 0; m < kk; m++) Xk.push(C[keep[m]]);
    // the weighted design's singular values (A: its kept columns scaled)
    const r1 = dash_svd_rot(A, n);
    const raw = r1.S;
    const cut = 2.220446049250313e-16 * Math.max(n, kk) * raw[0];
    let rk = 0;
    for (const v of raw) if (v > cut) rk++;
    let T = null, Z = Xk, B = A, r2 = r1;
    if (rk === kk) {
        T = [];
        for (let i = 0; i < kk; i++) { T.push(new Array(kk).fill(0)); T[i][i] = 1; }
        const consts = [];
        for (let j = 0; j < kk; j++) if (dash_ls_spread(Xk[j], n) === 0) consts.push(j);
        for (let j = 0; j < kk; j++) {
            if (consts.indexOf(j) >= 0) continue;
            let mu = 0;
            if (consts.length) mu = dash_ls_wsum(wv, Xk[j], n) / W;
            const sd = Math.sqrt(dash_ls_wss(wv, Xk[j], mu, n) / W) || 1;
            if (consts.length) T[consts[0]][j] = -mu / sd;
            T[j][j] = 1 / sd;
        }
        // Z = Xk T (kept for resid) and B, its rows scaled by sw, for the SVD
        const tf = new Float64Array(kk * kk);
        for (let m = 0; m < kk; m++) for (let c = 0; c < kk; c++) tf[m * kk + c] = T[m][c];
        Z = full ? [] : null; B = [];
        for (let c = 0; c < kk; c++) {
            if (full) Z.push(new Float64Array(n));
            B.push(new Float64Array(n));
        }
        dash_ls_design(Xk, tf, kk, sw, n, Z, B);
        r2 = dash_svd_rot(B, n);
    }
    // U's column a, unit length where S[a] > 0: B[ord[a]] / S[a]
    const S = r2.S, V = r2.V, uc = [];
    for (let a = 0; a < rk; a++) uc.push(B[r2.ord[a]]);
    const dz = new Float64Array(rk);
    dash_ls_uty(uc, S, rk, y, sw, n, dz);
    const bz = new Array(kk).fill(0);
    for (let a = 0; a < rk; a++) {
        const f = dz[a] / S[a];
        for (let c = 0; c < kk; c++) bz[c] += V[a][c] * f;
    }
    const beta = new Array(k).fill(0);
    for (let m = 0; m < kk; m++) {
        let v = 0;
        if (T === null) v = bz[m];
        else for (let c = 0; c < kk; c++) v += T[m][c] * bz[c];
        beta[keep[m]] = v;
    }
    if (!full) return {beta: beta};
    const resid = new Array(n);
    const rss = dash_ls_resid(Z, bz, kk, y, wv, n, resid);
    const df = W - rk;
    const s2 = df > 0 ? rss / df : NaN;
    const basis = [];
    for (let c = 0; c < kk; c++) {
        const row = new Array(rk);
        for (let a = 0; a < rk; a++) row[a] = V[a][c] / S[a];
        basis.push(row);
    }
    let meat = null;
    if (wtype === "pw") {
        const fac = n / Math.max(n - rk, 1);
        const mt = new Float64Array(rk * rk);
        dash_ls_meat(uc, S, rk, wv, resid, n, mt);
        meat = [];
        for (let a = 0; a < rk; a++) {
            const row = new Array(rk).fill(0);
            for (let b = 0; b < rk; b++) row[b] = mt[a * rk + b] * fac;
            meat.push(row);
        }
    }
    return {beta: beta, keep: keep, T: T, basis: basis, meat: meat,
            resid: resid, rss: rss, N: W, df: df, s2: s2, rank: rk};
}
// lfit's line at the grid xg from the kept rows x, y and weights w (or
// null; wtype as regress reads it): an x with no spread is the (weighted)
// mean of y at every point -- regress omits x and twoway draws the
// constant (measured 24sep2026) --; else least squares on [1, x - mean]
// (dash_wls), the mean weighted as regress normalises the weights.  null
// when no column is usable.  The lfit branch's line; GlyphMapper.map_lfit
// draws first with it (_dash_lfit_line).  The design's two columns go to
// dash_wls_cols as columns, with the weights normalised once, and only
// beta is asked of it.
function dash_lfit_line(x, y, w, wtype, xg) {
    const n = x.length;
    if (dash_ls_spread(x, n) === 0) {
        const m = dash_wmean(y, w || new Array(n).fill(1));
        return xg.map(() => m);
    }
    const ww = dash_weight_norm(w, wtype, n);
    const mu = dash_wmean(x, ww);
    const xc = new Float64Array(n);
    dash_ls_centre(x, mu, n, xc);
    const fit = dash_wls_cols([new Float64Array(n).fill(1), xc], n, y, ww,
                              wtype, false);
    if (fit === null) return null;
    return xg.map(v => fit.beta[0] + fit.beta[1] * (v - mu));
}
// dash_lfit_line's centred column, xc[i] = x[i] - mu.
function dash_ls_centre(x, mu, n, xc) {
    for (let i = 0; i < n; i++) xc[i] = x[i] - mu;
}
// _dash_fitci_se at the grid design Xg (rows [1, xg, ...]): stdp =
// sqrt(z0' V z0) with V in the fit's SVD form (z0 the kept columns, through
// T at full rank; a = z0' basis; V z0 z0 = s2 a'a, or a' meat a for
// pweights); stdf = sqrt(stdp^2 + s2); stdr = sqrt(s2 - stdp^2), NaN below
// 0; "none" is NaN everywhere.
function dash_fitci_se(Xg, fit, std) {
    const kk = fit.keep.length, rk = fit.rank;
    return Xg.map(r => {
        const zk = fit.keep.map(j => r[j]);
        let z = zk;
        if (fit.T !== null && fit.T !== undefined) {
            z = new Array(kk).fill(0);
            for (let c = 0; c < kk; c++) for (let m = 0; m < kk; m++) z[c] += zk[m] * fit.T[m][c];
        }
        const a = new Array(rk).fill(0);
        for (let c = 0; c < kk; c++) for (let b = 0; b < rk; b++) a[b] += z[c] * fit.basis[c][b];
        let v = 0;
        if (fit.meat === null || fit.meat === undefined) {
            for (let b = 0; b < rk; b++) v += a[b] * a[b];
            v *= fit.s2;
        } else {
            for (let b = 0; b < rk; b++) for (let c = 0; c < rk; c++) v += a[b] * fit.meat[b][c] * a[c];
        }
        const stdp2 = Math.max(v, 0);
        if (std === "none") return NaN;
        if (std === "stdf") return Math.sqrt(stdp2 + fit.s2);
        if (std === "stdr") { const d = fit.s2 - stdp2; return d >= 0 ? Math.sqrt(Math.max(d, 0)) : NaN; }
        return Math.sqrt(stdp2);
    });
}
// Student's t quantile, the one the build reads through dash_ci_t
// (_dash_ci_t): the regularised incomplete beta (_betainc; Lentz's
// continued fraction, _betacf) through lgamma (Lanczos, g = 7, nine
// terms), inverted by bisection.  NaN for p outside (0, 1) or df <= 0.
const _DASH_R_LANCZOS = [0.9999999999998099, 676.5203681218851, -1259.1392167224028, 771.3234287776531, -176.6150291621406, 12.507343278686905, -0.13857109526572012, 9.984369578019572e-06, 1.5056327351493116e-07];
function dash_r_lgamma(x) {
let xx, a, t, i;
if (x < 0.5) {
return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - dash_r_lgamma(1 - x);
}
xx = x - 1;
a = _DASH_R_LANCZOS[0];
t = xx + 7.5;
for (i = 1; i < 9; i += 1) {
a += _DASH_R_LANCZOS[i] / (xx + i);
}
return 0.5 * Math.log(2 * Math.PI) + (xx + 0.5) * Math.log(t) - t + Math.log(a);
}
function dash_r_betacf(a, b, x) {
let qab, qap, qam, c, d, h, m, m2, aa, delta;
qab = a + b;
qap = a + 1;
qam = a - 1;
c = 1;
d = 1 - qab * x / qap;
if (Math.abs(d) < 1e-300) {
d = 1e-300;
}
d = 1 / d;
h = d;
for (m = 1; m < 301; m += 1) {
m2 = 2 * m;
aa = m * (b - m) * x / ((qam + m2) * (a + m2));
d = 1 + aa * d;
if (Math.abs(d) < 1e-300) {
d = 1e-300;
}
c = 1 + aa / c;
if (Math.abs(c) < 1e-300) {
c = 1e-300;
}
d = 1 / d;
h *= d * c;
aa = (-(a + m)) * (qab + m) * x / ((a + m2) * (qap + m2));
d = 1 + aa * d;
if (Math.abs(d) < 1e-300) {
d = 1e-300;
}
c = 1 + aa / c;
if (Math.abs(c) < 1e-300) {
c = 1e-300;
}
d = 1 / d;
delta = d * c;
h *= delta;
if (Math.abs(delta - 1) < 3e-16) {
break;
}
}
return h;
}
function dash_r_betainc(a, b, x) {
let lb;
if (x <= 0) {
return 0;
}
if (x >= 1) {
return 1;
}
lb = dash_r_lgamma(a + b) - dash_r_lgamma(a) - dash_r_lgamma(b);
if (x < (a + 1) / (a + b + 2)) {
return Math.exp(lb + a * Math.log(x) + b * Math.log1p((-x))) * dash_r_betacf(a, b, x) / a;
}
return 1 - Math.exp(lb + b * Math.log1p((-x)) + a * Math.log(x)) * dash_r_betacf(b, a, 1 - x) / b;
}
function dash_r_t_cdf(t, df) {
let xx, p;
xx = df / (df + t * t);
p = 0.5 * dash_r_betainc(0.5 * df, 0.5, xx);
if (t > 0) {
return 1 - p;
}
return p;
}
function dash_r_t_ppf(p, df) {
let lo, hi, i, mid;
if (Math.abs(p - 0.5) < 1e-15) {
return 0;
}
lo = -1;
hi = 1;
while (dash_r_t_cdf(lo, df) > p) {
lo *= 2;
if (lo < (-1000000000000.0)) {
break;
}
}
while (dash_r_t_cdf(hi, df) < p) {
hi *= 2;
if (hi > 1000000000000.0) {
break;
}
}
for (i = 0; i < 200; i += 1) {
mid = 0.5 * (lo + hi);
if (dash_r_t_cdf(mid, df) < p) {
lo = mid;
} else {
hi = mid;
}
if (hi - lo < 1e-13 * (Math.abs(mid) > 1 ? Math.abs(mid) : 1)) {
break;
}
}
return 0.5 * (lo + hi);
}
function dash_t_ppf(p, df) {
    if (!(p > 0 && p < 1) || !(df > 0)) return NaN;
    return dash_r_t_ppf(p, df);
}
// The t a confidence band at level is drawn with, as twoway lfitci,
// qfitci and fpfitci draw it (any level(), WP-31 C10a; measured,
// test/fixtures/value_bounds_truth.json level.*): invttail(df, (1 -
// level/100)/2), the t quantile at p = 0.5 + level/200; 0 at level(0);
// NaN -- no band, the fit alone -- with df < 1 or p outside (0, 1).
// _dash_ci_t calls it; the fit branches below too.
function dash_ci_t(level, df) {
    const p = 0.5 + level / 200;
    if (!(df >= 1 && p > 0 && p < 1)) return NaN;
    if (p === 0.5) return 0;
    return dash_t_ppf(p, df);
}
// _qfit_design: the quadratic design on x and the grid xg, centred and
// scaled (np.mean, and np.std's population sd); an x with exactly two
// values a and b keeps x^2 when |a + b| > 1 and x otherwise, as regress
// omits the other.  Returns {X, Xg}; with cols, X is {cols, n}: its n
// rows' columns, as dash_wls takes them (TR-B5: the build's design
// crosses to it and back as columns).
function dash_qfit_design(x, xg, cols) {
    const mean = (v) => { let s = 0; for (const e of v) s += e; return s / v.length; };
    const sdev = (v, mu) => { let s = 0; for (const e of v) s += (e - mu) * (e - mu); return Math.sqrt(s / v.length); };
    // x's distinct values, read only as far as a third (TR-B5)
    const vals = [];
    for (let i = 0; i < x.length && vals.length < 3; i++) {
        const v = x[i];
        let seen = false;
        for (const d of vals) if (d === v || (d !== d && v !== v)) seen = true;
        if (!seen) vals.push(v);
    }
    vals.sort((a, b) => a - b);
    if (vals.length === 2 && Math.abs(vals[0] + vals[1]) > 1) {
        const s = Math.max(Math.abs(vals[0]), Math.abs(vals[1])) || 1;
        const q = x.map(v => (v / s) ** 2), qg = xg.map(v => (v / s) ** 2);
        const qmu = mean(q), qsd = sdev(q, qmu) || 1;
        return {X: cols ? {cols: [q.map(() => 1), q.map(v => (v - qmu) / qsd)], n: q.length}
                        : q.map(v => [1, (v - qmu) / qsd]),
                Xg: qg.map(v => [1, (v - qmu) / qsd])};
    }
    const mu = mean(x), sd = sdev(x, mu) || 1;
    const z = x.map(v => (v - mu) / sd), zg = xg.map(v => (v - mu) / sd);
    return {X: cols ? {cols: [z.map(() => 1), z, z.map(v => v * v)], n: z.length}
                    : z.map(v => [1, v, v * v]),
            Xg: zg.map(v => [1, v, v * v])};
}
// A fit's output written to its source: xs and ys (and the extra
// columns in more, a band's) are Stata values, placed on the axes with
// dash_on_axis (ac.xaxiskind, ac.yaxiskind); a point a finite value
// of which has no date on its axis is dropped, as _drop_off_dates drops
// it.  ac.cols names the columns, x then y then the extras; a stair or
// stepped join is rebuilt as the build drew it.  Empty arrays clear the
// layer (D-10.e).
function dash_fit_write(src, ac, xs, ys, more) {
    const names = ac.cols;
    const out = {};
    for (const c of names) dash_own_col(out, c);
    const extra = more || [];
    const n = xs.length;
    const placed = [dash_on_axis(xs, ac.xaxiskind, n),
                    dash_on_axis(ys, ac.yaxiskind, n)]
        .concat(extra.map(col => dash_on_axis(col, ac.yaxiskind, n)));
    for (let i = 0; i < n; i++) {
        if (placed.some(p => p[1][i])) continue;
        for (let j = 0; j < placed.length; j++) out[names[j]].push(placed[j][0][i]);
    }
    src.data = ac.join
        ? dash_join_rebuild(out, {x: names[0], y: names[1],
                                  style: ac.join.style, cmiss: "y"}, null)
        : out;
    src.change.emit();
}
// Stata's lowess ([R] lowess, Methods and formulas) as GlyphMapper.
// _stata_lowess reproduces it (WP-31 F1c): a stable sort by x (ties keep
// the kept rows' order), k = trunc((N bw - .5)/2), the window
// max(0,i-k)..min(N-1,i+k), Delta = 1.0001 max|x_j - x_i| at the window's
// ends, tricube weights (unit under noweight), the weighted line at x_i
// (the weighted mean under mean), NaN where the window's x do not vary.
// A bandwidth outside (0, 1) is .8 (lowess.ado:75-78).  Returns {xs, ys}
// of length N.
//
// Under noweight every weight is 1, so a window's sums -- of x, y, x^2 and
// xy -- slide: the row that enters is added and the one that leaves is
// taken away, so each point costs the same whatever its window's width
// (O(N); the loop over every window is O(N x window): 100,000 rows took
// 21 s, BUGS.md "lowess with noweight ... slower than before option B").
// The sums are held in double-double, two doubles each (Dekker's exact
// sum and product), about 32 digits, so the line's sxx = Sxx - Sx^2/m
// and sxy = Sxy - Sx Sy/m do not lose the digits a double's would.
// Where sxx is under 1e-9 of the largest Sxx the sums have held (a
// window's x nearly all equal beside the data's spread), or a sum is not
// finite, the window is summed directly as before.
function dash_lowess(x, y, bw, mean, noweight) {
    if (!(bw > 0 && bw < 1)) bw = 0.8;
    const n = x.length;
    const order = x.map((v, i) => i).sort((a, b) => (x[a] - x[b]) || (a - b));
    const xs = order.map(i => x[i]), ys = order.map(i => y[i]);
    const k = Math.trunc((n * bw - 0.5) / 2);
    const out = new Array(n);
    const w = new Array(Math.min(n, 2 * k + 1));
    // the sliding sums (noweight): [hi, lo] of Sx, Sy, Sxx, Sxy, the
    // window they hold (wlo..whi), and the largest Sxx they have held
    const acc = new Float64Array(8);
    let wlo = 0, whi = -1, big = 0;
    // acc[j..j+1] += a + b (b the smaller part); exact sums (TwoSum)
    const put = (j, a, b) => {
        const h = acc[j], l = acc[j + 1];
        let s = h + a, v = s - h, e = (h - (s - v)) + (a - v);
        let t = l + b, u = t - l, f = (l - (t - u)) + (b - u);
        e += t;
        let g = s + e;
        e -= g - s;
        e += f;
        s = g + e;
        acc[j] = s; acc[j + 1] = e - (s - g);
    };
    // the row r's x, y, x^2 and xy, added (sg 1) or taken away (sg -1);
    // a product is exact as p + q (Dekker's split)
    const row = (r, sg) => {
        const a = xs[r], b = ys[r];
        const ca = 134217729 * a, ah = ca - (ca - a), al = a - ah;
        const cb = 134217729 * b, bh = cb - (cb - b), bl = b - bh;
        const p = a * a, q = ((ah * ah - p) + 2 * ah * al) + al * al;
        const p2 = a * b, q2 = ((ah * bh - p2) + ah * bl + al * bh) + al * bl;
        put(0, sg * a, 0); put(2, sg * b, 0);
        put(4, sg * p, sg * q); put(6, sg * p2, sg * q2);
        if (acc[4] > big) big = acc[4];
    };
    // the quotient of acc[j] by m in double-double, as [hi, lo]
    const quo = (j, m) => {
        const h = acc[j], l = acc[j + 1];
        const q1 = h / m;
        const cq = 134217729 * q1, qh = cq - (cq - q1), ql = q1 - qh;
        const cm = 134217729 * m, mh = cm - (cm - m), ml = m - mh;
        const p = q1 * m, pe = ((qh * mh - p) + qh * ml + ql * mh) + ql * ml;
        const r = (((h - p) - pe) + l) / m;
        const g = q1 + r;
        return [g, r - (g - q1)];
    };
    // acc[j] - acc[i] * q in double-double, rounded to a double
    const less = (j, i, q) => {
        const ah = acc[i], al = acc[i + 1], qh = q[0], ql = q[1];
        const ca = 134217729 * ah, a1 = ca - (ca - ah), a2 = ah - a1;
        const cq = 134217729 * qh, q1 = cq - (cq - qh), q2 = qh - q1;
        const p = ah * qh;
        let e = ((a1 * q1 - p) + a1 * q2 + a2 * q1) + a2 * q2;
        e += ah * ql + al * qh;
        const ph = p + e, pl = e - (ph - p);
        // acc[j] - (ph + pl)
        const h = acc[j], l = acc[j + 1];
        let s = h - ph, v = s - h, f = (h - (s - v)) + (-ph - v);
        let t = l - pl, u = t - l, g = (l - (t - u)) + (-pl - u);
        f += t;
        const s2 = s + f;
        return s2 + ((f - (s2 - s)) + g);
    };
    for (let i = 0; i < n; i++) {
        const lo = Math.max(0, i - k), hi = Math.min(n - 1, i + k);
        const c = xs[i];
        const delta = 1.0001 * Math.max(c - xs[lo], xs[hi] - c);
        if (noweight) {
            while (whi < hi) row(++whi, 1);
            while (wlo < lo) row(wlo++, -1);
            const m = hi - lo + 1;
            const qy = quo(2, m), ym = qy[0] + qy[1];
            if (Number.isFinite(ym)) {
                if (mean) { out[i] = ym; continue; }
                if (delta === 0) { out[i] = NaN; continue; }
                const qx = quo(0, m), xm = qx[0] + qx[1];
                const sxx = less(4, 0, qx), sxy = less(6, 2, qx);
                if (sxx > 1e-9 * big && Number.isFinite(sxy)) {
                    out[i] = ym + (sxy / sxx) * (c - xm);
                    continue;
                }
            }
        }
        const unit = noweight || delta === 0;
        let sw = 0, sy = 0, sx = 0;
        for (let j = lo; j <= hi; j++) {
            let wj = 1;
            if (!unit) {
                const t = Math.abs(xs[j] - c) / delta;
                const u = 1 - t * t * t;
                wj = u * u * u;
            }
            w[j - lo] = wj; sw += wj; sy += wj * ys[j]; sx += wj * xs[j];
        }
        const ym = sy / sw;
        if (mean) { out[i] = ym; continue; }
        if (delta === 0) { out[i] = NaN; continue; }
        const xm = sx / sw;
        let sxx = 0, sxy = 0;
        for (let j = lo; j <= hi; j++) {
            const dx = xs[j] - xm;
            sxx += w[j - lo] * dx * dx;
            sxy += w[j - lo] * (ys[j] - ym) * dx;
        }
        if (!(sxx > 0)) { out[i] = NaN; continue; }
        out[i] = ym + (sxy / sxx) * (c - xm);
    }
    return {xs: xs, ys: out};
}
// ---- WP-31 F1d (S19): lpoly, Stata's local polynomial smoother, and its
// rule-of-thumb bandwidth.  S22 (lpolyci) builds on dash_lpoly_kw,
// dash_lpoly_local, dash_lpoly_rot and dash_lpoly_fit.  The two tables
// are spliced from _LPOLY_ROT_CONSTANTS and _KERNELS, never transcribed.
const _DASH_LPOLY_ROT_C = JSON.parse('__DASH_LPOLY_ROT_CONSTANTS__');
const _DASH_LPOLY_SUPPORT = JSON.parse('__DASH_LPOLY_SUPPORT__');
// np.linspace(lo, hi, n): i * step + lo, the last point exactly hi.  The
// grid kdensity, lpoly and lpolyci draw on (_dash_linspace).
function dash_linspace(lo, hi, n) {
    const k = Math.max(1, Math.trunc(n));
    if (k === 1) return [lo];
    const step = (hi - lo) / (k - 1);
    const o = new Array(k);
    for (let i = 0; i < k; i++) o[i] = i * step + lo;
    o[k - 1] = hi;
    return o;
}
// mspline's points (twoway_mspline_parse.class:73-77): from each knot of
// kx to the next, the knot and nb points strictly between, a + k (b -
// a)/(nb + 1) as np.linspace(a, b, nb + 2)[:-1] places them; then the
// last knot.  The mspline branch's grid; GlyphMapper.map_mspline draws
// first with it (_dash_mspline_grid).
function dash_mspline_grid(kx, nb) {
    const xg = [];
    for (let i = 0; i < kx.length - 1; i++) {
        // np.linspace(a, b, nb + 2)[:-1]: a + k (b - a) / (nb + 1).
        const a = kx[i], b = kx[i + 1], step = (b - a) / (nb + 1);
        for (let k = 0; k < nb + 1; k++) xg.push(a + k * step);
    }
    xg.push(kx[kx.length - 1]);
    return xg;
}
// GlyphMapper._lpoly_grid_plan's count: N (every row in memory, fixed at
// build) when N < 50; else n() (50 when absent or at most 1) capped at N.
function dash_lpoly_grid_n(nDataset, nUser) {
    // GlyphMapper._lpoly_grid_plan's count: dash_r_lpoly_grid_n.
    return dash_r_lpoly_grid_n(nDataset, nUser === undefined ? null : nUser);
}
// _dash_lpoly_weights: aweights scaled to mean 1, fweights raw; null
// without a weight.
function dash_lpoly_weights(w, wtype) {
    return w ? dash_weight_norm(w, wtype, w.length) : null;
}
// The rows a local fit at x0 can weight, in the data's order, written to
// buf (an Int32Array as long as x) and returned as its filled part
// (TR-B5): every row whose x - x0 is within the kernel's support times
// |h|, widened by a part in 1e9 so that no row dash_lpoly_kw weights is
// left out; every row for the gaussian, or where h is not a number.  A
// row left out has the weight 0, which adds nothing to a count or to a
// sum of finite terms.  A buf that is no typed array is not written: a
// new one is.
function dash_lpoly_rows(x, x0, h, kernel, buf) {
    const k = (kernel in _DASH_LPOLY_SUPPORT) ? kernel : 'epanechnikov';
    const sup = _DASH_LPOLY_SUPPORT[k], n = x.length;
    if (!ArrayBuffer.isView(buf)) buf = new Int32Array(n);
    let r = sup === null ? Infinity : sup * Math.abs(h);
    r += r * 1e-9;
    let c = 0;
    if (!(r < Infinity)) {
        for (let i = 0; i < n; i++) buf[i] = i;
        c = n;
    } else {
        for (let i = 0; i < n; i++) {
            const d = x[i] - x0;
            if (d >= -r && d <= r) buf[c++] = i;
        }
    }
    return buf.subarray(0, c);
}
// _lpoly_kernel_weights: K((x - x0)/h), zero outside the kernel's strict
// support (|z| < support; the gaussian's is infinite).  Written into out
// where the caller hands one (a typed array it uses again for each grid
// point, TR-B5), else a new array; with rows (dash_lpoly_rows) only those
// rows are written.
function dash_lpoly_kw(x, x0, h, kernel, out, rows) {
    const k = (kernel in _DASH_LPOLY_SUPPORT) ? kernel : 'epanechnikov';
    const kfn = dash_kernel(k), sup = _DASH_LPOLY_SUPPORT[k];
    if (out === undefined) out = new Array(x.length);
    if (rows !== undefined) {
        for (let t = 0; t < rows.length; t++) {
            const i = rows[t], z = (x[i] - x0) / h;
            out[i] = (sup !== null && !(Math.abs(z) < sup)) ? 0 : kfn(z);
        }
        return out;
    }
    for (let i = 0; i < x.length; i++) {
        const z = (x[i] - x0) / h;
        out[i] = (sup !== null && !(Math.abs(z) < sup)) ? 0 : kfn(z);
    }
    return out;
}
// invsym's sweep (lpoly's global fit, dash_lpoly_rot_detail; the build's
// _stata_invsym_keep until ARCH-4 option B's task 5a), in float: the columns in order
// first, then the largest current pivot (ties to the lowest index); a
// pivot not positive, below rel of its column's original diagonal or
// below floor is dropped.  The kept indices, sorted.
function dash_invsym_keep(G, order, rel, floor) {
    const n = G.length;
    const S = G.map(r => r.slice());
    const d0 = S.map((r, i) => r[i]);
    let rem = [];
    for (let i = 0; i < n; i++) rem.push(i);
    const kept = [];
    const sweep = (k) => {
        const piv = S[k][k];
        rem = rem.filter(c => c !== k);
        if (piv > 0 && piv >= rel * d0[k] && piv >= floor) {
            kept.push(k);
            for (const i of rem) {
                if (S[i][k] === 0) continue;
                const q = S[i][k] / piv;
                for (const j of rem) S[i][j] -= q * S[k][j];
            }
        }
    };
    for (const k of (order || [])) if (rem.indexOf(k) >= 0) sweep(k);
    while (rem.length) {
        let best = rem[0];
        for (const c of rem) if (S[c][c] > S[best][best]) best = c;
        sweep(best);
    }
    return kept.sort((a, b) => a - b);
}
// _lpoly_kept_columns (D-19.b): every column when a float sweep, the
// intercept first and then the largest pivot, finds each pivot at least
// 1e-6 of its diagonal and 1e-16; else invsym's sweep, intercept first,
// at its own thresholds (1e-9, 1e-19), in float where Python decides it
// exactly.
function dash_lpoly_kept(G) {
    const n = G.length;
    const A = G.map(r => r.slice());
    const d0 = A.map((r, i) => r[i]);
    let rem = [];
    for (let i = 0; i < n; i++) rem.push(i);
    let k = 0;
    while (rem.length) {
        const piv = A[k][k];
        if (!(piv >= 1e-6 * d0[k] && piv >= 1e-16)) {
            return dash_invsym_keep(G, [0], 1e-9, 1e-19);
        }
        rem = rem.filter(c => c !== k);
        for (const i of rem) {
            const f = A[i][k] / piv;
            for (let j = 0; j < n; j++) A[i][j] -= f * A[k][j];
        }
        if (rem.length) {
            let best = rem[0];
            for (const c of rem) if (A[c][c] > A[best][best]) best = c;
            k = best;
        }
    }
    const all = [];
    for (let i = 0; i < n; i++) all.push(i);
    return all;
}
// _lpoly_local_wls: the local weighted least squares at x0 on the
// columns dash_lpoly_kept keeps of the raw window's Gram, in powers of
// (x - x0)/h, by QR.  {pos, Z, Ainv ((Z'KZ)^-1), beta, K}, or null when no row
// has weight, the intercept is not kept, or anything is singular or not
// finite.  With rows (dash_lpoly_rows: the callers that fit at every grid
// point, TR-B5) kw is read at those rows only and the same numbers are
// held in typed arrays: pos an Int32Array and Z one Float64Array, row r's
// value for kept column a at r * K.length + a.
function dash_lpoly_local(x, y, kw, x0, h, degree, rows) {
    const flat = rows !== undefined;
    let pos = [];
    if (flat) {
        let m = 0;
        for (let t = 0; t < rows.length; t++) if (kw[rows[t]] > @@DASH_LPOLY_EPS@@) m++;
        pos = new Int32Array(m);
        m = 0;
        for (let t = 0; t < rows.length; t++) {
            const i = rows[t];
            if (kw[i] > @@DASH_LPOLY_EPS@@) pos[m++] = i;
        }
    } else {
        for (let i = 0; i < kw.length; i++) if (kw[i] > @@DASH_LPOLY_EPS@@) pos.push(i);
    }
    if (pos.length < 1) return null;
    const p = degree + 1;
    // the Gram matrix, each entry summed in the rows' order (held flat
    // while it is summed)
    const Gf = new Float64Array(p * p);
    const pw = new Float64Array(p);
    for (let r = 0; r < pos.length; r++) {
        const i = pos[r];
        const d = x[i] - x0, kwi = kw[i];
        pw[0] = 1;
        for (let a = 1; a < p; a++) pw[a] = pw[a - 1] * d;
        for (let a = 0; a < p; a++) {
            const t = pw[a] * kwi;
            for (let b = 0; b < p; b++) Gf[a * p + b] += t * pw[b];
        }
    }
    const G = [];
    for (let a = 0; a < p; a++) {
        G.push(new Array(p));
        for (let b = 0; b < p; b++) G[a][b] = Gf[a * p + b];
    }
    for (const r of G) for (const v of r) if (!isFinite(v)) return null;
    const K = dash_lpoly_kept(G);
    if (K.indexOf(0) < 0) return null;
    const q = K.length;
    const Z = flat ? new Float64Array(pos.length * q) : new Array(pos.length);
    const cols = [];
    for (let a = 0; a < q; a++) {
        cols.push(flat ? new Float64Array(pos.length) : new Array(pos.length));
    }
    const rhs = flat ? new Float64Array(pos.length) : new Array(pos.length);
    for (let r = 0; r < pos.length; r++) {
        const i = pos[r], d = (x[i] - x0) / h, sk = Math.sqrt(kw[i]);
        pw[0] = 1;
        for (let a = 1; a < p; a++) pw[a] = pw[a - 1] * d;
        if (flat) {
            for (let a = 0; a < q; a++) {
                const z = pw[K[a]];
                Z[r * q + a] = z;
                cols[a][r] = sk * z;
            }
        } else {
            const zr = K.map(c => pw[c]);
            Z[r] = zr;
            for (let a = 0; a < q; a++) cols[a][r] = sk * zr[a];
        }
        rhs[r] = sk * y[i];
    }
    // The weighted least squares by QR (sqrt(K w) times the design), and
    // (Z'KZ)^-1 = R^-1 R^-T from its triangular factor.
    const ls = dash_lstsq(cols, rhs, flat);
    if (ls === null) return null;
    const beta = ls.b, R = ls.R;
    const Ri = [];
    for (let a = 0; a < q; a++) Ri.push(new Array(q).fill(0));
    for (let c = 0; c < q; c++) {
        Ri[c][c] = 1 / R[c][c];
        for (let a = c - 1; a >= 0; a--) {
            let acc = 0;
            for (let k = a + 1; k <= c; k++) acc += R[a][k] * Ri[k][c];
            Ri[a][c] = -acc / R[a][a];
        }
    }
    const Ainv = [];
    for (let a = 0; a < q; a++) {
        Ainv.push(new Array(q).fill(0));
        for (let b = 0; b < q; b++) {
            let acc = 0;
            for (let k = Math.max(a, b); k < q; k++) acc += Ri[a][k] * Ri[b][k];
            Ainv[a][b] = acc;
        }
    }
    for (const r of Ainv) for (const v of r) if (!isFinite(v)) return null;
    return {pos: pos, Z: Z, Ainv: Ainv, beta: beta, K: K};
}
// _compute_lpoly_fit at the grid points xg: NaN where fewer than two rows
// have a positive weight (kernel times w); degree 0 the weighted mean;
// else the local fit's intercept.
function dash_lpoly_fit(x, y, h, degree, kernel, w, xg) {
    const n = x.length;
    const kw = new Float64Array(n), buf = new Int32Array(n);
    // a row of weight 0 adds nothing to the sums below only where every y
    // and weight is finite: else every row is read (h not a number)
    let fin = true;
    for (let i = 0; i < n && fin; i++) {
        if (!isFinite(y[i]) || (w && !isFinite(w[i]))) fin = false;
    }
    return xg.map(x0 => {
        const rows = dash_lpoly_rows(x, x0, fin ? h : NaN, kernel, buf);
        dash_lpoly_kw(x, x0, h, kernel, kw, rows);
        if (w) for (let t = 0; t < rows.length; t++) kw[rows[t]] *= w[rows[t]];
        let cnt = 0, sw = 0, sy = 0;
        for (let t = 0; t < rows.length; t++) {
            const i = rows[t];
            if (kw[i] > @@DASH_LPOLY_EPS@@) cnt++;
            sw += kw[i];
            sy += kw[i] * y[i];
        }
        if (cnt < 2) return NaN;
        if (degree === 0) return sy / sw;
        const m = dash_lpoly_local(x, y, kw, x0, h, degree, rows);
        return m === null ? NaN : m.beta[0];
    });
}
// numpy.polynomial.polynomial's polyder, polyint, polymul and polyval on
// coefficients in increasing order.
function dash_polyder(a, m) {
    let c = a.slice();
    for (let k = 0; k < m; k++) {
        const d = [];
        for (let i = 1; i < c.length; i++) d.push(i * c[i]);
        c = d.length ? d : [0];
    }
    return c;
}
function dash_polyint(a) {
    const o = [0];
    for (let i = 0; i < a.length; i++) o.push(a[i] / (i + 1));
    return o;
}
function dash_polymul(a, b) {
    const o = new Array(a.length + b.length - 1).fill(0);
    for (let i = 0; i < a.length; i++) {
        for (let j = 0; j < b.length; j++) o[i + j] += a[i] * b[j];
    }
    return o;
}
function dash_polyval(a, z) {
    let s = 0;
    for (let i = a.length - 1; i >= 0; i--) s = s * z + a[i];
    return s;
}
// Least squares by Householder QR: {b, R}, b the coefficients minimising
// |y - sum_t b_t cols[t]| (cols the design's columns, each of length n)
// and R the triangular factor (X'X = R'R); null when a column is a
// combination of the earlier ones (a zero diagonal of R) or anything is
// not finite.
function dash_lstsq(cols, y, own) {
    const q = cols.length, n = y.length;
    // own: the caller's columns are its scratch, worked on in place
    const A = own ? cols : cols.map(c => c.slice()), r = own ? y : y.slice();
    const R = [];
    for (let t = 0; t < q; t++) R.push(new Array(q).fill(0));
    for (let t = 0; t < q; t++) {
        const v = A[t];
        let nrm = 0;
        for (let i = t; i < n; i++) nrm += v[i] * v[i];
        nrm = Math.sqrt(nrm);
        if (!(nrm > 0) || !isFinite(nrm)) return null;
        const alpha = v[t] > 0 ? -nrm : nrm;
        v[t] -= alpha;
        let vv = 0;
        for (let i = t; i < n; i++) vv += v[i] * v[i];
        const apply = (u) => {
            let dot = 0;
            for (let i = t; i < n; i++) dot += v[i] * u[i];
            const f = 2 * dot / vv;
            for (let i = t; i < n; i++) u[i] -= f * v[i];
        };
        if (vv > 0) {
            for (let k = t + 1; k < q; k++) apply(A[k]);
            apply(r);
        }
        R[t][t] = alpha;
        for (let k = t + 1; k < q; k++) R[t][k] = A[k][t];
    }
    const b = new Array(q).fill(0);
    for (let t = q - 1; t >= 0; t--) {
        let acc = r[t];
        for (let k = t + 1; k < q; k++) acc -= R[t][k] * b[k];
        b[t] = acc / R[t][t];
        if (!isFinite(b[t])) return null;
    }
    return {b: b, R: R};
}
// ---- Exact sums of doubles (ARCH-4 option B, task 5a: lpoly's rule of
// thumb, dash_lpoly_rot_detail).  A long accumulator: chunk b counts
// units of 2^(32 b - 1074), each chunk a double holding an integer, and a
// double adds its 53-bit integer significand as at most three 32-bit
// pieces read from its bits, so a chunk stays an exact integer below 2^53
// for 2^20 additions between carries (dash_xacc_carry).  The sum is exact
// in any order; dash_xacc_round rounds it once, to nearest, ties to even:
// math.fsum's result wherever math.fsum does not overflow.
const _DASH_XA_N = 70;
// A scratch double and its two 32-bit words (low first), to read a
// double's bits.
function dash_xa_scratch() {
    const f = new Float64Array(1);
    return {f: f, u: new Uint32Array(f.buffer)};
}
// A new accumulator: its chunks, the additions since the last carry, the
// IEEE sum of any infinite or NaN term (0 while there is none), and its
// scratch double.
function dash_xacc() {
    return {b: new Float64Array(_DASH_XA_N), n: 0, sp: 0, x: dash_xa_scratch()};
}
// Add the finite double v to the chunks B[o .. o + _DASH_XA_N - 1] (X a
// scratch double, dash_xa_scratch).
function dash_xacc_put(B, o, v, X) {
    const F = X.f, U = X.u;
    F[0] = v;
    const hi = U[1], lo = U[0];
    const ex = (hi >>> 20) & 2047;
    const mh = ex ? ((hi & 1048575) | 1048576) : (hi & 1048575);
    const p = ex ? ex - 1 : 0, b = o + (p >>> 5), r = p & 31;
    // no branch on the sign or the shift (a mispredicted one cost twice
    // the time at degree 5); a shift by 32 is one by 0 in JavaScript, so
    // the parts it would give are masked out where r is 0
    const sg = 1 - 2 * (hi >>> 31), m = r === 0 ? 0 : 1;
    const c0 = (lo << r) >>> 0;
    const c1 = ((mh << r) | ((lo >>> (32 - r)) * m)) >>> 0;
    const c2 = (mh >>> (32 - r)) * m;
    B[b] += sg * c0; B[b + 1] += sg * c1; B[b + 2] += sg * c2;
}
// Carry each chunk's excess over 2^32 into the next (exact: integers
// below 2^53 divided by a power of two).
function dash_xacc_carry_at(B, o) {
    for (let i = o; i < o + _DASH_XA_N - 1; i++) {
        const c = Math.floor(B[i] / 4294967296);
        if (c !== 0) { B[i] -= c * 4294967296; B[i + 1] += c; }
    }
}
function dash_xacc_carry(A) {
    dash_xacc_carry_at(A.b, 0);
    A.n = 0;
}
// Add the double v exactly.
function dash_xacc_add(A, v) {
    if (!(v - v === 0)) { A.sp += v; return; }
    dash_xacc_put(A.b, 0, v, A.x);
    if (++A.n >= 1048576) dash_xacc_carry(A);
}
// Add a b exactly: Dekker's product p + e = a b (no FMA), exact while |a|
// and |b| are below 2^995 (a larger one is scaled by 2^-64 and the parts
// back by 2^64) and a b is not below 2^-969, where e's last bits fall
// under 2^-1074.
function dash_xacc_prod_at(B, o, a, b, X) {
    let s = 1;
    if (!(Math.abs(a) < 6e299)) { a *= 5.421010862427522e-20; s *= 18446744073709551616; }
    if (!(Math.abs(b) < 6e299)) { b *= 5.421010862427522e-20; s *= 18446744073709551616; }
    const p = a * b;
    const ca = 134217729 * a, ah = ca - (ca - a), al = a - ah;
    const cb = 134217729 * b, bh = cb - (cb - b), bl = b - bh;
    const e = ((ah * bh - p) + ah * bl + al * bh) + al * bl;
    dash_xacc_put(B, o, p * s, X);
    dash_xacc_put(B, o, e * s, X);
}
function dash_xacc_addprod(A, a, b) {
    const p = a * b;
    if (!(p - p === 0)) { A.sp += p; return; }
    dash_xacc_prod_at(A.b, 0, a, b, A.x);
    A.n += 2;
    if (A.n >= 1048576) dash_xacc_carry(A);
}
// The sum in chunks B[o ..] as {m, e}: exactly m 2^e, m a BigInt.
function dash_xacc_exact_at(B, o) {
    let lo = 0, hi = _DASH_XA_N - 1;
    while (lo <= hi && B[o + lo] === 0) lo++;
    while (hi >= lo && B[o + hi] === 0) hi--;
    let m = 0n;
    for (let i = hi; i >= lo; i--) m = (m << 32n) + BigInt(B[o + i]);
    return {m: m, e: 32 * lo - 1074};
}
// The accumulator's sum rounded once, to nearest, ties to even (its
// infinite or NaN terms' IEEE sum where it had any).
function dash_xacc_round(A) {
    if (A.sp !== 0) return A.sp;
    const X = dash_xacc_exact_at(A.b, 0);
    return dash_dyadic_double(X.m, X.e);
}
// math.fsum: the exact sum of the doubles in a, rounded once.
function dash_fsum(a) {
    const A = dash_xacc();
    for (let i = 0; i < a.length; i++) dash_xacc_add(A, a[i]);
    return dash_xacc_round(A);
}
// numpy's sum of a float64 array (np.add.reduce, measured bit for bit):
// 0 plus its pairwise sum -- under 8 values one after another; up to 128
// in 8 running sums, combined ((r0+r1)+(r2+r3))+((r4+r5)+(r6+r7)), then
// the rest one after another; above, the two halves, split at a multiple
// of 8.
function dash_np_pairwise(a, lo, n) {
    if (n < 8) {
        let res = 0;
        for (let i = 0; i < n; i++) res += a[lo + i];
        return res;
    }
    if (n <= 128) {
        let r0 = a[lo], r1 = a[lo + 1], r2 = a[lo + 2], r3 = a[lo + 3];
        let r4 = a[lo + 4], r5 = a[lo + 5], r6 = a[lo + 6], r7 = a[lo + 7];
        const end = n - (n % 8);
        let i = 8;
        for (; i < end; i += 8) {
            r0 += a[lo + i]; r1 += a[lo + i + 1]; r2 += a[lo + i + 2]; r3 += a[lo + i + 3];
            r4 += a[lo + i + 4]; r5 += a[lo + i + 5]; r6 += a[lo + i + 6]; r7 += a[lo + i + 7];
        }
        let res = ((r0 + r1) + (r2 + r3)) + ((r4 + r5) + (r6 + r7));
        for (; i < n; i++) res += a[lo + i];
        return res;
    }
    let n2 = Math.floor(n / 2);
    n2 -= n2 % 8;
    return dash_np_pairwise(a, lo, n2) + dash_np_pairwise(a, lo + n2, n - n2);
}
function dash_np_sum(a) {
    return 0 + dash_np_pairwise(a, 0, a.length);
}
// The finite double v as {m, e}: exactly m 2^e, m a BigInt.
function dash_double_dyadic(v) {
    if (v === 0) return {m: 0n, e: 0};
    const X = dash_xa_scratch();
    X.f[0] = v;
    const hi = X.u[1], lo = X.u[0];
    const ex = (hi >>> 20) & 2047;
    const mh = ex ? ((hi & 1048575) | 1048576) : (hi & 1048575);
    const m = BigInt(mh) * 4294967296n + BigInt(lo);
    return {m: (hi >>> 31) ? -m : m, e: ex ? ex - 1075 : -1074};
}
// x 2^k, by factors that are themselves doubles (exact wherever the
// result is representable).
function dash_ldexp(x, k) {
    while (k > 1000) { x *= 2 ** 1000; k -= 1000; }
    while (k < -1000) { x *= 2 ** -1000; k += 1000; }
    return x * 2 ** k;
}
// m 2^e (m a BigInt) rounded to the nearest double, ties to even;
// +/-Infinity beyond the largest.
function dash_dyadic_double(m, e) {
    if (m === 0n) return 0;
    const neg = m < 0n;
    if (neg) m = -m;
    const top = m.toString(2).length - 1 + e;
    if (top > 1023) return neg ? -Infinity : Infinity;
    const low = Math.max(top - 52, -1074);
    let q;
    if (low <= e) q = m << BigInt(e - low);
    else {
        const sh = BigInt(low - e);
        q = m >> sh;
        const rem = m - (q << sh), half = 1n << (sh - 1n);
        if (rem > half || (rem === half && (q & 1n) === 1n)) q += 1n;
    }
    const v = dash_ldexp(Number(q), low);
    return neg ? -v : v;
}
// (num / den) 2^e (BigInts, den > 0) rounded to the nearest double, ties
// to even: a quotient of at least 55 bits and its remainder as a sticky
// bit (Python's float of a Fraction).
function dash_ratio_double(num, den, e) {
    if (num === 0n) return 0;
    const neg = num < 0n;
    if (neg) num = -num;
    const k = 55 + den.toString(2).length - num.toString(2).length;
    let a = num, b = den;
    if (k > 0) a = a << BigInt(k);
    else if (k < 0) b = b << BigInt(-k);
    const q = a / b, r = a - q * b;
    const v = dash_dyadic_double((q << 1n) | (r === 0n ? 0n : 1n), e - k - 1);
    return neg ? -v : v;
}
// Fraction-free (Bareiss) elimination of the q x (q+1) augmented matrix
// of BigInts M (changed in place), rows swapped to a nonzero pivot: the
// solution x_i = X[i] / det exactly, or null where the q x q part is
// singular.  Any exact elimination gives the one solution, so this is
// Python's Gauss-Jordan on Fractions to the last bit.
function dash_bareiss_solve(M, q) {
    let prev = 1n;
    for (let k = 0; k < q; k++) {
        let p = k;
        while (p < q && M[p][k] === 0n) p++;
        if (p === q) return null;
        if (p !== k) { const t = M[p]; M[p] = M[k]; M[k] = t; }
        const pk = M[k][k];
        for (let i = k + 1; i < q; i++) {
            const f = M[i][k];
            for (let j = k + 1; j <= q; j++) M[i][j] = (M[i][j] * pk - f * M[k][j]) / prev;
            M[i][k] = 0n;
        }
        prev = pk;
    }
    const det = M[q - 1][q - 1];
    const X = new Array(q);
    for (let i = q - 1; i >= 0; i--) {
        let acc = det * M[i][q];
        for (let j = i + 1; j < q; j++) acc -= M[i][j] * X[j];
        X[i] = acc / M[i][i];
    }
    return {X: X, det: det};
}
// lpoly's quadcross overflow (Stata's missing r(bwidth)): over the rows of
// positive weight, sum w|x|^k (k <= 2d), or sum w|x|^k|y| (k <= d; the
// rows with nonzero y, and nonzero x from k = 1), beyond DBL_MAX, in log10
// as _lse took it (log-sum-exp from the largest term).  A bound from the
// largest w, |x| and |y| settles it without a pass per power unless it is
// within 1e-9 of DBL_MAX's log.
function dash_lpoly_rot_overflow(x, y, w, d) {
    const n = x.length, lmax = Math.log10(Number.MAX_VALUE);
    let cnt = 0, mw = 0, mx = 0, my = 0;
    for (let i = 0; i < n; i++) {
        const wi = w ? w[i] : 1;
        if (!(wi > 0)) continue;
        cnt++;
        if (wi > mw) mw = wi;
        const ax = Math.abs(x[i]), ay = Math.abs(y[i]);
        if (ax > mx) mx = ax;
        if (ay > my) my = ay;
    }
    if (cnt === 0) return false;
    const lc = Math.log10(cnt), lw = Math.log10(mw), cut = lmax - 1e-9;
    const lx = mx > 0 ? Math.log10(mx) : -Infinity, ly = my > 0 ? Math.log10(my) : -Infinity;
    let near = lw + lc > cut || lw + ly + lc > cut;
    for (let k = 1; k <= 2 * d && !near; k++) if (lw + k * lx + lc > cut) near = true;
    for (let k = 1; k <= d && !near; k++) if (lw + k * lx + ly + lc > cut) near = true;
    if (!near) return false;
    const LW = [], LX = [], LY = [], NX = [], NY = [];
    for (let i = 0; i < n; i++) {
        const wi = w ? w[i] : 1;
        if (!(wi > 0)) continue;
        const ax = Math.abs(x[i]), ay = Math.abs(y[i]);
        LW.push(Math.log10(wi));
        NX.push(ax > 0); NY.push(ay > 0);
        LX.push(Math.log10(ax > 0 ? ax : 1));
        LY.push(Math.log10(ay > 0 ? ay : 1));
    }
    const lse = (v) => {
        if (!v.length) return -Infinity;
        let top = -Infinity;
        for (const t of v) if (t > top) top = t;
        const e = new Float64Array(v.length);
        for (let i = 0; i < v.length; i++) e[i] = Math.pow(10, v[i] - top);
        return top + Math.log10(dash_np_sum(e));
    };
    if (lse(LW) > lmax) return true;
    for (let k = 1; k <= 2 * d; k++) {
        const t = [];
        for (let i = 0; i < LW.length; i++) if (NX[i]) t.push(LW[i] + k * LX[i]);
        if (lse(t) > lmax) return true;
    }
    for (let k = 0; k <= d; k++) {
        const t = [];
        for (let i = 0; i < LW.length; i++) {
            if (k === 0 ? NY[i] : (NX[i] && NY[i])) t.push(LW[i] + k * LX[i] + LY[i]);
        }
        if (lse(t) > lmax) return true;
    }
    return false;
}
// lpoly's rule of thumb where the global fit is exact (y constant, an
// exact polynomial in x, or no more points than coefficients): Stata's h
// is then the round-off of its own double arithmetic, which this
// emulates (SD-2; D-19.a; the build's rule until ARCH-4 option B's task
// 5a, _lpoly_rot_float): raw powers by products, exactly rounded sums of
// the Gram (dash_fsum), invsym's sweep in float (largest current pivot,
// ties to the lowest index, a column dropped below 1e-9 of its diagonal
// or 1e-19), b = -A g exact and rounded once, X b summed column by
// column, the residual variance, and the integral of the squared
// (pe+1)th derivative over [l, u] in raw x.  NaN where the integral is
// not positive or h is not finite.  Every step's rounding is fixed, so h
// is the same on every machine (the build's BLAS moved it: 137.6 on
// Accelerate, 75.1 on OpenBLAS, 15nov2026).
function dash_lpoly_rot_float(x, y, w, pe, l, u, C) {
    const n = x.length, d = pe + 3, q1 = d + 1;
    const cols = [new Float64Array(n).fill(1)];
    for (let k = 1; k <= d; k++) {
        const c = new Float64Array(n), p = cols[k - 1];
        for (let i = 0; i < n; i++) c[i] = p[i] * x[i];
        cols.push(c);
    }
    const t = new Float64Array(n);
    const A = [], g = new Array(q1);
    for (let i = 0; i < q1; i++) {
        A.push(new Array(q1));
        for (let j = 0; j < q1; j++) {
            for (let r = 0; r < n; r++) t[r] = ((w ? w[r] : 1) * cols[i][r]) * cols[j][r];
            A[i][j] = dash_fsum(t);
        }
        for (let r = 0; r < n; r++) t[r] = ((w ? w[r] : 1) * cols[i][r]) * y[r];
        g[i] = dash_fsum(t);
    }
    const d0 = A.map((row, i) => row[i]);
    let rem = [];
    for (let i = 0; i < q1; i++) rem.push(i);
    while (rem.length) {
        let k = rem[0];
        for (const c of rem) if (A[c][c] > A[k][k]) k = c;
        const piv = A[k][k];
        rem = rem.filter(c => c !== k);
        if (!(piv > 0 && piv >= 1e-9 * d0[k] && piv >= 1e-19)) {
            for (let j = 0; j < q1; j++) { A[k][j] = 0; A[j][k] = 0; }
            continue;
        }
        const col = A.map(row => row[k]), row = A[k].slice();
        for (let i = 0; i < q1; i++) for (let j = 0; j < q1; j++) A[i][j] -= (col[i] * row[j]) / piv;
        for (let j = 0; j < q1; j++) A[k][j] = row[j] / piv;
        for (let i = 0; i < q1; i++) A[i][k] = col[i] / piv;
        A[k][k] = -1 / piv;
    }
    const b = new Array(q1);
    for (let i = 0; i < q1; i++) {
        const S = dash_xacc();
        for (let j = 0; j < q1; j++) dash_xacc_addprod(S, A[i][j], g[j]);
        const v = dash_xacc_round(S);
        b[i] = v === 0 ? 0 : -v;
    }
    const fit = new Float64Array(n);
    for (let k = 0; k < q1; k++) for (let r = 0; r < n; r++) fit[r] = fit[r] + cols[k][r] * b[k];
    for (let r = 0; r < n; r++) t[r] = w ? w[r] : 1;
    const W = dash_fsum(t);
    for (let r = 0; r < n; r++) {
        const e = y[r] - fit[r];
        t[r] = ((w ? w[r] : 1) * e) * e;
    }
    const s2 = dash_fsum(t) / W;
    const Dc = dash_polyder(b, pe + 1), m = Dc.length;
    const sq = [];
    for (let k = 0; k < 2 * m - 1; k++) {
        const terms = [];
        for (let i = Math.max(0, k - m + 1); i <= Math.min(k, m - 1); i++) terms.push(Dc[i] * Dc[k - i]);
        sq.push(dash_fsum(terms));
    }
    const Pi = dash_polyint(sq);
    const I = dash_polyval(Pi, u) - dash_polyval(Pi, l);
    if (!(I > 0)) return NaN;
    const h = C * Math.pow(s2 * (u - l) / (W * I), 1 / (2 * pe + 3));
    return (Number.isFinite(h) && h > 0) ? h : NaN;
}
// The exact sums of lpoly's global fit (dash_lpoly_rot_detail): over the
// rows, with z = (x - c)/s and its powers as numpy forms them (successive
// products, then times w), sum (w z^j) z^k in accumulator j (d+1) + k
// (the upper half, k >= j, without weights) and sum (w z^j) y in
// accumulator (d+1)^2 + j, each a run of _DASH_XA_N chunks of B: Dekker's
// products of the row's split values (dash_xacc_prod_at's, which takes a
// row whose w or y is beyond 2^995), both parts put in exactly.
function dash_lpoly_rot_gram(x, y, w, c, s, d, sym) {
    const n = x.length, q1 = d + 1, XN = _DASH_XA_N, nG = q1 * q1;
    const B = new Float64Array((nG + q1) * XN), XS = dash_xa_scratch();
    const V = new Float64Array(q1), Vh = new Float64Array(q1), Vl = new Float64Array(q1);
    const Aw = new Float64Array(q1), Ah = new Float64Array(q1), Al = new Float64Array(q1);
    for (let i = 0; i < n; i++) {
        const z = (x[i] - c) / s, wi = w[i], yi = y[i];
        V[0] = 1;
        for (let k = 1; k <= d; k++) V[k] = V[k - 1] * z;
        if (!(Math.abs(wi) < 6e299 && Math.abs(yi) < 6e299)) {
            for (let j = 0; j <= d; j++) {
                const a = V[j] * wi;
                for (let k = sym ? j : 0; k <= d; k++) dash_xacc_prod_at(B, (j * q1 + k) * XN, a, V[k], XS);
                dash_xacc_prod_at(B, (nG + j) * XN, a, yi, XS);
            }
        } else {
            for (let k = 0; k <= d; k++) {
                const v = V[k], cv = 134217729 * v, vh = cv - (cv - v);
                Vh[k] = vh; Vl[k] = v - vh;
                const a = v * wi, ca = 134217729 * a, ah = ca - (ca - a);
                Aw[k] = a; Ah[k] = ah; Al[k] = a - ah;
            }
            const cy = 134217729 * yi, yh = cy - (cy - yi), yl = yi - yh;
            for (let j = 0; j <= d; j++) {
                const a = Aw[j], ah = Ah[j], al = Al[j];
                for (let k = sym ? j : 0; k <= d; k++) {
                    const bb = V[k], bh = Vh[k], bl = Vl[k], p = a * bb;
                    const o = (j * q1 + k) * XN;
                    dash_xacc_put(B, o, p, XS);
                    dash_xacc_put(B, o, ((ah * bh - p) + ah * bl + al * bh) + al * bl, XS);
                }
                const p = a * yi, o = (nG + j) * XN;
                dash_xacc_put(B, o, p, XS);
                dash_xacc_put(B, o, ((ah * yh - p) + ah * yl + al * yh) + al * yl, XS);
            }
        }
        if ((i & 262143) === 262143) for (let a = 0; a < nG + q1; a++) dash_xacc_carry_at(B, a * XN);
    }
    for (let a = 0; a < nG + q1; a++) dash_xacc_carry_at(B, a * XN);
    return B;
}
// lpoly's default bandwidth, r(bwidth), as Stata computes it (WP-29 P0.7,
// D-19.a), the build's rule (_lpoly_rot_detail and so
// GlyphMapper._default_lpoly_bwidth call it, ARCH-4 option B task 5a) and
// the page's after a move (dash_lpoly_rot).  {h, route, kept}: h NaN and
// route "missing" exactly where Stata's r(bwidth) is missing or 0 (the
// caller draws y = 0 there, as twoway does); route "exact" or "float";
// kept the raw-power columns invsym keeps.  lpoly.ado:305-311 and its
// compiled Mata (reverse-engineered on the fixture's 785 rows):
// h = C(K, pe) [s2 (u - l) / (W int_l^u m^(pe+1)(x)^2 dx)]^(1/(2pe+3)),
// pe the degree if odd, else the degree + 1; m the weighted fit of degree
// d = pe+3 in raw powers of x on the columns invsym keeps; s2 = sum w r^2
// / W; W = sum w; l, u 5% in from each end of x's range; C from
// _LPOLY_ROT_CONSTANTS.  NaN where quadcross would overflow
// (dash_lpoly_rot_overflow), where x is constant, where the squared
// derivative underflows, or where anything is not finite.
// The fit is made exactly: on z = (x - c)/s (c the midrange, s the
// half-range) and its powers as numpy forms them (successive products,
// times w), the Gram and X'y are summed exactly (dash_xacc), turned to
// raw powers exactly (x^k = sum_j comb(k, j) c^(k-j) s^j z^j), the kept
// columns chosen by invsym's sweep (dash_invsym_keep) on that Gram
// rounded to doubles, and solved exactly (dash_bareiss_solve); the
// coefficients are rounded once.  W, the mean and variance of y and s2
// are numpy's sums (dash_np_sum); the residual's X a, the derivative's
// square and the polynomial steps are numpy's in a fixed order.  (Before
// task 5a the build summed the Gram and X a with the BLAS numpy was built
// on, so its last digits followed the machine.)  An exact global fit
// (s2 <= 1e-24 var_w(y)) takes Stata's round-off, dash_lpoly_rot_float.
function dash_lpoly_rot_detail(x, y, w, degree, kernel) {
    const out = {h: NaN, route: "missing", kept: []};
    const n = x.length;
    degree = Math.trunc(degree);
    const pe = (degree % 2) ? degree : degree + 1;
    if (n < 2 || y.length !== n || (w && w.length !== n) || degree < 0
            || !((kernel + "|" + pe) in _DASH_LPOLY_ROT_C)) return out;
    for (let i = 0; i < n; i++) {
        if (!Number.isFinite(x[i]) || !Number.isFinite(y[i])
                || (w && !Number.isFinite(w[i]))) return out;
    }
    const d = pe + 3, q1 = d + 1;
    let mn = Infinity, mx = -Infinity;
    for (let i = 0; i < n; i++) { const v = x[i]; if (v < mn) mn = v; if (v > mx) mx = v; }
    if (!(mx > mn)) return out;
    const rng = mx - mn, l = mn + 0.05 * rng, u = mx - 0.05 * rng;
    if (dash_lpoly_rot_overflow(x, y, w, d)) return out;
    // typed columns, w of ones where none is given (numpy's np.ones)
    const sym = !w;
    x = Float64Array.from(x);
    y = Float64Array.from(y);
    w = w ? Float64Array.from(w) : new Float64Array(n).fill(1);
    const t = new Float64Array(n);
    const W = dash_np_sum(w);
    for (let i = 0; i < n; i++) t[i] = w[i] * y[i];
    const ybar = dash_np_sum(t) / W;
    let ylo = Infinity, yhi = -Infinity;
    for (let i = 0; i < n; i++) {
        const e = y[i] - ybar;
        t[i] = w[i] * (e * e);
        if (y[i] < ylo) ylo = y[i];
        if (y[i] > yhi) yhi = y[i];
    }
    const vy = dash_np_sum(t) / W;
    const ycon = yhi === ylo;
    if (!Number.isFinite(vy) || (vy < 2.2250738585072014e-308 && !ycon)) return out;
    const c = (mn + mx) / 2, s = (mx - mn) / 2;
    const XN = _DASH_XA_N, nG = q1 * q1;
    const B = dash_lpoly_rot_gram(x, y, w, c, s, d, sym);
    // a product beyond the largest double (Python's Fraction of it raised)
    for (let i = 0; i < B.length; i++) if (!Number.isFinite(B[i])) return out;
    // To integers over one power of two each: Gz, gz and T (T[j][k] =
    // comb(k, j) c^(k-j) s^j, j <= k, so x^k = sum_j T[j][k] z^j).
    const common = (vals) => {
        let e = Infinity;
        for (const v of vals) if (v.m !== 0n && v.e < e) e = v.e;
        if (e === Infinity) e = 0;
        return {m: vals.map(v => v.m === 0n ? 0n : v.m << BigInt(v.e - e)), e: e};
    };
    const gzx = [], Gzx = [];
    for (let j = 0; j < q1; j++) {
        gzx.push(dash_xacc_exact_at(B, (nG + j) * XN));
        for (let k = 0; k < q1; k++) {
            Gzx.push(!sym || k >= j ? dash_xacc_exact_at(B, (j * q1 + k) * XN)
                                 : dash_xacc_exact_at(B, (k * q1 + j) * XN));
        }
    }
    const Gz = common(Gzx), gz = common(gzx);
    const cd = dash_double_dyadic(c), sd = dash_double_dyadic(s);
    const comb = [[1n]];
    for (let k = 1; k <= d; k++) {
        const r = [1n];
        for (let j = 1; j < k; j++) r.push(comb[k - 1][j - 1] + comb[k - 1][j]);
        r.push(1n);
        comb.push(r);
    }
    const Tx = [];
    for (let j = 0; j < q1; j++) {
        for (let k = 0; k < q1; k++) {
            Tx.push(j > k ? {m: 0n, e: 0}
                    : {m: comb[k][j] * cd.m ** BigInt(k - j) * sd.m ** BigInt(j),
                       e: cd.e * (k - j) + sd.e * j});
        }
    }
    const T = common(Tx);
    const Ti = (j, k) => T.m[j * q1 + k];
    // G = T' Gz T and g = T' gz: integers over 2^(2 eT + eG) and 2^(eT + eg)
    const GT = [];
    for (let i = 0; i < q1; i++) {
        const r = new Array(q1);
        for (let k = 0; k < q1; k++) {
            let acc = 0n;
            for (let m = 0; m <= k; m++) acc += Gz.m[i * q1 + m] * Ti(m, k);
            r[k] = acc;
        }
        GT.push(r);
    }
    const G = [], g = new Array(q1);
    for (let i = 0; i < q1; i++) {
        const r = new Array(q1);
        for (let k = 0; k < q1; k++) {
            let acc = 0n;
            for (let m = 0; m <= i; m++) acc += Ti(m, i) * GT[m][k];
            r[k] = acc;
        }
        G.push(r);
        let acc = 0n;
        for (let m = 0; m <= i; m++) acc += Ti(m, i) * gz.m[m];
        g[i] = acc;
    }
    const eG = 2 * T.e + Gz.e, eg = T.e + gz.e;
    const Gf = G.map(r => r.map(v => dash_dyadic_double(v, eG)));
    for (const r of Gf) for (const v of r) if (!Number.isFinite(v)) return out;
    const K = dash_invsym_keep(Gf, [], 1e-9, 1e-19);
    out.kept = K;
    if (!K.length) return out;
    const q = K.length;
    const sol = dash_bareiss_solve(K.map(i => K.map(j => G[i][j]).concat([g[i]])), q);
    if (sol === null) return out;
    let det = sol.det, X = sol.X;
    if (det < 0n) { det = -det; X = X.map(v => -v); }
    // a_j = sum_t T[j][K_t] X_t / det, over 2^(eT + eg - eG)
    const af = new Array(q1);
    for (let j = 0; j < q1; j++) {
        let acc = 0n;
        for (let t2 = 0; t2 < q; t2++) acc += Ti(j, K[t2]) * X[t2];
        af[j] = dash_ratio_double(acc, det, T.e + eg - eG);
        if (!Number.isFinite(af[j])) return out;
    }
    for (let i = 0; i < n; i++) {
        const z = (x[i] - c) / s;
        let zp = 1, dot = af[0];
        for (let k = 1; k <= d; k++) { zp = zp * z; dot += zp * af[k]; }
        const r = y[i] - dot;
        t[i] = (w[i] * r) * r;
    }
    const s2 = dash_np_sum(t) / W;
    const sp = Math.pow(s, pe + 1);
    const D = dash_polyder(af, pe + 1).map(v => v / sp);
    const Pi = dash_polyint(dash_polymul(D, D));
    const zl = (l - c) / s, zu = (u - c) / s;
    const I = s * (dash_polyval(Pi, zu) - dash_polyval(Pi, zl));
    let dmax2 = -Infinity;
    for (const zg of dash_linspace(zl, zu, 201)) {
        const v = dash_polyval(D, zg), v2 = v * v;
        if (v2 !== v2) { dmax2 = NaN; break; }
        if (v2 > dmax2) dmax2 = v2;
    }
    const C = _DASH_LPOLY_ROT_C[kernel + "|" + pe];
    if (ycon || s2 <= 1e-24 * vy) {
        const h = dash_lpoly_rot_float(x, y, w, pe, l, u, C);
        out.route = "float";
        out.h = (Number.isFinite(h) && h > 0) ? h : NaN;
        return out;
    }
    if (!(Number.isFinite(s2) && Number.isFinite(I))
            || !(dmax2 >= 2.2250738585072014e-308) || !(I > 0)) return out;
    const h = C * Math.pow(s2 * (u - l) / (W * I), 1 / (2 * pe + 3));
    if (Number.isFinite(h) && h > 0) { out.h = h; out.route = "exact"; }
    return out;
}
// The page's rule of thumb after a move (WP-31 F1d): dash_lpoly_rot_detail's
// h; out (optional) takes its route and kept columns, and out.exact where
// the global fit is exact (route "float"): there the caller keeps the
// build's smooth and marks the layer (WP-31 C11b).
function dash_lpoly_rot(x, y, w, degree, kernel, out) {
    const r = dash_lpoly_rot_detail(x, y, w, degree, kernel);
    if (out) {
        out.route = r.route;
        out.kept = r.kept;
        if (r.route === "float") out.exact = true;
    }
    return r.h;
}
// ---- WP-31 F1e (S22): lpolyci, the normal quantile and [R] lpoly eq. 4's
// standard error, on S19's local fits.
// The regularised lower incomplete gamma P(a, x): its series for
// x < a + 1, its continued fraction otherwise (EPS 3e-16, 300 terms).
function dash_gammainc_p(a, x) {
    if (!(x > 0)) return 0;
    const gln = dash_r_lgamma(a);
    if (x < a + 1) {
        let ap = a, sum = 1 / a, del = sum;
        for (let n = 0; n < 300; n++) {
            ap += 1; del *= x / ap; sum += del;
            if (Math.abs(del) < Math.abs(sum) * 3e-16) break;
        }
        return sum * Math.exp(-x + a * Math.log(x) - gln);
    }
    let b = x + 1 - a, c = 1 / 1e-300, d = 1 / b, h = d;
    for (let i = 1; i <= 300; i++) {
        const an = -i * (i - a);
        b += 2;
        d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300;
        c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300;
        d = 1 / d;
        const del = d * c;
        h *= del;
        if (Math.abs(del - 1) < 3e-16) break;
    }
    return 1 - Math.exp(-x + a * Math.log(x) - gln) * h;
}
// The standard normal distribution function, 0.5 (1 +/- P(1/2, x^2/2)).
function dash_norm_cdf(x) {
    const p = dash_gammainc_p(0.5, x * x / 2);
    return x >= 0 ? 0.5 * (1 + p) : 0.5 * (1 - p);
}
// Stata's invnormal(p): the quantile, by bisection on dash_norm_cdf to
// 1e-14 relative; NaN outside (0, 1).
function dash_invnormal(p) {
    if (!(p > 0 && p < 1)) return NaN;
    if (p === 0.5) return 0;
    let lo = -1, hi = 1;
    while (dash_norm_cdf(lo) > p) { lo *= 2; if (lo < -64) break; }
    while (dash_norm_cdf(hi) < p) { hi *= 2; if (hi > 64) break; }
    for (let i = 0; i < 300; i++) {
        const mid = 0.5 * (lo + hi);
        if (mid === lo || mid === hi) break;
        if (dash_norm_cdf(mid) < p) lo = mid; else hi = mid;
        if (hi - lo < 1e-15 * Math.max(1, Math.abs(mid))) break;
    }
    return 0.5 * (lo + hi);
}
// _lpoly_se: se^2 = [A^-1 B A^-1]_00 sigma^2(x0), A = Z'K_h w Z,
// B = Z' diag(K_h^2 w) Z on the local fit's kept columns, sigma^2 from the
// degree p+2 pilot at hp -- sum K_hp w r^2 / (sum K_hp w - tr[(Z'K_hp w
// Z)^-1 Z' diag(K_hp^2 w) Z]) -- or varv.  NaN where h or hp is not a
// positive number, the scaled distance squares past DBL_MAX, fewer than
// two rows have a positive main or pilot weight, or a local fit fails; 0
// where the pilot has no residual degrees of freedom (den <= 1e-10 of its
// weight sum: the band pinches, D4).
function dash_lpoly_se(x, y, xg, h, hp, degree, kernel, w, varv) {
    const n = x.length;
    const ow = w ? w : new Float64Array(n).fill(1);
    const zlim = Math.sqrt(Number.MAX_VALUE);
    const ok = (h > 0 && hp > 0 && isFinite(h) && isFinite(hp));
    // the four weight columns, written at each grid point's own rows
    // (dash_lpoly_rows, TR-B5)
    const kh = new Float64Array(n), kw = new Float64Array(n);
    const kph = new Float64Array(n), kpw = new Float64Array(n);
    const bh = new Int32Array(n), bp = new Int32Array(n);
    // the farthest x from a grid point is the least or the greatest
    let xmin = Infinity, xmax = -Infinity;
    for (let i = 0; i < n; i++) {
        if (x[i] < xmin) xmin = x[i];
        if (x[i] > xmax) xmax = x[i];
    }
    return xg.map(x0 => {
        if (!ok) return NaN;
        const dmax = xmin <= xmax ? Math.max(Math.abs(xmin - x0), Math.abs(xmax - x0)) : 0;
        if (!(dmax / h <= zlim && dmax / hp <= zlim)) return NaN;
        const rh = dash_lpoly_rows(x, x0, h, kernel, bh);
        dash_lpoly_kw(x, x0, h, kernel, kh, rh);
        let c1 = 0;
        for (let t = 0; t < rh.length; t++) {
            const i = rh[t];
            kw[i] = kh[i] * ow[i];
            if (kw[i] > 0) c1++;
        }
        if (c1 < 2) return NaN;
        const rp = dash_lpoly_rows(x, x0, hp, kernel, bp);
        dash_lpoly_kw(x, x0, hp, kernel, kph, rp);
        let c2 = 0;
        for (let t = 0; t < rp.length; t++) {
            const i = rp[t];
            kpw[i] = kph[i] * ow[i];
            if (kpw[i] > 0) c2++;
        }
        if (c2 < 2) return NaN;
        const m = dash_lpoly_local(x, y, kw, x0, h, degree, rh);
        if (m === null) return NaN;
        const q = m.K.length;
        // V00 = e0' Ainv B Ainv e0 = sum_ab Ainv[0][a] B[a][b] Ainv[b][0].
        const B = new Float64Array(q * q), mz = m.Z, mpos = m.pos;
        for (let r = 0; r < mpos.length; r++) {
            const i = mpos[r], u = kh[i] * kw[i], o = r * q;
            for (let a = 0; a < q; a++) {
                const t = u * mz[o + a];
                for (let b = 0; b < q; b++) B[a * q + b] += t * mz[o + b];
            }
        }
        let V00 = 0;
        for (let a = 0; a < q; a++) for (let b = 0; b < q; b++) V00 += m.Ainv[0][a] * B[a * q + b] * m.Ainv[b][0];
        let s2;
        if (varv !== null && varv !== undefined) {
            s2 = varv;
        } else {
            const p = dash_lpoly_local(x, y, kpw, x0, hp, degree + 2, rp);
            if (p === null) return NaN;
            const qs = p.K.length;
            const Bs = new Float64Array(qs * qs), z = p.Z, ppos = p.pos;
            const pb = Float64Array.from(p.beta);
            let num = 0, tot = 0;
            for (let r = 0; r < ppos.length; r++) {
                const i = ppos[r], o = r * qs;
                let fit = 0;
                for (let a = 0; a < qs; a++) fit += z[o + a] * pb[a];
                const res = y[i] - fit;
                num += kpw[i] * res * res;
                tot += kpw[i];
                const u = kph[i] * kpw[i];
                for (let a = 0; a < qs; a++) {
                    const t = u * z[o + a];
                    for (let b = 0; b < qs; b++) Bs[a * qs + b] += t * z[o + b];
                }
            }
            // tr(As Bs) = sum_ab As[a][b] Bs[b][a].
            let tr = 0;
            for (let a = 0; a < qs; a++) for (let b = 0; b < qs; b++) tr += p.Ainv[a][b] * Bs[b * qs + a];
            const den = tot - tr;
            if (!(den > 1e-10 * tot)) return 0;
            s2 = Math.max(num / den, 0);
        }
        if (!isFinite(V00 * s2)) return NaN;
        const se = Math.sqrt(Math.max(V00, 0) * s2);
        return isFinite(se) ? se : NaN;
    });
}
// cmissing(n) on a band source (_dash_fill_split's twin, connect direct):
// the rows present in x and both limits, a gap closed by two zero-height
// vertices -- at the last present row and the next -- whose ycols take
// the pin column's value; rows before the first or after the last present
// row dropped.  Unchanged when every row is present.
function dash_fill_split_n(src, xc, ycols, pin) {
    const d = src.data, X = d[xc], n = X.length;
    const ok = new Array(n);
    let all = true;
    for (let i = 0; i < n; i++) {
        ok[i] = isFinite(X[i]) && isFinite(d[ycols[0]][i]) && isFinite(d[ycols[1]][i]);
        if (!ok[i]) all = false;
    }
    if (all) return;
    const vr = [], vz = [];
    let gap = false;
    for (let b = 0; b < n; b++) {
        if (!ok[b]) { gap = true; continue; }
        if (gap && vr.length) { vr.push(vr[vr.length - 1], b); vz.push(true, true); }
        gap = false;
        vr.push(b); vz.push(false);
    }
    const out = {};
    for (const col of Object.keys(d)) {
        dash_own_col(out, col);
        const v = d[col], o = out[col];
        for (let k = 0; k < vr.length; k++) {
            const r = vr[k];
            if (col === xc) o.push(X[r]);
            else if (ycols.indexOf(col) >= 0) o.push(vz[k] ? d[pin][r] : v[r]);
            else o.push(vz[k] ? null : v[r]);
        }
    }
    src.data = out;
    src.change.emit();
}
// ---- mband / mspline (WP-31 F1f): Stata's cross medians and the natural
// cubic spline, as GlyphMapper._cross_medians, _mband_default_bands and
// _natural_cubic_spline compute them.
// Stata's median (summarize, detail): the middle order statistic, the
// mean of the two middle ones on an even count.
function dash_median(v) {
    // sorted as numbers (a typed array's own sort, TR-B5) where every
    // value is one and none is -0, whose place among zeros that sort and
    // the comparison's would not share
    let plain = true;
    for (let i = 0; i < v.length && plain; i++) {
        const e = v[i];
        if (typeof e !== "number" || e !== e || (e === 0 && 1 / e < 0)) plain = false;
    }
    const s = plain ? Float64Array.from(v).sort() : v.slice().sort((a, b) => a - b);
    const m = s.length;
    if (!m) return NaN;
    return (m % 2) ? s[(m - 1) / 2] : (s[m / 2 - 1] + s[m / 2]) / 2;
}
// _gs_default_bands.ado: round(min(sqrt N, 10 log10 N)), at least
// min(N, 2).
// What twoway's median bands read beyond the complete rows (WP-31 C6b,
// GlyphMapper._mband_sample): n, the kept rows with y or x present (the
// default band count's N), and lo/hi, the x range of the kept rows with
// an x (null when none), dates in their Stata units.
function dash_mband_sample(ac, data, pick) {
    const xc = pick(data[ac.xvar]) || [], yc = pick(data[ac.yvar]) || [];
    const fin = (v) => typeof v === "number" && isFinite(v);
    const unit = (v, kind) => {
        if (!fin(v)) return NaN;
        if (!kind) return v;
        const u = dash_stata_value_of(v, kind);
        return u === null ? NaN : u;
    };
    let n = 0, lo = Infinity, hi = -Infinity;
    const len = Math.max(xc.length, yc.length);
    for (let i = 0; i < len; i++) {
        const xv = unit(xc[i], ac.xdatekind), yv = unit(yc[i], ac.ydatekind);
        const hx = isFinite(xv);
        if (hx || isFinite(yv)) n++;
        if (hx) { if (xv < lo) lo = xv; if (xv > hi) hi = xv; }
    }
    return lo <= hi ? {n: n, lo: lo, hi: hi} : {n: n, lo: null, hi: null};
}
// _cross_medians: the x range [lo, hi] (the complete rows' own when lo or
// hi is null) cut into B equal-width bands, an observation in band
// floor((x - lo) B / (hi - lo)) capped at B - 1 -- an edge belongs to the
// band above; the median x and median y of each band's complete rows.
// One knot (lo, median y) when the range does not vary.  Returns {kx, ky}.
function dash_cross_medians(x, y, B, lo, hi) {
    const n = x.length;
    if (!n) return {kx: [], ky: []};
    let mn = lo, mx = hi;
    if (mn === null || mn === undefined || mx === null || mx === undefined) {
        mn = Infinity; mx = -Infinity;
        for (const v of x) { if (v < mn) mn = v; if (v > mx) mx = v; }
    }
    if (mx === mn) return {kx: [mn], ky: [dash_median(y)]};
    B = Math.max(1, Math.trunc(B));
    const gx = new Array(B).fill(null), gy = new Array(B).fill(null);
    for (let i = 0; i < n; i++) {
        let b = Math.floor((x[i] - mn) * B / (mx - mn));
        if (b > B - 1) b = B - 1;
        if (gx[b] === null) { gx[b] = []; gy[b] = []; }
        gx[b].push(x[i]); gy[b].push(y[i]);
    }
    const kx = [], ky = [];
    for (let b = 0; b < B; b++) {
        if (gx[b] !== null) { kx.push(dash_median(gx[b])); ky.push(dash_median(gy[b])); }
    }
    return {kx: kx, ky: ky};
}
// _natural_cubic_spline through (kx, ky) at xg: second derivatives zero
// at both ends, the interior ones from the tridiagonal system by the
// Thomas algorithm; two knots are the chord, one its y.
function dash_natural_cubic_spline(kx, ky, xg) {
    const K = kx.length;
    if (K < 2) return xg.map(() => K ? ky[0] : NaN);
    const h = [];
    for (let i = 0; i < K - 1; i++) h.push(kx[i + 1] - kx[i]);
    const M = new Array(K).fill(0);
    if (K > 2) {
        const m = K - 2, a = [], b = [], c = [], rhs = [];
        for (let i = 0; i < m; i++) {
            a.push(h[i]); b.push(2 * (h[i] + h[i + 1])); c.push(h[i + 1]);
            rhs.push(6 * ((ky[i + 2] - ky[i + 1]) / h[i + 1] - (ky[i + 1] - ky[i]) / h[i]));
        }
        for (let i = 1; i < m; i++) {
            const f = a[i] / b[i - 1];
            b[i] -= f * c[i - 1];
            rhs[i] -= f * rhs[i - 1];
        }
        const sol = new Array(m).fill(0);
        sol[m - 1] = rhs[m - 1] / b[m - 1];
        for (let i = m - 2; i >= 0; i--) sol[i] = (rhs[i] - c[i] * sol[i + 1]) / b[i];
        for (let i = 0; i < m; i++) M[i + 1] = sol[i];
    }
    // numpy's searchsorted(kx, v, side="right") - 1, clipped to [0, K-2];
    // xg is sorted, so the segment only moves right.
    let seg = 0;
    return xg.map(v => {
        while (seg > 0 && v < kx[seg]) seg--;
        while (seg < K - 2 && v >= kx[seg + 1]) seg++;
        const x0 = kx[seg], x1 = kx[seg + 1], y0 = ky[seg], y1 = ky[seg + 1];
        const m0 = M[seg], m1 = M[seg + 1];
        const hh = x1 - x0, t = x1 - v, u = v - x0;
        return m0 * t * t * t / (6 * hh) + m1 * u * u * u / (6 * hh)
            + (y0 / hh - m0 * hh / 6) * t + (y1 / hh - m1 * hh / 6) * u;
    });
}
// ---- fpfit / fpfitci (WP-31 F1g): fracpoly regress y x, degree 2, as
// GlyphMapper._fp_prepare, _fp_design, _fp_fit, _fp_grid and
// _fp_plot_grid compute it.  The search fits in full only the pairs
// dash_fp_screen cannot rule out (D-28.a).
// _fp_prepare: {shift, scale}; x_used = (x + shift) / scale.  When
// min(x) <= 0 the shift is the smallest positive spacing minus min(x);
// the scale is 10^(sign(log10 s) int(|log10 s|)), s the shifted range;
// scale 0 when x does not vary.
function dash_fp_prepare(x) {
    let mn = Infinity, mx = -Infinity;
    for (const v of x) { if (v < mn) mn = v; if (v > mx) mx = v; }
    let shift = 0;
    if (mn <= 0) {
        const srt = Float64Array.from(x).sort();
        let d = Infinity;
        for (let i = 1; i < srt.length; i++) {
            const g = srt[i] - srt[i - 1];
            if (g > 0 && g < d) d = g;
        }
        if (!isFinite(d)) return {shift: 0, scale: 0};
        shift = d - mn;
    }
    const range = (mx + shift) - (mn + shift);
    if (!(range > 0)) return {shift: shift, scale: 0};
    const l10 = Math.log10(range);
    return {shift: shift, scale: Math.pow(10, Math.sign(l10) * Math.trunc(Math.abs(l10)))};
}
// _fp_design on prepared x: rows [1, h1, h2], h = xx^p (ln xx at p 0),
// h2 = h1 ln xx for a repeated power.
function dash_fp_design(xx, p1, p2) {
    return xx.map(v => {
        const l = Math.log(v);
        const h1 = p1 === 0 ? l : Math.pow(v, p1);
        const h2 = (p1 === p2) ? h1 * l : (p2 === 0 ? l : Math.pow(v, p2));
        return [1, h1, h2];
    });
}
// _fp_screen: the power pairs [p1, p2] of dash_fp_fit's search that could
// win it, in search order.  Each pair's residual sum of squares is found from its
// centred 2x2 normal equations: every power column is built once, centred,
// and crossed with the other and with y.  A pair is kept when its screened
// rss is within 1e-9 of the centred total sum of squares (TSS) of the
// smallest (some 400 times the screen's largest error on 120 probe
// datasets, 24sep2026), or when the screen cannot vouch for it: a column
// that is not finite (the search skips it itself), a quantity that
// overflows, a column whose centred norm is under 1e-6 of its own (dash_wls
// may omit it), a 2x2 correlation conditioned worse than 1e6, or a design
// whose singular-value ratio is within 1000x of dash_wls's rank cut (where
// dash_wls drops a column, its rss is not the screen's).  Every pair when
// the weights, y or TSS cannot be screened.
function dash_fp_screen(xx, y, w, wtype, powers) {
    const n = xx.length;
    const pairs = [];
    for (let i = 0; i < powers.length; i++) {
        for (let j = i; j < powers.length; j++) pairs.push([powers[i], powers[j]]);
    }
    const ww = (w === null || w === undefined) ? null : dash_weight_norm(w, wtype, n);
    const wsum = (v) => {
        let s = 0;
        if (ww === null) for (let i = 0; i < n; i++) s += v[i];
        else for (let i = 0; i < n; i++) s += ww[i] * v[i];
        return s;
    };
    let W = n;
    if (ww !== null) {
        W = 0;
        for (let i = 0; i < n; i++) {
            if (!isFinite(ww[i])) return pairs;
            W += ww[i];
        }
    }
    if (!(isFinite(W) && W > 0)) return pairs;
    const ybar = wsum(y) / W;
    const yc = new Float64Array(n);
    let tss = 0;
    for (let i = 0; i < n; i++) {
        yc[i] = y[i] - ybar;
        tss += (ww === null ? yc[i] : ww[i] * yc[i]) * yc[i];
    }
    if (!(isFinite(tss) && tss > 0)) return pairs;
    const lnx = new Float64Array(n);
    for (let i = 0; i < n; i++) lnx[i] = Math.log(xx[i]);
    const epsRank = 1e3 * 2.220446049250313e-16 * Math.max(n, 3);
    const sqW = Math.sqrt(W);
    // {mean, centred column, weighted centred column, centred square norm,
    // raw square norm, cross with y}, or null when not finite
    const column = (h) => {
        for (let i = 0; i < n; i++) if (!isFinite(h[i])) return null;
        const m = wsum(h) / W;
        const hc = new Float64Array(n), whc = new Float64Array(n);
        let cc = 0, raw = 0, g = 0;
        for (let i = 0; i < n; i++) {
            hc[i] = h[i] - m;
            whc[i] = ww === null ? hc[i] : ww[i] * hc[i];
            cc += whc[i] * hc[i];
            raw += ww === null ? h[i] * h[i] : ww[i] * (h[i] * h[i]);
            g += whc[i] * yc[i];
        }
        return {m: m, hc: hc, whc: whc, cc: cc, raw: raw, g: g};
    };
    // each power's column made once (TR-B5)
    const pows = new Map();
    const power = (p) => {
        if (p === 0) return lnx;
        let h = pows.get(p);
        if (h === undefined) {
            h = new Float64Array(n);
            for (let i = 0; i < n; i++) h[i] = Math.pow(xx[i], p);
            pows.set(p, h);
        }
        return h;
    };
    const timesLn = (h) => {
        const o = new Float64Array(n);
        for (let i = 0; i < n; i++) o[i] = h[i] * lnx[i];
        return o;
    };
    const base = new Map();
    for (const p of powers) base.set(p, column(power(p)));
    // vouch[q]: kept whatever its rss; rss[q]: the screened rss, else NaN
    const vouch = pairs.map(() => false), rss = pairs.map(() => NaN);
    let screened = false;
    for (let q = 0; q < pairs.length; q++) {
        const p1 = pairs[q][0], p2 = pairs[q][1];
        const a = base.get(p1);
        if (a === null) { vouch[q] = true; continue; }
        const b = (p1 === p2) ? column(timesLn(power(p1))) : base.get(p2);
        if (b === null) { vouch[q] = true; continue; }
        let cab = 0;
        for (let i = 0; i < n; i++) cab += a.whc[i] * b.hc[i];
        if (![a.m, b.m, a.cc, b.cc, a.raw, b.raw, a.g, b.g, cab].every(isFinite)
                || !(a.cc > 1e-12 * a.raw && b.cc > 1e-12 * b.raw)) {
            vouch[q] = true;
            continue;
        }
        const r = cab / Math.sqrt(a.cc * b.cc);
        const one_r2 = 1 - r * r;
        if (!isFinite(r) || Math.abs(r) >= 1
                || (1 + Math.abs(r)) / (1 - Math.abs(r)) > 1e6
                || b.cc * one_r2 <= 1e-12 * b.raw) {
            vouch[q] = true;
            continue;
        }
        const sv = dash_svd([[sqW, sqW * a.m, sqW * b.m],
                             [0, Math.sqrt(a.cc), cab / Math.sqrt(a.cc)],
                             [0, 0, Math.sqrt(b.cc * one_r2)]]).S;
        if (!(sv[2] > epsRank * sv[0])) { vouch[q] = true; continue; }
        const g1 = a.g / Math.sqrt(a.cc), g2 = b.g / Math.sqrt(b.cc);
        const e = tss - (g1 * g1 - 2 * r * g1 * g2 + g2 * g2) / one_r2;
        if (!isFinite(e)) { vouch[q] = true; continue; }
        rss[q] = e;
        screened = true;
    }
    if (!screened) return pairs;
    let min = Infinity;
    for (const v of rss) if (v < min) min = v;
    const cut = min + 1e-9 * tss;
    return pairs.filter((p, q) => vouch[q] || rss[q] <= cut);
}
// _fp_fit: fracpoly regress y x [w] with degree 2 (frac_154.ado:286-340):
// of the pairs p1 <= p2 of powers that dash_fp_screen keeps, the one with
// the smallest weighted rss of dash_wls (the first in search order on a
// tie, D-28.b); a design with a value that is not finite, or a pair
// dash_wls cannot fit, is skipped.  null when y is constant (fracpoly's
// r(498): twoway draws nothing), x does not vary or no pair fits; else
// the winning dash_wls fit with p1, p2, shift and scale.
function dash_fp_fit(x, y, w, wtype, powers) {
    const n = y.length;
    let ymin = Infinity, ymax = -Infinity;
    for (const v of y) { if (v < ymin) ymin = v; if (v > ymax) ymax = v; }
    if (!n || !(ymax - ymin > 0)) return null;
    const pr = dash_fp_prepare(x);
    if (!(pr.scale > 0)) return null;
    const m = x.length;
    const xx = new Float64Array(m);
    for (let i = 0; i < m; i++) xx[i] = (x[i] + pr.shift) / pr.scale;
    let best = null;
    for (const [p1, p2] of dash_fp_screen(xx, y, w, wtype, powers)) {
        // dash_fp_design's columns [1, h1, h2], fitted as dash_wls fits
        // its rows (TR-B5: the columns are made here, not rows first)
        const h1 = new Float64Array(m), h2 = new Float64Array(m);
        let fin = true;
        for (let i = 0; i < m && fin; i++) {
            const v = xx[i], l = Math.log(v);
            const a = p1 === 0 ? l : Math.pow(v, p1);
            const b = (p1 === p2) ? a * l : (p2 === 0 ? l : Math.pow(v, p2));
            h1[i] = a; h2[i] = b;
            if (!isFinite(a) || !isFinite(b)) fin = false;
        }
        if (!fin || !m) continue;
        const fit = dash_wls_cols([new Float64Array(m).fill(1), h1, h2], m, y,
                                  dash_weight_norm(w, wtype, m), wtype, true);
        if (fit === null || !isFinite(fit.rss)) continue;
        if (best === null || fit.rss < best.rss) {
            best = Object.assign(fit, {p1: p1, p2: p2, shift: pr.shift, scale: pr.scale});
        }
    }
    return best;
}
// that many.
function dash_fp_grid(x, maxGrid) {
    const u = Float64Array.from(new Set(x)).sort();
    if (u.length === 0) return [1e-6, 1];
    if (u.length === 1) return [u[0]];
    if (u.length > maxGrid) return dash_linspace(u[0], u[u.length - 1], maxGrid);
    return Array.from(u);
}
// _fp_plot_grid (a weighted fit, D-28.c): the distinct x of ALL plot rows
// (x and y present, whatever the weight) whose first row in (x, y) order
// is in the estimation sample -- fracpred predicts only there.
function dash_fp_plot_grid(xAll, yAll, xEst, yEst, maxGrid) {
    if (xAll.length === xEst.length) return dash_fp_grid(xEst, maxGrid);
    const firstY = (xs, ys) => {
        const m = new Map();
        for (let i = 0; i < xs.length; i++) {
            const v = m.get(xs[i]);
            if (v === undefined || ys[i] < v) m.set(xs[i], ys[i]);
        }
        return m;
    };
    const all = firstY(xAll, yAll), est = firstY(xEst, yEst);
    const grid = [];
    for (const [xv, yv] of all) if (est.has(xv) && est.get(xv) === yv) grid.push(xv);
    grid.sort((a, b) => a - b);
    if (grid.length > maxGrid) return dash_linspace(grid[0], grid[grid.length - 1], maxGrid);
    return grid;
}
// cmissing(n) (WP-31 C6, GlyphMapper._cmiss_gap_x with distinct): the
// sorted distinct x of the layer's rows with an x and no y at which no
// row has a y -- fracpred leaves them missing and twoway's line breaks.
function dash_fp_gap_x(ac, data, pick) {
    const xc = pick(data[ac.xvar]), yc = pick(data[ac.yvar]);
    if (!xc || !yc) return [];
    const fin = (v) => typeof v === "number" && isFinite(v);
    const have = new Set(), gap = new Set();
    for (let i = 0; i < xc.length; i++) {
        let xv = xc[i], yv = yc[i];
        if (!fin(xv)) continue;
        if (ac.xdatekind) { xv = dash_stata_value_of(xv, ac.xdatekind); if (xv === null) continue; }
        if (fin(yv) && ac.ydatekind) { yv = dash_stata_value_of(yv, ac.ydatekind); if (yv === null) yv = NaN; }
        if (fin(yv)) have.add(xv); else gap.add(xv);
    }
    const out = [];
    for (const g of gap) if (!have.has(g)) out.push(g);
    return out.sort((a, b) => a - b);
}
// _dash_insert_breaks: xs (ascending) and its parallel cols with a
// missing point at each gap x, after the points at or below it.
function dash_insert_breaks(xs, cols, gaps) {
    if (!gaps.length) return {xs: xs, cols: cols};
    const ox = [], oc = cols.map(() => []);
    let g = 0;
    for (let i = 0; i < xs.length; i++) {
        while (g < gaps.length && gaps[g] < xs[i]) {
            ox.push(gaps[g++]);
            for (const c of oc) c.push(NaN);
        }
        ox.push(xs[i]);
        for (let k = 0; k < cols.length; k++) oc[k].push(cols[k][i]);
    }
    while (g < gaps.length) {
        ox.push(gaps[g++]);
        for (const c of oc) c.push(NaN);
    }
    return {xs: ox, cols: oc};
}
// ---- twoway contour's surface and its cutting (WP-31 B4c) ----
// Twins of _dash_contour_points, _dash_tps_kernel, _dash_tps_fit,
// _dash_tps_eval, _dash_shepard, _dash_contour_grid and
// _dash_contour_surface (S23), and a cutter whose level sets are those
// contourpy draws (Bokeh's contour_data; the same pixels on every record
// entry), which the build draws with too since ARCH-4 option B task 5a
// (_dash_contour_page_cut); pinned by test/test_contour_js.py.
// The distinct (y, x) points, finite x, y and z, sorted by y then x; a
// repeated pair keeps its smallest z.
function dash_contour_points(x, y, z) {
    const rows = [];
    for (let i = 0; i < x.length; i++) {
        const a = x[i], b = y[i], c = z[i];
        if (Number.isFinite(a) && Number.isFinite(b) && Number.isFinite(c)) rows.push([a, b, c]);
    }
    rows.sort((p, q) => (p[1] - q[1]) || (p[0] - q[0]) || (p[2] - q[2]));
    const px = [], py = [], pz = [];
    for (let i = 0; i < rows.length; i++) {
        if (i > 0 && rows[i][0] === rows[i - 1][0] && rows[i][1] === rows[i - 1][1]) continue;
        px.push(rows[i][0]); py.push(rows[i][1]); pz.push(rows[i][2]);
    }
    return {x: px, y: py, z: pz};
}
// Stata's thin-plate kernel r^2 log r from a squared distance.
function dash_tps_kernel(d2) {
    return d2 > 0 ? 0.5 * d2 * Math.log(d2) : 0;
}
// The minimum-norm least-squares solution w of A w = b for the symmetric
// matrix A (an array of rows), as dash_tps_fit solves its system: by A's
// eigen-decomposition, a direction whose eigenvalue is at most 1e-13 of
// the largest in size left out.  The eigenvectors are never formed:
// A = Q T Q' by Householder reflections (the EISPACK tred2 reduction),
// T = Z D Z' by the implicit QL iteration (tql2), and w = Q Z D+ Z' Q' b
// applies the reflections and the iteration's rotations to vectors alone.
// The eigenvalues, and so which directions are left out, are tred2/tql2's
// to the bit; forming the eigenvectors cost about four times the rest
// (1,000 points: 3.4 s, now 0.8 s; BUGS.md "The contour surface's solve
// formed every eigenvector").  {w, dropped}: dropped when a direction was
// left out; null when the iteration does not converge.
function dash_symsolve(A, b) {
    const n = A.length;
    const V = A.map(r => Float64Array.from(r));
    const d = new Float64Array(n), e = new Float64Array(n);
    for (let j = 0; j < n; j++) d[j] = V[j][n - 1];
    for (let i = n - 1; i > 0; i--) {
        let scale = 0, h = 0;
        for (let k = 0; k < i; k++) scale += Math.abs(d[k]);
        if (scale === 0) {
            e[i] = d[i - 1];
            for (let j = 0; j < i; j++) { d[j] = V[j][i - 1]; V[j][i] = 0; V[i][j] = 0; }
        } else {
            for (let k = 0; k < i; k++) { d[k] /= scale; h += d[k] * d[k]; }
            let f = d[i - 1], g = Math.sqrt(h);
            if (f > 0) g = -g;
            e[i] = scale * g; h -= f * g; d[i - 1] = f - g;
            for (let j = 0; j < i; j++) e[j] = 0;
            for (let j = 0; j < i; j++) {
                const Vj = V[j];
                f = d[j]; V[i][j] = f; g = e[j] + Vj[j] * f;
                for (let k = j + 1; k <= i - 1; k++) { g += Vj[k] * d[k]; e[k] += Vj[k] * f; }
                e[j] = g;
            }
            f = 0;
            for (let j = 0; j < i; j++) { e[j] /= h; f += e[j] * d[j]; }
            const hh = f / (h + h);
            for (let j = 0; j < i; j++) e[j] -= hh * d[j];
            for (let j = 0; j < i; j++) {
                const Vj = V[j];
                f = d[j]; g = e[j];
                for (let k = j; k <= i - 1; k++) Vj[k] -= (f * e[k] + g * d[k]);
                d[j] = Vj[i - 1]; Vj[i] = 0;
            }
        }
        d[i] = h;
    }
    // P_i = I - u u' / h_i, u = V[i][0..i-1] and h_i = d[i] (none where
    // h_i is 0); T's diagonal is V's, its off-diagonal e shifted down one
    const hs = Float64Array.from(d);
    for (let j = 0; j < n; j++) d[j] = V[j][j];
    e[0] = 0;
    for (let i = 1; i < n; i++) e[i - 1] = e[i];
    e[n - 1] = 0;
    const reflect = (i, v) => {
        const h = hs[i];
        if (h === 0) return;
        const u = V[i];
        let g = 0;
        for (let k = 0; k < i; k++) g += u[k] * v[k];
        g /= h;
        for (let k = 0; k < i; k++) v[k] -= g * u[k];
    };
    // v = Q' b: P_{n-1} first
    const v = Float64Array.from(b);
    for (let i = n - 1; i > 0; i--) reflect(i, v);
    const ri = [], rc = [], rs = [];
    let f = 0, tst1 = 0;
    const eps = Math.pow(2, -52);
    for (let l = 0; l < n; l++) {
        tst1 = Math.max(tst1, Math.abs(d[l]) + Math.abs(e[l]));
        let m = l;
        while (m < n) { if (Math.abs(e[m]) <= eps * tst1) break; m++; }
        if (m > l) {
            let iter = 0;
            do {
                if (++iter > 60) return null;
                let g = d[l];
                let p = (d[l + 1] - g) / (2 * e[l]);
                let r = Math.hypot(p, 1);
                if (p < 0) r = -r;
                d[l] = e[l] / (p + r); d[l + 1] = e[l] * (p + r);
                const dl1 = d[l + 1];
                let h = g - d[l];
                for (let i = l + 2; i < n; i++) d[i] -= h;
                f += h;
                p = d[m];
                let c = 1, c2 = c, c3 = c, el1 = e[l + 1], s = 0, s2 = 0;
                for (let i = m - 1; i >= l; i--) {
                    c3 = c2; c2 = c; s2 = s;
                    g = c * e[i]; h = c * p;
                    r = Math.hypot(p, e[i]);
                    e[i + 1] = s * r; s = e[i] / r; c = p / r;
                    p = c * d[i] - s * g;
                    d[i + 1] = h + s * (c * g + s * d[i]);
                    // the rotation, kept and applied to v alone
                    ri.push(i); rc.push(c); rs.push(s);
                    const t = v[i + 1];
                    v[i + 1] = s * v[i] + c * t;
                    v[i] = c * v[i] - s * t;
                }
                p = -s * s2 * c3 * el1 * e[l] / dl1;
                e[l] = s * p; d[l] = c * p;
            } while (Math.abs(e[l]) > eps * tst1);
        }
        d[l] = d[l] + f; e[l] = 0;
    }
    // v = Z' Q' b; scaled by D+, then w = Q Z v: the rotations
    // transposed, the last first, then P_1 first
    let smax = 0;
    for (let j = 0; j < n; j++) smax = Math.max(smax, Math.abs(d[j]));
    let dropped = false;
    for (let j = 0; j < n; j++) {
        if (!(Math.abs(d[j]) > 1e-13 * smax)) { dropped = true; v[j] = 0; }
        else v[j] /= d[j];
    }
    for (let q = ri.length - 1; q >= 0; q--) {
        const i = ri[q], c = rc[q], s = rs[q], a = v[i], t = v[i + 1];
        v[i] = c * a + s * t;
        v[i + 1] = c * t - s * a;
    }
    for (let i = 1; i < n; i++) reflect(i, v);
    return {w: v, dropped: dropped};
}
// Weights of Stata's thin-plate spline through (x, y, z): the
// (n+3)-square system [[K, P], [P', 0]] [w; a] = [z; 0], K the kernel and
// P the trend 1, x, y, solved as _dash_tps_fit solves it -- the minimum-norm
// least-squares solution, a direction whose singular value is at most
// 1e-13 of the largest left out.  The system is symmetric, so its singular
// values are its eigenvalues' magnitudes.  {w, note}: note "singular" when
// a direction was left out; null when the solve fails.
function dash_tps_fit(x, y, z) {
    const n = x.length, k = n + 3, A = [];
    for (let i = 0; i < k; i++) A.push(new Float64Array(k));
    for (let i = 0; i < n; i++) {
        for (let j = 0; j < n; j++) {
            const dx = x[i] - x[j], dy = y[i] - y[j];
            A[i][j] = dash_tps_kernel(dx * dx + dy * dy);
        }
        A[i][n] = 1; A[i][n + 1] = x[i]; A[i][n + 2] = y[i];
        A[n][i] = 1; A[n + 1][i] = x[i]; A[n + 2][i] = y[i];
    }
    const b = new Float64Array(k);
    for (let i = 0; i < n; i++) b[i] = z[i];
    const S = dash_symsolve(A, b);
    if (S === null) return null;
    const w = S.w;
    for (let i = 0; i < k; i++) if (!Number.isFinite(w[i])) return null;
    return {w: Array.from(w), note: S.dropped ? "singular" : ""};
}
// The spline of weights w on the points (x, y), at one node (gx, gy).
function dash_tps_eval(w, x, y, gx, gy) {
    const n = x.length;
    let s = w[n] + w[n + 1] * gx + w[n + 2] * gy;
    for (let i = 0; i < n; i++) {
        const dx = gx - x[i], dy = gy - y[i];
        s += w[i] * dash_tps_kernel(dx * dx + dy * dy);
    }
    return s;
}
// Stata's Shepard interpolation at one node: the 1/d^2-weighted mean, a
// node on a data point taking that point's z.
function dash_shepard(x, y, z, gx, gy) {
    let num = 0, den = 0;
    for (let i = 0; i < x.length; i++) {
        const dx = gx - x[i], dy = gy - y[i], d2 = dx * dx + dy * dy;
        if (d2 === 0) return z[i];
        num += z[i] / d2; den += 1 / d2;
    }
    return num / den;
}
// twoway's grid on one axis: the sorted distinct values.
function dash_contour_grid(v) {
    return Array.from(new Set(v)).sort((a, b) => a - b);
}
// The surface's values on the grid (gx, gy) from the points (px, py, pz):
// Shepard's 1/d^2-weighted mean, the thin-plate spline (with its note), or
// nothing (interp none); row-major, gz[iy*nx + ix], NaN where nothing is
// drawn.  null when the spline's solve fails.  dash_contour_surface's own;
// the build calls it on its capped sample and fallback grid (ARCH-4
// option B).
function dash_contour_values(px, py, pz, gx, gy, interp) {
    const n = px.length, nx = gx.length, ny = gy.length;
    const gz = new Float64Array(nx * ny).fill(NaN);
    let note = "";
    if (interp === "shepard") {
        for (let iy = 0; iy < ny; iy++) for (let ix = 0; ix < nx; ix++) {
            gz[iy * nx + ix] = dash_shepard(px, py, pz, gx[ix], gy[iy]);
        }
    } else if (interp !== "none") {
        const fit = dash_tps_fit(px, py, pz);
        if (fit === null) return null;
        note = fit.note;
        // dash_tps_eval at every node, inlined over typed arrays (the
        // same sums in the same order): up to 10^9 kernel terms.
        const w = Float64Array.from(fit.w), X = Float64Array.from(px), Y = Float64Array.from(py);
        for (let iy = 0; iy < ny; iy++) for (let ix = 0; ix < nx; ix++) {
            const u = gx[ix], v = gy[iy];
            let s = w[n] + w[n + 1] * u + w[n + 2] * v;
            for (let i = 0; i < n; i++) {
                const dx = u - X[i], dy = v - Y[i], d2 = dx * dx + dy * dy;
                if (d2 > 0) s += w[i] * (0.5 * d2 * Math.log(d2));
            }
            gz[iy * nx + ix] = s;
        }
    }
    return {gz: gz, note: note};
}
// The surface twoway contour draws from (x, y, z) with interp() read as
// _dash_contour_interp reads it (ac.interp is already the full word):
// {gx, gy, gz (row-major, gz[iy*nx + ix], NaN where nothing is drawn),
// nx, ny, n, note}; note "degenerate" below three distinct points.  null
// above cap distinct points: the page keeps the build (decision D4).
function dash_contour_surface(x, y, z, interp, cap) {
    const p = dash_contour_points(x, y, z);
    const n = p.x.length;
    if (n > cap) return null;
    const gx = dash_contour_grid(p.x), gy = dash_contour_grid(p.y);
    const nx = gx.length, ny = gy.length;
    if (n < 3) {
        return {gx: gx, gy: gy, gz: new Float64Array(nx * ny).fill(NaN),
                nx: nx, ny: ny, n: n, note: "degenerate"};
    }
    const vals = dash_contour_values(p.x, p.y, p.z, gx, gy, interp);
    if (vals === null) return null;
    const gz = vals.gz;
    const xi = new Map(gx.map((v, i) => [v, i])), yi = new Map(gy.map((v, i) => [v, i]));
    for (let i = 0; i < n; i++) gz[yi.get(p.y[i]) * nx + xi.get(p.x[i])] = p.z[i];
    return {gx: gx, gy: gy, gz: gz, nx: nx, ny: ny, n: n, note: vals.note};
}
// The cutter's tables for the surface S, made once and kept on it (not
// enumerable): each node's finiteness; each cell's validity (three or
// four finite corners: a quad, or contourpy's corner-mask triangle), the
// least and greatest of its finite corners (a level crosses the cell only
// between them), and whether it has an edge no other valid cell shares (a
// triangle's diagonal always), as dash_contour_segments reads them; the
// grid as typed copies.
function dash_contour_prep(S) {
    // kept while S still holds the same grid and values (the page swaps
    // S.gx for axis values before it cuts)
    const K = S._dash_cut;
    if (K !== undefined && K.of[0] === S.gx && K.of[1] === S.gy && K.of[2] === S.gz
            && K.of[3] === S.nx && K.of[4] === S.ny) return K;
    const nx = S.nx, ny = S.ny, gz = S.gz, N = nx * ny;
    const cx = Math.max(nx - 1, 0), cy = Math.max(ny - 1, 0);
    const z = new Float64Array(N), fin = new Uint8Array(N);
    for (let q = 0; q < N; q++) {
        const v = gz[q];
        z[q] = v;
        fin[q] = Number.isFinite(v) ? 1 : 0;
    }
    const ok = new Uint8Array(cx * cy), bd = new Uint8Array(cx * cy);
    const lo = new Float64Array(cx * cy), hi = new Float64Array(cx * cy);
    for (let iy = 0; iy < cy; iy++) for (let ix = 0; ix < cx; ix++) {
        const ci = iy * cx + ix, q = iy * nx + ix;
        if (fin[q] + fin[q + 1] + fin[q + nx + 1] + fin[q + nx] < 3) continue;
        ok[ci] = 1;
        let a = Infinity, b = -Infinity, v = 0;
        if (fin[q] === 1) { v = z[q]; if (v < a) a = v; if (v > b) b = v; }
        if (fin[q + 1] === 1) { v = z[q + 1]; if (v < a) a = v; if (v > b) b = v; }
        if (fin[q + nx + 1] === 1) { v = z[q + nx + 1]; if (v < a) a = v; if (v > b) b = v; }
        if (fin[q + nx] === 1) { v = z[q + nx]; if (v < a) a = v; if (v > b) b = v; }
        lo[ci] = a; hi[ci] = b;
    }
    const okAt = (ix, iy) => ix >= 0 && iy >= 0 && ix < cx && iy < cy && ok[iy * cx + ix] === 1;
    for (let iy = 0; iy < cy; iy++) for (let ix = 0; ix < cx; ix++) {
        const ci = iy * cx + ix;
        if (ok[ci] === 0) continue;
        const q = iy * nx + ix;
        const full = fin[q] & fin[q + 1] & fin[q + nx + 1] & fin[q + nx];
        // an unshared edge: a triangle's diagonal, or a side with no valid
        // cell across it (okAt below, above, right, left)
        bd[ci] = (full === 0 || iy === 0 || ok[ci - cx] === 0 || iy === cy - 1
                  || ok[ci + cx] === 0 || ix === cx - 1 || ok[ci + 1] === 0
                  || ix === 0 || ok[ci - 1] === 0) ? 1 : 0;
    }
    // runs of 16 cells of a row: their least and greatest corner, and
    // whether any of them has an unshared edge
    const nb = Math.ceil(cx / 16);
    const blo = new Float64Array(nb * cy).fill(Infinity);
    const bhi = new Float64Array(nb * cy).fill(-Infinity), bbd = new Uint8Array(nb * cy);
    for (let iy = 0; iy < cy; iy++) for (let ix = 0; ix < cx; ix++) {
        const ci = iy * cx + ix, bi = iy * nb + (ix >> 4);
        if (ok[ci] === 0) continue;
        if (lo[ci] < blo[bi]) blo[bi] = lo[ci];
        if (hi[ci] > bhi[bi]) bhi[bi] = hi[ci];
        if (bd[ci] === 1) bbd[bi] = 1;
    }
    const P = {z: z, fin: fin, ok: ok, bd: bd, lo: lo, hi: hi, cx: cx, cy: cy, okAt: okAt,
               nb: nb, blo: blo, bhi: bhi, bbd: bbd,
               gx: Float64Array.from(S.gx), gy: Float64Array.from(S.gy),
               of: [S.gx, S.gy, S.gz, S.nx, S.ny]};
    Object.defineProperty(S, "_dash_cut", {value: P, enumerable: false,
                                           writable: true, configurable: true});
    return P;
}
// A growable buffer of segments, four doubles each (x0, y0, x1, y1).
function dash_contour_buf() {
    return {s: new Float64Array(1024), n: 0};
}
function dash_contour_put(G, x0, y0, x1, y1) {
    if (4 * G.n + 4 > G.s.length) {
        const t = new Float64Array(G.s.length * 2);
        t.set(G.s);
        G.s = t;
    }
    const s = G.s, k = 4 * G.n;
    s[k] = x0; s[k + 1] = y0; s[k + 2] = x1; s[k + 3] = y1;
    G.n++;
}
// dash_contour_segments' segments of z >= c into the buffer G, in its
// order (cells row by row; in a cell its boundary pieces edge by edge, then
// its contour pieces), bit for bit.  A cell is worked only where the level
// lies between its least and greatest corner, or (with the boundary) where
// it has an unshared edge; nothing is allocated per cell.
function dash_contour_cut(S, c, with_boundary, G) {
    const P = dash_contour_prep(S);
    const gx = P.gx, gy = P.gy, z = P.z, nx = S.nx, fin = P.fin, ok = P.ok;
    const bd = P.bd, lo = P.lo, hi = P.hi, cx = P.cx, cy = P.cy, okAt = P.okAt;
    const nb = P.nb, blo = P.blo, bhi = P.bhi, bbd = P.bbd;
    G.n = 0;
    // a cell's finite corners in its walk (node index, its column and row)
    const vs = new Int32Array(4), vx = new Int32Array(4), vy = new Int32Array(4);
    const ek = new Int32Array(4), ex = new Float64Array(4), ey = new Float64Array(4);
    for (let iy = 0; iy < cy; iy++) for (let bk = 0; bk < nb; bk++) {
        const bi = iy * nb + bk;
        // a run of cells every finite corner of which is on one side of c
        if ((bhi[bi] < c || blo[bi] >= c) && !(with_boundary && bbd[bi] === 1)) continue;
        const xe = Math.min(16 * bk + 16, cx);
        for (let ix = 16 * bk; ix < xe; ix++) {
        const ci = iy * cx + ix;
        if (ok[ci] === 0) continue;
        // no crossing where every finite corner is on one side of c
        if ((hi[ci] < c || lo[ci] >= c) && !(with_boundary && bd[ci] === 1)) continue;
        const q00 = iy * nx + ix;
        let m = 0;
        if (fin[q00] === 1) { vs[m] = q00; vx[m] = ix; vy[m] = iy; m++; }
        if (fin[q00 + 1] === 1) { vs[m] = q00 + 1; vx[m] = ix + 1; vy[m] = iy; m++; }
        if (fin[q00 + nx + 1] === 1) { vs[m] = q00 + nx + 1; vx[m] = ix + 1; vy[m] = iy + 1; m++; }
        if (fin[q00 + nx] === 1) { vs[m] = q00 + nx; vx[m] = ix; vy[m] = iy + 1; m++; }
        let ne = 0, mean = 0;
        for (let i = 0; i < m; i++) {
            const i2 = i + 1 === m ? 0 : i + 1;
            const a = vs[i], b = vs[i2], za = z[a], zb = z[b];
            mean += za;
            const ha = za >= c, hb = zb >= c;
            let X0 = 0, X1 = 0;
            if (ha !== hb) {
                // the crossing, from the edge's nodes in index order
                const lo2 = a < b, zp = lo2 ? za : zb, t = (c - zp) / ((lo2 ? zb : za) - zp);
                const Ax = gx[lo2 ? vx[i] : vx[i2]], Ay = gy[lo2 ? vy[i] : vy[i2]];
                const Bx = gx[lo2 ? vx[i2] : vx[i]], By = gy[lo2 ? vy[i2] : vy[i]];
                if (t === 0) { X0 = Ax; X1 = Ay; }
                else if (t === 1) { X0 = Bx; X1 = By; }
                else { X0 = Ax + t * (Bx - Ax); X1 = Ay + t * (By - Ay); }
                ek[ne] = ha ? 1 : 0; ex[ne] = X0; ey[ne] = X1; ne++;
            }
            if (!with_boundary || bd[ci] === 0) continue;
            const axi = vx[i], ayi = vy[i], bxi = vx[i2], byi = vy[i2];
            const da = axi !== bxi, db = ayi !== byi;
            let shared = false;
            if (da && !db) shared = okAt(ix, ayi === iy ? iy - 1 : iy + 1);
            else if (db && !da) shared = okAt(axi === ix ? ix - 1 : ix + 1, iy);
            if (shared) continue;
            if (ha && hb) dash_contour_put(G, gx[axi], gy[ayi], gx[bxi], gy[byi]);
            else if (ha) dash_contour_put(G, gx[axi], gy[ayi], X0, X1);
            else if (hb) dash_contour_put(G, X0, X1, gx[bxi], gy[byi]);
        }
        if (ne === 2) {
            if (ek[0] === 1) dash_contour_put(G, ex[0], ey[0], ex[1], ey[1]);
            else dash_contour_put(G, ex[1], ey[1], ex[0], ey[0]);
        } else if (ne === 4) {
            const joined = mean / m >= c;
            for (let i = 0; i < 4; i++) {
                if (ek[i] !== 1) continue;
                const j = (i + (joined ? 1 : 3)) % 4;
                dash_contour_put(G, ex[i], ey[i], ex[j], ey[j]);
            }
        }
        }
    }
    return G;
}
// The segments of the region z >= c, each [x0, y0, x1, y1] with the
// region on its left.  A cell with four finite corners is a quad; one
// with three is the triangle of those three, as contourpy's corner mask
// draws it; any other is void.  Walking a cell's corners anticlockwise,
// each crossing leaves the region (an exit) or enters it; the contour
// runs from an exit to an entry -- at a saddle the next entry when the
// cell's mean is in the region, else the previous one.  with_boundary
// adds the region's share of the domain's boundary (an edge no other
// valid cell shares, or a triangle's diagonal), run anticlockwise.  A
// crossing is computed from its edge's two nodes in index order, so the
// two cells sharing an edge get the same vertex bit for bit.  (The cut is
// dash_contour_cut's, into a buffer; this lists its segments.)
function dash_contour_segments(S, c, with_boundary) {
    const G = dash_contour_cut(S, c, with_boundary, dash_contour_buf());
    const segs = new Array(G.n), s = G.s;
    for (let i = 0; i < G.n; i++) segs[i] = [s[4 * i], s[4 * i + 1], s[4 * i + 2], s[4 * i + 3]];
    return segs;
}
// The buffer's paths, as dash_contour_link makes them: a vertex is its
// coordinates (two equal doubles are one vertex, 0 and -0 alike, as their
// text was one key), numbered through a hash table of the doubles' bits.
function dash_contour_paths(G) {
    const n = G.n, s = G.s;
    let cap = 16;
    while (cap < 4 * n) cap *= 2;
    const KX = new Float64Array(cap), KY = new Float64Array(cap);
    const KI = new Int32Array(cap).fill(-1), ids = new Int32Array(2 * n);
    const F = new Float64Array(2), U = new Uint32Array(F.buffer);
    let nv = 0;
    for (let e = 0; e < 2 * n; e++) {
        const x = s[2 * e] + 0, y = s[2 * e + 1] + 0;
        F[0] = x; F[1] = y;
        let h = Math.imul(U[0] ^ U[1], 0x9E3779B1) ^ Math.imul(U[2] ^ U[3], 0x85EBCA77);
        h = (h ^ (h >>> 15) ^ (h >>> 27)) & (cap - 1);
        for (;;) {
            const k = KI[h];
            if (k < 0) { KX[h] = x; KY[h] = y; KI[h] = nv; ids[e] = nv++; break; }
            if (KX[h] === x && KY[h] === y) { ids[e] = k; break; }
            h = (h + 1) & (cap - 1);
        }
    }
    const first = new Int32Array(nv).fill(-1), next = new Int32Array(n);
    const hasIn = new Uint8Array(nv), used = new Uint8Array(n);
    for (let i = n - 1; i >= 0; i--) { const v = ids[2 * i]; next[i] = first[v]; first[v] = i; }
    for (let i = 0; i < n; i++) hasIn[ids[2 * i + 1]] = 1;
    const paths = [];
    const walk = (i0) => {
        const xs = [s[4 * i0]], ys = [s[4 * i0 + 1]];
        const k0 = ids[2 * i0];
        let cur = i0;
        for (;;) {
            used[cur] = 1;
            xs.push(s[4 * cur + 2]); ys.push(s[4 * cur + 3]);
            const k = ids[2 * cur + 1];
            if (k === k0) break;
            let j = first[k];
            while (j >= 0 && used[j] === 1) j = next[j];
            first[k] = j;
            if (j < 0) break;
            cur = j;
        }
        paths.push({xs: xs, ys: ys,
                    closed: xs[0] === xs[xs.length - 1] && ys[0] === ys[ys.length - 1]});
    };
    for (let i = 0; i < n; i++) if (!used[i] && !hasIn[ids[2 * i]]) walk(i);
    for (let i = 0; i < n; i++) if (!used[i]) walk(i);
    return paths;
}
// Link segments into paths, each {xs, ys, closed}: an open path from a
// vertex no segment ends at, then the closed ones.  A closed path repeats
// its first vertex last.
function dash_contour_link(segs) {
    const G = dash_contour_buf();
    for (const sg of segs) dash_contour_put(G, sg[0], sg[1], sg[2], sg[3]);
    return dash_contour_paths(G);
}
// The closed rings of the region z >= c (the domain's for c = -Infinity).
function dash_contour_rings(S, c) {
    return dash_contour_paths(dash_contour_cut(S, c, true, dash_contour_buf()))
        .filter(p => p.closed);
}
// MultiLine data as Bokeh's contour_data writes it: one entry per level,
// its lines joined with a NaN between them.
function dash_contour_lines(S, levels) {
    const xs = [], ys = [], G = dash_contour_buf();
    for (const c of levels) {
        const lx = [], ly = [];
        for (const p of dash_contour_paths(dash_contour_cut(S, c, false, G))) {
            if (lx.length) { lx.push(NaN); ly.push(NaN); }
            for (let i = 0; i < p.xs.length; i++) { lx.push(p.xs[i]); ly.push(p.ys[i]); }
        }
        xs.push(lx); ys.push(ly);
    }
    return {xs: xs, ys: ys, levels: levels.slice()};
}
// MultiPolygons data for the bands between consecutive levels (the first
// below every node, the last above): band i is one polygon holding the
// rings of z >= levels[i] and those of z >= levels[i+1] reversed, drawn
// even-odd as Bokeh draws a polygon; an empty band has no polygon.
function dash_contour_bands(S, levels) {
    const G = dash_contour_buf();
    const R = levels.map(c => dash_contour_paths(dash_contour_cut(S, c, true, G))
        .filter(p => p.closed));
    const xs = [], ys = [];
    for (let i = 0; i < levels.length - 1; i++) {
        const rx = [], ry = [];
        for (const r of R[i]) { rx.push(r.xs.slice()); ry.push(r.ys.slice()); }
        for (const r of R[i + 1]) { rx.push(r.xs.slice().reverse()); ry.push(r.ys.slice().reverse()); }
        xs.push(rx.length ? [rx] : []); ys.push(ry.length ? [ry] : []);
    }
    return {xs: xs, ys: ys, lower_levels: levels.slice(0, -1), upper_levels: levels.slice(1)};
}
// The outer bands' levels (map_contour's rule, one definition: the
// build's through dash_contour_bands_packed and the page's after a move,
// ARCH-4 option B task 5a): the fill levels lv ([lo, cuts..., hi]) with
// the first lowered and the last raised to hold every finite node of the
// surface gz, 1e-9 of hi - lo past its least and greatest (a spline
// overshoots the data's range, and twoway fills below the first cut and
// above the last whatever the value; the key keeps lv's ends).
function dash_contour_outer_levels(lv, gz) {
    const out = Array.from(lv);
    const lo = out[0], hi = out[out.length - 1];
    let zlo = Infinity, zhi = -Infinity;
    for (let i = 0; i < gz.length; i++) {
        const v = gz[i];
        if (Number.isFinite(v)) { if (v < zlo) zlo = v; if (v > zhi) zhi = v; }
    }
    if (zlo <= zhi) {
        out[0] = Math.min(out[0], zlo - 1e-9 * (hi - lo));
        out[out.length - 1] = Math.max(out[out.length - 1], zhi + 1e-9 * (hi - lo));
    }
    return out;
}
// The build's filled bands (GlyphMapper.map_contour, through
// _dash_contour_page_cut; ARCH-4 option B task 5a): dash_contour_bands on
// the outer levels of lv (dash_contour_outer_levels), packed for the
// crossing -- every ring's x and y one after another (x, y), each ring's
// length (len), each band's ring count (rings; 0 for a band with no
// polygon) -- and the levels.
function dash_contour_bands_packed(S, lv) {
    const fl = dash_contour_outer_levels(lv, S.gz);
    const B = dash_contour_bands(S, fl);
    let nv = 0, nr = 0;
    for (const b of B.xs) if (b.length) for (const r of b[0]) { nv += r.length; nr++; }
    const x = new Float64Array(nv), y = new Float64Array(nv);
    const len = new Float64Array(nr), rings = new Float64Array(B.xs.length);
    let k = 0, j = 0;
    for (let i = 0; i < B.xs.length; i++) {
        if (!B.xs[i].length) continue;
        const rx = B.xs[i][0], ry = B.ys[i][0];
        rings[i] = rx.length;
        for (let t = 0; t < rx.length; t++) {
            x.set(rx[t], k); y.set(ry[t], k);
            k += rx[t].length;
            len[j++] = rx[t].length;
        }
    }
    return {x: x, y: y, len: len, rings: rings, levels: fl};
}
// The build's lines (GlyphMapper.map_contour's contourline and
// _contour_parts' boundary lines, through _dash_contour_page_cut):
// dash_contour_lines packed for the crossing -- every level's line (its
// runs joined by a NaN) one after another (x, y) and each one's length
// (len).
function dash_contour_lines_packed(S, levels) {
    const L = dash_contour_lines(S, levels);
    let nv = 0;
    for (const v of L.xs) nv += v.length;
    const x = new Float64Array(nv), y = new Float64Array(nv), len = new Float64Array(L.xs.length);
    let k = 0;
    for (let i = 0; i < L.xs.length; i++) {
        x.set(L.xs[i], k); y.set(L.ys[i], k);
        k += L.xs[i].length;
        len[i] = L.xs[i].length;
    }
    return {x: x, y: y, len: len};
}
// twoway's cuts over the kept rows' z range (WP-31 B4d): the twin of
// _dash_contour_cuts on the rule _dash_contour_cut_rule reads from the
// options -- {cuts, ticks}.  dash_natscale is the axis finish's.
function dash_contourline_legend(rec, cuts, cols, wids) {
  // _dash_contourline_legend_follow (WP-42 LT-22): contourline's level
  // legend keyed for the kept rows' cuts, highest first, from its pool.
  if (!rec || !rec.legend || !rec.pool) return;
  const pool = Array.from(rec.pool);
  const k = Math.min(cuts.length, pool.length);
  const labs = Array.from(rec.labs || []);
  for (let i = 0; i < k; i++) {
    const it = pool[i];
    const text = i < labs.length ? String(labs[i])
      : dash_fmt_text(Number(cuts[i]), rec.fmt || "%9.0g", null, rec.dp || "period", null);
    const lv = it.label;
    const cur = (lv && lv.value !== undefined) ? lv.value : lv;
    if (cur !== text) it.label = {value: text};
    const g = it.renderers[0].glyph;
    if (cols && cols.length) {
      const c = cols[Math.min(i, cols.length - 1)];
      if (g.line_color !== c) g.line_color = c;
    }
    if (wids && wids.length) {
      const w = Number(wids[Math.min(i, wids.length - 1)]);
      if (g.line_width !== w) g.line_width = w;
    }
  }
  rec.legend.items = pool.slice(0, k).reverse();
}
function dash_r_contour_cuts(rule, zmin, zmax, table) {
let kind, d, cuts, i, isrule, ticks, n, t, v;
kind = rule["kind"];
if (kind === "cuts") {
return [rule["cuts"].slice(), rule["cuts"].slice()];
}
if ((kind === "levels") && Number.isFinite(zmin) && Number.isFinite(zmax)) {
d = (zmax - zmin) / rule["n"];
cuts = [];
if (rule["minmax"] === true) {
cuts.push(zmin);
}
for (i = 1; i < rule["n"]; i += 1) {
cuts.push(zmin + i * d);
}
if (rule["minmax"] === true) {
cuts.push(zmax);
}
return [cuts, cuts.slice()];
}
isrule = true;
ticks = [];
if (kind === "ticks") {
ticks = rule["ticks"].slice();
isrule = rule["rule"] === true;
} else {
if (kind === "minmax") {
ticks = [zmin, zmax];
} else {
n = 5;
if ((kind === "count") || (kind === "levels")) {
n = rule["n"];
}
t = dash_count_ticks(zmin, zmax, n, table);
if (t !== null) {
for (v of t) {
ticks.push(v);
}
}
}
}
cuts = [];
if (isrule === true) {
for (i = 1; i < (ticks.length - 1); i += 1) {
cuts.push(ticks[i]);
}
} else {
cuts = ticks.slice();
}
if (cuts.length === 0) {
cuts.push(zmax);
}
return [cuts, ticks];
}
function dash_r_contour_fill_levels(cuts, ticks, zmin, zmax) {
let lo, hi, first, last, span, eps, out, c;
lo = zmin;
hi = zmax;
if ((ticks.length > 0) && Number.isFinite(ticks[0])) {
lo = ticks[0] < lo ? ticks[0] : lo;
}
if ((ticks.length > 0) && Number.isFinite(ticks[ticks.length - 1])) {
hi = ticks[ticks.length - 1] > hi ? ticks[ticks.length - 1] : hi;
}
first = cuts[0];
last = cuts[cuts.length - 1];
span = 1.0 > (Math.abs(last - first) > Math.abs(hi - lo) ? Math.abs(last - first) : Math.abs(hi - lo)) ? 1.0 : (Math.abs(last - first) > Math.abs(hi - lo) ? Math.abs(last - first) : Math.abs(hi - lo));
eps = 1e-09 * span;
if (lo >= (zmin < first ? zmin : first)) {
lo = (zmin < first ? zmin : first) - eps;
}
if (hi <= (zmax > last ? zmax : last)) {
hi = (zmax > last ? zmax : last) + eps;
}
out = [lo];
for (c of cuts) {
out.push(c);
}
out.push(hi);
return out;
}
function dash_r_mband_default_bands(n) {
if (n < 1) {
return 1;
}
return Math.floor((10 * Math.log10(n) < Math.sqrt(n) ? 10 * Math.log10(n) : Math.sqrt(n)) + 0.5) > (2 < n ? 2 : n) ? Math.floor((10 * Math.log10(n) < Math.sqrt(n) ? 10 * Math.log10(n) : Math.sqrt(n)) + 0.5) : (2 < n ? 2 : n);
}
function dash_r_lpoly_grid_n(n_all, user) {
let n;
if (n_all < 50) {
return n_all > 1 ? n_all : 1;
}
if ((user === null) || (user <= 1)) {
n = 50;
} else {
n = Math.trunc(user);
}
return (n_all < n ? n_all : n) > 1 ? (n_all < n ? n_all : n) : 1;
}
function dash_contour_cuts(rule, zmin, zmax) {
    // _dash_contour_cuts: dash_r_contour_cuts, as {cuts, ticks}.
    const r = dash_r_contour_cuts(rule, zmin, zmax, null);
    return {cuts: r[0], ticks: r[1]};
}
// [lo, cuts..., hi]: the twin of _dash_contour_fill_levels.
// The rows a by() panel's own sources hold (WP-31 D10): each source's
// longest column, summed; lens holds each source's column lengths.  The
// build's _dash_panel_source_rows calls it.
function dash_panel_rows(lens) {
    let rows = 0;
    for (const cl of lens) {
        let n = 0;
        for (const m of cl) {
            n = Math.max(n, m);
        }
        rows += n;
    }
    return rows;
}
// A by() panel is shown while its own sources hold a row, and hidden when
// a move leaves them none (WP-31 D10, D-36.i): dash_panels_visibility's
// rule, and the served app's _dash_panel_visibility's.
function dash_panel_visible(lens) {
    return dash_panel_rows(lens) > 0;
}
function dash_panels_visibility(pairs, sources, figs) {
    for (const p of pairs) {
        const f = figs[p[0]];
        if (!f) continue;
        const lens = [];
        for (const si of p[1]) {
            const s = sources[si];
            if (!s || !s.data) continue;
            const cl = [];
            for (const k of Object.keys(s.data)) {
                cl.push((s.data[k] || []).length);
            }
            lens.push(cl);
        }
        const vis = dash_panel_visible(lens);
        if (f.visible !== vis) f.visible = vis;
    }
}
// WP-31 B4d: a contour's colour key after a move -- the key cell's record
// (WP-42 CV-3: kb.src, kb.e) or its ContourColorBar (kb.levels) -- for
// bands cut at cuts: the cuts held inside the key's own two ends, which
// BokehJS sized it with, as many levels as bands plus one, the bands'
// colours fills (else the key's own), and, unless ticks is null, the
// ticks between the ends, labelled from labels ({tick: text}, a Map or
// an object), which stay otherwise.  The callback's contour branch hands
// it the rule's ticks; the served app's _dash_contour_bar_follow its
// redraw's, on stand-ins.
function dash_contour_key_follow(kb, cuts, ticks, labels, fills) {
    if (kb && kb.src && Array.isArray(kb.e) && typeof dash_cvar_keycell_update === "function") {
        // WP-42 CV-3: the key cell: a box a band between its two ends, in
        // the bands' colours, ticked between the ends.
        const e0 = Number(kb.e[0]), e1 = Number(kb.e[1]);
        const _lv = [e0].concat(cuts.map(c => Math.min(Math.max(c, e0), e1)), [e1]);
        const _bd = [];
        for (let i = 0; i + 1 < _lv.length; i++) _bd.push([_lv[i], _lv[i + 1]]);
        let _cl = Array.isArray(fills) ? fills.slice() : [];
        if (_cl.length !== _bd.length) {
            const _c0 = Array.from(kb.src.data.c || ["#808080"]);
            _cl = _bd.map((_b, i) => _c0[Math.min(i, _c0.length - 1)]);
        }
        let _kt = Array.from(kb.ticker.ticks || []).map(Number);
        let _kl = kb.axis.major_label_overrides;
        if (ticks !== null) {
            _kt = ticks.filter(t => t >= e0 && t <= e1);
            _kl = dash_contour_key_labels(labels, _kt);
        }
        dash_cvar_keycell_update(kb, e0, e1, _bd.map(b => (b[0] + b[1]) / 2), _cl, _kt, _kl, _bd);
    } else if (kb && kb.levels && kb.levels.length >= 2) {
        const e0 = kb.levels[0], e1 = kb.levels[kb.levels.length - 1];
        kb.levels = [e0].concat(cuts.map(c => Math.min(Math.max(c, e0), e1)), [e1]);
        // An outlined key (WP-37 TR-13a): one line per level.
        const _kl = kb.line_renderer;
        if (_kl && Array.isArray(_kl.tags) && _kl.tags.indexOf('dash_contour_keylines') >= 0 && _kl.data_source) {
            const _kn = kb.levels.length;
            _kl.data_source.data = {xs: Array.from({length: _kn}, () => []), ys: Array.from({length: _kn}, () => [])};
        }
        if (ticks !== null) {
            const _kt = ticks.filter(t => t >= e0 && t <= e1);
            if (kb.ticker) kb.ticker.ticks = _kt;
            kb.major_label_overrides = dash_contour_key_labels(labels, _kt);
        }
    }
}
// The labels ({tick: text}, a Map or an object keyed by the tick's text)
// of the ticks kt that have one, a Map in kt's order
// (dash_contour_key_follow).
function dash_contour_key_labels(labels, kt) {
    const out = new Map();
    for (const t of kt) {
        if (labels instanceof Map) {
            if (labels.has(t)) out.set(t, labels.get(t));
        } else if (labels && Object.prototype.hasOwnProperty.call(labels, String(t))) {
            out.set(t, labels[String(t)]);
        }
    }
    return out;
}
// DASH_FIT_HELPERS_END
// WP-31 C16: a recast histogram's or kdensity's own source, rebuilt from
// the recounted points (xs, ys) by the role GlyphMapper._tag_recast read
// off each column: x, y, the row index, or a constant base -- kept as it
// stands (the axis finish moves a base with the axis), or the build's
// value when the column's length changes.
function dash_recast_data(cols, xs, ys, prev) {
    const out = {};
    for (const k of Object.keys(cols)) {
        const role = cols[k];
        const old = prev ? prev[k] : null;
        if (role === 'x') out[k] = xs.slice();
        else if (role === 'y') out[k] = ys.slice();
        else if (role === 'index') out[k] = xs.map((_v, i) => i);
        else if (old && old.length === xs.length) out[k] = Array.from(old);
        else out[k] = xs.map(() => role[1]);
    }
    return out;
}
// A column in its Stata units under a date kind k (a value with no
// Stata date is NaN); the column itself without one.  Hoisted from the
// contour branch (WP-41 BY-28), which and dash_contour_kept_zrange use.
function dash_stata_units(col, k) {
    return k ? col.map(v => {
        const u = (typeof v === "number" && isFinite(v)) ? dash_stata_value_of(v, k) : null;
        return u === null ? NaN : u; }) : col;
}
// WP-41 BY-28: the z range a contour layer cuts over -- z's least and
// greatest over the rows whose x, y and z are all finite, each read in
// its Stata units (xk, yk, zk: a date's kind, dash_stata_units; a value
// with no Stata date is dropped, as the surface drops it) -- or null when
// no row has all three.  The first draw's _dash_contour_zrange_of calls
// it (GlyphMapper.map_contour's rows), as dash_contour_kept_zrange and
// the contour branch do after a move.
function dash_contour_zrange(cx, cy, cz, xk, yk, zk) {
    const ux = dash_stata_units(cx, xk), uy = dash_stata_units(cy, yk);
    const uz = dash_stata_units(cz, zk);
    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < uz.length; i++) {
        if (!Number.isFinite(ux[i]) || !Number.isFinite(uy[i]) || !Number.isFinite(uz[i])) continue;
        if (uz[i] < lo) lo = uz[i];
        if (uz[i] > hi) hi = uz[i];
    }
    return lo <= hi ? [lo, hi] : null;
}
// The z range of a contour config's kept rows (dash_contour_zrange).
function dash_contour_kept_zrange(ac) {
    const d = dash_data_for(ac.use);
    let keep = null;
    if (ac.member_ids) {
        const m = new Set(ac.member_ids), rid = d[ROW_ID] || [];
        keep = [];
        for (let i = 0; i < rid.length; i++) if (m.has(rid[i])) keep.push(i);
    }
    const pick = (c) => (keep === null || !c) ? c : keep.map(i => c[i]);
    const cx = pick(d[ac.xvar]), cy = pick(d[ac.yvar]), cz0 = pick(d[ac.zvar]);
    if (!cx || !cy || !cz0) return null;
    return dash_contour_zrange(cx, cy, cz0, ac.xdatekind, ac.ydatekind,
                               ac.zdatekind);
}
// Under by() twoway cuts every panel at its first panel's cuts: per
// zshare, the range r of the entry ({zshare, zpanel, r}, in order) with
// the lowest zpanel keeping rows (r not null), the first on a tie.  The
// served app's _dash_by_first_zranges calls it.
function dash_contour_zfirst_of(entries) {
    const best = {};
    for (const e of entries) {
        if (e.r === null) continue;
        const b = best[e.zshare];
        if (b === undefined || e.zpanel < b.p) best[e.zshare] = {p: e.zpanel, r: e.r};
    }
    const out = {};
    for (const k of Object.keys(best)) out[k] = best[k].r;
    return out;
}
// dash_contour_zfirst_of over the contour configs' kept ranges.
function dash_contour_zfirst(configs) {
    const entries = [];
    for (const ac of configs) {
        if (!ac || !ac.zshare || (ac.type !== 'contour' && ac.type !== 'contourline')) continue;
        entries.push({zshare: ac.zshare, zpanel: ac.zpanel,
                      r: dash_contour_kept_zrange(ac)});
    }
    return dash_contour_zfirst_of(entries);
}
// agg_sources is a Bokeh model list (plain JS object references).
// agg_configs is parsed from the JSON string arg.
const agg_configs = JSON.parse(agg_configs_json);
const _dash_zfirst = dash_contour_zfirst(agg_configs);
// lpolyci's fit, made once per config for its line and its band
// (WP-31 F1e, D-22.a); one per callback run.
const _dash_lpci_cache = new Map();
// WP-31 C11b: per conditional mark (ac.mark, c.cond), whether this run
// kept a layer's build because its rule of thumb was an exact global fit.
const _dash_unrefit = {};
for (let ai = 0; ai < agg_configs.length; ai++) {
    const ac  = agg_configs[ai];
    const src = agg_sources[ai];
    if (!src) continue;

    // Pull filtered values for this aggregate variable, masked by exactly
    // the filters that apply to it (ac.use, GAPS2 E2) -- not necessarily
    // every widget.  A layer drawn from a subset of the rows -- a by()
    // panel, a graph or a plot with its own if/in -- counts its own rows
    // only (ac.member_ids, absent when the layer drew every row): this
    // counted every row the filters kept, so each panel took the others'
    // rows as well.
    const _ac_data = dash_data_for(ac.use);
    let _keep = null;
    if (ac.member_ids) {
        const _m = new Set(ac.member_ids);
        const _rid = _ac_data[ROW_ID] || [];
        _keep = [];
        for (let i = 0; i < _rid.length; i++) if (_m.has(_rid[i])) _keep.push(i);
    }
    const _pick = (c) => (_keep === null || !c) ? c : _keep.map(i => c[i]);
    if (ac.type === 'shapes') {
        // WP-52 SE-5: a graph family's shapes are counted again over the
        // kept rows by the function the build ran, dash_agg_shapes, with
        // the build's categories kept in their places (ac.keep); the
        // layer is marked only when a fresh graph of these rows would
        // show other categories or another order (axis.stale).
        const _sfr = {};
        for (const c of ac.cols) _sfr[c] = _pick(_ac_data[c]) || [];
        const _sh = dash_agg_shapes(_sfr, Object.assign({}, ac.spec,
            {keep: ac.keep, rows: null}));
        // A box layer's second source holds its outside values (D105).
        src.data = ac.table === 'outside' ? _sh.outside : _sh.shapes;
        if (ac.table !== 'outside' && ac.mark !== undefined && ac.mark !== null) _dash_unrefit[ac.mark] = _sh.axis.stale;
        continue;
    }
    if (ac.type === 'cmd') {
        // WP-54 TR-54.6 (D113): a command form's columns are counted
        // again over the kept rows by the function the build ran.
        const _cfr = {};
        for (const c of ac.cols) _cfr[c] = _pick(_ac_data[c]) || [];
        const _cd = dash_cmd_data(ac.key, _cfr, Object.assign({}, ac.spec, {rows: null}));
        // The columns the layer's glyphs read beside the function's own
        // (a dropline's base, a band's outline): a copy of one of the
        // function's or one value, as the build found them (ac.derive).
        if (ac.derive) {
            const _cn = ((Object.values(_cd)[0]) || []).length;
            for (const c of Object.keys(ac.derive)) {
                const dv = ac.derive[c];
                _cd[c] = dv[0] === "col" ? (_cd[dv[1]] || []).slice() : new Array(_cn).fill(dv[1]);
            }
        }
        src.data = _cd;
        continue;
    }
    // Two shapes (WP-31 F1, D-10.b): a histogram or a density reads one
    // variable (ac.varname) into vals/wts below; a fit layer reads x, y
    // and a weight jointly (ac.xvar, ac.yvar, ac.wvar) into fx/fy/fw, and
    // its vals stay empty.
    let fx = null, fy = null, fw = null;
    if (!ac.varname) {
        if (!(ac.xvar && ac.yvar)) continue;
        const _fr = dash_fit_rows(ac, _ac_data, _pick);
        // WP-32: the x range the fit evaluates over, drawn or not, for the
        // axis finish (dash_axis_compute reads it through the axis plan).
        if (typeof ac.evalext === "number" && typeof fit_extents !== "undefined"
                && fit_extents && fit_extents[ac.evalext]) {
            let _elo = Infinity, _ehi = -Infinity;
            const _ex = (_fr === null) ? [] : _fr.x;
            const _ey = (_fr === null) ? [] : _fr.y;
            for (let i = 0; i < _ex.length; i++) {
                if (Number.isFinite(_ex[i]) && Number.isFinite(_ey[i])) {
                    _elo = Math.min(_elo, _ex[i]); _ehi = Math.max(_ehi, _ex[i]);
                }
            }
            fit_extents[ac.evalext].data = {v: _elo <= _ehi ? [_elo, _ehi] : []};
            fit_extents[ac.evalext].change.emit();
        }
        if (_fr === null) continue;
        fx = _fr.x; fy = _fr.y; fw = _fr.w;
    }
    const raw_col = ac.varname ? _pick(_ac_data[ac.varname]) : [];
    if (!raw_col) continue;
    // A weighted layer ([fweight] on a histogram, [aweight]/[fweight] on a
    // kdensity) names its weight column in ac.wvar: the values and the
    // weights are then kept as PAIRS, a row surviving only when both are
    // finite and the weight is positive -- the same joint drop the Python
    // mapper applies.  An unweighted layer carries no wvar and keeps the
    // original filter (dash_agg_rows).
    const _kept = dash_agg_rows(ac, raw_col,
        (ac.wvar && _ac_data[ac.wvar]) ? _pick(_ac_data[ac.wvar]) : null);
    const vals = _kept.vals, wts = _kept.wts;

    // WP-31 C16: a recast layer's source as it stood (its base columns).
    const _prev = ac.recast_cols ? src.data : null;
    if (ac.type === 'histogram' && ac.rebin === true && vals.length) {
        // WP-31 H6: twoway's grid over the kept rows (dash_hist_grid, as
        // GlyphMapper._histogram_grid draws it first), under width(),
        // start(), bin() and discrete as the build read them.  Written
        // into this run's parsed config, which the branch below reads.
        const _g = dash_hist_grid(vals, wts, ac.discrete, ac.grid_width,
                                  ac.grid_start, ac.grid_bin);
        ac.start = _g.start; ac.width = _g.width; ac.bin = _g.bin; ac.bin_edges = _g.edges;
    }
    if (ac.type === 'histogram') {
        const edges = ac.bin_edges;
        const n_bins = edges.length - 1;
        // WP-31 H1 (A28): a source carrying its bins' member rows
        // (__dash_bin_rows, S51) has them recomputed for the kept rows.
        const _bin_rows = !!(src.data && src.data.@@DASH_RP@@_bin_rows !== undefined);
        const _bin_rows_of = () => dash_hist_bin_rows(ac, raw_col,
            _pick(_ac_data[ROW_ID]), (ac.wvar && _ac_data[ac.wvar]) ? _pick(_ac_data[ac.wvar]) : null, n_bins);
        // gap() and baroffset() (WP-31 C5, S12's keys): each bar is
        // width * (100 - gap)/100 wide, centred on its bin moved by
        // baroffset bar widths.  Without them the bars are the edges.
        const _gap = ac.gap || 0, _off = ac.baroffset || 0;
        let _hl = edges.slice(0, n_bins), _hr = edges.slice(1);
        // WP-32: mwidth draws each bar a marker wide at its bin's start, as
        // wide as barwidth() or the (rebinned) bin width (ac.mwidth_k, the
        // pixels a unit); the bars have no data width.
        const _mw = (typeof ac.mwidth_k === 'number' || typeof ac.mwidth_px === 'number');
        const _mw_px = () => new Array(n_bins).fill(typeof ac.mwidth_px === 'number' ? ac.mwidth_px : (n_bins > 0 ? (edges[1] - edges[0]) * ac.mwidth_k : 0));
        if (_gap || _off) {
            _hl = []; _hr = [];
            for (let k = 0; k < n_bins; k++) {
                const w = edges[k + 1] - edges[k], bw = w * (100 - _gap) / 100;
                const c = (edges[k] + edges[k + 1]) / 2 + _off * bw;
                _hl.push(c - bw / 2); _hr.push(c + bw / 2);
            }
        }
        // WP-34 AX-4: the bin midpoints (the axis's tick input) and the
        // scale's span, each midpoint plus or minus half a bar and
        // |baroffset| bars (GlyphMapper.map_histogram), over the kept grid.
        const _hmid = !_mw && !!(src.data && src.data.@@DASH_RP@@_mid !== undefined);
        const _hspan = (d) => {
            if (!_hmid) return d;
            const mids = [], slo = [], shi = [];
            for (let k = 0; k < n_bins; k++) {
                const m = (edges[k] + edges[k + 1]) / 2;
                const pad = (edges[k + 1] - edges[k]) * (100 - _gap) / 100 * (0.5 + Math.abs(_off));
                mids.push(m); slo.push(m - pad); shi.push(m + pad);
            }
            d.@@DASH_RP@@_mid = mids; d.@@DASH_RP@@_span_lo = slo; d.@@DASH_RP@@_span_hi = shi;
            return d;
        };
        // WP-29 P0.8: a date is counted on the full unit grid (ac.bin bars
        // from ac.start) and the kept run of bars from ac.bin_first is
        // drawn; densities divide by the bar's width in units.  A config
        // without these fields counts and draws bin_edges as before.
        const uedges = ac.unit_edges || edges;
        const first = ac.bin_first || 0;
        const n_grid = ac.bin || n_bins;
        // Bar HEIGHTS must be rescaled for the surviving rows -- a density
        // histogram of a filtered subset still has to integrate to 1.  The
        // bin BOUNDARIES deliberately stay put: a grid that moves as you drag
        // a filter is far more confusing than one that does not, and with
        // start()/width() now explicit the grid is the user's choice.
        const dash_scale = function (all_counts) {
            let total = 0;
            for (const c of all_counts) total += c;
            const counts = all_counts.slice(first, first + n_bins);
            if (total <= 0) return counts;
            const mode = ac.ymode || 'density';
            if (mode === 'frequency') return counts;
            if (mode === 'fraction')  return counts.map(c => c / total);
            if (mode === 'percent')   return counts.map(c => 100 * c / total);
            return counts.map((c, i) => {
                const w = uedges[i + 1] - uedges[i];
                return c / (total * (w || 1));
            });
        };
        if (vals.length === 0) {
            // No rows pass the filter — clear histogram to zero rather than
            // leaving stale bars from the previous data visible.
            src.data = _hspan({
                top:   new Array(n_bins).fill(0),
                left:  _hl,
                right: _mw ? _hl.slice() : _hr,
            });
            if (_mw) src.data.@@DASH_RP@@_mw = _mw_px();
            if (ac.recast_cols) {
                // WP-31 C16: the recast layer's midpoints and heights.
                const _mx = [];
                for (let b = 0; b < n_bins; b++) _mx.push((edges[b] + edges[b + 1]) / 2);
                src.data = dash_recast_data(ac.recast_cols, _mx, new Array(n_bins).fill(0), _prev);
            }
            if (_bin_rows) src.data.@@DASH_RP@@_bin_rows = _bin_rows_of();
            src.change.emit();
            continue;
        }
        // twoway__histogram_gen.ado:200-203, the count the build draws
        // first with (dash_hist_counts; GlyphMapper._histogram_counts,
        // WP-28 C2): every value is bar floor((v - start)/width), an index
        // below 0 folded into bar 0 and one at or past the last edge
        // folded into the last bar -- for the discrete grid and the
        // continuous one alike.  ac.start/ac.width/ac.bin are the SAME
        // numbers Python counted with, so this never rebuilds a width from
        // bin_edges (an edges-derived width can differ from ac.width by an
        // ULP and move a value across a bar).  The page never generates a
        // config with a non-positive width; every count stays 0 there.
        const counts = dash_hist_counts(vals, wts, ac.start, ac.width, n_grid);
        src.data = _hspan({
            top:   dash_scale(counts),
            left:  _hl,
            right: _mw ? _hl.slice() : _hr,
        });
        if (_mw) src.data.@@DASH_RP@@_mw = _mw_px();
        if (ac.recast_cols) {
            // WP-31 C16: midpoints and heights, as the recast target
            // reads them (map_histogram's recast source).
            const _mx = [];
            for (let b = 0; b < n_bins; b++) _mx.push((edges[b] + edges[b + 1]) / 2);
            src.data = dash_recast_data(ac.recast_cols, _mx, src.data.top, _prev);
        }
        if (_bin_rows) src.data.@@DASH_RP@@_bin_rows = _bin_rows_of();
        src.change.emit();

    } else if (ac.type === 'kdensity') {
        const n = vals.length;
        if (n < 2) {
            // Fewer than 2 data points — clear kdensity curve rather than
            // leaving the previous curve visible as stale data.
            src.data = { x: [], y: [] };
            if (ac.recast_cols) src.data = dash_recast_data(ac.recast_cols, [], [], null);
            src.change.emit();
            continue;
        }
        // DASH_KDE_RULE: silverman-0.9-min-sd-iqr/1.349
        // The bandwidth is dash_kde_bandwidth's, the rule the build draws
        // first with (_stata_kde_bandwidth; [R] kdensity: w = 0.9 * m *
        // n^(-1/5), m = min(sd, IQR/1.349)).  When the two were written
        // twice and disagreed, touching any filter moved the curve even
        // though no rows had been removed.
        // A weighted layer: the weights paired with vals (see the top of
        // the loop).  The bandwidth then uses the weighted sd and Stata's
        // weighted percentiles with N = the weight total for an fweight
        // and the row count for an aweight (kdensity.ado:184-201), and the
        // density is sum w K / (sum w * h).  `wts' exists only when ac.wvar
        // does.
        const wv = ac.wvar ? wts : null;
        let h;
        if (ac.bw_fixed !== null && ac.bw_fixed !== undefined) {
            h = ac.bw_fixed;          // explicit bwidth() stays fixed
        } else {
            h = dash_kde_bandwidth(vals, wv, ac.wtype);
            if (h === null) {
                src.data = { x: [], y: [] };
                src.change.emit();
                continue;
            }
        }
        // Every surviving value equal: the rule's bandwidth is 0, and
        // twoway draws its grid at a density of 0 (map_kdensity, EC-05,
        // WP-32), where the page cleared the curve.
        const _hzero = !(h > 0);
        if (_hzero) h = 0;
        let xs = ac.x_grid;
        if (ac.regrid === true && ac.n >= 1) {
            // WP-31 H6: the kept rows' grid (map_kdensity's, dash_linspace).
            let glo = Infinity, ghi = -Infinity;
            for (const v of vals) { if (v < glo) glo = v; if (v > ghi) ghi = v; }
            if (ac.boundary) { glo -= h; ghi += h; }
            xs = dash_linspace(glo, ghi, Math.floor(ac.n));
            // WP-47 basic:PT-11: omitanymiss draws the grid's first
            // points (_dash_kde_omit_keep).
            if (typeof ac.keep_first === 'number') xs = xs.slice(0, ac.keep_first);
        }
        // WP-29 P0.8: evaluated at the unit grid, drawn at x_grid.
        const xe = ac.x_eval || xs;
        const ys = dash_kde_density(vals, xe, h, ac.kernel, wv);
        // area() (WP-31 C5, S12's key) scales the density; 1 without it.
        // A command form's curve over bars of counts (WP-54 TR-54.7):
        // the area is the kept rows' count -- their weights' sum -- times
        // ac.area_n, the bin width.
        let _area = (ac.area === undefined || ac.area === null) ? 1 : ac.area;
        if (typeof ac.area_n === "number") {
            let _an = n;
            if (wv) { _an = 0; for (const _w of wv) _an += _w; }
            _area = ac.area_n * _an;
        }
        if (_area !== 1) for (let i = 0; i < ys.length; i++) ys[i] *= _area;
        src.data = { x: xs, y: ys };
        // WP-31 C16: a recast curve's own source takes the grid and the
        // density by its columns' roles.
        if (ac.recast_cols) src.data = dash_recast_data(ac.recast_cols, xs, ys, _prev);
        // A stepped curve stays stepped (WP-30 P1.8a).
        if (ac.join) {
            src.data = dash_join_rebuild(src.data,
                {x: "x", y: "y", style: ac.join.style, cmiss: "y"}, null);
        }
        src.change.emit();
    } else if (ac.type === 'lfit') {
        // WP-31 F1a: map_lfit on the kept rows -- fewer than two draw
        // nothing; else dash_lfit_line (an x with no spread is the
        // (weighted) mean of y; else least squares on [1, x - mean]), on
        // _fit_grid's points.
        const n = fx.length;
        if (n < 2) { dash_fit_write(src, ac, [], [], null); continue; }
        const xg = dash_fit_grid(fx, ac.n, ac.range, ac.atobs);
        const yg = dash_lfit_line(fx, fy, fw, ac.wtype, xg);
        if (yg === null) { dash_fit_write(src, ac, [], [], null); continue; }
        dash_fit_write(src, ac, xg, yg, null);
    } else if (ac.type === 'qfit') {
        // WP-31 F1a: map_qfit on the kept rows (_qfit_design, _dash_wls).
        const n = fx.length;
        if (n < 2) { dash_fit_write(src, ac, [], [], null); continue; }
        const xg = dash_fit_grid(fx, ac.n, ac.range, ac.atobs);
        const d = dash_qfit_design(fx, xg);
        const fit = dash_wls(d.X, fy, fw, ac.wtype);
        if (fit === null) { dash_fit_write(src, ac, [], [], null); continue; }
        const yg = d.Xg.map(r => {
            let s = 0;
            for (let j = 0; j < r.length; j++) s += r[j] * fit.beta[j];
            return s;
        });
        dash_fit_write(src, ac, xg, yg, null);
    } else if (ac.type === 'lowess') {
        // WP-31 F1c: map_lowess on the kept rows -- fewer than three, or
        // an x range under 1e-30, draw nothing; above ac.max_ops window
        // operations the line is left empty (D-16.e); else dash_lowess,
        // then adjust and logit as lowess.ado's ADJ_LOGIT, the finite
        // values drawn.
        const n = fx.length;
        let lo = Infinity, hi = -Infinity;
        for (const v of fx) { if (v < lo) lo = v; if (v > hi) hi = v; }
        if (n < 3 || !(hi - lo >= 1e-30)) { dash_fit_write(src, ac, [], [], null); continue; }
        const bw = (ac.bwidth > 0 && ac.bwidth < 1) ? ac.bwidth : 0.8;
        const k = Math.trunc((n * bw - 0.5) / 2);
        if (n * (2 * k + 1) > ac.max_ops) {
            dash_fit_write(src, ac, [], [], null);
            src._dash_capped = true;
            continue;
        }
        const sm = dash_lowess(fx, fy, bw, !!ac.mean, !!ac.noweight);
        let ys = sm.ys;
        if (ac.adjust) {
            // mean(y) over every observation is fixed at build
            // (ac.y_all_mean); with none, the kept rows' y, as Python
            // falls back to the sample's.
            const mean = (v) => { let s = 0, c = 0; for (const e of v) if (isFinite(e)) { s += e; c++; } return c ? s / c : NaN; };
            const ms = mean(ys);
            const my = (ac.y_all_mean === null || ac.y_all_mean === undefined)
                ? mean(fy) : ac.y_all_mean;
            ys = (isFinite(ms) && ms !== 0) ? ys.map(v => v * (my / ms)) : ys.map(() => NaN);
        }
        if (ac.logit) {
            const inv = 1 / ys.length;
            ys = ys.map(v => {
                let s = isNaN(v) ? 1 - inv : v;
                if (s < 0.0001) s = inv;
                if (s > 1 - 0.0001) s = 1 - inv;
                return Math.log(s / (1 - s));
            });
        }
        const kx = [], ky = [];
        for (let i = 0; i < ys.length; i++) if (isFinite(ys[i])) { kx.push(sm.xs[i]); ky.push(ys[i]); }
        // cmissing(n): a kept row with an x and no y breaks the line
        // there, as map_lowess inserts it (WP-31 H1, DECISIONS D16).
        const _lb = dash_insert_breaks(kx, [ky], ac.keepmissing ? dash_lw_gap_x(ac, _ac_data, _pick) : []);
        dash_fit_write(src, ac, _lb.xs, _lb.cols[0], null);
    } else if (ac.type === 'lfitci' || ac.type === 'qfitci') {
        // WP-31 F1b: map_lfitci and map_qfitci on the kept rows -- regress
        // on [1, x - mean(x)] or _qfit_design's design, predict stdp, stdf
        // or stdr (ac.std, "none" where twoway refuses it) on the grid,
        // the band at invttail(df, (1 - level/100)/2) as _dash_ci_t: NaN
        // (no band, the line alone) with df < 1 or a level at or past 100.
        // Fewer than two rows draw nothing.  dash_fit_write keeps a row
        // whose limits are NaN, as the build's columns hold them.
        const n = fx.length;
        if (n < 2) { dash_fit_write(src, ac, [], [], [[], []]); continue; }
        const xg = dash_fit_grid(fx, ac.n, ac.range, ac.atobs);
        let X, Xg;
        if (ac.type === 'lfitci') {
            let mu = 0;
            for (const v of fx) mu += v;
            mu /= n;
            X = fx.map(v => [1, v - mu]);
            Xg = xg.map(v => [1, v - mu]);
        } else {
            const d = dash_qfit_design(fx, xg);
            X = d.X; Xg = d.Xg;
        }
        const fit = dash_wls(X, fy, fw, ac.wtype);
        if (fit === null) { dash_fit_write(src, ac, [], [], [[], []]); continue; }
        const yg = Xg.map(r => {
            let s = 0;
            for (let j = 0; j < r.length; j++) s += r[j] * fit.beta[j];
            return s;
        });
        const se = dash_fitci_se(Xg, fit, ac.std);
        const t = dash_ci_t(ac.level, fit.df);
        dash_fit_write(src, ac, xg, yg, [yg.map((v, i) => v - t * se[i]),
                                         yg.map((v, i) => v + t * se[i])]);
    } else if (ac.type === 'lpoly') {
        // WP-31 F1d: map_lpoly on the kept rows -- fewer than two draw
        // nothing; the grid of _lpoly_grid_plan on _N fixed at build; the
        // bandwidth given, or the rule of thumb from the kept rows; where
        // that is missing, y = 0 at every grid point, as twoway draws it;
        // else the local fits, a grid point with fewer than two weighted
        // rows missing: left out, or kept as a break under cmissing(n).
        const n = fx.length;
        // WP-31 C11b: the build's smooth, kept for a move whose rule of
        // thumb is an exact global fit.
        if (src._dash_built === undefined) src._dash_built = src.data;
        if (ac.mark !== undefined && ac.mark !== null) _dash_unrefit[ac.mark] = false;
        if (n < 2) { dash_fit_write(src, ac, [], [], null); continue; }
        const lw = dash_lpoly_weights(fw, ac.wtype);
        const ng = dash_lpoly_grid_n(ac.n_dataset, ac.n_user);
        const _rt = {};
        const h = (ac.bwidth !== null && ac.bwidth !== undefined)
            ? ac.bwidth : dash_lpoly_rot(fx, fy, lw, ac.degree, ac.kernel, _rt);
        if (_rt.exact) {
            // Stata's bandwidth is its round-off here: the build's smooth
            // stays and the stale cue marks the layer (c.cond).
            src.data = src._dash_built;
            src.change.emit();
            if (ac.mark !== undefined && ac.mark !== null) _dash_unrefit[ac.mark] = true;
            continue;
        }
        let lo = Infinity, hi = -Infinity;
        for (const v of fx) { if (v < lo) lo = v; if (v > hi) hi = v; }
        const xg = dash_linspace(lo, hi, ng);
        const yg = isFinite(h)
            ? dash_lpoly_fit(fx, fy, h, ac.degree, ac.kernel, lw, xg)
            : xg.map(() => 0);
        const kx = [], ky = [];
        for (let i = 0; i < xg.length; i++) {
            if (ac.keepmissing || isFinite(yg[i])) { kx.push(xg[i]); ky.push(yg[i]); }
        }
        dash_fit_write(src, ac, kx, ky, null);
    } else if (ac.type === 'lpolyci') {
        // WP-31 F1e: map_lpolyci on the kept rows -- fewer than two draw
        // nothing; the bandwidth given or the rule of thumb, the pilot
        // width given or 1.5 times the rule of thumb (even with bwidth());
        // where h is missing the line is y = 0 and there is no band; else
        // lpoly's smooth and [R] lpoly eq. 4's band, smooth -/+
        // invnormal(.5(1 - level/100) + level/100) se.  The line and the
        // band are two tagged renderers (ac.role); the fit is made once
        // per config and served to both from _dash_lpci_cache (D-22.a).
        if (src._dash_built === undefined) src._dash_built = src.data;
        const key = JSON.stringify(Object.assign({}, ac, {role: null}));
        let R = _dash_lpci_cache.get(key);
        if (!R) {
            R = {lx: [], ly: [], bx: [], by: [], bl: [], bu: [], unrefit: false};
            const n = fx.length;
            if (n >= 2) {
                const lw = dash_lpoly_weights(fw, ac.wtype);
                const ng = dash_lpoly_grid_n(ac.n_dataset, ac.n_user);
                const given = (v) => v !== null && v !== undefined;
                const _rt = {};
                const rot = (given(ac.bwidth) && given(ac.pwidth)) ? NaN
                    : dash_lpoly_rot(fx, fy, lw, ac.degree, ac.kernel, _rt);
                // WP-31 C11b: an exact global fit keeps the build (marked).
                R.unrefit = !!_rt.exact;
                const h = given(ac.bwidth) ? ac.bwidth : rot;
                const hp = given(ac.pwidth) ? ac.pwidth : 1.5 * rot;
                let lo = Infinity, hi = -Infinity;
                for (const v of fx) { if (v < lo) lo = v; if (v > hi) hi = v; }
                const xg = dash_linspace(lo, hi, ng);
                if (R.unrefit) {
                    // the build's line and band are restored below
                } else if (!isFinite(h)) {
                    R.lx = xg; R.ly = xg.map(() => 0);
                } else {
                    const yg = dash_lpoly_fit(fx, fy, h, ac.degree, ac.kernel, lw, xg);
                    const se = dash_lpoly_se(fx, fy, xg, h, hp, ac.degree, ac.kernel, lw, ac.lpvar);
                    const z = dash_invnormal(0.5 * (1 - ac.level / 100) + ac.level / 100);
                    for (let i = 0; i < xg.length; i++) {
                        const l = yg[i] - z * se[i], u = yg[i] + z * se[i];
                        const valid = isFinite(yg[i]);
                        const banded = valid && isFinite(se[i]) && isFinite(l) && isFinite(u);
                        // cmissing(n) keeps every grid point, so both break;
                        // omitanymiss draws the line at the band's points.
                        if (ac.keepmissing || (ac.omitanymiss ? banded : valid)) { R.lx.push(xg[i]); R.ly.push(yg[i]); }
                        if (ac.keepmissing || banded) {
                            R.bx.push(xg[i]); R.by.push(yg[i]); R.bl.push(l); R.bu.push(u);
                        }
                    }
                }
            }
            _dash_lpci_cache.set(key, R);
        }
        if (ac.mark !== undefined && ac.mark !== null) _dash_unrefit[ac.mark] = R.unrefit;
        if (R.unrefit) {
            src.data = src._dash_built;
            src.change.emit();
        } else if (ac.role === 'band') {
            dash_fit_write(src, Object.assign({}, ac, {join: null}), R.bx, R.by, [R.bl, R.bu]);
            if (ac.keepmissing) dash_fill_split_n(src, ac.cols[0], [ac.cols[2], ac.cols[3], ac.cols[1]], ac.cols[2]);
        } else {
            dash_fit_write(src, Object.assign({}, ac, {cols: ac.cols.slice(0, 2)}), R.lx, R.ly, null);
        }
    } else if (ac.type === 'mband' || ac.type === 'mspline') {
        // WP-31 F1f: the cross medians of the kept rows (mband), and the
        // natural cubic spline through them at n_between points strictly
        // between each pair of knots plus the knots (mspline; the knots
        // alone when fewer than three).  The band count and range read
        // every kept row with y or x (C6b); a default count follows them
        // (D-25.a).  No complete row draws nothing.
        const smp = dash_mband_sample(ac, _ac_data, _pick);
        let B = (ac.bands === null || ac.bands === undefined)
            ? dash_r_mband_default_bands(smp.n) : ac.bands;
        B = Math.max(1, Math.min(Math.trunc(B), ac.max_bands || 1000));
        const cm = dash_cross_medians(fx, fy, B, smp.lo, smp.hi);
        if (ac.type === 'mband' || cm.kx.length < 3) {
            dash_fit_write(src, ac, cm.kx, cm.ky, null);
            continue;
        }
        const nb = Math.max(1, Math.min(300, Math.trunc(ac.n_between || 10)));
        const xg = dash_mspline_grid(cm.kx, nb);
        dash_fit_write(src, ac, xg, dash_natural_cubic_spline(cm.kx, cm.ky, xg), null);
    } else if (ac.type === 'fpfit' || ac.type === 'fpfitci') {
        // WP-31 F1g: map_fpfit and map_fpfitci on the kept rows -- fewer
        // than two rows, a constant y or one distinct x draw nothing; else
        // fracpoly's degree-2 search (dash_fp_fit) predicted at the
        // distinct kept x (dash_fp_grid) or, weighted, at the plot grid of
        // every kept row with x and y (dash_fp_plot_grid, D-28.c); fpfitci
        // adds the stdp band at invttail(df, (1 - level/100)/2), missing
        // with df < 1.  A point whose prediction is missing is left out;
        // cmissing(n) (ac.keepmissing) puts a missing point at each x with
        // no y (WP-31 C6), and the band's own source (ac.split) is split
        // there as _dash_fill_split splits it.
        const isci = ac.type === 'fpfitci';
        const none = isci ? [[], []] : null;
        const fit = (fx.length >= 2) ? dash_fp_fit(fx, fy, fw, ac.wtype, ac.powers) : null;
        if (fit === null) { dash_fit_write(src, ac, [], [], none); continue; }
        let xg;
        if (ac.wvar) {
            const all = dash_fit_rows(Object.assign({}, ac, {wvar: null}), _ac_data, _pick);
            xg = all ? dash_fp_plot_grid(all.x, all.y, fx, fy, ac.max_grid)
                     : dash_fp_grid(fx, ac.max_grid);
        } else {
            xg = dash_fp_grid(fx, ac.max_grid);
        }
        const Xg = dash_fp_design(xg.map(v => (v + fit.shift) / fit.scale), fit.p1, fit.p2);
        const yg = Xg.map(r => r[0] * fit.beta[0] + r[1] * fit.beta[1] + r[2] * fit.beta[2]);
        let lo = null, hi = null;
        if (isci) {
            const se = dash_fitci_se(Xg, fit, "stdp");
            const t = dash_ci_t(ac.level, fit.df);
            lo = yg.map((v, i) => v - t * se[i]);
            hi = yg.map((v, i) => v + t * se[i]);
        }
        const kx = [], kc = isci ? [[], [], []] : [[]];
        for (let i = 0; i < xg.length; i++) {
            if (isNaN(yg[i])) continue;
            kx.push(xg[i]); kc[0].push(yg[i]);
            if (isci) { kc[1].push(lo[i]); kc[2].push(hi[i]); }
        }
        const B = dash_insert_breaks(kx, kc, ac.keepmissing ? dash_fp_gap_x(ac, _ac_data, _pick) : []);
        if (ac.split) {
            dash_fit_write(src, Object.assign({}, ac, {join: null}), B.xs, B.cols[0], B.cols.slice(1));
            dash_fill_split_n(src, ac.cols[0], [ac.cols[2], ac.cols[3], ac.cols[1]], ac.cols[2]);
        } else {
            dash_fit_write(src, ac, B.xs, B.cols[0], isci ? B.cols.slice(1) : null);
        }
    } else if (ac.type === 'contour' || ac.type === 'contourline') {
        // WP-31 B4c: twoway's surface of the kept rows' (x, y, z), cut
        // into the layer's one source: contour's bands (ac.part "fill")
        // or contourline's lines ("line").  WP-31 B4d: cut where twoway's
        // rule (ac.rule) cuts the kept rows' z range, the bands or lines
        // styled for their count (ac.styles) and the colour key
        // (contour_keys[ac.key]) given the new cuts and ticks.  A layer
        // above the cap is never registered: it keeps its build and the
        // stale cue (D4).
        const _cx = _pick(_ac_data[ac.xvar]), _cy = _pick(_ac_data[ac.yvar]), _cz = _pick(_ac_data[ac.zvar]);
        if (!_cx || !_cy || !_cz) continue;
        // A date is fitted in its Stata units (ac.xdatekind, as
        // dash_fit_rows reads it) and its grid drawn on its axis
        // (ac.xaxiskind); a value with no Stata date is dropped.
        const _su = dash_stata_units;
        const _zu = _su(_cz, ac.zdatekind);
        // WP-37 TR-13 (D-37-03.g): a layer drawn from Stata's polygons
        // (ac.stata_n, the rows twoway__contour_gen was given) keeps its
        // build -- the source and the colour key -- while every one of
        // those rows is kept, and above the cap; otherwise dash's own fit
        // of the kept rows is drawn below (the frozen tag marks it).
        const _sn = (typeof ac.stata_n === "number") ? ac.stata_n : null;
        const _kb0 = (_sn !== null && typeof contour_keys !== "undefined" && contour_keys && ac.key !== undefined)
            ? contour_keys[ac.key] : null;
        if (_sn !== null && src._dash_built === undefined) {
            src._dash_built = src.data;
            if (_kb0 && _kb0._dash_built === undefined && _kb0.src) {
                // WP-42 CV-3: a key cell's record -- its swatches, axis
                // and range as built.
                _kb0._dash_built = {cell: true, data: _kb0.src.data,
                    ticks: _kb0.ticker.ticks, labels: _kb0.axis.major_label_overrides,
                    bounds: _kb0.axis.bounds, start: _kb0.range.start, end: _kb0.range.end};
            } else if (_kb0 && _kb0._dash_built === undefined) {
                _kb0._dash_built = {levels: _kb0.levels,
                    ticks: _kb0.ticker ? _kb0.ticker.ticks : null,
                    labels: _kb0.major_label_overrides};
            }
        }
        const _cg_back = () => {
            src.data = src._dash_built;
            if (_kb0 && _kb0._dash_built && _kb0._dash_built.cell) {
                const _bb = _kb0._dash_built;
                _kb0.src.data = _bb.data; _kb0.ticker.ticks = _bb.ticks;
                _kb0.axis.major_label_overrides = _bb.labels;
                _kb0.axis.bounds = _bb.bounds;
                _kb0.range.start = _bb.start; _kb0.range.end = _bb.end;
            } else if (_kb0 && _kb0._dash_built) {
                _kb0.levels = _kb0._dash_built.levels;
                if (_kb0.ticker && _kb0._dash_built.ticks !== null) _kb0.ticker.ticks = _kb0._dash_built.ticks;
                _kb0.major_label_overrides = _kb0._dash_built.labels;
            }
            src.change.emit();
        };
        if (_sn !== null) {
            let _nk = 0;
            for (let i = 0; i < _zu.length; i++) {
                if (Number.isFinite(_cx[i]) && Number.isFinite(_cy[i]) && Number.isFinite(_zu[i])) _nk++;
            }
            if (_nk === _sn) { _cg_back(); continue; }
        }
        const _ux = _su(_cx, ac.xdatekind), _uy = _su(_cy, ac.ydatekind);
        let S = dash_contour_surface(_ux, _uy, _zu, ac.interp, ac.cap);
        if (S === null) {
            if (_sn !== null) _cg_back();
            continue;
        }
        if (ac.xaxiskind) S.gx = S.gx.map(v => dash_axis_value_of(v, ac.xaxiskind));
        if (ac.yaxiskind) S.gy = S.gy.map(v => dash_axis_value_of(v, ac.yaxiskind));
        if (ac.horizontal) {
            // drawn turned, as map_contour turns it: x and y swap
            const tz = new Float64Array(S.nx * S.ny);
            for (let iy = 0; iy < S.ny; iy++) for (let ix = 0; ix < S.nx; ix++) tz[ix * S.ny + iy] = S.gz[iy * S.nx + ix];
            S = {gx: S.gy, gy: S.gx, gz: tz, nx: S.ny, ny: S.nx, n: S.n, note: S.note};
        }
        // The kept rows' z range, over the rows with x, y and z, each in
        // its Stata units (the surface's rows).
        const _zr = dash_contour_zrange(_ux, _uy, _zu, null, null, null);
        let _zmin = _zr ? _zr[0] : Infinity, _zmax = _zr ? _zr[1] : -Infinity;
        // WP-41 BY-28: a by() panel is cut over its first panel's kept
        // range (dash_contour_zfirst), as twoway cuts every panel.
        if (ac.zshare && _dash_zfirst[ac.zshare]) { _zmin = _dash_zfirst[ac.zshare][0]; _zmax = _dash_zfirst[ac.zshare][1]; }
        let _cuts = ac.cuts, _ticks = null, _lo = ac.lo, _hi = ac.hi;
        if (ac.rule && _zmin <= _zmax) {
            const _ct = dash_contour_cuts(ac.rule, _zmin, _zmax);
            _cuts = _ct.cuts; _ticks = _ct.ticks;
            if (ac.part !== 'line') {
                const _fl = dash_r_contour_fill_levels(_cuts, _ticks, _zmin, _zmax);
                _lo = _fl[0]; _hi = _fl[_fl.length - 1];
            }
        }
        const _st = (ac.styles || {})[String(_cuts.length)];
        const _cd = Object.assign({}, ac.extra || {}, _st || {});
        if (ac.part === 'line') {
            const L = dash_contour_lines(S, _cuts);
            _cd.xs = L.xs; _cd.ys = L.ys; _cd.levels = L.levels;
            // WP-42 LT-22: the level legend keyed for the new cuts.
            const _lg = (typeof contour_legends !== "undefined" && contour_legends && ac.lkey !== undefined)
                ? contour_legends[ac.lkey] : null;
            if (_lg) dash_contourline_legend(_lg, _cuts, _cd.line_color, _cd.line_width);
        } else {
            // The outer bands hold every node: their levels reach past
            // the surface's least and greatest node (map_contour's rule,
            // one definition: dash_contour_outer_levels).
            const lv = dash_contour_outer_levels([_lo].concat(_cuts, [_hi]), S.gz);
            const B = dash_contour_bands(S, lv);
            _cd.xs = B.xs; _cd.ys = B.ys;
            _cd.lower_levels = B.lower_levels; _cd.upper_levels = B.upper_levels;
            // The colour key (dash_contour_key_follow): the new cuts, and
            // the rule's new ticks between the bands' ends in the key's
            // format, unless the rule is ccuts() or a zlabel() list, whose
            // ticks stay.
            const _kb = (typeof contour_keys !== "undefined" && contour_keys && ac.key !== undefined)
                ? contour_keys[ac.key] : null;
            let _nt = null, _nl = null;
            if (_ticks !== null && ac.rule.kind !== 'cuts' && ac.rule.kind !== 'ticks') {
                _nt = _ticks.filter(t => t >= _lo && t <= _hi);
                _nl = new Map(_nt.map(t => [t, dash_fmt_text(t, ac.kfmt)]));
            }
            dash_contour_key_follow(_kb, _cuts, _nt, _nl, _cd.fill_color);
        }
        src.data = _cd;
        src.change.emit();
    // DASH_FIT_BRANCHES_END
    }
}
// A CI band's outline (WP-31 H6): [x, y] of the closed polygon round the
// band, ends included -- x, then x reversed, then the first x; lo, then
// hi reversed, then the first lo -- or two empty lists unless the three
// columns are of one length.  GlyphMapper._ci_band_glyphs calls it on
// the first draw, the outline block below after a move.
function dash_ci_outline(xs, lo, hi) {
    let ox = [], oy = [];
    if (xs.length && lo.length === xs.length && hi.length === xs.length) {
        ox = xs.concat(xs.slice().reverse(), xs.slice(0, 1));
        oy = lo.concat(hi.slice().reverse(), lo.slice(0, 1));
    }
    return [ox, oy];
}
// WP-31 H6: each CI band's outline (a closed Patch round the band, ends
// included, on a source of its own) redrawn from the band source the refit
// above wrote, as _ci_band_glyphs builds it.  Column names arrive as data
// and are read with hasOwnProperty only.
if (typeof ci_outlines !== "undefined" && ci_outlines) {
    for (let ai = 0; ai < agg_configs.length; ai++) {
        const ac = agg_configs[ai];
        if (typeof ac.outline !== "number" || !Array.isArray(ac.outline_cols)) continue;
        const osrc = ci_outlines[ac.outline], src = agg_sources[ai];
        if (!osrc || !src || !src.data) continue;
        const own = (k) => Object.prototype.hasOwnProperty.call(src.data, k);
        const [kx, klo, khi] = ac.outline_cols;
        const xs = own(kx) ? Array.from(src.data[kx]) : [];
        const lo = own(klo) ? Array.from(src.data[klo]) : [];
        const hi = own(khi) ? Array.from(src.data[khi]) : [];
        const o = dash_ci_outline(xs, lo, hi);
        osrc.data = {x_ci_outline: o[0], y_ci_outline: o[1]};
        osrc.change.emit();
    }
}
// ---- Marks on the layers a saved page does not recompute (WP-29 P0.17) ----
// A fit or smooth, a histogram's bins and a density's grid are computed
// when the page is built.  A layer is marked while the filters that apply
// to it (c.use) remove a row of its estimation sample: a row of its own
// (c.members; every row when -1) whose variables are finite numbers and,
// when weighted, whose weight is finite and -- under c.wrule "positive"
// -- above zero: the rows GlyphMapper._layer_weights fits from.  Labels
// arrive as JSON data and are drawn as canvas text; the status note is a
// module constant.  Last, outside every loop above.
if (typeof stale_configs_json !== "undefined") {
    const _stl_cfgs = JSON.parse(stale_configs_json);
    const _stl_text = (typeof stale_text_json !== "undefined")
        ? JSON.parse(stale_text_json) : {};
    const _stl_rends = (typeof stale_renderers !== "undefined" && stale_renderers) ? stale_renderers : [];
    const _stl_titles = (typeof stale_titles !== "undefined" && stale_titles) ? stale_titles : [];
    const _stl_items = (typeof stale_legend_items !== "undefined" && stale_legend_items) ? stale_legend_items : [];
    const _stl_members = (typeof stale_members !== "undefined" && stale_members) ? stale_members : [];
    const _stl_fin = (v) => typeof v === "number" && Number.isFinite(v);
    const _stl_col = (name) =>
        Object.prototype.hasOwnProperty.call(orig, name) ? orig[name] : null;
    const _stl_ids = orig[ROW_ID] || null;
    const _stl_sets = {};
    const _stl_title_on = _stl_titles.map(() => false);
    const _stl_item_text = _stl_items.map(() => null);
    const _stl_item_suffix = _stl_items.map(() => null);
    let _stl_any = false;
    let _stl_model = false, _stl_other = false;
    for (let ci = 0; ci < _stl_cfgs.length; ci++) {
        const c = _stl_cfgs[ci];
        const keep = dash_mask_for(c.use);
        let mset = null;
        if (c.members >= 0) {
            if (!(c.members in _stl_sets)) {
                const ms = _stl_members[c.members];
                _stl_sets[c.members] = new Set((ms && ms.data && ms.data.id) || []);
            }
            mset = _stl_sets[c.members];
        }
        const vcols = (c.vars || []).map(_stl_col);
        const wcol = c.wvar ? _stl_col(c.wvar) : null;
        let stale = false;
        for (let i = 0; i < n_rows && !stale; i++) {
            if (keep[i]) continue;
            if (mset !== null && !(_stl_ids && mset.has(_stl_ids[i]))) continue;
            let used = true;
            for (const col of vcols) {
                if (col !== null && !_stl_fin(col[i])) { used = false; break; }
            }
            if (used && wcol !== null) {
                const w = wcol[i];
                used = _stl_fin(w) && (c.wrule === "any" || w > 0);
            }
            stale = used;
        }
        // WP-31 C11b: a layer the page refits is marked only when this run
        // kept its build (an exactly fitted rule of thumb).
        if (c.cond !== undefined && c.cond !== null) stale = stale && _dash_unrefit[c.cond] === true;
        for (const r of (_stl_rends[ci] || [])) { r.muted = stale; }
        if (stale) {
            _stl_any = true;
            // WP-55 A-71: a layer drawn from a fitted model has its own line.
            if (c.model) _stl_model = true; else _stl_other = true;
            if (c.title >= 0 && c.title < _stl_title_on.length) _stl_title_on[c.title] = true;
        }
        for (const [k, text] of (c.items || [])) {
            if (!(k >= 0 && k < _stl_items.length)) continue;
            _stl_item_text[k] = text;
            if (stale) _stl_item_suffix[k] = c.suffix || "";
        }
    }
    for (let k = 0; k < _stl_items.length; k++) {
        if (_stl_item_text[k] === null) continue;
        _stl_items[k].label = {value: _stl_item_suffix[k] === null
            ? _stl_item_text[k] : _stl_item_text[k] + _stl_item_suffix[k]};
    }
    for (let t = 0; t < _stl_titles.length; t++) _stl_titles[t].visible = _stl_title_on[t];
    if (typeof stale_status !== "undefined" && stale_status) {
        stale_status.visible = _stl_any;
        stale_status.text = (_stl_other ? String(_stl_text.status_html || "") : "")
            + (_stl_model ? String(_stl_text.model_html || "") : "");
    }
}
""").replace("@@DASH_RP@@", _DASH_RP).replace("__DASH_ROW_ID__", json.dumps(_ROW_ID_COLUMN)).replace(
    # WP-31 F1d: lpoly's rule-of-thumb constants and kernel supports,
    # spliced from the Python tables, never transcribed.
    "__DASH_LPOLY_ROT_CONSTANTS__",
    json.dumps({"%s|%d" % k: v for k, v in _LPOLY_ROT_CONSTANTS.items()})
).replace(
    "__DASH_LPOLY_SUPPORT__",
    json.dumps({k: (None if math.isinf(_sup) else _sup)
                for k, (_sup, _f) in _KERNELS.items()}))


# ===========================================================================
# Brush/lasso KPI recompute
# ===========================================================================
#
# dash.sthlp documents update(brush) and update(both), and its
# standalone-vs-server table says brush updating works in standalone HTML.
# It did not: nothing was attached to any source's `selected' property, and
# the mode ALSO removed the KPI from the filter callback, so an update(brush)
# card was frozen at its initial value forever.  Server mode already
# implemented the same three-valued rule, so the static renderer was the
# outlier.
#
# The arithmetic is NOT repeated here.  dash_apply_kpis() is defined in
# _FILTER_JS and carries Stata's percentile rule, the date-valued-statistic
# branch and the %9.0g general format; a second copy would drift from
# the one the build calls.  The two constants are concatenated at
# wiring time so the function is in scope.
#: WP-52 SE-4: which shapes hold a selected row.  A block of its own, joined
#: to the brush script only on a page that wires a shape layer.
_DASH_SHAPE_PICKS_JS = """
// The positions, ascending, of the shapes whose member list (members[s],
// row ids) holds the id of at least one selected row (rid[i] for i in
// idx); none when no row is selected.
function dash_shape_picks(members, rid, idx) {
    if (!idx || !idx.length) return [];
    const sel = new Set();
    for (const i of idx) sel.add(rid[i]);
    const out = [];
    for (let s = 0; s < members.length; s++) {
        const m = members[s] || [];
        for (let k = 0; k < m.length; k++) {
            if (sel.has(m[k])) { out.push(s); break; }
        }
    }
    return out;
}
"""

_BRUSH_JS = """
// `brush_source' is the source the user brushed; cb_obj is its Selection.
const idx = (cb_obj && cb_obj.indices) ? cb_obj.indices : [];
const src_data = brush_source.data;
const cols = Object.keys(src_data);
const _bins = src_data.@@DASH_RP@@_bin_rows || src_data.@@DASH_RP@@_members;
// WP-52 SE-4 (D-52-05.g): a graph family's shapes are drawn selected when
// a row of theirs is selected elsewhere (_dash_shape_select_callback), and
// that write arrives here as a selection of shapes.  It is no gesture: the
// shapes selected are exactly those the rows now selected give, and
// selecting their rows would widen three points picked inside one bar to
// the whole bar.  So such a selection writes nothing.
let _echo = false;
if (_bins && src_data.@@DASH_RP@@_bin_rows === undefined &&
        typeof raw_source !== "undefined" && raw_source &&
        (raw_source.selected.indices || []).length) {
    const _own = dash_shape_picks(_bins, raw_source.data[ROW_ID] || [],
                                  raw_source.selected.indices);
    const _got = Array.from(idx).sort((a, b) => a - b);
    _echo = _own.length === _got.length && _own.every((v, i) => v === _got[i]);
}

if (_echo) {
    // The reverse step's own write: nothing to do.
} else if (_bins && typeof raw_source !== "undefined" && raw_source) {
    // WP-31 H2l: a selection on histogram bars selects the rows each bar
    // counts (GlyphMapper.map_histogram's __dash_bin_rows), in the
    // layer's own source; that source's own callback does the rest.
    const want = new Set();
    for (const b of idx) for (const r of (_bins[b] || [])) want.add(r);
    const rid = raw_source.data[ROW_ID] || [];
    const pos = [];
    for (let i = 0; i < rid.length; i++) if (want.has(rid[i])) pos.push(i);
    raw_source.selected.indices = pos;
} else {
    // The rows selected, by identity.  Every brushed source keeps its own
    // in brush_state, one column each holding one array (no JSON, so a
    // drag re-serialises nothing); the rows a card counts are those every
    // non-empty column holds (WP-31 H2l), as the served app intersects
    // them.  Nothing selected anywhere means every row, not no rows --
    // the same fallback the server path uses; without it, clearing a
    // selection would blank every card instead of restoring it.
    const rid_b = src_data[ROW_ID];
    let keep = null;
    let home = brush_source;
    if (rid_b === undefined) {
        if (idx.length) keep = idx;
    } else if (typeof brush_state === "undefined" || !brush_state) {
        if (idx.length) keep = new Set(idx.map(i => rid_b[i]));
    } else {
        const st = Object.assign({}, brush_state.data);
        st[src_key] = [idx.map(i => rid_b[i])];
        brush_state.data = st;
        for (const k of Object.keys(st)) {
            const l = st[k] ? st[k][0] : null;
            if (!l || !l.length) continue;
            const s = new Set(l);
            keep = keep === null ? s
                : new Set([...keep].filter(x => s.has(x)));
            // A source that holds every row kept: its own rows are the
            // values the cards read.
            if (brush_peers && brush_peers[k]) home = brush_peers[k];
        }
    }
    const sel = {};
    const hdata = home.data;
    if (keep === null) {
        for (const c of cols) sel[c] = src_data[c];
    } else if (rid_b === undefined) {
        for (const c of cols) {
            const col = src_data[c];
            sel[c] = idx.map(i => col[i]);
        }
    } else {
        const hid = hdata[ROW_ID] || [];
        const pos = [];
        for (let i = 0; i < hid.length; i++) if (keep.has(hid[i])) pos.push(i);
        for (const c of Object.keys(hdata)) {
            const col = hdata[c];
            sel[c] = pos.map(i => col[i]);
        }
    }

    dash_apply_kpis(sel, kpi_config, kpi_divs, ROW_ID);

    if (typeof brush_filter !== "undefined" && brush_filter) {
        // brush(filter): every view over the group's rows lists the rows
        // kept, or every row again (null) when nothing is selected; its
        // IndexFilter was built in Python (_wire_brush_callbacks).
        for (const pair of (brush_views || [])) {
            const flt = pair[0], vs = pair[1];
            if (keep === null) { flt.indices = null; continue; }
            const vid = vs.data[ROW_ID] || [];
            const pos = [];
            for (let i = 0; i < vid.length; i++) if (keep.has(vid[i])) pos.push(i);
            flt.indices = pos;
        }
        // A data table lists the first rows kept, at most its cap.
        for (const t of (tables || [])) {
            let cap = Infinity;
            for (const tg of (t.tags || [])) {
                const m = /^dash_table_cap=(\\d+)$/.exec(String(tg));
                if (m) cap = Number(m[1]);
            }
            const tid = t.source.data[ROW_ID] || [];
            const pos = [];
            for (let i = 0; i < tid.length && pos.length < cap; i++)
                if (keep === null || keep.has(tid[i])) pos.push(i);
            t.view.filter.indices = pos;
        }
    }
}
""".replace("@@DASH_RP@@", _DASH_RP)


def _whole_number_step(arr: "np.ndarray", span: float) -> float:
    """The slider step for a column, 1 when every value is a whole number.

    Args:
        arr:  The finite values behind the widget.
        span: ``vmax - vmin``.

    Returns:
        A positive step.
    """
    try:
        finite = np.asarray(arr, dtype=float)
        finite = finite[np.isfinite(finite)]
        if finite.size and np.all(finite == np.floor(finite)):
            return 1.0
    except (TypeError, ValueError):
        pass
    return float(span) / 100.0 or 1.0


def _dash_filter_callback(source):
    """The saved page's filter callback: the filter script (``_FILTER_JS``)
    with its arguments' placeholders, which :meth:`DashRenderer.render`
    fills once every filter widget is built.

    A page holds ONE, which every filter widget hangs on its own event (a
    dropdown's and a multi's ``value``, a slider's and a range's
    ``value_throttled``): the script reads every widget's current value
    and redraws each graph, card and copy from the filters its own list
    names, whichever widget moved (GAPS2 E2), so the callbacks were the
    same in all but their model, and Bokeh wrote the script once for each
    (ARCH-4's close: four filters carried four copies).  *source* is the
    page's primary source, the one the script writes when no graph owns
    it."""
    return CustomJS(
        args={
            "source":            source,
            # JSON strings (not dicts/lists) so Bokeh 3.x serialises them
            # as plain JS strings, not Map objects.  Parsed via
            # JSON.parse() inside _FILTER_JS.  orig_source is a MODEL, not
            # a string, so the dataset is written into the document once.
            "orig_source":       ColumnDataSource(),
            "all_widgets":       [],
            "filter_specs_json": "[]",
            "kpi_config_json":   "[]",
            # KPI Div model objects -- updated via model property, not DOM
            "kpi_divs":          [],
            # Aggregate sources (histogram, kdensity) to recompute on filter
            "agg_sources":       [],
            "agg_configs_json":  "[]",
            # Every graph source a filter reaches, and each one's original
            # data (parallel to all_graph_sources), so _FILTER_JS rebuilds
            # each source from its own column schema.
            "all_graph_sources": [],
            "all_graph_sources_orig": [],
            # The graph sources a filter's exclude() protects, which the
            # fallback to `source' must not write.
            "excluded_sources":  [],
            # The copies mappers build (a sorted line, an area, a scatter
            # without its missing rows) and their snapshots.
            "derived_sources":   [],
            "derived_sources_orig": [],
            # WP-30 P1.3a: the axis plan and its models, for the re-finish
            # at the end of _FILTER_JS (render() step 5b).
            "axis_plans_json":   "[]",
            "axis_models":       [],
        },
        code=_FILTER_JS,
    )


class FilterBuilder:
    """Builds Bokeh filter widgets with secure, parameterized CustomJS callbacks.

    Security: All user-provided variable names and values are HTML-escaped
    before being embedded in any JavaScript string literals.  The JS templates
    use variable references rather than direct code-path interpolation.
    """

    @staticmethod
    def _safe(value: str) -> str:
        """HTML-escape a user-provided string for safe JS embedding."""
        return html.escape(str(value), quote=True)

    @staticmethod
    def build_dropdown(
        varname: str,
        source: ColumnDataSource,
        df_or_data: "Any | None" = None,
        value_labels: "dict | None" = None,
        exclude_names: "list[str] | None" = None,
        all_figure_names: "list[str] | None" = None,
        figure_renderer_map: "dict | None" = None,
        kpi_divs: "dict | None" = None,
        label: str = "",
        column: "Any | None" = None,
        max_options: "int | None" = None,
        fmt: str = "",
        storage: str = "",
        fmt_cache: "dict | None" = None,
        date_kind: str = "",
        _ftype: str = "dropdown",
        callback: "CustomJS | None" = None,
    ) -> "tuple[Select, CustomJS]":
        """Build a categorical dropdown filter widget with CustomJS callback.

        The callback replaces ``source.data`` with only the rows matching the
        selected value, which reliably triggers Bokeh 3.x re-renders for all
        linked renderers.  ``orig_data``, ``all_widgets``, ``filter_specs``,
        and ``kpi_config`` are placeholder args populated by
        :meth:`DashRenderer.render` after all filter widgets are built.

        Args:
            varname:      Stata variable name to filter on.
            source:       The shared ColumnDataSource.
            df_or_data:   Ignored; kept for API compatibility.
            value_labels: Flat or nested ``{code: label}`` mapping.
            exclude_names: Ignored at build time; used in render wiring.
            all_figure_names: Ignored; kept for API compatibility.
            figure_renderer_map: Ignored; kept for API compatibility.
            kpi_divs: Ignored; kept for API compatibility.
            callback: The page's filter callback, which the widget hangs on
                      its ``value``; without it a new one
                      (:func:`_dash_filter_callback`).

        Returns:
            A ``(Select widget, CustomJS callback)`` tuple.
        """
        if value_labels is None:
            value_labels = {}
        if exclude_names is None:
            exclude_names = []

        # Resolve nested {varname: {code: label}} or flat {code: label}
        if varname in value_labels and isinstance(value_labels[varname], dict):
            vlabels: dict = value_labels[varname]
        else:
            vlabels = value_labels

        # The widget itself comes from the builder the generated app runs
        # as well; `column' is the variable over the WHOLE dataset, so the
        # categories are the data's and not the first graph's.
        _values = column if column is not None else source.data.get(varname, [])
        widget, _sentinel = _dash_filter_widget(
            _ftype, varname, _values,
            _dash_filter_title(label, FilterBuilder._safe(varname), _ftype),
            vlabels, date_kind=date_kind, max_options=max_options, fmt=fmt,
            storage=storage, fmt_cache=fmt_cache)

        if callback is None:
            callback = _dash_filter_callback(source)
        widget.js_on_change("value", callback)
        return widget, callback

    @staticmethod
    def build_multi(varname: str, source: ColumnDataSource, *args, **kwargs):
        """Build a multi-select filter (``type(multi)``, WP-31 H2f): a
        ``MultiChoice`` over the values :meth:`build_dropdown` lists, with
        the same callback.  Nothing chosen keeps every row; chosen values
        keep the rows equal to any of them.

        Returns:
            A ``(MultiChoice widget, CustomJS callback)`` tuple.
        """
        kwargs["_ftype"] = "multi"
        return FilterBuilder.build_dropdown(varname, source, *args, **kwargs)

    @staticmethod
    def build_slider(
        varname: str,
        source: ColumnDataSource,
        df_or_data: "Any | None" = None,
        exclude_names: "list[str] | None" = None,
        all_figure_names: "list[str] | None" = None,
        label: str = "",
        date_kind: str = "",
        column: "Any | None" = None,
        fmt: str = "",
        storage: str = "",
        fmt_cache: "dict | None" = None,
        direction: str = "ltr",
        callback: "CustomJS | None" = None,
    ) -> "tuple[Slider, CustomJS]":
        """Build a numeric threshold slider filter widget.

        Shows rows where ``varname >= slider.value``.  Callback args are
        populated by :meth:`DashRenderer.render`.  The callback fires on
        release (``value_throttled``), as the served app's does (WP-31 H1).
        *callback* is the page's filter callback, else a new one
        (:func:`_dash_filter_callback`).

        Returns:
            A ``(Slider widget, CustomJS callback)`` tuple.
        """
        if exclude_names is None:
            exclude_names = []
        safe_var = FilterBuilder._safe(varname)
        _values = column if column is not None else source.data.get(varname, [])
        widget, _ = _dash_filter_widget(
            "slider", varname, _values,
            _dash_filter_title(label, safe_var, "slider"), None, date_kind,
            fmt=fmt, storage=storage, fmt_cache=fmt_cache,
            direction=direction)
        if widget is None:
            widget = Slider(title=_dash_filter_title(label, safe_var, "slider"),
                            start=0, end=1, value=0, step=1, disabled=True)
        if getattr(widget, "disabled", False):
            # A greyed-out widget hangs no callback (the page's one is
            # left to the widgets that filter).
            return widget, CustomJS(args={}, code="")

        if callback is None:
            callback = _dash_filter_callback(source)
        # WP-31 H1: on release, as the served app's slider fires.
        widget.js_on_change("value_throttled", callback)
        return widget, callback

    @staticmethod
    def build_range(
        varname: str,
        source: ColumnDataSource,
        df_or_data: "Any | None" = None,
        exclude_names: "list[str] | None" = None,
        all_figure_names: "list[str] | None" = None,
        label: str = "",
        date_kind: str = "",
        column: "Any | None" = None,
        fmt: str = "",
        storage: str = "",
        fmt_cache: "dict | None" = None,
        direction: str = "ltr",
        callback: "CustomJS | None" = None,
    ) -> "tuple[RangeSlider, CustomJS]":
        """Build a numeric range filter widget.

        Shows rows where ``varname >= start AND varname <= end``.  Callback
        args are populated by :meth:`DashRenderer.render`.
        The callback fires on release (``value_throttled``), as the served
        app's does (WP-31 H1).  *callback* is the page's filter callback,
        else a new one (:func:`_dash_filter_callback`).

        Returns:
            A ``(RangeSlider widget, CustomJS callback)`` tuple.
        """
        if exclude_names is None:
            exclude_names = []
        safe_var = FilterBuilder._safe(varname)
        _values = column if column is not None else source.data.get(varname, [])
        widget, _ = _dash_filter_widget(
            "range", varname, _values,
            _dash_filter_title(label, safe_var, "range"), None, date_kind,
            fmt=fmt, storage=storage, fmt_cache=fmt_cache,
            direction=direction)
        if widget is None:
            widget = RangeSlider(title=_dash_filter_title(label, safe_var, "range"),
                                 start=0, end=1, value=(0, 1), step=1,
                                 disabled=True)
        if getattr(widget, "disabled", False):
            # A greyed-out widget hangs no callback (the page's one is
            # left to the widgets that filter).
            return widget, CustomJS(args={}, code="")

        if callback is None:
            callback = _dash_filter_callback(source)
        # WP-31 H1: on release, as the served app's slider fires.
        widget.js_on_change("value_throttled", callback)
        return widget, callback


def _dash_period_values(column, unit):
    """A %tw/%tm/%tq/%th/%ty column (datetimes, or epoch milliseconds) as
    Stata's period numbers, NaN for a missing value or another unit: the
    page's ``dash_date_units`` on a period kind, which a period slider and
    both filter masks compare in."""
    ms = np.asarray(_dash_float_values(column, coerce=True), dtype=float)
    if unit not in ("tw", "tm", "tq", "th", "ty"):
        return np.full(len(ms), np.nan)
    return np.asarray(_dash_js_map("dash_date_units", ms, unit,
                                   arrays="numpy"), dtype=float)
# WP-31 C11: lpoly's weight threshold, one Python constant for both twins.
_FILTER_JS = _FILTER_JS.replace("@@DASH_LPOLY_EPS@@", repr(_LPOLY_WEIGHT_EPS))

# WP-30 P1.3a (TR-21.11): the saved page's filter callback ends by
# re-finishing every planned axis over the rows the move kept.  Appended
# here, not in _FILTER_JS's literal: that is defined before the constants
# the finish code names.  `typeof' because a hand-built caller passes no
# plan.  WP-31 H1 (DECISIONS A28): everything after the mask's function
# declarations -- the body, every helper the brush builder and the test
# harnesses slice by marker, and the axis finish -- runs inside one try
# block whose catch writes the page's error status line and rethrows.
_FILTER_JS = (_DASH_FILTER_MASK_JS + "try {\n"
              + _FILTER_JS[len(_DASH_FILTER_MASK_JS):]
              + _DASH_AXIS_FINISH_JS
              + 'if (typeof axis_plans_json !== "undefined" && axis_models) '
              '{ dash_axis_finish(JSON.parse(axis_plans_json), '
              'axis_models); }\n'
              # A split area's zero-height pairs keep their height of 0
              # once the finish has refilled its default base (WP-31 H1;
              # the build's _dash_base_pin).
              + "for (let _di = 0; _di < _dsrcs.length; _di++) "
              "{ const _jn = _djoin[_di]; "
              'if (_jn && _jn.kind === "area") '
              "dash_fill_repin(_dsrcs[_di], _jn, ROW_ID); }\n"
              # A colour layer of its own levels is levelled again over
              # the rows kept (BUGS.md "A colordiscrete key and its
              # colours keep the build's levels after a filter move").
              + _DASH_CVAR_RELEVEL_JS
              + 'if (typeof cvar_plans !== "undefined" && cvar_plans) '
              "{ dash_cvar_relevel(cvar_plans); }\n"
              + "} catch (e) { dash_report_js_error(e); throw e; }\n")


def _dash_panel_visibility(figures, facet_map):
    """Hide a by() panel whose every own source kept no row after a served
    move, show it when rows return (WP-31 D10, D-36.i), by the saved
    page's own rule, ``dash_panel_visible`` (the rule its
    ``dash_panels_visibility`` applies), over the panel's own sources
    (:func:`_dash_panel_source_lens`); the grid keeps the panel's cell.
    Idempotent; a figure not stamped ``_dash_by_panel`` is left alone.
    Every panel's answer comes in one crossing (:func:`_dash_js_map`)."""
    figs = dict(figures or {})
    todo = []
    for _g, items in (facet_map or {}).items():
        for item in items or ():
            fk = item[0] if isinstance(item, (list, tuple)) else item
            f = figs.get(fk)
            if f is None or not getattr(f, "_dash_by_panel", False):
                continue
            lens = _dash_panel_source_lens(f)
            if lens is not None:
                todo.append((f, lens))
    if not todo:
        return
    shown = _dash_js_map("dash_panel_visible", [lens for _f, lens in todo])
    for (f, _lens), vis in zip(todo, shown):
        if bool(f.visible) != bool(vis):
            f.visible = bool(vis)


# ---- Filter widgets -----------------------------------------------------------

def _dash_option_value(v):
    """The one VALUE a dropdown carries for a data value, in both modes
    (GAPS2 X1).

    A date's value is its epoch MILLISECONDS, the value the saved page's
    snapshot carries (``_dash_json_value``); any other number -- an
    ``int``, a ``float``, a numpy scalar -- is ``float(v)``, compared as a
    NUMBER by ``dash_filter_mask``'s ``spec.numeric`` branch, in both
    modes (the served app's through :func:`_dash_frame_filter_mask`):
    ECMAScript writes ``5e-05`` as ``"0.00005"`` and Python writes
    ``"5e-05"``, so no string comparison
    of the two could ever agree for every value.  Anything else -- a
    string -- keeps its EXACT text, with no integer rewriting: '01',
    '1.0' and ' 2' are three different values, and 'nan', 'None' and
    'NaT' are ordinary text, not missing (measured 25sep2026: a marker
    label "007" read back as the number 7, and 'nan'/'None'/'NaT' were
    never offered at all).
    """
    if isinstance(v, (pd.Timestamp, np.datetime64)) or (
            hasattr(v, "year") and hasattr(v, "month")):
        ms = _dash_json_value(v)
        if isinstance(ms, float) and math.isfinite(ms):
            return ms
        return str(v)
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    return str(v)


def _dash_filter_title(label, fallback, ftype):
    """A widget's title: the resolved label, plus the documented inequality
    on a threshold slider (dash.sthlp: "varname >= slider value").

    The label of a slider, range or date widget is passed through
    :func:`_dash_inert_tex`: those are ``AbstractSlider`` titles, which
    BokehJS renders as HTML when they hold a TeX delimiter pair, and the
    label can come from a variable label the dataset carries.  A dropdown is
    a ``Select`` whose title is always a text node, so its title is left
    exactly as written.

    Graph-text markup in the label (a variable label such as
    ``{&mu} mpg``) shows its characters, without style or font tags
    (``_dash_graph_text_plain``, WP-30 P1.11b): twoway draws the label so on
    the graph, and a widget title is DOM text with one style.  The TeX
    breaker runs after the translation, so translated characters cannot
    form a pair.
    """
    raw = _dash_graph_text_plain(str(label or "").strip() or str(fallback))
    if ftype != "dropdown":
        raw = _dash_inert_tex(raw)
    if ftype == "slider" and not raw.endswith(("≥", ">=")):
        raw += " ≥"
    return raw


def _dash_finite_column(col, allow_datetime=False):
    """A float array of the non-missing values of one column.

    A datetime64 column is converted to epoch milliseconds -- the unit Bokeh
    transports datetimes in -- when *allow_datetime* is set.
    """
    if allow_datetime:
        series = pd.Series(col)
        if pd.api.types.is_datetime64_any_dtype(series):
            # Cast to an explicit millisecond unit first.  pandas 3 preserves
            # the resolution it inferred, so this column can be
            # datetime64[us] or [ns]; dividing a raw astype("int64") by a
            # fixed constant silently yields seconds for one and
            # milliseconds for the other.
            ms = series.dropna().astype("datetime64[ms]").astype("int64")
            return ms.to_numpy(dtype=float)
    arr = np.array([v for v in col if v is not None], dtype=float)
    return arr[~np.isnan(arr)]


def _dash_filter_numeric(column):
    """Whether *column* compares as NUMBERS in a dropdown (GAPS2 X1): its
    type is numeric or datetime, the one test both twins share for whether
    a dropdown value is a float or an exact text
    (:func:`_dash_dropdown_values`, :func:`_dash_frame_filter_mask`,
    ``_DASH_FILTER_MASK_JS``'s ``spec.numeric``).
    """
    series = pd.Series(column)
    return bool(pd.api.types.is_numeric_dtype(series)
                or pd.api.types.is_datetime64_any_dtype(series))


def _dash_filter_rangeable(column):
    """Whether *column* can carry a range or slider filter: its type is
    numeric or datetime -- the test :func:`_dash_filter_widget` applies
    before it builds one, so the saved page refuses the variables the served
    app refuses.

    *column* is the variable over the data the filter filters.  One graph's
    rows cannot answer: a graph whose own if/in selects none has an empty
    column, and an empty column carries no type (``pd.Series([])`` is
    object).  A datetime column fails ``is_numeric_dtype`` and is filterable
    all the same (commit b25584c refused it once).
    """
    series = pd.Series(column)
    return bool(pd.api.types.is_numeric_dtype(series)
                or pd.api.types.is_datetime64_any_dtype(series))


def _dash_dropdown_options(series, column, varname, vlabels, fmt, storage,
                           date_kind, limit, fmt_cache=None):
    """The options a dropdown or multi lists for *series*, "All" aside.

    Returns ``(entries, sentinel, missing, by_label)``: *entries* is the
    ``(value, label)`` list -- the distinct values in sort order, the first
    *limit* of them (a note says when more were cut), values sharing one
    display text as ONE entry (DISCOVERY Q26), then each extended missing
    code .a-.z (WP-31 G1), then ``(missing)`` when the column holds a
    missing value (WP-31 H2f); *sentinel* is the "All" value and *missing*
    the "(missing)" value (None without one), each lengthened with ``_``
    while it equals a data value; *by_label* maps each entry's text to its
    member values.  A string column's ``""`` is its missing value, listed
    as ``(missing)`` and not as a blank entry.
    """
    raw_values = _dash_dropdown_values(series)
    numeric = _dash_filter_numeric(series)
    is_date = bool(pd.api.types.is_datetime64_any_dtype(series))
    if numeric:
        has_missing = bool(series.isna().any())
    else:
        has_missing = "" in raw_values
        raw_values = [v for v in raw_values if v != ""]
    # A per-widget sentinel absent from the data, so a real category
    # equal to the literal string "__all__" stays selectable.
    sentinel = "__all__"
    while sentinel in raw_values:
        sentinel += "_"
    missing = None
    if has_missing:
        missing = "__missing__"
        while missing in raw_values:
            missing += "_"
    if len(raw_values) > limit:
        _dash_warn_once(("limit", "filter_options", str(varname)),
                        _dash_filter_truncation_note(
                            varname, len(raw_values), limit),
                        stacklevel=4)
        raw_values = raw_values[:limit]

    # A date's option value is its milliseconds (_dash_option_value);
    # its label is the date in the variable's own format (GAPS2 E3).
    _dfmt = _dash_date_fmt(fmt, date_kind) if is_date else ""
    _nfmt = (fmt if _dash_fmt_kind(fmt) in ("f", "g", "e")
             else "%9.0g")

    # Every number's text in one call (a date's in its own format, no dp:
    # a %t picture; another's in the variable's display format, GAPS2 E3,
    # G6: %8.0gc's 4,099, a float-stored 0.1's .1).
    _flt = [rv for rv in raw_values if isinstance(rv, float)]
    if is_date:
        _ftexts = iter(_dash_fmt_texts(
            _dash_stata_values_of(_flt, date_kind or "td"), _dfmt))
    else:
        _ftexts = iter(_dash_fmt_texts(_flt, _nfmt, storage or None,
                                       dp=_dash_cache_dp(fmt_cache)))

    def _label(rv, text):
        if rv in vlabels:
            return _dash_graph_text_plain(vlabels[rv])
        if isinstance(rv, float):
            if is_date:
                return text
            if rv.is_integer():
                k = str(int(rv))
                if k in vlabels:
                    return _dash_graph_text_plain(vlabels[k])
            return text
        return rv

    # DISCOVERY Q26: values sharing one display text are ONE entry --
    # its value the first member's, its label the shared text -- that
    # selects every member (S17's groups; this forms them by label).
    by_label = {}
    for rv in raw_values:
        text = next(_ftexts) if isinstance(rv, float) else None
        by_label.setdefault(str(_label(rv, text)), []).append(rv)

    # The option label is raw: BokehJS builds each option as
    # `option({value: label}, label)', a text node, so escaping it only
    # showed the entities (a value label `Men's' as `Men&#x27;s').  The
    # value (rv) is compared, never displayed.  Both are pinned in
    # test_label_sinks.py.
    entries = [(members[0], text) for text, members in by_label.items()]
    # An extended missing value .a-.z is its own option, after the
    # values, titled as twoway titles it (WP-31 G1): its value label,
    # else .a.  The option's value names the code column and letter,
    # "__dashm_<var>=a", which both masks compare.
    if numeric:
        _letters = ((getattr(column, "attrs", None) or {})
                    .get("_dash_codes", {}).get(str(varname), ()))
        for _c in _letters:
            if _c in _DASH_CODE_LETTERS:
                entries.append((
                    f"{_DASH_CODE_PREFIX}{varname}={_c}",
                    _dash_graph_text_plain(_dash_code_text(_c, vlabels))))
    if missing is not None:
        entries.append((missing, "(missing)"))
    return entries, sentinel, missing, by_label


def _dash_multi_label(text):
    """A MultiChoice option's label as Choices.js must be given it.

    Choices.js, the library behind Bokeh's ``MultiChoice``, reads a label
    as HTML: its ``allowHTML`` default is true in the shipped bokeh-widgets
    bundle and Bokeh's view passes no override (DECISIONS A29, on
    ``_DASH_BOKEH_INTERNALS``), so a value label ``<img onerror=...>`` would
    be markup.  It is escaped, quotes kept as typed.  A ``Select``'s label
    is a text node and is never passed through this.
    """
    return html.escape(str(text), quote=False)


def _dash_filter_reset_button(widgets):
    """The "Reset filters" button both modes end the filter row with
    (WP-31 H2f), or None when no filter widget was built.  Its action --
    each widget back to its ``_dash_initial`` -- is wired by the caller:
    ``_DASH_FILTER_RESET_JS`` on the saved page, the app's
    ``_dash_reset_filters`` on the served one."""
    if not widgets:
        return None
    from bokeh.models import Button
    return Button(label="Reset filters", button_type="default",
                  tags=["dash_filter_reset"],
                  html_attributes={"role": "group",
                                   "aria-label": "Reset filters"})


def _dash_filter_widget(ftype, varname, column, title, value_labels=None,
                        date_kind="", max_options=None, fmt="", storage="",
                        fmt_cache=None, direction="ltr"):
    """The one filter widget both modes show for ``filter(varname, type())``.

    Args:
        ftype:        ``"dropdown"``, ``"multi"``, ``"slider"`` or
                      ``"range"``.
        varname:      The variable.
        column:       Its values over the WHOLE dataset -- a widget's
                      categories and bounds describe the data, not whatever
                      the first graph happens to draw.
        title:        The resolved widget title.
        value_labels: ``{code: label}`` for the dropdown's display text.
        date_kind:    The variable's Stata date kind, for a clock series.
        max_options:  The most options a dropdown lists -- the
                      ``filter_options`` limit; None is its default.  A
                      caller that planned the widget with
                      ``_dash_filter_effective_type`` has said so already,
                      and the note is made once a render either way.
        fmt:          The variable's Stata display format (WP-28 S12,
                      GAPS2 E3/G6): option labels and slider labels are
                      its ``display`` text; a %tw/%tm/%tq/%th/%ty slider
                      moves over Stata's period numbers in steps of 1.
        storage:      The variable's storage type (a float writes its
                      float32 value).
        fmt_cache:    The document's formatter models, one per format
                      (:func:`_dash_fmt_tick_formatter`).
        direction:    A slider's or range's travel, ``"ltr"`` or
                      ``"rtl"`` (WP-31 H2f, ``filter(..., direction())``).

    Every widget records its opening value as ``_dash_initial``, which the
    reset button restores (WP-31 H2f).

    Returns:
        ``(widget, sentinel)``.  The widget is None when the column cannot
        carry a slider or range (a string variable); the caller reports
        that.  An all-missing numeric column gives a disabled widget.
    """
    from bokeh.models import (DateRangeSlider, DateSlider, DatetimeRangeSlider,
                              RangeSlider, Select, Slider)
    series = pd.Series(column)
    is_date = bool(pd.api.types.is_datetime64_any_dtype(series))
    if ftype in ("dropdown", "multi"):
        limit = (_DASH_LIMITS["filter_options"][0] if max_options is None
                 else int(max_options))
        entries, sentinel, missing, _by_label = _dash_dropdown_options(
            series, column, varname, value_labels or {}, fmt, storage,
            date_kind, limit, fmt_cache)
        _numeric = _dash_filter_numeric(series)
        if ftype == "multi":
            from bokeh.models import MultiChoice
            # A MultiChoice option's value is text: the masks read it back
            # through _dash_multi_values (a number's own float), and the
            # label goes through Choices.js, which reads it as markup
            # (_dash_multi_label; DECISIONS A29).
            w = MultiChoice(title=title, value=[], placeholder="All",
                            options=[(str(v), _dash_multi_label(text))
                                     for v, text in entries],
                            tags=["dash_filter"])
            w._dash_multi_values = {
                str(members[0]): members[0]
                for members in _by_label.values()}
            w._dash_initial = []
        else:
            w = Select(title=title, value=sentinel,
                       options=[(sentinel, "All")] + entries)
            w._dash_initial = sentinel
        w._dash_sentinel = sentinel
        w._dash_ftype = ftype
        # The "(missing)" option's value, when the column has a missing
        # value (WP-31 H2f); both masks keep exactly the missing rows for it.
        w._dash_missing = missing
        # GAPS2 X1 (DISCOVERY Q26): a numeric column's dropdown compares
        # numbers as numbers; _dash_groups maps an entry's value to every
        # member sharing its display text, the value first.
        w._dash_numeric = _numeric
        if w._dash_numeric:
            w._dash_groups = {members[0]: tuple(members)
                              for members in _by_label.values()}
        return _dash_aria(w, _dash_graph_text_plain(title),
                          role="group"), sentinel
    if ftype not in ("slider", "range"):
        return None, None
    if not (pd.api.types.is_numeric_dtype(series) or is_date):
        return None, None
    _period = is_date and date_kind in ("tw", "tm", "tq", "th", "ty")
    arr = _dash_finite_column(series, allow_datetime=True)
    if _period:
        # A period kind moves over Stata's period numbers (GAPS2 E3):
        # 2000m1 is 480, and a step of 1 is one month.
        arr = _dash_period_values(arr, date_kind)
        arr = arr[np.isfinite(arr)]
    if len(arr) == 0:
        w = (RangeSlider(title=title, direction=direction, start=0, end=1, value=(0, 1), step=1,
                         disabled=True)
             if ftype == "range" else
             Slider(title=title, direction=direction, start=0, end=1, value=0, step=1,
                    disabled=True))
        w._dash_ftype = ftype
        w._dash_is_date = is_date
        w._dash_initial = w.value
        if _period:
            w._dash_unit = date_kind
        return _dash_aria(w, _dash_graph_text_plain(title),
                          role="group"), None
    vmin, vmax = float(arr.min()), float(arr.max())
    if vmin == vmax:
        vmax = vmin + 1.0
    if is_date:
        _tfmt = _dash_fmt_tick_formatter(
            _dash_date_fmt(fmt, date_kind or "td"),
            "" if _period else (date_kind or "td"), storage, fmt_cache)
    else:
        _tfmt = _dash_fmt_tick_formatter(
            fmt if _dash_fmt_writes_number(fmt) else "%9.0g",
            "", storage, fmt_cache)
    if _period:
        w = (RangeSlider(title=title, direction=direction, start=vmin, end=vmax,
                         value=(vmin, vmax), step=1, format=_tfmt)
             if ftype == "range" else
             Slider(title=title, direction=direction, start=vmin, end=vmax, value=vmin, step=1,
                    format=_tfmt))
        w._dash_unit = date_kind
    elif is_date and _is_clock_kind(date_kind):
        # DateRangeSlider's step is a whole number of DAYS, so a clock
        # series spanning one day had a single reachable notch.
        step = _clock_slider_step_ms(vmin, vmax)
        w = (DatetimeRangeSlider(title=title, direction=direction, start=vmin, end=vmax,
                                 value=(vmin, vmax), step=step, format=_tfmt)
             if ftype == "range" else
             Slider(title=title, direction=direction, start=vmin, end=vmax, value=vmin, step=step,
                    format=_tfmt))
    elif is_date:
        step = _date_slider_step_days(vmin, vmax)
        w = (DateRangeSlider(title=title, direction=direction, start=vmin, end=vmax,
                             value=(vmin, vmax), step=step, format=_tfmt)
             if ftype == "range" else
             DateSlider(title=title, direction=direction, start=vmin, end=vmax, value=vmin,
                        step=step, format=_tfmt))
    else:
        # A range of whole numbers steps by 1: (vmax - vmin) / 100 gave
        # rep78, which takes the values 1..5, a step of 0.04.
        step = _whole_number_step(arr, vmax - vmin)
        w = (RangeSlider(title=title, direction=direction, start=vmin, end=vmax,
                         value=(vmin, vmax), step=step, format=_tfmt)
             if ftype == "range" else
             Slider(title=title, direction=direction, start=vmin, end=vmax, value=vmin, step=step,
                    format=_tfmt))
    w._dash_ftype = ftype
    w._dash_is_date = is_date
    w._dash_initial = w.value
    return _dash_aria(w, _dash_graph_text_plain(title), role="group"), None


def _dash_brush_mode(build_options):
    """``"filter"`` when ``dash build, brush(filter)`` asks a selection to
    hide the rows it leaves out (WP-31 H2l), else ``"highlight"``, the
    dimming dash has always drawn.  dash.ado refuses any other word."""
    bo = build_options if isinstance(build_options, dict) else {}
    return ("filter" if str(bo.get("brush", "") or "").strip().lower()
            == "filter" else "highlight")


def _dash_excluded(key, excluded, owner_of):
    """True when ``filter(..., exclude())`` names *key*: the graph it
    belongs to, or the by() graph whose panel it is (*owner_of* maps a
    panel's key to its graph's name).

    A by() graph's panels are keyed ``g1__by__0``, ``g1__by__1``, ..., and
    both modes matched exclude(g1) against those keys alone, so an unlinked
    by() graph's panels were filtered as though nothing had been excluded
    (measured 23sep2026: 5 and 5 rows became 3 and 1 on a price move).
    """
    return key in excluded or owner_of.get(key) in excluded


def _dash_filter_applies(target, exclude, owner_of, members=None):
    """True unless ``filter(..., exclude())`` removes *target* (GAPS2 E2).

    With *members* -- a link group's shared source draws for several
    graph names -- true unless EVERY member is excluded: the group is
    filtered by a filter unless every graph of the group is excluded from
    it (dash.sthlp), so *target* itself is not consulted when *members* is
    given.  Without it, true unless :func:`_dash_excluded` removes
    *target* alone (a graph, a by() panel through *owner_of*, a KPI card,
    an aggregate or a derived layer -- each answers to its own single
    name).
    """
    if members:
        return not all(_dash_excluded(m, exclude, owner_of) for m in members)
    return not _dash_excluded(target, exclude, owner_of)


def _dash_filter_base_title(label, var_labels, name):
    """A filter widget's title before :func:`_dash_filter_title` adds its
    inequality: ``label()``, else the variable's label, else the name.

    A text of blanks counts as absent here (the saved page's documented
    chain), unlike :func:`_dash_var_label`, which draws a label of blanks
    as given.  Not ``_dash_filter_label``: that name is the ``filter()``
    option parser.  The served app used to pass the raw ``""`` label of an
    unlabelled variable, which titled its widget ``""`` (WP-29 P0.3).
    Security: a Select title is a text node and a slider title still passes
    ``_dash_inert_tex`` in ``_dash_filter_title``.
    """
    vl = var_labels if isinstance(var_labels, dict) else {}
    return (str(label or "").strip()
            or str(vl.get(name, "") or "").strip()
            or str(name))


#: filter() widget types dash builds.
_DASH_FILTER_TYPES = ("dropdown", "range", "slider", "multi")
_DASH_FILTER_SUBOPTS = frozenset({"type", "exclude", "label", "direction",
                                  "play"})


def _dash_warn_filter_missing(fvar):
    warnings.warn(
        f"dash: filter({_dash_display(fvar)}): the variable is not in the "
        f"data; no widget was built.", UserWarning, stacklevel=2)


def _dash_warn_filter_type(fvar, ftype):
    warnings.warn(
        f"dash: filter({_dash_display(fvar)}, type({_dash_display(ftype)})): "
        f"type() must be one of {', '.join(_DASH_FILTER_TYPES)}; no widget "
        f"was built.", UserWarning, stacklevel=2)


def _dash_filter_split(text, groups):
    """The pieces of *text* between its separators, each trimmed, the empty
    ones left out.

    A separator counts only outside quotes -- Stata's plain double quotes
    and its compound quotes (a backtick and a double quote to open, a double
    quote and an apostrophe to close), which may hold a bare double quote --
    and outside parentheses.  With *groups* true the separators are ``||``
    and ``;``, which part the filter() groups dash.ado joins; otherwise the
    ASCII blanks and ``,``, which part one group's sub-options.  An
    apostrophe is text: Stata has no single-quoted string.

    This is dash_parse.mata's ``_dash_filter_split``, character for
    character (test_help_claims_3.cscript checks that the two agree).  The
    parser used to split the joined text at every ``||`` and ``;`` and to
    read an apostrophe inside parentheses as a quote, so ``label("A;B")``
    lost its label, and ``label(Bob's cars) exclude(g2)`` titled the widget
    "Bob's cars) exclude(g2" and dropped the exclude(), in both modes
    (measured at 4ede074).
    """
    text = str(text or "")
    out, start, depth, in_dq, in_cq = [], 0, 0, False, False
    i, n = 0, len(text)

    def _piece(a, b):
        p = text[a:b].strip(" \t\n\v\f\r")
        if p:
            out.append(p)

    while i < n:
        ch = text[i]
        if in_cq:
            if ch == '"' and i + 1 < n and text[i + 1] == "'":
                in_cq = False
                i += 2
            else:
                i += 1
            continue
        if in_dq:
            in_dq = ch != '"'
            i += 1
            continue
        if ch == "`" and i + 1 < n and text[i + 1] == '"':
            in_cq = True
            i += 2
            continue
        if ch == '"':
            in_dq = True
            i += 1
            continue
        width = 0
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        elif depth == 0:
            if groups:
                if ch == ";":
                    width = 1
                elif ch == "|" and i + 1 < n and text[i + 1] == "|":
                    width = 2
            elif ch == "," or ch in " \t\n\v\f\r":
                width = 1
        if width:
            _piece(start, i)
            i += width
            start = i
            continue
        i += 1
    _piece(start, n)
    return out


def _dash_filter_label(arg):
    """The text of ``label(...)``: *arg* less the blanks around it and
    Stata's quotes -- one pair of compound quotes, or else every plain
    double quote at either end, as the parser always stripped them.  A
    compound-quoted label kept its quote characters on the widget."""
    s = str(arg or "").strip(" \t\n\v\f\r")
    if len(s) >= 4 and s.startswith('`"') and s.endswith("\"'"):
        return s[2:-2].strip(" \t\n\v\f\r")
    return s.strip('"').strip()


def _dash_parse_filter_raw(raw, warn=True):
    """Parse ``build_options["filter"]`` into widget specs, refusing aloud.

    ``dash.ado`` emits the option as plain text; several filter() groups
    are joined with ``||`` (``;`` in older specs), and a group ends only at
    one outside quotes and parentheses (``_dash_filter_split``), so a label
    may hold either.  Each group is
    ``varname[, type(...) exclude(...) label(...) direction(...)]`` and
    becomes ``{"varname", "type", "exclude", "label"}``, with
    ``"direction"`` when direction() is given (WP-31 H2f).

    What is refused, and why that is all: the variable name and every
    exclude() name must be Stata names (they become column and registry
    keys); type() must be a widget dash builds.  The label is text -- a
    Bokeh widget title in the saved page and in the served one, and a
    ``repr`` literal in the generated app -- so nothing in it is
    evaluated anywhere.  A pattern here used to refuse a whole group
    whose text contained ``;`` `` ` `` ``$`` ``\\`` ``__`` or the words
    import, eval, exec, open, getattr -- so label("R&D __ spend") made
    the widget vanish with rc 0 and no message, and ``open the door`` did
    the same.  Refusal is now for the three keys above, and it says so.
    """
    if not raw or raw in ('"', ""):
        return []
    result = []
    for part in _dash_filter_split(raw, True):
        fvar = re.split(r"[,\s]", part)[0].strip()
        if not _dash_is_stata_name(fvar):
            if warn:
                warnings.warn(
                    f"dash: filter({_dash_display(part)}) refused: "
                    f"{_dash_display(fvar)!r} is not a valid variable name; "
                    f"no widget was built.", UserWarning, stacklevel=2)
            continue
        rest = part[len(fvar):].lstrip()
        if rest.startswith(","):
            rest = rest[1:]
        ftype, excl, flabel, bad, ok = "dropdown", [], "", [], True
        fdir = ""
        fplay = None
        # Sub-options may be comma-separated as well as space-separated
        # (filter(foreign, type(dropdown), exclude(g1)) is the documented
        # form); a comma between them is not part of a token, with or
        # without a blank after it.
        for tok in _dash_filter_split(rest, False):
            name = _dash_subopt_name(tok)
            arg = tok[len(name) + 1:-1] if "(" in tok and tok.endswith(")") else ""
            if name == "type" and "(" in tok:
                ftype = arg.strip().lower()
            elif name == "exclude" and "(" in tok:
                excl = arg.split()
                badx = [x for x in excl if not _dash_is_stata_name(x)]
                if badx:
                    if warn:
                        warnings.warn(
                            f"dash: filter({_dash_display(part)}) refused: "
                            f"exclude() names {[_dash_display(x) for x in badx]} "
                            f"are not valid names; no widget was built.",
                            UserWarning, stacklevel=2)
                    ok = False
            elif name == "label" and "(" in tok:
                # The optional quotes are Stata's: label("Curb weight"),
                # label(`"Curb "weight""') and label(Curb weight) all reach
                # here verbatim.
                flabel = _dash_filter_label(arg)
            elif name == "direction" and "(" in tok:
                # ltr or rtl, on a slider or range (WP-31 H2f); dash.ado
                # refuses any other word and any other type.
                fdir = arg.strip().lower()
            elif name == "play":
                # play[(interval(#) loop)], on a slider (WP-60 60-08);
                # dash.ado refuses any other text and any other type.
                fplay = _dash_tool_play_spec(arg)
            else:
                bad.append(tok)
        if not ok:
            continue
        if ftype not in _DASH_FILTER_TYPES:
            if warn:
                _dash_warn_filter_type(fvar, ftype)
            continue
        if warn:
            _dash_report_suboptions("filter", bad)
        _row = {"varname": fvar, "type": ftype, "exclude": excl,
                "label": flabel}
        if fdir:
            _row["direction"] = fdir
        if fplay is not None and ftype == "slider":
            _row["play"] = fplay
        result.append(_row)
    return result


def _dash_slider_names_hook(models):
    """The sliders' handle names (WP-31 K6) for the document's
    ``document_ready`` hooks: one ``CustomJS`` named ``dash_slider_names``
    over every slider and range widget under *models*, running the fixed
    ``_DASH_SLIDER_NAMES_JS``; ``[]`` when there is none.  Both modes call
    it on the finished layout."""
    from bokeh.models import CustomJS
    from bokeh.models.widgets.sliders import AbstractSlider
    sliders, seen = [], set()
    for root in models or ():
        refs = root.references() if hasattr(root, "references") else ()
        for m in refs:
            if isinstance(m, AbstractSlider) and m.id not in seen:
                seen.add(m.id)
                sliders.append(m)
    if not sliders:
        return []
    return [CustomJS(name="dash_slider_names", args={"sliders": sliders},
                     code=_DASH_SLIDER_NAMES_JS)]


def _dash_filter_code_prefix():
    """The extended-missing code prefix a saved page's filter reads from
    its config (``code_prefix``, WP-35 DT-19): None under the default
    prefix, where the script's own default holds, so a page of the default
    prefix is written as before."""
    return None if _DASH_RP == _DASH_RP_DEFAULT else _DASH_CODE_PREFIX


def _dash_filter_frame_column(df, fvar, frame_cols, graph_rows):
    """The column a filter widget offers its choices from (WP-33 33-07,
    DECISIONS A-27): ``df[fvar]`` itself when no graph reads *fvar* from a
    split column; else a copy whose values on each such graph's rows
    (*graph_rows*, the page plan's ``{graph: bool Series}``) are that
    graph's split column's, so the choices are every frame's values."""
    hits = [(g, m[fvar]["col"]) for g, m in (frame_cols or {}).items()
            if fvar in m and g in (graph_rows or {})]
    if not hits:
        return df[fvar]
    out = df[fvar].copy()
    if any(pd.api.types.is_string_dtype(df[c]) or df[c].dtype == object
           for _g, c in hits) and out.dtype != object:
        out = out.astype(object)
    for g, c in hits:
        rows = pd.Series(graph_rows[g], index=df.index).fillna(False).astype(bool)
        out[rows] = df.loc[rows, c]
    return out
