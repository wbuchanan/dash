# Writing brief for the WP-52 to WP-60 section files

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

Every section file in this directory is written to this standard, so that the
least capable coding agent builds and ships it correctly the first time
(CLAUDE.md rule 8).  Order of precedence: `index.md` > this brief > the
section file.  It adapts the WP-51 brief (archived at
`.ultraplan-archive-20261124/sections/BRIEF.md`).

There are two kinds of file:

- **Full section** (`section-52-MM-<slug>.md`): the layout under "File layout", with XML tasks.
- **Outline** (`section-NN-00-outline.md`, WP-53..60): the layout under "Outline layout".  No XML tasks.  It is expanded into full sections when its WP starts.

## Inputs (read all before writing or executing)

1. **`index.md`.**  Rulings M1-M26, architect decisions PD-52.n, the **interfaces** (binding), the manifest, batches, W0/WE, merge rules, gates.  Read its last part first, "Update of 03dec2026: after the architecture consolidation" (rulings U-1 to U-4, resolutions A-25 to A-36, corrected interfaces, manifest): it overrides everything before it.
2. **`../PRD.md`.**  The approved requirements; section 7 lists the exclusions and the two allowances.
3. **`../DISCOVERY.md`.**  The maintainer's answers and rulings R1-R13.  A section must not contradict them.
4. **`../RESEARCH.md` and its reports.**  Cite them by letter and section:
   - `../research/codebase.md` [C]: how dash was organised at `965e20a2`, before the architecture consolidation.  Every `file:line` anchor in it is stale.  **An anchor is a name, not a line:** cite the program or function and the file it is in now, found with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py tables/* scripts/gen_tables.py` (or `scripts/render_parts.py` for the renderer's files), and give no line number.  A name that has gone is in `.archplan/names-moved.md`: name what replaced it and say so;
   - `../research/stata-commands.md` [S]: Stata's commands, how each draws, who computes;
   - `../research/bokeh.md` [B]: Bokeh models, hit-testing, version differences.
5. **`../research/trial-run-52.md`**, once 52-01 has written it.  Its answers T-n override [C], [S] and [B] where they differ.
6. **The code itself**, at the names [C] and the index give, found as item 4 says.  `.archplan/HANDOVER.md` says what the consolidation changed, part by part.
7. **`CLAUDE.md`**: rule 1 honesty; 3 a unit test per function; 4 pull before commit; 6 no tooling names in commit messages; 7 a failing regression test first; 9 Stata only as `arch -arm64 /usr/local/bin/stata-mp -b do` through `scripts/stata_slot.sh`; 10 targeted pytest while iterating; 11 the five-minute rule.  **The test rule U-2 (index):** tests cover graphs and statistical estimates only.  A test builds a graph and holds it to Stata's measured answers (or, in a notebook or headless Chrome, checks what only those show).  No test of a document, a planning or tracking file, help, CHANGELOG, README, gallery or guide wording, a file list, a file's size, housekeeping, the suite's own scripts, or source text.  A test is never written twice; when behaviour changes the existing test is rewritten, not joined by a new one; a helper lives in a helper module (`test/<x>_helpers.py`, `test/common_helpers.py`) and no test file reads another.  Where U-2 and rule 3 differ, U-2 wins.  Also the GitNexus rules: `impact` before editing a function, `detect_changes` before committing; `.ado` files are not indexed (UNKNOWN), so confirm their callers by text search.

## Interpreters (hooks enforce these)

- Never a bare `python`, `python3` or `pip`, and nothing below 3.11 (`.claude/hooks/block-old-python.sh`).  The hook also reads heredocs, so put scripts in files.
- One test file directly: `/opt/anaconda3/bin/python3 -m pytest test/<file>.py -q -n0` (Bokeh 3.8) and, for anything version-sensitive, `/opt/homebrew/bin/python3.14 -m pytest ...` (Bokeh 3.9).
- `make ...` always with `PYTHON=/opt/homebrew/bin/python3.14`.
- Whole suites (`make test`, `make test-all`, `make cert`, gates) only when the maintainer asks.  One heavy job at a time.

## Banned (index R14 and memory)

- No Stata edition differences.  heatmap and sunflower are never twoway plot types or twoway gaps; they exist only as the WP-59 types `dash heatmap` and `dash sunflower` (= `dash hexbin`).  No matamatrix.
- Lower case only: never test, document or raise capitalised command or type words.
- Tests drive only Chrome, headless, through `test/range_probe.py`'s launcher, opening files from disk.  Never start a local web server; never list or touch `/`.
- Never change a persistent Stata setting (`set ..., permanently`, `graph set`).  Set `global dash_nobrowser 1` before any Stata run that builds a page.
- Never launch the Stata GUI.
- Differences of drawing are measured with an image pair (`scripts/corpus/pairs.py`) before they are filed or fixed (D90); a pair matches only if the whole image does.  Version-only differences (D88) and imperceptible ones (D89: place within 2% of the graph, size within 10% of the object, or 2 px) are closed "Will not be fixed".
- No unexplained jargon in anything the maintainer reads: say "trial run", not "spike".

## XML task schema

```
<task type="auto|checkpoint" id="NN-MM-KK">
  <name>3 to 8 words, starting with a verb</name>
  <files>path[, path[, path]]</files>          <!-- at most 3 PRIMARY paths; the function map, CHANGELOG and rewritten tests are implied -->
  <action><![CDATA[ 2-8 sentences: what, where, how; a new file is said here ("Create ...") ]]></action>
  <verify><![CDATA[ the command(s) and the exact expected output ]]></verify>
  <done>One past-tense sentence stating what became true.</done>
</task>
```

- Task ids are `NN-MM-01`, `NN-MM-02`, … in sequence, with no gaps.
- A `checkpoint` task has `<files>none</files>` and asks the maintainer to approve or check something.
- Every `<action>` names files, programs or functions (by name, never by line number) and the exact rule.  "etc.", "and so on" and "as the repo does" are not allowed.
- An action that adds code gives the code, or the exact signature and rule.
- Text holding `&`, `<` or `>` is wrapped in CDATA.

## File layout (in this order)

```
# Section NN-MM: <name>

> Part of: WP-NN (<name>) · Items: <ids> · Risk: <colour> · Batch: NN.b · Depends on: <sections> · Blocks: <sections> · Tasks: n, k commits · Case-id prefix: QNNMM

## Overview                plain English, 2-4 paragraphs: what is missing today, what will be true after; then "Test order and commit rule"
### Section decisions      D-NN-MM.a ...: rulings this file makes within the index (binding on the executor)
## Risk: [<colour>] -- <one line>     then Why / Risk factors / Mitigation
## Dependencies            Depends on / Blocks / Parallel batch / Can run with; why
## Evidence                the current code, each piece named by program or function and file (no line numbers), with 3-10 line excerpts read from the code as it is now; the measured or read facts ([C]/[S]/[B], trial-run T-n); existing tests of today's behaviour (file::Class::test) that this section rewrites
## User stories            US-NN-MM.k "As a <PRD §3 persona>, I want ... so that ..."
## Business requirements   BR-NN-MM.k -- testable, no implementation words
## Technical requirements  TR-NN-MM.k -- functions, files, exact signatures (the index's interfaces), exact rules and text; the `test/function_test_map.py` entry of every new Python function; the `dash.pkg` line of every new file
## Boundaries              what this section must NOT touch (other sections' Owns; PRD §7)
## Stata truth             the extract script, probes and fixture keys this section adds (or "none"); the stata_slot.sh run
## TDD test stubs          "Test: ..." with file::Class::test_name; FIRST the regression tests that fail at the base; then cscript cases (QNNMM-k); then the existing tests to rewrite
## Test plan               table: what | how (pytest / cscript / notebook / Chrome) | fixture | tier (make test / test-notebook / cert) -- plus acceptance criteria AC-NN-MM.k
## Tasks                   a "Commit boundary" paragraph naming which tasks form which item's commit; then the XML tasks
## Section completion criteria
## Notes                   traps for the executor; merge rules touched; commit-body line forms; "to confirm at execution: ..." items; "Needs a ruling" questions
## Deferred until the served application returns     one line for each thing the served application would need from this section (A-25), or "none"
```


## Outline layout (WP-53..60, in this order)

```
# WP-NN outline: <name>

> Version at close: 0.x.0 · Depends on: WP-(NN-1) closed · Risk: <colour> · Planned sections: n · Subset tested in a notebook: <types>

## Overview                 plain English: what is missing after the previous WP, what will be true after this one
## Commands and types       a table, one row per command or type: what is typed | internal key (PD-52.1) | who computes (dash / Stata; [S] class T/S/C) | how it is drawn (existing plot types, engine pieces, new pieces) | results left behind | hardest part
## User stories             US-NN.k "As a <PRD section 3 persona>, I want ... so that ..."
## Business requirements    BR-NN.k -- testable, no implementation words; each cites M-ids
## Technical requirements   TR-NN.k -- files (the Stata and Mata file sets of PD-52.2; the renderer part of A-28), functions and interfaces reused from index.md, new interfaces this WP must add, exact rules known today
## Planned sections         a table: NN-MM | slug | what it delivers | depends on | risk | batch.  NN-01 is always the W0 trial run; the last is docs, notebook rewriter, gallery, guide, version and WE
## Measurements W0 must make  T-NN.k: each question, why it matters, how it is measured (Stata batch run, image pair, Chrome)
## Test plan                table: what | how (pytest / cscript / image pair / notebook / Chrome) | fixture | tier (a slow test goes to the batch or release tier); the subset tested in a notebook and the subset checked in headless Chrome (A-26)
## Risks and rulings needed  each risk with its mitigation; each question the maintainer must rule on before or during the WP
## Not in this WP           what is deliberately left to another WP or out of the plan (PRD section 7)
## Deferred until the served application returns     one line for each thing the served application would need from this WP (A-25)
```

An outline states only what [S], [B], [C] or a ruling supports; anything else is listed under "Measurements W0 must make", never asserted.

## Rules of content (full sections)

- **Failing test first.** Task NN-MM-01 writes the regression tests for the section's first item, runs them against the unmodified tree, saves the failure text to `<scratch>/NN-MM-01-failure.txt`, and does not commit.  A module that does not exist yet fails with ImportError; that counts as red.
- **One commit per item.** The item's tests, code, function-map entries, fixture, rewritten tests and CHANGELOG line are one commit, made by the item's closing task on the worktree branch `wpNN-sMM` after the section's own tests and the cscript it changed ran green.  No full suite inside a section.
  - Subjects end `(WP-NN <id>)`.
  - Bodies hold: the saved failure text; `Regression: test/<file>.py::<Class>::<test> -- failed at <base sha> with <text>`; `Rewritten: <node> -- <why>` for an existing test the item rewrote; `Fixture: test/fixtures/<name>.json (scripts/<script>)`; `Pair: docs/bugs/pairs/<id>` for a drawn difference.
  - No tooling or vendor names: grep `claude|anthropic` in the message before and after committing.
- **No duplicate tests.** One test per distinct behaviour; loop over fixture rows.
- **CHANGELOG.** One line per item under `### New in WP-NN` inside the WP's version heading, ending `(WP-NN, <id>)`.  A change to what an existing command draws (there should be none, index R10) goes under `### Results that change`.
- **Certification scripts.** Each item Stata can check gets one block in `test/test_wpNN_truth.cscript`, above the marker, in section order:

  ```
  * ==== S<MM> <id>: <what> ====
  local only : env WPNN_ONLY
  if inlist("`only'", "", "S<MM>") & `: list posof "S<MM>" in wNN_run' {
  display as text "S<MM> start " c(current_date) " " c(current_time)
  <cases>
  display as text "S<MM> end " c(current_date) " " c(current_time)
  }
  * ==== end S<MM> ====
  ```

  Case ids are `QNN<MM>-<k>`.  Run one cscript through a two-line driver in a slot (`scripts/stata_slot.sh <scratch> <scratch>/run_<script>.do`), selecting one block with `WPNN_ONLY=S<MM>`.  A skip is not a pass.
- **Fixtures (R7).** Written by a committed `scripts/extract_*_truth.do` into `test/fixtures/<name>_truth.json`; `_meta` holds `stata_version`, `born_date`, `dash_commit`, `extracted`, `source`; `git add -f`.
- **Where each type is tested (M15 as restated by A-25 and A-26).** Every type: saved-page tests that build the graph and hold it to Stata's measured answers (positions, sizes, labels, statistics, return codes and messages from a run), image pairs for every drawn difference (D90), and certification cases in the WP's truth script.  For the subset the index or the outline names: a notebook test, and a headless-Chrome test of what only a browser shows (click, filter recount).  Nothing is written for the served application: no served test and no `test_<x>_served.py` file.
- **Test time (M16, U-4, A-27).** There is no allowance and no seconds budget per section.  A section names the tier of each slow test (everyday, batch or release); the everyday run stays under five minutes and is run whole only when the maintainer asks.
- **The output record (A-33).** Every section's verify (and the verify of each task that changes code) runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` and expects no difference beyond those A-33 allows in advance.  A baseline change is logged in `.archplan/BASELINE-CHANGES.md`.
- **The consolidation's guards (A-34).** Locals pass between stages only through `_dash_stg_put` and `_dash_stg_get`; a table changes as a row in `tables/*.tsv` followed by `scripts/gen_tables.py`, never as an edit between generated markers; new renderer code is in a part listed in `_DASH_RENDER_PARTS`; a Python function with a namesake in the page script is registered as an engine pair in `test/js_twins.py`.
- **Nothing for the served application (A-25).** Words for users are "saved pages and notebooks".  What the served application would need is listed, one line each, under "Deferred until the served application returns".
- **Pull form.** In the main checkout `git merge --ff-only main`; in a worktree `git pull --ff-only . wpNN`.  `$WT` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wpNN-sMM`.
- **New JS or HTML in a page** is checked in headless Chrome before hand-back.
- **Closing message** of every batch names the next batch from `../PLAN.md`.
