# Section Index -- WP-51: twoway in Jupyter notebooks, drawn by dash

> Architect pass, 18nov2026, on `s3-bugs` at `4c7346ad`.  Sources: `../PRD.md` (approved), `../DISCOVERY.md` (46 answers), `../RESEARCH.md` (R-C1..R-C3 ruled) and its reports `../research/codebase-notebook.md` [C], `../research/installed-sources.md` [I], `../research/web-notebook-display.md` [W], and the draft `../research/NOTEBOOK_MAGICS_PLAN.md` [D].  Section files are `section-51-MM-<slug>.md`, written to `BRIEF.md`.  **Where a section file disagrees with this index, this index wins.**

## Overview

- **One work package, WP-51,** with 8 sections in 4 batches (51.0-51.3), then the WE closeout.
- **Items:** 10 user items (NB-1..NB-10) and 2 tool items (TL-1, TL-2).  One commit per item, with the subject ending `(WP-51 <id>)`.  W0 (section 51-01) commits once per task group it names.
- **Risk:** 2 red (51-01, 51-04), 4 yellow (51-03, 51-05, 51-07, 51-08), 2 green (51-02, 51-06).  **Tasks:** 67; **commits:** 15 (after Phase 4).
- **The trial run (51-01) comes before any code.**  It is a short, throwaway notebook run under pystata that answers M1-M17 ([D] §7 lists M1-M12; `../RESEARCH.md` §9 adds M13-M17 and marks M7 and M11 as read from source) on this machine.  Its results may amend this index (as amendments `A-n`) before batch 51.1 starts.
- **Environment:** every notebook or pystata command runs through `<repo>/.venv-notebook/bin/python`.  It is built with `/opt/anaconda3/bin/python3 -m venv --system-site-packages --without-pip` and ignored by `.gitignore`'s `.venv*/`.  Never the externally managed Python for WP-51; never Jupyter's default `python3` kernelspec, which here points at `/Users/billy/anaconda3` [I §4].
- **Gates** run only on the maintainer's request (memory: full suite only on request), always with `PYTHON=the development interpreter` on `make` (the old-Python hook blocks `make` without it).

## Decision record (binding)

### Maintainer rulings (17-18nov2026)

| Id | Ruling | Source |
|---|---|---|
| M1 | Line and cell magics, with a text rewrite of twoway words to `dash` and a session switch turned on once. | [D] header, 17nov2026 |
| M2 | Rewritten words (D-51.1): F4's twoway words (`twoway`, `two`, `tw`; `graph`/`gr` + the twoway spellings Stata accepts), plus `scatter`/`sc`, `line`, `tsline`, `tsrline` with at least one argument.  Lower case only. | [D] D-51.1 |
| M3 | `name()`, `nodraw` and `saving()` go to dash (D-51.3).  No twoway in a dash-enabled cell is left to Stata.  `name()` keeps dash's rule: it registers the graph, nothing shows until `dash build`, and dash's one-line note is printed. | DISCOVERY Core 1, Integration 1 |
| M4 | Skipped where dash is on: `graph export`, `graph combine`, `graph save`, `graph display` (D-51.2, D-51.7), each with a message below the graphs naming the lines and the way back to Stata.  No conversion in v1. | DISCOVERY Core 1 |
| M5 | Do-files run from a cell are not rewritten (a note says so).  `stata.run` is not rewritten.  Loops, if-blocks and program bodies in the cell are rewritten. | DISCOVERY Core 2 |
| M6 | Front-ends: JupyterLab 4, Notebook 7, VS Code, and HTML export (nbconvert, Quarto).  Kernels may be local or remote.  nbstata is out of v1. | Users 1 |
| M7 | Loading: `dash notebook [, on]`; `dash_setup, notebook`/`notebook(on)`/`nonotebook`; and `%load_ext dash_magic` after `dash notebook` has put dash's folder on `sys.path`.  `%dash on` lasts until the kernel restarts; the preference turns it on in every new kernel.  No PyPI package. | Users 1-2, Business 1 |
| M8 | Tests: macOS end to end with Stata; Linux CI for the parts that need no Stata (IPython is added to CI).  `make test-notebook` on `<repo>/.venv-notebook/bin/python`; it refuses to run if that environment is missing or built on another Python; `make test-all` runs it. | Users 2, Integration 1 |
| M9 | Display rule: like pystata, graphs show **after the cell finishes**, below Stata's text.  The cell's **last unnamed graph only**, then **every `dash build` page**, in order.  The skip messages follow below them.  On an error: the graphs drawn so far, Stata's error, and the messages for the lines run. | Edge 1 (+follow-ups) |
| M10 | A rewritten command dash refuses stops the cell (no fallback); a message gives the way back.  `quietly` hides text, not graphs (`%%stata -qui` too). | Edge 2 |
| M11 | Inline display in **any** IPython kernel, also without the magics.  `$dash_nbdisplay`: empty = embed (default); `text` = the text line only (R-C2); `browser` = today's behaviour.  Sealed frame `sandbox="allow-scripts allow-downloads allow-popups"`, titled from the graph's title (else "dash graph").  The help and the notice say each graph carries its data. | Quality 1, R-C2 |
| M12 | The whole page is embedded (`<iframe srcdoc>`).  A **covered line** sits under the iframe in the same HTML: the iframe covers it when it renders, and it shows alone when an untrusted notebook strips the iframe (R-C1).  A `text/plain` alternative serves exports and GitHub.  Size is documented, with no limits.  JupyterLab 4.0-4.4 windowing is documented (R-C3). | Prefs 1, R-C1..3 |
| M13 | The notice prints on `%dash on`, on `%dash status`, and the first time `%%dash` or `%dash` runs in a kernel; the skip message prints in every cell with a skip.  Opt-out flag `%%stata -nodash`.  `dash notebook` loads with the switch off; `, on` turns it on (`dash_setup` mirrors this). | Prefs 1 |
| M14 | Process as past WPs: worktree agents per batch, merged by cherry-pick; a failing test first; one truth script `test/test_wp51_truth.cscript`; one commit per item; CHANGELOG `### New in WP-51` under 0.1.0; version stays 0.1.0; help in a `{marker notebooks}` section of dash.sthlp; a guide page with an executed example notebook; CHANGELOG credits Phil Schumm's suggestion. | Patterns 1, Business 1 |
| M15 | Visual: frame at the graph's own size (a stretching page fills the width); too wide scrolls sideways; plain `dash:` text lines; the graph keeps its own scheme in dark themes. | Visual 1 |
| M16 | `dash_setup` in a notebook installs into the kernel's Python and names it.  `dash serve` is unchanged.  pystata is allowed only for WP-51 (CLAUDE.md rule 9, amended 18nov2026). | Integration 1, [D] D-51.8 |

### Architect decisions

