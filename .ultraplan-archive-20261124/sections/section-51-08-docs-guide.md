# Section 51-08: The help, README and guide page for notebooks

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: NB-10 · Risk: yellow · Batch: 51.3 · Depends on: 51-05, 51-06 · Blocks: WE · Tasks: 9, 1 commit · Case-id prefix: Q5108

## Overview

**What is missing today.**  Nothing in dash's help, README or guide mentions notebooks.  Sections 51-03..51-06 add no help text (PD-51.12): their messages are pinned by their own tests, and every sentence a user reads about notebooks is this section's.

**What will be true after.**
- dash.sthlp has a "Jupyter notebooks" section (`{marker notebooks}`), linked from the help's section links and from dash_setup's help.  It covers everything a notebook user meets:
  - the three ways to load, the startup file's guards, the IPython 8 floor, and dash's folder on Python's path;
  - the `%dash`/`%%dash` grammar and `%dash status`'s display line;
  - the rewrite table, what is and is not rewritten, mixed cells, and programs;
  - the skips, how lines are numbered, the notes of a failed cell, and the way back;
  - the notices, the display rule and the two error orders;
  - the frame, the covered line and trust, the text and browser modes and the bad-value refusal;
  - the lines dash prints and does not print in a notebook, the namespace rule, `dash serve`'s refusal;
  - size and the data each graph carries, JupyterLab 4.0-4.4's windowing setting, VS Code's Restricted Mode, the limits (no flag shows the rewritten cell), and the tested platform.
- dash_setup.sthlp documents `notebook`, `notebook(on)`, `nonotebook` and the kernel install.  README.md has an "In a Jupyter notebook" section.
- The Pages guide gains a notebook part: a committed, output-stripped example notebook with two dash frames, executed by `make guide` (and alone by `make guide-notebook`) under pystata and exported to HTML beside the other examples, under 15 MB, with no machine text, linked from guide.md.  Every claim is held to the code by a help-claim test that loops over rows, and a release-tier Chrome test opens the page.

**Test order and commit rule.**  One commit `(WP-51 NB-10)`.  51-08-01 writes the failing help-claim, guide and Chrome tests and saves the failure; 51-08-02..07 write the text, the builder and the page; 51-08-08 runs the area tests and commits; 51-08-09 hands back.

### Section decisions (binding on the executor)

- **D-51-08.a Where the section goes.**  `{marker notebooks}` / `{title:Jupyter notebooks}` goes immediately before `{marker tempfiles}` (dash.sthlp ~3646), after the `{marker iframe}` passage it builds on.  The link is added where the help links its sections: the Description section's sentences (dash.sthlp ~187-289, which link `{help dash##export:Exporting}`, `{help dash##graphintegration:...}`): one sentence, `In a Jupyter notebook, dash draws twoway's graphs in the cell; see {help dash##notebooks:Jupyter notebooks}.`  If dash.sthlp has a contents list by the time this runs (grep `{help dash##limits` in the first 300 lines), the link is added there too, in order.
- **D-51-08.b Notebook lines are shown, never run.**  `test/help_examples.py` runs every `{cmd:. ...}` line in console Stata, and collects every other command-shaped line as "shown, not run", pinned by `test/test_help_examples.cscript` with its reason.  So every notebook cell line (`%dash on`, `%dash status`, `%%dash`, `%stata dash notebook`, `stata_setup.config()`) is written without the dot prompt, in `{phang2}{cmd:...}{p_end}` lines, and each new shown line or inline `{cmd:dash notebook...}` / `{cmd:dash serve}` gets its pin there with the reason `runs in a notebook kernel only (WP-51)`.  `dash_setup, notebook` lines are shown, not run, too (running them would write a real startup file): reason `writes the notebook startup file (WP-51)`.
- **D-51-08.c One help-claim file.**  New `test/test_help_claims_notebooks.py`, in the style of test/test_help_claims_p16.py (`_help()`, `_between`, `_flat`, `_prose`), one class per claim, each test looping over a table of rows; every row is checked against the code that makes the claim true, never against a copy of the sentence alone.  The sentences quoted by the index's exact text are compared with the constants and functions 51-04, 51-05 and 51-06 print through (read by import: `dash_magic` is stdlib at module level, PD-51.4; `dash_setup_lib` is stdlib; `dash_render`'s `_dash_nb_lines` is pure), or with dash.ado's display lines read from the file.
- **D-51-08.d The guide's notebook files live in `docs/guide/examples/`.**  test/test_guide_examples.py::test_the_guide_builds_and_shows_every_example_once allows relative links only under `examples/` (or `./`, `../`, `../gallery/`), and `.gitignore` keeps only `!docs/guide/examples/*.html`.  So: `docs/guide/examples/jupyter-notebook.ipynb` (committed, outputs stripped), `docs/guide/examples/jupyter-notebook.html` (the nbconvert export, committed), and `docs/guide/examples/NOTEBOOK-BUILD.md` (its record: the notebook's SHA-256 and the dash commit, as BUILD.md does for do-files; a separate file because BUILD.md's rows must equal the do-file names).  guide.md links both files; it uses no `@example` line (those are do-files only, `ge.names()`).  `.github/workflows/pages.yml` line 43 copies `docs/guide/examples/*.ipynb` as well (A-51-08.1, A-51-08.2 accepted).
- **D-51-08.e The notebook is written by the builder.**  `scripts/guide_notebook.py` holds the published cells as Python lists and writes the `.ipynb` as nbformat 4.5 JSON with the standard library only (`json.dumps(..., indent=1, sort_keys=True)` + newline; cell ids `cell-01`, `cell-02`, …; `"outputs": []`, `"execution_count": null`; metadata kernelspec `{"display_name": "Python 3", "language": "python", "name": "python3"}`), so the in-step test runs on every Python (no nbformat on the package manager 3.14 or CI).  Executing and exporting import nbclient and nbconvert inside `main()` only, and run only on `<repo>/.venv-notebook/bin/python` (CLAUDE.md rule 9 as widened on 18nov2026 for this build, P4-4).
- **D-51-08.f The setup cells are injected, never published (P4-19; Q-51-08.1 closed).**  `main` executes a temporary copy whose first two code cells, tagged `dash-setup`, are added at execution time:
  - a Python cell that starts pystata the way trial-run.md's notebook did on this machine, with `splash=False` (no licence lines), read from trial-run.md and `notebook_kernel.STATA_UTILITIES`, never written to a committed file;
  - a `%%stata` cell `global dash_nobrowser 1` (PD-51.10).
  The committed `.ipynb` never holds them.  After execution they are deleted from the executed copy before export.  A markdown cell at the top of the published notebook says: `Start Stata in this notebook first, with stata_setup.config() as Stata's PyStata documentation describes.`  No published file names a Stata edition (R1-25).
