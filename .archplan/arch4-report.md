# ARCH-4: one definition of what is recomputed after a move

> **Status (02dec2026): closed but for the maintainer's approval of the retirement list.**  Every rule the page recomputes after a move has one definition, the page's JavaScript, which the build calls through an engine (option B, from "Option B: the page's library is the one definition" on).  The sections before it record the first route, restricted Python translated to JavaScript (28 to 30nov2026); each is marked where option B replaced what it says.  No rule is held twice any more: "left by hand" and "stays by hand" in those sections describe that first route only.

Branch `architecture-consolidation`.  Tasks 1 and 2 (the function record, the twin registry, trial 4-T1) are in `.archplan/arch4-trial-4T1.md`.  This file tracks task 3, the families, and is finished at the package's close.

## Rulings (maintainer, 28nov2026)

> **Superseded by option B (01dec2026).**  Ruling 1's last clause, "functions that write models stay by hand", no longer holds: each such function was split into a rule the build calls and the code that writes the page's models (task 4, E3).  Ruling 2 stands.

1. Convert the families to single definitions, in this order: dates and date ticks; counting rules; a second small trial for number formats, then that family if it passes; fits; functions that write models stay by hand.
2. For the fit family, the fitted-line numbers may change in insignificant digits, so fits may take one definition.  Each changed record is to be listed in `.archplan/BASELINE-CHANGES.md`.

## How a converted rule is held

> **Superseded by option B (01dec2026).**  This is the first route.  A rule is now held once as the page's own JavaScript; the restricted Python definitions, their markers and the generated blocks are gone (task 5, E4), and the translator is on the retirement list.

- The rule is written once in `dash_render.py`, between `# BEGIN one definition <id>` and `# END one definition <id>`, in the restricted form of `scripts/py2js.py`.
- `scripts/gen_twins.py` writes its JavaScript into the script constant between `// BEGIN generated <id>` and `// END generated <id>`.  `test/test_twins_generated.py` fails if the two drift apart.
- The function record (`scripts/arch/jsvec.py`) replays every held vector on the new script before any is added (`add`), and the registry's single test holds the Python to the same vectors.

## Families

> **Superseded by option B (01dec2026).**  The table's "stay by hand" rows (the number formats' digit writers and parser, the fits on a whole column) were converted under option B: tasks 2 and 3, "Formats, values and dates" and "Counting, ticks, dates, grids, fits" below.

