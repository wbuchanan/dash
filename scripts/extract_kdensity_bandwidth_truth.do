*! extract_kdensity_bandwidth_truth.do
*! ARCH-4 task 5a: kdensity's default bandwidth ground truth for
*! test/fixtures/kdensity_bandwidth_truth.json.
*!
*! WHY THIS EXISTS
*!
*! dash computes kdensity's default bandwidth on the page (dash_kde_bandwidth)
*! as kdensity.ado does: the sd of `summarize x [w], detail', the
*! interquartile range, the width passed through local macros (each holding
*! its number's %18.0g text) and N^.2.  On a variable whose values are all
*! equal the sd is round-off, and Stata's own decides between its spike and
*! a flat 0, so the page's arithmetic must be Stata's to the bit: these are
*! Stata's answers on 40 small datasets under each weighting.
*!
*! Output: test/fixtures/kdensity_bandwidth_truth.json
*!
*! Run with (the script sets its own directories, so it is handed to the
*! wrapper directly; CLAUDE.md rule 9):
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_kdensity_bandwidth_truth.do
*!
*! METHOD
*!
*! The 1,500 datasets of the session's measurement (01dec2026) are generated
*! from `set seed 20261201' exactly as then, so the random draws match; the
*! first 40 (2 to 6 values each, among them constant columns of 0.1, 22 and
*! other decimals) are kept.  For each, unweighted, [aw=wa] and [fw=wf]:
*! `summarize x [w], detail' (r(N), r(sd), r(p25), r(p75)) and
*! `kdensity x [w], nograph' (r(bwidth)).  Every number is written %21x (the
*! double's exact bits); the trailing python: block reads them back and
*! writes each as Python's float.hex text.  No user text is written.
*! ---------------------------------------------------------------------------

version 19
clear all
set more off
set linesize 255

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_kb_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_kb_bad' {
    display as error "extract_kdensity_bandwidth_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _kb_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_kb_rc' | _rc {
    local _kb_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_kdensity_bandwidth_truth.do: `_kb_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global KB_REPO "`repo'"
global KB_OUT  "${KB_REPO}/test/fixtures/kdensity_bandwidth_truth.json"
local scratch "`c(tmpdir)'dash_kdensity_probe"
capture mkdir "`scratch'"
global KB_REC "`scratch'/kdensity_records.txt"
capture erase "${KB_REC}"
global KB_SVER = c(stata_version)
global KB_BORN = c(born_date)
global KB_DATE = c(current_date)

tempfile kbgitrev
quietly shell git -C "${KB_REPO}" rev-parse HEAD > "`kbgitrev'"
tempname kbgfh
file open `kbgfh' using "`kbgitrev'", read text
file read `kbgfh' kbgitline
file close `kbgfh'
global KB_COMMIT = trim(`"`kbgitline'"')
capture assert ustrregexm(`"${KB_COMMIT}"', "^[0-9a-f]{40}$")
if _rc {
    display as error "extract_kdensity_bandwidth_truth.do: git rev-parse HEAD did not print a 40-character commit: ${KB_COMMIT}"
    exit 498
}

// The datasets, as the measurement generated them (all 1,500, so the
// random draws are the same), then the first 40.
set seed 20261201
set obs 1500
gen long g = _n
gen long n = 2 + floor(runiform()*49)
replace n = 2 + mod(g, 5) if g <= 100
gen int pat = mod(g, 14)
gen double cu = runiform()
gen int ws = mod(floor(g/14), 4)
replace n = 1000 if g > 1480 & g <= 1492
replace n = 100000 if g > 1492
expand n
sort g, stable
by g: gen long i = _n
gen double x = .
local k = 0
foreach c in 0.1 22 0.3 0.7 -3.3 1234.5678 0.00003 7 2.675 1e10 -0.1 100.01 0.123456789 (1/3) (2/3) 0.2 5.55 -17.25 99.99 1e-8 {
    qui replace x = `c' if pat <= 2 & floor(cu*20) == `k'
    local ++k
}
qui replace x = round(runiform()*100, 0.01) if pat == 3
qui replace x = rnormal() if pat == 4
qui replace x = rnormal()*10 - 5 if pat == 5
qui replace x = 1e6 + runiform() if pat == 6
qui replace x = round(cu*100, 0.1) if pat == 7
qui replace x = x + (runiform() < 0.3) * x * 1e-15 if pat == 7
qui replace x = floor(runiform()*10) if pat == 8
qui replace x = cond(runiform() < 0.5, 0.1, 0.2) if pat == 9
qui replace x = 123.456 + runiform()*1e-3 if pat == 10
qui replace x = rnormal()*1e8 if pat == 11
qui replace x = round(rnormal()*5, 0.1) if pat == 12
qui replace x = round(cu*1000, 0.01) if pat == 13
gen double wa = .
qui replace wa = round(runiform()*3 + 0.5, 0.01) if ws == 0
qui replace wa = runiform() if ws == 1
qui replace wa = floor(runiform()*5) + 1 if ws == 2
qui replace wa = round(runiform()*100, 0.1) + 0.1 if ws == 3
gen long wf = floor(runiform()*5) + 1
qui replace wf = floor(runiform()*1000) + 1 if mod(g, 7) == 3
keep if g <= 40
assert x < . & wa < . & wa > 0

