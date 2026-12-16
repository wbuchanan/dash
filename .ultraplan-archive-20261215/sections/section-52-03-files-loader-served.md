# Section 52-03: The new renderer part and the Stata file set

> Updated 03dec2026 for index.md "Update of 03dec2026" (A-25 to A-36).

> Part of: WP-52 (Groundwork; `graph bar`, `hbar`, `graph dot`) · Items: GW-1, GW-3 (GW-2 deferred, A-25) · Risk: red · Batch: 52.1 · Depends on: 52-01 · Blocks: 52-04, 52-05, 52-06, 52-07, 52-08 · Tasks: 11, 2 commits · Case-id prefix: Q5203

## Overview

**What is missing today.**  dash's renderer is `dash_render.py` (the guards and a loader) and 19 parts, `dash_render_<name>.py`, which the loader runs in one namespace in the order of the tuple `_DASH_RENDER_PARTS`.  None of them is for the graph families, and the maintainer ruled that the new graph types live in new files (M13).  On the Stata side dash is `dash.ado`, `dash_setup.ado`, `_dash_skip.ado` and one Mata file, `dash_parse.mata`, which is found, loaded and repaired as one file (`_dash_require_mata` in `dash.ado`).  A second Mata file is neither loaded nor repaired, and the existing repair would remove its functions.  So none of WP-52's graph code has a place to go.

**What will be true after.**

- **GW-1.**  The renderer has a twentieth part, `dash_render_graph.py`, named in `_DASH_RENDER_PARTS` after `"glyphs"` and before `"axes"` (A-28).  It holds one function, `_dash_family_dispatch(mapper)`, the families' own table of plot types, with no rows yet (A-29).  The drawing code (`_dash_add_glyph` in `dash_render_renderer.py`) looks a plot type up there only when twoway's tables do not hold it, so no family key can replace one of the 44 twoway types.
- **GW-3.**  The families' two Stata files exist, empty but valid: `_dash_graph.ado` and `dash_graph.mata`.  `dash.ado` loads `dash_graph.mata` beside `dash_parse.mata`; a guard in `_dash_graph.ado` (`_dash_require_graph_mata`) repairs it (A-7).  `dash.pkg` ships the three new files.
- **GW-2 (a served dashboard carries the new code) is deferred** while the served application is suspended (U-1, A-25); what its return needs is listed at the end of this file.
- Nothing a user can type changes: no command is added, no page draws differently, and every existing test passes without a change of expectation.

**Test order and commit rule.**  Per item: failing tests first (failure text saved to `<scratch>/52-03-NN-failure.txt`), then the code, then the item's own tests, the cscript block it changed and `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` (A-33), then one commit on `wp52-s03`.  Two commits: GW-1, then GW-3.  No whole suite inside the section.

### Section decisions

- **D-52-03.a to D-52-03.f, D-52-03.h** withdrawn (A-28, A-25, A-26): they ruled on the sibling loader, its registry, the `host` object, the served copy and a test that was deleted on 03dec2026.
- **D-52-03.g  The Mata guard for the new file is a program of its own, in `_dash_graph.ado`.**  `_dash_require_graph_mata` is called first by `_dash_graph`.  Its repair drops every `_dash_*()` function and runs both Mata files again, because `_dash_require_mata`'s own repair (`capture mata: mata drop _dash_*()` in `dash.ado`) removes `dash_graph.mata`'s functions too (A-7).
- **D-52-03.i  The part's file, its row and its `dash.pkg` line land in one commit.**  A row whose file is missing stops every dash command (Evidence E2); a file `dash_render_<name>.py` beside the loader that has no row changes `dash.ado`'s reload key without being run, and fails the existing `test/test_render_parts.py::TestTheFiles::test_they_are_the_loader_then_each_part`.
- **D-52-03.j  The family table is read where a twoway lookup misses, and nowhere else.**  In `_dash_add_glyph`, after `fn = dispatch.get(pt)` finds nothing and before the "no glyph mapper" warning, `fn` is taken from `_dash_family_dispatch(mapper)`.  `_dash_glyph_dispatch`, `_dash_pc_dispatch`, `_dash_plot_type_names()` and `tables/plot_types.tsv` are not edited: they keep meaning twoway's 44 types (A-29).  A family mapper is then called exactly as a two-variable twoway mapper is, `fn(fig, source, yvar, xvar, options, view=view, color_idx=color_idx)`.
- **D-52-03.k  A part is not optional.**  The old plan let a missing second file be skipped in silence.  A part is one of the renderer's files: when it is missing the renderer does not load, and `dash_setup` names the missing file.  Nothing in this section softens that.

## Risk: [red] -- a mistake in the part list or in the drawing lookup affects every existing graph

**Why.**  The loader runs every part for every build, and `_dash_add_glyph` is on the path of every layer of every graph.

**Risk factors.**

- A part reads, while it loads, only what an earlier part defined (Notes, first trap).  A row in the wrong place, or load-time code that reads a later part's name, is a `NameError` that stops every command.
- A row without its file stops every command; `dash.pkg` without the file's line gives an installed copy that cannot draw.
- On a net install the `.py` files are in `PLUS/py` and everything else is filed by first letter (`PLUS/d`, `PLUS/_`).
- `mata drop _dash_*()` in the existing repair removes the new library.
- Several lists of dash's own files are kept by hand (Evidence E7).

**Mitigation.**  The lookup is added on the miss path only, so a twoway type never reaches it.  The output record (`make arch-check-fast`) must be identical after each commit; this section is allowed no difference (A-33).  The existing tests of the loader and of the installed layout run unchanged, and task 52-03-10 installs the package into a scratch PLUS and builds from it.  Trial T-5 of 52-01 (its Stata half: where each new kind of file lands in an installed tree) is read before the Stata files are written; where its report differs from this file, the report wins.

## Dependencies

