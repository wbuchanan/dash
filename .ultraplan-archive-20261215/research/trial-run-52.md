# Trial run 52 (section 52-01)

03dec2026; base `0ff9103a`; trial folder `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial52/20261203-1654/` (`<T>` below); removed at WE.7.

## Environment

| Item | Value |
|---|---|
| Stata | 19.5, born 04 Nov 2026 |
| Python and Bokeh (project) | Python 3.14.5, Bokeh 3.9.0 |
| Python and Bokeh (Stata's) | Python 3.13.9, Bokeh 3.8.0 |
| Engine package | `mini-racer` 0.14.1 under both Pythons (`py_mini_racer` has no `__version__`) |
| Chrome | 158.0.8127.107, headless |
| arch-check-fast at the base | passed, 118 s (the plan expected about 28 s); passed again at commits `b6d4384c` and `8bdc0f04` |

## Answers

| T | Question | Method | Observed | Answer | Index |
|---|---|---|---|---|---|
| T-1 | Can a numeric axis with labelled ticks stand for the category axis (PD-52.8)? | `t1_axis.py` on b2, b3, b8 both ways, both Bokeh versions, judged in Chrome against Stata's picture by D-52-01.i | `numeric route, point 1: pass` ... `point 2: fail (b8)` ... `point 3: pass`, `point 4: pass`, `point 5: pass`; FactorRange: `b2 page in Chrome: magenta bar runs [(87, 704)]` (one run for five bars) | Numeric route: yes. Bars within 0.70% of the width; labels within 5 px across; zoom, pan, reset and in-page re-ticking work. One miss: b8's first label row sits 9 px low against a bound of 8.6 px (b2 3 px, b3 7 px); the label standoff was not tuned. FactorRange: no error, but bars merge and no factor label is drawn. | agrees (PD-52.8) |
| T-1b | Can the build call a page function that makes the bars (A-32)? | Throwaway part with `dash_t52_shapes`, called by `dr._dash_js` in fresh processes, 10 sizes, both interpreters | `callable: yes; kpi function reachable: no from its own block, yes inside _FILTER_JS's block`; `ReferenceError: dash_kpi_moments is not defined` | Yes. Equal to pandas (3.3e-16). 0.0002 s at auto's size, 0.02 s at 100,000 rows x 5,000 bars, 0.13-0.15 s at 1,000,000 rows. No new start-up cost: a scatter build already starts the engine. | differs: A-48.  Time limit, ruled 04dec2026: none set (D97) |
| T-2 | Do the picture-pair and SVG tools work on graph bar, hbar, dot? | `pairs.py` on a three-row spec; every `svg_truth` reader on the three SVGs | `pairs.py: none.`; `invalid pair: the commands differ beyond twoway/dash (D57)` | `pairs.py` and all readers work as they are. The corpus tools refuse a graph-family pair, and nothing reads bars or category labels by level. | differs: A-50 |
| T-3 | Which spellings does Stata take, and how does it refuse an overlay? | Part W of the extract script, 60 probes | `command gra is unrecognized` r(199); `option \| not allowed` r(198); `\| invalid name` r(198) | Only `gr` and `graph`; no shortening of `bar`, `hbar`, `dot`. Four overlay forms refused with r(198), the same lines for all three families. Ten error cases identical across the families. | agrees (A-4 ruled 04dec2026, D98; PD-52.17, A-30) |
| T-4 | Which options, with what minimum spelling; what default geometry? | Parts O (31,201 probes, SVG compared byte for byte) and G (44 graphs) | `GF O review rows 342`; `b2 stcolor ... gap_between_groups_ratio 0.67` | 103 options per family, 137 refused names, 7 to 9 sub-option tables. Gaps are 0, 0.67 and 2.0 bar widths, as the scheme says. With three over()s Stata draws the first as y variables (colours and a legend). | agrees (PD-52.7, A-30); findings below |
| T-5 | Do new files install, load, and reach `dash.ado`'s stages (A-37)? | `net install` into a scratch PLUS; a second ado-file calls a stage; a throwaway part and Mata file | `command _dash_plot_saving_name is unrecognized` rc 199; `T5 A37(a) ... rc 0`; `T5 module replaced after the change: True` | A second ado-file cannot call a stage of `dash.ado`. Routes (a), (b), (c) each work. The Python part is loaded, reloaded and listed with no further code. The Mata repair drops the new file's functions. | differs: A-47 (A-28, A-7 agree) |
| T-6 | Does a click on a bar reach the page's selection? | Histogram bars and stand-in bars in Chrome, both Bokeh versions | `tap: yes   box: yes   lasso: no`; `route: existing wiring`; `js errors: 0` | Yes, through `_wire_brush_callbacks` as it stands, into the link group's shared source `selected.indices`. One more toolbar button. | agrees (A-42, PD-52.10) |
| T-8 | How many bars before a page opens slowly? | `t8_cap.py`: pages of 100 to 50,000 quads, five opens each, both Bokeh versions | `"n": 50000 ... "median_open_s": 0.223` (3.9), `0.2484` (3.8); `"n": 100 ... 0.0602`, `0.0564` | No tested count is slow: 50,000 bars open in 0.22-0.25 s, like a scatter of 50,000. D-52-01.j gives 50,000 (the rule did not bind). | differs: A-49.  Threshold, ruled 04dec2026: 50,000 (D95) |

## Measured tables

### test/fixtures/wp52_command_words_truth.json
5 graph words, 12 overlay rows, 30 error rows.

| Row | Stata |
|---|---|
| `gr bar ...` | accepted |
| `gra`, `grap` | r(199) `command gra is unrecognized` (for twoway too) |
| `g bar ...` | r(110) (read as `generate`) |
| prefixes of `bar`, `hbar`, `dot` | refused; no shortening |
| `graph bar price, over(rep78) \|\| scatter mpg weight` | r(198) `option \| not allowed` |
| `graph bar price \|\| bar mpg` | r(198) `\| invalid name` |
| `graph bar (mean) price (bar mpg)` | r(198) `(bar mpg) invalid statistic` |
| `graph bar` | r(198) `graph specification required` |
| `graph bar price, over(a) over(b) over(c) over(d)` | r(198) `may not specify more than 3 over() options` |
| `graph bar price mpg` with three over() | r(198) `may not specify more than two by variables when a varlist is specified` |

### test/fixtures/gbar_options_truth.json and gdot_options_truth.json
Per family (bar, hbar; dot): 103 options, 137 refused names, sub-option tables (bar: bar 11, blabel 23, ciline 5, over 12, over_axis 18, over_label 19, yvaroptions 8; dot: ciline 5, dots 8, lines 5, marker 5, over 12, over_axis 18, over_label 19, rectangles 6, yvaroptions 8).

| Row | Stata |
|---|---|
| `over` | minimum `o`; value required; bad value r(111) `variable zz_bad not found` |
| `asyvars` | minimum `asy` |
| `allcategories` | minimum `allc` |
| `blabel` | minimum `blab` |
| `bar` | minimum `bar` (`b` unknown) |
| `bargap` | minimum `bargap` (`bar` resolves to the option `bar`) |
| `exclude0` | minimum `exclude` |
| `linegap` | minimum `lineg` |
| `marker` | minimum `m` |
| `outside`, `extend`, `noextend` | minimum `out`, `ext`, `noext`; the help says `o`, `ex`, `noex` |

`<T>/gf/review.txt` holds 342 rows for a human eye: 294 minimums found by return code only (the spelling is accepted but draws nothing different in the probe), 73 with a clashing prefix, 9 where the help's minimum differs (the three names above in each family).  Also: graph bar accepts graph dot's options (`linegap`, `marker`, `ndots`, ...) and the reverse, with no effect on the drawing.

### test/fixtures/graph_family_geometry_truth.json
21 commands (b1..b10, h1..h5, d1..d6; d6 in two forms) under stcolor and s2color.

| Row (stcolor) | Measured |
|---|---|
| graph size | 5400 x 3240 (s2color: 3960 x 2880) |
| b2 bar width | 0.1177 of the plot region's width |
| gap between y variables' bars (b4, b5) | 0 |
| gap between groups (b2, b3, b4) | 0.67 of a bar's width |
| gap between supergroups (b3, h3) | 2.0 of a bar's width |
| outer gap (b2) | 0.41 of a bar's width (h2: 0.58; b1: 0.24) |
| empty cells (b3: Foreign in rep78 1, 2) | kept as blank slots |
| b8 (three over()) | first over() drawn as y variables: two colours and a legend; the supergroup gap is never seen unwidened (null) |
| dot guide | 100 or 101 dots per line, radius 4.9 px; `linetype(line)` one grey line; `linetype(rectangle)` one rect 22 px high |
| d3 / d4 | two y variables share one line; `linegap(20)` separates them by 0.1665 of the category step |

## Proposed amendments

- **A-47 (T-5).** The index says "Can `_dash_graph.ado` call the stages of `dash.ado`?  Not verified, and the largest open risk." (A-37); the trial shows "command _dash_plot_saving_name is unrecognized" rc 199 from a second ado-file, and rc 0 for each of (a), (b), (c); proposed: "A second ado-file cannot call a program defined inside `dash.ado` (T-5, rc 199).  Route (a): the family grammar stays in `_dash_graph.ado`, which only parses and hands the pieces back; a short program in `dash.ado` runs the stages."  The maintainer rules among (a), (b), (c); 52-04 does not start before.
  Ruled 04dec2026: accepted, route (a) (D93).
- **A-48 (T-1b, T-6).** The index says "`dash_agg_shapes` is a function of the page script; ... Statistics come from the page's `dash_kpi_of` and `dash_kpi_moments`" (A-32); the trial shows "ReferenceError: dash_kpi_moments is not defined" when the function sits in a block of its own, and that a function placed between `function dash_pctl(` and `// Stata's kernels ([R] kdensity)` is copied into every brush callback; proposed: "`dash_agg_shapes` is written inside `_FILTER_JS` (the block that holds `dash_kpi_moments`), outside the two slices the brush script copies."
  Ruled 04dec2026: accepted (D94).
- **A-49 (T-8).** The index says "`bar_shapes` starts at 5,000 and is measured in 52-06" (A-12); the trial shows 50,000 bars opening in 0.22-0.25 s against 0.06 s for 100, with no tested count over the 1.0 s rule; proposed: "`bar_shapes` starts at 50,000 (T-8, the largest count tested) and is measured again in 52-06 on real `graph bar` pages."  The maintainer sets the threshold.
  Ruled 04dec2026: accepted; `bar_shapes` starts at 50,000 (D95).
- **A-50 (T-2).** The index says each item's "image pairs are attached for every drawn difference (D90)" (G1); the trial shows "invalid pair: the commands differ beyond twoway/dash (D57)" for a `graph bar` pair, and no `svg_truth` reader of bars or of category labels by level; proposed: "52-06 extends `scripts/corpus/extract.py` (`twin_mismatch`, `twoway_form`, `plot_type`) and `scripts/corpus/twoway_run.py` (`invalid_pairs`) to accept a graph-family pair; 52-05 adds to `scripts/svg_truth.py` a reader of bars and of category labels by level (part G's `g_*` functions are the model)."
  Ruled 04dec2026: accepted; readers in 52-05, corpus tools in 52-06 (D96).

