# Section 51-01: W0 and the notebook trial run

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: W0 · Risk: red · Batch: 51.0 · Depends on: -- · Blocks: every other WP-51 section · Tasks: 11, 3 commits · Case-id prefix: Q5101 (no case; S00's Q5100-1 comes from the template)

## Overview

**What is missing today.** WP-51 has no truth script, no CHANGELOG heading and no hygiene rule for its block heads: `_wp_blocks` (test/test_cscript_hygiene.py:1256) accepts only `scaffold|tool|<GAPS4 id>` heads and checks ids against GAPS4, and WP-51 has no GAPS4 rows (PD-51.1). `_WP_TRUTHS` (:1369-1371) globs only `test_wp(3[3-9]|4[0-9])_truth.cscript`, so a WP-51 script would never be checked at all. `test/test_packaging.py:434` still allows `PhilSchummSuggestion.md` at the root, which moved to `.ultraplan/research/` on 18nov2026.

**What is unknown today.** Nothing in dash has ever run under pystata. Whether Stata's `python:` is the kernel's interpreter, what `c(mode)` is, how a `%%stata` cell is parsed, where a `display()` lands, whether IPython's cleanup transformer sees `%%stata` raw, how big an embedded page makes a notebook and whether a sandboxed `srcdoc` iframe runs dash's page are read from source or the web ([I], [W]) but not measured. The index's design (PD-51.5, PD-51.6, PD-51.8, PD-51.13) rests on those answers.

**After this section.** W0 is committed: `test/test_wp51_truth.cscript` made from the template and registered, the hygiene reader accepting `NB-<n>`/`TL-<n>` heads checked against `WP51_ITEMS`, every count pin moved, `### New in WP-51` with PD-51.11's lead sentence, `_ROOT_ALSO` without the moved file. Then a throwaway trial notebook, built and run by scripts in the scratch dir under pystata, answers M1-M17 on this machine; the answers are in `.ultraplan/research/trial-run.md` in a fixed table, each answer that contradicts the index becomes a proposed amendment `A-n`, and the maintainer opens a copy of the executed notebook in JupyterLab, Notebook 7 and VS Code (M5, M13, JupyterLab's dark theme, M14 with Quarto if they use it, M15's Firefox and Safari) before batch 51.1 starts.

**Before this section.** The index's W0.0 (Phase 4, R1-11) comes first: the orchestrator commits the planning files (`.ultraplan/`, `.ultraplan-archive-20261118/`, `.gitignore`, CLAUDE.md rule 9) as `Plan WP-51: twoway in Jupyter notebooks` on `s3-bugs`, after the maintainer approves the plan.  This section does not make that commit; 51-01-01 checks that it was made.

**Test order and commit rule.** W0 is not an item: no failing-test-first step. Three commits, each `(WP-51 W0)`: W0's files (51-01-05, W0.5), the trial record (51-01-09), the maintainer's results and the accepted amendments' record (51-01-11). The trial's scripts, notebooks and pages never enter git.

### Section decisions (binding on the executor)

- **D-51-01.a The trial holds all three Stata slots.** `scripts/stata_slot.sh` runs only `stata_batch.sh -b do <file>` (stata_slot.sh:12), so a pystata run cannot go through it. Its lock is `mkdir /tmp/dash-stata-slot-<n>.d` for n = 1..3, released by `rmdir` in a trap (stata_slot.sh:9-11); any process can take a slot the same way. The trial takes **all three** (so that no slot user, certification shard or agent starts Stata beside it), waits for each, and refuses to start at all while `pgrep -fl 'stata-mp|run_cert_suite|run_all_tests|-m pytest'` prints anything (one heavy job at a time; concurrent Stata sessions have dropped `pyexec_64` from `~/.stata19/console/stata19.rc`). It records `grep pyexec ~/.stata19/console/stata19.rc` before and after; a change is reported to the maintainer, never repaired by the agent.
- **D-51-01.b Kernel isolation, inline.** `test/notebook_kernel.py` arrives with 51-02, so the trial writes PD-51.10's kernelspec itself: `<T>/kernels/dash-nb/kernel.json` with argv `["<repo>/.venv-notebook/bin/python", "-m", "ipykernel_launcher", "-f", "{connection_file}"]` and env `{"STATATMP": "<T>/statatmp/", "dash_nobrowser": "1", "IPYTHONDIR": "<T>/ipython", "JUPYTER_RUNTIME_DIR": "<T>/runtime", "JUPYTER_DATA_DIR": "<T>/data", "JUPYTER_CONFIG_DIR": "<T>/config", "PATH": "<T>/bin:" + $PATH}`. nbclient gets `km=KernelManager(kernel_name="dash-nb", kernel_spec_manager=KernelSpecManager(kernel_dirs=["<T>/kernels"]))`. The driver process sets the same four JUPYTER/IPYTHON variables before it builds the manager: without `JUPYTER_RUNTIME_DIR` jupyter_client writes the connection file under `~/Library/Jupyter/runtime` (jupyter_core/paths.py:197-208), which PD-51.10 forbids touching. `<T>/bin/open` and `<T>/bin/xdg-open` are stubs that append their arguments to `<T>/opened.log` and open nothing: dash's opener runs `open` by name (dash.ado `_dash_open_page`, :12475), so even a fault in `$dash_nobrowser` cannot launch a browser.
- **D-51-01.c Where things live.** Scripts: `<scratch>/trial51/` (thrown away). Run folder `<T>` = `/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial51/<yyyymmdd-hhmm>/`, outside the repository, so the maintainer can open the copies after this session ends. pystata is loaded as the index says: `sys.path.insert(0, "/Applications/StataNow/utilities")`, `from pystata import config`, `config.init("mp")` (`stata_setup` is not installed; pystata finds the library from its own path, config.py:170-176).
- **D-51-01.d M12 installs nothing.** It compares `c(python_exec)` with `sys.executable` (and `python query`'s text) under `config.init("mp")` and, in a second kernel, `config.init("mp", splash=False)`: [I §1.7] notes that with `splash=True` the `-pyexec` argument sits in argv[0] and may be ignored. No `dash_setup`, no pip.
- **D-51-01.e M17 reads a decider, never opens.** With `$dash_nobrowser` set, `_dash_browser_wanted` returns 0 by the global alone (dash.ado:12326), so the trial also calls the pure ``_dash_display_on "" "`c(mode)'" "`c(graphics)'" ""`` (dash.ado:12295) whose `r(on)` is the part of today's decision that `c(mode)` drives (IA-51-01.3).
- **D-51-01.f The prototype frame is throwaway.** M5, M6, M15 and M16 need an embedded page before 51-04 exists, so one trial cell builds PD-51.8's frame by hand from a saved dash page (outer `div` `overflow-x:auto`; inner `position:relative` box; the covered `span`; the `iframe` absolutely positioned over it, white background; `srcdoc` = `html.escape(page, quote=True)`; `sandbox="allow-scripts allow-downloads allow-popups"`; `title`) and displays it with `display({"text/html": ..., "text/plain": ...}, raw=True)`. Nothing of it is reused as code.
- **D-51-01.g Results format.** `.ultraplan/research/trial-run.md` has exactly these parts: a header line (date, sha, run folder, and the words `removed at WE.7`), `## Environment` (table `| Item | Value |`), `## Answers` (table `| M | Question | Probe | Observed | Answer | Index |`, one row per M1..M17 in order; Observed is the verbatim output line(s), at most 200 characters, in backticks; Index is `agrees` or `differs: A-<n>`), `## Maintainer checks` (table `| Check | Where | Steps | Result |`, Result left `pending` until 51-01-11), `## Proposed amendments` (`- **A-<n> (M<k>).** The index says "<quote>" (<anchor>); the trial shows "<observed>"; proposed: "<new text>".`), `## Files` (each file of `<T>` named with its size).
- **D-51-01.h Probes read an effect, not only an rc** (index P4-3).  `l` runs `list` with rc 0, so an rc alone never says a spelling did what the probe asks.  A09's M8 probes record each spelling's rc and its effect: for `capture` words, `<w> noisily display "zz51c"` must print and `<w> error 7` must leave rc 0; for `quietly` words, `zz51q` must not print; for `noisily` words, `quietly <w> display "zz51n"` must print.  51-03's extract script measures the full sets; the trial only checks that pystata gives the console's answers.
- **D-51-01.i The skip record survives an error** (index P4-2).  51-05 reads `$dash__nbskip` with `sfi.Macro` after a run that raised.  A15 sets a global before its error line and another after it, and A16 reads both with `sfi.Macro.getGlobal`: the first is set and the second is empty.
- **D-51-01.j The covered line is the index's** (R2-2, Phase 4).  A23 and A24 write the index's exact covered line and `text/plain` value, so the maintainer judges the text users will see, including where the Trust Notebook command is in each front-end.
- **D-51-01.k M15 is load time and frame errors only** (R1-28, Phase 4).  PRD §7 sets no size limit, so the trial measures, for 1 and 20 pages, the seconds until every frame has a canvas and the errors per frame; it does not walk the JS heap or the Chrome process tree.

## Risk: [red] -- the first pystata run in the project, and the design's premises

**Why.** Every later section codes against answers that are only read or inferred. A wrong premise (no `get_ipython()` inside Stata's `python:`, a transformer that never sees `%%stata`, a post_execute display that lands in the next cell) would invalidate 51-04 or 51-05 after they were built.

**Risk factors.**
1. pystata loads Stata into the kernel's process; a crash or a modal state would hang the kernel.
2. A dash call in a kernel may open the OS browser today ([C §9]); the maintainer's memory forbids browser spam.
3. A concurrent Stata session can drop `pyexec_64` from stata19.rc; a full test run beside the trial can exhaust memory (96 GB restart, 01nov2026).
4. Jupyter tools write to `~/Library/Jupyter` and `~/.ipython` by default.
5. W0's count pins and the `_wp_blocks` change touch tests every WP truth script runs through.

**Mitigation.**
1. nbclient `timeout=600` per cell and `startup_timeout=120`; the kernel is shut down by nbclient; the run is one process at a time.
2. `global dash_nobrowser 1` in the first Stata cell, `saving()` on every dash call, and the stub `open` on the kernel's PATH (D-51-01.b); `<T>/opened.log` must be empty at the end.
3. D-51-01.a.
4. D-51-01.b's environment, for the driver and the kernel.
5. 51-01-01 runs GitNexus impact on `_wp_blocks` and `test_each_block_names_a_row_of_its_own_section`; 51-01-05 runs every file the edit touches.

## Dependencies

- **Depends on:** nothing. `<repo>/.venv-notebook` exists (pyvenv.cfg `home = /opt/anaconda3/bin`, version 3.13.9, `--system-site-packages --without-pip`, read 18nov2026).
- **Blocks:** 51-02 .. 51-08 (batch 51.1 starts after 51-01-11).
- **Parallel batch:** none; 51.0 runs in the main checkout, no worktree (index).

## Evidence

The last W0 that moved pins is WP-49's (37a9ee8; WP-50 W0 made no script). It touched `CHANGELOG.md`, `test/run_all_cscripts.do`, `test/test_cert_shards.py`, `test/test_cert_verdict.py`, `test/test_cscript_hygiene.py` and the new script. Since then WP-50 50-02 moved the per-block seconds into the runner (`// ---- block seconds: begin`, run_all_cscripts.do:195-213) and made `scripts/cert_shards.py add` the way to place a new row (cert_shards.py:785-835; it refuses a script the runner does not yet register, :796-800).

```
1369 _WP_TRUTHS = sorted(
1370     p for p in glob.glob(os.path.join(_HERE, "test_wp*_truth.cscript"))
1371     if re.search(r"test_wp(3[3-9]|4[0-9])_truth\.cscript$", p))
```

```
1251 _W_GAPS4_ID = r"(?:(?:plot|basic|stat|plat|syn|sil):)?[A-Z]{2,3}-\d{1,2}[a-z]?"
1253 _W_HEAD = re.compile(r"^(scaffold|tool|%s): \S" % _W_GAPS4_ID)
1256 def _wp_blocks(src, wp, head=_W_HEAD, row="GAPS4 row"):
```

`NB-3` already matches `_W_GAPS4_ID` (two capitals, a dash, digits), so today a WP-51 head would pass `_wp_blocks` and then fail `test_each_block_names_a_row_of_its_own_section` (:1424-1439), which looks the id up in `T.GAPS4_WP`/`T.GAPS4_SECTION`.

Count pins at the base (each moves by one):

| Pin | Anchor | Now | After |
|---|---|---|---|
| `len(_CSCRIPTS)` | test/test_cscript_hygiene.py:323 | 84 | 85 |
| rows of the shard table | test/test_cert_shards.py:56 | 84 | 85 |
| default-tier scripts | test/test_cert_verdict.py:314 | 81 ("84 registered, less the three") | 82 ("85 registered, less the three") |
| template-made scripts | test/test_cert_shards.py:747 `>= 15` | floor, not moved | comment gains `wp51` |

`test_the_real_runner_lists_every_template_made_script` (test_cert_shards.py:744-753) requires `sorted(read_block_seconds(runner)) == made`, so the new script needs a `// secs test_wp51_truth.cscript S00 1` line, which `add` does not write (IA-51-01.1).

CHANGELOG: `### Fixed in WP-50` at CHANGELOG.md:1020 under `## 0.1.0, 13nov2026`. No test reads a `### New in WP-n` heading: `_changelog_lists` (test_tracking_documents.py:1380-1390) splits every `### ` list of the newest release into a dict, and only WP29_LISTS/WP30_LISTS headings are required; `### New` (:581) is a different key from `### New in WP-51`.

`_ROOT_ALSO` (test/test_packaging.py:430-437) lists `"PhilSchummSuggestion.md"` at :434; `git ls-files` still lists the root file and the working tree has deleted it (`git status`: ` D PhilSchummSuggestion.md`); the copy lives untracked at `.ultraplan/research/PhilSchummSuggestion.md` (149 bytes). `test_the_package_root_holds_only_what_ships_and_the_repositorys_own` (:440-457) asks git, so the deletion must be staged in the same commit.

Trial facts read from source: `%%stata` runs a multi-line cell by `include` of a verbatim temp file ([I §1.1]); graphs come after all text, and not on error ([I §1.3]); `-nogr` sets `stconfig['grshow']` False for the run ([I §1.4]); cleanup transformers see the raw `%%` line ([I §2.1]); a `display()` from `post_execute` lands in the same cell (inference, [I §2.3], [W §6]); only `stream` bytes count toward the iopub limit ([I §3]); nbclient's `"python3"` resolves to `/Users/billy/anaconda3` ([I §4]); untrusted JupyterLab output loses `iframe`/`srcdoc` ([I §6]); nbconvert keeps it (`sanitize_html=False`, [I §5]). Quarto is not installed (`command -v quarto` prints nothing, 18nov2026); Chrome, Firefox and Safari are in /Applications.

### Tests that pin today's behaviour (flip, never delete)

None is flipped. The count pins above move with `# old -> new` comments (R10); `test_the_block_reader` (test_cscript_hygiene.py:1458-1484) gains WP-51 rows.

## User stories

- **US-51-01.1** As the maintainer, I want the notebook design checked on this machine before any code is written, so that no section is built on a wrong guess about pystata, IPython or the front-ends.
- **US-51-01.2** As a section author, I want WP-51's truth script, block heads and CHANGELOG heading in place, so that my section appends its block and its line without touching the frame.
- **US-51-01.3** As the maintainer, I want a notebook I can open and trust in each front-end myself, since no Jupyter server is run here.

## Business requirements

- **BR-51-01.1** `test/test_wp51_truth.cscript` exists, equals the template with `@@WP@@` replaced by `51`, is run by the certification runner in the default tier, and its S00 case passes.
- **BR-51-01.2** A WP-51 block head names `scaffold`, `tool` or one of the twelve WP-51 items, and only in the section that owns it.
- **BR-51-01.3** CHANGELOG.md carries `### New in WP-51` with the lead sentence crediting Phil Schumm's suggestion.
- **BR-51-01.4** Every question M1-M17 has one recorded answer, from a probe run on this machine or marked as the maintainer's check; every answer that differs from the index is a proposed amendment.
- **BR-51-01.5** The trial opens no browser window, writes nothing under `~/Library/Jupyter`, `~/.ipython` or pystata's config, installs nothing, and leaves `pyexec_64` in stata19.rc as it found it.

## Technical requirements

- **TR-51-01.1 (W0.2) The script.** `sed 's/@@WP@@/51/g' test/templates/wp_truth_template.cscript > test/test_wp51_truth.cscript`. Nothing else is edited in it (`test_every_script_keeps_the_templates_head_and_tail`, :1451-1456, compares the frame with the template's).
- **TR-51-01.2 (W0.2) The runner.** In test/run_all_cscripts.do, after block 85 (`// 85. test_wp49_truth.cscript`, :3876-3920) and before `// Summary`, add block `// 86. test_wp51_truth.cscript (WP-51: the one certification script for every Stata-measured answer WP-51's sections need; S00's scaffold and one block per NB or TL item, above its "append new blocks above this line" marker -- .ultraplan/sections/index.md PD-51.2).  It runs whole in the one shard its row names (scripts/cert_shards.py's split rule).`, then block 85's body with every `test_wp49_truth.cscript` replaced by `test_wp51_truth.cscript`. Then run `/opt/homebrew/bin/python3.14 scripts/cert_shards.py add test_wp51_truth.cscript` (expected `cert_shards: added test_wp51_truth.cscript at 1.0 s and placed the table's 85 scripts again`), and add `// secs test_wp51_truth.cscript S00 1` after the `// secs test_wp49_truth.cscript ...` line inside the block-seconds block (IA-51-01.1). `scripts/cert_shards.py check` then exits 0.
- **TR-51-01.3 (W0.2) Count pins (R10).** test_cscript_hygiene.py:322-323 gains `# 84 -> 85: test_wp51_truth.cscript (WP-51 W0).` and `== 85`; test_cert_shards.py:56 becomes `== 85  # 84 -> 85: test_wp51_truth.cscript (WP-51 W0); 83 -> 84: ...` (the old chain kept); test_cert_verdict.py:313-314 gains `# old -> new: 81 -> 82: test_wp51_truth.cscript (WP-51 W0)` and `assert len(default) == 82  # 85 registered, less the three`; the comment at test_cert_shards.py:747 reads `# wp33..38, wp40..47, wp49, wp51` (the floor 15 stays).
- **TR-51-01.4 (W0.2, PD-51.2) The reader.** In test/test_cscript_hygiene.py: `_WP_TRUTHS`'s pattern becomes `r"test_wp(3[3-9]|4[0-9]|5[0-9])_truth\.cscript$"`; after `_W_HEAD` add

  ```
  #: WP-51's block heads (index PD-51.2): its items are NB-<n> and TL-<n>,
  #: with no GAPS4 row, so a WP-51 head is scaffold, tool or a WP51_ITEMS id.
  _W51_HEAD = re.compile(r"^(scaffold|tool|(?:NB|TL)-\d{1,2}): \S")
  #: WP-51's items and the section that owns each (index PD-51.1).
  WP51_ITEMS = {"NB-1": "03", "NB-2": "03", "NB-3": "04", "NB-4": "04",
                "NB-5": "05", "NB-6": "05", "NB-7": "06", "NB-8": "06",
                "NB-9": "06", "NB-10": "08", "TL-1": "02", "TL-2": "07"}
  ```

  `_wp_blocks(src, wp, head=None, row=None)`: when `head` is None it is `_W51_HEAD` for `wp == "51"`, else `_W_HEAD`; when `row` is None it is `"WP-51 item"` for `wp == "51"`, else `"GAPS4 row"`; the body is unchanged. `_wp31_blocks` (:1309-1313) passes both and is unaffected. In `test_each_block_names_a_row_of_its_own_section` (:1424-1439), for `wp == "51"` each head matching `^((?:NB|TL)-\d{1,2}): ` is checked as `WP51_ITEMS.get(id) == sec[1:]`, else `bad.append("%s (line %d) names %s, an item of section %s" % (sec, first, id, WP51_ITEMS.get(id)))`, and the GAPS4 lookup is skipped.
- **TR-51-01.5 (W0.3, PD-51.11) CHANGELOG.** Above `### Fixed in WP-50` (CHANGELOG.md:1020): `### New in WP-51`, a blank line, `Twoway graphs in Jupyter notebooks, drawn by dash, following a suggestion by Phil Schumm.`, a blank line.
- **TR-51-01.6 (W0.4)** Delete the line `"PhilSchummSuggestion.md",` (test/test_packaging.py:434) and stage the root file's deletion (`git rm --cached --ignore-unmatch PhilSchummSuggestion.md`).
- **TR-51-01.7 (W0.6) The trial scripts** in `<scratch>/trial51/`: `hold_slots.sh` (D-51-01.a: the pgrep refusal, then `mkdir` of the three slot folders, each waited for, released by a trap on EXIT INT TERM, then `"$@"`); `make_trial.py <repo> <T>` (builds `<T>`'s folders, kernelspec and stubs, writes the notebooks of TR-51-01.8 with nbformat v4 from cell lists, executes each with `nbclient.NotebookClient(nb, km=..., timeout=600, startup_timeout=120, allow_errors=True, record_timing=True, resources={"metadata": {"path": "<T>/work"}})`, writes `<T>/trial51-executed.ipynb` and `<T>/trial51b-executed.ipynb`, exports `<T>/trial51.html` with `nbconvert.HTMLExporter(template_name="lab")`, builds the M15 pages and writes `<T>/results.json`: per cell tag, each output's type, mime types and first 300 characters); `probe_chrome.py <repo> <T>` (TR-51-01.9). Both Python scripts run under `<repo>/.venv-notebook/bin/python` with `<repo>/test` on `sys.path` for `range_probe`/`responsive_probe`.
- **TR-51-01.8 The cells.** Notebook A (`trial51.ipynb`), in order; `<R>` is the repository path, `<T>` the run folder, written in by the driver. Each cell's metadata carries `{"t51": "<tag>"}`.

  | Tag | Kind | Source | Answers |
  |---|---|---|---|
  | A01 | py | `import sys`; `sys.path.insert(0, "/Applications/StataNow/utilities")`; `from pystata import config`; `config.init("mp")`; `print("A01 stipython", config.get_stipython())` | setup |
  | A02 | py | `__import__("builtins")._t51_ns0 = set(get_ipython().user_ns)`; `__import__("builtins")._t51_mods = id(sys.modules)`; `print("A02 baseline")` | M4, M1 baseline |
  | A03 | %%stata | `global dash_nobrowser 1` / `adopath ++ "<R>"` / `cd "<T>/work"` / `sysuse auto, clear` / `display "A03 ready"` | setup |
  | A04 | %%stata | `display "A04"` / `python: print("M1 same_modules=" + str(id(__import__("sys").modules) == __import__("builtins")._t51_mods) + " shell=" + type(__import__("IPython").get_ipython()).__name__ + " kernel=" + str(getattr(__import__("IPython").get_ipython(), "kernel", None) is not None))` | M1 |
  | A05 | %%stata | `display "M2-before"` / `python: __import__("IPython.display", fromlist=["display"]).display(__import__("IPython.display", fromlist=["HTML"]).HTML("<b>M2-html</b>"))` / `display "M2-after"` | M2 |
  | A06 | %%stata | ``display "M3 mode=[`c(mode)'] graphics=[`c(graphics)'] console=[`c(console)']"`` / `display "A06"` | M3, M17 |
  | A07 | %%stata | `local m7a = 1 ///` / `    + 2` / ``display "M7a `m7a'"`` / `/* a comment` / `   over two lines */ display "M7c"` / `#delimit ;` / `display "M7b"` / `  ;` / `#delimit cr` / `local m7e = 7` / `display "M7 end"` | M7 |
  | A08 | %%stata | ``display "M7e [`m7e']"`` / `display "A08"` | M7 (include scope) |
  | A09 | %%stata | `foreach p in c ca cap capt captu captur capture {` / ``    capture noisily `p' noisily display "zz51c-`p'"`` / ``    local r1 = _rc`` / ``    capture noisily `p' error 7`` / ``    display "M8 capture `p' rc=" `r1' "/" _rc`` / `}` / `foreach p in q qu qui quie quiet quietl quietly {` / ``    capture noisily `p' display "zz51q-`p'"`` / ``    display "M8 quietly `p' rc=" _rc`` / `}` / `foreach p in n no noi nois noisi noisil noisily {` / ``    capture noisily quietly `p' display "zz51n-`p'"`` / ``    display "M8 noisily `p' rc=" _rc`` / `}` / `foreach w in on off status {` / ``    capture which `w'`` / ``    display "M8 which `w' rc=" _rc`` / `}` (D-51-01.h: the Observed cell records, per word, the rc pair and whether its `zz51*-<w>` line printed) | M8 |
  | A10 | %%stata | `dash scatter mpg weight, title("Trial one") saving("<T>/work/m4.html", replace)` / `dash scatter price weight, name(t51a) title("Trial two")` / `dash build, saving("<T>/work/m4b.html") replace title("Trial build")` / `display "A10 done"` | M4 (both routes) |
  | A11 | py | `_n = sorted(set(get_ipython().user_ns) - __import__("builtins")._t51_ns0)`; `print("M4 new_dash=" + ",".join(n for n in _n if n.startswith("_dash")))`; `print("M4 other_new=" + ",".join(n for n in _n if not n.startswith("_")))`; `print("M4 main_is_user_ns=" + str(sys.modules["__main__"].__dict__ is get_ipython().user_ns))`; `print("M4 modules=" + ",".join(sorted(m for m in sys.modules if m.startswith("_dash"))))`; `del _n` | M4 |
  | A12 | %%stata | ``_dash_display_on "" "`c(mode)'" "`c(graphics)'" ""`` / `display "M17 display_on=" r(on)` / ``_dash_browser_wanted, spec(`"{}"')`` / `display "M17 open=" r(open) " nobrowser=[$dash_nobrowser]"` | M17 |
  | A13 | py | `def _t51_post():` / `    import IPython.display as d` / `    print("M9-post-text")` / `    d.display(d.HTML("<i>M9-post-html</i>"))` / `get_ipython().events.register("post_execute", _t51_post)` | M9 |
  | A14 | %%stata | `display "M9-a"` / `twoway scatter mpg weight, title("M9 graph")` / `display "M9-b"` | M9 |
  | A15 | %%stata | `global t51_before "ran"` / `global t51_after` / `display "M9e-a"` / `twoway scatter mpg weight, title("M9e graph")` / `nosuchcommand_t51` / `global t51_after "ran"` / `display "M9e-b"` | M9 on error; P4-2 (D-51-01.i) |
  | A16 | py | `get_ipython().events.unregister("post_execute", _t51_post)`; `del _t51_post`; `import sfi`; `print("P4-2 before=[" + sfi.Macro.getGlobal("t51_before") + "] after=[" + sfi.Macro.getGlobal("t51_after") + "]")`; `print("A16 unregistered")` | M9; P4-2 |
  | A17 | %%stata | `twoway scatter mpg weight, saving("<T>/work/m10.gph", replace)` / `display "M10 done"` | M10 |
  | A18 | %%stata | `graph drop _all` / `display "A18"` | cleanup |
  | A19 | py | a function `_t51_cleanup(lines)` that, when `lines[0].startswith("%%stata")`, records `lines[0]` in `builtins._t51_seen`, removes `" -t51probe"` from `lines[0]` and replaces `"M11-raw"` by `"M11-rewritten"` in the other lines, else returns `lines`; `_t51_cleanup.has_side_effects = True`; `get_ipython().input_transformers_cleanup.append(_t51_cleanup)` | M11 |
  | A20 | %%stata -t51probe | `display "M11-raw"` / `display "A20"` | M11 |
  | A21 | py | `print("M11 seen=" + repr(__import__("builtins")._t51_seen))`; `get_ipython().input_transformers_cleanup.remove(_t51_cleanup)`; `del _t51_cleanup` | M11 |
  | A22 | %%stata | ``display "M12 python_exec=[`c(python_exec)']"`` / `python: print("M12 sys.executable=" + __import__("sys").executable)` / `python query` | M12 |
  | A23 | py | read `<T>/work/m4.html`; build D-51-01.f's frame at 640 x 480 with title `Trial one` and the covered line `dash graph "Trial one", saved to <T>/work/m4.html.  Trust this notebook to see it: in Notebook 7, File > Trust Notebook; in JupyterLab, Trust Notebook in the command palette.` (the index's exact text, D-51-01.j); `display({"text/html": frame, "text/plain": 'dash graph "Trial one", saved to <T>/work/m4.html.  Open the notebook in Jupyter, or the saved page in a browser, to see it.'}, raw=True)`; print `M6 page_bytes=<n> escaped_bytes=<n>`; delete the names it made | M5, M6, M16 |
  | A24 | py | the same for `<T>/work/m4b.html`, title `Trial build` | M5 (a build page) |

  Notebook B (`trial51b.ipynb`), a second kernel: B01 as A01 with `config.init("mp", splash=False)`; B02 as A03; B03 as A04; B04 as A22 (tags M1b, M12b). Notebook-size probe (M6): the driver also writes `<T>/m6-0.ipynb`, `<T>/m6-1.ipynb` and `<T>/m6-5.ipynb`, copies of A with A23's output repeated 0, 1 and 5 times, and records each file's bytes.
- **TR-51-01.9 The Chrome probe** (`probe_chrome.py`). A subclass of `range_probe.RangeProbe` that overrides `__enter__`'s wait (its `_READY_JS` needs Bokeh in the top page, which an nbconvert page has not; wait instead for `document.readyState === 'complete'`), enables `Log.enable` and `Target.setAutoAttach({"autoAttach": true, "waitForDebuggerOnStart": false, "flatten": true})`, sets `Browser.setDownloadBehavior` to allow into `<T>/dl`, and records `Runtime.executionContextCreated` (context id, `auxData.frameId`, `auxData.isDefault`, session id), `Runtime.exceptionThrown`, `Runtime.consoleAPICalled` of type `error` and `Log.entryAdded` of level `error`, each with its session and context. For each `iframe[srcdoc]` of the top page it finds the frame's default context (in-process frame) or its attached target's session (out-of-process frame) and records which; in that context it evaluates: `!!window.Bokeh && Bokeh.documents.length > 0`; the number of visible canvases found by walking shadow roots (responsive_probe.py:74-77's walk); `(() => { try { localStorage.length; return "ok" } catch (e) { return e.name } })()`; the canvas width before and after the top page sets that iframe's `style.width = "900px"` (resize); and the SaveTool download (`Bokeh.documents[0]` models whose type is `SaveTool` and that have a `filename`, the first one's `do.emit(undefined)`, as test_csp_browser.py:618-636 does), then whether a `.png` appears in `<T>/dl` within 10 s. In the top page it evaluates, per iframe, whether `document.elementFromPoint` at the centre of the covered `span` returns that iframe. Errors are reported per frame; the top page's own errors (the lab template loads require.js and MathJax from a CDN, nbconvert `HTMLExporter.require_js_url`/`mathjax_url`) are listed separately and do not count. M15 (D-51-01.k, R1-28): `<T>/m15-1.html` and `<T>/m15-20.html` (synthetic notebooks with A23's output 1 and 20 times, exported, no kernel) are each loaded: seconds from `Page.navigate` until every iframe has a canvas (100 ms polls), and the errors recorded per frame. No heap or process-memory reading. Output: `<T>/chrome.json`.
- **TR-51-01.10 M14, M16 off-browser.** M14: `shutil.which("quarto")`; when found, `quarto render <T>/trial51-executed.ipynb --to html --output-dir <T>/quarto` (no `--execute`, no server) and the Chrome probe on its page; when absent, trial-run.md says so, and the maintainer checks Quarto only if they use it (index P4-7, R1-34); if nobody checks it, the M14 row's Answer reads `nbconvert tested; Quarto expected to work (not checked)`, which 51-08's help repeats. nbviewer is not run (it would send the notebook to an outside service). M16: counts of `localStorage`, `sessionStorage`, `indexedDB` and `document.cookie` in `<T>/work/m4.html` and in dash_render.py, with the first three matching line numbers of dash_render.py.

## Boundaries

- No edit to dash.ado, dash_render.py, dash_setup*.ado/.py, help files, the Makefile, conftest or any file another WP-51 section owns. No `dash_magic.py`.
- No Jupyter server, no web server, nothing under `/` but the three slot folders stata_slot.sh already uses; no `jupyter trust` (the maintainer trusts), no `config.set_*(..., perm=True)`, no `python set exec`, no `graph set`, no pip.
- No Firefox or Safari driven by the agent (R14); Chrome headless only.
- Banned topics (R14): no heatmap, sunflower, matamatrix or Stata editions in any file or message.

## Stata truth

None in W0: the truth script holds only the template's S00 (Q5100-1). The trial's Stata runs go through pystata in `.venv-notebook` (CLAUDE.md rule 9 as amended 18nov2026), holding all three slots (D-51-01.a). W0's S00 run goes through `scripts/stata_slot.sh` with BRIEF's two-line driver.

## TDD test stubs

- Test: test/test_cscript_hygiene.py::TestTheWpTruthScripts::test_the_block_reader -- new rows: `block("S03", "NB-1: rewriter")` read with wp `"51"` passes; `block("S02", "AX-4: ticks")` with wp `"51"` gives `names no WP-51 item`; `block("S02", "NB-1: x")` with wp `"47"` still passes the reader (GAPS4-shaped; the section check refuses it).
- Test: test/test_cscript_hygiene.py::TestTheWpTruthScripts::test_each_block_names_a_row_of_its_own_section[test_wp51_truth.cscript] -- runs (the widened glob), passes with S00 only; a hand-check in 51-01-03 confirms a `* ==== S04 NB-1: x ====` block would be reported `names NB-1, an item of section 03` (not committed).
- Test: test/test_cscript_hygiene.py::TestTheWpTruthScripts::test_the_scaffold_is_in_order / test_every_block_is_gated_timed_closed_and_in_section_order / test_every_script_keeps_the_templates_head_and_tail -- each gains the `[test_wp51_truth.cscript]` parameter and passes.
- cscript: Q5100-1 (template S00) in test/test_wp51_truth.cscript -- PASS.
- Pins moved (R10): the four rows of Evidence's table.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| the script, its frame and heads | pytest test_cscript_hygiene.py | test/templates/wp_truth_template.cscript | make test |
| registration and shards | pytest test_cert_shards.py, test_cert_verdict.py; `cert_shards.py check` | run_all_cscripts.do | make test |
| CHANGELOG lists | pytest test_tracking_documents.py, test_tracker_accuracy_p16.py | CHANGELOG.md | make test |
| root files | pytest test_packaging.py | git index | make test |
| S00 | cscript Q5100-1 via stata_slot.sh | -- | cert |
| M1-M17 | the trial notebooks under pystata, nbconvert, headless Chrome | `<T>` | none (throwaway) |
| front-ends | the maintainer, by hand | `<T>/maintainer/` | none |

Acceptance criteria:
- **AC-51-01.1** `python3 -m pytest test/test_cscript_hygiene.py test/test_cert_shards.py test/test_cert_verdict.py test/test_packaging.py test/test_tracking_documents.py test/test_tracker_accuracy_p16.py -q -n0` passes under `/opt/anaconda3/bin/python3` and `/opt/homebrew/bin/python3.14`; the WP-51 script's S00 prints `test_wp51_truth: ALL CHECKS PASSED`.
- **AC-51-01.2** trial-run.md's Answers table has 17 rows, each with an Observed value or `maintainer check`, and every `differs` row names an `A-n` that exists under Proposed amendments.
- **AC-51-01.3** `<T>/opened.log` is absent or empty; `ls ~/Library/Jupyter/runtime` lists no file newer than the trial's start; stata19.rc's `pyexec_64` line is the same before and after.

## Tasks

**Commit boundary.** Commit 1 `Add the WP-51 truth script and changelog heading (WP-51 W0)`: 51-01-01..05. Commit 2 `Record the notebook trial run's answers (WP-51 W0)`: 51-01-06..09 (trial-run.md only). Commit 3 `Record the maintainer's notebook checks (WP-51 W0)`: 51-01-10..11 (trial-run.md only). Index amendments the maintainer accepts are written into index.md by the orchestrator, not by this section.

```xml
<task type="auto" id="51-01-01">
  <name>Pull, record the base, run impact</name>
  <files>none</files>
  <action><![CDATA[In the main checkout on s3-bugs confirm the index's W0.0 commit exists: `git log -1 --format=%s -- .ultraplan/sections/index.md` prints `Plan WP-51: twoway in Jupyter notebooks` (or a later plan commit), and `git status --short .ultraplan .ultraplan-archive-20261118 .gitignore CLAUDE.md` prints nothing (the root `PhilSchummSuggestion.md` deletion is W0.4's and stays unstaged until 51-01-04); if either fails, stop and ask the orchestrator to make the W0.0 commit first (this section never commits planning files). Then run `git merge --ff-only main` (W0.1; main is an ancestor of s3-bugs at 4c7346ad, so this is a no-op unless main moved) and record `git rev-parse HEAD` as the base in <scratch>/51-01-base.txt. Run `node .gitnexus/run.cjs impact "_wp_blocks" --direction upstream --repo .` and the same for `test_each_block_names_a_row_of_its_own_section`; save both to <scratch>/51-01-impact.txt and note any HIGH or CRITICAL risk for the hand-back. Run `df -h "$TMPDIR"` and stop if under 20 GB free.]]></action>
  <verify><![CDATA[the W0.0 subject is found and git status prints nothing for the planning paths; <scratch>/51-01-base.txt holds a 40-hex sha; the impact file exists]]></verify>
  <done>The base is recorded and the edit's blast radius is known.</done>
</task>

<task type="auto" id="51-01-02">
  <name>Create and register the truth script</name>
  <files>test/test_wp51_truth.cscript, test/run_all_cscripts.do, test/test_cert_shards.py</files>
  <action><![CDATA[Apply TR-51-01.1 and TR-51-01.2 in that order (the runner block first: `cert_shards.py add` refuses a script the runner does not register). Then TR-51-01.3: move the three count pins and the comment, each with its `# old -> new` text, in test/test_cscript_hygiene.py:322-323, test/test_cert_shards.py:56 and :747, test/test_cert_verdict.py:313-314.]]></action>
  <verify><![CDATA[`diff <(sed 's/@@WP@@/51/g' test/templates/wp_truth_template.cscript) test/test_wp51_truth.cscript` -> no output; `/opt/homebrew/bin/python3.14 scripts/cert_shards.py check` -> exit 0, no output; `grep -c "test_wp51_truth.cscript" test/run_all_cscripts.do` -> 9 or more (row, secs line, block); `/opt/anaconda3/bin/python3 -m pytest test/test_cert_shards.py test/test_cert_verdict.py -q -n0` -> pass]]></verify>
  <done>The WP-51 script exists, is registered with a shard row and a seconds line, and the pins count it.</done>
</task>

<task type="auto" id="51-01-03">
  <name>Teach the reader WP-51's heads</name>
  <files>test/test_cscript_hygiene.py</files>
  <action><![CDATA[Apply TR-51-01.4: widen `_WP_TRUTHS`, add `_W51_HEAD` and `WP51_ITEMS` after `_W_HEAD` (:1253), give `_wp_blocks` the `head=None, row=None` defaults, and branch `test_each_block_names_a_row_of_its_own_section` for wp 51. Add the three rows of "TDD test stubs" to `test_the_block_reader`'s loop (the good WP-51 text built with its own `block()` helper whose gate reads `WP51_ONLY`/`w51_run`). Hand-check (not committed): append a fake `* ==== S04 NB-1: x ====` block to a copy of the script in <scratch> and call `_wp_blocks` and the section check on it from a two-line script; it must report `names NB-1, an item of section 03`.]]></action>
  <verify><![CDATA[`/opt/anaconda3/bin/python3 -m pytest test/test_cscript_hygiene.py -q -n0` -> pass, and `-k wp51 --collect-only -q` lists the test_wp51_truth.cscript parameters of the four parametrized tests; the hand-check prints the expected line]]></verify>
  <done>WP-51 blocks are read with NB/TL heads checked against their owning sections.</done>
</task>

<task type="auto" id="51-01-04">
  <name>Add the heading; drop the moved file</name>
  <files>CHANGELOG.md, test/test_packaging.py</files>
  <action><![CDATA[Apply TR-51-01.5 (PD-51.11's exact sentence) and TR-51-01.6. Grep the new text for heatmap|sunflower|matamatrix|edition (R14): none.]]></action>
  <verify><![CDATA[`grep -n "^### New in WP-51$" CHANGELOG.md` -> one line, directly above a blank line and the lead sentence, and above `### Fixed in WP-50`; `git diff --cached --name-status` shows `D PhilSchummSuggestion.md`; `/opt/anaconda3/bin/python3 -m pytest test/test_packaging.py test/test_tracking_documents.py test/test_tracker_accuracy_p16.py test/test_pkg_metadata.py -q -n0` -> pass]]></verify>
  <done>CHANGELOG has WP-51's heading and the package root holds only allowed files.</done>
</task>

<task type="auto" id="51-01-05">
  <name>Run W0's tests and S00; commit</name>
  <files>none</files>
  <action><![CDATA[Run the AC-51-01.1 pytest command under both interpreters (`/opt/anaconda3/bin/python3 -m pytest ... -q -n0`, then `/opt/homebrew/bin/python3.14 -m pytest ... -q -n0`). Run S00: `printf 'cd "%s/test"\nglobal dash_nobrowser 1\ndo "%s/test/%s"\n' "$PWD" "$PWD" test_wp51_truth.cscript > <scratch>/run_wp51.do` then `WP51_ONLY=S00 sh scripts/stata_slot.sh <scratch> <scratch>/run_wp51.do` and read <scratch>/run_wp51.log. Run `node .gitnexus/run.cjs detect-changes --scope all --repo .` (rerun on partial or truncated). Stage exactly: test/test_wp51_truth.cscript, test/run_all_cscripts.do, test/test_cert_shards.py, test/test_cert_verdict.py, test/test_cscript_hygiene.py, CHANGELOG.md, test/test_packaging.py and the root deletion. Commit `Add the WP-51 truth script and changelog heading (WP-51 W0)` with a body listing the moved pins (`Pin: test/test_cscript_hygiene.py:323 84 -> 85` and the other two). Grep the message for claude|anthropic before and after.]]></action>
  <verify><![CDATA[both pytest runs pass; the log ends with "test_wp51_truth: ALL CHECKS PASSED" and has no `r(` line; `git show --stat HEAD` lists the eight paths; grep count 0]]></verify>
  <done>W0 (W0.1-W0.5) is committed on s3-bugs.</done>
</task>

<task type="auto" id="51-01-06">
  <name>Prepare the trial folder and slot hold</name>
  <files>none</files>
  <action><![CDATA[Create <scratch>/trial51/hold_slots.sh (D-51-01.a), make_trial.py and probe_chrome.py (TR-51-01.7..9) and set T=/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial51/<yyyymmdd-hhmm>. make_trial.py's first step builds <T>/{kernels/dash-nb,statatmp,ipython,runtime,data,config,bin,work,dl,maintainer} and the kernelspec and stubs of D-51-01.b; it then exits with `--prepare-only`. Record `grep pyexec ~/.stata19/console/stata19.rc` to <T>/rc-before.txt. Record versions to <T>/env.txt with `<repo>/.venv-notebook/bin/python -c` printing sys.version, IPython, ipykernel, jupyter_client, nbclient, nbformat, nbconvert and bokeh `__version__`, plus `sed -n 1p <repo>/.venv-notebook/pyvenv.cfg`, and the Chrome version from `responsive_probe.find_chrome()` run with `--version`.]]></action>
  <verify><![CDATA[`<repo>/.venv-notebook/bin/python <scratch>/trial51/make_trial.py <repo> <T> --prepare-only` -> exit 0; <T>/kernels/dash-nb/kernel.json's argv[0] is <repo>/.venv-notebook/bin/python and env.STATATMP ends with "/"; `sh <T>/bin/open x` appends "x" to <T>/opened.log (then delete the log); env.txt and rc-before.txt exist]]></verify>
  <done>The trial's isolated kernel, stubs and folders are ready.</done>
</task>

<task type="auto" id="51-01-07">
  <name>Run the trial notebooks under pystata</name>
  <files>none</files>
  <action><![CDATA[Run `sh <scratch>/trial51/hold_slots.sh <repo>/.venv-notebook/bin/python <scratch>/trial51/make_trial.py <repo> <T>` (notebooks A and B of TR-51-01.8, the M6 copies, the HTML export and results.json). It refuses to start while pgrep finds a Stata, cert, gate or pytest run: then wait for it to end, never run beside it. If a cell hangs past its timeout, record the cell and the kernel's last output and go on to 51-01-08 with what ran. Afterwards record `grep pyexec ~/.stata19/console/stata19.rc` to <T>/rc-after.txt and `ls -lt ~/Library/Jupyter/runtime | head -3` to <T>/runtime-check.txt.]]></action>
  <verify><![CDATA[<T>/trial51-executed.ipynb and <T>/trial51b-executed.ipynb exist with an output on every %%stata cell; results.json has keys A01..A24 and B01..B04; A09's output has one `M8 capture|quietly|noisily <w> rc=` line per word; A16's output holds a `P4-2 before=[` line; <T>/opened.log is absent or empty; rc-before.txt and rc-after.txt are identical; runtime-check.txt shows no file dated after the trial started]]></verify>
  <done>Both trial notebooks ran under pystata on .venv-notebook with no browser opened.</done>
</task>

<task type="auto" id="51-01-08">
  <name>Probe exports in headless Chrome</name>
  <files>none</files>
  <action><![CDATA[Run `<repo>/.venv-notebook/bin/python <scratch>/trial51/probe_chrome.py <repo> <T>` (TR-51-01.9) on <T>/trial51.html and the two M15 pages (m15-1.html, m15-20.html; D-51-01.k), then TR-51-01.10 (M14 Quarto check, M16 greps). Copy for the maintainer into <T>/maintainer/: trial51-executed.ipynb as trial51-maintainer.ipynb, trial51.html, m15-20.html, and README.txt listing the checks of 51-01-10 with their steps.]]></action>
  <verify><![CDATA[<T>/chrome.json has one entry per page with, per iframe: route (in-process or out-of-process), bokeh, canvases, storage, resize widths, download, covered, errors; the top page's errors listed apart; the two M15 entries hold seconds and per-frame errors and no heap or RSS key; <T>/maintainer holds the four files]]></verify>
  <done>The embedded page's behaviour in Chrome and the size and load costs are measured.</done>
</task>

<task type="auto" id="51-01-09">
  <name>Write trial-run.md; commit the record</name>
  <files>.ultraplan/research/trial-run.md</files>
  <action><![CDATA[Write the file in D-51-01.g's format from results.json, chrome.json, env.txt and the M6 sizes. Answers rows, each Answer a short value: M1 (same sys.modules, shell class, kernel present; also B's), M2 (where the M2-html output sits relative to M2-before and M2-after: same cell, order), M3 (c(mode), c(graphics), c(console)), M4 (`_dash*` names left in user_ns per route, main_is_user_ns, `_dash*` modules), M5 (Chrome: bokeh, canvases, resize, download, covered; front-ends: maintainer check), M6 (page bytes, escaped bytes, ipynb bytes for 0/1/5 pages, bytes per page), M7 (M7a=3, M7b, M7c printed; M7e's value: does a local survive the cell, i.e. include scope), M8 (per spelling under pystata: the rc pair and whether its zz51 line printed, read by D-51-01.h's effect rule, never by rc alone; which on/off/status), M9 (order of M9-a, M9-b, the SVG, M9-post-text, M9-post-html in A14; in A15: the error output, whether an SVG appeared, where post_execute's output sits relative to the error output; A16's `P4-2 before=[ran] after=[]` line, which index P4-2 needs), M10 (an SVG for A17 or not), M11 (seen line; whether -t51probe was stripped before pystata and M11-rewritten printed), M12 (c(python_exec) vs sys.executable under splash True and False; python query's executable line), M13 (maintainer check: VS Code save tool), M14 (Quarto: absent -> say so; checked by the maintainer only if they use it, else `nbconvert tested; Quarto expected to work (not checked)`, P4-7; nbviewer not run, outside service), M15 (Chrome: seconds to every canvas and per-frame errors for 1 and 20 pages, D-51-01.k; Firefox and Safari: maintainer check), M16 (grep counts; storage access result in the frame; frame errors), M17 (c(mode), display_on, open with nobrowser, and the conclusion: whether today's code would open a browser in a kernel without the global). For each row compare with the index (M1 with PD-51.6's call-time resolution and [I §1.7]; M2/M9 with M9, PD-51.6, P4-2 and P4-10 (in a plain `%%stata` cell the post_execute output sits after the error, A-51-04.7); M3/M17 with PD-51.7; M4 with PD-51.13; M5/M12 rulings; M6 with M12; M7/M8 with PD-51.3 and P4-3; M10 with M3; M11 with PD-51.5; M12 with PD-51.14; M16 with M11's sandbox) and write `agrees` or an A-n. Fill the Maintainer checks table with Result `pending`. Commit only this file: `Record the notebook trial run's answers (WP-51 W0)`; grep the message for claude|anthropic.]]></action>
  <verify><![CDATA[the Answers table has rows M1..M17 in order; every `differs: A-n` has its A-n entry; `git show --stat HEAD` lists only .ultraplan/research/trial-run.md; grep count 0]]></verify>
  <done>The trial's answers and proposed amendments are recorded and committed.</done>
</task>

<task type="checkpoint" id="51-01-10">
  <name>Maintainer checks front-ends and amendments</name>
  <files>none</files>
  <action><![CDATA[Ask the maintainer to: (1) open <T>/maintainer/trial51-maintainer.ipynb in JupyterLab 4 and Notebook 7 (their own server) BEFORE trusting it and say what shows where the A23/A24 frames are (expected: the covered line, R-C1); (2) trust it themselves (Notebook 7: File > Trust Notebook; JupyterLab 4: Trust Notebook in the command palette) and say whether the Trust command is where the covered line says in each front-end (R1-32, R2-2), then check that both frames render at 640 x 480, scroll sideways in a narrow window, hover and zoom work, and the toolbar's save button downloads a PNG (M5), that the frames survive scrolling away and back (R-C3 windowing on 4.4.7), and, after switching JupyterLab to its dark theme, that each frame keeps the graph's own colours on its white background (M15, R1-33); (3) open it in VS Code, trusted workspace: render, and whether the save button saves a PNG, opens a dialog or does nothing (M13); (4) Quarto (P4-7, R1-34): if they use Quarto, `quarto render trial51-maintainer.ipynb --to html` and open the result (M14); if they do not, say so, and M14 stays `nbconvert tested; Quarto expected to work (not checked)`; (5) open m15-20.html in Firefox and Safari: the time until all 20 graphs show, and any graph that does not (M15; no memory reading, R1-28); (6) rule on each proposed amendment A-n (accept, change, reject).]]></action>
  <verify><![CDATA[the maintainer's answer for each of (1)-(6), including the Trust command's place in both front-ends, the dark-theme result and the Quarto answer]]></verify>
  <done>The maintainer has checked the front-ends and ruled on every amendment.</done>
</task>

<task type="auto" id="51-01-11">
  <name>Record the maintainer's results; commit</name>
  <files>.ultraplan/research/trial-run.md</files>
  <action><![CDATA[Write the maintainer's answers into the Maintainer checks table (Result column, with the date) and each amendment's ruling after its entry (`Ruled <date>: accepted | changed to "<text>" | rejected`). Hand the accepted amendments to the orchestrator for index.md (this section does not edit index.md). Commit only trial-run.md: `Record the maintainer's notebook checks (WP-51 W0)`; grep the message for claude|anthropic. If the maintainer found the Trust command elsewhere than the covered line says, hand that to the orchestrator as an A-n against the index's covered line. Leave <T> in place (the maintainer reopens it for G3); the index's WE.7 removes /Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/_trial51/ after G3 (R1-22). Delete <scratch>/trial51.]]></action>
  <verify><![CDATA[no Result cell reads `pending`; every A-n carries a ruling; trial-run.md's header line names the run folder and says "removed at WE.7"; `git show --stat HEAD` lists only trial-run.md; grep count 0]]></verify>
  <done>Batch 51.0 is closed and batch 51.1 may start on the ruled index.</done>
</task>
```

## Section completion criteria

- Three commits `(WP-51 W0)`; `test_wp51_truth.cscript` registered (runner block 86, shard row, seconds line) with S00 passing; pins at 85/85/82; `_W51_HEAD`, `WP51_ITEMS` and the widened `_WP_TRUTHS` in place; CHANGELOG heading and lead sentence; `_ROOT_ALSO` without the moved file.
- trial-run.md answers M1-M17 in the fixed format (M8 by effect, P4-3; M15 as load time and frame errors for 1 and 20 pages, R1-28; the P4-2 global read after an error), with the maintainer's front-end results (the Trust command's place in Notebook 7 and JupyterLab, the dark theme, Quarto or its absence) and a ruling on every amendment.

## Notes

- **Traps.** (1) `cert_shards.py` imports its sibling `cert_verdict`, so run it as `/opt/homebrew/bin/python3.14 scripts/cert_shards.py`, never under `-I` (which drops the script's folder from sys.path). (2) `add` rebalances every row; the diff of the table is large and expected. (3) A single-line `%%stata` cell goes to pystata's Command-window path, not `include` ([I §1.1]); every trial Stata cell has at least two lines for that reason. (4) `python:` one-liners in trial cells bind no name (`__import__` chains), so M4 measures dash's names only. (5) The post_execute callback of A13 fires after every later cell until A16 removes it; its output in A13 and A14..A16 is expected. (6) A15 fails on purpose (`allow_errors=True`). (7) `config.init` may be called once per process: notebook B is a separate kernel. (8) Never run `jupyter trust`: trust is the maintainer's act (step (2) of 51-01-10). (9) 51-04 later creates `test/test_notebook.cscript` and moves the same three pins again (85 -> 86, 85 -> 86, 82 -> 83).
- **Merge rules touched:** R1 (W0 creates and registers the script), R10 (count pins), R14 (banned topics; Chrome only).
- **Commit-body line forms:** `Pin: test/test_cert_verdict.py:314 81 -> 82 -- test_wp51_truth.cscript (WP-51 W0)`.

- **Phase 4 review (18nov2026) applied here:** W0.0 (51-01-01 checks it; R1-11), P4-2 (D-51-01.i, A15/A16), P4-3 (D-51-01.h, A09), P4-7 and R1-34 (TR-51-01.10, 51-01-10 step 4), P4-10 (51-01-09's M9 comparison), R1-22 (WE.7 removes the trial folder; 51-01-11), R1-28 (D-51-01.k, TR-51-01.9), R1-32/R2-2 (D-51-01.j, A23, 51-01-10 step 2), R1-33 (51-01-10 step 2's dark theme).  Trap 9's 86/86/83 agrees with R1-4.

### Proposed index amendments

- **IA-51-01.1 (W0.2 is incomplete).** *Accepted (index, Phase 4).* Two more edits are needed for the new script to be registered and checked: `_WP_TRUTHS`'s pattern (test_cscript_hygiene.py:1371) must admit `5[0-9]`, or no hygiene test reads test_wp51_truth.cscript; and the runner's block-seconds block needs `// secs test_wp51_truth.cscript S00 1`, because test_cert_shards.py:744-753 requires a line for every template-made script and `cert_shards.py add` writes only the shard row. Both are in TR-51-01.2 and TR-51-01.4.
- **IA-51-01.2 (no planning commit).** *Replaced by the index's W0.0 (Phase 4, R1-11): the orchestrator makes the commit after the maintainer approves the plan; 51-01-01 checks it.* The plan files are uncommitted (`.ultraplan/` edits, the untracked `.ultraplan-archive-20261118/` and research reports, `.gitignore`'s `.venv*/` line, CLAUDE.md's rule 9 amendment). The index names no commit for them. Proposed W0.0: the orchestrator commits them as `Plan WP-51: twoway in Jupyter notebooks` before 51-01-01, with the maintainer's approval for CLAUDE.md; W0's commit then stages only its own paths and the root deletion (W0.4).
- **IA-51-01.3 (M17).** *Accepted (index, Phase 4).* "With `$dash_nobrowser` set, read `r(open)` only" cannot answer whether a browser would open, since the global alone makes `r(open)` 0 (dash.ado:12326). The trial also reads the pure `_dash_display_on`'s `r(on)` (D-51-01.e); it opens nothing.
