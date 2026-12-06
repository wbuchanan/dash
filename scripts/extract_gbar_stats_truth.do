*! extract_gbar_stats_truth.do
*! Measure, IN STATA, the numbers and the category orders that graph bar and
*! graph dot draw (WP-52, section 52-05), for the page's statistics engine
*! and its shape rule.
*!   -> test/fixtures/gbar_stats_truth.json
*!
*! Keys of the fixture:
*!   stats     collapse (<stat>) v = <var> [<weight>], by(<groups>): one row
*!             per (data, variable, statistic, weight kind, groups) with the
*!             value and the rows behind it per group, the return code when
*!             collapse refuses the pair, and, where summarize, detail gives
*!             the statistic, summarize's value beside collapse's ("summ")
*!   percent   the bar labels of graph bar (percent) and (count), read from
*!             Stata's SVG, in drawn order
*!   order     the category labels of graph bar in drawn order, and its bar
*!             labels, for sort(), descending, missing, nofill,
*!             allcategories and cw
*!   meanci    ci means: the ends at levels 90 and 95
*!   filtered  the statistics on three subsets of auto, and the drawn order of
*!             a fresh graph on each
*!
*! Run from a scratch directory through the slot:
*!   printf 'global dash_nobrowser 1\nadopath ++ "<repo>"\ndo "<repo>/scripts/extract_gbar_stats_truth.do"\n' > <dir>/run_gb.do
*!   sh <repo>/scripts/stata_slot.sh <dir> <dir>/run_gb.do
*! No persistent setting is changed.

version 19
clear all
set more off
set linesize 255
set graphics off
* collapse stores a mean in the default type: double for this session, so
* that its answers are read to full precision.
set type double
global dash_nobrowser 1

capture findfile dash.ado
if _rc {
    display as error "extract_gbar_stats_truth.do: put the repository on the ado-path"
    exit 601
}
mata: st_global("GB_REPO", pathgetparent(st_global("r(fn)")))
if inlist(substr("$GB_REPO", -1, 1), "/") global GB_REPO = substr("$GB_REPO", 1, strlen("$GB_REPO") - 1)
capture confirm file "$GB_REPO/test/run_all_cscripts.do"
if _rc {
    display as error "extract_gbar_stats_truth.do: $GB_REPO is not a dash tree"
    exit 601
}
global GB_WORK `"`c(pwd)'"'
global GB_WHEN = c(current_date) + " " + c(current_time)
global GB_BORN = c(born_date)
global GB_VER  = c(stata_version)
quietly shell git -C "$GB_REPO" rev-parse HEAD > "$GB_WORK/gb_head.txt"
capture mkdir "$GB_WORK/gbsvg"

* ---------------------------------------------------------------------------
* The data: auto and nlsw88, each with the weights the rows use.  Row 3 of
* auto has a zero aweight and row 7 a missing one; row 5 a zero fweight and
* row 9 a missing one.
* ---------------------------------------------------------------------------
capture program drop gb_data
program define gb_data
    args which
    if "`which'" == "auto" {
        sysuse auto, clear
        generate double wz = weight
        replace wz = 0 in 3
        replace wz = . in 7
        generate int fwz = turn
        replace fwz = 0 in 5
        replace fwz = . in 9
        generate double price2 = price
        replace price2 = . in 2
        replace price2 = . in 60
    }
    else {
        sysuse nlsw88, clear
        generate double wz = hours
        generate int fwz = grade
    }
    generate long gb_row = _n
end

