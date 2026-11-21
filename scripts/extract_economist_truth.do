*! extract_economist_truth.do -- WP-45 section 45-01 (PIC-4, PIC-7/PIC-8):
*! what twoway draws under economist for the note() box and for the lines
*! of the range, spike, drop-line and paired-coordinate plots, read from
*! twoway's own SVG export.
*!
*!   N_note     sysuse auto; scatter mpg weight, title("T") note("The note")
*!              scheme(economist): the note's box (rect x y w h, fill), its
*!              text (x y size fill anchor), the title's text, the graph
*!              size;
*!   N_note_pr  the same with plotregion(fcolor(red)): the plot region's
*!              rect; N_title_pr the title alone, N_note_only_pr the note
*!              alone, N_none_pr neither (the band each draws);
*!   N_sub_note_pr ... (S3 batch 10) the band with no title: subtitle("S")
*!              note("The note") (N_sub_note_pr), subtitle("S") alone
*!              (N_sub_pr), the two-line note("The note" "Line two")
*!              (N_note2_pr), caption("C") alone (N_caption_pr), and with
*!              the title, title("T") subtitle("S") with and without the
*!              note (N_title_sub_note_pr, N_title_sub_pr); each case adds
*!              the subtitle's, the caption's and the note's second line's
*!              texts;
*!   N_note_s2  the first graph under s2color;
*!   B_<case>   (S3 batch 15) the band's texts' places: title("T")
*!              subtitle("S") caption("C") note("The note") under
*!              economist with plotregion(fcolor(red)) (B_all), with the
*!              y axis on the left (yscale(alt), B_yalt), on a wide and
*!              a tall graph (xsize(8) ysize(4), B_wide; xsize(3)
*!              ysize(6), B_tall), and spanned beside a left y axis
*!              (B_span); title("T") subtitle("S") caption("C") placed
*!              right (position(1), position(5): B_pos) and centred
*!              (position(12), position(6): B_pc), and justified right
*!              and centre (B_jr, B_jc); B_nospan B_all's texts nospan
*!              beside a left y axis, B_nospan_pc title("T", nospan
*!              position(12)) note("The note", span), B_keyoff B_yalt's
*!              title, subtitle and caption under wtecn (a scheme written
*!              here: #include economist, yesno title_span no, yesno
*!              subtitle_span no, yesno caption_span no); B_s2 and B_s2alt
*!              title("T", position(11)) subtitle("S", position(1))
*!              caption("C", position(7)) note("The note") under
*!              s2color, the second with yscale(alt); each with the texts
*!              of note_case;
*!   W_<type>   rspike rcap rcapsym rline rconnected rarea (lo hi weight),
*!              pcspike pccapsym pcarrow pcbarrow (lo weight hi w2), spike
*!              dropline (price weight), under economist, s2color and wt45
*!              (a scheme written here: #include s2color, linewidth pother
*!              vvthick, linewidth p1arrowline vthick, linewidth parea
*!              vthin), so each line's chain is told apart: every stroke
*!              in the plot's colours as [tag, width, count, clipped], the
*!              width in relative units (SVG width / (min(W, H) / 100)).
*!              A clipped stroke is twoway's inside-aligned outline: the
*!              SVG draws it twice as wide and clips half away.
*!
*! twoway only: the output is the same before and after dash changes.
*! Settings are session-only (scheme() on each command, the wt45 file in
*! the probe directory); nothing is set permanently, graph set is never
*! called.
*!
*! Output: test/fixtures/economist_truth.json
*!
*! Run through the slot wrapper only:
*!
*!   DASH_REPO=<repo> sh <repo>/scripts/stata_slot.sh <scratch> <repo>/scripts/extract_economist_truth.do
*!
*! The git commit is read from a file `shell' wrote, never with shell=True.

clear all
set graphics off
set more off
set linesize 200

* Root (WP-30 P1.34): DASH_REPO, else the current directory when it is a
* dash tree; never another checkout.
local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_ze_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_ze_bad' {
    display as error "extract_economist_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
    exit 198
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/dash.ado"'
local _ze_rc = _rc
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if `_ze_rc' | _rc {
    local _ze_show = substr(`"`repo'"', 1, 200)
    display as error `"extract_economist_truth.do: `_ze_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
global ZE_REPO "`repo'"
global ZE_OUT "${ZE_REPO}/test/fixtures/economist_truth.json"

