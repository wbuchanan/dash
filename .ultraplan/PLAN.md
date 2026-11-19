# Technical Plan -- WP-51: twoway in Jupyter notebooks, drawn by dash

> Master plan.  The binding detail is in `sections/index.md` (rulings M1-M16, architect decisions PD-51.1..14, interfaces, exact user-visible text) and in the eight section files.  Requirements: `PRD.md` (approved 18nov2026).  Next batch to run: **51.0 -- section 51-01 (W0 and the trial run)**.

## Architecture overview

```
 notebook cell ──► IPython ─► input_transformers_cleanup ─► %%stata / %%dash / %dash
                   (dash_magic._dash_cleanup:                    │
                    switch on: %%stata → %%dash --switch;        ▼
                    -nodash stripped)               dash_magic.DashMagics.dash
                                                     │ rewrite_cell / rewrite_line (stdlib)
                                                     │   twoway/tw/graph twoway/scatter/... → dash
                                                     │   graph export|combine|save|display → _dash_skip …
                                                     ▼
                                     pystata's %%stata magic (unchanged, public)
                                                     │ include <temp do-file>  (Stata in-process)
                                                     ▼
                       dash.ado ── _dash_notebook_wanted (kernel? grshow? nodraw? $dash_nbdisplay)
                          │ show                               │ browser / outside a kernel
                          ▼                                    ▼
          dash_render._dash_nb_queue(page bytes,       today's deciders and _dash_open_page
                      size, title)                     (unchanged)
                          │
      after the run: %%dash finally → _dash_nb_flush → messages (skip notes, way back)
      plain cells:   post_execute callback → _dash_nb_flush
                          │
                          ▼
   display({"text/html": covered-line frame + sealed <iframe srcdoc=page>,
            "text/plain": "dash graph \"<title>\" …"})
```

- **Loading.**
  - `dash notebook [, on]` (Stata) loads `dash_magic.py` by path and registers it.
  - `dash_setup, notebook[(on)]` writes an IPython startup file that does the same at kernel start.
  - `%load_ext dash_magic` works after either.
- **Outside a kernel nothing changes:** same pages, same browser decision, same digests.

## Tech stack

- **Stata ado** (`dash.ado`, `dash_setup.ado`, new `_dash_skip.ado`), version 19.
- **Python:** new `dash_magic.py` (stdlib only at import; IPython inside functions); `dash_render.py` gains `_dash_nb_*`; `dash_setup_lib.py` gains the startup-file helpers.
- **The user's environment:** IPython/ipykernel (whatever is installed), pystata (ships with Stata).  No new user dependency.
- **Development:** `<repo>/.venv-notebook` (on `/opt/anaconda3/bin/python3` 3.13.9: IPython 9.7, ipykernel 6.31, nbclient 0.10.2, nbformat 5.10.4, nbconvert 7.16.6, bokeh 3.8).  Headless Chrome via `test/range_probe.py`.  Console Stata via `scripts/stata_slot.sh`.

## Sections

See `sections/index.md` for the manifest.  Summary:

| Section | What | Items | Batch | Risk |
|---|---|---|---|---|
| 51-01 | W0 and the trial run (M1-M17) | W0 | 51.0 | red |
| 51-02 | `make test-notebook`, markers, CI, kernel helper | TL-1 | 51.1 | green |
| 51-03 | Rewriter and `_dash_skip` | NB-1, NB-2 | 51.1 | yellow |
| 51-04 | Inline display, decider, queue and flush | NB-3, NB-4 | 51.1 | red |
| 51-05 | Magics, switch, messages, notices | NB-5, NB-6 | 51.2 | yellow |
| 51-06 | `dash notebook`, preference, `dash_setup` in a kernel | NB-7, NB-8, NB-9 | 51.2 | green |
| 51-07 | End-to-end notebook and Chrome tests | TL-2 | 51.3 | yellow |
| 51-08 | Help, README, guide page | NB-10 | 51.3 | yellow |

## Dependency graph

```
51-01 ──► 51-02 ──┐
      ├─► 51-03 ──┼──► 51-05 ──┐
      └─► 51-04 ──┼──► 51-06 ──┼──► 51-07 ──► WE
                  │            └──► 51-08 ──► WE
                  └─(51-06 codes against 51-05's interface; same batch)
```

## Batch execution order

