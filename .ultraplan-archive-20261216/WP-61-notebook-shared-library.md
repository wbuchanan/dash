# WP-61: one copy of the plotting library in a notebook

Planned 16dec2026. Branch `wp57`. Not started: waits on the user's go-ahead.

## 1. Summary

Today each graph a notebook cell draws is a whole saved page inside a sealed
frame, so each carries its own copy of the plotting library (BokehJS, 1.22 MB).
This package makes the notebook hold **one** copy, loaded into the notebook
page itself, with every graph drawn into the cell's output without a frame.
That becomes the default. `global dash_nbdisplay notshared` restores today's
sealed frames, and the first-use notice tells the user so.

### Measured on the guide's example notebook (12 graphs)

| Part | Now | Shared (expected) |
|---|---|---|
| Plotting library | 14.61 MB (12 copies) | 1.22 MB (1 copy) |
| The graphs' own descriptions and data | 3.32 MB (5.0 MB once escaped into frames) | 3.32 MB |
| Notebook page itself, cell text | 0.37 MB | 0.37 MB |
| **Total** | **20.35 MB** | **about 4.9 MB** |

The target named in the request was under 4 MB. One copy of the library gets
to about 4.9 MB; the rest is the graphs' own descriptions (0.26-0.42 MB each).
Section 9 (WP-61-07, optional) is the work that would be needed to go lower.

## 2. User stories

- US-1. As a notebook user I want a notebook with many dash graphs to be a
  quarter of its present size, so it opens quickly and can be shared.
- US-2. As a notebook user I want nothing to change in what I type: the same
  cells draw the same graphs at the same size.
- US-3. As a user who wants each graph sealed off from the notebook page, I
  want one documented setting that restores the sealed frames, and I want to
  be told about it the first time dash draws in a notebook.
- US-4. As a reader of a notebook exported to HTML, I want every graph to draw
  with no network access, as now.
- US-5. As a user who reopens a saved notebook, I want the graphs to draw once
  the notebook is trusted, and a plain line telling me what to do when they
  cannot.

## 3. Business requirements

- BR-1. Shared is the default: an empty `$dash_nbdisplay` means shared.
- BR-2. `global dash_nbdisplay notshared` gives today's behaviour exactly
  (sealed frame, per-page security policy, one library copy per graph).
- BR-3. `text` and `browser` are unchanged.
- BR-4. The first-use notice (N1) and `%dash status` name the mode and the
  opt-out.
- BR-5. No network request, ever, in either mode (the saved-page guarantee
  holds for notebooks too). No CDN.
- BR-6. Pages saved with `saving()` or `dash build, saving()` are unchanged:
  still whole, self-contained files. Only what the notebook shows changes.
- BR-7. A graph drawn shared looks the same as the framed one (whole-image
  comparison, the existing rule).
- BR-8. Nothing about `dash serve`.

## 4. What the user gives up in shared mode (to be stated in the help)

- The frame's seal. A framed graph's scripts cannot reach the notebook page;
  a shared graph's scripts run in the notebook page, like any other
  JavaScript output of a trusted notebook (Bokeh's own `output_notebook()`,
  plotly, ipywidgets).
- The per-page security policy (the `Content-Security-Policy` each saved page
  carries), which only applies inside a frame.
- Unchanged: a notebook that is not trusted runs no script in either mode,
  and shows the "Trust this notebook" line.

## 5. Technical design

### 5.1 What a cell's output holds

One `text/html` value (plus the existing `text/plain` line), no new MIME
types, so JupyterLab 4, Notebook 7, VS Code and nbconvert all treat it as
they treat today's output.

**Library block** (once per kernel session, see 5.2):

```html
<script type="text/javascript">
if (!window.__dash_bk || !window.__dash_bk["<version>-<sha12>"]) {
  /* bokeh.min.js, and any further bundle the page needs */
  window.__dash_bk = window.__dash_bk || {};
  window.__dash_bk["<version>-<sha12>"] = window.Bokeh;
}
</script>
```

