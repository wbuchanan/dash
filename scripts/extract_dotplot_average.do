*! extract_dotplot_average.do
*! Measure, BY PROBING STATA ITSELF, what -dotplot- plots for average(),
*! an option its help does not list: the name of an egen function of one
*! variable (BUGS.md 10dec2026, "dash dotplot, average()").  Per case the
*! numeric variables of the serset Stata drew from, in the order of their
*! names: the dots' y, with bar the two bars, average()'s value, and x.
*!   -> test/fixtures/dotplot_average_truth.json
*! Numbers are written as Stata's %21x text.  Run from a scratch directory:
*!   printf 'do "<repo>/scripts/extract_dotplot_average.do"\n' > <dir>/run.do
*!   DASH_REPO=<repo> sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*! No persistent setting is changed.
version 19
clear all
set more off
set graphics off
local repo : environment DASH_REPO
confirm file `"`repo'/test/run_all_cscripts.do"'
tempname fh
file open `fh' using `"`repo'/test/fixtures/dotplot_average_truth.json"', write text replace
file write `fh' `"{"_meta": {"source": "scripts/extract_dotplot_average.do", "data": "sysuse auto", "command": "dotplot mpg, over(foreign) average(<function>) [bar]", "values": "the serset's numeric variables in the order of their names, %21x"}"'
foreach c in count iqr kurt mad max mdev mean median min mode pc pctile rank sd skew std total "max bar" "sd bar" {
    sysuse auto, clear
    gettoken f b : c
    dotplot mpg, over(foreign) average(`f') `b' nodraw name(g, replace)
    serset use, clear
    file write `fh' `", "`=subinstr("`c'", " ", "_", .)'": ["'
    local sep ""
    foreach v of varlist _all {
        capture confirm numeric variable `v'
        if _rc continue
        file write `fh' `"`sep'["'
        forvalues i = 1/`=_N' {
            file write `fh' `"`=cond(`i' > 1, ", ", "")'"`=strtrim(string(`v'[`i'], "%21x"))'""'
        }
        file write `fh' "]"
        local sep ", "
    }
    file write `fh' "]"
    serset clear
    graph drop g
}
file write `fh' "}" _n
file close `fh'
