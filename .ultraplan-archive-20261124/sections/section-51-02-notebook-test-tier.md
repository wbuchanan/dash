# Section 51-02: The notebook test tier

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: TL-1 · Risk: green · Batch: 51.1 · Depends on: 51-01 · Blocks: 51-05, 51-07 (and 51-08's guide builder, which reuses `test/notebook_kernel.py`) · Tasks: 7, 1 commit · Case-id prefix: Q5102 (no cscript case)

## Overview

**What is missing today.** The suite has three pytest tiers (default, `batch`, `release`; test/conftest.py:176-196, 305-466) and none for code that needs IPython or a Jupyter kernel. `make test` runs on Stata's Python (`/opt/anaconda3`, which has IPython), but `make test-dev` and `make test-all` run on the package manager 3.14 under `DASH_STRICT=1`, where IPython is missing and a skip is a failure ([C §5]); CI runs Python 3.11 with no IPython. Nothing in the repository starts a kernel, and nbclient's default `"python3"` kernel resolves to `/Users/billy/anaconda3`, not to the project's `.venv-notebook` ([I §4]).

**After this section.** Two markers, `notebook` (IPython, no Stata) and `notebook_e2e` (a kernel on `.venv-notebook`; most such tests also need pystata, Stata and Chrome), are registered; a file carrying either at module level is never collected unless `DASH_NOTEBOOK=1`. `make test-notebook` checks `.venv-notebook` with `scripts/notebook_python.sh` (missing, or built on another Python than `/opt/anaconda3/bin`: a clear message and exit 2) and runs both markers in one process on that interpreter. `make test-all` runs it after its pytest leg, and `make release` lists it among its prerequisites (index P4-21), so the tier is never silently skipped. CI installs IPython 9.7 (pinned, P4-22) after `make test-dev` and runs the `notebook` tests once. `test/notebook_kernel.py` gives every later notebook test and the guide builder an isolated kernel: a temp kernelspec `dash-nb` on `.venv-notebook`, a `KernelSpecManager(kernel_dirs=[<tmp>/kernels])`, `STATATMP=<tmp>/`, Jupyter's and IPython's folders under `<tmp>`, a stub page opener, and a hold on one Stata slot; and every in-process IPython test an isolated shell (`isolated_shell`, R1-6) that writes nothing under `~/.ipython`. `make test` stays under five minutes.

**Test order and commit rule.** One commit `(WP-51 TL-1)`. 51-02-01 writes every test of the section and saves their failure on the unmodified tree (no commit); 51-02-02..05 build the parts; 51-02-06 runs the section's tests, `make test-notebook` and the `make test` budget check, then commits. TL items add no CHANGELOG line (PD-51.11).

### Section decisions (binding on the executor)

- **D-51-02.a A notebook file is marked at module level.** `_NOTEBOOK_MARK = re.compile(r"(?m)^pytestmark = (pytest\.mark\.notebook(?:_e2e)?|\[[^\]\n]*\bpytest\.mark\.notebook(?:_e2e)?\b[^\]\n]*\])$")`, read once per file by `_notebook_file(path)` (lru-cached, as `_batch_file` is, conftest.py:358-364). A notebook file must not also carry `batch` or `release`.
- **D-51-02.b The collection rule** (in `pytest_ignore_collect`, before the shard check): without `DASH_NOTEBOOK=1` a notebook file is ignored in every run, a file or node id named on the command line included (pytest then reports "no tests ran", exit 5); with `DASH_NOTEBOOK=1` and a mark expression that begins with a notebook mark (`re.match(r"\s*\(?\s*notebook", markexpr)`), only notebook files are collected, so `make test-notebook` does not import the other 470-odd files; with `DASH_NOTEBOOK=1` and any other expression, collection is as today. `_shard_candidates` (conftest.py:378-389) leaves notebook files out unless `DASH_NOTEBOOK=1`, so they never weigh in CI's shard balance.
- **D-51-02.c The tier is never empty.** `make test-notebook` and CI's step would fail with exit 5 if no test carried their marks, and the first `notebook` test (51-05) and `notebook_e2e` test (51-07) come later. So this section adds `test/test_notebook_ipython_api.py` (`notebook`: the IPython surface WP-51 relies on) and `test/test_notebook_kernel_live.py` (`notebook_e2e`: a real kernel from `test/notebook_kernel.py` runs on `.venv-notebook` and writes nothing under the user's Jupyter folders). Neither needs Stata.
- **D-51-02.d The kernel's Python.** `write_kernelspec(tmp, python=None)` uses `sys.executable` when it lies in a folder named `.venv-notebook` (make test-notebook, also from a worktree given `NB_PY`), else `<repo>/.venv-notebook/bin/python` (`VENV_PYTHON`). Never Jupyter's `python3` spec, never the externally managed Python.
- **D-51-02.e Worktrees.** A worktree has no `.venv-notebook` (git ignores `.venv*/`). `NB_PY := $(CURDIR)/.venv-notebook/bin/python` is overridden on the command line: `make test-notebook PYTHON=the development interpreter NB_PY=/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python` (a command-line variable beats `:=`). `scripts/notebook_python.sh` takes that path as `$1`, so the check reads the main checkout's venv.
- **D-51-02.f Isolation beyond PD-51.10.** The kernel env also sets `IPYTHONDIR`, `JUPYTER_RUNTIME_DIR`, `JUPYTER_DATA_DIR` and `JUPYTER_CONFIG_DIR` under `<tmp>`, and `run_notebook` sets the same four in the test process while it runs (restored after): jupyter_client writes connection files under `jupyter_runtime_dir()` (jupyter_core/paths.py:197-208), which is `~/Library/Jupyter/runtime` by default. `<tmp>/bin` is first on the kernel's `PATH` and holds `open` and `xdg-open` stubs that append their arguments to `<tmp>/opened.log` and open nothing: dash's opener runs `open` by name (dash.ado:12475), and dash reads only the global `$dash_nobrowser` (dash.ado:12326, 12494), not an environment variable (IA-51-02.4).
- **D-51-02.g One Stata slot.** `stata_slot()` takes one of `scripts/stata_slot.sh`'s three slot folders (`/tmp/dash-stata-slot-<n>.d`, stata_slot.sh:9-11) with `os.mkdir` and removes it on exit, waiting `poll` seconds between rounds; the end-to-end tests (51-07) and the guide builder (51-08) hold one while their kernels run Stata, as BRIEF's "each holding one Stata slot" requires. stata_slot.sh itself cannot run a Python command.
- **D-51-02.h CI.** The notebook step runs on shard 1 only, after `make test-dev`, with `DASH_SHARD: ""` (so `_shard_for` returns None, conftest.py:396-399), installing `"ipython==9.7.*"` in that step (index P4-22, R2-15: the tests lean on IPython 9.7's decorator attributes, cleanup-transformer order and `post_execute` timing, and the job's other installs are pinned too): the four `make test-dev` jobs keep running without IPython, so 51-03's and 51-04's IPython-free tests (PD-51.4) are proved IPython-free on 3.11.
- **D-51-02.i An in-process shell is isolated** (R1-6).  `InteractiveShell.instance()` with no settings creates `~/.ipython/profile_default` and its history database, and the singleton it leaves is handed to the next caller in the same process with the first caller's config.  So every in-process IPython test (this section's TestTheSurface; 51-05's `shell` fixture) gets its shell from `notebook_kernel.isolated_shell(tmp)`: `IPYTHONDIR=<tmp>/ipython` while it is open, history off, `InteractiveShell.clear_instance()` before and after, the old `IPYTHONDIR` (or its absence) restored.  Each such test file asserts that nothing under `~/.ipython` is newer than its start.
- **D-51-02.j The release tier runs the notebook tier** (index P4-21, R1-8; IA-51-02.1 accepted).  `release: check test-batch test-release test-notebook gate`.

