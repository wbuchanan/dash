# Installed-source research: pystata magics, IPython, ipykernel, Jupyter

Read-only reading of installed code, 18nov2026. Versions: pystata in /Applications/StataNow/utilities/pystata; IPython 9.7.0, ipykernel 6.31.0, jupyter_client 8.6.3, jupyter_server 2.16.0, nbclient 0.10.2, nbformat 5.10.4, nbconvert 7.16.6, jupyterlab 4.4.7, notebook 7.4.5 (all /opt/anaconda3, Python 3.13).
Paths below are relative to those roots. "Inference" marks anything the sources imply but do not state.

---

## 1. pystata

### 1.1 How `%%stata` runs a cell
- The cell magic is `PyStataMagic.stata`, decorated `@needs_local_scope @line_cell_magic` (ipython/stpymagic.py:103-105).
- It calls `_stata.run(cell, quietly=..., echo=..., inline=_config.stconfig['grshow'])` (stpymagic.py:286-289).
- `stata.run` (stata.py:165-375) splits the text with `cmd.splitlines()` (stata.py:219):
  - **One line** (stata.py:222-348): sent straight to `StataSO_Execute` through `_stata_wrk1` (stata.py:346-348), as if typed in the Command window. `mata`/`mata:`/`python`/`python:` alone start an interactive `input()` loop (227-318). A line starting with `//`, or wrapped in `/* ... */`, is echoed but not run (325-343).
  - **Several lines** (stata.py:349-363): the cell text is written **verbatim** to a Stata temp file and run with **`include`**, not `do`:
    ```
    tmpf = sfi.SFIToolkit.getTempFile()
    with open(tmpf, 'w', encoding="utf-8") as f: f.write(cmd)
    _stata_wrk2("qui include " + tmpf, ...)   # -qui
    _stata_wrk2("include " + tmpf, ...)       # default
    ```
- pystata does no preprocessing of the body. `#delimit`, `///` and `/* */` are left entirely to Stata's do-file parser inside `include`. Because the file is `include`d, it runs in the interactive level's local scope (Stata semantics; inference, not in Python source).
- **Consequence for a rewriter:** anything that rewrites `twoway ...` to `dash ...` before pystata sees it must parse `#delimit ;`, `///` continuations and comments itself. pystata hands the text to Stata unchanged.

