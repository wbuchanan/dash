*! extract_cl_note_truth.do -- D80 batch 14: twoway's notes for the
*! connecting-line options clcolor(), clstyle(), clwidth() and clpattern()
*! with a value twoway cannot read, on the plot types whose connecting
*! line twoway does not draw, for the BUGS.md entry
*!   "clwidth() and clpattern() with a value twoway cannot read are
*!   dropped in silence off the connecting-line types; twoway prints its
*!   class note".
*! note_class_truth.json (extract_note_class_truth.do) measured clwidth()
*! and clpattern() with bogus on every type but asked its eleven fits with
*! scatteri's command; this asks them as themselves and adds the rest.
*!
*! Sections:
*!   types   clcolor(bogus), clstyle(bogus), clwidth(bogus) and
*!           clpattern(bogus) on each of the forty-four plot types
*!           (extract_note_class_truth.do's base commands, but the eleven
*!           fits asked as themselves);
*!   values  readable and unusual values of the four -- a number, a style
*!           name, units, a multiple, a value out of bounds, two words --
*!           on types that do not draw the connecting line, and on
*!           connected and lfitci, which do;
*!   places  one plot, two y, two plots, by(foreign), two plots under
*!           by(foreign) and by(rep78); a stylelist over two y;
*!   order   the four beside other options' notes on one plot, under
*!           by(foreign) and recast(), and on contour with levels() and
*!           contourline's own line options;
*!   lines   contour's and contourline's clwidths() and clpatterns() with
*!           words twoway cannot read, under colorlines, ccolors() and
*!           neither: the notes, the drawn lines' style names and the SVG
*!           strokes; and (D80 batch 17) clwidths() multiples *# there.
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, and every "(note:" line it prints, in order, as printed (a
*! continuation line joined to the one before it).
*!
*! Output: test/fixtures/cl_note_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_cl_note_truth.do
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
    display as error "extract_cl_note_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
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
    display as error `"extract_cl_note_truth.do: `_zc_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZC_REPO "`repo'"
global ZC_OUT "${ZC_REPO}/test/fixtures/cl_note_truth.json"

local work "`c(tmpdir)'dash_cl_note_probe"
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

