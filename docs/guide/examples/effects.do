* Treatment effects: Stata's balance and overlap plots after teffects
* psmatch, the union wage effect among working women, beside the wages
* themselves.  Stata computes every number of the three plots from the
* fitted model; dash draws them.  Under the filter the scatter keeps the
* rows chosen; the three plots stay as built, faded, and the page says so.
sysuse nlsw88, clear
keep if !missing(wage, age, grade, tenure, union, race)
quietly teffects psmatch (wage) (union age grade tenure)
dash clear
dash scatter wage tenure, name(raw) msize(vsmall) title("Wage and tenure")
dash teffects overlap, name(overlap)
dash tebalance density age, name(density)
dash tebalance box age, name(box)
dash build, saving(effects.html, replace) filter(race, type(dropdown)) ///
    layout(bs: raw=6 overlap=6 / density=6 box=6) ///
    title("Treatment effects") ///
    subtitle("Stata's teffects overlap and tebalance after teffects psmatch")
