*! extract_teib_truth.do
*! Measure, BY PROBING STATA ITSELF, what Stata's treatment-effect,
*! item-response, Bayesian and model-averaging graphs draw and leave
*! behind (WP-57b, trials T-57.8, T-57.9, T-57.12, T-57.13): tebalance box
*! and density, teffects overlap (teoverlap), lateoverlap, latebalance
*! density, estat trendplots and grangerplot (didregress, xtdidregress),
*! estat atetplot and estat aggregation with graph (hdidregress,
*! xthdidregress), estat effectsplot (mediate), categraph, irtgraph icc,
*! tcc, iif and tif, bayesgraph's seven kinds, bmagraph's four.
*!
*! Each case is one line of Stata run with graphics off (mx_case of
*! scripts/graph_probe_helpers.do).  Per case the log holds, on lines that
*! start with ##: the line, its return code, what it printed, r(), every
*! graph it left (family, panels, the twoway line, titles, and per plot its
*! type, serset, how it is joined and its axes), the sersets' variables
*! and row counts, and the session's state before and after.  Parts, by
*! the environment variable TEIB_ONLY (empty = all):
*!
*!   S  the cases: each command plain and with the options that change
*!      what is drawn
*!   E  the refusals: no estimates, the wrong estimates, ||, by(), addplot()
*!   W  the words: each command and second word a letter shorter
*!
*! The logs are read by scripts/tsst_truth.py --prefix teib, which writes
*! test/fixtures/teib_cases_truth.json.
*! No file is fetched: the data are -sysuse- files and rows drawn with a
*! set seed (test/cert_teib_data.do).  No persistent setting is changed.
*!
*! Run from a scratch directory:
*!
*!   printf 'adopath ++ "<repo>"\ndo "<repo>/scripts/extract_teib_truth.do"\n' > <dir>/run.do
*!   TEIB_ONLY=S sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!   <python> <repo>/scripts/tsst_truth.py <dir> --prefix teib
*! ---------------------------------------------------------------------------

