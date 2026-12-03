# ARCH-8 report: close and hand-over

Date: 03dec2026.  Branch `architecture-consolidation`, merged to local main on 03dec2026 after the full suites passed (section 6).

## 1. Final proof (TR-8.1)

Run on the closing tree, against the `965e20a2` baseline as amended by the fixes logged in `BASELINE-CHANGES.md` (sections 1 to 16; section 17 is the re-take on main, with no record changed).

| Layer | Result |
|---|---|
| Drawn models and after-move models, Bokeh 3.9 | 1,002 entries, identical |
| The same, Bokeh 3.8 | 1,002 entries, identical |
| The page script's functions | identical |
| Stata units | 1,264 units, identical |
| Pictures | 337 of 338 identical; the one that differs is the unseeded `jitter()` example, which differs on every run |

So every difference from `965e20a2` in what dash produces for these inputs is a recorded, intended fix.

The whole-suite run and the certification suite's release tier ran afterwards, on request (section 6).  Not run: the batch tier, the release tier of pytest and the browser tests.  The everyday suite last ran at ARCH-7's split: 24,304 passed in 196 s; the commits since then changed `dash_setup`'s file check, one certification block, two scripts and their tests, each run with its covering tests.

## 2. Final metrics (TR-8.2)

`arch_metrics-arch8.json` against `arch_metrics-baseline.json`.

| Metric | Baseline | At close |
|---|---|---|
| Code lines, `dash.ado` | 10,526 | 10,481 |
| Code lines, `dash_parse.mata` | 11,588 | 11,679 |
| Code lines, renderer | 63,435 | 63,970 |
| Total lines, renderer | 95,036 in one file | 95,098 in 20 files; largest 14,788 |
| Quoted app-text lines | 3,877 | 3,879 |
| Copy-list names | 809 | 754 |
| Copies of the graph-option list | 7 | 1 |
| Copies of the export run | 3 | 2 |
| Longest program | 1,762 (`_dash_process_segment`) | 395 (`_dash_prepare_spec`) |
| Programs over 200 lines | 11 | 14 |
| Longest Python function | 4,047 | 4,049 |
| Python functions | 1,730 | 1,714 |
| Python functions over 100 lines | 137 | 119 |
| JavaScript functions | 238 | 368 |
| JavaScript lines | 11,645 | 14,653 |
| JavaScript functions with a Python namesake | 102 | 58 (none written twice: all are engine pairs) |
| Test files | 561 | 930 |
| Test lines | 308,345 | 328,015 |
| Test functions | 13,012 | 14,289 |
| Certification scripts | 86 | 89 |

The plan's own baseline figures in section 3.2 differ slightly from the baseline file (for example 8 copies of the option list against 7 counted); the file is what was measured.

### Guard metrics (may not get worse by more than 5%)

| Guard | Baseline | At close | Change | Verdict |
|---|---|---|---|---|
| Size of a saved page | 2,924,359 bytes | 2,691,999 | 7.9% smaller | met |
| Size of a generated app | 4,064,091 bytes | 4,152,707 | 2.2% larger | met |
| Time to build one saved page | 0.168 s | 0.176 s and 0.180 s (two runs today) | 4.8% and 7.1% slower | at the limit |
| `dash scatter` in a Stata session (median of 5) | 0.106 s | 0.120 s (measured today) | 13% slower | not met |
| Time for a served app's first answer | 0.177 s | 0.736 s | 4.2 times | not met; the served application is suspended |

The two that are not met came with ARCH-4's option B (the build runs the page's own script through an engine) and ARCH-2's stage hand-overs (4%).  ARCH-4's report gave `dash scatter` as 0.106 to 0.119 s.  No ruling on them is recorded; they are open for the maintainer (section 5).

## 3. Every package's targets

