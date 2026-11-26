# Web research: showing dash pages inline in Jupyter notebooks

Researched 18nov2026. "Read" means the source was fetched and read for this report on 18nov2026.
**[unverified]** marks a claim from background knowledge that was not checked against a source
here. Treat those as things to confirm with a trial run before relying on them.

Design under study: `IPython.display.HTML('<iframe srcdoc="..." sandbox="allow-scripts allow-downloads allow-popups" ...>')`
holding a 3-10 MB self-contained page (inline BokehJS, hash CSP `default-src 'none'`), with a
`text/plain` fallback in the same mime bundle.

---

## 1. IOPub rate limits and output size limits

**jupyter_server 2.x (used by JupyterLab 4, Notebook 7 and JupyterHub single-user servers)**

- The limits now live on `ZMQChannelsWebsocketConnection`. The `ServerApp.iopub_*` and
  `ServerApp.rate_limit_window` traits are marked "DEPRECATED. Use
  ZMQChannelsWebsocketConnection.…" and default to unset.
  Source: `jupyter_server/serverapp.py` (main branch, read).
- Default `iopub_data_rate_limit = Float(1000000)` bytes/s. The window is `rate_limit_window`,
  which user error messages report as `3.0` s.
  Sources: `jupyter_server/services/kernels/connection/channels.py` (main, read);
  https://discourse.jupyter.org/t/iopub-data-rate-exceeded-jupyterlab/19404
- **Only `stream` messages count toward the data limit:**
  `byte_count = sum(len(x) for x in msg_list) if msg_type == "stream" else 0`.
  A `display_data` message counts 0 bytes and only adds 1 to the message-rate count
  (`status`, `comm_open` and `execute_input` are not counted at all). The check is
  `data_rate = _iopub_window_byte_count / rate_limit_window`. If a limit is exceeded, the
  message is **dropped** (not queued), the client gets the stderr notice "The Jupyter server will
  temporarily stop sending output", and the limits reset on the next `status: idle`.
  Source: `channels.py` (main, read).
  - **So a single 10 MB `display_data` message does not trip "IOPub data rate exceeded."** Only
    printing the HTML to stdout would trip it (10 MB / 3 s far exceeds 1 MB/s).
  - The message-rate limit (`iopub_msg_rate_limit`, believed to default to 1000 msg/s) is not at
    risk from one message per page. **[unverified default]**
- `channels.py` has no maximum outgoing message size. Tornado's `websocket_max_message_size`
  (10 MiB by default) limits only *incoming* frames (browser to server), so it does not affect
  kernel output. **[unverified]**
- Saving the notebook sends the whole `.ipynb` in one contents-API PUT. jupyter_server's
  `max_body_size` and `max_buffer_size` are believed to default to 512 MiB. Many 10 MB pages in
  one notebook approach that, and reverse proxies in front of JupyterHub (nginx
  `client_max_body_size`) can be far smaller. **[unverified; test on a hub]**

**Front-ends**

- JupyterLab 4 and Notebook 7 go through jupyter_server, so the rule above applies. No per-output
  byte cap for `text/html` was found in JupyterLab.
- VS Code's built-in notebook renderer (`extensions/notebook-renderers/src/index.ts`, main,
  read): `lineLimit` and `outputScrolling` apply only to stream, text and error outputs. The
  `renderHTML` function has no size limit or truncation. `backLayerWebView.ts` (read) sets no
  explicit output message size limit either; it records `outputSize` for telemetry only.
- VS Code with a **local** kernel talks to the kernel over ZeroMQ without jupyter_server, so no
  IOPub rate limiter applies. Connected to a **remote** Jupyter server or a hub, it goes through
  that server's websocket, so the jupyter_server rule applies. **[unverified]**

## 2. Untrusted notebooks

