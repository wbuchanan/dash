# Section 51-05: The magics, the switch, and their messages

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: NB-5, NB-6 · Risk: yellow · Batch: 51.2 · Depends on: 51-02, 51-03, 51-04 · Blocks: 51-07 · Tasks: 6, 2 commits · Case-id prefix: Q5105

## Overview

**What is missing today.**  After batch 51.1 dash can rewrite a cell (51-03) and queue its pages for inline display (51-04), but nothing in a notebook calls either.  A user still types `%%stata`, gets Stata's SVG, and has no `%dash on`, no `%%dash`, no `%dash scatter y x`, no `%%stata -nodash`, and no note telling them that a `graph export` was passed over.

**After this section.**
- **NB-5.**  `dash_magic.py` gains its IPython part, with IPython imported only inside functions (PD-51.4):
  - one `dash` magic, both line and cell (`%dash`, `%%dash`), decorated as pystata's `stata` is plus `@no_var_expand`;
  - the `%dash on|off|status` switch with its replies (`N1`, the off and status lines, and the status's display line);
  - the cleanup transformer that turns `%%stata` into `%%dash --switch` and `%stata` into `%dash --switch` while the switch is on, and strips `-nodash` always (PD-51.5);
  - the call to pystata's own magic, found at call time, with a `%%` cell's body numbered from line 2 (`rewrite_cell(body, first_line=2)`, P4-1);
  - the flush of the queued pages (51-04's `_dash_nb_flush`) in a `finally`, and the restore of pystata's `grshow` after a failed `-nogr` cell (P4-18);
  - the "no pystata" line; `load_ipython_extension`/`unload_ipython_extension`, refusing IPython below 8 (P4-25).
- **NB-6.**  The first-use notices (N1, N2) and, below the graphs, one message per skipped kind, the do-file note, the program line, with the way back for the mode the user is in, plus the failed-run message.
  - Lines are counted as the notebook numbers them; a line mode says `this line` (P4-1).
  - A failed run names only the skipped lines that ran, read from `$dash__nbskip` (P4-2).
  - On a failed run the graphs drawn so far come before Stata's error and the messages after it (M9, P4-10).

**Test order and commit rule.**  Two commits, `(WP-51 NB-5)` then `(WP-51 NB-6)`.  51-05-01 writes NB-5's failing tests (AttributeError: `dash_magic` has no `load_ipython_extension`); failure saved, no commit.  51-05-02 implements, 51-05-03 adds `dash_magic.py` to the lint paths and commits NB-5.  51-05-04 writes NB-6's failing tests; 51-05-05 implements and commits NB-6.  51-05-06 runs `make test-notebook` and checks the section.

### Section decisions (binding on the executor)

- **D-51-05.a The IPython part is built inside functions.**  `_magics_class()` imports `Magics`, `magics_class`, `line_cell_magic`, `needs_local_scope`, `no_var_expand` from `IPython.core.magic` and returns the class:
  ```python
  @magics_class
  class DashMagics(Magics):
      @no_var_expand
      @needs_local_scope
      @line_cell_magic
      def dash(self, line, cell=None, local_ns=None):
          return _dash(self.shell, line, cell, local_ns)
  ```
  The three decorators compose in any order: each sets an attribute on the function and returns it (IPython 9.7 `magic.py:84-87`, `:191-197`, `:277-289`), and a bound method shows its function's attributes.  Measured 18nov2026 with `/opt/anaconda3/bin/python3 -I`, IPython 9.7, a temporary `IPYTHONDIR`: `find_line_magic("dash")` carried `_ipython_magic_no_var_expand` and `needs_local_scope` both True, and `find_cell_magic("dash")` existed.
- **D-51-05.b Grammar.**  Line form (`cell is None`), on `line.strip()`:
  - `""` or `status` → `_status()`; `on` → `set_switch(True)`; `off` → `set_switch(False)` (exact lower case; no pystata needed);
  - a first token `--switch` (regex `[ \t]*--switch(?:[ \t]+|$)`) → mode `switch-line`, the rest is the command;
  - anything else → mode `line`, the whole line is the command (so a Stata command spelled exactly `on`, `off` or `status` cannot run through `%dash`; F6; 51-08 documents it).
  Cell form: a first token `--switch` → mode `switch-cell`, the rest are pystata's flags; else mode `cell`, the line is the flags.  `--switch` never reaches pystata (its parser refuses unknown flags, `stpymagic.py:36-79`).
- **D-51-05.c Variable expansion (A-51-05.6, accepted).**  What the user types after `%dash` or `%%dash` is never expanded (`@no_var_expand`; `$name` is a Stata global).  In the switch modes, the text pystata would have received from IPython is expanded exactly as IPython would have for `%stata`/`%%stata`, so the switch changes nothing but the rewrite: `_expand(shell, text, local_ns)` = `DollarFormatter().vformat(text, args=[], kwargs=ns)` with `ns = dict(shell.user_ns); ns.update(local_ns or {})`, any exception returning `text` unchanged (`interactiveshell.py:3859-3885`).  The cell body is never expanded (IPython does not expand it either).
- **D-51-05.d The transformer `_dash_cleanup(lines: list[str]) -> list[str]`** (pure: no print, no state change, input list never mutated; the same list object returned when nothing changes):
  - first line matching `%%stata(?=[ \t]|\r?\n|$)`: if its flags hold the token `-nodash` (`[ \t]+-nodash(?=[ \t]|\r?\n|$)`), every such token is removed and the line stays `%%stata` (switch on or off); else, switch on, the line becomes `%%dash --switch` + the original text after `%%stata`; else unchanged;
  - any other first line starting `%%` (`%%time`, `%%dash`, `%%stata?`): unchanged, body included;
  - otherwise each physical line matching `(?P<ind>[ \t]*)%stata(?P<rest>[ \t][^\r\n]*|)(?P<nl>\r?\n?)` is rewritten: a leading `-nodash` token of `rest` is removed (`%stata -nodash cmd` → `%stata cmd`), else, switch on, `%stata` → `%dash --switch`; `%stata?` does not match.
  - Known limit (documented by 51-08): a line inside a Python triple-quoted string that starts with `%stata` is rewritten too.
  `_dash_cleanup._dash_magic_cleanup = True` marks it; it is added once, found by that marker (R1-31).  Measured: a cleanup transformer appended to `ip.input_transformers_cleanup` turned `%%stata -qui\nscatter y x\n` into `get_ipython().run_cell_magic('dash', '--switch -qui', 'scatter y x\n')`.
- **D-51-05.e Line numbers in messages (P4-1).**  Cell modes call `rewrite_cell(body, first_line=2)`: the `%%stata`/`%%dash` line is line 1, so every event's `line`, and every number the rewriter writes after `_dash_skip`, is already the notebook's line number.  No shift is applied afterwards.  Line modes call `rewrite_line(text)` and say `this line` for every kind, whatever number the event carries.
- **D-51-05.f Order of output (M9, P4-10).**  In `_run`:
  - the first-use notice prints before the cell runs;
  - pystata runs (Stata's text streams);
  - in `finally`, `_flush_pages()` shows the queued graphs; on failure the exception is then re-raised, so IPython shows Stata's error next;
  - on success the messages print right after the flush; on failure they are appended to the shell's list `_dash_magic_pending` and printed by a `post_execute` callback, which IPython runs after it has shown the error (`interactiveshell.py:3113-3123`; ipykernel's async path the same, [I] §2.3).
  So a failed cell shows graphs so far, Stata's error, then the messages.  Measured 18nov2026: in a plain `InteractiveShell`, a line printed from a `post_execute` callback came after a cell magic's `SystemError` traceback.  51-07 asserts this order, and the plain-cell order of A-51-04.7, in a real kernel.
- **D-51-05.g A failed run names only the skipped lines that ran (P4-2; A-51-05.2 replaced).**
  - Before the call, `_run` sets Stata's global `dash__nbskip` to `""` through `sfi.Macro.setGlobal`; 51-03's `_dash_skip <n> …` appends `<n>` to it as each skipped line runs (index interface; `0` inside a program body appends nothing, P4-9).
  - After a failure, `_run` reads it with `sfi.Macro.getGlobal("dash__nbskip")` into a set of ints (`_read_skips()`; tokens that are not digits are ignored; an unreadable global gives the empty set).
  - `_ran_events(events, recorded)` keeps every `rewritten` and `program` event and each `skipped-*` event whose line is in `recorded`, and drops `do-file` events (no record says a do-file ran).  `program` events are kept for the failed-cell line only: `skip_messages` prints no program line for a failed run (no record says the definition ran).
  - The failed-cell line (`FAILED`) prints when the run failed and the cell had at least one `rewritten` or `program` event (coordinator ruling, 18nov2026: a cell whose only rewrite is inside a program body still gets it).
  - On success every event is kept: every skip ran, so the global is not read.
- **D-51-05.h Notices (A-51-05.1, accepted).**  `DashSession(switch, n1_shown, n2_shown)` (index interface).  N1 prints on every `%dash on` and every `%dash status` while on (NB-5, setting `n1_shown`), and at the first switch-mode cell or line of a kernel when `n1_shown` is False (the preference's silent start; NB-6).  N2 prints at the first `cell`/`line`-mode use when `n1_shown` and `n2_shown` are both False, then sets `n2_shown`.  So, after a silent start, a first `%%dash` shows N2 and the first `%%stata` then shows N1.
- **D-51-05.i No pystata.**  When `find_cell_magic("stata")` (cell forms) or `find_line_magic("stata")` (line forms) is None at call time, `_run` prints `NO_PYSTATA`, runs nothing and returns None (no notice, no flush).
- **D-51-05.j Loading is idempotent and marker-based.**  `load_ipython_extension(ip)`:
  - first checks IPython's version (P4-25): `import IPython` inside; when `IPython.version_info[0] < 8` it raises `ImportError(IPY_OLD.format(version=IPython.__version__))` before it registers anything;
  - registers the class, removes every cleanup entry carrying `_dash_magic_cleanup` before appending `_dash_cleanup` (one entry even if the module was re-executed), and (NB-6) unregisters the previous `ip._dash_magic_after` callback before registering a new one.
  `unload_ipython_extension(ip)` removes the marked transformers, the callback, the `dash` line and cell entries when they belong to a `DashMagics` instance, the registry entry `DashMagics`, and sets `SESSION.switch = False`; a second call does nothing.  The callback reads the shell's attribute, never a module global (PD-51.6's lesson of f8f6c54).
- **D-51-05.k Messages print under `-qui` and `-nogr` too**: they are dash's, not Stata's, and say what did not run.
- **D-51-05.l `%dash status` (A-51-05.5, accepted).**  It prints N1 while on, the status-off line while off, and always ends with the display line.  `_display_line()` reads `$dash_nbdisplay` with `_global("dash_nbdisplay")` (sfi, imported inside; an unreadable global is taken as empty, so before `stata_setup.config()` status says `embed`): `""`, `"text"`, `"browser"` give the three `DISPLAY` lines; any other value gives `BAD_DISPLAY` (the index's refusal sentence, so the user sees what the next dash command will refuse).
- **D-51-05.m The program line (P4-9).**  51-03 gives one `program` event per `program [define] <name> … end` whose body it rewrote, at the definition's line, and writes skips in the body as `_dash_skip 0 …` with no `skipped-*` event.  Its `detail` is the program's name, followed by ` skips` when the body held a skip (re-read 51-03's `Event` docstring as landed; if its form differs, parse that form and keep this message).  On a successful run `skip_messages` prints one `PROGRAM` line per such event, in event order, adding `PROGRAM_SKIPS` for ` skips`.  A `skipped-*` event with line 0, if one arrives, is ignored.
- **D-51-05.n `grshow` after a failed `-nogr` cell (P4-18).**  pystata restores `-nogr` only after a successful run (stpymagic.py:277-295, no `finally`).  In cell modes `_run` reads `before = sys.modules["pystata.config"].stconfig.get("grshow")` (when that module and key exist) before the call; in `finally`, when the run failed and the value now differs, it calls `sys.modules["pystata.config"].set_graph_show(before)` (public API, no `perm`), inside `try/except Exception`.  Nothing else of pystata's is changed.

## Risk: [yellow] -- the switch sits in IPython's input path for every cell

**Why.**  The cleanup transformer runs on every cell and every completeness check, and the magic stands between the user and pystata's `%%stata`.

**Risk factors.**
1. A transformer that prints, changes state or mis-matches would break typing in every cell, or rewrite a cell that is not Stata.
2. Calling pystata's magic directly bypasses `run_cell_magic`'s expansion and `local_ns` handling.
3. The extension loaded twice (`dash notebook` and the startup file, 51-06) could add a second transformer or callback.
4. Output order on failure depends on IPython's event order.
5. Tests could write the real `~/.ipython` or reuse a shell singleton another test file made (R1-6).

**Mitigation.**
1. `TestTransformer::test_it_is_pure` and `::test_completeness_check_is_unchanged` hold it pure and inert.
2. D-51-05.c and the `needs_local_scope` rule copy `run_cell_magic`'s behaviour; `TestCellForm`/`TestSwitch` pin flags, namespace and expansion.
3. D-51-05.j; `TestLoad`.
4. The order is tested in a real `InteractiveShell` (`TestFlush`, `TestMessagesInCells::test_failure_order`); 51-07 checks it in a real kernel (P4-10).
5. The `shell` fixture comes from 51-02's `notebook_kernel.isolated_shell` (temporary `IPYTHONDIR`, history off, `clear_instance()` before and after); `TestIsolation` asserts nothing under `~/.ipython` is newer than the module's start.

## Dependencies

- **Depends on:** 51-02 (marker `notebook`, `DASH_NOTEBOOK=1` collection, `make test-notebook`, `notebook_kernel.isolated_shell`), 51-03 (`Event`, `rewrite_cell(text, *, first_line=1)`, `rewrite_line`, the `program` event, `_dash_skip <n>`, `DASH_MAGIC_FUNCTIONS`), 51-04 (`_dash_nb_flush` in `sys.modules["_dash_render_export"]`; this section never imports it).  Read `.ultraplan/research/trial-run.md` (M2, M9, M11) first: where it differs from [I], it wins.
- **Blocks:** 51-07 (the e2e notebook runs these magics).
- **Parallel batch 51.2** with 51-06, which edits no `dash_magic.py` and calls only `load_ipython_extension(get_ipython())` and `set_switch(True)`/`set_switch(True, announce=False)`.  Merge order 51-05, 51-06.

## Evidence

pystata's magic (`/Applications/StataNow/utilities/pystata/ipython/stpymagic.py`):

```
103    @needs_local_scope
104    @line_cell_magic
105    def stata(self, line, cell=None, local_ns=None):
186        if cell is None:
187            if not line:
188                raise SyntaxError("Stata command required")
190            _stata.run(line)
193        allowopts = ['-d:', '-f:', '-force', '-doutd:', '-douta:', '-foutd:', '-fouta:', '-ret:', '-eret:', '-sret:', '-qui', '-nogr', '-gw:', '-gh:', '-nocmd']
194        args = _parse_arguments(line, allowopts, '%%stata?')
728    ip = get_ipython()
729    ip.register_magics(PyStataMagic)
```

`-d`/`-f` read `local_ns[...]`, then `self.shell.user_ns[...]` (stpymagic.py:206-213).  An unknown flag raises `SyntaxError('option … not allowed')` (:66-77).  `-nogr` sets `stconfig["grshow"]` False and resets it after a successful run only (:277-295).

IPython 9.7 (`/opt/anaconda3/lib/python3.13/site-packages/IPython/core/`):

```
interactiveshell.py
2492            if getattr(fn, magic.MAGIC_NO_VAR_EXPAND_ATTR, False):
2493                # magic has opted out of var_expand
2494                magic_arg_s = line
2501            if getattr(fn, "needs_local_scope", False):
2502                kwargs['local_ns'] = self.get_local_scope(stack_depth)
2560            if getattr(fn, "needs_local_scope", False):
2561                kwargs['local_ns'] = self.user_ns
2576    def find_line_magic(self, magic_name):
2580        return self.magics_manager.magics['line'].get(magic_name)
inputtransformer2.py
 115 def cell_magic(lines):
 121    magic_name, _, first_line = lines[0][2:].rstrip().partition(' ')
 640        for transform in self.cleanup_transforms + self.line_transforms:
 693            for transform in self.cleanup_transforms:
 694                if not getattr(transform, 'has_side_effects', False):
```

Measured 18nov2026 (scratch script, `/opt/anaconda3/bin/python3 -I`, temporary `IPYTHONDIR`): `%dash display $x {x}` reached the magic as typed while `%stata display $x {x}` reached the fake `stata` as `display PY PY`; `%%dash --switch -qui $x` reached the magic unexpanded; `check_complete("%%stata\nscatter y x\n")` is `('incomplete', 0)` with or without a cleanup entry; a `post_execute` print followed a `SystemError` traceback.

- [I] §1.2: on an error pystata raises `SystemError(<Stata's last output>)`; `-nogr`/`-gw` are not restored (no `finally`).  [I] §2.1: cleanup transformers see the raw `%%stata` line; `check_complete` runs them unless `has_side_effects`.  [I] §2.3: `post_execute` fires in a `finally` after the cell.
- PD-51.6: 51-04's `_dash_nb_flush()` shows the last unnamed graph and every build page and empties the queue; a no-op when empty.
- Makefile 187 `LINT_PATHS = dash_render.py dash_setup_lib.py test scripts`; test/test_repo_hygiene.py:169-170 pins it by regex and :180-181 (`test_ruff_findings_are_zero_or_skip`) lists the same paths for ruff.

### Tests that pin today's behaviour (flip, never delete)

- test/test_repo_hygiene.py:169 (the `LINT_PATHS` regex) and :180 (ruff's path list): moved to add `dash_magic.py` (R1-21, R10).
- 51-03's `test/test_dash_magic_rewrite.py::TestStdlibOnly` must keep passing (module-level imports stay stdlib).

## User stories

- **US-51-05.1** As a Stata user in a notebook, I want to turn dash on once with `%dash on`, so that every later `%%stata` cell draws its twoway graphs with dash.
- **US-51-05.2** As a Stata user, I want `%%dash` for one cell and `%dash scatter y x` for one line, so that I need not turn anything on.
- **US-51-05.3** As a Stata user with dash on, I want `%%stata -nodash` to run one cell through Stata's twoway, so that I can export a picture.
- **US-51-05.4** As a Python-savvy Stata user, I want `%%dash` and a switched `%%stata` to take every `%%stata` flag (`-d df`, `-qui`, `-gw 6in`) unchanged, so that my cells keep working.
- **US-51-05.5** As a Stata user, I want a short note under the graphs naming each line dash skipped, by the number the notebook shows, and how to have Stata draw the cell, so that I am not left with a missing file.
- **US-51-05.6** As a Stata user, I want one notice the first time dash is used, so that I know what changes and that graphs carry their data.
- **US-51-05.7** As a Stata user whose cell stopped with an error, I want the notes to name only the lines that ran, so that they do not send me after lines Stata never reached.
- **US-51-05.8** As a Stata user, I want `%dash status` to say how graphs are shown, so that I know what `$dash_nbdisplay` is doing.

## Business requirements

- **BR-51-05.1** With the extension loaded and the switch off, `%%stata` and `%stata` behave as pystata's own, apart from removing `-nodash`.
- **BR-51-05.2** With the switch on, a `%%stata` cell or `%stata` line runs exactly as before except that its twoway commands are drawn by dash and its graph export, combine, save and display are skipped.
- **BR-51-05.3** Only pystata's public `%%stata`/`%stata` magic and `set_graph_show` are called; no pystata internal is changed (PRD §6).
- **BR-51-05.4** Without pystata set up, the magics print the "no pystata" line and run nothing.
- **BR-51-05.5** Every message and notice is the index's exact text; skip messages appear below the cell's graphs, one per kind, in the index's order, with the notebook's line numbers (`this line` in a line mode) and the way back for the mode; on a failed cell they appear after Stata's error and name only the skipped lines that ran.
- **BR-51-05.6** Typing in a cell is unaffected: the switch never prints, never changes state and never changes whether a cell is complete.
- **BR-51-05.7** In a kernel with IPython below 8 the extension refuses with the index's line and registers nothing.
- **BR-51-05.8** After a failed `%%dash -nogr` or switched `%%stata -nogr` cell, later graphs show as before the cell.

## Technical requirements

- **TR-51-05.1 State** (index interface):
  ```python
  @dataclass
  class DashSession:
      switch: bool = False
      n1_shown: bool = False       # N1 has been shown
      n2_shown: bool = False       # NB-6
  SESSION = DashSession()
  ```
- **TR-51-05.2 Text constants** (index "Exact user-visible text"; tests pin them literally):
  ```python
  N1 = ("dash: from here on, twoway graphs in %%stata cells are drawn by dash.\n"
        "      graph export, combine, save and display cannot use a graph dash\n"
        "      draws, so in these cells they are skipped, with a note below the\n"
        "      graphs.  Each graph carries the data it plots into the notebook.\n"
        "      Run a cell as %%stata -nodash to have Stata draw it; %dash off\n"
        "      turns dash off.  A notebook you did not run yourself shows its\n"
        "      graphs once you trust it.")
  N2 = ("dash: twoway graphs in %%dash cells and %dash lines are drawn by dash.\n"
        "      graph export, combine, save and display cannot use a graph dash\n"
        "      draws, so there they are skipped, with a note below the graphs.\n"
        "      Each graph carries the data it plots into the notebook.  Use\n"
        "      %%stata or %stata to have Stata draw them.  A notebook you did\n"
        "      not run yourself shows its graphs once you trust it.")
  OFF = "dash: off; %%stata cells are drawn by Stata again."
  STATUS_OFF = "dash: the switch is off; %%dash cells and %dash lines are drawn by dash."
  DISPLAY = {"": "dash: graphs are shown in the notebook (global dash_nbdisplay: embed).",
             "text": "dash: graphs are shown as a line of text (global dash_nbdisplay: text).",
             "browser": "dash: graphs are shown in a browser window (global dash_nbdisplay: browser)."}
  BAD_DISPLAY = 'dash: global dash_nbdisplay must be empty, text or browser, not "{value}".'
  NO_PYSTATA = "dash: run stata_setup.config() first; %%dash runs its cell through pystata's %%stata."
  IPY_OLD = "dash notebook needs IPython 8 or later; this kernel has {version}."
  WAY = {"switch-cell": "run the cell as %%stata -nodash, or turn dash off with %dash off",
         "switch-line": "run the line as %stata -nodash, or turn dash off with %dash off",
         "cell": "run the cell as %%stata",
         "line": "run the line with %stata"}
  # NB-6:
  SKIP = {
   "skipped-export": "dash: graph export on {lines} was skipped: it cannot export a graph dash draws.  Save a dash graph with the save button on its toolbar.  To have Stata's twoway draw this cell's graphs, so that graph export writes a file, {way}.",
   "skipped-combine": "dash: graph combine on {lines} was skipped: it cannot combine graphs dash draws.  To put several dash graphs on one page, give each a name() and run dash build.  To have Stata's twoway draw this cell's graphs, so that graph combine draws them, {way}.",
   "skipped-save": "dash: graph save on {lines} was skipped: a graph dash draws is not in Stata's graph memory.  dash saves a page with saving(file.html).  To have Stata's twoway draw this cell's graphs, so that graph save writes a .gph file, {way}.",
   "skipped-display": "dash: graph display on {lines} was skipped: a graph dash draws is not in Stata's graph memory; a named dash graph is drawn by dash build.  To have Stata's twoway draw this cell's graphs, so that graph display shows them, {way}.",
   "do-file": "dash: {lines} runs a do-file; only this cell's text is rewritten, so the do-file's graphs are drawn by Stata, and its graph export, combine, save and display run."}
  DOFILES = "dash: {lines} run do-files; only this cell's text is rewritten, so their graphs are drawn by Stata, and their graph export, combine, save and display run."
  PROGRAM = "dash: program {name}, defined on line {line}, draws its twoway graphs with dash wherever it runs."
  PROGRAM_SKIPS = "  Its graph export, combine, save and display are skipped."
  FAILED = "dash: this cell stopped with an error.  If dash refused a command it was given in place of twoway, {way} to have Stata's twoway draw it."
  ```
- **TR-51-05.3 Functions** (NB-5), each in `DASH_MAGIC_FUNCTIONS` (keys as the AST walk names them):
  - `set_switch(on: bool, *, announce: bool = True) -> None` -- `SESSION.switch = bool(on)`; with `announce`: on → `print(N1)` and `SESSION.n1_shown = True`; off → `print(OFF)`.
  - `_global(name: str) -> str` -- `sfi.Macro.getGlobal(name)` with `sfi` imported inside (`sys.modules.get("sfi")`, else `import sfi`); `""` on any exception.  `_set_global(name: str, value: str) -> None` -- the same for `setGlobal`, ignoring exceptions.
  - `_display_line() -> str` (D-51-05.l).
  - `_status() -> None` -- on: `print(N1)`, `n1_shown = True`; off: `print(STATUS_OFF)`; then `print(_display_line())`.
  - `_expand(shell, text: str, local_ns) -> str` (D-51-05.c; imports `DollarFormatter` from `IPython.utils.text` inside).
  - `_flush_pages() -> BaseException | None` -- `mod = sys.modules.get("_dash_render_export")`; `fn = getattr(mod, "_dash_nb_flush", None)`; calls it when callable; returns an `Exception` it raised (caught), else None.  Resolved at call time, never bound (PD-51.6).
  - `_dash_cleanup(lines)` (D-51-05.d).
  - `_magics_class() -> type` and `_magics_class.<locals>.DashMagics.dash` (D-51-05.a).
  - `_dash(shell, line: str, cell: str | None, local_ns) -> object` (D-51-05.b).
  - `_run(shell, mode: str, flags: str | None, text: str, local_ns) -> object` -- `flags is None` means a line form.  Finds pystata's magic (D-51-05.i); rewrites with `rewrite_cell(text, first_line=2)` (cell modes, P4-1) or `rewrite_line(text)` (line modes); in cell modes records `grshow` (D-51-05.n); calls `fn(flags, new_text, local_ns=local_ns)` / `fn(new_text, local_ns=local_ns)`, passing `local_ns` only when `getattr(fn, "needs_local_scope", False)`; returns its result; on any `BaseException` sets `failed = True` and re-raises; in `finally` restores `grshow` when failed and changed, calls `_flush_pages()` and, on success, re-raises a flush exception after the messages (NB-6) have printed.
  - `load_ipython_extension(ip) -> None`, `unload_ipython_extension(ip) -> None` (D-51-05.j, the P4-25 check first).
  `import sys` joins the module-level imports (stdlib); `IPython`, `sfi` and `pystata` are imported or looked up only inside functions.
- **TR-51-05.4 Functions** (NB-6):
  - `skip_messages(events, mode: str, failed: bool) -> list[str]` -- pure.  `ValueError("unknown mode ...")` for a mode not in `WAY`.  `phrase(lines)` is `"this line"` in modes `line` and `switch-line`, else `_lines_phrase(lines)`.  In order:
    - for each kind in `("skipped-export", "skipped-combine", "skipped-save", "skipped-display")` with events of line > 0: `SKIP[kind].format(lines=phrase(<their lines>), way=WAY[mode])`;
    - do-file events: `SKIP["do-file"]` when there is one distinct line or the mode is a line mode, else `DOFILES`, with `lines=phrase(...)`;
    - when not `failed`, each `program` event, in event order: `PROGRAM.format(name=<name>, line=<event line>)`, plus `PROGRAM_SKIPS` when its detail ends ` skips` (D-51-05.m);
    - when `failed` and any event is `rewritten` or `program`: `FAILED.format(way=WAY[mode])` (D-51-05.g).
  - `_lines_phrase(lines) -> str` -- sorted, de-duplicated: `line 3`; `lines 3 and 7`; `lines 3, 7 and 9`.
  - `_read_skips() -> set[int]` and `_ran_events(events, recorded: set[int]) -> tuple` (D-51-05.g).
  - `_first_use_notice(mode: str) -> str | None` (D-51-05.h; sets the flag it uses).
  - `_after_cell_for(shell)` returning `_after_cell()` (marked `_dash_magic_after = True`): prints and clears `shell._dash_magic_pending`.
  - `_run` gains: the notice before the call; `_set_global("dash__nbskip", "")` just before the call (P4-2); in `finally`, `events = result.events` when the run succeeded, else `_ran_events(result.events, _read_skips())`; `msgs = skip_messages(events, mode, failed)`, printed when not failed, else appended to `shell._dash_magic_pending` (printed at once when the shell has no such list).
  - `load_ipython_extension` gains the callback registration and `ip._dash_magic_pending = []` when absent; `unload` removes both.
- **TR-51-05.5 Maps.**  `DASH_MAGIC_FUNCTIONS` gains one entry per function of TR-51-05.3/4, each naming its `test/test_dash_magic_ipython.py::Class::test`.
- **TR-51-05.6 Test file** `test/test_dash_magic_ipython.py`, a module-level line `pytestmark = pytest.mark.notebook` right after the imports (PD-51.9; 51-02's collection rule reads that line, as conftest's `_BATCH_MARK` reads `pytestmark = pytest.mark.batch`).  Fixtures:
  - module-scoped `shell`: `with notebook_kernel.isolated_shell(str(tmp_path_factory.mktemp("ipy"))) as sh: yield sh` (51-02, R1-6: temporary `IPYTHONDIR`, history off, `InteractiveShell.clear_instance()` before and after; re-read 51-02's helper as landed and call it as written).  Output read from `capsys.readouterr().out` with ANSI escapes removed (`re.sub(r"\x1b\[[0-9;]*m", "", out)`; the plain shell prints tracebacks to stdout).
  - function-scoped `nb`: resets `SESSION`; installs with `monkeypatch.setitem` a fake `sfi` module (`Macro.getGlobal`/`setGlobal` on a dict, so `dash__nbskip` and `dash_nbdisplay` can be set and read); registers a fake `stata` magic class, `@needs_local_scope @line_cell_magic`, that appends `(line, cell, local_ns, <the dash__nbskip value at call time>)` to a log, prints `STATA-TEXT`, and, when the log's `fail` flag is set, first writes the log's `ran_skips` string into the fake global and sets a fake `pystata.config.stconfig["grshow"] = False` when the flags hold `-nogr`, then raises `SystemError("variable nosuch not found\nr(111);")`; sets `sys.modules["_dash_render_export"]` to a module whose `_dash_nb_flush` prints `FLUSH` and counts; installs a fake `pystata.config` (`stconfig = {"grshow": True}`, `set_graph_show(v)` recording and setting); `load_ipython_extension(shell)`; teardown `unload_ipython_extension(shell)` and pops the fake `stata` entries.
  - Cells run with `shell.run_cell(text)`.  Never `~/.ipython`.
- **TR-51-05.7 Lint (R1-21).**  Makefile 187: `LINT_PATHS = dash_render.py dash_setup_lib.py dash_magic.py test scripts`.  test/test_repo_hygiene.py:169 becomes `assert re.search(r"^LINT_PATHS = dash_render\.py dash_setup_lib\.py dash_magic\.py " r"test scripts$", mk, re.M)` with `# old -> new: dash_magic.py joins the lint paths (WP-51 NB-5)`, and :180's ruff list gains `"dash_magic.py"` after `"dash_setup_lib.py"` with the same comment.
- **TR-51-05.8 CHANGELOG** under `### New in WP-51`:
  - `- %%dash, %dash and %dash on|off|status: draw one cell, one line, or every later %%stata cell's twoway graphs with dash, and show them in the notebook; %%stata -nodash runs one cell through Stata's twoway; %%stata's flags work unchanged (WP-51, NB-5).`
  - `- Notebook notices and notes: a notice the first time dash is used in a kernel, and below the graphs a note naming each line, as the notebook numbers it, whose graph export, combine, save or display was skipped, that runs a do-file, or that defines a program dash draws, with the way back to Stata's twoway (WP-51, NB-6).`

## Boundaries

- 51-03's rewriter functions are not edited; a rewriter defect found here is reported, not fixed in this section.
- No dash.ado, dash_render.py, dash_setup*, `_dash_skip.ado`, help or README edit (51-03, 51-04, 51-06, 51-08).  `_dash_nb_flush` is called, never imported or defined here.  The Makefile's `LINT_PATHS` line is the only Makefile line this section edits.
- No Stata, pystata or Jupyter server is run (the e2e is 51-07's); no file outside the temporary `IPYTHONDIR`.
- pystata internals are not patched (BR-51-05.3); the PD-51.5 fallback (wrapping the registry entry) is used only if 51-01's trial run reported M11 failed, by an index amendment first.

## Stata truth

None.  NB-5 and NB-6 run no Stata: the magics are tested with a fake `stata` magic and a fake `sfi` in a real `InteractiveShell` (T-2); 51-07 runs them under pystata.  No block is added to `test/test_wp51_truth.cscript`.

## TDD test stubs

NB-5 first (fail at the base with `AttributeError: module 'dash_magic' has no attribute 'load_ipython_extension'`), all in `test/test_dash_magic_ipython.py`:
- `TestTheMagic::test_the_decorators` -- the line and cell `dash` entries are one function, with `_ipython_magic_no_var_expand` and `needs_local_scope` True.
- `TestCellForm::test_flags_and_namespace_pass_through` -- `%%dash -qui -gw 6in\nscatter mpg weight\n` logs `("-qui -gw 6in", "dash scatter mpg weight\n", ns, …)` with `ns is shell.user_ns`.
- `TestCellForm::test_the_flag_line_is_not_expanded` -- `user_ns["x"] = "PY"`; `%%dash -d $x\n…` logs flags `-d $x`.
- `TestCellForm::test_the_body_is_numbered_from_line_2` (P4-1) -- `%%dash\nscatter mpg weight\ngraph export x.png\n` logs the body `dash scatter mpg weight\n_dash_skip 3 graph export x.png\n` (51-03's skip row form with the notebook's line number).
- `TestCellForm::test_a_failed_nogr_cell_restores_grshow` (P4-18) -- `fail` set: `%%dash -nogr\nscatter mpg weight\n` → after the cell `stconfig["grshow"] is True` and `set_graph_show` was called once with True; the same cell without `fail` (the fake leaves grshow True, as pystata restores it) → no call.
- `TestLineForm::test_one_command_is_rewritten` -- `%dash scatter mpg weight` logs `("dash scatter mpg weight", None, …)`.
- `TestLineForm::test_globals_are_not_expanded` -- `%dash display "$x {x}"` logs `display "$x {x}"`.
- `TestSwitch::test_replies` -- rows (fake global `dash_nbdisplay` ""): `%dash on` → `N1 + "\n"`, switch True; `%dash status` (on) → `N1 + "\n" + DISPLAY[""] + "\n"`; `%dash off` → `OFF`; `%dash status` (off) → `STATUS_OFF + "\n" + DISPLAY[""] + "\n"`; `%dash` alone (off) → the same.
- `TestSwitch::test_status_names_the_display_mode` (A-51-05.5) -- rows of the global: `""`, `"text"`, `"browser"` → the three `DISPLAY` lines; `"Text"` → `dash: global dash_nbdisplay must be empty, text or browser, not "Text".`; `sys.modules["sfi"] = None` (no Stata yet) → `DISPLAY[""]`.
- `TestSwitch::test_stata_cells_and_lines_go_through_dash_when_on` -- after `%dash on`: `%%stata -qui\ntwoway scatter mpg weight\n` logs `("-qui", "dash scatter mpg weight\n", user_ns, …)`; `%stata scatter mpg weight` logs `("dash scatter mpg weight", None, …)`; no logged line holds `--switch`.
- `TestSwitch::test_switch_modes_expand_as_pystata_does` -- on, `x = "PY"`: `%stata display "$x"` logs `display "PY"`; `%%stata -d $x\n…` logs flags `-d PY`.
- `TestSwitch::test_nodash_runs_plain` -- for switch on and off: `%%stata -nodash -qui\ntwoway scatter mpg weight\n` logs `("-qui", "twoway scatter mpg weight\n", …)`; `%stata -nodash tw scatter mpg weight` logs `("tw scatter mpg weight", None, …)`.
- `TestSwitch::test_off_leaves_stata_alone` -- off: `%%stata\ntwoway scatter mpg weight\n` logs the body unchanged.
- `TestSetSwitch::test_announce_and_silent` -- `set_switch(True)` prints N1 and sets `n1_shown`; `set_switch(False)` prints OFF; `set_switch(True, announce=False)` prints nothing and leaves `n1_shown`.
- `TestTransformer::test_rows` -- direct calls over rows `(switch, lines, expected)`: `%%stata` on → `%%dash --switch`; `%%stata -qui` on → `%%dash --switch -qui`; `%%stata?` unchanged; `%%time\n%stata x\n` unchanged; `%%stata -nodash -qui` (on and off) → `%%stata -qui`; `for i in range(2):\n    %stata display 1\n` on → `    %dash --switch display 1`; `%stata?` unchanged; `%%dash --switch -qui` unchanged.
- `TestTransformer::test_it_is_pure` -- no output, `dataclasses.asdict(SESSION)` unchanged, the input list unchanged, two calls equal, an untouched input returned as the same object.
- `TestTransformer::test_completeness_check_is_unchanged` -- switch on: `shell.input_transformer_manager.check_complete(c)` equals its value with the transformer removed, for `"%%stata\nscatter y x\n"`, `"%%stata\nscatter y x\n\n"`, `"x = 1\n"`, `"%stata scatter y x\n"`.
- `TestNoPystata::test_both_forms_say_so_and_run_nothing` -- fake `stata` popped: `%%dash\nscatter mpg weight\n` and `%dash scatter mpg weight` each print `NO_PYSTATA + "\n"`, log nothing, flush nothing; `%dash on`/`off` still reply.
- `TestFlush::test_pages_are_flushed_after_the_run` -- cell and line forms: `STATA-TEXT` before `FLUSH`, one flush per magic; with `fail` set, `FLUSH` before `variable nosuch not found`.
- `TestFlush::test_no_renderer_module_is_fine` -- `_dash_render_export` absent: the cell runs, no error.
- `TestLoad::test_loading_twice_adds_one_transformer` and `::test_unload_removes_everything` (no `dash` magic, no marked transformer, switch False; a second unload is a no-op).
- `TestLoad::test_ipython_below_8_is_refused` (P4-25) -- after `unload_ipython_extension(shell)`, `monkeypatch.setattr(IPython, "version_info", (7, 34, 0, ""))` and `(IPython, "__version__", "7.34.0")`: `load_ipython_extension(shell)` raises `ImportError` whose text is exactly `dash notebook needs IPython 8 or later; this kernel has 7.34.0.`; afterwards `shell.find_line_magic("dash")` and `find_cell_magic("dash")` are None and no cleanup entry carries `_dash_magic_cleanup`.
- `TestIsolation::test_nothing_under_the_home_ipython` (R1-6; last in the file) -- no file under `~/.ipython` (when that folder exists) has an mtime later than the module's import time.

NB-6 next (fail on NB-5's tree: `AttributeError: … 'skip_messages'`):
- `TestSkipMessages::test_each_kind_once` -- the four skip texts and the one-do-file text, literal, for `lines 2 and 5` in mode `cell`.
- `::test_each_way` -- the export message, literal, in each of the four modes; in `line` and `switch-line` it says `on this line`.
- `::test_lines_phrase` -- `[3]`, `[7, 3]`, `[9, 3, 7, 3]` → `line 3`, `lines 3 and 7`, `lines 3, 7 and 9`.
- `::test_do_file_forms` (A-51-05.4) -- one do-file on line 4 (cell) → `dash: line 4 runs a do-file; …`; lines 4 and 6 → `dash: lines 4 and 6 run do-files; only this cell's text is rewritten, so their graphs are drawn by Stata, and their graph export, combine, save and display run.`; line mode → `dash: this line runs a do-file; …`.
- `::test_program_lines` (P4-9) -- a `program` event on line 2 with detail `myg` → `dash: program myg, defined on line 2, draws its twoway graphs with dash wherever it runs.`; with detail `myg skips` → the same plus `  Its graph export, combine, save and display are skipped.`; a `skipped-export` event with line 0 adds no message.
- `::test_order_and_failure` -- events of every kind plus `rewritten`: not failed, the list is export, combine, save, display, do-file, program, with no FAILED; failed, it ends with FAILED and holds no program line.  Rows for the trigger: failed with only a `program` event → `[FAILED]`; failed with only skip and do-file events → no FAILED.
- `::test_unknown_mode` -- `ValueError`.
- `TestRanEvents::test_rows` (P4-2) -- `_ran_events` keeps `rewritten` and `program` events and the skips whose line is recorded, drops do-file events; `_read_skips` over fake globals `""`, `" 3"`, `" 3 5 x 5"` → `set()`, `{3}`, `{3, 5}`.
- `TestMessagesInCells::test_success_order` -- `%%dash\nscatter mpg weight\ngraph export x.png\n`: `STATA-TEXT`, `FLUSH`, then the export message naming `line 3` with `run the cell as %%stata`.
- `::test_the_skip_global_is_cleared_before_the_run` (P4-2) -- the fake global preset to `" 9"`: the log's call-time value is `""`.
- `::test_failure_order` -- `fail` set, `ran_skips = " 3"`, same cell: `FLUSH`, `variable nosuch not found`, the export message, then FAILED.
- `::test_failure_names_only_recorded_lines` (P4-2) -- `%%dash\nscatter mpg weight\ngraph export x.png\nnosuch\ngraph combine a b\n`, `fail` set, `ran_skips = " 3"`: the export message names `line 3`; no combine message; FAILED; with `ran_skips = ""`: no skip message, FAILED only.
- `::test_each_mode_names_its_way_back` -- rows: `%%dash` cell (`line 3`, `run the cell as %%stata`); `%dash graph export x.png` (`this line`, `run the line with %stata`); switched `%%stata` cell (`line 3`, switch-cell way); switched `%stata graph export x.png` (`this line`, switch-line way).
- `::test_quiet_and_nogr_still_print` -- `%%dash -qui` and `%%dash -nogr` cells with a `graph export` line print the message.
- `::test_a_do_file_line_is_noted` -- `%%dash\ndo x.do\n` prints the do-file message naming `line 2`.
- `::test_a_program_is_noted_once` (P4-9) -- `%%dash\nprogram define myg\n  twoway scatter mpg weight\n  graph export x.png\nend\nmyg\n`: the logged body holds `_dash_skip 0 graph export x.png`; the output holds the program line for `myg` on `line 2` with `PROGRAM_SKIPS`, and no `graph export on line` message.
- `::test_a_failed_program_cell_gets_the_failure_line` -- `fail` set, the same cell (its only rewrite is inside the program body): after the error the output holds FAILED with `run the cell as %%stata`, and no program line.
- `TestNotices::test_first_use_rows` -- fresh SESSION per row: off, `%%dash` twice → N2 once; off, `%dash scatter mpg weight` → N2; `%dash on` then `%%dash` → no N2; silent `set_switch(True, announce=False)` then `%%stata` twice → N1 once; silent on, `%%dash` → N2, then `%%stata` → N1; `%dash status` while on twice → N1 twice.
- `::test_the_notice_comes_before_the_cell_output` -- N2's index < `STATA-TEXT`'s.
- `TestLoad::test_loading_twice_registers_one_callback` -- one `post_execute` callback carrying `_dash_magic_after`; unload removes it.
- `test/test_function_test_map.py::test_every_dash_magic_function_names_its_test` (51-03's) fails until the new entries exist.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| magic, grammar, flags, namespace, expansion, body numbering | pytest T-2 in a real `InteractiveShell`, fake `stata` | -- | make test-notebook; CI `notebook and not notebook_e2e` |
| switch, status display line, transformer, purity, completeness | pytest `TestSwitch`, `TestTransformer` | fake `sfi` | make test-notebook; CI |
| flush, output order, failure, grshow restore | pytest `TestFlush`, `TestMessagesInCells`, `TestCellForm` | fake `_dash_render_export`, fake `pystata.config` | make test-notebook; CI |
| every message and notice, literal; failed-run lines | pytest `TestSkipMessages`, `TestRanEvents`, `TestNotices`, `TestSwitch::test_replies` | fake `sfi` | make test-notebook; CI |
| IPython below 8 refused | pytest `TestLoad::test_ipython_below_8_is_refused` | monkeypatched version | make test-notebook; CI |
| nothing written under `~/.ipython` | pytest `TestIsolation` | -- | make test-notebook; CI |
| stdlib-only module level | 51-03's `TestStdlibOnly` (unmarked) | -- | make test, test-dev, CI |
| every function mapped | `test_every_dash_magic_function_names_its_test` | -- | make test |
| dash_magic.py linted | test_repo_hygiene.py (`LINT_PATHS`, ruff list); `make lint` | -- | make test |
| real kernel and pystata, both error orders | 51-07 | e2e notebook | make test-notebook (`notebook_e2e`) |

Acceptance criteria:
- **AC-51-05.1** With the switch on, a `%%stata` cell and a `%stata` line reach pystata rewritten, flags and namespace unchanged, `--switch` never seen; `-nodash` always runs plain.
- **AC-51-05.2** The transformer prints nothing, changes no state, and leaves `check_complete` unchanged.
- **AC-51-05.3** Every string printed equals the index's text; line numbers are the notebook's (`this line` in line modes); skip messages follow the graphs on success and Stata's error on failure, naming only recorded lines.
- **AC-51-05.4** Loading twice leaves one transformer and one callback; unloading leaves none; IPython below 8 leaves none.
- **AC-51-05.5** A failed `-nogr` cell leaves `grshow` as it found it.

## Tasks

**Commit boundary.**  NB-5: 51-05-01 (no commit), 51-05-02 (no commit), 51-05-03 (commit `Add the %dash and %%dash magics and the notebook switch (WP-51 NB-5)`).  NB-6: 51-05-04 (no commit), 51-05-05 (commit `Print dash's notebook notices and skip notes below the graphs (WP-51 NB-6)`).  51-05-06 checks.

`$NBPY` below is `/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python` (the venv is not in a worktree).

```xml
<task type="auto" id="51-05-01">
  <name>Write NB-5 failing magic tests</name>
  <files>test/test_dash_magic_ipython.py</files>
  <action><![CDATA[Read .ultraplan/research/trial-run.md (M2, M9, M11) and 51-02's test/notebook_kernel.py (isolated_shell) and 51-03's dash_magic.py (Event, rewrite_cell's first_line, the program event's detail, the _dash_skip row form) as landed. Create test/test_dash_magic_ipython.py with `pytestmark = pytest.mark.notebook`, the fixtures of TR-51-05.6 and every NB-5 test of "TDD test stubs" (TestIsolation last), with the strings of TR-51-05.2 copied literally into the test file (not imported from dash_magic). Run it on the tree 51.1 left; save the output to <scratch>/51-05-01-failure.txt. No commit.]]></action>
  <verify><![CDATA[cd $WT && DASH_NOTEBOOK=1 $NBPY -m pytest test/test_dash_magic_ipython.py -q -n0 -> every test but TestIsolation fails or errors with "AttributeError: module 'dash_magic' has no attribute 'load_ipython_extension'"; TestIsolation passes; the failure file exists]]></verify>
  <done>NB-5's tests fail on the unmodified tree and are saved.</done>
</task>

<task type="auto" id="51-05-02">
  <name>Build the magic, switch and transformer</name>
  <files>dash_magic.py, test/function_test_map.py</files>
  <action><![CDATA[Before editing, run `node .gitnexus/run.cjs impact "rewrite_cell" --direction upstream --repo .` and record callers and risk (an UNKNOWN is confirmed by text search). Add to dash_magic.py, below 51-03's rewriter: `import sys` at module level; DashSession with switch and n1_shown and SESSION (TR-51-05.1, without n2_shown); N1, OFF, STATUS_OFF, DISPLAY, BAD_DISPLAY, NO_PYSTATA, IPY_OLD, WAY (TR-51-05.2); set_switch, _global, _set_global, _display_line, _status, _expand, _flush_pages, _dash_cleanup (+ its marker), _magics_class, _dash, _run (rewrite_cell(text, first_line=2) for cell modes, the grshow record and restore of D-51-05.n; no notice, no messages yet), load_ipython_extension (the IPython 8 check first, P4-25) and unload_ipython_extension (TR-51-05.3, D-51-05.a-d, i, j, l, n). Add a DASH_MAGIC_FUNCTIONS entry for each function, including "_magics_class.<locals>.DashMagics.dash".]]></action>
  <verify><![CDATA[cd $WT && DASH_NOTEBOOK=1 $NBPY -m pytest test/test_dash_magic_ipython.py -q -n0 -> all NB-5 tests pass; /opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_function_test_map.py -q -n0 -> pass]]></verify>
  <done>The magics, switch, status line and transformer work in a real InteractiveShell with a fake pystata, and an old IPython is refused.</done>
</task>

<task type="auto" id="51-05-03">
  <name>Lint the module; record and commit NB-5</name>
  <files>Makefile, test/test_repo_hygiene.py, CHANGELOG.md</files>
  <action><![CDATA[Add dash_magic.py to LINT_PATHS and move test_repo_hygiene.py's two pins (TR-51-05.7, R1-21, R10). Run `make lint PYTHON=the development interpreter` if ruff is installed (else say so) and fix any finding in dash_magic.py's IPython part only (a finding in 51-03's rewriter is reported, not fixed). Add NB-5's CHANGELOG line (TR-51-05.8). Run test_dash_magic_ipython.py, test_dash_magic_rewrite.py (both interpreters: /opt/anaconda3/bin/python3 and the development interpreter), test_function_test_map.py, test_repo_hygiene.py. Then `git -C $WT pull --ff-only . main`; `node .gitnexus/run.cjs detect-changes --scope all --repo .` (rerun if partial or truncated; name HIGH, CRITICAL or UNKNOWN in the hand-back); commit with the body lines `Regression: test/test_dash_magic_ipython.py::TestSwitch::test_stata_cells_and_lines_go_through_dash_when_on -- failed at <base sha> with AttributeError: module 'dash_magic' has no attribute 'load_ipython_extension'` and `Flipped: test/test_repo_hygiene.py::test_make_lint_target_exists and ::test_ruff_findings_are_zero_or_skip -- dash_magic.py joins the lint paths`; grep the message for claude|anthropic before and after.]]></action>
  <verify><![CDATA[DASH_NOTEBOOK=1 $NBPY -m pytest test/test_dash_magic_ipython.py -q -n0 and /opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_function_test_map.py test/test_repo_hygiene.py -q -n0 -> pass; subject ends "(WP-51 NB-5)"; grep -ci 'claude\|anthropic' on the message -> 0]]></verify>
  <done>NB-5 is committed, with dash_magic.py in the lint paths.</done>
</task>

<task type="auto" id="51-05-04">
  <name>Write NB-6 failing message tests</name>
  <files>test/test_dash_magic_ipython.py</files>
  <action><![CDATA[Add every NB-6 test of "TDD test stubs" (TestSkipMessages, TestRanEvents, TestMessagesInCells, TestNotices, TestLoad::test_loading_twice_registers_one_callback), with the SKIP, DOFILES, PROGRAM, PROGRAM_SKIPS, FAILED and N2 texts copied literally from TR-51-05.2, and the program event built in 51-03's detail form as landed. Keep TestIsolation last. Run on NB-5's tree; save to <scratch>/51-05-04-failure.txt. No commit.]]></action>
  <verify><![CDATA[cd $WT && DASH_NOTEBOOK=1 $NBPY -m pytest test/test_dash_magic_ipython.py -q -n0 -k "SkipMessages or RanEvents or MessagesInCells or Notices or registers_one_callback" -> all fail (AttributeError: skip_messages or _ran_events, or the message missing from the output); NB-5's tests still pass]]></verify>
  <done>NB-6's tests fail before the messages exist and are saved.</done>
</task>

<task type="auto" id="51-05-05">
  <name>Print notices and notes; commit</name>
  <files>dash_magic.py, test/function_test_map.py, CHANGELOG.md</files>
  <action><![CDATA[Add n2_shown to DashSession; N2, SKIP, DOFILES, PROGRAM, PROGRAM_SKIPS, FAILED; skip_messages, _lines_phrase, _read_skips, _ran_events, _first_use_notice, _after_cell_for; in _run the notice before the call, `_set_global("dash__nbskip", "")` just before it, and in finally the success-or-failure event rule of D-51-05.g, skip_messages and the print-or-defer rule (D-51-05.e-h, m; TR-51-05.4); the callback and pending list in load/unload (D-51-05.j). Map entries for each new function, "_after_cell_for.<locals>._after_cell" included. NB-6's CHANGELOG line. Run test_dash_magic_ipython.py, test_dash_magic_rewrite.py, test_function_test_map.py; then the pull, detect-changes and message grep of 51-05-03; commit with `Regression: test/test_dash_magic_ipython.py::TestMessagesInCells::test_failure_names_only_recorded_lines -- failed at <NB-5 sha> with <text>`.]]></action>
  <verify><![CDATA[cd $WT && DASH_NOTEBOOK=1 $NBPY -m pytest test/test_dash_magic_ipython.py -q -n0 -> all pass; /opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_function_test_map.py -q -n0 -> pass; subject ends "(WP-51 NB-6)"; grep count 0]]></verify>
  <done>Notices and skip notes print in the index's words, numbers and order, a failed cell names only the lines that ran, and NB-6 is committed.</done>
</task>

<task type="auto" id="51-05-06">
  <name>Run the notebook tier; hand back</name>
  <files>none</files>
  <action><![CDATA[From $WT run `make test-notebook PYTHON=the development interpreter NB_PY=/Users/billy/Desktop/Programs/StataPrograms/d/dash/.venv-notebook/bin/python` (51-02's target, both marks; R1-15: no fallback; if it refuses, report the refusal and stop). Run `the development interpreter -m pytest test/test_dash_magic_rewrite.py -q -n0` (no IPython there: the stdlib-only rule holds). Write <scratch>/51-05-handback.txt: the interface 51-06 calls (set_switch, load_ipython_extension and its ImportError), the detect-changes risks, and any difference between 51-03's landed program-event detail and D-51-05.m.]]></action>
  <verify><![CDATA[the notebook tier passes with no skips; the the package manager run passes; the hand-back file exists]]></verify>
  <done>Both commits pass the notebook tier and the stdlib tiers together.</done>
</task>
```

## Section completion criteria

- Two commits `(WP-51 NB-5)`, `(WP-51 NB-6)` on `wp51-s05`, each with its CHANGELOG line.
- `dash_magic.py`'s module level still imports only the standard library; every new function is in `DASH_MAGIC_FUNCTIONS`; `dash_magic.py` is in `LINT_PATHS`.
- `test/test_dash_magic_ipython.py` passes under `make test-notebook` with `NB_PY` given.

## Notes

- **Traps.**
  1. Call pystata's magic directly (the function `find_cell_magic`/`find_line_magic` returns), never `shell.run_cell_magic("stata", …)`/`run_line_magic`: those would expand the flag line or command a second time.
  2. `local_ns` for the cell form is `shell.user_ns` (IPython passes it); for the line form it is the caller's frame locals.  Pass it through as received.
  3. `%%dash` with an empty body never reaches the magic: IPython raises its own UsageError (`interactiveshell.py:2544-2548`).
  4. A `print` inside a pystata run goes into Stata's buffer ([I] §1.2): every print here happens before or after the call, never inside it.  51-06's `dash notebook, on` calls `set_switch(True)` from inside a Stata `python:` line, so N1 comes back as Stata output there; that is expected.
  5. Do not set `has_side_effects` on the transformer: it is pure, and the flag would hide it from `check_complete`.
  6. Tests must never write `~/.ipython`; the module fixture's temporary `IPYTHONDIR` is set by `isolated_shell` before the shell exists, and no other singleton is reused (R1-6).
  7. `sfi` is importable only after `stata_setup.config()`; `_global`/`_set_global` look it up inside and swallow its absence, so `%dash status` works before Stata starts.
  8. `$dash__nbskip` is set before the call and read after it, from Python, never inside the run (trap 4).  On success it is not read: every skip ran.
  9. The FAILED line needs a `rewritten` or a `program` event (coordinator ruling, 18nov2026; the index's text names only `rewritten`).  A cell whose only twoway is inside a program body gets it through its `program` event.
- **For 51-06 (same batch).**  `SESSION` lives in the module: `dash notebook` must reuse `sys.modules["dash_magic"]` when it is already loaded, never execute the file again (that would reset the switch; P4-17).  `load_ipython_extension` may be called any number of times, and raises `ImportError` under IPython below 8 (P4-25), which 51-06's own check reaches first.
- **Merge rules touched:** R6 (DASH_MAGIC_FUNCTIONS, union-merged with 51-06's map hunks if any), R9, R10 (test_repo_hygiene.py's two lint pins).
- **Commit-body lines:** `Regression: test/test_dash_magic_ipython.py::<Class>::<test> -- failed at <sha> with <text>`; `Flipped: <node> -- <why>`.

### Proposed index amendments (Phase 4 outcome)

- **A-51-05.1 (interface).**  Accepted: `DashSession(switch, n1_shown, n2_shown)` is the index's interface.
- **A-51-05.2 (M9).**  Replaced by P4-2: `_dash_skip <n>` records each skipped line that runs in `$dash__nbskip`; a failed cell names only those (D-51-05.g).
- **A-51-05.3 (`{lines}`).**  Accepted as P4-1: `rewrite_cell(body, first_line=2)`; line modes say `this line` (D-51-05.e).
- **A-51-05.4 (do-file text).**  Accepted: `lines 4 and 6 run do-files; …their graphs… their graph export…` (now the index's text; `DOFILES`).
- **A-51-05.5 (status).**  Accepted: `%dash status` ends with the display line (D-51-05.l).
- **A-51-05.6 (expansion).**  Accepted: switch modes keep IPython's expansion of what `%stata`/`%%stata` would have received; `%dash`/`%%dash` never expand (D-51-05.c).
- **A-51-05.7 (51-06).**  Accepted as P4-17: `dash notebook` reuses a loaded `dash_magic`, so the switch is not reset.
