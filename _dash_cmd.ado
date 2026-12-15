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

    // The key ends at a blank or at the options' comma (dash rvfplot,
    // name(g): a command that takes no variable).
    gettoken _dc_key 0 : 0, parse(" ,")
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
    local _dc_own c_quantile c_histogram c_kdensity c_lowess c_lpoly c_qnorm c_pnorm c_qchi c_pchi c_qqplot c_symplot c_spikeplot c_grmeanby c_dotplot c_gladder c_qladder c_rvfplot c_rvpplot c_lvr2plot c_avplot c_cprplot c_acprplot c_lroc c_lsens c_roctab c_roccomp c_rocplot c_rocregplot c_npgraph c_fracplot c_fp_plot c_avplots c_marginsplot c_estat_coefplot c_estat_waldplot c_ac c_pac c_xcorr c_pergram c_cumsp c_wntestb c_xtline c_fcast_graph c_irf_graph c_irf_cgraph c_irf_ograph c_estat_sbcusum c_estat_aroots c_estat_acplot c_varstable c_vecstable c_bayesfcast_graph c_bayesirf_graph c_bayesirf_cgraph c_bayesirf_ograph c_sts_graph c_sts c_ltable c_stcurve c_stphplot c_stcoxkm c_stintphplot c_stintcoxnp c_estat_gofplot c_estat_phtest c_tabodds c_strate c_stci c_pkexamine c_cchart c_pchart c_rchart c_xchart c_shewhart c_serrbar c_cusum c_screeplot c_scree c_biplot c_cluster_dendrogram c_cluster_tree c_meta_funnelplot c_meta_labbeplot c_meta_galbraithplot c_estat_bubbleplot c_power c_ciwidth c_gsdesign c_gsbounds c_coefpath c_cvplot c_bicplot c_loadingplot c_scoreplot c_cabiplot c_caprojection c_mcaplot c_mcaprojection c_mdsconfig c_mdsshepard c_procoverlay c_tebalance_box c_tebalance_density c_teffects_overlap c_teoverlap c_lateoverlap c_latebal_density c_estat_trendplots c_estat_grangerplot c_estat_atetplot c_estat_aggregation c_estat_effectsplot c_categraph c_irtgraph c_bayesgraph c_bmagraph c_grmap c_meta_forestplot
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
    gettoken _dr_key 0 : 0, parse(" ,")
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
        capture mata: mata drop _dash_cmd_acc
        capture mata: mata drop _dash_cmd_pg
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
// _dash_cmd_k_c_rvfplot <rest>  -- rvfplot after regress or anova (WP-55
// section 55-02): Stata's own command computes the points.
// ================================================================
program define _dash_cmd_k_c_rvfplot, rclass
    version 19
    _dash_cmd_stata_points "rvfplot" "rows" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_rvpplot, _c_lvr2plot, _c_avplot, _c_cprplot,
// _c_acprplot <rest>  -- the other diagnostics after regress or anova
// (WP-55 section 55-03), each Stata's own command through
// _dash_cmd_stata_points: rvpplot's and lvr2plot's points, avplot's
// points, line and note, cprplot's and acprplot's points and line with
// the lowess or mspline curve Stata computed.
// ================================================================
program define _dash_cmd_k_c_rvpplot, rclass
    version 19
    _dash_cmd_stata_points "rvpplot" "rows" `macval(0)'
    return add
end

program define _dash_cmd_k_c_lvr2plot, rclass
    version 19
    _dash_cmd_stata_points "lvr2plot" "rows" `macval(0)'
    return add
end

program define _dash_cmd_k_c_avplot, rclass
    version 19
    _dash_cmd_stata_points "avplot" "rows" `macval(0)'
    return add
end

// _dash_cmd_k_c_marginsplot, _c_estat_coefplot, _c_estat_waldplot <rest>
// -- the margins Stata computed (WP-55 55-08) and the coefficient and
// convergence plots after sqreg and ivqregress (55-10, D121: Stata's
// own estat chooses by e(cmd)), through _dash_cmd_stata_points.
program define _dash_cmd_k_c_marginsplot, rclass
    version 19
    _dash_cmd_stata_points "marginsplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_coefplot, rclass
    version 19
    _dash_cmd_stata_points "estat coefplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_waldplot, rclass
    version 19
    _dash_cmd_stata_points "estat waldplot" "" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_ac, _c_pac, _c_xcorr, _c_pergram, _c_cumsp, _c_wntestb,
// _c_xtline <rest>  -- the correlograms, the periodogram, the cumulative
// spectral distribution, the white-noise test's plot and the panel
// lines of tsset or xtset data (WP-56 section 56-02, A-74), each
// Stata's own command through _dash_cmd_stata_points: its refusals
// (data not tsset, gaps, several panels), its table and its r() are
// Stata's; generate() makes Stata's variable.
// ================================================================
program define _dash_cmd_k_c_ac, rclass
    version 19
    _dash_cmd_stata_points "ac" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_pac, rclass
    version 19
    _dash_cmd_stata_points "pac" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_xcorr, rclass
    version 19
    _dash_cmd_stata_points "xcorr" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_pergram, rclass
    version 19
    _dash_cmd_stata_points "pergram" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_cumsp, rclass
    version 19
    _dash_cmd_stata_points "cumsp" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_wntestb, rclass
    version 19
    _dash_cmd_stata_points "wntestb" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_xtline, rclass
    version 19
    _dash_cmd_stata_points "xtline" "" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_fcast_graph, _c_irf_graph, _c_irf_cgraph, _c_irf_ograph,
// _c_estat_sbcusum, _c_estat_aroots, _c_estat_acplot, _c_varstable,
// _c_vecstable, _c_bayesfcast_graph, _c_bayesirf_graph,
// _c_bayesirf_cgraph, _c_bayesirf_ograph <rest>  --
// the graphs after var, svar, vec, arima, lpirf and their Bayesian
// twins (WP-56 section 56-03, A-74): forecasts, impulse-response
// functions from the active irf file (D126: dash does not read the
// file), the cusum plot, and the root plots, each Stata's own command
// through _dash_cmd_stata_points.  varstable and vecstable draw with
// graph only (D127; bayesvarstable draws nothing): without it Stata's table
// prints and nothing is drawn.  irf graph, individual: a graph a
// panel, named as D119 names several.
// ================================================================
program define _dash_cmd_k_c_sts_graph, rclass
    version 19
    _dash_cmd_stata_points "sts graph" "count" `macval(0)'
    return add
end

// sts alone draws as sts graph does (T-56.9); another subcommand of
// sts (list, test, generate) draws no graph.
program define _dash_cmd_k_c_sts, rclass
    version 19
    gettoken _ds_w : 0, parse(" ,")
    if !inlist(`"`macval(_ds_w)'"', "", ",", "if", "in") {
        display as error "dash: sts `macval(_ds_w)' draws no graph; dash takes sts and sts graph."
        exit 198
    }
    _dash_cmd_stata_points "sts graph" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_fcast_graph, rclass
    version 19
    _dash_cmd_stata_points "fcast graph" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_irf_graph, rclass
    version 19
    _dash_cmd_stata_points "irf graph" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_irf_cgraph, rclass
    version 19
    _dash_cmd_stata_points "irf cgraph" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_irf_ograph, rclass
    version 19
    _dash_cmd_stata_points "irf ograph" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_sbcusum, rclass
    version 19
    _dash_cmd_stata_points "estat sbcusum" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_aroots, rclass
    version 19
    _dash_cmd_stata_points "estat aroots" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_acplot, rclass
    version 19
    _dash_cmd_stata_points "estat acplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_varstable, rclass
    version 19
    _dash_cmd_stata_points "varstable" "graph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_vecstable, rclass
    version 19
    _dash_cmd_stata_points "vecstable" "graph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_bayesfcast_graph, rclass
    version 19
    _dash_cmd_stata_points "bayesfcast graph" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_bayesirf_graph, rclass
    version 19
    _dash_cmd_stata_points "bayesirf graph" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_bayesirf_cgraph, rclass
    version 19
    _dash_cmd_stata_points "bayesirf cgraph" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_bayesirf_ograph, rclass
    version 19
    _dash_cmd_stata_points "bayesirf ograph" "" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_biplot, _c_cluster_dendrogram, _c_cluster_tree,
// _c_meta_funnelplot, _c_power, _c_ciwidth, _c_gsdesign, _c_gsbounds,
// _c_coefpath, _c_cvplot, _c_bicplot, _c_loadingplot, _c_scoreplot
// <rest>  -- the commands the route's fixes of WP-57 section 57-02
// (A-82) are proved on, each Stata's own command through
// _dash_cmd_stata_points: paired-coordinate plots (biplot's arrows, the
// dendrogram's segments), meta funnelplot's own plot types, the graph's
// options inside graph() (power, ciwidth: without graph nothing is
// drawn) and graphbounds() (gsdesign, gsbounds), the lasso plots'
// name(<name>,) and empty label rule, a graph matrix (loadingplot,
// scoreplot of three components).
// ================================================================
program define _dash_cmd_k_c_biplot, rclass
    version 19
    _dash_cmd_stata_points "biplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_cluster_dendrogram, rclass
    version 19
    _dash_cmd_stata_points "cluster dendrogram" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_cluster_tree, rclass
    version 19
    _dash_cmd_stata_points "cluster tree" "" `macval(0)'
    return add
end

// _dash_cmd_k_c_grmap <rest>  -- grmap (WP-58): one twoway graph of area
// layers, a class of areas a layer, a layer for each of polygon(),
// line(), point(), diagram(), arrow(), label() and scalebar(), and a
// legend of the class ranges.  Not activated, Stata's grmap refuses,
// r(199), and so does this.
program define _dash_cmd_k_c_grmap, rclass
    version 19
    // grmap, activate writes to the user's PERSONAL folder: Stata's
    // own command does that, never dash (WP-58 BR-58.11).
    mata: st_local("_gm_act", strofreal(ustrregexm(st_local("0"), "^[ ]*,[ ]*act(i(v(a(t(e)?)?)?)?)?[ ]*$")))
    if `_gm_act' {
        display as error "dash grmap: dash does not activate grmap; type {bf:grmap, activate} in Stata, once, and dash grmap draws its maps"
        exit 198
    }
    _dash_cmd_stata_points "grmap" "" `macval(0)'
    return add
end

// _dash_cmd_k_c_meta_forestplot <rest>  -- meta forestplot (WP-58): not
// a twoway graph; Stata's own picture of it is read (the flag "svg":
// _dash_cmd_sp_svg), every text, line, marker and diamond at Stata's
// place.  Stata's refusals are its own.
program define _dash_cmd_k_c_meta_forestplot, rclass
    version 19
    _dash_cmd_stata_points "meta forestplot" "svg goff" `macval(0)'
    return add
end

program define _dash_cmd_k_c_meta_funnelplot, rclass
    version 19
    _dash_cmd_stata_points "meta funnelplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_meta_labbeplot, rclass
    version 19
    _dash_cmd_stata_points "meta labbeplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_meta_galbraithplot, rclass
    version 19
    _dash_cmd_stata_points "meta galbraithplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_bubbleplot, rclass
    version 19
    _dash_cmd_stata_points "estat bubbleplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_power, rclass
    version 19
    _dash_cmd_stata_points "power" "graph ingraph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_ciwidth, rclass
    version 19
    _dash_cmd_stata_points "ciwidth" "graph ingraph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_gsdesign, rclass
    version 19
    _dash_cmd_stata_points "gsdesign" "graph inbounds" `macval(0)'
    return add
end

program define _dash_cmd_k_c_gsbounds, rclass
    version 19
    _dash_cmd_stata_points "gsbounds" "graph inbounds" `macval(0)'
    return add
end

program define _dash_cmd_k_c_coefpath, rclass
    version 19
    _dash_cmd_stata_points "coefpath" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_cvplot, rclass
    version 19
    _dash_cmd_stata_points "cvplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_bicplot, rclass
    version 19
    _dash_cmd_stata_points "bicplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_loadingplot, rclass
    version 19
    _dash_cmd_stata_points "loadingplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_scoreplot, rclass
    version 19
    _dash_cmd_stata_points "scoreplot" "" `macval(0)'
    return add
end

// ----------------------------------------------------------------
// _dash_cmd_k_c_cabiplot, _c_caprojection, _c_mcaplot, _c_mcaprojection,
// _c_mdsconfig, _c_mdsshepard, _c_procoverlay <rest>  (WP-57 57-04):
// the plots after ca, mca, mds and procrustes, each Stata's own command
// read on the stored-points route: labelled scatters, alone, as a graph
// combine of panels (caprojection, mcaplot, mcaprojection) or as a by()
// graph (mdsshepard, separate).
// ----------------------------------------------------------------
program define _dash_cmd_k_c_cabiplot, rclass
    version 19
    _dash_cmd_stata_points "cabiplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_caprojection, rclass
    version 19
    _dash_cmd_stata_points "caprojection" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_mcaplot, rclass
    version 19
    _dash_cmd_stata_points "mcaplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_mcaprojection, rclass
    version 19
    _dash_cmd_stata_points "mcaprojection" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_mdsconfig, rclass
    version 19
    _dash_cmd_stata_points "mdsconfig" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_mdsshepard, rclass
    version 19
    _dash_cmd_stata_points "mdsshepard" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_procoverlay, rclass
    version 19
    _dash_cmd_stata_points "procoverlay" "" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_cchart, _c_pchart, _c_rchart, _c_xchart, _c_serrbar,
// _c_cusum, _c_screeplot <rest>  -- the control charts, the standard
// error bar chart, the cusum plot and the scree plot (WP-57 section
// 57-02, A-81): each Stata's own command through
// _dash_cmd_stata_points.  Stata's refusals as measured
// (test/fixtures/mvqc_cases_truth.json): cchart with if or in r(101),
// pchart with generate() r(198), cusum on a variable that is not 0/1
// r(459), by() r(191), a second command after || r(198), screeplot
// with no estimates r(301).
// ================================================================
program define _dash_cmd_k_c_cchart, rclass
    version 19
    _dash_cmd_stata_points "cchart" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_pchart, rclass
    version 19
    _dash_cmd_stata_points "pchart" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_rchart, rclass
    version 19
    _dash_cmd_stata_points "rchart" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_xchart, rclass
    version 19
    _dash_cmd_stata_points "xchart" "count" `macval(0)'
    return add
end

// (shewhart: Stata's X-bar chart over its R chart, a combined graph
// of two panels read onto the panel grid; WP-57 57-03.)
program define _dash_cmd_k_c_shewhart, rclass
    version 19
    _dash_cmd_stata_points "shewhart" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_serrbar, rclass
    version 19
    _dash_cmd_stata_points "serrbar" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_cusum, rclass
    version 19
    _dash_cmd_stata_points "cusum" "count" `macval(0)'
    return add
end

program define _dash_cmd_k_c_screeplot, rclass
    version 19
    _dash_cmd_stata_points "screeplot" "" `macval(0)'
    return add
end

// (scree is Stata's second name of screeplot.)
program define _dash_cmd_k_c_scree, rclass
    version 19
    _dash_cmd_stata_points "scree" "" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_ltable, _c_stcurve, _c_stphplot, _c_stcoxkm,
// _c_stintphplot, _c_stintcoxnp, _c_estat_gofplot, _c_estat_phtest,
// _c_tabodds, _c_strate, _c_stci, _c_pkexamine <rest>  -- the other
// survival and epidemiology graphs (WP-56 section 56-06, A-74, D128):
// each Stata's own command through _dash_cmd_stata_points.  ltable,
// strate, stci and pkexamine draw with graph only, tabodds with graph
// or ciplot, estat phtest with plot() only (D127): without it Stata's
// output prints and nothing is drawn.
// ================================================================
program define _dash_cmd_k_c_ltable, rclass
    version 19
    _dash_cmd_stata_points "ltable" "graph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_stcurve, rclass
    version 19
    _dash_cmd_stata_points "stcurve" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_stphplot, rclass
    version 19
    _dash_cmd_stata_points "stphplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_stcoxkm, rclass
    version 19
    _dash_cmd_stata_points "stcoxkm" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_stintphplot, rclass
    version 19
    _dash_cmd_stata_points "stintphplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_stintcoxnp, rclass
    version 19
    _dash_cmd_stata_points "stintcoxnp" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_gofplot, rclass
    version 19
    _dash_cmd_stata_points "estat gofplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_phtest, rclass
    version 19
    _dash_cmd_stata_points "estat phtest" "plotvar" `macval(0)'
    return add
end

program define _dash_cmd_k_c_tabodds, rclass
    version 19
    _dash_cmd_stata_points "tabodds" "graph ciplot" `macval(0)'
    return add
end

program define _dash_cmd_k_c_strate, rclass
    version 19
    _dash_cmd_stata_points "strate" "graph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_stci, rclass
    version 19
    _dash_cmd_stata_points "stci" "graph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_pkexamine, rclass
    version 19
    _dash_cmd_stata_points "pkexamine" "graph" `macval(0)'
    return add
end

program define _dash_cmd_k_c_avplots, rclass
    version 19
    _dash_cmd_stata_points "avplots" "rows" `macval(0)'
    return add
