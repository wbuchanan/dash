# Section 51-06: dash notebook, the notebook preference, and dash_setup in a kernel

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: NB-7, NB-8, NB-9 · Risk: green · Batch: 51.2 · Depends on: 51-03, 51-04 (codes against 51-05's interface) · Blocks: 51-07, 51-08 · Tasks: 10, 3 commits · Case-id prefix: Q5106

## Overview

**What is missing today.**  A Stata user in a notebook has no way to load dash's magics without writing Python: `dash_magic.py` is installed in Stata's ado folder, which is not on Python's `sys.path` (M7).  There is no way to have the magics in every new kernel.  And `dash_setup` run in a notebook cell installs into `c(python_exec)` and may suggest `python set exec`, while the Python that needs bokeh, numpy and pandas is the kernel's own (F1, M16).

**What will be true after.**
- **NB-7.**  `dash notebook` in a `%%stata` cell loads `dash_magic.py` by path, puts its folder at the end of `sys.path` (so `%load_ext dash_magic` and `%reload_ext dash_magic` work afterwards), registers the magics and prints the index's ready line; `dash notebook, on` also turns the switch on, which prints N1 (51-05's `set_switch`).
  - Outside a kernel it refuses with the index's line and r(198).
  - Under IPython below 8 it refuses with the index's line and r(198), with nothing loaded (P4-25).
  - A second `dash notebook` reuses the loaded module, so the switch is not reset (P4-17).
- **NB-8.**  `dash_setup, notebook` writes one startup file that dash owns, `<IPYTHONDIR or ~/.ipython>/profile_default/startup/60-dash-notebook.py`, which loads the magics in every new IPython; `notebook(on)` also turns the switch on there, silently (N1 then prints at the first switch cell, per the index); `nonotebook` removes the file.  A file there that dash did not write is never touched.
  - The file names absolute paths (R2-13).  It does nothing in a Python below 3.11 or where `get_ipython()` gives no shell; under IPython below 8 it prints the index's line prefixed `dash: `; when `dash_magic.py` is gone it prints the index's gone-path line; any other failure prints one `dash:` line, never a traceback (P4-16, P4-25).
  - The notebook options write or remove the file only: no dependency check, no pip (D-51-06.c).
- **NB-9.**  `dash_setup` run in a kernel installs into the kernel's `sys.executable`, says so on one line (PD-51.14), and never runs or suggests `python set exec` nor changes any persistent setting.  Every `dash_setup` run, in a kernel or not, leaves Python's `__main__` as it found it (P4-26).

**Test order and commit rule.**  Three commits: `(WP-51 NB-7)`, `(WP-51 NB-8)`, `(WP-51 NB-9)`.  Each item: failing tests saved (no commit), then code, then the commit with its CHANGELOG line and map entries.  51-06-10 is the section check.

### Section decisions (binding on the executor)

