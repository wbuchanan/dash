# Section 51-07: Executed notebooks, end to end and in Chrome

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: TL-2 · Risk: yellow · Batch: 51.3 · Depends on: 51-02 (tier, `test/notebook_kernel.py`), 51-04 (inline display), 51-05 (magics, messages), 51-06 (`dash notebook`, the preference) · Blocks: WE · Tasks: 6, 1 commit · Case-id prefix: Q5107 (no cscript case)

## Overview

**What is missing today.** After batches 51.1 and 51.2 every WP-51 part has unit tests against fakes: the rewriter on a table (T-1), the magics on an in-process `InteractiveShell` with a fake `stata` magic (T-2), the display helpers with a fake `display` (T-3), the deciders in a cscript. Nothing runs a real notebook: a real ipykernel, real pystata, real Stata, real dash pages, in the order a user sees them, and nothing checks that the page JS runs inside the sealed `srcdoc` frame once a notebook is exported and opened in a browser ([D] T-7, T-8; memory: agents browser-check new JS).

**After this section.** A committed, standard-library script `scripts/make_notebook_e2e.py` writes four notebooks (outputs empty, paths as placeholders) into `test/fixtures/` (R1-27: no fifth notebook for Chrome). `test/test_notebook_e2e.py` (marker `notebook_e2e`) runs them once per tier run through `test/notebook_kernel.py`'s isolated kernel on `.venv-notebook`, holding one Stata slot, and checks what the user sees: the M9 display rule (the cell's last unnamed graph only, then every `dash build` page, after Stata's text, the messages below), each skip message in each way-back mode, `%%stata -nodash` giving Stata's SVG and writing the export file, `%dash off`, `-nogr`, `quietly`, `$dash_nbdisplay` `text`, `browser` and a bad value (with no browser opened), a cell that stops on an error in both orders (index P4-10: under the magic, graphs, error, then notes; in a plain `%%stata` cell, error then graphs), a program defined in a cell (P4-9), `dash serve` refused in a kernel (P4-5), the saved-to lines (P4-6), `name()` with `dash build`, the notices N1 and N2, the preference under a temp `IPYTHONDIR`, no `_dash_*` name left in the user's namespace, and Stata's `pyexec_64` setting unchanged (R1-36). `test/test_notebook_browser.py` (same marker) takes the executed `notebook_e2e.ipynb` from the same run, exports it with nbconvert and opens the HTML from disk in headless Chrome through `test/range_probe.py`'s launcher: each iframe's document holds a Bokeh canvas and logs no console error, and the covered line sits under each iframe, hidden while the frame renders and shown when the frame is gone.

**Test order and commit rule.** One commit `(WP-51 TL-2)`. 51-07-01 writes the generator's check test and the e2e tests and saves their failure (the fixtures do not exist yet), no commit. 51-07-02 writes the fixtures; 51-07-03 runs the e2e tests to green; 51-07-04 adds the Chrome test; 51-07-05 times the tier and commits. A failure that is a product defect (not a test or fixture fault) is never fixed here: 51-07 owns no product file (51-07-03).

### Section decisions (binding on the executor)

