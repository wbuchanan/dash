# ARCH-4: trial 4-T2, one library for the page and the build (30nov2026)

Branch `architecture-consolidation`, at `1a595ac8`.  No product file changed.  The maintainer asked (30nov2026) whether Python could run the page's own script (option 3), and offered another way: one standard set of JavaScript functions put into every saved page.  Either way, find how to consolidate the pairs still written by hand.

## 1. What is left

98 pairs are still written twice by hand (`test/js_twins.py`); 56 more are one definition already (generated).

| Kind | Pairs | What it is |
|---|---|---|
| compared on recorded calls | 40 | bit for bit (31), as a tuple (6), to the last digits (3) |
| recorded calls, different arguments or results | 26 | mostly work on whole columns: fits, dates, statistics |
| update the page's models | 26 | read and write Bokeh models (23) or the script's own state (3) |
| never called by a recorded move | 6 | |

Generation stopped at whole-column work: written as the plain loops the translator needs, Python's weighted least squares ran 14 to 50 times slower than with numpy.

## 2. Why the build needs the drawn values

Python computes the first draw while the page is built because four jobs then need what the rules compute, and only the build can do them:

1. **Stata's own ticks for ranges dash computes.**  Inside Stata the build asks Stata's `_natscale` for every axis range it draws (up to 256 a build), including ranges known only once a fit, band or density is computed.  A page cannot ask Stata; it uses a model that agrees with 261 of 264 measured axes.  It misses price `#4` (Stata 5000(5000)15000, model 0(5000)15000), trunk `#2` and `#3`, and `qfitci ... || scatter` (Stata 10(10)40, model 0(10)40); BUGS.md "The natscale model misses three of the 264 axes twoway drew".
2. **A page without a filter stores only what is drawn.**  lfit stores its 100 points, not the rows (sizes in 3.3).
3. **Notes in Stata's Results window that read drawn values**, such as a layer that drew nothing (`_dash_note_empty_layer`).
4. **The tests.**  4,431 test functions in 146 files read the values the build drew.

The served application (suspended) also computes in Python after each move.  So "Python runs the page's JavaScript" means: the build takes these values from the one library the page carries, not from copies of its own.

## 3. Measured

### 3.1 The page's script draws the first draw

