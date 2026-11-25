# ARCH-0 report: the baseline, the output record and the metrics

25nov2026, branch `architecture-consolidation`, baseline taken at `965e20a2` (local main).
No product file changed in this package: `dash.ado`, `dash_parse.mata`, `dash_render.py` and `dash.sthlp` are as at `965e20a2`.

## 1. What was built

| File | What it is |
|---|---|
| `scripts/arch/record.py` | The tool: `freeze`, `model`, `check`, `freeze-stata`, `stata`, `check-stata`, `pixels`, `check-pixels`, `stable`, `compare`, `diff` |
| `scripts/arch/normalise.py` | The canonical form of a Bokeh document, digests, page parts, path hiding, the property-level diff |
| `scripts/arch/inputs.py` | The frozen (spec, data) inputs and the every-commit subset |
| `scripts/arch/model.py` | Drawn-model and after-move layers (saved page, served app, both after a move) |
| `scripts/arch/stata.py` | Stata-surface layer: units, do-file, log reader |
| `scripts/arch/pixels.py` | Pixel layer, through the corpus tooling's Chrome export |
| `scripts/arch/metrics.py` | The architecture metrics and the timed guard metrics |
| `scripts/arch/seeded.py` | The seeded-change trial |
| `scripts/arch/baseline/` | The frozen inputs and the four baselines (4.9 MB) |
| `test/test_arch_record.py` | 75 unit tests of the above (74 in the everyday run, about 0.5 s; 1 in the batch tier) |
| `Makefile` | `arch-check-fast`, `arch-check`, `arch-check-stata`, `arch-check-pixels`, `arch-metrics` |

## 2. The inputs of each layer

| Layer | Inputs | Count |
|---|---|---|
| Drawn model (L2) | The mode-parity corpora, frozen as data: `CORPUS` 635, `DATE_CORPUS` 47, `ADO_SCHEME_CORPUS` 4, `MOVE_CORPUS` 303 | 989 entries |
| After a move (L3) | The 303 move entries: the served app after its own callback, and the saved page after its own script run under node | 303 entries, both modes |
| Stata surface (L1) | Corpus examples 339; help example groups 36 (114 commands); self-contained `dash` commands of the certification scripts 875 (249 of them refused); `examples/*.do` 14 | 1,264 units |
| Pixels (L4) | The pages the corpus units wrote (one example is refused by dash, as at baseline) | 338 pages |

Each record entry holds, per part, a digest with callback text and one without, and the notes raised.  A Stata unit holds, per step: return code, displayed lines, `return list`, a digest of every `dash_*` global, and the digests of the page written.

## 3. Repeatability

Each layer was run at least twice on the unchanged tree and the runs compared.

| Layer | Runs compared | Result |
|---|---|---|
| Drawn model and after a move, Bokeh 3.9 | 2 (6 and 4 worker processes) | identical, 989 of 989 |
| Drawn model and after a move, Bokeh 3.8 | 2 | identical, 989 of 989 |
| Stata surface | 2, then 3 more through the checks | identical, except the one example below |
| Pixels | 2 separate Stata runs, then a third through the make target | identical, 338 of 338, except the one example below |

**The one value that varies by design.**  `dash scatter mpg weight, jitter(7)` (help example `help-scatter-8ace7d1a`) has no `jitterseed()`, so it draws different points every run, as twoway does.  Its page and picture digests are marked as varying in the baselines and are not compared; its return code, messages and results are.

**Four places where a page's own listing order differs from run to run.**  Found while making the record repeatable; logged in BUGS.md ("A page lists some of its models in an order that differs from one run to the next", graded S3).  Nothing drawn differs: the two pixel runs came from two separate Stata sessions and gave byte-identical pictures.

