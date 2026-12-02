"""Helpers of ``test/test_unsupported_report_is_true.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_unsupported_report_is_true`` takes
them back by name."""
import os
import sys
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0,
            20.0, 18.0, 26.0, 15.0, 24.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0, 2800.0, 3200.0, 2400.0, 3900.0, 2500.0],
    # For the converse tests: a category, a second numeric, an integer code
    # and a column with a missing value (colorvar, by, hover, mlabel,
    # colormissing).  Both renders of a pair share the data, so the
    # comparisons above are unaffected.
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0,
                0.0, 1.0, 0.0, 1.0, 0.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0, 6165.0, 3955.0, 7140.0, 4425.0,
              5079.0],
    "rep78": [3.0, 4.0, 3.0, 5.0, 4.0, 3.0, 5.0, 4.0, 3.0, 4.0,
              2.0, 3.0, 4.0, 5.0, 3.0],
    "pricemiss": [4099.0, None, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
                  10372.0, None, 11385.0, 6165.0, 3955.0, 7140.0, 4425.0,
                  5079.0],
})
# Two DIFFERENT non-default values per option, and the plot type the option
# belongs to. A new option on the pending list with no entry here fails
# test_every_pending_option_is_covered, which is the point.
PLOT_VALUES = {
    # twoway's fitarea options: drawn on a ci fit's band
    # (test_ci_band_style.py), accepted and named on every other type.
    "acolor": ("red", "blue", "scatter"),
    "alcolor": ("red", "blue", "scatter"),
    "alwidth": ("thick", "vthin", "scatter"),
    "alpattern": ("dash", "dot", "scatter"),
    # Flipped (WP-32): at(), blabel(), ciopts(), fitopts(), lineopts(),
    # mlabwidth(), filter() and link() -- named and inert -- left this
    # table: twoway refuses each on every type, r(198), and dash now does
    # (REFUSED; test/fixtures/noted_option_truth.json).
    # Flipped (WP-31 C3): ("20", "55", "kdensity") was wrong because twoway
    # refuses bands() on kdensity, r(198) "option bands() not allowed", and
    # dash now refuses it there (test_option_applicability.py).
    "bin": ("5", "9", "histogram"),
    "color": ("maroon", "navy", "scatter"),
    "density": ("density", "frequency", "histogram"),
    "falpha": ("30", "80", "area"),
    "fraction": ("fraction", "frequency", "histogram"),
    "frequency": ("frequency", "percent", "histogram"),
    "jitterseed": ("7", "99", "scatter"),
    "kernel": ("epan2", "gaussian", "kdensity"),
    "level": ("80", "99", "lfitci"),
    "mlcolor": ("navy", "maroon", "scatter"),
    # Flipped (WP-31 E2): mlpattern ("dash", "dot", "scatter") -- named
    # and inert -- left this table: twoway draws a marker's outline solid
    # whatever mlpattern() says, so dash takes it silently (NOT_IN_FILE).
    # WP-30 P1.14b: kept and named, not drawn (P2.8 marker back lines);
    # twoway accepts it on scatter (plan E9.7).
    # Flipped (WP-31 B5b): dstyle ("p3", "p5", "scatter") and dlstyle
    # ("p3", "p5", "scatter") -- named and inert -- were wrong because
    # twoway styles dot's rows of dots with them (dot_truth.json D08);
    # they are in LIVE_VALUES on dot.
    "bmlinestyle": ("p3", "p5", "scatter"),
    # Flipped (WP-47 basic:PT-5): dlalign ("inside", "outside", "dot") --
    # named and inert -- left this table: dlalign() is drawn, so it is no
    # longer pending; it is in LIVE_VALUES on dot.
    "mlwidth": ("thick", "vthin", "scatter"),
    "n": ("30", "70", "kdensity"),
    "nodraw": ("nodraw", "", "scatter"),
    "percent": ("percent", "frequency", "histogram"),
    "range": ("10 30", "12 28", "kdensity"),
    "scheme": ("economist", "s1mono", "scatter"),
    # Flipped (WP-32): outlines -- named and inert -- left this table:
    # dash draws it on contour as twoway does (test_noted_drawn.py
    # TestContourParts); _dash_contour_split reads it, so no syntax block
    # declares it.
    # Flipped (WP-29 P0.1): sort is honoured on line now -- twoway joins a
    # line in x order under it -- so the inert case is on scatter, where it
    # is still named and draws nothing.
    # Flipped (WP-32): scatter was wrong, because twoway draws a scatter's
    # marks in sort order and dash now does; on lfit sort changes nothing.
    "sort": ("sort", "", "lfit"),
    "start": ("8", "11", "histogram"),
    "width": ("2", "4", "histogram"),
    # Flipped (WP-31 D2): b1title .. t2title ("b1", "bA", "scatter") and
    # the rest -- named and inert -- were wrong because twoway draws the
    # eight edge titles (edge_title_truth.json); they are in LIVE_VALUES.
    # title2 ("T2", "TT") and subtitle2 ("S2", "SS") were wrong because
    # twoway refuses them, r(198), and dash now does (REFUSED).
    # Flipped (WP-31 D1): xmlabel, xmtick, tmlabel, tmtick, ymlabel and
    # ymtick left this table for LIVE_VALUES and ALIASES: minor ticks and
    # labels are drawn.
    # Flipped (WP-31 D5): fxsize ("50", "80"), fysize ("50", "80"), scale
    # ("1.5", "0.5"), xoverhangs and yoverhangs -- named and inert -- were
    # wrong because twoway draws them (sizing_truth.json); they are in
    # LIVE_VALUES.
    "xsize": ("3", "9", "scatter"),
    "xtick": ("5(5)40", "10(10)40", "scatter"),
    "ysize": ("2", "9", "scatter"),
    "ytick": ("5(5)40", "10(10)40", "scatter"),
}
# Flag-style options: `syntax' gives them their own name as the value, so
# two different values of the same key are the same flag. For these the only
# meaningful comparison is present against absent -- and a flag has no
# default value to be confused with, so that comparison has no trap.
FLAGS = {"colordiscrete", "coloruseplegend", "density", "fraction",
         # WP-31 C8b: the colorvar flags.
         "colorfillonly", "colorkeysrange", "colorkeysreverse",
         "colorallowmultiple",
         # WP-31 C4: the fit flags.
         "atobs", "nofit",
         "frequency", "horizontal", "nodraw", "percent", "sort", "vertical",
         # WP-22: twoway's advanced options, declared XOVERHANGs/YOVERHANGs.
         "xoverhangs", "yoverhangs",
         # WP-31 B4b: contour's band outlines, named.
         "outlines",
         # The seven statistical sub-options (WP-18): discrete on
         # histogram; stdp/stdf/stdr on lfitci and qfitci; mean, noweight,
         # adjust and logit on lowess.
         "discrete", "stdp", "stdf", "stdr", "mean", "noweight", "adjust",
         "logit",
         # WP-31 C5: kdensity's boundary, the area's nodropbase.
         "boundary", "nodropbase"}
