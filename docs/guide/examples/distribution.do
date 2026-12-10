* Distribution plots: Stata's histogram command, qnorm, dotplot and
* gladder on one page.  Under the filter every graph is counted again
* from the cars left: the bars and the normal curve, the quantiles, the
* dots and the nine panels of the ladder.
sysuse auto, clear
dash clear
dash histogram mpg, normal name(bars) title("Mileage")
dash qnorm mpg, name(quantiles) title("Against the normal")
dash dotplot mpg, over(foreign) name(dots) title("By origin")
dash gladder mpg, name(ladder) title("Ladder of powers")
dash build, saving(distribution.html, replace) filter(foreign) ///
    layout(bs: bars=4 quantiles=4 dots=4 / ladder=12) ///
    title("Distribution plots") ///
    subtitle("Stata's histogram, qnorm, dotplot and gladder")
