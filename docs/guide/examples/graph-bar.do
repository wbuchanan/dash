* Bar and dot charts: Stata's graph bar and graph dot beside a scatter of
* the same cars.  A click on a bar or a dot highlights its cars.
sysuse auto, clear
dash clear
dash graph bar (mean) mpg, over(foreign) over(rep78) name(bars) ///
    title("Mean mileage")
dash graph dot (mean) mpg trunk, over(rep78) name(dots) ///
    title("Mileage and trunk space")
dash scatter mpg weight, name(points) title("Mileage and weight") hover(make)
dash build, saving(graph-bar.html, replace) link(bars dots points) ///
    layout(bs: bars=6 dots=6 / points=12) title("Bar and dot charts") ///
    subtitle("Click a bar or a dot")
