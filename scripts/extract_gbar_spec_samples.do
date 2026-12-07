*! extract_gbar_spec_samples.do
*! Write, WITH DASH IN STATA, the graph each sample command of graph bar and
*! graph hbar stores, and the data it reads (WP-52, section 52-06), so that
*! a saved-page test draws what the command wrote and types no spec by hand.
*!   -> test/fixtures/gbar_spec_samples.json
*!
*! Keys of the fixture:
*!   data      auto's columns the samples read, in row order (a missing
*!             value is null), with headroom5, trunk5 and neg as the truth
*!             scripts make them
*!   labels    the value labels of those columns
*!   samples   <id>: {"stata": Stata's command, "dash": dash's twin,
*!             "graph": the stored graph (plots, graph_options, if_expr,
*!             in_expr)}.  b1..b10 and h1..h5 are the commands of
*!             graph_family_geometry_truth.json under the same ids; st1 is
*!             the stacked graph of gbar_stats_truth.json, stack; the others
*!             are named for what they add.
*!
*! Run from a scratch directory through the slot:
*!   printf 'global dash_nobrowser 1\nadopath ++ "<repo>"\ndo "<repo>/scripts/extract_gbar_spec_samples.do"\n' > <dir>/run_gs.do
*!   sh <repo>/scripts/stata_slot.sh <dir> <dir>/run_gs.do
*! No persistent setting is changed.

version 19
clear all
set more off
set linesize 255
global dash_nobrowser 1

capture findfile dash.ado
if _rc {
    display as error "extract_gbar_spec_samples.do: put the repository on the ado-path"
    exit 601
}
mata: st_global("GS_REPO", pathgetparent(st_global("r(fn)")))
if inlist(substr("$GS_REPO", -1, 1), "/") global GS_REPO = substr("$GS_REPO", 1, strlen("$GS_REPO") - 1)
capture confirm file "$GS_REPO/test/run_all_cscripts.do"
if _rc {
    display as error "extract_gbar_spec_samples.do: $GS_REPO is not a dash tree"
    exit 601
}
global GS_WORK `"`c(pwd)'"'
global GS_WHEN = c(current_date) + " " + c(current_time)
global GS_BORN = c(born_date)
global GS_VER  = c(stata_version)
quietly shell git -C "$GS_REPO" rev-parse HEAD > "$GS_WORK/gs_head.txt"

quietly run "$GS_REPO/dash_parse.mata"
quietly run "$GS_REPO/dash_graph.mata"
quietly run "$GS_REPO/dash.ado"

sysuse auto, clear
generate byte headroom5 = headroom > 3
generate byte trunk5 = trunk > 15
generate double neg = -weight
capture dash clear

* gs_one <id> <the command after graph>: stored under the name <id>.  The
* command is run as dash runs a routed word, so the script does not depend
* on which words are switched on.
global GS_IDS ""
capture program drop gs_one
program define gs_one
    version 19
    gettoken id 0 : 0
    gettoken fam 0 : 0, parse(" ,")
    local key = cond("`fam'" == "hbar", "ghbar", "gbar")
    mata: st_local("rest", strtrim(st_local("0")))
    mata: st_local("has", strofreal(strpos(st_local("rest"), ",") > 0))
    local sep = cond(`has', " ", ", ")
    _dash_family _dash_graph `key' `macval(rest)'`sep'name(`id', replace)
    global GS_IDS "$GS_IDS `id'"
    mata: st_global("GS_stata_`id'", "graph " + st_local("fam") + " " + st_local("rest"))
    mata: st_global("GS_dash_`id'", (st_local("fam") == "hbar" ? "dash hbar " : "dash graph bar ") + st_local("rest"))
end

gs_one b1  bar price
gs_one b2  bar price, over(rep78)
gs_one b3  bar price, over(foreign) over(rep78)
gs_one b4  bar price mpg, over(rep78)
gs_one b5  bar price, over(foreign) over(rep78) asyvars
gs_one b6  bar price weight, over(rep78) stack
gs_one b7  bar (sum) price weight, over(rep78) stack percentages
gs_one b8  bar price, over(foreign) over(rep78) over(headroom5)
gs_one b9  bar price, over(rep78) blabel(bar)
gs_one b10 bar, over(rep78)
gs_one h1  hbar price
gs_one h2  hbar price, over(rep78)
gs_one h3  hbar price, over(foreign) over(rep78)
gs_one h4  hbar price mpg, over(rep78)
gs_one h5  hbar price, over(foreign) over(rep78) asyvars
gs_one st1 bar price neg, over(foreign) stack
gs_one ex0 bar price, over(rep78) exclude0
gs_one yv2 bar (mean) price weight, over(foreign)
gs_one ov2 bar price, over(rep78) over(foreign)
gs_one hb2 hbar (median) price, over(rep78) over(foreign)

python:
import json, os
from sfi import Data, Macro, ValueLabel
WORK = Macro.getGlobal("GS_WORK")
REPO = Macro.getGlobal("GS_REPO")
cols = ["price", "mpg", "weight", "rep78", "foreign", "headroom5", "trunk5",
        "neg"]
data = {}
for c in cols:
    vals = Data.get(c)
    data[c] = [None if Data.isVarTypeStr(c) is False and v > 8.9e307 else v
               for v in vals]
labels = {}
for c in cols:
    name = ValueLabel.getVarValueLabel(c)
    if name:
        labels[c] = {str(k): v for k, v in
                     ValueLabel.getValueLabels(name).items()}
samples = {}
for i in Macro.getGlobal("GS_IDS").split():
    samples[i] = {"stata": Macro.getGlobal("GS_stata_" + i),
                  "dash": Macro.getGlobal("GS_dash_" + i),
                  "graph": json.loads(Macro.getGlobal("dash_json_" + i))}
out = {
    "_meta": {
        "stata_version": Macro.getGlobal("GS_VER"),
        "born_date": Macro.getGlobal("GS_BORN"),
        "dash_commit": open(os.path.join(WORK, "gs_head.txt")).read().strip(),
        "extracted": Macro.getGlobal("GS_WHEN"),
        "source": "scripts/extract_gbar_spec_samples.do",
        "dataset": "sysuse auto, clear; headroom5 = headroom > 3; "
                   "trunk5 = trunk > 15; neg = -weight",
    },
    "data": data, "labels": labels, "samples": samples,
}
path = os.path.join(REPO, "test", "fixtures", "gbar_spec_samples.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("GS wrote", path, len(samples), "samples")
end

capture dash clear
macro drop GS_*
