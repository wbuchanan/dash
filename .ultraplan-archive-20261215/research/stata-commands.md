# Stata graph commands outside twoway -- research for WP-52+

Source: StataNow 19 at `/Applications/StataNow/ado/base/<letter>/` (ado, sthlp, class, scheme files),
read 24nov2026. One Stata batch run was made (error codes and name clashes, section A.9 and C);
everything else is from reading the sources. Paths below are relative to `ado/base/`.
"Line N" is the line where the statement starts in the ado file.

Status words used: **read** = taken from the source lines cited; **help** = taken from the help
file's syntax table; **known** = standard definition of the statistic, not re-read in the ado
(to be measured before use); **not examined** = not looked at in the time allowed.

Classification: **T** = twoway rewrite (existing twoway layers + data dash computes in Python);
**S** = Stata must compute the points from model results (dash draws them);
**C** = custom layout needing new drawing code. A suffix `+combine` means the command
assembles panels with `graph combine` (dash needs a panel grid with shared titles);
`+by` means it draws through `by()`.

---

## A. Graph families

Help files: `g/graph_bar.sthlp` (2,045 lines), `g/graph_dot.sthlp` (1,159), `g/graph_box.sthlp`
(1,285), `g/graph_pie.sthlp` (771), `g/graph_matrix.sthlp` (581). Minimum abbreviations are shown
with a colon (`o:ver` = `o` is enough). `gr:aph` abbreviates to `gr`.

### A.1 graph bar / graph hbar (help)

```
gr:aph bar  yvars [if] [in] [weight] [, options]
gr:aph hbar yvars [if] [in] [weight] [, options]
yvars:  (asis) varlist
      | (percent) [varlist] | (count) [varlist]
      | [(stat)] varname [[(stat)] ...]
      | [(stat)] varlist [[(stat)] ...]
      | [(stat)] [name=]varname [...] [[(stat)] ...]
```

- `(stat)`: `mean` (default when a variable is given), `meanci`, `median`, `p1`..`p99`, `sum`,
  `count`, `percent`, `min`, `max`, or any other `collapse` statistic (sd, semean, sebinomial,
  sepoisson, rawsum, iqr, first, last, firstnm, lastnm, ...). `meanci` (mean + CI spike with caps)
  is the only one `collapse` lacks. `p50` = `median`. `count` = number of non-missing values.
- yvars optional with `over()`: then `(percent)` is the default and percentages are over the
  over() variable.
- Weights: `aweight`, `fweight`, `pweight` (as `collapse`); `pweight` not with `meanci`. `iweight` refused (r(101)).

| Group | Options (minimum abbreviation) |
| --- | --- |
| group | `o:ver(varname[, over_subopts])` (repeatable; at most 3, or 2 with several yvars), `nofill`, `miss:ing`, `allc:ategories`, `groupyvars` |
| yvar | `asc:ategory`, `assecondc:ategory`, `asy:vars`, `per:centages`, `stack`, `cw` |
| look | `outergap([*]#)`, `bargap(#)` (default 0; % of bar width, may be negative = overlap), `inten:sity([*]#)`, `linten:sity([*]#)`, `pcyc:le(#)`, `bar(#, barlook_options)`, `cilevel(#)` (95), `ciline(line_options)` |
| legend/labels | legend_options, `nolab:el`, `yvar:options(over_subopts)`, `showyvars`, `blab:el(...)` |
| axis | `yalt:ernate`, `xalt:ernate`, `exclude0`, `yrev:erse`, axis_scale_options (`ysc:ale()`), axis_label_options (`ylab:el()`, `ytick()`, `ymlabel()`, `ymtick()`), `yti:tle()` |
| other | `text()` (x in [0,100]), `yline()`, aspect_option, std_options (title/subtitle/note/caption, `scheme()`, `name()`, `saving()`, `xsize()`, `ysize()`, `graphregion()`, `plotregion()`, `nodraw`, `scale()`), `by(varlist, ...)` |