local work "`c(tmpdir)'dash_economist_probe"
capture mkdir "`work'"
global ZE_WORK "`work'"

quietly shell git -C "${ZE_REPO}" rev-parse HEAD > "${ZE_WORK}/git_head.txt"
global ZE_VERSION "`c(stata_version)'"
global ZE_BORN "`c(born_date)'"
global ZE_WHEN "`c(current_date)' `c(current_time)'"

* The user scheme (session only: a file in the probe directory).
tempname fh
file open `fh' using "${ZE_WORK}/scheme-wt45.scheme", write text replace
file write `fh' "#include s2color" _n
file write `fh' "linewidth pother vvthick" _n
file write `fh' "linewidth p1arrowline vthick" _n
file write `fh' "linewidth parea vthin" _n
file close `fh'
* S3 batch 15: economist with its title, subtitle and caption unspanned.
file open `fh' using "${ZE_WORK}/scheme-wtecn.scheme", write text replace
file write `fh' "#include economist" _n
file write `fh' "yesno title_span no" _n
file write `fh' "yesno subtitle_span no" _n
file write `fh' "yesno caption_span no" _n
file close `fh'
adopath ++ "${ZE_WORK}"

* The note.
sysuse auto, clear
twoway scatter mpg weight, title("T") note("The note") scheme(economist)
graph export "${ZE_WORK}/N_note.svg", replace
twoway scatter mpg weight, title("T") note("The note") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_note_pr.svg", replace
twoway scatter mpg weight, title("T") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_title_pr.svg", replace
twoway scatter mpg weight, note("The note") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_note_only_pr.svg", replace
twoway scatter mpg weight, scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_none_pr.svg", replace
twoway scatter mpg weight, title("T") note("The note") scheme(s2color)
graph export "${ZE_WORK}/N_note_s2.svg", replace
* S3 batch 10: the band with no title, and the subtitle's with the title.
twoway scatter mpg weight, subtitle("S") note("The note") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_sub_note_pr.svg", replace
twoway scatter mpg weight, subtitle("S") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_sub_pr.svg", replace
twoway scatter mpg weight, note("The note" "Line two") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_note2_pr.svg", replace
twoway scatter mpg weight, caption("C") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_caption_pr.svg", replace
twoway scatter mpg weight, title("T") subtitle("S") note("The note") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_title_sub_note_pr.svg", replace
twoway scatter mpg weight, title("T") subtitle("S") scheme(economist) plotregion(fcolor(red))
graph export "${ZE_WORK}/N_title_sub_pr.svg", replace
* S3 batch 15: the band's texts' places.
local _zb "scheme(economist) plotregion(fcolor(red))"
local _z4 `"title("T") subtitle("S") caption("C") note("The note")"'
twoway scatter mpg weight, `_z4' `_zb'
graph export "${ZE_WORK}/B_all.svg", replace
twoway scatter mpg weight, `_z4' yscale(alt) `_zb'
graph export "${ZE_WORK}/B_yalt.svg", replace
twoway scatter mpg weight, `_z4' xsize(8) ysize(4) `_zb'
graph export "${ZE_WORK}/B_wide.svg", replace
twoway scatter mpg weight, `_z4' xsize(3) ysize(6) `_zb'
graph export "${ZE_WORK}/B_tall.svg", replace
twoway scatter mpg weight, title("T", span) subtitle("S", span) caption("C", span) note("The note", span) yscale(alt) `_zb'
graph export "${ZE_WORK}/B_span.svg", replace
twoway scatter mpg weight, title("T", position(1)) subtitle("S", position(1)) caption("C", position(5)) `_zb'
graph export "${ZE_WORK}/B_pos.svg", replace
twoway scatter mpg weight, title("T", position(12)) subtitle("S", position(12)) caption("C", position(6)) `_zb'
graph export "${ZE_WORK}/B_pc.svg", replace
twoway scatter mpg weight, title("T", justification(right)) subtitle("S", justification(right)) caption("C", justification(right)) `_zb'
graph export "${ZE_WORK}/B_jr.svg", replace
twoway scatter mpg weight, title("T", justification(center)) subtitle("S", justification(center)) caption("C", justification(center)) `_zb'
graph export "${ZE_WORK}/B_jc.svg", replace
twoway scatter mpg weight, title("T", nospan) subtitle("S", nospan) caption("C", nospan) note("The note", nospan) yscale(alt) `_zb'
graph export "${ZE_WORK}/B_nospan.svg", replace
twoway scatter mpg weight, title("T", nospan position(12)) note("The note", span) `_zb'
graph export "${ZE_WORK}/B_nospan_pc.svg", replace
twoway scatter mpg weight, title("T") subtitle("S") caption("C") yscale(alt) scheme(wtecn) plotregion(fcolor(red))
graph export "${ZE_WORK}/B_keyoff.svg", replace
local _z3 `"title("T", position(11)) subtitle("S", position(1)) caption("C", position(7)) note("The note")"'
twoway scatter mpg weight, `_z3' scheme(s2color) plotregion(fcolor(red))
graph export "${ZE_WORK}/B_s2.svg", replace
twoway scatter mpg weight, `_z3' yscale(alt) scheme(s2color) plotregion(fcolor(red))
graph export "${ZE_WORK}/B_s2alt.svg", replace

