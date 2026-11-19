# Writing brief for the WP-51 section files

Every section file in this directory is written to this standard, so that the
least capable coding agent builds and ships it correctly the first time
(CLAUDE.md rule 8).  Order of precedence: `index.md` > this brief > the
section file.  This brief adapts the WP-33..WP-50 brief (archived at
`.ultraplan-archive-20261118/sections/BRIEF.md`) to a feature package: there
are no GAPS4 rows, no BUGS.md entries and no corpus ledger.

## Inputs (read all before writing or executing)

1. **`index.md`.**  The manifest, rulings M1-M16, architect decisions PD-51.1..14, the **interfaces** and the **exact user-visible text** (both binding), the batch procedure, W0/WE, and merge rules.
2. **`../PRD.md`.**  The approved requirements; §7 lists the exclusions.
3. **`../DISCOVERY.md`.**  The maintainer's 46 answers.  A section must not contradict them.
4. **`../RESEARCH.md` and its reports.**  Cite them by letter and section:
   - `../research/codebase-notebook.md` [C]: dash's anchors;
   - `../research/installed-sources.md` [I]: pystata, IPython, nbclient, nbconvert;
   - `../research/web-notebook-display.md` [W]: front-ends, sanitizers, limits;
   - `../research/NOTEBOOK_MAGICS_PLAN.md` [D]: the draft, with facts F1-F13 and its TR/T text.
5. **`../research/trial-run.md`**, once 51-01 has written it.  Its answers to M1-M17 override [D] and [I] where they differ.
6. **The code itself**, at the anchors [C] gives.  Re-read before citing: anchors drift.
7. **`CLAUDE.md`**, rules:
   - 1: honesty;
   - 3: a unit test per function;
   - 4: pull before commit;
   - 6: no tooling names in commit messages;
   - 7: a failing regression test first;
   - 9: Stata only as `arch -arm64 /usr/local/bin/stata-mp -b do` through `scripts/stata_slot.sh`; pystata only for WP-51, from `.venv-notebook`;
   - 10: targeted pytest while iterating.

   Also the GitNexus rules: run `impact` before editing a function, and `detect_changes` before committing.  `.ado` files are not indexed (UNKNOWN), so confirm their callers by text search.

## Interpreters (hooks enforce these)

- Never a bare `python`, `python3` or `pip`, and nothing below 3.11 (`.claude/hooks/block-old-python.sh`).  The hook also matches a backtick or `(` before `pip`/`python` inside heredocs, so put scripts in files.
- Pure-Python tests and `make test`: Stata's Python, through the Makefile.  To run one file directly, use `/opt/anaconda3/bin/python3 -m pytest test/<file>.py -q -n0`.
- IPython, nbclient and pystata work: `<repo>/.venv-notebook/bin/python` only.  In a worktree it is `/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python`; the venv is ignored by git, so worktrees do not have one.
- `make ...` always with `PYTHON=/opt/homebrew/bin/python3.14`.
- Kernels in tests come only from `test/notebook_kernel.py` (PD-51.10), never Jupyter's default `python3` spec.

## Banned (index R14 and memory)

- Never list heatmap or sunflower as plot types, or mention matamatrix.  Never reference Stata editions.
- Tests drive only Chrome, headless, through `test/range_probe.py`'s launcher, opening files from disk.
- **Never start a local web server or Jupyter server, and never list or touch `/`.**
- Never change a persistent Stata or Jupyter setting: `python set exec ..., permanently`, `graph set`, `~/.ipython` outside a temp `IPYTHONDIR`, `~/Library/Jupyter`.
- Set `global dash_nobrowser 1` (or the env var) before any Stata run that builds a page.

## XML task schema

```
<task type="auto|checkpoint" id="51-MM-KK">
  <name>3 to 8 words, starting with a verb</name>
  <files>path[, path[, path]]</files>          <!-- at most 3 PRIMARY paths; maps, CHANGELOG and flipped tests are implied -->
  <action><![CDATA[ 2-8 sentences: what, where, how; a new file is said here ("Create ...") ]]></action>
  <verify><![CDATA[ the command(s) and the exact expected output ]]></verify>
  <done>One past-tense sentence stating what became true.</done>
</task>
```

- Task ids are `51-MM-01`, `51-MM-02`, … in sequence, with no gaps.
- A `checkpoint` task has `<files>none</files>` and asks the maintainer to approve or check something.
- Every `<action>` names files, functions, line anchors and the exact rule.  "etc.", "and so on" and "as the repo does" are not allowed.
- An action that adds code gives the code, or the exact signature and rule.
- Text holding `&`, `<` or `>` is wrapped in CDATA.

## File layout (in this order)

