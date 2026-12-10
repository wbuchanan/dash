*! extract_cmd_truth.do
*! Measure, BY PROBING STATA ITSELF, what the commands histogram, kdensity,
*! lowess and lpoly and the distribution commands qnorm, pnorm, qchi, pchi,
*! qqplot, quantile, symplot, spikeplot, dotplot, grmeanby, gladder and
*! qladder accept, compute, leave behind and draw (WP-54, trials T-54.2,
*! T-54.5, T-54.6 and T-54.8 to T-54.11).
*!
*! Parts, chosen by the environment variable CMD_ONLY (empty = all):
*!
*!   W  the words: every shorter spelling of the sixteen command words, the
*!      same word after -twoway-, and what each command does with a string
*!      variable, no observations, an overlay, addplot(), plot(), by() and
*!      each weight type
*!      -> test/fixtures/wp54_command_words_truth.json
*!   C  the cases: each command plain and with each option that changes what
*!      is drawn.  Per case: the -graph twoway- (or -graph combine-) line the
*!      command ends in, read from a traced run; the lines it displays; r();
*!      the variables generate() leaves, with types, labels and values; the
*!      values Stata plotted, read from the graph's sersets; and the SVG's
*!      texts, lines, rectangles and markers
*!      -> test/fixtures/cmd_traced_calls_truth.json   (call, text runs)
*!      -> test/fixtures/cmd_results_truth.json        (displayed, r(), variables)
*!      -> test/fixtures/cmd_plotted_truth.json        (sersets, overlay scaling)
*!      -> test/fixtures/cmd_layout_truth.json         (geometry of the grid,
*!                                                      ladder and dotplot cases)
*!
*!   P  no probe is run: the fixtures are written again from the logs, SVGs
*!      and tables an earlier run of W and C left in the working directory
*!
*! Numbers are written as Stata's %21x text (the exponent is in base 16), so
*! no digit is lost between Stata and the fixture.
*!
*! Run from a scratch directory:
*!
*!   printf 'global dash_nobrowser 1\nadopath ++ "<repo>"\ndo "<repo>/scripts/extract_cmd_truth.do"\n' > <dir>/run.do
*!   CMD_ONLY=W sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!
*! No persistent setting is changed: the scheme is chosen with scheme() on
*! the command, and the trace settings end with the session.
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
        display as error "extract_cmd_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if _rc {
    display as error "extract_cmd_truth.do: `repo' is not a dash tree"
    exit 601
}
global CX_REPO `"`repo'"'
global CX_WORK `"`c(pwd)'"'
global CX_ONLY : environment CMD_ONLY
global CX_WHEN = c(current_date) + " " + c(current_time)
global CX_BORN = c(born_date)
global CX_VER  = c(stata_version)
quietly shell git -C "${CX_REPO}" rev-parse HEAD > "${CX_WORK}/git_head.txt"
foreach d in svg ser gen {
    capture mkdir "${CX_WORK}/`d'"
}

* cx_data: the data every probe starts from.  auto, plus: zneg (zeros and
* negative values, so that some ladder transforms are undefined), ties (few
* distinct values), fwv (a whole-number weight), big-free.
capture program drop cx_data
program cx_data
    sysuse auto, clear
    generate double zneg = mpg - 20
    generate byte ties = ceil(mpg / 10)
    generate byte fwv = ceil(trunk / 5)
end

