# Section 55-08: marginsplot, core

> Written 11dec2026 from the outline (TR-55.10 as amended by A-68), `marginsplot_rules_truth.json` and a probe of the graph object (trial folder x16).  Batch 55.4.  Depends on 55-02.  Risk: red.  Case-id prefix: Q5508.

## Overview

**After.** `margins ...` then `dash marginsplot [, xdimension() plotdimension() bydimension()]` draws Stata's graph from Stata's numbers: the margins, their intervals, the title, the axis titles and labels, the legend, and with `bydimension()` one panel a level.

## Measured (11dec2026)

- The graph's command is written with `||` between plots, a last piece `|| if <tempvar> == 1 , <options>`, and `nodraw name(<g>) saving()`; a by() graph adds `by(<tempvar>, title(...) note("") legend(off))`.
- `xlabel(<values>) xlabel(, valuelabels)`: the labels are not in the serset `serset use` loads; they are in the graph object, `.<g>.plotregion1.plot<k>.serset.sers[<x>].vlabs.__D_<value>`; the ticks' values in `.<g>.xaxis1.major.ticks[i][1]`.
- A by() graph (`graphfamily` "by", `.n` panels): each `.graphs[i]` holds its plots and sersets, its subtitle (`.subtitle.text[1]`) and its axis titles, and an empty `.command`; the whole graph's command is the top one.
- `graphdimension()` leaves graphs `<g>1`, `<g>2`, ... and none named `<g>` (section 55-09).
- r(cmd) is still "margins" after marginsplot.

## How

1. `_dash_cmd_sp_bars(line)`: a command written with `||` becomes the parenthesised form the ride reads; the global `if` goes (the points are stored).
2. The ride drops `saving()`, `by()` and the route's `name()`/`nodraw`, and writes `xlabel(, valuelabels)` (and `ylabel`) as the ticks with their labels, read from the object by the route (`_sp_vlx`, `_sp_vly`).
3. Family `by`: panels read as a combined graph's are (55-04), every panel's text the top command's; each member carries its panel and the panel's subtitle (`sub`); the grid's pairs say it is a by() graph (`pg_by`) and carry by()'s own options (`pg_words`).  The renderer draws such a grid as by() draws: shared axes, titles once, by()'s title, boxed subtitles; a legend the graph asks for is by()'s one.
4. No graph of the route's name (several graphs): refused, 198, "several graphs (graphdimension()) are not drawn yet"; Stata's graphs are dropped.
5. r(): Stata's command's, so a second `dash marginsplot` after one `margins` draws.

## Tests

Truth block S08: layers equal Stata's plots for the default and each dimension option over one-, two- and three-factor margins and `at()`; value labels and legend texts stored; by() panels and subtitles; a second marginsplot after one margins; refusals (301 "previous command was not margins", 101, 601).  Python: a by() grid from stored points draws its panels with shared ranges and subtitles.  Pairs: `mp-factor`, `mp-two`, `mp-at`, `mp-by`.

## As built (11dec2026, `34d915ea`)

Built as planned, with these differences: the value labels are computed in the route (locals `_sp_vlx`, `_sp_vly`) only when Stata's command holds `valuelabels`; by()'s own options go to the caller's local `_sp_byo` and to `pg_words`; a first panel's trailing options are moved beside its first plot before later panels' plots follow (`_dash_cmd_sp_panel`).  r(): dash.ado sets the caller's r() aside over its own loading (`_dash_rload`), and a refused command form restores the copy `_dash_r0` (both were bugs, BUGS.md).  Legend: `_dash_key_style_id` reads a stored layer's own type (bug, BUGS.md).  graphdimension() refused with "several graphs from one command (graphdimension()) are not drawn yet" and Stata's graphs dropped.  Tests: S08 Q5508-1..3; test_cmd_forms TestStoredPoints by-graph and key tests; pairs mp-factor, mp-two, mp-at, mp-by.  In a truth block the helper's own r() replaces that of margins: run margins before each case, and open a log before margins.
