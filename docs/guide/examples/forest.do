* Meta-analysis: Stata's forest plot beside its funnel plot.  Six studies
* are typed in, an effect size and its standard error each, and declared
* with meta set.  Stata draws the forest plot; dash reads the picture and
* draws it at Stata's places.  Point at a study's row for its values.
clear
input str8 study es se
"Adams"  .20 .10
"Baker"  .50 .20
"Chen"  -.10 .15
"Diaz"   .30 .12
"Evans"  .40 .25
"Ford"   .10 .30
end
quietly meta set es se, studylabel(study)
dash clear
dash meta forestplot, name(forest)
dash meta funnelplot, name(funnel)
dash build, saving(forest.html, replace) ///
    layout(bs: forest=7 funnel=5) ///
    title("Meta-analysis") ///
    subtitle("Stata's meta forestplot and meta funnelplot")
