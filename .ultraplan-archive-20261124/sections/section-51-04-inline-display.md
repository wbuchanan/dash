# Section 51-04: Inline display in a kernel, the decider and the end-of-cell rule

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: NB-3, NB-4 · Risk: red · Batch: 51.1 · Depends on: 51-01 · Blocks: 51-05, 51-06, 51-07 · Tasks: 11, 2 commits · Case-id prefix: Q5104

## Overview

**What is missing today.**  Under pystata, Stata's `python:` runs in the kernel's own interpreter [I §1.7], and `c(mode)` is not "batch" [C §9, trial M3/M17].  So every `dash scatter ...` typed in a notebook cell, and every `dash build`, opens the operating system's browser on the machine that runs the kernel (a remote hub included) and shows nothing in the notebook.  `dash serve` does the same and then holds the cell.  dash also leaves names in Python's `__main__`, which under pystata is the user's notebook namespace (trial M4): `_dash_M`, `_dash_sp`, `_dash_tp`, `_dash_wsp`, …, and it rebinds `sys`, `os`, `sfi`, `importlib` and `packaging` there, over any variable of the user's with those names.

**What will be true after.**
- **NB-3.**  In any IPython kernel, a dash page is shown in the cell's output instead of a browser.
  - It is the saved page itself, byte for byte, inside a sealed `<iframe srcdoc>` (PD-51.8, M11) at the graph's own size (M15), titled from the graph's or the build's title.
  - The decision is one pure ado program, `_dash_notebook_wanted`, asked at both call sites before today's deciders (PD-51.7).  `nodraw`, pystata's `-nogr` and `set graphics off` show nothing and open nothing; `saving()` does not suppress the frame; `$dash_nbdisplay=browser` restores today's behaviour.
  - A bad `$dash_nbdisplay` is refused at the start of the command by `_dash_nbdisplay_check`, before any run folder exists (P4-11).
  - `dash serve` is refused in a kernel with the index's line (P4-5).
  - Every dash command leaves `__main__` as it found it: dash's names are popped, and a user's own `os`, `sys` or `_dash_x` is put back (P4-13).
  - Outside a kernel nothing changes: same decisions, same pages, same printed lines.
- **NB-4.**  Pages are queued during the Stata run and shown after the cell finishes (PD-51.6, M9): the cell's last unnamed graph only, then every `dash build` page in order; the queue empties.
  - Each frame carries the covered line, which shows alone where the iframe is stripped (an untrusted notebook, R-C1), and a `text/plain` alternative for exports and GitHub (M12).
  - `$dash_nbdisplay=text` shows one line only, as `text/plain` and as an escaped `text/html` `<div>` (R1-12).
  - In a kernel (embed and text modes) only a page the user named prints `dash: dashboard saved to <path>`; the temporary-preview lines are not printed (P4-6).  `_dash_result`'s "graph export writes the graph in Stata's Graph window…" note is not printed in a kernel (P4-12).

**Test order and commit rule.**  Two commits, `(WP-51 NB-3)` then `(WP-51 NB-4)`.
- NB-3: 51-04-01 writes NB-3's failing tests (pytest red by ImportError/AttributeError, cscript red by "unrecognized command"), saved, no commit.  51-04-02..04 implement; 51-04-05 commits.
- NB-4: 51-04-06 writes NB-4's failing tests; 51-04-07..09 implement and run the cases; 51-04-10 checks the frame in headless Chrome and commits.
- 51-04-11 hands back.

### Section decisions (binding on the executor)

