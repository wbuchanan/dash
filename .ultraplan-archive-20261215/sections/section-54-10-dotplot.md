# Section 54-10: dotplot

Batch 54.6.  Depends on 54-03.  Risk: red.  Commit b532dbfc (10dec2026).

## Overview

`dash dotplot varname [if] [in] [, over() ...]` and `dash dotplot varlist [if] [in] [, ...]`: grammar `_dash_cmd_k_c_dotplot` in `_dash_cmd.ado`, page function `dash_c_dotplot` (with `dash_macro_num`, `dash_autocode`).

## User stories

- US-54-10.1 As a user I see Stata's dotplot: the stacked dots, the mean or median row, the bar rows, the x axis Stata writes.
- US-54-10.2 As a user of a saved page I move a filter and the dots are stacked again from the kept rows.

## Technical requirements

- TR-54-10.1 Stata's own `dotplot ..., showgr` runs first without drawing: its refusals and `r(nx)`, `r(ny)` are Stata's (returned by dash too).
- TR-54-10.2 Layers `scatter v v`: the dots; with `bar` two rows of "-" labels (mean less/plus SD, or the quartiles with `median`); with `mean`/`median` a row of plus signs.  A typed `msymbol()` list replaces every own symbol, as in Stata; `mcolor()`/`msize()` reach the dots only.
- TR-54-10.3 The page function groups the values as dotplot.ado does (`ny()`, `bounded`, `nogroup`, the unlisted `exact_y`, `ylog`, `xlog`), with macro precision (16 digits) where the ado passes numbers through macros; a dot's x is the column plus its place in the stack over `nx()`, about the column with `center`; one uncentred column counts under "Frequency".
- TR-54-10.4 The x axis: over()'s values by their value labels (a text over() coded as `encode` codes it; the temporary label is dropped only when dash made it), every `incr()`-th, at most 25; a list's variables by their labels; range as the ado writes it.
- TR-54-10.5 `_dash_cmd_take` reads a declared word that holds an underscore (`exact_y`).

## Decisions

- D-54-10.a `average()` (not in Stata's help) takes `mean` and `median` only; another egen function is refused with a dash line (BUGS.md).
- D-54-10.b After a filter move the x axis keeps the build's range and labels.

## Tests

- `test/test_cmd_forms.py` TestDotplot: 18 fixture cases (and, in the trial folder, 15 probe cases incl. ylog/xlog) equal to Stata's plotted numbers float for float, r(nx) equal; a text over(); the layers.
- `test/test_cmd_forms_chrome.py`: the filter-move loop also dotplot.
- `test/test_wp54_truth.cscript` S10: Q5410-1 refusals (12 + 3 drawn), Q5410-2 r(nx)/r(ny), stored layers, the x axis, no label or global left.
- Page function record: three entries merged alone (320 functions with vectors, 2081 vectors).
- Eight pairs `docs/bugs/pairs/dp-*`, all "cannot be seen".  Seen in the whole images and within 2%: a list's x labels 6 px lower, the y axis 8 px left; with `bar` the x axis line 8 px higher.

## Lessons

- `\d` inside the page library's Python string warns; write `[0-9]`.
- A truth needle holding ``` breaks Stata's parsing; match with a regular expression instead.
