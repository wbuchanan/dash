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

On a page with a filter the script's time is what the page already takes after every move, whatever option is chosen; it bears on the options only through the build's first draw (section 4).  Python: the layer's whole mapper.  Script: the fit's branch of the page script under node (V8, the engine of Chrome and of mini-racer), node's own time without its start-up.  Other work loaded the machine (load average 20 to 60).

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

### B. JavaScript is the one definition (recommended)

**What it is.**  Each rule is written once, in the JavaScript library the page already carries to redraw after a filter move (330 KB, once a page).  When dash builds a page inside Stata, Python runs that same library in a JavaScript engine embedded in Python (mini-racer) to compute the first draw; it then asks Stata for ticks, prints its notes and writes the page as it does now.  Python's copies of the rules are deleted.

**Gain.**
- No rule is written twice.  The Python half of all 98 pairs goes: 66 replaced by calls into the library; the 26 page-update pairs and the 6 uncalled ones by the build running the page's own filter script once, which 3.1 shows already draws the same picture.  The 56 generated pairs can move into the library as well, and the translator be retired.
- The first draw and every redraw come from the same code, so they cannot disagree (the five differences of 3.1 go).
- A rule is fixed in one place, in one language.

**Cost.**
1. Every user installs mini-racer, V8 as a Python package (ISC licence; packages for macOS, Linux and Windows, on Intel and ARM; one package serves every Python from 3.10): an 18.5 MB download, 64 MB on disk (trial 4-T3).  On a platform without its package dash cannot build a page.  The project depends on one maintainer's package.
2. The build's first draw takes the page's own time for each rule, the time a redraw already takes.  For lowess that is quicker than today's Python (0.26 s against 0.36 s on 10,000 rows); for least squares it is slower on many rows (0.13 s against 0.005 s on 100,000; 4-T3).  The page itself does not change.
3. Work: an engine module; the Python halves deleted; the build running the page's filter script, with the test harness's model stand-in (`test/js_runner.py`, `JsSession`) moved into the product; the twin tests reshaped.

quickjs, the other embeddable engine on PyPI, is unsuitable: last release 2023, Python up to 3.12, no ARM Linux.

### C. Python is the one definition, the JavaScript generated from it

**What it is.**  What ARCH-4 has done for 56 pairs: a rule is written once in a restricted Python, and the translator (`scripts/py2js.py`) writes the page's JavaScript from it.  To finish, the 98 remaining rules would be written that way too.

**Gain.**
- Nothing new for users to install.
- The page does not change.

**Cost.**
1. The restricted Python has no numpy (the translator reads loops), so the build would run the whole-column rules (least squares and its bands, local polynomials, kernels, percentiles, bins, medians) as plain Python loops: least squares on 100,000 rows took 0.29 s against numpy's 0.006 s (fits family, 29nov2026), slower than option B's 0.13 s.  The way round, teaching the translator numpy, is a compiler project of its own.
2. The 26 page-update pairs and the 6 uncalled ones change the page's models and cannot be translated as they are: each would be split into a shared core and two thin wrappers, so about 32 pairs of wrappers stay written twice.
3. Work: the translator extended; the column rules rewritten; the page-update rules split.

## 5. Recommendation

B, decided by a short trial:

1. Install mini-racer into the development Python (3.14) and into Stata's Python (`/opt/anaconda3`): one wheel from PyPI, about 20 MB.  This download needs the maintainer's approval.
2. Check it runs inside Stata: `stata-mp -b`, a `python:` block that loads the library and calls it.
3. Time moving 10,000, 100,000 and 1,000,000-row columns in and out, and one call's own cost.
4. Run `dash_wls` and one fit through it and compare with today's Python.

If it runs inside Stata and moving a 1,000,000-row column takes well under a second, the plan for B goes into PLAN.md in four stages: the engine and its calls; the 66 function pairs; the build running the update script for the 26; dash's setup, help and CI.  If it does not, C.

The trial ran on 30nov2026 (`.archplan/arch4-trial-4T3.md`): it runs inside Stata, moves a million numbers in 0.06 s, and gives node's numbers exactly.  On 100,000 rows and more the build's first draw of least squares and local polynomials would take the page's own time, 5 to 20 times numpy's.
