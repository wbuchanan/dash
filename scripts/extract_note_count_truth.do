*! extract_note_count_truth.do -- D80 batch 14: how many times twoway
*! prints a colour or style note, for two BUGS.md entries:
*!   stylelist  "A stylelist naming one unknown colour for each of two y
*!              prints its note once a plot; twoway prints it once each y";
*!   textbox    "A text box's colour outside box(), or one colour named by
*!              two text boxes, is not noted as twoway notes it".
*!
*! Sections:
*!   stylelist  <option>|<type>|<number of y>|<value>: a stylelist option whose elements twoway cannot read, on a
*!              plot of two or three y: each y its own element, one
*!              element over several y, and the repeat forms (=, .., ...);
*!              each kind of option the plot readers note (colours, line
*!              widths and patterns, symbols, sizes, angles, gaps,
*!              intensities and the named styles), and by(foreign);
*!   textbox    a text box's colours -- color(), bcolor(), fcolor(),
*!              lcolor(), with and without box -- on title(), subtitle(),
*!              note(), caption(), xtitle() and ytitle(), alone, on two
*!              text boxes and beside a plot's colour, at one graph and
*!              under by(foreign);
*!   bytext     by()'s own titles' colours under by(foreign, ...) and
*!              by(rep78, ...).
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, and every "(note:" line it prints, in order, as printed (a
*! continuation line joined to the one before it).
*!
*! Output: test/fixtures/note_count_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_note_count_truth.do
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
mata: st_local("_zn_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zn_bad' {
    display as error "extract_note_count_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zn_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zn_rc' | _rc {
    local _zn_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_note_count_truth.do: `_zn_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZN_REPO "`repo'"
global ZN_OUT "${ZN_REPO}/test/fixtures/note_count_truth.json"

local work "`c(tmpdir)'dash_note_count_probe"
capture mkdir "`work'"
global ZN_WORK "`work'"

quietly shell git -C "${ZN_REPO}" rev-parse HEAD > "${ZN_WORK}/git_head.txt"
global ZN_VERSION "`c(stata_version)'"
global ZN_BORN "`c(born_date)'"
global ZN_WHEN "`c(current_date)' `c(current_time)'"

* _zn_probe <section> <id> <command>: one twoway command and its log.
capture program drop _zn_probe
program define _zn_probe
    gettoken sec 0 : 0
    gettoken id 0 : 0
    local cmd `"`0'"'
    local n = ${ZN_N} + 1
    global ZN_N `n'
    global ZN_S_`n' "`sec'"
    global ZN_K_`n' "`id'"
    global ZN_C_`n' `"`cmd'"'
    capture graph drop _all
    quietly log using "${ZN_WORK}/p`n'.log", replace text name(zn)
    capture noisily twoway `cmd' name(zo, replace)
    global ZN_RC_`n' = _rc
    quietly log close zn
    capture graph drop _all
end
global ZN_N 0

sysuse auto, clear

* ---- stylelist: <option>|<type>|<number of y>|<value, blanks as ->.
* _zn_sl <option> <type> <ny> "<extra options>" <value>: a plot of ny y
* (the x last); a by(foreign) row's type is keyed <type>_by2.
capture program drop _zn_sl
program define _zn_sl
    gettoken o 0 : 0
    gettoken t 0 : 0
    gettoken ny 0 : 0
    gettoken extra 0 : 0
    local v = strtrim(`"`0'"')
    local vars = cond(`ny' == 3, "mpg trunk turn weight", cond(`ny' == 2, "mpg trunk weight", "mpg weight"))
    local s ""
    if inlist("`t'", "line", "area", "connected") local s "sort"
    local id = subinstr("`v'", " ", "-", .)
    local tag "`t'"
    if strpos(`"`extra'"', "by(") local tag "`t'_by2"
    _zn_probe stylelist `o'|`tag'|`ny'|`id' `t' `vars', `s' `extra' `o'(`v')
end
* The colours: each y its own element, one element, the repeats.
foreach v in "bogus bogus bogus" "bogus red bogus" "bogus" "bogus ..." "bogus .." "bogus =" "bogus = =" "bogus bogus" "bogus other bogus" {
    _zn_sl mcolor scatter 3 "" `v'
}
foreach v in "bogus ..." "bogus =" "bogus" {
    _zn_sl mcolor scatter 2 "" `v'
}
_zn_sl mcolor scatter 2 "by(foreign)" bogus bogus
_zn_sl mcolor scatter 2 "by(foreign)" bogus
_zn_sl lcolor scatter 2 "" bogus bogus
_zn_sl lcolor line 2 "" bogus bogus
_zn_sl lcolor line 3 "" bogus bogus bogus
_zn_sl lcolor line 3 "" bogus ...
_zn_sl fcolor area 2 "" bogus bogus
_zn_sl fcolor bar 2 "" bogus bogus
_zn_sl mlcolor scatter 2 "" bogus bogus
_zn_sl mfcolor scatter 2 "" bogus bogus
_zn_sl mlabcolor scatter 2 "mlabel(rep78)" bogus bogus
_zn_sl color scatter 2 "" bogus bogus
_zn_sl color scatter 3 "" bogus bogus bogus
_zn_sl bcolor bar 2 "" bogus bogus
_zn_sl acolor area 2 "" bogus bogus
_zn_sl alcolor area 2 "" bogus bogus
* The style classes.
_zn_sl lwidth line 3 "" bogus bogus bogus
_zn_sl lwidth line 2 "" bogus ...
_zn_sl lwidth line 3 "" bogus
_zn_sl lpattern line 2 "" bogus bogus
_zn_sl lpattern line 3 "" bogus bogus bogus
_zn_sl lpattern line 3 "" bogus ...
_zn_sl msymbol scatter 2 "" bogus bogus
_zn_sl msymbol scatter 3 "" bogus bogus bogus
_zn_sl msymbol scatter 3 "" bogus ...
_zn_sl msize scatter 2 "" bogus bogus
_zn_sl msize scatter 3 "" bogus bogus bogus
_zn_sl mlabsize scatter 2 "mlabel(rep78)" bogus bogus
_zn_sl mlabposition scatter 2 "mlabel(rep78)" 13 13
_zn_sl mlabangle scatter 2 "mlabel(rep78)" bogus bogus
_zn_sl mlabgap scatter 2 "mlabel(rep78)" bogus bogus
_zn_sl mlwidth scatter 2 "" bogus bogus
_zn_sl msangle scatter 2 "" bogus bogus
_zn_sl fintensity bar 2 "" bogus bogus
_zn_sl clwidth connected 2 "" bogus bogus
_zn_sl clpattern connected 2 "" bogus bogus
_zn_sl alwidth area 2 "" bogus bogus
_zn_sl alpattern area 2 "" bogus bogus
_zn_sl lstyle line 2 "" bogus bogus
_zn_sl mstyle scatter 2 "" bogus bogus
_zn_sl mlstyle scatter 2 "" bogus bogus
_zn_sl alstyle area 2 "" bogus bogus
* Not a stylelist: once a plot of several y.
_zn_sl lalign line 2 "" bogus
_zn_sl mlalign scatter 2 "" bogus
_zn_sl p scatter 1 "" bogus
_zn_sl p scatter 2 "" bogus
* A named style on the second y only, and the series style.
_zn_sl lstyle line 2 "" p1 bogus
_zn_sl mstyle scatter 2 "" p1 bogus
_zn_sl pstyle scatter 2 "" bogus bogus
_zn_sl pstyle scatter 2 "" p1 bogus
_zn_sl pstyle scatter 2 "" bogus
* Two plots, each of two y.
_zn_probe stylelist mcolor|two_plots|2|bogus-bogus (scatter mpg trunk weight, mcolor(bogus bogus)) (scatter price turn weight, mcolor(bogus bogus)),

* ---- textbox: <options, blanks removed>|<place> (one, by2).
foreach o in ///
    "title(T, lcolor(bogus))" "subtitle(S, bcolor(bogus))" ///
    "note(N, bcolor(bogus))" "caption(C, bcolor(bogus))" ///
    "xtitle(X, bcolor(bogus))" "ytitle(Y, bcolor(bogus))" ///
    "subtitle(S, fcolor(bogus))" "note(N, fcolor(bogus))" ///
    "xtitle(X, fcolor(bogus))" "ytitle(Y, fcolor(bogus))" ///
    "caption(C, lcolor(bogus))" "xtitle(X, lcolor(bogus))" ///
    "ytitle(Y, lcolor(bogus))" ///
    "subtitle(S, box bcolor(bogus))" "xtitle(X, box bcolor(bogus))" ///
    "ytitle(Y, box fcolor(bogus))" "caption(C, box lcolor(bogus))" ///
    "xtitle(X, box lcolor(bogus))" "title(T, nobox bcolor(bogus))" ///
    "xtitle(X, color(bogus))" ///
    "note(N, color(bogus)) caption(C, color(bogus))" ///
    "title(T, color(bogus)) xtitle(X, color(bogus))" ///
    "subtitle(S, color(bogus)) ytitle(Y, color(bogus))" ///
    "title(T, color(bogus)) note(N, color(bogus)) caption(C, color(bogus))" ///
    "title(T, color(bogus) bcolor(bogus))" ///
    "title(T, box color(bogus) bcolor(bogus))" ///
    "title(T, bcolor(bogus)) subtitle(S, bcolor(bogus))" ///
    "title(T, fcolor(bogus)) subtitle(S, fcolor(bogus))" ///
    "title(T, box fcolor(bogus)) subtitle(S, box fcolor(bogus))" ///
    "xtitle(X, lcolor(bogus)) ytitle(Y, lcolor(bogus))" ///
    "title(T, color(bogus)) color(bogus)" ///
    "title(T, color(bogus)) mcolor(bogus)" ///
    "title(T, bcolor(bogus)) mcolor(bogus)" ///
    "legend(title(L, bcolor(bogus)))" {
    local id : subinstr local o " " "", all
    _zn_probe textbox `id'|one scatter mpg weight, `o'
    _zn_probe textbox `id'|by2 scatter mpg weight, by(foreign) `o'
}

* ---- bytext: by()'s own titles.
foreach o in "title(T, bcolor(bogus))" "title(T, fcolor(bogus))" ///
    "title(T, lcolor(bogus))" "title(T, box bcolor(bogus))" ///
    "subtitle(S, box fcolor(bogus))" ///
    "title(T, color(bogus)) subtitle(S, color(bogus))" ///
    "note(N, color(bogus)) caption(C, color(bogus))" {
    local id : subinstr local o " " "", all
    _zn_probe bytext `id'|by2 scatter mpg weight, by(foreign, `o')
    _zn_probe bytext `id'|by5 scatter mpg weight, by(rep78, `o')
}
* by()'s title and the graph's.
_zn_probe bytext title(T,color(bogus))+title(U,color(bogus))|by2 scatter mpg weight, by(foreign, title(T, color(bogus))) title(U, color(bogus))
_zn_probe bytext note(N,color(bogus))+note(M,color(bogus))|by2 scatter mpg weight, by(foreign, note(N, color(bogus))) note(M, color(bogus))
_zn_probe bytext title(T,bcolor(bogus))+title(U,bcolor(bogus))|by2 scatter mpg weight, by(foreign, title(T, bcolor(bogus))) title(U, bcolor(bogus))
_zn_probe bytext title(T,color(bogus))+graph|by2 scatter mpg weight, by(foreign, title(T, color(bogus))) subtitle(S, color(bogus))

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


work = G("ZN_WORK")
out = {"stylelist": {}, "textbox": {}, "bytext": {}}
for q in range(1, int(G("ZN_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZN_RC_%d" % q))
    row = {"cmd": G("ZN_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    out[G("ZN_S_%d" % q)][G("ZN_K_%d" % q)] = row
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
out["_meta"] = {"stata_version": G("ZN_VERSION"), "born_date": G("ZN_BORN"),
                "dash_commit": commit, "extracted": G("ZN_WHEN"),
                "source": "scripts/extract_note_count_truth.do",
                "scheme": "stcolor",
                "keys": "stylelist: <option>|<type>|<number of y>|<value, "
                        "blanks as -> (by(foreign) rows carry it in the "
                        "command; mcolor|two_plots|2|bogus-bogus is two "
                        "plots of two y); textbox: <options, blanks "
                        "removed>|<place> (one, by2 = by(foreign) beside "
                        "them); bytext: <by() sub-options, blanks "
                        "removed>|<by2 = by(foreign, ...) or by5 = "
                        "by(rep78, ...)>",
                "notes": "every (note: line twoway prints, in order, "
                         "as printed"}
with open(G("ZN_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZN_OUT"), sum(len(v) for k, v in out.items()
                                  if k != "_meta"), "probes")
end
