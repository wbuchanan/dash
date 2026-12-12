*! extract_mvqc_truth.do
*! Measure, BY PROBING STATA ITSELF, what Stata's control charts,
*! multivariate plots, meta-analysis plots, power, precision and
*! group-sequential graphs and lasso plots draw and leave behind (WP-57a,
*! trials T-57.1, T-57.2, T-57.10 to T-57.12, T-57.15): cchart, pchart,
*! rchart, xchart, shewhart, serrbar, cusum, cluster dendrogram, biplot,
*! screeplot, loadingplot, scoreplot, cabiplot, caprojection, mcaplot,
*! mcaprojection, mdsconfig, mdsshepard, procoverlay, meta funnelplot,
*! meta labbeplot, meta galbraithplot, estat bubbleplot, power and ciwidth
*! with graph, gsdesign and gsbounds with graph, coefpath, cvplot, bicplot.
*!
*! Each case is one line of Stata run with graphics off (mx_case of
*! scripts/graph_probe_helpers.do).  Per case the log holds, on lines that
*! start with ##: the line, its return code, what it printed, r(), every
*! graph it left (family, panels, the twoway line, titles, and per plot its
*! type, serset, how it is joined and its axes), the sersets' variables
*! and row counts, and the session's state before and after.  Parts, by
*! the environment variable MVQC_ONLY (empty = all):
*!
*!   S  the cases: each command plain and with the options that change
*!      what is drawn
*!   E  the refusals: no estimates, the wrong estimates, ||
*!   W  the words: each command and second word a letter shorter
*!
*! The logs are read by scripts/tsst_truth.py --prefix mvqc, which writes
*! test/fixtures/mvqc_cases_truth.json.
*! No file is fetched: the data are -sysuse auto- and rows typed or drawn
*! with a set seed here.  No persistent setting is changed.
*!
*! Run from a scratch directory:
*!
*!   printf 'adopath ++ "<repo>"\ndo "<repo>/scripts/extract_mvqc_truth.do"\n' > <dir>/run.do
*!   MVQC_ONLY=S sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!   <python> <repo>/scripts/tsst_truth.py <dir> --prefix mvqc
*! ---------------------------------------------------------------------------

