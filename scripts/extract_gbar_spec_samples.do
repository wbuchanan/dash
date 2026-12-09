*! extract_gbar_spec_samples.do
*! Write, WITH DASH IN STATA, the graph each sample command of graph bar and
*! graph hbar stores, and the data it reads (WP-52, section 52-06), so that
*! a saved-page test draws what the command wrote and types no spec by hand.
*!   -> test/fixtures/gbar_spec_samples.json
*! With the environment variable GS_SET=dot, the same for graph dot (WP-52,
*! section 52-07): every probe of test/fixtures/gdot_truth.json that Stata
*! drew, under the probe's id
*!   -> test/fixtures/gdot_spec_samples.json
*! With GS_SET=box, the same for graph box and graph hbox (WP-53, section
*! 53-04): the probes of test/fixtures/box_geometry_truth.json (under
*! stcolor) and the option looks measured beside them
*!   -> test/fixtures/gbox_spec_samples.json
*! With GS_SET=pie, the same for graph pie (WP-53, section 53-05): the
*! probes of test/fixtures/pie_geometry_truth.json (under stcolor) and of
*! pie_rules_truth.json that Stata drew, under the probe's id, with the
*! rules probes' variables (scripts/extract_pie_rules_truth.do)
*!   -> test/fixtures/gpie_spec_samples.json
*!
*! Keys of the fixture:
*!   data      auto's columns the samples read, in row order (a missing
*!             value is null), with headroom5, trunk5 and neg as the truth
*!             scripts make them
*!   labels    the value labels of those columns
*!   samples   <id>: {"stata": Stata's command, "dash": dash's twin,
*!             "graph": the stored graph (plots, graph_options, if_expr,
*!             in_expr)}.  b1..b10 and h1..h5 are the commands of
*!             graph_family_geometry_truth.json under the same ids; st1 is
*!             the stacked graph of gbar_stats_truth.json, stack; o_* are
*!             the option probes of gbar_option_geometry_truth.json; the
*!             others are named for what they add.
*!
*! Run from a scratch directory through the slot:
*!   printf 'global dash_nobrowser 1\nadopath ++ "<repo>"\ndo "<repo>/scripts/extract_gbar_spec_samples.do"\n' > <dir>/run_gs.do
*!   sh <repo>/scripts/stata_slot.sh <dir> <dir>/run_gs.do
*! No persistent setting is changed.

version 19
clear all
set more off
set linesize 255
global dash_nobrowser 1
* More samples than one dashboard's default holds.
global dash_max_graphs 400

capture findfile dash.ado
if _rc {
    display as error "extract_gbar_spec_samples.do: put the repository on the ado-path"
    exit 601
}
mata: st_global("GS_REPO", pathgetparent(st_global("r(fn)")))
if inlist(substr("$GS_REPO", -1, 1), "/") global GS_REPO = substr("$GS_REPO", 1, strlen("$GS_REPO") - 1)
capture confirm file "$GS_REPO/test/run_all_cscripts.do"
if _rc {
    display as error "extract_gbar_spec_samples.do: $GS_REPO is not a dash tree"
    exit 601
}
global GS_WORK `"`c(pwd)'"'
global GS_SET : environment GS_SET
global GS_WHEN = c(current_date) + " " + c(current_time)
global GS_BORN = c(born_date)
global GS_VER  = c(stata_version)
quietly shell git -C "$GS_REPO" rev-parse HEAD > "$GS_WORK/gs_head.txt"

quietly run "$GS_REPO/dash_parse.mata"
quietly run "$GS_REPO/dash_graph.mata"
quietly run "$GS_REPO/dash.ado"

sysuse auto, clear
generate byte headroom5 = headroom > 3
generate byte trunk5 = trunk > 15
generate double neg = -weight
if "$GS_SET" == "pie" | "$GS_SET" == "matrix" {
    generate double pm = price
    replace pm = . in 1/5
    generate double mm = mpg
    replace mm = . in 6/10
    generate byte fwv = ceil(trunk / 5)
    generate double ord = 6 - rep78
    generate double zz = 0
    generate double np = cond(_n < 4, -price, price)
}
capture dash clear

