*! extract_note_class_truth.do -- D80 batch 8: twoway's notes for a colour
*! or style value it cannot read, for two BUGS.md entries:
*!   colour  "An unknown colour on mcolor(), lcolor(), plotregion(color())
*!           or graphregion(color()) is noted once; twoway prints its color
*!           note twice";
*!   class   "lpattern(), lwidth(), msymbol(), mlabsize() and
*!           mlabposition() with a value twoway cannot read print dash's
*!           own words; twoway prints its class note".
*!
*! Sections (the neighbours clwidth() .. fintensity() added for the class
*! entry's fix, 21nov2026):
*!   types   one option with a value twoway cannot read on each of the
*!           forty-four plot types (extract_style_value_note_truth.do's
*!           base commands);
*!   values  values that are not one name, two words, and a stylelist
*!           over two y, on scatter or line;
*!   combos  two or more such options on one plot;
*!   repeat  the plot colour options at one plot, two y, two plots and
*!           by(foreign);
*!   graph   the graph's colour options at one plot, two plots and
*!           by(foreign);
*!   by      by()'s own colour sub-options under by(foreign) and
*!           by(rep78).
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, and every "(note:" line it prints, in order, as printed (a
*! continuation line joined to the one before it).
*!
*! Output: test/fixtures/note_class_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_note_class_truth.do
*!
*! The git commit is read from a file `shell' wrote, never with shell=True.
*! The trailing python: block never calls back into Stata.

clear all
set more off
set linesize 255
set graphics off
version 19
set scheme stcolor

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zc_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zc_bad' {
    display as error "extract_note_class_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zc_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zc_rc' | _rc {
    local _zc_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_note_class_truth.do: `_zc_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZC_REPO "`repo'"
global ZC_OUT "${ZC_REPO}/test/fixtures/note_class_truth.json"

local work "`c(tmpdir)'dash_note_class_probe"
capture mkdir "`work'"
global ZC_WORK "`work'"

quietly shell git -C "${ZC_REPO}" rev-parse HEAD > "${ZC_WORK}/git_head.txt"
global ZC_VERSION "`c(stata_version)'"
global ZC_BORN "`c(born_date)'"
global ZC_WHEN "`c(current_date)' `c(current_time)'"

* _zc_probe <section> <id> <command>: one twoway command and its log.
capture program drop _zc_probe
program define _zc_probe
    gettoken sec 0 : 0
    gettoken id 0 : 0
    local cmd `"`0'"'
    local n = ${ZC_N} + 1
    global ZC_N `n'
    global ZC_S_`n' "`sec'"
    global ZC_K_`n' "`id'"
    global ZC_C_`n' `"`cmd'"'
    capture graph drop _all
    quietly log using "${ZC_WORK}/p`n'.log", replace text name(zc)
    capture noisily twoway `cmd' name(zo, replace)
    global ZC_RC_`n' = _rc
    quietly log close zc
    capture graph drop _all
end
global ZC_N 0

sysuse auto, clear
gen yl = mpg - 1
gen yh = mpg + 1
gen t = _n
tsset t
gen gx = mod(_n - 1, 9) + 1 if _n <= 72
gen gy = floor((_n - 1) / 9) + 1 if _n <= 72
gen gz = gx * gy + gy

* ---- types: each option on the forty-four types.
local types scatter line connected area bar spike dropline dot tsline tsrline ///
    rarea rbar rspike rcap rline rconnected rcapsym rscatter rpcap rpspike ///
    contour contourline ///
    pcspike pccapsym pcarrow pcbarrow pcscatter pci pcarrowi scatteri ///
    lfit qfit lfitci qfitci fpfit fpfitci lowess lpoly lpolyci mspline mband ///
    kdensity histogram function
global ZC_TYPES "`types'"
local probes mcolor(bogus) lcolor(bogus) fcolor(bogus) mlcolor(bogus) ///
    mfcolor(bogus) bcolor(bogus) color(bogus) mlabcolor(bogus) ///
    lpattern(bogus) lwidth(bogus) msymbol(bogus) mlabsize(bogus) ///
    mlabposition(13) clwidth(bogus) clpattern(bogus) mlwidth(bogus) ///
    msangle(bogus) mlabangle(bogus) mlabgap(bogus) fintensity(bogus)
global ZC_PROBES "`probes'"
foreach p of local probes {
    foreach t of local types {
        if inlist("`t'", "scatter", "line", "connected", "area", "bar", "spike", "dropline", "dot") local a "`t' mpg weight,"
        else if "`t'" == "tsline" local a "tsline mpg,"
        else if "`t'" == "tsrline" local a "tsrline yl yh,"
        else if inlist("`t'", "rarea", "rbar", "rspike", "rcap", "rline", "rconnected", "rcapsym", "rscatter") local a "`t' yl yh weight,"
        else if inlist("`t'", "rpcap", "rpspike") local a "`t' yl yh mpg weight,"
        else if inlist("`t'", "contour", "contourline") local a "`t' gz gy gx,"
        else if inlist("`t'", "pcspike", "pccapsym", "pcarrow", "pcbarrow", "pcscatter") local a "`t' mpg weight trunk turn,"
        else if inlist("`t'", "pci", "pcarrowi") local a "`t' 20 2000 30 4000,"
        else if "`t'" == "scatteri" local a "scatteri 20 2000,"
        else if inlist("`t'", "kdensity", "histogram") local a "`t' mpg,"
        else if "`t'" == "function" local a "function y = x, range(0 1)"
        _zc_probe types `p'|`t' `a' `p'
    }
}

* ---- values: not one name, two words, a stylelist over two y.
foreach v in "*abc" "bogus other" "1e400" "vthin bogus" "-1" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values lwidth|`id' line mpg weight, sort lwidth(`v')
}
foreach v in "bogus other" "--x" "1" "*abc" "dash bogus" "2" "0" "1.5" "-1" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values lpattern|`id' line mpg weight, sort lpattern(`v')
}
foreach v in "bogus other" "1" "*abc" "O bogus" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values msymbol|`id' scatter mpg weight, msymbol(`v')
}
foreach v in "*abc" "bogus other" "-1" "1e400" "small bogus" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values mlabsize|`id' scatter mpg weight, mlabel(rep78) mlabsize(`v')
}
foreach v in "-1" "1.5" "abc" "12 3" "14" "13 14" "1e400" "0" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values mlabposition|`id' scatter mpg weight, mlabel(rep78) mlabposition(`v')
}
foreach v in "bogus other" "bogus*2" "bogus%50" "red bogus" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values mcolor|`id' scatter mpg weight, mcolor(`v')
}
* A stylelist over two y: each y its own element.
foreach v in "bogus red" "red bogus" "bogus bogus" "bogus other" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values mcolor|two_y|`id' scatter mpg trunk weight, mcolor(`v')
}
foreach v in "bogus thin" "thin bogus" "bogus bogus" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values lwidth|two_y|`id' line mpg trunk weight, sort lwidth(`v')
}
foreach v in "bogus dash" "dash bogus" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values lpattern|two_y|`id' line mpg trunk weight, sort lpattern(`v')
}
foreach v in "bogus O" "O bogus" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values msymbol|two_y|`id' scatter mpg trunk weight, msymbol(`v')
}
foreach v in "*abc" "bogus other" "-1" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values mlwidth|`id' scatter mpg weight, mlwidth(`v')
    _zc_probe values clwidth|`id' connected mpg weight, sort clwidth(`v')
}
foreach v in "*abc" "bogus other" "1" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values clpattern|`id' connected mpg weight, sort clpattern(`v')
}
foreach v in "*abc" "bogus other" "1e400" "400" "-1" {
    local id = subinstr("`v'", " ", "-", .)
    _zc_probe values msangle|`id' scatter mpg weight, msangle(`v')
    _zc_probe values mlabangle|`id' scatter mpg weight, mlabel(rep78) mlabangle(`v')
    _zc_probe values mlabgap|`id' scatter mpg weight, mlabel(rep78) mlabgap(`v')
    _zc_probe values fintensity|`id' bar mpg weight, fintensity(`v')
}
* The neighbours the class entry does not name, on one type each.
_zc_probe values clwidth|bogus connected mpg weight, sort clwidth(bogus)
_zc_probe values clpattern|bogus connected mpg weight, sort clpattern(bogus)
_zc_probe values clcolor|bogus connected mpg weight, sort clcolor(bogus)
_zc_probe values mlwidth|bogus scatter mpg weight, mlwidth(bogus)
_zc_probe values msangle|bogus scatter mpg weight, msangle(bogus)
_zc_probe values mlabangle|bogus scatter mpg weight, mlabel(rep78) mlabangle(bogus)
_zc_probe values mlabgap|bogus scatter mpg weight, mlabel(rep78) mlabgap(bogus)
_zc_probe values fintensity|bogus bar mpg weight, fintensity(bogus)
_zc_probe values blcolor|bogus bar mpg weight, blcolor(bogus)
_zc_probe values bfcolor|bogus bar mpg weight, bfcolor(bogus)