* The widths.  _ze_col <k>: plot 1's line, area-line and marker-line
* colours (r g b) into global ZE_C_<k>.
capture program drop _ze_col
program define _ze_col
    args key
    local a "`.Graph.plotregion1.plot1.style.line.color.setting'"
    local b "`.Graph.plotregion1.plot1.style.area.linestyle.color.setting'"
    local c "`.Graph.plotregion1.plot1.style.marker.linestyle.color.setting'"
    global ZE_C_`key' "`a'|`b'|`c'"
end

generate lo = price - 1000
generate hi = price + 1000
generate w2 = weight + 100
global ZE_TYPES "rspike rcap rcapsym rline rconnected rarea pcspike pccapsym pcarrow pcbarrow spike dropline"
global ZE_SCHEMES "economist s2color wt45"
foreach s of global ZE_SCHEMES {
    foreach t of global ZE_TYPES {
        if inlist("`t'", "pcspike", "pccapsym", "pcarrow", "pcbarrow") {
            local cmd "`t' lo weight hi w2"
        }
        else if inlist("`t'", "spike", "dropline") {
            local cmd "`t' price weight"
        }
        else {
            local cmd "`t' lo hi weight"
        }
        twoway `cmd', scheme(`s')
        _ze_col `s'_`t'
        graph export "${ZE_WORK}/W_`s'_`t'.svg", replace
        graph drop _all
    }
}

python:
import json, os, re
from collections import Counter
from sfi import Macro


def G(k):
    return Macro.getGlobal(k)


work = G("ZE_WORK")


def read(name):
    with open(os.path.join(work, name + ".svg"), encoding="utf-8") as fh:
        return fh.read()


def size(svg):
    m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', svg)
    return float(m.group(1)), float(m.group(2))


def attrs(el):
    return dict(re.findall(r'([a-z:-]+)="([^"]*)"', el))


def style(a):
    return dict(p.split(":", 1) for p in a.get("style", "").split(";")
                if ":" in p)


def rects(svg, fill):
    out = []
    for el in re.findall(r"<rect [^>]*>", svg):
        a = attrs(el)
        if style(a).get("fill", "").upper() == fill.upper():
            out.append([float(a[k]) for k in ("x", "y", "width", "height")])
    return out


def texts(svg):
    out = []
    for el, body in re.findall(r"(<text [^>]*>)([^<]*)</text>", svg):
        a, st = attrs(el), style(attrs(el))
        out.append({"text": body, "x": float(a["x"]), "y": float(a["y"]),
                    "size": float(st["font-size"].rstrip("px")),
                    "fill": st.get("fill", "").lower(),
                    "anchor": a.get("text-anchor", "start")})
    return out


def note_case(name, plotregion=False):
    svg = read(name)
    w, h = size(svg)
    box = rects(svg, "#7B92A8")
    tx = texts(svg)
    case = {"graph": [w, h],
            "note_box": box[0] if box else None,
            "note_box_fill": "#7b92a8" if box else None,
            "note_text": next((t for t in tx if t["text"] == "The note"),
                              None),
            "title_text": next((t for t in tx if t["text"] == "T"), None),
            # S3 batch 10.
            "subtitle_text": next((t for t in tx if t["text"] == "S"),
                                  None),
            "caption_text": next((t for t in tx if t["text"] == "C"), None),
            "note_text2": next((t for t in tx if t["text"] == "Line two"),
                               None)}
    if plotregion:
        pr = rects(svg, "#FF0000")
        case["plotregion"] = pr[0] if pr else None
    return case


