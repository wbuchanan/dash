*! extract_wp55_words_truth.do
*! Measure, BY PROBING STATA ITSELF, which lines of the nineteen commands
*! that draw from a fitted model or from -margins- (WP-55) leave a graph:
*! each command as it is typed, its word alone, its word one letter
*! shorter, the second words of -fp plot-, -estat coefplot- and -estat
*! waldplot- shortened, -roctab- and -roccomp- with and without -graph-
*! and its shorter spellings, and -lroc- and -lsens- with -nograph- and
*! its shorter spellings.  The notebook rewriter (dash_magic.py) follows
*! the answers: a line is sent to dash if and only if Stata drew from it.
*!
*!   -> test/fixtures/wp55_command_words_truth.json
*!
*! Per line: the return code and the number of graphs in memory after it.
*! No file is fetched: the data are -sysuse auto- and ten typed rows.
*! No persistent setting is changed.
*!
*! Run from a scratch directory, the commit in DASH_COMMIT:
*!
*!   printf 'do "<repo>/scripts/extract_wp55_words_truth.do"\n' > <dir>/run.do
*!   DASH_COMMIT=<hash> sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!
*! The file is written in the working directory; copy it to test/fixtures.
*! ---------------------------------------------------------------------------
version 19
clear all
set more off

capture program drop w55w_setup
program define w55w_setup
    version 19
    args which
    capture graph drop _all
    if "`which'" == "regress" {
        sysuse auto, clear
        quietly regress price mpg weight foreign
    }
    else if "`which'" == "logistic" {
        sysuse auto, clear
        quietly logistic foreign mpg weight
    }
    else if "`which'" == "data" {
        sysuse auto, clear
    }
    else if "`which'" == "rocfit" {
        clear
        quietly set obs 10
        generate byte disease = _n > 5
        generate byte rating = mod(_n - 1, 5) + 1
        generate int pop = real(word("33 6 6 11 2 3 2 2 11 33", _n))
        quietly expand pop
        quietly rocfit disease rating
    }
    else if "`which'" == "rocreg" {
        sysuse auto, clear
        quietly rocreg foreign mpg, probit ml
    }
    else if "`which'" == "npregress" {
        sysuse auto, clear
        quietly npregress kernel mpg weight
    }
    else if "`which'" == "fracpoly" {
        sysuse auto, clear
        quietly fracpoly: regress mpg weight foreign
    }
    else if "`which'" == "fp" {
        sysuse auto, clear
        quietly fp <weight>: regress mpg <weight> foreign
    }
    else if "`which'" == "margins" {
        sysuse auto, clear
        quietly regress price i.foreign mpg
    }
    else if "`which'" == "sqreg" {
        sysuse auto, clear
        set seed 1
        quietly sqreg price mpg weight, quantiles(.25 .5 .75) reps(20) nodots
    }
    else if "`which'" == "ivqregress" {
        sysuse auto, clear
        quietly ivqregress iqr price (mpg = trunk headroom turn), quantile(25 50 75)
    }
end

