*! extract_note_value_truth.do -- the suite fixes of 21nov2026: twoway's
*! notes for three kinds of value the suite's note tests probe.
*!
*! Sections:
*!   quoted    a stylelist element given in quotes with a blank in it
*!             (msymbol("bogus other"), lwidth("bogus other")), beside the
*!             same words unquoted, on one y: the element twoway names;
*!   msize     a marker size that is a number past dash's 1,000-unit
*!             bound (msize(1500), msize(1001), msize(-1500)): twoway's rc
*!             and notes;
*!   catchall  the options the option-report tests name in the note
*!             (zvarformat() and heatlabel on contour, dlpattern() on dot,
*!             omitanymiss on dot and after the plot groups' comma), with
*!             a several-word value and a quoted value holding a paren;
*!   labels    mlabposition() and mlabgap() given a quoted element with a
*!             blank or a line break in it, and markup, on scatter
*!             mlabel(make), beside mlabposition(12) and no position: the
*!             notes, and the exported SVG's sha256 (one digest, one
*!             picture).
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, and every "(note:" line it prints, in order, as printed (a
*! continuation line joined to the one before it).
*!
*! Output: test/fixtures/note_value_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_note_value_truth.do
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
mata: st_local("_zv_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zv_bad' {
    display as error "extract_note_value_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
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
    display as error `"extract_note_value_truth.do: `_zv_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZV_REPO "`repo'"
global ZV_OUT "${ZV_REPO}/test/fixtures/note_value_truth.json"

local work "`c(tmpdir)'dash_note_value_probe"
capture mkdir "`work'"
global ZV_WORK "`work'"

quietly shell git -C "${ZV_REPO}" rev-parse HEAD > "${ZV_WORK}/git_head.txt"
global ZV_VERSION "`c(stata_version)'"
global ZV_BORN "`c(born_date)'"
global ZV_WHEN "`c(current_date)' `c(current_time)'"

* _zv_probe <section> <id> <command>: one twoway command and its log.
capture program drop _zv_probe
program define _zv_probe
    gettoken sec 0 : 0
    gettoken id 0 : 0
    local cmd `"`0'"'
    local n = ${ZV_N} + 1
    global ZV_N `n'
    global ZV_S_`n' "`sec'"
    global ZV_K_`n' "`id'"
    global ZV_C_`n' `"`cmd'"'
    capture graph drop _all
    quietly log using "${ZV_WORK}/p`n'.log", replace text name(zv)
    capture noisily twoway `cmd' name(zo, replace)
    global ZV_RC_`n' = _rc
    quietly log close zv
    capture graph drop _all
end
global ZV_N 0

* _zv_svg <section> <id> <command>: _zv_probe, then the graph's SVG.
capture program drop _zv_svg
program define _zv_svg
    gettoken sec 0 : 0
    gettoken id 0 : 0
    local cmd `"`0'"'
    local n = ${ZV_N} + 1
    global ZV_N `n'
    global ZV_S_`n' "`sec'"
    global ZV_K_`n' "`id'"
    global ZV_C_`n' `"`cmd'"'
    capture graph drop _all
    quietly log using "${ZV_WORK}/p`n'.log", replace text name(zv)
    capture noisily twoway `cmd' name(zo, replace)
    global ZV_RC_`n' = _rc
    quietly log close zv
    if ${ZV_RC_`n'} == 0 {
        quietly graph export "${ZV_WORK}/s`n'.svg", name(zo) replace
        global ZV_SVG_`n' 1
    }
    capture graph drop _all
end

sysuse auto, clear

* ---- quoted: one element, quoted or bare, on one y.
_zv_probe quoted msymbol|quoted scatter mpg weight, msymbol("bogus other")
_zv_probe quoted msymbol|bare scatter mpg weight, msymbol(bogus other)
_zv_probe quoted lwidth|quoted line mpg weight, sort lwidth("bogus other")
_zv_probe quoted lwidth|bare line mpg weight, sort lwidth(bogus other)

* ---- msize: numbers past dash's 1,000-unit bound.
_zv_probe msize scatter|1500 scatter mpg weight, msize(1500)
_zv_probe msize scatter|1001 scatter mpg weight, msize(1001)
_zv_probe msize scatter|-1500 scatter mpg weight, msize(-1500)

* ---- catchall: the options the option-report tests name.
_zv_probe catchall contour|zvarformat|words contour mpg weight price, zvarformat("first label")
_zv_probe catchall contour|zvarformat|paren+heatlabel contour mpg weight price, zvarformat("a (b") heatlabel
_zv_probe catchall scatter|zvarlabel|paren scatter mpg weight, zvarlabel("a (b")
_zv_probe catchall dot|dlpattern dot mpg weight, dlpattern(dash)
_zv_probe catchall dot|dlpattern+omitanymiss dot mpg weight, dlpattern(dash) omitanymiss
_zv_probe catchall paren|omitanymiss (scatter mpg weight) (lfit mpg weight), omitanymiss

* ---- labels: the label options' quoted elements, beside 12 and none.
local nl = "3" + char(10) + "9"
_zv_svg labels none scatter mpg weight, mlabel(make)
_zv_svg labels mlabposition|12 scatter mpg weight, mlabel(make) mlabposition(12)
_zv_svg labels mlabposition|3 scatter mpg weight, mlabel(make) mlabposition(3)
_zv_svg labels mlabposition|bare-3-9 scatter mpg weight, mlabel(make) mlabposition(3 9)
_zv_svg labels mlabposition|quoted-3-9 scatter mpg weight, mlabel(make) mlabposition("3 9")
_zv_svg labels mlabposition|quoted-3-newline-9 scatter mpg weight, mlabel(make) mlabposition("`nl'")
_zv_svg labels markup|quoted scatter mpg weight, mlabel(make) mlabposition("<img src=x onerror=alert(1)>") mlabgap("<img src=x onerror=alert(1)>")
_zv_svg labels markup|bare scatter mpg weight, mlabel(make) mlabposition(<img src=x onerror=alert(1)>) mlabgap(<img src=x onerror=alert(1)>)

python:
import hashlib
import json
import os
from sfi import Macro


def G(name):
    return Macro.getGlobal(name)


def lines_of(path):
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
out = {"quoted": {}, "msize": {}, "catchall": {}, "labels": {}}
for q in range(1, int(G("ZV_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZV_RC_%d" % q))
    row = {"cmd": G("ZV_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    svg = os.path.join(work, "s%d.svg" % q)
    if G("ZV_SVG_%d" % q) == "1":
        with open(svg, "rb") as fh:
            row["svg_sha"] = hashlib.sha256(fh.read()).hexdigest()
        os.remove(svg)
    out[G("ZV_S_%d" % q)][G("ZV_K_%d" % q)] = row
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
out["_meta"] = {"stata_version": G("ZV_VERSION"), "born_date": G("ZV_BORN"),
                "dash_commit": commit, "extracted": G("ZV_WHEN"),
                "source": "scripts/extract_note_value_truth.do",
                "scheme": "stcolor",
                "keys": "quoted: <option>|quoted or bare; msize: "
                        "<type>|<value>; catchall: <type>|<options>; "
                        "labels: <option>|<value> (none: no position)",
                "svg_sha": "labels rows: sha256 of graph export SVG",
                "notes": "every (note: line twoway prints, in order, "
                         "as printed"}
with open(G("ZV_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZV_OUT"), sum(len(v) for k, v in out.items()
                                  if k != "_meta"), "probes")
end