- **D-51-07.a Four notebooks, generated.** `scripts/make_notebook_e2e.py` holds the cell lists of "Technical requirements" as Python data and writes `notebook_e2e.ipynb` (the switch; its executed copy is also the one Chrome opens, R1-27), `notebook_e2e_plain.ipynb` (no switch: a plain kernel, `%%dash`, `%dash`), `notebook_e2e_pref1.ipynb` and `notebook_e2e_pref2.ipynb` (the preference, two kernels sharing one `IPYTHONDIR`). It uses only the standard library: nbformat 4.5 JSON written with `json.dumps(nb, indent=1, sort_keys=True, ensure_ascii=False) + "\n"`, cell ids `<stem>-<kk>` (`notebook_e2e-01`), each cell's metadata `{"dash_e2e": "<tag>"}`, notebook metadata `{"kernelspec": {"name": "dash-nb", "display_name": "dash notebook tests", "language": "python"}, "language_info": {"name": "python"}, "dash_fixture": {"generator": "scripts/make_notebook_e2e.py", "placeholders": ["@@REPO@@", "@@WORK@@", "@@STATA_UTILITIES@@"]}}`, `"outputs": []`, `"execution_count": null`. Run with no argument it writes all four (the form `make truth` runs); `--check` compares them with the committed files and exits 1 naming the first that differs.
- **D-51-07.b Placeholders, not paths.** Cells name `@@REPO@@` (the checkout under test: `notebook_kernel.REPO`), `@@WORK@@` (the run's work folder) and `@@STATA_UTILITIES@@` (`notebook_kernel.STATA_UTILITIES`); the test substitutes them in each cell's source before running. No fixture holds a machine path.
- **D-51-07.c One run per tier, one slot.** `test_notebook_e2e.py` defines `executed_runs(request, tmp_path_factory) -> dict` (`{stem: (executed nb, run folder)}`): when `request.config` already carries `_dash_nb_e2e_runs` it returns it; else it records `grep pyexec ~/.stata19/console/stata19.rc` (R1-36), executes the four notebooks in order inside `with notebook_kernel.stata_slot():`, each with its own `tmp_path_factory.mktemp(<stem>)` folder (pref1 and pref2 share one, so pref2's kernel finds pref1's startup file), stores the result and the recorded line on `request.config._dash_nb_e2e_runs`, and returns it.  A module-scoped fixture in each test file calls it, so whichever file runs first (pytest runs `test_notebook_browser.py` first) executes the notebooks and the other reuses them (the config object is shared; a module-level dict would not be, since a test file imported by another is a second module object). Before running, it writes `<work>/inner.do` (two lines: `twoway scatter mpg weight, title("Inner")`, `graph export "inner.png", replace`). The tier runs in one process (`make test-notebook`'s `-n 0`); nothing here is parallel.
- **D-51-07.d Exact text comes from the index.** Every message the tests pin is built from index.md's "Exact user-visible text" by a helper (`_skip(kind, lines, mode)`, `_dofile(lines, several)`, `_program(name, line, skips)`, `_failed(mode)`, `_covered(title, path)`, `_plain(title, path)`, `_textmode(title, path)`, `N1`, `N2`, `_OFF`, `_STATUS_OFF`, `_READY`, `_SERVE`, `_BAD_DISPLAY(value)`), never retyped per test. Line numbers count as the notebook numbers them (index P4-1): the `%%stata`/`%%dash` line is line 1, so a cell's second line is `line 2`; a `%dash` line or a switched `%stata` line is `this line`. After a failed run only the skipped lines that ran are named (P4-2). Re-read 51-03's and 51-05's TRs before pinning and follow them where they are exact and agree with the index.
- **D-51-07.e What is read from outputs.** `_frames(nb, tag)`: the `display_data` outputs whose `text/html` holds `<iframe`, as `(output index, title)` from `title="..."`; each must hold `sandbox="allow-scripts allow-downloads allow-popups"` and `srcdoc="`. `_svgs`: outputs with `image/svg+xml`. `_text(nb, tag)`: the `stream` outputs' text joined, with their output indexes. `_errors`: outputs of type `error`. Order is output index order.
- **D-51-07.f The Chrome probe** is a subclass of `range_probe.RangeProbe` in test/test_notebook_browser.py, not an edit of range_probe.py: it waits for `document.readyState === 'complete'` (the top page has no Bokeh, so `_READY_JS` would never hold), enables `Log.enable` and `Target.setAutoAttach({"autoAttach": true, "waitForDebuggerOnStart": false, "flatten": true})`, and records `Runtime.executionContextCreated`, `Runtime.exceptionThrown`, `Runtime.consoleAPICalled` (type `error`) and `Log.entryAdded` (level `error`) with their session id and context id. Each `iframe[srcdoc]` is reached through its frame's default execution context (in-process frame) or its attached target's session (out-of-process frame), whichever trial-run.md M5 recorded; the probe supports both. Errors count per frame; the top page's own (the lab template's CDN scripts) do not.
- **D-51-07.g No browser opens.** Each notebook's first Stata cell sets `global dash_nobrowser 1`; the kernel's PATH carries 51-02's stub `open` (`notebook_kernel.write_kernelspec`); every test module ends with `assert notebook_kernel.opened_pages(tmp) == []` for each run folder.

## Risk: [yellow] -- real kernels, real Stata and a browser, in one tier

**Why.** These are the first tests that start pystata inside a kernel and drive Chrome on exported notebooks; they can be slow, can hang, and can depend on machine state.

**Risk factors.**
1. Time: four kernels, about twenty-five dash pages and an nbconvert export.
2. A hung kernel or a Stata modal state would stall the tier.
3. The preference notebook writes a startup file; a leak into `~/.ipython` would change the user's IPython.
4. Exact-text pins drift when 51-05 words a message differently from the index.
5. Sandboxed srcdoc frames may be out-of-process in Chrome, where the page's own context cannot see them.
6. A product defect found here belongs to 51-03..51-06's files.

**Mitigation.**
1. Budget: test_notebook_e2e.py at most 180 s, test_notebook_browser.py at most 60 s, `make test-notebook` at most 300 s (memory: a gate over five minutes is a defect); measured in 51-07-05 and reported with the slowest cells (nbclient `record_timing`) if over.
2. `run_notebook(..., timeout=600)` per cell and `startup_timeout=120`; a timeout fails the test, naming the cell tag.
3. `IPYTHONDIR` is the run folder's (`notebook_kernel.kernel_env`); pref2's last cell runs `dash_setup, nonotebook` and the test asserts the file is gone; a test asserts nothing under `~/.ipython/profile_default/startup` is newer than the module's start.
4. D-51-07.d: one helper per text; the index wins over a section's wording, and a difference is reported, not papered over.
5. D-51-07.f.
6. 51-07-03's rule: stop, record the failing node id and output, report to the orchestrator (k.5: a regression is fixed in the code on s3-bugs, with this test unchanged).

## Dependencies

- **Depends on:** 51-02 (markers, `make test-notebook`, `test/notebook_kernel.py`), 51-04 (`_dash_nb_*`, the decider, the covered-line frame), 51-05 (`%dash`, `%%dash`, the cleanup transformer, `skip_messages`, the notices), 51-06 (`dash notebook`, `dash_setup, notebook(on)`/`nonotebook`), and trial-run.md (M5's frame route, M9's order).
- **Blocks:** WE (WE.4 runs `make test-all`, which runs this tier).
- **Parallel batch 51.3** with 51-08 (merge order 51-07, 51-08). 51-08 also edits the Makefile (`guide-notebook`); this section adds one name to the `truth:` recipe (IA-51-07.1), a disjoint hunk.

## Evidence

- Interfaces this section calls, from index.md: `dash notebook [, on]`; `%dash on|off|status`; `%%dash`; `%dash <command>`; `%%stata -nodash`; `$dash_nbdisplay` empty/`text`/`browser`; `dash_setup, notebook(on)`/`nonotebook`; the frame `sandbox="allow-scripts allow-downloads allow-popups"`, titled from the graph's title (M11); the covered line and `text/plain` (exact text); N1, N2, the skip and failed-run messages, `%dash off`, `%dash status` while off, `dash notebook` without `on`.
- `test/notebook_kernel.py` (51-02 TR-51-02.6): `write_kernelspec`, `run_notebook(nb, tmp, *, cwd, timeout, allow_errors)`, `opened_pages(tmp)`, `stata_slot()`, `REPO`, `STATA_UTILITIES`.
- `test/range_probe.py`: `RangeProbe.__init__(path, chrome=None, timeout=60)`, `__enter__` launches `responsive_probe.chrome_argv(chrome)` headless with a fresh profile and waits for `_READY_JS` (:119-121, :150-174); `_call` records only `Runtime.exceptionThrown` (:213-230). `test/test_csp_browser.py`'s `_CspProbe` (:183-251) is the precedent for a subclass that changes the wait and records more events. The shadow-root walk for canvases: test/responsive_probe.py:74-77.
- nbconvert 7.16.6: `HTMLExporter(template_name="lab")` writes `text/html` verbatim (`sanitize_html=False`) and prefers it to `text/plain` ([I §5]); the lab template loads `require_js_url` and `mathjax_url` from a CDN (`share/jupyter/nbconvert/templates/lab/index.html.j2:18, 108`).
- pystata on error: `SystemError` with Stata's last output ([I §1.2]); nbclient with `allow_errors=True` records an `error` output and goes on ([I §4]).
- dash.ado: `dash: dashboard saved to ` (:14387, :16824), `dash: graph '<name>' registered.` (:13806), the temporary-preview line (:14391); `dash build` keeps the registry, so two builds in one cell both draw (`dash clear` drops it, :14447).
- test/test_fixtures_are_committed.py: `GENERATORS` must list every top-level fixture (`test_the_table_lists_every_fixture`, :547-548), the generator must name the file (:551-566), and a generator that is not `extract_*.do` must be named in the Makefile's `truth:` recipe (`test_make_truth_lists_every_generator`, :597-611).

### Tests that pin today's behaviour (flip, never delete)

None; the section adds tests only. `test_fixtures_are_committed.py` gains four `GENERATORS` rows (not a flip).

## User stories

- **US-51-07.1** As a Stata user in a notebook, I want what I see after `%dash on` (one live graph, then the build pages, then the notes) to be checked in a real notebook, so that it works the way the help says.
- **US-51-07.2** As a reader of an exported notebook, I want each graph to run in the page and the line under it to show when the graph cannot, so that a shared notebook is never blank.
- **US-51-07.3** As the maintainer, I want these checks in `make test-all`, held to a time budget, so that a notebook regression cannot land unseen.

## Business requirements

- **BR-51-07.1** With the switch on, a twoway cell shows dash graphs and no Stata picture; a `%%stata -nodash` cell shows Stata's picture and its `graph export` writes the file.
- **BR-51-07.2** A cell shows its last unnamed graph and then every `dash build` page in order, after Stata's text, and the notes below them; a `%%dash` or switched cell that stops on an error shows the graphs drawn before it, then Stata's error, then the notes for the skipped lines that ran; a plain `%%stata` cell that stops on an error shows the error, then its graphs (index P4-10).  Notes name lines as the notebook numbers them.
- **BR-51-07.3** Each skip note names its lines and the way back for the form the user typed.
- **BR-51-07.4** `$dash_nbdisplay` `text` shows only the line, `browser` shows nothing inline and opens no window when `$dash_nobrowser` is set.
- **BR-51-07.5** The preference turns the switch on in a new kernel, with the notice on its first twoway cell, and `dash_setup, nonotebook` removes it.
- **BR-51-07.6** A notebook gains no `_dash_*` names.
- **BR-51-07.7** In an exported notebook opened in Chrome, every graph has a drawn canvas and logs no error, and its line is under it.
- **BR-51-07.8** The tier finishes in five minutes.

## Technical requirements

- **TR-51-07.1 The notebooks.** Every notebook starts with S1 (python): `import sys` / `sys.path.insert(0, "@@STATA_UTILITIES@@")` / `from pystata import config` / `config.init("mp")` (the form trial-run.md M12 confirmed; if it recorded `splash=False` as needed, use that), and S2 (`%%stata`): `global dash_nobrowser 1` / `adopath ++ "@@REPO@@"` / `cd "@@WORK@@"` / `sysuse auto, clear`. Then, by tag (`/` separates lines):

  notebook_e2e.ipynb (the switch)

  | Tag | Source | Expected |
  |---|---|---|
  | on | `%stata dash notebook, on` | N1 once |
  | status | `%dash status` | N1 again |
  | draw | `%%stata` / `scatter mpg weight, title("Switch one")` / `display "draw-end"` | one frame `Switch one`; its `text/plain` is `_plain("Switch one", None)` = `dash graph "Switch one".  Open the notebook in Jupyter to see it.` (no path named, so no `, or the saved page in a browser,`); no SVG; no N1; no `dash: dashboard saved to` line and no temporary-preview line (P4-6) |
  | rule | `%%stata` / `display "rule-start"` / `forvalues i = 1/3 {` / ``    scatter mpg weight, title("Loop `i'")`` / `}` / `scatter price weight, name(g1) title("Named one")` / `twoway scatter mpg price, name(g2) title("Named two")` / `dash build, saving("@@WORK@@/rule_build.html") replace title("Rule build")` / `dash build, saving("@@WORK@@/rule_build2.html") replace title("Rule build two")` | frames in order `Loop 3`, `Rule build`, `Rule build two`, nothing else; `rule-start` before the first frame; `dash: graph 'g1' registered.` and `dash: graph 'g2' registered.` in the text; `dash: dashboard saved to <work>/rule_build.html` and `.../rule_build2.html` (paths compared after `os.path.realpath`, R1-30) and no temporary-preview line (P4-6); `Rule build`'s `text/plain` is `_plain("Rule build", <work>/rule_build.html)`; no SVG |
  | quiet | `%%stata` / `quietly scatter mpg weight, title("Quiet one")` / `display "quiet-end"` | one frame `Quiet one` (M10) |
  | qui | `%%stata -qui` / `scatter mpg weight, title("Qui one")` / `display "qui-end"` | one frame `Qui one` |
  | skips | 1 `%%stata` / 2 `scatter mpg weight, title("Skip one")` / 3 `graph export "@@WORK@@/skip.png", replace` / 4 `graph combine g1 g2` / 5 `graph save g1 "@@WORK@@/skip.gph", replace` / 6 `graph display g1` / 7 `graph export "@@WORK@@/skip2.png", replace` | frame `Skip one`; then, below it and in this order, `_skip("export", "lines 3 and 7", "switch-cell")`, `_skip("combine", "line 4", ...)`, `_skip("save", "line 5", ...)`, `_skip("display", "line 6", ...)`; skip.png, skip2.png, skip.gph not written |
  | dofile | 1 `%%stata` / 2 `do "@@WORK@@/inner.do"` / 3 `display "dofile-end"` | an SVG (Stata drew `Inner`); `<work>/inner.png` written; no frame; `_dofile("line 2", several=False)` |
  | program | 1 `%%stata` / 2 `capture program drop e2ep` / 3 `program e2ep` / 4 ``    scatter mpg weight, title("Program one")`` / 5 ``    graph export "@@WORK@@/prog.png", replace`` / 6 `end` / 7 `e2ep` | frame `Program one`; `_program("e2ep", 3, skips=True)` below it, and no per-line skip note (P4-9); prog.png not written |
  | program-nodash | 1 `%%stata -nodash` / 2 `e2ep` / 3 `display "prog-nodash-end"` | frame `Program one` (the body was rewritten when it was defined: dash draws it wherever it runs, P4-9); no SVG; no `dash:` note; prog.png not written |
  | lineskip | `%stata graph export "@@WORK@@/line.png", replace` | `_skip("export", "this line", "switch-line")`; line.png not written |
  | nodash | `%%stata -nodash` / `twoway scatter mpg weight, title("Stata one")` / `graph export "@@WORK@@/nodash.png", replace` | an SVG, no frame, nodash.png written, no `dash:` note |
  | nogr | `%%stata -nogr` / `scatter mpg weight, title("Nogr one")` / `display "nogr-end"` | no frame, no SVG |
  | error | 1 `%%stata` / 2 `scatter mpg weight, title("Before error")` / 3 `graph export "@@WORK@@/err.png", replace` / 4 `nosuchcommand_e2e` / 5 `scatter price weight, title("After error")` / 6 `graph combine g1 g2` | one frame `Before error`, none `After error`; one `error` output, ename `SystemError`, `r(199)` in its value or traceback; then `_skip("export", "line 3", "switch-cell")` and `_failed("switch-cell")`; output order frame < error < notes (index P4-10, R1-7); no combine note (line 6 never ran, P4-2); err.png not written |
  | text | `%%stata` / `global dash_nbdisplay text` / `scatter mpg weight, title("Text one")` / `global dash_nbdisplay` | no frame; one `display_data` whose `text/plain` is `_textmode("Text one", None)` = `dash graph "Text one" (not kept: give saving() to keep the page).` and whose `text/html` is a `<div>` holding the same text HTML-escaped (index text mode, R1-12) |
  | browser | `%%stata` / `global dash_nbdisplay browser` / `scatter mpg weight, title("Browser mode")` / `global dash_nbdisplay` | no frame and no `dash graph "` line; `dash: dashboard saved to ` in the text (mode browser prints as today, P4-6); `opened_pages(tmp) == []` |
  | off | `%dash off` | `dash: off; %%stata cells are drawn by Stata again.` |
  | after-off | `%%stata` / `twoway scatter mpg weight, title("After off")` / `display "after-off-end"` | an SVG, no frame |
  | ns | python: `print(sorted(n for n in get_ipython().user_ns if n.startswith("_dash")))` / `print("_dash_render_export" in sys.modules)` | `[]` then `True` (PD-51.13) |

  notebook_e2e_plain.ipynb (no switch)

  | Tag | Source | Expected |
  |---|---|---|
  | plain-dash | `%%stata` / `dash scatter mpg weight, title("Plain one")` / `display "plain-end"` | one frame `Plain one`, after `plain-end` (M11: any kernel, no magics; flushed at post_execute) |
  | plain-twoway | `%%stata` / `twoway scatter mpg weight, title("Plain Stata")` / `display "pt-end"` | an SVG, no frame |
  | ready | `%stata dash notebook` | `dash: %dash and %%dash are ready; %dash on draws every %%stata cell's twoway graphs with dash.`; no N1 |
  | status-off | `%dash status` | `dash: the switch is off; %%dash cells and %dash lines are drawn by dash.` |
  | cell | 1 `%%dash` / 2 `scatter mpg weight, title("Cell one")` / 3 `graph export "@@WORK@@/cell.png", replace` | N2 once; frame `Cell one`; `_skip("export", "line 3", "cell")` below it; cell.png not written |
  | line | `%dash graph export "@@WORK@@/line2.png", replace` | `_skip("export", "this line", "line")`; no N2; line2.png not written |
  | plain-error | 1 `%%stata` / 2 `dash scatter mpg weight, title("Plain before error")` / 3 `nosuchcommand_e2e` | one `error` output, then the frame `Plain before error` after it (error index < frame index: pystata's magic gives dash no earlier hook, A-51-04.7, P4-10) |
  | serve | 1 `%%stata` / 2 `capture noisily dash serve` / 3 `display "serve rc=" _rc` | `_SERVE` (the index's `dash serve` refusal) and `serve rc=198`; `opened_pages(tmp) == []` (P4-5) |
  | bad-display | 1 `%%stata` / 2 `global dash_nbdisplay nonsense` / 3 `capture noisily dash scatter mpg weight, title("Bad mode")` / 4 `display "bad rc=" _rc` / 5 `global dash_nbdisplay` | `_BAD_DISPLAY("nonsense")` and `bad rc=198`; no frame; no `dash: dashboard saved to` line (P4-11) |
  | nogr-error | 1 `%%dash -nogr` / 2 `scatter mpg weight, title("Nogr error")` / 3 `nosuchcommand_e2e` | no frame; one `error` output |
  | after-nogr | 1 `%%dash` / 2 `scatter mpg weight, title("After nogr")` / 3 `display "after-nogr-end"` | frame `After nogr` (the failed `-nogr` cell left graphs on, P4-18) |
  | pyname | python: `t51x = "python"` | -- |
  | dollar | `%%stata` / `global t51x "Dollar one"` / `display "dollar-end"` then a separate cell `%dash scatter mpg weight, title("$t51x")` (tag dollar-line) | frame titled `Dollar one`, not `python` (`@no_var_expand`) |
  | off-cell | `%%stata` / `twoway scatter mpg weight, title("Off cell")` / `display "off-end"` | an SVG, no frame (switch off: `%%stata` is pystata's, BR-2.1) |

  notebook_e2e_pref1.ipynb: S1, S2, `prefset` `%%stata` / `dash_setup, notebook(on)` / `display "pref1-end"` -> `<tmp>/ipython/profile_default/startup/60-dash-notebook.py` exists and starts with 51-06's marker line.
  notebook_e2e_pref2.ipynb (a new kernel, same folder): S1, S2, `pref-first` `%%stata` / `scatter mpg weight, title("Pref one")` / `display "pref-first-end"` -> frame `Pref one` and N1 once; `pref-second` the same with `Pref two` -> frame, no N1; `prefunset` `%%stata` / `dash_setup, nonotebook` / `display "pref-unset-end"` -> the startup file is gone.

  No fifth notebook (R1-27): Chrome opens the export of the executed `notebook_e2e.ipynb`, whose frames, in output order, are `_FRAME_TITLES = ["Switch one", "Loop 3", "Rule build", "Rule build two", "Quiet one", "Qui one", "Skip one", "Program one", "Program one", "Before error"]` (`Rule build`'s covered line names `<work>/rule_build.html`).  Any notebook row added later updates `_FRAME_TITLES` in the same edit.
- **TR-51-07.2 test/test_notebook_e2e.py** (`pytestmark = pytest.mark.notebook_e2e`; module level: standard library, pytest, `notebook_kernel`; nbformat imported in the fixture). Module fixture `runs`: `executed_runs(request, tmp_path_factory)` of D-51-07.c (D-51-07.b substitution inside it). Helpers per D-51-07.d/e. Classes: `TestTheFixtures` (generator `--check` exits 0, run as `[sys.executable, os.path.join(REPO, "scripts", "make_notebook_e2e.py"), "--check"]`; each of the four fixtures passes `nbformat.validate`, has no outputs, and holds no `/Users/`, `/private/`, `/tmp/` string), `TestTheSwitch` (on, status, draw), `TestTheDisplayRule` (rule, quiet, qui), `TestTheSkips` (skips, dofile, lineskip, cell, line), `TestTheProgramLine` (program, program-nodash; P4-9), `TestTheWayBack` (nodash, nogr, off, after-off, off-cell, plain-twoway, nogr-error, after-nogr), `TestTheErrorCell` (error and plain-error: both orders, P4-10), `TestTheDisplayModes` (text, browser, bad-display), `TestTheSavedLines` (draw, rule: P4-6), `TestAnyKernel` (plain-dash, ready, status-off, dollar-line, serve), `TestThePreference` (pref notebooks; plus nothing under `~/.ipython/profile_default/startup` newer than the module's start), `TestTheNamespace` (ns), `TestNoBrowser` (`opened_pages` empty for every run folder), `TestTheMachine` (no output of any notebook holds `graph export writes the graph in Stata's Graph window`, P4-12; `grep pyexec ~/.stata19/console/stata19.rc` gives the line recorded before the runs, R1-36).
- **TR-51-07.3 test/test_notebook_browser.py** (`pytestmark = pytest.mark.notebook_e2e`; imports `executed_runs`, `_FRAME_TITLES` and the text helpers from test_notebook_e2e). Fixture (module scope): `executed_runs(...)["notebook_e2e"]`; export it with `nbconvert.HTMLExporter(template_name="lab").from_notebook_node(nb)` to `<tmp>/browser.html` (R1-27: no notebook of its own). `class _NotebookProbe(range_probe.RangeProbe)` per D-51-07.f with methods `frames()` (per `iframe[srcdoc]` in document order: title, sandbox, route), `in_frame(k, js)` and `errors_in_frame(k)`. Tests: `test_the_frames_in_order` (titles equal `_FRAME_TITLES`; sandbox exact); `test_each_frame_draws_a_canvas` (in each frame, `!!window.Bokeh && Bokeh.documents.length > 0` and the shadow-root walk finds at least one canvas with width and height above 0, polled up to 20 s); `test_no_frame_logs_an_error` (after the canvases are drawn, each frame's exceptions, console errors and log errors are `[]`); `test_the_line_is_under_each_frame` (each iframe's parent holds a `span` whose whitespace-collapsed text equals `_covered(title, path)` collapsed: `dash graph "<title>"`, then `, saved to <path>` for `Rule build` only, then `.  Trust this notebook to see it: in Notebook 7, File > Trust Notebook; in JupyterLab, Trust Notebook in the command palette.`; the path compared after `os.path.realpath` of both sides, R1-30; `document.elementFromPoint` at the span's centre is the iframe); `test_the_line_shows_without_the_frame` (after `iframe.remove()` in the top page, `elementFromPoint` at the same point is the span or inside it: the untrusted view, R-C1).
- **TR-51-07.4 Registration.** test/test_fixtures_are_committed.py `GENERATORS`: the four `notebook_e2e*.ipynb` names mapped to `"scripts/make_notebook_e2e.py"`. Makefile `truth:` recipe: `scripts/make_notebook_e2e.py` added to its `for py in ...` list (IA-51-07.1, accepted; R1-13: the Makefile hunks of 51-07 and 51-08 are disjoint and land 51-07 then 51-08). `git add -f` the four fixtures (R7). No `function_test_map.py`, `program_coverage_map.py` or `DASH_MAGIC_FUNCTIONS` entry (no product function is added).

## Boundaries

- No edit to dash.ado, dash_render.py, dash_magic.py, `_dash_skip.ado`, dash_setup.ado, dash_setup_lib.py, help files, test/conftest.py, test/notebook_kernel.py or test/range_probe.py. A defect there is reported (51-07-03), not fixed.
- No Jupyter or web server; files opened from disk only; Chrome only (R14); no `jupyter trust`; nothing written under `~/.ipython` or `~/Library/Jupyter`.
- No help text (51-08 owns it, PD-51.12); no CHANGELOG line (TL item, PD-51.11).

## Stata truth

None: no extract script, no cscript case. Stata runs inside the test kernels through pystata (CLAUDE.md rule 9, WP-51 only, `.venv-notebook`), one Stata slot held (D-51-07.c).

## TDD test stubs

First, written in 51-07-01 and red at the base (the generator and the fixtures do not exist):
- Test: test/test_notebook_e2e.py::TestTheFixtures::test_the_fixtures_are_the_generators -- `--check` exits 0; red: no such script.
- Test: test/test_notebook_e2e.py::TestTheFixtures::test_each_fixture_is_valid_and_empty -- red: FileNotFoundError.
- Test: test/test_notebook_e2e.py::TestTheSwitch::test_on_prints_the_notice_once, ::test_status_prints_it_again, ::test_a_twoway_cell_is_one_dash_frame.
- Test: test/test_notebook_e2e.py::TestTheDisplayRule::test_the_last_unnamed_graph_then_every_build, ::test_stata_text_comes_first, ::test_named_graphs_register_and_show_nothing, ::test_quietly_hides_text_not_graphs (quiet and qui rows).
- Test: test/test_notebook_e2e.py::TestTheSkips::test_each_kind_once_in_order_below_the_graphs (lines 3 and 7, 4, 5, 6: P4-1), ::test_a_do_file_runs_under_stata_with_its_note (line 2), ::test_each_mode_names_its_way_back (parametrized over `(tag, kind, lines, mode)`: skips/export/`lines 3 and 7`/switch-cell, lineskip/export/`this line`/switch-line, cell/export/`line 3`/cell, line/export/`this line`/line), ::test_skipped_commands_write_no_file.
- Test: test/test_notebook_e2e.py::TestTheProgramLine::test_the_definition_prints_one_program_line (program: `_program("e2ep", 3, skips=True)`, no `graph export on` note, prog.png absent), ::test_the_program_draws_with_dash_wherever_it_runs (program-nodash: frame, no SVG, no note).
- Test: test/test_notebook_e2e.py::TestTheWayBack::test_nodash_draws_with_stata_and_exports, ::test_nogr_shows_nothing, ::test_off_hands_cells_back_to_stata (off, after-off), ::test_a_plain_stata_cell_is_untouched (plain-twoway, off-cell), ::test_a_failed_nogr_cell_leaves_graphs_on (nogr-error, after-nogr; P4-18).
- Test: test/test_notebook_e2e.py::TestTheErrorCell::test_graphs_so_far_then_the_error_then_notes_for_lines_run (error: frame index < error index < notes' stream index, `line 3` named, no combine note; P4-10, P4-2, R1-7), ::test_a_plain_cell_shows_its_graphs_after_the_error (plain-error: error index < frame index; A-51-04.7).
- Test: test/test_notebook_e2e.py::TestTheDisplayModes::test_text_shows_the_line_only (both MIME types, the exact text-mode line), ::test_browser_shows_nothing_and_opens_nothing, ::test_a_bad_value_is_refused_before_anything (bad-display: exact text, rc 198, no frame, no saved-to line; P4-11).
- Test: test/test_notebook_e2e.py::TestTheSavedLines::test_only_named_files_get_a_saved_to_line (draw: none and no preview line; rule: both build paths after `os.path.realpath`; P4-6), ::test_the_plain_text_names_the_saved_page_only_when_there_is_one (draw and Rule build `text/plain`).
- Test: test/test_notebook_e2e.py::TestAnyKernel::test_a_dash_command_shows_inline_without_the_magics, ::test_dash_notebook_says_ready, ::test_status_while_off, ::test_the_first_dash_cell_prints_N2_once, ::test_a_dollar_is_stata_s_not_python_s, ::test_dash_serve_is_refused_in_a_kernel (serve: `_SERVE`, `serve rc=198`; P4-5).
- Test: test/test_notebook_e2e.py::TestThePreference::test_the_preference_turns_the_switch_on_in_a_new_kernel, ::test_nonotebook_removes_it, ::test_the_users_ipython_is_untouched.
- Test: test/test_notebook_e2e.py::TestTheNamespace::test_no_dash_names_are_left.
- Test: test/test_notebook_e2e.py::TestNoBrowser::test_no_page_was_opened.
- Test: test/test_notebook_e2e.py::TestTheMachine::test_no_graph_window_note_in_a_kernel (P4-12), ::test_stata_s_python_setting_is_unchanged (R1-36).
- Test: test/test_notebook_browser.py::TestTheExport::test_the_frames_in_order, ::test_each_frame_draws_a_canvas, ::test_no_frame_logs_an_error, ::test_the_line_is_under_each_frame, ::test_the_line_shows_without_the_frame.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| fixtures in step with their generator | pytest, `--check` | notebook_e2e*.ipynb | test-notebook |
| display rule, skips, modes, way back, error cell, `text`/`browser`, namespace | pytest + nbclient + pystata | notebook_e2e.ipynb, notebook_e2e_plain.ipynb | test-notebook |
| the preference | pytest + nbclient, two kernels, temp `IPYTHONDIR` | notebook_e2e_pref1/2.ipynb | test-notebook |
| page JS in the sealed frame; covered line | pytest + nbconvert + headless Chrome, on the export of the executed notebook_e2e.ipynb (R1-27) | notebook_e2e.ipynb | test-notebook |
| fixtures registered | pytest test_fixtures_are_committed.py | GENERATORS | make test |

Acceptance criteria:
- **AC-51-07.1** At the base the two TestTheFixtures tests fail (saved); after the section every test of both files passes under `make test-notebook` with no skip (strict).
- **AC-51-07.2** test_notebook_e2e.py runs in at most 180 s, test_notebook_browser.py in at most 60 s, `make test-notebook` in at most 300 s, measured once and written in the commit body.
- **AC-51-07.3** `opened_pages` is empty for every run folder; nothing under `~/.ipython` or `~/Library/Jupyter` is newer than the tier's start; `grep pyexec ~/.stata19/console/stata19.rc` is the same before and after the runs (R1-36).

## Tasks

**Commit boundary.** TL-2: 51-07-01 (no commit) .. 51-07-05 (commit `Run executed notebooks end to end, and in Chrome (WP-51 TL-2)`). 51-07-06 is the hand-back check.

```xml
<task type="auto" id="51-07-01">
  <name>Write the e2e tests; save failure</name>
  <files>test/test_notebook_e2e.py, test/test_notebook_browser.py</files>
  <action><![CDATA[In $WT=/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wp51-s07 create test/test_notebook_e2e.py (TR-51-07.2) and test/test_notebook_browser.py (TR-51-07.3) with every test of "TDD test stubs", the helpers of D-51-07.d/e, `executed_runs` of D-51-07.c (stored on `request.config`) and the module fixtures that call it. Build the exact texts from index.md's "Exact user-visible text" in one place at the top of test_notebook_e2e.py (`_WAY`, `_SKIP`, `_dofile`, `_program`, `_failed`, `_covered`, `_plain`, `_textmode`, `N1`, `N2`, `_OFF`, `_STATUS_OFF`, `_READY`, `_SERVE`, `_BAD_DISPLAY`, `_FRAME_TITLES`, `_lines(ns)` giving "line 3", "lines 3 and 7", "lines 3, 7 and 9", and "this line" for the line forms; P4-1), and import them in test_notebook_browser.py. Module-level imports: standard library, pytest, notebook_kernel, range_probe (browser file); nbformat, nbconvert inside fixtures (CI collects these files with IPython only). Run `DASH_NOTEBOOK=1 /Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python -m pytest test/test_notebook_e2e.py -q -n0 -k TestTheFixtures`; save to <scratch>/51-07-01-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[both TestTheFixtures tests fail (no generator, no fixtures); `DASH_NOTEBOOK=1 <venv python> -m pytest test/test_notebook_e2e.py test/test_notebook_browser.py --collect-only -q` lists every test of the stubs; the failure file exists]]></verify>
  <done>The end-to-end tests exist and fail for want of their fixtures.</done>
</task>

<task type="auto" id="51-07-02">
  <name>Generate and register the fixtures</name>
  <files>scripts/make_notebook_e2e.py, test/test_fixtures_are_committed.py, Makefile</files>
  <action><![CDATA[Create scripts/make_notebook_e2e.py (D-51-07.a; the cell lists of TR-51-07.1 as data, one list per notebook, a docstring naming the four files and the placeholders). Run it with `/opt/homebrew/bin/python3.14 scripts/make_notebook_e2e.py`, then `--check` (exit 0). `git -C $WT add -f test/fixtures/notebook_e2e.ipynb test/fixtures/notebook_e2e_plain.ipynb test/fixtures/notebook_e2e_pref1.ipynb test/fixtures/notebook_e2e_pref2.ipynb`. Apply TR-51-07.4's GENERATORS rows and the `truth:` recipe's list entry (IA-51-07.1; if the orchestrator rules otherwise, follow the ruling).]]></action>
  <verify><![CDATA[`/opt/anaconda3/bin/python3 -m pytest test/test_fixtures_are_committed.py -q -n0` -> pass; `DASH_NOTEBOOK=1 <venv python> -m pytest test/test_notebook_e2e.py -q -n0 -k TestTheFixtures` -> 2 passed]]></verify>
  <done>Four generated notebooks are committed fixtures with a registered generator.</done>
</task>

<task type="auto" id="51-07-03">
  <name>Run the e2e notebooks to green</name>
  <files>test/test_notebook_e2e.py</files>
  <action><![CDATA[Run `DASH_NOTEBOOK=1 DASH_STRICT=1 DASH_BASELINE=stata <venv python> -m pytest test/test_notebook_e2e.py -q -n0 -rA`. For each failure decide: a test or fixture fault (a wrong tag, a helper bug, a line number counted otherwise than index P4-1 says, a message where 51-05's TR is exact and agrees with the index) is fixed here; a product defect (a message that differs from index.md's exact text, a graph shown or missing against M9, a browser opened, a `_dash_*` name left) is NOT fixed here: write the node id, the cell tag and the outputs to <scratch>/51-07-defects.txt and report to the orchestrator, who fixes it on s3-bugs (k.5) with this test unchanged; then rerun. Write each executed notebook to <scratch>/51-07-executed/<stem>.ipynb for the maintainer (G3).]]></action>
  <verify><![CDATA[the run ends with every test of test_notebook_e2e.py passed, no skip; <scratch>/51-07-defects.txt is empty or each entry is marked fixed on s3-bugs at a named sha]]></verify>
  <done>Every end-to-end notebook behaves as the index and the sections specify.</done>
</task>

<task type="auto" id="51-07-04">
  <name>Check exported frames in Chrome</name>
  <files>test/test_notebook_browser.py</files>
  <action><![CDATA[Run `DASH_NOTEBOOK=1 DASH_STRICT=1 DASH_BASELINE=stata <venv python> -m pytest test/test_notebook_browser.py -q -n0 -rA`. If trial-run.md M5 recorded out-of-process frames, confirm the attached-session route is the one used (`frames()` reports the route); if a frame logs an error, save the error text and the frame's title: an error from dash's page JS is a product defect (report as in 51-07-03; 51-04 or the page code owns it), an error from the probe is fixed here. Copy <tmp>/browser.html to <scratch>/51-07-executed/browser.html.]]></action>
  <verify><![CDATA[5 passed, no skip (the browser file reuses the e2e run: one execution of the four notebooks per process); the copied page exists]]></verify>
  <done>An exported notebook's dash frames run cleanly in Chrome with their covered lines in place.</done>
</task>

<task type="auto" id="51-07-05">
  <name>Time the tier; commit</name>
  <files>none</files>
  <action><![CDATA[Run `make test-notebook PYTHON=/opt/homebrew/bin/python3.14 NB_PY=/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python` in $WT with `PYTEST_ARGS="-q -p no:cacheprovider --durations=10"` and record the wall time of each file and of the whole run in <scratch>/51-07-timing.txt; if any budget of AC-51-07.2 is exceeded, list the five slowest cells (nbclient's `record_timing` metadata, read from the executed copies) and a proposed cut, and report it before committing (memory: a gate over five minutes is a defect). Run `/opt/anaconda3/bin/python3 -m pytest test/test_fixtures_are_committed.py test/test_no_old_interpreters.py -q -n0` and `make lint PYTHON=/opt/homebrew/bin/python3.14` if ruff is installed. Pull (`git -C $WT pull --ff-only . main`), run `node .gitnexus/run.cjs detect-changes --scope all --repo .`, and commit `Run executed notebooks end to end, and in Chrome (WP-51 TL-2)` with the saved failure text, `Regression: test/test_notebook_e2e.py::TestTheFixtures::test_the_fixtures_are_the_generators -- failed at <base sha> with <text>`, `Fixture: test/fixtures/notebook_e2e*.ipynb (scripts/make_notebook_e2e.py)` and the timing line; grep the message for claude|anthropic before and after.]]></action>
  <verify><![CDATA[make test-notebook exits 0 with no skip; the timing file shows each budget met (or the report was made and the orchestrator ruled); subject ends "(WP-51 TL-2)"; grep count 0]]></verify>
  <done>TL-2 is committed on wp51-s07 within its time budget.</done>
</task>

<task type="auto" id="51-07-06">
  <name>Check the hand-back</name>
  <files>none</files>
  <action><![CDATA[Confirm `/tmp/dash-stata-slot-*.d` holds no folder left by the tier, and that `ls -t ~/.ipython/profile_default/startup ~/Library/Jupyter/runtime 2>/dev/null | head` shows nothing from the run. Write <scratch>/51-07-handback.txt: the sha; the timing; the defects file's state; the executed notebooks' folder for the maintainer's G3 check (JupyterLab, Notebook 7, VS Code, and JupyterLab's dark theme: each frame keeps the graph's own colours, R1-33); the Makefile hunk (one list entry in `truth:`) for the merger, since 51-08 edits the Makefile in the same batch (51-07 lands first, R1-13); the pyexec line before and after (R1-36).]]></action>
  <verify><![CDATA[the hand-back file exists and names the sha]]></verify>
  <done>The section is handed back with its timing and merge notes.</done>
</task>
```

## Section completion criteria

- One commit `(WP-51 TL-2)` holding `scripts/make_notebook_e2e.py`, the four fixtures (`git add -f`), `test/test_notebook_e2e.py`, `test/test_notebook_browser.py`, the `GENERATORS` rows and the `truth:` entry; both files green under `make test-notebook` with no skip, inside their budgets; no product file touched.

## Notes

- **Traps.** (1) nbclient merges consecutive `stream` outputs of one name into one output, so "text before the frame" is the stream output whose index is below the first frame's, and "notes below" are in a stream output above it. (2) The notes of a failed cell print from 51-05's `post_execute` callback, after the `error` output (index P4-10, R1-7, D-51-05.f): the magic's `finally` flushes the frames and re-raises, then the error is recorded, then the notes; assert frame index < error index < notes' stream index. In a plain `%%stata` cell the frames come from `post_execute` too, so they follow the error (A-51-04.7). (3) A single-line `%%stata` body goes to pystata's Command-window path, not `include` ([I §1.1]); cells that must be parsed as a block have two lines or more. (4) `$t51x` is safe only because `%dash` carries `@no_var_expand`; `%stata` (pystata's) would expand it, so the dollar test uses `%dash`. (5) pref2's kernel must start after pref1's shut down: run them in order in one fixture. (6) Stata's `graph combine g1 g2` names dash's registered graphs, not Stata graphs; under the switch it is skipped before Stata sees it, so there is no Stata error. (7) Executed copies carry outputs and live under the run folder or <scratch> only; never commit them. (8) The covered line's double space after the full stop must survive: compare after collapsing runs of whitespace on both sides.
- **Merge rules touched:** R7 (fixtures written by a committed script, `git add -f`, named by a test), R14 (Chrome only; no server), the batch's Makefile rule (IA-51-07.1, R1-13: 51-07's `truth:` entry lands before 51-08's hunks).
- **Worktree interpreter (R1-15).** Every command here names the main checkout's venv: `make test-notebook ... NB_PY=/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python`, and `<venv python>` is that same path; the worktree has no `.venv-notebook`.
- **Phase 4 review (18nov2026) applied here:** P4-1 (D-51-07.d, every row renumbered with the `%%` line as line 1; line forms say `this line`), P4-2 (error row: only line 3 named), P4-5 (serve row), P4-6 (draw/rule saved-to lines, TestTheSavedLines), P4-9 (program rows, TestTheProgramLine), P4-10 and R1-7 (trap 2, both error orders), P4-11 (bad-display row), P4-12 (TestTheMachine), P4-18 (nogr-error/after-nogr rows), P4-21 (`make release` runs this tier through `make test-notebook`), R1-12 (text row), R1-13 (Makefile order), R1-15 (above), R1-27 (four notebooks; Chrome reuses notebook_e2e's run, D-51-07.c), R1-30 (realpath), R1-33 (51-07-06's dark-theme check for G3), R1-36 (pyexec line), R2-2 (the covered line's Trust wording), R2-12 (`text/plain` without a path).
- **Commit-body line forms:** `Fixture: test/fixtures/notebook_e2e.ipynb (scripts/make_notebook_e2e.py)` once per fixture; `Timing: test_notebook_e2e.py <s> s, test_notebook_browser.py <s> s, make test-notebook <s> s`.

### Proposed index amendments

- **IA-51-07.1 (Owns and the Makefile).** *Accepted (index manifest Owns additions, R1-13), with four `GENERATORS` rows after R1-27.* test_fixtures_are_committed.py requires every top-level fixture in `GENERATORS` and every generator that is not `extract_*.do` in the Makefile's `truth:` recipe (:547-611). So 51-07 also owns `scripts/make_notebook_e2e.py`, five `GENERATORS` rows, and one entry in `truth:`'s `for py in ...` list, while 51-08 adds `make guide-notebook` to the Makefile in the same batch. Proposed: add these to 51-07's Owns, and note that the two Makefile hunks are disjoint and land in the listed order (51-07, then 51-08).
- **IA-51-07.2 (open question for 51-06).** *Closed by D-51-06.c (R1-37): the notebook options write or remove the file only, and install nothing.* The preference test runs `dash_setup, notebook(on)` and `dash_setup, nonotebook` in a test kernel. If 51-06 makes those options also install packages (PD-51.14's install into the kernel's Python), the test would pip-install into `.venv-notebook`. Proposed ruling: the `notebook`, `notebook(on)` and `nonotebook` options write or remove the preference only and install nothing; otherwise 51-07 needs a named no-install path from 51-06.
- **IA-51-07.3 (text mode's exact line).** *Closed by R1-12's text in the index (text mode: one output, `text/plain` and an escaped `<div>` in `text/html`, both `<base>.` or `<base> (not kept: give saving() to keep the page).`); the text row pins it.* The index gives the covered line (`... Trust this notebook ...`) and the `text/plain` value (`... Open the notebook in Jupyter ...`) but not which one `$dash_nbdisplay=text` shows. Proposed: text mode's output is a `display_data` whose `text/html` and `text/plain` both hold the `text/plain` sentence (no iframe, nothing to trust). Until ruled, the test pins only `dash graph "<title>"` and the absence of an iframe, and reads the suffix from 51-04's TR.
