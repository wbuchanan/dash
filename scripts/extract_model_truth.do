*! extract_model_truth.do
*! Measure, BY PROBING STATA ITSELF, what the graph commands that draw from a
*! fitted model or from -margins- hold and leave behind when they are run
*! with the graph not displayed (WP-55, trials T-55.1, T-55.3 to T-55.7,
*! T-55.9, T-55.10): rvfplot, rvpplot, avplot, avplots, cprplot, acprplot,
*! lvr2plot, lroc, lsens, roctab, roccomp, rocplot, rocregplot, npgraph,
*! fracplot, fp plot, marginsplot, estat coefplot and estat waldplot.
*!
*! Parts, chosen by the environment variable MODEL_ONLY (empty = all):
*!
*!   S  the cases: each command with -nodraw name()-, plain and with each
*!      option that adds a layer.  Per case: the sersets of the graph (the
*!      plotted values), the graph object's layers (type, serset, variables),
*!      its -twoway- line and titles, the SVG's texts, r(), and what the run
*!      changed (e(), the data, the sort order, graphs, sersets)
*!      -> test/fixtures/model_sersets_truth.json      (sersets, layers, side effects)
*!      -> test/fixtures/model_traced_calls_truth.json (call, titles, text runs)
*!   E  the refusals: no estimates, the wrong estimator, changed data,
*!      marginsplot without margins, qualifiers, addplot(), and by()
*!      -> test/fixtures/model_errors_truth.json
*!   M  marginsplot over a grid of -margins- calls and dimension options
*!      -> test/fixtures/marginsplot_rules_truth.json
*!   R  roctab and roccomp: r() at full precision, the displayed lines, the
*!      plotted values
*!      -> test/fixtures/cmd_roc_truth.json
*!   P  no probe is run: the fixtures are written again from the logs an
*!      earlier run left in the working directory
*!
*! Numbers are written as Stata's %21x text (the exponent is in base 16).
*! No file is fetched: the data are -sysuse- files and, for the ROC examples,
*! the 109 ratings of Hanley and McNeil (1982) typed here.
*!
*! Run from a scratch directory:
*!
*!   printf 'adopath ++ "<repo>"\ndo "<repo>/scripts/extract_model_truth.do"\n' > <dir>/run.do
*!   MODEL_ONLY=S sh <repo>/scripts/stata_slot.sh <dir> <dir>/run.do
*!
*! No persistent setting is changed.
*! ---------------------------------------------------------------------------

version 19
clear all
set more off
set linesize 255

local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" {
    capture findfile dash.ado
    if _rc {
        display as error "extract_model_truth.do: set DASH_REPO, or put the repository on the ado-path"
        exit 601
    }
    mata: st_local("repo", pathgetparent(st_global("r(fn)")))
}
while strlen(`"`repo'"') > 1 & inlist(substr(`"`repo'"', -1, 1), "/", char(92)) {
    local repo = substr(`"`repo'"', 1, strlen(`"`repo'"') - 1)
}
capture confirm file `"`repo'/test/run_all_cscripts.do"'
if _rc {
    display as error "extract_model_truth.do: `repo' is not a dash tree"
    exit 601
}
global MX_REPO `"`repo'"'
global MX_WORK `"`c(pwd)'"'
global MX_ONLY : environment MODEL_ONLY
global MX_WHEN = c(current_date) + " " + c(current_time)
global MX_BORN = c(born_date)
global MX_VER  = c(stata_version)
quietly shell git -C "${MX_REPO}" rev-parse HEAD > "${MX_WORK}/git_head.txt"
foreach d in svg ser chk {
    capture mkdir "${MX_WORK}/`d'"
}

mata:
void mx_mat(string scalar nm)
{
    real matrix M
    real scalar i, j
    M = st_matrix(nm)
    for (i = 1; i <= rows(M); i++) {
        for (j = 1; j <= cols(M); j++) {
            printf("##RXE %s %g %g %21x\n", nm, i, j, M[i, j])
        }
    }
}
string scalar mx_hash(string scalar nm)
{
    return(strofreal(hash1(st_matrix(nm)), "%12.0f"))
}
end

* mx_data <which>: the data a probe starts from.
capture program drop mx_data
program mx_data
    args which
    if "`which'" == "auto" {
        sysuse auto, clear
        generate byte hi = headroom > 3
    }
    else if "`which'" == "nlsw" {
        sysuse nlsw88, clear
    }
    else {
        clear
        quietly set obs 10
        generate byte disease = _n > 5
        generate byte rating = mod(_n - 1, 5) + 1
        generate int pop = real(word("33 6 6 11 2 3 2 2 11 33", _n))
        if "`which'" == "hanley" {
            quietly expand pop
            drop pop
        }
    }
end

