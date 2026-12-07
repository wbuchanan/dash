# graph dot against Stata: the image pairs (WP-52, GD-3)

Each pair is Stata's drawing, dash's and their overlay, drawn by `scripts/corpus/pairs.py --spec scripts/corpus/family_pairs.jsonl` and read as a whole image (07dec2026).  A verdict of "cannot be seen (D89)" is a place within 2% of the graph and a size within 10% of the object.  Every pair first drew a faint grid on the value axis, which Stata does not draw on a dot graph (fixed, BUGS.md).

| Case | Command | Verdict | Closure |
| --- | --- | --- | --- |
| [gdot-over1](gdot-over1/gdot-over1.png) | `graph dot mpg, over(rep78)` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-yvars](gdot-yvars/gdot-yvars.png) | `graph dot (mean) mpg trunk, over(foreign)` | cannot be seen (D89) | Fixed: no value grid; a marker key as wide as its marker (BUGS.md). |
| [gdot-over2](gdot-over2/gdot-over2.png) | `graph dot mpg, over(foreign) over(rep78)` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-asyvars](gdot-asyvars/gdot-asyvars.png) | `graph dot mpg, over(foreign) over(rep78) asyvars` | cannot be seen (D89) | Fixed: the marker keys' width (BUGS.md). |
| [gdot-line](gdot-line/gdot-line.png) | `graph dot mpg, over(rep78) linetype(line)` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-rect](gdot-rect/gdot-rect.png) | `graph dot mpg, over(rep78) linetype(rectangle) rwidth(1.5)` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-ndots](gdot-ndots/gdot-ndots.png) | `graph dot mpg, over(rep78) ndots(20) dots(mcolor(red))` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-marker](gdot-marker/gdot-marker.png) | `graph dot (mean) mpg trunk, over(rep78) marker(2, msymbol(D) mcolor(red))` | cannot be seen (D89) | Fixed: the second variable's diamonds were not drawn; the marker keys' width (BUGS.md). |
| [gdot-linegap](gdot-linegap/gdot-linegap.png) | `graph dot (mean) mpg trunk, over(rep78) linegap(40)` | cannot be seen (D89) | Fixed: the marker keys' width (BUGS.md). |
| [gdot-missing](gdot-missing/gdot-missing.png) | `graph dot mpg, over(foreign) over(rep78) nofill missing` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-by](gdot-by/gdot-by.png) | `graph dot mpg, over(rep78) by(foreign)` | cannot be seen (D89) | Fixed: every panel has its category axis (BUGS.md). |
| [gdot-sort](gdot-sort/gdot-sort.png) | `graph dot (median) price, over(rep78, sort(1) descending)` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-yaxis](gdot-yaxis/gdot-yaxis.png) | `graph dot mpg, over(rep78) exclude0 ytitle("Miles per gallon") ylabel(15(5)30)` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-noextend](gdot-noextend/gdot-noextend.png) | `graph dot (mean) wage, over(occupation) noextendline` | cannot be seen (D89) | Fixed: the value grid (BUGS.md). |
| [gdot-stack](gdot-stack/gdot-stack.png) | `graph dot (mean) mpg trunk, over(rep78) stack` | cannot be seen (D89) | Drawn since the maintainer's ruling of 07dec2026: a marker at the sum of its value and those before it. |
