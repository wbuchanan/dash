# UltraPlan Summary -- WP-51: twoway in Jupyter notebooks, drawn by dash

## What We're Building

Notebook support for dash.  Stata users working in Jupyter notebooks through
pystata keep typing `twoway`, `tw`, `graph twoway`, `scatter`, `line`,
`tsline` and `tsrline`, and get dash's interactive graphs in the notebook
instead of Stata's static pictures.  They turn it on once (`%dash on`, or the
preference `dash_setup, notebook(on)`), or per cell (`%%dash`) or line
(`%dash`).  `graph export`, `combine`, `save` and `display` are skipped, with a
note under the graphs naming the way back to Stata.

## Key Features

- A session switch plus line and cell magics; `%%stata -nodash` opts one cell out.
- A text rewrite measured against Stata.  It covers loops, if-blocks and program bodies, and `name()`, `nodraw` and `saving()`.  Line numbers are kept, and Mata, Python, strings and comments are never touched.
- `graph export`, `combine`, `save` and `display` are skipped, with exact notes.  After an error, only the lines that ran are named.
- Graphs show inside any notebook kernel, at the end of the cell, as pystata does: the last unnamed graph, then every `dash build` page.  They sit in a sealed frame at the graph's own size, with a covered trust line and a text fallback.  A text-only mode keeps notebooks small.  No browser ever opens on the kernel's machine, and `dash serve` refuses there.
- Three ways to load: `dash notebook [, on]`, the `dash_setup` preference (a guarded startup file), and `%load_ext dash_magic`.
- A help section, a README section, a guide page holding a two-graph executed notebook, and a CHANGELOG crediting Phil Schumm.

## Tech Stack

- Stata ado: `dash.ado`, `dash_setup.ado`, and the new `_dash_skip.ado`.
- Python:
  - new `dash_magic.py`: stdlib at import, IPython inside functions;
  - `dash_render.py` `_dash_nb_*`;
  - `dash_setup_lib.py`.
- IPython and pystata in the user's kernel, with no new user dependency.  IPython 8 or later is required.
- Development: `<repo>/.venv-notebook` on `/opt/anaconda3/bin/python3` (IPython 9.7, nbclient, nbconvert, bokeh 3.8); headless Chrome; console Stata through `scripts/stata_slot.sh`.

## Risk Areas

- [red] **51-01, the trial run.**  Real-notebook behaviour (display order, `c(mode)`, the sealed frame, VS Code downloads) is known only from source until it runs; its answers may amend the index.
- [red] **51-04, inline display.**  It touches both browser call sites under test_packaging's opener guard, the renderer's module state, and the namespace snapshot.
- [yellow] **51-03, the rewriter.**  Stata's lexing corner cases are guarded by 282 measured probes and a row-per-behaviour TSV.
- [yellow] **51-05, 51-07 and 51-08.**  IPython internals are pinned to 9.7; the end-to-end tests run real pystata kernels; the guide page is published.

## Plan Structure

- 8 sections, 67 tasks, 15 commits (10 NB items, 2 TL items, W0).
- 4 batches:
  - 51.0: 51-01;
  - 51.1: 51-02, 51-03, 51-04;
  - 51.2: 51-05, 51-06;
  - 51.3: 51-07, 51-08.
- Then the WE closeout: test-all and cert-release on request, the ROADMAP entry, the dates, and the merge command.
- Dependencies are in `PLAN.md`.  Binding detail is in `sections/index.md` (M1-M16, PD-51.1..14, P4-1..P4-26, P5-1..P5-5, the interfaces and the exact text).

## How to Execute This Plan

1. **W0.0.**  Commit the planning files on `s3-bugs`, once the maintainer approves the plan.
2. **Batch 51.0.**  Execute section 51-01: W0, then the trial run.  Stop at its maintainer checkpoint, and apply any amendments A-n to the index.
3. **Batches 51.1 to 51.3.**  For each, cut one worktree per section, run the sections in parallel, and land them by cherry-pick in the listed order (index "Batch execution order").
4. **WE.**  Run test-all and cert-release when the maintainer asks.  Write the ROADMAP section, move the dates (WE.8), commit `Close WP-51`, and give `git checkout main && git merge s3-bugs`.

## How to Update This Plan

Run `/ultraplan update`: describe what changed, and only the affected sections are regenerated.
