*! extract_tsst_truth.do
*! Measure, BY PROBING STATA ITSELF, what Stata's time-series, survival and
*! epidemiology graph commands draw and leave behind (WP-56, trials T-56.1,
*! T-56.2, T-56.4, T-56.7 to T-56.11): ac, pac, xcorr, pergram, cumsp,
*! wntestb, xtline, fcast graph, irf graph/cgraph/ograph, the lpirf and
*! Bayesian forms, estat sbcusum, varstable, vecstable, estat aroots, estat
*! acplot, sts graph, ltable, stcurve, stphplot, stcoxkm, stintphplot,
*! stintcoxnp, estat gofplot, estat phtest, tabodds, strate, stci, pkexamine.
*!
*! Each case is one line of Stata run with graphics off.  Per case the log
*! holds, on lines that start with ##: the line, its return code, what it
*! printed, r(), every graph it left (family, panels, the twoway line,
*! titles, and per plot its type, serset, how it is joined and its axes),
*! the sersets' variables and row counts, and the session's state before
*! and after.  Parts, chosen by the environment variable TSST_ONLY (empty =
*! all but B):
*!
*!   S  the cases: each form plain and with each option that adds a layer
*!   B  the slow cases (Bayesian and interval-censored forms); only by name
*!   E  the refusals: data not tsset or stset, panels, gaps, no irf file,
*!      no forecast variables, no estimates, ||
*!   W  the words: each command and second word a letter shorter
*!   I  the irf file
*!   N  Stata's numbers for the comparisons: generate() of the correlogram
*!      and spectral commands, wntestb's r(), sts generate, ltable's table
*!      -> csv files of %21x text under num/
*!   Z  sizes and speed
*!
*! The logs are read by scripts/tsst_truth.py, which writes
*! test/fixtures/tsst_cases_truth.json and tsst_numbers_truth.json.
*! No file is fetched: the data are -sysuse- files and twelve typed rows.
*! No persistent setting is changed.
*!
*! Run from a scratch directory, one part at a time:
*!
*!   printf 'adopath ++ "<repo>"\ndo "<repo>/scripts/extract_tsst_truth.do"\n' > <dir>/run.do
*!   TSST_ONLY=S sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!   <python> <repo>/scripts/tsst_truth.py <dir>
*! ---------------------------------------------------------------------------

