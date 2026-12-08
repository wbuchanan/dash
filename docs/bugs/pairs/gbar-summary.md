# graph bar and hbar against Stata: the image pairs (WP-52, GB-6)

Each pair is Stata's drawing, dash's and their overlay, drawn by `scripts/corpus/pairs.py --spec scripts/corpus/family_pairs.jsonl` and read as a whole image (07dec2026).  A verdict of "cannot be seen (D89)" is a place within 2% of the graph and a size within 10% of the object.

| Case | Command | Verdict | Closure |
| --- | --- | --- | --- |
| [gbar-plain](gbar-plain/gbar-plain.png) | `graph bar price,` | cannot be seen (D89) | Fixed: the room under the category axis with no over() (BUGS.md). |
| [gbar-over1](gbar-over1/gbar-over1.png) | `graph bar (mean) price, over(rep78)` | cannot be seen (D89) | No difference to close. |
| [gbar-over2](gbar-over2/gbar-over2.png) | `graph bar price, over(rep78) over(foreign)` | cannot be seen (D89) | Fixed: the outer over()'s labels in the big tick label (BUGS.md). |
| [gbar-yvars](gbar-yvars/gbar-yvars.png) | `graph bar (mean) price weight, over(foreign)` | cannot be seen (D89) | No difference to close. |
| [gbar-stack](gbar-stack/gbar-stack.png) | `graph bar (sum) price weight, over(rep78) stack` | cannot be seen (D89) | No difference to close. |
| [gbar-hbar](gbar-hbar/gbar-hbar.png) | `graph hbar (median) price, over(rep78) over(foreign)` | cannot be seen (D89) | Fixed: the value axis's tick format; "p 50 of price" (BUGS.md). |
| [gbar-over3](gbar-over3/gbar-over3.png) | `graph bar wage, over(married) over(collgrad) over(race)` | cannot be seen (D89) | No difference to close. |
| [gbar-asyvars](gbar-asyvars/gbar-asyvars.png) | `graph bar price, over(rep78) over(foreign) asyvars` | cannot be seen (D89) | No difference to close. |
| [gbar-pct](gbar-pct/gbar-pct.png) | `graph bar (sum) price weight, over(rep78) stack percentages` | cannot be seen (D89) | No difference to close. |
| [gbar-by](gbar-by/gbar-by.png) | `graph bar price, over(rep78) by(foreign)` | cannot be seen (D89) | Fixed: every panel keeps the whole graph's categories; the value scale is ticked at the scheme's count (BUGS.md). |
| [hbar-by](hbar-by/hbar-by.png) | `graph hbar price, over(rep78) by(foreign)` | cannot be seen (D89) | Fixed 08dec2026: every panel has its category axis, as Stata labels the bars of each panel (BUGS.md). |
| [gbar-blabel](gbar-blabel/gbar-blabel.png) | `graph bar price, over(rep78) blabel(bar, format(%9.0f))` | cannot be seen (D89) | No difference to close. |
| [gbar-sort](gbar-sort/gbar-sort.png) | `graph bar price, over(rep78, sort(1) descending)` | cannot be seen (D89) | No difference to close. |
| [gbar-missing](gbar-missing/gbar-missing.png) | `graph bar price, over(rep78) missing` | cannot be seen (D89) | No difference to close. |
| [gbar-percent](gbar-percent/gbar-percent.png) | `graph bar, over(rep78)` | cannot be seen (D89) | No difference to close. |
| [gbar-opt-showyvars](gbar-opt-showyvars/gbar-opt-showyvars.png) | `graph bar price weight, over(foreign) showyvars` | cannot be seen (D89) | The pair draws price and weight: mpg's bars are 1 px tall beside price's and cannot be measured. |
| [gbar-opt-sides](gbar-opt-sides/gbar-opt-sides.png) | `graph bar price, over(rep78) over(foreign) xalternate yalternate` | cannot be seen (D89) | No difference to close. |
| [gbar-opt-stagger](gbar-opt-stagger/gbar-opt-stagger.png) | `graph bar price, over(rep78, label(alternate)) over(foreign)` | cannot be seen (D89) | Fixed: label(alternate) draws its further row as a row of its own. |
| [gbar-opt-angle](gbar-opt-angle/gbar-opt-angle.png) | `graph bar price, over(rep78, label(angle(45) labsize(large) ticks)) over(foreign)` | cannot be seen (D89) | No difference to close. |
| [gbar-opt-ci](gbar-opt-ci/gbar-opt-ci.png) | `graph bar (meanci) price, over(rep78) blabel(bar, cilower ciupper)` | cannot be seen (D89) | No difference to close. |
| [gbar-opt-blbox](gbar-opt-blbox/gbar-opt-blbox.png) | `graph bar price, over(rep78) over(foreign) blabel(bar, box margin(medium))` | cannot be seen (D89) | No difference to close. |
| [gbar-opt-bar](gbar-opt-bar/gbar-opt-bar.png) | `graph bar price mpg, over(foreign) bar(1, lcolor(black) lwidth(thick)) bar(2, fintensity(50)) bargap(20) outergap(50)` | cannot be seen (D89) | Fixed: a key takes its series' outline width and pattern, and is its swatch alone (BUGS.md). |
| [gbar-opt-hbar](gbar-opt-hbar/gbar-opt-hbar.png) | `graph hbar price, over(rep78, label(ticks)) over(foreign) blabel(bar, position(inside)) xalternate` | cannot be seen (D89) | No difference to close. |
| [gbar-opt-asec](gbar-opt-asec/gbar-opt-asec.png) | `graph bar price mpg, over(rep78) assecondcategory` | cannot be seen (D89) | No difference to close. |
| [gbar-opt-outer](gbar-opt-outer/gbar-opt-outer.png) | `graph bar price, over(rep78, axis(outergap(5) lcolor(red))) over(foreign, label(labcolor(red)))` | cannot be seen (D89) | Fixed: axis(outergap()) keeps its room (BUGS.md). |
| [gbar-opt-place](gbar-opt-place/gbar-opt-place.png) | `graph bar price, over(rep78) blabel(bar, placement(e))` | cannot be seen (D89) | Fixed: blabel(placement()) places the text (BUGS.md). |
| [gbar-opt-placein](gbar-opt-placein/gbar-opt-placein.png) | `graph bar price, over(rep78) blabel(bar, position(inside) placement(nw))` | cannot be seen (D89) | Fixed: blabel(placement()) places the text (BUGS.md). |
| [gbar-opt-blsize](gbar-opt-blsize/gbar-opt-blsize.png) | `graph bar price, over(rep78) blabel(bar, box width(12) height(6) justification(left) alignment(top))` | cannot be seen (D89) | Fixed: width(), height(), justification() and alignment() size the label's box and place the text in it (BUGS.md).  The whole image, 08dec2026: the label over the longest bar is drawn in the graph's margin and the box is Stata's size (BUGS.md). |
| [gbar-opt-blheight](gbar-opt-blheight/gbar-opt-blheight.png) | `graph bar price, over(rep78) blabel(bar, box height(8))` | cannot be seen (D89) | Fixed: height() sizes the label's box (BUGS.md).  The whole image, 08dec2026: the label over the longest bar is drawn in the graph's margin and the box is Stata's size (BUGS.md). |
| [gbar-opt-hplace](gbar-opt-hplace/gbar-opt-hplace.png) | `graph hbar price, over(rep78) blabel(bar, placement(n))` | cannot be seen (D89) | Fixed: blabel(placement()) places the text (BUGS.md).  The whole image, 08dec2026: the label over the longest bar is drawn in the graph's margin and the box is Stata's size (BUGS.md). |
| [gbar-opt-grid](gbar-opt-grid/gbar-opt-grid.png) | `graph bar price, over(rep78, label(grid glcolor(red))) over(foreign, label(grid glwidth(thick)))` | cannot be seen (D89) | Fixed: label(grid) with glcolor() and glwidth() draws the category grid (BUGS.md). |
| [gbar-opt-hgrid](gbar-opt-hgrid/gbar-opt-hgrid.png) | `graph hbar price, over(rep78, label(grid))` | cannot be seen (D89) | Fixed: label(grid) draws the category grid (BUGS.md). |
| [gbar-opt-axstyle](gbar-opt-axstyle/gbar-opt-axstyle.png) | `graph bar price, over(rep78, axis(style(horizontal_default))) over(foreign)` | cannot be seen (D89) | Fixed: axis(style()) draws the style's ticks and grid (BUGS.md). |
| [gbar-opt-range](gbar-opt-range/gbar-opt-range.png) | `graph bar price, over(rep78, axis(range(0 200)))` | cannot be seen (D89) | Fixed: axis(range()) widens the category scale (BUGS.md). |

