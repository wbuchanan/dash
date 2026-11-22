*! extract_big_values_truth.do -- D80 batch 14: what twoway draws for a
*! number past Stata's double range, for the BUGS.md entry
*!   "lwidth(1e400), mlabsize(1e400) and mlabposition(1e400) are refused
*!   r(198); twoway draws them"
*! and for every option that shares those checks: the plot's line widths,
*! marker and label sizes, label gap, clock position and angles, the
*! intensity and jitter (dash.ado's style kind), and the graph's text
*! sizes, gaps, tick and line widths, clock positions and axis label
*! angles.
*!
*! Values: 1e400 and -1e400 (past the machine's double range), 1e308 and
*! -1e308 (past Stata's c(maxdouble), not the machine's), 1e300 (a large
*! ordinary number), 0 and a few of the option's own values; "default" is
*! the command without the option.
*!
*! S3 batch 17 (msize_bound, msize_bound_s2color, msize_bound_4x8): where
*! twoway's msize() stops drawing a marker and draws msize(0) for good.
*! Measured 22nov2026 (S3 batch 17's probes; this block keeps the
*! values that place the bound): twoway draws a marker
*! msize(v) as the low 16 bits, signed, of v times the graph's smaller
*! side in device units over 100 (the larger side 16000 units: 96 on
*! stcolor's 7.5 x 4.5 inches, 116.36 on s2color's 5.5 x 4, 80 on 4 x 8),
*! held in 32 bits; 0 or less draws msize(0).  So between 341 and the
*! bound a size wraps (stcolor msize(500) draws msize(0), msize(1000) a
*! marker of 317.33), and from |v| times that factor at 2^31 on, every
*! size draws msize(0): 22369621.33 on stcolor, 18455514.33 on s2color,
*! 26843545.6 on 4 x 8.  Each group holds a value just below its bound
*! that draws a marker and values above it that draw msize(0), where a
*! wrap without that 32-bit limit would draw a marker.
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, every "(note:" line it prints, in order, as printed (a
*! continuation line joined to the one before it), and, drawn, equal_to:
*! the other values of the same option whose SVG equals the probe's (its
*! <desc> and per-export ids aside).
*!
*! Output: test/fixtures/big_values_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_big_values_truth.do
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
mata: st_local("_zb_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zb_bad' {
    display as error "extract_big_values_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zb_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zb_rc' | _rc {
    local _zb_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_big_values_truth.do: `_zb_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZB_REPO "`repo'"
global ZB_OUT "${ZB_REPO}/test/fixtures/big_values_truth.json"

local work "`c(tmpdir)'dash_big_values_probe"
capture mkdir "`work'"
global ZB_WORK "`work'"

quietly shell git -C "${ZB_REPO}" rev-parse HEAD > "${ZB_WORK}/git_head.txt"
global ZB_VERSION "`c(stata_version)'"
global ZB_BORN "`c(born_date)'"
global ZB_WHEN "`c(current_date)' `c(current_time)'"

* _zb_probe <group> <value> <command>: one twoway command, its log and,
* drawn, its SVG.
capture program drop _zb_probe
program define _zb_probe
    gettoken grp 0 : 0
    gettoken val 0 : 0
    local cmd `"`0'"'
    local n = ${ZB_N} + 1
    global ZB_N `n'
    global ZB_G_`n' "`grp'"
    global ZB_K_`n' "`val'"
    global ZB_C_`n' `"`cmd'"'
    capture graph drop _all
    quietly log using "${ZB_WORK}/p`n'.log", replace text name(zb)
    capture noisily twoway `cmd' name(zo, replace)
    global ZB_RC_`n' = _rc
    quietly log close zb
    if !${ZB_RC_`n'} {
        quietly capture graph export "${ZB_WORK}/p`n'.svg", name(zo) replace as(svg)
    }
    capture graph drop _all
end
global ZB_N 0

* _zb_group <group> "<values>" <command with @ for the value>: the command
* without the option (default) and with each value.
capture program drop _zb_group
program define _zb_group
    gettoken grp 0 : 0
    gettoken vals 0 : 0
    gettoken bare 0 : 0
    local cmd `"`0'"'
    _zb_probe `grp' default `bare'
    foreach v of local vals {
        local c : subinstr local cmd "@" "`v'", all
        _zb_probe `grp' `v' `c'
    }
end

sysuse auto, clear
gen yl = mpg - 1
gen yh = mpg + 1
gen t = _n
tsset t

local big "1e400 -1e400 1e308 -1e308 1e300 0"
local base "scatter mpg weight in 1/5,"
local lab "scatter mpg weight in 1/5, mlabel(rep78)"

* ---- the plot's options (dash.ado's style kind).
_zb_group msize "`big' 100 medium" "`base'" `base' msize(@)
_zb_group mlabsize "`big' 100 medium" "`lab'" `lab' mlabsize(@)
_zb_group mlabgap "`big' 100 medium" "`lab'" `lab' mlabgap(@)
_zb_group mlabposition "`big' 3 12 13" "`lab'" `lab' mlabposition(@)
_zb_group mlabangle "`big' 90 360" "`lab'" `lab' mlabangle(@)
_zb_group mlwidth "`big' 10000 medium" "`base'" `base' mlwidth(@)
_zb_group msangle "`big' 45 360" "`base' msymbol(T)" `base' msymbol(T) msangle(@)
_zb_group lwidth "`big' 10000 medium" "line mpg weight in 1/5, sort" line mpg weight in 1/5, sort lwidth(@)
_zb_group lwidth_scatter "`big' 10000" "`base'" `base' lwidth(@)
_zb_group clwidth "`big' 10000 medium" "connected mpg weight in 1/5, sort" connected mpg weight in 1/5, sort clwidth(@)
_zb_group alwidth "`big' 10000 medium" "lfitci mpg weight," lfitci mpg weight, alwidth(@)
_zb_group fintensity "`big' 100 400" "bar mpg weight in 1/5," bar mpg weight in 1/5, fintensity(@)
_zb_group jitter "`big' 5" "`base' jitterseed(1)" `base' jitterseed(1) jitter(@)
_zb_group rcapsym_msize "`big' 100" "rcapsym yl yh weight in 1/5," rcapsym yl yh weight in 1/5, msize(@)
_zb_group pcarrow_msize "`big' 100" "pcarrow mpg weight trunk turn in 1/5," pcarrow mpg weight trunk turn in 1/5, msize(@)
_zb_group pcarrow_mlabangle "`big' 90" "pcarrow mpg weight trunk turn in 1/5, mlabel(rep78)" pcarrow mpg weight trunk turn in 1/5, mlabel(rep78) mlabangle(@)
* The marker options on a type that draws no marker (dash.ado's untyped
* tokens).
_zb_group line_msangle "`big' 45" "line mpg weight in 1/5, sort" line mpg weight in 1/5, sort msangle(@)
_zb_group line_mlwidth "`big' 10000" "line mpg weight in 1/5, sort" line mpg weight in 1/5, sort mlwidth(@)
_zb_group line_mlabangle "`big' 90" "line mpg weight in 1/5, sort" line mpg weight in 1/5, sort mlabangle(@)

* ---- the graph's options.
_zb_group title_size "`big' 100" "`base' title(T)" `base' title(T, size(@))
_zb_group xtitle_size "`big' 100" "`base' xtitle(X)" `base' xtitle(X, size(@))
_zb_group title_position "`big' 12 3 13" "`base' title(T)" `base' title(T, position(@))
_zb_group title_box_lwidth "`big' 10000" "`base' title(T, box)" `base' title(T, box lwidth(@))
_zb_group xlabel_labsize "`big' 100" "`base'" `base' xlabel(, labsize(@))
_zb_group xlabel_angle "`big' 90 360" "`base'" `base' xlabel(, angle(@))
_zb_group ylabel_angle "`big' 90 360" "`base'" `base' ylabel(, angle(@))
_zb_group xlabel_labgap "`big' 100" "`base'" `base' xlabel(, labgap(@))
_zb_group xlabel_tlength "`big' 100" "`base'" `base' xlabel(, tlength(@))
_zb_group xlabel_tlwidth "`big' 10000" "`base'" `base' xlabel(, tlwidth(@))
_zb_group ylabel_glwidth "`big' 10000" "`base'" `base' ylabel(, glwidth(@))
_zb_group xscale_lwidth "`big' 10000" "`base'" `base' xscale(lwidth(@))
_zb_group plotregion_lwidth "`big' 10000" "`base'" `base' plotregion(lwidth(@))
_zb_group yline_lwidth "`big' 10000" "`base' yline(20)" `base' yline(20, lwidth(@))
_zb_group text_size "`big' 100" `"`base' text(20 3000 "A")"' `base' text(20 3000 "A", size(@))
_zb_group legend_size "`big' 100" "scatter mpg trunk weight in 1/5," scatter mpg trunk weight in 1/5, legend(size(@))
_zb_group legend_position "`big' 12 6 13" "scatter mpg trunk weight in 1/5," scatter mpg trunk weight in 1/5, legend(position(@))
* S3 batch 17: msize()'s bound (see the header).
_zb_group msize_bound "0 22369000 22369622 3e7 1e8 -22368700 -22370000" "`base'" `base' msize(@)
_zb_group msize_bound_s2color "0 18455200 18455515" "`base' scheme(s2color)" `base' scheme(s2color) msize(@)
_zb_group msize_bound_4x8 "0 26843000 26843546" "`base' xsize(4) ysize(8)" `base' xsize(4) ysize(8) msize(@)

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


_IDS = re.compile(r"\b(path|clipPath|pattern|linearGradient|mask)_[A-Za-z]{8}\b")


def body(path):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return None
    return _IDS.sub("ID", re.sub(r"<desc>.*?</desc>", "", text, flags=re.S))


work = G("ZB_WORK")
out = {}
bodies = {}
for q in range(1, int(G("ZB_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZB_RC_%d" % q))
    grp, val = G("ZB_G_%d" % q), G("ZB_K_%d" % q)
    row = {"cmd": G("ZB_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    out.setdefault(grp, {})[val] = row
    svg = os.path.join(work, "p%d.svg" % q)
    bodies[(grp, val)] = body(svg) if not rc else None
    for f in (path, svg):
        try:
            os.remove(f)
        except OSError:
            pass
for grp, rows in out.items():
    for val, row in rows.items():
        b = bodies.get((grp, val))
        row["equal_to"] = sorted(
            v for v in rows if v != val and b is not None
            and bodies.get((grp, v)) == b)
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZB_VERSION"), "born_date": G("ZB_BORN"),
                "dash_commit": commit, "extracted": G("ZB_WHEN"),
                "source": "scripts/extract_big_values_truth.do",
                "scheme": "stcolor",
                "keys": "<group>: <value> (default = the command without "
                        "the option); a group is a plot option on "
                        "scatter (or the type its name gives) or a graph "
                        "option, <option>_<sub-option>",
                "notes": "every (note: line twoway prints, in order, "
                         "as printed; equal_to: the other values of the "
                         "group whose SVG equals the probe's, <desc> and "
                         "ids aside"}
with open(G("ZB_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZB_OUT"), sum(len(v) for k, v in out.items()
                                  if k != "_meta"), "probes")
end
