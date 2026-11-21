*! extract_legend_column_truth.do -- S3 batch 5 (BUGS.md "Under scale(2),
*! twoway widens the plot column leftward for a legend wider than the
*! plot; dash's plot region keeps its linear inset"): measure how twoway
*! lays out the graph's columns when a legend under (or over) the plot is
*! wider than the plot column leaves it -- a second y axis on the right,
*! no y title, horizontal y labels and a legend above, each at scale(1)
*! (natural) and scale(2) (too wide), and three keys of 20 and 40 a's in
*! one row.  legend_box_truth.json sb_* holds the plain rows.  twoway only: the output is the same before and after
*! dash changes.
*!
*! Output: test/fixtures/legend_column_truth.json
*!
*! Run through the slot wrapper only:
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_legend_column_truth.do
*!
*! (Built on scripts/extract_legend_box_truth.do's probe and reader.)
*! The git commit is read from a file `shell' wrote, never with shell=True.
*! Each row records the command twoway ran, its rc, every line it printed,
*! and (when it drew) every text and rect of its SVG export, numbers
*! included, and the plot region's box.


clear all
set more off
set linesize 200

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_lc_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_lc_bad' {
    display as error "extract_legend_column_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _lc_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_lc_rc' | _rc {
    local _lc_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_legend_column_truth.do: `_lc_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global LC_REPO "`repo'"
global LC_OUT "${LC_REPO}/test/fixtures/legend_column_truth.json"

local work "`c(tmpdir)'dash_legend_column_probe"
capture mkdir "`work'"
global LC_WORK "`work'"

quietly shell git -C "${LC_REPO}" rev-parse HEAD > "${LC_WORK}/git_head.txt"
global LC_VERSION "`c(stata_version)'"
global LC_BORN "`c(born_date)'"
global LC_WHEN "`c(current_date)' `c(current_time)'"

sysuse auto, clear
global LC_KEYS ""
global LC_N 0

* _lc_run key scheme cmd: run cmd under scheme, logging what it prints,
* and export the SVG when it draws.
capture program drop _lc_run
program define _lc_run
    args key scheme cmd
    global LC_N = ${LC_N} + 1
    local f "f${LC_N}"
    global LC_F_`key' "`f'"
    set scheme `scheme'
    capture graph drop u53c
    capture log close lcr
    quietly log using "${LC_WORK}/r_`f'.log", text replace name(lcr)
    capture noisily `macval(cmd)'
    local rc = _rc
    quietly log close lcr
    global LC_R_`key' "`rc'"
    global LC_S_`key' "`scheme'"
    global LC_C_`key' `"`macval(cmd)'"'
    global LC_KEYS "${LC_KEYS} `key'"
    capture erase "${LC_WORK}/`f'.svg"
    if !`rc' {
        quietly graph export "${LC_WORK}/`f'.svg", replace
    }
end

local N "name(u53c, replace)"
local SB `"twoway (scatter mpg weight) (lfit mpg weight), title("T") subtitle("S") xtitle("X") note("N")"'
local Y2 `"twoway (scatter mpg weight) (lfit mpg weight, yaxis(2)), title("T") subtitle("S") ytitle("Y") ytitle("Y2", axis(2)) xtitle("X") note("N")"'
foreach k in 1 2 {
    _lc_run y2_`k' s2color `"`Y2' scale(`k') `N'"'
    _lc_run noyt_`k' s2color `"`SB' ytitle("") scale(`k') `N'"'
    _lc_run yh_`k' s2color `"`SB' ytitle("Y") ylabel(, angle(0)) scale(`k') `N'"'
    _lc_run above_`k' s2color `"`SB' ytitle("Y") legend(pos(12)) scale(`k') `N'"'
}
* S3 batch 15 (the entry's residual: a second y axis's title under a
* legend wider than the plot): the y axis alone on the right
* (yscale(alt)), both axes on the left (yscale(alt axis(2))), the two
* swapped, and the second axis under stcolor with the legend below in
* one row (stcolor's own is beside the plot, and one column below it is
* narrower than the plot at scale(2); its plot region is gone at 3).
foreach k in 1 2 {
    _lc_run alt_`k' s2color `"`SB' ytitle("Y") yscale(alt) scale(`k') `N'"'
    _lc_run y2l_`k' s2color `"`Y2' yscale(alt axis(2)) scale(`k') `N'"'
    _lc_run y2sw_`k' s2color `"`Y2' yscale(alt) yscale(alt axis(2)) scale(`k') `N'"'
}
foreach k in 1 2 {
    _lc_run sty2_`k' stcolor `"`Y2' legend(pos(6) rows(1)) scale(`k') `N'"'
}
* Three keys of 20 and 40 a's in one row (BUGS.md "A legend under the
* plot kept inside the graph is centred on the plot region, where
* twoway's ends at its limit", ruling D70; test_legend_keys.py's pin).
local A3 "twoway (scatter mpg weight) (scatter headroom weight) (scatter rep78 weight)"
foreach n in 20 40 {
    local a = "a" * `n'
    _lc_run aa`n' s2color `"`A3', legend(rows(1) label(1 "`a'") label(2 "`a'") label(3 "`a'")) `N'"'
}

python:
import json, os, re, sys
from sfi import Macro
def G(k):
    return Macro.getGlobal(k)


work = G("LC_WORK")
_TEXT = re.compile(r"<text\b([^>]*)>([^<]*)</text>")
_RECT = re.compile(r"<rect\b([^>]*)/?>")


def attrs(s):
    return dict(re.findall(r'([a-z-]+)="([^"]*)"', s))


def svg(f):
    """Every text (x, y, font size, rotation, anchor), every rect (x, y,
    w, h, style) and the SVG's viewBox."""
    with open(os.path.join(work, f + ".svg"), encoding="utf-8") as fh:
        src = fh.read()
    texts = []
    for a, body in _TEXT.findall(src):
        body = body.replace("&amp;", "&").replace(" ", " ").strip()
        if not body:
            continue
        a = attrs(a)
        fs = re.search(r"font-size:([0-9.]+)px", a.get("style", ""))
        rot = re.search(r"rotate\((-?[0-9.]+)", a.get("transform", ""))
        texts.append({"text": body, "x": float(a["x"]), "y": float(a["y"]),
                      "size": float(fs.group(1)) if fs else None,
                      "rotate": float(rot.group(1)) if rot else 0.0,
                      "anchor": a.get("text-anchor", "start")})
    rects = []
    for a in _RECT.findall(src):
        a = attrs(a)
        rects.append({"x": float(a.get("x", 0)), "y": float(a.get("y", 0)),
                      "w": float(a.get("width", 0)),
                      "h": float(a.get("height", 0)),
                      "style": a.get("style", "")})
    vb = re.search(r'viewBox="([-0-9. ]+)"', src)
    return {"texts": texts, "rects": rects,
            "viewbox": [float(v) for v in vb.group(1).split()] if vb else None}


def logged(f):
    with open(os.path.join(work, "r_" + f + ".log"), encoding="utf-8") as fh:
        lines = [ln.rstrip() for ln in fh]
    return [ln.strip() for ln in lines if ln.strip()
            and not ln.startswith(".") and not ln.startswith(">")
            and not ln.lstrip().startswith(("name:", "log:", "log type:",
                                            "opened on:", "closed on:"))
            and not set(ln.strip()) <= set("-")]


def plot_box(f):
    sys.path.insert(0, os.path.join(G("LC_REPO"), "scripts"))
    import svg_truth
    pr = svg_truth.svg_plotregion(os.path.join(work, f + ".svg")) or {}
    return {k: pr.get(k) for k in ("left", "top", "right", "bottom")}


def row(key):
    rc = int(G("LC_R_" + key))
    f = G("LC_F_" + key)
    out = {"rc": rc, "lines": logged(f), "scheme": G("LC_S_" + key),
           "command": G("LC_C_" + key).replace(" name(u53c, replace)", "")}
    if rc == 0:
        out.update(svg(f))
        out["plot"] = plot_box(f)
    return out


keys = G("LC_KEYS").split()
out = {k: row(k) for k in keys}
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("LC_VERSION"), "born_date": G("LC_BORN"),
                "dash_commit": commit, "extracted": G("LC_WHEN"),
                "base": "twoway (scatter mpg weight) (lfit mpg weight)",
                "source": "scripts/extract_legend_column_truth.do",
                "units": "SVG user units of graph export, as(svg)"}
with open(G("LC_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("LC_OUT"), len(keys), "probes")
end