`scripts/arch/trial_first_draw.py` (tests: `test/test_arch_trial_first_draw.py`).  For each of the 316 frozen move entries (37 of the record's 44 layer types), the build drew the page; the page's own filter script then ran under node with the filter at its starting value (all rows), and every model was compared with Python's draw, callback text aside.

| Result | Entries |
|---|---|
| same values (only the writing differs: a binary array or a list, None or NaN, 3 or 3.0, a column's place in its table) | 224 |
| numbers within 1e-9 of their size | 87 |
| differ | 5 |

The five: four filled contours, where every band covers the same area to 1e-9 but the script writes it as an outline with a hole and Python as one outline (the outline is not drawn: its width is 0); and one weighted degree-3 lpolyci (`[aw=price]`), whose two copies agree to about 7 significant digits (a badly conditioned local cubic, solved in two orders).  Neither shows in the picture.  Both are one job done two ways, which one definition removes.

Limit: what the script never writes stays as Python drew it.  The trial shows that wherever the script writes, it writes what Python drew.  It does not show the script could draw what it never touches: scatteri, pci and pcarrowi draw from their own values, and 7 layer types have no move entry.

### 3.2 Time to compute

Python: the layer's whole mapper.  Script: the fit's branch of the page script under node (V8, the engine of Chrome and of mini-racer), node's own time without its start-up.  Other work loaded the machine (load average 20 to 60).

| Layer | 10,000 rows: Python s | script s | 100,000 rows: Python s | script s |
|---|---|---|---|---|
| lfit | 0.031 | 0.013 | 0.037 | 0.086 |
| lfitci | 0.013 | 0.014 | 0.019 | 0.092 |
| qfitci | 0.012 | 0.020 | 0.025 | 0.122 |
| fpfitci | 0.016 | 0.074 | 0.041 | 0.358 |
| lowess | 0.361 | 0.174 | not run | not run |
| lpolyci | 0.034 | 0.067 | 0.112 | 0.322 |
| mband | 0.011 | 0.004 | 0.015 | 0.025 |
| mspline | 0.010 | 0.004 | 0.015 | 0.026 |

At 100,000 rows the script takes 2 to 9 times numpy's time, under 0.4 s a layer.

### 3.3 Page size

The same data built without a filter (today's page: the drawn points) and with a dropdown filter (every row and the script library, what a page that draws itself would need), in KB.  Most of today's 1.4 MB is Bokeh's own script (`bokeh.min.js` is 1.2 MB).

| Layer | 1,000 rows: today | with rows | 10,000 rows: today | with rows | 100,000 rows: today | with rows |
|---|---|---|---|---|---|---|
| lfit | 1,425 | 2,204 | 1,424 | 2,775 | 1,614 | 8,938 |
| lowess | 1,435 | 2,215 | 1,516 | 2,867 | 2,351 | 9,676 |
| kdensity | 1,428 | 2,204 | 1,428 | 2,687 | 1,618 | 7,973 |
| histogram | 1,492 | 2,262 | 1,536 | 2,789 | 2,253 | 8,604 |
| lpolyci | 1,449 | 2,231 | 1,449 | 2,803 | 1,638 | 8,965 |

## 4. The options

### A. The page computes its own first draw

Every page carries the library and its rows and draws itself when opened; Python computes nothing the script computes.  It draws correctly (3.1).  It costs:

1. every computed axis takes the model's ticks, not Stata's (section 2, item 1);
2. pages without a filter grow: lfit at 100,000 rows from 1.6 MB to 8.9 MB;
3. the notes that read drawn values have nothing to read;
4. each of the 4,431 tests would have to run the page under node to read a value;
5. the served application keeps its Python copies (served code is kept), so those pairs stay two.

### B. One library, run by the page and by the build (recommended)

The standard set of functions the maintainer describes becomes the one definition of every rule.  Every page that redraws carries it, as now (330 KB, once a page).  The build runs the same library once, in a JavaScript engine inside Python, to get the first draw; it then asks Stata, prints its notes and writes the page as now.  Python keeps no copy of a rule.

- **Engine.**  mini-racer 0.14.1 (February 2026, ISC licence): V8 as a Python package.  Wheels for macOS (Apple silicon, Intel), Linux (x86-64 and ARM; glibc 2.27 or later, or musl) and Windows (x64, ARM); one wheel serves every Python from 3.10 (dash needs 3.11); 15 to 22 MB.  quickjs, the other embeddable engine on PyPI, is unsuitable: last release 2023, Python up to 3.12, no ARM Linux.
- **What it would remove.**  The Python half of all 98 pairs: 66 by calling the library's functions; the 26 page-update pairs and the 6 uncalled ones by running the page's own update script at the start, which 3.1 shows already draws the same picture.  The 56 generated pairs could move to the library too, and the translator be retired.
- **Costs and risks.**
  1. A new install requirement for every user (dash's setup would install it).  Where the package cannot load, dash cannot build a page.
  2. Whole-column work 2 to 9 times slower at 100,000 rows (3.2).
  3. Not yet run inside Stata's own Python process.
  4. Moving columns into the engine and back costs time, not yet measured.
  5. The 26 page-update pairs need the test harness's model stand-in (`test/js_runner.py`, `JsSession`) moved into the product.

### C. Extend the generator to whole-column work

Python stays the definition; the translator learns a subset of numpy (element-wise arithmetic, sums, masks, sorting) and writes loops for the page.  Nothing new to install, and Python stays fastest.  It leaves the 26 page-update pairs (each needs a shared core and two thin wrappers, as the small helpers got) and the 6 uncalled ones (they need recorded calls first).  Risks: the translator's size, and numpy's order of summation against plain loops (results agree to the last digits, not bit for bit).

## 5. Recommendation

B, decided by a short trial:

1. Install mini-racer into the development Python (3.14) and into Stata's Python (`/opt/anaconda3`): one wheel from PyPI, about 20 MB.  This download needs the maintainer's approval.
2. Check it runs inside Stata: `stata-mp -b`, a `python:` block that loads the library and calls it.
3. Time moving 10,000, 100,000 and 1,000,000-row columns in and out, and one call's own cost.
4. Run `dash_wls` and one fit through it and compare with today's Python.

If it runs inside Stata and moving a 1,000,000-row column takes well under a second, the plan for B goes into PLAN.md in four stages: the engine and its calls; the 66 function pairs; the build running the update script for the 26; dash's setup, help and CI.  If it does not, C.

The trial ran on 30nov2026 (`.archplan/arch4-trial-4T3.md`): it runs inside Stata, moves a million numbers in 0.06 s, and gives node's numbers exactly; whole-column rules need typed-array versions to keep build times.
