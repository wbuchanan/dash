# Section 52-08: Notebook rewriter, help, gallery, guide, version 0.2.0 and the close of WP-52

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Read `index.md`, "Update of 03dec2026: after the architecture consolidation", first: it overrides this file where they differ.

> Part of: WP-52 (groundwork; `graph bar`, `hbar`, `graph dot`) · Items: DC-1, DC-2, DC-3, DC-4, DC-5, WE · Risk: yellow · Batch: 52.6 · Depends on: 52-06, 52-07 · Blocks: WE (and WP-53) · Tasks: 19, 6 commits · Case-id prefix: Q5208

## Overview

**What is missing today.**  After 52-07 `dash graph bar`, `dash hbar` and `dash graph dot` work, and nothing a user reads says so.  `dash.sthlp` still says Stata's own graph commands are not drawn (three sentences, quoted under Evidence).  In a notebook with `%dash on`, `graph bar mpg, over(foreign)` is left to Stata: the rewriter (`dash_magic.py`, `_match`) knows only twoway's words and four `graph` subcommands it skips, and its fixture holds `graph bar` as untouched (`test/fixtures/dash_magic_rewrite.tsv`, row `untouched-2`).  The gallery and the guide show only twoway types.  Every shipped file says version 0.1.0, and `dash.pkg` describes "forty-four twoway plot types" and nothing else.

