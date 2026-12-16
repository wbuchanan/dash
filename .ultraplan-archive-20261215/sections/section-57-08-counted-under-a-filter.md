# Section 57-08: counted again under a filter

> Batch 57.7 · Risk: yellow · Depends on: 57-02, 57-03 · Ruling: D132 (12dec2026)

## Overview

Under a page filter the control charts (`cchart`, `pchart`, `rchart`, `xchart`, `shewhart`'s two panels), `serrbar` and `cusum` are counted again from the kept rows, each only where the page's numbers are the numbers Stata plotted.  Everything else of WP-57 stays kept as drawn and marked (D123, D134).

## User stories

- As a quality analyst I move a filter on a page with a control chart and the centre line, the limits, the limits' labels on the right axis and the note "# units are out of control." are those of the kept units.
- As an analyst I filter a page with `serrbar` or `cusum` and the bars or the running sum are those of the kept rows.

## Business requirements

- BR-57.8a A counted chart after a filter move holds what Stata's command draws from the kept rows (the command with the filter's condition as its `if`, or on the kept rows for `cchart`/`pchart`, which take no `if`).
- BR-57.8b A form the page has no rule for is never drawn wrong: it keeps Stata's points and the mark (the build compares the page's numbers with Stata's, plot by plot).

## Technical requirements

- TR-57.8a One page function `dash_c_qc(frame, spec)` (`dash_render_filters.py`), kinds `c`, `p`, `r`, `x`, `serr`, `cusum`; columns `P_x`, `P_y`, `P_lo`, `P_hi`, `P_mid`, `P_out`.  Keys `c_cchart`, `c_pchart`, `c_rchart`, `c_xchart`, `c_shewhart`, `c_serrbar`, `c_cusum` in the page's command table.
- TR-57.8b The route marks the plots (`_dash_cmd_count_qc` in `_dash_cmd.ado`, `_dash_cmd_sp_count_qc` in `dash_cmd.mata`): the variables, the rows read (`ser.tvar`: the observation's number), the numbers typed (`std()`, `mean()`, `lower()`, `upper()`, `scale()`, `stabilized`, `yfit()`).  shewhart: each panel of the combined graph.
- TR-57.8c The limits' axis and the note follow the recount (`_dash_cmd_qc_follow`, `_DASH_CMD_QC_JS`).
- TR-57.8d cusum: Stata draws each point a random hair right of its x and orders equal x's at random.  The comparison allows the hair (`xjit`); the order Stata drew is recovered from its points (`_dash_cmd_sp_cusum_order`) and kept under a filter.

## Measured rules (Stata's charts, 13dec2026)

- cchart: centre the mean c; limits c -+ 3 sqrt(c), none under 0.
- pchart: centre the mean of the rows' fractions; limits p -+ 3 sqrt(p(1-p)/n_i), none under 0, none held to 1; `stabilized`: (y - p)/s_i, limits -+3, centre 0.
- rchart: centre the mean range R; limits D3 R, D4 R; `std(s)`: centre d2 s, limits s(1 -+ 9/(D4-1)).
- xchart: centre the mean of the rows' means (or `mean()`); limits -+ A2 R, or -+ 3 s/sqrt(n) with `std()`; `lower()`, `upper()` replace a limit.
- d2, D3, D4, A2 for 2 to 25 values a row measured from Stata's charts (every measured series reproduced); Stata draws no xchart for 23 values a row and none over 25.
- serrbar: y -+ scale * s.
- cusum: running sum of (mean - y), or (yfit - y), in x's order.

## Test plan

- `test/fixtures/cmd_counted_truth.json` gains 29 cases (`scripts/extract_counted_truth.do`); `TestCountedAgain` runs each: every plot counted.
- `dash_c_qc` unit tests: each kind against numbers typed from Stata's charts.
- `_dash_cmd_same_points` with `xjit`.
- Headless: after a filter move every counted layer, the right axis's labels and the note are those of the twin case.
- `test_wp57_truth.cscript` S08: the commands store the count keys on the plots named.

## Tasks

1. Measure Stata's rules and constants.
2. Page function, marking, follow; fixture; tests.
3. Truth block S08, covering checks.
4. Commit on wp57; records; incremental re-index.

## As built

Done 13dec2026 at 29fc4ece on wp57.

- Built as planned: `dash_c_qc` (page script), `_dash_cmd_count_qc` (ado), `_dash_cmd_sp_count_qc` and `_dash_cmd_sp_cusum_order` (Mata), `_dash_cmd_qc_follow` with `_DASH_CMD_QC_JS` (renderer), `xjit` in `_dash_cmd_same_points`.  The seven commands pass the flag "count" to `_dash_cmd_stata_points`; shewhart's panels are marked from the combined graph's loop ("shewhart1", "shewhart2").
- Fixture: 29 cases added (60 in all; the 31 old ones and their data unchanged, compared).  Every plot of every new case is counted at the build.
- Measured beyond the plan: pchart's centre is the mean of the rows' fractions, not the pooled fraction; its upper limit is not held to 1; rchart with std() draws s(1 -+ 9/(D4-1)); cusum's x carries a random hair of about 1e-5 of the x range and equal x's a random order.
- Tests: TestCountedAgain (60 cases), TestControlChartsCountedAgain (9 twins on kept rows, 7 centre/count/label checks, the follow), the xjit comparison; headless `test_a_counted_control_chart_follows_the_filter` (5 pages, release tier); truth block S08 (Q5708-1, 11 commands, 5 s); `dash_c_qc`'s record added to jsvec.json (8 vectors, nothing else changed).
- Pictures: before/after a filter move and the twin page for cchart, pchart (varying), shewhart, looked at: after equals the twin.  15 pairs of the existing rows re-taken: 13 "cannot be seen (D89)", 2 "no difference".
- Checks: WP-55, WP-56, WP-57 truth whole, program coverage: ALL CHECKS PASSED; shard check, gen_tables check rc 0; the covering Python test files pass.  Not run: full suites, notebook tier, option validation, output record; model/output baselines not re-taken.
- Left: `jsvec add` would also add records for dash_lpoly_fit, dash_lpoly_kw, dash_lpoly_rot, dash_lpoly_se and dash_xacc_put, which the driver calls and the baseline lacks; not added here (the maintainer's word).  The limits' labels under a filter are the page's doubles; Stata's own label can differ in the seventh digit (it counts the mean range in float).  A click on a counted chart's point selects no rows (pick 0), as before.
- Lessons: a stored plot's points hold missing rows (use `_dash_cmd_points_of`); each layer's renderer holds its own copy of the counted source on the page; `jsvec add` adds every missing record, so keep only the new function's.