version 19
clear all
set more off
set linesize 255

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" {
    capture findfile dash.ado
    if _rc {
        display as error "extract_teib_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
global MX_REPO `"`repo'"'
global MX_WORK `"`c(pwd)'"'
global MX_ONLY : environment TEIB_ONLY
global MX_ONLY = strupper(strtrim("${MX_ONLY}"))
if "${MX_ONLY}" == "" global MX_ONLY SEW
global MX_DATAPROG tb_data
quietly shell git -C "${MX_REPO}" rev-parse HEAD > "${MX_WORK}/git_head.txt"
foreach d in svg ser chk num {
    capture mkdir "${MX_WORK}/`d'"
}
do "${MX_REPO}/scripts/graph_probe_helpers.do"

* tb_data <which>: the data and the model a case starts from
* (test/cert_teib_data.do, which the certification script reads too).
do "${MX_REPO}/test/cert_teib_data.do"

capture log close tb
log using "${MX_WORK}/teib_${MX_ONLY}.log", text replace name(tb)
set graphics off
display "##META " c(current_date) " " c(current_time) " | " c(stata_version) " | " c(born_date)

* ---- S: balance and overlap ---------------------------------------------
mx_case S-tebal-box-psm psm : tebalance box age
mx_case S-tebal-box-noarg psm : tebalance box
mx_case S-tebal-box-nnm nnm : tebalance box age
mx_case S-tebal-box-title psm : tebalance box age, title("Typed") note("Typed note")
mx_case S-tebal-box-name psm : tebalance box age, name(tbx)
mx_case S-tebal-density-psm psm : tebalance density age
mx_case S-tebal-density-noarg psm : tebalance density
mx_case S-tebal-density-nnm nnm : tebalance density age
mx_case S-tebal-density-ipw ipw : tebalance density age
mx_case S-tebal-density-ipw3 ipw3 : tebalance density age
mx_case S-tebal-density-aipw aipw : tebalance density age
mx_case S-tebal-density-kernel ipw : tebalance density age, kernel(triangle) bwidth(2)
mx_case S-tebal-density-tel tel : tebalance density age
mx_case S-tebal-density-stte stte : tebalance density age
mx_case S-tebal-density-opts psm : tebalance density age, line1opts(lcolor(red)) line2opts(lpattern(dash))
mx_case S-overlap-psm psm : teffects overlap
mx_case S-overlap-ipw ipw : teffects overlap
mx_case S-overlap-ipw3 ipw3 : teffects overlap
mx_case S-overlap-ipwra ipwra : teffects overlap
mx_case S-overlap-aipw aipw : teffects overlap
mx_case S-overlap-tel tel : teffects overlap
mx_case S-overlap-stte stte : teffects overlap
mx_case S-overlap-word ipw : teoverlap
mx_case S-overlap-ptlevel ipw : teffects overlap, ptlevel(1)
mx_case S-overlap-tlevels ipw3 : teffects overlap, ptlevel(1) tlevels(1 2)
mx_case S-overlap-kernel ipw : teffects overlap, kernel(triangle) n(100)
mx_case S-overlap-nolabel ipw : teffects overlap, nolabel
mx_case S-overlap-opts ipw : teffects overlap, line1opts(lcolor(red)) title("Typed")
mx_case S-overlap-if ipw : teffects overlap if south == 1
mx_case S-late-overlap late : lateoverlap
mx_case S-late-overlap-opts late : lateoverlap, kernel(triangle) n(100)
mx_case S-late-density late : latebalance density age
mx_case S-late-density-kernel late : latebalance density age, kernel(triangle) bwidth(2)

* ---- S: difference in differences, mediation, cate ----------------------
mx_case S-trend-did did : estat trendplots
mx_case S-trend-omeans did : estat trendplots, omeans
mx_case S-trend-ptrends did : estat trendplots, ptrends
mx_case S-trend-xtdid xtdid : estat trendplots
mx_case S-trend-opts did : estat trendplots, line1opts(lcolor(red)) title("Typed")
mx_case S-granger-did did : estat grangerplot
mx_case S-granger-xtdid xtdid : estat grangerplot
mx_case S-granger-leads did : estat grangerplot, nleads(2) nlags(2)
mx_case S-granger-post did : estat grangerplot, post
mx_case S-granger-nodraw did : estat grangerplot, nodraw
mx_case S-ptrends-did did : estat ptrends
mx_case S-atet-hdid hdid : estat atetplot
mx_case S-atet-xthdid xthdid : estat atetplot
mx_case S-atet-twfe xthdidtwfe : estat atetplot
mx_case S-atet-sci hdid : estat atetplot, sci
mx_case S-atet-opts hdid : estat atetplot, title("Typed") ciopts(lcolor(red))
mx_case S-agg-plain hdid : estat aggregation, graph
mx_case S-agg-cohort hdid : estat aggregation, cohort graph
mx_case S-agg-time hdid : estat aggregation, time graph
mx_case S-agg-dynamic hdid : estat aggregation, dynamic graph
mx_case S-agg-graphopts hdid : estat aggregation, dynamic graph(title("Typed") xtitle("Typed x"))
mx_case S-agg-nograph hdid : estat aggregation, dynamic
mx_case S-agg-xthdid xthdid : estat aggregation, dynamic graph
mx_case S-agg-twfe xthdidtwfe : estat aggregation, graph
mx_case S-coefplot-hdid hdid : estat coefplot
mx_case S-eventplot-hdid hdid : estat eventplot
mx_case S-effects-med med : estat effectsplot
mx_case S-effects-opts med : estat effectsplot, title("Typed") ciopts(lcolor(red))
mx_case S-effects-horizontal med : estat effectsplot, horizontal
mx_case S-cate-hist cate : categraph histogram
mx_case S-cate-hist-opts cate : categraph histogram, bins(10) title("Typed")
mx_case S-cate-iate cate : categraph iateplot age
mx_case S-cate-iate-two cate : categraph iateplot age grade
mx_case S-cate-gate categ : categraph gateplot
mx_case S-cate-gate-opts categ : categraph gateplot, title("Typed")
mx_case S-cate-series cate : estat series age

* ---- S: irtgraph ---------------------------------------------------------
mx_case S-icc-plain irt2 : irtgraph icc
mx_case S-icc-items irt2 : irtgraph icc q1 q2
mx_case S-icc-blocation irt2 : irtgraph icc q1 q2, blocation
mx_case S-icc-plocation irt2 : irtgraph icc q1, plocation
mx_case S-icc-range irt2 : irtgraph icc q1 q2, range(-3 3) n(50)
mx_case S-icc-overlay irt2 : irtgraph icc (q1, lcolor(red)) (q2, lpattern(dash))
mx_case S-icc-1pl irt1 : irtgraph icc
mx_case S-icc-grm irtg : irtgraph icc r1
mx_case S-icc-grm-ccc irtg : irtgraph icc r1, ccc
mx_case S-icc-grm-bcc irtg : irtgraph icc r1, bcc
mx_case S-icc-hybrid irth : irtgraph icc
mx_case S-icc-title irt2 : irtgraph icc q1, title("Typed") legend(off)
mx_case S-icc-data irt2 : irtgraph icc q1 q2, data(iccdata, replace)
mx_case S-tcc-plain irt2 : irtgraph tcc
mx_case S-tcc-thetalines irt2 : irtgraph tcc, thetalines(-1 0 1)
mx_case S-tcc-scorelines irt2 : irtgraph tcc, scorelines(2 4)
mx_case S-tcc-hybrid irth : irtgraph tcc
mx_case S-iif-plain irt2 : irtgraph iif
mx_case S-iif-items irt2 : irtgraph iif q1 q2
mx_case S-iif-overlay irt2 : irtgraph iif (q1, lcolor(red)) (q2)
mx_case S-iif-grm irtg : irtgraph iif
mx_case S-tif-plain irt2 : irtgraph tif
mx_case S-tif-se irt2 : irtgraph tif, se
mx_case S-tif-se-opts irt2 : irtgraph tif, se(lcolor(red)) title("Typed")

* ---- S: bayesgraph -------------------------------------------------------
mx_case S-bg-diag-one bay : bayesgraph diagnostics {mpg:weight}
mx_case S-bg-diag-all bay : bayesgraph diagnostics _all
mx_case S-bg-diag-two bay : bayesgraph diagnostics {mpg:weight} {sigma2}
mx_case S-bg-diag-combine bay : bayesgraph diagnostics {mpg:weight} {sigma2}, combine
mx_case S-bg-diag-chains bay2 : bayesgraph diagnostics {mpg:weight}
mx_case S-bg-diag-sepchains bay2 : bayesgraph diagnostics {mpg:weight}, sepchains
mx_case S-bg-diag-bmh bmh : bayesgraph diagnostics {var}
mx_case S-bg-diag-opts bay : bayesgraph diagnostics {mpg:weight}, histopts(normal) title("Typed")
mx_case S-bg-diag-name bay : bayesgraph diagnostics {mpg:weight} {sigma2}, name(dg)
mx_case S-bg-trace-one bay : bayesgraph trace {mpg:weight}
mx_case S-bg-trace-all bay : bayesgraph trace _all
mx_case S-bg-trace-byparm bay : bayesgraph trace _all, byparm
mx_case S-bg-trace-combine bay : bayesgraph trace _all, combine
mx_case S-bg-trace-chains bay2 : bayesgraph trace {mpg:weight}
mx_case S-bg-trace-sepchains bay2 : bayesgraph trace {mpg:weight}, sepchains
mx_case S-bg-trace-chain1 bay2 : bayesgraph trace {mpg:weight}, chains(1)
mx_case S-bg-trace-skip bay : bayesgraph trace {mpg:weight}, skip(4)
mx_case S-bg-ac-one bay : bayesgraph ac {mpg:weight}
mx_case S-bg-ac-lags bay : bayesgraph ac {mpg:weight}, lags(10)
mx_case S-bg-ac-byparm bay : bayesgraph ac _all, byparm
mx_case S-bg-ac-chains bay2 : bayesgraph ac {mpg:weight}
mx_case S-bg-hist-one bay : bayesgraph histogram {mpg:weight}
mx_case S-bg-hist-normal bay : bayesgraph histogram {mpg:weight}, normal
mx_case S-bg-hist-byparm bay : bayesgraph histogram _all, byparm
mx_case S-bg-hist-chains bay2 : bayesgraph histogram {mpg:weight}
mx_case S-bg-kdens-one bay : bayesgraph kdensity {mpg:weight}
mx_case S-bg-kdens-show bay : bayesgraph kdensity {mpg:weight}, show(none)
mx_case S-bg-kdens-byparm bay : bayesgraph kdensity _all, byparm
mx_case S-bg-kdens-chains bay2 : bayesgraph kdensity {mpg:weight}
mx_case S-bg-cusum-one bay : bayesgraph cusum {mpg:weight}
mx_case S-bg-cusum-byparm bay : bayesgraph cusum _all, byparm
mx_case S-bg-cusum-chains bay2 : bayesgraph cusum {mpg:weight}
mx_case S-bg-matrix-all bay : bayesgraph matrix _all
mx_case S-bg-matrix-two bay : bayesgraph matrix {mpg:weight} {mpg:_cons}
mx_case S-bg-matrix-chains bay2 : bayesgraph matrix {mpg:weight} {mpg:_cons}

* ---- S: bmagraph ---------------------------------------------------------
mx_case S-bma-pmp bma : bmagraph pmp
mx_case S-bma-pmp-cumulative bma : bmagraph pmp, cumulative
mx_case S-bma-pmp-top bma : bmagraph pmp, top(5)
mx_case S-bma-pmp-enum bmaenum : bmagraph pmp
mx_case S-bma-msize bma : bmagraph msize
mx_case S-bma-msize-enum bmaenum : bmagraph msize
mx_case S-bma-msize-opts bma : bmagraph msize, title("Typed")
mx_case S-bma-varmap bma : bmagraph varmap
mx_case S-bma-varmap-top bma : bmagraph varmap, top(10)
mx_case S-bma-varmap-enum bmaenum : bmagraph varmap
mx_case S-bma-coefdensity-one bma : bmagraph coefdensity mpg
mx_case S-bma-coefdensity-two bma : bmagraph coefdensity mpg weight
mx_case S-bma-coefdensity-combine bma : bmagraph coefdensity mpg weight, combine
mx_case S-bma-coefdensity-all bma : bmagraph coefdensity
mx_case S-bma-coefdensity-enum bmaenum : bmagraph coefdensity mpg

* ---- E: refusals ---------------------------------------------------------
mx_case E-tebal-box-none nls : tebalance box age
mx_case E-tebal-density-none nls : tebalance density age
mx_case E-overlap-none nls : teffects overlap
mx_case E-late-overlap-none nls : lateoverlap
mx_case E-late-density-none nls : latebalance density age
mx_case E-trend-none panel : estat trendplots
mx_case E-granger-none panel : estat grangerplot
mx_case E-atet-none panel : estat atetplot
mx_case E-agg-none panel : estat aggregation, graph
mx_case E-effects-none nls : estat effectsplot
mx_case E-cate-none nls : categraph histogram
mx_case E-icc-none items : irtgraph icc
mx_case E-bg-none auto : bayesgraph trace _all
mx_case E-bma-none auto : bmagraph pmp
mx_case E-tebal-box-ipw ipw : tebalance box age
mx_case E-tebal-box-ra ra : tebalance box age
mx_case E-tebal-density-ra ra : tebalance density age
mx_case E-overlap-ra ra : teffects overlap
mx_case E-overlap-nnm nnm : teffects overlap
mx_case E-late-density-novars late : latebalance density
mx_case E-late-box late : latebalance box age
mx_case E-trend-hdid hdid : estat trendplots
mx_case E-atet-did did : estat atetplot
mx_case E-agg-did did : estat aggregation, graph
mx_case E-effects-wrong ipw : estat effectsplot
mx_case E-cate-gate-nogroup cate : categraph gateplot
mx_case E-cate-nokind cate : categraph
mx_case E-icc-wrong bay : irtgraph icc
mx_case E-icc-nokind irt2 : irtgraph
mx_case E-icc-badkind irt2 : irtgraph abc
mx_case E-bg-nokind bay : bayesgraph
mx_case E-bg-noparm bay : bayesgraph trace
mx_case E-bg-badparm bay : bayesgraph trace {nosuch}
mx_case E-bg-wrong irt2 : bayesgraph trace _all
mx_case E-bma-nokind bma : bmagraph
mx_case E-bma-wrong bay : bmagraph pmp
mx_case E-bma-coefdensity-bad bma : bmagraph coefdensity nosuch
mx_case E-tebal-box-by psm : tebalance box age, by(south)
mx_case E-overlap-by ipw : teffects overlap, by(south)
mx_case E-icc-by irt2 : irtgraph icc, by(grp)
mx_case E-bg-trace-by bay : bayesgraph trace {mpg:weight}, by(foreign)
mx_case E-tebal-density-or psm : tebalance density age || scatter wage age
mx_case E-overlap-or ipw : teffects overlap || scatter wage age
mx_case E-trend-or did : estat trendplots || scatter y t
mx_case E-icc-or irt2 : irtgraph icc || scatter q1 th
mx_case E-bg-trace-or bay : bayesgraph trace {mpg:weight} || scatter mpg weight
mx_case E-bma-pmp-or bma : bmagraph pmp || scatter mpg weight
mx_case E-overlap-addplot ipw : teffects overlap, addplot(function y = 1, range(0 1))
mx_case E-tebal-density-addplot psm : tebalance density age, addplot(function y = .05, range(30 50))
mx_case E-icc-addplot irt2 : irtgraph icc q1, addplot(function y = .5, range(-4 4))
mx_case E-tif-addplot irt2 : irtgraph tif, addplot(function y = 1, range(-4 4))
mx_case E-bg-trace-addplot bay : bayesgraph trace {mpg:weight}, addplot(function y = 0, range(0 500))
mx_case E-bma-pmp-addplot bma : bmagraph pmp, addplot(function y = .1, range(0 10))

* ---- W: words ------------------------------------------------------------
mx_case W-tebalanc-box psm : tebalanc box age
mx_case W-tebal-box psm : tebal box age
mx_case W-tebalance-bo psm : tebalance bo age
mx_case W-tebalance-densit psm : tebalance densit age
mx_case W-tebalance-dens psm : tebalance dens age
mx_case W-tebalance-den psm : tebalance den age
mx_case W-teffects-overla ipw : teffects overla
mx_case W-teffects-over ipw : teffects over
mx_case W-teffect-overlap ipw : teffect overlap
mx_case W-teoverla ipw : teoverla
mx_case W-lateoverla late : lateoverla
mx_case W-latebalance-densit late : latebalance densit age
mx_case W-latebalanc-density late : latebalanc density age
mx_case W-estat-trendplot did : estat trendplot
mx_case W-estat-trend did : estat trend
mx_case W-estat-grangerplo did : estat grangerplo
mx_case W-estat-granger did : estat granger
mx_case W-estat-atetplo hdid : estat atetplo
mx_case W-estat-atet hdid : estat atet
mx_case W-estat-aggregatio hdid : estat aggregatio, graph
mx_case W-estat-agg hdid : estat agg, graph
mx_case W-estat-aggregation-grap hdid : estat aggregation, grap
mx_case W-estat-aggregation-gr hdid : estat aggregation, gr
mx_case W-estat-aggregation-g hdid : estat aggregation, g
mx_case W-estat-effectsplo med : estat effectsplo
mx_case W-estat-effects med : estat effects
mx_case W-categrap-histogram cate : categrap histogram
mx_case W-categraph-histogra cate : categraph histogra
mx_case W-categraph-hist cate : categraph hist
mx_case W-categraph-iateplo cate : categraph iateplo age
mx_case W-categraph-iate cate : categraph iate age
mx_case W-categraph-gateplo categ : categraph gateplo
mx_case W-categraph-gate categ : categraph gate
mx_case W-irtgrap-icc irt2 : irtgrap icc
mx_case W-irtgraph-ic irt2 : irtgraph ic
mx_case W-irtgraph-tc irt2 : irtgraph tc
mx_case W-irtgraph-ii irt2 : irtgraph ii
mx_case W-irtgraph-ti irt2 : irtgraph ti
mx_case W-bayesgrap-trace bay : bayesgrap trace {mpg:weight}
mx_case W-bayesgraph-diagnostic bay : bayesgraph diagnostic {mpg:weight}
mx_case W-bayesgraph-diag bay : bayesgraph diag {mpg:weight}
mx_case W-bayesgraph-trac bay : bayesgraph trac {mpg:weight}
mx_case W-bayesgraph-tr bay : bayesgraph tr {mpg:weight}
mx_case W-bayesgraph-a bay : bayesgraph a {mpg:weight}
mx_case W-bayesgraph-histogra bay : bayesgraph histogra {mpg:weight}
mx_case W-bayesgraph-hist bay : bayesgraph hist {mpg:weight}
mx_case W-bayesgraph-kdensit bay : bayesgraph kdensit {mpg:weight}
mx_case W-bayesgraph-kdens bay : bayesgraph kdens {mpg:weight}
mx_case W-bayesgraph-cusu bay : bayesgraph cusu {mpg:weight}
mx_case W-bayesgraph-matri bay : bayesgraph matri _all
mx_case W-bayesgraph-mat bay : bayesgraph mat _all
mx_case W-bmagrap-pmp bma : bmagrap pmp
mx_case W-bmagraph-pm bma : bmagraph pm
mx_case W-bmagraph-msiz bma : bmagraph msiz
mx_case W-bmagraph-varma bma : bmagraph varma
mx_case W-bmagraph-coefdensit bma : bmagraph coefdensit mpg
mx_case W-bmagraph-coefdens bma : bmagraph coefdens mpg

display "##DONE"
log close tb
