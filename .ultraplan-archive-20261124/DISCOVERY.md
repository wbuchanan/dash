# UltraPlan Discovery -- WP-51

## Project Idea

Develop a plan based on `NOTEBOOK_MAGICS_PLAN.md` (the WP-51 draft: notebook
line and cell magics that rewrite `twoway` commands to `dash`, from
`PhilSchummSuggestion.md`).  The development environment is the project's
`.venv-notebook/`, built on `/opt/anaconda3/bin/python3`, not
`~/.venvs/dash-notebook`.

## Codebase Detection

- Codebase found: Yes (dash, a Stata package; version 0.1.0).
- Stack: Stata ado (`dash.ado`, `dash_setup.ado`, Mata `dash_parse.mata`), Python renderer (`dash_render.py`, `_dash_render_export`, Bokeh 3.8/3.9), help in SMCL (`dash.sthlp`, `dash_setup.sthlp`), tests in pytest (`test/*.py`) and Stata certification scripts (`test/*.cscript`).
- Patterns: one work package (WP) per plan, sections `section-NN-MM-<slug>.md`, a per-WP truth cscript (`test/test_wpNN_truth.cscript`, PD-6), CHANGELOG headings per WP (PD-7), worktree agents merged by cherry-pick (M13), `make test` under 5 minutes, `make test-all` and cert-release at the WP's close.
- Rulings already made (from `NOTEBOOK_MAGICS_PLAN.md`, 17-18nov2026): line and cell magics; a text rewrite of `twoway`/`tw` to `dash`; a session switch so the user turns it on once; shortcuts `scatter`/`sc`/`line`/`tsline`/`tsrline` rewritten; `name()` goes to dash; `graph export`/`graph combine` skipped with a message below the graphs naming the way back to Stata; pystata allowed (CLAUDE.md rule 9) only from `.venv-notebook`.

## Discovery Q&A

### Core Requirements - Batch 1

**Q: The .ultraplan folder holds the finished WP-33 to WP-50 plan. Where should the WP-51 notebook plan go?**
A: Archive, then fresh. (Done: `.ultraplan-archive-20261118/`; `handoff/` and `review/DROPIN-AUDIT-19oct2026.md` stay.)

**Q: In a cell where dash is on, should a twoway with nodraw or saving() also go to dash?**
A: Yes, to dash. (D-51.3 fully ruled: `name()`, `nodraw`, `saving()` all go to dash.)

**Q: Besides graph export and graph combine, which other Stata graph commands should be skipped in a dash cell?**
A: Export, combine, save, display. (D-51.7 ruled: `graph save` and `graph display` are skipped too, each with its own message.)

**Q: Should v1 do more than skip: turn graph combine into dash build, or graph export into a picture?**
A: No, skip and explain.

### Core Requirements - Batch 2

**Q: A dash cell runs a do-file. What should happen to the twoway commands inside it?**
A: Leave them, with a note below the cell (Stata draws them; their graph export/combine work).

**Q: Should the switch rewrite stata.run("twoway ...") called from Python cells?**
A: No, magics only. The help says stata.run is left alone.

**Q: Twoway commands inside loops or if-blocks in a cell: rewrite them?**
A: Yes, rewrite them (each line in braces is a command like any other).

**Q: A dash cell defines a program whose body holds a twoway: rewrite the body?**
A: Yes, rewrite them. A later call of the program, even from a plain %%stata cell, draws with dash; the help says so.

### Users & Context - Batch 1

**Q: Which notebook programs must show dash graphs correctly for v1 to count as done?**
A: JupyterLab 4, Jupyter Notebook 7, VS Code notebooks, and HTML export (nbconvert/Quarto) -- all four.

**Q: Where do you expect users' notebook kernels to run?**
A: Both local and remote (e.g. JupyterHub); inline display is what makes the remote case work.

**Q: Should WP-51 support nbstata (a separate Stata kernel)?**
A: Not in v1 (follow-up).

**Q: Which ways of turning the magics on should exist?**
A: All three: `dash notebook, on` in a %%stata cell; `dash_setup, notebook(on)` once; and `%load_ext dash_magic`.

### Users & Context - Batch 2

**Q: After a kernel restarts, should the switch still be on?**
A: Only with the preference: `%dash on` lasts until the kernel restarts; `dash_setup, notebook(on)` turns it on in every new kernel.

