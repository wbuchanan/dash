*! extract_arrowhead_scheme_truth.do -- D80 batch 15: the arrowheads
*! twoway draws under each shipped scheme, for pcarrow's own style and for
*! the plain p# styles, for BUGS.md "pcarrow with pstyle(p1) draws its head
*! at the arrow style's size; twoway draws p1's" and "Under economist, a
*! pcarrow in the plain p# style has an open head; twoway's is filled and
*! barbed".
*!
*! A head is markerstyle p#arrow on pcarrow's own picture and markerstyle
*! p# under pstyle(p#) (or a recast() name reached through its flags,
*! recast_flag_truth.json): its stroke length is the style's size, its
*! half-angle the style's angle and its barb depth the style's backsize,
*! a head with no barb drawn as two open strokes and one with a barb as a
*! filled polygon T-A-B-C.  Each probe records twoway's class values
*! (.style.marker.size/angle/backsize: sizes in relative units, the angle
*! in degrees) and what its SVG draws.  Each scheme records the
*! symbolsize and anglestyle keys of .__SCHEME the heads read.
*!
*! D80 batch 18 (BUGS.md "pcarrow mstyle(ci) draws open heads where
*! twoway draws none"): the heads of the named markerstyles ci, ci2,
*! histogram, p1box, p1dot and none (named-<style>|<scheme>), under
*! stcolor, s2color and economist and on this script's own scheme
*! zarrownm, which sets the keys their sizes, back sizes and angles could
*! read, so the key each reads is seen.  ci, ci2, histogram and none have
*! angle 0: a head with a back size is a filled polygon of no area
*! (flat_heads), drawn with no ink.
*!
*! Output: test/fixtures/arrowhead_scheme_truth.json
*!
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_arrowhead_scheme_truth.do
*!
*! The git commit is read from a file `shell' wrote, never with shell=True.
*! The trailing python: block never calls back into Stata.  twoway only:
*! the output is the same before and after dash changes.

clear all
set more off
set linesize 255
set graphics off
version 19

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_za_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_za_bad' {
    display as error "extract_arrowhead_scheme_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _za_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_za_rc' | _rc {
    local _za_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_arrowhead_scheme_truth.do: `_za_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZA_REPO "`repo'"
global ZA_OUT "${ZA_REPO}/test/fixtures/arrowhead_scheme_truth.json"

local work "`c(tmpdir)'dash_arrowhead_scheme_probe"
capture mkdir "`work'"
global ZA_WORK "`work'"

quietly shell git -C "${ZA_REPO}" rev-parse HEAD > "${ZA_WORK}/git_head.txt"
global ZA_VERSION "`c(stata_version)'"
global ZA_BORN "`c(born_date)'"
global ZA_WHEN "`c(current_date)' `c(current_time)'"

* A scheme of this script's own, in the work folder: s2color with one
* plot's back size set, so the key markerstyle p# reads is seen.
tempname fh
file open `fh' using "${ZA_WORK}/scheme-zarrowbk.scheme", write text replace
file write `fh' "#include s2color" _n
file write `fh' "symbolsize p2back large" _n
file close `fh'
adopath ++ "${ZA_WORK}"

* _za_probe <id> <scheme> <command>: one twoway command under <scheme>,
* its log, its first plot's marker class values and its SVG.
capture program drop _za_probe
program define _za_probe
    gettoken id 0 : 0
    gettoken sch 0 : 0
    local cmd `"`0'"'
    local n = ${ZA_N} + 1
    global ZA_N `n'
    global ZA_K_`n' "`id'"
    global ZA_S_`n' "`sch'"
    global ZA_C_`n' `"`cmd'"'
    set scheme `sch'
    capture graph drop _all
    quietly log using "${ZA_WORK}/p`n'.log", replace text name(za)
    capture noisily twoway `cmd' name(g, replace)
    global ZA_RC_`n' = _rc
    quietly log close za
    global ZA_V_`n' ""
    if !${ZA_RC_`n'} {
        local s "`.g.plotregion1.plot1.style.marker.size.val'"
        local a "`.g.plotregion1.plot1.style.marker.angle.val'"
        local b "`.g.plotregion1.plot1.style.marker.backsize.val'"
        local w "`.g.plotregion1.plot1.style.marker.linestyle.width.val'"
        foreach v in s a b w {
            if "``v''" == "" local `v' "."
        }
        global ZA_V_`n' "`s' `a' `b' `w'"
        quietly capture graph export "${ZA_WORK}/p`n'.svg", name(g) replace as(svg)
    }
    capture graph drop _all
end
global ZA_N 0

* _za_keys <scheme>: the scheme's symbolsize and anglestyle keys the
* heads read, as .__SCHEME holds them once a graph is drawn under it.
capture program drop _za_keys
program define _za_keys
    args sch
    local out ""
    foreach k in p p1 p2 p3 pback p1back p2back p3back parrow parrowbarb ci histback backsymbol {
        local v "`.__SCHEME.symbolsize.`k''"
        if "`v'" == "" local v "."
        local out "`out' symbolsize|`k'|`v'"
    }
    foreach k in p p1 parrow {
        local v "`.__SCHEME.anglestyle.`k''"
        if "`v'" == "" local v "."
        local out "`out' anglestyle|`k'|`v'"
    }
    global ZA_KEYS_`sch' "`out'"
end

clear
input y1 x1 y2 x2
1 1 3 2
2 4 4 3
end

* ---- Every shipped scheme: pcarrow's own head and p1-p3's.
global ZA_SCHEMES "stcolor stcolor_alt stgcolor stgcolor_alt stmono1 stmono2 stsj sttrans s2color s2color8 s2mono s2gcolor s1color s1mono s1rcolor s2manual s1manual s2gmanual economist sj meta stcolor_meta stcolor_mv stcoloralias stgcolor_meta stgcolor_mv"
foreach s of global ZA_SCHEMES {
    _za_probe pcarrow|`s' `s' pcarrow y1 x1 y2 x2,
    _za_keys `s'
    foreach p in p1 p2 p3 {
        _za_probe pcarrow-`p'|`s' `s' pcarrow y1 x1 y2 x2, pstyle(`p')
    }
}

