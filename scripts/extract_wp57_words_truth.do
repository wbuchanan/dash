*! extract_wp57_words_truth.do
*! Measure, BY PROBING STATA ITSELF, which lines of the control charts,
*! serrbar, cusum, the multivariate plots, the meta-analysis plots, the
*! power, precision and group-sequential graphs and the lasso plots
*! (WP-57a) leave a graph: each command as it is typed, its word alone,
*! its word (or second word) a letter shorter, the commands that draw
*! only with an option (-graph-, -graphbounds-) with it, without it and
*! with its shorter spellings, the options that stop the graph, and the
*! subcommands of -cluster- and -meta- that draw nothing.  The notebook
*! rewriter (dash_magic.py) follows the answers: a line is sent to dash
*! if and only if Stata drew from it.
*!
*!   -> test/fixtures/wp57_command_words_truth.json
*!
*! Per line: the return code and the number of graphs in memory after it.
*! No file is fetched: the data and the models are mq_data's
*! (test/cert_mvqc_data.do: sysuse auto and typed rows).  No persistent
*! setting is changed.
*!
*! Run from a scratch directory, the repository in DASH_REPO and the
*! commit in DASH_COMMIT:
*!
*!   printf 'do "<repo>/scripts/extract_wp57_words_truth.do"\n' > <dir>/run.do
*!   DASH_REPO=<repo> DASH_COMMIT=<hash> sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!
*! The file is written in the working directory; copy it to test/fixtures.
*! ---------------------------------------------------------------------------
version 19
clear all
set more off
local repo : env DASH_REPO
quietly do "`repo'/test/cert_mvqc_data.do"

capture program drop w57w_setup
program define w57w_setup
    version 19
    args which
    capture graph drop _all
    capture cluster drop _all
    quietly mq_data `which'
end

* group @ setup @ line.  The group names what the line probes: typed (the
* command as it is used), alone (the word or words and nothing else),
* short (a word a letter shorter), opt (the option a command draws with,
* its shorter spellings, and the line without it), noopt (an option
* that may stop the graph), sub (another subcommand of the first word).
local cases `" "typed@qc@cchart defects unit" "alone@qc@cchart" "short@qc@cchar defects unit" "typed@qc@pchart rejects unit ssize" "typed@qc@pchart rejects unit ssize2, stabilized" "alone@qc@pchart" "short@qc@pchar rejects unit ssize" "noopt@qc@cchart defects unit, nograph" "noopt@qc@cchart defects unit, nogr" "noopt@qc@cchart defects unit, nog" "noopt@qc@cchart defects unit, no" "noopt@qc@pchart rejects unit ssize, nograph" "noopt@qc@pchart rejects unit ssize, nog" "typed@qcx@rchart x1-x5" "typed@qcx@rchart x1-x5, std(1)" "alone@qcx@rchart" "short@qcx@rchar x1-x5" "typed@qcx@xchart x1-x5" "typed@qcx@xchart x1-x5, mean(10) std(1)" "alone@qcx@xchart" "short@qcx@xchar x1-x5" "typed@qcx@shewhart x1-x5" "alone@qcx@shewhart" "short@qcx@shewhar x1-x5" "noopt@qcx@rchart x1-x5, nograph" "noopt@qcx@xchart x1-x5, nograph" "noopt@qcx@shewhart x1-x5, nograph" "noopt@qcx@rchart x1-x5, nog" "noopt@qcx@xchart x1-x5, nog" "noopt@qcx@shewhart x1-x5, nog" "typed@serr@serrbar m s rep78" "typed@serr@serrbar m s rep78, scale(2)" "alone@serr@serrbar" "short@serr@serrba m s rep78" "noopt@serr@serrbar m s rep78, nograph" "typed@auto@cusum foreign weight" "typed@auto@cusum foreign weight, yfit(mcat)" "alone@auto@cusum" "short@auto@cusu foreign weight" "noopt@auto@cusum foreign weight, nograph" "noopt@auto@cusum foreign weight, nograp" "noopt@auto@cusum foreign weight, nogra" "noopt@auto@cusum foreign weight, nogr" "noopt@auto@cusum foreign weight, nog" "noopt@auto@cusum foreign weight, no" "noopt@auto@cusum foreign weight, generate(z1)" "noopt@auto@cusum foreign weight, nocalc" "typed@auto@biplot mpg weight length" "typed@auto@biplot mpg weight length, std" "alone@auto@biplot" "short@auto@biplo mpg weight length" "noopt@auto@biplot mpg weight length, nograph" "alone@pca@screeplot" "alone@pca@scree" "typed@pca@screeplot, mean" "typed@pca@scree, neigen(3)" "short@pca@screeplo""'
local cases `"`cases' "short@pca@scre" "alone@pca@loadingplot" "typed@pca@loadingplot, factors(3)" "short@pca@loadingplo" "alone@pca@scoreplot" "typed@pca@scoreplot, mlabel(foreign)" "short@pca@scoreplo" "alone@clus@cluster dendrogram" "alone@clus@cluster tree" "typed@clus@cluster dendrogram w" "typed@clus@cluster tree w, cutnumber(5)" "short@clus@cluster dendrogra" "short@clus@cluster dendr" "short@clus@cluster dend" "short@clus@cluster den" "short@clus@cluster tre" "short@clus@cluster tr" "short@clus@cluster t" "alone@clus@cluster" "sub@clus@cluster list" "sub@clus@cluster dir" "sub@clus@cluster generate g3 = groups(3)" "alone@meta@meta funnelplot" "typed@meta@meta funnelplot, contours(1 5 10)" "short@meta@meta funnelplo" "short@meta@meta funnel" "short@meta@meta funne" "alone@meta@meta galbraithplot" "short@meta@meta galbraith" "short@meta@meta galbrait" "short@meta@meta galbrai" "short@meta@meta galbra" "short@meta@meta galbr" "short@meta@meta galb" "short@meta@meta gal" "short@meta@meta ga" "alone@meta@meta" "sub@meta@meta summarize" "sub@meta@meta query" "alone@metabin@meta labbeplot" "typed@metabin@meta labbeplot, reweighted" "short@metabin@meta labbe" "short@metabin@meta labb" "alone@metareg@estat bubbleplot" "typed@metareg@estat bubbleplot, reweighted" "short@metareg@estat bubble" "short@metareg@estat bubbl" "typed@none@power twomeans 0 (0.5(0.1)1), graph" "opt@none@power twomeans 0 (0.5(0.1)1)" "opt@none@power twomeans 0 (0.5(0.1)1), grap" "opt@none@power twomeans 0 (0.5(0.1)1), gra" "opt@none@power twomeans 0 (0.5(0.1)1), gr" "opt@none@power twomeans 0 (0.5(0.1)1), g" "opt@none@power twomeans 0 (0.5(0.1)1), graph(ydimension(power))""'
local cases `"`cases' "opt@none@power twomeans 0 (0.5(0.1)1), table" "opt@none@power twomeans 0 (0.5(0.1)1), table graph" "alone@none@power" "typed@none@ciwidth onemean, n(10(10)50) sd(1) probwidth(0.9) graph" "opt@none@ciwidth onemean, n(10(10)50) sd(1) probwidth(0.9)" "opt@none@ciwidth onemean, n(10(10)50) sd(1) probwidth(0.9) gr" "opt@none@ciwidth onemean, n(10(10)50) sd(1) probwidth(0.9) g" "short@none@ciwidt onemean, n(10(10)50) sd(1) probwidth(0.9) graph" "alone@none@ciwidth" "typed@none@gsdesign twomeans 0 1, graphbounds" "opt@none@gsdesign twomeans 0 1" "opt@none@gsdesign twomeans 0 1, graphbound" "opt@none@gsdesign twomeans 0 1, graphb" "opt@none@gsdesign twomeans 0 1, graph" "opt@none@gsdesign twomeans 0 1, graphbounds(xdimlooks)" "short@none@gsdesig twomeans 0 1, graphbounds" "alone@none@gsdesign" "typed@none@gsbounds, nlooks(3) graphbounds" "opt@none@gsbounds, nlooks(3)" "opt@none@gsbounds, nlooks(3) graphb" "opt@none@gsbounds, nlooks(3) graph" "short@none@gsbound, nlooks(3) graphbounds" "short@none@gsboun, nlooks(3) graphbounds" "alone@none@gsbounds" "alone@lasso@coefpath" "typed@lasso@coefpath, minmax" "short@lasso@coefpat" "alone@lasso@cvplot" "typed@lasso@cvplot, se" "short@lasso@cvplo" "alone@lassobic@bicplot" "typed@lassobic@bicplot, minmax" "short@lassobic@bicplo" "alone@ca@cabiplot" "typed@ca@cabiplot, origin" "short@ca@cabiplo" "alone@ca@caprojection" "short@ca@caprojectio" "alone@mca@mcaplot" "typed@mca@mcaplot, overlay" "short@mca@mcaplo" "alone@mca@mcaprojection""'
local cases `"`cases' "short@mca@mcaprojectio" "alone@mds@mdsconfig" "typed@mds@mdsconfig, autoaspect" "short@mds@mdsconfi" "alone@mds@mdsshepard" "short@mds@mdsshepar" "alone@proc@procoverlay" "typed@proc@procoverlay, autoaspect" "short@proc@procoverla""'