**Q: On which systems must the notebook feature be tested?**
A: macOS end to end with Stata, plus GitHub's Linux CI for the parts that need no Stata (rewriting, magics, display); the help states the tested platform.

### Integration Points - Batch 1

**Q: In a dash cell, what should a named twoway show when it runs?**
A: Nothing until dash build: keep dash's rule (one-line registration note; the graph appears at `dash build`), as in the console.

**Q: Should dash serve work inside a notebook in v1?**
A: Not in v1. dash serve behaves as today; the help says a notebook shows saved pages only.

**Q: make test-all uses the externally managed Python 3.14, which has no IPython. How should the notebook tests run?**
A: A new make target, "but use the correct path".
Follow-up -- which Python should `make test-notebook` run?  A: The project's `.venv-notebook` (`<repo>/.venv-notebook/bin/python`, built on `/opt/anaconda3/bin/python3`); the target refuses to run if that environment is missing or built on another Python.  `make test-all` and the release tier run it too, so it is never silently skipped.

**Q: dash_setup run in a notebook cell would install into the kernel's Python. Should it?**
A: Yes, into the kernel's Python; its message names that Python.

### Integration Points - Batch 2

**Q: What should viewers that cannot run a live graph (PDF export, GitHub's notebook preview, email) show where a dash graph is?**
A: A plain-text line: each graph output also carries `text/plain` such as "dash graph: mileage.html (open it in a browser)".

**Q: Should the user's guide on the Pages site get a notebook page?**
A: Yes, with an example: a "Jupyter notebooks" page showing an executed example notebook exported to HTML with its live graphs, built by `make guide`.

(Ruled by the platforms answer: D-51.9's CI part -- IPython is added to GitHub's Linux CI so the no-Stata notebook tests run there.)

### Edge Cases - Batch 1

**Q: A cell stops on an error partway through. What should the output show?**
A: Graphs so far + messages: the dash graphs drawn before the error, Stata's error, and the skip messages for lines already run.

**Q: Untrusted notebooks hide live HTML until trusted. How should dash handle that?**
A: Text line + help note: the plain-text line shows in place of the graph until the notebook is trusted; the help and the notice explain how to trust a notebook.

**Q: Each inline graph adds about 3-10 MB to the .ipynb. Should dash do anything about that?**
A: Document it (size per graph; clear outputs before sharing). No limits or warnings.

**Q: A loop in one cell draws 10 unnamed twoway graphs; pystata shows only the last. What should dash do?**
A: Match pystata: show only the last unnamed graph in the cell.
Follow-up -- where should the graph appear?  A: At the end, like pystata: dash holds the cell's last unnamed graph and shows it after the cell finishes, below Stata's text; the skip messages follow below it.
Follow-up -- two `dash build` commands in one cell?  A: Every dash build page is shown, in order, after the last unnamed graph (pystata shows every named graph).

### Edge Cases - Batch 2

**Q: If a rewritten command is refused by dash in a dash cell, what should happen?**
A: Stop, with a way back: dash's error stops the cell; a message below says to run it with `%%stata -nodash` (switch), `%%stata` (cell) or `%stata` (line). No automatic fallback.

**Q: quietly twoway ... in a dash cell: should the dash graph show?**
A: Yes, show it (quietly hides text, not graphs; `%%stata -qui` behaves the same).

### Quality Attributes - Batch 1

**Q: Show dash pages inline whenever dash runs in a Jupyter kernel, even with the magics off? (D-51.5)**
A: Yes, in any kernel. `$dash_nbdisplay` = `browser` restores today's behaviour.

**Q: Keep the inline graph in a sealed (sandboxed) frame? (D-51.6)**
A: Sealed frame: scripts, downloads and pop-ups only.

**Q: Each inline graph carries its data; how should users be told?**
A: Help and the notice: a sentence in the help's notebooks section and one line in the notice printed on `%dash on`.

**Q: Label each inline frame for screen readers?**
A: Yes: the frame's title is the graph's title (or the dash build page's), else "dash graph".

### Existing Patterns - Batch 1

**Q: How should WP-51 be built?**
A: As past WPs: worktree agents per batch merged by cherry-pick, a failing test first, one truth script (`test/test_wp51_truth.cscript`) holding Stata's measured answers, one commit per item.

**Q: How should the CHANGELOG record a new feature?**
A: A `### New in WP-51` heading under 0.1.0, one line per item.

**Q: Does the feature change the package version?**
A: Stay 0.1.0; the dates move.

**Q: Where should the notebook help live?**
A: A "Jupyter notebooks" section of dash.sthlp (`{marker notebooks}`), linked from the contents and from dash_setup's help.

### Preferences & Tradeoffs - Batch 1

**Q: When should the notice be printed? (D-51.4)**
A: On `%dash on`, on `%dash status`, and the first time `%%dash` or `%dash` runs in a kernel; the skip message appears in every cell where something was skipped.

**Q: With the switch on, how does a user run one cell through Stata's twoway?**
A: `%%stata -nodash`.

**Q: What should `dash notebook` do with no option, and with `on`?**
A: Load the magics with the switch off; `on` also turns the switch on.  `dash_setup, notebook` and `notebook(on)` mirror this.

**Q: How should the graph be stored in the notebook? (D-51.6)**
A: The whole page inside the output (`<iframe srcdoc>`): works offline, on remote kernels, in HTML export and when shared, at 3-10 MB per graph.

### Monetization & Business Model - Batch 1

**Q: Is the notebook feature free, under the same terms as dash?**
A: Yes, same as dash: same package, same terms, no separate download.

**Q: Credit Phil Schumm by name in public files?**
A: Credit in CHANGELOG: the "New in WP-51" lines say the feature follows his suggestion.

**Q: How should `%load_ext dash_magic` find dash_magic.py (installed in Stata's ado folder)?**
A: After `dash notebook`: `dash notebook` and the preference add dash's folder to Python's `sys.path`; the help shows `%stata dash notebook` first and `%load_ext` as the way to reload.  No PyPI package.

**Q: What happens to PhilSchummSuggestion.md and NOTEBOOK_MAGICS_PLAN.md at the root?**
A: Move into `.ultraplan/` (the plan's research folder keeps both as its sources).

### Visual & UX Vision - Batch 1

**Q: How big should an inline graph be?**
A: The graph's own size (xsize/ysize); a page that stretches fills the cell's width.

**Q: A graph is wider than the notebook column. What should happen?**
A: Scroll sideways: exact size kept, so hover and selection stay exact.

**Q: How should dash's messages below the graphs look?**
A: Plain `dash:` text lines, as in the console.

**Q: In a dark-themed JupyterLab, how should a dash graph look?**
A: Keep its own scheme, the same in every theme and export.

[DEFAULT - not confirmed by user] The `dash: dashboard saved to <path>` line is printed in notebooks as in the console (it names the file the plain-text fallback points at).

## Discovery Summary

- Total questions asked: 46 (plus 3 follow-ups).
- Categories fully covered: all 9 (Core 8, Users 6, Integration 6, Edge 6, Quality 4, Patterns 4, Preferences 4, Business 4, Visual 4).
- Categories partially covered: none.  Categories skipped: none.
- Decisions now ruled (18nov2026), superseding "to ratify" in `NOTEBOOK_MAGICS_PLAN.md`:
  - D-51.3: `name()`, `nodraw`, `saving()` all go to dash.
  - D-51.4: notice on `%dash on`, `%dash status`, first `%%dash`/`%dash` per kernel; plus one line on data carried in the file.
  - D-51.5: inline display in any kernel; `$dash_nbdisplay` = `browser` restores the browser.
  - D-51.6: whole page in a sealed `<iframe srcdoc>` (scripts, downloads, pop-ups), titled for screen readers, with a `text/plain` fallback line.
  - D-51.7: skip `graph export`, `graph combine`, `graph save`, `graph display`; no conversion in v1.
  - D-51.9 CI: IPython added to GitHub's Linux CI.
- Key themes:
  - Match pystata where it has a rule: graphs at the end of the cell, the last unnamed graph only, every `dash build` page.
  - Keep dash's own rules: `name()` registers without drawing; refusals stop the cell (no fallback); `dash serve` unchanged.
  - Rewrite every twoway in a dash cell, including loops and program bodies; never do-files or `stata.run`.
  - Self-contained notebooks: whole page embedded, plain-text fallback for no-JS viewers and untrusted notebooks, HTML export and the four front-ends required.
  - Process as past WPs: worktree agents, truth script, `### New in WP-51`, version stays 0.1.0, help section in dash.sthlp, a guide page, `make test-notebook` on `<repo>/.venv-notebook/bin/python`.
