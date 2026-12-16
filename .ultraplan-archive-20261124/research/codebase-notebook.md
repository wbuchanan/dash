# [C] Codebase research for WP-51 (read, not run; 18nov2026, s3-bugs at 4c7346ad)

Cite as [C] §n.  Anchors are `file:line` as read; re-read before editing.

## §1 Browser-opening flow (dash.ado)

- `_dash_display_on` (12295) takes `args given mode graphics seam` and returns `r(on)`.  The `display()` argument decides first, then the seam global `$dash__display` (on/off), else `!(mode=="batch" | graphics=="off")`.
- `_dash_browser_wanted` (12321) is `syntax , SPEC(string asis) [SAVing DISPlay]` and returns `r(open)`.  `r(open)` is 0 when any of these holds:
  - `saving()` was given;
  - `${dash_nobrowser}` is set;
  - the spec contains `"nodraw":"nodraw"`;
  - `_dash_display_on` (called with `` "`c(mode)'" "`c(graphics)'" `` and the seam from `st_global("dash__display")`) gives 0.
- `_dash_dashboard_browser` (12369) is `[, NOBRowser DISPlay(string)]`.  It reads `_dash_registry_nodraw` (12343), `$dash_nobrowser` and `_dash_display_on`, and returns `r(open)` and `r(flag)` (`""` or `"--no-browser"`).
- `_dash_open_page` (12420) is `, PATH(string) [OS(string) DRYrun]`.  Its only shell line is guarded by `` if "`dryrun'" == "" & "${dash_nobrowser}" == "" `` (12494).  It returns `r(os) r(cmd) r(opened) r(rc)`.
- Call sites:
  - One-line form: `_dash_browser_wanted` at 14354 (before the preview is named with `_dash_tmp_preview, opened()`) and again at 14377; `_dash_open_page` at 14383.
  - `dash build`: `_dash_dashboard_browser` at 16831, `_dash_open_page` at 16835.
  - `dash serve`: `_dash_dashboard_browser` at 17033 (sets the flag only).
- Printed lines:
  - `dash: dashboard saved to …` at 14387 (one-line form, when not opened; 14391 adds the "temporary preview" line) and at 16824 (build, always).
  - The `name()` note `` dash: graph '`name'' registered. `` at 13806.
- `r(filename)` comes from global `dash__rfile`, set last at 14396 and after 16836; `_dash_result` (248) reads it.

## §2 Renderer invocation

- `_dash_do_render` (695) uses single-line `python:` statements only, because a `python:…end` block breaks when loaded from the ado-path.  It sets `sys.argv`, runs `` capture noisily python: _dash_render_ns = _dash_xm._dash_run_renderer("`_py_renderpy'") `` (753), and pops the names it bound.
- Loader `_dash_xm_load` (8995-9070):

  ```
  python: _dash_xs = None if _dash_ok else importlib.util.spec_from_file_location("_dash_render_export", _dash_rp)
  python: _dash_xm = _dash_xm if _dash_ok else importlib.util.module_from_spec(_dash_xs)
  capture python: _dash_xr = _dash_ok or _dash_xs.loader.exec_module(_dash_xm)
  python: _dash_xm._dash_export_key = _dash_key   // (realpath, size, mtime_ns)
  python: sys.modules["_dash_render_export"] = _dash_xm
  ```

  - `sys.path` is stripped of `""` and the working directory around it.
  - `dont_write_bytecode` is saved and restored.
  - `dash_setup.ado` 1147 uses the same pattern, on one line, for `_dash_setup_lib`.

## §3 Where W, H and a title are known

- `DashRenderer.render()` (dash_render.py 80899) reads `title_text = build.get("title","")` (80955).
- The root is `column(..., sizing_mode="stretch_width")`, so its width is fluid.
  - `self._last_layout_root = layout_root` (80852).
  - `file_html(layout_root, INLINE, title=title_text or "dash")` (80878).
  - The Bootstrap layout sets `_last_layout_root = None` (80717).
