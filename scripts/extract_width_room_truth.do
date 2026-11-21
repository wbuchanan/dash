*! extract_width_room_truth.do -- S3 batch 10 (BUGS.md "At a page wider
*! than its reference an axis's room is about 5 px more than twoway's at
*! the drawn width"): where twoway puts the plot region, its tick labels
*! and its axis titles when the graph is drawn at the size a dash page
*! draws it at three window widths, from twoway's own SVG export (the plot
*! region and graph region are marked by sentinel outline colours).  dash
*! keeps s2color's 5.5 x 4 ratio at every width, so a W px window draws
*! the graph W/96 inches wide and W/96 x 4/5.5 inches tall.  twoway only:
*! the output is the same before and after dash changes.
*!
*!   A   twoway scatter mpg weight, title("T")
*!   B   twoway (scatter mpg weight) (lfit mpg weight), title("T")
*!       subtitle("S") ytitle("Y") xtitle("X") note("N")
*!   Y2  twoway (scatter mpg weight) (scatter price weight, yaxis(2)),
*!       title("T")
*!   X2  twoway (scatter mpg weight) (scatter mpg price, xaxis(2)),
*!       title("T")
*!   Y3  twoway (scatter mpg weight) (scatter price weight, yaxis(2))
*!       (scatter turn weight, yaxis(3)), title("T")
*!
*! at 528, 900 and 1200 px (5.5 x 4, 9.375 x 6.81818 and 12.5 x 9.09091
*! inches).
*!
*! Output: test/fixtures/width_room_truth.json
*!
*! Run through the slot wrapper only:
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_width_room_truth.do
*!
*! The git commit is read from a file `shell' wrote, never with shell=True.

clear all
set more off
set linesize 200

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_wr_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_wr_bad' {
    display as error "extract_width_room_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _wr_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_wr_rc' | _rc {
    local _wr_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_width_room_truth.do: `_wr_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global WR_REPO "`repo'"
global WR_OUT "${WR_REPO}/test/fixtures/width_room_truth.json"

local work "`c(tmpdir)'dash_width_room_probe"
capture mkdir "`work'"
global WR_WORK "`work'"

quietly shell git -C "${WR_REPO}" rev-parse HEAD > "${WR_WORK}/git_head.txt"
global WR_VERSION "`c(stata_version)'"
global WR_BORN "`c(born_date)'"
global WR_WHEN "`c(current_date)' `c(current_time)'"

* _wr_run key cmd: run `cmd'; the rc in WR_RC_<key>; the graph exported
* to <key>.svg when it drew.  The key is a file name (A_528); the fixture
* key (A:528) is written by the python block.
capture program drop _wr_run
program define _wr_run
    gettoken key 0 : 0
    capture noisily `0'
    local rc = _rc
    global WR_RC_`key' "`rc'"
    if `rc' == 0 {
        capture graph describe wr1
        if _rc == 0 {
            quietly graph export "${WR_WORK}/`key'.svg", replace
            graph drop wr1
        }
    }
    global WR_KEYS "${WR_KEYS} `key'"
end
global WR_KEYS ""

local wr_scheme "`c(scheme)'"
sysuse auto, clear
set scheme s2color
local nm "name(wr1, replace)"
* Sentinels: the plot region's outline #010203, the graph region's #040506.
local sn `"plotregion(lcolor("1 2 3")) graphregion(lcolor("4 5 6"))"'
local cA `"twoway scatter mpg weight, title("T")"'
local cB `"twoway (scatter mpg weight) (lfit mpg weight), title("T") subtitle("S") ytitle("Y") xtitle("X") note("N")"'
local cY2 `"twoway (scatter mpg weight) (scatter price weight, yaxis(2)), title("T")"'
local cX2 `"twoway (scatter mpg weight) (scatter mpg price, xaxis(2)), title("T")"'
local cY3 `"twoway (scatter mpg weight) (scatter price weight, yaxis(2)) (scatter turn weight, yaxis(3)), title("T")"'

foreach c in A B Y2 X2 Y3 {
    foreach w in 528 900 1200 {
        local xs = `w' / 96
        local ys = `w' / 96 * 4 / 5.5
        _wr_run `c'_`w' `c`c'' xsize(`xs') ysize(`ys') `sn' `nm'
    }
}
set scheme `wr_scheme'

python:
import json, os, sys
from sfi import Macro


def G(k):
    return Macro.getGlobal(k)


sys.path.insert(0, os.path.join(G("WR_REPO"), "scripts"))
import svg_truth  # noqa: E402
import svg_chrome  # noqa: E402

work = G("WR_WORK")
SIDES = ("top", "left", "bottom", "right")


def box(r):
    if not r:
        return None
    return {k: round(r[k], 3) for k in SIDES}


def facts(path):
    doc = svg_truth.svg_document(path)
    return {"canvas": {"w": doc["canvas"]["w"], "h": doc["canvas"]["h"]},
            "plot": box(svg_chrome.svg_region(path, "#010203")),
            "graph": box(svg_chrome.svg_region(path, "#040506")),
            "texts": [{"text": d["text"], "x": d["x"], "y": d["y"],
                       "anchor": d["anchor"], "size": d["size"],
                       "rotate": d["rotate"]}
                      for d in doc["texts"]]}


out = {}
for key in G("WR_KEYS").split():
    cmd, _, w = key.partition("_")
    rec = {"rc": int(G("WR_RC_" + key)), "window_px": int(w)}
    svg = os.path.join(work, key + ".svg")
    if os.path.exists(svg):
        rec.update(facts(svg))
        os.remove(svg)
    out[cmd + ":" + w] = rec

try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("WR_VERSION"), "born_date": G("WR_BORN"),
                "dash_commit": commit, "extracted": G("WR_WHEN"),
                "scheme": "s2color",
                "units": "SVG canvas units; a graph W/96 inches wide is "
                         "drawn W px wide",
                "source": "scripts/extract_width_room_truth.do"}
with open(G("WR_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
try:
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    pass
print("wrote", G("WR_OUT"))
end
