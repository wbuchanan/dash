* Tools for exploring a graph.  Under the line graph is an overview:
* drag its box, or the ends of the box, to choose the years the graph
* shows.  A line follows the pointer on both graphs and marks the same
* place on each.  In the scatter's toolbar, choose the polygon select,
* click round a group of years and double-click to close it: the years
* are picked out on the lines too.  Press Play to step the slider a year
* at a time.
sysuse uslifeexp, clear
dash clear
dash line le_male le_female year, name(series) overview ///
    title("Life expectancy at birth")
dash scatter le_female le_male, name(pairs) polyselect click(highlight) ///
    title("Women's against men's")
dash build, saving(explore.html, replace) ///
    filter(year, type(slider) play(interval(150))) ///
    link(series pairs) crosshair(linked) ///
    layout(bs: series=7 pairs=5) ///
    title("Tools for exploring a graph") ///
    subtitle("overview, crosshair(linked), polyselect, click() and a play button")