| Id | Decision |
|---|---|
| PD-51.1 | **Items.** NB-1 rewrite twoway words (51-03); NB-2 skip graph export/combine/save/display with `_dash_skip` (51-03); NB-3 inline frame and the kernel decider (51-04); NB-4 end-of-cell display rule, text mode and covered line (51-04); NB-5 magics and switch (51-05); NB-6 messages and notices (51-05); NB-7 `dash notebook` (51-06); NB-8 `dash_setup` notebook preference (51-06); NB-9 `dash_setup` into the kernel's Python (51-06); NB-10 help, README, guide page (51-08).  Tool items: TL-1 `make test-notebook` and CI (51-02); TL-2 the end-to-end notebook tests (51-07).  No BUGS.md or GAPS4.md entries: WP-51 is a feature. |
| PD-51.2 | **Truth script heads.** W0 extends `_wp_blocks` (test/test_cscript_hygiene.py ~1256) so a `test_wp51_truth.cscript` block head may be an `NB-<n>` or `TL-<n>` id.  The id is checked against a new dict `WP51_ITEMS = {"NB-1": "03", ...}` (id to section) in the same file, instead of GAPS4.  `scaffold`/`tool` heads keep working. |
| PD-51.3 | **Command-word truth.** 51-03's first task writes `scripts/extract_wp51_truth.do`, run by console Stata through `scripts/stata_slot.sh`, which writes `test/fixtures/wp51_command_words_truth.json` (R7 `_meta`).  For each candidate spelling it records the rc of `capture <spelling> <args>` on `sysuse auto` (and a `tsset` dataset for `tsline`/`tsrline`).  The spellings: every prefix of `twoway`, of `graph`, and of `graph`'s `export`/`combine`/`save`/`display`; `gr`; `scatter`, `sc`, `line`, `tsline`, `tsrline`; every prefix of `capture`, `quietly`, `noisily`; `frame <name>:`, `version 19:`; `which on`/`off`/`status`; capitalised forms.  The rewrite table in dash_magic.py is written by hand from it (shipped code never reads a fixture), and T-1 checks the table against the fixture row by row. |
| PD-51.4 | **dash_magic.py imports only the standard library at module level.**  The IPython parts (`Magics` class, `load_ipython_extension`) import IPython inside functions, so the rewriter tests (T-1) run in every tier, including the package manager 3.14 and CI's 3.11, without IPython. |
| PD-51.5 | **Hook for the switch: the cleanup transformer** (`ip.input_transformers_cleanup`), pure, added once by identity.  It works whatever the load order, including a startup file run before `stata_setup.config()`.  The fallback, used only if trial question M11 fails: wrap `ip.magics_manager.magics['cell']['stata']` [I §2]. |
| PD-51.6 | **Queue, then flush.**  dash never calls `display()` during a Stata run.  `_dash_nb_queue` stores the page *bytes* (previews are pruned [C §9]) with its size and title.  `_dash_nb_flush` displays the last queued unnamed graph, then every queued build page, in order, and empties the queue.  It is called by `%%dash`/`%dash` after the run, before their messages, and by an IPython `post_execute` callback for plain cells.  The callback is registered once per shell (marker attribute `_dash_nb_hooked` on the shell).  It resolves `sys.modules["_dash_render_export"]._dash_nb_flush` **at call time**, never a bound function, because the loader may replace the module (lesson of f8f6c54: process-wide hooks must not read module globals). |
| PD-51.7 | **The browser.**  In a kernel the inline branch runs **before** today's deciders.  When `_dash_notebook_wanted` returns `r(show)=1` or `r(quiet)=1` (see 51-04), no browser opens.  The branch adds no `_dash_open_page` call and keeps each existing call within 12 lines after its decider (test_packaging's opener guard [C §5]).  `$dash_nobrowser` affects the browser only, never inline display.  `$dash_nbdisplay=browser` falls through to today's code unchanged. |
| PD-51.8 | **Embedding (exact).**  The `text/html` value is the covered-line frame of 51-04 TR (outer `div` with `overflow-x:auto`; inner `position:relative` box at the frame size; the covered `span`; the `iframe` absolutely positioned over it with an opaque white background).  `srcdoc` is the saved page escaped with `html.escape(page, quote=True)`, never re-spliced (CSP hashes [C §9]).  The page is never printed to stdout (the iopub rate limit counts `stream` bytes only [I §3, W §1]). |
| PD-51.9 | **Test tiers.**  The new pytest marker `notebook` (IPython needed, no Stata) and marker `notebook_e2e` (pystata, Stata and Chrome needed) are registered in test/conftest.py.  Files carrying either are ignored by collection unless `DASH_NOTEBOOK=1`.  `make test-notebook` sets it, checks the environment, and runs `-m "notebook or notebook_e2e"` on `<repo>/.venv-notebook/bin/python`.  CI installs `ipython` and runs `DASH_NOTEBOOK=1 ... -m "notebook and not notebook_e2e"`.  `scripts/run_all_tests.sh` (make test-all) runs `make test-notebook` after its pytest leg.  T-1 and T-3 are unmarked (stdlib or fakes only) and run in `make test`. |
| PD-51.10 | **Kernels in tests.**  The helper `test/notebook_kernel.py` writes a temp kernelspec `dash-nb` whose argv is `[<repo>/.venv-notebook/bin/python, -m, ipykernel_launcher, -f, {connection_file}]`.  Tests run nbclient with `KernelSpecManager(kernel_dirs=[<tmp>])`.  The kernel environment sets `STATATMP=<tmp>/` (trailing slash) and `dash_nobrowser`, and each notebook's first Stata cell sets `global dash_nobrowser 1`.  Never touch `~/Library/Jupyter`. |
| PD-51.11 | **CHANGELOG.**  W0 adds `### New in WP-51` under `## 0.1.0`, above `### Fixed in WP-50`, with one lead sentence: "Twoway graphs in Jupyter notebooks, drawn by dash, following a suggestion by Phil Schumm."  Each NB item's commit appends one line ending `(WP-51, NB-n)`.  TL items add no line. |
| PD-51.12 | **Help ownership.**  51-08 writes the whole `{marker notebooks}` section of dash.sthlp, its contents link, the `dash_setup.sthlp` options, README.md's "In a Jupyter notebook" section and every help-claim test for them.  Sections 51-03..51-06 add no help text; their messages are pinned by their own tests. |
| PD-51.13 | **Namespace.**  51-04 makes `_dash_py_tidy` (dash.ado 221) pop every `_dash_*` name dash's `python:` statements bind in `__main__`, so the user's notebook namespace gains no `_dash_*` names after a dash command (trial question M4 lists them).  `_dash_xm` and `_dash_render_export` stay in `sys.modules`, not `__main__`. |
| PD-51.14 | **The kernel's Python in dash_setup.**  In a kernel (`_dash_nb_kernel()`), `dash_setup` installs into `sys.executable`, prints `dash_setup: installing into this notebook's Python, <sys.executable>.`, and never runs `python set exec` or changes any persistent Stata setting (memory: no persistent Stata prefs). |

## Interfaces (binding; later sections code against these names)

```
dash_magic.py  (51-03 creates; 51-05 extends; stdlib at module level)
  @dataclass(frozen=True) Statement(line: int, start: int, end: int, text: str, masked: str)
  @dataclass(frozen=True) Event(line: int, kind: str, detail: str)
      kind in {"rewritten", "skipped-export", "skipped-combine", "skipped-save",
               "skipped-display", "do-file"}
  @dataclass(frozen=True) RewriteResult(text: str, events: tuple[Event, ...])
  split_statements(text: str) -> list[Statement]
  strip_prefixes(masked: str, pos: int) -> int
  rewrite_cell(text: str, *, first_line: int = 1) -> RewriteResult   # P4-1: the magic passes 2 for a %% cell body
  rewrite_line(text: str) -> RewriteResult            # one statement (the %dash line form)
      skip rows become `_dash_skip <n> <as typed>`: <n> = the notebook line number (P4-2),
      0 inside a program body (P4-9); `program` bodies yield one "program" event (kind added)
  -- 51-05 adds --
  SESSION: DashSession(switch: bool = False, n1_shown: bool = False, n2_shown: bool = False)   # A-51-05.1
  set_switch(on: bool, *, announce: bool = True) -> None
  load_ipython_extension(ip) -> None ; unload_ipython_extension(ip) -> None
  skip_messages(events, mode: str, failed: bool) -> list[str]
      mode in {"switch-cell", "switch-line", "cell", "line"}

