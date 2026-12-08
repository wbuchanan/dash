*! extract_graph_family53_truth.do
*! Measure, BY PROBING STATA ITSELF, what graph box, graph hbox, graph pie and
*! graph matrix accept, compute and draw (WP-53, trials T-53.1 to T-53.14).
*! It follows scripts/extract_graph_family_truth.do (WP-52), whose method
*! notes apply here unchanged.
*!
*! Parts, chosen by the environment variable GF_ONLY (empty = all):
*!
*!   W  the words: the spellings of -graph- and of box, hbox, pie and matrix
*!      that Stata takes, what it does with an overlay, its error lines
*!      (the -half- cases of graph matrix among them) and what each command
*!      leaves in r()
*!      -> test/fixtures/wp53_command_words_truth.json
*!   O  the options: every option and sub-option of the four commands with
*!      its minimum spelling, whether it takes a value, and Stata's refusal
*!      -> test/fixtures/box_options_truth.json     (box, hbox)
*!      -> test/fixtures/pie_options_truth.json
*!      -> test/fixtures/matrix_options_truth.json
*!   S  the box statistics: the quartiles, the median, the adjacent values
*!      and the outside values Stata DRAWS, read from its SVG through the
*!      value axis, beside the answers of -summarize, detail-, -_pctile-
*!      and -centile- on the same rows, unweighted and under aweights,
*!      fweights and pweights; and the rows a box uses when values are
*!      missing
*!      -> test/fixtures/box_stats_truth.json
*!   G  the geometry: every rectangle, line, circle, wedge and text of
*!      Stata's SVG for the layouts and options of the four commands
*!      -> test/fixtures/box_geometry_truth.json
*!      -> test/fixtures/pie_geometry_truth.json
*!      -> test/fixtures/matrix_layout_truth.json
*!
*! Run from a scratch directory (batch mode writes its log to the working
*! directory, and this script writes its probe lists, logs and SVGs there):
*!
*!   printf 'global dash_nobrowser 1\nadopath ++ "<repo>"\ndo "<repo>/scripts/extract_graph_family53_truth.do"\n' > <dir>/run_gf.do
*!   GF_ONLY=W sh <repo>/scripts/stata_slot.sh <dir> <dir>/run_gf.do
*!
*! No persistent setting is changed: a scheme is chosen with scheme() on the
*! command, and the session settings below end with the session.
*! ---------------------------------------------------------------------------

version 19
clear all
set more off
set linesize 255
set graphics off

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" {
    capture findfile dash.ado
    if _rc {
        display as error "extract_graph_family53_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if _rc {
    display as error "extract_graph_family53_truth.do: `repo' is not a dash tree"
    exit 601
}

global GF_REPO `"`repo'"'
global GF_WORK `"`c(pwd)'"'
global GF_ONLY : environment GF_ONLY
global GF_WHEN = c(current_date) + " " + c(current_time)
global GF_BORN = c(born_date)
global GF_VER  = c(stata_version)
quietly shell git -C "${GF_REPO}" rev-parse HEAD > "${GF_WORK}/git_head.txt"
foreach d in svg svgo geo stat {
    capture mkdir "${GF_WORK}/`d'"
}

* Stata's own help files, the source of part O's candidate names.  A file
* that is not found is printed and skipped, never guessed.
local k 0
foreach h in graph_box graph_pie graph_matrix cat_axis_label_options cat_axis_line_options marker_options line_options area_options textbox_options {
    local ++k
    capture findfile `h'.sthlp
    if _rc {
        display as text "GF help file `h'.sthlp not found; skipped"
        global GF_HLP_`k' ""
    }
    else global GF_HLP_`k' `"`r(fn)'"'
}

global GF_NHELP `k'

sysuse auto, clear
generate byte headroom5 = headroom > 3
generate byte trunk5 = trunk > 15
generate double neg = -weight
* Missing values: price missing in five rows, mpg in five others.
generate double pm = price
replace pm = . in 1/5
generate double mm = mpg
replace mm = . in 6/10
* Groups of one, two, three and 68 rows; a group whose values are all equal.
generate byte gsmall = cond(_n == 1, 1, cond(_n <= 3, 2, cond(_n <= 6, 3, 4)))
generate double same = cond(foreign, 5, mpg)
* A frequency weight (whole numbers, 1 to 5).
generate byte fwv = ceil(trunk / 5)
export delimited using "${GF_WORK}/auto53.csv", replace datafmt

* gf_rlist <command>: run it and list what it left in r().
capture program drop gf_rlist
program define gf_rlist
    `0'
    display "##RLIST"
    return list
end

