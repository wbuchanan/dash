*! extract_wp56_words_truth.do
*! Measure, BY PROBING STATA ITSELF, which lines of the time-series,
*! survival and epidemiology graph commands (WP-56) leave a graph: each
*! command as it is typed, its word alone, its word (or second word) a
*! letter shorter, the commands that draw only with an option (-graph-,
*! -ciplot-, -plot()-) with it, without it and with its shorter
*! spellings, the options that stop the graph, and the subcommands of
*! -sts-, -irf- and -fcast- that draw nothing.  The notebook rewriter
*! (dash_magic.py) follows the answers: a line is sent to dash if and
*! only if Stata drew from it.
*!
*!   -> test/fixtures/wp56_command_words_truth.json
*!
*! Per line: the return code and the number of graphs in memory after it.
*! No file is fetched: the data are -sysuse- files and twelve typed rows.
*! No persistent setting is changed.  The irf and simulation files are
*! written in the working directory.
*!
*! Run from a scratch directory, the commit in DASH_COMMIT:
*!
*!   printf 'do "<repo>/scripts/extract_wp56_words_truth.do"\n' > <dir>/run.do
*!   DASH_COMMIT=<hash> sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!
*! The file is written in the working directory; copy it to test/fixtures.
*! ---------------------------------------------------------------------------
version 19
clear all
set more off

capture program drop w56w_setup
program define w56w_setup
    version 19
    args which
    capture graph drop _all
    capture irf set, clear
    capture ereturn clear
    if inlist("`which'", "ts", "arima", "sbc") {
        sysuse gnp96, clear
        quietly tsset date
        if "`which'" == "arima" quietly arima D.gnp96, ar(1/2) ma(1) nolog
        if "`which'" == "sbc" quietly regress gnp96 L.gnp96
    }
    else if inlist("`which'", "us", "var", "fc", "irf", "vec", "bay") {
        sysuse uslifeexp, clear
        quietly tsset year
        if inlist("`which'", "var", "fc", "irf") quietly var D.le_male D.le_female, lags(1/2)
        if "`which'" == "fc" quietly fcast compute f_, step(8)
        if "`which'" == "irf" {
            quietly irf set "w56w_irf", replace
            quietly irf create o1, step(8) replace
        }
        if "`which'" == "vec" quietly vec le_wmale le_wfemale, lags(2)
        if "`which'" == "bay" {
            quietly bayes, rseed(1) mcmcsize(300) burnin(200) saving("w56w_sim", replace): var D.le_male D.le_female, lags(1/1)
            quietly bayesirf set "w56w_bay", replace
            quietly bayesirf create b1, step(6) replace
            quietly bayesfcast compute bf_, step(6)
        }
    }
    else if "`which'" == "xt" {
        sysuse xtline1, clear
    }
    else if inlist("`which'", "st", "stcox") {
        sysuse cancer, clear
        quietly stset studytime, failure(died)
        if "`which'" == "stcox" quietly stcox age i.drug
    }
    else if "`which'" == "stint" {
        sysuse cancer, clear
        generate double ltime = cond(died, max(studytime - 3, .5), studytime)
        generate double rtime = cond(died, studytime, .)
    }
    else if "`which'" == "tab" {
        sysuse auto, clear
    }
    else if "`which'" == "pk" {
        clear
        quietly set obs 12
        generate double time = real(word("0 .5 1 1.5 2 3 4 6 8 12 16 24", _n))
        generate double conc = real(word("0 3.5 5.9 6.8 7 6.2 5.1 3.6 2.4 1.1 .5 .1", _n))
    }
end

