*! extract_marker_fidelity_truth.do
*! WP-47 47-06 (PIC-2, PIC-9, PIC-10): twoway's invisible symbol, empty
*! histogram bins and dot rows with a missing value.
*!
*! The marker shapes themselves (D, V, +, the arrows) are measured by
*! scripts/extract_symbol_pattern_truth.do (symbol_pattern_truth.json
*! sym.*); this script adds what that one does not hold:
*!   S17  msymbol(invisible): rc, the note, and whether the SVG's magenta
*!        elements equal the default symbol's;
*!   B01  histogram mpg, bin(30): bars drawn, zero-count bins;
*!   B02  histogram rep78, discrete: the same;
*!   R01  dot close date in 1/45 (sp500, close missing in row 3): dots;
*!   R02  the same with dotextend(no).
*! WP-47 basic:PT-15 (47-06-07) adds, selected alone with the environment
*! variable MF_ONLY=PT15 (the other probes' records are then kept from the
*! committed fixture):
*!   E01  rarea yl yh weight (sorted, in 1/10): the outline's paths;
*!   E02  the same under cmissing(n) with yl missing in row 5;
*!   H01  pcscatter mpg weight trunk turn in 1/5, mlabel(make), turn
*!        missing in row 2: markers and label texts; H02 the same on
*!        pccapsym;
*!   A01  pcarrow ... mlabangle(400): rc, lines printed, labels;
*!   L01  scatter mpg weight in 1/5, mlabel(d), d %td with a value label
*!        on two of its values: the label texts;
*!   I01  scatteri 1 1 2 2 3 and I02 pci 0 0 0 1 1 1 2: lines printed;
*!   K01  a scheme file holding only "color p1 navy" (written to
*!        c(tmpdir), on the ado-path for this session only, erased after):
*!        scatter mpg weight, yline(20): the refline's stroke, lines;
*!   X01  title("{stSymbol:a} {col 5:x}"): the title's text.
*! S3 batch 6 (D80) adds, selected alone with MF_ONLY=S3B6:
*!   K02-K13  scheme files with no #include of a Stata scheme (a comment
*!        alone; graphsize x and y; graphstyle graph and plotregionstyle
*!        twoway; an #include of K01's file; plotregionstyle twoway alone;
*!        the class default graphstyle default; seriesstyle p1; graphstyle
*!        graph alone), two with one (#include s2color, an #include
*!        nothing resolves), and K01's file on line and on two plots: rc
*!        and lines printed;
*!   X02-X15  {col #:text} at, before and past its column, with a longer
*!        text, a styled one, no count, counts 255, 256 and 300, and
*!        {col #} and {dup #:} beside it: the title's text.
*! S3 batch 8 (D80) adds, selected alone with MF_ONLY=S3B8:
*!   K14-K47  scheme files holding some of twoway's keys: numstyle pcycle
*!        over #include s2color (., abc, -2, 1.5, 0) and beside graphstyle
*!        graph default (15, 0, numstyle p 15, two lines); graphstyle and
*!        plotregionstyle lines with a value no style has (foo), the class
*!        default lines, plotregionstyle graph twoway, both twoway lines;
*!        clockdir, compass2dir, yesno and areastyle lines beside
*!        graphstyle graph default; an #include of such a file; K33/K34/K39
*!        on line and two plots; K35a/K35 set scheme naming such a file and
*!        a graph after it (K48-K52 the same for other files, K50 that
*!        file named in scheme() too); K36 a file shadowing s1mono first on the
*!        ado-path, K37 one shadowing s1manual that includes s2color: rc
*!        and lines printed.
*! S3 batch 14 (D80) adds, selected alone with MF_ONLY=S3B14 (keys S14...):
*!   S14T_*  a file of graphstyle graph default and numstyle pcycle 15
*!        under each plot type, two and three plots, alternate axes,
*!        pstyle(), by(), and with one more key (textboxstyle, axisstyle,
*!        legendstyle, plotregionstyle legend_key_region, seriesstyle,
*!        pstyle, color lines): what twoway reads past the plot region;
*!   S14B_*  files twoway refuses before the plot region, under by();
*!   S14G_*  graphstyle graph naming each shipped graphstyle, with and
*!        without a pcycle;
*!   S14P_*, S14A_*, S14L_*, S14S_*  plotregionstyle twoway, areastyle
*!        twoway_plotregion, linestyle plotregion and shadestyle plotregion
*!        naming each shipped style of the class (graph query <class>; p#
*!        as p1 and p2): the keys each style reads;
*!   S14Z_*  set scheme naming a file loaded before, and .__SCHEME's name.
*! The zero- and missing-weight dot (DG-12) is weighted_markers_truth.json
*! W06_zero/W06_mis: no probe here.
*! The trailing python: block writes test/fixtures/marker_fidelity_truth.json,
*! never calls Stata and starts no subprocess.
*!
*! Run (Stata only through the slot wrapper, never the GUI):
*!   DASH_REPO=<repo> <repo>/scripts/stata_slot.sh <scratch> \
*!       <repo>/scripts/extract_marker_fidelity_truth.do

* Root: DASH_REPO, else the current directory when it is a dash tree.
local repo : environment DASH_REPO
if `"`macval(repo)'"' == "" local repo `"`c(pwd)'"'
mata: st_local("_zr_bad", strofreal(any(strpos(st_local("repo"), (char(34), char(36), char(39), char(96), char(10), char(13))))))
if `_zr_bad' {
    display as error "extract_marker_fidelity_truth.do: DASH_REPO may not hold a double quote, dollar sign, single quote, backtick or line break"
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
    display as error `"extract_marker_fidelity_truth.do: `_zr_show' is not a dash tree; set DASH_REPO to the repository root"'
    exit 601
}
adopath ++ "`repo'/"
global dash_nobrowser 1

clear all
set more off
set linesize 255
version 19
set graphics off
set scheme s2color

global MF_REPO "`repo'"
local work "`c(tmpdir)'dash_marker_fidelity_probe"
capture mkdir "`work'"
global MF_PDIR "`work'"

local stata_version = c(stata_version)
local born_date "`c(born_date)'"
local extracted "`c(current_date)' `c(current_time)'"
tempfile mfgit
quietly shell git -C "${MF_REPO}" rev-parse HEAD > "`mfgit'"
tempname mfgh
file open `mfgh' using "`mfgit'", read text
file read `mfgh' mfline
file close `mfgh'
local dash_commit = trim(`"`mfline'"')

tempname reg
file open `reg' using "${MF_PDIR}/registry.txt", write text replace
global MF_REG `reg'

capture program drop _mf_probe
program define _mf_probe
    version 19
    gettoken key 0 : 0
    local command = strtrim(`"`macval(0)'"')
    graph drop _all
    capture log close mf_probe
    log using "${MF_PDIR}/`key'.log", text replace name(mf_probe)
    capture noisily `command'
    local rc = _rc
    log close mf_probe
    capture erase "${MF_PDIR}/`key'.svg"
    if `rc' == 0 {
        * S3 batch 14: a probe that draws no graph (a display of
        * .__SCHEME's name) has nothing to export.
        capture graph export "${MF_PDIR}/`key'.svg", as(svg) replace
    }
    file write ${MF_REG} `"`key'"' _tab `"`rc'"' _n