Findings that need no amendment but belong to later sections: three over()s make the first over() y variables (52-04 grammar, 52-05 shapes); the first label row's standoff (52-05); graph bar and graph dot accept each other's options without effect (52-04 option tables); a lasso selects nothing on bars (help entry, PD-52.10).

## Rulings (maintainer, 04dec2026)

| D | Ruling | Closes |
|---|---|---|
| D93 | Route (a): `_dash_graph.ado` only parses and hands the pieces back; a short program in `dash.ado` runs the stages. | A-47, A-37 |
| D94 | `dash_agg_shapes` is written inside `_FILTER_JS`, outside the two slices the brush script copies. | A-48 |
| D95 | `bar_shapes` starts at 50,000 and is measured again in 52-06 on real `graph bar` pages. | A-49, A-12 |
| D96 | 52-05 adds the readers of bars and of category labels by level to `scripts/svg_truth.py`; 52-06 makes `scripts/corpus/extract.py` and `scripts/corpus/twoway_run.py` accept a graph-family pair. | A-50 |
| D97 | No time limit on a build-time shape call: none set. | T-1b's question |
| D98 | `gra` and `grap` leave `_dash_prefix_word`'s list.  The maintainer's words: "Take both out, but extend the error message to say "is not a recognized plot type" so the same error message generalizes beyond twoway."  Read as: every refusal dash now words `<word> is not a twoway plot type` becomes `<word> is not a recognized plot type`, a deliberate difference from twoway's wording.  Owner: 52-04. | A-4 |
| D99 | The CHANGELOG heading stays `## 0.2.0, unreleased`. | W0 |
| D100 | The trial record is kept in git as `.archplan/wp52-trial-run.md`. | A-46 |

