# ARCH-7 report: the renderer in parts

Date: 03dec2026.  Branch `architecture-consolidation`.  The maintainer chose "parts, one namespace".

## 1. What was done

`dash_render.py` (94,652 lines) is now 20 files.  `dash_render.py` itself (406 lines) keeps the header, the imports, the Python and package guards, and a loader.  Everything else is in 19 parts, `dash_render_<name>.py`, beside it.  The loader runs each part, in a fixed order, in `dash_render.py`'s own namespace.

The parts are not modules.  The renderer is one namespace however it is loaded: imported, run as a program, loaded by `dash.ado` (`_dash_xm_load`), run anew for each build (`_dash_run_renderer`), or copied for a column prefix (`_dash_module_for`).  A name is found, and replaced by a test, where it always was.  A function carries its part's file name and line numbers, so tracebacks and `inspect.getsource` of a function point into the part.

No code was rewritten to make the split.  A script labelled each top-level statement by subsystem and wrote the files; the two namespaces (one file, parts) were compared name by name and differ only in file paths, line numbers and the order of `__annotations__`.

| Part | Lines | Holds |
|---|---|---|
| glyphs | 14,788 | `GlyphMapper`: every plot type's drawing |
| axes | 11,209 | axes, ticks, scales, dates |
| serve | 9,623 | the served application's builder and launcher (suspended; kept) |
| renderer | 8,215 | `DashRenderer`: the saved page |
| filters | 7,571 | the page's filter script and its callbacks |
| core | 6,966 | shared helpers, temporary files, the per-prefix copy, the build's run |
| scheme | 5,997 | `SchemeParser` |
| by | 5,439 | `by()` |
| key | 4,582 | colour keys and the page's own functions run during a build |
| text | 4,475 | titles, notes, SMCL text |
| legend | 3,340 | legends |
| layout | 2,867 | grids, tabs, KPI cards |
| options | 2,249 | `OptionTranslator` |
| formats | 2,195 | display formats |
| expression | 2,104 | the expression evaluator |
| engine | 1,344 | the JavaScript engine |
| statistics | 824 | statistical helpers |
| main | 560 | the command line |
| notebook | 344 | the notebook route |
| `dash_render.py` | 406 | guards and loader |

The exact count of every file is in `arch_metrics-arch7.json` (`render_file_lines`).

**Target, largest source file under 20,000 lines:** met (largest 14,788; `dash.ado` is 18,366 and `dash_parse.mata` 17,318).

## 2. What changed with it (TR-7.2, one commit)

- **The loader** (`dash_render.py`): `_DASH_RENDER_PARTS` (a literal tuple, the load order), `_dash_render_files`, `_dash_render_stamp`, `_dash_render_source`, `_dash_render_part_code`, `_dash_render_part_cached`, `_dash_render_part_keep`, `_dash_render_part_compiled`, `_dash_render_load`.  A part's compiled code is kept on the interpreter, keyed by its path and the SHA-256 of its bytes, so a second run of the file in one Stata session compiles nothing.
- **`dash.ado`** (`_dash_xm_load`): the loaded renderer is keyed by the size and time of `dash_render.py` and of every `dash_render_*.py` beside it, so an edit to any part reloads it.
- **The per-prefix copy** (`_dash_module_for`) and the shared JavaScript engine (`_dash_js_shared`) are keyed by all 20 files (`_dash_render_stamp`).  The code graph rated `_dash_module_for` HIGH risk (3 execution flows); its behaviour is held by the record and by `test_working_columns.py`.  `_dash_source_of` and `_dash_js_shared` rated LOW; `stdlib_entry` UNKNOWN, its one product caller (`dash.ado`, `dash clear`) confirmed by text search.
- **The app embedding** (`_dash_source_of`): the module's text is the 20 files joined; a class's text is read from the part that defines it (`_dash_source_file_of`, `_dash_class_source`).  The served app's size is unchanged (4,152,707 bytes).
- **`dash clear`** (`dash_setup_lib.stdlib_entry`) compiles its pruning from all the files; new `render_files` reads the parts from the loader's text without running it.
- **`dash.pkg`**: 19 new `f` lines.  `net install` files every part in `PLUS/py/` beside `dash_render.py`.
- **Scripts**: `scripts/render_parts.py` (new) is the one reader of the renderer's files; the generated tables, the record, the metrics, the seeded trial, the function-coverage tools, the release gate and its verdict, and the lint target go through it.  Lint checks the parts as one text (a part alone uses names another defines).
- **A renderer without source** (WP-32) still works: a part may stand as `dash_render_<name>.pyc` when its `.py` is absent.

