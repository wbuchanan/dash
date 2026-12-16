# Section 51-03: The cell rewriter and the skip command

> Part of: WP-51 (twoway in Jupyter notebooks) · Items: NB-1, NB-2 · Risk: yellow · Batch: 51.1 · Depends on: 51-01 · Blocks: 51-05 · Tasks: 7, 2 commits · Case-id prefix: Q5103

## Overview

**What is missing today.**  A notebook user who types `twoway scatter mpg weight` in a `%%stata` cell gets Stata's static SVG; to get dash's graph they must retype the command as `dash scatter mpg weight` (PRD §2).  Nothing in dash can read a cell of Stata text and find its twoway commands: the only prior art, `scripts/corpus/extract.py`, accepts spellings Stata refuses (`gra`, `grap`, `twowa`) and ignores comments, `///` and `#delimit` ([C] §7, [D] F10).  Nor can a cell that dash draws run `graph export`, `graph combine`, `graph save` or `graph display`: a graph dash draws is not in Stata's graph memory (M4).

**After this section.**
- **NB-1.**  A new, standard-library-only module `dash_magic.py` (PD-51.4) holds the rewriter of the index's interface: `split_statements`, `strip_prefixes`, `rewrite_cell`, `rewrite_line`.  It turns every twoway command of a cell, at a statement start, into a dash command: `twoway`/`tw`/`two`, `graph twoway` and every spelling Stata accepts become `dash`; every spelling Stata draws as `scatter`, `line`, `tsline` or `tsrline` gains `dash ` in front when it has an argument (M2, P4-3), inside loops, if-blocks and program bodies too (M5).  A twoway word with no argument, or followed by one of dash's subcommand words, is left to Stata (P4-14).  Comments, strings, `mata`/`python`/`java`/`input` blocks and every other byte stay as typed (`\r\n` and `\r` line ends included, P4-15), and the cell keeps its line count.  Event lines count as the notebook numbers them: `rewrite_cell(text, first_line=2)` for a `%%` cell body, whose `%%` line is line 1 (P4-1).  It reports a `do-file` event for `do`/`run`/`include` lines (M5's note), and one `program` event for a program defined in the cell whose body it changed (P4-9).  The spellings come from a measured fixture, `test/fixtures/wp51_command_words_truth.json` (PD-51.3), never from memory.
- **NB-2.**  `graph export`/`combine`/`save`/`display`, in every spelling Stata accepts, become `_dash_skip <n> <the command as typed>` (M4), where `<n>` is the line's notebook number, or `0` inside a program body (P4-2, P4-9).  `_dash_skip.ado` prints nothing and changes nothing but the global `$dash__nbskip`, to which it appends `<n>` (never `0`), so the cell carries on with rc 0, data, `r()` and `e()` untouched, and 51-05 can name, after a failed run, only the skipped lines that ran.  51-05 prints the messages from the events and the global.

Nothing user-visible changes in this section alone: no magic calls the rewriter until 51-05.

**Test order and commit rule.**  Two commits, `(WP-51 NB-1)` then `(WP-51 NB-2)`.  51-03-01 writes the extract script and the fixture, and NB-1's failing tests (ImportError: `dash_magic` does not exist); failure saved, no commit.  51-03-02/03 build the rewriter; 51-03-04 runs the S03 NB-1 truth block and commits NB-1.  51-03-05 writes NB-2's failing tests; 51-03-06 adds `_dash_skip.ado` and the skip rows and commits NB-2.  51-03-07 checks the section.

### Section decisions (binding on the executor)

- **D-51-03.a The module.**  `dash_magic.py` sits in the package root and ships (`f dash_magic.py`).  Module-level imports are `re` and `dataclasses` only (PD-51.4); the syntax is Python 3.11's (CI runs 3.11).  It reads no file at run time: the word sets are literals written by hand from the fixture (PD-51.3), and T-1 holds them to it.  It never imports IPython, pystata, bokeh, numpy or pandas at module level (51-05 adds IPython imports inside functions).
- **D-51-03.b The word sets are Stata's, measured.**  Each set below is exactly the spellings whose probe the fixture shows *accepted* by the group's rule (Stata truth, the "Groups and probes" table): `_TWOWAY_WORDS`, `_GRAPH_WORDS` and `_GRAPH_TWOWAY_WORDS` (accepted `<g> <t>` pairs must be exactly their product; if they are not, stop and report), `_SHORTCUT_WORDS` (union of groups `shortcut`, `shortcut_ts`, `shortcut_tsr`), `_CAPTURE_WORDS`, `_QUIETLY_WORDS`, `_NOISILY_WORDS` (a word is a prefix word when its bare or its colon probe is accepted), `_FRAME_WORDS`, `_VERSION_WORDS`, `_DO_WORDS`, `_PROGRAM_WORDS` and `_DEFINE_WORDS` (groups `program`, `program_define`; D-51-03.j); NB-2 adds `_EXPORT_WORDS`, `_COMBINE_WORDS`, `_SAVE_WORDS`, `_DISPLAY_WORDS` (accepted `<g> <s>` pairs must be the product of `_GRAPH_WORDS` and the set).  Only lower case (M2): every `case.*` probe must be refused; if one is accepted, stop and report.  The shortcut set is every prefix of `scatter`, `line`, `tsline`, `tsrline` that the fixture shows drawing a graph, not only M2's literal `scatter`/`sc`/`line`/`tsline`/`tsrline` (index P4-3, A-51-03.1 accepted; PRD §8 requires every form Stata accepts as twoway to be drawn by dash).  "Accepted" never means rc 0 alone (P4-3): each group's rule names an effect the probe must see, the `capture` group included (R2-11).
- **D-51-03.c Replacements.**  At the command position `p` (D-51-03.d):
  - twoway word, or graph word + twoway word: the span from `p` to the end of the last word is replaced by `dash`, or by `dash ` (one space) when the next character is not whitespace or the end of the statement (`twoway(scatter …)` → `dash (scatter …)`);
  - shortcut word with at least one non-blank masked character after it in the statement: `dash ` is inserted at `p`;
  - graph word + export/combine/save/display word (NB-2): `_dash_skip <n> ` is inserted at `p`, where `<n>` is the event's line (D-51-03.l) or `0` inside a program body (D-51-03.j);
  - a word must end at the end of the statement, whitespace, `(`, `,` or `|` (so `scatter[aw=price]` and `twowayx` are never matched; twoway refuses the glued weight itself, 49-01);
  - **no argument, no rewrite** (index P4-14, R2-9): a twoway span followed only by blanks up to the statement's end is left unchanged (`twoway`, `graph twoway`), as a shortcut word with nothing after it already is;
  - **dash's subcommand words are left to Stata** (P4-14): a twoway span whose next word is `clear`, `build`, `serve`, `kpi`, `image` or `notebook` (exact lower-case words, `_DASH_SUBCOMMANDS`) is left unchanged, so `tw clear` gets Stata's own refusal, never `dash clear`;
  - **never `dash twoway`** (memory: dash replaces twoway): when the word after a matched twoway span is, compared case-insensitively, any prefix of `twoway` or of `graph` (`t`…`twoway`, `g`…`graph`; R2-9 (c), within P4-14, since dash refuses those words in any case, dash.ado:117-125), the statement is left unchanged, so Stata refuses `twoway twoway` and `twoway Twoway` with its own error.
  Replacements are applied right to left by absolute offset, so earlier offsets stay valid.
- **D-51-03.d The command position (`strip_prefixes`).**  From the first non-blank character, repeatedly skip:
  - a word of `_CAPTURE_WORDS`/`_QUIETLY_WORDS`/`_NOISILY_WORDS`, then optional blanks and an optional `:`;
  - a word of `_FRAME_WORDS`, blanks, a name, optional blanks and a **required** `:` (without the colon it is the `frame` command);
  - a word of `_VERSION_WORDS`, blanks, a number `\d+(?:\.\d+)?`, optional blanks and a **required** `:`;
  - `}` when the next word is `else`; the word `else`;
  - the word `if` when the one-line form's command start is found by the **operand rule**: tokenize the masked text after `if` at paren/bracket depth 0 into operands (a name, a name followed by `(`…`)` or `[`…`]`, a number `\d+\.?\d*|\.\d+|\.[a-z]?`, a string `"…"` or `` `"…"' ``, a macro `` `…' `` or `$name`/`${…}`, a `(`…`)` group) and operators (`==` `!=` `~=` `>=` `<=` `>` `<` `&` `|` `!` `~` `+` `-` `*` `/` `^`); the command starts at the first name that directly follows an operand with no operator between.  No such name (an `if exp {` block header, or `if x` alone): stop at `if`, which matches no rule.
  It returns the position where no prefix applies.  `quietly {`, `capture {`, `noisily {` stop at `{` (no rule); the lines inside are statements of their own and are rewritten like any other (M5).  **`by`/`bysort`/`bys … :` are not prefixes**: twoway is not byable, so Stata keeps its own refusal (fixture `by.*`, expected r(190); if either probe returns 0, stop and report).  No other prefix command (`xi:`, `svy:`, `statsby`, `rolling`, `bootstrap`, `jackknife`, `permute`, `simulate`, `nestreg`, `stepwise`, `mi estimate`, `timer`) is skipped: none takes a graph command.
- **D-51-03.e Statements (`split_statements`).**  One left-to-right scan of the cell, with state (delimiter `cr`|`;`, block-comment depth, string stack, verbatim block).  **Line ends** (index P4-15, R2-10): `\r\n`, a lone `\r` and `\n` each end one physical line; wherever the rules below say "newline" they mean any of the three, and a `\r` before the end of a line is a blank to `_is_end` and `_delimit_mode`.  No byte is dropped or changed:
  - **Strings:** `"…"` (ends at the next `"`) and compound `` `"…"' `` (nesting; a plain `"` inside is text), as `scripts/corpus/extract.py` `_scan` (70) does.  A string never crosses a statement end.
  - **Comments (outside strings):** `/* … */` anywhere, nested by depth, across lines (51-03-04's parity row `comment-6` measures nesting; if Stata's answer differs, follow Stata and flip the row with a `Flipped:` line); `//` and `///` only at a line start or after a blank; `///` joins the next physical line to the statement; `*` as the first non-blank character of a statement is a comment to the end of the statement (in `cr` mode the end of the line, continued by `///`; in `;` mode up to the `;`).
  - **Ends:** in `cr` mode a newline not joined by `///`; in `;` mode a `;` outside strings and comments (newlines are blanks).  The terminator is not part of the statement.
  - **`#delimit`:** a physical line whose first non-blank text is a prefix of `#delimit` at least `#d` long, then blanks and `;` or `cr`, switches the mode; it is not a statement.
  - **Verbatim blocks:** a statement whose command word (after `strip_prefixes`) is `mata`, `python` or `java` with nothing but an optional `:` after it, or a prefix of `input` at least `inp` long (with anything after it), starts a block.  Every following physical line is skipped up to and including the first line matching `[ \t]*end[ \t]*;?[ \t]*(?://.*|/\*.*)?` (or the cell's end).  Over-matching only leaves lines to Stata, never changes one.  The one-line `mata: …`, `python: …`, `java: …` are ordinary statements that match no rule.
  - **Masking:** `masked` has the statement's length; comment characters (markers included) and string contents become blanks, `\n` and `\r` stay as they are, string delimiters and macros stay.  A statement whose masked text is blank is not returned.
  - **Fields:** `line` = 1-based physical line of the statement's first non-blank masked character, counted in `text` (split_statements takes no `first_line`); `start`/`end` = offsets into the cell (end exclusive, the terminator excluded); `text` = `cell[start:end]`.
- **D-51-03.f Events.**  `Event(line, kind, detail)`: `line` = the physical line of the command word in the cell, counted from `first_line` (D-51-03.l); `detail` = the replaced or skipped span as typed (`graph twoway`, `gr  tw`, `sc`, `gr expor`), the do-file word as typed, or for kind `program` the program's name, followed by ` skips` when its body also had a skip (D-51-03.j).  `rewrite_cell` returns events ordered by offset.  A do-file statement (a `_DO_WORDS` word at the command position with at least one argument) gives a `do-file` event and is not changed.  Statements inside a program body give no `rewritten` or `skipped-*` event (D-51-03.j).
- **D-51-03.g `rewrite_line(text)`** strips one trailing line end (`\r\n`, `\n` or `\r`), raises `ValueError("rewrite_line takes one line")` when what is left holds `\n` or `\r`, else returns `rewrite_cell(<what is left>)` with the stripped line end appended to its text unchanged (P4-15: every byte kept).  Its events are on line 1; 51-05 words a line form as "this line" (P4-1).
- **D-51-03.h Fixture of cells.**  `test/fixtures/dash_magic_rewrite.tsv` is test data, hand-written (it is not a `*_truth.json`, so R7 does not apply), one row per case, each tagged with its behaviour family; `git add -f`; its `GENERATORS` row is `HAND_WRITTEN` (R1-5).  Format in TR-51-03.6.
- **D-51-03.i Parity is run the way pystata runs a cell.**  pystata writes a multi-line cell to a file and `include`s it ([I] §1.1), so the truth block writes each row's input and expected text to `o<k>.do`/`r<k>.do` and runs them with `capture noisily include` inside a helper program, in a fresh work folder.
- **D-51-03.j Program bodies** (index P4-9, R2-8).  A statement whose command word (after `strip_prefixes`) is a `_PROGRAM_WORDS` word starts a definition when the next word is a `_DEFINE_WORDS` word followed by a name, or is a name that is not `dir`, `drop`, `list` or `_all` (`_program_name` returns that name, else None).  Every following statement up to and including the next statement whose command word is `end` is the body.  Inside a body: rewrites apply as anywhere (M5), a skip is written `_dash_skip 0 ` (records nothing), and no per-statement event is made.  When the body had at least one rewrite or skip, the definition gives one `Event(<line of the program statement>, "program", "<name>")`, with detail `"<name> skips"` when at least one was a skip.  51-05 prints the index's program line from it (51-05 D-51-05.m) and decides how a program event weighs in the failed-run line.  A body with no change gives no event.  A program defined outside the cell is never seen (51-08 documents it).
- **D-51-03.k The skip number** (index P4-2).  `_dash_skip` takes the line number as its first word: `_dash_skip <n> <as typed>`.  `<n>` is the skip event's `line` (with `first_line`), so a successful run records every skip line the events name, and a failed run records only those that ran before the error.  `0` (inside a program body) records nothing.
- **D-51-03.l The first line** (index P4-1).  `rewrite_cell(text, *, first_line=1)`: event lines and skip numbers count the cell's physical lines from `first_line`.  51-05 passes `first_line=2` for a `%%stata`/`%%dash` body, whose `%%` line is the notebook's line 1, and the default 1 for the line forms.  `first_line` below 1 raises `ValueError("first_line must be 1 or more")`.

## Risk: [yellow] -- a hand-written lexer of Stata text decides which commands change

**Why.**  A missed case leaves a twoway to Stata (a static picture in a dash cell) or, worse, changes a line that is not a twoway.

**Risk factors.**
1. Stata's lexing rules (nested `/* */`, `*` comments under `#delimit ;`, `///` after `*`) are recalled, not documented here.
2. Prefix and subcommand spellings that collide with other commands (`l` is `list`, `graph d` is `graph describe`, `graph di` may be `graph dir`).
3. `_ADO_FILES` gaining a file breaks the measurement-script cross-check unless `scripts/measure_stata_coverage.py` gains it too.

**Mitigation.**
1. Every lexing rule has a TSV row whose original Stata runs in the S03 NB-1 parity block (Q5103-1), with rows built so that a wrong rule changes the rc (`comment-6`, `comment-8`, `delimit-4`).
2. Each probe has an effect check (a graph listed by `graph dir` after `graph drop _all`, a file written, a marker printed or hidden), never rc 0 alone, the `capture` group included (index P4-3, Stata truth).
3. TR-51-03.9 edits both lists in one commit.

## Dependencies

- **Depends on:** 51-01 (W0: `test_wp51_truth.cscript` with `WP51_ITEMS` heads, the CHANGELOG heading, the trial run's M7/M8 answers in `.ultraplan/research/trial-run.md`).  Read trial-run.md first: where it measured an abbreviation or a lexing rule, it wins over this file.
- **Blocks:** 51-05 (codes against `Event`, `rewrite_cell`, `rewrite_line`).
- **Parallel batch 51.1** with 51-02 and 51-04; disjoint files except the union-merged `function_test_map.py`, `program_coverage_map.py`, CHANGELOG and `test/test_wp51_truth.cscript` (index k.3 and the Phase 4 merge rule R1 addition, R1-3: 51-03's S03 helpers and blocks sit above 51-04's S04 blocks, both above the marker).  Merge order 51-02, 51-03, 51-04.
- **Interface for 51-05** (index Interfaces): `rewrite_cell(text, *, first_line=1)`, `rewrite_line(text)`, `Event` kinds including `program`, and the `_dash_skip <n>` / `$dash__nbskip` record (51-05 clears the global before a run and reads it after with `sfi.Macro`).

## Evidence

`scripts/corpus/extract.py` (prior art, adapt ideas only):

```
62 _PREFIX_RE = re.compile(
63     r"^\s*(?:(?:gr|gra|grap|graph)\s+)?(?:twoway|twowa|twow|two|tw)(?=$|[\s(,|])\s*")
64 _PREFIX_WORDS = ("quietly", "qui", "noisily", "noi")
70 def _scan(s):
71     """Per character of s: (paren depth before it, inside a quote)."""
```

`_PREFIX_RE` accepts `gra`, `grap`, `twowa`, which Stata refuses ([D] F4); `_scan`'s compound-quote stack is the idea D-51-03.e reuses.

- [D] F4 (measured 18nov2026): accepted `twoway`, `tw`, `two`; `graph`/`gr` + `tw`/`two`/`twow`/`twoway`; `scatter`, `sc`, `line`; `twoway(scatter …)`; `quietly`, `capture:`, `qui:`, `frame default:`.  Refused r(199): `twow`, `twowa`, `gra`, `grap`, `TWOWAY`, `Twoway`.  F5: `graph export`/`expor` (`expo` r(110)); `graph combine` full word only.  F6: `which on` 0, `which off`/`status` r(111).  The fixture re-measures all of this; F4/F5 are the expectation, not the source.
- [I] §1.1: pystata `include`s a multi-line cell verbatim; it does not touch `#delimit`, `///` or `/* */`.
- `test/test_program_coverage_map.py:36` `_ADO_FILES = ("dash.ado", "dash_setup.ado")`; `:236` `test_the_map_names_no_other_file` (`set(pcm.COVERAGE) == set(_SOURCES)`); `:409` `test_the_measurement_script_finds_the_same_units` compares with `scripts/measure_stata_coverage.py:65` `ADO_FILES = ("dash.ado", "dash_setup.ado")`.
- `test/test_no_orphans.py:52-56` `_ADO_FILES`, `_COMMANDS = ("dash", "dash_setup")`: units must be reachable from the two commands.  `_dash_skip` is entered by rewritten cells, not by dash, so it is **not** added there.
- `test/function_test_map.py:1898` `SETUP_FUNCTIONS`; `test/test_function_test_map.py:244-280` `test_every_dash_setup_lib_function_names_its_test` (AST walk naming nested functions `outer.<locals>.inner` and methods `Class.method`).  `DASH_MAGIC_FUNCTIONS` copies it.
- `test/test_packaging.py:52` `SHIPPED_SOURCES` (R2-19), `:313` `_PACKAGE_FILES`, `:397` `test_pkg_manifest_lists_every_runtime_file`, `:440` `test_the_package_root_holds_only_what_ships_and_the_repositorys_own` (`_ROOT_ALSO` at `:430`).  `dash.pkg` lists `f dash_setup_lib.py` and the 26 schemes; `stata.toc` lists no files (`p dash dash.pkg` only), so it is not edited.
- Model extract script: `scripts/extract_zero_obs_truth.do` (DASH_REPO check, work folder in `c(tmpdir)`, `shell git … rev-parse HEAD > file`, a probe program with a text log per probe, JSON written by a closing `python:` block with `_meta`).
- Truth-script template: `test/templates/wp_truth_template.cscript` (`adodir ".."`, `_w51_expect`/`_w51_done`, the `w51_work` folder).

### Tests that pin today's behaviour (flip, never delete)

None pin the rewriter (it is new).  Pins that move: `test/test_program_coverage_map.py::TestTheMapCoversEveryUnit::test_the_map_names_no_other_file` (gains a source), `test_the_measurement_script_finds_the_same_units` (both lists gain `_dash_skip.ado`).  `test_packaging.py`'s lists gain two files.

## User stories

- **US-51-03.1** As a Stata user in a notebook, I want the twoway commands I already type, in any spelling Stata accepts, to be drawn by dash, so that I do not retype them.
- **US-51-03.2** As a Stata user, I want Stata's error on line 7 to mean line 7 of my cell, so that I can find my mistake.
- **US-51-03.3** As a Stata user, I want my Mata, Python and `input` blocks, strings and comments never changed, so that dash cannot break code it does not draw.
- **US-51-03.4** As a Stata user, I want `graph export` and its kin to be passed over, not to fail, in a cell dash draws, so that the rest of the cell runs.

## Business requirements

- **BR-51-03.1** Every command spelling Stata draws as a twoway graph (measured by the graph it draws) is rewritten to a command dash accepts; every spelling Stata refuses is left as typed; a twoway word with no argument, or followed by one of dash's subcommand words, is left as typed.
- **BR-51-03.2** Only the command word changes, or gains one inserted word (or `_dash_skip` and a line number); every other byte, `\r\n` and `\r` line ends included, and the line count are kept.
- **BR-51-03.3** Rewriting is idempotent and never produces `dash twoway`, in any letter case.
- **BR-51-03.4** Comments, strings and Mata, Python, Java and `input` blocks are never changed; commands inside loops, if-blocks and program bodies are.
- **BR-51-03.5** `graph export`, `combine`, `save` and `display`, in every spelling Stata accepts, run as a command that prints nothing and leaves the data, `r()` and `e()` as they were.
- **BR-51-03.6** A line that runs a do-file is reported, not changed.
- **BR-51-03.7** Every reported line number is the line the notebook shows: a cell body passed with its `%%` line counted as line 1 reports line 3 for its third line.
- **BR-51-03.8** After a cell runs, Stata holds the line numbers of the skipped commands that ran, and only those: a skip after an error is not recorded.
- **BR-51-03.9** A program defined in a cell whose body was changed is reported once, by name and line, with whether its body had a skip; its skipped lines record nothing when the program runs.

## Technical requirements

- **TR-51-03.1 Types** (index interface, exact):
  ```python
  @dataclass(frozen=True)
  class Statement:
      line: int; start: int; end: int; text: str; masked: str
  @dataclass(frozen=True)
  class Event:
      line: int; kind: str; detail: str   # kind in EVENT_KINDS
  @dataclass(frozen=True)
  class RewriteResult:
      text: str; events: tuple[Event, ...]
  EVENT_KINDS = ("rewritten", "skipped-export", "skipped-combine",
                 "skipped-save", "skipped-display", "do-file", "program")
  ```
  `"program"` is added by index P4-9 (D-51-03.j).
- **TR-51-03.2 Functions** (index interface): `split_statements(text: str) -> list[Statement]` (D-51-03.e), `strip_prefixes(masked: str, pos: int) -> int` (D-51-03.d), `rewrite_cell(text: str, *, first_line: int = 1) -> RewriteResult` (D-51-03.c/f/j/k/l), `rewrite_line(text: str) -> RewriteResult` (D-51-03.g).  Helpers, each module-level and each in `DASH_MAGIC_FUNCTIONS`: `_delimit_mode(line: str) -> str | None` (`";"`, `"cr"` or None; a trailing `\r` is a blank), `_block_kind(masked: str, pos: int) -> str | None` (`"mata"`, `"python"`, `"java"`, `"input"` or None), `_is_end(line: str) -> bool` (a trailing `\r` is a blank), `_word(masked: str, pos: int) -> tuple[str, int]` (the name at `pos` and its end, `("", pos)` when none), `_if_command(masked: str, pos: int) -> int | None` (the operand rule; `pos` just after `if`), `_program_name(masked: str, pos: int) -> str | None` (D-51-03.j: the name a definition at command position `pos` defines, else None), `_match(masked: str, pos: int) -> tuple[int, int, str, str] | None` (`(start, end, new_text, kind)` relative to the statement; `start == end` for an insertion; for a skip, `new_text` is `"_dash_skip {n} "` with the literal `{n}`, which `rewrite_cell` fills with the line number or `0`).  An extra helper is allowed only with a map entry and a test.
- **TR-51-03.3 Word sets** (D-51-03.b) as module-level `frozenset`s with a comment `# measured: test/fixtures/wp51_command_words_truth.json`.  Also `_ALL_TWOWAY_PREFIXES = frozenset({"t","tw","two","twow","twowa","twoway"})` and `_ALL_GRAPH_PREFIXES = frozenset({"g","gr","gra","grap","graph"})` for the D-51-03.c guard (compared with the next word lower-cased), and `_DASH_SUBCOMMANDS = frozenset({"clear","build","serve","kpi","image","notebook"})` (P4-14; dash's subcommand words, dash.ado's routing at 165-205, not measured).
- **TR-51-03.4 `_dash_skip.ado`** (NB-2; index Interfaces, P4-2), exactly:
  ```
  *! _dash_skip.ado -- WP-51 NB-2: the command a notebook cell runs in place of
  *! graph export, combine, save or display when dash draws the cell's graphs.
  *! dash_magic.py writes `_dash_skip <n> <the command as typed>', <n> being the
  *! line's number in the notebook cell, or 0 inside a program body.  It prints
  *! nothing; data, r(), e() and s() stay as they were; it appends <n> (never
  *! 0) to the global dash__nbskip, which the notebook magic clears before the
  *! cell runs and reads after it, so a failed cell names only the skips that ran.
  program _dash_skip
      version 19
      gettoken line 0 : 0
      if "`line'" != "0" global dash__nbskip `"${dash__nbskip} `line'"'
  end
  ```
  Not rclass, no `syntax`: any text after the number, quotes and `///` included, is accepted with rc 0.
- **TR-51-03.5 The extract script** `scripts/extract_wp51_truth.do` (Stata truth below) writes `test/fixtures/wp51_command_words_truth.json`.
- **TR-51-03.6 TSV format.**  UTF-8, first line the header `id\tfamily\tdata\tparity\tinput\texpected\tevents`, one row per case:
  - `data`: `auto` (`sysuse auto, clear`), `ts` (auto, `gen t = _n`, `tsset t`) or `none` (`clear`);
  - `parity`: an integer (Stata's rc for `input` and dash's for `expected`, both), `!` (both nonzero and equal) or `-` (not run);
  - `input`, `expected`: escapes `\n`, `\r`, `\t`, `\\` only (any other `\x` is an error in the reader; `\r` added for the `crlf` family, P4-15); `expected` `=` means unchanged;
  - `events`: `-`, or `line:kind:detail` joined by `;`.
- **TR-51-03.7 Maps.**  `test/function_test_map.py` gains, after `SETUP_FUNCTIONS`, `DASH_MAGIC_FUNCTIONS = {...}` with the comment `#: dash_magic.py (WP-51): every function and method, by qualified name, mapped to its test`; `test/test_function_test_map.py` gains `test_every_dash_magic_function_names_its_test`, a copy of `test_every_dash_setup_lib_function_names_its_test` reading `dash_magic.py`, asserting `len(names) >= 10` and `"rewrite_cell" in names`, and importing `DASH_MAGIC_FUNCTIONS` beside the other maps (line 60).  `test/program_coverage_map.py` `COVERAGE` gains `"_dash_skip.ado": {"_dash_skip": ("test_wp51_truth.cscript:Q5103-3", "test_wp51_truth.cscript:Q5103-4", "test_wp51_truth.cscript:Q5103-5")}` (NB-2).  `test/test_fixtures_are_committed.py` `GENERATORS` gains `"wp51_command_words_truth.json": "scripts/extract_wp51_truth.do"` and `"dash_magic_rewrite.tsv": HAND_WRITTEN` (R1-5; NB-1).
- **TR-51-03.8 Packaging.**  `dash.pkg` gains `f dash_magic.py` (NB-1) and `f _dash_skip.ado` (NB-2) after `f dash_setup_lib.py`.  `test/test_packaging.py`: both join `SHIPPED_SOURCES` and `_PACKAGE_FILES`, each with a `# WP-51 NB-1`/`# WP-51 NB-2` comment.
- **TR-51-03.9 Coverage lists** (NB-2): `_ADO_FILES` in `test/test_program_coverage_map.py:36` and `ADO_FILES` in `scripts/measure_stata_coverage.py:65` both become `("dash.ado", "dash_setup.ado", "_dash_skip.ado")`; `test_the_parse_finds_the_units` (:209) gains the pair `("_dash_skip.ado", "_dash_skip")` in its `for f, name in (...)` tuple.
- **TR-51-03.10 CHANGELOG** under `### New in WP-51`:
  - `- dash_magic.py, new: finds the twoway commands of a notebook cell (twoway, tw, two, graph twoway and every short form Stata accepts; scatter, sc, line, tsline and tsrline with an argument), also inside loops, if-blocks and program bodies, and turns them into dash commands; comments, strings, Mata, Python and input blocks, and the cell's line count, are kept (WP-51, NB-1).`
  - `- _dash_skip, new: in a cell dash draws, graph export, graph combine, graph save and graph display are run as _dash_skip, which prints nothing and changes nothing but a note of the line it was on, since none of them can use a graph dash draws (WP-51, NB-2).`

## Boundaries

- No IPython, magic, message or notice code (51-05); no help text (PD-51.12, 51-08); no edit to dash.ado, dash_render.py or dash_setup*.
- No Makefile, conftest, CI or `scripts/run_all_tests.sh` edit (51-02 owns them in this batch).
- `test/test_no_orphans.py` is not edited (Evidence).  `stata.toc` is not edited.
- No heatmap, sunflower or matamatrix; no Stata editions (R14).

## Stata truth

**Script.**  `scripts/extract_wp51_truth.do`, the frame of `scripts/extract_zero_obs_truth.do` (DASH_REPO check, `ZZ51_` globals, work folder `` `c(tmpdir)'dash_wp51_probe ``, `set graphics off`, `global dash_nobrowser 1`, git head through `shell` into a file).  It creates `zz51.do` in the work folder holding `global ZZ51_DID 1`.  One program `_zz51_probe key group word data effect cmd`:
1. load the data (`auto`, or `ts` = auto + `gen t = _n` + `tsset t`); `capture graph drop _all` (index P4-3: every probe starts with no graph in memory); `global ZZ51_DID`; `capture program drop zz51pg`; for groups `export`/`combine`/`save`/`display` draw `quietly twoway scatter mpg weight, name(g1)` and `quietly twoway scatter price weight, name(g2)`;
2. text log `p<k>.log` (`nomsg`); a one-line cmd runs as `capture noisily <cmd>`; a cmd holding a newline (the `capture`, `program` and `program_define` groups and their `case` forms) is written to `<work>/p<k>.do` and runs as `capture noisily include "<work>/p<k>.do"`; close; record rc and every printed line;
3. effect, by `effect` kind (P4-3: rc 0 alone never counts): `graph` = `quietly graph dir, memory` then `r(list)` is not empty (nothing was in memory before the cmd); `newgraph` = `r(list)` holds the word `Graph` (combine, where g1 and g2 exist before); `file` = the file the cmd names exists; `printed` = a line holds `zz51`; `hidden` = no line holds `zz51`; `silent` = no line printed; `did` = `$ZZ51_DID == 1`; `none` = null.

**Groups and probes** (every key `<group>.<word>`, spaces in the word → `_`, a trailing colon → `_colon`):

| group | words | cmd | data | effect | accepted when |
|---|---|---|---|---|---|
| `twoway` | t tw two twow twowa twoway | `<w> scatter mpg weight` | auto | graph | rc 0 and effect |
| `graph_twoway` | `<g> <t>`, g in g gr gra grap graph, t in the six above (30) | `<g> <t> scatter mpg weight` | auto | graph | rc 0 and effect |
| `shortcut` | s sc sca scat scatt scatte scatter l li lin line | `<w> mpg weight` | auto | graph | rc 0 and effect |
| `shortcut_ts` | t ts tsl tsli tslin tsline | `<w> mpg` | ts | graph | rc 0 and effect |
| `shortcut_tsr` | t ts tsr tsrl tsrli tsrlin tsrline | `<w> mpg price` | ts | graph | rc 0 and effect |
| `export` | `<g> <s>`, g as above, s in e ex exp expo expor export (30) | `<g> <s> "<work>/p<k>.png", replace name(g1)` | auto | file | rc 0 and effect |
| `combine` | `<g> <s>`, s in c co com comb combi combin combine (35) | `<g> <s> g1 g2` | auto | newgraph | rc 0 and effect |
| `save` | `<g> <s>`, s in s sa sav save (20) | `<g> <s> g1 "<work>/p<k>.gph", replace` | auto | file | rc 0 and effect |
| `display` | `<g> <s>`, s in d di dis disp displ displa display (35) | `<g> <s> g1` | auto | silent | rc 0 and effect |
| `capture` | c ca cap capt captu captur capture, each bare and `_colon` | two lines (R2-11): `<w> noisily display "zz51c"` / `<w> error 7`; colon form `<w>: noisily display "zz51c"` / `<w>: error 7` | auto | printed | rc 0 and effect |
| `quietly` | q qu qui quie quiet quietl quietly, bare and `_colon` | `<w> display "zz51q"` / `<w>: …` | auto | hidden | rc 0 and effect |
| `noisily` | n no noi nois noisi noisil noisily, bare and `_colon` | `quietly <w> display "zz51n"` / `quietly <w>: …` | auto | printed | rc 0 and effect |
| `frame` | fr fra fram frame frames, and `frame_space` | `<w> default: display "zz51f"`; `frame default : display "zz51f"` | auto | printed | rc 0 and effect |
| `version` | v ve ver vers versi versio version, and `version_19_5` | `<w> 19: display "zz51v"`; `version 19.5: display "zz51v"` | auto | printed | rc 0 and effect |
| `which` | on off status | `which <w>` | auto | none | (recorded; F6) |
| `program` | p pr pro prog progr progra program | four lines: `<w> zz51pg` / `    display "zz51pg"` / `end` / `zz51pg` | auto | printed | rc 0 and effect (D-51-03.j) |
| `program_define` | d de def defi defin define | `program <w> zz51pg` / `    display "zz51pg"` / `end` / `zz51pg` | auto | printed | rc 0 and effect (D-51-03.j) |
| `case` | Twoway TWOWAY Tw Scatter SC Line Tsline Graph_twoway graph_Twoway Graph_export Capture Quietly | `Twoway scatter mpg weight`, …, `Graph twoway scatter mpg weight`, `graph Twoway scatter mpg weight`, `Graph export "<work>/c.png", replace`, `Capture noisily display "zz51c"` / `Capture error 7`, `Quietly display "zz51q"` | auto | the lower-case twin's (graph, file, printed, hidden) | rc 0 and effect (all must be refused) |
| `bare` | twoway scatter sc line tsline | `<w>` | auto (tsline: ts) | none | (recorded: the "at least one argument" rule) |
| `by` | by bysort | `by foreign: twoway scatter mpg weight` (after `sort foreign`); `bysort foreign: scatter mpg weight` | auto | none | (recorded; expected 190) |
| `do` | do r ru run i in inc incl inclu includ include | `<w> "<work>/zz51.do"` | auto | did | rc 0 and effect |

**JSON shape** (top-level, house style of `zero_obs_truth.json`, `sort_keys=True`, `indent=1`):
```
{"<group>.<word>": {"group": str, "word": str, "cmd": str, "rc": int,
                    "lines": [str, ...], "effect": bool | null},
 ...,
 "_meta": {"stata_version", "born_date", "dash_commit", "extracted",
           "source": "scripts/extract_wp51_truth.do"}}
```
`cmd` holds the work folder as the literal `<work>` (the script substitutes it only when running), so the fixture is the same on every machine; a two- or four-line cmd holds `\n` between its lines.  The fixture has 282 probe keys plus `_meta`: 6+30+11+6+7+30+35+20+35+14+14+14+6+8+3+7+6+12+5+2+11 (the 269 of the first plan, plus `program` 7 and `program_define` 6).

**Run:** `DASH_REPO=$WT sh $WT/scripts/stata_slot.sh <scratch>/x51 $WT/scripts/extract_wp51_truth.do`, twice; the second run's file must equal the first's apart from `_meta.extracted`.  `git -C $WT add -f test/fixtures/wp51_command_words_truth.json`.

**Truth blocks** in `test/test_wp51_truth.cscript` (R1), helpers above the first S03 header: a top-level `python:` block (outside any `if`) defining `_w51_s03_rows(tsv, work)` and `_w51_s03_spellings(json_path, work, groups)` (they decode rows, write `o<k>.do`/`r<k>.do` files and set globals `W51S03_N`, `W51S03_ID_<k>`, `W51S03_DATA_<k>`, `W51S03_PAR_<k>`, `W51S03_RW_<k>` = 1 when the row has a `rewritten` or `program` event, `W51S03_SKIPS_<k>` = the row's `skipped-*` event lines joined by one blank, `""` when none), and programs `_w51_s03_data <auto|ts|none>`, `_w51_s03_inc <file>` (rclass; `capture noisily include "<file>"`; `return scalar rc = _rc`), `_w51_s03_skips` (NB-2's forms).
- `* ==== S03 NB-1: rewritten cells run in Stata and in dash ====`
  - **Q5103-1** per TSV row with `parity` ≠ `-`: data, `graph drop _all`, `quietly dash clear`, include `o<k>.do` → rc_o; data again, `graph drop _all`, `quietly dash clear`, `global dash__nbskip`, include `r<k>.do` → rc_r.  Integer parity: both equal it; `!`: rc_o ≠ 0 and rc_r == rc_o.  When `W51S03_RW_<k>` is 1 and rc_r is 0, `graph dir, memory` lists nothing (dash left no Stata graph for pystata to show, [I] §1.3).  When rc_r is 0, the words of `$dash__nbskip` equal those of `W51S03_SKIPS_<k>` (P4-2: a run that ends records every skip line the events name; a skip inside a program body records nothing, row blocks-5).
  - **Q5103-2** per fixture probe of groups `twoway`, `graph_twoway`, `shortcut`, `shortcut_ts`, `shortcut_tsr` that is accepted: its cmd rewritten by D-51-03.c (`dash` + the text after the word(s), or `dash ` + cmd), run on its data → rc 0 and `graph dir, memory` empty.
- `* ==== S03 NB-2: _dash_skip accepts any text, records its line and changes nothing else ====` (NB-2)
  - **Q5103-3** `_w51_s03_skips` runs, after `quietly regress mpg weight` (e(N) kept), `quietly datasignature` (kept), `quietly summarize mpg` (r(mean), r(N) kept) and `global dash__nbskip`, under a text log: `_dash_skip 3 graph export "a b.png", replace`; ``_dash_skip 4 graph export `"a "b" c.png"', replace``; `_dash_skip 5 graph export x.png, ///` + `    replace width(800)`; `capture _dash_skip 7 graph combine g1 g2` (then `_rc == 0`); `quietly _dash_skip 8 graph save g1 "x.gph", replace`; `_dash_skip 0 gr display`.  Expect rc 0, the log holds no line besides its header and footer lines (`name:`, `log:`, `log type:`, `opened on:`, `closed on:`, blanks, rules of `-`), r(mean)/r(N) equal, e(N) equal, the signature equal, `c(changed) == 0`, no file `a b.png`/`x.png`/`x.gph`, and the words of `$dash__nbskip` are exactly `3 4 5 7 8` (the `0` recorded nothing; P4-2, P4-9).
  - **Q5103-4** per accepted probe of groups `export`, `combine`, `save`, `display`: `global dash__nbskip`, then `_dash_skip 9 <its cmd>` → rc 0, no line printed, no file written, no new graph named `Graph`, `$dash__nbskip` is ` 9`.
  - **Q5103-5** (P4-2: a failed run records only the skips that ran) `global dash__nbskip`, then `_w51_s03_inc` on a file holding `_dash_skip 1 graph export zz51a.png, replace` / `nosuchcmd51` / `_dash_skip 3 graph export zz51b.png, replace` (row skip-export-6's rewrite): rc 199, and the words of `$dash__nbskip` are exactly `1`.

Both blocks set `global dash_nobrowser 1` and `set graphics off`, and `cd` into `` `w51_work'/s03 `` and back.

## TDD test stubs

First the regression tests that fail at the base (ImportError: no `dash_magic`):
- `test/test_dash_magic_rewrite.py::TestRows::test_family[<family>]` -- parametrized over the families of TR-51-03.6 rows; each loops its rows: `rewrite_cell(input)` gives `expected` and exactly the row's events.
- `::TestInvariants::test_line_count_is_kept` (lines counted with `\r\n`, `\r` and `\n` as line ends), `::test_only_the_command_word_changes` (per statement pair of `split_statements(input)`/`split_statements(output)`, equal in number: strip the common prefix, then the common suffix of the remainders; the middles are a table spelling or `""` on the input side, and `dash`, `dash ` or a match of `_dash_skip \d+ ` on the output side, the last only with `""`), `::test_no_dash_twoway` (no masked output statement matches `(?i)(?<![\w.])dash\s+(?:(?:gr|graph)\s+)?(?:tw|two|twow|twowa|twoway)(?!\w)`; R2-9 (c)), `::test_rewriting_twice_changes_nothing` (the second pass's text is the first's, and its events are only `do-file` ones), `::test_first_line_shifts_lines_and_skip_numbers` (P4-1/P4-2: `rewrite_cell(input, first_line=2)` gives the row's events with each `line` one higher, and the row's expected text with each `_dash_skip <n> ` for `n` ≥ 1 written `_dash_skip <n+1> `, `_dash_skip 0 ` unchanged; `first_line=0` raises ValueError once), `::test_every_byte_is_kept` (P4-15: input and output hold the same number of `\r`, `\n` and `;` characters, and, split on `\r\n|\r|\n`, every line that carries no event and lies outside a program body that has a `program` event is the same in both) -- each loops over every row.
- `::TestTheTableFollowsStata::test_group[<group>]` -- for each group of D-51-03.b, the accepted words (by the "accepted when" rule) equal the module set; products checked for `graph_twoway` (and NB-2's four groups); every `case.*` probe refused; every accepted drawing probe's cmd is rewritten by `rewrite_line` to the D-51-03.c form and every refused one is unchanged; `::test_the_fixture_is_measured` (`_meta` has the five keys and `source == "scripts/extract_wp51_truth.do"`; every group of the table is present).
- `::TestSplitStatements::test_lines_offsets_and_masks` (inline rows: `///` join, `/* */` across lines, nested comment, `#delimit ;` with two statements on one line, mata block skipped, string with `//`), `::TestStripPrefixes::test_command_position` (inline rows: `qui: tw`, `cap noi`, `frame default:`, `version 19:`, `} else`, `if c(N) > 0 line`, `if x {`, `frame change x` stops at `frame`), `::TestRewriteLine::test_one_statement_and_no_newline` (`"a\nb"` and `"a\rb"` raise ValueError; `rewrite_line("scatter mpg weight\r\n").text == "dash scatter mpg weight\r\n"` and `"...\n"` likewise, P4-15; events on line 1), `::TestHelpers::test_delimit_mode` (`"#delimit ;\r"` gives `";"`), `::test_block_kind` (java included), `::test_is_end` (`"end\r"` True), `::test_word`, `::test_if_command`, `::test_program_name` (`program zz`, `program define zz, rclass`, `capture program drop zz` → None at the command position of `program drop`, `program dir` → None, `program list zz` → None; each program and define spelling from the fixture), `::test_match` (a twoway span with no argument and `tw clear`/`two build`/`graph twoway notebook` give None, P4-14).
- `::TestStdlibOnly::test_module_level_imports_are_stdlib` (AST: every top-level `import`/`from` names a module in `sys.stdlib_module_names`), `::test_importing_loads_no_ipython` (a subprocess `sys.executable -I -c` that imports `dash_magic` from the repo root and prints the loaded modules whose top name is in `{"IPython", "pystata", "bokeh", "numpy", "pandas"}`: prints `[]`).
- `test/test_function_test_map.py::test_every_dash_magic_function_names_its_test`.
- `test/test_fixtures_are_committed.py::test_the_table_lists_every_fixture` (and the generator-name test) -- red at the base once the two fixtures exist and before their `GENERATORS` rows (R1-5); green after 51-03-01 adds the rows.
- NB-2 (51-03-05): new TSV rows of families `skip-export`, `skip-combine`, `skip-save`, `skip-display`, `untouched` and row `blocks-5`; the four groups added to `test_group`; `test/test_program_coverage_map.py` lists (TR-51-03.9) -- red because `_dash_skip.ado` does not exist and the skip branch writes no `_dash_skip <n> `.
- cscript: Q5103-1, Q5103-2 (NB-1), Q5103-3, Q5103-4, Q5103-5 (NB-2).  Q5103-1/2 check Stata and dash, not the rewriter, so they pass at the base too: they are guards, run before each commit.  Q5103-3..5 fail at the base (no `_dash_skip`).

**TSV rows** (`¦` separates the columns here; write tabs).  NB-1:

```
words-1 ¦ words ¦ auto ¦ 0 ¦ twoway scatter mpg weight ¦ dash scatter mpg weight ¦ 1:rewritten:twoway
words-2 ¦ words ¦ auto ¦ 0 ¦ tw scatter mpg weight || lfit mpg weight ¦ dash scatter mpg weight || lfit mpg weight ¦ 1:rewritten:tw
words-3 ¦ words ¦ auto ¦ 0 ¦ graph twoway scatter mpg weight ¦ dash scatter mpg weight ¦ 1:rewritten:graph twoway
words-4 ¦ words ¦ auto ¦ 0 ¦ gr  tw line mpg weight ¦ dash line mpg weight ¦ 1:rewritten:gr  tw
words-5 ¦ words ¦ auto ¦ 0 ¦ twoway(scatter mpg weight) ¦ dash (scatter mpg weight) ¦ 1:rewritten:twoway
words-6 ¦ words ¦ auto ¦ 0 ¦ two (scatter mpg weight) (lfit mpg weight) ¦ dash (scatter mpg weight) (lfit mpg weight) ¦ 1:rewritten:two
refused-1 ¦ refused ¦ auto ¦ 199 ¦ twow scatter mpg weight ¦ = ¦ -
refused-2 ¦ refused ¦ auto ¦ 199 ¦ gra twoway scatter mpg weight ¦ = ¦ -
refused-3 ¦ refused ¦ auto ¦ 199 ¦ TWOWAY scatter mpg weight ¦ = ¦ -
refused-4 ¦ refused ¦ auto ¦ 199 ¦ Scatter mpg weight ¦ = ¦ -
refused-5 ¦ refused ¦ auto ¦ ! ¦ twoway twoway scatter mpg weight ¦ = ¦ -
refused-6 ¦ refused ¦ auto ¦ - ¦ scatter ¦ = ¦ -
refused-7 ¦ refused ¦ auto ¦ ! ¦ twoway ¦ = ¦ -
refused-8 ¦ refused ¦ auto ¦ ! ¦ tw clear ¦ = ¦ -
refused-9 ¦ refused ¦ auto ¦ ! ¦ twoway Twoway scatter mpg weight ¦ = ¦ -
refused-10 ¦ refused ¦ auto ¦ ! ¦ graph twoway build ¦ = ¦ -
shortcut-1 ¦ shortcut ¦ auto ¦ 0 ¦ scatter mpg weight ¦ dash scatter mpg weight ¦ 1:rewritten:scatter
shortcut-2 ¦ shortcut ¦ auto ¦ 0 ¦ sc mpg weight, msymbol(oh) ¦ dash sc mpg weight, msymbol(oh) ¦ 1:rewritten:sc
shortcut-3 ¦ shortcut ¦ auto ¦ 0 ¦ line mpg weight, sort ¦ dash line mpg weight, sort ¦ 1:rewritten:line
shortcut-4 ¦ shortcut ¦ ts ¦ 0 ¦ tsline mpg ¦ dash tsline mpg ¦ 1:rewritten:tsline
shortcut-5 ¦ shortcut ¦ ts ¦ 0 ¦ tsrline mpg price ¦ dash tsrline mpg price ¦ 1:rewritten:tsrline
options-1 ¦ options ¦ auto ¦ 0 ¦ twoway scatter mpg weight, name(g1) ¦ dash scatter mpg weight, name(g1) ¦ 1:rewritten:twoway
options-2 ¦ options ¦ auto ¦ 0 ¦ scatter mpg weight, nodraw ¦ dash scatter mpg weight, nodraw ¦ 1:rewritten:scatter
options-3 ¦ options ¦ auto ¦ 0 ¦ tw scatter mpg weight, sav(fig1, replace) ¦ dash scatter mpg weight, sav(fig1, replace) ¦ 1:rewritten:tw
prefix-1 ¦ prefix ¦ auto ¦ 0 ¦ quietly twoway scatter mpg weight ¦ quietly dash scatter mpg weight ¦ 1:rewritten:twoway
prefix-2 ¦ prefix ¦ auto ¦ 0 ¦ qui: tw scatter mpg weight ¦ qui: dash scatter mpg weight ¦ 1:rewritten:tw
prefix-3 ¦ prefix ¦ auto ¦ 0 ¦ capture noisily scatter mpg weight ¦ capture noisily dash scatter mpg weight ¦ 1:rewritten:scatter
prefix-4 ¦ prefix ¦ auto ¦ 0 ¦ cap noi: line mpg weight ¦ cap noi: dash line mpg weight ¦ 1:rewritten:line
prefix-5 ¦ prefix ¦ auto ¦ 0 ¦ frame default: twoway scatter mpg weight ¦ frame default: dash scatter mpg weight ¦ 1:rewritten:twoway
prefix-6 ¦ prefix ¦ auto ¦ 0 ¦ version 19: scatter mpg weight ¦ version 19: dash scatter mpg weight ¦ 1:rewritten:scatter
prefix-7 ¦ prefix ¦ auto ¦ 0 ¦ quietly {\n    twoway scatter mpg weight\n} ¦ quietly {\n    dash scatter mpg weight\n} ¦ 2:rewritten:twoway
prefix-8 ¦ prefix ¦ auto ¦ 190 ¦ bysort foreign: twoway scatter mpg weight ¦ = ¦ -
continuation-1 ¦ continuation ¦ auto ¦ 0 ¦ twoway scatter mpg weight ///\n    || line mpg weight ¦ dash scatter mpg weight ///\n    || line mpg weight ¦ 1:rewritten:twoway
continuation-2 ¦ continuation ¦ auto ¦ 0 ¦ scatter mpg weight ///\n    , title(x) || ///\nline mpg weight ¦ dash scatter mpg weight ///\n    , title(x) || ///\nline mpg weight ¦ 1:rewritten:scatter
comment-1 ¦ comment ¦ auto ¦ 0 ¦ * twoway scatter mpg weight ¦ = ¦ -
comment-2 ¦ comment ¦ auto ¦ 0 ¦ // twoway scatter mpg weight ¦ = ¦ -
comment-3 ¦ comment ¦ auto ¦ 0 ¦ scatter mpg weight // twoway is drawn ¦ dash scatter mpg weight // twoway is drawn ¦ 1:rewritten:scatter
comment-4 ¦ comment ¦ auto ¦ 0 ¦ /* twoway scatter\nmpg weight */ display 1 ¦ = ¦ -
comment-5 ¦ comment ¦ auto ¦ 0 ¦ /* note */ twoway scatter mpg weight ¦ /* note */ dash scatter mpg weight ¦ 1:rewritten:twoway
comment-6 ¦ comment ¦ auto ¦ 0 ¦ /* a /* b */ twoway scatter mpg weight */\nscatter mpg weight ¦ /* a /* b */ twoway scatter mpg weight */\ndash scatter mpg weight ¦ 2:rewritten:scatter
comment-7 ¦ comment ¦ auto ¦ 0 ¦ * note ///\nnosuchcmd51 ¦ = ¦ -
comment-8 ¦ comment ¦ auto ¦ 0 ¦ * note ///\ntwoway scatter mpg weight ¦ = ¦ -
string-1 ¦ string ¦ auto ¦ 0 ¦ display "twoway scatter mpg weight" ¦ = ¦ -
string-2 ¦ string ¦ auto ¦ 0 ¦ twoway scatter mpg weight, title("a // b /// c") ¦ dash scatter mpg weight, title("a // b /// c") ¦ 1:rewritten:twoway
string-3 ¦ string ¦ auto ¦ 0 ¦ twoway scatter mpg weight, title(`"say "tw" here"') ¦ dash scatter mpg weight, title(`"say "tw" here"') ¦ 1:rewritten:twoway
string-4 ¦ string ¦ auto ¦ 0 ¦ local c "scatter mpg weight" ¦ = ¦ -
delimit-1 ¦ delimit ¦ auto ¦ 0 ¦ #delimit ;\ntwoway scatter mpg weight\n    , title(x);\n#delimit cr ¦ #delimit ;\ndash scatter mpg weight\n    , title(x);\n#delimit cr ¦ 2:rewritten:twoway
delimit-2 ¦ delimit ¦ auto ¦ 0 ¦ #delimit ;\nsysuse auto, clear; scatter mpg weight;\n#delimit cr\ntw scatter mpg weight ¦ #delimit ;\nsysuse auto, clear; dash scatter mpg weight;\n#delimit cr\ndash scatter mpg weight ¦ 2:rewritten:scatter;4:rewritten:tw
delimit-3 ¦ delimit ¦ auto ¦ 0 ¦ #d ;\n* note\ntwoway scatter mpg weight;\nline mpg weight;\n#d cr ¦ #d ;\n* note\ntwoway scatter mpg weight;\ndash line mpg weight;\n#d cr ¦ 4:rewritten:line
delimit-4 ¦ delimit ¦ auto ¦ 0 ¦ #delimit ;\n* note\nnosuchcmd51;\n#delimit cr ¦ = ¦ -
verbatim-1 ¦ verbatim ¦ auto ¦ 0 ¦ mata:\nline = 3\nend\nscatter mpg weight ¦ mata:\nline = 3\nend\ndash scatter mpg weight ¦ 4:rewritten:scatter
verbatim-2 ¦ verbatim ¦ auto ¦ 0 ¦ python:\nscatter = 1\nline = [scatter]\nend ¦ = ¦ -
verbatim-3 ¦ verbatim ¦ auto ¦ 0 ¦ mata: twoway = 1 ¦ = ¦ -
verbatim-4 ¦ verbatim ¦ none ¦ 0 ¦ input str10 s x\n"twoway" 1\nscatter 2\nend ¦ = ¦ -
verbatim-5 ¦ verbatim ¦ auto ¦ 0 ¦ python: scatter = 2 ¦ = ¦ -
blocks-1 ¦ blocks ¦ auto ¦ 0 ¦ foreach v of varlist mpg price {\n    scatter `v' weight\n} ¦ foreach v of varlist mpg price {\n    dash scatter `v' weight\n} ¦ 2:rewritten:scatter
blocks-2 ¦ blocks ¦ auto ¦ 0 ¦ forvalues i = 1/2 {\n    if `i' == 1 {\n        twoway scatter mpg weight\n    }\n    else {\n        line mpg weight\n    }\n} ¦ forvalues i = 1/2 {\n    if `i' == 1 {\n        dash scatter mpg weight\n    }\n    else {\n        dash line mpg weight\n    }\n} ¦ 3:rewritten:twoway;6:rewritten:line
blocks-3 ¦ blocks ¦ auto ¦ 0 ¦ capture program drop zz51p\nprogram zz51p\n    tw scatter mpg weight\nend\nzz51p ¦ capture program drop zz51p\nprogram zz51p\n    dash scatter mpg weight\nend\nzz51p ¦ 2:program:zz51p
blocks-4 ¦ blocks ¦ auto ¦ 0 ¦ while 0 {\n    scatter mpg weight\n} ¦ while 0 {\n    dash scatter mpg weight\n} ¦ 2:rewritten:scatter
blocks-6 ¦ blocks ¦ auto ¦ 0 ¦ capture program drop zz51r\nprogram define zz51r, rclass\n    twoway scatter mpg weight\nend\nzz51r ¦ capture program drop zz51r\nprogram define zz51r, rclass\n    dash scatter mpg weight\nend\nzz51r ¦ 2:program:zz51r
blocks-7 ¦ blocks ¦ auto ¦ 0 ¦ capture program drop zz51s\nprogram zz51s\n    display 1\nend\nzz51s ¦ = ¦ -
ifelse-1 ¦ ifelse ¦ auto ¦ 0 ¦ if 1 twoway scatter mpg weight ¦ if 1 dash scatter mpg weight ¦ 1:rewritten:twoway
ifelse-2 ¦ ifelse ¦ auto ¦ 0 ¦ if c(N) > 0 scatter mpg weight ¦ if c(N) > 0 dash scatter mpg weight ¦ 1:rewritten:scatter
ifelse-3 ¦ ifelse ¦ auto ¦ 0 ¦ if 0 display 1\nelse line mpg weight ¦ if 0 display 1\nelse dash line mpg weight ¦ 2:rewritten:line
ifelse-4 ¦ ifelse ¦ auto ¦ 0 ¦ if 0 {\n}\nelse scatter mpg weight ¦ if 0 {\n}\nelse dash scatter mpg weight ¦ 3:rewritten:scatter
ifelse-5 ¦ ifelse ¦ auto ¦ 0 ¦ if "a" == "a" sc mpg weight ¦ if "a" == "a" dash sc mpg weight ¦ 1:rewritten:sc
ifelse-6 ¦ ifelse ¦ auto ¦ 0 ¦ local line 1\nif `line' == 1 line mpg weight ¦ local line 1\nif `line' == 1 dash line mpg weight ¦ 2:rewritten:line
ifelse-7 ¦ ifelse ¦ auto ¦ 0 ¦ if 1 {\n    tw scatter mpg weight\n} ¦ if 1 {\n    dash scatter mpg weight\n} ¦ 2:rewritten:tw
dofile-1 ¦ dofile ¦ auto ¦ - ¦ do "zz51.do" ¦ = ¦ 1:do-file:do
dofile-2 ¦ dofile ¦ auto ¦ - ¦ quietly run zz51 ¦ = ¦ 1:do-file:run
dofile-3 ¦ dofile ¦ auto ¦ - ¦ include zz51.do ¦ = ¦ 1:do-file:include
mixed-1 ¦ mixed ¦ none ¦ 0 ¦ sysuse auto, clear\ntwoway scatter mpg weight || lfit mpg weight, title("Mileage")\nsummarize mpg ¦ sysuse auto, clear\ndash scatter mpg weight || lfit mpg weight, title("Mileage")\nsummarize mpg ¦ 2:rewritten:twoway
crlf-1 ¦ crlf ¦ auto ¦ 0 ¦ mata:\r\nline = 3\r\nend\r\nscatter mpg weight ¦ mata:\r\nline = 3\r\nend\r\ndash scatter mpg weight ¦ 4:rewritten:scatter
crlf-2 ¦ crlf ¦ auto ¦ 0 ¦ #delimit ;\r\ntwoway scatter mpg weight;\r\n#delimit cr\r\nline mpg weight ¦ #delimit ;\r\ndash scatter mpg weight;\r\n#delimit cr\r\ndash line mpg weight ¦ 2:rewritten:twoway;4:rewritten:line
crlf-3 ¦ crlf ¦ auto ¦ - ¦ tw scatter mpg weight\rline mpg weight\r\n ¦ dash scatter mpg weight\rdash line mpg weight\r\n ¦ 1:rewritten:tw;2:rewritten:line
```

Rows changed or added by the Phase 4 review: `blocks-3` (its event is now `program`, P4-9), `blocks-6`, `blocks-7` (P4-9), `refused-7`..`refused-10` (P4-14, R2-9), `crlf-1`..`crlf-3` (P4-15, R2-10; crlf-3's lone `\r` is not run in Stata, parity `-`).  The rows use the default `first_line=1`; `test_first_line_shifts_lines_and_skip_numbers` covers `first_line=2` on every row.

NB-2 (51-03-05 adds; `expor` rows follow the fixture: if it refuses `expor`, the row's input uses `export`):

```
skip-export-1 ¦ skip-export ¦ auto ¦ 0 ¦ scatter mpg weight\ngraph export zz51.png, replace ¦ dash scatter mpg weight\n_dash_skip 2 graph export zz51.png, replace ¦ 1:rewritten:scatter;2:skipped-export:graph export
skip-export-2 ¦ skip-export ¦ auto ¦ 0 ¦ twoway scatter mpg weight\ngr expor zz51.png, replace ¦ dash scatter mpg weight\n_dash_skip 2 gr expor zz51.png, replace ¦ 1:rewritten:twoway;2:skipped-export:gr expor
skip-export-3 ¦ skip-export ¦ auto ¦ 0 ¦ capture graph export zz51.png, replace ¦ capture _dash_skip 1 graph export zz51.png, replace ¦ 1:skipped-export:graph export
skip-export-4 ¦ skip-export ¦ auto ¦ 0 ¦ scatter mpg weight\nquietly graph export zz51.png, ///\n    replace ¦ dash scatter mpg weight\nquietly _dash_skip 2 graph export zz51.png, ///\n    replace ¦ 1:rewritten:scatter;2:skipped-export:graph export
skip-export-5 ¦ skip-export ¦ auto ¦ ! ¦ graph expo zz51.png ¦ = ¦ -
skip-export-6 ¦ skip-export ¦ auto ¦ - ¦ graph export zz51a.png, replace\nnosuchcmd51\ngraph export zz51b.png, replace ¦ _dash_skip 1 graph export zz51a.png, replace\nnosuchcmd51\n_dash_skip 3 graph export zz51b.png, replace ¦ 1:skipped-export:graph export;3:skipped-export:graph export
skip-combine-1 ¦ skip-combine ¦ auto ¦ 0 ¦ scatter mpg weight, name(g1)\nscatter price weight, name(g2)\ngraph combine g1 g2 ¦ dash scatter mpg weight, name(g1)\ndash scatter price weight, name(g2)\n_dash_skip 3 graph combine g1 g2 ¦ 1:rewritten:scatter;2:rewritten:scatter;3:skipped-combine:graph combine
skip-combine-2 ¦ skip-combine ¦ auto ¦ ! ¦ graph comb g1 g2 ¦ = ¦ -
skip-save-1 ¦ skip-save ¦ auto ¦ 0 ¦ twoway scatter mpg weight\ngraph save zz51.gph, replace ¦ dash scatter mpg weight\n_dash_skip 2 graph save zz51.gph, replace ¦ 1:rewritten:twoway;2:skipped-save:graph save
skip-display-1 ¦ skip-display ¦ auto ¦ 0 ¦ scatter mpg weight, name(g1)\ngraph display g1 ¦ dash scatter mpg weight, name(g1)\n_dash_skip 2 graph display g1 ¦ 1:rewritten:scatter;2:skipped-display:graph display
blocks-5 ¦ blocks ¦ auto ¦ 0 ¦ capture program drop zz51q\nprogram zz51q\n    scatter mpg weight\n    graph export zz51.png, replace\nend\nzz51q ¦ capture program drop zz51q\nprogram zz51q\n    dash scatter mpg weight\n    _dash_skip 0 graph export zz51.png, replace\nend\nzz51q ¦ 2:program:zz51q skips
untouched-1 ¦ untouched ¦ auto ¦ 0 ¦ graph dir ¦ = ¦ -
untouched-2 ¦ untouched ¦ auto ¦ 0 ¦ graph bar mpg, over(foreign) ¦ = ¦ -
untouched-3 ¦ untouched ¦ auto ¦ 0 ¦ graph drop _all ¦ = ¦ -
```

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| rewrite of every family; invariants on every row | pytest `TestRows`, `TestInvariants` (unmarked, stdlib) | dash_magic_rewrite.tsv | make test, test-dev, CI |
| word sets equal Stata's | pytest `TestTheTableFollowsStata` | wp51_command_words_truth.json | make test, test-dev, CI |
| splitter, prefixes, helpers, line form | pytest `TestSplitStatements`, `TestStripPrefixes`, `TestHelpers`, `TestRewriteLine` | inline rows | make test |
| no IPython at import | pytest `TestStdlibOnly` | -- | make test, CI |
| every function mapped | pytest `test_every_dash_magic_function_names_its_test` | -- | make test |
| Stata runs the originals, dash the rewrites | cscript Q5103-1, Q5103-2 | TSV, fixture | cert |
| `_dash_skip` changes nothing but records its line; after an error only the skips that ran | cscript Q5103-3, Q5103-4, Q5103-5 | fixture | cert |
| fixtures registered | pytest test_fixtures_are_committed.py (R1-5) | GENERATORS | make test |
| shipped and covered | pytest test_packaging, test_program_coverage_map, test_pkg_metadata, test_installed_layout | dash.pkg | make test |

Acceptance criteria:
- **AC-51-03.1** Every fixture spelling in a drawing group that Stata accepts (rc 0 and a graph in `graph dir`) is rewritten, every refused one is not, and Q5103-2 shows dash accepts each rewrite.
- **AC-51-03.2** Every TSV row gives its expected text and events; line count, edit shape, kept bytes, no `dash twoway` in any case, idempotence and the `first_line=2` shift hold on every row.
- **AC-51-03.3** Q5103-1 passes for every row with a parity value, leaves no Stata graph after a rewritten row, and leaves `$dash__nbskip` holding exactly the row's skip lines.
- **AC-51-03.4** `_dash_skip <n>` returns rc 0 with no output, changes nothing but `$dash__nbskip` (to which it appends `n` unless `n` is 0), and after an error the global holds only the skips that ran (Q5103-3/4/5); it is shipped and in the coverage map.

## Tasks

**Commit boundary.**  NB-1: 51-03-01 (no commit), 51-03-02 (no commit), 51-03-03 (no commit), 51-03-04 (commit `Rewrite the twoway commands of a notebook cell to dash (WP-51 NB-1)`).  NB-2: 51-03-05 (no commit), 51-03-06 (commit `Skip graph export, combine, save and display in a cell dash draws (WP-51 NB-2)`).  51-03-07 checks.

```xml
<task type="auto" id="51-03-01">
  <name>Measure command words; write NB-1 failing tests</name>
  <files>scripts/extract_wp51_truth.do, test/test_dash_magic_rewrite.py, test/fixtures/dash_magic_rewrite.tsv</files>
  <action><![CDATA[Read .ultraplan/research/trial-run.md (M7, M8). Create scripts/extract_wp51_truth.do exactly as "Stata truth" says (frame of scripts/extract_zero_obs_truth.do; every group and probe of the table; JSON shape; <work> kept literal in cmd). Run it twice through `DASH_REPO=$WT sh $WT/scripts/stata_slot.sh <scratch>/x51 $WT/scripts/extract_wp51_truth.do`; compare the two files (ignoring _meta.extracted); `git -C $WT add -f test/fixtures/wp51_command_words_truth.json`. Write <scratch>/51-03-sets.txt: for each group, the accepted words by the table's rule (rc 0 AND the effect, P4-3; list beside each group any word with rc 0 but no effect, such as `l`), and check the by.* probes are 190 and every case.* probe is refused (else stop and report). Add to `GENERATORS` in test/test_fixtures_are_committed.py `"wp51_command_words_truth.json": "scripts/extract_wp51_truth.do"` and, once the TSV exists, `"dash_magic_rewrite.tsv": HAND_WRITTEN` (R1-5). Create test/fixtures/dash_magic_rewrite.tsv with the header and the NB-1 rows of "TDD test stubs" (tabs; escapes per TR-51-03.6; if the fixture refuses a spelling a row uses, report it before changing the row) and `git add -f` it. Create test/test_dash_magic_rewrite.py with every NB-1 class of "TDD test stubs" (a reader `_rows()` that decodes the TSV and fails on an unknown escape; `sys.path.insert(0, ROOT)` then `import dash_magic`). Add DASH_MAGIC_FUNCTIONS = {} to test/function_test_map.py and test_every_dash_magic_function_names_its_test to test/test_function_test_map.py (TR-51-03.7). Run on the unmodified tree; save the output to <scratch>/51-03-01-failure.txt. No commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_function_test_map.py -q -n0 -> test_dash_magic_rewrite.py errors at collection with "ModuleNotFoundError: No module named 'dash_magic'" and test_every_dash_magic_function_names_its_test fails (no dash_magic.py); /opt/anaconda3/bin/python3 -m pytest test/test_fixtures_are_committed.py -q -n0 -> pass (both rows present); the fixture has 282 probe keys plus _meta (Stata truth's sum); every `capture.*` key's cmd holds two lines and every `program*.*` key's four; the failure and sets files exist]]></verify>
  <done>The command-word fixture is measured and NB-1's tests fail on the unmodified tree.</done>
</task>

<task type="auto" id="51-03-02">
  <name>Write the statement splitter and prefix stripper</name>
  <files>dash_magic.py</files>
  <action><![CDATA[Create dash_magic.py: a module docstring naming WP-51, NB-1, PD-51.4 (stdlib only at module level) and the interface; `import re` and `from dataclasses import dataclass`; Statement, Event, RewriteResult and EVENT_KINDS (TR-51-03.1); the word sets of TR-51-03.3 copied from <scratch>/51-03-sets.txt (NB-1's groups only), each a frozenset with the "# measured:" comment; _delimit_mode, _block_kind, _is_end (both treating a trailing `\r` as a blank, P4-15), _word, _if_command (the operand rule of D-51-03.d), _program_name (D-51-03.j, with _PROGRAM_WORDS and _DEFINE_WORDS from the sets file), strip_prefixes (D-51-03.d) and split_statements (D-51-03.e, with `\r\n`, `\r` and `\n` as line ends and every byte kept). Fill DASH_MAGIC_FUNCTIONS for each function with its test node in test/test_dash_magic_rewrite.py.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py -q -n0 -k "SplitStatements or StripPrefixes or StdlibOnly or (Helpers and not test_match)" -> all pass, test_program_name and the `\r` rows of test_delimit_mode and test_is_end included]]></verify>
  <done>Statements, masks and command positions are found as D-51-03.d/e say.</done>
</task>

<task type="auto" id="51-03-03">
  <name>Write the rewrite rules and line form</name>
  <files>dash_magic.py, dash.pkg, test/test_packaging.py</files>
  <action><![CDATA[Add _DASH_SUBCOMMANDS and _match (D-51-03.c: twoway span, graph+twoway span, shortcut insertion, the boundary set end/blank/(/,/|, no rewrite without an argument or before a dash subcommand word (P4-14), the never-dash-twoway guard compared case-insensitively), the do-file detection (D-51-03.f), rewrite_cell(text, *, first_line=1) (split, strip_prefixes, _match per statement, program bodies by D-51-03.j with one `program` event, event lines counted from first_line (D-51-03.l), events by offset, replacements right to left) and rewrite_line (D-51-03.g, keeping a trailing line end). Complete DASH_MAGIC_FUNCTIONS. Add `f dash_magic.py` to dash.pkg after `f dash_setup_lib.py`; add "dash_magic.py" to SHIPPED_SOURCES and _PACKAGE_FILES in test/test_packaging.py with "# WP-51 NB-1".]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_function_test_map.py test/test_packaging.py test/test_pkg_metadata.py test/test_installed_layout.py -q -n0 -> all pass]]></verify>
  <done>Every NB-1 row, invariant and fixture group passes, and dash_magic.py ships.</done>
</task>

<task type="auto" id="51-03-04">
  <name>Run NB-1 parity in Stata; commit</name>
  <files>test/test_wp51_truth.cscript, CHANGELOG.md</files>
  <action><![CDATA[Add the S03 helpers (top-level python: block with _w51_s03_rows and _w51_s03_spellings; programs _w51_s03_data and _w51_s03_inc) directly above the first S03 header, and the block `* ==== S03 NB-1: rewritten cells run in Stata and in dash ====` with Q5103-1 and Q5103-2 ("Stata truth"), in the BRIEF block form with WP51_ONLY/w51_run. Run it through the two-line driver with WP51_ONLY=S03. If comment-6, comment-7, comment-8 or delimit-4 fails on the ORIGINAL side, Stata lexes differently from D-51-03.e: follow Stata in split_statements, fix the row, and record a "Flipped:" line. A row whose ORIGINAL fails for a reason unrelated to the rule it tests (for example Stata refusing `else` on the line after `}` in ifelse-4) is a bad row: rewrite the row to test the same rule in a form Stata accepts, and name it in the hand-back. Any other failure is a rewriter or dash defect: fix the code (a dash refusal of a rewrite Stata accepts: stop and report). Add NB-1's CHANGELOG line (TR-51-03.10). Then: `git -C $WT pull --ff-only . main`; `node .gitnexus/run.cjs detect-changes --scope all --repo .` (rerun if partial or truncated; name HIGH, CRITICAL or UNKNOWN in the hand-back); commit with body lines `Regression: test/test_dash_magic_rewrite.py::TestRows::test_family -- failed at <base sha> with ModuleNotFoundError: No module named 'dash_magic'` and `Fixture: test/fixtures/wp51_command_words_truth.json (scripts/extract_wp51_truth.do)`; grep the message for claude|anthropic before and after.]]></action>
  <verify><![CDATA[the cscript log shows "Q5103-1 PASS" and "Q5103-2 PASS" (rows blocks-3/6/7, refused-7..10 and crlf-1/2 included) and its ALL CHECKS line; /opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_function_test_map.py test/test_packaging.py test/test_cscript_hygiene.py test/test_fixtures_are_committed.py -q -n0 -> pass (R1-5); subject ends "(WP-51 NB-1)"; grep -ci 'claude\|anthropic' on the message -> 0]]></verify>
  <done>NB-1 is committed with its fixture, rows and Stata parity.</done>
</task>

<task type="auto" id="51-03-05">
  <name>Write NB-2 failing tests</name>
  <files>test/fixtures/dash_magic_rewrite.tsv, test/test_dash_magic_rewrite.py, test/test_program_coverage_map.py</files>
  <action><![CDATA[Append the NB-2 rows of "TDD test stubs" to the TSV (skip-export-6 and blocks-5 included). Add the groups export, combine, save and display to TestTheTableFollowsStata::test_group (each the product of _GRAPH_WORDS and its set; an accepted skip probe's cmd gets `_dash_skip 1 ` inserted by rewrite_line). Change _ADO_FILES in test/test_program_coverage_map.py and ADO_FILES in scripts/measure_stata_coverage.py (TR-51-03.9) and add the "_dash_skip.ado" COVERAGE entry with Q5103-3..5 (TR-51-03.7). Add the S03 NB-2 block (Q5103-3, Q5103-4, Q5103-5) and the _w51_s03_skips helper above the first S03 header, and the `$dash__nbskip` comparison of Q5103-1 (W51S03_SKIPS_<k>). Run on the tree 51-03-04 left; save to <scratch>/51-03-05-failure.txt. No commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_program_coverage_map.py -q -n0 -> the skip-* and blocks-5 rows of test_family, test_group[export|combine|save|display] and the coverage tests that read _dash_skip.ado FAIL; the WP51_ONLY=S03 run shows Q5103-3, Q5103-4 and Q5103-5 FAIL (unrecognized command: _dash_skip)]]></verify>
  <done>NB-2's tests fail before the skip exists and are saved.</done>
</task>

<task type="auto" id="51-03-06">
  <name>Add _dash_skip and skip rules; commit</name>
  <files>_dash_skip.ado, dash_magic.py, dash.pkg</files>
  <action><![CDATA[Create _dash_skip.ado exactly as TR-51-03.4. Add _EXPORT_WORDS, _COMBINE_WORDS, _SAVE_WORDS, _DISPLAY_WORDS from the fixture and the skip branch of _match (insert `_dash_skip {n} ` at the graph word; rewrite_cell fills `{n}` with the event's line counted from first_line, or `0` inside a program body, where the body's skip makes the program event's detail `<name> skips` and no skip event; kinds skipped-export|combine|save|display; detail = the two words as typed; D-51-03.j/k). Add `f _dash_skip.ado` to dash.pkg after `f dash_magic.py`; add "_dash_skip.ado" to SHIPPED_SOURCES and _PACKAGE_FILES (# WP-51 NB-2). Run the S03 NB-1 and NB-2 blocks (WP51_ONLY=S03), test_dash_magic_rewrite.py, test_program_coverage_map.py, test_packaging.py, test_function_test_map.py, test_no_orphans.py, test_installed_layout.py. Add NB-2's CHANGELOG line. Then the pull, detect-changes and message grep of 51-03-04; commit with `Regression: test/test_dash_magic_rewrite.py::TestRows::test_family[skip-export] -- failed at <NB-1 sha> with <text>` and `Flipped: test/test_program_coverage_map.py::TestTheMapCoversEveryUnit::test_the_map_names_no_other_file -- _dash_skip.ado is a new shipped source`.]]></action>
  <verify><![CDATA[cscript log: "Q5103-1 PASS" .. "Q5103-5 PASS"; /opt/anaconda3/bin/python3 -m pytest test/test_dash_magic_rewrite.py test/test_program_coverage_map.py test/test_packaging.py test/test_function_test_map.py test/test_no_orphans.py test/test_installed_layout.py -q -n0 -> pass; subject ends "(WP-51 NB-2)"; grep count 0]]></verify>
  <done>Skipped graph commands run as _dash_skip and NB-2 is committed.</done>
</task>

<task type="auto" id="51-03-07">
  <name>Check the section end to end</name>
  <files>none</files>
  <action><![CDATA[Run the development interpreter -m pytest test/test_dash_magic_rewrite.py -q -n0 (the the package manager tier, no IPython) and the same file under /opt/anaconda3/bin/python3; run test_cscript_hygiene.py; re-run the S03 blocks once. Grep dash_magic.py and _dash_skip.ado for `/Users/|/home/|billy` (R2-18): expect no match. Write <scratch>/51-03-handback.txt naming: the union-merged hunks (function_test_map.py DASH_MAGIC_FUNCTIONS, program_coverage_map.py, CHANGELOG, and test/test_wp51_truth.cscript's S03 helpers and blocks, which sit above 51-04's S04 blocks, R1-3), the word sets measured (with any word beyond M2's list, P4-3), the `program` event's detail form (`<name>` or `<name> skips`, D-51-03.j) for 51-05, and the detect-changes risks.]]></action>
  <verify><![CDATA[both interpreters pass test_dash_magic_rewrite.py; hygiene passes; the S03 blocks PASS; the hand-back file exists]]></verify>
  <done>Both commits are green together under both test interpreters.</done>
</task>
```

## Section completion criteria

- Two commits `(WP-51 NB-1)`, `(WP-51 NB-2)` on `wp51-s03`, each with its CHANGELOG line.
- `wp51_command_words_truth.json` committed by its script and read by `TestTheTableFollowsStata`; the TSV committed with `-f`; both in `GENERATORS`.
- `dash_magic.py` (with `first_line`, the `program` event, the P4-14 and P4-15 rules) and `_dash_skip.ado` (recording `<n>` in `$dash__nbskip`) shipped (`dash.pkg`), mapped (`DASH_MAGIC_FUNCTIONS`, `COVERAGE`), and `scripts/measure_stata_coverage.py` in step.
- Q5103-1..5 pass under the console binary.

## Notes

- **Traps.**
  1. `l`, `li` are `list`; `graph d`/`de` are `graph describe`, `graph di`/`dir` may be `graph dir`; `sca` may be `scalar`: only the effect checks tell a spelling apart, never rc 0 alone.
  2. Macros (`` `v' ``) stay in `masked`; a compound quote opens only with `` `" ``.
  3. `masked` must have the statement's length, or every offset is wrong.
  4. A word set copied from memory instead of the fixture fails `TestTheTableFollowsStata`; never edit the fixture by hand.
  5. Parity rows that write files (`fig1.html`, `zz51.png`) run in `` `w51_work'/s03 ``, never in `test/`.
  6. No test scans shipped files for paths (R2-18; test_private_files.py checks file modes, links and preview pruning, not contents); 51-03-07 greps `dash_magic.py` and `_dash_skip.ado` for `/Users/|/home/|billy` (expect none).
  7. `include` inside the helper program runs the row in the program's local scope, as pystata runs a cell at the interactive level; rows must not rely on caller locals.
  8. The `program` and `program_define` probes define a program from a file `include`d inside `_zz51_probe`.  If every one of them returns nonzero, the include-from-a-program route is the cause, not the spellings: run those two groups from the do-file's top level (a loop outside `_zz51_probe`, same log and effect rule) and say so in the hand-back.
  9. `program dr zz` (an abbreviated `drop`) is read as a definition of `dr` (D-51-03.j names only `dir`, `drop`, `list`, `_all`): its following lines count as a body up to the next `end`, so their skips are written `_dash_skip 0` and get no per-line note.  Rewriting is unchanged; only the notes differ.  Do not widen the rule without a fixture row.
  10. `$dash__nbskip` is a global: Q5103-1, -3, -4 and -5 clear it before each run they check.
- **Phase 4 review (18nov2026) applied here:** P4-1 (D-51-03.l, `first_line`), P4-2 (D-51-03.k, TR-51-03.4, Q5103-1/3/4/5), P4-3 and A-51-03.1 (D-51-03.b, Stata truth's effect kinds, the `capture` and `case` probes), P4-9 (D-51-03.j, `program` kind, rows blocks-3/5/6/7), P4-14 with R2-9 (D-51-03.c, `_DASH_SUBCOMMANDS`, rows refused-7..10, `(?i)` in test_no_dash_twoway), P4-15 (D-51-03.e/g, rows crlf-1..3, `\r` escape), R1-3 (Dependencies; the truth script is union-merged), R1-5 (GENERATORS rows), R1-9 (D-51-03.b's last sentence), R2-18 (trap 6), R2-19 (`SHIPPED_SOURCES` at :52).
- **Merge rules touched:** R1 (S03 blocks; union-merged with 51-04's S04 blocks in batch 51.1, S03 first), R6 (`_dash_skip` `version 19`, COVERAGE, `_ADO_FILES`, DASH_MAGIC_FUNCTIONS), R7 (fixture), R9, R10.
- **GitNexus.**  The new module has no callers.  Before editing, run `impact` on `inventory` and `ado_programs` (scripts/measure_stata_coverage.py), `parse_pkg_files` and `_required_runtime_files` (test/test_packaging.py), and `test_every_dash_setup_lib_function_names_its_test`; `.ado` callers of `_dash_skip` are none by design (text search confirms).
- **Commit-body lines:** `Regression: test/test_dash_magic_rewrite.py::TestRows::test_family -- failed at <base sha> with ModuleNotFoundError: No module named 'dash_magic'`; `Fixture: test/fixtures/wp51_command_words_truth.json (scripts/extract_wp51_truth.do)`; `Flipped: test/test_program_coverage_map.py::TestTheMapCoversEveryUnit::test_the_map_names_no_other_file -- _dash_skip.ado is a new shipped source`.

### Proposed index amendments

- **A-51-03.1 (M2, PD-51.3).**  *Accepted as index P4-3 (with the effect rule for every group, `capture` included).*  Probe every prefix of `scatter`, `line`, `tsline`, `tsrline`, and rewrite every one Stata draws (D-51-03.b), since M3 and PRD §8 require every form Stata accepts as twoway to be drawn by dash; M2's list names only `scatter`/`sc`/`line`/`tsline`/`tsrline`.
- **A-51-03.2 (R6).**  *Accepted (index manifest Owns additions).*  `scripts/measure_stata_coverage.py`'s `ADO_FILES` must gain `_dash_skip.ado` with `_ADO_FILES` (or `test_the_measurement_script_finds_the_same_units` fails); `test/test_no_orphans.py`'s list must not (`_dash_skip` is not reached from dash).
- **A-51-03.3 (51-03 Owns).**  *Accepted (index manifest Owns additions); R1-5 adds `test/test_fixtures_are_committed.py`'s two `GENERATORS` rows.*  Add `scripts/measure_stata_coverage.py`, `test/test_program_coverage_map.py`, `test/function_test_map.py`, `test/test_function_test_map.py` to 51-03's Owns cell.
- **A-51-03.4 (lint).**  *Accepted, and moved to 51-05 (R1-21): 51-05 adds `dash_magic.py` to `LINT_PATHS`; this section does not edit the Makefile.*  `dash_magic.py` is not in the Makefile's `LINT_PATHS` (51-02 owns the Makefile in this batch; `test/test_repo_hygiene.py:169,180` pins the list).  Add it at WE.
- **A-51-03.5 (D-51-03.f).**  *Replaced by P4-1: `rewrite_cell(..., first_line=2)` numbers the lines itself (D-51-03.l); 51-05 adds nothing to `Event.line`.*  51-05 counts `{lines}` for cell modes from the `%%` line (Event.line + 1); see 51-05's D-51-05.e.
