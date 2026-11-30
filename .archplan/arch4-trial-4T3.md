# ARCH-4: trial 4-T3, the page's library run inside Python and inside Stata (30nov2026)

Branch `architecture-consolidation`, at `b32aafaa`.  No product file changed.  The maintainer approved the trial of option B (`.archplan/arch4-trial-4T2.md`, section 5) on 30nov2026: one JavaScript library, run by the page and by the build.

## 1. What was installed

mini-racer 0.14.1 from PyPI: one wheel for macOS on Apple silicon, an 18.5 MB download, 64 MB installed (the engine 53 MB, its Unicode data 11 MB), no dependencies, ISC licence.  It went into a trial folder in the session's scratch space (`pip install --target`); neither the development Python nor Stata's Python changed, and the trial puts the folder on the path itself.  Nothing is left to undo.

The trial is `scripts/arch/trial_engine.py` (tests: `test/test_arch_trial_engine.py`, the functions that run without the engine).

    /opt/homebrew/bin/python3.14 -I scripts/arch/trial_engine.py <trial folder> [--parts load move wls fit moves]

Inside Stata, a do-file's `python:` block called `trial_engine.run(<trial folder>, <repository>, with_node=False)`, run by `scripts/stata_slot.sh` (`stata-mp -b`).

## 2. Results

| Check | Development Python 3.14 | Inside Stata (StataNow 19.5, its Python 3.13.9) |
|---|---|---|
| The engine starts (V8 14.4) | 25 ms a context (0.7 s the very first time after the install) | 48 ms |
| The page's library loads (352 KB, 268 functions) | 5 ms | 5 ms |
| Stata ends its batch run normally, and a later `python:` block still reaches the engine | | yes |
| 1,000,000 numbers moved in (base64 text) and out (the engine's own buffer) | 0.068 s in, 0.001 s out, unchanged | 0.059 s in, 0.001 s out, unchanged |
| The same by JSON | 0.43 s in, 0.21 s out | 0.38 s in, 0.19 s out |
| One call, JSON in and out | 0.13 ms | 0.10 ms |
| `dash_wls` and `dash_fitci_se` on test_js_fit_refit's 18 designs (weights, collinear, date-time offsets), against `_dash_wls` and `_dash_fitci_se` | largest relative difference 6.8e-15; df the same in all | 4.6e-15; df the same in all |
| The lfit, lfitci, lowess and lpolyci branches of the page script, 10,000 and 100,000 rows | identical to node's; within 4.4e-13 of Python's draw | within 1.7e-12 of Python's draw (node not run inside Stata) |
| Every move entry's whole filter script (316), in the engine against node, through `JsSession` with node's process swapped for the engine | 316 identical; a run takes 7 ms (median; node 48 ms with its start-up) | not run |

## 3. The build's first draw: time

On a page with a filter the page already runs these JavaScript rules after every move, under any option.  Option B changes only the build's first draw, which would take the JavaScript's time instead of today's Python's.  Python: `_dash_wls`, or the layer's whole mapper for a fit.  Engine: the same rule in the page's library, with moving the columns in included (a fit's data goes in as numbers written in the script's text, as the test harness writes them).

| Rule | Rows | Development Python s | engine s | Inside Stata: Python s | engine s |
|---|---|---|---|---|---|
| least squares | 10,000 | 0.0005 | 0.016 | 0.0008 | 0.018 |
| least squares | 100,000 | 0.005 | 0.128 | 0.016 | 0.145 |
| least squares | 1,000,000 | 0.040 | 0.799 | 0.195 | 0.901 |
| lfit | 10,000 | 0.032 | 0.020 | 0.143 | 0.034 |
| lfitci | 10,000 | 0.014 | 0.022 | 0.019 | 0.022 |
| lowess | 10,000 | 0.356 | 0.262 | 0.364 | 0.261 |
| lpolyci | 10,000 | 0.039 | 0.171 | 0.072 | 0.171 |
| lfit | 100,000 | 0.013 | 0.136 | 0.101 | 0.146 |
| lfitci | 100,000 | 0.018 | 0.152 | 0.143 | 0.139 |
| lpolyci | 100,000 | 0.101 | 0.491 | 0.214 | 0.528 |

lowess is quicker in the JavaScript than in today's Python.  Least squares, its bands and the local polynomials are slower on many rows: 5 to 10 times numpy's time on 100,000 rows, and on 1,000,000 the least squares takes 0.8 to 0.9 s where numpy takes 0.04 to 0.2 s.  The page already takes that long after every move: its rules were written to redraw (a design is an array of small row arrays), not for speed.

## 4. What the trial settles

- **Option B works.**  The library runs inside Stata's own Python process; it gives node's numbers exactly and Python's to within 2e-12; the page's whole filter script runs in it unchanged, for all 316 move entries.
- **Moving data is not the cost**: 0.06 s for a million numbers in, 0.001 s out.
- **Two costs remain**, and a plan must meet both:
  1. a call costs about 0.1 ms, so the build must call the library once per layer or column, never once per value;
  2. on 100,000 rows and more, least squares, its bands and the local polynomials take 5 to 20 times numpy's time, in the build's first draw as already in every redraw; typed-array versions (`Float64Array`) would speed both.  lowess is not among them: its JavaScript is quicker than today's Python.
- **Not tested**: Windows and Linux (wheels exist; the GitHub runner is Linux), more than 1,000,000 rows (the engine's memory limit), other Stata releases.

## 5. If option B is adopted

The plan, with user stories, requirements and a test plan, goes into `.archplan/PLAN.md` on the maintainer's word.  Its outline:

1. **The engine.**  One engine a Python session, the library loaded once, columns moved as binary; dash's setup installs mini-racer; a clear message where it cannot load.
2. **The 66 function pairs.**  The build calls the library once per layer; the Python halves are deleted; the twin registry and its tests follow.
3. **The 26 page-update pairs and the 6 uncalled ones.**  The build runs the page's own filter script at the start (4-T2: same picture on all 316; 4-T3: the script runs in the engine), with the test harness's model stand-in moved into the product.
4. **Speed.**  Typed-array versions of the rules measured slower than today's build on 100,000 rows and more (least squares and its bands, local polynomials, fractional polynomials), aiming at today's build times; they speed the page's redraws too.
5. **Help, setup and CI.**  The served code is switched to the library, not removed.

Risks to weigh: every user installs 64 MB more; a machine with no wheel for its platform cannot build pages; the project depends on one maintainer's package (mini-racer, released February 2026).