The guard makes a second copy in the same notebook harmless (it is skipped),
and the key keeps two Bokeh versions in one notebook apart.

**Graph block** (every graph and every `dash build` page):

```html
<div class="dash-nb dash-nb-shared" style="<same box rules as the frame>">
  <span>…covered line…</span>              <!-- shown until the graph draws -->
  <div id="dash-nb-<uuid>"></div>           <!-- host; gets a shadow root -->
  <script type="application/json" id="dash-nb-<uuid>-doc">…</script>
  <script type="text/javascript">/* waits for __dash_bk[key], attaches a
     shadow root to the host, puts the page's own styles and body there,
     embeds the document, hides the covered line; after 10 s without the
     library, replaces the covered line with the "library missing" line */
  </script>
</div>
```

- The **shadow root** keeps dash's page styles (title, subtitle, KPI cards,
  the `dash build` grid, `layout(bs)`) from touching the notebook and the
  notebook's styles from touching the graph. It replaces the frame as the
  style boundary.
- Sizing reuses `_dash_nb_measure` and the box rules of `_dash_nb_frame_html`
  unchanged (fixed pages at their size; stretching pages at their ratio).
- The page's small own scripts (the resize script, tool scripts) run inside
  the graph block's function, scoped to the shadow root.

### 5.2 Where the one copy lives

- The library block goes out with the **first graph a kernel session draws**
  (in the same output, before the graph block), and with `dash notebook` /
  `%load_ext dash_magic` never (they draw nothing; an output that is cleared
  as routinely as a setup cell must not hold it).
- `%dash library` (new line magic) writes the library block again, for a
  notebook whose carrying cell was cleared or deleted.
- A kernel restart followed by re-running some cells can leave two copies in
  the file; the guard skips the second. Re-running the whole notebook leaves
  one.
- Missing library (carrying output cleared, then reopened): each graph shows
  `dash graph "<title>".  The plotting library is not in this notebook: run
  %dash library in a cell, or run the notebook again.`

### 5.3 Pages that still get a frame in shared mode

Decided by the renderer per page, silently, no message:
- a page with a tile-map background (its policy allows the tile host; D141),
- any page the trial run (WP-61-01) shows cannot be drawn in a shadow root.

### 5.4 Mode names

| `$dash_nbdisplay` | Meaning | Status line |
|---|---|---|
| empty | shared (new default) | `dash: graphs are shown in the notebook, sharing one copy of the plotting library (global dash_nbdisplay: shared).` |
| `notshared` | sealed frame each (today's default) | `dash: graphs are shown in the notebook, each sealed in its own frame (global dash_nbdisplay: notshared).` |
| `text` | unchanged | unchanged |
| `browser` | unchanged | unchanged |

Refusal text becomes `dash: global dash_nbdisplay must be empty, notshared,
text or browser, not "<value>".` (dash.ado `_dash_nbdisplay_check`, Mata
compare at dash.ado:13772-13823, and `BAD_DISPLAY` in dash_magic.py).

### 5.5 The first-use notice (N1), new text

```
dash: from here on, graphs in %%stata cells are drawn by dash.
      graph export, combine, save and display cannot use a graph dash
      draws, so in these cells they are skipped, with a note below the
      graphs.  Each graph carries the data it plots into the notebook.
      The notebook holds one copy of the plotting library, which the
      graphs share; they are drawn in the notebook's own page.  To seal
      each graph in its own frame under its own security policy, at
      about 1.2 MB more a graph, type: global dash_nbdisplay notshared
      Run a cell as %%stata -nodash to have Stata draw it; %dash off
      turns dash off.  A notebook you did not run yourself shows its
      graphs once you trust it.
```

(Also fixes "twoway graphs": cells draw every graph command now.) N2, the
`%%dash` first-use notice, gains the same three library lines.

### 5.6 Files touched

| File | Change |
|---|---|
| `dash_render_notebook.py` | `_dash_nb_shared_html` (graph block), `_dash_nb_library_html` (library block), `_dash_nb_parts` (splits a drawn page into library, document, styles, body, own scripts), `_dash_nb_needs_frame`; `_dash_nb_queue` takes mode `shared`; `_dash_nb_flush` emits the library once per session (`_DASH_NB_STATE["library"]`) |
| `dash_render_renderer.py` | keep the drawn page's parts for the notebook route (no change to the saved file's bytes) |
| `dash.ado` | `_dash_nbdisplay_check` and the mode passed to the renderer: empty → `shared`, `notshared` → `embed` |
| `dash_magic.py` | `N1`, `N2`, `DISPLAY`, `BAD_DISPLAY`, `%dash library`, status |
| `dash.sthlp` | Jupyter notebooks section: Display modes, notice text, what shared gives up (section 4), `%dash library`, the missing-library line |
| `docs/guide/guide.md`, `README.md` | one paragraph each |
| `scripts/guide_notebook.py` | none expected; rebuild the page |
| `CHANGELOG.md` | entry; version 0.11.0 (a default changes) |

