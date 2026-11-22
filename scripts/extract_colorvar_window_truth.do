*! extract_colorvar_window_truth.do -- D80 batch 15 (BUGS.md "A colorvar
*! figure's plot region is shorter at a 1200 px window than at 720 px, the
*! figure the same size"): measure the plot region twoway draws beside its
*! colour key, and the key's place, as a share of the graph, for the key
*! at the right (the default), at the left, inside the plot region and
*! below, under s2color and stcolor, on scatter mpg weight, colorvar(price)
*! (auto) and on contour depth northing easting (sandstone).  twoway only:
*! the output is the same before and after dash changes.  S3 batch 17
*! (BUGS.md "With a colour key below the plot ..." and "With a colour key
*! at the left ..."): each key also records its axis line (its longest
*! upright line: x, top, bottom) and its swatches' centre (swatch_x: the
*! circles', a contour key's boxes' where it has no circles).
*!
*! Output: test/fixtures/colorvar_window_truth.json
*!
*! Run through the slot wrapper only:
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_colorvar_window_truth.do
*!
*! PROBES (each a `twoway' command, exported as SVG), <s> the scheme
*! (s2 for s2color, st for stcolor):
*!   <s>_r    scatter mpg weight, colorvar(price)
*!   <s>_l    the same, clegend(position(9))
*!   <s>_r0   the same, clegend(ring(0) position(3))
*!   <s>_b    the same, clegend(position(6))
*!   <s>_c    contour depth northing easting (sandstone)
*!   <s>_cl   the same, clegend(position(9)) (S3 batch 17)
*! Each probe records rc, the command, the scheme, the canvas, the plot
*! region, and the key's extent: the box round every circle, rect and
*! line whose centre lies outside the plot region (more than 120 SVG units
*! left of it, past the y axis's ticks, right of it, or below it by more
*! than the x labels' band, 200 units), the grid's lines apart (a line
*! across 90% of the region's width or 97% of its height).  The key inside
*! the plot region (<s>_r0) records no extent: its swatches are circles as
*! the scatter's points are, and stcolor's ticks and grid fall among them.
*!
*! The git commit is read from a file `shell' wrote, never with
*! shell=True.

clear all
set more off
set linesize 200

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zw_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zw_bad' {
    display as error "extract_colorvar_window_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zw_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zw_rc' | _rc {
    local _zw_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_colorvar_window_truth.do: `_zw_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZW_REPO "`repo'"
global ZW_OUT "${ZW_REPO}/test/fixtures/colorvar_window_truth.json"

local work "`c(tmpdir)'dash_colorvar_window_probe"
capture mkdir "`work'"
global ZW_WORK "`work'"

quietly shell git -C "${ZW_REPO}" rev-parse HEAD > "${ZW_WORK}/git_head.txt"
global ZW_VERSION "`c(stata_version)'"
global ZW_BORN "`c(born_date)'"
global ZW_WHEN "`c(current_date)' `c(current_time)'"

capture program drop _zw_probe
program define _zw_probe
    version 19
    // _zw_probe <id> <scheme> <twoway command ...>: run it under the
    // scheme, export its SVG, keep its rc.
    gettoken id 0 : 0
    gettoken sch 0 : 0
    capture erase "${ZW_WORK}/`id'.svg"
    capture noisily twoway `0' scheme(`sch') name(zw1, replace)
    local rc = _rc
    global ZW_RC_`id' = `rc'
    global ZW_CMD_`id' `"twoway `0'"'
    global ZW_SCH_`id' "`sch'"
    if `rc' == 0 {
        quietly graph export "${ZW_WORK}/`id'.svg", replace
        graph drop zw1
    }
    global ZW_IDS "${ZW_IDS} `id'"
end

global ZW_IDS ""
foreach s in s2 st {
    local sch = cond("`s'" == "s2", "s2color", "stcolor")
    sysuse auto, clear
    local sc "scatter mpg weight, colorvar(price)"
    _zw_probe `s'_r `sch' `sc'
    _zw_probe `s'_l `sch' `sc' clegend(position(9))
    _zw_probe `s'_r0 `sch' `sc' clegend(ring(0) position(3))
    _zw_probe `s'_b `sch' `sc' clegend(position(6))
    sysuse sandstone, clear
    _zw_probe `s'_c `sch' contour depth northing easting,
    _zw_probe `s'_cl `sch' contour depth northing easting, clegend(position(9))
}

python:
import json, os, re, sys
from sfi import Macro


def G(k):
    return Macro.getGlobal(k)


work = G("ZW_WORK")
sys.path.insert(0, os.path.join(G("ZW_REPO"), "scripts"))
from svg_truth import svg_document  # noqa: E402


def r2(v):
    return round(v, 2) if isinstance(v, float) else v


def extent(e):
    """(x0, y0, x1, y1) of a circle, rect or line."""
    if "cx" in e:
        r = e.get("r") or 0.0
        return e["cx"] - r, e["cy"] - r, e["cx"] + r, e["cy"] + r
    if "x1" in e:
        return (min(e["x1"], e["x2"]), min(e["y1"], e["y2"]),
                max(e["x1"], e["x2"]), max(e["y1"], e["y2"]))
    if "w" in e:
        return e["x"], e["y"], e["x"] + (e["w"] or 0), e["y"] + (e["h"] or 0)
    return None


def record(pid):
    rc = int(G("ZW_RC_" + pid))
    rec = {"rc": rc, "command": G("ZW_CMD_" + pid),
           "scheme": G("ZW_SCH_" + pid)}
    path = os.path.join(work, pid + ".svg")
    if rc or not os.path.exists(path):
        return rec
    doc = svg_document(path)
    os.remove(path)
    pr = doc["plotregion"]
    rec["canvas"] = doc["canvas"]
    rec["plot"] = {k: r2(pr[k]) for k in ("left", "top", "right", "bottom")}
    inside = pid.endswith("_r0")
    boxes, vls, dots, bars = [], [], [], []
    for kind in ("circles", "rects", "hlines", "vlines"):
        for e in doc[kind]:
            b = extent(e)
            if b is None:
                continue
            cx, cy = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
            if kind != "rects" and b[2] - b[0] > 0.9 * (pr["right"] - pr["left"]):
                continue
            if kind != "rects" and b[3] - b[1] > 0.97 * (pr["bottom"] - pr["top"]):
                continue
            hit = (not inside) and (cx > pr["right"] + 1 or cy > pr["bottom"] + 200 or cx < pr["left"] - 120)
            big = 0.5 * (pr["right"] - pr["left"]) * (pr["bottom"] - pr["top"])
            if kind == "rects" and (b[2] - b[0]) * (b[3] - b[1]) > big:
                continue
            if hit:
                boxes.append(b)
                if kind == "vlines":
                    vls.append(b)
                if kind == "circles":
                    dots.append((b[0] + b[2]) / 2.0)
                if kind == "rects":
                    bars.append((b[0] + b[2]) / 2.0)
    if boxes:
        rec["key"] = {"left": r2(min(b[0] for b in boxes)),
                      "top": r2(min(b[1] for b in boxes)),
                      "right": r2(max(b[2] for b in boxes)),
                      "bottom": r2(max(b[3] for b in boxes)),
                      "n": len(boxes)}
        if vls:
            # S3 batch 17: the key's axis line (its longest upright line)
            # and the swatches' centre, which say the axis's side.
            ax = max(vls, key=lambda b: b[3] - b[1])
            rec["key"]["axis"] = {"x": r2(ax[0]), "top": r2(ax[1]),
                                  "bottom": r2(ax[3])}
        # A contour key's swatches are its boxes.
        dots = dots or bars
        if dots:
            rec["key"]["swatch_x"] = r2(sum(dots) / len(dots))
    return rec


out = {}
for pid in G("ZW_IDS").split():
    out[pid] = record(pid)
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZW_VERSION"), "born_date": G("ZW_BORN"),
                "dash_commit": commit, "extracted": G("ZW_WHEN"),
                "source": "scripts/extract_colorvar_window_truth.do",
                "scheme": "s2color and stcolor (each probe's scheme)",
                "units": "SVG units of graph export, 720 a graph inch"}
with open(G("ZW_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
try:
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    pass
print("wrote", G("ZW_OUT"))
end
