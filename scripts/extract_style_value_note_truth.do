*! extract_style_value_note_truth.do -- the D80 batch 1 notes: what twoway
*! prints for a style value it cannot read (BUGS.md "lalign(bogus) on
*! scatter prints no note; twoway notes the unknown alignment twice",
*! "dlalign(bogus) on a type that is not dot prints no note; twoway notes
*! the unknown alignment", "pcarrow mangle(abc) and barbsize(abc) print no
*! note; twoway names each unknown style", and the bogus-value part of
*! "mlabalignment() and mlabjustification() without marker labels, ...").
*!
*! For each probe -- one option with a value twoway cannot read, on each
*! of the forty-four plot types dash draws (extract_noted_option_truth.do's
*! base commands) -- twoway's rc, its first error line when it refuses, and
*! every "(note:" line it prints, in order, as printed (a note twoway
*! prints twice is held twice).  Then a few commands of their own (the
*! extras): two y, by(), and the commands the entries were measured with.
*!
*! Output: test/fixtures/style_value_note_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_style_value_note_truth.do
*!
*! The git commit is read from a file `shell' wrote, never with shell=True.
*! The trailing python: block never calls back into Stata.

clear all
set more off
set linesize 255
set graphics off

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zv_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zv_bad' {
    display as error "extract_style_value_note_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zv_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zv_rc' | _rc {
    local _zv_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_style_value_note_truth.do: `_zv_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZV_REPO "`repo'"
global ZV_OUT "${ZV_REPO}/test/fixtures/style_value_note_truth.json"

local work "`c(tmpdir)'dash_style_value_probe"
capture mkdir "`work'"
global ZV_WORK "`work'"

quietly shell git -C "${ZV_REPO}" rev-parse HEAD > "${ZV_WORK}/git_head.txt"
global ZV_VERSION "`c(stata_version)'"
global ZV_BORN "`c(born_date)'"
global ZV_WHEN "`c(current_date)' `c(current_time)'"

sysuse auto, clear
gen yl = mpg - 1
gen yh = mpg + 1
gen t = _n
tsset t
gen gx = mod(_n - 1, 9) + 1 if _n <= 72
gen gy = floor((_n - 1) / 9) + 1 if _n <= 72
gen gz = gx * gy + gy

* The forty-four types and the command each is asked with
* (extract_noted_option_truth.do's).
local types scatter line connected area bar spike dropline dot tsline tsrline ///
    rarea rbar rspike rcap rline rconnected rcapsym rscatter rpcap rpspike ///
    contour contourline ///
    pcspike pccapsym pcarrow pcbarrow pcscatter pci pcarrowi scatteri ///
    lfit qfit lfitci qfitci fpfit fpfitci lowess lpoly lpolyci mspline mband ///
    kdensity histogram function
global ZV_TYPES "`types'"

* The probes: one value twoway cannot read for each option.
local probes lalign(bogus) dlalign(bogus) mangle(abc) barbsize(abc) ///
    acolor(bogus) alcolor(bogus) alwidth(bogus) alpattern(bogus) ///
    alstyle(bogus) blstyle(bogus) lstyle(bogus) mstyle(bogus) ///
    mlstyle(bogus) msize(bogus) bmlinestyle(bogus)
global ZV_PROBES "`probes'"

local n 0
foreach p of local probes {
    foreach t of local types {
        local ++n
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
        global ZV_C_`n' `"`a' `p'"'
        global ZV_K_`n' "`p'|`t'"
        capture graph drop _all
        quietly log using "${ZV_WORK}/p`n'.log", replace text name(zv)
        capture noisily twoway `a' `p' name(zo, replace)
        global ZV_RC_`n' = _rc
        quietly log close zv
    }
}

* The extras: two y, by(), and the entries' own commands.
foreach spec in ///
    `"lalign_two_y|scatter mpg trunk weight, lalign(bogus)"' ///
    `"lalign_by|scatter mpg weight, by(foreign) lalign(bogus)"' ///
    `"lalign_connected_two_y|connected mpg trunk weight, lalign(bogus)"' ///
    `"lalign_ok|scatter mpg weight, lalign(inside)"' ///
    `"dlalign_two_y|scatter mpg trunk weight, dlalign(bogus)"' ///
    `"dlalign_bar5|bar mpg weight in 1/5, dlalign(bogus)"' ///
    `"dlalign_dot5|dot mpg weight in 1/5, dlalign(bogus)"' ///
    `"pcarrow_entry|pcarrow mpg weight trunk length, mangle(abc) barbsize(abc)"' ///
    `"pcbarrow_both|pcbarrow mpg weight trunk length, mangle(abc) barbsize(abc)"' ///
    `"pcarrowi_both|pcarrowi 20 2000 30 4000, mangle(abc) barbsize(abc)"' ///
    `"mangle_ok|pcarrow mpg weight trunk length, mangle(45)"' ///
    `"barbsize_ok|pcarrow mpg weight trunk length, barbsize(2)"' ///
    `"acolor_upper|scatter mpg weight, acolor(BOGUS)"' ///
    `"lstyle_two_y|scatter mpg trunk weight, lstyle(bogus)"' ///
    `"acolor_two_y|scatter mpg trunk weight, acolor(bogus)"' ///
    `"lalign_two_words|scatter mpg trunk weight, lalign(bogus other)"' ///
    `"lstyle_two_words|scatter mpg trunk weight, lstyle(bogus other)"' ///
    `"lalign_two_layers|(scatter mpg weight, lalign(bogus)) (scatter trunk weight, lalign(bogus)),"' ///
    `"lalign_by5|scatter mpg weight, by(rep78) lalign(bogus)"' ///
    `"mlalign_by|scatter mpg weight, by(foreign) mlalign(bogus)"' ///
    `"mcolor_by|scatter mpg weight, by(foreign) mcolor(bogus)"' ///
    `"dlalign_by|scatter mpg weight, by(foreign) dlalign(bogus)"' {
    local ++n
    gettoken lk rest : spec, parse("|")
    gettoken bar lc : rest, parse("|")
    global ZV_C_`n' `"`lc'"'
    global ZV_K_`n' "`lk'"
    capture graph drop _all
    quietly log using "${ZV_WORK}/p`n'.log", replace text name(zv)
    capture noisily twoway `lc' name(zo, replace)
    global ZV_RC_`n' = _rc
    quietly log close zv
}
global ZV_N "`n'"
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


work = G("ZV_WORK")
probes = {}
extras = {}
for q in range(1, int(G("ZV_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZV_RC_%d" % q))
    row = {"cmd": G("ZV_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    key = G("ZV_K_%d" % q)
    if "|" in key:
        probes[key] = row
    else:
        extras[key] = row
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
out = {"_meta": {"stata_version": G("ZV_VERSION"), "born_date": G("ZV_BORN"),
                 "dash_commit": commit, "extracted": G("ZV_WHEN"),
                 "source": "scripts/extract_style_value_note_truth.do",
                 "keys": "probes: <option(value)>|<plot type>; extras: "
                         "named commands",
                 "notes": "every (note: line twoway prints, in order, "
                          "as printed"},
       "types": G("ZV_TYPES").split(), "options": G("ZV_PROBES").split(),
       "probes": probes, "extras": extras}
with open(G("ZV_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZV_OUT"), len(probes), "probes,", len(extras), "extras")
end
