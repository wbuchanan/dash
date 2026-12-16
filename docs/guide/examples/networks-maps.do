* A network and a map.  The links are the rows of a frame and the areas
* are the rows of the data in memory, each matched to its shape by id().
* Click a person in the network: the links to and from them are picked
* out.  Point at an area of the map to read its name and value; the bar
* under the map is a distance on the ground and follows the zoom.
* The shapes are typed here so the example reads no file from outside
* Stata; yours come from a shape dataset written by spshape2dta, with
* its coordinates in degrees of longitude and latitude.
clear
input _ID _X _Y
1 . .
1 2 0
1 5 0
1 5 3
1 2 3
1 2 0
2 . .
2 5 3
2 6 3
2 6 4
2 5 4
2 5 3
3 . .
3 8 0
3 10 0
3 9 3
3 8 0
4 . .
4 8 3.5
4 10 3.5
4 10 4
4 8 4
4 8 3.5
end
save guide_shapes, replace

frame create links str8 from str8 to visits
foreach l in "ann bob 3" "ann cat 1" "bob cat 2" "cat dan 4" "cat eve 2" ///
    "dan eve 1" "eve fay 3" "fay gus 2" "gus hal 1" "hal fay 2" "ann eve 1" {
    tokenize `l'
    frame post links ("`1'") ("`2'") (`3')
}

clear
input id sales lat lon staff str8 name
1 10 1.5 3.5 10 "West"
2 20 3.5 5.5 30 "Centre"
3 30 1   9   20 "East"
4 .  3.75 9  5  "North"
end
label variable sales "Sales"

dash clear
dash network, edges(links, from(from) to(to)) ewidth(visits) directed curved ///
    name(net) title("Who visits whom")
dash map sales using guide_shapes, id(id) label(name) ///
    points(lat lon, size(staff) label(name)) scalebar ///
    name(areas) title("Sales by area, and each office")
dash build, saving(networks-maps.html, replace) ///
    layout(bs: net=6 areas=6) ///
    title("A network and a map") ///
    subtitle("dash network and dash map")
