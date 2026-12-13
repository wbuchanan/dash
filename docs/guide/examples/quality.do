* Control charts: Stata's xchart, rchart and cchart of a process sampled
* on three production lines, and the scree plot of its five measurements.
* Stata computes every number; dash draws them.  Under the filter the
* three charts are counted again from the samples left -- the points, the
* centre line, the control limits and the count of samples out of control;
* the scree plot stays as built, and the page says so.
clear
set obs 30
set seed 57
generate int sample = _n
generate byte line = 1 + mod(_n, 3)
label define line 1 "Line A" 2 "Line B" 3 "Line C"
label values line line
label variable line "Production line"
forvalues j = 1/5 {
    generate double x`j' = round(rnormal(10 + .4 * (line == 3), 1), .01)
}
generate int defects = rpoisson(5 + 2 * (line == 3))
dash clear
dash xchart x1-x5, name(xbar) title("Sample averages")
dash rchart x1-x5, name(range) title("Sample ranges")
dash cchart defects sample, name(count) title("Defects a sample")
quietly pca x1-x5
dash screeplot, name(scree) title("Components of the measurements")
dash build, saving(quality.html, replace) filter(line, type(dropdown)) ///
    layout(bs: xbar=6 range=6 / count=6 scree=6) ///
    title("Control charts") ///
    subtitle("Stata's xchart, rchart, cchart and screeplot")