* gb_stats <data> <var> <by vars>: every statistic under every weight kind.
capture program drop gb_stats
program define gb_stats
    gettoken data 0 : 0
    gettoken var by : 0
    local by `by'
    local tab = char(9)
    local stats mean median p1 p5 p25 p50 p75 p95 p99 sum rawsum count min max sd semean sebinomial sepoisson iqr first last firstnm lastnm percent
    foreach wk in none aweight fweight pweight {
        local wexp ""
        local wvar ""
        if "`wk'" == "aweight" local wvar wz
        if "`wk'" == "fweight" local wvar fwz
        if "`wk'" == "pweight" local wvar wz
        if "`wk'" != "none" local wexp "[`wk'=`wvar']"
        foreach st of local stats {
            if "`st'" == "sebinomial" & "`var'" != "foreign" & "`var'" != "union" continue
            gb_data `data'
            egen long gb_g = group(`by'), missing
            generate byte gb_ok = !missing(`var')
            if "`wvar'" != "" quietly replace gb_ok = 0 if missing(`wvar') | `wvar' == 0
            * summarize's answer per group, where it has one.
            quietly summarize gb_g
            local G = r(max)
            forvalues g = 1/`G' {
                local s_`g' ""
                if inlist("`wk'", "none", "aweight", "fweight") {
                    capture quietly summarize `var' `wexp' if gb_g == `g', detail
                    if !_rc & r(N) > 0 {
                        if "`st'" == "mean" local s_`g' = string(r(mean), "%24.17g")
                        if "`st'" == "sum" local s_`g' = string(r(sum), "%24.17g")
                        if "`st'" == "count" local s_`g' = string(r(N), "%24.17g")
                        if "`st'" == "min" local s_`g' = string(r(min), "%24.17g")
                        if "`st'" == "max" local s_`g' = string(r(max), "%24.17g")
                        if "`st'" == "sd" local s_`g' = string(r(sd), "%24.17g")
                        if "`st'" == "semean" local s_`g' = string(r(sd) / sqrt(r(N)), "%24.17g")
                        if "`st'" == "median" local s_`g' = string(r(p50), "%24.17g")
                        if "`st'" == "iqr" local s_`g' = string(r(p75) - r(p25), "%24.17g")
                        foreach p in 1 5 25 50 75 95 99 {
                            if "`st'" == "p`p'" local s_`g' = string(r(p`p'), "%24.17g")
                        }
                    }
                }
            }
            capture collapse (`st') v = `var' (rawsum) n = gb_ok (first) gb_g1 = gb_g `wexp', by(`by')
            local rc = _rc
            file write gbfh "S`tab'`data'`tab'`var'`tab'`st'`tab'`wk'`tab'`wvar'`tab'`by'`tab'`rc'" _n
            if `rc' continue
            forvalues i = 1/`=_N' {
                local key ""
                foreach b of local by {
                    local key "`key'|`=string(`b'[`i'], "%24.17g")'"
                }
                local g = gb_g1[`i']
                file write gbfh "G`tab'`key'`tab'`=string(v[`i'], "%24.17g")'`tab'`=string(n[`i'], "%24.17g")'`tab'`s_`g''" _n
            }
        }
    }
end

tempname unused
file open gbfh using "$GB_WORK/gb_rows.txt", write text replace
gb_stats auto price foreign
gb_stats auto price rep78
gb_stats auto price rep78 foreign
gb_stats auto mpg rep78
gb_stats auto price2 foreign
gb_stats auto foreign rep78
gb_stats auto rep78 foreign
gb_stats nlsw88 wage race
gb_stats nlsw88 union race