Impact analysis (GitNexus) is run on each existing function before it is
edited; `_dash_nb_queue`, `_dash_nb_flush` and `_dash_nbdisplay_check` are
the ones with callers.

## 6. Work packages, in order

**WP-61-01 Trial run (decides the design; no shipped code).**
In scratch: one library block and two graph blocks built by hand from two
drawn pages (one plain graph, one `dash build` page with a title and KPI
cards). Checked in: nbconvert's HTML export (headless Chrome), JupyterLab 4
and Notebook 7 (the loopback, token-only, headless server the 20nov2026
ruling allows). Questions it must answer:
1. Does a script inside `text/html` output run in each front-end for a
   trusted notebook, and in the export?
2. Can BokehJS embed a document into an element inside a shadow root
   (`Bokeh.embed.add_document_standalone` with the element)? If not: styles
   scoped by a class prefix instead of a shadow root.
3. Do toolbar, hover, zoom, PNG save, linked panels, filters, play and dash's
   tools work outside a frame?
4. Does a reopened, trusted notebook draw its graphs in cell order when the
   library block is in an earlier cell? In a later cell (the graph block's
   wait)?
5. Whole-image comparison of each shared graph with its framed twin.
6. Which code strings repeat across graphs, how large, and does a CustomJS
   that calls a shared function draw and behave the same?
Stop and report if 1 or 3 fails in a tested front-end.

**WP-61-02 Renderer: page parts and the two blocks.**
`_dash_nb_parts`, `_dash_nb_library_html`, `_dash_nb_shared_html`,
`_dash_nb_needs_frame`. Pure functions.

**WP-61-03 Queue and flush.** Mode `shared`; library once per session;
fallback to a frame per 5.3; `notshared` path byte-identical to today's.

**WP-61-04 Mode word and messages.** dash.ado check, dash_magic.py texts,
`%dash library`.

**WP-61-05 Help, guide, README, changelog, version.**

**WP-61-06 Rebuild the guide's notebook page; front-end check.** Record the
page's new size in the changelog (not in a test).

**WP-61-07 One copy of dash's own code (part of the work; design settled
by the trial run).** No renderer change and no change to saved pages: the
notebook layer replaces each `code` string of a graph's document by a marker
holding its digest, writes each distinct string once per kernel session into
`window.__dash_js[<digest>]` (in the output of the first graph that needs
it), and the graph's script puts the strings back before it embeds the
document. `notshared` frames are untouched.

## 7. Test plan

Existing tests are rewritten where the behaviour changes; new tests only for
new functions. No test of a file's size, of help wording, or of any network
service. Notebook tier on `.venv-notebook`; the rest on Stata's Python.

