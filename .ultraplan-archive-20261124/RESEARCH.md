# UltraPlan Research -- WP-51 (18nov2026)

Three researchers ran in parallel. Their reports, cited by letter and section:

- **[C]** `research/codebase-notebook.md`: dash's own code (read, not run).
- **[I]** `research/installed-sources.md`: the installed pystata, IPython 9.7, ipykernel 6.31, jupyter_client, jupyter_server, nbclient 0.10.2, nbconvert 7.16.6 and jupyterlab 4.4.7 under `/opt/anaconda3` (read, not run).
- **[W]** `research/web-notebook-display.md`: web sources, each claim dated; claims without a source are marked [unverified].

Sources of the plan: `research/NOTEBOOK_MAGICS_PLAN.md` (the draft; facts F1-F13) and `research/PhilSchummSuggestion.md`.

## 1. How pystata runs a cell [I §1]

- A multi-line `%%stata` cell is written verbatim to a temp file and run with `include`, not `do` (pystata stata.py:356-363).  A single line goes straight to the Command-window path (346-348).  pystata does not touch `#delimit`, `///` or `/* */`, so the rewriter must parse them itself (TR-1.1 stands).
- **Text** streams during the run: a thread polls Stata's output every 15 ms.  On an error, the last chunk comes back as the `SystemError` message.
- **Graphs** are shown only after the whole cell ends, after all text: `_gr_list list`, then `graph display/export`, then `display(SVG)`.
  - On an error, graph display is skipped, and `-nogr`/`-gw`/`-gh` are not restored (no `finally`).
  - A named Stata graph left in memory is shown, so dash must leave none.
- Stata's `python:` runs in the kernel's own interpreter (pystata loads the Stata library in-process), so `get_ipython()` works inside dash's renderer (M1 answered from source; the trial run confirms).
- `c(mode)` cannot be read from the Python code.  No `-b` is passed, so it is presumably `""`, which means **today a dash call in a notebook opens the OS browser on the kernel's host** [C §9].  The trial run measures it (M3).
- `stata_setup` is not installed here; the magics are registered inside `pystata.config.init` either way.

## 2. Rewriting the cell: where to hook [I §2, W §6]