**What will be true after.**
- **DC-1 (notebook rewriter).**  In a dash cell, `graph bar`, `graph hbar` and `graph dot` (with `gr` for `graph`, and the spellings of the second word Stata takes, measured) are drawn by dash.  Every other `graph ...` line is treated exactly as today.  One notebook test runs `graph bar mpg, over(foreign)` inline in a real kernel (PD-52.15's notebook half, kept by A-26).
- **DC-2 (help).**  `dash.sthlp` has a section "Stata's other graph commands" with the name table, a list "Differences from Stata's other graph commands", an Unsupported part for the families, the new limit row, and corrected sentences.  Its examples run in Stata.
- **DC-3 (gallery).**  The gallery has pages for `graph bar`, `hbar` and `graph dot`, built by a families mode of the gallery builder (A-19).
- **DC-4 (guide and README).**  The guide has an example do-file and page; README names the families.
- **DC-5 (version and `dash.pkg`).**  Every shipped file says 0.2.0 with one date; `dash.pkg`'s description names the families; CHANGELOG's `## 0.2.0` is complete.
- **WE.**  ROADMAP has WP-52's entry with the page-open measurement of A-23; `test_wp52_truth.cscript` is in the release tier; the suites the maintainer asks for are run; WP-52 is closed with one commit and the command that moves local main is given; the code index is rebuilt; the maintainer is told to run `/ultraplan update` for WP-53.

Everything here is for **saved pages and notebooks** (A-25).  Nothing is written, hooked or tested for the served application; what it would need is listed at the end of this file.

**The item ids were re-cut on 03dec2026.**  Before: DC-3 was gallery, guide and README together, DC-4 the version, DC-5 the notebook test and the allowance.  The allowance is gone (A-27), so the notebook test joins the rule it tests (DC-1), the gallery (DC-3) and the guide with README (DC-4) are separate commits, and the version is DC-5.  The index names the items only as "DC-1..DC-5".

**Test order and commit rule.**  Six commits.  52-08-01 writes DC-1's failing tests and saves the failure; 52-08-02..03 measure and write the rules and commit `(WP-52 DC-1)`.  52-08-04..06 collect the facts, write the help, run its examples in Stata and commit `(WP-52 DC-2)`.  52-08-07..10 write the families mode, build the pages, show them to the maintainer and commit `(WP-52 DC-3)`.  52-08-11 writes the guide example and README and commits `(WP-52 DC-4)`.  52-08-12 steps the version and commits `(WP-52 DC-5)`.  52-08-13..19 are WE: audit, the page-open measurement, the maintainer's suite runs, ROADMAP and release tier, the closing commit, the command for local main, the re-index and the hand-over to WP-53.

**Documents and tests (U-2, A-26).**  Writing the help, CHANGELOG, README, gallery and guide is work of this section.  No test of their wording, of their file lists or of their counts is written, and none is moved to keep it green: a surviving test that fails only because a document's words changed is deleted in the item's commit and named in its body.  Documents are checked by reading them and by building them (Test plan).

### Section decisions (binding on the executor)

- **D-52-08.a The rewrite keeps the user's bytes.**  For `graph bar` and `graph dot` the edit is an insertion of `dash ` before the `graph` word, as the shortcut words are rewritten today (`_match` in `dash_magic.py`, its `_SHORTCUT_WORDS` arm): `gr bar mpg, over(foreign)` becomes `dash gr bar mpg, over(foreign)`.  dash accepts `gr` there (M2; 52-04 routes the same spellings).  For `graph hbar` the edit replaces the `graph` word alone with `dash`, as the twoway arm replaces its word: `graph hbar mpg` becomes `dash hbar mpg`.  No other byte of a statement changes.  The index's "`graph bar` -> `dash graph bar`" names the command reached, not the bytes written.
  - **Correction of 03dec2026.**  The earlier text said the invariant tests hold without a change.  Read against the code, one does not: `TestInvariants::test_only_the_command_word_changes` (`test/test_dash_magic_rewrite.py`) finds the changed span by trimming the common prefix and suffix of the two statements, and `graph` and `dash` both end in `h`, so the hbar edit is seen as `grap` -> `das`; with `gr  hbar` it is seen as `gr` -> `dash`, which `_spelling()` refuses because `gr` alone is not a twoway span.  The test is rewritten (TR-52-08.3).  `test_every_byte_is_kept`, `test_line_count_is_kept` and `test_rewriting_twice_changes_nothing` hold as they are.
- **D-52-08.b A bare family word is left to Stata.**  `graph bar` with nothing after it is not rewritten (as a bare `scatter` is not, row `refused-6`): Stata prints `graph specification required`, r(198), and dash would print the same.
- **D-52-08.c The guard stays where it is.**  In `_match`, the lines `if low in _ALL_TWOWAY_PREFIXES or low in _ALL_GRAPH_PREFIXES: return None` guard the twoway arm: `twoway graph bar ...` must still be left to Stata's refusal, never made `dash graph bar ...`.  They are not loosened.  "`dash graph` is allowed for exactly bar and dot" is held by the existing invariant `TestInvariants::test_no_dash_twoway`, rewritten to also require that in every rewritten statement `dash` followed by a graph word is followed by a word of `_GRAPH_BAR_WORDS` or `_GRAPH_DOT_WORDS` (one test, not a second one).
- **D-52-08.d Word sets come from the table; the table's source is measured (A-30).**  The spellings are rows of `tables/first_words.tsv` (52-04 creates it), whose source is the fixture trial T-3 wrote in 52-01 (`test/fixtures/wp52_command_words_truth.json` by the index's A-3; the name is confirmed at execution).  `scripts/gen_tables.py` writes the family word sets into `dash_magic.py` between generated markers; nobody types them twice, and no test compares one hand copy with another.  `test/fixtures/wp51_command_words_truth.json` is held at 282 probes by `TestTheTableFollowsStata::test_the_fixture_is_measured` and is not extended.
- **D-52-08.e Help placement.**  The new section `{marker graphfamilies}` / `{title:Stata's other graph commands}` and the list `{marker differences_graph}` / `{title:Differences from Stata's other graph commands}` go immediately before `{marker subcommands}`, after the last item of "Differences from twoway", in that order.  "Resource limits" stays the last numbered item (34) of "Differences from twoway"; that list's numbering does not change.  The Unsupported part `{marker unsupported_graph}` goes immediately before `{marker dependencies}`, after the twoway Unsupported section, whose title and list do not change.
- **D-52-08.f The help is checked by Stata, not by a wording test.**  Every command the new help shows as an example is run by `test/test_help_examples.cscript`; every sentence that states what the code does is written from the landed code and the hand-backs (task 52-08-04) and read by the maintainer in the rendered help.  The earlier `test/test_help_claims_graph.py` and the rows for `test/test_false_sentences.py` are withdrawn (A-26).
- **D-52-08.g Gallery pages are built apart from the twoway corpus (A-19).**  The corpus (`scripts/corpus/extract.py`, `twoway_run.py`, verdicts, baseline, ledger) stays twoway's.  The family pages are built from a committed list `scripts/corpus/family_examples.txt` by a new entry `gallery.py --families`, which reuses `write_page`, `panel_page`, `build_pages` and `dress_pages` and writes only the three new pages and their SVG files.  The graphs of the existing pages are not rebuilt (a full `make gallery` is a heavy job the maintainer asks for).  Two things outside the three pages do change, because the site's Gallery menu is read from `docs/gallery/corpus.json`'s `_meta.pages` (`scripts/pages_index.py`): that list gains the three page names, and `scripts/pages_index.py --gallery docs/gallery` puts the new menu on every page in place (it changes each page's bar, not its graphs).  README's gallery block is written from a corpus run and is left as it is; README names the families by hand (DC-4).
- **D-52-08.h Page names.**  `docs/gallery/graphbar.html`, `hbar.html`, `graphdot.html` (the page-name rule is `[a-z0-9]+`, `gallery.py` `pages()` and `_PLOTTYPE_RE`; `bar.html` and `dot.html` are twoway's and stay).
- **D-52-08.i Version date.**  One date, the day 52-08-12 runs, written `ddmonyyyy` in lower case in every `Version:` line and `yyyymmdd` in `Distribution-Date`.  If the close slips to another day the date is not moved again.
- **D-52-08.j WE runs no suite on its own (U-4).**  `make test`, `make test-all` and `make cert-release` are run only at the checkpoints 52-08-15 and 52-08-16, when the maintainer says so; never `cert-all`; one heavy job at a time.  The everyday run's time is recorded only if the maintainer asks for that run (A-27).
- **D-52-08.k Proof that today's commands are unchanged (A-33).**  Each item's closing task runs `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (about 28 s) and it must report no difference: this section changes no drawing code.  A difference is a regression, not a baseline change.

## Risk: [yellow] -- a rewriter held row by row by its tests; a release step that touches every shipped file

**Why.**  The rewriter's fixture, its measured words and its invariants are held row by row; the version sits in twelve lines across eight shipped files; the help is 8,999 lines and its examples are run by a certification script that stops on any `{cmd:dash ...}` it cannot account for.  None of it is new machinery.

**Risk factors.**
1. A new shown command in the help stops `test_help_examples.cscript` (an inline `{cmd:dash ...}` with no `shown` line, or an example that prints a note).
2. A help sentence promises what the code does not do.
3. The rewriter starts rewriting a `graph` line it must leave (`graph box`, `graph export`, `twoway graph bar`).
4. Text about WP-53's types (box, pie, matrix) written now becomes false, or text written now is false until WP-53.
5. The gallery builder is twoway-shaped: `extract.plot_type()` returns nothing for `graph bar`, `extract.twin_mismatch` requires `twoway <rest>` against `dash <rest>`, and the index page and README block are written from a corpus run.
6. The version step misses a place.
7. Banned topics slip into new text (editions; heatmap, sunflower or matamatrix; capitals).
8. The closing suite runs exhaust memory if two heavy jobs overlap.

**Mitigation.**
1. Task 52-08-06 runs the script and adds the `shown` lines it asks for; the examples are chosen to print no note.
2. Task 52-08-04 writes every fact the help states into one file, each with the code or hand-back it was read from; the help is written from that file only; the maintainer reads the rendered section (52-08-06).
3. Fixture rows for every neighbour (TR-52-08.4) and the invariant of D-52-08.c.
4. Every sentence names bar, hbar and dot only and says "the other Stata graph commands" for the rest; the executor greps the new sections for `dash box`, `dash pie`, `dash matrix`, `dash hbox` before committing (a check by hand, not a test).
5. D-52-08.g; the functions that change are listed in TR-52-08.10 with their rules.
6. TR-52-08.12 lists every place, found by `grep` on 03dec2026; the verify step greps again.
7. The executor greps the new text for edition words, capitalised command words and the three banned names before committing; `dash.pkg`'s existing platform lines are not edited.
8. D-52-08.j.

## Dependencies

- **Depends on:** 52-07 (hand-back: the options of dot that are accepted and not drawn, the Documented differences and their proposed sentences, the pair pages); 52-06 (the same for bar and hbar, its dash-only options if any, the way `pairs.py` runs a family command, the default scheme's bar entries, the keys `gbar` and `ghbar` switched on); 52-05 (what click, box and lasso do on each shape, the table's columns, the hover fields, the filter mark's text); 52-04 (`tables/first_words.tsv`, the generated `_dash_first_words()`, the accepted spellings of `graph`, the refusal text for other `dash graph ...`, the soft-cap rows and their global names); 52-03 (the new files' names for `dash.pkg` and the version lines); 52-01 (trial T-3's fixture, trial T-8's page-open harness, `test/test_wp52_truth.cscript`, CHANGELOG `## 0.2.0`).  Re-read each landed file before quoting it.  52-02 is retired (A-27); nothing here depends on it.
- **Blocks:** WE; WP-53 starts from the closing commit.
- **Parallel batch:** none.  Batch 52.6 holds this section alone.
- **CLAUDE.md rule 9:** pystata is used only by DC-1's notebook test and only from `.venv-notebook`.

## Evidence

Read from the code on 03dec2026 at `a744871a`.  No line numbers are given; find a name with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py dash_magic.py tables/* scripts/gen_tables.py`.

**The rewriter's word sets** (`dash_magic.py`, module level, typed by hand today, each under the comment `# measured: test/fixtures/wp51_command_words_truth.json`):

```python
_TWOWAY_WORDS = frozenset({"tw", "two", "twoway"})
_GRAPH_WORDS = frozenset({"gr", "graph"})
_GRAPH_TWOWAY_WORDS = frozenset({"tw", "two", "twow", "twowa", "twoway"})
_SHORTCUT_WORDS = frozenset({"sc", "scatter", "line", "tsline", "tsrline"})
```

```python
_ALL_GRAPH_PREFIXES = frozenset({"g", "gr", "gra", "grap", "graph"})
#: dash's own subcommand words (dash.ado's routing): a twoway word before
#: one of them is left to Stata's refusal, never made a dash subcommand.
_DASH_SUBCOMMANDS = frozenset({"clear", "build", "serve", "kpi", "image",
                               "notebook"})
```

**The one rule table** (`dash_magic.py`, `_match(masked, pos)`):

```python
    elif w1 in _GRAPH_WORDS:
        w2, e2 = _word(masked, _skip(masked, e1))
        if w2 and e1 < len(masked) and masked[e1] in " \t\r\n" \
                and _bounded(masked, e2):
            if w2 in _GRAPH_TWOWAY_WORDS:
                end = e2
            for words, kind in _SKIP_KINDS:
                if w2 in words:
                    return pos, pos, "_dash_skip {n} ", kind
    if end is not None:
        nxt = _skip(masked, end)
        if nxt >= len(masked):
            return None
        after, _ = _word(masked, nxt)
        if after in _DASH_SUBCOMMANDS:
            return None
        low = after.lower()
        if low in _ALL_TWOWAY_PREFIXES or low in _ALL_GRAPH_PREFIXES:
            return None
        new = "dash" if masked[end] in " \t\r\n" else "dash "
        return pos, end, new, "rewritten"
    if w1 in _SHORTCUT_WORDS:
        if masked[e1:].strip(" \t\r\n"):
            return pos, pos, "dash ", "rewritten"
        return None
```

**The event's detail** (`rewrite_cell`): for an insertion (`start == end`) the detail is the first word of the statement's command (`s.text[a:e]`, `e` the end of that word); for a replacement it is the replaced text.  So a family row's event is `1:rewritten:graph` (or `gr`) for bar, dot and hbar alike.  No message prints a `rewritten` event's detail (only `program` events' details are read, in `skip_messages`).

**The table generator** (`scripts/gen_tables.py`): `FILES = ("dash.ado", "dash_parse.mata", "dash_render.py")`; a block is the lines between `BEGIN table <id> (generated by scripts/gen_tables.py from tables/; edit the table, not this text)` and `END table <id>` comment lines; `--check` changes nothing and exits 1 on a difference; `test/test_tables_generated.py` runs the same comparison.  `tables/` holds `options.tsv`, `suboptions.tsv` and `plot_types.tsv` today; `first_words.tsv` is 52-04's.  `dash_magic.py` is not yet one of the generator's files.

**The fixture** (`test/fixtures/dash_magic_rewrite.tsv`, 90 lines with the header `id family data parity input expected events`).  Rows that matter here: `words-3` (`graph twoway scatter mpg weight` -> `dash scatter mpg weight`, event `1:rewritten:graph twoway`), `refused-2` (`gra twoway scatter mpg weight`, parity 199, unchanged: Stata does not take `gra`), `refused-6` (a bare `scatter`), `refused-10` (`graph twoway build`), `untouched-1` (`graph dir`), **`untouched-2` (`graph bar mpg, over(foreign)`, expected `=`, events `-`, parity 0)**, `untouched-3` (`graph drop _all`).  A row's family is the part of its id before the last hyphen (`TestRows::test_every_row_has_a_known_family_and_unique_id`); `TestRows::test_family` is parametrized over the families found in the file, so a new family needs no table edit.  The parity column is run in Stata by `test/test_wp51_truth.cscript` (case Q5103-1), a release-tier script.

**Tests of the rewriter that hold today's behaviour** (each is rewritten in place where it changes; none is joined by a second test):

- `test/test_dash_magic_rewrite.py::TestRows::test_family[untouched]` over row `untouched-2`.
- `::TestHelpers::test_match`: `"graph bar mpg"` is in the list of statements `_match` returns `None` for.
- `::TestInvariants::test_only_the_command_word_changes` (D-52-08.a's correction) and `::test_no_dash_twoway`, whose pattern is

  ```python
        pat = re.compile(r"(?i)(?<![\w.])dash\s+(?:(?:gr|graph)\s+)?"
                         r"(?:tw|two|twow|twowa|twoway)(?!\w)")
  ```

  It forbids `dash twoway` and `dash graph twoway` only; `dash gr bar` does not match it.
- `::TestTheTableFollowsStata::test_group`, parametrized over the groups of the WP-51 fixture.
- `test/test_help_claims_notebooks.py`, the test `test_mixed_cells_and_subcommand_words`: `for cmd in ("graph bar mpg", "graph box mpg", "histogram mpg"): ... assert dm.rewrite_line(cmd).text == cmd`; the same file has a test that runs every row of the help's "What is rewritten" table through `dm.rewrite_line` and expects `"dash " + <typed words> + " mpg weight"` for a row that is neither replaced nor skipped.
- `test/function_test_map.py`, `DASH_MAGIC_FUNCTIONS`: every function of `dash_magic.py` by name (`test/test_function_test_map.py::test_every_dash_magic_function_names_its_test`).

**The notebook tier.**  `test/test_notebook_e2e.py` (`pytestmark = pytest.mark.notebook_e2e`); its helpers `_cell`, `_frames`, `_titles` are in `test/notebook_e2e_helpers.py`, `_svgs` in the test file.  The fixtures `test/fixtures/notebook_e2e*.ipynb` are **written by `scripts/make_notebook_e2e.py`** from its cell tables (`E2E`, `PLAIN`, `PREF1`, `PREF2`; a cell is `(kind, tag, lines)`), and `TestTheFixtures::test_the_fixtures_are_the_generators` runs the generator with `--check`: a cell is added in the generator, never in the `.ipynb`.  In `E2E` the last cells are tagged `browser`, `off` (`%dash off`) and `after-off`.  Run by `make test-notebook` on `.venv-notebook` (in a worktree with `NB_PY=<main checkout>/.venv-notebook/bin/python`); not part of the everyday run.

**Help sentences this WP makes false** (`dash.sthlp`, found by their words):

- In "Stata graph integration" (`{marker graphintegration}`): "{ul:Commands that draw through twoway.}  {cmd:dash} takes the place of {cmd:twoway} only where a command is typed as {cmd:twoway} (or as one of its plot types); ..."  ("only" is now false.)
- In "Jupyter notebooks" (`{marker notebooks}`), after "{ul:What is rewritten.}": "Only twoway commands go to {cmd:dash}, so a cell may show {cmd:dash}'s graphs beside Stata's own pictures -- {cmd:graph bar}, {cmd:graph box}, {cmd:histogram} and the other Stata graph commands -- and nothing is printed about it."
- In "Stata scheme support" (`{marker scheme}`): "Most of the directives {cmd:dash} does not carry govern what it does not draw: the styling of {cmd:graph bar}, {cmd:box}, {cmd:pie}, {cmd:dot} and {cmd:matrix} charts, and margins ..."
- In "Unsupported Stata twoway options" (`{marker unsupported}`), "{ul:Bar-family settings.}": "{opt bargap(#)} on {cmd:bar} and the other bar-derived types, an option of {cmd:graph bar}: {cmd:twoway bar} accepts it and draws nothing different, and {cmd:dash} takes it in silence; ..." (still true of twoway's types; it now needs the pointer to `dash graph bar`, which draws it).
- In the same section: "... {cmd:twoway} refuses each on every plot type, "option at() not allowed", r(198) -- {cmd:blabel()} is {cmd:graph bar}'s, ..." (still true; needs the same pointer).

**The help's fixed points.**  The viewer jump list is the file's first lines (`{viewerjumpto "Differences from twoway" "dash##differences"}{...}`; `"Unsupported Stata twoway options" "dash##unsupported"`; the `vieweralsosee` lines end with `kdensity` and `dash_setup`).  `{marker differences}` with its last item `{phang2}34.  {ul:Resource limits.}`; `{marker subcommands}`; `{marker limits}` with a `{synoptset 28 tabbed}` table of `$dash_max_*` globals whose last row is `$dash_max_table_rows`; `{marker unsupported}`; `{marker dependencies}`.  The Unsupported section shows the note's form:

```
{p 12 12 2}{cmd:. sysuse auto, clear}{p_end}
{p 12 12 2}{cmd:. dash dot mpg weight, dlpattern(dash) bartype(fixed)}{p_end}
{p 12 12 2}{cmd:(note: dash: ignoring unsupported option(s): dlpattern() bartype())}{p_end}
```

**What the help says about the served application today.**  "Server Mode" (`{marker server_mode}`) opens: "{bf:Not available in this version.}  The served application is suspended: {cmd:dash serve} stops with {cmd:r(199)} and {cmd:dash build, server} with {cmd:r(198)} ...".  So the help already says it once, in its own section; the new text does not say it again.

**How the help's examples are run.**  `test/test_help_examples.cscript` (default certification tier, about 15 s) reads `dash.sthlp` and `dash_setup.sthlp` at run time through `test/help_examples.py` (`stata_plan`).  An example is a line `{cmd:. <command>}`; a run of such lines with nothing between them is a group, run in a folder of its own from a fresh state (`dash clear`, no data, scheme stcolor), with `global dash_nobrowser 1` set after `cscript`.  Each command is held to return code 0 (or an `_hx_pin expect <rc>` line), to every output line the help shows after it, to no "ignoring" note and no Python warning, and to the file its `saving()` names being written.  **A new example joins by being written in the help: nothing else is edited.**  Everything else command-shaped is "shown, not run" and must carry a line `_hx_pin shown <kind> <text>` in the script, or the script fails: a command line without the prompt, and any inline `{cmd:dash <words>}` in prose that is more than `dash`, `dash build`, `dash serve`, `dash kpi`, `dash clear` or `dash image` (`help_examples.is_mention`).  Kinds: `described` (an example's text begins with the shown text), `fragment`, `placeholder`, `python`, `outside`, `recipe`, `notebook`.  The script also renders both help files with Stata's `smcl2txt` and fails on SMCL left as text or a heading that does not render.

**The version today** (`grep -n "0\.1\.0"` on 03dec2026; every place is typed by hand, none is generated):

| File | Place | Stepped? |
|---|---|---|
| `dash.ado` | first line `*! dash.ado  v0.1.0` | yes |
| `dash.ado` | header `*! Architecture (0.1.0):` | yes (see Notes, "Needs a ruling" 5) |
| `dash.ado` | header `*! Version: 0.1.0  19nov2026` | yes, with the date |
| `dash.ado` | comment `// _dash_plot  — parse and route a plot definition (0.1.0)` | no (see Notes, "Needs a ruling" 5) |
| `dash_parse.mata` | first line `*! dash_parse.mata  v0.1.0` and the line `*! Version: 0.1.0  19nov2026` | yes |
| `dash_setup.ado` | `*! Version: 0.1.0  19nov2026` | yes (its `"0.1.0_1"` strings are a test value of a package version, left) |
| `dash.sthlp`, `dash_setup.sthlp` | line 2 `{* *! version 0.1.0  19nov2026}{...}` | yes |
| `dash_render.py` | docstring line `Version: 0.1.0  19nov2026` | yes |
| `dash_render_serve.py` | `_DASH_VERSION = "0.1.0"` | yes (the constant; the served code beside it is not touched) |
| `dash.pkg` | `d Version: 0.1.0  19nov2026`, `d Distribution-Date: 20261119` | yes |
| `examples/feature_tour.do`, `plot_types_tour.do`, `serve_dashboard.do` | `*! Version: 0.1.0  13nov2026` | see Notes, "Needs a ruling" 1 |

`dash_magic.py`, `dash_setup_lib.py`, the other `dash_render_<name>.py` parts and `stata.toc` hold no version.  The one test that compares `_DASH_VERSION` with `dash.ado`'s `*! Version:` line is in `test/test_served_env_served.py`, a wholly served file (`test/served_suspended.json`) that is not collected and never run, so nothing automated holds the two equal: the grep of 52-08-12 does.  `test/serve_dashboard_app.py` (holding `_DASH_VERSION = '0.1.0'`) is an untracked, ignored output of `examples/serve_dashboard.do` and is not edited.  The example do-files' headers appear in the output record's Stata baseline (`scripts/arch/baseline/stata.json`, three log texts).

**dash.pkg's description today:**

```
d dash converts Stata twoway plot syntax into interactive dashboards
d powered by the Bokeh visualization library: forty-four twoway plot types,
d multi-graph layouts, linked brushing, filter widgets
```

`test/test_help_claims_8.py` still asserts that `"<n-word> twoway plot types"` is in `dash.pkg` with `n = len(dr._dash_plot_type_names())`; A-29 keeps that answer at 44, and TR-52-08.12 keeps the phrase, so it holds.

**Gallery.**  `scripts/corpus/gallery.py` (1,045 lines): `main` requires `--run <RUN_DIR>` (a corpus run); pages are keyed by `row["example"]["plottype"]` (`pages()`, name rule `_PLOTTYPE_RE` `[a-z0-9]+`); `PANEL_LABELS = {"twoway": "Stata on twoway", "dash": "Stata on dash"}`, read by `panel_texts(row, side, kind)`; `write_index(page_rows, shown, out_dir, index_dir, repo)` writes the index page from every page's rows; `measure_load(paths)` times pages in headless Chrome; `readme_block` and `replace_block` write README's block between `<!-- dash-gallery:start -->` and `<!-- dash-gallery:end -->` from a corpus run.  The Stata side of the corpus is `twoway_run.py`, whose `do_text` ends each example with `graph export "<dir>/<id>.svg", as(svg) replace` and so can export any graph command's picture.  `extract.plot_type()` returns a type only for twoway words; `extract.twin_mismatch` requires `twoway <rest>` against `dash <rest>`.  Today `docs/gallery/` holds 46 pages and `index.html`, among them `bar.html` and `dot.html` (twoway's), and `corpus.json`.  The builder's functions are tested in `test/test_corpus_gallery.py` (helpers in `test/corpus_gallery_helpers.py`); `test/test_gallery_panels_browser.py` opens pages in headless Chrome.  `make gallery` is `$(PYTHON) scripts/corpus/gallery.py --run "$(CORPUS_DIR)" --gallery "$(GALLERY_DIR)" --readme README.md --pages-url "$(GALLERY_URL)"`.

**Guide.**  `docs/guide/guide.md` (sections from "Before you start" to "Jupyter notebooks" and "Where to read more"; a line `@example <name> <height>` draws `docs/guide/examples/<name>.do` beside the page it built) and `docs/guide/examples/*.do` with their `.html` and `BUILD.md`.  `scripts/guide_examples.py` builds them and takes `--only NAME ...`; `make guide` also runs `guide-notebook` (`scripts/guide_notebook.py` under pystata), which this section does not need.  The site's pages are assembled from README.md and `docs/guide` by `scripts/pages_index.py` in `.github/workflows/pages.yml`; nothing is built for them locally.

**README today.**  Its first paragraph repeats `dash.pkg`'s description ("forty-four twoway plot types, ..."); a list headed "Beyond the graphs, a dashboard can carry:" follows; sections `## Example`, `## In a Jupyter notebook`, `## Gallery`, `## Documentation`.

**Release tier.**  `test/run_all_cscripts.do`: `local _cert_release test_option_validation.cscript ... test_wp51_truth.cscript`; commit `7ee468e4` ("Move the closed WP truth scripts to cert-release and re-time the shards") is the model for the move.  Two of the four files that commit touched (`test/test_cert_shards.py`, `test/test_cert_verdict.py`) were deleted on 03dec2026; `scripts/cert_shards.py` remains (`check`, `show`, `rebalance`, `add <script>`).

**ROADMAP's entry form.**  `## WP-51 · twoway in Jupyter notebooks — DONE`, then `**GAPS4 closed:** none (a feature; no audit item)`, the user story, `### Business requirements` ("Summarised from .ultraplan/sections/index.md, which holds them in full:" and bullets), and the gate line.

## User stories

- **US-52-08.1** As a notebook user, I want `graph bar`, `graph hbar` and `graph dot` lines in a dash cell drawn by dash, so that a notebook that mixes twoway and bar charts is interactive throughout.
- **US-52-08.2** As a Stata user with existing code, I want the help to tell me in one table which typed name gives twoway's bar and which gives `graph bar`, so that I am not surprised by the picture.
- **US-52-08.3** As a Stata user with existing code, I want the help to send me to Stata's own help for the options and list only what dash does differently, so that I do not read the same option list twice.
- **US-52-08.4** As a dashboard builder, I want to know what a click, a box and a lasso select on bars and on dots, so that I can design linked pages.
- **US-52-08.5** As a reader of dashboards, I want gallery pages that show Stata's picture beside dash's for bar and dot charts, so that I can judge the match.
- **US-52-08.6** As a Stata user with existing code, I want `adoupdate` to see a new version, so that I get the new graph types.

## Business requirements

- **BR-52-08.1** (M2, M24) In a dash cell, the lines Stata accepts as `graph bar`, `graph hbar` and `graph dot` are drawn by dash; every other line is treated as before WP-52.
- **BR-52-08.2** (M15 as restated by A-26, PD-52.15's notebook half) `graph bar` with `over()` is shown inline in a notebook, tested in a real kernel.
- **BR-52-08.3** (M24, PD-52.18) All help is in `dash.sthlp`: a section for the graph families, a differences list, an Unsupported part, the limit row; no sentence in the help, README or package description says the three families are not drawn, and none says box, pie or matrix are.
- **BR-52-08.4** (M5) Every option accepted and not drawn for bar, hbar and dot is listed in the help; the list is written from the option tables' rows.
- **BR-52-08.5** (M24) The gallery and the guide show the three new types; README names them.
- **BR-52-08.6** (M24) The version is 0.2.0 in every shipped file; the CHANGELOG lists every item of WP-52.
- **BR-52-08.7** withdrawn (A-27): the allowance of 12 s.  What stays (M16, U-4): the everyday run's time is recorded at the close when the maintainer asks for the run, and the page-open time of a `graph bar` page beside a `twoway bar` page is recorded in the ROADMAP entry (A-23, A-36).
- **BR-52-08.8** (M24, M26) WP-52 closes with a ROADMAP entry, its truth script in the release tier, the maintainer's suite runs green, and the command that moves local main.

## Technical requirements

### DC-1: the rewriter

- **TR-52-08.1 Word sets** (`dash_magic.py`, after `_SHORTCUT_WORDS`), written by `scripts/gen_tables.py` from `tables/first_words.tsv` (A-30) as one block:

  ```python
  # BEGIN table first_words.magic (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
  _GRAPH_BAR_WORDS = frozenset({...})    # second words Stata takes as graph bar
  _GRAPH_HBAR_WORDS = frozenset({...})   # ... as graph hbar
  _GRAPH_DOT_WORDS = frozenset({...})    # ... as graph dot
  _FAMILY_FIRST_WORDS = frozenset({...}) # one-word rows: the spellings of hbar dash takes
  # END table first_words.magic
  #: graph's family words dash draws (WP-52 DC-1): insert `dash ' (bar, dot)
  #: or replace the graph word with `dash' (hbar).
  _FAMILY_INSERT = _GRAPH_BAR_WORDS | _GRAPH_DOT_WORDS
  ```

  Rule of the block, over the rows whose `active` is 1 and whose key is `gbar`, `ghbar` or `gdot`: for a row whose word is `graph` with a second word, the set holds every prefix of the second word from its minimum length to the whole word; `_GRAPH_HBAR_WORDS` is the same rule over the second-word spellings Stata takes after `graph` for hbar (the fixture's group, carried as the table's row or column as 52-04 landed it); `_FAMILY_FIRST_WORDS` holds every accepted spelling of each one-word row (`hbar` from its minimum).  All lower case.  `gen_tables.py`'s `FILES` gains `"dash_magic.py"` and `COMMENT` its `"#"`; `--check` and `test/test_tables_generated.py` then cover the block with no new test.  If 52-04 already made the generator write this block, nothing is added to the generator here (to confirm at execution).  `_GRAPH_WORDS` does not change: [S] A gives `gr` as the shortening of `graph`, and WP-51 measured `gra twoway` as rc 199.
- **TR-52-08.2 Rules** (in `_match`'s `_GRAPH_WORDS` arm, before the `_SKIP_KINDS` loop, inside the same `if w2 and ...` test):

  ```python
            if w2 in _FAMILY_INSERT or w2 in _GRAPH_HBAR_WORDS:
                if not masked[e2:].strip(" \t\r\n"):
                    return None                       # D-52-08.b
                if w2 in _FAMILY_INSERT:
                    return pos, pos, "dash ", "rewritten"
                return pos, e1, "dash", "rewritten"   # graph hbar -> dash hbar
  ```

  and, in the twoway arm, the line `if after in _DASH_SUBCOMMANDS:` becomes `if after in _DASH_SUBCOMMANDS or after in _FAMILY_FIRST_WORDS:` (so `twoway hbar ...` is left to Stata's refusal, as `twoway kpi` is).  `_DASH_SUBCOMMANDS` itself is not changed: the help's list of subcommand words stays true.  Nothing else in `_match` changes; its docstring's rule list is brought up to date.  No function is added, so `DASH_MAGIC_FUNCTIONS` in `test/function_test_map.py` needs no entry.
- **TR-52-08.3 Tests rewritten in place** (`test/test_dash_magic_rewrite.py`):
  - `TestHelpers::test_match`: `"graph bar mpg"` leaves the `None` list; added to the expected edits: `m("graph bar mpg", 0) == (0, 0, "dash ", "rewritten")`, `m("gr dot mpg", 0) == (0, 0, "dash ", "rewritten")`, `m("graph hbar mpg", 0) == (0, 5, "dash", "rewritten")`; added to the `None` list: `"graph bar"`, `"graph box mpg"`, `"twoway hbar mpg"`, `"twoway graph bar mpg"`, `"gra bar mpg"`.
  - `TestInvariants::test_only_the_command_word_changes`: the common suffix is trimmed only up to a word boundary (stop when the next character to trim is a word character and the character before it in the typed statement is a word character too), so the hbar edit is read as `graph` -> `dash`; the last assertion becomes `mx == "" or _spelling(mx) or (mx in dm._GRAPH_WORDS and <the word after it in the typed statement> in dm._GRAPH_HBAR_WORDS)`.
  - `TestInvariants::test_no_dash_twoway`: a second pattern over the same statements, `(?<![\w.])dash\s+(?:gr|graph)\s+(\w+)`: group 1 must be in `dm._GRAPH_BAR_WORDS | dm._GRAPH_DOT_WORDS` (D-52-08.c).
  - `TestTheTableFollowsStata::test_group`: its parameters gain the three family groups, read from the WP-52 fixture; for each probe of a group, `dm.rewrite_line(<probe's cmd>)` changes the text if and only if Stata drew with it (`rc == 0` and `effect` true).  This holds the rewriter to Stata's measured answer by what it does to a line, not by comparing two word lists.
  - `test/test_help_claims_notebooks.py::<class>::test_mixed_cells_and_subcommand_words`: the loop's commands become `("graph box mpg", "graph pie mpg", "histogram mpg")`, each left as typed.  If that file's test of the help's "What is rewritten" table fails on the new `graph hbar` row (its rule expects an insertion), its rule is rewritten to take the replaced form; a failing assertion that only compares the help's words is deleted (U-2).
- **TR-52-08.4 Fixture rows** (`test/fixtures/dash_magic_rewrite.tsv`; new family `family`; data `auto`; parity `-` because the release-tier WP-51 script runs the parity column and must not gain rows; the Stata side of these rows is this WP's truth block, TR-52-08.5):

  | id | input | expected |
  |---|---|---|
  | `untouched-2` (changed in place) | `graph bar mpg, over(foreign)` | `dash graph bar mpg, over(foreign)` |
  | `family-1` | `gr bar (mean) mpg, over(rep78)` | `dash gr bar (mean) mpg, over(rep78)` |
  | `family-2` | `graph hbar mpg, over(foreign)` | `dash hbar mpg, over(foreign)` |
  | `family-3` | `gr  hbar mpg, over(foreign)` | `dash  hbar mpg, over(foreign)` |
  | `family-4` | `graph dot mpg, over(rep78)` | `dash graph dot mpg, over(rep78)` |
  | `family-5` | `quietly graph bar mpg, over(foreign) name(g1)` | `quietly dash graph bar mpg, over(foreign) name(g1)` |
  | `family-6` | `graph bar mpg, ///\n    over(foreign)` | `dash graph bar mpg, ///\n    over(foreign)` |
  | `family-7` | `graph bar` | `=` |
  | `family-8` | `graph box mpg, over(foreign)` | `=` |
  | `family-9` | `graph pie, over(rep78)` | `=` |
  | `family-10` | `graph matrix mpg weight price` | `=` |
  | `family-11` | `twoway graph bar mpg` | `=` |
  | `family-12` | `twoway hbar mpg` | `=` |
  | `family-13` | `gra bar mpg, over(foreign)` | `=` |
  | `family-14` | `hbar mpg, over(foreign)` | `=` |
  | `family-15` | `graph bar mpg, over(foreign)\ngraph export zz52.png, replace` | `dash graph bar mpg, over(foreign)\n_dash_skip 2 graph export zz52.png, replace` |

  `untouched-2`'s parity is left at 0 (as typed it is still a Stata command that draws, which is what the WP-51 script runs); its id stays, so the family `untouched` keeps three rows.  Events: `1:rewritten:graph` for `untouched-2`, `family-2`, `-4`, `-5`, `-6`; `1:rewritten:gr` for `family-1` and `family-3`; `-` for the `=` rows; `family-15` as the existing skip rows write a rewritten line followed by a skipped export.  `family-8..10` are the rows WP-53 will change.
- **TR-52-08.5 Truth.**  In `test/test_wp52_truth.cscript`, block `S08 DC-1: the rewriter's family lines` runs each `family` row's rewritten text (and `untouched-2`'s) in Stata with dash on the adopath and asserts rc 0 and a registered or saved graph of the expected key (Q5208-1), and each `=` row's input as typed under plain Stata for its return code (Q5208-2).
- **TR-52-08.6 The notebook test.**  In `scripts/make_notebook_e2e.py`, the table `E2E` gains one cell `("code", "gbar", ["%%stata", 'graph bar mpg, over(foreign) title("Mean mileage")'])` immediately before the cell tagged `off`; the fixture is written by running the generator, never by hand.  `test/test_notebook_e2e.py` gains one test in the class that holds the display rule's tests (`TestTheDisplayRule`), `test_graph_bar_over_is_one_dash_frame`: the cell's outputs hold exactly one dash frame (`_frames`), no Stata SVG (`_svgs`), and the frame's page title is the graph's (`_titles`).  It runs in the notebook tier only; at the base it fails (Stata's picture, no frame), which is the item's red run.
- **TR-52-08.7 Skip messages and the magics' help.**  The skip texts and the notices of `dash_magic.py` are unchanged.

### DC-2: the help

- **TR-52-08.8 `dash.sthlp`.**  All text below is added or changed exactly; `<...>` marks a value read from the code or a hand-back at execution (task 52-08-04).

  1. **Viewer entries.**  After the line `{viewerjumpto "Differences from twoway" "dash##differences"}{...}`:

     ```
     {viewerjumpto "Stata's other graph commands" "dash##graphfamilies"}{...}
     {viewerjumpto "Differences from Stata's other graph commands" "dash##differences_graph"}{...}
     ```

     After `{viewerjumpto "Unsupported Stata twoway options" "dash##unsupported"}{...}`:

     ```
     {viewerjumpto "Unsupported options of graph bar and graph dot" "dash##unsupported_graph"}{...}
     ```

     After `{vieweralsosee "kdensity" "help twoway_kdensity"}{...}`: `{vieweralsosee "graph bar" "help graph_bar"}{...}` and `{vieweralsosee "graph dot" "help graph_dot"}{...}`.
  2. **The section** (D-52-08.e):

     ```
     {marker graphfamilies}{...}
     {title:Stata's other graph commands}

     {pstd}
     {cmd:dash} also draws Stata's {helpb graph bar}, {helpb graph hbar} and
     {helpb graph dot}, in saved pages and in notebooks.  Type the command
     as you type it for Stata, with {cmd:dash} in front:

     {p 8 16 2}{cmd:dash graph bar} {it:yvars} {ifin} {weight} [{cmd:,} {it:options}]{p_end}
     {p 8 16 2}{cmd:dash hbar} {it:yvars} {ifin} {weight} [{cmd:,} {it:options}]{p_end}
     {p 8 16 2}{cmd:dash graph dot} {it:yvars} {ifin} {weight} [{cmd:,} {it:options}]{p_end}

     {pstd}
     {it:yvars}, the statistics, the weights, {cmd:over()} and the options
     are Stata's: see {helpb graph bar} and {helpb graph dot}.  Where Stata
     stops with an error, {cmd:dash} stops with the same message and return
     code, and it leaves the stored results Stata leaves, with
     {cmd:r(filename)} added (see {help dash##results:Stored results}).
     This section and the list after it say only what is different.

     {pstd}
     {ul:Names that mean two things.}  {cmd:bar} and {cmd:dot} are also
     {cmd:twoway} plot types, which {cmd:dash} draws under those names, so
     the word {cmd:graph} is kept for these two alone:

     {p2colset 9 44 46 2}{...}
     {p2col:Typed}Drawn{p_end}
     {p2line}
     {p2col:{cmd:dash bar}, {cmd:dash dot}}{cmd:twoway bar} and {cmd:twoway dot}, as before{p_end}
     {p2col:{cmd:dash graph bar}, {cmd:dash graph dot}}Stata's {cmd:graph bar} and {cmd:graph dot}{p_end}
     {p2col:{cmd:dash gr bar}, {cmd:dash gr dot}}the same: {cmd:gr} is the shortening of {cmd:graph} that Stata takes{p_end}
     {p2col:{cmd:dash hbar}}Stata's {cmd:graph hbar}{p_end}
     {p2colreset}{...}

     {pstd}
     Every other {cmd:dash graph} {it:...}, {cmd:dash graph hbar} among
     them, and every {cmd:dash twoway} {it:...} is refused with
     {cmd:r(198)}.  These graphs cannot be overlaid with other plots:
     {cmd:||} and a plot in parentheses are refused as Stata refuses them.
     {cmd:by()}, {cmd:name()}, {cmd:saving()}, {cmd:nodraw},
     {cmd:scheme()}, the titles, and a dashboard's {cmd:layout()},
     {cmd:tabs()}, {cmd:filter()} and {cmd:link()} work as they do for a
     {cmd:twoway} graph.

     {pstd}
     {ul:Hover.}  Pointing at a bar, a segment of a stacked bar or a dot
     shows its group, the statistic with its name (for example
     {cmd:mean of mpg}) and the number of observations behind it.
     {cmd:hover()} changes it; see {help dash##dashonly:dash's own options}.

     {pstd}
     {ul:Click and selection.}  A click on a bar, a segment or a dot
     highlights its observations in the dashboard's linked graphs and
     filters nothing; a click on empty space clears the highlight.  The
     box-select tool selects every bar or dot the box touches.  The
     lasso selects dots; it does not select bars.  The guide lines,
     dots and rectangles of {cmd:dash graph dot} take neither.  See
     {help dash##linking:Linking and Brushing}.

     {pstd}
     {ul:The data table.}  {opt table} lists what is drawn, one row for
     each bar, segment or dot: its groups, the statistic's name, its
     value and its number of observations; see
     {help dash##table:Data tables}.

     {pstd}
     {ul:Filters.}  A dashboard's filters recompute the statistics from
     the observations that remain.  The categories and their order stay
     as first drawn; when a category has emptied, or the order would have
     changed, the legend says so:
     {cmd:<the mark 52-05 prints, expected "(groups unfiltered)">}.
     ```

     The served application is not named in this section: "Server Mode" already says once that it is suspended, and "in saved pages and in notebooks" is the whole statement of where these graphs are drawn (A-25).  Every sentence about click, box and lasso is checked against 52-05's and 52-06's hand-backs and [B] finding 3 (bars: tap and box, no lasso; scatter markers: all); if a stacked segment or a `meanci` spike behaves otherwise, the sentence is changed to what Chrome showed, not the code.  The filter sentence follows P4-3 (the mark shows only when a group emptied or the order would have changed) and is reworded to what 52-05 landed.  `dash graph hbar`'s refusal is as 52-04 landed (M2); if 52-04 accepts it, the sentence and the table say so.
  3. **The differences list** (D-52-08.e), after the section:

     ```
     {marker differences_graph}{...}
     {title:Differences from Stata's other graph commands}

     {pstd}
     For {cmd:dash graph bar}, {cmd:dash hbar} and {cmd:dash graph dot}.
     What {help dash##differences:Differences from twoway} says about the
     page, {cmd:name()}, fonts and the browser holds here too.

     {phang2}1.  {ul:The command names.}  {cmd:graph bar} and
         {cmd:graph dot} keep the word {cmd:graph}; {cmd:graph hbar} is
         typed {cmd:dash hbar}; see
         {help dash##graphfamilies:Stata's other graph commands}.

     {phang2}2.  {ul:Schemes.}  The gaps, the fill intensity and the dot
         and guide settings of bars and dots are read from the default
         scheme's {cmd:graph bar} and {cmd:graph dot} entries.  Under
         another scheme the titles, axes, text and the colours
         {cmd:p1} to {cmd:p15} follow that scheme, and those bar and dot
         settings stay the default scheme's.

     {phang2}3.  {ul:Filters keep the categories.}  Stata has no filters;
         under a dashboard filter a category with no observations left
         keeps its place, drawn empty.

     {phang2}4.  {ul:Options accepted and not drawn.}  Each is named in
         the command's note; see
         {help dash##unsupported_graph:Unsupported options of graph bar and graph dot}.

     {phang2}5.  {ul:Size.}  Stata draws any number of bars and dots, and
         so does {cmd:dash}; past {cmd:<global>} (<cap>) it prints a note
         that the page may be slow in the browser and draws the graph;
         see {help dash##limits:Resource limits}.
     ```

     Then one item per difference the hand-backs of 52-06 and 52-07 mark "Documented", in their order, each with its own `{marker <id>}{...}` line above it and the sentence the hand-back proposed, edited to the help's style; each BUGS.md entry's Resolution line then reads `Documented <date> (D<n>). dash.sthlp, Differences from Stata's other graph commands item N (dash##<marker>)`.  Item 2 is true only if 52-06 and 52-07 read no other scheme's family entries (A-17); its second sentence is checked against what the `gbar` row of `GlyphMapper._map_shapes` (`dash_render_graph.py`) reads under `scheme(s2color)` and reworded to the measured fact.  Item 3's "drawn empty" is checked against 52-05 (PD-52.11).
  4. **The Unsupported part** (D-52-08.e):

     ```
     {marker unsupported_graph}{...}
     {title:Unsupported options of graph bar and graph dot}

     {pstd}
     Every option {cmd:graph bar}, {cmd:graph hbar} and {cmd:graph dot}
     accept is accepted.  The ones below are not drawn; each that is typed
     is named in the command's note, as for {cmd:twoway}'s
     (see {help dash##unsupported:Unsupported Stata twoway options}):

     {p2colset 9 36 38 2}{...}
     {p2col:Option}Of{p_end}
     {p2line}
     <one {p2col:{opt name()}}graph bar, graph hbar | graph dot{p_end} row per option whose drawn column is 0>
     {p2colreset}{...}
     ```

     The rows are read from the family option tables in `tables/` (A-30; the file and column names as 52-04, 52-06 and 52-07 landed them: the rows of `gbar`, `ghbar` and `gdot` whose "drawn" column is 0) and written by hand once.  If no option is undrawn, the table is replaced by the sentence `Every option of these three commands is drawn.` and the marker and title stay.
  5. **The limit row**, in the `{synoptset 28 tabbed}` table of `{marker limits}`, after `$dash_max_table_rows`'s row and before `{synoptline}`:

     ```
     {synopt:{cmd:<global of the bar_shapes cap>}}bars, bar segments and dots, with the guide dots of {cmd:dash graph dot}, in one graph; default <cap>.  Past it the graph is drawn and a note says the page may be slow in the browser; nothing is refused.{p_end}
     ```

     and, in the section's first paragraph, after "and each has a limit", the sentence: `One of them, the number of bars and dots, only warns.`  The global's name, default and ceiling are read from the soft caps as 52-04 landed them (A-12: the second local beside `_dash_limit_table` in `dash.ado`, `_DASH_WARN_LIMITS` and `_dash_limits(..., kind="warn")` in `dash_render_core.py`; the value measured in 52-06).
  6. **Corrected sentences** (each found by its words, Evidence).
     - "Commands that draw through twoway" becomes: `{ul:Commands that draw through twoway.}  {cmd:dash} takes the place of {cmd:twoway} where a command is typed as {cmd:twoway} (or as one of its plot types), and of {cmd:graph bar}, {cmd:graph hbar} and {cmd:graph dot} (see {help dash##graphfamilies:Stata's other graph commands}); {cmd:histogram}, {cmd:kdensity} and {cmd:lowess} typed as commands, {cmd:marginsplot} and {cmd:sts graph} draw a Stata graph through {cmd:twoway} as before.`  The rest of the paragraph is unchanged.
     - "Only twoway commands go to {cmd:dash}, ..." becomes: `Twoway commands and {cmd:graph bar}, {cmd:graph hbar} and {cmd:graph dot} go to {cmd:dash}, so a cell may show {cmd:dash}'s graphs beside Stata's own pictures -- {cmd:graph box}, {cmd:graph pie}, {cmd:histogram} and the other Stata graph commands -- and nothing is printed about it.`  The notebooks section's rewrite table (the `{p2colset 9 52 54 2}` list under "What is rewritten") gains three rows: `{cmd:graph bar} {it:...}, {cmd:gr bar} {it:...}` -> `{cmd:dash graph bar} {it:...}`; `{cmd:graph hbar} {it:...}` -> `{cmd:dash hbar} {it:...}`; `{cmd:graph dot} {it:...}` -> `{cmd:dash graph dot} {it:...}`, in the form the table's other rows use.
     - "Most of the directives ..." becomes: `Most of the directives {cmd:dash} does not carry govern what it does not draw: the styling of {cmd:graph box}, {cmd:pie} and {cmd:matrix} charts, and margins (the line styles of those names, such as {cmd:tick} and {cmd:pie}, are carried for {cmd:lstyle()}).  The default scheme's file carries the {cmd:graph bar} and {cmd:graph dot} entries that {cmd:dash graph bar}, {cmd:dash hbar} and {cmd:dash graph dot} read; see {help dash##differences_graph:Differences from Stata's other graph commands}.`  It names box, pie and matrix as not drawn, which stays true until WP-53 edits it.
     - "Bar-family settings": after "and {cmd:dash} takes it in silence;" insert `{cmd:dash graph bar} draws it;`.
     - After "{cmd:blabel()} is {cmd:graph bar}'s" insert `(typed on {cmd:dash graph bar} it is taken there)`.
  7. **The Description** (`{marker description}`) gains one sentence where it links its sections: `{cmd:dash} also draws Stata's {cmd:graph bar}, {cmd:graph hbar} and {cmd:graph dot}; see {help dash##graphfamilies:Stata's other graph commands}.`  The title line (`Interactive HTML dashboards from {cmd:twoway} syntax`) is not changed.
  8. **Examples.**  One group in the new section, after the name table's paragraph, in the form the help's other examples use (`{p 12 12 2}{cmd:. ...}{p_end}`): `. sysuse auto, clear`, `. dash graph bar (mean) mpg, over(foreign) over(rep78)`, `. dash hbar (median) price, over(rep78) table`, `. dash graph dot (mean) mpg trunk, over(foreign)`.  They are run by `test/test_help_examples.cscript` with no edit to it (Evidence); each must end rc 0 and print no "ignoring" note, so an option of part 4's table is never used in them.
- **TR-52-08.9 The script's `shown` lines.**  Each inline `{cmd:dash ...}` the new text writes in prose, and each prompt-less command line (the three syntax lines of part 2), is one the script finds and must account for.  For each one the script names when run, add `_hx_pin shown described` followed by the text in compound quotes when an example begins with that text (`dash graph bar`, `dash hbar`, `dash graph dot`), and `_hx_pin shown fragment` with the text otherwise (`dash bar`, `dash dot`, `dash gr bar`, `dash gr dot`, `dash graph`, `dash graph hbar`, `dash twoway`), beside the script's existing `shown` lines.  Whether one line covers every occurrence of the same text, and whether a `{cmd:dash graph bar} {it:yvars}` syntax line is read as `dash graph bar`, is seen from the script's own messages (to confirm at execution).  These lines are the script's bookkeeping for commands it does not run; they are not a test of wording and no Python test of them is written.
- **TR-52-08.9a withdrawn (A-26):** `test/test_help_claims_graph.py` (nine classes) and `TestWP52Sentences` in `test/test_false_sentences.py` (that file was deleted on 03dec2026).

### DC-3: the gallery

- **TR-52-08.10**
  - `scripts/corpus/family_examples.txt` (new, committed): one Stata command per line, `#` comments, a `data:` line before each group (`data: auto`, `data: nlsw88`).  Content: the pair matrices of 52-06 (bar and hbar, as its section lists them) and 52-07 (dot), so every gallery row was already judged as a whole-image pair.
  - `scripts/corpus/gallery.py` gains: `family_page(cmd) -> "graphbar" | "hbar" | "graphdot" | None` (the command's first two words through `dash_magic`'s word sets); `family_dash(cmd) -> str` (`dash_magic.rewrite_line(cmd).text`, so the gallery's dash command is the notebook's rewrite and the two cannot drift); `family_rows(path) -> list` (rows in the shape `write_page` reads: `id` = `family-<page>-<8 hex of sha1(cmd)>`, `example` = `{cmd, dash_cmd, plottype, data}`, `verdict` = `{gallery: True}`); `panel_label(row, side) -> str`, which `panel_texts` calls in place of reading `PANEL_LABELS` directly: `"Stata on graph bar"`, `"Stata on graph hbar"`, `"Stata on graph dot"` for the Stata side of a family row, `PANEL_LABELS[side]` otherwise; and the flag `--families [--only PAGE ...]`, with which `--run` names a scratch folder to work in instead of a corpus run.  The `--families` branch of `main` runs the Stata side through `twoway_run.do_text`'s wrapper (it exports whatever graph is current) and `scripts/stata_slot.sh`, builds the three pages with `build_pages`, dresses them with `dress_pages`, checks each against `PAGE_BYTES_MAX`, times each with `measure_load`, moves the pages and their SVG files into `--gallery`, adds the three names to `corpus.json`'s `_meta.pages` (no other key of that file changes: it is the twoway comparison), and prints each page's size and load time as the twoway branch does.  After it, `scripts/pages_index.py --gallery docs/gallery` puts the menu with the three new entries on every page (D-52-08.g).
  - The index page (`index.html`): `write_index` needs every page's rows, which only a corpus run holds.  If the last corpus run's folder is on disk (the Makefile's `CORPUS_DIR`), the index is rebuilt with the three pages added after twoway's; if it is not, the index is left as it is, the three pages are reached from the Gallery menu, and the maintainer is told so at the checkpoint 52-08-09 (to confirm at execution which holds).
  - Unit tests: one test per new function (`family_page`, `family_dash`, `family_rows`, `panel_label`) and one for the `--families` branch of `main` with the Stata and Chrome steps stubbed as `TestMain` stubs them, all in the existing `test/test_corpus_gallery.py` with helpers in `test/corpus_gallery_helpers.py`; `TestPanelTexts` is rewritten for the label rule, not joined by a second class.  `test/function_test_map.py` holds no entry for `scripts/corpus` functions, so none is added.  No test of the pages' existence, of their links or of README's block is written (A-26).
  - Pages: `docs/gallery/graphbar.html`, `hbar.html`, `graphdot.html`, with their `svg/` files; each under `PAGE_BYTES_MAX`; each timed in headless Chrome by the builder as the others are.

### DC-4: the guide and README

- **TR-52-08.11**
  - Guide: `docs/guide/examples/graph-bar.do` (header in the form of the other examples; `sysuse auto`; `dash graph bar (mean) mpg, over(foreign) over(rep78) name(bars)`; `dash graph dot (mean) mpg trunk, over(rep78) name(dots)`; `dash scatter mpg weight, name(points)`; `dash build, layout(bars dots \ points) link(_all) saving(graph-bar.html) replace`), its page `graph-bar.html`, its `BUILD.md` row (written by the builder), and a section in `docs/guide/guide.md`, placed before `## Jupyter notebooks`: `## Bar and dot charts` with three sentences (what the page shows; click a bar to highlight its cars in the scatter; the name table's one-line form: `dash graph bar` and `dash graph dot` are Stata's `graph bar` and `graph dot`, `dash hbar` is `graph hbar`, `dash bar` and `dash dot` stay twoway's) and the line `@example graph-bar <height>` in the form the other sections use.  Built with `/opt/homebrew/bin/python3.14 scripts/guide_examples.py --only graph-bar`.  The guide's "Jupyter notebooks" section gains one sentence: in a dash cell `graph bar`, `graph hbar` and `graph dot` lines are drawn by dash too.
  - README: the first paragraph's list gains, after "forty-four twoway plot types,", `Stata's graph bar, graph hbar and graph dot (typed dash graph bar, dash hbar and dash graph dot),`; the gallery block between its markers is not edited (D-52-08.g).  The site's landing page and guide page are assembled from these files by `.github/workflows/pages.yml`; nothing is built locally.
  - The page is opened once in headless Chrome from disk by the executor (the launcher of `test/range_probe.py`): it shows a canvas for each of the three graphs and logs no console error.  This is a check by hand before the commit, recorded in the commit body; the click from a bar to the scatter is 52-05's and 52-06's tested behaviour and is not tested again here.

### DC-5: package text and version

- **TR-52-08.12**
  - `dash.pkg` description, its first three `d` lines of text, become:

    ```
    d dash converts Stata twoway plot syntax into interactive dashboards
    d powered by the Bokeh visualization library: forty-four twoway plot types,
    d Stata's graph bar, graph hbar and graph dot (typed dash graph bar,
    d dash hbar and dash graph dot), multi-graph layouts, linked brushing,
    d filter widgets
    ```

    and the sentence "see -help dash-, Differences from twoway and Unsupported Stata twoway options" gains `, and Stata's other graph commands`.  The title line, the platform lines and the keyword lines are not edited; one `d KW: graph bar` line is added.  `d Version: 0.2.0  <ddmonyyyy>` and `d Distribution-Date: <yyyymmdd>` (D-52-08.i).
  - Version: every row of the Evidence table marked "yes" is set to `0.2.0` (and `<ddmonyyyy>` where the line holds a date), by hand.  The files 52-03 created (`_dash_graph.ado`, `dash_graph.mata`, `dash_render_graph.py`) are read: a version line in their header is set the same way; if they were born saying 0.2.0 nothing changes.  `dash.pkg`'s `f` lines for those files were 52-03's (R6); they are read, not added here.
  - `stata.toc`: untouched (it holds no version and no plot-type claim).
  - CHANGELOG: the heading becomes `## 0.2.0, <ddmonyyyy>` (A-22) with its lead sentence (`dash now draws Stata's graph bar, graph hbar and graph dot, in saved pages and notebooks.`), and under `### New in WP-52` one line per item of this section, each added by its item's commit:
    - `` In a notebook's dash cells, `graph bar`, `graph hbar` and `graph dot` lines are drawn by dash. (WP-52, DC-1) ``
    - `` The help has a section for Stata's other graph commands, their differences and the options not drawn. (WP-52, DC-2) ``
    - `` Gallery pages for graph bar, hbar and graph dot. (WP-52, DC-3) ``
    - `` A guide example of bar and dot charts; README names them. (WP-52, DC-4) ``
    - `` Version 0.2.0; the package description names the graph families. (WP-52, DC-5) ``
    52-08-13 checks that every item id of the index's manifest that is still live has its line.

### WE

- **TR-52-08.13** the index's WE.1-WE.7 as amended on 03dec2026:
  - WE.1: every item has its CHANGELOG line; every BUGS.md entry opened in WP-52 is Fixed, ruled (D-number) or Documented in the help.
  - WE.2: no allowance test (A-27).  The page-open time of one page per new type against a twoway page of the same rows is measured with trial T-8's harness and recorded in the ROADMAP entry: `graph bar ..., over()` against `twoway bar` on the same data, and the same for `hbar` and `graph dot` (A-23; A-36: no test holds it).  The everyday run's seconds are recorded in ROADMAP's gate line and `.ultraplan/STATE.md` only if the maintainer asks for the run.
  - WE.3: ROADMAP.md gains `## WP-52 · Groundwork; graph bar, hbar and graph dot — DONE` in WP-51's form: `**GAPS4 closed:** none (a feature; no audit item)`; the user story (PRD section 3's first persona: "As a Stata user with existing code, I want `graph bar`, `graph hbar` and `graph dot` drawn by dash with dash in front, so that a do-file that mixes them with twoway graphs becomes one interactive dashboard, in saved pages and notebooks."); `### Business requirements` summarised from the index (M1-M26, PD-52.1..18, the trial-run amendments, A-25 to A-36, rulings from D93, sections 52-01 and 52-03 to 52-08; 52-02 retired) and one bullet per section; the page-open figures; the gate line with the suites run, their counts and seconds.
  - WE.4: on the maintainer's request only: `make test-all PYTHON=/opt/homebrew/bin/python3.14`, then `make cert-release PYTHON=/opt/homebrew/bin/python3.14`.  Never `cert-all`.
  - WE.5: `test_wp52_truth.cscript` is appended to `local _cert_release` in `test/run_all_cscripts.do` and leaves the default tier's shard balance (`scripts/cert_shards.py rebalance` re-times the shards; read `git show 7ee468e4 -- Makefile test/run_all_cscripts.do` for the steps; the two test files that commit also edited no longer exist); version 0.2.0 is already in place from DC-5 and is re-checked.
  - WE.6: commit `Close WP-52 (WP-52 WE)`; the command given to the maintainer is `git fetch . wp52:main` (A-35: `.ultraplan/` is untracked, so local main is moved without a checkout; it refuses anything but a fast-forward).  Pushing is the maintainer's call (M24).
  - WE.7: `GITNEXUS_LBUG_BUFFER_POOL_SIZE=4294967296 node .gitnexus/run.cjs analyze --index-only --max-file-size 8192` (A-35); then the maintainer is told: run `/ultraplan update` to expand `.ultraplan/sections/section-53-00-outline.md` into WP-53's sections.

## Boundaries

- No change to what any graph draws: `dash_render.py`, the `dash_render_<name>.py` parts (`dash_render_graph.py` among them), `dash.ado`, `_dash_graph.ado`, `dash_parse.mata` and `dash_graph.mata` change only in their version lines (`dash_render_serve.py` in its `_DASH_VERSION` constant alone).  A fault found while documenting is logged in BUGS.md and fixed in its own commit under its owner's item id before this section goes on.
- Nothing for the served application (A-25): no served test, no served wording, no edit to served code beyond the version constant.
- No test of a document's wording, file list or count (U-2); no allowance file or test (A-27).
- The rewriter leaves every line it leaves today except the three family commands: no rule for `graph box`, `hbox`, `pie`, `matrix` (WP-53), `histogram`, `kdensity`, `lowess`, `lpoly` (WP-54) or any other command.
- `tables/first_words.tsv` is edited only through its rows and `scripts/gen_tables.py`; nothing is typed between generated markers (A-34).
- "Differences from twoway" keeps its numbering, and "Unsupported Stata twoway options" its title and its list.
- No second help file (M24).  No text about box, pie or matrix as drawn.  No edition words added; `dash.pkg`'s existing platform lines are left as they are.
- The twoway corpus, its baseline, ledger and verdict fixtures, and the graphs of the existing gallery pages are not rebuilt.
- No suite run without the maintainer's request; no `cert-all`; no push; no commit to `main`.
- No local web server; Chrome opens files from disk; nothing under `/` is listed or touched; no persistent Stata setting; `global dash_nobrowser 1` before any Stata run that builds a page.

## Stata truth

- **Read or written:** the T-3 words fixture (`test/fixtures/wp52_command_words_truth.json` by the index; the name is confirmed at execution), groups `graph_bar`, `graph_hbar`, `graph_dot`: for every prefix of `graph` (g, gr, gra, grap, graph) and every prefix of `bar`, `hbar`, `dot`, the probe `<g> <w> mpg, over(foreign)` with `rc`, first `lines` and `effect` (a graph was drawn), in `scripts/extract_wp51_truth.do`'s row form; `_meta` complete.  If the fixture is absent or a group is missing: create `scripts/extract_wp52_words_truth.do` (copy the probe loop of `scripts/extract_wp51_truth.do`'s `graph_twoway` group), run it with `sh scripts/stata_slot.sh <scratch> <scratch>/run_extract_wp52_words.do`, `git add -f`; then the rows of `tables/first_words.tsv` are checked against it and `scripts/gen_tables.py` is run.
- **Certification:** block `S08 DC-1` in `test/test_wp52_truth.cscript` (Q5208-1, Q5208-2, TR-52-08.5); the help's new examples through `test/test_help_examples.cscript`.
- **Pages built with Stata:** the three gallery pages and the guide page, each through `scripts/stata_slot.sh` by its builder.

## TDD test stubs

Regression tests first (red at the base):

- Test: `test/test_dash_magic_rewrite.py::TestRows::test_family[family]` and `[untouched]` -- the 16 rows of TR-52-08.4 (red: `untouched-2`'s new expectation and `family-1..6`, `-15`).
- Test: `test/test_dash_magic_rewrite.py::TestHelpers::test_match` -- rewritten (TR-52-08.3; red on the three new edits).
- Test: `test/test_dash_magic_rewrite.py::TestInvariants::test_only_the_command_word_changes` and `::test_no_dash_twoway` -- rewritten (TR-52-08.3).
- Test: `test/test_dash_magic_rewrite.py::TestTheTableFollowsStata::test_group[graph_bar]`, `[graph_hbar]`, `[graph_dot]` -- each probe's line is rewritten if and only if Stata drew with it.
- Test: `test/test_help_claims_notebooks.py::<class>::test_mixed_cells_and_subcommand_words` -- rewritten (its loop's commands).
- Test: `test/test_notebook_e2e.py::TestTheDisplayRule::test_graph_bar_over_is_one_dash_frame` (notebook tier; red at the base).
- Test: `test/test_corpus_gallery.py` -- one test per new gallery function and one for the `--families` branch (TR-52-08.10), `TestPanelTexts` rewritten.

Certification cases: Q5208-1 (each rewritten `family` row runs under dash: rc 0, expected key), Q5208-2 (each `=` row's input under Stata: the rc the fixture measured).

Withdrawn (A-26, A-27), none of them written: `TestHelpers::test_dash_subcommands_follow_the_first_words` (it read `dash_parse.mata`'s text; A-30 generates the sets instead); `TestTheTableFollowsStata::test_family_groups` as a comparison of word lists (now the three `test_group` parameters above); `TestInvariants::test_dash_graph_only_before_bar_and_dot` as a test of its own (now part of `test_no_dash_twoway`); `test/test_notebook_e2e.py::TestGraphFamilies` as a class of its own; `test/test_help_claims_graph.py` (nine classes); `test/test_false_sentences.py::TestWP52Sentences`; `test/test_gallery_families.py` (its function tests are in `test_corpus_gallery.py`; `TestThePages` and `TestTheGuide` are not written); `test/test_gallery_families_chrome.py`; every use of `test/test_wp_allowance.py`, `test/test_pkg_metadata.py`, `test/test_help_examples.py`, `test/test_guide_examples.py`, `test/test_pages_index.py`, `test/test_cscript_hygiene.py` and `test/test_test_tiers.py` (deleted on 03dec2026 or never created).

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| Family rewrite rows, the edit `_match` returns, the invariants | pytest `test/test_dash_magic_rewrite.py` | `dash_magic_rewrite.tsv` | make test |
| The rewriter follows Stata's measured spellings | pytest `test/test_dash_magic_rewrite.py::TestTheTableFollowsStata::test_group` | the T-3 words fixture | make test |
| The generated word sets are the table's | `scripts/gen_tables.py --check`; pytest `test/test_tables_generated.py` (existing) | `tables/first_words.tsv` | make test |
| Rewritten lines run under dash; left lines' Stata codes | cscript `test_wp52_truth.cscript` block S08 | the same rows | cert |
| `graph bar` with `over()` inline in a kernel | pytest `test/test_notebook_e2e.py::TestTheDisplayRule::test_graph_bar_over_is_one_dash_frame` | `notebook_e2e.ipynb` (generator) | test-notebook |
| The help's new examples run in Stata, and the help renders | cscript `test_help_examples.cscript` (existing; reads the help at run time) | `dash.sthlp` | cert |
| The gallery builder's new functions | pytest `test/test_corpus_gallery.py` | `family_examples.txt`, stubs | make test |
| Today's commands draw as before | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` | the output record's baseline | every item's close |

**How the documents are checked.**  No test reads the wording of the help, CHANGELOG, README, gallery or guide (U-2).  They are checked in three ways, all by task:
1. **By building.**  The help's examples are run in Stata by the existing `test/test_help_examples.cscript`, which reads every `{cmd:. ...}` line from `dash.sthlp` at run time, runs each in a fresh group, and renders the whole file with Stata's translator; a new example joins it by being written in the help, and a command the help shows without running needs one `_hx_pin shown` line (TR-52-08.9).  The gallery pages are built from Stata and timed in headless Chrome by their builder; the guide page is built by `scripts/guide_examples.py`.
2. **By reading against the code.**  Every fact the help states is written first into `<scratch>/52-08-facts.txt` with the code or hand-back it was read from (52-08-04), and the text is written from that file.
3. **By the maintainer.**  The rendered help section (52-08-06) and the three gallery pages (52-08-09) are shown to the maintainer before their commits; the guide page is named in the hand-over (52-08-19).

The time this section adds to the everyday run is not budgeted (A-27).  Its additions are a few fixture rows and five small gallery tests; a test that proves slow goes to the batch or release tier.

**Acceptance criteria.**
- **AC-52-08.1** All 16 rows of TR-52-08.4 pass; every other row of the fixture passes unchanged; the invariants pass.
- **AC-52-08.2** The rewriter rewrites exactly the family probes Stata drew with; `scripts/gen_tables.py --check` exits 0; block S08 passes with no skip.
- **AC-52-08.3** The notebook test passes on `.venv-notebook`: one dash frame, no Stata picture.
- **AC-52-08.4** `help dash` shows the new section, list and part; `test_help_examples.cscript` ends with every check passed, the three new examples among the commands it ran.
- **AC-52-08.5** The Unsupported part lists the options whose "drawn" column is 0 in the family option tables; the differences list holds an item for every "Documented" BUGS.md entry of WP-52.  (Checked by reading, in 52-08-04 and 52-08-13.)
- **AC-52-08.6** `docs/gallery/graphbar.html`, `hbar.html` and `graphdot.html` exist, are in the Gallery menu, open in headless Chrome under the builder's timing, and the maintainer has looked at them; `docs/guide/examples/graph-bar.html` is built and recorded in BUILD.md by the builder.
- **AC-52-08.7** `grep -n "0\.1\.0" dash.ado dash.pkg dash.sthlp dash_setup.ado dash_setup.sthlp dash_parse.mata dash_render.py dash_render_serve.py` returns only the lines the Evidence table marks "no" or "left".
- **AC-52-08.8** withdrawn (A-27): the allowance.
- **AC-52-08.9** WE: ROADMAP entry present with the page-open figures; `test_wp52_truth.cscript` in `_cert_release`; the maintainer's requested runs green with no skips (G2); closing commit made; the command for local main given; index rebuilt.
- **AC-52-08.10** `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` reports no difference at each item's close.

## Tasks

**Commit boundary.**  DC-1: 52-08-01, -02 (no commits), 52-08-03 commits `Send graph bar, hbar and dot lines of a dash cell to dash (WP-52 DC-1)`.  DC-2: 52-08-04, -05 (no commits), 52-08-06 commits `Document Stata's other graph commands in the help (WP-52 DC-2)`.  DC-3: 52-08-07 .. -09 (no commits), 52-08-10 commits `Add gallery pages for graph bar, hbar and dot (WP-52 DC-3)`.  DC-4: 52-08-11 commits `Add a guide example of bar and dot charts (WP-52 DC-4)`.  DC-5: 52-08-12 commits `Step the version to 0.2.0 (WP-52 DC-5)`.  WE: 52-08-13 .. -16 (no commits), 52-08-17 commits `Close WP-52 (WP-52 WE)` on `wp52` after the section's commits are landed; 52-08-18, -19 hand over.  `$WT` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wp52-s08`.  `<nbpy>` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python`.

```xml
<task type="auto" id="52-08-01">
  <name>Write DC-1's failing rewriter tests</name>
  <files>test/fixtures/dash_magic_rewrite.tsv, test/test_dash_magic_rewrite.py, scripts/make_notebook_e2e.py</files>
  <action><![CDATA[Read trial-run-52.md (T-3), and in dash_magic.py the word sets, _match and rewrite_cell's event code.  Run GitNexus impact (upstream) on _match and report callers and risk; HIGH or CRITICAL is reported to the maintainer before any edit; UNKNOWN is confirmed by a text search.  Change row untouched-2 in place and add rows family-1..family-15 of TR-52-08.4 (tab-separated, the \n escape the reader takes, parity `-').  Rewrite test_match, test_only_the_command_word_changes, test_no_dash_twoway and test_group as TR-52-08.3 says, and the loop of test_mixed_cells_and_subcommand_words in test/test_help_claims_notebooks.py; write no new test function in these files.  Add the gbar cell to E2E in scripts/make_notebook_e2e.py (TR-52-08.6), run the generator with <nbpy> to rewrite test/fixtures/notebook_e2e.ipynb, and add test_graph_bar_over_is_one_dash_frame to TestTheDisplayRule in test/test_notebook_e2e.py.  Append block "S08 DC-1: the rewriter's family lines" with Q5208-1 and Q5208-2 above the marker of test/test_wp52_truth.cscript.  Run the file test/test_dash_magic_rewrite.py under /opt/anaconda3/bin/python3 (-m pytest, -q -n0) on the unmodified code, and the notebook test alone under <nbpy> (-m pytest test/test_notebook_e2e.py -m notebook_e2e -n 0 -q -k "graph_bar_over"); save both outputs to <scratch>/52-08-01-failure.txt.  Commit nothing.]]></action>
  <verify><![CDATA[the first run fails on test_family[family], test_family[untouched] (untouched-2), test_match and the three family parameters of test_group (AttributeError: _GRAPH_BAR_WORDS, or the fixture's rows not rewritten); every other test of the file still passes; the notebook test fails with no dash frame in the gbar cell; <nbpy> scripts/make_notebook_e2e.py --check exits 0; failure saved]]></verify>
  <done>DC-1's failing tests existed and their failure was saved.</done>
</task>

<task type="auto" id="52-08-02">
  <name>Measure the family words if missing</name>
  <files>scripts/extract_wp52_words_truth.do, test/fixtures/wp52_command_words_truth.json, tables/first_words.tsv</files>
  <action><![CDATA[If the T-3 words fixture exists with the groups graph_bar, graph_hbar and graph_dot and a complete _meta, change nothing and record its name in <scratch>/52-08-notes.txt.  Otherwise create scripts/extract_wp52_words_truth.do from the graph_twoway probe loop of scripts/extract_wp51_truth.do: for each prefix of graph (g gr gra grap graph) and each prefix of bar, hbar and dot, run `capture noisily <g> <w> mpg, over(foreign)' on sysuse auto with `graph drop _all' before it, and record group, word, cmd, rc, lines, effect (a graph exists afterwards).  Drive it with <scratch>/run_extract_wp52_words.do through sh scripts/stata_slot.sh <scratch> <that file>; console binary only; no persistent setting.  git add -f the fixture.  Then read tables/first_words.tsv: the minimum spellings of its gbar, ghbar and gdot rows must give exactly the spellings the fixture's probes drew with; a row that does not is corrected in the table (never between generated markers) and scripts/gen_tables.py is run.]]></action>
  <verify><![CDATA[/opt/homebrew/bin/python3.14 <scratch>/show_words.py (a five-line script file that loads the fixture and prints its groups and the keys of _meta) -> a list holding 'graph_bar', 'graph_dot', 'graph_hbar' and ['born_date', 'dash_commit', 'extracted', 'source', 'stata_version']; /opt/homebrew/bin/python3.14 scripts/gen_tables.py --check -> exit 0]]></verify>
  <done>Stata's accepted spellings of graph bar, hbar and dot were in a committed fixture and the first-word table agreed with them.</done>
</task>

<task type="auto" id="52-08-03">
  <name>Write the family rules; commit DC-1</name>
  <files>dash_magic.py, scripts/gen_tables.py, CHANGELOG.md</files>
  <action><![CDATA[If dash_magic.py holds no generated block for the family words: add "dash_magic.py" to FILES and "#" to COMMENT in scripts/gen_tables.py, add the block `first_words.magic' with the rule of TR-52-08.1 (GitNexus impact on each generator function edited first), put its BEGIN and END marker lines after _SHORTCUT_WORDS in dash_magic.py and run the generator; then add _FAMILY_INSERT below the block by hand.  In _match add the rule of TR-52-08.2 in the _GRAPH_WORDS arm before the _SKIP_KINDS loop, and `or after in _FAMILY_FIRST_WORDS' to the subcommand guard of the twoway arm.  Leave the guard on _ALL_TWOWAY_PREFIXES and _ALL_GRAPH_PREFIXES as it is (D-52-08.c).  Update _match's docstring's rule list.  One row is added to the TSV for each further spelling of the second words the fixture accepts.  Run the rewriter's test file on both interpreters, test/test_tables_generated.py, test/test_help_claims_notebooks.py, test/test_function_test_map.py, block S08 through the slot driver (WP52_ONLY=S08, global dash_nobrowser 1), the notebook file under <nbpy>, and make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14.  Add DC-1's CHANGELOG line.  git -C $WT pull --ff-only . wp52; GitNexus detect_changes (scope all), re-run if partial or truncated.  Commit `Send graph bar, hbar and dot lines of a dash cell to dash (WP-52 DC-1)'; body: the failure text, `Regression: test/test_dash_magic_rewrite.py::TestRows::test_family[family] -- failed at <base sha> with <text>', one `Rewritten: <node> -- <why>' line for each test of TR-52-08.3, `Fixture: <the words fixture> (<script>)', and the notebook test's seconds.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_tables_generated.py test/test_help_claims_notebooks.py test/test_function_test_map.py -q -n0 -> pass; /opt/homebrew/bin/python3.14 -m pytest test/test_dash_magic_rewrite.py -q -n0 -> pass; /opt/homebrew/bin/python3.14 scripts/gen_tables.py --check -> exit 0; block S08 prints "S08 end", 0 failed, 0 skipped; the notebook file passes under <nbpy> with none skipped; make arch-check-fast -> no difference; git log -1 --format=%s -> ends "(WP-52 DC-1)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>DC-1 was committed: the three family commands are rewritten, every other graph line is left as before, and graph bar is drawn inline in a real kernel.</done>
</task>

<task type="auto" id="52-08-04">
  <name>Collect the facts the help states</name>
  <files>none</files>
  <action><![CDATA[Read the hand-backs of 52-06 and 52-07 (the options accepted and not drawn, the Documented differences with their proposed sentences, what click, box and lasso do on each shape in Chrome), 52-05's filter mark and table columns, 52-04's refusal text for other `dash graph ...' words and its bar_shapes soft cap (global name, default, ceiling), and the family option tables in tables/ (the rows of gbar, ghbar and gdot whose drawn column is 0).  Check each against the landed code: the soft cap in dash.ado beside _dash_limit_table and in dash_render_core.py (_DASH_WARN_LIMITS, _dash_limits); the hover fields and table columns in dash_render_graph.py; whether `dash graph hbar' is refused, by running it once in a slot.  Write every value to <scratch>/52-08-facts.txt, one per line with the file and name it was read from; every <...> of TR-52-08.8 is filled from that file and from nowhere else.  A fact the code contradicts is reported to the maintainer before the help is written.]]></action>
  <verify><![CDATA[<scratch>/52-08-facts.txt has one filled line for each <...> of TR-52-08.8 (the filter mark, the global, the cap and ceiling, the undrawn options by family, each Documented difference with its BUGS.md id), each naming its source; no line is empty]]></verify>
  <done>Every fact the help will state was read from the landed code and written down with its source.</done>
</task>

<task type="auto" id="52-08-05">
  <name>Write the help's family sections</name>
  <files>dash.sthlp, BUGS.md</files>
  <action><![CDATA[Apply TR-52-08.8 parts 1-8 to dash.sthlp in file order: the viewer entries; the Description sentence; the corrected sentence under "Commands that draw through twoway"; the new section {marker graphfamilies} with its examples and the list {marker differences_graph} immediately before {marker subcommands} (D-52-08.e), with one further numbered item and {marker <id>}{...} line per Documented difference; the three rewrite-table rows and the corrected sentence in the notebooks section; the limit row and its sentence in {marker limits}; the corrected sentence in the scheme section; the two insertions in the twoway Unsupported section; the part {marker unsupported_graph} immediately before {marker dependencies}.  Use the exact SMCL of TR-52-08.8, filling each <...> from <scratch>/52-08-facts.txt; escape braces and dollars as the file does ({c -(}, {c )-}, {c S|} where needed).  Do not renumber "Differences from twoway"; do not change the twoway Unsupported section's title or list.  Write "saved pages and notebooks" where the text says where the graphs are drawn, and do not name served dashboards.  Set each closed BUGS.md entry's Resolution line to the Documented form of TR-52-08.8 part 3.  Grep the new text by hand for edition words, capitalised command words, heatmap, sunflower, matamatrix, and `dash box', `dash pie', `dash matrix', `dash hbox'.]]></action>
  <verify><![CDATA[grep -c "{marker graphfamilies}\|{marker differences_graph}\|{marker unsupported_graph}" dash.sthlp -> 3; grep -n "takes the place of {cmd:twoway} only\|Only twoway commands go to" dash.sthlp -> no line; grep -n "34\.  {ul:Resource limits.}" dash.sthlp -> one line, above {marker graphfamilies}; git diff dash.sthlp | grep "^+" | grep -c "<the \|<global\|<cap>\|<one " -> 0 (no unfilled value)]]></verify>
  <done>dash.sthlp documented the graph families, their differences and limits, written from the collected facts.</done>
</task>

<task type="checkpoint" id="52-08-06">
  <name>Run the help's examples; commit DC-2</name>
  <files>none</files>
  <action><![CDATA[Run test/test_help_examples.cscript through its two-line slot driver (it sets global dash_nobrowser 1 itself after cscript).  For each shown command it names as unpinned, add the _hx_pin shown line of TR-52-08.9; for an example that fails, fix the help or log the fault in BUGS.md and fix the code first (never weaken the script).  Run test/test_help_claims_notebooks.py, test/test_help_claims_8.py and test/test_unsupported_report_is_true.py under /opt/anaconda3/bin/python3 (-m pytest, -q -n0): a failing assertion that only compares the help's words is deleted and named in the commit body (U-2); one that shows the help is wrong is fixed in the help; test_unsupported_report_is_true.py must not change at all (if it fails, the edit touched the twoway list by mistake: undo that).  Print the new sections as text (a slot do-file that runs `type dash.sthlp, smcl' is enough) and show the maintainer the rendered "Stata's other graph commands", the differences list and the Unsupported part; ask: "Is this help text right to commit?"  On a yes: add DC-2's CHANGELOG line; make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14; git -C $WT pull --ff-only . wp52; GitNexus detect_changes (scope all).  Commit `Document Stata's other graph commands in the help (WP-52 DC-2)'; body: the examples the script ran and its last line, each deleted assertion as `Removed: <node> -- wording only (U-2)', and one line per Documented difference naming its BUGS.md id and item number.]]></action>
  <verify><![CDATA[test_help_examples.cscript ends with every check passed, its log showing the three new dash commands run with rc 0; the three pytest files pass; git diff --stat <base> -- test/test_unsupported_report_is_true.py -> empty; the maintainer answered yes; git log -1 --format=%s -> ends "(WP-52 DC-2)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>The help's new examples ran in Stata, the maintainer read the text, and DC-2 was committed.</done>
</task>

<task type="auto" id="52-08-07">
  <name>Write the gallery's families mode</name>
  <files>scripts/corpus/gallery.py, scripts/corpus/family_examples.txt, test/test_corpus_gallery.py</files>
  <action><![CDATA[Write the tests of TR-52-08.10 in test/test_corpus_gallery.py first (one per new function, one for the --families branch with Stata and Chrome stubbed as TestMain stubs them; TestPanelTexts rewritten for the label rule; shared helpers go in test/corpus_gallery_helpers.py) and save their red run to <scratch>/52-08-07-failure.txt.  Create scripts/corpus/family_examples.txt from the pair matrices of 52-06 and 52-07.  Run GitNexus impact on panel_texts and main, then add to scripts/corpus/gallery.py: family_page, family_dash, family_rows, panel_label, and the --families [--only PAGE ...] branch of main (D-52-08.g, D-52-08.h), reusing write_page, panel_page, build_pages, dress_pages and measure_load; the Stata side goes through twoway_run.do_text's wrapper and scripts/stata_slot.sh; twoway rows and their labels are untouched; the branch adds the three names to corpus.json's _meta.pages and changes no other key.  Update the module docstring's usage lines.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_corpus_gallery.py -q -n0 -> pass; /opt/homebrew/bin/python3.14 -m pytest test/test_corpus_gallery.py -q -n0 -> pass; <scratch>/52-08-07-failure.txt holds the red run]]></verify>
  <done>The gallery builder could build pages for graph bar, hbar and graph dot apart from the twoway corpus.</done>
</task>

<task type="auto" id="52-08-08">
  <name>Build the three gallery pages</name>
  <files>docs/gallery/graphbar.html, docs/gallery/hbar.html, docs/gallery/graphdot.html</files>
  <action><![CDATA[One heavy job at a time.  Run /opt/homebrew/bin/python3.14 scripts/corpus/gallery.py --families --run <scratch>/family_run --gallery docs/gallery --pages-url "<the Makefile's GALLERY_URL>" (each page is one dash build in its own Stata session through scripts/stata_slot.sh; the builder times each page in headless Chrome from disk).  It writes graphbar.html, hbar.html, graphdot.html, their svg files and corpus.json's page list.  Then run /opt/homebrew/bin/python3.14 scripts/pages_index.py --gallery docs/gallery so every page's Gallery menu lists the three.  If the last corpus run's folder is on disk, rebuild index.html with the three pages added; if not, leave it and note that for the checkpoint.  A drawn difference seen on a page is measured with scripts/corpus/pairs.py and logged in BUGS.md before anything else (D90), and fixed under its owner's item before this section goes on.  Stage the pages as the existing ones are tracked (read .gitignore's docs/gallery rules).]]></action>
  <verify><![CDATA[ls docs/gallery/graphbar.html docs/gallery/hbar.html docs/gallery/graphdot.html -> all three exist; the builder's output names each with its size under 10 MB and a load time; git diff --stat -- docs/gallery/corpus.json shows the page list alone changed; /opt/anaconda3/bin/python3 -m pytest test/test_corpus_gallery.py test/test_no_secrets.py -q -n0 -> pass]]></verify>
  <done>The three gallery pages were built from Stata, timed in Chrome and listed in the Gallery menu.</done>
</task>

<task type="checkpoint" id="52-08-09">
  <name>Show the gallery pages</name>
  <files>none</files>
  <action><![CDATA[Tell the maintainer the three paths (docs/gallery/graphbar.html, hbar.html, graphdot.html), each page's size and load time, how many examples each holds, whether index.html was rebuilt or left (and why), and any difference logged while building.  Ask: "Please open the three pages (G3 asks that you have looked at them).  Are they right to commit?"  Change nothing until the answer; a page the maintainer faults is fixed at its cause (the example list, the builder, or the drawing code under its owner's item) and rebuilt.]]></action>
  <verify><![CDATA[the maintainer answered that the three pages were looked at and may be committed, or named what to fix]]></verify>
  <done>The maintainer had looked at the gallery pages for graph bar, hbar and graph dot.</done>
</task>

<task type="auto" id="52-08-10">
  <name>Commit DC-3</name>
  <files>CHANGELOG.md</files>
  <action><![CDATA[Add DC-3's CHANGELOG line.  Re-run test/test_corpus_gallery.py on both interpreters and make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14.  git -C $WT pull --ff-only . wp52; GitNexus detect_changes (scope all).  Commit `Add gallery pages for graph bar, hbar and dot (WP-52 DC-3)'; body: the text of <scratch>/52-08-07-failure.txt, `Regression: test/test_corpus_gallery.py::<class>::<test of family_rows> -- failed at <base sha> with <text>', `Rewritten: test/test_corpus_gallery.py::TestPanelTexts -- the label is the row's', the three pages' sizes and load times, `Fixture: scripts/corpus/family_examples.txt', and that the maintainer looked at the pages.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_corpus_gallery.py -q -n0 -> pass; make arch-check-fast -> no difference; git log -1 --format=%s -> ends "(WP-52 DC-3)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>DC-3 was committed on wp52-s08.</done>
</task>

<task type="auto" id="52-08-11">
  <name>Write the guide example and README; commit DC-4</name>
  <files>docs/guide/examples/graph-bar.do, docs/guide/guide.md, README.md</files>
  <action><![CDATA[Create docs/guide/examples/graph-bar.do (TR-52-08.11) and build it with /opt/homebrew/bin/python3.14 scripts/guide_examples.py --only graph-bar (not `make guide': that also runs the notebook page); the builder writes graph-bar.html and BUILD.md's row.  Add guide.md's section `## Bar and dot charts' before `## Jupyter notebooks' with its @example line, and the one sentence in the notebooks section.  Add README's words to its first paragraph; leave the gallery block.  Open graph-bar.html once from disk in headless Chrome with the launcher of test/range_probe.py (a scratch script file, not a test): three canvases, no console error.  Run test/test_help_claims_notebooks.py under /opt/anaconda3/bin/python3 (it reads README's notebook section); a failing assertion that only compares words is deleted and named (U-2).  Add DC-4's CHANGELOG line; make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14; pull --ff-only; detect_changes.  Commit `Add a guide example of bar and dot charts (WP-52 DC-4)'; body: the page's size, what Chrome showed, and that no test of the guide's or README's wording exists (U-2).]]></action>
  <verify><![CDATA[ls docs/guide/examples/graph-bar.html -> exists; grep -c "graph-bar" docs/guide/examples/BUILD.md docs/guide/guide.md -> at least 1 each; the scratch Chrome run printed 3 canvases and 0 console errors; git log -1 --format=%s -> ends "(WP-52 DC-4)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>DC-4 was committed: the guide had a bar and dot example built from Stata and README named the families.</done>
</task>

<task type="auto" id="52-08-12">
  <name>Step the version to 0.2.0</name>
  <files>dash.pkg, dash.ado, dash_render_serve.py</files>
  <action><![CDATA[List the places again: grep -n "0\.1\.0" dash.ado dash.pkg dash.sthlp dash_render*.py dash_setup.ado dash_setup.sthlp dash_parse.mata dash_magic.py dash_setup_lib.py _dash_graph.ado dash_graph.mata, and compare with the Evidence table; a place the table lacks is reported and stepped if it states the current version.  Apply TR-52-08.12 in full by hand: dash.pkg's description, KW line, Version and Distribution-Date; every row marked "yes" (dash.ado's three header lines, dash_parse.mata's two, dash_setup.ado's, the two help files' line 2, dash_render.py's docstring line, _DASH_VERSION in dash_render_serve.py and nothing else in that file); the headers of the files 52-03 created if they carry one.  Leave the comment above _dash_plot, dash_setup.ado's "0.1.0_1" strings, stata.toc and (until ruled, Notes) the three examples/*.do headers.  CHANGELOG: date the `## 0.2.0' heading, check its lead sentence says "saved pages and notebooks", add DC-5's line; the `## 0.1.0, 19nov2026' heading stays below it.  Run GitNexus detect_changes; the only symbol-level change must be the version constant.  Run test/test_packaging.py, test/test_help_claims_8.py, test/test_installed_layout.py and test/test_tables_generated.py under /opt/anaconda3/bin/python3, and make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14.  There is no red test for this item (the test that held the version lines equal was deleted on 03dec2026): say so in the commit body, never that a test was seen failing.  Commit `Step the version to 0.2.0 (WP-52 DC-5)'; body: the list of places stepped and of places left with the reason.]]></action>
  <verify><![CDATA[grep -n "0\.1\.0" dash.ado dash.pkg dash.sthlp dash_setup.ado dash_setup.sthlp dash_parse.mata dash_render.py dash_render_serve.py -> only the _dash_plot comment and dash_setup.ado's "0.1.0_1" lines; grep -c "0\.2\.0" dash.pkg -> at least 1; grep -n "^\*! Version: 0\.2\.0" dash.ado -> one line, and its number equals _DASH_VERSION in dash_render_serve.py; the four pytest files pass; make arch-check-fast -> no difference; git log -1 --format=%s -> ends "(WP-52 DC-5)"]]></verify>
  <done>DC-5 was committed: every shipped file said 0.2.0 and the package description named the graph families.</done>
</task>

<task type="auto" id="52-08-13">
  <name>Audit WP-52's items and differences</name>
  <files>ROADMAP.md, CHANGELOG.md, BUGS.md</files>
  <action><![CDATA[After the section's five commits are landed on wp52 by the batch's cherry-pick (index k.3), work in the main checkout on wp52.  WE.1: take the live item ids from the index's manifest as amended on 03dec2026 (52-02's TS-1 and TS-2 are retired; a served item moved to a "Deferred" list is not live); for each, grep CHANGELOG.md's `### New in WP-52' for `(WP-52, <id>)' and git log for a subject ending `(WP-52 <id>)'; list any missing.  For each BUGS.md entry opened since the WP's base (git diff <base>..HEAD -- BUGS.md), check its Resolution line is Fixed, a ruling (D-number, Will not be fixed for D88/D89), or Documented with an item that exists in dash.sthlp; read the Unsupported part against the family option tables once more (AC-52-08.5).  Write the result to <scratch>/52-08-we1.txt.  Fix a missing CHANGELOG line here; a missing commit or an open difference is reported at the next checkpoint, not papered over.  Write ROADMAP.md's entry `## WP-52 · Groundwork; graph bar, hbar and graph dot — DONE' in the form of TR-52-08.13 WE.3, leaving the page-open figures and the gate line's numbers as `<to fill>'.  Commit nothing yet.]]></action>
  <verify><![CDATA[<scratch>/52-08-we1.txt lists every live item id with a CHANGELOG line and a commit, or names the missing ones; every WP-52 BUGS.md entry has a closing form or is named as open; grep -c "^## WP-52 · " ROADMAP.md -> 1]]></verify>
  <done>Every item and every difference of WP-52 was accounted for and the ROADMAP entry was drafted.</done>
</task>

<task type="auto" id="52-08-14">
  <name>Measure the page-open time</name>
  <files>ROADMAP.md</files>
  <action><![CDATA[A-23.  With the harness trial T-8 left (52-01; its path and usage are in trial-run-52.md), build in one Stata slot, on sysuse nlsw88 with global dash_nobrowser 1, the pairs: `dash graph bar (mean) wage, over(occupation)' against `dash bar' on the same rows collapsed to the same means (twoway bar's data); `dash hbar' with the same specification against the same twoway page drawn `horizontal'; `dash graph dot (mean) wage, over(occupation)' against `dash dot' on the collapsed rows.  Open each saved page from disk in headless Chrome five times under each Bokeh version and take the median time to the first drawn frame, as T-8 measured it.  Write the six medians and the three differences into ROADMAP's WP-52 entry as one table.  No test holds these numbers (A-36).  A family page slower than its twoway page by more than the threshold the maintainer set at T-8 is reported at the next checkpoint with its cause, not hidden.]]></action>
  <verify><![CDATA[ROADMAP.md's WP-52 entry holds a table of three rows (graph bar, hbar, graph dot), each with the family page's median, the twoway page's median and the Bokeh versions measured; the six pages are in <scratch>, none in the repository (git status --short shows ROADMAP.md alone from this task)]]></verify>
  <done>The page-open time of each new type beside a twoway page was measured and recorded in ROADMAP.</done>
</task>

<task type="checkpoint" id="52-08-15">
  <name>Offer the everyday run</name>
  <files>none</files>
  <action><![CDATA[Report <scratch>/52-08-we1.txt, the page-open table and anything open.  Ask the maintainer: "WE.2: the everyday run's time is recorded at the close only if you ask for the run.  Shall I run `make test PYTHON=/opt/homebrew/bin/python3.14' now?  It took about three minutes at the consolidation's close and is the only heavy job that will run."  Run it only on a yes; never start it while another suite is running; read its log, never relaunch to check.  If the run is over 300 s, do not close: report its slowest files from the log and propose which move to the batch or release tier, for the maintainer to rule (U-4).  On a no, write "everyday run not requested" in the gate line.]]></action>
  <verify><![CDATA[the maintainer answered; if yes: the run's log shows every test passed and a wall time under 300 s, and the seconds are written into ROADMAP's gate line and .ultraplan/STATE.md; if no: the gate line says the run was not requested]]></verify>
  <done>The everyday run's time was recorded on the maintainer's request, or recorded as not requested.</done>
</task>

<task type="checkpoint" id="52-08-16">
  <name>Ask for the closing suites</name>
  <files>none</files>
  <action><![CDATA[WE.5 first, uncommitted: add test_wp52_truth.cscript to `local _cert_release' in test/run_all_cscripts.do and take it out of the default tier's shards (git show 7ee468e4 -- Makefile test/run_all_cscripts.do shows the steps; /opt/homebrew/bin/python3.14 scripts/cert_shards.py rebalance rewrites the shard and seconds blocks, then scripts/cert_shards.py check must pass).  Then ask the maintainer: "WE.4: may I run `make test-all PYTHON=/opt/homebrew/bin/python3.14' and then `make cert-release PYTHON=/opt/homebrew/bin/python3.14'?  Together about 25 minutes; one after the other; cert-all is not run."  Run them only on a yes, in that order, each to its end before the next starts; copy the gate logs from TMPDIR (dash_all_tests.*/ and dash_cert.*/) to <scratch>.  If red: a stale fixture is updated, a regression is fixed in the code without changing its test, and only the failed tests are rerun (index k.5); a third full launch needs FULL_SUITE_RERUN=1 and the maintainer's word.]]></action>
  <verify><![CDATA[scripts/cert_shards.py check -> passes; the maintainer answered; if yes: make test-all ended green with no skips (pytest count, notebook tier, cert n/n) and make cert-release ended green with test_wp52_truth.cscript among its scripts; the counts and seconds are in ROADMAP's gate line]]></verify>
  <done>The suites the maintainer asked for ran green and the truth script was in the release tier.</done>
</task>

<task type="auto" id="52-08-17">
  <name>Commit the close of WP-52</name>
  <files>ROADMAP.md, test/run_all_cscripts.do</files>
  <action><![CDATA[Fill ROADMAP's gate line (suites run or not requested, counts, seconds, the head sha tested).  Re-check WE.5's version: the grep of 52-08-12's verify.  Update .ultraplan/STATE.md (WP-52 closed, date, head); it is untracked and is not part of the commit.  git merge --ff-only main (the main checkout's pull form) to pick up anything landed; GitNexus detect_changes (scope compare, base main), re-run if partial or truncated.  Commit on wp52: `Close WP-52 (WP-52 WE)'; body: the gate line, the page-open table's three differences, the count of pairs judged and of differences Documented, and the rulings made (D93 onward).  grep the message for claude|anthropic before and after.]]></action>
  <verify><![CDATA[git log -1 --format=%s -> "Close WP-52 (WP-52 WE)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0; git branch --show-current -> wp52; grep -n "_cert_release" test/run_all_cscripts.do | grep -c "test_wp52_truth.cscript" -> 1]]></verify>
  <done>WP-52 was closed with one commit on wp52.</done>
</task>

<task type="auto" id="52-08-18">
  <name>Rebuild the code index</name>
  <files>none</files>
  <action><![CDATA[Run `GITNEXUS_LBUG_BUFFER_POOL_SIZE=4294967296 node .gitnexus/run.cjs analyze --index-only --max-file-size 8192' from the repository root (A-35).  Remove the batch's worktree (git worktree remove ../dash-wt/wp52-s08) after confirming its branch's commits are on wp52 (git branch --contains each sha).  Check disk space (df -h .) and report it.]]></action>
  <verify><![CDATA[the analyze command ends without error and reports a symbol count above the 13,732 of the WP's start; git worktree list -> no wp52-s08 line]]></verify>
  <done>The code index matched the closed work package and the worktree was removed.</done>
</task>

<task type="checkpoint" id="52-08-19">
  <name>Hand over WP-52 and name WP-53</name>
  <files>none</files>
  <action><![CDATA[Tell the maintainer, in plain words: WP-52 is closed at <sha> on wp52; the suites run and their results, or that they were not requested; the page-open figures; the gallery pages (docs/gallery/graphbar.html, hbar.html, graphdot.html, looked at in 52-08-09) and the guide page docs/guide/examples/graph-bar.html, which has not been looked at yet; every ruling made and every difference documented; anything not done or not verified; the open questions of this file's Notes that were not ruled.  Give the command that moves local main exactly: `git fetch . wp52:main'.  Say that pushing is their call.  Name the next step: run `/ultraplan update' to expand .ultraplan/sections/section-53-00-outline.md into WP-53's sections (box, hbox, pie, matrix; family scheme entries), whose first batch is 53.0, the trial run.]]></action>
  <verify><![CDATA[the message holds the sha, the command `git fetch . wp52:main', the three gallery paths and the guide page's path, the list of rulings, and the `/ultraplan update' instruction naming section-53-00-outline.md]]></verify>
  <done>The maintainer had the closed work package, the command for local main and the next step.</done>
</task>
```

## Section completion criteria

- Five item commits on `wp52-s08` with subjects ending `(WP-52 DC-1)`, `(WP-52 DC-2)`, `(WP-52 DC-3)`, `(WP-52 DC-4)`, `(WP-52 DC-5)`, and `Close WP-52 (WP-52 WE)` on `wp52`; bodies in BRIEF's form; no tooling or vendor names.
- AC-52-08.1 to AC-52-08.7, AC-52-08.9 and AC-52-08.10 hold.
- `git diff <section base>..<DC-5 sha> --stat -- dash_render_graph.py _dash_graph.ado dash_graph.mata dash_parse.mata` shows version lines only.
- No sentence in `dash.sthlp`, README.md or `dash.pkg` says the three families are not drawn, and none says box, pie or matrix are.  The new text says "saved pages and notebooks" and does not name served dashboards.
- G3 of the index as amended: every item landed; ROADMAP written with the page-open figures; version stepped; the maintainer has looked at the gallery pages.  (The allowance test of G3 is withdrawn, A-26.)
- No test of a document's wording was written, and no file named `test_<x>_served.py` was created.
- The closing message gives `git fetch . wp52:main` and the `/ultraplan update` instruction.

## Notes

- **Traps.**
  - The WP-51 truth fixture is held at 282 probes and its source name; adding to it turns `test_the_fixture_is_measured` red (D-52-08.d).
  - The parity column of `dash_magic_rewrite.tsv` is executed by a release-tier script; new rows carry `-` so that script does not change.
  - `graph` and `dash` end in the same letter: a test that finds an edit by trimming common ends sees `grap` -> `das` (D-52-08.a).
  - The notebook fixtures are written by `scripts/make_notebook_e2e.py`; an `.ipynb` edited by hand fails `test_the_fixtures_are_the_generators`.
  - `test_help_examples.cscript` runs every `{cmd:. ...}` line of the help in console Stata and stops on any inline `{cmd:dash <words>}` it has no `shown` line for; the three new examples build pages, and the script sets `global dash_nobrowser 1` itself after `cscript` (which drops globals).
  - An example that prints an "ignoring unsupported option" note fails the script: the examples use drawn options only.
  - `{p2col}` rows wrap badly past the second column's indent: read the section as text (`type dash.sthlp, smcl` in a batch run prints it) before the checkpoint.
  - "Resource limits" must stay the last numbered item of "Differences from twoway"; the new list is a separate title, not items 35 onward.
  - The twoway Unsupported list is not touched; the families' part is a separate marker and title.
  - `make guide` also runs the notebook page under pystata; use `scripts/guide_examples.py --only graph-bar`.
  - `make gallery` rebuilds every twoway page from a corpus run; `--families` must not.
  - Nothing is typed between `BEGIN table` and `END table` lines; `scripts/gen_tables.py --check` and `test/test_tables_generated.py` refuse it.
  - A commit message may not name CLAUDE.md or any tooling: grep before and after.
  - The gate logs live in `TMPDIR`'s `dash_all_tests.*/` and `dash_cert.*/s{1..8}/`; copy them to the scratch folder before they are cleaned.
  - Gates need `PYTHON=/opt/homebrew/bin/python3.14`; without it the pytest leg of `test-all` can fail to start while cert still runs.
  - A hook refuses any command whose text holds an interpreter not named by its full path, heredocs included: put a throwaway script in a file under `<scratch>` and run it with `/opt/homebrew/bin/python3.14`, `/opt/anaconda3/bin/python3` or `<nbpy>`.
- **Merge rules touched.**  R1 (block `S08`), R6 as A-34 restates it (no new program, Python function of the renderer or shipped file here; the generator's block for `dash_magic.py`), R7 (the words fixture), R14 (banned topics in new text).  R9 is withdrawn (A-26): a changed behaviour rewrites its test.  R3 does not apply: no page JavaScript changes.  R10 is A-33's check (D-52-08.k).
- **Commit-body line forms.**  `Regression: test/<file>.py::<Class>::<test> -- failed at <base sha> with <text>`; `Rewritten: <node> -- <why>` (in place of the old `Flipped:`); `Removed: <node> -- wording only (U-2)`; `Fixture: <path> (<script>)`; `Pair: docs/bugs/pairs/<id>` only if a drawn difference is filed while building the gallery.
- **Needs a ruling.**
  1. **The three example do-files** (`examples/feature_tour.do`, `plot_types_tour.do`, `serve_dashboard.do`) say `*! Version: 0.1.0  13nov2026`, a date of their own.  The test that decided whether they follow the package version was deleted on 03dec2026.  Their header lines are echoed in the output record's Stata baseline (`scripts/arch/baseline/stata.json`), so stepping them changes three baseline entries, which must be re-taken and logged in `.archplan/BASELINE-CHANGES.md`.  Step them to 0.2.0 with the baseline change, or leave them?  Until ruled they are left.
  2. **`dash.pkg` and README still say** "`dash serve` runs the dashboard on a Bokeh Server instead, and `dash build` with the `server` option writes such an app", while the help says the served application is suspended.  The sentence was false before WP-52 and is not this section's making; BR-52-08.3 is therefore worded about the families only.  Should DC-4 and DC-5 correct the two sentences while they edit those files (for example "The served application is suspended in this version; see `help dash`, Server Mode"), or leave them for the served application's return?  Until ruled they are left.
  3. **Unit tests of the gallery builder's new functions.**  CLAUDE.md rule 3 asks a unit test for every function, and `test/test_corpus_gallery.py` holds tests of the builder's functions today; U-2 allows tests of graphs and estimates only and forbids tests of the suite's own scripts.  This file writes the five small tests in the existing file (TR-52-08.10).  If U-2 is meant to cover the gallery builder too, they are dropped and `TestPanelTexts` alone is rewritten.
  4. **The item ids** were re-cut (Overview).  If the maintainer wants the old cut back, only the commit subjects and CHANGELOG suffixes change.
  5. **The `*! Architecture (0.1.0):` header of `dash.ado`** is stepped and the `(0.1.0)` in the comment above `_dash_plot` is left (Evidence table).  Both are this file's reading of two lines nothing else decides; say if either should go the other way.
- **To confirm at execution** (each by reading what landed): the T-3 fixture's file name and whether it holds the three groups; the second-word spellings Stata takes for `bar`, `hbar`, `dot`; the column names of `tables/first_words.tsv` and of the family option tables, and whether 52-04 already made `scripts/gen_tables.py` write a block into `dash_magic.py`; whether 52-04 refuses `dash graph hbar`; the soft cap's global name, default and ceiling; the mark a filtered family graph prints; what lasso does on bars and on stacked segments in Chrome; whether other schemes' p1-p15 colours reach the bars (differences item 2); how `test_help_examples.cscript` reads the three prompt-less syntax lines and whether one `shown` line covers repeats; how the "What is rewritten" table's test in `test_help_claims_notebooks.py` classes the new rows; whether the last corpus run's folder is on disk for rebuilding `index.html`; whether `docs/gallery/svg/` files need `git add -f`; whether the files 52-03 created carry a version line; the path and usage of trial T-8's harness and the threshold the maintainer set there; the steps of `7ee468e4` that still apply.

## Deferred until the served application returns

(A-25, U-1; pick these up by `.archplan/served-revival.md`.  Nothing here is built, hooked, tested or documented in WP-52.)

- Help, CHANGELOG, README and `dash.pkg` wording: say "saved pages, served dashboards and notebooks" for the three families once the served application draws them.
- The help's filter sentence for served dashboards: a served dashboard re-forms the groups fully, with no mark (P4-3).
- `_DASH_VERSION` in `dash_render_serve.py` against `dash.ado`'s version line: run the served test that compares them (`test/test_served_env_served.py`) at the return.
- Any generated served app kept as an output (`examples/serve_dashboard.do` writes `serve_dashboard_app.py`) is written again at the return so its version constant says the current version.
- The guide's "Live dashboards with dash serve" section gains the bar and dot example served, if the guide still carries that section at the return.