* _zc_base <type>: the type's base command, in local a of the caller
* (extract_note_class_truth.do's, with the eleven fits asked as
* themselves: there they fall through to scatteri's command).
capture program drop _zc_base
program define _zc_base
    args t
    local fits lfit qfit lfitci qfitci fpfit fpfitci lowess lpoly lpolyci mspline mband
    if inlist("`t'", "scatter", "line", "connected", "area", "bar", "spike", "dropline", "dot") local a "`t' mpg weight,"
    else if `: list t in fits' local a "`t' mpg weight,"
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
    if inlist("`t'", "line", "connected", "area") local a "`a' sort"
    c_local a `"`a'"'
end

* ---- types: clcolor(bogus) and clstyle(bogus) on the forty-four types, and
* clwidth(bogus) and clpattern(bogus) again, the fits asked as themselves.
local types scatter line connected area bar spike dropline dot tsline tsrline ///
    rarea rbar rspike rcap rline rconnected rcapsym rscatter rpcap rpspike ///
    contour contourline ///
    pcspike pccapsym pcarrow pcbarrow pcscatter pci pcarrowi scatteri ///
    lfit qfit lfitci qfitci fpfit fpfitci lowess lpoly lpolyci mspline mband ///
    kdensity histogram function
global ZC_TYPES "`types'"
local probes clcolor(bogus) clstyle(bogus) clwidth(bogus) clpattern(bogus)
global ZC_PROBES "`probes'"
foreach p of local probes {
    foreach t of local types {
        _zc_base `t'
        _zc_probe types `p'|`t' `a' `p'
    }
}

* ---- values: readable and unusual values, on the types that do not draw
* the connecting line and on connected, which does.
local vtypes area bar spike dot rcap rarea rscatter pcarrow pci scatteri histogram contour contourline connected lfitci
global ZC_VTYPES "`vtypes'"
local vw `"thick 2 *2 2pt -1 1e400 20000 *abc "bogus other" "thick bogus""'
local vp `"dash 1 --. shortdash_dot *abc "bogus other" "dash bogus""'
local vc `"red "255 0 0" red%50 *1.5 none bogus%50 "bogus other" "red bogus""'
local vs `"p3 "bogus other" "p3 bogus" *abc"'
global ZC_VW `"`vw'"'
global ZC_VP `"`vp'"'
global ZC_VC `"`vc'"'
global ZC_VS `"`vs'"'
foreach t of local vtypes {
    _zc_base `t'
    foreach v of local vw {
        local id = subinstr("`v'", " ", "-", .)
        _zc_probe values clwidth|`id'|`t' `a' clwidth(`v')
    }
    foreach v of local vp {
        local id = subinstr("`v'", " ", "-", .)
        _zc_probe values clpattern|`id'|`t' `a' clpattern(`v')
    }
    foreach v of local vc {
        local id = subinstr("`v'", " ", "-", .)
        _zc_probe values clcolor|`id'|`t' `a' clcolor(`v')
    }
    foreach v of local vs {
        local id = subinstr("`v'", " ", "-", .)
        _zc_probe values clstyle|`id'|`t' `a' clstyle(`v')
    }
}

* ---- places: one plot, two y, two plots, by(foreign), two plots under
* by(foreign).
foreach o in clwidth clpattern clcolor clstyle {
    foreach t in area bar rcap connected lfitci contour {
        local s ""
        if inlist("`t'", "area", "connected") local s "sort"
        local y2 = cond("`t'" == "rcap", "yl yh trunk weight", "mpg trunk weight")
        local y1 = cond("`t'" == "rcap", "yl yh weight", "mpg weight")
        local z2 = cond("`t'" == "rcap", "trunk yh weight", "trunk weight")
        if "`t'" == "contour" {
            local y1 "gz gy gx"
            local y2 "gz t gy gx"
            local z2 "gz gx gy"
        }
        _zc_probe places `o'(bogus)|`t'|one `t' `y1', `s' `o'(bogus)
        _zc_probe places `o'(bogus)|`t'|two_y `t' `y2', `s' `o'(bogus)
        _zc_probe places `o'(bogus)|`t'|two_plots (`t' `y1', `s' `o'(bogus)) (`t' `z2', `s' `o'(bogus)),
        _zc_probe places `o'(bogus)|`t'|by2 `t' `y1', by(foreign) `s' `o'(bogus)
        _zc_probe places `o'(bogus)|`t'|by2_two_plots (`t' `y1', `s' `o'(bogus)) (`t' `z2', `s' `o'(bogus)), by(foreign)
        _zc_probe places `o'(bogus)|`t'|by5 `t' `y1', by(rep78) `s' `o'(bogus)
    }
}
* A stylelist over two y: each y its own element.
foreach t in area connected {
    foreach spec in "clwidth(bogus bogus)" "clwidth(thin bogus)" "clwidth(bogus thin)" "clpattern(bogus bogus)" "clpattern(dash bogus)" "clcolor(bogus bogus)" "clcolor(red bogus)" {
        local id : subinstr local spec " " "-", all
        _zc_probe places `id'|`t'|two_y_list `t' mpg trunk weight, sort `spec'
    }
}

* ---- order: beside other options' notes.
foreach t in area bar connected {
    _zc_base `t'
    _zc_probe order `t'|lcolor+clcolor `a' lcolor(bogus) clcolor(bogus)
    _zc_probe order `t'|clcolor+lcolor `a' clcolor(bogus) lcolor(bogus)
    _zc_probe order `t'|lwidth+clwidth `a' lwidth(bogus) clwidth(bogus)
    _zc_probe order `t'|clwidth+lwidth `a' clwidth(bogus) lwidth(bogus)
    _zc_probe order `t'|lpattern+clpattern `a' lpattern(bogus) clpattern(bogus)
    _zc_probe order `t'|clwidth+clpattern+clcolor `a' clwidth(bogus) clpattern(bogus) clcolor(bogus)
    _zc_probe order `t'|clcolor+clpattern+clwidth `a' clcolor(bogus) clpattern(bogus) clwidth(bogus)
    _zc_probe order `t'|mcolor+clwidth+msymbol `a' mcolor(bogus) clwidth(bogus) msymbol(bogus)
    _zc_probe order `t'|connect+clwidth `a' connect(bogus) clwidth(bogus)
    _zc_probe order `t'|lalign+clpattern `a' lalign(bogus) clpattern(bogus)
    _zc_probe order `t'|by2|lwidth+clwidth `a' by(foreign) lwidth(bogus) clwidth(bogus)
}
_zc_probe order scatter|recast(area)|clwidth scatter mpg weight, sort recast(area) clwidth(bogus)
_zc_probe order area|recast(line)|clwidth area mpg weight, sort recast(line) clwidth(bogus)
_zc_probe order scatter|recast(bar)|clcolor scatter mpg weight, recast(bar) clcolor(bogus)
* contour's three copies do not follow its levels or its lines.
_zc_probe order contour|clpattern+clwidth contour gz gy gx, clpattern(bogus) clwidth(bogus)
_zc_probe order contour|clwidth+clpattern contour gz gy gx, clwidth(bogus) clpattern(bogus)
_zc_probe order contour|levels(10)|clwidth contour gz gy gx, levels(10) clwidth(bogus)
_zc_probe order contour|levels(2)|clwidth contour gz gy gx, levels(2) clwidth(bogus)
_zc_probe order contourline|colorlines|clpattern contourline gz gy gx, colorlines clpattern(bogus)
_zc_probe order contourline|clwidths(thick)|clwidth contourline gz gy gx, clwidths(thick) clwidth(bogus)
_zc_probe order contourline|colorlines|clwidth contourline gz gy gx, colorlines clwidth(bogus)

* ---- lines: contour's and contourline's own clwidths() and clpatterns()
* (which clwidth() and clpattern() abbreviate there) with words twoway
* cannot read, a mix of good and bad words, numbers out of range, under
* colorlines and ccolors() and without, on auto as extract_contour_truth.do
* asks them (z = mpg, y = weight, x = length, scheme(s2color), so its SVG
* widths read as there: thin 5.76, medium 8.64, vthick 40.32).  A drawn
* graph's line width and pattern style names (the view's lwstyles and
* lpstyles) and its plot region's SVG strokes are kept beside the notes.
capture program drop _zl_probe
program define _zl_probe
    gettoken id 0 : 0
    local cmd `"`0'"'
    _zc_probe lines `id' `cmd' scheme(s2color)
    local n ${ZC_N}
    global ZL_LW_`n' ""
    global ZL_LP_`n' ""
    if ${ZC_RC_`n'} exit
    capture graph drop zl
    quietly twoway `cmd' scheme(s2color) name(zl)
    local vv "`.zl.contour_view'"
    if "`vv'" == "" local vv "`.zl.contourline_view'"
    if "`vv'" == "" exit
    local v ".zl.`vv'"
    local L = 0`.`v'.style.levels.val'
    local lw ""
    local lp ""
    forvalues k = 1/`=`L'-1' {
        local w "`.`v'.style.lwstyles[`k'].stylename'"
        local q "`.`v'.style.lpstyles[`k'].stylename'"
        local lw "`lw' `=cond("`w'" == "", "-", "`w'")'"
        local lp "`lp' `=cond("`q'" == "", "-", "`q'")'"
    }
    global ZL_LW_`n' "`lw'"
    global ZL_LP_`n' "`lp'"
    quietly graph export "${ZC_WORK}/l`n'.svg", as(svg) replace
    capture graph drop zl
end
local zl "contourline mpg weight length,"
local zf "contour mpg weight length,"
foreach o in "clwidth(bogus)" "clwidths(bogus)" "clwidths(bogus thick)" ///
    "clwidths(thick bogus)" "clwidths(vthick 20000)" "clwidths(-1 thin)" ///
    "clwidths(*abc thin)" "clwidths(1e400 thin)" "clwidths(*2 thin)" ///
    "clpattern(bogus)" "clpatterns(dash bogus)" "clpatterns(bogus dash)" {
    local id : subinstr local o " " "-", all
    _zl_probe colorlines|`id'|contourline `zl' colorlines `o'
    _zl_probe plain|`id'|contourline `zl' `o'
    _zl_probe ccolors|`id'|contourline `zl' ccolors(red blue) `o'
    _zl_probe plain|`id'|contour `zf' `o'
}
_zl_probe colorlines|none|contourline `zl' colorlines
* the bounds of a width number where the lines take clwidths()
foreach o in "clwidths(-2 thin)" "clwidths(10000 thin)" "clwidths(10001 thin)" "clwidths(0 thin)" {
    local id : subinstr local o " " "-", all
    _zl_probe colorlines|`id'|contourline `zl' colorlines `o'
}
foreach o in "clwidths(vthick 20000)" "clwidths(bogus thick)" {
    local id : subinstr local o " " "-", all
    _zl_probe colorlines|`id'|contour `zf' colorlines `o'
    _zl_probe ccolors|`id'|contour `zf' ccolors(red blue green) `o'
}
_zl_probe colorlines|clwidths(vthick-thin)|contourline `zl' colorlines clwidths(vthick thin)
* D80 batch 17 (BUGS.md "contourline's clwidths(*2) under colorlines or
* ccolors() draws half twoway's width"): what a *# word multiplies on the
* lines -- *1, *0.5, *1.5 and *3 first, *2 after a name and after a *2.
foreach o in "clwidths(*1 thin)" "clwidths(*0.5 thin)" "clwidths(*1.5 thin)" ///
    "clwidths(*3 thin)" "clwidths(thin *2)" "clwidths(*2 *2)" {
    local id : subinstr local o " " "-", all
    _zl_probe colorlines|`id'|contourline `zl' colorlines `o'
}
_zl_probe ccolors|clwidths(*0.5-thin)|contourline `zl' ccolors(red blue) clwidths(*0.5 thin)

capture graph drop _all

python:
import json
import os
import re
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


_STROKE = re.compile(r'<line [^>]*style="stroke:(#[0-9A-Fa-f]{6});'
                     r'stroke-width:([\d.]+)"')


def svg_strokes(path):
    """``{"<colour> <width>": count}`` of the plot region's lines in a
    graph's SVG (the text before the x title, as
    extract_contour_truth.do's zd_svg reads it); {} with no file."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            txt = fh.read()
        os.remove(path)
    except OSError:
        return {}
    head = txt.partition("Length (in.)</text>")[0]
    out = {}
    for c, w in _STROKE.findall(head):
        k = "%s %s" % (c.lower(), w)
        out[k] = out.get(k, 0) + 1
    return out


work = G("ZC_WORK")
out = {"types": {}, "values": {}, "places": {}, "order": {}, "lines": {}}
for q in range(1, int(G("ZC_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZC_RC_%d" % q))
    row = {"cmd": G("ZC_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    if G("ZC_S_%d" % q) == "lines":
        row["lwstyles"] = (G("ZL_LW_%d" % q) or "").split()
        row["lpstyles"] = (G("ZL_LP_%d" % q) or "").split()
        row["plot_strokes"] = svg_strokes(os.path.join(work, "l%d.svg" % q))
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
                "source": "scripts/extract_cl_note_truth.do",
                "scheme": "stcolor",
                "types_list": G("ZC_TYPES").split(),
                "options": G("ZC_PROBES").split(),
                "value_types": G("ZC_VTYPES").split(),
                "keys": "types: <option>|<type>; values: "
                        "<option>|<value, blanks as ->|<type>; places: "
                        "<option>|<type>|<place> (one, two_y, two_plots, "
                        "by2 = by(foreign), by2_two_plots, by5 = "
                        "by(rep78)) or <option(list), blanks as "
                        "->|<type>|two_y_list; order: <type>|<options "
                        "joined by +> in the order typed, "
                        "<type>|by2|<options>, or "
                        "<type>|recast(<to>)|<option>; lines: "
                        "<colorlines, plain or ccolors>|<option, blanks as "
                        "->|<contour or contourline>, asked with "
                        "scheme(s2color), with lwstyles and lpstyles (the "
                        "view's per-line style names, - for none) and "
                        "plot_strokes (the plot region's SVG lines, "
                        "'<colour> <width>': count)",
                "notes": "every (note: line twoway prints, in order, "
                         "as printed"}
with open(G("ZC_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZC_OUT"), sum(len(v) for k, v in out.items()
                                  if k != "_meta"), "probes")
end