end

program define _dash_cmd_k_c_cprplot, rclass
    version 19
    _dash_cmd_stata_points "cprplot" "ids" `macval(0)'
    return add
end

program define _dash_cmd_k_c_acprplot, rclass
    version 19
    _dash_cmd_stata_points "acprplot" "ids" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_lroc, _dash_cmd_k_c_lsens <rest>  -- the ROC curve and
// the sensitivity and specificity curves after logistic, logit, probit
// or ivprobit (WP-55 section 55-05), each Stata's own command through
// _dash_cmd_stata_points.  What Stata prints is Stata's (D120); with
// nograph nothing is drawn (D117).  lsens's genprob(), gensens() and
// genspec() create Stata's variables; Stata's lsens leaves the data in
// another order, and the route puts the rows back.
// ================================================================
program define _dash_cmd_k_c_lroc, rclass
    version 19
    _dash_cmd_stata_points "lroc" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_lsens, rclass
    version 19
    _dash_cmd_stata_points "lsens" "sort" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_roctab, _dash_cmd_k_c_roccomp <rest>  -- the ROC curve of
// a classification variable and the curves of several, or of one by
// group (WP-55 section 55-05, A-72).  Stata's own command is run as
// typed: its table, its refusals and its r() are Stata's.  Without
// graph nothing is drawn (D117).  With graph the picture is Stata's
// graph (_dash_cmd_stata_points) and each curve is counted by the
// page, from the rows, so a filter moves it (_dash_cmd_sp_roc).
// ================================================================
program define _dash_cmd_k_c_roctab, rclass
    version 19
    _dash_cmd_stata_points "roctab" "roc" `macval(0)'
    return add
end

program define _dash_cmd_k_c_roccomp, rclass
    version 19
    _dash_cmd_stata_points "roccomp" "roc" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_k_c_rocplot, _c_rocregplot, _c_npgraph, _c_fracplot,
// _c_fp_plot <rest>  -- the fitted ROC curve after rocfit and after
// rocreg, the mean function after npregress kernel, and the
// fractional-polynomial component plots after fracpoly or mfp and
// after fp (WP-55 sections 55-06, 55-07): each Stata's own command
// through _dash_cmd_stata_points, every layer its stored points.
// ================================================================
program define _dash_cmd_k_c_rocplot, rclass
    version 19
    _dash_cmd_stata_points "rocplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_rocregplot, rclass
    version 19
    _dash_cmd_stata_points "rocregplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_npgraph, rclass
    version 19
    _dash_cmd_stata_points "npgraph" "ids" `macval(0)'
    return add
end

program define _dash_cmd_k_c_fracplot, rclass
    version 19
    _dash_cmd_stata_points "fracplot" "ids" `macval(0)'
    return add
end

program define _dash_cmd_k_c_fp_plot, rclass
    version 19
    _dash_cmd_stata_points "fp plot" "" `macval(0)'
    return add
end

// ================================================================
// _dash_cmd_roc_parse "<by>" <varlist [if] [in] [fweight]>  -- what
// roctab or roccomp was typed on, into s(): ref, cls (the
// classification variables), ifexp (the if expression), in, wvar (a
// frequency weight that is a variable) or wbad (one that is not), and,
// with <by> one variable, by, bystr (1 a string), byfloat (1 a float)
// and levels (its values in the sample).  s() is empty when the text
// is not such a command: Stata's own command refuses it.
// D122: a group of <by> whose reference variable holds one outcome
// only is refused here (198) -- Stata's roccomp never returns on it.
// ================================================================
program define _dash_cmd_roc_parse, sclass
    version 19
    gettoken _rp_by 0 : 0
    sreturn clear
    capture syntax varlist(min=2 numeric) [if] [in] [fweight]
    if _rc exit
    marksample _rp_touse
    gettoken _rp_ref _rp_cls : varlist
    local _rp_w ""
    local _rp_bad ""
    if "`weight'" != "" {
        mata: st_local("_rp_w", strtrim(substr(strtrim(st_local("exp")), 2, .)))
        capture confirm numeric variable `_rp_w'
        if _rc local _rp_bad 1
        else unab _rp_w : `_rp_w'
    }
    local _rp_lv ""
    local _rp_str 0
    local _rp_flt 0
    if `"`_rp_by'"' != "" {
        capture unab _rp_by : `_rp_by', max(1)
        if _rc {
            sreturn clear
            exit
        }
        markout `_rp_touse' `_rp_by', strok
        capture confirm numeric variable `_rp_by'
        local _rp_str = _rc != 0
        local _rp_flt = "`: type `_rp_by''" == "float"
        quietly levelsof `_rp_by' if `_rp_touse', local(_rp_lv)
        foreach _rp_l of local _rp_lv {
            if `_rp_str' local _rp_c `_rp_by' == `"`_rp_l'"'
            else if `_rp_flt' local _rp_c `_rp_by' == float(`_rp_l')
            else local _rp_c `_rp_by' == `_rp_l'
            quietly summarize `_rp_ref' if `_rp_touse' & `_rp_c', meanonly
            if r(min) == r(max) {
                mata: _dash_say("err", "dash: roccomp: group ", st_local("_rp_l"), " of `_rp_by' holds one outcome only")
                exit 198
            }
        }
    }
    mata: st_local("_rp_if", strtrim(substr(strtrim(st_local("if")), 3, .)))
    sreturn local ref `_rp_ref'
    sreturn local cls `_rp_cls'
    sreturn local ifexp `"`macval(_rp_if)'"'
    sreturn local in `"`in'"'
    sreturn local wvar `_rp_w'
    sreturn local wbad `_rp_bad'
    sreturn local by `_rp_by'
    sreturn local bystr `_rp_str'
    sreturn local byfloat `_rp_flt'
    sreturn local levels `"`macval(_rp_lv)'"'
end

