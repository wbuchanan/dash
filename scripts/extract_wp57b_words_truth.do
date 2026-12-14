*! extract_wp57b_words_truth.do
*! Measure, BY PROBING STATA ITSELF, which lines of the treatment-effect
*! plots (tebalance, teffects overlap, lateoverlap, latebalance, the
*! estat plots after didregress, hdidregress and mediate, categraph),
*! irtgraph, bayesgraph and bmagraph (WP-57b) leave a graph: each
*! command as it is typed, its word or words alone, a word a letter
*! shorter, the option estat aggregation draws with and its shorter
*! spellings, and the subcommands that draw nothing.  The notebook
*! rewriter (dash_magic.py) follows the answers: a line is sent to dash
*! if and only if Stata drew from it.
*!
*!   -> test/fixtures/wp57b_command_words_truth.json
*!
*! Per line: the return code and the number of graphs in memory after it.
*! No file is fetched: the data and the models are tb_data's
*! (test/cert_teib_data.do: sysuse data and typed rows).  No persistent
*! setting is changed.
*!
*! Run from a scratch directory, the repository in DASH_REPO and the
*! commit in DASH_COMMIT:
*!
*!   printf 'do "<repo>/scripts/extract_wp57b_words_truth.do"\n' > <dir>/run.do
*!   DASH_REPO=<repo> DASH_COMMIT=<hash> sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!
*! The file is written in the working directory; copy it to test/fixtures.
*! ---------------------------------------------------------------------------
version 19
clear all
set more off
local repo : env DASH_REPO
quietly do "`repo'/test/cert_teib_data.do"