* ---- The other arrow types under four schemes, own and p1-p3: the
* immediate form, both heads, recast() by its name and by its flags.
foreach s in s2color stcolor s1color economist {
    foreach p in "" p1 p2 p3 {
        local o = cond("`p'" == "", "", "pstyle(`p')")
        local t = cond("`p'" == "", "", "-`p'")
        _za_probe pcarrowi`t'|`s' `s' pcarrowi 1 1 3 2 2 4 4 3, `o'
        _za_probe pcbarrow`t'|`s' `s' pcbarrow y1 x1 y2 x2, `o'
        _za_probe recast`t'|`s' `s' pcspike y1 x1 y2 x2, recast(pcarrow) `o'
        _za_probe brecast`t'|`s' `s' pcspike y1 x1 y2 x2, recast(pcbarrow) `o'
    }
    _za_probe flags|`s' `s' pcspike y1 x1 y2 x2, recast(pcarrow pcarrow)
    _za_probe bflags|`s' `s' pcspike y1 x1 y2 x2, recast(pcbarrow pcbarrow)
}

* ---- msize(), barbsize() and mangle() given over a style, and the
* marker style options that reach the head.
foreach s in stcolor economist {
    foreach c in "p1-msize_large|pstyle(p1) msize(large)" ///
        "p1-msize_x2|pstyle(p1) msize(*2)" ///
        "p1-barb_medium|pstyle(p1) barbsize(medium)" ///
        "p1-barb_zero|pstyle(p1) barbsize(zero)" ///
        "p1-barb_x05|pstyle(p1) barbsize(*.5)" ///
        "p1-mangle_45|pstyle(p1) mangle(45)" ///
        "p2-all|pstyle(p2) msize(small) barbsize(small) mangle(20)" ///
        "own-barb_x2|barbsize(*2)" ///
        "own-msize_large|msize(large)" ///
        "mstyle_p1|mstyle(p1)" ///
        "mstyle_p2|mstyle(p2)" ///
        "pstyle_p1arrow|pstyle(p1arrow)" ///
        "p1-mstyle_p1arrow|pstyle(p1) mstyle(p1arrow)" ///
        "p1-mcolor|pstyle(p1) mcolor(red)" ///
        "p1-mlwidth|pstyle(p1) mlwidth(thick)" {
        gettoken key opt : c, parse("|")
        local opt = substr(`"`opt'"', 2, .)
        _za_probe opt-`key'|`s' `s' pcarrow y1 x1 y2 x2, `opt'
    }
}

* ---- The key markerstyle p# reads, on this script's own scheme.
foreach p in p1 p2 p3 {
    _za_probe chain-`p'|zarrowbk zarrowbk pcarrow y1 x1 y2 x2, pstyle(`p')
}
_za_keys zarrowbk
global ZA_SCHEMES "${ZA_SCHEMES} zarrowbk"
capture graph drop _all
capture erase "${ZA_WORK}/scheme-zarrowbk.scheme"