over_subopts: `re:label(# "text" ...)`, `lab:el(cat_axis_label_options)`, `ax:is(cat_axis_line_options)`,
`gap([*]#)`, `sort(varname)`, `sort(#)` (height order of #th yvar), `sort((stat) varname)`,
`des:cending`, `rev:erse`, `catlabellist(numlist)`, `catlabeladdmax`, `catlabelformat(%fmt)`
(the last three not inside `yvaroptions()`).

Defaults (help unless noted):
- The numeric axis includes 0 unless `exclude0`. Bars in yvars order, groups in ascending order of the over() variable (value-label text shown; sorted by value).
- Several yvars, or `asyvars`: each yvar gets its own colour and a legend; one yvar with over(): one colour, categories labelled on the axis, no legend.
- `bargap(0)`; scheme gaps (s2color, `s/scheme-s2color.scheme` lines 230-233): `bar_gap 0pct`, `bar_groupgap 67pct`, `bar_supgroupgap 200pct`, `bar_outergap 20pct` (percent of bar width).
- Fill intensity `intensity bar full`, outline `intensity bar_line full` (lines 1285-1286); bar look by `p#bar` styles (below).
- `blabel()` default none (`barlabelstyle bar none`, line 2254); position `barlabelpos bar outside` (1894); gap `gsize barlabel_gap tiny` (171); text style `textboxstyle barlabel small_label` (1346). blabel choices per `blabel_option` help: `none|bar|total|name|group` with `pos:ition(outside|inside|base|center)`, `gap()`, `format()`, textbox_options (**not examined in detail**).
- Missing over() category dropped unless `missing`; statistics per yvar use that yvar's non-missing rows unless `cw`.
- Numeric axis: `axisstyle bar_scale_vert vertical_withgrid` / `bar_scale_horiz horizontal_withgrid`; categorical axes `bar_group horizontal_notick`, `bar_var horizontal_notick`, `bar_super horizontal_nolinetick` (lines 1825-1832). Region margin `margin bargraph bargraph` (744); plot region `areastyle bar_plotregion plotregion` (1498).
- Categorical label angle: horizontal by default (cat_axis_label_options `angle()`, `alternate`, `labsize()`, `labgap()`, `noticks` etc. -- **option list not examined**).
- Numeric-axis title default: the statistic and variable ("mean of price"); with several yvars the legend carries "mean of ..." labels (**known; measure**).

### A.2 graph dot (help)

Same yvars/stat grammar, weights and group/yvar options as graph bar, without `stack`. Always horizontal.

| Group | Options |
| --- | --- |
| group | `o:ver()`, `nofill`, `miss:ing`, `allc:ategories`, `groupyvars` |
| yvar | `asc:ategory`, `assecondc:ategory`, `asy:vars`, `per:centages`, `cw` |
| look | `outergap([*]#)`, `linegap(#)` (0 = all yvars on one line), `m:arker(#, marker_options)`, `pcyc:le(#)`, `linet:ype(dot|line|rectangle)`, `ndot:s(#)` (100), `dot:s(marker_options)`, `line:s(line_options)`, `rect:angles(area_options)`, `rwidth(size)` (usually .45), `[no:]ext:endline` (default extend), `lowex:tension(size)`, `highex:tension(size)`, `cilevel(#)`, `ciline()` |
| legend | legend_options, `nolab:el`, `yvar:options()`, `showyvars` |
| axis/other | as graph bar (`yalt`, `xalt`, `exclude0`, `yrev`, ysc/ylab/ytitle, `text()`, `yline()`, aspect, std_options, `by()`) |

over_subopts as bar, without `reverse`.

Scheme entries (s2color): `numstyle dot_num_dots 100` (50), `dot_extend_high/low 0` (51-52),
`relsize dot_gap neg100pct`, `dot_groupgap 0pct`, `dot_supgroupgap 67pct`, `dot_outergap 0pct` (235-238),
`gsize dot_rectangle third_tiny` (150), `symbolsize dots vtiny` (255), `symbol dots circle` (512),
`color dots black` (406), `color dot_line gs8`, `dot_arealine gs8`, `dot_area gs4`, `dotmarkline black` (396-399),
`linewidth dots vvthin`, `dot_line medthick`, `dot_area medium`, `dotmark thin` (1221-1224),
`dottypestyle dot dot` (2256), `yesno extend_dots yes` (2181), `barstyle dot dotdefault` (2250),
markers `markerstyle p#dot` (684...), axes `dot_scale_horiz horizontal_nogrid` (1833), `margin dotgraph bargraph` (746).
Measured: an unknown `linetype(foo)` draws with a note, r(0).

### A.3 graph box / graph hbox (help)

```
gr:aph box  yvars [if] [in] [weight] [, options]     yvars = varlist (numeric)
gr:aph hbox yvars [if] [in] [weight] [, options]
```
Weights: `aweight`, `fweight`, `pweight`.

| Group | Options |
| --- | --- |
| group | `o:ver(varname[, over_subopts])` (repeatable, max 3), `nofill`, `miss:ing`, `allc:ategories`, `groupyvars` |
| yvar | `asc:ategory`, `assecondc:ategory`, `asy:vars`, `cw` |
| look | `noout:sides`, `box(#, barlook_options)`, `pcyc:le(#)`, `inten:sity([*]#)`, `linten:sity([*]#)`, `medt:ype(line|cline|marker)`, `medl:ine(line_options)`, `medm:arker(marker_options)`, `cwhi:skers`, `line:s(line_options)`, `al:size(#)` (67), `cap:size(#)` (0), `m:arker(#, marker_options marker_label_options)` (outside values), `outergap([*]#)`, `boxgap(#)` (33) |
| legend | legend_options, `nolab:el`, `yvar:options()`, `showyvars` |
| axis | `yalt:ernate`, `xalt:ernate`, `yrev:erse`, ysc/ylab/ytitle (no `exclude0`: the axis is not forced to 0) |
| other | `text()`, `yline()`, aspect_option, std_options, `by()` |

over_subopts: `tot:al` (adds a total group; box only), `re:label()`, `lab:el()`, `ax:is()`, `gap([*]#)`,
`sort(varname)`, `sort(#)` (median order), `des:cending`, `catlabellist()`, `catlabeladdmax`, `catlabelformat()`.

Defaults:
- Box = 25th to 75th percentile, line at the median; whiskers ("adjacent lines") run to the upper and lower
  adjacent values; values beyond them are "outside values" drawn as markers (help lines 235-245).
  The adjacent values are Tukey's: the most extreme observations within 1.5 x IQR of the quartiles
  (**known**, from [G-2] Methods; the number is not in the sthlp -- measure, including the percentile
  rule and weighting).
- `alsize(67)`: adjacent line two-thirds of box width; `capsize(0)` (help 507-511). Scheme: `relsize box_fence 67pct`, `box_fencecap 0pct` (244-245).
- Gaps: `relsize box_gap 33pct`, `box_groupgap 100pct`, `box_supgroupgap 200pct`, `box_outergap 20pct` (240-243).
- `intensity box inten50`, `box_line full` (1287-1288); `yesno box_hollow no`, `box_custom_whiskers no` (2186-2187);
  `linestyle box_whiskers ci`, `box_median refline` (932-933); `medtypestyle boxplot line` (2258);
  `markerstyle box_marker refmarker` (634); per-series `areastyle/shadestyle/linestyle p#box`, outside-value markers
  `markerstyle p#box`, `linestyle p#boxmark`; `barstyle box boxdefault` (2251); axes `box_scale_vert vertical_withgrid` (1835-1836).
- Measured: no observations -> message "No observations to graph", r(0) (bar gives r(2000) "no observations").

### A.4 graph pie (help)

```
gr:aph pie varlist [if] [in] [weight] [, options]            slices = sum of each variable
gr:aph pie varname [if] [in] [weight], over(varname) [...]   slices = sum of varname within over()
gr:aph pie         [if] [in] [weight], over(varname) [...]   slices = frequencies within over()
```
Weights: `aweight`, `fweight`, `pweight`.

Options: `over(varname)` (one only; not with more than one variable -- r(198)), `miss:ing`, `allc:ategories`, `cw`,
`nocl:ockwise`, `ang:le0(#)` (default 90), `sort`, `sort(varname)`, `des:cending`,
`p:ie({numlist|_all}[, explode | explode(size) | c:olor(colorstyle)])` (explode default size 3.8),
`pl:abel({#|_all} {sum|per:cent|name|"text"}[, for:mat(%fmt) gap(size) textbox_options])`,
`pt:ext(#_a #_r "text" ["text" ...] [#_a #_r ...][, textbox_options])` (angle, radius),
`i:ntensity([*]#)`, `li:ne(line_options)`, `pcyc:le(#)`, `legend()`, std_options, `by()`.
No axes, no `text()`/`yline()`, no aspect option.

Defaults: first slice starts at 90 degrees (12 o'clock) and slices run clockwise (`numstyle pie_angle 90`,
line 54; `yesno pie_clockwise yes`, 2189); slices in variable order / ascending over() value unless `sort`;
no labels (`pielabelstyle default none`, 2260); legend always shown; `intensity pie inten90` (1289);
`color pieline none` (387), `linewidth pie medium` (1228), `linestyle pie_lines pie` (934),
`gsize pie_explode medium` (188), `gsize pielabel_gap zero` (189), `textboxstyle pielabel small_label` (1349),
`margin piegraph small`, `piegraph_region medsmall` (724-725), slice fills `areastyle/shadestyle p#pie` (864, 1643).
Measured: `angle0(400)` accepted; a non-positive total prints "sum of pie wedges is not positive", r(0).

### A.5 graph matrix (help)

```
gr:aph matrix varlist [if] [in] [weight] [, options]     at least 2 variables (r(102) otherwise)
```
Weights `aweight`, `fweight`, `pweight`: they size the markers as in scatter.

Options: `half` (lower triangle only), marker_options, marker_label_options, `jitter(#)`, `jitterseed(#)`,
`diag:onal(stringlist, textbox_options)` (a `.` keeps the default text), `diagopt:s(textbox_options)`,
`scale(#)`, `iscale([*]#)`, `max:es(axis_scale_options axis_label_options)`, axis_label_options
(`xlabel()`/`ylabel()` ... with `axis(#)` suboptions, axis by axis), `by()`, std_options.
All other twoway scatter options are accepted and ignored. `half`, `diagonal()`, `scale()`, `iscale()` are
unique; `jitter()`, `jitterseed()` rightmost; `maxes()` merged-implicit.

Defaults: full matrix (both triangles); diagonal cells show the variable labels (names if none); no jitter;
about three labelled values per axis (`special matrix_yaxis "ylabels(#3, angle(horizontal) axis(Y))"`,
`matrix_xaxis "xlabels(#3, axis(X))"`, lines 73-74), axes alternate sides around the outside; text and
marker size shrink as the number of variables grows (`iscale`: `special matrix_slope1 .3`, `matrix_knot1 4`,
`matrix_slope2 1`, lines 70-72). Scheme: `color matrix navy` / stcolor `stc1` (389; stcolor line 72),
`matrixmarkline`, `symbol matrix circle` (516), `symbolsize matrix medium` (258), `markerstyle matrix matrix` (633),
`gsize matrix_label medlarge` (142), `gsize matrix_marklbl small`, `color matrix_plotregion white` (410),
`yesno mat_label_box yes`, `mat_label_as_textbox yes` (2214-2215), `margin matrixgraph zero`, `matrix_plotreg small` (723-726),
axes `matrix_horiz horizontal_nogrid` (1837-1838), `seriesstyle matrix matrix` (2312).
Measured oddity: `graph matrix price mpg, half diagonal(a b c)` -> "option half not allowed", r(198)
(reason **not examined**; re-measure `half` alone and with 3 variables).

### A.6 by() in the families
All five accept `by(varlist, byopts)`; bar/dot/box also offer `over()` for groups inside one plot
(max 3 over(), or 2 when several yvars are given -- measured messages in A.9). by_option details (`total`, `missing`,
`rows()`, `cols()`, `[xy]rescale`, `legend()`, `note()`) are those of twoway by(), which dash already has.

### A.7 Scheme entries: where they are
`s/scheme-stcolor.scheme` is `#include s2color` plus overrides; almost every family entry lives in
`s/scheme-s2color.scheme`. stcolor overrides that matter here: `color p1..p15` = `stc1..stc15` (47+),
`color matrix stc1` (72-73), `anglestyle vertical_tick horizontal` (32), `yesno draw_major_hgrid yes` (33),
`yesno grid_draw_max yes` (34), `color box white`/`textbox white` (42-43), `gsize pbarlabel small` (12).
Per-series composite styles in s2color: `shadestyle p#bar|p#box|p#pie` (832, 848, 864), `areastyle p#bar|p#box|p#pie`
(1611, 1627, 1643), `linestyle p#bar|p#box|p#boxmark|p#dotmark` (989, 1005, 1085, 1101), `markerstyle p#box|p#dot`
(668, 684), 15 of each; they resolve to `color p#` with the family intensity (`intensity bar/box/pie`, 1285-1289;
plain `intensity p inten80`, 1300) -- the resolution chain through `style/*.style` files is **not examined**.
26 shipped scheme files in `s/`; each family must be read under every one (discovery ruling).

### A.8 Class files
The families are drawn by graph classes, not ado code (`bargraph_g.class`, `boxgraph_g`? `piegraph_g`, `matrixgraph_g`
names **not examined**; find with `ls ado/base/*/*graph_g.class`). The layout arithmetic (bar width, gaps, label
placement) is in those classes and is best measured from exported SVG rather than read.

### A.9 Errors measured (batch run, auto data)

| Command | Message | rc |
| --- | --- | --- |
| `graph bar` / `box` / `pie` / `dot` (nothing) | graph specification required | 198 |
| `graph bar make` | string variable make not allowed with statistic mean | 109 |
| `graph box make`, `graph pie make`, `graph matrix price mpg make` | string variables not allowed in varlist; make is a string variable | 109 |
| `graph bar price, over(nosuch)` | variable nosuch not found | 111 |
| `graph bar (foo) price` | (foo) invalid statistic | 198 |
| any family `[iw=]` | iweights not allowed | 101 |
| `graph bar (meanci) price [pw=mpg]` | pweights not allowed with statistic meanci | 198 |
| four over() (bar, box) | may not specify more than 3 over() options | 198 |
| two yvars + three over() | may not specify more than two by variables when a varlist is specified | 198 |
| unknown option | option junk not allowed | 198 |
| `graph pie price mpg, over(rep78)` | option over() invalid with more than one variable | 198 |
| `graph matrix price` | too few variables specified | 102 |
| `graph hbar price if price<0` | no observations | 2000 |
| `graph box price if price<0` | No observations to graph | 0 |
| `graph pie price if price<0` | sum of pie wedges is not positive | 0 |
| `graph matrix price mpg if price<0` | (none; draws empty) | 0 |

---

## B. Other graph commands

Common pattern (read in every file below): the command computes into tempvars, then runs
`version 8: graph twoway (<plot> ..., <default titles> `options') (<reference layer>, `rlopts') || `plot' || `addplot'`.
`_get_gropts ... getallowed(RLOPts plot addplot)` splits the user's options, so every twoway option passes through,
plus `rlopts()` for the reference line and `addplot()`. Legends are off (`legend(nodraw)`) unless addplot() is given.
None of the simple diagnostics leave variables behind unless `generate()` is listed.

