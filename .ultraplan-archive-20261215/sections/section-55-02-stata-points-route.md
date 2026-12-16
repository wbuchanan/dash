# Section 55-02: the stata-points route, with `rvfplot`

> Written 10dec2026 from `section-55-00-outline.md` after the checkpoint of batch 55.0 (A-68 to A-73 accepted, D117 to D122; `.archplan/wp55-trial-run.md`).  Batch 55.1.  Depends on 55-01.  Blocks 55-03 .. 55-10.  Risk: red (touches `dash`, the entry program of every command, and `_dash_cmd_layer`, the drawing code of every command form).  Case-id prefix: Q5502.

## Overview

**Today.** `dash rvfplot` is refused as not a recognized plot type.  dash can draw points Stata computed only for a fit with `estopts()` (`_dash_fit_points`).

**After this section.** `regress ...` then `dash rvfplot [, twoway options]` draws Stata's residual-versus-fitted plot from Stata's own numbers.  The route is general: any command whose graph is one twoway graph can be added by a row and a one-line grammar.

## How it works (A-68)

1. `dash` holds the caller's r() at its first line (A-69): `capture _return drop _dash_r0`, `_return hold _dash_r0`.  The copy is restored by the route; one left by a command that did not use it is dropped by the next `dash`.
2. `tables/first_words.tsv` gains `rvfplot`, key `c_rvfplot`, program `_dash_cmd`.  Its grammar `_dash_cmd_k_c_rvfplot` is one call: `_dash_cmd_stata_points rvfplot <rest as typed>`.
3. `_dash_cmd_stata_points <command words> <rest>` (in `_dash_cmd.ado`, rclass):
   - parts dash's own options from the rest (`_dash_cmd_take`: `name()`, `saving()`, `nodraw`, `table`, `hover()`; kept for the ride, not shown to Stata);
   - restores the held r(), runs Stata's command as typed with `nodraw name(<temporary>)` under `capture noisily`; a refusal is Stata's own message and code (TR-55.7); Stata's text prints (D120);
   - `return add`s Stata's r() (PD-52.16);
   - reads the graph object (`dash_cmd.mata _dash_cmd_sp_read`): family (only `twoway` here; another family is an internal error until 55-04/55-08), the `twoway` line, the axis titles, and per plot its type, serset id and the positions of its variables; reads each serset in a temporary frame, so the data in memory are not touched;
   - writes the ride: the object's twoway line with each plot's variables replaced by a numeric variable of the data (the layer never reads it), its `if`, `in` and weight dropped (the serset holds the rows already), `nodraw`, `name()` and `saving()` taken out, the object's axis titles and the serset variables' formats first as defaults, dash's own options last;
   - records each layer (`_dash_cmd_layer`) with its base type and the member `points`: `{"x":[..],"y":[..][,"y2":[..]]}` as `_dash_json_number17` writes numbers, and the layer's names for hover and table (the serset variables' labels);
   - drops the temporary graph and frame.
4. `dash_render_cmd.py _dash_cmd_layer`: a layer whose member holds `points` is drawn from a source of those points by twoway's own mapper for its base type; every renderer is marked `_dash_points_frozen`, carries the hover rows and, for a layer of points, the table.  It has no recount config.
5. The figure builder tags a layer whose renderers are frozen with the cue kind `model`; its status line is A-71's sentence; no legend suffix.

## Decisions

- **D-55-02.a** D118 (hide the points of filtered-out rows) lands in 55-03 with the other per-observation diagnostics; here `rvfplot` stays as drawn under a filter, with the cue.
- **D-55-02.b** The plots are written on the first numeric variable of the data, twice.  With no numeric variable the route says so and stops (198).
- **D-55-02.c** The number of plots in the twoway line must equal the object's; if not, an internal error naming the command (a by() or combined graph: 55-04, 55-08).
- **D-55-02.d** No r() of dash's own beyond `r(filename)`.
- **D-55-02.e** `c_rvfplot` joins `_DASH_CMD_KEYS`, the notebook rewriter's words (through the table) and the truth script.

## Tests (replace or extend, never duplicate)

| What | Where |
|---|---|
| Stored points drawn: layer type, the points, frozen mark, hover names, cue kind `model`, status text | `test/test_cmd_points.py` (new: the first test of a new behaviour), on a hand-written spec, no Stata |
| `dash rvfplot` end to end: rc 0, stored JSON holds `c_rvfplot` and 74 points equal to `predict`; Stata's refusals (301 without estimates, 101 with `if`, 191 with `by()`); e(), the data, the sort order and the graphs in memory unchanged; r() of `margins` reaches the route | `test_wp55_truth.cscript` block S02 |
| The word's row | the existing table tests (`test_dash_magic_rewrite.py` reads the table) |
| Picture | one `scripts/corpus/pairs.py` pair `rvfplot` against Stata's, by hand |
| Saved page under a filter: points stay, the status line shows | headless Chrome, by hand at hand-back |

## Boundaries

No served code.  No by() or combined graphs.  No other command.  No download.  Model baselines not re-taken.

## As built (10dec2026, commit 97b27efa on wp55)

- Built as written, with these differences: the r() copy sits inside `_dash_require_stata` (a test pins that guard as `dash`'s first statement); the cue kind `model` has no entry in the suffix table (a test pins its four kinds), so its legend suffix is empty; a command's key now ends at the options' comma (`gettoken ..., parse(" ,")` in `_dash_cmd`, `_dash_cmd_run`); the plots of `addplot()`/`plot()` are counted by running `twoway` on their text with `nodraw`.
- An axis with no title in Stata's graph (two plots on different x variables) gets `xtitle("")`.
- The stored-points test is `test_cmd_forms.py::TestStoredPoints`, not a new file.
- Checked: truth script S00+S02 all pass; WP-54 block S03 passes; the covering Python test files pass (cmd forms, saved stale cue, generated tables, magic rewrite, version floor, dependency guards, function map, shared function tests, mode parity; Bokeh 3.9); jsvec identical; pair `rvf-points`: cannot be seen (D89); headless Chrome: status line after a filter, no errors.
- Ruled 11dec2026 (D123, "Keep all three"): under a filter the graph keeps the status line, the caption "Marked layers were computed before the filter" and the faded layers, as built.
- Open: whether Stata's current graph changes is not measured.  Not run: full suite, cert, Bokeh 3.8, output record.
