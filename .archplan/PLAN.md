# Architecture consolidation plan (ARCH-0 to ARCH-8)

Written 25nov2026 on branch `architecture-consolidation`, cut from `965e20a2` (local main).
This plan is separate from `.ultraplan/` (WP-52 to WP-60) and changes nothing in it.

**Sequence (maintainer's decision, 25nov2026): the whole of this plan is carried out before any task of the WP-52 to WP-60 plan starts.**  No WP-52 section is executed while a package here is open.  The architecture work will make parts of `.ultraplan/` out of date; that is accepted.  `.ultraplan/` is updated afterwards, in its own step and on the maintainer's request, from the hand-over record that ARCH-8 writes.

## 1. Purpose

Make dash smaller, easier to maintain and extend, and cheaper to test, with **no change to anything a user can see**: every command accepted today is accepted, every refusal gives the same message and return code, every saved page, served app and notebook cell draws the same picture and behaves the same after a filter, selection, zoom or pan.

A consolidation commit never fixes a bug and never adds a feature.  **A bug found on the way stops the consolidation: it is logged in BUGS.md and corrected, in commits of its own, before the architecture work moves forward** (maintainer's ruling, 25nov2026; the procedure is section 4.1).  A bug left in place could be built into the consolidated code or hide a difference between two copies that are about to be merged.

## 2. What the review found (the starting point)

All figures are static counts at `965e20a2`.

| Area | Finding | Size today |
|---|---|---|
| Served app | `ServerAppBuilder._generate_app_source_body` holds Python stored as text that assembles the page a second time, beside `DashRenderer` | 3,853 quoted lines; 21 top-level and 57 nested functions |
| Served app | A hand-kept list of the functions copied into every app (`_glyph_layer_lines`, `_shared_stat_lines`), patched by `_supply_missing_constants` | 808 names, about 1,400 lines |
| Saved page | JavaScript in Python strings; many functions are hand-written twins of Python ones | 11,522 lines, 242 functions, 102 same-name twins |
| Stata side | The graph-option name list is written out in full | 8 copies in `dash.ado` |
| Stata side | The data export run is written three times (`_dash_render_immediate`, twice in `_dash_prepare_spec`) | about 25 calls each |
| Stata side | Six programs hold 6,628 lines (`_dash_process_segment` 1,762, `_dash_plot` 1,400, `_dash_prepare_spec` 1,312) | 53% of program lines in 11 programs |
| Options | No single definition; a new per-plot option needs 6-8 edits on the Stata side, a graph-wide one 12-14 | about 250 options |
| Plot types | No single table; hand lists of types across three languages | about 300 lists |
| Mappers | 44 `map_*` methods, hand-coded; 31% of code lines repeat across mappers | 5,395 lines |
| Tests | Cases that only check that two copies agree | at least 31% of 46,322 |
| Tests | `test_mode_parity.py` | 11,096 cases, 346 test-seconds |

## 3. The two proofs every package must give

### 3.1 Proof that output did not change: the output record

ARCH-0 builds a tool that records what dash produces for a fixed set of inputs, once at `965e20a2` (the baseline) and again after every change.  A change passes only when the new record equals the baseline, except where the package's own "allowed to differ" list says otherwise.  The record has four layers.

| Layer | What is recorded | Inputs | How it is compared | Proves |
|---|---|---|---|---|
| L1 Stata surface | For each command: return code; every line dash displays (notes, errors); `return list`; the graph JSON held in `$dash_json_<name>`; a digest of the data file dash writes; for `dash build`, the spec file | (a) the 339 corpus examples; (b) the help examples (`test/help_examples.py`); (c) every `dash` command in the certification scripts that is expected to be refused; (d) `examples/*.do` | Text equality, byte for byte, after replacing temporary paths and the session token with fixed words | The Stata and Mata side accepts, refuses, says and writes exactly what it did |
| L2 Drawn model | For each spec: the saved page's Bokeh document with ids removed and buffers unpacked (the existing `_digest` method in `test/test_date_axis_residuals.py`), once with callback code kept and once with it masked; the served app's document the same way; the warnings raised | `CORPUS`, `DATE_CORPUS` and `ADO_SCHEME_CORPUS` of `test/test_mode_parity.py`; the specs L1 captured; the adversarial matrix specs | Digest equality; on a mismatch the tool prints a property-level diff of the two documents | Every glyph, axis, legend, title, tool, widget and data column is the same in both modes |
| L3 Behaviour after a move | For each move in `MOVE_CORPUS` (filter change, selection, zoom): the served app's document after the move; the saved page's JavaScript outputs run under node through `test/js_runner.py`; and, for every one of the 242 JavaScript functions, its outputs on recorded input vectors | `MOVE_CORPUS`; the input vectors the existing twin tests use | Digest equality for documents; bit equality for numbers; text equality for formatted strings | Refits, re-counts, tick finishing, key re-levelling and formats give the same numbers and text |
| L4 Pixels | For each corpus example: dash's normalised SVG and drawn-view dump as `scripts/corpus/dash_run.py` exports them through headless Chrome | the 339 corpus examples | Byte equality of the normalised SVG and view dump | The picture in a real browser is the same |

Rules for the record:

- Records are taken under both interpreters dash is tested on (Bokeh 3.8 under `/opt/anaconda3/bin/python3`, Bokeh 3.9 under `/opt/homebrew/bin/python3.14`) and stored per Bokeh version.  A record is compared only with the baseline of the same version.
- Only digests and small text are committed (`test/fixtures/arch_baseline/`).  Full documents stay in an uncommitted run folder and are rebuilt from the baseline commit when a diff is needed.
- "Allowed to differ" is stated per package before work starts, never added after a mismatch.  The standing entries are: the generated `app.py` text (ARCH-1; its drawn document and its behaviour may not differ) and callback code strings (ARCH-4; L2 is then compared with code masked, and L3 carries the proof).
- A mismatch stops the task.  A mismatch caused by a consolidation commit is resolved by changing the code back, never by re-taking the baseline.
- The baseline changes in two cases only: (1) a bug fix made under section 4.1, where exactly the entries the fix is expected to change are amended and the amendment is logged; (2) main moves for another reason (a merge), where the baseline is re-taken on the unmodified merged main.

How often each layer runs (project rule: whole suites only when the maintainer asks):

| When | What runs | Target time |
|---|---|---|
| Every commit | `make arch-check-fast`: L2 on a fixed subset of about 60 specs (one per plot type plus each cross-cutting feature), and L1 for the commands whose programs the commit touched | under 60 s |
| End of each task group | `make arch-check`: L1, L2, L3 in full | measured at ARCH-0; goal under 10 minutes |
| Close of each package, on the maintainer's request | L4 (`make corpus` then the comparison), `make test-all`, `make cert-release`, the browser tests | as today |

**As built (ARCH-0, 25nov2026).**  The tool is `scripts/arch/record.py`; the baseline is under `scripts/arch/baseline/`.  Where the build differs from the table above (the baseline's place, the canonical form of a document, what the Stata layer captures, the JavaScript function vectors left to ARCH-4, the four run-to-run orderings compared as bags until they are fixed, the one unseeded `jitter()` example marked as varying), `.archplan/arch0-report.md` section 7 lists each difference and its reason; that report governs.  Measured times: every-commit check 28 s; full check 3 min 16 s; pixels about 10 min.  The make targets are `arch-check-fast` (drawn models of 186 entries under both Bokeh versions; no Stata), `arch-check` (all entries under both, then the Stata units), `arch-check-stata`, `arch-check-pixels` and `arch-metrics`.

### 3.2 Proof that the change is an improvement: the metrics file

ARCH-0 also builds `scripts/arch/metrics.py`, which writes `arch_metrics.json`.  It is run at the start and end of each package and the two files are committed with the package's closing commit.  A package closes only if its own target metrics moved the right way and no guard metric got worse.

| Metric | How it is counted | Baseline |
|---|---|---|
| Source lines, code only, per file | lines that are not blank, comment or docstring | `dash.ado` 10,528; `dash_parse.mata` 11,617; `dash_render.py` to measure |
| Quoted app-text lines | string-literal lines inside `_generate_app_source_body` | 3,853 |
| Copy-list names | names in `_glyph_layer_lines` and `_shared_stat_lines` | 808 |
| JavaScript twin functions | JavaScript functions with a hand-written Python counterpart (twin registry, ARCH-4) | 102 by name; true count to measure |
| Copies of the graph-option list | occurrences of the list in `dash.ado` | 8 |
| Copies of the export run | call sequences matching the run | 3 |
| Longest program / function | lines | 1,762 / 4,047 |
| Edit sites for a new per-plot option | the trial in ARCH-3: add a throwaway option on a scratch branch and count the hunks | 6-8 |
| Edit sites for a new graph-wide option | the same | 12-14 |
| Hand lists of plot types | non-comment lines naming three or more plot types | 97 ado, 112 Mata, 92 Python |
| Test files, test cases, test-seconds | `pytest --collect-only -q` and `scripts/suite_profile.py` (on request) | 560 files; 46,322 cases; 4,366 test-seconds |
| Everyday run time | `make test`, wall clock (on request) | 284.6 s |
| Certification time | sum over sessions (on request) | about 1,700 s |

Guard metrics (may not get worse by more than 5%, measured at ARCH-0 and at each package close): time to build one saved page; time for a served app to answer its first request; size of a saved page; size of a generated app; time for `dash scatter` to return in Stata.

## 4. Rules for every task

1. One kind of change per commit: move, rename, merge two copies, or delete dead text.  Never mixed with a behaviour change.  A bug fix is a behaviour change: it has its own commits and follows section 4.1.
2. `impact` on every symbol before it is edited; `detect-changes` before every commit; a HIGH or CRITICAL result is reported before the edit.
3. `make arch-check-fast` green before every commit; the commit message names the layers that ran.
4. Tests are retired only by the protocol in section 5.
5. Stata runs only as `arch -arm64 /usr/local/bin/stata-mp -b do <file>.do`, through `scripts/stata_slot.sh`, with `$dash_nobrowser` set.  Python is `/opt/homebrew/bin/python3.14` or `/opt/anaconda3/bin/python3`.
6. Work is committed to `architecture-consolidation` (or a branch cut from it per package) and merged to local main with `git checkout main && git merge --ff-only <branch>` when the maintainer says so.
7. Every new function gets a unit test (project rule 3).  The function map is updated in the commit that adds, merges or removes a function.
8. No user-visible text changes: help, messages and CHANGELOG entries for users stay as they are.  Each package writes its report as `.archplan/archN-report.md`; ROADMAP.md, whose structure is pinned per numbered work package, gets its entry at ARCH-8.

### 4.1 Bugs found during the work

**What counts as a bug.**  Anything dash does today that is wrong, whether or not a test pins it: a result that differs from twoway's measured output or from what the help states; a wrong return code or message; an error where there should be none; and, most often in this work, **two copies that disagree** (the saved page against the served app; the page's JavaScript against the Python; Mata against Python; one copy of the export run against another).  A difference of the kinds already ruled as not to be fixed (D88: version-only differences; D89: differences too small to see) is logged and closed under that ruling, and is not a bug to correct.

**Procedure.**  From the moment a bug is found:

1. **Stop.**  The consolidation task in hand is paused at its last commit that passed the check.  Uncommitted consolidation edits are set aside (stashed), not committed with the fix.
2. **Log.**  An entry is added to BUGS.md with the command that shows it, what dash does, what is correct and how that is known.  For a drawn difference the entry carries the image pair and its measurement (`scripts/corpus/pairs.py`), as every drawn difference does.
3. **Decide what is correct.**  twoway's measured output decides for anything twoway draws; the help decides for dash's own features.  When two copies disagree and neither source settles which is right, the maintainer rules before any fix is written.
4. **Test first.**  A regression test that fails on the bug is written and seen to fail before the fix (project rule 7).
5. **Fix**, in commits of its own, on the consolidation branch.  The fix is made in every copy that still exists, so the copies agree afterwards.  No consolidation edit rides along.
6. **Verify.**  The regression test passes; the tests covering the changed code pass; the full output record is run.
7. **Amend the baseline.**  The record after the fix is compared with the baseline.  The differences must be exactly the inputs the bug affects, changed in the way the fix intends, and nothing else.  Those entries are replaced in the baseline, and `.archplan/BASELINE-CHANGES.md` gains a row: BUGS.md entry, fix commit, inputs whose record changed, old and new digest, and one line on why each change is the intended one.  An unexpected difference means the fix is wrong or too wide; it is corrected before the baseline is amended.
8. **Close** the BUGS.md entry with its resolution, pin and closing commit.
9. **Resume.**  Only then does the paused task continue, re-applied on top of the fix and checked against the amended baseline.

**Consequences for the packages.**

- When two copies cannot be merged with an identical record, the reason is found first.  If the reason is a bug (the copies disagree and one is wrong), it is fixed under this procedure and the merge is then tried again.  The stop rules in section 6 ("stays as it is") apply only when the copies differ for a reason that is correct in both (for example, code that is rightly served-only).
- A bug in code a later package will consolidate is fixed when it is found, not deferred to that package.
- A bug whose fix is large, or whose correct behaviour needs a ruling, is reported to the maintainer at once; the consolidation stays paused in the area the bug touches until it is fixed.  Work that does not touch the affected code (for example ARCH-2 while an ARCH-1 bug is open) may continue.
- A fix that changes what a user sees has its CHANGELOG line; one that does not (a page's internal order) is recorded in BUGS.md and `.archplan/BASELINE-CHANGES.md` alone.  The rule that consolidation changes no user-visible text (rule 8) applies to consolidation commits only.
- The count of bugs found and fixed, per package, is reported at each package close and in the ARCH-8 hand-over.

## 5. How tests are retired

A test may be removed only when all four hold:

1. The consolidation it depends on has landed and passed `make arch-check` and, on request, the full suites, **with the test still present and green**.
2. The duplication it guarded no longer exists, shown by a test that would fail if it came back (for example: the function the served app calls **is** the function the saved page calls, checked by identity; a generated list equals its source table).
3. What it protected for the user is still protected by a named test that stays (the record lists old test, reason it existed, replacement).
4. The maintainer has approved the package's retirement list.  `test/test_suite_cases_kept.py` is re-frozen once, in the package's closing commit.

Never retired, whatever the architecture: comparisons with Stata-measured twoway truth; security, escaping and real-serve tests; the Stata certification of the command surface; one real-browser path per mode; the regression test of every reported bug.

## 6. Packages

The order is in section 7; every package is finished before WP-52 starts.  Each package below gives user stories, business requirements, technical requirements, tasks, its improvement targets, its unchanged-output proof, its test plan and its risks.

---

### ARCH-0: baseline, record tool and metrics (no product change)

**User stories**
- As the maintainer, I can run one command and learn whether a change altered anything dash produces.
- As a developer, when the check fails I am shown which graph and which property differ.

**Business requirements**
- BR-0.1 No consolidation work starts until the baseline exists and the check has been shown to catch seeded changes.
- BR-0.2 The check is fast enough to run on every commit.

**Technical requirements**
- TR-0.1 `scripts/arch/record.py` with sub-commands `stata`, `model`, `moves`, `pixels`, `compare`.  It reuses, and does not copy: `scripts/stata_slot.sh`, `scripts/corpus/extract.py` and `dash_run.py`, `test/js_runner.py`, `conftest.render_models`, `conftest.load_app`, the `_digest` method.
- TR-0.2 L1 capture: a generated do-file per chunk runs each command under `capture noisily` inside a log, then writes `_rc`, `return list` and each `$dash_json_<name>` to files.  One Stata session per chunk, at most the slot count at once, each with its own `STATATMP`.
- TR-0.3 Normalisation is one function per layer with its own unit tests: temporary paths, tokens, dates in file headers.  Nothing else is masked.
- TR-0.4 `scripts/arch/metrics.py` writes `arch_metrics.json`; every metric in 3.2 has a unit test on a small fixture.
- TR-0.5 Make targets `arch-check-fast`, `arch-check`, `arch-metrics`.  None is part of `make test`, so the five-minute limit is untouched.
- TR-0.6 The plan folder `.archplan/` is added to the development-only directory list in `test/test_packaging.py` if a hygiene test objects to it.

**Tasks**
1. Write the record tool and its unit tests (L2 first, then L1, L3, L4).
2. Take the baseline at `965e20a2` under both interpreters; take it a second time; the two must be identical (proves the record is repeatable).  Any input that is not repeatable is listed and removed from the record, with the reason.
3. Seeded-change trial: apply ten small throwaway changes, one at a time, on a scratch branch and confirm the check goes red for each: a default line width, a tick rule, one refusal's message, the order of two refusals, a legend label, a hover field, a JavaScript rounding step, a filter mask, a date format, a KPI statistic.  A seeded change the check misses means the record is widened before ARCH-1 starts.
4. Measure the run time of both targets and the guard metrics; write the baseline `arch_metrics.json`.
5. Maintainer checkpoint: the baseline report (inputs per layer, run times, the ten seeded changes and what caught each).

**Improvement targets**: none; this package adds tooling.  **Unchanged-output proof**: no product file changes (`git diff --stat 965e20a2 -- dash.ado dash_parse.mata dash_render.py dash.sthlp` is empty).
**Test plan**: unit tests for each normaliser and metric; the repeatability run; the seeded-change trial.
**Risks**: a record that is not repeatable (ids, dictionary order, timing text): found in task 2.  L1 over the refusal commands may be slow: chunked across sessions, measured in task 4.

---

### ARCH-1: the served application is suspended

Rewritten a second time on 25nov2026.  History: the first version (fold two builders, both records identical) is at `64dd5350`; the second (one page for every format, `dash serve` returning the saved page) is at `274db527` and is kept, as written, in `.archplan/served-revival.md` as the starting point for when the served application is taken up again.

**The decision (maintainer, 25nov2026)**

1. The served application is dropped for now and revisited later.
2. None of its code is removed.
3. `dash serve` returns an error for the time being; `dash build, server` does too (it writes the same application).
4. Every test of the served application is deactivated, except the test that the error is given.
5. The architecture record keeps drawing the served app as the one guard on the dormant code.

**What this does to the consolidation**

There is one live builder, `DashRenderer`.  The saved page and the notebook are the product's formats.  The 19 parts the served builder builds differently (`.archplan/arch1-inventory.md`) are not converged: they sit in dormant code.  ARCH-1 therefore folds nothing; its gain is the tests that no longer run and the single live route later packages work on.

**User stories**
- As a user, `dash serve` and `dash build, server` tell me at once, in one line, that the served application is not available and what to use.
- As a user, the saved page and the notebook work exactly as before.
- As the maintainer, the served code is still there, unchanged, and a check tells me if later work alters what it draws.
- As a developer, the everyday test run no longer spends time on a format that is not offered.

**Business requirements**
- BR-1.1 `dash serve` stops with r(199) and `dash build, server` with r(198), each with a fixed message, before anything is read, written or started.
- BR-1.2 The saved page is identical to the baseline (drawn model, after a move, pixels); the Stata surface is identical for every command that does not build or serve an app.
- BR-1.3 No served code is removed or changed: `dash_render.py` is untouched by this package, and `dash.ado` gains only the refusal.
- BR-1.4 Served tests are deactivated, not deleted, behind one switch, `DASH_SERVED_TESTS=1`, in both the Python and the certification suites.  A deactivated test is reported as suspended or deselected, never as passed.
- BR-1.5 The help says, at the syntax, the option and the section, that the served application is not available in this version.

**Technical requirements**
- TR-1.1 `_dash_served_suspended` in `dash.ado`, called first thing by the `serve` branch of the dispatcher and by `_dash_prepare_spec` when `server` is given to `dash build`.
- TR-1.2 `test/test_served_suspended.cscript` (SUS-01 to SUS-05) is the one active served test: both refusals, their codes and messages, no file written, the registry untouched, the saved page still written.
- TR-1.3 Python tests: a `served` tier in `test/conftest.py`, its members found by a committed scanner and listed in a committed file a guard test keeps current; deselected at collection unless the switch is on; a run-time check fails any test that builds the app without being listed.
- TR-1.4 Certification: scripts wholly about the served application are left out of every tier unless the switch is on, and are reported as suspended; served blocks inside other scripts run only under the switch.
- TR-1.5 Coverage maps keep their served entries; the programs and functions whose only tests are suspended are a named "dormant served" set, checked by a test.
- TR-1.6 The record: its served-document and served-after-move layers stay and must stay identical through every later package.  Its Stata-surface baseline is re-taken for the commands that now refuse (row in `BASELINE-CHANGES.md`).

**Tasks**
1. *(done)* Trial 1-T1 and the inventory.
2. The refusal, test first (TR-1.1, TR-1.2).
3. Deactivate the served tests, Python and certification (TR-1.3 to TR-1.5).
4. Help notices (BR-1.5).
5. Re-take the Stata-surface baseline; confirm the model and after-move baselines are unchanged.
6. On request: `make test-all` and `make cert-release` with the switch off, to prove nothing active fails and to measure the new run times; one run with the switch on, to prove the deactivated tests still pass against the unchanged served code.
7. Metrics: active test cases, test-seconds and run times before and after.

**Improvement targets**

| Metric | Baseline | Target |
|---|---|---|
| Live page builders | 2 | 1 |
| Active test cases | 46,322 (13nov2026) | to be measured at task 6 |
| Everyday run time | 284.6 s (13nov2026) | to be measured at task 6 |
| Served code removed | 0 lines | 0 lines (by decision) |

The code-size targets of the earlier versions (app text, copy list) no longer apply: the code stays.

**Unchanged-output proof**: the drawn-model and after-move records identical in both Bokeh versions, served layers included; the Stata surface identical except the units that build or serve an app, which now record the refusal; pixels at close.

**Risks**
- Dormant code decays: a later package changes shared code and the served app breaks unseen.  Mitigation: the record's served layers on every commit (TR-1.6); the switch-on run at each package close, on request.
- A served test is missed and keeps running, or a saved test is deactivated by mistake.  Mitigation: the scanner's guard, the run-time check, and collection counts compared with the switch on and off.
- The help still describes the served application at length.  Mitigation: the notices of BR-1.5 say plainly it is unavailable; the description is kept for the return.

**To bring the served application back**: remove the two calls of `_dash_served_suspended`, set `DASH_SERVED_TESTS=1` as the default, remove the help notices, and start from `.archplan/served-revival.md`, whose design (one page for every format) the maintainer's rulings of 25nov2026 on the 19 parts already settle.

---

### ARCH-2: staged Stata side

**User stories**
- As a developer, a new graph-wide option is added to one list, and a data-export fix is made once.
- As a developer of the new graph families, I can call the graph-wide stages without copying `_dash_plot`.

**Business requirements**
- BR-2.1 Every command gives the same return code, the same displayed lines in the same order, the same `r()` and the same JSON bytes.
- BR-2.2 The order in which refusals are checked does not change.

**Technical requirements**
- TR-2.1 One program or Mata function returns the graph-option name list; the 8 copies call it.  The list is first proved identical across the 8 copies by a script.
- TR-2.2 The five `_dash_parse_varpart_*` programs become one taking the variable-list specification; the `_dash_refuse_jit/asp/nam` trio becomes one taking the abbreviation list.
- TR-2.3 The `sreturn local` blocks (about 350 lines) become loops over name lists.
- TR-2.4 One `_dash_export_frame` program replaces the three copies of the export run, with a parameter for which graphs it covers.  Before folding, the three copies are diffed step by step and every difference in order or content is written down; a difference that changes output is kept as a parameter.
- TR-2.5 `_dash_plot` and `_dash_process_segment` are split into named stages (accumulate, merge, validate, write) called in today's order.  No statement moves across a refusal.

**Tasks**
1. The smallest folds first: option list (TR-2.1), varpart, refuse trio.  Gate after each: L1 for the touched programs.
2. `sreturn` loops.
3. Export run: the diff table, maintainer checkpoint, then the fold.
4. Stage split of `_dash_process_segment`, then `_dash_plot`, one stage per commit.
5. Package close: full L1; on request `make cert` and `make cert-release`; metrics.

**Improvement targets**

| Metric | Baseline | Target |
|---|---|---|
| Copies of the graph-option list | 8 | 1 |
| Copies of the export run | 3 | 1 |
| `dash.ado` code lines | 10,528 | down by 1,000-1,500 |
| Longest program | 1,762 | under 400 |
| Edit sites, new graph-wide option | 12-14 | at most 6 (the rest falls in ARCH-3) |

**Unchanged-output proof**: L1 in full, byte for byte, including refusal text and order; L2 over the specs L1 captured (the JSON is identical, so the drawing is).  Nothing is allowed to differ.
**Test plan**: unit certification blocks for each new program; the existing certification scripts unchanged; no test retired in this package.
**Risks**
- A moved statement changes which refusal a user sees first.  Mitigation: TR-2.5 and the refusal commands in L1.
- Macro handling of user text (by-value reading in Mata) is broken by a loop.  Mitigation: the adversarial and escaping scripts run for every commit that touches text handling.
- **Stop rule**: any program whose fold cannot give an identical L1 is left as it is.

---

### ARCH-3: one option table and one plot-type table

**User stories**
- As a developer, I add an option or a plot type by adding one row.
- As the maintainer, the help's option lists and the code cannot drift apart.

**Business requirements**
- BR-3.1 Accepted spellings, minimum abbreviations, value checks, messages and applicability by plot type are unchanged.
- BR-3.2 The tables are the only hand-edited source; everything else that lists options or types is generated and guarded.

**Technical requirements**
- TR-3.1 Two data files under `tables/`: options (name, minimum abbreviation, per-plot or graph-wide, value kind and bounds, plot types it applies to, merge rule on repeat, style-list flag, dropped-under-`p()` flag) and plot types (name, abbreviation, family, variable count and kind, time-series, weights, capability flags).
- TR-3.2 Phase A (describe): the tables are written to match today's code, and one test proves every existing hand list equals what the table gives.  No product code changes.  This replaces text-pin tests one for one.
- TR-3.3 Phase B (generate): a generator in `scripts/` writes each consumer between marker comments, as `scripts/gen_twoway_takes_table.py` already does for one Mata table: the `syntax` option strings (split across statements as today, since `syntax` limits the count), the `sreturn` name lists, the JSON key list, the `_dash_option_rules` rows, the Mata sub-option tables and their Python twins, the Python type sets, the help's option lists.  **The first generation of each consumer must produce the existing text exactly**, so the commit that switches a consumer to generated text has an empty diff inside the markers.
- TR-3.4 A drift-guard test fails when a generated block differs from what the generator gives.
- TR-3.5 The roughly 300 hand type lists are handled one at a time: derive from flags, prove set equality with the hand list, then replace.  A list that cannot be expressed by flags gets its own named flag; it is not approximated.

**Tasks**
1. Tables written; Phase A agreement test green.
2. Edit-site trial before: add a throwaway option on a scratch branch, count hunks (baseline for the metric).
3. Phase B per consumer, in order of risk: Python type sets, Mata tables, JSON key list, rules rows, `sreturn` lists, `syntax` strings, help lists.
4. Type lists (TR-3.5), in batches by file.
5. Edit-site trial after; retirement list (the ado, Mata and help text-pin tests the drift guard replaces); package close.

**Improvement targets**

| Metric | Baseline | Target |
|---|---|---|
| Edit sites, new per-plot option | 6-8 | 1 row, plus the drawing code |
| Edit sites, new graph-wide option | 12-14 | 1 row, plus the drawing code |
| Hand lists of plot types | 97 + 112 + 92 | under 30 in all |
| Text-pin test cases retired after approval | 0 | 1,300-1,800 (estimate) |

**Unchanged-output proof**: empty diff inside markers at each first generation; L1 in full (accept and refuse, every abbreviation); L2.  Nothing is allowed to differ.
**Test plan**: Phase A agreement test; drift guard; unit tests of the generator; the abbreviation and option-validation scripts unchanged.
**Risks**
- The hand lists differ slightly because each was measured against twoway separately; a table that smooths them changes behaviour.  Mitigation: TR-3.5, set equality per list.
- The note in `dash.ado` forbidding `scripts/regen_option_surface.py` over the per-plot list: the reason is read and recorded before the `syntax` strings are generated; if it still holds, that consumer stays by hand and is covered by Phase A only.
- **Stop rule**: a consumer whose first generation cannot reproduce the existing text stays by hand under the Phase A test.

---

### ARCH-4: one definition of what is recomputed after a move

Note of 25nov2026: the served application is suspended (ARCH-1).  Where this package says "both modes" or "the served app", the live pair is the page's script against the Python that first draws the layer; the dormant served callbacks are held unchanged by the record's served layers.  Tasks and proof are reviewed when this package starts.

**User stories**
- As a developer, I write an estimator, a format rule or a tick rule once, and the saved page and the served app both use it.
- As a user, moving a filter gives the same numbers saved and served, as today.

**Business requirements**
- BR-4.1 Every number and every formatted string after a move is bit for bit what it is today, in both modes.
- BR-4.2 The saved page stays self-contained and needs nothing beyond a browser.

**Technical requirements**
- TR-4.1 A twin registry: every JavaScript function with a Python counterpart is listed with its partner (the 102 same-name pairs plus the pairs under different names).  One parametrized test replaces the per-pair twin classes whatever route follows.
- TR-4.2 Trial 4-T1 on three pairs of different kinds (`dash_wls`, `dash_fmt_calendar`, `dash_cvar_relevel_bins`): write the Python in a restricted form (numbers, lists, loops, the maths functions both languages share) and generate the JavaScript from it with a small translator in `scripts/`.  Success means the generated JavaScript gives bit-identical outputs to today's JavaScript on the recorded inputs **and** the Python gives bit-identical outputs to today's Python.
- TR-4.3 If the trial succeeds: pairs move to the generated route family by family (fits, formats, date ticks, axis finishing, key re-levelling), each generated block committed with a drift guard.  If it fails for a family, that family keeps both hand copies under the registry test.
- TR-4.4 The package leaves a written rule for later work, recorded in the ARCH-8 hand-over: a graph type added after this plan adds no hand-written JavaScript twin; its recount after a move goes through the route this package establishes (generated from one definition, or, if trial 4-T1 fails, registered in the twin registry under the single test).

**Tasks**
1. Registry and the single parametrized twin test; record input and output vectors for all 242 JavaScript functions (part of L3).
2. Trial 4-T1; maintainer checkpoint with the result and the proposed family order.
3. Families in order of size and simplicity; one family per commit group; gate L3 after each.
4. Retirement list: `test_js_fit_refit.py` twin cases, the per-pair twin classes, after-move classes that only compare the two copies.

**Improvement targets**

| Metric | Baseline | Target |
|---|---|---|
| Hand-written JavaScript twin functions | 102 or more | under 20 |
| JavaScript lines kept by hand | 11,522 | down by 5,000 or more, if the trial succeeds |
| Test cases retired after approval | 0 | 3,000-4,000 (estimate) |

**Targets as measured (28nov2026, after trial 4-T1 and the date family).**  The targets above were written before any code was run and are not reachable.  The registry holds 136 pairs, not 102; about 95 script functions write Bokeh models directly and cannot be generated, so their pairs stay by hand.  The targets this package is held to are: hand-written pairs from 136 to between 30 and 60 (120 after the date family); every generated function's output identical to the hand-written one's on its recorded vectors and on an old-against-new comparison; the page's script no larger than before.  Hand-kept JavaScript lines fall only where a function is generated: the generated text is about as long as the hand text, so the page does not shrink; one text is maintained where there were two.

**Unchanged-output proof**: L3 bit equality for every function and every move; L2 with code masked (identical); L4 and the browser move tests at close.  Allowed to differ: callback code strings.
**Test plan**: the registry test; translator unit tests; drift guard; the real-browser move tests unchanged.
**Risks**
- Bit-exact agreement with Stata rests on hand-tuned code in each language (integer rounding, float text).  Mitigation: the trial picks the three hardest kinds first; a family that cannot be bit-identical stays by hand.
- A translator is new code to maintain.  Mitigation: it handles only the restricted form; anything outside it is refused at build time, not translated loosely.
- **Stop rule**: if trial 4-T1 fails on all three pairs, the package ends after task 1 (registry and single test only).

#### ARCH-4, option B: the page's library is the one definition (chosen 01dec2026)

The maintainer chose option B on 01dec2026 ("Implement option B"), after trials 4-T2 and 4-T3 (`.archplan/arch4-trial-4T2.md`, `.archplan/arch4-trial-4T3.md`).  It replaces task 3's route for every pair still written by hand: a rule the page recomputes after a move is written once, in the saved page's JavaScript, and the build computes the first draw by calling that JavaScript through an engine embedded in Python (mini-racer, V8).  Python keeps only what the page cannot do: asking Stata for its ticks, reading options and the dataset, printing notes, and writing the Bokeh models.

**Measured before planning (01dec2026, scripts in the session's scratch folder).**
- A call from Python into the engine costs 0.10 to 0.17 ms whatever it computes (the engine runs on a thread of its own and every call crosses to it); today's Python format call costs 3 µs.  So the build calls the library per job (a layer's fit, an axis, a column), never per value, and a call whose arguments are only numbers, texts, booleans or None is remembered for the process (most such calls are format and option checks that repeat).
- Over the record's 1,002 saved builds, counting only calls made from Python (a rule called by another rule stays inside the engine) and remembering repeated small calls: median 9 calls a build, 90th percentile 22, most 141 (`corpus/by() date panels`, 40 axes, six finishing calls an axis).  At 0.12 ms a call: +2% of build time at the median, +9% at most; the guard entry `corpus/everything at once`, 38 calls, +2.7%.
- Building the library text from the page's script blocks takes 0.19 s once per Python process; starting the engine 25 ms (48 ms inside Stata, trial 4-T3).
- 31 Python halves are not called by any saved build in the record: the colour relevel family and others the served application calls after a move, and formats and dates no record entry reaches.

**User stories**
- US-B1 As a developer, I change a rule the page recomputes after a move in one place, the page's JavaScript, and the next build draws with it.
- US-B2 As a user, dash draws what it draws today: Stata's own ticks, the same notes in Stata, pages without a filter as small as today; a filter move behaves as today.
- US-B3 As a user setting up dash, `dash_setup` installs mini-racer with dash's other packages; where it is missing, dash names it and points to `dash_setup`, as it does for bokeh.
- US-B4 As the maintainer, I can read in the twin registry that no rule is written twice, and a test fails if a Python copy of a converted rule comes back.

**Business requirements**
- BR-B1 Every pair of the twin registry ends as an engine pair: the rule is the page's JavaScript; the Python name, where callers keep it, converts arguments, calls the engine and converts the result.  No hand-written Python copy of a page rule remains, the served code's included.
- BR-B2 The drawn model (L2, callback code masked) equals the baseline, except entries whose numbers change in their last digits because the JavaScript computes in another order than numpy (ruling of 28nov2026 for fitted lines): every changed number within 1e-9 of the largest magnitude in its column, each changed entry listed in `.archplan/BASELINE-CHANGES.md`.  Stated before the work, from trial 4-T2 section 3.1: the four filled contours (each band the same area, written as an outline with a hole) and the weighted degree-3 lpolyci (`[aw=price]`, agreement to about 7 significant digits) may change beyond that bound; each is shown as an image pair before its baseline row is written.  Anything else beyond the bound stops the task.
- BR-B3 Behaviour after a move (L3: the 316 move entries and every function's recorded vectors) is unchanged.  Where the page's script is restructured (a rule split from the code that writes models, typed arrays for speed), every recorded output and every move is bit for bit as before.
- BR-B4 The saved page stays self-contained; its script grows by no more than the split functions' headers (the engine's own glue never goes into a page).
- BR-B5 Build time: the guard entry's warm build and `dash scatter` in Stata each within 5% of the baseline (0.168 s, 0.106 s); the first build in a process, which starts the engine, measured and reported apart.  Large data: after task 6, least squares, its bands and the local polynomials on 100,000 rows within twice today's build time (trial 4-T3: 5 to 20 times).
- BR-B6 User-visible text changes only where option B needs it: the package in `dash_setup`'s list and its help, the missing-package message, a CHANGELOG line.  This is the one exception to rule 8 of section 4, and it comes with the maintainer's choice of B.
- BR-B7 The served application (suspended) is switched to the engine, not removed; its suite (`DASH_SERVED_TESTS=1`) passes; the generated app's size stays within the 5% guard.

**Technical requirements**
- TR-B1 The engine, in `dash_render.py` (section "The page's library in the build"): `_dash_js(name, *args)` makes one call; `_dash_js_memo(name, *args)` remembers calls whose arguments are numbers, texts, booleans or None (at most 4,096 a process); one V8 context a process, made at the first call and kept across dash commands in a Stata session; arguments go as one JSON text, with tags for NaN, ±Infinity, -0 and undefined, numeric arrays as base64 little-endian doubles; results come back the same way; a JavaScript exception is raised as `DashJsError` (a `ValueError`) naming the function.  Without mini-racer the call raises `ImportError` with dash's message.
- TR-B2 The library: `_dash_js_library()` builds the text from the page's own blocks with the scanner now in `scripts/arch/jsvec.py`, moved into the product (jsvec then imports it): each block's top-level functions and constant tables, put in `LIB` under their names; a name declared in two blocks must have one text (refused otherwise); then the engine's glue (`__dash_call`, `__dash_map`, the codec), which no page carries.
- TR-B3 Routes, by registry kind:
  - E1 (40 pairs compared on recorded calls, 15 wrappers marked "over"): the Python body becomes the engine call, the result converted to what Python's callers take (a tuple where the pair is "values", int where Python returned int).
  - E2 (26 "vectors" pairs): an adapter from Python's arguments to the script's (a column through `__dash_map` where the script works per value), and the result back.  Python-only work named in "keeps" (Stata's ticks, options, `_N`) stays in Python.
  - E3 (23 "models", 3 "state", 6 "uncalled"): the page's function is split into a rule that returns values and the code that writes the page's models; the page calls both, the build calls the rule through the engine and writes the Bokeh models.  A "state" function takes its state as arguments.
  - E4 (the 56 generated pairs): a generated function whose Python form has no Python caller after E1 to E3 moves into the library as plain JavaScript and its restricted Python is deleted; `scripts/py2js.py`, `scripts/gen_twins.py` and their drift guard retire when no generated block is left.
- TR-B4 Registry: each converted entry gains `"route": "engine"`; `test/test_js_twins.py` still calls the Python name on the recorded arguments; a new guard, `test/test_js_engine_routes.py`, checks that each engine pair's Python function calls its partner through the engine and holds no loop and no numpy arithmetic.
- TR-B5 Speed: typed-array (`Float64Array`) versions of `dash_wls`, `dash_fitci_se`, the local polynomial and fractional polynomial rules, their recorded outputs and moves bit for bit as before (L3), timed on 10,000, 100,000 and 1,000,000 rows by script (no timing pins in tests).
- TR-B6 Dependency: `dash_setup.ado` installs mini-racer (window `>=0.14,<0.15`); `dash_requirements.txt` regenerated by `scripts/make_requirements_lock.py`; `_dash_require_deps` checks `py_mini_racer`; `test/requirements-dev.txt`, `requirements-stata.txt` and the CI workflow name it; the development Pythons and `.venv-notebook` get mini-racer 0.14.1 from the wheel downloaded for trial 4-T3.
- TR-B7 Served: the generated app carries the engine code and the library text (compressed), and its copies of converted functions call the engine.

**Tasks** (each a group of commits; every commit: impact, detect-changes, `make arch-check-fast`, the tests of what it touched)
1. mini-racer in the development Pythons; the engine, its codec and library; their unit tests; `scripts/arch/jsvec.py` on the product's scanner.
2. E1, family by family: formats (15), values and dates (`dash_stata_value_of`, `dash_stata_number_of`, `dash_unix_ms_to_unit`, `dash_bcal_td`, `dash_float32_text`), counting (`dash_bin_members`, `dash_natscale`, `dash_count_ticks`, `dash_key_levels_layout`, `dash_weighted_sizes`, `dash_weight_norm`, `dash_wpctl`), fits (`dash_lowess`, `dash_fp_design`, `dash_fp_prepare`, `dash_qfit_design`, `dash_natural_cubic_spline`, `dash_invsym_keep`, `dash_lpoly_kept`, `dash_lpoly_weights`, `dash_invnormal`, `dash_insert_breaks`, `dash_fill_vertices`, `dash_contour_points`, `dash_tps_fit`), then the 15 wrappers.
3. E2: the 26 vector pairs.
4. E3: the 32 model, state and uncalled pairs.
5. E4: the generated definitions; the translator retired.
5a. Completeness (found 01dec2026): the registry pairs functions by name, so a Python copy under another name was never registered.  A name scan of the 99 page functions with no registered partner finds candidates (`dash_filter_mask` and `_dash_frame_filter_mask`, `dash_contour_lines` and `_dash_contour_gen_lines`, `dash_kernel` and `_KERNELS`, `dash_lpoly_rot` and `_lpoly_rot_*`, `dash_minor_place` and `_dash_place_minor_counts`, `dash_tsnatscale` and `_dash_tsnatscale_ticks`, `dash_csv_text`, `dash_ids_for`, the axis helpers); each of the 99 is read against the Python, and a copy found is registered and converted by the routes above.
6. Speed (TR-B5), and one call per axis for the finishing rules if the by() builds still add more than 5%.
7. Served switch (TR-B7); `dash_setup`, the lock, the probe, help, CHANGELOG, CI (TR-B6).
8. Close: full record (L1 to L3, both Pythons), `arch-check-pixels`, test-all, the batch and release tiers, cert-release, the served suite, the browser move tests, guard metrics; the report `.archplan/arch4-report.md`; the retirement list for the maintainer's approval.

**Test plan**
- Engine: codec round trips (NaN, ±Infinity, -0, None, undefined, nested lists and objects, a million doubles); a throwing function raises `DashJsError` naming it; an unknown name is refused; the memo calls once for repeated arguments and never for arrays; one context a process; the library holds every page function with its block's text, and a name with two texts is refused.
- Per pair: the registry test (recorded arguments through the Python name), each Python name's existing unit tests unchanged, and the record's L2 over all 1,002 entries under both Pythons at the end of each task.
- The route guard (TR-B4).
- Speed: L3 identical; times measured by script and reported.
- Stata: the default certification tier per task; a certification case that a build without mini-racer stops with dash's message.
- Served: the `DASH_SERVED_TESTS=1` suite at close.

**Unchanged-output proof**: L2 identical with code masked, apart from the entries BR-B2 names; L3 bit for bit; L4 and the browser move tests at close.  **Allowed to differ** (stated now, before the work): callback code strings; the numbers BR-B2 bounds and the five entries it names; the page script's text where a rule is split or typed.

**Risks**
- Per-call cost: remembered calls and per-job calls keep it inside the guard (measured above).  A task that takes the guard entry over 5% stops and is reported.
- A number changed beyond BR-B2's bound: stop and report.
- Python callers that rely on Python's result types (int against float, numpy array against list, an exception type): the adapters convert; the full Python suite finds the rest.
- A platform without a mini-racer wheel cannot build pages; dash depends on one maintainer's package (both accepted with option B).
- A process forked after the engine starts loses the engine's thread: dash does not fork; the record tool and the tests use spawned processes.

---

### ARCH-5: plot mappers by family

**User stories**
- As a developer, a new fit, range or paired-coordinate type is a row and a compute function.

**Business requirements**
- BR-5.1 Each of the 44 types draws the same models with the same properties, including the small measured exceptions (for example `lfit`'s point count under stairstep).

**Technical requirements**
- TR-5.1 One skeleton per family (fit; fit with interval; range; paired coordinate), covering about 20 mappers: units, early exits, axis placement, date drops, source, recast, glyph, tags.  Each type supplies its computation and its exceptions as named arguments.
- TR-5.2 Every per-type exception found while folding is written in a table in the skeleton's docstring with the test that pins it.
- TR-5.3 `map_contour`, `map_histogram`, `map_function` and other low-overlap mappers are left alone.

**Tasks**: one family per commit group, smallest first (range: `rpcap`/`rpspike`), gate L2 with code strings after each; mapper unit tests reduced to per-family tests plus one row per type, on approval.

**Improvement targets**: mapper code lines 3,186 down by at least 900; near-duplicate mapper pairs (similarity 0.7 or more) from 3 to 0.
**Unchanged-output proof**: L2 with code strings, L3; nothing allowed to differ.
**Risks**: losing a measured exception.  Mitigation: L2 over every type with its options; TR-5.2.  **Stop rule**: a family whose fold cannot give an identical record stays as it is.

---

### ARCH-6: test suite tidy (tests only)

**User stories**
- As a developer, I find one helper for building a spec, a saved page or a served app.
- As the maintainer, the everyday run has room under five minutes.

**Business requirements**
- BR-6.1 No protection is lost: every retired test has a named replacement or a recorded reason (section 5).

**Technical requirements**
- TR-6.1 One fixture-provenance test over `test/fixtures/` replaces the 388 per-file checks.
- TR-6.2 Shared helpers replace the parallel sets (`_spec` defined 97 times, `_figs` 52, `_truth` 52, and the others); helpers imported from test files (`test_server_layer_defects` by 140 files) move to helper modules.
- TR-6.3 The function map keys on public stages where ARCH-1 and ARCH-5 created them, so merging two private functions no longer needs a map edit.
- TR-6.4 Collection time (21 s of the everyday run) is measured before and after.

**Tasks**: provenance test; helpers by family of files, each commit running only the touched files; map changes; re-freeze of `test_suite_cases_kept.py` at close, on approval.

**Improvement targets**: test lines down by about 18,000; helper definitions inside test files from 5,420 to under 2,500; everyday run time down (measured, on request).
**Unchanged-output proof**: no product file changes.  **Proof no protection was lost**: the seeded-change trial from ARCH-0 is run again against the test suite; every seeded change that a test caught before must still be caught.
**Risks**: a helper merge changes what a test checks.  Mitigation: the seeded-change trial; the per-file case counts must not fall except by the approved list.

---

### ARCH-7: split `dash_render.py` into modules

**User stories**
- As a developer, I open a file about axes and find axes.

**Business requirements**
- BR-7.1 Installation, loading from Stata, the generated app and the notebook route work as today.

**Technical requirements**
- TR-7.1 Modules along the subsystems the review found (formats, statistics, axes, colour key, by(), text, legend, expression evaluator, serve, notebook), each JavaScript block beside its Python.
- TR-7.2 `dash.ado`'s by-path load, the per-prefix module choice, the package manifest and the app embedding (ARCH-1 route) change together in one commit group, after a trial on an installed layout.

**Improvement targets**: largest source file under 20,000 lines; tests selectable per module.
**Unchanged-output proof**: L1 to L4 in full; the installed-layout tests.
**Risks**: install and load paths.  This package removes no lines; its value is in finding code, in selecting tests by module, and in giving later graph families a module to live in instead of a separate loading mechanism.  It depends on ARCH-1's embedding route: under route A the app embeds the modules as one block; under route B the derived copy list must span modules.  **Decision point**: the maintainer decides after ARCH-1 whether it runs.  If it does not run, the hand-over says so, and later graph families keep the single-file layout.

---

### ARCH-8: close, merge and hand-over to the WP-52 plan

**User stories**
- As the maintainer, I have one record of what the architecture work changed and what it means for the WP-52 to WP-60 plan, before that plan is updated.
- As a developer starting WP-52, the tools that proved nothing changed here are available to prove that new graph types leave today's commands unchanged.

**Business requirements**
- BR-8.1 The consolidated code is on local main, with the full record and the full suites green, before the WP-52 plan is touched.
- BR-8.2 `.ultraplan/` is not edited by this plan.  The hand-over is a file in `.archplan/`.

**Technical requirements**
- TR-8.1 Final proof over the whole plan: L1 to L4 in full under both interpreters against the `965e20a2` baseline as amended by the logged bug fixes (`.archplan/BASELINE-CHANGES.md`), so that every difference from `965e20a2` is a recorded, intended fix; on request `make test-all`, `make cert-release` and the browser tests.
- TR-8.2 Final metrics: `arch_metrics.json` at close against the ARCH-0 baseline, every metric of section 3.2, with each package's target marked met, partly met or not met, and the reason.
- TR-8.3 `.archplan/HANDOVER.md` lists, for each part of the WP-52 plan the work has made out of date, what the plan says, what is now true, and what the update must decide.  At the least:
  - **52-02 (test speed and allowance):** the new everyday run time and the room under five minutes; whether the 45-second cut is still needed; the allowance per work package against the new room.
  - **52-03 (new files, sibling loading, served-app emission):** the app embedding route ARCH-1 chose; whether `_sibling_layer_lines` and `_dash_load_sibling` are still needed, or whether new families are modules (ARCH-7) or simply more functions the shared page builder calls.
  - **52-04 (entry words and the `_dash_graph` skeleton):** the staged programs ARCH-2 created and their names; whether the audit of `_dash_plot` and its two-route checkpoint are still needed; the option and plot-type tables (ARCH-3) as the place where new first words, types and options are declared.
  - **52-05 (shape engine):** the shared page builder and its two transports as the place where click selection and filter recounts attach (the plan's click-path function names will have changed); the recount rule from ARCH-4.
  - **52-06 to 52-08:** the family skeletons of ARCH-5 as the pattern for new mappers; the shared test helpers and the retirement protocol; which tests a new type needs now that one implementation serves both modes (the plan's rule of a saved-page test for every type and a served or notebook test for a subset).
  - **Index and outlines:** every design decision, interface and code anchor that names a function, file or line that moved; the renamed or removed functions, as a table of old name, new name and commit.
  - **Proof for existing commands:** `make arch-check` and its record as the standing check that work on new graph types leaves today's commands unchanged, with the baseline re-taken on the consolidated main.
- TR-8.4 The code-graph index is rebuilt after the merge (`gitnexus analyze --index-only --max-file-size 8192`).

**Tasks**
1. Final record and metrics (TR-8.1, TR-8.2); the full suites when the maintainer asks.
2. Merge to local main when the maintainer says so: `git checkout main && git merge --ff-only architecture-consolidation`.
3. Re-take the output record on the merged main as the new standing baseline.
4. Write `.archplan/HANDOVER.md`; rebuild the code-graph index.
5. Maintainer checkpoint: the hand-over.  The update of `.ultraplan/` is a separate request and is not part of this plan.

**Improvement targets**: every target of ARCH-1 to ARCH-7 reported against its baseline in one table.
**Unchanged-output proof**: TR-8.1.
**Risks**: the hand-over misses a moved anchor.  Mitigation: the old-name to new-name table is built from the commits, not from memory, and every function name the WP-52 section files cite is checked against the consolidated code by a script.

## 7. Order

Every package is finished before WP-52 starts.  The order follows what each package needs from the one before it.

| Step | Package | Needs | Why here |
|---|---|---|---|
| 1 | ARCH-0 | nothing | Nothing else is safe without the baseline and the check |
| 2 | ARCH-1 | ARCH-0 | The served application is suspended first, so later packages work on one live page builder and the everyday tests cover only what is offered |
| 3 | ARCH-2 | ARCH-0 | Independent of ARCH-1 (Stata side only); done before ARCH-3 so the tables generate into staged programs, not into the long ones |
| 4 | ARCH-3 | ARCH-2 | Phase A (tables that describe today's code), then Phase B (generation), consumer by consumer |
| 5 | ARCH-4 | ARCH-1 | After ARCH-1 the page's script is the only thing that recomputes in every format, bar the few layers the server computes on request; ARCH-4 makes that script and the Python that first draws a layer one definition |
| 6 | ARCH-5 | ARCH-1, ARCH-3 | The family skeletons read the plot-type table and are called by the one page builder |
| 7 | ARCH-6 | ARCH-1 to ARCH-5 | Tests are tidied once, after the retirements of the earlier packages |
| 8 | ARCH-7 | ARCH-1; maintainer's decision | Moves code between files, so it comes after the packages that delete or merge code |
| 9 | ARCH-8 | all | Final proof, merge, hand-over |

ARCH-1 and ARCH-2 touch different files and may run at the same time on separate branches cut from `architecture-consolidation`; each is merged back only with its own record green, and the record is run again on the merged result.

While this plan is open, local main does not move for other work.  If it must (an urgent fix), the fix is merged into `architecture-consolidation` and the baseline is re-taken on the unmodified new main before work resumes.

After ARCH-8, the WP-52 to WP-60 plan is updated from `.archplan/HANDOVER.md`.  That update is not part of this plan and nothing in `.ultraplan/` is edited before then.

## 8. Maintainer decisions this plan needs

1. Approval of the order in section 7 (the sequence itself, this plan before WP-52, was decided on 25nov2026).
2. At ARCH-0 task 5: the baseline report.
3. At ARCH-1: the decision of 25nov2026 to suspend the served application (recorded in the package); at task 6, the request to run the suites with the switch off and on.
4. At each package close: the retirement list, and the request to run the full suites.
4a. Whenever a bug is found and the correct behaviour is not settled by twoway's measured output or by the help: a ruling on what is correct, before the fix.
5. After ARCH-1: whether ARCH-7 runs.
6. At ARCH-8: the merge to local main, the hand-over, and afterwards the request to update `.ultraplan/`.

## 9. Not verified

- No code was run for this plan.  Counts come from static reading at `965e20a2`; test retirement numbers are estimates.
- Whether L1 over all refusal commands and L4 over 339 examples fit the time goals is measured in ARCH-0.
- Whether the JavaScript can be generated bit for bit (ARCH-4) is unknown until trial 4-T1.
- Whether a hygiene test objects to the `.archplan/` folder is unknown; no test was run.
- How many bugs the work will uncover is unknown; each one pauses the consolidation in the area it touches, so the plan's duration cannot be fixed in advance.