| # | Where | Entries affected | Cause |
|---|---|---|---|
| 1 | The width-scale callback's `plots`, `entries` and `follows` lists | 153 of 989 (colour keys, `by()`) | built by walking a set of models |
| 2 | The tools inside each grouped tool of a `by()` graph | `by()` graphs | the same |
| 3 | Which of a `by()` graph's two hover groups comes first in its toolbar | 2 entries seen | the same |
| 4 | Column order of the source a served `link()` group shares | 12, served only | the names pass through a set |

Until they are fixed the record compares these four lists as bags (`normalise.UNORDERED`), so it cannot see a change in their order.  Under the plan's section 4.1 they are to be fixed before ARCH-1 starts; the bag rules are then removed and the baseline re-taken, logged in `BASELINE-CHANGES.md`.

## 4. The seeded-change trial

Ten throwaway changes, one at a time, in a scratch checkout of `965e20a2` (removed afterwards).

| # | Seeded change | Result | Caught by |
|---|---|---|---|
| 1 | A default line width (an area's outline) | caught | every-commit subset, 2 entries |
| 2 | A tick rule (`#n` asks for one tick more) | caught | every-commit subset, 111 entries |
| 3 | One refusal's message | caught | Stata units, 63 |
| 4 | The order of two refusals (the first no longer stops the command) | caught | Stata units, 63 |
| 5 | A legend label (a fitted line's key) | caught | every-commit subset, 11 |
| 6 | A hover field's format | caught | every-commit subset, 40 |
| 7 | A JavaScript rounding step in the filter script (weighted counts) | caught when callback text is compared (115 entries); **missed when callback text is allowed to differ** | see below |
| 8 | A filter mask (the page's range filter drops its end points), callback text allowed to differ | caught | after-move record, 35 |
| 9 | A date format (a month's short name) | caught | every-commit subset, 2 |
| 10 | A KPI statistic (the mean) | caught | every-commit subset, 3 |

**The one gap.**  With callback text allowed to differ, the only thing that can catch a JavaScript change is the page's script actually being run.  No move entry carries weights, so a change on the weighted path was not seen.  This allowance is used only in ARCH-4; ARCH-1, ARCH-2, ARCH-3 and ARCH-5 compare callback text, where seed 7 is caught.  ARCH-4's first task already records input and output vectors for every JavaScript function; it must close this gap (and re-run seed 7) before any JavaScript is regenerated.  I widened what I could now: the saved page's script is run for all 303 move entries, where the mode-parity tests run it for 63.

## 5. Run times (this machine, nothing else running)

| Check | Time | Goal |
|---|---|---|
| `make arch-check-fast` (186 entries, both Bokeh versions) | 28 s | under 60 s |
| `make arch-check` (989 entries under both Bokeh versions, then 1,264 Stata units) | 3 min 16 s | under 10 min |
| of which the Stata units alone (`make arch-check-stata`) | 1 min 39 s | |
| `make arch-check-pixels` (338 pages through headless Chrome) | 9 min 43 s | package close only |

## 6. Baseline metrics (`.archplan/arch_metrics-baseline.json`)

| Metric | Baseline |
|---|---|
| Code lines: `dash.ado` / `dash_parse.mata` / `dash_render.py` | 10,526 / 11,588 / 63,435 |
| Quoted app-text lines in `_generate_app_source_body` | 3,877 |
| Names in the hand-kept copy list | 809 |
| JavaScript lines / functions / same-name twins | 11,645 / 238 / 102 |
| Copies of the graph-option list in `dash.ado` | 7 |
| Copies of the export run | 3 |
| Longest program / longest Python function | 1,762 / 4,047 lines |
| Programs over 200 lines; Python functions of 100 lines or more | 11; 137 |
| Lines naming three or more plot types: ado / Mata / Python | 105 / 110 / 123 |
| Test files / test functions / test lines | 560 / 12,944 / 307,692 |
| Certification scripts / lines | 86 / 123,451 |

Guard metrics (may not worsen by more than 5%):

| Guard | Baseline |
|---|---|
| Build one saved page (`corpus/everything at once`, median of 5) | 0.168 s |
| Build and draw one served app, same entry | 0.177 s |
| Saved page size / generated app size | 2,924,359 / 4,064,091 bytes |
| `dash scatter mpg weight, saving()` in Stata (median of 5) | 0.106 s |

Test cases, test-seconds and whole-run times were not re-measured: they need a run of the whole suite, which is made only on request.  The figures of 13nov2026 stand in the plan (46,322 cases; 4,366 test-seconds; everyday run 284.6 s).

## 7. Where the build differs from the plan's section 3.1

| Plan said | As built | Why |
|---|---|---|
| Baseline under `test/fixtures/arch_baseline/` | `scripts/arch/baseline/` | The fixture guard requires every file under `test/fixtures` to be named by a test; the frozen inputs are tool data |
| L2 uses the `_digest` method of an existing test | A canonical form of its own, in which a model is identified by its content | The existing method drops which model refers to which, and is thrown by the run-to-run orderings of section 3 |
| L1 records the graph JSON and a digest of the data file | A digest of every `dash_*` global (the graph JSON among them) and the digests of the page written, which embeds the data | One capture point covers both |
| L1 input (c): the refused commands of the certification scripts | Every self-contained `dash` command there, refused or not (875; 249 refused) | Accepted commands record the registry JSON, which is the Stata side's output |
| L2 also over the adversarial matrix specs | Not included | Left out to keep the every-commit check short; the adversarial tests themselves are never retired |
| L3 holds the outputs of all 242 JavaScript functions on recorded inputs | Not built here; it is ARCH-4's first task, where the plan also lists it | It is needed only when JavaScript text may differ (section 4) |
| The served document of a real Stata-written spec | Not recorded: an app written by Stata is recorded as written, its text is not compared (it prints sets, so it differs run to run) | The served document is recorded for all 989 frozen specs instead |
| The graph-option list is written 8 times | 7 by count | The eighth mention was not a copy of the list |
| Each package adds a line to ROADMAP.md | Each package writes `.archplan/archN-report.md`; ROADMAP.md gets its entry at ARCH-8 | ROADMAP.md's structure is pinned by tests per numbered work package |

## 8. One thing that went wrong

The first full run of the Stata layer included the help file's example `dash serve, port(5006)`, taken from `dash.sthlp` without filtering.  It started a local server on port 5006 for about eleven minutes, which the project's standing rules forbid.  I stopped the Stata session; the server ended with it and nothing was left listening.  The tool now leaves out, at three points, any command that serves, turns the notebook switch or runs `dash_setup` (`stata.NEVER`: when units are frozen, when a do-file is examined, and when the do-file is written), and four unit tests pin that.  No later run started a server.

## 9. Not verified

- The whole test suite and the certification suite were not run (on request only).  Run for this package: `test/test_arch_record.py` and the repository hygiene tests the new files could affect (`test_test_tiers`, `test_suite_cases_kept`, `test_packaging`, `test_no_secrets`, `test_no_old_interpreters`, `test_private_files`, `test_fixtures_are_committed`, `test_cert_verdict`, `test_floor_matrix`, `test_tracking_documents`, `test_tracker_accuracy_p16`): all green.
- `ruff` is not installed for `/opt/homebrew/bin/python3.14`, so `make lint` was not run over the new files.
- The pixel layer covers the 338 corpus pages only; a served app is never opened in a browser by the record.
- The record was taken on one machine.  A baseline is compared only with a record of the same Bokeh version; nothing was tried on another operating system.

## 10. After the checkpoint (25nov2026)

The four run-to-run orderings of section 3 were fixed the same day, on the maintainer's word, before ARCH-1 (BUGS.md entry closed; `.archplan/BASELINE-CHANGES.md` row 1).  The record no longer treats any list as a bag, and its model and Stata baselines were re-taken; the pixel baseline did not change.  Sections 3 and 7 above describe the record as it was at the checkpoint.
