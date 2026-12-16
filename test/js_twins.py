"""The twin registry (ARCH-4, TR-4.1): every function of the saved page's
script that has a Python counterpart, with its partner.

A saved page recomputes after a move in JavaScript what Python computed when
the page was drawn, so each such rule is written twice.  `PAIRS' names the
two copies; test/test_js_twins.py calls the Python copy on the arguments
recorded for the JavaScript copy (scripts/arch/baseline/jsvec.json, written
by scripts/arch/jsvec.py from today's script) and requires the recorded
result, bit for bit.

A pair's entry: {"py": the Python name, "how": how the two are compared}.

    how = "same"    the Python is called with the recorded arguments, in
                    order, and its result is the recorded result, bit for
                    bit
    how = "values"  the same, the script returning an object where the
                    Python returns the object's values as a tuple
    how = "near"    the two agree in shape ("shape": same or values) and in
                    every value to within "rtol", but not bit for bit: the
                    two hand copies do their arithmetic in different orders.
                    "rtol" is a bound on today's difference, not a target
    how = "hand"    the two copies differ in their arguments or in what
                    they return, or the script's copy has no recorded
                    vectors ("kind": models, state or uncalled, as
                    scripts/arch/jsvec.py classifies it).  The pair stays
                    under the tests named in "tests" (and the after-move
                    record) until ARCH-4 moves its family

A pair marked "generated": True is no longer two hand copies: its
JavaScript was written by a translator from the Python (ARCH-4,
TR-4.3; test/test_twins_generated.py).  It stays in the registry so that
the Python is still held to the recorded results.

A pair marked "route": "engine" has one definition, the page's own
JavaScript (ARCH-4 option B, .archplan/PLAN.md): the build calls it through
the engine embedded in Python (dash_render's _dash_js).  Its "py" is the
Python name callers still use, a call into the engine that only converts
what goes in and comes out, or None where no Python name is left.

A pair marked "over": <definition id> is two wrappers, one in each
language, over a generated function: the old names other code calls.  The
wrappers convert what goes in and comes out (text to a number, a list to
a tuple, a missing value to None, a list of texts to a dict or an object);
the rule is no longer in them.  Where one copy also does work the other
has no counterpart for (the Python reading options, or asking Stata),
"keeps" says what.

The registry is complete by a rule test_js_twins.py checks: every script
function with a Python function of its name (`_dash_x', `dash_x' or `_x')
is in PAIRS, or in NOT_TWINS with the reason.
"""
import math

import numpy as np

UNDEFINED = None


def decode(v):
    """A recorded value (jsvec's tagged JSON) as a Python value: undefined
    and null are None, a typed array a list, an object a dict."""
    if isinstance(v, list):
        return [decode(x) for x in v]
    if isinstance(v, dict):
        if "$u" in v:
            return UNDEFINED
        if "$n" in v:
            return {"NaN": math.nan, "Infinity": math.inf,
                    "-Infinity": -math.inf, "-0": -0.0}[v["$n"]]
        if "$t" in v:
            return [decode(x) for x in v["$t"][1]]
        return {k: decode(x) for k, x in v["$o"]}
    return v


def canon(v):
    """A value in the one form both sides are compared in: a number as the
    text of its double (so 3 and 3.0 agree, 0.0 and -0.0 do not, and a NaN
    equals a NaN), a tuple or an array as a list, a dict by key."""
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, (int, float, np.integer, np.floating)):
        return ("n", float(v).hex() if math.isfinite(float(v)) else repr(float(v)))
    if isinstance(v, np.ndarray):
        return [canon(x) for x in v.tolist()]
    if isinstance(v, (list, tuple)):
        return [canon(x) for x in v]
    if isinstance(v, dict):
        return {_key(k): canon(x) for k, x in v.items()}
    raise TypeError("no canonical form for %r" % type(v).__name__)


def _key(k):
    """A dict key in one form: JavaScript's keys are text, so 5000.0 in
    Python and "5000" in the script are the same key."""
    try:
        return float(k).hex()
    except (TypeError, ValueError):
        return str(k)