* group @ setup @ line.  The group names what the line probes: typed (the
* command as it is used), alone (the word or words and nothing else),
* short (a word a letter shorter), opt (the option a command draws with,
* its shorter spellings, and the line without it), noopt (an option
* that may stop the graph), sub (another subcommand of the first word).
local cases `" "typed@ts@ac D.gnp96" "typed@ts@ac D.gnp96, lags(10) level(90)" "alone@ts@ac" "noopt@ts@ac D.gnp96, generate(z1)" "noopt@ts@ac D.gnp96, nograph" "typed@ts@pac D.gnp96, srv" "alone@ts@pac" "short@ts@pa D.gnp96" "noopt@ts@pac D.gnp96, generate(z1)" "noopt@ts@pac D.gnp96, nograph" "typed@us@xcorr D.le_male D.le_female" "alone@us@xcorr" "short@us@xcor D.le_male D.le_female" "noopt@us@xcorr D.le_male D.le_female, table" "noopt@us@xcorr D.le_male D.le_female, tabl" "noopt@us@xcorr D.le_male D.le_female, tab" "noopt@us@xcorr D.le_male D.le_female, ta" "noopt@us@xcorr D.le_male D.le_female, t" "noopt@us@xcorr D.le_male D.le_female, generate(z1)" "noopt@us@xcorr D.le_male D.le_female, noplot" "typed@ts@pergram D.gnp96" "alone@ts@pergram" "short@ts@pergra D.gnp96" "noopt@ts@pergram D.gnp96, generate(z1)" "noopt@ts@pergram D.gnp96, nograph" "typed@ts@cumsp D.gnp96" "alone@ts@cumsp" "short@ts@cums D.gnp96" "noopt@ts@cumsp D.gnp96, generate(z1)" "typed@ts@wntestb D.gnp96" "alone@ts@wntestb" "short@ts@wntest D.gnp96" "noopt@ts@wntestb D.gnp96, table" "noopt@ts@wntestb D.gnp96, tabl" "noopt@ts@wntestb D.gnp96, tab" "noopt@ts@wntestb D.gnp96, ta" "noopt@ts@wntestb D.gnp96, t" "typed@xt@xtline calories" "typed@xt@xtline calories, overlay" "alone@xt@xtline" "short@xt@xtlin calories" "'
local cases `"`cases' "typed@fc@fcast graph f_D_le_male" "typed@fc@fcast g f_D_le_male f_D_le_female, observed" "alone@fc@fcast graph" "alone@fc@fcast" "short@fc@fcas graph f_D_le_male" "sub@var@fcast compute g_, step(4)" "typed@irf@irf graph oirf" "typed@irf@irf g oirf, impulse(D.le_male)" "alone@irf@irf graph" "alone@irf@irf" "typed@irf@irf cgraph (o1 D.le_male D.le_female oirf)" "typed@irf@irf cg (o1 D.le_male D.le_female oirf)" "short@irf@irf c (o1 D.le_male D.le_female oirf)" "alone@irf@irf cgraph" "typed@irf@irf ograph (o1 D.le_male D.le_female oirf)" "typed@irf@irf og (o1 D.le_male D.le_female oirf)" "short@irf@irf o (o1 D.le_male D.le_female oirf)" "alone@irf@irf ograph" "sub@irf@irf table oirf" "sub@irf@irf describe" "sub@irf@irf ctable (o1 D.le_male D.le_female oirf)" "opt@var@varstable, graph" "opt@var@varstable, grap" "opt@var@varstable, gra" "opt@var@varstable, gr" "opt@var@varstable, g" "opt@var@varstable" "short@var@varstabl, graph" "opt@vec@vecstable, graph" "opt@vec@vecstable, grap" "opt@vec@vecstable, gra" "opt@vec@vecstable, gr" "opt@vec@vecstable, g" "opt@vec@vecstable" "short@vec@vecstabl, graph" "'
local cases `"`cases' "alone@arima@estat aroots" "typed@arima@estat aroots, dlabel" "short@arima@estat aroot" "noopt@arima@estat aroots, nograph" "noopt@arima@estat aroots, nograp" "noopt@arima@estat aroots, nogra" "noopt@arima@estat aroots, nogr" "noopt@arima@estat aroots, nog" "noopt@arima@estat aroots, no" "alone@arima@estat acplot" "typed@arima@estat acplot, lags(10)" "short@arima@estat acplo" "alone@sbc@estat sbcusum" "typed@sbc@estat sbcusum, ols" "short@sbc@estat sbcusu" "noopt@sbc@estat sbcusum, nograph" "typed@bay@bayesfcast graph bf_D_le_male" "typed@bay@bayesfcast g bf_D_le_male" "alone@bay@bayesfcast graph" "typed@bay@bayesirf graph oirf" "typed@bay@bayesirf g oirf" "alone@bay@bayesirf graph" "typed@bay@bayesirf cgraph (b1 D.le_male D.le_female oirf)" "typed@bay@bayesirf cg (b1 D.le_male D.le_female oirf)" "typed@bay@bayesirf ograph (b1 D.le_male D.le_female oirf)" "typed@bay@bayesirf og (b1 D.le_male D.le_female oirf)" "sub@bay@bayesirf table oirf" "'
local cases `"`cases' "alone@st@sts graph" "alone@st@sts" "typed@st@sts graph, by(drug) ci" "typed@st@sts, by(drug)" "typed@st@sts g, by(drug)" "typed@st@sts gr, by(drug)" "typed@st@sts gra, by(drug)" "typed@st@sts grap, by(drug)" "typed@st@sts graph, by(drug) risktable" "typed@st@sts if age > 50" "typed@st@sts in 1/30" "sub@st@sts list" "sub@st@sts list, by(drug)" "sub@st@sts l" "sub@st@sts test drug" "sub@st@sts t drug" "sub@st@sts generate s1 = s" "sub@st@sts gen s1 = s" "opt@st@ltable studytime died, graph" "opt@st@ltable studytime died, grap" "opt@st@ltable studytime died, gra" "opt@st@ltable studytime died, gr" "opt@st@ltable studytime died, g" "opt@st@ltable studytime died" "opt@st@ltable studytime died, by(drug) graph" "opt@st@ltable studytime died, by(drug)" "alone@st@ltable" "short@st@ltabl studytime died, graph" "typed@st@stphplot, by(drug)" "alone@st@stphplot" "short@st@stphplo, by(drug)" "typed@st@stcoxkm, by(drug)" "alone@st@stcoxkm" "short@st@stcoxk, by(drug)" "opt@st@strate drug, graph" "opt@st@strate drug, grap" "opt@st@strate drug, gra" "opt@st@strate drug, gr" "opt@st@strate drug, g" "opt@st@strate drug" "alone@st@strate" "short@st@strat drug, graph" "opt@st@stci, emean graph" "opt@st@stci, emean grap" "opt@st@stci, emean gra" "opt@st@stci, emean gr" "opt@st@stci, emean g" "opt@st@stci, emean" "alone@st@stci" "'
local cases `"`cases' "typed@stcox@stcurve, survival" "typed@stcox@stcurve, hazard" "alone@stcox@stcurve" "short@stcox@stcurv, survival" "short@stcox@stcur, survival" "alone@stcox@estat gofplot" "short@stcox@estat gofplo" "opt@stcox@estat phtest, plot(age)" "opt@stcox@estat phtest, plo(age)" "opt@stcox@estat phtest, pl(age)" "opt@stcox@estat phtest, p(age)" "opt@stcox@estat phtest" "opt@stcox@estat phtest, detail" "opt@stcox@estat pht, plot(age)" "short@stcox@estat ph, plot(age)" "typed@stint@stintphplot, interval(ltime rtime) by(drug)" "alone@stint@stintphplot" "short@stint@stintphplo, interval(ltime rtime) by(drug)" "typed@stint@stintcoxnp, interval(ltime rtime) by(drug)" "alone@stint@stintcoxnp" "short@stint@stintcoxn, interval(ltime rtime) by(drug)" "opt@tab@tabodds foreign rep78, graph" "opt@tab@tabodds foreign rep78, grap" "opt@tab@tabodds foreign rep78, gra" "opt@tab@tabodds foreign rep78, gr" "opt@tab@tabodds foreign rep78, g" "opt@tab@tabodds foreign rep78, ciplot" "opt@tab@tabodds foreign rep78, ciplo" "opt@tab@tabodds foreign rep78, cipl" "opt@tab@tabodds foreign rep78, cip" "opt@tab@tabodds foreign rep78, ci" "opt@tab@tabodds foreign rep78" "alone@tab@tabodds" "short@tab@tabodd foreign rep78, graph" "opt@pk@pkexamine time conc, graph" "opt@pk@pkexamine time conc, grap" "opt@pk@pkexamine time conc, gra" "opt@pk@pkexamine time conc, gr" "opt@pk@pkexamine time conc, g" "opt@pk@pkexamine time conc" "opt@pk@pkexamine time conc, graph log" "alone@pk@pkexamine" "short@pk@pkexamin time conc, graph" "'

tempname fh
file open `fh' using "wp56_command_words_truth.json", write text replace
local commit : env DASH_COMMIT
file write `fh' "{" _n `" "_meta": {"' _n
file write `fh' `"  "born_date": "`c(born_date)'","' _n
file write `fh' `"  "dash_commit": "`commit'","' _n
file write `fh' `"  "extracted": "`c(current_date)' `c(current_time)'","' _n
file write `fh' `"  "note": "graphs: the number of graphs in memory after the line; a line drew when rc is 0 and graphs is 1 or more","' _n
file write `fh' `"  "source": "scripts/extract_wp56_words_truth.do","' _n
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
    if "`setup'" != "`last'" w56w_setup `setup'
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
display "wp56 words: `k' lines measured"
