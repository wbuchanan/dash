# ARCH-4: task 1 and trial 4-T1 (28nov2026)

Branch `architecture-consolidation`.  No product file changed: `dash_render.py`, `dash.ado` and the help are as they were at `b3606c9f`.  This report is the maintainer checkpoint the plan sets after the trial (ARCH-4 task 2).

## 1. What was asked

ARCH-4 wants each rule the saved page recomputes after a move written once.  Today each is written twice by hand: in Python (draws the page) and in JavaScript (redraws after a move).  Task 1 is a record of what the JavaScript returns today and a registry of the pairs.  Task 2 is a trial on three pairs: write the rule in a restricted Python and generate the JavaScript from it.  The plan's test of success: the generated JavaScript gives today's JavaScript's results bit for bit **and** the one Python gives today's Python's results bit for bit.

## 2. Task 1: done

**The function record** (`scripts/arch/jsvec.py`, baseline `scripts/arch/baseline/jsvec.json`).  The page script holds 239 functions (238 names; one name has two texts).  For each, the tool records inputs and today's outputs, then replays the function alone.

| Kind | Functions | What it means |
|---|---|---|
| vectors | 170 | called alone on recorded inputs: 1,131 input and output pairs in all |
| models | 35 | called in a run, but its arguments are Bokeh models or too large to keep; the after-move record is its proof |
| state | 7 | reads the callback's own variables, so it cannot be called alone |
| uncalled | 27 | nothing reaches it: the composite image, the downloads and print (browser only, 15), and 12 page functions |

Inputs come from two places: the page's own script run for all 316 frozen move entries, and 1,015 hand-written calls (`scripts/arch/jsdrive.py`) for what no move reaches (date and number formats, the CSV text, time-axis ticks, weighted statistics).  The check is one node run, under a second; it is now part of `make arch-check-fast` and `make arch-check`.

**The twin registry** (`test/js_twins.py`) and its single test (`test/test_js_twins.py`, 511 cases, 2 s).  136 pairs.

| How the pair compares today | Pairs |
|---|---|
| Python on the recorded inputs gives the JavaScript's result bit for bit | 66 |
| the two agree only to the last bits (largest relative difference 4e-15; `dash_tps_fit` 2e-4, see section 5) | 6 |
| the two differ in arguments or in the shape of what they return, or the JavaScript takes models; they stay under the tests the registry names | 64 |