| Package | Target | Baseline | Wanted | At close | Verdict |
|---|---|---|---|---|---|
| ARCH-1 | Live page builders | 2 | 1 | 1 | met |
| ARCH-1 | Active test cases | 46,322 | to be measured | 22,147 in the everyday run then; 24,304 now | met |
| ARCH-1 | Everyday run time | 284.6 s | to be measured | 196 s now (not timed alone at ARCH-1) | met |
| ARCH-1 | Served code removed | 0 lines | 0 lines | 0 lines | met |
| ARCH-2 | Copies of the graph-option list | 8 | 1 | 1 | met |
| ARCH-2 | Copies of the export run | 3 | 1 | 2 | partly met: the per-frame part stays by the ruling of 25nov2026 |
| ARCH-2 | `dash.ado` code lines | 10,528 | down 1,000 to 1,500 | 10,481 | not met: the folds found about 400 repeated lines and the stages gave about 290 back |
| ARCH-2 | Longest program | 1,762 | under 400 | 395 | met |
| ARCH-2 | Edit sites, new graph-wide option | 12 to 14 | at most 6 | 5, then 1 row after ARCH-3 | met |
| ARCH-3 | Edit sites, new per-plot option | 6 to 8 | 1 row | 1 row | met |
| ARCH-3 | Edit sites, new graph-wide option | 12 to 14 | 1 row | 1 row | met |
| ARCH-3 | Hand lists of plot types | 97 + 112 + 92 | under 30 | 7 lists typed by hand | met, on the counter that tells typed lists from generated ones |
| ARCH-3 | Text-pin tests retired | 0 | 1,300 to 1,800 (estimate) | 2 | not met: almost none was made redundant |
| ARCH-4 | Hand-written JavaScript pairs (as re-set 28nov2026) | 136 | 30 to 60 | 0 | met |
| ARCH-4 | Output of converted functions | none | identical | identical but for the 141 entries logged in `BASELINE-CHANGES.md` (at most 1.37e-8 of scale; contour by ruling) | partly met |
| ARCH-4 | Page script no larger | 341,353 characters | no larger | 428,506; the saved page is 7.9% smaller | partly met |
| ARCH-4 | JavaScript lines by hand (original) | 11,522 | down 5,000 | 14,653 | withdrawn 28nov2026 as unreachable |
| ARCH-4 | Tests retired (original) | 0 | 3,000 to 4,000 (estimate) | no total recorded | withdrawn 28nov2026 |
| ARCH-5 | Mapper code lines | 3,186 | down at least 900 | down 885 | partly met: short by 15 |
| ARCH-5 | Near-duplicate mapper pairs | 3 | 0 | 0 | met |
| ARCH-6 | Test lines | 356,164 | down about 18,000 | up 3,004 over all of `test/`; `test_*.py` down 13,931 | not met |
| ARCH-6 | Helper definitions in test files | 5,420 | under 2,500 | 4,695; none written twice | not met; closed so by the maintainer 03dec2026 |
| ARCH-6 | Everyday run time | not recorded | down | 180 s; no earlier time to compare | not shown |
| ARCH-6 | Function map keyed on public stages | every function | public stages | not done | waived by the ruling of 03dec2026 |
| ARCH-7 | Largest source file | 94,652 lines | under 20,000 | 18,366 (`dash.ado`); largest renderer file 14,788 | met |
| ARCH-7 | Tests selectable per module | none | selectable | `scripts/render_parts.py --tests <part>` | met |

### Bugs found and fixed

| Package | Found | Fixed | Note |
|---|---|---|---|
| Before ARCH-1 | 1 | 1 | a page's model order (`BASELINE-CHANGES.md` section 1) |
| ARCH-1 | none logged | | six first-run test failures at the edges of the suspension, all corrected |
| ARCH-2 | 2 | 2 | regressions made and caught on the branch |
| ARCH-3 | 2 | 2 | `clegend()` spellings; `nam()` on kpi and image |
| ARCH-4 | 45 | 44 | counted from BUGS.md entries found 28nov to 01dec2026; the report gives no total.  Open: the served app's contour key ignores `zlabel()`, held until the served application returns (ruling of 02dec2026) |
| ARCH-5 to ARCH-7 | none | | |

## 4. Hand-over (TR-8.3)

- `HANDOVER.md`: for each part of the WP-52 plan the work made out of date, what the plan says, what is now true and what the update must decide; the stale line anchors; other contradictions; the tools left for WP-52.
- `names-moved.md`: 168 names the code defined at `965e20a2` and no longer defines, each with the commit that took it away and that commit's subject.  Of the names the planning files cite, 3 are gone and 310 are still defined.  Built by `scripts/arch/names.py` from the commits.
- ROADMAP.md has its entry.

## 5. Open for the maintainer

1. **The merge** is done (section 6); main is not pushed.
2. **Two guards not met:** `dash scatter` 13% slower in a Stata session, and a saved page's build at the 5% limit.  Accept, or ask for the time back.
3. **Targets not met** (section 3): `dash.ado`'s line count, the test-size targets of ARCH-3 and ARCH-6.  Each was reported at its package's close.
4. **The update of `.ultraplan/`** from `HANDOVER.md`: a separate request.

## 6. The full suites and the merge (03dec2026)

The maintainer asked for the full suites and, if both passed, the merge.

| Run | Result |
|---|---|
| The whole-suite run, 4 min 54 s | pytest 24,305 passed in 182 s on 12 workers; notebook tier 148 passed; certification, default tier, PASS |
| The certification suite's release tier, 6 min 44 s | 21 of 21 scripts passed |

Both passed on `0879ba6f`; the branch was then merged to local main by fast-forward (not pushed).  The baseline is re-taken on main and the code-graph index rebuilt after the merge; `BASELINE-CHANGES.md` section 17 records the re-take.
