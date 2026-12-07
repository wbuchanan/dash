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

## Differences closed without a fix

- D101, D102 (ruled 07dec2026): the legend case and the two label rows of the first pairs, "Will not be fixed".
- `lalign()`: Bokeh strokes a shape on its edge only, so an outline inside or outside the bar is not drawn (a note says so).
- `tstyle(heading)`'s label gap is 43 of 3240 units off, inside D89.

## Not measured

Suboptions Stata takes without documenting them for graph bar (blabel's placement, justification, alignment, width, height, bmargin and bexpand; axis's style and range; label's grid, glcolor, valuelabel and custom) are taken silently and not drawn.