## Files

- `gf/`
  - `geo/`: 44 files, 1,493,896 bytes
  - `gf_G.log`: 4,047 bytes
  - `gf_O1.log`: 2,790,093 bytes
  - `gf_O1b.log`: 173,232 bytes
  - `gf_O2.log`: 482,292 bytes
  - `gf_W.log`: 7,056 bytes
  - `gfsave.gph`: 2,792 bytes
  - `git_head.txt`: 41 bytes
  - `probes_G.txt`: 3,040 bytes
  - `review.txt`: 15,371 bytes
  - `run_gf.do`: 182 bytes
  - `run_gf.log`: 61,600 bytes
  - `run_gf_O.log`: 3,485,257 bytes
  - `run_gf_W.log`: 24,581 bytes
  - `svg/`: 14 files, 519,213 bytes
  - `svgo/`: 0 files, 0 bytes
  - `tmp/`: 4 files, 16,450 bytes
  - `zz_bad.gph`: 2,732 bytes
- `t1/`
  - `3.8.0/`: 24 files, 8,678,052 bytes
  - `3.9.0/`: 24 files, 8,958,324 bytes
  - `answer.txt`: 3,075 bytes
  - `factor-python3.14.txt`: 2,305 bytes
  - `factor-python3.txt`: 2,305 bytes
  - `numeric-python3.14.txt`: 5,642 bytes
  - `numeric-python3.txt`: 5,642 bytes
  - `out/`: 11 files, 4,812,003 bytes
  - `spec.jsonl`: 1,244 bytes
  - `stata-only.txt`: 0 bytes