dash_render.py  (51-04)
  _dash_nb_kernel() -> bool                 # never imports IPython
  _dash_nb_grshow() -> bool                 # pystata.config.stconfig["grshow"], else True
  _dash_nb_frame_html(page: str, width: int | None, height: int, title: str, line: str) -> str
  _dash_nb_queue(path: str, kind: str, mode: str) -> int     # kind "graph"|"build"; mode "embed"|"text"
  _dash_nb_flush() -> int                   # pages shown; empties the queue; no-op when empty
  _dash_nb_hook() -> None                   # registers the post_execute flush once per shell

dash.ado  (51-04: decider; 51-06: subcommand)
  _dash_notebook_wanted, kernel(integer) grshow(integer) spec(string asis) [NBDISPlay(string)]
      -> r(show) 1 = queue an inline page; r(mode) "embed"|"text"; r(quiet) 1 = show nothing
         and open nothing (nodraw, -nogr); r(browser) 1 = fall through to today's deciders
  _dash_notebook [, ON]                     # dash notebook [, on]
  _dash_nbdisplay_check                     # 51-04, P4-11: refuses a bad $dash_nbdisplay first
_dash_skip.ado  (51-03, P4-2)
  program _dash_skip
      version 19
      gettoken line 0 : 0
      if "`line'" != "0" global dash__nbskip `"${dash__nbskip} `line'"'
  end
  -- prints nothing; leaves r(), e(), s() and the data unchanged; rc 0 for any rest
  -- the magic sets global dash__nbskip to "" before the run and reads it after (sfi.Macro)
```

## Exact user-visible text (binding; 51-05 prints it, 51-08 documents it, tests pin it)

- **Way back** (`{way}`):
  - mode `switch-cell`: `run the cell as %%stata -nodash, or turn dash off with %dash off`;
  - mode `switch-line`: `run the line as %stata -nodash, or turn dash off with %dash off`;
  - mode `cell`: `run the cell as %%stata`;
  - mode `line`: `run the line with %stata`.
- **Lines** (`{lines}`): `line 3`, `lines 3 and 7`, `lines 3, 7 and 9`, counted as the notebook numbers them (P4-1: the `%%stata`/`%%dash` line is line 1); in modes `line` and `switch-line` `{lines}` is `this line`.  After a failed run, only the lines recorded in `$dash__nbskip` are named (P4-2).
- **Skip messages**, one per kind per cell, in this order:
  - `dash: graph export on {lines} was skipped: it cannot export a graph dash draws.  Save a dash graph with the save button on its toolbar.  To have Stata's twoway draw this cell's graphs, so that graph export writes a file, {way}.`
  - `dash: graph combine on {lines} was skipped: it cannot combine graphs dash draws.  To put several dash graphs on one page, give each a name() and run dash build.  To have Stata's twoway draw this cell's graphs, so that graph combine draws them, {way}.`
  - `dash: graph save on {lines} was skipped: a graph dash draws is not in Stata's graph memory.  dash saves a page with saving(file.html).  To have Stata's twoway draw this cell's graphs, so that graph save writes a .gph file, {way}.`
  - `dash: graph display on {lines} was skipped: a graph dash draws is not in Stata's graph memory; a named dash graph is drawn by dash build.  To have Stata's twoway draw this cell's graphs, so that graph display shows them, {way}.`
  - One do-file: `dash: line 4 runs a do-file; only this cell's text is rewritten, so the do-file's graphs are drawn by Stata, and its graph export, combine, save and display run.`  Several: `dash: lines 4 and 6 run do-files; only this cell's text is rewritten, so their graphs are drawn by Stata, and their graph export, combine, save and display run.` (A-51-05.4)
  - A program defined in the cell whose body was rewritten (P4-9), one line per program: `dash: program <name>, defined on line <n>, draws its twoway graphs with dash wherever it runs.`  When its body also had skips, append `  Its graph export, combine, save and display are skipped.`  Skips inside program bodies get no per-line message.
  - Failed run with at least one `rewritten` event: `dash: this cell stopped with an error.  If dash refused a command it was given in place of twoway, {way} to have Stata's twoway draw it.`
- **N1** (`%dash on`; `%dash status` while on; the first switch cell of a kernel whose switch was turned on silently by the preference):
  ```
  dash: from here on, twoway graphs in %%stata cells are drawn by dash.
        graph export, combine, save and display cannot use a graph dash
        draws, so in these cells they are skipped, with a note below the
        graphs.  Each graph carries the data it plots into the notebook.
        Run a cell as %%stata -nodash to have Stata draw it; %dash off
        turns dash off.  A notebook you did not run yourself shows its
        graphs once you trust it.
  ```
- **N2** (first `%%dash` or `%dash <command>` in a kernel, when N1 has not been shown):
  ```
  dash: twoway graphs in %%dash cells and %dash lines are drawn by dash.
        graph export, combine, save and display cannot use a graph dash
        draws, so there they are skipped, with a note below the graphs.
        Each graph carries the data it plots into the notebook.  Use
        %%stata or %stata to have Stata draw them.  A notebook you did
        not run yourself shows its graphs once you trust it.
  ```
- **Other lines:**
  - `%dash off`: `dash: off; %%stata cells are drawn by Stata again.`
  - `%dash status` while off: `dash: the switch is off; %%dash cells and %dash lines are drawn by dash.`
  - `%dash status` always ends with the display line (A-51-05.5): `dash: graphs are shown <in the notebook|as a line of text|in a browser window> (global dash_nbdisplay: <embed|text|browser>).`
  - A bad value, refused at the start of the command, before any temp folder (P4-11): `dash: global dash_nbdisplay must be empty, text or browser, not "<value>".`, r(198).