tempname fh
file open `fh' using "wp57_command_words_truth.json", write text replace
local commit : env DASH_COMMIT
file write `fh' "{" _n `" "_meta": {"' _n
file write `fh' `"  "born_date": "`c(born_date)'","' _n
file write `fh' `"  "dash_commit": "`commit'","' _n
file write `fh' `"  "extracted": "`c(current_date)' `c(current_time)'","' _n
file write `fh' `"  "note": "graphs: the number of graphs in memory after the line; a line drew when rc is 0 and graphs is 1 or more","' _n
file write `fh' `"  "source": "scripts/extract_wp57_words_truth.do","' _n
file write `fh' `"  "stata_version": "`c(stata_version)'""' _n " }," _n `" "cases": ["' _n
local k 0
local n : word count `cases'
local last
foreach c of local cases {
    local ++k
    mata: st_local("group", ustrsplit(st_local("c"), "@")[1])
    mata: st_local("setup", ustrsplit(st_local("c"), "@")[2])
    mata: st_local("line", ustrsplit(st_local("c"), "@")[3])
    * A setup is made once for the lines that follow it, and again
    * after a line that may have changed the data or the results.
    if "`setup'" != "`last'" w57w_setup `setup'
    local last `setup'
    capture graph drop _all
    capture noisily `line'
    local rc = _rc
    capture quietly graph dir
    local got `r(list)'
    local ng : word count `got'
    capture graph drop _all
    if inlist("`group'", "sub", "noopt") local last
    local sep = cond(`k' < `n', ",", "")
    file write `fh' `"  {"group": "`group'", "setup": "`setup'", "typed": "`line'", "rc": `rc', "graphs": `ng'}`sep'"' _n
}
file write `fh' " ]" _n "}" _n
file close `fh'
display "wp57 words: `k' lines measured"