* gf_cand <yvar> [weight] [if], over(<var>): for each group, the three
* quartiles by each rule Stata offers and the adjacent values that follow
* from them (the most extreme values within 1.5 interquartile ranges of
* the box), one CAND line a rule, and the rows themselves, one ROW line a
* row.
capture program drop gf_cand_row
program define gf_cand_row
    args y touse over g rule p25 p50 p75
    local lo = `p25' - 1.5 * (`p75' - `p25')
    local hi = `p75' + 1.5 * (`p75' - `p25')
    quietly summarize `y' if `touse' & `over' == `g' & `y' >= `lo' & `y' <= `hi', meanonly
    local alo = r(min)
    local ahi = r(max)
    quietly count if `touse' & `over' == `g' & (`y' < `lo' | `y' > `hi')
    display "CAND `g' `rule' " %21.15g `p25' " " %21.15g `p50' " " %21.15g `p75' " " %21.15g `alo' " " %21.15g `ahi' " " r(N)
end
capture program drop gf_cand
program define gf_cand
    syntax varname [aw fw pw] [if], over(varname)
    marksample touse
    markout `touse' `over'
    local wt
    local wv
    if "`weight'" != "" {
        local wt "[`weight'`exp']"
        local wv = substr("`exp'", 2, .)
        markout `touse' `wv'
    }
    quietly levelsof `over' if `touse', local(lv)
    foreach g of local lv {
        if "`weight'" != "pweight" {
            capture quietly summarize `varlist' `wt' if `touse' & `over' == `g', detail
            if !_rc gf_cand_row `varlist' `touse' `over' `g' summarize_detail `=r(p25)' `=r(p50)' `=r(p75)'
        }
        capture quietly _pctile `varlist' `wt' if `touse' & `over' == `g', percentiles(25 50 75)
        if !_rc gf_cand_row `varlist' `touse' `over' `g' pctile `=r(r1)' `=r(r2)' `=r(r3)'
        if "`weight'" == "" {
            capture quietly _pctile `varlist' if `touse' & `over' == `g', percentiles(25 50 75) altdef
            if !_rc gf_cand_row `varlist' `touse' `over' `g' pctile_altdef `=r(r1)' `=r(r2)' `=r(r3)'
            capture quietly centile `varlist' if `touse' & `over' == `g', centile(25 50 75)
            if !_rc gf_cand_row `varlist' `touse' `over' `g' centile `=r(c_1)' `=r(c_2)' `=r(c_3)'
        }
        forvalues i = 1/`=_N' {
            if `touse'[`i'] & `over'[`i'] == `g' {
                if "`wv'" == "" display "ROW `g' " %21.15g `varlist'[`i'] " 1"
                else display "ROW `g' " %21.15g `varlist'[`i'] " " %21.15g `wv'[`i']
            }
        }
    }
end

* gf_run <list> <folder>: run every probe of probes_<list>.txt.
capture program drop gf_run
program define gf_run
    args list sub
    capture confirm file "${GF_WORK}/probes_`list'.txt"
    if _rc exit
    tempname fh
    local n 0
    file open `fh' using "${GF_WORK}/probes_`list'.txt", read text
    file read `fh' line
    while r(eof) == 0 {
        local ++n
        file read `fh' line
    }
    file close `fh'
    capture log close gf`list'
    log using "${GF_WORK}/gf_`list'.log", text replace name(gf`list')
    local tab = char(9)
    local i 0
    file open `fh' using "${GF_WORK}/probes_`list'.txt", read text
    file read `fh' line
    while r(eof) == 0 {
        local ++i
        local p = strpos(`"`macval(line)'"', "`tab'")
        local id = substr(`"`macval(line)'"', 1, `p' - 1)
        local line = substr(`"`macval(line)'"', `p' + 1, .)
        local svg = substr(`"`macval(line)'"', 1, 1)
        local cmd = substr(`"`macval(line)'"', 3, .)
        capture graph drop _all
        display "##GF BEGIN `id'"
        capture noisily `cmd'
        local rc = _rc
        * A blank line: an error message can leave Stata flowing its output
        * into a paragraph, which would run the markers together.
        display ""
        display "##GF RC `id' `rc'"
        if `svg' & `rc' == 0 {
            capture graph export "${GF_WORK}/`sub'/`id'.svg", replace
            display "##GF SVG `id' " _rc
        }
        if mod(`i', 200) == 0 | `i' == `n' display "GF `list' `i'/`n'"
        file read `fh' line
    }
    file close `fh'
    log close gf`list'
end

* ---------------------------------------------------------------------------
* The probe lists.
* ---------------------------------------------------------------------------
python:
import hashlib, json, os, re
from sfi import Macro

GF_WORK = Macro.getGlobal("GF_WORK")
GF_REPO = Macro.getGlobal("GF_REPO")
GF_ONLY = Macro.getGlobal("GF_ONLY").strip()
for _old in ("W", "O1", "O1b", "O2", "G", "S"):
    try:
        os.remove(os.path.join(GF_WORK, "probes_%s.txt" % _old))
    except OSError:
        pass
FAMILIES = ("box", "hbox", "pie", "matrix")


def gf_part(p):
    return GF_ONLY in ("", p)


def gf_write(name, rows):
    """probes_<name>.txt: one line per probe, id TAB svg TAB command."""
    seen = set()
    with open(os.path.join(GF_WORK, "probes_%s.txt" % name), "w",
              encoding="utf-8") as fh:
        for pid, svg, cmd in rows:
            assert pid not in seen and "\t" not in cmd, pid
            seen.add(pid)
            fh.write("%s\t%d\t%s\n" % (pid, 1 if svg else 0, cmd))


def gf_prefixes(word):
    return [word[:k] for k in range(1, len(word) + 1)]


def gf_log(name):
    """{id: {"rc", "line", "lines", "svg_rc"}} from gf_<name>.log.  The log
    is read as one stream between the markers, so that output Stata flowed
    into a paragraph is read the same as output on lines of its own."""
    out = {}
    path = os.path.join(GF_WORK, "gf_%s.log" % name)
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    marks = list(re.finditer(r"##GF\s+(BEGIN|RC|SVG)\s+(\S+)", text))
    for k, m in enumerate(marks):
        kind, pid = m.group(1), m.group(2)
        if kind == "BEGIN":
            if k + 1 == len(marks):
                break
            nxt = marks[k + 1]
            assert nxt.group(1) == "RC" and nxt.group(2) == pid, pid
            body = [b.strip() for b in text[m.end():nxt.start()].split("\n")]
            body = [b for b in body if b]
            out[pid] = {"rc": int(re.match(r"\s+(\d+)", text[nxt.end():]).group(1)),
                        "line": body[0] if body else "", "lines": body,
                        "svg_rc": None}
        elif kind == "SVG":
            out[pid]["svg_rc"] = int(
                re.match(r"\s+(\d+)", text[m.end():]).group(1))
    return out


def gf_svg(sub, pid):
    """The bytes of a probe's SVG, or None."""
    try:
        with open(os.path.join(GF_WORK, sub, pid + ".svg"), "rb") as fh:
            return fh.read()
    except OSError:
        return None


def gf_meta():
    with open(os.path.join(GF_WORK, "git_head.txt"), encoding="utf-8") as fh:
        head = fh.read().strip()
    return {"stata_version": Macro.getGlobal("GF_VER"),
            "born_date": Macro.getGlobal("GF_BORN"),
            "dash_commit": head,
            "extracted": Macro.getGlobal("GF_WHEN"),
            "source": "scripts/extract_graph_family53_truth.do",
            "dataset": "sysuse auto, clear; headroom5 = headroom > 3; "
                       "trunk5 = trunk > 15; neg = -weight; pm = price, "
                       "missing in 1/5; mm = mpg, missing in 6/10; gsmall = "
                       "1 in row 1, 2 in rows 2-3, 3 in rows 4-6, else 4; "
                       "same = 5 if foreign, else mpg; fwv = ceil(trunk/5)"}


def gf_dump(name, doc):
    path = os.path.join(GF_REPO, "test", "fixtures", name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("GF wrote", path)


def gf_marks(data):
    """How many rectangles, circles and text elements an SVG holds."""
    if data is None:
        return None
    text = data.decode("utf-8", "replace")
    return {"rects": len(re.findall(r"<rect\b", text)),
            "circles": len(re.findall(r"<circle\b", text)),
            "texts": len(re.findall(r"<text\b", text))}



# ---- part W ---------------------------------------------------------------
W_GRAPH = ("g", "gr", "gra", "grap", "graph")
# What follows the type word in the plain command of each family.
W_REST = {"box": "price, over(rep78)", "hbox": "price, over(rep78)",
          "pie": ", over(rep78)", "matrix": "price mpg weight"}
# The plain command an overlay form is set beside.
W_PLAIN = {"box": "graph box price", "hbox": "graph hbox price",
           "pie": "graph pie price mpg", "matrix": "graph matrix price mpg"}
W_OVERLAY = {
    "box": (("scatter", "graph box price, over(rep78) || scatter mpg weight"),
            ("same", "graph box price || box mpg"),
            ("paren", "graph box price (box mpg)"),
            ("title", 'graph box price, over(rep78) || , title("x")')),
    "hbox": (("scatter", "graph hbox price, over(rep78) || scatter mpg weight"),
             ("same", "graph hbox price || hbox mpg"),
             ("paren", "graph hbox price (hbox mpg)"),
             ("title", 'graph hbox price, over(rep78) || , title("x")')),
    "pie": (("scatter", "graph pie, over(rep78) || scatter mpg weight"),
            ("same", "graph pie price mpg || pie weight length"),
            ("paren", "graph pie price mpg (pie weight length)"),
            ("title", 'graph pie, over(rep78) || , title("x")')),
    "matrix": (("scatter", "graph matrix price mpg weight || scatter mpg weight"),
               ("same", "graph matrix price mpg || matrix weight length"),
               ("paren", "graph matrix price mpg (matrix weight length)"),
               ("title", 'graph matrix price mpg weight || , title("x")')),
}
_W_BOX_ERRORS = (
    ("nothing", "graph %s"),
    ("string", "graph %s make"),
    ("novar", "graph %s price, over(nosuch)"),
    ("stat", "graph %s (mean) price"),
    ("iweight", "graph %s price [iw=mpg]"),
    ("aweight", "graph %s price [aw=mpg]"),
    ("fweight", "graph %s price [fw=fwv]"),
    ("pweight", "graph %s price [pw=mpg]"),
    ("weight_exp", "graph %s price [aw=weight/2]"),
    ("four_over", "graph %s price, over(foreign) over(rep78) over(headroom5) over(trunk5)"),
    ("three_over", "graph %s price, over(foreign) over(rep78) over(headroom5)"),
    ("two_yvars_three_over", "graph %s price mpg, over(foreign) over(rep78) over(headroom5)"),
    ("unknown_option", "graph %s price, junk"),
    ("no_obs", "graph %s price if price<0"),
    ("bad_name", "graph %s 1price"),
    ("over_twice", "graph %s price, over(rep78) over(rep78)"),
    ("over_two_vars", "graph %s price, over(rep78 foreign)"),
    ("over_empty", "graph %s price, over()"),
    ("over_string", "graph %s price, over(make)"),
    ("xtitle", "graph %s price, xtitle(a)"),
    ("same_twice", "graph %s price price"),
    ("total", "graph %s price, over(rep78, total)"),
    ("total_two_over", "graph %s price, over(rep78, total) over(foreign)"),
    ("sort_novar", "graph %s price, over(rep78, sort(nosuch))"),
    ("medtype_bad", "graph %s price, medtype(zz)"),
    ("stack", "graph %s price mpg, stack"),
    ("blabel", "graph %s price, blabel(bar)"),
    ("all_missing", "graph %s price if missing(rep78), over(rep78)"),
)
W_ERRORS = {
    "box": _W_BOX_ERRORS, "hbox": _W_BOX_ERRORS,
    "pie": (
        ("nothing", "graph %s"),
        ("string", "graph %s make"),
        ("one_var", "graph %s price"),
        ("two_vars_over", "graph %s price mpg, over(rep78)"),
        ("novar", "graph %s, over(nosuch)"),
        ("iweight", "graph %s price mpg [iw=weight]"),
        ("aweight", "graph %s price mpg [aw=weight]"),
        ("fweight", "graph %s price mpg [fw=fwv]"),
        ("pweight", "graph %s price mpg [pw=weight]"),
        ("unknown_option", "graph %s price mpg, junk"),
        ("no_obs", "graph %s price mpg if price<0"),
        ("no_obs_over", "graph %s if price<0, over(rep78)"),
        ("negative", "graph %s neg mpg"),
        ("negative_sum", "graph %s neg"),
        ("over_twice", "graph %s, over(rep78) over(foreign)"),
        ("over_two_vars", "graph %s, over(rep78 foreign)"),
        ("over_empty", "graph %s, over()"),
        ("over_string", "graph %s, over(make)"),
        ("over_suboption", "graph %s, over(rep78, sort)"),
        ("same_twice", "graph %s price price"),
        ("bad_name", "graph %s 1price mpg"),
        ("xtitle", "graph %s price mpg, xtitle(a)"),
        ("ytitle", "graph %s price mpg, ytitle(a)"),
        ("angle0_400", "graph %s price mpg, angle0(400)"),
        ("angle0_bad", "graph %s price mpg, angle0(zz)"),
        ("pie_0", "graph %s price mpg, pie(0, explode)"),
        ("pie_9", "graph %s price mpg, pie(9, explode)"),
        ("plabel_bad", "graph %s price mpg, plabel(1 zz)"),
        ("stat", "graph %s (mean) price mpg"),
    ),
    "matrix": (
        ("nothing", "graph %s"),
        ("one_var", "graph %s price"),
        ("string", "graph %s price make"),
        ("iweight", "graph %s price mpg [iw=weight]"),
        ("aweight", "graph %s price mpg [aw=weight]"),
        ("fweight", "graph %s price mpg [fw=fwv]"),
        ("pweight", "graph %s price mpg [pw=weight]"),
        ("unknown_option", "graph %s price mpg, junk"),
        ("no_obs", "graph %s price mpg if price<0"),
        ("same_twice", "graph %s price price"),
        ("bad_name", "graph %s 1price mpg"),
        ("over", "graph %s price mpg, over(rep78)"),
        ("half_2", "graph %s price mpg, half"),
        ("half_3", "graph %s price mpg weight, half"),
        ("half_2_diag3", 'graph %s price mpg, half diagonal(a b c)'),
        ("half_3_diag3", 'graph %s price mpg weight, half diagonal(a b c)'),
        ("diag3_2", 'graph %s price mpg, diagonal(a b c)'),
        ("diag2_2", 'graph %s price mpg, diagonal(a b)'),
        ("half_2_diag2", 'graph %s price mpg, half diagonal(a b)'),
        ("diag1_3", 'graph %s price mpg weight, diagonal(a)'),
        ("diag3_half_3", 'graph %s price mpg weight, diagonal(a b c) half'),
        ("half_3_diagq", 'graph %s price mpg weight, half diagonal("a" "b" "c")'),
        ("half_3_diagopts", "graph %s price mpg weight, half diagopts(color(red))"),
        ("half_3_title", 'graph %s price mpg weight, half title("t")'),
        ("half_3_msymbol", "graph %s price mpg weight, half msymbol(X)"),
        ("half_3_scale", "graph %s price mpg weight, half scale(1.5)"),
        ("half_3_maxes", "graph %s price mpg weight, half maxes(ylabel(#3))"),
        ("half_3_by", "graph %s price mpg weight, half by(foreign)"),
        ("xtitle", "graph %s price mpg, xtitle(a)"),
        ("xlabel", "graph %s price mpg, xlabel(#3)"),
        ("jitter_bad", "graph %s price mpg, jitter(zz)"),
        ("scale_bad", "graph %s price mpg, scale(zz)"),
        ("iscale_bad", "graph %s price mpg, iscale(zz)"),
        ("connect", "graph %s price mpg, connect(l)"),
        ("recast", "graph %s price mpg, recast(line)"),
    ),
}
# What each command leaves in r().
W_RESULTS = (
    ("box", "graph box price"), ("box_over", "graph box price, over(rep78)"),
    ("box_by", "graph box price, by(foreign)"),
    ("hbox_over", "graph hbox price mpg, over(foreign)"),
    ("pie_vars", "graph pie price mpg weight"),
    ("pie_over", "graph pie, over(rep78)"),
    ("pie_var_over", "graph pie price, over(rep78)"),
    ("pie_by", "graph pie, over(rep78) by(foreign)"),
    ("matrix", "graph matrix price mpg weight"),
    ("matrix_half", "graph matrix price mpg weight, half"),
    ("matrix_by", "graph matrix price mpg, by(foreign)"),
)


def w_probes():
    rows = []
    for g in W_GRAPH:
        for f in FAMILIES:
            rows.append(("gw-%s-%s" % (g, f), True,
                         "%s %s %s" % (g, f, W_REST[f])))
        rows.append(("gw-%s-twoway" % g, True,
                     "%s twoway scatter mpg weight" % g))
    for f in FAMILIES:
        for w in gf_prefixes(f):
            rows.append(("tw-%s-%s" % (f, w), True,
                         "graph %s %s" % (w, W_REST[f])))
        rows.append(("ovbase-%s" % f, True, W_PLAIN[f]))
        for key, cmd in W_OVERLAY[f]:
            rows.append(("ov-%s-%s" % (f, key), True, cmd))
        for key, form in W_ERRORS[f]:
            rows.append(("er-%s-%s" % (f, key), False, form % f))
    for key, cmd in W_RESULTS:
        rows.append(("rs-%s" % key, False, "gf_rlist " + cmd))
    return rows


if gf_part("W"):
    gf_write("W", w_probes())


# ---- part O ---------------------------------------------------------------
# Contexts: where a name is tried.  {S} is the option text.
def o_contexts(f):
    """(context, the command with {S} for the option text, the command
    without the option) for family f."""
    if f in ("box", "hbox"):
        base = "graph %s price mpg, over(rep78)" % f
        return [("top", base + " {S}", base),
                ("over", "graph %s price mpg, over(rep78, {S})" % f, base),
                ("over_label", "graph %s price mpg, over(rep78, label({S}))" % f, base),
                ("over_axis", "graph %s price mpg, over(rep78, axis({S}))" % f, base),
                ("yvaroptions", base + " yvaroptions({S})", base),
                ("box", base + " box(1, {S})", base),
                ("marker", base + " marker(1, {S})", base),
                ("medline", base + " medtype(line) medline({S})",
                 base + " medtype(line)"),
                ("medmarker", base + " medtype(marker) medmarker({S})",
                 base + " medtype(marker)"),
                ("lines", base + " cwhiskers lines({S})", base + " cwhiskers")]
    if f == "pie":
        base = "graph pie price mpg weight"
        over = "graph pie, over(rep78)"
        return [("top", base + ", {S}", base),
                ("top_over", over + " {S}", over),
                ("pie", base + ", pie(1, {S})", base),
                ("plabel", base + ", plabel(1 percent, {S})",
                 base + ", plabel(1 percent)"),
                ("ptext", base + ', ptext(0 20 "t", {S})',
                 base + ', ptext(0 20 "t")'),
                ("line", base + ", line({S})", base)]
    base = "graph matrix price mpg weight"
    return [("top", base + ", {S}", base),
            ("diagonal", base + ', diagonal("a" "b" "c", {S})',
             base + ', diagonal("a" "b" "c")'),
            ("diagopts", base + ", diagopts({S})", base),
            ("maxes", base + ", maxes({S})", base)]


# The options and sub-options the manual's syntax diagrams print for the
# four commands, with a value each is known to take ("" = a flag).
O_KNOWN_TOP = {
    "over": "foreign", "nofill": "", "missing": "", "allcategories": "",
    "ascategory": "", "assecondcategory": "", "asyvars": "", "cw": "",
    "outergap": "50", "boxgap": "20", "intensity": "50",
    "lintensity": "50", "pcycle": "1", "box": "1, color(red)",
    "medtype": "line", "medline": "lcolor(red)", "medmarker": "mcolor(red)",
    "cwhiskers": "", "lines": "lcolor(red)", "alsize": "30", "capsize": "5",
    "marker": "1, mcolor(red)", "nooutsides": "", "nolabel": "",
    "yvaroptions": 'relabel(1 "a")', "showyvars": "",
    "yalternate": "", "xalternate": "", "yreverse": "",
    "yscale": "range(0 20000)", "ylabel": "0 10000", "ytick": "0 10000",
    "ymlabel": "2500", "ymtick": "2500", "ytitle": '"t"',
    "text": '3000 50 "t"', "yline": "3000", "aspectratio": "1",
    "title": '"t"', "subtitle": '"t"', "note": '"t"', "caption": '"t"',
    "scheme": "s2color", "name": "gfn, replace",
    "saving": "gfsave, replace", "xsize": "4", "ysize": "3",
    "graphregion": "color(red)", "plotregion": "color(red)", "nodraw": "",
    "scale": "1.5", "by": "foreign", "legend": "off",
    # graph pie
    "angle0": "45", "noclockwise": "", "pie": "1, explode",
    "plabel": "_all percent", "ptext": '0 20 "t"', "line": "lcolor(red)",
    "sort": "", "descending": "",
    # graph matrix
    "half": "", "jitter": "5", "jitterseed": "1",
    "diagonal": '"a" "b" "c"', "diagopts": "color(red)", "iscale": "1.5",
    "maxes": "ylabel(#3)", "msymbol": "X", "mcolor": "red",
    "msize": "small", "mlabel": "make",
}
O_KNOWN_SUB = {
    "relabel": '1 "a"', "label": "labsize(small)", "axis": "lcolor(red)",
    "gap": "50", "sort": "1", "descending": "", "reverse": "", "total": "",
    "color": "red", "fcolor": "red", "lcolor": "red", "lwidth": "thick",
    "lpattern": "dash", "explode": "10", "format": "%9.1f",
    "size": "small", "msymbol": "X", "mcolor": "red", "msize": "small",
    "ylabel": "#3", "xlabel": "#3", "ytick": "#3", "xtick": "#3",
    "box": "", "margin": "small", "placement": "n",
}
O_GENERIC_TOP = ("1", '"t"', "red", "foreign", "0 5000", "small")
O_GENERIC_SUB = ("1", '"t"', "red", "small", "%9.1f", "inside")
O_CONTROL = "zzqx"
O_BAD = "zz_bad"


def o_help_names():
    """{name: {"sources": [...], "help_min": str or None}} from Stata's own
    help files (the names its option markup gives)."""
    out = {}

    def add(raw, src):
        name = raw.replace(":", "")
        if not re.match(r"^[a-z][a-z0-9_]*$", name) or len(name) > 32:
            return
        row = out.setdefault(name, {"sources": [], "help_min": None})
        if src not in row["sources"]:
            row["sources"].append(src)
        if ":" in raw and row["help_min"] is None:
            row["help_min"] = raw.split(":")[0]

    for k in range(1, int(Macro.getGlobal("GF_NHELP")) + 1):
        path = Macro.getGlobal("GF_HLP_%d" % k)
        if not path:
            continue
        stem = os.path.basename(path)
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for m in re.finditer(r"\{opth?\s+([a-z_:0-9]+)", text):
            add(m.group(1), stem)
        for m in re.finditer(r"\{cmdab:([a-z_:0-9]+)\}", text):
            add(m.group(1), stem)
        for m in re.finditer(r"\{cmd:([a-z][a-z0-9_]*)[(}]", text):
            add(m.group(1), stem + " (cmd)")
    return out


def o_candidates():
    """{name: {"sources", "help_min", "values"}}: the union of the manual's
    diagrams, the help files' names and twoway's options."""
    cand = o_help_names()
    for name in list(O_KNOWN_TOP) + list(O_KNOWN_SUB):
        row = cand.setdefault(name, {"sources": [], "help_min": None})
        row["sources"].insert(0, "syntax diagram")
    with open(os.path.join(GF_REPO, "test", "fixtures",
                           "unknown_option_truth.json"),
              encoding="utf-8") as fh:
        probes = json.load(fh)["probes"]
    for name, p in probes.items():
        row = cand.setdefault(name, {"sources": [], "help_min": None})
        row["sources"].append("twoway option")
        m = re.match(r"^[a-z0-9_]+\((.*)\)$", p.get("option") or "")
        if m:
            row["twoway_value"] = m.group(1)
    # A no-prefix is a word of its own: every name the diagrams or the
    # help give is also tried with it.
    for name in list(cand):
        if name.startswith("no") or not [
                s for s in cand[name]["sources"]
                if s != "twoway option" and not s.endswith("(cmd)")]:
            continue
        cand.setdefault("no" + name, {"sources": ["no-form of " + name],
                                      "help_min": None})
    return cand


def o_values(name, row, ctx):
    """The values tried for name in ctx, the likeliest first."""
    known = O_KNOWN_TOP if ctx == "top" else O_KNOWN_SUB
    vals = []
    for v in (known.get(name), O_KNOWN_TOP.get(name), O_KNOWN_SUB.get(name),
              row.get("twoway_value")):
        if v and v not in vals:
            vals.append(v)
    for v in (O_GENERIC_TOP if ctx == "top" else O_GENERIC_SUB):
        if v not in vals:
            vals.append(v)
    return vals


def o_names_for(ctx, cand):
    names = sorted(cand)
    if ctx != "top":
        names = [n for n in names
                 if not cand[n]["sources"][0].startswith("no-form")]
    return names + [O_CONTROL]


def o1_probes(cand):
    """Phase 1: every full name, bare, with its likeliest value and with a
    bad one."""
    rows, plan = [], {}
    for f in FAMILIES:
        for ctx, form, base in o_contexts(f):
            key = "o1-%s-%s" % (f, ctx)
            rows.append((key + "-base", True, base))
            for name in o_names_for(ctx, cand):
                vals = o_values(name, cand.get(name, {}), ctx)
                plan[(f, ctx, name)] = vals
                pid = "%s-%s" % (key, name)
                rows.append((pid + "-b", True, form.replace("{S}", name)))
                rows.append((pid + "-v0", True,
                             form.replace("{S}", "%s(%s)" % (name, vals[0]))))
                rows.append((pid + "-x", True,
                             form.replace("{S}", "%s(%s)" % (name, O_BAD))))
    return rows, plan


if gf_part("O"):
    O_CAND = o_candidates()
    O1_ROWS, O_PLAN = o1_probes(O_CAND)
    gf_write("O1", O1_ROWS)
    print("GF O candidates", len(O_CAND), "phase 1 probes", len(O1_ROWS))



# ---- part S: box statistics -----------------------------------------------
# (id, y variable, weight, over variable, qualifier).  Each is drawn as a
# box plot and, beside it, measured by gf_cand on the same rows.
S_CASES = (
    ("u_price_rep", "price", "", "rep78", ""),
    ("u_mpg_rep", "mpg", "", "rep78", ""),
    ("u_weight_for", "weight", "", "foreign", ""),
    ("u_small", "price", "", "gsmall", ""),
    ("u_same", "same", "", "foreign", ""),
    ("aw_price_rep", "price", "[aw=weight]", "rep78", ""),
    ("aw_mpg_rep", "mpg", "[aw=weight]", "rep78", ""),
    ("aw_mpg_gear", "mpg", "[aw=gear_ratio]", "rep78", ""),
    ("aw_small", "price", "[aw=weight]", "gsmall", ""),
    ("fw_price_rep", "price", "[fw=fwv]", "rep78", ""),
    ("fw_mpg_rep", "mpg", "[fw=fwv]", "rep78", ""),
    ("fw_small", "price", "[fw=fwv]", "gsmall", ""),
    ("pw_price_rep", "price", "[pw=weight]", "rep78", ""),
    ("pw_mpg_rep", "mpg", "[pw=weight]", "rep78", ""),
    ("pw_mpg_gear", "mpg", "[pw=gear_ratio]", "rep78", ""),
    ("pw_small", "price", "[pw=weight]", "gsmall", ""),
)
# Missing values (T-53.14): the picture, and the candidates on each set of
# rows the picture could have used.
S_MISSING = (
    # (id, the graph command, [(row set, y variable, qualifier, over)])
    ("two", "graph box pm mm, over(foreign)",
     [("own", "pm", "", "foreign"), ("both", "pm", "if !missing(mm)", "foreign"),
      ("own", "mm", "", "foreign"), ("both", "mm", "if !missing(pm)", "foreign")]),
    ("two_cw", "graph box pm mm, over(foreign) cw",
     [("own", "pm", "", "foreign"), ("both", "pm", "if !missing(mm)", "foreign"),
      ("own", "mm", "", "foreign"), ("both", "mm", "if !missing(pm)", "foreign")]),
    ("over_missing", "graph box price, over(rep78)", []),
    ("over_missing_m", "graph box price, over(rep78) missing", []),
    ("allcat", "graph box price if rep78 > 2, over(rep78) over(foreign) allcategories", []),
    ("nofill", "graph box price, over(rep78) over(foreign) nofill", []),
    ("fill", "graph box price, over(rep78) over(foreign)", []),
)


def s_probes():
    rows = []
    for sid, y, w, over, qual in S_CASES:
        for fam in ("box", "hbox"):
            if fam == "hbox" and sid not in ("u_price_rep", "aw_price_rep"):
                continue
            rows.append(("s-%s-%s" % (fam, sid), True,
                         "graph %s %s %s %s, over(%s) scheme(stcolor)"
                         % (fam, y, qual, w, over)))
        rows.append(("c-%s" % sid, False,
                     "gf_cand %s %s %s, over(%s)" % (y, qual, w, over)))
    for mid, cmd, cands in S_MISSING:
        rows.append(("m-%s" % mid, True, cmd + " scheme(stcolor)"))
        for k, (_set, y, qual, over) in enumerate(cands):
            rows.append(("mc-%s-%d" % (mid, k), False,
                         "gf_cand %s %s, over(%s)" % (y, qual, over)))
    return rows


if gf_part("S"):
    gf_write("S", s_probes())


# ---- part G: geometry ------------------------------------------------------
G_SCHEMES = ("stcolor", "s2color")
M4 = "price mpg weight length"
M6 = M4 + " turn displacement"
M8 = M6 + " gear_ratio headroom"
M12 = M8 + " trunk rep78 foreign neg"
# (id, command, drawn under both schemes?)
G_COMMANDS = (
    # graph box
    ("b1", "graph box price", True),
    ("b2", "graph box price, over(rep78)", True),
    ("b3", "graph box price, over(foreign) over(rep78)", True),
    ("b4", "graph box price weight, over(rep78)", True),
    ("b5", "graph box price, over(foreign) over(rep78) asyvars", True),
    ("b6", "graph box price, over(foreign) over(rep78) over(headroom5)", False),
    ("b7", "graph box price weight", False),
    ("b_total", "graph box price, over(rep78, total)", False),
    ("b_cline", "graph box price, over(rep78) medtype(cline)", False),
    ("b_line", "graph box price, over(rep78) medtype(line)", False),
    ("b_marker", "graph box price, over(rep78) medtype(marker)", False),
    ("b_cwhisk", "graph box price, over(rep78) cwhiskers", False),
    ("b_alsize", "graph box price, over(rep78) alsize(30)", False),
    ("b_alsize0", "graph box price, over(rep78) alsize(0)", False),
    ("b_capsize", "graph box price, over(rep78) capsize(5)", False),
    ("b_noout", "graph box price, over(rep78) nooutsides", False),
    ("b_boxgap", "graph box price weight, over(rep78) boxgap(50)", False),
    ("b_outergap", "graph box price, over(rep78) outergap(50)", False),
    ("b_gap", "graph box price, over(foreign, gap(200)) over(rep78)", False),
    ("b_intens", "graph box price, over(rep78) intensity(100)", False),
    ("b_mark", "graph box price, over(rep78) marker(1, msymbol(X) msize(large))", False),
    ("b_by", "graph box price, by(foreign)", False),
    ("b_by_total", "graph box price, over(rep78) by(foreign, total)", False),
    ("b_by_missing", "graph box price, by(rep78, missing)", False),
    ("b_title", 'graph box price, over(rep78) title("t") ytitle("y") note("n")', False),
    # graph hbox
    ("h1", "graph hbox price", True),
    ("h2", "graph hbox price, over(rep78)", True),
    ("h3", "graph hbox price, over(foreign) over(rep78)", True),
    ("h4", "graph hbox price weight, over(rep78)", True),
    ("h5", "graph hbox price, over(foreign) over(rep78) asyvars", True),
    ("h_total", "graph hbox price, over(rep78, total)", False),
    ("h_by", "graph hbox price, by(foreign)", False),
    # graph pie
    ("p1", "graph pie price mpg weight", True),
    ("p2", "graph pie, over(rep78)", True),
    ("p3", "graph pie price, over(rep78)", True),
    ("p_two", "graph pie price weight", False),
    ("p_sort", "graph pie, over(rep78) sort", False),
    ("p_sortd", "graph pie, over(rep78) sort descending", False),
    ("p_missing", "graph pie, over(rep78) missing", False),
    ("p_explode", "graph pie, over(rep78) pie(1, explode)", False),
    ("p_explode10", "graph pie, over(rep78) pie(2, explode(10))", False),
    ("p_color", "graph pie, over(rep78) pie(3, color(red))", False),
    ("p_plabel", "graph pie, over(rep78) plabel(_all percent)", False),
    ("p_plabel_sum", "graph pie, over(rep78) plabel(_all sum)", False),
    ("p_plabel_name", "graph pie, over(rep78) plabel(_all name)", False),
    ("p_plabel_gap", "graph pie, over(rep78) plabel(_all name, gap(10))", False),
    ("p_plabel_1", 'graph pie, over(rep78) plabel(1 "one")', False),
    ("p_ptext", 'graph pie, over(rep78) ptext(0 20 "t")', False),
    ("p_ptext90", 'graph pie, over(rep78) ptext(90 40 "t")', False),
    ("p_angle45", "graph pie, over(rep78) angle0(45)", False),
    ("p_angle0", "graph pie, over(rep78) angle0(0)", False),
    ("p_angle400", "graph pie, over(rep78) angle0(400)", False),
    ("p_noclock", "graph pie, over(rep78) noclockwise", False),
    ("p_line", "graph pie, over(rep78) line(lcolor(black) lwidth(thick))", False),
    ("p_intens", "graph pie, over(rep78) intensity(50)", False),
    ("p_legoff", "graph pie, over(rep78) legend(off)", False),
    ("p_title", 'graph pie, over(rep78) title("t") note("n")', False),
    ("p_by", "graph pie, over(rep78) by(foreign)", False),
    ("p_by_total", "graph pie, over(rep78) by(foreign, total)", False),
    ("p_allcat", "graph pie if rep78 > 2, over(rep78) by(foreign) allcategories", False),
    ("p_by_noallcat", "graph pie if rep78 > 2, over(rep78) by(foreign)", False),
    ("p_aw", "graph pie price mpg weight [aw=trunk]", False),
    ("p_fw", "graph pie [fw=fwv], over(rep78)", False),
    # missing values (T-53.14): the slices' shares tell the rows used
    ("p_mis", "graph pie pm mm", False),
    ("p_mis_cw", "graph pie pm mm, cw", False),
    ("p_mis_over", "graph pie pm, over(rep78)", False),
    ("p_mis_over_m", "graph pie pm, over(rep78) missing", False),
    # graph matrix
    ("m2", "graph matrix price mpg", True),
    ("m3", "graph matrix price mpg weight", True),
    ("m4", "graph matrix " + M4, True),
    ("m6", "graph matrix " + M6, False),
    ("m8", "graph matrix " + M8, True),
    ("m12", "graph matrix " + M12, False),
    ("m2_half", "graph matrix price mpg, half", False),
    ("m3_half", "graph matrix price mpg weight, half", False),
    ("m6_half", "graph matrix " + M6 + ", half", False),
    ("m3_diag", 'graph matrix price mpg weight, diagonal("a" "b" "c")', False),
    ("m3_diagopt", "graph matrix price mpg weight, diagopts(color(red) size(large))", False),
    ("m3_scale", "graph matrix price mpg weight, scale(1.5)", False),
    ("m3_iscale", "graph matrix price mpg weight, iscale(1.5)", False),
    ("m3_iscalem", "graph matrix price mpg weight, iscale(*1.5)", False),
    ("m3_maxes", "graph matrix price mpg weight, maxes(ylabel(#3) xlabel(#3))", False),
    ("m3_maxgrid", "graph matrix price mpg weight, maxes(ylabel(, grid) xlabel(, grid))", False),
    ("m3_jitter", "graph matrix price mpg weight, jitter(5) jitterseed(1)", False),
    ("m3_msym", "graph matrix price mpg weight, msymbol(X) mcolor(red) msize(large)", False),
    ("m3_aw", "graph matrix price mpg weight [aw=trunk]", False),
    ("m3_mlab", "graph matrix price mpg weight in 1/5, mlabel(make)", False),
    ("m3_title", 'graph matrix price mpg weight, title("t") note("n")', False),
    ("m3_by", "graph matrix price mpg weight, by(foreign)", False),
    ("m3_by_total", "graph matrix price mpg, by(foreign, total)", False),
    ("m3_mis", "graph matrix pm mm weight", False),
    ("m3_noobs", "graph matrix price mpg weight if price < 0", False),
)


def g_probes():
    rows = []
    for gid, cmd, both in G_COMMANDS:
        for s in (G_SCHEMES if both else G_SCHEMES[:1]):
            rows.append(("g-%s-%s" % (gid, s), True, "%s%sscheme(%s)" % (
                cmd, " " if "," in cmd else ", ", s)))
    return rows


if gf_part("G"):
    gf_write("G", g_probes())
end

gf_run W svg
gf_run S stat
gf_run G geo
gf_run O1 svgo

* Phases 1b and 2 of part O are written from the answers before them.
python:
def gf_hashes(sub, log):
    """{id: SHA-1 of the probe's SVG}; the SVG files are removed (a run of
    part O exports tens of thousands)."""
    out = {}
    for pid, r in log.items():
        if r["svg_rc"] != 0:
            continue
        path = os.path.join(GF_WORK, sub, pid + ".svg")
        try:
            with open(path, "rb") as fh:
                out[pid] = hashlib.sha1(fh.read()).hexdigest()
            os.remove(path)
        except OSError:
            pass
    return out


O1_LOG, O1_SHA = {}, {}


def o1_read(name):
    """Phase 1's verdict on every (family, context, name), from the logs
    read so far and gf_<name>.log."""
    log, sha = O1_LOG, O1_SHA
    more = gf_log(name)
    log.update(more)
    sha.update(gf_hashes("svgo", more))
    res = {}
    for (f, ctx, name), vals in O_PLAN.items():
        pid = "o1-%s-%s-%s" % (f, ctx, name)
        base = sha.get("o1-%s-%s-base" % (f, ctx))
        forms = [("b", None)] + [("v%d" % k, v) for k, v in enumerate(vals)]
        row = {"forms": {}, "base": base}
        for tag, val in forms + [("x", O_BAD)]:
            r = log.get(pid + "-" + tag)
            if r is None:
                continue
            row["forms"][tag] = {"rc": r["rc"], "line": r["line"],
                                 "value": val, "sha": sha.get(pid + "-" + tag)}
        row["bare"] = row["forms"]["b"]["rc"] == 0
        row["vtag"] = next((t for t, _v in forms[1:]
                            if t in row["forms"]
                            and row["forms"][t]["rc"] == 0), None)
        res[(f, ctx, name)] = row
    return res


def o_refused(res, f, ctx, name):
    """True when Stata answers name exactly as it answers a made-up word."""
    row, ctl = res[(f, ctx, name)], res[(f, ctx, O_CONTROL)]
    if row["bare"] or row["vtag"]:
        return False
    for tag, r in row["forms"].items():
        c = ctl["forms"].get(tag)
        if c is None or r["rc"] != c["rc"] or r["line"] != c["line"].replace(O_CONTROL, name):
            return False
    return True


def o1b_probes(res):
    """Phase 1b: the other values, for the names phase 1 neither accepted
    with a value nor refused as it refuses a made-up word."""
    rows = []
    for f in FAMILIES:
        for ctx, form, _base in o_contexts(f):
            for name in o_names_for(ctx, O_CAND):
                if (name == O_CONTROL or res[(f, ctx, name)]["vtag"]
                        or o_refused(res, f, ctx, name)):
                    continue
                for k, v in enumerate(O_PLAN[(f, ctx, name)]):
                    if k:
                        rows.append(("o1-%s-%s-%s-v%d" % (f, ctx, name, k),
                                     True, form.replace(
                                         "{S}", "%s(%s)" % (name, v))))
    return rows


def o2_probes(res):
    """Phase 2: every proper prefix of every accepted name, in the forms
    the full name was accepted in."""
    rows = []
    for f in FAMILIES:
        for ctx, form, _base in o_contexts(f):
            for name in o_names_for(ctx, O_CAND):
                row = res[(f, ctx, name)]
                if name == O_CONTROL or not (row["bare"] or row["vtag"]):
                    continue
                for k in range(1, len(name)):
                    pid = "o2-%s-%s-%s-%d" % (f, ctx, name, k)
                    if row["bare"]:
                        rows.append((pid + "-b", True,
                                     form.replace("{S}", name[:k])))
                    if row["vtag"]:
                        val = row["forms"][row["vtag"]]["value"]
                        rows.append((pid + "-v", True, form.replace(
                            "{S}", "%s(%s)" % (name[:k], val))))
    return rows


if gf_part("O"):
    O1B_ROWS = o1b_probes(o1_read("O1"))
    gf_write("O1b", O1B_ROWS)
    print("GF O phase 1b probes", len(O1B_ROWS))
end

gf_run O1b svgo

python:
if gf_part("O"):
    O1_RES = o1_read("O1b") if O1B_ROWS else o1_read("O1")
    O2_ROWS = o2_probes(O1_RES)
    gf_write("O2", O2_ROWS)
    print("GF O phase 2 probes", len(O2_ROWS))
end

gf_run O2 svgo

* ---------------------------------------------------------------------------
* The reader: logs and SVGs to JSON.
* ---------------------------------------------------------------------------
python:
_GF_PATH = re.compile(r"<path\b")


def gf_marks53(data):
    """How many rectangles, circles, paths and text elements an SVG holds."""
    if data is None:
        return None
    text = data.decode("utf-8", "replace")
    return {"rects": len(re.findall(r"<rect\b", text)),
            "circles": len(re.findall(r"<circle\b", text)),
            "paths": len(_GF_PATH.findall(text)),
            "texts": len(re.findall(r"<text\b", text))}


def w_fixture():
    log = gf_log("W")
    cmds = dict((pid, cmd) for pid, _svg, cmd in w_probes())

    def row(pid, **more):
        r = {"id": pid, "cmd": cmds[pid], "rc": log[pid]["rc"],
             "line": log[pid]["line"]}
        r.update(more)
        return r

    graph_words = []
    for g in W_GRAPH:
        rcs = dict((t, log["gw-%s-%s" % (g, t)]["rc"])
                   for t in FAMILIES + ("twoway",))
        same = dict((t, gf_svg("svg", "gw-%s-%s" % (g, t)) is not None
                     and gf_svg("svg", "gw-%s-%s" % (g, t))
                     == gf_svg("svg", "gw-graph-%s" % t))
                    for t in FAMILIES + ("twoway",))
        graph_words.append({
            "word": g, "rc": rcs, "same_graph_as_graph": same,
            "accepted": all(v == 0 for v in rcs.values()),
            "line": log["gw-%s-box" % g]["line"]})
    type_words = {}
    for f in FAMILIES:
        full = gf_svg("svg", "tw-%s-%s" % (f, f))
        rows, accepted = [], []
        for w in gf_prefixes(f):
            pid = "tw-%s-%s" % (f, w)
            same = full is not None and gf_svg("svg", pid) == full
            rows.append(row(pid, word=w, same_graph_as_full=same))
            if log[pid]["rc"] == 0 and same:
                accepted.append(w)
        # The minimum: the shortest prefix from which every longer one is
        # taken as the family itself.
        minimum = f
        for w in reversed(gf_prefixes(f)):
            if w in accepted:
                minimum = w
            else:
                break
        type_words[f] = {"min": minimum, "accepted": accepted, "rows": rows}
    overlay, errors, results = [], [], []
    for f in FAMILIES:
        plain = gf_marks53(gf_svg("svg", "ovbase-%s" % f))
        full = gf_marks53(gf_svg("svg", "gw-graph-%s" % f))
        for key, _cmd in W_OVERLAY[f]:
            pid = "ov-%s-%s" % (f, key)
            data = gf_svg("svg", pid)
            marks = gf_marks53(data)
            ref = plain if key in ("same", "paren") else full
            if marks is None:
                second = False
            elif key == "title":
                second = b">x</text>" in data
            else:
                second = marks != ref
            overlay.append(row(pid, family=f, form=key,
                               drawn=data is not None, marks=marks,
                               marks_without=ref, second_plot_marks=second))
        for key, _form in W_ERRORS[f]:
            errors.append(row("er-%s-%s" % (f, key), family=f, case=key))
    for key, cmd in W_RESULTS:
        got = log["rs-%s" % key]
        body = got["lines"]
        left = body[body.index("##RLIST") + 1:] if "##RLIST" in body else None
        results.append({"id": key, "cmd": cmd, "rc": got["rc"],
                        "return_list": left})
    gf_dump("wp53_command_words_truth.json", {
        "_meta": gf_meta(), "graph_words": graph_words,
        "type_words": type_words, "overlay": overlay, "errors": errors,
        "results": results})


if gf_part("W"):
    w_fixture()


# ---- part O ---------------------------------------------------------------
def o_fixtures():
    res = O1_RES
    log2 = gf_log("O2") if O2_ROWS else {}
    sha2 = gf_hashes("svgo", log2)
    # What an SVG means: (family, context, value or None, sha) -> the full
    # names that drew it in phase 1.
    drew = {}
    for (f, ctx, name), row in res.items():
        for tag in ("b", row["vtag"]):
            if tag and row["forms"][tag]["rc"] == 0 and row["forms"][tag]["sha"]:
                r = row["forms"][tag]
                if r["sha"] != row["base"]:
                    drew.setdefault((f, ctx, r["value"], r["sha"]), []).append(name)

    def option_row(f, ctx, name):
        row = res[(f, ctx, name)]
        tags = [t for t in ("b", row["vtag"])
                if t and row["forms"][t]["rc"] == 0]
        full = dict((t, row["forms"][t]["sha"]) for t in tags)
        seen = any(s is not None and s != row["base"] for s in full.values())
        same, taken, clashes = {}, {}, []
        for k in range(1, len(name)):
            ok_rc, ok_fx = True, True
            for t in tags:
                pid = "o2-%s-%s-%s-%d-%s" % (f, ctx, name, k,
                                             "b" if t == "b" else "v")
                r = log2[pid]
                if r["rc"] != 0:
                    ok_rc = ok_fx = False
                    continue
                got = sha2.get(pid)
                if got != full[t]:
                    ok_fx = False
                    if seen or got != row["base"]:
                        val = row["forms"][t]["value"]
                        named = [n for n in drew.get((f, ctx, val, got), [])
                                 if n.startswith(name[:k]) and n != name]
                        clashes.append({
                            "prefix": name[:k],
                            "resolved_to": named[0] if named else (
                                "no effect" if got == row["base"] else "unknown")})
            taken[k], same[k] = ok_rc, ok_fx
        good = same if seen else taken
        minimum = name
        for k in range(len(name) - 1, 0, -1):
            if good[k]:
                minimum = name[:k]
            else:
                break
        uniq = []
        for c in clashes:
            if c not in uniq:
                uniq.append(c)
        cand = O_CAND.get(name, {})
        vtag = row["vtag"]
        out = {
            "name": name, "min": minimum,
            "takes_value": ("optional" if row["bare"] and vtag else
                            "required" if vtag else "never"),
            "rc_bare": row["forms"]["b"]["rc"],
            "line_bare": row["forms"]["b"]["line"],
            "value": row["forms"][vtag]["value"] if vtag else None,
            "rc_value": row["forms"][vtag or "v0"]["rc"],
            "rc_bad": row["forms"]["x"]["rc"],
            "line_bad": row["forms"]["x"]["line"],
            "effect": "seen" if seen else "unseen",
            "by_rc_only": not seen,
            "clashes": uniq,
            "sources": cand.get("sources", []),
        }
        if cand.get("help_min"):
            out["help_min"] = cand["help_min"]
        return out

    review = []
    fams = {}
    for f in FAMILIES:
        fam = {"options": [], "subopts": {}, "refused": [],
               "value_form_not_found": [], "subopts_refused": {}}
        for ctx, form, base in o_contexts(f):
            rows, refused, lost = [], [], []
            for name in o_names_for(ctx, O_CAND):
                if name == O_CONTROL:
                    continue
                row = res[(f, ctx, name)]
                src = O_CAND[name]["sources"]
                if row["bare"] or row["vtag"]:
                    r = option_row(f, ctx, name)
                    rows.append(r)
                    if r["clashes"] or r["by_rc_only"] or (
                            r.get("help_min") and r["help_min"] != r["min"]):
                        review.append((f, ctx, r))
                elif o_refused(res, f, ctx, name):
                    if not all(s.endswith("(cmd)") or s.startswith("no-form")
                               for s in src):
                        refused.append({"name": name,
                                        "rc": row["forms"]["b"]["rc"],
                                        "line": row["forms"]["b"]["line"]})
                else:
                    lost.append({"name": name,
                                 "rc_bare": row["forms"]["b"]["rc"],
                                 "line_bare": row["forms"]["b"]["line"],
                                 "tried": [[r["value"], r["rc"], r["line"]]
                                           for t, r in sorted(row["forms"].items())
                                           if t.startswith("v")],
                                 "sources": src})
            ctl = res[(f, ctx, O_CONTROL)]["forms"]
            if ctx == "top":
                fam["options"], fam["refused"] = rows, refused
                fam["value_form_not_found"] = lost
            else:
                fam["subopts"][ctx] = rows
                fam["subopts_refused"][ctx] = {
                    "command": form, "rc": ctl["b"]["rc"],
                    "line": ctl["b"]["line"].replace(O_CONTROL, "<name>"),
                    "names": [r["name"] for r in refused],
                    "value_form_not_found": lost}
        fams[f] = fam
    meta = gf_meta()
    meta["method"] = ("phase 1: each full name bare, with values and with "
                      "%s; phase 2: each proper prefix in the accepted "
                      "forms; an accepted spelling is the option only when "
                      "its SVG equals the full name's" % O_BAD)
    gf_dump("box_options_truth.json",
            {"_meta": meta, "families": {"box": fams["box"],
                                         "hbox": fams["hbox"]}})
    gf_dump("pie_options_truth.json",
            {"_meta": meta, "families": {"pie": fams["pie"]}})
    gf_dump("matrix_options_truth.json",
            {"_meta": meta, "families": {"matrix": fams["matrix"]}})
    with open(os.path.join(GF_WORK, "review.txt"), "w", encoding="utf-8") as fh:
        fh.write("Rows of part O that need a human eye: a clashing prefix, "
                 "a minimum found by return code only, or a minimum that "
                 "differs from the help's.\n\n")
        for f, ctx, r in review:
            fh.write("%s %s %s: min %s%s%s%s\n" % (
                f, ctx, r["name"], r["min"],
                "; help says %s" % r["help_min"]
                if r.get("help_min") and r["help_min"] != r["min"] else "",
                "; by rc only" if r["by_rc_only"] else "",
                "; clashes %s" % ", ".join(
                    "%s->%s" % (c["prefix"], c["resolved_to"])
                    for c in r["clashes"]) if r["clashes"] else ""))
    print("GF O review rows", len(review))


if gf_part("O"):
    o_fixtures()



import math
import sys
sys.path.insert(0, os.path.join(GF_REPO, "scripts"))
import svg_truth

G_TOL = 1.0          # px of the SVG's own grid
_G_CIRCLE = re.compile(r"<circle\b([^>]*)>")
_G_ATTR = re.compile(r'([\w:-]+)="([^"]*)"')
_G_PATH = re.compile(r'<path d="([^"]*)" style="([^"]*)"')
_G_WEDGE = re.compile(
    r"^M([-0-9.]+) ([-0-9.]+) L([-0-9.]+) ([-0-9.]+) "
    r"A([-0-9.]+) ([-0-9.]+) ([-0-9.]+) ([01]) ([01]) ([-0-9.]+) ([-0-9.]+) Z$")
G_WHITE = (None, "", "none", "#ffffff")


def g_r(v, nd=2):
    return None if v is None else round(float(v), nd)


def g_style(text):
    st = dict(p.split(":", 1) for p in text.split(";") if ":" in p)
    fill = st.get("fill", "").lower()
    stroke = st.get("stroke", "").lower()
    return (None if fill in ("", "none") else fill,
            None if stroke in ("", "none") else stroke,
            float(st["stroke-width"]) if st.get("stroke-width") else None)


def g_circles(path):
    """Every <circle> in document order: cx, cy, r, fill, stroke."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    out = []
    for m in _G_CIRCLE.finditer(text):
        a = dict(_G_ATTR.findall(m.group(1)))
        fill, stroke, width = g_style(a.get("style", ""))
        out.append({"cx": float(a["cx"]), "cy": float(a["cy"]),
                    "r": float(a["r"]), "fill": fill, "stroke": stroke,
                    "stroke_width": width})
    return out


def g_deg(cx, cy, x, y):
    """The angle of (x, y) about (cx, cy), in degrees counter-clockwise
    from three o'clock (the SVG's y grows downwards)."""
    return math.degrees(math.atan2(cy - y, x - cx)) % 360.0


def g_wedges(path):
    """The pie's slices: Stata writes each as a path from the centre along
    a radius, round an arc and back, once filled and once stroked.  One row
    a slice, in drawing order: centre, radius, the angle the arc ends at
    (from_deg) and the angle of its first radius (to_deg), counter-clockwise
    from three o'clock, the span between them, fill and outline.  A path
    that is not such a wedge is kept as written under "other"."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    rows, at, other = [], {}, []
    for d, style in _G_PATH.findall(text):
        fill, stroke, width = g_style(style)
        m = _G_WEDGE.match(d)
        if m is None:
            other.append({"d": d, "fill": fill, "stroke": stroke,
                          "stroke_width": width})
            continue
        if d not in at:
            cx, cy, lx, ly, rx, ry, _rot, large, sweep, ex, ey = [
                float(v) for v in m.groups()]
            a_to, a_from = g_deg(cx, cy, lx, ly), g_deg(cx, cy, ex, ey)
            span = (a_to - a_from) % 360.0 if sweep else (a_from - a_to) % 360.0
            at[d] = len(rows)
            rows.append({"cx": g_r(cx), "cy": g_r(cy), "r": g_r(rx),
                         "ry": g_r(ry), "from_deg": g_r(a_from, 4),
                         "to_deg": g_r(a_to, 4), "span_deg": g_r(span, 4),
                         "large_arc": int(large), "sweep": int(sweep),
                         "fill": None, "stroke": None, "stroke_width": None})
        row = rows[at[d]]
        if fill:
            row["fill"] = fill
        if stroke:
            row["stroke"], row["stroke_width"] = stroke, width
    return rows, other


def g_lines(path):
    """Every line, one row each, except that four or more segments of one
    style on one straight line (a dashed grid line) are one row with the
    number of segments."""
    lines = svg_truth.svg_lines(path)
    out = []
    for kind, fixed, a, b in (("h", "y1", "x1", "x2"), ("v", "x1", "y1", "y2")):
        runs = {}
        for l in lines[kind]:
            runs.setdefault((g_r(l[fixed]), l["stroke"], l["width"]), []).append(l)
        for (at, stroke, width), run in runs.items():
            if len(run) >= 4:
                ends = [l[a] for l in run] + [l[b] for l in run]
                out.append({"kind": kind, "at": at, "from": g_r(min(ends)),
                            "to": g_r(max(ends)), "segments": len(run),
                            "stroke": stroke, "width": width})
            else:
                for l in run:
                    out.append({"kind": kind, "at": at, "from": g_r(l[a]),
                                "to": g_r(l[b]), "stroke": stroke,
                                "width": width, "dash": l.get("dasharray")})
    for l in lines["diag"]:
        out.append({"kind": "diag", "x1": g_r(l["x1"]), "y1": g_r(l["y1"]),
                    "x2": g_r(l["x2"]), "y2": g_r(l["y2"]),
                    "stroke": l["stroke"], "width": l["width"]})
    return out


def g_read(path):
    """Everything Stata drew, in px of the SVG."""
    rects = svg_truth.svg_rects(path)
    pr = svg_truth.svg_plotregion(path)
    circles = g_circles(path)
    wedges, other = g_wedges(path)
    doc = {"graph_px": {"w": rects[0]["w"], "h": rects[0]["h"]},
           "plotregion_px": None if pr is None else {
               "x0": g_r(pr["left"]), "y0": g_r(pr["top"]),
               "x1": g_r(pr["right"]), "y1": g_r(pr["bottom"])},
           "rects": [{"x": g_r(r["x"]), "y": g_r(r["y"]), "w": g_r(r["w"]),
                      "h": g_r(r["h"]), "fill": r["fill"],
                      "stroke": r["stroke"], "stroke_width": r["stroke_width"],
                      "dash": r["dasharray"]} for r in rects[1:]],
           "lines": g_lines(path),
           "texts": [{"text": t["text"], "x": g_r(t["x"]), "y": g_r(t["y"]),
                      "size": t["size"], "fill": t.get("fill"),
                      "rotate": t.get("rotate"), "anchor": t.get("anchor")}
                     for t in svg_truth.svg_texts(path)]}
    if len(circles) <= 80:
        doc["circles"] = [{"cx": g_r(c["cx"]), "cy": g_r(c["cy"]),
                           "r": g_r(c["r"]), "fill": c["fill"],
                           "stroke": c["stroke"],
                           "stroke_width": c["stroke_width"]}
                          for c in circles]
    else:
        doc["circles"] = {
            "n": len(circles),
            "filled": len([c for c in circles if c["fill"]]),
            "radii": sorted(set(g_r(c["r"]) for c in circles)),
            "fills": sorted(set(c["fill"] for c in circles if c["fill"])),
            "strokes": sorted(set(c["stroke"] for c in circles if c["stroke"])),
            "first": [{"cx": g_r(c["cx"]), "cy": g_r(c["cy"]), "r": g_r(c["r"]),
                       "fill": c["fill"], "stroke": c["stroke"]}
                      for c in circles[:6]]}
    if wedges:
        doc["wedges"] = wedges
    if other:
        doc["paths"] = other
    return doc


def gf_dump_rows(name, meta, probes):
    """A geometry fixture: one probe a line."""
    path = os.path.join(GF_REPO, "test", "fixtures", name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('{"_meta": %s,\n "probes": {\n' % json.dumps(meta, sort_keys=True))
        keys = sorted(probes)
        for k, key in enumerate(keys):
            fh.write("  %s: %s%s\n" % (
                json.dumps(key), json.dumps(probes[key], sort_keys=True),
                "," if k + 1 < len(keys) else ""))
        fh.write(" }\n}\n")
    print("GF wrote", path)


def g_fixture():
    log = gf_log("G")
    docs = {"b": {}, "h": {}, "p": {}, "m": {}}
    for gid, cmd, both in G_COMMANDS:
        for s in (G_SCHEMES if both else G_SCHEMES[:1]):
            pid = "g-%s-%s" % (gid, s)
            got = log.get(pid) or {}
            path = os.path.join(GF_WORK, "geo", pid + ".svg")
            row = {"cmd": cmd, "scheme": s, "rc": got.get("rc"),
                   "line": got.get("line")}
            if got.get("rc") == 0 and os.path.exists(path):
                row.update(g_read(path))
            docs[gid[0]]["%s-%s" % (gid, s)] = row
    meta = gf_meta()
    meta["units"] = "px of Stata's SVG at its default size (graph_px)"
    meta["angles"] = ("degrees counter-clockwise from three o'clock; a slice "
                      "runs clockwise from from_deg to to_deg when sweep is 0")
    box = dict(docs["b"])
    box.update(docs["h"])
    gf_dump_rows("box_geometry_truth.json", meta, box)
    gf_dump_rows("pie_geometry_truth.json", meta, docs["p"])
    gf_dump_rows("matrix_layout_truth.json", meta, docs["m"])


if gf_part("G"):
    g_fixture()


# ---- part S: the reader ----------------------------------------------------
S_RULES = ("summarize_detail", "pctile", "pctile_altdef", "centile")


def s_num(text):
    return None if text in (".", "") else float(text)


def s_cand(lines):
    """gf_cand's lines: {group: {"rules": {rule: [p25, p50, p75, adj_lo,
    adj_hi, n_outside]}, "rows": [[y, w], ...]}}."""
    out = {}
    for line in lines:
        p = line.split()
        if p and p[0] == "CAND":
            g = out.setdefault(p[1], {"rules": {}, "rows": []})
            g["rules"][p[2]] = [s_num(v) for v in p[3:8]] + [int(p[8])]
        elif p and p[0] == "ROW":
            g = out.setdefault(p[1], {"rules": {}, "rows": []})
            g["rows"].append([float(p[2]), float(p[3])])
    return out


def s_boxes(path, horizontal):
    """The boxes Stata drew, along the category axis: the box's two ends,
    the median line, the whiskers' far ends and the outside values, in the
    value axis's units."""
    reading = svg_truth.svg_axis_reading(path, "x" if horizontal else "y")
    fit, pairs = reading.get("fit"), reading.get("pairs")
    if not fit or fit["space"] != "linear":
        return None, None
    p0, v0 = pairs[0]
    upp = fit["units_per_px"]

    def val(px):
        return v0 + upp * (px - p0)

    pr = svg_truth.svg_plotregion(path)
    lines = svg_truth.svg_lines(path)
    across = lines["v"] if horizontal else lines["h"]   # medians, caps
    along = lines["h"] if horizontal else lines["v"]    # whiskers
    c_a, c_1, c_2 = ("y1", "x1", "x2") if horizontal else ("x1", "y1", "y2")
    a_1, a_2, a_v = ("y1", "y2", "x1") if horizontal else ("x1", "x2", "y1")
    boxes = []
    for r in svg_truth.svg_rects(path):
        if r["fill"] in G_WHITE:
            continue
        x0, y0, x1, y1 = r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]
        if (x0 < pr["left"] - G_TOL or x1 > pr["right"] + G_TOL
                or y0 < pr["top"] - G_TOL or y1 > pr["bottom"] + G_TOL):
            continue
        lo_c, hi_c = (y0, y1) if horizontal else (x0, x1)       # category span
        lo_v, hi_v = (x0, x1) if horizontal else (y0, y1)       # value span, px
        mid = (lo_c + hi_c) / 2.0
        med = [l[a_v] for l in across
               if abs(min(l[a_1], l[a_2]) - lo_c) <= G_TOL
               and abs(max(l[a_1], l[a_2]) - hi_c) <= G_TOL
               and lo_v - G_TOL <= l[a_v] <= hi_v + G_TOL]
        ends = [e for l in along if abs(l[c_a] - mid) <= G_TOL
                for e in (l[c_1], l[c_2])]
        caps = [abs(l[a_2] - l[a_1]) for l in across
                if abs((l[a_1] + l[a_2]) / 2.0 - mid) <= G_TOL
                and abs(l[a_2] - l[a_1]) < (hi_c - lo_c) - G_TOL
                and any(abs(l[a_v] - e) <= G_TOL for e in ends)]
        outs = [c["cx"] if horizontal else c["cy"] for c in g_circles(path)
                if c["fill"] and abs((c["cy"] if horizontal else c["cx"]) - mid) <= G_TOL]
        vals = sorted(val(v) for v in (lo_v, hi_v))
        far = sorted(val(v) for v in ends + [lo_v, hi_v])
        boxes.append({
            "at_px": g_r(mid), "width_px": g_r(hi_c - lo_c),
            "p25": vals[0], "p75": vals[1],
            "p50": val(med[0]) if med else None, "median_lines": len(med),
            "adj_lo": far[0], "adj_hi": far[-1],
            "whisker_segments": len(ends) // 2,
            "cap_px": sorted(set(g_r(c) for c in caps)),
            "outside": sorted(val(v) for v in outs)})
    # A box with no height (one row, or every row equal) is drawn as its
    # median line alone: a line across the category axis, in a series
    # colour (not the axis's black nor stcolor's grid), at no drawn box.
    for l in across:
        mid = (l[a_1] + l[a_2]) / 2.0
        if (l["stroke"] in ("#000000", "#f0f0f0")
                or any(abs(b["at_px"] - mid) <= G_TOL for b in boxes)):
            continue
        v = val(l[a_v])
        boxes.append({
            "at_px": g_r(mid), "width_px": g_r(abs(l[a_2] - l[a_1])),
            "p25": v, "p75": v, "p50": v, "median_lines": 1,
            "adj_lo": v, "adj_hi": v, "whisker_segments": 0, "cap_px": [],
            "outside": [], "line_only": True})
    boxes.sort(key=lambda b: b["at_px"])
    return boxes, abs(upp)


def s_match(box, rule, tol):
    """Which of Stata's drawn numbers a rule's answers explain."""
    names = ("p25", "p50", "p75", "adj_lo", "adj_hi")
    return dict((n, box[n] is not None and rule[k] is not None
                 and abs(box[n] - rule[k]) <= tol)
                for k, n in enumerate(names))


def s_rows(boxes, cand, tol):
    """One row a drawn box, set beside the group it stands for (the groups
    in ascending order, as Stata draws them)."""
    groups = sorted(cand, key=float)
    rows = []
    for k, box in enumerate(boxes):
        row = {"drawn": box, "group": None}
        if len(boxes) == len(groups):
            g = cand[groups[k]]
            row["group"] = groups[k]
            row["rows"] = g["rows"]
            row["candidates"] = g["rules"]
            row["explains"] = dict((name, s_match(box, r, tol))
                                   for name, r in g["rules"].items())
            row["quartile_rule"] = next(
                (n for n in S_RULES if n in g["rules"] and all(
                    row["explains"][n][q] for q in ("p25", "p50", "p75"))), "none")
            row["adjacent_rule"] = next(
                (n for n in S_RULES if n in g["rules"] and all(
                    row["explains"][n][q] for q in ("adj_lo", "adj_hi"))), "none")
            row["n_outside_drawn"] = len(box["outside"])
        rows.append(row)
    return rows


def s_fixture():
    log = gf_log("S")
    cases = {}
    for sid, y, w, over, qual in S_CASES:
        cand = s_cand((log.get("c-%s" % sid) or {}).get("lines", []))
        for fam in ("box", "hbox"):
            pid = "s-%s-%s" % (fam, sid)
            got = log.get(pid)
            if got is None:
                continue
            path = os.path.join(GF_WORK, "stat", pid + ".svg")
            row = {"cmd": "graph %s %s %s %s, over(%s)" % (fam, y, qual, w, over),
                   "y": y, "weight": w, "over": over, "rc": got["rc"],
                   "line": got["line"], "groups": sorted(cand, key=float)}
            if got["rc"] == 0 and os.path.exists(path):
                boxes, upp = s_boxes(path, fam == "hbox")
                if boxes is None:
                    row["note"] = "the value axis was not read"
                else:
                    row["tolerance"] = upp * 0.25 + 1e-9
                    row["value_per_px"] = upp
                    row["boxes_drawn"] = len(boxes)
                    row["boxes"] = s_rows(boxes, cand, row["tolerance"])
            cases["%s-%s" % (fam, sid)] = row
    missing = {}
    for mid, cmd, cands in S_MISSING:
        pid = "m-%s" % mid
        got = log.get(pid) or {}
        path = os.path.join(GF_WORK, "stat", pid + ".svg")
        row = {"cmd": cmd, "rc": got.get("rc"), "line": got.get("line")}
        if got.get("rc") == 0 and os.path.exists(path):
            boxes, upp = s_boxes(path, False)
            row["texts"] = [t["text"] for t in svg_truth.svg_texts(path)]
            if boxes is not None:
                tol = upp * 0.25 + 1e-9
                row["boxes_drawn"] = len(boxes)
                row["boxes"] = boxes
                sets = []
                for k, (name, y, qual, over) in enumerate(cands):
                    cand = s_cand((log.get("mc-%s-%d" % (mid, k)) or {}).get("lines", []))
                    sets.append({"rows": name, "y": y, "if": qual,
                                 "n": dict((g, len(v["rows"])) for g, v in cand.items()),
                                 "candidates": dict((g, v["rules"]) for g, v in cand.items())})
                    # Which drawn boxes this row set explains, by any rule.
                    hits = []
                    for b, box in enumerate(boxes):
                        for g, v in cand.items():
                            if any(all(s_match(box, r, tol).values())
                                   for r in v["rules"].values()):
                                hits.append({"box": b, "group": g})
                    sets[-1]["explains_boxes"] = hits
                row["row_sets"] = sets
        missing[mid] = row
    meta = gf_meta()
    meta["method"] = (
        "a box's numbers are read from Stata's SVG through the value axis's "
        "tick labels (a linear fit); a rule explains a drawn number that "
        "it meets within a quarter of a pixel (tolerance); candidates are summarize, detail; _pctile; "
        "_pctile, altdef; centile on the same rows; a rule's adjacent values "
        "are the most extreme rows within 1.5 interquartile ranges of its "
        "quartiles")
    gf_dump("box_stats_truth.json", {"_meta": meta, "cases": cases,
                                     "missing": missing})


if gf_part("S"):
    s_fixture()
end
