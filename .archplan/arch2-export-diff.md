# ARCH-2 task 3: the three copies of the export run, compared

25nov2026, at `0df5344c`.  Nothing was changed for this table.  The two long copies were lined up mechanically (comments dropped, the two names for the data path and the variable list made one); the third was read.

## 1. Where the copies are

| | Copy | Program | Lines of code |
|---|---|---|---|
| A | one-line form (`dash scatter ..., saving()`) | `_dash_render_immediate`, from `_dash_maxvar_room` to the last `frame drop` | about 105 |
| B | one frame of a build that draws from several frames | `_dash_frames_one` and `_dash_frames_part` | about 25 for the same steps |
| C | `dash build` (and the suspended `dash serve`) | `_dash_prepare_spec`, after the frame stacking | about 120 for the same steps |

## 2. The steps, in order

| # | Step | A | B | C |
|---|---|---|---|---|
| 1 | Room for the made variables (`_dash_maxvar_room`); copy to a frame when there is none (`_dash_frame_put`) | yes | yes | yes |
| 2 | Hold estimates when anything will be made | yes | no (its caller does) | yes |
| 3 | Make the qualifier columns (`_dash_qual_gen`) | yes | yes | yes |
| 4 | Make the sort columns (`_dash_sort_gen`) | yes | yes | yes |
| 5 | Make the time-series columns (`_dash_tsop_gen`) | yes | yes | yes |
| 6 | Make the weight columns (`_dash_wexp_gen`) | yes | yes | yes |
| 7 | Refuse a graph with no observations (`_dash_zero_obs_check`) | yes | no | yes |
| 8 | Make the contour grids (`_dash_contour_gen`) | yes | no | yes |
| 9 | Ask Stata's tick routine (`_dash_stata_ticks_gen`) | yes | no | yes |
| 10 | Mark the rows any graph selects (`_dash_sel_mark`), cut to them | yes | no | yes |
| 11 | Write the data file (`_dash_write_data`) | yes | writes this frame's part for stacking | yes |
| 12 | Drop what was made, drop the frame | yes | yes | yes |

A and C run steps 1 to 12 in the same order.  B is a different, shorter thing: steps 1, 3 to 6 and 12 for one frame, whose result C then stacks and takes through 7 to 12.

## 3. Every difference between A and C

| # | Difference | A | C | Changes output? |
|---|---|---|---|---|
| D1 | The name the made-column programs are given for messages | `"dash"` | the caller's name (`dash build`) | yes: it is in the refusal text.  A parameter. |
| D2 | What the checks of steps 7, 8 and 10 read | the one graph's spec | each registered graph's spec in turn, with its name; image and KPI entries passed over | yes: step 7 names the graph in C.  A parameter: a list of (spec, name). |
| D3 | Step 7's third argument | `1` | `0` | yes (which wording the refusal uses).  A parameter. |
| D4 | On a refusal in steps 1 to 8 | drops what was made, drops the frame, **closes the run folder**, exits | drops what was made, drops the frame, exits; its caller closes the folder | no, if the caller closes the folder at once: the same things happen in the same order |
| D5 | Before step 9 | `_dash_require_python` | `_dash_require_python` and `_dash_require_deps` | possibly: a missing package is reported at a different point.  Kept as it is in each: a parameter. |
| D6 | Step 9's input | the one spec's name | the names of the registered graphs' specs | no (a list of one) |
| D7 | Step 10 | always | only when the build embeds selected rows (`_sel_mode`); the served app took every row | yes.  A parameter. |
| D8 | Before step 1 | nothing | 86 lines: stack the frames (copy B per frame), then the per-graph set-up | C only; stays where it is |
| D9 | Names | `data_json_path`, `needed_vars` | `datapath`, `all_vars` | no |

Nothing else differs: the cleanup after each step, the order of the drops and the selection arithmetic are the same text.

## 4. What a fold would look like

One program, `_dash_export_frame`, holding steps 2 to 12, called by A and C with: the command's name (D1), the list of specs and graph names (D2, D6), step 7's wording flag (D3), whether to require the packages (D5), whether to cut to selected rows (D7), the data path and the variable list (D9).  It hands back the made-column names and the tick result.  Each caller keeps its own step 1 and, on a refusal, closes its run folder (D4).  B stays as it is: it is a different shape and already short.

- **Gain**: about 110 lines; a fix to the export is made once (the plan's reason).
- **Risk**: medium.  The steps read and write some twenty locals of their caller; in one program those become arguments and handed-back values, and a missed one changes a message or a column.  The record catches that: it runs 339 corpus commands, 875 certification commands and 14 examples through A and C.
- **Order of refusals**: unchanged if the program keeps today's order of steps, which the table shows is already the same in A and C.

## 5. Options

| Option | What | Gain | Risk |
|---|---|---|---|
| 1 | Fold A and C as section 4 describes, in two commits: first the "drop what was made and leave" ladder becomes one small helper both use, then the steps move into the one program | about 110 lines, one export run | medium, caught by the record |
| 2 | Only the ladder helper | about 40 lines | low |
| 3 | Leave the export runs as they are | none | none |

Recommended: option 1.