capture program drop w57bw_setup
program define w57bw_setup
    version 19
    args which
    capture graph drop _all
    quietly tb_data `which'
end

* group @ setup @ line.  The group names what the line probes: typed (the
* command as it is used), alone (the word or words and nothing else),
* short (a word a letter shorter, or the shortest Stata takes), opt (the
* option a command draws with, its shorter spellings, and the line
* without it), sub (another subcommand of the first word).
local cases `" "typed@psm@tebalance box age" "alone@psm@tebalance box" "typed@psm@tebalance density age" "alone@psm@tebalance density" "short@psm@tebalance bo age" "short@psm@tebalance den age" "short@psm@tebalance de age" "short@psm@tebalanc box age""'
local cases `"`cases' "alone@psm@tebalance" "sub@psm@tebalance summarize" "alone@ipw@teffects overlap" "typed@ipw@teffects overlap, kernel(triangle) n(100)" "short@ipw@teffects overla" "alone@ipw@teoverlap" "short@ipw@teoverla" "typed@ipw@teoverlap, nolabel""'
local cases `"`cases' "typed@ipw@tebalance density age" "sub@ipw@tebalance summarize" "sub@ipw@tebalance overid" "sub@ipw@teffects ipw (wage) (union age grade tenure)" "alone@late@lateoverlap" "typed@late@lateoverlap, kernel(triangle) n(100)" "short@late@lateoverla" "typed@late@latebalance density age""'
local cases `"`cases' "alone@late@latebalance density" "short@late@latebalance den age" "short@late@latebalance de age" "alone@late@latebalance" "sub@late@latebalance summarize" "alone@did@estat trendplots" "typed@did@estat trendplots, omeans" "short@did@estat trendplot""'
local cases `"`cases' "short@did@estat trendplo" "alone@did@estat grangerplot" "typed@did@estat grangerplot, nleads(2) nlags(2)" "short@did@estat grangerplo" "sub@did@estat ptrends" "sub@did@estat granger" "alone@hdid@estat atetplot" "typed@hdid@estat atetplot, sci""'
local cases `"`cases' "short@hdid@estat atetp" "short@hdid@estat atet" "typed@hdid@estat aggregation, cohort graph" "typed@hdid@estat aggregation, dynamic graph(title(Typed))" "opt@hdid@estat aggregation, cohort" "opt@hdid@estat aggregation, cohort g" "opt@hdid@estat aggregation, cohort gr" "opt@hdid@estat aggregation, cohort gra""'
local cases `"`cases' "opt@hdid@estat aggregation, cohort grap" "alone@hdid@estat aggregation" "opt@hdid@estat aggregation, graph" "short@hdid@estat aggreg, cohort graph" "short@hdid@estat aggre, cohort graph" "alone@med@estat effectsplot" "typed@med@estat effectsplot, title(Typed)" "short@med@estat effectsp""'
local cases `"`cases' "short@med@estat effects" "sub@med@estat proportion" "typed@cate@categraph histogram" "typed@cate@categraph histogram, by(south)" "alone@cate@categraph" "short@cate@categrap histogram" "short@cate@categraph histogra" "short@cate@categraph hist" "short@cate@categraph his" "short@cate@categraph hi" "short@cate@categraph h""'
local cases `"`cases' "typed@cate@categraph iateplot age" "alone@cate@categraph iateplot" "short@cate@categraph iateplo age" "short@cate@categraph iatepl age" "short@cate@categraph iatep age" "short@cate@categraph iate age" "short@cate@categraph iat age" "short@cate@categraph i age" "typed@categ@categraph gateplot" "short@categ@categraph gateplo" "short@categ@categraph gatepl" "short@categ@categraph gatep" "short@categ@categraph gate" "short@categ@categraph gat" "short@categ@categraph g" "typed@irt2@irtgraph icc" "typed@irt2@irtgraph icc q1" "typed@irt2@irtgraph tcc""'
local cases `"`cases' "typed@irt2@irtgraph iif" "typed@irt2@irtgraph tif" "typed@irt2@irtgraph tif, se" "alone@irt2@irtgraph" "short@irt2@irtgrap icc" "short@irt2@irtgraph ic" "short@irt2@irtgraph tc" "short@irt2@irtgraph ii""'
local cases `"`cases' "short@irt2@irtgraph ti" "typed@bay@bayesgraph trace _all" "typed@bay@bayesgraph trace {mpg:weight}" "alone@bay@bayesgraph trace" "alone@bay@bayesgraph" "short@bay@bayesgrap trace _all" "short@bay@bayesgraph trac _all" "typed@bay@bayesgraph ac {mpg:weight}""'
local cases `"`cases' "short@bay@bayesgraph a {mpg:weight}" "typed@bay@bayesgraph cusum {mpg:weight}" "short@bay@bayesgraph cusu {mpg:weight}" "typed@bay@bayesgraph histogram {mpg:weight}" "short@bay@bayesgraph histogra {mpg:weight}" "short@bay@bayesgraph hist {mpg:weight}" "short@bay@bayesgraph his {mpg:weight}" "short@bay@bayesgraph hi {mpg:weight}" "short@bay@bayesgraph h {mpg:weight}" "typed@bay@bayesgraph kdensity {mpg:weight}" "short@bay@bayesgraph kdensit {mpg:weight}""'
local cases `"`cases' "short@bay@bayesgraph kdens {mpg:weight}" "short@bay@bayesgraph kden {mpg:weight}" "short@bay@bayesgraph kde {mpg:weight}" "short@bay@bayesgraph kd {mpg:weight}" "short@bay@bayesgraph k {mpg:weight}" "typed@bay@bayesgraph matrix _all" "short@bay@bayesgraph matri _all" "typed@bay@bayesgraph diagnostics {mpg:weight}" "short@bay@bayesgraph diagnostic {mpg:weight}" "short@bay@bayesgraph diag {mpg:weight}" "short@bay@bayesgraph dia {mpg:weight}" "short@bay@bayesgraph di {mpg:weight}" "short@bay@bayesgraph d {mpg:weight}" "alone@bay@bayesgraph diagnostics" "sub@bay@bayesstats summary""'
local cases `"`cases' "typed@bma@bmagraph pmp" "typed@bma@bmagraph pmp, cumulative" "typed@bma@bmagraph msize" "typed@bma@bmagraph varmap" "typed@bma@bmagraph coefdensity mpg" "typed@bma@bmagraph coefdensity mpg weight, combine" "alone@bma@bmagraph coefdensity" "alone@bma@bmagraph""'
local cases `"`cases' "short@bma@bmagrap pmp" "short@bma@bmagraph pm" "short@bma@bmagraph msiz" "short@bma@bmagraph msi" "short@bma@bmagraph ms" "short@bma@bmagraph m" "short@bma@bmagraph varma" "short@bma@bmagraph coefdensit mpg" "short@bma@bmagraph coefdens mpg" "short@bma@bmagraph coefden mpg" "short@bma@bmagraph coefde mpg" "short@bma@bmagraph coefd mpg" "short@bma@bmagraph coef mpg" "short@bma@bmagraph coe mpg" "short@bma@bmagraph c mpg" "sub@bma@bmastats models""'

tempname fh
file open `fh' using "wp57b_command_words_truth.json", write text replace
local commit : env DASH_COMMIT
file write `fh' "{" _n `" "_meta": {"' _n
file write `fh' `"  "born_date": "`c(born_date)'","' _n
file write `fh' `"  "dash_commit": "`commit'","' _n
file write `fh' `"  "extracted": "`c(current_date)' `c(current_time)'","' _n
file write `fh' `"  "note": "graphs: the number of graphs in memory after the line; a line drew when rc is 0 and graphs is 1 or more","' _n
file write `fh' `"  "source": "scripts/extract_wp57b_words_truth.do","' _n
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
    if "`setup'" != "`last'" w57bw_setup `setup'
    local last `setup'
    capture graph drop _all
    capture noisily `line'
    local rc = _rc
    capture quietly graph dir
    local got `r(list)'
    local ng : word count `got'
    capture graph drop _all
    if "`group'" == "sub" local last
    local sep = cond(`k' < `n', ",", "")
    file write `fh' `"  {"group": "`group'", "setup": "`setup'", "typed": "`line'", "rc": `rc', "graphs": `ng'}`sep'"' _n
}
file write `fh' " ]" _n "}" _n
file close `fh'
display "wp57b words: `k' lines measured"