* ---- D80 batch 18: the named markerstyles' heads.  zarrownm is stcolor
* with the keys a named style's size, back size and angle could read set
* apart: ci's back size reads symbolsize ci (ci2's too), histogram's
* histback, none's backsymbol, p#box's and p#dot's symbolsize p# (not
* p#box); anglestyle ci is not read.
file open `fh' using "${ZA_WORK}/scheme-zarrownm.scheme", write text replace
file write `fh' "#include stcolor" _n
file write `fh' "symbolsize ci vhuge" _n
file write `fh' "symbolsize histback tiny" _n
file write `fh' "symbolsize backsymbol vhuge" _n
file write `fh' "symbolsize p1 tiny" _n
file write `fh' "symbolsize p1box vhuge" _n
file write `fh' "anglestyle ci 45" _n
file close `fh'
foreach s in stcolor s2color economist zarrownm {
    foreach m in ci ci2 histogram p1box p1dot none {
        _za_probe named-`m'|`s' `s' pcarrow y1 x1 y2 x2, mstyle(`m')
    }
}
_za_probe named-ci-mangle_45|stcolor stcolor pcarrow y1 x1 y2 x2, mstyle(ci) mangle(45)
capture graph drop _all
capture erase "${ZA_WORK}/scheme-zarrownm.scheme"

python:
import json
import math
import os
import re
from sfi import Macro


def G(k):
    return Macro.getGlobal(k)