end

local M `""255 0 255""'
local mf_only : environment MF_ONLY
global MF_ONLY `"`mf_only'"'
if `"`mf_only'"' == "" {
sysuse auto, clear
keep in 1/3
_mf_probe S17 twoway scatter mpg weight, msymbol(invisible) mcolor(`M') legend(off)
_mf_probe S17ref twoway scatter mpg weight, mcolor(`M') legend(off)

sysuse auto, clear
_mf_probe B01 twoway histogram mpg, bin(30) fcolor(`M') lcolor(`M')
_mf_probe B02 twoway histogram rep78, discrete fcolor(`M') lcolor(`M')

sysuse sp500, clear
keep in 1/45
replace close = . in 3
_mf_probe R01 twoway dot close date, mcolor(blue) dcolor(`M') ndots(75)
_mf_probe R02 twoway dot close date, mcolor(blue) dcolor(`M') ndots(75) dotextend(no)
}

* ---- WP-47 basic:PT-15 (47-06-07) ----
if inlist(`"`mf_only'"', "", "PT15") {
sysuse auto, clear
keep in 1/10
sort weight
generate yl = mpg - 5
generate yh = mpg + 5
_mf_probe E01 twoway rarea yl yh weight, fcolor(gs14) lcolor(`M') legend(off)
replace yl = . in 5
_mf_probe E02 twoway rarea yl yh weight, fcolor(gs14) lcolor(`M') cmissing(n) legend(off)

sysuse auto, clear
keep in 1/5
replace turn = . in 2
_mf_probe H01 twoway pcscatter mpg weight trunk turn, mcolor(`M') mlabel(make) legend(off)
_mf_probe H02 twoway pccapsym mpg weight trunk turn, mcolor(`M') lcolor(blue) mlabel(make) legend(off)
sysuse auto, clear
keep in 1/5
_mf_probe A01 twoway pcarrow mpg weight trunk turn, mlabel(make) mlabangle(400) lcolor(`M') mcolor(`M') legend(off)

sysuse auto, clear
keep in 1/5
generate d = mdy(1, _n, 2001)
format d %td
label define q4706d 14976 "first" 14978 "third"
label values d q4706d
_mf_probe L01 twoway scatter mpg weight, mlabel(d) legend(off)

clear
_mf_probe I01 twoway scatteri 1 1 2 2 3, mcolor(`M')
_mf_probe I02 twoway pci 0 0 0 1 1 1 2, lcolor(`M')

* A scheme of one key, on the session's ado-path only (never set scheme).
local sdir "`c(tmpdir)'dash_q4706_scheme"
capture mkdir "`sdir'"
tempname sch
file open `sch' using "`sdir'/scheme-q4706.scheme", write text replace
file write `sch' "color p1 navy" _n
file close `sch'
adopath ++ "`sdir'"
sysuse auto, clear
_mf_probe K01 twoway scatter mpg weight, yline(20) scheme(q4706)
_mf_probe K01ref twoway scatter mpg weight, yline(20) scheme(s2color)
adopath - "`sdir'"
capture erase "`sdir'/scheme-q4706.scheme"
capture rmdir "`sdir'"

sysuse auto, clear
_mf_probe X01 twoway scatter mpg weight, title("{stSymbol:a} {col 5:x}")
}

* ---- S3 batch 6 (D80): scheme files twoway refuses; {col #:text} ----
if inlist(`"`mf_only'"', "", "S3B6") {
local sdir "`c(tmpdir)'dash_s3b6_scheme"
capture mkdir "`sdir'"
tempname sch
local K ""
local K `"`K' "q6k01|color p1 navy" "q6k02|* a comment alone" "q6k03|graphsize x 5.5;graphsize y 4;color p1 navy""'
local K `"`K' "q6k04|graphstyle graph default;plotregionstyle twoway twoway;color p1 navy" "q6k05|#include q6k01""'
local K `"`K' "q6k06|#include s2color;color p1 navy" "q6k07|#include q6nosuch;color p1 navy""'
local K `"`K' "q6k08|plotregionstyle twoway twoway;color p1 navy" "q6k09|graphstyle default;color p1 navy""'
local K `"`K' "q6k10|seriesstyle p1 p1;color p1 navy" "q6k11|graphstyle graph default;color p1 navy""'
foreach one of local K {
    gettoken nm body : one, parse("|")
    local body = substr(`"`body'"', 2, .)
    file open `sch' using "`sdir'/scheme-`nm'.scheme", write text replace
    while `"`body'"' != "" {
        gettoken ln body : body, parse(";")
        if `"`ln'"' != ";" file write `sch' `"`ln'"' _n
    }
    file close `sch'
}
adopath ++ "`sdir'"
sysuse auto, clear
foreach i in 02 03 04 05 06 07 08 09 10 11 {
    _mf_probe K`i' twoway scatter mpg weight, scheme(q6k`i')
}
_mf_probe K12 twoway line mpg weight, scheme(q6k01)
_mf_probe K13 twoway scatter mpg weight || line mpg weight, scheme(q6k01)
adopath - "`sdir'"
foreach one of local K {
    gettoken nm body : one, parse("|")
    capture erase "`sdir'/scheme-`nm'.scheme"
}
capture rmdir "`sdir'"

sysuse auto, clear
_mf_probe X02 twoway scatter mpg weight, title("{col 5:x}")
_mf_probe X03 twoway scatter mpg weight, title("a{col 5:x}b")
_mf_probe X04 twoway scatter mpg weight, title("abcdefghij{col 5:x}")
_mf_probe X05 twoway scatter mpg weight, title("a{col 10:xy}b")
_mf_probe X06 twoway scatter mpg weight, title("a{col 5:xyz}b")
_mf_probe X07 twoway scatter mpg weight, title("a{col:x}b")
_mf_probe X08 twoway scatter mpg weight, title("a{col 300:x}b")
_mf_probe X09 twoway scatter mpg weight, title("a{col 5:{bf:x}y}b")
_mf_probe X10 twoway scatter mpg weight, title("a {col 20:x} b")
_mf_probe X11 twoway scatter mpg weight, title("a{col 5}x")
_mf_probe X12 twoway scatter mpg weight, title("a{dup 2:x}b")
_mf_probe X13 twoway scatter mpg weight, title("a{col 255:x}b")
_mf_probe X14 twoway scatter mpg weight, title("a{col 256:x}b")
_mf_probe X15 twoway scatter mpg weight, title("a{col 4:xy}b")
}

* ---- S3 batch 8 (D80): scheme files holding some of twoway's keys ----
if inlist(`"`mf_only'"', "", "S3B8") {
local sdir "`c(tmpdir)'dash_s3b8_scheme"
capture mkdir "`sdir'"
capture mkdir "`sdir'/shadow"
tempname sch
local G "graphstyle graph default"
local K ""
local K `"`K' "q8k14|#include s2color;numstyle pcycle ." "q8k15|#include s2color;numstyle pcycle abc""'
local K `"`K' "q8k16|#include s2color;numstyle pcycle -2" "q8k17|#include s2color;numstyle pcycle 1.5""'
local K `"`K' "q8k18|#include s2color;numstyle pcycle 0" "q8k19|`G';numstyle pcycle 15""'
local K `"`K' "q8k20|`G';numstyle pcycle 0" "q8k21|`G';numstyle p 15""'
local K `"`K' "q8k22|`G';plotregionstyle graph twoway;plotregionstyle twoway twoway""'
local K `"`K' "q8k23|graphstyle graph foo;graphstyle default" "q8k24|graphstyle graph foo""'
local K `"`K' "q8k25|plotregionstyle twoway foo" "q8k26|plotregionstyle twoway""'
local K `"`K' "q8k27|`G';clockdir title_position 12" "q8k28|`G';clockdir 12""'
local K `"`K' "q8k29|`G';areastyle graph none" "q8k30|`G';plotregionstyle graph twoway""'
local K `"`K' "q8k31|#include q8k31b" "q8k31b|`G'" "q8k32|`G';numstyle pcycle 15;numstyle pcycle 0""'
local K `"`K' "q8k38|plotregionstyle twoway twoway;areastyle twoway_plotregion plotregion""'
local K `"`K' "q8k40|`G';clockdir title_position foo" "q8k41|`G';compass2dir graph_aspect foo""'
local K `"`K' "q8k42|`G';yesno title_span foo" "q8k43|`G';numstyle pcycle 15;numstyle pcycle 15 15""'
local K `"`K' "q8k44|graphstyle default;graphstyle graph default" "q8k45|`G';plotregionstyle twoway foo""'
local K `"`K' "q8k46|`G';plotregionstyle graph foo" "q8k47|`G';plotregionstyle twoway""'
local K `"`K' "q8k48|`G';plotregionstyle twoway twoway" "q8k49|plotregionstyle twoway twoway""'
local K `"`K' "q8k51|`G'" "q8k52|color p1 navy""'
foreach one of local K {
    gettoken nm body : one, parse("|")
    local body = substr(`"`body'"', 2, .)
    file open `sch' using "`sdir'/scheme-`nm'.scheme", write text replace
    while `"`body'"' != "" {
        gettoken ln body : body, parse(";")
        if `"`ln'"' != ";" file write `sch' `"`ln'"' _n
    }
    file close `sch'
}
* A file of yours shadowing a shipped name, first on the ado-path (K36),
* and one that includes s2color (K37).
file open `sch' using "`sdir'/shadow/scheme-s1mono.scheme", write text replace
file write `sch' "color p1 navy" _n
file close `sch'
file open `sch' using "`sdir'/shadow/scheme-s1manual.scheme", write text replace
file write `sch' "#include s2color" _n
file close `sch'
adopath ++ "`sdir'"
sysuse auto, clear
foreach i in 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 38 40 41 42 43 44 45 46 47 {
    _mf_probe K`i' twoway scatter mpg weight, scheme(q8k`i')
}
_mf_probe K33 twoway line mpg weight, scheme(q8k18)
_mf_probe K34 twoway scatter mpg weight || line mpg weight, scheme(q8k18)
_mf_probe K39 twoway line mpg weight, scheme(q8k20)
* set scheme naming such a file: set is rc 0; the graph is refused.
_mf_probe K35a set scheme q8k20
_mf_probe K35 twoway scatter mpg weight
_mf_probe K50 twoway scatter mpg weight, scheme(q8k20)
_mf_probe K48a set scheme q8k48
_mf_probe K48 twoway scatter mpg weight
_mf_probe K49a set scheme q8k49
_mf_probe K49 twoway scatter mpg weight
_mf_probe K51a set scheme q8k51
_mf_probe K51 twoway scatter mpg weight
_mf_probe K52a set scheme q8k52
_mf_probe K52 twoway scatter mpg weight
set scheme s2color
adopath ++ "`sdir'/shadow"
_mf_probe K36 twoway scatter mpg weight, scheme(s1mono)
_mf_probe K37 twoway scatter mpg weight, scheme(s1manual)
adopath - "`sdir'/shadow"
adopath - "`sdir'"
foreach one of local K {
    gettoken nm body : one, parse("|")
    capture erase "`sdir'/scheme-`nm'.scheme"
}
capture erase "`sdir'/shadow/scheme-s1mono.scheme"
capture erase "`sdir'/shadow/scheme-s1manual.scheme"
capture rmdir "`sdir'/shadow"
capture rmdir "`sdir'"
}

* ---- S3 batch 14 (D80): what twoway reads past the plot region; the
* ---- keys each shipped style reads; the scheme twoway keeps loaded ----
if inlist(`"`mf_only'"', "", "S3B14") {
local sdir "`c(tmpdir)'dash_s3b14_scheme"
capture mkdir "`sdir'"
tempname sch
local G "graphstyle graph default"
local P "numstyle pcycle 15"
local R "plotregionstyle twoway twoway"
local RA "`R';areastyle twoway_plotregion plotregion"
local K ""
local K `"`K' "q14t|`G';`P'" "q14tc|`G';`P';color p1 navy" "q14tx|`G';`P';textboxstyle axis_title axis_title""'
local K `"`K' "q14tx2|`G';`P';textboxstyle axis_title" "q14ta|`G';`P';axisstyle vertical_default vertical_default""'
local K `"`K' "q14tl|`G';`P';legendstyle default" "q14tk|`G';`P';plotregionstyle legend_key_region legend_key_region""'
local K `"`K' "q14ts|`G';`P';seriesstyle p1 p1" "q14tp|`G';`P';pstyle p1 p1" "q14tr|`G';`P';`R'""'
local K `"`K' "q14tb|`G';`P';bygraphstyle bygraph bygraph" "q14tbd|`G';`P';bygraphstyle bygraph default""'
local K `"`K' "q14b20|`G';numstyle pcycle 0" "q14b08|`R'" "q14b11|`G'" "q14b04|`G';`R'""'
local K `"`K' "q14b2d|`G';numstyle pcycle 0;bygraphstyle bygraph default""'
local K `"`K' "q14z1|`G';numstyle pcycle 0" "q14z2|`R'""'
foreach v in bygraph combinegraph default graph matrixgraph {
    local K `"`K' "q14g_`v'|graphstyle graph `v'" "q14gp_`v'|graphstyle graph `v';`P'""'
}
local PR bargraph bygraph combinegraph default fpgraph graphbg hboxgraph legend_key_region matrix_label piegraph twoway
local PR `PR' boxgraph clegend combineregion dotgraph graph hbargraph hdotgraph matrix matrixgraph transparent
foreach v of local PR {
    local K `"`K' "q14p_`v'|plotregionstyle twoway `v'""'
}
local AR background ci2 clegend_preg foreground fpgraph histogram none p1area p2area p1pie p2pie boxed_bg
local AR `AR' clegend_inner dendrogram fpall fpgrp legend outline p1bar p2bar plotregion ci clegend_outer
local AR `AR' dotchart fpciarea fpspacer matrix_plotregion p1 p2 p1box p2box
foreach v of local AR {
    local K `"`K' "q14a_`v'|`R';areastyle twoway_plotregion `v'""'
}
local LN axisline clegend dotchart foreground_center fpesinside fpnullrefline legend minor_grid refline wide_background
local LN `LN' background cvcvline dotchart_area fpall fpesrefline fpspacer major_grid minortick refmarker xyline
local LN `LN' ci cvlsline dotmark fpall_area fpgraph grid matrix_plotregion none reverse_big yxline
local LN `LN' ci2 cvseline dots fpci fpgrp grid_foreground mat_label_box pie solid symbol zyx2
local LN `LN' ci2_area dendrogram editor fpcumul fpgrp_area histogram matrixmark plotregion text_option
local LN `LN' ci_area dot foreground fpes fphrule hrule medforeground plotregbg tick
foreach s in "" area arrow arrowline bar box boxmark dotmark line mark other solid {
    local LN `LN' p1`s' p2`s'
}
foreach v of local LN {
    local K `"`K' "q14l_`v'|`RA';linestyle plotregion `v'""'
}
local SH background clegend_inner contour_end foreground fpgrp legend plotregion ci clegend_outer dendrogram
local SH `SH' fpall fpspacer matrix_plotregion symbol ci2 contour_begin dotchart fpgraph histogram none
foreach s in "" area bar box other pie {
    local SH `SH' p1`s' p2`s'
}
foreach v of local SH {
    local K `"`K' "q14s_`v'|`RA';shadestyle plotregion `v'""'
}
foreach one of local K {
    gettoken nm body : one, parse("|")
    local body = substr(`"`body'"', 2, .)
    file open `sch' using "`sdir'/scheme-`nm'.scheme", write text replace
    while `"`body'"' != "" {
        gettoken ln body : body, parse(";")
        if `"`ln'"' != ";" file write `sch' `"`ln'"' _n
    }
    file close `sch'
}
adopath ++ "`sdir'"
sysuse auto, clear
generate t = _n
tsset t
* Past the plot region: every plot type (by_types_truth.json's shapes).
foreach t in bar dot dropline fpfit fpfitci lfit lfitci lowess lpoly lpolyci mband mspline qfit qfitci scatter spike {
    _mf_probe S14T_`t' twoway `t' mpg weight, scheme(q14t)
}
foreach t in area connected line {
    _mf_probe S14T_`t' twoway `t' mpg weight, sort scheme(q14t)
}
_mf_probe S14T_histogram twoway histogram mpg, scheme(q14t)
_mf_probe S14T_kdensity twoway kdensity mpg, scheme(q14t)
foreach t in rarea rbar rspike rcap rcapsym rscatter rline rconnected {
    _mf_probe S14T_`t' twoway `t' mpg price weight, scheme(q14t)
}
foreach t in rpcap rpspike {
    _mf_probe S14T_`t' twoway `t' mpg price foreign weight, scheme(q14t)
}
foreach t in pcspike pcarrow pcbarrow pcscatter pccapsym {
    _mf_probe S14T_`t' twoway `t' mpg weight price foreign, scheme(q14t)
}
_mf_probe S14T_scatteri twoway scatteri 20 3000 30 4000, scheme(q14t)
_mf_probe S14T_pci twoway pci 20 3000 30 4000, scheme(q14t)
_mf_probe S14T_pcarrowi twoway pcarrowi 20 3000 30 4000 25 2000 22 3500, scheme(q14t)
_mf_probe S14T_function twoway function y = x^2, scheme(q14t)
foreach t in contour contourline {
    _mf_probe S14T_`t' twoway `t' price mpg weight, scheme(q14t)
}
_mf_probe S14T_tsline twoway tsline mpg, scheme(q14t)
_mf_probe S14T_tsrline twoway tsrline mpg price, scheme(q14t)
* Plots, axes, pstyle() and by().
_mf_probe S14T_two twoway scatter mpg weight || scatter price weight, scheme(q14t)
_mf_probe S14T_three twoway scatter mpg weight || line mpg weight || lfit mpg weight, scheme(q14t)
_mf_probe S14T_sci twoway scatter mpg weight || lfitci mpg weight, scheme(q14t)
_mf_probe S14T_cis twoway lfitci mpg weight || scatter mpg weight, scheme(q14t)
_mf_probe S14T_hs twoway histogram mpg || scatter mpg weight, scheme(q14t)
_mf_probe S14T_y12 twoway scatter mpg weight, yaxis(1 2) scheme(q14t)
_mf_probe S14T_y21 twoway scatter mpg weight, yaxis(2 1) scheme(q14t)
_mf_probe S14T_y2 twoway scatter mpg weight, yaxis(2) scheme(q14t)
_mf_probe S14T_y3 twoway scatter mpg weight, yaxis(3) scheme(q14t)
_mf_probe S14T_x2 twoway scatter mpg weight, xaxis(2) scheme(q14t)
_mf_probe S14T_x12 twoway scatter mpg weight, xaxis(1 2) scheme(q14t)
_mf_probe S14T_ya twoway scatter mpg weight || scatter price weight, yaxis(2) scheme(q14t)
_mf_probe S14T_yb twoway scatter mpg weight, yaxis(2) || scatter price weight, scheme(q14t)
_mf_probe S14T_xa twoway scatter mpg weight || scatter mpg price, xaxis(2) scheme(q14t)
_mf_probe S14T_yy twoway scatter mpg weight, yaxis(2) || scatter price weight, yaxis(2) scheme(q14t)
_mf_probe S14T_p1 twoway scatter mpg weight, pstyle(p1) scheme(q14t)
_mf_probe S14T_p3 twoway line mpg weight, pstyle(p3) scheme(q14t)
_mf_probe S14T_pci2 twoway scatter mpg weight, pstyle(ci) scheme(q14t)
_mf_probe S14T_horiz twoway bar mpg weight, horizontal scheme(q14t)
_mf_probe S14T_title twoway scatter mpg weight, title(x) legend(on) scheme(q14t)
_mf_probe S14T_by twoway scatter mpg weight, by(foreign) scheme(q14t)
_mf_probe S14T_by2 twoway scatter mpg weight || line mpg weight, by(foreign) scheme(q14t)
_mf_probe S14T_byt twoway scatter mpg weight, by(foreign, total) scheme(q14t)
* One more key beside them.
foreach f in tc tx tx2 ta tl tk ts tp tr tb tbd {
    _mf_probe S14T_k`f' twoway scatter mpg weight, scheme(q14`f')
}
_mf_probe S14T_kbby twoway scatter mpg weight, by(foreign) scheme(q14tb)
_mf_probe S14T_kbdby twoway scatter mpg weight, by(foreign) scheme(q14tbd)
* Before the plot region, under by().
foreach f in b20 b08 b11 b04 b2d {
    _mf_probe S14B_`f' twoway scatter mpg weight, by(foreign) scheme(q14`f')
}
* graphstyle graph naming each shipped graphstyle.
foreach v in bygraph combinegraph default graph matrixgraph {
    _mf_probe S14G_`v' twoway scatter mpg weight, scheme(q14g_`v')
    _mf_probe S14GP_`v' twoway scatter mpg weight, scheme(q14gp_`v')
}
* The keys each shipped style reads.
foreach v of local PR {
    _mf_probe S14P_`v' twoway scatter mpg weight, scheme(q14p_`v')
}
foreach v of local AR {
    _mf_probe S14A_`v' twoway scatter mpg weight, scheme(q14a_`v')
}
foreach v of local LN {
    _mf_probe S14L_`v' twoway scatter mpg weight, scheme(q14l_`v')
}
foreach v of local SH {
    _mf_probe S14S_`v' twoway scatter mpg weight, scheme(q14s_`v')
}
* The scheme twoway keeps loaded: its name, and set scheme naming it.
capture program drop _s14_sname
program define _s14_sname
    display "scheme_name " "`.__SCHEME.scheme_name'"
end
_mf_probe S14Z_00 _s14_sname
_mf_probe S14Z_01 twoway scatter mpg weight, scheme(q14z1)
_mf_probe S14Z_02 _s14_sname
_mf_probe S14Z_03 set scheme q14z2
_mf_probe S14Z_04 _s14_sname
_mf_probe S14Z_05 twoway scatter mpg weight
_mf_probe S14Z_06 _s14_sname
_mf_probe S14Z_07 twoway scatter mpg weight
_mf_probe S14Z_08 set scheme q14z1
_mf_probe S14Z_09 twoway scatter mpg weight
_mf_probe S14Z_10 twoway scatter mpg weight
_mf_probe S14Z_11 twoway scatter mpg weight, by(foreign)
_mf_probe S14Z_12 twoway scatter mpg weight, scheme(q14z2)
_mf_probe S14Z_13 _s14_sname
_mf_probe S14Z_14 twoway scatter mpg weight
* The same past the plot region: a file read whole, then kept.
_mf_probe S14Z_15 set scheme q14t
_mf_probe S14Z_16 twoway scatter mpg weight
_mf_probe S14Z_17 twoway scatter mpg weight
_mf_probe S14Z_18 twoway line mpg weight, by(foreign)
_mf_probe S14Z_19 set scheme q14tl
_mf_probe S14Z_20 twoway scatter mpg weight
_mf_probe S14Z_21 twoway scatter mpg weight
set scheme s2color
adopath - "`sdir'"
foreach one of local K {
    gettoken nm body : one, parse("|")
    capture erase "`sdir'/scheme-`nm'.scheme"
}
capture rmdir "`sdir'"
}

if inlist(`"`mf_only'"', "", "S3B18") {
* S3 batch 18 (D80): recast(), p() and pstyle() past the plot region, and
* the keys each shipped style of the classes a drawn plot type reaches
* reads (S18_<class>_<style>, beside its class's baseline S18_<class>).
local sdir "`c(tmpdir)'dash_s3b18_scheme"
capture mkdir "`sdir'"
tempname sch
local G "graphstyle graph default"
local P "numstyle pcycle 15"
local K `""q18t|`G';`P'""'
* class code | chain | target key (the style is its third word) | plot
local C `""sr||seriesstyle p1|scatter mpg weight" "mk|seriesstyle p1 p1|markerstyle p1|scatter mpg weight""'
local C `"`C' "lb|seriesstyle p1 p1|labelstyle p1|scatter mpg weight" "cn|seriesstyle p1 p1|connectstyle p1|scatter mpg weight""'
local C `"`C' "tb||textboxstyle axis_title|scatter mpg weight" "ax||axisstyle vertical_default|scatter mpg weight""'
local C `"`C' "tk|axisstyle vertical_default vertical_default|ticksetstyle major_vert_default|scatter mpg weight""'
local C `"`C' "lg||legendstyle|scatter mpg weight" "cl||clegendstyle|contour price mpg weight""'
local C `"`C' "zy||zyx2style p1|contour price mpg weight""'
local AV "axisstyle vertical_default vertical_default;ticksetstyle major_vert_default major_vert_default"
local C `"`C' "tc|`AV'|tickstyle default|scatter mpg weight" "gr|`AV'|gridstyle major|scatter mpg weight""'
local C `"`C' "sy|seriesstyle p1 p1;markerstyle p1 p1|symbol p1|scatter mpg weight""'
local C `"`C' "zr|zyx2style p1 p1|zyx2rule contour|contour price mpg weight""'
local S_tc default fp_major major major_nolabel major_none major_notick major_notickbig minor
local S_tc `S_tc' minor_nolabel minor_none minor_notick none notick sts_risktable
local S_gr default dot major minor
local S_sy arrow arrowf circle circle_hollow diamond diamond_hollow lgx none pipe plus point
local S_sy `S_sy' smcircle smcircle_hollow smdiamond smdiamond_hollow smplus smsquare smsquare_hollow
local S_sy `S_sy' smtriangle smtriangle_hollow smv smx square square_hollow triangle triangle_hollow v x
local S_zr chue hue intensity linear phue revlinear
local S_sr ci ci2 dendrogram editor fpall fpallarrow fpallci fpci fpciarrow fpcumul fpes fpesinside
local S_sr `S_sr' fpgrp fpgrparrow fpgrpci fpgrps histogram ilabel line_circle matrix
local S_mk ci ci2 dots ed_arrow editor fpall fpallarrow fpallci fpci fpciarrow fpcumul fpes fpesinside
local S_mk `S_mk' fpgrp fpgrparrow fpgrpci fpgrps histogram ilabel matrix none refmarker star
local S_lb default editor ilabel matrix
local S_cn ascending direct none stairstep stairstep_up stepstair
local S_tb axis_title body bordered clegend editor filled fpbody fpcollabel fpcoltitle fpcustom fplabel
local S_tb `S_tb' fpnulllefttext fpnullrighttext fpspacer fptick_label heading key_label label legend_key
local S_tb `S_tb' legend_title matrix_label matrix_marklbl minortick_label reverse_big small_body
local S_tb `S_tb' small_label smbody sts_risktable sts_risktitle subheading subheading_gs text_option
local S_tb `S_tb' tick_biglabel tick_label
local S_ax clegend fp horizontal_default horizontal_nogrid horizontal_noline horizontal_nolinetick
local S_ax `S_ax' horizontal_notick horizontal_withgrid sts_risktable vertical_default vertical_nogrid
local S_ax `S_ax' vertical_noline vertical_nolinetick vertical_notick vertical_withgrid
local S_tk fp_major_horiz fp_major_horiz_nolabel fp_minor_horiz fp_minor_horiz_nolabel major_clegend
local S_tk `S_tk' major_horiz_default major_horiz_nolabel major_horiz_notick major_horiz_notickbig
local S_tk `S_tk' major_vert_default major_vert_nolabel major_vert_notick major_vert_notickbig
local S_tk `S_tk' minor_horiz_default minor_horiz_nolabel minor_horiz_notick minor_vert_default
local S_tk `S_tk' minor_vert_nolabel minor_vert_notick minor_vert_wgridnolab sts_risktable
local S_lg column default zyx2
local S_cl default
local S_zy default
foreach s in "" area arrow bar box dot line pie {
    local S_sr `S_sr' p1`s' p2`s'
}
foreach s in "" arrow box dot {
    local S_mk `S_mk' p1`s' p2`s'
}
foreach s in "" bar box {
    local S_lb `S_lb' p1`s' p2`s'
}
foreach s in "" barlabel boxlabel {
    local S_tb `S_tb' p1`s' p2`s'
}
local S_zy `S_zy' p1 p2 p1colordot p2colordot
local R ""
foreach one of local C {
    tokenize `"`one'"', parse("|")
    * code, chain, target key, plot: tokenize keeps an empty chain as "|"
    local c `1'
    if `"`3'"' == "|" {
        local ch ""
        local tk `"`4'"'
        local pl `"`6'"'
    }
    else {
        local ch `"`3'"'
        local tk `"`5'"'
        local pl `"`7'"'
    }
    local base `"`G';`P'"'
    if `"`ch'"' != "" local base `"`base';`ch'"'
    local K `"`K' "q18_`c'|`base'""'
    local R `"`R' "S18_`c'|q18_`c'|`pl'""'
    foreach v of local S_`c' {
        local K `"`K' "q18_`c'_`v'|`base';`tk' `v'""'
        local R `"`R' "S18_`c'_`v'|q18_`c'_`v'|`pl'""'
    }
}
foreach one of local K {
    gettoken nm body : one, parse("|")
    local body = substr(`"`body'"', 2, .)
    file open `sch' using "`sdir'/scheme-`nm'.scheme", write text replace
    while `"`body'"' != "" {
        gettoken ln body : body, parse(";")
        if `"`ln'"' != ";" file write `sch' `"`ln'"' _n
    }
    file close `sch'
}
adopath ++ "`sdir'"
sysuse auto, clear
* recast(): the pstyle stub is the drawn type's; p() is pstyle()'s alias.
_mf_probe S18R_sl twoway scatter mpg weight, recast(line) scheme(q18t)
_mf_probe S18R_ls twoway line mpg weight, sort recast(scatter) scheme(q18t)
_mf_probe S18R_sa twoway scatter mpg weight, recast(area) scheme(q18t)
_mf_probe S18R_sb twoway scatter mpg weight, recast(bar) scheme(q18t)
_mf_probe S18R_sc twoway scatter mpg weight, recast(connected) scheme(q18t)
_mf_probe S18R_ss twoway scatter mpg weight, recast(spike) scheme(q18t)
_mf_probe S18R_rr twoway rarea mpg price weight, recast(rline) scheme(q18t)
_mf_probe S18R_rb twoway rline mpg price weight, recast(rbar) scheme(q18t)
_mf_probe S18R_pa twoway pcspike mpg weight price foreign, recast(pcarrow) scheme(q18t)
_mf_probe S18R_lf twoway lfit mpg weight, recast(scatter) scheme(q18t)
_mf_probe S18R_s2 twoway scatter mpg price weight, recast(line) scheme(q18t)
_mf_probe S18Q_p3 twoway scatter mpg weight, p(p3) scheme(q18t)
_mf_probe S18Q_l3 twoway line mpg weight, sort p(p3) scheme(q18t)
_mf_probe S18Q_pl twoway scatter mpg weight, p(p1line) scheme(q18t)
_mf_probe S18Q_ci twoway scatter mpg weight, p(ci) scheme(q18t)
_mf_probe S18Q_rp twoway scatter mpg weight, recast(line) p(p2) scheme(q18t)
_mf_probe S18Q_pp twoway scatter mpg weight, pstyle(p2) p(p3) scheme(q18t)
_mf_probe S18Y_p1line twoway scatter mpg weight, pstyle(p1line) scheme(q18t)
_mf_probe S18Y_p2bar twoway scatter mpg weight, pstyle(p2bar) scheme(q18t)
_mf_probe S18Y_hist twoway scatter mpg weight, pstyle(histogram) scheme(q18t)
_mf_probe S18Y_foo twoway scatter mpg weight, pstyle(foo) scheme(q18t)
_mf_probe S18Y_none twoway scatter mpg weight, pstyle(none) scheme(q18t)
_mf_probe S18Y_two twoway scatter mpg price weight, pstyle(p1line p2) scheme(q18t)
_mf_probe S18Y_ci2 twoway scatter mpg price weight, pstyle(ci p3) scheme(q18t)
_mf_probe S18Y_dc twoway scatter mpg weight, pstyle(dendrogram) scheme(q18t)
* The keys each style reads, beside its class's baseline.
foreach one of local R {
    tokenize `"`one'"', parse("|")
    _mf_probe `1' twoway `5', scheme(`3')
}
* The scheme twoway keeps after a refused scheme(), and set scheme naming it.
capture program drop _s18_sname
program define _s18_sname
    display "scheme_name " "`.__SCHEME.scheme_name'"
end
_mf_probe S18Z_01 twoway scatter mpg weight, scheme(q18t)
_mf_probe S18Z_02 _s18_sname
_mf_probe S18Z_03 set scheme q18t
_mf_probe S18Z_04 twoway scatter mpg weight
set scheme s2color
adopath - "`sdir'"
foreach one of local K {
    gettoken nm body : one, parse("|")
    capture erase "`sdir'/scheme-`nm'.scheme"
}
capture rmdir "`sdir'"
}

file close ${MF_REG}

python:
import json, os, sys
from sfi import Macro

repo = Macro.getGlobal("MF_REPO")
pdir = Macro.getGlobal("MF_PDIR")
sys.path.insert(0, os.path.join(repo, "scripts"))
import svg_layer

MAG = "#ff00ff"

def mag(key):
    p = os.path.join(pdir, key + ".svg")
    if not os.path.exists(p):
        return []
    return [e for e in svg_layer.svg_elements(p)
            if e["fill"] == MAG or e["stroke"] == MAG]

def log_text(key):
    p = os.path.join(pdir, key + ".log")
    with open(p, encoding="utf-8", errors="replace") as fh:
        return " ".join(ln.strip() for ln in fh)

rcs = {}
with open(os.path.join(pdir, "registry.txt"), encoding="utf-8") as fh:
    for ln in fh:
        k, rc = ln.rstrip("\n").split("\t")
        rcs[k] = int(rc)

out = {"_meta": {
    "stata_version": Macro.getLocal("stata_version"),
    "born_date": Macro.getLocal("born_date"),
    "dash_commit": Macro.getLocal("dash_commit"),
    "extracted": Macro.getLocal("extracted"),
    "source": "scripts/extract_marker_fidelity_truth.do",
}}

import re
import html as _html
mf_only = Macro.getGlobal("MF_ONLY")
dest = os.path.join(repo, "test", "fixtures", "marker_fidelity_truth.json")
if mf_only:
    # One group re-run: the other probes' records stay as committed.
    with open(dest, encoding="utf-8") as fh:
        _old = json.load(fh)
    _old["_meta"] = out["_meta"]
    out = _old

strip = lambda els: [(e["kind"], e["fill"], e["stroke"], e["extent"],
                      e["center"]) for e in els]


def bars(key):
    """Bars of a histogram: magenta rects (or 4-point paths/polygons)."""
    els = [e for e in mag(key) if e["kind"] in ("rect", "polygon", "path")]
    hs = []
    for e in els:
        ys = [p[1] for p in e["points"]]
        hs.append(round(max(ys) - min(ys), 2))
    filled = [e for e in els if e["fill"] == MAG]
    return {"rc": rcs[key], "elements": len(els), "bars": len(filled),
            "zero_height": sum(1 for h in hs if h <= 0.01)}


if not mf_only:
    txt = log_text("S17")
    m = re.search(r"\(note:\s+(named style .*? not found in class \w+[^)]*)\)",
                  txt)
    out["S17"] = {"rc": rcs["S17"],
                  "note": m.group(1).strip() if m else "",
                  "markers": len(svg_layer.markers(mag("S17"))),
                  "equals_default": strip(mag("S17")) == strip(mag("S17ref"))}
    out["B01"] = bars("B01")
    out["B02"] = bars("B02")
    for k in ("R01", "R02"):
        # A dot is a magenta fill circle (its ring is a second, stroked
        # one); dot y x draws each observation's row of dots up its x.
        circ = [e for e in mag(k)
                if e["kind"] == "circle" and e["fill"] == MAG]
        out[k] = {"rc": rcs[k], "dots": len(circ),
                  "rows": len({e["center"][0] for e in circ})}


def lines_printed(key):
    """What the command printed: the log less its header, footer, echoed
    commands and blank lines."""
    p = os.path.join(pdir, key + ".log")
    keep = []
    with open(p, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            t = ln.strip()
            if not t or t.startswith((".", ">", "name:", "log:",
                                      "log type:", "opened on:",
                                      "closed on:", "---")):
                continue
            keep.append(t)
    return keep


def texts(key):
    """Every <text> element's text, tags stripped, in document order."""
    p = os.path.join(pdir, key + ".svg")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as fh:
        svg = fh.read()
    return [_html.unescape(re.sub(r"<[^>]+>", "", t)).strip()
            for t in re.findall(r"<text\b[^>]*>(.*?)</text>", svg, re.S)]


def strokes(key, colour=MAG):
    """Every element stroked in *colour*: kind, points, width."""
    p = os.path.join(pdir, key + ".svg")
    if not os.path.exists(p):
        return []
    return [{"kind": e["kind"], "fill": e["fill"],
             "stroke_width": e["stroke_width"], "points": e["points"]}
            for e in svg_layer.svg_elements(p) if e["stroke"] == colour]


if mf_only in ("", "PT15"):
    makes = ["AMC Concord", "AMC Pacer", "AMC Spirit", "Buick Century",
             "Buick Electra"]
    for k in ("E01", "E02"):
        p = os.path.join(pdir, k + ".svg")
        fills = [{"kind": e["kind"], "points": e["points"]}
                 for e in svg_layer.svg_elements(p)
                 if e["fill"] not in (None, "none", MAG)
                 and e["kind"] == "path"]
        out[k] = {"rc": rcs[k], "outline": strokes(k), "fill": fills}
    for k in ("H01", "H02", "A01"):
        tx = texts(k)
        out[k] = {"rc": rcs[k], "lines": lines_printed(k),
                  "labels": [t for t in tx if t in makes],
                  "markers": len(svg_layer.markers(
                      [e for e in mag(k) if e["kind"] == "circle"])),
                  "segments": strokes(k, "#0000ff") + strokes(k)}
    out["L01"] = {"rc": rcs["L01"], "texts": texts("L01")}
    for k in ("I01", "I02"):
        out[k] = {"rc": rcs[k], "lines": lines_printed(k),
                  "marked": len(mag(k))}
    for k in ("K01", "K01ref"):
        p = os.path.join(pdir, k + ".svg")
        els = svg_layer.svg_elements(p) if os.path.exists(p) else []
        # The refline: a horizontal two-point stroke across the plot.
        flat = [{"stroke": e["stroke"], "stroke_width": e["stroke_width"],
                 "points": e["points"]} for e in els
                if e["kind"] in ("line", "path") and len(e["points"]) == 2
                and e["points"][0][1] == e["points"][1][1]]
        out[k] = {"rc": rcs[k], "lines": lines_printed(k), "flat": flat,
                  "marker_fill": sorted({e["fill"] for e in els
                                         if e["kind"] == "circle"})}
    out["X01"] = {"rc": rcs["X01"], "texts": texts("X01"),
                  "lines": lines_printed("X01")}

if mf_only in ("", "S3B6"):
    for k in ["K%02d" % i for i in range(2, 14)]:
        out[k] = {"rc": rcs[k], "lines": lines_printed(k)}
    for k in ["X%02d" % i for i in range(2, 16)]:
        out[k] = {"rc": rcs[k], "texts": texts(k),
                  "lines": lines_printed(k)}

if mf_only in ("", "S3B8"):
    for k in ["K%02d" % i for i in range(14, 53)] + [
            "K35a", "K48a", "K49a", "K51a", "K52a"]:
        if k in rcs:
            out[k] = {"rc": rcs[k], "lines": lines_printed(k)}

if mf_only in ("", "S3B14"):
    for k in rcs:
        if k.startswith("S14"):
            out[k] = {"rc": rcs[k], "lines": lines_printed(k)}

if mf_only in ("", "S3B18"):
    for k in rcs:
        if k.startswith("S18"):
            out[k] = {"rc": rcs[k], "lines": lines_printed(k)}

with open(dest, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, sort_keys=True)
    fh.write("\n")
print("wrote", dest)
end
