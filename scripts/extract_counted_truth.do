*! extract_counted_truth.do -- the graphs dash stores for the commands
*! whose plots the page counts again under a filter (WP-56 56-07, D124):
*! sts graph, ac, pac and xcorr (WP-56 56-07, D124), the control charts,
*! serrbar and cusum (WP-57 57-08, D132).  Each case is one dash command; what is
*! kept is the graph's own JSON (Stata's points beside the page
*! function's keys) and the data it was drawn from.
*!
*! Run from the repository's root, through the console binary only:
*!     arch -arm64 /usr/local/bin/stata-mp -b do scripts/extract_counted_truth.do <work folder>
*! then  python3 scripts/counted_truth.py <work folder>
*! which writes test/fixtures/cmd_counted_truth.json.
*! Data: sysuse cancer, gnp96, uslifeexp, auto and typed rows; nothing
*! fetched.  No persistent
*! setting is changed.
version 19
args work
clear all
set linesize 255
adopath ++ "`c(pwd)'"
global dash_nobrowser 1
global CT_WORK "`work'"
capture mkdir "`work'"

capture program drop ct_data
program define ct_data
    * ct_data <which>: one of the data sets, as its cases read it.
    args which
    if inlist("`which'", "st", "stw", "stent", "stid") {
        sysuse cancer, clear
        if "`which'" == "st" stset studytime, failure(died)
        if "`which'" == "stw" {
            generate byte w = 1 + mod(_n, 3)
            stset studytime [fweight = w], failure(died)
        }
        if "`which'" == "stent" {
            generate t0 = cond(mod(_n, 4) == 0, min(3, studytime - 1), 0)
            stset studytime, failure(died) enter(time t0)
        }
        if "`which'" == "stid" {
            generate long pid = _n
            expand 2 if studytime > 10
            bysort pid: generate double tt = cond(_n == 1 & _N == 2, 10, studytime)
            bysort pid: generate byte dd = cond(_n == 1 & _N == 2, 0, died)
            stset tt, failure(dd) id(pid)
        }
    }
    if "`which'" == "ts" sysuse gnp96, clear
    if "`which'" == "us" {
        sysuse uslifeexp, clear
        tsset year
    }
    if inlist("`which'", "qc", "qck") {
        * twenty inspection units: defects a unit, rejects of a sample
        clear
        set obs 20
        generate int unit = _n
        generate int defects = real(word("4 7 3 5 9 2 6 4 8 5 3 12 6 4 5 7 2 6 5 4", _n))
        generate int rejects = real(word("6 9 4 7 12 5 8 6 10 7 5 16 8 6 7 9 4 8 7 6", _n))
        generate int ssize = 100
        generate int ssize2 = 80 + 10 * mod(_n, 4)
        generate int passed = ssize - rejects
        if "`which'" == "qck" keep if unit >= 9
    }
    if "`which'" == "qcx" {
        * twenty samples of five measurements
        clear
        set obs 20
        set seed 57
        forvalues j = 1/5 {
            generate double x`j' = round(rnormal(10, 1), .01)
        }
        generate int sample = _n
    }
    if "`which'" == "serr" {
        sysuse auto, clear
        collapse (mean) m = mpg (semean) s = mpg, by(rep78)
        drop if missing(rep78)
    }
    if "`which'" == "auto" {
        sysuse auto, clear
        generate byte heavy = weight > 3000
    }
    preserve
    quietly ds, has(type numeric)
    foreach v in `r(varlist)' {
        format `v' %21.17g
    }
    quietly export delimited using "${CT_WORK}/data_`which'.csv", replace datafmt nolabel
    restore
end

capture program drop ct_case
program define ct_case
    * ct_case <id> <data> : <command>  -- dash's graph of the command.
    gettoken id 0 : 0
    gettoken which 0 : 0
    gettoken colon 0 : 0, parse(":")
    if "$CT_DATA" != "`which'" {
        ct_data `which'
        global CT_DATA `which'
    }
    local sep = cond(strpos(`"`0'"', ","), "", ",")
    capture noisily dash `0'`sep' name(ct_`id')
    display "##CASE `id' `which' rc " _rc
    if _rc exit
    mata: ct_put("`id'", "`which'", st_local("0"))
end

mata:
void ct_put(string scalar id, string scalar which, string scalar cmd)
{
    real scalar fh

    fh = fopen(st_global("CT_WORK") + "/case_" + id + ".txt", "w")
    fput(fh, which)
    fput(fh, strtrim(cmd))
    fput(fh, st_global("dash_json_ct_" + id))
    fclose(fh)
}
end