def lines_of(path):
    """The log's lines, a continuation line ("> ...") joined to the one
    before it."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return []
    return [ln.strip() for ln in text.replace("\n> ", "").splitlines()]


_F = r"([-0-9.]+)"
_LINE = re.compile(r"<line\b([^>]*)/?>")
_ATTR = re.compile(r'([\w:-]+)="([^"]*)"')
_PATH = re.compile(r'<path id="(path_\w+)" d="([^"]*)"')
_USE = re.compile(r'<use xlink:href="#(path_\w+)" style="([^"]*)"')


def style(s):
    out = {}
    for part in s.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip().lower()
    return out


def near(p, q):
    return abs(p[0] - q[0]) < 0.06 and abs(p[1] - q[1]) < 0.06


def ang(u, v):
    nu, nv = math.hypot(*u), math.hypot(*v)
    c = (u[0] * v[0] + u[1] * v[1]) / (nu * nv)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def med(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def svg_numbers(path):
    """What the SVG draws: its heads (open or filled), each head's stroke
    length (TA), half-angle (at T) and barb depth (TB over the cosine of
    the half-angle), fill and outline, and the shafts that end at a head,
    in relative units (100 = the canvas's shorter side)."""
    with open(path, encoding="utf-8") as fh:
        txt = fh.read()
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', txt)
    W, H = float(vb.group(1)), float(vb.group(2))
    rs = min(W, H) / 100.0
    strokes, plain = [], []
    for m in _LINE.finditer(txt):
        a = dict(_ATTR.findall(m.group(1)))
        st = style(a.get("style", ""))
        d = {"p": (float(a["x1"]), float(a["y1"])),
             "q": (float(a["x2"]), float(a["y2"])),
             "stroke": st.get("stroke"),
             "width": float(st.get("stroke-width", "nan"))}
        (strokes if a.get("stroke-linecap") == "round" else plain).append(d)
    paths = {pid: [tuple(map(float, p.split()))
                   for p in re.findall(r"[ML]([\d.\- ]+)", dd)]
             for pid, dd in _PATH.findall(txt)}
    polys = {}
    for pid, st in _USE.findall(txt):
        if pid not in paths:
            continue
        s = style(st)
        rec = polys.setdefault(pid, {"pts": paths[pid]})
        if s.get("fill", "none") != "none":
            rec["fill"] = s["fill"]
        if s.get("stroke", "none") != "none":
            rec["stroke"] = s["stroke"]
            rec["width"] = float(s.get("stroke-width", "nan"))
    # Open heads: two round-capped strokes from one tip.
    tips = []
    for h in strokes:
        for t in tips:
            if near(t["T"], h["p"]):
                t["s"].append(h)
                break
        else:
            tips.append({"T": h["p"], "s": [h]})
    open_heads = [t for t in tips if len(t["s"]) == 2]
    # Filled heads: a polygon of four distinct points, T first.  D80
    # batch 18: a flat head -- T-A-B-C with A, B and C on the axis (angle
    # 0), two or three distinct points and no area -- is a filled head
    # too, drawn with no ink (flat_heads).
    filled = []
    flat = 0
    for rec in polys.values():
        pts = rec["pts"]
        dist = [q for i, q in enumerate(pts)
                if not any(near(q, r) for r in pts[:i])]
        if len(dist) == 4 and "fill" in rec:
            filled.append(dict(rec, dist=dist))
        elif (len(dist) in (2, 3) and "fill" in rec and len(pts) in (4, 5)
              and abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1]
                          - pts[(i + 1) % len(pts)][0] * pts[i][1]
                          for i in range(len(pts)))) < 1e-6):
            filled.append(dict(rec, dist=pts[:4]))
            flat += 1
    out = {"canvas": [W, H], "open_heads": len(open_heads),
           "filled_heads": len(filled)}
    if flat:
        out["flat_heads"] = flat
    heads_T = [t["T"] for t in open_heads] + [f["dist"][0] for f in filled]
    lens, halfs, barbs, outl, outw, fills = [], [], [], set(), [], set()
    for t in open_heads:
        u = [(h["q"][0] - h["p"][0], h["q"][1] - h["p"][1]) for h in t["s"]]
        lens += [math.hypot(*v) / rs for v in u]
        halfs.append(ang(u[0], u[1]) / 2.0)
        for h in t["s"]:
            outl.add(h["stroke"])
            outw.append(h["width"] / rs)
    for f in filled:
        T, A, B, C = f["dist"]
        ta = (A[0] - T[0], A[1] - T[1])
        tc = (C[0] - T[0], C[1] - T[1])
        tb = (B[0] - T[0], B[1] - T[1])
        half = ang(ta, tc) / 2.0
        lens.append(math.hypot(*ta) / rs)
        halfs.append(half)
        barbs.append(math.hypot(*tb) / rs / math.cos(math.radians(half)))
        fills.add(f.get("fill"))
        if "stroke" in f:
            outl.add(f["stroke"])
            outw.append(f["width"] / rs)
    if lens:
        out["size_rs"] = round(med(lens), 4)
        out["half_angle"] = round(med(halfs), 3)
    out["barb_rs"] = round(med(barbs), 4) if barbs else 0.0
    out["fill"] = sorted(c for c in fills if c)
    out["outline"] = sorted(c for c in outl if c)
    out["outline_w_rs"] = round(med(outw), 4) if outw else None
    sh = [s for s in plain
          if any(near(s["p"], T) or near(s["q"], T) for T in heads_T)]
    out["shafts"] = len(sh)
    out["shaft"] = sorted({s["stroke"] for s in sh if s["stroke"]})
    out["shaft_w_rs"] = round(sh[0]["width"] / rs, 4) if sh else None
    return out