- ipykernel calls `shell.transform_cell` before `pre_run_cell` fires, so a `pre_run_cell` callback cannot rewrite a cell.
- **Option A (the draft's TR-2.4):** an `input_transformers_cleanup` entry.
  - It runs on the raw text before the `%%` cell-magic transform.
  - It also runs on completeness checks unless the function has `has_side_effects = True`, so it must stay pure.
  - It works whatever the load order: the preference's startup file runs before `stata_setup.config()`.
- **Option B:** wrap the registry entry `ip.magics_manager.magics['cell']['stata']`, copying `needs_local_scope`.
  - It needs pystata registered first.
  - Running `stata_setup.config()` again would drop the wrapper.
- **Chosen: A** (load-order safe, pure; BR-2.2 holds).  B is recorded as the fallback if M11 fails.
- `%dash` must carry `@no_var_expand`.  Otherwise IPython substitutes `$name` and `{expr}` in the line, and `$name` is how Stata spells a global macro.
- IPython 9.x records no change to `input_transformers_cleanup` [W §6].  9.16 stopped `run_cell_async` transforming the cell itself, and fixed unescaped HTML attributes in IPython's display objects, so dash escapes `srcdoc` itself with `html.escape(quote=True)`.

## 3. Showing graphs at the end of the cell [I §2, W §6]

- Discovery rules: show the cell's last unnamed dash graph, then every `dash build` page, after Stata's text, as pystata does.
- **With the magics,** `%%dash` displays the queued pages after `stata.run` returns, then prints its messages.  This keeps the order: text, graphs, messages.
- **Without the magics** (D-51.5: a dash command typed in a plain `%%stata` cell), dash registers a flush on IPython's `post_execute` event, as matplotlib-inline does with `flush_figures`.
  - A queue, emptied by the flush; a flush with an empty queue does nothing.
  - `post_run_cell` skips silent executions; `post_execute` does not.
  - A `display()` from these events lands in the same cell, before the execute reply.
- A `display()` made inside the run could overtake up to 15 ms of buffered text, which is another reason to queue.

## 4. Sending a 3-10 MB page [I §3, W §1]

- jupyter_server's `iopub_data_rate_limit` (default 1 MB/s) counts only `stream` messages.  One `display_data` of 10 MB counts 0 bytes, so it will not trip "IOPub data rate exceeded".  **Never print the page to stdout.**
- There is no ZMQ size cap.  tornado's 10 MiB cap applies only to messages the server receives.
- Hubs may have proxy body limits [W §7, unverified].  That is documented, not engineered.

## 5. Where the iframe survives [I §5-6, W §2-5]

| Viewer | Live `<iframe srcdoc>` | Source |
|---|---|---|
| JupyterLab 4 / Notebook 7, output you just produced (trusted) | renders | [W §2] |
| JupyterLab 4 / Notebook 7, reopened untrusted (another machine or user, or executed headlessly by nbclient, which signs nothing) | **stripped**: the sanitizer allows no `iframe`/`srcdoc`, and `text/html` is still chosen over `text/plain` (rank 50, "safe") | [I §6, W §2] |
| VS Code, trusted workspace | renders, scripts run | [W §3] |
| VS Code, Restricted Mode | no HTML | [W §3] |
| nbconvert HTML (lab and classic) | kept verbatim (`sanitize_html=False` default); `text/html` preferred over `text/plain`; `application/javascript` outranks `text/html` | [I §5, W §4] |
| Quarto, nbviewer | probably kept [unverified] | [W §4] |
| GitHub preview | no interactive HTML; what it shows instead is unconfirmed | [W §4] |

- **Untrusted fallback:** the `text/plain` alternative is never chosen by JupyterLab.  The working pattern is folium's: a visible line placed underneath the iframe inside the same HTML, which the iframe covers when it renders and which shows alone when the iframe is stripped.
- **JupyterLab 4.0-4.4 windowing:** the installed 4.4.7 defaults to "full" windowing, which reloads an iframe when it scrolls out of view.  That re-parses 10 MB and loses zoom state.  4.5.0 changed the default to `contentVisibility` [W §4].
- **Sandbox side effects:**
  - `allow-downloads` is required since Chrome 83.
  - Without `allow-same-origin`, `localStorage`/`sessionStorage`/IndexedDB throw [unverified], so any dash page JS that touches them must be guarded.
  - A srcdoc document inherits the host page's CSP.  A hub with a strict `script-src` header would block dash's inline scripts [W §6].
- No browser documents a `srcdoc` length cap.  Chrome's 2 MB limit applies to URLs, so a `data:` URL is the wrong vehicle [W §6].

## 6. Executing notebooks in tests [I §4]

- nbclient's `"python3"` kernel resolves to `~/Library/Jupyter/kernels/python3`, which points at `/Users/billy/anaconda3/bin/python3`: a different Anaconda, not `.venv-notebook`.
- The native `sys.executable` spec is used only when no directory has a python3 spec.
- **Rule for T-7 and the guide builder:** pass `km` built with `KernelSpecManager(kernel_dirs=[])`, or set `JUPYTER_PATH` to a temp kernelspec naming `.venv-notebook/bin/python`.  Never edit the user's kernelspecs.

## 7. dash's code [C]

- **Deciders and openers** [C §1]:
  - `_dash_display_on` (dash.ado 12295) and `_dash_browser_wanted` (12321), used by the one-line form at 14354/14377/14383;
  - `_dash_dashboard_browser` (12369), used by `dash build` at 16831/16835;
  - `dash serve` at 17033.
- **test_packaging's opener guard** [C §5] requires exactly one shell line (in `_dash_open_page`) and exactly two `_dash_open_page` calls, each within 12 lines after a decider.  The inline path is a separate branch ahead of the deciders and adds no opener call.
- **Renderer hook** [C §3]: `_dash_main_body` (dash_render.py 87868), right after `renderer.render()`.  It has the page, the title and `_dash_nominal_px` (`_dash_apply_figure_size` 31499).  The queue lives in the renderer's module state, which persists in the kernel's `sys.modules["_dash_render_export"]`.
- **Preview files** [C §9] are pruned 5 deep and by `dash clear`, so the page's bytes are read in the same command, never linked by path.
- **Namespace** [C §9]: `_dash_py_tidy` leaves some `_dash_*` names in `__main__`, which is the user's notebook namespace (M4).  WP-51 cleans them.
- **Truth script** [C §5]: `_wp_blocks` heads must be `scaffold|tool|<GAPS4 id>`.  WP-51 has no GAPS4 rows, so its blocks need a head kind of their own (an architect decision in Phase 3).
- **Python tiers** [C §5]:
  - `make test` runs on Stata's Python (`/opt/anaconda3`, which has IPython).
  - `make test-dev`/`test-all` run on the package manager 3.14 (no IPython) under `DASH_STRICT=1`, where a skip fails.
  - CI runs Python 3.11 without IPython.
- **Guide** [C §6]: `scripts/guide_examples.py` builds `.do` examples only, so a notebook example needs a builder of its own.
- **Prior art** [C §7]: `scripts/corpus/extract.py` `_scan` (paren and quote state, compound quotes) can be adapted; its `_PREFIX_RE` is too permissive and it ignores comments and `#delimit`.

## 8. Conflicts with discovery answers

| # | Discovery answer | Research finding | Resolution |
|---|---|---|---|
| R-C1 | Untrusted notebook: "the plain-text line shows in place of the graph until trusted" | JupyterLab never picks `text/plain` for a stripped `text/html`; the box is blank | **Ruled 18nov2026: the covered line.**  The same HTML output holds a line under the iframe, which the iframe covers when it renders: `dash graph: <file>. Trust this notebook to see it (File > Trust Notebook).`  The `text/plain` alternative is kept for exports and GitHub. |
| R-C2 | File size: "document it, no limits or warnings" | [W §7] advises a cap or opt-out (GitHub preview ~25 MB, hub proxy limits) | **Ruled 18nov2026: a text-only mode.**  `$dash_nbdisplay` = `text` shows only the `dash graph: <file>` line, with no embed.  Default unchanged (embed, no limits).  Values: empty (embed), `text`, `browser`. |
| R-C3 | (none) | JupyterLab 4.4.7's windowing reloads iframes on scroll | **Ruled 18nov2026: document the setting.**  The help says to use JupyterLab 4.5+, or on 4.0-4.4 to set Settings > Notebook > Windowing mode to contentVisibility. |

## 9. Trial-run list (batch 51.0), updated

M1-M12 from the draft stand.  Changes:
- **M7** is answered from source (`include` of a verbatim temp file).
- **M11** is answered from source (the cleanup transformer sees `%%stata` raw).

Both are still confirmed live.  Added:
- **M13** VS Code: the Bokeh save tool's PNG download from inside the sandboxed srcdoc iframe.
- **M14** Quarto render of the executed notebook; nbviewer if reachable without a server here.
- **M15** Load time and memory with 1, 5 and 20 pages in Chrome; Firefox and Safari by the maintainer.
- **M16** Does dash's page JS touch `localStorage`/`sessionStorage`?  Does it run cleanly in the sealed frame?
- **M17** `c(mode)` under pystata, and whether the browser opens today (with `$dash_nobrowser` set, read `r(open)` only).

## 10. Process note

The installed-sources researcher ran one `find` that stat'ed the root directory `/`.  It produced no output and changed nothing, but it breaks the "no system root" rule; it is reported to the maintainer.
