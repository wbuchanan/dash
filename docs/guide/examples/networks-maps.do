* A network and a map: the links are the rows of a frame and the areas
* are the rows of the data in memory, each matched to its shape by id().
* Click a person in the network: the links to and from them are picked
* out.  Point at an area of the map to read its name and value; the bar
* under the map is a distance on the ground and follows the zoom.
* The map is of the data of Stata's own examples of grmap: the homicide
* rates of the counties of the southern United States in 1990 and their
* shapes, a shape dataset as spshape2dta writes one, with its
* coordinates in degrees of longitude and latitude.  The two files are
* fetched from Stata Press the first time the example is run.
foreach f in homicide1990 homicide1990_shp {
    capture confirm file `f'.dta
    if _rc copy "https://www.stata-press.com/data/r19/`f'.dta" `f'.dta
}

frame create links str8 from str8 to visits
foreach l in "ann bob 3" "ann cat 1" "bob cat 2" "cat dan 4" "cat eve 2" ///
    "dan eve 1" "eve fay 3" "fay gus 2" "gus hal 1" "hal fay 2" "ann eve 1" {
    tokenize `l'
    frame post links ("`1'") ("`2'") (`3')
}

use homicide1990, clear
* A place for each county of over 250,000 people, at its centre.
generate double city_lat = _CY if population > 250000
generate double city_lon = _CX if population > 250000

dash clear
dash network, edges(links, from(from) to(to)) ewidth(visits) directed curved ///
    name(net) title("Who visits whom")
dash map hrate using homicide1990_shp, id(_ID) label(cname) ///
    points(city_lat city_lon, size(population) label(cname)) scalebar ///
    name(areas) title("Homicide rate by county, 1990")
dash build, saving(networks-maps.html, replace) ///
    layout(bs: net=6 areas=6) ///
    title("A network and a map") ///
    subtitle("dash network and dash map")