| Batch | Sections (merge order) | Gate |
|---|---|---|
| 51.0 | 51-01 | maintainer checkpoint on the trial-run results; amendments A-n to the index |
| 51.1 | 51-02, 51-03, 51-04 | `make test-all` on request |
| 51.2 | 51-05, 51-06 | `make test-all` (with `make test-notebook`) on request |
| 51.3 | 51-07, 51-08 | WE: `make test-all`, then `make cert-release`, on request |

## Counts

8 sections, 4 batches, 12 items (10 NB, 2 TL) plus W0; **67 tasks, 15 commits** (51-01 11/3, 51-02 7/1, 51-03 7/2, 51-04 11/2, 51-05 6/2, 51-06 10/3, 51-07 6/1, 51-08 9/1).

## Review Notes

### Review Date: 18nov2026

### Self-review results

Two independent reviewers covered the checklist:
- `review/REVIEW-51-1.md`: completeness, consistency, feasibility, cost.
- `review/REVIEW-51-2.md`: correctness against the code (41 anchors checked, 2 wrong), security, edge cases, UX.

Totals:
- **Issues found:** 59 (R1: 2 critical, 10 major, 26 minor; R2: 0 critical, 6 major, 15 minor).
- **Fixed without a decision:** 49, applied by two fixers and a follow-up.
- **Resolved by the maintainer:** 8 (P4-1..P4-8), plus 3 refinement rulings (P4-23..P4-25).
- **Writers' proposed amendments:** 30.  All are accepted, replaced by a P4 ruling, or closed; each section's Notes record which.

### Category results

| # | Category | Result | Main findings |
|---|---|---|---|
| 1 | Completeness | WARN, fixed | release tier missing (R1-8), guide page test (R1-23), dark theme check (R1-33), Quarto (R1-34) |
| 2 | Consistency | WARN, fixed | line numbering (R1-1, critical), failed-cell notes (R1-2, critical), text mode (R1-12), Makefile owners (R1-13), duplicate cases (R1-14) |
| 3 | Feasibility | WARN, fixed | uncommitted plan blocks W0 (R1-11), rule 9 vs guide build (R1-10), fixtures register (R1-5), count pins (R1-4), shell isolation (R1-6) |
| 4 | Security | WARN, fixed | startup file guards (R2-4), absolute path (R2-13), loader order (R2-14), sys.path documented (R2-20); escaping and sandbox confirmed |
| 5 | Scalability | pass | 10 MB display passes the rate limit; size documented; text mode |
| 6 | Edge cases | WARN, fixed | `l` runs `list` (P4-3, R2-11), bare/subcommand words (R2-9), CR line ends (R2-10), by() frame size (R2-21), -nogr after failure (R2-16), program bodies (R2-8) |
| 7 | User experience | WARN, fixed | JupyterLab trust wording (R2-2), misleading Graph-window note (R2-5), dash serve on the kernel host (R2-6), preview lines (P4-6) |
| 8 | Cost & complexity | WARN, fixed | fifth notebook dropped (R1-27), M15 reduced (R1-28), guide size capped (R1-26) |

### Refinement questions asked (18nov2026)

| Question | Answer |
|---|---|
| How are cell lines counted? | As the notebook numbers them (P4-1) |
| Failed cell: which skips are named? | Record the lines that ran (P4-2) |
| Abbreviations of scatter/line/tsline/tsrline? | Every spelling Stata draws (P4-3) |
| Widen rule 9 for the guide build? | Yes; CLAUDE.md edited (P4-4) |
| dash serve in a notebook? | Refuse (P4-5) |
| Saved-to lines in a notebook? | Only for named files (P4-6) |
| Quarto? | Maintainer checks if used (P4-7) |
| Guide example size? | Two frames, under 15 MB (P4-8) |
| Mixed dash and Stata graphs in one cell? | Fine, documented (P4-23) |
| A -show flag? | Not in v1 (P4-24) |
| IPython below 8? | Refuse with a message (P4-25) |

### Sections modified

- **All eight sections**, per `sections/index.md` "Phase 4 review" and "Fixer follow-ups".
- **51-06** gained task 51-06-08 (P4-26: dash_setup's namespace).
- **51-04** gained two tasks (dash serve refusal, saved-to lines and namespace).
- **51-07** dropped its fifth notebook.
- **The index** gained the P4 rulings, the updated interfaces and exact text, W0.0, WE.7, and merge rule R1's union of the truth script.
- **The PRD** §7 gained three lines (serve, -show, IPython 8).
