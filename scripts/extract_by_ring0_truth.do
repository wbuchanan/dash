*! extract_by_ring0_truth.do
*! S3 batch 4 (D80): ground truth for where twoway draws by()'s own
*! note() at ring(0) at each clock, for test/fixtures/by_ring0_truth.json.
*!
*! WHY THIS EXISTS
*!
*! dash drew by()'s ring(0) note under the shared x title at 7 o'clock
*! (BUGS.md "by()'s note(, ring(0)) is drawn below the x title; twoway
*! draws it above, over the array's edge") and on the foot row at 3
*! o'clock (BUGS.md "by()'s note(, ring(0) position(3)) is drawn at the
*! foot row's right; twoway draws it at the array's right middle").
*! by_text_truth.json holds clocks 7 and 3 (bp68, bp71); this script holds
*! every clock, 0 to 12, so each is drawn where twoway draws it.
*!
*! Output: test/fixtures/by_ring0_truth.json
*!
*! Run with:
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_by_ring0_truth.do
*!
*! METHOD
*!
*! Every probe is `r0 id "options"': the data are reloaded, the command
*! `twoway scatter mpg weight, <options> name(Graph, replace)' is run, its
*! rc kept, and the graph exported to SVG.  The trailing python: block
*! reads files only (never calls Stata; a backtick is spelled \x60) and
*! writes the fixture, the SVG texts read by scripts/svg_truth.py.
*! ---------------------------------------------------------------------------

clear all
set graphics off
set more off
set linesize 255
version 19

* Root: DASH_REPO, else the current directory when it is a dash tree;
* never another checkout.
local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zr_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zr_bad' {
    display as error "extract_by_ring0_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zr_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zr_rc' | _rc {
    local _zr_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_by_ring0_truth.do: `_zr_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
adopath ++ "`repo'/"
global dash_nobrowser 1
global R0_REPO "`repo'"
global R0_OUT  "`repo'/test/fixtures/by_ring0_truth.json"
local scratch "`c(tmpdir)'dash_by_ring0_probe"
capture mkdir "`scratch'"
global R0_WORK "`scratch'"
global R0_REC  "`scratch'/by_ring0_records.txt"

set scheme stcolor

global R0_SVER = c(stata_version)
global R0_BORN = c(born_date)
global R0_DATE = c(current_date) + " " + c(current_time)

// Provenance stamp (D12): `shell' writes the commit into a file, read back.
tempfile r0gitrev
quietly shell git -C "${R0_REPO}" rev-parse HEAD > "`r0gitrev'"
tempname r0gfh
file open `r0gfh' using "`r0gitrev'", read text
file read `r0gfh' r0gitline
file close `r0gfh'
global R0_COMMIT = trim(`"`r0gitline'"')
capture assert ustrregexm(`"${R0_COMMIT}"', "^[0-9a-f]{40}$")
if _rc {
    display as error "extract_by_ring0_truth.do: git rev-parse HEAD did not print a 40-character commit: ${R0_COMMIT}"
    exit 498
}

sysuse auto, clear
keep mpg weight foreign rep78
quietly save "${R0_WORK}/r0.dta", replace

// ---------------------------------------------------------------------------
// r0 id "options": one probe.
// ---------------------------------------------------------------------------
capture program drop r0
program define r0
    version 19
    args id opts
    use "${R0_WORK}/r0.dta", clear
    capture noisily twoway scatter mpg weight, `opts' name(Graph, replace)
    local rc = _rc
    file write r0rec "R|`id'|`rc'|" `"`opts'"' _n
    if `rc' exit
    quietly graph export "${R0_WORK}/`id'.svg", name(Graph) replace
end

file open r0rec using "${R0_REC}", write text replace
forvalues k = 0/12 {
    r0 c`k' `"by(foreign, note("NNN", ring(0) position(`k')))"'
}
* Two panel rows: the array's middle lies between them.
r0 c3_rows `"by(rep78, note("NNN", ring(0) position(3)))"'
file close r0rec

python:
import json, os, re, sys
from sfi import Macro
sys.path.insert(0, os.path.join(Macro.getGlobal("R0_REPO"), "scripts"))
import svg_truth

WORK = Macro.getGlobal("R0_WORK")
_NUM = re.compile(r"^-?[0-9][0-9,.]*$")
probes, order = {}, []
with open(Macro.getGlobal("R0_REC"), encoding="utf-8", errors="replace") as fh:
    for line in fh:
        f = line.rstrip("\n").split("|")
        if f[0] == "R":
            probes[f[1]] = {"if": "", "options": "|".join(f[3:]),
                            "rc": int(f[2])}
            order.append(f[1])
for pid in order:
    p = probes[pid]
    if p["rc"]:
        continue
    doc = svg_truth.svg_document(os.path.join(WORK, pid + ".svg"))
    p["svg"] = [{"text": t["text"], "x": t["x"], "y": t["y"],
                 "anchor": t["anchor"], "size": t["size"]}
                for t in doc["texts"] if t["text"]
                and not _NUM.match(t["text"])]
    p["canvas"] = (doc.get("canvas") or {}).get("w")
    p["canvas_h"] = (doc.get("canvas") or {}).get("h")
out = {
    "_meta": {"stata_version": Macro.getGlobal("R0_SVER"),
              "born_date": Macro.getGlobal("R0_BORN"),
              "source": "scripts/extract_by_ring0_truth.do",
              "dash_commit": Macro.getGlobal("R0_COMMIT"),
              "extracted": Macro.getGlobal("R0_DATE"),
              "scheme": "stcolor", "probes": len(order),
              "script": "scripts/extract_by_ring0_truth.do",
              "method": "twoway scatter mpg weight, by(..., note(\"NNN\", "
                        "ring(0) position(k))) for k = 0..12 on sysuse "
                        "auto; texts from the SVG through "
                        "scripts/svg_truth.py"},
    "probes": probes,
}
with open(Macro.getGlobal("R0_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1, sort_keys=True)
    fh.write("\n")
print("WROTE %s probes=%d" % (Macro.getGlobal("R0_OUT"), len(order)))
end

display as text "extract_by_ring0_truth.do: done"
