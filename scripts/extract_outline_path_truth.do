* extract_outline_path_truth.do -- the paths twoway strokes for an area's
* and a rarea's outline (D80 batch 12): an area on rows not sorted by x
* (A00-A09: sorted, nodropbase, base(), horizontal, a missing row under
* cmissing(y) and cmissing(n), by(), stairs, lalign(center)), and rarea
* under connect(stepstair) with its first bound missing at the start
* (R00-R06: the default alignment, inside, center, outside, unsorted,
* turned stairstep and on a subset), written to
* test/fixtures/outline_path_truth.json for test/test_area_outline.py and
* test/test_rarea_gap.py.
*
* Data: A probes, the first rows of sysuse auto (A05/A06 set mpg missing
* in row 5); R probes, _op_rdata's 8 rows, x = 1..8, lo = x,
* hi = 20 + 4*mod(x,2), lo missing in rows 1 and 2 (R04 in the data order
* 1 3 2 5 4 7 6 8).
* Records, per probe id: cmd, rc, the log's note lines, and uses -- each
* <use> of a <path> the plot region draws (the fill and the outline), in
* SVG order: its style's fill, stroke and stroke width, the path's
* stroke-linejoin, its clip (shape, evenodd -- the shape's outside -- or
* none) and pts, the path's vertices in SVG units, one list per subpath
* (M), with closed; and fit, each axis's map from SVG units to data
* units read from its tick labels ([a, b]: data = a + b * svg), null on
* a by() graph's panels.
*
* Run (never the GUI; the slot wrapper):
*   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_outline_path_truth.do
* SVGs and logs go to c(tmpdir).

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zo_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zo_bad' {
    display as error "extract_outline_path_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _zo_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_zo_rc' | _rc {
    local _zo_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_outline_path_truth.do: `_zo_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
adopath ++ "`repo'/"
global dash_nobrowser 1

clear all
set more off
version 19
set scheme stcolor

local stata_version = c(stata_version)
local born_date "`c(born_date)'"
tempfile gh
shell git -C "`repo'" rev-parse HEAD > "`gh'"
tempname fh
file open `fh' using "`gh'", read text
file read `fh' dash_commit
file close `fh'
local extracted "`c(current_date)' `c(current_time)'"
local tmp "`c(tmpdir)'"

capture program drop _op_rdata
program _op_rdata
    args shuffle
    clear
    quietly set obs 8
    quietly generate double x = _n
    if "`shuffle'" != "" {
        * data order 1 3 2 5 4 7 6 8
        quietly replace x = cond(mod(_n, 2) == 0 & _n < 8, _n + 1, cond(mod(_n, 2) == 1 & _n > 1, _n - 1, _n))
    }
    quietly generate double lo = x
    quietly generate double hi = 20 + 4 * mod(x, 2)
    quietly replace lo = . in 1/2
end

* One probe: the data (auto, auto with mpg missing in row 5, or the rarea
* rows), the command under a named log, the SVG.
capture program drop _op_probe
program _op_probe
    args id data cmd
    if "`data'" == "auto" | "`data'" == "autogap" {
        quietly sysuse auto, clear
        if "`data'" == "autogap" {
            quietly replace mpg = . in 5
        }
    }
    else {
        _op_rdata `=cond("`data'" == "rs", "s", "")'
    }
    local tmp "`c(tmpdir)'"
    global OP_SEQ = $OP_SEQ + 1
    local f "op_$OP_SEQ"
    capture log close opp
    capture graph drop _all
    log using "`tmp'/`f'.log", text replace name(opp)
    capture noisily `cmd' name(opg, replace)
    local rc = _rc
    log close opp
    if `rc' == 0 {
        quietly graph export "`tmp'/`f'.svg", replace
    }
    file write $OP_RH `"`id'|`rc'|`f'|`data'|`cmd'"' _n
end

tempfile recs
tempname rh
file open `rh' using "`recs'", write text replace
global OP_RH `rh'
global OP_SEQ 0

_op_probe A00 auto "twoway area mpg weight in 1/10,"
_op_probe A01 auto "twoway area mpg weight in 1/10, sort"
_op_probe A02 auto "twoway area mpg weight in 1/10, nodropbase"
_op_probe A03 auto "twoway area mpg weight in 1/10, base(10)"
_op_probe A04 auto "twoway area mpg weight in 1/10, horizontal"
_op_probe A05 autogap "twoway area mpg weight in 1/10,"
_op_probe A06 autogap "twoway area mpg weight in 1/10, cmissing(n)"
_op_probe A07 auto "twoway area mpg weight in 45/60, by(foreign)"
_op_probe A08 auto "twoway area mpg weight in 1/10, connect(stairstep)"
_op_probe A09 auto "twoway area mpg weight in 1/10, lalign(center)"
_op_probe R00 r "twoway rarea lo hi x, sort connect(stepstair)"
_op_probe R01 r "twoway rarea lo hi x, sort connect(stepstair) lalign(inside)"
_op_probe R02 r "twoway rarea lo hi x, sort connect(stepstair) lalign(center)"
_op_probe R03 r "twoway rarea lo hi x, sort connect(stepstair) lalign(outside)"
_op_probe R04 rs "twoway rarea lo hi x, connect(stepstair)"
_op_probe R05 r "twoway rarea lo hi x, sort connect(stairstep) horizontal"
_op_probe R06 r "twoway rarea lo hi x if x != 1, sort connect(stepstair)"
file close `rh'

