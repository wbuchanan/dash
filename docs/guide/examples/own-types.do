* Graph types Stata does not have: a treemap, violins, parallel
* coordinates and a hexagon plot beside one twoway scatter, all of the
* 1978 cars.  Choose an origin in the filter: the treemap and the hexagons
* are counted again from the cars kept.  Drag a box in the scatter: the
* same cars' lines are picked out in the parallel coordinates.  Click a
* rectangle of the treemap: its cars are picked out in both.
sysuse auto, clear
dash clear
dash scatter mpg weight, name(cars) title("Mileage and weight")
dash parallel price mpg weight length, over(foreign) name(lines) ///
    title("Four measures of each car")
dash treemap price, over(rep78) name(tree) ///
    title("Total price by repair record")
dash violin mpg, over(foreign) name(violins) title("Mileage by origin")
dash hexbin price weight, name(hexes) title("Cars by price and weight")
dash build, saving(own-types.html, replace) filter(foreign, type(dropdown)) ///
    link(cars lines tree) ///
    layout(bs: cars=5 lines=7 / tree=4 violins=4 hexes=4) ///
    title("Graph types Stata does not have") ///
    subtitle("dash treemap, violin, parallel and hexbin beside a twoway scatter")