- **Depends on:** 52-01 (W0: `test/test_wp52_truth.cscript` exists and the CHANGELOG has `### New in WP-52`; trial T-5's Stata half in `.ultraplan/research/trial-run-52.md`).
- **Blocks:** 52-04 (calls `_dash_require_graph_mata`, fills `_dash_graph.ado`), 52-05 (writes the shape engine in `dash_render_graph.py`), 52-06, 52-07 (rows of `_dash_family_dispatch`), 52-08.
- **Parallel batch:** none.  Batch 52.1 is this section alone (A-27).
- **Can run with:** nothing.

## Evidence

Re-read on 03dec2026 at `a744871a`.  Anchors name a function or program and its file; find one with `grep -n "<name>" dash.ado dash_parse.mata dash_render*.py`.

**E1. The parts and the loader** (`dash_render.py`: `_DASH_RENDER_PARTS`, `_dash_render_files`, `_dash_render_part_code`, `_dash_render_load`).  The tuple is a literal of 19 names, `"engine", "core", "formats", "statistics", "options", "scheme", "glyphs", "axes", "text", "legend", "by", "layout", "key", "filters", "expression", "renderer", "notebook", "serve", "main"`, with the comment "A part may read, while it loads, only what an earlier part defines.  A literal, so that dash_setup_lib.py and the tests read it without running this file."  A part is found by name beside the loader, compiled once per interpreter (keyed by its path and the SHA-256 of its bytes) and run in the loader's own namespace:

```python
def _dash_render_load(ns):
    """Run every part, in order, in the namespace *ns* (this file's)."""
    for path in _dash_render_files()[1:]:
        exec(_dash_render_part_code(path), ns)


_dash_render_load(globals())
```

Each part is compiled with `dont_inherit=True`, so each states its own `from __future__ import annotations`.  A part opens with a docstring of this form (`dash_render_glyphs.py`):

```python
"""dash_render_glyphs.py -- a part of dash's renderer: GlyphMapper: one mapper per plot type, and what only the mappers use.

Not a module: dash_render.py runs this file in its own namespace, after the
parts its ``_DASH_RENDER_PARTS`` lists before it (ARCH-7).  A name not
defined here is defined in another part or in dash_render.py.
"""
from __future__ import annotations
```

**E2. A listed part whose file is missing.**  `_dash_render_files` returns the `.py` path unless only the compiled file `dash_render_<name>.pyc` is there.  `_dash_render_part_code` opens the path with `io.open_code`, so a missing file raises `FileNotFoundError` out of `_dash_render_load`: the renderer does not load, in any way it is loaded.  `_dash_render_stamp` raises `OSError` for the same file.  `dash_setup`'s file check (`dash_setup.ado`, the block after "The renderer is dash_render.py and its parts") reads the tuple from the file's text and prints `dash_render.py ..... incomplete` and `not found beside it: <names>`.

**E3. What picks a new part up by itself.**  `_dash_xm_load` (`dash.ado`) keys the loaded renderer on `dash_render.py` and every file matching `dash_render_*.py` beside it:

```
python: _dash_rf = [_dash_rp] + sorted(glob.glob(os.path.join(glob.escape(os.path.dirname(os.path.abspath(_dash_rp))), "dash_render_*.py")))
python: _dash_key = tuple((os.path.realpath(_dash_f), os.stat(_dash_f).st_size, os.stat(_dash_f).st_mtime_ns) for _dash_f in _dash_rf)
```

`dash_setup_lib.render_files` reads the tuple from the loader's text, and `scripts/render_parts.py` is the one reader built on it (the lint target's joined text, the generated tables, the record, the metrics, the function-coverage tools, `scripts/release_verdict.py`, and the tests' `common_helpers._render_files`, `_render_text` and `_copy_renderer`).  `scripts/release_gate.do` lists the parts with `dir ... files "dash_render_*.py"`; `scripts/run_release_gate.sh` and `.github/workflows/pages.yml` copy what `dash.pkg`'s `f` lines name.

**E4. The twoway tables and the lookup** (`dash_render_core.py`: `_dash_glyph_dispatch`, `_dash_pc_dispatch`, `_dash_plot_type_names`; `dash_render_renderer.py`: `_dash_add_glyph`, `_dash_add_pc_glyph`).  `_dash_glyph_dispatch(mapper)` returns `(dispatch, range_dispatch)`, each a dict of plot-type name to bound method (`"bar": mapper.map_bar`).  `_dash_plot_type_names()` reads those two and `_dash_pc_dispatch` with a probe and adds `_DASH_LITERAL_TYPES`; tests read it as "the 44 twoway types".  `_dash_add_glyph` is the only place a layer's type is looked up for drawing (`DashRenderer._add_glyph` calls it); a type no table holds draws nothing:

```python
        fn = dispatch.get(pt)
        if fn is None:
            # Loud, because silence here is how 38 plot types came to be missing
            # from one render mode without anything noticing.
            warnings.warn(
                "dash: no glyph mapper for plot type %r; nothing was drawn for "
                "that layer." % (plot_type,),
                UserWarning,
                stacklevel=2,
            )
            return None
```

and a type the table holds is called as `fn(fig, source, yvar, xvar, options, view=view, color_idx=color_idx, **_jkw)`, where `_jkw` is empty unless the type is in `_DASH_JOIN_TYPES`, `_DASH_RANGEPT_TYPES` or `_DASH_CONTOUR_TYPES` or is `connected`.  `_dash_add_glyph` is defined in a later part than `dash_render_graph.py` will be; that is safe, because a function body reads its names when it is called, after every part has run.

**E5. How a family skeleton makes its mappers** (`dash_render_glyphs.py`, class `GlyphMapper`: `_FIT_ROWS`, `_map_fit`, `_fit_mapper`).  `_FIT_ROWS` is a class attribute, one row per type holding only what differs from the rule.  `_map_fit(self, ptype, compute, fig, source, yvar, xvar, options, view=None, color_idx=0)` is the skeleton.  `_fit_mapper(ptype, compute, summary)` is called in the class body and returns the type's mapper:

```python
        def mapper(self, fig, source, yvar, xvar, options, view=None,
                   color_idx=0):
            return self._map_fit(ptype, compute, fig, source, yvar, xvar,
                                 options, view, color_idx)
        mapper.__name__ = "map_" + ptype
        mapper.__qualname__ = "GlyphMapper.map_" + ptype
```

and the class body binds it: `map_lfit = _fit_mapper("lfit", _fit_lfit, "...")`.  The same form is used by `_fitci_mapper`, `_range_point_mapper`, `_pc_arrow_mapper` and `_variant_mapper`.

**E6. The Mata load and repair** (`dash.ado`: the block before `program define dash`, and `_dash_require_mata`).  The top of the file finds `dash_parse.mata` with `findfile`, else beside `dash.ado`, then:

```
if `"`_dash_matalib'"' != "" {
    capture quietly mata: mata describe _dash_dp_format()
    if _rc capture quietly run "`_dash_matalib'"
}
```

`_dash_require_mata` holds every Mata function `dash.ado` calls in `local _needed`, asks `mata describe` for all of them in one call, and on a failure finds the file the same way and repairs:

```
        capture mata: mata drop _dash_*()
        capture quietly run `"`_src'"'