#: Short forms dash.ado folds onto their target before the spec is written
#: (the t/b/l/r titles, bins(), bw(), mlg(), cv()/colv(), pbgc() and the
#: *2 axis abbreviations).  They never appear as a spec key, so neither
#: direction here can see them; test_alias_semantics.cscript pins them.
ALIASES = {"t", "b", "l", "r", "bins", "bw", "mlg", "cv", "colv", "pbgc",
           "xla2", "xsc2", "xti2", "yla2", "ysc2", "yti2",
           # sort(varlist).  Stata's -syntax- spells an option that may be
           # written bare or with an argument as a pair -- SORT SORT1() --
           # exactly as twoway_yxview_parse.class declares it; the argument
           # form is reported as sort() and never written to the spec
           # (WP-22, pinned in test_twoway_option_parity.cscript TP-06).
           "sort1",
           # cmissings() is twoway's other spelling of cmissing(), copied
           # onto it before the spec is written (WP-30 P1.8a).
           "cmissings",
           # recastas() and type() are twoway's other spellings of
           # recast(), resolved into it before the spec is written (WP-30
           # P1.8b; test_twoway_option_parity.cscript RC-05).
           "recastas", "type",
           # The time-axis options, folded at registration onto their x
           # twins (WP-30 P1.6; test_twoway_option_parity.cscript TA-01).
           "tlabel", "ttick", "tscale", "ttitle", "tline",
           # and their axis-2 forms, onto xlabel2() .. xtitle2() (part 2).
           "tlabel2", "ttick2", "tline2", "tscale2", "ttitle2",
           # tmlabel() and tmtick() fold onto xmlabel() and xmtick() the
           # same way, drawn since WP-31 D1 (test_minor_ticks.py).
           "tmlabel", "tmtick",
           # colorformissing() is twoway's spelling of colormissing(),
           # copied onto it before the spec is written (WP-31 C8b;
           # test_wp31_truth.cscript U17-03).
           "colorformissing",
           # TABLE2() is table's argument form, folded by _dash_table_fold
           # onto table before the spec is written (WP-31 H2t;
           # test_wp31_truth.cscript U48-1, U48-2).
           "table2"}