work = G("ZA_WORK")
out = {"probes": {}, "schemes": {}}
for q in range(1, int(G("ZA_N")) + 1):
    path = os.path.join(work, "p%d.log" % q)
    lines = lines_of(path)
    rc = int(G("ZA_RC_%d" % q))
    row = {"cmd": G("ZA_C_%d" % q).strip(), "scheme": G("ZA_S_%d" % q),
           "rc": rc, "notes": [s for s in lines if s.startswith("(note:")]}
    cv = (G("ZA_V_%d" % q) or "").split()
    if len(cv) == 4:
        num = [None if v == "." else float(v) for v in cv]
        row.update({"class_size": num[0], "class_angle": num[1],
                    "class_backsize": num[2], "class_line_w": num[3]})
    svg = os.path.join(work, "p%d.svg" % q)
    if not rc and os.path.exists(svg):
        row.update(svg_numbers(svg))
    out["probes"][G("ZA_K_%d" % q)] = row
    for p in (svg, path):
        try:
            os.remove(p)
        except OSError:
            pass
for s in G("ZA_SCHEMES").split():
    keys = {}
    for tok in (G("ZA_KEYS_" + s) or "").split():
        cls, k, v = tok.split("|", 2)
        keys["%s %s" % (cls, k)] = None if v == "." else v
    out["schemes"][s] = keys
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
    os.remove(os.path.join(work, "git_head.txt"))
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZA_VERSION"), "born_date": G("ZA_BORN"),
                "dash_commit": commit, "extracted": G("ZA_WHEN"),
                "source": "scripts/extract_arrowhead_scheme_truth.do",
                "keys": "probes: <picture>|<scheme>; pcarrow, pcarrow-p# "
                        "(every shipped scheme), pcarrowi, pcbarrow, "
                        "recast (pcspike recast(pcarrow)), brecast "
                        "(recast(pcbarrow)), each -p# under pstyle(p#), "
                        "flags/bflags (recast(pcarrow pcarrow), "
                        "recast(pcbarrow pcbarrow)), opt-<key> (options "
                        "over a style), chain-p# (scheme zarrowbk: s2color "
                        "with symbolsize p2back large), named-<style> "
                        "(mstyle(ci ci2 histogram p1box p1dot none) under "
                        "stcolor, s2color, economist and zarrownm: stcolor "
                        "with symbolsize ci vhuge, histback tiny, "
                        "backsymbol vhuge, p1 tiny, p1box vhuge and "
                        "anglestyle ci 45), named-ci-mangle_45; schemes: "
                        "<scheme> -> its .__SCHEME symbolsize and "
                        "anglestyle keys",
                "notes": "class_*: .style.marker size, angle (degrees), "
                         "backsize and linestyle width of plot 1, sizes "
                         "in relative units; from the SVG, in relative "
                         "units (100 = the canvas's shorter side): "
                         "open_heads (two round-capped strokes from one "
                         "tip) and filled_heads (a filled polygon T-A-B-C), "
                         "size_rs (TA), half_angle (degrees at T), barb_rs "
                         "(TB over cos(half_angle); 0 for open heads), "
                         "fill, outline and outline_w_rs (a filled head's "
                         "stroke is clipped to its inside: half of it is "
                         "drawn), shafts ending at a head, their colours "
                         "and shaft_w_rs; the medians over the heads; "
                         "flat_heads (only where there are any): filled "
                         "heads of no area (A, B and C on the axis at "
                         "angle 0), which draw no ink"}
with open(G("ZA_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", G("ZA_OUT"), len(out["probes"]), "probes")
end