```

The drop is made only when there is a file to load back from.  If functions are still missing it prints `dash: dash's Mata library could not be loaded.`, `      Missing:<names>`, then either `      dash_parse.mata is not on the ado-path and not beside dash.ado.` or `      dash_parse.mata was found but did not load completely.` with `      It is an older or damaged copy, loaded from <path>` (the path shown `_asis`), then `      Reinstall dash, or run {cmd:dash_setup}.`, and exits 198.  Its comments say the top-of-file block "does not always run before the first command when the file is reached through the ado-path", so the guard, not the block, is what a command relies on.  `dash_parse.mata` opens its code with the line `mata:` and closes it with `end`; it has no `version` line of its own.

**E7. Where dash's own files are listed** (each re-read).

| List | Where | A new part | The two Stata files |
|---|---|---|---|
| `_DASH_RENDER_PARTS` | `dash_render.py` | by hand: the row | -- |
| `f` lines | `dash.pkg` (29 files and 26 schemes today; the renderer's 20 in load order) | by hand | by hand |
| reload key | `_dash_xm_load`, `dash.ado` | by itself (pattern) | -- |
| file check | `dash_setup.ado`; `dash_setup_lib.render_files` | by itself (reads the tuple) | -- |
| `scripts/render_parts.py` and all that reads through it (E3) | scripts, lint, tests' helpers | by itself | -- |
| installed files the release gate looks for | `scripts/release_gate.do` (`foreach f in dash.ado dash_setup.ado dash_parse.mata dash_render.py ... dash_setup_lib.py`); `INSTALLED` in `scripts/release_verdict.py`, which wants a line for each of its names | by itself | by hand, both files together |
| staged copy for the gate; the pages job | `scripts/run_release_gate.sh`; `.github/workflows/pages.yml` | by itself (`dash.pkg`) | by itself (`dash.pkg`) |
| `ADO_FILES`, `MATA_FILES` | `scripts/measure_stata_coverage.py` (`("dash.ado", "dash_setup.ado", "_dash_skip.ado")`, `("dash_parse.mata",)`) | -- | by hand |
| files whose change marks a page "dirty" | `rev_of` in `scripts/arch/record.py`; `DASH_FILES` in `scripts/guide_examples.py` | by itself (pattern) | by hand |
| `LINT_PATHS` | `Makefile` | by itself: the lint target checks the parts as one joined text | -- |

**E8. Existing tests that hold today's behaviour.**  They are run, not edited: `test/test_render_parts.py` (the loader; one test compares the tuple with the `dash_render_*.py` files on disk), `test/test_packaging.py` and `test/test_installed_layout.py` (a staged install draws; they read the renderer's files through `render_parts`), `test/test_every_plot_type_draws.py` (the 44 types), `test/test_mata_library_guard.cscript`.  `test/test_server.py::TestTheServerDispatchesThroughTheSharedTable::test_every_shipped_plot_type_has_a_mapper` compares the `map_*` methods on `GlyphMapper` with the twoway tables; it is untouched here because no method is added, and 52-06 rewrites it to read the family table too when `map_gbar` arrives.

## User stories

- **US-52-03.1**  As a Stata user with existing code, I want everything I draw today to draw exactly as before after dash gains new files, so that updating dash costs me nothing.
- **US-52-03.2, US-52-03.3** withdrawn (A-25): served dashboards; see "Deferred until the served application returns".
- **US-52-03.4**  As a Stata user with existing code, I want `net install` to put every file dash needs in place, so that a new graph type works on an installed copy and not only in the author's folder.

## Business requirements

- **BR-52-03.1** withdrawn (A-25): the same drawing in a served app.
- **BR-52-03.2**  A plot type supplied by the new code file draws when dash is installed (`.py` files in `PLUS/py`, the rest filed by first letter), as it does from the development folder.
- **BR-52-03.3**  The new code file cannot replace or change any of today's 44 plot types.
- **BR-52-03.4** withdrawn (A-28, D-52-03.k): a part is one of the renderer's files and is not optional.
- **BR-52-03.5** withdrawn (A-25): what a served app carries.
- **BR-52-03.6**  After `clear all`, or after the Mata library was dropped in part, the next family command finds its Mata functions again or stops with a message naming the file.
- **BR-52-03.7**  The package manifest lists every shipped file.
- **BR-52-03.8**  No command, message, option or drawn page changes for any command that works at the base.

## Technical requirements

**Withdrawn.**  TR-52-03.1 to TR-52-03.9 (the sibling loader, the `host` object, the registry and its rules; A-28).  TR-52-03.10 to TR-52-03.13 (served emission; A-25, A-28).  TR-52-03.20 (a check in `test/test_program_coverage_map.py`, deleted 03dec2026; A-26).  TR-52-03.22 (its questions are answered in Evidence E7 and TR-52-03.19).  The Bokeh floor of A-24 (`min_bokeh` on a registered table) left this section: it is the `minimum Bokeh` column of `tables/first_words.tsv`, checked where the word is routed (A-30, section 52-04).

**GW-1 (the part).**

- **TR-52-03.14**  `dash_render_graph.py`, complete content at this section's close:
  - the docstring of E1's form, first line `"""dash_render_graph.py -- a part of dash's renderer: the graph families (graph bar, hbar, graph dot): their table of plot types and what only they use.`, then E1's "Not a module" paragraph word for word, then one sentence: `WP-52; the twoway types' tables are in dash_render_core.py.`;
  - `from __future__ import annotations`;
  - the function of TR-52-03.24.  Nothing else: no import (the part uses the names `dash_render.py` imports), no constant, no class.
- **TR-52-03.23**  `_DASH_RENDER_PARTS` (`dash_render.py`) gains the row `"graph",` on its own line directly after `"glyphs",` and before `"axes",`.  No other line of `dash_render.py` changes.  WP-54's `"cmd"` and WP-59's `"extra"` will follow `"graph"` in that order (A-28); they are not added here.
- **TR-52-03.24**  `_dash_family_dispatch(mapper)` returns a new dict, internal key to bound `GlyphMapper` method, for the graph families; it returns `{}` at this section's close.  Its docstring states: the keys are the families' internal keys (`gbar`, `ghbar`, `gdot` in WP-52); no key may be a name `_dash_plot_type_names()` returns; a value is read as a plain attribute of *mapper* (`mapper.map_gbar`), so a probe object works as it does for `_dash_glyph_dispatch`; the table is read by `_dash_add_glyph` after twoway's tables (D-52-03.j).
- **TR-52-03.25**  `_dash_add_glyph` (`dash_render_renderer.py`): directly after the line `fn = dispatch.get(pt)` add

  ```python
        if fn is None:
            # The graph families' own table (dash_render_graph.py), read
            # only when twoway's hold no such type (WP-52 GW-1).
            fn = _dash_family_dispatch(mapper).get(pt)
  ```

  The warning branch that follows, its text, category and `stacklevel` are unchanged.  No other line of the function changes.  `_dash_add_pc_glyph` is not edited.