## Risk: [green] -- test wiring only; no shipped code changes

**Why.** The section changes how tests are collected and run, not what dash does.

**Risk factors.**
1. A wrong collection rule could drop default-tier files from `make test` or CI's shards silently.
2. `make test-all`'s verdict could ignore the new leg, or the leg could break the "never more than eight workers" rule.
3. A test could start a kernel that reads the user's kernelspecs or writes under `~/Library/Jupyter`.
4. `make test` could pass five minutes.

**Mitigation.**
1. TestTheNotebookTier pins each branch of D-51-02.b with stand-in configs (as TestTheBatchTierIsNotCollected does, test_test_tiers.py:226-266); test_ci_shards.py's `test_four_shards_split_the_default_tier_once` and `test_the_committed_table_covers_the_default_tier` still pass.
2. The new leg runs alone, `-n 0`, between the halves; its rc joins the final test (`[ "$prc" = 0 ] && [ "$nrc" = 0 ] && [ "$crc" = 0 ]`), pinned by test_run_all_tests.py.
3. D-51-02.f; test_notebook_kernel_live.py asserts the connection file is under `<tmp>/runtime`.
4. The section's unmarked files use only the standard library and `sh`; 51-02-06 times them (`--durations`), expected under 3 s together.

## Dependencies

- **Depends on:** 51-01 (W0 committed; trial-run.md's M1, M12 and the kernelspec route of D-51-01.b confirmed). If trial-run.md shows the inline kernelspec failing, stop and report.
- **Blocks:** 51-05 and 51-07 (their files carry the markers and use `test/notebook_kernel.py`); 51-08's `scripts/guide_notebook.py` imports `test/notebook_kernel.py`.
- **Parallel batch 51.1** with 51-03 and 51-04; merge order 51-02, 51-03, 51-04. Disjoint files: this section edits no dash code, no `function_test_map.py`, no `program_coverage_map.py`.

## Evidence

```
430 def pytest_ignore_collect(collection_path, config):
...
435     name = collection_path.name
436     if not (name.startswith("test_") and name.endswith(".py")):
437         return None
438     shard = getattr(config, "_dash_shard", None)
439     if (shard and os.path.dirname(str(collection_path))
440             == os.path.join(str(config.rootpath), "test")
441             and "test/" + name not in shard.files):
442         return True
443     if not _batch_file(str(collection_path)):
444         return None
```

Markers are registered in `pytest_configure` (conftest.py:163-200) with `config.addinivalue_line("markers", ...)`. `_covers_whole_suite` (:223-240) treats `test/` with `-m` as a whole-suite run, so `make test-notebook` takes the session lock (:253ff) and cannot run beside another whole run (intended: one heavy job at a time).

Strict mode: `pytest_sessionstart` refuses a drifted environment (:243-252); the `stata` baseline is Python 3.13, bokeh 3.8, pandas 2.3, numpy 2.3, scipy 1.16 (:1194-1196), which `.venv-notebook` inherits from `/opt/anaconda3` (`--system-site-packages`); a skip turns a strict run red (:1300-1325).

Makefile: `PYTEST_ARGS ?= -q -p no:cacheprovider` (line 13); `.PHONY` (line 22); `help` (24-43); `test-batch` (75-82) is the shape to follow; `release: check test-batch test-release gate` (127). scripts/run_all_tests.sh runs pytest (`> "$out/pytest.log"`), then `run_cert_suite.sh` (`> "$out/cert.log"`), then `gate_timing.py`, and ends `[ "$prc" = 0 ] && [ "$crc" = 0 ]`; `DRY_RUN=1` prints `pytest:` and `cert:` lines. `.github/workflows/test.yml`: one `test` job, matrix `shard: [1, 2, 3, 4]`, job env `DASH_SHARD: ${{ matrix.shard }}/4`, steps checkout, setup-python 3.11, install (`bokeh==3.8.* pandas==2.3.* numpy==2.3.* scipy==1.16.* pytest pytest-xdist`), `make test-dev PYTHON=python DEV_STRICT=0 DEV_BASELINE=py311 PYTEST_ARGS="-n 2"`.

`test/ci_shards.py`: a file missing from `ci_shard_seconds.json` weighs the median; test_ci_shards.py:97-105 allows at most a tenth of the candidates to be missing. Measured 18nov2026: 478 candidates, 34 missing, so 13 more fit; this section adds 2 unmarked files (`test_notebook_tier.py`, `test_notebook_kernel.py`), the rest of WP-51 about 4.

### Tests that pin today's behaviour (flip, never delete)

None is flipped. These must still pass unchanged: test_repo_hygiene.py::test_the_workflow_runs_test_dev_and_lint and ::test_the_workflow_fits_the_runner (the `make test-dev` line and matrix are untouched); test_run_all_tests.py::TestTheWiring::test_the_halves_run_one_after_the_other (`" &\n"` absent, pytest before `run_cert_suite.sh >`); test_test_tiers.py::TestTheMakefileRunsIt (the `release:` prerequisite line still names `test-release`); test_no_old_interpreters.py (new shell and Python files name no interpreter below 3.11).

## User stories

- **US-51-02.1** As a section author, I want one command that runs the notebook tests on the right Python, so that I never run them on the externally managed Python or Jupyter's default kernel by mistake.
- **US-51-02.2** As the maintainer, I want `make test-all` and `make release` to run the notebook tests, so that a notebook regression is never skipped at a batch end or a release.
- **US-51-02.3** As the maintainer, I want CI to check the IPython-only parts on Linux, so that a change breaking them on 3.11 shows on push.
- **US-51-02.4** As a test author, I want a kernel that is isolated from my Jupyter and IPython settings and cannot open a browser, so that tests leave the machine as they found it.

## Business requirements

- **BR-51-02.1** `make test-notebook` refuses to run, with a message naming the folder and the command that builds it, when `.venv-notebook` is missing or not built on `/opt/anaconda3/bin`.
- **BR-51-02.2** No run without `DASH_NOTEBOOK=1` collects a notebook test file; `make test`, `make test-dev`, `make test-batch` and `make test-release` collect exactly the files they collect today.
- **BR-51-02.3** `make test-all` fails when the notebook tier fails, and `make release` runs the notebook tier.
- **BR-51-02.4** CI runs the `notebook` tests once per push, on Python 3.11 with IPython 9.7 (pinned), and runs the other tests without IPython.
- **BR-51-02.5** A test kernel uses `.venv-notebook`'s Python, writes only under the test's temp folder, and opens no page; an in-process IPython shell in a test writes nothing under `~/.ipython`.
- **BR-51-02.6** `make test` stays under five minutes.

## Technical requirements

- **TR-51-02.1 conftest (test/conftest.py).** In `pytest_configure`, after the `batch` marker:

  ```
  config.addinivalue_line(
      "markers",
      "notebook: needs IPython, not Stata (WP-51).  Collected only under "
      "DASH_NOTEBOOK=1: make test-notebook, and CI's notebook step.",
  )
  config.addinivalue_line(
      "markers",
      "notebook_e2e: runs a kernel on .venv-notebook through "
      "test/notebook_kernel.py, most with pystata, Stata and Chrome "
      "(WP-51).  Collected only under DASH_NOTEBOOK=1: make test-notebook.",
  )
  ```

  After `_batch_file`: `NOTEBOOK_ENV = "DASH_NOTEBOOK"`, `_NOTEBOOK_MARK` (D-51-02.a), `@functools.lru_cache(maxsize=None) def _notebook_file(path) -> bool` (False on OSError), and `def _notebook_ignored(collection_path, config)` returning True, False or None by D-51-02.b (None: this rule does not decide). `pytest_ignore_collect` calls it right after the name check and returns True when it returns True. `_shard_candidates` adds `and (os.environ.get(NOTEBOOK_ENV) == "1" or not _notebook_file(os.path.join(folder, n)))` to its filter. Run GitNexus impact on `pytest_ignore_collect` and `_shard_candidates` first.
- **TR-51-02.2 The guard, `scripts/notebook_python.sh`** (new; `#!/bin/sh`, `set -u`):

  ```
  REPO="$(cd "$(dirname "$0")/.." && pwd)"
  py="${1:-$REPO/.venv-notebook/bin/python}"
  venv="$(dirname "$(dirname "$py")")"
  want="/opt/anaconda3/bin"
  build="/opt/anaconda3/bin/python3 -m venv --system-site-packages --without-pip"
  ```

  then, each message on stderr with exit 2:
  - `[ -x "$py" ]` fails: `make test-notebook: $py is missing; build it with $build $venv`
  - `$venv/pyvenv.cfg` missing: `make test-notebook: $venv/pyvenv.cfg is missing, so $venv is not a venv; rebuild it with $build --clear $venv`
  - `home` (from `sed -n 's/^home[[:space:]]*=[[:space:]]*//p' "$venv/pyvenv.cfg" | head -1`) is not `$want`: `make test-notebook: $venv is built on <home or "an unknown Python">, not /opt/anaconda3/bin (Stata's Python); rebuild it with $build --clear $venv`

  else it prints `$py` on stdout and exits 0. A header comment states its use and PD-51.9.
- **TR-51-02.3 The Makefile.** Add `test-notebook` to `.PHONY`; a `help` line `make test-notebook  the notebook tier (tests marked notebook or notebook_e2e) under .venv-notebook's Python, one process; refuses a missing environment or one built on another Python (NB_PY=<path> names it from a worktree)`; and after `test-batch`:

  ```
  # WP-51 (PD-51.9): the notebook tier -- the tests marked notebook (IPython,
  # no Stata) and notebook_e2e (a kernel on .venv-notebook, most with
  # pystata, Stata and Chrome) -- under the project's .venv-notebook, built
  # on Stata's Python.  scripts/notebook_python.sh refuses a missing
  # environment or one built on another Python.  One process: the
  # end-to-end tests hold one Stata slot.  A worktree has no .venv-notebook:
  # pass NB_PY=<main checkout>/.venv-notebook/bin/python.  make test-all
  # runs it after its pytest leg.
  NB_PY := $(CURDIR)/.venv-notebook/bin/python
  test-notebook:
  	@py="$$(sh scripts/notebook_python.sh '$(NB_PY)')" || exit 2; \
  	echo "pytest's notebook tier under $$py"; \
  	DASH_NOTEBOOK=1 DASH_STRICT=1 DASH_BASELINE=stata "$$py" -m pytest test/ -m "notebook or notebook_e2e" -n 0 $(PYTEST_ARGS)
  ```

  The `release:` line (Makefile:127) becomes `release: check test-batch test-release test-notebook gate` (D-51-02.j, index P4-21), with the line `# WP-51 (P4-21): the notebook tier runs in the release tier too.` added directly above it.
- **TR-51-02.4 make test-all (scripts/run_all_tests.sh).** After `cert_cmd=...`: `nb_cmd="make test-notebook PYTHON=$PYTHON"`; DRY_RUN prints `notebook: $nb_cmd` between its `pytest:` and `cert:` lines; after the pytest leg's `pytest.rc` line:

  ```
  t0=$(date +%s)
  make -C "$REPO" test-notebook PYTHON="$PYTHON" > "$out/notebook.log" 2>&1
  echo "rc=$? wall=$(( $(date +%s) - t0 ))" > "$out/notebook.rc"
  ```

  `nrc` is read as `prc` is; a summary line `notebook (1 process): $(tail -1 "$out/notebook.log" | tr -d '=') [$(cat "$out/notebook.rc")]` follows the pytest line; the last line becomes `[ "$prc" = 0 ] && [ "$nrc" = 0 ] && [ "$crc" = 0 ]`. The header comment names the third leg. `make -C "$REPO"` honours a caller's `NB_PY` from the environment only if exported; worktree gates are not run (G2 runs on s3-bugs).
- **TR-51-02.5 CI (.github/workflows/test.yml).** After the `make test-dev` step of the `test` job:

  ```
        # WP-51: the notebook tier's IPython tests (marker notebook), once,
        # on shard 1, after make test-dev so that the other tests run
        # without IPython; the notebook_e2e tests need Stata and run only
        # under make test-notebook on the certified machine.  IPython is
        # pinned to 9.7, the release the tests were written against (P4-22).
        - name: notebook tier (IPython, no Stata)
          if: matrix.shard == 1
          env:
            DASH_SHARD: ""
          run: |
            python -m pip install "ipython==9.7.*"
            DASH_NOTEBOOK=1 python -m pytest test/ -m "notebook and not notebook_e2e" -q -p no:cacheprovider -n 2
  ```

  The header comment gains one sentence saying so, naming the `ipython==9.7.*` pin.
- **TR-51-02.6 `test/notebook_kernel.py`** (new; standard library at module level; jupyter_client and nbclient imported inside the functions that use them):

  ```
  REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
  VENV_PYTHON = os.path.join(REPO, ".venv-notebook", "bin", "python")
  STATA_UTILITIES = os.environ.get("DASH_STATA_UTILITIES",
                                   "/Applications/StataNow/utilities")
  KERNEL_NAME = "dash-nb"
  SLOT_DIRS = tuple("/tmp/dash-stata-slot-%d.d" % n for n in (1, 2, 3))

  def kernel_python() -> str                       # D-51-02.d
  def jupyter_env(tmp: str) -> dict                # IPYTHONDIR, JUPYTER_RUNTIME_DIR,
                                                   # JUPYTER_DATA_DIR, JUPYTER_CONFIG_DIR
  def kernel_env(tmp: str, extra: dict | None = None) -> dict
      # jupyter_env(tmp) | {"STATATMP": <tmp> + "/", "dash_nobrowser": "1",
      #  "PATH": <tmp>/bin + os.pathsep + os.environ["PATH"]} | (extra or {})
  def write_kernelspec(tmp: str, python: str | None = None,
                       extra_env: dict | None = None) -> str
      # makes <tmp>/{kernels/dash-nb, bin, ipython, runtime, data, config};
      # writes kernel.json {"argv": [python or kernel_python(), "-m",
      #  "ipykernel_launcher", "-f", "{connection_file}"], "display_name":
      #  "dash notebook tests", "language": "python", "env": kernel_env(...)};
      # writes the stubs <tmp>/bin/open and <tmp>/bin/xdg-open (mode 0755):
      #  "#!/bin/sh\n# test/notebook_kernel.py: opens nothing; records the\n"
      #  "# page dash asked to open.\nprintf '%s\\n' \"$*\" >> '<tmp>/opened.log'\n";
      # returns <tmp>/kernels
  def kernel_manager(tmp: str)
      # jupyter_client.manager.KernelManager(kernel_name=KERNEL_NAME,
      #  kernel_spec_manager=jupyter_client.kernelspec.KernelSpecManager(
      #  kernel_dirs=[<tmp>/kernels]))
  def run_notebook(nb, tmp: str, *, cwd: str | None = None,
                   timeout: int = 600, allow_errors: bool = True)
      # write_kernelspec(tmp) when <tmp>/kernels/dash-nb is missing; sets
      # jupyter_env(tmp) in os.environ for the call and restores it after;
      # returns nbclient.NotebookClient(nb, km=kernel_manager(tmp),
      #  timeout=timeout, startup_timeout=120, allow_errors=allow_errors,
      #  resources={"metadata": {"path": cwd or tmp}}).execute()
  def opened_pages(tmp: str) -> list[str]          # <tmp>/opened.log's lines, [] when absent
  @contextlib.contextmanager
  def stata_slot(dirs=SLOT_DIRS, poll: float = 5.0, timeout: float | None = None)
      # D-51-02.g; yields the folder held; TimeoutError("no Stata slot is
      # free: <dirs>") after timeout seconds
  @contextlib.contextmanager
  def isolated_shell(tmp: str, config: dict | None = None)
      # D-51-02.i (R1-6); imports IPython.core.interactiveshell and
      # traitlets.config inside the function.  Saves os.environ's
      # IPYTHONDIR (or its absence), sets it to <tmp>/ipython (made),
      # calls InteractiveShell.clear_instance(), builds the plain dict
      # merged = {"HistoryManager": {"enabled": False}}, then for each
      # (section, values) of (config or {}):
      # merged.setdefault(section, {}).update(values); c = Config(merged)
      # (one call, so traitlets converts the nested dicts); then yields
      # InteractiveShell.instance(config=c).  In a finally:
      # InteractiveShell.clear_instance() and IPYTHONDIR restored.
  ```

  A module docstring states PD-51.10, the rule "never `~/Library/Jupyter`, never `~/.ipython`, never Jupyter's `python3` spec", that `nb` is an nbformat notebook whose first Stata cell sets `global dash_nobrowser 1`, and that in-process IPython tests take their shell from `isolated_shell`.
- **TR-51-02.7 The section's tests** (TDD test stubs) and no map entries: test helpers and scripts are outside `function_test_map.py` (it maps dash_render.py and dash_setup_lib.py); each new function has its named unit test (CLAUDE.md rule 3).

## Boundaries

- Do not edit dash.ado, dash_render.py, dash_magic.py, `_dash_skip.ado`, the help files, `function_test_map.py`, `program_coverage_map.py` or `test_packaging.py` (51-03/51-04 own them in this batch).
- Do not edit CLAUDE.md (rule 10's wording is the maintainer's; 51-02-07 proposes a sentence in the hand-back).
- Do not change the `make test-dev` step, the matrix or the install step of CI; do not add IPython to the install step.
- Never run Jupyter's server, never use the `python3` kernelspec, never write under `~/Library/Jupyter` or `~/.ipython` (R14, BRIEF Banned).

## Stata truth

None. No `.do` or `.cscript` is added; `test_notebook_kernel_live.py` starts a kernel but no Stata.

## TDD test stubs

First, written in 51-02-01 and red at the base:
- Test: test/test_notebook_tier.py::TestTheGuard::test_a_missing_environment_is_refused -- `sh scripts/notebook_python.sh <tmp>/v/bin/python` exits 2, stderr is TR-51-02.2's first message with `<tmp>/v`; red: the script does not exist.
- Test: test/test_notebook_tier.py::TestTheGuard::test_a_folder_that_is_no_venv_is_refused -- an executable `<tmp>/v/bin/python` (a `#!/bin/sh` stub) and no pyvenv.cfg: exit 2, the second message.
- Test: test/test_notebook_tier.py::TestTheGuard::test_a_venv_on_another_python_is_refused -- pyvenv.cfg `home = the development interpreter's folder`: exit 2, the third message naming `the development interpreter's folder`.
- Test: test/test_notebook_tier.py::TestTheGuard::test_the_right_venv_is_named -- pyvenv.cfg `home = /opt/anaconda3/bin`: exit 0, stdout is the python path and a newline.
- Test: test/test_notebook_tier.py::TestTheGuard::test_the_default_is_the_repositorys_venv -- the script's text holds `py="${1:-$REPO/.venv-notebook/bin/python}"`.
- Test: test/test_notebook_tier.py::TestTheMakefile::test_the_target_checks_then_runs_both_marks -- the `test-notebook:` recipe holds `NB_PY := $(CURDIR)/.venv-notebook/bin/python` above it, `sh scripts/notebook_python.sh '$(NB_PY)'`, `|| exit 2`, `DASH_NOTEBOOK=1 DASH_STRICT=1 DASH_BASELINE=stata`, `-m pytest test/ -m "notebook or notebook_e2e" -n 0`; `.PHONY` lists `test-notebook`; `help` names it.
- Test: test/test_notebook_tier.py::TestTheMakefile::test_the_release_tier_runs_the_notebook_tier -- the Makefile's `release:` line is exactly `release: check test-batch test-release test-notebook gate` (P4-21).
- Test: test/test_notebook_tier.py::TestTheWorkflow::test_the_notebook_step_runs_once_after_test_dev -- in test.yml the step named `notebook tier (IPython, no Stata)` follows the `make test-dev` step, has `if: matrix.shard == 1` and `DASH_SHARD: ""`, installs exactly `"ipython==9.7.*"` (P4-22) and runs `DASH_NOTEBOOK=1 python -m pytest test/ -m "notebook and not notebook_e2e"`; the install step before `make test-dev` does not name ipython.
- Test: test/test_run_all_tests.py::TestTheWiring::test_the_notebook_tier_runs_between_the_halves -- DRY_RUN output has `notebook: make test-notebook PYTHON=`; in the script's text `sh.index("-m pytest test/") < sh.index('make -C "$REPO" test-notebook') < sh.index("run_cert_suite.sh >")`, and its last line is `[ "$prc" = 0 ] && [ "$nrc" = 0 ] && [ "$crc" = 0 ]`.
- Test: test/test_test_tiers.py::TestTheNotebookTier::test_a_module_mark_makes_a_notebook_file -- parametrized: `pytestmark = pytest.mark.notebook` True; `pytestmark = pytest.mark.notebook_e2e` True; `pytestmark = [pytest.mark.notebook, pytest.mark.serve]` True; `pytestmark = pytest.mark.notebooks` False; `    pytestmark = pytest.mark.notebook` False; `pytestmark = pytest.mark.batch` False.
- Test: test/test_test_tiers.py::TestTheNotebookTier::test_without_the_variable_a_notebook_file_is_never_collected -- parametrized over a whole run, the file named, `-k x`, `--lf`, `markexpr="notebook"`: `pytest_ignore_collect` is True for a tmp notebook file, None for test_test_tiers.py.
- Test: test/test_test_tiers.py::TestTheNotebookTier::test_the_variable_collects_it -- `DASH_NOTEBOOK=1`, markexpr `""`: None for the notebook file and for test_test_tiers.py.
- Test: test/test_test_tiers.py::TestTheNotebookTier::test_a_notebook_run_collects_only_notebook_files -- `DASH_NOTEBOOK=1`, markexpr `notebook or notebook_e2e` and `notebook and not notebook_e2e`: None for the notebook file, True for test_test_tiers.py.
- Test: test/test_test_tiers.py::TestTheNotebookTier::test_the_shards_leave_notebook_files_out -- with a monkeypatched `_notebook_file` returning True for `test_ci_shards.py`, `_shard_candidates(_cfg())` lacks `test/test_ci_shards.py`, and has it under `DASH_NOTEBOOK=1`.
- Test: test/test_test_tiers.py::TestTheNotebookTier::test_the_marks_are_registered -- `request.config.getini("markers")` holds lines starting `notebook:` and `notebook_e2e:`.
- Test: test/test_notebook_kernel.py::TestTheKernelspec::test_it_names_the_venv_and_the_launcher -- `write_kernelspec(tmp, python="/x/.venv-notebook/bin/python")`: kernel.json argv is exactly `["/x/.venv-notebook/bin/python", "-m", "ipykernel_launcher", "-f", "{connection_file}"]`, returns `<tmp>/kernels`.
- Test: test/test_notebook_kernel.py::TestTheKernelspec::test_its_environment_stays_in_the_temp_folder -- env STATATMP is `<tmp>/`, dash_nobrowser `"1"`, IPYTHONDIR and the three JUPYTER_* under `<tmp>`, PATH starts with `<tmp>/bin` + `os.pathsep`; no value contains `Library/Jupyter` or `/.ipython`; `extra_env` entries are added.
- Test: test/test_notebook_kernel.py::TestTheKernelspec::test_the_stub_opener_records_and_opens_nothing -- `sh <tmp>/bin/open a b` exits 0 and `opened_pages(tmp) == ["a b"]`; `opened_pages(<empty tmp>) == []`.
- Test: test/test_notebook_kernel.py::TestThePython::test_a_notebook_venv_runs_its_own_kernel -- monkeypatched `sys.executable` `/a/.venv-notebook/bin/python` gives it; `the development interpreter` gives `VENV_PYTHON`.
- Test: test/test_notebook_kernel.py::TestTheManager::test_it_reads_only_the_temp_kernelspec -- fake `jupyter_client`, `jupyter_client.kernelspec` and `jupyter_client.manager` modules (monkeypatch.setitem on sys.modules) record their arguments: `kernel_dirs == [<tmp>/kernels]`, `kernel_name == "dash-nb"`.
- Test: test/test_notebook_kernel.py::TestTheRun::test_it_runs_the_client_isolated_and_restores -- a fake `nbclient` whose `NotebookClient.execute` records `os.environ["JUPYTER_RUNTIME_DIR"]` and its keyword arguments: runtime dir under `<tmp>`, `allow_errors=True`, `timeout=600`, `resources["metadata"]["path"]` the cwd given; afterwards `os.environ` is as before.
- Test: test/test_notebook_kernel.py::TestTheSlot::test_it_takes_a_free_slot_and_frees_it -- three folders under `<tmp>` as `dirs`, the first made already: the context yields the second; after it, the second is gone.
- Test: test/test_notebook_kernel.py::TestTheSlot::test_it_gives_up_when_none_is_free -- all three made, `poll=0.05, timeout=0.2`: TimeoutError naming the folders.
- Test: test/test_notebook_kernel.py::TestTheShell::test_it_isolates_and_clears -- fake `IPython`, `IPython.core`, `IPython.core.interactiveshell` (an `InteractiveShell` class recording `clear_instance()` calls and the `config` given to `instance()`, and `os.environ.get("IPYTHONDIR")` at that moment) and `traitlets`, `traitlets.config` (`Config` a dict subclass) modules: inside `isolated_shell(tmp, {"InteractiveShell": {"colors": "nocolor"}})` the shell was built with `IPYTHONDIR == <tmp>/ipython`, `config["HistoryManager"]["enabled"] is False` and `config["InteractiveShell"]["colors"] == "nocolor"`; `clear_instance` ran once before and once after; afterwards `IPYTHONDIR` is as before (set and unset cases, parametrized).
- Test: test/test_notebook_kernel.py::TestTheShell::test_it_restores_after_an_error -- an exception raised inside the `with` still clears the instance and restores `IPYTHONDIR`.
- Test: test/test_notebook_ipython_api.py::TestTheSurface (marker `notebook`) -- the shell comes from `notebook_kernel.isolated_shell(tmp_path)` (D-51-02.i); `IPython.version_info >= (8, 0)`, and under CI (`os.environ.get("GITHUB_ACTIONS") == "true"`) `IPython.version_info[:2] == (9, 7)` (P4-22; elsewhere the version comes from `/opt/anaconda3`, which strict mode's baseline holds); after the class, no file under `~/.ipython` has a modification time after the module's start (a missing `~/.ipython` passes); the shell has `input_transformers_cleanup` (a list), `events.register`/`unregister` accepting `post_execute`, `find_cell_magic`, `find_line_magic`, `register_magics`; `IPython.core.magic` has `Magics`, `magics_class`, `line_cell_magic`, `needs_local_scope`, `no_var_expand`; `IPython.display.display` accepts `raw=True` with a `{"text/html", "text/plain"}` dict (captured with `IPython.utils.capture.capture_output`).
- Test: test/test_notebook_kernel_live.py::TestALiveKernel (marker `notebook_e2e`) -- `run_notebook` on a two-cell notebook (`import sys, os; print(sys.executable)`; `print(os.environ["STATATMP"], os.environ["IPYTHONDIR"])`) under `tmp_path`: the first output is `kernel_python()`, the second names `<tmp>/` and `<tmp>/ipython`; `<tmp>/runtime` holds or held the kernel's connection file (checked by `KernelManager.connection_file` starting with `<tmp>/runtime`); nothing in `~/Library/Jupyter/runtime` or under `~/.ipython` is newer than the test's start.

No cscript case; no pin to flip.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| the guard script | pytest, `sh` subprocess, fake venvs | tmp | make test, test-dev, CI |
| Makefile, run_all_tests.sh, test.yml wiring | pytest, text | the files | make test, test-dev, CI |
| collection rule and shard candidates | pytest, stand-in configs | tmp files | make test, test-dev, CI |
| notebook_kernel.py functions | pytest, fakes for jupyter_client/nbclient | tmp | make test, test-dev, CI |
| IPython surface | pytest, marker notebook | -- | test-notebook, CI notebook step |
| a live kernel on .venv-notebook | pytest, marker notebook_e2e | tmp | test-notebook |
| the five-minute budget | `make test`'s `--durations` for the new files | -- | once, 51-02-06 |

Acceptance criteria:
- **AC-51-02.1** On the unmodified tree every new test fails or errors (saved); after the section all pass under `/opt/anaconda3/bin/python3` and `the development interpreter` (unmarked files), and under `make test-notebook` (marked files).
- **AC-51-02.2** `make test-notebook` with `NB_PY` pointing at a missing path prints the first guard message and exits 2 before pytest starts.
- **AC-51-02.3** `/opt/anaconda3/bin/python3 -m pytest test/ --collect-only -q -p no:cacheprovider | tail -1` reports the same number of tests before and after the section, plus exactly the unmarked tests it adds.
- **AC-51-02.4** The new unmarked files take under 3 s together in one process.

## Tasks

**Commit boundary.** TL-1: 51-02-01 (no commit) .. 51-02-06 (commit `Add make test-notebook on the project's notebook environment (WP-51 TL-1)`). 51-02-07 is the hand-back check.

```xml
<task type="auto" id="51-02-01">
  <name>Write the tier's failing tests</name>
  <files>test/test_notebook_tier.py, test/test_notebook_kernel.py, test/test_test_tiers.py</files>
  <action><![CDATA[In $WT=/Users/billy/Desktop/Programs/StataPrograms/d/dash-wt/wp51-s02 first write `git -C $WT rev-parse HEAD` to <scratch>/51-02-base.txt (its time is 51-02-07's reference). Create test/test_notebook_tier.py (TestTheGuard, TestTheMakefile, TestTheWorkflow), test/test_notebook_kernel.py (TestTheKernelspec, TestThePython, TestTheManager, TestTheRun, TestTheSlot, TestTheShell), test/test_notebook_ipython_api.py (`pytestmark = pytest.mark.notebook`; TestTheSurface, taking its shell from `notebook_kernel.isolated_shell`), test/test_notebook_kernel_live.py (`pytestmark = pytest.mark.notebook_e2e`; TestALiveKernel); add class TestTheNotebookTier to test/test_test_tiers.py (reusing its `_cfg`, :219-223, and `C`) and TestTheWiring::test_the_notebook_tier_runs_between_the_halves to test/test_run_all_tests.py, all as "TDD test stubs" says. The two unmarked new files import only the standard library, pytest and (inside tests) notebook_kernel. Run `/opt/anaconda3/bin/python3 -m pytest test/test_notebook_tier.py test/test_notebook_kernel.py test/test_test_tiers.py test/test_run_all_tests.py -q -n0` on the unmodified tree; save the output to <scratch>/51-02-01-failure.txt. Do not commit.]]></action>
  <verify><![CDATA[the run shows ImportError for notebook_kernel, failures for every TestTheGuard/TestTheMakefile/TestTheWorkflow/TestTheNotebookTier test and the new wiring test, and the old tests of test_test_tiers.py and test_run_all_tests.py passing; the failure file exists]]></verify>
  <done>Every TL-1 test exists and fails on the unmodified tree.</done>
</task>

<task type="auto" id="51-02-02">
  <name>Register markers and the collection rule</name>
  <files>test/conftest.py</files>
  <action><![CDATA[Run `node .gitnexus/run.cjs impact "pytest_ignore_collect" --direction upstream --repo .` and the same for `_shard_candidates`; record the risk. Apply TR-51-02.1 and D-51-02.a/b. Keep `_batch_file` untouched (a second cached read is cheaper to review than a shared reader).]]></action>
  <verify><![CDATA[`/opt/anaconda3/bin/python3 -m pytest test/test_test_tiers.py test/test_ci_shards.py -q -n0` -> pass; `/opt/anaconda3/bin/python3 -m pytest test/ --collect-only -q -p no:cacheprovider | tail -1` -> the base's count plus the unmarked tests 51-02-01 added (record both numbers in <scratch>/51-02-collect.txt)]]></verify>
  <done>Notebook files are collected only under DASH_NOTEBOOK=1, and only they in a notebook run.</done>
</task>

<task type="auto" id="51-02-03">
  <name>Write the guard and make target</name>
  <files>scripts/notebook_python.sh, Makefile</files>
  <action><![CDATA[Create scripts/notebook_python.sh (TR-51-02.2; `chmod 755`; it is run as `sh scripts/notebook_python.sh`, so the mode is not relied on) and add the Makefile parts of TR-51-02.3 (.PHONY, help line, the commented target after test-batch, and the `release:` line with `test-notebook` and its comment line, D-51-02.j).]]></action>
  <verify><![CDATA[`/opt/anaconda3/bin/python3 -m pytest test/test_notebook_tier.py test/test_test_tiers.py -q -n0 -k "Guard or Makefile"` -> pass (TestTheMakefileRunsIt still finds `test-release` on the `release:` line); `make test-notebook PYTHON=the development interpreter NB_PY=/nonexistent/.venv-notebook/bin/python` -> prints "make test-notebook: /nonexistent/.venv-notebook/bin/python is missing; build it with ..." and exits 2]]></verify>
  <done>make test-notebook refuses a wrong environment and otherwise runs the tier.</done>
</task>

<task type="auto" id="51-02-04">
  <name>Write the isolated kernel helper</name>
  <files>test/notebook_kernel.py</files>
  <action><![CDATA[Create test/notebook_kernel.py exactly as TR-51-02.6 gives it, with D-51-02.d/f/g/i. `run_notebook` saves the four keys' old values (or absence) and restores them in a `finally`; `isolated_shell` does the same for IPYTHONDIR and clears the IPython singleton before and after (R1-6). `write_kernelspec` writes JSON with `json.dump(..., indent=1, sort_keys=True)` and creates every folder with `os.makedirs(..., exist_ok=True)`. No module-level import of jupyter_client, nbclient, nbformat or IPython.]]></action>
  <verify><![CDATA[`/opt/anaconda3/bin/python3 -m pytest test/test_notebook_kernel.py -q -n0` and `the development interpreter -m pytest test/test_notebook_kernel.py -q -n0` -> pass (TestTheShell included: it uses fakes, so it runs where IPython is missing)]]></verify>
  <done>Tests and the guide builder can run a notebook on .venv-notebook, isolated and holding a slot, and in-process IPython tests get a shell that writes nothing under ~/.ipython.</done>
</task>

<task type="auto" id="51-02-05">
  <name>Wire make test-all and CI</name>
  <files>scripts/run_all_tests.sh, .github/workflows/test.yml</files>
  <action><![CDATA[Apply TR-51-02.4 (the third leg between pytest and cert, its DRY_RUN line, summary line and verdict) and TR-51-02.5 (the step and the header sentence). Do not touch the `make test-dev` step, the install step or the matrix.]]></action>
  <verify><![CDATA[`/opt/anaconda3/bin/python3 -m pytest test/test_run_all_tests.py test/test_notebook_tier.py test/test_repo_hygiene.py -q -n0` -> pass; `DRY_RUN=1 sh scripts/run_all_tests.sh` -> three lines, `pytest:`, `notebook: make test-notebook PYTHON=python3`, `cert:`]]></verify>
  <done>make test-all fails when the notebook tier fails, and CI runs the IPython tests once.</done>
</task>

<task type="auto" id="51-02-06">
  <name>Run the tier and budget; commit</name>
  <files>none</files>
  <action><![CDATA[In $WT run every file the section touched or added under both interpreters (`/opt/anaconda3/bin/python3 -m pytest test/test_notebook_tier.py test/test_notebook_kernel.py test/test_test_tiers.py test/test_run_all_tests.py test/test_ci_shards.py test/test_repo_hygiene.py test/test_no_old_interpreters.py -q -n0 --durations=0`, then the same under the development interpreter), then `make test-notebook PYTHON=the development interpreter NB_PY=/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python` (two files run: the IPython surface and the live kernel). Record in <scratch>/51-02-budget.txt the seconds of the two unmarked new files from --durations (under 3 s together) and the test-notebook wall time. Run `make lint PYTHON=the development interpreter` if ruff is installed (else note it). Pull (`git -C $WT pull --ff-only . main`), run `node .gitnexus/run.cjs detect-changes --scope all --repo .`, commit `Add make test-notebook on the project's notebook environment (WP-51 TL-1)` with the saved failure text and `Regression: test/test_notebook_tier.py::TestTheGuard::test_a_missing_environment_is_refused -- failed at <base sha> with <text>`; grep the message for claude|anthropic before and after.]]></action>
  <verify><![CDATA[all pass under both interpreters; make test-notebook ends "2 passed" (or more) with no skip and exits 0; budget file shows under 3 s; subject ends "(WP-51 TL-1)"; grep count 0]]></verify>
  <done>TL-1 is committed on wp51-s02.</done>
</task>

<task type="auto" id="51-02-07">
  <name>Check the hand-back</name>
  <files>none</files>
  <action><![CDATA[Confirm `ls ~/Library/Jupyter/runtime` and `find ~/.ipython -newer <scratch>/51-02-base.txt 2>/dev/null | head` show nothing created during the section and `/tmp/dash-stata-slot-*.d` holds no folder left by a test. Write <scratch>/51-02-handback.txt: the commit sha; the collect counts; the budget; that the only shared files are test/conftest.py (51-03 and 51-04 do not edit it) and test/test_test_tiers.py; that `isolated_shell(tmp, config=None)` is the helper 51-05's `shell` fixture uses (R1-6); and a proposed sentence for CLAUDE.md rule 10 for the maintainer: "The notebook tier runs apart, as make test-notebook (on .venv-notebook; in a worktree add NB_PY=<main checkout>/.venv-notebook/bin/python); make test-all runs it."]]></action>
  <verify><![CDATA[the hand-back file exists and names the sha]]></verify>
  <done>The section is handed back with its amendments and its rule-10 proposal.</done>
</task>
```

## Section completion criteria

- One commit `(WP-51 TL-1)`: the markers and collection rule in conftest, `scripts/notebook_python.sh`, `make test-notebook` and the `release:` line naming it (P4-21), the third leg of `make test-all`, CI's notebook step with `ipython==9.7.*` (P4-22), `test/notebook_kernel.py` with `isolated_shell` (R1-6), and the six test files or classes of "TDD test stubs", all green; `make test-notebook` green on the main checkout's `.venv-notebook`; nothing new under `~/.ipython` or `~/Library/Jupyter`.

## Notes

- **Traps.** (1) A notebook file named directly without `DASH_NOTEBOOK=1` is ignored and pytest exits 5 ("no tests ran"): run it with `DASH_NOTEBOOK=1 <venv python> -m pytest test/<file>.py -n0`. (2) `-n 0` after pyproject's `-n 8` turns xdist off; `--dist loadgroup` is then ignored. (3) `make test-notebook` takes the whole-suite lock (`test/` plus `-m` is a whole run), so it refuses to start while `make test` runs; that is intended. (4) The guard hook in `.claude/hooks/guard-full-suite.sh` counts a bare `pytest test/` launch, not `make test-notebook`. (5) The fake-module tests must remove their fakes (monkeypatch does); a real jupyter_client imported earlier in the same process is shadowed only for the test. (6) The `stata` baseline holds `.venv-notebook` because it inherits `/opt/anaconda3`'s packages; if a package is later installed into the venv alone (`.venv-notebook/bin/python -m pip`), strict mode may refuse it: report, never relax the baseline. (7) `test_notebook_kernel_live.py` and the CI step's `not notebook_e2e`: the e2e files must import nbclient, nbformat and nbconvert inside functions, so that CI can collect them with IPython alone (51-07 follows this).
- **Merge rules touched:** R10 (no count pin moves here), R14 (no browser but Chrome; no server).
- **Commit-body line forms:** `Regression: test/test_notebook_tier.py::TestTheGuard::test_a_missing_environment_is_refused -- failed at <sha> with "sh: scripts/notebook_python.sh: No such file or directory"`.

- **Phase 4 review (18nov2026) applied here:** P4-21/R1-8 (D-51-02.j, TR-51-02.3, the release test), P4-22/R2-15 (D-51-02.h, TR-51-02.5, the workflow test, TestTheSurface's CI version check), R1-6 (D-51-02.i, `isolated_shell`, TestTheShell), R1-15 (D-51-02.e's `NB_PY` form is the one 51-05, 51-07 and 51-08 use from their worktrees).  51-02-01 saves `<scratch>/51-02-base.txt` (the base sha) before its run; 51-02-07's `find -newer` reads its time.

### Proposed index amendments

- **IA-51-02.1 (make release).** *Accepted (index P4-21; D-51-02.j).* PRD §8 says `make test-notebook` "runs in the full gate and the release tier"; the index (M8, PD-51.9) names only `make test-all`. Proposed: `release: check test-batch test-release test-notebook gate`. TR-51-02.3 applies it only if accepted.
- **IA-51-02.2 (notebook_e2e's meaning).** *Accepted (index, Phase 4).* PD-51.9 defines `notebook_e2e` as "pystata, Stata and Chrome needed". Proposed: "runs a kernel on `.venv-notebook` through `test/notebook_kernel.py`; most such tests also need pystata, Stata and Chrome", so that `test_notebook_kernel_live.py` (no Stata) may carry it and keep the tier non-empty before 51-07 (D-51-02.c).
- **IA-51-02.3 (CI step placement).** *Accepted (index, Phase 4), with the IPython pin of P4-22.* PD-51.9 says CI "installs ipython and runs" the notebook tests. Proposed: on shard 1 only, after `make test-dev`, with `DASH_SHARD` emptied and IPython installed in that step (D-51-02.h), so the rest of CI stays IPython-free as PD-51.4 intends.
- **IA-51-02.4 (dash_nobrowser in the environment).** *Accepted (index, Phase 4).* PD-51.10 sets `dash_nobrowser` in the kernel environment, but dash reads only the Stata global (dash.ado:12326, 12378, 12494). It is kept (harmless), and the binding guards are the first Stata cell's `global dash_nobrowser 1` and the stub opener on the kernel's PATH (D-51-02.f).
- **IA-51-02.5 (notebook_kernel.py's interface).** *Accepted (index, Phase 4), with `isolated_shell` added by R1-6.* The index describes the helper as "temp kernelspec + KernelSpecManager(kernel_dirs=[tmp]) + STATATMP". Proposed: TR-51-02.6's names (`kernel_python`, `jupyter_env`, `kernel_env`, `write_kernelspec`, `kernel_manager`, `run_notebook`, `opened_pages`, `stata_slot`, `STATA_UTILITIES`), including the JUPYTER_* folders without which jupyter_client writes under `~/Library/Jupyter/runtime`, and `kernel_dirs=[<tmp>/kernels]` (the folder that holds `dash-nb/`).
- **IA-51-02.6 (worktrees).** *Accepted (index, Phase 4; R1-15 applies it to 51-05 and 51-08).* G1 requires `make test-notebook` to pass for 51-05..51-07 at hand-back, in worktrees that have no `.venv-notebook`. Proposed text for the batch procedure: run it as `make test-notebook PYTHON=the development interpreter NB_PY=/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python`.
