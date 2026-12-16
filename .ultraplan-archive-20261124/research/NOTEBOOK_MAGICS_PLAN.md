# WP-51 · twoway in Jupyter notebooks, drawn by dash -- plan

> Source: `PhilSchummSuggestion.md`.  Status: **draft; rulings of 18nov2026 applied (D-51.1, D-51.2, D-51.3 `name()`, D-51.8, D-51.9's environment), the rest awaiting ratification**.
> Scope chosen by the maintainer:
> - **17nov2026:** notebook **line and cell magics**, a **text rewrite** of `twoway`/`tw` to `dash`, and a **session-wide switch** so the user turns it on once.
> - **18nov2026:** the shortcut commands are rewritten too; `name()` goes to dash; in a dash-enabled cell or line, `graph export` and `graph combine` are **skipped**, the dash graphs are shown, and a message below them says how to have Stata draw them instead.

---

## 1. Summary

A Stata user working in Jupyter through pystata types `twoway`, `tw`,
`scatter`, `graph twoway`… as usual.  After one `%dash on` (or none, with
the preference set), every `%%stata` cell is rewritten before it runs:
the command word becomes `dash`, so the cell output shows an interactive
Bokeh page instead of Stata's SVG.  `%%dash` does the same for one cell, and
`%dash <command>` for one line.  Text that is not a twoway command is never
changed, and the cell keeps its line count, so Stata's line numbers in
errors stay correct.

`graph export` and `graph combine` cannot use a graph dash draws.  So in a
cell or line where dash is on, they are skipped.  The cell's dash graphs are
shown, and a message below them says what was skipped and how to run the
cell through Stata's twoway instead, so that `graph export` writes a file
and `graph combine` draws.  The magics also print a notice saying this, the
first time they are used in a kernel and on `%dash on`.

Pieces:

| # | Component | New/changed files |
|---|-----------|-------------------|
| C1 | Rewriter: statement splitter, rewrite table, skip of `graph export`/`graph combine`, detectors (pure Python) | `dash_magic.py` (new) |
| C2 | IPython magics: `%%dash`, `%dash`, the session switch | `dash_magic.py` |
| C3 | `graph export` / `graph combine`: the skip command, the notice and the messages | `dash_magic.py`, `_dash_skip.ado` (new) |
| C4 | Inline display of dash pages in a notebook cell | `dash.ado`, `dash_render.py` |
| C5 | Loading: `dash notebook` (this kernel), `dash_setup, notebook` (every kernel) | `dash.ado`, `dash_setup.ado`, `dash_setup_lib.py` |
| C6 | Help, README, CHANGELOG, package manifest | `dash.sthlp`, `dash_setup.sthlp`, `README.md`, `CHANGELOG.md`, `dash.pkg` |

---

## 2. Facts this plan rests on

"Read" means read from source; "measured" means run on StataNow 19.5 console
(`arch -arm64 /usr/local/bin/stata-mp -b`), 18nov2026.  Nothing has been run
under pystata or Jupyter yet: batch 51.0's trial run (section 7) does that.

| # | Fact | How known |
|---|------|-----------|
| F1 | pystata loads Stata into the kernel's process and passes `-pyexec sys.executable` (`pystata/config.py` `_init_stata`); `ipython/grdisplay.py` imports `sfi` in the kernel.  So Stata's `python:` blocks, and dash's renderer, run in the notebook's interpreter. | read |
| F2 | pystata shows only the graphs Stata listed with `_gr_list` during the run, exported to SVG (`stata.py` 224, 354-374; `grdisplay.py` `display_stata_graph`).  A twoway rewritten to `dash` draws no Stata graph, so no duplicate SVG. | read |
| F3 | `%%stata` is `PyStataMagic.stata(line, cell, local_ns)`, `@needs_local_scope @line_cell_magic`, registered by `ip.register_magics` when `stata_setup.config()` imports `stpymagic` (`stpymagic.py` 95-105, 730).  Its flags: `-d -f -force -doutd -douta -foutd -fouta -ret -eret -sret -qui -nogr -gw -gh -nocmd` (`allowopts`, line 193).  `-nogr` sets `pystata.config.stconfig['grshow']` to False for the run (lines 277-295). | read |
| F4 | Accepted as commands: `twoway`, `tw`, `two`; `graph`/`gr` followed by `tw`, `two`, `twow`, `twoway`; `scatter`, `sc`, `line`; `twoway(scatter …)` with no space; prefixes `quietly`, `capture:`, `qui:`, `frame default:`.  Refused r(199): `twow`, `twowa`, `gra`, `grap`, `TWOWAY`, `Twoway`.  `tsline`/`tsrline` are commands (r(111) only because the data were not `tsset`). | measured |
| F5 | `graph export` takes `export` or `expor` (`expo` is r(110)); `graph combine` takes the full word only (`comb`, `combin` are r(4023)); `gr` works for both. | measured |
| F6 | `which on` returns 0; `which off`, `which status` return r(111). | measured |
| F7 | dash declares `NAME()` (full word), `SAVing()` (minimum `sav`) and `NODRAW` (full word) with twoway's minimum abbreviations (`dash.ado` 1014, 1033). | read |
| F8 | dash opens a page in two places, both after a decider: the one-line form (`dash.ado` 14354-14385, `_dash_browser_wanted` at 12321) and `dash build` (16831-16836, `_dash_dashboard_browser` at 12369); the opener is `_dash_open_page` (12420).  `dash serve` decides at 17033.  GitNexus does not index `.ado` files (impact: UNKNOWN), so these callers were found by text search; tests that read them: `test_serve_browser.cscript`, `test_nodraw_honoured.cscript`, `test_packaging.py`, `test_command_form.py`, `program_coverage_map.py`. | read |
| F9 | A saved page is self-contained, 2.9-9.6 MB (`docs/guide/examples/kpi.html`, `docs/gallery/scatter-2.html`), with a hash-based CSP (`default-src 'none'`).  It cannot be spliced into the notebook's own page; it goes in an iframe. | read |
| F10 | Prior art: `scripts/corpus/extract.py` `_PREFIX_RE`/`to_dash` converts twoway lines to dash for the corpus.  It accepts `gra`, `grap`, `twow` and `twowa`, which F4 shows Stata refuses as commands, so the magic must not reuse it unchanged. | read |
| F11 | Stata's configured Python is `/opt/anaconda3/bin/python3` (3.13.9; `~/.stata19/console/stata19.rc` `pyexec_64`).  It has IPython 9.7.0, ipykernel 6.31.0, nbclient 0.10.2, nbformat 5.10.4, nbconvert 7.16.6, bokeh 3.8.0, numpy 2.3.5, pandas 2.3.3 and pytest 8.4.2.  `stata_setup` is not installed: pystata loads with `/Applications/StataNow/utilities` on `sys.path`.  the package manager's `the development interpreter` has neither IPython nor pystata and is not used for WP-51. | measured |
| F12 | dash's `saving()` appends `.html` to a name without it and replaces a `.gph` suffix, or a suffix `graph export` writes, with a note (`dash.sthlp` 2069-2075, 2208-2213).  So a twoway's `saving(fig1)` or `saving(fig1.gph)` runs under dash and writes `fig1.html`. | read |
| F13 | `.claude/hooks/block-stata-gui.sh` blocks only the GUI binary and `open` on Stata; it does not block pystata.  CLAUDE.md rule 9 allows pystata (amended 18nov2026) only for the WP-51 trial run and notebook tests, and only from `.venv-notebook`. | read |

---

## 3. Decisions

| ID | Question | Status | Ruling or recommendation |
|----|----------|--------|--------------------------|
| D-51.1 | Which command words are rewritten? | **Ruled 18nov2026** | F4's twoway words, **and** `scatter` (with `sc`), `line`, `tsline` and `tsrline`. |
| D-51.2 | `graph export` / `graph combine` where dash is on (the notebook switch, a `%%dash` cell, or a `%dash` line)? | **Ruled 18nov2026** | Skip the command, show the dash graphs, and print a message below them that says how to have Stata's twoway draw the graphs so `graph export`/`graph combine` produce output (C3). |
| D-51.3 | A twoway with `name()`, `nodraw` or `saving()`? | `name()` **ruled 18nov2026**: goes to dash, so users can build pages of several dash components with `dash build`.  `nodraw` and `saving()`: **to ratify** | Send them to dash too: no twoway in a dash-enabled cell is left to Stata.  dash honours `nodraw` (it writes the page and shows nothing), and F12 makes `saving()` safe. |
| D-51.4 | How often is the notice printed? | to ratify | On `%dash on`; the first time `%%dash` or `%dash <command>` runs in a kernel; and on `%dash status`.  The skip message (C3) is printed in every cell where something was skipped. |
| D-51.5 | Show dash pages inline whenever dash runs in an IPython kernel, even without the magics? | to ratify | **Yes**: `dash scatter y x` typed in a plain `%%stata` cell should not open a browser on the kernel's machine.  `$dash_nbdisplay` set to `browser` restores today's behaviour. |
| D-51.6 | How is the page embedded? | to ratify | v1: `<iframe srcdoc>` holding the saved page, sandboxed `allow-scripts allow-downloads allow-popups`.  Self-contained, works offline and in VS Code, but adds the page's size (3-10 MB) to the `.ipynb`.  A file iframe (`src=`) is deferred. |
| D-51.7 | Which graph commands are skipped? | to ratify | `graph export` and `graph combine`, as asked.  The rest of the graph-memory family `dash.sthlp` names (`graph save`, `display`, `use`, `describe`, `rename`, `copy`, `drop`, `replay`) can be added later with one regex alternative each. |
| D-51.8 | CLAUDE.md rule 9 allows only the console binary; pystata loads Stata into a Python process instead (F13). | **Ruled 18nov2026** | pystata is allowed for the WP-51 trial run and notebook tests only, from `.venv-notebook`, with `$dash_nobrowser` set.  Rule 9 was amended the same day. |
| D-51.9 | Dev/test dependencies | Environment **ruled 18nov2026**; CI to ratify | `.venv-notebook/` in the repository root, built on Stata's Python with `/opt/anaconda3/bin/python3 -m venv --system-site-packages --without-pip` and ignored by `.gitignore`'s `.venv*/`.  It inherits Anaconda's packages (F11); nothing was downloaded.  Anything missing later is installed into it with `.venv-notebook/bin/python -m pip`.  Every notebook or pystata command runs through `.venv-notebook/bin/python`, never the externally managed Python.  CI: `ipython` is added to `.github/workflows/test.yml` so T-2 runs there.  No new **user** dependency: an IPython user already has IPython. |

---

## 4. What the user types and sees

```
In [1]: import stata_setup; stata_setup.config("/Applications/StataNow", "mp")
In [2]: %stata dash notebook, on          // or nothing, after dash_setup, notebook(on)
        dash: %dash and %%dash are ready.
        dash: from here on, twoway graphs in %%stata cells are drawn by dash. ...
In [3]: %%stata
        sysuse auto, clear
        twoway scatter mpg weight || lfit mpg weight, title("Mileage")
        graph export mileage.png, replace
        -> the interactive Bokeh page, then:
        dash: line 3's graph export was skipped: it cannot export a graph dash
              draws.  Save a dash graph from the save button on its toolbar.
              To have Stata's twoway draw this cell's graphs, so that graph
              export writes a file, run the cell as %%stata -nodash.
In [4]: %%stata
        scatter price weight, name(g1)
        scatter mpg weight, name(g2)
        dash build, saving(cars.html)
        -> one page holding both graphs
In [5]: %%stata -nodash
        tw line le year                    -> Stata's SVG, this cell only
In [6]: %dash off                          -> every later %%stata cell is plain pystata
```

---

## 5. Components

### C1 · Rewriter (`dash_magic.py`, pure Python, no IPython or Stata needed)

**User stories**
- US-1.1 As a Stata user, I type the twoway commands I already know and get dash's interactive graph.
- US-1.2 As a Stata user, when Stata reports an error on line 7, line 7 of my cell is the line it means.
- US-1.3 As a Stata user, my Mata blocks, Python blocks, `input` data, strings and comments are never changed.

**Business requirements**
- BR-1.1 Only a command's first word changes (or gains a prefix word); every other byte of the cell is kept.
- BR-1.2 A command Stata refuses is not rewritten into one dash accepts (F4: `twow`, `gra`, `TWOWAY` stay as typed and keep Stata's r(199)).
- BR-1.3 The output never contains `dash twoway` or `dash graph twoway` (the `dash replaces twoway` rule, commit 4b1be95).
- BR-1.4 Rewriting is idempotent: rewriting a rewritten cell changes nothing.

**Technical requirements**
- TR-1.1 `split_statements(text) -> list[Statement]`.  A `Statement` holds the first physical line (1-based), the character offset where the command starts, and the logical text with comments and string contents blanked (`masked`).  It handles:
  - `///` continuation (after whitespace or at line start) joins physical lines; only the first line's command word can be rewritten (so a continuation line that starts with `line y x` is never touched).
  - `/* … */` (may span lines), `//` (after whitespace or at line start), and `*` at the start of a statement are comments.
  - `"…"` and compound quotes `` `"…"' `` are strings: `//` and `///` inside them are text.
  - `#delimit ;` switches the terminator to `;` until `#delimit cr`.
  - Blocks left verbatim: `mata`/`mata:` alone on a line through its `end`; `python`/`python:` alone through its `end`; `input …` through its `end`.  The one-line forms `mata: …` and `python: …` are one statement and are not rewritten.
- TR-1.2 `strip_prefixes(masked, pos) -> pos`: skip, repeatedly, `capture`, `quietly`, `noisily` (each with Stata's abbreviations and an optional `:`), `else`, `frame <name>:` and `version <#>:`.  The exact abbreviation sets come from the truth script (M8), not from memory.
- TR-1.3 Rewrite table, lower case only, each followed by whitespace, `(`, `,`, `|` or end of statement:

  | Pattern at the command position | Becomes | Note |
  |---|---|---|
  | `(graph\|gr) (twoway\|twowa\|twow\|two\|tw)` | `dash` | F4 |
  | `twoway\|two\|tw` | `dash` | F4; `twow`/`twowa` alone are r(199) and are left |
  | `scatter\|sc\|line\|tsline\|tsrline` with at least one argument | `dash <word>` | D-51.1; bare `scatter` replays a graph and is left; T-6 checks that dash takes `sc` as twoway does |
  | `(graph\|gr) (export\|expor)` | `_dash_skip <as typed>` | D-51.2, F5; C3 |
  | `(graph\|gr) combine` | `_dash_skip <as typed>` | D-51.2, F5; C3 |

  Implemented as one compiled regex per row, matched at the position TR-1.2 returns.  Replacements are applied right to left by offset, so earlier offsets stay valid.  The skip rows keep the command as typed after the inserted word, so `///` continuations, quotes and prefixes (`capture`, `quietly`) still parse.
- TR-1.4 No twoway in a dash-enabled cell is left to Stata (D-51.3): `name()` is sent to dash (ruled), and `nodraw` and `saving()` are too, if ratified.
- TR-1.5 `detect(stmt) -> str|None` on every statement: `(do|run|include)\s+\S` gives `"do-file"` (C3's note).
- TR-1.6 `rewrite_cell(text) -> RewriteResult(text, events)`.  `events` lists `(line, kind, detail)`, with kind one of `rewritten`, `skipped-export`, `skipped-combine`, `do-file`.
- TR-1.7 Runs on Python 3.11+, standard library only (`re`, `dataclasses`).  Under 1 ms for a 200-line cell.

### C2 · Magics and the session switch (`dash_magic.py`)

**User stories**
- US-2.1 As a notebook user, I turn dash on once with `%dash on` and every later `%%stata` cell draws with dash.
- US-2.2 As a notebook user, I draw one cell with dash (`%%dash`), or one line (`%dash scatter y x`), without turning anything on.
- US-2.3 As a notebook user, with the switch on, I can still run one cell through plain Stata (`%%stata -nodash`).
- US-2.4 As a notebook user, `%%dash` takes every flag I use with `%%stata` (`-d df`, `-qui`, `-gw 6in`…).

**Business requirements**
- BR-2.1 With the switch off and the extension loaded, `%%stata` behaves exactly as pystata's own, apart from removing a `-nodash` flag.
- BR-2.2 The magics use only pystata's public `%%stata`/`%stata` magic.  No other pystata internal is patched.
- BR-2.3 If pystata is not set up, the magics say so and run nothing: `dash: run stata_setup.config() first; %%dash runs its cell through pystata's %%stata.`

**Technical requirements**
- TR-2.1 `class DashMagics(Magics)`, registered by `load_ipython_extension(ip)`.  One method, `dash(self, line, cell=None, local_ns=None)`, decorated `@needs_local_scope @line_cell_magic` as pystata's `stata` is (F3).  `cell is None` means the line form (TR-2.3); otherwise it is the cell form (TR-2.2).
- TR-2.2 `%%dash <flags>`: runs `rewrite_cell(cell)` and looks up pystata's magic with `ip.find_cell_magic("stata")` at call time.  It calls that magic directly with `(line, new_cell, local_ns=local_ns)`, so `-d`/`-f` see the caller's namespace (F3).  It then prints C3's messages in a `finally`, so they appear below the cell's graphs even when the cell stops on an error.  The mode recorded for the messages is `switch` when the cell came from the transformer (TR-2.4), else `cell`.
- TR-2.3 `%dash` grammar.  A single word `on`, `off` or `status` (`%dash` alone means `status`) is the switch.  Anything else is one Stata command: rewritten as a one-statement cell, passed to `find_line_magic("stata")`, with mode `line` for the messages.  Because of F6, a Stata command spelled exactly `on`, `off` or `status` cannot be run through `%dash`; the help says so.
- TR-2.4 Session switch: `load_ipython_extension` appends `_dash_cleanup(lines) -> lines` to `ip.input_transformers_cleanup`.  IPython runs that list on a cell's raw text before it turns `%%` into a magic call, so the transformer sees `%%stata` as typed.  It is pure (no printing, no state change): IPython may also call it to check completeness.
  - First line `%%stata … -nodash …`: drop the `-nodash` token; leave `%%stata`.
  - Switch on, first line `%%stata …`: becomes `%%dash --switch …` with the same flags (`--switch` only sets the message mode and is removed before pystata sees the flags).
  - Switch on, a line `%stata …`: becomes `%dash --switch …`.
  - Otherwise the cell is unchanged.  The transformer is added once (guarded by identity) and removed by `unload_ipython_extension`.
- TR-2.5 State lives in one module-level `DashSession` (switch, notice printed, embed mode).  `%dash status` prints the switch, the embed mode and the notice.

### C3 · `graph export` and `graph combine`: skip, notice, messages

**User stories**
- US-3.1 As a notebook user, I am told once, plainly, that `graph export` and `graph combine` do not work with dash's graphs.
- US-3.2 As a notebook user, a cell with `graph export` or `graph combine` still shows its dash graphs; it does not stop or write a stale file.
- US-3.3 As a notebook user, I am told, right below the graphs, what to type to have Stata draw them so the export or combine produces output.

**Business requirements**
- BR-3.1 Where dash is on (switch, `%%dash` cell, `%dash` line), `graph export` and `graph combine` do not run, and the cell carries on (D-51.2).
- BR-3.2 The message is printed below the cell's graphs, names the lines skipped, and gives the way back to Stata for the mode the user is in.
- BR-3.3 The notice prints under the line magic and the cell magic alike (D-51.4).
- BR-3.4 Messages are in dash's voice (`dash: …`).

**Technical requirements**
- TR-3.1 New ado file `_dash_skip.ado`: `program _dash_skip` / `version 19` / `end`.  It reads nothing and prints nothing, so any text after it, with any quotes and `///` continuations, is accepted with rc 0.  A separate file, not a program inside `dash.ado`, so Stata finds it before `dash.ado` has been loaded.
- TR-3.2 Skip message, one per kind per cell, printed by TR-2.2's `finally`.  The last sentence depends on the mode:

  | Kind | Message |
  |---|---|
  | export | `dash: line 3's graph export was skipped: it cannot export a graph dash draws.  Save a dash graph from the save button on its toolbar.  To have Stata's twoway draw this cell's graphs, so that graph export writes a file, <way back>.` |
  | combine | `dash: line 5's graph combine was skipped: it cannot combine graphs dash draws.  To put several dash graphs on one page, give each a name() and run dash build.  To have Stata's twoway draw this cell's graphs, so that graph combine draws them, <way back>.` |
  | do-file | `dash: line 4 runs a do-file; only this cell's text is rewritten, so the do-file's graphs are drawn by Stata, and its graph export and graph combine run.` |

  `<way back>`: mode `switch`: `run the cell as %%stata -nodash, or turn dash off with %dash off`.  Mode `cell`: `run the cell as %%stata`.  Mode `line`: `run the line with %stata`.  Several lines of one kind: `lines 3 and 7`, `lines 3, 7 and 9`.
- TR-3.3 Notice N1, printed by `%dash on` and `%dash status`:
  ```
  dash: from here on, twoway graphs in %%stata cells are drawn by dash.
        graph export and graph combine cannot use a graph dash draws, so in
        these cells they are skipped, with a note below the cell's graphs.
        Run a cell as %%stata -nodash to have Stata draw it; %dash off turns
        dash off.
  ```
  N2, printed by the first `%%dash` or `%dash <command>` in a kernel:
  ```
  dash: twoway graphs in %%dash cells and %dash lines are drawn by dash.
        graph export and graph combine cannot use a graph dash draws, so there
        they are skipped, with a note below the graphs.  Use %%stata or %stata
        to have Stata draw them.
  ```

### C4 · Inline display in a notebook (`dash.ado`, `dash_render.py`)

**User stories**
- US-4.1 As a notebook user, the dash graph appears in the cell output, sized like the graph, not in a browser window on the machine running the kernel.
- US-4.2 As a notebook user, `-nogr` and `pystata.config.set_graph_show(False)` keep dash's page out of the output, as they do Stata's.

**Business requirements**
- BR-4.1 Outside a kernel, nothing changes: same browser decision, same digests and page bytes.
- BR-4.2 Inside a kernel, the page shown is the saved page itself, byte for byte (no second render path, so the page digest pins still cover it).
- BR-4.3 `nodraw` and `set graphics off` keep the page out of the output, as they keep the browser shut today.

**Technical requirements**
- TR-4.1 `dash_render.py` `_dash_nb_kernel() -> bool`: true when `sys.modules.get("IPython")` is present and its `get_ipython()` returns a shell with a non-None `kernel`.  It never imports IPython.
- TR-4.2 `_dash_nb_grshow() -> bool`: `sys.modules["pystata.config"].stconfig["grshow"]` when pystata is loaded, else True (F3).
- TR-4.3 `_dash_nb_iframe(page_html, width, height) -> str`: `<iframe srcdoc="…" sandbox="allow-scripts allow-downloads allow-popups" style="border:0;width:…;height:…">`.  The page is escaped with `html.escape(quote=True)`.  The size comes from TR-4.5, defaulting to `width:100%; height:600px`.
- TR-4.4 `_dash_nb_show(path, width, height)`: reads the page, calls `IPython.display.display(IPython.display.HTML(_dash_nb_iframe(...)))`, returns the byte count.
- TR-4.5 The renderer records the root layout's pixel size in Stata global `dash__nbsize` ("W H"; "100% H" when the root stretches).
- TR-4.6 New ado decider `_dash_notebook_wanted, kernel(0|1) grshow(0|1) spec(...)`, pure like `_dash_browser_wanted` (the kernel and grshow flags are passed in, so a certification script can test it without a kernel).  `r(show)` is 1 when kernel and grshow are 1, `$dash_nbdisplay` is not `browser`, the spec has no `nodraw`, and `_dash_display_on` allows display.  `saving()` does not suppress inline display, matching twoway under pystata (M10).
- TR-4.7 At both call sites in F8, ask `_dash_notebook_wanted` before `_dash_browser_wanted`.  When `r(show)` is 1, call `_dash_nb_show` and do not open a browser.  The `dash: dashboard saved to …` line is printed as today.  `dash serve` is unchanged in v1 (out of scope).
- TR-4.8 `_dash_nb_*` are in `test_function_test_map.py`'s map; `_dash_notebook_wanted` and `_dash_skip` are in `program_coverage_map.py`.

### C5 · Loading: once per kernel, or every kernel

**User stories**
- US-5.1 As a Stata user who never writes Python, I load the magics with a Stata command in a `%%stata` cell.
- US-5.2 As a notebook user, I set a preference once and every new notebook has the magics (and, if I ask, the switch on).
- US-5.3 As a user, I can undo the preference with one command.

**Business requirements**
- BR-5.1 No change to files dash did not write.  The preference is one file dash owns, and removing it removes the preference.
- BR-5.2 A kernel starts normally if dash is uninstalled or moved: the startup file prints one line and does nothing else.

**Technical requirements**
- TR-5.1 New subcommand `dash notebook [, on]` (routing at `dash.ado` 170-205, beside `kpi`/`build`/`serve`).  Outside a kernel (`_dash_nb_kernel()` false) it refuses: `dash notebook: no Jupyter kernel is running this Stata; run it in a notebook cell after stata_setup.config().`, r(198).  In a kernel it `findfile`s `dash_magic.py` and loads it by path into `sys.modules["dash_magic"]` (the loader pattern of `dash.ado` 9013-9030).  It calls `load_ipython_extension(get_ipython())` and, with `on`, turns the switch on and prints N1.
- TR-5.2 `dash_setup, notebook` / `notebook(on)` / `nonotebook`, implemented in `dash_setup_lib.py`:
  - Writes or removes `<IPYTHONDIR or ~/.ipython>/profile_default/startup/60-dash-notebook.py`.
  - The file's first line is a marker (`# written by dash_setup; dash_setup, nonotebook removes it`).  A file there without the marker is never overwritten or removed (r(602) with a message).
  - The file records the absolute path of `dash_magic.py` found at write time.  At kernel start it loads that file, calls `load_ipython_extension`, and with `on` turns the switch on.  If the path is gone it prints `dash: 60-dash-notebook.py names <path>, which is gone; run dash_setup, notebook again.` and returns.
- TR-5.3 `dash_magic.py` imports only the standard library and IPython at import time (never pystata or bokeh), so it can load at kernel start before `stata_setup.config()`.
- TR-5.4 The help says to run `dash_setup` once **from a notebook cell**: under pystata, dash's dependencies (bokeh, numpy, pandas) must be installed in the kernel's Python (F1), which may not be the console Stata's.

### C6 · Help, README, packaging

- `dash.sthlp`: new section "Jupyter notebooks" (`{marker notebooks}`), linked from the contents.  It covers loading, the `%dash`/`%%dash` grammar, the rewrite table, the skip of `graph export`/`graph combine` and the way back to Stata, the N1 notice, inline display and its size cost, `-nodash`, and the limits in section 9.
- `dash_setup.sthlp`: the `notebook`/`notebook(on)`/`nonotebook` options.
- `README.md`: a short "In a Jupyter notebook" section with section 4's example.
- `dash.pkg`: `f dash_magic.py`, `f _dash_skip.ado`; `test_packaging.py` updated.
- `CHANGELOG.md`: WP-51 heading.

---

## 6. Test plan

Rules followed: one test per behaviour, looping over fixture rows (memory:
no duplicate tests); every new function has a named test (CLAUDE.md rule 3);
pytest files use no Stata.  Stata work goes through `.cscript` certification
scripts (console binary only, except D-51.8's release-tier test).

| ID | Tier | File | What it proves |
|----|------|------|----------------|
| T-1 | make test | `test/test_dash_magic_rewrite.py` + `test/fixtures/dash_magic_rewrite.tsv` | One test per behaviour, each looping over its rows (input cell, expected cell, expected events): every F4 word and its refused neighbours (BR-1.2); the D-51.1 shortcuts, including bare `scatter`; `name()`, `nodraw`, `sav()` rewritten; prefixes; `///` with a continuation line starting `line`; `/* */` across lines; `//` and `///` inside strings; `#delimit ;`; `mata`/`python`/`input` blocks; one-line `mata:`; `twoway(scatter …)`; `graph export`/`expor`/`gr export`/`graph combine` gaining `_dash_skip`, also under `capture`/`quietly` and with `///`; `graph expo` and `graph comb` left (Stata's own errors); the do-file note.  Invariants on every row: line count kept, bytes outside the inserted or replaced word kept, no `dash twoway`, `rewrite(rewrite(x)) == rewrite(x)`. |
| T-2 | make test | `test/test_dash_magic_ipython.py` | A real `IPython.core.interactiveshell.InteractiveShell` with a fake `stata` magic that records `(line, cell, local_ns)` and can be made to fail.  Covers: `%%dash` passes flags and `local_ns` through; `%dash on` turns later `%%stata` into `%%dash --switch` and `--switch` never reaches pystata; `-nodash` is stripped and the cell runs plain; `%dash off`; `%dash status`; N1/N2 printed once; the skip messages with each mode's way back, printed after the fake magic's output and after a failure too; BR-2.3 without pystata; the transformer is pure (calling it twice prints nothing and changes no state). |
| T-3 | make test | `test/test_notebook_display.py` | `_dash_nb_kernel` with and without a fake IPython in `sys.modules`; `_dash_nb_grshow` with and without a fake `pystata.config`; `_dash_nb_iframe` escaping (a page holding `"`, `&`, `</iframe>`) and sandbox; `_dash_nb_show` with a fake `display` hook. |
| T-4 | make test | `test/test_function_test_map.py` | A `DASH_MAGIC_FUNCTIONS` map: every function in `dash_magic.py` names its test (the `SETUP_FUNCTIONS` rule). |
| T-5 | cert | `test/test_notebook.cscript` | `_dash_notebook_wanted` cases NB-01..NB-08 (kernel × grshow × `$dash_nbdisplay` × nodraw × graphics off × saving()).  `_dash_skip` with quotes, compound quotes, `///` and under `capture`/`quietly`: rc 0, no output, data and `r()` unchanged (NB-09).  `dash notebook` outside a kernel: message and r(198) (NB-10).  `dash_setup, notebook`/`notebook(on)`/`nonotebook` under a temporary `IPYTHONDIR`: the file is written, carries the marker, names the right path, is removed, and a foreign file is refused (NB-20..NB-25).  `program_coverage_map.py` entries. |
| T-6 | cert | `test/test_wp51_truth.cscript` | The measurements M8 and M10, kept as a truth script, so the rewrite table follows Stata.  It also runs a parity row for every rewrite: Stata accepts the original, dash accepts the rewrite, with `$dash_nobrowser` set. |
| T-7 | release | `test/test_notebook_e2e.py` + `test/fixtures/notebook_e2e.ipynb` | nbclient, run by `.venv-notebook/bin/python`, executes a notebook under pystata (D-51.8): `stata_setup.config`; `dash notebook, on`; a twoway cell's output is `text/html` with one sandboxed `srcdoc` iframe and no `image/svg+xml`; a cell with `graph export` shows the iframe, writes no file, and ends with the skip message; the same cell as `%%stata -nodash` gives an SVG and writes the file; `%dash off` gives an SVG; `-nogr` gives neither. |
| T-8 | release | `test/test_notebook_browser.py` | The executed notebook exported with nbconvert, opened from disk in headless Chrome (`test/range_probe.py`; no web server): the iframe's document holds a Bokeh canvas and logs no console error.  Required because the JS runs in a new host (memory: agents browser-check new JS). |

Performance: T-1..T-4 add under 2 s to `make test` (a pure table and one
in-process shell).  T-5/T-6 add one cert session.  T-7/T-8 run only in the
release tier.  `make test` stays under 5 minutes (CLAUDE.md rule 11).

---

## 7. Batches

| Batch | Sections | Depends on | Risk |
|-------|----------|-----------|------|
| **51.0** W0 | Ratify D-51.3..7.  CHANGELOG heading.  Truth script scaffold.  (`.venv-notebook`, D-51.9, exists since 18nov2026.)  **Trial run** under pystata (D-51.8): a short, throwaway notebook that checks M1-M12 below on this machine before any code is written. | -- | red until the trial run is done |
| 51.1 | **51-01** C1 rewriter + T-1 · **51-03** C4 inline display + T-3, T-5 (decider rows) | 51.0 | 51-01 yellow, 51-03 red |
| 51.2 | **51-02** C2 + C3 magics, skip and messages + T-2, T-4, T-5 (NB-09) · **51-04** C5 loading + T-5 (NB-10..25) | 51-01 (51-04 needs only TR-2.1's `load_ipython_extension` signature) | yellow, green |
| 51.3 | **51-05** C6 docs + T-6 parity, T-7, T-8 · WE closeout (`make test-all`, cert-release, merge command) | 51.1, 51.2 | yellow |

The trial run's questions (51.0):

| # | Question |
|---|----------|
| M1 | Under pystata, is Stata's `python:` the kernel's interpreter (same `sys.modules`, `get_ipython()` not None)? |
| M2 | Does `IPython.display.display()` called from a `python:` block during `%%stata` land in that cell, in order with Stata's text? |
| M3 | `c(mode)` and `c(graphics)` under pystata (they feed `_dash_display_on`). |
| M4 | Which names dash's `python:` blocks leave in the notebook's namespace. |
| M5 | Does the sandboxed `srcdoc` iframe render, resize and download from the toolbar?  Checked by me in headless Chrome on an nbconvert export.  The maintainer checks JupyterLab 4, Notebook 7 and VS Code by opening the notebook the trial run writes: no Jupyter server is run here (memory: no local web servers). |
| M6 | `.ipynb` growth per inline page. |
| M7 | How pystata's `%%stata` runs a cell: as a do-file?  Does it honour `#delimit`, `///` and `/* */` the way TR-1.1 assumes? |
| M8 | Minimum abbreviations of `capture`, `quietly`, `noisily`; what `which on` resolves to (F6). |
| M9 | Does pystata print Stata's text as each command runs, so that TR-2.2's message, printed after the run, is below the cell's graphs? |
| M10 | Does twoway with `saving()` still show inline under pystata (TR-4.6)? |
| M11 | Does the input-transformer approach (TR-2.4) see `%%stata` before IPython's cell-magic transform, in IPython 8 and 9? |
| M12 | Does `dash_setup` run in a notebook cell install into the kernel's Python (TR-5.4)? |

---

## 8. Risks

| Risk | Effect | Mitigation |
|------|--------|-----------|
| M2 fails: a display call made inside Stata's `python:` does not reach the cell | C4 needs another route | `dash` writes the page path to a Stata global, and `%%dash` displays it after `stata.run` returns (magic users only) |
| Stata's lexing has a case TR-1.1 misses | A twoway is not rewritten (falls back to Stata's SVG), or a non-twoway is rewritten | Rewrite only at a statement start and only exact F4 words; T-1 rows from the help examples and the corpus (`scripts/corpus/`); T-6 parity |
| A user expects the skipped `graph export` to have written a file | A later step that reads the file fails | The skip message is below the graphs in the same cell, names the line, and gives the way back to Stata |
| Page size bloats notebooks | Slow saves, large diffs | Documented; D-51.6's file iframe is the follow-up |
| pystata changes `%%stata`'s registration or flags | `%%dash` breaks | Only the public magic is used (BR-2.2); T-7 runs against the installed pystata |
| Untrusted notebooks drop iframes on reopen | Graphs vanish until trusted | Documented after M5 |

---

## 9. Out of scope (v1)

- `stata.run("…")` called from Python cells, and commands inside do-files run from a cell: not rewritten (the do-file note says so).
- `dash serve` in a notebook.
- Turning `graph combine` into `dash build`, and `graph export` into a PNG of the page: possible follow-ups.
- A lighter embed (BokehJS loaded once per notebook): needs a second render path, against BR-4.2.
- Replacement `twoway.ado` files on the adopath (not chosen on 17nov2026: about 40 of Stata's own ado files call `twoway` and would be caught too).

---

## 10. File map

- **New:** `dash_magic.py`, `_dash_skip.ado`; `test/test_dash_magic_rewrite.py`, `test/fixtures/dash_magic_rewrite.tsv`, `test/test_dash_magic_ipython.py`, `test/test_notebook_display.py`, `test/test_notebook.cscript`, `test/test_wp51_truth.cscript`, `test/test_notebook_e2e.py`, `test/fixtures/notebook_e2e.ipynb`, `test/test_notebook_browser.py`.
- **Changed:** `dash.ado` (decider, two call sites, `notebook` subcommand), `dash_render.py` (`_dash_nb_*`, `dash__nbsize`), `dash_setup.ado`, `dash_setup_lib.py`, `dash.sthlp`, `dash_setup.sthlp`, `README.md`, `CHANGELOG.md`, `dash.pkg`, `test/test_packaging.py`, `test/test_function_test_map.py`, `test/program_coverage_map.py`, `.github/workflows/test.yml`.  (`CLAUDE.md` rule 9 and `.gitignore` were changed on 18nov2026.)