* mx_rdump: what the last command left in r().
capture program drop mx_rdump
program mx_rdump
    local sc : r(scalars)
    local ma : r(macros)
    local mt : r(matrices)
    foreach s of local sc {
        display "##RS `s' " %21x r(`s') " " %21.15g r(`s')
    }
    foreach m of local ma {
        display `"##RM `m' `=substr(`"`r(`m')'"', 1, 200)'"'
    }
    foreach m of local mt {
        display "##RX `m' " rowsof(r(`m')) " " colsof(r(`m'))
        mata: mx_mat("r(`m')")
    }
end

* mx_edump <tag>: a digest of e().
capture program drop mx_edump
program mx_edump
    args tag
    local sc : e(scalars)
    local ma : e(macros)
    local mt : e(matrices)
    foreach s of local sc {
        display "##E `tag' S `s' " %21x e(`s')
    }
    foreach m of local ma {
        display `"##E `tag' M `m' `=substr(`"`e(`m')'"', 1, 120)'"'
    }
    foreach m of local mt {
        mata: st_local("h", mx_hash("e(`m')"))
        display "##E `tag' X `m' `h'"
    }
    capture count if e(sample)
    if !_rc display "##E `tag' N sample " r(N)
end

* mx_state <tag>: the data, the graphs and the sersets in memory.
capture program drop mx_state
program mx_state
    args tag
    capture datasignature
    local sig `r(datasignature)'
    quietly describe, varlist
    local vl `r(varlist)'
    local sl `r(sortlist)'
    capture graph dir, memory
    local gl `r(list)'
    local ns 0
    forvalues k = 0/200 {
        capture serset set `k'
        if !_rc local ++ns
    }
    display `"##ST `tag' sig=`sig' | N=`=_N' | sort=`sl' | graphs=`gl' | sersets=`ns' | scheme=`c(scheme)' | graphics=`c(graphics)'"'
    display `"##SV `tag' `vl'"'
end

* mx_gdump <object path> <label>: what a graph object says of itself.
capture program drop mx_gdump
program mx_gdump
    args path lab
    local fam `"`.`path'.graphfamily'"'
    local n 0
    capture local n = `.`path'.n'
    display `"##G `lab' | `fam' | `n'"'
    display `"##GC `lab' `.`path'.command'"'
    foreach t in title subtitle note caption l1title l2title b1title b2title t1title t2title r1title r2title {
        local k 0
        capture local k = `.`path'.`t'.text.arrnels'
        forvalues i = 1/`k' {
            display `"##GT `lab' `t' `i' `.`path'.`t'.text[`i']'"'
        }
    }
    if `"`fam'"' == "twoway" {
        foreach a in xaxis1 xaxis2 yaxis1 yaxis2 {
            local k 0
            capture local k = `.`path'.`a'.title.text.arrnels'
            forvalues i = 1/`k' {
                display `"##GA `lab' `a' `i' `.`path'.`a'.title.text[`i']'"'
            }
        }
        forvalues p = 1/200 {
            if `"`.`path'.plotregion1.plot`p'.isa'"' == "" continue, break
            display `"##GP `lab' `p' type=`.`path'.plotregion1.plot`p'.type.setting' serset=`.`path'.plotregion1.plot`p'.serset.id'"'
            display "##GPD `lab' `p'"
            capture noisily classutil describe .`path'.plotregion1.plot`p'
            display "##GPE"
        }
    }
    else {
        forvalues i = 1/`n' {
            mx_gdump `path'.graphs[`i'] `lab'.`i'
        }
    }
end

* mx_objects <id>: every graph in memory, its object and its SVG.
capture program drop mx_objects
program mx_objects
    args id
    capture graph dir, memory
    local gl `r(list)'
    display `"##GRAPHS `gl'"'
    foreach g of local gl {
        * (A graph made with nodraw is exported only once it has been
        * displayed; with graphics off the display draws nothing.)
        set graphics off
        capture graph display `g'
        capture graph export "${MX_WORK}/svg/`id'__`g'.svg", name(`g') replace
        local rc = _rc
        set graphics on
        capture confirm file "${MX_WORK}/svg/`id'__`g'.svg"
        if _rc local rc = 601
        else local rc = `rc'
        display "##SVG `g' `rc'"
        mx_gdump `g' `g'
    }
end

* mx_ser <id>: every serset in memory, as %21x text.
capture program drop mx_ser
program mx_ser
    args id
    forvalues k = 0/200 {
        capture serset set `k'
        if _rc continue
        preserve
        capture serset use, clear
        if _rc {
            restore
            continue
        }
        quietly ds
        foreach v in `r(varlist)' {
            local t : type `v'
            local l : variable label `v'
            local f : format `v'
            display `"##SS `k' `v' `t' `f' `l'"'
            capture format `v' %21x
        }
        display "##SN `k' " _N
        if _N <= 2000 {
            quietly export delimited using "${MX_WORK}/ser/`id'_`k'.csv", replace datafmt
        }
        restore
    }
end