version 19
clear all
set more off
set linesize 255

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" {
    capture findfile dash.ado
    if _rc {
        display as error "extract_mvqc_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
global MX_REPO `"`repo'"'
global MX_WORK `"`c(pwd)'"'
global MX_ONLY : environment MVQC_ONLY
global MX_ONLY = strupper(strtrim("${MX_ONLY}"))
if "${MX_ONLY}" == "" global MX_ONLY SEW
global MX_DATAPROG mq_data
quietly shell git -C "${MX_REPO}" rev-parse HEAD > "${MX_WORK}/git_head.txt"
foreach d in svg ser chk num {
    capture mkdir "${MX_WORK}/`d'"
}
do "${MX_REPO}/scripts/graph_probe_helpers.do"

* mq_data <which>: the data and the model a case starts from.
capture program drop mq_data
program mq_data
    args which
    capture estimates clear
    capture ereturn clear
    capture meta clear
    if "`which'" == "none" {
        clear
    }
    else if "`which'" == "qc" {
        * twenty inspection units: defects a unit, rejects of 100
        clear
        set obs 20
        generate int unit = _n
        generate int defects = real(word("4 7 3 5 9 2 6 4 8 5 3 12 6 4 5 7 2 6 5 4", _n))
        generate int rejects = real(word("6 9 4 7 12 5 8 6 10 7 5 16 8 6 7 9 4 8 7 6", _n))
        generate int ssize = 100
        generate int ssize2 = 80 + 10 * mod(_n, 4)
    }
    else if "`which'" == "qcx" {
        * twenty samples of five measurements
        clear
        set obs 20
        set seed 57
        forvalues j = 1/5 {
            generate double x`j' = round(rnormal(10, 1), .01)
        }
        generate int sample = _n
    }
    else if "`which'" == "serr" {
        sysuse auto, clear
        collapse (mean) m = mpg (semean) s = mpg, by(rep78)
        drop if missing(rep78)
    }
    else if inlist("`which'", "auto", "pca", "factor", "ca", "mca", "mds") | inlist("`which'", "proc", "lasso", "lassobic", "clus", "small") {
        sysuse auto, clear
        generate byte mcat = 1 + (mpg > 18) + (mpg > 22) + (mpg > 28)
        if inlist("`which'", "clus", "mds", "small") keep in 1/20
        if "`which'" == "pca" pca price mpg weight length turn
        if "`which'" == "factor" factor price mpg weight length turn, factors(2)
        if "`which'" == "ca" ca rep78 mcat
        if "`which'" == "mca" mca foreign rep78 mcat
        if "`which'" == "mds" mds price mpg weight length, id(make) std
        if "`which'" == "proc" procrustes (price mpg) (weight length)
        if "`which'" == "clus" cluster wardslinkage price mpg weight, name(w)
        if "`which'" == "lasso" lasso linear price mpg weight length turn headroom trunk displacement gear_ratio, rseed(1)
        if "`which'" == "lassobic" lasso linear price mpg weight length turn headroom trunk displacement gear_ratio, selection(bic)
    }
    else if inlist("`which'", "meta", "metareg") {
        * twelve studies: an effect size and its standard error
        clear
        set obs 12
        generate str8 study = "Study " + string(_n)
        generate double es = real(word("-.31 -.12 .05 -.42 -.20 -.08 -.55 .10 -.25 -.18 -.36 -.02", _n))
        generate double se = real(word(".12 .20 .25 .15 .09 .30 .22 .28 .11 .17 .19 .33", _n))
        generate double dose = real(word("10 20 30 10 20 30 10 20 30 10 20 30", _n))
        generate byte grp = 1 + mod(_n, 2)
        meta set es se, studylabel(study)
        if "`which'" == "metareg" meta regress dose
    }
    else if "`which'" == "metabin" {
        * ten trials: successes and failures, treated and control
        clear
        set obs 10
        generate int n11 = real(word("12 8 20 15 9 30 11 14 22 7", _n))
        generate int n12 = real(word("38 42 60 35 41 70 39 36 58 43", _n))
        generate int n21 = real(word("18 10 28 22 10 41 17 15 30 12", _n))
        generate int n22 = real(word("32 40 52 28 40 59 33 35 50 38", _n))
        meta esize n11 n12 n21 n22
    }
    else {
        display as error "mq_data: `which'?"
        exit 198
    }
end

capture log close mq
log using "${MX_WORK}/mvqc_${MX_ONLY}.log", text replace name(mq)
set graphics off
display "##META " c(current_date) " " c(current_time) " | " c(stata_version) " | " c(born_date)

* ---- S: control charts ---------------------------------------------------
mx_case S-cchart-plain qc : cchart defects unit
mx_case S-cchart-title qc : cchart defects unit, title("Typed") note("Typed note")
mx_case S-cchart-if qc : cchart defects unit if unit <= 12
mx_case S-pchart-plain qc : pchart rejects unit ssize
mx_case S-pchart-varying qc : pchart rejects unit ssize2
mx_case S-pchart-stabilized qc : pchart rejects unit ssize2, stabilized
mx_case S-pchart-generate qc : pchart rejects unit ssize, generate(pfrac)
mx_case S-rchart-plain qcx : rchart x1-x5
mx_case S-rchart-connect qcx : rchart x1-x5, connect(l)
mx_case S-rchart-std qcx : rchart x1-x5, std(1)
mx_case S-xchart-plain qcx : xchart x1-x5
mx_case S-xchart-mean qcx : xchart x1-x5, mean(10) std(1)
mx_case S-xchart-limits qcx : xchart x1-x5, lower(9) upper(11)
mx_case S-shewhart-plain qcx : shewhart x1-x5
mx_case S-shewhart-mean qcx : shewhart x1-x5, mean(10) std(1)
mx_case S-serrbar-plain serr : serrbar m s rep78
mx_case S-serrbar-scale serr : serrbar m s rep78, scale(2)
mx_case S-serrbar-mvopts serr : serrbar m s rep78, mvopts(mcolor(red))
mx_case S-cusum-plain auto : cusum foreign weight
mx_case S-cusum-generate auto : cusum foreign weight, generate(cs)
mx_case S-cusum-yfit auto : cusum foreign weight, yfit(mcat)
mx_case S-cusum-nograph auto : cusum foreign weight, nograph
mx_case S-cusum-nocalc auto : cusum foreign weight, nocalc

* ---- S: cluster dendrogram ----------------------------------------------
mx_case S-dendro-plain clus : cluster dendrogram w
mx_case S-dendro-tree clus : cluster tree w
mx_case S-dendro-noname clus : cluster dendrogram
mx_case S-dendro-labels clus : cluster dendrogram w, labels(make) xlabel(, angle(90))
mx_case S-dendro-cutnumber clus : cluster dendrogram w, cutnumber(5)
mx_case S-dendro-cutvalue clus : cluster dendrogram w, cutvalue(2000000)
mx_case S-dendro-showcount clus : cluster dendrogram w, cutnumber(5) showcount
mx_case S-dendro-horizontal clus : cluster dendrogram w, horizontal
mx_case S-dendro-if clus : cluster dendrogram w if foreign == 0
mx_case S-dendro-quick clus : cluster dendrogram w, quick

* ---- S: multivariate -----------------------------------------------------
mx_case S-biplot-plain small : biplot mpg weight length turn
mx_case S-biplot-std small : biplot mpg weight length turn, std
mx_case S-biplot-alpha small : biplot mpg weight length turn, std alpha(0)
mx_case S-biplot-stretch small : biplot mpg weight length turn, std stretch(2)
mx_case S-biplot-mahal small : biplot mpg weight length turn, mahalanobis
mx_case S-biplot-separate small : biplot mpg weight length turn, std separate
mx_case S-biplot-rowlabel small : biplot mpg weight length turn, std rowlabel(make)
mx_case S-biplot-rowover small : biplot mpg weight length turn, std rowover(foreign)
mx_case S-biplot-table small : biplot mpg weight length turn, std table
mx_case S-biplot-nograph small : biplot mpg weight length turn, std table nograph
mx_case S-biplot-dim small : biplot mpg weight length turn, std dim(3 1)
mx_case S-biplot-negcol small : biplot mpg weight length turn, std negcol
mx_case S-screeplot-plain pca : screeplot
mx_case S-screeplot-mean pca : screeplot, mean
mx_case S-screeplot-ci pca : screeplot, ci
mx_case S-screeplot-neigen pca : screeplot, neigen(3)
mx_case S-screeplot-factor factor : screeplot
mx_case S-scree-word pca : scree
mx_case S-loadingplot-plain pca : loadingplot
mx_case S-loadingplot-three pca : loadingplot, components(3)
mx_case S-loadingplot-combined pca : loadingplot, components(3) combined
mx_case S-loadingplot-factor factor : loadingplot
mx_case S-loadingplot-maxlength pca : loadingplot, maxlength(3)
mx_case S-scoreplot-plain pca : scoreplot
mx_case S-scoreplot-three pca : scoreplot, components(3)
mx_case S-scoreplot-combined pca : scoreplot, components(3) combined
mx_case S-scoreplot-mlabel pca : scoreplot, mlabel(make)
mx_case S-cabiplot-plain ca : cabiplot
mx_case S-cabiplot-origin ca : cabiplot, origin
mx_case S-cabiplot-norow ca : cabiplot, norow
mx_case S-cabiplot-opts ca : cabiplot, rowopts(mcolor(red)) colopts(mcolor(blue))
mx_case S-caprojection-plain ca : caprojection
mx_case S-caprojection-norow ca : caprojection, norow
mx_case S-mcaplot-plain mca : mcaplot
mx_case S-mcaplot-overlay mca : mcaplot, overlay
mx_case S-mcaplot-origin mca : mcaplot, overlay origin
mx_case S-mcaplot-vars mca : mcaplot foreign rep78
mx_case S-mcaprojection-plain mca : mcaprojection
mx_case S-mcaprojection-normalize mca : mcaprojection, normalize(principal)
mx_case S-mdsconfig-plain mds : mdsconfig
mx_case S-mdsconfig-autoaspect mds : mdsconfig, autoaspect
mx_case S-mdsconfig-dim mds : mdsconfig, dimensions(2 1)
mx_case S-mdsshepard-plain mds : mdsshepard
mx_case S-mdsshepard-separate mds : mdsshepard, separate
mx_case S-mdsshepard-notransform mds : mdsshepard, notransform
mx_case S-procoverlay-plain proc : procoverlay
mx_case S-procoverlay-autoaspect proc : procoverlay, autoaspect
mx_case S-procoverlay-opts proc : procoverlay, targetopts(mcolor(red)) sourceopts(mcolor(blue))

* ---- S: meta-analysis ----------------------------------------------------
mx_case S-funnel-plain meta : meta funnelplot
mx_case S-funnel-contours meta : meta funnelplot, contours(1 5 10)
mx_case S-funnel-metric meta : meta funnelplot, metric(invse)
mx_case S-funnel-by meta : meta funnelplot, by(grp)
mx_case S-funnel-level meta : meta funnelplot, level(90)
mx_case S-funnel-random meta : meta funnelplot, random
mx_case S-funnel-n0 meta : meta funnelplot, n(50)
mx_case S-galbraith-plain meta : meta galbraithplot
mx_case S-galbraith-noreg meta : meta galbraithplot, noregline
mx_case S-galbraith-noci meta : meta galbraithplot, noci
mx_case S-labbe-plain metabin : meta labbeplot
mx_case S-labbe-noweights metabin : meta labbeplot, noreweighted
mx_case S-labbe-random metabin : meta labbeplot, random
mx_case S-labbe-continuous meta : meta labbeplot
mx_case S-bubble-plain metareg : estat bubbleplot
mx_case S-bubble-noci metareg : estat bubbleplot, noci
mx_case S-bubble-noweight metareg : estat bubbleplot, noweight
mx_case S-bubble-reweighted metareg : estat bubbleplot, reweighted

* ---- S: power, precision, group-sequential -------------------------------
mx_case S-power-n none : power twomeans 0 1, n(20(10)60) graph
mx_case S-power-two none : power twomeans 0 (0.5 1), n(20(10)60) graph
mx_case S-power-three none : power twomeans 0 (0.5 1), n(20(10)60) sd(1 2) graph
mx_case S-power-four none : power twomeans 0 (0.5 1), n(20(10)60) sd(1 2) alpha(0.01 0.05) graph
mx_case S-power-samplesize none : power twomeans 0 1, power(0.7(0.05)0.9) graph
mx_case S-power-effect none : power twomeans 0, n(20(10)60) power(0.8) graph
mx_case S-power-table none : power twomeans 0 1, n(20(10)60) table graph
mx_case S-power-nograph none : power twomeans 0 1, n(20(10)60)
mx_case S-power-xdim none : power twomeans 0 (0.5 1), n(20(10)60) graph(xdimension(delta))
mx_case S-power-bydim none : power twomeans 0 (0.5 1), n(20(10)60) sd(1 2) graph(bydimension(sd))
mx_case S-power-graphdim none : power twomeans 0 (0.5 1), n(20(10)60) graph(graphdimension(delta))
mx_case S-power-ydim none : power twomeans 0 (0.5 1), n(20(10)60) graph(ydimension(beta))
mx_case S-power-opts none : power twomeans 0 (0.5 1), n(20(10)60) graph(title("Typed") recast(line) legend(off))
mx_case S-power-horizontal none : power twomeans 0 (0.5 1), n(20(10)60) graph(horizontal)
mx_case S-power-onemean none : power onemean 0 0.5, n(10(10)50) graph
mx_case S-power-oneprop none : power oneproportion 0.5 0.6, n(50(50)300) graph
mx_case S-power-name none : power twomeans 0 1, n(20(10)60) graph(name(pw))
mx_case S-ciwidth-plain none : ciwidth onemean, n(10(10)50) probwidth(0.9) graph
mx_case S-ciwidth-two none : ciwidth onemean, n(10(10)50) probwidth(0.8 0.9) graph
mx_case S-ciwidth-nograph none : ciwidth onemean, n(10(10)50) probwidth(0.9)
mx_case S-gsdesign-plain none : gsdesign onemean 0 0.5, graphbounds
mx_case S-gsdesign-looks none : gsdesign onemean 0 0.5, nlooks(4) graphbounds
mx_case S-gsdesign-nograph none : gsdesign onemean 0 0.5
mx_case S-gsdesign-futility none : gsdesign onemean 0 0.5, nlooks(3) futility(obfleming) graphbounds
mx_case S-gsdesign-twomeans none : gsdesign twomeans 0 0.5, graphbounds
mx_case S-gsbounds-plain none : gsbounds, graphbounds
mx_case S-gsbounds-looks none : gsbounds, nlooks(4) graphbounds
mx_case S-gsbounds-nograph none : gsbounds
mx_case S-gsdesign-opts none : gsdesign onemean 0 0.5, nlooks(3) graphbounds(title("Typed") legend(off))
mx_case S-gsdesign-name none : gsdesign onemean 0 0.5, graphbounds(name(gs))
mx_case S-gsbounds-futility none : gsbounds, nlooks(3) futility(obfleming) graphbounds

* ---- S: lasso ------------------------------------------------------------
mx_case S-coefpath-plain lasso : coefpath
mx_case S-coefpath-xunits lasso : coefpath, xunits(lnlambda)
mx_case S-coefpath-minmax lasso : coefpath, minmax
mx_case S-coefpath-lineopts lasso : coefpath, lineopts(lcolor(red))
mx_case S-coefpath-rawcoefs lasso : coefpath, rawcoefs
mx_case S-coefpath-data lasso : coefpath, data("${MX_WORK}/num/coefpath", replace)
mx_case S-coefpath-mono lasso : coefpath, mono
mx_case S-cvplot-plain lasso : cvplot
mx_case S-cvplot-se lasso : cvplot, se
mx_case S-cvplot-xunits lasso : cvplot, xunits(rlnlambda)
mx_case S-cvplot-minmax lasso : cvplot, minmax
mx_case S-cvplot-bic lassobic : cvplot
mx_case S-bicplot-plain lassobic : bicplot
mx_case S-bicplot-minmax lassobic : bicplot, minmax
mx_case S-bicplot-cv lasso : bicplot

* ---- E: refusals ---------------------------------------------------------
mx_case E-screeplot-none auto : screeplot
mx_case E-loadingplot-none auto : loadingplot
mx_case E-scoreplot-none auto : scoreplot
mx_case E-cabiplot-none auto : cabiplot
mx_case E-caprojection-none auto : caprojection
mx_case E-mcaplot-none auto : mcaplot
mx_case E-mcaprojection-none auto : mcaprojection
mx_case E-mdsconfig-none auto : mdsconfig
mx_case E-mdsshepard-none auto : mdsshepard
mx_case E-procoverlay-none auto : procoverlay
mx_case E-coefpath-none auto : coefpath
mx_case E-cvplot-none auto : cvplot
mx_case E-bicplot-none auto : bicplot
mx_case E-bubble-none auto : estat bubbleplot
mx_case E-funnel-notset auto : meta funnelplot
mx_case E-galbraith-notset auto : meta galbraithplot
mx_case E-labbe-notset auto : meta labbeplot
mx_case E-dendro-none auto : cluster dendrogram
mx_case E-screeplot-wrong lasso : screeplot
mx_case E-cabiplot-wrong pca : cabiplot
mx_case E-mdsconfig-wrong pca : mdsconfig
mx_case E-coefpath-wrong pca : coefpath
mx_case E-bubble-wrong pca : estat bubbleplot
mx_case E-cchart-novars auto : cchart
mx_case E-cchart-string auto : cchart make mpg
mx_case E-pchart-two qc : pchart rejects unit
mx_case E-xchart-one qcx : xchart x1
mx_case E-serrbar-two serr : serrbar m s
mx_case E-cusum-notbinary auto : cusum mpg weight
mx_case E-biplot-one small : biplot mpg
mx_case E-biplot-by small : biplot mpg weight length, by(foreign)
mx_case E-cchart-by qc : cchart defects unit, by(ssize2)
mx_case E-screeplot-by pca : screeplot, by(foreign)
mx_case E-cchart-or qc : cchart defects unit || scatter defects unit
mx_case E-serrbar-or serr : serrbar m s rep78 || scatter m rep78
mx_case E-screeplot-or pca : screeplot || scatter mpg weight
mx_case E-biplot-or small : biplot mpg weight length || scatter mpg weight
mx_case E-funnel-or meta : meta funnelplot || scatter es se
mx_case E-power-or none : power twomeans 0 1, n(20(10)60) graph || scatter mpg weight
mx_case E-coefpath-or lasso : coefpath || scatter mpg weight
mx_case E-cchart-addplot qc : cchart defects unit, addplot(scatter rejects unit)
mx_case E-screeplot-addplot pca : screeplot, addplot(function y = 1, range(1 5))
mx_case E-biplot-addplot small : biplot mpg weight length, addplot(scatter mpg weight)

* ---- W: words ------------------------------------------------------------
mx_case W-cchar qc : cchar defects unit
mx_case W-pchar qc : pchar rejects unit ssize
mx_case W-rchar qcx : rchar x1-x5
mx_case W-xchar qcx : xchar x1-x5
mx_case W-shewhar qcx : shewhar x1-x5
mx_case W-shew qcx : shew x1-x5
mx_case W-serrba serr : serrba m s rep78
mx_case W-cusu auto : cusu foreign weight
mx_case W-cluster-dendrogra clus : cluster dendrogra w
mx_case W-cluster-dend clus : cluster dend w
mx_case W-cluster-den clus : cluster den w
mx_case W-cluster-tre clus : cluster tre w
mx_case W-cluster-tr clus : cluster tr w
mx_case W-clus-dendrogram clus : clus dendrogram w
mx_case W-cl-dendrogram clus : cl dendrogram w
mx_case W-biplo small : biplo mpg weight length turn
mx_case W-screeplo pca : screeplo
mx_case W-scre pca : scre
mx_case W-loadingplo pca : loadingplo
mx_case W-loading pca : loading
mx_case W-scoreplo pca : scoreplo
mx_case W-score pca : score
mx_case W-cabiplo ca : cabiplo
mx_case W-caprojectio ca : caprojectio
mx_case W-mcaplo mca : mcaplo
mx_case W-mcaprojectio mca : mcaprojectio
mx_case W-mdsconfi mds : mdsconfi
mx_case W-mdsshepar mds : mdsshepar
mx_case W-procoverla proc : procoverla
mx_case W-meta-funnelplo meta : meta funnelplo
mx_case W-meta-funnel meta : meta funnel
mx_case W-meta-funn meta : meta funn
mx_case W-meta-fun meta : meta fun
mx_case W-meta-galbraithplo meta : meta galbraithplo
mx_case W-meta-galbraith meta : meta galbraith
mx_case W-meta-galb meta : meta galb
mx_case W-meta-gal meta : meta gal
mx_case W-meta-labbeplo metabin : meta labbeplo
mx_case W-meta-labbe metabin : meta labbe
mx_case W-meta-labb metabin : meta labb
mx_case W-estat-bubbleplo metareg : estat bubbleplo
mx_case W-estat-bubble metareg : estat bubble
mx_case W-estat-bubb metareg : estat bubb
mx_case W-powe none : powe twomeans 0 1, n(20(10)60) graph
mx_case W-pow none : pow twomeans 0 1, n(20(10)60) graph
mx_case W-power-grap none : power twomeans 0 1, n(20(10)60) grap
mx_case W-power-gr none : power twomeans 0 1, n(20(10)60) gr
mx_case W-power-g none : power twomeans 0 1, n(20(10)60) g
mx_case W-ciwidt none : ciwidt onemean, n(10(10)50) probwidth(0.9) graph
mx_case W-ciwidth-gr none : ciwidth onemean, n(10(10)50) probwidth(0.9) gr
mx_case W-gsdesig none : gsdesig onemean 0 0.5, graphbounds
mx_case W-gsdesign-gr none : gsdesign onemean 0 0.5, graphb
mx_case W-gsdesign-g none : gsdesign onemean 0 0.5, graphbound
mx_case W-gsdesign-graph none : gsdesign onemean 0 0.5, graph
mx_case W-gsbound none : gsbound, graphbounds
mx_case W-gsbounds-gr none : gsbounds, graphb
mx_case W-coefpat lasso : coefpat
mx_case W-cvplo lasso : cvplo
mx_case W-bicplo lassobic : bicplo

display "##DONE"
log close mq