* --- sts graph: counted
ct_case plain st : sts graph
ct_case by_ci_risk st : sts graph, by(drug) ci risktable
ct_case if_by_ci_risk st : sts graph if age > 50, by(drug) ci risktable
ct_case ci_atrisk st : sts graph, ci atrisk
ct_case if_ci_atrisk st : sts graph if age > 50, ci atrisk
ct_case in_ci st : sts graph in 5/40, ci
ct_case fail_ci_atrisk st : sts graph, failure ci atrisk
ct_case na_by_ci_90 st : sts graph, cumhaz by(drug) ci level(90)
ct_case tmax_noorigin st : sts graph, tmax(30) noorigin
ct_case tmin st : sts graph, tmin(5) ci
ct_case by_atrisk st : sts graph, by(drug) atrisk
ct_case risk_fail st : sts graph, by(drug) risktable(0(5)40, failevents)
ct_case w_by_ci_atrisk stw : sts graph, by(drug) ci atrisk
ct_case w_risk stw : sts graph, by(drug) risktable
ct_case ent_by_risk stent : sts graph, by(drug) ci risktable
ct_case id_ci stid : sts graph, ci atrisk
* --- sts graph: kept (D131 and the forms the page has no rule for)
ct_case hazard_ci st : sts graph, hazard ci
ct_case adjust st : sts graph, by(drug) adjustfor(age)
ct_case lost st : sts graph, lost
* --- ac, pac, xcorr: counted
ct_case ac ts : ac D.gnp96
ct_case ac_level ts : ac gnp96, lags(10) level(90)
ct_case ac_if ts : ac D.gnp96 if date > tq(1975q1)
ct_case ac_gaps ts : ac D.gnp96 if mod(date, 7) != 0,
ct_case pac_srv ts : pac D.gnp96, srv
ct_case pac_srv_if ts : pac D.gnp96 if date > tq(1975q1), srv
ct_case pac_gaps ts : pac D.gnp96 if mod(date, 7) != 0, lags(10) srv
ct_case pac_yw ts : pac D.gnp96, yw
ct_case xcorr us : xcorr D.le_male D.le_female
ct_case xcorr_if us : xcorr D.le_male D.le_female if year > 1950
ct_case xcorr_gaps us : xcorr le_male le_female if mod(year, 7) != 0, lags(6)
* --- the control charts, serrbar and cusum (WP-57 57-08, D132): counted
ct_case cchart qc : cchart defects unit
ct_case cchart_k qck : cchart defects unit
ct_case pchart qc : pchart rejects unit ssize
ct_case pchart_k qck : pchart rejects unit ssize
ct_case pchart_var qc : pchart rejects unit ssize2
ct_case pchart_var_k qck : pchart rejects unit ssize2
ct_case pchart_stab qc : pchart rejects unit ssize2, stabilized
ct_case pchart_stab_k qck : pchart rejects unit ssize2, stabilized
ct_case pchart_high qc : pchart passed unit ssize
ct_case rchart qcx : rchart x1-x5
ct_case rchart_if qcx : rchart x1-x5 if sample >= 9
ct_case rchart_std qcx : rchart x1-x5, std(1)
ct_case rchart_three qcx : rchart x2-x4, connect(l)
ct_case xchart qcx : xchart x1-x5
ct_case xchart_if qcx : xchart x1-x5 if sample >= 9
ct_case xchart_mean_std qcx : xchart x1-x5, mean(10) std(1)
ct_case xchart_mean qcx : xchart x1-x5, mean(10)
ct_case xchart_std qcx : xchart x1-x5, std(1)
ct_case xchart_limits qcx : xchart x1-x5, lower(9) upper(11)
ct_case shewhart qcx : shewhart x1-x5
ct_case shewhart_if qcx : shewhart x1-x5 if sample >= 9
ct_case shewhart_mean_std qcx : shewhart x1-x5, mean(10) std(1)
ct_case serrbar serr : serrbar m s rep78
ct_case serrbar_if serr : serrbar m s rep78 if rep78 >= 3
ct_case serrbar_scale serr : serrbar m s rep78, scale(2) mvopts(mcolor(red))
ct_case cusum auto : cusum heavy price
ct_case cusum_if auto : cusum heavy price if mpg >= 20
ct_case cusum_yfit auto : cusum heavy price, yfit(foreign)
ct_case cusum_ties auto : cusum foreign weight
* --- kept: Stata's pac, yw reads every row whatever if says
ct_case pac_yw_if ts : pac D.gnp96 if date > tq(1975q1), yw
display "##DONE"