- **No pystata:** `dash: run stata_setup.config() first; %%dash runs its cell through pystata's %%stata.`
- **Covered line and text fallback** (`<base>`):
  - `<base>` is `dash graph "<title>"`, or `dash graph` when the graph has no title (A-51-04.3), then `, saved to <path>` when `saving()` or `dash build` named the file (`<path>` as dash's `saving` local holds it, R1-30).
  - **Covered line:** `<base>.  Trust this notebook to see it: in Notebook 7, File > Trust Notebook; in JupyterLab, Trust Notebook in the command palette.` (R2-2)
  - **`text/plain` value (embed mode):** `<base>.  Open the notebook in Jupyter to see it.`, with `, or the saved page in a browser,` inserted before ` to see it` only when a path is named (R2-12).
  - **Text mode** (`$dash_nbdisplay=text`, R1-12): one output whose `text/plain` and `text/html` (an HTML-escaped `<div>`) both hold `<base>.` when a path is named, else `<base> (not kept: give saving() to keep the page).`
- **Saved-to lines in a kernel** (P4-6): in modes embed and text, dash prints `dash: dashboard saved to <path>` only when `saving()` or `dash build` named the file.  The temporary-preview lines are not printed.  Mode `browser` prints as today.
- **`dash serve` in a kernel** (P4-5), refused before anything starts: `dash serve: it does not run in a Jupyter notebook; it would open a browser on the machine running the kernel and hold the cell.  Use dash build; the notebook shows its page.`, r(198).
- **Startup file whose `dash_magic.py` is gone** (R2-4): `dash: 60-dash-notebook.py names <path>, which is gone; reinstall dash and run dash_setup, notebook again, or delete <startup file>.`
- **`dash notebook`:**
  - outside a kernel: `dash notebook: no Jupyter kernel is running this Stata; run it in a notebook cell after stata_setup.config().`, r(198);
  - in a kernel without `on`: `dash: %dash and %%dash are ready; %dash on draws every %%stata cell's twoway graphs with dash.`

## Section manifest

| Section | Slug | Items | Batch | Depends on | Blocks | Risk | Owns (one editor per batch) |
|---|---|---|---|---|---|---|---|
| 51-01 | trial-run-w0 | W0 | 51.0 | -- | all | red | CHANGELOG heading, `test_wp51_truth.cscript` + registration, `_wp_blocks` head kinds, `_ROOT_ALSO`, `.ultraplan/research/trial-run.md` |
| 51-02 | notebook-test-tier | TL-1 | 51.1 | 51-01 | 51-05, 51-07 | green | Makefile `test-notebook`, `scripts/notebook_python.sh`, conftest markers and collection, `scripts/run_all_tests.sh`, `.github/workflows/test.yml`, `test/notebook_kernel.py` |
| 51-03 | rewriter-skip | NB-1, NB-2 | 51.1 | 51-01 | 51-05 | yellow | `dash_magic.py` (rewriter), `_dash_skip.ado`, `scripts/extract_wp51_truth.do`, `dash.pkg`, `test/test_packaging.py`, `DASH_MAGIC_FUNCTIONS` |
| 51-04 | inline-display | NB-3, NB-4 | 51.1 | 51-01 | 51-05, 51-06, 51-07 | red | dash_render.py `_dash_nb_*`, `_dash_main_body` hook, dash.ado decider and both call sites, `_dash_py_tidy` |
| 51-05 | magics-messages | NB-5, NB-6 | 51.2 | 51-02, 51-03, 51-04 | 51-07 | yellow | `dash_magic.py` (IPython part) |
| 51-06 | loading-preference | NB-7, NB-8, NB-9 | 51.2 | 51-03, 51-04 (codes against 51-05's interface) | 51-07, 51-08 | green | dash.ado `notebook` route and `_dash_notebook`, `dash_setup.ado`, `dash_setup_lib.py` |
| 51-07 | notebook-e2e | TL-2 | 51.3 | 51-05, 51-06 | WE | yellow | `test/test_notebook_e2e.py`, `test/test_notebook_browser.py`, `test/fixtures/notebook_e2e*.ipynb` |
| 51-08 | docs-guide | NB-10 | 51.3 | 51-05, 51-06 | WE | yellow | dash.sthlp `{marker notebooks}`, dash_setup.sthlp, README.md, `scripts/guide_notebook.py`, `docs/guide/` notebook page, `make guide-notebook` |

## Batch execution order

Each batch:
- **(k.0)** Record the base sha on `s3-bugs`.
- **(k.1)** Cut one worktree per section: `git worktree add ../dash-wt/wp51-sMM -b wp51-sMM s3-bugs`.
- **(k.2)** Run the sections in parallel, at most three, each holding one Stata slot (`scripts/stata_slot.sh`).
- **(k.3)** Land them in the listed order by cherry-pick with `../dash-wt/_tools/picks.sh`.  CHANGELOG, `program_coverage_map.py` and `function_test_map.py` hunks are union-merged; run the line-loss check after every conflicted pick.
- **(k.4)** On the maintainer's request only: `make test-all PYTHON=the development interpreter`.  From 51.2 on, it includes `make test-notebook`.
- **(k.5)** If red, fix on `s3-bugs` (fixture or pin drift: update the fixture; regression: fix the code) and rerun only the failed tests.
- **(k.6)** Re-index GitNexus (`gitnexus analyze --index-only --max-file-size 8192`).
- **(k.7)** Remove the worktrees.

| Batch | Sections (merge order) | Note |
|---|---|---|
| 51.0 | 51-01 | W0 and the trial run, in the main checkout, no worktree.  Ends at a maintainer checkpoint (the front-end checks of M5/M13) and any amendments A-n to this index. |
| 51.1 | 51-02, 51-03, 51-04 | Disjoint files except the union-merged maps. |
| 51.2 | 51-05, 51-06 | 51-06 edits no dash_magic.py; it codes against the interface above. |
| 51.3 | 51-07, 51-08 | 51-08's guide builder reuses 51-02's `test/notebook_kernel.py`. |

## WP start (W0) and end (WE)

**W0** is section 51-01.  Its steps:
- (W0.1) `git merge --ff-only main` if main moved.
- (W0.2) Create `test/test_wp51_truth.cscript` from the template and register it (runner block, shard row via `scripts/cert_shards.py add`, count pins with `# old -> new` comments), with PD-51.2's head kinds.
- (W0.3) Add CHANGELOG's `### New in WP-51` with its lead sentence (PD-51.11).
- (W0.4) Remove `"PhilSchummSuggestion.md"` from `_ROOT_ALSO` (test/test_packaging.py 434); the file moved to `.ultraplan/research/` on 18nov2026.
- (W0.5) Commit `Add the WP-51 truth script and changelog heading (WP-51 W0)`.
- (W0.6) Run the trial run (51-01's tasks) and write `.ultraplan/research/trial-run.md`.
- (W0.7) Maintainer checkpoint.

**WE**, after 51.3:
- (WE.1) Confirm every NB/TL item landed, with its CHANGELOG line.
- (WE.2) Rewrite `local w51_secs` from the cert log.
- (WE.3) Add `## WP-51 · twoway in Jupyter notebooks — DONE` to ROADMAP.md: user story, requirements citing M-ids, the gate line.
- (WE.4) On the maintainer's request: `make test-all PYTHON=the development interpreter` (includes `make test-notebook`), then `make cert-release`.  Never `cert-all`.
- (WE.5) Commit `Close WP-51 (WP-51 WE)`, and give `git checkout main && git merge s3-bugs`.
- (WE.6) Re-index GitNexus.

## Merge rules

- **R1 (truth script).** W0 creates and registers the truth script.  Sections append blocks above `* ==== append new blocks above this line ====`, in section order, with heads `S<MM> <NB-n|TL-n>: <what>` and case ids `Q51<MM>-<k>`.
- **R2 (served copy lists).** A new dash_render.py helper that the served app also needs goes into the served copy tuples.  The `_dash_nb_*` helpers are saved-page/kernel only; 51-04 records "not served" in the copy-list guard's exclusions if that guard demands it.
- **R6 (ado).** Every new program carries `version 19` and an entry in test/program_coverage_map.py.  `_dash_skip.ado` joins `_ADO_FILES` (test_program_coverage_map.py 36).  Every new dash_render.py function gets an entry in test/function_test_map.py; every dash_magic.py function in `DASH_MAGIC_FUNCTIONS`; every dash_setup_lib.py function in `SETUP_FUNCTIONS`.
- **R7 (fixtures).** Written by a committed extract script; `_meta` complete; `git add -f`.
- **R9 (pinned tests).** Flipped in place, with a `Flipped:` line in the commit body; never deleted.
- **R10 (count pins).** Moved with a `# old -> new: <id> <why>` comment.
- **R14 (banned topics).** No heatmap, sunflower or matamatrix; no Stata editions; Chrome is the only browser the tests drive (Firefox and Safari are named only as the maintainer's manual check, M15 of the trial).

## Verification gates

- **G1 (section hand-back).** Each item's regression tests are red at the base (failure text saved) and green after; the cscript cases pass under the console binary; `make test-notebook` passes for 51-05..51-07; commit messages carry no tooling or vendor names.
- **G2 (batch end, on request).** `make test-all` green, with no skips.
- **G3 (WE).** Every item landed; the ROADMAP section is written; the maintainer has checked JupyterLab, Notebook 7 and VS Code on the trial notebook and on the e2e notebook.

## Phase 4 review (18nov2026): rulings, accepted amendments, fixes

Sources: `../review/REVIEW-51-1.md` (R1-1..R1-38) and `../review/REVIEW-51-2.md` (R2-1..R2-21); the writers' proposals in each section's Notes.  **This part amends everything above it; where they differ, this part wins.**

### Maintainer rulings (P4-n)

| Id | Ruling | Finding |
|---|---|---|
| P4-1 | Lines are counted as the notebook numbers them: the `%%stata`/`%%dash` line is line 1.  A `%dash` or switched `%stata` line is "this line". | R1-1, R2-1 |
| P4-2 | A failed cell's notes name only the skipped lines that ran.  The rewriter writes the notebook line number after `_dash_skip`; `_dash_skip` appends it to `$dash__nbskip`; the magic clears that global before the run and reads it after (sfi, in-process).  A successful run names every skip, which is the same set. | R1-2 |
| P4-3 | Every spelling Stata draws as `scatter`, `line`, `tsline` or `tsrline` is rewritten (A-51-03.1 accepted).  The probe must see a graph drawn (`graph drop _all` first, then `graph dir` or `_gr_list` after); rc 0 alone never counts (`l` runs `list`).  The same rule holds for every probe group, `capture` included (R2-11). | R1-9, R2-11 |
| P4-4 | CLAUDE.md rule 9 was widened on 18nov2026: pystata is also allowed for the guide's notebook page build. | R1-10 |
| P4-5 | `dash serve` refuses in a kernel with the exact text above, r(198).  Owned by 51-04 (NB-3); outside a kernel it is unchanged. | R2-6 |
| P4-6 | In a kernel (embed and text modes) the saved-to line prints only for a file `saving()` or `dash build` named; the temporary-preview lines are dropped.  Owned by 51-04 (NB-4). | open question of 51-04 |
| P4-7 | Quarto is checked by the maintainer if they use it.  If nobody checks it, the help names nbconvert as tested and Quarto as expected to work. | R1-34 |
| P4-8 | The guide's example notebook holds two frames, one unnamed graph and one `dash build` page; a test keeps the committed HTML under 15 MB. | R1-26 |

### Architect resolutions (binding)

- **P4-9 (R2-8).** Skips inside a `program` body are written `_dash_skip 0 …`, which records nothing.  The definition prints the one program line (exact text above), not per-line skip notes.
- **P4-10 (R1-7, R1-20).** Order of a failed `%%dash`/switched cell:
  - the magic's `finally` flushes the queued graphs and re-raises;
  - then Stata's error;
  - then the notes, printed from `post_execute`.
  - In a plain `%%stata` cell (no magic), the graphs come after the error (A-51-04.7).
  - 51-07 asserts both orders in a real kernel.
- **P4-11 (R1-19, R2-3).** `_dash_nbdisplay_check` runs first in the one-line route and in `dash build`, before `_dash_tmp_open` or any render, so a bad value leaves no temp folder and prints no saved-to line.
- **P4-12 (R2-5).** In a kernel, `_dash_result` does not print its "graph export writes the graph in Stata's Graph window…" note (51-04, NB-4).
- **P4-13 (R2-7).** PD-51.13 widens: dash's `python:` statements leave `__main__` as they found it.  The names they bind (`sys`, `os`, `sfi`, `importlib`, `packaging`, `_dsl_iu`, `_im`, every `_dash_*`) are snapshotted at the command's start and restored or popped at its end.  A user's own `os` or `sys` survives.  51-04 owns it.
- **P4-14 (R2-9).** No twoway word is rewritten without an argument.  `tw|two|twoway|graph twoway` followed by a dash subcommand word (`clear`, `build`, `serve`, `kpi`, `image`, `notebook`) is left as typed, with Stata's own refusal.
- **P4-15 (R2-10).** The rewriter treats `\r\n` and `\r` as line ends, and keeps every byte.
- **P4-16 (R2-4).** The startup file:
  - acts only when `sys.version_info >= (3, 11)` and `get_ipython()` returns a shell;
  - wraps its work in `try/except Exception`, printing one `dash:` line on failure;
  - prints the gone-path text above when the file it names is missing.
  - The path it records is absolute (R2-13: `os.path.abspath` at write time).
- **P4-17 (R1-18, R2-14).** Both loaders register `sys.modules["dash_magic"]` before `exec_module`, and pop it if exec fails.  `dash notebook` reuses an already-loaded `dash_magic` module, so the switch is not reset (A-51-05.7).
- **P4-18 (R2-16).** `%%dash` records `stconfig["grshow"]` before the run and restores it in its `finally` when pystata left it changed after a failed `-nogr` cell.
- **P4-19 (R2-17).** The guide builder:
  - injects the setup cell at execution time (`config.init(..., splash=False)`);
  - removes that cell from the published `.ipynb` and HTML;
  - replaces temp paths in outputs with `<tmp>`.
  - No published file names a Stata edition (R1-25).
- **P4-20 (R1-24).** The `guide` target runs the notebook page step after its `.do` examples (the maintainer's answer); the `guide-notebook` target runs it alone.  The `guide:` rule's pin moves (R10).
- **P4-21 (R1-8).** The `test-notebook` target also runs in the release tier (IA-51-02.1).
- **P4-22 (R2-15).** CI installs `"ipython==9.7.*"`.

### Accepted writer amendments

- **51-01:** IA-51-01.1 and IA-51-01.3.  IA-51-01.2 is replaced by W0.0 below.
- **51-02:** IA-51-02.1 through IA-51-02.6.
- **51-03:** A-51-03.1 (as P4-3) through A-51-03.4.  A-51-03.4 goes to 51-05 (R1-21): `LINT_PATHS` gains `dash_magic.py`.
- **51-04:** A-51-04.1 through A-51-04.6, plus A-51-04.7 (P4-10).
- **51-05:** A-51-05.1, .3, .4, .5, .6 and .7.  A-51-05.2 is replaced by P4-2.
- **51-06:** A-51-06.1 through A-51-06.4.
- **51-07:** IA-51-07.1.  IA-51-07.2 is closed by D-51-06.c (the notebook options write or remove the file only, and install nothing).  IA-51-07.3 is closed by R1-12's text above.
- **51-08:** A-51-08.1 and A-51-08.2.

### Other accepted fixes (as each review proposes)

- **From REVIEW-51-1:** R1-3 through R1-6, R1-13 through R1-17, R1-21, R1-22, R1-23, R1-25, R1-27 through R1-31, R1-33, R1-35 through R1-38.
- **From REVIEW-51-2:** R2-18 through R2-21.

### Index changes these imply

- **W0.0 (before W0.1).** The orchestrator commits the planning files (`.ultraplan/`, `.ultraplan-archive-20261118/`, `.gitignore`, CLAUDE.md rule 9) as `Plan WP-51: twoway in Jupyter notebooks` on `s3-bugs`, after the maintainer approves the plan (R1-11).
- **Merge rule R1 addition (R1-3).** In batch 51.1, `test/test_wp51_truth.cscript` is union-merged: 51-03's S03 blocks and helpers sit above 51-04's S04 blocks, both above the marker.
- **WE.7 (R1-22).** Remove `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial51/` after G3.
- **Manifest Owns additions:**
  - 51-03 (A-51-03.2, A-51-03.3): `scripts/measure_stata_coverage.py` `ADO_FILES`, test/program_coverage_map.py, test/function_test_map.py.
  - 51-04 (R1-4, A-51-04.6): the cscript count pins for `test_notebook.cscript`, the last line of `_dash_tmp_clear`, `_dash_result`'s kernel branch, `_dash_serve`'s kernel refusal.
  - 51-05: Makefile `LINT_PATHS`.
  - 51-07 (IA-51-07.1): `scripts/make_notebook_e2e.py`, its `GENERATORS` rows, and one `truth:` list entry in the Makefile.  51-08 edits other Makefile lines in batch 51.3.

### Refinement rulings (maintainer, 18nov2026)

| Id | Ruling | Owner |
|---|---|---|
| P4-23 | A switched or `%%dash` cell may show dash graphs beside Stata pictures (`graph bar`, `graph box`, `histogram`, …): only twoway commands go to dash.  The help says so; nothing is printed. | 51-08 |
| P4-24 | No `-show` flag in v1: the rewritten cell is never printed (PRD §7 gains this line). | 51-08 (PRD §7 line) |
| P4-25 | IPython below 8 is refused.  `load_ipython_extension` raises `ImportError("dash notebook needs IPython 8 or later; this kernel has <version>.")` before registering anything.  `dash notebook` prints `dash notebook needs IPython 8 or later; this kernel has <version>.` and exits r(198), with nothing loaded.  The startup file prints the same line prefixed `dash: ` and returns. | 51-05 (extension), 51-06 (`dash notebook`, startup file), 51-08 (help) |

### Fixer follow-ups (18nov2026)

- **Interfaces added by 51-04:**
  - `_dash_ns_mark` and `_dash_ns_restore` (dash.ado; P4-13's snapshot and restore of `__main__`);
  - `_dash_nb_lines` (dash.ado; the saved-to lines under P4-6);
  - `_dash_nb_measure` (dash_render.py; A-51-04.2);
  - `per_width` keyword of `_dash_nb_frame_html` (A-51-04.1).
- **51-04's clear route.** `dash clear` restores the namespace with `_dash_ns_restore`; it does not edit `_dash_tmp_clear`'s last line, which exits early.  The 51-04 Owns entry "the last line of `_dash_tmp_clear`" is replaced by "`dash clear`'s route to `_dash_ns_restore`".
- **The program event (51-03, 51-05).** kind `"program"`; detail `"<name>"`, or `"<name> skips"` when the body had a skip.
- **The failed-cell line** fires when the cell had at least one `rewritten` or `program` event.
- **P4-26.** `dash_setup.ado` leaves `__main__` as it found it.  It snapshots and restores `_dsl_iu`, `_im` and any other name its `python:` lines bind, with its own one-line statements, because dash.ado may not be loaded.  Owned by 51-06.
- **A-51-06.5 accepted:** the startup file's failure line, as 51-06 gives it.
- **Probe coverage.** The spellings of `program drop`/`dir`/`list` are not measured; abbreviated forms are a documented edge case (51-03 trap 9).

## Phase 5 validation (18nov2026)

`../VALIDATE.md` traces 82 requirements to the 67 tasks.  The maintainer's rulings on its gaps:

| Id | Ruling | Applied in |
|---|---|---|
| P5-1 | Every documented item gets a test: the help's 18 notebook parts (`TestEveryPart`), README's section and the CHANGELOG heading, credit and NB lines (`TestReadmeAndChangelog`).  This closes REQ-13, 31, 40, 62, 65, 70 and 71, and AC-51-08.4. | 51-08 TR-51-08.4, TDD stubs |
| P5-2 | N1 and N2 gain the trust sentence (text above).  This closes REQ-29. | index exact text; 51-05 TR-51-05.2; 51-08 `TestEveryPart` |
| P5-3 | Remote kernels are left untested.  The help says they are expected to work and that local kernels were tested.  REQ-41 is Excluded (maintainer's choice). | 51-08 `TestEveryPart` |
| P5-4 | The 12 process tasks stay (trial run, hand-back checks, pin moves). | -- |
| P5-5 | **WE.8 (REQ-73):** move the dates.  `dash.pkg` `Distribution-Date`, the help's and README's dates, and CHANGELOG's `## 0.1.0, <date>` take the WE date; the version stays 0.1.0 (M14).  The tests that pin the dates move with a `# old -> new` comment.  The step goes in the `Close WP-51` commit. | index WE |

## Trial-run amendments (19nov2026)

Source: `../research/trial-run.md` (commits `c659cfcb` and the rulings commit).  **This part amends everything above it, and every section file; where they differ, this part wins.**

| Id | Ruling (maintainer, 19nov2026) | Applied in |
|---|---|---|
| A-1 | **Accepted.**  dash.ado's `python:` lines run in `__stata_dash_ado__`, a dict Stata keeps in `__main__` for that ado-file (trial M4).  After a dash command the notebook's namespace gains that one name and no other, and a user's own names keep their values.  PD-51.13 and P4-13 are withdrawn:<br>- 51-04 builds no `_dash_ns_mark` or `_dash_ns_restore`, adds no ENV-12 rows for them, and leaves `_dash_py_tidy` as it is (its D-51-04.g, BR-51-04.7, their TR and tests, and the Overview sentence on rebinding `sys`/`os` are struck).<br>- In their place, one case in `test_notebook.cscript` binds `os`, `sys` and `_dash_M` in `__main__` from the script, runs `dash scatter ..., saving()` and then a named graph plus `dash build`, and asserts that those names are unchanged and that no `_dash_*` name was added to `__main__`.<br>- 51-06 measures dash_setup the same way in its first test, before building P4-26.  If dash_setup.ado's lines also run in their own dict, P4-26 (D-51-06.j, BR-51-06.9) falls away; if not, it is built as written.<br>- The interfaces `_dash_ns_mark` and `_dash_ns_restore` ("Fixer follow-ups") are struck, and so is the 51-06 text that names them. | 51-04, 51-06; index PD-51.13, P4-13, P4-26, Fixer follow-ups |
| A-2 | **Accepted.**  Chrome 157 runs every sealed `srcdoc` frame out of process (trial M5).<br>- 51-07's browser probe (D-51-07.f) calls `Target.setAutoAttach({"autoAttach": true, "waitForDebuggerOnStart": true, "flatten": true})`.<br>- On each `Target.attachedToTarget` it sends `Runtime.enable`, `Log.enable` and the same `setAutoAttach` to the new session, then `Runtime.runIfWaitingForDebugger`.<br>- Frames are reached through their attached session, with the in-process route kept as a fallback.<br>- No test fires two toolbar saves from one page: Chrome holds a second automatic download from one page. | 51-07 |
| A-3 | **Changed to "both" (maintainer).**  In JupyterLab 4.4.7 the trusted frames showed only a faint '⋮' toolbar; clicking it opened the tools in a vertical menu at the frame's right edge, cut off.  Notebook 7 showed the full toolbar (trial M5).  In Chrome, a page that loads while its frame is hidden (`display:none`) keeps a 15 px toolbar (the overflow '⋮' alone) once shown, with autohide on or off.  A resize event, `resize_layout()` and `invalidate_layout()` leave it so, and re-rendering the Toolbar view restores the 373 px row.  51-04 (NB-3) makes two changes, each with a failing Chrome test first:<br>- **(a) Re-render after a hidden load.**  Every page dash saves re-renders each Toolbar view (`render()`, then `r_after_render()`) the first time the page has a non-zero width after loading at zero width.  On a page loaded visible it does nothing.  The test loads a frame under `display:none`, shows it, and asserts the toolbar's full width (15 px at the base).<br>- **(b) No autohide in a kernel.**  A page dash renders in a Jupyter kernel (`_dash_nb_kernel()`, embed or text mode) has `autohide` off on its one toolbar (D67 otherwise unchanged), so the tools show without hovering.  The test asserts `autohide` is false in a kernel render and true otherwise.<br>- The page's new inline script takes its CSP hash, and its digest pins move (R10).<br>- At 51-04's hand-back the maintainer rechecks the toolbar in JupyterLab (G1 for 51-04). | 51-04; 51-08 (help: the toolbar is always shown in notebook frames) |
| Q-1 | The maintainer does not use Quarto (P4-7): the help says `nbconvert tested; Quarto expected to work (not checked)`. | 51-08 |
| Q-2 | The maintainer does not have or use VS Code, so M13 is not checked.  By P4-7's rule the help names VS Code as expected to work (not checked), and no test or document claims that VS Code was tested. | 51-08 |

**Checkpoint closed (51-01-10, 19nov2026).**  Every check has the maintainer's answer, in `../research/trial-run.md`'s Maintainer checks.  The covered line, its trust wording, the sizes, sideways scrolling, scrolling back, the dark theme, the PNG save, and Firefox and Safari behave as the index expects.  The one finding is A-3.  Batch 51.1 may start.

**Manifest Owns addition (A-3).**  51-04 also owns `_dash_one_toolbar`'s autohide and the toolbar re-render script in the saved page, with the CSP hash and digest pins that script moves.

## Batch 51.1 rulings (maintainer, 19nov2026)

| Id | Ruling | Applied in |
|---|---|---|
| Q-3 | Stata users type commands in lower case.  The rewrite and the skips touch lower-case words only (M2 stands), and capitalised spellings are not handled.  51-03 measured that, on this Mac's case-insensitive file system, Stata also runs `Graph twoway`, `graph Twoway` and `Graph export`; that measurement stays a fixture row and needs no other action (it answers D-51-03.b).  The help says nothing about letter case, so 51-08 drops its "lower case only" phrase (TR-51-08 item 4). | 51-03 (landed as built), 51-08 |
| Q-4 | Plot types are lower case only: dash keeps refusing `Scatter` and other capitalised plot types (r(198)), as it does today.  In a dash cell, `twoway Scatter ...` stops with that refusal and M10's way-back note.  This is not documented. | 51-08 (no help text) |
| Q-5 | Two finds folded into later sections, with no BUGS.md entry.<br>- (a) A `layout(bs)` page has no layout root to measure, so its notebook frame falls back to 600 px high.  51-07's end-to-end notebook gains a `layout(bs)` frame and checks its height against the page's own; a mismatch is fixed there, in `_dash_nb_measure`.<br>- (b) `scripts/gate_timing.py` does not rank the notebook leg of the test-all run; 51-08 adds it. | 51-07, 51-08 |

**A-3 rechecked (maintainer, 19nov2026).**  In JupyterLab 4.4.7, on 51-04's `recheck.ipynb`, both frames show the full toolbar row without hovering.  51-04's G1 hand-back is complete.

## Batch 51.3 rulings (maintainer, 19nov2026)

| Id | Ruling | Applied in |
|---|---|---|
| Q-6 | P4-24 is amended.  Stata echoes each command a cell runs, so a dash cell's echo shows the rewritten lines (`. dash scatter ...`, `. _dash_skip <n> ...`).  That echo stays as it is, and the help explains it.  dash itself still prints no rewritten cell and has no `-show` flag. | 51-08 (landed as built) |
| Q-7 | Q-51-08.2: NOTEBOOK-BUILD.md records the base commit the guide page was built from (0097c4a5), as built. | 51-08 |
| Q-8 | G3's front-end check (an executed end-to-end notebook in JupyterLab 4 and Notebook 7) is asked of the maintainer later.  WE runs now, and WE.7 (removing the trial folder) waits for G3. | WE |

## G3 rulings (maintainer, 20nov2026)

**G3 by hand, on `51-07-executed/notebook_e2e.ipynb` in JupyterLab 4.4.7 and Notebook 7.4.5:**
- Untrusted, the covered line showed where each frame goes.
- Trusted, every frame drawn by a dash cell showed twice.  The file the session saved held second copies, while JupyterLab's checkpoint (the file as the test run wrote it) held one frame per cell.  The doubled cells are exactly those with two or more consecutive `stdout` stream outputs before their frames and nothing after.
- In JupyterLab, cell `[5]`'s first frame had no toolbar and its copy had one.  In Notebook 7 the toolbar did not show.

| Id | Ruling | Applied in |
|---|---|---|
| Q-9 | The "no local web servers" rule gets one exception: a Jupyter server for automated front-end checks, only bound to 127.0.0.1, with a random token, rooted in a fresh temp folder holding only the test notebooks, with isolated Jupyter/IPython settings folders, driven only by headless Chrome (never the browser pane), and shut down, its folder deleted, after each run. | TL-3 |
| Q-10 | G3 is automated now, as tool item TL-3: `test/test_notebook_frontends.py` (marker `notebook_e2e`, run by `make test-notebook`).  It opens the e2e notebook in JupyterLab and in Notebook 7, runs it live on a pystata kernel, and checks each cell's frames (count and order), the toolbar's full row in every frame, the untrusted covered line, the trusted frames and the dark theme, saving screenshots.  The maintainer's manual checks are kept for major releases. | TL-3; WP51_ITEMS gains TL-3 |
| Q-11 | If a live run shows each frame once, every notebook dash's tooling writes (the kept e2e copies, the maintainer copies, the test fixtures' executed copies) merges consecutive stream outputs of the same name, as Jupyter's own saves do; one test pins it. | TL-3 |

**TL-3 landed (20nov2026, s3-bugs `06fc0d2e` `57cf7d4c` `db49c657`):**
- **Doubled frames: the front-ends' own fault.** JupyterLab 4.4.7 and Notebook 7.4.5 merge consecutive streams when they load a file, then save the outputs that follow the merged run twice.  On screen each frame showed once, and a live Run All saved one frame per cell.  The copies dash's tooling writes are now merged (Q-11).
- **Toolbar (NB-3).**  Both front-ends hide a cell's outputs while it is out of view, so Bokeh can draw a frame's toolbar at no width, with every tool in the overflow menu.  Once shown, the row is measured against the overlay's own 15 px box and stays cut down.  A-3 handled only a page that parsed while hidden.  Each page now watches its toolbar's box and draws it again whenever it shows no tool while the page has a width.  The live check passed with the old script, so the race is pinned by a Chrome test (`test_notebook_frame_chrome.py`).
- **Covered line (NB-4), found by the check.**  The front-ends' sanitizer drops a `padding-bottom` given with `calc()`, so a stretching frame's box kept no height and clipped its covered line when untrusted.  The box is now `height:<n>px;padding-bottom:<p>%;box-sizing:content-box`.
- **Deviations from the brief:**
  - The server runs `.venv-notebook/bin/python -m jupyterlab`, with `JUPYTERLAB_DIR` and `JUPYTER_PATH` set to Stata's Python's `share/jupyter`.
  - The three error cells are tagged `raises-exception`, so a front-end's Run All goes on past them.
- **Noticed, not filed:** on every dash page since D67 the hover tool sits under the overflow menu, so the toolbar row shows 15 of 16 tools.

## G3 toolbar recheck rulings (maintainer, 20nov2026)

**The recheck by hand, on the TL-3 copies (db49c657):**
- Every frame showed its toolbar in JupyterLab and Notebook 7.
- Cell 6's "Named two" title looked grey.  The page draws it black (`#000000`); the always-shown overlay toolbar's half-white box covered it, since that title sits in the page's top-right corner.
- Cell 13 (`%%stata -nodash`, running `e2ep`) showed a dash graph.  This is P4-9 as planned: `e2ep` was defined in a dash cell, so its body was rewritten, and its definition's note says it "draws its twoway graphs with dash wherever it runs".

| Id | Ruling | Applied in |
|---|---|---|
| Q-12 | Notebook frames show the toolbar on hover, as browser pages do (D67).  This reverses A-3's change 2 (autohide off in a kernel); change 1, the redraw after a hidden draw, stays.  `_dash_nb_autohide` and `_dash_nb_toolbars` are removed.  layout(bs) pages keep each graph's toolbar beside it, shown, as in a browser. | NB-3 |
| Q-13 | Kept as planned (P4-9): a program defined in a dash cell draws with dash wherever it runs, a `-nodash` cell included.  The help's `%%stata -nodash` row says so and how to have Stata draw it. | NB-5 help |

**G3 closed (maintainer, 20nov2026).**  The maintainer said: "If it passes the automated check please close G3 and continue advancing the work."
- **The check:** the notebook tier on the Q-12 code (`a48663de`), run strict, with 169 passed and none skipped.  It includes `test_notebook_frontends.py`, which runs the e2e notebook in JupyterLab 4.4.7 and Notebook 7.4.5.
- **Covered:** the frames, the covered lines, each toolbar's whole row hidden until hover, and the dark theme.
- **By hand:** the trial notebook (19nov2026), the e2e notebook (G3 by hand) and the toolbar recheck.  VS Code is not checked (Q-2).
- **WE.7 done:** the trial folder was moved to the Trash, not deleted; its record is `research/trial-run.md`.

## WP-51 follow-ups F-1..F-6 (maintainer, 20nov2026)

The maintainer chose the WP-51 follow-ups as the next work.  They are six things noticed during WP-51 and never filed.

| Id | User story | Ruling | Requirement | Test |
|---|---|---|---|---|
| F-1 | As a user whose dash install lacks dash_magic.py, I want the help to give the message I see, so that I know to reinstall. | none needed | dash.sthlp (after the r(198) sentence) and dash_setup.sthlp (notebook options) each give the r(601) message, word for word, with a lead sentence. | test_help_claims_notebooks `test_the_missing_magics_file_is_documented` (help text, ado message and `exit 601`) |
| F-2 | As the maintainer, I want a run that imports test_notebook_frame_chrome and runs none of its tests to leave no temp folder. | none needed | The module's folder is made by the first page written (`_tmp()`), not at import; teardown_module removes it. | `TestTheModule::test_importing_it_makes_no_folder` (subprocess import under a fresh TMPDIR) |
| F-3 | As a notebook user with a column narrower than 992 px, I want a layout(bs) page whole in its frame, not cut short. | "At least 992 px wide": the frame is never narrower than Bootstrap's lg breakpoint; a narrower column scrolls sideways. | `_dash_nb_measure` gives a bs page `min_width` = `_DASH_BS_LG_FROM_PX`; the queue entry carries it; `_dash_nb_frame_html` puts the box in a `min-width` block, against whose width the padding is measured.  Help and CHANGELOG (NB-4) say so. | test_notebook_display `test_a_bs_frame_is_never_narrower_than_lg`, the measure, queue and flush rows; test_notebook_frame_chrome `TestTheFrameFitsThePage::test_a_bs_page` (600, 900, 1200 px: height within 4 px of the page at max(W, 992), sideways scroll below 992) |
| F-3r | Regression found by F-3's Chrome test.  NB-4 (`db49c657`) wrote `height:<band>px`, and a bs band can be negative (-17 px for one span-12 graph): the browser drops the invalid height, so the frame was 17 px taller than its page. | none needed (a bug) | A negative band narrows the box's block by c = -band / per_width px (padding-right), so the padding is per_width * W + band, and the box's margin-right of -c widens it back.  No calc() and no negative height. | `test_a_negative_band_without_calc`; the Chrome fit test above |
| F-4 | The toolbar row shows 15 of 16 tools (hover under the menu) on every page since D67. | "Leave as is" | none | none |
| F-5 | As the maintainer, I want a notebook-tier failure's name kept after the run. | "Keep its own record" | `test-notebook` runs pytest with its cache on, in `.pytest_cache_notebook` (`-o cache_dir=`, with `-p no:cacheprovider` taken out of PYTEST_ARGS for this target only); rerun with `PYTEST_ARGS=--lf`.  Correction: the question said a later full run rewrote the record.  In fact PYTEST_ARGS' default turns pytest's cache off for every make target, so no record was kept at all; the ruling's aim, a kept name, stands. | test_test_tiers `test_the_tier_keeps_its_own_failure_record` (the command `make -n` prints) |
| F-6 | CI's notebook step (IPython, no Stata) has never run on GitHub. | "Wait for your merge" | Nothing is pushed by the agent; the step runs at the maintainer's merge and push of main. | checked at that push |

**Also changed:**
- test_notebook_frame_chrome's frame-ready check uses the walk that finds a bs page's toolbars too (`_SHOWN_TOOLBARS_JS`, with `children()`).
- test_help_examples' inline count goes from 20 to 21, for the r(601) sentence's `dash notebook`.