* ---- meanci: ci means per group ----
local tab = char(9)
gb_data auto
foreach lv in 90 95 {
    forvalues f = 0/1 {
        quietly ci means price if foreign == `f', level(`lv')
        file write gbfh "C`tab'auto`tab'price`tab'foreign`tab'`f'`tab'`lv'`tab'`=string(r(mean), "%24.17g")'`tab'`=string(r(lb), "%24.17g")'`tab'`=string(r(ub), "%24.17g")'`tab'`=string(r(N), "%24.17g")'" _n
    }
    quietly ci means mpg if rep78 == 3, level(`lv')
    file write gbfh "C`tab'auto`tab'mpg`tab'rep78`tab'3`tab'`lv'`tab'`=string(r(mean), "%24.17g")'`tab'`=string(r(lb), "%24.17g")'`tab'`=string(r(ub), "%24.17g")'`tab'`=string(r(N), "%24.17g")'" _n
}

* ---- filtered: the statistics on two subsets ----
local sub1 "foreign == 0"
local sub2 "foreign == 0 & price <= 6000"
local sub3 "foreign == 1"
forvalues s = 1/3 {
    foreach st in mean median count percent sum {
        gb_data auto
        quietly keep if `sub`s''
        generate byte gb_ok = !missing(price)
        collapse (`st') v = price (rawsum) n = gb_ok, by(rep78)
        file write gbfh "F`tab'`s'`tab'`sub`s''`tab'`st'`tab'price" _n
        forvalues i = 1/`=_N' {
            file write gbfh "G`tab'|`=string(rep78[`i'], "%24.17g")'`tab'`=string(v[`i'], "%24.17g")'`tab'`=string(n[`i'], "%24.17g")'`tab'" _n
        }
    }
    * The stacked percentages case: (sum) price weight, percentages.
    gb_data auto
    quietly keep if `sub`s''
    collapse (sum) price weight, by(rep78)
    file write gbfh "F`tab'`s'`tab'`sub`s''`tab'percentages`tab'price weight" _n
    forvalues i = 1/`=_N' {
        local tot = price[`i'] + weight[`i']
        file write gbfh "G`tab'|`=string(rep78[`i'], "%24.17g")'`tab'`=string(100 * price[`i'] / `tot', "%24.17g")'`tab'`=string(100 * weight[`i'] / `tot', "%24.17g")'`tab'" _n
    }
}
file close gbfh

* ---------------------------------------------------------------------------
* The graphs whose labels are read from Stata's SVG.  rep78 and headroom5
* carry value labels that no axis number can be mistaken for.
* ---------------------------------------------------------------------------
capture program drop gb_graph
program define gb_graph
    gettoken id 0 : 0
    gettoken sub 0 : 0
    gb_data auto
    label define gb_r 1 "R1" 2 "R2" 3 "R3" 4 "R4" 5 "R5"
    label values rep78 gb_r
    generate byte hr5 = headroom > 3
    label define gb_h 0 "Hlow" 1 "Hhigh"
    label values hr5 gb_h
    generate double neg = -weight
    if "`sub'" == "1" quietly keep if foreign == 0
    if "`sub'" == "2" quietly keep if foreign == 0 & price <= 6000
    if "`sub'" == "3" quietly keep if foreign == 1
    capture graph drop _all
    capture noisily graph `0'
    local rc = _rc
    file write gbfh2 "`id'" _tab "`rc'" _tab `"`macval(0)'"' _n
    if !`rc' quietly graph export "$GB_WORK/gbsvg/`id'.svg", replace