## Differences closed without a fix

- D101, D102 (ruled 07dec2026): the legend case and the two label rows of the first pairs, "Will not be fixed".
- `lalign()`: Bokeh strokes a shape on its edge only, so an outline inside or outside the bar is not drawn (a note says so).
- `tstyle(heading)`'s label gap is 43 of 3240 units off, inside D89.

## Suboptions the manual does not list for graph bar (measured 07dec2026)

Stata takes these without documenting them for graph bar; each was drawn in Stata alone and with the plain command, and the two pictures compared (the probes are in `test/fixtures/gbar_option_geometry_truth.json`).

Drawn by Stata, and now by dash:

- `blabel(, placement())`: the compass point of the text from the label's place.  `n` stands on it, `s` hangs from it, `e` starts at it, `w` ends at it, `c` is centred on it, and `ne`, `nw`, `se` and `sw` combine them.  The default is `n` outside the bar and at its base (`e` for hbar), `s` inside (`w` for hbar) and `c` at the centre.  A word Stata does not know is `e`.
- `blabel(, width() height())`: the size of the text's box, which `placement()` then places; `justification()` and `alignment()` place the text in it, and `box` draws it at that size.
- `label(grid)`: a line across the plot at each label of that over()'s row, under the bars, in the scheme's grid look; `glcolor()`, `glwidth()`, `glpattern()` and `glstyle()` (a line style) change it.  An inner row's lines lie over an outer row's.
- `axis(style())`: the named axis style's line, ticks and grid (`horizontal_default` and `horizontal_withgrid`: all three; `horizontal_nogrid`: no grid; `horizontal_noline`: no line and no grid; `horizontal_notick`: the line alone; `horizontal_nolinetick`: none).  A name Stata does not know is the default style.  Under it label()'s `ticks`, `noticks`, `grid`, `glcolor()`, `tlcolor()` and `labcolor()` change nothing.
- `axis(range())`: the category scale runs 0 to 100 over the bars and their gaps; a number beyond that widens it, so the bars take less of the plot.  For hbar the scale runs upward.

Taken by Stata and changing nothing in its picture (the SVG equals the plain command's), so dash draws nothing for them: `blabel(, bmargin() bexpand nobexpand)`, `blabel(, width())` with no box and no justification(), `label(nogrid)` (also beside `grid`, in either order), `label(glcolor())` with no grid, `label(valuelabel)`, `label(custom)`, `label(norescale)`, `label(grid gmin gmax gextend)` beside plain `label(grid)`, and `axis(range())` inside 0 to 100.

Closed "Will not be fixed (D89)": `alignment()` with no height() moves the text 13.5 of 3240 units (0.4% of the graph), and `justification()` with no width() moves it under 1 px.

Shortest spellings measured for these: `place`, `j`, `a`, `b` (bexpand), `nob` (nobexpand), `sty`, `r`, `g` (grid), `nog`, `glc`, `glw`, `glp`, `gls`, `gex`, `nogex`, `val`; `width`, `height`, `gmin`, `gmax`, `nogmin`, `nogmax`, `custom` and `norescale` in full.  dash refused `glwidth()`, `glpattern()`, `glstyle()`, `gmin`, `gmax`, `gextend`, their no-words, `norescale` and `nobexpand`, and the short spellings; it now takes them.