- **TR-52-03.26**  The form later sections use in this part (stated here because the part's place in the load order is chosen for it; nothing of it is written in 52-03).  `GlyphMapper` exists when the part loads, so the shape skeleton of A-29 is written at the part's top level and bound to the class, in E5's form:
  - `GlyphMapper._SHAPE_ROWS = {...}`, one row per key, holding only what differs from the rule;
  - a top-level function with the skeleton's signature `(self, ptype, fig, source, yvar, xvar, options, view=None, color_idx=0)`, bound as `GlyphMapper._map_shapes`;
  - a factory that returns `mapper(self, fig, source, yvar, xvar, options, view=None, color_idx=0)` calling `self._map_shapes(ptype, ...)`, with `mapper.__name__ = "map_" + ptype` and `mapper.__qualname__ = "GlyphMapper.map_" + ptype` set as `_fit_mapper` sets them, bound with `setattr(GlyphMapper, "map_" + ptype, ...)`;
  - one row per key in `_dash_family_dispatch`.
- **TR-52-03.21**  `test/function_test_map.py` gains one entry, `_dash_family_dispatch`, pointing at `test/test_graph_part.py::TestTheFamilyTable::test_a_page_builds_and_no_family_key_is_a_twoway_type`.  `_dash_add_glyph` keeps its entry.

**GW-3 (the Stata files, the Mata load, the package).**

- **TR-52-03.15**  `dash_graph.mata`: a header comment in `dash_parse.mata`'s `*!` style and one function, the index's interface, returning no rows yet:

  ```
  mata:
  // _dash_family_opts(key) -- a graph family's measured option table:
  // (name, min, takes value, drawn 0/1).  No family has rows yet (WP-52 GW-3).
  string matrix _dash_family_opts(string scalar key)
  {
      return(J(0, 4, ""))
  }
  end
  ```

  The opening `mata:` and closing `end` are `dash_parse.mata`'s own.  Every function this file ever defines begins `_dash_`.
- **TR-52-03.16**  `_dash_graph.ado`: two programs, each `version 19`.
  - `_dash_graph`, rclass: calls `_dash_require_graph_mata`, then `display as error "dash: internal error: no graph family is registered."`, `exit 198`.  52-04 replaces the body.
  - `_dash_require_graph_mata`: `local _needed _dash_family_opts`; asks `mata describe` for all of them in one call and exits when that succeeds.  On failure it finds `dash_parse.mata` and `dash_graph.mata`, each as `_dash_require_mata` finds its file (`findfile`, else beside `dash.ado`).  Only when both are found: `capture mata: mata drop _dash_*()`, `capture quietly run` of `dash_parse.mata`, `capture quietly run` of `dash_graph.mata` (D-52-03.g); when either is not found nothing is dropped.  It asks again; if a function is still missing: `dash: dash's graph Mata library could not be loaded.` / `      Missing:<names>` / the found-or-not-found lines in `_dash_require_mata`'s words (E6) with `dash_graph.mata` in place of `dash_parse.mata` / `      Reinstall dash, or run {cmd:dash_setup}.`, `exit 198`.
- **TR-52-03.17**  `dash.ado`, directly after the existing load block and before `program define dash`: the same search for `dash_graph.mata` (`findfile`, else beside `dash.ado`), then `capture quietly mata: mata describe _dash_family_opts()` and, when that fails, `capture quietly run` of the file.  A file that is not found is skipped in silence, as `dash_parse.mata` is.  No other line of `dash.ado` changes in this section; `_dash_require_mata`'s list is not edited (`dash.ado` calls no function of the new file).
- **TR-52-03.18**  `dash.pkg`: `f dash_render_graph.py` directly after `f dash_render_glyphs.py` (the file keeps the renderer's files in load order; GW-1's commit); `f _dash_graph.ado` directly after `f _dash_skip.ado` and `f dash_graph.mata` directly after `f dash_parse.mata` (GW-3's commit).  The description text is 52-08's.
- **TR-52-03.19**  Lists kept by hand (E7), GW-3's commit: `_dash_graph.ado` and `dash_graph.mata` join the `foreach` list of `scripts/release_gate.do` and `INSTALLED` in `scripts/release_verdict.py` (both or neither: the verdict wants one line for each name); `ADO_FILES` and `MATA_FILES` in `scripts/measure_stata_coverage.py`; the file list of `rev_of` in `scripts/arch/record.py` and `DASH_FILES` in `scripts/guide_examples.py`.  The new part needs none of these.

## Boundaries

- No route, word or option is added: `program define dash` and the first-word table are untouched (52-04).
- No plot type is added: `_dash_family_dispatch` returns `{}`; `_SHAPE_ROWS`, `_map_shapes` and the mappers are 52-05 to 52-07.
- `_dash_glyph_dispatch`, `_dash_pc_dispatch`, `_dash_plot_type_names`, `tables/plot_types.tsv` and every generated block are not edited.
- No JavaScript changes, so no Chrome run and the page-function record is unchanged.
- Nothing for the served application (A-25): `dash_render_serve.py` is not edited, no `test_<x>_served.py` is written, and no run sets `DASH_SERVED_TESTS`.
- `dash_magic.py`, `dash.sthlp`, the `dash.pkg` description, `README.md` text: not here (52-04, 52-08).
- The commands and Bokeh-only file sets of PD-52.2 are not created (WP-54, WP-59).
- `_dash_xm_load`, `_dash_do_render`, `_dash_py_tidy` and `_dash_require_mata` are read, not edited.
- No optional-package state (WP-60).  Nothing in PRD section 7.

## Stata truth

None.  Nothing here is compared with Stata's drawing or values.  The Stata-checkable behaviour (a graph still builds while the Mata library is loaded, dropped and repaired) is certified in block S03 of `test/test_wp52_truth.cscript` (which 52-01 created) and needs no fixture.

Run: a two-line driver `<scratch>/run_wp52.do` (`cd` to `test`, `do test_wp52_truth.cscript`) through `WP52_ONLY=S03 scripts/stata_slot.sh <scratch> <scratch>/run_wp52.do`.

## TDD test stubs

**Regression tests that fail at the base (GW-1), `test/test_graph_part.py`, class `TestTheFamilyTable`.**  Both build a graph.  The mapper, figure and source come from an existing helper module (to confirm at execution: `test/colorvar_options_helpers.py` has `_mapper(fig)`; use it or the helper `test/test_recast.py` uses, and write no helper twice).

- Test: `test_a_family_key_draws_after_the_twoway_tables_miss` -- with `monkeypatch.setattr(dr, "_dash_family_dispatch", ..., raising=False)` returning `{"q5203shape": <a function that draws fig.scatter(xvar, yvar, source=source, size=7)>, "scatter": <a function that raises AssertionError>}`: `dr._dash_add_glyph(mapper, fig, source, "q5203shape", "y", "x", {})` returns a renderer whose glyph size is 7 with no warning; the same call with `"scatter"` draws twoway's scatter (the family entry is never reached); the same call with `"q5203none"` draws nothing and warns "no glyph mapper".
- Test: `test_a_page_builds_and_no_family_key_is_a_twoway_type` -- a saved page of one `scatter` layer builds with the part loaded and holds its scatter renderer (to confirm at execution: the helper existing tests use to build a saved page from a spec, as `_make_spec_json` and `_write_temp_files` are used in `test/test_server.py`); `dr._dash_family_dispatch(mapper)` is a dict and shares no key with `dr._dash_plot_type_names()`.

No test is written of the tuple, of `dash.pkg`, of a file list or of a file's text (A-26).

**cscript cases, block `S03 GW-3: a graph builds while the graph Mata library is loaded and repaired` in `test/test_wp52_truth.cscript`.**

- `Q5203-1`  After `clear all` and `sysuse auto`: `dash scatter mpg weight, name(q52031)` is rc 0 and registers its graph, and nothing mentioning `dash_graph.mata` is printed (log read with `cert_file_has`).
- `Q5203-2`  `mata: mata drop _dash_family_opts()`, then `capture noisily _dash_graph`: rc 198 with the line `dash: internal error: no graph family is registered.`, and `mata: mata describe _dash_family_opts()` is rc 0 again (the guard repaired it); then `dash scatter mpg weight, name(q52032)` is rc 0 (the repair left twoway's library whole).
- `Q5203-3`  With `mata: mata drop _dash_*()` first: `dash scatter mpg weight, name(q52033)` is rc 0 (the existing repair), then `capture noisily _dash_graph` is rc 198 with its line, not r(3499), then `dash scatter mpg weight, name(q52033b)` is rc 0.

**Tests to rewrite.**  None.

## Test plan

| What | How | Fixture | Tier |
|---|---|---|---|
| A family key is drawn after twoway's tables miss; a twoway key never reaches the family table; an unknown type still warns | pytest `test/test_graph_part.py` | a figure built in the test | make test |
| A saved page builds with the part loaded | pytest, same file | one `scatter` spec | make test |
| Today's commands draw the same models | `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` after each commit (A-33) | the output record's baseline | every commit |
| The loader runs the new part; a staged install draws | existing `test/test_render_parts.py`, `test/test_packaging.py`, `test/test_installed_layout.py`, unchanged | existing | make test |
| A graph builds through Mata load, drop and repair | cscript block S03 | none | cert (release tier once WP-52 closes) |
| The twoway guard is as before | existing `test/test_mata_library_guard.cscript`, unchanged | existing | cert |
| An installed copy holds and runs the new files | `scripts/release_gate.do` by hand in a scratch PLUS (task 52-03-10) | `dash.pkg` | once, at the section's close |

**Acceptance criteria.**

- **AC-52-03.1**  `test/test_graph_part.py` passes on `/opt/anaconda3/bin/python3` (Bokeh 3.8) and `/opt/homebrew/bin/python3.14` (Bokeh 3.9).
- **AC-52-03.2**  `dr._dash_plot_type_names()` returns the same 44 names as at the base; `test/test_every_plot_type_draws.py` passes with no edit.
- **AC-52-03.3**  `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` reports no difference after each of the two commits.
- **AC-52-03.4**  `test/test_render_parts.py`, `test/test_packaging.py` and `test/test_installed_layout.py` pass with no edit; `make lint PYTHON=/opt/homebrew/bin/python3.14` is clean.
- **AC-52-03.5**  Block S03 passes with no skip under the console binary; `test/test_mata_library_guard.cscript` passes as at the base.
- **AC-52-03.6**  From a scratch PLUS holding exactly what `dash.pkg` ships: `net install` is rc 0, `dash_render_graph.py` is in `PLUS/py/`, `_dash_graph.ado` and `dash_graph.mata` are found inside the PLUS, and the examples that built at the base build (task 52-03-10).
- **AC-52-03.7**  `git diff <base> -- dash.ado` shows insertions only, in one place: the added load block before `program define dash`.

## Tasks

**Commit boundary.**  Tasks 01-04 are GW-1's commit (made by 04).  Tasks 05-09 are GW-3's (made by 09).  Task 10 is the installed-layout trial and commits nothing; 11 is the hand-back checkpoint.

<task type="auto" id="52-03-01">
  <name>Write the failing family-table tests</name>
  <files>test/test_graph_part.py</files>
  <action><![CDATA[Create test/test_graph_part.py with the class TestTheFamilyTable and its two tests exactly as listed under "TDD test stubs". Import the renderer as the neighbouring test files do (import dash_render as dr). Take the mapper, figure and source from an existing helper module (test/colorvar_options_helpers.py's _mapper(fig), or the helper test/test_recast.py uses); if no helper module builds a saved page from a spec, move the one existing helper that does into a helper module rather than copying it. Do not commit.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_part.py -q -n0 2>&1 | tee <scratch>/52-03-01-failure.txt
Expected: test_a_family_key_draws_after_the_twoway_tables_miss fails because the "q5203shape" layer draws nothing and warns "no glyph mapper"; test_a_page_builds_and_no_family_key_is_a_twoway_type fails with AttributeError naming _dash_family_dispatch. No test passes for a wrong reason: read the file.]]></verify>
  <done>The GW-1 regression tests existed and failed at the base with their failure text saved.</done>
</task>

<task type="auto" id="52-03-02">
  <name>Add the graph part and its row</name>
  <files>dash_render_graph.py, dash_render.py, dash.pkg</files>
  <action><![CDATA[Run impact first on _dash_render_load and _dash_render_files (node .gitnexus/run.cjs impact "<name>" --direction upstream --repo .) and report callers and risk. Create dash_render_graph.py with the exact content of TR-52-03.14 and TR-52-03.24: the docstring, from __future__ import annotations, and def _dash_family_dispatch(mapper) returning {}. In dash_render.py add the line "graph", to _DASH_RENDER_PARTS directly after "glyphs", and before "axes", (TR-52-03.23) and change nothing else there. In dash.pkg add the line f dash_render_graph.py directly after f dash_render_glyphs.py. The three edits are made together (D-52-03.i): never leave the row without the file or the file without the row.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_render_parts.py test/test_packaging.py test/test_installed_layout.py -q -n0
Expected: all pass, with no edit to those files.
/opt/anaconda3/bin/python3 -m pytest test/test_graph_part.py -q -n0
Expected: test_a_page_builds_and_no_family_key_is_a_twoway_type passes; the other still fails (the lookup is not added yet).]]></verify>
  <done>The renderer loaded a twentieth part, dash_render_graph.py, after glyphs and before axes, and dash.pkg shipped it.</done>
</task>

<task type="auto" id="52-03-03">
  <name>Read the family table when drawing</name>
  <files>dash_render_renderer.py</files>
  <action><![CDATA[Run impact on _dash_add_glyph first and report callers and risk; a HIGH or CRITICAL result is expected (every layer passes through it) and is stated in the hand-back. In _dash_add_glyph (dash_render_renderer.py) add the lines of TR-52-03.25 directly after the line "fn = dispatch.get(pt)" and before the existing "if fn is None:" warning branch. Change no other line: the warning's text, category and stacklevel stay, and _dash_add_pc_glyph, _dash_glyph_dispatch, _dash_pc_dispatch and _dash_plot_type_names are not edited.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_graph_part.py test/test_every_plot_type_draws.py -q -n0
Expected: all pass.
/opt/homebrew/bin/python3.14 -m pytest test/test_graph_part.py test/test_every_plot_type_draws.py test/test_server.py -q -n0 -k "FamilyTable or every_plot or SharedTable"
Expected: all pass, 0 skipped that did not skip at the base.]]></verify>
  <done>A plot type twoway's tables did not hold was looked up in the families' table before the warning, and the 44 twoway types were unchanged.</done>
</task>

<task type="auto" id="52-03-04">
  <name>Commit the part item GW-1</name>
  <files>test/function_test_map.py, CHANGELOG.md</files>
  <action><![CDATA[Add to test/function_test_map.py the entry of TR-52-03.21 for _dash_family_dispatch. Add under "### New in WP-52" in CHANGELOG.md: "dash's renderer gains a part for the graph families, dash_render_graph.py, empty until graph bar arrives; no command changes (WP-52, GW-1)". Run the output record's every-commit check and the lint target. Run detect-changes (node .gitnexus/run.cjs detect-changes --scope all --repo .), then git pull --ff-only . wp52 in the worktree, then commit on wp52-s03 with subject "Add the graph families' renderer part and read its table when drawing (WP-52 GW-1)" and a body holding the saved failure text and one Regression: line per test. Grep the message for claude|anthropic before and after committing.]]></action>
  <verify><![CDATA[make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference reported for any entry, under both Bokeh versions, and the page functions identical.
make lint PYTHON=/opt/homebrew/bin/python3.14
Expected: no finding.
/opt/anaconda3/bin/python3 -m pytest test/test_function_test_map.py test/test_graph_part.py -q -n0
Expected: all pass.
git log -1 --format=%s
Expected: Add the graph families' renderer part and read its table when drawing (WP-52 GW-1)]]></verify>
  <done>GW-1 was committed on wp52-s03 with its tests, map entry and CHANGELOG line, and the output record was identical.</done>
</task>

<task type="auto" id="52-03-05">
  <name>Write the failing Mata library cases</name>
  <files>test/test_wp52_truth.cscript</files>
  <action><![CDATA[Read .ultraplan/research/trial-run-52.md, answer T-5 (where _dash_graph.ado and dash_graph.mata land in an installed tree); where it differs from TR-52-03.16 and TR-52-03.17, follow the report and note the difference for the commit body. Append the block "* ==== S03 GW-3: a graph builds while the graph Mata library is loaded and repaired ====" with cases Q5203-1 to Q5203-3 above the marker line of test/test_wp52_truth.cscript, in BRIEF.md's block form, with the tally helpers that script defines (read their names in the file 52-01 created). Set global dash_nobrowser 1 before the first dash command of the block. Do not commit.]]></action>
  <verify><![CDATA[WP52_ONLY=S03 scripts/stata_slot.sh <scratch> <scratch>/run_wp52.do ; grep -n "Q5203-\|r(199)\|r(111)" <scratch>/run_wp52.log | tee <scratch>/52-03-05-failure.txt
Expected: Q5203-1 passes at the base (it holds today's behaviour); Q5203-2 and Q5203-3 fail because _dash_graph is an unrecognized command (r(199)) and _dash_family_opts() does not exist.]]></verify>
  <done>The GW-3 certification cases existed and the two new-behaviour cases failed at the base with their failure text saved.</done>
</task>

<task type="auto" id="52-03-06">
  <name>Create the two Stata files</name>
  <files>dash_graph.mata, _dash_graph.ado</files>
  <action><![CDATA[Confirm by text search that nothing else in the repository defines them: grep -rn "dash_graph.mata\|_dash_family_opts\|program define _dash_graph\b\|program _dash_graph\b" --include=*.ado --include=*.mata --include=*.do --include=*.cscript . (the Mata function _dash_graph_names in dash_parse.mata is another name and is not touched). Create dash_graph.mata by TR-52-03.15. Create _dash_graph.ado by TR-52-03.16 with a header comment in _dash_skip.ado's "*!" style naming PD-52.2 and stating that the file defines the entry program _dash_graph and its helpers; both programs start with version 19; the guard's search for the two Mata files copies the code of _dash_require_mata (dash.ado, the lines from "capture findfile dash_parse.mata" to "if _rc == 0 local _src") once per file with the file name and local names changed; nothing is dropped unless both files were found; its messages are the lines of TR-52-03.16 printed with display as error, the path shown _asis as _dash_require_mata shows it. No python: line is used in the file.]]></action>
  <verify><![CDATA[grep -c "^program" _dash_graph.ado ; grep -c "version 19" _dash_graph.ado
Expected: 2 and 2.
WP52_ONLY=S03 scripts/stata_slot.sh <scratch> <scratch>/run_wp52.do ; grep -n "Q5203-" <scratch>/run_wp52.log
Expected: Q5203-1, Q5203-2 and Q5203-3 pass (the guard loads and repairs the library by itself; dash.ado's own load block comes in the next task). A skip is not a pass.]]></verify>
  <done>The families' two Stata files existed, empty but valid, and the graph guard repaired its library.</done>
</task>

<task type="auto" id="52-03-07">
  <name>Load the graph Mata library</name>
  <files>dash.ado</files>
  <action><![CDATA[Directly after dash.ado's existing load block (the closing brace of the block that begins with the test of local _dash_matalib and holds "mata describe _dash_dp_format()", before "program define dash, rclass") add the block of TR-52-03.17: a comment "// The graph families' Mata library (dash_graph.mata; WP-52 GW-3), found and loaded as dash_parse.mata is, and repaired by _dash_require_graph_mata (_dash_graph.ado)."; capture findfile dash_graph.mata into local _dash_gmatalib, else beside dash.ado with capture confirm file; then, when the local is not empty, capture quietly mata: mata describe _dash_family_opts() and if _rc capture quietly run of the file. Use new local names (_dash_gmatalib, _dash_gado_fn); do not reuse or edit the existing block's lines, and do not edit _dash_require_mata.]]></action>
  <verify><![CDATA[git diff --stat -- dash.ado
Expected: 1 file changed, insertions only.
WP52_ONLY=S03 scripts/stata_slot.sh <scratch> <scratch>/run_wp52.do ; grep -c "Q5203-.* PASS\|S03 end" <scratch>/run_wp52.log
Expected: the block's three cases pass and "S03 end" is printed; no "r(" error line in the log outside the captured calls. A skip is not a pass.]]></verify>
  <done>dash.ado loaded dash_graph.mata at load time and the guard repaired it after a drop.</done>
</task>

<task type="auto" id="52-03-08">
  <name>Name the Stata files in the lists</name>
  <files>dash.pkg, scripts/release_gate.do, scripts/release_verdict.py</files>
  <action><![CDATA[Add to dash.pkg the lines f _dash_graph.ado (directly after f _dash_skip.ado) and f dash_graph.mata (directly after f dash_parse.mata), by TR-52-03.18. Apply TR-52-03.19: add _dash_graph.ado and dash_graph.mata to the foreach list in scripts/release_gate.do (the line that begins "foreach f in dash.ado dash_setup.ado dash_parse.mata") and to INSTALLED in scripts/release_verdict.py, in the same edit; to ADO_FILES and MATA_FILES in scripts/measure_stata_coverage.py; to the file list of rev_of in scripts/arch/record.py and to DASH_FILES in scripts/guide_examples.py. Then search for any other hand-kept list: grep -rn "_dash_skip.ado" --include=*.py --include=*.sh --include=*.do --include=*.yml --include=Makefile scripts .github Makefile, and list in the commit body each place checked and whether it held a list. Run impact on any Python function edited.]]></action>
  <verify><![CDATA[/opt/anaconda3/bin/python3 -m pytest test/test_packaging.py test/test_installed_layout.py test/test_arch_record.py -q -n0
Expected: all pass, with no edit to those files.
make lint PYTHON=/opt/homebrew/bin/python3.14
Expected: no finding.]]></verify>
  <done>dash.pkg shipped the two Stata files and each hand-kept list of dash's own files named them.</done>
</task>

<task type="auto" id="52-03-09">
  <name>Commit the file-set item GW-3</name>
  <files>CHANGELOG.md, test/test_mata_library_guard.cscript</files>
  <action><![CDATA[Run the existing guard script through a two-line driver in a slot (scripts/stata_slot.sh <scratch> <scratch>/run_mlg.do, which does test/test_mata_library_guard.cscript) and confirm it passes unchanged; edit it only if one of its cases is made false by the new load block, and then rewrite that case with a Rewritten: line. Run the output record's every-commit check. Add to CHANGELOG.md under "### New in WP-52": "The package gains two Stata files for the graph families, _dash_graph.ado and dash_graph.mata, empty until graph bar arrives (WP-52, GW-3)". Run detect-changes, pull (git pull --ff-only . wp52), commit on wp52-s03: "Add the graph families' Stata files and load their Mata library (WP-52 GW-3)", body with the saved failure text, the S03 log's pass lines, the list of places checked in task 08 and any difference from trial T-5. Grep the message for claude|anthropic before and after committing.]]></action>
  <verify><![CDATA[grep -c "PASS" <scratch>/run_mlg.log
Expected: the same count as at the base (record both numbers in the commit body); no FAIL.
make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14
Expected: no difference reported.
git log -2 --format=%s
Expected: two subjects ending (WP-52 GW-3), (WP-52 GW-1).]]></verify>
  <done>GW-3 was committed on wp52-s03 and the section's two commits were in place.</done>
</task>

<task type="auto" id="52-03-10">
  <name>Build from an installed copy</name>
  <files>none</files>
  <action><![CDATA[Before starting, tell the maintainer the job's size: one Stata session that net installs into a scratch PLUS and builds every example and one page per shipped scheme (ARCH-7 ran 14 examples and 26 schemes this way). Then repeat the trial of .archplan/arch7-report.md section 3: stage in <scratch>/gate/src exactly the files dash.pkg's f lines name plus stata.toc and dash.pkg (as scripts/run_release_gate.sh stages them), and run scripts/release_gate.do by hand through scripts/stata_slot.sh with its three arguments (source folder, an empty work folder, the repository's examples folder). Do not run scripts/run_release_gate.sh itself, its two virtual-environment sessions, the verdict script or any certification tier. Read the log's "GATE " lines. Nothing is committed.]]></action>
  <verify><![CDATA[grep -c "GATE installed file=.* rc=0 inplus=1" <scratch>/gate/release_gate.log ; grep "GATE install rc" <scratch>/gate/release_gate.log
Expected: "GATE install rc=0"; one rc=0 inplus=1 line for every file of the gate's list, among them dash_render_graph.py, _dash_graph.ado and dash_graph.mata, and for the locator.
find <scratch>/gate -name __pycache__ -path "*py*"
Expected: nothing under the scratch PLUS's py folder, as at ARCH-7's trial.
Every example that built in ARCH-7's trial (13 of 14; serve_dashboard.do is refused, rc 198, while the served application is suspended) and all 26 schemes build with rc 0. Record the folder each new file landed in (PLUS/py, PLUS/_, PLUS/d).]]></verify>
  <done>An installed copy held the three new files inside its PLUS and built every example that built before.</done>
</task>

<task type="checkpoint" id="52-03-11">
  <name>Hand back for the batch landing</name>
  <files>none</files>
  <action><![CDATA[Report to the maintainer: the two commit shas; the impact results for _dash_add_glyph, _dash_render_load and _dash_render_files; the output record's result after each commit; the installed-layout trial's lines and where each new file landed; every "to confirm at execution" point and every "Needs a ruling" question of this file and what was found; any difference from trial T-5; and that make test-all, make arch-check (about 8 minutes) and make arch-check-pixels (about 10 minutes) were not run and are the maintainer's call (U-4, A-33). Name the next batch: 52.2, section 52-04 (entry words and the _dash_graph skeleton).]]></action>
  <verify><![CDATA[The maintainer answers; nothing is run without the answer.]]></verify>
  <done>The maintainer had the section's results and decided on the batch-end runs.</done>
</task>

## Section completion criteria

- The two commits `(WP-52 GW-1)` and `(WP-52 GW-3)` are on `wp52-s03`; each body holds its failure text and `Regression:` lines; no tooling or vendor name in any message.
- AC-52-03.1 to AC-52-03.7 hold.
- `make arch-check-fast PYTHON=/opt/homebrew/bin/python3.14` reported no difference after each commit.
- Block S03 passes with no skip; `test/test_mata_library_guard.cscript` passes as at the base.
- `_dash_family_dispatch` has its entry in `test/function_test_map.py`; both new programs have `version 19`; `dash.pkg` names the three files; `_dash_family_opts` is named in `_dash_require_graph_mata` (A-34's R6).
- Every "to confirm at execution" point and every "Needs a ruling" question is answered in the hand-back.

## Notes

- **Trap: a part sees only earlier parts while it loads.**  The loader runs the parts one after another in one namespace.  Code at a part's top level runs at that moment: a constant built from another name, a class body, a base class, a decorator, a default argument value, and every statement that binds something onto `GlyphMapper` (TR-52-03.26).  Each may use only names from `dash_render.py` and from the parts listed before it.  Code inside a function body runs when the function is called, after all parts have run, so it may use any part's names; that is why `_dash_add_glyph` (in `renderer`, later) can read `_dash_family_dispatch` (in `graph`, earlier) and why a function in `graph` may call one in `axes` or `filters`.  `"graph"` is placed directly after `"glyphs"` because that is the first place `GlyphMapper` exists, and before `"axes"` so that every later part may read the families' names while it loads (A-28).  A top-level statement in `dash_render_graph.py` that reads a name from `axes` or later is a `NameError` on every dash command.
- **Trap: the row and the file together.**  See D-52-03.i and Evidence E2.
- **Trap: attaching from outside the class.**  A method bound onto `GlyphMapper` from this part is not in the class's own text.  Whatever reads the class by its source sees the class block in `dash_render_glyphs.py` only (`_dash_class_source`, used by the suspended served builder).  To confirm at execution (52-05, when the first one is bound): how the function inventory of `test/function_test_map.py` (`scripts/fncov/fncov_report.py`, `render_inventory`) names a function defined at a part's top level and bound to the class.
- **`mata drop _dash_*()`** in `_dash_require_mata` removes `dash_graph.mata`'s functions.  That is why the graph guard runs after it and reloads both files.  Never give a function in `dash_graph.mata` a name that does not start `_dash_`.
- **Single-line `python:` only** inside programs, every value assigned.  `_dash_graph.ado` needs no Python in this section.
- **Never decide by running Python** whether a file exists; Stata-side code does not ask.
- **The tables.**  `_dash_family_opts` is written by hand here.  A-30 makes the family option tables rows in `tables/`; when 52-04 or 52-06 turns the function's body into a generated block, `FILES` in `scripts/gen_tables.py` (today `dash.ado`, `dash_parse.mata`, `dash_render.py`) gains `dash_graph.mata`.  That is their edit, not this section's.
- **To confirm at execution:**
  - that `make arch-check-fast` stays identical after TR-52-03.25.  The record has served layers, and the served app's text copies `_dash_add_glyph` by name (`ServerAppBuilder._glyph_layer_lines`, `dash_render_serve.py`); the copied function now names `_dash_family_dispatch`, which the app does not carry, on the miss path only.  If an entry differs for that reason, stop and ask (the second question below);
  - the helper module that gives a test a `GlyphMapper`, a figure and a source, and the one that builds a saved page from a spec;
  - the names of the tally helpers in `test/test_wp52_truth.cscript` and how that script puts the repository on the ado-path, so that `_dash_graph` is found by name;
  - the arguments and the log's name for `scripts/release_gate.do` run by hand (read its header and `scripts/run_release_gate.sh`);
  - whether any certification script that runs `"../dash_parse.mata"` itself also needs `dash_graph.mata`: none should in this section, because no command reaches `_dash_graph` until 52-04, and then the guard loads it.
- **Needs a ruling:**
  1. `test/test_packaging.py` still holds two hand-kept lists of dash's files, `SHIPPED_SOURCES` and `_PACKAGE_FILES` (each ends with `_dash_skip.ado`).  This plan adds nothing to a test of file lists (A-26), and expects those tests to pass without the two new Stata files in the lists.  Should `_dash_graph.ado` and `dash_graph.mata` be added to those lists, or are those tests to go under U-2?
  2. After TR-52-03.25 the suspended served app's copy of `_dash_add_glyph` reads a name the app does not carry, on the path of a type no table holds: such a layer in a served app would raise `NameError` where it warns today.  This file leaves the copy list alone (A-25) and records the need in the deferred list.  Should the one name be added to the copy list now instead, to keep the kept code whole?
- **Merge rules touched:** R6 as A-34 restates it (`version 19`, function map entry, `dash.pkg` lines, the guard's list).  R2 (served copy) is deferred; R3 does not apply (no JavaScript).
- **Commit-body line forms:** `Regression: test/test_graph_part.py::TestTheFamilyTable::test_a_family_key_draws_after_the_twoway_tables_miss -- failed at <base sha> with <text>`; `Rewritten: <node> -- <why>`.
- **Next:** batch 52.2, section 52-04 (entry words and the `_dash_graph` skeleton).

## Deferred until the served application returns

What `.archplan/served-revival.md` says the return needs is one builder and one page: `dash serve` returns the saved page, and `app.py` carries the Python it needs by a list derived from the server's own text, with no name kept by hand (its TR-1.7).  Under that design:

- GW-2, served emission of the new part: nothing is emitted by hand.  The derived list must reach the names of `dash_render_graph.py`; the renderer's joined text (`_dash_render_source`) already includes every part in the tuple.
- If the return keeps today's builder instead: `ServerAppBuilder._glyph_layer_lines` copies `_dash_add_glyph` by name, so its copy list needs every name the part's mappers read (`_dash_family_dispatch` itself was added on 04dec2026 by the maintainer's ruling).
- Methods bound onto `GlyphMapper` from `dash_render_graph.py` (TR-52-03.26) are not in the class text the builder copies (`_dash_class_source`); the app must carry the part's text as well as the class.
- US-52-03.2 (a served dashboard stays one self-contained file when it shows a new graph type): revival BR-1.4 and task 7.
- US-52-03.3 and BR-52-03.1 (a new type looks the same saved and served): revival BR-1.2, the served page equals the saved page but for its security-policy line.
- BR-52-03.5 (an app for a twoway dashboard carries no family code it does not use): decided by the derived list.
- Tests: one served test that a family type draws from a generated `app.py` moved to an empty folder (revival task 7's test), in a `test_<x>_served.py` file.