// ================================================================
// _dash_cmd_stata_points "<command>" "<flags>" <rest as typed>  -- a graph Stata's
// own command draws from a fitted model, read from that command's graph
// (WP-55 TR-55.3, M8, A-68)
// ================================================================
// dash fits nothing.  <command> is the command's word or words ("fp
// plot"), in quotes.  Stata's command is run as typed with -nodraw- and a
// temporary name(), after the caller's r() is put back (A-69: dash.ado
// holds it at dash's first line); what it prints is Stata's (D120) and a
// refusal is Stata's message and return code (TR-55.7).  dash's own
// name(), saving() and nodraw are kept from it (_dash_cmd_sp_part) and
// go to dash's own stages.  Then the graph object is read: its family
// (twoway here; a by() or combined graph has no route yet), the twoway
// command it was drawn by, the axis titles, and for each plot its type,
// its serset and the places of its variables in it.  Each serset is read
// in a frame of its own, so the data in memory, their sort order and
// e() are as they were.  The plots after the command's own -- those of
// addplot() and plot(), counted by twoway itself -- are twoway plots on
// the data and are drawn as such.
// Handed back as every command form's is: the twoway command in
// _dash_cmd_ride (_dash_cmd_sp_ride) and each of the command's layers in
// dash__cm_* with its points (_dash_cmd_sp_layer).  r() is what Stata's
// command returned.
// With nograph typed Stata's command is run as typed, nothing is drawn
// and one note says so (D117).  <flags>: "sort" for a command that
// loses the data's order (lsens): the rows are put back as they were.
// "rows" for a command whose points are one an observation in the
// data's order (measured, T-55.7): they are marked for D118.
// "ids" for a command whose points Stata stores sorted (cprplot,
// acprplot, npgraph, fracplot): Stata's command is given a marker label
// of the observations' numbers, a temporary variable, so its graph
// holds each point's observation; the points are stored in the data's
// order and marked as "rows" marks them (D118), and the label is taken
// out of the command dash draws.  Not when a marker label was typed.
// "roc" for roctab and roccomp: the same holds when graph is not typed;
// a by() group of one outcome is refused before Stata is called
// (_dash_cmd_roc_parse, D122); each curve is made a layer the page
// counts (_dash_cmd_sp_roc), but a graph of panels (separate), which
// is drawn from Stata's points on the panel grid.
// "graph" for a command that draws with graph only (varstable): without
// it Stata's command is run as typed and nothing is drawn.
// "ciplot" beside it for tabodds, which draws with ciplot too;
// "plotvar" for estat phtest, which draws with plot(<variable>) only
// (its plot() names a variable, never a plot to add).
// ================================================================
// _dash_cmd_count "<command>" <n> <the command's own text>  -- mark the
// plots of sts graph, ac, pac or xcorr (WP-56 56-07, D124), or of a
// control chart, serrbar or cusum (WP-57 57-08, D132:
// _dash_cmd_count_qc), that the page can count again
// under a filter, for _dash_cmd_stata_points: n is
// the count of the command's own plots, read into _dash_cmd_sp_pl, and
// $dash__sp_line the graph's command.  The text is read as the command
// reads it: the rows (st's; the series' own), by()'s groups, the level,
// the lags.  An error here leaves every plot Stata's stored points.
program define _dash_cmd_count
    version 19
    gettoken _cc_cmd 0 : 0
    gettoken _cc_n 0 : 0
    if inlist(`"`_cc_cmd'"', "cchart", "pchart", "rchart", "xchart", "serrbar", "cusum", "shewhart1", "shewhart2") {
        _dash_cmd_count_qc "`_cc_cmd'" `_cc_n' `macval(0)'
        exit
    }
    if `"`_cc_cmd'"' == "sts graph" {
        syntax [if] [in] [, by(varlist numeric) LEVel(cilevel) TMIn(real -1e300) TMAx(real 1e300) noORIgin *]
        marksample _cc_use
        quietly replace `_cc_use' = 0 if _st != 1
        if "`by'" != "" markout `_cc_use' `by'
        local _cc_w : char _dta[st_wv]
        mata: st_local("_cc_if", strtrim(st_local("if") + " " + st_local("in")))
        mata: _dash_cmd_sp_count_sts(`_cc_n', st_global("dash__sp_line"), "`_cc_use'", "`by'", "`_cc_w'", `level', `tmin', `tmax', "`origin'" != "", st_local("_cc_if"))
        exit
    }
    syntax varlist(ts numeric min=1 max=2) [if] [in] [, LAGs(integer -1) LEVel(cilevel) yw *]
    marksample _cc_use
    quietly tsset
    if "`r(panelvar)'" != "" exit
    local _cc_tv `r(timevar)'
    local _cc_d = r(tdelta)
    if `lags' < 1 local lags .
    tempvar _cc_a _cc_b _cc_t
    gettoken _cc_one _cc_two : varlist
    quietly generate double `_cc_a' = `_cc_one' if `_cc_use'
    local _cc_sv `_cc_a'
    if "`_cc_two'" != "" {
        quietly generate double `_cc_b' = `_cc_two' if `_cc_use'
        local _cc_sv `_cc_a' `_cc_b'
    }
    quietly generate double `_cc_t' = `_cc_tv'
    mata: _dash_cmd_sp_count_ts("`_cc_cmd'", `_cc_n', "`_cc_sv'", "`_cc_t'", `_cc_d', `lags', `level', "`yw'" != "")
end

// _dash_cmd_count_qc "<command>" <n> <the command's own text>  -- the
// same for the control charts, serrbar and cusum (WP-57 57-08, D132):
// the variables, the rows and the numbers typed, as the command reads
// them, for the page function dash_c_qc.  "shewhart1" is shewhart's
// chart of the averages, "shewhart2" its chart of the ranges.  An
// option typed in a way this does not read leaves the page's numbers
// other than Stata's, and the renderer then keeps Stata's points.
program define _dash_cmd_count_qc
    version 19
    gettoken _cq_cmd 0 : 0
    gettoken _cq_n 0 : 0
    local _cq_set ""
    if "`_cq_cmd'" == "cchart" {
        syntax varlist(numeric min=2 max=2) [, *]
        local _cq_kind c
        local _cq_keys var `: word 1 of `varlist'' xv `: word 2 of `varlist''
    }
    else if "`_cq_cmd'" == "pchart" {
        syntax varlist(numeric min=3 max=3) [, STAbilized *]
        local _cq_kind p
        local _cq_keys var `: word 1 of `varlist'' xv `: word 2 of `varlist'' nv `: word 3 of `varlist''
        if "`stabilized'" != "" local _cq_keys `_cq_keys' stab 1
    }
    else if "`_cq_cmd'" == "serrbar" {
        syntax varlist(numeric min=3 max=3) [if] [in] [, SCale(string) *]
        local _cq_kind serr
        local _cq_keys var `: word 1 of `varlist'' sv `: word 2 of `varlist'' xv `: word 3 of `varlist''
        capture confirm number `scale'
        if !_rc local _cq_keys `_cq_keys' scale `scale'
    }
    else if "`_cq_cmd'" == "cusum" {
        syntax varlist(numeric min=2 max=2) [if] [in] [, YFit(varname numeric) *]
        local _cq_kind cusum
        local _cq_keys var `: word 1 of `varlist'' xv `: word 2 of `varlist''
        if "`yfit'" != "" local _cq_keys `_cq_keys' yfit `yfit'
    }
    else {
        syntax varlist(numeric min=2 max=25) [if] [in] [, STd(string) MEan(string) LOwer(string) UPper(string) *]
        local _cq_kind = cond(inlist("`_cq_cmd'", "rchart", "shewhart2"), "r", "x")
        local _cq_keys var `: word 1 of `varlist''
        local _cq_set `varlist'
        local _cq_opts std
        if "`_cq_kind'" == "x" local _cq_opts std mean lower upper
        foreach _cq_o of local _cq_opts {
            capture confirm number ``_cq_o''
            if !_rc local _cq_keys `_cq_keys' `_cq_o' ``_cq_o''
        }
    }
    marksample _cq_use
    if "`yfit'" != "" markout `_cq_use' `yfit'
    tempvar _cq_tv
    quietly generate double `_cq_tv' = _n if `_cq_use'
    mata: _dash_cmd_sp_count_qc(`_cq_n', "`_cq_kind'", st_local("_cq_keys"), st_local("_cq_set"), invtokens(tokens(st_local("varlist") + " " + st_local("yfit"))), "`_cq_tv'")
end

program define _dash_cmd_stata_points, rclass
    version 19
    gettoken _sp_cmd 0 : 0, parse(" ,")
    gettoken _sp_flags 0 : 0, parse(" ,")
    mata: _dash_cmd_sp_part(st_local("0"))
    tempname _sp_g _sp_g2 _sp_fr
    local _sp_N = _N
    if `: list posof "sort" in _sp_flags' {
        // The rows' places, to put them back: a temporary variable, the
        // last key of the data's own order.
        local _sp_by : sortedby
        tempvar _sp_at
        quietly generate long `_sp_at' = _n
    }
    local _sp_draw nodraw name(`_sp_g')
    // A command that refuses nodraw (estat trendplots) is run with
    // graphics off, put back as they were once it has run.
    local _sp_goff : list posof "goff" in _sp_flags
    if `_sp_goff' local _sp_draw name(`_sp_g')
    local _sp_why with nograph
    local _sp_idv ""
    if `: list posof "ids" in _sp_flags' {
        mata: st_local("_sp_typed", strofreal(ustrregexm(st_local("_sp_opts"), "(^|[ ,])mlab(e|el)?[ ]*\(")))
        if !`_sp_typed' {
            tempvar _sp_idv
            quietly generate long `_sp_idv' = _n
            local _sp_draw `_sp_draw' mlabel(`_sp_idv')
        }
    }
    local _sp_roc : list posof "roc" in _sp_flags
    if (`_sp_roc' | `: list posof "graph" in _sp_flags') & "`_sp_graph'" == "" & "`_sp_nograph'" == "" {
        local _sp_nograph 1
        local _sp_why without graph
        if `: list posof "ciplot" in _sp_flags' local _sp_why without graph or ciplot
    }
    if `: list posof "plotvar" in _sp_flags' & "`_sp_graph'" == "" & "`_sp_nograph'" == "" {
        local _sp_nograph 1
        local _sp_why without plot()
    }
    // irf graph, individual: Stata names the graphs itself, by iname().
    if "`_sp_indiv'" != "" local _sp_draw nodraw iname(`_sp_g')
    if `_sp_roc' {
        if `: length local _sp_byt' _dash_cmd_roc_parse `"`macval(_sp_byt)'"' `macval(_sp_head)'
    }
    if "`_sp_nograph'" != "" local _sp_draw ""
    // power, ciwidth, gsdesign, gsbounds: nodraw and name() are options
    // of graph() or graphbounds(), not of the command.
    if "`_sp_ing'" == "1" {
        mata: st_local("_sp_opts", subinstr(st_local("_sp_opts"), "@DASHDRAW@", st_local("_sp_draw")))
        local _sp_draw ""
    }
    // BUGS.md 11dec2026: sts graph, risktable(, rowtitle(,
    // justification(left))) -- Stata draws the graph once to find the
    // titles' widths and refuses nodraw ("nodraw may not be combined
    // with options that cause title auto alignment", r(198)).  Such a
    // command is run with graphics off instead, and its member says so
    // ("dash_autoalign" in "risk"): the renderer places the titles.
    local _sp_auto 0
    if "`_sp_cmd'" == "sts graph" & !`_sp_goff' & "`_sp_nograph'" == "" & "`_sp_ing'" != "1" {
        mata: st_local("_sp_j", strofreal(ustrregexm(st_local("_sp_opts"), "risktable.*just[a-z]*[ ]*\(")))
        if `_sp_j' {
            capture quietly `_sp_cmd' `macval(_sp_head)', `macval(_sp_opts)' `_sp_draw'
            if _rc == 198 {
                local _sp_goff 1
                local _sp_auto 1
                local _sp_draw name(`_sp_g')
            }
            capture graph drop `_sp_g'
        }
    }
    capture _return restore _dash_r0, hold
    // (A later graph of several: Stata printed with the first.)
    local _sp_say noisily
    if "$dash__sp_pick" != "" local _sp_say quietly
    if `_sp_goff' {
        local _sp_gfx `c(graphics)'
        set graphics off
    }
    capture `_sp_say' `_sp_cmd' `macval(_sp_head)', `macval(_sp_opts)' `_sp_draw'
    local _sp_rc = _rc
    if `_sp_goff' set graphics `_sp_gfx'
    // r() is Stata's command's: taken before the rows are put back
    // (drop leaves its own r()).
    if !`_sp_rc' return add
    if "`_sp_at'" != "" {
        sort `_sp_by' `_sp_at'
        drop `_sp_at'
    }
    if `_sp_rc' {
        capture graph drop `_sp_g'
        capture graph drop `_sp_g'*
        exit `_sp_rc'
    }
    if "`_sp_nograph'" != "" {
        mata: _dash_say("txt", "(note: dash `_sp_cmd' `_sp_why' draws nothing; ", "Stata's results are in r()", ")")
        exit
    }
    capture noisily {
        // Several graphs from one command (marginsplot, graphdimension()):
        // Stata names them <name>1, <name>2, ... and none <name>.
        quietly graph dir `_sp_g'*
        local _sp_made `r(list)'
        local _sp_all `_sp_g'
        if "`_sp_made'" != "" & !`: list _sp_g in _sp_made' {
            // D119: each is a graph of dash's under Stata's name, the
            // name typed and its number.  This run reads the graph
            // $dash__sp_pick (the first when unset) and leaves the count
            // in $dash__sp_many: dash runs the command once a graph.
            local _sp_all `_sp_made'
            local _sp_several 1
            local _sp_pick 1
            if "$dash__sp_pick" != "" local _sp_pick $dash__sp_pick
            global dash__sp_many : word count `_sp_made'
            if `_sp_pick' > $dash__sp_many {
                display as error "dash: internal error: `_sp_cmd' made $dash__sp_many graphs; graph `_sp_pick' was asked for."
                exit 198
            }
            local _sp_g `_sp_g'`_sp_pick'
            // (A caller that numbers the graphs itself -- bayesgraph, a
            // graph a chain -- gives the number in $dash__sp_sfx.)
            local _sp_sfx `_sp_pick'
            if "$dash__sp_sfx" != "" local _sp_sfx $dash__sp_sfx
            mata: st_local("_sp_own", ustrregexrf(st_local("_sp_own"), "^(.*name[ ]*\([ ]*[A-Za-z_][A-Za-z0-9_]*)", "$1" + st_local("_sp_sfx")))
        }
        else if "$dash__sp_sfx" != "" mata: st_local("_sp_own", ustrregexrf(st_local("_sp_own"), "^(.*name[ ]*\([ ]*[A-Za-z_][A-Za-z0-9_]*)", "$1" + st_global("dash__sp_sfx")))
        local _sp_fam `"`.`_sp_g'.graphfamily'"'
        // A graph that is not twoway's (meta forestplot, the flag
        // "svg"): read below from the picture Stata exports of it.
        if `: list posof "svg" in _sp_flags' local _sp_fam svg
        // A graph of panels is graph combine's when its own command
        // says so, and by()'s otherwise: after a combined graph has been
        // drawn Stata can report a by() graph's family as combine (sts
        // graph, separate after irf cgraph, 11dec2026).
        if inlist(`"`_sp_fam'"', "combine", "by") {
            local _sp_fam by
            if word(`"`.`_sp_g'.command'"', 1) == "combine" local _sp_fam combine
        }
        // A combined graph (avplots): its panels are twoway graphs, read
        // one by one onto dash's panel grid.
        local _sp_nq 1
        // A by() graph (marginsplot, bydimension()) holds its panels the
        // same way; its command is the whole graph's.
        local _sp_grid = inlist(`"`_sp_fam'"', "combine", "by")
        if `_sp_grid' local _sp_nq = `.`_sp_g'.n'
        // A graph matrix (loadingplot, scoreplot of three or more
        // components): read below as dash matrix is, from its serset.
        else if inlist(`"`_sp_fam'"', "matrix", "svg") local _sp_nq 0
        else if `"`_sp_fam'"' != "twoway" {
            display as error "dash: internal error: `_sp_cmd' drew a graph of the family `_sp_fam', which this route does not read."
            exit 198
        }
        // A graph whose command is the plots added to it (teffects
        // overlap, addplot(): Stata adds them to the drawn graph, whose
        // command becomes "addplot <plots> ||"): Stata's command is run
        // again without them, and that graph's command, the added
        // plots after it, is the command read.
        local _sp_base ""
        if `"`_sp_fam'"' == "twoway" & `: length local _sp_add' & word(`"`.`_sp_g'.command'"', 1) == "addplot" {
            tempname _sp_g3
            mata: st_local("_sp_o3", (_sp_c = strpos(st_local("_sp_opts"), "addplot(")) ? substr(st_local("_sp_opts"), 1, _sp_c - 1) + substr(st_local("_sp_opts"), _dash_cmd_sp_scan(st_local("_sp_opts"), _sp_c + 8, "p")[1] + 1, .) : st_local("_sp_opts"))
            capture _return hold _dash_r2
            capture quietly `_sp_cmd' `macval(_sp_head)', `macval(_sp_o3)' nodraw name(`_sp_g3')
            local _sp_rc3 = _rc
            capture _return restore _dash_r2
            if `_sp_rc3' {
                display as error "dash: internal error: `_sp_cmd' without addplot() did not draw (rc `_sp_rc3')."
                exit 198
            }
            local _sp_base `"`.`_sp_g3'.command'"'
            local _sp_base : subinstr local _sp_base "`_sp_g3'" "`_sp_g'", all
            local _sp_base `"`macval(_sp_base)' || `macval(_sp_add)'"'
            capture graph drop `_sp_g3'
        }
        // The plots addplot() and plot() added, counted by twoway.
        local _sp_na 0
        if `: length local _sp_add' {
            quietly twoway `macval(_sp_add)' ||, nodraw name(`_sp_g2')
            forvalues _sp_p = 1/1000 {
                if `"`.`_sp_g2'.plotregion1.plot`_sp_p'.isa'"' == "" continue, break
                local _sp_na `_sp_p'
            }
        }
        capture macro drop dash__cm_*
        global dash__sp_bw ""
        mata: _dash_spts_reset()
        frame create `_sp_fr'
        local _sp_rowsN 0
        if `: list posof "rows" in _sp_flags' local _sp_rowsN `_sp_N'
        local _sp_off 0
        if `"`_sp_fam'"' == "matrix" {
            local _sp_line `"`.`_sp_g'.command'"'
            local _sp_id = `.`_sp_g'.sersets[1].id'
            // (dash_graph.mata is in memory: _dash_graph loaded it.)
            // The serset's series, by name and label, in its order.
            local _sp_sn ""
            forvalues _sp_i = 1/`.`_sp_g'.sersets[1].sers.arrnels' {
                local _sp_sn `_sp_sn' `.`_sp_g'.sersets[1].sers[`_sp_i'].name'
                local _sp_sl`_sp_i' `"`.`_sp_g'.sersets[1].sers[`_sp_i'].label'"'
            }
            mata: _dash_cmd_sp_pl = J(0, 6, "")
            frame `_sp_fr' {
                serset set `_sp_id'
                serset use, clear
                mata: _dash_cmd_sp_mx(st_local("_sp_line"), "`_sp_g'")
            }
            if "`_gb_rc'" != "" & "`_gb_rc'" != "0" {
                mata: _dash_say("err", "", st_local("_gb_msg"), "")
                exit `_gb_rc'
            }
            mata: _dash_cmd_sp_ride(st_local("_sp_line"), "", "", "", "", "", st_local("_sp_own"), 0)
            local _sp_off 1
        }
        if `"`_sp_fam'"' == "svg" {
            tempfile _sp_svg
            // (Exported with graphics off: no window is opened, and
            // the user's setting is put back.)
            local _sp_gfx2 `c(graphics)'
            set graphics off
            capture noisily quietly graph export "`_sp_svg'", as(svg) name(`_sp_g') replace
            local _sp_xrc = _rc
            set graphics `_sp_gfx2'
            if `_sp_xrc' exit `_sp_xrc'
            mata: _dash_cmd_sp_pl = J(0, 6, "")
            // (The graph's own rows: its study labels, for the hover.)
            local _sp_sid .
            capture local _sp_sid = `.`_sp_g'.sersets[1].id'
            frame `_sp_fr' {
                mata: _dash_cmd_sp_rl = J(0, 1, "")
                if `_sp_sid' < . {
                    serset set `_sp_sid'
                    serset use, clear
                    capture confirm string variable _meta_studylabel
                    if !_rc mata: _dash_cmd_sp_rl = st_sdata(., "_meta_studylabel")
                }
                mata: _dash_cmd_sp_svg(st_local("_sp_svg"), _dash_cmd_sp_rl)
            }
            capture mata: mata drop _dash_cmd_sp_rl
            mata: _dash_cmd_sp_ride(st_local("_sp_line"), "", "", "", "", "", st_local("_sp_own"), 0)
            local _sp_off `_sp_n'
        }
        local _sp_cmdline `"`.`_sp_g'.command'"'
        local _sp_byscale ""
        forvalues _sp_q = 1/`_sp_nq' {
            local _sp_gp .`_sp_g'
            if `_sp_grid' local _sp_gp .`_sp_g'.graphs[`_sp_q']
            local _sp_np 0
            // (A plot on a second axis is held by a plot region of its
            // own: plot 2 of irtgraph tif, se is plotregion2's.)
            forvalues _sp_p = 1/1000 {
                local _sp_pr`_sp_p' 0
                forvalues _sp_i = 1/9 {
                    if `"``_sp_gp'.plotregion`_sp_i'.isa'"' == "" continue, break
                    if `"``_sp_gp'.plotregion`_sp_i'.plot`_sp_p'.isa'"' != "" {
                        local _sp_pr`_sp_p' `_sp_i'
                        continue, break
                    }
                }
                if !`_sp_pr`_sp_p'' continue, break
                local _sp_np `_sp_p'
            }
            local _sp_n = `_sp_np' - `_sp_na'
            // A panel that is a box plot (tebalance box: graph box
            // under by()) holds no twoway plot: its boxes are read from
            // its serset (_dash_cmd_sp_box).
            local _sp_isbox 0
            if `_sp_np' == 0 & `_sp_grid' {
                if `"``_sp_gp'.classname'"' == "boxgraph_g" local _sp_isbox 1
            }
            if `_sp_n' < 1 & !`_sp_isbox' {
                display as error "dash: internal error: `_sp_cmd' drew no plot of its own."
                exit 198
            }
            // The axis titles as the graph holds them: each line quoted.
            foreach _sp_a in x y {
                local _sp_t`_sp_a' ""
                local _sp_k 0
                capture local _sp_k = ``_sp_gp'.`_sp_a'axis1.title.text.arrnels'
                forvalues _sp_i = 1/`_sp_k' {
                    local _sp_one `"``_sp_gp'.`_sp_a'axis1.title.text[`_sp_i']'"'
                    mata: st_local("_sp_t`_sp_a'", st_local("_sp_t`_sp_a'") + " " + _dash_cmd_cq(st_local("_sp_one")))
                }
            }
            global dash__sp_off `_sp_off'
            mata: _dash_cmd_sp_pl = J(0, 6, "")
            if `_sp_isbox' {
                // The legend's labels are the whole graph's.
                forvalues _sp_i = 1/100 {
                    local _sp_bl`_sp_i' ""
                    capture local _sp_bl`_sp_i' `"`.`_sp_g'.legend.labels[`_sp_i']'"'
                    if `"`macval(_sp_bl`_sp_i')'"' == "" continue, break
                }
                local _sp_id = ``_sp_gp'.sersets[1].id'
                local _sp_fy ""
                local _sp_fx ""
                frame `_sp_fr' {
                    serset set `_sp_id'
                    serset use, clear
                    mata: _dash_cmd_sp_box()
                }
            }
            forvalues _sp_p = 1/`=cond(`_sp_isbox', 0, `_sp_n')' {
                local _sp_at `_sp_gp'.plotregion`_sp_pr`_sp_p''.plot`_sp_p'
                local _sp_type `"``_sp_at'.type.setting'"'
                local _sp_id = ``_sp_at'.serset.id'
                local _sp_x = ``_sp_at'.xvar'
                local _sp_y = ``_sp_at'.yvar'
                local _sp_y2 .
                capture local _sp_y2 = ``_sp_at'.y2var'
                // A paired-coordinate plot's second x.
                local _sp_x2 .
                if substr(`"`_sp_type'"', 1, 2) == "pc" capture local _sp_x2 = ``_sp_at'.x2var'
                // A scatter drawn by weight: the place of its weights.
                local _sp_wv .
                if `"`_sp_type'"' == "scatter" capture local _sp_wv = ``_sp_at'.wvar'
                if "`_sp_wv'" == "" local _sp_wv .
                // The series that holds each point's observation.
                global dash__sp_idx ""
                if "`_sp_idv'" != "" {
                    local _sp_lv .
                    capture local _sp_lv = ``_sp_at'.lvar'
                    if `_sp_lv' < . {
                        if `"``_sp_at'.serset.sers[`_sp_lv'].name'"' == "`_sp_idv'" global dash__sp_idx `_sp_lv' `_sp_N'
                    }
                }
                // The series of the plot's own marker labels (a
                // scatteri's texts: estat aroots, dlabel).
                global dash__sp_lab ""
                if "${dash__sp_idx}" == "" {
                    local _sp_lv .
                    capture local _sp_lv = ``_sp_at'.lvar'
                    if `_sp_lv' < . {
                        if "`_sp_idv'" == "" | `"``_sp_at'.serset.sers[`_sp_lv'].name'"' != "`_sp_idv'" global dash__sp_lab `_sp_lv'
                    }
                }
                // The series of each label's clock position.
                global dash__sp_pos ""
                if "${dash__sp_lab}" != "" {
                    local _sp_pv .
                    capture local _sp_pv = ``_sp_at'.pvar'
                    if `_sp_pv' < . global dash__sp_pos `_sp_pv'
                }
                local _sp_ny `"``_sp_at'.serset.sers[`_sp_y'].label'"'
                if `"`macval(_sp_ny)'"' == "" local _sp_ny `"``_sp_at'.serset.sers[`_sp_y'].name'"'
                local _sp_nx `"``_sp_at'.serset.sers[`_sp_x'].label'"'
                if `"`macval(_sp_nx)'"' == "" local _sp_nx `"``_sp_at'.serset.sers[`_sp_x'].name'"'
                if `_sp_p' == 1 {
                    local _sp_fy `"``_sp_at'.serset.sers[`_sp_y'].format'"'
                    local _sp_fx `"``_sp_at'.serset.sers[`_sp_x'].format'"'
                }
                // A histogram plot's bars (categraph histogram) are as
                // wide as the plot holds them: the bins' width.
                if `"`_sp_type'"' == "rbar" {
                    local _sp_hw ""
                    capture local _sp_hw = ``_sp_at'.bar_size'
                    if "`_sp_hw'" == "." local _sp_hw ""
                    // (Each plot's own: two chains' histograms, and a
                    // by() panel's, have bins of their own width.)
                    global dash__sp_bw `_sp_hw'
                }
                frame `_sp_fr' {
                    serset set `_sp_id'
                    serset use, clear
                    mata: _dash_cmd_sp_layer(`_sp_p', st_local("_sp_type"), `_sp_x', `_sp_y', `_sp_y2', st_local("_sp_ny"), st_local("_sp_nx"), `_sp_x2', `_sp_wv')
                }
                global dash__sp_bw ""
            }
            global dash__sp_idx ""
            global dash__sp_lab ""
            global dash__sp_pos ""
            local _sp_line `"``_sp_gp'.command'"'
            if `"`_sp_fam'"' == "by" {
                local _sp_line `"`.`_sp_g'.command'"'
                // A line Stata added to this panel alone (estat
                // atetplot: each cohort's first treated period): the
                // panel's own xline() or yline(), as the panel holds it.
                local _sp_k 0
                capture local _sp_k = ``_sp_gp'.plotregion1._xylines.arrnels'
                forvalues _sp_i = 1/`_sp_k' {
                    local _sp_lz = ``_sp_gp'.plotregion1._xylines[`_sp_i'].z'
                    local _sp_lo `"``_sp_gp'.plotregion1._xylines[`_sp_i'].ord.setting'"'
                    if !inlist(`"`_sp_lo'"', "x", "y") continue
                    mata: st_local("_sp_has", strofreal(ustrregexm(st_local("_sp_line"), "(?<![A-Za-z0-9_])" + st_local("_sp_lo") + "line\(")))
                    if `_sp_has' continue
                    local _sp_lx ""
                    if "``_sp_gp'.plotregion1._xylines[`_sp_i'].style.extend_low.istrue'" == "1" local _sp_lx extend
                    local _sp_add `"`_sp_lo'line(`_sp_lz', lpattern(``_sp_gp'.plotregion1._xylines[`_sp_i'].style.linestyle.pattern.stylename') lcolor(``_sp_gp'.plotregion1._xylines[`_sp_i'].style.linestyle.color.stylename') lwidth(``_sp_gp'.plotregion1._xylines[`_sp_i'].style.linestyle.width.stylename') `_sp_lx')"'
                    mata: st_local("_sp_line", _dash_cmd_sp_addopt(st_local("_sp_line"), st_local("_sp_add")))
                }
            }
            // A by() graph's panels on one scale: the scale Stata gave
            // them, as each holds it (categraph histogram, by(): 0 to 2
            // where the bars end at 1.73), written with the first
            // panel's command; panels on scales of their own keep them.
            if `"`_sp_fam'"' == "by" & `_sp_q' == 1 {
                foreach _sp_a in x y {
                    // (A box plot's category axis runs 0 to 100 in
                    // Stata's graph; dash places the boxes itself.)
                    if `_sp_isbox' & "`_sp_a'" == "x" continue
                    local _sp_lo .
                    local _sp_hi .
                    local _sp_same 1
                    capture local _sp_lo = ``_sp_gp'.plotregion1.`_sp_a'scale.curmin'
                    capture local _sp_hi = ``_sp_gp'.plotregion1.`_sp_a'scale.curmax'
                    forvalues _sp_i = 2/`_sp_nq' {
                        capture local _sp_same = `_sp_same' & (`.`_sp_g'.graphs[`_sp_i'].plotregion1.`_sp_a'scale.curmin' == `_sp_lo') & (`.`_sp_g'.graphs[`_sp_i'].plotregion1.`_sp_a'scale.curmax' == `_sp_hi')
                        if _rc local _sp_same 0
                    }
                    if `_sp_same' & `_sp_lo' < . & `_sp_hi' < . local _sp_byscale `"`_sp_byscale' `_sp_a'scale(range(`_sp_lo' `_sp_hi'))"'
                }
            }
            if `"`_sp_fam'"' == "by" & `"`_sp_byscale'"' != "" mata: st_local("_sp_line", _dash_cmd_sp_addopt(st_local("_sp_line"), strtrim(st_local("_sp_byscale"))))
            // graph combine's xcommon and ycommon: the one scale Stata
            // gave the panels, as each panel holds it (estat trendplots:
            // 0 to 10 where the panels' own labels run from 1).
            if `"`_sp_fam'"' == "combine" {
                foreach _sp_a in x y {
                    mata: st_local("_sp_has", strofreal(ustrregexm(st_local("_sp_cmdline"), "(?<![A-Za-z0-9_])" + st_local("_sp_a") + "com(m(o(n)?)?)?(?![A-Za-z0-9_(])")))
                    if !`_sp_has' continue
                    local _sp_lo .
                    local _sp_hi .
                    capture local _sp_lo = ``_sp_gp'.plotregion1.`_sp_a'scale.curmin'
                    capture local _sp_hi = ``_sp_gp'.plotregion1.`_sp_a'scale.curmax'
                    if `_sp_lo' < . & `_sp_hi' < . mata: st_local("_sp_line", _dash_cmd_sp_addopt(st_local("_sp_line"), "`_sp_a'scale(range(`_sp_lo' `_sp_hi'))"))
                }
            }
            if `: length local _sp_base' local _sp_line : copy local _sp_base
            if "`_sp_idv'" != "" local _sp_line : subinstr local _sp_line "mlabel(`_sp_idv')" "", all
            // A box plot's command, written as the twoway command of
            // its boxes' parts with the options Stata's command holds.
            if `_sp_isbox' {
                mata: st_local("_sp_line", "twoway " + st_local("_sp_boxplots") + ((_sp_c = _dash_cmd_sp_scan(st_local("_sp_line"), 1, "c"))[2] == 1 ? " ," + substr(st_local("_sp_line"), _sp_c[1] + 1, .) : " ,") + " " + st_local("_sp_boxopts"))
            }
            // Stata's own titles write a dash as a character code
            // (sts graph: "Kaplan{ch_endash}Meier"), which a graph draws
            // as the character.
            local _sp_line : subinstr local _sp_line "{ch_endash}" "`=ustrunescape("\u2013")'", all
            local _sp_line : subinstr local _sp_line "{ch_emdash}" "`=ustrunescape("\u2014")'", all
            local _sp_drop nodraw name(`_sp_g')
            // xlabel(, valuelabels): the labels are the graph's, by the
            // ticks' values (the last plot's variables are the axes').
            local _sp_vlx ""
            local _sp_vly ""
            mata: st_local("_sp_k", strofreal(strpos(st_local("_sp_line"), "valuelabel") > 0))
            if `_sp_k' {
                foreach _sp_a in x y {
                    local _sp_k 0
                    capture local _sp_k = ``_sp_gp'.`_sp_a'axis1.major.ticks.arrnels'
                    // (A horizontal plot's y axis is its x variable's:
                    // bmagraph varmap's rbar ..., horizontal.)
                    local _sp_b = cond("`_sp_a'" == "x", "y", "x")
                    foreach _sp_w in `_sp_a' `_sp_b' {
                        local _sp_sv = ``_sp_gp'.plotregion`_sp_pr`_sp_n''.plot`_sp_n'.`_sp_w'var'
                        local _sp_any 0
                        local _sp_vl`_sp_a' ""
                        forvalues _sp_i = 1/`_sp_k' {
                            local _sp_v = ``_sp_gp'.`_sp_a'axis1.major.ticks[`_sp_i'][1]'
                            local _sp_one ""
                            if `_sp_v' == int(`_sp_v') & `_sp_v' >= 0 {
                                capture local _sp_one `"``_sp_gp'.plotregion`_sp_pr`_sp_n''.plot`_sp_n'.serset.sers[`_sp_sv'].vlabs.__D_`_sp_v''"'
                            }
                            if `"`macval(_sp_one)'"' != "" local _sp_any 1
                            mata: st_local("_sp_vl`_sp_a'", st_local("_sp_vl`_sp_a'") + " " + st_local("_sp_v") + (st_local("_sp_one") != "" ? " " + _dash_cmd_cq(st_local("_sp_one")) : ""))
                        }
                        if `_sp_any' continue, break
                    }
                    if !`_sp_any' local _sp_vl`_sp_a' ""
                }
            }
            if `_sp_roc' {
                _dash_cmd_roc_parse `"`macval(_sp_byt)'"' `macval(_sp_head)'
                // (separate: a panel a curve, each drawn from Stata's
                // points as a fitted model's graph is.)
                if "`s(ref)'" != "" & "`s(wbad)'" == "" & "`s(bystr)'" != "1" & `"`_sp_fam'"' != "by" {
                    mata: _dash_cmd_sp_roc(`_sp_n', st_local("_sp_line"), st_local("_sp_tx"), "`_sp_cmd'" == "roctab")
                }
            }
            // D124: sts graph's curves, bands and at-risk numbers and
            // the correlograms are counted again under a filter.
            if `: list posof "count" in _sp_flags' & `"`_sp_fam'"' == "twoway" & "`_sp_several'" != "1" {
                mata: st_global("dash__sp_line", st_local("_sp_line"))
                capture _return hold _dash_r1
                capture _dash_cmd_count "`_sp_cmd'" `_sp_n' `macval(_sp_head)', `macval(_sp_opts)'
                capture _return restore _dash_r1
                macro drop dash__sp_line
            }
            // D132: shewhart's two charts, each a panel of its combined
            // graph, are counted again under a filter.
            if `: list posof "count" in _sp_flags' & `"`_sp_fam'"' == "combine" & "`_sp_cmd'" == "shewhart" {
                capture _return hold _dash_r1
                capture _dash_cmd_count "shewhart`_sp_q'" `_sp_n' `macval(_sp_head)', `macval(_sp_opts)'
                capture _return restore _dash_r1
            }
            if `"`_sp_fam'"' == "combine" | "`_sp_several'" == "1" {
                // A panel, and one graph of several, is named by Stata's
                // command, not by this route.
                mata: st_local("_sp_drop", "nodraw name(" + (ustrregexm(st_local("_sp_line"), "name\(([^)]*)\)") ? ustrregexs(1) : "") + ")")
            }
            mata: _dash_cmd_sp_ride(st_local("_sp_line"), st_local("_sp_drop"), st_local("_sp_tx"), st_local("_sp_ty"), st_local("_sp_fx"), st_local("_sp_fy"), st_local("_sp_own"), `_sp_rowsN')
            if `_sp_grid' {
                local _sp_sub ""
                capture local _sp_sub `"``_sp_gp'.subtitle.text[1]'"'
                // graph combine's panels are graphs of their own: each
                // its own options and, where Stata draws it, its legend.
                local _sp_pm ""
                if `"`_sp_fam'"' == "combine" {
                    local _sp_pm own
                    if `"``_sp_gp'.legend.draw_view.setting'"' == "yes" local _sp_pm own legend
                    // One legend for the whole combined graph (estat
                    // trendplots: Stata puts the first panel's legend
                    // right of the panels): the first panel's legend()
                    // goes to the grid (the local _sp_cleg).
                    if `_sp_q' == 1 {
                        local _sp_shared 0
                        capture local _sp_shared = `.`_sp_g'.legend.draw_view.istrue'
                        if "`_sp_shared'" == "1" local _sp_pm `_sp_pm' shared
                    }
                    // (The heading's size, by its name in the graph.)
                    capture local _sp_pm `_sp_pm' size=``_sp_gp'.subtitle.style.size.stylename'
                }
                mata: _dash_cmd_sp_panel(`_sp_q', `_sp_off', `_sp_n', st_local("_sp_sub"), "`_sp_pm'")
            }
            local _sp_off = `_sp_off' + `_sp_n'
        }
        global dash__sp_off ""
        if `"`_sp_fam'"' == "combine" {
            // graph combine's own options, as Stata's command passed
            // them: the grid's words, its titles and the whole graph's.
            local _sp_cline `"`.`_sp_g'.command'"'
            mata: st_local("_sp_co", (_sp_c = _dash_cmd_sp_scan(st_local("_sp_cline"), 1, "c"))[2] == 1 ? substr(st_local("_sp_cline"), _sp_c[1] + 1, .) : "")
            mata: _dash_cmd_take(st_local("_sp_co"), "rows:r cols:c holes:hol imargins:im scale:scale iscale:iscale scheme:sch name:name saving:sav spacers:space colfirst:colf! altshrink:altshrink! ycommon:ycom! xcommon:xcom! copies:cop! commonscheme:com! nodraw:nodraw! r1title:r1 r2title:r2 l1title:l1 l2title:l2 t1title:t1 t2title:t2 b1title:b1 b2title:b2 note:note caption:cap subtitle:sub title:t ysize:ysiz xsize:xsiz graphregion:graphr plotregion:plotr")
            local _sp_words ""
            foreach _sp_o in rows cols holes iscale {
                if `_ct_n_`_sp_o'' local _sp_words `"`_sp_words' `_sp_o'(`_ct_`_sp_o'')"'
            }
            if `_ct_n_imargins' local _sp_words `"`_sp_words' imargin(`_ct_imargins')"'
            if `_ct_n_colfirst' local _sp_words `"`_sp_words' colfirst"'
            if `_ct_n_plotregion' local _sp_words `"`_sp_words' plotregion(`macval(_ct_plotregion)')"'
            local _sp_top : copy local _ct_rest
            foreach _sp_o in scale scheme saving ysize xsize graphregion {
                if `_ct_n_`_sp_o'' local _sp_top `"`macval(_sp_top)' `_sp_o'(`macval(_ct_`_sp_o')')"'
            }
            mata: _dash_cmd_pg = ("pg_words", strtrim(st_local("_sp_words")), "pg_ycommon", st_local("_ct_n_ycommon"), "pg_xcommon", st_local("_ct_n_xcommon"), "pg_altshrink", st_local("_ct_n_altshrink"))
            if "`_sp_shared'" == "1" mata: _dash_cmd_pg = _dash_cmd_pg, ("pg_legend", (st_local("_sp_cleg") == "" ? "on" : st_local("_sp_cleg")))
            foreach _sp_o in title subtitle caption note l1title l2title b1title b2title t1title t2title r1title r2title {
                if `_ct_n_`_sp_o'' mata: _dash_cmd_pg = _dash_cmd_pg, ("pg_raw_" + st_local("_sp_o"), st_local("_ct_" + st_local("_sp_o")))
            }
            mata: _dash_cmd_sp_grid(_dash_cmd_pg, st_local("_sp_top"))
        }
        if `"`_sp_fam'"' == "by" {
            // by()'s own options, as Stata's command wrote them.
            // The note is the graph's own: "Graphs by group" under
            // roccomp's panels, none under marginsplot's.
            local _sp_bn ""
            capture local _sp_bn `"`.`_sp_g'.note.text[1]'"'
            mata: _dash_cmd_sp_grid(("pg_by", "1", "pg_words", st_local("_sp_byo"), "pg_ycommon", "1", "pg_xcommon", "1", "pg_altshrink", "0", "pg_note", st_local("_sp_bn")), "")
        }
        global dash__cm_n `_sp_off'
    }
    local _sp_rc = _rc
    global dash__sp_off ""
    global dash__sp_idx ""
    global dash__sp_pos ""
    capture mata: mata drop _dash_cmd_sp_acc
    capture mata: mata drop _dash_cmd_pg
    capture mata: mata drop _sp_c
    capture mata: mata drop _dash_cmd_sp_pl
    capture frame drop `_sp_fr'
    capture graph drop `_sp_all'
    capture graph drop `_sp_g2'
    exit `_sp_rc'
