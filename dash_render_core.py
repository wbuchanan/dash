"""dash_render_core.py -- a part of dash's renderer: what every part uses: limits, notes, private files, the data and spec readers.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations


#: The function x -> x, for a page function that picks a column's rows
#: (``pick``) where the build hands it the rows already picked.
DASH_JS_IDENTITY = object()


class DashStandIn(dict):
    """A stand-in for one of the page's objects (an axis, a ticker, a data
    source), passed to :func:`_dash_js_after`: the properties the page's
    function reads, in a dict, which the function may set (by assignment
    or the page's ``setv``).  So the build runs the page's own function
    and copies what it set onto its own Bokeh object (ARCH-4 option B).
    One stand-in is one object to the page however often a call passes
    it, and comes back as itself, holding what the function left in it."""


def _dash_js(name, *args, arrays="list"):
    """Call the page's function *name* in the engine with *args* and return
    its result as Python (_dash_js_dec); one crossing to the engine (and
    one more for each large array the result holds)."""
    text = _dash_js_run("dashjs_call", name, args)
    return _dash_js_dec(json.loads(text, parse_int=float), arrays,
                        bufs=getattr(text, "bufs", ()))


def _dash_fast_defaults():
    """Let Bokeh work out each model class's immutable defaults once.

    Bokeh computes a property's default afresh every time an unset property
    is read -- the class's overrides looked up through its MRO, the default
    copied, validated and prepared, and whether it is "unstable" asked of
    every type parameter -- and the reads are most of a render: about half
    of a saved by() page's time (measured 11nov2026, Stata's Python and the
    suite's alike).  The answer depends only on the property and the model's
    class, so this keeps it per (property, class): whether the default is
    unstable, and the default itself when it is stable and immutable (None,
    a bool, number or string, or a tuple of them) and no theme overrides it
    on the instance.  A mutable or unstable default (a list, a dict, a model)
    takes Bokeh's own path, every time, as before.  Patched once per process
    (dash_render.py runs again on every dash call); a Bokeh whose descriptor
    lacks either method is left alone.  Returns whether the patch is on.
    """
    try:
        from bokeh.core.property.descriptors import PropertyDescriptor as _pd
        from bokeh.core.property.singletons import Undefined as _undefined
    except Exception:
        return False
    if getattr(_pd, "_dash_fast_defaults", False):
        return True
    real_default = getattr(_pd, "_get_default", None)
    real_unstable = getattr(_pd, "has_unstable_default", None)
    if not callable(real_default) or not callable(real_unstable):
        return False
    atoms = (type(None), bool, int, float, str)
    unstable_of = {}
    default_of = {}
    miss = object()

    def frozen(v):
        if type(v) in atoms or v is _undefined:
            return True
        return type(v) is tuple and all(frozen(x) for x in v)

    def has_unstable_default(self, obj):
        key = (self, obj.__class__)
        hit = unstable_of.get(key)
        if hit is None:
            if len(unstable_of) > 200000:
                unstable_of.clear()
            hit = unstable_of[key] = bool(real_unstable(self, obj))
        return hit

    def _get_default(self, obj):
        themed = obj.themed_values()
        if ((themed is not None and self.name in themed)
                or self.name in obj._property_values):
            return real_default(self, obj)
        key = (self, obj.__class__)
        hit = default_of.get(key, miss)
        if hit is not miss:
            return hit
        value = real_default(self, obj)
        if not has_unstable_default(self, obj) and frozen(value):
            if len(default_of) > 200000:
                default_of.clear()
            default_of[key] = value
        return value

    _pd.has_unstable_default = has_unstable_default
    _pd._get_default = _get_default
    # Bokeh's own two, for test_fast_defaults.py to compare against.
    _pd._dash_real_defaults = (real_default, real_unstable)
    _pd._dash_fast_defaults = True
    return True


_dash_fast_defaults()

#: dash_setup.ado's min_numpy and min_pandas hold the same
#: (test_version_floor.py); below them is noted, not refused (register
#: P1.32.1, A121).  bokeh's window is P1.30's (S41).
_DASH_MIN_PACKAGES = (("numpy", (2, 3)), ("pandas", (2, 3)))


def _dash_dep_versions():
    """(refusal, note) for the loaded numpy and pandas (WP-30 P1.32).

    The refusal is bokeh's, below its floor (``_dash_bokeh_check``, WP-30
    P1.30), read on every load so Stata refuses before any render.  The
    note names each
    of numpy and pandas older than dash_setup's minimum; dash goes on.  A
    version not starting with two numbers is not judged.
    """
    parts = []
    for name, floor in _DASH_MIN_PACKAGES:
        got = str(getattr({"numpy": np, "pandas": pd}[name],
                          "__version__", "") or "")[:40]
        m = re.match(r"(\d+)\.(\d+)", got)
        if m and (int(m.group(1)), int(m.group(2))) < floor:
            parts.append("%s %s is older than %d.%d, the oldest dash is "
                         "tested with" % (name, got, floor[0], floor[1]))
    note = ("dash: " + "; ".join(parts) + "; dash goes on, and dash_setup "
            "prints the command that upgrades it") if parts else ""
    return _dash_bokeh_check()[0], note


#: The verified bokeh window (WP-30 P1.30, M9).  dash runs with bokeh from
#: the floor up; it was verified -- the test suite, and the label, legend
#: and tooltip text sinks in a browser (test_label_sinks.py VERIFIED_ON) --
#: on each minor of _DASH_BOKEH_VERIFIED, and a patch release inherits its
#: minor's verification (A104).  The ceiling is exclusive: the first minor
#: not verified.  dash_setup.ado's min_bokeh and max_bokeh hold the same
#: (test_bokeh_window.py TestTheWindowIsDeclaredOnce).
_DASH_BOKEH_FLOOR = (3, 8)
_DASH_BOKEH_CEIL = (3, 10)
_DASH_BOKEH_VERIFIED = ((3, 8), (3, 9))

#: Every Bokeh internal dash depends on (WP-30 P1.30, A109), as
#: (internal, guard, test): the guard fails closed when a Bokeh release
#: changes the internal, and the test pins it.  S54 appends its Save as
#: SVG APIs; S46 and S57 verify theirs across the window.
_DASH_BOKEH_INTERNALS = (
    ("bokeh.core.templates.FILE blocks preamble, js_resources, inner_body",
     "_dash_served_template, _dash_check_served_template",
     "test/test_bokeh_internals.py::TestTheTemplateFailsClosed"
     "::test_a_template_without_the_blocks_is_refused"),
    ("the <head> of file_html's page",
     "_dash_seal_saved_page",
     "test/test_bokeh_internals.py::TestTheSavedHeadFailsClosed"
     "::test_a_page_without_its_policy_is_not_written"),
    ("bokeh.server.util.match_host and check_allowlist (imported by the "
     "websocket handler at call time)",
     "_dash_harden_origin_check (python app.py and every bokeh serve "
     "session)",
     "test/test_bokeh_internals.py::TestTheOriginCheckFailsClosed"
     "::test_a_missing_matcher_is_a_named_error"),
    ("bokeh.server.auth_provider.AuthProvider.get_user_async and "
     "get_login_url (properties)",
     "_dash_check_auth_internals, _dash_token_auth",
     "test/test_bokeh_internals.py::TestTheKeyCheckFailsClosed"
     "::test_a_renamed_hook_is_a_named_error"),
    ("bokeh.util.token get_token_payload and generate_jwt_token; the "
     "__bk__zlib_ header; the 'bokeh, <jwt>' subprotocol",
     "_dash_check_auth_internals",
     "test/test_bokeh_internals.py::TestTheKeyCheckFailsClosed"
     "::test_a_changed_token_layout_is_a_named_error"),
    ("doc.session_context.request.arguments",
     "_dash_session_token_ok (fails closed by construction)",
     "test/test_serve_token.py::TestTheSessionGate"
     "::test_a_session_without_the_token_gets_only_the_refusal"),
    ("bokeh.__version__",
     "_dash_bokeh_check",
     "test/test_bokeh_window.py::TestTheRuntimeCheck"
     "::test_below_the_floor_is_refused_naming_dash_setup"),
    ("BokehJS Range1d start, end, reset_start, reset_end writes and "
     "change.emit() (S21's _DASH_AXIS_FINISH_JS)",
     "browser test",
     "test/test_default_axes_chrome.py"),
    ("BokehJS CustomJSTransform func and v_func with args (S35's "
     "_DASH_DATE_UNITS_JS)",
     "browser test",
     "test/test_csp_browser.py::TestTheDateTransformUnderTheCsp"
     "::test_saved_page"),
    ("bokeh.models.CustomJSTicker (imported by every render; the floor's "
     "reason)",
     "_dash_dep_fail",
     "test/test_dependency_guards.py"),
    # WP-30 P1.31a: the open-session cap's page gate.
    ("bokeh.server.views.doc_handler.DocHandler",
     "_dash_cap_auth (refuses to build without it)",
     "test/test_served_resources.py::TestSessionsAreCapped"
     "::test_the_fourth_page_is_busy"),
    ("AuthProvider.get_user_async awaited in prepare; tornado.web.Finish "
     "ends the request",
     "_dash_cap_auth (checks the hook at build)",
     "test/test_served_resources.py::TestSessionsAreCapped"
     "::test_a_keyless_client_gets_403_not_503"),
    # WP-30 P1.28b: the Save as SVG action's BokehJS calls.
    ("BokehJS Bokeh.index.find_one(model) (S54's _DASH_SVG_SAVE_JS)",
     "browser test",
     "test/test_export_svg.py::TestInChrome::test_a_failure_is_said_once"),
    ("BokehJS LayoutDOMView.export('svg') (S54's _DASH_SVG_SAVE_JS)",
     "browser test",
     "test/test_export_svg.py::TestInChrome"
     "::test_saved_page_before_and_after_a_move"),
    ("BokehJS CanvasLayer.to_blob() (S54's _DASH_SVG_SAVE_JS)",
     "browser test",
     "test/test_export_svg.py::TestTheBundle"
     "::test_the_calls_exist_in_the_shipped_bokehjs"),
    # WP-31 H2x: the whole-dashboard export's BokehJS calls.
    ("BokehJS LayoutDOMView.export('png').canvas, CanvasLayer.to_blob "
     "(S53's _DASH_COMPOSITE_JS)",
     "browser test",
     "test/test_export_composite.py::TestTheBundle"
     "::test_the_calls_exist_in_the_shipped_bokehjs"),
    # WP-31 H2f (DECISIONS A29): Choices.js reads a MultiChoice label as
    # HTML in the shipped bundle (allowHTML:!0, no override).
    ("Choices.js allowHTML default in MultiChoice",
     "_dash_multi_label",
     "test/test_label_sinks.py::TestMultiChoiceLabels"
     "::test_multichoice_labels_are_text"),
    # WP-31 K6 (D-54e): the tab strips' keyboard script reads Bokeh's
    # header elements in the Tabs view's shadow root.
    (".bk-tab header class (the strip is its parent) and Tabs.active",
     "_dash_tabs_keys_hook (runs _DASH_TABS_KEYS_JS; browser test)",
     "test/test_accessibility.py::TestTheBundle"
     "::test_the_tab_header_class_exists_in_the_bundle"),
    # WP-31 K6: the sliders' handles (noUiSlider's, in Bokeh's slider
    # views) are named by _DASH_SLIDER_NAMES_JS.
    (".noUi-handle (role=slider) in BokehJS's slider views",
     "_dash_slider_names_hook (runs _DASH_SLIDER_NAMES_JS; browser test)",
     "test/test_accessibility.py::TestTheBundle"
     "::test_the_slider_handle_class_exists_in_the_bundle"),
    # S3 batch 3 (D83): the legend title's PNG paint wraps BokehJS's
    # canvas paint of a Legend's title and reads its DOM title element;
    # S3 batch 7: it tells the SVG export's context by its
    # get_serialized_svg, and wraps the key items' paint, reading each
    # entry's label element.
    ("BokehJS Bokeh.Models.Legend default_view: LegendView._draw_title("
     "ctx, canvas_bbox) and title_el; LegendView._draw_legend_items(ctx, "
     "canvas_bbox), entries and label_el; SVGRenderingContext2D."
     "get_serialized_svg",
     "_dash_legend_title_png_hook (runs _DASH_LEGEND_TITLE_PNG_JS; "
     "browser test)",
     "test/test_legend_title_style.py::TestTitlePngHook"
     "::test_the_paint_exists_in_the_bundle"),
    # S3 batch 15: a by() grid's PNG wraps BokehJS's layout export and
    # draws each plot's own export at its canvas's box.
    ("BokehJS Bokeh.Models.GridPlot default_view: LayoutDOMView.export("
     "type, hidpi), the clear layer of the export one prototype up, "
     "child_views, bbox and el; PlotView canvas_view.bbox; CanvasLayer "
     "ctx and pixel_ratio",
     "_dash_by_png_hook (runs _DASH_BY_PNG_JS; browser test)",
     "test/test_toolbar.py::TestTheByPng"
     "::test_the_export_exists_in_the_bundle"),
    # S3 batch 17: a right-hand y title read upward wraps BokehJS's paint
    # of an axis title and asks each plot view to paint again.
    ("BokehJS Bokeh.Models.LinearAxis default_view: AxisView."
     "_draw_axis_label(ctx, extents, tick_coords), _axis_label_view."
     "graphics(), bbox, panel (side, face, get_label_angle_heuristic), "
     "visuals.axis_label_text, plot_view.base_font_size; TextBox position "
     "(x_anchor, y_anchor) and align; PlotView frame and request_paint; "
     "Bokeh.index, child_views and renderer_views",
     "_dash_axis_title_up_hook (runs _DASH_AXIS_TITLE_UP_JS; browser test)",
     "test/test_y2_title_place.py::TestTheHook"
     "::test_the_draw_exists_in_the_bundle"),
    # A y axis's upright tick labels are centred on their ticks: the
    # paint of the oriented labels asks the panel for "center".
    ("BokehJS Bokeh.Models.LinearAxis default_view: AxisView."
     "_draw_oriented_labels(ctx, labels, coords, orient, standoff, "
     "visuals), panel (side, get_label_text_heuristics: vertical_align, "
     "align); PlotView frame and request_paint; Bokeh.index, child_views "
     "and renderer_views",
     "_dash_axis_label_mid_hook (runs _DASH_AXIS_LABEL_MID_JS; browser "
     "test)",
     "test/test_y2_title_place.py::TestUprightTickLabels"
     "::test_the_draw_exists_in_the_bundle"),
)


def _dash_bokeh_window(version):
    """Where a bokeh version falls in the verified window (WP-30 P1.30):
    ``"below"`` the floor, ``"verified"`` (its major.minor is one of
    ``_DASH_BOKEH_VERIFIED``; A104), ``"above"`` (any other at or past the
    floor: a release candidate or dev build of an unverified minor
    included) or ``"unknown"`` (no major.minor can be read).  Only the
    first 40 characters are read, so a hostile metadata string costs
    nothing (M9)."""
    import re
    m = re.match(r"(\d+)\.(\d+)", str(version or "")[:40])
    if not m:
        return "unknown"
    mm = (int(m.group(1)), int(m.group(2)))
    if mm < _DASH_BOKEH_FLOOR:
        return "below"
    if mm in _DASH_BOKEH_VERIFIED:
        return "verified"
    return "above"


def _dash_bokeh_check(version=None):
    """``(refusal, note)`` for the running bokeh (WP-30 P1.30, M9).

    Threat: a bokeh whose text sinks were never checked for injection run
    with no word, and one older than the floor run with unknown behaviour.
    Below the floor the refusal names the version, the floor and
    dash_setup; above the window the note does, and the dashboard is
    drawn; inside it both are "".  ``version`` None reads
    ``bokeh.__version__``.  The shown version is at most 40 printable
    characters.  The note names no interpreter, so ``main()`` and the
    served app (which carries this function) say the same text, and
    ``dash serve``'s relay does not repeat it.
    """
    import sys
    if version is None:
        bk = sys.modules.get("bokeh")
        if bk is None:
            try:
                import bokeh as bk
            except Exception:
                bk = None
        version = getattr(bk, "__version__", None)
    shown = "".join(c for c in str(version)[:40] if c.isprintable())
    rng = "bokeh>=%d.%d,<%d.%d" % (_DASH_BOKEH_FLOOR + _DASH_BOKEH_CEIL)
    ver = ", ".join("%d.%d" % p for p in _DASH_BOKEH_VERIFIED)
    where = _dash_bokeh_window(version)
    if where == "below":
        exe = "".join(c for c in str(sys.executable or "python")[:300]
                      if c.isprintable())
        return ("dash: bokeh %s at %s is older than %d.%d, the oldest bokeh "
                "dash runs with; run dash_setup, which installs %s"
                % ((shown, exe) + _DASH_BOKEH_FLOOR + (rng,))), ""
    if where == "above":
        return "", ("dash: bokeh %s is newer than the bokeh releases dash was "
                    "verified on (%s); the dashboard is drawn, but its look "
                    "and whether text from your data stays inert are "
                    "unverified; dash_setup installs %s" % (shown, ver, rng))
    if where == "unknown":
        return "", ("dash: the installed bokeh's version (%s) could not be "
                    "read, so dash cannot tell whether it was verified on it "
                    "(%s); run dash_setup" % (shown, ver))
    return "", ""


# ---------------------------------------------------------------------------
# Optional scientific dependencies
# ---------------------------------------------------------------------------
# The resample count of ``_bootstrap_ci``, used only as the LinAlgError
# fallback of the CI layers (a singular design); every band is otherwise
# analytic, from the fit's standard errors.
_N_BOOT_DEFAULT = 200

# Stata's factory default confidence level.  dash.ado serializes the SESSION
# value of c(level), so `set level 90` is honoured; this is only the fallback
# for a spec that predates that (an older dash.ado against a newer renderer).
_DEFAULT_LEVEL = 95.0


def _dash_float_values(col, coerce: bool = False) -> "np.ndarray":
    """*col* as a float array; a date column as epoch MILLISECONDS.

    Every layer that computes from a column read it with
    ``np.asarray(col, dtype=float)``, which reads a datetime64 column in
    its own unit and turns NaT into -9.2e18 (int64's minimum), not NaN.
    Measured 24sep2026: over a %td x variable, a fit, smoother, density,
    histogram, area, spike or range layer beside a scatter was drawn in
    NANOseconds under pandas 2.3 and in microseconds under 3.0 -- a million
    or a thousand times off the axis the scatter is drawn on in
    milliseconds -- and one missing date drew it out to -9.2e18.  A date
    column is held in milliseconds now, and this reads it in them, NaT as
    NaN; any other column is read exactly as before.

    Args:
        col:    A list, array or Series.
        coerce: Read a non-date column as ``pd.to_numeric(...,
                errors="coerce")`` does -- text as NaN -- rather than
                raising.

    Returns:
        A float64 array.
    """
    try:
        arr = (col.to_numpy() if isinstance(col, pd.Series)
               else np.asarray(col))
    except ValueError:
        # A ragged column numpy will not shape; read element by element.
        arr = np.empty(len(col), dtype=object)
        arr[:] = list(col)
    if arr.dtype.kind == "M":
        out = arr.astype("datetime64[ms]").astype(np.int64).astype(float)
        out[np.isnat(arr)] = np.nan
        return out
    if coerce:
        return np.asarray(pd.to_numeric(pd.Series(arr), errors="coerce"),
                          dtype=float)
    # The array already made, not the list read a second time: the same
    # values and the same refusals as np.asarray(col, dtype=float).
    return arr.astype(float, copy=False)


def _dash_literal_to_ms(values, kind):
    """A literal coordinate's Stata *values* of a date *kind* as epoch ms,
    for every year a browser can draw (WP-30 P1.23a, A77).

    ``%td`` days times 86,400,000 after 01jan1960; ``%tc``/``%tC``
    milliseconds after it; a period kind placed at its period's start by
    civil-calendar arithmetic, a fraction linearly between that start and
    the next.  Inside Stata's dates it equals :func:`_dash_units_to_axis`
    exactly; outside them (01jan0100 to 31dec9999) it keeps going, as
    twoway draws ``scatteri 1300 99999999``.  NaN for a missing or text
    value, an unknown kind, or a result that is not finite or past
    ``_DASH_JS_MS_LIMIT``.  Never raises and never warns.  The values are
    read here; the rule is the page's ``dash_literal_to_ms``, a column in
    one call (ARCH-4 task 5a: its period starts are the page's civil
    calendar, ``dash_period_start_days``).

    Returns:
        A float64 array.
    """
    try:
        v = np.asarray(values, dtype=float)
    except (TypeError, ValueError):
        v = np.asarray(pd.to_numeric(pd.Series(list(values), dtype=object),
                                     errors="coerce"), dtype=float)
    v = np.atleast_1d(v).astype(float)
    if kind not in ("td", "tc", "tC", "tw", "tm", "tq", "th", "ty"):
        return np.full(v.shape, np.nan)
    return np.asarray(_dash_js_map("dash_literal_to_ms", v.ravel(), kind,
                                   arrays="numpy"),
                      dtype=float).reshape(v.shape)


def _dash_read_data_json(text):
    """Parse the data file, each number as Stata holds it.

    Stata holds every number as a double, or as missing: nothing beyond a
    double's range (about 8.99e307), no infinity and no NaN.  Python's
    reader made an integer literal an int of any size, so a hand-written or
    corrupted file holding a 401-digit integer stopped ``pd.DataFrame``
    with OverflowError, and one past 4,300 digits stopped the reader itself
    with ValueError, in both loaders (BUGS.md, "A 401-digit integer in the
    data file stops both loaders").  dash's own writer writes every number
    as a double, so this changes nothing it writes.

    * An integer of at most 17 characters within +/-2^53 stays an int (the
      file's counts, and an old file's integer values, keep their type; a
      double holds each exactly).  Any other integer is the double nearest
      to it, as Stata would hold it -- ``float()`` of the digits, which is
      linear in their number and has no length limit.
    * A value beyond a double's range, and the literals ``NaN``,
      ``Infinity`` and ``-Infinity`` (which Python's reader accepts), are
      missing, ``None``.

    Args:
        text: The file's text (``str`` or UTF-8 ``bytes``).

    Returns:
        The parsed JSON.
    """
    def _double(s):
        v = float(s)
        return v if math.isfinite(v) else None

    def _integer(s):
        if len(s) <= 17:
            v = int(s)
            if -9007199254740992 <= v <= 9007199254740992:
                return v
        return _double(s)

    doc = json.loads(text, parse_int=_integer, parse_float=_double,
                     parse_constant=lambda _name: None)
    # The column layout's binary numbers decoded first (WP-32, G3b), so
    # the extended missing letters join columns of the file's length.
    _dash_decode_columns(doc.get("StataJSON", doc)
                         if isinstance(doc, dict) else None)
    return _dash_attach_missing_codes(doc)


def _dash_pack_column(values):
    """One numeric variable as the column layout writes it (WP-32, G3b).

    *values* is the column, ``None`` for each missing value (``.`` and
    ``.a`` to ``.z`` alike; the letters travel in ``extendedMissing``).
    Returns ``{"dtype": "<f4" | "<f8", "base64": text}``: the values as
    little-endian float64, each missing one a NaN (Stata holds none), or as
    float32 when every value is exactly a float32 -- a byte, int or float
    variable always is -- so the column reads back bit for bit as Stata
    holds it either way.
    """
    arr = np.array(values, dtype=np.float64)
    with np.errstate(over="ignore", invalid="ignore"):
        small = arr.astype("<f4")
    out = (small if np.array_equal(small.astype(np.float64), arr,
                                   equal_nan=True) else arr.astype("<f8"))
    return {"dtype": out.dtype.str,
            "base64": base64.b64encode(out.tobytes()).decode("ascii")}


#: WP-35 DT-19: the default working-column prefix, and this module's own.
#: dash.ado names its columns with a prefix no variable of the data starts
#: with (``_dash_prefix`` in the spec); every column a renderer makes is
#: formed from ``_DASH_RP`` below, and a spec whose prefix is not the
#: default is rendered by a copy of this module run with ``_DASH_RP_SEED``
#: set to it (``_dash_module_for``), so no column dash makes is a name the
#: data hold.
_DASH_RP_DEFAULT = "__dash"
_DASH_RP = globals().get("_DASH_RP_SEED") or _DASH_RP_DEFAULT

#: The text column an extended missing value's letter travels in beside its
#: variable (WP-31 G1): ``__dashm_<var>``, "" or "a" to "z" in each row.
_DASH_CODE_PREFIX = _DASH_RP + "m_"

#: The column a carried user variable takes when a derived key of its name
#: is taken (WP-31 G3): ``__dashu_<var>``.
_DASH_USER_ALIAS_PREFIX = _DASH_RP + "u_"

_DASH_CODE_LETTERS = frozenset("abcdefghijklmnopqrstuvwxyz")


def _dash_attach_missing_codes(doc):
    """Move the data file's ``extendedMissing`` key into the rows (WP-31 G1),
    or into the columns of the column layout (WP-32, G3b).

    The writer writes an extended missing value ``.a`` as missing like
    ``.`` (the text ``"null"`` in the row layout, a NaN in the column
    layout) and records each letter in ``extendedMissing``: ``{var: {row
    index: letter}}``.  Each such variable gains a text column
    ``__dashm_<var>`` holding ``""`` or the letter, listed as a string
    variable, so both loaders read it as they read any other column.  A letter that is not ``a``-``z``, a row index
    out of range, a string variable and a variable not in the file are
    ignored.  Returns *doc*, changed in place.
    """
    sj = doc.get("StataJSON", doc) if isinstance(doc, dict) else None
    if not isinstance(sj, dict):
        return doc
    ext = sj.pop("extendedMissing", None)
    if not isinstance(ext, dict) or not ext:
        return doc
    names = sj.get("variableNames")
    values = sj.get("values")
    # The column layout (WP-32, G3b): decoded columns, no rows.
    columns = (sj.get("columns") if "dataFormat" in sj
               and isinstance(sj.get("columns"), dict) else None)
    if not isinstance(names, list) or (
            columns is None and not isinstance(values, list)):
        return doc
    flags = [sj[k] for k in ("variableIsString", "variableTypeIsString")
             if isinstance(sj.get(k), dict)]
    if not flags:
        sj["variableIsString"] = {}
        flags = [sj["variableIsString"]]
    n = len(values) if columns is None else int(sj["numberOfRecords"])
    for var, codes in ext.items():
        col = _DASH_CODE_PREFIX + str(var)
        if (var not in names or col in names or not isinstance(codes, dict)
                or any(f.get(var) for f in flags)):
            continue
        good = {}
        for k, c in codes.items():
            try:
                i = int(k)
            except (TypeError, ValueError):
                continue
            if 0 <= i < n and isinstance(c, str) and c in _DASH_CODE_LETTERS:
                good[i] = c
        if not good:
            continue
        if columns is not None:
            columns[col] = [good.get(i, "") for i in range(n)]
        for i, row in enumerate(values if columns is None else ()):
            if isinstance(row, dict):
                row[col] = good.get(i, "")
            elif isinstance(row, list):
                row.append(good.get(i, ""))
        names.append(col)
        for f in flags:
            f[col] = True
    return doc


def _dash_with_codes(cols, columns):
    """*cols* followed by the code column of each that has one in
    *columns* (WP-31 G1): a variable's extended missing letters travel in
    every source that carries the variable."""
    cols = list(cols)
    have = set(map(str, columns))
    return cols + [_DASH_CODE_PREFIX + str(c) for c in cols
                   if _DASH_CODE_PREFIX + str(c) in have
                   and _DASH_CODE_PREFIX + str(c) not in cols]


def _dash_column_values(col):
    """One column as a ColumnDataSource holds it: a date column as its
    datetime64 array, any other as a list.

    ``tolist()`` made a date column Timestamps with a NaT for each missing
    value, and Bokeh writes a NaT in a list as a bare NaN, which JSON
    refuses; an array goes out as binary, NaT as NaN, which BokehJS reads
    as a missing value (the saved renderer's ``_make_source`` rule).
    """
    if pd.api.types.is_datetime64_any_dtype(col):
        return pd.Series(col).to_numpy()
    return col.tolist() if hasattr(col, "tolist") else list(col)


def _dash_spec_field(spec):
    """The field name of a coordinate spec, or None for a value spec."""
    if isinstance(spec, str):
        return spec
    if isinstance(spec, dict):
        f = spec.get("field")
        return f if isinstance(f, str) else None
    f = getattr(spec, "field", None)
    return f if isinstance(f, str) else None


# ---------------------------------------------------------------------------
# Module-level constants
# ---------------------------------------------------------------------------

# Number of data points above which WebGL rendering is used.
#
# Deliberately a constant, not derived: it is a property of the BROWSER, not
# of the data or of anything the user typed.  Below roughly this many glyphs
# the canvas backend draws faster and renders text more crisply; above it the
# canvas backend drops frames while panning.  There is nothing in a Stata
# dataset that could tell dash where that crossover is.
# Dataset size, in CELLS (rows x columns), above which dash says the output
# will be large.
#
# Deliberately a REPORT rather than a refusal: the user may well mean it,
# and `twoway' does not refuse to plot a million points either.  There is
# no refusal: a dashboard has no size cap (maintainer decision P4-3).  The
# number is calibrated, not guessed -- a million cells is about 24 MB of standalone
# HTML and a comparable base64 payload in a served app. Below it sit every
# dataset that ships with Stata: auto is 888 cells, nlsw88 is 38,182.
_LARGE_DATASET_CELLS = 1_000_000

# Measured bytes of standalone HTML per data cell, used only to put a figure
# in the warning above. It is an order-of-magnitude estimate, not a promise.
# Measured 23sep2026 on two random normal columns: 2,000,000 cells gave
# 47.6 MB and 4,000,000 gave 94.9 MB, 23.8 bytes a cell.  It was 34 when the
# page carried a second copy of the data per filter.
_HTML_BYTES_PER_CELL = 24


def _report_dataset_shape(rows, cols, mode, stacklevel=3, extra=0):
    """Say so, once, when a dataset will make an unwieldy dashboard.

    Neither renderer bounded or reported this before WP-19. Measured by the
    adversarial pass: 2,000,000 rows by 2 columns rendered to 90.6 MB of
    HTML at 1.71 GB RSS with rc 0 and nothing said, and the served app
    embeds the same data base64 and rebuilds the frame on every session.
    The user finds out when the file will not open, and a Stata user has
    no way to know in advance -- `dash scatter y x' looks the same on 74
    observations and on ten million.

    ``rows``/``cols`` are the shape known without building a frame (the
    served builder counts its JSON rather than parsing one; the saved
    renderer passes the rows and columns its page plan holds
    (_dash_embed_plan)).  ``extra`` is added to the count as it is.
    """
    cells = int(rows) * int(cols) + int(extra)
    # Above the threshold, as the constant and dash.sthlp say: this said so
    # AT 1,000,000 as well.
    if cells <= _LARGE_DATASET_CELLS:
        return
    mb = cells * _HTML_BYTES_PER_CELL / 1_000_000.0
    # Not "use an if qualifier": dash exports every observation of the
    # variables it uses and applies qualifiers itself.  A saved page holds
    # only the rows its graphs, cards and filters select (WP-29 P0.11; the
    # saved renderer passes that count), while the served app's file holds
    # every row (the builder counts them all), and the renderer holds them
    # all in memory either way -- so the advice is to reduce the data.
    warnings.warn(
        f"dash: {rows:,} observations on {cols} variables is a large "
        f"dataset to embed; this {mode} will be roughly {mb:,.0f} MB and "
        f"slow to open. dash exports every observation of the variables it "
        f"uses, so reduce the data in memory first (keep, drop, sample or "
        f"collapse, inside preserve/restore).",
        UserWarning, stacklevel=stacklevel,
    )


# ---- Resource limits (ROADMAP WP-19) ----------------------------------------
#
# Every count that decides how MUCH dash builds has a ceiling: no option
# value or registry can make the output unbounded, and the size of the data
# is not limited (P4-3) (CLAUDE.md rule 3).  Each limit is a default the user can move for the
# session with a global macro, up to a hard ceiling nothing can move, and
# every clamp names the limit and the global that raises it.
#
# Measured on this machine, 23sep2026, standalone unless marked:
#
# Chrome holds no string past ~512 MB (measured 23sep2026); a dashboard has no size cap (P4-3).
#   filter_options  a dropdown on 200,000 distinct values: 200,001 options,
#                   38.8 MB of page, a 14.8 MB served app, 954 MB RSS.  A
#                   list past a thousand entries cannot be read, so a numeric
#                   variable gets a range slider instead.
#   by_groups       by() on 300 groups: 8.4 s; on 1,000: 29.2 s, 7.3 MB and
#                   1,000 figures.
#   graphs          300 graphs: 7.9 s and 4.0 MB.
#   tabs            3,000 tabs: 14.4 s and 3.9 MB.
#   filters         each filter is a widget and a callback over every source.
#   plots           `scatter v1-v5000 x' is 5,000 renderers in one figure.
#
# key: (default, ceiling, the global macro that moves it).  dash.ado keeps
# the same table (_dash_limit) and writes any global the user set into
# build_options["limits"]; test_resource_limits.py checks the two agree.
_DASH_LIMITS = {
    "graphs":         (100, 1_000, "dash_max_graphs"),
    # Image panels in the registry (WP-33 33-06); no byte bound (A-18).
    "images":         (100, 1_000, "dash_max_images"),
    "plots":          (100, 1_000, "dash_max_plots"),
    "filter_options": (1_000, 100_000, "dash_max_filter_options"),
    "by_groups":      (100, 1_000, "dash_max_by_groups"),
    "tabs":           (50, 500, "dash_max_tabs"),
    "filters":        (20, 200, "dash_max_filters"),
    # xline()/yline() positions times by() panels (WP-30 P1.21a, A68).
    "reflines":       (10_000, 100_000, "dash_max_reflines"),
    # text() and ttext() points times by() panels (WP-30 P1.10, A28).
    "added_text":     (1_000, 100_000, "dash_max_added_text"),
    # The rows a graph's data table lists at most (WP-31 H2t).
    "table_rows":     (1_000, 100_000, "dash_max_table_rows"),
}
#: WP-52 EN-3 (M12): the soft caps -- above the cap dash notes and draws,
#: and nothing is refused: (cap, ceiling, global, the noun of the note).
#: dash.ado's twin is _dash_limit_table's warn rows.  bar_shapes is
#: 10,000: graph bar's pages measured in a browser (WP-52 GB-5), the
#: largest count that draws in under 2 seconds.
_DASH_WARN_LIMITS = {
    "bar_shapes": (10_000, 1_000_000, "dash_max_bar_shapes", "shapes"),
    # WP-53 MG-2 (D104): a matrix's scatter cells; more than twelve
    # variables is over it.
    "matrix_panels": (132, 100_000, "dash_max_matrix_panels", "panels"),
    # WP-60 (D147): a network's nodes under the force layout, which takes
    # 5 seconds at 2,000 here, and its links, which a browser draws
    # (measured in the trial run of 15dec2026).
    "network_nodes": (2_000, 1_000_000, "dash_max_network_nodes", "nodes"),
    "network_edges": (20_000, 10_000_000, "dash_max_network_edges", "links"),
    # WP-60: the corners of a map's areas, which the page holds and a
    # browser draws.
    "map_vertices": (200_000, 20_000_000, "dash_max_map_vertices",
                     "vertices"),
}
#: WP-29 P0.17 (M3): what a marked layer's legend key gains, by kind.
_DASH_STALE_SUFFIX = {"fit": " (unfiltered)", "bins": " (bins unfiltered)",
                      "grid": " (grid unfiltered)",
                      "groups": " (groups unfiltered)"}

#: WP-31 H2t: a graph's data table.  Its text columns are
#: ``__dash_tbl_<var>`` (the variable's display text, one per row, carried
#: by the graph's own source so a filter move rewrites them with the rows);
#: the note under a capped table is this fixed text; the toggle shows and
#: hides the table and the note, then asks the table to lay itself out
#: again (SlickGrid measures nothing while hidden).
_DASH_TABLE_PREFIX = _DASH_RP + "_tbl_"

#: WP-45 ST-7: the parser a leaf style name the static readers do not know
#: (lwidth(zqw), lpattern(zqpat), mcolor(mine) ...) is looked up in, as a
#: ``<class>-<name>.style`` file on the ado-path or a row embedded at
#: registration (``SchemeParser.leaf_value``).  Set by
#: ``DashRenderer.render`` to the build's parser and by the served app to
#: its own (written ``[None]``: no parser or path is written into an app);
#: every parser of one build reads the same files, so one is enough.
_DASH_LEAF_SOURCE: list = [None]

#: WP-31 B5b (D-18 risk 1): the most dots one dot layer draws.  twoway
#: draws ndots() per observation and end (75 by default); above this many in
#: all the rows are drawn with fewer dots, and the note says how many.
_DASH_DOTS_MAX = 2_000_000


class DashLimitError(ValueError):
    """A dashboard over a limit dash refuses rather than clamps."""


class DashSpecError(ValueError):
    """A spec dash refuses to draw because a plot names a string variable.

    twoway refuses a string x or y with r(109) -- its own varlist parsers
    declare ``numeric`` (twoway_yxview_parse.class; histogram.ado and
    kdensity.ado declare ``varname(numeric)``) -- and dash.ado's four
    varlist parsers do the same before a spec is even built (GAPS2 G2).
    This is the renderer's twin, for a spec that reached a renderer another
    way: a hand-written spec, or one dash.ado wrote before this check
    existed.
    """


def _dash_limits(build_options, kind="refuse"):
    """``{key: effective limit}`` for every key of :data:`_DASH_LIMITS`,
    or, with ``kind="warn"``, ``{key: effective cap}`` for every key of
    :data:`_DASH_WARN_LIMITS` (WP-52 EN-3).

    ``build_options["limits"]`` carries only the globals the user set.  Each
    value is re-checked here -- the spec is a file, and a hand-edited one
    must not lift a ceiling -- and one that is not a whole number from 1 to
    the ceiling is named and replaced by the default.
    """
    raw = (build_options or {}).get("limits") if isinstance(
        build_options, dict) else None
    if not isinstance(raw, dict):
        raw = {}
    out = {}
    table = _DASH_WARN_LIMITS if kind == "warn" else _DASH_LIMITS
    for key, (default, ceiling, glob, *_noun) in table.items():
        out[key] = default
        if key not in raw:
            continue
        val = raw[key]
        ok = False
        if isinstance(val, bool):
            ok = False
        elif isinstance(val, int):
            ok = True
        elif isinstance(val, float) and val.is_integer():
            val, ok = int(val), True
        elif isinstance(val, str) and re.fullmatch(r"[0-9]{1,9}", val):
            # ASCII digits only, as dash.ado takes them: str.isdigit()
            # passes a superscript two, which int() then refuses, and an
            # Arabic-Indic three, which int() reads as 3 (WP-20).
            val, ok = int(val), True
        if ok and 1 <= val <= ceiling:
            out[key] = val
        else:
            _dash_warn_once(
                ("limit", key, repr(val)[:40]),
                f"dash: {glob} must be a whole number from 1 to "
                f"{ceiling:,}; {_dash_display(str(val))!r} is not, so "
                f"{default:,} is used.", stacklevel=3)
    return out


def _dash_limit_hint(key, verb="raise the limit", start=False):
    """``"set global dash_max_X to <verb> (at most N)"`` for one limit;
    ``start`` capitalises it to open a sentence."""
    _default, ceiling, glob = _DASH_LIMITS[key]
    return (f"{'Set' if start else 'set'} global {glob} to {verb} "
            f"(at most {ceiling:,})")


def _dash_soft_cap(key, n, build_options=None, noun=None):
    """``True``, and one note a render, when *n* is over the soft cap *key*
    (WP-52 EN-3, M12): ``dash: <n> <things> may be slow in the browser
    (over <cap>)``.  Nothing is refused, and at or under the cap nothing is
    said.  The cap is :data:`_DASH_WARN_LIMITS`'s, or the value the user
    set (``build_options["limits"]``); *noun* names the things in place
    of the table's word (a dot graph's "dots")."""
    cap = _dash_limits(build_options, kind="warn")[key]
    if n <= cap:
        return False
    _dash_warn_once(
        ("softcap", key),
        f"dash: {n:,} {noun or _DASH_WARN_LIMITS[key][3]} may be slow in "
        f"the browser (over {cap:,})", stacklevel=3)
    return True


def _dash_refuse_string_plot_vars(spec, string_vars, mode):
    """Raise :class:`DashSpecError` when a plot names a string variable.

    twoway refuses this with r(109) before it draws anything (GAPS2 G2);
    dash.ado's four varlist parsers now refuse it the same way, so this is
    for a spec that reached a renderer another way.  Only the plot-variable
    keys of :data:`DashRenderer._VAR_KEYS` are checked: ``colorvar()``,
    ``mlabel()``, ``hover()`` and ``by()`` take a string variable and are
    never refused here.

    Args:
        spec:        The parsed master spec (``{"graphs": [...], ...}``).
        string_vars: The names dash knows to be Stata string variables.
        mode:        ``"dashboard"`` or ``"server app"``, for the message.
    """
    if not string_vars:
        return
    for g in (spec or {}).get("graphs", []) or []:
        if not isinstance(g, dict):
            continue
        for p in g.get("plots", []) or []:
            if not isinstance(p, dict):
                continue
            ptype = p.get("type", "")
            for key in DashRenderer._VAR_KEYS:
                v = p.get(key)
                if v and v in string_vars:
                    raise DashSpecError(
                        f"dash: this {mode} names the string variable "
                        f"{_dash_display(v)!r} as a plot variable of a "
                        f"{_dash_display(ptype)} layer; twoway takes "
                        f"numeric variables there (r(109)). colorvar(), "
                        f"mlabel(), hover() and by() take a string "
                        f"variable.")

def _dash_is_stata_name(name):
    """True for a Stata variable or label-set name -- letters (Unicode
    ones too, as Stata 14 allows), digits and underscores, not led by a
    digit, 32 characters at most -- and nothing else: what the writer lets
    into the Stata commands it runs.  No quote, backtick, dollar sign,
    blank or brace passes."""
    return (isinstance(name, str) and 0 < len(name) <= 32
            and name.isidentifier())


def _dash_label_ccl(text, sfi):
    """*text*, a variable or value label, with each ``{ccl name}`` read as
    c(name), as twoway draws it (WP-31 E9, smcl_more_truth.json
    varlabel.ytitle, varlabel.legend, valuelabel.xlabel).  The label goes
    through Mata's ``_dash_gt_ccl`` -- the rule dash.ado applies to the
    graph's options -- in a global made for the read and dropped at once;
    a label without ``ccl`` is returned untouched and nothing runs.  The
    label is never part of a command."""
    if "ccl" not in text or "{" not in text:
        return text
    g = "_dashccl" + secrets.token_hex(6)
    sfi.Macro.setGlobal(g, text)
    try:
        sfi.SFIToolkit.stata(
            f'quietly mata: st_global("{g}", _dash_gt_ccl(st_global("{g}")))')
        return str(sfi.Macro.getGlobal(g))
    finally:
        sfi.SFIToolkit.stata(f"capture macro drop {g}")


def _dash_strl_first_binary(v, nobs, sfi):
    """The first observation (1-based) at which strL variable *v* holds
    binary data, or 0 (WP-31 G3c).

    One Mata pass: ``strpos(st_sdata(., v), char(0))`` over the whole
    column, the first hit or ``st_nobs() + 1`` stored in a scalar made for
    the read and dropped at once.  *v* is a Stata name the caller checked
    (:func:`_dash_is_stata_name`), so it is safe in the command.
    """
    tk = sfi.SFIToolkit
    nm = _DASH_RP + "bin" + secrets.token_hex(6)
    tk.stata(f'quietly mata: st_numscalar("{nm}", min((selectindex(strpos('
             f'st_sdata(., "{v}"), char(0)) :> 0) \\ st_nobs() + 1)))')
    try:
        got = sfi.Scalar.getValue(nm)
    finally:
        tk.stata(f"capture scalar drop {nm}")
    first = int(got) if got is not None and got == got else 0
    return first if 0 < first <= nobs else 0


def _dash_write_stata_data(path, varnames, sfi=None):
    """Write the data file both renderers read, from the data in memory.

    Called by dash.ado's ``_dash_write_data`` through Stata's own Python,
    in place of ``jsonio out``.  jsonio's ado returns the JSON it wrote in a
    macro and expands it inside compound quotes, so a value, a value label
    or a variable label holding an unclosed compound quote or a lone
    backtick stopped every export with r(132), and one holding the closing
    pair or a lone apostrophe with r(109) -- whatever the qualifier; and it
    wrote every strL as the text ``"null"``, flagged as a number (measured
    24sep2026, test_string_values.cscript).  Here each value is read by
    value through the Stata Function Interface and written by ``json``: no
    value passes through a macro, and every string Stata holds as text --
    quotes, backticks, dollar signs, backslashes, control bytes, any UTF-8
    -- arrives as Stata holds it.

    The layout is jsonio's metadata, key for key, with the values by
    column (WP-32, GAPS3 G3b): ``dataFormat`` (:data:`_DASH_DATA_FORMAT`)
    and ``columns``, one entry a variable -- a string variable the list of
    its texts, any other its values as one base64 string of little-endian
    float64 or, where every value is exactly one, float32, each missing
    value a NaN (:func:`_dash_pack_column`).  jsonio's ``values``, one
    object per observation repeating every name, took 19.8 MB for a
    million values where the columns take 8.0 MB (measured 19oct2026);
    both loaders still read it.  Then ``variableIsString`` (a strL too),
    ``variableNames``,
    ``variableLabels``, ``valueLabelNames``, ``valueLabels`` (keyed by
    variable, each label keyed by its value as text, an extended missing
    value by jsonio's code, :func:`_dash_label_key`), ``numberOfRecords``,
    ``numberOfVariables``, ``firstRecordId``, ``lastRecordId`` and
    ``variableIndices``.  A number is its stored value whatever its display
    format; the formats travel in the spec.

    Text that is not UTF-8, which no page can carry -- in a value, a
    variable label or a value label -- is read through Stata's own
    ``ustrfix()``, each invalid sequence U+FFFD as jsonio wrote it, and a
    note names where (test_adversarial.cscript P20-28 draws such data).  A
    binary strL, which is not text, is refused (jsonio wrote "null").  The
    names in the Stata commands those reads run are checked to be Stata
    names first (:func:`_dash_is_stata_name`).

    Args:
        path:     The file to write, replaced.
        varnames: The variables, blank-separated, as Stata stores them; a
                  name given twice is written once.
        sfi:      The Stata Function Interface module; ``None`` imports
                  Stata's own (a test hands in a stand-in).

    Returns:
        ``""`` when the file was written, else the refusal, one line that
        names the variable, for dash.ado to show; no file is written then.
        A note about text that is not UTF-8 is shown, not returned.
    """
    if sfi is None:
        import sfi  # noqa: F811 -- Stata's own module, present in Stata only
    data, vlab, tk = sfi.Data, sfi.ValueLabel, sfi.SFIToolkit
    names = list(dict.fromkeys(str(varnames).split()))
    nobs = int(data.getObsTotal())
    # Names reach a Stata command below (the ustrfix() reads), so each must
    # be a Stata name and nothing else; dash.ado hands in unab's names.
    for v in names:
        if not _dash_is_stata_name(v):
            return f"dash: {v!r} is not a variable name the export can read."

    def _note(what):
        # What is named is a Stata name, never the text itself.  Printed as
        # twoway prints its notes (WP-30 P1.26a).
        _dash_emit_note(f"dash: {what} holds text that is not valid "
                        f"UTF-8; each invalid byte is shown as the replacement "
                        f"character, as ustrfix() shows it.  Translate the data "
                        f"first to show it as written: help unicode translate.",
                        sfi=sfi)

    def _column(v, **kw):
        # One variable comes back as a flat list, one value per observation.
        got = data.get(var=v, **kw) if nobs else []
        return got if isinstance(got, list) else [got]

    # An extended missing value's letter (WP-31 G1) is read from its
    # display text: sfi's numeric reads give a byte or int .a as ".", as
    # 8.988e307 (measured 16oct2026), so only the text keeps it.  None
    # when the interface cannot write a value (a test's stand-in).
    _codes = callable(getattr(data, "getFormattedValue", None))
    is_str, cols, storage_types, extended = {}, {}, {}, {}
    for v in names:
        is_str[v] = bool(data.isVarTypeString(v))
        # byte int long float double str# strL: the display-format writer
        # widens a float to the double Stata holds it as (WP-28 S04).
        storage_types[v] = str(data.getVarType(v))
        if not is_str[v]:
            # Every missing value, . and .a to .z, as None, then a NaN in
            # the column's binary array (WP-32, G3b; _dash_pack_column).
            _vals = _column(v, missingval=None)
            cols[v] = _dash_pack_column(_vals)
            # An extended missing value keeps its letter in a parallel
            # key, extendedMissing (WP-31 G1): each missing row's text read
            # once, so the cost is the missing rows'.
            if _codes:
                _j = int(data.getVarIndex(v))
                _ext = {}
                for i, x in enumerate(_vals):
                    if x is None:
                        t = str(data.getFormattedValue(_j, i, False)).strip()
                        if (len(t) == 2 and t[0] == "."
                                and t[1] in _DASH_CODE_LETTERS):
                            _ext[str(i)] = t[1]
                if _ext:
                    extended[v] = _ext
            continue
        try:
            vals = _column(v)
        except (UnicodeDecodeError, SystemError):
            # Read through Stata's own ustrfix(), into a variable made for
            # the read and dropped at once: each invalid sequence becomes
            # U+FFFD, as jsonio wrote it, and the page is drawn.
            tmp = _DASH_RP + "fix" + secrets.token_hex(6)
            tk.stata(f"quietly generate strL {tmp} = ustrfix({v})")
            try:
                vals = _column(tmp)
            finally:
                tk.stata(f"capture drop {tmp}")
            _note(f"string variable {v}")
        if data.isVarTypeStrL(v):
            # WP-31 G3c: one Mata pass over the variable, where every
            # observation had its own StrLConnector (0.74 s a million rows
            # against 0.05 s, measured 18oct2026).  A strL is binary when it
            # holds a NUL byte -- StrLConnector.isBinary() agreed on text,
            # high bytes, an embedded char(0) and a fileread() binary,
            # measured -- and st_sview() takes no strL, so st_sdata() reads
            # it.  The first such observation, or _N + 1 for none, comes
            # back through a scalar made for the read and dropped at once.
            first = _dash_strl_first_binary(v, nobs, sfi)
            if first:
                return (f"dash: strL variable {v} holds binary data in "
                        f"observation {first}, which is not text a "
                        f"dashboard can show.  Drop it or replace that "
                        f"value first.")
        cols[v] = [str(x) for x in vals]

    var_labels, label_names, value_labels = {}, {}, {}
    for v in names:
        try:
            var_labels[v] = str(data.getVarLabel(v))
        except (UnicodeDecodeError, SystemError):
            g = "_dashfix" + secrets.token_hex(6)
            tk.stata(f'quietly mata: st_global("{g}", '
                     f'ustrfix(st_varlabel("{v}")))')
            try:
                var_labels[v] = str(sfi.Macro.getGlobal(g))
            finally:
                tk.stata(f"capture macro drop {g}")
            _note(f"the variable label of {v}")
        var_labels[v] = _dash_label_ccl(var_labels[v], sfi)
        lab = "" if is_str[v] else str(vlab.getVarValueLabel(v) or "")
        if not lab or not _dash_is_stata_name(lab):
            continue
        label_names[v] = lab
        try:
            pairs = vlab.getValueLabels(lab)
        except (UnicodeDecodeError, SystemError):
            # A copy of the set, each text through ustrfix(), read and
            # dropped.
            h = secrets.token_hex(6)
            tmp, mv, mt = "_dashfix" + h, "_dashfixv" + h, "_dashfixt" + h
            tk.stata(f'quietly mata: {mv} = .; {mt} = ""; '
                     f'st_vlload("{lab}", {mv}, {mt}); '
                     f'st_vlmodify("{tmp}", {mv}, ustrfix({mt}))')
            try:
                pairs = vlab.getValueLabels(tmp)
            finally:
                tk.stata(f"capture mata: mata drop {mv} {mt}")
                tk.stata(f"capture label drop {tmp}")
            _note(f"value label {lab}, on {v},")
        out = {}
        for key, text in (pairs or {}).items():
            k = _dash_label_key(key)
            if k is not None:
                out[k] = _dash_label_ccl(str(text), sfi)
        value_labels[v] = out

    doc = {
        # The column layout (WP-32, GAPS3 G3b): one entry a variable.
        "dataFormat": _DASH_DATA_FORMAT,
        "columns": {v: cols[v] for v in names},
        "firstRecordId": 1,
        "lastRecordId": nobs,
        "variableIndices": [int(data.getVarIndex(v)) + 1 for v in names],
        "variableIsString": is_str,
        "storageTypes": storage_types,
        "variableNames": names,
        "variableLabels": var_labels,
        "valueLabelNames": label_names,
        "valueLabels": value_labels,
        "numberOfRecords": nobs,
        "numberOfVariables": len(names),
    }
    if extended:
        doc["extendedMissing"] = extended
    # allow_nan=False: Stata holds no NaN or infinity, and a number that is
    # not JSON must never reach the file.  ensure_ascii=False: UTF-8 as is.
    # dumps, then one write: json.dump streams the same text in small
    # chunks and took three times as long over 100,000 observations.
    text = json.dumps(doc, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":"))
    # 0600, never through a link, a FIFO or another account's file (WP-29
    # P0.12b; _dash_private_write).  Nothing is caught: a refusal or an
    # OSError leaves the python: line as an exception, r(7102).
    _dash_private_write(path, text)
    return ""


# ===========================================================================
# Private temporary files (WP-29 P0.12b, P0.14; section 08)
# ===========================================================================
#
# Measured at 7421d3d (section 08, Evidence §2): every temporary copy of the
# user's data -- the spec and data files of each render, `dash serve''s
# application (which embeds every observation in base64) and the one-line
# form's preview page -- was written with the user's umask (0644; 0664 under
# umask 002, D4-D7, U2) at a predictable Stata tempfile name directly in
# c(tmpdir); a symbolic link at such a name was followed (D9), a
# pre-created 0666 file kept its mode (D8), and the preview was never
# deleted (D1-D3).
#
# Each condition the helpers below meet falls into one of three classes,
# never mixed (section 08 R-8, ratified 01oct2026):
#
# * privacy shortfall -- a c(tmpdir) other accounts can change, a planted
#   dash-<uid>, a folder or file the disk will not keep private: dash
#   PROCEEDS, still creating every file 0600 where it can, and the command
#   prints one `dash: note:' naming the location and the remedy;
# * anti-hijack -- a symbolic link, a FIFO or device, a file with other hard
#   links, another account's file at the target name, a name that appears
#   mid-write, or an app that is not the one dash wrote: REFUSED with
#   _DashUnsafePath, which ends the command r(7102) (M4a);
# * operating system -- the folder cannot be made at all: an OSError, which
#   dash.ado reports as r(603), Stata's own code there (§3a S1).

#: Previews a session keeps (P0.14, R-6): the newest five.
_DASH_PREVIEW_KEEP = 5
#: A page a browser was asked to open is kept this long (seconds), so the
#: browser can still read it after `open'/`xdg-open' returns (R-6).
_DASH_PREVIEW_GRACE_S = 60
#: Another session's page, or (on Windows only) a run folder, older than
#: this is stale (seconds).
_DASH_STALE_AGE_S = 86400
#: Every session's previews together are bounded by this many pages.
_DASH_PREVIEW_CEILING = 25
#: A run folder: run-<pid>-<mkdtemp's random part>.
_DASH_RUN_RE = re.compile(r"^run-(\d+)-[A-Za-z0-9_]+$")
#: A preview page: its time, the session's pid, 8 random hex digits, and b
#: (a browser was asked to open it) or q (it was not).
_DASH_PREVIEW_RE = re.compile(
    r"^dash-preview-\d{8}-\d{6}-(\d+)-[0-9a-f]{8}-([bq])\.html$")
#: A fallback root, formatted with re.escape(_dash_root_name()): tempfile's
#: own 8-character alphabet (measured, §3a R1).
_DASH_FALLBACK_FMT = r"^%s-[a-z0-9_]{8}$"

#: The note's sentences (R-8).  (a): c(tmpdir) itself.
_DASH_NOTE_BASE = (
    "Stata's temporary directory %s can be changed by other accounts (%s), "
    "so another account could move or replace the folders that hold dash's "
    "copies of your data, though not read them.  To keep them private, run "
    "chmod go-w on it, or start Stata with STATATMP set to a folder only you "
    "can write.")
#: (b): a dash-<uid> (or previews/) dash will not use.
_DASH_NOTE_PLANTED = (
    "%s is not yours to use (%s), so dash left it alone and kept its copies "
    "of your data in %s, which only you can open.  Remove %s to stop this "
    "note.")
#: (c): a folder dash chose that the disk will not keep private.
_DASH_NOTE_LOOSE = (
    "%s could not be made private (%s), so other accounts may read the "
    "copies of your data dash keeps there.  To keep them private, start "
    "Stata with STATATMP set to a folder on a disk that keeps permissions.")
#: (d): a file outside every folder dash chose (the .py of dash build,
#: server), printed by the renderer.
_DASH_NOTE_FILE = (
    "dash: note: %s could not be made private (its permissions stay 0o%03o "
    "after dash set them to 0600); it holds every observation of the "
    "dashboard's variables, so keep it where other accounts cannot read it.")
#: The anti-hijack refusal of a write (TR-08.3).
_DASH_WRITE_REFUSAL = (
    "dash: refused to write %s (%s); dash never writes through a link, into "
    "a pipe or device, or over another account's file.")
#: The anti-hijack refusal of a launch (TR-08.8a).
_DASH_RUN_REFUSAL = (
    "dash: refused to run %s (%s); dash runs only the application it wrote.")
#: The open's errno that the writer refuses as anti-hijack, and why.
_DASH_ERRNO_WHY = {errno.ELOOP: "it is a link", errno.ENXIO: "it is a pipe",
                   errno.EEXIST: "it appeared while dash was writing it"}


class _DashUnsafePath(Exception):
    """An anti-hijack refusal (section 08 R-8): a symbolic link, a FIFO or
    device, a file with other hard links, another account's file or folder
    at the target name, a name that appeared mid-write, or an application
    that is not the one dash wrote.

    Raised ONLY for those, never for privacy: a location that cannot be
    private proceeds with a note (ratified 01oct2026).  Out of a `python:'
    line it ends the command r(7102), the message the traceback's last line
    (measured, M4a); it is never turned into a SystemExit, which Stata
    reports as rc 0 (M4b).  ``why`` holds the reason in brackets.
    """

    why = ""


#: What ``ServerAppBuilder.build(private=True)`` and ``main()`` return for a
#: server app (round 2, R-9): the writer's ``os.stat_result`` (``st``) and
#: the SHA-256 of the UTF-8 bytes written (``sha256``), which the launcher
#: checks the file it opens against before it hands the bytes to Python.
_DashWrittenApp = collections.namedtuple("_DashWrittenApp", ["st", "sha256"])


def _dash_root_name():
    """The private root's name: ``dash-<uid>``, or ``dash`` where there is
    no ``os.getuid`` (Windows, A13), whose TEMP is the user's own."""
    if hasattr(os, "getuid"):
        return "dash-%d" % os.getuid()
    return "dash"


def _dash_mode_private(st):
    """True when *st* (a stat result) gives no group or other account any
    permission; always True on Windows, which keeps no POSIX modes.  The
    privacy class (R-8): a False here is noted, never refused."""
    if os.name == "nt":
        return True
    return stat.S_IMODE(st.st_mode) & 0o077 == 0


def _dash_private_msg(exc, path):
    """The user-facing text for a write of *path* that failed or was
    refused (TR-08.3).

    *exc* is a reason (str), a ``_DashUnsafePath`` or an ``OSError``.  A
    reason, and an ELOOP, ENXIO or EEXIST from the open (a link, a pipe, a
    name that appeared mid-write), give the anti-hijack refusal; any other
    OSError gives ``dash: <path> could not be written: <strerror>.`` (the
    operating-system class)."""
    if isinstance(exc, _DashUnsafePath):
        return str(exc)
    if isinstance(exc, str):
        return _DASH_WRITE_REFUSAL % (path, exc)
    why = _DASH_ERRNO_WHY.get(getattr(exc, "errno", None))
    if why is not None:
        return _DASH_WRITE_REFUSAL % (path, why)
    return "dash: %s could not be written: %s." % (
        path, getattr(exc, "strerror", None) or exc)


def _dash_private_dir_ok(path):
    """Check, and tighten to 0700, a folder dash chose; return ``""`` or the
    privacy reason it stays loose (R-8 (c)).

    Anti-hijack (raises ``_DashUnsafePath``, ``why`` set): *path* is a
    symbolic link, not a folder, or another account's.  The open never
    follows a link (``O_NOFOLLOW``; macOS gives ENOTDIR for a link to a
    folder, not ELOOP, so the cause is read with ``lstat``, §3a R2), and
    every check after it is on the open descriptor.  Privacy (returned,
    never raised): ``fchmod(0o700)`` failed, or the disk kept group or
    other bits after it (measured: a umask-002 STATATMP folder is 0775,
    A14; P6 tightened a loose root of the user's to 0700).  Any other
    OSError (the folder is missing) propagates: the operating-system
    class."""
    why = ""
    fd = None
    if os.name == "nt":
        if not os.path.lexists(path):
            why = "it is missing"
        elif os.path.islink(path):
            why = "it is a link"
        elif not os.path.isdir(path):
            why = "it is not a folder"
    else:
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
                         | getattr(os, "O_NOFOLLOW", 0)
                         | getattr(os, "O_CLOEXEC", 0))
        except OSError as exc:
            if exc.errno not in (errno.ELOOP, errno.ENOTDIR, errno.EMLINK):
                raise
            why = ("it is a link" if stat.S_ISLNK(os.lstat(path).st_mode)
                   else "it is not a folder")
    loose = ""
    if fd is not None:
        try:
            st = os.fstat(fd)
            _uid = getattr(os, "getuid", None)
            if not stat.S_ISDIR(st.st_mode):
                why = "it is not a folder"
            elif _uid is not None and st.st_uid != _uid():
                why = "it belongs to another account"
            elif stat.S_IMODE(st.st_mode) != 0o700:
                try:
                    if getattr(os, "fchmod", None) is None:
                        raise OSError(errno.ENOTSUP, "not supported here")
                    os.fchmod(fd, 0o700)
                    st = os.fstat(fd)
                    if stat.S_IMODE(st.st_mode) & 0o077:
                        loose = ("its permissions stay 0o%03o after dash set "
                                 "them to 0700" % stat.S_IMODE(st.st_mode))
                except OSError as exc:
                    loose = "its permissions could not be set: %s" % (
                        exc.strerror or exc)
        finally:
            os.close(fd)
    if why:
        refusal = _DashUnsafePath(_dash_private_msg(why, path))
        refusal.why = why
        raise refusal
    return loose


def _dash_fallback_root(tmpdir, create=True):
    """The fallback root ``dash-<uid>-<8 chars>`` beside a ``dash-<uid>``
    dash will not use (TR-08.2a, R-8 (b), ratified 01oct2026).

    An existing one is reused only when ``lstat`` shows a folder, not a
    link, of this account and of mode exactly 0700 (measured, §3a R5: a
    0755 one beside it is skipped).  Otherwise, with *create*, a new one is
    made by ``tempfile.mkdtemp`` -- O_EXCL semantics, mode 0700 and an
    unguessable name, so it cannot be planted (§3a R3) -- and spelled from
    *tmpdir* (A2: only mkdtemp's basename is used).  Returns None when
    there is none and *create* is False."""
    pat = re.compile(_DASH_FALLBACK_FMT % re.escape(_dash_root_name()))
    _uid = getattr(os, "getuid", None)
    for name in sorted(os.listdir(tmpdir)):
        if not pat.match(name):
            continue
        p = os.path.join(tmpdir, name)
        try:
            lst = os.lstat(p)
        except OSError:
            continue
        if not stat.S_ISDIR(lst.st_mode):
            continue
        if os.name != "nt" and (
                (_uid is not None and lst.st_uid != _uid())
                or stat.S_IMODE(lst.st_mode) != 0o700):
            continue
        return p
    if not create:
        return None
    mk = tempfile.mkdtemp(prefix=_dash_root_name() + "-", dir=tmpdir)
    return os.path.join(tmpdir, os.path.basename(mk))


def _dash_own_root(path, tmpdir=None):
    """True when *path* is one of this account's private roots: named
    ``dash-<uid>`` or a fallback's name, a folder (not a link, by
    ``lstat``) owned by this account, and -- with *tmpdir* -- directly in
    *tmpdir* as spelled (A2).  The sweep, the close, ``dash clear`` and the
    erase rule recognise a root only through this.  Never raises."""
    try:
        name = os.path.basename(path)
        pat = re.compile(_DASH_FALLBACK_FMT % re.escape(_dash_root_name()))
        if name != _dash_root_name() and not pat.match(name):
            return False
        lst = os.lstat(path)
        if not stat.S_ISDIR(lst.st_mode):
            return False
        _uid = getattr(os, "getuid", None)
        if os.name != "nt" and _uid is not None and lst.st_uid != _uid():
            return False
        if tmpdir is not None and os.path.dirname(path) != os.path.dirname(
                os.path.join(tmpdir, "x")):
            return False
        return True
    except OSError:
        return False


def _dash_private_root(tmpdir, create=True):
    """``(root, note)``: the folder dash keeps its copies in under *tmpdir*,
    and the note sentences (R-8 (a)-(c)) for the locations that are not
    private, without the ``dash: note: `` prefix (``""`` when there are
    none).

    The root is ``<tmpdir>dash-<uid>``, spelled from *tmpdir* as given --
    never through realpath, which breaks the prefix (measured, A2) --
    created 0700 (P1; never ``os.umask``, which Stata's process shares).
    Privacy, never refused (ratified 01oct2026): a *tmpdir* other accounts
    can write without a sticky bit (P8, A14) or that belongs to another
    account adds sentence (a); a root the disk keeps loose adds (c).
    Anti-hijack: a ``dash-<uid>`` that is a link, not a folder or another
    account's is left alone -- never used or followed (P7) -- and the
    fallback root is used instead, with sentence (b).  Raises only OSError
    (the operating-system class: *tmpdir* missing, not a folder,
    read-only).  Without *create*, returns ``(None, "")`` when there is no
    root."""
    notes = []
    if os.name != "nt":
        bst = os.stat(tmpdir)
        if not stat.S_ISDIR(bst.st_mode):
            raise NotADirectoryError(errno.ENOTDIR,
                                     os.strerror(errno.ENOTDIR), tmpdir)
        _uid = getattr(os, "getuid", None)
        why = ""
        if _uid is not None and bst.st_uid not in (0, _uid()):
            why = "it belongs to another account"
        elif bst.st_mode & 0o022 and not bst.st_mode & stat.S_ISVTX:
            why = "other accounts can write to it and it has no sticky bit"
        if why:
            notes.append(_DASH_NOTE_BASE % (tmpdir, why))
    root = os.path.join(tmpdir, _dash_root_name())
    if create:
        try:
            os.mkdir(root, 0o700)
        except FileExistsError:
            pass
    elif not os.path.lexists(root):
        return (None, "")
    try:
        why = _dash_private_dir_ok(root)
    except _DashUnsafePath as exc:
        fb = _dash_fallback_root(tmpdir, create=create)
        if fb is None:
            return (None, "")
        notes.append(_DASH_NOTE_PLANTED % (root, exc.why, fb, root))
        root = fb
    else:
        if why:
            notes.append(_DASH_NOTE_LOOSE % (root, why))
    return (root, "  ".join(notes))


def _dash_private_write(path, text, exclusive=False):
    """Write *text* (UTF-8) to *path* readable and writable by this account
    only, and return ``os.fstat`` of the file as written.

    Measured at 7421d3d: every copy followed the umask (D4-D7: 0644; 0664
    under umask 002, U2), a pre-created 0666 file kept its mode (D8), and a
    link at the name was followed (D9).  Here the file is created 0600
    (whatever the umask: P2, P3) and ``fchmod``ed to 0600.

    Anti-hijack (``_DashUnsafePath``, r(7102)): ``O_NOFOLLOW`` refuses a
    link (ELOOP, P4); ``O_NONBLOCK`` makes a FIFO with no reader fail at
    once (ENXIO) instead of blocking (measured, A3); the open descriptor
    must be a regular file of this account with no other link (P5); with
    *exclusive*, a name that appeared mid-write (EEXIST).  Privacy (R-8
    (d)): a failed ``fchmod`` is ignored -- a fresh file is 0600 anyway
    (§3a R7) -- and the caller reads the returned mode.  Any other OSError
    (the operating-system class) propagates.  ``O_NOFOLLOW``,
    ``O_CLOEXEC``, ``O_NONBLOCK``, ``fchmod`` and ``getuid`` are read with
    ``getattr`` (Windows, A13)."""
    flags = (os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NONBLOCK", 0)
             | getattr(os, "O_BINARY", 0) | (os.O_EXCL if exclusive else 0))
    try:
        fd = os.open(path, flags, 0o600)
    except OSError as exc:
        if exc.errno in _DASH_ERRNO_WHY:
            refusal = _DashUnsafePath(_dash_private_msg(exc, path))
            refusal.why = _DASH_ERRNO_WHY[exc.errno]
            raise refusal from None
        raise
    try:
        st = os.fstat(fd)
        _uid = getattr(os, "getuid", None)
        why = ""
        if not stat.S_ISREG(st.st_mode):
            why = "it is not a regular file"
        elif _uid is not None and st.st_uid != _uid():
            why = "it belongs to another account"
        elif st.st_nlink != 1:
            why = "it has other links"
        if why:
            refusal = _DashUnsafePath(_dash_private_msg(why, path))
            refusal.why = why
            raise refusal
        if getattr(os, "O_NONBLOCK", 0):
            try:
                import fcntl
                fcntl.fcntl(fd, fcntl.F_SETFL,
                            fcntl.fcntl(fd, fcntl.F_GETFL) & ~os.O_NONBLOCK)
            except ImportError:
                pass
        os.ftruncate(fd, 0)
        _fchmod = getattr(os, "fchmod", None)
        if _fchmod is not None:
            try:
                _fchmod(fd, 0o600)
            except OSError:
                pass
        data = text.encode("utf-8")
    except BaseException:
        os.close(fd)
        raise
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
        fh.flush()
        st = os.fstat(fh.fileno())
    return st


def _dash_pid_alive(pid):
    """Whether process *pid* may still be running, for the sweep.

    Only ProcessLookupError means dead: ``os.kill(pid, 0)`` raises
    PermissionError for another account's live process (measured, A4), so
    any other OSError means alive.  A pid below 1 is never signalled
    (``kill(0, ...)`` signals the group), and on Windows ``os.kill`` is
    never called (it sends CTRL_C_EVENT or terminates): both count as
    alive."""
    if pid < 1 or os.name == "nt":
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _dash_run_sweep(root, now=None):
    """Remove the run folders left in *root* by an error, Break or crash;
    return how many.

    A run folder goes when its pid is this process (no dash command of this
    Stata can be running: Stata is single-threaded and ``dash serve``
    blocks), or, on POSIX, when its pid is dead.  A live pid's folder is
    never removed by age on POSIX (a long ``dash serve``, A5); on Windows,
    where liveness is never probed, a folder older than a day goes.  A link
    or non-folder at a run name is unlinked, never followed; a folder goes
    through ``shutil.rmtree``, which does not follow links.  Every OSError
    is ignored: the sweep never fails a render."""
    now = time.time() if now is None else now
    try:
        names = os.listdir(root)
    except OSError:
        return 0
    removed = 0
    for name in names:
        m = _DASH_RUN_RE.match(name)
        if not m:
            continue
        path = os.path.join(root, name)
        try:
            pid = int(m.group(1))
            lst = os.lstat(path)
            if pid == os.getpid():
                drop = True
            elif os.name == "nt":
                drop = now - lst.st_mtime > _DASH_STALE_AGE_S
            else:
                drop = not _dash_pid_alive(pid)
            if not drop:
                continue
            if stat.S_ISDIR(lst.st_mode):
                shutil.rmtree(path, ignore_errors=True)
            else:
                os.unlink(path)
            removed += 1
        except OSError:
            continue
    return removed


def _dash_run_open(tmpdir):
    """Open a private run folder for one command; the dict dash.ado reads.

    ``{"rundir", "spec", "data", "app", "err", "note"}``: the folder
    ``<tmpdir>dash-<uid>/run-<pid>-<random>/`` (0700, made by
    ``tempfile.mkdtemp`` and spelled from *tmpdir*, A2) and the three paths
    in it; ``note`` the R-8 note with its ``dash: note: `` prefix, or
    ``""``.  The root's stale runs are swept first.  An OSError (the
    operating-system class) gives every path ``""`` and ``err`` the reason,
    which dash.ado ends with r(603).  A ``_DashUnsafePath`` from the fresh
    folder's own check (anti-hijack) is not caught: r(7102)."""
    out = {"rundir": "", "spec": "", "data": "", "app": "", "err": "",
           "note": ""}
    note = ""
    try:
        root, note = _dash_private_root(tmpdir)
        _dash_run_sweep(root)
        mk = tempfile.mkdtemp(prefix="run-%d-" % os.getpid(), dir=root)
        rundir = os.path.join(root, os.path.basename(mk))
        why = _dash_private_dir_ok(rundir)
        if why and "could not be made private" not in note:
            note = "  ".join(x for x in (note, _DASH_NOTE_LOOSE
                                         % (rundir, why)) if x)
    except OSError as exc:
        out["err"] = ("dash: dash could not make its temporary folder in "
                      "%s: %s." % (tmpdir, getattr(exc, "strerror", None)
                                   or exc))
        out["note"] = ("dash: note: " + note) if note else ""
        return out
    out.update(rundir=rundir, spec=os.path.join(rundir, "spec.json"),
               data=os.path.join(rundir, "data.json"),
               app=os.path.join(rundir, "app.py"),
               note=("dash: note: " + note) if note else "")
    return out


def _dash_run_close(rundir, tmpdir):
    """Remove a run folder ``_dash_run_open`` made; ``""`` or a note.

    Only a ``run-<pid>-*`` folder directly in one of this account's roots
    in *tmpdir* (``_dash_own_root``) is removed; anything else is left and
    named.  A folder already gone is not an error.  A link at the name is
    unlinked, not followed.  An emptied fallback root is removed too
    (``rmdir``, so a root still holding a preview stays)."""
    if rundir == "":
        return ""
    root = os.path.dirname(rundir)
    if not _dash_own_root(root, tmpdir) or not _DASH_RUN_RE.match(
            os.path.basename(rundir)):
        return "dash: %s is not a dash run folder; nothing was removed." \
            % rundir
    if not os.path.lexists(rundir):
        return ""
    try:
        if os.path.islink(rundir):
            os.unlink(rundir)
        else:
            shutil.rmtree(rundir, ignore_errors=True)
    except OSError:
        pass
    if os.path.basename(root) != _dash_root_name():
        try:
            os.rmdir(root)
        except OSError:
            pass
    return ""


def _dash_erase_quietly(path):
    """Unlink *path*, ignoring every OSError: a link is removed, never its
    target, and a folder is never removed."""
    try:
        os.unlink(path)
    except OSError:
        pass


def _dash_private_run_of(output_path):
    """The run folder *output_path* sits in, when it is ``app.py`` in one of
    dash's own private run folders; else None (A10, R-1).

    The only rule by which dash erases inputs (``main()``) or the app (the
    launcher): the folder is ``run-<pid>-*`` directly in a root
    ``_dash_own_root`` accepts (``dash-<uid>`` or a fallback), and both are
    folders of this account with no group or other bits.  A command-line
    user's files never qualify.  On a disk that keeps no permissions the
    mode clause fails, so nothing is erased early (R-8 residual).  Reads
    only the filesystem, so it holds under ``runpy.run_path``."""
    if os.path.basename(output_path) != "app.py":
        return None
    rundir = os.path.dirname(output_path)
    if not _DASH_RUN_RE.match(os.path.basename(rundir)):
        return None
    root = os.path.dirname(rundir)
    if not _dash_own_root(root):
        return None
    _uid = getattr(os, "getuid", None)
    try:
        for p in (root, rundir):
            lst = os.lstat(p)
            if not stat.S_ISDIR(lst.st_mode):
                return None
            if os.name != "nt" and (
                    (_uid is not None and lst.st_uid != _uid())
                    or stat.S_IMODE(lst.st_mode) & 0o077):
                return None
    except OSError:
        return None
    return rundir


def _dash_private_clear_name(path):
    """Make room for an exclusive create at a path the user named (R-7).

    Anti-hijack (``_DashUnsafePath``): a symbolic link (the link and its
    target are both left), anything that is not a regular file, or another
    account's file at *path* is refused.  This account's regular file is
    unlinked, so a ``replace`` creates a new file and a reader holding the
    old one open never sees the new data; a name planted after the unlink
    makes the following ``O_EXCL`` create fail (EEXIST), never a write
    through it.  ``lstat`` only: a link is never followed (at 7421d3d
    ``open(output_path, "w")`` followed it).  The folder's mode is never
    looked at: a folder the user names is never refused (ratified)."""
    if not os.path.lexists(path):
        return None
    st = os.lstat(path)
    why = ""
    _uid = getattr(os, "getuid", None)
    if stat.S_ISLNK(st.st_mode):
        why = "it is a link"
    elif not stat.S_ISREG(st.st_mode):
        why = "it is not a regular file"
    elif os.name != "nt" and _uid is not None and st.st_uid != _uid():
        why = "it belongs to another account"
    if why:
        refusal = _DashUnsafePath(_dash_private_msg(why, path))
        refusal.why = why
        raise refusal
    os.unlink(path)
    return None


def _dash_chosen_path(path):
    """True when *path* is in a folder dash chose -- a run folder or
    ``previews/`` directly in ``dash-<uid>`` or a fallback root -- so the
    renderer prints no R-8 (d) note for it (its folder's sentence covers
    it).  Pure: names only, no filesystem."""
    parent = os.path.basename(os.path.dirname(path))
    grand = os.path.basename(os.path.dirname(os.path.dirname(path)))
    if not (_DASH_RUN_RE.match(parent) or parent == "previews"):
        return False
    return grand == _dash_root_name() or bool(re.match(
        _DASH_FALLBACK_FMT % re.escape(_dash_root_name()), grand))


# ---------------------------------------------------------------------------
# A page shown inside a Jupyter kernel (WP-51 NB-3, NB-4)
# ---------------------------------------------------------------------------
# Under pystata Stata's python: is the kernel's own interpreter (trial M1),
# so dash.ado asks _dash_nb_kernel() whether a kernel runs Stata and, when
# its decider (_dash_notebook_wanted) says so, queues the saved page here
# with _dash_nb_queue; _dash_nb_flush shows the queue once the cell is done,
# from a post_execute callback (_dash_nb_hook) or from the magics.  A
# display() made while Stata runs lands above the cell's text (trial M2),
# hence the queue.  The queue and the last render's frame facts live in
# this module as dash.ado loads it (sys.modules["_dash_render_export"]):
# each render runs the file in a new __main__ (_dash_run_renderer), so
# state kept in the render's own globals is lost.  Nothing here is copied
# into the served app.

#: The last render's frame facts ("last", from _dash_nb_measure) and the
#: pages waiting for the end of the cell ("queue").
_DASH_NB_STATE = {"last": None, "queue": []}

#: The frame's fixed parts, px: what the page adds round its graphs (0:
#: measured in headless Chrome at 600, 900 and 1200 px, a dash page has no
#: body margin, and a fixed page, a stretching one and a by() one are the
#: frame's height within 1 px, 51-04-10), a build's title or subtitle
#: row, a KPI row, a filter bar (the last three as planned, not measured).
_DASH_NB_CHROME_PX = 0
_DASH_NB_HEADER_PX = 40
_DASH_NB_KPI_PX = 140
_DASH_NB_FILTER_PX = 90
#: A layout(bs) page's parts, px (_DASH_GRID_CSS; WP-51 Q-5(a), measured in
#: headless Chrome at 1000, 1070 and 1200 px): its row is the frame's width
#: less 8 (the container pads 12 a side, the row reaches 8 a side past
#: it), a cell pads its content 8 a side, the rows but the last have 16
#: under them, and the header's title and subtitle rows.
_DASH_NB_BS_ROW_PX = 8
_DASH_NB_BS_CELL_PAD_PX = 16
_DASH_NB_BS_GAP_PX = 16
_DASH_NB_BS_TITLE_PX = 23
_DASH_NB_BS_SUBTITLE_PX = 25


def _dash_prune_previews(prev, trigger, now=None):
    """Prune the one-line previews in *prev*; return how many went (P0.14).

    Measured at 7421d3d: the preview was never deleted and a second
    overwrote the first (D1, D2; GAPS2 X3 counted 66).  Only names
    ``_DASH_PREVIEW_RE`` matches whose ``lstat`` is a regular file are
    touched; a link is never followed.  This session's pages: on a
    ``"preview"`` the newest four are kept (five once the new page is
    written) and of the rest a page a browser was asked to open in the last
    minute; on ``"clear"`` only such a young opened page stays.  Another
    session's page goes only when it is a day old or, on POSIX, its pid is
    dead (A6).  Then all sessions together are cut to 25 pages, oldest
    first, a young opened page excepted."""
    now = time.time() if now is None else now
    try:
        names = os.listdir(prev)
    except OSError:
        return 0
    me = os.getpid()
    entries = []
    for name in names:
        m = _DASH_PREVIEW_RE.match(name)
        if not m:
            continue
        p = os.path.join(prev, name)
        try:
            lst = os.lstat(p)
        except OSError:
            continue
        if stat.S_ISREG(lst.st_mode):
            entries.append((lst.st_mtime, name, p, int(m.group(1)),
                            m.group(2)))
    drop = set()
    mine = sorted((e for e in entries if e[3] == me), reverse=True)
    if trigger == "preview":
        for e in mine[_DASH_PREVIEW_KEEP - 1:]:
            if e[4] == "q" or now - e[0] >= _DASH_PREVIEW_GRACE_S:
                drop.add(e[2])
    else:
        for e in mine:
            if not (e[4] == "b" and now - e[0] < _DASH_PREVIEW_GRACE_S):
                drop.add(e[2])
    for e in entries:
        if e[3] != me and (now - e[0] > _DASH_STALE_AGE_S or (
                os.name != "nt" and not _dash_pid_alive(e[3]))):
            drop.add(e[2])
    left = sorted(e for e in entries if e[2] not in drop)
    excess = len(left) - _DASH_PREVIEW_CEILING
    for e in left:
        if excess <= 0:
            break
        if e[4] == "b" and now - e[0] < _DASH_PREVIEW_GRACE_S:
            continue
        drop.add(e[2])
        excess -= 1
    removed = 0
    for p in drop:
        try:
            os.unlink(p)
            removed += 1
        except OSError:
            pass
    return removed


def _dash_preview_path(tmpdir, opened):
    """Name the one-line preview page; ``{"path", "err", "note"}`` (P0.14).

    The page goes in ``<root>/previews/`` (0700) under a unique name --
    time, pid, 8 random hex digits, and ``b`` when a browser is to be asked
    to open it (*opened* ``"1"``) else ``q`` -- so a preview never
    overwrites another (D1).  The session's older pages are pruned first.
    The file is not created here: ``main(private_output=True)`` creates it
    0600 with ``O_EXCL``.  A ``previews`` planted inside the root (which
    needs a root others can write) is left alone and the fallback root used
    (R-8 (b)); a second planted one is refused (anti-hijack).  ``err`` and
    ``note`` are built as ``_dash_run_open`` builds them."""
    out = {"path": "", "err": "", "note": ""}
    note = ""
    try:
        root, note = _dash_private_root(tmpdir)
        for attempt in (0, 1):
            prev = os.path.join(root, "previews")
            try:
                os.mkdir(prev, 0o700)
            except FileExistsError:
                pass
            try:
                why = _dash_private_dir_ok(prev)
            except _DashUnsafePath as exc:
                if attempt:
                    raise
                root = _dash_fallback_root(tmpdir)
                note = "  ".join(x for x in (note, _DASH_NOTE_PLANTED % (
                    prev, exc.why, root, prev)) if x)
                continue
            if why and "could not be made private" not in note:
                note = "  ".join(x for x in (note, _DASH_NOTE_LOOSE
                                             % (prev, why)) if x)
            break
        _dash_prune_previews(prev, "preview")
    except OSError as exc:
        out["err"] = ("dash: dash could not make its temporary folder in "
                      "%s: %s." % (tmpdir, getattr(exc, "strerror", None)
                                   or exc))
        out["note"] = ("dash: note: " + note) if note else ""
        return out
    name = "dash-preview-%s-%d-%s-%s.html" % (
        time.strftime("%Y%m%d-%H%M%S"), os.getpid(), secrets.token_hex(4),
        "b" if str(opened).strip() == "1" else "q")
    out.update(path=os.path.join(prev, name),
               note=("dash: note: " + note) if note else "")
    return out


def _dash_tmp_write_text(path, text):
    """dash.ado's spec and empty-data writer: *text* to *path* through
    ``_dash_private_write`` (0600, no link, FIFO or foreign file), returning
    ``""``.

    It replaces Stata's ``file write``, which resets the mode to the umask
    (T2, T3) and expands a macro reference found inside the value a second
    time (A9: "R1 identical: False").  A refusal (anti-hijack) or an
    OSError is raised, never returned as text (ratified 01oct2026), so the
    ``python:`` line ends r(7102) with the message last (M4a)."""
    _dash_private_write(path, text)
    return ""


#: A Stata session's folder of named graphs' function points (WP-36
#: plat:PT-4, DECISIONS A-7): <root>/points-<pid>.
_DASH_POINTS_RE = re.compile(r"^points-(\d+)$")


def _dash_points_sweep(root, now=None):
    """Remove the points folders of Stata sessions that have ended; return
    how many.  A ``points-<pid>`` folder goes when its pid is dead
    (POSIX) or, on Windows, where liveness is never probed, when it was
    last modified more than ``_DASH_STALE_AGE_S`` ago -- never the running
    process's own folder, whose files the session's graphs still need.
    Links and non-folders at such a name are unlinked, never followed.
    Every OSError is ignored."""
    now = time.time() if now is None else now
    try:
        names = os.listdir(root)
    except OSError:
        return 0
    removed = 0
    for name in names:
        m = _DASH_POINTS_RE.match(name)
        if not m:
            continue
        path = os.path.join(root, name)
        try:
            pid = int(m.group(1))
            if pid == os.getpid():
                continue
            lst = os.lstat(path)
            if os.name == "nt":
                drop = now - lst.st_mtime > _DASH_STALE_AGE_S
            else:
                drop = not _dash_pid_alive(pid)
            if not drop:
                continue
            if stat.S_ISDIR(lst.st_mode):
                shutil.rmtree(path, ignore_errors=True)
            else:
                os.unlink(path)
            removed += 1
        except OSError:
            continue
    return removed


def _dash_fpts_dir(tmpdir):
    """This Stata session's points folder; the dict dash.ado reads.

    ``{"dir", "err", "note"}``: ``<root>/points-<pid>`` (0700), the root as
    ``_dash_private_root`` gives it, the root's ended sessions' folders
    swept first.  ``note`` and ``err`` are built as ``_dash_run_open``
    builds them (an OSError gives ``dir`` "" and ``err`` the reason, which
    dash.ado ends with r(603)); a ``_DashUnsafePath`` from the folder's own
    check is not caught (r(7102))."""
    out = {"dir": "", "err": "", "note": ""}
    note = ""
    try:
        root, note = _dash_private_root(tmpdir)
        _dash_points_sweep(root)
        d = os.path.join(root, "points-%d" % os.getpid())
        try:
            os.mkdir(d, 0o700)
        except FileExistsError:
            pass
        why = _dash_private_dir_ok(d)
        if why and "could not be made private" not in note:
            note = "  ".join(x for x in (note, _DASH_NOTE_LOOSE % (d, why))
                             if x)
    except OSError as exc:
        out["err"] = ("dash: dash could not make its temporary folder in "
                      "%s: %s." % (tmpdir, getattr(exc, "strerror", None)
                                   or exc))
        out["note"] = ("dash: note: " + note) if note else ""
        return out
    out.update(dir=d, note=("dash: note: " + note) if note else "")
    return out


def _dash_tmp_clear(tmpdir):
    """``dash clear``'s pruning: in each of this account's roots in
    *tmpdir* -- ``dash-<uid>`` and every fallback root, each accepted by
    ``_dash_own_root`` -- sweep the stale runs and remove the session's
    previews but a young opened one (R-6); then remove an emptied fallback
    root.  Never creates a root; a planted ``previews`` is skipped, never
    followed.  Returns ``""``."""
    pat = re.compile(_DASH_FALLBACK_FMT % re.escape(_dash_root_name()))
    try:
        names = sorted(os.listdir(tmpdir))
    except OSError:
        return ""
    for name in names:
        if name != _dash_root_name() and not pat.match(name):
            continue
        root = os.path.join(tmpdir, name)
        if not _dash_own_root(root, tmpdir):
            continue
        _dash_run_sweep(root)
        _dash_points_sweep(root)
        prev = os.path.join(root, "previews")
        if os.path.lexists(prev):
            try:
                _dash_private_dir_ok(prev)
            except (_DashUnsafePath, OSError):
                pass
            else:
                _dash_prune_previews(prev, "clear")
        if name != _dash_root_name():
            for d in (prev, root):
                try:
                    os.rmdir(d)
                except OSError:
                    pass
    return ""


#: The renderer's compiled code, kept for the Stata session (WP-30 test
#: performance, B1): key (path as given, its realpath, SHA-256 of the bytes
#: compiled), value the code object.  At most _DASH_RENDER_CODE_MAX entries;
#: the oldest goes first.  It holds code only, never a run's state.
_DASH_RENDER_CODE = {}
_DASH_RENDER_CODE_MAX = 4


def _dash_run_renderer(path, init_globals=None):
    """dash.ado's renderer run: ``runpy.run_path(path, init_globals,
    run_name="__main__")``, without compiling *path* again while its bytes
    are unchanged.  Returns what run_path returns, a copy of the run's
    globals.

    dash.ado ran run_path for every render, which compiled this
    38,000-line file each time: 0.22 s of each build (measured 07oct2026).
    Each run still executes in a new ``__main__`` module, as run_path's
    did, so nothing a run leaves at module level -- notes, mappers, caches,
    tables -- reaches the next; ``sys.modules["__main__"]`` is that module
    and ``sys.argv[0]`` is *path* while it runs, both put back afterwards,
    an exception included.

    The bytes are read on every run and their SHA-256 is part of the key,
    so the code executed is always the compiled form of the bytes just read
    from *path* -- the file dash.ado's _dash_find_render resolved -- and a
    file changed in place, or a link moved to another file, is compiled
    afresh.  What run_path would not run as plain source -- a folder or zip
    file (one with a path importer), a compiled file, a missing path -- is
    handed to run_path unchanged, so it runs or fails as it did."""
    import importlib.util
    import io
    import pkgutil
    import runpy
    import sys
    import types

    path = os.fsdecode(path)
    if pkgutil.get_importer(path) is not None or not os.path.isfile(path):
        return runpy.run_path(path, init_globals=init_globals,
                              run_name="__main__")
    with io.open_code(os.path.abspath(path)) as fh:
        src = fh.read()
    if src[:len(importlib.util.MAGIC_NUMBER)] == importlib.util.MAGIC_NUMBER:
        return runpy.run_path(path, init_globals=init_globals,
                              run_name="__main__")
    key = (path, os.path.realpath(path), hashlib.sha256(src).hexdigest())
    code = _DASH_RENDER_CODE.get(key)
    if code is None:
        # dont_inherit: compiled as run_path compiles it, without this
        # module's own `from __future__ import annotations'.
        code = compile(src, path, "exec", dont_inherit=True)
        while len(_DASH_RENDER_CODE) >= _DASH_RENDER_CODE_MAX:
            del _DASH_RENDER_CODE[next(iter(_DASH_RENDER_CODE))]
        _DASH_RENDER_CODE[key] = code
    mod = types.ModuleType("__main__")
    run_globals = mod.__dict__
    if init_globals is not None:
        run_globals.update(init_globals)
    run_globals.update(__name__="__main__", __file__=path, __cached__=None,
                       __doc__=None, __loader__=None, __package__="",
                       __spec__=None)
    had_main = "__main__" in sys.modules
    old_main = sys.modules.get("__main__")
    sys.modules["__main__"] = mod
    try:
        old_argv0 = sys.argv[0]
        sys.argv[0] = path
        try:
            exec(code, run_globals)
        finally:
            sys.argv[0] = old_argv0
    finally:
        if had_main:
            sys.modules["__main__"] = old_main
        else:
            del sys.modules["__main__"]
    return run_globals.copy()


#: Names dash reads as a keyword wherever a name may stand: link(_all)
#: links every graph.  A graph named _all made link(_all g2) mean one thing
#: saved and another served (measured 23sep2026); dash.ado refuses it.
_DASH_KEYWORD_NAMES = frozenset({"_all"})


def _dash_listed_names(names, limit=5):
    """*names* quoted for a warning, each as ``_dash_display`` shows user
    text: at most *limit* of them, then how many more."""
    names = list(names)
    shown = ", ".join(repr(_dash_display(n)) for n in names[:limit])
    more = len(names) - limit
    return shown + (f" and {more:,} more" if more > 0 else "")


def _dash_item_name(item):
    """The name a graph or KPI card is registered under in a spec."""
    return str((item.get("graph_options") or {}).get("name")
               or item.get("name") or "")


def _dash_named_once(graphs, kpis):
    """``(graphs, kpis)`` less any item whose name dash keeps for itself
    (``_dash_reserved_name``) or an earlier item already has, and say so.

    Both modes key every item by its name, all the way down -- the figures,
    the cards, the saved layout(bs) page's components, the served app's
    figures -- so such a name took another item's place without a word
    (measured 23sep2026): ``g1__by__0`` beside a by() graph g1 was drawn as
    g1's first panel, a graph ``__tabs__`` replaced the saved bs page's tab
    strip, and of two graphs named g1 only the second was drawn.  dash.ado
    refuses both at registration.  Graphs are read before KPI cards, so a
    card named like a graph is the one refused.
    """
    seen = set()
    kept = {"graph": [], "KPI": []}
    reserved = {"graph": {}, "KPI": {}}
    keyword = {"graph": {}, "KPI": {}}
    repeated = {"graph": {}, "KPI": {}}
    for kind, items in (("graph", graphs), ("KPI", kpis)):
        for item in items:
            name = _dash_item_name(item)
            if _dash_reserved_name(name):
                reserved[kind][name] = None
            elif name in _DASH_KEYWORD_NAMES:
                keyword[kind][name] = None
            elif name in seen:
                repeated[kind][name] = None
            else:
                seen.add(name)
                kept[kind].append(item)
    for kind, noun in (("graph", "graph"), ("KPI", "card")):
        for names, why in (
                (list(reserved[kind]),
                 "refused: two underscores in a row are kept for the names "
                 "dash generates, such as a by() graph's panels"),
                (list(keyword[kind]),
                 "refused: it is the word link(_all) uses for every graph"),
                (list(repeated[kind]),
                 "already {verb} an earlier graph or KPI card")):
            if not names:
                continue
            one = len(names) == 1
            warnings.warn(
                f"dash: {kind} name{'' if one else 's'} "
                f"{_dash_listed_names(names)} "
                f"{why.format(verb='names' if one else 'name')}; "
                f"{'that ' + noun + ' is' if one else 'those ' + noun + 's are'}"
                f" not drawn.", UserWarning, stacklevel=3)
    return kept["graph"], kept["KPI"]


def _dash_image_problem(data):
    """What makes *data* (an SVG file's bytes) unfit for an image panel, as
    the words of a refusal ("a script element"), or None (WP-33 33-06).

    Refused rather than stripped: text that is not UTF-8 or not XML, a root
    other than ``{http://www.w3.org/2000/svg}svg``, a DOCTYPE or entity
    declaration, a stylesheet instruction, a ``script`` or
    ``foreignObject`` element in any namespace, an attribute named ``on*``
    in any case, an ``href``/``xlink:href`` other than ``#id`` or a
    base64 ``data:image/(png|jpeg|gif|svg+xml)`` address, a ``url(`` not
    followed by ``#`` in an attribute or a style element, an animation
    that sets an href, or ``javascript:`` or ``@import`` anywhere.  The
    whole file is read: no file is refused for its size (DECISIONS A-18).
    """
    import re
    import xml.etree.ElementTree as ET
    try:
        text = bytes(data).decode("utf-8")
    except (UnicodeDecodeError, TypeError):
        return "text that is not UTF-8"
    low = text.lower()
    for needle, what in (("<!doctype", "a DOCTYPE declaration"),
                         ("<!entity", "an entity declaration"),
                         ("<?xml-stylesheet", "a stylesheet instruction"),
                         ("javascript:", "a javascript: address"),
                         ("@import", "an @import rule")):
        if needle in low:
            return what
    try:
        root = ET.fromstring(bytes(data))
    except ET.ParseError:
        return "text that is not well-formed XML"
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        return "a root element other than svg"
    ext_url = re.compile(r"url\(\s*(?![\s'\"]*#)", re.I)
    data_href = re.compile(r"data:image/(png|jpeg|gif|svg\+xml);base64,"
                           r"[A-Za-z0-9+/=\s]*")
    for el in root.iter():
        local = str(el.tag).rsplit("}", 1)[-1].lower()
        if local == "script":
            return "a script element"
        if local == "foreignobject":
            return "a foreignObject element"
        if local == "style" and ext_url.search(el.text or ""):
            return "an external reference"
        for key, val in el.attrib.items():
            name = str(key).rsplit("}", 1)[-1].lower()
            if name.startswith("on"):
                return "an event handler"
            if name == "href" and not (
                    val.startswith("#") or data_href.fullmatch(val)):
                return "an external reference"
            if ext_url.search(val):
                return "an external reference"
            if (local in ("set", "animate") and name == "attributename"
                    and val.rsplit(":", 1)[-1].lower() == "href"):
                return "an external reference"
    return None


def _dash_image_check(path):
    """An image panel's file, checked: ``""``, or the refusal prefixed by
    its return code, ``"601 file <name> not found"`` or ``"198 dash image:
    <name> holds <what>; ..."`` (WP-33 33-06).  dash.ado calls it when the
    image is registered and again at build; ``<name>`` is the file's base
    name, which dash.ado echoes through ``_dash_say``."""
    import os
    p = str(path or "")
    base = os.path.basename(p) or p
    try:
        with open(p, "rb") as fh:
            data = fh.read()
    except OSError:
        return f"601 file {base} not found"
    what = _dash_image_problem(data)
    if what:
        return (f"198 dash image: {base} holds {what}; an image panel takes "
                f"an SVG with no script, event handler, foreignObject or "
                f"external reference.")
    return ""


def _dash_resolve_images(images):
    """The spec's ``images`` with each file read, checked and replaced by
    its address, ``uri`` = ``data:image/svg+xml;base64,<b64>``, keeping
    ``name``, ``caption``, ``alt`` and ``link`` (WP-33 33-06).  Both modes
    call it on the spec they load, so the served app's embedded spec
    carries the address and no path.  A refused file raises
    ``DashLimitError`` with ``_dash_image_check``'s words."""
    import base64
    out = []
    for im in images or []:
        if not isinstance(im, dict):
            continue
        err = _dash_image_check(im.get("path", ""))
        if err:
            raise DashLimitError(err.split(" ", 1)[1])
        with open(str(im.get("path", "")), "rb") as fh:
            data = fh.read()
        out.append({"name": str(im.get("name", "") or ""),
                    "caption": str(im.get("caption", "") or ""),
                    "alt": str(im.get("alt", "") or ""),
                    "link": str(im.get("link", "") or ""),
                    "uri": "data:image/svg+xml;base64,"
                           + base64.b64encode(data).decode("ascii")})
    return out


def _dash_cap_spec(spec, limits):
    """The spec with at most ``graphs`` items and ``plots`` plots a graph,
    and each item under a name of its own (``_dash_named_once``).

    dash.ado refuses all three at registration; this is the renderer's own
    bound for a spec that did not come through it.  Items are kept in layout
    order -- the registry, as typed -- and each graph keeps its first plots.
    Returns a new dict; the caller's is not modified.
    """
    if not isinstance(spec, dict):
        return spec
    graphs = list(spec.get("graphs") or [])
    kpis = list(spec.get("kpis") or [])
    bo = spec.get("build_options") or {}
    out = dict(spec)

    # First, so a refused item takes no place under the graphs limit.
    graphs, kpis = _dash_named_once(graphs, kpis)

    n_items = len(graphs) + len(kpis)
    if n_items > limits["graphs"]:
        order = _dash_layout_order(bo.get("registry", ""), graphs, kpis)
        keep = set(order[:limits["graphs"]])
        graphs = [g for g in graphs
                  if str((g.get("graph_options") or {}).get("name")
                         or g.get("name") or "") in keep]
        kpis = [k for k in kpis if str(k.get("name") or "") in keep]
        warnings.warn(
            f"dash: {n_items:,} graphs and KPI cards, more than the "
            f"{limits['graphs']:,} a dashboard draws; the first "
            f"{limits['graphs']:,} in the registry are drawn. "
            f"{_dash_limit_hint('graphs', 'draw more', start=True)}.",
            UserWarning, stacklevel=2)

    # Image panels (WP-33 33-06): under a name no graph or card has and
    # dash does not keep, and at most limits["images"] of them, the first
    # in the spec's order -- the registry's.  A spec without the key is
    # left without it.
    if "images" in spec:
        taken = {_dash_item_name(i) for i in list(graphs) + list(kpis)}
        images, refused = [], []
        for im in spec.get("images") or []:
            if not isinstance(im, dict):
                continue
            iname = str(im.get("name") or "")
            if (not iname or _dash_reserved_name(iname)
                    or iname in _DASH_KEYWORD_NAMES or iname in taken):
                refused.append(iname)
                continue
            taken.add(iname)
            images.append(im)
        if refused:
            one = len(refused) == 1
            warnings.warn(
                f"dash: image name{'' if one else 's'} "
                f"{_dash_listed_names(refused)} "
                f"{'is' if one else 'are'} another item's or kept by dash; "
                f"{'that image is' if one else 'those images are'} not "
                f"drawn.", UserWarning, stacklevel=2)
        if len(images) > limits["images"]:
            warnings.warn(
                f"dash: {len(images):,} image panels, more than the "
                f"{limits['images']:,} a dashboard draws; the first "
                f"{limits['images']:,} in the registry are drawn. "
                f"{_dash_limit_hint('images', 'draw more', start=True)}.",
                UserWarning, stacklevel=2)
            images = images[:limits["images"]]
        out["images"] = images

    capped = []
    for g in graphs:
        plots = g.get("plots") or []
        if len(plots) > limits["plots"]:
            gname = (g.get("graph_options") or {}).get("name") \
                or g.get("name") or ""
            warnings.warn(
                f"dash: graph {_dash_display(str(gname))!r} has "
                f"{len(plots):,} plots, more than the {limits['plots']:,} "
                f"one graph draws; the first {limits['plots']:,} are drawn. "
                f"{_dash_limit_hint('plots', 'draw more', start=True)}.",
                UserWarning, stacklevel=2)
            g = dict(g)
            g["plots"] = list(plots[:limits["plots"]])
        capped.append(g)
    out["graphs"] = capped
    out["kpis"] = kpis

    # What the layout says, read whole (_dash_layout_check): a layout the
    # renderer cannot read, and a placement of an item the spec does not
    # have, were drawn some other way in silence -- and the second one
    # differently in each mode.
    def _item_names(gs, ks):
        return ({str((g.get("graph_options") or {}).get("name")
                     or g.get("name") or "") for g in gs}
                | {str(k.get("name") or "") for k in ks
                   if isinstance(k, dict)}) - {""}
    _layout, _problem = _dash_layout_check(
        bo.get("layout", ""),
        _item_names(capped, kpis + list(out.get("images") or [])),
        _item_names(spec.get("graphs") or [],
                    list(spec.get("kpis") or [])
                    + list(spec.get("images") or [])))
    if _problem:
        warnings.warn(_problem, UserWarning, stacklevel=2)
    if _layout != bo.get("layout", ""):
        bo = dict(bo, layout=_layout)
        out["build_options"] = bo

    # The layout grid.  The saved page pads its grid to rows x cols cells,
    # and the served template does the same on every session: layout(4000
    # 4000) of two graphs peaked at 1.5 GB, and layout(99999 99999) never
    # finished (measured 23sep2026, WP-20).  No grid needs more cells than a
    # dashboard holds items, so a larger one is drawn as layout(auto).
    _cells = _dash_layout_cells(_layout)
    if _cells is not None and _cells > limits["graphs"]:
        _shown = (f"{_cells:,}" if _cells < 10 ** 18 else "too many")
        warnings.warn(
            f"dash: layout({_dash_display(str(_layout))}) asks for a grid of "
            f"{_shown} cells, more than the {limits['graphs']:,} graphs and "
            f"KPI cards a dashboard holds; it is drawn as layout(auto). "
            f"{_dash_limit_hint('graphs', 'allow a larger grid', start=True)}.",
            UserWarning, stacklevel=2)
        out["build_options"] = dict(bo, layout="auto")
    return out


_WEBGL_THRESHOLD = 10_000

# Every ColumnDataSource carries this column: the row's position in the
# primary frame.  The filter callback used to compute one boolean mask from
# the primary source and apply it BY ROW INDEX to every source, on the
# strength of an inline comment claiming they all shared a row universe.
# They do not -- a by() graph gets one source per facet holding only that
# facet's rows, and a qualified graph a pre-filtered one -- so the mask
# landed on different observations entirely.  Masking on identity rather
# than position is robust to a shorter or reordered source.  An integer is
# enough; a string key would cost real bytes in a file already over a
# megabyte.
_ROW_ID_COLUMN = _DASH_RP + "_row__"
#: The tag on every marker-label Text glyph (WP-47 MS-15).
_DASH_MLABEL_TAG = "dash_mlabel"
_DASH_MLABEL_X = _DASH_RP + "_mlabel_x"
_DASH_MLABEL_Y = _DASH_RP + "_mlabel_y"
_DASH_JITTER_X = _DASH_RP + "_xjit"
_DASH_JITTER_Y = _DASH_RP + "_yjit"
# Width of the filterposition(left) sidebar on the plain layout path, in
# pixels.  The Bootstrap path expresses the same thing as a grid span; this
# path has no grid to span, so it needs a number.  Wide enough for a slider
# plus its title at the default font.
_SIDEBAR_WIDTH_PX = 240

# The pages that run no script at all: the one written for a dashboard with
# nothing to show, and the page that forwards a browser to a served
# dashboard (WP-30 P1.29.8, A103).
_DASH_CSP_NO_SCRIPTS = "default-src 'none'"


def _dash_csp_meta(policy: str) -> str:
    """The <meta> element that makes ``policy`` a page's CSP.

    The one writer of that element, for the saved page and the served one.
    The policy is spliced into an HTML attribute -- and on the served page
    into a Jinja template's source as well -- so it is held to the
    characters such a policy is written in: ASCII letters and digits, the
    space, and ``' * + - . / : ; = _``.  Anything else is refused rather
    than escaped: a quote, an angle bracket, an ampersand or a brace could
    end the attribute or open markup or a Jinja tag, and a comma, which
    separates policies in a header, has no place in one.

    Args:
        policy: A serialized policy, its directives separated by ``;``.

    Returns:
        ``<meta http-equiv="Content-Security-Policy" content="...">``.

    Raises:
        TypeError: if ``policy`` is not a string.
        ValueError: if it is blank or holds any other character.
    """
    if not isinstance(policy, str):
        raise TypeError("dash: a Content-Security-Policy must be a string, "
                        "not %s" % (type(policy).__name__,))
    if not policy.strip() or not re.fullmatch(r"[A-Za-z0-9 '*+\-./:;=_]+",
                                              policy):
        raise ValueError(
            "dash: refusing Content-Security-Policy text %r: a policy is "
            "written in ASCII letters, digits, spaces and ' * + - . / : ; = _"
            % (policy[:80],))
    return '<meta http-equiv="Content-Security-Policy" content="%s">' % policy


def _dash_script_hashes(html: str) -> list:
    """The base64 SHA-256 of every inline script a browser would run in
    ``html``: the ``'sha256-...'`` sources a policy names to admit exactly
    those scripts (WP-30 P1.29).

    Threat: an injected inline script.  The saved page's policy used to
    admit every inline script ('unsafe-inline'); it now names each script
    Bokeh wrote by this hash, so one that reached the page any other way
    does not run.  The caller hashes Bokeh's own fragments, never the
    finished page: hashing the page would bless a script an escaping fault
    let into dash's HTML (``_dash_seal_saved_page`` refuses such a page).

    A script element opens at ``<script`` followed by a space, ``>`` or
    ``/``, case-insensitively, and its text runs to the next ``</script``,
    or to the end of ``html`` when there is none -- as a browser reads it.
    It runs inline when it has no ``src`` and its ``type`` is absent,
    empty, ``module`` or a JavaScript MIME type (trimmed, any case); a
    JSON block or any other type is data.  The digest is taken over the
    text with CR LF and CR made LF, encoded as UTF-8, because a browser
    normalises line endings before it hashes: a page written with CRLF on
    Windows still matches (measured).  One pass, no backtracking over a
    script's text; a saved page of 1.7 MB takes about 7 ms (measured).

    Args:
        html: An HTML page or fragment.

    Returns:
        The distinct digests, sorted, without the ``sha256-`` prefix.

    Raises:
        TypeError: if ``html`` is not a string.
    """
    import base64
    import hashlib
    if not isinstance(html, str):
        raise TypeError("dash: a page to hash must be a string, not %s"
                        % (type(html).__name__,))
    open_re = re.compile(r"<script(?=[\s>/])([^>]*)>", re.I)
    close_re = re.compile(r"</script", re.I)
    attr_re = re.compile(r"""([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'"""
                         r"""|([^\s"'=<>`]+)))?""")
    js_types = ("", "module", "application/ecmascript",
                "application/javascript", "application/x-ecmascript",
                "application/x-javascript", "text/ecmascript",
                "text/javascript", "text/javascript1.0", "text/javascript1.1",
                "text/javascript1.2", "text/javascript1.3",
                "text/javascript1.4", "text/javascript1.5", "text/jscript",
                "text/livescript", "text/x-ecmascript", "text/x-javascript")
    found = set()
    pos = 0
    while True:
        m = open_re.search(html, pos)
        if m is None:
            break
        close = close_re.search(html, m.end())
        stop = len(html) if close is None else close.start()
        pos = len(html) if close is None else close.end()
        attrs = {}
        for a in attr_re.finditer(m.group(1)):
            name = a.group(1).lower()
            if name not in attrs:         # the first wins, as in HTML
                attrs[name] = next((v for v in a.group(2, 3, 4)
                                    if v is not None), "")
        if "src" in attrs or \
                attrs.get("type", "").strip().lower() not in js_types:
            continue
        body = html[m.end():stop].replace("\r\n", "\n").replace("\r", "\n")
        found.add(base64.b64encode(
            hashlib.sha256(body.encode("utf-8")).digest()).decode("ascii"))
    return sorted(found)


def _dash_harden_origin_check() -> bool:
    """Put _dash_strict_match_host in the place of a lenient Bokeh matcher.

    Bokeh's websocket handler checks each handshake's origin with
    ``bokeh.server.util.check_allowlist``, which calls that module's
    ``match_host`` -- its one caller, and the handler its only one, in
    bokeh 3.8 and 3.9 alike.  Bokeh's own matcher is asked about a host it
    must refuse, and only when it admits it is it replaced, so a Bokeh that
    already matches label for label is left as it is.

    WP-30 P1.30 (A109, critic C2): a Bokeh without either name is a named
    error, and after any replacement ``check_allowlist`` -- the handler's
    own path, imported at call time -- must refuse the probe, else a
    handler that stopped calling ``match_host`` would keep a lenient check.
    Idempotent: the bokeh serve branch calls it for every session.

    Returns:
        True when the matcher was replaced.

    Raises:
        RuntimeError: naming the internal, the bokeh version and
            dash_setup; the server is not started.
    """
    import bokeh.server.util as _bokeh_util
    for _name in ("match_host", "check_allowlist"):
        if not callable(getattr(_bokeh_util, _name, None)):
            raise RuntimeError(
                "dash: this Bokeh (bokeh %s) has no bokeh.server.util.%s, "
                "which dash's websocket origin check relies on; the server "
                "was not started. Run dash_setup for a verified bokeh."
                % (_dash_bokeh_shown(), _name))
    replaced = False
    if _bokeh_util.match_host("localhost.dash-origin-check.invalid:1",
                              "localhost:1"):
        _bokeh_util.match_host = _dash_strict_match_host
        replaced = True
    if _bokeh_util.check_allowlist("localhost.dash-origin-check.invalid:1",
                                   ["localhost:1"]):
        raise RuntimeError(
            "dash: this Bokeh (bokeh %s) admits a websocket origin that only "
            "begins with an allowed host, and dash could not make the check "
            "exact; the server was not started. Run dash_setup for a "
            "verified bokeh." % (_dash_bokeh_shown(),))
    return replaced
#: P0.12a (K-3): the line before a printed link-file path; the launcher's
#: ready line 2 too.  It never holds the key.
_DASH_LINK_SAID = ("dash: the dashboard opens only through its link, which "
                   "holds a key made for this run; the link is in this file, "
                   "which only you can read:")
#: P0.12a (round 2, K-9): the warning before the one printed link, when no
#: folder takes the link file.  %s is an exception's type name only.
_DASH_LINK_UNWRITTEN = ("dash: WARNING -- the dashboard's link could not be "
                        "written to a file (%s), so it is printed on the next "
                        "line, this once; it holds the dashboard's key, which "
                        "is now in this output and in any log of it, and "
                        "anyone who can read them can open the dashboard "
                        "while this server runs.")


def _dash_new_token():
    """A new key (WP-29 P0.12a): ``secrets.token_urlsafe(32)``, 43
    characters, 256 bits.  Threat: a guessable key."""
    import secrets
    return secrets.token_urlsafe(32)


def _dash_check_auth_internals():
    """Check the Bokeh internals the key check uses (WP-30 P1.30, A109).

    Threat: a Bokeh release that renames the AuthProvider hook (dash's
    override would be ignored and Gate A would admit every request) or
    changes the session token's layout (Gate A would refuse every
    websocket).  The imports must succeed, ``get_user_async`` and
    ``get_login_url`` must be properties of ``AuthProvider``, and a token
    Bokeh makes with the key in its arguments must read back through
    :func:`_dash_ws_payload`.

    Raises:
        RuntimeError: naming the internal, the bokeh version and
            dash_setup; the server is not started.
    """
    def _fail(what):
        return RuntimeError(
            "dash: this Bokeh (bokeh %s) lacks %s, which the served app's "
            "key check uses; the server was not started. Run dash_setup "
            "for a verified bokeh." % (_dash_bokeh_shown(), what))
    try:
        from bokeh.server.auth_provider import AuthProvider
        from bokeh.util.token import (generate_jwt_token,
                                      generate_session_id, get_token_payload)
    except Exception as e:
        raise _fail("%s (%s)" % (type(e).__name__, str(e)[:200])) from None
    del get_token_payload
    for hook in ("get_user_async", "get_login_url"):
        if not isinstance(getattr(AuthProvider, hook, None), property):
            raise _fail("the AuthProvider hook %s" % hook)
    try:
        tok = generate_jwt_token(
            generate_session_id(),
            extra_payload={"arguments": {_DASH_TOKEN_ARG: [b"dash-probe"]}})
        got = _dash_one_value(((_dash_ws_payload("bokeh, " + tok) or {})
                               .get("arguments") or {}).get(_DASH_TOKEN_ARG))
    except Exception:
        got = None
    if got not in (b"dash-probe", "dash-probe"):
        raise _fail("the session token's layout")


def _dash_token_auth(expected):
    """Gate A (WP-29 P0.12a): a Bokeh ``AuthProvider`` that admits a
    request only with the key *expected*, and refuses every other with a
    constant 403 in ``prepare``, before any handler body and before the
    websocket upgrade.  Built here so tornado is imported only when a
    Server is.  Threat: another account reading the data over loopback.

    WP-30 P1.30 (A109): the internals it rests on are checked first
    (:func:`_dash_check_auth_internals`), and the built provider must
    answer with dash's own hooks, else RuntimeError."""
    _dash_check_auth_internals()
    from bokeh.server.auth_provider import AuthProvider
    from tornado.web import HTTPError
    if not _dash_token_valid(expected):
        raise ValueError("dash: the served app was given no valid key")

    async def _admit(handler):
        if _dash_token_matches(_dash_request_token(handler), expected):
            return "dash"
        raise HTTPError(403, reason=_DASH_TOKEN_REFUSAL)

    def _refuse(handler):
        raise HTTPError(403, reason=_DASH_TOKEN_REFUSAL)

    class _DashTokenAuth(AuthProvider):
        @property
        def get_user_async(self):
            return _admit

        @property
        def get_login_url(self):
            return _refuse

    prov = _DashTokenAuth()
    if prov.get_user_async is not _admit or prov.get_login_url is not _refuse:
        raise RuntimeError(
            "dash: this Bokeh (bokeh %s) does not use the AuthProvider hook "
            "dash's key check overrides; the server was not started. Run "
            "dash_setup for a verified bokeh." % (_dash_bokeh_shown(),))
    return prov


# The viewport <meta> both pages declare (WP-28 E14): without it a mobile
# browser lays the page out at its 980px default and zooms the whole thing
# out to fit, so every breakpoint below 980px is unreachable on a phone and
# the text is unreadable.  Found by opening a dashboard at 375px:
# window.innerWidth reported 980.  A module constant, not inlined into
# the saved page's head (_dash_saved_head), because the served template
# needs it too and cannot copy a method or a string built inside one.
_DASH_VIEWPORT_META = ('<meta name="viewport" '
                       'content="width=device-width, initial-scale=1">')


#: Stata's anglestyles: the anglestyle-*.style files it installs under
#: ado/base/style, each name with the ``set val`` its file declares.  The
#: names are case-sensitive, as Stata's style names are -- measured
#: 23sep2026, ``mlabangle(Vertical)`` is "named style Vertical not found in
#: class anglestyle" and draws horizontal.
_DASH_ANGLESTYLES = {
    "default": 0.0, "zero": 0.0, "horizontal": 0.0, "forty_five": 45.0,
    "ninety": 90.0, "vertical": 90.0, "rhorizontal": 180.0,
    "rvertical": 270.0, "two_seventy": 270.0, "stdarrow": 28.64,
}


#: The style classes twoway reads a style word through (WP-45 ST-1,
#: D-45-02.a), each as its .class file's ``_unabbrev`` reads a word: the
#: ``syntax`` option names in the class's order, each ``(name, minimum,
#: canonical)`` -- the minimum is the option's capital letters, and a typed
#: word is taken when it is lower case and a prefix of *name* at least
#: *minimum* long (Stata's option abbreviation) -- and the canonical name
#: the class draws for it.  The canonicals: compass2dir n ne e se s sw w nw
#: c; tb_orientstyle its four names; clockdir 0-12 as text; gridringstyle
#: the ring, 0 or 1; anglestyle degrees as text; connectstyle direct,
#: ascending, stairstep, stepstair (twoway's stairstep_up) or none.
#: Measured word by word: test/fixtures/style_words_truth.json
#: (scripts/extract_style_words_truth.do).  dash_parse.mata's
#: _dash_style_word holds the same tables.
_DASH_STYLE_NAMES = {
    "compass2dir": (
        ("north", 1, "n"), ("south", 1, "s"), ("east", 1, "e"),
        ("west", 1, "w"), ("nwest", 2, "nw"), ("neast", 2, "ne"),
        ("swest", 2, "sw"), ("seast", 2, "se"), ("center", 1, "c"),
        ("top", 1, "n"), ("bottom", 1, "s"), ("left", 1, "w"),
        ("right", 1, "e")),
    "tb_orientstyle": (
        ("horizontal", 3, "horizontal"), ("vertical", 4, "vertical"),
        ("rhorizontal", 4, "rhorizontal"), ("rvertical", 5, "rvertical")),
    "clockdir": (
        ("center", 1, "0"), ("top", 1, "12"), ("bottom", 1, "6"),
        ("left", 1, "9"), ("right", 1, "3")),
    "gridringstyle": (("inside", 1, "0"), ("outside", 1, "1")),
    "anglestyle": (
        ("horizontal", 1, "0"), ("vertical", 1, "90"),
        ("rhorizontal", 2, "180"), ("rvertical", 2, "270")),
    "connectstyle": (
        ("connected", 1, "direct"), ("direct", 1, "direct"),
        ("line", 1, "direct"), ("stairstep", 1, "stairstep"),
        ("upstairstep", 1, "stepstair"), ("stepstair", 4, "stepstair"),
        ("ascending", 1, "ascending"), ("none", 1, "none"),
        ("i", 1, "none")),
}

#: The words each class takes exactly, whatever its option names say
#: (D-45-02.a): clockdir's numbers 0-12 as written (its style files; 03
#: and 3.0 are noted), anglestyle's 45 and 270, connectstyle's L
#: (ascending; l is Line), J (stairstep) and its style file stairstep_up.
_DASH_STYLE_EXACT = {
    "clockdir": {str(_k): str(_k) for _k in range(13)},
    "anglestyle": {"45": "45", "270": "270"},
    "connectstyle": {"L": "ascending", "J": "stairstep",
                     "stairstep_up": "stepstair"},
}

#: compass2dir's words of at most two characters that no option name took
#: (its ``wc == 0`` branch): the capitals N S E W NE NW SE SW and T B R L,
#: then a clock number 0-12 (read as a number: 03 is 3) by the clock's
#: compass point.
_DASH_COMPASS_CAPS = {"N": "n", "S": "s", "E": "e", "W": "w",
                      "NE": "ne", "NW": "nw", "SE": "se", "SW": "sw",
                      "T": "n", "B": "s", "R": "e", "L": "w"}


def _dash_style_word(cls, w):
    """The canonical name style class *cls* reads the word *w* as, or ""
    for a word the class does not take (WP-45 ST-1, D-45-02.a).

    *cls* is one of compass2dir, tb_orientstyle, clockdir, gridringstyle,
    anglestyle and connectstyle (:data:`_DASH_STYLE_NAMES`).  The word,
    blanks around it dropped, is first one of the class's exact words
    (:data:`_DASH_STYLE_EXACT`), then a lower-case abbreviation of one of
    its option names in the class's order, at least the option's minimum
    long; for compass2dir, a word of at most two characters no name took
    is one of its capitals or a clock number 0-12.  Case counts: ``nor``
    is north, ``NOR``, ``Ne`` and ``Vertical`` are nothing, as twoway
    notes them.  A fixed table read by value: no user text reaches a
    pattern.

    Args:
        cls: The style class's name.
        w: The word as typed (None reads as "").

    Returns:
        The canonical name (see :data:`_DASH_STYLE_NAMES`), or "".
    """
    names = _DASH_STYLE_NAMES.get(cls)
    if names is None:
        return ""
    t = str(w if w is not None else "").strip()
    if not t or any(c.isspace() for c in t):
        return ""
    exact = _DASH_STYLE_EXACT.get(cls, {})
    if t in exact:
        return exact[t]
    for name, minimum, canon in names:
        if len(t) >= minimum and name.startswith(t):
            return canon
    if cls != "compass2dir" or len(t) > 2:
        return ""
    if t in _DASH_COMPASS_CAPS:
        return _DASH_COMPASS_CAPS[t]
    try:
        v = float(t)
    except ValueError:
        return ""
    if math.isfinite(v) and v == int(v) and 0 <= v <= 12:
        return _DASH_COMPASS_CLOCK[int(v)]
    return ""


def _jitter_seed(options: dict) -> "int | None":
    """Return the jitter RNG seed a plot asked for, under either spelling.

    Stata's option is ``jitterseed(#)``; ``jseed(#)`` is dash's own shorthand
    and the only one the code used to read. Five separate places read it --
    ``_build_jitter_source``, ``map_dropline``, ``map_scatteri``,
    ``_resolve_seed`` and the generated server app -- so a command pasted out
    of a do-file drew an unseeded cloud, different on every render, while
    dash reported ``jitterseed()`` as an option it had ignored.

    ``jseed()`` wins when both are given: it is the more specific spelling
    and the one a dash user wrote deliberately.

    Args:
        options: Translated plot-level options.

    Returns:
        The seed, or ``None`` when none was given or it is not a
        non-negative integer -- which is reported: numpy's Generator takes
        nothing else, so ``default_rng(-1)`` raised out of the mapper and
        took the render down, and ``2.5`` was quietly truncated to 2.
    """
    for key in ("jseed", "jitterseed"):
        raw = str(options.get(key, "") or "").strip()
        if raw:
            # The same rule as dash.ado's table (jitterseed=int,0): any
            # spelling of a non-negative integer, 123, 123.0 or 1e6 alike.
            try:
                val = float(raw)
            except ValueError:
                val = float("nan")
            if np.isfinite(val) and val >= 0 and val == int(val):
                return int(val)
            # Once per render: every by() panel read it and said so again.
            _dash_warn_once(
                (key, raw, "seed"),
                f"dash: {key}({_dash_display(raw)}) must be a non-negative "
                f"integer; drawing unseeded.",
            )
            return None
    return None


def _md_span(span: int) -> int:
    """The medium-breakpoint span for a cell whose large-breakpoint span is *span*.

    A tablet is not a wide display: four columns that work at 1440px are
    cramped at 768px, so anything narrower than a half width doubles up.

    Args:
        span: The 12-column span used at the large breakpoint.

    Returns:
        The span to use at the medium breakpoint.
    """
    if span <= 3:
        return 6
    if span <= 4:
        return 6
    return span


#: The bins a zscale(log) line's stepped colour key is drawn in (WP-32):
#: BokehJS bins a LogColorMapper equally in log space, so each of these
#: takes the colour of the level its centre falls in.
_DASH_LOG_STEP_BINS = 1024


# ---------------------------------------------------------------------------
# CSS color sanitizer — used to harden KPI color/bgcolor before they are
# embedded in inline style attributes within the filter callback HTML.
# ---------------------------------------------------------------------------

_CSS_COLOR_RE = re.compile(
    r"^\s*(?:"
    r"#[0-9a-fA-F]{3,8}"                                   # hex: #RGB, #RRGGBB, #RRGGBBAA
    r"|rgb\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)"  # rgb(r,g,b)
    r"|rgba\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*[\d.]+\s*\)"  # rgba(r,g,b,a)
    r"|hsl\(\s*\d+\s*,\s*\d+%?\s*,\s*\d+%?\s*\)"           # hsl(h,s%,l%)
    r"|hsla\(\s*\d+\s*,\s*\d+%?\s*,\s*\d+%?\s*,\s*[\d.]+\s*\)"  # hsla(h,s%,l%,a)
    r"|[a-zA-Z]{2,30}"                                      # named color (letters only)
    r")\s*$"
)


# ---------------------------------------------------------------------------
# if_expr AST whitelist validator — prevents RCE via df.query(engine="python")
# ---------------------------------------------------------------------------
# pandas.DataFrame.query(engine="python") lets callers use @var references to
# access local Python objects.  A crafted expression such as
#   @pd.io.common.os.system("id")  →  triggers os.system() before the filter
# The regex blacklist in the old code did NOT block @ references.
#
# The safe design: parse the user-supplied expression as a Python AST and
# accept only a narrow whitelist of node types (comparisons, boolean ops,
# column-name references, and literals).  Any other node — Call, Attribute,
# Subscript, Lambda, comprehension, etc. — is rejected outright.
# ---------------------------------------------------------------------------

import ast as _ast


def _mband_default_bands(n: int) -> int:
    """Stata's default number of median bands, for mband and mspline.

    ``round(min(10*log10(N), sqrt(N)))``, raised to at least ``min(N, 2)``
    (_gs_default_bands.ado:5-17) -- the same expression as the histogram
    bin rule, but ROUNDED where the histogram rule truncates.

    NOTE: this is NOT what Stata documents.  `help twoway_mband` says
    ``max(10, round(10*log10(N)))``, which would give 19 bands on auto
    where Stata draws 9.  The rule was first recovered by measurement (all
    14 probed (N, bands) pairs, N=25 to N=2246, fixture
    ``mband_default_band_count_rule_search``) and then found in
    _gs_default_bands.ado, which both mband and mspline call; the floor of
    min(N, 2) came with it (WP-18), so two observations make two knots.

    dash previously used an invented ``clip(ceil(n/5), 2, 20)``, which gives
    15 bands on auto.

    Args:
        n: Number of usable observations.

    Returns:
        The band count, at least 1.
    """
    return int(_dash_js("dash_r_mband_default_bands", float(n)))


def _resolve_level(options: dict, default: float = _DEFAULT_LEVEL,
                   ptype: str = "") -> float:
    """Return the confidence level for a CI layer.

    Args:
        options: Translated plot-level options; ``level()`` wins when present.
        default: The session default, from ``c(level)``.
        ptype:   The plot type.  On ``lpolyci`` the valid range is twoway's,
                 10 to 99.99 inclusive (WP-29 P0.9; dash.ado refuses the
                 rest, so only a hand-written spec gets here); elsewhere
                 any finite number, as twoway lfitci, qfitci and fpfitci
                 take it (WP-31 C10a; :func:`_dash_ci_t` gives the band at
                 such a level).  The band and the legend key read the
                 level through this one resolver.

    Returns:
        The level; a value out of range or not a number gives one note
        (``_dash_warn_once``, per option, type and value) and *default*.
    """
    raw = options.get("level", None)
    if raw is None or str(raw).strip() == "":
        return float(default)
    lp = (str(ptype) == "lpolyci")
    try:
        val = float(str(raw).strip())
        ok = math.isfinite(val) and ((10.0 <= val <= 99.99) if lp
                                     else True)
    except (TypeError, ValueError):
        _dash_warn_once(("level", str(ptype), str(raw)),
                        f"dash: level({raw}) is not a number; using "
                        f"{default}.")
        return float(default)
    if not ok:
        bounds = ("between 10 and 99.99 inclusive" if lp
                  else "a finite number")
        _dash_warn_once(("level", str(ptype), str(raw)),
                        f"dash: level({raw}) must be {bounds}; using "
                        f"{default}.")
        return float(default)
    return val


def _resolve_seed(options: dict, default: int = 42) -> int:
    """Return the RNG seed for a resampling layer.

    The seed option seeds jitter and, here, qfitci's bootstrap fallback band
    (lpolyci's band is analytic since WP-29 P0.9),
    so a user who needs a different resample draw can ask for one instead of
    always getting seed 42. Stata spells it ``jitterseed()`` and dash also
    accepts ``jseed()``; :func:`_jitter_seed` reads both.
    """
    seed = _jitter_seed(options)
    return default if seed is None else seed


def _dash_smcl_escape(text, braces=True):
    """*text* as Stata must show it: never read as SMCL, never a control.

    The Python twin of Mata ``_dash_smcl_text`` (dash_parse.mata): NUL is
    dropped; C0 controls, DEL and the C1 range (U+0080-U+009F, which Mata
    sees as the bytes 194 128-159) become ``?``; and, with *braces*, ``{``
    and ``}`` become ``{c -(}`` and ``{c )-}``.  For UTF-8 text the two give
    equal strings (test_render_log_clean.cscript NC-06).

    Why (WP-30 P1.26a, rule 1): a note echoes the user's text -- an option
    value, a label, a graph name -- and ``SFIToolkit.errprintln`` and
    ``displayln`` read SMCL, so an unescaped ``{stata ...}``, ``{browse
    ...}`` or ``{view ...}`` would draw a link that runs a command when
    clicked, and ESC/CSI bytes could drive console Stata's terminal.
    *braces* false is for stderr, which Stata logs literally.

    It reads no module-level name, so the served app can carry a copy.
    """
    s = str(text).replace("\x00", "")
    s = "".join("?" if (1 <= ord(c) <= 31 or 127 <= ord(c) <= 159) else c
                for c in s)
    if braces:
        s = s.replace("{", "\x00").replace("}", "{c )-}")
        s = s.replace("\x00", "{c -(}")
    return s


def _dash_emit_note(text, sfi=None):
    """Print one note as twoway prints its notes; return the line, no SMCL.

    Measured (StataNow 19.5, section 06 "Stata truth"): twoway prints a
    named-style note as ``{txt}(note:  ...)`` on Stata's error stream, which
    ``quietly`` and ``set output error`` show and ``capture`` hides; its
    estimator note ``(note:  regress could not fit model)`` and its scheme
    note ``(note: scheme X not found, using s2color)`` are plain text, which
    ``quietly`` hides.  So a note is one line ``(note:  dash: ...)`` through
    ``SFIToolkit.errprintln("{txt}...")``, and dash's copies of those two
    twoway notes print as they are through ``displayln("{txt}...")``.

    A leading ``dash: note: `` becomes ``dash: `` (the R-8 notes already say
    "note"); the text is cut to 4,000 characters and SMCL-escaped
    (:func:`_dash_smcl_escape`).  Outside Stata, off the main thread, or if
    Stata's call fails, the line goes to stderr as plain text.  It never
    raises, and it never names a file or line of dash's own code.

    Self-contained -- it imports what it needs and reads no module-level
    name but ``_dash_smcl_escape`` -- because the served app carries a copy
    of it (WP-30 S23).  *sfi* is a stand-in for Stata's module (tests).
    """
    import re
    import sys
    import threading
    t = str(text)
    if t.startswith("dash: note: "):
        t = "dash: " + t[len("dash: note: "):]
    # WP-49 LT-25: a named-style note is twoway's sentence and is printed
    # without dash's mark, as twoway prints it; a second copy of one
    # twoway prints twice travels as "dash twoway#<k>: " so it is not
    # merged with the first.
    # D80 batch 1: so is the class line twoway prints after alwidth()'s,
    # "linewidth not found in scheme, default attributes used".
    if re.match(r"(?:dash|dash twoway#[0-9]+): (?:named style .* not found "
                r"in class \S+|[a-z]+ not found in scheme), default "
                r"attributes used$", t):
        t = t.split(": ", 1)[1]
    # D80 batch 14: legend(order())'s line is twoway's as it is, not
    # "(note:  ...)", on the error stream (note_title_truth.json order:
    # quietly shows it), each copy too.
    bare = re.match(r"(?:dash|dash twoway#[0-9]+): .+ not an integer, "
                    r"option order\(\) ignored$", t) is not None
    if bare:
        t = t.split(": ", 1)[1]
    if len(t) > 4000:
        t = t[:3997] + "..."
    plain = re.match(
        r"dash: .*: \(note:  (?:regress|fracpoly) could not fit model\)$"
        r"|dash scheme: \(note: scheme \S+ not found, using s2color\)",
        t) is not None
    line = t if (plain or bare) else "(note:  " + t + ")"
    mod = sfi
    if mod is None:
        try:
            import sfi as mod  # Stata's own module, present in Stata only
        except ImportError:
            mod = None
    fn = getattr(getattr(mod, "SFIToolkit", None),
                 "displayln" if plain else "errprintln", None)
    if fn is not None and threading.current_thread() is threading.main_thread():
        try:
            fn("{txt}" + _dash_smcl_escape(line))
            return line
        except Exception:
            pass
    try:
        print(_dash_smcl_escape(line, braces=False), file=sys.stderr,
              flush=True)
    except (OSError, ValueError):
        pass
    return line


#: The notes already raised this render, keyed ``(option, value, what)``.
#: One bad option is read by more than one site -- ``connected``'s
#: lcolor() by the line and by the marker border, ``rcapsym``'s mcolor()
#: by two dot renderers, everything by every by() panel -- and each said
#: so again: four lines for one mistake, where twoway prints its note
#: once.  Module state, cleared by ``_dash_reset_notes`` at the start of
#: every render in both modes.  The generated app gets its own
#: ``_DASH_NOTED = set()`` written out beside these helpers.
_DASH_NOTED: set = set()

#: D80 batch 7: where the notes raised next are raised -- the by() panel
#: (``panel``) and the twoway plot (``plot``, the plot group a layer of
#: several y belongs to) -- set by the render loops through
#: :func:`_dash_note_place` and read by :func:`_dash_warn_once`.  Each
#: thread its own (the served app builds a session's figures on one
#: thread), so no place is shared across sessions.  The generated app gets
#: its own, written out beside ``_DASH_NOTED``.
_DASH_NOTE_PLACE = __import__("threading").local()

#: D80 batch 14 (BUGS.md "A stylelist naming one unknown colour for each of
#: two y prints its note once a plot; twoway prints it once each y"): the
#: plot options dash.ado reads as stylelists (dash_parse.mata's
#: _dash_stylelist_keys(), each y its own element), whose notes twoway
#: prints once each y that holds an element it cannot read -- the repeats
#: =, .. and ... included (test/fixtures/note_count_truth.json stylelist:
#: mcolor(bogus bogus bogus) on three y 6, mcolor(bogus) on three y 2,
#: mcolor(bogus ...) 6).  A whole-plot option (lalign(), mlalign(), p()) is
#: noted once a plot (lalign|line|2|bogus 2, p|scatter|2|bogus 1).  Sorted,
#: so the served app's copy is the same text every build.
_DASH_STYLELIST_NOTE_OPTS = (
    # BEGIN table _DASH_STYLELIST_NOTE_OPTS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "acolor", "alcolor", "alpattern", "alstyle", "alwidth", "astyle",
    "barwidth", "base", "bfcolor", "blcolor", "blstyle", "bmlinestyle",
    "bstyle", "clcolor", "clpattern", "clstyle", "clwidth", "cmissing", "color",
    "connect", "dlstyle", "dstyle", "fcolor", "fintensity", "jitter", "lcolor",
    "lpattern", "lstyle", "lwidth", "mcolor", "mfcolor", "mlabangle",
    "mlabcolor", "mlabel", "mlabformat", "mlabgap", "mlabposition", "mlabsize",
    "mlabtextstyle", "mlcolor", "mlpattern", "mlstyle", "mlwidth", "msangle",
    "msize", "mstyle", "msymbol", "pstyle",
    # END table _DASH_STYLELIST_NOTE_OPTS
)


def _dash_note_place(**where):
    """Set the place (``panel=``, ``plot=``) the notes raised next belong to;
    ``None`` clears it (D80 batch 7, :data:`_DASH_NOTE_PLACE`).  D80 batch
    8: ``folds=`` is the plot's :func:`_dash_note_folds`.  D80 batch 14:
    ``y=`` is the layer's y within its plot (dash.ado's ``seg_y``, 1 for
    the first), which a stylelist option's note is keyed by
    (:func:`_dash_warn_once` ``each_y``)."""
    for k, v in where.items():
        setattr(_DASH_NOTE_PLACE, k, v)


def _dash_note_folds(options):
    """``{target: source}`` for the plot colour options dash.ado wrote from
    another's value (D80 batch 8): ``_dash_fold_typed`` draws acolor() as
    color() and lcolor(), alcolor() as lcolor() (WP-32), and bcolor() is
    acolor() by then, so a folded option holds its source's text.  twoway
    prints the note for the option typed, as many times as that option's
    (note_class_truth.json types bcolor(bogus)|bar: 2), so a reader's note
    for a folded option is its source's (:func:`_dash_style_note`) and
    _value_notes leaves the folded option to it."""
    v = {k: str((options or {}).get(k, "") or "").strip()
         for k in ("color", "lcolor", "acolor", "alcolor")}
    out = {}
    for dst, srcs in (("color", ("acolor",)), ("lcolor", ("alcolor",
                                                         "acolor"))):
        for src in srcs:
            if v[src] and v[src] == v[dst]:
                out[dst] = src
                break
    return out


def _dash_reset_notes():
    """Forget the notes of the previous render.

    Called at the top of ``DashRenderer.render()`` and of the served app's
    ``make_document``.  ``clear()``, not a rebinding, so the copy of this
    function in the generated app works on that module's own set.  The
    place is cleared too (D80 batch 7).
    """
    _DASH_NOTED.clear()
    _DASH_NOTE_PLACE.panel = None
    _DASH_NOTE_PLACE.plot = None
    _DASH_NOTE_PLACE.folds = None
    _DASH_NOTE_PLACE.y = None
    # D80 batch 18: no hold and no note key outlive a render
    # (_dash_note_hold).
    _DASH_NOTE_PLACE.held = None
    _DASH_NOTE_PLACE.order = None


def _dash_warn_once(key, message, stacklevel=4, each_y=False):
    """``warnings.warn(message)`` unless *key* was already raised this render.

    D80 batch 7: a note in twoway's own words (``named style <x> not found
    in class <c>, default attributes used`` and ``<c> not found in scheme,
    ...``) is raised once a by() panel and once a twoway plot, as twoway
    prints it (note_repeat_truth.json repeat: by(foreign) prints each note
    twice its count, by(rep78) five times, two plots twice, two y of one
    plot once).  Its key is held with the place :func:`_dash_note_place`
    set; raised outside a plot, it is not raised again where a plot of the
    same panel raised it, nor a plot's where the panel raised it outside
    one, and likewise a panel's where the graph raised it outside its
    panels (plotregion(margin(bogus)) under by()).  Each copy of one sentence after the first is written ``dash
    twoway#<n>: ``, so the note channel, which prints equal texts once,
    prints every copy.  Any other note is raised once a render.

    D80 batch 14: with *each_y* (a stylelist option's note,
    :data:`_DASH_STYLELIST_NOTE_OPTS`) the place is the plot's y as well
    (``y=`` of :func:`_dash_note_place`), so a plot's later y prints its
    element's note again, as twoway prints it once each y
    (note_count_truth.json stylelist); without it a plot's y share one.

    D80 batch 18: while :func:`_dash_note_hold` holds the notes, a note is
    kept under its key in twoway's order instead -- the key
    ``_DASH_NOTE_PLACE.order`` names, else a plot's own (section 1, the
    plot, its y), else the end -- for :func:`_dash_note_release`."""
    import re
    _st = getattr(_DASH_NOTE_PLACE, "held", None)
    _hold = _st[-1] if isinstance(_st, list) and _st else None
    _ord = getattr(_DASH_NOTE_PLACE, "order", None)
    if _hold is not None and _ord is None:
        _p = getattr(_DASH_NOTE_PLACE, "plot", None)
        _yy = getattr(_DASH_NOTE_PLACE, "y", None)
        _ord = ((1.0, float(_p), float(_yy if isinstance(_yy, int) else 1),
                 1.0, 1.0) if isinstance(_p, int) else
                (9.0, 0.0, 0.0, 0.0, 0.0))
    # D80 batch 14: so is legend(order())'s line, which twoway prints once
    # a by() panel (note_title_truth.json order).
    m = re.match(r"dash(?: twoway#[0-9]+)?: ((?:named style .* not found "
                 r"in class \S+|[a-z]+ not found in scheme), default "
                 r"attributes used|.+ not an integer, option order\(\) "
                 r"ignored)$", str(message))
    if m is None:
        if key in _DASH_NOTED:
            return
        _DASH_NOTED.add(key)
        if _hold is not None:
            _hold.append((tuple(_ord), message))
            return
        warnings.warn(message, UserWarning, stacklevel=stacklevel)
        return
    panel = getattr(_DASH_NOTE_PLACE, "panel", None)
    plot = getattr(_DASH_NOTE_PLACE, "plot", None)
    _y = getattr(_DASH_NOTE_PLACE, "y", None)
    if each_y and plot is not None and isinstance(_y, int) and _y > 1:
        plot = (plot, _y)
    if ("@", key, panel, plot) in _DASH_NOTED \
            or ("@", key, panel, None) in _DASH_NOTED \
            or (plot is None and ("@", key, panel, "*") in _DASH_NOTED):
        return
    # A key the graph raised outside its panels is not raised again in a
    # panel, nor one a panel raised outside them (as before batch 7).
    if panel is not None and (("@", key, None, None) in _DASH_NOTED
                              or ("@", key, None, "*") in _DASH_NOTED):
        return
    if panel is None and plot is None and ("@", key, "*", "*") in _DASH_NOTED:
        return
    _DASH_NOTED.add(("@", key, panel, plot))
    if plot is not None:
        _DASH_NOTED.add(("@", key, panel, "*"))
    if panel is not None:
        _DASH_NOTED.add(("@", key, "*", "*"))
    text = m.group(1)
    n = 1
    while ("#", text, n) in _DASH_NOTED:
        n += 1
    _DASH_NOTED.add(("#", text, n))
    if _hold is not None:
        _hold.append((tuple(_ord), ("dash: " if n == 1 else
                                    "dash twoway#%d: " % n) + text))
        return
    warnings.warn(("dash: " if n == 1 else "dash twoway#%d: " % n) + text,
                  UserWarning, stacklevel=stacklevel)


# WP-47 (basic:PT-6, basic:PT-5): the smallest size a marker that paints
# is drawn at, msize(0) included.  twoway draws a marker smaller than its
# smallest ring at that ring, its outline stroked round it
# (stroke_align_truth.json M05, M06: msize(0) and 0.001 draw one picture,
# a ring of 0.34 units against the default marker's 16.87 under stcolor,
# about 0.15 px).  Chrome paints no pixel for a stroked circle 0.05 px
# across or less (see _DASH_ZERO_WEIGHT_PX), so the floor is 0.2 px.
_DASH_MIN_MARKER_PX = 0.2
_DASH_STROKE_ALIGNS = ("inside", "center", "outside")


def _dash_stroke_align(options, key, scheme=None, role="p") -> str:
    """The stroke alignment a layer's *key* (``lalign``, ``mlalign`` or
    ``dlalign``) asks for: its word when it is inside, center or outside;
    else (absent, or a word twoway notes and ignores) the align of the
    linestyle its style option (``lstyle``, ``mlstyle``, ``dlstyle``)
    names, when it sets one (``SchemeParser.style_align``, S3 batch 2);
    else the scheme's ``alignstroke`` entry for *role*
    (``SchemeParser.alignstroke``), and inside when the scheme has none,
    as s2color's every entry reads (stroke_align_truth.json
    ``schemes``)."""
    raw = str((options or {}).get(key, "") or "").strip()
    if raw in _DASH_STROKE_ALIGNS:
        return raw
    # S3 batch 2 (D-47-03.b): below the word, the style option's linestyle
    # when it sets an align (stroke_align_truth.json S01-S14:
    # lstyle(foreground_center) centres a bar's outline, mlstyle() a
    # marker's, dlstyle() a dot's; lalign() wins in either order).
    sopt = {"lalign": "lstyle", "mlalign": "mlstyle",
            "dlalign": "dlstyle"}.get(key)
    sty = str((options or {}).get(sopt, "") or "").strip() if sopt else ""
    if sty and scheme is not None and hasattr(scheme, "style_align"):
        v = scheme.style_align(sty)
        if v in _DASH_STROKE_ALIGNS:
            return v
    if scheme is not None and hasattr(scheme, "alignstroke"):
        v = scheme.alignstroke(role)
        if v in _DASH_STROKE_ALIGNS:
            return v
    return "inside"


# WP-47 PIC-2: twoway's marker shapes Bokeh does not ship, as canvas path
# statements on the marker's centre (y down) for a marker of half size r,
# and whether the shape is filled (symbol_pattern_truth.json sym.*): D a
# square on its point, as wide as it is tall; V an open chevron whose wide
# side is 2/3 of its height above the centre and its point 1/3 below; arrow
# an open head on a shaft; arrowf a filled head on a shaft.  + is Bokeh's
# own cross (two lines).
_DASH_MARKER_PATHS = {
    "@dash_diamond": ("ctx.moveTo(0, -r); ctx.lineTo(r, 0); "
                      "ctx.lineTo(0, r); ctx.lineTo(-r, 0); ctx.closePath();",
                      True),
    "@dash_chevron": ("const w = 2 * r / Math.sqrt(3); "
                      "ctx.moveTo(-w, -4 * r / 3); ctx.lineTo(0, 2 * r / 3); "
                      "ctx.lineTo(w, -4 * r / 3);", False),
    "@dash_arrow": ("ctx.moveTo(-2 * r / 3, 0); ctx.lineTo(0, -r); "
                    "ctx.lineTo(2 * r / 3, 0); ctx.moveTo(0, -r); "
                    "ctx.lineTo(0, r);", False),
    "@dash_arrowf": ("ctx.moveTo(-r / 2, 0); ctx.lineTo(0, -r); "
                     "ctx.lineTo(r / 2, 0); ctx.closePath(); "
                     "ctx.moveTo(0, 0); ctx.lineTo(0, r);", True),
}
#: Each shape as the body of a Scatter ``defs`` function (D-47-06.a):
#: BokehJS compiles a function-form CustomJS with ``new Function`` (the
#: pages' ``'unsafe-eval'``) and calls it with ``cb_data = {ctx, i, r,
#: visuals}``; the body paints and returns nothing.  Never the ES-module
#: form, which BokehJS loads from a ``blob:`` URL the CSP refuses.
_DASH_MARKER_DEFS = {
    _k: ("const {ctx, i, r, visuals} = cb_data;\n" + _p + "\n"
         + ("visuals.fill.apply(ctx, i);\nvisuals.hatch.apply(ctx, i);\n"
            if _f else "")
         + "visuals.line.apply(ctx, i);\n")
    for _k, (_p, _f) in _DASH_MARKER_PATHS.items()}


def _dash_marker_defs(marker) -> dict:
    """The ``Scatter.defs`` a glyph drawn with *marker* needs (WP-47
    PIC-2): ``{marker: CustomJS(<its body>, module=False)}`` for one of
    :data:`_DASH_MARKER_DEFS`'s names, every one of them for a marker read
    from a column (a field), else ``{}``.  A fresh ``CustomJS`` per call:
    a model belongs to one document."""
    from bokeh.models import CustomJS
    if isinstance(marker, str):
        names = [marker] if marker in _DASH_MARKER_DEFS else []
    elif marker is not None and (
            isinstance(marker, dict) and "field" in marker
            or getattr(marker, "field", None) is not None):
        names = list(_DASH_MARKER_DEFS)
    else:
        names = []
    return {n: CustomJS(code=_DASH_MARKER_DEFS[n], module=False)
            for n in names}


def _dash_zvarlabel(options):
    """contour's key title from ``zvarlabel()``, or None for z's own label
    (WP-47 basic:PT-11).  twoway's plot settings read the value with
    ``local zvarlabel `zvarlabel'`` (twoway_yxview_parse.class, "sic") and
    title the key with it: a quoted value is its text, an unquoted one its
    first word (noted_drawn_truth.json ZV01 ``zvarlabel(Z)``, ZV04
    ``zvarlabel(A b)`` titled "A").  Read by value."""
    raw = str((options or {}).get("zvarlabel", "") or "").strip()
    if not raw:
        return None
    if len(raw) >= 4 and raw.startswith('`"') and raw.endswith('"\''):
        return raw[2:-2]
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        return raw[1:-1]
    return raw.split()[0]


#: WP-47 PIC-9 (D-47-06.c, as measured): an empty histogram bin draws
#: nothing (marker_fidelity_truth.json B01: 21 bars of bin(30), 42
#: elements, none of zero height).  ``(func, v_func)`` of the
#: CustomJSTransform on a bin's count edge (``top``, ``right`` once turned):
#: a count at the base becomes NaN, and BokehJS draws no quad -- neither
#: the fill nor its stroke -- whose edge is not finite.  The outline
#: renderer reads the fill's edge through the same transform
#: (_DASH_STROKE_EXPR_JS's ``tf``), and the saved and served recounts
#: rewrite the column it reads.  A per-bin stroke alpha would not do: a
#: legend item draws with its renderers' visuals at row 0, so the key lost
#: its outline whenever bin 0 was empty.
_DASH_EMPTY_BIN_JS = (
    "return x === base ? NaN : x;",
    "return Array.from(xs, (t) => t === base ? NaN : t);")


def _dash_style_note(option, value, what, using="the scheme's default",
                     prefix="dash", cls=None, times=1, first_key=None):
    """Report a style name dash does not recognise, before the default is used.

    twoway never rejects a bad style name: ``mcolor(notacolour)`` draws with
    ``(note: named style notacolour not found in class color, default
    attributes used)``.  dash does the same, from one place, once per
    render: an unknown colour drawn black (``what`` colour, ``using``
    black) in twoway's words after ``dash: ``, every other value in
    dash's.  Before this helper existed the same mistake was
    silently dropped in the option appliers, worded three different ways
    in three others, and an abort of the whole render in ``map_scatteri``.

    Copied into the served app by name beside ``_stat_option_float``, so
    ``GlyphMapper`` and ``OptionTranslator`` -- which the app copies by
    source -- find it there too.

    Args:
        option: The option as the user wrote it (``mcolor``, ``msize``).  A
                sub-option is written as ``plotregion(lcolor)`` and shown
                nested, ``plotregion(lcolor(x))``, as the user typed it.
        value:  Its value, echoed through ``_dash_display`` (printable
                characters only, 80 at most): colour and symbol names are
                not gated by dash.ado, so this may be anything.
        what:   colour / marker symbol / size / line width / line pattern /
                angle / clock position / fill intensity.
        using:  What is drawn instead.
        prefix: ``dash``, or ``dash kpi`` for a KPI's colour.
        cls:    twoway's class for the value (``gsize``, ``clockdir``,
                ``numstyle``, ``graphsize``, ``bygraphstyle`` ...), one of
                dash's fixed names, never user text.  Given, the note is
                twoway's own sentence, ``named style <value> not found in
                class <cls>, default attributes used``, with no ``dash:``
                (WP-49 LT-25, noted_option_truth.json lt25).
        times:  how many times twoway prints that sentence (title
                position(13)'s clockdir note twice); the once-per-render
                key holds the copy's index, so each copy prints.  An
                unknown colour's copies after the first too (acolor(bogus)
                twice, D80 batch 1; mcolor(bogus) twice, color(bogus) five
                times, plotregion(color(bogus)) twice, D80 batch 8).
        first_key: the first copy's once-per-render key in place of its
                own, where another reader notes the same sentence under
                that key (a named line style's, SchemeParser._style_note),
                so the value is noted once (D80 batch 1).
    """
    # D80 batch 14: a stylelist option's note is its y's own
    # (_DASH_STYLELIST_NOTE_OPTS, _dash_warn_once each_y).
    each = option in _DASH_STYLELIST_NOTE_OPTS
    if cls is not None:
        shown = _dash_display(value)
        for k in range(max(1, int(times))):
            _dash_warn_once(
                first_key if k == 0 and first_key is not None
                else ("named-style", cls, option, str(value), k),
                ("dash: " if k == 0 else "dash twoway#%d: " % (k + 1))
                + f"named style {shown} not found in class {cls}, default "
                "attributes used", each_y=each,
            )
        return
    if what == "colour" and using == "black" and prefix == "dash":
        # An unknown colour, drawn black: noted in twoway's words after
        # dash's "dash: " (the note channel's mark, as the other named
        # style notes have it), naming the colour whole with the *# and %#
        # left off, as twoway names it (measured 18oct2026: mcolor(bogus%50)
        # is "named style bogus", mcolor("300 0 0") "named style 300 0 0",
        # title("T", color(red blue)) "named style red blue"; dash.ado hands
        # each y its own stylelist element, so mcolor(300 0 0) arrives as
        # "300"), once per option, name and render.  D80 batch 8: once per
        # option, not per name -- twoway prints each option's copies
        # (note_class_truth.json combos scatter|mcolor+lcolor: 4, two
        # each; graph plotregion(color()) graphregion(color()): 4); the
        # readers of one option pass its one name, so an option read twice
        # is noted once.
        text = str(value)
        cut = [k for k in (text.find("*"), text.find("%")) if k >= 0]
        words = (text[:min(cut)] if cut else text).split()
        named = _dash_display(" ".join(words) if words else text.strip())
        # A plot option dash.ado wrote from another's value is noted as
        # that one (_dash_note_folds).
        if getattr(_DASH_NOTE_PLACE, "plot", None) is not None:
            option = (getattr(_DASH_NOTE_PLACE, "folds", None)
                      or {}).get(option, option)
        each = option in _DASH_STYLELIST_NOTE_OPTS
        # WP-49 LT-25: printed as twoway's sentence alone, no "dash:"
        # before it (_dash_emit_note).
        _dash_warn_once(
            ("colour-unknown", named, option),
            f"dash: named style {named} not found in class color, "
            "default attributes used", each_y=each,
        )
        for k in range(1, max(1, int(times))):
            _dash_warn_once(
                ("colour-unknown", named, option, k),
                "dash twoway#%d: named style %s not found in class color, "
                "default attributes used" % (k + 1, named), each_y=each)
        return
    shown = _dash_display(value)
    # The value goes inside the innermost option, however deep:
    # legend(region(lcolor)) and bogus read legend(region(lcolor)(bogus))
    # (WP-31 D16 follow-up).
    base = option.rstrip(")")
    head = f"{base}({shown})" + ")" * (len(option) - len(base))
    _dash_warn_once(
        (prefix, option, str(value), what),
        f"{prefix}: {head} is not a recognised {what}; using {using}.",
    )


def _dash_ref_in(graph_opts, scheme_x=None, scheme_y=None):
    """The figure's size reference in inches when xsize() or ysize() is
    given, else None (WP-31 E11, DECISIONS D29): twoway's relative sizes
    are relative to the smaller side of the graph as drawn
    (sizing_truth.json ref_*: title(size(5)) is 5 percent of
    min(xsize, ysize) on 5.5 x 4, 8 x 4, 4 x 8 and 8 x 8 graphs), so an
    absolute size converts at min(xsize, ysize), the scheme's side
    standing in for one not given or not a positive number."""
    go = graph_opts or {}
    sides = []
    for raw, dflt in ((go.get("xsize"), scheme_x), (go.get("ysize"), scheme_y)):
        v = None
        try:
            v = float(str(raw).strip()[:64]) if raw not in (None, "") else None
        except (TypeError, ValueError):
            v = None
        sides.append(v if v is not None and math.isfinite(v) and v > 0
                     else None)
    if sides[0] is None and sides[1] is None:
        return None
    w = sides[0] if sides[0] is not None else scheme_x
    h = sides[1] if sides[1] is not None else scheme_y
    try:
        w, h = float(w), float(h)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(w) and math.isfinite(h) and w > 0 and h > 0):
        return None
    return min(w, h)


def _dash_figure_aspect(graph_opts, scheme_x=None, scheme_y=None):
    """Bokeh's width/height ratio from xsize()/ysize(), else aspectratio().

    Stata's ``aspectratio()`` is height/width and Bokeh's ``aspect_ratio`` is
    width/height, so the value is inverted; the served figure used to pass
    it straight through.  Either of xsize()/ysize() alone keeps the
    scheme's value for the other, exactly as Stata does: xsize(9) under
    stcolor gives 4.5 x 9.  All three are read through ``_stat_option_float``
    so a word or a negative number is named once, in one wording, in both
    modes -- the saved renderer used to name a bad aspectratio() twice and
    the served app not at all.

    WP-45 VF-4 (DECISIONS A-1): aspectratio() alone no longer sets the
    figure's ratio -- twoway keeps the graph's shape and draws the plot
    region at ratio # inside it (``_dash_frame_slack``); a bad value is
    still named here.

    Returns:
        The ratio, or None when neither option is usable; the caller may
        then fall back on the scheme's own proportions.
    """
    xs = _stat_option_float(graph_opts, "xsize", None, "graph", lo=0.0)
    ys = _stat_option_float(graph_opts, "ysize", None, "graph", lo=0.0)
    for name, val in (("xsize", xs), ("ysize", ys)):
        if val is not None and val <= 0:
            # Stata returns r(198) for xsize(0) and xsize(-3).
            warnings.warn(
                f"dash: {name}({_dash_display(graph_opts.get(name))}) must "
                f"be a positive number of inches; ignoring it.", UserWarning,
            )
            if name == "xsize":
                xs = None
            else:
                ys = None
    if xs is not None or ys is not None:
        w = xs if xs is not None else scheme_x
        h = ys if ys is not None else scheme_y
        if w and h:
            return float(w) / float(h)

    raw_ar = str(graph_opts.get("aspectratio", "") or "").strip()
    if raw_ar:
        ar = _stat_option_float(graph_opts, "aspectratio", None, "graph",
                                lo=0.0)
        if ar is not None and ar <= 0:
            warnings.warn(
                f"dash: aspectratio({_dash_display(raw_ar)}) must be a "
                f"positive number; ignoring it.", UserWarning,
            )
    # WP-45 VF-4 (DECISIONS A-1): aspectratio() alone shapes the plot
    # region inside a figure of the scheme's shape (_dash_frame_slack),
    # not the figure; it is read here only to name a bad value.
    return None


def _dash_stack_px(fig, factor, keep=None):
    """The whole-px sizes across each side of *fig*'s frame under scale()'s
    *factor* (S3 batch 11), as ``{(id(model), prop): value}`` for
    :func:`_dash_apply_scale` to write.  Bokeh draws a tick length, a
    standoff, a padding and a margin in whole px, so each rounded alone
    drew a side up to 2 px off its scaled total (command B's bottom at
    scale(0.75) and scale(1.5): 4 + 4 px of tick and label standoff for
    3.75 + 3.75, a legend margin and padding of 4 for 3.75, each twice),
    where twoway's side is linear in the factor (scale_frame_truth.json).
    Here each side's sizes, from the frame outward as BokehJS stacks its
    panels -- an axis's tick (the longer of its major and minor ticks),
    label standoff and title standoff; a legend's margin (drawn twice) and
    its padding across the side; a title's padding across it and its
    standoff; the figure's own title last -- are each their scaled value
    rounded down or up, whichever brings the drawn total so far nearer the
    scaled total so far, so a side is its scaled total to half a px (a px
    when its last size is drawn twice); a padding equal on the side's two
    edges stays equal.  A side's first size is rounded as before.  A size that draws nothing across the
    side (a hidden panel's, an axis title's standoff with no title) is left
    out, and so are the models whose ids *keep* holds."""
    from bokeh.models import Axis, Legend, Title
    T = OptionTranslator
    out = {}

    def shown(m, prop):
        fs = getattr(m, prop, None)
        return (T.css_to_pt(fs.get("value") if isinstance(fs, dict) else fs)
                or 0) > 0

    def num(v):
        return (isinstance(v, (int, float)) and not isinstance(v, bool)
                and math.isfinite(float(v)))

    for side in ("above", "below", "left", "right"):
        across = "tb" if side in ("above", "below") else "lr"
        models = list(getattr(fig, side, None) or ())
        own = getattr(fig, "title", None)
        if isinstance(own, Title) and own not in models and getattr(
                fig, "title_location", None) == side:
            models.append(own)
        state = {"exact": 0.0, "drawn": 0}

        def take(x, mult=1, neg=False, least=0):
            """The whole px for a size of *x* px drawn *mult* times, its
            part of the drawn total at least *least* px."""
            want = (state["exact"] + mult * x - state["drawn"]) / mult
            v = min(math.ceil(x), max(math.floor(x), int(round(want))))
            if not neg:
                v = max(0, v)
            state["exact"] += mult * x
            state["drawn"] += max(mult * v, least)
            return v

        for m in models:
            if (keep and id(m) in keep) or not getattr(m, "visible", True):
                continue
            if isinstance(m, Axis):
                if getattr(m, "fixed_location", None) is not None:
                    continue
                mj, mn = m.major_tick_out, m.minor_tick_out
                if num(mj) and num(mn):
                    # BokehJS's tick extent is the longer tick's; the
                    # other is rounded alone.
                    big, small = (("major_tick_out", "minor_tick_out")
                                  if mj >= mn else
                                  ("minor_tick_out", "major_tick_out"))
                    plain = max(0, int(round(getattr(m, small) * factor)))
                    out[(id(m), big)] = take(getattr(m, big) * factor,
                                             least=plain)
                if shown(m, "major_label_text_font_size") and num(
                        m.major_label_standoff):
                    out[(id(m), "major_label_standoff")] = take(
                        m.major_label_standoff * factor)
                if str(m.axis_label or "") != "" and shown(
                        m, "axis_label_text_font_size") and num(
                        m.axis_label_standoff):
                    out[(id(m), "axis_label_standoff")] = take(
                        m.axis_label_standoff * factor)
            elif isinstance(m, Legend):
                if not [it for it in m.items if list(it.renderers or ())]:
                    continue
                if num(m.margin):
                    out[(id(m), "margin")] = take(m.margin * factor, 2)
                pad = m.padding
                if num(pad):
                    out[(id(m), "padding")] = take(pad * factor, 2)
                elif isinstance(pad, (tuple, list)) and len(pad) == 4 \
                        and all(num(x) for x in pad):
                    # (left, right, top, bottom), Bokeh 3.8 and 3.9.
                    i, j = (2, 3) if across == "tb" else (0, 1)
                    new = [max(0, int(round(x * factor))) for x in pad]
                    if pad[i] == pad[j]:
                        # Equal sides stay equal: the keys stay centred.
                        new[i] = new[j] = take(pad[i] * factor, 2)
                    else:
                        new[i], new[j] = (take(pad[i] * factor),
                                          take(pad[j] * factor))
                    out[(id(m), "padding")] = tuple(new)
            elif isinstance(m, Title):
                if str(m.text or "") == "":
                    continue
                pad = m.padding
                if num(pad):
                    out[(id(m), "padding")] = take(pad * factor, 2)
                elif isinstance(pad, dict) and pad and set(pad) <= {
                        "left", "right", "top", "bottom"} and all(
                        num(x) for x in pad.values()):
                    new = {k: max(0, int(round(x * factor)))
                           for k, x in pad.items()}
                    t, b = pad.get("top", 0), pad.get("bottom", 0)
                    if t == b and ("top" in pad or "bottom" in pad):
                        # Equal sides stay equal: the text stays centred
                        # in its box.
                        v = take(t * factor, 2)
                        new.update(top=v, bottom=v)
                    elif t != b:
                        for k in ("top", "bottom"):
                            if k in pad:
                                new[k] = take(pad[k] * factor)
                    out[(id(m), "padding")] = new
                if num(m.standoff):
                    out[(id(m), "standoff")] = take(
                        m.standoff * factor, neg=m.standoff < 0)
    return out


#: One layout per page root per tick (WP-50 WE.7).  A plot's
#: ``invalidate_layout`` climbs to the root and lays out the whole page, so
#: a page of n graphs whose callbacks each asked for their own was laid out
#: about 1.7 n times, each layout O(n): a page of 124 graphs did not load.
#: ``dash_relayout(view)`` queues the view's root and lays every queued
#: root out once, in a ``setTimeout`` (a layout asked for inside the
#: browser's resize observer is what makes it report a loop).  The queue
#: is the page's, shared by every callback through ``globalThis``.
#: ``dash_batch(fn)`` runs *fn* with BokehJS's own layouts sent to the
#: queue: a change of a layout property (a by() panel's aspect_ratio, a
#: plot's min_border) lays the page out at once in BokehJS, so a callback
#: setting one per panel laid the page out once per set; and a plot whose
#: axis or title panel changed size lays out the whole page before it
#: paints, once per plot.  The change events still fire (a served page
#: still syncs); only the layout waits for the queue, the plot painting
#: once on its old geometry and again after it.  Where BokehJS's
#: LayoutDOMView or PlotView cannot be reached, layouts stay immediate.
_DASH_RELAYOUT_JS = """
const dash_relayout = globalThis.dashRelayoutQueue
  || (globalThis.dashRelayoutQueue = (() => {
    const roots = new Set();
    let timer = null;
    const flush = () => {
      timer = null;
      const now = Array.from(roots);
      roots.clear();
      for (const x of now) {
        try { x.invalidate_layout(); } catch (e) { /* next layout */ }
      }
    };
    const arm = () => { if (timer == null) { timer = setTimeout(flush, 0); } };
    const q = (v) => {
      if (v == null || typeof v.invalidate_layout !== "function") { return; }
      let r = v;
      while (r.parent != null && typeof r.parent.invalidate_layout === "function") {
        r = r.parent;
      }
      roots.add(r);
      arm();
    };
    return q;
  })());
const dash_batch = globalThis.dashBatchLayouts
  || (globalThis.dashBatchLayouts = (() => {
    let depth = 0, painting = 0;
    try {
      const L = Bokeh.require("models/layouts/layout_dom").LayoutDOMView;
      const P = Bokeh.require("models/plots/plot").PlotView;
      if (!L.prototype.dashBatched) {
        const own = L.prototype.invalidate_layout;
        L.prototype.invalidate_layout = function () {
          if (depth > 0) { dash_relayout(this); return; }
          return own.call(this);
        };
        const own_c = L.prototype.compute_layout;
        L.prototype.compute_layout = function () {
          if (painting > 0 && this.parent instanceof L) {
            dash_relayout(this);
            return;
          }
          return own_c.call(this);
        };
        const own_i = P.prototype._invalidate_layout_if_needed;
        if (typeof own_i === "function") {
          P.prototype._invalidate_layout_if_needed = function () {
            painting++;
            try { return own_i.call(this); } finally { painting--; }
          };
        }
        // BokehJS reads each colour, alpha and width it draws from the
        // element's computed style first (--bk-line-color and the like),
        // making the browser work the page's styles out again whenever
        // it has changed.  A dash page defines no --bk- property, and
        // BokehJS's stylesheets none (test_page_load_layouts.py), so the
        // answer is always "": the model's own value is drawn.
        const V = Bokeh.require("core/visuals/visual").VisualProperties;
        if (V != null && typeof V.prototype._get_css_value === "function") {
          V.prototype._get_css_value = function () { return ""; };
        }
        // BokehJS clears a canvas layer after prepare() has shifted it
        // half a pixel for crisp lines, so the clear missed the layer's
        // top row and left column of device pixels (all of them at a
        // pixel ratio of 2).  A paint between the width scale's sizes
        // and their layout draws a title above its panel, and the row
        // it left stayed on the page.  The whole layer is cleared,
        // unshifted.
        try {
          const C = Bokeh.require("core/util/canvas").CanvasLayer;
          if (C != null && typeof C.prototype.clear === "function") {
            const own_clear = C.prototype.clear;
            C.prototype.clear = function () {
              const ctx = this.ctx, t = this.target;
              if (typeof CanvasRenderingContext2D === "undefined"
                  || !(ctx instanceof CanvasRenderingContext2D)
                  || t == null || typeof ctx.resetTransform !== "function") {
                return own_clear.call(this);
              }
              const m = ctx.getTransform();
              ctx.resetTransform();
              try { ctx.clearRect(0, 0, t.width, t.height); }
              finally { ctx.setTransform(m); }
            };
          }
        } catch (e) { /* Bokeh's own clear */ }
        L.prototype.dashBatched = true;
      }
    } catch (e) { /* layouts stay immediate */ }
    return (fn) => {
      depth++;
      try { return fn(); } finally { depth--; }
    };
  })());
"""


def _dash_batched_js(code):
    """*code*, a CustomJS body that answers a graph's laid-out size, run
    inside ``dash_batch`` with :data:`_DASH_RELAYOUT_JS` before it: every
    model it sets is laid out once, with the page's other requests, in
    the queue's next tick (WP-50 WE.7).  The body's own ``return``
    leaves its arrow function as it left the callback.  The width scale
    batches itself only for a graph without by(): a by() graph's fonts
    and spacing are laid out as it sets them, as its fit and spans read
    them (batched, a by() title box settled 1.85 px off its place,
    test_legend_span_browser.py)."""
    return (_DASH_RELAYOUT_JS + "return dash_batch(() => {" + code
            + "});\n")


def _dash_frame_aspect(graph_opts):
    """twoway's aspectratio(#), the plot region's height/width, or None
    (WP-31 D5).  ``_dash_figure_aspect`` keeps the figure's own ratio;
    this is the frame's, drawn by ``_dash_frame_sizes`` when xsize() or
    ysize() fixes the figure's size."""
    raw = str((graph_opts or {}).get("aspectratio", "") or "").strip()[:64]
    if not raw:
        return None
    try:
        v = float(raw)
    except ValueError:
        return None
    return v if math.isfinite(v) and v > 0 else None


def _dash_frame_ratio(fig, ar):
    """The frame's height/width under aspectratio(*ar*): twoway's ratio
    is of the plot region inside its margins, which dash draws as shares
    of the frame (``fig._dash_margin``, :func:`_dash_plot_margin`), so
    the frame's own is ar (1 - x margins) / (1 - y margins).  *ar* for a
    figure with no margins recorded."""
    m = getattr(fig, "_dash_margin", None)
    try:
        fx = float(m["x"][0]) + float(m["x"][1])
        fy = float(m["y"][0]) + float(m["y"][1])
    except (TypeError, KeyError, IndexError, ValueError):
        return ar
    if not (0 <= fx < 1 and 0 <= fy < 1):
        return ar
    return ar * (1.0 - fx) / (1.0 - fy)


def _dash_frame_borders(fig):
    """The px each side of *fig*'s frame is estimated to need, as
    ``{"left", "right", "above", "below"}``: an axis 45 px, a title its
    lines at 1.3 x its font's px plus its standoff (other text its font's
    height plus 10 px), the figure's own title counted on its
    ``title_location`` side (D55: BokehJS 3.9 gave title("T") 31 px and a
    subtitle under it 26 more, 3.8 33 and 28, and an uncounted title squeezed the frame
    off its ratio), and the figure's own min_border when larger (WP-31
    D5).  An estimate, used to size the frame so the figure stays near the
    size xsize()/ysize() asked for; it errs high, never low."""
    from bokeh.models import Axis, Title

    def _text_px(m):
        pt = OptionTranslator.css_to_pt(getattr(m, "text_font_size", None))
        if pt is None:
            return 0.0
        if not isinstance(m, Title):
            return pt * 4.0 / 3.0 + 10.0
        text = str(m.text or "")
        if not text.strip():
            return 0.0
        pad = m.standoff if isinstance(m.standoff, (int, float)) else 10
        return (text.count("\n") + 1) * pt * 4.0 / 3.0 * 1.3 + float(pad)

    base = fig.min_border if isinstance(fig.min_border, (int, float)) else 5
    own_title = getattr(fig, "title", None)
    out = {}
    for side in ("left", "right", "above", "below"):
        own = getattr(fig, "min_border_" + {"above": "top",
                                            "below": "bottom"}.get(side, side))
        tot = 0.0
        for m in getattr(fig, side, None) or []:
            if isinstance(m, Axis):
                # (An axis xscale(off) or yscale(off) hides takes no
                # room: grmap's maps, 15dec2026.)
                if getattr(m, "visible", True) is not False:
                    tot += 45.0
            else:
                tot += _text_px(m)
        if isinstance(own_title, Title) \
                and (fig.title_location or "above") == side:
            tot += _text_px(own_title)
        own = own if isinstance(own, (int, float)) else base
        out[side] = max(float(own), tot)
    return out


def _dash_frame_sizes(fig, ar, placement, width, height):
    """Draw twoway's aspectratio(*ar*) on *fig*'s plot region (WP-31 D5,
    DECISIONS A16): the largest frame of height/width *ar* inside a figure
    of *width* x *height* px less the borders ``_dash_frame_borders``
    estimates, set as ``frame_width``/``frame_height`` on a fixed-size
    figure, the slack put where ``placement()`` puts the plot region
    (measured, sizing_truth.json ar_place_*: ``e`` against the right edge,
    ``w`` the left, ``n`` the top, ``s`` the bottom, ``c`` centred) through
    ``min_border_*``.  No page JavaScript.  The figure's width and height
    are the box and its height bounds and aspect ratio are cleared (WP-34
    VF-3): with a fixed policy BokehJS sizes the host from them, and
    Bokeh's default 600 against max_height 560 drew a 0 px frame."""
    if fig is None or not ar or ar <= 0 or not width or not height:
        return
    b = _dash_frame_borders(fig)
    fig._dash_frame_est = b
    iw = max(1.0, float(width) - b["left"] - b["right"])
    ih = max(1.0, float(height) - b["above"] - b["below"])
    fw = min(iw, ih / ar)
    fh = fw * ar
    fw, fh = max(1, int(round(fw))), max(1, int(round(fh)))
    sx, sy = max(0.0, iw - fw), max(0.0, ih - fh)
    p = str(placement or "c")
    xl = sx if "e" in p else (0.0 if "w" in p else sx / 2.0)
    yt = sy if "s" in p else (0.0 if "n" in p else sy / 2.0)
    fig.sizing_mode = "fixed"
    fig.width = int(round(float(width)))
    fig.height = int(round(float(height)))
    fig.min_height = None
    fig.max_height = None
    fig.aspect_ratio = None
    fig.frame_width, fig.frame_height = fw, fh
    fig.min_border_left = int(round(b["left"] + xl))
    fig.min_border_right = int(round(b["right"] + sx - xl))
    fig.min_border_top = int(round(b["above"] + yt))
    fig.min_border_bottom = int(round(b["below"] + sy - yt))


def _dash_apply_frame_aspect(fig, graph_opts, scheme_x=None, scheme_y=None):
    """aspectratio() on the plot region when xsize() or ysize() is given
    (WP-31 D5): the figure is drawn at exactly that size (96 px an inch;
    WP-45 VF-4 removed the page's height bound, DECISIONS A-1) and
    ``_dash_frame_sizes`` shapes its frame.  Without either size nothing
    is done here: ``_dash_apply_figure_size`` shapes the frame inside the
    stretched figure (``_dash_frame_slack``)."""
    ar = _dash_frame_aspect(graph_opts)
    if ar is None or fig is None:
        return
    go = graph_opts or {}
    box = _dash_graph_box_in(go, scheme_x or 5.5, scheme_y or 4.0)
    if box is None:
        return
    width = box[0] * 96.0
    height = box[1] * 96.0
    # WP-45 GW-6: the box less the scheme's graph margin, which its graph
    # region box draws round the figure.
    ml, mr, mb, mt = _dash_box_margin_px(fig, int(round(width)))
    bw, bh = int(round(width)), int(round(height))
    width = float(int(round(width - ml - mr)))
    height = float(int(round(height - mt - mb)))
    fig._dash_box_margin = [ml, bw - ml - width, bh - mt - height, mt]
    fig._dash_frame_box = (int(width), int(height))
    _dash_frame_sizes(fig, _dash_frame_ratio(fig, ar),
                      go.get("aspectplacement", "") or "c", width, height)


def _dash_box_margin_px(fig, width_px):
    """The scheme's graph margin ``[left, right, bottom, top]`` in px of a
    graph at its xsize()/ysize() box *width_px* wide (WP-45 GW-6):
    ``fig._dash_gmargin``'s percentages of the graph's width (its
    min(W, H) share, ``_dash_graph_margin_pct``), recorded as
    ``fig._dash_box_margin``; zeros when the figure has none."""
    pct = getattr(fig, "_dash_gmargin", None) or [0.0, 0.0, 0.0, 0.0]
    try:
        out = [max(0.0, float(v)) / 100.0 * float(width_px) for v in pct]
    except (TypeError, ValueError):
        out = [0.0] * 4
    if len(out) != 4 or not all(math.isfinite(v) for v in out):
        out = [0.0] * 4
    fig._dash_box_margin = out
    return out


def _dash_graph_box_in(graph_opts, scheme_x=None, scheme_y=None):
    """The graph's box ``(w_in, h_in)`` in inches when xsize() or ysize()
    is a positive number, else None (WP-45 VF-4, D-45-04.a): the side not
    given is the scheme's graphsize (*scheme_x*, *scheme_y*), as twoway
    draws xsize(9) under stcolor 9 x 4.5.  Each side is read as
    ``_dash_ref_in`` reads it: a word or a value that is not a positive
    finite number counts as absent, and nothing is printed."""
    go = graph_opts or {}
    sides = []
    for raw in (go.get("xsize"), go.get("ysize")):
        v = None
        try:
            v = float(str(raw).strip()[:64]) if raw not in (None, "") \
                else None
        except (TypeError, ValueError):
            v = None
        sides.append(v if v is not None and math.isfinite(v) and v > 0
                     else None)
    if sides[0] is None and sides[1] is None:
        return None
    w = sides[0] if sides[0] is not None else scheme_x
    h = sides[1] if sides[1] is not None else scheme_y
    try:
        w, h = float(w), float(h)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(w) and math.isfinite(h) and w > 0 and h > 0):
        return None
    return (w, h)


def _dash_graph_follow(fig, part, value):
    """Register *part* (``"sides"``, ``"slack"`` or ``"fxy"``) of *fig*'s
    one size follow, :data:`_DASH_GRAPH_MARGIN_JS`, as *value*; returns
    the follow's item (WP-45 VF-4, D-45-04.d).  One ``CustomJS`` per
    figure on its drawn ``outer_width``/``outer_height``, made on the
    first call; it returns at once for a size it has seen and writes a
    border only when its value changes.  (Section 43-01's per-figure
    dispatcher has not landed; this one guarded callback is what its
    ``graph_margin`` kind will take over.)"""
    from bokeh.models import CustomJS
    item = getattr(fig, "_dash_gm_item", None)
    if item is None:
        item = {"sides": [], "slack": None, "fxy": None, "w": 0, "h": 0}
        fig._dash_gm_item = item
    item[part] = value
    cb = getattr(fig, "_dash_gm_cb", None)
    if cb is None:
        cb = CustomJS(args={"fig": fig, "item": item},
                      code=_DASH_GRAPH_MARGIN_JS)
        fig._dash_gm_cb = cb
        fig.js_on_change("outer_width", cb)
        fig.js_on_change("outer_height", cb)
    else:
        cb.args = {"fig": fig, "item": item}
    return item


def _dash_border_base(fig, est):
    """Each border of *fig* as ``[left, right, top, bottom]`` px: its
    ``min_border_*``, at least the estimate *est*
    (``_dash_frame_borders``)."""
    base = fig.min_border if isinstance(fig.min_border, (int, float)) else 5
    out = []
    for side, key in (("left", "left"), ("right", "right"),
                      ("top", "above"), ("bottom", "below")):
        cur = getattr(fig, "min_border_" + side, None)
        cur = cur if isinstance(cur, (int, float)) else base
        out.append(max(float(cur), float(est[key])))
    return out


def _dash_frame_slack(fig, ar, placement, width, height):
    """aspectratio(*ar*) alone on a stretched figure (WP-45 VF-4,
    D-45-04.a case 2): the plot region of height/width *ar* inside the
    figure's nominal *width* x *height* px less its borders, its slack
    added to ``min_border_*`` where ``placement()`` puts it
    (``_dash_frame_sizes``' arithmetic without fixing the frame), and kept
    at every drawn size by the figure's follow (part ``"slack"``)."""
    if fig is None or not ar or ar <= 0 or not width or not height:
        return
    b = _dash_frame_borders(fig)
    fig._dash_frame_est = b
    base = _dash_border_base(fig, b)
    iw = max(1.0, float(width) - base[0] - base[1])
    ih = max(1.0, float(height) - base[2] - base[3])
    fw = min(iw, ih / ar)
    fh = fw * ar
    sx, sy = max(0.0, iw - fw), max(0.0, ih - fh)
    p = str(placement or "c")
    xl = sx if "e" in p else (0.0 if "w" in p else sx / 2.0)
    yt = sy if "s" in p else (0.0 if "n" in p else sy / 2.0)
    adds = [int(round(v)) for v in (xl, sx - xl, yt, sy - yt)]
    # What the estimate of a side's room adds to its own border counts
    # as added here: the follow then places the frame by what the side
    # draws (an x axis with no title takes 33 px, not the 45 estimated,
    # and twoway gives the plot region the rest; BUGS.md 12dec2026).
    own = fig.min_border if isinstance(fig.min_border, (int, float)) else 5
    first = []
    for side, v, a in zip(("left", "right", "top", "bottom"), base, adds):
        cur = getattr(fig, "min_border_" + side, None)
        cur = cur if isinstance(cur, (int, float)) else own
        new = int(round(v + a))
        setattr(fig, "min_border_" + side, new)
        first.append(new - int(round(cur)))
    _dash_graph_follow(fig, "slack", {"ar": float(ar), "place": p,
                                      "added": first})


def _dash_apply_figure_size(fig, graph_opts, scheme_x=None, scheme_y=None):
    """twoway's shape on a figure that is not a by() panel (WP-45 VF-4,
    D-45-04.a, DECISIONS A-1).  xsize() or ysize() given: the figure is
    the exact box at 96 px an inch (``_dash_graph_box_in``), its frame
    shaped by ``_dash_frame_sizes`` when aspectratio() is given too.
    Neither: the figure keeps its stretched width at the scheme's ratio
    (set in the constructor, no height band) and aspectratio() alone
    shapes the plot region inside it (``_dash_frame_slack`` over the
    nominal box, the scheme's graphsize at 96 px an inch).  Records the
    nominal box as ``fig._dash_nominal_px`` for fxsize()/fysize()."""
    go = graph_opts or {}
    if fig is None or _dash_parse_by(str(go.get("by", "") or ""),
                                     warn=False)[0]:
        return  # a by() panel: the array is sized in _dash_layout_cell
    gx = scheme_x or 5.5
    gy = scheme_y or 4.0
    box = _dash_graph_box_in(go, gx, gy)
    ar = _dash_frame_aspect(go)
    if box is not None:
        w, h = int(round(box[0] * 96.0)), int(round(box[1] * 96.0))
        fig._dash_nominal_px = (w, h)
        if ar is not None:
            _dash_apply_frame_aspect(fig, go, gx, gy)
            return
        # WP-45 GW-6: the scheme's graph margin inside the box (G_xs44:
        # 3.5% of the 4 in side, 13.44 px); the figure is what it leaves.
        ml, mr, mb, mt = _dash_box_margin_px(fig, w)
        fig.sizing_mode = "fixed"
        fig.width = max(1, int(round(w - ml - mr)))
        fig.height = max(1, int(round(h - mt - mb)))
        # The right and bottom margins take the rounding: figure and
        # margin are the box exactly.
        fig._dash_box_margin = [ml, w - ml - fig.width, h - mt - fig.height,
                                mt]
        fig.min_height = None
        fig.max_height = None
        fig.aspect_ratio = None
        return
    w, h = int(round(float(gx) * 96.0)), int(round(float(gy) * 96.0))
    fig._dash_nominal_px = (w, h)
    if ar is not None and not _dash_panel_by_shaped(go):
        _dash_frame_slack(fig, _dash_frame_ratio(fig, ar),
                          go.get("aspectplacement", "") or "c", w, h)


def _dash_overhangs(fig, graph_opts):
    """xoverhangs and yoverhangs (WP-31 D5): twoway narrows the plot region
    so the first and last tick labels fit inside the graph (measured,
    sizing_truth.json overhang_x0/x1: the plot region's left edge moved in
    by 138 and its right by 80 of 3,960 units for a long first label).
    Each side's min_border is raised to half its own end label (x: the
    label of the smallest tick on the left, of the largest on the right,
    their estimated widths; y: the labels' height), never lowered, so the
    borders other options set are kept.  WP-41 GW-5: under by() twoway
    ignores both (by_layout_truth.json Y18 exports Y19's rects), and so
    does dash; a side no longer takes the widest label of all."""
    go = graph_opts or {}
    want_x = bool(str(go.get("xoverhangs", "") or "").strip())
    want_y = bool(str(go.get("yoverhangs", "") or "").strip())
    if fig is None or not (want_x or want_y):
        return
    if _dash_parse_by(str(go.get("by", "") or ""), warn=False)[0]:
        return
    base = fig.min_border if isinstance(fig.min_border, (int, float)) else 5

    def raise_to(side, px):
        cur = getattr(fig, "min_border_" + side)
        cur = cur if isinstance(cur, (int, float)) else base
        setattr(fig, "min_border_" + side, int(max(cur, math.ceil(px))))

    for axis, want, sides in ((fig.xaxis, want_x, ("left", "right")),
                              (fig.yaxis, want_y, ("top", "bottom"))):
        if not want:
            continue
        for ax in axis:
            pt = OptionTranslator.css_to_pt(
                getattr(ax, "major_label_text_font_size", None)) or 8.25
            px = pt * 4.0 / 3.0
            if sides[0] == "left":
                ov = getattr(ax, "major_label_overrides", None) or {}
                keys = []
                for k in ov:
                    try:
                        kv = float(k)
                    except (TypeError, ValueError):
                        continue
                    if math.isfinite(kv):
                        keys.append((kv, k))
                if keys:
                    ends = (len(str(ov[min(keys)[1]])),
                            len(str(ov[max(keys)[1]])))
                else:
                    ends = (6, 6)
                for side, n in zip(sides, ends):
                    raise_to(side, 0.5 * n * 0.6 * px)
            else:
                for side in sides:
                    raise_to(side, 0.5 * px)


def _dash_dashes_on_canvas(fig):
    """Keep a WebGL figure on canvas when it draws a dashed line (WP-36
    DG-14): Bokeh's WebGL line shader breaks dashes and dots up (ink IoU
    0.44-0.80 against canvas at 20,000 vertices, measured on the GPU and
    on SwiftShader), and a backend is a figure's, not a renderer's.  A
    Line, MultiLine or Step glyph with a dash pattern decides: Line and
    Step store it as a list ("solid" is ``[]``), MultiLine as the spec's
    text or value ("solid", "dashed", "4 4"; a field of per-line patterns
    counts as dashed); returns *fig*."""
    if getattr(fig, "output_backend", "canvas") != "webgl":
        return fig
    from bokeh.models import GlyphRenderer, Line, MultiLine, Step

    def dashed(d):
        d = getattr(d, "value", d)
        if isinstance(d, dict):
            if "value" not in d:
                return True
            d = d["value"]
        if d is None:
            return False
        if isinstance(d, str):
            return d.strip() not in ("", "solid")
        if isinstance(d, (list, tuple)):
            return len(d) > 0
        return True

    for r in list(getattr(fig, "renderers", None) or []):
        g = getattr(r, "glyph", None) if isinstance(r, GlyphRenderer) else None
        if isinstance(g, (Line, MultiLine, Step)) and dashed(g.line_dash):
            fig.output_backend = "canvas"
            break
    return fig


def _stata_kde_bandwidth(arr: "np.ndarray", w: "np.ndarray | None" = None,
                         wtype: "str | None" = None) -> float:
    """Stata's default kernel-density bandwidth.

    [R] kdensity: ``w = 0.9 * m * n^(-1/5)`` where
    ``m = min(sd, interquartile range / 1.349)``, with the IQR taken under
    STATA's percentile definition (the page's ``dash_pctl``).

    Verified exact to ten decimal places against Stata: ``kdensity mpg`` on
    ``sysuse auto`` returns r(bwidth) = 1.9746142001, and so does this.

    With a weight (kdensity.ado:184-201: ``summarize x [w], detail``) the sd
    and the percentiles are weighted and ``n`` is r(N): the observation
    count for aweights, the sum of the weights for fweights.  Measured:
    ``[fw=rep78]`` on auto/mpg gives 1.5671661 and ``[aw=price]``
    1.9746142, both reproduced.

    dash previously used scipy's Scott factor on the initial render while the
    filter callback used this rule, so the curve jumped the first time any
    filter was touched even when no rows were removed.  One rule, both
    paths: the page's ``dash_kde_bandwidth`` (ARCH-4 option B), one
    crossing.

    Args:
        arr:   Finite observations.
        w:     Positive weights aligned with *arr*, or None.
        wtype: ``"aw"`` or ``"fw"`` when *w* is given.

    Returns:
        The bandwidth in data units; 0.0 when it is not computable (fewer
        than two observations, a weighted N of at most 1, every value
        equal).
    """
    arr = np.asarray(arr, dtype=float)
    if len(arr) < 2:
        return 0.0
    h = _dash_js("dash_kde_bandwidth", arr,
                 None if w is None else np.asarray(w, dtype=float), wtype)
    return 0.0 if h is None else float(h)


def _kde_curve(
    arr: "np.ndarray", grid: "np.ndarray", h: float, kernel: str,
    w: "np.ndarray | None" = None,
) -> "np.ndarray":
    """Evaluate a kernel density estimate on *grid*: the page's
    ``dash_kde_density`` (ARCH-4 option B), one crossing.

    ``f(x) = sum_i w_i K((x - x_i)/h) / (sum_i w_i * h)`` (kdensity.ado
    _KDE); unit weights when *w* is None; 0 at every point when *h* is not
    above 0.

    Args:
        arr:    Finite observations.
        grid:   Points at which to evaluate the density.
        h:      Bandwidth in data units.
        kernel: A key of :data:`_KERNELS`.
        w:      Positive weights aligned with *arr*, or None.

    Returns:
        Density values, one per grid point.
    """
    return np.asarray(_dash_js(
        "dash_kde_density", np.asarray(arr, dtype=float),
        np.asarray(grid, dtype=float), float(h), kernel,
        None if w is None else np.asarray(w, dtype=float),
        arrays="numpy"), dtype=float)


def _dash_invnormal(p) -> float:
    """Stata's invnormal(p), the standard normal quantile: the page's
    ``dash_invnormal``."""
    return float(_dash_js_memo("dash_invnormal", float(p)))


def _dash_lfit_line(x: "np.ndarray", y: "np.ndarray",
                    w: "np.ndarray | None", wtype: "str | None",
                    xg: "np.ndarray") -> "np.ndarray | None":
    """lfit's line at the grid *xg* from the rows *x*, *y* and weights *w*
    (or None; *wtype* as regress reads it): the page's ``dash_lfit_line``
    (an x with no spread is the weighted mean of y; else least squares on
    [1, x - mean]).  A float array as long as *xg*, or None when no column
    is usable."""
    r = _dash_js("dash_lfit_line", np.asarray(x, dtype=float),
                 np.asarray(y, dtype=float),
                 None if w is None else np.asarray(w, dtype=float), wtype,
                 np.asarray(xg, dtype=float), arrays="numpy")
    return None if r is None else np.asarray(r, dtype=float)


def _qfit_design(x: "np.ndarray", x_fit: "np.ndarray"
                 ) -> "tuple[np.ndarray, np.ndarray]":
    """qfit's design ``[1, z, z^2]`` for the data and the grid, z centred
    and scaled as twoway's (a centred line where z^2 is collinear): the
    page's ``dash_qfit_design``.  ``(X, Xg)``, float arrays."""
    r = _dash_js("dash_qfit_design", np.asarray(x, dtype=float),
                 np.asarray(x_fit, dtype=float), True, arrays="numpy")
    # X comes back as its columns (TR-B5)
    cols = [np.asarray(c, dtype=float) for c in r["X"]["cols"]]
    X = np.column_stack(cols) if len(cols[0]) else np.asarray([], dtype=float)
    return X, np.asarray(r["Xg"], dtype=float)


def _natural_cubic_spline(kx: "np.ndarray", ky: "np.ndarray",
                          xg: "np.ndarray") -> "np.ndarray":
    """The natural cubic spline through knots (*kx*, *ky*) at *xg*
    (mspline's, as twoway draws it): the page's
    ``dash_natural_cubic_spline``.  A float array as long as *xg*."""
    return np.asarray(_dash_js(
        "dash_natural_cubic_spline", np.asarray(kx, dtype=float),
        np.asarray(ky, dtype=float), np.asarray(xg, dtype=float),
        arrays="numpy"), dtype=float)


def _dash_linspace(lo, hi, n) -> "np.ndarray":
    """*n* points from *lo* to *hi* as numpy's linspace places them (i *
    step + lo, the last point exactly *hi*; *lo* alone for one point): the
    page's ``dash_linspace``, the grid kdensity, lpoly and lpolyci draw
    on.  A float array."""
    return np.asarray(_dash_js("dash_linspace", float(lo), float(hi),
                               float(n), arrays="numpy"), dtype=float)


def _dash_colorlist_count(words):
    """The length twoway's zyx2style.class ``reset`` takes of a
    colorlist() or ccolors() of the colour texts *words* (each unquoted,
    as typed): ``list sizeof`` of the list after ``local`` read it.  The
    parse class hands reset every colour quoted, ``"255 0 0" "blue"``, and
    ``local`` strips the first and last quote, so the first colour's words
    count one each and every later colour one: ``w + n - 1`` for a first
    colour of *w* words and *n* colours (measured, colorlist_truth.json
    counts: 4 for ``"255 0 0" blue``, 2 for ``red "0 0 255"``)."""
    words = list(words or [])
    if not words:
        return 0
    return max(len(str(words[0]).split()), 1) + len(words) - 1


def _dash_colorlist_extend(colours, count, rule):
    """The level colours twoway draws from a colour list shorter than the
    levels (zyx2style.class ``reset``; S3 batch 5), one colour for each
    level drawn: *rule* holds the colour rule's colour of each level,
    lowest first.  Levels 1 to n take the n listed *colours*; a level past them
    keeps the rule's colour up to *count* (:func:`_dash_colorlist_count`)
    and takes the last listed colour beyond it (colorlist_truth.json Q*:
    ``"255 0 0" "0 0 255"`` over five levels draws red, blue, the rule's
    third and fourth, then blue; ``red blue`` red then blue four times)."""
    colours = list(colours or [])
    out = []
    for i, r in enumerate(rule):
        if i < len(colours):
            out.append(colours[i])
        elif colours and i >= count:
            out.append(colours[-1])
        else:
            out.append(r)
    return out


def _dash_is_horizontal_opts(options):
    """``horizontal`` given (and not ``vertical``) in a layer's options."""
    opts = options or {}
    return bool(str(opts.get("horizontal", "") or "").strip()) \
        and not str(opts.get("vertical", "") or "").strip()


_LITERAL_MARK = "\x01"


def _unmask_string_literals(expr: str, literals: "list[tuple]") -> str:
    """Put the literals masked by :func:`_mask_string_literals` back, each
    as a Python string literal of the SAME value.

    ``json.dumps`` writes one: a double-quoted string whose every escape --
    ``\\"``, ``\\\\``, ``\\n``, ``\\uXXXX`` -- Python reads exactly as JSON
    does, so a quote or a backslash in the value is data and can never end
    the literal or begin an escape.  Non-ASCII text is written as itself
    (``ensure_ascii=False``): as ``\\uXXXX`` pairs a character past U+FFFF
    would come back as two surrogates and match nothing.  An unterminated
    literal goes back as written.  One pass, so a literal's value can never
    be read as another's placeholder.
    """
    def _put(m):
        value, text = literals[int(m.group(1))]
        return text if value is None else json.dumps(value,
                                                      ensure_ascii=False)
    return re.sub(re.escape(_LITERAL_MARK) + r"(\d+)" +
                  re.escape(_LITERAL_MARK), _put, expr)


def _dash_json_value(v):
    """Convert a single value to a JSON-safe Python scalar.

    A datetime becomes epoch MILLISECONDS, which is exactly how Bokeh
    transports a datetime column to the browser.  Without this,
    ``float(v)`` raises on a Timestamp and the fallback ``str(v)`` wrote
    "2001-01-02 00:00:00" into the snapshot -- so the filter callback
    compared a string against the slider's numeric bounds, dragging the
    slider filtered nothing, and every date KPI collapsed to 0.  One
    function for the saved page's snapshot and the served download's rows
    (``DashRenderer._to_serialisable`` calls it).

    A string is kept as itself (GAPS2 X1), never read as a number: before
    this, ``float(v)`` succeeded on a string that merely LOOKED numeric,
    so a string code such as "01" or "007" turned into a plain number
    (1.0, 7.0) in ``_orig_data``, every graph and derived snapshot, and
    the CSV download (``_dash_csv_payload``) -- a saved page's ``dcount``
    card then counted distinct NUMBERS, merging "01" and "1", and a
    ``mlabel(s)`` layer's ``__dash_mlabel_*`` label column read "007" as
    the number 7 after any filter move.  A date's milliseconds and a
    genuinely numeric value's float are unchanged.
    """
    if v is None:
        return None
    if isinstance(v, str):
        return v
    if isinstance(v, (pd.Timestamp, np.datetime64)) or hasattr(v, "year"):
        try:
            ts = pd.Timestamp(v)
        except (TypeError, ValueError, OverflowError):
            return str(v)
        if pd.isna(ts):
            return None
        # Cast from the stamp's own unit, flooring as `value // 1_000_000'
        # did.  ts.value is NANOseconds, and a date variable is held in
        # milliseconds since it holds Stata's whole range (24sep2026):
        # ts.value raised OverflowError for any date after 2262-04-11, so
        # a 31dec9999 placeholder stopped the served download.
        return float(ts.to_datetime64().astype("datetime64[ms]")
                     .astype(np.int64))
    try:
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return str(v) if v is not None else None


# ===========================================================================
# DashRenderer
# ===========================================================================

# Stata theme names are aliases for schemes.  dash.ado writes
# build_options["theme"] using them; build_options["scheme"] takes a scheme
# name directly.
_THEME_SCHEME_MAP: "dict[str, str]" = {
    "default":    "s2color",
    "clean":      "s1color",
    "mono":       "s1mono",
    # s1rcolor is Stata's own dark scheme -- light markers and light text on
    # a black plot region.  dash.sthlp has advertised theme(dark) since the
    # first release and the map had no such key, so the one theme name a user
    # picks precisely because they want a dark dashboard warned that it was
    # unknown and drew s2color, which is white.
    "dark":       "s1rcolor",
    "economist":  "economist",
    "sj":         "sj",
}
_DASH_STYLE_ROW_TOKEN_RE = re.compile(
    r"[A-Za-z_][A-Za-z0-9_#]{0,40}|[0-9]{0,8}\.?[0-9]{1,8}|"
    # WP-45 ST-7: a quoted list of numbers, its quotes dropped.
    r"[0-9.]{1,12}(?: [0-9.]{1,12}){1,15}|")


def _dash_style_rows_of(build_options: dict) -> dict:
    """``build_options["_style_rows"]`` (WP-31 E10, DECISIONS A24) as
    ``{"<class> <file>": ((attr, kind, value), ...)}``: at most 400 keys of
    at most 200 rows, each key a class of the nine and a style name, each
    row three tokens a style file's ``set`` line could hold and kind
    ``scheme`` or ``literal``.  Anything else is dropped; never raises."""
    try:
        raw = (build_options or {}).get("_style_rows")
    except AttributeError:
        return {}
    if not isinstance(raw, dict):
        return {}
    out: dict = {}
    for k, rows in list(raw.items())[:400]:
        if not (isinstance(k, str) and _DASH_STYLE_ROW_KEY_RE.fullmatch(k)
                and isinstance(rows, list) and len(rows) <= 200):
            continue
        good = []
        for r in rows:
            if not (isinstance(r, (list, tuple)) and len(r) == 3
                    and all(isinstance(x, str) for x in r)
                    and r[1] in ("scheme", "literal") and r[0]
                    and _DASH_STYLE_ROW_TOKEN_RE.fullmatch(r[0])
                    and _DASH_STYLE_ROW_TOKEN_RE.fullmatch(r[2])):
                good = None
                break
            good.append(tuple(r))
        if good is not None:
            out[k] = tuple(good)
    return out
_DASH_STATA_PROP_VAL_RE = re.compile(r"[A-Za-z0-9_#.*%+\- ]{1,64}")


def _dash_stata_props_of(build_options: dict) -> dict:
    """``build_options["_stata_props"]`` (WP-31 E10) as ``{scheme name:
    {key: value}}``: at most 8 schemes named by the scheme name rule, each
    of at most 4,000 keys of the resolver's classes with a value of at
    most 64 plain characters; anything else is dropped; never raises."""
    try:
        raw = (build_options or {}).get("_stata_props")
    except AttributeError:
        return {}
    if not isinstance(raw, dict):
        return {}
    out: dict = {}
    for name, keys in list(raw.items())[:8]:
        if not (isinstance(name, str) and SchemeParser._scheme_name_ok(name)
                and isinstance(keys, dict)):
            continue
        good = {}
        for k, v in list(keys.items())[:4000]:
            if isinstance(k, str) and isinstance(v, str) and \
                    _DASH_STATA_PROP_KEY_RE.fullmatch(k) and \
                    _DASH_STATA_PROP_VAL_RE.fullmatch(v):
                good[k] = v
        if good:
            out[name] = good
    return out


def _dash_apply_stata_props(parser, props) -> None:
    """Give *parser* the ``@stata`` keys embedded at registration (WP-31
    E10) when it read none itself (a host without Stata's BASE): each key
    its own props lack, then its colorvar() default worked out again and
    its style memos cleared.  Never raises."""
    try:
        if not props or not isinstance(getattr(parser, "_props", None),
                                       dict):
            return
        if any(k.startswith("@stata ") for k in parser._props):
            return
        for k, v in props.items():
            if k not in parser._props:
                parser._props["@stata " + k] = v
        for m in ("_p_directive_memo", "_style_memo", "_style_rows_memo"):
            parser.__dict__.pop(m, None)
        if getattr(parser, "name", "") not in SchemeParser._BUILTIN_NAMES:
            zd = _dash_zyx2_derive(parser)
            if zd:
                parser._props["@stata zyx2default"] = zd
    except Exception:   # noqa: BLE001 -- the parser draws either way
        return


def _dash_style_archive_note(build_options: dict) -> None:
    """WP-31 E10 (D-44e): ``c(adoarchive)`` is undefined in StataNow 19.5
    (r(133), measured); dash.ado writes it as it reads, "" here.  A "1"
    (an install reading from a compressed ado archive) is named once: its
    style files are not read and the transcribed table is drawn."""
    try:
        v = str((build_options or {}).get("adoarchive", "") or "").strip()
    except AttributeError:
        return
    if v == "1":
        _dash_warn_once(("style-archive",),
                        "dash: style files inside a compressed ado archive "
                        "are not read; dash's transcribed styles are drawn")


def _resolve_scheme_name(master_spec: dict,
                         scheme_dirs: "tuple[str, ...] | None" = None) -> str:
    """Return the scheme name a spec asks for, after every fallback.

    Precedence: ``scheme()``, then ``theme()``, then the session's own
    ``c(scheme)``, then ``s2color``.  A ``scheme()`` written on a graph draws
    that graph only (each figure resolves its own) and is never the
    dashboard's: as in Stata, a graph that names none is drawn in the
    session's scheme whatever another graph names (14nov2026; before, the
    first graph's was the dashboard's, WP-30 P1.25.6).  Each
    is named by ``_dash_scheme_choice`` and looked for along *scheme_dirs*
    (``build_options["scheme_dirs"]`` when None), as Stata looks (WP-30
    P1.25b).

    One function, because there are two renderers.  ``ServerAppBuilder``
    used to consult none of these keys -- ``grep scheme`` over the generated
    app returned nothing -- so the same command produced the user's scheme in
    standalone and Bokeh's default blue on a served page.

    Args:
        master_spec: The parsed master specification.
        scheme_dirs: The ado-path, or None to read it from the spec.

    Returns:
        A scheme name suitable for :meth:`SchemeParser.resolve_or_fallback`.
    """
    _build_opts: dict = master_spec.get("build_options", {}) or {}
    dirs = (_dash_scheme_dirs_of(_build_opts) if scheme_dirs is None
            else tuple(scheme_dirs))

    # Prefer explicit 'scheme' key, then 'theme', then the session's own
    # c(scheme): what a Stata user has already chosen for every graph they
    # draw.  A scheme() written on a graph -- `dash scatter mpg weight,
    # scheme(economist)', or one graph of a dash build -- is that graph's
    # alone; each figure resolves its own, so it is not read here.
    source, value = "", ""
    for _src, _val in (
            ("scheme", str(_build_opts.get("scheme", "") or "").strip()),
            ("theme", str(_build_opts.get("theme", "") or "").strip()),
            ("session",
             str(_build_opts.get("session_scheme", "") or "").strip())):
        if _val:
            source, value = _src, _val
            break
    choice = _dash_scheme_choice(value, source, dirs)
    # dash.ado refuses an explicit scheme()/theme() it cannot resolve
    # before Python runs, so a name that arrives here unresolved is the
    # session's own c(scheme) or a spec built by hand.  The warning says
    # so.  One line; the words three other tests pin ("is not a known theme
    # or scheme") are kept.  A file found but refused by a read guard says
    # why instead: for an inherited c(scheme) here; for a name the user
    # wrote (build or graph scheme()), once, where it is parsed --
    # resolve_or_fallback -- so the immediate route, which names it as both
    # the dashboard's and the graph's, notes it once.
    if choice and SchemeParser._shipped_base(choice) is None:
        reason = SchemeParser.unresolved_reason(choice, dirs)
        if reason and "it was not read" in reason \
                and source in ("scheme", "graph"):
            return choice
        if reason:
            if "it was not read" not in reason:
                warnings.warn(
                    f"dash: {value!r} is not a known theme or scheme; it was "
                    "inherited from the session (c(scheme)) because no "
                    "scheme() or theme() was given, or came from a spec "
                    "built without dash.ado; using s2color. Themes: "
                    f"{', '.join(sorted(_THEME_SCHEME_MAP))}. Schemes: "
                    f"{', '.join(sorted(SchemeParser._BUILTIN_NAMES))}.",
                    UserWarning,
                )
            else:
                warnings.warn(
                    f"dash: {value!r} was found but not read "
                    f"({reason.split(': ', 1)[-1]}); using s2color.",
                    UserWarning,
                )
            return "s2color"
    return choice or "s2color"
_DASH_UNIVARIATE_TYPES = frozenset({
    # BEGIN table _DASH_UNIVARIATE_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "histogram", "kdensity",
    # END table _DASH_UNIVARIATE_TYPES
})
# pcscatter belongs here: it takes four variables, exactly as the other
# three do.  Left out, it fell through to no branch at all and drew an empty
# plot region with rc 0 and no warning.  pccapsym (WP-22) takes the same
# four.
_DASH_PC_TYPES = frozenset({
    # BEGIN table _DASH_PC_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "pcspike", "pcarrow", "pcbarrow", "pcscatter", "pccapsym",
    # END table _DASH_PC_TYPES
})

#: Plot types that carry no variable names -- an inline coordinate list or
#: an expression.  Both renderers branch on these by name BEFORE the
#: dispatch tables, so this is the one place they are listed; the parity
#: guard derives the full set of plot types from it and the tables.
#: pcarrowi (WP-22) is pcarrow's immediate form: one record per arrow.
_DASH_LITERAL_TYPES = frozenset({
    # BEGIN table _DASH_LITERAL_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "scatteri", "pci", "pcarrowi", "function",
    # END table _DASH_LITERAL_TYPES
})


def _dash_stata_values_of(values, date_kind):
    """``[_dash_stata_value_of(v, date_kind) for v in values]`` in one call
    to the engine: a column's Stata values."""
    vals = np.array([_dash_fmt_value(v) for v in values], dtype=float)
    if not len(vals):
        return []
    return _dash_js_map("dash_stata_value_of", vals, date_kind)


def _dash_cache_dp(cache):
    """The page's decimal mark a document's formatter cache carries
    (``_dash_page_settings``), ``"period"`` when it carries none."""
    return (cache.get("dp", "period") if isinstance(cache, dict)
            else "period")

#: The laid-out sizes BokehJS sets on a figure after each layout.
_DASH_SPAN_KEYS = ("inner_width", "inner_height", "outer_width",
                   "outer_height")


def _dash_span_sides(fig, sides=None):
    """The margin graph sides ``[l, r, b, t]`` (relative units of min(W,
    H)) a spanned box on *fig* is placed against: *sides* when given (and
    then kept on the figure and handed to its span hook), else what
    :func:`_dash_graph_margin` kept, else the scheme's own
    (:attr:`SchemeParser.graph_margin_sides`)."""
    if sides is not None:
        fig._dash_graph_sides = [float(v) for v in sides]
        cb = next((c for c in fig.js_property_callbacks.get(
            "change:" + _DASH_SPAN_KEYS[0], [])
            if getattr(c, "code", None) == _DASH_SPAN_JS), None)
        if cb is not None:
            cb.args = dict(cb.args, sides=list(fig._dash_graph_sides))
        return list(fig._dash_graph_sides)
    kept = getattr(fig, "_dash_graph_sides", None)
    if kept is not None:
        return list(kept)
    sch = getattr(fig, "_dash_scheme", None)
    try:
        return [float(v) for v in (sch if sch is not None
                                   else SchemeParser.fallback())
                .graph_margin_sides]
    except (AttributeError, TypeError, ValueError):
        return [0.0, 0.0, 0.0, 0.0]


def _dash_margin_px(text, start, scheme=None, ref=None):
    """One margin() text over *start* (``[left, right, bottom, top]`` in
    relative units) as px at dash's 4-inch reference, every marginstyle
    form twoway reads (a name, ``# # # #``, ``l=#``, ``l+#``; WP-43
    LT-10, through :func:`_dash_margin_sides`); returns ``(sides,
    noted)``, *sides* None when twoway would note the text."""
    T = OptionTranslator
    sides, noted = _dash_margin_sides(text, list(start), scheme,
                                      ref or 4.0)
    if noted is not None:
        return None, noted
    return [max(0.0, min(5000.0, float(v) * T.PT_PER_RS * T.PX_PER_PT))
            for v in sides], None
#: WP-30 P1.3a: twoway's plot-region margin, ``margin twoway <style>``, in
#: relative units (% of min(W, H)): s2color's ``gsize *margin`` ladder,
#: which every shipped scheme inherits (scheme-s2color.scheme:195-204).
_DASH_MARGIN_RS = {"zero": 0.0, "tiny": 0.3, "vsmall": 0.6, "small": 1.2,
                   "medsmall": 2.2, "medium": 3.5, "medlarge": 5.0,
                   "large": 8.0, "vlarge": 12.0}


def _dash_margin_sides(text, start, scheme=None, short_in=4.0):
    """One ``margin()`` text applied over *start*, twoway's marginstyle
    grammar (WP-30 P1.20b; marginstyle.sthlp, style/margin-*.style).

    *start* is the current ``[left, right, bottom, top]`` in relative units
    (% of min(W, H)); returns ``(sides, noted)``.  The forms read: a style
    name (the 28 of ``SchemeParser._MARGINSTYLES``, through *scheme*'s
    ladder; ``#-pt`` sides are points over *short_in* inches); any other
    single word with no ``+ - =`` (``bogus``, ``l5``) gives zeros and
    *noted*, the text as typed (twoway's note; it draws such a text as
    zero, measured ``margin(bogus)``), a bare number the left side; and
    every other text is read token by token as margin.class reads it
    (WP-31 D11, below): numbers set left, right, bottom, top in turn
    (``1 2 3`` keeps the top, a fifth number is the left again), terms
    ``{l|r|b|t}{+|-|=}#`` edit a side in order (``l+5 l+5`` is
    ``l+10``), and ``L+10`` is ``L`` -- an unknown gsize, medium, with
    twoway's gsize note -- on the left and +10 on the right (measured).
    A term whose number is not one (dash.ado refuses it first, as twoway
    does, r(7)), a non-finite number or a text over 2,000 characters
    gives zeros and *noted*.  Linear in the text; only
    floats come out."""
    num = r"[0-9]*\.?[0-9]+(?:[eE][+-]?[0-9]{1,4})?"
    cur = [float(v) for v in start]
    raw = str(text if text is not None else "")
    t = raw.strip()
    if not t:
        return cur, None
    if len(t) > 2000:
        return [0.0] * 4, raw[:80]
    sch = scheme if scheme is not None else SchemeParser.fallback()
    named = sch.margin_sides(t) if hasattr(sch, "margin_sides") else None
    try:
        ref_pt = max(float(short_in), 1e-6) * 72.0
    except (TypeError, ValueError):
        ref_pt = 288.0
    if named is not None:
        return [v[1] / ref_pt * 100.0 if isinstance(v, tuple) else v
                for v in named], None
    words = t.split()
    if len(words) == 1 and not any(c in t for c in "+-="):
        # One word with no + - = is a style name to margin.class's
        # setstyle; a bare number stays dash's reading, the left side.
        if re.fullmatch(num, t) and math.isfinite(float(t)):
            cur[0] = float(t)
            return cur, None
        return [0.0] * 4, t[:80]
    # WP-31 D11: anything else as margin.class's setstyle reads it
    # (StataNow 19.5): the units rs pt in cm are hidden from the parse
    # characters; the text is split at blanks and at each of l r t b + -;
    # a side letter picks the side, + or - an operation, = clears it; a
    # value is set on the side (the side's value op # under an
    # operation) and the side moves on through left right bottom top,
    # then stays left.  A value without an operation is a gsize: a
    # number, a gsize name, or -- a name gsize does not know -- medium,
    # with twoway's note (measured: L+10 is left 3.8194, right +10).
    units = (("rs", "w"), ("pt", "x"), ("in", "y"), ("cm", "z"))
    s = t
    for u, ch in units:
        s = s.replace(u, ch)
    toks = [x for x in re.split(r"([ lrtb+\-])", s) if x and x != " "]
    letters = {"l": 0, "r": 1, "b": 2, "t": 3}
    side, ct, op = 0, 1, None

    def _split(tok):
        m = re.fullmatch("(" + num + ")([wxyz]?)", tok)
        return None if m is None else (float(m.group(1)), m.group(2))

    def _units_of(v, unit):
        # margin.class writes `=side op #'<unit>, the sum in the unit.
        per_in = {"x": 1.0 / 72.0, "y": 1.0, "z": 1.0 / 2.54}.get(unit)
        return v if per_in is None else v * per_in * 72.0 / ref_pt * 100.0

    for tok in toks:
        if tok in letters:
            side = letters[tok]
            continue
        if tok in ("+", "-", "="):
            op = None if tok == "=" else tok
            continue
        word = tok[1:] if (op is None and tok.startswith("=")) else tok
        sp = _split(word)
        if sp is not None and not math.isfinite(sp[0]):
            # WP-31 D11b: a number past double precision is Stata's
            # missing.  After + or - the side's sum is ".", a gsize twoway
            # does not know: medium, with its note; set alone it is zero,
            # silently (measured: region_remainder_truth.json
            # gmargin.l+1e400, gmargin.zero_l+1e400, gmargin.l=1e400).
            if op is not None:
                _dash_warn_once(
                    ("margin-gsize", "."),
                    "dash: named style . not found in class gsize, "
                    "default attributes used")
                cur[side] = (float(SchemeParser._GSIZE_PT["medium"][:-2])
                             / OptionTranslator.PT_PER_RS)
            else:
                cur[side] = 0.0
            op = None
            ct += 1
            side = ct - 1 if ct <= 4 else 0
            continue
        if op is not None:
            if sp is None:
                return [0.0] * 4, t[:80]
            n = cur[side] + sp[0] if op == "+" else cur[side] - sp[0]
            cur[side] = _units_of(n, sp[1])
        else:
            v = None if sp is None else _units_of(*sp)
            if v is None:
                for u, ch in units:
                    word = word.replace(ch, u)
                pt = SchemeParser._GSIZE_PT.get(word)
                if pt is None:
                    shown = _dash_display(word)
                    _dash_warn_once(
                        ("margin-gsize", shown),
                        f"dash: named style {shown} not found in class "
                        "gsize, default attributes used")
                    pt = SchemeParser._GSIZE_PT["medium"]
                v = float(pt[:-2]) / OptionTranslator.PT_PER_RS
            cur[side] = v
        op = None
        ct += 1
        side = ct - 1 if ct <= 4 else 0
    return cur, None


def _dash_plot_room_rs(scheme, graph_opts, plots, short_in=4.0,
                       var_labels=None, level=None):
    """What a lone graph's layers and graphregion(margin()) take from its
    plot region, beyond :func:`_dash_plot_margin`'s scheme graph margin
    and one axis's room on the left and at the bottom: ``(x, y, dgm)``,
    the room across x and y in relative units of the graph's smaller side
    and graphregion(margin())'s change to the graph margin's sides
    ``[left, right, bottom, top]`` in the same units (S3 batch 5).

    Measured (margin_truth.json, s2color): a second y axis takes
    :data:`_DASH_AXIS_ROOM_RS` at the right and a second x axis at the top
    (Y2OFF, X2OFF: 290 units); a legend outside the plot region above or
    below it :data:`_DASH_LEGEND_ROOM_RS` plus its rows' keys
    (``legend_key_ysize``) and the gaps between them (``legend_row_gap``),
    its rows ``rows()``, else its keys -- one a layer -- over ``cols()``
    or the scheme's columns (LG1, LG2, LG4, LG1C1, LGP12); none for
    legend(off), ring(0) or position(0), or with one layer and no ``on``
    (LGOFF, LGIN); graphregion(margin(l+10)) narrows it 10 (G1).  S3 batch
    10: the legend's room is :func:`_dash_legend_room_rs`'s, which reads
    the page's variable labels *var_labels* as well, the keys' texts, so
    a legend beside the plot region is in it, as wide as its columns; and
    an axis twoway leaves untitled takes :data:`_DASH_AXIS_TITLE_ROOM_RS`
    less (its default title, :func:`_dash_axis_default_titles`, empty, or
    a typed ""; YT0, YT1, LGOFF).
    Read from the options, the plots and the labels alone; silent (the
    drawing names what it does not take).  *short_in* is the graph's
    smaller side in inches, for a margin in points; *level* the
    dashboard's level()."""
    go = graph_opts or {}
    sch = scheme if scheme is not None else SchemeParser.fallback()
    dgm = [0.0, 0.0, 0.0, 0.0]
    raw = str(go.get("graphregion") or "")
    if "m" in raw.lower():
        try:
            start = [float(v) for v in sch.graph_margin_sides]
            sides = list(start)
            table = _dash_region_table()
            for tok in _dash_by_tokens(_dash_by_tokens_commas(raw)[0]):
                if "(" not in tok or _dash_subopt_canon(
                        tok.split("(", 1)[0].strip(), table) != "margin":
                    continue
                arg = _dash_unquoted(_dash_subopt_arg(tok))
                sides, _noted = _dash_margin_sides(arg, sides, sch,
                                                   short_in)
            dgm = [b - a for a, b in zip(start, sides)]
        except Exception:  # noqa: BLE001 -- no change read
            dgm = [0.0, 0.0, 0.0, 0.0]
    xs, ys = set(), set()
    for p in plots or ():
        o = (p or {}).get("options") or {}
        for key, out in (("yaxis", ys), ("xaxis", xs)):
            for t in str(o.get(key) or "").split():
                try:
                    n = int(float(t))
                except (TypeError, ValueError, OverflowError):
                    continue
                if 2 <= n <= 9:
                    out.add(n)
    lx, ly = _dash_legend_room_rs(sch, go, plots, var_labels, level,
                                  short_in)
    x = _DASH_AXIS_ROOM_RS * len(ys) + lx
    y = _DASH_AXIS_ROOM_RS * len(xs) + ly

    def titled(raw, default):
        # A typed text titles the axis (a typed "" none); sub-options
        # alone keep the default, suffix and prefix join it.
        s = str(raw or "")
        if not _textbox_has_text(s):
            return bool(str(default or "").strip())
        cut = _textbox_split_point(s)
        head, tail = (s[:cut], s[cut + 1:]) if cut >= 0 else (s, "")
        if any(str(t).strip() for t in _textbox_lines(head)):
            return True
        return bool(str(default or "").strip()) and bool(
            re.search(r"\b(?:suffix|prefix)\b", tail))

    # S3 batch 10: an axis twoway draws no title for (the layers' first
    # and last series differ, or a typed "") is the title's room the
    # narrower (margin_truth.json: DEF's titled y axis against LGOFF's
    # untitled, 99.99 of 2880 units' 100 under s2color; ST_L10 against
    # ST_LGOFF 112.56 of 3240's under stcolor; ytitle("") untitles one,
    # YT0, ytitle("Y") titles one, YT1).  Read only with the plots.
    if plots:
        try:
            xd, yd = _dash_axis_default_titles(plots, var_labels or {},
                                               default_level=level)
        except Exception:  # noqa: BLE001 -- the room as titled
            xd = yd = "x"
        if not titled(go.get("ytitle"), yd):
            x -= _DASH_AXIS_TITLE_ROOM_RS
        if not titled(go.get("xtitle"), xd):
            y -= _DASH_AXIS_TITLE_ROOM_RS
    return x, y, dgm


def _dash_plot_margin(scheme, graph_opts, panels=1, mult=None, plots=None,
                      var_labels=None, level=None):
    """twoway's plot-region margin as fractions of the frame, per side:
    ``{"x": (left, right), "y": (bottom, top)}`` (WP-30 P1.3a, D1 b;
    per side since P1.20b, D-47a).

    twoway leaves r x min(W, H) between the plot region's edge and its
    scale on each side, r the scheme's ``margin twoway`` (2.2%; 0.6% in
    economist) edited by each ``plotregion(margin())`` copy in order
    (:func:`_dash_margin_sides`; an unknown text is noted once and drawn
    as zero, as twoway draws it), all times by()'s size multiplier
    f(*panels*) (grid.class ``scale_gmetric``; measured: ``by(foreign)
    plotregion(margin(b+10))`` draws (2.2 + 10)% x .85).  W and H are
    xsize()/ysize(), else the scheme's graphsize, else 5.5 x 4.  As
    fractions of the frame, x sides are r min(W,H)/W and y sides
    r min(W,H)/H, each clamped to [-0.49, 0.49] with an axis's two sides
    summing to at most 0.98 (D-47b; 0.45 and 0.9 until 12dec2026): fixed at build, so a page drawn at
    another size is off twoway's by up to about 0.8% of its width (A6).
    Pure apart from the note: it reads no figure.

    WP-31 D10 (D-36.e): *mult*, when given, is by()'s whole multiplier
    -- f(k) x iscale(), :func:`_dash_by_size_mult` -- and replaces
    f(*panels*) (measured: by(g4, iscale(.5)) draws 2.2% x .50;
    by_remainder_truth.json ``margin_*``).

    WP-45 ST-21 residual: a lone graph's sides are over the plot region's
    side, not the graph's: twoway's margin is a share of the graph's
    smaller side whatever the plot region's size (figure_geometry_truth
    .json I_pmn84, I_pmn48: 288 of 2880 units at 8 x 4 and 4 x 8 in), and
    the plot region is the graph less the scheme's graph margin
    (:func:`_dash_graph_margin_pct`) and its axes' room,
    :data:`_DASH_AXIS_ROOM_RS` of the smaller side on the left and at the
    bottom.  Read from the options alone, so a reader of a page gets the
    margin the page was built with; fixed at build (D74).  A by() panel
    (*panels* above 1 or *mult*) keeps the share of the graph.  S3 batch
    5 and 10: and less what the layers *plots* and their legend take
    (:func:`_dash_plot_room_rs`), the legend's keys' texts from the
    page's variable labels *var_labels* and level() *level*, which a
    reader passes as the page was built with them."""
    go = graph_opts or {}
    sizes = []
    for raw in (go.get("xsize"), go.get("ysize"),
                getattr(scheme, "graphsize_x", None),
                getattr(scheme, "graphsize_y", None)):
        try:
            v = float(str(raw).strip()[:64]) if raw not in (None, "") \
                else None
        except (TypeError, ValueError, OverflowError):
            v = None
        sizes.append(v if v is not None and math.isfinite(v) and v > 0
                     else None)
    w = sizes[0] or sizes[2] or 5.5
    h = sizes[1] or sizes[3] or 4.0
    short = min(w, h)
    sides = getattr(scheme, "plot_margin_sides", None)
    if not sides:
        rs = getattr(scheme, "plot_margin_rs", 2.2)
        try:
            rs = float(rs)
        except (TypeError, ValueError):
            rs = 2.2
        if not math.isfinite(rs) or rs < 0:
            rs = 2.2
        sides = [rs] * 4
    if any(isinstance(p, dict) and _dash_shape_row(p.get("type"))
           for p in plots or ()):
        # WP-52 GB-3: graph bar's plot region has the scheme's bargraph
        # margin, 3.5% a side (graph_family_geometry_truth.json: 100.75 of
        # 2880 units under s2color, 113.4 of 3240 under stcolor).
        sides = [float(getattr(scheme, "bar_margin_rs", 3.5))] * 4
    sides = [float(v) for v in sides]
    raw_pr = str(go.get("plotregion") or "")
    if "m" in raw_pr.lower():
        table = _dash_region_table()
        for tok in _dash_by_tokens(_dash_by_tokens_commas(raw_pr)[0]):
            if "(" not in tok or _dash_subopt_canon(
                    tok.split("(", 1)[0].strip(), table) != "margin":
                continue
            arg = _dash_unquoted(_dash_subopt_arg(tok))
            sides, noted = _dash_margin_sides(arg, sides, scheme, short)
            if noted is not None:
                shown = _dash_display(noted)
                _dash_warn_once(
                    ("plot-margin", shown),
                    f"dash: named style {shown} not found in class margin, "
                    "default attributes used")
    try:
        g = max(1, int(panels))
    except (TypeError, ValueError, OverflowError):
        g = 1
    k1, b1, b2 = _DASH_BY_GMETRIC
    n = math.ceil(math.sqrt(g))
    f = 1.0 - (n - 1.0) / n * b1
    if n > k1:
        f -= (b2 - b1) * (n - k1) / n
    f = max(0.0, f)
    if mult is not None:
        try:
            m = float(mult)
        except (TypeError, ValueError, OverflowError):
            m = None
        if m is not None and math.isfinite(m) and m >= 0:
            f = m
    share = {"x": 1.0, "y": 1.0}
    if g == 1 and mult is None:
        try:
            gm = _dash_graph_margin_pct(go, scheme)
        except Exception:  # noqa: BLE001 -- no graph margin known
            gm = [0.0, 0.0, 0.0, 0.0]
        rx, ry, dgm = _dash_plot_room_rs(scheme, go, plots, short,
                                         var_labels, level)
        room = _DASH_AXIS_ROOM_RS / 100.0 * short
        share["x"] = (1.0 - (gm[0] + gm[1]) / 100.0 - room / w
                      - (rx + dgm[0] + dgm[1]) / 100.0 * short / w)
        share["y"] = (1.0 - (gm[2] + gm[3]) / 100.0 * w / h - room / h
                      - (ry + dgm[2] + dgm[3]) / 100.0 * short / h)
        share = {k: max(0.2, min(1.0, v)) for k, v in share.items()}
        # aspectratio(#) is the shape of what the margins leave (twoway
        # measured 12dec2026: aspectratio(5) draws 86 x 353 px with 9.5 px
        # a side, 67 x 334 inside), so the plot region is that and the
        # margins round it: narrower, and its margins a larger share.
        ar = _dash_frame_aspect(go)
        mx = sum(sides[0:2]) / 100.0 * f * short
        my = sum(sides[2:4]) / 100.0 * f * short
        if ar is not None and mx >= 0 and my >= 0:
            pw, ph = w * share["x"], h * share["y"]
            wi = min(pw - mx, (ph - my) / ar)
            if wi > 0:
                share = {"x": (wi + mx) / w, "y": (wi * ar + my) / h}
    out = {}
    for letter, extent, pair in (("x", w, sides[0:2]), ("y", h, sides[2:4])):
        vs = []
        for rs in pair:
            v = rs / 100.0 * f * short / (extent * share[letter])
            if math.isnan(v):
                v = 0.0
            vs.append(max(-0.49, min(0.49, v)))
        tot = vs[0] + vs[1]
        if tot > 0.98:
            vs = [v * 0.98 / tot for v in vs]
        out[letter] = (vs[0], vs[1])
    return out


#: A figure's one size follow (D39 D-37.a; WP-45 VF-4, D-45-04.d): run
#: on its drawn ``outer_width``/``outer_height`` with *item*, it returns at
#: once for a size it has seen and writes a border only when its value
#: changes.  ``sides``: each ``[border name, change in relative units, px
#: added so far]`` takes the change times min(W, H) / 100 in place of
#: what it added before (graphregion(margin())).  ``slack``: aspectratio()
#: alone, the frame of height/width ``ar`` inside the drawn size less the
#: borders (each less what this step added), its slack placed by
#: ``place`` as ``_dash_frame_sizes`` places it.  ``fxy``: fxsize()/
#: fysize(), the plot and its axes in # percent of the scheme's
#: reference side (``ref`` inches, 96 px an inch at the nominal width),
#: centred.  What other passes added to a border stays.
_DASH_GRAPH_MARGIN_JS = _dash_batched_js("""
const w = fig.outer_width, h = fig.outer_height;
if (!(w > 0) || !(h > 0)) { return; }
const forced = typeof cb_data !== "undefined" && cb_data != null &&
  cb_data.force === true;
if (w === item.w && h === item.h && !forced) { return; }
item.w = w; item.h = h;
const cur = (n) => (fig[n] == null ? (fig.min_border == null ? 0
                                       : fig.min_border) : fig[n]);
let moved = false;
const put = (n, v) => { if (fig[n] !== v) { fig[n] = v; moved = true; } };
let view = null;
if (typeof Bokeh !== "undefined" && Bokeh.index != null) {
  try { view = Bokeh.index.find_one(fig); } catch (e) { view = null; }
}
const fb = (view != null && view.frame != null) ? view.frame.bbox : null;
// The graph: the figure, or the graph region box round it (GW-6's margin,
// no grid between), whose size twoway's relative units are of.
let gw = w, gh = h;
for (let q = view != null ? view.parent : null; q != null; q = q.parent) {
  if (q.model != null && q.model.type === "GridBox") { break; }
  if (q.model != null && q.el != null
      && (q.model.tags || []).includes("dash_graph_region")) {
    const g = q.el.getBoundingClientRect();
    if (g.width > 0 && g.height > 0) { gw = g.width; gh = g.height; }
    break;
  }
}
const unit = Math.min(gw, gh) / 100;
for (const side of (item.sides || [])) {
  const want = Math.round(side[1] * unit);
  if (!isFinite(want) || want === side[2]) { continue; }
  const next = Math.max(0, cur(side[0]) - side[2] + want);
  side[2] = want;
  put(side[0], next);
}
const names = ["min_border_left", "min_border_right", "min_border_top",
               "min_border_bottom"];
const shift = (part, adds) => {
  for (let i = 0; i < 4; i++) {
    const a = Math.round(adds[i]);
    if (!isFinite(a) || a === part.added[i]) { continue; }
    put(names[i], Math.max(0, cur(names[i]) - part.added[i] + a));
    part.added[i] = a;
  }
};
const s = item.slack;
if (s != null && s.ar > 0) {
  const B = names.map((n, i) => cur(n) - s.added[i]);
  let iw = Math.max(1, w - B[0] - B[1]), ih = Math.max(1, h - B[2] - B[3]);
  if (fb != null && fb.width > 0 && fb.height > 0) {
    // The drawn frame with this step's slack given back: an axis wider
    // than its estimate is counted as drawn.
    iw = Math.min(iw, fb.width + s.added[0] + s.added[1]);
    ih = Math.min(ih, fb.height + s.added[2] + s.added[3]);
  }
  // What each side draws (its axes, a legend, titles) where that is more
  // than its border: twoway places the plot region in the room they
  // leave, so a legend at the side and the plot are centred together
  // (BUGS.md "twoway aspectratio() with a legend at the side").
  const lay = view != null ? view.layout : null;
  const D = ["left_panel", "right_panel", "top_panel", "bottom_panel"].map(
    (n, i) => {
      const q = lay != null ? lay[n] : null;
      const d = (q != null && q.bbox != null)
        ? (i < 2 ? q.bbox.width : q.bbox.height) : 0;
      return isFinite(d) ? d : 0;
    });
  const C = D.map((d, i) => Math.max(B[i], d));
  iw = Math.min(iw, Math.max(1, w - C[0] - C[1]));
  ih = Math.min(ih, Math.max(1, h - C[2] - C[3]));
  const fw = Math.min(iw, ih / s.ar), fh = fw * s.ar;
  const sx = Math.max(0, w - C[0] - C[1] - fw);
  const sy = Math.max(0, h - C[2] - C[3] - fh);
  const p = String(s.place || "c");
  const xl = p.includes("e") ? sx : (p.includes("w") ? 0 : sx / 2);
  const yt = p.includes("s") ? sy : (p.includes("n") ? 0 : sy / 2);
  const tot = [C[0] + xl, C[1] + sx - xl, C[2] + yt, C[3] + sy - yt];
  shift(s, tot.map((t, i) => t - B[i]));
  // BokehJS centres a side's drawings in its border: a legend there is
  // moved back beside the plot region, the room left outside it.
  const sides = [fig.left, fig.right, fig.above, fig.below];
  if (s.loc == null) { s.loc = {}; }
  for (const [m, rv] of (view != null ? view.renderer_views : [])) {
    if (m.type !== "Legend" || rv == null || rv.layout == null
        || rv.layout.bbox == null || rv.bbox == null) { continue; }
    const i = sides.findIndex((q) => (q || []).includes(m));
    if (i < 0) { continue; }
    if (!(m.id in s.loc)) { s.loc[m.id] = m.location; }
    const o = s.loc[m.id];
    if (typeof o !== "string") { continue; }
    const pb = rv.layout.bbox, lw = rv.bbox.width, lh = rv.bbox.height;
    const g = m.margin == null ? 0 : m.margin;
    if (!(lw > 0) || !(lh > 0)) { continue; }
    // The legend's box runs along the plot region, whose size this
    // step has just set (fw x fh): beside it the legend is placed along
    // its height, above or below along its width, as twoway centres a
    // legend on the plot region (estat aroots).
    const along = i < 2 ? fh : pb.height, across = i < 2 ? pb.width : fw;
    let vx = o.includes("left") ? g
      : (o.includes("right") ? across - g - lw : (across - lw) / 2);
    let vy = o.includes("bottom") ? g
      : (o.includes("top") ? along - g - lh : (along - lh) / 2);
    // Where BokehJS keeps the legend's own box in a widened border,
    // measured 11dec2026 (ctl-aspect-leg* pairs): beside the frame on
    // the right and above, at the figure's edge on the left, half way
    // below.
    const free = Math.max(0, tot[i] - D[i]) / 2;
    if (i === 0) { vx += 2 * free; } else if (i === 3) { vy += free; }
    const was = m.location;
    if (!Array.isArray(was) || Math.abs(was[0] - vx) > 0.5
        || Math.abs(was[1] - vy) > 0.5) { m.location = [vx, vy]; }
  }
}
const x = item.fxy;
if (x != null) {
  const kk = x.nw > 0 ? gw / x.nw : 1;
  const ref = x.ref > 0 ? x.ref : 4;
  const rp = ref * 96 * kk;
  const ax = x.fx != null ? Math.max(0, (w - x.fx / 100 * rp) / 2) : 0;
  const ay = x.fy != null ? Math.max(0, (h - x.fy / 100 * rp) / 2) : 0;
  // The axes inside the box are drawn at the width scale (D66): each
  // estimated border grows with it.
  const g = kk * ref / 4 - 1, bs = x.base || [0, 0, 0, 0];
  shift(x, [ax + (x.fx != null ? bs[0] * g : 0),
            ax + (x.fx != null ? bs[1] * g : 0),
            ay + (x.fy != null ? bs[2] * g : 0),
            ay + (x.fy != null ? bs[3] * g : 0)]);
}
// A border is not a layout property in BokehJS: lay the figure out again,
// through the page's one queue (_DASH_RELAYOUT_JS).
if (moved && view != null && view.invalidate_layout != null) {
  dash_relayout(view);
}
""")
#: WP-34 AX-3: the most ranges one build asks Stata's routines for while
#: the page is built (:func:`_dash_stata_oracle`); further ranges take the
#: model.  The served pre-pass's answers are kept to as many rows.
_DASH_STATA_ORACLE_MAX = 256
#: WP-34 AX-3: the build-time oracle's state.  ``on`` only inside main()
#: under Stata (an sfi with a callable SFIToolkit.stata); ``calls`` counts
#: the Stata calls of this build, ``cache`` keeps each range's answer and
#: ``rows`` every answer given, as ``[lo, hi, n, unit, ticks]`` (the served
#: pre-pass embeds them).  The served app's copy is written switched off.
_DASH_STATA_ORACLE = {"on": False, "calls": 0, "cache": {}, "rows": []}


def _dash_stata_oracle(lo, hi, n, unit):
    """Stata's own _natscale/_tsnatscale ticks for #n over lo..hi in unit,
    asked while dash builds the page inside Stata (WP-34 AX-3), or None:
    off outside main() in Stata, past _DASH_STATA_ORACLE_MAX calls, for a
    range of no width, or when Stata gives no answer (a non-zero rc, a
    missing or absent value).  Numbers only reach Stata (%.17g); r() is
    held and restored around the call.  Each answer is appended to the
    build's rows; the funnel keeps it in the asking graph's table."""
    st = _DASH_STATA_ORACLE
    if not st.get("on"):
        return None
    try:
        lo, hi, n = float(lo), float(hi), int(n)
    except (TypeError, ValueError, OverflowError):
        return None
    if not (math.isfinite(lo) and math.isfinite(hi)) or lo >= hi \
            or not 1 <= n <= 99 or unit not in _DASH_STATA_TICK_UNITS:
        return None
    key = (lo, hi, n, unit)
    if key in st["cache"]:
        return st["cache"][key]
    if st["calls"] >= _DASH_STATA_ORACLE_MAX:
        return None
    st["calls"] += 1
    ticks = None
    try:
        import secrets as _secrets
        import sfi
        tk = sfi.SFIToolkit
        tag = _secrets.token_hex(4)
        hold, rcname = _DASH_RP + "rh" + tag, _DASH_RP + "rc" + tag
        tk.stata("_return hold " + hold)
        try:
            if unit == "":
                tk.stata("capture _natscale %.17g %.17g %d" % (lo, hi, n))
            else:
                tk.stata("capture _tsnatscale %.17g %.17g %d, %s"
                         % (lo, hi, n, _DASH_STATA_TS_WORDS[unit]))
            tk.stata("scalar %s = _rc" % rcname)
            rc = sfi.Scalar.getValue(rcname)
            sv = [sfi.Scalar.getValue("r(%s)" % k)
                  for k in ("min", "max", "delta", "n")]
            listed = sfi.Macro.getGlobal("r(list)")
        finally:
            tk.stata("capture scalar drop " + rcname)
            tk.stata("_return restore " + hold)
        # _tsnatscale answers in r(list) and leaves no r(delta) (measured
        # on sp500, 26oct2026); a number's answer needs all four values.
        sv = [None if v is None or sfi.Missing.isMissing(v) else float(v)
              for v in sv]
        need = sv if unit == "" or not str(listed or "").split() else []
        bad = (rc is None or sfi.Missing.isMissing(rc) or rc != 0
               or any(v is None for v in need))
        if not bad:
            mn, mx, delta, cnt = (0.0 if v is None else v for v in sv)
            ticks = _dash_stata_ticks_of(unit, lo, hi, mn, mx, delta,
                                         cnt if math.isfinite(cnt) else 0,
                                         listed)
    except Exception:  # noqa: BLE001 -- no answer: the model draws
        ticks = None
    st["cache"][key] = ticks
    if ticks:
        st["rows"].append([lo, hi, n, unit, list(ticks)])
    return ticks


def _dash_stata_oracle_kept(table, lo, hi, n, unit):
    """:func:`_dash_stata_oracle`'s answer, kept in *table* when *table*
    is a list (the asking graph's own), as :func:`_dash_stata_or_model`
    keeps it; None for no answer (WP-44 AX-15 residual).  A range the
    table already holds at that count and unit is not kept again (a by()
    graph's shared scale is asked for once a panel)."""
    got = _dash_stata_oracle(lo, hi, n, unit)
    if got and isinstance(table, list):
        key = (float(lo), float(hi), int(n), unit)
        if not any(_dash_stata_row_key(r) == key for r in table):
            table.append(key + (tuple(got),))
    return got or None

# WP-30 S49 (P1.9a): horizontal drawn (P1.9 part a, M5)
#: The types twoway draws turned under ``horizontal``, and those it takes
#: ``vertical`` on (measured: test/fixtures/horizontal_truth.json
#: ``accept``); dash.ado's ``_dash_hz_check`` holds the same lists.
_DASH_HORIZONTAL_TYPES = (
    # BEGIN table _DASH_HORIZONTAL_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "area", "bar", "spike", "dropline", "dot", "histogram", "kdensity", "rarea",
    "rbar", "rspike", "rcap", "rcapsym", "rline", "rconnected", "rscatter",
    "rpcap", "rpspike", "pcspike", "pcarrow", "pcbarrow", "pcscatter",
    "pccapsym", "pci", "pcarrowi", "function", "tsrline", "contour",
    "contourline",
    # END table _DASH_HORIZONTAL_TYPES
)
_DASH_VERTICAL_TYPES = (
    # BEGIN table _DASH_VERTICAL_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "area", "bar", "spike", "dropline", "dot", "histogram", "rarea", "rbar",
    "rspike", "rcap", "rcapsym", "rline", "rconnected", "rscatter", "rpcap",
    "rpspike", "pcspike", "pcarrow", "pcbarrow", "pcscatter", "pccapsym", "pci",
    "pcarrowi", "tsrline", "contour", "contourline",
    # END table _DASH_VERTICAL_TYPES
)
#: Types that keep their own type under recast() and carry the target
#: (S45): a flag is refused only when both refuse it (E4); scatteri
#: among them (WP-46 RH-9: scatteri 1 1 2 2, recast(bar) horizontal is
#: taken and turned).
_DASH_DERIVED_ORIENT_TYPES = (
    # BEGIN table _DASH_DERIVED_ORIENT_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lfit", "qfit", "lfitci", "qfitci", "fpfit", "fpfitci", "lowess", "lpoly",
    "lpolyci", "mband", "mspline", "kdensity", "function", "histogram",
    "scatteri",
    # END table _DASH_DERIVED_ORIENT_TYPES
)


def _dash_is_horizontal(plot):
    """Is *plot* drawn turned?  ``options.horizontal`` set and its type,
    or the canonical recast() target S45 writes into its options, one
    twoway turns (WP-30 P1.9a, TR-49.2); a range layer drawn as a yx
    type only for a line, scatter or connected target (WP-46 RH-1).  A hand-built spec with the flag
    on a type and target that both refuse it draws upright (dash.ado
    refuses it first)."""
    if not isinstance(plot, dict):
        return False
    opts = plot.get("options")
    if not isinstance(opts, dict) \
            or not str(opts.get("horizontal", "") or "").strip():
        return False
    ptype = str(plot.get("type", "") or "").lower()
    # A layer of stored points (WP-55) is turned as its own plot type is
    # (marginsplot, horizontal: Stata's rcap with ``horizontal``).
    cm = opts.get("cm")
    if isinstance(cm, dict) and isinstance(cm.get("points"), dict):
        ptype = str(cm.get("base", "") or "").strip().lower() or ptype
    # A range layer drawn as a yx type (WP-46 RH-1): turned for a line,
    # scatter or connected target only.
    rf = str(plot.get("recast_from", "") or "").strip().lower()
    if rf in _DASH_RANGE_RECAST_SOURCES and ptype in _DASH_RANGE_RECAST_YX:
        return ptype in _DASH_RANGE_RECAST_TURNED
    target = str(opts.get("recast", "") or "").strip().lower()
    return (ptype in _DASH_HORIZONTAL_TYPES
            or target in _DASH_HORIZONTAL_TYPES)


def _dash_stroke_rehook(fig):
    """Hang each of *fig*'s outline refresh callbacks
    (:func:`_dash_stroke_refresh`) on the start and end of every range
    *fig* draws on now, once each (WP-47 basic:PT-4).  Called when an
    outline is built and when ``_dash_hull_ranges`` has replaced the
    build's ranges with the finished scale's, in both modes."""
    cbs = list((getattr(fig, "_dash_stroke_refresh", None) or {}).values())
    if not cbs:
        return 0
    rngs = [getattr(fig, "x_range", None), getattr(fig, "y_range", None)]
    for k in ("extra_x_ranges", "extra_y_ranges"):
        rngs += list((getattr(fig, k, None) or {}).values())
    n, done = 0, set()
    for rng in rngs:
        if rng is None or id(rng) in done or \
                not hasattr(rng, "js_property_callbacks"):
            continue
        done.add(id(rng))
        for cb in cbs:
            for prop in ("start", "end"):
                if cb not in (rng.js_property_callbacks.get(
                        "change:" + prop) or ()):
                    rng.js_on_change(prop, cb)
                    n += 1
    return n


#: The edges of each rectangle glyph an outline is drawn for, and the
#: spec names its edges are read from.
_DASH_STROKE_RECT_SPECS = {
    "VBar": ("vbar", ("x", "width", "top", "bottom")),
    "HBar": ("hbar", ("y", "height", "left", "right")),
    "Quad": ("quad", ("left", "right", "top", "bottom")),
    "Rect": ("rect", ("x", "width", "y", "height")),
}


def _dash_has(m, name):
    """``hasattr(m, name)`` for a public *name*, asked of a Bokeh model's
    class: a model's public attributes are its class's properties (Bokeh
    refuses any other), and the model's own ``hasattr`` of a name it lacks
    builds a did-you-mean list with difflib before it raises -- thousands
    of times a page.  Any other object is asked as ``hasattr`` asks."""
    from bokeh.core.has_props import HasProps
    if isinstance(m, HasProps):
        return hasattr(type(m), name)
    return hasattr(m, name)


def _dash_prop(m, name, default=None):
    """``getattr(m, name, default)`` for a public *name*, without the
    miss ``_dash_has`` avoids."""
    return getattr(m, name, default) if _dash_has(m, name) else default


def _dash_layer_extent(renderers, range_attr, name, kind=None, role="data"):
    """``(low, high)`` of every value the layers on range *name* draw, or
    None when they draw none (WP-30 P1.3a).

    Read by tests alone since ARCH-4's retirement took the build's unused
    extent pass out of :func:`_dash_count_axes` (the page's finishing flow
    reads the layers itself): every coordinate
    field of ``_DASH_Y_COORDS`` (on ``y_range_name``) or
    ``_DASH_X_COORDS`` over each renderer's view rows (an IndexFilter's
    ``indices``, a BooleanFilter's ``booleans``) and every coordinate
    given as a number on a source that has rows -- the values
    :func:`_dash_secondary_values` lists, without building the list, so a
    500,000-row layer is read within the re-finish budget (A9).  A colour
    key's swatches, a renderer on another range and a default base
    (its ``dash_base:`` tag, :func:`_dash_auto_base_props`) are skipped; a
    field drawn through dash's date transform is read in its Stata units
    (WP-30 P1.23a).  Only finite values count, positive ones on ``"log"``.  An
    explicit ``base()`` (``_dash_base``) is no tick input either -- twoway
    ticks ``bar mpg weight, base(5)`` 10(10)40 over a scale from 5 -- so
    it is skipped too, and read alone with *role* ``"base"`` for the hull.

    WP-34 AX-4: a renderer stamped ``_dash_tick_fields`` (a histogram's
    bars: ``{"x": ("__dash_mid",)}``) is read through those columns in
    place of its coordinate fields on that letter, so twoway's bin
    midpoints, not the bar edges, are the tick input; its
    ``_dash_span_fields`` columns (the scale's span) are read alone with
    *role* ``"hull"``, which reads nothing else.

    ARCH-4 option B: the rule is the page's own ``dash_axis_extent`` (the
    ``"base"`` role its base reading) over the layers
    :func:`_dash_axis_layers` lists for the axis -- a rows hull read
    through its source, never as the ends a page with no filter carries --
    and, for ``"hull"``, the page's ``dash_axis_hull`` over the span
    columns and the rows hulls' bars alone.  Python hands it the columns
    those name, as numbers (:func:`_dash_axis_columns`).
    """
    letter = range_attr[0]
    index, models = {}, []
    layers, _bars, _ab, _dots, _x, hbars = _dash_axis_layers(
        renderers, letter, name, kind, index, models, static=False)
    kind = kind if isinstance(kind, str) else None
    if role == "hull":
        layers = [dict(L, fields=[], consts=[], bfields=[], bconsts=[])
                  for L in layers if L["hfields"]]
        if not layers and not hbars:
            return None
        got = _dash_js("dash_axis_hull", {
            "kind": kind, "explicit": [], "mode": "none", "xnr": False,
            "held": [], "layers": layers, "bars": hbars}, [], None, None,
            _dash_axis_columns(models, layers, hbars), [])
    else:
        base = role == "base"
        f, c = ("bfields", "bconsts") if base else ("fields", "consts")
        if not any(L[f] or L[c] for L in layers):
            return None
        got = _dash_js("dash_axis_extent", {"kind": kind, "layers": layers},
                       _dash_axis_columns(models, layers, ()), base)
    return None if got is None else (float(got[0]), float(got[1]))


#: WP-44 AX-19: the fits twoway ticks over the complete rows they fit
#: (lfit, qfit, lpoly and the ci fits) or over their own curve (mband,
#: mspline), and the ones whose x it ticks over the layer's rows
#: (axis_rows_truth.json ax19_*).
_DASH_ROWS_CC_TYPES = frozenset((
    # BEGIN table _DASH_ROWS_CC_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lfit", "qfit", "lpoly", "lfitci", "qfitci", "lpolyci", "mband", "mspline",
    # END table _DASH_ROWS_CC_TYPES
))
_DASH_ROWS_X_ONLY = frozenset((
    # BEGIN table _DASH_ROWS_X_ONLY (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lowess", "fpfit", "fpfitci",
    # END table _DASH_ROWS_X_ONLY
))
#: The layers that draw no variable of their own on an axis.
_DASH_ROWS_NONE = frozenset((
    # BEGIN table _DASH_ROWS_NONE (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "histogram", "kdensity", "function", "scatteri", "pci", "pcarrowi",
    "contour", "contourline",
    # END table _DASH_ROWS_NONE
))


def _dash_layer_rows_vars(plot):
    """``{"x": [...], "y": [...]}``: the variables of one layer that
    twoway reads on each axis over the layer's own rows, whether or not
    the layer's other variables are present there (WP-44 AX-19; measured:
    ``scatter y x`` with y missing past row 20 ticks x 0(20)100, ``scatter
    yy x2`` with x2 missing past row 20 ticks y 0(20)100).  Letters before
    ``horizontal`` turns them.  Empty for the layers that draw no variable
    of their own (histogram, kdensity, function, the immediate types,
    contour, a command form's layer) and the fits of :data:`_DASH_ROWS_CC_TYPES`; x only for
    :data:`_DASH_ROWS_X_ONLY`."""
    out = {"x": [], "y": []}
    if not isinstance(plot, dict):
        return out
    t = str(plot.get("type", "") or "").strip().lower()
    if t in _DASH_ROWS_NONE or t in _DASH_ROWS_CC_TYPES:
        return out
    # (The table of the types Stata does not have is the saved page's:
    # a generated app, which holds this function's copy, has none.)
    if (t.startswith("c_") or t == "gmatrix"
            or t in globals().get("_DASH_EXTRA_TYPES", ())):
        # (A type Stata does not have, WP-59, names its own columns for
        # the axes: _dash_extra_hull.)
        # A command form's layer (WP-54) draws the page function's
        # columns; the variables its plot is written on are not drawn.
        # Nor are a matrix's: each is placed in its cells, and the frame
        # is the cells (a variable with missing values stretched the
        # frame to its own values; BUGS.md 11dec2026).
        return out
    for letter in ("x", "y"):
        if letter == "y" and t in _DASH_ROWS_X_ONLY:
            continue
        for k in _DASH_AXIS_VAR_KEYS.get(letter, ()):
            v = plot.get(k)
            for name in (v if isinstance(v, (list, tuple))
                         else str(v or "").split()):
                if name and name not in out[letter]:
                    out[letter].append(str(name))
    return out


#: A zero-width U+2060 WORD JOINER, dropped between the two characters of a
#: MathJax delimiter to break the pair without changing how the text looks.
_DASH_WORD_JOINER = "\u2060"


def _dash_inert_tex(text):
    """Return *text* with every MathJax delimiter pair broken.

    A widget title BokehJS treats as TeX is rendered with ``innerHTML``, not
    ``textContent`` -- ``AbstractSliderView._update_title`` in BokehJS 3.9.0
    does ``this.title_el.innerHTML = process_tex(title)`` when
    ``contains_tex_string(title)`` is true -- and ``process_tex`` copies the
    text around the delimiters through unchanged.  A served page always
    loads MathJax, and a saved page loads it as soon as any model holds a
    TeX pair (``bokeh.embed.bundle._model_requires_mathjax``), so a variable
    label such as ``\\(x\\)<img src=x onerror=...>`` on a range filter put a
    live ``<img>`` into the page.

    BokehJS's ``FindTeX`` and Bokeh's ``contains_tex_string`` both look for
    the literal pairs ``$$``..``$$``, ``\\[``..``\\]`` and ``\\(``..``\\)``.
    Dropping a WORD JOINER after the first character of each ``$$``, ``\\(``,
    ``\\)``, ``\\[`` or ``\\]`` means the pair no longer occurs, so neither
    treats the string as maths, while the reader sees the same glyphs (the
    joiner is zero width).  Idempotent: a second pass finds no unbroken
    delimiter.  This is the right tool only for a sink BokehJS draws as
    text; a Div, which is HTML, is kept out of MathJax with
    ``disable_math`` instead.
    """
    def _wj(m):
        return m.group(0) + _DASH_WORD_JOINER

    s = str(text)
    # A '$' immediately before another '$' -> break the '$$'.  The lookahead
    # keeps overlapping runs ("$$$") from leaving a pair behind.
    s = re.sub(r"\$(?=\$)", _wj, s)
    # A backslash immediately before a TeX bracket -> break the '\(' etc.
    s = re.sub(r"\\(?=[()\[\]])", _wj, s)
    return s


def _dash_build_dp(spec):
    """The decimal mark dash.ado recorded, ``build_options["dp"]``
    (``c(dp)``): ``"comma"`` or ``"period"`` (WP-31 G2).  The formats it
    wrote are already in that mark."""
    bo = spec.get("build_options", {}) if isinstance(spec, dict) else {}
    dp = bo.get("dp", "period") if isinstance(bo, dict) else "period"
    return "comma" if dp == "comma" else "period"


def _dash_cap_auth(inner, state):
    """Gate A with the session cap (WP-30 P1.31a): a Bokeh
    ``AuthProvider`` that first awaits *inner*'s ``get_user_async`` (the
    key check, which refuses with 403), and only then, for Bokeh's document
    page when every slot of *state* is taken, answers 503 itself: status,
    ``Retry-After``, dash's security headers, the constant
    ``_DASH_BUSY_HTML`` and ``tornado.web.Finish``.  A keyless client
    therefore learns nothing of the session count.  One refusal line a
    minute is logged, with no request data.  Any other path to a session
    meets make_document's own check.  Threat: memory exhaustion by open
    sessions.  Fails closed (RuntimeError) when this Bokeh lacks the
    document handler or the hook (A109)."""
    import logging
    import time
    from bokeh.server.auth_provider import AuthProvider
    from tornado.web import Finish
    try:
        from bokeh.server.views.doc_handler import DocHandler
    except ImportError:
        DocHandler = None
    inner_admit = getattr(inner, "get_user_async", None)
    inner_login = getattr(inner, "get_login_url", None)
    if DocHandler is None or not callable(inner_admit) or not callable(
            inner_login):
        raise RuntimeError(
            "dash: this Bokeh (bokeh %s) does not have the document handler "
            "or the AuthProvider hook dash's session cap uses; the server "
            "was not started. Run dash_setup for a verified bokeh."
            % (_dash_bokeh_shown(),))

    async def _admit(handler):
        user = await inner_admit(handler)
        if isinstance(handler, DocHandler) and len(state.open) >= state.cap:
            now = time.monotonic()
            if now - state.refused_said >= 60.0:
                state.refused_said = now
                logging.getLogger("dash.serve").warning(
                    "dash refused a page: %d sessions are open, the most "
                    "this app allows (--max-sessions).", state.cap)
            handler.clear()
            handler.set_status(503)
            handler.set_header("Retry-After", str(_DASH_BUSY_RETRY_S))
            for name, value in _DASH_SECURITY_HEADERS:
                handler.set_header(name, value)
            handler.set_header("Content-Type", "text/html; charset=utf-8")
            raise Finish(_DASH_BUSY_HTML)
        return user

    class _DashCapAuth(AuthProvider):
        @property
        def get_user_async(self):
            return _admit

        @property
        def get_login_url(self):
            return inner_login

    prov = _DashCapAuth()
    if prov.get_user_async is not _admit:
        raise RuntimeError(
            "dash: this Bokeh (bokeh %s) does not use the AuthProvider hook "
            "dash's session cap overrides; the server was not started. Run "
            "dash_setup for a verified bokeh." % (_dash_bokeh_shown(),))
    return prov


def _dash_link_groups(link, graph_names):
    """The link groups ``link()`` makes, in both modes (WP-31 H2l): each
    copy of ``link()`` one group, which dash.ado joins with ``||``
    (``"g1 g2 || g3 g4"``).  A list may carry ``"||"`` items, as the saved
    renderer's word split leaves them.  ``_all`` anywhere is every graph,
    one group (dash.ado takes it alone); a name a group before already
    holds is dropped from the later one, with a note (dash.ado refuses
    it, so only a hand-built spec reaches this); a group left empty is
    dropped.  ``;`` is a blank, as older specs wrote it.

    Returns:
        ``[[name, ...], ...]``, in the order given.
    """
    if isinstance(link, (list, tuple)):
        text = " ".join(str(x) for x in link)
    else:
        text = str(link or "")
    groups = [part.replace(";", " ").split() for part in text.split("||")]
    if any("_all" in g for g in groups):
        return [[n for n in graph_names if n]]
    out, seen = [], set()
    for g in groups:
        kept = []
        for n in g:
            if n in seen:
                _dash_warn_once(
                    ("link-two-groups", n),
                    "dash: link() name '%s' is in more than one link "
                    "group; it stays in the first" % n)
                continue
            seen.add(n)
            kept.append(n)
        if kept:
            out.append(kept)
    return out


def _dash_fxy_size(item, graph_opts, gmargin=None, gsize=None, ref_in=None):
    """fysize(#) and fxsize(#) (WP-31 D5; WP-45 VF-11, GW-20, D-45-04.c):
    twoway keeps the graph's size and draws the plot -- the plot region
    and its axes, a by() graph's array -- in # percent of the scheme's
    reference side, centred (measured, sizing_truth.json fxsize_50/
    fysize_50 under s2color's 4 in, figure_geometry_truth.json G_fx50/
    G_fy50 and G_fx50_by/G_fy50_by under stcolor's 4.5: the 7.5 x 4.5
    graph kept; :func:`_dash_by_fxy_px`).  On a figure the rest of its
    nominal box (``fig._dash_nominal_px``) less that box is added to the
    two borders, half on each side, and the figure's follow (part
    ``"fxy"``) keeps it at every drawn size.  On a by() graph's grid the
    array is that wide, centred (fxsize: a CSS share of what the graph
    region's margin *gmargin* leaves of the *gsize* graph, so it scales
    with the drawn width), or that tall (fysize, the fit hook's target
    height); its nominal px are kept on the grid as ``_dash_fx_px`` and
    ``_dash_fy_px``.  *ref_in* defaults to the item's own reference
    side.  A value of 0 or less, or 100 and over, changes nothing.  Once
    per item."""
    if item is None or getattr(item, "_dash_fxy_done", False):
        return
    item._dash_fxy_done = True
    ref = ref_in if ref_in is not None else OptionTranslator.size_ref_of(item)
    px = _dash_by_fxy_px(graph_opts, ref)
    fxp, fyp = px["fx_px"], px["fy_px"]
    if fxp is None and fyp is None:
        return
    nominal = getattr(item, "_dash_nominal_px", None)
    if nominal is None:
        # A by() graph's grid: the array narrowed or shortened.
        if fxp is not None:
            item._dash_fx_px = fxp
            try:
                cw = float((gsize or (7.5, 4.5))[0]) * 96.0
            except (TypeError, ValueError, IndexError):
                cw = 720.0
            if gmargin:
                cw *= 1.0 - (gmargin[0] + gmargin[1]) / 100.0
            share = min(100.0, fxp / cw * 100.0) if cw > 0 else 100.0
            item.styles = {**dict(item.styles or {}),
                           "width": "%.4g%%" % share,
                           "margin-left": "auto", "margin-right": "auto"}
        if fyp is not None:
            item._dash_fy_px = fyp
        return
    w, h = nominal
    b = getattr(item, "_dash_frame_est", None) or _dash_frame_borders(item)
    item._dash_frame_est = b
    base = _dash_border_base(item, b)
    ax = max(0.0, (w - fxp) / 2.0) if fxp is not None else 0.0
    ay = max(0.0, (h - fyp) / 2.0) if fyp is not None else 0.0
    # The box holds the axes as drawn: at twoway's unit for the reference
    # side (D66, ref / 4 at the nominal width), so each estimated border
    # grows by that much beside the box's own slack.
    grow = float(ref) / 4.0 - 1.0
    gx = [base[i] * grow if s_ else 0.0
          for i, s_ in enumerate((fxp, fxp, fyp, fyp))]
    adds = [int(round(v + g)) for v, g in zip((ax, ax, ay, ay), gx)]
    for side, v, a in zip(("left", "right", "top", "bottom"), base, adds):
        setattr(item, "min_border_" + side, int(round(v + a)))
    fx = _dash_frame_aspect({"aspectratio": (graph_opts or {}).get("fxsize")})
    fy = _dash_frame_aspect({"aspectratio": (graph_opts or {}).get("fysize")})
    _dash_graph_follow(item, "fxy", {"fx": fx if fxp is not None else None,
                                     "fy": fy if fyp is not None else None,
                                     "added": adds, "nw": float(w),
                                     "ref": float(ref),
                                     "base": [float(v) for v in base]})


# ---- Columns a layer's options name, and the mapper's metadata -------------------

#: Plot OPTIONS that name a dataset column the layer's source must carry.
#: The served app carried mlabel() and hover() and nothing else, so
#: `colorvar(foreign)' served drew the scheme colour: _apply_colorvar
#: returns when its column is absent from the source.
#: `wexp' is the weight variable of a `[aweight=price]' clause: dash.ado
#: writes it into the plot's options beside `weight' (the type), and naming
#: it here carries the column into the layer's source in both render modes
#: -- the standalone CDS through _collect_plot_vars, the served one through
#: _dash_layer_source's extra_cols -- so the mappers can read it.
#: mlabvposition() names a variable of per-row clock positions (WP-30
#: P1.24), read by the label applier from the layer's source.
# WP-46 RH-3: a range source drawn as a yx type's
# second bound (dash.ado's recast_hi).
_DASH_OPT_VAR_KEYS = (
    # BEGIN table _DASH_OPT_VAR_KEYS (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "colorvar", "mlabel", "mlabvposition", "wexp", "recast_hi",
    # END table _DASH_OPT_VAR_KEYS
)
_DASH_PLOT_VAR_KEYS = ("yvar", "xvar", "var", "yvar1", "yvar2", "y1var",
                       "x1var", "y2var", "x2var",
                       # WP-31 B4b: a contour layer's z.
                       "zvar")
#: The invisible swatch renderers a discrete colorvar() legend is built from.
_DASH_SWATCH_PREFIX = "_clegend_"


def _dash_mlabel_names(options):
    """``(first, extras)`` from a layer's mlabel() option.

    ``dash.ado`` validates mlabel() as one variable, so from a command it is
    always a single name.  A spec written by hand may carry several; the
    first is the label and the rest are named by ``_apply_mlabel_opts`` so
    that nothing is dropped in silence.  Read here, once, so that the
    column lists, the mappers that rebuild their source and the label
    applier agree on which name that is -- a source built for
    ``"make foreign"`` carried no column of that name, and the label
    applier then found nothing to draw.
    """
    names = str((options or {}).get("mlabel", "") or "").split()
    return (names[0] if names else ""), names[1:]


def _dash_mlabvpos_name(options):
    """The variable a layer's ``mlabvposition()`` names, or ``""``.

    dash.ado refuses two names, an expression and a variable that does not
    exist, as twoway refuses them (WP-30 P1.24), so from a command the
    value is one Stata name.  A spec written by hand may carry anything;
    only a value ``_dash_is_stata_name`` accepts becomes a column name, so
    no other text reaches a source or a Bokeh field.
    """
    v = (options or {}).get("mlabvposition", "")
    if not isinstance(v, str):
        return ""
    v = v.strip()
    return v if _dash_is_stata_name(v) else ""


def _dash_option_columns(options, columns=None):
    """The columns a layer's options name -- colorvar(), mlabel(),
    mlabvposition() (one Stata name, else none) and the weight -- in
    ``_DASH_OPT_VAR_KEYS`` order, de-duplicated, restricted to *columns*
    when one is given."""
    out = []
    for key in _DASH_OPT_VAR_KEYS:
        if key == "mlabel":
            v = _dash_mlabel_names(options)[0]
        elif key == "mlabvposition":
            v = _dash_mlabvpos_name(options)
        else:
            v = str((options or {}).get(key, "") or "").strip()
        if not v or v in out:
            continue
        if columns is not None and v not in columns:
            continue
        out.append(v)
    # A command form's layer (WP-54): the variables its page function
    # reads beside the plot's own (a weight, a bandwidth's), listed by
    # its member under "also".
    cm = (options or {}).get("cm")
    if isinstance(cm, dict):
        for v in str(cm.get("also", "") or "").split():
            if v not in out and _dash_is_stata_name(v) and (
                    columns is None or v in columns):
                out.append(v)
    return out


def _dash_pcycle(graph_opts):
    """pcycle(#) of *graph_opts* as the number of p styles before p1
    recurs (twowaygraph_g.class:474, ``mod(serid - 1, pcycle) + 1``), at
    most the scheme's 15; None when not given (WP-31 C8b).  A fraction is
    returned as it is (WP-31 C8d): twoway draws one when every series'
    number mod(serid - 1, #) + 1 is whole, which dash.ado has checked
    (_dash_pcycle_bad), pcycle(0.5) drawing every series in p1
    (pcycle_fraction_truth.json)."""
    raw = str((graph_opts or {}).get("pcycle", "") or "").strip()[:64]
    try:
        f = float(raw)
    except ValueError:
        return None
    if not math.isfinite(f) or f <= 0:
        return None
    if f == int(f):
        v = int(f)
        return min(v, 15) if v >= 1 else None
    return f


def _dash_value_labels_for(var, value_labels, value_label_names):
    """The value labels of *var*, ``{code: text}``, or ``{}`` (TR-14.6,
    WP-28 S14 -- the one copy of the lookup ``GlyphMapper._mlabel_value_labels``
    and four other sites each wrote for themselves).

    Looked up by the label set's name first -- *value_label_names* maps
    the variable to it -- and then by the variable's own name, which is
    how real jsonio keys *value_labels* (measured: ``jsonio out ...
    metaprint(vallabs labelnames)`` writes ``{"r": {"0": "Zero"}}`` for a
    variable ``r`` carrying the label set ``rl``).

    Args:
        var: The variable's name, or ``""``/``None``.
        value_labels: ``{labelset: {code: text}}``, or keyed by the
            variable's own name, as real jsonio writes it; any non-dict
            (including ``None``) is read as empty.
        value_label_names: ``{varname: labelset}``; any non-dict read as
            empty.

    Returns:
        A dict, possibly empty; never anything else.
    """
    if not var:
        return {}
    value_labels = value_labels if isinstance(value_labels, dict) else {}
    value_label_names = (value_label_names
                         if isinstance(value_label_names, dict) else {})
    labelset = value_label_names.get(var, "")
    vlabels = value_labels.get(labelset, {}) if labelset else {}
    if not vlabels:
        vlabels = value_labels.get(var, {})
    return vlabels if isinstance(vlabels, dict) else {}


def _dash_var_label(var_labels, name, default=""):
    """The text twoway draws for variable *name*: its label when the label
    is not ``""``, otherwise the name (WP-29 P0.3).

    Measured in Stata 19 by SVG export (test/fixtures/unlabelled_truth.json,
    scripts/extract_unlabelled_truth.do): an unlabelled variable -- which
    Stata's exporter writes with the label ``""`` -- is drawn by its name as
    axis title, legend key and colour-key title.  A label of blanks is NOT
    empty and is drawn as given (E.svg), so the label is never stripped.

    Total: *default* when *name* is ``None`` or ``""``; ``str(name)`` for a
    name that is not text; the name when *var_labels* is not a mapping or
    holds a non-text label.  It raises nothing.

    Security: the result goes only to sinks that already carry arbitrary
    label text (canvas axis titles and keys, BokehJS tooltip text nodes);
    a name replacing an empty label adds no new sink.
    """
    if name is None or name == "":
        return default
    if not isinstance(name, str):
        return str(name)
    lab = (var_labels if isinstance(var_labels, dict) else {}).get(name)
    if isinstance(lab, str) and lab != "":
        return lab
    return name


def _dash_is_swatch(renderer):
    """Is *renderer* one of a discrete colorvar() legend's invisible swatches?
    They are on the figure so the Legend can show a colour; they are not a
    series key and not a source to refresh or redraw on a filter move."""
    return str(getattr(renderer, "name", "") or "").startswith(
        _DASH_SWATCH_PREFIX)


def _dash_so_stage(stage, star, rows):
    """Rows ``(full, minimum, kind[, check])`` as table rows of *stage*."""
    return tuple((r[0], r[1], stage, r[2], star, r[3] if len(r) > 3 else "")
                 for r in rows)

#: twoway's real and integer literals, fullmatched on the stripped argument
#: (float() would take 1_0, inf and nan).
_DASH_SUBOPT_REAL_RE = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")


def _dash_ring_of_tag(tag):
    """The ring a ``ring=<r>`` tag holds, or None."""
    t = str(tag)
    if not t.startswith("ring="):
        return None
    try:
        v = float(t[5:])
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def _dash_outline_border(fig):
    """*fig*'s ``min_border``: no border of Bokeh's own (WP-45 GW-6; its
    5 px minimum put the plot region 5 px further in than twoway's on a
    side with no axis text), but the room the plot region's outline
    needs.  Bokeh centres the outline on the frame's edge, so its outer
    half lies on the border, and the canvas ends at the frame on a side
    with no axis or title: the outline's width in whole px at the 4-inch
    model (1 px for a scheme's thin line), which holds that half up to
    about 2.6 x the drawn width scale (D66); 0 with no outline.  A side
    already set (graphregion(margin()), outergap(): additions to the base)
    gains the same room, so it stays the base plus its addition.  Run once
    the figure's regions are drawn, before scale()."""
    w = getattr(fig, "outline_line_width", None)
    if fig.outline_line_color is None or isinstance(w, bool) \
            or not isinstance(w, (int, float)) or not math.isfinite(w):
        new = 0
    else:
        new = int(math.ceil(max(0.0, float(w))))
    old = fig.min_border if isinstance(fig.min_border, int) else 0
    for side in ("left", "right", "top", "bottom"):
        cur = getattr(fig, "min_border_" + side, None)
        if isinstance(cur, (int, float)) and not isinstance(cur, bool):
            setattr(fig, "min_border_" + side,
                    max(0, int(round(cur + new - old))))
    fig.min_border = new


def _dash_pad_sides(m):
    """*m*'s padding as ``{left, right, top, bottom}`` numbers, read as
    BokehJS reads it (``resolve.padding``: a number every side, a pair x
    and y, four in that order, or a dict)."""
    p = getattr(m, "padding", 0)
    names = ("left", "right", "top", "bottom")
    if isinstance(p, dict):
        if "x" in p or "y" in p:
            x, y = float(p.get("x") or 0), float(p.get("y") or 0)
            return {"left": x, "right": x, "top": y, "bottom": y}
        return {k: float(p.get(k) or 0) for k in names}
    if isinstance(p, (tuple, list)):
        v = [float(x or 0) for x in p]
        if len(v) == 2:
            return {"left": v[0], "right": v[0], "top": v[1], "bottom": v[1]}
        v = (v + [0.0] * 4)[:4]
        return dict(zip(names, v))
    return dict.fromkeys(names, float(p or 0))


def _dash_band_note_room(fig):
    """Give back the row of an in-band note (S3 batch 5).

    twoway's band holds economist's title and its note side by side: the
    plot region starts 220.23 of 1584 down under title("T") note("The
    note") and under title("T") alone (economist_truth.json N_note_pr,
    N_title_pr).  BokehJS gives the note's Label (tag ``dash_band_note``,
    :func:`_dash_text_annotations`' in-band branch) a row of the above
    panel of its own (SideLayout; the centre is clipped to the frame,
    D69), which made the band the box's height deeper.  The row just
    outside the note's -- the next one out with a size: a subtitle
    between, else the figure's title -- now gives that row back: its
    padding's top grows by the note's row and its standoff falls by twice
    that, so its row is that much shorter and its text stays where it was
    (BokehJS starts a Title's text its padding's top and half its
    standoff into its row, whatever its vertical_align).  The note's row
    is its lines at the font's line box (:data:`_DASH_TITLE_LINE_EXCESS`)
    plus its padding, in the model's 4-inch px.  A boxed row (a fill or a
    frame, whose padding is drawn) or one whose box a script fits keeps
    the deeper band, and so does a by() graph, whose panels take a label
    strip between the note's row and the title's after this runs on the
    saved page (twoway's by() band is not measured).  Run once, after
    :func:`_dash_title_standoffs` set the rows' standoffs and before
    scale()."""
    from bokeh.models import Label, Legend, Title
    T = OptionTranslator
    if fig is None or getattr(fig, "_dash_by_graph", False):
        return
    above = list(getattr(fig, "above", None) or ())
    for i, lab in enumerate(above):
        tags = [str(t) for t in (getattr(lab, "tags", None) or ())]
        if not isinstance(lab, Label) or "dash_band_note" not in tags \
                or getattr(lab, "_dash_band_room", False):
            continue
        pt = T.css_to_pt(lab.text_font_size)
        text = str(lab.text or "")
        if pt is None or not text.strip() or not lab.visible:
            continue
        outer = None
        rest = above[i + 1:]
        if (getattr(fig, "title_location", None) or "above") == "above":
            rest = rest + [getattr(fig, "title", None)]
        for m in rest:
            if m is None or not getattr(m, "visible", True) \
                    or (isinstance(m, Legend) and not m.items) \
                    or (isinstance(m, (Title, Label))
                        and not str(m.text or "").strip()):
                continue
            outer = m
            break
        if not isinstance(outer, Title) \
                or getattr(outer, "_dash_box_fit", False) \
                or outer.background_fill_color is not None \
                or (outer.border_line_color is not None
                    and float(outer.border_line_alpha or 0) > 0):
            continue
        n = text.count("\n") + 1
        lh = float(lab.text_line_height or 1.2)
        lp = _dash_pad_sides(lab)
        row = int(round(pt * T.PX_PER_PT * (1.0 + _DASH_TITLE_LINE_EXCESS)
                        * (n + (lh - 1.0) * (n - 1))
                        + lp["top"] + lp["bottom"]))
        pad = {k: int(round(v)) for k, v in _dash_pad_sides(outer).items()}
        so = outer.standoff if isinstance(outer.standoff, (int, float)) \
            else 10
        opt = T.css_to_pt(outer.text_font_size) or 0.0
        on = str(outer.text or "").count("\n") + 1
        olh = float(outer.text_line_height or 1.2)
        # No more than the outer row holds: a note taller than it makes
        # the band the note's, never a row of less than nothing.
        own = (opt * T.PX_PER_PT * (1.0 + _DASH_TITLE_LINE_EXCESS)
               * (on + (olh - 1.0) * (on - 1))
               + pad["top"] + pad["bottom"] + float(so))
        give = max(0, min(row, int(math.floor(own))))
        pad["top"] += give
        outer.padding = pad
        outer.standoff = int(round(float(so) - 2 * give))
        lab._dash_band_room = True


def _dash_refs(root, _names={}):  # noqa: B006 (the class cache, see below)
    """The models *root* reaches, as ``root.references()`` finds them, for
    the hooks that look models up and change nothing they did not make.

    ``references()`` reads every property that can hold a model, and a
    default not yet built is built to be read: on a page that was about a
    third of a render, three such walks a page.  This reads only values
    already there (set, or a default already built) through the same
    properties (``properties_with_refs``), and the lists, dicts and
    dataclasses (a colour field's transform) inside them, so a default no
    one has built is not reached; nothing dash marks or tags is one.  On
    every parity corpus page the two found the same models (02nov2026),
    about seven times faster.  A hook that changes what it finds, such as
    the scale pass, keeps ``references()``.  *_names* (a model class ->
    its properties that can hold a model) is the function's own cache, a
    default argument, so the served app's copy carries it.  Never passed."""
    import dataclasses as _dc
    from bokeh.model import Model
    seen = {}
    stack = [root]
    while stack:
        v = stack.pop()
        if isinstance(v, Model):
            if v.id in seen:
                continue
            seen[v.id] = v
            cls = type(v)
            names = _names.get(cls)
            if names is None:
                names = _names[cls] = tuple(cls.properties_with_refs())
            pv, uv = v._property_values, v._unstable_default_values
            for n in names:
                if n in pv:
                    stack.append(pv[n])
                elif n in uv:
                    stack.append(uv[n])
        elif isinstance(v, (list, tuple)):
            stack.extend(v)
        elif isinstance(v, dict):
            stack.extend(v.values())
            stack.extend(v.keys())
        elif _dc.is_dataclass(v) and not isinstance(v, type):
            stack.extend(getattr(v, f.name) for f in _dc.fields(v))
    return set(seen.values())


def _dash_made_order(model):
    """A sort key that puts models in the order they were made: Bokeh
    numbers its ids as it makes them (``p1001``, ``p1002``, ...).  A set of
    models is walked in the order of the addresses Python gave them, which
    differs from one run to the next, so a list written into the page from
    such a walk (``_dash_refs``, ``references()``, ``select()``) is sorted
    by this first (BUGS.md "A page lists some of its models in an order
    that differs from one run to the next").  An id of another form sorts
    after the numbered ones, by its text."""
    i = str(getattr(model, "id", ""))
    if len(i) > 1 and i[1:].isdigit():
        return (0, int(i[1:]), "")
    return (1, 0, i)


def _dash_graph_margin_pct(graph_opts, scheme, sides=None):
    """The scheme's graph margin (``margin graph``, WP-45 GW-6) as
    ``[left, right, bottom, top]`` percentages of the graph's width: each
    side's relative units times min(W, H) / W
    (:func:`_dash_short_side_share`), so a CSS padding holds it at every
    drawn width, as twoway's margin is a share of the smaller side.
    *sides*, when given, are the relative units of a graph whose margin
    is another key's (a pie's ``margin piegraph``, WP-53 PE-2)."""
    if _dash_by_is_combine((graph_opts or {}).get("by")):
        # by(, style(combine)): graph combine's own inset is the whole
        # margin (_DASH_BY_COMBINE_INSET_RS, measured from the graph's
        # edge), set on the array by _dash_by_array_styles.
        return [0.0, 0.0, 0.0, 0.0]
    sch = scheme if scheme is not None else SchemeParser.fallback()
    try:
        sides = [float(v) for v in (sides or sch.graph_margin_sides)]
    except Exception:  # noqa: BLE001 -- the shipped default, medium
        sides = [3.5] * 4
    k = _dash_short_side_share(graph_opts, sch)
    return [max(0.0, min(40.0, v * k)) for v in sides]


def _dash_short_side_share(graph_opts, scheme):
    """min(W, H) / W of a graph (D39 D-37.a): its xsize() and ysize() when
    each is a positive number, else the scheme's graphsize for that side;
    1 when neither gives a size."""
    go = graph_opts or {}

    def _size(key, dflt):
        try:
            v = float(str(go.get(key, "") or "").strip())
        except ValueError:
            v = None
        if v is not None and math.isfinite(v) and v > 0:
            return v
        try:
            d = float(dflt)
        except (TypeError, ValueError):
            return None
        return d if math.isfinite(d) and d > 0 else None
    w = _size("xsize", getattr(scheme, "graphsize_x", None))
    h = _size("ysize", getattr(scheme, "graphsize_y", None))
    if not w or not h:
        return 1.0
    return min(1.0, h / w)


def _dash_refline_copies(raw):
    """``[(positions_text, [sub-option text, ...]), ...]``: the copies of
    one xline()/yline() value (WP-30 P1.21a).

    dash.ado joins the copies of a repeated option with ``", "``; a
    top-level-comma segment whose first non-blank character is a digit,
    ``+``, ``-``, ``.`` or ``(`` starts a copy -- ``10(5)40`` as well as
    ``20`` -- and the first segment always does.  Any other segment holds
    sub-options of the copy before it."""
    out = []
    for i, seg in enumerate(_dash_by_tokens_commas(str(raw))):
        t = seg.strip()
        if i == 0 or (t and (t[0].isdigit() or t[0] in "+-.(")):
            out.append((t, []))
        elif t:
            out[-1][1].append(t)
    return out
# G5 (WP-28): every renderer name check calls _dash_is_stata_name (1183)
# instead of the ASCII-only regex that used to live here; deleted, with
# its served constants entry, so a Unicode variable name now works in
# filter(), by(), hover(), exclude() and colorvar() as it does in Stata.


def _dash_display(text, limit=80):
    """User text as a warning may echo it: printable characters only, and
    not more than *limit* of them."""
    s = "".join(ch if ch.isprintable() else "?" for ch in str(text))
    return s if len(s) <= limit else s[:limit - 3] + "..."


def _dash_placement_map(layout_opt, valid_names=None):
    """Parse Stata's ``layout(name:row,col ...)`` form to zero-based cells.

    Both the 1-based form ``dash.sthlp`` documents and the 0-based form
    ``dash.ado``'s regex actually admits are accepted, and normalised here.
    A spec is read as 1-based only when no index is 0, since the two are
    otherwise indistinguishable.

    The generated server app had its own parser that required every index to
    be at least 1, so ``layout(g1:0,0 g2:0,1)`` placed both graphs when the
    dashboard was saved and was discarded without a word when it was served
    -- one spec with two meanings.

    Args:
        layout_opt:  The raw ``layout()`` string.
        valid_names: Names that may be placed; others are ignored.  ``None``
                     accepts any name.

    Returns:
        ``{name: (row, col)}``, zero-based; empty when the string is not a
        placement spec.
    """
    if not layout_opt:
        return {}
    # ASCII digits, names and blanks only (re.ASCII), as _dash_layout_cells
    # measures them: a full-width digit or an ideographic space read here
    # and not there was a grid the cell limit never saw.
    pairs = re.findall(r"([A-Za-z_]\w*)\s*:\s*(\d+)\s*,\s*(\d+)",
                       layout_opt.strip(_DASH_ASCII_BLANKS), re.ASCII)
    if not pairs:
        return {}
    # Anything else in the string means this is not a placement spec.
    leftover = re.sub(r"[A-Za-z_]\w*\s*:\s*\d+\s*,\s*\d+", "",
                      layout_opt, flags=re.ASCII).strip(_DASH_ASCII_BLANKS)
    if leftover:
        return {}
    raw = {name: (int(r), int(c)) for name, r, c in pairs
           if valid_names is None or name in valid_names}
    if not raw:
        return {}
    one_based = all(r > 0 and c > 0 for r, c in raw.values())
    if one_based:
        return {n: (r - 1, c - 1) for n, (r, c) in raw.items()}
    return raw


def _dash_bar_span(xs, ys, mode):
    """``(centres, widths)`` of bartype(spanning) or bartype(obs) bars over
    rows *xs*, *ys* in their order (WP-47 basic:PT-11): the page's
    ``dash_bar_span``.  spanning (noted_drawn_truth.json BT01, BT03-BT05,
    BT12): each row's bar runs from its x to the next row's x, in the rows'
    order, unsorted; the last row, a row whose x or y is missing, and one
    whose next row's x is missing draw none (NaN).  A row missing both x
    and y is no row (twoway's serset leaves it out).  obs (BT13): every bar
    is centred on its x and (max - min) / (n - 1) wide over the n rows with
    x and y; one row draws none.  Python leaves the rows missing both out,
    as the build writes the page's own rows."""
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    ids = [float(i) for i in range(len(xs))
           if not (np.isnan(xs[i]) and np.isnan(ys[i]))]
    sel = [int(i) for i in ids]
    nd = _dash_js("dash_bar_span", {"r": [float(i) for i in range(len(xs))]},
                  {"ids": ids, "xs": xs[sel], "ys": ys[sel], "mode": mode,
                   "c": "c", "w": "w"}, "r", set(ids), arrays="numpy")
    return (np.asarray(nd["c"], dtype=float), np.asarray(nd["w"], dtype=float))


def _dash_kde_omit_keep(options, n, rows):
    """How many of kdensity's *n* grid points omitanymiss draws: the first
    min(*n*, *rows*), *rows* the data's observations; None without
    omitanymiss or when it keeps them all (WP-47 basic:PT-11;
    noted_drawn_truth.json KD01-KD04)."""
    if str((options or {}).get("omit", "") or "").strip() != "omitanymiss":
        return None
    try:
        n, rows = int(n), int(rows)
    except (TypeError, ValueError):
        return None
    if rows < 1 or rows >= n:
        return None
    return rows


def _dash_spec_value(v):
    """The constant of a Bokeh property value *v* -- the number or string
    itself, or a ``value()`` spec's with no transform -- else None (a
    field, an expression, a transform)."""
    if isinstance(v, dict):
        if set(v) - {"value", "units"}:
            return None
        return v.get("value")
    if any(getattr(v, a, None) is not None for a in ("field", "expr")):
        return None
    if type(v).__name__ == "Value":
        t = getattr(v, "transform", None)
        if t is not None and type(t).__name__ != "UnspecifiedType" and \
                repr(t) != "Unspecified":
            return None
        return getattr(v, "value", None)
    return v


def _dash_table_vars(graph):
    """The variables a graph's data table lists, in order (WP-31 H2t): the
    by() variables, then every layer's plotted variables in tooltip order
    (:func:`_dash_hover_layer_vars`; a scatterplot matrix's are all of its
    variables, its plot's ``vars``), then the hover() variables, each
    once; a name that is no Stata name (a hand-built spec's other text) is
    dropped."""
    g = graph if isinstance(graph, dict) else {}
    go = g.get("graph_options") or {}
    out = []
    by_raw = str(go.get("by", "") or "").strip()
    if by_raw:
        out += _dash_parse_by(by_raw, warn=False)[0].split()
    for p in g.get("plots") or []:
        if isinstance(p, dict):
            out += _dash_hover_layer_vars(p)
            if p.get("type") == "gmatrix":
                out += str(p.get("vars", "") or "").split()
    out += str(go.get("hover", "") or "").split()
    return [v for v in dict.fromkeys(out) if _dash_is_stata_name(v)]

#: WP-35 DT-19: the prefixes dash.ado names its working columns with --
#: ``__dash``, or ``__dsh<k>_`` when a variable of the data (or, on a
#: build, a value-label set) starts with ``__dash`` (_dash_reserved_prefix).
_DASH_PREFIX_RE = re.compile(r"(?:__dash|__dsh[1-9][0-9]{0,5}_)\Z")


def _dash_prefix_of(spec):
    """The working-column prefix *spec* names (WP-35 DT-19).

    dash.ado writes the top-level ``"_dash_prefix"``: ``__dash``, or
    ``__dsh<k>_`` when the data hold a variable named with ``__dash``, so
    that no column dash makes is a name the data hold.  Absent (a spec of
    an older dash, or one written by hand) it is ``__dash``.

    Raises:
        ValueError: A prefix dash.ado would not write.
    """
    p = spec.get("_dash_prefix", "") if isinstance(spec, dict) else ""
    if p in (None, ""):
        return _DASH_RP_DEFAULT
    if not isinstance(p, str) or not _DASH_PREFIX_RE.match(p):
        raise ValueError(
            "dash: the spec's _dash_prefix is not one dash writes.")
    return p


def _dash_module_for(spec):
    """The renderer module whose column names follow *spec*'s prefix
    (WP-35 DT-19).

    This module under the default prefix (or its own); else a copy of it
    run with ``_DASH_RP_SEED`` set to the prefix, so every column a
    renderer makes -- the row identity, the marker-label, jitter, alias,
    missing-code, table and colour-bin columns -- is formed from it.  A
    copy is made once per prefix and file version and never changed; the
    error classes are this module's, so a caller catches either.

    Raises:
        ValueError: A prefix dash.ado would not write.
    """
    import sys as _sys
    import types as _types

    p = _dash_prefix_of(spec)
    me = _sys.modules[__name__]
    if p == _DASH_RP:
        return me
    base = globals().get("_DASH_RP_BASE") or me
    if p == _DASH_RP_DEFAULT:
        return base
    if base is not me:
        return base._dash_module_for(spec)
    path = os.path.abspath(__file__)
    # this file and its parts (ARCH-7): the copy runs them all
    stamp = _dash_render_stamp()
    # One copy per prefix and file version, kept by the module it copies
    # (each run of the file as a script is a module of its own, whose
    # classes the copy shares).
    copies = globals().setdefault("_DASH_RP_COPIES", {})
    mod = copies.get(p)
    if mod is not None and getattr(mod, "_DASH_RP_STAMP", None) == stamp:
        return mod
    with open(path, "rb") as fh:
        code = compile(fh.read(), path, "exec", dont_inherit=True)
    name = "_dash_render_rp_%s_%x" % (p.strip("_"), id(base))
    mod = _types.ModuleType(name)
    mod.__dict__.update(__file__=path, _DASH_RP_SEED=p,
                        _DASH_RP_STAMP=stamp, _DASH_RP_BASE=base)
    _sys.modules[name] = mod
    try:
        exec(code, mod.__dict__)
    except BaseException:
        _sys.modules.pop(name, None)
        raise
    copies[p] = mod
    for nm in ("DashLimitError", "DashSpecError", "DashScriptPolicyError",
               "_DashUnsafePath", "_DashServeInterrupted"):
        if nm in base.__dict__:
            setattr(mod, nm, base.__dict__[nm])
    return mod


def _dash_own_prefix(spec):
    """Refuse *spec* unless its prefix is this module's (WP-35 DT-19): a
    renderer names its own columns from ``_DASH_RP``, so a spec of another
    prefix rendered here could meet a user column of one name.

    Raises:
        ValueError: The prefix is not one dash writes, or not this
            module's.
    """
    p = _dash_prefix_of(spec)
    if p != _DASH_RP:
        raise ValueError(
            "dash: the spec's _dash_prefix %s is not this renderer's (%s)."
            % (p, _DASH_RP))


def _dash_class_for(cls, spec_path):
    """The class of *cls*'s name in the module *spec_path*'s prefix asks
    for (``_dash_module_for``), or None when it is *cls*'s own module or the
    spec cannot be read here (the class's ``__init__`` then reads it, and
    refuses it as before)."""
    try:
        with open(spec_path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, TypeError, ValueError):
        return None
    if '"_dash_prefix"' not in text:
        return None
    try:
        spec = json.loads(text)
        mod = _dash_module_for(spec)
    except ValueError:
        return None
    alt = getattr(mod, cls.__name__, None)
    if alt is None or alt is cls or mod.__dict__ is globals():
        return None
    return alt


def _dash_col_name_re(spec, letter, digits):
    """The whole name of one family of dash's working columns under
    *spec*'s prefix: ``<prefix><letter><k>``, k of 1 to digits+1 digits
    not led by 0 (WP-35 DT-19)."""
    return re.compile(re.escape(_dash_prefix_of(spec)) + letter
                      + r"[1-9][0-9]{0,%d}\Z" % int(digits))


def _dash_frame_cols_named(spec):
    """The split columns *spec* maps, ``{graph: {var: {"col", "frame"}}}``
    (WP-33 33-07, DECISIONS A-23).

    dash.ado writes ``build_options.frame_cols`` when graphs of two frames
    share a variable the frames hold with another storage kind, display
    format, value label or variable label: the later frame's copy travels
    in a column ``__dashm<k>`` of its own, and each of that frame's graphs
    reads it under the variable's name.  Validated as ``ts_cols`` is: absent
    or ``{}`` gives ``{}``.

    Raises:
        ValueError: An entry dash.ado would not write.
    """
    bo = (spec or {}).get("build_options") if isinstance(spec, dict) else None
    raw = bo.get("frame_cols") if isinstance(bo, dict) else None
    if raw in (None, {}):
        return {}
    bad = ValueError("dash: the spec's frame_cols entry is not one dash writes.")
    if not isinstance(raw, dict):
        raise bad
    # WP-35 DT-19: a split column is <prefix>m<k> under the spec's prefix.
    _fcre = _dash_col_name_re(spec, "m", 3)
    out = {}
    for g, ent in raw.items():
        if not isinstance(g, str) or not isinstance(ent, dict):
            raise bad
        one = {}
        for v, c in ent.items():
            if not isinstance(v, str) or not _dash_is_stata_name(v):
                raise bad
            if not isinstance(c, dict) or set(c) != {"col", "frame"}:
                raise bad
            col, fr = c.get("col"), c.get("frame")
            if not isinstance(col, str) or not _fcre.match(col):
                raise bad
            if not isinstance(fr, str) or not _dash_is_stata_name(fr):
                raise bad
            one[v] = {"col": col, "frame": fr}
        out[g] = one
    return out


def _dash_area_ring(xs, y1s, y2s, breaks=None, drop=True):
    """An area's whole outline as one ring of vertices (WP-34 PIC-1,
    DECISIONS A-6): twoway strokes the polygon it fills, so each run of
    drawn rows is the run's tops (*y2s*) in order, then with *drop* the
    base (*y1s*) at its last row's x and at its first's (D80 batch 12:
    twoway draws the base from the last x to the first, rows sorted or
    not, outline_path_truth.json A00-A07), then its first top again;
    without *drop* (nodropbase) the tops and then the first top, the
    closing chord.  A
    run is a maximal sequence of rows whose x and top (and with *drop* its
    base) are finite and that *breaks* does not mark (map_area's zero-height
    gap vertices); runs are separated by one (nan, nan) vertex.  Returns two
    float arrays.  Pure, O(n); the twin of _DASH_AREA_RING_JS."""
    x = _dash_float_values(xs)
    t = _dash_float_values(y2s)
    b = _dash_float_values(y1s) if drop else None
    n = min(len(x), len(t), len(b) if drop else len(t))
    brk = (np.zeros(n, dtype=bool) if breaks is None
           else np.asarray(list(breaks)[:n], dtype=bool))
    ok = np.isfinite(x[:n]) & np.isfinite(t[:n]) & ~brk
    if drop:
        ok &= np.isfinite(b[:n])
    ox, oy = [], []
    i = 0
    while i < n:
        if not ok[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and ok[j + 1]:
            j += 1
        if ox:
            ox.append(np.nan)
            oy.append(np.nan)
        ox.extend(x[i:j + 1])
        oy.extend(t[i:j + 1])
        if drop:
            # One row: its base once, the drop and back.
            ox.extend((x[j], x[i]) if j > i else (x[i],))
            oy.extend((b[j], b[i]) if j > i else (b[i],))
        ox.append(x[i])
        oy.append(t[i])
        i = j + 1
    return np.asarray(ox, dtype=float), np.asarray(oy, dtype=float)


def _dash_total_spec(g):
    """The graph *g* as its by(, total) Total panel draws it.

    twoway evaluates a by() graph's qualifiers with the data sorted on the
    by() variables, and its Total panel's in the data's own order
    (bygraph_g.class; measured 24sep2026, test_qualifier_in_stata.cscript
    QS-16..).  dash.ado writes, on each object whose qualifier can depend
    on that order, "qual_col" for the groups and "qual_col_total" for the
    Total panel.  This is a copy of *g* whose graph and plots carry their
    "qual_col_total" as "qual_col"; *g* itself when none carries one.
    Both render modes call it; the served app copies it by source.
    """
    if not isinstance(g, dict):
        return g
    plots = g.get("plots") or []
    objs = [g] + [p for p in plots if isinstance(p, dict)]
    if not any(o.get("qual_col_total") for o in objs):
        return g

    def _swap(o):
        o2 = dict(o)
        t = o2.pop("qual_col_total", "")
        if t:
            o2["qual_col"] = t
        return o2

    out = _swap(g)
    out["plots"] = [_swap(p) if isinstance(p, dict) else p for p in plots]
    return out


# ---------------------------------------------------------------------------
# What a page holds (WP-29 P0.11)
#
# A saved page used to embed every observation of each drawn variable,
# the rows if and in exclude included, and a served link() group sent every
# row of its shared source (GAPS2 I2; twoway keeps only the rows each
# layer's qualifier selects).  A page now holds a cell (observation x
# variable) only when some consumer of the page reads that variable on that
# observation: a layer on its graph's and its own rows (by(, total)'s Total
# rows included), a card the page recomputes, a filter on the rows of the
# graphs, link group and cards it applies to, and with csv the download.
# _dash_embed_plan decides it, once per render and per served document, in
# both modes; whole-data rules (lowess adjust, lpoly's grid, by() panels,
# card first values) keep reading the whole frame.
# ---------------------------------------------------------------------------

def _dash_embed_rows_of(obj, frame, masks):
    """The rows of *frame* an object's qualifier selects, as a boolean
    Series indexed like *frame* (WP-29 P0.11): its qualifier column's mask
    (_dash_qual_mask; an unknown column raises ValueError), else its
    if_expr/in_expr text through _dash_qualified_frame -- the one
    translator, its whitelist and no eval -- quietly, since the renderer
    that draws the object names a qualifier it cannot apply; every row
    when it has neither, or when *obj* is not a dict."""
    idx = frame.index
    if not isinstance(obj, dict):
        return pd.Series(True, index=idx)
    q = _dash_qual_mask(obj, masks)
    if q is not None:
        return q.reindex(idx, fill_value=False).astype(bool)
    _if = str(obj.get("if_expr", "") or "").strip()
    _in = str(obj.get("in_expr", "") or "").strip()
    if not _if and not _in:
        return pd.Series(True, index=idx)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        sel = _dash_qualified_frame(frame, _if, _in, copy=False)
    return pd.Series(idx.isin(sel.index), index=idx)


def _dash_embed_plan(spec, frame, masks, link_names, filters, csv=False):
    """Which cells of *frame* a page holds (WP-29 P0.11): the one rule both
    render modes run.

    Returns ``{"rows", "need", "graph_rows", "link_rows", "filter_rows"}``,
    every Series boolean and indexed like *frame*: ``need[column]`` the
    rows that column is read on -- a non-literal layer's plot, option,
    hover() and by() columns on its graph's and its own rows (by(,
    total)'s Total rows ORed in); a brush card's variable on every
    source's rows; a filter's variable on its reach; a filter-mode card's
    variable on its own rows when a filter reaches it -- every row of every
    column under *csv*, which moves no other row set; ``graph_rows`` per
    graph name the rows its layers draw; ``link_rows`` the link group's;
    ``filter_rows`` one entry per entry of *filters* (already parsed, with
    ``varname`` or ``var``; never re-parsed here), the rows of the graphs,
    link group and cards it applies to; ``rows`` the union of ``need``.

    Raises:
        ValueError: an object names a qualifier column *masks* lacks.
    """
    spec = spec if isinstance(spec, dict) else {}
    idx = frame.index
    need = {str(c): pd.Series(False, index=idx) for c in frame.columns}
    graphs = [g for g in spec.get("graphs", []) or [] if isinstance(g, dict)]
    names = [str((g.get("graph_options") or {}).get("name", "") or "")
             for g in graphs]
    groups = _dash_link_groups(link_names, names)
    linked = {n for g in groups for n in g}
    graph_rows = {}
    for g, name in zip(graphs, names):
        go = g.get("graph_options") or {}
        gq = _dash_embed_rows_of(g, frame, masks)
        if not g.get("qual_col"):
            # The served app reads graph_options' qualifier first: OR its
            # rows in, so the plan never drops a row either mode draws.
            go_if = str(go.get("if_expr", "") or "").strip()
            go_in = str(go.get("in_expr", "") or "").strip()
            if (go_if or go_in) and (
                    go_if != str(g.get("if_expr", "") or "").strip()
                    or go_in != str(g.get("in_expr", "") or "").strip()):
                gq = gq | _dash_embed_rows_of(
                    {"if_expr": go_if, "in_expr": go_in}, frame, masks)
        gt = _dash_total_spec(g)
        gq_t = None
        tplots = []
        if gt is not g:
            gq_t = _dash_embed_rows_of(gt, frame, masks)
            tplots = gt.get("plots") or []
        extra = [h for h in str(go.get("hover", "") or "").split()
                 + _dash_tool_click_var(go) if h in need]
        by_raw = str(go.get("by", "") or "").strip()
        if by_raw:
            extra += [v for v in _dash_parse_by(by_raw, warn=False)[0].split()
                      if v in need]
        if str(go.get("table", "") or "").strip():
            # The data table's text, on the graph's rows (WP-31 H2t).
            extra += [_DASH_TABLE_PREFIX + v for v in _dash_table_vars(g)
                      if _DASH_TABLE_PREFIX + v in need]
        grows = pd.Series(False, index=idx)
        for pi, p in enumerate(g.get("plots") or []):
            if not isinstance(p, dict):
                continue
            if str(p.get("type", "") or "").lower() in _DASH_LITERAL_TYPES:
                continue
            r = gq & _dash_embed_rows_of(p, frame, masks)
            if gq_t is not None and pi < len(tplots):
                r = r | (gq_t & _dash_embed_rows_of(tplots[pi], frame, masks))
            pcols = [str(p.get(k) or "") for k in _DASH_PLOT_VAR_KEYS]
            pcols += _dash_option_columns(p.get("options") or {})
            # A graph family's plot names its variables under "vars"
            # (WP-52 EN-3); no twoway plot has the key.
            pcols += str(p.get("vars", "") or "").split()
            for c in pcols + extra:
                if c in need:
                    need[c] = need[c] | r
            grows = grows | r
        graph_rows[name] = grows
    link_rows = pd.Series(False, index=idx)
    members = [n for n in names if n in linked]
    for n in members:
        link_rows = link_rows | graph_rows[n]
    # WP-31 H2l: each link group's rows, the rows its one source holds.
    group_members = [[n for n in names if n in g] for g in groups]
    link_group_rows = []
    for gm in group_members:
        gr = pd.Series(False, index=idx)
        for n in gm:
            gr = gr | graph_rows[n]
        link_group_rows.append(gr)
    every_graph = pd.Series(False, index=idx)
    for r in graph_rows.values():
        every_graph = every_graph | r
    kpis = [k for k in spec.get("kpis", []) or [] if isinstance(k, dict)]
    # Under brush(filter) every card follows a selection (WP-31 H2l).
    _bf = _dash_brush_mode(spec.get("build_options")) == "filter"
    for k in kpis:
        if _bf or str(k.get("update", "filter") or "filter") in (
                "brush", "both"):
            for kv in (str(k.get("var") or k.get("varname") or ""),
                       str(k.get("wexp") or "")):
                if kv in need:
                    need[kv] = need[kv] | link_rows | every_graph
    filter_rows = []
    for f in filters or []:
        reach = pd.Series(False, index=idx)
        if not isinstance(f, dict):
            filter_rows.append(reach)
            continue
        fvar = str(f.get("varname") or f.get("var") or "")
        excl = list(f.get("exclude") or [])
        for gm, gr in zip(group_members, link_group_rows):
            if gm and _dash_filter_applies("", excl, {}, members=gm):
                reach = reach | gr
        for n in names:
            if n not in linked and _dash_filter_applies(n, excl, {}):
                reach = reach | graph_rows[n]
        for k in kpis:
            if str(k.get("update", "filter") or "filter") not in (
                    "filter", "both"):
                continue
            if not _dash_filter_applies(str(k.get("name", "") or ""),
                                        excl, {}):
                continue
            kr = _dash_embed_rows_of(k, frame, masks)
            reach = reach | kr
            for kv in (str(k.get("var") or k.get("varname") or ""),
                       str(k.get("wexp") or "")):
                if kv in need:
                    need[kv] = need[kv] | kr
        if fvar in need:
            need[fvar] = need[fvar] | reach
        filter_rows.append(reach)
    if csv:
        need = {c: pd.Series(True, index=idx) for c in need}
    rows = pd.Series(False, index=idx)
    for v in need.values():
        rows = rows | v
    # A code column (WP-31 G1) on every row the page holds: its letters
    # stand exactly where its variable is blanked as missing.
    for c in frame.columns:
        if (str(c).startswith(_DASH_CODE_PREFIX)
                and str(c)[len(_DASH_CODE_PREFIX):] in need):
            need[str(c)] = rows
    return {"rows": rows, "need": need, "graph_rows": graph_rows,
            "link_rows": link_rows, "link_group_rows": link_group_rows,
            "filter_rows": filter_rows}


def _dash_glyph_dispatch(mapper):
    """The one mapping from plot-type name to GlyphMapper method.

    Returns ``(dispatch, range_dispatch)``.  Adding a plot type means adding
    a line here and nothing else: both render modes read this table.

    Every key is a full plot-type name.  The aliases ``sc``, ``li`` and
    ``hist`` stood here too, and nothing that runs reached them: dash.ado
    expands a spelling to the full name (``_dash_expand_plottype_str``) before
    it writes a spec, and no test or document named one.  Removed by WP-26
    (TR-26.5, 24sep2026), with every other place that accepted ``hist``
    (``_DASH_UNIVARIATE_TYPES``, the saved page's linked-source set, the
    axis titles' re-spelling and the served app's two), so a spec naming
    one draws nothing and says "no glyph mapper" in both modes.  Measured
    on the code before: both modes drew all three as the full type,
    without a word.
    """
    dispatch = {
        "scatter":    mapper.map_scatter,
        "line":       mapper.map_line,
        "connected":  mapper.map_connected,
        "area":       mapper.map_area,
        "bar":        mapper.map_bar,
        "spike":      mapper.map_spike,
        "lfit":       mapper.map_lfit,
        "qfit":       mapper.map_qfit,
        "lfitci":     mapper.map_lfitci,
        "qfitci":     mapper.map_qfitci,
        "lowess":     mapper.map_lowess,
        "lpoly":      mapper.map_lpoly,
        "lpolyci":    mapper.map_lpolyci,
        "fpfit":      mapper.map_fpfit,
        "fpfitci":    mapper.map_fpfitci,
        "histogram":  mapper.map_histogram,
        "kdensity":   mapper.map_kdensity,
        "dot":        mapper.map_dot,
        "dropline":   mapper.map_dropline,
        "tsline":     mapper.map_tsline,
        "mspline":    mapper.map_mspline,
        "mband":      mapper.map_mband,
    }
    range_dispatch = {
        "rarea":      mapper.map_rarea,
        "rbar":       mapper.map_rbar,
        "rspike":     mapper.map_rspike,
        "rcap":       mapper.map_rcap,
        "rline":      mapper.map_rline,
        "rconnected": mapper.map_rconnected,
        "rcapsym":    mapper.map_rcapsym,
        "tsrline":    mapper.map_tsrline,
        "rscatter":   mapper.map_rscatter,
        # WP-31 B1: the range-point types, a range with a marker at y3.
        "rpcap":      mapper.map_rpcap,
        "rpspike":    mapper.map_rpspike,
    }
    # WP-31 B4b: the contour types, z over the (x, y) plane.
    dispatch["contour"] = mapper.map_contour
    dispatch["contourline"] = mapper.map_contourline
    return dispatch, range_dispatch


def _dash_pc_dispatch(mapper):
    """Plot-type name to GlyphMapper method, for paired-coordinate plots.

    pci is not here: it is a literal type (``_DASH_LITERAL_TYPES``), which
    both render loops branch on by name before any table and draw through
    ``map_pci_literal``.  Its entry here named ``map_pci``, which nothing
    that runs reached (WP-26, TR-26.4)."""
    return {
        "pcspike":   mapper.map_pcspike,
        "pcarrow":   mapper.map_pcarrow,
        "pcbarrow":  mapper.map_pcbarrow,
        "pcscatter": mapper.map_pcscatter,
        "pccapsym":  mapper.map_pccapsym,
    }


def _dash_plot_type_names(mapper=None):
    """Every canonical plot-type name dash draws, derived from the tables.

    A key counts when the method it maps to is named for it (``map_<key>``),
    so an entry pointing a name at another type's method -- the ``sc``,
    ``li`` and ``hist`` aliases the tables carried until WP-26 -- is not a
    plot type of its own.  The literal types are added from
    ``_DASH_LITERAL_TYPES``.

    Neither renderer calls this, and the served app does not carry it: it
    is the parity guards' oracle (test_every_plot_type_draws.py,
    test_mode_parity.py's TestTheCorpusIsComplete and the help-file
    checks), read from the same tables both modes dispatch through, so a
    plot type cannot be added to the code without the guards asking for a
    corpus entry.  Kept on purpose for them (WP-26, 24sep2026).
    """
    class _Probe:
        def __getattr__(self, name):
            if name.startswith("map_"):
                return name
            raise AttributeError(name)

    probe = mapper if mapper is not None else _Probe()
    std, rng = _dash_glyph_dispatch(probe)
    pc = _dash_pc_dispatch(probe)
    names = set()
    for table in (std, rng, pc):
        for key, fn in table.items():
            method = fn if isinstance(fn, str) else getattr(fn, "__name__", "")
            if method == "map_" + key:
                names.add(key)
    return frozenset(names | _DASH_LITERAL_TYPES)


def _dash_bound_extent(fig, source, view, xvar, options):
    """The second bound of a range source drawn as a yx type (WP-46 RH-3,
    D-46-02.a): *options*' ``recast_hi`` (dash.ado writes it for
    ``rline lo hi x, recast(line)``) drawn at *xvar* from the layer's own
    *source* and *view*, invisibly, tagged ``dash_bound_extent``, so the
    axis hull spans both bounds as twoway's y2xview does
    (recast_truth.json RB-01..03) and a filter move keeps it on the
    layer's rows.  The legend skips it (_dash_legend_keys); the layer's
    transposer turns it under horizontal.  Returns the renderer, or None
    when there is no such option or column."""
    hi = str((options or {}).get("recast_hi", "") or "").strip()
    data = getattr(source, "data", None) or {}
    if not hi or not xvar or hi not in data or xvar not in data:
        return None
    kw = {"view": view} if view is not None else {}
    r = fig.scatter(x=xvar, y=hi, source=source, size=0, fill_color=None,
                    line_color=None, fill_alpha=0, line_alpha=0,
                    line_width=0, **kw)
    r.tags = ["dash_bound_extent"]
    return r


#: WP-32 (BUGS.md "Axes of a layer that draws no point: twoway keeps the
#: scale of what it evaluates"): the fits whose x scale is their estimation
#: sample's x range whether or not a point is drawn (lowess at the data,
#: qfit, fpfit, lpoly and lpolyci over it), measured 18oct2026.
_DASH_EVAL_X_TYPES = frozenset({
    # BEGIN table _DASH_EVAL_X_TYPES (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    "lowess", "qfit", "fpfit", "lpoly", "lpolyci",
    # END table _DASH_EVAL_X_TYPES
})


def _dash_tag_eval_extent(mapper, fig, before, pt, source, view, options,
                          yvar, xvar):
    """Stamp the layer just drawn on *fig* (its renderers not in *before*)
    with what it evaluates on its scale, ``_dash_eval_extent`` ``{"letter",
    "source"}`` on its first renderer, the source a ``ColumnDataSource``
    ``{"v": [...]}`` (WP-32).

    twoway scales the axis a layer evaluates on even where it draws no
    point (measured 18oct2026, test_mode_parity._DF): a fit of
    ``_DASH_EVAL_X_TYPES`` takes the x range of its rows with a finite x
    and y (``[lo, hi]``; ``[]`` with none), and a histogram its density
    axis's 0, so one of no rows runs -1 to 1.  The axis hull reads the
    values (:func:`_dash_layer_extent`, :func:`_dash_secondary_values`,
    the saved page's axis plan); the saved page's refit and the served
    redraw write them again after a move.  A recast() (but a histogram's,
    WP-46 RH-7), a range(), or a date variable leaves the layer
    unstamped.  Python attribute only."""
    try:
        # WP-46 RH-7: a recast histogram keeps its 0 (twoway's unswapped
        # serset carries a zero series; recast_truth.json RH5-06, RH5-07).
        if str((options or {}).get("recast", "") or "").strip() \
                and pt != "histogram":
            return
        new = [r for r in getattr(fig, "renderers", None) or ()
               if id(r) not in before and getattr(r, "glyph", None)
               is not None and not _dash_is_swatch(r)]
        if not new:
            return
        if pt == "histogram":
            letter = "x" if _dash_is_horizontal_opts(options) else "y"
            vals = [0.0]
        elif pt in _DASH_EVAL_X_TYPES:
            if str((options or {}).get("range", "") or "").strip():
                return
            dates = getattr(mapper, "date_vars", None) or {}
            if xvar in dates or yvar in dates:
                return
            data = getattr(source, "data", None) or {}
            if xvar not in data or yvar not in data:
                return
            xs = _dash_float_values(data[xvar], coerce=True)
            ys = _dash_float_values(data[yvar], coerce=True)
            mask = GlyphMapper._view_mask(view, len(xs))
            ok = np.isfinite(xs) & np.isfinite(ys)
            if mask is not None and len(mask) == len(ok):
                ok = ok & np.asarray(mask, dtype=bool)
            xs = xs[ok]
            letter = "x"
            vals = ([float(xs.min()), float(xs.max())] if xs.size else [])
        else:
            return
        cfgd = [r for r in new if hasattr(r, "_dash_agg_config")]
        (cfgd or new)[0]._dash_eval_extent = {
            "letter": letter, "source": ColumnDataSource({"v": vals})}
    except Exception:  # noqa: BLE001 -- the layer is drawn either way
        return


def _dash_eval_values(r, letter):
    """The finite values renderer *r*'s ``_dash_eval_extent`` puts on axis
    *letter* (WP-32, :func:`_dash_tag_eval_extent`), or ``[]``."""
    ev = getattr(r, "_dash_eval_extent", None)
    if not isinstance(ev, dict) or ev.get("letter") != letter:
        return []
    data = getattr(ev.get("source"), "data", None) or {}
    col = _dash_float_values(data.get("v", []), coerce=True)
    return [float(v) for v in col if np.isfinite(v)]


class _DashServeInterrupted(Exception):
    """``dash serve`` was stopped by Break (WP-29 P0.13 F4): Stata's
    BreakError seen by the launcher's poll, Ctrl+C (KeyboardInterrupt), or
    the app's own exit 130 / -SIGINT.  ``__main__`` puts it in the launch
    report box, which dash.ado ends with ``error 1``, r(1); without a box
    it exits 130.  Deliberately NOT a RuntimeError: ``__main__`` maps
    RuntimeError to the r(198) of a failed launch (A2).  Launcher-only."""
