*! extract_note_repeat_truth.do -- D80 batches 7 and 8: twoway's notes for four
*! BUGS.md entries, their words, their count and the rc:
*!   layout  "On scatteri without marker labels, mlabalignment(bogus)
*!           prints no note; twoway prints its class note": the label
*!           layout words on scatteri, pci and pcarrowi, labels in the
*!           list or none;
*!   recast  "recast() of two or more pc or rp names: twoway runs the
*!           names together in its note; dash names them apart": a value
*!           of several words on the pc, rp and range sources, with the
*!           base picture each draws (equal_to);
*!   msize   "msize() with a word twoway does not know on a marker type
*!           prints dash's own words; twoway names the class symbolsize":
*!           the sizes the tests pin (HUGE, 1e400, inf, nan, -inf) and a
*!           few more, on marker types;
*!   repeat  "Under by() and with several plots, dash prints a note once
*!           per graph; twoway prints it once per panel and once per
*!           plot": each note family on one plot, two y, two plots, two
*!           and five by() panels, and two plots under by(); one
*!           panel and a Total panel (D80 batch 8);
*!   order   the same entry (D80 batch 8): the notes of several families
*!           together, in the order twoway prints them.
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, and every "(note:" line it prints, in order, as printed (a
*! continuation line joined to the one before it); for the recast probes
*! also equal_to, the base probe whose SVG equals the probe's (its <desc>
*! and per-export ids aside), or "".
*!
*! Output: test/fixtures/note_repeat_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_note_repeat_truth.do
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
    display as error "extract_note_repeat_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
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
    display as error `"extract_note_repeat_truth.do: `_zn_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZR_REPO "`repo'"
global ZR_OUT "${ZR_REPO}/test/fixtures/note_repeat_truth.json"

local work "`c(tmpdir)'dash_note_repeat_probe"
capture mkdir "`work'"
global ZR_WORK "`work'"

quietly shell git -C "${ZR_REPO}" rev-parse HEAD > "${ZR_WORK}/git_head.txt"
global ZR_VERSION "`c(stata_version)'"
global ZR_BORN "`c(born_date)'"
global ZR_WHEN "`c(current_date)' `c(current_time)'"

* _zr_probe <section> <id> <svg 0/1> <command>: one twoway command, its
* log and (svg 1) its SVG.
capture program drop _zr_probe
program define _zr_probe
    gettoken sec 0 : 0
    gettoken id 0 : 0
    gettoken svg 0 : 0
    local cmd `"`0'"'
    local n = ${ZR_N} + 1
    global ZR_N `n'
    global ZR_S_`n' "`sec'"
    global ZR_K_`n' "`id'"
    global ZR_C_`n' `"`cmd'"'
    global ZR_V_`n' "`svg'"
    capture graph drop _all
    quietly log using "${ZR_WORK}/p`n'.log", replace text name(zr)
    capture noisily twoway `cmd' name(zo, replace)
    global ZR_RC_`n' = _rc
    quietly log close zr
    if `svg' & !${ZR_RC_`n'} {
        quietly capture graph export "${ZR_WORK}/p`n'.svg", name(zo) replace as(svg)
    }
    capture graph drop _all
end
global ZR_N 0

sysuse auto, clear
gen yl = mpg - 1
gen yh = mpg + 1