python:
import json, os, re, sys
from sfi import Macro
tmp = Macro.getLocal("tmp")
sys.path.insert(0, os.path.join(Macro.getLocal("repo"), "scripts"))
import svg_truth


def _fit(path, axis):
    try:
        pairs = svg_truth.svg_axis_reading(path, axis).get("pairs") or []
    except Exception:
        return None
    if len(pairs) < 2:
        return None
    n = float(len(pairs))
    mx = sum(p for p, _ in pairs) / n
    mv = sum(v for _, v in pairs) / n
    b = (sum((p - mx) * (v - mv) for p, v in pairs)
         / sum((p - mx) ** 2 for p, _ in pairs))
    return [round(mv - b * mx, 9), round(b, 12)]


def _attrs(tag):
    return dict(re.findall(r'([\w:-]+)="([^"]*)"', tag))


def _style(a):
    out = {}
    for part in a.get("style", "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    for k in ("fill", "stroke", "stroke-width"):
        if k in a and k not in out:
            out[k] = a[k]
    return out


def _subpaths(d):
    out = []
    for sub in re.split(r"(?=M)", d):
        nums = re.findall(r"[ML]\s*(-?[0-9.]+)\s+(-?[0-9.]+)", sub)
        if nums:
            out.append({"pts": [[float(a), float(b)] for a, b in nums],
                        "closed": "Z" in sub or "z" in sub})
    return out


def _uses(text):
    defs = {}
    for tag in re.findall(r"<path\b[^>]*>", text):
        a = _attrs(tag)
        if "id" in a and "d" in a:
            defs[a["id"]] = a
    clips = {}
    for cid, blk in re.findall(r'<clipPath id="([^"]+)">(.*?)</clipPath>',
                               text, re.S):
        clips[cid] = "evenodd" if "evenodd" in blk else "shape"
    out = []
    for tag in re.findall(r"<use\b[^>]*>", text):
        a = _attrs(tag)
        ref = a.get("xlink:href", "").lstrip("#")
        p = defs.get(ref)
        if p is None:
            continue
        st = _style(a)
        clip = "none"
        m = re.search(r"#([^)]+)\)", a.get("clip-path", ""))
        if m:
            clip = clips.get(m.group(1), "shape")
        sw = st.get("stroke-width")
        out.append({"fill": st.get("fill", "").lower(),
                    "stroke": st.get("stroke", "").lower(),
                    "stroke_width": float(sw) if sw else None,
                    "linejoin": p.get("stroke-linejoin", ""),
                    "clip": clip, "subpaths": _subpaths(p["d"])})
    return out


def _lines(log):
    out = []
    try:
        with open(log, encoding="utf-8", errors="replace") as fh:
            rows = fh.read().splitlines()
    except OSError:
        return out
    for s in rows:
        s = s.rstrip()
        if s.startswith("(note:") or "not allowed" in s:
            out.append(s)
    return out


probes = {}
with open(Macro.getLocal("recs"), encoding="utf-8") as fh:
    for line in fh:
        line = line.rstrip("\n")
        if not line:
            continue
        pid, rc, f, data, cmd = line.split("|", 4)
        rec = {"cmd": cmd, "rc": int(rc), "data": data,
               "lines": _lines(os.path.join(tmp, f + ".log"))}
        svgp = os.path.join(tmp, f + ".svg")
        if int(rc) == 0 and os.path.exists(svgp):
            with open(svgp, encoding="utf-8") as sh:
                rec["uses"] = _uses(sh.read())
            by = "by(" in cmd
            rec["fit"] = {"x": None if by else _fit(svgp, "x"),
                          "y": None if by else _fit(svgp, "y")}
        probes[pid] = rec

probes["_meta"] = {"stata_version": Macro.getLocal("stata_version"),
                   "born_date": Macro.getLocal("born_date"),
                   "dash_commit": Macro.getLocal("dash_commit").strip(),
                   "extracted": Macro.getLocal("extracted"),
                   "source": "scripts/extract_outline_path_truth.do",
                   "data": "A: sysuse auto (autogap: mpg missing in row 5); R: 8 rows, x = 1..8, lo = x, hi = 20 + 4*mod(x,2), lo missing in rows 1 and 2 (rs: data order 1 3 2 5 4 7 6 8)",
                   "units": "SVG units, y down (the export's 5400 x 3240 canvas)",
                   "scheme": "stcolor"}
repo = Macro.getLocal("repo")
path = os.path.join(repo, "test", "fixtures", "outline_path_truth.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(probes, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote " + path)
end
