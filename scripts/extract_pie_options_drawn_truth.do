*! extract_pie_options_drawn_truth.do
*! Measure, BY PROBING STATA ITSELF, what graph pie's options draw (WP-53,
*! section 53-06): the wedges (centre, radius, fill, outline) and the texts
*! (place, size, colour, turn) of Stata's SVG under stcolor for the option
*! samples of test/fixtures/gpie_spec_samples.json (ids o_*), each run as
*! the sample's "stata" command.
*!   -> test/fixtures/pie_options_drawn_truth.json
*!      probes   <id>: {"cmd", "wedges": svg_wedges' rows, "texts":
*!               svg_texts' rows}
*!
*! Run from a scratch directory through the slot:
*!   printf 'adopath ++ "<repo>"\ndo "<repo>/scripts/extract_pie_options_drawn_truth.do"\n' > <dir>/run_po.do
*!   sh <repo>/scripts/stata_slot.sh <dir> <dir>/run_po.do
*! No persistent setting is changed.

version 19
clear all
set more off
set linesize 255

capture findfile dash.ado
if _rc {
    display as error "extract_pie_options_drawn_truth.do: put the repository on the ado-path"
    exit 601
}
mata: st_global("PO_REPO", pathgetparent(st_global("r(fn)")))
if inlist(substr("$PO_REPO", -1, 1), "/") global PO_REPO = substr("$PO_REPO", 1, strlen("$PO_REPO") - 1)
global PO_WORK `"`c(pwd)'"'

python:
import json, os
from sfi import Macro
fx = os.path.join(Macro.getGlobal("PO_REPO"), "test", "fixtures")
rows = json.load(open(os.path.join(fx, "gpie_spec_samples.json"),
                      encoding="utf-8"))["samples"]
with open(os.path.join(Macro.getGlobal("PO_WORK"), "po_run.do"), "w",
          encoding="utf-8") as fh:
    for pid in sorted(rows):
        if pid.startswith("o_"):
            fh.write("%s scheme(stcolor) name(g, replace)\n" % rows[pid]["stata"])
            fh.write('quietly graph export "%s/%s.svg", replace\n'
                     % (Macro.getGlobal("PO_WORK"), pid))
end
sysuse auto, clear
do "$PO_WORK/po_run.do"

python:
import json, os, sys
from sfi import Macro
repo, work = Macro.getGlobal("PO_REPO"), Macro.getGlobal("PO_WORK")
sys.path.insert(0, os.path.join(repo, "scripts"))
import svg_truth as st
fx = os.path.join(repo, "test", "fixtures")
rows = json.load(open(os.path.join(fx, "gpie_spec_samples.json"),
                      encoding="utf-8"))["samples"]
probes = {}
for pid in sorted(rows):
    path = os.path.join(work, pid + ".svg")
    if not pid.startswith("o_") or not os.path.exists(path):
        continue
    probes[pid] = {"cmd": rows[pid]["stata"], "wedges": st.svg_wedges(path),
                   "texts": st.svg_texts(path)}
meta = {"script": "scripts/extract_pie_options_drawn_truth.do",
        "scheme": "stcolor",
        "what": "graph pie's option samples as Stata draws them"}
with open(os.path.join(fx, "pie_options_drawn_truth.json"), "w",
          encoding="utf-8") as fh:
    json.dump({"_meta": meta, "probes": probes}, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("PO WROTE", len(probes))
end