```
# Section 51-MM: <name>

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: <ids> · Risk: <colour> · Batch: 51.b · Depends on: <sections> · Blocks: <sections> · Tasks: n, k commits · Case-id prefix: Q51MM

## Overview                plain English, 2-4 paragraphs: what is missing today, what will be true after; then "Test order and commit rule"
### Section decisions      D-51-MM.a ...: rulings this file makes within the index (binding on the executor)
## Risk: [<colour>] -- <one line>     then Why / Risk factors / Mitigation
## Dependencies            Depends on / Blocks / Parallel batch / Can run with; why
## Evidence                the current code with anchors and 3-10 line excerpts; the measured or read facts ([C]/[I]/[W]/[D] F-n, trial-run M-n); existing tests that pin today's behaviour (file::Class::test) to flip, never delete
## User stories            US-51-MM.k "As a <PRD §3 persona>, I want ... so that ..."
## Business requirements   BR-51-MM.k -- testable, no implementation words
## Technical requirements  TR-51-MM.k -- functions, files, exact signatures (the index's interfaces), exact rules and text; map entries (function_test_map, program_coverage_map, DASH_MAGIC_FUNCTIONS, SETUP_FUNCTIONS)
## Boundaries              what this section must NOT touch (other sections' Owns; PRD §7)
## Stata truth             the extract script, probes and fixture keys this section adds (or "none"); the stata_slot.sh run
## TDD test stubs          "Test: ..." with file::Class::test_name; FIRST the regression tests that fail at the base; then cscript cases (Q51MM-k); then pins to flip
## Test plan               table: what | how (pytest / cscript / notebook / Chrome) | fixture | tier (make test / test-notebook / cert) -- plus acceptance criteria AC-51-MM.k
## Tasks                   a "Commit boundary" paragraph naming which tasks form which item's commit; then the XML tasks
## Section completion criteria
## Notes                   traps for the executor; merge rules touched; commit-body line forms
```

## Rules of content

- **Failing test first.** Task 51-MM-01 writes the regression tests for the section's first item.  It runs them against the unmodified tree, saves the failure text to `<scratch>/51-MM-01-failure.txt`, and does NOT commit.  A new module that does not exist yet fails with ImportError; that counts as red.
- **One commit per item.** The item's tests, code, map entries, fixture, flipped pins and CHANGELOG line are one commit.  The item's closing task makes it on the worktree branch `wp51-sMM`, after the section's own tests and the cscript it changed ran green.  No full suite inside a section.
  - Subjects end `(WP-51 <id>)`.
  - Bodies hold: the saved failure text; then `Regression: test/<file>.py::<Class>::<test> -- failed at <base sha> with <text>`; `Flipped: <node> -- <why>`; `Fixture: test/fixtures/<name>.json (scripts/<script>)`.
  - No tooling or vendor names: grep `claude|anthropic` in the message before and after committing.
- **CHANGELOG** per PD-51.11: one line per NB item under `### New in WP-51`, ending `(WP-51, NB-n)`.  A behaviour change outside notebooks (there should be none, PRD §7) would go under `### Changed behaviour (may need your do-files changed)`.
- **Certification scripts.** Each item that Stata can check gets one block in `test/test_wp51_truth.cscript`, above the marker, in section order:

  ```
  * ==== S<MM> <NB-n>: <what> ====
  local only : env WP51_ONLY
  if inlist("`only'", "", "S<MM>") & `: list posof "S<MM>" in w51_run' {
  display as text "S<MM> start " c(current_date) " " c(current_time)
  <cases>
  display as text "S<MM> end " c(current_date) " " c(current_time)
  }
  * ==== end S<MM> ====
  ```

  - Case ids are `Q51<MM>-<k>`.
  - Decider and refusal cases go in the new `test/test_notebook.cscript` (51-04 creates it and registers it with `scripts/cert_shards.py add`), under the same ids.
- **Running one cscript.** Write a two-line driver and run it in a slot:

  ```
  printf 'cd "%s/test"\nglobal dash_nobrowser 1\ndo "%s/test/%s"\n' "<repo>" "<repo>" "<script>.cscript" > <scratch>/run_<script>.do
  scripts/stata_slot.sh <scratch> <scratch>/run_<script>.do
  ```

  Select one block with `WP51_ONLY=S<MM>`.  Never `make cert` or `make test-all` inside a section.
- **Fixtures (R7).**
  - Written by a committed `scripts/extract_*_truth.do` into `test/fixtures/<name>_truth.json`.
  - `_meta` holds `stata_version`, `born_date`, `dash_commit`, `extracted` and `source`.
  - The do-file reads `git rev-parse HEAD` with `shell` into a local, never `shell=True`.
  - `git add -f` the fixture, and name it in a test.
- **Notebook fixtures** (`.ipynb`) are written by a committed script from Python cell lists, never by hand.  Their outputs are stripped before commit.  Only executed copies under a temp folder carry outputs.
- **Pull form.** In the main checkout `git merge --ff-only main`; in a worktree `git pull --ff-only . main`.  `$WT` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wp51-sMM`.
- **New JS or HTML in a page or output** is checked in headless Chrome before hand-back (memory: agents browser-check new JS).
