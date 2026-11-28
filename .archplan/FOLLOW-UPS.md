# Follow-ups noted during the architecture work

Things found on the way that are not part of a package and are not bugs in what dash does.  Each says what was seen, why it matters and what a better arrangement would be.

## 1. Two tests read a planning document (noted 25nov2026)

**What failed.**  `test/test_help_claims_notebooks.py::TestBehaviourClaims::test_the_size_is_the_measured_one` and `::TestFrontEnds::test_named` stopped with `FileNotFoundError` for `.ultraplan/research/trial-run.md`.

**Why.**  Both tests open that file and read rows of its measurement table:

| Test | Reads | Checks |
|---|---|---|
| `test_the_size_is_the_measured_one` | the row starting `\| M6 \|` | that it says "adds 1,723,757 bytes" and "about 1.12 times", and that the help's "Size and data" paragraph says "about 1.1 times the page's own size: 1.7 MB for a scatter of 74 points" |
| `test_named` | the rows starting `\| M13 \|` and `\| M14 \|` | that they say "Not checked" and "(not checked)", and that the help names VS Code and Quarto only as expected to work |

`.ultraplan/` holds the plan of the work package in hand.  When the next plan was written (24nov2026) the finished WP-51 plan, this file included, was moved to `.ultraplan-archive-20261124/`, and the two tests lost their input.  Nothing in dash had changed.  The file was put back on 25nov2026, on the maintainer's word, as a copy of the committed one; the archive keeps its copy too.

**Why this is fragile.**

- A test of the product depends on a file whose folder is replaced every time a new plan is written, so the tests break on a routine step that touches no code.
- The tests pin the wording of a table row in a working document (`"adds 1,723,757 bytes"`), not a measurement: the number is not re-measured, so the test cannot tell whether the help's "1.7 MB" is still true.
- The same holds for two other tests that read `.ultraplan/handoff/DROPIN-REMAINING.md` (`test/test_tracker_accuracy_p16.py`, `test/test_tracking_documents.py`); they survived only because `handoff/` was left in place.

**What better tests would do.**

1. **Hold measured facts in a fixture.**  Move the measurements the help quotes (frame size, page size, the list of front ends checked and not checked) into a small committed fixture under `test/fixtures/`, with the generator and date in its `_meta` like every other fixture, and have the tests read that.  The planning document can then be archived freely.
2. **Measure the size claim.**  Build the inline frame for a scatter of 74 points in the test (or in the fixture's generator) and compare its size with the page's, so "about 1.1 times, 1.7 MB" is checked against what dash writes today, within a stated tolerance.
3. **Keep "tested / not checked" as a fixture of record.**  Which front ends a person checked cannot be measured by a test; a fixture row with the date and who checked is the honest form, and the test compares the help with it.
4. **Guard the rule.**  One test that no file under `test/` opens a path beginning `.ultraplan` would stop the pattern coming back (the two `DROPIN-REMAINING.md` readers would need the same move first).

**Done 27nov2026, but for the measurement.**  Points 1, 3 and 4: the rows the four tests read are copied word for word into `test/fixtures/notebook_trial_facts.json` and `test/fixtures/dropin_remaining_p2.json`, the tests read those, and `test_tracker_accuracy_p16.py::test_no_test_opens_a_planning_file` guards the rule.  Point 2 is not done: the size is still the figure measured on 19nov2026, not measured by a test (it needs a notebook kernel).

## 2. `_dash_panel_source_rows` depends on renderer order (noted 27nov2026; confirmed and fixed 28nov2026)

**What was seen.**  Writing unit tests for the function: a figure with a plain renderer on source S, then a renderer on the same S through a filtered view, then one more source, returns the row count (5).  With the filtered renderer first it returns `None`, which is what its docstring says a source shared through a filtered view gives.  A source already counted is skipped before its view is looked at.

**Why it is not logged as a bug.**  No command was found that draws such a figure, so nothing dash does today is shown to be wrong.  The function decides whether a by() panel is hidden after a move.

**What would settle it.**  Find or rule out a spec that puts one source in a figure both plain and through a filtered view; if one exists, log it in BUGS.md, test first, and look at the view before skipping a seen source.

**Settled 28nov2026: it is a bug, logged and fixed.**  A layer with an `if` draws the panel's source through a filtered view, so `dash (scatter y x if ...) (scatter y x), by(g) filter(...)` is such a spec: the emptied panel stayed on the page with the `if` layer first and was hidden with it second.  BUGS.md, "A by() panel emptied by a filter stayed on the page when its first layer had an if"; test/test_by_panel_layer_order.py.

## 3. A release-tier test fails on the baseline (found 27nov2026, not diagnosed)

`test/test_scheme_chrome.py::TestHostileChromeKeys::test_an_absurd_tick_length_is_bounded[1e308]` fails under `/opt/homebrew/bin/python3.14`: it expects the tick length bounded to 5.33 and gets 0.0.  It fails the same way on `965e20a2`, before any architecture work, so nothing in this work caused it.  The Python release tier is run only at a release, which is why it went unseen.  **Diagnosed and fixed 27nov2026: the test was stale, dash is right.**  S3 batch 14 (`c8b66b5b`) made dash read a number past Stata's double range as twoway does, as missing, drawn as 0 in silence; this test still expected the default length and a note for `1e308`.  Measured again: under `gsize tick 1e308` twoway draws no tick and prints no note.  The `1e308` case is now its own test expecting no tick and no note; `-5` and `nan` keep the fallback.  One difference is left unfiled: with `1e308` twoway also moves the axis about 3% of the graph's width further out than with `gsize tick 0`, which dash does not copy.

## 4. Three places where the Python and the page script answer differently (found 28nov2026 by the twin registry; examined, none reaches a page)

1. **Thin-plate spline weights** (`_dash_tps_fit`, `dash_tps_fit`).  Python solves by numpy's least squares, the script by an eigen-decomposition, both leaving out directions below 1e-13 of the largest.  The weights differ by up to 1 part in 1,000 on an ill-conditioned system, as weights of such a system may; the surface they give was compared on nine point sets (5 to 74 points, two of them collinear): it differs by at most 1.1e-7 of z's range.  Too small to see (D89).  Closed.
2. **Weights that sum to zero** (`_dash_weight_norm` raises `ZeroDivisionError`; `dash_weight_norm` returns missing values).  Both copies keep only rows whose weight is above zero before they fit (`_layer_weights`; `dash_fit_rows`), so a sum of zero means no rows, and neither function is called with none.  Not reachable.  Closed.
3. **A null handed to the format writer** (`dash_fmt(null, ...)` writes `0`, or `01jan1960` under a date format; `_dash_fmt(None, ...)` writes `.`).  The page calls its writer from two places, and both answer `.` for a null before the writer is reached (the card's text in `dash_apply_kpis`; `_DASH_FMT_MODEL_JS` for ticks and tooltips); nothing in the script stores a null in a numeric column.  Not reachable.  Closed, left as it is: the writer's own answer for a null only matters if a third caller is written, and the twin registry's test would then show it.