* gs_one <id> <the command after graph>: stored under the name <id>.  The
* command is run as dash runs a routed word, so the script does not depend
* on which words are switched on.
global GS_IDS ""
capture program drop gs_one
program define gs_one
    version 19
    gettoken id 0 : 0
    gettoken fam 0 : 0, parse(" ,")
    local key = cond("`fam'" == "hbar", "ghbar", cond("`fam'" == "dot", "gdot", cond("`fam'" == "pie", "gpie", "gbar")))
    if inlist("`fam'", "box", "hbox", "matrix") local key g`fam'
    mata: st_local("rest", strtrim(st_local("0")))
    mata: st_local("has", strofreal(strpos(st_local("rest"), ",") > 0))
    local sep = cond(`has', " ", ", ")
    _dash_family _dash_graph `key' `macval(rest)'`sep'name(`id', replace)
    global GS_IDS "$GS_IDS `id'"
    mata: st_global("GS_stata_`id'", "graph " + st_local("fam") + " " + st_local("rest"))
    mata: st_global("GS_dash_`id'", (st_local("fam") == "hbar" ? "dash hbar " : (st_local("fam") == "pie" | st_local("fam") == "box" | st_local("fam") == "hbox" | st_local("fam") == "matrix" ? "dash " + st_local("fam") + " " : "dash graph " + st_local("fam") + " ")) + st_local("rest"))
end

* graph pie's samples: the probes Stata drew, each run as it was typed.  A
* command dash refuses, or draws nothing for, is named in the log and
* left out.
if "$GS_SET" == "pie" {
python:
import json, os
from sfi import Macro
fx = os.path.join(Macro.getGlobal("GS_REPO"), "test", "fixtures")
rows = {}
geo = json.load(open(os.path.join(fx, "pie_geometry_truth.json"),
                     encoding="utf-8"))["probes"]
for pid, row in geo.items():
    if pid.endswith("-stcolor") and row["cmd"].startswith("graph pie"):
        rows[pid[:-len("-stcolor")]] = row["cmd"]
rules = json.load(open(os.path.join(fx, "pie_rules_truth.json"),
                       encoding="utf-8"))["probes"]
for pid, row in rules.items():
    if row["rc"] == 0:
        rows["r_" + pid] = row["cmd"]
# The option looks measured beside them (WP-53, section 53-06).
rows.update([
    ("o_explode2", "graph pie, over(rep78) pie(1, explode) pie(3, explode(10))"),
    ("o_all", "graph pie, over(rep78) pie(_all, explode(5))"),
    ("o_opacity", "graph pie, over(rep78) pie(3, color(red%50))"),
    ("o_mul", "graph pie, over(rep78) intensity(*.5)"),
    ("o_pcycle", "graph pie, over(rep78) pcycle(2)"),
    ("o_line0", "graph pie, over(rep78) line(lwidth(thick))"),
    ("o_center", "graph pie, over(rep78) line(lcolor(red) lwidth(thick) lalign(center))"),
    ("o_outside", "graph pie, over(rep78) plabel(_all name, position(outside))"),
    ("o_fmt", "graph pie price, over(rep78) plabel(_all sum, format(%9.0fc))"),
    ("o_two", "graph pie, over(rep78) plabel(_all percent) plabel(3 \"a\" \"b\", gap(15))"),
    ("o_vert", "graph pie, over(rep78) plabel(_all name, orientation(vertical) color(red))"),
    ("o_box", "graph pie, over(rep78) plabel(3 \"ab\", box fcolor(red))"),
    ("o_ptext3", "graph pie, over(rep78) ptext(0 20 \"aa\" 90 40 \"bb\" \"cc\", color(red) size(huge) tstyle(heading))"),
    ("o_exlab", "graph pie, over(rep78) pie(2, explode) plabel(_all name)"),
    ("o_bylab", "graph pie, over(rep78) by(foreign) plabel(_all percent)"),
])
with open(os.path.join(Macro.getGlobal("GS_WORK"), "gs_pie.do"), "w",
          encoding="utf-8") as fh:
    for pid, cmd in rows.items():
        fh.write("global dash_json_%s\n" % pid)
        fh.write("capture noisily gs_one %s %s\n" % (pid, cmd[6:]))
        fh.write('if _rc display "GS REFUSED %s " _rc\n' % pid)
end
do "$GS_WORK/gs_pie.do"
}

* graph box's and graph hbox's samples (WP-53, section 53-04): the probes
* Stata drew (box_geometry_truth.json, under stcolor), each run as it was
* typed, and the option looks measured beside them.
if "$GS_SET" == "box" {
python:
import json, os
from sfi import Macro
fx = os.path.join(Macro.getGlobal("GS_REPO"), "test", "fixtures")
geo = json.load(open(os.path.join(fx, "box_geometry_truth.json"),
                     encoding="utf-8"))["probes"]
rows = {pid[:-len("-stcolor")]: row["cmd"] for pid, row in geo.items()
        if pid.endswith("-stcolor")}
rows.update({
    "x_total2": "graph box price, over(rep78, total) over(foreign)",
    "x_cwlines": "graph box price, over(rep78) cwhiskers "
                 "lines(lcolor(red) lwidth(thick))",
    "x_lines": "graph box price, over(rep78) lines(lcolor(red))",
    "x_cline": "graph hbox price, over(rep78) medtype(cline) "
               "medline(lcolor(red))",
    "x_medline": "graph box price, over(rep78) medline(lcolor(red))",
    "x_medmarker": "graph box price, over(rep78) medtype(marker) "
                   "medmarker(msymbol(D) mcolor(green))",
    "x_box": "graph box price mpg, over(foreign) box(1, color(green)) "
             "box(2, lpattern(dash))",
    "x_aw": "graph box price [aw=weight], over(rep78)",
    "x_asc": "graph box price mpg, ascategory",
    "x_neg": "graph box neg",
    "x_mpg": "graph hbox mpg",
    "x_yvtotal": "graph box price mpg, over(foreign) yvaroptions(total)",
    "x_yvtotal_cw": "graph box price mpg rep78, yvaroptions(total) cw"})
with open(os.path.join(Macro.getGlobal("GS_WORK"), "gs_box.do"), "w",
          encoding="utf-8") as fh:
    for pid, cmd in rows.items():
        fh.write("global dash_json_%s\n" % pid)
        fh.write("capture noisily gs_one %s %s\n" % (pid, cmd[6:]))
        fh.write('if _rc display "GS REFUSED %s " _rc\n' % pid)
end
do "$GS_WORK/gs_box.do"
}

* graph dot's samples: the probes Stata drew, each run as it was typed.  A
* command dash refuses is named in the log and left out.
if "$GS_SET" == "dot" {
python:
import json, os
from sfi import Macro
truth = json.load(open(os.path.join(Macro.getGlobal("GS_REPO"), "test",
                                    "fixtures", "gdot_truth.json"),
                       encoding="utf-8"))["probes"]
with open(os.path.join(Macro.getGlobal("GS_WORK"), "gs_dot.do"), "w",
          encoding="utf-8") as fh:
    for pid, row in truth.items():
        if row.get("rc") != 0 or not row["cmd"].startswith("graph dot "):
            continue
        fh.write("capture noisily gs_one %s %s\n" % (pid, row["cmd"][6:]))
        fh.write('if _rc display "GS REFUSED %s " _rc\n' % pid)
end
do "$GS_WORK/gs_dot.do"
}
* graph matrix's samples (WP-53, section 53-07): the probes Stata drew
* (matrix_layout_truth.json, under stcolor), each run as it was typed.
if "$GS_SET" == "matrix" {
foreach id in m2 m3 m4 m6 m8 m12 m2_half m3_half m6_half m3_aw m3_mis m3_msym m3_mlab m3_noobs m3_title m3_by m3_by_total m3_diag m3_diagopt m3_iscale m3_iscalem m3_jitter m3_maxes m3_maxgrid m3_scale {
    mata: st_local("cmd", "")
    python: from sfi import Macro; import json, os; Macro.setLocal("cmd", json.load(open(os.path.join(Macro.getGlobal("GS_REPO"), "test", "fixtures", "matrix_layout_truth.json"), encoding="utf-8"))["probes"][Macro.getLocal("id") + "-stcolor"]["cmd"][6:])
    capture noisily gs_one `id' `macval(cmd)'
    if _rc display "GS REFUSED `id' " _rc
}
* The options' looks measured beside the probes (WP-53, section 53-08).
gs_one o_diag matrix price mpg weight, diagonal("Cost" . "Mass", fcolor(yellow) color(red)) diagopts(lcolor(red) bmargin(large) orientation(vertical))
gs_one o_axes matrix price mpg weight, maxes(ylabel(#5, angle(45) labcolor(red)) xlabel(, grid glcolor(red) format(%9.1f)) ymtick(##5) xtick(#10))
gs_one o_first matrix price mpg weight, ylabel(0 20000 "top") xlabel(minmax) ymlabel(##2) yvarlabel("a" "b") tline(5000) xscale(off)
gs_one o_off matrix price mpg weight, maxes(xscale(off) ylabel(none))
gs_one o_bms matrix price mpg weight, bmsymbol(X)
gs_one o_jit matrix price mpg weight, jitter(20) jitterseed(7) half
gs_one o_mix matrix price mpg weight, scale(1.5) iscale(*.5) title("t")
}
if "$GS_SET" != "dot" & "$GS_SET" != "pie" & "$GS_SET" != "box" & "$GS_SET" != "matrix" {
gs_one b1  bar price
gs_one b2  bar price, over(rep78)
gs_one b3  bar price, over(foreign) over(rep78)
gs_one b4  bar price mpg, over(rep78)
gs_one b5  bar price, over(foreign) over(rep78) asyvars
gs_one b6  bar price weight, over(rep78) stack
gs_one b7  bar (sum) price weight, over(rep78) stack percentages
gs_one b8  bar price, over(foreign) over(rep78) over(headroom5)
gs_one b9  bar price, over(rep78) blabel(bar)
gs_one b10 bar, over(rep78)
gs_one h1  hbar price
gs_one h2  hbar price, over(rep78)
gs_one h3  hbar price, over(foreign) over(rep78)
gs_one h4  hbar price mpg, over(rep78)
gs_one h5  hbar price, over(foreign) over(rep78) asyvars
gs_one st1 bar price neg, over(foreign) stack
gs_one ex0 bar price, over(rep78) exclude0
gs_one yv2 bar (mean) price weight, over(foreign)
gs_one ov2 bar price, over(rep78) over(foreign)
gs_one hb2 hbar (median) price, over(rep78) over(foreign)
* WP-52 GB-2: the option probes of gbar_option_geometry_truth.json, under
* the same ids (scripts/extract_graph_family_truth.do, part P).
gs_one o_addmax bar price, over(rep78, catlabeladdmax) over(foreign)
gs_one o_asec bar price mpg, over(foreign) assecondcategory
gs_one o_ax2line bar price, over(rep78) over(foreign, axis(line lcolor(red)))
gs_one o_ax2off bar price, over(rep78) over(foreign, axis(off))
gs_one o_axalt bar price, over(rep78, axis(alternate)) over(foreign)
gs_one o_axext bar price, over(rep78, axis(extend)) over(foreign)
gs_one o_axfill bar price, over(rep78, axis(fill)) over(foreign)
gs_one o_axlook bar price, over(rep78, axis(lcolor(red) lwidth(thick) lpattern(dash))) over(foreign)
gs_one o_axlsty bar price, over(rep78, axis(lstyle(grid))) over(foreign)
gs_one o_axnoext bar price, over(rep78, axis(noextend)) over(foreign)
gs_one o_axnoline bar price, over(rep78, axis(noline)) over(foreign)
gs_one o_axoff bar price, over(rep78, axis(off)) over(foreign)
gs_one o_axouter bar price, over(rep78, axis(outergap(5))) over(foreign)
gs_one o_axrev bar price, over(rep78, axis(reverse)) over(foreign)
gs_one o_axtgap bar price, over(rep78, axis(titlegap(5))) over(foreign)
gs_one o_barbc bar price mpg, over(foreign) bar(1, bcolor(red))
gs_one o_barblp bar price mpg, over(foreign) bar(1, lwidth(thick) lcolor(black) blpattern(dash))
gs_one o_barblw bar price mpg, over(foreign) bar(1, blwidth(thick) lcolor(black))
gs_one o_barc bar price mpg, over(foreign) bar(1, color(red))
gs_one o_barfc bar price mpg, over(foreign) bar(2, fcolor(green) lcolor(black))
gs_one o_barfi bar price mpg, over(foreign) bar(1, bfintensity(50))
gs_one o_bargap bar price mpg, over(foreign) bargap(20)
gs_one o_bargapn bar price mpg, over(foreign) bargap(-30)
gs_one o_barlal bar price mpg, over(foreign) bar(1, lwidth(vvthick) lcolor(red) lalign(outside))
gs_one o_barlp bar price mpg, over(foreign) bar(1, lwidth(thick) lcolor(black) lpattern(dash))
gs_one o_barlsty bar price mpg, over(foreign) bar(1, lstyle(grid))
gs_one o_barlw bar price mpg, over(foreign) bar(1, lwidth(thick) lcolor(black))
gs_one o_bartwo bar price mpg, over(foreign) bar(1, color(red)) bar(2, color(green))
gs_one o_base bar price, over(rep78) over(foreign)
gs_one o_blang bar price, over(rep78) over(foreign) blabel(bar, angle(45))
gs_one o_blbar bar price, over(rep78) over(foreign) blabel(bar)
gs_one o_blbox bar price, over(rep78) over(foreign) blabel(bar, box)
gs_one o_blboxc bar price, over(rep78) over(foreign) blabel(bar, box bcolor(red))
gs_one o_blboxf bar price, over(rep78) over(foreign) blabel(bar, box fcolor(yellow) lcolor(red) lwidth(thick))
gs_one o_blboxm bar price, over(rep78) over(foreign) blabel(bar, box margin(medium))
gs_one o_blboxp bar price, over(rep78) over(foreign) blabel(bar, box lcolor(red) lwidth(thick) lpattern(dash))
gs_one o_blboxs bar price, over(rep78) over(foreign) blabel(bar, box lstyle(grid))
gs_one o_blboxw bar price, over(rep78) over(foreign) blabel(bar, box blwidth(thick) blpattern(dash))
gs_one o_blcolor bar price, over(rep78) over(foreign) blabel(bar, color(red))
gs_one o_blfmt bar price, over(rep78) over(foreign) blabel(bar, format(%9.1f))
gs_one o_blgap bar price, over(rep78) over(foreign) blabel(bar, gap(3))
gs_one o_blgroup bar price mpg, over(foreign) blabel(group)
gs_one o_bllinegap bar price, over(rep78) over(foreign) blabel(bar, linegap(20))
gs_one o_blname bar price mpg, over(foreign) blabel(name)
gs_one o_blpbase bar price, over(rep78) over(foreign) blabel(bar, position(base))
gs_one o_blpcen bar price, over(rep78) over(foreign) blabel(bar, position(center))
gs_one o_blpin bar price, over(rep78) over(foreign) blabel(bar, position(inside))
gs_one o_blsize bar price, over(rep78) over(foreign) blabel(bar, size(large))
gs_one o_blstack bar price mpg, over(foreign) stack blabel(bar)
gs_one o_bltotal bar price mpg, over(foreign) stack blabel(total)
gs_one o_bltsty bar price, over(rep78) over(foreign) blabel(bar, tstyle(heading))
gs_one o_catfmt bar price, over(rep78, catlabelformat(%9.1f)) over(foreign)
gs_one o_catlist bar price, over(rep78, catlabellist(1 3)) over(foreign)
gs_one o_cibase bar (meanci) price, over(rep78)
gs_one o_ciboth bar (meanci) price, over(rep78) blabel(bar, cilower ciupper)
gs_one o_cilev bar (meanci) price, over(rep78) cilevel(50)
gs_one o_ciline bar (meanci) price, over(rep78) ciline(lcolor(red) lwidth(thick) lpattern(dash))
gs_one o_cilow bar (meanci) price, over(rep78) blabel(bar, cilower)
gs_one o_cilsty bar (meanci) price, over(rep78) ciline(lstyle(grid))
gs_one o_ciup bar (meanci) price, over(rep78) blabel(bar, ciupper)
gs_one o_groupyv bar price mpg, over(foreign) groupyvars
gs_one o_groupyvs bar price mpg, over(foreign) groupyvars showyvars
gs_one o_haxalt hbar price, over(rep78, axis(alternate)) over(foreign)
gs_one o_haxnoext hbar price, over(rep78, axis(noextend)) over(foreign)
gs_one o_hbase hbar price, over(rep78) over(foreign)
gs_one o_hbl hbar price, over(rep78) over(foreign) blabel(bar)
gs_one o_hblpbase hbar price, over(rep78) over(foreign) blabel(bar, position(base))
gs_one o_hblpin hbar price, over(rep78) over(foreign) blabel(bar, position(inside))
gs_one o_hticks hbar price, over(rep78, label(ticks)) over(foreign)
gs_one o_hxalt hbar price, over(rep78) over(foreign) xalternate
gs_one o_hyalt hbar price, over(rep78) over(foreign) yalternate
gs_one o_hyrev hbar price, over(rep78) over(foreign) yreverse
gs_one o_inten bar price, over(rep78) over(foreign) intensity(50)
gs_one o_intenm bar price, over(rep78) over(foreign) intensity(*.5)
gs_one o_ladd bar price, over(rep78, label(add)) over(foreign)
gs_one o_lfmt bar price, over(rep78, label(format(%9.1f))) over(foreign)
gs_one o_linten bar price, over(rep78) over(foreign) lintensity(50)
gs_one o_nolab bar price mpg, over(foreign) nolabel
gs_one o_oalt bar price, over(rep78, label(alternate)) over(foreign)
gs_one o_oang bar price, over(rep78, label(angle(45))) over(foreign)
gs_one o_ocol bar price, over(rep78, label(labcolor(red))) over(foreign)
gs_one o_ogap bar price, over(rep78, label(labgap(3))) over(foreign)
gs_one o_olabsty bar price, over(rep78, label(labstyle(heading))) over(foreign)
* by(): a panel for each group, and one more under total.
gs_one by2 bar price, over(rep78) by(foreign)
gs_one by3 bar price, over(rep78) by(foreign, total)
gs_one o_blpls bar price, over(rep78) over(foreign) blabel(bar, placement(s))
gs_one o_blple bar price, over(rep78) over(foreign) blabel(bar, placement(e))
gs_one o_blplsw bar price, over(rep78) over(foreign) blabel(bar, placement(sw))
gs_one o_blplin bar price, over(rep78) over(foreign) blabel(bar, position(inside) placement(n))
gs_one o_blplcn bar price, over(rep78) over(foreign) blabel(bar, position(center) placement(n))
gs_one o_blh bar price, over(rep78) over(foreign) blabel(bar, height(10))
gs_one o_blht bar price, over(rep78) over(foreign) blabel(bar, height(10) alignment(top))
gs_one o_blwl bar price, over(rep78) over(foreign) blabel(bar, width(8) justification(left))
gs_one o_blwr bar price, over(rep78) over(foreign) blabel(bar, width(8) justification(right))
gs_one o_blbxw bar price, over(rep78) over(foreign) blabel(bar, box width(8))
gs_one o_blbxh bar price, over(rep78) over(foreign) blabel(bar, box height(10))
gs_one o_blbxwh bar price, over(rep78) over(foreign) blabel(bar, box width(8) height(10) placement(e) justification(left) alignment(top))
gs_one o_hblpln hbar price, over(rep78) over(foreign) blabel(bar, placement(n))
gs_one o_hblbxw hbar price, over(rep78) over(foreign) blabel(bar, box width(8) height(5))
gs_one o_lgrid bar price, over(rep78, label(grid)) over(foreign)
gs_one o_lgridc bar price, over(rep78, label(grid glcolor(red))) over(foreign)
gs_one o_lgridw bar price, over(rep78, label(grid glwidth(thick) glpattern(solid))) over(foreign)
gs_one o_lgrids bar price, over(rep78, label(grid glstyle(minor))) over(foreign)
gs_one o_lgrid2 bar price, over(rep78) over(foreign, label(grid))
gs_one o_hlgrid hbar price, over(rep78, label(grid)) over(foreign)
gs_one o_axsty bar price, over(rep78, axis(style(horizontal_nogrid))) over(foreign)
gs_one o_axstyd bar price, over(rep78, axis(style(horizontal_default))) over(foreign)
gs_one o_axstynl bar price, over(rep78, axis(style(horizontal_noline))) over(foreign)
gs_one o_ax2sty bar price, over(rep78) over(foreign, axis(style(horizontal_default)))
gs_one o_haxsty hbar price, over(rep78, axis(style(horizontal_default))) over(foreign)
gs_one o_axrng bar price, over(rep78, axis(range(0 200))) over(foreign)
gs_one o_axrngm bar price, over(rep78, axis(range(-100 100))) over(foreign)
gs_one o_haxrng hbar price, over(rep78, axis(range(0 200))) over(foreign)
gs_one o_blplx bar price, over(rep78) over(foreign) blabel(bar, placement(zzz))
gs_one o_blbm bar price, over(rep78) over(foreign) blabel(bar, bmargin(large))
gs_one o_blbex bar price, over(rep78) over(foreign) blabel(bar, bexpand)
gs_one o_blnob bar price, over(rep78) over(foreign) blabel(bar, nobexpand)
gs_one o_blw bar price, over(rep78) over(foreign) blabel(bar, width(8))
gs_one o_lnogrid bar price, over(rep78, label(nogrid)) over(foreign)
gs_one o_lglc bar price, over(rep78, label(glcolor(red))) over(foreign)
gs_one o_lvallab bar price, over(rep78, label(valuelabel)) over(foreign)
gs_one o_lcustom bar price, over(rep78, label(custom)) over(foreign)
gs_one o_lnoresc bar price, over(rep78, label(norescale)) over(foreign)
gs_one o_lgridng bar price, over(rep78, label(grid nogrid)) over(foreign)
gs_one o_lgmin bar price, over(rep78, label(grid gmin gmax)) over(foreign)
gs_one o_lgext bar price, over(rep78, label(grid gextend)) over(foreign)
gs_one o_axstyx bar price, over(rep78, axis(style(horizontal_default)) label(noticks glcolor(red) labcolor(red) tlcolor(red))) over(foreign)
gs_one o_axstynt bar price, over(rep78, axis(style(horizontal_notick))) over(foreign)
gs_one o_axrng0 bar price, over(rep78, axis(range(20 50))) over(foreign)
gs_one o_onolab bar price, over(foreign, nolabel)
gs_one o_onolabel bar price, over(rep78, label(nolabels)) over(foreign)
gs_one o_osize bar price, over(rep78, label(labsize(large))) over(foreign)
gs_one o_otcross bar price, over(rep78, label(ticks tposition(crossing))) over(foreign)
gs_one o_oticks bar price, over(rep78, label(ticks)) over(foreign)
gs_one o_otin bar price, over(rep78, label(ticks tposition(inside))) over(foreign)
gs_one o_otlook bar price, over(rep78, label(ticks tlcolor(red) tlwidth(thick) tlength(5))) over(foreign)
gs_one o_otlsty bar price, over(rep78, label(ticks tlstyle(grid))) over(foreign)
gs_one o_otsty bar price, over(rep78, label(tstyle(minor))) over(foreign)
gs_one o_outergap bar price, over(rep78) over(foreign) outergap(50)
gs_one o_outergapm bar price, over(rep78) over(foreign) outergap(*2)
gs_one o_pcyc bar price, over(rep78) asyvars pcycle(2)
gs_one o_showyv bar price mpg, over(foreign) showyvars
gs_one o_showyv1 bar price, over(rep78) over(foreign) showyvars
gs_one o_showyvh hbar price mpg, over(foreign) showyvars
gs_one o_total bar price, over(rep78, total) over(foreign)
gs_one o_xalt bar price, over(rep78) over(foreign) xalternate
gs_one o_yalt bar price, over(rep78) over(foreign) yalternate
gs_one o_ybase bar price mpg, over(foreign)
gs_one o_yrev bar price, over(rep78) over(foreign) yreverse
gs_one o_yvaxis bar price mpg, over(foreign) showyvars yvaroptions(axis(lcolor(red)))
gs_one o_yvdesc bar price mpg, over(foreign) yvaroptions(descending)
gs_one o_yvgap bar price mpg, over(foreign) yvaroptions(gap(50))
gs_one o_yvlabel bar price mpg, over(foreign) showyvars yvaroptions(label(angle(45) labcolor(red)))
gs_one o_yvrelab bar price mpg, over(foreign) showyvars yvaroptions(relabel(1 "P" 2 "M"))
gs_one o_yvrev bar price mpg, over(foreign) yvaroptions(reverse)
gs_one o_yvsort bar price mpg, over(foreign) yvaroptions(sort(1))
gs_one o_yvtotal bar price mpg, over(foreign) yvaroptions(total)
}

python:
import json, os
from sfi import Data, Macro, ValueLabel
WORK = Macro.getGlobal("GS_WORK")
REPO = Macro.getGlobal("GS_REPO")
DOT = Macro.getGlobal("GS_SET") == "dot"
cols = ["price", "mpg", "weight", "rep78", "foreign", "headroom5", "trunk5",
        "neg"]
if DOT:
    cols += ["trunk", "turn", "headroom", "gear_ratio", "length",
             "displacement"]
PIE = Macro.getGlobal("GS_SET") == "pie"
if PIE:
    cols += ["trunk", "make", "pm", "mm", "fwv", "ord", "zz", "np"]
MATRIX = Macro.getGlobal("GS_SET") == "matrix"
if MATRIX:
    cols += ["trunk", "turn", "headroom", "gear_ratio", "length",
             "displacement", "make", "pm", "mm"]
data = {}
for c in cols:
    vals = Data.get(c)
    data[c] = [None if Data.isVarTypeStr(c) is False and v > 8.9e307 else v
               for v in vals]
labels = {}
for c in cols:
    name = ValueLabel.getVarValueLabel(c)
    if name:
        labels[c] = {str(k): v for k, v in
                     ValueLabel.getValueLabels(name).items()}
samples = {}
for i in Macro.getGlobal("GS_IDS").split():
    if not Macro.getGlobal("dash_json_" + i):
        # Nothing was drawn (Stata's own answer, return code 0).
        print("GS NOTHING DRAWN", i)
        continue
    samples[i] = {"stata": Macro.getGlobal("GS_stata_" + i),
                  "dash": Macro.getGlobal("GS_dash_" + i),
                  "graph": json.loads(Macro.getGlobal("dash_json_" + i))}
out = {
    "_meta": {
        "stata_version": Macro.getGlobal("GS_VER"),
        "born_date": Macro.getGlobal("GS_BORN"),
        "dash_commit": open(os.path.join(WORK, "gs_head.txt")).read().strip(),
        "extracted": Macro.getGlobal("GS_WHEN"),
        "source": "scripts/extract_gbar_spec_samples.do",
        "dataset": "sysuse auto, clear; headroom5 = headroom > 3; "
                   "trunk5 = trunk > 15; neg = -weight",
    },
    "data": data, "labels": labels, "samples": samples,
}
if MATRIX:
    # A matrix names no format or label in its plot: the variables' own.
    out["formats"] = {c: Data.getVarFormat(c) for c in cols}
    out["varlabels"] = {c: Data.getVarLabel(c) for c in cols
                        if Data.getVarLabel(c)}
path = os.path.join(REPO, "test", "fixtures",
                    "gdot_spec_samples.json" if DOT else
                    "gpie_spec_samples.json" if PIE else
                    "gmatrix_spec_samples.json" if MATRIX else
                    "gbox_spec_samples.json"
                    if Macro.getGlobal("GS_SET") == "box" else
                    "gbar_spec_samples.json")
with open(path, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("GS wrote", path, len(samples), "samples")
end

capture dash clear
macro drop GS_*
