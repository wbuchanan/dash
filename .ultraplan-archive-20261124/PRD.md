# PRD -- WP-51: twoway in Jupyter notebooks, drawn by dash

> Approved section by section by the maintainer on 18nov2026 (all ten sections as written).  Sources: `DISCOVERY.md` (46 questions), `RESEARCH.md` (conflicts R-C1..R-C3 ruled), `research/NOTEBOOK_MAGICS_PLAN.md` (the draft), `research/PhilSchummSuggestion.md`.

---

## 1. What We're Building

Notebook support for dash.  Stata users who work in Jupyter notebooks
(JupyterLab, Notebook 7 or VS Code), through Stata's own Python link, keep
typing the twoway commands they know: `twoway`, `tw`, `graph twoway`,
`scatter`, `line`, `tsline`, `tsrline`.  They get dash's interactive graphs
in the notebook instead of Stata's static pictures.  They turn this on once
for a notebook (or once for every notebook), for one cell, or for one line.
`graph export`, `combine`, `save` and `display` cannot use a dash graph, so in
those cells they are skipped, and a note under the graphs says how to have
Stata draw them instead.

## 2. The Problem

Today a notebook user must retype every twoway command as dash, which costs
more keystrokes than writing dash in the first place.  Worse, dash opens a
browser window on the computer running the notebook.  That is no help when
the notebook runs on a server, and a nuisance even on a laptop.  Stata's own
notebook graphs are static pictures, with no hovering, zooming or selecting.
Phil Schumm suggested that twoway commands in notebooks should simply come
out as dash graphs.

## 3. Who It's For

- **Stata users in notebooks** (primary).  They write Stata, not Python, and run notebooks on their own computer or on a shared server such as JupyterHub, in JupyterLab, Notebook 7 or VS Code.  They want their usual commands to keep working.
- **Python-savvy Stata users** (secondary).  They mix Python and Stata cells, and use `%%stata`'s options (passing data frames, quiet mode), which they expect to work unchanged.
- **Readers of shared notebooks** (passive).  They open a notebook, or its web-page export, without Stata or dash.  They see the live graphs, or a short line saying what the graph is and how to show it.

## 4. What It Does

### Must Have

- **Switch.** `%dash on` (or the Stata command `dash notebook, on`) makes every later `%%stata` cell draw twoway graphs with dash.  `%dash off` turns it off; `%dash status` reports it.
- **One cell or one line.** `%%dash` for a cell, `%dash scatter y x` for a line, with no switch needed.
- **One cell through Stata.** `%%stata -nodash` while the switch is on.
- **Commands drawn by dash.** `twoway`, `tw`, `two`, `graph twoway` and the short forms Stata accepts, `scatter`, `sc`, `line`, `tsline`, `tsrline`.  This includes commands inside loops, if-blocks and program definitions, and commands with `name()`, `nodraw` or `saving()`.  Nothing else in the cell changes, and line numbers stay the same.
- **Skipped.** `graph export`, `combine`, `save`, `display`, with a note under the graphs naming the lines and how to have Stata draw them.
- **Graphs inside the notebook** in any notebook session, also for dash commands typed by hand.
  - They appear at the graph's own size, at the end of the cell.
  - The cell shows its last unnamed graph plus every `dash build` page.
  - No browser window opens.
- **A line under each graph** for viewers that cannot show it (untrusted notebooks, GitHub, PDF), and a text-only mode for small notebooks.
- **A notice** when dash is turned on or first used: what is skipped, and that graphs carry their data.
- **A once-only preference:** `dash_setup, notebook` / `notebook(on)` / `nonotebook`.
- **`dash_setup` run in a notebook** installs dash's Python packages where the notebook needs them.

### Should Have

- A help section, a README section, a guide page with an example notebook, and CHANGELOG lines crediting Phil Schumm.

### Nice to Have (later)

- nbstata.
- Turning `graph combine` into `dash build`.
- Exporting a dash graph as a picture.
- `dash serve` in notebooks.

## 5. How It Should Feel

Like Stata, with better graphs.  You type what you always type, and the
graph appears at the end of the cell, after Stata's text, at the size you
asked for.  Too wide for the column, it scrolls sideways rather than
shrinking.  It keeps its own colour scheme in a dark-themed notebook.
Nothing pops up, and no browser window opens.  dash's messages are short
plain lines starting with "dash:", as in the console, printed under the
graphs.  The first time dash is used in a notebook, one short notice says
what changes.

## 6. What It Connects To

- Stata's own Python link (pystata), which ships with Stata.  dash uses only its public `%%stata` command.
- Jupyter programs: JupyterLab, Notebook 7, VS Code.
- Notebook exporters (nbconvert, Quarto), which keep the live graphs in web pages.
- GitHub's automatic testing (Linux), for the parts that need no Stata.
- The user's guide website, which gains a notebook page.

Users install nothing new.  Development uses the project's `.venv-notebook`
folder, built on Stata's Anaconda Python (`/opt/anaconda3/bin/python3`).

## 7. What It Does NOT Do (v1)

- No nbstata kernel support.
- No rewriting of commands sent from Python with `stata.run`, or inside do-files a cell runs (a note says so).
- No turning `graph combine` into `dash build`, or `graph export` into a picture.
- No `dash serve` in notebooks: it stops with a message pointing to `dash build` (review ruling P4-5).
- No way to print the rewritten cell (no `-show` flag; review ruling P4-24).
- No support for IPython older than 8: `dash notebook` says so and loads nothing (review ruling P4-25).
- No automatic fallback to Stata when dash refuses a command: the cell stops and the note gives the way back.
- No size limits, and no following the notebook's dark theme.
- No PyPI package, and no version change (stays 0.1.0).
- No change to dash outside notebooks: same pages, same browser behaviour.

## 8. How We'll Know It Works

- After `%dash on`, a twoway cell shows a live dash graph, no Stata picture and no browser window.  This is checked in JupyterLab, Notebook 7, VS Code and an HTML export: Chrome automatically, the rest by the maintainer on a notebook provided.
- Every command form Stata accepts as twoway is drawn by dash, and every form Stata refuses keeps Stata's own error.  This is measured against Stata, not typed from memory.
- Error line numbers still point at the right line.  Mata, Python, strings, comments and data input are never changed.
- `graph export`, `combine`, `save` and `display` are skipped, with the right note, in all three modes, including when the cell fails partway.
- The example notebook's HTML export shows live graphs with no browser errors.
- `make test` stays under 5 minutes.  The new `make test-notebook` runs in the full gate and the release tier, on `.venv-notebook`.

## 9. Business Model

Free, part of dash, under dash's terms, in the same download (net install
from the Pages site).  No separate package.  The version stays 0.1.0 and the
dates move.  The CHANGELOG's "New in WP-51" lines say the feature follows
Phil Schumm's suggestion.

## 10. Risks & Concerns

1. **The rewriter misses a corner case.**  Stata's command reading may have a case the rewriter misses, so a twoway falls back to Stata's picture or a non-twoway line is changed.  Guarded by a large table of test cells and a script that measures Stata's own answers.
2. **A real notebook behaves differently.**  Display order, VS Code downloads or the speed with 20 graphs may not behave as the code suggests.  Guarded by the trial run before any code, then an automatic notebook test.
3. **Big notebooks:** 3-10 MB per graph.  Documented, with the text-only mode.
4. **Graphs vanish** in untrusted notebooks, and when scrolled in JupyterLab before 4.5.  The covered line and the help explain both.
5. **A later pystata changes `%%stata`.**  dash relies only on its public command, and the notebook test runs against the installed pystata.