| Test | File | What it holds |
|---|---|---|
| `_dash_nb_parts` splits a drawn page; the parts rebuild the same Bokeh document | `test_notebook_display.py` | unit |
| `_dash_nb_library_html`: guarded, keyed by version and digest, holds every bundle the page needs | same | unit |
| `_dash_nb_shared_html`: box rules equal the frame's for fixed, stretching, `layout(bs)` and negative-band pages (loop over the existing frame fixtures); title and covered line escaped; a `</script>` in data cannot close the block | same | unit |
| `_dash_nb_needs_frame`: tile-map page yes, plain graph no | same | unit |
| flush: first graph of a session carries the library, the second does not; `notshared` output equals today's frame output; `text` unchanged | same (rewrites the embed tests) | unit |
| mode check: empty, `notshared`, `text`, `browser` accepted; `embed`, `shared`, capitals refused with the new text | `test_notebook.cscript`, `test_notebook_ipython_api.py` (rewrite) | Stata + Python |
| N1, N2, status, `%dash library` | `test_notebook_ipython_api.py` (rewrite the pinned texts) | unit |
| a kernel run: three graph cells give one library block and three drawn graphs | `test_notebook_kernel_live.py` (rewrite) | notebook tier |
| the exported page in headless Chrome: every graph draws, sizes match the framed run, no console error, no network request; hover and zoom respond | `test_notebook_browser.py`, `test_notebook_frame_chrome.py` (rewrite for both modes) | notebook tier |
| library block removed from the page: each graph shows the missing-library line | `test_notebook_browser.py` | notebook tier |
| a later library block (graph first, library after): graphs draw | same | notebook tier |
| every family still draws in a cell: the existing `test_notebook_graph_bar.py`, `test_notebook_network_map.py` pass in shared mode | existing | notebook tier |
| JupyterLab 4 and Notebook 7 live | `test_notebook_frontends.py` (release tier, on request) | front-end |

Closing: the covering files after each package; the whole suite, the
notebook tier and the certification tiers only on the user's word.

## 8. Risks

| Risk | Handling |
|---|---|
| A front-end does not run scripts in `text/html` output | WP-61-01 settles it before any shipped code; fallback is Bokeh's own two MIME types |
| BokehJS cannot embed inside a shadow root | class-prefixed styles instead; decided in WP-61-01 |
| A user clears the cell that holds the library | the missing-library line and `%dash library` |
| GitHub's notebook viewer | shows the plain line in both modes, as now (it strips frames and scripts alike) |
| Quarto, VS Code | "expected to work (not checked)", as the help says now |
| Two dash versions' graphs in one notebook | library keyed by version and digest; each graph asks for its own |
| The default changes for existing users | version 0.11.0, changelog, the notice |

## 9. Open points for the user

1. Settled 16dec2026: WP-61-07 is part of the work.
2. The opt-out word: `notshared` as suggested.

## 10. Trial run WP-61-01: findings (16dec2026)

Built by hand in scratch from the twelve frames of the guide's notebook page;
no shipped code changed.

| Question | Finding |
|---|---|
| 1. Scripts in `text/html` output | Run in JupyterLab 4 and Notebook 7 for a trusted notebook and a live run, and in nbconvert's export. Untrusted: nothing runs, the covered line shows. |
| 2. Shadow root | BokehJS 3.8 embeds into an element inside a shadow root when the render item's root is given as the element (`embed_items(doc, [{docid, roots: {id: element}, root_ids}])`). |
| 3. Outside a frame | Toolbar present, drag-pan moves the range, hover tooltip appears; no console error. BokehJS leaves one empty `bk-Notifications` div per graph on the page body (harmless). |
| 4. Order | Library before or after the graphs: both draw (JupyterLab, Notebook 7, export). Library absent: the missing-library line after 10 s. |
| 5. Same picture | All twelve graphs, shared against framed, at the frame's own box rules, under hostile page styles: 0 differing pixels of 6.2 million. |
| 6. dash's own code | 13 distinct `code` strings across twelve graphs, byte-identical between graphs: 2.91 MB as written, 0.32 MB once each. |

