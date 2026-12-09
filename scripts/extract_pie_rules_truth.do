*! extract_pie_rules_truth.do
*! Measure, BY PROBING STATA ITSELF, the rules of graph pie that its
*! pictures of test/fixtures/pie_geometry_truth.json do not tell apart
*! (WP-53, section 53-05): which rows cw drops, what sort(varname) and
*! descending order by, what over() of two variables draws, what a
*! weight does to a frequency and to a sum, and a slice of zero.
*!   -> test/fixtures/pie_rules_truth.json
*!
*! Keys of the fixture:
*!   probes  <id>: {"cmd": the command, "rc": its return code, "spans":
*!           each slice's angle in whole degrees, in drawing order (a pie
*!           of one slice is a circle and has none), "texts": the texts
*!           drawn, the slices' labels (plabel()) before the legend's
*!           keys}
*!
*! Run from a scratch directory through the slot:
*!   printf 'adopath ++ "<repo>"\ndo "<repo>/scripts/extract_pie_rules_truth.do"\n' > <dir>/run_pr.do
*!   sh <repo>/scripts/stata_slot.sh <dir> <dir>/run_pr.do
*! No persistent setting is changed; every graph names its scheme.

version 19
clear all
set more off
set linesize 255

capture findfile dash.ado
if _rc {
    display as error "extract_pie_rules_truth.do: put the repository on the ado-path"
    exit 601
}
mata: st_global("PR_REPO", pathgetparent(st_global("r(fn)")))
if inlist(substr("$PR_REPO", -1, 1), "/") global PR_REPO = substr("$PR_REPO", 1, strlen("$PR_REPO") - 1)
global PR_WORK `"`c(pwd)'"'
global PR_WHEN = c(current_date) + " " + c(current_time)
global PR_BORN = c(born_date)
global PR_VER  = c(stata_version)

sysuse auto, clear
* Missing values: price missing in five rows, mpg in five others.
generate double pm = price
replace pm = . in 1/5
generate double mm = mpg
replace mm = . in 6/10
generate byte fwv = ceil(trunk / 5)
* A variable that is one value a category of rep78, falling as it rises.
generate double ord = 6 - rep78
generate double zz = 0
* Negative in three rows, each category's sum still positive.
generate double np = cond(_n < 4, -price, price)

global PR_IDS ""
capture program drop pr_one
program define pr_one
    version 19
    gettoken id 0 : 0
    mata: st_local("cmd", strtrim(st_local("0")))
    mata: st_local("has", strofreal(strpos(st_local("cmd"), ",") > 0))
    local sep = cond(`has', " ", ", ")
    capture `macval(cmd)'`sep'scheme(stcolor) name(pr_g, replace)
    global PR_rc_`id' = _rc
    mata: st_global("PR_cmd_" + st_local("id"), st_local("cmd"))
    if !_rc capture graph export "$PR_WORK/pr_`id'.svg", replace name(pr_g)
    capture graph drop pr_g
    global PR_IDS "$PR_IDS `id'"
end

* cw: the sums tell the rows used.
pr_one cw0 graph pie pm mm, plabel(_all sum)
pr_one cw1 graph pie pm mm, cw plabel(_all sum)
pr_one mis_vars graph pie pm mm, missing plabel(_all sum)
pr_one oany graph pie pm mm, omitanymiss plabel(_all sum)
pr_one oall graph pie pm mm, omitallmiss plabel(_all sum)
pr_one odup graph pie pm mm, omitdupmiss plabel(_all sum)
pr_one onot graph pie pm mm, omitnothing plabel(_all sum)
* sort and descending.
pr_one srt_ord graph pie, over(rep78) sort(ord) plabel(_all name)
pr_one srt_mpg graph pie, over(rep78) sort(mpg) plabel(_all name)
pr_one desc graph pie, over(rep78) descending plabel(_all name)
pr_one srt_vars graph pie price mpg weight, sort plabel(_all name)
pr_one srt_vars_d graph pie price mpg weight, sort descending plabel(_all name)
pr_one srt_vars_v graph pie price mpg weight, sort(mpg) plabel(_all name)
pr_one sortover graph pie price, over(rep78) sort plabel(_all name)
pr_one srt_str graph pie, over(rep78) sort(make)
* over() of two variables, a string variable, value labels.
pr_one over2 graph pie, over(rep78 foreign) plabel(_all name)
pr_one over2s graph pie, over(rep78 foreign) plabel(_all sum)
pr_one ostr graph pie if _n < 6, over(make) plabel(_all name)
pr_one lab graph pie, over(foreign) plabel(_all name)
* Weights.
pr_one aw_over graph pie [aw=trunk], over(rep78) plabel(_all sum)
pr_one pw_over graph pie [pw=trunk], over(rep78) plabel(_all sum)
pr_one fw_over graph pie [fw=fwv], over(rep78) plabel(_all sum)
pr_one aw_vars graph pie price mpg [aw=trunk], plabel(_all sum)
pr_one pw_vars graph pie price mpg [pw=trunk], plabel(_all sum)
pr_one fw_vars graph pie price mpg [fw=fwv], plabel(_all sum)
* One slice, the same variable twice, a slice of zero, a negative row.
pr_one one graph pie price, plabel(_all name)
pr_one same graph pie price price, plabel(_all name)
pr_one zero graph pie zz price, plabel(_all name)
pr_one negpart graph pie np, over(foreign) plabel(_all sum)
pr_one var_over_sum graph pie price, over(foreign) plabel(_all sum)
pr_one pct graph pie, over(rep78) plabel(_all percent)
pr_one allcat graph pie, over(rep78) allcategories

python:
import json, math, os, re, sys
from sfi import Macro
REPO, WORK = Macro.getGlobal("PR_REPO"), Macro.getGlobal("PR_WORK")
sys.path.insert(0, os.path.join(REPO, "scripts"))
import svg_truth
probes = {}
for pid in Macro.getGlobal("PR_IDS").split():
    row = {"cmd": Macro.getGlobal("PR_cmd_" + pid),
           "rc": int(float(Macro.getGlobal("PR_rc_" + pid)))}
    path = os.path.join(WORK, "pr_%s.svg" % pid)
    if row["rc"] == 0 and os.path.exists(path):
        row["spans"] = [int(round(w["span_deg"]))
                        for w in svg_truth.svg_wedges(path)]
        row["texts"] = [t["text"] if isinstance(t, dict) else t
                        for t in svg_truth.svg_texts(path)]
    probes[pid] = row
out = {"_meta": {
    "stata_version": Macro.getGlobal("PR_VER"),
    "born_date": Macro.getGlobal("PR_BORN"),
    "extracted": Macro.getGlobal("PR_WHEN"),
    "source": "scripts/extract_pie_rules_truth.do",
    "dataset": "sysuse auto, clear; pm = price, missing in 1/5; mm = mpg, "
               "missing in 6/10; fwv = ceil(trunk/5); ord = 6 - rep78; "
               "zz = 0; np = -price in 1/3, else price"},
    "probes": probes}
path = os.path.join(REPO, "test", "fixtures", "pie_rules_truth.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("PR wrote", path, len(probes), "probes")
end
macro drop PR_*