version 19
clear all
set more off
set linesize 255

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" {
    capture findfile dash.ado
    if _rc {
        display as error "extract_tsst_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
global MX_REPO `"`repo'"'
global MX_WORK `"`c(pwd)'"'
global TX_ONLY : environment TSST_ONLY
global TX_ONLY = strupper(strtrim("${TX_ONLY}"))
if "${TX_ONLY}" == "" global TX_ONLY SEWINZ
quietly shell git -C "${MX_REPO}" rev-parse HEAD > "${MX_WORK}/git_head.txt"
foreach d in svg ser chk num {
    capture mkdir "${MX_WORK}/`d'"
}
do "${MX_REPO}/scripts/graph_probe_helpers.do"

* tx_data <which>: the data and the model a case starts from.
capture program drop tx_data
program tx_data
    args which
    capture irf set, clear
    capture estimates clear
    capture ereturn clear
    if inlist("`which'", "ts", "gap", "short", "arima", "sbc", "tsraw") {
        sysuse gnp96, clear
        if "`which'" == "gap" drop in 20/22
        if "`which'" == "short" keep in 1/12
        tsset date
        if "`which'" == "tsraw" tsset, clear
        if "`which'" == "arima" arima D.gnp96, ar(1/2) ma(1) nolog
        if "`which'" == "sbc" regress gnp96 L.gnp96
    }
    else if inlist("`which'", "us", "var", "fc", "irf", "vec", "lp") {
        sysuse uslifeexp, clear
        tsset year
        if inlist("`which'", "var", "fc", "irf") var D.le_male D.le_female, lags(1/2)
        if "`which'" == "fc" fcast compute f_, step(8)
        if "`which'" == "irf" {
            irf set "${MX_WORK}/txirf", replace
            irf create o1, step(8) replace
            irf create o2, step(8) order(D.le_female D.le_male) replace
        }
        if "`which'" == "vec" vec le_wmale le_wfemale, lags(2)
        if "`which'" == "lp" {
            lpirf D.le_male D.le_female, lags(1/2) step(6)
            irf set "${MX_WORK}/txlp", replace
            irf create lp1, replace
        }
    }
    else if inlist("`which'", "bay") {
        sysuse uslifeexp, clear
        tsset year
        bayes, rseed(1) mcmcsize(300) burnin(200) saving("${MX_WORK}/txbaysim", replace): var D.le_male D.le_female, lags(1/1)
        bayesirf set "${MX_WORK}/txbay", replace
        bayesirf create b1, step(6) replace
        bayesfcast compute bf_, step(6)
    }
    else if inlist("`which'", "xt") {
        sysuse xtline1, clear
        xtset person day
    }
    else if inlist("`which'", "st", "straw", "cox", "coxs", "weib", "crr", "stw", "stent", "stid") {
        sysuse cancer, clear
        if "`which'" == "crr" {
            generate byte ev = cond(died, 1 + (age > 56), 0)
            stset studytime, failure(ev == 1)
            stcrreg age, compete(ev == 2) nolog
        }
        else if "`which'" == "stw" {
            generate byte w = 1 + mod(_n, 3)
            stset studytime [fweight = w], failure(died)
        }
        else if "`which'" == "stent" {
            generate t0 = cond(mod(_n, 4) == 0, min(3, studytime - 1), 0)
            stset studytime, failure(died) enter(time t0)
        }
        else if "`which'" == "stid" {
            generate long pid = _n
            expand 2 if studytime > 10
            bysort pid: generate double tt = cond(_n == 1 & _N == 2, 10, studytime)
            bysort pid: generate byte dd = cond(_n == 1 & _N == 2, 0, died)
            stset tt, failure(dd) id(pid)
        }
        else if "`which'" == "straw" stset, clear
        else stset studytime, failure(died)
        if "`which'" == "cox" stcox age i.drug, nolog
        if "`which'" == "coxs" stcox age, strata(drug) nolog
        if "`which'" == "weib" streg age i.drug, distribution(weibull) nolog
    }
    else if inlist("`which'", "int", "intreg") {
        sysuse cancer, clear
        generate double ltime = cond(died, max(studytime - 3, .5), studytime)
        generate double rtime = cond(died, studytime, .)
        if "`which'" == "intreg" stintreg age i.drug, interval(ltime rtime) distribution(weibull) nolog
    }
    else if "`which'" == "pk" {
        clear
        set obs 12
        generate double time = real(word("0 .5 1 1.5 2 3 4 6 8 12 16 24", _n))
        generate double conc = real(word("0 3.5 5.9 6.8 7 6.2 5.1 3.6 2.4 1.1 .5 .1", _n))
    }
    else if "`which'" == "auto" {
        sysuse auto, clear
    }
    else if "`which'" == "noest" {
        sysuse gnp96, clear
        tsset date
    }
    else {
        display as error "tx_data: no data named `which'"
        exit 198
    }
end

* tx_case <id> <data> : <line>.  The id's first letter is its part.
capture program drop tx_case
program tx_case
    gettoken id 0 : 0
    gettoken data 0 : 0
    gettoken colon 0 : 0
    if !strpos("${TX_ONLY}", substr("`id'", 1, 1)) exit
    capture graph drop _all
    capture serset clear
    capture quietly tx_data `data'
    if _rc {
        display "##P `id'"
        display "##SETUPRC " _rc
        display "##END"
        exit
    }
    display "##P `id'"
    display `"##L `macval(0)'"'
    display "##D `data'"
    mx_state before
    display "##RUN"
    timer clear 77
    timer on 77
    capture noisily `macval(0)'
    local rc = _rc
    timer off 77
    display "##RC `rc'"
    mx_rdump
    quietly timer list 77
    display "##TIME " r(t77)
    mx_objects `id'
    capture graph dir, memory
    foreach g in `r(list)' {
        capture noisily mx_kinds `g' `g'
    }
    mx_ser `id'
    capture graph drop _all
    mx_state after
    display "##END"
end

capture log close tx
log using "${MX_WORK}/tsst_${TX_ONLY}.log", text replace name(tx)
set graphics off
display "##META " c(current_date) " " c(current_time) " | " c(stata_version) " | " c(born_date)

* ---- S: time series ------------------------------------------------------
tx_case S-ac-plain ts : ac D.gnp96
tx_case S-ac-lags ts : ac D.gnp96, lags(10)
tx_case S-ac-fft ts : ac D.gnp96, fft
tx_case S-ac-level ts : ac D.gnp96, level(90)
tx_case S-ac-generate ts : ac D.gnp96, generate(acv)
tx_case S-ac-nograph ts : ac D.gnp96, generate(acv) nograph
tx_case S-ac-gap ts : ac gnp96 if date != tq(1975q1)
tx_case S-ac-title ts : ac D.gnp96, title("Typed") note("Typed note") ytitle("AC") lcolor(red)
tx_case S-pac-plain ts : pac D.gnp96
tx_case S-pac-lags ts : pac D.gnp96, lags(10)
tx_case S-pac-srv ts : pac D.gnp96, srv
tx_case S-pac-yw ts : pac D.gnp96, yw
tx_case S-pac-generate ts : pac D.gnp96, generate(pacv)
tx_case S-xcorr-plain us : xcorr D.le_male D.le_female
tx_case S-xcorr-lags us : xcorr D.le_male D.le_female, lags(5)
tx_case S-xcorr-table us : xcorr D.le_male D.le_female, table
tx_case S-xcorr-generate us : xcorr D.le_male D.le_female, generate(xcv)
tx_case S-pergram-plain ts : pergram D.gnp96
tx_case S-pergram-generate ts : pergram D.gnp96, generate(pgv)
tx_case S-pergram-nograph ts : pergram D.gnp96, generate(pgv) nograph
tx_case S-cumsp-plain ts : cumsp D.gnp96
tx_case S-cumsp-generate ts : cumsp D.gnp96, generate(csv)
tx_case S-wntestb-plain ts : wntestb D.gnp96
tx_case S-wntestb-level ts : wntestb D.gnp96, level(90)
tx_case S-wntestb-table ts : wntestb D.gnp96, table
tx_case S-xtline-plain xt : xtline calories
tx_case S-xtline-overlay xt : xtline calories, overlay
tx_case S-xtline-it xt : xtline calories, i(person) t(day)
tx_case S-xtline-two us : xtline le_male le_female
tx_case S-fcast-plain fc : fcast graph f_D_le_male f_D_le_female
tx_case S-fcast-one fc : fcast graph f_D_le_male
tx_case S-fcast-noci fc : fcast graph f_D_le_male f_D_le_female, noci
tx_case S-fcast-observed fc : fcast graph f_D_le_male f_D_le_female, observed
tx_case S-fcast-differenced fc : fcast graph f_D_le_male, differenced
tx_case S-irf-graph-oirf irf : irf graph oirf
tx_case S-irf-graph-irf irf : irf graph irf, irf(o1) impulse(D.le_male) response(D.le_female)
tx_case S-irf-graph-two irf : irf graph irf oirf, irf(o1) impulse(D.le_male) response(D.le_female)
tx_case S-irf-graph-noci irf : irf graph oirf, irf(o1) noci
tx_case S-irf-graph-fevd irf : irf graph fevd, irf(o1)
tx_case S-irf-graph-step irf : irf graph oirf, irf(o1) lstep(2) ustep(6)
tx_case S-irf-graph-individual irf : irf graph oirf, irf(o1) individual
tx_case S-irf-graph-byopts irf : irf graph oirf, irf(o1) byopts(title("Typed") yrescale)
tx_case S-irf-cgraph irf : irf cgraph (o1 D.le_male D.le_female oirf) (o2 D.le_male D.le_female oirf)
tx_case S-irf-cgraph-three irf : irf cgraph (o1 D.le_male D.le_female oirf) (o1 D.le_female D.le_male irf) (o2 D.le_male D.le_male fevd, noci)
tx_case S-irf-ograph irf : irf ograph (o1 D.le_male D.le_female oirf) (o2 D.le_male D.le_female oirf)
tx_case S-irf-ograph-ci irf : irf ograph (o1 D.le_male D.le_female oirf, ci) (o2 D.le_male D.le_female irf)
tx_case S-lpirf-graph lp : irf graph irf
tx_case S-lpirf-graph-one lp : irf graph irf, impulse(D.le_male) response(D.le_female)
tx_case S-sbcusum-plain sbc : estat sbcusum
tx_case S-sbcusum-ols sbc : estat sbcusum, ols
tx_case S-sbcusum-generate sbc : estat sbcusum, generate(cus)
tx_case S-sbcusum-nograph sbc : estat sbcusum, nograph
tx_case S-varstable-graph var : varstable, graph
tx_case S-varstable-plain var : varstable
tx_case S-varstable-dlabel var : varstable, graph dlabel
tx_case S-varstable-modlabel var : varstable, graph modlabel
tx_case S-vecstable-graph vec : vecstable, graph
tx_case S-vecstable-plain vec : vecstable
tx_case S-aroots-plain arima : estat aroots
tx_case S-aroots-nograph arima : estat aroots, nograph
tx_case S-aroots-dlabel arima : estat aroots, dlabel
tx_case S-acplot-plain arima : estat acplot
tx_case S-acplot-lags arima : estat acplot, lags(10)
tx_case S-acplot-covariance arima : estat acplot, covariance

* ---- S: survival ---------------------------------------------------------
tx_case S-sts-plain st : sts graph
tx_case S-sts-alone st : sts
tx_case S-sts-alone-by st : sts, by(drug)
tx_case S-sts-by st : sts graph, by(drug)
tx_case S-sts-failure st : sts graph, failure
tx_case S-sts-cumhaz st : sts graph, cumhaz
tx_case S-sts-cumhaz-by-ci st : sts graph, cumhaz by(drug) ci
tx_case S-sts-hazard st : sts graph, hazard
tx_case S-sts-hazard-by st : sts graph, hazard by(drug)
tx_case S-sts-hazard-ci st : sts graph, hazard ci
tx_case S-sts-hazard-kernel st : sts graph, hazard kernel(gaussian) width(4)
tx_case S-sts-hazard-noboundary st : sts graph, hazard noboundary
tx_case S-sts-ci st : sts graph, ci
tx_case S-sts-by-ci st : sts graph, by(drug) ci
tx_case S-sts-ci-recast st : sts graph, by(drug) ci ciopts(recast(rline))
tx_case S-sts-level st : sts graph, ci level(90)
tx_case S-sts-risktable st : sts graph, risktable
tx_case S-sts-by-risktable st : sts graph, by(drug) risktable
tx_case S-sts-risktable-times st : sts graph, by(drug) risktable(0(5)40)
tx_case S-sts-risktable-opts st : sts graph, by(drug) risktable(, order(1 "Placebo" 2 "Other" 3 "NA") title("At risk") failevents)
tx_case S-sts-risktable-rows st : sts graph, by(drug) risktable(, color(red) rowtitle("Row", justification(left)) size(small))
tx_case S-sts-by-ci-risktable st : sts graph, by(drug) ci risktable
tx_case S-sts-atrisk st : sts graph, atrisk
tx_case S-sts-by-atrisk st : sts graph, by(drug) atrisk
tx_case S-sts-censored-single st : sts graph, censored(single)
tx_case S-sts-censored-number st : sts graph, censored(number)
tx_case S-sts-censored-multiple st : sts graph, by(drug) censored(multiple)
tx_case S-sts-lost st : sts graph, lost
tx_case S-sts-enter stent : sts graph, enter
tx_case S-sts-per st : sts graph, cumhaz per(100)
tx_case S-sts-tmax st : sts graph, tmax(30)
tx_case S-sts-tmin st : sts graph, tmin(5)
tx_case S-sts-noorigin st : sts graph, noorigin
tx_case S-sts-strata-adjust st : sts graph, strata(drug) adjustfor(age)
tx_case S-sts-by-adjust st : sts graph, by(drug) adjustfor(age)
tx_case S-sts-separate st : sts graph, by(drug) separate
tx_case S-sts-plotopts st : sts graph, by(drug) plot1opts(lcolor(red)) plot2opts(lpattern(dash))
tx_case S-sts-atriskopts st : sts graph, atrisk atriskopts(mlabcolor(red))
tx_case S-sts-yline st : sts graph, by(drug) yline(.5) title("Typed") legend(off)
tx_case S-sts-weights stw : sts graph, by(drug)
tx_case S-sts-id stid : sts graph, by(drug)
tx_case S-sts-if st : sts graph if age > 50, by(drug)
tx_case S-ltable-graph st : ltable studytime died, graph
tx_case S-ltable-plain st : ltable studytime died
tx_case S-ltable-failure st : ltable studytime died, graph failure
tx_case S-ltable-hazard st : ltable studytime died, graph hazard
tx_case S-ltable-by st : ltable studytime died, graph by(drug)
tx_case S-ltable-overlay st : ltable studytime died, graph by(drug) overlay
tx_case S-ltable-ci st : ltable studytime died, graph ci
tx_case S-ltable-intervals st : ltable studytime died, graph intervals(5)
tx_case S-ltable-noconf st : ltable studytime died, graph noconf
tx_case S-stcurve-survival cox : stcurve, survival
tx_case S-stcurve-hazard cox : stcurve, hazard
tx_case S-stcurve-cumhaz cox : stcurve, cumhaz
tx_case S-stcurve-at cox : stcurve, survival at1(drug = 1) at2(drug = 2) at3(drug = 3)
tx_case S-stcurve-at-one cox : stcurve, survival at(age = 50)
tx_case S-stcurve-kernel cox : stcurve, hazard kernel(gaussian) width(4)
tx_case S-stcurve-range cox : stcurve, survival range(0 30)
tx_case S-stcurve-outfile cox : stcurve, survival outfile("${MX_WORK}/txcurve", replace)
tx_case S-stcurve-weib weib : stcurve, survival
tx_case S-stcurve-weib-hazard weib : stcurve, hazard at1(drug = 1) at2(drug = 3)
tx_case S-stcurve-strata coxs : stcurve, survival
tx_case S-stcurve-cif crr : stcurve, cif
tx_case S-stphplot-by st : stphplot, by(drug)
tx_case S-stphplot-adjust st : stphplot, by(drug) adjust(age)
tx_case S-stphplot-strata st : stphplot, strata(drug) adjust(age)
tx_case S-stphplot-zero st : stphplot, by(drug) adjust(age) zero
tx_case S-stphplot-nolntime st : stphplot, by(drug) nolntime
tx_case S-stphplot-nonegative st : stphplot, by(drug) nonegative
tx_case S-stcoxkm-by st : stcoxkm, by(drug)
tx_case S-stcoxkm-separate st : stcoxkm, by(drug) separate
tx_case S-stcoxkm-ties st : stcoxkm, by(drug) ties(efron)
tx_case S-gofplot-weib weib : estat gofplot
tx_case S-gofplot-outfile weib : estat gofplot, outfile("${MX_WORK}/txgof", replace)
tx_case S-phtest-plot cox : estat phtest, plot(age)
tx_case S-phtest-plain cox : estat phtest
tx_case S-phtest-plot-opts cox : estat phtest, plot(age) bwidth(.6) yline(0)

* ---- S: epidemiology -----------------------------------------------------
tx_case S-tabodds-graph auto : tabodds foreign rep78, graph
tx_case S-tabodds-ciplot auto : tabodds foreign rep78, ciplot
tx_case S-tabodds-plain auto : tabodds foreign rep78
tx_case S-tabodds-or auto : tabodds foreign rep78, or graph
tx_case S-strate-graph st : strate drug, graph
tx_case S-strate-plain st : strate drug
tx_case S-strate-per st : strate drug, graph per(100)
tx_case S-strate-two st : strate drug died, graph
tx_case S-stci-graph st : stci, graph
tx_case S-stci-by-graph st : stci, by(drug) graph
tx_case S-stci-plain st : stci, by(drug)
tx_case S-stci-rmean-graph st : stci, rmean graph
tx_case S-stci-emean-graph st : stci, emean graph
tx_case S-pkexamine-plain pk : pkexamine time conc
tx_case S-pkexamine-graph pk : pkexamine time conc, graph
tx_case S-pkexamine-line pk : pkexamine time conc, graph line
tx_case S-pkexamine-log pk : pkexamine time conc, graph log
tx_case S-pkexamine-fit pk : pkexamine time conc, graph fit(4)

* ---- B: the slow cases ---------------------------------------------------
tx_case B-stintphplot-by int : stintphplot, interval(ltime rtime) by(drug)
tx_case B-stintphplot-adjust int : stintphplot, interval(ltime rtime) by(drug) adjustfor(age)
tx_case B-stintcoxnp-by int : stintcoxnp, interval(ltime rtime) by(drug)
tx_case B-gofplot-intreg intreg : estat gofplot
tx_case B-bayesirf-graph bay : bayesirf graph irf
tx_case B-bayesirf-cgraph bay : bayesirf cgraph (b1 D.le_male D.le_female irf) (b1 D.le_female D.le_male irf)
tx_case B-bayesirf-ograph bay : bayesirf ograph (b1 D.le_male D.le_female irf) (b1 D.le_female D.le_male irf)
tx_case B-bayesfcast-graph bay : bayesfcast graph bf_D_le_male bf_D_le_female
tx_case B-bayesvarstable bay : bayesvarstable

* ---- E: the refusals -----------------------------------------------------
foreach c in "ac gnp96" "pac gnp96" "pergram gnp96" "cumsp gnp96" "wntestb gnp96" "xcorr gnp96 date" "xtline gnp96" {
    local w : word 1 of `c'
    tx_case E-`w'-notsset tsraw : `c'
}
foreach c in "ac calories" "pac calories" "pergram calories" "cumsp calories" "wntestb calories" "xcorr calories day" {
    local w : word 1 of `c'
    tx_case E-`w'-panel xt : `c'
}
foreach c in "ac gnp96" "pac gnp96" "pergram gnp96" "cumsp gnp96" "wntestb gnp96" "xcorr gnp96 date" {
    local w : word 1 of `c'
    tx_case E-`w'-gap gap : `c'
    tx_case E-`w'-short short : `c'
    tx_case E-`w'-if ts : `c' if date > tq(1990q1)
    tx_case E-`w'-bars ts : `c' || line gnp96 date
}
tx_case E-ac-weight ts : ac gnp96 [fweight = 2]
tx_case E-ac-by ts : ac gnp96, by(date)
tx_case E-ac-two ts : ac gnp96 date
tx_case E-ac-lags-big ts : ac gnp96, lags(500)
tx_case E-ac-string ts : ac nosuchvar
tx_case E-ac-addplot ts : ac D.gnp96, addplot(line gnp96 date)
tx_case E-fcast-novars var : fcast graph f_D_le_male
tx_case E-fcast-noest us : fcast graph le_male
tx_case E-irf-noactive var : irf graph oirf
tx_case E-irf-noname irf : irf graph oirf, irf(nosuch)
tx_case E-irf-nostat irf : irf graph
tx_case E-irf-badstat irf : irf graph nosuch
tx_case E-irf-cgraph-none irf : irf cgraph
tx_case E-irf-ograph-bad irf : irf ograph (nosuch D.le_male D.le_female oirf)
tx_case E-irf-by irf : irf graph oirf, by(year)
tx_case E-irf-if irf : irf graph oirf if step < 4
tx_case E-sbcusum-noest noest : estat sbcusum
tx_case E-varstable-noest noest : varstable, graph
tx_case E-vecstable-noest noest : vecstable, graph
tx_case E-vecstable-var var : vecstable, graph
tx_case E-varstable-vec vec : varstable, graph
tx_case E-aroots-noest noest : estat aroots
tx_case E-aroots-regress sbc : estat aroots
tx_case E-acplot-noest noest : estat acplot
tx_case E-acplot-regress sbc : estat acplot
foreach c in "sts graph" "sts" "stphplot, by(drug)" "stcoxkm, by(drug)" "strate drug, graph" "stci, emean graph" "ltable studytime died, graph" "stcurve, survival" {
    local w : word 1 of `c'
    local w = subinstr("`w'", ",", "", .)
    tx_case E-`w'-notstset straw : `c'
}
tx_case E-sts-bars st : sts graph || line age studytime
tx_case E-sts-varlist st : sts graph age
tx_case E-sts-weight st : sts graph [fweight = age]
tx_case E-sts-in st : sts graph in 1/20
tx_case E-sts-by-strata st : sts graph, by(drug) strata(drug)
tx_case E-sts-adjust-alone st : sts graph, adjustfor(age)
tx_case E-sts-hazard-risktable st : sts graph, hazard risktable
tx_case E-sts-hazard-atrisk st : sts graph, hazard atrisk
tx_case E-sts-ci-separate st : sts graph, by(drug) ci separate
tx_case E-sts-bad-option st : sts graph, nosuchoption
tx_case E-sts-by-many st : sts graph, by(age)
tx_case E-sts-addplot st : sts graph, addplot(scatter died studytime)
tx_case E-ltable-nofail st : ltable studytime, graph
tx_case E-ltable-bars st : ltable studytime died, graph || line age studytime
tx_case E-ltable-overlay-alone st : ltable studytime died, graph overlay
tx_case E-stcurve-noest st : stcurve, survival
tx_case E-stcurve-nostat cox : stcurve
tx_case E-stcurve-regress sbc : stcurve, survival
tx_case E-stphplot-none st : stphplot
tx_case E-stcoxkm-none st : stcoxkm
tx_case E-gofplot-noest st : estat gofplot
tx_case E-gofplot-cox cox : estat gofplot
tx_case E-phtest-noest st : estat phtest, plot(age)
tx_case E-phtest-weib weib : estat phtest, plot(age)
tx_case E-phtest-badvar cox : estat phtest, plot(nosuch)
tx_case E-tabodds-one auto : tabodds foreign, graph
tx_case E-tabodds-both auto : tabodds foreign rep78, graph ciplot
tx_case E-tabodds-bars auto : tabodds foreign rep78, graph || line price mpg
tx_case E-strate-none st : strate, graph
tx_case E-pkexamine-one pk : pkexamine time, graph
tx_case E-pkexamine-bars pk : pkexamine time conc, graph || line conc time
tx_case E-xtline-many xt : xtline calories, byopts(rows(1))
tx_case E-xtline-overlay-by xt : xtline calories, overlay by(person)