- `_dash_apply_figure_size` (31499) records `fig._dash_nominal_px = (w, h)`: the `xsize()`/`ysize()` box at 96 px per inch, else the scheme's graphsize (default 5.5×4 in = 528×384 px).  Without `xsize`, the height follows the stretched width at that ratio.
- Hook: `_dash_main_body` (87868), right after `html_content = renderer.render()` (~87936), where the renderer, the mode and `output_path` are all at hand.
  - Walk `renderer._last_layout_root` for `_dash_nominal_px`.
  - Take the title from the build options, or from the single graph's title.
  - Set it with `sfi.Macro.setGlobal`, guarded by `sys.modules.get("sfi")`.  Precedent: `_dash_label_ccl` (3105).
- A cell with several graphs needs state that accumulates, not one global overwritten per command.

## §4 Routing and setup

- Dispatch (dash.ado 165-203): `_subcmd` comes from a Mata regex, then `` if "`_subcmd'" == "kpi" {…} ``.  Add `` if "`_subcmd'" == "notebook" { _dash_notebook `macval(_args)' ; exit } `` before the plot fallthrough.
- `dash_setup` (dash_setup.ado 19) has `syntax [, VENV(string)]` only.  New options need `dash_setup.sthlp` and its help-claim tests.
- Packages are installed by `dash_setup_lib.stata_pip` (876) → `lock_install`, using the hash-pinned `dash_requirements.txt` with `--only-binary`, run under `c(python_exec)` through `_linked()`.
- `stdlib_entry(path, entry)` (706) AST-slices one top-level function of dash_render.py that runs without numpy, pandas or bokeh (`dash clear` uses it for `_dash_tmp_clear`).
- Every function in `dash_setup_lib.py` must be a key of `SETUP_FUNCTIONS` (test/function_test_map.py 1898), mapped to an existing `Class::test`; `test_function_test_map.py` 244-280 enforces this.

## §5 Tests and build

- **Program coverage.** `test/program_coverage_map.py` `COVERAGE` (42) needs an entry for every `program define` in `_ADO_FILES = ("dash.ado","dash_setup.ado")` (test_program_coverage_map.py 36).  A new `_dash_skip.ado` must be added to `_ADO_FILES`.
- **`test/test_packaging.py`:**
  - `SHIPPED_SOURCES` (52); `EXCLUDED_DIRS` (56); `_PACKAGE_FILES` (313).
  - `_ROOT_ALSO` (430) lists the root files allowed besides shipped files.
  - Opener guard (500-560):
    - exactly one shell line, in `_dash_open_page`, guarded by `dryrun` and `${dash_nobrowser}`;
    - exactly two `_dash_open_page` calls, each within 12 lines after a decider.
- **`dash.pkg`** ships `dash.ado dash.sthlp dash_setup.ado dash_setup.sthlp dash_parse.mata dash_render.py dash_setup_lib.py dash_requirements.txt` and the 26 schemes.
- **Truth script.** It comes from `test/templates/wp_truth_template.cscript` (`@@WP@@`).
  - `_wp_blocks` (test_cscript_hygiene.py 1256) requires `* ==== S<MM> <id>: … ====` blocks, gated by `WP51_ONLY`/`w51_run`, with timed start and end lines, above the marker.
  - Block heads must be `scaffold|tool|<GAPS4 id>`, and ids resolve through `test_tracking_documents.GAPS4_WP/GAPS4_SECTION` (1422-1438).  **WP-51 has no GAPS4 rows**, so its blocks need `tool:`-style heads or a new head kind (an architect decision).
- **Registration** in `test/run_all_cscripts.do`:
  - a `_cert_shards` row (175-183), written by `scripts/cert_shards.py add test_wp51_truth.cscript`;
  - a "secs" block (196-213);
  - a numbered run block like WP-49's (3876ff);
  - `_cert_release` (190) lists closed WPs.
- **Makefile:**
  - `PYTHON ?= python3`.
  - `test` runs on Stata's Python through `scripts/stata_python_exec.sh` (= `/opt/anaconda3/bin/python3`, which has IPython 9.7), with `DASH_STRICT=1 DASH_BASELINE=stata`.
  - `test-dev` uses `$(PYTHON)` (the package manager 3.14, no IPython), strict, baseline `dev`.
  - `test-all` = `scripts/run_all_tests.sh`.
  - `test-floor` needs `FLOOR_VENV`/`FLOOR_BASELINE`.
  - `cert`, `cert-release` and `cert-all` set `DASH_CERT_TIER` for `scripts/run_cert_suite.sh`.
  - `guide` runs `$(PYTHON) scripts/guide_examples.py`.
- **CI** (`.github/workflows/test.yml`): Python 3.11, 4 shards with `DASH_SHARD=k/4`.  It installs `bokeh==3.8.* pandas==2.3.* numpy==2.3.* scipy==1.16.* pytest pytest-xdist` (no IPython) and runs `make test-dev DEV_STRICT=0 DEV_BASELINE=py311`.
- **pytest** (`pyproject.toml`): `addopts = "-n 8 --dist loadgroup"`.
- **`test/conftest.py`:**
  - markers `serve`, `release`, `batch` (176-196);
  - `pytest_ignore_collect` (430) drops batch-tier files and other shards;
  - `_BASELINES` (1194) pins Python, bokeh, pandas, numpy and scipy;
  - `test/ci_shards.py` weighs files from `ci_shard_seconds.json`; an unlisted file weighs the median.
- **Strict mode.** Under `DASH_STRICT=1` a skip is a failure.  So IPython-dependent tests need their own tier or target; they must not run in `test-dev`/`test-all`'s the package manager leg.

## §6 Guide build

- `scripts/guide_examples.py` runs each `docs/guide/examples/<name>.do` (name `^[a-z][a-z0-9-]*$`) in batch Stata through `scripts/stata_slot.sh` with `$dash_nobrowser`.  It copies `<name>.html` and records the do-file's SHA-256 and the commit in `BUILD.md`.
- `test/test_guide_examples.py` checks the build; the prose is `docs/guide/guide.md`.
- `names()` lists `.do` files only.  An executed notebook (nbclient on a pystata kernel, then nbconvert to HTML) needs a new builder: a separate script and target, or an `.ipynb` branch in `names()`.

## §7 `scripts/corpus/extract.py`

- `_PREFIX_RE` (62) is `^\s*(?:(?:gr|gra|grap|graph)\s+)?(?:twoway|twowa|twow|two|tw)(?=$|[\s(,|])\s*`.  It is too permissive (it accepts `gra`, `grap` and `twowa`) and does not handle prefixes.
- Reusable ideas:
  - `_scan` (70): paren depth and quote state, with compound quotes;
  - `_split_top`, `_first_comma`, `_close_paren`, `_masked`, `_BY_PREFIX_RE`.
- None of it handles `//`, `/* */`, `///`, `*` comments or `#delimit`.

## §8 Existing IPython/Jupyter code

- No code mentions IPython, Jupyter, pystata, `get_ipython` or notebooks.
- Related material:
  - `dash.sthlp` 3563-3571 (`{marker iframe}`): a saved page has no `frame-ancestors` and may be framed.  Pinned by `test_help_claims_9.py` 159 and `test_help_claims_p16.py` 387.
  - `test_help_claims_8.cscript` 940-948 cites `pystata_integration.sthlp`.

## §9 Risks

- **Browser on the kernel's host.** Under pystata `c(mode)` is not "batch", so today a dash call launches the OS browser on the kernel's host, which may be a remote server.  The inline path must stop the opener without adding a third `_dash_open_page` call and without breaking the 12-line decider window in test_packaging.
- **Preview files are temporary.** The one-line preview is a 0600 file in `c(tmpdir)dash-<uid>/previews/`, kept 5 deep (`_DASH_PREVIEW_KEEP`, dash_render.py 3385).  Later previews and `dash clear` (`_dash_tmp_clear`, 4170) prune it.  So:
  - the bytes must be read before a later command can prune the file;
  - an iframe `src=` path would break.
- **Page size.** Pages are 2.9-9.6 MB; in `srcdoc` they bloat the `.ipynb` and may hit Jupyter's iopub data-rate limit.
- **CSP.** The page's CSP (`_DASH_CSP_STANDALONE`, 6212) is a `<meta>` with script hashes and `'unsafe-eval'`.  `_dash_seal_saved_page` (6435) and `_dash_csp_standalone` require exactly one CSP meta.  Embed the page as is, attribute-escaped, never re-spliced.
- **Printed lines.** The "dashboard saved to … temporary preview" lines (14387-14392) will show in every cell.
- **Namespace leak.** `_dash_py_tidy` (221) pops only listed names.  Other `_dash_*` names (`_dash_M`, `_dash_sp`, …) stay in `__main__`, which under pystata is the user's IPython namespace.
- **Globals survive `dash clear`.** `dash clear` does not sweep `dash__*` globals, so a new notebook global would survive it.