| Family | Definition | Functions in it | State | Commit |
|---|---|---|---|---|
| Dates: the calendar of a date | `dates.calendar` | 3 | done | `cd5b4535` |
| Dates: the date-tick model | `dates.ticks` | 17 | done | `cbae55f0` |
| Dates: what is left | | | see below | |
| Counting rules: Stata's percentile | `counts.percentile` | 1 | done | `618a5ae7` |
| Counting rules: the colour key's cuts and a value's bin | `counts.cuts` | 2 | done | `618a5ae7` |
| Counting rules: minor ticks between majors | `counts.minor` | 2 | done | `98ea4e7c` |
| Counting rules: the centres of a key's levels | `counts.key` | 1 | done | `98ea4e7c` |
| Counting rules: closed | | | see below | |
| Number formats: text helpers and the date writer | `formats.text` | 8 | done (the maintainer's choice (a), 28nov2026) | `5d84a896` |
| Number formats: digits, the f, g and e writers, parsing | | | stay by hand (see the trial) | |
| Fits: the t distribution behind a confidence band | `fits.tdist` | 5 | done | `5dff3819` |
| Fits: everything that works on a whole column | | | stays by hand (measured; see below) | |
| Small helpers: key, minor ticks, Stata's tick table, fit grids | `counts.key`, `counts.minor`, `fits.helpers` (extended or new) | 15 | done (maintainer, 30nov2026) | `d3cfaed3` |

### Dates: proof

| Check | Result |
|---|---|
| Held vectors of the old function names, replayed through the generated code before the old names were removed | all identical |
| Old tree against new tree, `_dash_tsnatscale_ticks` and `dash_tsnatscale`, 36,000 random ranges (six units, every size) | 0 differ in Python (value and type); 0 differ in the script |
| Python against the script, new tree, the same 36,000 ranges | 0 differ |
| The helpers (pair, civil days, weeks, months), 6,000 to 9,000 inputs each, old against new | 0 differ in both languages |
| `dates.calendar`, 5,589 inputs (trial), and against Python's `datetime` over Stata's whole range (test) | 0 differ |
| Output record, all 1,002 entries, both Bokeh versions, callback text masked | identical |
| Whole Python tier | passes (see section "Tests touched") |

One number changed inside Python and is not visible anywhere: `_dash_ts_cost` added its 18 terms with `sum()`, which since Python 3.12 is a compensated sum; the definition adds them in order, as the script always did.  The cost can differ in its last bit; no tick differs on any of the 36,000 ranges (the model already treats costs within 1e-12 as a tie).

### Dates: what changed in the code

- Python: 13 hand functions of the date-tick model (`_dash_ts_pair` ... `_dash_ts_daily`) and the body of `_dash_fmt_calendar` are replaced by 20 functions in the two definitions.  `_dash_tsnatscale_ticks` (the entry point, which reads text as numbers and writes `%.12g`) and `_dash_fmt_calendar` (a five-line wrapper) stay by hand.  The module no longer imports `datetime` at its top.
- Script: 17 hand functions of `_DASH_TSNATSCALE_JS` and `dash_fmt_calendar`'s 130 lines are replaced by the generated blocks.  `dash_g12`, `dash_ms_to_ts_unit`, `dash_ts_unit_to_ms`, `dash_tsnatscale` and `dash_ts_axis_ticks` stay by hand: they build text from digits, read objects by key, or catch errors, none of which the restricted form holds.
- Size: the date-tick script is 17,013 characters (16,988 by hand); the format writer 40,411 (40,722); the whole filter script 328,383 (328,669).

### Dates: what is left by hand, and why

> **Superseded by option B (01dec2026).**  Nothing in this section is held twice now.  `dash_g12`, `dash_ms_to_ts_unit`, `dash_ts_unit_to_ms`, `dash_tsnatscale` and `dash_ts_axis_ticks` are the page's alone; the Python names that remain call them through the engine (`_dash_tsnatscale_ticks` is gone; the build asks Stata through `_dash_js_stata`).

| Script function | Why it stays |
|---|---|
| `dash_date_units`, `dash_ts_unit_to_ms`, `dash_ms_to_ts_unit`, `dash_stata_number_of`, `dash_stata_value_of`, `dash_unix_ms_to_unit` | conversions between a Stata unit and milliseconds; their Python copies work on whole numpy columns, so the pair is a scalar against a vector, not two copies of one text |
| `dash_tc_from_tC`, `dash_tC_from_tc` | the same (numpy columns in Python) |
| `dash_g12`, `dash_fmt_date`, `dash_fmt_render_code`, `dash_fmt_tokenize_picture` | they build text; they wait for the number-format trial |
| `dash_tsnatscale`, `dash_ts_axis_ticks` | entry points: coercion, a table read by key, a try and catch |

### Counting rules: proof and what is left

> **Superseded by option B (01dec2026).**  The rows below that say "stays by hand" were converted: `dash_natscale` is the page's rule (`_dash_natscale_ticks` calls it), and `dash_invsym_keep` is the page's, in doubles (task 5a; the build's exact-fraction copy is gone).  The numpy column rules named here (weighted percentile, card moments, histogram bins, mband medians) are the page's too.

| Check | Result |
|---|---|
| Old tree against new, `_stata_percentile`, 40,000 inputs (n from 0 to 10,000) | 0 differ (value and type) |
| Old tree against new, `dash_pctl`, 12,000 inputs; and the script against Python | 0 differ |
| Old tree against new, `_dash_colorvar_cuts` and `_dash_colorvar_bins`, 3,700 cases | 0 differ |
| Old tree against new, `dash_cvar_relevel_bins` on stand-in models, the same 3,700 cases (labels and every row's bin) | 0 differ, no error |
| Output record, 1,002 entries, both Bokeh versions, callback text masked | identical |
| Whole Python tier; batch tier | 24,203 passed; 8,210 passed |

A rule is converted only where the Python does not get slower.  The restricted form is plain loops; numpy does the same work on a whole column many times faster.  So these stay as two copies under the registry's test, by design: the weighted percentile (`np.cumsum` and `np.searchsorted`), a card's moments, the histogram's bins and their members, the medians of `mband`.  The colour cuts were converted by keeping the column work (minimum and maximum) outside the definition: the definition takes the two numbers.

The rest of the family, looked at 28nov2026:

| Rule | Outcome |
|---|---|
| Minor ticks (`dash_minor_between`, the even-gap test of `dash_minor_rule`) | converted (`counts.minor`): old against new on 18,000 inputs, 0 differ in either language |
| The key's level centres (`dash_key_bin_centres`) | converted (`counts.key`): 8,000 inputs, 0 differ |
| The plain-number tick rule (`dash_natscale`, `_dash_natscale_ticks`) | stays by hand: it takes a base-10 logarithm and a power of ten and writes 15 significant digits, none of which the restricted form holds.  The pair was missing from the registry (the two names differ) and is now in it, bit for bit on its vectors |
| `dash_invsym_keep` | stays by hand: the Python copy works in exact fractions on purpose, the script in doubles |

The counting family is closed: six functions in four definitions.

## The number-format trial (28nov2026)

> **Superseded by option B (01dec2026).**  The trial's limit (the translator could not hold digit text and `Decimal`) does not apply to the engine route: all fifteen format functions, the `f`, `g` and `e` writers and the parser among them, are the page's alone (task 2, "Formats, values and dates" below).

Question: can rules that build and read text have one definition?  The module `scripts.arch.trial4t1.run_fmt` prints the figures.

**The translator** now holds text: `len(s)`, `s[i]`, `s[a:b]`, `s + t`, comparison, `s.startswith(t, i)`, `s.find(t)` and `"c" * n`.  It still refuses to write a number as text (`str()`, `format()`, f-strings): Python and JavaScript spell numbers differently (`1e+21` and `1e21`, `3.0` and `3`).

**Part 1, the text layer: passes.**  Four functions of the writer, each run four ways on the same inputs.

| Function | Inputs | Generated script = today's script | One Python = generated script | One Python = today's Python |
|---|---|---|---|---|
| thousands separators (`dash_fmt_group_thousands`) | 3,008 | all | all | all |
| period and comma exchanged (`dash_fmt_swap_decimal_comma`) | 3,007 | all | all | all |
| decimals of an `e` format (`dash_fmt_sci_decimals`) | 1,920 | all | all | all |
| a date picture into its codes (`dash_fmt_tokenize_picture`) | 4,011 | all | all | all |

**Part 2, the digits: correct, and far too slow in Python.**  Every numeric format starts from the exact decimal digits of a double.  Today's Python gets them from `decimal.Decimal`, which is C code; today's script from `BigInt`.  The restricted form has neither, only whole numbers below 2^53 and lists, so the digits have to be worked out one decimal digit at a time (`digits_r.py`).  That gives the right digits on all 2,014 values tried, and takes 177 microseconds a value in Python against 0.5 for Decimal: about 350 times slower.  Today's whole Python writer takes 3 to 6 microseconds a value.  A table column of 100,000 formatted values would go from about half a second to about 18 seconds.

**What this means for the format functions.**

| Part of the writer | Functions | Can it have one definition? |
|---|---|---|
| The digits: exact expansion, rounding on the digits | 4 in the script; `Decimal` in Python | No.  Each language keeps its own fast route.  They are small (about 90 lines of script) |
| Pure text and count helpers: separators, comma swap, `e` decimals, picture tokens, picture width, digit count | about 8 | Yes, as trialled, with no other change |
| The `f`, `g` and `e` writers and the number entry point (`dash_fmt_f_text`, `dash_fmt_g_text`, `dash_fmt_g_text_explicit`, `dash_fmt_sci_text`, `dash_fmt_number`, about 230 lines of script) | 7 | Only after a rewrite.  Today the Python copies pass `Decimal` values between them and the script copies pass digit text, so they are not two copies of one text.  One definition would have both languages pass digit text: the Python writers are rewritten from Decimal arithmetic to text, the two digit routines stay by hand underneath |
| The date writer above the calendar (`dash_fmt_date`, `dash_fmt_render_code`) | 2 | Mostly: they pad whole numbers to a width, which needs one more helper in both languages (a whole number as text) |
| Parsing a format (`dash_fmt_parse`), the hex and byte dumps, the entry points | about 8 | No: regular expressions, bit views, coercion |

**The choice for the maintainer.**  (a) Convert the helpers and the date writer only: about 10 functions, no rewrite, low risk.  (b) Also rewrite the `f`, `g` and `e` writers onto digit text: about 7 more functions and the largest single piece of duplicated logic in the writer, but it re-does the most carefully measured code in the package (every display is tested against Stata's own output), so it needs the full format fixtures and an old-against-new run over millions of values.  (c) Leave the format family as it is: its pairs already agree bit for bit under the registry's test.

### Number formats: what was converted (choice (a))

The maintainer chose (a) on 28nov2026: the helpers and the date writer, no rewrite of the `f`, `g` and `e` writers.

`formats.text` holds eight functions: thousands separators, the period and comma exchange, an `e` format's decimals, a date picture into its codes, a picture's width, a whole number padded with zeros, the text of one picture code, and a date written in its picture.  Five hand functions are gone from each language (`group_thousands`, `swap_decimal_comma`, `sci_decimals`, `tokenize_picture`, `render_code`); `dash_fmt_date` and `dash_fmt_picture_width` keep only their first lines (which picture, and what to write for a value that is no date).  The translator gained one helper, `itext(n)`, a whole number below 2^53 as text, which both languages spell alike, and `lower()`.

| Check | Result |
|---|---|
| The held vectors of the five removed functions, replayed under the new names | all identical |
| Old tree against new, the whole writer (`_dash_fmt`, `dash_fmt`), 30,492 inputs: every picture code under every date kind, left and right, in and out of range; 23 number formats with period and comma | 0 differ in Python; 0 differ in the script |
| Python against the script, new tree, the same 30,492 | 0 differ |
| Output record, 1,002 entries, both Bokeh versions, callback text masked | identical |
| Whole Python tier; batch tier | 24,284 passed and one failure, a speed test of lowess that passes alone (the machine's load average was 35); 8,210 passed |

### Fits (29nov2026)

> **Superseded by option B (01dec2026).**  The column-based fits this section leaves by hand for speed (least squares, fp, lowess, lpoly, kernels, surfaces) and `dash_invnormal` are the page's alone now (tasks 2 to 5a); their speed on large data is under "For the speed task" and "Conversions" below.

**What plain loops cost.**  The restricted form is loops; numpy does a regression on a whole column in compiled code.  Measured on the regression itself (`_dash_wls` against the trial's loop version of the same arithmetic):

| Rows | numpy | plain loops | Slower by |
|---|---|---|---|
| 1,000 | 0.0002 s | 0.003 s | 14 times |
| 10,000 | 0.0009 s | 0.029 s | 34 times |
| 100,000 | 0.006 s | 0.29 s | 50 times |

So, by the rule this package adopted for the counting rules (a rule is converted only where the Python does not get slower), every fit whose Python works on columns or matrices stays as two copies under the registry's test: the regression and its band (`wls`, `fitci_se`, `qfit_design`), the fractional polynomials, `lowess`, `lpoly` and its bandwidth, the kernels, the median bands, the spline and Shepard surfaces.  That is 25 or so of the family's 30 pairs.  The maintainer's ruling that last digits may change removed the other obstacle, the two languages' different methods; it does not remove this one.

**What was converted: `fits.tdist`.**  The five scalar functions behind a band's t quantile: the logarithm of the gamma function, the incomplete beta function and its continued fraction, the t distribution's CDF and its quantile.  They use `exp`, `log`, `log1p` and `sin`, whose last bits each language's library decides, so the translator takes them only for a definition that asks (`libm`); such a definition's two languages agree closely, not bit for bit, and its registry pairs state a bound.

| Check | Result |
|---|---|
| The held vectors of the four removed script functions, under the new names; and of `dash_t_ppf` | all identical |
| Old tree against new, `dash_t_ppf`, 7,449 inputs | 0 differ: the script gives what it gave |
| Old tree against new, `_t_ppf`, the same inputs | 2,390 differ in their last digits, the largest relative difference 1.5e-10 (the ruling of 28nov2026) |
| Python against the script | agree to 1.6e-12 (to 1.5e-10 before) |
| Against closed forms neither copy uses: the Cauchy and two-degree CDF and quantile, the beta function's identities, `math.lgamma` | within the tests' bounds (1e-10 to 1e-13) |
| Output record, 1,002 entries, both Bokeh versions, callback text masked | 1 entry differs, in the 15th digit of an axis range: `.archplan/BASELINE-CHANGES.md` row 2 |
| Whole Python tier; batch tier | 24,305 passed and two failures of time-bounded tests under a load average of 35, each passing alone; 8,210 passed |

`dash_invnormal` stays by hand: Python takes the normal quantile from the standard library's exact routine, the script from a bisection.

### Small helpers (30nov2026)

> **Superseded by option B (01dec2026).**  The two helpers this section leaves by hand, `dash_key_levels_layout` and `dash_ts_axis_ticks`, are the page's alone (task 2 and task 5a).

The maintainer asked for the small helpers to be converted.  Thirteen pairs now call one definition; two script functions whose callers already passed the definition's own arguments are gone (`dash_contour_fill_levels`, `dash_mband_default_bands`).

| Pair | Definition | What each copy keeps |
|---|---|---|
| `dash_key_ends`, `dash_key_range`, `dash_key_bin_centres`, `dash_key_cell_data`, `dash_key_bins_layout`, `dash_cvar_ticks` | counts.key | how each language reads its arguments and writes its result (a tuple or a list, a dict or an object) |
| `dash_key_ticks_plain` / `_dash_key_ticks` | counts.key | the Python also places a date's ticks at its milliseconds and writes zlabel()'s own labels; the page's key has neither |
| `dash_minor_rule`, `dash_minor_between` | counts.minor | argument reading |
| `dash_stata_pick` | counts.minor | the Python's table rows carry #n and are picked by it first |
| `dash_contour_cuts` | fits.helpers | the Python reads the rule from the options; for levels() over no finite z it falls back to the z axis's ticks, which the page never asks for |
| `dash_lpoly_grid_n` / `GlyphMapper._lpoly_grid_plan` | fits.helpers | the Python reads n() and the dataset's _N |
| `_dash_contour_fill_levels`, `_mband_default_bands` | fits.helpers | the Python keeps its name for its callers; the script's copy is gone |

One deliberate difference is now written down instead of hidden in two copies: a key's and a contour's count ticks are Stata's own when Python asks Stata as it builds the page, the natscale model on the page, which cannot ask Stata (`_dash_count_ticks`, `dash_count_ticks`; a new one-line pair in the registry).

Two helpers stay by hand: `dash_key_levels_layout` keys zlabel()'s labels by the text of a number (`5000.0`), which the two languages spell differently for large values, and `dash_ts_axis_ticks`, whose Python works on date columns and asks Stata.

| Check | Result |
|---|---|
| The held vectors of every changed function | all identical |
| Old tree against new, 13 helpers, 3,000 inputs each, in Python and in the script (39,000 comparisons, NaN, duplicates and signed zeros included) | 0 differ |
| Degenerate inputs: 150 contour cases (levels() with and without zlabel(), no finite z), missing key ends in both languages | 0 differ, after two wrappers were corrected to keep the old answers |
| Output record, 1,002 entries, both Bokeh versions, callback text masked | identical |
| Whole Python tier; batch tier | 24,398 passed; 8,210 passed after one batch test was pointed at the generated band count |
| `make test-all` at `d3cfaed3` | pytest 24,398 passed, notebook 148 passed, cert PASS; 318 s (pytest 185 s, then cert 133 s with the notebook beside it), over the five-minute target while other builds held the machine's load average at 86 over 15 minutes |
| Release tier at `d3cfaed3`, run twice | 471 passed, 2 skipped (no examples built; no skimage), 1 failed: `test_carry_cols.py::TestArrays::test_build_is_faster_than_lists`, a timing test (15 ms against 14 ms) under that load; alone it passes 3 of 3 |

Blast radius: GitNexus rated `_dash_key_ticks` CRITICAL (42 symbols upstream) and `_dash_minor_rule` HIGH (9); the comparison above was sized for that.

## What is left: trial 4-T2 (30nov2026)

> **Superseded by option B (01dec2026).**  The 98 pairs this section counts were the reason for option B; all are converted ("Measures": pairs still written twice by hand, 0).

The 98 pairs still written by hand, why the build needs the drawn values, and three ways to consolidate them, measured: `.archplan/arch4-trial-4T2.md`.

Trial 4-T3 ran option B, the page's library in an engine inside Python and inside Stata (mini-racer, approved by the maintainer 30nov2026): `.archplan/arch4-trial-4T3.md`.

## Option B: the page's library is the one definition (from 01dec2026)

The maintainer chose option B on 01dec2026; the plan is `.archplan/PLAN.md`, "ARCH-4, option B".

### The engine (task 1)

mini-racer 0.14.1 was installed from the wheel downloaded for trial 4-T3 (pip's `--no-index`, from that folder): into Anaconda's Python 3.13 (Stata's; `.venv-notebook` reads its packages) and the package manager's 3.14 (with `--break-system-packages`, as bokeh and numpy are installed there).  Nothing new was downloaded.

`dash_render.py` gains the section "The page's library in the build": the reader of JavaScript text that cuts the library from the page's script blocks (moved from `scripts/arch/jsvec.py`, which now calls it), the engine's glue, the codec and the calls `_dash_js`, `_dash_js_map` (a column in one call) and `_dash_js_memo` (a call with numbers and texts only, remembered for the process).  Unit tests: `test/test_js_engine.py`.

Measured while building it:
- A call costs 0.085 to 0.10 ms: mini-racer runs V8 on its own thread, and the public `eval` with the arguments written into the line is one crossing; calling a function object costs several (0.13 to 0.14 ms).  Python's own format call costs 3 microseconds, so a column is formatted in one call (`_dash_fmt_texts`, `_dash_stata_values_of`, `_dash_stata_date_texts`), never value by value.
- Under Python 3.13 a process that used the engine waited for ever at exit: mini-racer's clean-up ran after Python had frozen its thread.  The engine is closed by an `atexit` handler; `test_js_engine.py` runs a fresh process to hold it.
- mini-racer's first import raises a DeprecationWarning under Python 3.14 (its ctypes structures); the engine imports it with that warning silenced, so no build's notes change.
- The generated server app carries the engine and the library's text, compressed (about 95 KB): it imports nothing from the package.

### Formats, values and dates (task 2, first part)

The Python copy of the Stata format writer is gone: `_dash_fmt`, `_dash_fmt_text`, `_dash_fmt_parse`, `_dash_fmt_kind`, `_dash_fmt_refusal`, `_dash_fmt_dump_writes`, `_dash_stata_value_of`, `_dash_stata_number_of` and `_dash_unix_ms_to_unit` call the page's functions; fifteen Python functions with no caller left are deleted (the f, g and e writers, the date writer, the dump writer, the business-calendar day, the float32 text, the rounding helper), and `_dash_civil_from_days`.  The generated blocks formats.text and dates.calendar lost their last Python caller and are retired: their restricted Python is deleted and their JavaScript is now the page's own text.  The per-row callers (marker labels, `mlabformat()` columns, value-code text, the data table, dropdown labels) send a column in one call.

Proof: each converted function against the old Python on the real calls of the 1,002 record entries, types held (an int is not a float): identical.  The page digests that hold script text changed by the dropped generated-block markers alone (the old script constants spliced in give the old digests).  The record (L2, callback code masked) is identical under both Bokeh versions; the function vectors (L3) replay unchanged.

### Counting, ticks, dates, grids, fits (task 2, continued; to 01dec2026)

| Commit | What calls the page's own functions now |
|---|---|
| `b7c6e0a9` | twelve fit helpers: lowess, the fp prepare and design, the qfit design, the natural spline, invsym's kept columns, lpoly's kept columns and weights, invnormal, line breaks, fill vertices, contour points |
| `e94e611d` | the axis tick rule (`dash_axis_ticks`, `dash_count_ticks`), with Stata's own ticks answered during the build through a hook the page never runs |
| `eb202727`, `6ee606cd` | a date column's Stata units, period numbers and %tC; date positions and the data loader's period starts |
| `a43071f5` | the fit grids (`_fit_grid`, `_fp_grid`, the weighted fp plot grid) |
| `a2861633` | least squares, the band's standard error and the fp search (`_dash_wls`, `_dash_fitci_se`, `GlyphMapper._fp_fit`); `_fp_screen` and `_fp_prepare` deleted |
| `af3817ce` | the cross medians of mband and mspline |
| `5eb64ceb` | batch 1: lpoly's fit and band, the KPI statistic, rarea's stairs, the bar half-ends, the key levels' layout, the dot positions |
| `964ecb60` | batch 2: the contour surface (thin-plate spline and Shepard) |
| `5dbbc8f7` | batch 3a, on stand-ins for the page's objects: the axis bounds, the grid's nogextend, the reference lines' ends, the empty minmax labels, the median-band sample, the bar span, the weighted marker sizes |
| `7d534965` | batch 3b: the contour-line legend, rarea's one-bound rows; two registry pairs found to be no twins |
| `82f6e855` | batch 3c: dot's rows, the cmissing(n) band split, the default bases |
| `ee62b723` | batch 4: the axis hull; the served colour keys' relevel (thirteen pairs) through `_dash_js_on_models`, which runs a page function on the build's Bokeh models |
| E4 | the six generated blocks are the page's own JavaScript; their 27 Python definitions are gone and the thirteen wrapper names call the page (`BASELINE-CHANGES.md` row 9: one log key's axis start moved 1.0e-15) |

Proof, each time: old against new on the record's real calls and on generated edge cases, types held; the output record under both Bokeh versions (callback text masked), every change measured against BR-B2 (`BASELINE-CHANGES.md` rows 4 to 8).  From batch 3 on the page's function runs unchanged on stand-ins, so its own record (L3) holds by construction, and the output record decides: batches 3a to 4 left all 1,002 entries identical under both Bokeh versions.

### How a Python name runs the page's rule on the build's objects (batches 3 and 4)

A page function that sets properties on the page's objects runs in the engine on stand-ins: a `DashStandIn` holds the properties the function reads, the function sets them by assignment or `setv`, and the build copies back what it set.  A stand-in is one object to the page however often a call passes it and comes back as itself, so a function that reorders a figure's renderers or a legend's items hands back the build's own objects.  `_dash_js_on_models` makes the stand-ins from the build's Bokeh models (the properties in `_DASH_STANDIN_PROPS`) and writes back only what changed, in the model's own types: a label keeps the key the model held, labels go in their positions' order (a JavaScript object puts whole-number keys first), bounds go as a pair, data the page wrote anew goes as lists with whole numbers kept whole, and a column the page passed on unchanged stays the model's own object.  Those last rules were set by the record: before them, eight served colour moves differed from the old Python in a label map's order and in lists against arrays, with the same values.

### Bugs the comparison found (fixed in commits of their own)

| BUGS.md entry | Copy at fault | Commit |
|---|---|---|
| The page's dash_cvar_to_ms placed a %td or %tc value outside Stata's dates on the axis | page | `0a3a7961` |
| The page's least squares kept every column of a nearly collinear design and solved the normal equations, off Stata's df and band (and its fp search ranked pairs by a full-rank rss) | page | `5cdb7e4e` |
| The lowess cost test timed the page's library starting when it ran first in its process | test | `3ba0d813` |
| The Python's bar half-ends cut a period bar's half at Stata's first and last periods | Python | `7d722d26` |
| A weighted KPI's skewness and kurtosis over one row read 1 or -1 | Python | `4844095a` |

Also fixed in the engine itself: its library left out the tables the page parses from JSON (lpoly's kernel supports and rule-of-thumb constants), `b9367ad6`.

### Numbers past BR-B2 on badly conditioned data (ruled 01dec2026)

The maintainer allowed the contour surface's change on 01dec2026 (`BASELINE-CHANGES.md` row 8, with image pairs).  The lpoly entry is the weighted degree-3 lpolyci BR-B2 already names; the KPI case is on generated data, and no recorded page changed.

Three families give numbers that differ from the old Python by more than BR-B2's 1e-9 where the problem is badly conditioned.  Both answers are equally accurate there: the difference is the order the page's arithmetic is done in (JavaScript loops, QR, a Jacobi SVD) against numpy's (LAPACK, pairwise sums).

| Family | Largest change | Where |
|---|---|---|
| The contour surface (`_dash_tps_fit`) | 3.3e-8 of the scale in first draws, 2.9e-7 in the served state after a move | record entries with contour |
| lpoly's local fit | 2.2e-9 of the fit's range | one record entry: gaussian, degree 3, 10 rows, aweights |
| KPI skewness | 2.6e-7 of the value | generated data whose mean is a million times its spread; no recorded page |

The lpoly band's larger relative differences (up to 0.8) are round-off against round-off: in those windows both copies' standard error is itself rounding noise (largest 7.7e-15 and 4.1e-6).  On the band's real values the copies agree to 7.7e-14.

## For the speed task (TR-B5)

- The engine starts once per process, at the first rule a build runs: about 0.23 s, of which 0.19 s builds the library's text from the page's script blocks (measured 01dec2026; the cold first lowess call on 6,000 rows took 0.326 s, the rule itself 0.09 s).  In a Stata session the first `dash` command that draws a computed layer pays it.  The served app already carries the text built once (`_DASH_JS_LIBRARY_Z`); the package could do the same.
- Timed alone (median of five), the page's rules have not been slower than the Python they replaced where measured: lowess 0.091 s against numpy's 0.141 s on 6,000 rows and equal on 10,000.
- Two are slower: the contour surface's thin-plate solve at 1,000 points takes 5.65 s in the page against numpy's 0.10 s, and dot's positions over 7.5 million dots 0.83 s against 0.05 s.
- A served colour move now sends each plan's models to the engine and back (the colour rows, the level lines' sources, the key's items); not yet timed on large data.
- `_stata_percentile` hands the whole sorted column to the page (E4): the kernel bandwidth's two percentiles take 0.24 s on 1,000,000 rows and 2.3 s on 7,500,000, where Python indexed two values.  The cost is the column's crossing (base64 doubles, then a JavaScript array), not the rule; `_stata_weighted_percentile` already paid it.  Candidates: one call for both percentiles, or a typed array the engine does not copy.
- Done (`5bc833f6`): a call's arguments are written into the engine's line as an array literal, read once, where a JSON string of them was read twice.  One call with 7,500,000 doubles cost 0.94 s (0.09 s base64, 0.33 s encoding the text twice in Python, 0.51 s in the engine, of which the rule took 0.16 s); the two percentiles now take 1.38 s together (2.32 s before), and 0.16 s on 1,000,000 values (0.24 s).  What is left of a large column's cost is the base64 text and the engine's copy of it into a JavaScript array.

### 01dec2026: large data and Stata sessions after the fixes

The maintainer asked (01dec2026) that the work not be called complete until graphs are produced to the standard they were before option B.  Measured on 100,000 generated rows of auto's variables, 50 record specs, the tree before option B (`7bc17f9d`) and the branch timed one after the other:

| Build | Before option B | Morning of 01dec2026 | After the fixes |
|---|---|---|---|
| All 50 together | 56.3 s | 89.3 s | 49.4 s |
| lowess, noweight logit adjust | 9.71 s | 27.19 s | 0.40 s |
| lowess (tricube) | 26.16 s | 25.58 s | 24.09 s |
| contour, contourline, contour ccuts | 0.56-0.58 s | 5.49-5.70 s | 1.24-1.36 s |
| dot | 0.68 s | 1.65 s | 1.05 s |
| qfit, qfitci | 0.32 s | 0.69-0.73 s | 0.56-0.64 s |
| fpfit, fpfitci | 0.32-0.34 s | 0.60-0.64 s | 0.59-0.60 s |
| lfitci | 0.36 s | 0.47 s | 0.54 s |
| Median of the 50 ratios | | | 1.03 |

The fixes, each with its BUGS.md entry: a result's numeric rows cross back as one block and its large arrays as the engine's own buffers (`22106a14`); dot's ids by numpy (`1055261c`); the thin-plate solve without the eigenvectors (`55b236d3`, then `dash_symsolve`, `1e1b357d`, the maintainer's choice); lowess under noweight with sliding double-double sums (`e59710ed`, the maintainer's ruling); one engine for every build of a Stata session (`5743342a`: each build runs in a new `__main__`, and a `dash scatter` took 0.40-0.57 s against 0.106 s before option B; now 0.106-0.119 s).  The certification tier fell from 163 s to 116 s with that last fix.

Still slower than before option B: the contour family (about 0.7 s more, the solve itself, in JavaScript against LAPACK), the least-squares fits and their bands (0.2-0.3 s more: `dash_wls` takes 0.14 s on 100,000 rows of three columns, its rows held as arrays), dot (0.37 s more: its rows cross back as three columns of two million values).  The least-squares fits are within BR-B5's twice (qfit at its edge, 2.02).  What would close more: the typed-array rewrites this task names (`dash_wls`, `dash_fp_fit`, `dash_lpoly_se`), bit for bit; for the contour, nothing short of numpy at build.

The gate: 318 s before option B (30nov2026, pytest 178 s, cert 133 s); 358 s on the morning of 01dec2026; 341 s after the fixes under a load average of 39 to 62 from another project's test binary (pytest 219 s of which worker time grew in every file by about the same factor, cert 116 s).  Test files that swept a page rule one value a crossing were batched (`c44a367e`: 90 s of worker time to 7 s).

## Task 5a: completeness (01dec2026)

The registry pairs a page function with Python by name, so a copy under another name was never seen.  Read through, both ways: the 102 page functions with no registered partner, each against dash_render.py (groups A axis/dates/formats, B fits/contour/maths, C page plumbing); and the 31 Python functions the page's comments name, none of which calls the page (group D).  Line-by-line tables: the session's scratch `c5a/result_{A,B,C,D}.md`.  Of the 102: 27 have a Python copy, whole (22) or in part (5); 14 re-implement a library routine the Python side takes from its library; 28 the build reaches through the engine already; 33 are page-only, two of them dead code (`dash_solve`, `dash_fp_rss`).  Of the 31 Python functions: 15 copies, 9 partial, 6 only exchange a format with the page, 1 a wrapper.

### Rules held twice, one row a rule

| Rule | Build (Python) | Page | First draw | Work over every row |
|---|---|---|---|---|
| Least squares for lfit | `map_lfit` (`np.polyfit`, `np.average`) | `dash_wls` | yes | yes |
| Histogram grid, bar count, counts | `_histogram_grid`, `_stata_bin_count`, `_histogram_counts` | the callback's rebin block (no named function), `dash_bin_members` | yes | yes |
| Kernel density bandwidth | `_stata_kde_bandwidth` | the callback's `DASH_KDE_RULE` block | yes | yes |
| The eight kernels | `_KERNELS` (with `_kde_curve`) | `dash_kernel` | yes | yes |
| A layer's kept rows and weights | `_layer_weights`, `_masked` | `dash_fit_rows`, the histogram/kdensity row loop | yes | yes |
| connect()/cmissing() lines | `_dash_join_vertices`, `_dash_join_glyph` (columns) | `dash_join_rebuild` | yes | yes |
| area/rarea fills, columns | `_dash_fill_rebuild` | `dash_fill_rebuild_kept` | yes | yes |
| cmissing(n) gap points | `_cmiss_gap_x` | `dash_lw_gap_x`, `dash_fp_gap_x` | yes | yes |
| An axis's extent | `_dash_layer_extent` | `dash_axis_extent` | yes | yes |
| Contour's kept z range | `_dash_contour_zrange_of` | `dash_contour_kept_zrange` | yes | yes |
| Weighted markers' drawn rows | `_weight_markers` (part) | `dash_rescale_wsizes` | yes | yes |
| Axis finishing chain (tick input, hull, padding, empty forms, by() sharing) | `_dash_finish_count_ticks`, `_dash_hull_ranges`, `_dash_common_count_ticks`, `_dash_empty_range`, `_dash_empty_ticks` | `dash_axis_compute`, `dash_axis_finish` | yes | no |
| Axis helpers | `_dash_margin_pair`, `_dash_padded_range`, `_dash_entry_count_ticks`, `_dash_place_count_ticks` | `dash_axis_margin_pair`, `dash_axis_pad`, `dash_axis_ticks_of`, `dash_axis_place`, `dash_axis_every` | yes | no |
| Minor ##N placement | `_dash_finish_minor_ticks`, `_dash_minor_dated` | `dash_minor_place` | yes | no |
| Period starts, days from a date | `_dash_period_start_days`, `_dash_days_from_civil` | `dash_axis_period_start`, `dash_r_days_from_civil` | yes | no |
| KPI card text and markup | `_dash_format_kpi_value`, `_dash_kpi_card_html` | `dash_apply_kpis` | yes | no |
| Colour key labels | `_dash_colorvar_bins` (Python `%g`) | `dash_cvar_relevel_bins` (`dash_cvar_pyg`) | yes | no |
| Stepped key bar | `_dash_cvar_bar_palette` | `dash_cvar_step_bar` | yes | no |
| The band's t | `_dash_ci_t` | inline in the fit branches | yes | no |
| Smaller pieces | `_ci_band_glyphs` (outline), `_drop_off_dates`/`_on_axis` (drop), `_dash_save_filename` (stem) | the fit band block, `dash_fit_write`, `dash_composite_save` | yes | no |
| lpoly's rule-of-thumb bandwidth | `_lpoly_rot_detail` (exact fractions, Stata's round-off) | `dash_lpoly_rot` (floating point; NaN on an exact fit, so the build's stands) | yes | yes; differ by design |
| Contour lines and bands | contourpy, through Bokeh | the page's cutter (`dash_contour_segments` .. `bands`) | yes | yes; a library against its re-implementation |
| Served app only (suspended) | `_dash_frame_filter_mask`, `_dash_dropdown_mask`, `_dash_panel_visibility`, `_dash_by_first_zranges`, `_dash_contour_bar_follow` | `dash_filter_mask`, `dash_panels_visibility`, `dash_contour_zfirst`, the contour key update | no | mixed |

The page also holds three rules twice itself: a date's axis position (`dash_axis_value_of` and `dash_cvar_to_ms`), a time in a date unit (`dash_ms_to_ts_unit` and `dash_unix_ms_to_unit`), days from a date (`dash_r_days_from_civil`, `dash_fmt_days_from_ymd`, an inline copy).  Six Python functions only exchange a format with the page (no rule): `_dash_contour_cut_rule`, `_dash_contour_interp`, `_dash_fill_join`, `_dash_kde_omit_keep`, `_effective_kpi_fmt`, `_tag_recast`.

### Bugs the read-through found (to fix before any conversion)

- The colour key's labels after a filter move: the page's `%g` (`dash_cvar_pyg`) differs from Python's, which wrote them first: 999999.5 is "1000000" on the page and "1e+06" in Python; 9.9999995e-05 is a malformed "10e-05"; 123456.5 rounds half up to "123457", where Python's half-even gives "123456" (run in the engine and in Python).
- The composite export shows a multi filter's selected label HTML-escaped: `_dash_multi_label` escapes it for Choices.js, and `dash_widget_value_text` passes it on as text ("A & B" would read "A &amp; B"; from the code, not yet run in a browser).
- A weighted histogram's bars list rows with a missing or non-positive weight on the first draw (`map_histogram` reads x alone through `_masked_rows`), so a box or lasso selects rows twoway does not count until the first filter move; the page's `dash_hist_bin_rows` drops them (from the code).
- Suspected, not shown: an xtick(#N) axis marked `hold` gets its every-ticks placed by the page's `dash_axis_every`, which `_dash_place_count_ticks` skips.

### Conversions (01dec2026)

Every rule the read-through found held twice is now one definition, the page's, which the build calls in the engine; the maintainer chose every copy (01dec2026).  Agents converted them in two rounds, each in a worktree of its own; each diff was merged with the output record, the page functions' record and the page digests checked, a commit a rule family:

| Rule | Commit |
|---|---|
| An axis's margin pair, padded range, a log date axis's ticks, the #N join and an axis's extent | `6b74433c`, `e774a1f0` |
| The ##N minor labels' text and positions | `8869f52b`, `26703002` |
| Five of the axis finishing rules, then the finishing flow itself (`dash_axis_group`) | `c4d07e1b`, `0e6c71fb` |
| Contour's z range and first panel | `71d0baf2` |
| The KPI card's text, markup and kept values | `30ab89c7` |
| The colour key's labels | `437a3bad` |
| The band's t, the stepped key bar, the CI outline, the off-axis test, the save stem, a literal's period start; the page's own three date duplicates | `c886e95d` |
| The civil calendar and the save stem, each written once in the page | `f9f6dc83` |
| A layer's kept rows, gap points and weighted rows | `86b4c22b` |
| Lines' and fills' column rebuilds, rarea's stairs | `7ba5f5e4` |
| lfit, the histogram's grid and counts, the kernel density and the fit grids | `dcdfcdae` |
| lpoly's rule-of-thumb bandwidth, exact on the page | `8c01e14d` |
| Contour's lines and bands from the page's cutter | `97a42352`, `6726d2ea` |
| The served app's filter mask, panel visibility and contour key | `0173febe` |

Speed work the conversions needed: the engine's columns cross in its own buffer (`b4a1c446`: 0.43 ms for 100,000 doubles where base64 text took 5.3 ms); the page's least squares in small one-loop functions (`ee343717`: lfit within 6% of its time before its conversion, the other fits faster than then); the page's contour cutter 12 to 20 times faster (`97a42352`).

Bugs found on the way, each fixed in its own commit with its BUGS.md entry and a test: a one-value period axis outside pandas' years (`6b74433c`); contour's z range after a move (`71d0baf2`); a KPI date statistic under set dp comma (`30ab89c7`); a %td time of day on 31dec9999 (`819b4953`); the ##N labels after a move, format() and valuelabel (`8869f52b`); a discrete histogram with width(1e-310) (`73581fc1`); a histogram's count on a bar's edge (`018d7bde`); kdensity's bandwidth in Stata's own arithmetic, measured on 1,500 datasets (`3cb59af8`); an axis's xmtick(#N) positions on a re-finish (`c67c17d9`); a rarea's stair at x = 0 (`c3f9613e`); and a regression of this work, a function missing everywhere writing "drew nothing" (`93cfdefd`).  Two of the engine and the record: large columns crossed as text (`b4a1c446`); the record's mask left a transform's script as data (`2b71fb14`).  One left open: the suspended served app's contour key after a move ignores a graph zlabel().

The record: both model baselines re-taken at `7ba5f5e4` (BASELINE-CHANGES.md section 11).  141 entries' drawn numbers moved, each family measured at its commit: lpoly's two round-off bands 1.37e-8 of their scale (accepted), every other change 7.2e-14 or less, contour's polygons a new layout drawn to the same pixels; 43 entries move only through the record's mask.

Speed against the tree before option B (`7bc17f9d`), 50 builds on 100,000 rows, medians of three: 49.0 s against 56.5 s.  Still slower than then: contour (about 2.4 times; the thin-plate solve in JavaScript, the maintainer's choice of 01dec2026), dot (1.5), fpfit and fpfitci (1.4), lpolyci (1.3), qfit (1.2).

Tests after the conversions (01dec2026), none failing in what dash draws:
- make test-all at `aac2f059`: notebook tier 148 passed, cert PASS, Python 24,245 passed and 10 failed, all stale tests (the bandwidth fixture had no generator or `_meta`, two tests sliced the KPI callback's old body, five counts of added tests); fixed in `28892f82`.
- Batch tier: 8,231 passed and 3 failed (a by() text check tripped by a comment naming a Python caller; the open served entry ungraded); fixed in `310242b5`.
- The whole suite with the served tests on (`DASH_SERVED_TESTS=1`, 12 processes, 13 min 21 s): 30,301 passed and 2 failed.  The test-integrity reader missed a served file's module-level test reuses (BUGS.md, fixed in `16f8fc39`); `test_legend_order.py`'s 100,000-token parse timing failed under the load and passes alone.

Speed after task 6's remainder (`0856d16b`, the same measure): lpolyci 0.66 s against 0.67 s before option B (0.93 s before the change); fpfit and fpfitci 0.46 s against 0.34 s (0.50 s); qfit 0.40 s against 0.36 s (0.43 s), qfitci 0.36 s against 0.32 s; dot 0.89 s against 0.68 s (1.04 s); lpoly 0.48 s against 0.41 s; mspline 0.38 s against 0.35 s; mband, rpspike, scatter and lfitci within 8%.  Every result bit for bit as before (BASELINE-CHANGES.md section 12).  What is left of the difference is the engine's own cost on a rule's first call: it runs on one thread (`--single-threaded`, so that a build never leaves a compiler thread behind), and its compiler shares that thread with the rule.  Timed again in a warm engine, as the second and later dash commands of a Stata session find it, dash_fp_fit takes 0.05 s (0.09 s cold) and dash_dot_positions 0.02 s (0.04 s).  Two V8 flags that warm it earlier (`--always-sparkplug`, `--no-lazy-feedback-allocation`) gave 3 to 8% on the fits and nothing on dot: not taken.

Left:
- (On the retirement list.) `_dash_count_axes` still works out each axis's extent, which the build has not read since the finishing flow became the page's: redundant work, within the speed bound; removing it leaves `_dash_layer_extent` to tests alone.
- The KPI card's mean, sd and variance take the page's sums, not summarize's quad sums (`dash_qsum`): their last digits may differ from Stata's.  Not a change of ARCH-4's (the build's numpy sums differed in the same digits), and under a card's display format: left as it is (D89).
- An engine call makes 4 + k evaluations for k large results; under load each can wait.

## Close (task 8, 01dec2026)

Head `5e4be647` and this report's commit.  The served suite was not run at the close, on the maintainer's order of 01dec2026 ("Stop running the server tests"); it last ran after task 5a (30,301 passed, above).

| Check | Result |
|---|---|
| Output record, drawn models and moves (1,002 entries), Bokeh 3.9 and 3.8 | identical |
| Page functions' record (278 of 370 with vectors, 1,825 vectors) | identical |
| Stata surface (1,264 units, console Stata) | baseline re-taken (BASELINE-CHANGES.md section 13): against the tree before ARCH-4, every return code, output line, r() and global the same; drawn numbers within 1.09e-10 |
| Pictures (338 corpus pages, headless Chrome) | baseline re-taken (the same section): the exported SVG the same for 335; the filled contour, the contourline and the unseeded `jitter()` example differ |
| The whole-suite run (`test-all`) | Python 24,302 passed; notebook 148 passed; certification PASS; 282 s (at `2305ebf1`, 02dec2026; 310 s at the first close) |
| Batch tier | 8,234 passed (again at `2305ebf1`) |
| Release tier, the real-browser tests among them | 472 passed, 2 skipped (no built example pages; no scikit-image), as on 28nov2026 (again at `2305ebf1`) |
| Release certification tier | 21 of 21 scripts passed at `2305ebf1` (19 of 21 at the first close: two named Python functions task 5a had made the page's; BUGS.md, fixed `590be1d4`) |

After the close, on the maintainer's choice of 02dec2026: one filter callback a page (below, Guard metrics; BASELINE-CHANGES.md section 14).  Three record entries and four Stata units changed, each page only in holding an identical callback fewer times; the record, the Stata surface and the pictures check identical against the re-taken baselines.

Found and fixed at the close, each with its BUGS.md entry and test: a by() graph's shared-scale rows of Stata's ticks were held twice in the first panel's plan and not in the others' (`44f8f6af`); the two release certification scripts (`590be1d4`, with a guard in the everyday tier that every private name a certification script reads from `dash_render` exists).

### Guard metrics (PLAN.md 3.3: none may get worse by more than 5%)

Measured on one day, the tree before option B (`7bc17f9d`) and this one run in turn (`scripts/arch/metrics.py --guards`, entry `corpus/everything at once`, each run the median of five builds; the build time the median of eight runs a tree); `.archplan/arch_metrics-arch4.json` holds one run's.

| Guard | Before option B | Now | Change |
|---|---|---|---|
| Build one saved page (warm) | 0.173 s | 0.179 s | +3.2% (+6% before one callback a page) |
| Size of that saved page | 2,935,833 bytes | 2,695,230 bytes | -8.2% (+7.3% before one callback a page) |
| Size of the generated app | 4,064,091 bytes (ARCH-0) | 4,168,846 bytes | +2.6% |
| Generated app, build and first draw | 0.188 s | 0.74 s | 3.9 times (the application is suspended) |
| `dash scatter` in a Stata session | 0.106 s | 0.106 to 0.119 s (measured 01dec2026, above) | up to +12% |

At the first measure two guards on the saved page were past their bound (+7.3% in size, +6% in build time), which the plan's rule stops and reports (ARCH-4, risks).  What was found, and what the maintainer chose (02dec2026):

- **The page carried the filter script once a filter.**  Every filter widget held a callback of its own, each with the whole filter script (`_FILTER_JS`), and since GAPS2 E2 (`cdb3a3df`, 26sep2026) every one of them was handed the same lists of graphs, cards and copies, each with the filters that reach it; the script reads every widget's current value and never which one moved, so the callbacks differed only in being separate models, and Bokeh wrote the script for each.  On this page: no filter 2.23 MB, one 2.69 MB, two 3.15 MB, three 3.61 MB, four 4.07 MB (about 457 KB a filter).  The duplication was there before option B too (about 350 KB a filter).
- **The script grew** from 341,353 characters before option B to 428,506 (437,975 as the page writes it): where the build had a faithful rule and the page a simpler one (least squares with regress's rank rule, lpoly's rule of thumb in exact sums, kdensity's bandwidth in summarize's arithmetic, the contour solve), the page took the faithful one.  BR-B4 expected growth by the split functions' headers only; that was wrong.
- **The maintainer chose one shared callback a page** (02dec2026; `exclude()` and a card's `update()` are carried in the lists every callback was already handed, so what each filter reaches is unchanged).  Every filter widget now hangs the page's one callback on its own event (`_dash_filter_callback`): the script is written once whatever the number of filters, and this page is 8.2% smaller than before option B.  Not done: writing page scripts without their comments (27% of the filter script; about 120 KB more on every page with a filter).
- **Time.**  28 engine calls a build take 5.8 ms (70 calls and 11 ms before `5e4be647`, which remembers a pair of margins); one string of 430,000 characters fewer to write takes back the rest of the overrun.

The generated app's first draw is slower because each app starts an engine of its own (about half a second); the served application is suspended, so nothing was done.

### Whole-suite time

The whole-suite run takes 282 s at `2305ebf1` (Python 174 s, certification 108 s, the notebook tier beside it), inside the five-minute bound; it took 310 s at the first close and 318 s before option B (30nov2026).  The margin is small: the two parts run one after the other, and a loaded machine takes it past the bound.

## Retirement list (approved by the maintainer and carried out, 02dec2026)

The maintainer approved the list on 02dec2026, on condition that the extent pass's removal passed the output record first; it did (1,002 entries identical under Bokeh 3.9 and 3.8), and every item below is removed.  Two things differ from the list as proposed:

- `_dash_layer_extent` is kept, as a named test seam (`TEST_ONLY` in `test/function_test_map.py`): eleven test files ask it what an axis's layers draw, not the two tests the list named, and it is a call into the page's `dash_axis_extent` and `dash_axis_hull`, with no rule of its own.  The redundant pass in `_dash_count_axes` (four calls a figure axis, and the entries' `lo`, `hi`, `tin`, `bases` and `span`) is gone.
- The whole of `scripts/arch/trial4t1/` went with the translator, not its fit pair alone: every file in it imports `scripts/py2js.py`, and its one test file was the translator's.  The trial's report (`arch4-trial-4T1.md`) stays.

After the removals: the output record is identical with callback code left out, and the Stata surface likewise (both baselines re-taken, BASELINE-CHANGES.md section 15); the pictures are identical but for the unseeded `jitter()` example; the whole-suite run passes (Python 24,157, notebook 148, certification PASS; 327 s in this run, over the five-minute bound, against 282 s in the run before it: the time varies by that much from run to run), the batch tier 8,229, the release certification tier 21 of 21, the release tier 471 and one browser test (`test_stale_cue_browser.py::TestTheLevelLegendInChrome::test_the_saved_legend_follows_the_move`) that failed in the full run and passes alone.  Tests retired: 2 (`TestSolve`), 3 (`test_exact_rss`), `test_py2js.py`'s, and the three translator classes of `test_twins_generated.py`.  The saved page's filter script is 3,087 characters shorter.

The list as proposed:

| Item | Why it can go | What still protects the user |
|---|---|---|
| The page's `dash_solve`; `test_js_fit_refit.py::TestSolve` (2 tests); its jsvec vectors | No caller since the page's least squares took `_dash_wls`'s rules (BUGS.md, "The page's least squares kept every column of a nearly collinear design", 01dec2026) | `test_page_least_squares.py`; `test_js_fit_refit.py::TestWlsTwin` |
| The page's `dash_fp_rss`; `test_js_fit_refit.py::TestFpTwin::test_exact_rss` (3 cases); its jsvec vectors | No caller since the page's fp search took `_fp_screen`'s rule (same entry) | `test_page_least_squares.py::TestThePageSFpScreen`; the fp edge tests against Stata |
| Trial 4-T1's fit pair: `scripts/arch/trial4t1/fit_r.py`, `fit_record.json` and the fit cases of `test_py2js.py::TestTheTrialSources` | They hold the trial's sources to the page's least squares as it was before that fix; they retire with the translator at E4 | The trial's report (`arch4-trial-4T1.md`) |
| `_dash_count_axes`'s extent pass and `_dash_layer_extent`, with `test_axis_extents.py::TestTheHelpers::test_layer_extent_equals_the_python_reader` and `::test_layer_extent_is_the_pages_dash_axis_extent` | The build has not read these extents since the finishing flow became the page's (task 5a): the pass is redundant work, and without it `_dash_layer_extent` is called by tests alone | `test_axis_extents.py`'s tests of the page's `dash_axis_extent`; the record's 1,002 entries |
| The translator: `scripts/py2js.py`, `scripts/gen_twins.py` (its `BLOCKS` is empty since E4), `test/test_py2js.py`, and `test_twins_generated.py`'s TestTheDriftGuard, TestTheGenerator and TestTheSharedHelpers | No block is generated any more: every rule it wrote is the page's own text, which the build runs | The page functions' record (`jsvec`), the registry's engine pairs, and `test_twins_generated.py`'s rule tests, which now call the page's functions |

## Measures

| Measure | At the trial | Now |
|---|---|---|
| Pairs still written twice by hand (registry) | 136 (137 with the tick rule's pair, registered later) | 0 |
| Pairs whose rule is the page's alone, the build calling it in the engine | 0 | 222 of 222 |
| Wrapper pairs over a generated function | 0 | 0 (13 before E4) |
| Pairs of a generated function and its definition | 0 | 0 (26 before E4) |
| Script functions with recorded vectors | 170 of 239 | 276 of 368 |

## Tests touched, and why

| Test | Change | Reason |
|---|---|---|
| `test_varlist_expansion.py` and `test_served_resources.py` page digests | re-pinned twice | they pin a page's script text; with the previous script constants spliced into the new tree the old digest comes back |
| `test_natscale_axes.py`, `test_date_axis_ticks.py`, `test_natscale_js.py` | call `_dash_r_ts_*` / `dash_r_round_half_even` | the hand functions they called are the definition's now; the expected values are unchanged |
| `test_format_writer_sharing.py::test_help_states_the_size` | deleted (maintainer, 28nov2026) | a test that the help's stated size matches the script's size is not wanted; the help now says each formatter is a small script, with no number |
| `test_date_axis_ticks_served.py` (suspended) and `test_date_axis_residuals.py` | names `_dash_r_ts_pair`; the two script-length limits (17,000 and 3,000 characters) deleted (maintainer, 28nov2026) | a test of a script's size checks nothing about what it computes |

## Checks at 28nov2026, after the date family

| Check | Result |
|---|---|
| Batch Python tier | 8,210 passed |
| Release Python tier | 466 passed, 2 skipped |
| Notebook tier | 148 passed |
| Stata certification, everyday tier | PASS |
| Headless Chrome: 11 date-axis pages from the code before and after, filter moved | same ticks, no script error |

## Not run

The served suite at the close (the maintainer's order of 01dec2026).