* ---- W: the words --------------------------------------------------------
tx_case W-a ts : a D.gnp96
tx_case W-pa ts : pa D.gnp96
tx_case W-xcor us : xcor D.le_male D.le_female
tx_case W-pergra ts : pergra D.gnp96
tx_case W-cums ts : cums D.gnp96
tx_case W-wntest ts : wntest D.gnp96
tx_case W-xtlin xt : xtlin calories
tx_case W-fcast-gr fc : fcast gr f_D_le_male
tx_case W-fcast-g fc : fcast g f_D_le_male
tx_case W-fcas-graph fc : fcas graph f_D_le_male
tx_case W-irf-grap irf : irf grap oirf
tx_case W-irf-gr irf : irf gr oirf
tx_case W-irf-g irf : irf g oirf
tx_case W-irf-cgr irf : irf cgr (o1 D.le_male D.le_female oirf)
tx_case W-irf-cg irf : irf cg (o1 D.le_male D.le_female oirf)
tx_case W-irf-ogr irf : irf ogr (o1 D.le_male D.le_female oirf)
tx_case W-irf-og irf : irf og (o1 D.le_male D.le_female oirf)
tx_case W-ir-graph irf : ir graph oirf
tx_case W-estat-sbcusu sbc : estat sbcusu
tx_case W-estat-sbcus sbc : estat sbcus
tx_case W-estat-sbc sbc : estat sbc
tx_case W-estat-aroot arima : estat aroot
tx_case W-estat-aro arima : estat aro
tx_case W-estat-acplo arima : estat acplo
tx_case W-estat-acp arima : estat acp
tx_case W-estat-gofplo weib : estat gofplo
tx_case W-estat-gof weib : estat gof
tx_case W-estat-phtes cox : estat phtes, plot(age)
tx_case W-estat-pht cox : estat pht, plot(age)
tx_case W-estat-phtest-pl cox : estat phtest, pl(age)
tx_case W-varstabl var : varstabl, graph
tx_case W-varstable-gr var : varstable, gr
tx_case W-varstable-g var : varstable, g
tx_case W-vecstabl vec : vecstabl, graph
tx_case W-vecstable-gr vec : vecstable, gr
tx_case W-sts-grap st : sts grap
tx_case W-sts-gr st : sts gr
tx_case W-sts-g st : sts g
tx_case W-st-graph st : st graph
tx_case W-sts-graph-risk st : sts graph, risk
tx_case W-sts-graph-riskt st : sts graph, riskt
tx_case W-sts-graph-f st : sts graph, f
tx_case W-sts-graph-fa st : sts graph, fa
tx_case W-sts-graph-cumh st : sts graph, cumh
tx_case W-sts-graph-cum st : sts graph, cum
tx_case W-sts-graph-ha st : sts graph, ha
tx_case W-sts-graph-h st : sts graph, h
tx_case W-sts-graph-surv st : sts graph, surv
tx_case W-sts-graph-s st : sts graph, s
tx_case W-sts-graph-atr st : sts graph, atr
tx_case W-sts-graph-cen st : sts graph, cen(single)
tx_case W-sts-graph-l st : sts graph, l
tx_case W-sts-graph-lo st : sts graph, lo
tx_case W-sts-graph-e stent : sts graph, e
tx_case W-sts-graph-en stent : sts graph, en
tx_case W-sts-graph-adj st : sts graph, by(drug) adj(age)
tx_case W-sts-graph-ad st : sts graph, by(drug) ad(age)
tx_case W-sts-graph-sep st : sts graph, by(drug) sep
tx_case W-sts-graph-noor st : sts graph, noor
tx_case W-sts-graph-tma st : sts graph, tma(30)
tx_case W-ltabl st : ltabl studytime died, graph
tx_case W-ltable-gr st : ltable studytime died, gr
tx_case W-ltable-g st : ltable studytime died, g
tx_case W-stcurv cox : stcurv, survival
tx_case W-stcurve-sur cox : stcurve, sur
tx_case W-stcurve-s cox : stcurve, s
tx_case W-stcurve-haz cox : stcurve, haz
tx_case W-stcurve-h cox : stcurve, h
tx_case W-stcurve-cum cox : stcurve, cum
tx_case W-stphplo st : stphplo, by(drug)
tx_case W-stcoxk st : stcoxk, by(drug)
tx_case W-tabodd auto : tabodd foreign rep78, graph
tx_case W-tabodds-gr auto : tabodds foreign rep78, gr
tx_case W-tabodds-cip auto : tabodds foreign rep78, cip
tx_case W-strat st : strat drug, graph
tx_case W-strate-gr st : strate drug, gr
tx_case W-stc st : stc, graph
tx_case W-stci-g st : stci, g
tx_case W-pkexamin pk : pkexamin time conc, graph
tx_case W-pkexamine-gr pk : pkexamine time conc, gr

