*! extract_legend_keyrow_truth.do -- S3 batch 7 (D80): measure how
*! twoway sizes a legend's key rows under symysize() for marker, line,
*! area and mixed keys, under linegap() for one-line and two-line key
*! texts, and how legend(style(zyx2)) sizes line and area keys.  twoway
*! only: the output is the same before and after dash changes.
*!
*! Output: test/fixtures/legend_keyrow_truth.json
*!
*! Run through the slot wrapper only:
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_legend_keyrow_truth.do
*!
*! (Built on scripts/extract_legend_box_truth.do's probe and reader.)
*! The git commit is read from a file `shell' wrote, never with shell=True.
*! Each row records the command twoway ran, its rc, every line it printed,
*! and (when it drew) every text, rect, line and short path of its SVG
*! export and the plot region's box.


clear all
set more off
set linesize 200

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_kr_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_kr_bad' {
    display as error "extract_legend_keyrow_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _kr_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_kr_rc' | _rc {
    local _kr_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_legend_keyrow_truth.do: `_kr_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global KR_REPO "`repo'"
global KR_OUT "${KR_REPO}/test/fixtures/legend_keyrow_truth.json"

local work "`c(tmpdir)'dash_legend_keyrow_probe"
capture mkdir "`work'"
global KR_WORK "`work'"

quietly shell git -C "${KR_REPO}" rev-parse HEAD > "${KR_WORK}/git_head.txt"
global KR_VERSION "`c(stata_version)'"
global KR_BORN "`c(born_date)'"
global KR_WHEN "`c(current_date)' `c(current_time)'"

sysuse auto, clear
sort weight
global KR_KEYS ""
global KR_N 0

* _kr_run key scheme cmd: run cmd under scheme, logging what it prints,
* and export the SVG when it draws.
capture program drop _kr_run
program define _kr_run
    args key scheme cmd
    global KR_N = ${KR_N} + 1
    local f "f${KR_N}"
    global KR_F_`key' "`f'"
    set scheme `scheme'
    capture graph drop u7kr
    capture log close krr
    quietly log using "${KR_WORK}/r_`f'.log", text replace name(krr)
    capture noisily `macval(cmd)'
    local rc = _rc
    quietly log close krr
    global KR_R_`key' "`rc'"
    global KR_S_`key' "`scheme'"
    global KR_C_`key' `"`macval(cmd)'"'
    global KR_KEYS "${KR_KEYS} `key'"
    capture erase "${KR_WORK}/`f'.svg"
    if !`rc' {
        quietly graph export "${KR_WORK}/`f'.svg", replace
    }
end

local B "twoway (scatter mpg weight) (scatter price weight) (scatter turn weight)"
local L "twoway (line mpg weight) (line price weight) (line turn weight)"
local A "twoway (area mpg weight) (area price weight) (area turn weight)"
local M "twoway (scatter mpg weight) (line price weight) (scatter turn weight)"
local N "name(u7kr, replace)"

* A key row under symysize(): marker, line, area and mixed keys.
_kr_run s_cols1 s2color `"`B', legend(cols(1)) `N'"'
_kr_run s_cols1_symy6 s2color `"`B', legend(cols(1) symysize(6)) `N'"'
_kr_run s_cols1_symy20 s2color `"`B', legend(cols(1) symysize(20)) `N'"'
_kr_run l_cols1 s2color `"`L', legend(cols(1)) `N'"'
_kr_run l_cols1_symy6 s2color `"`L', legend(cols(1) symysize(6)) `N'"'
_kr_run a_cols1 s2color `"`A', legend(cols(1)) `N'"'
_kr_run a_cols1_symy6 s2color `"`A', legend(cols(1) symysize(6)) `N'"'
_kr_run m_cols1 s2color `"`M', legend(cols(1)) `N'"'
_kr_run m_cols1_symy6 s2color `"`M', legend(cols(1) symysize(6)) `N'"'
* A marker five times its size: does its row grow to it?
_kr_run s_cols1_msz5 s2color `"twoway (scatter mpg weight, msize(*5)) (scatter price weight) (scatter turn weight), legend(cols(1)) `N'"'
_kr_run m_cols1_msz5 s2color `"twoway (scatter mpg weight, msize(*5)) (line price weight) (scatter turn weight), legend(cols(1) symysize(6)) `N'"'

* D80 batch 11: a line or area key beside a marker five times its size,
* in one column, two columns and one row, at the default symysize() and
* symysize() given (6, below the marker; 20, above it).
local Z "(scatter mpg weight, msize(*5))"
_kr_run m_cols1_msz5_def s2color `"twoway `Z' (line price weight) (scatter turn weight), legend(cols(1)) `N'"'
_kr_run m_cols1_msz5_symy20 s2color `"twoway `Z' (line price weight) (scatter turn weight), legend(cols(1) symysize(20)) `N'"'
_kr_run a_cols1_msz5 s2color `"twoway `Z' (area price weight) (scatter turn weight), legend(cols(1) symysize(6)) `N'"'
_kr_run a_cols1_msz5_def s2color `"twoway `Z' (area price weight) (scatter turn weight), legend(cols(1)) `N'"'
_kr_run m_cols2_msz5 s2color `"twoway `Z' (line price weight) (scatter turn weight), legend(cols(2) symysize(6)) `N'"'
_kr_run m_cols2_msz5_b s2color `"twoway `Z' (scatter turn weight) (line price weight), legend(cols(2) symysize(6)) `N'"'
_kr_run a_cols2_msz5_b s2color `"twoway `Z' (scatter turn weight) (area price weight), legend(cols(2) symysize(6)) `N'"'
_kr_run m_rows1 s2color `"`M', legend(rows(1) symysize(6)) `N'"'
_kr_run m_rows1_msz5 s2color `"twoway `Z' (line price weight) (scatter turn weight), legend(rows(1) symysize(6)) `N'"'
_kr_run a_rows1_msz5 s2color `"twoway `Z' (area price weight) (scatter turn weight), legend(rows(1) symysize(6)) `N'"'