### B.1 histogram and kdensity (the commands)

| Command | Syntax / state | How it draws | Calculation, results | Class |
| --- | --- | --- | --- | --- |
| `histogram` (`hist`) | `histogram varname [if] [in] [fw] [, d:iscrete bin(#) start(#) w:idth(#) den:sity frac:tion freq:uency percent kden:sity norm:al addl:abels barw:idth(#) hor:izontal binrescale normopts() kdenopts() addlabopts() by() twoway_options]` (`h/histogram.ado` line 5). Data only. | Line 243: `graph twoway (histogram v, ytitle() xtitle() legend(cols(1)) barwidth() `bmarg' horizontal by() ...) `KDEgraph' `Ngraph' `Lgraph'`. `kdensity` -> line 171 `(kdensity v, lstyle(refline) yvarlab("kdensity v") range() area(r(area)))`; `normal` -> line 184 `(fn_normden v, yvarlab("normal v") lstyle(refline) range() area())`; `addlabels` -> lines 197/210 a second `(histogram ..., recastas(scatter) msymbol(none) mlabel(_height) mlabposition(12 | 3 if horizontal) addlabopts)`. Overlays are scaled by `area()` so they match frequency/fraction/percent bars. `binrescale` recomputes bins per by-group (lines 124-143; not with freq/frac/percent overlays under by()). | Bins by `twoway__histogram_gen` (line 141, `display` prints "(bin=k, start=, width=)"); it has `gen()` and returns r(N), r(bin), r(width), r(start), r(min), r(max), r(area). The command itself returns nothing beyond those. | T |
| `kdensity` | `kdensity varname [if] [in] [fw aw iw] [, k:ernel(name) bw:idth(#) g:enerate(newx newd) n(#) at(var) nogr:aph nor:mal normopts() stu:dent(#) stopts() twoway_options]` (`k/kdensity.ado` line 10; old-style kernel words `biweight cosine epanechnikov gaussian parzen rectangle triangle epan2` still accepted). Data only. | Line 267: `graph twoway (line d m, title("Kernel density estimate") ytitle("Density") xtitle(label) legend(cols(1)) note("kernel = K, bandwidth = h")) `Ngraph' `Tgraph'`. `normal` (line 228): `(function normden(x, mean, sd), range(min max) yvarlabel("Normal density"))`; `student(df)` (line 236): `(function tden(df,(x-mean)/sd)/sd, range() yvarlabel("t density, df = #"))`. | Grid: n = 50 (or `min(n,N)`; `at()` uses that variable's values; lines 167-178); bandwidth default `0.9*min(sd, IQR/1.349)/N^0.2` (lines 196-200); grid from `min-h` step `(max-min+2h)/(n-1)` (204-207). `generate()` saves x and density; `nograph` skips the draw. r(bwidth), r(n), r(scale), r(kernel) (plus legacy r(width)). | T |

### B.2 Distribution diagnostics (all data only, all T)

| Command | Syntax | How it draws (file, line) | Calculation (read unless marked) | Notes |
| --- | --- | --- | --- | --- |
| `qnorm` | `qnorm varname [if] [in] [, g:rid rlopts() twoway_options]` | `q/qnorm.ado` 103: `(scatter v Z, sort ytitle(label) xtitle("Inverse normal") ylabels(,nogrid) xlabels(,nogrid))` + `(function y=x, range(Z) n(2) lstyle(refline) yvarlabel("Reference"))` | `P = i/(N+1)` on sorted v; `Z = invnorm(P)*sd + mean` (float) | `grid`: second y and x axes labelled at the 5/50/95 percentiles (ticks with grid at 10/25/75/90) and mean, +-1.645 sd; note "Grid lines are 5, 10, 25, 50, 75, 90, and 95 percentiles." |
| `pnorm` | `pnorm varname [if] [in] [, g:rid ...]` | `p/pnorm.ado` 39: `(scatter F P, sort ylabel(0(.25)1, nogrid) xlabel(0(.25)1, nogrid))` + `(function y=x, range(P) n(2))` | F = normal((v-mean)/sd), P = i/(N+1) (**known**); titles "Normal F[(v-m)/s]" vs "Empirical P[i] = i/(N+1)" | `grid` adds grid to both label sets |
| `qqplot` | `qqplot yvar xvar [if] [in]` | `q/qqplot.ado` 52: `(scatter Y X2, sort title("Quantile-Quantile plot"?) ...)` + `(function y=x, range(X2))` | quantiles of the two variables paired; the longer one is interpolated to the shorter's plotting positions (**known**; title text **not read**) | |
| `quantile` | `quantile varname [if] [in]` | `q/quantile.ado` 43: `(scatter Q F, sort xlabel(0(.25)1) xtitle("Fraction of the data"))` + `(line LINE F, sort lstyle(refline))` | F = (i-0.5)/N; reference line from (0,min) to (1,max) (**known**) | |
| `symplot` | `symplot varname [if] [in]` | `s/symplot.ado` 56: `(scatter ABOVE BELOW if _n<=midpt, title(v label))` + `(function y=x, range(BELOW) n(2))` | ABOVE = x(N+1-i) - median, BELOW = median - x(i); titles "Distance above median"/"Distance below median" (**known**) | |
| `gladder` | `gladder varname [if] [in] [, bin(#) w:idth() den:sity frac:tion freq:uency percent nonormal scheme() combine opts]` | `g/gladder.ado` 169: nine `histogram fv, ytitle("") xtitle("") nodraw` (with `normal` unless `nonormal`), then 156 `graph combine ..., l1title(ytitle) b1title(xlabel) note("Histograms by transformation")` | transforms cubic, square, identity, sqrt, log, 1/sqrt, inverse, 1/square, 1/cubic (**known**; panels skipped when undefined) | T+combine |
| `qladder` | `qladder varname [if] [in] [, g:rid scheme() ...]` | `q/qladder.ado`: nine `qnorm` panels, 118 `graph combine ..., l1title("") b1title(label) note("Quantile-Normal plots by transformation")` | as gladder | T+combine |
| `spikeplot` | `spikeplot varname [if] [in] [fw aw iw] [, r:ound(#) frac:tion root by() ...]` | `s/spikeplot.ado` 85: `(spike freq data if touse, ytitle("Frequency"|"Fraction"|"Root of frequency") xtitle(label) by())` | frequency of each distinct (rounded) value | by() allowed |
| `dotplot` | `dotplot varname [if] [in] [, over(groupvar) nx(#) ny(#) incr(#) [mean|median] bar [no]gr:oup bo:unded ce:nter exact_y ...]`; also `dotplot varlist` (one column per variable) | `d/dotplot.ado` 366: one `(scatter yc [bars] [mean/median] xc, msymbol(. ...) ylabel(,nogrid) xlabel(,nogrid) xscale(range(x0 x1)) legend(nodraw))` with x labels at group positions | y binned into `ny(35)` bins (unless `exact_y`), dots stacked sideways by `incr`; `bar` adds mean +- sd (or median + quartiles) as marker rows with `+`/dash symbols. r(nx) r(ny) r(xlower) r(xupper) r(xrange) | Longest of the group (512 lines); option `by()` is the old name of over() |

### B.3 Regression diagnostics (after regress/anova; logistic for lroc/lsens)

| Command | Needs | How it draws (file, line) | Values without drawing | Class |
| --- | --- | --- | --- | --- |
| `rvfplot` | e() of regress etc. | `r/rvfplot.ado` 22: `(scatter resid hat, options)` (y title "Residuals", x "Fitted values" from variable labels) | `predict, resid` and `predict, xb` | S (two predicts; could be T if dash re-fits OLS, not advised) |
| `rvpplot varname` | e() | `r/rvpplot.ado` 48: `(scatter resid var, ytitle xtitle)` | `predict, resid` | S |
| `avplot varname` | e() regress | `a/avplot.ado` 189: `(scatter resid evx, ytitle("e( y | X )") xtitle("e( x | X )") note("coef = , se = , t = "))` + `(line hat evx, lstyle(refline))` | two auxiliary regressions (y on others, x on others), residuals; r(coef), r(se) | S (re-fits in Stata; refits need the e(sample)) |
| `avplots` | e() | `a/avplots.ado` 42: `graph combine` of one `avplot` per regressor | as avplot | S+combine |
| `cprplot varname [, low:ess msp:line]` | e() | `c/cprplot.ado` 102: `(scatter resid var, sort)` + `(line hat var, sort lstyle(refline))` + optional lowess / mspline layers | component + residual = resid + b*x; line = b*x | S |
| `acprplot varname [, lowess mspline]` | e() | `a/acprplot.ado` 133: same composition; re-fits with x^2 added | augmented component-plus-residual | S |
| `lvr2plot` | e() | `l/lvr2plot.ado` 37: `(scatter h r, yline(mean h) xline(mean r))` | leverage `predict, hat` vs normalized residual squared | S |
| `lroc` | e() logistic/logit/probit/ivprobit (or `lroc depvar, beta()`) | `l/lroc.ado` 62: `(connected sens spec, sort ylabel(0(.25)1, grid) xlabel(0(.25)1, grid) note("Area under ROC curve = #"))` + `(function y=x, range(spec) n(2) lstyle(refline))`; `nograph` | sensitivity vs 1-specificity over predicted-probability cutoffs; r(area), r(N) | S |
| `lsens` | same | `l/lsens.ado` 62: `(connected sens spec p, ylabel(0(.25)1, grid) ytitle("Sensitivity/Specificity") xlabel(0(.25)1, grid) xtitle("Probability cutoff"))`; `genprob() gensens() genspec()`, `nograph` | generate options give all three series; r(N) | S |

### B.4 ROC family

| Command | Needs | How it draws | Values / results | Class |
| --- | --- | --- | --- | --- |
| `roctab refvar classvar [fw], graph [lorenz summary detail table ...]` | data | `r/roctab.ado`: nonparametric ROC as `(connected sens 1-spec)` + `(function y=x)` (lorenz form at line 214: `(connected cuma cumn, sort title("Lorenz curve") ylabel(0(.1)1) xlabel(0(.1)1))` + reference); ROC-form call site **not located** (likely via `_roccom1`/`roccomp` code) | trapezoid AUC; r(area) r(se) r(lb) r(ub) r(N) r(gini) r(pietra) r(cutpoints) | T |
| `roccomp refvar classvar [classvars] [fw], graph [by() separate binormal norefline test()]` | data | `r/roccomp.ado` 328-344: one `(connected y x, sort)` per classifier/group + reference line, `ytitle("Sensitivity") xtitle("1 - specificity") ylabels(0(.25)1, pgmgrid) xlabels(0(.25)1, pgmgrid)`; legend labels carry "ROC area: #" (**label text not read**) | r(N_g) r(p) r(df) r(chi2) r(V) | T (S with `binormal`, which runs rocfit) |
| `rocplot` | e() of `rocfit` | `r/rocplot.ado` 202: optional CI layer + `(scatter tpf fpf, ylabels(0(.25)1, grid) xlabels(0(.25)1, grid) note())` + `(line yhat fpf, sort)` + reference; `confband level()` | binormal fit; r(area) r(se) r(N) | S |
| `rocregplot` | e() of `rocreg` | `r/rocregplot.ado` (3,856 lines) 1166: `twoway <ROC lines> <reference function y=x, range(0 1)> <rcap CIs for roc()/invroc() points> <scatter points>, xtitle("False-positive rate") ytitle("True-positive rate (ROC)") xlabel(0(.25)1,grid) ylabel(0(.25)1,grid)`; `at#()`, `roc()`, `invroc()`, `classvars()`, `bfile()`, `btype()` | covariate-adjusted ROC, bootstrap CIs | S |

### B.5 Time series

| Command | Needs | How it draws | Values / results | Class |
| --- | --- | --- | --- | --- |
| `ac varname [, lag:s(#) gen:erate(newvar) l:evel(#) fft nogr:aph]` | tsset data | `a/ac.ado` 176: `(rarea -se +se lag in 1/lags, sort pstyle(ci) yticks(0, grid gmin gmax notick) note("Bartlett's formula for MA(q) 95% confidence bands"))` + `(dropline ac lag, pstyle(p1))`; addplot via `graph addplot ..., norescaling` (219) | autocorrelations, Bartlett SEs; default lags min(floor(n/2)-2, 40); `generate()` saves ac; no r() | T (needs tsset order/gaps) |
| `pac varname [, lags() generate() level() yw srv]` | tsset | `p/pac.ado` 224: `(rarea LCL UCL lag, pstyle(ci) yticks(0, grid ...) xtitle("Lag") note("95% Confidence bands [se = 1/sqrt(n)]") legend(cols(1)))` + `(dropline pac lag)` + optional `srv` `(scatter svar lag, pstyle(p2))` | partial autocorrelations by regression (or Yule-Walker with `yw`); `generate()` | T (regressions in Python) |
| `corrgram` | tsset | no graph: text table with character plots (`c/corrgram.ado`); "corrgram-related graphs" are `ac` and `pac` | r(ac#) r(pac#) r(q#) | none |
| `xcorr y x [, lags() generate() table noplot]` | tsset | `x/xcorr.ado` 126: `(dropline xc lag, yaxis(1 2) ylabels(-1(.5)1, axis(1)) ylabels(-1(.5)1, axis(2)) yticks(0, grid gmin gmax notick) xtitle("Lag") title("Cross-correlogram") legend(nodraw))` | cross-correlations; `generate()` | T |
| `pergram varname [, generate() nograph]` | tsset | `p/pergram.ado` 90: `(connected pg omega if omega<=.5, yaxis(1 2) ylabels(-6(2)6) on both axes, xlabels(0(.1).5) title("Sample spectral density function") note("Evaluated at the natural frequencies"))` | log periodogram via FFT; `generate()` | T |
| `cumsp varname [, generate()]` | tsset | `c/cumsp.ado` 72: `(connected spg omega if omega<=.5, yaxis(1 2) ylabels(0(.2)1) both axes, xlabels(0(.1).5) title() note())` | cumulative spectral distribution; `generate()` | T |
| `wntestb varname [, level() table]` | tsset | `w/wntestb.ado` 94: `(scatter xr w if w<=.5, ylabels(0(.2)1) xlabels(0(.1).5) title("Cumulative periodogram white-noise test") note("Bartlett's (B) statistic = #  Prob > B = #"))` + `(line yid xid, lstyle(refline))` + two `(line ..., pstyle(ci) yvarlabel(Limits))` | cumulative periodogram, Kolmogorov-Smirnov band; r(stat) r(p) | T |
| `xtline varlist [, ov:erlay i() t() by-opts]` | xtset (or i(), t()) | `x/xtline.ado` 139: `line yvars t, sort by(id)` (default: one panel per panel unit); 127: with `overlay` one `line ... if id==j` per unit, legend by unit label | none | T (+by) |
| `fcast graph varlist [, noci observed differenced ...]` | variables left by `fcast compute` | `f/fcast_graph.ado` 188-192: `graph twoway <rarea CI> (line stub t, pstyle(p1line) xtitle("") ytitle("")) (line observed t, pstyle(p2line)) if touse, by(group, note(""))` -- data reshaped long, one panel per forecast variable | values already in the data (prefix_var, _LB, _UB) | T (drawn from saved variables; +by) |
| `irf graph stat [, irf() impulse() response() noci level() lstep() ustep() individual iname() isaving() byopts()]` | active irf file (`irf set`) | `v/varirf_graph.ado` 638: `graph twoway <rarea CIs> <line stat step, pstyle(p#line)> if ..., by(irfname impulse response, byopts note) ytitle("") ylabels(#4, angle(horizontal)) xlabels(#4)`; `individual` draws separate graphs (683) with `subtitle(..., box bexpand)` | reads the .irf dataset (a Stata dataset: irfname, impulse, response, step, irf, stdirf, oirf, ...) | S (data file made by `irf create`; drawing itself is T+by) |
| `irf cgraph (spec1) (spec2) ...` | irf file | `v/varirf_cgraph.ado` 717-857: per-spec `(line var step, sort(step) pstyle(p1))` panels joined by `graph combine` | as above | S+combine |
| `irf ograph (spec1) ...` | irf file | `v/varirf_ograph.ado` 280-430: overlaid `(line stat step if irfname==.. & impulse==.. & response==..)` + `(rarea lcl ucl step ...)`, one `graph twoway` | as above | S |
| `estat sbcusum` | e() regress with tsset | `s/sbcusum.ado` 235-239: `(rarea lb ub time, pstyle(ci) yvarlabel("95 % CI"))` + `(line stat time)`; `generate()`, `nograph`, `ols` | recursive/OLS cusum; r(cusum) r(cvalues) r(statistic) r(level) r(df) r(tmins) r(tmaxs) | S |

### B.6 Survival

| Command | Needs | How it draws | Values / results | Class |
| --- | --- | --- | --- | --- |
| `sts graph [, by() strata() failure cumhaz hazard survival ci risktable() atrisk censored() lost enter per() tmax() tmin() noorigin adjustfor() plot#opts() ciopts() ...]` | stset data | `s/sts.ado` (5,393 lines): plots assembled then 3848 `graph twoway `plots''; step lines per group; CIs 3207-3238 `(rarea lb ub _t, sort connect(stairstep))` or `rline` with `ci`; at-risk / lost labels 3108-3122 `(scatter s _t, msymbol(none) mlabel() mlabposition(0))`; censor ticks; `risktable` writes a table of numbers at risk under the x axis (scheme `textboxstyle sts_risktable`, `gsize sts_risktable_tgap/lgap`) | Kaplan-Meier / Nelson-Aalen / smoothed hazard (kernel); `sts generate newvar = s|se(s)|lb(s)|ub(s)|na|h|n|d ...` and `sts list` give every plotted number without drawing | T for the curves (KM in Python, reacts to filters); **C** for `risktable` (text rows aligned to the x axis outside the plot) |
| `stcurve [, survival hazard cumhaz cif at#() kernel() width() outfile() range() ...]` | e() of stcox, streg, stcrreg, stintreg, mestreg ... | `s/stcurve.ado` 1350-1421: `(line prim nt, sort [connect(stairstep)] ...)` per `at()` set; titles from the model ("Cox proportional hazards regression") | `outfile(filename)` saves the plotted points; predicted functions at covariate means | S |
| `stphplot, by(varname) | strata(varname) [adjust() zero nonegative nolntime]` | stset; fits stcox inside | `s/stphplot.ado` 198-209: `(connected survi time, sort)` per group, `ytitle("-ln[-ln(Survival Probability)]") xtitle("ln(analysis time)")` | -ln(-ln S) per group | S (T for plain `by()` without adjust: KM based) |
| `stcoxkm, by(varname) [ties() separate obs#opts() pred#opts()]` | stset; fits stcox | `s/stcoxkm.ado` 229: `(connected obs_i _t, sort connect(stairstep))` + `(connected surv_i _t, sort)` per group | observed KM vs Cox-predicted | S |
| `ltable timevar [failvar], graph [survival failure hazard by() overlay ci ...]` | data | `l/ltable.ado` 343: `<CI rcap> (connected y x, sort pstyle(p1))`, by() panels; 406-418 overlay form | life-table estimates; table printed; `saving()` of the table | T (+by) |
| additional: `stci, graph`? / `strate ..., graph` / `stmh`? | stset | `s/strate.ado`, `s/stci.ado` call twoway (**not examined**) | | not examined |
| additional: `stintphplot`, `stintcoxnp`, `estat gofplot` (`s/st_gofplot.ado`, `s/stintreg_gofplot.ado`), `estat phtest, plot()` | stset/e() | twoway (**not examined**) | | S (expected) |

### B.7 margins

| Command | Needs | How it draws | Values | Class |
| --- | --- | --- | --- | --- |
| `marginsplot [, xdim:ension() plotdim:ension() bydim:ension() graphdim:ension() hor:izontal noci name() recast() recastci() ciopts() plotopts() plot#opts() ci#opts() bydimension(, label()) addplot() derivlabels allx:labels nolabels allsim:plelabels nosim:plelabels sep:arator() nosep:arator unique at()...]` | r() of the immediately preceding `margins` (or `margins, post` e()) | `m/marginsplot.ado` 551/554: `twoway `mplots' `ciplots'` (order swapped when CIs are areas): per plot-dimension level `(connected _margin xvar)` and `(rcap _ci_lb _ci_ub xvar)`; by()/separate graphs for the other dimensions; title "Predictive margins [of X] with 95% CIs" / "Adjusted predictions ..." / "Average marginal effects ..."; y title from `r(title)`/predict label; legend from the plot dimension | builds a temporary dataset from r(b), r(V), r(at), r(table) (`_marg_save`-style); the same numbers are in `r(table)` after `margins` | S |

### B.8 Multivariate

| Command | Needs | How it draws | Class |
| --- | --- | --- | --- |
| `screeplot [, neigen() mean meanlopts() ci[(...)]]` | e() of pca/factor/manova/ca/mca/mds/candisc... (or a matrix) | `s/screeplot.ado` 206: `(connected eigen number in 1/num, title("Scree plot of eigenvalues after pca"))` + optional `(function y = mean)`; with `ci` 213: `(rarea low high number, bstyle(ci))` + connected, `ytitle(Eigenvalues)`, legend "95% CI"/"Eigenvalues". r(eigvals) r(civals) | S (eigenvalues = e(Ev); trivial) |
| `loadingplot [, factors(#) components(#) combined matrix ...]` | e() pca/factor/candisc... | `l/loadingplot.ado`: 2 components -> scatter of loadings with `mlabel(varnames)`; more -> 150 `graph matrix ..., mlabel()` (default) or 202 `graph combine` of pairwise scatters (`combined`) | S (+ graph matrix / +combine) |
| `scoreplot [, factors(#) combined ...]` | e() + scores via predict | `s/scoreplot.ado` 154 `graph matrix`, 174 `graph combine`, else scatter | S (+ graph matrix / +combine) |
| `biplot varlist [, rowover() dim() std alpha() stretch() mahalanobis xnegate ynegate autoaspect separate nograph table rowopts() colopts() negcol ...]` | data only | `b/biplot.ado` 80 -> `_/_biplotmat.ado` 435-529: `twoway (pcarrow origin origin dim2 dim1 [column arrows, mlabel names]) (scatter dim2 dim1 [rows, optionally per rowover group])`, forced aspect ratio via `.aspect_axis_toolkit` | T (SVD in Python; arrows = pcarrow, which dash has) |
| `cabiplot` | e() of ca | `c/cabiplot.ado` 330-347: `(scatter rdim2 rdim1, pstyle(p1) mlab(rownames))` + `(scatter cdim2 cdim1, pstyle(p2) mlab(colnames))` + supplementary points; `origin`, aspect toolkit | S |
| `caprojection` | e() of ca | `c/caprojection.ado` 234-301: per dimension `(scatter y x, xtitle(Dimensions) xline())` with labels, one panel for rows and one for columns joined by `graph combine ..., title(CA dimension projection plot) note(... normalization) ycommon` | S+combine |
| `mcaplot [, combine overlay dimensions() ...]` | e() of mca | `m/mcaplot.ado` 386-459: scatter of category coordinates with `mlabel`, one graph per variable joined by `graph combine`, or `overlay` in one twoway | S+combine |
| `mcaprojection` | e() of mca | `m/mcaprojection.ado` 372-385: as caprojection; `graph combine ..., title(MCA dimension projection plot) ycommon` | S+combine |
| `mdsconfig [, dimensions() xnegate ynegate autoaspect ...]` | e() of mds/mdslong/mdsmat | `m/mdsconfig.ado`: scatter of configuration with `mlabel(labels)`, title "MDS configuration", aspect toolkit (lines 106-133; twoway call line **not located**) | S |
| `mdsshepard [, notransform separate byopts()]` | e() of mds | `m/mdsshepard.ado` 127: `(scatter y x, title("Shepard diagram") legend(off) aspectratio())` + `(function y=x, range(x))`; `separate`: `by(id1, compact legend(off))` (140) | S (+by) |
| `procoverlay` | e() of procrustes | `p/procoverlay.ado` 114/189: `scatter ylist, mlabel() || scatter yhatlist, mlabel() ||, aspectratio() legend(label(1 "Target") label(2 "Source"))`; more than 2 y's -> matrix-style branch (line 121+, **not examined**) | S |
| `cluster dendrogram` (`cluster tree`) `[clname] [, quick labels() cutnumber() cutvalue() showcount countprefix() countsuffix() countinline vertlabels horizontal labcutn ...]` | a hierarchical cluster analysis stored in the dataset (variables `_clus_#_id/_ord/_hgt` + characteristics) | `c/cluster_tree.ado` 290-347: segments generated into a frame (`GenQuickData`/`GenCenterData`), then `graph twoway pcspike y1 x1 y2 x2, pstyle(dendrogram) title("Dendrogram for <name> cluster analysis")` with leaf labels as axis labels; addplot via `graph addplot` | T in drawing (pcspike exists in dash) but the segment table comes from the cluster variables: compute in Python from `_ord`/`_hgt` (T) or copy Stata's frame (S). Not a custom class. Scheme: `style/*-dendrogram.style`, `intensity dendrogram full` |

### B.9 Quality control

| Command | Needs | How it draws | Results | Class |
| --- | --- | --- | --- | --- |
| `cchart defect_var unit_var` | data | `c/cchart.ado` 71: `(rline LCL UCL unit, sort pstyle(ci) yaxis(1 2) ylabels(,nogrid) xlabels(,nogrid) ylabels(lcl cbar ucl, axis(2)) yticks(cbar, grid gmin gmax axis(2)) note("# units are out of control"))` + `(connected defects unit, pstyle(p1))` | r(cbar) r(lcl_c) r(ucl_c) r(N) r(out_c) r(below_c) r(above_c) | T |
| `pchart reject_var unit_var ssize_var [, stabilized generate()]` | data | `p/pchart.ado` 158: same composition with `P` | r(pbar) r(lcl_p) r(ucl_p) ... | T |
| `rchart varlist [, std() ...]` | data | `r/rchart.ado` 171: `(rline LCL UCL sample ...)` + `(scatter range sample, pstyle(p1))` | r(central_line) r(lcl_r) r(ucl_r) ... | T |
| `xchart varlist [, mean() std() lower() upper()]` | data | `x/xchart.ado` 118: `(rline ...)` + `(scatter avg sample)`; `yticks(mean, grid axis(2))` | r(xbar) r(lcl_x) r(ucl_x) ... | T |
| `shewhart varlist` | data | `s/shewhart.ado` 46: `graph combine xchart rchart, cols(1)` | r() of rchart | T+combine |
| `serrbar mvar svar xvar [if] [in] [, sc:ale(#) mvopts()]` | data | `s/serrbar.ado` 37: `(rcap bot top x)` + `(scatter m x, pstyle(p1))`; bot/top = m -+ scale*s | none | T |
| `cusum yvar xvar [, generate() yfit() nograph nocalc]` | data (binary y) | `c/cusum.ado` 66: `(line cusum x, ytitle("Cusum (y)") xtitle(x))` | r(cusuml) r(zl) r(P_zl) r(cusumq) r(zq) r(P_zq) r(prop1) r(N); `generate()` | T |

Every control chart uses a second y axis (labels at LCL, centre, UCL) -- dash needs `yaxis(1 2)` with labels on axis 2.

### B.10 IRT, Bayes, treatment effects, power, lasso

| Command | Needs | How it draws | Class |
| --- | --- | --- | --- |
| `irtgraph icc|tcc|iif|tif [items] [, blocation plocation range() n() data(filename) ...]` | e() of irt | `i/irtgraph.ado` (1,881 lines) 1099: `twoway `flist' `tccplot' `tplot' `dlist' `ypci' || addplot` -- curves are `function` plots built from e(b); droplines for `blocation`/`thetas()`; titles "Item Characteristic Curve(s)" etc.; `data()` saves the points; r(xvals) r(yvals) for tcc | S (formulas from e(b); `data()` gives points) |
| `bayesgraph diagnostics|trace|ac|histogram|kdensity|cusum|matrix [params] [, byparm combine sep ...]` | Bayes MCMC results in memory/file | `b/bayesgraph.ado` (4,398 lines): `diagnostics` = `graph combine` of trace + histogram + ac + kdensity (line 1296, `cols(2) imargin()`); other kinds single twoway or combine (1443 "Trace plots"); `matrix` = scatterplot matrix of draws; multiple chains overlaid | S+combine (draws come from the simulation dataset; the four panel kinds are T once the draws are data) |
| `tebalance box [varname]` | e() teffects (matching/ipw) | `_/_tebalance_boxplot.ado` 127/152: `graph box xc xt [weight], by(raw/matched, ...)` | S (+ graph box, +by) |
| `tebalance density [varname]` | e() teffects | `_/_tebalance_density.ado` 337: `twoway (line d z if grp==t)` per treatment level, by(Raw/Matched or Weighted); r(bw...) r(N...) | S (+by) |
| `teffects overlap` (`teoverlap`) | e() teffects | `_/_teffects_overlap.ado` 217-222: `twoway (line den_t x_t)` per treatment level, `ytitle("Density")`; kdensity of predicted propensity scores; r(bwidth) r(n) r(scale) r(kernel) | S (predict ps in Stata; kernel density could be Python) |
| `power ..., graph[(graphopts)]` | none (computes) | `_/_pss_graph.ado` 307: `twoway `mplots'` -- `connected` lines of the result table (`r(pss_table)`), y = power/N/effect, x = first varying parameter, one line per other-parameter combination, by() for further dimensions; title "Estimated power for a two-sample means test", notes with fixed parameters; `ydimension() xdimension() plotdimension() bydimension() graphdimension() horizontal ...` | S (table in r(pss_table); layout rules like marginsplot) |
| `ciwidth ..., graph` | none | same `_pss_graph` | S |
| `coefpath` | e() lasso/elasticnet/sqrtlasso | `c/coefpath.ado` -> `lassograph coefpath` (`l/lassograph.ado`, 723 lines; twoway built in `_/_lassogph_coeff.ado`): one line per coefficient against L1-norm of standardized coefficients (or lambda), `xline` at selected lambda; multiple lassos joined by `graph combine` (512, 656) | S |
| `cvplot` | e() lasso | `_/_lassogph_cv.ado`: CV function vs lambda (log, reversed), `xline` at lambda CV / lse, optional se bars | S |
| `bicplot` | e() lasso | `_/_lassogph_bic.ado`: BIC vs lambda | S |

### B.11 Meta-analysis

| Command | Needs | How it draws | Class |
| --- | --- | --- | --- |
| `meta forestplot [cols] [if] [in] [, subgroup() cumulative() leaveoneout() columnopts() cibind() sebind() nullrefline() esrefline() noghetstats nowmarkers crop() ...]` | `meta set`/`meta esize` data | `m/meta_cmd_forest.ado` -> internal `graph fp` -> `f/fpgraph_g.class` with column classes `f/fpcolumn*.class`, `f/fpcolstyle.class`, `f/fpgraphstyle.class`; scheme has ~80 `fp*` entries (`textboxstyle fp...`, `gsize fpstudy_gap 8-pt`, `fpgroup_gap`, `fpoverall_gap`, `symbolsize fpcibarb`, `intensity fpgraph ...`) | **C** (text columns + CI plot column + diamonds, own class; no twoway) |
| `meta funnelplot [, metric() contours() n() random()/common()/fixed() by()]` | meta data | `m/meta_cmd_funnel.ado` 110 `twoway__meta_funnel_gen`, 209 `graph twoway `ciplot' `Cplots' `scatter' `esplot' || by || addplot`; y axis reversed (standard error), pseudo-CI lines (`recast(rline)` 401) or contour areas, vertical line at theta; r(theta) r(xmin) r(xmax) r(ymin) r(ymax) r(contours) | S (theta from meta; funnel lines are formulas -> could be T) |
| `meta labbeplot` | meta data, binary outcomes | `m/meta_cmd_labbe.ado` 203-236: `(function y=x, lstyle(refline) yvarlabel("No effect"))` + `(function y = x+theta, lp(dash))` + `(scatter y x [aw=w], msize("scheme labbe") msymbol(Oh) yvarlabel("Studies") title("L'Abbe plot"))`; square axes | S (weighted marker sizes) |
| `meta galbraithplot` | meta data | `m/meta_cmd_galbraith.ado` 123-131: `(rarea cil ciu x, pstyle(ci))` + `(function y = slope*x, pstyle(p2) yvarlabel("Regression line"))` + scatter of z vs precision + reference y=0 | S |
| `estat bubbleplot` | e() of `meta regress` | `m/meta_estat_bubble.ado` 132-145: `(rarea cil ciu x, pstyle(ci))` + fit line + `(scatter _meta_es x [aw=w], title("Bubble plot") msymbol(Oh) msize("scheme bubble") yvarlabel(Studies))` | S |

### B.12 Maps

| Command | Needs | How it draws | Class |
| --- | --- | --- | --- |
| `grmap [attribute] [if] [in] [using shp.dta] [, id() clmethod() clnumber() clbreaks() fcolor() ocolor() osize() legend... polygon() line() point() diagram() arrow() label() scalebar() ...]` | `spset` data or `_shp.dta` from `spshape2dta`; **needs `grmap, activate` once** (writes `grmap__activated.ado` to PERSONAL; `g/grmap.ado` 88-141) | `g/grmap.ado` 82 -> `g/g_spmap.ado` (1,583 lines; Pisati's spmap): section 15 composes one `graph twoway `GRAPH', ysize() xsize() aspect(AR) ...` (1546/1556) of `area` polygons (cmissing/nodropbase), lines, points, pie/bar diagrams, labels; class breaks by quantile/eqint/boxplot/stdev/kmeans/custom/unique; legend built by hand; no axes | **C** (choropleth classes, polygons with missing-separated rings, fixed aspect, own legend; supplementary layers each a sub-syntax) |

### B.13 Additional official graph commands found (not on the list)

Found by `g/graph_other.sthlp` and by grepping `ado/base/*/*.ado` for `graph twoway|twoway |graph combine|graph bar|graph box|graph matrix`.
None was examined beyond the file name unless a line is cited.

| Command | File | First view | Class (expected) |
| --- | --- | --- | --- |
| `lowess y x [, bw:idth() mean noweight logit adjust gen:erate() nograph ...]` | `l/lowess.ado` 168 | `(scatter y x, title("Lowess smoother") note("bandwidth = .8"))` + `(line sm x)`; r() none of note; `generate()` | T (**name clash**, section C) |
| `lpoly y x [, kernel() bwidth() degree() n() ci se() gen() nograph noscatter ...]` | `l/lpoly.ado` 354-388 | `(rarea cil ciu grid, pstyle(ci))` + `(scatter y x, pstyle(p1))` + line; title "Local polynomial smooth", note with kernel/degree/bandwidth; r(degree) r(ngrid) r(kernel) r(bwidth)... | T (**name clash**) |
| `npgraph` (after npregress kernel) | `l/lpoly_npreg.ado` | scatter + fitted line | S |
| `fracplot`, `fp plot` | `f/fracplot.ado`, `f/fp.ado` | component+residual scatter, fit line, CI area | S |
| `grmeanby varlist, summarize(var) [median]` | `g/grmeanby.ado` | means of a variable by levels of several factors, connected, labelled | T |
| `pchi`, `qchi` | `p/pchi.ado`, `q/qchi.ado` | chi-squared probability / quantile plots (as pnorm/qnorm) | T |
| `pkexamine`, `pksumm, graph` | `p/pkexamine.ado` | concentration-time line + fit | T |
| `tabodds ..., graph | ciplot` | `t/tabodds.ado` | odds by category with CIs | T |
| `strate ..., graph`, `stci ..., graph` | `s/strate.ado`, `s/stci.ado` | rates with CIs; survival with CI lines | T |
| `stintphplot`, `stintcoxnp` | `s/stintphplot.ado`, `s/stintcoxnp.ado` | interval-censored versions of stphplot/stcoxkm | S |
| `estat gofplot` (streg, stintreg) | `s/st_gofplot.ado`, `s/stintreg_gofplot.ado` | Cox-Snell residual cumulative hazard vs 45-degree line | S |
| `estat phtest, plot(varname)` | (stcox postestimation; file not located) | scaled Schoenfeld residuals + lowess | S |
| `varstable, graph`, `vecstable, graph`, `estat aroots` | `_/_arma_grcroots.ado`, `_/_vec_grcroots.ado` | eigenvalue roots on the unit circle (scatter + `function` circle, forced square aspect) | S |
| `estat acplot` (arima/arfima) | `_/_estat_acplot.ado`, `a/arfima_estat.ado` | parametric autocorrelations with CI | S |
| `bayesirf graph|cgraph|ograph`, `bayesfcast graph`, `bayesvarstable` | (via irf / `_/_varfcast_graph.ado`) | as irf/fcast, posterior summaries | S |
| `ivlpirf`/`lpirf` graphs | `i/ivlpirf_estat.ado` | irf-style | S |
| `bmagraph coefdensity|pmp|msize|varmap` | `_/_bmagraph_coefdensity.ado`, `_bmagraph_pmp`, `_bmagraph_msize` | densities, model-probability lines; `varmap` is a variable-inclusion map (cells) -- check against the D40 ruling before planning | S (varmap: C, maintainer ruling needed) |
| `estat trendplots`, `estat ptrends` graph, `estat grangerplot` (didregress) | `_/_did_trends.ado`, `_/_did_grangerplot.ado` | group mean lines; lead/lag coefficients with CIs | S |
| `estat atetplot`, `estat aggregation, graph`, `estat coefplot` (hdidregress/xthdidregress) | `h/hetdid_atetplot.ado`, `h/hetdid_coefplot.ado` | ATET by cohort/time with CIs | S |
| `estat eventplot` | `_/_xtswitch_doeventplot.ado` | event-study coefficients with CIs | S |
| `estat effectsplot` (mediate) | `_/_cma_estat_effectplot.ado` | effects with CIs | S |
| `categraph iateplot|gateplot|...`, `estat series` (cate) | `c/categraph_iateplot.ado`, `c/categraph_gateplot.ado`, `c/cate_series.ado` | treatment-effect plots | S |
| `estat coefplot`, `estat waldplot` (ivqregress), `sqreg` coefplot | `i/ivqreg_coefplot.ado`, `i/ivqreg_waldplot.ado`, `s/sqreg_coefplot.ado` | coefficient vs quantile with CI band | S |
| `lateoverlap`, `latebalance density` | `l/lateoverlap.ado`, `_/_iv_tebalance_density.ado` | as teoverlap / tebalance density | S |
| `h2omlgraph varimp|pdp|ice|roc|prcurve|rvfplot|rvpplot|scorehistory|shapsummary|shapvalues|permimp`, `h2omltree` | `h/h2omlgraph.ado` | bar charts, curves, SHAP beeswarm; tree diagram (h2omltree: not a twoway graph, likely external) | S; h2omltree C |
| `gsdesign ..., graph`, `gsbounds ..., graph` | (via `_pss_graph` or own; not located) | boundaries vs information fraction | S |
| `rocfit` -> `rocplot` (listed), `rocgold`? | `_/_roccom1.ado` | | covered / not examined |
| `ml graph`, `ml plot` | `m/ml_graph.ado`, `m/ml_plot.ado` | log-likelihood by iteration / profile | S (interactive ml sessions; low value) |
| `rreg, graph`; `_matplot`/`matrix plot`-style internals; `mopt`; `palette color|linepalette|symbolpalette|smclsymbolpalette` | `r/rreg.ado`, `_/_matplot.ado`, `p/palette.ado` | utilities, not data graphs | probably out of scope -- maintainer to rule |
| `teffects psmatch` internals | `_/_teffects_psmatch.ado` | calls twoway for a helper (not a user graph?) | not examined |
| `stcurve` relatives (`stintcox`, `stmgintcox`), `estat sbsingle`? `tsline`/`tsrline`/`line`/`scatter` | | already twoway | skip |

### B.14 Counts (listed commands; additional ones not counted)

- **T (32):** histogram, kdensity, qnorm, pnorm, qqplot, quantile, symplot, gladder (+combine), qladder (+combine),
  spikeplot, dotplot, roctab graph, roccomp graph, ac, pac, cumsp, pergram, xcorr, wntestb, xtline, fcast graph,
  sts graph (curves), ltable graph, biplot, cluster dendrogram, cchart, pchart, rchart, xchart, shewhart (+combine),
  serrbar, cusum. (Six of them -- gladder, qladder, shewhart, fcast graph, xtline, ltable -- need combine/by layouts.)
- **S (43; irtgraph counted once):** rvfplot, rvpplot, avplot, avplots, cprplot, acprplot, lvr2plot, lroc, lsens, rocplot, rocregplot,
  irf graph, irf cgraph, irf ograph, estat sbcusum, stcurve, stphplot, stcoxkm, marginsplot, screeplot, loadingplot,
  scoreplot, cabiplot, caprojection, mcaplot, mcaprojection, mdsconfig, mdsshepard, procoverlay, irtgraph (4 kinds),
  bayesgraph, tebalance box, tebalance density, teffects overlap, power graph, ciwidth graph, coefpath, cvplot, bicplot,
  meta funnelplot, meta labbeplot, meta galbraithplot, estat bubbleplot.
- **C (2 + 1 part):** meta forestplot, grmap; plus the `risktable` part of sts graph.
- No graph: corrgram.

Totals: T = 32, S = 43, C = 2, no graph = 1.

### B.15 Layout needs that recur (new for dash)

1. `graph combine` with shared outer titles (`l1title`, `b1title`, `note`, `ycommon`/`xcommon`, `cols()`, `imargin()`, `altshrink`):
   gladder, qladder, avplots, shewhart, irf cgraph, caprojection, mcaplot, mcaprojection, loadingplot/scoreplot (`combined`), lassograph, bayesgraph diagnostics.
2. A second axis used only for labels at computed values (`yaxis(1 2)` + `ylabels(values, axis(2))` + `yticks(v, grid gmin gmax axis(2))`):
   qnorm `grid`, cchart/pchart/rchart/xchart, pergram, cumsp, xcorr.
3. `graph addplot ..., norescaling` after the main draw (ac, rocplot, cluster dendrogram): the added plot must not rescale axes.
4. Forced aspect ratio from data ranges (`.aspect_axis_toolkit`): biplot, cabiplot, mdsconfig, mdsshepard, procoverlay, grmap.
5. Marker size from analytic weights with a scheme size (`msize("scheme bubble")`, `"scheme labbe"`): meta plots.
6. Text beside or under the plot aligned to data positions: sts `risktable`, forest plot columns.
7. Families reused by commands: `graph box` (tebalance box), `graph matrix` (loadingplot, scoreplot, bayesgraph matrix).

---

## C. Name clashes with twoway plot types (verified)

twoway's plot types (from `t/twoway_*_parse.class`): area bar contour contourline dot dropline fn_normden fpfit fpfitci
function histogram iarrow ilabel(s) ipoint(s) kdensity ksm lfit lfitci lowess lpoly lpolyci mband(s) mspline pcarrow
pcarrowi pcbarrow pccapsym pci pcscatter pcspike qfit qfitci rarea rbar rbarm rbspike rcap rcapsym rconnected rline rpcap
rpspike rscatter rspike scatteri spike tsline tsrline (+ scatter, line, connected, and two not to be discussed).

Batch run (`twoway <name> ...`, auto data):

| Name | Result | Clash? |
| --- | --- | --- |
| `bar`, `dot` | twoway types (known, R2) | yes -- ruled R3 |
| `histogram` | twoway type; `twoway hist mpg` r(0) | yes -- ruled R5 |
| `kdensity` | twoway type; `twoway kdens mpg` -> "kdens is not a twoway plot type" r(198) (no abbreviation) | yes -- ruled R5 |
| **`lowess`** | `twoway lowess mpg weight` r(0); the command `lowess y x` draws scatter + smooth + title/note | **yes -- new, needs a ruling** |
| **`lpoly`** | `twoway lpoly mpg weight` r(0); the command `lpoly y x` draws scatter + smooth (+CI) + title/note | **yes -- new, needs a ruling** |
| `ac` | "ac is not a twoway plot type" r(198) | no |
| `spikeplot` (vs `spike`) | not a twoway plot type r(198) | no |
| `dotplot` (vs `dot`) | not a twoway plot type r(198) | no |
| `box`, `pie`, `qnorm` | not a twoway plot type r(198) | no |
| `hbar`, `hbox`, `matrix`, `pnorm`, `qqplot`, `quantile`, `symplot`, `gladder`, `qladder`, `pac`, `xcorr`, `pergram`, `cumsp`, `wntestb`, `serrbar`, `cusum`, `marginsplot`, the rest of section B | none equals a name in the parse-class list above (by comparison of names, not run) | no |
| `tsline`, `tsrline`, `line`, `scatter` | twoway types that are also commands drawing the same picture | not a clash (already twoway) |
| `fpfit`/`fp plot`, `function`, `contour` | twoway types; `fp plot`/`fracplot` are different names | no |

`lowess`/`lpoly` can follow R5 (command-only options or the two-variable command look switch to the command's picture),
but unlike histogram/kdensity the bare forms differ visibly (the command adds the scatter), so the maintainer must rule.

---

## D. Gaps (not examined in the time allowed)

- Families: class files that do the layout; `blabel()`, cat_axis_label/line option lists; default axis titles and legend labels;
  the style-file chain from `p#bar` to colours; box percentile/adjacent-value rule under weights; `graph matrix` `half` refusal seen in A.9;
  measured pixel defaults under each of the 26 schemes.
- Title/note strings marked **known**/**not read** in B.2-B.4 (qqplot, quantile, symplot, pnorm, roccomp legend labels).
- roctab's ROC-form twoway call site; mdsconfig's twoway call line; procoverlay with more than two variables.
- sts graph: full option list and the risk-table drawing code (`s/sts.ado` around 3100-3900).
- marginsplot's dimension rules (1,313 lines), `_pss_graph` dimension rules, irtgraph's per-kind titles, bayesgraph's per-kind calls.
- lassograph helpers (`_lassogph_coeff/cv/bic`), fpgraph_g.class internals, g_spmap sub-syntaxes.
- Every command in B.13 beyond its file name.
- No trace runs were made; all "how it draws" entries are from reading the ado text, not from captured twoway calls.