Size of the example page: 20.35 MB now; **about 2.37 MB** with one library
and one copy of each code string (measured on the hand-built page).

Design changes the trial forced:
- A graph's script finds its own block with `document.currentScript`, never
  by id: JupyterLab keeps earlier notebooks open in the same page, so an id
  can occur twice (it failed that way in the first run).
- The document JSON is written with `<`, `>`, `&` as `\u` escapes, not HTML
  entities, since the script parses it itself.
- A graph that waited past 10 s still draws if the library arrives later
  (register with the library block instead of giving up).

## 11. Trial run, second part (16dec2026): dashboards, filters, tools

Whole pages of the guide (docs/guide/examples/*.html) drawn shared in a
shadow root, against the page itself in the same size of window, as
whole-image pixel comparisons before and after the same action. Twelve
pages: explore, tables, filters, kpi, tabs, linked, survival, own-types,
brush-filter, first-dashboard, networks-maps, model.

| Trialled | Result |
|---|---|
| The page as drawn (12 pages; `layout(bs)`, `layout(r c)`, KPI cards, tabs, table, by()) | 0 differing pixels on every page |
| Every filter moved (dropdown, multi, slider, range) | 0 differing pixels (6 pages) |
| A selection on linked panels | 0 |
| Second tab | 0 |
| Play pressed (slider ran 1900 to 1909 in both), Reset | same values, 0 |
| Every toolbar button clicked | 0 (4 pages) |
| Download CSV, the toolbar's save | the same download fires in both |
| Hover tooltip, linked crosshair | same text, same crosshair positions; the tooltip region was compared by eye only |
| Narrow box in a wide window (600 and 820 px box, window 400 px wider) | 0 (5 pages) |
| Page narrowed after drawing (1000 to 600 px); the page's resize script | 0 (5 pages) |
| JupyterLab 4 and Notebook 7, saved-and-trusted and live: a filter+play page, a four-filter page, a table page | all draw, no console error |

What the design needs for that (each found by a failure in the trial):
- **Inherited styles**: the notebook's text colour and font cross a shadow
  boundary, and a notebook rule on the host beats `:host`. The shadow tree's
  first box (`.dash-body`) carries `all: initial`.
- **Root-relative sizes**: `rem` in dash's page styles follows the notebook's
  root font; written as px (x16) for a shared block.
- **Breakpoints**: the grid's `@media (min-width)` rules follow the window,
  not the cell; written as `@container` rules on the host
  (`container-type: inline-size`).
- **`html, body` rules** of the page become rules of `:host, .dash-body`.
- **Library parts**: the core, widgets and tables bundles are each written
  once under their own digest; a graph waits for every part it needs. (One
  block keyed by the set failed: a table page after a plain one could not
  find `DataTable`.)
- The page's own scripts run after the embed, once per block.

Still not trialled: VS Code and Quarto (not checked, as now); a tile-map
page (keeps its frame, D141); two different Bokeh versions in one notebook;
a user's own `bokeh.io.output_notebook()` in the same notebook.

## 12. Trial run, third part (16dec2026): what a real notebook does to it

The trial scripts are kept in `dash-wt/_trial60/wp61/` (`trial3.py`, the
block builder and headless scenarios; `trial_fronts.py`, JupyterLab 4 and
Notebook 7 live; `trial4.py`, timing and clearing up; `tile_detect.py`).

| Trialled | Result |
|---|---|
| **dash's own copy of the library**: loaded without leaving or changing `window.Bokeh`; every code string bound to dash's copy | 3 pages x 5 actions, 0 differing pixels; the page's global stays undefined |
| **A user's own Bokeh plot in the page**, before and after dash's graphs (headless), and live in both front-ends with `bokeh.io.output_notebook(INLINE)` and `show()` | both draw; the user's global is theirs (1 document), dash's copy separate (its own documents); no console error. One 1-px difference along the overview box's outline on one page while the other Bokeh is present (cause not found; imperceptible) |
| **Three dashboards in one page**, each acted on in turn (filters, selection, play, toolbar) | the one acted on matches its own page, the other two are untouched: 36 comparisons, 0 differing pixels |
| **The same output twice** | both draw; acting on the first leaves the second as it was |
| **An output removed** (a cell run again or cleared) | the rest keep working, no error; its document stays in memory unless cleared up |
| **Clearing up** a removed output (remove its views, clear the document, drop it from the list) | documents 2 to 1, views 18 to 12, no error, the other graph still 0 differing pixels after its filters move |
| **Run again in JupyterLab and Notebook 7** | the old output's node is detached from the page (its root is the output node, not the cell); a cell scrolled far away stays attached. So "detached" is a safe sign to clear up |
| **Cell id** | the kernel sees `cellId` in both front-ends, so dash can tell that the cell holding the library is being run again and write the library again |
| **Off-screen cells** | each toolbar's row is whole once its cell is on screen (15 of 16, 14 of 15, as in a frame), including the graph drawn off screen |
| **Dark theme** (JupyterLab Dark) | the graph's box stays white |
| **Hover tooltip in the front-ends** | beside the pointed marker, Bokeh's own colours; it is attached to the page body, as in every Bokeh notebook |
| **Save as PNG, dash's Save as SVG and Save dashboard** | real files written by all three in both; the PNGs pixel-identical (2 pages); the SVGs the same length, differing in generated ids |
| **Tile-map page** | told from its document alone (`WMTSTileSource`, `TileRenderer`), never opened; it keeps its frame |
| **Time to show twelve graphs** | shared about 0.5 s, framed about 0.9 s (three runs each, headless Chrome) |

Not trialled, and why:
- **Two different Bokeh versions**: only Bokeh 3.8.0 is installed under
  Stata's Python. The design does not depend on the version (each part is
  held under its own digest and each graph asks for its own), and a second
  copy of 3.8.0 as the user's global was trialled.
- VS Code and Quarto (left out by the user's word).

Design points added by this part:
- dash keeps its **own copy of the library**; `window.Bokeh` is restored to
  what it was after each part loads; each code string starts with a line
  binding `Bokeh` to dash's copy, and the page's own scripts are given it.
- A **removed output is cleared up**: each block notes its document; when its
  box is no longer in the page, its views are removed and its document
  cleared and dropped.
- The **library is written again** when the cell that holds it is run again
  (the kernel's `cellId`); where a front-end gives no cell id, it is written
  with every graph of that cell's later runs.
- A test harness lesson: Chrome's whole-page capture resizes the page; the
  comparisons use plain captures.

## 13. Built (16dec2026, WP-61-02 to WP-61-07)

As designed in sections 5 and 12, with these points settled while building:

- **Mode words.** dash.ado hands the renderer `shared` (global empty), `embed`
  (`notshared`) or `text`; `_dash_nb_queue` takes all three.
- **A page that cannot be shared is framed, silently**: a map-tile page, and
  any page `_dash_nb_parts` cannot take apart (no inline library, no
  document).
- **Which cell holds what** (`_dash_nb_carry`): the kernel session keeps each
  library part and code string and the cell and run that wrote it.  One is
  written when new; and again, with everything else that cell held, when that
  cell runs again; never twice in one run.  A front-end that sends no cell id
  (nbclient) gets each once a session.
- **`%dash library`** writes what the session has drawn with; before any graph
  it prints one line and writes nothing (a fresh kernel cannot know which
  parts a reopened notebook's graphs need; running a graph cell writes them).
- **An undrawn graph's host has no height**, so the covered line is what a
  reader of an untrusted notebook sees and can select.
- **Other library parts wait for the core**, so their cell may come before
  the core's in a reopened notebook.
- The frame-based notebook tests read both kinds of graph; the fixture
  notebook gained a `notshared` cell; two tests that read the page out of a
  frame set `notshared` in their cell.
