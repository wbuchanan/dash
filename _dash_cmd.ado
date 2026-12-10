*! _dash_cmd.ado -- WP-54 TR-54.1: the entry program of dash's command
*! forms, _dash_cmd, and its helpers.  The command forms are histogram,
*! kdensity, lowess and lpoly drawn as Stata's commands draw them (a
*! command-only option asks for that picture, M4) and the distribution
*! commands.  Stata loads this file for the name _dash_cmd alone, so a
*! caller in another file reaches every program here through it:
*! `_dash_cmd split <command>' is _dash_cmd_split.
*! _dash_require_cmd_mata is the guard of dash_cmd.mata, as
*! _dash_require_mata (dash.ado) is of dash_parse.mata.
// ================================================================
// _dash_cmd split <command>   -- the command's own options parted from
//                                twoway's (WP-54 TR-54.2)
// _dash_cmd <key><rest>       -- a command form parsed (WP-54 TR-54.5)
// ================================================================
// The first word is never the user's text: dash.ado writes it.  Not
// rclass: the split runs before the plot is read, and the user's r() must
// reach the plot's if expression as it stands (twoway scatter y x if x >
// r(mean)); a command form's own results are posted by the rclass program
// that parses it (_dash_cmd_run) and pass through here.
//
// A command form is called by _dash_family (dash.ado) as a graph family
// is, and answers in the same hand-over (_dash_stg_put: _gf_key _gf_plot
// _gf_vars _gf_opts _gf_if _gf_in _gf_seg _gf_rest).  Stata's commands of
// this group draw through twoway (cmd_traced_calls_truth.json), so a
// command's grammar hands back that twoway command in _gf_plot, written
// on the command's own variables, and _dash_family runs it through
// twoway's stages: every option the command passes on is read, and
// refused, as twoway reads it.  What makes the plots the command's --
// the page function's columns each layer draws -- rides in the globals
// dash__cm_key, dash__cm_n, dash__cm_b<k> and dash__cm_m<k>
// (dash_cmd.mata _dash_cmd_layer), which _dash_family drops.
// ================================================================
program define _dash_cmd
    version 19
    _dash_require_cmd_mata

    gettoken _dc_key 0 : 0
    if `"`_dc_key'"' == "split" {
        gettoken _dc_cmd 0 : 0
        _dash_cmd_split `_dc_cmd'
        exit
    }
    mata: st_local("_dc_known", strofreal(_dash_cmd_known(st_local("_dc_key"))))
    if !`_dc_known' {
        display as error "dash: internal error: _dash_cmd was asked for a command that does not exist."
        exit 198
    }
    // The grammars of this file, private to it; another key's is a
    // program in memory.
    local _dc_own c_quantile c_histogram c_kdensity
    if !`: list _dc_key in _dc_own' capture program list _dash_cmd_k_`_dc_key'
    else capture
    if _rc {
        display as error "dash: internal error: `_dc_key' has no drawing code yet."
        exit 198
    }
    capture macro drop dash__cm_*
    _dash_cmd_run `_dc_key'`macval(0)'
end