* ---- I: the irf file -----------------------------------------------------
tx_case I-irf-describe irf : describe using "${MX_WORK}/txirf.irf"
tx_case I-irf-char irf : irf describe
tx_case I-irf-table irf : irf table oirf, irf(o1) impulse(D.le_male) response(D.le_female)
if strpos("${TX_ONLY}", "I") {
    tx_data irf
    preserve
    use "${MX_WORK}/txirf.irf", clear
    display "##P I-irf-data"
    display "##RUN"
    describe
    char list
    list irfname impulse response step irf oirf stdirf stdoirf fevd in 1/12, noobs
    tabulate impulse response
    export delimited using "${MX_WORK}/num/irf_file.csv", replace
    display "##RC 0"
    display "##END"
    restore
}

* ---- N: Stata's numbers --------------------------------------------------
capture program drop tx_num
program tx_num
    * tx_num <name> <variables>: the variables as %21x text.
    gettoken nm 0 : 0
    preserve
    capture keep `0'
    foreach v of varlist _all {
        capture confirm numeric variable `v'
        if !_rc format `v' %21x
    }
    quietly export delimited using "${MX_WORK}/num/`nm'.csv", replace datafmt
    restore
    display "##NUM `nm'"
end
if strpos("${TX_ONLY}", "N") {
    foreach d in ts gap short {
        tx_data `d'
        local y D.gnp96
        if "`d'" != "ts" local y gnp96
        generate double y = `y'
        capture noisily ac `y', generate(ac_v)
        capture noisily ac `y', generate(ac_fft) fft
        capture noisily pac `y', generate(pac_v)
        capture noisily pac `y', generate(pac_yw) yw
        capture noisily pergram `y', generate(pg_v)
        capture noisily cumsp `y', generate(cs_v)
        capture noisily wntestb `y'
        display "##NR ts_`d' wntestb stat " %21x r(stat) " p " %21x r(p)
        capture noisily corrgram `y'
        capture matrix A = r(AC)
        capture matrix P = r(PAC)
        capture matrix Q = r(Q)
        capture mata: mx_mat("A")
        capture mata: mx_mat("P")
        capture mata: mx_mat("Q")
        tx_num ts_`d' date gnp96 y ac_v ac_fft pac_v pac_yw pg_v cs_v
        mx_ser N-ts-`d'
    }
    tx_data us
    generate double y1 = D.le_male
    generate double y2 = D.le_female
    xcorr D.le_male D.le_female, generate(xc_v)
    xcorr D.le_male D.le_female, generate(xc_5) lags(5)
    tx_num xcorr year y1 y2 xc_v xc_5
    foreach d in st stw stent stid {
        tx_data `d'
        sts generate s = s se_s = se(s) lb_s = lb(s) ub_s = ub(s) f = f na = na se_na = se(na) lb_na = lb(na) ub_na = ub(na) h = h n = n d = d
        sts generate sb = s se_sb = se(s) lb_sb = lb(s) ub_sb = ub(s) nab = na se_nab = se(na) lb_nab = lb(na) ub_nab = ub(na) nb = n db = d, by(drug)
        capture noisily sts generate s90 = s lb90 = lb(s) ub90 = ub(s), level(90)
        capture noisily sts generate sadj = s, by(drug) adjustfor(age)
        capture noisily sts generate sstr = s, strata(drug) adjustfor(age)
        capture noisily tx_num sts_`d' _t0 _t _d _st drug age *wt* pid w s se_s lb_s ub_s f na se_na lb_na ub_na h n d sb se_sb lb_sb ub_sb nab se_nab lb_nab ub_nab nb db s90 lb90 ub90 sadj sstr
        capture noisily tx_num sts_`d' _all
        sts list
        sts list, by(drug)
    }
    * The smoothed hazard, and the bands of the cumulative hazard and
    * the failure function: the plotted values.
    tx_data st
    foreach o in "hazard" "hazard ci" "hazard kernel(gaussian) width(4)" "hazard noboundary" "hazard by(drug)" "hazard kernel(biweight)" "hazard width(2)" "cumhaz ci" "failure ci" "ci" {
        capture graph drop _all
        capture serset clear
        local t = strtoname("`o'")
        capture noisily sts graph, `o'
        display `"##NG `t' `.Graph.command'"'
        mx_ser N-hz-`t'
    }
    tx_data st
    ltable studytime died, saving("${MX_WORK}/num/ltable_all", replace)
    ltable studytime died, by(drug) saving("${MX_WORK}/num/ltable_by", replace)
    ltable studytime died, intervals(5) hazard
    ltable studytime died, intervals(5) saving("${MX_WORK}/num/ltable_i5", replace)
    foreach f in ltable_all ltable_by ltable_i5 {
        preserve
        use "${MX_WORK}/num/`f'", clear
        describe
        tx_num `f' _all
        restore
    }
}

* ---- Z: sizes and speed --------------------------------------------------
if strpos("${TX_ONLY}", "Z") {
    sysuse cancer, clear
    expand 2084
    keep in 1/100000
    set seed 56
    generate byte g = 1 + floor(20 * runiform())
    replace studytime = studytime + runiform()
    stset studytime, failure(died)
    foreach o in "" "by(g)" "by(g) ci" "by(g) risktable" "hazard" {
        capture graph drop _all
        capture serset clear
        timer clear 78
        timer on 78
        capture noisily sts graph, `o'
        local rc = _rc
        timer off 78
        quietly timer list 78
        local secs = r(t78)
        local n 0
        forvalues k = 0/200 {
            capture serset set `k'
            if !_rc {
                serset
                local n = `n' + r(N)
            }
        }
        display "##Z sts100000 | `o' | rc `rc' | `secs' s | serset rows `n'"
    }
    clear
    set obs 50000
    set seed 56
    generate long t = _n
    generate double y = rnormal()
    replace y = y + .5 * y[_n - 1] in 2/l
    tsset t
    foreach c in "ac y" "pac y" "pergram y" "cumsp y" "wntestb y" {
        capture graph drop _all
        timer clear 78
        timer on 78
        capture noisily `c'
        local rc = _rc
        timer off 78
        quietly timer list 78
        display "##Z ts50000 | `c' | rc `rc' | " r(t78) " s"
    }
    clear
    set obs 200
    generate int id = _n
    expand 100
    bysort id: generate int t = _n
    generate double y = rnormal()
    xtset id t
    foreach c in "xtline y" "xtline y, overlay" {
        capture graph drop _all
        timer clear 78
        timer on 78
        capture noisily `c'
        local rc = _rc
        timer off 78
        quietly timer list 78
        display "##Z xt200 | `c' | rc `rc' | " r(t78) " s"
    }
}

set graphics on
display "##DONE"
log close tx