- **D-51-04.a The renderer runs in a fresh `__main__`; the state lives in the export module.**  `_dash_do_render` runs dash_render.py through `_dash_xm._dash_run_renderer`, which executes the file in a NEW module each render (dash_render.py `_dash_run_renderer`, "Each run still executes in a new `__main__` module").  Module state set by `_dash_main_body`'s own globals is therefore lost after the render.  So `_dash_main_body` writes the frame facts into `sys.modules["_dash_render_export"]._DASH_NB_STATE["last"]`, resolved at call time, and only when that module exists and `_dash_nb_kernel()` is true.  The queue (`_DASH_NB_STATE["queue"]`) lives there too; the ado reaches it through `sys.modules["_dash_render_export"]`, never through a name bound in `__main__`.
- **D-51-04.b Frame size.**  New helper `_dash_nb_measure(renderer, output_path) -> dict` (A-51-04.2, accepted) walks `renderer._last_layout_root` (each model's `children`; a gridplot child tuple's first item; a `Tabs`' `tabs[*].child`) and collects the models carrying `_dash_nominal_px` (set by `_dash_apply_figure_size`, dash_render.py ~31499).  Let `spec = renderer.master_spec`, `graphs = spec.get("graphs", [])`, `kpis`, `filters` = `spec.get("build_options", {}).get("filters")`.
  - **Fixed page:** exactly one such model, its `sizing_mode == "fixed"` (an `xsize()`/`ysize()` box), no KPI, no filter and no build title.  Then `width = W + _DASH_NB_CHROME_PX`, `height = H + _DASH_NB_CHROME_PX`, `per_width = 0.0` (R1-29: the body's 8 px margins widen the page as they heighten it, so the iframe never scrolls sideways inside).
  - **Stretching page** (everything else, the default one-line graph included): `width = None`; `per_width = rows * max(H_i / W_i) / cols`, where `(rows, cols)` is `build_options["layout"]` read as two integers ("1 1" when absent or unreadable); `height = _DASH_NB_CHROME_PX + _DASH_NB_HEADER_PX * (title given) + _DASH_NB_HEADER_PX * (subtitle given) + _DASH_NB_KPI_PX * (any KPI) + _DASH_NB_FILTER_PX * (any filter and `filterposition` is not `left`/`right`)`.  The frame's box is then `width:100%;height:0;padding-bottom:calc(<per_width*100>% + <height>px)`: percentage padding is measured against the containing block's width, so the box keeps the page's ratio at any column width (M15 "a stretching page fills the width"), with no script.
  - **A `by()` graph (R2-21).**  `_dash_apply_figure_size` returns early for a `by()` panel ("the array is sized in _dash_layout_cell", dash_render.py ~31512), so no model carries `_dash_nominal_px`.  When none does and a graph's `graph_options` holds `by`, the page is one stretching graph with `per_width = gy / gx`, where `gx`, `gy` are that graph's size in inches as `_dash_apply_figure_size` reads them for a plain graph (its `xsize`/`ysize`, else the scheme's graph size; re-read dash_render.py ~31499-31540 and call the same reader, never a copy of its constants).
  - When no model carries `_dash_nominal_px` and no graph has `by()` (a KPI-only build): `width = None`, `per_width = 0.0`, `height = 600`.
  - The four constants start at `_DASH_NB_CHROME_PX = 16` (the body's 8 px default margin, both sides), `_DASH_NB_HEADER_PX = 40`, `_DASH_NB_KPI_PX = 140`, `_DASH_NB_FILTER_PX = 90`, and are **set from the Chrome measurement of 51-04-10** (the commit body records the measured values).
  - This needs `_dash_nb_frame_html` to take `per_width` (A-51-04.1, accepted: keyword-only, default 0.0, so the index's five positionals are unchanged).
- **D-51-04.c Title.**  `title = build_options["title"]` when given, else, when `len(graphs) == 1`, that graph's `graph_options["title"]`; read as `_dash_graph_text_plain(_parse_textbox_opt(str(raw))[0])`, every run of whitespace (newlines included) folded to one space, stripped, cut to 200 characters.  The iframe's `title` attribute is that text, else `"dash graph"` (M11).
- **D-51-04.d The lines (NB-4; index "Covered line and text fallback", exact).**  One helper, `_dash_nb_lines(title: str, saved: str) -> dict`, returns the three strings; `saved` is `""` when the page was not named.
  - `base` = `dash graph "<title>"` when a title was found, else `dash graph` (A-51-04.3, accepted); then `, saved to <saved>` when `saved` is not empty.
  - `saved` is the path **as dash's `saving` local holds it** (R1-30): the string the ado passed to `_dash_nb_queue`, not its real path.  It is not empty for kind `"build"`, and for kind `"graph"` when `not _dash_chosen_path(path)` (dash_render.py `_dash_chosen_path`: True for a run folder or dash's own `previews/` folder, so False for a `saving()` file).
  - `covered` = `base + ".  Trust this notebook to see it: in Notebook 7, File > Trust Notebook; in JupyterLab, Trust Notebook in the command palette."` (R2-2).
  - `plain` (embed mode's `text/plain`) = `base + ".  Open the notebook in Jupyter to see it."` when `saved` is empty, else `base + ".  Open the notebook in Jupyter, or the saved page in a browser, to see it."` (R2-12).
  - `text` (text mode) = `base + "."` when `saved` is not empty, else `base + " (not kept: give saving() to keep the page)."` (R1-12).  Text mode's bundle is `{"text/plain": text, "text/html": '<div class="dash-nb-text">' + html.escape(text, quote=True) + "</div>"}` (A-51-04.4 as amended by R1-12).
- **D-51-04.e `$dash_nbdisplay` values (P4-11).**  Read by value; exactly `""`, `"text"` or `"browser"`.  New program `_dash_nbdisplay_check` (no arguments) runs in the dispatcher first on the plot route (just before `_dash_plot`) and on the build route (just before `_dash_build`), so before `_dash_tmp_open`, any render and any printed line.  When the value is good it exits at once and runs no Python.  When it is bad and a kernel runs Stata, it prints the index's line `dash: global dash_nbdisplay must be empty, text or browser, not "<value>".` (the value through `_dash_say`, never parsed) and exits 198.  Outside a kernel a bad value is never refused (nothing reads it there).  `_dash_notebook_wanted` refuses the same way when given a bad `nbdisplay()` in a kernel; that refusal is unreachable from the routes (the check ran first) and is kept for direct callers and Q5104-8.  A-51-04.5's text is replaced by the index's.
- **D-51-04.f The printed lines in a kernel (P4-6).**  Local `_nb_in` is 1 when a kernel runs Stata and the decider did not say `browser` (modes embed and text, shown or quiet).
  - One-line form, `_nb_in` 1: a preview prints neither `dash: dashboard saved to <preview>` nor `dash: this page is a temporary preview …`; a `saving()` page prints `dash: dashboard saved to <path>` as today.
  - `dash build`: always named, so it prints `dash: dashboard saved to <path>` as today.
  - `_nb_in` 0 (no kernel, or `$dash_nbdisplay=browser`): every line as today.
  - `_dash_result` (dash.ado ~248) prints its "graph export writes the graph in Stata's Graph window…" note only outside a kernel (P4-12).  Its kernel test is one `python:` line that binds no name (below), run only when a graph is in memory.
- **D-51-04.g Namespace (P4-13).**  dash's `python:` statements leave `__main__` as they found it.
  - The watched names are `sys`, `os`, `sfi`, `importlib`, `packaging`, `_dsl_iu`, `_im` and every name starting `_dash_`.
  - New program `_dash_ns_mark` runs first in the dispatcher, before `_dash_require_deps` (whose probe binds `_dash_dv`): it stores the watched names the user has, with their values, in `__main__` as `_dash_ns0`.  When `_dash_ns0` is already there (a command that stopped with an error left it), it is kept, so the user's values survive that command too.
  - New program `_dash_ns_restore` puts back each watched name `_dash_ns0` holds, pops every other watched name, then pops `_dash_ns0`.  Without a `_dash_ns0` it pops `_dash_*` names only (the old PD-51.13 behaviour).
  - `_dash_py_tidy` calls `_dash_ns_restore` in place of its own pop line; the `kpi` and `clear` routes, which do not call `_dash_py_tidy` (`dash clear` must work without numpy, pandas or bokeh, and `_dash_py_tidy` calls `_dash_require_deps`), call `_dash_ns_restore` after their program.  A-51-04.6's "last line of `_dash_tmp_clear`" becomes the `clear` route's call, because `_dash_tmp_clear` exits early when there is no `dash*` folder and its last line would not run.
  - Lines that run on a refusal path before the restore (`_dash_nbdisplay_check`, `_dash_serve`'s kernel test, `_dash_result`'s kernel test) bind no name: `__import__("sfi").Macro.setLocal(...)`.
  - `_dash_xm` and `_dash_render_export` stay in `sys.modules` (PD-51.13).

## Risk: [red] -- both browser call sites, the dispatcher, the renderer's main path and a new runtime host

**Why.**  Every one-line graph and every build passes the two edited call sites and the dispatcher's new first and last steps; the opener guard of test_packaging reads the call sites' exact text; the renderer's main body gains a hook; and the output runs in a sandboxed iframe in front-ends the suite cannot drive (JupyterLab, Notebook 7, VS Code).

**Risk factors.**
1. Breaking the opener guard (`TestTheBrowserOpener` in test/test_packaging.py ~500-560): one shell line, exactly two `_dash_open_page` calls, each with `_dash_browser_wanted` or `_dash_dashboard_browser` in the 12 code lines before it; `_dash_dashboard_browser, \`nobrowser'` on a line of its own in `_dash_build`.
2. ENV-12 (test/test_env_guards.cscript ~609) asserts the exact list of programs holding a `python:` line and that `_dash_require_python` precedes the first one; test/test_private_files.py::test_each_python_program_calls_dash_require_python_first holds the same rule in pytest.  Six programs change.
3. The module state written from the wrong module (D-51-04.a) silently loses every size and title.
4. A `post_execute` callback bound to a module the loader later replaces (`_dash_xm_load` replaces the module when the file's key changes) reads stale state (PD-51.6; lesson of f8f6c54).
5. The frame's height for stretching pages is computed, not measured in the notebook.
6. The restore puts back a name a later `python:` line of the same command still reads, or pops a user's own name.
7. A new cscript changes three count pins (R1-4).

**Mitigation.**
1. The branch is inserted before the deciders and never between a decider and its opener; 51-04-03 runs test_packaging.py.
2. Each new program calls `_dash_require_python` before its first `python:` line; 51-04-03 and 51-04-08 flip ENV-12's list (R9) and run test_private_files.py.
3. TR-51-04.4 and a pytest that runs `_dash_main_body` through a fake export module.
4. `_dash_nb_hook` registers a callback whose body names no module global (TR-51-04.7); a test replaces `sys.modules["_dash_render_export"]` after registration.
5. D-51-04.b's constants are fitted in headless Chrome (51-04-10) at three widths, a `by()` page included.
6. The restore runs only as a route's last step; `TestNamespace` execs the two lines from dash.ado's text over rows of namespaces; Q5104-10 checks a user's `os` and `_dash_user` survive under the console binary.
7. 51-04-01 moves the three pins with `# old -> new` comments and 51-04-03 runs their files.

## Dependencies

- **Depends on:** 51-01 (W0: `test/test_wp51_truth.cscript`, PD-51.2 head kinds; the trial run's answers M1-M4, M10, M16, M17 in `.ultraplan/research/trial-run.md`).  Re-read trial-run.md first:
  - if M1 or M2 failed, stop and report (the queue still works, but the kernel detection assumes M1);
  - if M3 shows `c(graphics)` off under pystata, stop and report (R1-35): the decider's `set graphics off` rule would hide every graph.
- **Blocks:** 51-05 (calls `_dash_nb_flush` after `%%dash`), 51-06 (`dash notebook` uses `_dash_nb_kernel` and the namespace restore), 51-07 (e2e).
- **Parallel batch 51.1** with 51-02 and 51-03; merge order 51-02, 51-03, 51-04.  Shared files: test/function_test_map.py, test/program_coverage_map.py, CHANGELOG.md and `test/test_wp51_truth.cscript` (union-merged; 51-03's S03 blocks and helpers sit above 51-04's S04 blocks, both above the marker, R1-3); test/run_all_cscripts.do (51-04 adds one run block and one shard row; W0 added the wp51 block).

## Evidence

The one-line call site (dash.ado, `_dash_render_immediate`; re-read, anchors at `4c7346ad`):

```
14331    _dash_xm_load
14332    python: import sys
14333    python: from sfi import Macro as _dash_M
14334    python: _dash_xm = sys.modules["_dash_render_export"]
...
14348    if "`_dash_preview'" == "1" {
14349        _dash_browser_wanted, spec(`"`json_spec'"')
14350        local open_browser = r(open)
14351        _dash_tmp_preview, opened(`open_browser') noted(`_dash_noted')
...
14358    _dash_do_render, spec("`spec_json_path'") data("`data_json_path'") ///
14359        output("`saving_path'") renderpy("`render_py'") `_dash_priv'
14360    _dash_tmp_close, dir(`"`_dash_run'"')
...
14375    if "`open_browser'" == "1" {
14376        _dash_browser_wanted, spec(`"`json_spec'"')
14377        local open_browser = r(open)
14378    }
14379    if "`open_browser'" == "1" {
14383        _dash_open_page, path(`"`saving_path'"')
14384    }
14385    else {
14388        mata: _dash_say("txt", "dash: dashboard saved to ", st_local("saving_path"), "")
14390        if "`_dash_preview'" == "1" {
14391            display as text "dash: this page is a temporary preview that later previews may remove; use saving() to keep it."
```

The build call site (`_dash_build`, ~16823-16836):

```
    else {
        mata: _dash_say("txt", "dash: dashboard saved to ", st_local("saving"), "")
        _dash_dashboard_browser, `nobrowser'
        if r(open) {
            _dash_open_page, path(`"`saving'"')
        }
    }
```

The dispatcher (dash.ado ~165-206): routes `kpi` (no tidy), `image` (+`_dash_py_tidy`), `build` (+`_dash_py_tidy`, `_dash_result`), `clear` (`_dash_clear`, no tidy), `serve` (+`_dash_py_tidy`), then the plot fallthrough (`global dash__uv = string(_caller())`, `_dash_plot`, `_dash_py_tidy`, `_dash_result`).  `_dash_require_deps` runs before routing for every subcommand but `clear` (~114).

`_dash_py_tidy` (dash.ado 222): `_dash_require_python`, `_dash_require_deps`, then `capture python: [globals().pop(_n, None) for _n in ("_dash_saved_argv", "_dash_xm", "_dash_render_ns", "_dash_priv_argv", "_dash_dv", "_dash_serve_ns")].clear()`.  Names other programs bind: `_dash_xm_load` (`_dash_M`, `_dash_rp`, `_dash_st`, `_dash_key`, `_dash_ok`, `_dash_sp`, `_dash_xs`, `_dash_xr`), `_dash_tmp_open` (`_dash_to`), `_dash_tmp_preview` (`_dash_tp`), `_dash_tmp_close` (`_dash_tc`), `_dash_tmp_clear` (`_dash_xp`, `_dash_tcl`), `_dash_render_immediate` (`_dash_wsp`); `import sys` (38 lines), `import sys, sfi` (10), `import sys, os` (8), `import importlib` (3), `import packaging` (2); dash_setup.ado `_dsl_iu`, `_im` (R2-7).

`_dash_result` (dash.ado 248-262): after `quietly graph dir, memory`, `mata: _dash_note("dash: graph export writes the graph in Stata's Graph window, not this dashboard; graphs in memory: ", st_local("_gn"), "")`.

`_dash_serve` (dash.ado 16983): `version 19`, then `_dash_check_utf8`, `_dash_tmp_open` (16998), …, and `_dash_dashboard_browser` before the server starts.

The renderer runs in a new module (dash_render.py `_dash_run_renderer`): `mod = types.ModuleType("__main__") … sys.modules["__main__"] = mod … exec(code, run_globals)`.  `_dash_do_render` pops `_dash_xm` after the run, so code after it re-reads `sys.modules["_dash_render_export"]`.

`_dash_main_body` (dash_render.py ~87868): `renderer = DashRenderer(master_spec_path, data_json_path)` / `html_content = renderer.render()` (~87925) / then the private or plain write.  `render()` keeps `self._last_layout_root` (~80852) and reads `title_text = build.get("title", "")`.  `_dash_chosen_path` (3950) is pure: True for a run folder or `previews/` under dash's root.

Facts: [I §2.3] a `display()` from `post_execute` lands in the same cell, after its text; [I §3] `display_data` counts 0 bytes against the iopub rate limit; [W §2, §7] untrusted JupyterLab strips the iframe and never picks `text/plain`, folium's covered span is the working pattern; [W §5] `allow-downloads` is needed since Chrome 83; [I §1.5] `stconfig["grshow"]`, False under `-nogr`.

### Tests that pin today's behaviour (flip, never delete)

- test/test_env_guards.cscript ENV-12's exact program list (~609): flipped in NB-3 (`_dash_build`, `_dash_nbdisplay_check`, `_dash_ns_mark`, `_dash_ns_restore` join in file order; `_dash_py_tidy` leaves, its line moved to `_dash_ns_restore`) and again in NB-4 (`_dash_result` joins).
- test/test_env_guards.cscript U55-1 (~1417): kept; its name list stays a subset of what the restore pops.
- test/test_cscript_hygiene.py `len(_CSCRIPTS)`, test/test_cert_shards.py:56, test/test_cert_verdict.py's default-tier count: moved by one for `test_notebook.cscript` (R1-4).
- test/test_packaging.py `TestTheBrowserOpener` (~500-660), test_serve_browser.cscript SB-01..SB-38, test_nodraw_honoured.cscript, test_clear_registry.cscript: must pass unchanged (outside a kernel nothing changes).

## User stories

- **US-51-04.1** As a Stata user in a notebook, I want `dash scatter mpg weight` to show its graph in the cell, not open a browser on the server, so that my notebook works on a hub as on my laptop.
- **US-51-04.2** As a Stata user in a notebook, I want the graph at its own size, after the cell's text, so that it reads like Stata's own notebook graphs.
- **US-51-04.3** As a Python-savvy Stata user, I want `%%stata -nogr` and `nodraw` to keep dash's page out of the output, so that the flags I know keep working.
- **US-51-04.4** As a reader of a shared notebook, I want a line where a graph cannot show, so that I know what is missing and how to see it.
- **US-51-04.5** As a Stata user with a large notebook, I want `global dash_nbdisplay text`, so that the file stays small.
- **US-51-04.6** As a Python-savvy Stata user, I want my namespace as I left it after a dash command, so that my `%who`, my `os` and my `sys` stay mine.
- **US-51-04.7** As a Stata user in a notebook, I want only lines that help me under a graph (the file I named, not a temporary preview, and no note about a Graph window that does not exist), so that the cell's output stays short.
- **US-51-04.8** As a Stata user on a hub, I want `dash serve` to stop with a clear line in a notebook, so that it never holds my cell or opens a browser on the server.

## Business requirements

- **BR-51-04.1** Outside a kernel, every decision, page byte and printed line is as before.
- **BR-51-04.2** In a kernel, no browser opens unless `$dash_nbdisplay` is `browser`; the page shown is the saved page itself, unchanged.
- **BR-51-04.3** `nodraw`, `-nogr` and `set graphics off` show nothing and open nothing; `saving()` still shows the frame.
- **BR-51-04.4** The frame is sealed (scripts, downloads, pop-ups only), titled, at the graph's own size; a stretching page, `by()` graphs included, fills the column at its own ratio; a fixed page shows whole, with no sideways scroll inside the frame; too wide scrolls sideways outside it.
- **BR-51-04.5** After a cell: its last unnamed graph, then every build page, in order; never more; a cell with none shows nothing extra.
- **BR-51-04.6** Each frame carries the index's covered line and `text/plain` line, exactly; text mode shows the index's one line.
- **BR-51-04.7** After any dash command that ends without an error, `__main__` holds the same names with the same values as before it, for every watched name.
- **BR-51-04.8** In a kernel, a bad `$dash_nbdisplay` stops the command with the index's line and r(198) before any run folder or saved page exists.
- **BR-51-04.9** In a kernel, `dash serve` stops with the index's line and r(198) before anything starts.
- **BR-51-04.10** In a kernel (embed and text modes), a saved-to line prints only for a page `saving()` or `dash build` named, no temporary-preview line prints, and no Graph-window note prints.

## Technical requirements

- **TR-51-04.1** `_dash_nb_kernel() -> bool` (dash_render.py, beside `_dash_chosen_path`): `m = sys.modules.get("IPython")`; `False` if None; `ip = m.get_ipython()` inside `try/except Exception` (False on an exception or a missing attribute); `True` iff `ip is not None and getattr(ip, "kernel", None) is not None` [I §2.5].  Never imports IPython.
- **TR-51-04.2** `_dash_nb_grshow() -> bool`: `cfg = getattr(sys.modules.get("pystata.config"), "stconfig", None)`; `bool(cfg["grshow"])` when `cfg` is a dict holding `"grshow"`, else `True`.
- **TR-51-04.3** `_dash_nb_frame_html(page: str, width: int | None, height: int, title: str, line: str, *, per_width: float = 0.0) -> str`.  One line, no newline added, exactly:

  ```
  <div class="dash-nb" style="overflow-x:auto;max-width:100%"><div style="position:relative;{BOX}"><span style="position:absolute;top:0;left:0;padding:4px 0;color:#565656;font:13px/1.4 sans-serif">{LINE}</span><iframe title="{TITLE}" sandbox="allow-scripts allow-downloads allow-popups" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;background:#fff" srcdoc="{PAGE}"></iframe></div></div>
  ```

  `{BOX}` = `width:{width}px;height:{height}px` when `width` is an int; `width:100%;height:{height}px` when `width` is None and `per_width <= 0`; `width:100%;height:0;padding-bottom:calc({per_width*100:.4f}% + {height}px)` otherwise.  `{LINE}` (the covered line), `{TITLE}` (empty → `dash graph`) and `{PAGE}` are `html.escape(..., quote=True)`; the page is never parsed or re-spliced (CSP hashes [C §9]).  No `allow-same-origin`.  Nothing is printed.
- **TR-51-04.4** `_DASH_NB_STATE = {"last": None, "queue": []}` (module level) and `_dash_nb_measure(renderer, output_path) -> dict` returning `{"path": os.path.realpath(output_path), "width": int|None, "height": int, "per_width": float, "title": str}` per D-51-04.b/c.  In `_dash_main_body`, after `html_content = renderer.render()` and the write (standalone branch only):

  ```
  _nb_mod = sys.modules.get("_dash_render_export")
  if _nb_mod is not None and getattr(_nb_mod, "_dash_nb_kernel", None) and \
          _nb_mod._dash_nb_kernel():
      _nb_mod._DASH_NB_STATE["last"] = _dash_nb_measure(renderer, output_path)
  ```

  A failure inside `_dash_nb_measure` is caught there (`except Exception`) and records `None`: a frame without measured size uses the defaults, never fails the render.
- **TR-51-04.5** `_dash_nb_queue(path: str, kind: str, mode: str) -> int` (kind `"graph"`|`"build"`, mode `"embed"`|`"text"`; anything else `ValueError`).
  - It builds an entry `{"kind", "mode", "title", "width", "height", "per_width", "saved", "page"}` from `_DASH_NB_STATE["last"]` when its `path` equals `os.path.realpath(path)`, else defaults (`width None, height 600, per_width 0.0, title ""`).
  - `saved` = `path` exactly as given (R1-30) when kind is `"build"` or `not _dash_chosen_path(path)`, else `""`.
  - In `embed` mode it reads the page now (`open(path, encoding="utf-8")`), because previews are pruned [C §9]; an `OSError` turns the entry to `text` mode.  Text mode stores `page` None and reads nothing.
  - Queue rule (NB-4): a `"graph"` entry replaces any earlier `"graph"` entry; `"build"` entries are appended.
  - It calls `_dash_nb_hook()` and returns the number of page characters read (0 in text mode).  It prints nothing.
- **TR-51-04.6** `_dash_nb_flush() -> int`: takes and empties the queue first (`q, _DASH_NB_STATE["queue"] = _DASH_NB_STATE["queue"], []`), so a raising display never shows a page twice; returns 0 at once when `q` is empty (no import).  Order: the `"graph"` entry, then the `"build"` entries in queue order.  Each is shown with `IPython.display.display(bundle, raw=True)` (imported inside the function), with `lines = _dash_nb_lines(entry["title"], entry["saved"])`:
  - embed mode: `{"text/html": _dash_nb_frame_html(page, width, height, title, lines["covered"], per_width=...), "text/plain": lines["plain"]}`;
  - text mode: D-51-04.d's text bundle.

  Returns the number shown.
- **TR-51-04.7** `_dash_nb_hook() -> None`: `ip` as in TR-51-04.1; returns when `ip` is None, has no `events`, or `getattr(ip, "_dash_nb_hooked", False)`.  Else registers `post_execute` with a callback built by a factory whose body is exactly:

  ```
  def _cb():
      import sys
      fn = getattr(sys.modules.get("_dash_render_export"), "_dash_nb_flush", None)
      if fn is not None:
          fn()
  ```

  (no module global is read inside `_cb`), then sets `ip._dash_nb_hooked = True`.
- **TR-51-04.8** `_dash_nb_lines(title: str, saved: str) -> dict` (dash_render.py): returns `{"covered", "plain", "text"}` per D-51-04.d, exactly.  Pure.
- **TR-51-04.9** `_dash_notebook_wanted` (dash.ado, after `_dash_dashboard_browser`, `version 19`, rclass): `syntax , KERNEL(integer) GRSHOW(integer) SPEC(string asis) [NBDISPlay(string)]`.  Rule:
  - `kernel == 0` → `r(browser)=1`.
  - Else a value not in `("", "text", "browser")` (Mata `anyof`) → D-51-04.e's line and `exit 198`.
  - `browser` → `r(browser)=1`.
  - Else `r(quiet)=1` when `grshow == 0`, or `strpos(spec, "\"nodraw\":\"nodraw\"")`, or `_dash_display_on "" "\`c(mode)'" "\`c(graphics)'" <seam $dash__display>` gives `r(on)==0`.
  - Else `r(show)=1` and `r(mode)` = `text` or `embed`.

  Returns `r(show) r(quiet) r(browser)` (scalars, exactly one is 1) and `r(mode)` (`""` unless show).  It never reads `saving()` or `$dash_nobrowser` (PD-51.7).
- **TR-51-04.10** `_dash_nbdisplay_check` (dash.ado, after `_dash_notebook_wanted`, `version 19`; P4-11, index interface):

  ```
  program define _dash_nbdisplay_check
      version 19
      mata: st_local("_nb_d", st_global("dash_nbdisplay"))
      mata: st_local("_nb_ok", strofreal(anyof(("", "text", "browser"), st_local("_nb_d"))))
      if `_nb_ok' exit
      _dash_require_python
      _dash_xm_load
      python: __import__("sfi").Macro.setLocal("_nb_k", "1" if __import__("sys").modules["_dash_render_export"]._dash_nb_kernel() else "0")
      if "`_nb_k'" != "1" exit
      mata: _dash_say("err", "dash: global dash_nbdisplay must be empty, text or browser, not " + char(34), st_local("_nb_d"), char(34) + ".")
      exit 198
  end
  ```

  Dispatcher: `_dash_nbdisplay_check` on the line before `_dash_build \`macval(_args)'` and on the line before `_dash_plot \`macval(0)'` (after `global dash__uv = ...`, which must stay where `_caller()` is the user's).
- **TR-51-04.11** One-line call site, four edits in `_dash_render_immediate`:
  1. After `_dash_find_render` / `local render_py`, before `// ---- Name the preview page`:

     ```
     python: _dash_xm = sys.modules["_dash_render_export"]
     python: _dash_M.setLocal("_nb_k", "1" if _dash_xm._dash_nb_kernel() else "0")
     python: _dash_M.setLocal("_nb_g", "1" if _dash_xm._dash_nb_grshow() else "0")
     mata: st_local("_nb_d", st_global("dash_nbdisplay"))
     _dash_notebook_wanted, kernel(`_nb_k') grshow(`_nb_g') spec(`"`json_spec'"') nbdisplay(`"`macval(_nb_d)'"')
     local _nb_show = r(show)
     local _nb_mode "`r(mode)'"
     local _nb_br = r(browser)
     local _nb_in = (`_nb_k' == 1 & `_nb_br' == 0)
     ```
  2. In the preview block, between `local open_browser = r(open)` and `_dash_tmp_preview`: `if \`_nb_br' == 0 local open_browser 0` (a page shown inline is named `q`, never `b`).
  3. After `_dash_tmp_close`, before `if "\`open_browser'" == "1" {` (the second read):

     ```
     if `_nb_show' {
         python: import sys
         python: from sfi import Macro as _dash_M
         python: _dash_M.setLocal("_nb_n", str(sys.modules["_dash_render_export"]._dash_nb_queue(_dash_M.getLocal("saving_path"), "graph", _dash_M.getLocal("_nb_mode"))))
     }
     ```
  4. (NB-4, P4-6) In the `else` branch of the opener: the `dashboard saved to` line runs only `if !(\`_nb_in' & "\`_dash_preview'" == "1")`, and the temporary-preview `if` becomes `if "\`_dash_preview'" == "1" & !\`_nb_in'`.  The `dash__rfile` line after the branch is unchanged, so `r(filename)` is kept.
- **TR-51-04.12** Build call site, in `_dash_build`'s `else` branch, after the `dashboard saved to` line (unchanged; a build is always named):

  ```
  _dash_require_python
  _dash_registry_nodraw
  local _nb_sp ""
  if r(nodraw) local _nb_sp `""nodraw":"nodraw""'
  python: import sys
  python: from sfi import Macro as _dash_M
  python: _dash_M.setLocal("_nb_k", "1" if sys.modules["_dash_render_export"]._dash_nb_kernel() else "0")
  python: _dash_M.setLocal("_nb_g", "1" if sys.modules["_dash_render_export"]._dash_nb_grshow() else "0")
  mata: st_local("_nb_d", st_global("dash_nbdisplay"))
  _dash_notebook_wanted, kernel(`_nb_k') grshow(`_nb_g') spec(`"`_nb_sp'"') nbdisplay(`"`macval(_nb_d)'"')
  local _nb_br = r(browser)
  if r(show) {
      local _nb_mode "`r(mode)'"
      python: _dash_M.setLocal("_nb_n", str(sys.modules["_dash_render_export"]._dash_nb_queue(_dash_M.getLocal("saving"), "build", _dash_M.getLocal("_nb_mode"))))
  }
  if `_nb_br' {
      _dash_dashboard_browser, `nobrowser'
      if r(open) {
          _dash_open_page, path(`"`saving'"')
      }
  }
  ```

  The `server` branch is unchanged.  A build's own `nobrowser` option affects the browser only.
- **TR-51-04.13** `dash serve` in a kernel (P4-5): `_dash_serve`'s first lines after `version 19`:

  ```
  _dash_require_python
  _dash_xm_load
  python: __import__("sfi").Macro.setLocal("_nb_k", "1" if __import__("sys").modules["_dash_render_export"]._dash_nb_kernel() else "0")
  if "`_nb_k'" == "1" {
      display as error "dash serve: it does not run in a Jupyter notebook; it would open a browser on the machine running the kernel and hold the cell.  Use dash build; the notebook shows its page."
      exit 198
  }
  ```

  Outside a kernel `_dash_serve` runs as today.
- **TR-51-04.14** `_dash_result` (NB-4, P4-12): inside `if \`: length local _gn' {`, before the `_dash_note` line:

  ```
  _dash_require_python
  python: __import__("sfi").Macro.setLocal("_nb_k", "1" if getattr(__import__("sys").modules.get("_dash_render_export"), "_dash_nb_kernel", lambda: False)() else "0")
  if "`_nb_k'" != "1" {
      mata: _dash_note(...)          // the existing line, unchanged
  }
  ```

  The line binds no name (it runs after `_dash_py_tidy`'s restore) and touches no `r()`.
- **TR-51-04.15** Namespace (P4-13, D-51-04.g), each line one `capture python:` statement that is an assignment or ends `.clear()` (no echo):
  - `program define _dash_ns_mark` (`version 19`; `_dash_require_python`), its one line:
    `capture python: _dash_ns0 = globals()["_dash_ns0"] if "_dash_ns0" in globals() else {_k: _v for _k, _v in globals().items() if _k in ("sys", "os", "sfi", "importlib", "packaging", "_dsl_iu", "_im") or _k.startswith("_dash_")}`
  - `program define _dash_ns_restore` (`version 19`; `_dash_require_python`), its two lines:
    `capture python: [globals().__setitem__(_k, globals()["_dash_ns0"][_k]) if _k in globals().get("_dash_ns0", {}) else globals().pop(_k, None) for _k in sorted(_n for _n in set(globals()) | set(globals().get("_dash_ns0", {})) if _n != "_dash_ns0" and (_n.startswith("_dash_") or ("_dash_ns0" in globals() and _n in ("sys", "os", "sfi", "importlib", "packaging", "_dsl_iu", "_im"))))].clear()`
    `capture python: [globals().pop("_dash_ns0", None)].clear()`
  - Dispatcher: `_dash_ns_mark` before `_dash_require_deps` (~114); `_dash_ns_restore` after `_dash_kpi \`macval(_args)'` and after `_dash_clear`.  `_dash_py_tidy` keeps `_dash_require_python` and `_dash_require_deps` and ends with `_dash_ns_restore` in place of its pop line.
  - Both programs sit between the markers `// WP-51 NB-3: namespace lines` and `// WP-51 NB-3: end of namespace lines`, which `TestNamespace` reads.
- **TR-51-04.16** Maps (R6):
  - test/function_test_map.py `FUNCTIONS` gains `_dash_nb_kernel`, `_dash_nb_grshow`, `_dash_nb_frame_html`, `_dash_nb_measure`, `_dash_nb_queue`, `_dash_nb_flush`, `_dash_nb_hook`, the nested `_dash_nb_hook.<locals>._cb` (co_qualname as the map's docstring says) and `_dash_nb_lines`, each naming its test in test/test_notebook_display.py.
  - test/program_coverage_map.py `COVERAGE["dash.ado"]` gains `"_dash_notebook_wanted": ("test_notebook.cscript:Q5104-1", "test_notebook.cscript:Q5104-6")`, `"_dash_nbdisplay_check": ("test_notebook.cscript:Q5104-11",)`, `"_dash_ns_mark": ("test_wp51_truth.cscript:Q5104-10",)`, `"_dash_ns_restore": ("test_wp51_truth.cscript:Q5104-10",)`; the entries of `_dash_serve` and `_dash_result` gain `"test_notebook.cscript:Q5104-12"` and `"test_wp51_truth.cscript:Q5104-14"`.
  - The served copy tuples (R2) gain nothing: no `_dash_nb_*` is called from the served app; if test_function_test_map.py's reachability rule then lists them as unreachable from the app, that is right (they are standalone-only).
- **TR-51-04.17** CHANGELOG under `### New in WP-51`:
  - `- In a Jupyter notebook, a dash graph or dash build page is shown in the cell, in a sealed frame at the graph's own size, and no browser window opens; $dash_nbdisplay set to browser opens the window as before; dash serve stops with a note there; dash leaves the notebook's Python names as it found them (WP-51, NB-3)`
  - `- A notebook cell shows its last unnamed dash graph, then every dash build page, after the cell's text; each carries a line for viewers that cannot show it, $dash_nbdisplay set to text shows that line only, and only a page you named prints its saved-to line (WP-51, NB-4)`

## Boundaries

- Not `dash_magic.py` (51-03, 51-05), not `dash notebook` or `dash_setup` (51-06), no help text (PD-51.12), no e2e notebook (51-07).
- No change to page bytes, digests, the CSP, the server branch of `dash build`, or any printed line outside a kernel.  In a kernel only the lines of D-51-04.e/f and TR-51-04.13 change.
- No third `_dash_open_page` call and no shell line (PD-51.7).  Never `display()` during a Stata run (PD-51.6).  Never print the page.
- PRD §7: no size limits, no theme following.

## Stata truth

None measured: NB-3/NB-4 add no twoway comparison.  The truth script gets two blocks (R1), run with `WP51_ONLY=S04`:
- `* ==== S04 NB-3: outside a kernel nothing changes; names survive ====`: Q5104-9 (console, BR-51-04.1) and Q5104-10 (BR-51-04.7).
- `* ==== S04 NB-4: a kernel prints only a named page's lines ====`: Q5104-13 and Q5104-14, under a fake kernel (below).

The decider's and the refusals' cases are in the new test/test_notebook.cscript.

**The fake kernel** (used by Q5104-11..14).  `_dash_nb_kernel()` reads only `sys.modules["IPython"].get_ipython().kernel`, so a console case makes Stata's Python look like a kernel with one `python:` block (a do-file may hold a block):

```
python:
import sys, types
_q51_old = sys.modules.get("IPython")
_q51_mod = types.ModuleType("IPython")
_q51_mod.get_ipython = lambda: types.SimpleNamespace(kernel=object())
sys.modules["IPython"] = _q51_mod
end
```

It is undone with `python: sys.modules.pop("IPython", None) if _q51_old is None else sys.modules.__setitem__("IPython", _q51_old)` followed by `python: sys.modules["_dash_render_export"]._DASH_NB_STATE.update(last=None, queue=[])`.  The fake shell has no `events`, so `_dash_nb_hook` registers nothing.  `global dash__display on` makes `_dash_display_on` say on under the console binary (Q5104-7's seam); each case restores it.

## TDD test stubs

First (red at the base; 51-04-01):
- Test: test/test_notebook_display.py::TestKernel::test_detection (rows: no IPython; IPython whose `get_ipython()` is None; a shell without `kernel`; a shell with `kernel`; `get_ipython` raising) and ::test_never_imports_ipython (IPython absent from `sys.modules` after the call).
- Test: ::TestGrshow::test_rows (no pystata.config; stconfig without grshow; True; False).
- Test: ::TestFrame::test_exact_markup (fixed, stretching, no-ratio rows → the TR-51-04.3 string), ::test_escaping (a page holding `"`, `&`, `'` and `</iframe>`: `html.unescape` of the srcdoc value equals the page; one `<iframe` and one `</iframe>` in the output), ::test_sandbox (exactly `allow-scripts allow-downloads allow-popups`, no `allow-same-origin`), ::test_title (escaped; empty → `dash graph`).
- Test: ::TestMeasure::test_rows (fake layout roots: one fixed figure (`width == W + 16`, R1-29); one stretching; a 2×2 build; a gridplot; tabs; KPI-only; titled build; untitled; a `by()` graph with no `_dash_nominal_px` (`per_width == gy / gx`, R2-21)), ::test_main_body_records_in_the_export_module (runs `_dash_main_body` on a tiny spec with a fake `sys.modules["_dash_render_export"]` whose `_dash_nb_kernel` returns True: `_DASH_NB_STATE["last"]` set there; with it returning False: untouched).
- Test: ::TestQueue::test_reads_bytes_now (the file deleted after the call; the entry keeps the page), ::test_bad_kind_or_mode, ::test_unreadable_page_turns_to_text, ::test_calls_the_hook, ::test_saved_is_the_path_as_given (rows: a relative `saving()` path stays relative; a `previews/` path gives `""`; a build always gives its path).
- Test: ::TestFlush::test_order_and_empties (fake `IPython.display.display` recorder), ::test_empty_is_a_no_op (no import: `IPython` absent stays absent).
- Test: ::TestHook::test_registered_once (two calls, one `register`), ::test_resolves_the_live_module (after registration `sys.modules["_dash_render_export"]` is replaced by a fake whose `_dash_nb_flush` records; firing the event calls the fake), ::test_no_shell (no IPython: nothing).
- Test: ::TestNamespace::test_mark_and_restore_rows (unmarked; reads the `capture python:` lines between dash.ado's `// WP-51 NB-3: namespace lines` markers, strips `capture python: `, and `exec`s them in one dict per row, with dash-like bindings made between mark and restore).  Rows:
  - the user's `os = "mine"` and `_dash_user = 7` survive; `sfi`, `_dash_M`, `_dash_ns0` absent after;
  - the user's `sys` bound to a string comes back as that string;
  - a name absent before (`importlib`) is popped;
  - a second mark while `_dash_ns0` exists keeps the first snapshot (a failed command), and the next restore puts the first values back;
  - restore without a mark pops `_dash_*` names only and leaves `os`;
  - a user's `_dash_xm`, popped during the command (as `_dash_do_render` does), is put back.
- cscript test/test_notebook.cscript:
  - Q5104-1 (`kernel(0)` → browser 1, show 0, quiet 0, mode "");
  - Q5104-2 (`kernel(1) grshow(1)`, nbdisplay "" → show 1, mode embed);
  - Q5104-3 (text → mode text);
  - Q5104-4 (browser → browser 1);
  - Q5104-5 (`grshow(0)` → quiet 1);
  - Q5104-6 (spec with `"nodraw":"nodraw"` → quiet 1; spec with `"nodraw":""` → show 1);
  - Q5104-7 (`set graphics off` → quiet 1; `global dash__display on` with graphics off → show 1; `global dash__display off` → quiet 1; restored after);
  - Q5104-8 (the decider alone: `kernel(1)` and nbdisplay `Text` → r(198) and the index's line with `"Text"`; `kernel(0)` and `Text` → browser 1, rc 0);
  - Q5104-11 (P4-11; fake kernel, `global dash_nbdisplay Text`: `capture noisily dash scatter mpg weight` and `capture noisily dash build, saving(<tmp>/q11.html) replace` after a `name()` graph → each rc 198, the log holds the index's line once each, no `dashboard saved to` line, and `dir(c("tmpdir") + "dash-<uid>", "dirs", "run-*")` has no new entry; without the fake kernel the same commands give rc 0 (the value is never read there); the global dropped after);
  - Q5104-12 (P4-5; fake kernel: `capture noisily dash serve` after a `name()` graph → rc 198, the index's line exactly, no new `run-*` folder).
- cscript truth block S04 NB-3:
  - Q5104-9 (console, `$dash_nobrowser` set: the one-line form with and without `saving()` and a `dash build, saving() nobrowser` keep `r(filename)` and print the same lines as at the base; `python: assert sys.modules["_dash_render_export"]._DASH_NB_STATE == {"last": None, "queue": []}`).
  - Q5104-10 (P4-13; `python: os = "mine"`, `python: _dash_user = 7`; then a one-line preview, a `saving()` page, a build, `dash image` (if its route reaches Python), `dash kpi`, `dash clear`; after each: `python: assert os == "mine" and _dash_user == 7 and "sfi" not in globals() and "_dash_ns0" not in globals() and not [k for k in globals() if k.startswith("_dash_") and k != "_dash_user"]`; then `python: import os` and `python: del _dash_user`).
- Count pins (R1-4): the three files of 51-04-01's action fail until moved.

Then for NB-4 (51-04-06):
- Test: ::TestRule::test_last_graph_then_builds (queue graph A, build B, graph C, build D → flush shows C, B, D).
- Test: ::TestRule::test_lines (rows looped, each against D-51-04.d's exact strings: titled preview; untitled preview; relative `saving()` page; build → `covered`, `plain` and `text`).  The covered rows pin the R2-2 trust sentence; the plain rows pin both R2-12 forms; the text rows pin both R1-12 forms.
- Test: ::TestRule::test_text_mode (bundle is `{"text/plain": text, "text/html": '<div class="dash-nb-text">' + escaped text + '</div>'}`, no page read; a title holding `<b>&"` is escaped in the html only).
- Test: ::TestRule::test_raising_display_never_repeats (display raises on the first entry; the queue is already empty).
- cscript truth block S04 NB-4 (fake kernel, `global dash__display on`):
  - Q5104-13 (P4-6): a one-line preview prints no line holding `dashboard saved to` or `temporary preview`; `dash scatter mpg weight, saving(<tmp>/q13.html) replace` prints `dash: dashboard saved to <tmp>/q13.html`; a build prints its line; the queue holds the graph and the build entry (read through `sys.modules`); with `global dash_nbdisplay browser` (and `$dash_nobrowser` set) the preview prints both lines as at the base.
  - Q5104-14 (P4-12): `twoway scatter mpg weight, name(q14, replace)` (a Stata graph in memory), then `dash scatter mpg weight`: no line holding `Stata's Graph window`; the same without the fake kernel prints it as today; `graph drop _all` after.
- Pins to flip: ENV-12's list again (`_dash_result` joins).

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| detection, grshow, frame, measure (`by()` included), queue, flush, hook, lines | pytest test/test_notebook_display.py (fakes in `sys.modules`, no IPython) | tiny spec dicts built in the test | make test |
| the mark and restore lines | pytest `TestNamespace` (execs dash.ado's own lines) | -- | make test |
| the decider | cscript test/test_notebook.cscript Q5104-1..8 | -- | cert |
| bad `$dash_nbdisplay`, `dash serve` in a kernel | cscript Q5104-11, Q5104-12 (fake kernel) | -- | cert |
| console unchanged; names survive | truth block S04 NB-3 (Q5104-9, Q5104-10) | -- | cert |
| saved-to and result lines in a kernel | truth block S04 NB-4 (Q5104-13, Q5104-14; fake kernel) | -- | cert |
| count pins for the new cscript | pytest test_cscript_hygiene.py, test_cert_shards.py, test_cert_verdict.py | -- | make test |
| opener guard, guards | pytest test/test_packaging.py, test/test_private_files.py; cscript test_env_guards.cscript (ENV-12, U55-1), test_serve_browser.cscript, test_nodraw_honoured.cscript, test_clear_registry.cscript | -- | make test / cert |
| frame geometry and the covered line in a browser | pytest test/test_notebook_frame_chrome.py (release marker, as test/test_default_axes_chrome.py) | pages from `_page()` as test_default_axes_chrome.py builds them | release |
| in a real kernel | 51-07's e2e (saving() still shows the frame; `-nogr` shows nothing; both error orders, P4-10) | 51-07 | test-notebook |

Acceptance criteria:
- **AC-51-04.1** Every Q5104 case passes; test_packaging.py, test_private_files.py, test_serve_browser.cscript, test_nodraw_honoured.cscript, test_clear_registry.cscript and test_env_guards.cscript pass with only ENV-12's list flipped.
- **AC-51-04.2** test_notebook_display.py passes on Stata's Python and on the package manager 3.14 (no IPython), under `DASH_STRICT=1` with no skip.
- **AC-51-04.3** In headless Chrome, for a fixed page, a stretching page and a `by()` page at viewport widths 600, 900 and 1200: the iframe's box height is within 4 px of the page's own `scrollHeight` at that width (the page opened on its own at the same width); the iframe's document `scrollWidth` is at most its `clientWidth` (R1-29); and `document.elementFromPoint` at the covered span's centre returns the iframe.
- **AC-51-04.4** After the commands of Q5104-10 `__main__` holds the user's `os` and `_dash_user` with their values, no other `_dash_*` name, and no `sfi`.
- **AC-51-04.5** In a (fake) kernel, Q5104-11..14 pass: no run folder after a refusal, no preview or Graph-window line, the named page's saved-to line kept.

## Tasks

**Commit boundary.**  NB-3: 51-04-01 .. 51-04-04 (no commits), 51-04-05 (commit `Show dash pages inside a notebook kernel instead of a browser (WP-51 NB-3)`).  NB-4: 51-04-06 .. 51-04-09 (no commits), 51-04-10 (commit `Show a notebook cell's last graph then its build pages, with a covered line (WP-51 NB-4)`).  51-04-11 hands back.

```xml
<task type="auto" id="51-04-01">
  <name>Write NB-3 failing tests and cases</name>
  <files>test/test_notebook_display.py, test/test_notebook.cscript, test/test_wp51_truth.cscript</files>
  <action><![CDATA[Re-read .ultraplan/research/trial-run.md (M1-M4, M10, M16, M17); stop and report if M1 or M2 failed, or if M3 shows c(graphics) off under pystata (R1-35).  Create test/test_notebook_display.py with the NB-3 classes of "TDD test stubs" (TestKernel, TestGrshow, TestFrame, TestMeasure, TestQueue, TestFlush, TestHook, TestNamespace).  Fakes only: a `types.ModuleType("IPython")` with `get_ipython`, a fake `IPython.display` with a recording `display(obj, raw=False)`, a fake shell (`kernel`, `events.register(name, fn)` recording, a settable attribute), a fake `pystata.config` with `stconfig`; each test installs them with `monkeypatch.setitem(sys.modules, ...)`, and the module under test is imported as test/conftest.py's existing renderer fixtures import dash_render (re-read conftest for the import helper).  No marker (PD-51.9).  Create test/test_notebook.cscript from test/test_serve_browser.cscript's head (cscript line `cscript "dash in a notebook kernel" adodir ".."`, timer 100, profile block) with `global dash_nobrowser 1` at the top, Q5104-1..8 (each `_dash_notebook_wanted, ...` then `assert r(...) == ...`, `display "Q5104-k PASS: ..."`), the fake-kernel block of "Stata truth" and its undo, Q5104-11 and Q5104-12 (each under `log using <tmp>, text replace` so the lines can be read back with `file read`), and `capture dash clear` at the end.  Register it: `the development interpreter scripts/cert_shards.py add test_notebook.cscript` (R1-38), and a numbered run block in test/run_all_cscripts.do copied from the last numbered block (grep `^// [0-9]\+\. test_`), number = last + 1.  Move the three count pins (R1-4, R10; re-read each, the numbers assume W0 left 85/85/82): test/test_cscript_hygiene.py `assert len(_CSCRIPTS) == 86` with `# 85 -> 86: test_notebook.cscript (WP-51 NB-3).`; test/test_cert_shards.py:56 `== 86  # 85 -> 86: test_notebook.cscript (WP-51 NB-3)` keeping the older history comment; test/test_cert_verdict.py `assert len(default) == 83  # 86 registered, less the three` with `# old -> new: 82 -> 83: test_notebook.cscript (WP-51 NB-3)`.  Add the `* ==== S04 NB-3: outside a kernel nothing changes; names survive ====` block with Q5104-9 and Q5104-10 above the marker of test/test_wp51_truth.cscript, below 51-03's S03 blocks (BRIEF layout, R1-3).  Run the pytest file (`/opt/anaconda3/bin/python3 -m pytest test/test_notebook_display.py -q -n0`) and both cscripts through two-line drivers (BRIEF "Running one cscript", WP51_ONLY=S04) on the unmodified tree; save all output to <scratch>/51-04-01-failure.txt.]]></action>
  <verify><![CDATA[pytest: every test fails (AttributeError: module has no attribute '_dash_nb_kernel' and the like; TestNamespace: marker comments not found in dash.ado); test_notebook.cscript stops at Q5104-1 with "command _dash_notebook_wanted is unrecognized" r(199); Q5104-9 fails on the missing _DASH_NB_STATE; Q5104-10 fails on os or a _dash_ name left; <scratch>/51-04-01-failure.txt exists]]></verify>
  <done>NB-3's tests, cases and pin moves exist, the new cscript is registered, and the failure is saved.</done>
</task>

<task type="auto" id="51-04-02">
  <name>Add kernel, frame, measure and queue helpers</name>
  <files>dash_render.py</files>
  <action><![CDATA[Run GitNexus impact on _dash_main_body (upstream) and report its callers.  Add, after _dash_chosen_path: _DASH_NB_STATE and the constants of D-51-04.b, then _dash_nb_kernel (TR-51-04.1), _dash_nb_grshow (TR-51-04.2), _dash_nb_frame_html (TR-51-04.3, exact markup), _dash_nb_measure (D-51-04.b/c with the R1-29 fixed width and the R2-21 by() rule, TR-51-04.4), _dash_nb_queue (TR-51-04.5: in this commit every "graph" and "build" entry is appended; the saved rule is in this commit; NB-4 adds the replace rule), _dash_nb_flush (TR-51-04.6: in this commit embed mode only, each entry in queue order, with the text/plain value `dash graph`), _dash_nb_hook (TR-51-04.7).  Each gets a docstring stating its rule and threat (a page that must not be printed; a module that may be replaced).  In _dash_main_body's standalone branch, after the write, add TR-51-04.4's guarded record inside try/except Exception.  Run test/test_notebook_display.py.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_notebook_display.py -q -n0 -k "not Namespace" -> every NB-3 test passes; the development interpreter -m pytest test/test_notebook_display.py -q -n0 -k "not Namespace" -> passes (no IPython there)]]></verify>
  <done>The seven renderer helpers exist and their unit tests pass on both Pythons.</done>
</task>

<task type="auto" id="51-04-03">
  <name>Add the decider, the check and both call sites</name>
  <files>dash.ado, test/test_env_guards.cscript, test/program_coverage_map.py</files>
  <action><![CDATA[.ado files are not indexed: find the callers with `grep -n "_dash_render_immediate\|_dash_build\b\|_dash_plot\b" dash.ado test/*.cscript`.  Add `program define _dash_notebook_wanted, rclass` after _dash_dashboard_browser (TR-51-04.9) and `program define _dash_nbdisplay_check` after it (TR-51-04.10), each with a header comment in the file's style.  In the dispatcher put `_dash_nbdisplay_check` on the line before `_dash_build` and the line before `_dash_plot` (after `global dash__uv`).  Make TR-51-04.11's edits 1-3 (edit 4 is NB-4's) and TR-51-04.12's build branch, keeping `_dash_dashboard_browser, `nobrowser'` alone on its line and no line between a decider and its opener.  Flip ENV-12's expected list for _dash_build and _dash_nbdisplay_check (in file order as the log's "ENV-12: programs running python:" line prints them) with a `// Flipped (WP-51 NB-3): ...` comment.  Add the program_coverage_map.py entries of _dash_notebook_wanted and _dash_nbdisplay_check (TR-51-04.16).  Run test_notebook.cscript (Q5104-1..8, Q5104-11), the S04 NB-3 block (Q5104-9), test_env_guards.cscript, test_serve_browser.cscript, test_nodraw_honoured.cscript, and pytest test/test_packaging.py test/test_private_files.py test/test_program_coverage_map.py and the three pin files.]]></action>
  <verify><![CDATA[logs show "Q5104-1 PASS" .. "Q5104-8 PASS", "Q5104-11 PASS", "Q5104-9 PASS", "ENV-12 PASS", and each script's ALL CHECKS PASSED (or its own end line); /opt/anaconda3/bin/python3 -m pytest test/test_packaging.py test/test_private_files.py test/test_program_coverage_map.py test/test_cscript_hygiene.py test/test_cert_shards.py test/test_cert_verdict.py -q -n0 -> pass]]></verify>
  <done>Both call sites ask the notebook decider first, a bad value is refused before any run folder, outside a kernel nothing changed, and the guards and pins pass.</done>
</task>

<task type="auto" id="51-04-04">
  <name>Add the namespace restore and serve refusal</name>
  <files>dash.ado, test/test_env_guards.cscript, test/program_coverage_map.py</files>
  <action><![CDATA[Add `program define _dash_ns_mark` and `program define _dash_ns_restore` after _dash_py_tidy, between the comments `// WP-51 NB-3: namespace lines` and `// WP-51 NB-3: end of namespace lines`, exactly as TR-51-04.15 gives their lines.  In the dispatcher: `_dash_ns_mark` on the line before `_dash_require_deps`; `_dash_ns_restore` after `_dash_kpi` and after `_dash_clear`.  In _dash_py_tidy replace the pop line with `_dash_ns_restore` (keep its two guards).  Add TR-51-04.13's kernel refusal at the top of _dash_serve.  Then `grep -n 'python: .*\b_dash_[A-Za-z_]*\b' dash.ado` and confirm no python: line that runs after a route's restore reads a name the restore popped (list any exception in the commit body; there must be none).  Flip ENV-12 again in the same comment block: _dash_ns_mark and _dash_ns_restore join, _dash_py_tidy leaves.  Add the program_coverage_map.py entries of _dash_ns_mark, _dash_ns_restore and _dash_serve's new case.  Run pytest TestNamespace, test_notebook.cscript (Q5104-12), the S04 NB-3 block (Q5104-10), test_env_guards.cscript (ENV-12, U55-1), test_clear_registry.cscript and test_serve_browser.cscript.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_notebook_display.py test/test_private_files.py test/test_program_coverage_map.py -q -n0 -> pass (TestNamespace included); logs show "Q5104-10 PASS", "Q5104-12 PASS", "ENV-12 PASS", "U55-1 PASS", "CLR-01 PASS" and each script's end line]]></verify>
  <done>Every dash command leaves the user's Python names as it found them, and dash serve refuses in a kernel.</done>
</task>

<task type="auto" id="51-04-05">
  <name>Map, record and commit NB-3</name>
  <files>test/function_test_map.py, CHANGELOG.md</files>
  <action><![CDATA[Add the FUNCTIONS entries of TR-51-04.16 (all but _dash_nb_lines, which is NB-4's) and run test/test_function_test_map.py.  Add NB-3's CHANGELOG line (TR-51-04.17).  `git -C $WT pull --ff-only . main`; GitNexus detect_changes (scope all; re-run if partial or truncated) and report the touched symbols.  Rerun the tests of 51-04-02 .. 51-04-04.  Commit with subject `Show dash pages inside a notebook kernel instead of a browser (WP-51 NB-3)`; body: the saved failure text, `Regression: test/test_notebook_display.py::TestKernel::test_detection -- failed at <base sha> with AttributeError ...`, `Regression: test/test_notebook.cscript Q5104-1 -- failed at <base sha> with r(199)`, `Regression: test/test_wp51_truth.cscript Q5104-10 -- failed at <base sha> with <text>`, `Flipped: test/test_env_guards.cscript ENV-12 -- _dash_build, _dash_nbdisplay_check, _dash_ns_mark and _dash_ns_restore run python:; _dash_py_tidy's line moved`, and one `Flipped:` line per count pin.  grep the message for claude|anthropic before and after (0 hits).]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_function_test_map.py test/test_notebook_display.py test/test_packaging.py test/test_private_files.py -q -n0 -> pass; git log -1 --format=%s ends "(WP-51 NB-3)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>NB-3 is committed on wp51-s04 with its tests, maps, pins and CHANGELOG line.</done>
</task>

<task type="auto" id="51-04-06">
  <name>Write NB-4 failing tests and cases</name>
  <files>test/test_notebook_display.py, test/test_wp51_truth.cscript</files>
  <action><![CDATA[Add TestRule (test_last_graph_then_builds, test_lines, test_text_mode, test_raising_display_never_repeats) to test/test_notebook_display.py, with D-51-04.d's exact strings as table rows looped in one test each.  Add the `* ==== S04 NB-4: a kernel prints only a named page's lines ====` block with Q5104-13 and Q5104-14 (fake kernel of "Stata truth", `global dash__display on`, each command under `log using <tmp>, text replace` and its lines read back with `file read`; undo and restore at the block's end) above the marker, below the S04 NB-3 block.  Run both on the tree as 51-04-05 left it; save to <scratch>/51-04-06-failure.txt.]]></action>
  <verify><![CDATA[TestRule fails (AttributeError: no _dash_nb_lines; both graphs shown; text mode embeds); Q5104-13 fails on the preview's saved-to line; Q5104-14 fails on the Graph-window note; the failure file exists]]></verify>
  <done>NB-4's failing tests exist and their failure is saved.</done>
</task>

<task type="auto" id="51-04-07">
  <name>Apply the display rule and lines</name>
  <files>dash_render.py</files>
  <action><![CDATA[Add _dash_nb_lines (TR-51-04.8).  In _dash_nb_queue: a "graph" entry replaces any earlier "graph" entry (remove it from the list, append the new one); "build" entries are appended; text mode stores page None and reads nothing.  In _dash_nb_flush: order the shown entries graph first, then builds in queue order; take-and-empty before the first display (TR-51-04.6); embed bundles use lines["covered"] and lines["plain"], text bundles D-51-04.d's text bundle.  Run test/test_notebook_display.py.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_notebook_display.py -q -n0 -> all pass]]></verify>
  <done>The flush shows the last unnamed graph then every build page, with the index's lines, and text mode shows its one line.</done>
</task>

<task type="auto" id="51-04-08">
  <name>Quiet the kernel's preview and result lines</name>
  <files>dash.ado, test/test_env_guards.cscript, test/program_coverage_map.py</files>
  <action><![CDATA[Make TR-51-04.11 edit 4 (P4-6) in _dash_render_immediate's else branch and TR-51-04.14 in _dash_result (P4-12), each line as given; the `dash__rfile` line and _dash_result's `return local filename` stay unchanged.  Flip ENV-12 for _dash_result with `// Flipped (WP-51 NB-4): _dash_result asks whether a kernel runs Stata, guarded.`  Add `test_wp51_truth.cscript:Q5104-14` to _dash_result's program_coverage_map.py entry.  Run the S04 NB-4 block, test_env_guards.cscript, test_serve_browser.cscript, test_nodraw_honoured.cscript, and pytest test/test_packaging.py test/test_private_files.py test/test_program_coverage_map.py.]]></action>
  <verify><![CDATA[logs show "Q5104-13 PASS", "Q5104-14 PASS", "ENV-12 PASS" and each script's end line; /opt/anaconda3/bin/python3 -m pytest test/test_packaging.py test/test_private_files.py test/test_program_coverage_map.py -q -n0 -> pass]]></verify>
  <done>In a kernel only a named page prints its saved-to line, and no Graph-window note prints.</done>
</task>

<task type="auto" id="51-04-09">
  <name>Run the namespace and console cases</name>
  <files>test/test_wp51_truth.cscript</files>
  <action><![CDATA[Run both S04 blocks (WP51_ONLY=S04) and test/test_notebook.cscript, test_env_guards.cscript (U55-1) and test_clear_registry.cscript in slots.  If Q5104-10 names a name left by a route, the route lacks its final _dash_ns_restore: add the call there (report it; none is expected).]]></action>
  <verify><![CDATA[logs: "Q5104-9 PASS", "Q5104-10 PASS", "Q5104-13 PASS", "Q5104-14 PASS", every test_notebook.cscript case PASS, "U55-1 PASS", "CLR-01 PASS" (and each script's end line)]]></verify>
  <done>No dash name is left in __main__, the user's names survive, and the console paths are unchanged.</done>
</task>

<task type="auto" id="51-04-10">
  <name>Check the frame in Chrome; commit NB-4</name>
  <files>test/test_notebook_frame_chrome.py, dash_render.py, test/function_test_map.py</files>
  <action><![CDATA[Create test/test_notebook_frame_chrome.py (pytestmark = pytest.mark.release; page builder copied from test/test_default_axes_chrome.py's _page; range_probe.RangeProbe opening files from disk, never a server).  For a fixed page (xsize(6) ysize(4)), a stretching page (default) and a by() page (`by(foreign)`), at viewport widths 600, 900, 1200 (`probe._send("Emulation.setDeviceMetricsOverride", {"width": w, "height": 900, "deviceScaleFactor": 1, "mobile": False})`): open the page alone, read `document.documentElement.scrollHeight`; then write `<!doctype html><body style="margin:0">` + _dash_nb_frame_html(page, ...measure...) to a file beside it, open it, read the iframe's `getBoundingClientRect().height`, the iframe document's `scrollWidth` and `clientWidth`, and `document.elementFromPoint` at the span's centre.  First fit _DASH_NB_CHROME_PX (and, with a titled build and a KPI build, the header and KPI constants) to the measured heights; set them in dash_render.py; then assert AC-51-04.3.  Add _dash_nb_lines to FUNCTIONS.  Add NB-4's CHANGELOG line.  Pull, detect_changes, rerun test_notebook_display.py, test_function_test_map.py, the chrome test and the S04 blocks; commit `Show a notebook cell's last graph then its build pages, with a covered line (WP-51 NB-4)` with the failure text, `Regression: test/test_notebook_display.py::TestRule::test_last_graph_then_builds -- failed at <NB-3 sha> with ...`, `Regression: test/test_wp51_truth.cscript Q5104-13 -- failed at <NB-3 sha> with ...`, `Flipped: test/test_env_guards.cscript ENV-12 -- _dash_result runs python:`, and the measured constants; grep the message for claude|anthropic.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_notebook_frame_chrome.py test/test_notebook_display.py test/test_function_test_map.py -q -n0 -> pass (the chrome file runs, no skip, Chrome present); subject ends "(WP-51 NB-4)"; grep -ci 'claude\|anthropic' on the message -> 0]]></verify>
  <done>The frame's size is measured in Chrome, the covered line hides behind a rendered frame, and NB-4 is committed.</done>
</task>

<task type="checkpoint" id="51-04-11">
  <name>Hand back the section</name>
  <files>none</files>
  <action><![CDATA[Report: the two commit shas, the measured constants, the ENV-12 flips, every name the restore now handles that U55-1 did not list, and the D-51-04.g change to A-51-04.6 (the clear route calls _dash_ns_restore in place of a last line in _dash_tmp_clear) for the architect.  Do not run the full suite.]]></action>
  <verify><![CDATA[the hand-back names both shas and lists G1's evidence: red-at-base text saved, green after, cscripts passing under the console binary]]></verify>
  <done>The maintainer has the section's results.</done>
</task>
```

## Section completion criteria

- NB-3 and NB-4 committed on `wp51-s04`, each with its CHANGELOG line, map entries and pins.
- AC-51-04.1..5 met; no full suite run inside the section.
- test_packaging's opener guard, test_private_files.py, ENV-12 (flipped) and U55-1 pass; outside a kernel every existing cscript of the browser path passes unchanged.

## Notes

- **Trap: the fresh `__main__`.**  Anything `_dash_main_body` stores in its own globals is gone after the render (D-51-04.a).  And while a render runs, `sys.modules["__main__"]` is the render's module, not the notebook's; it is put back afterwards.
- **Trap: `_dash_xm` is popped by `_dash_do_render`.**  After the render, reach the module as `sys.modules["_dash_render_export"]` (TR-51-04.11 step 3, TR-51-04.12).
- **Trap: echo.**  A one-line `python:` echoes an expression's value; every new line is an assignment, a call returning None (`setLocal`), or a list ending `.clear()`.
- **Trap: the opener window.**  test_packaging counts the 12 *code* lines before `_dash_open_page`; never insert between a decider and its opener.
- **Trap: refusal paths bind nothing.**  `_dash_nbdisplay_check`, `_dash_serve`'s kernel test and `_dash_result`'s kernel test use `__import__(...)` forms, because a refusal exits before the route's restore and `_dash_result` runs after it.
- **Trap: `_dash_ns0` survives an error on purpose.**  A command that stops leaves the snapshot; the next command's mark keeps it, so the user's values come back at the next clean end.
- **Plain cells that fail (A-51-04.7, P4-10).**  In a plain `%%stata` cell that errors, IPython prints the traceback before `post_execute` fires, so the queued graphs show below the error.  `%%dash` and switched cells (51-05) flush in the magic's `finally` before the error; 51-07 asserts both orders in a real kernel; the help (51-08) says so.
- **Module replaced mid-session.**  When `_dash_xm_load` loads a changed dash_render.py, a queue held by the old module is lost; the callback finds the new module's empty queue.  Only a reinstall mid-cell can do that.
- **Merge rules touched:** R1 (two S04 blocks; union-merged under 51-03's S03 blocks, R1-3), R2 (none needed, TR-51-04.16), R6 (maps), R9 (ENV-12 flipped twice), R10 (three count pins).
- **Commit-body line forms:** `Regression: <node> -- failed at <sha> with <text>`; `Flipped: <node> -- <why>`.

### Open questions for the maintainer

- **Q-51-04.1** Closed by P4-6: in a kernel (embed and text modes) the preview's two lines are dropped; a named page keeps its saved-to line (D-51-04.f).

### Proposed index amendments (Phase 4 outcome)

- **A-51-04.1** Accepted: `_dash_nb_frame_html(page, width, height, title, line, *, per_width: float = 0.0)`.
- **A-51-04.2** Accepted: `_dash_nb_measure(renderer, output_path) -> dict` and `_DASH_NB_STATE` in `sys.modules["_dash_render_export"]`.
- **A-51-04.3** Accepted: an untitled graph's base is `dash graph` (now in the index's text).
- **A-51-04.4** Replaced by R1-12: text mode's output holds the one line as `text/plain` and as an escaped `text/html` `<div>` (D-51-04.d).
- **A-51-04.5** Replaced by P4-11: the index's text `dash: global dash_nbdisplay must be empty, text or browser, not "<value>".`, refused first by `_dash_nbdisplay_check`.
- **A-51-04.6** Accepted, as amended by P4-13: 51-04 owns ENV-12's list and the namespace restore; the `clear` route calls `_dash_ns_restore` instead of a last line in `_dash_tmp_clear` (D-51-04.g says why).
- **A-51-04.7** Accepted (P4-10): in a plain `%%stata` cell the graphs drawn before an error show below it.