No user-visible text changed.

## 3. Trial on an installed layout

`scripts/release_gate.do`, run by hand against a copy of exactly what `dash.pkg` ships, in a scratch PLUS:

- `net install` rc 0; all 20 renderer files found inside `PLUS/py/`; the locator finds `dash_render.py` there.
- 13 of 14 examples build from the install, rc 0.  The 14th is `serve_dashboard.do`, rc 198: the served application is suspended, as before the split.
- All 26 schemes build, rc 0.  No `__pycache__` was written in `PLUS/py/`.

The gate's two virtual-environment sessions and its verdict script were not run.

## 4. Proof

| Layer | Result |
|---|---|
| L1 to L3, models (the full record) | 1,002 entries identical under Bokeh 3.9 and under 3.8 |
| Page script functions (`jsvec`) | identical |
| L1 to L3, Stata units | 1,264 units identical |
| L4, pictures | SVG identical for 337 of 338 (the unseeded `jitter()` example differs, as before); 150 screenshots differ because Chrome moved: 149 reproduce with the same digest from the tree before the split.  Baseline re-taken, stable over two exports (BASELINE-CHANGES.md section 16) |
| Everyday suite | 24,304 passed in 196 s (about 180 s before the split) |
| Certification scripts | 6 run, 6 pass: `test_render_locate`, `test_setup_honesty`, `test_render_log_clean`, `test_env_guards`, `test_conformance`, `test_setup_injection` |
| Lint, generated tables, served-test list | pass |
| Guards (`arch_metrics-arch7.json`) | saved page 2,691,999 bytes (same); served app 4,152,707 bytes (same) |

First load of the renderer with bytecode writing off, as under Stata: 0.76 s in parts against 1.10 s as one file (Python 3.14, this machine, two runs each).

## 5. Tests

- New: `test/test_render_parts.py`, 23 tests: the loader's functions, a class's file and text, `render_files`, `scripts/render_parts.py`, and the tools that span the parts.  Eleven function-map entries.
- 41 reads of `dash_render.py` in the tests now read the joined text (`common_helpers._render_text`, `_render_open`); the tests that copied the file copy all 20 (`_copy_renderer`); nine that called `inspect.getsource` on a renderer class call `dr._dash_source_of`.
- Four certification scripts copy or read the parts.
- None retired.

**Target, tests selectable per module:** met at the close.  `scripts/render_parts.py --tests <part>` lists the test files the function map names for the functions a part defines (statistics 15 files, axes 64, serve 42, glyphs 88, of 930), so a part's tests run alone; no test file was renamed or moved.  Three of the 23 new tests exercise functions only the served application's builder calls, so the served list suspends them with the rest of the served tests.

## 6. Limits and what was not run

- `inspect.getsource(<a renderer class>)` gives wrong text: Python looks a class up in its module's file, which is the loader.  `dr._dash_source_of(cls)` is right, and functions are unaffected.
- `dash_setup`'s file check names every missing part (the maintainer's ruling, 03dec2026): `dash_render.py ..... incomplete`, then the absent files' names, one failure.  HON-23 of `test_setup_honesty.cscript` was replaced with this case (its old case, no renderer at all, is held by `test_program_coverage.cscript`); no test was added.  The help's line on dash's own files says so.
- Not run: the batch tier, the whole certification suite (83 of 89 scripts), the notebook tier, the served tests (suspended), the release gate's verdict, the function-coverage and mutation tools (edited, unit-tested for the parts, not run whole), the seeded-change trial.
- `test_helper_source_cache_served.py` was edited for the parts and cannot be run while served tests are off.

## 7. Close (03dec2026)

The maintainer asked for the close on 03dec2026.  Both targets are met; nothing is open.  Commits: `9604c0d6` (the split), `5218b38b` (`dash_setup` names missing files), and the close (the test selector, this section).  Closing metrics: `.archplan/arch_metrics-arch7.json`.

## 8. Next

ARCH-8: final record and metrics, merge to local main on the maintainer's word, hand-over.