The plan estimated 102 pairs by name; by name there are 103, and 33 more under different names (found through the script's own comments).

**The gap ARCH-0 left is closed.**  ARCH-0's seeded-change trial found that with callback text allowed to differ (which only ARCH-4 does) a change to the weighted bar count went unseen, because no move entry carried weights.  Thirteen weighted move entries are now frozen (`scripts/arch/extra_moves.py`).  Seeded change 7 re-run with callback text allowed to differ: caught (1 of 1,002 entries differs, the weighted histogram).  The same check on the unseeded tree: identical.

## 3. Trial 4-T1: the translator

`scripts/py2js.py`, 426 lines.  It translates a restricted Python and refuses anything else with the line number.  The restricted form is: numbers, strings, lists, dicts with string keys, `if`, `for`, `while`, `+ - *`, comparisons, and a short list of functions that mean the same in both languages (`sqrt`, `floor`, `abs`, `len`, ...).  Division, floor division and remainder go through three helpers defined alike in both languages, because Python's own `/`, `//` and `%` do not behave as JavaScript's.  Left out on purpose: `exp`, `log` and the trigonometric functions (their last bits differ between Python's library and a browser's), `sum()` and sorting, slices, and anything that touches a Bokeh model.

## 4. Trial 4-T1: the three pairs

Each pair was run four ways on the same inputs: today's JavaScript, the generated JavaScript, the one source run as Python, and today's Python.  `python -m scripts.arch.trial4t1.run` prints the table.

| Pair | Inputs | Generated JavaScript = today's JavaScript | One Python = generated JavaScript | One Python = today's Python |
|---|---|---|---|---|
| Fit: `dash_wls` | 320 | all 320 | all 320 | **6 of 320** |
| Fit: `dash_solve` | 208 | all 208 | all 208 | (no Python copy; numpy solves) |
| Fit: `dash_weight_norm` | 11 | all 11 | all 11 | not compared |
| Format: `dash_fmt_calendar` | 5,589 | all 5,589 | all 5,589 | all 5,589 |
| Key: effective cuts | 700 | all 607 that can be read back | all 700 | all 700 |
| Key: bin of each row | 700 | all 607 that can be read back | all 700 | all 608 comparable |

**Format (`dash_fmt_calendar`): passes in full.**  Today's JavaScript reads the calendar from `Date` and today's Python from `datetime`.  The one source counts it out in whole numbers; both languages then give exactly what both hand copies give, over Stata's whole range for every date kind.

**Key re-levelling (`dash_cvar_relevel_bins`): the numbers pass; most of the function is not numbers.**  The function is 213 lines of JavaScript, of which the rule itself (which cuts, which bin) is about 35.  The rest writes Bokeh models, builds label text and updates the key, and is outside the restricted form.  The 35 lines pass bit for bit on both sides.  (93 of the 700 inputs have one distinct value, where today's labels repeat and the cuts cannot be read back from the page; on those the generated code still equals today's Python.)

**Fit (`dash_wls`): the JavaScript passes; today's Python cannot be matched bit for bit.**  The two hand copies are different methods.  Python uses numpy's SVD, with a rank rule tuned against Stata's `regress`.  JavaScript solves the normal equations on a centred, scaled design by elimination.  One definition cannot reproduce both.  How much they differ in real use, measured through the existing refit harness on the same rows:

| x | lfit | qfit |
|---|---|---|
| plain 1..100 | 3e-16 of the curve's span | 9e-16 |
| daily `%td` | 6e-14 | 9e-16 |
| hourly `%tc` | 2e-12 | 7e-16 |
| 5-minute `%tc` | 3e-11 | 5e-16 |
| x offset by 1e6 | 5e-12 | 9e-16 |

These are far below anything visible (ruling D89), so this is not logged as a bug.  It does mean the plan's requirement BR-4.1 (every number bit for bit what it is today, in both modes) cannot hold for the fit family if the two copies become one: one side's last bits must change.

## 5. What the registry's numbers say about the families

| Family | Script functions | State today | Fits the route? |
|---|---|---|---|
| Calendar and date arithmetic, date ticks | about 45 | pairs agree bit for bit, bar `dash_ts_cost` (last bit) | yes, as trialled |
| Counting rules: percentiles, medians, card moments, cuts and bins, histogram bins | about 25 | pairs agree bit for bit | yes |
| Number formats (`%9.2f`, `%g`, `%e`, hex) | 37 | pairs agree bit for bit | not yet: they build text from digits, which the restricted form does not hold; a second small trial is needed |
| Fits and their statistics (`wls`, `solve`, t and beta functions, lpoly, lowess, fp) | about 30 | 6 pairs differ in the last bits, more in shape; Python uses numpy and `math.lgamma` | only if last-bit changes on one side are accepted |
| Functions that write models (axis finishing, key re-levelling, fills, the composite image) | about 95 | compared only through the after-move record | no; only a numeric core inside some of them |

**Against the plan's targets.**  The plan hoped for hand-written twins under 20 and 5,000 fewer hand-kept JavaScript lines.  On this evidence about 70 pairs can move without any change of output (the first two rows), about 37 more if the format trial succeeds, about 30 more if last-bit changes in fits are accepted.  The model-writing functions stay by hand.  A realistic end state is 60 to 65 hand pairs if only the no-change families move, about 30 if all three do; not under 20.  Generated JavaScript is longer than the hand text (fit: 265 lines against 140), so the page does not shrink; the gain is that one text is maintained, not two.

## 6. Found on the way (none is a logged bug)

- `dash_tps_fit` and `_dash_tps_fit` (thin-plate spline weights) differ by up to 2e-4 relative.  The weights of an ill-conditioned system can differ while the surface they give agrees; the surface was not compared here.  Not confirmed as a visible difference.
- `_dash_weight_norm` raises `ZeroDivisionError` when aweights sum to zero, where the JavaScript returns missing values.  No command was found that reaches it.
- `dash_fmt_calendar(null, ...)` in JavaScript reads null as 0; Python returns nothing.  The callers guard it.

## 7. Verified, and not

Verified: `make arch-check-fast` (186 entries under both Bokeh versions, then the function record: identical); the full drawn-model and after-move record under Bokeh 3.9 with callback text allowed to differ (1,002 entries, identical); the new tests (`test_arch_jsvec.py` 53, `test_js_twins.py` 511, `test_py2js.py` 80) and the guard tests over test files and the Makefile.

Not run: the whole suite (`make test-all`), the release tiers, and the full record under Bokeh 3.8 beyond the fast subset and the 13 new entries.

## 8. Decisions needed

1. **Does ARCH-4 go on to the families, in this order?**  (a) calendar, date arithmetic and date ticks; (b) the counting rules; (c) a second small trial for number formats, then that family if it passes; (d) fits, by decision 2; (e) model-writing functions stay by hand under the registry.  The alternative the plan allows is to stop here: the registry and the single test stay, nothing is generated.
2. **For the fit family, may one side's last bits change?**  If yes, the drawn page's fits keep numpy and Stata's rank rule, and the page's script is regenerated to follow the same method in loops; the after-move numbers then change in their last bits (the baseline is amended, each change listed).  If no, the fit family keeps both hand copies under the registry's test.  This decision is not needed before step (d).