* ---- layout: scatteri, pci and pcarrowi, labels in the list or none.
foreach t in scatteri pci pcarrowi {
    if "`t'" == "scatteri" {
        local bare "scatteri 20 2000 25 3000,"
        local lab `"scatteri 20 2000 "A" 25 3000 "B","'
    }
    else {
        local bare "`t' 20 2000 30 4000,"
        local lab `"`t' 20 2000 30 4000 "A","'
    }
    foreach o in mlabalignment(bogus) mlabalignment(t) mlabalignment(BOTTOM) mlabalignment(top) mlabjustification(bogus) mlabjustification(l) mlabjustification(Right) mlabjustification(right) {
        _zr_probe layout `t'|bare|`o' 0 `bare' `o'
        _zr_probe layout `t'|lab|`o' 0 `lab' `o'
    }
    _zr_probe layout `t'|bare|both 0 `bare' mlabalignment(bogus) mlabjustification(bogus)
}
* The order of the two class lines off the immediate types.
_zr_probe layout scatter|bare|both 0 scatter mpg weight, mlabalignment(bogus) mlabjustification(bogus)
_zr_probe layout scatter|lab|both 0 scatter mpg weight, mlabel(make) mlabalignment(bogus) mlabjustification(bogus)

* ---- recast: several words on the pc, rp and range sources.
* The base pictures first.
foreach t in pcspike pccapsym pcarrow pcbarrow pcscatter {
    _zr_probe recast base-`t' 1 `t' mpg weight trunk turn,
}
foreach t in rpcap rpspike {
    _zr_probe recast base-`t' 1 `t' yl yh mpg weight,
}
foreach t in rline rbar rspike {
    _zr_probe recast base-`t' 1 `t' yl yh weight,
}
_zr_probe recast base-line 1 line yl weight,
_zr_probe recast base-bar 1 bar yl weight,
foreach t in pci pcarrowi {
    _zr_probe recast base-`t' 1 `t' 20 2000 30 4000,
}
_zr_probe recast base-pci-arrow 1 pci 20 2000 30 4000, recast(pcarrow)
* Each source drawn as one other name, the pictures the words reach.
foreach t in pccapsym pcarrow pcbarrow pcscatter {
    _zr_probe recast base-pcspike-as-`t' 1 pcspike mpg weight trunk turn, recast(`t')
}
_zr_probe recast base-pcarrow-as-pcspike 1 pcarrow mpg weight trunk turn, recast(pcspike)
_zr_probe recast base-rpcap-as-rpspike 1 rpcap yl yh mpg weight, recast(rpspike)
_zr_probe recast base-rpspike-as-rpcap 1 rpspike yl yh mpg weight, recast(rpcap)
foreach t in rbar rcap bar line rconnected rscatter rarea {
    _zr_probe recast base-rline-as-`t' 1 rline yl yh weight, recast(`t')
}
_zr_probe recast base-pci-scatter 1 pci 20 2000 30 4000, recast(pcscatter)
* Every pair of the five pc names, both orders, on pcspike.
local pcn pcspike pccapsym pcarrow pcbarrow pcscatter
foreach a of local pcn {
    foreach b of local pcn {
        if "`a'" == "`b'" continue
        _zr_probe recast pc-`a'-`b' 1 pcspike mpg weight trunk turn, recast(`a' `b')
    }
}
foreach v in "pca pcspike" "pcs pcarrow" "pcline pcbarrow" "pcbarrow pcline" "pcl pcspike" "pcli pcspike" "pcba pcspike" "pcbar pcspike" "pccaps pcspike" "pccap pcspike" "pcsca pcarrow" "pcspik pcarrow" "pcarr pcspike" "pcarrow pcbarrow pcline pcspike pccapsym pcscatter" "pcspike pcspike" "pcarrow pcspike pcspike" "pcca pcsc" "pcca pcspike" "bogus other" "pcarrow bogus other" "PCARROW pcspike" "pcarrow pcspike pcscatter" "pcscatter pcarrow pcspike" "pcarrow pcarrow" "pcarrow pcarrow pcspike" "pcspike pcarrow pcarrow" "pcarrow bogus" "bogus pcarrow" "pcarrow pcspike bogus" "pcar pcsp" "pcsp pcar" "pcarrow pcline" "pcline pcspike" "pcsc pcca" "pcbarrow pcbarrow" {
    local id = subinstr("`v'", " ", "-", .)
    _zr_probe recast pc-`id' 1 pcspike mpg weight trunk turn, recast(`v')
}
_zr_probe recast pcarrow-pcarrow-pcspike 1 pcarrow mpg weight trunk turn, recast(pcarrow pcspike)
_zr_probe recast pci-pcarrow-pcspike 1 pci 20 2000 30 4000, recast(pcarrow pcspike)
_zr_probe recast pci-pcspike-pcscatter 1 pci 20 2000 30 4000, recast(pcspike pcscatter)
_zr_probe recast pcarrowi-pcarrow-pcspike 1 pcarrowi 20 2000 30 4000, recast(pcarrow pcspike)
* rp: rpcap and rpspike.
foreach v in "rpspike rpspike" "rpcap rpspike rpspike" "rpcap rpcap rpcap" "bogus other" "rpcap bogus other" "rpcap rpspike" "rpspike rpcap" "rpcap rpcap" "rpcap rpcap rpspike" "rpspike rpspike rpcap" "rpcap bogus" "bogus rpcap" "rpca rpspi" "rpspi rpca" "rpcap rpspike bogus" {
    local id = subinstr("`v'", " ", "-", .)
    _zr_probe recast rp-`id' 1 rpcap yl yh mpg weight, recast(`v')
}
_zr_probe recast rps-rpcap-rpspike 1 rpspike yl yh mpg weight, recast(rpcap rpspike)
* rline: range and yx names together (the entry's two silent ones).
foreach v in "rsc rcap" "rs rcap" "rco rcap" "rc rcap" "rbar rline" "rline bar" "rline rbar" "rbar rcap" "rcap rbar" "line bar" "rline rline rbar" "rscatter rcap" "rconnected rcap" "rarea rcap" "rspike rcap" "rcapsym rcap" "rline rcap" "rcap rline" "rline rconnected" "rconnected rline" "rline rscatter" "rscatter rconnected" "rline rline" "rl rcap" "rli rcap" "rlin rcap" "rline rline rline" "rline bogus" "rline rcap rbar" "rbar rline rcap" "rline line" "rline sc" "rline scatter" {
    local id = subinstr("`v'", " ", "-", .)
    _zr_probe recast rl-`id' 1 rline yl yh weight, recast(`v')
}

* ---- msize: the sizes the tests pin and a few more, on marker types.
foreach o in HUGE 1e400 inf nan -inf bogus abc Large 4PT *abc "bogus other" {
    local id = subinstr("`o'", " ", "-", .)
    _zr_probe msize scatter|`id' 0 scatter mpg weight, msize(`o')
}
foreach t in connected rcapsym pcarrow pcscatter dot {
    foreach o in HUGE 1e400 inf {
        if inlist("`t'", "connected", "dot") local a "`t' mpg weight,"
        else if "`t'" == "rcapsym" local a "rcapsym yl yh weight,"
        else local a "`t' mpg weight trunk turn,"
        _zr_probe msize `t'|`o' 0 `a' msize(`o')
    }
}
* The marker each draws (its first circle's radius in the SVG).
foreach o in "" medium 1e400 . *1e400 0 HUGE {
    local id = cond("`o'" == "", "default", "`o'")
    local mo = cond("`o'" == "", "", "msize(`o')")
    _zr_probe msize pic|`id' 1 scatter mpg weight in 1/3, `mo'
}
_zr_probe msize scatteri|HUGE 0 scatteri 20 2000, msize(HUGE)
_zr_probe msize scatteri|inf 0 scatteri 20 2000, msize(inf)
_zr_probe msize line|HUGE 0 line mpg weight, msize(HUGE)
_zr_probe msize line|inf 0 line mpg weight, msize(inf)

* ---- repeat: each note family in six places.
* The plot options, on scatter (line for the line's own options).
foreach o in lalign(bogus) mlalign(bogus) dlalign(bogus) mcolor(bogus) msize(bogus) lstyle(bogus) mstyle(bogus) msymbol(bogus) mlabalignment(bogus) connect(bogus) recast(bogus) lcolor(bogus) lwidth(bogus) lpattern(bogus) mlabcolor(bogus) mlabsize(bogus) mlabposition(13) {
    if inlist("`o'", "lcolor(bogus)", "lwidth(bogus)", "lpattern(bogus)") local t line
    else local t scatter
    local s ""
    if "`t'" == "line" local s "sort"
    local ml ""
    if inlist("`o'", "mlabcolor(bogus)", "mlabsize(bogus)", "mlabposition(13)") local ml "mlabel(rep78)"
    _zr_probe repeat `o'|one 0 `t' mpg weight, `s' `ml' `o'
    _zr_probe repeat `o'|two_y 0 `t' mpg trunk weight, `s' `ml' `o'
    _zr_probe repeat `o'|two_plots 0 (`t' mpg weight, `s' `ml' `o') (`t' trunk weight, `s' `ml' `o'),
    _zr_probe repeat `o'|by2 0 `t' mpg weight, by(foreign) `s' `ml' `o'
    _zr_probe repeat `o'|by5 0 `t' mpg weight, by(rep78) `s' `ml' `o'
    _zr_probe repeat `o'|by2_two_plots 0 (`t' mpg weight, `s' `ml' `o') (`t' trunk weight, `s' `ml' `o'), by(foreign)
}
* One plot of two: the note on the second plot alone.
_zr_probe repeat lalign(bogus)|second_only 0 (scatter mpg weight) (scatter trunk weight, lalign(bogus)),
_zr_probe repeat lalign(bogus)|by2_second_only 0 (scatter mpg weight) (scatter trunk weight, lalign(bogus)), by(foreign)
* A Total panel, and two plots with one colour two options name.
_zr_probe repeat lalign(bogus)|by2_total 0 scatter mpg weight, by(foreign, total) lalign(bogus)
_zr_probe repeat mcolor_lcolor|two_plots 0 (scatter mpg weight, mcolor(bogus)) (line mpg weight, sort lcolor(bogus)),
* An area style on two area plots.
_zr_probe repeat astyle(bogus)|one 0 area mpg weight, sort astyle(bogus)
_zr_probe repeat astyle(bogus)|two_plots 0 (area mpg weight, sort astyle(bogus)) (area trunk weight, sort astyle(bogus)),
* The graph options.
foreach o in "legend(ring(x))" "title(T, position(13))" "xlabel(, labcolor(bogus))" "plotregion(color(bogus))" "graphregion(color(bogus))" "xtitle(X, color(bogus))" "legend(color(bogus))" "note(N, size(bogus))" "plotregion(margin(bogus))" {
    local id : subinstr local o " " "", all
    _zr_probe repeat `id'|one 0 scatter mpg weight, `o'
    _zr_probe repeat `id'|two_plots 0 (scatter mpg weight) (scatter trunk weight), `o'
    _zr_probe repeat `id'|by2 0 scatter mpg weight, by(foreign) `o'
    _zr_probe repeat `id'|by5 0 scatter mpg weight, by(rep78) `o'
}
* by()'s own legend(), title() and note().
_zr_probe repeat by_legend_ring|by2 0 scatter mpg weight, by(foreign, legend(ring(x)))
_zr_probe repeat by_legend_ring|by5 0 scatter mpg weight, by(rep78, legend(ring(x)))
_zr_probe repeat by_title_pos|by2 0 scatter mpg weight, by(foreign, title(T, position(13)))
_zr_probe repeat by_note_size|by2 0 scatter mpg weight, by(foreign, note(N, size(bogus)))

* ---- D80 batch 8: the notes dash.ado prints as it parses, on one
* panel (the if keeps one by() group) and with a Total panel; the
* legend's position() beside its ring(); by()'s own legend() keys.
foreach o in connect(bogus) recast(bogus) mlabalignment(bogus) {
    _zr_probe repeat `o'|by1 0 scatter mpg weight if foreign, by(foreign) `o'
    _zr_probe repeat `o'|by2_total 0 scatter mpg weight, by(foreign, total) `o'
}
foreach o in "legend(ring(x))" "title(T, position(13))" "legend(position(13))" {
    local id : subinstr local o " " "", all
    if "`o'" == "legend(position(13))" {
        _zr_probe repeat `id'|one 0 scatter mpg weight, `o'
        _zr_probe repeat `id'|two_plots 0 (scatter mpg weight) (scatter trunk weight), `o'
        _zr_probe repeat `id'|by2 0 scatter mpg weight, by(foreign) `o'
        _zr_probe repeat `id'|by5 0 scatter mpg weight, by(rep78) `o'
    }
    _zr_probe repeat `id'|by1 0 scatter mpg weight if foreign, by(foreign) `o'
    _zr_probe repeat `id'|by2_total 0 scatter mpg weight, by(foreign, total) `o'
}
_zr_probe repeat by_legend_ring|by2_total 0 scatter mpg weight, by(foreign, total legend(ring(x)))
_zr_probe repeat by_legend_pos|by2 0 scatter mpg weight, by(foreign, legend(position(13)))
_zr_probe repeat by_legend_ring_pos|by2 0 scatter mpg weight, by(foreign, legend(ring(x) position(13)))

* ---- order: the notes of several families together, in the order
* twoway prints them (D80 batch 8): each by() panel's in turn, by()'s
* own last; and on one graph, for the order within a panel.
_zr_probe order one|connect_lalign 0 scatter mpg weight, connect(bogus) lalign(bogus)
_zr_probe order one|all 0 scatter mpg weight, legend(ring(x)) title(T, position(13)) connect(bogus) mlabalignment(bogus) recast(bogus) lalign(bogus) note(N, size(bogus))
_zr_probe order one|two_y 0 scatter mpg trunk weight, recast(bogus) lalign(bogus) connect(bogus bogus) mlabalignment(bogus)
_zr_probe order one|titles 0 scatter mpg weight, legend(position(13) ring(x)) title(T, orientation(bogus) position(13)) subtitle(S, position(14)) lalign(bogus)
_zr_probe order by2|connect_lalign 0 scatter mpg weight, by(foreign) connect(bogus) lalign(bogus)
_zr_probe order by2|all 0 scatter mpg weight, by(foreign) legend(ring(x)) title(T, position(13)) connect(bogus) mlabalignment(bogus) recast(bogus) lalign(bogus) note(N, size(bogus))
_zr_probe order by2|two_y 0 scatter mpg trunk weight, by(foreign) recast(bogus) connect(bogus bogus)
_zr_probe order by2|two_plots 0 (scatter mpg weight, connect(bogus)) (scatter trunk weight, recast(bogus) lalign(bogus)), by(foreign) title(T, position(13))
_zr_probe order by5|mlab_ring 0 scatter mpg weight, by(rep78) mlabalignment(bogus) legend(ring(x))
_zr_probe order by2_total|parse 0 scatter mpg weight, by(foreign, total) connect(bogus) title(T, position(13)) legend(ring(x)) recast(bogus) mlabalignment(bogus)
_zr_probe order by2|by_ring 0 scatter mpg weight, by(foreign, legend(ring(x))) connect(bogus) lalign(bogus)
_zr_probe order by2_total|by_ring 0 scatter mpg weight, by(foreign, total legend(ring(x))) lalign(bogus)
_zr_probe order by2|by_ring_pos 0 scatter mpg weight, by(foreign, legend(ring(x) position(13))) title(T, position(13))
* A refusal while the first panel is drawn: its notes, then the error.
_zr_probe order by2|refused 0 scatter mpg weight, by(foreign) connect(bogus) title(T, ring(x))
* D80 batch 16 (BUGS.md "Within a graph dash prints its notes in another
* order than twoway"): the notes dash reads as it parses, without one
* drawn: a plot's y in turn, recast()'s pair, the label layout's line,
* connect()'s, then cmissing()'s; the titles in their two rounds, typed in
* another order, with an edge title; and a title refused after another's
* position().
_zr_probe order one|parse_two_y 0 scatter mpg trunk weight, connect(bogus bogus) mlabalignment(bogus) recast(bogus)
_zr_probe order one|parse_cmissing 0 scatter mpg trunk weight, cmissing(bogus bogus) connect(bogus bogus) recast(bogus)
_zr_probe order one|titles4 0 scatter mpg weight, title(T, position(13)) subtitle(S, position(14)) note(N, position(15)) caption(C, position(16))
_zr_probe order one|titles_orient 0 scatter mpg weight, title(T, orientation(other) position(13)) note(N, position(15) orientation(bogus))
_zr_probe order one|titles_edge 0 scatter mpg weight, l1title(L, position(17)) title(T, position(13)) caption(C, position(16))
_zr_probe order one|titles_refused 0 scatter mpg weight, title(T, position(13)) subtitle(S, position(14) ring(x))
_zr_probe order one|titles_edge_last 0 scatter mpg weight, title(T, position(13)) b2title(B, position(17)) l1title(L, orientation(bogus) position(18))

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


work = G("ZR_WORK")
out = {"layout": {}, "recast": {}, "msize": {}, "repeat": {}, "order": {}}
bodies = {}
for q in range(1, int(G("ZR_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZR_RC_%d" % q))
    row = {"cmd": G("ZR_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    sec = G("ZR_S_%d" % q)
    key = G("ZR_K_%d" % q)
    out[sec][key] = row
    if G("ZR_V_%d" % q) == "1":
        svg = os.path.join(work, "p%d.svg" % q)
        bodies[key] = body(svg) if not rc else None
        try:
            os.remove(svg)
        except OSError:
            pass
    try:
        os.remove(path)
    except OSError:
        pass
for k in out["msize"]:
    if k.startswith("pic|"):
        b = bodies.get(k) or ""
        m = re.search(r"<circle[^>]*?\br=\"([0-9.eE+-]+)\"", b)
        out["msize"][k]["circle_r"] = float(m.group(1)) if m else None
        out["msize"][k]["circles"] = len(re.findall(r"<circle[\s>/]", b))
# The plain bases first (a source drawn as itself), then the sources
# drawn as one other name; a base is compared with the others only.
bases = sorted((k for k in out["recast"] if k.startswith("base-")),
               key=lambda k: ("-as-" in k, k))
for k, row in out["recast"].items():
    b = bodies.get(k)
    row["equal_to"] = ""
    if b is None:
        continue
    for bk in bases:
        if bk != k and bodies.get(bk) == b:
            row["equal_to"] = bk
            break
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZR_VERSION"), "born_date": G("ZR_BORN"),
                "dash_commit": commit, "extracted": G("ZR_WHEN"),
                "source": "scripts/extract_note_repeat_truth.do",
                "scheme": "stcolor",
                "keys": "layout: <type>|<bare or lab>|<option>; recast: "
                        "base-<type> (the pictures) and <source>-<words>; "
                        "msize: <type>|<value>; repeat: <option>|<place> "
                        "(one, two_y, two_plots, by2 = by(foreign), "
                        "by5 = by(rep78), by2_two_plots, second_only, "
                        "by2_total = by(foreign, total), by1 = by(foreign) "
                        "if foreign); order: <place>|<families> (the notes "
                        "of several families in twoway's order)",
                "notes": "every (note: line twoway prints, in order, "
                         "as printed; equal_to: the base probe whose SVG "
                         "equals the probe's, <desc> and ids aside"}
with open(G("ZR_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZR_OUT"), sum(len(v) for k, v in out.items()
                                  if k != "_meta"), "probes")
end