end
file open gbfh2 using "$GB_WORK/gb_graphs.txt", write text replace
local bl "blabel(bar, format(%18.10f))"
gb_graph pc1 0 bar (percent), over(rep78) `bl'
gb_graph pc2 0 bar (count), over(rep78) `bl'
gb_graph pc3 0 bar (percent) price2, over(rep78) `bl'
gb_graph pc4 0 bar (percent), over(foreign) over(rep78) `bl'
gb_graph pc5 0 bar (count), over(foreign) over(rep78) `bl'
gb_graph pc6 0 bar (percent), over(rep78) missing `bl'
gb_graph or1 0 bar price, over(rep78, sort(mpg)) `bl'
gb_graph or2 0 bar price, over(rep78, sort(1)) `bl'
gb_graph or3 0 bar price, over(rep78, sort((median) price)) `bl'
gb_graph or4 0 bar price, over(rep78, sort(1) descending) `bl'
gb_graph or5 0 bar price, over(rep78, descending) `bl'
gb_graph or6 0 bar price, over(rep78) missing `bl'
gb_graph or7 0 bar price, over(foreign) over(rep78) `bl'
gb_graph or8 0 bar price, over(foreign) over(rep78) nofill `bl'
gb_graph or9 0 bar price, over(foreign) over(rep78) allcategories `bl'
gb_graph or10 0 bar price price2, over(foreign) cw `bl'
gb_graph or11 0 bar price price2, over(foreign) `bl'
gb_graph or12 0 bar price, over(rep78, reverse) `bl'
gb_graph or13 0 bar price, over(foreign) over(rep78, sort(1)) `bl'
gb_graph or14 0 bar price, over(foreign) over(rep78) over(hr5) `bl'
gb_graph or15 0 bar price, over(foreign) over(rep78) over(hr5) nofill `bl'
gb_graph or16 0 bar price weight, over(rep78, sort(2)) `bl'
gb_graph fo1 1 bar price, over(rep78, sort(1)) `bl'
gb_graph fo2 2 bar price, over(rep78, sort(1)) `bl'
gb_graph fn1 1 bar price, over(rep78) `bl'
gb_graph fn2 2 bar price, over(rep78) `bl'
gb_graph fo3 3 bar price, over(rep78, sort(1)) `bl'
gb_graph fn3 3 bar price, over(rep78) `bl'
* A stack with a negative series: where each piece starts and ends.
gb_graph sk1 0 bar price neg, over(foreign) stack `bl'
file close gbfh2

python:
import json, os, re, sys
from sfi import Macro
REPO = Macro.getGlobal("GB_REPO")
WORK = Macro.getGlobal("GB_WORK")
sys.path.insert(0, os.path.join(REPO, "scripts"))
import svg_truth

def num(t):
    t = t.strip()
    if t in ("", "."):
        return None
    return float(t)

def key(t):
    return [num(k) for k in t.split("|")[1:]]

stats, meanci, filtered, cur = [], [], [], None
for line in open(os.path.join(WORK, "gb_rows.txt"), encoding="utf-8"):
    f = line.rstrip("\n").split("\t")
    if f[0] == "S":
        cur = {"data": f[1], "var": f[2], "stat": f[3], "wkind": f[4],
               "wvar": f[5], "by": f[6].split(), "rc": int(f[7]),
               "groups": []}
        stats.append(cur)
    elif f[0] == "F":
        cur = {"subset": int(f[1]), "if": f[2], "stat": f[3],
               "vars": f[4].split(), "by": ["rep78"], "groups": []}
        filtered.append(cur)
    elif f[0] == "G":
        g = {"key": key(f[1]), "value": num(f[2]), "n": num(f[3])}
        if cur.get("stat") == "percentages":
            g = {"key": key(f[1]), "values": [num(f[2]), num(f[3])]}
        elif len(f) > 4 and f[4].strip():
            g["summ"] = num(f[4])
        cur["groups"].append(g)
    elif f[0] == "C":
        meanci.append({"data": f[1], "var": f[2], "by": [f[3]],
                       "key": [num(f[4])], "level": num(f[5]),
                       "mean": num(f[6]), "lo": num(f[7]), "hi": num(f[8]),
                       "n": num(f[9])})

CATS = re.compile(r"^(R[1-5]|Hlow|Hhigh|Domestic|Foreign|\.)$")
BLAB = re.compile(r"^-?[0-9][0-9,]*\.[0-9]{10}$")

def read_graph(gid):
    path = os.path.join(WORK, "gbsvg", gid + ".svg")
    if not os.path.exists(path):
        return None
    pr = svg_truth.svg_plotregion(path)
    cats, labs = [], []
    for t in svg_truth.svg_texts(path):
        s = t["text"].strip()
        if BLAB.match(s):
            labs.append((t["x"], float(s.replace(",", ""))))
        elif CATS.match(s) and t["y"] > pr["bottom"]:
            cats.append((round(t["y"], 1), t["x"], s))
    rows = sorted(set(c[0] for c in cats))
    levels = [[c[2] for c in sorted(cats, key=lambda c: c[1]) if c[0] == y]
              for y in rows]
    return {"levels": levels, "bar_labels": [v for _x, v in sorted(labs)]}

graphs = {}
for line in open(os.path.join(WORK, "gb_graphs.txt"), encoding="utf-8"):
    gid, rc, cmd = line.rstrip("\n").split("\t", 2)
    row = {"id": gid, "cmd": "graph " + cmd.replace(
        " blabel(bar, format(%18.10f))", ""), "rc": int(rc)}
    got = read_graph(gid)
    if got:
        row.update(got)
    graphs[gid] = row

def read_stack(gid):
    """The pieces of a stacked graph: each bar's px box, in drawing
    order, and the plot region's."""
    path = os.path.join(WORK, "gbsvg", gid + ".svg")
    pr = svg_truth.svg_plotregion(path)
    bars = []
    for r in svg_truth.svg_rects(path):
        if None in (r["x"], r["y"], r["w"], r["h"]) or \
                r["fill"] in (None, "none"):
            continue
        x0, y0, x1, y1 = r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]
        if (x0 > pr["left"] + 1 and x1 < pr["right"] - 1 and
                y0 > pr["top"] - 1 and y1 < pr["bottom"] + 1):
            bars.append({"x0": round(x0, 2), "x1": round(x1, 2),
                         "y0": round(y0, 2), "y1": round(y1, 2),
                         "fill": r["fill"]})
    return {"id": gid, "cmd": graphs[gid]["cmd"], "bars": bars,
            "bar_labels": graphs[gid]["bar_labels"]}


def read_data(which, names):
    """The columns the statistics were taken of, None for a missing
    value."""
    from sfi import Data, SFIToolkit
    SFIToolkit.stata("gb_data " + which)
    if which == "auto":
        SFIToolkit.stata("generate byte hr5 = headroom > 3")
        SFIToolkit.stata("generate double neg = -weight")
    return {n: [None if v is None else float(v)
                for v in Data.get(n, missingval=None)] for n in names}


for row in filtered:
    row["fresh_sorted"] = graphs["fo%d" % row["subset"]]["levels"][0]
    row["fresh"] = graphs["fn%d" % row["subset"]]["levels"][0]

out = {
    "_meta": {
        "stata_version": Macro.getGlobal("GB_VER"),
        "born_date": Macro.getGlobal("GB_BORN"),
        "dash_commit": open(os.path.join(WORK, "gb_head.txt")).read().strip(),
        "extracted": Macro.getGlobal("GB_WHEN"),
        "source": "scripts/extract_gbar_stats_truth.do",
        "notes": "stats: collapse's value and the rows behind it (a usable "
                 "value and weight) per group, a key of null is a missing "
                 "by value, rc is collapse's return code, summ is "
                 "summarize, detail's value for the same rows and weight; "
                 "percent and order: levels are the category labels of each "
                 "label row in drawn order, innermost row first, and "
                 "bar_labels the bars' values in drawn order, both read "
                 "from Stata's SVG; auto's rows 3 and 7 carry a zero and a "
                 "missing wz, rows 5 and 9 a zero and a missing fwz, and "
                 "price2 is price with rows 2 and 60 missing; data: the "
                 "columns the statistics were taken of, in row order; "
                 "labels: the value labels the graphs carried; stack: the "
                 "px boxes of a stacked graph's pieces in drawing order",
    },
    "data": {
        "auto": read_data("auto", ["price", "price2", "mpg", "weight",
                                   "rep78", "foreign", "hr5", "neg", "wz",
                                   "fwz"]),
        "nlsw88": read_data("nlsw88", ["wage", "union", "race", "wz",
                                       "fwz"]),
    },
    "labels": {"rep78": {"1": "R1", "2": "R2", "3": "R3", "4": "R4",
                         "5": "R5"},
               "hr5": {"0": "Hlow", "1": "Hhigh"},
               "foreign": {"0": "Domestic", "1": "Foreign"}},
    "stack": [read_stack("sk1")],
    "stats": stats,
    "percent": [graphs[g] for g in sorted(graphs) if g.startswith("pc")],
    "order": [graphs[g] for g in sorted(graphs, key=lambda s: int(s[2:]) if s.startswith("or") else 0) if g.startswith("or")],
    "meanci": meanci,
    "filtered": filtered,
}
with open(os.path.join(REPO, "test", "fixtures", "gbar_stats_truth.json"),
          "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("GB rows", len(stats), "graphs", len(graphs))
end