// ================================================================
// _dash_cmd_run <key><rest>  -- one command form read: the refusals every
// command shares, its grammar, the hand-over
// ================================================================
// A || outside quotes and parentheses is refused in Stata's words (M9;
// measured, wp54_command_words_truth.json overlay_bars).  The grammar,
// _dash_cmd_k_<key>, reads the rest as typed in the local 0 of its
// caller's making and leaves the twoway command in the Mata string
// _dash_cmd_ride ("" when it draws nothing) and its layers in dash__cm_*.
// r() on return is the grammar's, and nothing else's.
// ================================================================
program define _dash_cmd_run, rclass
    version 19
    gettoken _dr_key 0 : 0
    local _gf_key `_dr_key'
    local _gf_rest : copy local 0
    mata: _dash_check_utf8(strtrim(st_local("_gf_rest")))
    mata: _dash_graph_overlay(st_local("_gf_rest"), st_local("_gf_key"))
    if "`_go_rc'" != "" {
        mata: _dash_say("err", "", st_local("_go_msg"), "")
        exit `_go_rc'
    }
    mata: _dash_cmd_ride = ""
    capture noisily _dash_cmd_k_`_dr_key' `macval(0)'
    local _dr_rc = _rc
    if `_dr_rc' {
        capture mata: mata drop _dash_cmd_ride
        capture mata: mata drop _dash_cmd_lay
        capture mata: mata drop _dash_cmd_p
        if "$dash__cm_gen" != "" capture drop $dash__cm_gen
        capture macro drop dash__cm_*
        exit `_dr_rc'
    }
    return add
    mata: st_local("_gf_plot", _dash_cmd_ride)
    capture mata: mata drop _dash_cmd_ride
    global dash__cm_key `_dr_key'
    local _gf_vars ""
    local _gf_opts ""
    local _gf_if ""
    local _gf_in ""
    local _gf_seg ""
    mata: _dash_stg_put("_gf_key _gf_plot _gf_vars _gf_opts _gf_if _gf_in _gf_seg _gf_rest")
end

// ================================================================
// _dash_cmd_k_c_quantile  -- quantile's grammar
// ================================================================
// Stata's quantile (quantile.ado; traced, cmd_traced_calls_truth.json
// qu_*): varname [if] [in] [, rlopts() plot() addplot() twoway's options],
// drawn as
//   (scatter Q F, sort ytitle("Quantiles of <label>") xlabel(0(.25)1)
//    xtitle("Fraction of the data") legend(nodraw) <options>)
//   (line L F, sort lstyle(refline) <rlopts>) || <plot> || <addplot>
// with no legend unless plot() or addplot() is typed, under the scheme
// stcolor_alt when the session's is stcolor.  Q, F and L are the page
// function's columns (dash_c_quantile); the plots are written on the
// variable itself, whose rows they are counted from; Q is a new variable
// to Stata, so the y axis is labelled in %9.0g whatever the variable's
// own format (pair qu-if: price's 4,000 is 4000).  Refusals, measured
// (wp54_command_words_truth.json): no variable r(100), a second r(103),
// a weight r(101) -- all -syntax-'s own -- a string variable r(109),
// by() r(191).
// ================================================================
program define _dash_cmd_k_c_quantile, rclass
    version 19
    syntax varname [if] [in] [, *]
    capture confirm numeric variable `varlist'
    if _rc {
        display as error "type mismatch"
        exit 109
    }
    mata: _dash_cmd_take(st_local("options"), "rlopts:rlop plot:plot addplot:addplot by:by")
    if `_ct_n_by' {
        display as error "option by() not allowed"
        exit 191
    }
    local _cq_lab : variable label `varlist'
    if `"`macval(_cq_lab)'"' == "" local _cq_lab `varlist'
    mata: st_local("_cq_y", "Quantiles of " + st_local("_cq_lab"))
    mata: st_local("_cq_def", "ytitle(" + _dash_cmd_cq(st_local("_cq_y")) + ") ylabel(, format(%9.0g))")
    mata: st_local("_cq_def", st_local("_cq_def") + " xlabel(0(.25)1) xtitle(" + _dash_cmd_cq("Fraction of the data") + ")")
    mata: st_local("_cq_ifin", st_local("if") + " " + st_local("in"))
    mata: st_local("_cq_ref", "lstyle(refline) " + st_local("_ct_rlopts"))
    mata: _dash_cmd_ride_two(st_local("varlist"), st_local("_cq_ifin"), st_local("_cq_def"), (st_local("_cq_y"), "Reference"), st_local("_ct_rest"), st_local("_cq_ref"), st_local("_ct_plot"), st_local("_ct_addplot"))
    mata: _dash_cmd_layer(1, "scatter", ("var", st_local("varlist"), "y", "q", "x", "f", "yname", st_local("_cq_y"), "xname", "Fraction of the data"))
    mata: _dash_cmd_layer(2, "line", ("var", st_local("varlist"), "y", "ref", "x", "f", "yname", "Reference", "xname", "Fraction of the data"))
    global dash__cm_n 2
end

// ================================================================
// _dash_cmd_k_c_histogram  -- histogram's grammar
// ================================================================
// Stata's histogram (histogram.ado, read line by line; traced,
// cmd_traced_calls_truth.json h_*): varname [fw] [if] [in] [, discrete
// bins() start() width() density fraction frequency percent kdensity
// normal addlabels horizontal binrescale kdenopts() normopts()
// addlabopts() plot() addplot() by() twoway's options].  The bins are
// Stata's own (twoway__histogram_gen, which also prints the line
// "(bin=8, start=12, width=3.625)"), and the layers are those of
// histogram.ado's twoway call:
//   (histogram v, <type> start() bin()|width() ytitle() xtitle()
//    plotregion(margin(b=0)) <options>)
//   (kdensity v, lstyle(refline) range() area() <kdenopts>)
//   the normal density of the rows' mean and sd, lstyle(refline)
//   each bar's height as a marker label over it, msymbol(none)
//    mlabposition(12) <addlabopts>
// The bars and the kdensity curve are twoway's own layers,
// counted again by twoway's rules after a filter move; over bars of
// counts the curve's area follows the kept rows (area_n).  The normal
// density and the labels are the page function's (dash_c_histogram).  No legend unless
// plot() or addplot() is typed.  Refusals in Stata's words and order.
// ================================================================
program define _dash_cmd_k_c_histogram, rclass
    version 19
    syntax varname(numeric) [fw] [if] [in] [, *]
    if _N == 0 error 2000
    mata: _dash_cmd_take(st_local("options"), "discrete:d! bins:bin start:start width:w density:den! fraction:frac! frequency:freq! percent:percent! kdensity:kden! normal:norm! addlabels:addl! horizontal:hor! binrescale:binrescale! kdenopts:kdenop normopts:normop addlabopts:addlabop plot:plot addplot:addplot by:by?")
    if `_ct_n_discrete' & `_ct_n_bins' {
        display as error "options discrete and bins() may not be combined"
        exit 198
    }
    if `_ct_n_bins' & `_ct_n_width' {
        display as error "options bins() and width() may not be combined"
        exit 198
    }
    local _ch_type ""
    foreach _ch_t in density fraction frequency percent {
        if `_ct_n_`_ch_t'' local _ch_type `_ch_type' `_ch_t'
    }
    if `: word count `_ch_type'' > 1 {
        display as error "options `_ch_type' may not be combined"
        exit 198
    }
    if "`_ch_type'" == "" local _ch_type density
    quietly count `if' `in'
    if r(N) == 0 error 2000
    local _ch_by 0
    if `_ct_n_by' {
        gettoken _ch_byv : _ct_by, parse(" ,")
        if inlist(`"`_ch_byv'"', "", ",") {
            display as error "option by() requires a varlist"
            exit 198
        }
        local _ch_by 1
    }
    local _ch_norm = `_ct_n_normal' | `: length local _ct_normopts'
    local _ch_kden = `_ct_n_kdensity' | `: length local _ct_kdenopts'
    local _ch_labs = `_ct_n_addlabels' | `: length local _ct_addlabopts'
    local _ch_dens "`=cond(`_ch_norm', "normal", "")' `=cond(`_ch_kden', "kdensity", "")'"
    local _ch_dens : list retokenize _ch_dens
    local _ch_s = cond(`: word count `_ch_dens'' != 1, "s", "")
    if `_ch_by' & "`_ch_type'" == "frequency" & "`_ch_dens'" != "" {
        display as error "{p}option frequency may not be combined with the `_ch_dens' and by() option`_ch_s'{p_end}"
        exit 191
    }
    if `_ch_by' & inlist("`_ch_type'", "fraction", "percent") & "`_ch_dens'" != "" & `_ct_n_binrescale' {
        display as error "{p}option {bf:`_ch_type'} may not be combined with the `_ch_dens' and by() option`_ch_s' when {bf:binrescale} is specified{p_end}"
        exit 191
    }
    local _ch_wt ""
    local _ch_wv ""
    if "`weight'" != "" {
        local _ch_wt "[`weight'`exp']"
        // The weight as a column of the page, when it is one variable.
        local _ch_we : subinstr local exp "=" ""
        capture confirm numeric variable `_ch_we'
        if !_rc & `: word count `_ch_we'' == 1 local _ch_wv `_ch_we'
    }
    // Stata's bins and its displayed line.
    local _ch_ho "`=cond(`_ct_n_discrete', "discrete", "")' `_ch_type'"
    if `_ct_n_bins' local _ch_ho `"`_ch_ho' bin(`_ct_bins')"'
    if `_ct_n_start' local _ch_ho `"`_ch_ho' start(`_ct_start')"'
    if `_ct_n_width' local _ch_ho `"`_ch_ho' width(`_ct_width')"'
    local _ch_q = cond(`_ch_by', "quietly", "")
    `_ch_q' twoway__histogram_gen `varlist' `_ch_wt' `if' `in', `_ch_ho' display
    local _ch_min `r(min)'
    local _ch_max `r(max)'
    local _ch_bin `r(bin)'
    local _ch_wid `r(width)'
    local _ch_area `r(area)'
    local _ch_ho `r(type)'
    local _ch_rng "range(`_ch_min' `_ch_max')"
    if `_ct_n_binrescale' & `_ch_by' {
        if `_ct_n_bins' local _ch_ho `_ch_ho' bin(`_ch_bin')
        if `_ct_n_start' local _ch_ho `_ch_ho' start(`_ch_min')
        if `_ct_n_width' local _ch_ho `_ch_ho' width(`_ch_wid')
        if `_ct_n_discrete' local _ch_ho `_ch_ho' discrete
        local _ch_rng ""
    }
    else if !`_ch_by' & !`_ct_n_discrete' & !`_ct_n_width' local _ch_ho `_ch_ho' start(`_ch_min') bin(`_ch_bin')
    else local _ch_ho `_ch_ho' start(`_ch_min') width(`_ch_wid')
    local _ch_ar = cond("`_ch_type'" != "density", "area(`_ch_area')", "")
    local _ch_hz = cond(`_ct_n_horizontal', "horizontal", "")
    return clear

    local _ch_xt : variable label `varlist'
    if `"`macval(_ch_xt)'"' == "" local _ch_xt `varlist'
    local _ch_yt = strupper(substr("`_ch_type'", 1, 1)) + substr("`_ch_type'", 2, .)
    mata: st_local("_ch_g", "ytitle(" + _dash_cmd_cq(st_local(st_local("_ch_hz") == "" ? "_ch_yt" : "_ch_xt")) + ") xtitle(" + _dash_cmd_cq(st_local(st_local("_ch_hz") == "" ? "_ch_xt" : "_ch_yt")) + ")")
    local _ch_g `"`macval(_ch_g)' plotregion(margin(`=cond("`_ch_hz'" == "", "b", "l")'=0))"'

    // The layers, in histogram.ado's order.
    local _ch_k 1
    local _ch_leg ""
    mata: _dash_cmd_lay = ("histogram " + st_local("varlist"), st_local("_ch_ho") + " " + st_local("_ch_hz"), "w")
    mata: _dash_cmd_layer(1, "histogram", ("own", "1"))
    if `_ch_kden' {
        local ++_ch_k
        mata: _dash_cmd_lay = _dash_cmd_lay \ ("kdensity " + st_local("varlist"), "lstyle(refline) " + st_local("_ch_hz") + " " + st_local("_ch_rng") + " " + st_local("_ch_ar") + " " + st_local("_ct_kdenopts"), "w")
        if "`_ch_type'" == "frequency" mata: _dash_cmd_layer(`_ch_k', "kdensity", ("own", "1", "area_n", st_local("_ch_wid")))
        else mata: _dash_cmd_layer(`_ch_k', "kdensity", ("own", "1"))
        local _ch_leg `"`_ch_leg' label(`_ch_k' "kdensity `varlist'")"'
    }
    if `_ch_norm' {
        local ++_ch_k
        mata: _dash_cmd_lay = _dash_cmd_lay \ ("line " + st_local("varlist") + " " + st_local("varlist"), "lstyle(refline) " + st_local("_ct_normopts"), "")
        mata: _dash_cmd_p = ("var", st_local("varlist"), "part", "normal", "kind", st_local("_ch_type"), "width", st_local("_ch_wid"))
        if "`_ch_rng'" != "" mata: _dash_cmd_p = _dash_cmd_p, ("lo", st_local("_ch_min"), "hi", st_local("_ch_max"))
        if "`_ch_wv'" != "" mata: _dash_cmd_p = _dash_cmd_p, ("wvar", st_local("_ch_wv"), "also", st_local("_ch_wv"))
        if "`_ch_hz'" == "" mata: _dash_cmd_p = _dash_cmd_p, ("y", "normal", "x", "gx", "yname", "normal " + st_local("varlist"), "xname", st_local("_ch_xt"))
        else mata: _dash_cmd_p = _dash_cmd_p, ("y", "gx", "x", "normal", "yname", st_local("_ch_xt"), "xname", "normal " + st_local("varlist"))
        mata: _dash_cmd_layer(`_ch_k', "line", _dash_cmd_p)
        capture mata: mata drop _dash_cmd_p
        local _ch_leg `"`_ch_leg' label(`_ch_k' "normal `varlist'")"'
    }
    if `_ch_labs' {
        local ++_ch_k
        local _ch_leg `"`_ch_leg' label(`_ch_k' "`_ch_yt'")"'
        // Each bar's height over it, in %6.4g (twoway_histogram_parse
        // .class), at 12 o'clock, or 3 beside a horizontal bar.
        mata: _dash_cmd_lay = _dash_cmd_lay \ ("scatter " + st_local("varlist") + " " + st_local("varlist"), "msymbol(none) mlabcolor(black) mlabel(" + st_local("varlist") + ") mlabformat(%6.4g) mlabposition(" + (st_local("_ch_hz") == "" ? "12" : "3") + ") " + st_local("_ct_addlabopts"), "")
        mata: _dash_cmd_p = ("var", st_local("varlist"), "part", "labels", "kind", st_local("_ch_type"), "start", st_local("_ch_min"), "width", st_local("_ch_wid"), "bin", st_local("_ch_bin"), "discrete", st_local("_ct_n_discrete"), "pick", "0")
        if "`_ch_rng'" == "" mata: _dash_cmd_p = _dash_cmd_p, ("fit", "1", "tstart", st_local("_ct_start"), "twidth", st_local("_ct_width"), "tbin", st_local("_ct_bins"))
        if "`_ch_wv'" != "" mata: _dash_cmd_p = _dash_cmd_p, ("wvar", st_local("_ch_wv"), "also", st_local("_ch_wv"))
        if "`_ch_hz'" == "" mata: _dash_cmd_p = _dash_cmd_p, ("y", "h", "x", "bx", "yname", st_local("_ch_yt"), "xname", st_local("_ch_xt"))
        else mata: _dash_cmd_p = _dash_cmd_p, ("y", "bx", "x", "h", "yname", st_local("_ch_xt"), "xname", st_local("_ch_yt"))
        mata: _dash_cmd_layer(`_ch_k', "scatter", _dash_cmd_p)
        capture mata: mata drop _dash_cmd_p
    }
    // No legend unless plot() or addplot() is typed; under by() the
    // graph's own legend stands, with Stata's names for the curves.
    local _ch_off = cond(!`_ch_by' & !`: length local _ct_plot' & !`: length local _ct_addplot', "off", "")
    local _ch_g `"`macval(_ch_g)' legend(cols(1) `_ch_leg' `_ch_off')"'
    mata: st_local("_ch_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_ride_of(_dash_cmd_lay, st_local("_ch_ifin"), st_local("_ch_wt"), st_local("_ch_g") + " " + st_local("_ct_rest"), st_local("_ct_plot"), st_local("_ct_addplot"))
    capture mata: mata drop _dash_cmd_lay
    global dash__cm_n `_ch_k'
end

// ================================================================
// _dash_cmd_k_c_kdensity  -- kdensity's grammar
// ================================================================
// Stata's kdensity (kdensity.ado, read line by line; traced,
// cmd_traced_calls_truth.json k_*): varname [if] [in] [fw aw iw] [,
// generate() at() n() width() bwidth() kernel() nograph, the old kernel
// words, normal student() normopts() stopts() plot() addplot() twoway's
// options].  Stata's own command runs first with nograph (D112): its
// refusals, its "(n() set to #)" line, r() and the variables of
// generate() are Stata's.  With nograph typed that is all (D115).  The
// picture is histogram.ado's kin:
//   the density on Stata's grid -- twoway's kdensity over n() points of
//   range() -- title "Kernel density estimate", ytitle "Density", the
//   note "kernel = <name>, bandwidth = <#>"
//   the normal density, and Student's t, of the rows' mean and sd
// with a legend once there is a second curve.  at() draws the density
// at that variable's values (the page function's, dash_c_kdensity, as
// the normal and t curves are).  An iweight is drawn as an aweight
// times the weights' sum (_KDE does not divide by it).  The names
// generate() made go in dash__cm_gen: _dash_family drops them when the
// picture is refused, as Stata leaves none behind then.
// ================================================================
program define _dash_cmd_k_c_kdensity, rclass
    version 19
    syntax varname(numeric) [if] [in] [fw aw iw] [, *]
    local _ck_wt ""
    if "`weight'" != "" local _ck_wt "[`weight'`exp']"
    mata: _dash_cmd_take(st_local("options"), "generate:g at:at n:n width:w bwidth:bw kernel:k nograph:nogr! biweight:bi! cosine:cos! epanechnikov:ep! gaussian:gau! parzen:par! rectangle:rec! triangle:tri! epan2:epan2! normal:nor! student:stu normopts:normop stopts:stop plot:plot addplot:addplot by:by")
    if `_ct_n_by' {
        display as error "option by() not allowed"
        exit 191
    }
    if `_ct_n_nograph' {
        // Stata's command as typed: it draws nothing and refuses what
        // it refuses beside nograph.
        kdensity `varlist' `if' `in' `_ck_wt', `macval(options)'
        return add
        exit
    }
    if `: length local _ct_normopts' local _ct_n_normal 1
    local _ck_df 0
    if `_ct_n_student' {
        capture confirm integer number `_ct_student'
        if _rc {
            display as error "option student() incorrectly specified"
            exit 198
        }
        local _ck_df `_ct_student'
    }
    if `: length local _ct_stopts' & `_ck_df' < 1 {
        display as error "option {bf:student()} is required by option {bf:stopts()}"
        exit 198
    }
    // Stata's command, undrawn: the options that compute.
    local _ck_own ""
    foreach _ck_o in generate at n width bwidth kernel {
        if `_ct_n_`_ck_o'' local _ck_own `"`_ck_own' `_ck_o'(`_ct_`_ck_o'')"'
    }
    foreach _ck_o in biweight cosine epanechnikov gaussian parzen rectangle triangle epan2 {
        if `_ct_n_`_ck_o'' local _ck_own `"`_ck_own' `_ck_o'"'
    }
    tempvar _ck_gx _ck_gd
    if !`_ct_n_generate' & !`_ct_n_at' local _ck_own `"`_ck_own' generate(`_ck_gx' `_ck_gd')"'
    kdensity `varlist' `if' `in' `_ck_wt', `_ck_own' nograph
    local _ck_bw = r(bwidth)
    local _ck_n = r(n)
    local _ck_kern `r(kernel)'
    return add
    if `_ct_n_generate' global dash__cm_gen `_ct_generate'
    // The grid's ends, the range of the curves.
    local _ck_grid `_ck_gx'
    if `_ct_n_at' local _ck_grid `_ct_at'
    else if `: word count `_ct_generate'' == 2 local _ck_grid : word 1 of `_ct_generate'
    quietly summarize `_ck_grid', meanonly
    local _ck_lo `r(min)'
    local _ck_hi `r(max)'
    marksample _ck_use
    quietly count if `_ck_use'
    local _ck_nobs = r(N)
    // The note, as kdensity.ado writes the bandwidth.
    local _ck_bt = string(round(`_ck_bw', 0.0001))
    if `_ck_bt' == 0 local _ck_bt : display %10.3e `_ck_bw'
    else local _ck_bt : display %6.4f `_ck_bw'
    if `_ck_bw' == 0 local _ck_bt 0
    local _ck_xt : variable label `varlist'
    if `"`macval(_ck_xt)'"' == "" local _ck_xt `varlist'
    mata: st_local("_ck_g", "title(" + _dash_cmd_cq("Kernel density estimate") + ") ytitle(" + _dash_cmd_cq("Density") + ") xtitle(" + _dash_cmd_cq(st_local("_ck_xt")) + ") note(" + _dash_cmd_cq("kernel = " + st_local("_ck_kern") + ", bandwidth = " + strtrim(st_local("_ck_bt"))) + ")")

    // The weight a twoway layer takes, and the page function's.
    local _ck_w2 `_ck_wt'
    local _ck_wv ""
    local _ck_area ""
    if "`weight'" != "" {
        local _ck_we : subinstr local exp "=" ""
        capture confirm numeric variable `_ck_we'
        if !_rc & `: word count `_ck_we'' == 1 local _ck_wv `_ck_we'
        if "`weight'" == "iweight" {
            local _ck_w2 "[aweight`exp']"
            tempvar _ck_wx
            quietly generate double `_ck_wx' `exp' if `_ck_use'
            quietly summarize `_ck_wx', meanonly
            local _ck_area "area(`r(sum)')"
        }
    }
    local _ck_wty = cond("`weight'" == "", "", substr("`weight'", 1, 1) + "w")
    local _ck_fix = `_ct_n_width' | `_ct_n_bwidth'

    local _ck_k 1
    local _ck_leg `"label(1 "Kernel density estimate")"'
    if !`_ct_n_at' {
        local _ck_o1 ""
        if `_ck_nobs' local _ck_o1 "n(`_ck_n') range(`_ck_lo' `_ck_hi') kernel(`_ck_kern') `_ck_area'"
        if `_ck_nobs' & `_ck_fix' local _ck_o1 "`_ck_o1' bwidth(`_ck_bw')"
        mata: _dash_cmd_lay = ("kdensity " + st_local("varlist"), st_local("_ck_o1"), "w")
        mata: _dash_cmd_layer(1, "kdensity", ("own", "1"))
    }
    else {
        mata: _dash_cmd_lay = ("line " + st_local("varlist") + " " + st_local("_ct_at"), "", "")
        mata: _dash_cmd_p = ("var", st_local("varlist"), "part", "at", "at", st_local("_ct_at"), "kernel", st_local("_ck_kern"), "wtype", st_local("_ck_wty"), "also", st_local("_ct_at") + " " + st_local("_ck_wv"), "y", "d", "x", "x", "yname", "Kernel density estimate", "xname", st_local("_ck_xt"))
        if "`_ck_wv'" != "" mata: _dash_cmd_p = _dash_cmd_p, ("wvar", st_local("_ck_wv"))
        if `_ck_fix' mata: _dash_cmd_p = _dash_cmd_p, ("bw", st_local("_ck_bw"))
        mata: _dash_cmd_layer(1, "line", _dash_cmd_p)
    }
    foreach _ck_c in normal student {
        if "`_ck_c'" == "normal" & !`_ct_n_normal' continue
        if "`_ck_c'" == "student" & `_ck_df' < 1 continue
        local ++_ck_k
        local _ck_nm = cond("`_ck_c'" == "normal", "Normal density", "t density, df = `_ck_df'")
        mata: _dash_cmd_lay = _dash_cmd_lay \ ("line " + st_local("varlist") + " " + st_local("varlist"), (st_local("_ck_c") == "normal" ? st_local("_ct_normopts") : st_local("_ct_stopts")), "")
        mata: _dash_cmd_p = ("var", st_local("varlist"), "part", "curves", "lo", st_local("_ck_lo"), "hi", st_local("_ck_hi"), "df", st_local("_ck_df"), "wtype", st_local("_ck_wty"), "also", st_local("_ck_wv"), "y", st_local("_ck_c"), "x", "gx", "yname", st_local("_ck_nm"), "xname", st_local("_ck_xt"))
        if "`_ck_wv'" != "" mata: _dash_cmd_p = _dash_cmd_p, ("wvar", st_local("_ck_wv"))
        mata: _dash_cmd_layer(`_ck_k', "line", _dash_cmd_p)
        local _ck_leg `"`_ck_leg' label(`_ck_k' "`_ck_nm'")"'
    }
    capture mata: mata drop _dash_cmd_p
    local _ck_g `"`macval(_ck_g)' legend(cols(1) `_ck_leg')"'
    mata: st_local("_ck_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_ride_of(_dash_cmd_lay, st_local("_ck_ifin"), st_local("_ck_w2"), st_local("_ck_g") + " " + st_local("_ct_rest"), st_local("_ct_plot"), st_local("_ct_addplot"))
    capture mata: mata drop _dash_cmd_lay
    global dash__cm_n `_ck_k'
end

// ================================================================
// _dash_cmd_split <command>  -- which of the typed options are the
// command's own
// ================================================================
// <command> is histogram, kdensity, lowess or lpoly.  In: the Mata string
// _dash_cmd_text, the option text after the command's top-level comma,
// read by value.  Out, by value: the Mata strings _dash_cmd_own (the
// tokens the command's own declarations read, as typed) and
// _dash_cmd_rest (every other token, as typed: a bare "string" keeps its
// quotes); the Mata row vector _dash_cmd_n: the count of own tokens, of
// those that ask for the command's picture, and 1 when every such token's
// drawing code has landed (0 with none).  r() is left as it was.
//
// The method is _dash_contour_split's (dash.ado): each top-level option
// (_dash_opt_tokens) is tried alone against a -syntax- holding the
// command's rows of _dash_cmd_only() (dash_cmd.mata), since the plot
// parser's own -syntax- is full.  A token those declarations refuse --
// an unknown name, a flag given a value -- is twoway's to read or refuse.
// ================================================================
program define _dash_cmd_split
    version 19
    args _cs_cmd

    mata: st_local("_cs_decl", _dash_cmd_decl(st_local("_cs_cmd")))
    mata: _dash_cmd_own = ""
    mata: _dash_cmd_rest = ""
    local _cs_own 0
    local _cs_switch 0
    local _cs_idle 0
    if `"`_cs_decl'"' != "" {
        mata: _dash_cmd_tok = _dash_opt_tokens(regexr(_dash_cmd_text, "^[ ]*,", ""))
        mata: st_local("_cs_n", strofreal(cols(_dash_cmd_tok)))
        mata: st_local("_cs_names", strlower(invtokens(tokens(subinstr(st_local("_cs_decl"), "(string asis)", "")))))
        forvalues _cs_i = 1/`_cs_n' {
            mata: st_local("0", ", " + _dash_cmd_tok[`_cs_i'])
            capture syntax [, `_cs_decl' ]
            if _rc {
                mata: _dash_cmd_rest = _dash_cmd_rest + " " + _dash_cmd_tok[`_cs_i']
                continue
            }
            // The one declaration the token filled names its row.
            local _cs_hit ""
            foreach _cs_o of local _cs_names {
                if `: length local `_cs_o'' local _cs_hit "`_cs_o'"
            }
            if "`_cs_hit'" == "" {
                // an empty token: nothing typed between two blanks
                mata: _dash_cmd_rest = _dash_cmd_rest + " " + _dash_cmd_tok[`_cs_i']
                continue
            }
            mata: _dash_cmd_own = _dash_cmd_own + " " + _dash_cmd_tok[`_cs_i']
            local ++_cs_own
            mata: st_local("_cs_sw", _dash_cmd_row(st_local("_cs_cmd"), st_local("_cs_hit"))[1])
            mata: st_local("_cs_ac", _dash_cmd_row(st_local("_cs_cmd"), st_local("_cs_hit"))[2])
            if "`_cs_sw'" == "1" {
                local ++_cs_switch
                if "`_cs_ac'" != "1" local ++_cs_idle
            }
        }
        mata: mata drop _dash_cmd_tok
    }
    else mata: _dash_cmd_rest = regexr(_dash_cmd_text, "^[ ]*,", "")
    mata: _dash_cmd_own = strtrim(_dash_cmd_own)
    mata: _dash_cmd_rest = strtrim(_dash_cmd_rest)
    mata: _dash_cmd_n = (`_cs_own', `_cs_switch', (`_cs_switch' > 0 & `_cs_idle' == 0))
end

// ================================================================
// _dash_require_cmd_mata -- the command forms' Mata library is in memory,
// or is put back, or the command stops naming the file
// ================================================================
// `mata describe' of every function this file calls is the witness, as in
// _dash_require_mata (dash.ado).  dash's own repair drops every _dash_*()
// function and runs dash_parse.mata alone, and the graph families' guard
// runs that file and its own; the repair here drops them all and runs the
// three, the graph families' when it is found, and only when
// dash_parse.mata and dash_cmd.mata were both found, so that twoway's
// library is never left dropped with no file to load it back from.
// ================================================================
program _dash_require_cmd_mata
    version 19

    // Every Mata function this file calls, named once.
    local _needed _dash_cmd_only _dash_cmd_decl _dash_cmd_row _dash_cmd_known _dash_cmd_take _dash_cmd_layer _dash_cmd_cq _dash_cmd_ride_two _dash_cmd_ride_of

    mata: st_local("_all", invtokens(tokens(st_local("_needed")) :+ "()"))
    quietly capture mata: mata describe `_all'
    if _rc == 0 exit

    // Each file is found as _dash_require_mata finds its own: on the
    // ado-path, else beside dash.ado.
    local _k 0
    foreach _f in dash_parse.mata dash_graph.mata dash_cmd.mata {
        local ++_k
        local _src_`_k' ""
        capture findfile `_f'
        if _rc == 0 {
            local _src_`_k' `"`r(fn)'"'
        }
        else {
            capture findfile dash.ado
            if _rc == 0 {
                local _ado `"`r(fn)'"'
                local _beside = substr(`"`_ado'"', 1, ///
                    strlen(`"`_ado'"') - strlen("dash.ado")) + "`_f'"
                capture confirm file `"`_beside'"'
                if _rc == 0 local _src_`_k' `"`_beside'"'
            }
        }
    }
    local _src_parse `"`_src_1'"'
    local _src_graph `"`_src_2'"'
    local _src_cmd `"`_src_3'"'
    if `"`_src_parse'"' != "" & `"`_src_cmd'"' != "" {
        // A function already defined stops `run' at its definition, so
        // what is there is dropped first; the runs are quiet, so no
        // compiler text is printed.
        capture mata: mata drop _dash_*()
        capture quietly run `"`_src_parse'"'
        if `"`_src_graph'"' != "" capture quietly run `"`_src_graph'"'
        capture quietly run `"`_src_cmd'"'
    }

    local _missing ""
    foreach f of local _needed {
        quietly capture mata: mata describe `f'()
        if _rc != 0 local _missing `"`_missing' `f'()"'
    }
    if `"`_missing'"' != "" {
        display as error "dash: dash's command Mata library could not be loaded."
        display as error "      Missing:`_missing'"
        // The path is shown as text, _asis, never as SMCL.
        if `"`_src_cmd'"' == "" {
            display as error "      dash_cmd.mata is not on the ado-path and " ///
                "not beside dash.ado."
        }
        else if `"`_src_parse'"' == "" {
            display as error "      dash_parse.mata is not on the ado-path and " ///
                "not beside dash.ado."
        }
        else {
            display as error "      dash_cmd.mata was found but did not load completely."
            display as error "      It is an older or damaged copy, loaded from " _asis `"`_src_cmd'"'
        }
        display as error "      Reinstall dash, or run {cmd:dash_setup}."
        exit 198
    }
end