* cx_rdump: what the last command left in r(), one line a result.
capture program drop cx_rdump
program cx_rdump
    local sc : r(scalars)
    local ma : r(macros)
    local mt : r(matrices)
    foreach s of local sc {
        display "##RS `s' " %21x r(`s') " " %21.15g r(`s')
    }
    foreach m of local ma {
        display `"##RM `m' `r(`m')'"'
    }
    foreach m of local mt {
        display "##RX `m' " rowsof(r(`m')) " " colsof(r(`m'))
    }
end

* cx_gen <id>: the variables a generate() option left (named cx_*).
capture program drop cx_gen
program cx_gen
    args id
    capture unab gl : cx_*
    if _rc exit
    foreach v of local gl {
        local t : type `v'
        local f : format `v'
        local l : variable label `v'
        quietly count if !missing(`v')
        display `"##GV `v' `t' `f' `=r(N)' `l'"'
    }
    format `gl' %21x
    quietly export delimited `gl' using "${CX_WORK}/gen/`id'.csv", replace datafmt
end

* cx_ser <id>: every serset of the graphs in memory, as %21x text.
capture program drop cx_ser
program cx_ser
    args id
    forvalues k = 0/60 {
        capture serset set `k'
        if _rc continue
        capture serset use, clear
        if _rc continue
        quietly ds
        foreach v in `r(varlist)' {
            local t : type `v'
            local l : variable label `v'
            display `"##SV `k' `v' `t' `l'"'
            capture format `v' %21x
        }
        display "##SN `k' " _N
        quietly export delimited using "${CX_WORK}/ser/`id'_`k'.csv", replace datafmt
    }
end

python:
import json, os
from sfi import Macro

WORK = Macro.getGlobal("CX_WORK")
ONLY = Macro.getGlobal("CX_ONLY").strip().upper()

ARGS = {
    "histogram": "mpg", "kdensity": "mpg", "lowess": "mpg weight", "lpoly": "mpg weight",
    "qnorm": "mpg", "pnorm": "mpg", "qchi": "mpg", "pchi": "mpg", "qqplot": "mpg trunk",
    "quantile": "mpg", "symplot": "mpg", "spikeplot": "mpg", "dotplot": "mpg",
    "grmeanby": "foreign rep78", "gladder": "mpg", "qladder": "mpg",
}
NEED = {"grmeanby": "summarize(mpg)"}


def line(cmd, word=None, extra="", wt="", cond=""):
    opts = " ".join(x for x in (NEED.get(cmd, ""), extra) if x)
    return "%s %s%s%s%s" % (word or cmd, ARGS[cmd], (" " + cond) if cond else "",
                            (" " + wt) if wt else "", (", " + opts) if opts else "")


# ---- part W ---------------------------------------------------------------
W = []
for cmd in ARGS:
    for k in range(1, len(cmd) + 1):
        W.append({"kind": "word", "cmd": cmd, "typed": cmd[:k], "line": line(cmd, cmd[:k])})
    W.append({"kind": "twoway_word", "cmd": cmd, "typed": "twoway " + cmd, "line": "twoway " + line(cmd)})
    for what, ln in (
        ("string_variable", "%s make%s%s" % (cmd, " weight" if len(ARGS[cmd].split()) == 2 else "",
                                             (", " + NEED[cmd]) if cmd in NEED else "")),
        ("no_observations", line(cmd, cond="if 0")),
        ("overlay_bars", line(cmd) + " || scatter mpg weight"),
        ("overlay_parens", "(" + line(cmd) + ") (scatter mpg weight)"),
        ("twoway_parens", "twoway (" + line(cmd) + ")"),
        ("addplot", line(cmd, extra="addplot(scatter mpg weight)")),
        ("plot", line(cmd, extra="plot(scatter mpg weight)")),
        ("by", line(cmd, extra="by(foreign)")),
        ("weight_fw", line(cmd, wt="[fw=fwv]")),
        ("weight_aw", line(cmd, wt="[aw=weight]")),
        ("weight_iw", line(cmd, wt="[iw=weight]")),
        ("weight_pw", line(cmd, wt="[pw=weight]")),
        ("nodraw", line(cmd, extra="nodraw")),
        ("name", line(cmd, extra="name(cxg)")),
        ("saving", line(cmd, extra='saving("cx_sav", replace)')),
        ("two_variables_more", "%s mpg weight price%s" % (cmd, (", " + NEED[cmd]) if cmd in NEED else "")),
        ("no_variable", cmd),
    ):
        W.append({"kind": what, "cmd": cmd, "typed": ln, "line": ln})
for i, p in enumerate(W):
    p["id"] = "w%04d" % i

# ---- part C ---------------------------------------------------------------
C = []


def case(cid, cmd, extra="", wt="", args=None, layout=False, pre=""):
    a = args or ARGS[cmd]
    opts = " ".join(x for x in (NEED.get(cmd, "") if args is None else "", extra) if x)
    C.append({"id": cid, "cmd": cmd, "layout": layout, "pre": pre,
              "line": "%s %s%s%s" % (cmd, a, (" " + wt) if wt else "", (", " + opts) if opts else "")})


for y in ("", "density", "fraction", "frequency", "percent"):
    for o in ("", "normal", "kdensity", "normal kdensity", "addlabels"):
        cid = "h_%s_%s" % (y or "plain", (o or "bars").replace(" ", "_"))
        case(cid, "histogram", " ".join(x for x in (y, o) if x))
for cid, o in (("h_discrete", "discrete"), ("h_discrete_normal", "discrete normal"),
               ("h_discrete_freq_normal", "discrete frequency normal kdensity"),
               ("h_horizontal", "horizontal"), ("h_horizontal_normal", "horizontal normal addlabels"),
               ("h_by", "by(foreign)"), ("h_by_normal", "by(foreign) normal kdensity"),
               ("h_by_freq_normal", "by(foreign) frequency normal kdensity"),
               ("h_by_binrescale", "by(foreign) binrescale"),
               ("h_by_binrescale_normal", "by(foreign) binrescale frequency normal kdensity"),
               ("h_bin5", "bin(5)"), ("h_width", "width(5) start(10)"),
               ("h_bin5_freq_normal", "bin(5) frequency normal"),
               ("h_normopts", "normal normopts(lcolor(red))"), ("h_kdenopts", "kdensity kdenopts(lcolor(red) bwidth(2))"),
               ("h_addlabopts", "addlabels addlabopts(mlabcolor(red))"), ("h_barwidth", "barwidth(1)"),
               ("h_fw", "normal")):
    case(cid, "histogram", o, wt="[fw=fwv]" if cid == "h_fw" else "")
case("h_addplot", "histogram", "addplot(scatter foreign mpg)")
case("h_ties", "histogram", "frequency normal", args="ties")

for cid, o in (("k_plain", ""), ("k_normal", "normal"), ("k_student", "student(5)"),
               ("k_normal_student", "normal student(5)"), ("k_normopts", "normal normopts(lcolor(red))"),
               ("k_stopts", "student(5) stopts(lcolor(red))"), ("k_at", "at(mpg)"), ("k_n20", "n(20)"),
               ("k_n200", "n(200)"), ("k_bw2", "bwidth(2)"), ("k_width2", "width(2)"),
               ("k_gen", "generate(cx_a cx_b)"), ("k_gen_at", "at(weight) generate(cx_a cx_b)"),
               ("k_gen_nograph", "nograph generate(cx_a cx_b)"), ("k_gen_n20", "n(20) generate(cx_a cx_b)"),
               ("k_nograph", "nograph"), ("k_gen_exists", "generate(mpg price)"),
               ("k_gen_one", "generate(cx_a)"),
               ("k_addplot", "addplot(scatter foreign mpg)")):
    case(cid, "kdensity", o)
for kn in ("epanechnikov", "epan2", "biweight", "cosine", "gaussian", "parzen", "rectangle", "triangle"):
    case("k_kernel_" + kn, "kdensity", "kernel(%s) generate(cx_a cx_b)" % kn)
    case("k_old_" + kn, "kdensity", kn)
for cid, wt in (("k_fw", "[fw=fwv]"), ("k_aw", "[aw=weight]"), ("k_iw", "[iw=weight]")):
    case(cid, "kdensity", "generate(cx_a cx_b)", wt=wt)
case("k_price", "kdensity", "generate(cx_a cx_b)", args="price")
case("k_ties", "kdensity", "generate(cx_a cx_b)", args="ties")

for cid, o in (("lo_plain", ""), ("lo_mean", "mean"), ("lo_noweight", "noweight"), ("lo_logit", "logit"),
               ("lo_adjust", "adjust"), ("lo_bw4", "bwidth(.4)"), ("lo_bw2", "bwidth(.2)"),
               ("lo_mean_noweight", "mean noweight"), ("lo_nograph", "nograph"),
               ("lo_gen", "generate(cx_a)"), ("lo_gen_nograph", "nograph generate(cx_a)"),
               ("lo_gen_bw4", "bwidth(.4) generate(cx_a)"), ("lo_gen_mean", "mean generate(cx_a)"),
               ("lo_gen_noweight", "noweight generate(cx_a)"), ("lo_gen_adjust", "adjust generate(cx_a)"),
               ("lo_gen_exists", "generate(price)"), ("lo_by", "by(foreign)"),
               ("lo_lineopts", "lineopts(lcolor(red))"), ("lo_msymbol", "msymbol(oh)"),
               ("lo_rlopts", "rlopts(lcolor(red))"), ("lo_addplot", "addplot(lfit mpg weight)"),
               ("lo_sort", "sort")):
    case(cid, "lowess", o)
case("lo_logit_binary", "lowess", "logit generate(cx_a)", args="foreign mpg")
case("lo_price", "lowess", "generate(cx_a)", args="price weight")

for cid, o in (("lp_plain", ""), ("lp_ci", "ci"), ("lp_noscatter", "noscatter"), ("lp_ci_noscatter", "ci noscatter"),
               ("lp_degree1", "degree(1)"), ("lp_degree3", "degree(3)"), ("lp_bw", "bwidth(300)"),
               ("lp_pwidth", "ci pwidth(400)"), ("lp_level", "ci level(90)"), ("lp_n20", "n(20)"),
               ("lp_nograph", "nograph"), ("lp_gen", "generate(cx_a cx_b)"),
               ("lp_gen_se", "generate(cx_a cx_b) se(cx_se)"), ("lp_gen_nograph", "nograph generate(cx_a cx_b) se(cx_se)"),
               ("lp_gen_at", "at(weight) generate(cx_b)"), ("lp_gen_at_se", "at(weight) generate(cx_b) se(cx_se)"),
               ("lp_gen_one", "generate(cx_b)"), ("lp_gen_deg1", "degree(1) generate(cx_a cx_b) se(cx_se)"),
               ("lp_gen_exists", "generate(price mpg)"), ("lp_var", "ci var(4)"),
               ("lp_lineopts", "lineopts(lcolor(red))"), ("lp_ciopts", "ci ciopts(color(red))"),
               ("lp_msymbol", "msymbol(oh)"), ("lp_addplot", "addplot(lfit mpg weight)")):
    case(cid, "lpoly", o)
for kn in ("epanechnikov", "epan2", "biweight", "cosine", "gaussian", "parzen", "rectangle", "triangle"):
    case("lp_kernel_" + kn, "lpoly", "kernel(%s) generate(cx_a cx_b)" % kn)
for cid, wt in (("lp_fw", "[fw=fwv]"), ("lp_aw", "[aw=weight]")):
    case(cid, "lpoly", "generate(cx_a cx_b)", wt=wt)

for cmd, p in (("qnorm", "qn"), ("pnorm", "pn"), ("qchi", "qc"), ("pchi", "pc")):
    case(p + "_plain", cmd, layout=True)
    case(p + "_grid", cmd, "grid", layout=True)
    case(p + "_rlopts", cmd, "rlopts(lcolor(red))")
    case(p + "_addplot", cmd, "addplot(scatter mpg mpg)")
    case(p + "_price", cmd, args="price")
    case(p + "_ties", cmd, args="ties")
    case(p + "_grid_price", cmd, "grid", args="price", layout=True)
    if cmd in ("qchi", "pchi"):
        case(p + "_df3", cmd, "df(3)")
        case(p + "_df3_grid", cmd, "df(3) grid", layout=True)
case("qq_plain", "qqplot")
case("qq_swapped", "qqplot", args="trunk mpg")
case("qq_missing", "qqplot", args="rep78 mpg")
case("qq_rlopts", "qqplot", "rlopts(lcolor(red))")
case("qu_plain", "quantile")
case("qu_price", "quantile", args="price")
case("qu_rlopts", "quantile", "rlopts(lcolor(red))")
case("sy_plain", "symplot")
case("sy_price", "symplot", args="price")
case("sy_ties", "symplot", args="ties")
for cid, o, wt in (("sp_plain", "", ""), ("sp_round", "round(5)", ""), ("sp_fraction", "fraction", ""),
                   ("sp_root", "root", ""), ("sp_by", "by(foreign)", ""), ("sp_fraction_by", "fraction by(foreign)", ""),
                   ("sp_fw", "", "[fw=fwv]"), ("sp_aw", "", "[aw=weight]"), ("sp_iw", "", "[iw=weight]"),
                   ("sp_round_root", "round(5) root", "")):
    case(cid, "spikeplot", o, wt=wt)
for cid, a, o in (("d_plain", "mpg", ""), ("d_over", "mpg", "over(foreign)"), ("d_over5", "mpg", "over(rep78)"),
                  ("d_by", "mpg", "by(foreign)"), ("d_varlist", "mpg trunk", ""), ("d_varlist3", "mpg trunk turn", ""),
                  ("d_mean", "mpg", "over(foreign) mean"), ("d_median", "mpg", "over(foreign) median"),
                  ("d_bar", "mpg", "over(foreign) bar"), ("d_mean_bar", "mpg", "over(foreign) mean bar"),
                  ("d_median_bar", "mpg", "over(foreign) median bar"), ("d_center", "mpg", "over(foreign) center"),
                  ("d_centre", "mpg", "over(foreign) centre"), ("d_bounded", "mpg", "over(foreign) bounded"),
                  ("d_nogroup", "mpg", "over(foreign) nogroup"), ("d_exact", "mpg", "over(foreign) exact_y"),
                  ("d_nx", "mpg", "over(foreign) nx(10)"), ("d_ny", "mpg", "over(foreign) ny(10)"),
                  ("d_incr", "mpg", "over(foreign) incr(3)"), ("d_price", "price", "over(foreign)"),
                  ("d_price_ny", "price", "over(rep78) ny(20) center"), ("d_varlist_mean_bar", "mpg trunk", "mean bar"),
                  ("d_msymbol", "mpg", "over(foreign) msymbol(Oh)")):
    case(cid, "dotplot", o, args=a, layout=True)
case("g_plain", "grmeanby")
case("g_median", "grmeanby", "median")
case("g_three", "grmeanby", "summarize(mpg)", args="foreign rep78 headroom")
case("g_aw", "grmeanby", "summarize(mpg)", args="foreign rep78 [aw=weight]")
case("g_fw", "grmeanby", "summarize(mpg)", args="foreign rep78 [fw=fwv]")
for cid, a, o in (("gl_plain", "mpg", ""), ("gl_fraction", "mpg", "fraction"), ("gl_frequency", "mpg", "frequency"),
                  ("gl_percent", "mpg", "percent"), ("gl_nonormal", "mpg", "nonormal"), ("gl_bin", "mpg", "bin(5)"),
                  ("gl_zneg", "zneg", ""), ("gl_price", "price", ""), ("gl_title", "mpg", "title(cxtitle)")):
    case(cid, "gladder", o, args=a, layout=True)
for cid, a, o in (("ql_plain", "mpg", ""), ("ql_grid", "mpg", "grid"), ("ql_zneg", "zneg", ""),
                  ("ql_price", "price", "")):
    case(cid, "qladder", o, args=a, layout=True)

with open(os.path.join(WORK, "cmd_probes.json"), "w") as f:
    json.dump({"W": W, "C": C}, f)
with open(os.path.join(WORK, "cmd_probes_W.do"), "w") as f:
    for i, p in enumerate(W):
        if i % 100 == 0:
            f.write('display "##PROGRESS W %d of %d"\n' % (i, len(W)))
        f.write("cx_data\ncapture graph drop _all\n")
        f.write('display "##P %s"\n' % p["id"])
        f.write("capture noisily %s\n" % p["line"])
        f.write('display "##RC " _rc\n')
        f.write("capture graph dir, memory\n")
        f.write('display "##GRAPHS " wordcount(r(list)) " " c(k) " " c(N)\n')
with open(os.path.join(WORK, "cmd_probes_C.do"), "w") as f:
    for i, p in enumerate(C):
        if i % 25 == 0:
            f.write('display "##PROGRESS C %d of %d"\n' % (i, len(C)))
        f.write("cx_data\ncapture graph drop _all\ncapture serset clear\n")
        f.write('display "##P %s"\n' % p["id"])
        # (kdensity refuses scheme() under nograph.)
        f.write("capture noisily %s\n" % (p["line"] if "nograph" in p["line"] else
                                          p["line"] + ("" if "," in p["line"] else ",") + " scheme(stcolor)"))
        f.write('display "##RC " _rc\n')
        f.write("cx_rdump\n")
        f.write('capture graph export "svg/%s.svg", replace\n' % p["id"])
        f.write('display "##SVG " _rc\n')
        f.write("cx_gen %s\n" % p["id"])
        f.write("cx_ser %s\n" % p["id"])
        f.write("cx_data\ncapture graph drop _all\n")
        f.write('display "##T %s"\n' % p["id"])
        f.write("set trace on\n")
        f.write("capture noisily %s\n" % p["line"])
        f.write("set trace off\n")
        f.write('display "##TEND"\n')
print("CX probes written: W", len(W), "C", len(C))
end

set tracedepth 2
set tracesep off
set traceindent off
set tracenumber off

if inlist("${CX_ONLY}", "", "W") {
    capture log close cxw
    log using "${CX_WORK}/cmd_probes_W.log", text replace name(cxw)
    do "${CX_WORK}/cmd_probes_W.do"
    log close cxw
}
if inlist("${CX_ONLY}", "", "C") {
    capture log close cxc
    log using "${CX_WORK}/cmd_probes_C.log", text replace name(cxc)
    do "${CX_WORK}/cmd_probes_C.do"
    log close cxc
}

python:
import csv, json, math, os, re, sys
from sfi import Macro

WORK = Macro.getGlobal("CX_WORK")
REPO = Macro.getGlobal("CX_REPO")
ONLY = Macro.getGlobal("CX_ONLY").strip().upper()
sys.path.insert(0, os.path.join(REPO, "scripts"))
import svg_truth

spec = json.load(open(os.path.join(WORK, "cmd_probes.json")))
META = {
    "source": "scripts/extract_cmd_truth.do",
    "extracted": Macro.getGlobal("CX_WHEN"),
    "stata_version": Macro.getGlobal("CX_VER"),
    "born_date": Macro.getGlobal("CX_BORN"),
    "dash_commit": open(os.path.join(WORK, "git_head.txt")).read().strip(),
    "data": "sysuse auto; zneg = mpg - 20; ties = ceil(mpg/10); fwv = ceil(trunk/5)",
}
FIX = os.path.join(REPO, "test", "fixtures")


def dump(name, obj):
    with open(os.path.join(FIX, name), "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")
    print("CX wrote test/fixtures/" + name)


def hexnum(s):
    s = s.strip()
    if s in ("", "."):
        return None
    m = re.match(r"([+-])([0-9a-f])\.([0-9a-f]+)X([+-])([0-9a-f]+)$", s)
    if not m:
        return None
    return float.fromhex("%s0x%s.%sp%s%d" % (m.group(1), m.group(2), m.group(3), m.group(4), int(m.group(5), 16)))


def echo(l):
    return l.startswith((". ", "> ", "  ")) and False


def sections(path, start):
    """{id: [lines]} between a start marker line and the next start marker."""
    out, cur = {}, None
    for l in open(path, errors="replace"):
        l = l.rstrip("\n")
        if l.startswith(start + " "):
            cur = l[len(start) + 1:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(l)
    return out


if ONLY in ("", "W", "P"):
    sec = sections(os.path.join(WORK, "cmd_probes_W.log"), "##P")
    rows = []
    for p in spec["W"]:
        ls = sec.get(p["id"], [])
        rc, graphs, out = None, None, []
        for l in ls:
            if l.startswith("##RC "):
                rc = int(l[5:])
            elif l.startswith("##GRAPHS "):
                graphs = int(l.split()[1])
                break
            elif rc is None and l.strip() and not l.startswith((". ", "> ", "##")):
                out.append(l.strip())
        rows.append({"cmd": p["cmd"], "kind": p["kind"], "typed": p["typed"], "line": p["line"], "rc": rc,
                     "graphs": graphs, "first_line": out[0] if out else "",
                     "last_line": out[-1] if out else ""})
    words = {}
    for cmd in sorted(set(r["cmd"] for r in rows)):
        sp = [r for r in rows if r["cmd"] == cmd and r["kind"] == "word"]
        drawn = {r["typed"]: (r["rc"] == 0 and (r["graphs"] or 0) > 0) for r in sp}
        mn = cmd
        for k in range(len(cmd) - 1, 0, -1):
            if not drawn.get(cmd[:k]):
                break
            mn = cmd[:k]
        words[cmd] = {"min": mn,
                      "also": [k for k in drawn if drawn[k] and len(k) < len(mn)],
                      "spellings": {r["typed"]: {"rc": r["rc"], "graphs": r["graphs"], "first_line": r["first_line"]}
                                    for r in sp}}
    out = {"_meta": dict(META, note="graphs: the number of graphs in memory after the line; a shorter spelling "
                                    "counts only when it returns 0 and leaves a graph; min: the shortest spelling "
                                    "from which every longer one draws; also: shorter spellings that draw though "
                                    "a spelling between them and min does not"),
           "command_words": words,
           "cases": {}}
    for r in rows:
        if r["kind"] != "word":
            out["cases"].setdefault(r["kind"], {})[r["cmd"]] = {
                "typed": r["line"], "rc": r["rc"], "graphs": r["graphs"],
                "first_line": r["first_line"], "last_line": r["last_line"]}
    dump("wp54_command_words_truth.json", out)

if ONLY in ("", "C", "P"):
    log = os.path.join(WORK, "cmd_probes_C.log")
    sec = sections(log, "##P")
    tsec = sections(log, "##T")
    calls, results, plotted, layout = {}, {}, {}, {}
    for p in spec["C"]:
        cid = p["id"]
        ls = sec.get(cid, [])
        rc, shown, rs, rm, rx, gv, sv, sn, svgrc = None, [], {}, {}, {}, [], {}, {}, None
        for l in ls:
            if l.startswith("##T "):
                break
            if l.startswith("##RC "):
                rc = int(l[5:])
            elif l.startswith("##RS "):
                t = l.split()
                rs[t[1]] = {"hex": t[2], "value": hexnum(t[2])}
            elif l.startswith("##RM "):
                t = l[5:].split(" ", 1)
                rm[t[0]] = t[1] if len(t) > 1 else ""
            elif l.startswith("##RX "):
                t = l.split()
                rx[t[1]] = [int(t[2]), int(t[3])]
            elif l.startswith("##GV "):
                t = l[5:].split(" ", 4)
                gv.append({"name": t[0], "type": t[1], "format": t[2], "nonmissing": int(t[3]),
                           "label": t[4] if len(t) > 4 else ""})
            elif l.startswith("##SV "):
                t = l[5:].split(" ", 3)
                sv.setdefault(t[0], []).append({"name": t[1], "type": t[2], "label": t[3] if len(t) > 3 else ""})
            elif l.startswith("##SN "):
                t = l.split()
                sn[t[1]] = int(t[2])
            elif l.startswith("##SVG "):
                svgrc = int(l[6:])
            elif rc is None and l.strip() and not l.startswith((". ", "> ", "##")):
                shown.append(l.rstrip())
        def table(fn):
            if not os.path.exists(fn):
                return None
            with open(fn, newline="") as f:
                rd = list(csv.reader(f))
            if not rd:
                return None
            return {h: [c for c in col] for h, col in zip(rd[0], zip(*rd[1:]))} if len(rd) > 1 else {h: [] for h in rd[0]}
        gen = table(os.path.join(WORK, "gen", cid + ".csv"))
        results[cid] = {"cmd": p["cmd"], "typed": p["line"], "rc": rc, "displayed": shown,
                        "r_scalars": rs, "r_macros": rm, "r_matrices": rx,
                        "generated": [dict(g, hex=(gen or {}).get(g["name"])) for g in gv]}
        sers = []
        for k in sorted(sv, key=int):
            tb = table(os.path.join(WORK, "ser", "%s_%s.csv" % (cid, k)))
            sers.append({"serset": int(k), "n": sn.get(k), "variables": sv[k], "hex": tb})
        plotted[cid] = {"cmd": p["cmd"], "typed": p["line"], "rc": rc, "sersets": sers}
        # The traced run: the expanded lines that call graph twoway or graph
        # combine (and, in the ladders, each panel's command).
        tl, buf = [], None
        for l in tsec.get(cid, []):
            if l.startswith("##TEND"):
                break
            if l.startswith(("- ", "= ")):
                if buf:
                    tl.append(buf)
                buf = l
            elif buf is not None and not l.startswith(("##", ". ")):
                buf += l[2:] if l.startswith("> ") else l
            else:
                if buf:
                    tl.append(buf)
                buf = None
        if buf:
            tl.append(buf)
        want = re.compile(r"\b(graph twoway|twoway|graph combine|gr combine|histogram|qnorm)\b")
        keep = []
        for i, l in enumerate(tl):
            body = l[2:].strip()
            if not want.search(body):
                continue
            if l.startswith("- ") and i + 1 < len(tl) and tl[i + 1].startswith("= "):
                continue
            if re.match(r"(version [0-9.]+\s*:\s*)?(graph twoway|twoway|graph combine|gr combine|histogram|qnorm)\b",
                        re.sub(r"^(capture |cap |noisily |quietly |qui )+", "", body)):
                keep.append(re.sub(r"\s+", " ", body))
        doc = None
        fn = os.path.join(WORK, "svg", cid + ".svg")
        if rc == 0 and svgrc == 0 and os.path.exists(fn):
            doc = svg_truth.svg_document(fn)
        texts = [{"text": t.get("text"), "x": t.get("x"), "y": t.get("y"), "size": t.get("size"),
                  "anchor": t.get("anchor"), "rotate": t.get("rotate")} for t in (doc or {}).get("texts", [])]
        calls[cid] = {"cmd": p["cmd"], "typed": p["line"], "rc": rc, "calls": keep,
                      "texts": [t["text"] for t in texts]}
        if p["layout"] and doc is not None:
            layout[cid] = {"cmd": p["cmd"], "typed": p["line"], "canvas": doc.get("canvas"),
                           "plotregion": doc.get("plotregion"), "regions": doc.get("regions"),
                           "texts": texts,
                           "rects": doc.get("rects"),
                           "hlines": doc.get("hlines"), "vlines": doc.get("vlines"),
                           "diaglines": doc.get("diaglines"),
                           "circles": svg_truth.svg_circles(fn)}
    # Overlay scaling (T-54.5): the histogram's normal and kdensity overlays
    # against the density curve times each candidate scale.
    scaling = {}
    for cid, pl in plotted.items():
        if pl["cmd"] != "histogram" or pl["rc"] != 0:
            continue
        r = results[cid]["r_scalars"]
        scaling[cid] = {"typed": pl["typed"],
                        "r": {k: v["value"] for k, v in r.items()},
                        "sersets": [{"serset": s["serset"], "n": s["n"],
                                     "variables": [v["name"] for v in s["variables"]],
                                     "max": {v["name"]: max([hexnum(x) for x in (s["hex"] or {}).get(v["name"], [])
                                                             if hexnum(x) is not None] or [None])
                                             for v in s["variables"]}}
                                    for s in pl["sersets"]]}
    note = "hex: Stata's %21x text of each value, in the serset's (or the data's) row order"
    dump("cmd_traced_calls_truth.json", dict({"_meta": dict(META, note="calls: the expanded lines of a traced run "
                                                            "(tracedepth 2) that start graph twoway, twoway, graph combine, "
                                                            "histogram or qnorm; texts: the SVG's text runs in document order "
                                                            "under scheme(stcolor)")}, **calls))
    dump("cmd_results_truth.json", dict({"_meta": dict(META, note=note)}, **results))
    dump("cmd_plotted_truth.json", dict({"_meta": dict(META, note=note), "overlay_scaling": scaling}, **plotted))
    dump("cmd_layout_truth.json", dict({"_meta": dict(META, note="scripts/svg_truth.py's reading of each SVG "
                                                      "(scheme(stcolor), Stata's default size), px")}, **layout))
end