- **D-51-08.g Published cells (P4-8: two dash frames, one unnamed graph and one `dash build` page)**, executed in order after the injected setup:
  1. markdown: what the notebook shows, and the setup sentence of D-51-08.f;
  2. `%%stata` `dash notebook, on` (N1 shows);
  3. `%%stata` `sysuse auto, clear` / `twoway scatter mpg weight || lfit mpg weight, title("Mileage and weight")` / `graph export mileage.png, replace` (frame 1, then the export note naming `line 4`);
  4. `%%stata` `scatter price weight, name(g1)` / `scatter mpg weight, name(g2)` / `dash build, saving(cars.html) replace` (two registration notes, `dash: dashboard saved to cars.html`, frame 2);
  5. `%%stata -nodash` `twoway scatter mpg weight` (Stata's own SVG, not a dash frame);
  6. `%dash off` (the off line);
  7. `%dash status` (the status-off line and the display line).
  The export uses nbconvert's lab template with `sanitize_html` left False [I §5].
- **D-51-08.h Scrubbing and the machine-text check (P4-19, R2-17).**  After execution, in every `stream` output's text, every `text/plain` value and every `text/html` value outside its `srcdoc="…"` attribute (the page bytes are never changed: CSP hashes [C §9]), the run folder's path, its `os.path.realpath`, and each with a trailing `/`, longest first, become `<tmp>`.  Then `main` refuses (exit 1, one line naming the file and the match) when:
  - the committed `.ipynb`, or the exported HTML with every `srcdoc` value removed, matches `/Users/|/home/|/private/|/var/folders/|dash-\d+/|Serial number|Licensed to|config\.init|stata_setup\.config\(\s*[^)\s]|dash_nobrowser` (the published markdown's `stata_setup.config()`, with empty parentheses, passes);
  - an edition word (`\b(?:MP|SE|BE|StataMP|StataSE|StataBE)\b`, or a quoted `"mp"`, `"se"`, `"be"`) appears in the committed `.ipynb` or in the HTML's `<pre>` blocks (the outputs' text; nbconvert's template and the pages are not searched for these);
  - any `srcdoc` value matches `/Users/|/home/|/private/|/var/folders/`.
  `test_guide_notebook.py::TestThePage::test_the_notebook_page_holds_no_machine_text` runs the same check on the committed files.

## Risk: [yellow] -- many pinned readers of the help, and a page that needs Stata and a kernel to build

**Why.**  dash.sthlp is read by about forty test files (help claims, help examples, the false-sentence registry, the Differences counters), any of which may count sections, links or shown lines.  The guide page is built by executing a notebook under pystata, which only this machine can do.

**Risk factors.**
1. A new shown command or inline `{cmd:dash ...}` breaks test_help_examples.cscript/py pins.
2. Readers that count `{title:` sections, `{marker` lines or the Description links fail.
3. A sentence promises something the code does not do (the false-sentence class, test/test_false_sentences.py).
4. Banned topics: editions; heatmap, sunflower, matamatrix; browsers other than Chrome named as tested.
5. The exported HTML runs JS in a new host and could grow past what the repository should hold.
6. The published page could carry this machine's paths, licence lines or the Stata edition.

**Mitigation.**
1. D-51-08.b; 51-08-05 runs both and moves each pin with a `# old -> new` comment (R10).
2. 51-08-05 greps `test/*.py test/*.cscript` for `{title:`, `count("{marker`, `{help dash##` counters and `Differences` item counts, and runs each file found.
3. D-51-08.c: each claim is tied to code; 51-08-08 runs test_false_sentences.py.
4. The help says "tested on macOS with Stata, and on Linux for the parts that need no Stata"; Firefox and Safari are not named; no edition is named; `TestBanned` checks.
5. Two frames only (P4-8); `test_the_page_is_under_15_mb`; the release-tier Chrome test (R1-23).
6. D-51-08.f/h; the builder refuses, and the committed files are checked by a test.

## Dependencies

- **Depends on:** 51-05 (the magics' grammar, N1/N2, skip messages with `this line`, the program line, the failed-cell rule, the status display line, the IPython 8 refusal, the `-nodash` flag), 51-06 (`dash notebook`, the dash_setup options and lines, the startup file's guards and lines), 51-04 (display rule, `$dash_nbdisplay`, the lines, the saved-to rule, `dash serve`'s refusal, the namespace rule), 51-03 (the rewrite table), 51-02 (`test/notebook_kernel.py` with `stata_slot()` and `STATA_UTILITIES`, `scripts/notebook_python.sh`, `NB_PY`).  Re-read each landed file before quoting it.
- **CLAUDE.md rule 9** was widened on 18nov2026 (P4-4): pystata is allowed for the guide's notebook page build, from `.venv-notebook` only.
- **trial-run.md M14 / G3 (P4-7):** read whether the maintainer checked Quarto.  If nobody did, the help names nbconvert as tested and Quarto as expected to work.
- **Blocks:** WE.
- **Parallel batch 51.3** with 51-07; merge order 51-07, 51-08.  51-08 reuses 51-02's kernel helper; it edits none of 51-07's files.  Both edit the Makefile in this batch: 51-07 one `truth:` list entry, 51-08 the `guide:` rule, `guide-notebook` and their `.PHONY`/help lines (disjoint hunks, landed 51-07 then 51-08).

## Evidence

- dash.sthlp sections (anchors at `4c7346ad`): `{marker server_mode}` 3166, `{marker iframe}{...}` 3563 (a saved page has no `frame-ancestors` and may be framed; pinned by test_help_claims_9.py ~159 `TestTheFrameRule` and test_help_claims_p16.py ~387), `{marker tempfiles}{...}` 3646, `{marker limits}` 3743.
- test/help_examples.py docstring: "A line showing a command typed at Stata's dot prompt: `{cmd:. ...}`" is run; "Everything else the help shows as a command is collected too … test_help_examples.cscript pins each by its text with the reason it is not run."
- test/test_guide_examples.py: `test_the_guide_builds_and_shows_every_example_once` (links: `#…`, `examples/…` must exist, else only `./`, `../`, `../gallery/`, `https://`, `mailto:`); `test_make_guide_builds_the_examples_outside_every_gate` (:206 `assert rules["guide"][1] == "\t$(PYTHON) scripts/guide_examples.py\n"`; :205 `.PHONY` holds `guide`; :207 `make guide` in `help`; :209 no gate lists `guide`); `test_every_example_page_is_built_from_its_do_file` (BUILD.md rows equal `ge.names()`).
- scripts/pages_index.py: `--guide <docs/guide> <guide/index.html>`; `_EXAMPLE` line form `@example <name> <height>`; any other line starting `@` is refused.
- .github/workflows/pages.yml 41-44: `cp docs/guide/examples/*.html docs/guide/examples/*.do _site/guide/examples/`.
- Makefile 22 (`.PHONY` … `guide`), 43 (`make help` line), 182-183 (`guide:` rule `\t$(PYTHON) scripts/guide_examples.py`); 51-02 adds `NB_PY := $(CURDIR)/.venv-notebook/bin/python` above `test-notebook`.
- `.gitignore` 11-12: `*.html` ignored except `!docs/guide/examples/*.html`.

### Tests that pin today's behaviour (flip, never delete)

- test/test_guide_examples.py:206 (`rules["guide"][1]`): moved to the two-line rule of TR-51-08.6 with `# old -> new: NB-10 make guide runs the notebook page after its do-file examples (P4-20)`.
- test/test_help_examples.cscript and test/test_help_examples.py: the shown-not-run list and any count of it (moved with `# old -> new: NB-10 <why>`).
- Any reader counting dash.sthlp's sections or Description links (found in 51-08-05).
- test/test_pages_index.py if it pins README's section list (README feeds the landing page).

## User stories

- **US-51-08.1** As a Stata user in a notebook, I want `help dash` to tell me how to turn dash on and what changes, so that I can start in one minute.
- **US-51-08.2** As a Stata user, I want the help to say what is skipped, how the notes number lines, and how to get Stata's graph back, so that `graph export` never surprises me.
- **US-51-08.3** As a reader of a shared notebook, I want to know why a graph shows only a line and how to trust the notebook in my front-end, so that I can see it.
- **US-51-08.4** As a Stata user, I want a guide page with a real executed notebook, so that I see what dash looks like in a notebook before I install anything.
- **US-51-08.5** As a Stata user, I want the help to say what dash will not do in a notebook (`dash serve`, a flag that shows the rewritten cell, IPython below 8), so that I do not look for it.

## Business requirements

- **BR-51-08.1** Every topic of TR-51-08.1's list has a passage in the notebooks section.
- **BR-51-08.2** Every message the help quotes is byte-equal to what dash prints.
- **BR-51-08.3** The help names the tested platform and the front-ends of M6, says which HTML exporter was tested (P4-7), and names no edition and no untested browser.
- **BR-51-08.4** The guide's notebook is executed from committed sources by `make guide` and `make guide-notebook`, which no gate runs; its page shows two live graphs with no browser error, is under 15 MB, and holds no path, licence line or edition of this machine.
- **BR-51-08.5** The CHANGELOG has NB-10's line.

## Technical requirements

- **TR-51-08.1** dash.sthlp `{marker notebooks}` section, in this order, each a `{pstd}` paragraph or a `{p2colset}` table:
  1. **What it is:** in a Jupyter notebook run through Stata's own Python link, twoway commands are drawn by dash; front-ends JupyterLab 4, Notebook 7, VS Code; HTML export with nbconvert (tested) and Quarto (named "checked" only if trial-run.md or G3 records the maintainer's check, else "expected to work", P4-7); local or remote kernels; IPython 8 or later (P4-25: `dash notebook` and `%load_ext dash_magic` refuse an older one, with the index's line).
  2. **Loading** (three ways): `%stata dash notebook` (switch off) and `%stata dash notebook, on`; `dash_setup, notebook` / `notebook(on)` once for every new kernel, `dash_setup, nonotebook` to stop; `%load_ext dash_magic` or `%reload_ext dash_magic` after `dash notebook`.  Each line shown per D-51-08.b.  Then:
     - `dash notebook` adds dash's ado folder to the end of Python's path, so its `.py` files can be imported by name; nothing installed is shadowed (R2-20).  A second `dash notebook` keeps the switch as it was (P4-17).
     - The startup file's name and folder (`60-dash-notebook.py` in `profile_default/startup` of `IPYTHONDIR` or `~/.ipython`); other profiles are not covered.
     - It runs in every IPython that uses that folder, terminals included; it does nothing in a Python older than 3.11 or where no IPython shell runs; under IPython below 8 it prints the index's line; if `dash_magic.py` is gone it prints the gone line; any other failure prints one `dash:` line (P4-16, 51-06's text).
  3. **Grammar:** `%dash on`, `%dash off`, `%dash status`; `%%dash [%%stata's options]` for one cell; `%dash <command>` for one line; `%%stata -nodash` while the switch is on.  `%dash status` ends with the display line, naming how graphs are shown and `$dash_nbdisplay`'s value (A-51-05.5).  The limit: after `%dash`, the words `on`, `off` and `status` are the switch, so a Stata command spelled so is run with `%stata`.  `$name` and `{…}` reach Stata as typed (no Python substitution) after `%dash`.
  4. **What is rewritten:** the table of 51-03's rewrite words (two columns: typed, run as), from the module's table; lower case only; a twoway word with no argument, or followed by a dash subcommand word, is left to Stata (P4-14).
     - Loops, if-blocks and program bodies in the cell are rewritten.  A program defined in a dash cell draws its twoway graphs with dash wherever it later runs, and its definition prints one note, the program line, exactly; skips inside its body get no line note (P4-9).  Programs and ado-files defined outside a dash cell draw with Stata.
     - `name()`, `nodraw` and `saving()` go to dash; line numbers are kept.
     - Mixed cells (P4-23): only twoway commands go to dash, so a cell may show dash's graphs beside Stata's own pictures (`graph bar`, `graph box`, `histogram`, …); nothing is printed about it.
  5. **What is not:** do-files the cell runs (a note says so), `stata.run()` from Python, Mata, Python blocks, strings, comments and data input.
  6. **Skips and the way back:**
     - `graph export`, `combine`, `save` and `display` are skipped where dash is on; the four messages as dash prints them (from the index), with `{way}` shown for each mode.
     - Lines are counted as the notebook numbers them, the `%%stata`/`%%dash` line being line 1; a `%dash` or switched `%stata` line says `this line` (P4-1).  The do-file note in its one-file and several-file forms.
     - When a cell stops with an error, the notes name only the skipped lines that ran (P4-2), and the failure message follows.
     - No automatic fallback: a refused command stops the cell, with the index's failure message.
  7. **Notices:** N1 and N2, exactly, and when each prints (M13).
  8. **Display rule (M9):** graphs show after the cell's text: the cell's last unnamed graph, then every `dash build` page in order; a named graph shows at `dash build`; `quietly` and `-qui` hide text, not graphs; `nodraw` and `-nogr` show nothing; `saving()` still shows the graph.  When a cell stops with an error (P4-10): in a `%%dash` or switched cell, the graphs drawn so far, then Stata's error, then the notes; in a plain `%%stata` cell, the graphs show below the error.  A `-nogr` cell that fails leaves later graphs showing as before (P4-18).  This also holds without the magics, for dash commands typed by hand, in any notebook kernel.
  9. **The frame, the line and trust:** each graph is the saved page in a sealed frame (scripts, downloads, pop-ups), at its own size, scrolling sideways when wider than the column, keeping its own scheme in dark themes; the covered line and the `text/plain` line, exactly, in both forms (with and without a saved path); how to trust a notebook, in the covered line's own words: in Notebook 7, File > Trust Notebook; in JupyterLab, Trust Notebook in the command palette (R2-2); VS Code's Restricted Mode shows no HTML until the folder is trusted; GitHub's preview shows the text line.
  10. **Modes:** `global dash_nbdisplay text` (one line, with its two forms; no page in the notebook), `global dash_nbdisplay browser` (today's browser window), empty (the frame); any other value is refused at the start of the command, with the index's line, before anything is drawn or saved (P4-11).  `$dash_nobrowser` affects the browser only.
  11. **What dash prints in a notebook (P4-6, P4-12):** `dash: dashboard saved to <path>` only for a page `saving()` or `dash build` named; no temporary-preview line; no note about Stata's Graph window.  With `$dash_nbdisplay` set to browser, every line prints as in Stata's own window.
  12. **Python names (P4-13):** dash leaves the notebook's Python names as it found them; a variable of yours called `os`, `sys` or `_dash_…` survives a dash command.
  13. **Size and data:** each graph adds its page (about 3 to 10 MB) to the `.ipynb`, and carries the data it plots: clear outputs before sharing a notebook whose data must not travel; no size limit.
  14. **JupyterLab 4.0-4.4:** a frame scrolled out of view reloads; use JupyterLab 4.5 or later, or set Settings > Notebook > Windowing mode to contentVisibility.
  15. **`dash serve`** does not run in a notebook: it stops with the index's line (P4-5); use `dash build`, whose page the notebook shows.
  16. **`dash_setup` in a notebook** installs into the notebook's Python and names it (PD-51.14's line); run it from a notebook cell once; `venv()` is refused there with 51-06's line.
  17. **Limits:** no flag prints the rewritten cell (no `-show`, P4-24); a line inside a Python triple-quoted string that starts with `%stata` is switched too (51-05 D-51-05.d); the words `on`, `off`, `status` after `%dash` (item 3).
  18. **Tested:** on macOS with Stata, end to end; on Linux, the parts that need no Stata.
- **TR-51-08.2** dash_setup.sthlp: Syntax gains `notebook`, `notebook(on)`, `nonotebook` (one at a time, not with `venv()`); Options gives each, the file it writes (absolute paths), the marker rule (a file dash did not write is left, r(602)), that these options install nothing, the startup file's guards (item 2 above), and the kernel install (venv() refused in a notebook); a link `{help dash##notebooks:Jupyter notebooks}`.  The lines quoted are 51-06's exactly.
- **TR-51-08.3** README.md `## In a Jupyter notebook`: five lines of prose and the shortest cell sequence (`%stata dash notebook, on`, then a `%%stata` twoway cell), a link to `help dash##notebooks` wording ("see the Jupyter notebooks section of `help dash`") and to the guide page.  Placed after the README's usage section (re-read its headings; if test/test_pages_index.py pins the section list, move the pin per R10).
- **TR-51-08.4** test/test_help_claims_notebooks.py classes (each test loops over rows):
  - `TestSectionAndLinks`: the marker exists once, sits before `{marker tempfiles}`, the Description link and dash_setup.sthlp's link resolve.
  - `TestLoading`: each loading line shown is a command 51-06 implements (rows: `dash notebook`, `dash notebook, on` → `_dash_notebook` exists in dash.ado with `syntax [, ON]`; `notebook`, `notebook(on)`, `nonotebook` → the tokens of dash_setup.ado's pre-reader); the startup file name equals `dash_setup_lib.STARTUP_NAME`; the "end of Python's path" sentence ↔ `sys.path.append` in `_dash_notebook`'s load lines; the guards sentence ↔ `startup_text`'s `(3, 11)` and `get_ipython` lines.
  - `TestGrammar`: `on`, `off`, `status` and `-nodash` are the words dash_magic.py reads (from its source or constants, whichever 51-05 exposes; read it first); no other flag of dash's own (no `-show`) appears in `dash_magic`'s grammar.
  - `TestRewriteTable`: every row of the help's table is in dash_magic's table and vice versa; no row's typed word is `graph bar`, `graph box` or `histogram` (the mixed-cells claim).
  - `TestMessages`: each as the help shows it (SMCL escapes undone, wrapped lines joined) equals the code's text:
    - the four skip messages in each mode and with `this line` (`dash_magic.skip_messages` with one event per kind in each of the four modes);
    - the do-file note, one and several (`skip_messages` with one and two do-file events);
    - the program line, with and without its skips sentence (`skip_messages` with a `program` event in 51-03's detail form);
    - the failure message; N1; N2; `%dash off` and status-off lines; the three display lines and `BAD_DISPLAY`; the no-pystata line; `IPY_OLD` (the constants);
    - the covered, `text/plain` and text-mode lines in both forms (`dash_render._dash_nb_lines`);
    - the `dash notebook` lines, its IPython line, the `$dash_nbdisplay` refusal and `dash serve`'s refusal (dash.ado's display and `_dash_say` lines read from the file);
    - PD-51.14's line, 51-06's dash_setup lines, the startup file's gone, IPython and failure lines (`dash_setup_lib` constants and `startup_text`'s text).
  - `TestFrameClaims`: the sandbox words equal `_dash_nb_frame_html`'s; the three `$dash_nbdisplay` values equal `_dash_nbdisplay_check`'s list in dash.ado.
  - `TestBehaviourClaims` (rows: help sentence fragment ↔ code fact):
    - saved-to and preview lines (P4-6) ↔ `_nb_in` guarding both lines in `_dash_render_immediate`;
    - no Graph-window note (P4-12) ↔ `_dash_result`'s kernel test;
    - Python names (P4-13) ↔ `_dash_ns_mark` and `_dash_ns_restore` in dash.ado;
    - error orders (P4-10) ↔ `_dash_magic_pending` and the `post_execute` registration in dash_magic.py;
    - failed-cell notes (P4-2) ↔ `dash__nbskip` in dash_magic.py and `_dash_skip.ado`;
    - `-nogr` restore (P4-18) ↔ `set_graph_show` in dash_magic.py;
    - the IPython floor (P4-25) ↔ `version_info` in `load_ipython_extension`, `_dash_notebook` and `startup_text`.
  - `TestFrontEnds` (P4-7): the section names JupyterLab 4, Notebook 7, VS Code and nbconvert; Quarto is named "expected to work" unless trial-run.md records the maintainer's check (the test reads trial-run.md's M14 line and expects the matching word).
  - `TestBanned`: the section names no edition word, no browser but Chrome as tested, none of the banned plot words.
  - `TestEveryPart` (P5-1, AC-51-08.4): one row per TR-51-08.1 part, 18 rows in order.  Each row holds the part's title and one key sentence fragment, and the test asserts the fragment appears in that part, between its heading and the next.  Rows include:
    - `stata.run` "is not rewritten" (REQ-13);
    - the size per graph "3 to 10 MB" and "clear outputs before sharing" (REQ-31);
    - "Windowing mode" with "contentVisibility" and "JupyterLab 4.5" (REQ-40, R-C3);
    - the tested-platform sentence (REQ-62);
    - remote kernels "expected to work" with "tested with local kernels" (P5-3, REQ-41);
    - the trust sentence, matching the notice's (P5-2).
  - `TestReadmeAndChangelog` (P5-1):
    - README.md has `## In a Jupyter notebook`, holding `%stata dash notebook, on` and a `%%stata` twoway cell (REQ-65).
    - CHANGELOG.md has `### New in WP-51` under `## 0.1.0`, whose lead sentence names Phil Schumm (REQ-71).
    - Exactly one line ends `(WP-51, NB-n)` for each n in 1..10 (REQ-70), looping over n.
- **TR-51-08.5** `scripts/guide_notebook.py` (stdlib at module level): `CELLS` (D-51-08.g), `notebook_dict() -> dict`, `notebook_text() -> str`, `write_notebook(path)`, `strip_outputs(nb) -> dict`, `setup_cells(utilities: str, setup_args: str) -> list` (D-51-08.f's two tagged cells), `scrub(nb, tmp: str) -> dict` (D-51-08.h's replacement), `machine_text(text: str, *, srcdoc: bool) -> str | None` (the first match of D-51-08.h's patterns, else None), `record(path, sha, commit)`, `main(argv)`.  `main`:
  - runs on `.venv-notebook` only; refuses with one line on another `sys.executable`;
  - writes the stripped `.ipynb`; `--write-only` stops there;
  - refuses, as guide_examples.py refuses a `-dirty` commit, when any file `dash.pkg` ships differs from HEAD (`git diff --quiet HEAD -- <those files>`), so the page is always drawn by committed dash while the docs being written stay uncommitted;
  - copies the notebook to a temp folder with `setup_cells(...)` put first; builds the kernelspec with 51-02's `test/notebook_kernel.py` (its function, by its name there); and, inside `with notebook_kernel.stata_slot():` (R1-17), executes with `nbclient.NotebookClient(nb, km=..., timeout=600, kernel_name="dash-nb", resources={"metadata": {"path": tmp}})`, with `STATATMP=<tmp>/` and `dash_nobrowser=1` in the kernel's environment (PD-51.10);
  - deletes the `dash-setup` cells, applies `scrub`, exports with `nbconvert.HTMLExporter(template_name="lab")`, and writes `docs/guide/examples/jupyter-notebook.html`;
  - runs `machine_text` over the committed `.ipynb` and the HTML (D-51-08.h) and refuses (exit 1, one line) on a match;
  - writes `NOTEBOOK-BUILD.md` (the `.ipynb`'s SHA-256 and `git rev-parse HEAD`).
  It never touches `~/Library/Jupyter` or `~/.ipython`.
- **TR-51-08.6** Makefile (P4-20, R1-16):
  - `guide-notebook` in `.PHONY`; a `make help` line `make guide-notebook  run the guide's example notebook under pystata and export it to docs/guide/examples (Stata and .venv-notebook; make guide runs it too; never part of make test)`.
  - The rule, after `guide:` (`NB_PY` is 51-02's variable):

    ```
    guide-notebook:
    	@py="$$(sh scripts/notebook_python.sh '$(NB_PY)')" || exit 2; "$$py" scripts/guide_notebook.py
    ```

  - `guide:` runs its `.do` examples, then the notebook page:

    ```
    guide:
    	$(PYTHON) scripts/guide_examples.py
    	$(MAKE) guide-notebook
    ```

  - No gate depends on either.  test_guide_examples.py:206's pin moves to `"\t$(PYTHON) scripts/guide_examples.py\n\t$(MAKE) guide-notebook\n"` (R10).
- **TR-51-08.7** guide.md: a `## Jupyter notebooks` section after the last example section: three sentences (the notebook shows one graph and one `dash build` page, each in its frame, run under pystata), a link `[the example notebook, run and saved as a page](examples/jupyter-notebook.html)` and `[download the notebook](examples/jupyter-notebook.ipynb)`.  pages.yml line 43 gains `docs/guide/examples/*.ipynb`.
- **TR-51-08.8** test/test_guide_notebook.py (unmarked; stdlib):
  - `TestTheNotebook`: `notebook_text()` equals the committed `.ipynb` byte for byte; every code cell has empty outputs and a null count; no code cell holds `stata_setup`, `config.init`, `pystata` or `dash_nobrowser` (P4-19).
  - `TestThePage`: the HTML is tracked, and NOTEBOOK-BUILD.md's SHA equals the `.ipynb`'s and its commit is not `-dirty`; the HTML holds exactly two `class="dash-nb"` frames (P4-8); it is under 15 MB (`os.path.getsize(html) < 15 * 1024 * 1024`, P4-8); `machine_text` finds nothing in the committed `.ipynb` or the HTML (R2-17, P4-19).
  - `TestTheTarget`: guide.md links both files; pages.yml copies `*.ipynb`; `guide-notebook` exists with R1-16's recipe, is in `.PHONY` and in `make help`; `guide:` is the two-line rule (P4-20); no gate lists `guide` or `guide-notebook`.
  - `TestFunctions` (CLAUDE.md rule 3): `strip_outputs`, `setup_cells` (two cells, both tagged `dash-setup`, the Python one with `splash=False`), `scrub` (a temp path in a stream and a `text/plain` becomes `<tmp>`; a `srcdoc` value is untouched), `machine_text` (rows: each pattern found; `stata_setup.config()` with empty parentheses passes; a `srcdoc` value with `"se"` inside JS passes; plain text passes) and `record` on temp files; `main` refuses on a foreign interpreter.
- **TR-51-08.9** test/test_guide_notebook_chrome.py (R1-23; `pytestmark = pytest.mark.release`; a `range_probe.RangeProbe` subclass as 51-07's browser test builds it, opening `docs/guide/examples/jupyter-notebook.html` from disk, never a server): exactly two dash frames; each frame's document holds a Bokeh canvas; no console error, in the page or a frame.
- **TR-51-08.10** CHANGELOG under `### New in WP-51`: `- The help's Jupyter notebooks section, dash_setup's notebook options, a README section and a guide page with an executed example notebook (WP-51, NB-10)`.

## Boundaries

- No code change outside `scripts/guide_notebook.py` and the Makefile's `guide`/`guide-notebook` rules (no edit to dash.ado, dash_render.py, dash_magic.py, `_dash_skip.ado`, dash_setup.ado or dash_setup_lib.py; a wrong message found while writing is reported to its section's owner, not fixed here).
- Not 51-07's files (`test/test_notebook_e2e.py`, `test/test_notebook_browser.py`, `test/fixtures/notebook_e2e*.ipynb`, `scripts/make_notebook_e2e.py`) nor its Makefile `truth:` entry.
- No local web or Jupyter server; the export is opened from disk.  No edition, no banned plot words, no untested browser named as tested (R14).
- Not PRD.md: P4-24's PRD §7 line is the architect's to add; this section writes the help's limit sentence only.

## Stata truth

None (documentation).  No truth block: the claims are tied to code by pytest (D-51-08.c), and the commands they describe are certified by 51-03..51-06's cases.  The guide notebook is executed by `make guide` / `make guide-notebook`, not by a gate.

## TDD test stubs

First (51-08-01, red at the base):
- Test: test/test_help_claims_notebooks.py::TestSectionAndLinks::test_marker_and_links (no `{marker notebooks}` yet → fails), ::TestLoading::test_lines, ::TestGrammar::test_words, ::TestRewriteTable::test_rows, ::TestMessages::test_each_message, ::TestFrameClaims::test_sandbox_and_modes, ::TestBehaviourClaims::test_rows, ::TestFrontEnds::test_named, ::TestBanned::test_none, ::TestEveryPart::test_parts (P5-1), ::TestReadmeAndChangelog::test_readme_section, ::test_changelog_heading_credit_and_lines (P5-1; the NB-1..NB-9 lines exist at 51.3's base, so only the README and NB-10 rows fail first).
- Test: test/test_guide_notebook.py::TestTheNotebook::test_in_step (ImportError: no scripts/guide_notebook.py), ::test_outputs_stripped, ::test_no_setup_cell_published, ::TestThePage::test_built_and_recorded, ::test_two_frames, ::test_the_page_is_under_15_mb, ::test_the_notebook_page_holds_no_machine_text, ::TestTheTarget::test_linked_and_published, ::test_the_rules_and_no_gate, ::TestFunctions::test_strip_setup_scrub_check_and_record, ::test_main_refuses_another_python.
- Test: test/test_guide_notebook_chrome.py::TestTheNotebookPage::test_two_live_frames (release; fails: the HTML does not exist).

Then pins to move (51-08-05, 51-08-06): test_help_examples.cscript's shown-not-run list; test_help_examples.py's counts; any section or link counter found by the grep of risk 2; test_guide_examples.py:206 (`guide:`'s rule).

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| every help claim, every new rule's sentence | pytest test/test_help_claims_notebooks.py | dash.sthlp, dash_setup.sthlp, the code | make test |
| shown notebook lines | cscript test_help_examples.cscript + pytest test_help_examples.py | the help | cert / make test |
| false sentences | pytest test/test_false_sentences.py | -- | make test |
| the guide notebook in step, two frames, < 15 MB, no machine text | pytest test/test_guide_notebook.py | the committed .ipynb, HTML, NOTEBOOK-BUILD.md | make test |
| guide page builds; `guide:` rule | pytest test/test_guide_examples.py, test/test_pages_index.py | guide.md, Makefile | make test |
| the exported page in a browser | pytest test/test_guide_notebook_chrome.py (headless Chrome from disk) | jupyter-notebook.html | release |

Acceptance criteria:
- **AC-51-08.1** All new tests pass on Stata's Python and the package manager 3.14 (no skip under `DASH_STRICT=1`; the Chrome test runs in the release tier with Chrome present).
- **AC-51-08.2** test_help_examples.cscript passes with every new shown line pinned and none run.
- **AC-51-08.3** `make guide-notebook` builds the page from a clean tree of shipped files; the page holds two dash frames, each frame's document holds a Bokeh canvas, no console error is logged, its size is under 15 MB, and the machine-text check finds nothing.
- **AC-51-08.4** The notebooks section covers TR-51-08.1's 18 items.

## Tasks

**Commit boundary.**  NB-10: 51-08-01 .. 51-08-07 (no commits), 51-08-08 (commit `Document notebooks in the help, README and guide (WP-51 NB-10)`).  51-08-09 hands back.

```xml
<task type="auto" id="51-08-01">
  <name>Write the failing claim, guide and Chrome tests</name>
  <files>test/test_help_claims_notebooks.py, test/test_guide_notebook.py, test/test_guide_notebook_chrome.py</files>
  <action><![CDATA[Re-read dash_magic.py (51-03, 51-05: the rewrite table, skip_messages, the program event's detail form, every constant), dash.ado's _dash_notebook_wanted, _dash_nbdisplay_check, _dash_ns_mark, _dash_ns_restore, _dash_notebook, _dash_serve's and _dash_result's kernel lines, dash_render.py's _dash_nb_* (with _dash_nb_lines), dash_setup_lib.py's notebook functions and startup_text, and trial-run.md's M14 line, as landed; note the exact names.  Create test/test_help_claims_notebooks.py (TR-51-08.4; helpers copied from test/test_help_claims_p16.py), test/test_guide_notebook.py (TR-51-08.8) and test/test_guide_notebook_chrome.py (TR-51-08.9; copy the probe subclass from 51-07's test/test_notebook_browser.py as landed).  Rows are tables in the test; each class has one looping test where TDD stubs name one.  Run the first two with /opt/anaconda3/bin/python3 -m pytest ... -q -n0 and the Chrome file with `-m release` on the unmodified tree; save to <scratch>/51-08-01-failure.txt.]]></action>
  <verify><![CDATA[all three files fail: the help-claim tests on the missing {marker notebooks}; the guide tests with ModuleNotFoundError for scripts/guide_notebook.py; the Chrome test on the missing jupyter-notebook.html; failure saved]]></verify>
  <done>NB-10's failing tests exist and their failure is saved.</done>
</task>

<task type="auto" id="51-08-02">
  <name>Write dash.sthlp's notebooks section</name>
  <files>dash.sthlp</files>
  <action><![CDATA[Insert {marker notebooks} / {title:Jupyter notebooks} before {marker tempfiles} (D-51-08.a) with TR-51-08.1's 18 parts in order; notebook lines per D-51-08.b ({phang2}{cmd:%dash on}{p_end}, never a dot prompt); messages quoted exactly from the code, with SMCL escapes for braces and dollars ({c -(}, {c )-}, {c S|}); the rewrite table as a {p2colset} two-column list; the trust sentence in the covered line's words (R2-2); Quarto worded per trial-run.md M14 (P4-7).  Add the Description link sentence (D-51-08.a).  Run test_help_claims_notebooks.py and fix the text until it passes; never change a test row to match the text.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_help_claims_notebooks.py -q -n0 -> every class passes but TestLoading's dash_setup rows (dash_setup.sthlp comes in 51-08-03)]]></verify>
  <done>dash.sthlp has the notebooks section and its link, held to the code.</done>
</task>

<task type="auto" id="51-08-03">
  <name>Document dash_setup's notebook options</name>
  <files>dash_setup.sthlp</files>
  <action><![CDATA[Add notebook, notebook(on) and nonotebook to the Syntax and Options of dash_setup.sthlp (TR-51-08.2), the startup file's guards, the kernel-install paragraph and the link to dash##notebooks; quote 51-06's lines exactly.  Run test_help_claims_notebooks.py and the dash_setup help-claim tests (`grep -l dash_setup.sthlp test/*.py`).]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_help_claims_notebooks.py <the dash_setup.sthlp readers> -q -n0 -> pass]]></verify>
  <done>dash_setup's help documents the notebook options and links the section.</done>
</task>

<task type="auto" id="51-08-04">
  <name>Add README's notebook section</name>
  <files>README.md</files>
  <action><![CDATA[Add `## In a Jupyter notebook` (TR-51-08.3).  Run test/test_pages_index.py (README builds the landing page) and any README reader (`grep -l README.md test/*.py`); move a pinned section list per R10.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_pages_index.py <README readers> -q -n0 -> pass]]></verify>
  <done>README.md has the notebook section and the landing page still builds.</done>
</task>

<task type="auto" id="51-08-05">
  <name>Move the help readers' pins</name>
  <files>test/test_help_examples.cscript, test/test_help_examples.py</files>
  <action><![CDATA[Run test/test_help_examples.py and test/test_help_examples.cscript (BRIEF's slot driver); pin every new shown line with D-51-08.b's reasons and move every count with `# old -> new: NB-10 <why>`.  grep test/*.py test/*.cscript for `{title:`, `count("{marker`, `{help dash##` counters, Differences counters and section lists of dash.sthlp; run each file found and move its pin per R10, recording each in <scratch>/51-08-pins.txt.  Run test/test_false_sentences.py.]]></action>
  <verify><![CDATA[test_help_examples.cscript ends ALL CHECKS PASSED with no new line run; /opt/anaconda3/bin/python3 -m pytest test/test_help_examples.py test/test_false_sentences.py <files found> -q -n0 -> pass; <scratch>/51-08-pins.txt lists each moved pin]]></verify>
  <done>Every reader of the help passes with its pins moved, and no notebook line is run in console Stata.</done>
</task>

<task type="auto" id="51-08-06">
  <name>Write the guide builder and targets</name>
  <files>scripts/guide_notebook.py, Makefile, docs/guide/guide.md</files>
  <action><![CDATA[Create scripts/guide_notebook.py (TR-51-08.5, D-51-08.e..h).  Add the Makefile's guide-notebook rule, its .PHONY and help lines, and guide:'s second line (TR-51-08.6, P4-20, R1-16); move test/test_guide_examples.py:206's pin to the two-line rule with `# old -> new: NB-10 make guide runs the notebook page after its do-file examples (P4-20)` and record it in <scratch>/51-08-pins.txt.  Add guide.md's section (TR-51-08.7) and `docs/guide/examples/*.ipynb` to .github/workflows/pages.yml line 43.  Write the stripped notebook with `/opt/anaconda3/bin/python3 -I scripts/guide_notebook.py --write-only`.  Run test_guide_notebook.py (all but TestThePage), test_guide_examples.py and test_pages_index.py.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_guide_notebook.py test/test_guide_examples.py test/test_pages_index.py -q -n0 -> pass except TestThePage (no HTML yet)]]></verify>
  <done>The builder, the stripped notebook, both targets, the moved guide pin and the guide links exist.</done>
</task>

<task type="auto" id="51-08-07">
  <name>Build the page and check it</name>
  <files>docs/guide/examples/jupyter-notebook.html, docs/guide/examples/NOTEBOOK-BUILD.md</files>
  <action><![CDATA[Commit nothing.  The shipped files are unchanged in this section, so the builder's clean-code check passes and the record names HEAD, the base (Q-51-08.2's default).  From $WT run `make guide-notebook PYTHON=the development interpreter NB_PY=/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python` (R1-15's form; the builder takes its own Stata slot, R1-17; pystata here is allowed by CLAUDE.md rule 9 as widened, P4-4).  It refuses on any machine text: if it does, report the match and its source, never weaken the patterns.  Run test/test_guide_notebook_chrome.py with `-m release`.  `git add -f` the HTML and NOTEBOOK-BUILD.md.  Record the page's size.]]></action>
  <verify><![CDATA[docs/guide/examples/jupyter-notebook.html exists and is under 15 MB; /opt/anaconda3/bin/python3 -m pytest test/test_guide_notebook.py -q -n0 -> pass; /opt/anaconda3/bin/python3 -m pytest test/test_guide_notebook_chrome.py -m release -q -n0 -> pass (two frames, a canvas each, no console error; Chrome present, no skip)]]></verify>
  <done>The guide's notebook page is built from the committed notebook, holds no machine text, and works in Chrome.</done>
</task>

<task type="auto" id="51-08-08">
  <name>Run the area tests; commit NB-10</name>
  <files>CHANGELOG.md</files>
  <action><![CDATA[Add NB-10's CHANGELOG line (TR-51-08.10).  `git -C $WT pull --ff-only . main`; GitNexus detect_changes (scope all).  Run test_help_claims_notebooks.py, test_guide_notebook.py, test_guide_notebook_chrome.py (-m release), test_guide_examples.py, test_pages_index.py, test_help_examples.py, test_false_sentences.py, the files of <scratch>/51-08-pins.txt, and test_help_examples.cscript.  Commit `Document notebooks in the help, README and guide (WP-51 NB-10)`; body: the failure text, `Regression: test/test_help_claims_notebooks.py::TestSectionAndLinks::test_marker_and_links -- failed at <base sha> with ...`, each moved pin as `Flipped: <node> -- <why>` (test_guide_examples.py's guide rule included), the page's size, and `Fixture: docs/guide/examples/jupyter-notebook.ipynb (scripts/guide_notebook.py)`.  grep the message for claude|anthropic (0).]]></action>
  <verify><![CDATA[all named tests pass; subject ends "(WP-51 NB-10)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>NB-10 is committed on wp51-s08.</done>
</task>

<task type="checkpoint" id="51-08-09">
  <name>Hand back for the front-end check</name>
  <files>none</files>
  <action><![CDATA[Report the sha, the moved pins, the page size, how Quarto is worded and why (P4-7), and the answer needed (Q-51-08.2).  Ask the maintainer to open docs/guide/examples/jupyter-notebook.ipynb in JupyterLab, Notebook 7 and VS Code (G3), to check the trust wording in each, the HTML in their own browsers, and Quarto if they use it.  Do not run the full suite.]]></action>
  <verify><![CDATA[the hand-back names the sha, the Quarto wording and the open question]]></verify>
  <done>The maintainer has the section and the front-end check to do.</done>
</task>
```

## Section completion criteria

- NB-10 committed on `wp51-s08` with its CHANGELOG line.
- AC-51-08.1..4 met; every help reader green with its pins moved; no full suite inside the section.

## Notes

- **Trap: SMCL.**  `{` and `}` inside `{cmd:}` are written `{c -(}` and `{c )-}`; `$` is `{c S|}`; `%` needs no escape.  The help-claim test undoes the escapes before comparing (help_examples.py has the reader).
- **Trap: wrapped messages.**  The help wraps long messages; the claim test joins wrapped lines (`_flat`) before comparing.
- **Trap: the record and a clean tree.**  guide_examples.py refuses a `-dirty` commit; guide_notebook.py checks only the shipped files (TR-51-08.5), so uncommitted docs do not block the build; see Q-51-08.2.
- **Trap: never scrub inside `srcdoc`.**  Changing a page's bytes breaks its CSP hashes and the frame stays blank in Chrome; a path inside a page is a refusal, reported, not a replacement.
- **Trap: `make guide` now needs a kernel.**  `guide:` runs `guide-notebook` second, which exits 2 without `.venv-notebook`; the do-file pages are already written by then.
- **Merge rules touched:** R10 (count pins, the `guide:` pin), R14 (banned topics); no R1 block.

### Open questions for the maintainer

- **Q-51-08.1** Closed by P4-19: the setup cells are injected at execution time and never published.
- **Q-51-08.2** NOTEBOOK-BUILD.md records the commit that built the page; with the page committed in the same commit, record the base sha (simple), or amend to the final sha (exact)?  Default: the base sha, stated in the commit body.

### Proposed index amendments (Phase 4 outcome)

- **A-51-08.1** Accepted: 51-08's Owns gains `.github/workflows/pages.yml` (line 43, the `*.ipynb` copy) and `docs/guide/examples/NOTEBOOK-BUILD.md` (D-51-08.d); with P4-20 and R1-23 it also gains the `guide:` rule's second line, test/test_guide_examples.py:206's pin and `test/test_guide_notebook_chrome.py`.
- **A-51-08.2** Accepted: the guide's notebook files are named `docs/guide/examples/jupyter-notebook.{ipynb,html}`.
