# ARCH-2 task 4: how a long program can be split into stages (trial run)

25nov2026, at `f075ba3f`.  No product file was changed: the measurements come from a static reading of `dash.ado` and from a scratch do-file.

## 1. The two programs

| Program | Lines | Code lines | Sections (by their banners) | `exit` statements | Locals it defines |
|---|---|---|---|---|---|
| `_dash_process_segment` | 1,754 | 1,073 | 11 | 56 | 139 |
| `_dash_plot` | 1,359 | 788 | 23 | 30 | 138 |

No section ends the program early with a bare `exit`; every exit is a refusal with a return code, which passes through a called program unchanged.

## 2. Why a split is not a plain move

A Stata program cannot see its caller's locals.  The sections of these programs share state three ways:

- **`s()` results and Mata state**: shared by every program already.  No obstacle.
- **Named locals**: each section reads up to 37 locals set earlier and hands on up to 16.
- **Locals whose names are built at run time**: `_dash_plot` keeps the 88 graph-wide options in locals `g_<key>`, read and changed by most of its sections; others keep per-panel and per-axis families (`_byq_if_<k>`, `_axb_v<j>`).  A reading of the text cannot list these reliably.

So each stage needs its inputs handed in and its results handed back, by value (the text is the user's).

## 3. The mechanism tried: hand over every local

Two Mata functions: one stores every local of the running program (`st_dir("local", "macro", "*")`) in a Mata table, by value; the other sets the running program's locals from the table and clears any that are not in it.  A stage is then the section's text, unchanged, between a load and a save, and the caller saves before the call and loads after it.

Trial (scratch do-file):

| Check | Result |
|---|---|
| The stage sees the caller's locals, text with `"`, `` ` ``, `'` and `$` included | yes, unchanged |
| It sees `0`, the positional arguments and a `tempname` | yes |
| A local it changes, makes, or empties is so in the caller afterwards | yes |
| Cost of one stage call with 150 locals in scope | **1.4 ms** (1.52 ms against 0.12 ms without the call, mean of 1,000) |

**The cost decides it.**  `dash scatter mpg weight` takes 106 ms and the guard allows 5%, 5.3 ms.  One such command runs each program once, so this mechanism allows about three stage calls in all; a command of several plots runs `_dash_process_segment` once a plot and pays again each time.  Three cuts do not bring either program near the plan's 400 lines.

Things this mechanism would also need care with, whatever the cost: a `tempvar`, `tempname` or `tempfile` made inside a stage is dropped when the stage ends; so is a `preserve`; `r()` results of a section do not all survive a program boundary.

## 4. Options

| Option | What | Longest program after | Cost per command | Risk |
|---|---|---|---|---|
| A | Hand over every local (section 3), at most three cuts, placed where the programs are most separable | about 900 lines | up to 4 ms (inside the guard, most of it used) | low: the stage is the same text with the same locals |
| B | Each stage declares the locals it takes and hands back, and only those are copied.  A guard test reads each stage's text and fails when it reads a local it did not declare or set; a check mode (off by default) runs the every-local hand-over and fails when a stage changed a local it did not declare | under 400 is reachable | about 0.15 ms a stage; ten stages 1.5 ms | medium: a local missed by the reading and built at run time is caught only by the check mode and the record |
| C | Move the graph-wide options out of locals into one Mata table first (they are the bulk of what is shared), then split with small interfaces | under 400 | lowest | highest: every read and write of a `g_<key>` local changes, in both programs and in the Python tests that pin them |
| D | Do not split.  Keep the folds already made; ARCH-3's tables shorten these programs from the other side | 1,754 | none | none |

## 5. Recommendation

Option B for `_dash_plot` first (its sections have the smallest interfaces: 0 to 13 locals in, 0 to 15 out, and its refusal sections are short and self-contained), one stage a commit, with the check mode run on the whole record for each.  `_dash_process_segment` is decided after that, with what the first program taught.  If the first two stages of option B do not give an identical record, stop and take option D.