// One record a row (D: the data) and one a dataset and weighting (R).
tempname out
file open `out' using "${KB_REC}", write replace
forvalues r = 1/`=_N' {
    file write `out' "D " (g[`r']) " " %21x (x[`r']) " " %21x (wa[`r']) " " %21x (wf[`r']) _n
}
forvalues k = 1/40 {
    foreach typ in u a f {
        local wt ""
        if "`typ'" == "a" local wt "[aw=wa]"
        if "`typ'" == "f" local wt "[fw=wf]"
        qui summarize x if g == `k' `wt', detail
        file write `out' "R `k' `typ' " %21x (r(N)) " " %21x (r(sd)) " " %21x (r(p25)) " " %21x (r(p75))
        qui kdensity x if g == `k' `wt', nograph
        file write `out' " " %21x (r(bwidth)) _n
    }
}
file close `out'

python:
import json
from sfi import Macro


def sx(s):
    # Stata's %21x text, +1.999999999999aX-004 (the exponent in hex), as
    # the double it names
    s = s.strip()
    sign = -1.0 if s[0] == "-" else 1.0
    mant, ex = s[1:].split("X")
    return sign * float.fromhex("0x" + mant + "p" + str(int(ex, 16)))


data, rows = {}, []
with open(Macro.getGlobal("KB_REC"), encoding="ascii") as fh:
    for line in fh:
        f = line.split()
        if not f:
            continue
        if f[0] == "D":
            data.setdefault(int(f[1]), []).append((sx(f[2]), sx(f[3]), sx(f[4])))
        elif f[0] == "R":
            rows.append((int(f[1]), f[2], [sx(v) for v in f[3:8]]))
cases = []
for k, typ, (n, sd, p25, p75, bw) in rows:
    xs = data[k]
    w = None if typ == "u" else [(r[1] if typ == "a" else r[2]).hex() for r in xs]
    cases.append({"k": k, "type": typ, "x": [r[0].hex() for r in xs], "w": w,
                  "N": n.hex(), "sd": sd.hex(), "p25": p25.hex(),
                  "p75": p75.hex(), "bwidth": bw.hex()})
meta = {
    "stata_version": Macro.getGlobal("KB_SVER"),
    "born_date": Macro.getGlobal("KB_BORN"),
    "extracted": Macro.getGlobal("KB_DATE"),
    "source": "scripts/extract_kdensity_bandwidth_truth.do",
    "dash_commit": Macro.getGlobal("KB_COMMIT"),
    "method": ("the first 40 of 1,500 datasets from set seed 20261201 (2 to 6 "
               "values each), unweighted, [aw=wa] and [fw=wf]: summarize x [w], "
               "detail (r(N), r(sd), r(p25), r(p75)) and kdensity x [w], nograph "
               "(r(bwidth)); every double written %21x in Stata and as "
               "float.hex here"),
}
with open(Macro.getGlobal("KB_OUT"), "w", encoding="utf-8") as fh:
    json.dump({"_meta": meta, "cases": cases}, fh, indent=0)
    fh.write("\n")
print("wrote %d cases to %s" % (len(cases), Macro.getGlobal("KB_OUT")))
end