* mx_count: how many graphs and sersets are in memory.
capture program drop mx_count
program mx_count
    capture graph dir, memory
    display "##GRAPHS " wordcount(r(list))
    local n 0
    forvalues k = 0/200 {
        capture serset set `k'
        if !_rc local ++n
    }
    display "##SERSETS `n'"
end

* mx_chk <id>: the variables a check left (named mx_*), in the data's order.
capture program drop mx_chk
program mx_chk
    args id
    capture unab gl : mx_*
    if _rc exit
    preserve
    quietly keep if e(sample)
    format `gl' %21x
    quietly export delimited `gl' using "${MX_WORK}/chk/`id'.csv", replace datafmt
    restore
end

python:
import json, os
from sfi import Macro

WORK = Macro.getGlobal("MX_WORK")
ONLY = Macro.getGlobal("MX_ONLY").strip().upper()

SETUP = {
    "auto": ["mx_data auto"],
    "reg": ["mx_data auto", "quietly regress price mpg weight i.foreign"],
    "reg_if": ["mx_data auto", "quietly regress price mpg weight i.foreign if rep78 < ."],
    "logi": ["mx_data auto", "quietly logistic foreign mpg weight"],
    "logit": ["mx_data auto", "quietly logit foreign mpg weight"],
    "han": ["mx_data hanley"],
    "hanw": ["mx_data hanleyw"],
    "rocfit": ["mx_data hanley", "quietly rocfit disease rating"],
    "rocreg1": ["mx_data auto", "set seed 1", "quietly rocreg foreign mpg, breps(20) nodots"],
    "rocreg2": ["mx_data auto", "set seed 1", "quietly rocreg foreign mpg weight, breps(20) nodots"],
    "rocregml": ["mx_data auto", "quietly rocreg foreign mpg, probit ml"],
    "np": ["mx_data auto", "quietly npregress kernel mpg weight"],
    "fp": ["mx_data auto", "quietly fp <weight>: regress mpg <weight> foreign"],
    "fracpoly": ["mx_data auto", "quietly fracpoly: regress mpg weight foreign"],
    "mfp": ["mx_data auto", "quietly mfp: regress mpg weight foreign"],
    "sq": ["mx_data auto", "set seed 1", "quietly sqreg price mpg weight, quantiles(.25 .5 .75) reps(20) nodots"],
    "ivq": ["mx_data auto", "quietly ivqregress iqr price (mpg = trunk headroom turn), quantile(25 50 75)"],
    "m_f": ["mx_data auto", "quietly regress price i.foreign mpg"],
    "m_fr": ["mx_data auto", "quietly regress price i.foreign##i.rep78 mpg"],
    "m_c": ["mx_data auto", "quietly regress price mpg weight i.foreign"],
    "m_n": ["mx_data nlsw", "quietly regress wage i.race##i.married##i.collgrad c.age c.tenure"],
    "m_l": ["mx_data nlsw", "quietly logit union i.race##i.collgrad age"],
    "m_ml": ["mx_data nlsw", "quietly mlogit race i.collgrad age"],
}

CASES = []


def case(part, cid, setup, line, pre="", check=(), raw=False, cmd=None):
    CASES.append({"part": part, "id": cid, "setup": setup, "pre": pre, "line": line, "check": list(check),
                  "raw": raw, "cmd": cmd or line.split(",")[0].split()[0]})


RES = ("predict double mx_y, residuals", "predict double mx_x, xb")
S = "S"
case(S, "rvf", "reg", "rvfplot", check=RES)
case(S, "rvf_if", "reg_if", "rvfplot", check=RES)
case(S, "rvp", "reg", "rvpplot mpg", check=("predict double mx_y, residuals", "generate double mx_x = mpg"))
case(S, "avp", "reg", "avplot mpg")
case(S, "avp_factor", "reg", "avplot 1.foreign")
case(S, "avps", "reg", "avplots")
for o in ("", "lowess", "mspline"):
    case(S, "cpr" + ("_" + o if o else ""), "reg", "cprplot mpg" + (", " + o if o else ""))
    case(S, "acpr" + ("_" + o if o else ""), "reg", "acprplot mpg" + (", " + o if o else ""))
case(S, "lvr", "reg", "lvr2plot", check=("predict double mx_y, leverage", "predict double mx_r, rstandard"))
case(S, "lroc", "logi", "lroc")
case(S, "lroc_depvar", "logi", "lroc foreign")
case(S, "lroc_nograph", "logi", "lroc, nograph", raw=True)
case(S, "lsens", "logi", "lsens")
case(S, "lsens_gen", "logi", "lsens, genprob(mx_p) gensens(mx_se) genspec(mx_sp)")
case(S, "lsens_nograph", "logi", "lsens, nograph", raw=True)
case(S, "roctab", "han", "roctab disease rating, graph")
case(S, "roctab_summary", "han", "roctab disease rating, graph summary")
case(S, "roctab_lorenz", "han", "roctab disease rating, lorenz graph")
case(S, "roctab_nograph", "han", "roctab disease rating", raw=True)
case(S, "roccomp", "auto", "roccomp foreign mpg weight, graph")
case(S, "roccomp_summary", "auto", "roccomp foreign mpg weight, graph summary")
case(S, "roccomp_by", "auto", "roccomp foreign mpg, by(hi) graph")
case(S, "roccomp_separate", "auto", "roccomp foreign mpg weight, graph separate")
case(S, "roccomp_binormal", "auto", "roccomp foreign rep78 headroom, graph binormal")
case(S, "roccomp_norefline", "auto", "roccomp foreign mpg weight, graph norefline")
case(S, "roccomp_nograph", "auto", "roccomp foreign mpg weight", raw=True)
case(S, "rocplot", "rocfit", "rocplot")
case(S, "rocplot_confband", "rocfit", "rocplot, confband")
case(S, "rocregplot", "rocreg1", "rocregplot")
case(S, "rocregplot_two", "rocreg2", "rocregplot")
case(S, "rocregplot_ml", "rocregml", "rocregplot")
case(S, "rocregplot_roc", "rocreg1", "rocregplot, roc(.3 .6)")
case(S, "rocregplot_invroc", "rocreg1", "rocregplot, invroc(.5)")
case(S, "npgraph", "np", "npgraph")
case(S, "fpplot", "fp", "fp plot, residuals(none)", cmd="fp plot")
case(S, "fpplot_residuals", "fp", "fp plot, residuals(partial)", cmd="fp plot")
case(S, "fracplot", "fracpoly", "fracplot")
case(S, "fracplot_mfp", "mfp", "fracplot weight")
case(S, "sq_coefplot", "sq", "estat coefplot", cmd="estat coefplot")
case(S, "sq_coefplot_var", "sq", "estat coefplot mpg", cmd="estat coefplot")
case(S, "ivq_coefplot", "ivq", "estat coefplot", cmd="estat coefplot")
case(S, "ivq_waldplot", "ivq", "estat waldplot", cmd="estat waldplot")
for cid, o in (("mp", ""), ("mp_noci", "noci"), ("mp_area", "recast(line) recastci(rarea)"),
               ("mp_horizontal", "horizontal"), ("mp_by", "bydimension(foreign)"),
               ("mp_graph", "graphdimension(foreign)")):
    case(S, cid, "m_fr", "marginsplot" + (", " + o if o else ""), pre="quietly margins foreign#rep78")

# ---- part M: marginsplot's rules --------------------------------------------
MG = (
    ("f", "m_f", "margins foreign", ("foreign",)),
    ("fr", "m_fr", "margins foreign#rep78", ("foreign", "rep78")),
    ("f_at", "m_f", "margins foreign, at(mpg=(15(5)35))", ("foreign", "mpg")),
    ("at", "m_f", "margins, at(mpg=(15(5)35))", ("mpg",)),
    ("at2", "m_c", "margins, at(mpg=(15 25 35) weight=(2000 4000))", ("mpg", "weight")),
    ("n3", "m_n", "margins race#married#collgrad", ("race", "married", "collgrad")),
    ("n2_at", "m_n", "margins race#married, at(age=(35(3)44))", ("race", "married", "age")),
    ("dydx1", "m_c", "margins, dydx(mpg)", ()),
    ("dydx2", "m_c", "margins, dydx(mpg weight)", ()),
    ("dydxall", "m_c", "margins, dydx(*)", ()),
    ("dydx_f", "m_c", "margins foreign, dydx(mpg)", ("foreign",)),
    ("dydx_at", "m_c", "margins, dydx(mpg) at(weight=(2000(1000)4000))", ("weight",)),
    ("over", "m_c", "margins, over(foreign)", ("foreign",)),
    ("over2", "m_fr", "margins rep78, over(foreign)", ("rep78", "foreign")),
    ("contrast", "m_n", "margins r.race", ()),
    ("contrast2", "m_n", "margins r.race, over(married)", ("married",)),
    ("pwcompare", "m_n", "margins race, pwcompare", ()),
    ("logit", "m_l", "margins race#collgrad", ("race", "collgrad")),
    ("logit2", "m_l", "margins race, predict(pr) predict(xb)", ("race",)),
    ("mlogit", "m_ml", "margins collgrad", ("collgrad",)),
    ("mlogit1", "m_ml", "margins collgrad, predict(outcome(1))", ("collgrad",)),
)
for mid, setup, mline, dims in MG:
    opts = [("default", "")]
    for d in dims:
        for o in ("xdimension", "plotdimension", "bydimension", "graphdimension"):
            opts.append(("%s_%s" % (o[:1], d), "%s(%s)" % (o, d)))
    for o, t in (("horizontal", "horizontal"), ("noci", "noci"), ("line", "recast(line)"),
                 ("rarea", "recastci(rarea)"), ("bar", "recast(bar)")):
        opts.append((o, t))
    for oid, o in opts:
        CASES.append({"part": "M", "id": "mg_%s_%s" % (mid, oid), "setup": setup, "pre": "quietly " + mline,
                      "line": "marginsplot" + (", " + o if o else ""), "check": [], "raw": False,
                      "cmd": "marginsplot", "margins": mline, "option": o})

# ---- part R: roctab and roccomp ----------------------------------------------
R = "R"
for cid, o in (("plain", "graph"), ("bamber", "graph bamber"), ("hanley", "graph hanley"),
               ("binomial", "graph binomial"), ("level90", "graph level(90)"), ("lorenz", "lorenz graph"),
               ("summary", "graph summary"), ("detail", "graph detail"), ("table", "graph table")):
    case(R, "roctab_" + cid, "han", "roctab disease rating, " + o)
case(R, "roctab_fw", "hanw", "roctab disease rating [fw=pop], graph")
case(R, "roctab_auto", "auto", "roctab foreign mpg, graph summary")
case(R, "roctab_auto_weight", "auto", "roctab foreign weight, graph summary")
case(R, "roccomp_two", "auto", "roccomp foreign mpg weight, graph summary")
case(R, "roccomp_three", "auto", "roccomp foreign mpg weight length, graph summary")
case(R, "roccomp_by", "auto", "roccomp foreign mpg, by(hi) graph summary")
case(R, "roccomp_binormal", "auto", "roccomp foreign rep78 headroom, graph summary binormal")

# ---- part E: refusals and by() ------------------------------------------------
E = []


def probe(kind, setup, line, extra=()):
    E.append({"kind": kind, "setup": setup, "extra": list(extra), "line": line})


ALL = ("rvfplot", "rvpplot mpg", "avplot mpg", "avplots", "cprplot mpg", "acprplot mpg", "lvr2plot", "lroc",
       "lsens", "rocplot", "rocregplot", "npgraph", "fracplot", "fp plot, residuals(none)", "marginsplot",
       "estat coefplot", "estat waldplot")
for l in ALL:
    probe("no_estimates", "auto", l, ("ereturn clear",))
for l in ("rvfplot", "rvpplot mpg", "avplot mpg", "avplots", "cprplot mpg", "acprplot mpg", "lvr2plot"):
    probe("wrong_estimator", "logit", l)
for l in ("lroc", "lsens", "rocplot", "rocregplot", "npgraph", "fracplot", "fp plot, residuals(none)",
          "marginsplot", "estat coefplot", "estat waldplot"):
    probe("wrong_estimator", "reg", l)
for l in ("rvfplot", "rvpplot mpg", "avplot mpg", "avplots", "cprplot mpg", "lvr2plot"):
    probe("variable_dropped", "reg", l, ("drop mpg",))
    probe("rows_dropped", "reg", l, ("quietly keep in 1/20",))
for l in ("lroc", "lsens"):
    probe("variable_dropped", "logi", l, ("drop mpg",))
    probe("rows_dropped", "logi", l, ("quietly keep in 1/20",))
probe("not_after_margins", "m_f", "marginsplot", ("quietly margins foreign", "quietly summarize mpg"))
probe("margins_post", "m_f", "marginsplot", ("quietly margins foreign, post",))
probe("marginsplot_using", "m_f", "marginsplot using mx_none", ("quietly margins foreign",))
probe("margins_twice", "m_f", "marginsplot", ("quietly margins foreign", "quietly margins, at(mpg=(15 25))"))
for l in ("rvfplot if foreign", "rvfplot in 1/10", "rvfplot [fw=rep78]", "rvfplot mpg", "avplot", "avplot make",
          "avplot mpg weight", "rvpplot", "cprplot", "lvr2plot mpg"):
    probe("qualifier", "reg", l)
for l in ("lroc if foreign", "lroc in 1/10", "lroc [fw=rep78]", "lsens if foreign", "lroc mpg"):
    probe("qualifier", "logi", l)
for l in ("marginsplot if foreign", "marginsplot in 1/2", "marginsplot foreign"):
    probe("qualifier", "m_f", l, ("quietly margins foreign",))
for s, l in (("reg", "rvfplot"), ("reg", "avplot mpg"), ("reg", "cprplot mpg"), ("logi", "lroc"), ("logi", "lsens"),
             ("rocfit", "rocplot"), ("np", "npgraph"), ("sq", "estat coefplot")):
    probe("addplot", s, l + ", addplot(function y = x)")
    probe("plot", s, l + ", plot(function y = x)")
    probe("overlay_bars", s, l + " || function y = x")
probe("addplot", "m_f", "marginsplot, addplot(function y = 6000, range(0 1))", ("quietly margins foreign",))
probe("roctab_no_graph_option", "han", "roctab disease rating")
probe("roccomp_no_graph_option", "auto", "roccomp foreign mpg weight")
probe("roctab_string", "auto", "roctab foreign make, graph")
probe("roctab_not_binary", "auto", "roctab rep78 mpg, graph")
for s, l in (("reg", "rvfplot"), ("reg", "rvpplot mpg"), ("reg", "avplot mpg"), ("reg", "avplots"),
             ("reg", "cprplot mpg"), ("reg", "acprplot mpg"), ("reg", "lvr2plot"), ("logi", "lroc"),
             ("logi", "lsens"), ("han", "roctab disease rating, graph"), ("rocfit", "rocplot"),
             ("rocreg1", "rocregplot"), ("np", "npgraph"), ("fp", "fp plot, residuals(none)"),
             ("fracpoly", "fracplot"), ("sq", "estat coefplot"), ("ivq", "estat coefplot"),
             ("ivq", "estat waldplot")):
    by = "by(disease)" if s in ("han", "rocfit") else "by(foreign)"
    probe("by", s, l + ("" if "," in l else ",") + " " + by)
probe("by", "m_fr", "marginsplot, by(foreign)", ("quietly margins foreign#rep78",))
for i, p in enumerate(E):
    p["id"] = "e%03d" % i

with open(os.path.join(WORK, "model_probes.json"), "w") as f:
    json.dump({"cases": CASES, "E": E, "setup": SETUP}, f)


def write_cases(part):
    cs = [c for c in CASES if c["part"] == part]
    with open(os.path.join(WORK, "model_probes_%s.do" % part), "w") as f:
        for i, c in enumerate(cs):
            if i % 25 == 0:
                f.write('display "##PROGRESS %s %d of %d"\n' % (part, i, len(cs)))
            f.write("capture graph drop _all\ncapture serset clear\n")
            for l in SETUP[c["setup"]]:
                f.write(l + "\n")
            f.write('display "##P %s"\n' % c["id"])
            f.write("mx_state before\nmx_edump before\n")
            if c["pre"]:
                f.write(c["pre"] + "\n")
            line = c["line"] if c["raw"] else c["line"] + ("" if "," in c["line"] else ",") + " nodraw name(mxg)"
            f.write('display "##RUN"\n')
            f.write("capture noisily %s\n" % line)
            f.write('display "##RC " _rc\n')
            f.write("mx_rdump\nmx_edump after\n")
            f.write("mx_objects %s\nmx_ser %s\n" % (c["id"], c["id"]))
            f.write("capture graph drop _all\nmx_state after\n")
            if c["check"]:
                for l in c["check"]:
                    f.write("capture noisily quietly %s\n" % l)
                f.write("mx_chk %s\n" % c["id"])
            f.write('display "##END"\n')
    return len(cs)


n = {p: write_cases(p) for p in "SMR"}
with open(os.path.join(WORK, "model_probes_E.do"), "w") as f:
    for i, p in enumerate(E):
        f.write("capture graph drop _all\ncapture serset clear\n")
        for l in SETUP[p["setup"]] + p["extra"]:
            f.write(l + "\n")
        f.write('display "##P %s"\n' % p["id"])
        f.write('display "##RUN"\n')
        f.write("capture noisily %s\n" % p["line"])
        f.write('display "##RC " _rc\n')
        f.write("mx_count\n")
        f.write('display "##END"\n')
print("MX probes written:", n, "E", len(E))
end

foreach part in S E M R {
    if inlist("${MX_ONLY}", "", "`part'") {
        capture log close mx`part'
        log using "${MX_WORK}/model_probes_`part'.log", text replace name(mx`part')
        if "`part'" == "E" set graphics off
        do "${MX_WORK}/model_probes_`part'.do"
        if "`part'" == "E" set graphics on
        log close mx`part'
    }
}

python:
import csv, json, os, re, struct, sys
from sfi import Macro

WORK = Macro.getGlobal("MX_WORK")
REPO = Macro.getGlobal("MX_REPO")
ONLY = Macro.getGlobal("MX_ONLY").strip().upper()
sys.path.insert(0, os.path.join(REPO, "scripts"))
import svg_truth

spec = json.load(open(os.path.join(WORK, "model_probes.json")))
META = {
    "source": "scripts/extract_model_truth.do",
    "extracted": Macro.getGlobal("MX_WHEN"),
    "stata_version": Macro.getGlobal("MX_VER"),
    "born_date": Macro.getGlobal("MX_BORN"),
    "dash_commit": open(os.path.join(WORK, "git_head.txt")).read().strip(),
    "data": "sysuse auto with hi = headroom > 3; sysuse nlsw88; the 109 ratings of Hanley and McNeil (1982)",
}
FIX = os.path.join(REPO, "test", "fixtures")


def dump(name, obj):
    with open(os.path.join(FIX, name), "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")
    print("MX wrote test/fixtures/" + name)


def hexnum(s):
    s = s.strip()
    m = re.match(r"([+-])([0-9a-f])\.([0-9a-f]+)X([+-])([0-9a-f]+)$", s)
    if not m:
        return None
    return float.fromhex("%s0x%s.%sp%s%d" % (m.group(1), m.group(2), m.group(3), m.group(4), int(m.group(5), 16)))


def sections(path):
    """{id: [lines]} between ##P and ##END, with a wrapped ## line joined."""
    out, cur, zone = {}, None, None
    if not os.path.exists(path):
        return out
    for l in open(path, errors="replace"):
        l = l.rstrip("\n")
        if l.startswith("##P "):
            cur = out.setdefault(l[4:].strip(), [])
            zone = None
            continue
        if cur is None:
            continue
        if l.startswith("##END"):
            cur = None
            continue
        if l.startswith("##"):
            cur.append(l)
            zone = "free" if l.startswith(("##RUN", "##GPD")) else "mark"
            continue
        if zone == "mark" and l.startswith("> "):
            cur[-1] += l[2:]      # a displayed line wrapped at the line size
            continue
        if l.startswith((". ", "> ")) or l == ".":
            if zone == "mark":
                zone = None
            continue
        if zone == "mark" and l:
            cur[-1] += l
        elif zone == "free":
            cur.append(l)
    return out


def digest(ls, tag):
    return sorted(l[len("##E %s " % tag):] for l in ls if l.startswith("##E %s " % tag))


def state(ls, tag):
    st = [l for l in ls if l.startswith("##ST %s " % tag)]
    sv = [l for l in ls if l.startswith("##SV %s" % tag)]
    d = {}
    if st:
        for part in st[0][len("##ST %s " % tag):].split(" | "):
            k, _, v = part.partition("=")
            d[k.strip()] = v.strip()
    d["vars"] = sv[0][len("##SV %s" % tag):].split() if sv else []
    return d


def read_csv(fn):
    if not os.path.exists(fn):
        return None
    with open(fn, newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return {}
    return {h: [r[i] if i < len(r) else "" for r in rows[1:]] for i, h in enumerate(rows[0])}


def f32(x):
    return None if x is None else struct.unpack("f", struct.pack("f", x))[0]


def parse(c, ls):
    out = {"command": c["cmd"], "typed": c["line"], "setup": SETUPS.get(c["setup"], c["setup"]), "pre": c["pre"]}
    rc, shown, r, i = None, [], {"scalars": {}, "macros": {}, "matrices": {}}, 0
    run = False
    graphs, cur_plot, sers, order = {}, None, {}, []
    gnames, svg_rc = [], {}
    for l in ls:
        if l.startswith("##RUN"):
            run = True
        elif l.startswith("##RC "):
            rc, run = int(l[5:]), False
        elif run and not l.startswith("##"):
            if l.strip():
                shown.append(l.rstrip())
        elif l.startswith("##RS "):
            p = l.split()
            r["scalars"][p[1]] = {"hex": p[2], "value": hexnum(p[2])}
        elif l.startswith("##RM "):
            p = l[5:].split(" ", 1)
            r["macros"][p[0]] = p[1] if len(p) > 1 else ""
        elif l.startswith("##RX "):
            p = l.split()
            r["matrices"][p[1]] = {"rows": int(p[2]), "cols": int(p[3]), "hex": []}
        elif l.startswith("##RXE "):
            p = l.split()
            nm = p[1][2:-1]
            if nm in r["matrices"]:
                r["matrices"][nm]["hex"].append(p[4])
        elif l.startswith("##GRAPHS"):
            gnames = l[8:].split()
        elif l.startswith("##SVG "):
            p = l.split()
            svg_rc[p[1]] = int(p[2])
        elif l.startswith("##G "):
            p = [x.strip() for x in l[4:].split("|")]
            graphs[p[0]] = {"family": p[1], "n": int(p[2]) if p[2].lstrip("-").isdigit() else 0, "command": "",
                            "titles": {}, "axis_titles": {}, "plots": []}
            order.append(p[0])
        elif l.startswith("##GC "):
            p = l[5:].split(" ", 1)
            if p[0] in graphs:
                graphs[p[0]]["command"] = p[1] if len(p) > 1 else ""
        elif l.startswith(("##GT ", "##GA ")):
            p = l[5:].split(" ", 3)
            if p[0] in graphs:
                key = "titles" if l.startswith("##GT") else "axis_titles"
                graphs[p[0]][key].setdefault(p[1], []).append(p[3] if len(p) > 3 else "")
        elif l.startswith("##GP "):
            p = l[5:].split()
            m = dict(x.split("=", 1) for x in p[2:] if "=" in x)
            cur_plot = {"plot": int(p[1]), "type": m.get("type", ""),
                        "serset": int(m["serset"]) if m.get("serset", "").isdigit() else None,
                        "class": "", "vars": {}}
            if p[0] in graphs:
                graphs[p[0]]["plots"].append(cur_plot)
        elif l.startswith("##GPD"):
            i = 1
        elif l.startswith("##GPE"):
            i, cur_plot = 0, None
        elif i and cur_plot is not None and not l.startswith("##"):
            m = re.match(r"\s*(\w+)\s+\.\S+:\s*$", l)
            if m and not cur_plot["class"]:
                cur_plot["class"] = m.group(1)
            m = re.match(r"\s*double\s+\.(\w*var)\s*=\s*(\S+)", l)
            if m and m.group(2) != ".":
                cur_plot["vars"][m.group(1)] = int(float(m.group(2)))
        elif l.startswith("##SS "):
            p = l[5:].split(" ", 4)
            sers.setdefault(int(p[0]), {"variables": [], "n": None})["variables"].append(
                {"name": p[1], "type": p[2], "format": p[3], "label": p[4] if len(p) > 4 else ""})
        elif l.startswith("##SN "):
            p = l.split()
            sers.setdefault(int(p[1]), {"variables": [], "n": None})["n"] = int(p[2])
    out["rc"] = rc
    out["displayed"] = shown
    out["r"] = r
    out["graphs_made"] = gnames
    out["graphs"] = [dict(graphs[k], label=k) for k in order]
    sl = []
    for k in sorted(sers):
        tb = read_csv(os.path.join(WORK, "ser", "%s_%d.csv" % (c["id"], k)))
        sl.append({"serset": k, "n": sers[k]["n"], "variables": sers[k]["variables"], "hex": tb})
    out["sersets"] = sl
    b, a = state(ls, "before"), state(ls, "after")
    eb, ea = digest(ls, "before"), digest(ls, "after")
    ch = []
    if eb != ea:
        ch.append("e(): " + "; ".join(sorted(set(ea) ^ set(eb)))[:400])
    for k, what in (("sig", "the data"), ("N", "the number of rows"), ("sort", "the sort order"),
                    ("graphs", "the graphs in memory"), ("sersets", "the sersets in memory"),
                    ("scheme", "the scheme"), ("graphics", "the graphics setting")):
        if b.get(k) != a.get(k):
            ch.append("%s: %s -> %s" % (what, b.get(k), a.get(k)))
    if b.get("vars") != a.get("vars"):
        ch.append("variables added: " + " ".join(v for v in a.get("vars", []) if v not in b.get("vars", [])))
    out["side_effects"] = {"changed": ch, "e_cmd_before": next((x[6:] for x in eb if x.startswith("M cmd ")), ""),
                           "e_cmd_after": next((x[6:] for x in ea if x.startswith("M cmd ")), "")}
    out["texts"] = {}
    for g in gnames:
        fn = os.path.join(WORK, "svg", "%s__%s.svg" % (c["id"], g))
        if os.path.exists(fn):
            try:
                out["texts"][g] = svg_truth.svg_texts(fn)
            except Exception as ex:     # noqa: BLE001
                out["texts"][g] = "unread: %s" % ex
    chk = read_csv(os.path.join(WORK, "chk", c["id"] + ".csv"))
    if chk and sl and sl[0]["hex"]:
        s0 = sl[0]["hex"]
        rows = {}
        for cn, cv in chk.items():
            want = [f32(hexnum(v)) for v in cv]
            hit = None
            for sn, sv in s0.items():
                got = [hexnum(v) for v in sv]
                if len(got) == len(want):
                    if all(g == w or (g is not None and w is not None and abs(g - w) <= 1e-6 * max(1, abs(w)))
                           for g, w in zip(got, want)):
                        hit = {"serset_variable": sn, "same_order": True}
                        break
                    if sorted(x for x in got if x is not None) == sorted(x for x in want if x is not None):
                        hit = {"serset_variable": sn, "same_order": False}
            rows[cn] = hit or {"serset_variable": None, "rows_checked": len(want), "serset_rows": sl[0]["n"]}
        out["row_check"] = rows
    return out


SETUPS = {k: "; ".join(v) for k, v in spec["setup"].items()}

parsed = {}
for part in "SMR":
    sec = sections(os.path.join(WORK, "model_probes_%s.log" % part))
    for c in spec["cases"]:
        if c["part"] == part and c["id"] in sec:
            parsed[c["id"]] = parse(c, sec[c["id"]])

if ONLY in ("", "S", "P") and any(c["part"] == "S" and c["id"] in parsed for c in spec["cases"]):
    a, b = {}, {}
    for c in spec["cases"]:
        if c["part"] != "S" or c["id"] not in parsed:
            continue
        p = parsed[c["id"]]
        a[c["id"]] = {k: p[k] for k in ("command", "typed", "setup", "pre", "rc", "sersets", "graphs_made",
                                        "side_effects")}
        a[c["id"]]["layers"] = [{"graph": g["label"], "family": g["family"], "plots": g["plots"]}
                                for g in p["graphs"]]
        a[c["id"]]["r_names"] = {k: sorted(v) for k, v in p["r"].items()}
        if "row_check" in p:
            a[c["id"]]["row_check"] = p["row_check"]
        b[c["id"]] = {"command": p["command"], "typed": p["typed"], "rc": p["rc"],
                      "graphs": [{"graph": g["label"], "family": g["family"], "command": g["command"],
                                  "titles": g["titles"], "axis_titles": g["axis_titles"]} for g in p["graphs"]],
                      "texts": {g: ([t.get("text", "") for t in ts] if isinstance(ts, list) else ts)
                                for g, ts in p["texts"].items()},
                      "displayed": p["displayed"]}
    dump("model_sersets_truth.json", {"_meta": dict(META, note=(
        "each command run with nodraw name(mxg); sersets: every serset in memory after the run, values as "
        "Stata's %21x text in the serset's row order; layers: per graph object, each plot's type, serset id "
        "and the 1-based indexes of its variables in that serset; side_effects.changed: what differed between "
        "the state before the command and the state after the graph was dropped; row_check: a predicted "
        "variable of the estimation sample set against serset 0 (float precision)")), "cases": a})
    dump("model_traced_calls_truth.json", {"_meta": dict(META, note=(
        "command: the graph object's own record of the twoway line that built it (temporary names as Stata "
        "made them); titles and axis_titles: the object's text arrays; texts: the text runs of the exported SVG, in file order "
        "(scripts/svg_truth.py); displayed: the lines the command printed")), "cases": b})

if ONLY in ("", "M", "P") and any(c["part"] == "M" and c["id"] in parsed for c in spec["cases"]):
    rows = {}
    for c in spec["cases"]:
        if c["part"] != "M" or c["id"] not in parsed:
            continue
        p = parsed[c["id"]]
        rows[c["id"]] = {"model": p["setup"], "margins": c["margins"], "option": c["option"], "rc": p["rc"],
                         "first_line": p["displayed"][0] if p["displayed"] and p["rc"] else "",
                         "graphs_made": p["graphs_made"],
                         "graphs": [{"graph": g["label"], "family": g["family"], "n": g["n"],
                                     "command": g["command"], "titles": g["titles"],
                                     "axis_titles": g["axis_titles"],
                                     "plots": [{"type": q["type"], "serset": q["serset"], "vars": q["vars"]}
                                               for q in g["plots"]]} for g in p["graphs"]],
                         "sersets": p["sersets"],
                         "texts": {g: ([t.get("text", "") for t in ts] if isinstance(ts, list) else ts)
                                   for g, ts in p["texts"].items()},
                         "marg_dims": p["r"]["macros"].get("marg_dims", "")}
    dump("marginsplot_rules_truth.json", {"_meta": dict(META, note=(
        "one row per margins call and marginsplot option; graphs: the object(s) Stata built (a by() graph "
        "holds its panels as graphs <name>.<i>); texts: every text run of the exported SVG, in file order")),
        "cases": rows})

if ONLY in ("", "R", "P") and any(c["part"] == "R" and c["id"] in parsed for c in spec["cases"]):
    rows = {}
    for c in spec["cases"]:
        if c["part"] == "R" and c["id"] in parsed:
            p = parsed[c["id"]]
            rows[c["id"]] = {k: p[k] for k in ("command", "typed", "setup", "rc", "displayed", "r", "sersets")}
            rows[c["id"]]["layers"] = [{"graph": g["label"], "plots": g["plots"], "command": g["command"],
                                        "titles": g["titles"]} for g in p["graphs"]]
            rows[c["id"]]["texts"] = {g: ([t.get("text", "") for t in ts] if isinstance(ts, list) else ts)
                                      for g, ts in p["texts"].items()}
    dump("cmd_roc_truth.json", {"_meta": dict(META, note=(
        "roctab and roccomp: r() with every scalar and matrix element as %21x text, the lines displayed, "
        "and the plotted values (sersets)")), "cases": rows})

if ONLY in ("", "E", "P") and os.path.exists(os.path.join(WORK, "model_probes_E.log")):
    sec = sections(os.path.join(WORK, "model_probes_E.log"))
    rows = []
    for p in spec["E"]:
        ls = sec.get(p["id"])
        if ls is None:
            continue
        rc, graphs, sersets, shown, run = None, None, None, [], False
        for l in ls:
            if l.startswith("##RUN"):
                run = True
            elif l.startswith("##RC "):
                rc, run = int(l[5:]), False
            elif l.startswith("##GRAPHS "):
                graphs = int(l.split()[1])
            elif l.startswith("##SERSETS "):
                sersets = int(l.split()[1])
            elif run and l.strip() and not l.startswith("##"):
                shown.append(l.strip())
        rows.append({"kind": p["kind"], "setup": SETUPS.get(p["setup"], p["setup"]) +
                     "".join("; " + x for x in p["extra"]), "typed": p["line"], "rc": rc, "graphs": graphs,
                     "sersets": sersets, "first_line": shown[0] if shown else "",
                     "last_line": shown[-1] if shown else ""})
    dump("model_errors_truth.json", {"_meta": dict(META, note=(
        "graphs and sersets: how many are in memory after the line; first_line and last_line: of what the "
        "command printed")),
        "errors": [r for r in rows if r["kind"] != "by"], "by": [r for r in rows if r["kind"] == "by"]})
end