* linegap(): one-line and two-line key texts in one column.
_kr_run lg5_cols1 s2color `"`B', legend(cols(1) linegap(5)) `N'"'
_kr_run two_cols1 s2color `"`B', legend(cols(1) label(1 "Mileage" "(mpg)")) `N'"'
_kr_run lg5_two_cols1 s2color `"`B', legend(cols(1) label(1 "Mileage" "(mpg)") linegap(5)) `N'"'

* style(zyx2) on line and area keys (its key size, vhuge by medium).
_kr_run l_zyx2 s2color `"`L', legend(style(zyx2)) `N'"'
_kr_run a_zyx2 s2color `"`A', legend(style(zyx2)) `N'"'
_kr_run l_zyx2_st stcolor `"`L', legend(style(zyx2)) `N'"'
_kr_run l_cols1_st stcolor `"`L', legend(cols(1)) `N'"'

python:
import json, os, re, sys
from sfi import Macro
def G(k):
    return Macro.getGlobal(k)


work = G("KR_WORK")
_TEXT = re.compile(r"<text\b([^>]*)>([^<]*)</text>")
_RECT = re.compile(r"<rect\b([^>]*)/?>")
_LINE = re.compile(r"<line\b([^>]*)/?>")
_PATH = re.compile(r"<path\b([^>]*)/?>")


def attrs(s):
    # D80 batch 11: names with digits too (a line's x1, y1, x2, y2,
    # recorded as zeros before).
    return dict(re.findall(r'([a-z][a-z0-9-]*)="([^"]*)"', s))


def svg(f):
    """Every non-numeric text (x, y, font size, rotation, anchor, style),
    every rect (x, y, w, h, style), every line (x1, y1, x2, y2, style),
    every path of under 400 characters (d, style) and the SVG's view
    box."""
    with open(os.path.join(work, f + ".svg"), encoding="utf-8") as fh:
        src = fh.read()
    texts = []
    for a, body in _TEXT.findall(src):
        body = body.replace("&amp;", "&").strip()
        if not body or re.fullmatch(r"[-0-9.,]+", body):
            continue
        a = attrs(a)
        fs = re.search(r"font-size:([0-9.]+)px", a.get("style", ""))
        rot = re.search(r"rotate\((-?[0-9.]+)", a.get("transform", ""))
        texts.append({"text": body, "x": float(a["x"]), "y": float(a["y"]),
                      "size": float(fs.group(1)) if fs else None,
                      "rotate": float(rot.group(1)) if rot else 0.0,
                      "anchor": a.get("text-anchor", "start"),
                      "style": a.get("style", "")})
    rects = []
    for a in _RECT.findall(src):
        a = attrs(a)
        rects.append({"x": float(a.get("x", 0)), "y": float(a.get("y", 0)),
                      "w": float(a.get("width", 0)),
                      "h": float(a.get("height", 0)),
                      "style": a.get("style", "")})
    lines = []
    for a in _LINE.findall(src):
        a = attrs(a)
        ln = {k: float(a.get(k, 0)) for k in ("x1", "y1", "x2", "y2")}
        ln["style"] = a.get("style", "")
        lines.append(ln)
    paths = []
    for a in _PATH.findall(src):
        a = attrs(a)
        if len(a.get("d", "")) < 400:
            paths.append({"d": a.get("d", ""), "style": a.get("style", "")})
    vb = re.search(r'viewBox="([-0-9. ]+)"', src)
    return {"texts": texts, "rects": rects, "svg_lines": lines,
            "paths": paths,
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
    sys.path.insert(0, os.path.join(G("KR_REPO"), "scripts"))
    import svg_truth
    pr = svg_truth.svg_plotregion(os.path.join(work, f + ".svg")) or {}
    return {k: pr.get(k) for k in ("left", "top", "right", "bottom")}


def row(key):
    rc = int(G("KR_R_" + key))
    f = G("KR_F_" + key)
    out = {"rc": rc, "lines": logged(f), "scheme": G("KR_S_" + key),
           "command": G("KR_C_" + key).replace(" name(u7kr, replace)", "")}
    if rc == 0:
        out.update(svg(f))
        out["plot"] = plot_box(f)
    return out


keys = G("KR_KEYS").split()
out = {k: row(k) for k in keys}
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("KR_VERSION"), "born_date": G("KR_BORN"),
                "dash_commit": commit, "extracted": G("KR_WHEN"),
                "base": "sysuse auto, sorted by weight; three scatters,"
                        " lines, areas, or scatter line scatter",
                "source": "scripts/extract_legend_keyrow_truth.do",
                "units": "SVG user units of graph export, as(svg)"}
with open(G("KR_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("KR_OUT"), len(keys), "probes")
end