* ---- combos: two or more options on one plot.
_zc_probe combos scatter|mcolor+lcolor scatter mpg weight, mcolor(bogus) lcolor(bogus)
_zc_probe combos line|mcolor+lcolor line mpg weight, sort mcolor(bogus) lcolor(bogus)
_zc_probe combos scatter|color+mcolor scatter mpg weight, color(bogus) mcolor(bogus)
_zc_probe combos scatter|mcolor+mlabcolor scatter mpg weight, mlabel(rep78) mcolor(bogus) mlabcolor(bogus)
_zc_probe combos scatter|mcolor+mfcolor+mlcolor scatter mpg weight, mcolor(bogus) mfcolor(bogus) mlcolor(bogus)
_zc_probe combos scatter|mcolor+lcolor_other scatter mpg weight, mcolor(bogus) lcolor(other)
_zc_probe combos line|lwidth+lpattern+lcolor line mpg weight, sort lwidth(bogus) lpattern(bogus) lcolor(bogus)
_zc_probe combos scatter|msymbol+mlabsize+mlabposition+mlabcolor scatter mpg weight, mlabel(rep78) msymbol(bogus) mlabsize(bogus) mlabposition(13) mlabcolor(bogus)
_zc_probe combos bar|bcolor+fcolor bar mpg weight, bcolor(bogus) fcolor(bogus)
_zc_probe combos area|fcolor+lcolor area mpg weight, sort fcolor(bogus) lcolor(bogus)
_zc_probe combos scatter|lalign+mcolor scatter mpg weight, lalign(bogus) mcolor(bogus)
_zc_probe combos scatter|mcolor+msymbol+lwidth scatter mpg weight, mcolor(bogus) msymbol(bogus) lwidth(bogus)
_zc_probe combos line|lpattern+lwidth+msymbol line mpg weight, sort lpattern(bogus) lwidth(bogus) msymbol(bogus)