- `t1b/`
  - `answer.txt`: 2,759 bytes
  - `render/`: 21 files, 4,602,069 bytes
  - `render-kpi/`: 21 files, 4,602,100 bytes
  - `render-kpi-own/`: 21 files, 4,602,069 bytes
  - `run-python3.14.txt`: 30,015 bytes
  - `run-python3.txt`: 30,018 bytes
  - `t1b_case.py`: 2,962 bytes
  - `t1b_engine.py`: 1,123 bytes
  - `t1b_part.py`: 3,007 bytes
  - `t1b_scatter.py`: 1,378 bytes
  - `times.json`: 71,587 bytes
  - `times.txt`: 19,150 bytes
- `t2/`
  - `answer.txt`: 2,744 bytes
  - `out/`: 20 files, 5,124,436 bytes
  - `readers.txt`: 10,254 bytes
  - `spec.jsonl`: 895 bytes
  - `stata-only.txt`: 0 bytes
  - `whole.txt`: 105 bytes
- `t5/`
  - `answer.txt`: 2,431 bytes
  - `p1.html`: 1,552,879 bytes
  - `p2.html`: 1,552,879 bytes
  - `p3.html`: 1,552,879 bytes
  - `plus/`: 60 files, 9,018,158 bytes
  - `src/`: 62 files, 9,068,820 bytes
  - `t5.do`: 4,009 bytes
  - `t5.log`: 25,199 bytes
  - `t5_stage.py`: 2,466 bytes
  - `tmp/`: 0 files, 0 bytes
- `t6/`
  - `3.8.0/`: 6 files, 1,799,394 bytes
  - `3.9.0/`: 6 files, 1,847,399 bytes
  - `answer.txt`: 4,295 bytes
- `t8/`
  - `3.8.0/`: 16 files, 24,365,450 bytes
  - `3.9.0/`: 16 files, 25,185,658 bytes
  - `answer.txt`: 2,067 bytes
  - `cap.json`: 6,708 bytes
  - `run-python3.14.txt`: 2,183 bytes
  - `run-python3.txt`: 2,179 bytes
  - `t8_cap.py`: 4,378 bytes
