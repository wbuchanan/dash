"""dash_render_scheme.py -- a part of dash's renderer: SchemeParser: Stata scheme files.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations

#: WP-31 E10 (DECISIONS A24): the rows of every style file this process has
#: read, keyed by the file's (realpath, st_dev, st_ino, st_size, st_mtime),
#: so a served app that builds a parser per document reads each file once.
#: At most SchemeParser._STYLE_FILE_MEMO_MAX entries, first in first out.
#: The served app's copy starts empty (no path is written into an app).
_DASH_STYLE_FILE_MEMO: dict = {}


# ===========================================================================
# SchemeParser — parse Stata .scheme files for Bokeh-mappable properties
# ===========================================================================


#: How many files deep a .scheme ``#include`` chain is read.  None of the
#: twenty shipped schemes includes another; a custom one that includes a
#: shipped one is two deep.  The bound is what stops a chain of hand-written
#: files from exhausting the stack (SchemeParser._parse_file, WP-20).
_MAX_SCHEME_INCLUDE_DEPTH = 32

#: How many #include lines one scheme parse reads, across every file it
#: reads.  StataCorp's deepest chain has three; each line costs a path
#: resolution (several realpath calls), so 10,000 lines naming schemes that
#: do not exist took 17s before this bound (S3 batch, 24sep2026).
_MAX_SCHEME_INCLUDES = 256


class SchemeParser:
    """Parses a Stata .scheme file and extracts properties relevant to Bokeh.

    Supports the ``#include schemename`` inheritance directive.  Child
    properties override parent properties.

    Usage::

        sp = SchemeParser("s2color")          # built-in bundled scheme
        sp = SchemeParser("myscheme.scheme")  # custom file from CWD

    All color values are translated to CSS hex strings via
    ``OptionTranslator.translate_mcolor()``.

    A directive line is tokenised as Stata's own ``scheme.class`` reads it
    (:189-226, ``_scheme_tokens``): the first two tokens are the key, the
    third -- with surrounding quotes removed -- is the value, and any
    token after it is ignored; a two-token line sets a class default.  A
    quoted or compound-quoted string counts as one token even when it
    holds blanks, as in ``color background "255 0 0"`` or
    ``color p1 "26 71 111 %20"``.
    """

    # The shipped schemes are `dash-<name>.scheme' files in the package root,
    # beside this file (WP-28); the renderer's own directory is the one
    # package directory searched.
    _SCHEME_SEARCH_DIRS: "tuple[str, ...]" = (
        os.path.dirname(os.path.abspath(__file__)),
    )

    # Where a `net install' really puts things.  Measured, from a real install
    # into a clean PLUS (Stata's own stata.trk records the same destinations):
    #
    #     PLUS/py/dash_render.py          <- EXTENSION subdirectory
    #     PLUS/d/dash-s2color.scheme        (+ the other nineteen)
    #
    # Stata files by first letter, so every `f dash-<name>.scheme' manifest
    # line lands in PLUS/d, which is not the renderer's own directory.
    #
    # The `== "py"' guard is what keeps this inert everywhere else.  In the
    # repo, and in a loose copy of dash_render.py sitting in someone's
    # Downloads folder, _PLUS_ROOT is None and nothing below does anything.
    # Without the guard, dirname(dirname(__file__)) would be an unrelated
    # parent directory -- a home directory -- and treating it as an install
    # root would be a real disclosure.
    _PKG_DIR: str = os.path.dirname(os.path.abspath(__file__))
    _PLUS_ROOT: "str | None" = (
        os.path.dirname(_PKG_DIR)
        if os.path.basename(_PKG_DIR) == "py" else None
    )

    # The twenty-six translated StataCorp schemes dash ships.  Each is a
    # faithful translation of the same-named Stata scheme, generated from
    # test/fixtures/scheme_truth.json by scripts/extract_scheme_truth.py.
    # scheme()/theme() names one of these, a theme alias, or a scheme dash
    # does not ship, which is found along Stata's ado-path as twoway finds
    # it (WP-30 P1.25b).  The same twenty-six are listed by the
    # extractor's SCHEMES and by dash.ado's _dash_shipped_schemes;
    # test_scheme_resolution.py holds the copies equal.
    _BUILTIN_NAMES: frozenset[str] = frozenset({
        # Stata 18+ family (stcolor is Stata's default since v18)
        "stcolor", "stcolor_alt", "stgcolor", "stgcolor_alt", "stmono1",
        "stmono2", "stsj", "sttrans",
        # legacy defaults (s2color was the default from v10 to v17)
        "s2color", "s2color8", "s2mono", "s2gcolor", "s1color", "s1mono",
        "s1rcolor",
        # the black-and-white manual variants
        "s2manual", "s1manual", "s2gmanual",
        # journal styles
        "economist", "sj",
        # StataCorp's internal schemes (WP-30 P1.25a); stcoloralias draws as stcolor
        "meta", "stcolor_meta", "stcolor_mv", "stcoloralias", "stgcolor_meta",
        "stgcolor_mv",
    })

    #: Stata's twelve x/y axisstyles: (draws its line, draws its ticks).
    #: style/axisstyle-<name>.style's `set linestyle' (`none': no line) and
    #: its majorstyle's tickstyle `show_ticks' (WP-30 P1.2a): *_default,
    #: *_nogrid and *_withgrid draw both; *_noline (linestyle none) draws
    #: ticks only; *_notick (ticksetstyle major_*_notick -> tickstyle
    #: major_notick) the line only; *_nolinetick neither (tickstyle
    #: major_notickbig: `length zero', `show_ticks no').
    _AXISSTYLE_FLAGS: "dict[str, tuple[bool, bool]]" = {
        "horizontal_default": (True, True),
        "horizontal_nogrid": (True, True),
        "horizontal_withgrid": (True, True),
        "horizontal_noline": (False, True),
        "horizontal_notick": (True, False),
        "horizontal_nolinetick": (False, False),
        "vertical_default": (True, True),
        "vertical_nogrid": (True, True),
        "vertical_withgrid": (True, True),
        "vertical_noline": (False, True),
        "vertical_notick": (True, False),
        "vertical_nolinetick": (False, False),
    }

    # Last-resort properties for when NO scheme file can be resolved at all —
    # e.g. an install whose scheme files did not ship.  Mirrors s2color so the
    # output stays recognisable.  Without this, the fallback path re-ran the
    # same failing lookup and raised, so every render on such an install ended
    # in a traceback.  Colour names here must exist in
    # OptionTranslator._COLOR_MAP.
    #
    # "Mirrors s2color" is held to by test_scheme_fallback_provenance.py,
    # which compares every public attribute of fallback() against
    # SchemeParser("s2color") parsed from the shipped file.  It was NOT true
    # when that test was written: twelve attributes differed.
    _FALLBACK_PROPS: "dict[str, str]" = {
        "color background": "ltbluishgray",
        "color plotregion": "white",
        # WP-31 D11: s2color's graph margin and plot-region shade.
        "margin graph": "medium",
        "shadestyle plotregion": "plotregion",
        "color legend":     "white",
        "color legend_line": "black",
        "color major_grid": "ltbluishgray",
        "color minor_grid": "gs5",
        "color heading":    "dknavy",
        "color axisline":   "black",
        "color p1":  "navy",         "color p2":  "maroon",
        "color p3":  "forest_green", "color p4":  "dkorange",
        "color p5":  "teal",         "color p6":  "cranberry",
        "color p7":  "lavender",     "color p8":  "khaki",
        "color p9":  "sienna",       "color p10": "emidblue",
        "color p11": "emerald",      "color p12": "brown",
        "color p13": "erose",        "color p14": "gold",
        "color p15": "bluishgray",

        # The non-colour half of the promise.  These were absent, so a
        # fallback render differed from s2color in twelve translated
        # attributes, not just in provenance: no vertical grid
        # (draw_major_vgrid True -> False), grid lines at 0.8 rather than
        # 1.5, area and bar fills at 0.8 rather than opaque, and every font
        # size a step off (heading 14pt -> 13pt, text 11pt -> 10pt, note 8pt
        # -> 9pt).  "Recognisable" is the only reason this dict exists, so it
        # now carries s2color's own values for each.  Read from the shipped
        # dash-s2color.scheme, which is itself generated from Stata's
        # scheme-s2color.scheme by scripts/extract_scheme_truth.py.
        "color grid":             "#eaf2f3",
        "graphsize x":            "5.5",
        "graphsize y":            "4",
        "numticks_g horizontal_major": "5",
        "numticks_g vertical_major":   "5",
        "margin twoway":          "medsmall",
        # WP-30 P1.20b: Stata's margin ladder (scheme-s2color.scheme:195-205).
        "gsize sidemargin":       "relative3",
        "gsize medmargin":        "relative3p5",
        "gsize medsmmargin":      "relative2p2",
        "gsize medlgmargin":      "relative5",
        "gsize largemargin":      "relative8",
        "gsize vlargemargin":     "relative12",
        "gsize smallmargin":      "relative1p2",
        "gsize vsmallmargin":     "relative0p6",
        "gsize tinymargin":       "relative0p3",
        "gsize emargin":          "relative1p5",
        "gsize esubmargin":       "relative4",
        "gsize axis_title":       "medsmall",
        "gsize heading":          "large",
        "gsize note":             "small",
        "gsize text":             "medium",
        "gsize tick_label":       "medsmall",
        "linewidth major_grid":   "medium",
        "linewidth p":            "medium",
        "numstyle legend_cols":   "2",
        "clockdir legend_position": "6",
        "symbolsize p":           "medium",
        "intensity p":            "inten80",
        "yesno draw_major_grid":  "no",
        "yesno draw_major_hgrid": "no",
        "yesno draw_major_vgrid": "yes",

        # The directives Stata reads for the text boxes, the minor grid and
        # the legend grid, at s2color's values (scheme-s2color.scheme lines
        # 38, 136-158, 307-322, 1204-1205, 2114-2122).  Parsed since WP-16;
        # test_scheme_fallback_provenance holds this dict to the shipped
        # s2color attribute by attribute, so a directive the parser reads
        # has to be here too.
        "color text":             "black",
        "color body":             "black",
        "color small_body":       "black",
        "color subheading":       "black",
        "color axis_title":       "black",
        "color tick_label":       "black",
        "color key_label":        "black",
        "color foreground":       "black",
        "gsize subheading":       "medium",
        "gsize body":             "medsmall",
        "gsize small_body":       "small",
        "gsize plabel":           "small",
        "gsize key_label":        "medsmall",
        # WP-30 P1.24: the remaining text box styles' keys, s2color's.
        "gsize label":            "medsmall",
        "color label":            "black",
        "gsize small_label":      "small",
        "gsize filled_text":      "medsmall",
        "color filled_text":      "black",
        "gsize text_option":      "medsmall",
        "color text_option":      "black",
        "gsize reverse_big":      "large",
        "color reverse_big":      "dknavy",
        "color reverse_big_text": "white",
        "gsize matrix_label":     "medlarge",
        "color matrix_label":     "black",
        "gsize matrix_marklbl":   "small",
        "color matrix_marklbl":   "black",
        "gsize minortick_label":  "vsmall",
        "gsize tick_biglabel":    "medium",
        "color tick_biglabel":    "black",
        "gsize sts_risk_label":   "medsmall",
        "color sts_risk_label":   "black",
        "gsize sts_risk_title":   "medsmall",
        "color sts_risk_title":   "black",
        "gsize fpbody":           "11-pt",
        "color fpbody":           "black",
        "gsize fpcoltitle":       "11-pt",
        "color fpcoltitle":       "black",
        "gsize fpnulllefttext":   "11-pt",
        "color fpnulllefttext":   "black",
        "gsize fpnullrighttext":  "11-pt",
        "color fpnullrighttext":  "black",
        "gsize fpspacer":         "zero",
        "gsize pbarlabel":        "small",
        "gsize pboxlabel":        "small",
        "linewidth minor_grid":   "thin",
        "linewidth axisline":     "thin",
        "numstyle legend_rows":   "0",
        "yesno draw_minor_grid":  "no",
        "yesno draw_minor_hgrid": "no",
        "yesno draw_minor_vgrid": "no",

        # The reference line, the plot region's border and note()'s text
        # box, at s2color's effective values (S3 batch).
        "color xyline":           "cranberry",
        "linepattern xyline":     "solid",
        "linewidth xyline":       "medium",
        # gridlinestyle default's ends (WP-30 P1.21b): s2color :2164-2165.
        "yesno xyline_extend_low":  "yes",
        "yesno xyline_extend_high": "yes",
        "color plotregion_line":  "white",
        "linewidth plotregion":   "thin",
        "linepattern plotregion": "solid",
        "textboxstyle note":      "small_body",
        # A framed title's, subtitle's and caption's text box and the
        # margins of the four (WP-32 D-30.c): s2color's.
        "textboxstyle title":     "heading",
        "textboxstyle subtitle":  "subheading",
        "textboxstyle caption":   "body",
        "margin heading":         "vsmall",
        "margin body":            "vsmall",
        "margin small_body":      "vsmall",

        # A ci fit's band and its ci line style, at s2color's values
        # (scheme-s2color.scheme 352-358, 560-561, 1208-1211, 1272).
        "color ci_area":          "#c0c0c0",
        "color ci_arealine":      "#c0c0c0",
        "intensity ci_area":      "full",
        "linewidth ci_area":      "medium",
        "linepattern ci_area":    "solid",
        "color ci_line":          "#808080",
        "linewidth ci":           "medium",
        "linepattern ci":         "solid",
        "color ci2_area":         "#e5daa5",
        "color ci2_arealine":     "#e5daa5",
        "linewidth ci2_area":     "medium",
        "color histogram":        "#cac27e",
        "color histogram_line":   "#d7d29e",
        "intensity histogram":    "full",
        "linewidth histogram":    "medium",
        # graph bar's keys (WP-52 GB-4), at scheme-s2color.scheme's values:
        "relsize bar_gap":            "0pct",
        "relsize bar_groupgap":       "67pct",
        "relsize bar_supgroupgap":    "200pct",
        "relsize bar_outergap":       "20pct",
        "intensity bar":              "full",
        "intensity bar_line":         "full",
        "barlabelstyle bar":          "none",
        "barlabelpos bar":            "outside",
        "gsize barlabel_gap":         "tiny",
        "textboxstyle barlabel":      "small_label",
        "axisstyle bar_super":        "horizontal_nolinetick",
        "axisstyle bar_group":        "horizontal_notick",
        "axisstyle bar_var":          "horizontal_notick",
        "axisstyle bar_scale_horiz":  "horizontal_withgrid",
        "axisstyle dot_scale_horiz":  "horizontal_nogrid",
        "dottypestyle dot": "dot",
        "yesno swap_bar_scaleaxis": "no",
        "linestyle axis_withgrid": "foreground",
        "ticksetstyle major_horiz_withgrid": "major_horiz_default",
        "ticksetstyle major_vert_withgrid": "major_vert_default",
        "yesno swap_dot_scaleaxis": "no",
        "yesno swap_box_scaleaxis": "no",
        "axisstyle bar_scale_vert":   "vertical_withgrid",
        "margin bargraph":            "bargraph",
        "plotregionstyle bargraph":   "bargraph",
        # graph dot's keys (WP-52 GD-2), at scheme-s2color.scheme's values
        # (:50-52, :235-238, :150, :398):
        "numstyle dot_num_dots":      "100",
        "numstyle dot_extend_high":   "0",
        "numstyle dot_extend_low":    "0",
        "relsize dot_gap":            "neg100pct",
        "relsize dot_groupgap":       "0pct",
        "relsize dot_supgroupgap":    "67pct",
        "relsize dot_outergap":       "0pct",
        "gsize dot_rectangle":        "third_tiny",
        "color dot_area":             "#404040",
        # graph box's, graph pie's and graph matrix's keys (WP-53 SC-1),
        # at scheme-s2color.scheme's values:
        "relsize box_gap":            "33pct",
        "relsize box_groupgap":       "100pct",
        "relsize box_supgroupgap":    "200pct",
        "relsize box_outergap":       "20pct",
        "intensity box":              "inten50",
        "medtypestyle boxplot":       "line",
        "linestyle box_whiskers":     "ci",
        "linestyle box_median":       "refline",
        "markerstyle box_marker":     "refmarker",
        "symbol refmarker":           "circle",
        "symbolsize refmarker":       "medlarge",
        "color refmarker":            "#c10534",
        "margin boxgraph":            "bargraph",
        "margin hboxgraph":           "bargraph",
        "numstyle pie_angle":         "90",
        "yesno pie_clockwise":        "yes",
        "gsize pie_explode":          "medium",
        "gsize pielabel_gap":         "zero",
        "pielabelstyle default":      "none",
        "intensity pie":              "inten90",
        "margin piegraph":            "small",
        "margin piegraph_region":     "medsmall",
        "symbol matrix":              "circle",
        "symbolsize matrix":          "medium",
        "color matrix":               "#1a476f",
        "color mat_label_box":        "#d9e6eb",
        "yesno mat_label_box":        "yes",
        "color matrix_plotregion":    "#ffffff",
        "margin matrix_plotreg":      "small",
        "gsize matrix_mlblgap":       "half_tiny",
        "special matrix_slope1":      ".3",
        "special matrix_knot1":       "4",
        "special matrix_slope2":      "1",
        # The chrome (WP-30 P1.2a), at scheme-s2color.scheme's values:
        # anglestyle :1964-1965, linepattern :565-566, color tick :349-350,
        # linewidth tick :1206, gsize tick :153, tickposition :1892,
        # axisstyle :1821-1824, yesno alt_* :2167-2168, horizontal
        # :1775-1780, clockdir :1920-1923, system naturally_white :28.
        "anglestyle horizontal_tick": "horizontal",
        "anglestyle vertical_tick": "vertical",
        "linepattern major_grid": "solid",
        "linepattern minor_grid": "dot",
        "color tick": "black",
        "color minortick": "black",
        "linewidth tick": "thin",
        "gsize tick": "tiny",
        "tickposition axis_tick": "outside",
        "axisstyle horizontal_default": "horizontal_default",
        "axisstyle vertical_default": "vertical_default",
        "axisstyle horizontal_nogrid": "horizontal_nogrid",
        "axisstyle vertical_nogrid": "vertical_nogrid",
        "yesno alt_xaxes": "no",
        "yesno alt_yaxes": "no",
        # by() axes and keys (WP-30 P1.15c; scheme-s2color.scheme:338,
        # :729, :737, :1925-1954, :2191-2210).
        "clockdir by_legend_position": "6",
        "gridringstyle by_legend_ring": "3",
        "clockdir zyx2legend_position": "3",
        "gridringstyle zyx2legend_ring": "4",
        "yesno by_edgelabel": "yes",
        "yesno by_outer_xaxes": "yes", "yesno by_outer_yaxes": "yes",
        "yesno by_outer_xtitles": "yes", "yesno by_outer_ytitles": "yes",
        "yesno by_indiv_xaxes": "no", "yesno by_indiv_yaxes": "no",
        "yesno by_indiv_xlabels": "yes", "yesno by_indiv_ylabels": "yes",
        "yesno by_indiv_xticks": "yes", "yesno by_indiv_yticks": "yes",
        "yesno by_indiv_xtitles": "no", "yesno by_indiv_ytitles": "no",
        "yesno by_indiv_as_whole": "no",
        "margin by_indiv": "small",
        "margin subheading": "vsmall",
        "color bylabel_outline": "#d9e6eb",
        "color by_label_fill": "#d9e6eb",
        # text()'s text box (WP-30 P1.10; scheme-s2color.scheme).
        "gsize text_option": "medsmall",  # noqa: F601  # the later entry is the one in force; S60 found the repeat and kept it (no behaviour change)
        "color text_option": "#000000",  # noqa: F601  # the later entry is the one in force; S60 found the repeat and kept it (no behaviour change)
        "color text_option_line": "#000000",
        "color text_option_fill": "#d9e6eb",
        # The title boxes' frame (WP-43 LT-8; scheme-s2color.scheme:329,
        # :904 and style/linestyle-foreground.style).
        "color textbox": "#d9e6eb",
        "color textbox_line": "#000000",
        "linewidth textbox_line": "thin",
        "compass2dir text_option": "center",
        "yesno text_option": "no",
        "linewidth text_option": "thin",
        "margin text_option": "zero",
        "horizontal text_option": "center",
        "vertical_text text_option": "middle",
        "horizontal heading": "center",
        "horizontal subheading": "center",
        "horizontal body": "center",
        "horizontal small_body": "center",
        "clockdir title_position": "12",
        "clockdir subtitle_position": "12",
        "clockdir note_position": "7",
        "clockdir caption_position": "7",
        "system naturally_white": "1",
        # Named styles (WP-30 S36): every key the style table reads, at
        # s2color's values (scheme-s2color.scheme; scheme_truth.json
        # "named_style_directives").
        # The p-chain steps those keys stop at (scheme.class), as
        # dash-s2color.scheme carries them.
        "linepattern p": "solid",
        "linewidth pbar": "thin",
        "symbol p": "circle",
        "color ci2_symbol": "#cac27e",
        "color ci_symbol": "#808080",
        "color clegend_line": "#000000",
        "color cvcvline": "#ff0000",
        "color cvlsline": "#000000",
        "color cvseline": "#0000ff",
        "color dot_arealine": "#808080",
        "color dot_line": "#808080",
        "color dotmarkline": "#000000",
        "color dots": "#000000",
        "color fp_line": "#1a476f",
        "color fpall": "#55752f",
        "color fpall_line": "#55752f",
        "color fpesinside_line": "#e37e00",
        "color fpesrefline": "#c10534",
        "color fpgraph": "#ffffff",
        "color fpgrp_line": "#90353b",
        "color fphrule": "#000000",
        "color fpnullrefline": "#808080",
        "color fpspacer": "none",
        "color hrule": "#000000",
        "color matplotregion_line": "#000000",
        "color matrixmarkline": "#1a476f",
        "color pieline": "none",
        "color refline": "#2d6d66",
        "color refmarkline": "#000000",
        "color reverse_big_line": "#1a476f",
        "color sunflower": "#0000ff",
        "color sunflowerdb": "#ff7f00",
        "color sunflowerdf": "#000000",
        "color sunflowerlb": "#eaffaa",
        "color sunflowerlf": "#804000",
        "color text_option_line": "#000000",  # noqa: F601  # the later entry is the one in force; S60 found the repeat and kept it (no behaviour change)
        "color zyx2": "#000000",
        "intensity background": "inten100",
        "intensity foreground": "inten100",
        "linepattern axisline": "solid",
        "linepattern background": "solid",
        "linepattern clegend": "solid",
        "linepattern cvcvline": "solid",
        "linepattern cvlsline": "solid",
        "linepattern cvseline": "solid",
        "linepattern dendrogram": "solid",
        "linepattern dot": "solid",
        "linepattern dot_area": "solid",
        "linepattern dotmark": "solid",
        "linepattern dots": "solid",
        "linepattern foreground": "solid",
        "linepattern fp": "solid",
        "linepattern fpall": "solid",
        "linepattern fpesrefline": "solid",
        "linepattern fpgrp": "solid",
        "linepattern fphrule": "solid",
        "linepattern fpnullrefline": "solid",
        "linepattern fpspacer": "blank",
        "linepattern grid": "solid",
        "linepattern histogram": "solid",
        "linepattern hrule": "solid",
        "linepattern legend": "solid",
        "linepattern matrix_plotregion": "solid",
        "linepattern matrixmark": "solid",
        "linepattern minortick": "solid",
        "linepattern pie": "solid",
        "linepattern pmark": "solid",
        "linepattern refline": "solid",
        "linepattern refmarker": "solid",
        "linepattern sunflower": "solid",
        "linepattern text_option": "solid",
        "linepattern tick": "solid",
        "linepattern zyx2": "solid",
        "linewidth background": "thin",
        "linewidth clegend": "thin",
        "linewidth cvcvline": "thin",
        "linewidth cvlsline": "thin",
        "linewidth cvseline": "thin",
        "linewidth dendrogram": "medium",
        "linewidth dot_area": "medium",
        "linewidth dot_line": "medthick",
        "linewidth dotmark": "thin",
        "linewidth dots": "vvthin",
        "linewidth foreground": "thin",
        "linewidth fp": "medium",
        "linewidth fpall": "medium",
        "linewidth fpesrefline": "thin",
        "linewidth fpgrp": "medium",
        "linewidth fphrule": "medium",
        "linewidth fpnullrefline": "thin",
        "linewidth fpspacer": "medium",
        "linewidth grid": "medium",
        "linewidth hrule": "medium",
        "linewidth legend": "thin",
        "linewidth matrix_plotregion": "thin",
        "linewidth matrixmark": "medium",
        "linewidth medium": "medium",
        "linewidth minortick": "thin",
        "linewidth pie": "medium",
        "linewidth refline": "medium",
        "linewidth refmarker": "medium",
        "linewidth reverse_big": "thin",
        "linewidth text_option": "thin",  # noqa: F601  # the later entry is the one in force; S60 found the repeat and kept it (no behaviour change)
        "linewidth zyx2": "medium",
        "symbol ci": "circle",
        "symbol ci2": "circle",
        "symbol histogram": "circle",
        "symbolsize ci": "medium",
        "symbolsize ci2": "medium",
        "symbolsize histogram": "medlarge",
        "symbolsize parrow": "medium",
    }

    # The named-style table (WP-30 P1.14b; register P1.14.1, IR-14): each
    # style file's set lines for the names style_bundle resolves, as
    # (attr, "scheme"|"literal", key-or-token), transcribed from StataNow
    # 19.5's ado/base/style (plan E7) by scripts/extract_scheme_truth.py
    # (_meta.style_files) and held equal to it by test_style_names.py.  A
    # key keeps Stata's "#", replaced only by a validated plot number 1-15;
    # a style name typed by a user is matched against these sets and never
    # used as a path, a format or a _props key.  label, dots, connect,
    # align, angle, back* and fill are not transcribed (D-36f).
    _STYLE_TABLE: "dict[str, dict[str, tuple]]" = {
        "seriesstyle": {
            "ci": (
                ("marker", "scheme", "ci"),
                ("line", "scheme", "ci"),
                ("area", "scheme", "ci"),
            ),
            "ci2": (
                ("marker", "scheme", "ci2"),
                ("line", "scheme", "ci2"),
                ("area", "scheme", "ci2"),
            ),
            "histogram": (
                ("marker", "scheme", "histogram"),
                ("line", "scheme", "histogram"),
                ("area", "scheme", "histogram"),
            ),
            "p#line": (
                ("marker", "scheme", "p#"),
                ("line", "scheme", "p#line"),
                ("area", "scheme", "p#"),
            ),
            "p#bar": (
                ("marker", "scheme", "p#"),
                ("line", "scheme", "p#connect"),
                ("area", "scheme", "p#bar"),
            ),
            "p#area": (
                ("marker", "scheme", "p#"),
                ("line", "scheme", "p#connect"),
                ("area", "scheme", "p#area"),
            ),
            "p#box": (
                ("marker", "scheme", "p#box"),
                ("line", "scheme", "p#connect"),
                ("area", "scheme", "p#box"),
            ),
            "p#dot": (
                ("marker", "scheme", "p#dot"),
                ("line", "scheme", "p#connect"),
                ("area", "scheme", "p#"),
            ),
            "p#arrow": (
                ("marker", "scheme", "p#arrow"),
                ("line", "scheme", "p#arrowline"),
                ("area", "scheme", "p#"),
            ),
        },
        "markerstyle": {
            "ci": (
                ("symbol", "scheme", "ci"),
                ("size", "scheme", "ci"),
                ("fillcolor", "scheme", "ci_symbol"),
                ("linestyle", "scheme", "ci"),
            ),
            "ci2": (
                ("symbol", "scheme", "ci2"),
                ("size", "scheme", "ci2"),
                ("fillcolor", "scheme", "ci2_symbol"),
                ("linestyle", "scheme", "ci2"),
            ),
            "histogram": (
                ("symbol", "scheme", "histogram"),
                ("size", "scheme", "histogram"),
                ("fillcolor", "scheme", "histogram"),
                ("linestyle", "scheme", "histogram"),
            ),
            "none": (
                ("symbol", "literal", "none"),
                ("size", "scheme", "symbol"),
                ("fillcolor", "scheme", "symbol"),
                ("linestyle", "scheme", "symbol"),
            ),
            "p#box": (
                ("symbol", "scheme", "p#box"),
                ("size", "scheme", "p#box"),
                ("fillcolor", "scheme", "p#boxmarkfill"),
                ("linestyle", "scheme", "p#boxmark"),
            ),
            "p#dot": (
                ("symbol", "scheme", "p#dot"),
                ("size", "scheme", "p#dot"),
                ("fillcolor", "scheme", "p#dotmarkfill"),
                ("linestyle", "scheme", "p#dotmark"),
            ),
            "p#arrow": (
                ("symbol", "scheme", "p#arrow"),
                ("size", "scheme", "p#arrow"),
                ("fillcolor", "scheme", "p#arrowfill"),
                ("linestyle", "scheme", "p#arrow"),
            ),
        },
        "areastyle": {
            "background": (
                ("linestyle", "scheme", "background"),
                ("shadestyle", "scheme", "background"),
            ),
            "ci": (
                ("linestyle", "scheme", "ci_area"),
                ("shadestyle", "scheme", "ci"),
            ),
            "ci2": (
                ("linestyle", "scheme", "ci2_area"),
                ("shadestyle", "scheme", "ci2"),
            ),
            "foreground": (
                ("linestyle", "scheme", "foreground"),
                ("shadestyle", "scheme", "foreground"),
            ),
            "histogram": (
                ("linestyle", "scheme", "histogram"),
                ("shadestyle", "scheme", "histogram"),
            ),
            "none": (
                ("linestyle", "literal", "none"),
                ("shadestyle", "literal", "none"),
            ),
            "p#area": (
                ("linestyle", "scheme", "p#area"),
                ("shadestyle", "scheme", "p#area"),
            ),
            "p#bar": (
                ("linestyle", "scheme", "p#bar"),
                ("shadestyle", "scheme", "p#bar"),
            ),
            "p#box": (
                ("linestyle", "scheme", "p#box"),
                ("shadestyle", "scheme", "p#box"),
            ),
        },
        "shadestyle": {
            "background": (
                ("color", "scheme", "background"),
                ("intensity", "scheme", "background"),
            ),
            "ci": (
                ("color", "scheme", "ci_area"),
                ("intensity", "scheme", "ci_area"),
            ),
            "ci2": (
                ("color", "scheme", "ci2_area"),
                ("intensity", "scheme", "ci_area"),
            ),
            "foreground": (
                ("color", "scheme", "foreground"),
                ("intensity", "scheme", "foreground"),
            ),
            "histogram": (
                ("color", "scheme", "histogram"),
                ("intensity", "scheme", "histogram"),
            ),
            "none": (
                ("color", "literal", "none"),
                ("intensity", "literal", "inten100"),
            ),
            "p#area": (
                ("color", "scheme", "p#area"),
                ("intensity", "scheme", "p#area"),
            ),
            "p#bar": (
                ("color", "scheme", "p#bar"),
                ("intensity", "scheme", "p#bar"),
            ),
            "p#box": (
                ("color", "scheme", "p#box"),
                ("intensity", "scheme", "p#box"),
            ),
        },
        "linestyle": {
            "axisline": (
                ("width", "scheme", "axisline"),
                ("color", "scheme", "axisline"),
                ("pattern", "scheme", "axisline"),
            ),
            "background": (
                ("width", "scheme", "background"),
                ("color", "scheme", "background"),
                ("pattern", "scheme", "background"),
            ),
            "ci": (
                ("width", "scheme", "ci"),
                ("color", "scheme", "ci_line"),
                ("pattern", "scheme", "ci"),
            ),
            "ci2": (
                ("width", "scheme", "ci"),
                ("color", "scheme", "ci_line"),
                ("pattern", "scheme", "ci"),
            ),
            "ci2_area": (
                ("width", "scheme", "ci2_area"),
                ("color", "scheme", "ci2_arealine"),
                ("pattern", "scheme", "ci_area"),
            ),
            "ci_area": (
                ("width", "scheme", "ci_area"),
                ("color", "scheme", "ci_arealine"),
                ("pattern", "scheme", "ci_area"),
            ),
            "clegend": (
                ("width", "scheme", "clegend"),
                ("color", "scheme", "clegend_line"),
                ("pattern", "scheme", "clegend"),
            ),
            "cvcvline": (
                ("width", "scheme", "cvcvline"),
                ("color", "scheme", "cvcvline"),
                ("pattern", "scheme", "cvcvline"),
            ),
            "cvlsline": (
                ("width", "scheme", "cvlsline"),
                ("color", "scheme", "cvlsline"),
                ("pattern", "scheme", "cvlsline"),
            ),
            "cvseline": (
                ("width", "scheme", "cvseline"),
                ("color", "scheme", "cvseline"),
                ("pattern", "scheme", "cvseline"),
            ),
            "dendrogram": (
                ("width", "scheme", "dendrogram"),
                ("color", "scheme", "p1"),
                ("pattern", "scheme", "dendrogram"),
            ),
            "dot": (
                ("width", "scheme", "foreground"),
                ("color", "scheme", "foreground"),
                ("pattern", "literal", "dot"),
            ),
            "dotchart": (
                ("width", "scheme", "dot_line"),
                ("color", "scheme", "dot_line"),
                ("pattern", "scheme", "dot"),
            ),
            "dotchart_area": (
                ("width", "scheme", "dot_area"),
                ("color", "scheme", "dot_arealine"),
                ("pattern", "scheme", "dot_area"),
            ),
            "dotmark": (
                ("width", "scheme", "dotmark"),
                ("color", "scheme", "dotmarkline"),
                ("pattern", "scheme", "dotmark"),
            ),
            "dots": (
                ("width", "scheme", "dots"),
                ("color", "scheme", "dots"),
                ("pattern", "scheme", "dots"),
            ),
            "editor": (
                ("width", "literal", "thin"),
                ("color", "literal", "black"),
                ("pattern", "literal", "solid"),
            ),
            "foreground": (
                ("width", "scheme", "foreground"),
                ("color", "scheme", "foreground"),
                ("pattern", "scheme", "foreground"),
            ),
            "foreground_center": (
                ("width", "scheme", "foreground"),
                ("color", "scheme", "foreground"),
                ("pattern", "scheme", "foreground"),
            ),
            "fpall": (
                ("width", "scheme", "fpall"),
                ("color", "scheme", "fpall_line"),
                ("pattern", "scheme", "fpall"),
            ),
            "fpall_area": (
                ("width", "scheme", "fpall"),
                ("color", "scheme", "fpall_line"),
                ("pattern", "scheme", "fpall"),
            ),
            "fpci": (
                ("width", "scheme", "fp"),
                ("color", "scheme", "fp_line"),
                ("pattern", "scheme", "fp"),
            ),
            "fpcumul": (
                ("width", "scheme", "fpall"),
                ("color", "scheme", "fpall"),
                ("pattern", "scheme", "fpall"),
            ),
            "fpes": (
                ("width", "scheme", "fp"),
                ("color", "scheme", "fp_line"),
                ("pattern", "scheme", "fp"),
            ),
            "fpesinside": (
                ("width", "scheme", "fp"),
                ("color", "scheme", "fpesinside_line"),
                ("pattern", "scheme", "fp"),
            ),
            "fpesrefline": (
                ("width", "scheme", "fpesrefline"),
                ("color", "scheme", "fpesrefline"),
                ("pattern", "scheme", "fpesrefline"),
            ),
            "fpgraph": (
                ("width", "scheme", "foreground"),
                ("color", "scheme", "fpgraph"),
                ("pattern", "literal", "solid"),
            ),
            "fpgrp": (
                ("width", "scheme", "fpgrp"),
                ("color", "scheme", "fpgrp_line"),
                ("pattern", "scheme", "fpgrp"),
            ),
            "fpgrp_area": (
                ("width", "scheme", "fpgrp"),
                ("color", "scheme", "fpgrp_line"),
                ("pattern", "scheme", "fpgrp"),
            ),
            "fphrule": (
                ("width", "scheme", "fphrule"),
                ("color", "scheme", "fphrule"),
                ("pattern", "scheme", "fphrule"),
            ),
            "fpnullrefline": (
                ("width", "scheme", "fpnullrefline"),
                ("color", "scheme", "fpnullrefline"),
                ("pattern", "scheme", "fpnullrefline"),
            ),
            "fpspacer": (
                ("width", "scheme", "fpspacer"),
                ("color", "scheme", "fpspacer"),
                ("pattern", "scheme", "fpspacer"),
            ),
            "grid": (
                ("width", "scheme", "grid"),
                ("color", "scheme", "grid"),
                ("pattern", "scheme", "grid"),
            ),
            "grid_foreground": (
                ("width", "scheme", "major_grid"),
                ("color", "scheme", "foreground"),
                ("pattern", "literal", "solid"),
            ),
            "histogram": (
                ("width", "scheme", "histogram"),
                ("color", "scheme", "histogram_line"),
                ("pattern", "scheme", "histogram"),
            ),
            "hrule": (
                ("width", "scheme", "hrule"),
                ("color", "scheme", "hrule"),
                ("pattern", "scheme", "hrule"),
            ),
            "legend": (
                ("width", "scheme", "legend"),
                ("color", "scheme", "legend_line"),
                ("pattern", "scheme", "legend"),
            ),
            "major_grid": (
                ("width", "scheme", "major_grid"),
                ("color", "scheme", "major_grid"),
                ("pattern", "scheme", "major_grid"),
            ),
            "mat_label_box": (
                ("width", "scheme", "foreground"),
                ("color", "scheme", "foreground"),
                ("pattern", "scheme", "foreground"),
            ),
            "matrix_plotregion": (
                ("width", "scheme", "matrix_plotregion"),
                ("color", "scheme", "matplotregion_line"),
                ("pattern", "scheme", "matrix_plotregion"),
            ),
            "matrixmark": (
                ("width", "scheme", "matrixmark"),
                ("color", "scheme", "matrixmarkline"),
                ("pattern", "scheme", "matrixmark"),
            ),
            "medforeground": (
                ("width", "scheme", "medium"),
                ("color", "scheme", "foreground"),
                ("pattern", "scheme", "foreground"),
            ),
            "minor_grid": (
                ("width", "scheme", "minor_grid"),
                ("color", "scheme", "minor_grid"),
                ("pattern", "scheme", "minor_grid"),
            ),
            "minortick": (
                ("width", "scheme", "minortick"),
                ("color", "scheme", "minortick"),
                ("pattern", "scheme", "minortick"),
            ),
            "none": (
                ("width", "scheme", "foreground"),
                ("color", "literal", "none"),
                ("pattern", "literal", "solid"),
            ),
            "p#area": (
                ("width", "scheme", "p#area"),
                ("color", "scheme", "p#arealine"),
                ("pattern", "scheme", "p#area"),
            ),
            "p#arrow": (
                ("width", "scheme", "p#arrow"),
                ("color", "scheme", "p#arrow"),
                ("pattern", "scheme", "p#arrow"),
            ),
            "p#arrowline": (
                ("width", "scheme", "p#arrowline"),
                ("color", "scheme", "p#arrowline"),
                ("pattern", "scheme", "p#arrowline"),
            ),
            "p#bar": (
                ("width", "scheme", "p#bar"),
                ("color", "scheme", "p#barline"),
                ("pattern", "scheme", "p#bar"),
            ),
            "p#box": (
                ("width", "scheme", "p#box"),
                ("color", "scheme", "p#boxline"),
                ("pattern", "scheme", "p#box"),
            ),
            "p#boxmark": (
                ("width", "scheme", "p#boxmark"),
                ("color", "scheme", "p#boxmarkline"),
                ("pattern", "scheme", "p#boxmark"),
            ),
            "p#dotmark": (
                ("width", "scheme", "p#dotmark"),
                ("color", "scheme", "p#dotmarkline"),
                ("pattern", "scheme", "p#dotmark"),
            ),
            "p#line": (
                ("width", "scheme", "p#lineplot"),
                ("color", "scheme", "p#lineplot"),
                ("pattern", "scheme", "p#lineplot"),
            ),
            "p#mark": (
                ("width", "scheme", "p#mark"),
                ("color", "scheme", "p#markline"),
                ("pattern", "scheme", "p#mark"),
            ),
            "p#other": (
                ("width", "scheme", "p#other"),
                ("color", "scheme", "p#otherline"),
                ("pattern", "scheme", "p#other"),
            ),
            "p#solid": (
                ("width", "scheme", "p#solid"),
                ("color", "scheme", "p#mark"),
                ("pattern", "literal", "solid"),
            ),
            "pie": (
                ("width", "scheme", "pie"),
                ("color", "scheme", "pieline"),
                ("pattern", "scheme", "pie"),
            ),
            "plotregbg": (
                ("width", "scheme", "background"),
                ("color", "scheme", "plotregion"),
                ("pattern", "scheme", "background"),
            ),
            "plotregion": (
                ("width", "scheme", "plotregion"),
                ("color", "scheme", "plotregion_line"),
                ("pattern", "scheme", "plotregion"),
            ),
            "refline": (
                ("width", "scheme", "refline"),
                ("color", "scheme", "refline"),
                ("pattern", "scheme", "refline"),
            ),
            "refmarker": (
                ("width", "scheme", "refmarker"),
                ("color", "scheme", "refmarkline"),
                ("pattern", "scheme", "refmarker"),
            ),
            "reverse_big": (
                ("width", "scheme", "reverse_big"),
                ("color", "scheme", "reverse_big_line"),
                ("pattern", "literal", "solid"),
            ),
            "solid": (
                ("width", "scheme", "medium"),
                ("color", "scheme", "foreground"),
                ("pattern", "scheme", "foreground"),
            ),
            "sunflower": (
                ("width", "scheme", "p1"),
                ("color", "scheme", "sunflower"),
                ("pattern", "scheme", "sunflower"),
            ),
            "sunflowerdb": (
                ("width", "scheme", "medium"),
                ("color", "scheme", "sunflowerdb"),
                ("pattern", "scheme", "sunflower"),
            ),
            "sunflowerdf": (
                ("width", "scheme", "medium"),
                ("color", "scheme", "sunflowerdf"),
                ("pattern", "scheme", "sunflower"),
            ),
            "sunflowerlb": (
                ("width", "scheme", "medium"),
                ("color", "scheme", "sunflowerlb"),
                ("pattern", "scheme", "sunflower"),
            ),
            "sunflowerlf": (
                ("width", "scheme", "medium"),
                ("color", "scheme", "sunflowerlf"),
                ("pattern", "scheme", "sunflower"),
            ),
            "symbol": (
                ("width", "scheme", "medium"),
                ("color", "scheme", "foreground"),
                ("pattern", "scheme", "foreground"),
            ),
            "text_option": (
                ("width", "scheme", "text_option"),
                ("color", "scheme", "text_option_line"),
                ("pattern", "scheme", "text_option"),
            ),
            "tick": (
                ("width", "scheme", "tick"),
                ("color", "scheme", "tick"),
                ("pattern", "scheme", "tick"),
            ),
            "wide_background": (
                ("width", "literal", "medthick"),
                ("color", "scheme", "background"),
                ("pattern", "scheme", "background"),
            ),
            "xyline": (
                ("width", "scheme", "xyline"),
                ("color", "scheme", "xyline"),
                ("pattern", "scheme", "xyline"),
            ),
            "yxline": (
                ("width", "scheme", "xyline"),
                ("color", "scheme", "xyline"),
                ("pattern", "scheme", "xyline"),
            ),
            "zyx2": (
                ("width", "scheme", "zyx2"),
                ("color", "scheme", "zyx2"),
                ("pattern", "scheme", "zyx2"),
            ),
        },
    }
    # Every style file of the four option classes (_meta.style_known): a
    # name here outside the table is Stata's but not drawn by dash (D-36c).
    _STYLE_KNOWN: "dict[str, frozenset]" = {
        "seriesstyle": frozenset((
            "ci", "ci2", "dendrogram", "editor", "fpall", "fpallarrow",
            "fpallci", "fpci", "fpciarrow", "fpcumul", "fpes", "fpesinside",
            "fpgrp", "fpgrparrow", "fpgrpci", "fpgrps", "histogram",
            "ilabel", "line_circle", "matrix", "p#", "p#area", "p#arrow",
            "p#bar", "p#box", "p#dot", "p#line", "p#pie",
        )),
        "markerstyle": frozenset((
            "ci", "ci2", "dots", "ed_arrow", "editor", "fpall", "fpallarrow",
            "fpallci", "fpci", "fpciarrow", "fpcumul", "fpes", "fpesinside",
            "fpgrp", "fpgrparrow", "fpgrpci", "fpgrps", "histogram",
            "ilabel", "matrix", "none", "p#", "p#arrow", "p#box", "p#dot",
            "refmarker", "star", "sunflower",
        )),
        "areastyle": frozenset((
            "background", "boxed_bg", "ci", "ci2", "clegend_inner",
            "clegend_outer", "clegend_preg", "dendrogram", "dotchart",
            "foreground", "fpall", "fpciarea", "fpgraph", "fpgrp",
            "fpspacer", "histogram", "legend", "matrix_plotregion", "none",
            "outline", "p#", "p#area", "p#bar", "p#box", "p#pie",
            "plotregion", "sunflower", "sunflowerdb", "sunflowerlb",
        )),
        "linestyle": frozenset((
            "axisline", "background", "ci", "ci2", "ci2_area", "ci_area",
            "clegend", "cvcvline", "cvlsline", "cvseline", "dendrogram",
            "dot", "dotchart", "dotchart_area", "dotmark", "dots", "editor",
            "foreground", "foreground_center", "fpall", "fpall_area", "fpci",
            "fpcumul", "fpes", "fpesinside", "fpesrefline", "fpgraph",
            "fpgrp", "fpgrp_area", "fphrule", "fpnullrefline", "fpspacer",
            "grid", "grid_foreground", "histogram", "hrule", "legend",
            "major_grid", "mat_label_box", "matrix_plotregion", "matrixmark",
            "medforeground", "minor_grid", "minortick", "none", "p#",
            "p#area", "p#arrow", "p#arrowline", "p#bar", "p#box",
            "p#boxmark", "p#dotmark", "p#line", "p#mark", "p#other",
            "p#solid", "pie", "plotregbg", "plotregion", "refline",
            "refmarker", "reverse_big", "solid", "sunflower", "sunflowerdb",
            "sunflowerdf", "sunflowerlb", "sunflowerlf", "symbol",
            "text_option", "tick", "wide_background", "xyline", "yxline",
            "zyx2",
        )),
    }
    # twoway's default attributes for a name it does not know, measured
    # over all 26 schemes (plan E9.3): series and marker p1, line the
    # scheme's foreground line, area its background area.
    _STYLE_DEFAULT: "dict[str, str]" = {
        "seriesstyle": "p1", "markerstyle": "p1",
        "linestyle": "foreground", "areastyle": "background"}
    #: style_bundle's class tokens; a series.* token is the named
    #: seriesstyle's marker, line or area (D-36b).
    _STYLE_CLASS: "dict[str, str]" = {
        "marker": "markerstyle", "line": "linestyle", "area": "areastyle",
        "series.marker": "seriesstyle", "series.line": "seriesstyle",
        "series.area": "seriesstyle"}
    #: The class each transcribed attr is read in: a style class (a hop,
    #: D-36h) or a scheme class (a leaf).
    _STYLE_ATTR: "dict[str, dict[str, str]]" = {
        "seriesstyle": {"marker": "markerstyle", "line": "linestyle",
                        "area": "areastyle"},
        "markerstyle": {"symbol": "symbol", "size": "symbolsize",
                        "fillcolor": "color", "linestyle": "linestyle"},
        "areastyle": {"linestyle": "linestyle", "shadestyle": "shadestyle"},
        "shadestyle": {"color": "color", "intensity": "intensity"},
        "linestyle": {"width": "linewidth", "color": "color",
                      "pattern": "linepattern"},
    }

    #: D80 batch 18 (BUGS.md "pcarrow mstyle(ci) draws open heads where
    #: twoway draws none"): the arrowhead of a named markerstyle other
    #: than p#, as twoway's class holds it (.style.marker.backsize and
    #: .angle, measured 22nov2026, arrowhead_scheme_truth.json named-*;
    #: not transcribed from Stata's files, D-36f): the ``symbolsize`` key
    #: its back size reads -- ``#`` the plot number; p#box's and p#dot's
    #: read ``symbolsize p#``, markerstyle p#'s size, not p#box (scheme
    #: zarrownm), and ci2's reads ci's -- and its half-angle in degrees,
    #: None for markerstyle p#'s (``anglestyle ci`` is not read).  ci,
    #: ci2, histogram and none have angle 0: a barbed head is a filled
    #: polygon with A, B and C on the axis, of no area, drawn with no ink.
    #: p#arrow's back size is ``parrowbarb``, zero in every shipped scheme,
    #: and a style file of the user's own is barbed 0; neither is here.
    _STYLE_MARKER_HEAD: "dict[str, tuple]" = {
        "ci": ("ci", 0.0), "ci2": ("ci", 0.0),
        "histogram": ("histback", 0.0), "none": ("backsymbol", 0.0),
        "p#box": ("p#", None), "p#dot": ("p#", None),
    }

    @classmethod
    def fallback(cls) -> "SchemeParser":
        """Return a usable scheme without reading any file.

        Used only when scheme resolution has already failed — this must never
        raise, because it is the last line of defence before a render aborts.
        """
        inst = cls.__new__(cls)
        inst._props = dict(cls._FALLBACK_PROPS)
        # _FALLBACK_PROPS mirrors s2color, so that is what this renders as;
        # is_fallback records that no file was read, which the name alone
        # cannot express.
        inst.name = "s2color"
        inst.is_fallback = True
        inst._init_properties()
        return inst

    @classmethod
    def resolve_or_fallback(cls, name: str, context: str,
                            ado_dirs: "tuple[str, ...] | list[str]" = ()
                            ) -> "SchemeParser":
        """Build a SchemeParser for *name*, degrading instead of raising.

        Tries *name*, then the package default, then an in-memory fallback.
        Emits a UserWarning naming the directories searched when it has to
        fall all the way back, since that means the install is incomplete.
        *ado_dirs* is the ado-path a scheme dash does not ship is looked
        for along (WP-30 P1.25b); a file found there but refused by a read
        guard is noted as not read.
        """

        for idx, candidate in enumerate((name, "s2color")):
            if not candidate:
                continue
            try:
                return cls(candidate, ado_dirs=ado_dirs)
            except (ValueError, OSError) as exc:
                if idx == 0 and "it was not read" in str(exc):
                    warnings.warn(
                        f"dash: scheme {candidate!r} was not read for "
                        f"{context}; using s2color. ({exc})",
                        UserWarning,
                        stacklevel=3,
                    )
                elif idx == 0:
                    # Stata returns rc 0 here and prints
                    #   note: scheme X not found, using s2color
                    # so dash does not abort either -- but it must not be
                    # silent, or scheme(typo) renders s2color and looks
                    # like the scheme was applied.
                    warnings.warn(
                        f"dash: scheme {candidate!r} was not found for "
                        f"{context}; using s2color. Supported schemes: "
                        f"{', '.join(sorted(cls._BUILTIN_NAMES))}. "
                        f"({exc})",
                        UserWarning,
                        stacklevel=3,
                    )
                continue
        warnings.warn(
            f"dash: no scheme file could be resolved for {context} (searched "
            f"{', '.join(cls._SCHEME_SEARCH_DIRS)}"
            + (f", {os.path.join(cls._PLUS_ROOT, '<letter>')}"
               if cls._PLUS_ROOT else "")
            + "). Falling back to built-in "
            "defaults. dash's shipped dash-<name>.scheme files appear to be "
            "missing — reinstall dash or run dash_setup.",
            UserWarning,
            stacklevel=3,
        )
        return cls.fallback()

    # Stata gsize keyword -> CSS pt string.
    #
    # These are Stata's OWN numbers, read from /Applications/StataNow/ado/
    # base/style/gsize-<name>.style, each of which states its point size in a
    # comment ("* 8 pt based on a 4 inch high graph") beside the relative
    # value it sets.  Six of the previous fourteen entries disagreed with
    # them -- tiny was 7pt against Stata's 4, vsmall 8 against 6, small 9
    # against 8, large 13 against 14, vlarge 15 against 16, huge 18 against
    # 20 -- so a scheme asking for small text got a size Stata never
    # specifies.  Two more were corrected under WP-16: minuscule is
    # gsize-minuscule.style's 1pt (relative 0.3472, not half_tiny's
    # 0.6944), and vhuge is gsize-vhuge.style's 28pt, not 24.
    #: WP-30 P1.20b: twoway's 28 marginstyles (style/margin-<name>.style,
    #: StataNow 19.5) as (left, right, bottom, top): a ladder name, 0, or
    #: ("pt", n) for an ``n-pt`` size.  Pinned against
    #: test/fixtures/margin_truth.json ``_meta.marginstyles``.
    _MARGINSTYLES: "dict[str, tuple]" = {
        "zero": (0, 0, 0, 0),
        "tiny": ("tinymargin",) * 4,
        "vsmall": ("vsmallmargin",) * 4,
        "small": ("smallmargin",) * 4,
        "medsmall": ("medsmmargin",) * 4,
        "medium": ("medmargin",) * 4,
        "medlarge": ("medlgmargin",) * 4,
        "large": ("largemargin",) * 4,
        "vlarge": ("vlargemargin",) * 4,
        "left": ("sidemargin", 0, 0, 0),
        "right": (0, "sidemargin", 0, 0),
        "bottom": (0, 0, "sidemargin", 0),
        "top": (0, 0, 0, "sidemargin"),
        "sides": ("medmargin", "medmargin", 0, 0),
        "top_bottom": (0, 0, "medmargin", "medmargin"),
        "allsides-ms": ("medmargin", "medmargin", "smallmargin",
                        "smallmargin"),
        "bargraph": ("medmargin", "medmargin", 0, "medmargin"),
        "horiz_bargraph": (0, "medmargin", "medmargin", "medmargin"),
        "ebargraph": ("emargin", "emargin", 0, "emargin"),
        "esubhead": ("medsmmargin", "medsmmargin", "esubmargin", 0),
        "2-pt": (("pt", 2.0),) * 4,
        "3-pt": (("pt", 3.0),) * 4,
        "4-pt": (("pt", 4.0),) * 4,
        "10-pt": (("pt", 10.0),) * 4,
        "side-2-pt": (("pt", 2.0), ("pt", 2.0), 0, 0),
        "side-3-pt": (("pt", 3.0), ("pt", 3.0), 0, 0),
        "side-4-pt": (("pt", 4.0), ("pt", 4.0), 0, 0),
        "vside-2-pt": (0, 0, ("pt", 2.0), ("pt", 2.0)),
    }
    #: The ladder's keys and s2color's values, in relative units.
    _MARGIN_LADDER: "dict[str, float]" = {
        "sidemargin": 3.0, "medmargin": 3.5, "medsmmargin": 2.2,
        "medlgmargin": 5.0, "largemargin": 8.0, "vlargemargin": 12.0,
        "smallmargin": 1.2, "vsmallmargin": 0.6, "tinymargin": 0.3,
        "emargin": 1.5, "esubmargin": 4.0}

    def margin_sides(self, name):
        """A marginstyle *name*'s four sides ``[left, right, bottom, top]``
        (WP-30 P1.20b): each in relative units (% of min(W, H)) through
        this scheme's margin ladder, or ``("pt", n)`` for a point size;
        None for a name twoway does not know.  Exact lower-case names
        only: twoway notes ``L`` (measured)."""
        sides = self._MARGINSTYLES.get(str(name or ""))
        if sides is None:
            # WP-45 ST-7: a margin-<name>.style file's four numbers.
            alt = self.leaf_value("margin", name)
            if alt is None:
                return None
            return [float(t) for t in alt.split()]
        lad = getattr(self, "margin_ladder", None) or self._MARGIN_LADDER
        out = []
        for v in sides:
            if isinstance(v, tuple):
                out.append(v)
            elif isinstance(v, str):
                out.append(float(lad.get(v, self._MARGIN_LADDER[v])))
            else:
                out.append(float(v))
        return out

    _GSIZE_PT: dict[str, str] = {
        "zero":        "0pt",
        "minuscule":   "1pt",    # relative 0.3472
        "quarter_tiny": "1pt",   # relative 0.3472
        "third_tiny":  "1pt",    # relative 0.4630
        "half_tiny":   "2pt",    # relative 0.6944
        "tiny":        "4pt",
        "vsmall":      "6pt",
        "small":       "8pt",
        "medsmall":    "10pt",
        "medium":      "11pt",
        "medlarge":    "12pt",
        "large":       "14pt",
        "vlarge":      "16pt",
        "huge":        "20pt",
        "vhuge":       "28pt",
        "ehuge":       "32pt",
    }

    # A bare number in a `gsize' directive is a Stata relative size: 100 =
    # the graph's smaller dimension.  The keyword table above is stated at
    # Stata's 4-inch reference (medium 3.8194 = 11pt), so the numeric
    # branch uses the same reference, OptionTranslator.PT_PER_RS.
    #: The largest text size a numeric gsize may ask for.  Bokeh's FontSize
    #: property takes any CSS length, so the bound is dash's: a 1000pt
    #: glyph is taller than the graph.
    _GSIZE_MAX_PT: float = 1000.0
    #: The most rows or columns a scheme's legend grid may ask for.  Stata
    #: draws at most one key per plot and dash has no limit of its own, so
    #: the bound only refuses the absurd (`numstyle legend_rows 1000').
    _LEGEND_GRID_MAX: int = 100

    # Stata symbolsize keyword -> points at Stata's 4-inch reference, from
    # /Applications/StataNow/ado/base/style/symbolsize-<name>.style (a
    # relative size, 100 = the graph's smaller dimension, times 2.88pt).
    # This is NOT the gsize ladder: `symbolsize medium' is 1.52778 relative
    # (4.4pt), where `gsize medium' is 3.8194 (11pt).  _markersize_px used
    # to read the keyword through _GSIZE_PT, so stcolor's `small' and
    # economist's `large' kept the text ratios rather than the marker ones.
    _SYMBOLSIZE_PT: dict[str, float] = {
        "zero":     0.0,
        "vtiny":    0.29,
        "tiny":     1.0,
        "vsmall":   1.5,
        "small":    3.0,
        "medsmall": 3.6,
        "medium":   4.4,
        "medlarge": 5.6,
        "large":    7.0,
        "vlarge":   9.0,
        "huge":     14.0,
        "vhuge":    16.0,
        "ehuge":    32.0,
    }

    # Marker diameter in Bokeh screen pixels of Stata's medium marker
    # (1.52778 rs) on dash's one unit for every class (WP-30 P1.12a, IR-1):
    # 1 rs = 2.88pt = 3.84px at the 4-inch reference, so 5.8667px.  Every
    # scheme symbolsize is read through OptionTranslator.resolve_size on
    # the same unit, so an explicit msize(medium) is this very float.
    _MARKER_PX_ANCHOR: float = 1.52778 * 2.88 * 4.0 / 3.0
    _MARKER_PX_ANCHOR_PT: float = 4.4

    # Stata intensity keyword → float 0–1
    _INTENSITY: dict[str, float] = {
        "inten0":   0.0,  "inten10":  0.10, "inten20":  0.20,
        "inten30":  0.30, "inten40":  0.40, "inten50":  0.50,
        "inten60":  0.60, "inten70":  0.70, "inten80":  0.80,
        "inten90":  0.90, "inten100": 1.0,  "full":     1.0,
        # Stata's other two intensity styles (/Applications/StataNow/ado/
        # base/style/intensity-inten200.style and intensity-max.style,
        # `set val 200' and `set val 999999'): exactly 14 names.  max is
        # 999999 percent, 9999.99 as a fraction (WP-31 E12).
        "inten200": 2.0,  "max":      9999.99,
    }

    #: The most bytes a scheme file may hold (WP-30 P1.25b, M7).  BASE's
    #: largest is 72,668 and the largest of 129 third-party files in one
    #: PLUS/s is 106,413, so this is ten times the largest measured.
    _MAX_SCHEME_BYTES: int = 1_048_576
    #: The longest scheme name looked for: an 80-character name plus
    #: ``.scheme``.
    _MAX_SCHEME_NAME_CHARS: int = 87
    #: WP-31 E10: the classes whose style files are read
    #: (``style/<class>-<name>.style``), and the reader's bounds: at most
    #: 200 lines of at most 400 bytes from a file (Stata's longest of the
    #: 161 option-class files has 21 lines), 400 files in the memo.
    #: WP-44 AX-14/AX-8: the axis option's tickstyle, ticksetstyle and
    #: gridstyle files too (SchemeParser.axis_style_tokens); WP-44 AX-9:
    #: xscale()/yscale() style()'s axisstyle files
    #: (SchemeParser.axis_scale_style_tokens).  WP-45 ST-7: the seven
    #: leaf classes' files (``SchemeParser.leaf_value``); ST-15: color
    #: files (``leaf_value``) and textboxstyle files (``textbox_style``).
    _STYLE_FILE_CLASSES: "tuple[str, ...]" = (
        "seriesstyle", "markerstyle", "areastyle", "linestyle", "shadestyle",
        "tickstyle", "ticksetstyle", "gridstyle", "axisstyle",
        "linepattern", "linewidth", "symbolsize", "gsize", "intensity",
        "anglestyle", "margin", "color", "textboxstyle")
    #: The leaf classes ``leaf_value`` reads (WP-45 ST-7, ST-15).
    _LEAF_CLASSES: "tuple[str, ...]" = (
        "linepattern", "linewidth", "symbolsize", "gsize", "intensity",
        "anglestyle", "margin", "color")
    _STYLE_FILE_MAX_LINES: int = 200
    _STYLE_FILE_MAX_LINE_BYTES: int = 400
    _STYLE_FILE_MEMO_MAX: int = 400
    #: A style file's ``set <attr> [scheme] [<value>]`` line; a value is a
    #: style name or a number, never a path (no slash, no dot run).
    #: WP-45 ST-7: or a quoted list of numbers, as a linepattern file's
    #: ``set pattern "4 1 .1 1"`` and a color file's ``set rgb "26 71
    #: 111"`` write theirs (the quotes are dropped; ``""`` is solid).
    _STYLE_SET_RE = re.compile(
        r"^\s*set\s+([A-Za-z_][A-Za-z0-9_]{0,40})(?:\s+(scheme))?"
        r"(?:\s+([A-Za-z_][A-Za-z0-9_#]{0,40}|[0-9]{0,8}\.?[0-9]{1,8}"
        r'|"[0-9.]{1,12}(?: [0-9.]{1,12}){0,15}"|""))?'
        r"\s*$")
    #: What a scheme NAME may not hold (M7, register P1.25.4): any blank,
    #: a C0 or C1 control character or DEL, a slash or backslash, a colon,
    #: a double quote, a backtick or a dollar sign.  A scheme is named,
    #: never given as a path.  Measured (p6/p7): twoway finds
    #: scheme-a+b.scheme, scheme-.x.scheme, scheme--x.scheme and
    #: scheme-x.y.scheme, so those stay names; it notes `scheme my theme
    #: not found' although scheme-my theme.scheme exists.  dash.ado's gate
    #: refuses the same set with ustrregexm's [\s\p{Cc}].
    _SCHEME_NAME_BAD = re.compile("[\\s\\x00-\\x1f\\x7f-\\x9f/\\\\:\"\x60$]")

    def __init__(self, scheme_name: str = "s2color",
                 ado_dirs: "tuple[str, ...] | list[str]" = ()) -> None:
        raw = (scheme_name or "s2color").strip()
        # The directories Stata's findfile walks, in its order (dash.ado's
        # _dash_scheme_dirs, through build_options["scheme_dirs"]).  Empty
        # for a spec built without dash.ado: the working directory and the
        # package directory are walked instead (_ado_candidates).
        self._ado_dirs: "tuple[str, ...]" = tuple(ado_dirs or ())
        path = self._resolve_path(raw)
        raw_props = self._parse_file(path, _visited=set())
        self._props = raw_props
        # Which scheme this actually is.  Callers had no way to ask, so
        # nothing could check that scheme() had been honoured, and a silent
        # fallback was indistinguishable from a successful resolution.  A
        # shipped name read from its dash-<name>.scheme is <name>; a user's
        # own file keeps its file name, dash- prefix or not.
        # Stata's scheme-NAME.scheme is the scheme NAME, the name c(scheme)
        # shows (WP-30 P1.25b).
        shipped = self._shipped_base(raw)
        if (shipped is not None
                and os.path.basename(path) == self._shipped_file(shipped)):
            self.name: str = shipped
        else:
            self.name = os.path.splitext(os.path.basename(path))[0]
            if self.name.lower().startswith("scheme-"):
                self.name = self.name[len("scheme-"):]
        self.is_fallback: bool = False
        # WP-31 E10: the leaf values and class directives Stata's own
        # scheme-<name>.scheme declares and dash's copy does not, read
        # along the ado-path for a shipped name, kept as "@stata <key>"
        # for the style resolver alone (_style_leaf).
        for k, v in self._stata_scheme_props(
                shipped if shipped is not None else self.name).items():
            if k not in self._props:
                self._props["@stata " + k] = v
        self._init_properties()
        # WP-31 C8c: a scheme dash does not ship carries its own colorvar()
        # default, worked out here where its files are read, as a key.
        if shipped is None:
            _zd = _dash_zyx2_derive(self)
            if _zd:
                self._props["@stata zyx2default"] = _zd

    # ------------------------------------------------------------------
    # Path resolution
    # ------------------------------------------------------------------

    @staticmethod
    def _shipped_file(base: str) -> str:
        """The file name dash ships scheme *base* under (WP-28)."""
        return "dash-%s.scheme" % base

    @classmethod
    def _shipped_base(cls, name: str) -> "str | None":
        """*name* as one of the twenty-six shipped names, bare or with
        ``.scheme`` in any case, or None."""
        base = (name or "").strip()
        if os.sep in base or "/" in base:
            return None
        if base.lower().endswith(".scheme"):
            base = base[:-len(".scheme")]
        base = base.lower()
        return base if base in cls._BUILTIN_NAMES else None

    @classmethod
    def _installed_letter_dir(cls, name: str) -> "str | None":
        """The install directory that would hold *name*, or None.

        Returns a directory ONLY for one of the twenty-six names dash ships, and
        only on an installed tree.  That is the whole of the narrowing: the
        join's second component is one of twenty-six literals matching
        ``^[a-z][a-z0-9_]*$``, so no caller string can steer it out of
        _PLUS_ROOT, and a letter directory is never offered for a name dash
        does not ship.  The letter directories are SHARED -- every package
        whose files start with the same letter installs into them -- so
        resolving an arbitrary name there would expose other packages' files.
        """
        if cls._PLUS_ROOT is None:
            return None
        if cls._shipped_base(name) is None:
            return None
        # Every shipped file is dash-<name>.scheme, so Stata files it in d/.
        return os.path.join(cls._PLUS_ROOT, "d")

    @classmethod
    def can_resolve(cls, name: str,
                    ado_dirs: "tuple[str, ...] | list[str]" = ()) -> bool:
        """Whether :meth:`_resolve_path` would find *name*.

        True for a shipped scheme and for a scheme Stata's findfile would
        find along *ado_dirs* (``scheme-NAME.scheme``, then
        ``NAME.scheme``; the working directory and the package directory
        when *ado_dirs* is empty) that passes the read guards; False for a
        name no file answers to and for one that fails the name rule or a
        guard (``../x``, an absolute path, a link out of its directory, a
        file over the size cap).  Quiet: no warning and no exception
        either way.

        ``_resolve_scheme_name`` asks this before it reports a name as
        unknown, so the gate and the parser cannot disagree about what
        resolves.  They used to: the gate refused any unknown name that did
        not end in ".scheme" before the parser's bare-name branch could
        look in the working directory, while the per-graph swap called the
        parser directly and found the file -- a bare name was drawn on the
        figure and refused for the page chrome.
        """
        return not cls.unresolved_reason(name, ado_dirs)

    @classmethod
    def unresolved_reason(cls, name: str,
                          ado_dirs: "tuple[str, ...] | list[str]" = ()
                          ) -> str:
        """``""`` when :meth:`_resolve_path` finds *name* along *ado_dirs*,
        else why not (the error's text, or ``"no name"``).  Quiet: a probe
        built with ``__new__`` resolves the path and reads no file."""
        raw = (name or "").strip()
        if not raw:
            return "no name"
        # _resolve_path reads only class state and _ado_dirs.  A bare
        # instance keeps its instance signature, which test_installed_layout
        # calls directly.
        probe = cls.__new__(cls)
        probe._ado_dirs = tuple(ado_dirs or ())
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                probe._resolve_path(raw)
        except (ValueError, OSError) as exc:
            return str(exc) or "not found"
        return ""

    @classmethod
    def _scheme_name_ok(cls, name: str) -> bool:
        """Whether *name* may be looked for as a scheme: 1 to 87
        characters, no ``..`` and nothing ``_SCHEME_NAME_BAD`` matches
        (WP-30 P1.25b, M7, P1.25.4)."""
        return (0 < len(name) <= cls._MAX_SCHEME_NAME_CHARS
                and ".." not in name
                and cls._SCHEME_NAME_BAD.search(name) is None)

    def _resolve_path(self, name: str) -> str:
        """The file scheme *name* is read from, found as Stata finds it.

        A shipped name, bare or with ``.scheme`` in any case, is dash's
        ``dash-<name>.scheme`` (``_shipped_path``) at BASE's place on the
        ado-path (WP-45 ST-10): a file of that name in a directory before
        BASE (``adopath ++``) is findfile's first hit and is read
        (``_before_base_path``); one after BASE replaces nothing.  Any
        other name must pass the name
        rule, and is then looked for as Stata's ``setscheme`` looks
        (scheme.class:172-173): ``scheme-NAME.scheme``, then
        ``NAME.scheme``, in each directory of the ado-path and its
        first-letter subdirectory (``_ado_candidates``).  The first file
        that exists decides, as findfile's first hit does; ``_admit``
        refuses it when it is not a contained regular file under the size
        cap, and the walk does not go on.
        """
        name = (name or "").strip()
        shipped = self._shipped_base(name)
        if shipped is not None:
            user = self._before_base_path(name)
            if user is not None:
                return user
            return self._shipped_path(name, shipped)
        safe = self._safe_name(name)
        if not self._scheme_name_ok(name):
            raise ValueError(
                f"dash scheme: path '{safe}' resolves outside allowed "
                "directories: a scheme is named, never given as a path (no "
                "blank, quote, slash, backslash, colon or '..').")
        for root, path in self._ado_candidates(name):
            if os.path.exists(path):
                return self._admit(root, path, safe)
        raise ValueError(
            f"dash: scheme '{safe}' not found. Built-in schemes: "
            f"{', '.join(sorted(self._BUILTIN_NAMES))}. A scheme of your "
            "own is found as Stata finds it: scheme-NAME.scheme, then "
            "NAME.scheme, in a directory on the ado-path.")

    def _ado_base_index(self) -> "int | None":
        """The position of Stata's BASE on the ado-path, or None: the first
        directory whose ``s/`` holds ``scheme.class``, the class that reads
        every scheme (WP-45 ST-10).  None with no ado-path."""
        for i, d in enumerate(tuple(getattr(self, "_ado_dirs", ()) or ())):
            try:
                if os.path.isfile(os.path.join(d, "s", "scheme.class")):
                    return i
            except (OSError, ValueError, TypeError):
                continue
        return None

    def _before_base_path(self, name: str) -> "str | None":
        """The file a shipped *name* is read from when a directory before
        BASE holds ``scheme-NAME.scheme`` or ``NAME.scheme`` (findfile's
        first hit, admitted by ``_admit``), else None (WP-45 ST-10).  With
        no BASE on the ado-path (a spec built without dash.ado) None, so
        the translation stands."""
        k = self._ado_base_index()
        if not k or not self._scheme_name_ok(name):
            return None
        before = tuple(self._ado_dirs)[:k]
        for root, path in self._ado_candidates(name):
            if root in before and os.path.exists(path):
                return self._admit(root, path, self._safe_name(name))
        return None

    def _shipped_path(self, name: str, shipped: str) -> str:
        """The ``dash-<shipped>.scheme`` file a shipped *name* is read from:
        beside the renderer, else where a ``net install`` put it.  Never a
        working-directory file (WP-30 P1.25b: twoway's BASE comes first)."""
        search_dirs = list(self._SCHEME_SEARCH_DIRS)
        candidates = [
            os.path.abspath(os.path.join(d, self._shipped_file(shipped)))
            for d in search_dirs
        ]

        # Security: a resolved path must lie within an allowed directory.
        # Loop-invariant, so computed once.
        allowed = [os.path.abspath(d) for d in search_dirs]
        real_allowed = [os.path.realpath(d) for d in allowed]

        for candidate in candidates:
            in_allowed = any(
                candidate.startswith(d + os.sep) or candidate == d
                for d in allowed
            )
            if not in_allowed:
                raise ValueError(
                    f"dash scheme: path '{name}' resolves outside allowed "
                    "directories (dash's shipped dash-<name>.scheme "
                    "files)."
                )
            # Security: also validate the *realpath* so that symlinks pointing
            # outside allowed directories are rejected.
            real_candidate = os.path.realpath(candidate)
            real_in_allowed = any(
                real_candidate.startswith(rd + os.sep) or real_candidate == rd
                for rd in real_allowed
            )
            if not real_in_allowed:
                raise ValueError(
                    f"dash scheme: path '{name}' resolves via symlink outside "
                    "allowed directories (dash's shipped "
                    "dash-<name>.scheme files). "
                    "Symlinks pointing to external paths are not permitted."
                )
            if os.path.isfile(candidate):
                return candidate

        # Last resort: the file where a `net install' put it.  Checking one
        # path against its own directory keeps the reachable set to the
        # twenty-six shipped files (BUG-51).
        installed_dir = self._installed_letter_dir(name)
        if installed_dir is not None:
            candidate = os.path.join(installed_dir, self._shipped_file(shipped))
            if os.path.isfile(candidate):
                real_dir = os.path.realpath(installed_dir)
                if os.path.realpath(candidate).startswith(real_dir + os.sep):
                    return candidate
                # The file is there but points outside its own directory.
                # Falling through silently would hide a tampered install, so
                # say so and let the caller's fallback take over.
                warnings.warn(
                    f"dash: the installed scheme file for {name!r} at "
                    f"{candidate} resolves outside {installed_dir} and was "
                    "not read. Reinstall dash.",
                    UserWarning,
                    stacklevel=3,
                )

        raise ValueError(
            f"dash: scheme '{self._safe_name(name)}' not found. "
            f"Built-in schemes: {', '.join(sorted(self._BUILTIN_NAMES))}. "
            "dash's shipped dash-<name>.scheme file is missing; reinstall "
            "dash."
        )

    def _ado_candidates(self, name: str) -> "list[tuple[str, str]]":
        """``(directory, path)`` pairs in the order Stata's findfile tries
        them (measured, E9): every directory for ``scheme-NAME.scheme``,
        then every directory for ``NAME.scheme`` (form-major), each
        directory followed by its subdirectory named by the file name's
        first character as written.  A ``dash-`` name is the user's own
        file in the working directory only.  With no ado-path (a spec built
        without dash.ado) the working directory and the package directory
        are walked."""
        low = name.lower()
        if low.startswith("dash-"):
            dirs: "tuple[str, ...]" = (os.getcwd(),)
        else:
            dirs = tuple(getattr(self, "_ado_dirs", ()) or ())
            if not dirs:
                dirs = (os.getcwd(),) + tuple(self._SCHEME_SEARCH_DIRS)
        if low.endswith(".scheme"):
            forms: "tuple[str, ...]" = (name,)
        elif low.startswith("dash-"):
            forms = (name + ".scheme",)
        else:
            forms = ("scheme-" + name + ".scheme", name + ".scheme")
        return [(d, p) for f in forms for d in dirs
                for p in (os.path.join(d, f), os.path.join(d, f[0], f))]

    def _admit(self, root: str, path: str, safe: str) -> str:
        """*path*, the first file found for scheme *safe* under *root*, if
        it may be read: its real path inside *root*'s, a regular file, at
        most ``_MAX_SCHEME_BYTES``.  Otherwise ValueError, naming the file
        and never a directory.  The checked file's (device, inode) is
        recorded, so ``_read_scheme_lines`` refuses a file swapped in
        after this check."""
        real_root = os.path.realpath(root)
        real = os.path.realpath(path)
        base = self._safe_name(os.path.basename(path))
        if not real.startswith(real_root + os.sep):
            raise ValueError(
                f"dash scheme: '{base}' for scheme '{safe}' resolves via "
                "symlink outside allowed directories (the directory it was "
                "found in); it was not read.")
        if not os.path.isfile(real):
            raise ValueError(
                f"dash scheme: '{base}' for scheme '{safe}' is not a regular "
                "file; it was not read.")
        # The identity is taken before the size is asked, so a file swapped
        # in from here on is caught when it is opened.
        st = os.stat(real)
        if os.path.getsize(real) > self._MAX_SCHEME_BYTES:
            raise ValueError(
                f"dash scheme: '{base}' for scheme '{safe}' is larger than "
                "1,048,576 bytes; it was not read.")
        admitted = getattr(self, "_admitted", None)
        if admitted is None:
            admitted = self._admitted = {}
        admitted[path] = (st.st_dev, st.st_ino)
        return path

    @classmethod
    def _read_scheme_lines(cls, path: str,
                           expect: "tuple[int, int] | None" = None,
                           max_lines: "int | None" = None,
                           max_line_bytes: "int | None" = None
                           ) -> "list[str]":
        """The lines of scheme file *path*, read as data and bounded.

        Opened without blocking and checked on the open descriptor: a
        regular file, the very file ``_admit`` checked when *expect* is
        given, and at most ``_MAX_SCHEME_BYTES`` (at most one byte more is
        read).  The lines and their numbers are ``readlines()``'s with
        universal newlines.  A style file is read with *max_lines* (the
        lines past it are not returned) and *max_line_bytes* (a longer
        line is returned empty), WP-31 E10."""
        import stat as _stat
        base = cls._safe_name(os.path.basename(path))
        try:
            with open(path, "rb", opener=lambda p, fl: os.open(
                    p, fl | getattr(os, "O_NONBLOCK", 0))) as fh:
                st = os.fstat(fh.fileno())
                if not _stat.S_ISREG(st.st_mode):
                    raise ValueError(
                        f"dash scheme: '{base}' is not a regular file; it "
                        "was not read.")
                if expect is not None and \
                        (st.st_dev, st.st_ino) != tuple(expect):
                    raise ValueError(
                        f"dash scheme: '{base}' changed after it was "
                        "checked; it was not read.")
                data = fh.read(cls._MAX_SCHEME_BYTES + 1)
        except OSError as exc:
            raise ValueError(
                f"dash: cannot read scheme file '{path}': {exc}") from exc
        if len(data) > cls._MAX_SCHEME_BYTES:
            raise ValueError(
                f"dash scheme: '{base}' is larger than 1,048,576 bytes; it "
                "was not read.")
        lines = (data.decode("utf-8", errors="replace")
                 .replace("\r\n", "\n").replace("\r", "\n").split("\n"))
        if max_lines is not None:
            lines = lines[:max(0, int(max_lines))]
        if max_line_bytes is not None:
            lines = [ln if len(ln.encode("utf-8")) <= max_line_bytes else ""
                     for ln in lines]
        return lines

    # ------------------------------------------------------------------
    # File parsing
    # ------------------------------------------------------------------

    #: How many "(note: scheme X not found, using s2color)" warnings one
    #: parse may raise.  Each distinct name is noted once; past this many,
    #: one last warning says how many more there were, so a hostile file of
    #: 10,000 distinct unresolvable #include lines cannot flood the log.
    _MAX_INCLUDE_NOTES: int = 10

    def _parse_file(self, path: str, _visited: set[str],
                    _depth: int = 0,
                    _memo: "dict[str, dict[str, str]] | None" = None,
                    _notes: "dict[str, Any] | None" = None,
                    ) -> dict[str, str]:
        """Parse one .scheme file and return a flat key→value dict.

        An ``#include`` is spliced in WHERE IT STANDS, as Stata's setscheme
        does: it runs ``.setscheme , scheme(<name>)`` at that line, and a
        later assignment to a key overwrites an earlier one.  So a directive
        below an #include overrides the included scheme, and one ABOVE it is
        overwritten by it (measured 24sep2026: `color p1 red' then `#include
        s2color' strokes p1 #1A476F in Stata).  An #include that resolves
        nowhere is not skipped: Stata includes s2color in its place and
        prints "(note: scheme X not found, using s2color)", rc 0, and so does
        this (``_include``).

        Bounded three ways.  At most ``_MAX_SCHEME_INCLUDE_DEPTH`` files
        deep: a chain of 1,500 distinct files raised RecursionError out of
        here, which resolve_or_fallback does not catch (measured 23sep2026,
        WP-20).  *_visited* is the chain of files being read, so a file that
        includes itself, directly or through others, reads as empty at the
        repeat.  And each file is read and parsed once per top-level parse
        (*_memo*): a repeated #include splices the parsed dict again, so a
        file with 10,000 #include lines, or a diamond of includes 32 deep,
        costs one parse per distinct file, never one per path through them.
        """
        real = os.path.realpath(path)
        if real in _visited:
            return {}   # circular include guard
        if _memo is None:
            _memo = {}
        if _notes is None:
            _notes = {}
        if real in _memo:
            return _memo[real]
        _visited.add(real)
        try:
            props = self._parse_lines(path, _visited, _depth, _memo, _notes)
        finally:
            _visited.discard(real)
        _memo[real] = props
        return props

    @staticmethod
    def _scheme_tokens(line: str) -> "list[str]":
        """Tokenise one scheme-file line the way Stata's own
        ``scheme.class`` (:189-226) does: tabs become blanks, then
        ``tokenize``.  A run of non-blank characters is one token; a
        double-quoted string (``"..."``) or a compound-quoted string
        (`` `"..."' ``) is one token with its quotes removed and its inner
        whitespace runs collapsed to a single blank; either quote form left
        unclosed reads to the end of the line, as ``_textbox_string_end``
        does for a textbox string.  Measured 24sep2026:
        ``symbolsize p small *medium`` tokenises as four tokens and the
        value ``_parse_lines`` stores is ``small`` (an earlier reading of
        the same grammar is ``scripts/extract_scheme_truth.py``'s
        ``SchemeResolver._load``, :207-262).

        dash's comment rule compares the first CHARACTER of the line
        (``*foo`` is a comment here), where Stata's own reader compares the
        first TOKEN; that has been dash's behaviour since this parser was
        written and no shipped or measured scheme depends on the
        difference, so this function does not narrow it.

        Bounded by the line's own length: one left-to-right scan with an
        index, never a backtracking regex over scheme-file text.
        """
        line = line.replace("\t", " ")
        tokens: "list[str]" = []
        i, n = 0, len(line)
        while i < n:
            while i < n and line[i] == " ":
                i += 1
            if i >= n:
                break
            if line[i] == "`" and i + 1 < n and line[i + 1] == '"':
                end = line.find('"\'', i + 2)
                inner = line[i + 2:] if end == -1 else line[i + 2:end]
                i = n if end == -1 else end + 2
                tokens.append(" ".join(inner.split()))
            elif line[i] == '"':
                end = line.find('"', i + 1)
                inner = line[i + 1:] if end == -1 else line[i + 1:end]
                i = n if end == -1 else end + 1
                tokens.append(" ".join(inner.split()))
            else:
                j = i
                while j < n and line[j] != " ":
                    j += 1
                tokens.append(line[i:j])
                i = j
        return tokens

    def _warn_unreadable_scheme_line(self, path: str, lineno: int,
                                     text: str,
                                     _notes: "dict[str, Any]") -> None:
        """One bounded warning for a line ``_scheme_tokens`` cannot read as
        a ``styletype element style`` directive: named once, with its file
        and line number, under the same ``_MAX_INCLUDE_NOTES`` bound
        ``_include`` uses for its own notes.  Nothing is stored for such a
        line.  The file's basename and the echoed line are both bounded
        and printable (``_safe_name``, F-10): a hostile line or file name
        cannot put control characters or a megabyte into the log.
        """
        seen = _notes.get("\0badlines", 0)
        _notes["\0badlines"] = seen + 1
        if seen < self._MAX_INCLUDE_NOTES:
            warnings.warn(
                f"dash scheme: line {lineno} of "
                f"'{self._safe_name(os.path.basename(path))}' is not a "
                f"`styletype element style' directive and was skipped: "
                f"{self._safe_name(text)}",
                UserWarning, stacklevel=3)
        elif seen == self._MAX_INCLUDE_NOTES:
            warnings.warn(
                f"dash scheme: more lines in "
                f"'{self._safe_name(os.path.basename(path))}' could not "
                "be read; no more are noted.", UserWarning, stacklevel=3)

    def _parse_lines(self, path: str, _visited: set[str], _depth: int,
                     _memo: "dict[str, dict[str, str]]",
                     _notes: "dict[str, Any]") -> dict[str, str]:
        """The body of ``_parse_file``: read *path* and apply its lines in
        order, splicing each #include in at its line.

        A directive's value is its THIRD token with its quotes removed, as
        Stata's own ``scheme.class`` reads it (:189-226); a two-token line
        sets a class default and any token after the third is ignored, as
        Stata ignores it.  ``sequence`` and ``label`` lines are skipped, as
        Stata skips them.  A line ``_scheme_tokens`` cannot read as such a
        directive is named once, bounded, and nothing is stored for it.
        """
        props: dict[str, str] = {}
        # Bounded, regular-file-only, and the very file _admit checked
        # (WP-30 P1.25b).
        lines = self._read_scheme_lines(
            path, expect=getattr(self, "_admitted", {}).get(path))

        for lineno, raw_line in enumerate(lines, 1):
            line = raw_line.replace("\t", " ").strip()
            if not line or line.startswith("*") or line.startswith("//"):
                continue

            # #include directive -- the included scheme's keys land here, so
            # later lines win over it and it wins over earlier ones.
            if line.startswith("#include"):
                parts = line.split(None, 1)
                if len(parts) != 2:
                    self._warn_unreadable_scheme_line(path, lineno, line,
                                                      _notes)
                    continue
                parent_name = parts[1].strip()
                if _depth + 1 >= _MAX_SCHEME_INCLUDE_DEPTH:
                    warnings.warn(
                        f"dash scheme: '#include "
                        f"{self._safe_name(parent_name)}' in "
                        f"'{os.path.basename(path)}' is nested more than "
                        f"{_MAX_SCHEME_INCLUDE_DEPTH} files deep; it and "
                        f"the files it includes are not read.",
                        UserWarning, stacklevel=2)
                    continue
                done = _notes.get("\0includes", 0)
                _notes["\0includes"] = done + 1
                if done >= _MAX_SCHEME_INCLUDES:
                    if done == _MAX_SCHEME_INCLUDES:
                        warnings.warn(
                            f"dash scheme: more than "
                            f"{_MAX_SCHEME_INCLUDES} #include lines; "
                            f"from '#include {self._safe_name(parent_name)}' in "
                            f"'{os.path.basename(path)}' on, they are "
                            "not read.", UserWarning, stacklevel=2)
                    continue
                props.update(self._include(
                    parent_name, path, _visited, _depth, _memo, _notes))
                continue

            tokens = self._scheme_tokens(line)
            if tokens[0] in ("sequence", "label"):
                continue
            if len(tokens) < 2:
                self._warn_unreadable_scheme_line(path, lineno, line, _notes)
                continue
            if len(tokens) == 2:
                props[tokens[0]] = tokens[1]
            else:
                props[tokens[0] + " " + tokens[1]] = tokens[2]

        return props

    def _include(self, name: str, from_path: str, _visited: set[str],
                 _depth: int, _memo: "dict[str, dict[str, str]]",
                 _notes: "dict[str, Any]") -> dict[str, str]:
        """The properties ``#include <name>`` in *from_path* contributes.

        *name* resolves as ``scheme()`` does (``_resolve_path``: along the
        ado-path, with its name rule and read guards).  When it resolves
        nowhere -- or to a path or a file a guard refuses -- Stata's rule applies: s2color stands in its
        place, and a warning says so in Stata's words, "(note: scheme X not
        found, using s2color)" (measured 24sep2026, `#include w26nosuch':
        that note, rc 0, s2color drawn at 5.5 x 4in).  Where even s2color
        cannot be read (an install without its dash-<name>.scheme files), the in-memory
        ``_FALLBACK_PROPS``, which mirror it, stand in.
        """
        path, reason = self._resolve_cached(name, _notes)
        _sb = self._shipped_base(name)
        if path is not None and _sb is not None and \
                os.path.realpath(path) in _visited:
            # WP-45 ST-10: a user's file of a shipped name that includes
            # that name reads dash's translation there, as BASE's file
            # would be read, never itself.
            path = self._shipped_path(name, _sb)
        if path is not None:
            # WP-31 C8c: the shipped schemes a user scheme includes, in
            # order, for its colorvar() default (_dash_zyx2_derive).
            if _sb is not None:
                self.__dict__.setdefault("_included_shipped", []).append(_sb)
            try:
                return self._parse_file(path, _visited, _depth + 1, _memo,
                                        _notes)
            except ValueError as exc:
                reason = str(exc)
        safe = self._safe_name(name)
        seen = _notes.setdefault("\0count", 0)
        if safe not in _notes:
            _notes[safe] = 1
            _notes["\0count"] = seen + 1
            if seen < self._MAX_INCLUDE_NOTES:
                if "outside allowed directories:" in reason:
                    where = "; a scheme is named, never given as a path"
                elif "it was not read" in reason:
                    where = "; it was not read"
                else:
                    where = ""
                warnings.warn(
                    f"dash scheme: (note: scheme {safe} not found, using "
                    f"s2color) -- '#include {safe}' in "
                    f"'{os.path.basename(from_path)}'{where}.",
                    UserWarning, stacklevel=3)
            elif seen == self._MAX_INCLUDE_NOTES:
                warnings.warn(
                    f"dash scheme: more #include lines in "
                    f"'{os.path.basename(from_path)}' name schemes that "
                    "were not found; each uses s2color, and no more are "
                    "noted.", UserWarning, stacklevel=3)
        path, _why = self._resolve_cached("s2color", _notes)
        if path is not None:
            try:
                return self._parse_file(path, _visited, _depth + 1, _memo,
                                        _notes)
            except ValueError:
                pass
        return dict(self._FALLBACK_PROPS)

    @staticmethod
    def _safe_name(name: str) -> str:
        """An #include name as a warning may print it.  The name is file
        text: printable characters only, and at most 80 of them, so a
        hostile line cannot put control characters or a megabyte into the
        log."""
        return "".join(ch for ch in name if ch.isprintable())[:80]

    def _resolve_cached(self, name: str, _notes: "dict[str, Any]"
                        ) -> "tuple[str | None, str]":
        """``(path, "")`` for a name ``_resolve_path`` resolves, or ``(None,
        reason)``, remembered for the rest of the parse: 10,000 #include
        lines naming one scheme resolve it once (and the s2color that
        stands in for each unresolvable one, once)."""
        key = "\0path:" + name
        if key not in _notes:
            try:
                _notes[key] = (self._resolve_path(name), "")
            except ValueError as exc:
                _notes[key] = (None, str(exc))
        return _notes[key]

    # ------------------------------------------------------------------
    # Property extraction
    # ------------------------------------------------------------------

    def _color(self, key: str, default: str = "#000000") -> str:
        """The hex of a scheme colour, as ``_color_alpha`` reads it.

        An ABSENT key is silent inheritance: *default*.  A PRESENT key is
        read with Stata's colour grammar in scheme context (WP-30 P1.13a):
        an unknown or wrong-case name draws black with one warning, a
        malformed number draws white silently, as twoway draws them.  (The
        warning matters: stcolor once drew every series black because
        ``color p1 stc1`` could not be read and nothing said so.)
        """
        return self._color_alpha(key, default)[0]

    def _color_alpha(
        self, key: str, default: str = "#000000",
        default_alpha: "float | None" = None,
    ) -> "tuple[str, float | None]":
        """``(hex, opacity)`` of a scheme colour; the opacity is its
        ``%NN`` (sttrans declares ``"26 71 111 %20"`` and draws 0.20), or
        None.

        An ABSENT key falls back to *default* and *default_alpha* together:
        a scheme that declares only ``color p1 red%50`` gives p1line, p1bar
        and p1lineplot the colour and its opacity, as Stata's p#stub -> p#
        chain does.  A PRESENT key is read by
        ``OptionTranslator.stata_colour(context="scheme")`` with this
        scheme's ``bg``/``fg`` lookups and ``naturally_white`` (WP-30
        P1.13a): commas separate numbers, a malformed hex, multiplier,
        opacity or comma list draws white silently, and an unknown or
        wrong-case name or an out-of-range value draws black (its own
        ``*#`` and ``%#`` applied) with one warning, as twoway draws them.
        """
        raw = self._props.get(key, "").strip()
        if not raw:
            return default, default_alpha
        st, hx, alpha = OptionTranslator.stata_colour(
            raw, context="scheme",
            background=getattr(self, "_colour_bg", None),
            foreground=getattr(self, "_colour_fg", None),
            naturally_white=getattr(self, "naturally_white", True))
        if st == "unknown":
            warnings.warn(
                f"dash scheme: colour '{_dash_display(raw)}' (from '{key}') "
                "is not a colour; using black, as twoway does.",
                UserWarning,
                stacklevel=3,
            )
        return hx, alpha

    def _named_lookup(self, key: str, resolved: str, absent: str
                      ) -> "str | None":
        """What ``bg``/``fg`` mean under this scheme (D-30d, D-30e):
        *absent* when *key* is not set; *resolved* when its raw text is a
        Stata colour name or a ``#rrggbb`` (dash's own files write every
        name as hex); otherwise None, so ``bg``/``fg`` are unknown colours,
        as twoway's named-style lookup fails on RGB, HSV, CMYK, ``*#`` and
        ``%#`` text."""
        raw = self._props.get(key, "").strip()
        if not raw:
            return absent
        if raw in OptionTranslator._COLOR_MAP or \
                OptionTranslator._HEX6_RE.fullmatch(raw):
            return resolved
        return None

    def _first_present(self, keys: "tuple[str, ...]") -> "str | None":
        """The first of *keys* the scheme declares with a non-blank value,
        or None: one step of Stata's p#stub -> pstub -> p# -> p lookup."""
        for key in keys:
            if self._props.get(key, "").strip():
                return key
        return None

    def _stub_color_alpha(self, i: int, stub: str
                          ) -> "tuple[str, float | None]":
        """``(hex, opacity)`` of ``color p<i><stub>`` through Stata's chain
        p#stub -> pstub -> p# -> p (scheme.class), p# and p being
        ``p_colors``/``p_alphas`` already resolved.

        Applied from the far end, so a step that is PRESENT but not a
        colour draws what twoway draws for it (WP-30 P1.13a): black with a
        warning for an unknown name, white for a malformed number -- not
        the rest of the chain.
        """
        val = (self.p_colors[i - 1], self.p_alphas[i - 1])
        for key in (f"color p{stub}", f"color p{i}{stub}"):
            if self._props.get(key, "").strip():
                val = self._color_alpha(key, *val)
        return val

    def _init_label_style(self) -> None:
        """The marker labels' colour, opacity and size per plot (WP-30
        P1.4b).  Stata's style/textboxstyle-p#.style reads ``set color
        scheme p#label`` and ``set size scheme p#label``, so both walk
        p#label -> plabel -> p# -> p.  ``color label`` and ``gsize label``
        are not in that chain: twoway draws the same labels with or without
        them (measured, StataNow 19.5).  Read from ``_props`` alone, so the
        served app's rebuilt parser holds the same values."""
        _pl = [self._stub_color_alpha(i, "label") for i in range(1, 16)]
        self.p_label_colors: list[str] = [c for c, _ in _pl]
        self.p_label_alphas: "list[float | None]" = [a for _, a in _pl]
        # One _gsize call per distinct key, so an out-of-range size warns
        # once, not once per plot.
        _sizes: "dict[str, str]" = {}
        out = []
        for i in range(1, 16):
            key = self._first_present((f"gsize p{i}label", "gsize plabel",
                                       f"gsize p{i}", "gsize p")) \
                or "gsize plabel"
            if key not in _sizes:
                _sizes[key] = self._gsize(key, "8pt")
            out.append(_sizes[key])
        self.p_label_sizes: list[str] = out

    def default_mlabel_style(self, index: int
                             ) -> "tuple[str, float | None, str]":
        """``(colour, opacity, size)`` of plot *index*'s marker labels
        (zero-based, wrapping at 15 as :meth:`default_color` does)."""
        i = int(index) % 15
        return (self.p_label_colors[i], self.p_label_alphas[i],
                self.p_label_sizes[i])

    def colorbar_chrome(self) -> "dict[str, Any]":
        """A colour bar's text and tick style, as twoway draws its colour
        key (WP-30 P1.4b, measured under s2color, s1manual, s1rcolor,
        economist and two user schemes): tick labels in the ``tick_label``
        size and colour, the title in the ``axis_title`` size and colour,
        upright, ticks in the scheme's tick colour, width, length and side,
        and no box of its own, so the graph region shows through.  The
        tick pair follows the axes' rule (outside 0/L, inside L/0, crossing
        L/2 each), in whole pixels clamped to 100."""
        L = float(self.tick_length_px)
        L = min(abs(L), 100.0) if math.isfinite(L) else 0.0
        n, h = int(round(L)), int(round(L / 2.0))
        if self.tick_position == "inside":
            tin, tout = n, 0
        elif self.tick_position == "crossing":
            tin = tout = h
        else:
            tin, tout = 0, n
        return {
            "background_fill_alpha": 0.0,
            "major_label_text_font_size": self.tick_label_font_size,
            "major_label_text_color": self.tick_label_color,
            "title_text_font_size": self.axis_title_font_size,
            "title_text_color": self.axis_title_color,
            "title_text_font_style": "normal",
            "major_tick_line_color": self.tick_color,
            "major_tick_line_width": self.tick_line_width,
            "major_tick_in": tin,
            "major_tick_out": tout,
        }

    def _gsize(self, key: str, default: str = "10pt") -> str:
        raw = self._props.get(key, "").strip().lower()
        if raw in self._GSIZE_PT:
            return self._GSIZE_PT[raw]
        # Stata's `#-pt' gsize names (style/gsize-11-pt.style, read by the
        # fp* text box styles): that many points on the graph as drawn, so
        # in dash's 4-inch units scaled by 4 / size_ref_in (WP-30 P1.24,
        # measured under stcolor, s2color, s1rcolor and economist).
        _m = re.fullmatch(r"([0-9]{1,3}(?:\.[0-9]{1,3})?)-pt", raw)
        if _m:
            _ref = getattr(self, "size_ref_in", 4.0) or 4.0
            return f"{round(float(_m.group(1)) * 4.0 / _ref, 3):g}pt"
        # A bare number is a Stata relative size, 2.88pt per unit at the
        # 4-inch reference the keyword table is stated at.  This used to be
        # int(val * 1.2) floored at 6, dash's own invention: economist's
        # `gsize heading 6.0' drew 7pt where Stata draws 17.28pt, below its
        # own 11pt subtitle.  No floor: Stata has none.
        try:
            val = float(raw)
        except (ValueError, TypeError):
            return default
        if not math.isfinite(val):
            return default
        # Fixed decimals, never `:g': that switched to scientific notation
        # below 1e-4, and Bokeh's FontSize validator rejects `2.88e-05pt',
        # which aborted the whole figure on `gsize body 0.00001'.  Three
        # decimals of a point is finer than anything on screen; trailing
        # zeros go so that 11.0 reads "11pt".  A size that rounds to
        # nothing, or is over 1000pt, is not a size a graph can use: the
        # default, said aloud in the shape `_color' uses.
        pt = round(val * OptionTranslator.PT_PER_RS, 3)
        if not 0 < pt <= self._GSIZE_MAX_PT:
            warnings.warn(
                f"dash scheme: size '{raw}' (from '{key}') is "
                f"{pt:g}pt, outside the (0, {self._GSIZE_MAX_PT:g}]pt a "
                f"graph can draw; falling back to {default}.",
                UserWarning,
                stacklevel=3,
            )
            return default
        return f"{pt:.3f}".rstrip("0").rstrip(".") + "pt"

    def _intensity(self, key: str, default: float = 0.8,
                   clamp: bool = True) -> float:
        """The intensity *key* declares, as a fraction of full (``inten80``
        is 0.8), or *default*.  With *clamp* the value is held to [0, 1];
        without it a value above full is kept (``inten200`` is 2.0, as
        twoway draws the p#bar and p#area chains, WP-30 P1.2b) and a
        negative one is read as 0."""
        raw = self._props.get(key, "").strip().lower()
        if raw in self._INTENSITY:
            v = self._INTENSITY[raw]
            return min(1.0, v) if clamp else v
        try:
            v = float(raw) / 100.0
        except (ValueError, TypeError):
            return default
        if not math.isfinite(v):
            return default
        return max(0.0, min(1.0, v)) if clamp else max(0.0, v)

    def _lpattern(self, key: str) -> list:
        """Translate a scheme line pattern, degrading loudly rather than raising.

        A scheme declaring a pattern dash cannot express must not abort the
        whole render — but it must not vanish silently either, which is the
        failure mode that let an unresolvable colour turn every series black.
        """
        raw = self._props.get(key, "solid").strip()
        text = raw[1:-1].strip() if (len(raw) >= 2 and raw[0] == '"'
                                     and raw[-1] == '"') else raw
        # A scheme value is a style name, read as typed (WP-31 E12): twoway
        # draws a formula there solid and silently, and notes a name it
        # does not know (symbol_pattern_truth.json pat.scheme.*, E2).
        if text in OptionTranslator._LPATTERN_MAP:
            return OptionTranslator.translate_lpattern(text)
        if OptionTranslator.lpattern_formula(text) is not None:
            return []
        warnings.warn(
            f"dash scheme: line pattern '{raw}' (from '{key}') is not "
            "a Stata pattern name; falling back to solid.",
            UserWarning,
            stacklevel=3,
        )
        return []

    def _lpattern_chain(self, keys: "tuple[str, ...]") -> list:
        """Resolve a line pattern through Stata's own fallback chain.

        The first key that is actually PRESENT wins, even when its value is
        ``solid``: a declared solid translates to an empty dash list, so a
        truthiness test would treat it as absent and fall through to a
        dashed entry further down the chain.

        Args:
            keys: Scheme keys in Stata's resolution order, most specific
                  first.

        Returns:
            A Bokeh dash list; empty means solid.
        """
        for key in keys:
            if self._props.get(key, "").strip():
                return self._lpattern(key)
        return []

    def _lwidth(self, key: str, default: "float | None" = None) -> float:
        """A scheme line width in Bokeh pixels, by the option's rule.

        A bare number is Stata linewidth units (medium is .30), drawn
        through ``OptionTranslator.line_px`` (2.88 pt per unit, the 0.3 pt
        floor); a keyword goes through ``OptionTranslator.translate_lwidth``
        on Stata's ladder, case-sensitively.  An unknown or wrong-case
        keyword is noted and *default* kept, as twoway notes it and draws
        the default (WP-30 P1.12b, measured 03oct2026).  *default* None is
        medium.
        """
        if default is None:
            default = OptionTranslator.translate_lwidth("medium")
        raw = self._props.get(key, "").strip()
        if not raw:
            return default
        try:
            val = float(raw)
        except ValueError:
            try:
                return OptionTranslator.translate_lwidth(raw)
            except ValueError:
                warnings.warn(
                    f"dash scheme: line width '{_dash_display(raw)}' (from "
                    f"'{key}') is not a recognised line width; using "
                    f"{default:g}px.",
                    UserWarning,
                    stacklevel=3,
                )
                return default
        if not math.isfinite(val):
            return default
        if val < 0:
            # This was max(0.0, ...): `linewidth major_grid -4' drew an
            # invisible grid and said nothing, where a colour the scheme
            # cannot use is refused aloud.  A zero width is a legitimate
            # request (Stata's `none'); a negative one is not.
            warnings.warn(
                f"dash scheme: line width '{raw}' (from '{key}') is "
                f"negative; falling back to {default:g}px.",
                UserWarning,
                stacklevel=3,
            )
            return default
        try:
            return OptionTranslator.line_px(val * OptionTranslator.PT_PER_RS)
        except ValueError:
            return default

    def _float(self, key: str, default: "float | None") -> "float | None":
        """Return a scheme value as a float, or *default* if absent/unparseable."""
        raw = self._props.get(key, "").strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default

    def _yesno(self, key: str, default: bool) -> bool:
        """Return a Stata `yesno` scheme directive as a bool."""
        raw = self._props.get(key, "").strip().lower()
        if raw in ("yes", "y", "1", "true", "on"):
            return True
        if raw in ("no", "n", "0", "false", "off"):
            return False
        return default

    def _gsize_units(self, key: str, default: "float | str") -> float:
        """A ``gsize`` directive in Stata's relative units (WP-31 D4): a
        name of the gsize ladder (``OptionTranslator._GSIZE_RS``) or a
        finite number in [0, 100]; anything else, or nothing, is
        *default* read the same way."""
        lad = OptionTranslator._GSIZE_RS
        for raw in (self._props.get(key, "").strip().lower()[:32],
                    str(default)):
            if raw in lad:
                return float(lad[raw])
            try:
                v = float(raw)
            except ValueError:
                continue
            if math.isfinite(v) and 0 <= v <= 100:
                return v
        return 0.0

    def _margin_px(self, key: str, default: str) -> int:
        """A ``margin`` directive as whole pixels (WP-31 D4): the
        marginstyle's largest side through this scheme's margin ladder
        (``margin_sides``) or up to four numbers, 2.88 pt per relative
        unit, 4/3 px per pt; an unknown name is *default*'s."""
        raw = self._props.get(key, "").strip().strip('"').lower()[:64]
        sides = self.margin_sides(raw)
        if sides is None and raw:
            nums = [OptionTranslator.stata_number(t) for t in raw.split()]
            if nums and len(nums) <= 4 and all(
                    n is not None and 0 <= n <= 100 for n in nums):
                sides = nums
        sides = sides or self.margin_sides(default) or [0.0]
        pts = [(s[1] if isinstance(s, tuple) else
                float(s) * OptionTranslator.PT_PER_RS) for s in sides]
        return max(0, int(round(max(pts) * 96.0 / 72.0)))

    def _int(self, key: str, default: "int | None") -> "int | None":
        """Return a scheme value as an int, or *default* if absent/unparseable."""
        raw = self._props.get(key, "").strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default

    def _bounded_int(self, key: str, default: "int | None", lo: int,
                     hi: int, what: str) -> "int | None":
        """``_int`` with a range, refused aloud when the value is outside it.

        A user scheme's `clockdir legend_position 99' used to become
        "right" through ``_DASH_CLOCK_SIDE.get(clock, "right")`` and
        `numstyle legend_rows 1e3' a thousand-row legend, without a word,
        where a colour the scheme cannot use is refused with a warning.
        An absent or unparseable value is ordinary inheritance and stays
        silent, as it is for a colour.
        """
        raw = self._props.get(key, "").strip()
        if not raw:
            return default
        val = self._int(key, None)
        if val is None:
            return default
        if lo <= val <= hi:
            return val
        warnings.warn(
            f"dash scheme: {what} '{raw}' (from '{key}') is outside "
            f"{lo}-{hi}; falling back to {default!r}.",
            UserWarning,
            stacklevel=3,
        )
        return default

    @staticmethod
    def _shown(raw: str) -> str:
        """A scheme value as a note may echo it: quoted when it is shaped
        like a Stata style name, else a fixed phrase (a user file's text
        never reaches a warning as markup)."""
        return (f"'{raw}'" if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,31}",
                                           raw)
                else "(a value that is no Stata style name)")

    def alignstroke(self, role: str = "p") -> str:
        """The scheme's stroke alignment for *role* (WP-47 D-47-03.b):
        ``alignstroke <role>``, else ``alignstroke p``, else inside -- the
        value of every entry of s2color, which stcolor includes
        (stroke_align_truth.json ``schemes``).  A value other than inside,
        center or outside is not read."""
        props = getattr(self, "_props", None) or {}
        for key in ("alignstroke " + str(role or "p").strip(),
                    "alignstroke p"):
            v = str(props.get(key, "") or "").strip()
            if v in ("inside", "center", "outside"):
                return v
        return "inside"

    #: s2color's alignstroke entries other than inside (S3 batch 2;
    #: stroke_align_truth.json ``schemes``, which stcolor includes): what
    #: a linestyle's ``set align scheme <key>`` reads where the scheme
    #: declares no such entry.
    _ALIGNSTROKE_S2: "dict[str, str]" = {
        "center": "center", "map": "center", "mat_label_box": "center",
        "matrix_plotregion": "center", "outside": "outside"}

    #: The align rows of StataNow 19.5's linestyle files that name another
    #: key than the file's own (S3 batch 2; stroke_align_truth.json
    #: ``linestyle_align``, scripts/extract_stroke_align_truth.do), as
    #: ``(kind, value)``: ``literal`` a word, ``scheme`` an alignstroke key
    #: (``#`` the plot's number).  A linestyle not listed reads
    #: ``alignstroke <its own name>``, which is what each such file
    #: resolves to under s2color (test_stroke_align.py::TestStyleAlign).
    #: Read where the file itself cannot be (no ado-path, no rows embedded
    #: at registration).
    _STYLE_LINE_ALIGN: "dict[str, tuple[str, str]]" = {
        "ci2": ("scheme", "ci"), "ci2_area": ("scheme", "ci_area"),
        "dot": ("scheme", "foreground"), "dotchart": ("scheme", "dot"),
        "dotchart_area": ("scheme", "dot_area"),
        "editor": ("literal", "inside"),
        "foreground_center": ("literal", "center"),
        "fpall_area": ("scheme", "fpall"), "fpci": ("scheme", "fp"),
        "fpcumul": ("scheme", "fpall"), "fpes": ("scheme", "fp"),
        "fpesinside": ("scheme", "fp"), "fpgraph": ("literal", "inside"),
        "fpgrp_area": ("scheme", "fpgrp"),
        "grid_foreground": ("scheme", "foreground"),
        "medforeground": ("scheme", "foreground"),
        "none": ("literal", "inside"), "p#line": ("scheme", "p#lineplot"),
        "plotregbg": ("scheme", "background"),
        "solid": ("scheme", "foreground"),
        "symbol": ("scheme", "foreground"),
        "wide_background": ("scheme", "background"),
        "yxline": ("scheme", "xyline"),
    }

    def style_align(self, name: Any) -> "str | None":
        """The stroke alignment the linestyle *name* sets (S3 batch 2;
        D-47-03.b), or None when it sets none dash can read: its file's
        ``set align`` row (rows embedded at registration, then the file on
        the walk, as ``_style_file_rows`` reads them), else
        ``_STYLE_LINE_ALIGN``'s row, else ``alignstroke <name>`` for a
        Stata linestyle name.  A literal row is its word; a scheme row is
        the scheme's ``alignstroke <key>`` along scheme.class's steps
        (``_style_steps``), else s2color's (``_ALIGNSTROKE_S2``), else
        inside.  Measured (stroke_align_truth.json S01-S14):
        ``lstyle(foreground_center)``, whose file sets ``align center``,
        centres a bar's outline; ``lstyle(matrix_plotregion)`` reads
        ``alignstroke matrix_plotregion``, center in s2color.  *name* is
        only matched against fixed sets and one anchored regex; one
        enclosing pair of double quotes is unwrapped first."""
        s = str(name if name is not None else "").strip(" \t")
        if len(s) >= 4 and s.startswith('`"') and s.endswith('"\''):
            s = s[2:-2]
        elif len(s) >= 2 and s[0] == '"' and s[-1] == '"':
            s = s[1:-1]
        if not s or len(s) > 64 or "#" in s:
            return None
        m = self._STYLE_P_RE.fullmatch(s)
        file, num = (("p#" + m.group(2), m.group(1)) if m is not None
                     else (s, ""))
        known = self._style_known("linestyle")
        rows = (self._style_file_rows("linestyle", file)
                if (m is None or file in known) else None)
        row = None
        if rows is not None:
            for attr, kind, val in rows:
                if attr == "align":
                    row = (kind, str(val or "").strip())
            if row is None:
                return None
        elif file in self._STYLE_LINE_ALIGN:
            row = self._STYLE_LINE_ALIGN[file]
        elif file in known:
            row = ("scheme", file)
        else:
            return None
        kind, val = row
        if kind == "literal":
            return val if val in ("inside", "center", "outside") else None
        key = val.replace("#", num)
        if not key or not re.fullmatch(r"[A-Za-z0-9_]{1,64}", key):
            return None
        steps = self._style_steps(key)
        props = getattr(self, "_props", None) or {}
        for st in steps:
            k = "alignstroke " + st
            v = str(props.get(k, "") or props.get("@stata " + k, "")
                    or "").strip()
            if v in ("inside", "center", "outside"):
                return v
        for st in steps:
            if st in self._ALIGNSTROKE_S2:
                return self._ALIGNSTROKE_S2[st]
        return "inside"

    def _choice(self, key: str, allowed: "tuple[str, ...]", default: str,
                what: str) -> str:
        """The scheme's value of *key* when it is one of *allowed*; else
        *default*, with one note when the key is present (WP-30 P1.2a).
        Stata's style names are case-sensitive, so ``Vertical`` is no name.
        """
        raw = self._props.get(key, "").strip()
        if not raw:
            return default
        if raw in allowed:
            return raw
        warnings.warn(
            f"dash scheme: {what} {self._shown(raw)} (from '{key}') is not "
            f"one dash knows; falling back to {default}.",
            UserWarning,
            stacklevel=3,
        )
        return default

    def _angle(self, key: str, default_deg: float) -> float:
        """An anglestyle key in degrees (``_dash_anglestyle_degrees``):
        a name of Stata's anglestyles or a number from -360 to 360; else
        *default_deg* with one note."""
        raw = self._props.get(key, "").strip()
        if not raw:
            return default_deg
        deg = _dash_anglestyle_degrees(raw)
        if deg is not None:
            return deg
        warnings.warn(
            f"dash scheme: anglestyle {self._shown(raw)} (from '{key}') is "
            f"not an angle dash knows; falling back to {default_deg:g} "
            "degrees.",
            UserWarning,
            stacklevel=3,
        )
        return default_deg

    #: The longest tick a scheme may ask for, in Bokeh pixels.
    _TICK_MAX_PX: float = 100.0

    def _tick_length_px(self, key: str = "gsize tick",
                        default_pt: float = 4.0,
                        default_name: str = "") -> float:
        """*key* (``gsize tick``) in Bokeh pixels: a Stata size (tiny is
        1.3888 units, 4pt, 5.33px at the 4-inch reference) through
        ``OptionTranslator.resolve_size``.  Absent is *default_pt* (4pt;
        WP-31 D1 reads ``gsize minortick`` and ``gsize tickgap`` with
        2pt, half_tiny); a value dash cannot read or outside 0..100px is
        *default_pt* with one note."""
        default = default_pt * OptionTranslator.PX_PER_PT
        raw = self._props.get(key, "").strip()
        if not raw and default_name:
            # Absent: s2color's own size name (half_tiny for the minor
            # tick and the tick gap), read as a scheme value would be, so
            # the file-less fallback mirrors s2color exactly.
            raw = default_name
        if not raw:
            return default
        try:
            px = OptionTranslator.resolve_size(
                raw, "gap", default_pt, getattr(self, "size_ref_in", 4.0)
            ) * OptionTranslator.PX_PER_PT
        except ValueError:
            px = None
        if px is not None and math.isfinite(px) and \
                0 <= px <= self._TICK_MAX_PX:
            return px
        warnings.warn(
            f"dash scheme: tick length {self._shown(raw)} (from '{key}') "
            f"is not a size from 0 to {self._TICK_MAX_PX:g}px; "
            f"falling back to {default_pt:g}pt.",
            UserWarning,
            stacklevel=3,
        )
        return default

    #: The widest line a scheme may ask for, in Bokeh pixels.  Stata's
    #: widest keyword, vvvthick, is 4.2 units (6.6px on dash's ladder, 21px
    #: as a bare number); the bound refuses only the absurd (`linewidth
    #: xyline 1e308' drew an infinite width).
    _LWIDTH_MAX_PX: float = 100.0

    def _line_color(self, key: str, default: str) -> "str | None":
        """A line's colour, or None where the scheme writes Stata's `none'
        (no line is drawn).  Anything else goes through ``_color``, which
        refuses a colour it cannot use aloud."""
        if self._props.get(key, "").strip().lower() == "none":
            return None
        return self._color(key, default)

    def _bounded_lwidth(self, key: str, default: float) -> float:
        """``_lwidth`` within [0, _LWIDTH_MAX_PX], refused aloud outside."""
        val = self._lwidth(key, default)
        if math.isfinite(val) and 0 <= val <= self._LWIDTH_MAX_PX:
            return val
        warnings.warn(
            f"dash scheme: line width '{_dash_display(self._props.get(key, ''))}'"
            f" (from '{key}') is outside the (0, {self._LWIDTH_MAX_PX:g}]px a "
            f"figure can draw; falling back to {default:g}px.",
            UserWarning,
            stacklevel=3,
        )
        return default

    # The text boxes note() may be routed to, from Stata's
    # style/textboxstyle-<name>.style: (size key, colour key, drawbox,
    # fill key).  drawbox is True (`set drawbox yes') or the `yesno' key
    # the style reads (`set drawbox scheme textbox'); every shipped scheme
    # sets `yesno textbox no'.  A name outside the table is small_body,
    # said aloud: the name is a key into this table, never a path.
    # WP-30 P1.24: Stata's shipped text box styles (ado/base/style/
    # textboxstyle-<name>.style), each to the scheme keys its `set size
    # scheme' and `set color scheme' read -- transcribed from
    # test/fixtures/mlabtextstyle_truth.json's _meta.table, which a test
    # holds this to.  The p#, p#barlabel and p#boxlabel families are read
    # by textbox_style itself.  A name is a key into this table, never a
    # path.
    _TEXTBOX_STYLES: "dict[str, tuple[str, str]]" = {
        "axis_title": ("axis_title", "axis_title"),
        "body": ("body", "body"),
        "bordered": ("filled_text", "filled_text"),
        "clegend": ("subheading", "subheading"),
        "editor": ("text_option", "text_option"),
        "filled": ("filled_text", "filled_text"),
        "fpbody": ("fpbody", "fpbody"),
        "fpcollabel": ("fpcoltitle", "fpcoltitle"),
        "fpcoltitle": ("fpcoltitle", "fpcoltitle"),
        "fpcustom": ("fpbody", "fpbody"),
        "fplabel": ("fpbody", "fpbody"),
        "fpnulllefttext": ("fpnulllefttext", "fpnulllefttext"),
        "fpnullrighttext": ("fpnullrighttext", "fpnullrighttext"),
        "fpspacer": ("fpspacer", "fpspacer"),
        "fptick_label": ("fpbody", "tick_label"),
        "heading": ("heading", "heading"),
        "key_label": ("key_label", "key_label"),
        "label": ("label", "label"),
        "legend_key": ("key_label", "key_label"),
        "legend_title": ("heading", "heading"),
        "matrix_label": ("matrix_label", "matrix_label"),
        "matrix_marklbl": ("matrix_marklbl", "matrix_marklbl"),
        "minortick_label": ("minortick_label", "tick_label"),
        "reverse_big": ("reverse_big", "reverse_big_text"),
        "small_body": ("small_body", "small_body"),
        "small_label": ("small_label", "label"),
        "smbody": ("small_body", "body"),
        "sts_risktable": ("sts_risk_label", "sts_risk_label"),
        "sts_risktitle": ("sts_risk_title", "sts_risk_title"),
        "subheading": ("subheading", "subheading"),
        "subheading_gs": ("subheading", "subheading"),
        "text_option": ("text_option", "text_option"),
        "tick_biglabel": ("tick_biglabel", "tick_biglabel"),
        "tick_label": ("tick_label", "tick_label"),
    }

    #: labelstyle names Stata ships beside p# / p#bar / p#box
    #: (style/labelstyle-*.style): (text box style, clockdir key).
    _LABEL_STYLES: "dict[str, tuple[str, str | None]]" = {
        "default": ("small_label", ""), "editor": ("small_label", None),
        "ilabel": ("small_label", "ilabel"),
        "matrix": ("matrix_marklbl", "matrix_marklbl"),
    }

    def label_style(self, name) -> "dict[str, Any] | None":
        """``{"color", "alpha", "size", "position"}`` of the labelstyle
        *name* (``mlabstyle()``, WP-31 E3), or None when Stata ships no
        such style.

        ``p<n>`` is plot n's marker-label style (colour, opacity and size
        as :meth:`default_mlabel_style`) at ``clockdir p<n>`` -> ``p`` (3);
        ``p<n>bar`` / ``p<n>box`` read their text box styles at ``clockdir
        p<n>bar`` -> ``pbar`` (12) / ``p<n>box`` -> ``pbox`` (3); default,
        editor, ilabel and matrix their text box styles at their clocks
        (editor 6).  Measured under s2color: mlabstyle(p2) is p2's label
        colour at 3 (varlabel_mlabel_truth.json mlabstyle.p2).
        """
        if not isinstance(name, str) or not 0 < len(name) <= 32:
            return None

        def clock(keys, default):
            for k in keys:
                raw = self._props.get(("clockdir " + k).strip(), "").strip()
                if raw.isdigit() and 0 <= int(raw) <= 12:
                    return str(int(raw))
            return default

        m = re.fullmatch(r"p([1-9]|1[0-5])(bar|box)?", name)
        if m is not None:
            i, stub = int(m.group(1)) - 1, m.group(2) or ""
            color, alpha, size = self.default_mlabel_style(i)
            if stub:
                size, color = self.textbox_style(f"p{i + 1}{stub}label")
            return {"color": color, "alpha": alpha, "size": size,
                    "position": clock((f"p{i + 1}{stub}", f"p{stub}"),
                                      "12" if stub == "bar" else "3")}
        if name in self._LABEL_STYLES:
            tb, ck = self._LABEL_STYLES[name]
            size, color = self.textbox_style(tb)
            pos = "6" if ck is None else clock((ck,), "12" if ck == ""
                                               else "3")
            return {"color": color, "alpha": None, "size": size,
                    "position": pos}
        return None

    def p_clock(self, index) -> "str | None":
        """Plot *index*'s (0-based) default marker-label clock from a
        scheme's ``clockdir p<n>``, then ``clockdir p`` (WP-45 ST-17), read
        through the clockdir reader (``_dash_style_word``), or None for
        twoway's 3 o'clock: no such directive (no shipped scheme declares
        one) or a value clockdir does not read.  Measured: ``clockdir p 9``
        draws as mlabposition(9), ``clockdir p2 9`` plot 2's alone
        (style_leaf_truth.json D_clockdir_p, D_clockdir_p2)."""
        try:
            i = int(index) % 15 + 1
        except (TypeError, ValueError, OverflowError):
            return None
        props = getattr(self, "_props", None) or {}
        for key in (f"clockdir p{i}", "clockdir p"):
            raw = str(props.get(key, "") or "").strip().strip('"').strip()
            if raw:
                w = _dash_style_word("clockdir", raw)
                return w if w in GlyphMapper._MLABEL_CLOCK_NAMES else None
        return None

    def textbox_style(self, name) -> "tuple[str, str] | None":
        """``(size, colour)`` of the text box style *name* in this scheme,
        or None when Stata ships no such style (WP-30 P1.24).

        Case matters, as in twoway (``Heading`` is not ``heading``).  A
        fixed name reads its keys through the table; ``p<n>`` (n 1-15) is
        the marker-label style of plot n, and ``p<n>barlabel`` /
        ``p<n>boxlabel`` read ``p<n>barlabel`` -> ``pbarlabel`` -> plot n's
        marker-label style.  An absent key is body's size or colour.
        """
        if not isinstance(name, str) or not 0 < len(name) <= 32:
            return None
        if name in self._TEXTBOX_STYLES:
            sk, ck = self._TEXTBOX_STYLES[name]
            return (self._gsize(f"gsize {sk}", self.body_font_size),
                    self._color(f"color {ck}", self.body_color))
        m = re.fullmatch(r"p([1-9]|1[0-5])(barlabel|boxlabel)?", name)
        if m is None:
            return self._textbox_file_style(name)
        i = int(m.group(1)) - 1
        size, color = self.p_label_sizes[i], self.p_label_colors[i]
        stub = m.group(2)
        if stub:
            for key in (f"p{stub}", f"p{i + 1}{stub}"):
                if self._props.get(f"gsize {key}", "").strip():
                    size = self._gsize(f"gsize {key}", size)
                if self._props.get(f"color {key}", "").strip():
                    color = self._color(f"color {key}", color)
        return size, color

    def _textbox_file_style(self, name) -> "tuple[str, str] | None":
        """``(size, colour)`` of a ``textboxstyle-<name>.style`` file on
        the ado-path or embedded at registration, or None (WP-45 ST-15):
        its ``set size`` and ``set color`` rows, each a value (a gsize name
        or number; a colour name or RGB) or ``scheme <key>`` (the scheme's
        ``gsize``/``color`` key), as BASE's own text box styles write them;
        an absent or unreadable row is body's, as in :meth:`textbox_style`.
        """
        if not self._style_name_ok("textboxstyle", name):
            return None
        rows = self._style_file_rows("textboxstyle", name)
        if rows is None:
            return None
        size, colour = self.body_font_size, self.body_color
        for attr, kind, v in rows:
            if attr == "size" and kind == "scheme" and v:
                size = self._gsize(f"gsize {v}", size)
            elif attr == "size" and kind == "literal":
                if v in self._GSIZE_PT:
                    size = self._GSIZE_PT[v]
                else:
                    n = OptionTranslator.stata_number(v)
                    if n is not None and 0 < n * OptionTranslator.PT_PER_RS \
                            <= self._GSIZE_MAX_PT:
                        pt = round(n * OptionTranslator.PT_PER_RS, 3)
                        size = f"{pt:.3f}".rstrip("0").rstrip(".") + "pt"
            elif attr == "color" and kind == "scheme" and v:
                colour = self._color(f"color {v}", colour)
            elif attr == "color" and kind == "literal":
                st, hx, _a = OptionTranslator.stata_colour(v)
                if st == "ok" and hx:
                    colour = hx
        return size, colour

    def _legend_text_style(self, box, default) -> str:
        """The text box style ``textboxstyle leg_<box>`` names in this
        scheme, or *default* (s2color's) when it names none textbox_style()
        knows (WP-43 LT-1)."""
        name = str(self._props.get("textboxstyle leg_%s" % box, "")
                   or "").strip().strip('"')
        # Check the name only: reading its colour here would note a bad
        # colour key a second time.
        known = name in self._TEXTBOX_STYLES or re.fullmatch(
            r"p([1-9]|1[0-5])(barlabel|boxlabel)?", name) is not None
        return name if known else default

    _NOTE_TEXTBOXES: "dict[str, tuple]" = {
        "small_body":   ("small_body", "small_body", "textbox", "textbox"),
        "body":         ("body", "body", "textbox", "textbox"),
        "smbody":       ("small_body", "body", "textbox", "textbox"),
        "key_label":    ("key_label", "key_label", "textbox", "textbox"),
        "legend_key":   ("key_label", "key_label", "textbox", "textbox"),
        "heading":      ("heading", "heading", "textbox", "textbox"),
        "legend_title": ("heading", "heading", "textbox", "textbox"),
        "subheading":   ("subheading", "subheading", "textbox", "textbox"),
        "clegend":      ("subheading", "subheading", "textbox", "textbox"),
        "axis_title":   ("axis_title", "axis_title", "textbox", "textbox"),
        "label":        ("label", "label", "textbox", "textbox"),
        "small_label":  ("small_label", "label", "textbox", "textbox"),
        "reverse_big":  ("reverse_big", "reverse_big_text", True,
                         "reverse_big"),
        "filled":       ("filled_text", "filled_text", True, "filled"),
    }

    def _init_note_textbox(self) -> None:
        raw = self._props.get("textboxstyle note", "").strip()
        name = raw.lower() or "small_body"
        if name not in self._NOTE_TEXTBOXES:
            # Echo only a name shaped like a Stata style name: the value
            # is a user file's text, and a warning may be shown as well
            # as logged.
            shown = (f"'{raw}'" if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,31}",
                                                raw)
                     else "(a value that is no Stata style name)")
            warnings.warn(
                f"dash scheme: textboxstyle note {shown} is "
                "not a text box dash knows; note() is drawn in small_body.",
                UserWarning,
                stacklevel=3,
            )
            name = "small_body"
        size_key, color_key, drawbox, fill_key = self._NOTE_TEXTBOXES[name]
        self.note_textbox: str = name
        self.note_text_font_size: str = self._gsize(
            f"gsize {size_key}", self.small_body_font_size)
        self.note_text_color: str = self._color(
            f"color {color_key}", self.small_body_color)
        drawn = drawbox is True or self._yesno(f"yesno {drawbox}", False)
        self.note_box_fill_color: "str | None" = (
            self._line_color(f"color {fill_key}", self.background_color)
            if drawn else None)

    def _symbol_traits(self, key: str, default: str = "circle"
                       ) -> "tuple[str, bool, float]":
        """``(marker, hollow, small-symbol factor)`` of the symbol *key*
        declares, or ``(default, False, 1.0)`` when it is blank or not a
        symbol dash knows (``OptionTranslator.symbol_traits``)."""
        raw = self._props.get(key, "").strip()
        if not raw:
            return default, False, 1.0
        try:
            return OptionTranslator.symbol_traits(raw)
        except ValueError:
            return default, False, 1.0

    def _init_properties(self) -> None:
        """Extract all Bokeh-relevant properties into named attributes."""
        # WP-31 E11: a copy drawn at a figure's own reference reads it
        # from the start, so the scheme's #-pt sizes convert at it too.
        if getattr(self, "_ref_override", None):
            self.size_ref_in = float(self._ref_override)
        else:
            # WP-31 E11b (D31): the scheme's own reference, the smaller
            # graphsize side, before any #-pt gsize below converts at it
            # (set again, the same way, where graphsize_x/_y are read).
            _gx0 = self._float("graphsize x", None)
            _gy0 = self._float("graphsize y", None)
            self.size_ref_in = (
                float(min(_gx0, _gy0))
                if (_gx0 is not None and _gy0 is not None
                    and math.isfinite(_gx0) and math.isfinite(_gy0)
                    and _gx0 > 0 and _gy0 > 0) else 4.0)
        # Parsed for S16 (P1.2b): whether the scheme's background is white.
        # First, with the foreground and background, because every colour
        # below reads colour*#, bg and fg through them (WP-30 P1.13a).
        self.naturally_white: bool = bool(self._bounded_int(
            "system naturally_white", 1, 0, 1, "naturally_white"))
        self._colour_bg = None
        self._colour_fg = None
        self.foreground_color: str = self._color("color foreground", "#000000")
        self.fg_lookup = self._named_lookup(
            "color foreground", self.foreground_color, "#000000")
        self._colour_fg = self.fg_lookup
        # Background / region colors
        self.background_color: str = self._color("color background", "#d9e8f0")
        self.bg_lookup = self._named_lookup(
            "color background", self.background_color, "#d9e8f0")
        self._colour_bg = self.bg_lookup
        self.plotregion_color: str = self._color("color plotregion", "#ffffff")
        self.legend_bg_color: str = self._color("color legend", "#ffffff")
        self.legend_border_color: str = self._color("color legend_line", "#000000")
        # Whether the legend box has an outline (WP-32): not where the
        # scheme's `linestyle legend' is none (meta; twoway draws a
        # zero-opacity stroke), which scripts/extract_scheme_truth.py
        # carries into dash-meta.scheme.  `color legend_line' is still the
        # colour lstyle(legend) draws.
        self.legend_outline: bool = str(
            self._props.get("linestyle legend", "")).strip().lower() != "none"
        self.grid_color: str = self._color(
            "color major_grid",
            self._color("color grid", "#d9e8f0"),
        )
        self.minor_grid_color: str = self._color("color minor_grid", "#cccccc")
        self.title_color: str = self._color("color heading", "#000000")
        self.axis_line_color: str = self._color("color axisline", "#000000")
        # The text boxes Stata draws each element with (scheme-s2color
        # .scheme and style/textboxstyle-*.style): subtitle() is the
        # subheading box, caption() the body box, note() the small_body box
        # in the BODY colour, legend keys key_label, axis titles axis_title,
        # tick labels tick_label; `color text' is the KPI card's text (the
        # card is drawn as Stata's legend box).  Every shipped scheme
        # declares these; the default is s2color's black.
        self.subheading_color: str = self._color("color subheading", "#000000")
        self.body_color: str = self._color("color body", "#000000")
        # Stata's note textbox (textboxstyle-small_body.style) takes its
        # colour from `color small_body', equal to `color body' in every
        # shipped scheme; read the key Stata reads.
        self.small_body_color: str = self._color("color small_body", "#000000")
        self.text_color: str = self._color("color text", "#000000")
        self.axis_title_color: str = self._color("color axis_title", "#000000")
        self.tick_label_color: str = self._color("color tick_label", "#000000")
        self.key_label_color: str = self._color("color key_label", "#000000")

        # Per-plot color cycles (15 entries), each colour beside the
        # opacity its scheme declares on it (Stata's %NN suffix: sttrans's
        # `color p1 "26 71 111 %20"', shipped as `#1a476f%20'), None where
        # the colour is opaque.  The fixture records the same lists as
        # p_colors_opacity and its line/bar/mark/lineplot twins;
        # default_alpha() reads them where default_color() reads the hex.
        #
        # Every p#stub colour follows Stata's own chain, p#stub -> pstub ->
        # p# -> p (scheme.class), here at READ time.  The shipped files
        # used to carry the chain resolved -- `color p1mark', `p1bar' and
        # `p1line' written out -- so a user's `#include s2color' then
        # `color p1 red' reached a line plot and nothing else, where Stata
        # draws the markers, bars and connecting line red too (measured
        # 24sep2026 for all twenty shipped schemes).  They now carry only
        # the keys Stata's own chain declares.
        _p = [self._color_alpha(self._first_present(
                  (f"color p{i}", "color p")) or f"color p{i}")
              for i in range(1, 16)]
        self.p_colors: list[str] = [c for c, _ in _p]
        self.p_alphas: "list[float | None]" = [a for _, a in _p]
        _pl = [self._stub_color_alpha(i, "line") for i in range(1, 16)]
        self.p_line_colors: list[str] = [c for c, _ in _pl]
        self.p_line_alphas: "list[float | None]" = [a for _, a in _pl]
        _pb = [self._stub_color_alpha(i, "bar") for i in range(1, 16)]
        self.p_bar_colors: list[str] = [c for c, _ in _pb]
        self.p_bar_alphas: "list[float | None]" = [a for _, a in _pb]
        # A marker's FILL: style/markerstyle-p#.style says `set fillcolor
        # scheme p#markfill', so the chain is p#markfill -> pmarkfill -> p#
        # -> p.  `color p#mark' is never a marker colour (twoway ignores a
        # user scheme's `color p1mark green', measured 03oct2026).
        _pm = [self._stub_color_alpha(i, "markfill") for i in range(1, 16)]
        self.p_mark_colors: list[str] = [c for c, _ in _pm]
        self.p_mark_alphas: "list[float | None]" = [a for _, a in _pm]
        # A marker's OUTLINE: markerstyle-p#.style's `set linestyle scheme
        # p#mark' is style/linestyle-p#mark.style, whose `set color scheme
        # p#markline' gives p#markline -> pmarkline -> p# -> p.
        _pml = [self._stub_color_alpha(i, "markline") for i in range(1, 16)]
        self.p_markline_colors: list[str] = [c for c, _ in _pml]
        self.p_markline_alphas: "list[float | None]" = [a for _, a in _pml]
        self._init_label_style()

        # Marker symbol cycle, through Stata's chain: style/markerstyle-p#
        # .style says `set symbol scheme p#', and scheme.class falls back
        # from `symbol p#' to `symbol p'.  The shipped files used to spell
        # the fallback out -- `symbol p1 circle' .. `symbol p15 circle',
        # keys Stata's own s2color does not write -- so a user's `#include
        # stcolor' then `symbol p diamond' reached no plot, where Stata
        # draws every marker a diamond (measured 24sep2026, S3 batch, for
        # all twenty shipped schemes).  They now carry only the keys
        # Stata's chain declares (s1mono's branch declares p1..p15 itself,
        # which a bare `symbol p' then does not reach -- in Stata either).
        # Each symbol carries its traits (WP-30 P1.4a): a hollow name is
        # drawn as an outline and a small one (smcircle ...) at Stata's
        # measured factor of the full symbol (OptionTranslator
        # ._SMALL_SYMBOL_FACTOR), so s1mono's p7-p10 are hollow and its
        # p11-p14 small.
        _st = [
            self._symbol_traits(self._first_present(
                (f"symbol p{i}", "symbol p")) or f"symbol p{i}")
            for i in range(1, 16)
        ]
        # The names as the scheme spells them, for the traits a marker
        # shape cannot carry (pipe's turn, point's fixed dot; WP-31 E1).
        self.p_symbol_names: "list[str]" = []
        for i in range(1, 16):
            _k = self._first_present((f"symbol p{i}", "symbol p"))
            _raw = self._props.get(_k, "").strip() if _k else ""
            try:
                OptionTranslator.translate_msymbol(_raw)
            except ValueError:
                _raw = ""
            self.p_symbol_names.append(_raw)
        self.p_symbols: list[str] = [m for m, _, _ in _st]
        self.p_symbol_hollow: "list[bool]" = [h for _, h, _ in _st]
        self.p_symbol_factor: "list[float]" = [f for _, _, f in _st]

        # Line pattern cycles.  These are two DIFFERENT stubs, not a
        # preference order.
        #
        # Stata resolves a plain `twoway line' through
        #   linepattern p#lineplot -> plineplot -> p# -> p
        # (style/seriesstyle-p#line.style -> style/linestyle-p#line.style,
        # and scheme_line_plots.sthlp), while `linepattern p#line' belongs to
        # style/linestyle-p#.style, the CONNECTING line of twoway connected.
        # Reading p#line for a line plot made three overlaid lines under
        # s2mono all solid where Stata draws solid / dash / vshortdash.
        #
        # Falling back from p#lineplot to p#line would be just as wrong in
        # the other direction: s1mono and stmono1 declare a varied p#line
        # cycle and no lineplot key at all, and Stata draws their line plots
        # solid.  So the fallback follows Stata's own chain and stops at the
        # shared `linepattern p'.
        #
        # `declared' rather than truthiness, because a DECLARED solid is an
        # empty dash list and is indistinguishable from an absent key by
        # truth value -- scheme-s2gmanual declares `p#lineplot solid' over a
        # dashed p#line, which a truthiness test would silently misrender.
        self.p_lineplot_patterns: list = [
            self._lpattern_chain(
                (f"linepattern p{i}lineplot", "linepattern plineplot",
                 f"linepattern p{i}", "linepattern p"))
            for i in range(1, 16)
        ]
        # Kept under its historical name for the connected-plot path and for
        # the scheme fixture, which still means p#line by it.
        # Stata's chain for it (style/linestyle-p#.style: `set pattern
        # scheme p#line') is p#line -> pline -> p# -> p, so a user's
        # `linepattern p1 dash' after `#include s2color' dashes the
        # connecting line, as Stata does (measured 24sep2026), and s1mono's,
        # stmono1's and s1manual's declared p#line stops it.
        self.p_line_patterns: list = [
            self._lpattern_chain(
                (f"linepattern p{i}line", "linepattern pline",
                 f"linepattern p{i}", "linepattern p"))
            for i in range(1, 16)
        ]
        # Colour of a plain line plot: `color p#lineplot' where the scheme
        # declares it, `color p#' otherwise -- NOT `color p#line'.  s1mono
        # declares `color p#line black'; Stata draws #606060 / #a0a0a0 /
        # #808080 for three overlaid line charts, and dash drew three
        # identical black lines.
        _plp = [self._stub_color_alpha(i, "lineplot") for i in range(1, 16)]
        self.p_lineplot_colors: list[str] = [c for c, _ in _plp]
        self.p_lineplot_alphas: "list[float | None]" = [a for _, a in _plp]

        # Default line/grid widths
        self.default_line_width: float = self._lwidth(
            "linewidth p", OptionTranslator.translate_lwidth("medium"))
        # ...and per plot, through Stata's chains (plot_line_width); the
        # widths each declared key resolves to, so a bad one warns once.
        self._plot_lwidth_memo: dict = {}
        self.grid_line_width: float = self._lwidth(
            "linewidth major_grid", OptionTranslator.translate_lwidth("thin"))
        # `linewidth minor_grid' is `thin' in every shipped scheme.
        self.minor_grid_line_width: float = self._lwidth(
            "linewidth minor_grid", OptionTranslator.translate_lwidth("thin"))
        # `linewidth axisline', `thin' in every shipped scheme.  It was
        # extracted, shipped in all twenty files and the fallback dict,
        # and read by nothing: every axis line was Bokeh's 1px.  Applied
        # in apply_to_figure.  (`color foreground' is carried alongside
        # it in the same files; it is read first, as foreground_color, and
        # is what `fg' means (WP-30 P1.13a).)
        self.axis_line_width: float = self._lwidth(
            "linewidth axisline", OptionTranslator.translate_lwidth("thin"))

        # `intensity p', the root of the p#bar and p#area chains below and
        # of p_other_band_styles.  `intensity bar' and `intensity area' are
        # graph bar's keys, which twoway's bar and area ignore (measured,
        # WP-30 P1.2b), so they are no longer read (register P1.2.8).
        self.fill_alpha: float = self._intensity("intensity p", 0.8)

        # Font sizes.  `gsize text' is parsed into _props and carried by
        # every shipped file, but it has no attribute: Stata's
        # scheme_other.sthlp calls it the "default text size when other
        # size not specified", and every text dash draws is drawn by Stata
        # through a text box style naming its own size key (no file under
        # ado/base/style sets a size from `scheme text').  BUGS.md "The
        # scheme's gsize text is parsed and read by nothing" retired it.
        self.heading_font_size: str = self._gsize("gsize heading", "13pt")
        self.axis_title_font_size: str = self._gsize("gsize axis_title", "10pt")
        self.tick_label_font_size: str = self._gsize("gsize tick_label", "10pt")
        # `gsize note' exists in every scheme, but Stata's note textbox does
        # not read it (textboxstyle-small_body.style is what note() uses),
        # so this is parsed for the fidelity fixture and drawn from nowhere.
        self.note_font_size: str = self._gsize("gsize note", "9pt")
        # The text-box sizes Stata does read; defaults are s2color's.
        self.subheading_font_size: str = self._gsize("gsize subheading", "11pt")
        self.body_font_size: str = self._gsize("gsize body", "10pt")
        self.small_body_font_size: str = self._gsize("gsize small_body", "8pt")
        self.key_label_font_size: str = self._gsize("gsize key_label", "10pt")
        # WP-45 ST-17: title(), subtitle() and caption() are drawn in the
        # text box style `textboxstyle title|subtitle|caption' names
        # (heading, subheading and body in every shipped scheme; measured:
        # `textboxstyle title subheading' draws the title as size(medium)
        # color(black), style_leaf_truth.json D_textboxstyle).
        self.title_font_size: str = self.heading_font_size
        self.subtitle_font_size: str = self.subheading_font_size
        self.subtitle_color: str = self.subheading_color
        self.caption_font_size: str = self.body_font_size
        self.caption_color: str = self.body_color
        for _box, _dflt in (("title", "heading"), ("subtitle", "subheading"),
                            ("caption", "body")):
            _nm = str(self._props.get(f"textboxstyle {_box}", "")
                      or "").strip().strip('"').strip()
            if not _nm or _nm == _dflt:
                continue
            try:
                _st = self.textbox_style(_nm)
            except AttributeError:   # a p# style before its sizes exist
                _st = None
            if _st is None:
                continue
            if _box == "title":
                self.title_font_size, self.title_color = _st
            elif _box == "subtitle":
                self.subtitle_font_size, self.subtitle_color = _st
            else:
                self.caption_font_size, self.caption_color = _st

        # note()'s text box: Stata draws note() in `textboxstyle note'
        # (small_body in s2color; economist's reverse_big, a white medlarge
        # note in an emidblue box; s1manual's key_label), and that box's
        # style file names the keys it reads.  The shipped files carry the
        # directive and the keys (scripts/extract_scheme_truth.py).
        self._init_note_textbox()

        # Reference lines, xline() and yline(): twoway draws them in the
        # `gridlinestyle' class default, whose style file reads `linestyle
        # xyline', which reads these three keys.  s2color: cranberry,
        # solid, medium; stcolor: black, dash (measured 24sep2026 from
        # twoway's SVG export).  An explicit lcolor()/lpattern()/lwidth()
        # still wins (_dash_reference_lines).
        self.xyline_color: "str | None" = self._line_color(
            "color xyline", "#c10534")
        self.xyline_dash: list = self._lpattern("linepattern xyline")
        self.xyline_width: float = self._bounded_lwidth(
            "linewidth xyline", OptionTranslator.translate_lwidth("medium"))
        # Whether the default reference line reaches the frame at its low
        # (bottom/left) and high end (WP-30 P1.21b): gridlinestyle-default
        # reads `yesno xyline_extend_low/high', yes under every shipped
        # scheme.
        self.xyline_extend_low: bool = self._yesno(
            "yesno xyline_extend_low", True)
        self.xyline_extend_high: bool = self._yesno(
            "yesno xyline_extend_high", True)
        # by()'s shared chrome (WP-30 P1.15c): where the one legend and the
        # one colour key go (bygraph_g.class SetLegend/SetClegend read
        # by_legend_* and zyx2legend_*), which panels draw axes and titles
        # (parse_settings, set_outer_axes: the by_* yesno keys), and the
        # panel label's box (bygraphstyle-default.style: the subtitle as a
        # textbox in the fill of `textboxstyle subtitle', outlined in
        # `color bylabel_outline' at the foreground width, with the
        # subheading margins).
        self.by_legend_position: int = self._bounded_int(
            "clockdir by_legend_position", 6, 0, 12, "by_legend_position")
        self.by_legend_ring: int = self._bounded_int(
            "gridringstyle by_legend_ring", 3, 0, 100, "by_legend_ring")
        self.zyx2_position: int = self._bounded_int(
            "clockdir zyx2legend_position", 3, 0, 12, "zyx2legend_position")
        self.zyx2_ring: int = self._bounded_int(
            "gridringstyle zyx2legend_ring", 4, 0, 100, "zyx2legend_ring")
        # WP-42 sil:SD-4: the colour key's thickness and length, in
        # relative units (scheme-s2color.scheme:185-186, huge and zero; every
        # shipped scheme inherits them).  The scheme's contours_* keys are
        # read by twoway and change nothing it draws (measured,
        # colorvar_steps_truth.json Z_*), so dash reads none of them.
        self.clegend_width_rs: float = self._gsize_units(
            "gsize clegend_width", "huge")
        self.clegend_height_rs: float = self._gsize_units(
            "gsize clegend_height", "zero")
        self.by_flags: dict = {
            k: self._yesno("yesno by_" + k, v)
            for k, v in _DASH_BY_FLAG_DEFAULTS.items()}
        # text() and ttext()'s text box (WP-30 P1.10): `textboxstyle
        # text_option' reads these keys (scheme-s2color.scheme:149-2099):
        # its size and colour, its box's outline and fill, the compass
        # direction it is placed in from its point, whether it is boxed,
        # the outline's width, its margin, its justification and its
        # vertical alignment.  Defaults are s2color's.
        self.text_option_font_size: str = self._gsize(
            "gsize text_option", "10pt")
        self.text_option_color: str = self._color(
            "color text_option", "#000000")
        self.text_option_line_color: str = self._color(
            "color text_option_line", "#000000")
        self.text_option_fill_color: str = self._color(
            "color text_option_fill", "#d9e6eb")
        _tp = str(self._props.get("compass2dir text_option", "")
                  or "center").strip().lower()
        _tp = {"center": "c", "north": "n", "neast": "ne", "east": "e",
               "seast": "se", "south": "s", "swest": "sw", "west": "w",
               "nwest": "nw"}.get(_tp, _tp)
        self.text_option_placement: str = (
            _tp if _tp in _DASH_ADDED_TEXT_PLACE else "c")
        self.text_option_box: bool = self._yesno("yesno text_option", False)
        self.text_option_line_width: float = self._bounded_lwidth(
            "linewidth text_option", OptionTranslator.translate_lwidth("thin"))
        _tm = str(self._props.get("margin text_option", "")
                  or "zero").strip()
        self.text_option_margin: str = (
            _tm if _tm in self._MARGINSTYLES else "zero")
        _tj = str(self._props.get("horizontal text_option", "")
                  or "center").strip()
        self.text_option_justification: str = (
            _tj if _tj in ("left", "center", "right") else "center")
        _tv = str(self._props.get("vertical_text text_option", "")
                  or "middle").strip()
        self.text_option_vertical: str = (
            _tv if _tv in ("top", "middle", "bottom", "baseline") else
            "middle")
        # legend()'s own title(), subtitle(), note() and caption() are
        # drawn in `textboxstyle leg_<box>' (scheme-s2color.scheme:1322-
        # 1325; stcolor's leg_title is legend_title), not in the key
        # text's style (WP-43 LT-1).
        self.legend_text_styles: dict = {
            box: self._legend_text_style(box, dflt)
            for box, dflt in (("title", "heading"),
                              ("subtitle", "subheading"),
                              ("note", "small_body"),
                              ("caption", "body"))}
        self.by_label_fill: str = self._color("color by_label_fill",
                                              "#d9e6eb")
        # The title boxes' fill and frame (WP-43 LT-8): title(), note(),
        # caption() and the edge titles are drawn in text box styles
        # whose files read `set fillcolor scheme textbox' and `set
        # linestyle scheme textbox'; `color textbox_line' and `linewidth
        # textbox_line' are dash's derived keys, the colour and width of
        # `linestyle textbox' (the foreground's, black and thin, in every
        # shipped scheme).  The subtitle's style may name another fill
        # (stcolor's subheading_gs: bylabel_outline), by_label_fill.
        self.textbox_fill_color: str = self._color(
            "color textbox", self.text_option_fill_color)
        self.textbox_line_color: str = self._color(
            "color textbox_line", self.foreground_color)
        self.textbox_line_width: float = self._bounded_lwidth(
            "linewidth textbox_line", OptionTranslator.translate_lwidth("thin"))
        self.by_label_outline: str = self._color("color bylabel_outline",
                                                 "#d9e6eb")
        try:
            _blw = OptionTranslator.resolve_size(
                str(self._props.get("linewidth foreground", "") or "thin"),
                "line", 0.576)
        except ValueError:
            _blw = 0.2 * OptionTranslator.PT_PER_RS
        self.by_label_line_pt: float = max(0.0, float(_blw))
        _bm = self.margin_sides(str(self._props.get(
            "margin subheading", "") or "vsmall").strip()) or \
            self.margin_sides("vsmall")
        _bm = [float(v[1]) / OptionTranslator.PT_PER_RS
               if isinstance(v, tuple) else float(v) for v in _bm]
        self.by_label_margin_rs: tuple = (_bm[3], _bm[2])

        # The plot region's border, EFFECTIVE (plotregionstyle twoway ->
        # areastyle twoway_plotregion -> its linestyle), as the shipped
        # files carry it: `color plotregion_line' is white in s2color (on
        # a white plot region), black where the border is the foreground
        # line (s1color, s1mono), and `none' in economist, which draws no
        # border -- None here.  plotregion(lcolor()) still wins.
        self.plotregion_line_color: "str | None" = self._line_color(
            "color plotregion_line", "#ffffff")
        self.plotregion_line_width: float = self._bounded_lwidth(
            "linewidth plotregion", OptionTranslator.translate_lwidth("thin"))

        # Graph dimensions, in inches, as Stata schemes declare them.
        # Section 10 consumes them for figure proportions.  Only `graphsize
        # x' and `graphsize y' size a graph.  A bare `graphsize N' is the
        # class default, which scheme.class's `style' program returns only
        # for an EMPTY id, and every graph family asks for `scheme x' and
        # `scheme y' (style/graphstyle-default.style), so Stata reads it for
        # no graph's size: with no `graphsize x', twoway fails r(198), and
        # `#include s2color' then `graphsize 3' draws 5.5 x 4in (measured
        # 24sep2026).  A missing x or y stays None, "no declared size".
        self.graphsize_x: "float | None" = self._float("graphsize x", None)
        self.graphsize_y: "float | None" = self._float("graphsize y", None)
        # WP-30 P1.3a: twoway's default tick count on each axis
        # (`numticks_g horizontal_major' / `vertical_major', 5 in every
        # shipped scheme) and its plot-region margin (`margin twoway', D-21a;
        # an unknown style keeps medsmall's 2.2, silently).
        self.numticks_x: int = self._bounded_int(
            "numticks_g horizontal_major", 5, 1, 25,
            "numticks_g horizontal_major") or 5
        self.numticks_y: int = self._bounded_int(
            "numticks_g vertical_major", 5, 1, 25,
            "numticks_g vertical_major") or 5
        self.plot_margin_rs: float = _DASH_MARGIN_RS.get(
            self._props.get("margin twoway", "").strip().lower(), 2.2)
        # WP-30 P1.20b: the margin ladder (`gsize <x>margin relative<v>'),
        # an unreadable value keeping s2color's, silently; and the four
        # sides of `margin twoway' through it (S21's plot_margin_rs on
        # every side for a style the table does not hold).
        self.margin_ladder: dict = {}
        for _k, _v in self._MARGIN_LADDER.items():
            _raw = self._props.get("gsize " + _k, "").strip().lower()
            _mm = re.fullmatch(r"relative([0-9]{1,4})(?:p([0-9]{1,4}))?",
                               _raw)
            try:
                _rv = (float(_mm.group(1) + "." + (_mm.group(2) or "0"))
                       if _mm else float(_raw[:32]))
            except (TypeError, ValueError):
                _rv = _v
            self.margin_ladder[_k] = (_rv if math.isfinite(_rv)
                                      and 0 <= _rv <= 100 else _v)
        self.plot_margin_sides: list = (self.margin_sides(
            self._props.get("margin twoway", "").strip().lower())
            or [self.plot_margin_rs] * 4)
        # The reference length absolute sizes (#pt, #in, #cm) convert at
        # (WP-30 P1.12a, Evidence E2/E4): the smaller graphsize side, as a
        # Stata relative size is min(width, height)/100 of the graph.
        _gx, _gy = self.graphsize_x, self.graphsize_y
        if getattr(self, "_ref_override", None):
            # WP-31 E11: a figure's own min(xsize, ysize)
            # (_dash_scheme_at_ref).
            self.size_ref_in: float = float(self._ref_override)
        elif (_gx is not None and _gy is not None and math.isfinite(_gx)
                and math.isfinite(_gy) and _gx > 0 and _gy > 0):
            self.size_ref_in = float(min(_gx, _gy))
        else:
            self.size_ref_in = 4.0
        # The scheme's bare `symbolsize' (no class), twoway's size for an
        # msize() name it does not know: medium in s2color (and every scheme
        # that includes it), large in Stata's economist (fixture
        # size_units_truth.json, economist_marker_20..23).  Medium when the
        # scheme file does not carry the line.
        self.marker_fallback_kw: str = (
            self._props.get("symbolsize", "").strip().lower() or "medium")
        if self.marker_fallback_kw not in OptionTranslator._SYMBOLSIZE_RS:
            self.marker_fallback_kw = "medium"
        # `gsize label_gap', the marker label's gap from the marker's edge
        # (half_tiny, 2pt, in every Stata scheme; Evidence E5).
        self.label_gap_pt: float = (
            OptionTranslator.css_to_pt(self._gsize("gsize label_gap", "2pt"))
            or 2.0
        )

        # Grid visibility.
        #
        # A Stata grid belongs to an AXIS, and the key is named for that
        # axis's orientation, not for the direction of the lines:
        #   style/axisstyle-horizontal_default.style:18
        #       set draw_major_grid    scheme draw_major_hgrid
        #   style/axisstyle-vertical_default.style:18
        #       set draw_major_grid    scheme draw_major_vgrid
        # The horizontal axis is x, and its major grid lines are the VERTICAL
        # ones at the x ticks; the vertical axis is y, and its lines are
        # HORIZONTAL.  The comment that used to sit here had it backwards.
        #
        # The y-axis flag came from `yesno draw_major_grid', which is DEAD at
        # scheme level -- grep "scheme draw_major_grid" over Stata's
        # style/ directory returns nothing.  Every scheme declares it `no',
        # so the flag read False everywhere and looked plausible, while
        # Stata's real answer for fifteen of the twenty is `yes'.
        self.draw_major_hgrid: bool = self._yesno("yesno draw_major_hgrid", False)
        self.draw_major_vgrid: bool = self._yesno("yesno draw_major_vgrid", False)
        # The minor grid, by the same per-axis rule (axisstyle-horizontal_
        # default.style: `set draw_minor_grid scheme draw_minor_hgrid').
        # Every shipped scheme says no on both axes; `color minor_grid' was
        # applied unconditionally, and Bokeh's five minor ticks per
        # interval then drew four lines Stata never draws.
        self.draw_minor_hgrid: bool = self._yesno("yesno draw_minor_hgrid", False)
        self.draw_minor_vgrid: bool = self._yesno("yesno draw_minor_vgrid", False)

        # The chrome (WP-30 P1.2a), each key as Stata's style files read it
        # (measured in twoway 03oct2026: s2color's y labels rotate -90 and
        # its ticks are 1.388 units, outside, black, .2 wide; stcolor's
        # grid is dashed; s1rcolor's ticks white; economist's y axis on the
        # right with no line or ticks, its x ticks inside).
        # Tick-label angles (ticksetstyle-major_*_default.style: `set
        # tickangle scheme horizontal_tick|vertical_tick').
        self.tick_angle_x: float = self._angle(
            "anglestyle horizontal_tick", 0.0)
        self.tick_angle_y: float = self._angle(
            "anglestyle vertical_tick", 0.0)
        # Grid patterns (gridstyle-major|minor.style -> linestyle).
        self.major_grid_dash: list = self._lpattern("linepattern major_grid")
        self.minor_grid_dash: list = self._lpattern("linepattern minor_grid")
        # The tick's colour, width, length and side (tickstyle-major.style).
        self.tick_color: "str | None" = self._line_color(
            "color tick", "#000000")
        self.minortick_color: "str | None" = self._line_color(
            "color minortick", self.tick_color or "#000000")
        self.tick_line_width: float = self._bounded_lwidth(
            "linewidth tick", self.axis_line_width)
        self.tick_length_px: float = self._tick_length_px()
        # WP-31 D1: the minor ticks' length, width and label (twoway's
        # tickstyle-minor.style: `gsize minortick half_tiny', `linewidth
        # minortick thin', textboxstyle minortick_label in `gsize
        # minortick_label vsmall' and `color tick_label'), the gap between
        # a tick and its label (`gsize tickgap half_tiny') and the default
        # minor tick counts (`numticks_g horizontal_minor|vertical_minor
        # 0': no minor tick unless asked).
        self.minortick_length_px: float = self._tick_length_px(
            "gsize minortick", 2.0, "half_tiny")
        self.tickgap_px: float = self._tick_length_px(
            "gsize tickgap", 2.0, "half_tiny")
        # WP-31 D7: the gap between an axis's labels and its title.
        self.axis_title_gap_px: float = self._tick_length_px(
            "gsize axis_title_gap", 1.0, "minuscule")
        self.minortick_line_width: float = self._bounded_lwidth(
            "linewidth minortick", self.tick_line_width)
        self.minortick_label_font_size: str = self._gsize(
            "gsize minortick_label", self._GSIZE_PT.get("vsmall", "6pt"))
        self.numticks_minor: dict = {
            "x": self._bounded_int("numticks_g horizontal_minor", 0, 0, 50,
                                   "minor tick count") or 0,
            "y": self._bounded_int("numticks_g vertical_minor", 0, 0, 50,
                                   "minor tick count") or 0}
        self.tick_position: str = self._choice(
            "tickposition axis_tick", ("outside", "inside", "crossing"),
            "outside", "tick position")
        # Each axis role's style: twoway's axis 1 is *_default, axis 2
        # *_nogrid (t/twowaygraph_g.class).
        _h = tuple(k for k in self._AXISSTYLE_FLAGS if k.startswith("h"))
        _v = tuple(k for k in self._AXISSTYLE_FLAGS if k.startswith("v"))
        self.axis_styles: dict = {
            ("x", 1): self._choice("axisstyle horizontal_default", _h,
                                   "horizontal_default", "axisstyle"),
            ("y", 1): self._choice("axisstyle vertical_default", _v,
                                   "vertical_default", "axisstyle"),
            ("x", 2): self._choice("axisstyle horizontal_nogrid", _h,
                                   "horizontal_nogrid", "axisstyle"),
            ("y", 2): self._choice("axisstyle vertical_nogrid", _v,
                                   "vertical_nogrid", "axisstyle"),
        }
        self.alt_xaxes: bool = self._yesno("yesno alt_xaxes", False)
        self.alt_yaxes: bool = self._yesno("yesno alt_yaxes", False)
        # The text boxes' justification (textboxstyle-<name>.style: `set
        # horizontal scheme <name>') and twoway's clock positions.
        self.text_just: dict = {
            k: self._choice(f"horizontal {k}", ("left", "center", "right"),
                            "center", "justification")
            for k in ("heading", "subheading", "body", "small_body")}
        self.text_clock: dict = {
            k: self._bounded_int(f"clockdir {k}_position", d, 0, 12,
                                 "clock position")
            for k, d in (("title", 12), ("subtitle", 12), ("note", 7),
                         ("caption", 7))}
        # The four boxes' rings (WP-31 D3): `gridringstyle <box>_ring',
        # twoway's order of the boxes on one side (a larger ring further
        # out); absent from a scheme file, s2color's.
        self.text_ring: dict = {
            k: self._bounded_int(f"gridringstyle {k}_ring", d, 0, 9, "ring")
            for k, d in (("title", 7), ("subtitle", 6), ("caption", 5),
                         ("note", 4))}
        # S3 batch 17: `yesno title_span', `subtitle_span' and
        # `caption_span', span's default for those boxes (economist's are
        # yes: twoway places its three on the graph region, its note on
        # the plot region; economist_truth.json band B_yalt, B_keyoff).
        # Absent or unreadable is no.
        self.text_span: dict = {
            k: self._yesno(f"yesno {k}_span", False)
            for k in ("title", "subtitle", "caption")}
        # The edge titles' text boxes (WP-31 D2): `textboxstyle t1title'
        # .. `r2title' (s2color: subheading for the 1 titles, body for the
        # 2 titles).  b2title reads `textboxstyle b1title', as twoway's
        # parser builds it (graph_g.class parse_and_log_titles; measured:
        # twoway draws b2title() medium, t2title() medsmall).
        self.edge_title_styles: dict = {
            k: self._choice(f"textboxstyle {src}",
                            tuple(self._TEXTBOX_STYLES),
                            "subheading" if src[1] == "1" else "body",
                            "textbox style")
            for k, src in (("t1title", "t1title"), ("t2title", "t2title"),
                           ("b1title", "b1title"), ("b2title", "b1title"),
                           ("l1title", "l1title"), ("l2title", "l2title"),
                           ("r1title", "r1title"), ("r2title", "r2title"))}
        # Parsed for S16 (P1.2b): the p#bar / p#area intensity chains
        # (p#stub -> pstub -> p# -> p, as _first_present walks every p#
        # cycle); naturally_white is read first (above).
        self.p_bar_intensity: "list[float]" = [
            self._intensity(self._first_present(
                (f"intensity p{i}bar", "intensity pbar", f"intensity p{i}",
                 "intensity p")) or "intensity p", self.fill_alpha,
                clamp=False)
            for i in range(1, 16)]
        self.p_area_intensity: "list[float]" = [
            self._intensity(self._first_present(
                (f"intensity p{i}area", "intensity parea", f"intensity p{i}",
                 "intensity p")) or "intensity p", self.fill_alpha,
                clamp=False)
            for i in range(1, 16)]

        # Default marker size for the p cycle, and legend placement.
        # Parsed only; consumers land in sections 10 and 11.
        self.symbolsize: str = self._props.get("symbolsize p", "").strip()
        # ...and the size the renderer actually draws.  Parsed but never
        # consumed: every scheme drew an 8px marker, so stcolor's `small'
        # and economist's `large' were indistinguishable.
        self.marker_size: float = self._markersize_px(self.symbolsize)
        # ...per plot, through Stata's chain: style/markerstyle-p#.style
        # says `set size scheme p#', which falls back from `symbolsize p#'
        # to `symbolsize p'.  One size for every plot drew a user's
        # `symbolsize p1 huge' nowhere, and under s1manual -- whose file
        # declares `symbolsize p1'..`p9' 2.2 -- drew `symbolsize p huge'
        # where Stata keeps 2.2 (measured 24sep2026, S3 batch).
        self.p_marker_sizes: list[float] = [
            self._markersize_px(self._props.get(self._first_present(
                (f"symbolsize p{i}", "symbolsize p")) or "", ""))
            for i in range(1, 16)
        ]
        # Stata's clockdir is a numeric clock position (1-12), so expose it as
        # a number rather than the raw string — consumers compare it as one.
        # Range-checked: a hostile 99 used to reach _DASH_CLOCK_SIDE.get(
        # clock, "right") and place the legend without a word.
        self.legend_position: "int | None" = self._bounded_int(
            "clockdir legend_position", None, 1, 12, "clock position")
        self.legend_cols: "int | None" = self._bounded_int(
            "numstyle legend_cols", None, 0, self._LEGEND_GRID_MAX,
            "legend column count")
        # `numstyle legend_rows': 0 in every shipped scheme, meaning "as
        # many as the columns need".
        self.legend_rows: int = self._bounded_int(
            "numstyle legend_rows", 0, 0, self._LEGEND_GRID_MAX,
            "legend row count") or 0
        # WP-31 D4: the legend's key geometry (legendstyle-default.style):
        # `gsize legend_key_xsize' 13, `legend_key_ysize' medsmall,
        # `legend_key_gap' vsmall, `legend_row_gap' tiny, `legend_col_gap'
        # large (read, not drawn), in Stata's relative units; `margin
        # legend' and `margin legend_boxmargin' (small) in pixels; the
        # ring, 3 (outside the plot, inside note and caption); and the
        # column-first and span switches.  Absent or unreadable is
        # s2color's value, silently, as for every other size.
        self.legend_key_xsize: float = self._gsize_units(
            "gsize legend_key_xsize", 13.0)
        self.legend_key_ysize: float = self._gsize_units(
            "gsize legend_key_ysize", "medsmall")
        self.legend_key_gap: float = self._gsize_units(
            "gsize legend_key_gap", "vsmall")
        self.legend_row_gap: float = self._gsize_units(
            "gsize legend_row_gap", "tiny")
        self.legend_col_gap: float = self._gsize_units(
            "gsize legend_col_gap", "large")
        self.legend_margin: int = self._margin_px("margin legend", "small")
        self.legend_boxmargin: int = self._margin_px(
            "margin legend_boxmargin", "small")
        self.legend_ring: int = self._bounded_int(
            "gridringstyle legend_ring", 3, 0, 9, "ring")
        if self.legend_ring is None:
            self.legend_ring = 3
        self.legend_col_first: bool = self._yesno(
            "yesno legend_col_first", False)
        self.legend_span: bool = self._yesno("yesno legend_span", False)
        # S3 batch 7 (D80): legend(style(zyx2))'s grid, gaps and key size
        # (legendstyle-zyx2.style reads them in place of the legend_*
        # keys above): `numstyle zyx2rows' 0 and `zyx2cols' 1, `gsize
        # zyx2rowgap' zero (tiny under stcolor, stmono1 and stmono2),
        # `zyx2colgap' large, `zyx2legend_key_gap' tiny and
        # `zyx2legend_key_xsize' vhuge by `zyx2legend_key_ysize' medium.
        # Absent or unreadable is s2color's value, silently.
        self.zyx2rows: int = self._bounded_int(
            "numstyle zyx2rows", 0, 0, self._LEGEND_GRID_MAX,
            "legend row count") or 0
        self.zyx2cols: int = self._bounded_int(
            "numstyle zyx2cols", 1, 0, self._LEGEND_GRID_MAX,
            "legend column count") or 0
        self.zyx2rowgap: float = self._gsize_units("gsize zyx2rowgap",
                                                   "zero")
        self.zyx2colgap: float = self._gsize_units("gsize zyx2colgap",
                                                   "large")
        self.zyx2legend_key_gap: float = self._gsize_units(
            "gsize zyx2legend_key_gap", "tiny")
        self.zyx2legend_key_xsize: float = self._gsize_units(
            "gsize zyx2legend_key_xsize", "vhuge")
        self.zyx2legend_key_ysize: float = self._gsize_units(
            "gsize zyx2legend_key_ysize", "medium")
        # `numstyle max_wted_symsize' (WP-31 C9): the most a weighted
        # marker is multiplied by.  yxview.class reads it as
        # cond(max, max, 10): absent, zero or unreadable is 10, the value
        # scheme-s2color.scheme declares and every shipped scheme inherits.
        _mws = self._props.get("numstyle max_wted_symsize", "").strip()
        try:
            _mwv = float(_mws) if _mws else 10.0
        except ValueError:
            _mwv = 10.0
        self.max_wted_symsize: float = (
            _mwv if math.isfinite(_mwv) and _mwv > 0 else 10.0)

        # A ci fit's band (BUGS.md, S3: "A ci band is filled in its line's
        # colour, where Stata fills it in pstyle ci").  twoway draws it in
        # areastyle ci -- style/areastyle-ci.style, shadestyle-ci.style,
        # linestyle-ci_area.style -- so the fill is `color ci_area' at
        # `intensity ci_area', the outline `color ci_arealine' at
        # `linewidth ci_area' and `linepattern ci_area'.  pstyle(ci2) has
        # three keys of its own -- `color ci2_area', `color ci2_arealine',
        # `linewidth ci2_area' -- and ci's intensity and pattern
        # (shadestyle-ci2.style, linestyle-ci2_area.style).  pstyle(ci) and
        # pstyle(ci2) both draw the fit line in `color ci_line', `linewidth
        # ci', `linepattern ci' (linestyle-ci.style; linestyle-ci2.style
        # reads the same keys).  Measured 24sep2026 from the graph object
        # for the four ci types under all twenty schemes (test/fixtures/
        # ci_band_style_truth.json).  The defaults are s2color's.
        _ci_int = self._intensity("intensity ci_area", 1.0)
        _ci_dash = self._lpattern_chain(("linepattern ci_area",))
        self.ci_band_styles: dict = {}
        for _w, _fill in (("ci", "#c0c0c0"), ("ci2", "#e5daa5")):
            _fc, _fa = self._band_color(f"color {_w}_area", _fill)
            _oc, _oa = self._band_color(f"color {_w}_arealine", _fc or _fill)
            self.ci_band_styles[_w] = {
                "fill": _fc, "fill_alpha": _fa, "intensity": _ci_int,
                "line": _oc, "line_alpha": _oa,
                "line_width": self._bounded_lwidth(
                    f"linewidth {_w}_area", self.default_line_width),
                "line_dash": list(_ci_dash),
            }
        _lc, _la = self._band_color("color ci_line", "#808080")
        _ci_line = {
            "line": _lc, "line_alpha": _la,
            "line_width": self._bounded_lwidth("linewidth ci",
                                              self.default_line_width),
            "line_dash": self._lpattern_chain(("linepattern ci",)),
        }
        self.ci_line_styles: dict = {"ci": _ci_line, "ci2": dict(_ci_line)}
        # The histogram's own style (WP-30 P1.4a): shadestyle-histogram
        # .style is `color histogram' at `intensity histogram', and
        # linestyle-histogram.style `color histogram_line' at `linewidth
        # histogram'.  twoway draws every histogram layer in it, whatever
        # its position (measured 03oct2026).  The defaults are s2color's
        # (khaki, stone, full, medium), as the CI band's are.
        self.histogram_color, self.histogram_alpha = self._color_alpha(
            "color histogram", "#cac27e")
        self.histogram_line_color, self.histogram_line_alpha = (
            self._band_color("color histogram_line", "#d7d29e"))
        self.histogram_intensity: float = self._intensity(
            "intensity histogram", 1.0, clamp=False)
        self.histogram_line_width: float = self._bounded_lwidth(
            "linewidth histogram", self.default_line_width)
        # ...and under pstyle(p#) or astyle(p#): the outline is linestyle
        # p#other -- `color p#otherline' at `linewidth p#other' and
        # `linepattern p#other' (linestyle-p#other.style) -- each down
        # Stata's p#stub -> pstub -> p# -> p chain; economist's `linewidth
        # pother thick' is the one key a shipped scheme sets.  The fill is
        # shadestyle p#'s chain, `color p#shade' at `intensity p#shade'
        # (style/shadestyle-p#.style), not p#other's `intensity p#bar':
        # measured (WP-31 E7, test/fixtures/colour_width_edges_truth.json
        # ci.*), `intensity p1bar inten200' leaves an lfitci pstyle(p1)
        # band at inten80, `intensity p1shade inten200' draws it at twice
        # full (#0d2438) -- above full is kept, as the histogram's is --
        # and `color p1shade red' draws it red where `color p1other red'
        # changes nothing.
        self.p_other_band_styles: list = []
        for _i in range(1, 16):
            _fc, _fa = self._stub_color_alpha(_i, "shade")
            _oc, _oa = self._stub_color_alpha(_i, "otherline")
            _ik = self._first_present((f"intensity p{_i}shade",
                                       "intensity pshade",
                                       f"intensity p{_i}", "intensity p"))
            self.p_other_band_styles.append({
                "fill": _fc, "fill_alpha": _fa,
                "intensity": (self._intensity(_ik, self.fill_alpha,
                                              clamp=False) if _ik
                              else self.fill_alpha),
                "line": _oc, "line_alpha": _oa,
                "line_width": self._band_lwidth(
                    (f"linewidth p{_i}other", "linewidth pother",
                     f"linewidth p{_i}")),
                "line_dash": self._lpattern_chain(
                    (f"linepattern p{_i}other", "linepattern pother",
                     f"linepattern p{_i}", "linepattern p")),
            })
        # WP-45 PIC-7: rarea's bound lines are linestyle p#area's width
        # (`linewidth p#area' -> `parea' -> `p#' -> `p'), measured apart
        # from p#other's (test/fixtures/economist_truth.json widths.rarea:
        # economist's parea 0.2 where pother is 0.8; wt45's parea vthin).
        self.p_area_line_widths: list = [
            self._band_lwidth((f"linewidth p{_i}area", "linewidth parea",
                               f"linewidth p{_i}"))
            for _i in range(1, 16)]
        self._init_bar_family()
        self._init_dot_family()
        self._init_box_family()
        self._init_pie_family()
        self._init_matrix_family()

    def _relsize(self, key: str, default: float) -> float:
        """A ``relsize`` directive (``67pct``; ``neg100pct`` is -100) as
        its percent, a finite number in [-100, 10000]; anything else is
        *default*."""
        raw = self._props.get(key, "").strip().strip('"').lower()[:32]
        if raw.endswith("pct"):
            raw = raw[:-3]
        if raw.startswith("neg"):
            raw = "-" + raw[3:]
        try:
            v = float(raw)
        except ValueError:
            return float(default)
        return v if math.isfinite(v) and -100 <= v <= 10000 \
            else float(default)

    def _init_bar_family(self) -> None:
        """graph bar's and graph hbar's keys (WP-52 GB-4), which twoway
        does not read: the gaps in percent of a bar's width, the fill and
        outline (the p#bar colour at ``intensity bar`` and ``intensity
        bar_line``, ``linewidth pbar`` wide; twoway's bar reads the p#bar
        intensity chain instead), the bar labels' style, place, gap and size, the plot
        region's margin and the five axis styles' (line, ticks) flags.  A
        scheme file without a key reads s2color's (``_FALLBACK_PROPS``)."""
        T = OptionTranslator
        self.bar_gap: float = self._relsize("relsize bar_gap", 0.0)
        self.bar_group_gap: float = self._relsize("relsize bar_groupgap", 67.0)
        self.bar_supgroup_gap: float = self._relsize(
            "relsize bar_supgroupgap", 200.0)
        self.bar_outer_gap: float = self._relsize("relsize bar_outergap", 20.0)
        self.bar_fill_intensity: float = self._intensity(
            "intensity bar", 1.0, clamp=False)
        self.bar_line_intensity: float = self._intensity(
            "intensity bar_line", 1.0, clamp=False)
        self.bar_fill: list = [
            GlyphMapper._blend_intensity(c, self.bar_fill_intensity,
                                         self.naturally_white)
            if self.bar_fill_intensity != 1.0 else c
            for c in self.p_bar_colors]
        self.bar_line: list = [
            GlyphMapper._blend_intensity(c, self.bar_line_intensity,
                                         self.naturally_white)
            if self.bar_line_intensity != 1.0 else c
            for c in self.p_bar_colors]
        name = lambda k, d: ((self._props.get(k, "")
                              or self._FALLBACK_PROPS.get(k, ""))
                             .strip().strip('"').lower()[:64] or d)
        self.bar_line_width: float = self._lwidth(
            "linewidth pbar", T.translate_lwidth("thin"))
        self.bar_label_style: str = name("barlabelstyle bar", "none")
        self.bar_label_pos: str = name("barlabelpos bar", "outside")
        self.bar_label_gap_px: float = (
            self._gsize_units("gsize barlabel_gap", "tiny")
            * T.PT_PER_RS * T.PX_PER_PT)
        self.bar_label_size: str = self._gsize("gsize pbarlabel", "8pt")
        # An outer over()'s labels: tickstyle major_notickbig's text.
        self.bar_super_label_size: str = self._gsize(
            "gsize tick_biglabel", "11pt")
        self.bar_super_label_color: str = self._color(
            "color tick_biglabel", "#000000")
        sides = self.margin_sides(name("margin bargraph", "bargraph")) \
            or self.margin_sides("bargraph")
        self.bar_margin_sides: list = sides
        self.bar_margin_rs: float = max(
            [float(v) for v in sides if not isinstance(v, tuple)] or [3.5])
        self.bar_axis: dict = {
            k: self._AXISSTYLE_FLAGS.get(name("axisstyle " + k, ""),
                                         (True, True))
            for k in ("bar_super", "bar_group", "bar_var",
                      "bar_scale_horiz", "bar_scale_vert")}

    def _init_dot_family(self) -> None:
        """graph dot's keys (WP-52 GD-2), which twoway does not read: the
        guide's dot count (``numstyle dot_num_dots``) and its reach
        beyond the plot in percent of the plot's span (``numstyle
        dot_extend_low`` and ``dot_extend_high``), the gaps in percent of
        a line's slot, and the rectangle guide's height (``gsize
        dot_rectangle``, relative units), fill (``color dot_area``),
        outline (``color dot_arealine``, ``linewidth dot_area``) and the
        line guide's look (``color dot_line``, ``linewidth dot_line``).
        The guide's dots are ``dots_style()``; a marker is the scheme's
        plot marker outlined at ``linewidth p`` (linestyle p#dotmark
        sets no width of its own: measured medium, 9.72 of 3240 units,
        gdot_truth.json).  A scheme file without a key reads s2color's
        (``_FALLBACK_PROPS``)."""
        T = OptionTranslator

        def number(key, default, lo, hi):
            raw = (self._props.get(key, "")
                   or self._FALLBACK_PROPS.get(key, "")).strip().strip('"')
            v = T.stata_number(raw[:32])
            return float(v) if v is not None and lo <= v <= hi \
                else float(default)
        self.dot_num_dots: int = int(number(
            "numstyle dot_num_dots", 100, 0, 100000))
        self.dot_extend_low: float = number(
            "numstyle dot_extend_low", 0, -100, 1000)
        self.dot_extend_high: float = number(
            "numstyle dot_extend_high", 0, -100, 1000)
        self.dot_gap: float = self._relsize("relsize dot_gap", -100.0)
        self.dot_group_gap: float = self._relsize("relsize dot_groupgap", 0.0)
        self.dot_supgroup_gap: float = self._relsize(
            "relsize dot_supgroupgap", 67.0)
        self.dot_outer_gap: float = self._relsize("relsize dot_outergap", 0.0)
        self.dot_rectangle_rs: float = self._gsize_units(
            "gsize dot_rectangle", "third_tiny")
        self.dot_area_color: str = self._color("color dot_area", "#404040")
        self.dot_area_line_color: str = self._color(
            "color dot_arealine", "#808080")
        self.dot_area_line_width: float = self._lwidth(
            "linewidth dot_area", T.translate_lwidth("medium"))
        self.dot_line_color: str = self._color("color dot_line", "#808080")
        self.dot_line_width: float = self._lwidth(
            "linewidth dot_line", T.translate_lwidth("medthick"))
        # `linewidth p', read once (default_line_width): a second read
        # warned twice of one bad value.
        self.dot_mark_line_width: float = self.default_line_width
        # The guide linetype() names when the command names none
        # (`dottypestyle dot': economist's is rectangle).
        self.dot_type: str = self._family_name("dottypestyle dot", "dot")
        if self.dot_type not in ("dot", "line", "rectangle"):
            self.dot_type = "dot"
        # The value axis's grid (`axisstyle dot_scale_horiz': economist's
        # horizontal_withgrid draws it, pair sch-economist-dot).
        self.dot_scale_grid: bool = self._family_name(
            "axisstyle dot_scale_horiz", "horizontal_nogrid").endswith(
                "withgrid")
        # `yesno swap_<family>_scaleaxis': the value axis on the other
        # side -- right for upright shapes, above for lying ones
        # (economist; measured for bar, hbar, dot, box and hbox).
        # A with-grid value axis's line and ticks (`linestyle
        # axis_withgrid', `ticksetstyle major_<side>_withgrid':
        # economist draws neither), as ``{"x": (line, ticks), "y": ...}``.
        _line = self._family_name("linestyle axis_withgrid",
                                  "foreground") != "none"
        self.scale_axis: dict = {
            letter: (_line, "notick" not in self._family_name(
                "ticksetstyle major_%s_withgrid" % side, ""))
            for letter, side in (("x", "horiz"), ("y", "vert"))}
        self.swap_scaleaxis: dict = {
            k: self._yesno("yesno swap_%s_scaleaxis" % k, False)
            for k in ("bar", "dot", "box")}

    def _family_name(self, key: str, default: str) -> str:
        """A graph family's style name: the file's, else s2color's
        (``_FALLBACK_PROPS``), else *default*; lower case, 64 characters
        at most."""
        return ((self._props.get(key, "") or self._FALLBACK_PROPS.get(key, ""))
                .strip().strip('"').lower()[:64] or default)

    def _family_number(self, key: str, default: float, lo: float,
                       hi: float) -> float:
        """A graph family's number: the file's where it is a number in
        [*lo*, *hi*], else *default*."""
        raw = (self._props.get(key, "")
               or self._FALLBACK_PROPS.get(key, "")).strip().strip('"')
        v = OptionTranslator.stata_number(raw[:32])
        return float(v) if v is not None and lo <= v <= hi \
            else float(default)

    def _family_fill(self, intensity: float) -> list:
        """The p# colours at *intensity*, as Stata fills a box or a
        slice (measured under the 26 schemes, wp53_scheme_chain.json)."""
        if intensity == 1.0:
            return list(self.p_colors)
        return [GlyphMapper._blend_intensity(c, intensity,
                                             self.naturally_white)
                for c in self.p_colors]

    def _init_box_family(self) -> None:
        """graph box's and graph hbox's keys (WP-53 SC-1), which twoway
        does not read: the gaps in percent of a box's width, the fill
        (the p# colour at ``intensity box``), the outline and whiskers
        (the p# colour, ``linewidth p`` wide), the median's look
        (``medtypestyle boxplot``: line, cline or marker), the styles of
        custom whiskers, a custom median line and a median marker, and
        the plot region's margins.  A scheme file without a key reads s2color's
        (``_FALLBACK_PROPS``)."""
        self.box_gap: float = self._relsize("relsize box_gap", 33.0)
        self.box_group_gap: float = self._relsize(
            "relsize box_groupgap", 100.0)
        self.box_supgroup_gap: float = self._relsize(
            "relsize box_supgroupgap", 200.0)
        self.box_outer_gap: float = self._relsize(
            "relsize box_outergap", 20.0)
        self.box_fill_intensity: float = self._intensity(
            "intensity box", 0.5, clamp=False)
        self.box_fill: list = self._family_fill(self.box_fill_intensity)
        self.box_line: list = list(self.p_colors)
        self.box_line_width: float = self.default_line_width
        med = self._family_name("medtypestyle boxplot", "line")
        self.box_medtype: str = med if med in ("line", "cline", "marker") \
            else "line"
        # cwhiskers, medtype(cline) and medtype(marker) (WP-53 BH-2):
        # the two line styles' names, and the marker style's keys.
        self.box_whisker_style: str = self._family_name(
            "linestyle box_whiskers", "ci")
        self.box_median_style: str = self._family_name(
            "linestyle box_median", "refline")
        self.box_marker_symbol: str = self._family_name(
            "symbol refmarker", "circle")
        self.box_marker_size: str = self._family_name(
            "symbolsize refmarker", "medlarge")
        self.box_marker_fill: str = self._color("color refmarker", "#c10534")
        self.box_marker_line: str = self._color(
            "color refmarkline", "#000000")
        self.box_margin_sides: list = self.margin_sides(
            self._family_name("margin boxgraph", "bargraph")) \
            or self.margin_sides("bargraph")
        self.hbox_margin_sides: list = self.margin_sides(
            self._family_name("margin hboxgraph", "bargraph")) \
            or self.margin_sides("bargraph")

    def _init_pie_family(self) -> None:
        """graph pie's keys (WP-53 SC-1): the first slice's angle in
        degrees and its direction, the explode distance and the labels'
        gap (relative units), the labels' style, the fill (the p# colour
        at ``intensity pie``) and the two margins round the pie."""
        self.pie_angle: float = self._family_number(
            "numstyle pie_angle", 90, -36000, 36000)
        self.pie_clockwise: bool = self._yesno("yesno pie_clockwise", True)
        self.pie_explode_rs: float = self._gsize_units(
            "gsize pie_explode", "medium")
        self.pie_label_gap_rs: float = self._gsize_units(
            "gsize pielabel_gap", "zero")
        self.pie_label_style: str = self._family_name(
            "pielabelstyle default", "none")
        self.pie_fill_intensity: float = self._intensity(
            "intensity pie", 0.9, clamp=False)
        self.pie_fill: list = self._family_fill(self.pie_fill_intensity)
        self.pie_margin_sides: list = self.margin_sides(
            self._family_name("margin piegraph", "small")) \
            or self.margin_sides("small")
        self.pie_region_margin_sides: list = self.margin_sides(
            self._family_name("margin piegraph_region", "medsmall")) \
            or self.margin_sides("medsmall")

    def _init_matrix_family(self) -> None:
        """graph matrix's keys (WP-53 SC-1): the marker (symbol, size
        name and colour), the diagonal cells' fill and whether they are
        boxed, the cells' fill and margin, the marker labels' gap, and
        the three numbers of the rule that shrinks text and markers with
        k variables in a row (``half`` draws k - 1): the factor is
        1 - slope1 * (1 - 1/k) up to knot1 variables and falls as
        (knot1/k) ** slope2 beyond (measured for 2 to 12 variables,
        matrix_layout_truth.json: .85, .8, .775, then 3.1/k).  graph
        matrix's drawing applies it (section 53-07)."""
        self.matrix_symbol: str = self._family_name("symbol matrix", "circle")
        self.matrix_symbolsize: str = self._family_name(
            "symbolsize matrix", "medium")
        self.matrix_color: str = self._color("color matrix", "#1a476f")
        self.matrix_label_box_color: str = self._color(
            "color mat_label_box", "#d9e6eb")
        self.matrix_label_boxed: bool = self._yesno(
            "yesno mat_label_box", True)
        self.matrix_plotregion_color: str = self._color(
            "color matrix_plotregion", "#ffffff")
        self.matrix_plotreg_margin_sides: list = self.margin_sides(
            self._family_name("margin matrix_plotreg", "small")) \
            or self.margin_sides("small")
        _w = self._plot_lwidth_of("linewidth matrix_plotregion")
        self.matrix_plotregion_line_width: float = (
            _w if _w is not None else self._lwidth("linewidth thin", 0.8))
        self.matrix_plotregion_line_color: str = self._color(
            "color matrix_plotregion_line", "#000000")
        self.matrix_markline_width: str = self._family_name(
            "linewidth matrixmark", "medium")
        self.matrix_marklbl_size: str = self._family_name(
            "gsize matrix_marklbl", "small")
        self.matrix_marklbl_color: str = self._color(
            "color matrix_marklbl", "#000000")
        self.matrix_label_size: str = self._gsize(
            "gsize matrix_label", self._GSIZE_PT.get("medlarge", "12pt"))
        self.matrix_mlabel_gap_rs: float = self._gsize_units(
            "gsize matrix_mlblgap", "half_tiny")
        self.matrix_slope1: float = self._family_number(
            "special matrix_slope1", 0.3, 0, 1)
        self.matrix_knot1: float = self._family_number(
            "special matrix_knot1", 4, 1, 1000)
        self.matrix_slope2: float = self._family_number(
            "special matrix_slope2", 1, 0, 10)

    def _band_color(self, key: str, default: str
                    ) -> "tuple[str | None, float | None]":
        """``(hex, opacity)`` of a band colour key; ``(None, None)`` where
        the scheme says ``none`` (Stata draws nothing there)."""
        if self._props.get(key, "").strip().lower() == "none":
            return None, None
        return self._color_alpha(key, default)

    def _band_lwidth(self, keys: "tuple[str, ...]") -> float:
        """The first width *keys* declares that dash can draw, in pixels,
        or ``linewidth p``'s where none does."""
        for key in keys:
            val = self._plot_lwidth_of(key)
            if val is not None:
                return val
        return self.default_line_width

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    #: The plot types whose colour is a MARKER colour: `color p#markfill'.
    #: The mapper asks for one of these for the MARKER glyph only: dot asks
    #: for "scatter", dropline's dot for "dropline", rcapsym's symbols for
    #: "rscatter".  A Segment -- spike, rspike, rcap, pcspike, pcarrow,
    #: pcbarrow, the drop of a dropline, the spine and caps of an rcapsym
    #: -- asks with its own type name and falls through to `color p#':
    #: Stata's pstyle keeps p#mark apart from the p# its "other" plots
    #: draw with, and every one of those mappers used to ask for "scatter".
    _MARKER_PLOT_TYPES: frozenset = frozenset({
            # BEGIN table types.marker_plot (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
            "scatter", "scatteri", "dot", "dropline", "rscatter", "pcscatter",
            # END table types.marker_plot
            })

    def axis_flags(self, which: str, number: int = 1) -> "tuple[bool, bool]":
        """(draws its line, draws its ticks) for axis *number* of *which*
        (``"x"`` or ``"y"``), from its axisstyle (WP-30 P1.2a)."""
        name = self.axis_styles.get((which, 2 if number == 2 else 1))
        return self._AXISSTYLE_FLAGS.get(name, (True, True))

    def axis_side(self, which: str, number: int = 1, used=None) -> str:
        """The panel axis *number* of *which* sits in among the axis
        numbers *used* of that letter (default ``(1, 2)``): y1 on the left
        (the right under `yesno alt_yaxes yes', economist), y2 opposite it;
        x1 below (above under alt_xaxes), x2 opposite (WP-30 P1.2a).  With
        three or more axes every one is on the first side, and with two the
        higher-numbered is opposite (WP-31 C10c, measured;
        :func:`_dash_axis_side_default`)."""
        alt = self.alt_yaxes if which == "y" else self.alt_xaxes
        return _dash_axis_side_default(which, number, used, bool(alt))

    def _cycle_for(self, plot_type: str) -> str:
        """Which p# colour cycle *plot_type* reads: ``"lineplot"``,
        ``"line"``, ``"bar"``, ``"mark"`` or the plain ``"p"``.

        One dispatch for ``default_color`` and ``default_alpha``, so the
        opacity is always read from the cycle the colour came from.
        """
        # `color p#line' is the CONNECTING line of twoway connected.  A plain
        # line plot reads `color p#lineplot', falling back to `color p#'.
        if plot_type in {
                # BEGIN table types.key_colour_lineplot (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
                "line", "tsline", "tsrline", "mspline", "mband", "rline",
                # END table types.key_colour_lineplot
                }:
            return "lineplot"
        if plot_type in {"connected", "rconnected"}:
            return "line"
        if plot_type in {"bar", "rbar", "area", "rarea", "histogram"}:  # types: key_colour_bar
            return "bar"
        if plot_type in {"gbar", "ghbar"}:      # graph bar (WP-52 GB-4)
            return "bar"
        # A MARKER fills from `color p#markfill' (style/markerstyle-p#
        # .style's fillcolor), which falls back to `color p#' at parse
        # time; its outline is `default_markline'.  `color p#mark' is not
        # read: twoway does not read it either (WP-30 P1.4a).
        if plot_type in self._MARKER_PLOT_TYPES:
            return "mark"
        return "p"

    def default_color(self, index: int, plot_type: str = "scatter") -> str:
        """Return the default CSS hex color for the plot at *index*.

        Args:
            index:     Zero-based plot index within the figure.
            plot_type: The plot type, or the glyph's own class of it: a
                       marker type (``_MARKER_PLOT_TYPES``) reads ``color
                       p#mark``; ``"line"`` and its kin ``color
                       p#lineplot``; ``"connected"`` ``color p#line``;
                       ``"bar"``/``"area"`` ``color p#bar``; anything else
                       (``"spike"``, ``"rcap"``, ``"pcarrow"``, ...) the
                       plain ``color p#``.
        """
        idx = index % 15
        role = self._p_directive_role(plot_type)
        ov = self._p_directive(role, idx) if role else None
        if ov is not None:
            c = ov.get("fill" if role == "area" else "line")
            if c is not None:
                return c
        cycle = self._cycle_for(plot_type)
        if cycle == "lineplot":
            return self.p_lineplot_colors[idx]
        if cycle == "line":
            return self.p_line_colors[idx]
        if cycle == "bar":
            return self.p_bar_colors[idx]
        if cycle == "mark":
            return self.p_mark_colors[idx]
        return self.p_colors[idx]

    def default_alpha(self, index: int,
                      plot_type: str = "scatter") -> "float | None":
        """The opacity the scheme declares on the colour ``default_color``
        returns for *index* and *plot_type*, or None when it declares none.

        sttrans declares every p# colour at %20, and Stata draws it as
        fill-opacity and stroke-opacity 0.20: a real opacity.  An intensity
        is a colour (``GlyphMapper._blend_intensity``), never an opacity,
        so a declared opacity is the only scheme opacity: it is what
        ``GlyphMapper._scheme_alpha`` draws, and it sets a line's alpha;
        a user colour with its own %NN still wins over it.
        """
        idx = index % 15
        role = self._p_directive_role(plot_type)
        ov = self._p_directive(role, idx) if role else None
        if ov is not None:
            return ov.get("fill_alpha" if role == "area" else "line_alpha")
        cycle = self._cycle_for(plot_type)
        if cycle == "lineplot":
            return self.p_lineplot_alphas[idx]
        if cycle == "line":
            return self.p_line_alphas[idx]
        if cycle == "bar":
            return self.p_bar_alphas[idx]
        if cycle == "mark":
            return self.p_mark_alphas[idx]
        return self.p_alphas[idx]

    def _markersize_px(self, keyword: str) -> float:
        """Convert a Stata markersize keyword to Bokeh screen pixels.

        Args:
            keyword: The scheme's ``symbolsize p`` value, e.g. ``"medium"``.
                     A bare number is a Stata relative size (2.88pt per
                     unit at the 4-inch reference, like ``gsize``).

        Returns:
            A diameter in pixels on dash's one unit (WP-30 P1.12a): 1 rs is
            3.84px, so s2color's ``medium`` is 5.87px, stcolor's ``small``
            4.0px and economist's ``large`` 9.33px.  An empty or unknown
            value gives the medium anchor, silently.
        """
        kw = (keyword or "").strip().lower()
        if not kw:
            return self._MARKER_PX_ANCHOR
        T = OptionTranslator
        try:
            pt = T.resolve_size(kw, "marker", T.size_medium_pt("marker"),
                                getattr(self, "size_ref_in", 4.0))
        except ValueError:
            return self._MARKER_PX_ANCHOR
        # A zero-size marker is invisible, which is a legitimate request; a
        # negative one draws nothing.
        return max(0.0, pt * T.PX_PER_PT)

    def default_symbol(self, index: int) -> str:
        """Return the Bokeh marker string for the plot at *index*."""
        return self.p_symbols[index % 15]

    def default_symbol_traits(self, index: int) -> "tuple[str, bool, float]":
        """``(marker, hollow, small-symbol factor)`` of p# symbol *index*."""
        i = index % 15
        return (self.default_symbol(i), self.p_symbol_hollow[i],
                self.p_symbol_factor[i])

    def default_symbol_name(self, index: int) -> str:
        """The Stata name of p# symbol *index* as the scheme spells it,
        "" when it declares none dash knows."""
        names = getattr(self, "p_symbol_names", None) or [""] * 15
        return names[index % 15]

    def default_markline(self, index: int) -> "tuple[str, float | None]":
        """``(hex, declared opacity or None)`` of p# *index*'s marker
        outline: `color p#markline' -> pmarkline -> p# -> p."""
        i = index % 15
        return self.p_markline_colors[i], self.p_markline_alphas[i]

    def default_line_pattern(self, index: int) -> list:
        """Return the Bokeh dash list for the line plot at *index*."""
        ov = self._p_directive("lineplot", index)
        if ov is not None:
            return list(ov.get("line_dash") or [])
        return self.p_lineplot_patterns[index % 15]

    def default_connect_pattern(self, index: int) -> list:
        """Return the dash list for a connected plot's connecting line."""
        ov = self._p_directive("connect", index)
        if ov is not None:
            return list(ov.get("line_dash") or [])
        return self.p_line_patterns[index % 15]

    def linewidth_pt(self, role: str) -> float:
        """``linewidth <role>`` in points, unfloored (WP-31 E6): the
        default ``*#`` multiplies, so the 0.3 pt floor applies once, after
        it.  A number is Stata units (2.88 pt each), a name is read on
        Stata's ladder; absent or unreadable is medium.  *role* is a key
        into the parsed scheme, never a path."""
        T = OptionTranslator
        medium = T._LWIDTH_RS["medium"] * T.PT_PER_RS
        raw = self._props.get("linewidth " + str(role), "").strip()
        if not raw:
            return medium
        try:
            pt = T.resolve_size(raw, "line", medium,
                                getattr(self, "size_ref_in", 4.0))
        except (ValueError, TypeError):
            return medium
        return pt if math.isfinite(pt) and pt >= 0 else medium

    def default_marker_size(self, index: int = 0) -> float:
        """Return the marker diameter in pixels for the plot at *index*:
        ``symbolsize p#`` -> ``symbolsize p``, cycling through fifteen as
        the symbol cycle does."""
        sizes = getattr(self, "p_marker_sizes", None)
        if not sizes:
            return self.marker_size
        return sizes[int(index) % 15]

    def default_arrow_size(self, index: int = 0) -> float:
        """The pixel size of an arrowhead (WP-31 C1): ``symbolsize parrow``
        (``markerstyle p#arrow`` says ``set size scheme parrow``; s2color's
        ``medium``, 1.52778 relative, measured as twoway's
        ``.style.marker.size.val``, test/fixtures/arrowhead_truth.json) on
        the marker ladder; the plot's marker size when the scheme has none."""
        kw = str(getattr(self, "_props", {}).get("symbolsize parrow", "")
                 or "").strip()
        if not kw:
            return self.default_marker_size(index)
        return self._markersize_px(kw)

    def default_back_size(self, index: int = 0) -> float:
        """The pixel back size of markerstyle p# for the plot at *index*
        (D80 batch 15): the barb depth of an arrowhead drawn in the plain
        p# style.  ``symbolsize p#back``, else ``symbolsize pback`` --
        the scheme's own keys, then Stata's (``@stata``) --, else the
        shipped scheme's measured ``pback`` (``_DASH_P_BACKSIZE``), else
        zero.  twoway reads p#back, then pback (arrowhead_scheme_truth.json
        chain-p2: ``symbolsize p2back large`` barbs p2 alone); every
        shipped scheme's pback is zero but economist's huge (schemes)."""
        props = getattr(self, "_props", None) or {}
        try:
            n = int(index) % 15 + 1
        except (TypeError, ValueError, OverflowError):
            n = 1
        kw = ""
        for k in (f"symbolsize p{n}back", "symbolsize pback"):
            kw = str(props.get(k, "") or props.get("@stata " + k, "")
                     or "").strip()
            if kw:
                break
        if not kw:
            kw = _DASH_P_BACKSIZE.get(str(getattr(self, "name", "") or ""),
                                      "zero")
        return self._markersize_px(kw)

    def dots_style(self) -> "dict[str, Any]":
        """The look of twoway dot's rows of dots (WP-31 B5b):
        markerstyle dots (style/markerstyle-dots.style) -- ``symbol
        dots``, ``symbolsize dots`` and fill ``color dots`` -- with the
        outline linestyle dotmark (linestyle-dotmark.style: ``linewidth
        dotmark``, ``color dotmarkline``).  s2color's circle, vtiny, black,
        black and thin where a scheme sets none.  Returns ``{"marker",
        "hollow", "factor", "size", "fill", "fill_alpha", "line",
        "line_alpha", "line_width"}``, sizes in pixels; a new dict each
        call (measured: test/fixtures/dot_truth.json D01, D18)."""
        marker, hollow, factor = self._symbol_traits("symbol dots", "circle")
        kw = str(getattr(self, "_props", {}).get("symbolsize dots", "")
                 or "").strip() or "vtiny"
        fill, fa = self._color_alpha("color dots", "#000000")
        line, la = self._color_alpha("color dotmarkline", "#000000")
        return {"marker": marker, "hollow": hollow, "factor": factor,
                "size": self._markersize_px(kw),
                "fill": fill, "fill_alpha": fa, "line": line,
                "line_alpha": la,
                "line_width": self._lwidth(
                    "linewidth dotmark",
                    OptionTranslator.translate_lwidth("thin"))}

    def back_marker_style(self) -> "dict[str, Any]":
        """The look of a back marker (WP-47 basic:PT-11): markerstyle p#
        sets ``backcolor scheme p#markbkfill`` and ``backline scheme
        p#markback`` (style/markerstyle-p#.style), s2color's ``color
        pmarkbkfill white`` and ``linestyle pmarkback background`` --
        ``color background`` and ``linewidth background`` (thin).  Measured
        (test/fixtures/noted_drawn_truth.json BM01, BM16): a white fill and
        an outline in the background's colour, stcolor's white and
        s2color's #eaf2f3, the width two thirds of the marker's own.
        Returns ``{"fill", "line", "line_width"}``, the width in pixels; a
        new dict each call."""
        return {"fill": self._color("color pmarkbkfill", "#ffffff"),
                "line": self._color("color background", "#ffffff"),
                "line_width": self._lwidth(
                    "linewidth background",
                    OptionTranslator.translate_lwidth("thin"))}

    #: The chains a plot's line width follows, by the style file that sets
    #: it (StataNow 19.5, ado/base/style): "lineplot" is linestyle-p#line
    #: (`set width scheme p#lineplot') -- line, lfit, qfit, lowess, lpoly,
    #: fpfit, kdensity, function, rline and a ci fit's line; "area" is
    #: linestyle-p#area (area and rarea outlines); "arrowline" is
    #: linestyle-p#arrowline (pcarrow, pcbarrow); "bar" is linestyle-p#bar;
    #: "" is linestyle-p# (`set width scheme p#'), the line of every other
    #: plot -- connected, spike, dropline, rspike, rcap, rcapsym,
    #: rconnected, pcspike, pccapsym, mspline, mband; "mark" is
    #: linestyle-p#mark (markerstyle-p#.style: `set linestyle scheme
    #: p#mark'), the outline of every marker -- scatter, connected,
    #: scatteri, dot, dropline, rcapsym, rscatter, rconnected, pcscatter,
    #: pccapsym (measured 24sep2026; test/fixtures/
    #: marker_linewidth_truth.json).
    #: "other" is linestyle-p#other.style (`set width scheme p#other'),
    #: the line areastyle p# strokes: the range, spike, drop-line and
    #: paired-coordinate shafts twoway draws (WP-45 PIC-7; measured,
    #: test/fixtures/economist_truth.json widths).
    _PLOT_LWIDTH_KINDS: "frozenset[str]" = frozenset(
        ("", "lineplot", "area", "arrowline", "bar", "mark", "other"))

    def _plot_lwidth_of(self, key: str) -> "float | None":
        """The width *key* declares in pixels, or None when it is absent or
        no width dash can draw (the chain then goes on), memoised so a bad
        value warns once however many plots ask."""
        if key in self._plot_lwidth_memo:
            return self._plot_lwidth_memo[key]
        val: "float | None" = None
        if self._props.get(key, "").strip():
            got = self._lwidth(key, float("nan"))
            if math.isfinite(got) and 0 <= got <= self._LWIDTH_MAX_PX:
                val = got
            elif math.isfinite(got):
                warnings.warn(
                    f"dash scheme: line width "
                    f"'{_dash_display(self._props.get(key, ''))}' (from "
                    f"'{key}') is outside the (0, {self._LWIDTH_MAX_PX:g}]px"
                    f" a figure can draw; it is not used.",
                    UserWarning, stacklevel=3)
        self._plot_lwidth_memo[key] = val
        return val

    def area_line_style(self, index: int = 0) -> dict:
        """The outline twoway strokes round the area plot at *index*
        (zero-based, cycling through fifteen) -- its ``p#area`` line style
        (WP-34 PIC-1): ``{"line": hex, "line_alpha": float|None,
        "line_width": px|None, "line_dash": list}``, the colour through
        ``color p#arealine -> parealine -> p# -> p``, the width
        ``linewidth p#area`` (:meth:`plot_line_width`) and the pattern
        ``linepattern p#area -> parea -> p# -> p``.  A method, so it reads
        directives parsed after construction."""
        i = index % 15 + 1
        line, alpha = self._stub_color_alpha(i, "arealine")
        return {"line": line, "line_alpha": alpha,
                "line_width": self.plot_line_width(index, "area"),
                "line_dash": list(self._lpattern_chain((
                    f"linepattern p{i}area", "linepattern parea",
                    f"linepattern p{i}", "linepattern p")))}

    def plot_line_width(self, index: int = 0,
                        kind: str = "") -> "float | None":
        """The line width in pixels for the plot at *index* (zero-based,
        cycling through fifteen as the symbol cycle does).

        Stata's scheme lookup (measured 24sep2026, S3 batch; test/fixtures/
        linewidth_chain_truth.json) is ``linewidth p#<kind>`` ->
        ``linewidth p<kind>`` -> ``linewidth p#`` -> ``linewidth p``: under
        ``#include s2color`` + ``linewidth p1 vthick``, plot 1's line is 1.4
        and plot 2's .3; ``linewidth plineplot`` beats ``p1`` on a line plot
        and not on a connected one; ``linewidth p1line`` reaches nothing.

        A bar stops at ``linewidth pbar``: every shipped Stata scheme sets
        it (s2color and economist, and those that include them), so ``p#``
        and ``p`` never reach a bar's outline; dash's transcriptions carry
        it (scripts/extract_scheme_truth.py).  A user scheme with no
        ``#include`` and no ``pbar`` reaches nothing, and for a bar None
        means "leave the outline as Bokeh draws it".  A marker's outline
        is kind ``"mark"``: ``linewidth p#mark`` -> ``pmark`` -> ``p#`` ->
        ``p``.
        """
        k = kind if kind in self._PLOT_LWIDTH_KINDS else ""
        try:
            i = int(index) % 15 + 1
        except (TypeError, ValueError, OverflowError):
            i = 1
        # WP-31 E10: a class directive on the plot's own line.
        if k in ("", "lineplot"):
            ov = self._p_directive("lineplot" if k else "connect", i - 1)
            if ov is not None and ov.get("line_width") is not None:
                return ov["line_width"]
        if k:
            keys = [f"linewidth p{i}{k}", f"linewidth p{k}"]
            if k != "bar":
                keys.append(f"linewidth p{i}")
        else:
            keys = [f"linewidth p{i}"]
        for key in keys:
            val = self._plot_lwidth_of(key)
            if val is not None:
                return val
        return None if k == "bar" else self.default_line_width

    def style_bundle(self, cls: str, name: Any,
                     each_y: bool = False) -> "dict | None":
        """The look the named style *name* gives a glyph of class *cls*
        (``"marker"``, ``"line"`` or ``"area"``), or None when dash does not
        draw that name (WP-30 P1.14a; register P1.14.1).

        Only ``p1``-``p15`` are drawn: *name*, blanks stripped, must be
        exactly ``p`` and 1-15 with no leading zero (``P3``, ``p03`` and
        ``p16`` are not, as twoway reads them).  The integer is the only
        thing taken from the name, so no scheme key, path or format is ever
        built from user text (TR-32.18).  The bundles are twoway's
        seriesstyle p# (research p1-14 §3; test/fixtures/
        named_style_truth.json, grid B):

        - ``"line"`` is linestyle p#, the connecting line's chain: ``color
          p#line``, ``linewidth p#``, ``linepattern p#line``;
        - ``"area"`` is areastyle p#: shadestyle and linestyle p#other
          (``p_other_band_styles``);
        - ``"marker"`` is markerstyle p#, read through exactly the calls
          ``GlyphMapper.map_scatter`` makes for its defaults, with the
          symbol's hollow flag and small-symbol factor
          (``default_symbol_traits``); a hollow symbol's fill opacity is 0.

        Each call returns a new dict; nothing is shared with the parser.

        WP-30 P1.14b (register P1.14.1, P1.14.3; plan E7-E9): *cls* may
        also be ``"series.marker"``, ``"series.line"`` or ``"series.area"``,
        a named seriesstyle's role (D-36b), and every other name resolves:
        a name of ``_STYLE_TABLE`` through Stata's own chain
        (``_style_resolve``), any other non-blank name to twoway's default
        attributes for its class with twoway's note (``_style_note``).
        One enclosing pair of double quotes is unwrapped first (D-36j).
        None is returned only for an unknown *cls* or a blank name.
        D80 batch 14: *each_y* for a plot's stylelist option's name, whose
        note is its y's own (:meth:`_style_note`).
        """
        stata_class = self._STYLE_CLASS.get(cls)
        if stata_class is None:
            return None
        s = str(name).strip(" \t")
        if len(s) >= 4 and s.startswith('`"') and s.endswith('"\''):
            s = s[2:-2]
        elif len(s) >= 2 and s[0] == '"' and s[-1] == '"':
            s = s[1:-1]
        role = cls.rsplit(".", 1)[-1]
        kind = self._style_kind(stata_class, s)
        if kind == "blank":
            return None
        if kind != "p":
            return self._style_named(cls, stata_class, s, kind,
                                     each_y=each_y)
        m = re.fullmatch(r"p([1-9]|1[0-5])", s)
        if m is None:
            return None
        cls = role
        i = int(m.group(1)) - 1
        if cls == "line":
            return {"line": self.default_color(i, "connected"),
                    "line_alpha": self.default_alpha(i, "connected"),
                    "line_width": self.plot_line_width(i, ""),
                    "line_dash": list(self.default_connect_pattern(i))}
        if cls == "area":
            b = dict(self.p_other_band_styles[i])
            b["line_dash"] = list(b.get("line_dash") or [])
            return b
        if cls == "marker":
            sym, hollow, factor = self.default_symbol_traits(i)
            fa = self.default_alpha(i, "scatter")
            fa = 1.0 if fa is None else fa
            ml, mla = self.default_markline(i)
            return {"fill": self.default_color(i, "scatter"),
                    "fill_alpha": 0.0 if hollow else fa,
                    "line": ml,
                    "line_alpha": fa if mla is None else mla,
                    "line_width": self.plot_line_width(i, "mark"),
                    "symbol": sym,
                    "size": self.default_marker_size(i),
                    # D80 batch 15: markerstyle p#'s back size, the barb
                    # of an arrowhead drawn in this style; its angle is
                    # the arrowhead's default (D80 batch 18: None).
                    "back_size": self.default_back_size(i),
                    "angle": None,
                    "hollow": bool(hollow), "factor": factor}
        return None

    # ------------------------------------------------------------------
    # Named styles other than p1-p15 (WP-30 P1.14b; register P1.14.1,
    # P1.14.3; plan E7-E10)
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Stata's style files (WP-31 E10, section 44; DECISIONS A24)
    # ------------------------------------------------------------------

    _STYLE_FILE_P_RE = re.compile(r"p#[a-z_]{0,40}")

    #: Stata's 29 shadestyle files (WP-31 E10; style_files_truth.json
    #: ``all.files``): the fill side's names, matched as _STYLE_KNOWN is.
    _STYLE_SHADE_KNOWN: frozenset = frozenset((
        "background", "ci", "ci2", "clegend_inner", "clegend_outer",
        "contour_begin", "contour_end", "dendrogram", "dotchart",
        "foreground", "fpall", "fpgraph", "fpgrp", "fpspacer",
        "histogram", "legend", "matrix_plotregion", "none", "p#",
        "p#area", "p#bar", "p#box", "p#other", "p#pie", "plotregion",
        "sunflower", "sunflowerdb", "sunflowerlb", "symbol"
    ))

    def _style_known(self, stata_class: str) -> frozenset:
        """Stata's style names of *stata_class* (``_STYLE_KNOWN``, and
        ``_STYLE_SHADE_KNOWN`` for shadestyle)."""
        if stata_class == "shadestyle":
            return self._STYLE_SHADE_KNOWN
        return self._STYLE_KNOWN.get(stata_class, frozenset())


    #: A plot's own default style roles a scheme's class directive can
    #: redefine (WP-31 E10, measured in style_files_truth.json `scheme'):
    #: a line plot's line (seriesstyle p#line: linestyle p#line), the
    #: connecting line of the other series (linestyle p#connect) and an
    #: area's fill (areastyle p#area: shadestyle p#area).
    _P_DIRECTIVE_ROLES: "dict[str, tuple[str, str]]" = {
        "lineplot": ("linestyle", "line"), "connect": ("linestyle", "connect"),
        "area": ("shadestyle", "area")}
    _P_FORM_RE = re.compile(r"p[0-9]{0,2}[a-z_]{0,40}")

    def _p_directive(self, role: str, index: Any) -> "dict | None":
        """The bundle a scheme's class directive gives plot *index*'s
        *role* (``_P_DIRECTIVE_ROLES``), or None for the scheme's default.

        The key walks Stata's chain (``<class> p#<stub>``, ``p<stub>``,
        ``p#``, ``p``; dash's keys, then Stata's own ``@stata`` ones); the
        first declared value decides.  A p-form value (``p1line``, ``p1``)
        is the default style the scheme's leaf keys already draw; any other
        name is resolved as a named style (a file, the table, or the class
        default with twoway's note, re-emitted on every use)."""
        try:
            i = int(index) % 15 + 1
        except (TypeError, ValueError, OverflowError):
            return None
        memo = self.__dict__.setdefault("_p_directive_memo", {})
        k = (role, i)
        if k not in memo:
            memo[k] = None      # a resolution that asks again is the default
            hit = None
            cls, stub = self._P_DIRECTIVE_ROLES[role]
            props = getattr(self, "_props", None) or {}
            for st in (f"p{i}{stub}", f"p{stub}", f"p{i}", "p"):
                key = f"{cls} {st}"
                v = str(props.get(key, "") or props.get("@stata " + key, "")
                        or "").strip().strip('"').strip()
                if not v:
                    continue
                if self._P_FORM_RE.fullmatch(v):
                    break
                prev = self.__dict__.get("_style_pending")
                self.__dict__["_style_pending"] = []
                try:
                    b = self._style_sub(cls, v, 0)
                    if b is None:
                        b = self._style_none("line" if cls == "linestyle"
                                             else "area")
                    notes = tuple(self.__dict__["_style_pending"])
                finally:
                    cur = self.__dict__.pop("_style_pending", None) or []
                    if prev is not None:
                        prev.extend(cur)
                        self.__dict__["_style_pending"] = prev
                hit = (dict(b), notes)
                break
            memo[k] = hit
        hit = memo[k]
        if hit is None:
            return None
        for nk, text in hit[1]:
            _dash_warn_once(nk, text)
        return dict(hit[0])

    def _p_directive_role(self, plot_type: str) -> "str | None":
        """The ``_p_directive`` role of *plot_type*'s default colour."""
        cycle = self._cycle_for(plot_type)
        if cycle == "lineplot":
            return "lineplot"
        if cycle in ("line", "p"):
            return "connect"
        if plot_type in ("area", "rarea"):
            return "area"
        return None

    def area_intensity(self, index: int, plot_type: str = "area") -> float:
        """An area's fill intensity: a ``shadestyle p#area`` directive's
        (WP-31 E10), else ``p_area_intensity``."""
        ov = self._p_directive("area", index) if plot_type in (
            "area", "rarea") else None
        if ov is not None and ov.get("intensity") is not None:
            return float(ov["intensity"])
        return self.p_area_intensity[int(index) % 15]

    #: The scheme keys the style resolver reads from Stata's own scheme
    #: file (WP-31 E10): its leaf classes and the five class directives.
    _STYLE_STATA_KEYS: frozenset = frozenset((
        "color", "symbol", "symbolsize", "linewidth", "linepattern",
        "intensity", "linestyle", "markerstyle", "areastyle",
        "seriesstyle", "shadestyle", "zyx2rule",
        # WP-44 AX-14/AX-8: what the axis style reader compares.
        "gsize", "yesno", "anglestyle", "horizontal", "tickstyle",
        "ticksetstyle", "gridstyle"))

    def _stata_scheme_props(self, name: str, depth: int = 0,
                            seen: "set | None" = None) -> dict:
        """``{key: value}`` of the ``_STYLE_STATA_KEYS`` lines of Stata's
        own ``scheme-<name>.scheme``, found on the ado-path as findfile
        finds it (each directory, then its ``s/`` letter subdirectory),
        its ``#include`` lines spliced in where they stand (at most four
        deep), admitted and read with the scheme guards.  ``{}`` with no
        ado-path or no such file; never raises."""
        dirs = tuple(self.__dict__.get("_ado_dirs") or ())
        seen = set() if seen is None else seen
        if not dirs or depth > 4 or name in seen or \
                not self._scheme_name_ok(name):
            return {}
        seen.add(name)
        f = f"scheme-{name}.scheme"
        out: dict = {}
        for d in dirs:
            for sub in (d, os.path.join(d, f[0])):
                if f not in self._style_listing(sub):
                    continue
                try:
                    path = self._admit(d, os.path.join(sub, f),
                                       self._safe_name(name))
                    lines = self._read_scheme_lines(
                        path, expect=getattr(self, "_admitted", {}).get(path))
                except (ValueError, OSError):
                    return {}
                for raw in lines:
                    line = raw.replace("\t", " ").strip()
                    if not line or line.startswith(("*", "//")):
                        continue
                    t = self._scheme_tokens(line)
                    if not t:
                        continue
                    if t[0] == "#include" and len(t) >= 2:
                        out.update(self._stata_scheme_props(
                            t[1], depth + 1, seen))
                    elif t[0] in self._STYLE_STATA_KEYS and len(t) >= 3:
                        out[f"{t[0]} {t[1]}"] = t[2]
                    elif t[0] in self._STYLE_STATA_KEYS and len(t) == 2:
                        out[t[0]] = t[1]
                return out
        return out

    def _style_walk(self) -> "list[tuple[str, str]]":
        """``(root, directory)`` pairs a style file is looked for in, in
        findfile's order (measured, U44-02): each ado-path directory, then
        its ``style/`` subdirectory; never its letter subdirectory.  The
        ado-path is ``_ado_dirs`` (dash.ado's ``scheme_dirs``); a parser
        built with ``__init__`` and none walks the working directory and
        the package directories, as the scheme reader does; one rebuilt
        without ``__init__`` (the served app's) walks nothing and reads
        the rows embedded at registration."""
        dirs = self.__dict__.get("_ado_dirs")
        if dirs is None:
            return []
        dirs = tuple(dirs) or ((os.getcwd(),)
                               + tuple(self._SCHEME_SEARCH_DIRS))
        out: list = []
        for d in dirs:
            for sub in (d, os.path.join(d, "style")):
                if (d, sub) not in out:
                    out.append((d, sub))
        return out

    def _style_listing(self, d: str) -> frozenset:
        """The names in directory *d*, listed once per parser."""
        cache = self.__dict__.setdefault("_style_listing_memo", {})
        got = cache.get(d)
        if got is None:
            try:
                got = (frozenset(os.listdir(d)) if os.path.isdir(d)
                       else frozenset())
            except OSError:
                got = frozenset()
            cache[d] = got
        return got

    def _style_name_ok(self, stata_class: str, name: Any) -> bool:
        """Whether *name* may name a ``<stata_class>-<name>.style`` file
        (rule 1): a class of ``_STYLE_FILE_CLASSES`` and a name of
        ``_STYLE_KNOWN`` or of the form ``p#<stub>``, or one passing the
        scheme name rule with at most 64 characters and no ``#``."""
        if stata_class not in self._STYLE_FILE_CLASSES:
            return False
        s = str(name)
        if s in self._style_known(stata_class):
            return True
        if self._STYLE_FILE_P_RE.fullmatch(s):
            return True
        return (len(s) <= 64 and "#" not in s and "." not in s
                and self._scheme_name_ok(s))

    def _style_file_path(self, stata_class: str, file: Any) -> "str | None":
        """The first ``<stata_class>-<file>.style`` on the walk, admitted
        by ``_admit`` (contained, a regular file, under the size cap;
        its ValueError is the caller's), or None.  No path is built from
        a name that fails :meth:`_style_name_ok`."""
        if not self._style_name_ok(stata_class, file):
            return None
        fname = f"{stata_class}-{file}.style"
        for root, d in self._style_walk():
            if fname in self._style_listing(d):
                return self._admit(root, os.path.join(d, fname),
                                   self._safe_name(str(file)))
        return None

    def _style_file_rows(self, stata_class: str, file: Any
                         ) -> "tuple | None":
        """Rows ``(attr, kind, value)`` of ``<stata_class>-<file>.style``:
        the rows embedded at registration first (A24), else the file on
        the walk, read through ``_read_scheme_lines`` with the admitted
        identity and the style caps and memoised per process
        (``_DASH_STYLE_FILE_MEMO``); None when there is no file.  A file
        refused by a guard is noted once and remembered as None."""
        key = f"{stata_class} {file}"
        emb = self.__dict__.get("_embedded_style_rows") or {}
        if key in emb:
            return emb[key]
        memo = self.__dict__.setdefault("_style_rows_memo", {})
        if key in memo:
            return memo[key]
        rows = None
        try:
            path = self._style_file_path(stata_class, file)
            if path is not None:
                st = os.stat(path)
                mkey = (os.path.realpath(path), st.st_dev, st.st_ino,
                        st.st_size, st.st_mtime)
                pm = _DASH_STYLE_FILE_MEMO
                if mkey in pm:
                    rows = pm[mkey]
                else:
                    rows = self._style_parse_rows(self._read_scheme_lines(
                        path,
                        expect=getattr(self, "_admitted", {}).get(path),
                        max_lines=self._STYLE_FILE_MAX_LINES,
                        max_line_bytes=self._STYLE_FILE_MAX_LINE_BYTES))
                    while len(pm) >= self._STYLE_FILE_MEMO_MAX:
                        pm.pop(next(iter(pm)))
                    pm[mkey] = rows
        except (ValueError, OSError) as exc:
            shown = _dash_display(f"{stata_class}-{file}.style")
            why = _dash_display(str(exc).replace("dash scheme: ", "", 1),
                                limit=160)
            _dash_warn_once(("style-file", shown),
                            f"dash: style file {shown} was not read ({why}); "
                            "default attributes used")
            self.__dict__.setdefault("_style_refused", set()).add(key)
            rows = None
        memo[key] = rows
        rec = self.__dict__.get("_style_record")
        if rows is not None and rec is not None and \
                rows != self._STYLE_TABLE.get(stata_class, {}).get(file):
            rec[key] = rows
        return rows

    @classmethod
    def _style_parse_rows(cls, lines: "list[str]") -> tuple:
        """The ``set`` rows of a style file's *lines* (D-44a): ``scheme``
        rows and literal rows; ``sequence``, ``label``, comments, quoted
        values and anything else skipped."""
        rows = []
        for line in lines:
            m = cls._STYLE_SET_RE.match(line)
            if m is None:
                continue
            attr, is_scheme, val = m.group(1), m.group(2), m.group(3)
            if val is not None and val.startswith('"'):
                val = val[1:-1]
            if is_scheme:
                rows.append((attr, "scheme", val if val is not None else ""))
            elif val is not None:
                rows.append((attr, "literal", val))
        return tuple(rows)

    #: A leaf file's number: Stata's plain decimal spelling.
    _LEAF_NUM_RE = re.compile(r"[-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)")

    def leaf_value(self, stata_class: str, name: Any) -> "str | None":
        """The value ``<stata_class>-<name>.style`` sets, written as its
        class's reader reads a typed value, or None (WP-45 ST-7): no file
        (embedded rows first, then the walk, as ``_style_file_rows``), a
        class outside ``_LEAF_CLASSES``, or a value that is not plain
        numbers -- only literal ``set`` rows are read, so no scheme key or
        path is built from the file.

        linepattern ``set pattern "4 1 1 1"`` -> ``"4 1 1 1"`` (``""``
        solid); linewidth, intensity and anglestyle ``set val #`` -> ``#``;
        symbolsize and gsize ``set val #`` with ``set sztype points`` ->
        ``#pt``, else ``#`` (relative); margin ``set gleft/gright/gbottom/
        gtop #`` (``zero`` is 0) -> ``"l r b t"``, margin()'s order
        (measured: margin-zqn's 2 4 6 8 by gleft gright gtop gbottom
        draws as margin(2 4 8 6)).  Memoised per parser."""
        if stata_class not in self._LEAF_CLASSES:
            return None
        s = str(name if name is not None else "").strip()
        memo = self.__dict__.setdefault("_leaf_memo", {})
        key = (stata_class, s)
        if key in memo:
            return memo[key]
        memo[key] = None
        if not s or not self._style_name_ok(stata_class, s):
            return None
        rows = self._style_file_rows(stata_class, s)
        lit = {a: v for a, kind, v in (rows or ()) if kind == "literal"}
        num = self._LEAF_NUM_RE.fullmatch
        out = None
        if stata_class == "linepattern":
            v = lit.get("pattern")
            if v is not None and all(num(t) for t in v.split()):
                out = " ".join(v.split())
        elif stata_class in ("linewidth", "intensity", "anglestyle"):
            v = lit.get("val")
            if v is not None and num(v):
                out = v
        elif stata_class in ("symbolsize", "gsize"):
            v = lit.get("val")
            unit = lit.get("sztype", "relative")
            if v is not None and num(v) and unit in ("relative", "points"):
                out = v + ("pt" if unit == "points" else "")
        elif stata_class == "margin":
            sides = []
            for a in ("gleft", "gright", "gbottom", "gtop"):
                v = lit.get(a)
                v = "0" if v == "zero" else v
                if v is None or not num(v):
                    sides = None
                    break
                sides.append(v)
            if sides:
                out = " ".join(sides)
        elif stata_class == "color":
            # WP-45 ST-15: set rgb "200 30 40".
            v = lit.get("rgb")
            if v is not None and len(v.split()) == 3 and all(
                    num(t) for t in v.split()):
                out = " ".join(v.split())
        memo[key] = out
        return out

    def _leaf_native(self, stata_class: str, w: str) -> bool:
        """Whether the reader of *stata_class* knows *w* without a file
        (a name of its own table, a number or a formula), so
        ``style_rows_for_spec`` looks no file up for it (WP-45 ST-7)."""
        T = OptionTranslator
        if T.stata_number(w) is not None:
            return True
        if stata_class == "linepattern":
            return w in T._LPATTERN_MAP or T.lpattern_formula(w) is not None
        if stata_class == "linewidth":
            return w in T._LWIDTH_RS
        if stata_class == "symbolsize":
            return w in T._SYMBOLSIZE_RS or w in T._SYMBOLSIZE_ABS_PT
        if stata_class == "gsize":
            return w in T._GSIZE_RS or w in T._GSIZE_ABS_PT
        if stata_class == "intensity":
            return w in self._INTENSITY
        if stata_class == "anglestyle":
            return w in _DASH_ANGLESTYLES or bool(
                _dash_style_word("anglestyle", w))
        if stata_class == "margin":
            return w in self._MARGINSTYLES
        if stata_class == "color":
            return T._colour_base(w, "option", None, None)[0] == "ok"
        if stata_class == "textboxstyle":
            return w in self._TEXTBOX_STYLES or re.fullmatch(
                r"p([1-9]|1[0-5])(barlabel|boxlabel)?", w) is not None
        return False

    #: A word of a spec's option values a leaf style file may be named by.
    _LEAF_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")

    def _leaf_rows_for_spec(self, spec: Any) -> None:
        """Read (so ``_style_record`` holds) the leaf style file of every
        word of *spec*'s plot and graph option values that its class's
        reader does not know: at most 400 words (WP-45 ST-7)."""
        words: list = []
        for g in (spec.get("graphs") or []) if isinstance(spec, dict) else []:
            if not isinstance(g, dict):
                continue
            vals = []
            go = g.get("graph_options")
            if isinstance(go, dict):
                vals += [v for v in go.values() if isinstance(v, str)]
            for pl in g.get("plots") or []:
                opts = pl.get("options") if isinstance(pl, dict) else None
                if isinstance(opts, dict):
                    vals += [v for v in opts.values() if isinstance(v, str)]
            for v in vals:
                for w in self._LEAF_WORD_RE.findall(v[:4000]):
                    if w not in words and len(words) < 400:
                        words.append(w)
        for w in words:
            for c in self._LEAF_CLASSES + ("textboxstyle",):
                if self._style_name_ok(c, w) and not self._leaf_native(c, w):
                    self._style_file_rows(c, w)

    def _style_rows(self, stata_class: str, file: str) -> "tuple | None":
        """D-44b: the embedded or file rows of *file*, else the transcribed
        table's, else None."""
        rows = self._style_file_rows(stata_class, file)
        if rows is not None:
            return rows
        return self._STYLE_TABLE.get(stata_class, {}).get(file)

    #: style_bundle tokens walked for each name a spec can ask for.
    _STYLE_SPEC_TOKENS: "tuple[str, ...]" = (
        "series.marker", "series.line", "series.area", "marker", "line",
        "area")

    @classmethod
    def style_rows_for_spec(cls, spec: Any, ado_dirs: Any = ()) -> dict:
        """``{"<class> <file>": [[attr, kind, value], ...]}`` for every style
        file the spec's named styles reach along *ado_dirs* whose rows the
        transcribed table does not already hold (DECISIONS A24), at most
        400 keys.  Written into ``build_options["_style_rows"]`` at
        registration (dash.ado, ``_dash_embed_style_rows``) so a served
        host without Stata's files draws what the registering machine
        drew.  Every graph's scheme and the dashboard's are walked."""
        if not isinstance(spec, dict):
            return {}
        bo = spec.get("build_options")
        bo = bo if isinstance(bo, dict) else {}
        dirs = tuple(ado_dirs or ())
        names: list = []

        # The build resolves these names itself and says what it finds
        # once; resolved again here outside a guard, an unknown scheme was
        # noted twice by the served build (WP-32, test_mode_parity.py).
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            schemes = [_resolve_scheme_name(spec, dirs)]
            for g in spec.get("graphs") or []:
                go = g.get("graph_options") if isinstance(g, dict) else None
                if isinstance(go, dict) and str(go.get("scheme")
                                                or "").strip():
                    schemes.append(_dash_scheme_choice(
                        str(go.get("scheme")).strip(), "graph", dirs))
        for g in spec.get("graphs") or []:
            if not isinstance(g, dict):
                continue
            for pl in g.get("plots") or []:
                opts = pl.get("options") if isinstance(pl, dict) else None
                if not isinstance(opts, dict):
                    continue
                for k, v in opts.items():
                    if not (isinstance(k, str) and k.endswith("style")
                            and isinstance(v, str)):
                        continue
                    for w in v.replace('"', " ").split()[:64]:
                        if w not in names and len(names) < 400:
                            names.append(w)
        out: dict = {}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for sname in dict.fromkeys(schemes):
                try:
                    sp = cls.resolve_or_fallback(sname, "the style rows",
                                                 ado_dirs=dirs)
                except Exception:   # noqa: BLE001 -- never fail a build
                    continue
                rec: dict = {}
                sp.__dict__["_style_record"] = rec
                try:
                    for n in names:
                        for tok in cls._STYLE_SPEC_TOKENS:
                            sp.style_bundle(tok, n)
                    for role in cls._P_DIRECTIVE_ROLES:
                        for i in range(15):
                            sp._p_directive(role, i)
                    # WP-44 AX-14/AX-8: the files the axis options' style
                    # names reach, against each axis's default tickset.
                    for g in spec.get("graphs") or []:
                        go = (g.get("graph_options")
                              if isinstance(g, dict) else None)
                        if isinstance(go, dict):
                            _dash_axis_styles_expand(go, sp, note=False)
                    # WP-45 ST-7: the leaf style files the options name.
                    sp._leaf_rows_for_spec(spec)
                finally:
                    sp.__dict__.pop("_style_record", None)
                for k, rows in rec.items():
                    if len(out) < 400:
                        out.setdefault(k, [list(r) for r in rows])
        return out

    @classmethod
    def stata_props_for_spec(cls, spec: Any, ado_dirs: Any = ()) -> dict:
        """``{scheme name: {key: value}}``: the ``@stata`` keys -- what
        Stata's own scheme files declare and dash's copies do not, the
        p-chain's class directives (s2color's ``linestyle p1line p1line``)
        and the leaf values the style files reach -- of every scheme the
        spec names, read along *ado_dirs* (WP-31 E10).  Written into
        ``build_options["_stata_props"]`` at registration so a host
        without Stata's BASE draws as the registering machine did; at most
        8 schemes of 4,000 keys."""
        if not isinstance(spec, dict):
            return {}
        dirs = tuple(ado_dirs or ())
        names = [_resolve_scheme_name(spec, dirs)]
        for g in spec.get("graphs") or []:
            go = g.get("graph_options") if isinstance(g, dict) else None
            if isinstance(go, dict) and str(go.get("scheme") or "").strip():
                names.append(_dash_scheme_choice(
                    str(go.get("scheme")).strip(), "graph", dirs))
        out: dict = {}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for sname in list(dict.fromkeys(names))[:8]:
                try:
                    sp = cls.resolve_or_fallback(sname, "the scheme keys",
                                                 ado_dirs=dirs)
                except Exception:   # noqa: BLE001 -- never fail a build
                    continue
                keys = {k[len("@stata "):]: v for k, v in sp._props.items()
                        if k.startswith("@stata ")}
                if keys:
                    out[sname] = dict(list(sorted(keys.items()))[:4000])
        return out

    _STYLE_P_RE = re.compile(r"p([1-9]|1[0-5])([a-z_]*)")

    def _style_kind(self, stata_class: str, name: Any) -> str:
        """What *name* is in Stata class *stata_class*: ``"blank"``,
        ``"p"`` (p1-p15, S32's bundles), ``"file"`` (a style file on the
        walk or rows embedded at registration, WP-31 E10), ``"table"`` (a
        name of ``_STYLE_TABLE`` with no file), ``"known"`` (a Stata style
        name with no file and no table entry, D-36c) or ``"unknown"``.

        Case-sensitive, as Stata's lookup is: ``P3``, ``p0``, ``p03`` and
        ``p16line`` are unknown (plan E9.2).  *name* is only matched against
        fixed sets and one anchored regex (TR-36.20)."""
        s = str(name).strip(" \t")
        if not s:
            return "blank"
        if len(s) > 64 or "#" in s:
            return "unknown"
        m = self._STYLE_P_RE.fullmatch(s)
        if m is not None and not m.group(2):
            return "p"
        table = self._STYLE_TABLE.get(stata_class, {})
        known = self._style_known(stata_class)
        file = "p#" + m.group(2) if m is not None else s
        if s.startswith("p#"):
            return "unknown"
        # WP-31 E10: a name with a style file on the walk (or rows
        # embedded at registration) is "file"; the table answers only
        # where there is none.
        if (m is None or file in table or file in known) and \
                self._style_file_rows(stata_class, file) is not None:
            return "file"
        if file in table:
            return "table"
        if file in known:
            return "known"
        return "unknown"

    @staticmethod
    def _style_steps(key: str) -> "list[str]":
        """scheme.class's lookup steps for *key* (plan E8): a key starting
        ``p`` walks p<num><stub>, p<stub>, p<num>, p and the key; any other
        key is exact."""
        if not key.startswith("p"):
            return [key]
        m = re.match(r"p(\d*)(.*)", key)
        num, stub = m.group(1), m.group(2)
        out: list = []
        for st in (f"p{num}{stub}", f"p{stub}", f"p{num}", "p", key):
            if st not in out:
                out.append(st)
        return out

    def _style_leaf(self, leaf_class: str, key: str,
                    hop: bool = False) -> "str | None":
        """The raw value of ``<leaf_class> <key>`` along scheme.class's
        chain (plan E8), *key* taken only from ``_STYLE_TABLE`` with ``#``
        replaced by a validated number.

        A leaf a user scheme does not declare at any step draws s2color's
        value (``_FALLBACK_PROPS``) and is noted once in scheme.class's
        words (D-36g).  A hop (*hop*, *leaf_class* a style class) takes
        the declared value of the first step that has one, else the first
        step that names a style of that class (D-36h); it is never noted,
        and None means the class default."""
        steps = self._style_steps(key)
        props = self._props
        for st in steps:
            k = f"{leaf_class} {st}" if st else leaf_class
            v = props.get(k, "") or props.get("@stata " + k, "")
            if str(v).strip():
                return str(v).strip().strip('"').strip()
            if hop and st and self._style_kind(leaf_class, st) in (
                    "p", "table", "file", "known"):
                return st
        if hop:
            return None
        for st in steps:
            v = self._FALLBACK_PROPS.get(
                f"{leaf_class} {st}" if st else leaf_class, "")
            if v.strip():
                shown = f"{leaf_class} {key}" if key else leaf_class
                text = (f"dash: {shown} not found in scheme, default "
                        f"attributes used -- s2color's value")
                nk = ("named-style-key", shown)
                _dash_warn_once(nk, text)
                pending = self.__dict__.get("_style_pending")
                if pending is not None:
                    pending.append((nk, text))
                return v.strip()
        return None

    def _style_raw_colour(self, raw: "str | None"
                          ) -> "tuple[str | None, float | None]":
        """``(hex, opacity)`` of a scheme colour token, ``(None, None)``
        for Stata's ``none``; read as ``_color_alpha`` reads a key."""
        if raw is None:
            return "#000000", None
        if raw.split("%")[0].split("*")[0].strip().lower() == "none":
            return None, None
        _st, hx, alpha = OptionTranslator.stata_colour(
            raw, context="scheme",
            background=getattr(self, "_colour_bg", None),
            foreground=getattr(self, "_colour_fg", None),
            naturally_white=getattr(self, "naturally_white", True))
        return hx, alpha

    @staticmethod
    def _style_raw_width(raw: "str | None") -> float:
        """A linewidth token in pixels, as ``_lwidth`` reads one; medium
        when it is absent or not a width."""
        T = OptionTranslator
        medium = T.translate_lwidth("medium")
        if not raw:
            return medium
        try:
            val = float(raw)
        except ValueError:
            try:
                return T.translate_lwidth(raw)
            except ValueError:
                return medium
        if not math.isfinite(val) or val < 0:
            return medium
        try:
            return T.line_px(val * T.PT_PER_RS)
        except ValueError:
            return medium

    def _style_resolve(self, stata_class: str, file: str, num: str,
                       depth: int = 0) -> dict:
        """The named style *file* (``#`` meaning plot *num*) of Stata class
        *stata_class*, resolved through the scheme: a linestyle is S32's
        line bundle, a markerstyle its marker bundle, an areastyle its area
        bundle, a shadestyle ``{fill, fill_alpha, intensity}`` and a
        seriesstyle ``{"marker", "line", "area"}`` of those (plan E7).

        A leaf converts through the parser's own readers; a ``none`` colour
        is None (not drawn); a style-name attr is a literal name or a hop
        (``_style_leaf(..., hop=True)``): ``none`` is not drawn, p1-p15 is
        S32's bundle, a table name recurses (depth at most 6) and anything
        else is the class default (E9.3)."""
        rows = self._style_rows(stata_class, file) or ()
        attrs = self._STYLE_ATTR[stata_class]
        vals: dict = {}
        for attr, kind, val in rows:
            sub = attrs.get(attr)
            if sub is None:
                continue
            key = val.replace("#", num)
            if sub in self._STYLE_TABLE:
                name = key if kind == "literal" else \
                    self._style_leaf(sub, key, hop=True)
                vals[attr] = self._style_sub(sub, name, depth)
            elif kind == "literal":
                vals[attr] = key
            else:
                vals[attr] = self._style_leaf(sub, key)
        if stata_class == "linestyle":
            c, a = self._style_raw_colour(vals.get("color"))
            pat = (vals.get("pattern") or "solid").lower()
            try:
                dash = list(OptionTranslator.translate_lpattern(pat))
            except ValueError:
                dash = []
            return {"line": c, "line_alpha": a,
                    "line_width": self._style_raw_width(vals.get("width")),
                    "line_dash": dash}
        if stata_class == "shadestyle":
            c, a = self._style_raw_colour(vals.get("color"))
            raw = (vals.get("intensity") or "").strip().lower()
            if raw in self._INTENSITY:
                f = self._INTENSITY[raw]
            else:
                try:
                    f = max(0.0, float(raw) / 100.0)
                except ValueError:
                    f = 1.0
                if not math.isfinite(f):
                    f = 1.0
            return {"fill": c, "fill_alpha": a, "intensity": f}
        if stata_class == "areastyle":
            sh = vals.get("shadestyle") or {"fill": None, "fill_alpha": None,
                                            "intensity": 1.0}
            ln = vals.get("linestyle") or self._style_none("line")
            out = {"fill": sh["fill"], "fill_alpha": sh["fill_alpha"],
                   "intensity": sh["intensity"]}
            out.update(ln)
            return out
        if stata_class == "markerstyle":
            raw = (vals.get("symbol") or "circle").strip()
            ln = vals.get("linestyle") or self._style_none("line")
            fc, fa = self._style_raw_colour(vals.get("fillcolor"))
            invisible = raw in OptionTranslator._INVISIBLE_SYMBOLS
            try:
                sym, hollow, factor = OptionTranslator.symbol_traits(raw)
            except ValueError:
                sym, hollow, factor = "circle", False, 1.0
            fa = 1.0 if fa is None else fa
            back, angle = self._style_head(file, num)
            return {"fill": None if invisible else fc,
                    "fill_alpha": 0.0 if hollow else fa,
                    "line": None if invisible else ln["line"],
                    "line_alpha": (fa if ln["line_alpha"] is None
                                   else ln["line_alpha"]),
                    "line_width": ln["line_width"],
                    "symbol": sym,
                    "size": self._markersize_px(vals.get("size") or ""),
                    # Every markerstyle has a back size and an angle, as
                    # twoway's .style.marker.backsize and .angle (D80
                    # batch 15's key, p#'s bundle carries it): the
                    # transcribed rows hold neither, so they are
                    # _STYLE_MARKER_HEAD's, measured (D80 batch 18); a
                    # style it does not hold (p#arrow's, measured
                    # opt-pstyle_p1arrow) is barbed 0 at p#'s angle.
                    "back_size": back, "angle": angle,
                    "hollow": bool(hollow), "factor": factor}
        return {r: vals.get(a) or self._style_none(r)
                for r, a in (("marker", "marker"), ("line", "line"),
                             ("area", "area"))}

    _STYLE_ROLE_OF: "dict[str, str]" = {
        "markerstyle": "marker", "linestyle": "line", "areastyle": "area",
        "shadestyle": "area"}

    def _style_sub(self, sub: str, name: "str | None", depth: int) -> dict:
        """The bundle a style-name attr of class *sub* names (see
        ``_style_resolve``); None for ``none``."""
        if name == "none":
            return None
        role = self._STYLE_ROLE_OF[sub]
        kind = self._style_kind(sub, name) if name else "unknown"
        if kind == "unknown" and name:
            # A scheme directive naming no style (WP-31 E10, U44-04):
            # twoway's note, once, re-emitted on a memo hit.
            shown = _dash_display(name)
            text = (f"dash: named style {shown} not found in class {sub}, "
                    "default attributes used")
            nk = ("named-style", sub, shown)
            _dash_warn_once(nk, text)
            pending = self.__dict__.get("_style_pending")
            if pending is not None:
                pending.append((nk, text))
        if kind in ("table", "file") and depth < 6:
            m = self._STYLE_P_RE.fullmatch(name)
            file, num = (("p#" + m.group(2), m.group(1)) if m is not None
                         else (name, ""))
            return self._style_resolve(sub, file, num, depth + 1)
        if kind != "p":
            name = self._STYLE_DEFAULT.get(sub, "p1")
            if self._style_kind(sub, name) in ("table", "file") and \
                    depth < 6:
                return self._style_resolve(sub, name, "", depth + 1)
            name = "p1"
        b = self.style_bundle(role, name)
        if sub == "shadestyle":
            return {k: b[k] for k in ("fill", "fill_alpha", "intensity")}
        return b

    @staticmethod
    def _style_none(role: str) -> dict:
        """A role's bundle that draws nothing (Stata's ``none``)."""
        if role == "line":
            return {"line": None, "line_alpha": None, "line_width": 0.0,
                    "line_dash": []}
        if role == "area":
            return {"fill": None, "fill_alpha": None, "intensity": 1.0,
                    "line": None, "line_alpha": None, "line_width": 0.0,
                    "line_dash": []}
        return {"fill": None, "fill_alpha": 0.0, "line": None,
                "line_alpha": 0.0, "line_width": 0.0, "symbol": "circle",
                "size": 0.0, "back_size": 0.0, "angle": None,
                "hollow": False, "factor": 1.0}

    def _style_head(self, file: str, num: str
                    ) -> "tuple[float, float | None]":
        """``(back size px, half-angle degrees or None)`` of the head
        drawn in named markerstyle *file* (``#`` meaning plot *num*), as
        ``_STYLE_MARKER_HEAD`` gives it (D80 batch 18): the scheme's own
        ``symbolsize`` key, else Stata's (``@stata``), else the shipped
        scheme's measured value (``_DASH_NAMED_BACKSIZE``), else
        s2color's; p#box's and p#dot's ``symbolsize p#``, markerstyle
        p#'s size (``default_marker_size``).  ``(0.0, None)`` for a style
        it does not hold.  Silent: the size row notes a missing key."""
        spec = self._STYLE_MARKER_HEAD.get(file)
        if spec is None:
            return 0.0, None
        key, angle = spec
        if key == "p#":
            try:
                i = int(num) - 1
            except (TypeError, ValueError):
                i = 0
            return float(self.default_marker_size(i)), angle
        props = getattr(self, "_props", None) or {}
        k = "symbolsize " + key
        kw = str(props.get(k, "") or props.get("@stata " + k, "")
                 or "").strip().strip('"').strip()
        if not kw:
            tab = _DASH_NAMED_BACKSIZE.get(key)
            if tab is not None:
                kw = tab.get(str(getattr(self, "name", "") or ""),
                             tab["*"])
            else:
                kw = self._FALLBACK_PROPS.get(k, "") or "zero"
        return float(self._markersize_px(kw)), angle

    def _style_shape(self, cls: str, resolved: dict) -> dict:
        """*resolved* (``_style_resolve``'s form) as style_bundle's *cls*
        returns it: S32's line, area or marker shape (plan E3), a series.*
        token taking the seriesstyle's role.  A new dict."""
        if cls.startswith("series."):
            role = cls.split(".", 1)[1]
            out = resolved.get(role) or self._style_none(role)
        else:
            out = resolved
        out = dict(out)
        if "line_dash" in out:
            out["line_dash"] = list(out.get("line_dash") or [])
        return out

    def _style_note(self, stata_class: str, name: Any, kind: str,
                    each_y: bool = False) -> None:
        """Note once per command a name dash draws as the class default:
        twoway's words for a name Stata does not know, dash's for a Stata
        name outside the table (D-36c).  The name is shown through
        ``_dash_display`` only (D-36d, TR-36.20).  D80 batch 14: *each_y*
        for a plot's stylelist option's name (lstyle(), mstyle(),
        pstyle() ...), noted once each y as twoway notes it
        (:func:`_dash_warn_once`)."""
        shown = _dash_display(name)
        if kind == "known":
            text = (f"dash: named style {shown} of class {stata_class} is "
                    f"not drawn by dash; default attributes used")
        else:
            text = (f"dash: named style {shown} not found in class "
                    f"{stata_class}, default attributes used")
        _dash_warn_once(("named-style", stata_class, shown), text,
                        each_y=each_y)

    # ------------------------------------------------------------------
    # The axis style names (WP-44 AX-14, AX-8)
    # ------------------------------------------------------------------

    #: An axis label or tick option's style sub-option and the class its
    #: name is read in (twoway's note names that class; measured 06nov2026:
    #: labstyle(bogus) "not found in class textstyle", tlstyle()/glstyle()
    #: "linestyle", gstyle() "gridstyle", tstyle() "tickstyle", style()
    #: "ticksetstyle").
    _AXIS_STYLE_OPTS: "dict[str, str]" = {
        "style": "ticksetstyle", "tstyle": "tickstyle",
        "gstyle": "gridstyle", "tlstyle": "linestyle",
        "glstyle": "linestyle", "labstyle": "textstyle"}
    #: A value written into a sub-option token: a name, a number, a hex or
    #: an RGB colour -- never a parenthesis, quote or comma.
    _AXIS_STYLE_VAL_RE = re.compile(r"[A-Za-z0-9_#.*% -]{1,60}")

    def _axis_leaf(self, leaf_class: str, key: str) -> "str | None":
        """The raw value of ``<leaf_class> <key>``: the scheme's, Stata's
        own (``@stata``), else s2color's; None when none declares it.  No
        note: the axis style reader compares two styles' values."""
        k = f"{leaf_class} {key}"
        v = (self._props.get(k, "") or self._props.get("@stata " + k, "")
             or self._FALLBACK_PROPS.get(k, ""))
        v = str(v).strip().strip('"').strip()
        return v if v and self._AXIS_STYLE_VAL_RE.fullmatch(v) else None

    def _axis_rows(self, stata_class: str, name: Any) -> "dict | None":
        """``{attr: (kind, value)}`` of style file *name* of *stata_class*
        (the later ``set`` of an attr wins, as Stata reads a file), or None
        when there is none."""
        s = str(name or "").strip()
        if not s:
            return None
        rows = self._style_rows(stata_class, s)
        if rows is None:
            return None
        return {attr: (kind, val) for attr, kind, val in rows}

    def _axis_val(self, rows: "dict | None", attr: str, leaf_class: str,
                  hop: bool = False) -> "str | None":
        """*attr*'s value in *rows*: a literal as written; a ``scheme``
        key through the scheme -- for a style class (*hop*) the name it
        declares, else the key itself when its file exists."""
        r = (rows or {}).get(attr)
        if r is None:
            return None
        kind, val = r
        if kind == "literal":
            return val
        got = self._axis_leaf(leaf_class, val)
        if got is None and hop and \
                self._style_rows(leaf_class, val) is not None:
            got = val
        return got

    def _axis_line_tokens(self, name: str, default: "str | None",
                          prefix: str) -> "list | None":
        """``<prefix>width()``, ``color()`` and ``pattern()`` of linestyle
        *name* where it differs from *default*'s; None with no file."""
        a = self._axis_rows("linestyle", name)
        if a is None:
            return None
        b = self._axis_rows("linestyle", default) or {}
        out = []
        for attr, leaf in (("width", "linewidth"), ("color", "color"),
                           ("pattern", "linepattern")):
            v = self._axis_val(a, attr, leaf)
            if v is not None and v != self._axis_val(b, attr, leaf):
                out.append(f"{prefix}{attr}({v})")
        return out

    def _axis_tick_tokens(self, name: str, default: str) -> "list | None":
        """The sub-options tickstyle *name* stands for where it differs
        from *default*: ``nolabels``/``labels``, ``noticks``/``ticks``,
        ``tlength()``, ``labgap()`` (its textgap) and the tick line's
        ``tl*()``; None with no file."""
        a = self._axis_rows("tickstyle", name)
        if a is None:
            return None
        b = self._axis_rows("tickstyle", default) or {}
        out = []
        for attr, word in (("show_labels", "labels"), ("show_ticks", "ticks")):
            v, d = (self._axis_val(r, attr, "yesno") for r in (a, b))
            if v in ("yes", "no") and v != (d or "yes"):
                out.append(word if v == "yes" else "no" + word)
        for attr, opt in (("length", "tlength"), ("textgap", "labgap")):
            v, d = (self._axis_val(r, attr, "gsize") for r in (a, b))
            if v is not None and v != d:
                out.append(f"{opt}({v})")
        v, d = (self._axis_val(r, "linestyle", "linestyle", hop=True)
                for r in (a, b))
        if v is not None and v != d:
            out += self._axis_line_tokens(v, d, "tl") or []
        return out

    def _axis_grid_tokens(self, name: str, default: str) -> "list | None":
        """gridstyle *name*'s sub-options where it differs from *default*:
        the grid line's ``gl*()`` and ``nogextend`` (both ends' extend
        ``no``); None with no file.  draw_min/draw_max are not read:
        gstyle(dot) (both no) draws the lines at the end ticks
        (tick_style_truth.json ``ax14_gstyle_dot``)."""
        a = self._axis_rows("gridstyle", name)
        if a is None:
            return None
        b = self._axis_rows("gridstyle", default) or {}
        out = []
        v, d = (self._axis_val(r, "linestyle", "linestyle", hop=True)
                for r in (a, b))
        if v is not None and v != d:
            out += self._axis_line_tokens(v, d, "gl") or []
        ext = [self._axis_val(a, k, "yesno")
               for k in ("extend_low", "extend_high")]
        dext = [self._axis_val(b, k, "yesno")
                for k in ("extend_low", "extend_high")]
        if ext == ["no", "no"] and dext != ext:
            out.append("nogextend")
        return out

    def _axis_text_tokens(self, name: str, default: str) -> "list | None":
        """``labsize()``, ``labcolor()`` and ``labjustification()`` of
        textstyle *name* -- the scheme's ``gsize``, ``color`` and
        ``horizontal`` of that name (textboxstyle-heading.style: ``set size
        scheme heading``) -- where they differ from *default*'s; None when
        the scheme declares no size or colour of that name."""
        size, col = (self._axis_leaf("gsize", name),
                     self._axis_leaf("color", name))
        if size is None and col is None:
            return None
        out = []
        for leaf, opt, v in (("gsize", "labsize", size),
                             ("color", "labcolor", col),
                             ("horizontal", "labjustification",
                              self._axis_leaf("horizontal", name))):
            if v is not None and v != self._axis_leaf(leaf, default):
                out.append(f"{opt}({v})")
        return out

    def axis_style_tokens(self, option: str, name: Any, letter: str = "y",
                          minor: bool = False, note: bool = True) -> list:
        """The sub-option tokens an axis option's style name stands for
        (WP-44 AX-14, AX-8; D-44-02.e): *option* is ``style``, ``tstyle``,
        ``gstyle``, ``tlstyle``, ``glstyle`` or ``labstyle``, read against
        the axis's own default tickset (``major_vert_default`` on a y
        axis, ``major_horiz_default`` on x, ``minor_*`` for *minor*), so
        only what the name changes is returned.  A name with no style
        file (no scheme key for labstyle) prints twoway's note, unless not
        *note*, and adds nothing.  Values come from style files and the
        scheme only, matched by ``_AXIS_STYLE_VAL_RE``; *name* is matched
        and shown through ``_dash_display`` only."""
        cls = self._AXIS_STYLE_OPTS.get(option)
        if cls is None:
            return []
        s = str(name or "").strip()
        if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
            s = s[1:-1].strip()
        if not s:
            return []
        got = None
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", s):
            o = "minor" if minor else "major"
            dset = "%s_%s_default" % (o, "horiz" if letter == "x" else "vert")
            drows = self._axis_rows("ticksetstyle", dset)
            dtick = (self._axis_val(drows, "tickstyle", "tickstyle", hop=True)
                     or ("minor" if minor else "default"))
            dgrid = (self._axis_val(drows, "gridstyle", "gridstyle", hop=True)
                     or "major")
            if cls == "ticksetstyle":
                a = self._axis_rows("ticksetstyle", s)
                if a is not None:
                    got = []
                    v = self._axis_val(a, "tickstyle", "tickstyle", hop=True)
                    if v is not None and v != dtick:
                        got += self._axis_tick_tokens(v, dtick) or []
                    v = self._axis_val(a, "gridstyle", "gridstyle", hop=True)
                    if v is not None and v != dgrid:
                        got += self._axis_grid_tokens(v, dgrid) or []
                    v, d = (self._axis_val(r, "tickangle", "anglestyle")
                            for r in (a, drows))
                    if v is not None and v != d:
                        got.append(f"angle({v})")
            elif cls == "tickstyle":
                got = self._axis_tick_tokens(s, dtick)
            elif cls == "gridstyle":
                got = self._axis_grid_tokens(s, dgrid)
            elif cls == "linestyle":
                if option == "tlstyle":
                    d = self._axis_val(self._axis_rows("tickstyle", dtick),
                                       "linestyle", "linestyle", hop=True)
                else:
                    d = self._axis_val(self._axis_rows("gridstyle", dgrid),
                                       "linestyle", "linestyle", hop=True)
                got = self._axis_line_tokens(s, d, option[:2])
            else:
                got = self._axis_text_tokens(
                    s, "minortick_label" if minor else "tick_label")
        if got is None:
            if note:
                self._style_note(cls, s, "unknown")
            return []
        return got

    def axis_scale_style_tokens(self, name: Any, letter: str = "y",
                                note: bool = True) -> tuple:
        """``(scale_tokens, label_tokens)`` xscale()/yscale() style(*name*)
        stands for (WP-44 AX-9, D-44-03.c): axisstyle file *name* read
        against the axis's own default (``vertical_default`` on a y axis,
        ``horizontal_default`` on x), so only what the name changes is
        returned.  ``draw_major_grid`` gives ``grid``/``nogrid`` on the
        axis's label option (a scheme key no scheme declares is twoway's
        note and no grid: measured, axis_scale_truth.json
        ``ax9_style_noline``, whose file names ``draw_major__nl_hgrid``);
        ``linestyle none`` gives ``noline`` and another line style
        ``lstyle()`` on the scale; ``majorstyle`` gives the label option's
        ``style()`` (its ticksetstyle, read by :meth:`axis_style_tokens`).
        A name with no file prints twoway's named-style note, unless not
        *note*, and adds nothing.  Values come from style files and the
        scheme only; *name* is shown through ``_dash_display`` only."""
        s = str(name or "").strip()
        if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
            s = s[1:-1].strip()
        if not s:
            return [], []
        a = (self._axis_rows("axisstyle", s)
             if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", s) else None)
        if a is None:
            if note:
                self._style_note("axisstyle", s, "unknown")
            return [], []
        d = self._axis_rows("axisstyle", "vertical_default" if letter == "y"
                            else "horizontal_default") or {}
        scale, label = [], []
        # draw_major_grid: a literal yes/no, else a scheme yesno key.
        g = dg = gkey = None
        for rows, which in ((a, "a"), (d, "d")):
            r = rows.get("draw_major_grid")
            if r is None:
                continue
            v = (r[1] if r[0] == "literal"
                 else self._axis_leaf("yesno", r[1]))
            if which == "a":
                g, gkey = v, (None if r[0] == "literal" else r[1])
            else:
                dg = v
        if a.get("draw_major_grid") != d.get("draw_major_grid"):
            if g is None and gkey is not None:
                if note:
                    _dash_warn_once(
                        ("yesno-scheme", gkey),
                        f"dash: yesno {gkey} not found in scheme, default "
                        f"attributes used")
                label.append("nogrid")
            elif g in ("yes", "no") and g != dg:
                label.append("grid" if g == "yes" else "nogrid")
        r = a.get("linestyle")
        if r is not None and r != d.get("linestyle"):
            if r == ("literal", "none"):
                scale.append("noline")
            else:
                v = self._axis_val(a, "linestyle", "linestyle", hop=True)
                if v is not None:
                    scale.append(f"lstyle({v})")
        v = self._axis_val(a, "majorstyle", "ticksetstyle", hop=True)
        if v is not None and v != self._axis_val(d, "majorstyle",
                                                 "ticksetstyle", hop=True):
            label.append(f"style({v})")
        return scale, label

    def _style_named(self, cls: str, stata_class: str, s: str,
                     kind: str, each_y: bool = False) -> dict:
        """style_bundle's answer for a table, known or unknown name: the
        resolved table style, or the class default with ``_style_note``.

        Memoised on the instance (created lazily: the served app rebuilds
        the parser without ``__init__``), keyed by the bundle class and a
        table name or ``"<default>"``, never by other user text; a hit
        re-emits the D-36g notes its resolution raised."""
        memo = self.__dict__.setdefault("_style_memo", {})
        if kind in ("table", "file"):
            mk = (cls, s)
        else:
            # A file a guard refused was named once by _style_file_rows.
            if f"{stata_class} {s}" not in self.__dict__.get(
                    "_style_refused", ()):
                # D80 batch 14: a plot's stylelist option's name is
                # noted once each y (style_bundle's each_y).
                self._style_note(stata_class, s, kind, each_y=each_y)
            mk = (cls, "<default>")
        hit = memo.get(mk)
        if hit is None:
            prev = self.__dict__.get("_style_pending")
            self.__dict__["_style_pending"] = []
            try:
                if kind in ("table", "file"):
                    m = self._STYLE_P_RE.fullmatch(s)
                    file, num = (("p#" + m.group(2), m.group(1))
                                 if m is not None else (s, ""))
                    res = self._style_resolve(stata_class, file, num)
                    bundle = self._style_shape(cls, res)
                else:
                    d = self._STYLE_DEFAULT[stata_class]
                    if d == "p1":
                        bundle = self.style_bundle(cls.rsplit(".", 1)[-1],
                                                   "p1")
                    else:
                        bundle = self._style_shape(
                            cls, self._style_resolve(stata_class, d, ""))
                notes = tuple(self.__dict__["_style_pending"])
            finally:
                cur = self.__dict__.pop("_style_pending", None) or []
                if prev is not None:
                    prev.extend(cur)
                    self.__dict__["_style_pending"] = prev
            hit = (bundle, notes)
            memo[mk] = hit
        else:
            for nk, text in hit[1]:
                _dash_warn_once(nk, text)
        out = dict(hit[0])
        if "line_dash" in out:
            out["line_dash"] = list(out["line_dash"] or [])
        return out

    @property
    def plotregion_shade(self) -> str:
        """``shadestyle plotregion`` as a word (WP-31 D11): ``none`` in
        s1color and the schemes that include it (an unfilled plot region),
        ``plotregion`` in s2color; "" when the scheme has no such line."""
        props = getattr(self, "_props", None) or {}
        return str(props.get("shadestyle plotregion", "") or "") \
            .strip().strip('"').lower()

    @property
    def graph_margin_sides(self) -> list:
        """``margin graph`` as ``[left, right, bottom, top]`` in relative
        units (WP-31 D11; ``medium``, 3.5 each, in every shipped scheme),
        through :meth:`margin_sides`; ``#-pt`` sides over a 4-inch
        reference.  Zeros when the scheme has no such line or names no
        margin style."""
        props = getattr(self, "_props", None) or {}
        name = str(props.get("margin graph", "") or "").strip().strip('"')
        sides = self.margin_sides(name) if name else None
        if not sides:
            return [0.0] * 4
        return [float(v[1]) / (4.0 * 72.0) * 100.0 if isinstance(v, tuple)
                else float(v) for v in sides]

    def region_shade(self, name: Any) -> dict:
        """``shadestyle(<name>)`` on a region (WP-31 D11, measured in
        test/fixtures/region_remainder_truth.json shade.*): ``{"fill",
        "fill_alpha", "intensity"}``.  ``none`` is no fill; ``plotregion``
        the scheme's ``color plotregion``; a name of the style table
        (``background``, ``foreground``, ``ci``, ``p#``...) its colour and
        intensity through :meth:`_style_resolve`; any other name --
        ``pattern10``, ``solid``, ``bogus`` -- twoway's default
        attributes, black at full intensity, with twoway's note (D-36c's
        for a Stata style dash does not table).  Never raises."""
        s = str(name if name is not None else "").strip()
        if s == "none":
            return {"fill": None, "fill_alpha": None, "intensity": 1.0}
        if s == "plotregion":
            return {"fill": self.plotregion_color, "fill_alpha": 1.0,
                    "intensity": 1.0}
        kind = self._style_kind("shadestyle", s)
        if kind in ("table", "file", "p"):
            try:
                if kind == "p":
                    b = self._style_sub("shadestyle", s, 0)
                else:
                    b = self._style_resolve("shadestyle", s, "")
            except (KeyError, ValueError, TypeError):
                b = None
            if b:
                return {"fill": b.get("fill"),
                        "fill_alpha": b.get("fill_alpha"),
                        "intensity": b.get("intensity", 1.0)}
        if kind != "blank":
            self._style_note("shadestyle", s, kind)
        return {"fill": "#000000", "fill_alpha": 1.0, "intensity": 1.0}

    def by_indiv_margin(self) -> tuple:
        """The scheme's by() panel margin ``(left, right, bottom, top)`` in
        Stata units (WP-30 P1.15b, D-48e): ``margin by_indiv`` from the
        scheme's own keys, else ``_DASH_BY_INDIV_MARGIN`` by the scheme's
        name, else ``small``; resolved through ``margin_sides`` (a
        ``#-pt`` side in points over the 2.88 pt unit).  Never raises."""
        props = getattr(self, "_props", None) or {}
        name = str(props.get("margin by_indiv", "") or "").strip().lower()
        if not name:
            name = _DASH_BY_INDIV_MARGIN.get(
                str(getattr(self, "name", "") or ""), "small")
        sides = self.margin_sides(name) or self.margin_sides("small")
        out = []
        for v in sides:
            if isinstance(v, tuple):
                v = float(v[1]) / OptionTranslator.PT_PER_RS
            out.append(float(v))
        return tuple(out)

    def apply_to_figure(self, fig: Any) -> None:
        """Apply scheme defaults to *fig*.

        Called before explicit graph_opts so that explicit options override.
        """
        # The figure's reference length for absolute sizes, read by
        # OptionTranslator.size_ref_of at every size site (WP-30 P1.12a).
        # The leading underscore keeps it out of Bokeh's property machinery
        # (HasProps.__setattr__ short-circuits _private names), so it is
        # Python-only and never reaches the page.
        fig._dash_size_ref_in = getattr(self, "size_ref_in", 4.0)
        # The scheme's by() panel margin, read by _dash_by_spacing when the
        # figure is a by() panel (WP-30 P1.15b).  Python-only.
        fig._dash_by_indiv = self.by_indiv_margin()
        # The scheme's colour context, for the axis look's labcolor() and
        # lcolor() (WP-30 P1.18a; S30's one context, P1.13.5).  Python-only.
        fig._dash_scheme_colours = OptionTranslator.scheme_colour_context(
            self)
        # The scheme itself, for the textbox helpers that run after this
        # with no scheme argument (_dash_figure_title, WP-31 D3).
        # Python-only.
        fig._dash_scheme = self
        # WP-31 D11: `shadestyle plotregion none' (s1color and the schemes
        # that include it) leaves the plot region unfilled, so the graph
        # region's colour shows there, as twoway draws it.
        fig.background_fill_color = (
            self.background_color if self.plotregion_shade == "none"
            else self.plotregion_color)
        fig.border_fill_color = self.background_color
        # The plot region's border is the scheme's own line, not the axis
        # line's colour: it was `color axisline' (black) under every
        # scheme, where Stata's stcolor and s2color draw white on white and
        # economist none (truth.json plot_region_border).  None draws no
        # outline; plotregion(lcolor()) is applied after this and wins.
        fig.outline_line_color = self.plotregion_line_color
        fig.outline_line_width = self.plotregion_line_width

        # Per axis, because the scheme decides each one separately.  This
        # loop used to colour every grid unconditionally, and Bokeh draws
        # both by default, so dash drew a grid Stata does not draw in
        # fourteen of the twenty shipped schemes -- BOTH grids under
        # s1color, s1manual, s1mono, s1rcolor and stmono1, which draw none
        # at all.
        #
        # `grid_line_color = None' is how the rest of the file expresses "no
        # grid" (see the xlabel(, nogrid) path), so an explicit nogrid and a
        # scheme-level no stay indistinguishable, which is what lets an
        # explicit option override the scheme without special-casing.
        for grids, draw, draw_minor in (
                (fig.xgrid, self.draw_major_hgrid, self.draw_minor_hgrid),
                (fig.ygrid, self.draw_major_vgrid, self.draw_minor_vgrid)):
            for grid in grids:
                grid.grid_line_color = self.grid_color if draw else None
                grid.grid_line_width = self.grid_line_width
                # The minor grid by the same rule.  `color minor_grid' was
                # set unconditionally here, and with Bokeh's five minor
                # ticks per interval that drew four lines per major
                # interval on both axes under every scheme, when no shipped
                # scheme draws a minor grid at all.
                grid.minor_grid_line_color = (self.minor_grid_color
                                              if draw_minor else None)
                grid.minor_grid_line_width = self.minor_grid_line_width
                # `linepattern major_grid|minor_grid' (stcolor dashes its
                # grid, measured as 2-unit dashes in twoway), set whether
                # or not the grid is drawn so xlabel(, grid) shows it.
                grid.grid_line_dash = list(self.major_grid_dash)
                grid.minor_grid_line_dash = list(self.minor_grid_dash)

        # The figure title is Stata's heading box: `color heading' and
        # `gsize heading'.  Both were parsed and reached only the dashboard
        # header's CSS; the Bokeh title stayed #444444 / 13px under every
        # scheme, s1rcolor's white-on-black included.  _dash_figure_title
        # runs after this, so an explicit title(, size() color()) wins.
        if fig.title is not None:
            fig.title.text_color = self.title_color
            fig.title.text_font_size = self.title_font_size
            # The heading box is not bold, and twoway places it by `clockdir
            # title_position' and `horizontal heading' (WP-30 P1.2a;
            # measured: s2color's title text-anchor middle at the plot
            # region's centre, economist's start at its left).
            fig.title.text_font_style = "normal"
            side, align = _dash_textbox_place(self.text_clock["title"],
                                              self.text_just["heading"])
            fig.title.align = align
            # Each line stands where the box does (BUGS.md 11dec2026).
            fig.title.text_align = align
            fig.title.text_line_height = _DASH_TITLE_LINE_STEP
            if side != "above":
                fig.title_location = side

        for axis in list(fig.xaxis):
            self.apply_to_axis(axis, "x", 1)
        for axis in list(fig.yaxis):
            self.apply_to_axis(axis, "y", 1)

        # `yesno alt_yaxes|alt_xaxes': economist's y axis is on the right
        # (measured: its y labels right of the plot).  Only the primary
        # axes exist here in both modes.
        from bokeh.models import Axis
        if self.axis_side("y", 1) == "right":
            moved = [a for a in fig.left if isinstance(a, Axis)]
            if moved:
                fig.left = [a for a in fig.left if a not in moved]
                fig.right = moved + list(fig.right)
        if self.axis_side("x", 1) == "above":
            moved = [a for a in fig.below if isinstance(a, Axis)]
            if moved:
                fig.below = [a for a in fig.below if a not in moved]
                fig.above = moved + list(fig.above)

    @property
    def minor_tickset_gridstyle(self) -> str:
        """The scheme's ``gridstyle minor`` -- the gridstyle twoway draws
        the gridlines of xtick(), xmtick() and their kin in (WP-44 AX-6):
        ``major`` in scheme-s2color.scheme, which every shipped scheme
        includes (measured: test/fixtures/tick_style_truth.json
        ``ax6_*``, the tick-option gridlines equal xlabel(, grid)'s under
        stcolor and s2color).  ``major`` when the scheme names none."""
        v = str(self._props.get("gridstyle minor", "") or "").strip()
        return v.split()[0].lower() if v else "major"

    def apply_to_axis(self, axis: Any, which: "str | None" = None,
                      number: int = 1) -> None:
        """The scheme's axis style on one axis: its line, its title's and
        its tick labels' sizes and colours.  :meth:`apply_to_figure` runs
        it on the primary axes; ``_dash_add_secondary_axes`` on a second
        axis as it is built, so that axis is styled from the scheme, never
        copied from the primary (WP-29 P0.4).

        WP-30 P1.2a: also the axis title's upright style, the ticks'
        colour, width, length and side (``color tick``, ``linewidth
        tick``, ``gsize tick``, ``tickposition axis_tick``) and the minor
        ticks' colour; with *which* (``"x"`` or ``"y"``) and *number*, the
        tick-label angle (``anglestyle horizontal_tick|vertical_tick``)
        and the axisstyle's line and tick flags."""
        axis.axis_line_color = self.axis_line_color
        axis.axis_line_width = self.axis_line_width
        axis.axis_label_text_font_size = self.axis_title_font_size
        axis.major_label_text_font_size = self.tick_label_font_size
        # The axis_title and tick_label boxes' colours.
        axis.axis_label_text_color = self.axis_title_color
        axis.major_label_text_color = self.tick_label_color
        # Stata's axis titles are upright (Bokeh's default is italic).
        axis.axis_label_text_font_style = "normal"
        # tickstyle-major.style: 1.388 units (`gsize tick tiny'), outside,
        # in `color tick' at `linewidth tick' (measured in twoway).
        # Bokeh's tick lengths are whole pixels (Int properties), so the
        # length is rounded: tiny's 5.33px draws 5px.
        length = int(round(self.tick_length_px))
        axis.major_tick_line_color = self.tick_color
        axis.major_tick_line_width = self.tick_line_width
        if self.tick_position == "inside":
            axis.major_tick_in, axis.major_tick_out = length, 0
        elif self.tick_position == "crossing":
            axis.major_tick_in = axis.major_tick_out = int(round(length / 2.0))
        else:
            axis.major_tick_in, axis.major_tick_out = 0, length
        axis.minor_tick_line_color = self.minortick_color
        # WP-30 P1.18a: the scheme's tick and line look before any option,
        # the base of tlength(*#), tposition(), ticks, line and of the
        # xtick()/ytick() positions.  Python-only (underscore attribute).
        _draws_ticks = (which not in ("x", "y")
                        or bool(self.axis_flags(which, number)[1]))
        axis._dash_scheme_look = {
            "tick_length": float(self.tick_length_px) if _draws_ticks
            else 0.0,
            "tick_position": self.tick_position or "outside",
            "tick_color": self.tick_color,
            "line_color": self.axis_line_color,
            # WP-31 D1: the minor ticks' and minor labels' look.
            "minor_length": float(self.minortick_length_px) if _draws_ticks
            else 0.0,
            "tickgap": float(self.tickgap_px),
            "minor_line_width": float(self.minortick_line_width),
            "minor_label_size": self.minortick_label_font_size,
            "minor_label_color": self.tick_label_color,
            "minor_grid_color": self.minor_grid_color,
            "minor_grid_width": float(self.minor_grid_line_width),
            "minor_grid_dash": list(self.minor_grid_dash or []),
            # WP-44 AX-6: the major grid's look and the tick-option
            # gridlines' gridstyle.
            "grid_color": self.grid_color,
            "grid_width": float(self.grid_line_width),
            "grid_dash": list(self.major_grid_dash or []),
            "tick_gridstyle": self.minor_tickset_gridstyle,
            # WP-31 E6: the unfloored widths *# multiplies.
            "tick_pt": float(self.linewidth_pt("tick")),
            "grid_pt": float(self.linewidth_pt("major_grid")),
            "line_pt": float(self.linewidth_pt("axisline"))}
        if which not in ("x", "y"):
            return
        angle = self.tick_angle_x if which == "x" else self.tick_angle_y
        axis.major_label_orientation = (
            "horizontal" if angle == 0 else math.radians(angle))
        # WP-31 D1: the minor labels' angle (ticksetstyle-minor_*_default:
        # `set tickangle scheme horizontal_tick|vertical_tick').
        axis._dash_scheme_look["tick_angle"] = float(angle)
        line, ticks = self.axis_flags(which, number)
        if not line:
            axis.axis_line_color = None
        if not ticks:
            axis.major_tick_line_color = None
            axis.major_tick_in = axis.major_tick_out = 0
            axis.minor_tick_line_color = None

    def css_block(self) -> str:
        """Return the scheme's CSS rules for the dashboard outer chrome.

        Rules only -- no ``<style>`` wrapper.  It used to return its own,
        and the Bootstrap head embeds the result inside another ``<style>``;
        measured, the Bootstrap output carried six ``<style>`` tokens with
        one nested open, and CSS error recovery discarded the rule that
        followed it.  ``css_style_element()`` adds the wrapper for the one
        caller that needs a complete element.

        The selectors are the classes the dashboard actually emits.  They
        used to be ``.dash-title``, ``.dash-subtitle`` and ``.kpi-card``
        while the HTML emitted ``db-title``, ``db-subtitle`` and an
        unclassed KPI div, so all three matched nothing and the block was
        inert even where it was not nested.
        """
        bg = html.escape(self.background_color)
        tc = html.escape(self.title_color)
        hs = html.escape(self.title_font_size)
        # The dashboard subtitle is Stata's subheading box, not `gsize
        # text' in the heading colour.
        sc = html.escape(self.subheading_color)
        ss = html.escape(self.subheading_font_size)
        # The KPI card is drawn as Stata's legend box: `color legend' fills
        # it, `color legend_line' borders it, `color text' is its text.  A
        # full `border' shorthand, because the card used to carry an inline
        # `border:1px solid #dee2e6' and a `border-color' alone never won
        # against it.
        lbg = html.escape(self.legend_bg_color)
        # No outline (meta): the border in the card's own fill.
        lbc = html.escape(self.legend_border_color if self.legend_outline
                          else self.legend_bg_color)
        txt = html.escape(self.text_color)
        return (
            f"  body {{ background-color: {bg}; }}\n"
            f"  .db-title {{ color: {tc}; font-size: {hs}; }}\n"
            f"  .db-subtitle {{ color: {sc}; font-size: {ss}; }}\n"
            f"  .db-kpi-card {{ background-color: {lbg}; "
            f"border: 1px solid {lbc}; color: {txt}; }}\n"
        )

    def css_style_element(self) -> str:
        """Return :meth:`css_block` wrapped in a complete ``<style>``."""
        return f"<style>\n{self.css_block()}</style>\n"


def _dash_scheme_at_ref(scheme, ref, cache):
    """*scheme*, or its copy drawn at the size reference *ref* inches
    (WP-31 E11): a SchemeParser rebuilt from the same properties with
    ``size_ref_in`` *ref*, so every absolute size -- the user's #pt, #in
    and #cm and the scheme's own #-pt sizes -- converts at it.  One copy
    per (scheme, reference) in *cache*; the scheme itself is never
    changed, so a figure, a redraw or another session drawing at another
    reference never sees this one's."""
    if scheme is None or ref is None:
        return scheme
    try:
        ref = float(ref)
    except (TypeError, ValueError):
        return scheme
    if not (math.isfinite(ref) and 0 < ref <= 100):
        return scheme
    if ref == getattr(scheme, "size_ref_in", 4.0) or \
            not isinstance(getattr(scheme, "_props", None), dict):
        return scheme
    key = (id(scheme), ref)
    got = cache.get(key)
    if got is not None and got[0] is scheme:
        return got[1]
    s = SchemeParser.__new__(SchemeParser)
    s.__dict__.update(scheme.__dict__)
    s._props = dict(scheme._props)
    s._ref_override = ref
    s._init_properties()
    cache[key] = (scheme, s)
    return s


#: The most ado-path directories a spec's ``scheme_dirs`` may name.
_DASH_MAX_SCHEME_DIRS = 64


def _dash_embed_style_rows(text: str) -> str:
    """dash.ado's spec *text* (its last ``}`` written later by
    ``_dash_fn_spec_tail``) with ``"_style_rows"`` added to its
    build_options: the rows of every style file the spec's named styles
    reach along its ``scheme_dirs`` (``SchemeParser.style_rows_for_spec``;
    WP-31 E10, DECISIONS A24).  *text* unchanged when there is nothing to
    add or it is not such a spec; never raises."""
    try:
        if not text.endswith("}"):
            return text
        spec = json.loads(text + "}")
        bo = spec.get("build_options")
        if not isinstance(bo, dict) or "_style_rows" in bo:
            return text
        dirs = _dash_scheme_dirs_of(bo)
        rows = SchemeParser.style_rows_for_spec(spec, dirs)
        props = SchemeParser.stata_props_for_spec(spec, dirs)
        add = ""
        if rows:
            add += ',"_style_rows":' + json.dumps(rows, separators=(",", ":"))
        if props:
            add += ',"_stata_props":' + json.dumps(props,
                                                   separators=(",", ":"))
        if not add:
            return text
        return text[:-1] + add + "}"
    except Exception:   # noqa: BLE001 -- the spec is written either way
        return text


def _dash_scheme_dirs_of(build_options: dict) -> "tuple[str, ...]":
    """The ado-path dash.ado wrote as ``build_options["scheme_dirs"]``
    (``_dash_scheme_dirs``), bounded: at most 64 entries, each a string of
    1-4096 characters with no control character, ``~`` expanded only as
    ``~`` or a ``~/`` prefix, absolute and an existing directory, taken as
    its real path, duplicates dropped, order kept.  Anything else gives
    ``()``.  Read, never popped; never raises (WP-30 P1.25b)."""
    try:
        raw = (build_options or {}).get("scheme_dirs")
    except AttributeError:
        return ()
    if not isinstance(raw, list):
        return ()
    out: "list[str]" = []
    for d in raw[:_DASH_MAX_SCHEME_DIRS]:
        try:
            if not isinstance(d, str) or not 1 <= len(d) <= 4096:
                continue
            if any(ch < "\x20" or ch == "\x7f" for ch in d):
                continue
            if d == "~" or d.startswith("~/"):
                d = os.path.expanduser(d)
            if not os.path.isabs(d) or not os.path.isdir(d):
                continue
            real = os.path.realpath(d)
        except (OSError, ValueError):
            continue
        if real not in out:
            out.append(real)
    return tuple(out)


def _dash_scheme_choice(raw: str, source: str,
                        scheme_dirs: "tuple[str, ...]" = ()) -> str:
    """The scheme name *raw* asks for, by one rule in both renderers.

    *source* is ``"scheme"``, ``"theme"``, ``"graph"`` or ``"session"``.
    A shipped name (any case, with or without ``.scheme``) is its lower-case
    base.  A theme name is its alias for ``theme()``; for ``scheme()`` and a
    graph's own ``scheme()`` it is a scheme file of that name when Stata
    finds one along *scheme_dirs*, else the alias (P1.25.5); an inherited
    ``c(scheme)`` is always the file's name.  Anything else is *raw*."""
    raw = str(raw or "").strip()
    if not raw:
        return ""
    shipped = SchemeParser._shipped_base(raw)
    if shipped is not None:
        return shipped
    alias = _THEME_SCHEME_MAP.get(raw.lower())
    if alias is not None:
        if source == "theme":
            return alias
        if source == "session":
            return raw
        if SchemeParser.can_resolve(raw, ado_dirs=scheme_dirs):
            return raw
        return alias
    return raw

#: Each shipped scheme's ``symbolsize pback``, the back size markerstyle
#: p# reads (D80 batch 15), as twoway's ``.__SCHEME`` holds it through the
#: #include chain (scripts/extract_arrowhead_scheme_truth.do,
#: arrowhead_scheme_truth.json ``schemes``).  No dash scheme file carries
#: the key, so ``SchemeParser.default_back_size`` reads the scheme's own
#: keys first and this table only when they are missing.
_DASH_P_BACKSIZE = {
    "economist": "huge", "meta": "zero", "s1color": "zero",
    "s1manual": "zero", "s1mono": "zero", "s1rcolor": "zero",
    "s2color": "zero", "s2color8": "zero", "s2gcolor": "zero",
    "s2gmanual": "zero", "s2manual": "zero", "s2mono": "zero",
    "sj": "zero", "stcolor": "zero", "stcolor_alt": "zero",
    "stcolor_meta": "zero", "stcolor_mv": "zero", "stcoloralias": "zero",
    "stgcolor": "zero", "stgcolor_alt": "zero", "stgcolor_meta": "zero",
    "stgcolor_mv": "zero", "stmono1": "zero", "stmono2": "zero",
    "stsj": "zero", "sttrans": "zero"
}

#: D80 batch 18: each shipped scheme's ``symbolsize histback`` and
#: ``symbolsize backsymbol``, the back sizes markerstyles histogram and
#: none read (SchemeParser._STYLE_MARKER_HEAD), as twoway's ``.__SCHEME``
#: holds them (arrowhead_scheme_truth.json ``schemes``): ``"*"`` for every
#: scheme not named, s2color's.  No dash scheme file carries either key,
#: so ``SchemeParser._style_head`` reads the scheme's own keys first and
#: this table only when they are missing.
_DASH_NAMED_BACKSIZE = {
    "histback": {"*": "vlarge"},
    "backsymbol": {"*": "large", "economist": "huge"},
}


def _dash_scheme_chrome(scheme):
    """The legend's chrome and default placement from *scheme*, for both
    modes: the saved renderer's ``_rebuild_legend`` and the served app
    pass this dict to ``_dash_apply_legend``.

    The keys are Stata's legend box: ``color legend`` and ``color
    legend_line`` for the box, the ``key_label`` textbox's size and colour
    for the labels (not ``gsize text``, which the box used to take), and
    ``clockdir legend_position`` / ``numstyle legend_cols`` /
    ``numstyle legend_rows`` / ``gridringstyle legend_ring`` for where it
    sits when the user says nothing, and the key geometry (WP-31 D4).
    """
    return {
        "legend_bg_color": scheme.legend_bg_color,
        # None: the scheme draws no outline (meta, WP-32).
        "legend_border_color": (scheme.legend_border_color
                                if getattr(scheme, "legend_outline", True)
                                else None),
        "label_text_font_size": scheme.key_label_font_size,
        "label_text_color": scheme.key_label_color,
        # WP-43 LT-1: legend()'s title, subtitle, note and caption text
        # boxes (`textboxstyle leg_<box>'): size and colour.
        **{f"legend_{box}_{part}": val
           for box in ("title", "subtitle", "note", "caption")
           for part, val in zip(("size", "color"), _dash_legend_text_box(
               scheme, box))},
        "legend_position": getattr(scheme, "legend_position", None),
        "legend_cols": getattr(scheme, "legend_cols", None) or 0,
        "legend_rows": getattr(scheme, "legend_rows", 0) or 0,
        # WP-31 D4: the key geometry (relative units), the box's inner
        # and outer margins (px), the ring and the column-first switch.
        "legend_key_xsize": getattr(scheme, "legend_key_xsize", 13.0),
        "legend_key_ysize": getattr(scheme, "legend_key_ysize", 3.4722),
        "legend_key_gap": getattr(scheme, "legend_key_gap", 2.0833),
        "legend_row_gap": getattr(scheme, "legend_row_gap", 1.3888),
        "legend_col_gap": getattr(scheme, "legend_col_gap", 4.8611),
        "legend_margin": getattr(scheme, "legend_margin", 5),
        "legend_boxmargin": getattr(scheme, "legend_boxmargin", 5),
        "legend_ring": getattr(scheme, "legend_ring", 3),
        "legend_col_first": getattr(scheme, "legend_col_first", False),
        # WP-32: `yesno legend_span', legend(span)'s default.
        "legend_span": bool(getattr(scheme, "legend_span", False)),
        # S3 batch 7 (D80): legend(style(zyx2))'s keys
        # (_dash_legendstyle_chrome), s2color's when the scheme has none
        # (_DASH_ZYX2_DEFAULTS).
        "zyx2rows": getattr(scheme, "zyx2rows", 0),
        "zyx2cols": getattr(scheme, "zyx2cols", 1),
        "zyx2rowgap": getattr(scheme, "zyx2rowgap", 0.0),
        "zyx2colgap": getattr(scheme, "zyx2colgap", 4.8611),
        "zyx2legend_key_gap": getattr(scheme, "zyx2legend_key_gap", 1.3888),
        "zyx2legend_key_xsize": getattr(scheme, "zyx2legend_key_xsize",
                                        9.7222),
        "zyx2legend_key_ysize": getattr(scheme, "zyx2legend_key_ysize",
                                        3.8194),
    }
