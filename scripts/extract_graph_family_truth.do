*! extract_graph_family_truth.do
*! Measure, BY PROBING STATA ITSELF, what graph bar, graph hbar and graph dot
*! accept and how they draw by default (WP-52, trials T-3 and T-4).
*!
*! Parts, chosen by the environment variable GF_ONLY (empty = all):
*!
*!   W  the words: the spellings of -graph- and of bar, hbar and dot that
*!      Stata takes, what it does with an overlay, and its error lines
*!      -> test/fixtures/wp52_command_words_truth.json
*!   O  the options: every option and sub-option of the three families with
*!      its minimum spelling, whether it takes a value, and Stata's refusal
*!      -> test/fixtures/gbar_options_truth.json   (bar, hbar)
*!      -> test/fixtures/gdot_options_truth.json   (dot)
*!   G  the default geometry of 24 commands (d6 in two forms) under two schemes, read from
*!      Stata's own SVG
*!      -> test/fixtures/graph_family_geometry_truth.json
*!   P  the options graph bar and graph hbar draw (WP-52 GB-2): one probe an
*!      option or suboption, under stcolor, with every rectangle, line and
*!      text of Stata's SVG
*!      -> test/fixtures/gbar_option_geometry_truth.json
*!   D  what graph dot draws (WP-52 GD-1, GD-2): one probe a layout, a
*!      guide, a marker or an option, under stcolor, with every circle and
*!      polygon of Stata's SVG beside part P's rectangles, lines and texts;
*!      Stata's refusals and what it leaves in r()
*!      -> test/fixtures/gdot_truth.json
*!
*! Run from a scratch directory (batch mode writes its log to the working
*! directory, and this script writes its probe lists, logs and SVGs there):
*!
*!   printf 'global dash_nobrowser 1\nadopath ++ "<repo>"\ndo "<repo>/scripts/extract_graph_family_truth.do"\n' > <dir>/run_gf.do
*!   GF_ONLY=W sh <repo>/scripts/stata_slot.sh <dir> <dir>/run_gf.do
*!
*! ---------------------------------------------------------------------------
*! METHOD
*!
*! A Python block writes each part's probes to a text file, one per line
*! (id, whether to export an SVG, the command).  Stata runs each line between
*! the markers
*!
*!     ##GF BEGIN <id>
*!     ##GF RC <id> <rc>
*!     ##GF SVG <id> <rc of the export>
*!
*! in a text log of its own, starting each probe with no graph in memory.  A
*! trailing Python block reads the logs and the SVGs and writes the JSON.  The
*! Python blocks never call back into Stata.
*!
*! A return code alone does not show what a spelling resolved to: a prefix of
*! one option can be taken as another and return 0.  So an accepted spelling
*! is also compared, byte for byte, by the SVG it draws against the SVG of the
*! full name.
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
        display as error "extract_graph_family_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if _rc {
    display as error "extract_graph_family_truth.do: `repo' is not a dash tree"
    exit 601
}

global GF_REPO `"`repo'"'
global GF_WORK `"`c(pwd)'"'
global GF_ONLY : environment GF_ONLY
global GF_WHEN = c(current_date) + " " + c(current_time)
global GF_BORN = c(born_date)
global GF_VER  = c(stata_version)
quietly shell git -C "${GF_REPO}" rev-parse HEAD > "${GF_WORK}/git_head.txt"
foreach d in svg svgo geo opt dot {
    capture mkdir "${GF_WORK}/`d'"
}

* Stata's own help files, the source of part O's candidate names.  A file
* that is not found is printed and skipped, never guessed.
local k 0
foreach h in graph_bar graph_dot blabel_option cat_axis_label_options cat_axis_line_options {
    local ++k
    capture findfile `h'.sthlp
    if _rc {
        display as text "GF help file `h'.sthlp not found; skipped"
        global GF_HLP_`k' ""
    }
    else global GF_HLP_`k' `"`r(fn)'"'
}

sysuse auto, clear
generate byte headroom5 = headroom > 3
generate byte trunk5 = trunk > 15
generate double neg = -weight