end

// ================================================================
// _dash_cmd_k_c_tebalance_box, _c_tebalance_density, _c_teffects_overlap,
// _c_teoverlap, _c_lateoverlap, _c_latebal_density <rest>  (WP-57b
// 57b-02): Stata's balance and overlap plots after the treatment-effects
// estimators, run as typed and read from the graph Stata's command
// draws (_dash_cmd_stata_points): the densities a line a treatment
// level, tebalance density's and latebalance density's two panels under
// by(), tebalance box's boxes from the numbers the box plot holds.
// Stata's refusals are its own: no estimates, an estimator the command
// does not follow, by(), if.  (latebalance density's key is short: a
// program's name holds 32 characters.)
// ================================================================
program define _dash_cmd_k_c_tebalance_box, rclass
    version 19
    _dash_cmd_stata_points "tebalance box" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_tebalance_density, rclass
    version 19
    _dash_cmd_stata_points "tebalance density" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_teffects_overlap, rclass
    version 19
    _dash_cmd_stata_points "teffects overlap" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_teoverlap, rclass
    version 19
    _dash_cmd_stata_points "teoverlap" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_lateoverlap, rclass
    version 19
    _dash_cmd_stata_points "lateoverlap" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_latebal_density, rclass
    version 19
    _dash_cmd_stata_points "latebalance density" "" `macval(0)'
    return add
end

// WP-57b 57b-03: the graphs after didregress, xtdidregress, hdidregress
// and xthdidregress, mediate and cate, on the stored-points route.
// estat trendplots refuses nodraw (measured 13dec2026): it is run with
// graphics off ("goff").  estat aggregation draws by graph or
// graph(<options>), the whole word only, and takes nodraw and name()
// inside it ("ingraphw").
program define _dash_cmd_k_c_estat_trendplots, rclass
    version 19
    _dash_cmd_stata_points "estat trendplots" "goff" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_grangerplot, rclass
    version 19
    _dash_cmd_stata_points "estat grangerplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_atetplot, rclass
    version 19
    _dash_cmd_stata_points "estat atetplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_aggregation, rclass
    version 19
    _dash_cmd_stata_points "estat aggregation" "graph ingraphw" `macval(0)'
    return add
end

