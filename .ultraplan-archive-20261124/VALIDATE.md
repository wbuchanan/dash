# Traceability Matrix -- WP-51

> Built 18nov2026 from `DISCOVERY.md` (46 answers, 3 follow-ups, the [DEFAULT] line), `PRD.md` (§4 Must/Should, §7, §8), `RESEARCH.md` §8 (R-C1..R-C3), `sections/index.md` (M1-M16, P4-1..P4-26, accepted amendments, exact text) and the eight `sections/section-51-*.md` files (67 XML tasks).  Where the index's Phase 4 part changes an earlier answer, the row follows the Phase 4 part and says what it supersedes.

## Summary

| Count | Value |
|---|---|
| Requirements | 82 |
| Tasks | 67 (51-01: 11, 51-02: 7, 51-03: 7, 51-04: 11, 51-05: 6, 51-06: 10, 51-07: 6, 51-08: 9) |
| Covered | 76 (3 of them rest on a manual or process check: REQ-37, REQ-76, REQ-78; 9 closed by P5-1, P5-2, P5-5) |
| Partial | 0 (was 9; see the Gap Resolution Log) |
| Missing | 0 (was 1: REQ-73, closed by P5-5) |
| Excluded | 6 (REQ-72, 79, 80, 81, 82; REQ-41 by the maintainer, P5-3) |
| Unmapped tasks | 12 (kept, P5-4) |

**Pattern.**  Seven of the nine Partials are passages written by 51-08-02 (help) or 51-08-04 (README), or CHANGELOG lines, that no test reads.  AC-51-08.4 ("covers TR-51-08.1's 18 items") is an acceptance criterion with no test behind it: `test_help_claims_notebooks.py` checks messages, loading lines, grammar, the rewrite table, frame words, behaviour claims, front-ends and banned words, but not help parts 1, 5, 13, 14 or 18.

**Not counted.**  DISCOVERY Core1-Q1 (archive the old plan, then start fresh) was done on 18nov2026 before the plan and implies no behaviour.

**Source legend.**  `DISC <Category><Batch>-Q<n>` is a discovery answer (Core, Users, Integ = Integration Points, Edge, Quality, Patterns = Existing Patterns, Prefs = Preferences & Tradeoffs, Business, Visual); FU = follow-up.  `PRD §8 cN` is the N-th success criterion in PRD §8.  In the Task IDs column, "build" names the tasks that make the behaviour and "test" names those that write or run the test, or the maintainer check, that proves it.

## Requirement-to-Task table