* gf_rlist <command>: run it and list what it left in r().
capture program drop gf_rlist
program define gf_rlist
    `0'
    display "##RLIST"
    return list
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
for _old in ("W", "O1", "O1b", "O2", "G"):
    try:
        os.remove(os.path.join(GF_WORK, "probes_%s.txt" % _old))
    except OSError:
        pass
FAMILIES = ("bar", "hbar", "dot")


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
            "source": "scripts/extract_graph_family_truth.do",
            "dataset": "sysuse auto, clear; headroom5 = headroom > 3; "
                       "trunk5 = trunk > 15; neg = -weight"}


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
W_OVERLAY = (
    ("scatter", "graph %s price, over(rep78) || scatter mpg weight"),
    ("bar", "graph %s price || bar mpg"),
    ("paren", "graph %s (mean) price (bar mpg)"),
    ("title", 'graph %s price, over(rep78) || , title("x")'),
)
W_ERRORS = (
    ("nothing", "graph %s"),
    ("string", "graph %s make"),
    ("novar", "graph %s price, over(nosuch)"),
    ("stat", "graph %s (foo) price"),
    ("iweight", "graph %s price [iw=mpg]"),
    ("pw_meanci", "graph %s (meanci) price [pw=mpg]"),
    ("four_over", "graph %s price, over(foreign) over(rep78) over(headroom5) over(trunk5)"),
    ("two_yvars_three_over", "graph %s price mpg, over(foreign) over(rep78) over(headroom5)"),
    ("unknown_option", "graph %s price, junk"),
    ("no_obs", "graph %s price if price<0"),
    # The yvars grammar's edges (WP-52 GB-1, 07dec2026); a row with rc 0
    # is a form Stata takes.
    ("asis_not_unique", "graph %s (asis) price, over(foreign)"),
    ("asis_string", "graph %s (asis) make"),
    ("asis_alone", "graph %s (asis)"),
    ("asis_later", "graph %s price (asis) mpg"),
    ("stat_alone", "graph %s (mean), over(rep78)"),
    ("stat_last", "graph %s (mean) price (median)"),
    ("two_stats", "graph %s (mean) (median) price"),
    ("short_stat", "graph %s (med) price"),
    ("p0", "graph %s (p0) price"),
    ("open_paren", "graph %s (mean price"),
    ("close_paren", "graph %s mean) price"),
    ("bad_name", "graph %s 1price"),
    ("over_twice", "graph %s price, over(rep78) over(rep78)"),
    ("over_two_vars", "graph %s price, over(rep78 foreign)"),
    ("xtitle", "graph %s price, xtitle(a)"),
    ("same_twice", "graph %s price price"),
    ("named", "graph %s (p25) lo=price (p75) hi=price"),
    ("count_alone", "graph %s (count), over(rep78)"),
    ("percent_alone", "graph %s (percent)"),
    ("weight_exp", "graph %s price [aw=weight/2]"),
    ("sort_novar", "graph %s price, over(rep78, sort(nosuch))"),
    ("over_empty", "graph %s price, over()"),
)


def w_probes():
    rows = []
    for g in W_GRAPH:
        for f in FAMILIES:
            rows.append(("gw-%s-%s" % (g, f), True,
                         "%s %s price, over(rep78)" % (g, f)))
        rows.append(("gw-%s-twoway" % g, True,
                     "%s twoway scatter mpg weight" % g))
    for f in FAMILIES:
        for w in gf_prefixes(f):
            rows.append(("tw-%s-%s" % (f, w), True,
                         "graph %s price, over(rep78)" % w))
        rows.append(("ovbase-%s" % f, True, "graph %s price" % f))
        for key, form in W_OVERLAY:
            rows.append(("ov-%s-%s" % (f, key), True, form % f))
        for key, form in W_ERRORS:
            rows.append(("er-%s-%s" % (f, key), False, form % f))
    return rows


if gf_part("W"):
    gf_write("W", w_probes())


# ---- part O ---------------------------------------------------------------
# Contexts: where a name is tried.  {S} is the option text.
def o_contexts(f):
    """(context, the command with {S} for the option text, the command
    without the option) for family f."""
    base = "graph %s price mpg, over(rep78)" % f
    ci = "graph %s (meanci) price mpg, over(rep78)" % f
    out = [("top", base + " {S}", base),
           ("over", "graph %s price mpg, over(rep78, {S})" % f, base),
           ("over_label", "graph %s price mpg, over(rep78, label({S}))" % f, base),
           ("over_axis", "graph %s price mpg, over(rep78, axis({S}))" % f, base),
           ("yvaroptions", base + " yvaroptions({S})", base)]
    if f == "dot":
        out += [("marker", base + " marker(1, {S})", base),
                ("dots", base + " dots({S})", base),
                ("lines", base + " linetype(line) lines({S})",
                 base + " linetype(line)"),
                ("rectangles", base + " linetype(rectangle) rectangles({S})",
                 base + " linetype(rectangle)")]
    else:
        out += [("blabel", base + " blabel(bar, {S})", base + " blabel(bar)"),
                ("bar", base + " bar(1, {S})", base)]
    out.append(("ciline", ci + " ciline({S})", ci))
    return out


# The options and sub-options the manual's syntax diagrams print for the
# three families, with a value each is known to take ("" = a flag).
O_KNOWN_TOP = {
    "over": "foreign", "nofill": "", "missing": "", "allcategories": "",
    "groupyvars": "", "ascategory": "", "assecondcategory": "",
    "asyvars": "", "percentages": "", "stack": "", "cw": "",
    "outergap": "50", "bargap": "20", "intensity": "50",
    "lintensity": "50", "pcycle": "1", "bar": "1, color(red)",
    "cilevel": "90", "ciline": "lcolor(red)", "nolabel": "",
    "yvaroptions": 'relabel(1 "a")', "showyvars": "", "blabel": "bar",
    "yalternate": "", "xalternate": "", "exclude0": "", "yreverse": "",
    "yscale": "range(0 9000)", "ylabel": "0 5000", "ytick": "0 5000",
    "ymlabel": "2500", "ymtick": "2500", "ytitle": '"t"',
    "text": '3000 50 "t"', "yline": "3000", "aspectratio": "1",
    "title": '"t"', "subtitle": '"t"', "note": '"t"', "caption": '"t"',
    "scheme": "s2color", "name": "gfn, replace",
    "saving": "gfsave, replace", "xsize": "4", "ysize": "3",
    "graphregion": "color(red)", "plotregion": "color(red)", "nodraw": "",
    "scale": "1.5", "by": "foreign", "legend": "off",
    "linegap": "20", "marker": "1, mcolor(red)", "linetype": "line",
    "ndots": "20", "dots": "mcolor(red)", "lines": "lcolor(red)",
    "rectangles": "fcolor(red)", "rwidth": "1", "extendline": "",
    "noextendline": "", "lowextension": "5", "highextension": "5",
}
O_KNOWN_SUB = {
    "relabel": '1 "a"', "label": "labsize(small)", "axis": "lcolor(red)",
    "gap": "50", "sort": "1", "descending": "", "reverse": "",
    "catlabellist": "1 3", "catlabeladdmax": "",
    "catlabelformat": "%9.1f", "position": "inside", "format": "%9.1f",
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

    for k in range(1, 6):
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


# ---- part G ---------------------------------------------------------------
G_SCHEMES = ("stcolor", "s2color")
G_COMMANDS = (
    ("b1", "graph bar price"),
    ("b2", "graph bar price, over(rep78)"),
    ("b3", "graph bar price, over(foreign) over(rep78)"),
    ("b4", "graph bar price mpg, over(rep78)"),
    ("b5", "graph bar price, over(foreign) over(rep78) asyvars"),
    ("b6", "graph bar price weight, over(rep78) stack"),
    ("b7", "graph bar (sum) price weight, over(rep78) stack percentages"),
    ("b8", "graph bar price, over(foreign) over(rep78) over(headroom5)"),
    ("b9", "graph bar price, over(rep78) blabel(bar)"),
    ("b10", "graph bar, over(rep78)"),
    ("h1", "graph hbar price"),
    ("h2", "graph hbar price, over(rep78)"),
    ("h3", "graph hbar price, over(foreign) over(rep78)"),
    ("h4", "graph hbar price mpg, over(rep78)"),
    ("h5", "graph hbar price, over(foreign) over(rep78) asyvars"),
    # WP-52 GB-3: the three structural rows the drawing tests add, under
    # the ids gbar_spec_samples.json gives them.
    ("ex0", "graph bar price, over(rep78) exclude0"),
    ("st1", "graph bar price neg, over(foreign) stack"),
    ("hb2", "graph hbar (median) price, over(rep78) over(foreign)"),
    ("d1", "graph dot price"),
    ("d2", "graph dot price, over(rep78)"),
    ("d3", "graph dot price mpg, over(rep78)"),
    ("d4", "graph dot price mpg, over(rep78) linegap(20)"),
    ("d5", "graph dot price, over(foreign) over(rep78)"),
    ("d6", "graph dot price, over(rep78) linetype(line)"),
    ("d6r", "graph dot price, over(rep78) linetype(rectangle)"),
)


def g_probes():
    rows = []
    for gid, cmd in G_COMMANDS:
        for s in G_SCHEMES:
            rows.append(("g-%s-%s" % (gid, s), True, "%s%sscheme(%s)" % (
                cmd, " " if "," in cmd else ", ", s)))
    return rows


if gf_part("G"):
    gf_write("G", g_probes())

# ---- part P: the options graph bar draws (WP-52 GB-2, D103) ---------------
# One probe per option or suboption with a drawn effect, under stcolor, each
# beside the plain command it changes.  The ids are gbar_spec_samples.json's.
P_B = "graph bar price, over(rep78) over(foreign)"
P_Y = "graph bar price mpg, over(foreign)"
P_H = "graph hbar price, over(rep78) over(foreign)"
P_C = "graph bar (meanci) price, over(rep78)"


def p_o(sub, cmd="bar"):
    return "graph %s price, over(rep78, %s) over(foreign)" % (cmd, sub)


P_COMMANDS = (
    ("o_base", P_B), ("o_ybase", P_Y), ("o_hbase", P_H), ("o_cibase", P_C),
    # the y variables
    ("o_showyv", P_Y + " showyvars"),
    ("o_showyv1", P_B + " showyvars"),
    ("o_showyvh", "graph hbar price mpg, over(foreign) showyvars"),
    ("o_yvrelab", P_Y + ' showyvars yvaroptions(relabel(1 "P" 2 "M"))'),
    ("o_yvgap", P_Y + " yvaroptions(gap(50))"),
    ("o_yvdesc", P_Y + " yvaroptions(descending)"),
    ("o_yvrev", P_Y + " yvaroptions(reverse)"),
    ("o_yvsort", P_Y + " yvaroptions(sort(1))"),
    ("o_yvlabel", P_Y + " showyvars yvaroptions(label(angle(45) labcolor(red)))"),
    ("o_yvaxis", P_Y + " showyvars yvaroptions(axis(lcolor(red)))"),
    ("o_asec", P_Y + " assecondcategory"),
    ("o_groupyv", P_Y + " groupyvars"),
    ("o_groupyvs", P_Y + " groupyvars showyvars"),
    ("o_nolab", P_Y + " nolabel"),
    # the two scales
    ("o_xalt", P_B + " xalternate"), ("o_yalt", P_B + " yalternate"),
    ("o_yrev", P_B + " yreverse"), ("o_hxalt", P_H + " xalternate"),
    ("o_hyalt", P_H + " yalternate"), ("o_hyrev", P_H + " yreverse"),
    # the bars' look and gaps
    ("o_inten", P_B + " intensity(50)"), ("o_intenm", P_B + " intensity(*.5)"),
    ("o_linten", P_B + " lintensity(50)"),
    ("o_bargap", P_Y + " bargap(20)"), ("o_bargapn", P_Y + " bargap(-30)"),
    ("o_outergap", P_B + " outergap(50)"),
    ("o_outergapm", P_B + " outergap(*2)"),
    ("o_barc", P_Y + " bar(1, color(red))"),
    ("o_barfc", P_Y + " bar(2, fcolor(green) lcolor(black))"),
    ("o_barbc", P_Y + " bar(1, bcolor(red))"),
    ("o_barfi", P_Y + " bar(1, bfintensity(50))"),
    ("o_barlw", P_Y + " bar(1, lwidth(thick) lcolor(black))"),
    ("o_barblw", P_Y + " bar(1, blwidth(thick) lcolor(black))"),
    ("o_barlp", P_Y + " bar(1, lwidth(thick) lcolor(black) lpattern(dash))"),
    ("o_barblp", P_Y + " bar(1, lwidth(thick) lcolor(black) blpattern(dash))"),
    ("o_barlsty", P_Y + " bar(1, lstyle(grid))"),
    ("o_barlal", P_Y + " bar(1, lwidth(vvthick) lcolor(red) lalign(outside))"),
    ("o_bartwo", P_Y + " bar(1, color(red)) bar(2, color(green))"),
    ("o_pcyc", "graph bar price, over(rep78) asyvars pcycle(2)"),
    # blabel()
    ("o_blbar", P_B + " blabel(bar)"), ("o_blname", P_Y + " blabel(name)"),
    ("o_blgroup", P_Y + " blabel(group)"),
    ("o_bltotal", "graph bar price mpg, over(foreign) stack blabel(total)"),
    ("o_blstack", "graph bar price mpg, over(foreign) stack blabel(bar)"),
    ("o_blpin", P_B + " blabel(bar, position(inside))"),
    ("o_blpcen", P_B + " blabel(bar, position(center))"),
    ("o_blpbase", P_B + " blabel(bar, position(base))"),
    ("o_blfmt", P_B + " blabel(bar, format(%9.1f))"),
    ("o_blgap", P_B + " blabel(bar, gap(3))"),
    ("o_blsize", P_B + " blabel(bar, size(large))"),
    ("o_blcolor", P_B + " blabel(bar, color(red))"),
    ("o_bltsty", P_B + " blabel(bar, tstyle(heading))"),
    ("o_blbox", P_B + " blabel(bar, box)"),
    ("o_blboxc", P_B + " blabel(bar, box bcolor(red))"),
    ("o_blboxf", P_B + " blabel(bar, box fcolor(yellow) lcolor(red) lwidth(thick))"),
    ("o_blboxp", P_B + " blabel(bar, box lcolor(red) lwidth(thick) lpattern(dash))"),
    ("o_blboxs", P_B + " blabel(bar, box lstyle(grid))"),
    ("o_blboxm", P_B + " blabel(bar, box margin(medium))"),
    ("o_blboxw", P_B + " blabel(bar, box blwidth(thick) blpattern(dash))"),
    ("o_hbl", P_H + " blabel(bar)"),
    ("o_hblpin", P_H + " blabel(bar, position(inside))"),
    ("o_hblpbase", P_H + " blabel(bar, position(base))"),
    # the confidence interval
    ("o_cilev", P_C + " cilevel(50)"),
    ("o_ciline", P_C + " ciline(lcolor(red) lwidth(thick) lpattern(dash))"),
    ("o_cilsty", P_C + " ciline(lstyle(grid))"),
    ("o_cilow", P_C + " blabel(bar, cilower)"),
    ("o_ciup", P_C + " blabel(bar, ciupper)"),
    ("o_ciboth", P_C + " blabel(bar, cilower ciupper)"),
    # over(): the labels
    ("o_onolabel", p_o("label(nolabels)")), ("o_oang", p_o("label(angle(45))")),
    ("o_osize", p_o("label(labsize(large))")),
    ("o_ocol", p_o("label(labcolor(red))")),
    ("o_ogap", p_o("label(labgap(3))")), ("o_oalt", p_o("label(alternate)")),
    ("o_olabsty", p_o("label(labstyle(heading))")),
    ("o_oticks", p_o("label(ticks)")),
    ("o_otlook", p_o("label(ticks tlcolor(red) tlwidth(thick) tlength(5))")),
    ("o_otin", p_o("label(ticks tposition(inside))")),
    ("o_otcross", p_o("label(ticks tposition(crossing))")),
    ("o_otlsty", p_o("label(ticks tlstyle(grid))")),
    ("o_otsty", p_o("label(tstyle(minor))")),
    ("o_hticks", p_o("label(ticks)", "hbar")),
    ("o_catfmt", p_o("catlabelformat(%9.1f)")),
    ("o_catlist", p_o("catlabellist(1 3)")),
    # over(): the axis
    ("o_axoff", p_o("axis(off)")), ("o_axnoline", p_o("axis(noline)")),
    ("o_axlook", p_o("axis(lcolor(red) lwidth(thick) lpattern(dash))")),
    ("o_axlsty", p_o("axis(lstyle(grid))")),
    ("o_axnoext", p_o("axis(noextend)")), ("o_axalt", p_o("axis(alternate)")),
    ("o_axouter", p_o("axis(outergap(5))")), ("o_axrev", p_o("axis(reverse)")),
    ("o_ax2off", "graph bar price, over(rep78) over(foreign, axis(off))"),
    ("o_ax2line", "graph bar price, over(rep78) over(foreign, axis(line lcolor(red)))"),
    ("o_haxalt", p_o("axis(alternate)", "hbar")),
    ("o_haxnoext", p_o("axis(noextend)", "hbar")),
    # the suboptions Stata's manual does not list for graph bar (measured
    # 07dec2026): a bar label's compass place and its box's size, a
    # category row's grid, an axis style and the category range
    ("o_blpls", "graph bar price, over(rep78) over(foreign) blabel(bar, placement(s))"),
    ("o_blple", "graph bar price, over(rep78) over(foreign) blabel(bar, placement(e))"),
    ("o_blplsw", "graph bar price, over(rep78) over(foreign) blabel(bar, placement(sw))"),
    ("o_blplin", "graph bar price, over(rep78) over(foreign) blabel(bar, position(inside) placement(n))"),
    ("o_blplcn", "graph bar price, over(rep78) over(foreign) blabel(bar, position(center) placement(n))"),
    ("o_blh", "graph bar price, over(rep78) over(foreign) blabel(bar, height(10))"),
    ("o_blht", "graph bar price, over(rep78) over(foreign) blabel(bar, height(10) alignment(top))"),
    ("o_blwl", "graph bar price, over(rep78) over(foreign) blabel(bar, width(8) justification(left))"),
    ("o_blwr", "graph bar price, over(rep78) over(foreign) blabel(bar, width(8) justification(right))"),
    ("o_blbxw", "graph bar price, over(rep78) over(foreign) blabel(bar, box width(8))"),
    ("o_blbxh", "graph bar price, over(rep78) over(foreign) blabel(bar, box height(10))"),
    ("o_blbxwh", "graph bar price, over(rep78) over(foreign) blabel(bar, box width(8) height(10) placement(e) justification(left) alignment(top))"),
    ("o_hblpln", "graph hbar price, over(rep78) over(foreign) blabel(bar, placement(n))"),
    ("o_hblbxw", "graph hbar price, over(rep78) over(foreign) blabel(bar, box width(8) height(5))"),
    ("o_lgrid", "graph bar price, over(rep78, label(grid)) over(foreign)"),
    ("o_lgridc", "graph bar price, over(rep78, label(grid glcolor(red))) over(foreign)"),
    ("o_lgridw", "graph bar price, over(rep78, label(grid glwidth(thick) glpattern(solid))) over(foreign)"),
    ("o_lgrids", "graph bar price, over(rep78, label(grid glstyle(minor))) over(foreign)"),
    ("o_lgrid2", "graph bar price, over(rep78) over(foreign, label(grid))"),
    ("o_hlgrid", "graph hbar price, over(rep78, label(grid)) over(foreign)"),
    ("o_axsty", "graph bar price, over(rep78, axis(style(horizontal_nogrid))) over(foreign)"),
    ("o_axstyd", "graph bar price, over(rep78, axis(style(horizontal_default))) over(foreign)"),
    ("o_axstynl", "graph bar price, over(rep78, axis(style(horizontal_noline))) over(foreign)"),
    ("o_ax2sty", "graph bar price, over(rep78) over(foreign, axis(style(horizontal_default)))"),
    ("o_haxsty", "graph hbar price, over(rep78, axis(style(horizontal_default))) over(foreign)"),
    ("o_axrng", "graph bar price, over(rep78, axis(range(0 200))) over(foreign)"),
    ("o_axrngm", "graph bar price, over(rep78, axis(range(-100 100))) over(foreign)"),
    ("o_haxrng", "graph hbar price, over(rep78, axis(range(0 200))) over(foreign)"),
    # taken and drawing nothing different (the SVG equals the plain one's)
    ("o_total", p_o("total")), ("o_addmax", p_o("catlabeladdmax")),
    ("o_axext", p_o("axis(extend)")), ("o_axfill", p_o("axis(fill)")),
    ("o_axtgap", p_o("axis(titlegap(5))")), ("o_ladd", p_o("label(add)")),
    ("o_lfmt", p_o("label(format(%9.1f))")),
    ("o_bllinegap", P_B + " blabel(bar, linegap(20))"),
    ("o_blang", P_B + " blabel(bar, angle(45))"),
    ("o_yvtotal", P_Y + " yvaroptions(total)"),
    ("o_blplx", "graph bar price, over(rep78) over(foreign) blabel(bar, placement(zzz))"),
    ("o_blbm", "graph bar price, over(rep78) over(foreign) blabel(bar, bmargin(large))"),
    ("o_blbex", "graph bar price, over(rep78) over(foreign) blabel(bar, bexpand)"),
    ("o_blnob", "graph bar price, over(rep78) over(foreign) blabel(bar, nobexpand)"),
    ("o_blw", "graph bar price, over(rep78) over(foreign) blabel(bar, width(8))"),
    ("o_lnogrid", "graph bar price, over(rep78, label(nogrid)) over(foreign)"),
    ("o_lglc", "graph bar price, over(rep78, label(glcolor(red))) over(foreign)"),
    ("o_lvallab", "graph bar price, over(rep78, label(valuelabel)) over(foreign)"),
    ("o_lcustom", "graph bar price, over(rep78, label(custom)) over(foreign)"),
    ("o_lnoresc", "graph bar price, over(rep78, label(norescale)) over(foreign)"),
    ("o_lgridng", "graph bar price, over(rep78, label(grid nogrid)) over(foreign)"),
    ("o_lgmin", "graph bar price, over(rep78, label(grid gmin gmax)) over(foreign)"),
    ("o_lgext", "graph bar price, over(rep78, label(grid gextend)) over(foreign)"),
    ("o_axstyx", "graph bar price, over(rep78, axis(style(horizontal_default)) label(noticks glcolor(red) labcolor(red) tlcolor(red))) over(foreign)"),
    ("o_axstynt", "graph bar price, over(rep78, axis(style(horizontal_notick))) over(foreign)"),
    ("o_axrng0", "graph bar price, over(rep78, axis(range(20 50))) over(foreign)"),
    # LAST: Stata takes the value label off the variable in memory for
    # the rest of the session (measured 07dec2026), so no probe follows.
    ("o_onolab", "graph bar price, over(foreign, nolabel)"),
)
#: The probes of the last block with the plain command each one equals.
P_SAME = {"o_total": "o_base", "o_addmax": "o_base", "o_axext": "o_base",
          "o_axfill": "o_base", "o_axtgap": "o_base", "o_ladd": "o_base",
          "o_lfmt": "o_base", "o_bllinegap": "o_blbar", "o_blang": "o_blbar",
          "o_yvtotal": "o_ybase",
          "o_blplx": "o_blple",
          "o_blbm": "o_blbar",
          "o_blbex": "o_blbar",
          "o_blnob": "o_blbar",
          "o_blw": "o_blbar",
          "o_lnogrid": "o_base",
          "o_lglc": "o_base",
          "o_lvallab": "o_base",
          "o_lcustom": "o_base",
          "o_lnoresc": "o_base",
          "o_lgridng": "o_lgrid",
          "o_lgmin": "o_lgrid",
          "o_lgext": "o_lgrid",
          "o_axstyx": "o_axstyd",
          "o_axstynt": "o_base",
          "o_axrng0": "o_base"}


def p_probes():
    return [(pid, True, "%s%sscheme(stcolor)" % (
        cmd, " " if "," in cmd else ", ")) for pid, cmd in P_COMMANDS]


if gf_part("P"):
    gf_write("P", p_probes())

# ---- part D: what graph dot draws (WP-52 GD-1, GD-2) -----------------------
D_B = "graph dot mpg, over(rep78)"
D_Y = "graph dot mpg trunk, over(rep78)"
D_2 = "graph dot mpg, over(rep78) over(foreign)"
D_M = "graph dot mpg trunk turn headroom, over(foreign)"

D_COMMANDS = (
    # the layout
    ("d_base", D_B), ("d_ybase", D_Y), ("d_2over", D_2), ("d_mbase", D_M),
    ("d_noover", "graph dot mpg trunk"),
    ("d_one", "graph dot mpg"),
    ("d_3over", "graph dot mpg, over(headroom5) over(rep78) over(foreign)"),
    ("d_lg0", D_Y + " linegap(0)"), ("d_lg20", D_Y + " linegap(20)"),
    ("d_lg50", D_Y + " linegap(50)"), ("d_lg100", D_Y + " linegap(100)"),
    ("d_lg200", D_Y + " linegap(200)"), ("d_lgneg", D_Y + " linegap(-50)"),
    ("d_lgbad", D_Y + " linegap(abc)"),
    ("d_bargap", D_Y + " bargap(20)"), ("d_bargap0", D_Y + " bargap(0)"),
    ("d_bargapn", D_Y + " bargap(-100)"),
    ("d_bargaplg", D_Y + " bargap(20) linegap(50)"),
    ("d_lgbargap", D_Y + " linegap(50) bargap(20)"),
    ("d_asy", D_2 + " asyvars"),
    ("d_nofill", D_2 + " nofill"), ("d_missing", D_2 + " missing"),
    ("d_outer", D_B + " outergap(50)"), ("d_outerm", D_B + " outergap(*2)"),
    ("d_ogap", "graph dot mpg, over(rep78, gap(50)) over(foreign)"),
    ("d_ogap2", "graph dot mpg, over(rep78) over(foreign, gap(200))"),
    ("d_ogapm", "graph dot mpg, over(rep78, gap(*3)) over(foreign)"),
    ("d_if", "graph dot mpg if foreign == 1, over(rep78)"),
    ("d_by", D_B + " by(foreign)"),
    ("d_wide", "graph dot weight, over(rep78)"),
    ("d_neg", "graph dot neg, over(rep78)"),
    ("d_negpos", "graph dot neg mpg, over(rep78)"),
    # the guide
    ("d_nd20", D_B + " ndots(20)"), ("d_nd1", D_B + " ndots(1)"),
    ("d_nd2", D_B + " ndots(2)"), ("d_nd3", D_B + " ndots(3)"),
    ("d_nd0", D_B + " ndots(0)"),
    ("d_ndneg", D_B + " ndots(-5)"), ("d_ndfrac", D_B + " ndots(20.5)"),
    ("d_ndtext", D_B + " ndots(abc)"), ("d_nd500", D_B + " ndots(500)"),
    ("d_noext", D_B + " noextendline"), ("d_ext", D_B + " extendline"),
    ("d_noextext", D_B + " noextendline extendline"),
    ("d_low", D_B + " lowextension(5)"), ("d_high", D_B + " highextension(5)"),
    ("d_lowhigh", D_B + " lowextension(5) highextension(10)"),
    ("d_noextlow", D_B + " noextendline lowextension(5)"),
    ("d_noexthigh", D_B + " noextendline highextension(5)"),
    ("d_lowbad", D_B + " lowextension(abc)"),
    ("d_lowneg", D_B + " lowextension(-5)"),
    ("d_ex0", D_B + " exclude0"), ("d_ex0noext", D_B + " exclude0 noextendline"),
    ("d_noextnd", D_B + " noextendline ndots(20)"),
    ("d_noexty", D_Y + " noextendline"),
    ("d_noextneg", "graph dot neg mpg, over(rep78) noextendline"),
    ("d_line", D_B + " linetype(line)"), ("d_rect", D_B + " linetype(rectangle)"),
    ("d_ltdot", D_B + " linetype(dot)"),
    ("d_ltfoo", D_B + " linetype(foo)"), ("d_ltl", D_B + " linetype(l)"),
    ("d_ltrect", D_B + " linetype(rect)"), ("d_ltr", D_B + " linetype(r)"),
    ("d_ltd", D_B + " linetype(d)"), ("d_ltdots", D_B + " linetype(dots)"),
    ("d_linenoext", D_B + " linetype(line) noextendline"),
    ("d_rectnoext", D_B + " linetype(rectangle) noextendline"),
    ("d_linelow", D_B + " linetype(line) lowextension(5) highextension(5)"),
    ("d_rectlow", D_B + " linetype(rectangle) lowextension(5) highextension(5)"),
    ("d_rw", D_B + " linetype(rectangle) rwidth(1.5)"),
    ("d_rw5", D_B + " linetype(rectangle) rwidth(5)"),
    ("d_rwl", D_B + " linetype(rectangle) rwidth(large)"),
    ("d_rwm", D_B + " linetype(rectangle) rwidth(*2)"),
    ("d_rwbad", D_B + " linetype(rectangle) rwidth(abc)"),
    ("d_rwdot", D_B + " rwidth(5)"),
    ("d_liney", D_Y + " linetype(line)"), ("d_recty", D_Y + " linetype(rectangle)"),
    ("d_linelg", D_Y + " linetype(line) linegap(50)"),
    # the guide's look
    ("d_dots", D_B + " dots(mcolor(red))"),
    ("d_dotssym", D_B + " dots(msymbol(D) msize(small))"),
    ("d_dotss", D_B + " dots(symbol(S))"),
    ("d_dotsfl", D_B + " dots(mfcolor(red) mlcolor(blue) mlwidth(medium) msize(medium))"),
    ("d_dotssty", D_B + " dots(mstyle(p2))"),
    ("d_dotsline", D_B + " linetype(line) dots(mcolor(red))"),
    ("d_lines", D_B + " linetype(line) lines(lcolor(red) lwidth(thick) lpattern(dash))"),
    ("d_linessty", D_B + " linetype(line) lines(lstyle(grid))"),
    ("d_linesdot", D_B + " lines(lcolor(red))"),
    ("d_rects", D_B + " linetype(rectangle) rectangles(fcolor(red) lcolor(blue) lwidth(thick))"),
    ("d_rectsc", D_B + " linetype(rectangle) rectangles(color(green))"),
    ("d_rectsp", D_B + " linetype(rectangle) rectangles(lcolor(blue) lpattern(dash) lwidth(medium))"),
    ("d_rectsfi", D_B + " linetype(rectangle) rectangles(fintensity(50))"),
    ("d_rectsdot", D_B + " rectangles(fcolor(red))"),
    ("d_rectslc", D_B + " linetype(rectangle) rectangles(lcolor(red))"),
    ("d_rectslw", D_B + " linetype(rectangle) rectangles(lwidth(thick))"),
    ("d_highbad", D_B + " highextension(abc)"),
    ("d_highneg", D_B + " highextension(-5)"),
    ("d_rwneg", D_B + " linetype(rectangle) rwidth(-1)"),
    # the markers
    ("d_m11", "graph dot mpg trunk turn headroom gear_ratio rep78 length weight displacement price foreign"),
    ("d_mov", D_Y + " marker(2, msymbol(D) mcolor(red))"),
    ("d_mov1", D_Y + " marker(1, msize(large) mfcolor(none) mlcolor(green) mlwidth(thick))"),
    ("d_movs", D_M + " marker(1, msymbol(S)) marker(2, msymbol(T)) marker(3, msymbol(X)) marker(4, msymbol(+))"),
    ("d_movh", D_M + " marker(1, msymbol(Oh)) marker(2, msymbol(Dh)) marker(3, msymbol(Sh)) marker(4, msymbol(Th))"),
    ("d_movsm", D_M + " marker(1, msymbol(o)) marker(2, msymbol(d)) marker(3, msymbol(s)) marker(4, msymbol(t))"),
    ("d_movsty", D_Y + " marker(1, mstyle(p3))"),
    ("d_mov9", D_Y + " marker(9, mcolor(red))"),
    ("d_mov0", D_Y + " marker(0, mcolor(red))"),
    ("d_movbad", D_Y + " marker(x, mcolor(red))"),
    ("d_movtwice", D_Y + " marker(1, mcolor(red)) marker(1, msymbol(D))"),
    ("d_movang", D_Y + " marker(1, msymbol(T) msangle(45))"),
    ("d_movlab", D_Y + " marker(1, mlabel(rep78))"),
    ("d_pcyc", D_M + " pcycle(2)"),
    ("d_mone", D_B + " marker(1, mcolor(red))"),
    # options of graph bar that graph dot takes
    ("d_stack", D_Y + " stack"), ("d_stack1", D_B + " stack"),
    ("d_bar", D_Y + " bar(1, color(red))"),
    ("d_inten", D_Y + " intensity(50)"), ("d_linten", D_Y + " lintensity(50)"),
    ("d_blabel", D_B + " blabel(bar)"), ("d_blabely", D_Y + " blabel(bar)"),
    ("d_blabelg", D_B + " blabel(group)"), ("d_blabeln", D_Y + " blabel(name)"),
    ("d_blabelt", D_Y + " blabel(total)"),
    ("d_blabelf", D_B + " blabel(bar, format(%5.1f) color(red) size(large))"),
    ("d_blabelp", D_B + " blabel(bar, position(inside))"),
    ("d_blabelc", D_B + " blabel(bar, position(center))"),
    ("d_blabelb", D_B + " blabel(bar, position(base))"),
    ("d_blabelgap", D_B + " blabel(bar, gap(5))"),
    ("d_ci", "graph dot (meanci) mpg, over(rep78)"),
    ("d_cilvl", "graph dot (meanci) mpg, over(rep78) cilevel(90)"),
    ("d_ciline", "graph dot (meanci) mpg, over(rep78) ciline(lcolor(red) lwidth(thick))"),
    ("d_ciy", "graph dot (meanci) mpg trunk, over(rep78)"),
    ("d_cinoext", "graph dot (meanci) mpg, over(rep78) noextendline"),
    # the y variables, the legend and the titles
    ("d_showyv", D_Y + " showyvars"), ("d_showyv1", D_B + " showyvars"),
    ("d_nolab", D_Y + " nolabel"), ("d_legoff", D_Y + " legend(off)"),
    ("d_percent", D_Y + " percentages"), ("d_asc", D_Y + " ascategory"),
    ("d_asec", D_Y + " assecondcategory"), ("d_groupyv", D_Y + " groupyvars"),
    ("d_yvrelab", D_Y + ' yvaroptions(relabel(1 "P" 2 "M"))'),
    ("d_yvgap", D_Y + " linegap(50) yvaroptions(gap(50))"),
    ("d_yvdesc", D_Y + " yvaroptions(descending)"),
    ("d_allc", D_2 + " asyvars allcategories"),
    ("d_cw", "graph dot mpg rep78, over(foreign) cw"),
    ("d_stats", "graph dot (median) price (sd) mpg, over(foreign)"),
    ("d_sort", "graph dot (median) price, over(rep78, sort(1) descending)"),
    ("d_orev", "graph dot mpg, over(rep78, reverse)"),
    ("d_orelab", 'graph dot mpg, over(foreign, relabel(1 "Dom" 2 "For"))'),
    # the value axis
    ("d_ytitle", D_B + ' ytitle("Miles per gallon")'),
    ("d_ylabel", D_B + " ylabel(15(5)30)"),
    ("d_ylabex", D_B + " exclude0 ylabel(15(5)30)"),
    ("d_ylabgrid", D_B + " ylabel(, grid)"),
    ("d_ylabnogrid", D_B + " ylabel(, nogrid)"),
    ("d_yrev", D_B + " yreverse"), ("d_yalt", D_B + " yalternate"),
    ("d_xalt", D_B + " xalternate"),
    ("d_ysc", D_B + " yscale(range(0 40))"),
    ("d_yscoff", D_B + " yscale(off)"),
    ("d_yline", D_B + " yline(20)"), ("d_ytick", D_B + " ytick(0(2)24)"),
    ("d_ymtick", D_B + " ymtick(0(1)24)"),
    ("d_text", D_B + ' text(10 50 "t")'),
    ("d_titles", D_B + ' title("T") subtitle("S") note("N") caption("C")'),
    # an over()'s axis and labels
    ("d_lgrid", "graph dot mpg, over(rep78, label(grid))"),
    ("d_lang", "graph dot mpg, over(rep78, label(angle(45) labcolor(red) labsize(large)))"),
    ("d_lticks", "graph dot mpg, over(rep78, label(ticks))"),
    ("d_lnolab", "graph dot mpg, over(rep78, label(nolabels))"),
    ("d_lalt", "graph dot mpg, over(rep78, label(alternate))"),
    ("d_axline", "graph dot mpg, over(rep78, axis(lcolor(red) lwidth(thick)))"),
    ("d_axnoline", "graph dot mpg, over(rep78, axis(noline))"),
    ("d_axoff", "graph dot mpg, over(rep78, axis(off))"),
    ("d_axouter", "graph dot mpg, over(rep78, axis(outergap(10)))"),
    ("d_axrev", "graph dot mpg, over(rep78, axis(reverse))"),
    ("d_axalt", "graph dot mpg, over(rep78, axis(alternate))"),
    ("d_axnoext", "graph dot mpg, over(rep78, axis(noextend))"),
    # Stata's refusals and results
    ("d_err_none", "graph dot"),
    ("d_err_string", "graph dot make"),
    ("d_err_noobs", "graph dot mpg if price < 0"),
    ("d_err_iw", "graph dot mpg [iw=weight]"),
    ("d_err_over", "graph dot mpg, over(nosuch)"),
    ("d_err_stat", "graph dot (foo) mpg"),
    ("d_err_4over", "graph dot mpg, over(foreign) over(rep78) over(headroom5) over(trunk5)"),
    ("d_err_3over2y", "graph dot mpg trunk, over(foreign) over(rep78) over(headroom5)"),
    ("d_err_junk", "graph dot mpg, junk"),
    ("d_err_xtitle", 'graph dot mpg, xtitle("x")'),
    ("d_results", "gf_rlist graph dot mpg, over(rep78)"),
    ("d_results2", "gf_rlist graph dot mpg trunk, over(rep78) over(foreign)"),
    ("d_results0", "gf_rlist graph dot mpg trunk"),
)


#: The suboptions of graph dot's own options: {table: (the command with
#: {S} where the suboptions go, {name: a value, or None for a word that
#: takes none})}.  Each name is probed in full, bare, and at every
#: shorter spelling.
_D_MARKER = {
    "msymbol": "D", "symbol": "D", "mcolor": "red", "msize": "large",
    "msangle": "45", "msymangle": "45", "mfcolor": "red", "mlcolor": "red",
    "mlwidth": "thick", "mlalign": "inside", "mlstyle": "p2", "mstyle": "p2",
    "mlpattern": "dash", "mfintensity": "50",
    "mlabel": "rep78", "mlabstyle": "p2", "mlabposition": "3",
    "mlabvposition": "rep78", "mlabgap": "2", "mlabangle": "45",
    "mlabtextstyle": "heading", "mlabsize": "large", "mlabcolor": "red",
    "mlabformat": "%9.0g", "mlabalignment": "top",
    "mlabjustification": "left", "mlabfontface": "Courier",
    "jitter": "5", "jitterseed": "1", "pstyle": "p2", "color": "red",
    "size": "large",
}
_D_LINE = {
    "lcolor": "red", "lwidth": "thick", "lpattern": "dash",
    "lalign": "inside", "lstyle": "grid", "pstyle": "p2", "color": "red",
    "clcolor": "red", "clwidth": "thick", "clpattern": "dash",
    "connect": "l",
}
_D_AREA = {
    "color": "red", "fcolor": "red", "fintensity": "50", "lcolor": "red",
    "lwidth": "thick", "lpattern": "dash", "lalign": "inside",
    "lstyle": "grid", "astyle": "ci", "pstyle": "p2", "bstyle": "p2",
    "bcolor": "red", "bfcolor": "red", "bfintensity": "50", "blcolor": "red",
    "blwidth": "thick", "blpattern": "dash", "blalign": "inside",
    "blstyle": "grid", "intensity": "50",
}
D_SUBS = {
    "marker": ("graph dot mpg trunk, over(rep78) marker(1, {S})", _D_MARKER),
    "dots": ("graph dot mpg trunk, over(rep78) dots({S})", _D_MARKER),
    "lines": ("graph dot mpg trunk, over(rep78) linetype(line) lines({S})", _D_LINE),
    "rectangles": ("graph dot mpg trunk, over(rep78) linetype(rectangle) rectangles({S})", _D_AREA),
}


def d_sub_probes():
    out = []
    for tab, (cmd, names) in D_SUBS.items():
        out.append(("s_%s__base" % tab, True,
                    cmd.replace("{S}", "") + " scheme(stcolor)"))
        for name, value in names.items():
            for k in range(1, len(name) + 1):
                sp = name[:k]
                arg = sp if value is None else "%s(%s)" % (sp, value)
                out.append(("s_%s__%s__%s" % (tab, name, sp), True,
                            cmd.replace("{S}", arg) + " scheme(stcolor)"))
            out.append(("s_%s__%s__bare" % (tab, name), False,
                        cmd.replace("{S}", name) + " scheme(stcolor)"))
    return out


def d_probes():
    return [(pid, not pid.startswith(("d_err", "d_results")), "%s%sscheme(stcolor)" % (
        cmd, " " if "," in cmd else ", ") if cmd != "graph dot" else cmd)
        for pid, cmd in D_COMMANDS]


if gf_part("D"):
    gf_write("D", d_probes() + d_sub_probes())
end

gf_run W svg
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
gf_run G geo
gf_run P opt
gf_run D dot

* ---------------------------------------------------------------------------
* The reader: logs and SVGs to JSON.
* ---------------------------------------------------------------------------
python:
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
            "line": log["gw-%s-bar" % g]["line"]})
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
    overlay, errors = [], []
    for f in FAMILIES:
        base = gf_marks(gf_svg("svg", "ovbase-%s" % f))
        over = gf_marks(gf_svg("svg", "gw-graph-%s" % f))
        for key, _form in W_OVERLAY:
            pid = "ov-%s-%s" % (f, key)
            data = gf_svg("svg", pid)
            marks = gf_marks(data)
            ref = base if key in ("bar", "paren") else over
            if marks is None:
                second = False
            elif key == "title":
                second = b">x</text>" in data
            else:
                second = (marks["rects"], marks["circles"]) != (
                    ref["rects"], ref["circles"])
            overlay.append(row(pid, family=f, form=key,
                               drawn=data is not None, marks=marks,
                               marks_without=ref,
                               second_plot_marks=second))
        for key, _form in W_ERRORS:
            errors.append(row("er-%s-%s" % (f, key), family=f, case=key))
    gf_dump("wp52_command_words_truth.json", {
        "_meta": gf_meta(), "graph_words": graph_words,
        "type_words": type_words, "overlay": overlay, "errors": errors})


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
    gf_dump("gbar_options_truth.json",
            {"_meta": meta, "families": {"bar": fams["bar"],
                                         "hbar": fams["hbar"]}})
    gf_dump("gdot_options_truth.json",
            {"_meta": meta, "families": {"dot": fams["dot"]}})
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


import sys
sys.path.insert(0, os.path.join(GF_REPO, "scripts"))
import svg_truth


# ---- part G: the reader ----------------------------------------------------
# (family, how many bars share a slot's innermost level ..., from the command)
# levels: the nesting, innermost first: "bars" = the y variables (or the
# first over() under asyvars), then "groups", "supergroups", "third".
G_LEVELS = {
    "b1": (), "b2": ("groups",), "b3": ("groups", "supergroups"),
    "b4": ("bars", "groups"), "b5": ("bars", "groups"),
    "b6": ("groups",), "b7": ("groups",),
    # with three over()s Stata draws the first as the y variables do
    "b8": ("bars", "groups", "supergroups"), "b9": ("groups",),
    "b10": ("groups",),
    "h1": (), "h2": ("groups",), "h3": ("groups", "supergroups"),
    "h4": ("bars", "groups"), "h5": ("bars", "groups"),
    "ex0": ("groups",), "st1": ("groups",),
    "hb2": ("groups", "supergroups"),
}
G_TOL = 1.0          # px of the SVG's own 5400-wide grid
_G_CIRCLE = re.compile(r"<circle\b([^>]*)>")
_G_ATTR = re.compile(r'([\w:-]+)="([^"]*)"')


def g_circles(path):
    """Every <circle> in document order: cx, cy, r, fill, stroke."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    out = []
    for m in _G_CIRCLE.finditer(text):
        a = dict(_G_ATTR.findall(m.group(1)))
        st = dict(p.split(":", 1) for p in a.get("style", "").split(";")
                  if ":" in p)
        out.append({"cx": float(a["cx"]), "cy": float(a["cy"]),
                    "r": float(a["r"]),
                    "fill": st.get("fill", "").lower() or None,
                    "stroke": st.get("stroke", "").lower() or None})
    return out


def g_distinct(values, tol=G_TOL):
    """The distinct values of a list, ascending, within *tol*."""
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > tol:
            out.append(v)
    return out


def g_inside(pr, x0, y0, x1, y1, tol=G_TOL):
    return (x0 >= pr["left"] - tol and x1 <= pr["right"] + tol and
            y0 >= pr["top"] - tol and y1 <= pr["bottom"] + tol)


def g_r(v, nd=2):
    return None if v is None else round(v, nd)


def g_ratio(a, b):
    return None if a is None or not b else round(a / b, 4)


def g_bars(rects, pr):
    """The bars: every solid-fill rectangle inside the plot region after
    the plot region's own pair, in drawing order."""
    out, seen_pr = [], False
    for r in rects:
        if None in (r["x"], r["y"], r["w"], r["h"]):
            continue
        if not seen_pr:
            if (abs(r["x"] - pr["left"]) < G_TOL and
                    abs(r["y"] - pr["top"]) < G_TOL and
                    r["fill"] not in (None, "none")):
                seen_pr = True
            continue
        if r["fill"] in (None, "none"):
            continue
        x0, y0, x1, y1 = r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]
        if g_inside(pr, x0, y0, x1, y1):
            out.append({"x0": g_r(x0), "y0": g_r(y0), "x1": g_r(x1),
                        "y1": g_r(y1), "fill": r["fill"]})
    return out


def g_gaps(bars, pr, horizontal, levels):
    """Bar width and the gaps along the category axis, in px and as ratios
    to the bar's width (D-52-01.f).  Bars that share a slot (a stack) count
    once.  A gap that an empty cell widened (a lower gap plus whole slots)
    is not a level's gap."""
    lo, hi = ("y0", "y1") if horizontal else ("x0", "x1")
    slots = []
    for b in sorted(bars, key=lambda b: b[lo]):
        if not slots or b[lo] - slots[-1][0] > G_TOL:
            slots.append((b[lo], b[hi]))
    doc = {"slots": len(slots), "bar_width_px": None, "bar_width_ratio": None,
           "gaps_px": [], "outer_gap_px": None, "outer_gap_ratio": None,
           "outer_gap_far_px": None}
    for n in ("bars", "groups", "supergroups", "third"):
        doc["gap_between_%s_ratio" % n if n != "third"
            else "gap_between_third_level_ratio"] = None
    if not slots:
        return doc
    w = slots[0][1] - slots[0][0]
    span = (pr["bottom"] - pr["top"]) if horizontal else (
        pr["right"] - pr["left"])
    near, far = (pr["top"], pr["bottom"]) if horizontal else (
        pr["left"], pr["right"])
    doc.update(bar_width_px=g_r(w), bar_width_ratio=g_ratio(w, span),
               outer_gap_px=g_r(slots[0][0] - near),
               outer_gap_ratio=g_ratio(slots[0][0] - near, w),
               outer_gap_far_px=g_r(far - slots[-1][1]))
    gaps = g_distinct([b[0] - a[1] for a, b in zip(slots, slots[1:])])
    doc["gaps_px"] = [g_r(g) for g in gaps]
    kept = []
    for g in gaps:
        # an empty cell: a kept gap plus m bars and m lowest gaps
        widened = any(abs(g - (k + m * (w + (kept[0] if kept else 0.0))))
                      <= 2 * G_TOL for k in kept for m in range(1, 6))
        if not widened:
            kept.append(g)
    doc["gaps_kept_px"] = [g_r(g) for g in kept]
    for name, g in zip(levels, kept):
        key = ("gap_between_third_level_ratio" if name == "third"
               else "gap_between_%s_ratio" % name)
        doc[key] = 0.0 if abs(g) <= 0.05 else g_ratio(g, w)
    return doc


def g_legend(texts, rects, circles, pr, fills):
    """Legend labels in order: a start-anchored text with a key (a small
    rectangle or a marker in one of the plot's colours, outside the plot
    region) just to its left on the same row."""
    keys = []
    for r in rects:
        if (r["fill"] in fills and None not in (r["x"], r["y"], r["w"], r["h"])
                and not g_inside(pr, r["x"], r["y"], r["x"] + r["w"],
                                 r["y"] + r["h"])):
            keys.append((r["x"] + r["w"], r["y"] + r["h"] / 2.0, r["h"]))
    for c in circles:
        if (c["fill"] in fills and
                not g_inside(pr, c["cx"], c["cy"], c["cx"], c["cy"])):
            keys.append((c["cx"] + c["r"], c["cy"], 4 * c["r"]))
    out, used = [], set()
    for kx, ky, kh in keys:
        best = None
        for i, t in enumerate(texts):
            if i in used or t["anchor"] not in (None, "start"):
                continue
            if t["x"] < kx or abs((t["y"] - 0.35 * t["size"]) - ky) > max(
                    kh, t["size"]):
                continue
            if best is None or t["x"] < texts[best]["x"]:
                best = i
        if best is not None:
            used.add(best)
            out.append(texts[best]["text"])
    return (out or "none"), used


def g_value_axis(path, texts, horizontal, used):
    """The value axis: tick labels, whether 0 is among them, its title."""
    axis = "x" if horizontal else "y"
    rd = svg_truth.svg_axis_reading(path, axis)
    labels = list(rd.get("labels") or [])
    pr = rd["plotregion"]
    ticks = set()
    for i, t in enumerate(texts):
        if i in used:
            continue
        if any(abs(t["x"] - o["x"]) < 0.01 and abs(t["y"] - o["y"]) < 0.01
               for o in rd.get("label_objs") or []):
            ticks.add(i)
    title = None
    for i, t in enumerate(texts):
        if i in used or i in ticks:
            continue
        if horizontal:
            ok = (t["y"] > pr["bottom"] and pr["left"] <= t["x"] <= pr["right"]
                  and t["anchor"] == "middle")
        else:
            ok = t["x"] < pr["left"] and t["rotate"] is not None
        if ok and (title is None or
                   (t["y"] > texts[title]["y"] if horizontal
                    else t["x"] < texts[title]["x"])):
            title = i
    nums = []
    for s in labels:
        try:
            nums.append(float(str(s).replace(",", "")))
        except ValueError:
            pass
    doc = {"title": texts[title]["text"] if title is not None else None,
           "tick_labels": labels, "zero_included": 0.0 in nums}
    if title is not None:
        ticks.add(title)
    return doc, ticks


def g_category_labels(texts, pr, horizontal, skip):
    """The category axis's labels with their level: 1 is the row (column)
    nearest the plot region."""
    rows = []
    for i, t in enumerate(texts):
        if i in skip:
            continue
        if horizontal:
            if t["x"] < pr["left"] and pr["top"] <= t["y"] <= pr["bottom"] + t["size"]:
                rows.append((t, pr["left"] - t["x"]))
        elif t["y"] > pr["bottom"] and pr["left"] - G_TOL <= t["x"] <= pr["right"] + G_TOL:
            rows.append((t, t["y"] - pr["bottom"]))
    steps = g_distinct([d for _t, d in rows], tol=5.0)
    out = []
    for t, d in rows:
        level = 1 + min(range(len(steps)), key=lambda k: abs(steps[k] - d))
        out.append({"text": t["text"], "x": g_r(t["x"]), "y": g_r(t["y"]),
                    "level": level})
    return out


def g_dots(path, circles, rects, pr, yvars):
    """graph dot: the markers and the guide each line is drawn with.  Stata
    writes a marker and a guide dot alike, as a filled circle with an
    outline twin at the same centre; the guide's dots are the smaller."""
    twins = set()
    for a, b in zip(circles, circles[1:]):
        if (a["fill"] not in (None, "none") and b["fill"] in (None, "none")
                and abs(a["cx"] - b["cx"]) < 0.01 and abs(a["cy"] - b["cy"]) < 0.01):
            twins.add(id(a))
            twins.add(id(b))
    full = [c for c in circles if id(c) in twins
            and c["fill"] not in (None, "none")
            and g_inside(pr, c["cx"], c["cy"], c["cx"], c["cy"])]
    radii = g_distinct([c["r"] for c in full], tol=0.5)
    small = [c for c in full if len(radii) > 1 and c["r"] - radii[0] <= 0.5]
    dots = [{"cx": g_r(c["cx"]), "cy": g_r(c["cy"]), "r": g_r(c["r"]),
             "fill": c["fill"]}
            for c in full if not any(c is s for s in small)]
    guide = {"kind": None, "lines": 0, "count_per_line": None,
             "first_x": None, "last_x": None, "spacing_px": None,
             "colour": None}
    if small:
        ys = g_distinct([c["cy"] for c in small], tol=0.5)
        first = sorted(c["cx"] for c in small if abs(c["cy"] - ys[0]) <= 0.5)
        guide.update(kind="dot", lines=len(ys), count_per_line=len(first),
                     first_x=g_r(first[0]), last_x=g_r(first[-1]),
                     spacing_px=g_r((first[-1] - first[0]) / (len(first) - 1), 3)
                     if len(first) > 1 else None,
                     colour=small[0]["fill"], r=g_r(small[0]["r"]))
    else:
        bars = g_bars(rects, pr)
        if bars:
            guide.update(kind="rectangle", lines=len(bars), count_per_line=1,
                         first_x=bars[0]["x0"], last_x=bars[0]["x1"],
                         colour=bars[0]["fill"],
                         height_px=g_r(bars[0]["y1"] - bars[0]["y0"]))
        else:
            hl = [l for l in svg_truth.svg_lines(path)["h"]
                  if pr["top"] + G_TOL < l["y1"] < pr["bottom"] - G_TOL]
            ys = g_distinct([l["y1"] for l in hl], tol=0.5)
            if hl:
                row = [l for l in hl if abs(l["y1"] - ys[0]) <= 0.5]
                guide.update(kind="line", lines=len(ys),
                             count_per_line=len(row),
                             first_x=g_r(min(l["x1"] for l in row)),
                             last_x=g_r(max(l["x2"] for l in row)),
                             colour=row[0]["stroke"])
    lines = g_distinct([d["cy"] for d in dots], tol=0.5)
    steps = g_distinct([b - a for a, b in zip(lines, lines[1:])])
    doc = {"dots": dots, "guide": guide,
           "line_y_px": [g_r(v) for v in lines],
           "line_steps_px": [g_r(v) for v in steps],
           # with two y variables: the step between their two lines over
           # the step from one category's first line to the next's; 0 when
           # one line holds both dots
           "linegap_ratio": None}
    if yvars > 1:
        doc["linegap_ratio"] = (g_ratio(steps[0], steps[0] + steps[-1])
                                if len(steps) > 1 else 0.0)
    return doc


def g_read(path, gid):
    """One command's geometry (TR-52-01.8)."""
    horizontal = gid[0] in "hd"
    pr = svg_truth.svg_plotregion(path)
    rects = svg_truth.svg_rects(path)
    texts = svg_truth.svg_texts(path)
    circles = g_circles(path)
    doc = {"graph_px": {"w": rects[0]["w"], "h": rects[0]["h"]},
           "plotregion_px": {"x0": g_r(pr["left"]), "y0": g_r(pr["top"]),
                             "x1": g_r(pr["right"]), "y1": g_r(pr["bottom"])}}
    if gid[0] == "d":
        doc.update(g_dots(path, circles, rects, pr,
                          2 if gid in ("d3", "d4") else 1))
        doc["bars"] = []
        fills = set(d["fill"] for d in doc["dots"])
    else:
        doc["bars"] = g_bars(rects, pr)
        doc.update(g_gaps(doc["bars"], pr, horizontal, G_LEVELS[gid]))
        fills = set(b["fill"] for b in doc["bars"])
    doc["legend"], used = g_legend(texts, rects, circles, pr, fills)
    doc["value_axis"], ticks = g_value_axis(path, texts, horizontal, used)
    doc["category_labels"] = g_category_labels(texts, pr, horizontal,
                                               used | ticks)
    # blabel(): the texts drawn inside the plot region
    doc["bar_labels"] = [
        {"text": t["text"], "x": g_r(t["x"]), "y": g_r(t["y"]),
         "anchor": t["anchor"]}
        for i, t in enumerate(texts) if i not in used | ticks
        and g_inside(pr, t["x"], t["y"], t["x"], t["y"])]
    return doc


def g_fixture():
    log = gf_log("G")
    doc = {"_meta": gf_meta(), "commands": {}}
    doc["_meta"]["reader"] = (
        "scripts/svg_truth.py svg_rects, svg_plotregion, svg_texts, "
        "svg_lines and svg_axis_reading; the circles of graph dot, the "
        "bars, the gaps, the legend and the category labels are read by "
        "this script's own g_* functions, since svg_truth has no reader "
        "for them")
    doc["_meta"]["units"] = (
        "px of Stata's SVG at its default size (graph_px); every *_ratio "
        "of a gap is to the bar's own width, bar_width_ratio to the plot "
        "region's extent along the category axis")
    doc["_meta"]["levels"] = (
        "a command's gaps are named innermost first: bars (between the y "
        "variables, or the first over() under asyvars), groups, "
        "supergroups, third level; the distinct gaps are matched to the "
        "names in ascending order, and a gap widened by an empty cell is "
        "left out (gaps_px holds every distinct gap); a level's ratio is "
        "null when no two neighbours show its gap unwidened")
    doc["_meta"]["schemes"] = list(G_SCHEMES)
    for gid, cmd in G_COMMANDS:
        if gid == "d6r":
            continue
        row = {"cmd": cmd}
        for s in G_SCHEMES:
            row[s] = g_one(log, gid, s)
            if gid == "d6":
                row[s]["rectangle"] = g_one(log, "d6r", s)
                row[s]["rectangle"]["cmd"] = dict(G_COMMANDS)["d6r"]
        doc["commands"][gid] = row
    gf_dump("graph_family_geometry_truth.json", doc)


def g_one(log, gid, scheme):
    pid = "g-%s-%s" % (gid, scheme)
    path = os.path.join(GF_WORK, "geo", pid + ".svg")
    got = log.get(pid) or {}
    if got.get("rc") != 0 or not os.path.exists(path):
        return {"rc": got.get("rc"), "line": got.get("line")}
    return g_read(path, gid)


if gf_part("G"):
    g_fixture()

# ---- part P: the reader ----------------------------------------------------
def p_read(path, horizontal):
    """One option probe as drawn: the plot region, every rectangle after
    the plot region's own pair (a bar's fill, its outline, a label's box),
    every line that is not the grid's, the category grid's places
    (``cat_grid``), and every text with its role --
    ``legend``, ``vtick`` (a value axis tick label), ``vtitle`` or
    None."""
    pr = svg_truth.svg_plotregion(path)
    rects = svg_truth.svg_rects(path)
    texts = svg_truth.svg_texts(path)
    fills = set(b["fill"] for b in g_bars(rects, pr))
    _legend, used = g_legend(texts, rects, g_circles(path), pr, fills)
    try:
        _axis, ticks = g_value_axis(path, texts, horizontal, used)
    except Exception:       # an axis the reader cannot place
        ticks = set()
    out_r, seen = [], 0
    for r in rects:
        if None in (r["x"], r["y"], r["w"], r["h"]):
            continue
        if seen < 2:
            if abs(r["x"] - pr["left"]) < 8 and abs(r["y"] - pr["top"]) < 8:
                seen += 1
            continue
        out_r.append({"x0": g_r(r["x"]), "y0": g_r(r["y"]),
                      "x1": g_r(r["x"] + r["w"]), "y1": g_r(r["y"] + r["h"]),
                      "fill": r["fill"], "stroke": r["stroke"],
                      "stroke_width": r["stroke_width"],
                      "dash": r["dasharray"]})
    lines = svg_truth.svg_lines(path)
    out_l = [{"x1": g_r(l["x1"]), "y1": g_r(l["y1"]), "x2": g_r(l["x2"]),
              "y2": g_r(l["y2"]), "stroke": l["stroke"], "width": l["width"],
              "dash": l.get("dasharray")}
             for l in lines["h"] + lines["v"] + lines["diag"]
             if l["stroke"] != "#f0f0f0"]
    # The category grid in the scheme's grid colour (label(grid), an
    # axis style): the lines across the category axis, one row a place
    # (a dashed line is written as its dashes).
    across = lines["h"] if horizontal else lines["v"]
    places = {}
    for l in across:
        if l["stroke"] == "#f0f0f0":
            k = (g_r(l["y1"] if horizontal else l["x1"]), l["width"])
            places.setdefault(k, []).append(l)
    out_g = [{"at": at, "stroke": "#f0f0f0", "width": width,
              "dash": len(v) > 2 or bool(v[0].get("dasharray"))}
             for (at, width), v in sorted(places.items())]
    out_t = [{"text": t["text"], "x": g_r(t["x"]), "y": g_r(t["y"]),
              "size": t["size"], "fill": t.get("fill"),
              "rotate": t.get("rotate"), "anchor": t.get("anchor"),
              "role": ("legend" if i in used else "vtick" if i in ticks
                       else None)}
             for i, t in enumerate(texts)]
    return {"graph_px": {"w": rects[0]["w"], "h": rects[0]["h"]},
            "plotregion_px": {"x0": g_r(pr["left"]), "y0": g_r(pr["top"]),
                              "x1": g_r(pr["right"]), "y1": g_r(pr["bottom"])},
            "rects": out_r, "lines": out_l, "texts": out_t,
            "cat_grid": out_g, "boxes": p_boxes(path)}


_P_PATH = re.compile(r'<path id="([^"]+)" d="([^"]*)"')
_P_USE = re.compile(r'<use xlink:href="#([^"]+)" style="([^"]*)"')


def p_boxes(path):
    """A text's box: Stata writes it as a path in <defs> used twice, once
    filled and once stroked.  One row per path: its corners and the two
    uses' fill, stroke, stroke width and dash."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    out, at = {}, {}
    for pid, d in _P_PATH.findall(text):
        nums = [float(v) for v in re.findall(r"-?[0-9.]+", d)]
        xs, ys = nums[0::2], nums[1::2]
        at[pid] = len(out)
        out[pid] = {"x0": g_r(min(xs)), "y0": g_r(min(ys)),
                    "x1": g_r(max(xs)), "y1": g_r(max(ys)), "fill": None,
                    "stroke": None, "stroke_width": None, "dash": None}
    for pid, style in _P_USE.findall(text):
        st = dict(p.split(":", 1) for p in style.split(";") if ":" in p)
        row = out.get(pid)
        if row is None:
            continue
        if st.get("fill", "none") != "none":
            row["fill"] = st["fill"].lower()
        if st.get("stroke", "none") != "none":
            row["stroke"] = st["stroke"].lower()
            row["stroke_width"] = float(st.get("stroke-width", "0") or 0)
            row["dash"] = st.get("stroke-dasharray")
    return [out[k] for k in sorted(out, key=at.get)]


def p_fixture():
    log = gf_log("P")
    doc = {"_meta": gf_meta(), "probes": {}}
    doc["_meta"]["units"] = "px of Stata's SVG at its default size (graph_px)"
    doc["_meta"]["scheme"] = "stcolor"
    for pid, cmd in P_COMMANDS:
        got = log.get(pid) or {}
        path = os.path.join(GF_WORK, "opt", pid + ".svg")
        row = {"cmd": cmd, "rc": got.get("rc")}
        if got.get("rc") == 0 and os.path.exists(path):
            row.update(p_read(path, cmd.startswith("graph hbar")))
            if pid in P_SAME:
                row["same_as"] = P_SAME[pid]
                row["same"] = gf_svg("opt", pid) == gf_svg("opt", P_SAME[pid])
        doc["probes"][pid] = row
    gf_dump("gbar_option_geometry_truth.json", doc)


if gf_part("P"):
    p_fixture()

# ---- part D: the reader ----------------------------------------------------
_D_CIRCLE = re.compile(r"<circle\b([^>]*)>")
_D_POLY = re.compile(r"<polygon\b([^>]*)>")


def _d_style(a):
    st = dict(p.split(":", 1) for p in a.get("style", "").split(";")
              if ":" in p)
    fill = st.get("fill", "").lower()
    stroke = st.get("stroke", "").lower()
    return (None if fill in ("", "none") else fill,
            None if stroke in ("", "none") else stroke,
            float(st["stroke-width"]) if st.get("stroke-width") else None)


def d_marks(path):
    """Every circle and polygon of an SVG as marks, in document order.
    Stata writes a filled mark as its fill and then an outline twin at
    the same centre; the two are one mark here: ``{"shape": "circle" |
    "polygon", "cx", "cy", "r" (a polygon's: half its width), "fill",
    "stroke", "stroke_width", "r_line" (the outline twin's radius),
    "points" (a polygon's corners)}``."""
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    raw = []
    for m in re.finditer(r"<(circle|polygon)\b([^>]*)>", text):
        a = dict(_G_ATTR.findall(m.group(2)))
        fill, stroke, sw = _d_style(a)
        if m.group(1) == "circle":
            raw.append({"shape": "circle", "cx": float(a["cx"]),
                        "cy": float(a["cy"]), "r": float(a["r"]),
                        "fill": fill, "stroke": stroke, "stroke_width": sw})
        else:
            pts = [tuple(float(v) for v in q.split(","))
                   for q in a.get("points", "").split()]
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            raw.append({"shape": "polygon",
                        "cx": (min(xs) + max(xs)) / 2,
                        "cy": (min(ys) + max(ys)) / 2,
                        "r": (max(xs) - min(xs)) / 2,
                        "fill": fill, "stroke": stroke, "stroke_width": sw,
                        "points": [[g_r(x), g_r(y)] for x, y in pts]})
    out = []
    for c in raw:
        last = out[-1] if out else None
        if (last is not None and c["fill"] is None and last["fill"] is not None
                and last["stroke"] is None and last["shape"] == c["shape"]
                and abs(last["cx"] - c["cx"]) < 0.6
                and abs(last["cy"] - c["cy"]) < 0.6):
            last.update(stroke=c["stroke"], stroke_width=c["stroke_width"],
                        r_line=c["r"])
            continue
        out.append(dict(c, r_line=None))
    return out


def d_rows(marks):
    """Marks as rows: those of one look on one height are one row --
    ``{"cy", "shape", "r", "r_line", "fill", "stroke", "stroke_width",
    "n", "x0", "x1", "even" (equally spaced, within 0.35 px), "xs" (every
    centre, for a row of at most 12 or one unevenly spaced), "points"
    (the first polygon's corners)}`` -- in the order first drawn."""
    rows, at = [], {}
    for m in marks:
        k = (round(m["cy"], 1), m["shape"], round(m["r"], 2), m["fill"],
             m["stroke"], m["stroke_width"])
        if k not in at:
            at[k] = len(rows)
            rows.append({"cy": g_r(m["cy"]), "shape": m["shape"],
                         "r": g_r(m["r"]),
                         "r_line": None if m["r_line"] is None else g_r(m["r_line"]),
                         "fill": m["fill"], "stroke": m["stroke"],
                         "stroke_width": m["stroke_width"], "xs": []})
            if m["shape"] == "polygon":
                rows[-1]["points"] = m["points"]
        rows[at[k]]["xs"].append(m["cx"])
    for r in rows:
        xs = sorted(r["xs"])
        n = len(xs)
        step = (xs[-1] - xs[0]) / (n - 1) if n > 1 else 0.0
        # Stata puts a mark on its device's grid, a sixth of a unit
        # either way.
        even = all(abs(xs[i] - (xs[0] + i * step)) < 0.35 for i in range(n))
        r.update(n=n, x0=g_r(xs[0]), x1=g_r(xs[-1]), even=even)
        if n <= 12 or not even:
            r["xs"] = [g_r(v) for v in xs]
        else:
            del r["xs"]
    return rows


def d_fixture():
    log = gf_log("D")
    doc = {"_meta": gf_meta(), "probes": {}}
    doc["_meta"]["units"] = "px of Stata's SVG at its default size (graph_px)"
    doc["_meta"]["scheme"] = "stcolor"
    seen = {}
    for pid, cmd in D_COMMANDS:
        got = log.get(pid) or {}
        path = os.path.join(GF_WORK, "dot", pid + ".svg")
        row = {"cmd": cmd, "rc": got.get("rc"), "line": got.get("line")}
        if pid.startswith("d_results"):
            lines = got.get("lines") or []
            row["r"] = lines[lines.index("##RLIST") + 1:] if "##RLIST" in lines else None
        if got.get("rc") == 0 and os.path.exists(path):
            if got.get("line"):
                row["note"] = got["line"]
            row.update(p_read(path, True))
            row["marks"] = d_rows(d_marks(path))
            # The first earlier probe Stata drew the same, byte for byte.
            raw = gf_svg("dot", pid)
            row["same_as"] = seen.get(raw)
            seen.setdefault(raw, pid)
        doc["probes"][pid] = row
    # The suboptions: a name Stata takes, the shortest spelling that
    # draws what the full name draws, whether it draws anything, and
    # Stata's line for the name typed bare.
    doc["subopts"] = {}
    for tab, (cmd, names) in D_SUBS.items():
        base = gf_svg("dot", "s_%s__base" % tab)
        rows = []
        for name, value in names.items():
            full = log.get("s_%s__%s__%s" % (tab, name, name)) or {}
            bare = log.get("s_%s__%s__bare" % (tab, name)) or {}
            row = {"name": name, "value": value, "rc": full.get("rc"),
                   "line": full.get("line"), "rc_bare": bare.get("rc"),
                   "line_bare": bare.get("line")}
            if full.get("rc") == 0:
                want = gf_svg("dot", "s_%s__%s__%s" % (tab, name, name))
                row["drawn"] = want != base
                for k in range(1, len(name) + 1):
                    pid = "s_%s__%s__%s" % (tab, name, name[:k])
                    if (log.get(pid) or {}).get("rc") == 0 and gf_svg("dot", pid) == want \
                            and (log.get(pid) or {}).get("line") == full.get("line"):
                        row["min"] = name[:k]
                        break
                # A spelling of a name that draws nothing is told from
                # another name's only by Stata taking it: the shortest
                # that no other name of the table draws differently.
            rows.append(row)
        doc["subopts"][tab] = rows
    gf_dump("gdot_truth.json", doc)


if gf_part("D"):
    d_fixture()
end