- **D-51-06.a Reuse, never re-execute, a loaded `dash_magic` (P4-17, A-51-05.7).**  `dash notebook` loads the module only when `sys.modules.get("dash_magic")` is absent, or present with a different real path (dash reinstalled elsewhere: then the old module's `unload_ipython_extension(ip)` runs first).  A second `dash notebook` reuses the module, so the switch state and the transformer (added once, found by its `_dash_magic_cleanup` marker, PD-51.5 as R1-31 words it) are kept; `load_ipython_extension` is called again (51-05 makes it idempotent).  The folder is appended to `sys.path` only when absent: appended, never prepended, so it shadows nothing installed; every `.py` file in that folder becomes importable by name, which 51-08's help says (R2-20).
- **D-51-06.b `notebook` and `notebook(on)` in one syntax.**  Stata's `syntax` cannot declare one name both as a flag and with an argument.  `dash_setup` therefore reads its option list once, before `syntax`: `_parse comma lhs rest : 0`, then a `gettoken _t rest : rest, bind` loop over the options.  A token equal (case-sensitive, full word) to `notebook`, `notebook(on)` or `nonotebook` sets local `_ds_nb` to `load`, `on` or `remove`; every other token is kept, by value (`macval`), and `syntax [, VENV(string)]` then reads `local 0 , <kept>`.  `bind` keeps `venv("/a/notebook(on)/x")` one token, so a path is never read as an option.  More than one notebook token: `dash_setup: give one of notebook, notebook(on) and nonotebook.` r(198).  A notebook token with `venv()`: the same line, r(198).  `notebook(off)` or any other argument: Stata's own refusal (the token is kept, and `syntax` refuses `notebook()` as an unknown option, r(198)).
- **D-51-06.c The preference does only the preference.**  `dash_setup, notebook | notebook(on) | nonotebook` writes or removes the startup file and exits rc 0, without the dependency checks or pip (fast, no network).  Plain `dash_setup` installs the packages as today.  This answers 51-07's IA-51-07.2 (closed by the index).
- **D-51-06.d The startup file** (stdlib only; it runs in the user's namespace, so it leaves no name there; P4-16, P4-17, P4-25):

  ```
  # written by dash_setup; dash_setup, nonotebook removes it
  def _dash_notebook_startup():
      import importlib.util, os, sys
      path = <repr of the absolute path of dash_magic.py>
      me = <repr of the absolute path of this file>
      on = <True|False>
      if sys.version_info < (3, 11):
          return
      try:
          import IPython
          ip = IPython.get_ipython()
      except Exception:
          return
      if ip is None:
          return
      try:
          if tuple(IPython.version_info)[:1] < (8,):
              print("dash: dash notebook needs IPython 8 or later; this kernel has " + str(IPython.__version__) + ".")
              return
          if not os.path.isfile(path):
              print("dash: 60-dash-notebook.py names " + path + ", which is gone; reinstall dash and run dash_setup, notebook again, or delete " + me + ".")
              return
          folder = os.path.dirname(path)
          if folder not in sys.path:
              sys.path.append(folder)
          mod = sys.modules.get("dash_magic")
          if mod is None or os.path.realpath(getattr(mod, "__file__", "") or "") != os.path.realpath(path):
              spec = importlib.util.spec_from_file_location("dash_magic", path)
              mod = importlib.util.module_from_spec(spec)
              sys.modules["dash_magic"] = mod
              try:
                  spec.loader.exec_module(mod)
              except BaseException:
                  sys.modules.pop("dash_magic", None)
                  raise
          mod.load_ipython_extension(ip)
          if on:
              mod.set_switch(True, announce=False)
      except Exception as e:
          print("dash: " + me + " could not load dash's notebook magics (" + type(e).__name__ + "); delete that file, or run dash_setup, nonotebook, to stop it.")
  try:
      _dash_notebook_startup()
  finally:
      del _dash_notebook_startup
  ```

  - The paths are embedded with `repr()`, never by string concatenation into code.  The marker is the first line, byte for byte.
  - The guards follow P4-16: Python 3.11 or later, and `get_ipython()` returning a shell (a terminal IPython included).  The text uses nothing newer than Python 3, so an older Python reads it and returns.
  - The gone-path line and the IPython line are the index's text; the failure line is this section's (A-51-06.5).
  - `sys.modules["dash_magic"]` is set before `exec_module` and popped if it fails (P4-17, R1-18).
- **D-51-06.e Where the file goes.**  `startup_dir(environ)` = `os.path.join(os.path.abspath(os.path.expanduser(environ.get("IPYTHONDIR") or "~/.ipython")), "profile_default", "startup")`, as the index says; a kernel running another profile is not covered (the help says so, 51-08).  The file is written to a temporary name in that folder and moved over with `os.replace`, never through a symbolic link: a link at the target is a foreign file.  The folder is made with `os.makedirs(..., exist_ok=True)`.
- **D-51-06.f Kernel detection in dash_setup.**  `dash_setup_lib.py` cannot import dash_render.py (it must run with bokeh missing), so it gets `in_kernel()`, the rule of `_dash_nb_kernel` (TR-51-04.1) written again; a pytest asserts both agree on every fake row (A-51-06.4).
- **D-51-06.g `venv()` in a kernel.**  The kernel's Python is fixed by the notebook; `dash_setup, venv(...)` there is refused: `dash_setup: venv() makes a Python Stata links to; in a notebook, dash_setup installs into this notebook's Python instead.` r(198) (A-51-06.3).  So the only `python set exec` hint (dash_setup.ado ~897, the venv path) is unreachable in a kernel.
- **D-51-06.h Interface used from 51-05.**  Only `load_ipython_extension(ip)` (which raises `ImportError` under IPython below 8), `unload_ipython_extension(ip)` and `set_switch(on, *, announce=True)` of the index.  No edit to `dash_magic.py`.  Tests use a fake `dash_magic.py` written to a temp folder.
- **D-51-06.i IPython 8 or later (P4-25).**  `dash notebook` checks `sys.modules["IPython"].version_info` right after the kernel check and before any `sys.path` or `sys.modules` change; below 8 it prints `dash notebook needs IPython 8 or later; this kernel has <version>.` (through `_dash_say`) and exits 198.
- **D-51-06.j dash_setup leaves `__main__` as it found it (P4-26).**  dash.ado may not be loaded when `dash_setup` runs, so dash_setup.ado has its own one-line `python:` statements, not dash.ado's `_dash_ns_*`.
  - The watched names are every name a `python:` line of dash_setup.ado binds; re-grep at edit time (`grep -o "python: .*" dash_setup.ado`).  At 4c7346ad: `sys`, `os`, `sfi`, `importlib`, `packaging`, `Macro`, `_im`, and every name starting `_dsl_` or `_dash_` (`_dsl_iu`, `_dsl_p`, `_dash_sp`, `_dash_pv`, `_dash_re`).
  - One exit for every path: `dash_setup` becomes a wrapper.  It keeps `_dash_setup_stata` and `version 19`, takes the snapshot, runs today's body, renamed `program define _dash_setup_main, rclass`, as `capture noisily _dash_setup_main \`macval(0)'`, keeps `_rc`, copies the body's r() with `return add` (before any other line can touch r()), restores, and `exit`s with the kept rc.  Every `exit` inside the body (refusals included) thus passes the restore, and the body's messages and r() are as before.
  - The snapshot lives in `__main__` as `_dash_setup_ns0`; it is kept when already there (a run that died before its restore), and popped by the restore.  Each line is `capture python:`, so a Stata with no Python linked (dash_setup's first job may be to link one) runs on unchanged.

## Risk: [green] -- new entry points; files written outside the repository

**Why.**  No existing path changes outside a notebook except `dash_setup`'s option reading.  The startup file is code every new IPython runs.

**Risk factors.**
1. The option pre-reader could change how `venv()` paths with `$`, backquotes or spaces reach `syntax`.
2. A test could write to the real `~/.ipython` (banned: BRIEF).
3. A broken startup file could stop every IPython from starting, in every environment that shares `~/.ipython` (terminal IPython, other conda kernels, old Pythons).
4. ENV-12's program list changes again (`_dash_notebook` runs `python:`).
5. A failed `exec_module` could leave a half-built `dash_magic` in `sys.modules`.

**Mitigation.**
1. Tokens are moved by value (`macval`); Q5106-7 runs the existing `venv()` refusal cases of test/test_setup_pep668.py's cscript twin unchanged (grep `venv(` in test/*.cscript) plus a path holding `notebook(on)`.
2. Every test sets `IPYTHONDIR` to a temp folder first and asserts it before writing (pytest `monkeypatch.setenv`; cscript `python: os.environ["IPYTHONDIR"] = ...` then an assert that the target starts with `c(tmpdir)`).
3. D-51-06.d's guards and its one `except`; `TestStartupFile::test_guards`, `::test_old_ipython_line`, `::test_a_raising_module_prints_one_line`; 51-07 starts a real kernel with the file present.
4. Flipped with a `Flipped:` line (R9), in NB-7's commit.
5. Both loaders register first and pop on failure (P4-17); `TestDashNotebookLoad::test_a_failed_exec_leaves_no_module` and `TestStartupFile::test_a_raising_module_prints_one_line`.
6. The P4-26 wrapper could change dash_setup's output, r() or rc, or break a test that reads `program define dash_setup`'s body (its `syntax` line).  `capture noisily` shows the body's text and errors as before; `return add` and `exit <rc>` keep r() and the rc; 51-06-08 greps test/ for readers of dash_setup's body and moves each to `_dash_setup_main` (R9), and reruns every dash_setup cscript.

## Dependencies

- **Depends on:** 51-03 (`dash_magic.py` exists and ships, `dash.pkg`), 51-04 (`_dash_nb_kernel`, the dispatcher's namespace mark and restore (P4-13), the fake-kernel block of test/test_notebook.cscript, ENV-12's list as 51-04 left it); 51-05's interface (D-51-06.h), not its code.
- **Blocks:** 51-07 (e2e: `dash notebook, on`, the startup file in a real kernel), 51-08 (documents these options).
- **Parallel batch 51.2** with 51-05; merge order 51-05, 51-06.  Disjoint files except the union-merged maps and CHANGELOG.

## Evidence

Routing (dash.ado ~165-206): `_subcmd` from a Mata regex; routes `kpi`, `image`, `build`, `clear`, `serve`, then the plot fallthrough:

```
    if "`_subcmd'" == "serve" {
        _dash_serve `macval(_args)'
        _dash_py_tidy
        exit
    }
```

Before routing, `_dash_require_mata`, 51-04's `_dash_ns_mark`, `_dash_require_deps` (every subcommand but `clear`) and the prefix-word refusal run (dash.ado ~105-126), so `dash notebook` without bokeh is refused by the dependency guard first; that is kept (the magics draw nothing without it).  `_dash_py_tidy` ends with 51-04's `_dash_ns_restore`, so the `_dash_nb*`, `importlib`, `os` and `sys` names `_dash_notebook` binds leave `__main__` as they were.

`dash_setup` (dash_setup.ado 19-28):

```
program define dash_setup, rclass
    _dash_setup_stata
    version 19
    syntax [, VENV(string)]
```

The lib loader (dash_setup.ado 1147) loads `dash_setup_lib.py` as `sys.modules["_dash_setup_lib"]`; entry points are called as `python: import sys; sys.modules["_dash_setup_lib"].stata_<name>()` and talk back through `sfi.Macro` locals (e.g. `_dash_setup_venv` ~1243).  `_linked()` (dash_setup_lib.py 829) returns `(sys.executable or None, raw)` when `c(python_exec)` is empty, else `resolve_exe(raw, pwd)`.  The `python set exec` hint: dash_setup.ado ~897 (`Restart Stata, link it with the python set exec line above ...`), reached only after `venv()`.  dash_setup.ado has no `_dash_abs_path` (it lives in dash_parse.mata, which dash_setup does not load), and `findfile` returns a relative path when the hit is through the adopath's `.` (R2-13).

ENV-12 (test/test_env_guards.cscript ~609) lists every program holding a `python:` line.  `SETUP_FUNCTIONS` (test/function_test_map.py 1898) must name every function of dash_setup_lib.py (test_function_test_map.py 244-280).

Facts: [I §2.1, §2.5] `get_ipython().kernel`; IPython runs every file in `profile_default/startup` at start in the user namespace; [I §1.7] Stata's `python:` is the kernel's interpreter, so `sys.executable` is the kernel's Python.  importlib's recipe registers `sys.modules[name]` before `exec_module`: a dataclass with string annotations looks up `sys.modules[cls.__module__]` while the module executes (R1-18).

### Tests that pin today's behaviour (flip, never delete)

- test/test_env_guards.cscript ENV-12's list: `_dash_notebook` inserted in file order (NB-7).
- `dash_setup, garbage(1)` → r(198) and an argument → r(101) (the comment at dash_setup.ado 24-27; grep `dash_setup` in test/*.cscript): must pass unchanged after D-51-06.b.

## User stories

- **US-51-06.1** As a Stata user in a notebook, I want to type `dash notebook` in a `%%stata` cell, so that I get `%dash` and `%%dash` without writing Python.
- **US-51-06.2** As a Stata user, I want `dash notebook, on`, so that one line turns dash on for the whole notebook.
- **US-51-06.3** As a Stata user, I want `dash_setup, notebook(on)` once, so that every new notebook draws twoway with dash.
- **US-51-06.4** As a Stata user, I want `dash_setup, nonotebook`, so that I can undo that with one command.
- **US-51-06.5** As a Stata user on a hub, I want `dash_setup` in a notebook cell to install into the notebook's Python, so that dash works there without my knowing which Python it is.
- **US-51-06.6** As a Python-savvy Stata user with other Python environments, I want dash's startup file never to break an IPython it cannot serve, so that my other kernels and terminals start as before.

## Business requirements

- **BR-51-06.1** `dash notebook` in a kernel makes `%dash` and `%%dash` available and prints the index's ready line; with `on`, the switch is on and N1 prints.  Running it twice changes nothing more and keeps the switch as it was.
- **BR-51-06.2** Outside a kernel, `dash notebook [, on]` prints the index's refusal and stops with r(198), changing nothing.
- **BR-51-06.3** After `dash notebook`, `%load_ext dash_magic` works in that kernel.
- **BR-51-06.4** The preference is one file dash owns; removing it removes the preference; a file dash did not write is never changed or removed.
- **BR-51-06.5** A new IPython starts normally when dash was removed or moved, when its Python is older than 3.11, when IPython is older than 8, or when loading fails: at most one `dash:` line, never a traceback.
- **BR-51-06.6** In a kernel, `dash_setup` installs into the kernel's Python, names it, and never changes a persistent Stata setting.
- **BR-51-06.7** Outside a notebook, `dash_setup` without the new options behaves as before.
- **BR-51-06.8** Under IPython below 8, `dash notebook` prints the index's line and stops with r(198), loading nothing.
- **BR-51-06.9** After any `dash_setup` run, ending well or with an error, `__main__` holds the same watched names with the same values as before it (P4-26); its printed text, r() and rc are as before.

## Technical requirements

- **TR-51-06.1** Route (dash.ado, after the `serve` route):

  ```
  if "`_subcmd'" == "notebook" {
      _dash_notebook `macval(_args)'
      _dash_py_tidy
      exit
  }
  ```
- **TR-51-06.2** `program define _dash_notebook` (`version 19`, after `_dash_serve`): `syntax [, ON]`; `_dash_require_python`; `_dash_xm_load`; then

  ```
  python: import sys, os, importlib.util
  python: from sfi import Macro as _dash_M
  python: _dash_M.setLocal("_nb_k", "1" if sys.modules["_dash_render_export"]._dash_nb_kernel() else "0")
  ```

  - `_nb_k` 0 → `display as error "dash notebook: no Jupyter kernel is running this Stata; run it in a notebook cell after stata_setup.config()."` and `exit 198`.
  - The IPython check (D-51-06.i), between the comments `// WP-51 NB-7: IPython version` and `// WP-51 NB-7: end of IPython version`:

    ```
    python: _dash_M.setLocal("_nb_iv", str(getattr(sys.modules["IPython"], "__version__", "")))
    python: _dash_M.setLocal("_nb_i8", "1" if tuple(getattr(sys.modules["IPython"], "version_info", (0,)))[:1] >= (8,) else "0")
    ```

    then `if "\`_nb_i8'" != "1" {` `mata: _dash_say("err", "dash notebook needs IPython 8 or later; this kernel has ", st_local("_nb_iv"), ".")` / `exit 198` `}`.
  - `capture findfile dash_magic.py`; not found → `display as error "dash notebook: dash_magic.py was not found on the ado-path; reinstall dash."`, `exit 601` (A-51-06.3).  The path is made absolute with `mata: st_local("_nb_p", _dash_abs_path(st_global("r(fn)"), c("pwd"), c("os")))`.
  - The load, between `// WP-51 NB-7: load dash_magic` and `// WP-51 NB-7: end of load` (each `python:` line an assignment, D-51-06.a; registered before exec and popped on failure, P4-17):

    ```
    python: _dash_nbp = _dash_M.getLocal("_nb_p")
    python: _dash_nbd = os.path.dirname(_dash_nbp)
    python: _dash_nbx = None if _dash_nbd in sys.path else sys.path.append(_dash_nbd)
    python: _dash_nbi = sys.modules["IPython"].get_ipython()
    python: _dash_nbo = sys.modules.get("dash_magic")
    python: _dash_nbr = _dash_nbo is not None and os.path.realpath(getattr(_dash_nbo, "__file__", "") or "") == os.path.realpath(_dash_nbp)
    python: _dash_nbx = None if (_dash_nbo is None or _dash_nbr) else _dash_nbo.unload_ipython_extension(_dash_nbi)
    python: _dash_nbs = None if _dash_nbr else importlib.util.spec_from_file_location("dash_magic", _dash_nbp)
    python: _dash_nbm = _dash_nbo if _dash_nbr else importlib.util.module_from_spec(_dash_nbs)
    python: sys.modules["dash_magic"] = _dash_nbm
    capture noisily python: _dash_nbx = _dash_nbr or _dash_nbs.loader.exec_module(_dash_nbm)
    if _rc {
        local _nb_rc = _rc
        // WP-51 NB-7: on a failed load
        python: _dash_nbx = sys.modules.pop("dash_magic", None)
        // WP-51 NB-7: end of failed load
        exit `_nb_rc'
    }
    python: _dash_nbx = _dash_nbm.load_ipython_extension(_dash_nbi)
    ```

  - Then `if "\`on'" != "" { python: _dash_nbx = sys.modules["dash_magic"].set_switch(True) }` (N1 is printed by `set_switch`), else `display as text "dash: %dash and %%dash are ready; %dash on draws every %%stata cell's twoway graphs with dash."`.
  - The `_dash_nb*`, `_dash_M`, `importlib`, `os` and `sys` names are restored or popped by the route's `_dash_py_tidy` (P4-13).
- **TR-51-06.3** dash_setup.ado: D-51-06.b's pre-reader before `syntax`; when `_ds_nb` is set: `_dash_setup_lib` (fail → its existing failure path), `capture findfile dash_magic.py` (not found → `dash_setup: dash_magic.py was not found on the ado-path; reinstall dash.`, r(601)), `r(fn)` into local `nb_magic`, `c(pwd)` into local `nb_pwd`, local `nb_mode` = `load|on|remove`, then `python: import sys; sys.modules["_dash_setup_lib"].stata_notebook()`, then `exit` with the rc the helper leaves in local `nb_rc` (0, 602 or 603).  The plain path is unchanged.
- **TR-51-06.4** dash_setup_lib.py (stdlib only; each in `SETUP_FUNCTIONS`):
  - `STARTUP_NAME = "60-dash-notebook.py"`, `STARTUP_MARKER = "# written by dash_setup; dash_setup, nonotebook removes it"`.
  - `startup_dir(environ) -> str` (D-51-06.e).
  - `startup_text(magic_path: str, on: bool, startup_path: str) -> str`: D-51-06.d exactly, with `repr(magic_path)`, `repr(startup_path)` and `repr(bool(on))`.
  - `owned(path) -> str`: `"none"` (no file and no link), `"dash"` (a regular file, not a link, whose first line equals `STARTUP_MARKER`), else `"foreign"`.
  - `write_startup(folder, magic_path, on) -> str` (the startup path is `os.path.join(folder, STARTUP_NAME)`) and `remove_startup(folder) -> str`: return `"written"`, `"removed"`, `"absent"` or `"foreign"`; a foreign file is left byte for byte.
  - `stata_notebook()`: reads locals `nb_magic`, `nb_pwd`, `nb_mode`; makes the path absolute, `magic = os.path.abspath(os.path.join(nb_pwd, nb_magic))` (R2-13); prints exactly one line and sets `nb_rc`:
    - written, load: `dash_setup: every new notebook kernel loads %dash and %%dash (<file>).`
    - written, on: `dash_setup: every new notebook kernel loads %dash and %%dash with the switch on (<file>).`
    - removed: `dash_setup: removed <file>; new notebook kernels no longer load dash.`
    - absent: `dash_setup: no dash notebook preference to remove.`
    - foreign: `dash_setup: <file> was not written by dash_setup; it is left as it is.`, `nb_rc` 602.
    - an `OSError`: `dash_setup: could not write <file>: <reason>.`, `nb_rc` 603.
  - `in_kernel(modules=None) -> bool` (D-51-06.f) and `stata_kernel()`: sets local `ds_kernel` (`"1"`/`"0"`) and, in a kernel, prints `dash_setup: installing into this notebook's Python, <sys.executable>.` (PD-51.14, exact).
  - `_linked()` gains first: `if in_kernel(): return (sys.executable or None), raw` (raw read as today).
- **TR-51-06.5** dash_setup.ado (NB-9): after `syntax` on the plain path, `_dash_setup_lib` and `python: import sys; sys.modules["_dash_setup_lib"].stata_kernel()`; when `ds_kernel` is 1 and `venv()` was given: D-51-06.g's line, r(198).  Where dash_setup prints the linked interpreter (~106, `c("python_exec")`), in a kernel it prints `sys.executable` instead (the line `stata_kernel` printed takes its place: skip the old one when `ds_kernel` is 1).  No `python set exec`, no `set_graph_show(..., perm=True)`, no `graph set`, nothing permanent.
- **TR-51-06.6** Maps: program_coverage_map.py `COVERAGE["dash.ado"]["_dash_notebook"] = ("test_notebook.cscript:Q5106-1", "test_notebook.cscript:Q5106-8")`; `dash_setup`'s existing entry gains `"test_notebook.cscript:Q5106-4"` and `"test_notebook.cscript:Q5106-9"`; the new program `_dash_setup_main` gets an entry in dash_setup.ado's map naming the cases `dash_setup`'s entry names (it is today's body).  `SETUP_FUNCTIONS` gains `startup_dir`, `startup_text`, `owned`, `write_startup`, `remove_startup`, `stata_notebook`, `in_kernel`, `stata_kernel` (each naming its test in test/test_notebook_setup.py).
- **TR-51-06.8** dash_setup.ado's namespace lines (P4-26, D-51-06.j), between the comments `// WP-51 P4-26: namespace lines` and `// WP-51 P4-26: end of namespace lines` inside the new `dash_setup` wrapper, each one `capture python:` statement that is an assignment or ends `.clear()` (no echo).  With `W` = the watched tuple of D-51-06.j written out (`("sys", "os", "sfi", "importlib", "packaging", "Macro", "_im")`) and the prefixes `("_dsl_", "_dash_")`:
  - mark: `capture python: _dash_setup_ns0 = globals()["_dash_setup_ns0"] if "_dash_setup_ns0" in globals() else {_k: _v for _k, _v in globals().items() if _k in W or _k.startswith(("_dsl_", "_dash_"))}`
  - restore: `capture python: [globals().__setitem__(_k, globals()["_dash_setup_ns0"][_k]) if _k in globals().get("_dash_setup_ns0", {}) else globals().pop(_k, None) for _k in sorted(_n for _n in set(globals()) | set(globals().get("_dash_setup_ns0", {})) if _n != "_dash_setup_ns0" and (_n in W or _n.startswith(("_dsl_", "_dash_"))))].clear()` then `capture python: [globals().pop("_dash_setup_ns0", None)].clear()`
  - The wrapper:

    ```
    program define dash_setup, rclass
        _dash_setup_stata
        version 19
        // WP-51 P4-26: namespace lines
        <mark>
        capture noisily _dash_setup_main `macval(0)'
        local _ds_rc = _rc
        return add
        <restore, two lines>
        // WP-51 P4-26: end of namespace lines
        exit `_ds_rc'
    end
    ```

    `_dash_setup_main` is today's `dash_setup` body from `syntax` on (D-51-06.b's pre-reader included), `version 19`, rclass.  Unlike dash.ado's restore, a run without a snapshot pops nothing but `_dash_setup_ns0` (the mark always runs first here).
- **TR-51-06.7** CHANGELOG under `### New in WP-51`:
  - `- dash notebook loads the %dash and %%dash magics in a notebook cell; dash notebook, on also turns the switch on (WP-51, NB-7)`
  - `- dash_setup, notebook and notebook(on) load the magics in every new notebook kernel, with the switch off or on; dash_setup, nonotebook removes that (WP-51, NB-8)`
  - `- dash_setup run in a notebook installs dash's packages into the notebook's own Python and names it (WP-51, NB-9)`

## Boundaries

- No edit to `dash_magic.py` (51-03, 51-05), `dash_render.py` (51-04), the dispatcher's namespace lines (51-04), the help or README (51-08), the e2e notebooks (51-07).
- Never touch the real `~/.ipython`, `~/Library/Jupyter` or a persistent Stata or pystata setting (BRIEF banned list); never run pip in a test.
- No PyPI package (M7).  `dash serve`'s kernel refusal is 51-04's (P4-5).

## Stata truth

None measured (no twoway comparison) and no truth block (R1-14): every Q5106 case lives once, in test/test_notebook.cscript, which the console binary runs as its own certification script.  NB-9 acts only in a kernel; its pytest covers it, and 51-07 runs `dash_setup` only with `nonotebook` in a kernel (no pip).  The kernel cases use 51-04's fake-kernel block in test/test_notebook.cscript.

## TDD test stubs

NB-7 first (51-06-01):
- cscript test/test_notebook.cscript (51-04 created it):
  - Q5106-1 (`capture noisily dash notebook` under a text log → rc 198 and the log's line equals the index's refusal);
  - Q5106-2 (`dash notebook, on` → the same);
  - Q5106-3 (`dash notebook, bogus` → r(198); `dash notebook extra` → r(198) or r(101) as Stata's `syntax` gives, recorded);
  - Q5106-8 (P4-25; 51-04's fake kernel whose fake `IPython` also has `version_info = (7, 34, 0)` and `__version__ = "7.34.0"`: `capture noisily dash notebook` → rc 198, the log's line is exactly `dash notebook needs IPython 8 or later; this kernel has 7.34.0.`, `python: assert "dash_magic" not in sys.modules`, and `sys.path` is as before the command; the fake undone after).
- pytest test/test_notebook_setup.py::TestDashNotebookLoad (unmarked).  The helper reads dash.ado's `python:` lines between the NB-7 marker pairs (stripping `python: ` and `capture noisily python: `; skipping Stata lines and, in the normal flow, the failed-load pair) and execs them in order in one dict holding the fakes: a fake `sfi.Macro` (`getLocal`/`setLocal` on a dict), a fake `IPython` whose `get_ipython()` returns a recording shell, and a fake `dash_magic.py` in a temp folder.
  - ::test_the_load_lines: the module is in `sys.modules["dash_magic"]`, its folder at the end of `sys.path` once, `load_ipython_extension` called with the shell; a second run reuses the module (same object, one exec, its `SESSION` untouched) and calls load again; a moved path calls the old module's unload first.
  - ::test_registered_before_exec (P4-17): a fake `dash_magic.py` whose top level asserts `sys.modules["dash_magic"]` is itself loads.
  - ::test_a_failed_exec_leaves_no_module (P4-17): a fake `dash_magic.py` raising `RuntimeError` at import: the exec line raises; the helper then execs the failed-load pair; `"dash_magic" not in sys.modules`.
  - ::test_the_ipython_version_lines (P4-25): the version pair over fake `IPython` rows (`(7, 34, 0)`/`"7.34.0"` → `_nb_i8 == "0"`, `_nb_iv == "7.34.0"`; `(9, 7, 0)` → `"1"`; no `version_info` → `"0"`).

NB-8 (51-06-04):
- pytest ::TestStartupFile (temp `IPYTHONDIR` via `monkeypatch.setenv`; the test asserts the folder is under `tmp_path` before any write; a fake `IPython` module installed with `monkeypatch.setitem(sys.modules, "IPython", ...)`, `get_ipython()` returning a recording shell, `version_info = (9, 7, 0)`):
  - ::test_dir (rows: IPYTHONDIR set, relative, unset → `~/.ipython` with `HOME` set to tmp);
  - ::test_text_exact (marker first; `repr` of paths holding a quote and a backslash compiles and round-trips; both paths absolute);
  - ::test_write_then_remove, ::test_rewrite_keeps_one_file;
  - ::test_foreign_file_left (a file without the marker and a symlink are each `"foreign"`, bytes unchanged);
  - ::test_runs_in_a_fake_kernel (exec the written file in a fresh dict: fake dash_magic loaded, `load_ipython_extension(shell)` called; with `on`, `set_switch(True, announce=False)` called; the dict after exec holds no new name);
  - ::test_guards (P4-16; rows: `monkeypatch.setattr(sys, "version_info", (3, 9, 0, "final", 0))`; `get_ipython()` returning None; `sys.modules["IPython"] = None` → nothing printed, nothing loaded);
  - ::test_old_ipython_line (P4-25; `version_info = (7, 34, 0)`, `__version__ = "7.34.0"`: stdout is exactly `dash: dash notebook needs IPython 8 or later; this kernel has 7.34.0.\n`, nothing loaded);
  - ::test_gone_path_line (exec after deleting the fake dash_magic.py: stdout is exactly the index's gone line naming both absolute paths);
  - ::test_a_raising_module_prints_one_line (P4-16, P4-17; a fake `dash_magic.py` raising `RuntimeError`: stdout is exactly the failure line of D-51-06.d with `RuntimeError`, no traceback, `"dash_magic" not in sys.modules`);
  - ::test_stata_notebook_lines (fake `sfi`: each outcome's exact line and `nb_rc`);
  - ::test_a_relative_path_is_made_absolute (R2-13; `nb_magic = "dash_magic.py"`, `nb_pwd = str(tmp_path)` → the file names `os.path.join(str(tmp_path), "dash_magic.py")`).
- cscript Q5106-4 (`python: import os; os.environ["IPYTHONDIR"] = "<c(tmpdir)>/q5106"` then assert it; `dash_setup, notebook` → rc 0, the file exists, its first line is the marker, it names `findfile dash_magic.py`'s absolute path; `dash_setup, notebook(on)` → `on = True` in it; `dash_setup, nonotebook` → gone; `dash_setup, nonotebook` again → the absent line; restore the env var).  Q5106-5 (a foreign file written by the case → `dash_setup, notebook` r(602), bytes unchanged).  Q5106-6 (`dash_setup, notebook nonotebook` → r(198); `dash_setup, notebook venv(x)` → r(198); `dash_setup, notebook(off)` → r(198)).  Q5106-7 (the existing `garbage(1)` and argument cases still r(198)/r(101); `dash_setup, venv("<tmp>/notebook(on)/v")` reaches the venv path check, not the notebook branch, read from its output line).

NB-9 (51-06-06):
- pytest ::TestKernelInstall::test_in_kernel_agrees_with_the_renderer (rows of fakes; `dash_render._dash_nb_kernel()` equals `dash_setup_lib.in_kernel()` on each), ::test_linked_is_the_kernel_python (fake kernel: `_linked()[0] == sys.executable` even with a `c(python_exec)` set in the fake `sfi`), ::test_stata_kernel_line (exact PD-51.14 line; nothing printed outside a kernel), ::test_no_persistent_call (the source of `stata_kernel`, `_linked` and the ado's kernel branch holds no `set exec`, `perm=True`, `graph set`).
- pytest ::TestSetupNamespace (P4-26; unmarked; reads the `capture python:` lines between dash_setup.ado's `// WP-51 P4-26` markers, strips `capture python: `, and execs them in one dict per row, as 51-04's TestNamespace does for dash.ado):
  - ::test_mark_and_restore_rows: the user's `os = "mine"` and `_im = 5` survive; `_dsl_iu`, `_dsl_p`, `_dash_sp`, `sfi`, `Macro`, `importlib` bound between mark and restore are popped when absent before; `_dash_setup_ns0` is absent after; a second mark while `_dash_setup_ns0` exists keeps the first snapshot;
  - ::test_every_bound_name_is_watched: every name a `python:` line of dash_setup.ado binds (the regex of D-51-06.j over the file) is in the watched tuple or has a watched prefix;
  - ::test_one_exit: `program define dash_setup` holds, in order, `_dash_setup_stata`, `version 19`, the mark, `capture noisily _dash_setup_main`, `return add`, the restore, `exit` and no other `exit`.
- cscript Q5106-9 (P4-26; console): `python: os = "mine"`; `python: _im = 5`; `dash_setup, nonotebook` (rc 0, no pip) and `capture dash_setup, notebook nonotebook` (rc 198) each followed by `python: assert os == "mine" and _im == 5 and "_dsl_iu" not in globals() and "_dash_setup_ns0" not in globals()`; then `python: import os` and `python: del _im`.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| `dash notebook` refusals and syntax | cscript Q5106-1..3, Q5106-8 (fake kernel, IPython 7) | -- | cert |
| the load lines, registration order, version lines | pytest TestDashNotebookLoad (fake sfi, IPython, dash_magic) | temp fake dash_magic.py | make test |
| the startup file, every outcome and guard | pytest TestStartupFile under a temp IPYTHONDIR | temp folders | make test |
| `dash_setup` options end to end in Stata | cscript Q5106-4..7 | temp IPYTHONDIR set from python: | cert |
| the kernel install | pytest TestKernelInstall | fakes | make test |
| dash_setup leaves `__main__` as found (P4-26) | pytest TestSetupNamespace (execs dash_setup.ado's own lines); cscript Q5106-9 | -- | make test / cert |
| in a real kernel | 51-07 (`dash notebook, on`; a kernel started with the startup file) | 51-07 | test-notebook |

Acceptance criteria:
- **AC-51-06.1** Q5106-1..9 pass under the console binary; nothing under the real `~/.ipython` changed (the case lists that folder's startup files before and after when it exists, and compares).
- **AC-51-06.2** test/test_notebook_setup.py passes on Stata's Python and on the package manager 3.14 (no IPython), no skip under `DASH_STRICT=1`.
- **AC-51-06.3** test_function_test_map.py, test_program_coverage_map.py and test_env_guards.cscript (ENV-12 flipped) pass.
- **AC-51-06.4** Every Q5106 case id appears once in test/*.cscript (R1-14): `grep -c "Q5106-<k> PASS" test/*.cscript` gives one file per id.
- **AC-51-06.5** Q5106-9 and TestSetupNamespace pass, and every dash_setup cscript passes unchanged after the wrapper (P4-26).

## Tasks

**Commit boundary.**  NB-7: 51-06-01 (no commit), 51-06-02 (no commit), 51-06-03 (commit `Load the notebook magics with dash notebook (WP-51 NB-7)`).  NB-8: 51-06-04 (no commit), 51-06-05 (commit `Add dash_setup's notebook preference (WP-51 NB-8)`).  NB-9: 51-06-06 (no commit), 51-06-07 (no commit), 51-06-08 (no commit), 51-06-09 (commit `Install into the notebook's Python when dash_setup runs in a kernel (WP-51 NB-9)`).  51-06-10 checks the section.

Every cscript run below uses BRIEF's two-line driver in a slot: `printf 'cd "%s/test"\nglobal dash_nobrowser 1\ndo "%s/test/%s"\n' "$WT" "$WT" test_notebook.cscript > <scratch>/run_test_notebook.do` then `scripts/stata_slot.sh <scratch> <scratch>/run_test_notebook.do` (the same for any other script named).

```xml
<task type="auto" id="51-06-01">
  <name>Write NB-7 failing tests and cases</name>
  <files>test/test_notebook.cscript, test/test_notebook_setup.py</files>
  <action><![CDATA[Add Q5106-1..3 and Q5106-8 to test/test_notebook.cscript (each `capture noisily` under `log using <tmp>, text replace`, then read the error line with `file read` and compare with the index's exact text; Q5106-8 sets `version_info`/`__version__` on 51-04's fake IPython module and undoes the fake after).  Create test/test_notebook_setup.py with TestDashNotebookLoad (TDD stubs): its helper reads dash.ado, takes the python: lines between the NB-7 marker pairs inside _dash_notebook as "TDD test stubs" says, and execs each in one dict holding the fakes (so the test runs the ado's own text).  No truth block (R1-14).  Run on the unmodified tree; save to <scratch>/51-06-01-failure.txt.]]></action>
  <verify><![CDATA[cscript: Q5106-1 fails (dash notebook is read as a plot type: "notebook is not a twoway plot type" or similar, rc 198 but a different line); pytest `/opt/anaconda3/bin/python3 -m pytest test/test_notebook_setup.py -q -n0` -> TestDashNotebookLoad fails (marker comments not found); failure file saved]]></verify>
  <done>NB-7's failing cases and tests exist, with the failure saved.</done>
</task>

<task type="auto" id="51-06-02">
  <name>Add the route and _dash_notebook</name>
  <files>dash.ado, test/test_env_guards.cscript</files>
  <action><![CDATA[Add TR-51-06.1's route after the serve route and `program define _dash_notebook` (TR-51-06.2) after _dash_serve, with a header comment, the kernel check, the IPython version pair (D-51-06.i), the load lines with their failed-load branch (P4-17: register before exec, `capture noisily` on the exec line, pop on a nonzero rc), and every python: line an assignment or a None-returning call (a one-line python: echoes a value).  Flip ENV-12's list (insert _dash_notebook in file order as the log prints it) with `// Flipped (WP-51 NB-7): dash notebook loads dash_magic through python: and joins the list, guarded.`.  Run Q5106-1..3 and Q5106-8 (test_notebook.cscript), test_env_guards.cscript and pytest test/test_notebook_setup.py::TestDashNotebookLoad.]]></action>
  <verify><![CDATA[logs: "Q5106-1 PASS", "Q5106-2 PASS", "Q5106-3 PASS", "Q5106-8 PASS", "ENV-12 PASS"; /opt/anaconda3/bin/python3 -m pytest test/test_notebook_setup.py -q -n0 -k DashNotebookLoad -> pass]]></verify>
  <done>dash notebook refuses outside a kernel and under IPython below 8, and loads the magics by path inside one, registering before it executes.</done>
</task>

<task type="auto" id="51-06-03">
  <name>Map and commit NB-7</name>
  <files>test/program_coverage_map.py, CHANGELOG.md</files>
  <action><![CDATA[Add `_dash_notebook` to program_coverage_map.py (TR-51-06.6) and NB-7's CHANGELOG line.  `git -C $WT pull --ff-only . main`; GitNexus detect_changes (scope all; re-run if partial).  Run test_program_coverage_map.py and the cases of 51-06-02.  Commit `Load the notebook magics with dash notebook (WP-51 NB-7)`; body: the failure text, `Regression: test/test_notebook.cscript Q5106-1 -- failed at <base sha> with <line>`, `Regression: test/test_notebook_setup.py::TestDashNotebookLoad::test_the_load_lines -- failed at <base sha> with ...`, `Flipped: test/test_env_guards.cscript ENV-12 -- _dash_notebook runs python:`.  grep the message for claude|anthropic (0).]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_program_coverage_map.py test/test_notebook_setup.py -q -n0 -> pass; subject ends "(WP-51 NB-7)"; git log -1 --format=%B | grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>NB-7 is committed on wp51-s06.</done>
</task>

<task type="auto" id="51-06-04">
  <name>Write NB-8 failing tests and cases</name>
  <files>test/test_notebook_setup.py, test/test_notebook.cscript</files>
  <action><![CDATA[Add TestStartupFile (TDD stubs) to test/test_notebook_setup.py: every test sets IPYTHONDIR (and HOME for the unset row) to tmp_path with monkeypatch and asserts the computed folder starts with str(tmp_path) before writing; the fake dash_magic.py records calls into a list it puts on itself; the fake IPython is installed with monkeypatch.setitem.  Add Q5106-4..7 to test/test_notebook.cscript (env var set and restored through python: os.environ; a guard assert that the target folder starts with c(tmpdir)).  Run on the tree as 51-06-03 left it; save to <scratch>/51-06-04-failure.txt.]]></action>
  <verify><![CDATA[pytest `/opt/anaconda3/bin/python3 -m pytest test/test_notebook_setup.py -q -n0 -k StartupFile` -> fails (AttributeError: dash_setup_lib has no startup_dir); cscript: Q5106-4 fails with r(198) "option notebook not allowed"; Q5106-7 passes (guard of today's behaviour); failure saved]]></verify>
  <done>NB-8's failing tests exist and today's dash_setup refusals are guarded.</done>
</task>

<task type="auto" id="51-06-05">
  <name>Write the preference; commit NB-8</name>
  <files>dash_setup.ado, dash_setup_lib.py, test/function_test_map.py</files>
  <action><![CDATA[Implement D-51-06.b's pre-reader in dash_setup before `syntax`, keeping `syntax [, VENV(string)]` unchanged for the kept tokens, and TR-51-06.3's notebook branch (nb_magic, nb_pwd, nb_mode).  Add to dash_setup_lib.py STARTUP_NAME, STARTUP_MARKER, startup_dir, startup_text (D-51-06.d exactly: guards, IPython line, gone line, register-then-exec, one except), owned, write_startup, remove_startup, stata_notebook (TR-51-06.4: the absolute path of R2-13; temp file + os.replace; never through a link).  Add their SETUP_FUNCTIONS entries and NB-8's CHANGELOG line.  Pull, detect_changes, run TestStartupFile, Q5106-4..7, test/test_setup_pep668.py and test_function_test_map.py.  Commit `Add dash_setup's notebook preference (WP-51 NB-8)` with the failure text and `Regression: test/test_notebook_setup.py::TestStartupFile::test_write_then_remove -- failed at <NB-7 sha> with ...` and `Regression: test/test_notebook.cscript Q5106-4 -- failed at <NB-7 sha> with r(198)`; grep the message.]]></action>
  <verify><![CDATA[logs: "Q5106-4 PASS" .. "Q5106-7 PASS"; /opt/anaconda3/bin/python3 -m pytest test/test_notebook_setup.py test/test_setup_pep668.py test/test_function_test_map.py -q -n0 -> pass; the development interpreter -m pytest test/test_notebook_setup.py -q -n0 -> pass; subject ends "(WP-51 NB-8)"; grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>dash_setup writes, rewrites and removes its own guarded startup file, refuses a foreign one, and NB-8 is committed.</done>
</task>

<task type="auto" id="51-06-06">
  <name>Write NB-9 failing tests</name>
  <files>test/test_notebook_setup.py</files>
  <action><![CDATA[Add TestKernelInstall and TestSetupNamespace (TDD stubs) to test/test_notebook_setup.py, and Q5106-9 to test/test_notebook.cscript.  The renderer is imported as test/conftest.py's helpers import it; the row fakes are installed with monkeypatch.setitem(sys.modules, ...).  Run on the tree as 51-06-05 left it; save to <scratch>/51-06-06-failure.txt.]]></action>
  <verify><![CDATA[pytest `/opt/anaconda3/bin/python3 -m pytest test/test_notebook_setup.py -q -n0 -k "KernelInstall or SetupNamespace"` -> fails (no in_kernel; _linked returns c(python_exec)'s interpreter in a fake kernel; the P4-26 markers not found in dash_setup.ado); Q5106-9 fails on `_dsl_iu` or `_im` left in __main__; failure saved]]></verify>
  <done>NB-9's failing tests exist.</done>
</task>

<task type="auto" id="51-06-07">
  <name>Install into the kernel's Python</name>
  <files>dash_setup_lib.py, dash_setup.ado</files>
  <action><![CDATA[Add in_kernel and stata_kernel and the first line of _linked (TR-51-06.4).  In dash_setup.ado's plain path add TR-51-06.5: the stata_kernel call after `syntax`; the venv() refusal in a kernel (D-51-06.g, exact line, r(198)); the interpreter line replaced in a kernel.  grep the ado and the lib for `set exec`, `perm=True`, `graph set` and confirm none is reachable in a kernel.  Run TestKernelInstall and test/test_setup_pep668.py.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_notebook_setup.py test/test_setup_pep668.py -q -n0 -> pass]]></verify>
  <done>dash_setup in a kernel installs into sys.executable and names it.</done>
</task>

<task type="auto" id="51-06-08">
  <name>Make dash_setup restore its Python names</name>
  <files>dash_setup.ado, test/program_coverage_map.py</files>
  <action><![CDATA[.ado files are not indexed: find dash_setup's callers and body readers with `grep -n "program define dash_setup\b\|dash_setup.ado" test/*.py test/*.cscript scripts/*.py`.  Rename today's `program define dash_setup, rclass` body (from `syntax` on) to `program define _dash_setup_main, rclass` (version 19) and add the wrapper of TR-51-06.8 above it, with the namespace lines between the P4-26 markers, the watched tuple re-grepped per D-51-06.j.  Move each test that reads dash_setup's body (its syntax line, the pre-reader) to _dash_setup_main, with a `Flipped:` note for the commit body (R9).  Add the program_coverage_map.py entries of TR-51-06.6 for Q5106-9 and _dash_setup_main.  Run TestSetupNamespace, Q5106-9, Q5106-4..7, test_setup_pep668.py, test_program_coverage_map.py and every dash_setup cscript (`grep -l dash_setup test/*.cscript`; each through the driver above).]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_notebook_setup.py test/test_setup_pep668.py test/test_program_coverage_map.py -q -n0 -> pass (TestSetupNamespace included); logs: "Q5106-4 PASS" .. "Q5106-7 PASS", "Q5106-9 PASS", and each dash_setup cscript's end line]]></verify>
  <done>Every dash_setup run leaves Python's __main__ as it found it, with its text, r() and rc unchanged.</done>
</task>

<task type="auto" id="51-06-09">
  <name>Map and commit NB-9</name>
  <files>test/function_test_map.py, CHANGELOG.md</files>
  <action><![CDATA[Add in_kernel and stata_kernel to SETUP_FUNCTIONS and NB-9's CHANGELOG line.  Pull, detect_changes; run test_function_test_map.py, test_notebook_setup.py, test_setup_pep668.py and the dash_setup cscripts (`grep -l dash_setup test/*.cscript`; each through the driver above).  Commit `Install into the notebook's Python when dash_setup runs in a kernel (WP-51 NB-9)` with the failure text and `Regression: test/test_notebook_setup.py::TestKernelInstall::test_linked_is_the_kernel_python -- failed at <NB-8 sha> with ...`, `Regression: test/test_notebook_setup.py::TestSetupNamespace::test_mark_and_restore_rows -- failed at <NB-8 sha> with ...`, `Regression: test/test_notebook.cscript Q5106-9 -- failed at <NB-8 sha> with ...` and the `Flipped:` lines of 51-06-08; grep the message.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_function_test_map.py test/test_notebook_setup.py test/test_setup_pep668.py -q -n0 -> pass; the dash_setup cscripts end ALL CHECKS PASSED (or their own end line); subject ends "(WP-51 NB-9)"; grep -ci 'claude\|anthropic' -> 0]]></verify>
  <done>NB-9 is committed on wp51-s06.</done>
</task>

<task type="checkpoint" id="51-06-10">
  <name>Hand back the section</name>
  <files>none</files>
  <action><![CDATA[Report the three shas, the ENV-12 flip, Q5106-3's recorded rc for `dash notebook extra`, the failure-line text of A-51-06.5 for the index, the watched names of P4-26 and each test moved to _dash_setup_main.  Do not run the full suite.]]></action>
  <verify><![CDATA[the hand-back lists G1's evidence for NB-7, NB-8 and NB-9]]></verify>
  <done>The maintainer has the section's results.</done>
</task>
```

## Section completion criteria

- NB-7, NB-8, NB-9 committed on `wp51-s06`, each with its CHANGELOG line and map entries.
- AC-51-06.1..5 met; the real `~/.ipython` untouched; no pip run by any test; dash_setup leaves `__main__` as it found it.

## Notes

- **Trap: one-line `python:`.**  A `python:...end` block breaks when loaded from the ado-path [C §2]; every load step is one line and an assignment.
- **Trap: the dependency guard runs first.**  `dash notebook` without bokeh prints the dependency refusal, not the kernel one; Q5106-1 runs where the dependencies are installed.
- **Trap: `%load_ext` after `dash notebook`.**  IPython's extension manager imports `dash_magic` by name, finds `sys.modules["dash_magic"]` (ours) and calls `load_ipython_extension` again: 51-05 makes it idempotent.  `%reload_ext` reloads through the module's spec, which `module_from_spec` set.
- **Trap: the startup file runs everywhere.**  Every IPython sharing `~/.ipython` runs it: terminal IPython, qtconsole, other environments' kernels.  Its guards (D-51-06.d) are the only protection; never remove the outer `except`.
- **The profile.**  Only `profile_default` is written (index); a kernel started with `--profile=x` does not run the file.  51-08's help says so.
- **Merge rules touched:** R6 (maps, SETUP_FUNCTIONS), R9 (ENV-12).  No R1 block (R1-14).

### Open questions for the maintainer

- **Q-51-06.1** Closed by P4-26: dash_setup.ado snapshots and restores its own names with its own one-line `python:` statements, through one exit (D-51-06.j, TR-51-06.8, task 51-06-08).

### Proposed index amendments (Phase 4 outcome)

- **A-51-06.1** Accepted for the marker text (`# written by dash_setup; dash_setup, nonotebook removes it`); its gone-path line is replaced by the index's R2-4 text.
- **A-51-06.2** Accepted: dash_setup's notebook lines (TR-51-06.4) and `dash_setup: give one of notebook, notebook(on) and nonotebook.` r(198).
- **A-51-06.3** Accepted: `dash notebook: dash_magic.py was not found on the ado-path; reinstall dash.` r(601); the same for `dash_setup:`; the venv()-in-a-kernel refusal of D-51-06.g, r(198).
- **A-51-06.4** Accepted: `dash_setup_lib.in_kernel()` restates `_dash_nb_kernel()`'s rule; a test holds the two equal.
- **A-51-06.5 (new, for the index).**  The startup file's failure line (P4-16 names none): `dash: <startup file> could not load dash's notebook magics (<ExceptionName>); delete that file, or run dash_setup, nonotebook, to stop it.`