### 1.2 Output echo and streaming
- `stconfig['streamout']` defaults to `'on'` (config.py:100-108).
- **Streaming mode** (`_stata_wrk2`, stata.py:98-122): a `stout.RepeatTimer` thread polls `config.get_output()` (Stata's output buffer) every **0.015 s**. It prints each chunk with `print(..., flush=True, file=config.stoutputf)` (stout.py:115-120, 149-195). `stoutputf` is `None` by default (config.py:98), so chunks go to `sys.stdout`.
  - Output is streamed **during** the run.
  - On an error (rc≠0, mode 1) the final chunk is **not printed**. The thread stores it in `callback` (stout.py:186-190), and `_stata_wrk2` raises `SystemError(err)` (stata.py:115-118). The Stata error log therefore arrives as the exception text.
- **Non-streaming mode** (stata.py:123-155): output is collected and printed after `StataSO_Execute` returns.
- While Stata runs, `sys.stdout`/`sys.stderr` are swapped to `StataDisplay`/`StataError`, which append to Stata's output buffer (stout.py:65-113). Python `print` calls made inside Stata's `python:` during a pystata run therefore go into Stata's buffer and come back through the poller.
- **Echo:**
  - `-nocmd` → `echo=False` → `RedirectOutput` runs `set showcommand off` around execution and `on` afterwards (stout.py:105-113).
  - The default `cmdshow` is `'default'`: a single line is not echoed (stata.py:320-323); a multi-line cell echoes `. cmd` lines through `include`.
- ipykernel 6.31 patches `threading.Thread.__init__`/`run`, so threads started during a request inherit that request's parent header (ipkernel.py:736-779). The poller thread's prints therefore land in the executing cell.

### 1.3 Graph display
- Before running, when `inline` is true: `StataSO_Execute("qui _gr_list on")` (stata.py:223-224 single line; 353-354 multi-line).
- After the whole cell finishes (stata.py:365-374): if `config.get_stipython()>=3`, it calls `grdisplay.display_stata_graph()`, then `qui _gr_list off`.
- `display_stata_graph` (ipython/grdisplay.py:36-164):
  1. Runs `qui _gr_list list` and reads `r(_grlist)` (grdisplay.py:9-17).
  2. For each name it runs `qui graph display <name>`, skipping the name when rc≠0 (120-123).
  3. It then runs `qui graph export "<ipython cache>/temp_graph<i>.svg|png", name(..) replace [width() height()]` and `display(SVG(filename=...))` or `display(Image(...))` (125-150).
  4. For the pdf format it exports `<cwd>/<n>.pdf` and displays an `<iframe src=...>` object (151-164).
- **Ordering:** graphs always come **after** all of the cell's text. Graph display runs only after `include` returns.
- **Error path:** if the cell errors, `SystemError` propagates out of `run` before display. Graphs are then not shown and **`_gr_list` is left on** (no `try/finally`).
- From the `%pystata` help: "if multiple graphs are generated, only the last one is displayed", unless `name()` is used (stpymagic.py:506-511). The name `Graph` is overwritten.
- **Implication:** pystata will display any named Stata graph that still exists in memory when a rewritten cell ends. If dash draws internal twoway graphs and drops them, the `graph display` rc≠0 skip hides them. If they survive, they appear.

### 1.4 Flags (stpymagic.py:193)
`allowopts = ['-d:', '-f:', '-force', '-doutd:', '-douta:', '-foutd:', '-fouta:', '-ret:', '-eret:', '-sret:', '-qui', '-nogr', '-gw:', '-gh:', '-nocmd']`
- Parsing: `shlex.split(line, posix=False)`. A flag ending `:` takes one value, and the value may not start with `-` (stpymagic.py:36-79).
- `-qui`: `run(..., quietly=True)` → `qui include tmpf` (stata.py:360-361), or `qui <cmd>` for one line (346).
- `-nogr`: saves `stconfig['grshow']`, calls `set_graph_show(False)`, runs with `inline=stconfig['grshow']` (now False, so `_gr_list` is never turned on), then restores (stpymagic.py:277-295).
- `-gw`/`-gh`: saves `get_graph_size_str('gw'/'gh')`, calls `set_graph_size(w, h)` for the cell, restores after (267-275, 291-292). Units are in/px/cm; the default unit is in. The values only feed `graph export width()/height()` (svg: cm→in; png: px at 96 dpi) in grdisplay.py:42-113.
- **Restores are not in `finally`:** after an error, `-nogr`/`-gw`/`-gh` settings stay changed.
- Line magic `%stata <cmd>`: `_stata.run(line)` with no flags (stpymagic.py:186-191). An empty line raises `SyntaxError`.
- `%pystata set graph_show|graph_size|graph_format|command_show|autocompletion|streaming_output` (stpymagic.py:494-681). `%mata`/`%%mata` (361-). `PyStataMagic` also registers a **`%help`** line magic that opens stata.com in a browser (683-725).

### 1.5 `stconfig['grshow']` and `set_graph_show`
- Default `stconfig = {grwidth:['default','in'], grheight:['default','in'], grformat:'svg', grshow:True, cmdshow:'default', autocomplete:'on', streamout:'on'}` (config.py:100-108).
- `set_graph_show(show, perm=False)` sets `stconfig['grshow']` to the bool. With `perm=True` it also persists through `_save_system_config("grshow", "1"/"0")` (config.py:769-802), which writes pystata's config file. Never use `perm=True` from dash.
- `run(..., inline=None)` reads `stconfig['grshow']` (stata.py:212-213).

### 1.6 Magic registration
- `config.init(edition, splash=True)` (config.py:211-285) loads the library, starts Stata and calls `_load_system_config()`. It then **imports `pystata.ipython.stpymagic`** (config.py:270-279).
- At import time stpymagic runs `get_ipython().register_magics(PyStataMagic)` (stpymagic.py:728-733). Without a shell, `get_ipython()` is `None`, so this raises `AttributeError`. That sets `stipython=2` and raises `IPyKernelError`, which `init` swallows.
- Completers are loaded when `autocomplete=='on'` (stpymagic.py:736-741).
- `stipython` codes:

  | Code | Meaning |
  |------|---------|
  | 1 | IPython missing |
  | 2 | no shell |
  | 3 | numpy missing |
  | 4 | pandas missing |
  | 5 | OK |

  Graphs display only when the code is ≥3 (stata.py:366).
- `pystata/ipython/__init__.py` also imports stpymagic, after `check_initialized()` (ipython/__init__.py:1-5).
- **`stata_setup` is not installed** in /opt/anaconda3 or the the package manager Pythons, so its source could not be read. Either way, registration happens only inside `config.init()` (via the stpymagic import), whatever calls it. Registration happens once per process (module import cache).

### 1.7 Stata's `python:` interpreter; `c(mode)`
- `_init_stata` passes `-pyexec <sys.executable>` (config.py:180-201):
  ```
  if splash is True: args = ['-pyexec', _get_executable_path()]
  else:              args = ['', '-q', '-pyexec', _get_executable_path()]
  ```
  Stata is loaded in-process with `cdll.LoadLibrary` (config.py:245). The host process imports `sfi` directly (stata.py:16) and calls `sfi.SFIToolkit`/`sfi.Macro` (stata.py:244; grdisplay.py:11). Stata's `python:` therefore runs in the **same interpreter** as the kernel (inference from the in-process design). It sees the same `sys.modules`, and `get_ipython()` works from inside a dash `python:` block.
- **Quirk:** with `splash=True` the argv has no leading `''` placeholder, so `-pyexec` sits in argv[0]. If `StataSO_Main` treats argv[0] as the program name, `-pyexec` is ignored in that case. This cannot be confirmed from the sources.
- **`c(mode)`:** not determinable from installed sources. No `-b` flag is passed (config.py:198-201), so `c(mode)` is presumably `""`, not `"batch"`. This needs a trial run to confirm.

---

## 2. IPython 9.7 / ipykernel 6.31

### 2.1 Transformer order
- `TransformerManager.__init__` (IPython/core/inputtransformer2.py:577-592) sets:
  - `cleanup_transforms = [leading_empty_lines, leading_indent, classic_prompt, ipython_prompt]`
  - `line_transforms = [cell_magic]`
  - token transformers `MagicAssign, SystemAssign, EscapedCommand, HelpEnd`
- `transform_cell` (inputtransformer2.py:635-644) runs `cleanup_transforms + line_transforms`, then the token transforms. **Cleanup transformers therefore see the raw `%%stata ...` header line and body** before `cell_magic` turns them into `get_ipython().run_cell_magic('stata', first_line, body)` (inputtransformer2.py:115-124).
- `InteractiveShell.input_transformers_cleanup` is a property that returns that **same list object** (interactiveshell.py:494-496). `input_transformers_post` is a separate list applied after everything (498-502, 3499-3502). By then the cell is Python source, so `post` is the wrong hook for a body rewrite.
- `InteractiveShell.transform_cell` (interactiveshell.py:3476-3504) runs the manager first. On a single-line result it also runs `prefilter_lines`, then `input_transformers_post`.
- **When it runs:** ipykernel `do_execute` calls `shell.transform_cell(code)` itself (ipkernel.py:405-410) **before** `run_cell_async`. IPython's `_run_cell` does the same (interactiveshell.py:3137-3142). `pre_execute`/`pre_run_cell` fire only after that (interactiveshell.py:3305-3307). **A `pre_run_cell` callback cannot rewrite the cell.**
- **`check_complete` also runs cleanup transforms** (inputtransformer2.py:692-697), skipping any with `has_side_effects=True`. It then treats a `%%` cell as complete only when it ends with a blank line (699-704). ipykernel `do_is_complete` uses this (ipkernel.py:652-663). A cleanup transformer must therefore be pure, fast and a no-op on cells that are not `%%stata`. Otherwise set `fn.has_side_effects = True` so completeness checks skip it.
- **Safest add/remove:**
  ```
  ip.input_transformers_cleanup.append(fn)
  if fn in ip.input_transformers_cleanup: ip.input_transformers_cleanup.remove(fn)
  ```
  Add it once and remove it by identity. Appending places it after IPython's prompt strippers.
- **Alternative that avoids transformers:** `find_cell_magic(name)` is `self.magics_manager.magics['cell'].get(name)` (interactiveshell.py:2582-2586), and `find_line_magic` uses `['line']` (2576-2580). Wrap the registered `stata` cell magic and replace the dict entry: the wrapper rewrites the body, then calls the original.
  - The wrapper must copy the attribute `needs_local_scope` (pystata's magic has it).
  - It should also copy `magic.MAGIC_NO_VAR_EXPAND_ATTR` and `MAGIC_OUTPUT_CAN_BE_SILENCED` if present. `run_cell_magic` reads them with `getattr` (2554-2571).

### 2.2 Magic dispatch and arguments
- `run_cell_magic(name, line, cell)` (interactiveshell.py:2525-2574):
  - A cell magic whose body is empty raises `UsageError` (2544-2548).
  - `line` goes through `var_expand` unless the function has `MAGIC_NO_VAR_EXPAND_ATTR` (2554-2558).
  - `@needs_local_scope` → `local_ns=self.user_ns` (2560-2561).
  - The call is `fn(line, cell, **kwargs)` (2563-2565).
- `run_line_magic` (2460-2513): same `var_expand` rule. `needs_local_scope` → `local_ns = sys._getframe(depth+1).f_locals`, the caller's frame (2501-2502, 2515-2523).
- `var_expand` (interactiveshell.py:3859-3885) uses `DollarFormatter`: `$name` and `{expr}` are evaluated in the user namespace, and any exception leaves the line untouched. pystata's `%stata` line and `%%stata` option line are both expanded this way. Stata `$global` or `{...}` text could be silently substituted when a matching Python name exists. **Use `@no_var_expand` on `%dash`.**
- The `%%` header is split by `lines[0][2:].rstrip().partition(' ')` (inputtransformer2.py:121): the magic name ends at the first space.
- `@line_cell_magic` functions receive `(line, cell=None)`; `cell is None` means line use (pystata pattern, stpymagic.py:186).

### 2.3 Events and display ordering
- IPython `run_cell`: `post_execute`, then `post_run_cell(result)` (unless silent), both in a `finally` (interactiveshell.py:3113-3123).
- ipykernel's async path triggers them itself in a `finally` after awaiting the cell (ipkernel.py:440-449). The sync path calls `shell.run_cell`, which triggers them (ipkernel.py:451-462).
- In both paths this happens **before** `do_execute` builds the reply (ipkernel.py:464-469). The display publisher's parent header is still the current request (`session.msg(..., parent=self.parent_header)`, zmqshell.py:145). **A `display()` from a `post_run_cell` callback lands in the same cell's output** (inference from this flow).
- `ZMQDisplayPublisher.publish` calls `_flush_streams()` (`sys.stdout.flush(); sys.stderr.flush()`) before sending (zmqshell.py:74-77, 128). Text printed before a `display()` appears above it.
  - **Caveat inside a pystata run:** `sys.stdout` is `StataDisplay`, whose `flush` is a no-op (stout.py:73-74). The poller may still hold up to 15 ms of Stata text, so a `display()` called from Stata's `python:` mid-run can appear **before** text Stata wrote just earlier (inference).
- Simplest ordering: display from the magic after `stata.run` returns. All text has been printed by then.

### 2.4 `display_id` / `update_display`
- `display(..., display_id=True)` generates an id and puts it in `transient['display_id']` (IPython/core/display_functions.py:248-259). It returns a `DisplayHandle` (286-287, 309-327).
- `update=True` without an id raises `TypeError` (256-257). `update_display(obj, display_id=...)` → `display(..., update=True)` (291-306).
- ipykernel sends `update_display_data` instead of `display_data` when `update=True` (zmqshell.py:139). `transient` is not saved in the notebook (docstring zmqshell.py:106-109).
- nbclient keeps `_display_id_map` and updates every output carrying that id in place (nbclient/client.py:394-401, 739-754).

### 2.5 `get_ipython()` and `.kernel`
- `IPython.core.getipython.get_ipython()` returns `InteractiveShell.instance()` if initialized, else `None` (getipython.py:18-23).
- ipykernel creates the shell with `kernel=self` (ipkernel.py:131-136). `ZMQInteractiveShell.kernel = Any()` (zmqshell.py:474).
- Terminal IPython has no `.kernel`, so use `getattr(ip, 'kernel', None)` to tell a kernel apart.

---

## 3. Rate and size limits
- **Server-side only**, in jupyter_server's `ZMQChannelsWebsocketConnection` (jupyter_server/services/kernels/connection/channels.py):
  - `limit_rate=True` (51-59)
  - `iopub_msg_rate_limit=1000` msgs/s (61-69)
  - `iopub_data_rate_limit=1000000` bytes/s (71-79)
  - `rate_limit_window=3` s (81-88)
  - `ServerApp.iopub_*`/`rate_limit_window` are deprecated aliases (serverapp.py:1929-1952), still forwarded (433-435).
- Enforcement (`_limit_rate`, channels.py:653-765) applies to iopub messages sent to the browser websocket.
  - **Only `stream` messages count toward the byte limit:** `byte_count = sum(len(x) for x in msg_list) if msg_type == "stream" else 0` (channels.py:687).
  - Counters reset on `status: idle` (663-669).
  - A message over a limit is dropped, and an "IOPub data rate exceeded" stderr notice is sent (729-763).
  - **A 10 MB `display_data` counts as 1 message and 0 bytes, so it is not limited.**
- Not enforced by ipykernel or by nbclient, which talk to ZMQ directly.
- **Message size:** neither ZMQ nor jupyter_client sets a maximum. jupyter_client `Session` sends large frames zero-copy above `copy_threshold` (jupyter_client/session.py:509, 855).
- Tornado's `websocket_max_message_size` defaults to 10 MiB (tornado/websocket.py:100, 332). It is read by `WebSocketHandler` for messages the server **receives** (docstring 210-215), not for server→browser writes, and jupyter_server does not set it.
- A 10 MB `display_data` is therefore deliverable. The cost is notebook size: nbformat stores the full HTML string in the `.ipynb`.

---

## 4. nbclient
- API: `nbclient.execute(nb, cwd=None, km=None, **kwargs)` → `NotebookClient(nb=nb, resources={'metadata': {'path': cwd}}, km=km, **kwargs).execute()` (nbclient/client.py:1294-1319). It returns the notebook with outputs filled in; write it with `nbformat.write`.
- Traits:
  - `timeout=None`: no per-cell limit (client.py:65-72)
  - `startup_timeout=60` (127-131)
  - `iopub_timeout=4` s to drain output after the reply (238-244)
  - `kernel_name=''` (193-200)
  - `allow_errors`, `record_timing`, `store_widget_state`, `shutdown_kernel`, `kernel_manager_class`, `interrupt_on_timeout`, `raise_on_iopub_timeout`
- **Kernel choice** (client.py:491-499): if `kernel_name` is empty it uses `nb.metadata.kernelspec.name`. If that is also empty, it builds `KernelManager(config=...)`, whose default `kernel_name` is `"python3"` (jupyter_client/manager.py:182).
- **How `"python3"` resolves** (jupyter_client/kernelspec.py):
  - The kernel dirs are `jupyter_path("kernels")` plus `~/.ipython/kernels` (189-200).
  - The native spec, built from `sys.executable` via `ipykernel.kernelspec.get_kernel_dict`/`make_ipkernel_cmd` (ipykernel/kernelspec.py:31-53), is used **only when no directory holds a `python3` spec** (kernelspec.py:212-221, 236-245, 263-269).
- **Path order for a venv** built with `--system-site-packages` on /opt/anaconda3:
  - `sys.prefix != sys.base_prefix` and the user owns it, so `prefer_environment_over_user()` is True (jupyter_core/paths.py:110-129).
  - The order is: `JUPYTER_PATH` entries, `<venv>/share/jupyter` (ENV, paths.py:249), the user dir `~/Library/Jupyter` (APPNAME capitalised on macOS outside the package manager, paths.py:28-32), then system `/usr/local/share/jupyter`, `/usr/share/jupyter` (paths.py:244-246).
  - `/opt/anaconda3/share/jupyter` is **not** on the venv's path.
- **User kernelspecs present** (not changed). `~/Library/Jupyter/kernels/python3/kernel.json` is the important one:

  | Directory | Kernel |
  |-----------|--------|
  | `julia-0.4` | Julia 0.4 |
  | `julia-0.6` | Julia 0.6 |
  | `pycharm-2694e385` | `/Users/billy/anaconda3/bin/python` |
  | **`python3`** | **argv `/Users/billy/anaconda3/bin/python3 -m ipykernel_launcher -f {connection_file}`** |
  | `umbra` | `/Users/billy/umbra/bin/python` |

  `/Users/billy/anaconda3/bin/python3` (a second Anaconda, python3.13) exists. **So `"python3"` from the venv resolves to that interpreter, not the venv's `sys.executable` and not /opt/anaconda3**, unless `<venv>/share/jupyter/kernels/python3` exists. (/opt/anaconda3's own spec, `share/jupyter/kernels/python3`, uses `/opt/anaconda3/bin/python -Xfrozen_modules=off`.)
- **Ways to pin `sys.executable` without touching user files:**
  - (a) Pass `km=AsyncKernelManager(kernel_name='python3', kernel_spec_manager=KernelSpecManager(kernel_dirs=[]))`. With no dirs, the native spec (`sys.executable`) is used (kernelspec.py:263-269). This is inference from the code paths; verify in a trial run.
  - (b) Set `JUPYTER_PATH` for the subprocess to a temp dir holding a `kernels/python3/kernel.json` that names `sys.executable`. `JUPYTER_PATH` comes first.
  - (c) `ipykernel install --sys-prefix` into the venv. This changes the venv.

---

## 5. nbconvert 7.16.6
- `HTMLExporter.sanitize_html = Bool(False)` (nbconvert/exporters/html.py:168-174) → `resources['should_sanitize_html']` (html.py:370).
- With the default `False`, both templates emit `text/html` **verbatim**:
  - lab: `{{ output.data['text/html'] }}` inside `<div class="jp-RenderedHTMLCommon jp-RenderedHTML jp-OutputArea-output" data-mime-type="text/html">` (share/jupyter/nbconvert/templates/lab/base.html.j2:185-190)
  - classic: `html_value=output.data['text/html']` (classic/base.html.j2:147-150)
  - So `<iframe srcdoc=...>` survives.
- Classic only: if the output metadata has `{'text/html': {'isolated': True}}`, the HTML is wrapped in `<iframe class="isolated-iframe" ... src="data:text/html;base64,...">` (classic/base.html.j2:151-158). The lab template has no such branch.
- With `sanitize_html=True`, `clean_html` → `bleach.clean(tags=[*bleach.ALLOWED_TAGS, "div","pre","code","span","table","tr","td"], attributes={**ALLOWED_ATTRIBUTES, "*": ["class","id"]})` (filters/strings.py:83-98). **`iframe`/`srcdoc` are not allowed**, so the iframe is escaped or removed, and `application/javascript` output is dropped (lab/base.html.j2:300-305).
- A separate `SanitizeHTML` preprocessor (preprocessors/sanitize.py:48-173) is not in HTMLExporter's default config (html.py:196-215).
- **Mime choice:** `display_data_priority` = `widget-view+json, application/javascript, text/html, text/markdown, image/svg+xml, text/vnd.mermaid, text/latex, image/png, image/jpeg, text/plain` (html.py:200-211). The template renders the **first** type in that order present in `output.data` (`output.data | filter_data_type`, templates/base/display_priority.j2:6-20).
  - `text/html` beats `text/plain`.
  - `application/javascript` would beat `text/html`; keep it out of the bundle.

---

## 6. JupyterLab 4.4.7 / Notebook 7.4.5
- In the built bundle `share/jupyter/lab/static/jlab_core.8aca991c1d97720da49a.js`, the HTML renderer (`@jupyterlab/rendermime` renderHTML, minified) does:
  ```
  if(!i){u=`${n}`;n=s.sanitize(n)} t.innerHTML=n;
  if(t.getElementsByTagName("script").length>0){ if(i){T.evalInnerHTMLScriptTags(t)} else { ..."This HTML output contains inline scripts..." Run button } }
  ```
  Here `i` = trusted. **Trusted output** (produced live in this session, or from a trusted/signed notebook) is set with `innerHTML` unsanitized and its scripts are evaluated. **Untrusted output** is sanitized.
- The apputils `Sanitizer._generateOptions` `allowedTags` (same file) is: `a, abbr, acronym, address, area, article, aside, audio, b, ... video, wbr`. It **does not include `iframe`**, and `srcdoc` does not appear in its `allowedAttributes` block. **Untrusted outputs therefore lose `<iframe srcdoc>`.**
- Practical meaning: live execution shows the iframe. Reopening a saved notebook that is not trusted shows it stripped. nbclient-executed notebooks are not signed, so they are untrusted on open unless `jupyter trust` is run.
- Notebook 7.4.5: `notebook/static/notebook_core.e0fcfe0884f9e1166813.js` bundles the same sanitizer code (`allowedSchemesByTag` present), but my pattern did not extract its `allowedTags`. It is presumably identical to Lab 4.4's `@jupyterlab/apputils`. This is not confirmed from installed sources.
