# Traceability matrix -- WP-52 to WP-60

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

Rows whose section or mechanism the update withdrew or deferred are marked "withdrawn or deferred (A-nn)" in the Status column; no row was deleted, and no requirement of the maintainer's is dropped except where a ruling (U-1, U-2) says so.  Rows not marked stand as written; where a row names A-1 to A-3, A-5, A-8 or A-9, read the index's update part for what replaced it (A-30, A-28, A-31, A-32).

Built 24nov2026 from `DISCOVERY.md` (51 answers, rulings R1-R13), `RESEARCH.md` (C1-C7), the Phase 4 rulings (P4-1..7), `PRD.md` and the 16 section files.  WP-52's sections are checked task by task; for WP-53 to WP-60 a requirement is "covered" when the outline carries it as a business or technical requirement, a planned section or a W0 measurement (their tasks are written when each outline is expanded).

## Summary

- Requirements from discovery, research and review: 62
- Tasks in the full sections (WP-52): 118, in 32 commits; planned sections in the outlines: 90 (as counted 24nov2026; the counts after the update of 03dec2026 are in each file's header)
- Requirements fully covered: 57
- Requirements covered by a rule that waits for a later measurement or ruling: 5 (marked "Covered, W0")
- Requirements excluded by the maintainer's choice: 5 (listed last; not counted in the 62)
- Tasks beyond requirements (approved as groundwork): 3 groups
- Gaps found and closed in this phase: 2 (A-23, A-24)
- Marked on 03dec2026 as withdrawn or deferred, in whole or in part: requirement rows 8, 34, 42, 43, 44, 46; groundwork rows 1, 2, 3; gap 2

## Requirement-to-plan mapping

| # | Requirement | Source | PRD | Plan | Status |
|---|---|---|---|---|---|
| 1 | New types are first words of `dash` | R1, M1 | 1, 4 | 52-04 EN-1; index A-30 (replaces A-1, A-2) | Covered |
| 2 | `dash graph bar`, `dash graph dot`; `dash bar`/`dash dot` stay twoway | R2, R3, M2 | 4 (names table) | 52-04 EN-1; 52-06; 52-07 | Covered |
| 3 | Stata's shortenings of `graph` before bar and dot | R8 | 4 | 52-01 T-3; 52-04; A-4 | Covered, W0 (spellings measured first) |
| 4 | Every other `dash graph ...` and `dash twoway ...` refused | R3 | 7 | 52-04 (pins that stay); A-4 | Covered |
| 5 | No prefix, companion command, option switch, or user-facing conversion | R4, M3 | 7 | index M3; P4-5 is internal | Covered |
| 6 | histogram/kdensity: bare = twoway, command-only options = command's look | R5, Core 1, M4 | 4 | outline 54 | Covered |
| 7 | lowess/lpoly: the same rule | R7, C1 | 4 | outline 54 | Covered |
| 8 | Existing commands draw exactly as today | Core 1, PRD 8 | 7, 8 | the output record, `make arch-check-fast` in every section's verify (A-33) | Covered; the replay tests (52-04 EN-3, outline 54) are withdrawn or deferred (A-33) |
| 9 | One plan, several WPs, Stata first | Core 1, Prefs 1 | 4 | index overview; PLAN | Covered |
| 10 | All listed Stata commands | Core 1 | 4 | outlines 54-58 | Covered |
| 11 | Further official commands chosen 24nov2026 | R9, C3 | 4 | outlines 54 (pchi, qchi, grmeanby), 55 (npgraph, fracplot, fp plot, quantile-regression plots), 56 (survival diagnostics, stability, Bayesian/local-projection IRFs, tabodds, strate, stci, pkexamine), 57 (DiD, mediation, CATE, LATE, gsdesign, gsbounds, bmagraph) | Covered |
| 12 | All four groups of Bokeh-only types | Core 1 | 4 | outlines 59, 60 | Covered |
| 13 | Same parity standard as twoway; image pairs | Core 2, M6 | 5, 8 | 52-01 T-2; 52-06 GB-6; 52-07 GD-3; each outline's test plan | Covered |
| 14 | Every option Stata accepts | Core 2, M5 | 4 | 52-01 T-4; 52-06 GB-2; 52-07 GD-1; outlines | Covered |
| 15 | Undrawn option: draw and note; listed in help | Core 2, M5 | 4 | 52-06 GB-2; 52-08 DC-2 | Covered |
| 16 | Bokeh-only types: Stata-style syntax | Core 2, M18 | 4 | outline 59 (syntax table for approval at W0) | Covered, W0 |
| 17 | Both user groups served equally | Users | 3 | PRD 3; no design choice favours one | Covered |
| 18 | Model graphs under a filter: kept, marked "not updated" | Users, M8 | 4 | outline 55 ([C] 3.6 mechanism) | Covered |
| 19 | Notebook switch extended as each type lands | Users, M24 | 4 | 52-08 DC-1; each outline's last section | Covered |
| 20 | Official Stata commands only | Users, M25 | 7 | index M25 | Covered |
| 21 | Optional packages through dash_setup | Integration 1, M21 | 6 | outline 60 | Covered |
| 22 | Maps from Stata shape datasets | Integration 1, M22 | 6 | outlines 58 (grmap), 60 (map) | Covered |
| 23 | Tiles off unless named; credit line; help warning | Integration 1, cat 8, M22 | 6 | outline 60; A-20 (no test contacts a service) | Covered |
| 24 | Four network input forms with node and edge attributes | Integration follow-up, M23 | 4 | outline 60 | Covered |
| 25 | Who computes: dash for data, Stata for models | Integration 2, M8 | 6 | 52-05 (data); outlines 54-57 | Covered |
| 26 | Model numbers read from the graph's serset | P4-5 | 6 | outline 55 W0 (mechanism built once) | Covered, W0 |
| 27 | All help in dash.sthlp | Integration 2, M24 | -- | 52-08 DC-2 | Covered |
| 28 | Gallery and guide with each WP | Integration 2, M24 | 4, 8 | 52-08 DC-3; A-19; outlines | Covered |
| 29 | Size caps measured, warn but draw | Edge 1, M12 | 5 | 52-01 T-8; 52-04 EN-3; A-12 | Covered |
| 30 | Existing limits unchanged | C7 | 7 | A-12 | Covered |
| 31 | No overlays of new types | Edge 1, M9 | 4, 7 | 52-04 (refuses `||`); A-15 | Covered |
| 32 | addplot()/plot() accepted and drawn | P4-6 | -- | outline 54 | Covered |
| 33 | by() on every new type | Edge 1, M9 | 4 | 52-04 skeleton; 52-06; 52-07; outlines | Covered |
| 34 | Filters re-calculate data-drawn types | Edge 1, M10 | 4, 5 | 52-05 SE-5; A-32 | Covered for saved pages and notebooks; the served recompute is withdrawn or deferred (A-25) |
| 35 | Groups kept under a saved-page filter, marked when it matters | P4-3 | -- | 52-05 SE-5; A-11 | Covered |
| 36 | Linked selection; click highlights, filters nothing | Edge 1, UX, M10 | 5 | 52-05 SE-4; A-10 | Covered |
| 37 | Highlighted when any member row is selected | P4-4 | -- | 52-05 SE-4 | Covered |
| 38 | Stata's return codes and messages | Edge 2, M7 | 4, 8 | 52-01 T-3; 52-04 (`test_graph_family.cscript`); 52-06 GB-1 | Covered |
| 39 | Same r() and generated variables as Stata, plus r(filename) | Edge 2, M7 | 6, 8 | 52-04 EN-2; 52-06 GB-5; A-14 | Covered |
| 40 | Bokeh-only: Stata's missing-value conventions | Edge 2, M18 | -- | outline 59 | Covered |
| 41 | Bokeh-only: Stata-style return codes | Edge 2, M18 | -- | outline 59 | Covered |
| 42 | Everyday run under five minutes; speed work first; allowance | Quality, M16, P4-1 | 8, 10 | index M16, U-4, A-27 (was 52-01 T-7; 52-02 TS-1, TS-2; A-13) | The speed work, the allowance, trial T-7 and section 52-02 are withdrawn or deferred (A-27); the five-minute rule stands under M16 and U-4 |
| 43 | A type may need Bokeh 3.9, with a message | R12, M17 | 7, 8 | A-28, A-30: the minimum-Bokeh column of `tables/first_words.tsv`, checked where the word is routed (was A-24 in 52-03) | Covered; the mechanism of A-24 (`min_bokeh` on registration) is withdrawn or deferred (A-28) |
| 44 | Saved-page test for every type; subset served/notebook | R13, M15 | 8 | A-26; 52-06, 52-07, 52-08 DC-5; each outline's notebook subset | Saved-page and notebook tests covered; the served subset and every `test_<x>_served.py` are withdrawn or deferred (A-25) |
| 45 | Page opens no slower than today's | Quality | 5, 8 | A-23 (WE.2) | Covered |
| 46 | New files, one set per group | Patterns, M13 | -- | 52-03; PD-52.2 (Stata and Mata files); A-28 (the Python file is a renderer part) | Covered; sibling loading, the registry and `host` are withdrawn or deferred (A-28) |
| 47 | Family scheme entries in every shipped scheme | Patterns, M14 | 4, 5 | 52-06 GB-4 and 52-07 (default scheme); outline 53 (all); A-17 | Covered |
| 48 | Bokeh-only types styled from the active scheme | Patterns, M14 | 5 | outlines 59, 60 | Covered |
| 49 | Executed as WP-31 to WP-51 were | Patterns, M26 | -- | index batches, gates, merge rules | Covered |
| 50 | Bokeh-only type names proposed and approved | Prefs 1 | 4 | PRD section 4 (approved); outline 59 | Covered |
| 51 | Merge to local main after each WP | Prefs 1, M24 | -- | index WE.6 | Covered |
| 52 | Variants are separate type names | Prefs 2, M18 | 4 | outline 59 (donut, stackarea, ...) | Covered |
| 53 | Costly parity: stop and ask | Prefs 2, M6 | 10 | index G1; 52-06 checkpoint; outline 58 first pairs | Covered |
| 54 | dash-only extras on Stata types | Prefs 2, M19 | -- | 52-08 DC-2 (documented as dash's own); outline 60 tools | Covered |
| 55 | One version step per WP | cat 8, M24 | 4 | 52-08 DC-4; index overview | Covered |
| 56 | Hover: group, value with statistic's name, row count | UX, M11 | 5 | 52-05 SE-3 | Covered |
| 57 | `table` lists what is drawn | UX, M11 | 5 | 52-05 SE-3 | Covered |
| 58 | Networks and maps: pan, zoom, hover, select | UX | 5 | outline 60 | Covered |
| 59 | `dash sunflower` = `dash hexbin` | R10, M20 | 2, 4 | outline 59 | Covered |
| 60 | `dash heatmap` | R11, M20 | 7 | outline 59 (W0 research and trial) | Covered, W0 |
| 61 | Notebook: bare histogram/kdensity/lowess/lpoly cell gives the command's picture | P4-7 | -- | outline 54 (marker chosen at W0) | Covered, W0 |
| 62 | WP-57 split in two | P4-2 | 4 | index overview; outline 57 | Covered |

## Tasks beyond requirements (kept as groundwork)

| Group | Why it exists | Verdict |
|---|---|---|
| 52-01 trial runs T-1, T-2, T-5, T-6 | Each decides an architect decision (category axis, image-pair tooling, file loading, click path) before code is written | Kept: needed by M6, M10, M13.  T-5's Python half is withdrawn or deferred (A-28); T-6 is run against the code as it is now (A-32) |
| 52-03 loader and served-app emission | M13 cannot be met without it (research C6) | Withdrawn or deferred (A-25, A-28): the sibling loader is not written (a new part needs none) and served emission waits for the served application's return.  52-03 keeps the new part and the Stata file set |
| 52-08 help corrections of sentences that become false | Honesty of the help; pinned by tests | The corrections are kept as work; the tests of help wording are withdrawn or deferred (A-26) |

## Excluded by the maintainer

| Item | Ruling |
|---|---|
| H2O graphs (`h2omlgraph`, `h2omltree`) | C4: "no h2o related graphs will be supported" |
| `palette`, `ml graph`, `ml plot`, rreg's graph | C5: not chosen |
| Community-written commands | Users batch |
| GeoJSON input, other map projections, paid tile services | Integration batch 1, category 8 |
| Business model | Not applicable |

## Gap resolution log

| # | Type | Description | Resolution | Date |
|---|---|---|---|---|
| 1 | Missing requirement | Page-open time per WP had no task | A-23: WE.2 measures it | 24nov2026 |
| 2 | Missing mechanism | Bokeh 3.9 allowance had no mechanism | A-24: `min_bokeh` on registration; withdrawn or deferred (A-28) on 03dec2026, the floor now being a column of the first-word table (A-30) | 24nov2026 |