* ---- repeat: the plot colour options at four places.
foreach spec in scatter|mlcolor scatter|mfcolor scatter|color scatter|lcolor area|fcolor area|lcolor bar|fcolor bar|lcolor bar|bcolor line|mcolor {
    gettoken t o : spec, parse("|")
    local o = substr("`o'", 2, .)
    local s ""
    if inlist("`t'", "line", "area") local s "sort"
    _zc_probe repeat `o'(bogus)|`t'|one `t' mpg weight, `s' `o'(bogus)
    if inlist("`t'", "scatter", "line") {
        _zc_probe repeat `o'(bogus)|`t'|two_y `t' mpg trunk weight, `s' `o'(bogus)
    }
    _zc_probe repeat `o'(bogus)|`t'|two_plots (`t' mpg weight, `s' `o'(bogus)) (`t' trunk weight, `s' `o'(bogus)),
    _zc_probe repeat `o'(bogus)|`t'|by2 `t' mpg weight, by(foreign) `s' `o'(bogus)
}
* The class options' places not in note_repeat_truth.json.
foreach spec in scatter|lpattern scatter|lwidth line|msymbol bar|lwidth area|lpattern {
    gettoken t o : spec, parse("|")
    local o = substr("`o'", 2, .)
    local s ""
    if inlist("`t'", "line", "area") local s "sort"
    _zc_probe repeat `o'(bogus)|`t'|one `t' mpg weight, `s' `o'(bogus)
    _zc_probe repeat `o'(bogus)|`t'|by2 `t' mpg weight, by(foreign) `s' `o'(bogus)
}