**JupyterLab 4 / Notebook 7 (both use JupyterLab's rendermime and sanitizer)**

- In `htmlRendererFactory`, `text/html` is `safe: true` with `defaultRank: 50`. The JavaScript
  factory is `safe: false`. Source: `packages/rendermime/src/factories.ts` (main, read).
- `preferredMimeType(bundle, safe)`: with `'ensure'`, only safe factories count. Source:
  `packages/rendermime/src/registry.ts` (main, read). Untrusted outputs are rendered with
  `'ensure'`, so **`text/html` (rank 50) still beats `text/plain` (rank 120), and the
  `text/plain` fallback is NOT shown.** The HTML is sanitized instead. (The output-area call
  `preferredMimeType(data, trusted ? 'any' : 'ensure')` and the rank of `text/plain` are
  **[unverified]**.)
- The sanitizer does not allow `iframe`. Its source says "'iframe' is allowed by Google Caja, but
  disallowed by default by sanitize-html", and the tag is commented out of `allowedTags`.
  `srcdoc` appears nowhere in the attribute allow-list, and `script` is not allowed.
  Source: `packages/apputils/src/sanitizer.ts` (main, read).
  **Result: an untrusted dash output renders as an empty box (the iframe is stripped), unless
  the HTML also carries visible, sanitizer-safe text outside the iframe.**
- When trust applies: "JavaScript and HTML in notebooks created on other machines are not
  trusted". "Any output generated by the current user is trusted". "Manually re-running a
  non-trusted cell will mark it as trusted". Trust is a signature in notebook metadata, checked
  at load and updated on save. Source: JupyterLab user docs, notebook page (latest, read):
  https://jupyterlab.readthedocs.io/en/latest/user/notebook.html
- How to trust:
  - **JupyterLab 4:** the shield icon in the status bar shows the state, and "Trust Notebook" in
    the command palette trusts the notebook (same source).
  - **Notebook 7:** use `jupyter trust file.ipynb`, or the "Trust Notebook" command, which is
    believed to be reachable from Notebook 7's command palette **[unverified]**. A Discourse
    thread (28jul2023 to 01aug2023) reports Notebook 7.0 losing the trusted state on reopen for
    notebooks made by older versions, while JupyterLab showed them as trusted. The thread records
    no resolution: https://discourse.jupyter.org/t/jn-7-impossible-to-save-keep-trusted-state-of-a-notebook/20668
  - Moving a notebook to another machine or user drops trust by design, because the signing key
    differs (krassowski, same thread).
- **Risk to test:** notebooks executed headlessly (nbclient, papermill, `nbconvert --execute`)
  are probably saved unsigned, so they would open untrusted. **[unverified]**

**VS Code**

- `renderOutputItem` for `text/html` (and SVG, JS) returns early when
  `!ctx.workspace.isTrusted`, so **nothing renders in Restricted Mode**. In a trusted workspace
  there is **no sanitizer**: the HTML goes through `element.innerHTML` (via a Trusted Types policy
  when one exists), and `domEval` re-creates each `<script>` so it runs.
  Source: `extensions/notebook-renderers/src/index.ts` (main, read).
- Whether VS Code then falls back to the `text/plain` item in Restricted Mode was not confirmed.
  **[unverified; likely blank]**
- The user trusts the folder through VS Code Workspace Trust (the Restricted Mode banner or
  "Manage Workspace Trust"). Jupyter's notebook signature is not used. **[unverified wording]**

## 3. VS Code: sandboxed srcdoc iframes, scripts and downloads

- Notebook outputs live in a webview. The webview host page
  (`src/vs/workbench/contrib/webview/browser/pre/index.html`, read) builds the content frame with
  sandbox `allow-same-origin allow-pointer-lock`, plus `allow-scripts` and `allow-downloads`
  when scripts are enabled (they are for notebooks). The host page CSP is `default-src 'none';
  script-src 'sha256-…' 'self'; frame-src 'self'; style-src 'unsafe-inline'`. That policy covers
  the host page, not the content frame. A 2022 audit lists the notebook frame as
  `allow-scripts allow-same-origin allow-forms allow-pointer-lock allow-downloads`:
  https://blog.doyensec.com/2022/10/27/jupytervscode.html (27oct2022).
- The output webview gets its own CSP (`default-src 'none'; script-src … 'unsafe-inline'
  'unsafe-eval'; img-src … https: http: data:; child-src https: data:; …`) **only when
  `notebook.experimental.enableCsp` is on**. By default the output document has no CSP.
  Source: `backLayerWebView.ts` (main, read).
- A nested `<iframe srcdoc sandbox="allow-scripts allow-downloads">` therefore sits inside a
  frame that allows scripts and downloads. Nested sandbox flags can only narrow, so scripts should
  run. **[unverified by a trial run]** The vscode-jupyter report "iframes are not working"
  (https://github.com/microsoft/vscode-jupyter/issues/6999) concerns plotly's file-based
  `iframe` renderer (`src="iframe_figures/…"`), not srcdoc (see item 7).
- **Downloads (Bokeh SaveTool):** VS Code's output preload intercepts clicks on `<a>` elements
  with `blob:` or `data:` hrefs. It turns them into a `clicked-data-url` message, which the host
  answers with a save dialog and `fileService.writeFile`. The listener is attached only to
  `window.document.body` of the output webview, and there is **no handling of nested iframes**.
  Sources: `webviewPreloads.ts` and `backLayerWebView.ts` (main, read).
  BokehJS's SaveTool clicks a `blob:` anchor *inside our srcdoc document*, so VS Code's handler
  never sees it, and the download falls to Electron's default handling. Whether that opens a save
  dialog, saves silently, or fails was **not found in any source. Needs a trial run.** A related
  report, TensorBoard's download button not working in VS Code, is at
  https://github.com/microsoft/vscode-jupyter/discussions/10594.
- In browser-hosted VS Code (code-server, vscode.dev), it is an ordinary browser download from a
  nested sandboxed frame. The `allow-downloads` rule in item 5 applies. **[unverified]**

## 4. HTML export, GitHub and nbviewer

- **nbconvert** (lab and classic templates): `HTMLExporter.sanitize_html` defaults to `False`
  ("Whether the HTML in Markdown cells and cell outputs should be sanitized … This should be set
  to True by nbviewer or similar tools"). By default `text/html` outputs, including
  `<iframe srcdoc>`, are written verbatim. Source:
  https://nbconvert.readthedocs.io/en/latest/config_options.html (read).
  - With `sanitize_html=True`, outputs go through bleach (nbconvert ≥ 7.1 replaced lxml with
    bleach), whose default allowed tags exclude `iframe`, so the page would vanish. Sources:
    https://nbconvert.readthedocs.io/en/7.1.0/changelog.html and the `SanitizeHTML` test noting
    "not … object, embed, iframe":
    https://sources.debian.org/src/nbconvert/7.17.0-1/tests/preprocessors/test_sanitize.py
  - nbconvert does not check notebook trust when exporting. **[unverified]**
- **Quarto** (`.ipynb` to HTML): no Quarto-specific sanitizer or srcdoc problem was found. Raw
  `text/html` outputs pass through pandoc as raw HTML. **[unverified; needs a trial run, including
  `embed-resources: true`]** One related Quarto bug: plotly's file-based `iframe` renderer showed
  the last figure repeated. It was fixed in plotly.py 6.0.1:
  https://github.com/quarto-dev/quarto-cli/issues/12061
- **GitHub preview:** it does not render rich HTML or JavaScript outputs (interactive plotly and
  Bokeh plots do not show). Sources: plotly community thread
  https://community.plotly.com/t/jupyter-notebooks-fail-to-load-in-github-gist/21844 and GitHub
  docs (old Enterprise Server 2.20 page)
  https://docs.github.com/en/enterprise-server@2.20/github/managing-files-in-a-repository/working-with-jupyter-notebook-files-on-github
  - Whether GitHub then shows the `text/plain` item, or a blank sanitized HTML block, was not
    found. **[unverified; check one real notebook]**
  - A forum claim puts GitHub's render cap near 25 MB without LFS. **[undocumented]**
    https://discourse.jupyter.org/t/is-there-a-maximum-size-of-jupyter-notebook-for-which-nbviewer-can-render/25931
  - A notebook with a few dash pages will pass any such cap quickly.
- **nbviewer** renders through nbconvert and shows JS and HTML outputs that GitHub's preview
  misses (same GitHub docs page). srcdoc iframes should survive unless nbviewer turns on
  `sanitize_html`. **[unverified]** nbviewer's size limit is unknown (forum thread above).

## 5. Browser limits and sandbox side-effects

- **srcdoc size:** no browser documents a cap on `srcdoc` or other attribute lengths. The only
  bounds are JS-engine string limits (hundreds of MB). **[unverified]**
  The 2 MB Chrome limit people cite is for **URLs**, so `src="data:…"` is the wrong vehicle and
  srcdoc is the right one. Source: Simon Willison, "URL limits investigation" (23dec2025):
  https://simonwillison.net/2025/Dec/23/url-limits-investigation/
  - A WebKit bug about very long attributes exists (https://bugs.webkit.org/show_bug.cgi?id=39427,
    old). Its current status was not checked.
- **Performance (estimates, not measured; no source found):**
  - The page is parsed twice: the outer output HTML (via innerHTML), then the srcdoc document.
  - Each iframe loads its own copy of BokehJS, so memory and parse time grow linearly with the
    number of pages in a notebook.
  - Measure load time and memory for 1, 5 and 20 pages in Chrome, Firefox and Safari before
    fixing a per-notebook budget.
- **JupyterLab windowing:** the 4.0 FAQ says "Since JupyterLab v4, notebook rendering is
  optimized to display only the cells needed. This has side effects with iframes". Outputs shown
  in iframes get reset when scrolled out and back, which means a 10 MB re-parse and lost
  zoom/pan state. JupyterLab **4.5.0** (around Nov 2025) made `contentVisibility` the default
  windowing mode (PR #17926).
  Sources: https://jupyterlab.readthedocs.io/en/4.0.x/getting_started/faq.html,
  https://newreleases.io/project/pypi/jupyterlab/release/4.5.0
  - Users on JupyterLab 4.0-4.4, or anyone who set `windowingMode: full`, will see reloads.
    Notebook 7's default was not checked. **[unverified]**
- **`allow-downloads`:** Chrome 83 blocked downloads from sandboxed iframes unless the frame has
  `allow-downloads`, which breaks canvas-save style downloads without it.
  Source: https://github.com/processing/p5.js-web-editor/issues/1443
  - Firefox supports the flag (82+) **[unverified]**. Safari's support was not checked.
- **No `allow-same-origin` (opaque origin):** `localStorage`, `sessionStorage`, IndexedDB and
  `document.cookie` throw `SecurityError`. This is per the HTML spec and MDN; no spec page was
  read here. **[unverified]**
  - Whether BokehJS touches any of these was not checked. dash's own page JS must wrap any
    storage use in try/catch.
  - `canvas.toBlob` and `URL.createObjectURL` work in opaque origins, and an inline-only page has
    no cross-origin images to taint the canvas. **[unverified]**
- **CSP inheritance:** an `about:srcdoc` document inherits the embedding document's CSP, and the
  sandboxed case was fixed in Firefox 2017, MFSA 2017-18 / CVE-2017-7788.
  Sources: WPT test `content-security-policy/inheritance/iframe-srcdoc-inheritance.html`
  (https://searchfox.org/firefox-main/source/testing/web-platform/tests/content-security-policy/inheritance/iframe-srcdoc-inheritance.html);
  WHATWG thread (Jun 2012)
  https://lists.whatwg.org/pipermail/whatwg-whatwg.org/2012-June/078745.html
  - Both policies apply: dash's meta CSP and the host's. JupyterLab's default header policy is
    `frame-ancestors 'self'` (plus a report-uri) **[unverified]**, and VS Code's default output
    document has no CSP (above), so neither should block dash.
  - A hub that sets a strict `script-src` header would block dash's inline scripts inside the
    iframe.
  - Firefox bug 1803475 (open): a srcdoc page's own meta-CSP schemeless host sources fail to
    match. This does not affect a hash-only policy.
    https://bugzilla.mozilla.org/show_bug.cgi?id=1803475

## 6. Deferring display to the end of a cell (IPython)

- **Events** (https://ipython.readthedocs.io/en/stable/config/callbacks.html, read):
  - `post_run_cell` "runs after interactive execution (e.g. a cell in a notebook)" and receives
    the `ExecutionResult`.
  - `post_execute` is "like `post_run_cell`, but fires for *all* executions, not just interactive
    ones". It receives no arguments.
  - Library code that skips the history/display machinery does not fire the `*_run_cell` events.
  - `ExecutionInfo.cell_id` was added in IPython 8.3. `ExecutionInfo.cell_meta` was added in 9.16.
    https://ipython.readthedocs.io/en/stable/whatsnew/version9.html
- **Prior art:** matplotlib-inline registers `shell.events.register("post_execute",
  flush_figures)`. `flush_figures` calls `display(fig, …)` for the figures queued during the cell
  and then clears the queue in a `finally`. So `display()` from a post-execution callback lands
  in the running cell's output, after everything the cell printed.
  Source: `matplotlib_inline/backend_inline.py` (main, read).
  - Because `post_execute` also fires for silent and comm executions, keep a queue and make the
    flush a no-op when the queue is empty, as matplotlib's `_draw_called` flag does.
  - `post_run_cell` is the narrower choice. It does not fire for silent executions, so a page
    built during one would wait until the next interactive cell.
- **Ordering:** a cell magic's body (pystata's `%%stata`, including Stata's streamed text) runs
  to completion before any post-execution callback. ipykernel flushes stdout/stderr before
  publishing `display_data`, so deferred pages appear after the Stata log. **[unverified for the
  flush detail]**
- **`display_id` / `update_display`:**
  - The alternative is to display a placeholder with `display(..., display_id=True)` during the
    magic, then `handle.update(...)` at the end.
  - This also works across cells, and nbclient applies `update_display_data` during headless
    execution. **[unverified]**
  - It costs an extra message and leaves a stale placeholder if the update never happens.
    Appending at `post_execute` is simpler and has precedent.
- **IPython 8 vs 9:**
  - The 9.x release notes record no change to `input_transformers_cleanup` or
    `input_transformers_post` (version9 page above). Both are documented since 7.17:
    https://ipython.readthedocs.io/en/stable/config/inputtransforms.html
  - IPython 9.0 removed the old `inputsplitter`/`inputtransformer` modules, deprecated since 7.0,
    so only `inputtransformer2` remains: https://sources.debian.org/data/main/i/ipython/9.8.0-1/IPython/core/inputtransformer2.py
  - 9.16 (backwards-incompatible): `run_cell_async()`/`should_run_async()` no longer call
    `transform_cell()` themselves. Callers must pass `transformed_cell`.
  - 9.16 (security): display objects now escape values put into quoted HTML attributes. dash
    builds its own string, so it must escape `srcdoc` itself with `html.escape(..., quote=True)`.
  - 9.10/9.16: prompt-stripping regex changes in the cleanup transformer.
  - 9.11 began dropping Python 3.11, and 9.13 restored 3.11 support.
  - Source for all four: https://ipython.readthedocs.io/en/stable/whatsnew/version9.html
  - Using `post_execute` avoids depending on transformer internals entirely.

## 7. Prior art

- **folium / branca:** `Figure._repr_html_` escapes the page into
  `<iframe srcdoc="{html}" style="position:absolute;width:100%;height:100%;…">` with **no
  sandbox**. Under it, it places
  `<span style="color:#565656">Make this Notebook Trusted to load map: File -> Trust Notebook</span>`.
  When trusted, the iframe covers the span. When untrusted, JupyterLab's sanitizer strips the
  iframe (item 2) and the span is what the user sees.
  Source: `branca/element.py` (main, read).
  **This is the direct answer to the blank-output problem: put the fallback message in the HTML,
  because `text/plain` is never chosen.**
- **Bokeh `output_notebook`:** loads BokehJS into the notebook page itself, not into an iframe.
  JupyterLab needs the `jupyter_bokeh` extension. You may need to trust the notebook for plots to
  re-render after reopening ("Trust Notebook", usually under File). VS Code is not mentioned.
  Source: Bokeh 3.10.2 docs, https://docs.bokeh.org/en/latest/docs/user_guide/output/jupyter.html (read).
- **plotly renderers** (https://plotly.com/python/renderers/, read):
  - `iframe` and `iframe_connected` write each figure to an `iframe_figures/` folder and embed
    `<iframe src=…>`, "resulting in a smaller notebook size". The files must travel with the
    notebook, and these renderers are the ones reported broken in VS Code (vscode-jupyter #6999)
    and Quarto (#12061).
  - `notebook` "adds a few megabytes to the notebook size".
  - `vscode` is an alias for the `plotly_mimetype` renderer, which needs a front-end extension.
  - Plotly has no srcdoc renderer.
- **ydata-profiling** `to_notebook_iframe()` also embeds its report in an iframe through
  `IPython.display`. Its exact attributes were not checked here. **[unverified]**
- **Lesson across these:** nobody ships a 10 MB-per-output inline iframe without either moving
  the payload out of the notebook (plotly `iframe`) or loading the library once per notebook
  (Bokeh, plotly `notebook`). folium's srcdoc pages are usually far smaller than 3-10 MB.

---

## Design implications (summary)

1. **Rate limit:** `display_data` is exempt from the IOPub data limit, so one 10 MB message is
   fine. Never send the page as stdout.
2. **Untrusted (JupyterLab / Notebook 7):** the iframe is stripped and `text/plain` is **not**
   shown. Put a visible, sanitizer-safe message (folium-style span, covered by the iframe) inside
   the `text/html` itself.
3. **VS Code Restricted Mode** renders no HTML at all. Trusted VS Code renders it unsanitized.
   SaveTool downloads from the nested iframe bypass VS Code's download interceptor: needs a
   trial run.
4. **JupyterLab < 4.5** (or `windowingMode: full`) reloads iframes on scroll.
5. **Notebook size:** 3-10 MB per page (plus escaping overhead) inflates `.ipynb` saves and git
   diffs, and pushes against GitHub preview limits and hub proxy body limits. Consider a size cap
   or opt-out.
6. **Exports:** nbconvert keeps the iframe unless `sanitize_html=True`. GitHub shows nothing
   interactive. Quarto and nbviewer are probably fine; needs a trial run.
7. **Sandbox:** keep `allow-downloads`. Without `allow-same-origin`, storage APIs throw, so guard
   any use. srcdoc inherits the host CSP, so a strict hub `script-src` would block the page.
8. **Deferred display:** use `post_execute` with a queue, as matplotlib-inline does. Escape
   `srcdoc` with `html.escape(quote=True)`.
