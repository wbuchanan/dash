*! extract_recast_flag_truth.do -- D80 batch 8: what a recast() name
*! reached through its class's flag names draws, for BUGS.md "recast() with
*! a flag name taken and another name kept draws that name's own picture;
*! twoway draws another".
*!
*! A value of several words is read by the class's flag names (dash.ado
*! _dash_recast_opt; note_repeat_truth.json recast): rline yl yh weight,
*! recast(rbar rline) takes rline as a flag and draws rbar.  twoway draws
*! that rbar, and a name reached by a flag's abbreviation alone (scatter
*! recast(b), pcspike recast(pcar)), unlike the name's own picture.  Each
*! probe is drawn beside the pictures it may equal: the name's own and the
*! name under pstyle(p#), so the diff names what the taken flag changes.
*!
*! For each probe: the command, twoway's rc, its first error line when it
*! refuses, every "(note:" line it prints, and equal_to, the base probe
*! whose SVG equals the probe's (its <desc> and per-export ids aside), or
*! "".  A bar probe also carries outline_w, the stroke width of its first
*! bar outline, and lo, the data value at the low end of the bar axis's
*! data area (the plot region less the margin the axis's top tick leaves,
*! 5,000 on weight); a pc probe carries barb, the median length of its
*! arrowheads' barbs, and heads, how many barbs it strokes.  Lengths are
*! the SVG's units (5400 by 3240).
*!
*! Output: test/fixtures/recast_flag_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_recast_flag_truth.do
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
mata: st_local("_zf_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zf_bad' {
    display as error "extract_recast_flag_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zf_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zf_rc' | _rc {
    local _zf_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_recast_flag_truth.do: `_zf_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZF_REPO "`repo'"
global ZF_OUT "${ZF_REPO}/test/fixtures/recast_flag_truth.json"

local work "`c(tmpdir)'dash_recast_flag_probe"
capture mkdir "`work'"
global ZF_WORK "`work'"

quietly shell git -C "${ZF_REPO}" rev-parse HEAD > "${ZF_WORK}/git_head.txt"
global ZF_VERSION "`c(stata_version)'"
global ZF_BORN "`c(born_date)'"
global ZF_WHEN "`c(current_date)' `c(current_time)'"

* _zf_probe <id> <kind> <command>: one twoway command, its log and, when
* it draws, its SVG.  <kind> is bar, barh (a turned bar), pc or -.
capture program drop _zf_probe
program define _zf_probe
    gettoken id 0 : 0
    gettoken kind 0 : 0
    local cmd `"`0'"'
    local n = ${ZF_N} + 1
    global ZF_N `n'
    global ZF_K_`n' "`id'"
    global ZF_T_`n' "`kind'"
    global ZF_C_`n' `"`cmd'"'
    capture graph drop _all
    quietly log using "${ZF_WORK}/p`n'.log", replace text name(zf)
    capture noisily twoway `cmd' name(zo, replace)
    global ZF_RC_`n' = _rc
    quietly log close zf
    if !${ZF_RC_`n'} {
        quietly capture graph export "${ZF_WORK}/p`n'.svg", name(zo) replace as(svg)
    }
    capture graph drop _all
end
global ZF_N 0

sysuse auto, clear
gen yl = mpg - 1
gen yh = mpg + 1

* ---- The bases: each name's own picture and the name under pstyle(p#).
_zf_probe base-rbar bar rbar yl yh weight,
_zf_probe base-rbar-p1 bar rbar yl yh weight, pstyle(p1)
_zf_probe base-rl-bar bar rline yl yh weight, recast(bar)
_zf_probe base-rl-bar-p1 bar rline yl yh weight, recast(bar) pstyle(p1)
foreach t in rcap line rarea rspike scatter {
    _zf_probe base-rl-`t' - rline yl yh weight, recast(`t')
}
_zf_probe base-rbar-h-p1 barh rbar yl yh weight, horizontal pstyle(p1)
_zf_probe base-m2-rbar-p2 bar (scatter mpg weight) (rbar yl yh weight, pstyle(p2)),
_zf_probe base-bar bar bar mpg weight,
_zf_probe base-bar-p1 bar bar mpg weight, pstyle(p1)
_zf_probe base-pcspike pc pcspike mpg weight trunk turn,
foreach t in pcarrow pcbarrow {
    _zf_probe base-`t' pc `t' mpg weight trunk turn,
    _zf_probe base-`t'-p1 pc `t' mpg weight trunk turn, pstyle(p1)
}
_zf_probe base-m2-pcarrow-p2 pc (scatter mpg weight) (pcarrow mpg weight trunk turn, pstyle(p2)),
_zf_probe base-pcarrowi pc pcarrowi 20 2000 30 4000,
_zf_probe base-pcarrowi-p1 pc pcarrowi 20 2000 30 4000, pstyle(p1)

* ---- A flag taken beside a kept name, on the range source.
foreach v in "rbar rline" "rline rbar" "rline bar" "rconnected rbar" "rscatter bar" "rline rcap" "rline line" "rline rarea" "rline rspike" "rline scatter" {
    local id = subinstr("`v'", " ", "-", .)
    local k = cond(inlist("`v'", "rbar rline", "rline rbar", "rline bar", "rconnected rbar", "rscatter bar"), "bar", "-")
    _zf_probe rl-`id' `k' rline yl yh weight, recast(`v')
}
_zf_probe rb-rline-rbar bar rbar yl yh weight, recast(rline rbar)
_zf_probe rl-rbar-rline-h barh rline yl yh weight, recast(rbar rline) horizontal
_zf_probe m2-rbar-rline bar (scatter mpg weight) (rline yl yh weight, recast(rbar rline)),

* ---- On the yx source: an abbreviation of bar, and a flag beside bar.
_zf_probe sc-b bar scatter mpg weight, recast(b)
_zf_probe sc-line-bar-bar bar scatter mpg weight, recast(line bar bar)

* ---- On the pc source: a flag beside a kept name, and abbreviations.
foreach v in "pcarrow pcarrow" "pcarrow pcarrow pcspike" "pcspike pcarrow pcarrow" "pcbarrow pcbarrow" "pcspike pcspike" "pcar" "pcarr" "pcbar" "pcbarr" {
    local id = subinstr("`v'", " ", "-", .)
    _zf_probe pc-`id' pc pcspike mpg weight trunk turn, recast(`v')
}
_zf_probe pca-pcarrow-pcarrow pc pcarrow mpg weight trunk turn, recast(pcarrow pcarrow)
_zf_probe m2-pcarrow-pcarrow pc (scatter mpg weight) (pcspike mpg weight trunk turn, recast(pcarrow pcarrow)),
_zf_probe pci-pcarrow-pcarrow pc pci 20 2000 30 4000, recast(pcarrow pcarrow)

* ---- The bar options under a flag: refused, as on the flag's source.
_zf_probe ref-rl-rbar-rline-barwidth - rline yl yh weight, recast(rbar rline) barwidth(20)
_zf_probe ref-rl-rbar-rline-barw - rline yl yh weight, recast(rbar rline) barw(20)
_zf_probe ref-rl-rline-bar-barwidth - rline yl yh weight, recast(rline bar) barwidth(20)
_zf_probe ref-rl-rline-bar-base - rline yl yh weight, recast(rline bar) base(10)
_zf_probe ref-sc-b-barwidth - scatter mpg weight, recast(b) barwidth(20)
_zf_probe ref-sc-b-base - scatter mpg weight, recast(b) base(10)
_zf_probe ref-sc-line-bar-bar-base - scatter mpg weight, recast(line bar bar) base(10)
_zf_probe ref-sc-b-base-barwidth - scatter mpg weight, recast(b) base(10) barwidth(20)
_zf_probe ref-sc-b-barwidth-base - scatter mpg weight, recast(b) barwidth(20) base(10)
_zf_probe ok-sc-bar-barwidth - scatter mpg weight, recast(bar) barwidth(20)
_zf_probe ok-rl-rbar-barwidth - rline yl yh weight, recast(rbar) barwidth(20)
_zf_probe ok-pc-pcarrow-pcarrow-barbsize - pcspike mpg weight trunk turn, recast(pcarrow pcarrow) barbsize(2)

capture graph drop _all

python:
import json
import math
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


_F = r"([-0-9.]+)"


def bar_numbers(text, turned):
    """outline_w and lo of a bar picture (see the header).  The bar axis's
    ticks are its short black tick lines (2,000 to 5,000 on weight),
    read across the axis: vertical lines below a bar, level ones beside a
    turned bar."""
    m = re.search(r'<rect x="[-0-9.]+" y="[-0-9.]+" width="[-0-9.]+" '
                  r'height="[-0-9.]+" style="fill:none;stroke:#(?!FFFFFF)'
                  r'[0-9A-F]{6};stroke-width:' + _F + '"/>', text)
    rects = re.findall(r'<rect x="' + _F + '" y="' + _F + '" width="' + _F
                       + '" height="' + _F + '" style="fill:#FFFFFF"/>', text)
    # The plot region: the second white fill (the first is the graph's).
    reg = [float(v) for v in rects[1]] if len(rects) > 1 else None
    ticks = []
    for a, b, c, d in re.findall(r'<line x1="' + _F + '" y1="' + _F
                                 + '" x2="' + _F + '" y2="' + _F
                                 + '" style="stroke:#000000;', text):
        a, b, c, d = map(float, (a, b, c, d))
        if math.hypot(c - a, d - b) > 100:
            continue
        if not turned and a == c:
            ticks.append(a)
        elif turned and b == d:
            ticks.append(b)
    lo = None
    if reg is not None and len(ticks) == 4:
        if not turned:
            p2, p5 = min(ticks), max(ticks)
            s = (p5 - p2) / 3000.0
            m_hi = reg[0] + reg[2] - p5
            lo = 2000.0 + ((reg[0] + m_hi) - p2) / s
        else:
            # Turned: weight runs up the y axis, 5,000 at the top.
            p2, p5 = max(ticks), min(ticks)
            s = (p2 - p5) / 3000.0
            m_hi = p5 - reg[1]
            lo = 2000.0 + (p2 - (reg[1] + reg[3] - m_hi)) / s
    return {"outline_w": float(m.group(1)) if m else None,
            "lo": round(lo, 2) if lo is not None else None}


def pc_numbers(text):
    """barb and heads of a pc picture (see the header)."""
    bb = [tuple(map(float, g)) for g in re.findall(
        r'<line x1="' + _F + '" y1="' + _F + '" x2="' + _F + '" y2="' + _F
        + '" stroke-linecap="round"', text)]
    ls = sorted(math.hypot(c - a, d - b) for a, b, c, d in bb)
    return {"barb": round(ls[len(ls) // 2], 2) if ls else None,
            "heads": len(ls)}


work = G("ZF_WORK")
out = {"probes": {}}
bodies = {}
for q in range(1, int(G("ZF_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZF_RC_%d" % q))
    row = {"cmd": G("ZF_C_%d" % q).strip(), "rc": rc,
           "message": first_error(lines) if rc else "",
           "notes": [s for s in lines if s.startswith("(note:")]}
    key = G("ZF_K_%d" % q)
    kind = G("ZF_T_%d" % q)
    svg = os.path.join(work, "p%d.svg" % q)
    b = body(svg) if not rc else None
    bodies[key] = b
    if b is not None and kind in ("bar", "barh"):
        row.update(bar_numbers(b, kind == "barh"))
    elif b is not None and kind == "pc":
        row.update(pc_numbers(b))
    out["probes"][key] = row
    for p in (svg, path):
        try:
            os.remove(p)
        except OSError:
            pass
bases = sorted(k for k in out["probes"] if k.startswith("base-"))
for k, row in out["probes"].items():
    row["equal_to"] = ""
    if bodies.get(k) is None:
        continue
    for bk in bases:
        if bk != k and bodies.get(bk) == bodies[k]:
            row["equal_to"] = bk
            break
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZF_VERSION"), "born_date": G("ZF_BORN"),
                "dash_commit": commit, "extracted": G("ZF_WHEN"),
                "source": "scripts/extract_recast_flag_truth.do",
                "scheme": "stcolor",
                "keys": "probes: base-<picture> (a name's own picture, "
                        "and under pstyle(p#)), rl-/rb-/sc-/pc-/pca-/pci-/"
                        "m2-<source>-<words> (a name reached through the "
                        "class's flags), ref-/ok- (the bar options under a "
                        "flag)",
                "notes": "every (note: line twoway prints, in order; "
                         "equal_to: the base probe whose SVG equals the "
                         "probe's, <desc> and ids aside; outline_w and lo "
                         "(bar), barb and heads (pc) in SVG units of a "
                         "5400 by 3240 graph"}
with open(G("ZF_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZF_OUT"), len(out["probes"]), "probes")
end