def distance(a, b):
    """The largest relative difference between two canonical values of one
    shape; None when they differ in anything but a finite number."""
    if isinstance(a, tuple) and isinstance(b, tuple) and a[:1] == b[:1] == ("n",):
        if a == b:
            return 0.0
        try:
            x, y = float.fromhex(a[1]), float.fromhex(b[1])
        except ValueError:
            return None
        if not (math.isfinite(x) and math.isfinite(y)):
            return None
        return abs(x - y) / max(abs(x), abs(y))
    if type(a) is not type(b):
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return None
        ds = [distance(x, y) for x, y in zip(a, b)]
    elif isinstance(a, dict):
        if set(a) != set(b):
            return None
        ds = [distance(a[k], b[k]) for k in a]
    else:
        return 0.0 if a == b else None
    return None if None in ds else max(ds, default=0.0)


def compare(how, got, want):
    """The relative distance between the Python result *got* and the
    recorded result *want* under *how* (0.0: bit for bit; None: they differ
    in shape or in something that is not a number).  With "values" an
    object the script returns is read as its values in order, which is how
    the Python returns them: a tuple."""
    g, w = canon(got), canon(want)
    if how == "values" and isinstance(want, dict):
        w = [canon(x) for x in want.values()]
        if len(w) == 1 and not (isinstance(g, list) and len(g) == 1 and g == w):
            w = w[0]
    return distance(g, w)


def resolve(dr, name):
    """The Python callable *name*: a module function, or `Class.name'."""
    obj = dr
    for part in name.split("."):
        obj = getattr(obj, part)
    return obj