| # | Requirement | Source | PRD § | Plan section | Task IDs | Status |
|---|---|---|---|---|---|---|
| REQ-1 | `%dash on` / `off` / `status` switch: every later `%%stata` cell draws its twoway graphs with dash | PRD §4 Switch; M1 | §4 | 51-05 | build 51-05-02; test 51-05-01, 51-07-01, 51-07-03 | Covered |
| REQ-2 | After `%dash on`, a twoway cell shows one live dash graph, no Stata picture and no browser window | PRD §8 c1 | §8 | 51-04, 51-05, 51-07 | build 51-04-03, 51-05-02; test 51-07-01, 51-07-03 | Covered |
| REQ-3 | `%%dash` (one cell) and `%dash <command>` (one line) draw with dash without the switch | PRD §4 One cell or one line; M1 | §4 | 51-05 | build 51-05-02; test 51-05-01, 51-07-01 | Covered |
| REQ-4 | `%%stata -nodash` runs one cell through Stata's twoway while the switch is on | DISC Prefs1-Q2; M13; PRD §4 One cell through Stata | §4 | 51-05, 51-07 | build 51-05-02; test 51-05-01, 51-07-03 | Covered |
| REQ-5 | Rewritten words: `twoway`/`two`/`tw`, `graph twoway` and every spelling Stata accepts become `dash`; every spelling Stata draws as `scatter`/`line`/`tsline`/`tsrline` gains `dash` when it has an argument; lower case only | M2; P4-3; PRD §4 Commands drawn by dash | §4 | 51-03 | build 51-03-02, 51-03-03; test 51-03-01, 51-03-04 | Covered |
| REQ-6 | Measured against Stata: the word table equals the measured fixture (a drawn graph, never rc 0 alone); forms Stata refuses are left as typed and keep Stata's error | PRD §8 c2; P4-3 | §8 | 51-03 | build 51-03-01 (extract script, fixture), 51-03-03; test 51-03-01 (T-1), 51-03-04 (S03 parity) | Covered |
| REQ-7 | No rewrite of a twoway word with no argument or before a dash subcommand word; never `dash twoway` | P4-14 | §4 | 51-03 | build 51-03-03; test 51-03-01 | Covered |
| REQ-8 | `name()`, `nodraw` and `saving()` go to dash; `nodraw`/`-nogr` show nothing; `saving()` still shows the frame | DISC Core1-Q2; M3 | §4 | 51-03, 51-04 | build 51-03-03, 51-04-03; test 51-03-01, 51-04-01, 51-07-03 | Covered |
| REQ-9 | A named twoway shows nothing until `dash build`, with dash's one-line registration note | DISC Integ1-Q1; M3 | §4 | 51-04, 51-07 | build 51-04-07; test 51-04-06, 51-07-01 | Covered |
| REQ-10 | Twoway commands inside loops and if-blocks are rewritten | DISC Core2-Q3; M5 | §4 | 51-03 | build 51-03-02, 51-03-03; test 51-03-01, 51-03-04 | Covered |
| REQ-11 | A program body defined in a dash cell is rewritten; later calls draw with dash; one program line is printed; skips in the body record nothing (`_dash_skip 0`) | DISC Core2-Q4; M5; P4-9 | §4 | 51-03, 51-05, 51-08 | build 51-03-03, 51-03-06, 51-05-05, 51-08-02; test 51-03-05, 51-05-04, 51-07-01, 51-08-01 | Covered |
| REQ-12 | Do-files run from a cell are not rewritten; a note (one-file and several-file forms) says so | DISC Core2-Q1; M5; PRD §7 | §4, §7 | 51-03, 51-05 | build 51-03-03, 51-05-05; test 51-03-01, 51-05-04, 51-07-01 | Covered |
| REQ-13 | `stata.run` from Python is not rewritten, and the help says so | DISC Core2-Q2; M5; PRD §7 | §7 | 51-08 | build 51-08-02 (help part 5); test none | Covered (P5-1, 18nov2026) |
| REQ-14 | Nothing else changes: comments, strings, Mata/Python/Java/`input` blocks and every byte (`\r\n` and `\r` included) are kept, and so is the line count, so error line numbers stay right | PRD §4 Commands drawn by dash; PRD §8 c3; P4-15 | §4, §8 | 51-03 | build 51-03-02, 51-03-03; test 51-03-01, 51-03-04 | Covered |
| REQ-15 | `graph export`, `combine`, `save`, `display` (every spelling Stata accepts) are skipped via `_dash_skip`: nothing printed, rc 0, data, `r()` and `e()` unchanged | DISC Core1-Q3; M4; PRD §4 Skipped | §4 | 51-03 | build 51-03-06; test 51-03-05 | Covered |
| REQ-16 | Skip notes: one per kind per cell, in the index's order, below the graphs, naming the lines and the way back for the mode; in every cell with a skip; in all three modes | M4; M13; DISC Prefs1-Q1; PRD §4 Skipped; PRD §8 c4 | §4, §8 | 51-05, 51-07 | build 51-05-05; test 51-05-04, 51-07-01, 51-07-03 | Covered |
| REQ-17 | Lines are counted as the notebook numbers them (the `%%` line is line 1; `this line` for the line forms) | P4-1 | §8 | 51-03, 51-05 | build 51-03-03, 51-05-05; test 51-03-01, 51-05-04, 51-07-01 | Covered |
| REQ-18 | A failed cell's notes name only the skipped lines that ran (`$dash__nbskip`) | P4-2; PRD §8 c4 | §8 | 51-03, 51-05 | build 51-03-06, 51-05-05; test 51-03-05, 51-05-04, 51-07-01 | Covered |
| REQ-19 | A cell that stops partway shows the graphs drawn so far, Stata's error and the notes for the lines run, in P4-10's order (a plain `%%stata` cell shows its graphs after the error) | DISC Edge1-Q1; M9; P4-10 | §4 | 51-04, 51-05, 51-07 | build 51-04-07, 51-05-05; test 51-05-04, 51-07-01, 51-07-03 | Covered |
| REQ-20 | A rewritten command that dash refuses stops the cell, with no fallback; the failure note gives the way back | DISC Edge2-Q1; M10; PRD §7 | §4, §7 | 51-05 | build 51-05-05; test 51-05-04, 51-07-01 | Covered |
| REQ-21 | `quietly` and `%%stata -qui` hide text, not graphs | DISC Edge2-Q2; M10 | §4 | 51-04, 51-05 | build 51-04-03, 51-05-02; test 51-05-01, 51-07-01 | Covered |
| REQ-22 | Display rule: after the cell, below Stata's text, its last unnamed graph only, then every `dash build` page in order; nothing extra | DISC Edge1-Q4 (+2 FU); M9; PRD §4 Graphs inside the notebook | §4 | 51-04, 51-07 | build 51-04-02, 51-04-07; test 51-04-01, 51-04-06, 51-07-01 | Covered |
| REQ-23 | Inline display in any IPython kernel, also for dash commands typed by hand; no browser window opens | DISC Quality1-Q1; M11; PRD §4 Graphs inside the notebook | §4 | 51-04 | build 51-04-02, 51-04-03; test 51-04-01, 51-07-01 | Covered |
| REQ-24 | `$dash_nbdisplay`: empty = embed, `text` = the line only, `browser` = today's behaviour; a bad value is refused with r(198) before any temp folder exists | M11; R-C2; P4-11; PRD §4 text-only mode | §4 | 51-04 | build 51-04-03, 51-04-07; test 51-04-01, 51-04-06, 51-07-01 | Covered |
| REQ-25 | The whole saved page is embedded in `<iframe srcdoc>` (escaped, never re-spliced) | DISC Prefs1-Q4; M12 | §4 | 51-04 | build 51-04-02; test 51-04-01, 51-04-10, 51-07-04 | Covered |
| REQ-26 | Sealed frame: `sandbox="allow-scripts allow-downloads allow-popups"` | DISC Quality1-Q2; M11 | §4 | 51-04, 51-08 | build 51-04-02; test 51-04-01, 51-08-01 | Covered |
| REQ-27 | Each frame's title, for screen readers, is the graph's (or the `dash build` page's) title, else "dash graph" | DISC Quality1-Q4; M11 | §4 | 51-04 | build 51-04-02; test 51-04-01, 51-07-04 | Covered |
| REQ-28 | A covered line sits under the iframe, shows when an untrusted notebook strips the iframe, and gives the trust steps | DISC Edge1-Q2; R-C1; M12; PRD §4 A line under each graph | §4 | 51-04, 51-07 | build 51-04-07; test 51-04-06, 51-07-04, 51-01-10 (manual) | Covered |
| REQ-29 | The help **and the notice** explain how to trust a notebook | DISC Edge1-Q2 | §4 | 51-08 (help); none (notice) | build 51-08-02; test 51-08-01 (the help quotes the covered line) | Covered (P5-2, 18nov2026) |
| REQ-30 | A `text/plain` line for viewers that cannot run a live graph (GitHub, PDF, email) | DISC Integ2-Q1; M12; R-C1 | §4 | 51-04 | build 51-04-07; test 51-04-06, 51-07-01 | Covered |
| REQ-31 | The size (3-10 MB per graph) is documented, with "clear outputs before sharing"; no limits or warnings | DISC Edge1-Q3; M12; PRD §7 | §7 | 51-08 | build 51-08-02 (help part 13); test none | Covered (P5-1, 18nov2026) |
| REQ-32 | Each graph carries its data: one sentence in the help and one line in the notice | DISC Quality1-Q3; M11 | §4 | 51-05, 51-08 | build 51-05-02, 51-05-05, 51-08-02; test 51-05-01, 51-05-04, 51-08-01 | Covered |
| REQ-33 | Notice N1 on `%dash on` and `%dash status`; N2 on the first `%%dash`/`%dash` in a kernel | DISC Prefs1-Q1; M13; PRD §4 A notice | §4 | 51-05 | build 51-05-02, 51-05-05; test 51-05-04, 51-07-01 | Covered |
| REQ-34 | Messages are plain `dash:` text lines, as in the console | DISC Visual1-Q3; M15 | §5 | 51-05 | build 51-05-02, 51-05-05; test 51-05-01, 51-05-04, 51-08-01 | Covered |
| REQ-35 | The frame is the graph's own size; a stretching page (by() included) fills the cell's width | DISC Visual1-Q1; M15; PRD §4 Graphs inside the notebook | §4 | 51-04 | build 51-04-02; test 51-04-01, 51-04-10 | Covered |
| REQ-36 | A graph wider than the column scrolls sideways at its exact size | DISC Visual1-Q2; M15 | §5 | 51-04 | build 51-04-02; test 51-04-10 | Covered |
| REQ-37 | The graph keeps its own scheme in dark themes and exports | DISC Visual1-Q4; M15; PRD §7 | §5, §7 | 51-04, 51-01 | build 51-04-02 (opaque white frame); test 51-01-10 (manual), G3 | Covered (manual check) |
| REQ-38 | Graphs show correctly in JupyterLab 4, Notebook 7, VS Code and HTML export: Chrome automatically, the rest by the maintainer | DISC Users1-Q1; M6; PRD §8 c1 | §8 | 51-01, 51-07, 51-08 | build 51-04-02, 51-08-07; test 51-07-04, 51-01-10, 51-08-09 (G3) | Covered |
| REQ-39 | Quarto: the maintainer checks it if they use it; otherwise the help says nbconvert is tested and Quarto is expected to work | P4-7 | §6 | 51-01, 51-08 | build 51-08-02; test 51-01-10, 51-08-01 (TestFrontEnds) | Covered |
| REQ-40 | JupyterLab 4.0-4.4 windowing is documented (use 4.5+, or Windowing mode contentVisibility) | R-C3; M12 | §10 | 51-08 | build 51-08-02 (help part 14); test none | Covered (P5-1, 18nov2026) |
| REQ-41 | Kernels may be local or remote (e.g. JupyterHub) | DISC Users1-Q2; M6 | §3 | 51-04, 51-08 | build 51-04-02 (self-contained frame), 51-08-02 (help part 1); test none | Excluded (maintainer's choice P5-3: left untested; help says expected to work) |
| REQ-42 | Three ways to load: `dash notebook [, on]`, `dash_setup, notebook(on)` and `%load_ext dash_magic` | DISC Users1-Q4; M7 | §4 | 51-05, 51-06 | build 51-05-02, 51-06-02, 51-06-05; test 51-05-01, 51-06-01, 51-06-04, 51-07-01 | Covered |
| REQ-43 | `dash notebook` loads with the switch off and `, on` turns it on (N1); a second run keeps the switch; outside a kernel it refuses with r(198); `dash_setup, notebook` / `notebook(on)` mirror this | DISC Prefs1-Q3; M7; M13 | §4 | 51-06 | build 51-06-02, 51-06-03, 51-06-05; test 51-06-01, 51-06-04 | Covered |
| REQ-44 | `%load_ext dash_magic` finds the module because `dash notebook` and the preference put dash's folder on `sys.path`; the help shows `%stata dash notebook` first and `%load_ext` to reload | DISC Business1-Q3; M7 | §4 | 51-06, 51-08 | build 51-06-02, 51-08-02; test 51-06-01, 51-08-01 (TestLoading) | Covered |
| REQ-45 | `%dash on` lasts until the kernel restarts; the preference turns the switch on in every new kernel; `nonotebook` removes it | DISC Users2-Q1; M7; PRD §4 preference | §4 | 51-05, 51-06, 51-07 | build 51-05-02, 51-06-05; test 51-06-04, 51-07-01, 51-07-03 | Covered |
| REQ-46 | The startup file acts only on Python 3.11+ with a shell, prints one `dash:` line on failure or a gone path, records an absolute path, and writes or removes only dash's own file | P4-16; A-51-06.5; PRD §4 preference | §4 | 51-06 | build 51-06-05; test 51-06-04 | Covered |
| REQ-47 | Both loaders register `sys.modules["dash_magic"]` before exec and pop it on failure; `dash notebook` reuses a loaded module | P4-17 | §4 | 51-06 | build 51-06-02, 51-06-05; test 51-06-01, 51-06-04 | Covered |
| REQ-48 | IPython below 8 is refused: the extension raises, `dash notebook` exits r(198), the startup file prints one line | P4-25; PRD §7 | §7 | 51-05, 51-06, 51-08 | build 51-05-02, 51-06-02, 51-06-05, 51-08-02; test 51-05-01, 51-06-01, 51-06-04, 51-08-01 | Covered |
| REQ-49 | `dash_setup` run in a notebook installs into the kernel's Python and names it; no persistent Stata setting changes | DISC Integ1-Q4; M16; PRD §4 dash_setup | §4 | 51-06 | build 51-06-07, 51-06-09; test 51-06-06 | Covered |
| REQ-50 | `dash_setup` leaves `__main__` as it found it | P4-26 | §4 | 51-06 | build 51-06-08; test 51-06-06, 51-06-09 | Covered |
| REQ-51 | dash's `python:` statements leave `__main__` as found: no `_dash_*` names, a user's `os`/`sys` survives | P4-13 | §4 | 51-04 | build 51-04-04; test 51-04-01, 51-04-09, 51-07-01 | Covered |
| REQ-52 | `dash serve` refuses in a kernel (exact text, r(198)); unchanged outside a kernel.  Supersedes DISC Integ1-Q2 and M16's "serve unchanged" | P4-5; PRD §4 Nice; PRD §7 | §7 | 51-04 | build 51-04-04; test 51-04-01, 51-07-01 | Covered |
| REQ-53 | In a kernel (embed and text modes) the saved-to line prints only for a file `saving()` or `dash build` named; no temporary-preview line | DISC [DEFAULT] (narrowed by P4-6); P4-6 | §5 | 51-04 | build 51-04-07, 51-04-08; test 51-04-06, 51-07-01 | Covered |
| REQ-54 | In a kernel, `_dash_result` prints no Graph-window note | P4-12 | §5 | 51-04 | build 51-04-08; test 51-04-06, 51-07-01 | Covered |
| REQ-55 | A failed `-nogr` cell restores `grshow`, so later graphs still show | P4-18 | §4 | 51-05 | build 51-05-02; test 51-05-01, 51-07-01 | Covered |
| REQ-56 | Mixed cells: only twoway goes to dash, so Stata's own pictures may sit beside dash graphs; the help says so, nothing is printed | P4-23 | §4 | 51-08 | build 51-08-02; test 51-08-01 (TestRewriteTable) | Covered |
| REQ-57 | No change to dash outside notebooks: same pages, same browser behaviour | PRD §7 | §7 | 51-04 | build 51-04-03, 51-04-08; test 51-04-01, 51-04-09 | Covered |
| REQ-58 | `make test-notebook` runs on `<repo>/.venv-notebook/bin/python` (built on `/opt/anaconda3/bin/python3`) and refuses when that environment is missing or built on another Python | DISC Integ1-Q3 (+FU); Project Idea; M8; PRD §6 | §6, §8 | 51-02 | build 51-02-02, 51-02-03, 51-02-04; test 51-02-01, 51-02-06 | Covered |
| REQ-59 | `make test-all` and the release tier run `make test-notebook` (never silently skipped) | DISC Integ1-Q3 FU; M8; P4-21; PRD §8 c6 | §8 | 51-02 | build 51-02-03, 51-02-05; test 51-02-01 | Covered |
| REQ-60 | GitHub's Linux CI installs IPython (`ipython==9.7.*`) and runs the notebook tests that need no Stata | DISC Integ2 (D-51.9 ruled); DISC Users2-Q2; M8; P4-22 | §6 | 51-02 | build 51-02-05; test 51-02-01 | Covered |
| REQ-61 | macOS end to end with Stata: real kernels under pystata, exported pages in Chrome | DISC Users2-Q2; M8 | §8 | 51-02, 51-07 | build 51-02-04, 51-07-02; test 51-07-01, 51-07-03, 51-07-04 | Covered |
| REQ-62 | The help states the tested platform | DISC Users2-Q2 | §8 | 51-08 | build 51-08-02 (help part 18); test none | Covered (P5-1, 18nov2026) |
| REQ-63 | `make test` stays under 5 minutes; the notebook tier finishes within its budget | PRD §8 c6 | §8 | 51-02, 51-07 | build 51-02-02; test 51-02-06, 51-07-05 | Covered |
| REQ-64 | Help: a "Jupyter notebooks" section of dash.sthlp (`{marker notebooks}`), linked from the contents and from dash_setup's help; dash_setup.sthlp gains the options | DISC Patterns1-Q4; M14; PRD §4 Should | §4 | 51-08 | build 51-08-02, 51-08-03; test 51-08-01, 51-08-08 | Covered |
| REQ-65 | README "In a Jupyter notebook" section | PRD §4 Should | §4 | 51-08 | build 51-08-04; test none | Covered (P5-1, 18nov2026) |
| REQ-66 | Guide page "Jupyter notebooks" with an executed example notebook exported to HTML with live graphs, built by `make guide` (after its do-file examples) and `make guide-notebook` | DISC Integ2-Q2; M14; P4-20; PRD §4 Should | §4 | 51-08 | build 51-08-06, 51-08-07; test 51-08-01 | Covered |
| REQ-67 | The guide notebook holds two frames (one unnamed graph, one build page); the committed HTML is under 15 MB | P4-8 | §4 | 51-08 | build 51-08-06, 51-08-07; test 51-08-01 | Covered |
| REQ-68 | The guide builder injects the setup cell at run time, removes it from the published files and replaces temp paths; no edition is named | P4-19 | §4 | 51-08 | build 51-08-06; test 51-08-01, 51-08-07 | Covered |
| REQ-69 | The example notebook's HTML export shows live graphs with no browser errors | PRD §8 c5 | §8 | 51-08 | build 51-08-07; test 51-08-01 (test_guide_notebook_chrome), 51-08-08 | Covered |
| REQ-70 | CHANGELOG `### New in WP-51` under 0.1.0, one line per NB item | DISC Patterns1-Q2; M14 | §9 | 51-01, 51-03..51-08 | build 51-01-04, 51-03-04, 51-04-05, 51-04-10, 51-05-03, 51-05-05, 51-06-03, 51-06-05, 51-06-09, 51-08-08; test none | Covered (P5-1, 18nov2026) |
| REQ-71 | The CHANGELOG's lead sentence credits Phil Schumm's suggestion | DISC Business1-Q2; M14; PRD §4 Should; PRD §9 | §9 | 51-01 | build 51-01-04; test none (51-01-04's verify grep only) | Covered (P5-1, 18nov2026) |
| REQ-72 | The version stays 0.1.0 | DISC Patterns1-Q3; M14; PRD §9 | §7 | -- | -- | Excluded (PRD §7: no version change) |
| REQ-73 | The dates move | DISC Patterns1-Q3; PRD §9 | §9 | none | none | Covered (P5-5, 18nov2026) |
| REQ-74 | Same package, same terms, same download: dash.pkg ships `dash_magic.py` and `_dash_skip.ado` | DISC Business1-Q1; PRD §9 | §9 | 51-03 | build 51-03-03, 51-03-06; test 51-03-03, 51-03-06 (test_packaging) | Covered |
| REQ-75 | `PhilSchummSuggestion.md` and `NOTEBOOK_MAGICS_PLAN.md` move into `.ultraplan/`; the package root no longer allows them | DISC Business1-Q4 | -- | 51-01 | build 51-01-04; test 51-01-04, 51-01-05 (test_packaging) | Covered |
| REQ-76 | Process as past WPs: worktree agents per batch merged by cherry-pick, a failing test first, one commit per item | DISC Patterns1-Q1; M14 | -- | all | build index k.1-k.3; test-first 51-02-01, 51-03-01, 51-03-05, 51-04-01, 51-04-06, 51-05-01, 51-05-04, 51-06-01, 51-06-04, 51-06-06, 51-07-01, 51-08-01 | Covered (process) |
| REQ-77 | One truth script, `test/test_wp51_truth.cscript`, holds Stata's measured answers | DISC Patterns1-Q1; M14 | §8 | 51-01, 51-03, 51-04 | build 51-01-02, 51-01-03; test 51-01-05, 51-03-04, 51-03-05, 51-04-01, 51-04-06, 51-04-09 | Covered |
| REQ-78 | pystata is allowed only for WP-51 and only from `.venv-notebook` (CLAUDE.md rule 9), widened to the guide's notebook page build | M16; P4-4; Project Idea | §6 | 51-01, 51-08 | build W0.0 (index step); test 51-01-01 (checks the W0.0 commit) | Covered (process) |
| REQ-79 | nbstata kernel support | DISC Users1-Q3; M6; PRD §4 Nice | §7 | -- | -- | Excluded (PRD §7; M6) |
| REQ-80 | Turning `graph combine` into `dash build`, or `graph export` into a picture | DISC Core1-Q4; M4; PRD §4 Nice | §7 | -- | -- | Excluded (PRD §7; M4) |
| REQ-81 | A PyPI package | DISC Business1-Q3; M7 | §7 | -- | -- | Excluded (PRD §7; M7) |
| REQ-82 | A `-show` flag that prints the rewritten cell | P4-24 | §7 | -- | (51-08-01's TestGrammar checks its absence) | Excluded (PRD §7; P4-24) |

## Unmapped tasks

| Task | Name | Likely reason added |
|---|---|---|
| 51-01-06 | Prepare the trial folder and slot hold | Process: the throwaway trial run before any code (index Overview; PRD §10 risk 2) |
| 51-01-07 | Run the trial notebooks under pystata | Process: answers research questions M1-M17 of RESEARCH.md §9, not a requirement |
| 51-01-08 | Probe exports in headless Chrome | Process: trial measurement (M5, M14-M16), sized by review fix R1-28 |
| 51-01-09 | Write trial-run.md; commit the record | Process: records the trial's answers and proposed amendments A-n |
| 51-01-11 | Record the maintainer's results; commit | Process: records 51-01-10's checks and the amendment rulings (R1-22 folder note) |
| 51-02-07 | Check the hand-back | Process: hand-back hygiene (no writes to `~/Library/Jupyter` or `~/.ipython`) and a CLAUDE.md rule 10 proposal |
| 51-03-07 | Check the section end to end | Process: section close check; review fix R2-18 (no machine paths in shipped files) |
| 51-04-11 | Hand back the section | Process: checkpoint report (constants, ENV-12 flips, A-51-04.6 change) |
| 51-05-06 | Run the notebook tier; hand back | Process: G1 hand-back gate; review fix R1-15 (no fallback when the target refuses) |
| 51-06-10 | Hand back the section | Process: checkpoint report (A-51-06.5 text, P4-26 names, moved tests) |
| 51-07-06 | Check the hand-back | Process: hygiene and the G3 folder for the maintainer; review fixes R1-33, R1-36 |
| 51-08-05 | Move the help readers' pins | Harness: R9/R10 pin moves forced by the new help section |

## Gap Resolution Log

| # | Item | Type | Gap | Resolution |
|---|---|---|---|---|
| G-1 | REQ-13 `stata.run` not rewritten; help says so | Partial | Help part 5 is written by 51-08-02; no test asserts the passage (AC-51-08.4 has no test) | P5-1: TestEveryPart row (51-08) (18nov2026) |
| G-2 | REQ-29 help and notice explain trust | Partial | The help quotes the covered line (tested), but the index's binding N1/N2 text has no trust sentence, so no task builds the notice part | P5-2: trust sentence added to N1/N2 (index, 51-05); TestEveryPart row (18nov2026) |
| G-3 | REQ-31 size documented, no limits | Partial | Help part 13 is written by 51-08-02; no test asserts it | P5-1: TestEveryPart row (18nov2026) |
| G-4 | REQ-40 JupyterLab windowing documented (R-C3) | Partial | Help part 14 is written by 51-08-02; no test asserts it | P5-1: TestEveryPart row (18nov2026) |
| G-5 | REQ-41 local and remote kernels | Partial | Built by the self-contained frame and stated in help part 1; no test or maintainer check runs a remote kernel | P5-3: Excluded by the maintainer; help says expected to work, tested locally (18nov2026) |
| G-6 | REQ-62 help states the tested platform | Partial | Help part 18 is written by 51-08-02; TestBanned checks only that no edition or untested browser is named | P5-1: TestEveryPart row (18nov2026) |
| G-7 | REQ-65 README notebook section | Partial | 51-08-04 writes it; test_pages_index.py only rebuilds the landing page; no test asserts the section | P5-1: TestReadmeAndChangelog::test_readme_section (18nov2026) |
| G-8 | REQ-70 CHANGELOG heading and one line per item | Partial | Written by W0 and each item's commit; no test reads a `### New in WP-n` heading (51-01 Evidence); only 51-01-04's verify grep and WE.1 | P5-1: TestReadmeAndChangelog::test_changelog_heading_credit_and_lines (18nov2026) |
| G-9 | REQ-71 CHANGELOG credits Phil Schumm | Partial | 51-01-04 writes the lead sentence; checked by its verify grep only | P5-1: same test (credit in the lead sentence) (18nov2026) |
| G-10 | REQ-73 the dates move | Missing | No task or WE step updates dash's dates | P5-5: WE.8 moves the dates in the Close WP-51 commit (18nov2026) |
| G-11 | 51-01-06 | Unmapped | Trial-run harness | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-12 | 51-01-07 | Unmapped | Trial run | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-13 | 51-01-08 | Unmapped | Trial measurement in Chrome | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-14 | 51-01-09 | Unmapped | Trial record | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-15 | 51-01-11 | Unmapped | Maintainer-check record | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-16 | 51-02-07 | Unmapped | Hand-back check | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-17 | 51-03-07 | Unmapped | Section close check (R2-18) | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-18 | 51-04-11 | Unmapped | Checkpoint hand-back | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-19 | 51-05-06 | Unmapped | G1 hand-back gate (R1-15) | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-20 | 51-06-10 | Unmapped | Checkpoint hand-back | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-21 | 51-07-06 | Unmapped | Hand-back and G3 folder (R1-33, R1-36) | Kept (P5-4, maintainer approved): process task (18nov2026) |
| G-22 | 51-08-05 | Unmapped | Pin moves (R9/R10) | Kept (P5-4, maintainer approved): process task (18nov2026) |