* ---- graph: the graph's colour options.
foreach o in "title(T, color(bogus))" "subtitle(S, color(bogus))" "note(N, color(bogus))" "caption(C, color(bogus))" "ytitle(Y, color(bogus))" "legend(region(color(bogus)))" "legend(region(lcolor(bogus)))" "legend(region(fcolor(bogus)))" "legend(title(L, color(bogus)))" "plotregion(lcolor(bogus))" "plotregion(fcolor(bogus))" "graphregion(lcolor(bogus))" "graphregion(fcolor(bogus))" "plotregion(color(bogus)) graphregion(color(bogus))" "title(T, box fcolor(bogus))" "title(T, box lcolor(bogus))" "title(T, box bcolor(bogus))" "ylabel(, labcolor(bogus))" "xlabel(, tlcolor(bogus))" "ylabel(, glcolor(bogus))" "yscale(lcolor(bogus))" "yline(20, lcolor(bogus))" `"text(20 3000 "A", color(bogus))"' "title(T, bcolor(bogus))" "title(T, fcolor(bogus))" "title(T, box bcolor(bogus) fcolor(red))" "note(N, box bcolor(bogus))" "title(T, color(bogus)) subtitle(S, color(bogus))" "xtitle(X, color(bogus)) ytitle(Y, color(bogus))" {
    local id : subinstr local o " " "", all
    local id : subinstr local id `"""' "", all
    _zc_probe graph `id'|one scatter mpg weight, `o'
    _zc_probe graph `id'|two_plots (scatter mpg weight) (scatter trunk weight), `o'
    _zc_probe graph `id'|by2 scatter mpg weight, by(foreign) `o'
}

* ---- by: by()'s own colour sub-options.
foreach o in "graphregion(color(bogus))" "plotregion(color(bogus))" "title(T, color(bogus))" "subtitle(S, color(bogus))" "note(N, color(bogus))" "caption(C, color(bogus))" "legend(region(color(bogus)))" "graphregion(fcolor(bogus))" "graphregion(lcolor(bogus))" "plotregion(lcolor(bogus))" "plotregion(fcolor(bogus))" {
    local id : subinstr local o " " "", all
    _zc_probe by `id'|by2 scatter mpg weight, by(foreign, `o')
    _zc_probe by `id'|by5 scatter mpg weight, by(rep78, `o')
}

capture graph drop _all

python:
import json
import os
from sfi import Macro


def G(k):
    return Macro.getGlobal(k)


def lines_of(path):
    """The log's lines, a continuation line ("> ...") joined to the one
    before it."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return []
    return [ln.strip() for ln in text.replace("\n> ", "").splitlines()]


def first_error(lines):
    for s in lines:
        if not s or s.startswith(". ") or s.startswith("(note:"):
            continue
        if s.startswith("r(") or s.startswith("name:") or s.startswith("log"):
            continue
        return s
    return ""


work = G("ZC_WORK")
out = {"types": {}, "values": {}, "combos": {}, "repeat": {}, "graph": {},
       "by": {}}
for q in range(1, int(G("ZC_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZC_RC_%d" % q))
    row = {"cmd": G("ZC_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    out[G("ZC_S_%d" % q)][G("ZC_K_%d" % q)] = row
    try:
        os.remove(path)
    except OSError:
        pass
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZC_VERSION"), "born_date": G("ZC_BORN"),
                "dash_commit": commit, "extracted": G("ZC_WHEN"),
                "source": "scripts/extract_note_class_truth.do",
                "scheme": "stcolor",
                "types_list": G("ZC_TYPES").split(),
                "options": G("ZC_PROBES").split(),
                "keys": "types: <option>|<type>; values: <option>|<value> "
                        "(blanks as -) or <option>|two_y|<value>; combos: "
                        "<type>|<options joined by +>; repeat: "
                        "<option>|<type>|<place> (one, two_y, two_plots, "
                        "by2 = by(foreign)); graph: <option, blanks "
                        "removed>|<place> (one, two_plots, by2); by: "
                        "<by() sub-option, blanks removed>|<by2 = "
                        "by(foreign, ...) or by5 = by(rep78, ...)>",
                "notes": "every (note: line twoway prints, in order, "
                         "as printed"}
with open(G("ZC_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZC_OUT"), sum(len(v) for k, v in out.items()
                                  if k != "_meta"), "probes")
end