PAIRS = {
    "dash_axis_bounds": {"py": "_dash_axis_bounds", "route": "engine",
        "keeps": "Python finds each noextend axis, its finished scale and its ticks", "how": "hand", "kind": "models",
        "tests": ["test_axis_scale_look.py", "test_varlist_expansion.py"]},
    "dash_axis_by_hull": {"py": None, "route": "engine",
        "keeps": "the build reaches it through the page's dash_axis_group (_dash_axis_finish_run)", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_by_ticks": {"py": None, "route": "engine",
        "keeps": "the build reaches it through the page's dash_axis_group (_dash_axis_finish_run)", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_empty": {"py": None, "route": "engine",
        "keeps": "the build reaches it through the page's dash_axis_group; _dash_empty_range writes the form it gives", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_extent": {"py": "_dash_layer_extent", "route": "engine",
        "keeps": "Python lists the layers on the axis (_dash_axis_layers), a rows hull through its source, and hands the page the columns they name as numbers (_dash_axis_columns); a span is the page's dash_axis_hull", "how": "hand", "kind": "models",
        "tests": ["test_default_axes.py"]},
    "dash_axis_group": {"py": "_dash_axis_finish_run", "route": "engine",
        "keeps": "Python makes the build's plan of the axes (_dash_axis_plan_entry), hands the page the columns, tickers and ranges it reads, and writes the models: the ticks (_dash_write_count_ticks), one ticker per shared by() axis, the ranges in place or a Range1d for a DataRange1d with the axes tied to it (_dash_hull_ranges, _dash_empty_range) and one range shared by the panels", "how": "hand", "kind": "models",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_hull": {"py": "_dash_layer_extent", "route": "engine",
        "keeps": "a span's hull: Python lists the span columns and the rows hulls' bars; the axes' hulls the build reaches through the page's dash_axis_group", "how": "hand", "kind": "models",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_join": {"py": None, "route": "engine",
        "keeps": "the build reaches it through the page's dash_axis_group (_dash_axis_finish_run)", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_margin_pair": {"py": "_dash_margin_pair", "route": "engine", "how": "same"},
    "dash_axis_minmax_labels": {"py": "_dash_minmax_empty_labels", "route": "engine",
        "keeps": "Python finds each counted minmax axis, sets an emptied scale's ticks and keeps the labels the axis first had", "how": "hand", "kind": "uncalled",
        "tests": ["test_axis_scales_p9.py"]},
    "dash_axis_pad": {"py": "_dash_padded_range", "route": "engine",
        "keeps": "Python makes the Range1d and keeps the margin it was padded with (_dash_margin_f)", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_span": {"py": None, "route": "engine",
        "keeps": "the build reaches it through the page's dash_axis_group (_dash_axis_finish_run)", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_tick_input": {"py": None, "route": "engine",
        "keeps": "the build reaches it through the page's dash_axis_group (_dash_axis_finish_run)", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_ticks": {"py": "_dash_axis_count_ticks", "route": "engine",
        "how": "hand", "kind": "vectors", "tests": ["test_stata_ticks.py"],
        "keeps": "the build's table rows carry #n and Stata is asked as the page is built (_dash_js_stata); an axis past Stata's dates takes _dash_off_date_ticks, which the page holds"},
    "dash_minor_text": {"py": "_dash_minor_text", "route": "engine",
        "keeps": "Python hands the page the label's format(), the axis writer's args and the value labels (_dash_minor_text_spec)", "how": "hand", "kind": "vectors",
        "tests": ["test_minor_ticks.py"]},
    "dash_axis_ticks_of": {"py": None, "route": "engine",
        "keeps": "the build reaches it through the page's dash_axis_group (_dash_axis_finish_run), the off-date ticks asked of Python (_dash_off_date_answer)", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_extents.py"]},
    "dash_axis_value_of": {"py": "_dash_units_to_axis", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_cvar_date_positions.py", "test_js_fit_refit.py"]},
    "dash_axis_period_ends": {"py": "_dash_bar_half_ends", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_axis_rows_p9.py", "test_bar_half_ends_range.py"],
        "keeps": "Python takes a column and returns the low and high ends as two arrays; a bar in axis units keeps its arithmetic, x -+ d, as the page's hull does inline"},
    "dash_bar_span": {"py": "_dash_bar_span", "route": "engine",
        "keeps": "Python leaves out the rows missing both x and y, as the build writes the page's rows", "how": "hand", "kind": "models",
        "tests": ["test_csp_browser.py", "test_noted_options_drawn.py"]},
    "dash_bcal_td": {"py": None, "route": "engine", "how": "same"},
    "dash_bin_members": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_link_groups_brush.py", "test_saved_page_errors.py"]},
    "dash_agg_shapes": {"py": "_dash_agg_shapes", "route": "engine", "how": "values",
        "keeps": "Python reads the columns (numbers as doubles, a missing text as the empty text), sends the row ids as positions and puts the ids back into the shapes' member lists"},
    "dash_cmd_data": {"py": "_dash_cmd_data", "route": "engine", "how": "same",
        "keeps": "Python reads the columns as doubles, sends the row ids as positions and puts the ids back into the member lists"},
    "dash_hist_bin_rows": {"py": "_dash_hist_bin_rows", "route": "engine", "how": "same"},
    "dash_ci_outline": {"py": "GlyphMapper._ci_band_glyphs", "route": "engine",
        "keeps": "Python draws the band (a VArea) and the outline's Patch on a source of its own, styled and tagged; the page writes the outline's columns alone", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_ci_t": {"py": "_dash_ci_t", "route": "engine", "how": "same"},
    "dash_hist_bin_count": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_bins_one_rule.py", "test_statistical_truth.py"]},
    "dash_hist_counts": {"py": "GlyphMapper._histogram_counts", "route": "engine", "how": "same",
        "keeps": "Python refuses a value or a weight that is not finite (its caller has dropped the missing rows) and returns the counts as a float array"},
    "dash_hist_grid": {"py": "GlyphMapper._histogram_grid", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_bins_one_rule.py"],
        "keeps": "Python reads width(), start(), bin() and discrete from the options and names a width or a bin count it drops or caps (build-only notes)"},
    "dash_contour_bands_packed": {"py": "_dash_contour_page_cut", "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_contour_js.py"],
        "keeps": "the Python unpacks the rings into Bokeh's FillData, one polygon of rings a band"},
    "dash_contour_cuts": {"py": "_dash_contour_cuts", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_contour_key_moves.py"],
        "keeps": "the Python reads the rule from the options and, for levels() over no finite z, falls back to the z axis's ticks, which the page never asks for"},
    "dash_contour_grid": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_contour_js.py"]},
    "dash_contour_key_follow": {"py": "_dash_contour_bar_follow", "route": "engine",
        "keeps": "Python hands the page the served redraw's cuts, ticks, labels and band colours; a ContourColorBar goes as a stand-in whose levels, ticks, labels and outline lines it writes back", "how": "hand", "kind": "models",
        "tests": ["test_contour_outlines.py", "test_contour_key_moves.py"]},
    "dash_contour_lines_packed": {"py": "_dash_contour_page_cut", "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_contour_js.py"],
        "keeps": "the Python unpacks the levels' lines into Bokeh's LineData"},
    "dash_contour_points": {"py": "_dash_contour_points", "route": "engine", "how": "values"},
    "dash_contour_zfirst_of": {"py": "_dash_by_first_zranges", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_by_contour_cuts.py"]},
    "dash_contour_zrange": {"py": "_dash_contour_zrange_of", "route": "engine",
        "keeps": "Python reads the layer's three columns from the frame, each date in its Stata units (_dash_date_units, as map_contour reads it)", "how": "hand", "kind": "vectors",
        "tests": ["test_by_contour_cuts.py"]},
    "dash_contour_surface": {"py": "_dash_contour_surface", "route": "engine",
        "keeps": "Python keeps the cap: above its most distinct points a seeded subsample (numpy's generator) on the bounded fallback grid, valued by the page's dash_contour_values", "how": "hand", "kind": "vectors",
        "tests": ["test_contour_js.py"]},
    "dash_contourline_legend": {"py": "_dash_contourline_legend_follow", "route": "engine",
        "keeps": "Python builds stand-ins for the legend and its items and copies back each item's label, line colour and width and the legend's items", "how": "hand", "kind": "models",
        "tests": ["test_line_width_units.py", "test_named_styles.py", "test_unlabelled_variables.py"]},
    "dash_count_ticks": {"py": None, "route": "engine", "how": "same",
        "keeps": "the Python asks Stata for its own ticks while it builds the page; the page has the natscale model alone"},
    "dash_cross_medians": {"py": "GlyphMapper._cross_medians", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_cvar_bar_palette": {"py": "_dash_cvar_bar_palette", "route": "engine", "how": "same"},
    "dash_cvar_bin_key": {"py": "_dash_colorvar_bins", "route": "engine",
        "keeps": "Python reads the domain's least and greatest values (numpy) and bins each row through dash_r_cvar_bin", "how": "hand", "kind": "vectors",
        "tests": ["test_colorvar_forms.py"]},
    "dash_cvar_bin_rows": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_forms_served.py"]},
    "dash_cvar_drop_nonpositive_ticks": {"py": "_dash_cvar_drop_nonpositive_ticks", "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_colorvar_steps.py"]},
    "dash_cvar_kept": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_forms_served.py"]},
    "dash_cvar_key_ticks": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": []},
    "dash_cvar_keycell_bins": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_key_served.py"]},
    "dash_cvar_keycell_levels": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_key_served.py"]},
    "dash_cvar_keycell_steps": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_key_served.py"]},
    "dash_cvar_keycell_update": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_key_served.py"]},
    "dash_cvar_level_texts": {"py": None, "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_colorvar_forms.py"]},
    "dash_cvar_relevel": {"py": "_dash_cvar_relevel", "route": "engine", "keeps": "Python hands the page the move's kept identities, the served app's own (False when the move masks no graph)", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_forms_served.py"]},
    "dash_cvar_relevel_bins": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_refusals.py"]},
    "dash_cvar_relevel_stepmap": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_steps.py"]},
    "dash_cvar_relevel_steps": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": []},
    "dash_cvar_step_bar": {"py": None, "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_colorvar_steps_served.py"]},
    "dash_cvar_ticks": {"py": None, "route": "engine", "how": "same"},
    "dash_date_units": {"py": "_dash_date_units", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_date_axis_residuals.py"]},
    "dash_dot_positions": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_arch_record.py", "test_marker_fidelity.py", "test_saved_dot_rows.py"]},
    "dash_fill_dots": {"py": "GlyphMapper._dot_fill", "route": "engine",
        "keeps": "Python reads the marker's rows through its view in the axis's units, finds the finished or provisional scale, notes a lowered ndots and writes the rows", "how": "hand", "kind": "models",
        "tests": ["test_csp_browser.py", "test_date_axis_residuals.py", "test_dot_rows.py"]},
    "dash_fill_repin": {"py": "_dash_finish_auto_bases", "route": "engine",
        "keeps": "Python finds each default base column and its axis's scale, marks a split area's pinned rows, rewrites the area's ring and refills the dots", "how": "hand", "kind": "models",
        "tests": []},
    "dash_fill_split_n": {"py": "_dash_fill_split", "route": "engine",
        "keeps": "Python reads cmissing(), and writes every column besides x and the limits by the row each vertex stands at, as the build's other synthetic vertices", "how": "hand", "kind": "uncalled",
        "tests": []},
    "dash_fill_columns": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_area_cmissing.py"]},
    "dash_fill_owners": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_area_cmissing.py"]},
    "dash_fill_rebuild": {"py": "_dash_fill_rebuild", "route": "engine",
        "keeps": "Python reads x, the y columns and the pin as floats, hands the page each row's own place, and carries every other column by the row the page names at each vertex, in the column's own type", "how": "hand", "kind": "vectors",
        "tests": ["test_area_cmissing.py"]},
    "dash_fill_vertices": {"py": None, "route": "engine", "how": "values"},
    "dash_filter_mask_bits": {"py": "_dash_frame_filter_mask", "route": "engine",
        "keeps": "Python hands the page the served widgets' columns (text as its distinct texts and each row's place, an extended missing code column only when a chosen value may name one), specs and values, and reads the kept rows into a Series on the frame's index", "how": "hand", "kind": "uncalled",
        "tests": ["test_filter_widgets_ext_served.py"]},
    "dash_fit_grid": {"py": "_fit_grid", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_fit_options.py", "test_js_fit_refit.py"],
        "keeps": "Python reads n(), range() and atobs from the options and names a range() it cannot read"},
    "dash_fitci_se": {"py": "_dash_fitci_se", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_float32_text": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt": {"py": "_dash_fmt", "route": "engine", "how": "same"},
    "dash_fmt_calendar": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_date": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_decimal_text": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": []},
    "dash_fmt_dump": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_dump_writes": {"py": "_dash_fmt_dump_writes", "route": "engine", "how": "same"},
    "dash_fmt_f_sci_fallback": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_f_text": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_g_text": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_g_text_explicit": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_int_digit_count": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": []},
    "dash_fmt_kind": {"py": "_dash_fmt_kind", "route": "engine", "how": "same"},
    "dash_fmt_number": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_parse": {"py": "_dash_fmt_parse", "route": "engine", "how": "same"},
    "dash_fmt_picture_width": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_refusal": {"py": "_dash_fmt_refusal", "route": "engine", "how": "same"},
    "dash_fmt_sci_text": {"py": None, "route": "engine", "how": "same"},
    "dash_fmt_text": {"py": "_dash_fmt_text", "route": "engine", "how": "same"},
    "dash_fp_design": {"py": "GlyphMapper._fp_design", "route": "engine", "how": "near", "shape": "same",
        "rtol": 1e-14},
    "dash_fp_fit": {"py": "GlyphMapper._fp_fit", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_fp_screen": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_page_least_squares.py", "test_estimator_cost.py"]},
    "dash_fp_gap_x": {"py": "GlyphMapper._cmiss_gap_x", "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_area_cmissing.py"]},
    "dash_fp_grid": {"py": "_fp_grid", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_fp_plot_grid": {"py": "GlyphMapper._fp_plot_grid", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_fp_prepare": {"py": None, "route": "engine", "how": "values"},
    "dash_grid_nogextend": {"py": "_dash_grid_nogextend", "route": "engine",
        "keeps": "Python finds the nogextend grids and the finished scale of the axis they run along", "how": "hand", "kind": "models",
        "tests": ["test_date_axis_residuals.py", "test_served_resources.py", "test_tick_label_options_p9.py"]},
    "dash_insert_breaks": {"py": "_dash_insert_breaks", "route": "engine", "how": "values"},
    "dash_invnormal": {"py": "_dash_invnormal", "route": "engine", "how": "near", "shape": "same",
        "rtol": 1e-13},
    "dash_invsym_keep": {"py": None, "route": "engine", "how": "same"},
    "dash_join_line": {"py": "_dash_join_glyph", "route": "engine",
        "keeps": "Python reads connect() and cmissing(), leaves direct over finite points as built, carries every other column by the row the page names at each vertex, records _dash_join, draws the line with its options, hides a none line and adds the hover tool", "how": "hand", "kind": "uncalled",
        "tests": ["test_connect_options.py"]},
    "dash_join_vertices": {"py": None, "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_connect_options.py"]},
    "dash_kde_bandwidth": {"py": "_stata_kde_bandwidth", "route": "engine", "how": "same"},
    "dash_kde_density": {"py": "_kde_curve", "route": "engine", "how": "same"},
    "dash_kept_rows": {"py": "GlyphMapper._layer_weights", "route": "engine",
        "keeps": "Python resolves the weight option (_layer_weight_column), reads the columns over the view's rows with dates in their Stata units, and names each refused, missing, negative, non-integer or non-positive weight in a note", "how": "hand", "kind": "vectors",
        "tests": ["test_statistical_helpers.py", "test_server_layer_defects.py"]},
    "dash_kernel": {"py": "_dash_kernel", "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_bins_one_rule.py"],
        "keeps": "the page returns the kernel as a function; Python's _dash_kernel evaluates it over an array through dash_lpoly_kw"},
    "dash_key_bin_centres": {"py": "_dash_key_bin_centres", "route": "engine", "how": "same"},
    "dash_key_bins_layout": {"py": "_dash_key_bins_layout", "route": "engine", "how": "same"},
    "dash_key_cell_data": {"py": "_dash_key_cell_data", "route": "engine", "how": "same"},
    "dash_key_ends": {"py": "_dash_key_ends", "route": "engine", "how": "same"},
    "dash_key_levels_layout": {"py": "_dash_key_levels_layout", "route": "engine", "how": "same"},
    "dash_key_range": {"py": "_dash_key_range", "route": "engine", "how": "same"},
    "dash_key_ticks_plain": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": [],
        "keeps": "the Python places a date's ticks at its epoch milliseconds and writes zlabel()'s own labels; the page's key has neither"},
    "dash_kpi_card": {"py": "_dash_kpi_card_html", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_kpi_format.py", "test_scheme_review_fixes.py"]},
    "dash_kpi_of": {"py": "DashRenderer._kpi_statistic", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_kpi_format.py"],
        "keeps": "Python reads the column (numbers as doubles, a string variable's text as text), lines the weights up with the rows by index, and refuses a statistic the page does not know"},
    "dash_kpi_text": {"py": "_dash_format_kpi_value", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_kpi_format.py"]},
    "dash_kpi_value": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_kpi_values.py"]},
    "dash_kpi_moments": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": []},
    "dash_lfit_line": {"py": "_dash_lfit_line", "route": "engine", "how": "same"},
    "dash_linspace": {"py": "_dash_linspace", "route": "engine", "how": "same"},
    "dash_literal_to_ms": {"py": "_dash_literal_to_ms", "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_date_axis_residuals.py"],
        "keeps": "Python reads a column (numbers or text) and returns it as a float array; the page's function takes one value"},
    "dash_lw_gap_x": {"py": "GlyphMapper._cmiss_gap_x", "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_area_cmissing.py"]},
    "dash_lowess": {"py": "GlyphMapper._stata_lowess", "route": "engine", "how": "values"},
    "dash_lpoly_fit": {"py": "GlyphMapper._compute_lpoly_fit", "route": "engine",
        "keeps": "Python reads the bandwidth (bwidth() or the rule of thumb) and the grid (n() or Stata's min(N, 50), or the point estimate's)", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py", "test_lpoly_edges.py"]},
    "dash_lpoly_grid_n": {"py": "GlyphMapper._lpoly_grid_plan", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": [],
        "keeps": "the Python reads n() from the options and _N from the dataset"},
    "dash_lpoly_kept": {"py": "_lpoly_kept_columns", "route": "engine", "how": "same"},
    "dash_lpoly_kw": {"py": "_dash_kernel", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py", "test_bins_one_rule.py"],
        "keeps": "Python asks for the kernel at z, as K((z - 0)/1)"},
    "dash_lpoly_local": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": []},
    "dash_lpoly_rot_detail": {"py": "_lpoly_rot_detail", "route": "engine", "how": "same"},
    "dash_lpoly_se": {"py": "_lpoly_se", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_lpoly_weights": {"py": "_dash_lpoly_weights", "route": "engine", "how": "same"},
    "dash_mband_sample": {"py": "GlyphMapper._mband_sample", "route": "engine", "how": "hand", "kind": "models",
        "tests": ["test_js_fit_refit.py"]},
    "dash_minor_between": {"py": None, "route": "engine", "how": "same"},
    "dash_minor_positions": {"py": "_dash_finish_minor_ticks", "route": "engine",
        "keeps": "Python writes the positions into the ticker and the minor labels (_dash_minor_text), and makes the far-side pool", "how": "hand", "kind": "vectors",
        "tests": ["test_minor_ticks.py"]},
    "dash_ms_to_ts_unit": {"py": "_dash_unix_ms_to_unit", "route": "engine", "how": "same"},
    "dash_minor_rule": {"py": "_dash_minor_rule", "route": "engine", "how": "same"},
    "dash_mspline_grid": {"py": "_dash_mspline_grid", "route": "engine", "how": "same"},
    "dash_natscale": {"py": "_dash_natscale_ticks", "route": "engine", "how": "same"},
    "dash_natural_cubic_spline": {"py": "_natural_cubic_spline", "route": "engine", "how": "same"},
    "dash_on_axis": {"py": "GlyphMapper._on_axis", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_js_fit_refit.py"]},
    "dash_panel_rows": {"py": "_dash_panel_source_rows", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_by_remainder.py"]},
    "dash_panel_visible": {"py": "_dash_panel_visibility", "route": "engine",
        "keeps": "Python finds each by() panel stamped _dash_by_panel and its own sources' column lengths (_dash_panel_source_lens), and sets the figure's visible", "how": "hand", "kind": "vectors",
        "tests": ["test_by_remainder.py"]},
    "dash_pctl": {"py": None, "route": "engine", "how": "same"},
    "dash_period_start_days": {"py": None, "route": "engine", "how": "same"},
    "dash_qfit_design": {"py": "_qfit_design", "route": "engine", "how": "values"},
    "dash_r_betacf": {"py": None, "route": "engine", "how": "same"},
    "dash_r_betainc": {"py": None, "route": "engine", "how": "near", "shape": "same",
        "rtol": 1e-12},
    "dash_r_calendar": {"py": None, "route": "engine", "how": "same"},
    "dash_r_civil_from_days": {"py": None, "route": "engine", "how": "same"},
    "dash_r_contour_cuts": {"py": None, "route": "engine", "how": "same"},
    "dash_r_contour_fill_levels": {"py": None, "route": "engine", "how": "same"},
    "dash_r_cvar_bin": {"py": None, "route": "engine", "how": "same"},
    "dash_r_cvar_cuts": {"py": None, "route": "engine", "how": "same"},
    "dash_r_cvar_ticks": {"py": None, "route": "engine", "how": "same"},
    "dash_r_date_text": {"py": None, "route": "engine", "how": "same"},
    "dash_r_days_from_civil": {"py": None, "route": "engine", "how": "same"},
    "dash_r_even_gap": {"py": None, "route": "engine", "how": "same"},
    "dash_r_fdiv": {"py": None, "route": "engine", "how": "same"},
    "dash_r_first_weekday": {"py": None, "route": "engine", "how": "same"},
    "dash_r_group_thousands": {"py": None, "route": "engine", "how": "same"},
    "dash_r_key_bin_centres": {"py": None, "route": "engine", "how": "same"},
    "dash_r_key_bins_layout": {"py": None, "route": "engine", "how": "same"},
    "dash_r_key_cell_data": {"py": None, "route": "engine", "how": "same"},
    "dash_r_key_centres": {"py": None, "route": "engine", "how": "same"},
    "dash_r_key_ends": {"py": None, "route": "engine", "how": "same"},
    "dash_r_key_range": {"py": None, "route": "engine", "how": "same"},
    "dash_r_key_ticks": {"py": None, "route": "engine", "how": "same"},
    "dash_r_lgamma": {"py": None, "route": "engine", "how": "near", "shape": "same",
        "rtol": 1e-13},
    "dash_r_lpoly_grid_n": {"py": None, "route": "engine", "how": "same"},
    "dash_r_mband_default_bands": {"py": None, "route": "engine", "how": "same"},
    "dash_r_minor_between": {"py": None, "route": "engine", "how": "same"},
    "dash_r_minor_rule": {"py": None, "route": "engine", "how": "same"},
    "dash_r_pad": {"py": None, "route": "engine", "how": "same"},
    "dash_r_pctl": {"py": None, "route": "engine", "how": "same"},
    "dash_r_picture_width": {"py": None, "route": "engine", "how": "same"},
    "dash_r_pmod": {"py": None, "route": "engine", "how": "same"},
    "dash_r_render_code": {"py": None, "route": "engine", "how": "same"},
    "dash_r_round_half_even": {"py": None, "route": "engine", "how": "same"},
    "dash_r_sci_decimals": {"py": None, "route": "engine", "how": "same"},
    "dash_r_sorted": {"py": None, "route": "engine", "how": "same"},
    "dash_r_stata_pick": {"py": None, "route": "engine", "how": "same"},
    "dash_r_swap_decimal_comma": {"py": None, "route": "engine", "how": "same"},
    "dash_r_t_cdf": {"py": None, "route": "engine", "how": "near", "shape": "same",
        "rtol": 1e-12},
    "dash_r_t_ppf": {"py": None, "route": "engine", "how": "near", "shape": "same",
        "rtol": 1e-11},
    "dash_r_tokenize_picture": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_calendar": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_candidates": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_cost": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_daily": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_day_week": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_frac_month": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_ladder": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_month_day": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_month_week": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_next_month": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_pair": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_tiny": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_week_day": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ts_yearly": {"py": None, "route": "engine", "how": "same"},
    "dash_r_unique_sorted": {"py": None, "route": "engine", "how": "same"},
    "dash_r_ymd": {"py": None, "route": "engine", "how": "same"},
    "dash_rarea_bound_kept": {"py": "_dash_rarea_one_bound", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_csp_browser.py", "test_rarea_gap.py"]},
    "dash_rarea_chain_at": {"py": None, "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": []},
    "dash_rarea_stairs": {"py": None, "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_rarea_gap.py"]},
    "dash_rarea_stairs_columns": {"py": "_dash_rarea_stairs_columns", "route": "engine",
        "keeps": "Python hands the page the joined rows' x and bounds with their source positions, and placeholders for the outline columns it asks for, and reads back the columns and each vertex's source row", "how": "hand", "kind": "uncalled",
        "tests": ["test_rarea_gap.py"]},
    "dash_refline_extent": {"py": "_dash_refline_extents", "route": "engine",
        "keeps": "Python finds each line's arrow, its range, the range's margin and whether the axis is a log one", "how": "hand", "kind": "models",
        "tests": ["test_refline_extent.py", "test_refline_frame.py"]},
    "dash_rescale_wsizes": {"py": "_dash_rescale_wsizes", "route": "engine",
        "keeps": "Python finds each size column's renderer, its x and y and the rows its view draws", "how": "hand", "kind": "models",
        "tests": ["test_weighted_markers.py"]},
    "dash_save_stem": {"py": "_dash_save_filename", "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_toolbar.py"]},
    "dash_shepard": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_contour_js.py"]},
    "dash_stata_number_of": {"py": "_dash_stata_number_of", "route": "engine", "how": "same"},
    "dash_stata_pick": {"py": "_dash_stata_pick", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_varlist_expansion.py"],
        "keeps": "the Python's table rows carry #n and are picked by it first"},
    "dash_stata_value_of": {"py": "_dash_stata_value_of", "route": "engine", "how": "same"},
    "dash_tC_from_tc": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_date_axes_p9.py"]},
    "dash_t_ppf": {"py": None, "route": "engine", "how": "same"},
    "dash_tc_from_tC": {"py": "_dash_tc_from_tC", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_date_axes_p9.py"]},
    "dash_tps_eval": {"py": None, "route": "engine", "how": "hand", "kind": "uncalled",
        "tests": ["test_contour_js.py"]},
    "dash_tps_fit": {"py": None, "route": "engine", "how": "near", "shape": "values",
        "rtol": 0.01},
    "dash_tps_kernel": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_contour_js.py"]},
    "dash_ts_axis_ticks": {"py": None, "route": "engine", "how": "hand", "kind": "vectors",
        "tests": []},
    "dash_ts_unit_to_ms": {"py": "_stata_dates_to_datetime", "route": "engine", "how": "hand", "kind": "vectors",
        "tests": ["test_data_join_edges.py", "test_natscale_js.py"],
        "keeps": "the data loader reads the column (pandas, numbers or text), converts %tC first, places a period's fraction floored to the millisecond, notes the values outside Stata's dates and returns pandas datetimes; the page converts tick values only"},
    "dash_weight_norm": {"py": "_dash_weight_norm", "route": "engine", "how": "same"},
    "dash_weighted_sizes": {"py": None, "route": "engine", "how": "same"},
    "dash_wls": {"py": "_dash_wls", "route": "engine", "how": "hand", "kind": "vectors",
        "keeps": "Python hands the design over as its columns and gives the fit's arrays their types",
        "tests": ["test_arch_record.py", "test_js_fit_refit.py"]},
    "dash_wpctl": {"py": None, "route": "engine", "how": "same"},
}

NOT_TWINS = {
    # A script function whose Python namesake holds no copy of its rule
    # (ARCH-4 option B, 01dec2026): the reason for each.
    "dash_cvar_kept_ids": "the page's kept identities from its own filters "
                          "(dash_ids_for); the served app's _dash_cvar_kept_ids "
                          "reads its graph's mask on its frame",
    "dash_axis_rows": "the page's rows a filter keeps (its indices or "
                      "booleans); SchemeParser._axis_rows reads a scheme's "
                      "style rows: a shared name, no shared rule",
    "dash_recast_data": "the page rebuilds a recast layer's data by each "
                        "column's role after a move; GlyphMapper._tag_recast "
                        "reads those roles off the built columns for it: two "
                        "halves of one exchange, no rule written twice",
}