note = {"N_note": note_case("N_note"),
        "N_note_pr": note_case("N_note_pr", True),
        "N_title_pr": note_case("N_title_pr", True),
        "N_note_only_pr": note_case("N_note_only_pr", True),
        "N_none_pr": note_case("N_none_pr", True),
        "N_note_s2": note_case("N_note_s2"),
        "N_sub_note_pr": note_case("N_sub_note_pr", True),
        "N_sub_pr": note_case("N_sub_pr", True),
        "N_note2_pr": note_case("N_note2_pr", True),
        "N_caption_pr": note_case("N_caption_pr", True),
        "N_title_sub_note_pr": note_case("N_title_sub_note_pr", True),
        "N_title_sub_pr": note_case("N_title_sub_pr", True)}
# S3 batch 15.
band = {k: note_case(k, True) for k in
        ("B_all", "B_yalt", "B_wide", "B_tall", "B_span", "B_pos", "B_pc",
         "B_jr", "B_jc", "B_nospan", "B_nospan_pc", "B_keyoff", "B_s2",
         "B_s2alt")}


def hexof(rgb):
    # "62 100 125 %100": r g b, then an opacity Stata appends.
    try:
        r, g, b = (int(v) for v in rgb.split()[:3])
    except ValueError:
        return None
    return "#%02x%02x%02x" % (r, g, b)


widths = {}
for s in G("ZE_SCHEMES").split():
    widths[s] = {}
    for t in G("ZE_TYPES").split():
        svg = read("W_%s_%s" % (s, t))
        w, h = size(svg)
        unit = min(w, h) / 100.0
        cols = {c for c in (hexof(v) for v in G("ZE_C_%s_%s" % (s, t))
                            .split("|")) if c}
        groups = Counter()
        for el in re.findall(r"<(?:line|path|use|circle|polygon|polyline)"
                             r" [^>]*>", svg):
            tag = el[1:].split(" ", 1)[0]
            st = style(attrs(el))
            col = st.get("stroke", "").lower()
            if col not in cols or "stroke-width" not in st:
                continue
            clipped = "clip-path" in el
            groups[(tag, round(float(st["stroke-width"]) / unit, 3),
                    clipped)] += 1
        widths[s][t] = {"colours": sorted(cols), "strokes": sorted(
            [tag, rs, n, cl] for (tag, rs, cl), n in groups.items())}

out = {"note": note, "band": band, "widths": widths,
       "schemes": {"wt45": ("#include s2color\nlinewidth pother vvthick\n"
                            "linewidth p1arrowline vthick\n"
                            "linewidth parea vthin\n"),
                   "wtecn": ("#include economist\nyesno title_span no\n"
                             "yesno subtitle_span no\n"
                             "yesno caption_span no\n")},
       "_about": ("SVG user units, 720 per inch.  note: the box rect "
                  "[x, y, w, h] filled #7b92a8, the note and title texts, "
                  "the plot region rect where plotregion(fcolor(red)) was "
                  "drawn; subtitle_text, caption_text and note_text2 "
                  "the texts S, C and the note's second line Line two; "
                  "band: the same keys for the cases B_* (S3 batch 15).  "
                  "widths: twoway <type> lo hi weight (range), lo "
                  "weight hi w2 (pc), price weight (spike, dropline) on "
                  "sysuse auto; every stroke in plot 1's line, area-line "
                  "or marker-line colour as [tag, relative width, count, "
                  "clipped], relative = SVG width / (min(W, H) / 100); a "
                  "clipped stroke draws half its width (inside aligned).")}
try:
    with open(os.path.join(work, "git_head.txt")) as fh:
        commit = fh.read().strip()
except OSError:
    commit = ""
out["_meta"] = {"stata_version": G("ZE_VERSION"), "born_date": G("ZE_BORN"),
                "dash_commit": commit, "extracted": G("ZE_WHEN"),
                "source": "scripts/extract_economist_truth.do"}
with open(G("ZE_OUT"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
for f in os.listdir(work):
    if f.endswith(".svg") or f in ("git_head.txt", "scheme-wt45.scheme",
                                   "scheme-wtecn.scheme"):
        try:
            os.remove(os.path.join(work, f))
        except OSError:
            pass
print("wrote", G("ZE_OUT"))
end