* group @ setup @ line.  The group names what the line probes: typed (the
* command as it is used), alone (the word and nothing else), short (the
* word, or the second word, a letter shorter), graph and nograph (the
* option and its shorter spellings).
local cases `" "typed@regress@rvfplot, mcolor(red)" "alone@regress@rvfplot" "short@regress@rvfplo" "typed@regress@rvpplot mpg" "alone@regress@rvpplot" "short@regress@rvpplo mpg" "typed@regress@lvr2plot, mcolor(red)" "alone@regress@lvr2plot" "short@regress@lvr2plo" "typed@regress@avplot mpg" "alone@regress@avplot" "short@regress@avplo mpg" "typed@regress@avplots, mcolor(red)" "alone@regress@avplots" "typed@regress@cprplot mpg" "alone@regress@cprplot" "short@regress@cprplo mpg" "typed@regress@acprplot mpg" "alone@regress@acprplot" "short@regress@acprplo mpg" "'
local cases `"`cases' "typed@logistic@lroc, mcolor(red)" "alone@logistic@lroc" "short@logistic@lro" "nograph@logistic@lroc, nograph" "nograph@logistic@lroc, nograp" "nograph@logistic@lroc, nogra" "nograph@logistic@lroc, nogr" "nograph@logistic@lroc, nog" "typed@logistic@lsens, mcolor(red)" "alone@logistic@lsens" "short@logistic@lsen" "nograph@logistic@lsens, nograph" "nograph@logistic@lsens, nograp" "nograph@logistic@lsens, nogra" "nograph@logistic@lsens, nogr" "nograph@logistic@lsens, nog" "'
local cases `"`cases' "graph@data@roctab foreign mpg, graph" "graph@data@roctab foreign mpg, grap" "graph@data@roctab foreign mpg, gra" "graph@data@roctab foreign mpg, gr" "graph@data@roctab foreign mpg, g" "graph@data@roctab foreign mpg" "graph@data@roctab foreign mpg, summary" "graph@data@roctab foreign mpg, summary graph" "alone@data@roctab" "short@data@rocta foreign mpg, graph" "graph@data@roccomp foreign mpg weight, graph" "graph@data@roccomp foreign mpg weight, grap" "graph@data@roccomp foreign mpg weight, gra" "graph@data@roccomp foreign mpg weight, gr" "graph@data@roccomp foreign mpg weight, g" "graph@data@roccomp foreign mpg weight" "graph@data@roccomp foreign mpg weight, summary graph" "alone@data@roccomp" "short@data@roccom foreign mpg weight, graph" "'
local cases `"`cases' "typed@rocfit@rocplot, confband" "alone@rocfit@rocplot" "short@rocfit@rocplo" "typed@rocreg@rocregplot, plot1opts(mcolor(red))" "alone@rocreg@rocregplot" "short@rocreg@rocregplo" "typed@npregress@npgraph, mcolor(red)" "alone@npregress@npgraph" "short@npregress@npgrap" "typed@fracpoly@fracplot, mcolor(red)" "alone@fracpoly@fracplot" "typed@fracpoly@fracplot weight" "short@fracpoly@fracplo" "'
local cases `"`cases' "typed@fp@fp plot, residuals(none)" "alone@fp@fp plot" "short@fp@fp plo, residuals(none)" "short@fp@fp pl, residuals(none)" "short@fp@fp p, residuals(none)" "alone@fp@fp" "typed@margins@marginsplot, noci" "alone@margins@marginsplot" "short@margins@marginsplo" "typed@sqreg@estat coefplot, mcolor(red)" "alone@sqreg@estat coefplot" "short@sqreg@estat coefplo" "short@sqreg@estat coefp" "short@sqreg@estat coef" "typed@ivqregress@estat coefplot" "alone@ivqregress@estat waldplot" "short@ivqregress@estat waldplo" "short@ivqregress@estat wald" "alone@regress@estat coefplot" "alone@regress@estat waldplot" "'

tempname fh
file open `fh' using "wp55_command_words_truth.json", write text replace
local commit : env DASH_COMMIT
file write `fh' "{" _n `" "_meta": {"' _n
file write `fh' `"  "born_date": "`c(born_date)'","' _n
file write `fh' `"  "dash_commit": "`commit'","' _n
file write `fh' `"  "extracted": "`c(current_date)' `c(current_time)'","' _n
file write `fh' `"  "note": "graphs: the number of graphs in memory after the line; a line drew when rc is 0 and graphs is 1 or more","' _n
file write `fh' `"  "source": "scripts/extract_wp55_words_truth.do","' _n
file write `fh' `"  "stata_version": "`c(stata_version)'""' _n " }," _n `" "cases": ["' _n
local k 0
local n : word count `cases'
foreach c of local cases {
    local ++k
    mata: st_local("group", ustrsplit(st_local("c"), "@")[1])
    mata: st_local("setup", ustrsplit(st_local("c"), "@")[2])
    mata: st_local("line", ustrsplit(st_local("c"), "@")[3])
    w55w_setup `setup'
    if "`setup'" == "margins" quietly margins foreign
    capture noisily `line'
    local rc = _rc
    quietly graph dir
    local got `r(list)'
    local ng : word count `got'
    capture graph drop _all
    local sep = cond(`k' < `n', ",", "")
    file write `fh' `"  {"group": "`group'", "setup": "`setup'", "typed": "`line'", "rc": `rc', "graphs": `ng'}`sep'"' _n
}
file write `fh' " ]" _n "}" _n
file close `fh'
display "wp55 words: `k' lines measured"
