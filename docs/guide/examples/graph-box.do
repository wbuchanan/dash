* Box plots, pies and scatterplot matrices: Stata's graph box, graph pie
* and graph matrix on one page.  A click on a box or a slice, or a box
* drawn in a cell of the matrix, highlights its cars in the others.
sysuse auto, clear
dash clear
dash box price, over(rep78) name(boxes) title("Price by repair record")
dash pie, over(rep78) name(shares) title("Cars by repair record") ///
    plabel(_all percent)
dash matrix price mpg weight, name(pairs) title("Price, mileage and weight")
dash build, saving(graph-box.html, replace) link(boxes shares pairs) ///
    layout(bs: boxes=6 shares=6 / pairs=12) ///
    title("Box plots, pies and scatterplot matrices") ///
    subtitle("Click a box or a slice")
