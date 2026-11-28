# ARCH-4: one definition of what is recomputed after a move (in progress)

Branch `architecture-consolidation`.  Tasks 1 and 2 (the function record, the twin registry, trial 4-T1) are in `.archplan/arch4-trial-4T1.md`.  This file tracks task 3, the families, and is finished at the package's close.

## Rulings (maintainer, 28nov2026)

1. Convert the families to single definitions, in this order: dates and date ticks; counting rules; a second small trial for number formats, then that family if it passes; fits; functions that write models stay by hand.
2. For the fit family, the fitted-line numbers may change in insignificant digits, so fits may take one definition.  Each changed record is to be listed in `.archplan/BASELINE-CHANGES.md`.

## How a converted rule is held

- The rule is written once in `dash_render.py`, between `# BEGIN one definition <id>` and `# END one definition <id>`, in the restricted form of `scripts/py2js.py`.
- `scripts/gen_twins.py` writes its JavaScript into the script constant between `// BEGIN generated <id>` and `// END generated <id>`.  `test/test_twins_generated.py` fails if the two drift apart.
- The function record (`scripts/arch/jsvec.py`) replays every held vector on the new script before any is added (`add`), and the registry's single test holds the Python to the same vectors.

## Families

| Family | Definition | Functions in it | State | Commit |
|---|---|---|---|---|
| Dates: the calendar of a date | `dates.calendar` | 3 | done | `cd5b4535` |
| Dates: the date-tick model | `dates.ticks` | 17 | done | `cbae55f0` |
| Dates: what is left | | | see below | |
| Counting rules: Stata's percentile | `counts.percentile` | 1 | done | `618a5ae7` |
| Counting rules: the colour key's cuts and a value's bin | `counts.cuts` | 2 | done | `618a5ae7` |
| Counting rules: minor ticks between majors | `counts.minor` | 2 | done | this commit |
| Counting rules: the centres of a key's levels | `counts.key` | 1 | done | this commit |
| Counting rules: closed | | | see below | |
| Number formats | | | second trial first | |
| Fits | | | after the format trial | |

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

| Script function | Why it stays |
|---|---|
| `dash_date_units`, `dash_ts_unit_to_ms`, `dash_ms_to_ts_unit`, `dash_stata_number_of`, `dash_stata_value_of`, `dash_unix_ms_to_unit` | conversions between a Stata unit and milliseconds; their Python copies work on whole numpy columns, so the pair is a scalar against a vector, not two copies of one text |
| `dash_tc_from_tC`, `dash_tC_from_tc` | the same (numpy columns in Python) |
| `dash_g12`, `dash_fmt_date`, `dash_fmt_render_code`, `dash_fmt_tokenize_picture` | they build text; they wait for the number-format trial |
| `dash_tsnatscale`, `dash_ts_axis_ticks` | entry points: coercion, a table read by key, a try and catch |

### Counting rules: proof and what is left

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

## Measures

| Measure | At the trial | Now |
|---|---|---|
| Pairs still written twice by hand (registry) | 136 (137 with the tick rule's pair, registered later) | 120 |
| Pairs of a generated function and its definition | 0 | 28 |
| Script functions with recorded vectors | 170 of 239 | 181 of 250 |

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

`make test-all` as a whole (the Python tier was run; the notebook tier and the Stata certification were not), the release tiers, the real-browser move tests.  They are due at the package's close.