program define _dash_cmd_k_c_estat_effectsplot, rclass
    version 19
    _dash_cmd_stata_points "estat effectsplot" "" `macval(0)'
    return add
end

program define _dash_cmd_k_c_categraph, rclass
    version 19
    _dash_cmd_stata_points "categraph" "" `macval(0)'
    return add
end

// _dash_cmd_k_c_irtgraph <rest>  -- irtgraph icc, tcc, iif and tif after
// irt (WP-57b 57b-04): Stata's curves as it computed them, the lines of
// blocation, thetalines() and scorelines(), and tif's standard-error
// curve on its second axis.
program define _dash_cmd_k_c_irtgraph, rclass
    version 19
    // With no kind Stata's own refusal is r(321); the route's nodraw
    // and name() would make it the r(198) of `irtgraph, options'.
    if strtrim(`"`macval(0)'"') == "" irtgraph
    _dash_cmd_stata_points "irtgraph" "" `macval(0)'
    return add
end

// _dash_cmd_k_c_bayesgraph <rest>  -- bayesgraph trace, ac, cusum,
// histogram, kdensity, matrix and diagnostics after a Bayesian
// estimator (WP-57b 57b-05): Stata's graphs as it built them, a graph
// a parameter where Stata leaves one.
program define _dash_cmd_k_c_bayesgraph, rclass
    version 19
    // Some forms refuse nodraw (byparm, combine, two chains): the
    // command runs with graphics off.  With two chains ac and
    // diagnostics leave a working graph named Graph; it goes unless
    // the user had one of that name (measured 13dec2026).
    capture quietly graph describe Graph
    local _bg_had = _rc == 0
    // A graph a chain (sepchains, and matrix after several chains):
    // Stata numbers them on under one name, chain by chain, but under a
    // name() it is given each chain's graph replaces the one before.
    // dash asks for one chain a run, chains(#), which draws the same
    // graph, and numbers the graphs as Stata does.
    local _bg_rest `macval(0)'
    local _bg_split 0
    local _bg_nch `e(nchains)'
    if "`_bg_nch'" == "" local _bg_nch 1
    if `_bg_nch' > 1 mata: _dash_cmd_bg_chains(st_local("_bg_rest"))
    if `_bg_split' {
        if `"`_bg_list'"' == "" local _bg_list `e(allchains)'
        capture numlist `"`_bg_list'"', integer range(>0)
        if _rc local _bg_split 0
        else local _bg_list `r(numlist)'
    }
    if `_bg_split' {
        local _bg_g 1
        if "$dash__sp_pick" != "" local _bg_g $dash__sp_pick
        local _bg_p 1
        if `_bg_g' > 1 & "$dash__bg_p" != "" local _bg_p $dash__bg_p
        local _bg_c = ceil(`_bg_g' / `_bg_p')
        local _bg_chain : word `_bg_c' of `_bg_list'
        if `_bg_g' > 1 global dash__sp_pick = `_bg_g' - (`_bg_c' - 1) * `_bg_p'
        global dash__sp_sfx `_bg_g'
        capture macro drop dash__sp_many
        capture noisily _dash_cmd_stata_points "bayesgraph" "goff" `macval(_bg_keep)' chains(`_bg_chain')
        local _bg_rc = _rc
        capture macro drop dash__sp_sfx
        if `_bg_g' == 1 {
            global dash__bg_p 1
            if "$dash__sp_many" != "" global dash__bg_p $dash__sp_many
        }
        if !`_bg_rc' global dash__sp_many = $dash__bg_p * `: word count `_bg_list''
        if `_bg_rc' | `_bg_g' >= 0$dash__sp_many capture macro drop dash__bg_p
    }
    else {
        capture noisily _dash_cmd_stata_points "bayesgraph" "goff" `macval(0)'
        local _bg_rc = _rc
    }
    if !`_bg_had' capture graph drop Graph
    if `_bg_rc' exit `_bg_rc'
    return add
end

// ================================================================
// _dash_cmd_k_c_bmagraph <rest>  -- bmagraph pmp, msize, varmap and
// coefdensity after bmaregress (WP-57b 57b-06): Stata's own graphs,
// read from the graph it draws.  Some forms refuse nodraw (coefdensity,
// combine): the command runs with graphics off.
// ================================================================
program define _dash_cmd_k_c_bmagraph, rclass
    version 19
    // Stata's working graphs (Graph; coefdensity, combine's _1_dens,
    // _2_dens, ...) are not left: a graph in memory before stays.
    quietly graph dir
    local _bm_was `r(list)'
    capture noisily _dash_cmd_stata_points "bmagraph" "goff" `macval(0)'
    local _bm_rc = _rc
    // (graph dir writes r(): the route's results are held meanwhile.)
    capture _return drop _dash_bm
    _return hold _dash_bm
    quietly graph dir
    local _bm_now `r(list)'
    local _bm_new : list _bm_now - _bm_was
    if "`_bm_new'" != "" capture graph drop `_bm_new'
    _return restore _dash_bm
    if `_bm_rc' exit `_bm_rc'
    return add
end

// ================================================================
// _dash_cmd_k_c_qnorm, _c_pnorm, _c_qchi, _c_pchi <rest>  -- Stata's
// probability and quantile plots (WP-54 54-08; qnorm.ado, pnorm.ado,
// qchi.ado, pchi.ado, traced in test/fixtures/cmd_traced_calls_truth.json):
// the points and the line y = x, counted by the page function
// dash_c_prob.  Stata's refusals as measured: a string variable (each
// command's own line), by() r(191), no observations r(2000) (qnorm and
// pnorm also with one), qchi's df() not above zero r(499).  grid: on
// pnorm and pchi the labels' grid lines; on qnorm and qchi the label
// axes (TR-54.9b): second axes labelled at the 5th, 50th and 95th
// percentiles and ticked at the 10th, 25th, 75th and 90th, the variable's
// on y and the distribution's on x, a grid line at each, and Stata's
// note.  Those values are the build's.
// ================================================================
program define _dash_cmd_k_c_qnorm
    version 19
    _dash_cmd_prob qnorm `macval(0)'
end

program define _dash_cmd_k_c_pnorm
    version 19
    _dash_cmd_prob pnorm `macval(0)'
end

program define _dash_cmd_k_c_qchi
    version 19
    _dash_cmd_prob qchi `macval(0)'
end

program define _dash_cmd_k_c_pchi
    version 19
    _dash_cmd_prob pchi `macval(0)'
end

program define _dash_cmd_prob
    version 19
    gettoken _cp_k 0 : 0
    local _cp_chi = inlist("`_cp_k'", "qchi", "pchi")
    if `_cp_chi' syntax varname [if] [in] [, df(real 1) Grid *]
    else syntax varname [if] [in] [, Grid *]
    capture confirm numeric variable `varlist'
    if _rc {
        if "`_cp_k'" == "qnorm" {
            display as error "numeric %fmt required for numeric variables"
            exit 120
        }
        if "`_cp_k'" == "qchi" {
            display as error "string variables not allowed in varlist;"
            display as error "`varlist' is a string variable"
            exit 109
        }
        display as error "type mismatch"
        exit 109
    }
    if "`_cp_k'" == "qchi" {
        if `df' <= 0 {
            display as error "df() must be greater than zero"
            exit 499
        }
    }
    mata: _dash_cmd_take(st_local("options"), "rlopts:rlop plot:plot addplot:addplot by:by")
    if `_ct_n_by' {
        display as error "option by() not allowed"
        exit 191
    }
    marksample _cp_use
    quietly summarize `varlist' if `_cp_use', detail
    if r(N) == 0 | (!`_cp_chi' & r(N) < 2) {
        display as error "no observations"
        exit 2000
    }
    local _cp_lab : variable label `varlist'
    if `"`macval(_cp_lab)'"' == "" local _cp_lab `varlist'
    local _cp_dft
    if `_cp_chi' local _cp_dft `df'
    if "`_cp_k'" == "qnorm" {
        mata: st_local("_cp_y", st_local("_cp_lab"))
        local _cp_x "Inverse normal"
    }
    else if "`_cp_k'" == "pnorm" {
        local _cp_y "Normal F[(`varlist'-m)/s]"
        local _cp_x "Empirical P[i] = i/(N+1)"
    }
    else if "`_cp_k'" == "qchi" {
        mata: st_local("_cp_y", st_local("_cp_lab"))
        local _cp_x "Expected {&chi}{superscript:2} d.f. = `_cp_dft'"
    }
    else {
        local _cp_y "{&chi}{superscript:2}(`varlist') d.f. = `_cp_dft'"
        local _cp_x "Empirical P[i] = i/(N+1)"
    }
    mata: st_local("_cp_def", "ytitle(" + _dash_cmd_cq(st_local("_cp_y")) + ") xtitle(" + _dash_cmd_cq(st_local("_cp_x")) + ")")
    if inlist("`_cp_k'", "pnorm", "pchi") {
        local _cp_def `"`macval(_cp_def)' ylabel(0(.25)1, nogrid `grid' format(%4.2f)) xlabel(0(.25)1, nogrid `grid' format(%4.2f))"'
    }
    else {
        local _cp_def `"`macval(_cp_def)' ylabel(, nogrid) xlabel(, nogrid)"'
        if "`grid'" != "" {
            foreach _cp_p in 5 50 95 10 25 75 90 {
                local _cp_y`_cp_p' = r(p`_cp_p')
                if "`_cp_k'" == "qnorm" local _cp_v = float(invnormal(`_cp_p'/100)*r(sd) + r(mean))
                else local _cp_v = float(invchi2(`df', `_cp_p'/100))
                local _cp_x`_cp_p' : display %9.0g `_cp_v'
                local _cp_x`_cp_p' `_cp_x`_cp_p''
            }
            // qnorm's labels are written in the variable's format, qchi's
            // in the expected values' own (%9.0g).
            local _cp_ng
            local _cp_xg format(%9.0g)
            if "`_cp_k'" == "qnorm" {
                local _cp_ng nogrid
                local _cp_xg nogrid
            }
            local _cp_def `"`macval(_cp_def)' yaxis(1 2) ytitle("", axis(2)) ylabel(`_cp_y5' `_cp_y50' `_cp_y95', `_cp_ng' axis(2)) ytick(`_cp_y5' `_cp_y50' `_cp_y95' `_cp_y10' `_cp_y25' `_cp_y75' `_cp_y90', grid gmin gmax axis(2))"'
            local _cp_def `"`macval(_cp_def)' xaxis(1 2) xtitle("", axis(2)) xlabel(`_cp_x50' `_cp_x95' `_cp_x5', `_cp_xg' axis(2)) xtick(`_cp_x50' `_cp_x95' `_cp_x5' `_cp_x25' `_cp_x75' `_cp_x90' `_cp_x10', grid gmin gmax axis(2))"'
            local _cp_def `"`macval(_cp_def)' note("Grid lines are 5, 10, 25, 50, 75, 90, and 95 percentiles.")"'
        }
    }
    mata: st_local("_cp_ifin", st_local("if") + " " + st_local("in"))
    mata: st_local("_cp_ref", "lstyle(refline) " + st_local("_ct_rlopts"))
    mata: _dash_cmd_ride_two(st_local("varlist"), st_local("_cp_ifin"), st_local("_cp_def"), (st_local("_cp_y"), "Reference"), st_local("_ct_rest"), st_local("_cp_ref"), st_local("_ct_plot"), st_local("_ct_addplot"))
    mata: _dash_cmd_layer(1, "scatter", ("var", st_local("varlist"), "y", "y", "x", "x", "yname", st_local("_cp_y"), "xname", st_local("_cp_x"), "df", st_local("_cp_dft")))
    mata: _dash_cmd_layer(2, "line", ("var", st_local("varlist"), "y", "ref", "x", "x", "yname", "Reference", "xname", st_local("_cp_x"), "df", st_local("_cp_dft")))
    global dash__cm_n 2
end

// ================================================================
// _dash_cmd_k_c_gladder, _dash_cmd_k_c_qladder <rest>  -- Stata's ladder
// of powers (WP-54 54-11; gladder.ado, qladder.ado, traced in
// test/fixtures/cmd_traced_calls_truth.json gl_*, ql_*)
// ================================================================
// varname [if] [in] [, bin() density|fraction|frequency|percent nonormal
// histogram's options | grid qnorm's options, and graph combine's]: a
// histogram with the normal density over it (gladder), or a
// quantile-normal plot (qladder), of each transformation the values
// allow -- cubic, square, identity; the square root when none is
// negative; the log and 1/square root when all are positive; the
// inverse, 1/square and 1/cubic when none is zero -- each of a float
// copy, as Stata's commands generate it, in one grid under one left
// title (gladder's type), one bottom title (the variable's label) and
// Stata's note.  Each panel is read by the command's own grammar
// (_dash_cmd_k_c_histogram, _dash_cmd_prob) on a temporary variable, so
// its bins, grid values and refusals are that command's; the panels are
// kept (dash__cm_hold, _dash_cmd_held) and written as one twoway command
// on the variable itself (_dash_cmd_lad_ride), which the renderer parts
// into the panel grid, each panel on its transformation's own column.
// graph combine's options (_get_gropts' list) go to the grid: its titles
// and note as typed, rows(), cols(), holes(), colfirst, imargin(),
// iscale(), ycommon, xcommon to the panels' layout, the rest to the
// graph.  Refusals, measured (10dec2026): width() r(198), two types
// r(198), by() r(191), plot() and addplot() r(198), under three
// observations r(2001), a string variable r(109), a second variable
// r(103), a weight r(101).
// ================================================================
program define _dash_cmd_k_c_gladder
    version 19
    _dash_cmd_ladder gladder `macval(0)'
end

program define _dash_cmd_k_c_qladder
    version 19
    _dash_cmd_ladder qladder `macval(0)'
end

program define _dash_cmd_ladder
    version 19
    gettoken _cl_k 0 : 0
    local _cl_g = "`_cl_k'" == "gladder"
    if `_cl_g' syntax varname(numeric) [if] [in] [, Bin(integer -1) Width(passthru) noNORMAL *]
    else syntax varname(numeric) [if] [in] [, Grid *]
    local _cl_type ""
    if `_cl_g' {
        if `"`width'"' != "" {
            display as error "option width() not allowed"
            exit 198
        }
        mata: _dash_cmd_take(st_local("options"), "density:den!? fraction:frac!? frequency:freq!? percent:percent!?")
        foreach _cl_t in density fraction frequency percent {
            if `_ct_n_`_cl_t'' local _cl_type `_cl_type' `_cl_t'
        }
        if `: word count `_cl_type'' > 1 {
            display as error "options `_cl_type' may not be combined"
            exit 198
        }
        if "`_cl_type'" == "" local _cl_type density
    }
    mata: _dash_cmd_take(st_local("options"), "rows:r cols:c holes:hol imargins:im scale:scale iscale:iscale scheme:sch name:name saving:sav spacers:space colfirst:colf! altshrink:altshrink! ycommon:ycom! xcommon:xcom! copies:cop! commonscheme:com! nodraw:nodraw! r1title:r1 r2title:r2 l1title:l1 l2title:l2 t1title:t1 t2title:t2 b1title:b1 b2title:b2 note:note caption:cap subtitle:sub title:t ysize:ysiz xsize:xsiz graphregion:graphr plotregion:plotr by:by plot:plot addplot:addplot")
    if `_ct_n_by' {
        display as error "option by() not allowed"
        exit 191
    }
    foreach _cl_o in plot addplot {
        if `: length local _ct_`_cl_o'' {
            display as error "option `_cl_o'() not allowed"
            exit 198
        }
    }
    // Stata's ladders refuse graph combine's spacers() (measured).
    if `_ct_n_spacers' {
        display as error "option spacers() not allowed"
        exit 198
    }
    local _cl_rest : copy local _ct_rest
    marksample _cl_use
    quietly count if `_cl_use'
    if r(N) < 3 error 2001
    quietly count if `_cl_use' & (`varlist') < 0
    local _cl_neg = r(N) > 0
    quietly count if `_cl_use' & (`varlist') == 0
    local _cl_zero = r(N) > 0
    local _cl_codes cubic square identity
    if !`_cl_neg' local _cl_codes `_cl_codes' sqrt
    if !`_cl_neg' & !`_cl_zero' local _cl_codes `_cl_codes' log isqrt
    if !`_cl_zero' local _cl_codes `_cl_codes' inverse isquare icubic
    if `_cl_g' {
        if `bin' <= 0 local bin = max(int(min(sqrt(_N), 10*log(_N)/log(10)) + .5), 2)
        if "`normal'" == "" local _cl_rest `"`macval(_cl_rest)' normal"'
    }
    // The grid: by()'s own words, graph combine's titles as typed, and
    // what goes to the whole graph.
    local _cl_words ""
    foreach _cl_o in rows cols holes iscale {
        if `_ct_n_`_cl_o'' local _cl_words `"`_cl_words' `_cl_o'(`_ct_`_cl_o'')"'
    }
    if `_ct_n_imargins' local _cl_words `"`_cl_words' imargin(`_ct_imargins')"'
    if `_ct_n_colfirst' local _cl_words `"`_cl_words' colfirst"'
    local _cl_top ""
    foreach _cl_o in scale scheme name saving ysize xsize graphregion {
        if `_ct_n_`_cl_o'' local _cl_top `"`macval(_cl_top)' `_cl_o'(`macval(_ct_`_cl_o')')"'
    }
    if `_ct_n_nodraw' local _cl_top `"`macval(_cl_top)' nodraw"'
    // plotregion() is the region round the panels, as by()'s is;
    // altshrink sizes each panel by its room (pg_altshrink); copies and
    // commonscheme change nothing Stata draws (measured 10dec2026: the
    // plain picture, byte for byte).
    if `_ct_n_plotregion' local _cl_words `"`_cl_words' plotregion(`macval(_ct_plotregion)')"'
    local _cl_b1 : variable label `varlist'
    if `"`macval(_cl_b1)'"' == "" local _cl_b1 `varlist'
    mata: _dash_cmd_pg = ("pg_b1title", st_local("_cl_b1"), "pg_words", strtrim(st_local("_cl_words")), "pg_ycommon", st_local("_ct_n_ycommon"), "pg_xcommon", st_local("_ct_n_xcommon"), "pg_altshrink", st_local("_ct_n_altshrink"))
    if `_cl_g' {
        mata: _dash_cmd_pg = _dash_cmd_pg, ("pg_l1title", strupper(substr(st_local("_cl_type"), 1, 1)) + substr(st_local("_cl_type"), 2, .), "pg_note", "Histograms by transformation")
    }
    else {
        mata: _dash_cmd_pg = _dash_cmd_pg, ("pg_note", "Quantile" + char((226, 128, 147)) + "normal plots by transformation")
        if "`grid'" != "" mata: _dash_cmd_pg = _dash_cmd_pg, ("pg_note2", "Grid lines are 5,10,25,50,75,90, and 95 percentiles.")
    }
    foreach _cl_o in title subtitle caption note l1title l2title b1title b2title t1title t2title r1title r2title {
        if `_ct_n_`_cl_o'' mata: _dash_cmd_pg = _dash_cmd_pg, ("pg_raw_" + st_local("_cl_o"), st_local("_ct_" + st_local("_cl_o")))
    }
    // The panels, each by its command's own grammar.
    capture mata: mata drop _dash_cmd_acc
    local _cl_off 0
    local _cl_p 0
    local _cl_tv ""
    foreach _cl_c of local _cl_codes {
        local ++_cl_p
        tempvar _cl_f
        if "`_cl_c'" == "cubic" local _cl_e (`varlist')^3
        else if "`_cl_c'" == "square" local _cl_e (`varlist')^2
        else if "`_cl_c'" == "identity" local _cl_e `varlist'
        else if "`_cl_c'" == "sqrt" local _cl_e sqrt(`varlist')
        else if "`_cl_c'" == "log" local _cl_e log(`varlist')
        else if "`_cl_c'" == "isqrt" local _cl_e -1/sqrt(`varlist')
        else if "`_cl_c'" == "inverse" local _cl_e -1/(`varlist')
        else if "`_cl_c'" == "isquare" local _cl_e -1/(`varlist'^2)
        else local _cl_e -1/(`varlist'^3)
        quietly generate float `_cl_f' = `_cl_e' if `_cl_use'
        local _cl_tv `_cl_tv' `_cl_f'
        global dash__cm_hold `_cl_p'
        global dash__cm_off `_cl_off'
        if `_cl_g' quietly _dash_cmd_k_c_histogram `_cl_f' if `_cl_use', ytitle("") xtitle("") bin(`bin') `macval(_cl_rest)'
        else _dash_cmd_prob qnorm `_cl_f' if `_cl_use', ytitle("") xtitle("") note("") `macval(_cl_rest)' `grid'
        local _cl_off = `_cl_off' + $dash__cm_n
    }
    global dash__cm_hold ""
    global dash__cm_off ""
    mata: st_local("_cl_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_lad_ride(st_local("varlist"), st_local("_cl_ifin"), tokens(st_local("_cl_tv")), tokens(st_local("_cl_codes")), _dash_cmd_pg, st_local("_cl_top"), "`=cond(`_cl_g', "c_histogram", "c_qnorm")'")
    capture mata: mata drop _dash_cmd_acc
    capture mata: mata drop _dash_cmd_pg
    global dash__cm_n `_cl_off'
end

// ================================================================
// _dash_cmd_k_c_qqplot <rest>  -- Stata's qqplot (WP-54 54-09; qqplot.ado,
// traced in cmd_traced_calls_truth.json qq_*): yvar xvar [if] [in]
// [, rlopts() plot() addplot() twoway's options], the two variables'
// quantiles paired (page function dash_c_qqplot) over the line y = x,
// titled "Quantile-quantile plot" with an en dash, the axes by the
// variables' labels.  The rows are those of if and in; each variable's
// missing values are its own.  Refusals as measured: by() r(191), a
// string variable r(109), no value of either r(2000).
// ================================================================
program define _dash_cmd_k_c_qqplot
    version 19
    syntax varlist(min=2 max=2) [if] [in] [, *]
    mata: _dash_cmd_take(st_local("options"), "rlopts:rlop plot:plot addplot:addplot by:by")
    if `_ct_n_by' {
        display as error "option by() not allowed"
        exit 191
    }
    gettoken _cq_yv _cq_xv : varlist
    local _cq_xv `_cq_xv'
    capture confirm numeric variable `varlist'
    if _rc {
        display as error "type mismatch"
        exit 109
    }
    tempvar _cq_use
    mark `_cq_use' `if' `in'
    foreach _cq_v of local varlist {
        quietly count if `_cq_v' < . & `_cq_use'
        if r(N) == 0 error 2000
    }
    local _cq_y : variable label `_cq_yv'
    if `"`macval(_cq_y)'"' == "" local _cq_y `_cq_yv'
    local _cq_x : variable label `_cq_xv'
    if `"`macval(_cq_x)'"' == "" local _cq_x `_cq_xv'
    mata: st_local("_cq_def", "title(" + _dash_cmd_cq("Quantile" + char((226, 128, 147)) + "quantile plot") + ") ytitle(" + _dash_cmd_cq(st_local("_cq_y")) + ") xtitle(" + _dash_cmd_cq(st_local("_cq_x")) + ")")
    mata: st_local("_cq_ifin", st_local("if") + " " + st_local("in"))
    mata: st_local("_cq_ref", "lstyle(refline) " + st_local("_ct_rlopts"))
    mata: _dash_cmd_ride_two(st_local("varlist"), st_local("_cq_ifin"), st_local("_cq_def"), (st_local("_cq_y"), "Reference"), st_local("_ct_rest"), st_local("_cq_ref"), st_local("_ct_plot"), st_local("_ct_addplot"))
    mata: _dash_cmd_layer(1, "scatter", ("var", st_local("_cq_yv"), "xvar", st_local("_cq_xv"), "also", st_local("_cq_xv"), "y", "y", "x", "x", "yname", st_local("_cq_y"), "xname", st_local("_cq_x")))
    mata: _dash_cmd_layer(2, "line", ("var", st_local("_cq_yv"), "xvar", st_local("_cq_xv"), "also", st_local("_cq_xv"), "y", "ref", "x", "x", "yname", "Reference", "xname", st_local("_cq_x")))
    global dash__cm_n 2
end

// ================================================================
// _dash_cmd_k_c_symplot <rest>  -- Stata's symplot (WP-54 54-09;
// symplot.ado, traced sy_*): varname [if] [in] [, rlopts() plot()
// addplot() twoway's options], the distances above the median against
// those below it (page function dash_c_symplot) over the line y = x,
// titled by the variable's label.  Refusals as measured: by() r(191), a
// string variable r(109), no observations r(2000).
// ================================================================
program define _dash_cmd_k_c_symplot
    version 19
    syntax varname [if] [in] [, *]
    mata: _dash_cmd_take(st_local("options"), "rlopts:rlop plot:plot addplot:addplot by:by")
    if `_ct_n_by' {
        display as error "option by() not allowed"
        exit 191
    }
    capture confirm numeric variable `varlist'
    if _rc {
        display as error "type mismatch"
        exit 109
    }
    marksample _cs_use
    quietly count if `_cs_use'
    if r(N) == 0 error 2000
    local _cs_t : variable label `varlist'
    if `"`macval(_cs_t)'"' == "" local _cs_t `varlist'
    mata: st_local("_cs_def", "title(" + _dash_cmd_cq(st_local("_cs_t")) + ") ytitle(" + _dash_cmd_cq("Distance above median") + ") xtitle(" + _dash_cmd_cq("Distance below median") + ")")
    mata: st_local("_cs_ifin", st_local("if") + " " + st_local("in"))
    mata: st_local("_cs_ref", "lstyle(refline) " + st_local("_ct_rlopts"))
    mata: _dash_cmd_ride_two(st_local("varlist"), st_local("_cs_ifin"), st_local("_cs_def"), ("Distance above median", "Reference"), st_local("_ct_rest"), st_local("_cs_ref"), st_local("_ct_plot"), st_local("_ct_addplot"))
    mata: _dash_cmd_layer(1, "scatter", ("var", st_local("varlist"), "y", "y", "x", "x", "yname", "Distance above median", "xname", "Distance below median"))
    mata: _dash_cmd_layer(2, "line", ("var", st_local("varlist"), "y", "ref", "x", "x", "yname", "Reference", "xname", "Distance below median"))
    global dash__cm_n 2
end

// ================================================================
// _dash_cmd_k_c_spikeplot <rest>  -- Stata's spikeplot (WP-54 54-09;
// spikeplot.ado, traced sp_*): varname [if] [in] [fw aw iw] [, round(#)
// fraction root by() plot() addplot() twoway's options], a spike at each
// distinct value as high as its frequency (page function
// dash_c_spikeplot), counted within each by() group.  The session's
// scheme stands.  Refusals as measured: root with fraction r(198), a
// string variable r(109); no observations draws an empty graph.  A
// weight reaches the page when it is one variable.
// ================================================================
program define _dash_cmd_k_c_spikeplot
    version 19
    syntax varname [if] [in] [fw aw iw] [, Round(real 0) FRACtion ROOT *]
    mata: _dash_cmd_take(st_local("options"), "plot:plot addplot:addplot by:by?")
    if "`root'" != "" & "`fraction'" != "" {
        display as error "must choose only one of root and frac options"
        exit 198
    }
    capture confirm numeric variable `varlist'
    if _rc {
        display as error "type mismatch"
        exit 109
    }
    local _cs_kind = cond("`fraction'" != "", "fraction", cond("`root'" != "", "root", "frequency"))
    local _cs_y = cond("`fraction'" != "", "Fraction", cond("`root'" != "", "Root of frequency", "Frequency"))
    local _cs_x : variable label `varlist'
    if `"`macval(_cs_x)'"' == "" local _cs_x `varlist'
    local _cs_wv ""
    if "`weight'" != "" {
        local _cs_we : subinstr local exp "=" ""
        capture confirm numeric variable `_cs_we'
        if !_rc & `: word count `_cs_we'' == 1 local _cs_wv `_cs_we'
    }
    mata: st_local("_cs_def", "ytitle(" + _dash_cmd_cq(st_local("_cs_y")) + ") xtitle(" + _dash_cmd_cq(st_local("_cs_x")) + ") legend(label(1 " + _dash_cmd_cq(st_local("_cs_y")) + "))")
    mata: st_local("_cs_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_lay = ("spike " + st_local("varlist") + " " + st_local("varlist"), "", "")
    mata: _dash_cmd_ride_of(_dash_cmd_lay, st_local("_cs_ifin"), "", st_local("_cs_def") + " " + st_local("_ct_rest"), st_local("_ct_plot"), st_local("_ct_addplot"))
    capture mata: mata drop _dash_cmd_lay
    mata: _dash_cmd_p = ("var", st_local("varlist"), "y", "y", "x", "x", "yname", st_local("_cs_y"), "xname", st_local("_cs_x"), "kind", st_local("_cs_kind"), "round", st_local("round"))
    if "`_cs_wv'" != "" mata: _dash_cmd_p = _dash_cmd_p, ("wvar", st_local("_cs_wv"), "also", st_local("_cs_wv"))
    mata: _dash_cmd_layer(1, "spike", _dash_cmd_p)
    capture mata: mata drop _dash_cmd_p
    global dash__cm_n 1
end

// ================================================================
// _dash_cmd_k_c_grmeanby <rest>  -- Stata's grmeanby (WP-54 54-09;
// grmeanby.ado, traced g_*): varlist [if] [in] [aw fw], summarize(varname)
// [median twoway's options].  Variable i of the list stands at x = i;
// at each of its values the mean (the median) of summarize()'s variable
// over the rows that hold it, labelled by the value (its value label,
// eight characters of either), one variable's means joined by a line;
// a line across at the mean of every row (yline(): the build's value).
// Stata draws one connected plot; here the line and the labelled points
// are two layers of the page function dash_c_grmeanby (part "line" breaks
// between two variables), the user's line options on the first and the
// rest on the second.  Refusals as measured: by() r(191), plot() and
// addplot() r(198), no row or more values than half the observations
// r(1001) "too many values", no mean to draw the line at r(198).
// ================================================================
program define _dash_cmd_k_c_grmeanby
    version 19
    syntax varlist [if] [in] [aw fw], SUmmarize(varname) [MEDian *]
    mata: _dash_cmd_take(st_local("options"), "plot:plot addplot:addplot by:by lcolor:lc lwidth:lw lpattern:lp lstyle:lsty lalign:la connect:c cmissing:cmis color:col? pstyle:psty?")
    if `_ct_n_by' {
        display as error "option by() not allowed"
        exit 191
    }
    foreach _cg_o in plot addplot {
        if `_ct_n_`_cg_o'' {
            display as error "option `_cg_o'() not allowed"
            exit 198
        }
    }
    tempvar _cg_use _cg_g
    mark `_cg_use' [`weight'`exp'] `if' `in'
    local _cg_wv ""
    local _cg_wt ""
    if "`weight'" != "" {
        local _cg_wt "[`weight'`exp']"
        local _cg_we : subinstr local exp "=" ""
        capture confirm numeric variable `_cg_we'
        if !_rc & `: word count `_cg_we'' == 1 local _cg_wv `_cg_we'
    }
    // The values of each variable and Stata's text for each.
    mata: _dash_cmd_p = J(1, 0, "")
    local _cg_i 0
    local _cg_n 0
    local _cg_xl ""
    foreach _cg_f of local varlist {
        local ++_cg_i
        local _cg_xl `"`_cg_xl' `_cg_i' `"`_cg_f'"'"'
        quietly egen `_cg_g' = group(`_cg_f') if `_cg_use'
        quietly summarize `_cg_g', meanonly
        if r(N) == 0 error 1001
        local _cg_n = `_cg_n' + r(max)
        if 2 * `_cg_n' > _N error 1001
        drop `_cg_g'
        capture confirm numeric variable `_cg_f'
        if !_rc {
            quietly levelsof `_cg_f' if `_cg_use', local(_cg_lv)
            mata: _dash_cmd_p = _dash_cmd_p, ("f" + st_local("_cg_i") + "v", st_local("_cg_lv"))
            local _cg_vl : value label `_cg_f'
            local _cg_j 0
            foreach _cg_v of local _cg_lv {
                local ++_cg_j
                if "`_cg_vl'" == "" local _cg_t = string(`_cg_v')
                else local _cg_t : label `_cg_vl' `_cg_v' 8
                mata: _dash_cmd_p = _dash_cmd_p, ("f" + st_local("_cg_i") + "l" + st_local("_cg_j"), st_local("_cg_t"))
            }
        }
    }
    local _cg_stat = cond("`median'" == "", "mean", "median")
    capture quietly summarize `summarize' `_cg_wt' if `_cg_use', `=cond("`median'" == "", "meanonly", "detail")'
    local _cg_yl .
    if !_rc local _cg_yl = strtrim(strofreal(cond("`median'" == "", r(mean), r(p50)), "%18.0g"))
    if `_cg_yl' >= . {
        capture mata: mata drop _dash_cmd_p
        display as error "invalid line argument, ."
        exit 198
    }
    local _cg_t = cond("`median'" == "", "Means", "Medians")
    if "`weight'" != "" local _cg_t = "Weighted " + strlower("`_cg_t'")
    local _cg_t "`_cg_t' of `summarize'"
    local _cg_sl : variable label `summarize'
    if `"`macval(_cg_sl)'"' != "" mata: st_local("_cg_t", st_local("_cg_t") + ", " + st_local("_cg_sl"))
    local _cg_max = `_cg_i' + .5
    mata: st_local("_cg_def", "title(" + _dash_cmd_cq(st_local("_cg_t")) + ") ytitle(" + char(34) + char(34) + ") xtitle(" + char(34) + char(34) + ") yline(" + st_local("_cg_yl") + ") ylabel(, nogrid) xlabel(" + st_local("_cg_xl") + ", nogrid) xscale(range(.5 " + st_local("_cg_max") + ")) legend(off)")
    local _cg_lo "pstyle(p1) cmissing(n)"
    foreach _cg_o in color pstyle lcolor lwidth lpattern lstyle lalign connect cmissing {
        if `_ct_n_`_cg_o'' local _cg_lo `"`_cg_lo' `_cg_o'(`_ct_`_cg_o'')"'
    }
    mata: st_local("_cg_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_lay = ("line " + st_local("summarize") + " " + st_local("summarize"), st_local("_cg_lo"), "") \ ("scatter " + st_local("summarize") + " " + st_local("summarize"), "pstyle(p1) mlabel(" + st_local("summarize") + ") " + st_local("_ct_rest"), "")
    mata: _dash_cmd_ride_of(_dash_cmd_lay, st_local("_cg_ifin"), "", st_local("_cg_def"), "", "")
    capture mata: mata drop _dash_cmd_lay
    mata: _dash_cmd_p = ("var", st_local("summarize"), "factors", st_local("varlist"), "stat", st_local("_cg_stat"), "wvar", st_local("_cg_wv"), "also", strtrim(st_local("varlist") + " " + st_local("_cg_wv"))), _dash_cmd_p
    mata: _dash_cmd_layer(1, "line", (_dash_cmd_p, "part", "line", "y", "y", "x", "x", "yname", st_local("summarize"), "xname", "variable"))
    mata: _dash_cmd_layer(2, "scatter", (_dash_cmd_p, "part", "points", "y", "y", "x", "x", "yname", st_local("summarize"), "xname", "variable"))
    capture mata: mata drop _dash_cmd_p
    global dash__cm_n 2
end

// ================================================================
// _dash_cmd_k_c_dotplot <rest>  -- Stata's dotplot (WP-54 54-10;
// dotplot.ado read line by line, traced d_*): varname [if] [in] [,
// over(varname) ...] or varlist [if] [in] [, ...], with nx() ny() incr()
// mean median bar bounded center nogroup, the unlisted exact_y ylog xlog
// average(<egen function>), and twoway's options.  Stata's own command runs
// first without drawing (its unlisted showgr): its refusals and r(nx),
// r(ny) are Stata's.  The picture is dotplot.ado's one scatter of
// several y variables, a layer each here, all of the page function
// dash_c_dotplot:
//   the dots; with bar two rows of "-" at each dot's x (marker labels at
//   the centre, no marker); with mean or median a row of plus signs
// in the pstyles p1, p2 ... of their order.  The x axis: over()'s values
// by their labels, every incr()-th (at most 25), under over()'s label;
// the variables' labels for a list; "Frequency" for one column, which
// counts.  Its range and labels are the build's.  The user's options are
// the first layer's, as a single style is the first variable's in Stata;
// msymbol() is a list, a symbol a layer, and typed it replaces the whole
// of dotplot's own (measured: with bar, msymbol(Oh) draws the rows as
// circles).  Refusals as measured: by() r(198), over() with a list
// r(198), incr(0) r(198), mean with median r(198), plot() and addplot()
// r(198), a marker label option with a list r(198), no observations
// r(2000).
// ================================================================
program define _dash_cmd_k_c_dotplot, rclass
    version 19
    syntax varlist(numeric) [if] [in] [, *]
    mata: _dash_cmd_take(st_local("options"), "over:over nx:nx ny:ny bounded:bo! incr:i centre:ce! center:ce! bar:b! mean:mean! median:med! nogroup:nogr! group:gr! exact_y:ex! average:av ylog:ylo! xlog:xlo! showgr:showgr! msymbol:ms plot:plot addplot:addplot")
    quietly dotplot `varlist' `if' `in', `macval(options)' showgr
    local _cd_nx = r(nx)
    local _cd_ny = r(ny)
    foreach _cd_o in plot addplot {
        if `_ct_n_`_cd_o'' {
            display as error "option `_cd_o'() not allowed"
            exit 198
        }
    }
    local _cd_n : word count `varlist'
    gettoken _cd_v : varlist
    local _cd_centre = `_ct_n_centre' | `_ct_n_center'
    local _cd_stat = cond(`_ct_n_mean', "mean", cond(`_ct_n_median', "median", strtrim(`"`_ct_average'"')))
    local _cd_fns count iqr kurt mad max mdev mean median min mode pc pctile rank sd skew std total
    // average() names an egen function of one variable (measured:
    // dotplot_average_truth.json); the page function computes these.
    if "`_cd_stat'" != "" & !`: list _cd_stat in _cd_fns' {
        display as error "dash: dotplot's average() takes count, iqr, kurt, mad, max, mdev, mean, median, min, mode, pc, pctile, rank, sd, skew, std or total."
        exit 198
    }
    local _cd_incr = cond(`_ct_n_incr', real("`_ct_incr'"), 1)
    tempvar _cd_use _cd_x
    mark `_cd_use' `if' `in'
    local _cd_ov ""
    local _cd_xl ""
    local _cd_xt ""
    mata: _dash_cmd_p = J(1, 0, "")
    if `_ct_n_over' {
        unab _cd_ov : `_ct_over'
        // The x axis as dotplot.ado writes it: a text variable by its
        // codes in order, a number by its value label.
        tempname _cd_lab
        local _cd_mine 1
        capture confirm string variable `_cd_ov'
        if !_rc {
            quietly encode `_cd_ov', generate(`_cd_x') label(`_cd_lab')
            mata: _dash_cmd_p = _dash_cmd_p, ("otext", "1")
            quietly levelsof `_cd_x' if `_cd_use' & `_cd_v' < ., local(_cd_lv)
            foreach _cd_c of local _cd_lv {
                local _cd_t : label `_cd_lab' `_cd_c'
                mata: _dash_cmd_p = _dash_cmd_p, ("o" + st_local("_cd_c"), st_local("_cd_t"))
            }
        }
        else {
            quietly generate `_cd_x' = `_cd_ov'
            local _cd_vl : value label `_cd_ov'
            if "`_cd_vl'" == "" label define `_cd_lab' 0 "0"
            else {
                local _cd_lab `_cd_vl'
                local _cd_mine 0
            }
        }
        markout `_cd_use' `_cd_v' `_cd_x'
        quietly replace `_cd_x' = . if !`_cd_use'
        local _cd_xt : variable label `_cd_ov'
        if `"`macval(_cd_xt)'"' == "" local _cd_xt `_cd_ov'
        quietly levelsof `_cd_x', local(_cd_lv)
        local _cd_cols : word count `_cd_lv'
        if `_cd_cols' / `_cd_incr' > 25 local _cd_incr = int(`_cd_cols' / 25) + 1
        local _cd_last .
        forvalues _cd_j = 1(`_cd_incr')`_cd_cols' {
            local _cd_x0 = float(`: word `_cd_j' of `_cd_lv'')
            local _cd_x1 = round(`_cd_x0', .01)
            if `_cd_x1' != `_cd_last' {
                local _cd_last = `_cd_x1'
                local _cd_t : label `_cd_lab' `_cd_x0'
                local _cd_xl `"`macval(_cd_xl)' `_cd_last' `"`macval(_cd_t)'"'"'
            }
        }
        if `_cd_mine' capture label drop `_cd_lab'
        quietly summarize `_cd_x', meanonly
        local _cd_min = r(min)
        local _cd_max = r(max)
    }
    else {
        markout `_cd_use' `=cond(`_cd_n' == 1, "`_cd_v'", "")'
        local _cd_cols `_cd_n'
        local _cd_min .
        local _cd_max .
        local _cd_i 0
        foreach _cd_f of local varlist {
            local ++_cd_i
            if `_cd_n' > 1 {
                local _cd_t : variable label `_cd_f'
                if `"`macval(_cd_t)'"' == "" local _cd_t `_cd_f'
                local _cd_xl `"`macval(_cd_xl)' `_cd_i' `"`macval(_cd_t)'"'"'
            }
            quietly count if `_cd_use' & `_cd_f' < .
            if r(N) {
                if `_cd_min' >= . local _cd_min `_cd_i'
                local _cd_max `_cd_i'
            }
        }
    }
    // The x axis's range (dotplot.ado Xoffset).
    if `_ct_n_xlog' local _cd_xr = log(`_cd_max') - log(`_cd_min')
    else local _cd_xr = `_cd_max' - `_cd_min'
    if abs(`_cd_xr') < 1e-6 local _cd_xr 1
    local _cd_off = 0.5 * (`_cd_xr' / `_cd_cols')
    if `_ct_n_xlog' {
        local _cd_lo = exp(log(`_cd_min') - `_cd_off' * (1 + `_cd_centre'))
        local _cd_hi = exp(log(`_cd_max') + `_cd_off' * 2)
    }
    else {
        local _cd_lo = `_cd_min' - `_cd_off' * (1 + `_cd_centre')
        local _cd_hi = `_cd_max' + `_cd_off' * 2
    }
    if !`_cd_centre' & `_cd_cols' == 1 {
        local _cd_xl ""
        local _cd_xt "Frequency"
        local _cd_lo 0
        local _cd_hi = `_cd_nx' / `_cd_xr'
    }
    // The y axis: the variable's label, none for a list; the variables'
    // format when they share one.
    local _cd_yt ""
    if `_cd_n' == 1 {
        local _cd_yt : variable label `_cd_v'
        if `"`macval(_cd_yt)'"' == "" local _cd_yt `_cd_v'
    }
    local _cd_fmt : format `_cd_v'
    foreach _cd_f of local varlist {
        if "`: format `_cd_f''" != "`_cd_fmt'" local _cd_fmt %9.0g
    }
    mata: st_local("_cd_def", "ylabel(, nogrid format(" + st_local("_cd_fmt") + ")) xlabel(" + st_local("_cd_xl") + ", nogrid" + (strtrim(st_local("_cd_xl")) == "" ? " format(%9.0g)" : "") + ") ytitle(" + _dash_cmd_cq(st_local("_cd_yt")) + ") xtitle(" + _dash_cmd_cq(st_local("_cd_xt")) + ") xscale(range(" + st_local("_cd_lo") + " " + st_local("_cd_hi") + ")" + (st_local("_ct_n_xlog") != "0" ? " log" : "") + ") legend(off)" + (st_local("_ct_n_ylog") != "0" ? " yscale(log)" : ""))
    // The layers: the dots, the bars' two rows, the mean's or median's.
    local _cd_bar = `_ct_n_bar'
    local _cd_k = 1 + 2 * `_cd_bar' + ("`_cd_stat'" != "")
    local _cd_own - msymbol(none) msymbol(none) msymbol(plus)
    if !`_cd_bar' local _cd_own - msymbol(plus)
    local _cd_also : list varlist - _cd_v
    local _cd_also `_cd_also' `_cd_ov'
    mata: _dash_cmd_p = ("var", st_local("_cd_v"), "list", st_local("varlist"), "over", st_local("_cd_ov"), "also", st_local("_cd_also"), "ny", st_local("_cd_ny"), "nx", (st_local("_ct_n_nx") != "0" ? st_local("_cd_nx") : "0"), "bounded", st_local("_ct_n_bounded"), "exact", strofreal(st_local("_ct_n_exact_y") != "0" | st_local("_ct_n_nogroup") != "0"), "centre", st_local("_cd_centre"), "stat", st_local("_cd_stat"), "bar", st_local("_cd_bar"), "ylog", st_local("_ct_n_ylog"), "xlog", st_local("_ct_n_xlog"), "x", "x", "xname", (st_local("_cd_xt") != "" ? st_local("_cd_xt") : "x")), _dash_cmd_p
    mata: _dash_cmd_lay = J(0, 3, "")
    local _cd_low = cond("`_cd_stat'" == "mean", "Mean less SD", "Lower quartile")
    local _cd_upp = cond("`_cd_stat'" == "mean", "Mean plus SD", "Upper quartile")
    forvalues _cd_i = 1/`_cd_k' {
        local _cd_o : word `_cd_i' of `_cd_own'
        if "`_cd_o'" == "-" local _cd_o ""
        // A symbol typed for the layer stands; one typed for any layer
        // takes dotplot's own from every layer.
        if `_ct_n_msymbol' {
            local _cd_o : word `_cd_i' of `_ct_msymbol'
            if !inlist("`_cd_o'", "", ".") local _cd_o "msymbol(`_cd_o')"
            else local _cd_o ""
        }
        if `_cd_i' == 1 {
            mata: _dash_cmd_lay = _dash_cmd_lay \ ("scatter " + st_local("_cd_v") + " " + st_local("_cd_v"), st_local("_cd_o"), "")
            mata: _dash_cmd_layer(1, "scatter", (_dash_cmd_p, "y", "y", "yname", (st_local("_cd_yt") != "" ? st_local("_cd_yt") : "y")))
        }
        else if `_cd_bar' & `_cd_i' <= 3 {
            mata: _dash_cmd_lay = _dash_cmd_lay \ ("scatter " + st_local("_cd_v") + " " + st_local("_cd_v"), st_local("_cd_o") + " mlabel(" + st_local("_cd_v") + ") mlabposition(0)", "")
            mata: _dash_cmd_layer(`_cd_i', "scatter", (_dash_cmd_p, "y", "b" + strofreal(`_cd_i' - 1), "yname", st_local(`_cd_i' == 2 ? "_cd_low" : "_cd_upp"), "pick", "0"))
        }
        else {
            mata: _dash_cmd_lay = _dash_cmd_lay \ ("scatter " + st_local("_cd_v") + " " + st_local("_cd_v"), st_local("_cd_o"), "")
            mata: _dash_cmd_layer(`_cd_i', "scatter", (_dash_cmd_p, "y", "m", "yname", strproper(st_local("_cd_stat")), "pick", "0"))
        }
    }
    mata: st_local("_cd_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_ride_of(_dash_cmd_lay, st_local("_cd_ifin"), "", st_local("_cd_def") + " " + st_local("_ct_rest"), "", "")
    capture mata: mata drop _dash_cmd_lay
    capture mata: mata drop _dash_cmd_p
    global dash__cm_n `_cd_k'
    return scalar nx = `_cd_nx'
    return scalar ny = `_cd_ny'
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
// _dash_cmd_k_c_lowess  -- lowess's grammar
// ================================================================
// Stata's lowess (lowess.ado, read line by line; traced,
// cmd_traced_calls_truth.json lo_*): yvar xvar [if] [in] [, nograph
// generate() adjust logit sort bwidth() mean noweight plotopts()
// lineopts() rlopts() plot() addplot() by() twoway's options], drawn as
//   (scatter y x, msymbol(.) <titles> ytitle() xtitle() <options>
//    <plotopts>)
//   (line <smooth> x, pstyle(p2) <rlopts> <lineopts>) || <plot> || <addplot>
// The smooth is at every row's x, which is what twoway's lowess type
// draws: both layers are twoway's own, counted again by twoway's rules.
// Titles: "Lowess smoother" ("Running mean smoother" under mean), the
// subtitles "Logit transformed smooth" and "Mean adjusted smooth", the
// note "bandwidth = <#>" (.8 when bwidth() is not inside 0 and 1); logit
// hides the points and draws the line in the first style.  No legend
// unless plot() or addplot() is typed.  Under by() the titles, the note
// and the legend are by()'s, each unless by() has its own.  generate()
// and nograph are Stata's own command's (D112, D115); r() holds nothing,
// as after Stata's.
// ================================================================
program define _dash_cmd_k_c_lowess, rclass
    version 19
    syntax varlist(min=2 max=2 numeric ts) [if] [in] [, *]
    mata: _dash_cmd_take(st_local("options"), "nograph:nog! generate:gen adjust:a! logit:lo! sort:s! bwidth:bw mean:m! noweight:now! plotopts:plotop lineopts:lineop rlopts:rlop plot:plot addplot:addplot by:by")
    if `_ct_n_nograph' {
        lowess `varlist' `if' `in', `macval(options)'
        exit
    }
    gettoken _cl_y _cl_x : varlist
    local _cl_x `_cl_x'
    // by(): its variables, and its own options.
    local _cl_byv ""
    local _cl_byo ""
    if `_ct_n_by' {
        gettoken _cl_byv _cl_byo : _ct_by, parse(",")
        if `"`_cl_byv'"' == "," {
            local _cl_byv ""
        }
        else gettoken _cl_c _cl_byo : _cl_byo, parse(",")
        if `"`_cl_byv'"' == "" {
            display as error "option by() requires a varlist"
            exit 198
        }
        marksample _cl_use
        tempvar _cl_g
        quietly egen long `_cl_g' = group(`_cl_byv') if `_cl_use', missing
        quietly summarize `_cl_g', meanonly
        if r(N) & r(max) < 2 {
            display as error "by() variable takes on only one value"
            exit 198
        }
    }
    // What computes: Stata's own names for them.
    local _cl_calc ""
    foreach _cl_o in adjust logit mean noweight {
        if `_ct_n_`_cl_o'' local _cl_calc `_cl_calc' `_cl_o'
    }
    local _cl_bw .8
    if `_ct_n_bwidth' {
        capture confirm number `_ct_bwidth'
        if _rc {
            display as error "option bwidth() incorrectly specified"
            exit 198
        }
        if `_ct_bwidth' > 0 & `_ct_bwidth' < 1 local _cl_bw `_ct_bwidth'
    }
    if `_ct_n_generate' {
        local _cl_gby ""
        if "`_cl_byv'" != "" local _cl_gby by(`_cl_byv')
        lowess `varlist' `if' `in', generate(`_ct_generate') bwidth(`_cl_bw') `_cl_calc' `_cl_gby' nograph
        global dash__cm_gen `_ct_generate'
    }
    capture local _cl_yt : variable label `_cl_y'
    if `"`macval(_cl_yt)'"' == "" local _cl_yt `_cl_y'
    capture local _cl_xt : variable label `_cl_x'
    if `"`macval(_cl_xt)'"' == "" local _cl_xt `_cl_x'
    local _cl_bt : display %9.0g `_cl_bw'
    local _cl_bt = string(`_cl_bt')
    local _cl_title = cond(`_ct_n_mean', "Running mean smoother", "Lowess smoother")
    local _cl_shown = `: length local _ct_plot' | `: length local _ct_addplot'
    // by()'s own title, subtitle, note and legend stand for the command's.
    mata: _dash_cmd_take(st_local("_cl_byo"), "title:ti? subtitle:sub? note:note? legend:leg?")
    local _cl_byo : copy local _ct_rest
    mata: st_local("_cl_t", (st_local("_ct_n_title") != "0" ? "" : "title(" + _dash_cmd_cq(st_local("_cl_title")) + ")"))
    if !`_ct_n_subtitle' {
        if `_ct_n_logit' mata: st_local("_cl_t", st_local("_cl_t") + " subtitle(" + _dash_cmd_cq("Logit transformed smooth") + ")")
        if `_ct_n_adjust' mata: st_local("_cl_t", st_local("_cl_t") + " subtitle(" + _dash_cmd_cq("Mean adjusted smooth") + (st_local("_ct_n_logit") != "0" ? ", suffix" : "") + ")")
    }
    if !`_ct_n_note' mata: st_local("_cl_t", st_local("_cl_t") + " note(" + _dash_cmd_cq("bandwidth = " + st_local("_cl_bt")) + ")")
    mata: st_local("_cl_lab", "label(2 " + _dash_cmd_cq("lowess: " + st_local("_cl_yt")) + ")")
    if !`_ct_n_legend' local _cl_t `"`macval(_cl_t)' legend(`macval(_cl_lab)' `=cond(`_cl_shown', "", "off")')"'
    mata: st_local("_cl_g", "ytitle(" + _dash_cmd_cq(st_local("_cl_yt")) + ") xtitle(" + _dash_cmd_cq(st_local("_cl_xt")) + ")")
    if "`_cl_byv'" != "" local _cl_g `"`macval(_cl_g)' by(`_cl_byv', `macval(_cl_t)' `macval(_cl_byo)')"'
    else local _cl_g `"`macval(_cl_t)' `macval(_cl_g)'"'
    mata: _dash_cmd_take(st_local("options"), "nograph:nog! generate:gen adjust:a! logit:lo! sort:s! bwidth:bw mean:m! noweight:now! plotopts:plotop lineopts:lineop rlopts:rlop plot:plot addplot:addplot by:by")
    local _cl_sym = cond(`_ct_n_logit', "none", ".")
    local _cl_ps = cond(`_ct_n_logit', "p1", "p2")
    mata: _dash_cmd_lay = ("scatter " + st_local("varlist"), "msymbol(" + st_local("_cl_sym") + ")", "") \ ("lowess " + st_local("varlist"), "bwidth(" + st_local("_cl_bw") + ") " + st_local("_cl_calc") + " pstyle(" + st_local("_cl_ps") + ") " + st_local("_ct_rlopts") + " " + st_local("_ct_lineopts"), "")
    mata: _dash_cmd_layer(1, "scatter", ("own", "1"))
    mata: _dash_cmd_layer(2, "lowess", ("own", "1"))
    mata: st_local("_cl_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_ride_of(_dash_cmd_lay, st_local("_cl_ifin"), "", st_local("_cl_g") + " " + st_local("_ct_rest") + " " + st_local("_ct_plotopts"), st_local("_ct_plot"), st_local("_ct_addplot"))
    capture mata: mata drop _dash_cmd_lay
    global dash__cm_n 2
end

// ================================================================
// _dash_cmd_k_c_lpoly  -- lpoly's grammar
// ================================================================
// Stata's lpoly (lpoly.ado, read line by line; traced,
// cmd_traced_calls_truth.json lp_*): yvar xvar [if] [in] [fw aw] [, ci
// generate() at() n() degree() bwidth() pwidth() var() se() level()
// kernel() nograph noscatter, the old kernel words, lineopts() ciopts()
// addplot() twoway's options].  Stata's own command runs first with
// nograph (D112): its refusals (by() and plot() among them), its "(n()
// set to #)" line, r() and the variables of generate() and se() are
// Stata's.  With nograph typed that is all (D115).  The picture:
//   the band (ci, or pwidth() or var()): an area in the ci style, the
//   page function's (dash_c_lpoly)
//   the points, in the first style, with the user's options
//   the smooth: a line in the second style (the first under
//   noscatter), the page function's, broken where the smooth is missing
//   (twoway's lpoly type joins across, measured 10dec2026)
// title "Local polynomial smooth", the note "kernel = <name>, degree =
// <#>, bandwidth = <#>[, pwidth = <#>]".  No legend unless the band or
// addplot() is there; the band is named "<level>% CI", the smooth
// "lpoly smooth", in one row unless the scheme says otherwise
// (lpoly_legend_usescheme).  The bandwidth is passed on only when typed,
// so a filter move finds the kept rows' own.
// ================================================================
program define _dash_cmd_k_c_lpoly, rclass
    version 19
    syntax varlist(min=2 max=2 numeric) [if] [in] [fw aw] [, *]
    local _cp_wt ""
    if "`weight'" != "" local _cp_wt "[`weight'`exp']"
    mata: _dash_cmd_take(st_local("options"), "ci:ci! generate:gen at:at n:n degree:deg bwidth:bw pwidth:pw var:v se:se level:l kernel:k nograph:nogr! noscatter:nosc! biweight:bi! cosine:cos! epanechnikov:ep! gaussian:gau! parzen:par! rectangle:rec! triangle:tri! epan2:epan2! generateci:generateci generatevar:generatevar lineopts:lineop ciopts:ciop addplot:addplot plot:plot by:by legend:leg? scheme:sch?")
    if `_ct_n_nograph' {
        lpoly `varlist' `if' `in' `_cp_wt', `macval(options)'
        return add
        exit
    }
    if `_ct_n_plot' {
        display as error "option plot() not allowed"
        exit 198
    }
    // Stata's command, undrawn: the options that compute, and by(),
    // which it refuses.
    local _cp_own ""
    foreach _cp_o in generate at n degree bwidth pwidth var se level kernel generateci generatevar by {
        if `_ct_n_`_cp_o'' local _cp_own `"`_cp_own' `_cp_o'(`_ct_`_cp_o'')"'
    }
    foreach _cp_o in ci biweight cosine epanechnikov gaussian parzen rectangle triangle epan2 {
        if `_ct_n_`_cp_o'' local _cp_own `"`_cp_own' `_cp_o'"'
    }
    lpoly `varlist' `if' `in' `_cp_wt', `_cp_own' nograph
    local _cp_bw = r(bwidth)
    local _cp_pw = r(pwidth)
    local _cp_kern `r(kernel)'
    local _cp_deg = r(degree)
    return add
    global dash__cm_gen `_ct_generate' `_ct_se' `_ct_generateci' `_ct_generatevar'
    local _cp_ci = `_ct_n_ci' | `_ct_n_pwidth' | `_ct_n_var' | `_ct_n_generateci' | `_ct_n_generatevar'
    local _cp_level = cond(`_ct_n_level', "`_ct_level'", "`c(level)'")
    gettoken _cp_y _cp_x : varlist
    local _cp_x `_cp_x'
    local _cp_n = cond(`_ct_n_n', "`_ct_n'", "50")
    if `_cp_n' <= 1 local _cp_n 50
    if `_cp_n' > _N local _cp_n = _N
    local _cp_yt : variable label `_cp_y'
    if `"`macval(_cp_yt)'"' == "" local _cp_yt `_cp_y'
    local _cp_xt : variable label `_cp_x'
    if `"`macval(_cp_xt)'"' == "" local _cp_xt `_cp_x'
    local _cp_note "kernel = `_cp_kern', degree = `_cp_deg', bandwidth = `=string(round(`_cp_bw', 0.01))'"
    if `_cp_ci' local _cp_note "`_cp_note', pwidth = `=string(round(`_cp_pw', 0.01))'"
    mata: st_local("_cp_g", "title(" + _dash_cmd_cq("Local polynomial smooth") + ") note(" + _dash_cmd_cq(st_local("_cp_note")) + ") ytitle(" + _dash_cmd_cq(st_local("_cp_yt")) + ") xtitle(" + _dash_cmd_cq(st_local("_cp_xt")) + ")")

    // The weight the page function reads, and a bandwidth or a variance
    // that is a variable's (with at()).
    local _cp_wv ""
    if "`weight'" != "" {
        local _cp_we : subinstr local exp "=" ""
        capture confirm numeric variable `_cp_we'
        if !_rc & `: word count `_cp_we'' == 1 local _cp_wv `_cp_we'
    }
    local _cp_wty = cond("`weight'" == "", "", substr("`weight'", 1, 1) + "w")
    local _cp_bwn ""
    local _cp_bwv ""
    if `_ct_n_bwidth' {
        capture confirm number `_ct_bwidth'
        if !_rc local _cp_bwn `_ct_bwidth'
        else unab _cp_bwv : `_ct_bwidth'
    }
    local _cp_vn ""
    local _cp_vv ""
    if `_ct_n_var' {
        capture confirm number `_ct_var'
        if !_rc local _cp_vn `_ct_var'
        else unab _cp_vv : `_ct_var'
    }
    mata: _dash_cmd_p0 = ("var", st_local("_cp_y"), "xvar", st_local("_cp_x"), "degree", st_local("_cp_deg"), "kernel", st_local("_cp_kern"), "n", st_local("_cp_n"), "level", st_local("_cp_level"), "wtype", st_local("_cp_wty"), "also", st_local("_cp_x") + " " + st_local("_cp_wv") + " " + st_local("_ct_at") + " " + st_local("_cp_bwv") + " " + st_local("_cp_vv"))
    foreach _cp_o in wv:wvar bwn:bw bwv:bwvar vn:varv vv:varvar {
        gettoken _cp_a _cp_b : _cp_o, parse(":")
        local _cp_b : subinstr local _cp_b ":" ""
        if "`_cp_`_cp_a''" != "" mata: _dash_cmd_p0 = _dash_cmd_p0, (st_local("_cp_b"), st_local("_cp_" + st_local("_cp_a")))
    }
    if `_ct_n_at' mata: _dash_cmd_p0 = _dash_cmd_p0, ("at", st_local("_ct_at"))
    if `_ct_n_pwidth' mata: _dash_cmd_p0 = _dash_cmd_p0, ("pw", st_local("_ct_pwidth"))

    local _cp_k 0
    local _cp_leg ""
    local _cp_gv = cond(`_ct_n_at', "`_ct_at'", "`_cp_x'")
    mata: _dash_cmd_lay = J(0, 3, "")
    if `_cp_ci' {
        local ++_cp_k
        mata: _dash_cmd_lay = _dash_cmd_lay \ ("rarea " + st_local("_cp_y") + " " + st_local("_cp_y") + " " + st_local("_cp_gv"), "sort cmissing(n) pstyle(ci) " + st_local("_ct_ciopts"), "")
        mata: _dash_cmd_layer(`_cp_k', "rarea", (_dash_cmd_p0, "part", "ci", "y", "lo", "y2", "hi", "x", "gx", "yname", st_local("_cp_level") + "% CI, lower", "y2name", st_local("_cp_level") + "% CI, upper", "xname", st_local("_cp_xt")))
        local _cp_leg `"label(`_cp_k' "`_cp_level'% CI")"'
    }
    local _cp_ps p1
    local _cp_rest : copy local _ct_rest
    if !`_ct_n_noscatter' {
        local ++_cp_k
        local _cp_ps p2
        mata: _dash_cmd_lay = _dash_cmd_lay \ ("scatter " + st_local("varlist"), "pstyle(p1) " + st_local("_ct_rest"), "")
        mata: _dash_cmd_layer(`_cp_k', "scatter", ("own", "1"))
        local _cp_rest ""
    }
    local ++_cp_k
    mata: _dash_cmd_lay = _dash_cmd_lay \ ("line " + st_local("_cp_y") + " " + st_local("_cp_gv"), "sort cmissing(n) pstyle(" + st_local("_cp_ps") + ") " + st_local("_ct_lineopts") + " " + st_local("_cp_rest"), "")
    mata: _dash_cmd_layer(`_cp_k', "line", (_dash_cmd_p0, "part", "at", "y", "s", "x", "gx", "yname", "lpoly smooth", "xname", st_local("_cp_xt")))
    local _cp_rest ""
    capture mata: mata drop _dash_cmd_p0
    local _cp_leg `"`_cp_leg' label(`_cp_k' "lpoly smooth")"'
    // The legend, as lpoly.ado decides it.
    if !`_ct_n_legend' {
        local _cp_rows ""
        if `_cp_ci' & !`: length local _ct_addplot' {
            local _cp_use yes
            local _cp_sch `c(scheme)'
            if `_ct_n_scheme' local _cp_sch `_ct_scheme'
            capture {
                .__dash_lps = .scheme.new, scheme(`_cp_sch')
                local _cp_use "`.__dash_lps.style yesno scheme lpoly_legend_usescheme'"
            }
            capture classutil drop .__dash_lps
            if "`_cp_use'" != "yes" local _cp_rows rows(1)
        }
        local _cp_off = cond(!`_cp_ci' & !`: length local _ct_addplot', "off", "")
        local _cp_g `"`macval(_cp_g)' legend(`_cp_rows' `_cp_leg' `_cp_off')"'
    }
    // The x labels follow the first plot's x variable: Stata's grid
    // variable has no format of the x variable's ("2000", where the
    // points' own axis reads "2,000"; measured 10dec2026).
    if (`_cp_ci' | `_ct_n_noscatter') & !`_ct_n_at' local _cp_g `"`macval(_cp_g)' xlabel(, format(%10.0g))"'
    mata: st_local("_cp_ifin", st_local("if") + " " + st_local("in"))
    mata: _dash_cmd_ride_of(_dash_cmd_lay, st_local("_cp_ifin"), st_local("_cp_wt"), st_local("_cp_g") + " " + st_local("_cp_rest"), "", st_local("_ct_addplot"))
    capture mata: mata drop _dash_cmd_lay
    global dash__cm_n `_cp_k'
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
            // A declared name with nothing between its parentheses is
            // the command's own still, as Stata takes it (lowess mpg
            // weight, lineopts() draws): `syntax' takes the token and
            // fills nothing, so the name is read again with an argument;
            // the token is counted and says nothing.
            local _cs_bare 0
            if "`_cs_hit'" == "" {
                mata: st_local("_cs_bare", strofreal(ustrregexm(_dash_cmd_tok[`_cs_i'], "^[a-z_0-9]+\([ ]*\)$")))
                if `_cs_bare' {
                    mata: st_local("0", ", " + ustrregexrf(_dash_cmd_tok[`_cs_i'], "\([ ]*\)$", "(x)"))
                    capture syntax [, `_cs_decl' ]
                    if _rc == 0 {
                        foreach _cs_o of local _cs_names {
                            if `: length local `_cs_o'' local _cs_hit "`_cs_o'"
                        }
                    }
                }
            }
            if "`_cs_hit'" == "" {
                // an empty token: nothing typed between two blanks
                mata: _dash_cmd_rest = _dash_cmd_rest + " " + _dash_cmd_tok[`_cs_i']
                continue
            }
            if !`_cs_bare' mata: _dash_cmd_own = _dash_cmd_own + " " + _dash_cmd_tok[`_cs_i']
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
    local _needed _dash_cmd_only _dash_cmd_bg_chains _dash_cmd_decl _dash_cmd_row _dash_cmd_known _dash_cmd_take _dash_cmd_layer _dash_cmd_cq _dash_cmd_ride_two _dash_cmd_ride_of _dash_cmd_sp_part _dash_cmd_sp_layer _dash_cmd_sp_mx _dash_cmd_sp_box _dash_cmd_sp_box_at _dash_cmd_sp_box_put _dash_cmd_sp_ride _dash_cmd_sp_roc _dash_cmd_sp_panel _dash_cmd_sp_grid _dash_cmd_sp_bars _dash_cmd_sp_var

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
