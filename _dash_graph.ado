*! _dash_graph.ado -- WP-52 PD-52.2: the entry program of dash's graph
*! families (graph bar, graph hbar, graph dot and graph pie), _dash_graph, and its
*! helpers.  _dash_graph reads what every family shares and hands its
*! pieces back; dash.ado's _dash_family runs dash's stages on them, since
*! a program of this file cannot call a program of dash.ado (WP-52 EN-3,
*! D93).  _dash_require_graph_mata is the guard of dash_graph.mata, as
*! _dash_require_mata (dash.ado) is of dash_parse.mata.
// ================================================================
// _dash_graph <key><rest as typed>  -- a graph family's command parsed
// (WP-52 EN-3)
// ================================================================
// <key> is a key of the table of first words (tables/first_words.tsv).
// The family's own grammar is one program a key:
//     _dash_graph_k_<key> <text_sc> <opts_sc> <plot_sc> <vars_sc> <touse>
// rclass, its first four arguments the names of string scalars read and
// written by value, its fifth a variable that is 1 on the rows if, in
// and the weight keep.  In: <text_sc> the text before the top-level comma
// without if and in, a typed weight as " [<type>=<exp>]" at its end;
// <opts_sc> the text after that comma.  Out: <opts_sc> with the family's
// own options taken out, <plot_sc> one plot's JSON object, <vars_sc> the
// variables it needs.  It refuses in Stata's words and returns the Stata
// command's r().  A grammar that leaves <plot_sc> empty has said why
// nothing is drawn, as Stata does with return code 0 (graph pie of no
// positive sum): _dash_family then builds nothing.
//
// Read here for every family: the text is UTF-8; joining another plot
// with || is refused (_dash_graph_overlay); if, in and the weight
// (iweights are -syntax-'s own refusal).  Handed back to _dash_family
// through the stage hand-over: _gf_key _gf_plot _gf_vars _gf_opts _gf_if
// _gf_in _gf_seg _gf_rest.  The text is read by value throughout.
// ================================================================
program _dash_graph, rclass
    version 19
    _dash_require_graph_mata
    mata: st_local("_gf_key", ustrregexm(st_local("0"), "^[ ]*([a-z_][a-z0-9_]*)") ? ustrregexs(1) : "")
    mata: st_local("_gf_rest", ustrregexm(st_local("0"), "^[ ]*[a-z_][a-z0-9_]*") ? substr(st_local("0"), strlen(ustrregexs(0)) + 1, .) : st_local("0"))
    mata: st_local("_gf_known", strofreal(st_local("_gf_key") != "" & anyof(_dash_first_words()[., 5], st_local("_gf_key"))))
    if !`_gf_known' {
        display as error "dash: internal error: _dash_graph was asked for a type that does not exist."
        exit 198
    }
    // This file's own grammars are private to it, where -program list-
    // does not see them: they are named here.  Another key's grammar is a
    // program in memory.
    local _gf_own gbar ghbar gdot gpie gbox ghbox gmatrix
    if !`: list _gf_key in _gf_own' capture program list _dash_graph_k_`_gf_key'
    else capture
    if _rc {
        display as error "dash: internal error: `_gf_key' has no drawing code yet."
        exit 198
    }
    mata: _dash_check_utf8(strtrim(st_local("_gf_rest")))
    mata: _dash_graph_overlay(st_local("_gf_rest"), st_local("_gf_key"))
    if "`_go_rc'" != "" {
        mata: _dash_say("err", "", st_local("_go_msg"), "")
        exit `_go_rc'
    }
    mata: _dash_comma_pos(st_local("_gf_rest"), "_gf_cp")
    mata: st_local("_gf_seg", strtoreal(st_local("_gf_cp")) ? substr(st_local("_gf_rest"), 1, strtoreal(st_local("_gf_cp")) - 1) : st_local("_gf_rest"))
    mata: st_local("_gf_opts", strtoreal(st_local("_gf_cp")) ? substr(st_local("_gf_rest"), strtoreal(st_local("_gf_cp")) + 1, .) : "")
    mata: _dash_graph_parens(st_local("_gf_seg"))
    if "`_go_rc'" != "" {
        mata: _dash_say("err", "", st_local("_go_msg"), "")
        exit `_go_rc'
    }
    local 0 : copy local _gf_seg
    syntax [anything(equalok)] [if] [in] [aweight fweight pweight]
    local _gf_if : copy local if
    local _gf_in : copy local in
    marksample _gf_touse, novarlist
    tempname text_sc opts_sc plot_sc vars_sc
    mata: st_strscalar(st_local("text_sc"), st_local("anything") + (st_local("weight") != "" ? " [" + st_local("weight") + st_local("exp") + "]" : ""))
    mata: st_strscalar(st_local("opts_sc"), st_local("_gf_opts"))
    mata: st_strscalar(st_local("plot_sc"), "")
    mata: st_strscalar(st_local("vars_sc"), "")
    capture noisily _dash_graph_k_`_gf_key' `text_sc' `opts_sc' `plot_sc' `vars_sc' `_gf_touse'
    local _gf_rc = _rc
    if `_gf_rc' {
        capture scalar drop `text_sc' `opts_sc' `plot_sc' `vars_sc'
        exit `_gf_rc'
    }
    return add
    mata: st_local("_gf_plot", st_strscalar(st_local("plot_sc")))
    mata: st_local("_gf_vars", st_strscalar(st_local("vars_sc")))
    mata: st_local("_gf_opts", st_strscalar(st_local("opts_sc")))
    capture scalar drop `text_sc' `opts_sc' `plot_sc' `vars_sc'
    mata: _dash_stg_put("_gf_key _gf_plot _gf_vars _gf_opts _gf_if _gf_in _gf_seg _gf_rest")
end

// ================================================================
// _dash_graph_k_gbar, _dash_graph_k_ghbar -- graph bar's and graph
// hbar's grammar (WP-52 GB-1): one program, _dash_gbar_main, under the
// two keys
// ================================================================
program _dash_graph_k_gbar, rclass
    version 19
    _dash_gbar_main gbar `0'
    return add
end

program _dash_graph_k_ghbar, rclass
    version 19
    _dash_gbar_main ghbar `0'
    return add
end

// ================================================================
// _dash_graph_k_gdot -- graph dot's grammar (WP-52 GD-1): graph bar's,
// read by graph dot's table of options (D-52-07.a)
// ================================================================
program _dash_graph_k_gdot, rclass
    version 19
    _dash_gbar_main gdot `0'
    return add
end

// ================================================================
// _dash_graph_k_gbox, _dash_graph_k_ghbox -- graph box's and graph
// hbox's grammar (WP-53 BH-1): graph bar's, read by the box table of
// options, the y variables a plain varlist (no statistic: a box is its
// variable's quartiles)
// ================================================================
program _dash_graph_k_gbox, rclass
    version 19
    _dash_gbar_main gbox `0'
    return add
end

program _dash_graph_k_ghbox, rclass
    version 19
    _dash_gbar_main ghbox `0'
    return add
end

// ================================================================
// _dash_graph_k_gpie -- graph pie's grammar (WP-53 PE-3)
// ================================================================
// Stata's three forms, read as Stata reads them (measured:
// wp53_command_words_truth.json, pie_options_truth.json,
// pie_rules_truth.json):
//     pie varlist            one slice a variable, its sum
//     pie varname, over(v)   one slice a category of v, the sum of varname
//     pie, over(v)           one slice a category of v, its frequency
// over() names one variable, or several: a slice is then a combination
// of their values.  The options are sorted by the family's table
// (_dash_gbar_options under the key gpie): missing, cw, sort, sort(v),
// descending, angle0(), noclockwise and allcategories are read here;
// pie(), plabel(), ptext(), line(), intensity() and pcycle() by
// _dash_gpie_values (WP-53 PO-1); by() is the graph's.  Stata's refusals in its
// words and codes; a negative slice is r(459); with no positive slice
// Stata says so and draws nothing with return code 0, and so does dash
// (the plot is left empty).  graph pie leaves nothing in r().
// ================================================================
program _dash_graph_k_gpie, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse
    mata: _dash_gbar_options(st_strscalar(st_local("opts_sc")), "gpie")
    if `_gb_rc' {
        mata: _dash_say("err", "", st_local("_gb_msg"), "")
        exit `_gb_rc'
    }
    mata: _dash_gpie_vars(st_strscalar(st_local("text_sc")))
    if `_gb_rc' {
        mata: _dash_say("err", "", st_local("_gb_msg"), "")
        exit `_gb_rc'
    }
    if `_gb_nover' > 1 {
        display as error "option over() not allowed"
        exit 198
    }
    // The variables written out, in Stata's words for a bad one.
    local _gp_vars ""
    if `: length local _gp_list' {
        unab _gp_vars : `_gp_list'
        foreach v of local _gp_vars {
            capture confirm string variable `v'
            if !_rc {
                display as error "string variables not allowed in varlist;"
                display as error "`v' is a string variable"
                exit 109
            }
        }
    }
    // over(): its variables, each as graph bar's over() reads one.
    local _gp_overs ""
    local _gp_no 0
    if `_gb_nover' == 1 {
        local _gp_otext : copy local _gb_over1
        mata: st_local("_gp_comma", strofreal(strpos(st_local("_gp_otext"), ",") > 0))
        if `_gp_comma' {
            display as error "over() does not contain a valid varlist"
            exit 198
        }
        mata: st_local("_gp_nw", strofreal(cols(tokens(st_local("_gp_otext")))))
        forvalues k = 1/`_gp_nw' {
            mata: _dash_gbar_over(tokens(st_local("_gp_otext"))[`k'], `k')
            if `_gb_rc' {
                mata: _dash_say("err", "", st_local("_gb_msg"), "")
                exit `_gb_rc'
            }
            local _gp_overs `_gp_overs' `_gb_ovar`k''
        }
        local _gp_no `_gp_nw'
    }
    local _gp_nv : word count `_gp_vars'
    if `_gp_nv' == 0 & `_gb_nover' == 0 {
        display as error "graph specification required"
        exit 198
    }
    if `_gp_nv' > 1 & `_gp_no' > 0 {
        display as error "option over() invalid with more than one variable"
        exit 198
    }
    local _gb_nover `_gp_no'
    // sort, sort(varname), nosort, angle0(): the last typed stands.
    local _gp_sortv ""
    local _gp_angle ""
    forvalues k = 1/`_gb_nval' {
        if "`_gb_vname`k''" == "nosort" {
            local _gb_flags : list _gb_flags - sort
            local _gp_sortv ""
        }
        else if "`_gb_vname`k''" == "sort" {
            local _gb_flags : list _gb_flags - sort
            local _gp_sortv ""
            local _gp_st : copy local _gb_vtext`k'
            if `: length local _gp_st' == 0 {
                local _gb_flags `_gb_flags' sort
            }
            else {
                unab _gp_sv : `_gp_st', max(1)
                capture confirm string variable `_gp_sv'
                if !_rc {
                    display as text "dash: sort(`_gp_sv') names a string variable, which gives the slices no order; they keep theirs"
                }
                else local _gp_sortv `_gp_sv'
            }
        }
        else if inlist("`_gb_vname`k''", "angle0", "angle") {
            // angle0() (and angle()): a number, or Stata's note.
            local _gp_at : copy local _gb_vtext`k'
            capture confirm number `_gp_at'
            if _rc {
                mata: _dash_say("txt", "(note:  named style ", strtrim(st_local("_gp_at")), " not found in class numstyle, default attributes used)")
                local _gp_angle ""
            }
            else local _gp_angle `_gp_at'
        }
    }
    // The rows: if, in and the weight (the caller's marker), less a
    // missing over() value unless -missing-, less under cw a row
    // missing any of the variables.
    if !`: list posof "missing" in _gb_flags' & "`_gp_overs'" != "" {
        markout `touse' `_gp_overs', strok
    }
    if `: list posof "cw" in _gb_flags' & "`_gp_vars'" != "" {
        markout `touse' `_gp_vars'
    }
    local _gp_wv ""
    if "`_gb_wtype'" != "" {
        mata: st_local("_gb_wone", strofreal(ustrregexm(st_local("_gb_wexp"), "^[A-Za-z_][A-Za-z0-9_~]*$")))
        if `_gb_wone' {
            capture unab _gb_wv : `_gb_wexp', max(1)
            if !_rc local _gb_wexp `_gb_wv'
        }
        tempvar _gp_w
        quietly generate double `_gp_w' = `_gb_wexp' if `touse'
        local _gp_wv `_gp_w'
    }
    mata: _dash_gpie_sums(st_local("_gp_vars"), st_local("_gp_overs"), st_local("touse"), st_local("_gp_wv"))
    // pie(), plabel(), ptext(), line(), intensity() and pcycle().
    mata: _dash_gpie_values()
    if `_gb_rc' {
        mata: _dash_say("err", "", st_local("_gb_msg"), "")
        exit `_gb_rc'
    }
    // by() with allcategories: Stata's refusal (measured 09dec2026).
    mata: st_local("_gp_by", strofreal(ustrregexm(st_local("_gb_pass"), "(^| )by[(]") > 0))
    if `_gp_by' & `: list posof "allcategories" in _gb_flags' {
        display as error "option allcategories not allowed"
        exit 198
    }
    if `_gp_min' < 0 {
        display as error "sum for a pie wedge is negative"
        exit 459
    }
    if "`_gb_notes'" != "" {
        _dash_family_noted gpie `_gb_notes'
    }
    if !(`_gp_max' > 0) | `_gp_max' >= . {
        display as text "sum of pie wedges is not positive"
        mata: st_strscalar(st_local("plot_sc"), "")
        exit
    }
    // The plot, as _dash_gbar_plot writes a family's.
    local _gb_ny 0
    foreach v of local _gp_vars {
        local ++_gb_ny
        local _gb_ystat`_gb_ny' sum
        local _gb_yvar`_gb_ny' `v'
        local _gb_yname`_gb_ny' ""
    }
    if `_gb_ny' == 0 {
        local _gb_ny 1
        local _gb_ystat1 count
        local _gb_yvar1 ""
        local _gb_yname1 ""
    }
    local _gb_nval 0
    local _gb_osort0 `_gp_sortv'
    mata: st_local("_gb_vjson", "{" + substr((st_local("_gp_sortv") != "" ? "," + char(34) + "sort" + char(34) + ":" + char(34) + st_local("_gp_sortv") + char(34) : "") + (st_local("_gp_angle") != "" ? "," + char(34) + "angle0" + char(34) + ":" + strofreal(strtoreal(st_local("_gp_angle")), "%18.0g") : "") + st_local("_gp_xjson"), 2, .) + "}")
    mata: _dash_gbar_plot("gpie")
    mata: st_strscalar(st_local("plot_sc"), st_local("_gb_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_gb_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_local("_gb_pass"))
end

// ================================================================
// _dash_gbar_main <key> <text_sc> <opts_sc> <plot_sc> <vars_sc> <touse>
// ================================================================
// Stata's `graph bar yvars [if] [in] [weight] [, options]' read as Stata
// reads it: the options sorted by the family's table
// (_dash_gbar_options), the yvars (_dash_gbar_yvars), every variable
// written out, each over() (_dash_gbar_over), then Stata's own refusals,
// in its words and codes (wp52_command_words_truth.json; the probes of
// 07dec2026 in scripts/extract_graph_family_truth.do).  A dot graph's
// linetype() that is not dot, line or rectangle is Stata's note and the
// default guide (gdot_truth.json d_ltfoo).  The plot is
// _dash_gbar_plot's.  Stata's graph bar leaves nothing in r(), so
// nothing is returned here.  User text is read by value and reaches the
// screen through _dash_say alone.
// ================================================================
program _dash_gbar_main, rclass
    version 19
    args key text_sc opts_sc plot_sc vars_sc touse
    mata: _dash_gbar_options(st_strscalar(st_local("opts_sc")), st_local("key"))
    if `_gb_rc' {
        mata: _dash_say("err", "", st_local("_gb_msg"), "")
        exit `_gb_rc'
    }
    local _gb_box = inlist("`key'", "gbox", "ghbox")
    if `_gb_box' {
        // A box graph's varlist: no statistic and no name= target
        // (measured, wp53_command_words_truth.json: er-box-stat,
        // er-box-string, er-box-same_twice, er-box-nothing).
        mata: _dash_gpie_vars(st_strscalar(st_local("text_sc")))
        if `_gb_rc' {
            mata: _dash_say("err", "", st_local("_gb_msg"), "")
            exit `_gb_rc'
        }
        if !`: length local _gp_list' {
            display as error "graph specification required"
            exit 198
        }
        unab _gb_bvars : `_gp_list'
        foreach v of local _gb_bvars {
            capture confirm string variable `v'
            if !_rc {
                display as error "string variables not allowed in varlist;"
                display as error "`v' is a string variable"
                exit 109
            }
        }
        local _gb_bdup : list dups _gb_bvars
        if "`_gb_bdup'" != "" {
            local _gb_bdup : list uniq _gb_bdup
            display as error "variables must be unique, the following are repeated:"
            display as error "`_gb_bdup'"
            exit 198
        }
        local _gb_n 0
        foreach v of local _gb_bvars {
            local ++_gb_n
            local _gb_stat`_gb_n' median
            local _gb_pat`_gb_n' `v'
            local _gb_name`_gb_n' ""
        }
    }
    else {
        mata: _dash_gbar_yvars(st_strscalar(st_local("text_sc")), strtoreal(st_local("_gb_nover")))
        if `_gb_rc' {
            mata: _dash_say("err", "", st_local("_gb_msg"), "")
            exit `_gb_rc'
        }
    }
    // The y variables written out: a pattern may name several.
    local _gb_ny 0
    local _gb_form "stat"
    forvalues k = 1/`_gb_n' {
        if "`_gb_stat`k''" == "asis" local _gb_form "asis"
        if "`_gb_pat`k''" == "" {
            local ++_gb_ny
            local _gb_ystat`_gb_ny' `_gb_stat`k''
            local _gb_yvar`_gb_ny' ""
            local _gb_yname`_gb_ny' ""
            continue
        }
        unab _gb_one : `_gb_pat`k''
        local _gb_first 1
        foreach v of local _gb_one {
            capture confirm string variable `v'
            if !_rc {
                if "`_gb_stat`k''" == "asis" {
                    display as error "type mismatch"
                    exit 109
                }
                display as error "string variable `v' not allowed with statistic `_gb_stat`k''"
                exit 109
            }
            local ++_gb_ny
            // (asis) draws the one value of each group: its first.
            local _gb_ystat`_gb_ny' = cond("`_gb_stat`k''" == "asis", "first", "`_gb_stat`k''")
            local _gb_yvar`_gb_ny' `v'
            local _gb_yname`_gb_ny' = cond(`_gb_first', "`_gb_name`k''", "")
            local _gb_first 0
            if "`_gb_stat`k''" == "meanci" & "`_gb_wtype'" == "pweight" {
                display as error "pweights not allowed with statistic meanci"
                exit 198
            }
        }
    }
    // The over() options, in the order typed.
    local _gb_overs ""
    local _gb_nlev 0
    forvalues k = 1/`_gb_nover' {
        mata: _dash_gbar_over(st_local("_gb_over`k'"), `k')
        if `_gb_rc' {
            mata: _dash_say("err", "", st_local("_gb_msg"), "")
            exit `_gb_rc'
        }
        if "`_gb_ovar`k''" != "" {
            local ++_gb_nlev
            local _gb_overs `_gb_overs' `_gb_ovar`k''
        }
    }
    if `_gb_nover' > 3 {
        display as error "may not specify more than 3 over() options"
        exit 198
    }
    // The family's options with a value: bar(), blabel(), ciline(),
    // yvaroptions() and the sizes, each read as Stata reads it.
    mata: _dash_gbar_values()
    if `_gb_rc' {
        mata: _dash_say("err", "", st_local("_gb_msg"), "")
        exit `_gb_rc'
    }
    if "`_gb_ltnote'" != "" {
        mata: _dash_say("txt", "(note:  named style ", st_local("_gb_ltnote"), " not found in class dottypestyle, default attributes used)")
    }
    if `: list posof "ascategory" in _gb_flags' & `: list posof "assecondcategory" in _gb_flags' {
        display as error "only one of options ascategory or assecondcategory is allowed"
        exit 198
    }
    if `_gb_nlev' == 3 & `_gb_ny' > 1 {
        display as error "may not specify more than two by variables when a varlist is specified"
        exit 198
    }
    if "`: list dups _gb_overs'" != "" {
        display as error "using data not sorted"
        exit 5
    }
    if `_gb_box' {
        // Stata's own refusal of a second over()'s total.
        local _gb_ntot 0
        forvalues k = 1/`_gb_nlev' {
            mata: st_local("_gb_ist", strofreal(strpos(st_local("_gb_ojson`k'"), char(34) + "total" + char(34) + ":true") > 0))
            local _gb_ntot = `_gb_ntot' + `_gb_ist'
        }
        if `_gb_ntot' > 1 {
            display as error "option total may be specified in only one over() options"
            exit 198
        }
    }
    // The rows: if, in and the weight (the caller's marker), less a
    // missing over() value unless -missing-.
    if "`touse'" != "" {
        if !`: list posof "missing" in _gb_flags' & "`_gb_overs'" != "" {
            markout `touse' `_gb_overs', strok
        }
        quietly count if `touse'
        if r(N) == 0 {
            if `_gb_box' {
                // Stata draws nothing and ends 0 (er-box-no_obs,
                // er-box-all_missing): the plot is left empty.
                display as text "No observations to graph"
                mata: st_strscalar(st_local("plot_sc"), "")
                exit
            }
            display as error "no observations"
            exit 2000
        }
        // (asis): the over() variables name one row each.
        if "`_gb_form'" == "asis" {
            tempvar _gb_dup
            if "`_gb_overs'" == "" quietly generate byte `_gb_dup' = _N > 1 if `touse'
            else quietly bysort `touse' `_gb_overs': generate byte `_gb_dup' = _N > 1 if `touse'
            quietly count if `_gb_dup' == 1
            if r(N) {
                if `_gb_nlev' == 0 display as error "variable _variables does not uniquely identify the observations"
                else display as error "variables `_gb_overs' and _variables do not uniquely identify the observations"
                exit 459
            }
        }
    }
    // A weight that is one variable is written out.
    if "`_gb_wtype'" != "" {
        mata: st_local("_gb_wone", strofreal(ustrregexm(st_local("_gb_wexp"), "^[A-Za-z_][A-Za-z0-9_~]*$")))
        if `_gb_wone' {
            capture unab _gb_wv : `_gb_wexp', max(1)
            if !_rc local _gb_wexp `_gb_wv'
        }
    }
    if "`_gb_notes'" != "" {
        _dash_family_noted `key' `_gb_notes'
    }
    mata: _dash_gbar_plot(st_local("key"))
    mata: st_strscalar(st_local("plot_sc"), st_local("_gb_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_gb_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_local("_gb_pass"))
end

// ================================================================
// _dash_graph_k_gmatrix -- graph matrix's grammar (WP-53 MG-1)
// ================================================================
// A matrix is drawn as scatters of its variables in pairs, so it is read
// as one: this grammar takes the matrix's own options and Stata's
// refusals, and hands back the command twoway's stages read,
// <plot_sc> "scatter <first> <second>" (no JSON: _dash_family runs it
// through _dash_plot), <vars_sc> every variable, <opts_sc> the options a
// scatter and its graph take.  The matrix's own facts go in the global
// dash__gm, a JSON member ("gm":{"vars":[...],"half":0|1} and the
// members of _dash_gm_options(), its own options: WP-53 MO-1), and a typed
// weight in dash__gm_w; _dash_family drops both.
// Measured on StataNow 19.5 (wp53_command_words_truth.json er-matrix-*;
// the options' shortest spellings and Stata's refusal of every option of
// twoway's it does not take, 09dec2026).
// ================================================================
program _dash_graph_k_gmatrix, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse
    global dash__gm ""
    global dash__gm_w ""
    mata: _dash_gbar_options(st_strscalar(st_local("opts_sc")), "gmatrix")
    if `_gb_rc' {
        mata: _dash_say("err", "", st_local("_gb_msg"), "")
        exit `_gb_rc'
    }
    mata: st_local("_gm_list", _dash_gbar_weight(st_strscalar(st_local("text_sc"))))
    if `: length local _gm_list' == 0 {
        display as error "graph specification required"
        exit 198
    }
    local 0 : copy local _gm_list
    syntax varlist(min=2 numeric)
    local _gm_vars `varlist'
    // half and nohalf together, and half with diagonal(): Stata's words.
    if `: list posof "half" in _gb_flags' & `: list posof "nohalf" in _gb_flags' {
        display as error "option nohalf not allowed"
        exit 198
    }
    local _gm_half = `: list posof "half" in _gb_flags' > 0
    local _gm_pass : copy local _gb_pass
    forvalues k = 1/`_gb_nval' {
        local _gm_nm `_gb_vname`k''
        if "`_gm_nm'" == "diagonal" & `_gm_half' {
            display as error "option half not allowed"
            exit 198
        }
        // Other names of a scatter's options, and the first plot's.
        if "`_gm_nm'" == "symbol" mata: st_local("_gm_pass", st_local("_gm_pass") + " msymbol(" + st_local("_gb_vtext`k'") + ")")
        else if "`_gm_nm'" == "msymangle" mata: st_local("_gm_pass", st_local("_gm_pass") + " msangle(" + st_local("_gb_vtext`k'") + ")")
        else if "`_gm_nm'" == "mlabels" mata: st_local("_gm_pass", st_local("_gm_pass") + " mlabel(" + st_local("_gb_vtext`k'") + ")")
        else if "`_gm_nm'" == "p1" mata: st_local("_gm_pass", st_local("_gm_pass") + " " + st_local("_gb_vtext`k'"))
    }
    mata: _dash_gm_options()
    if `_gb_rc' {
        mata: _dash_say("err", "", st_local("_gb_msg"), "")
        exit `_gb_rc'
    }
    if "`_gb_notes'" != "" {
        _dash_family_noted gmatrix `_gb_notes'
    }
    if "`_gb_wtype'" != "" {
        mata: st_global("dash__gm_w", "[" + st_local("_gb_wtype") + "=" + st_local("_gb_wexp") + "]")
    }
    mata: st_local("_gm_json", invtokens(char(34) :+ tokens(st_local("_gm_vars")) :+ char(34), ","))
    mata: st_global("dash__gm", char(34) + "gm" + char(34) + ":{" + char(34) + "vars" + char(34) + ":[" + st_local("_gm_json") + "]," + char(34) + "half" + char(34) + ":" + st_local("_gm_half") + st_local("_gm_more") + "}")
    mata: st_strscalar(st_local("plot_sc"), "scatter " + tokens(st_local("_gm_vars"))[1] + " " + tokens(st_local("_gm_vars"))[2])
    mata: st_strscalar(st_local("vars_sc"), st_local("_gm_vars"))
    mata: st_strscalar(st_local("opts_sc"), strtrim(st_local("_gm_pass")))
end

// ================================================================
// _dash_family_noted <key> <names>  -- the note for each option a graph
// family takes and does not draw (WP-52 GB-2, M5), once per option
// ================================================================
// <names> are full option names; a suboption is named inside its option,
// over(label).  The command is named as the user types it.
// ================================================================
program _dash_family_noted
    version 19
    gettoken key names : 0
    local cmd "dash graph bar"
    if "`key'" == "ghbar" local cmd "dash hbar"
    if "`key'" == "gdot" local cmd "dash graph dot"
    if "`key'" == "gpie" local cmd "dash pie"
    if "`key'" == "gbox" local cmd "dash box"
    if "`key'" == "ghbox" local cmd "dash hbox"
    if "`key'" == "gmatrix" local cmd "dash matrix"
    local said ""
    foreach nm of local names {
        if `: list posof "`nm'" in said' continue
        local said `said' `nm'
        mata: st_local("_fn_show", ustrregexm(st_local("nm"), "^([a-z0-9_]+)\(([a-z0-9_]+)\)$") ? ustrregexs(1) + "(, " + ustrregexs(2) + ")" : st_local("nm"))
        display as text "dash: option `_fn_show' is not drawn by `cmd'"
    }
end

// ================================================================
// _dash_require_graph_mata -- the graph families' Mata library is in
// memory, or is put back, or the command stops naming the file
// ================================================================
// `mata describe' of every function this file calls is the witness, as in
// _dash_require_mata (dash.ado).  dash's own repair drops every _dash_*()
// function and runs dash_parse.mata alone, so it removes this library
// too; the repair here therefore drops them all and runs both files, and
// only when both were found, so that twoway's library is never left
// dropped with no file to load it back from.
// ================================================================
program _dash_require_graph_mata
    version 19

    // Every Mata function this file calls, named once.
    local _needed _dash_family_opts _dash_family_overlay _dash_graph_overlay ///
        _dash_graph_parens _dash_gbar_yvars _dash_gbar_options _dash_gbar_over _dash_gbar_plot ///
        _dash_gbar_subs _dash_gbar_amount _dash_gbar_levelopts _dash_gbar_values ///
        _dash_gbar_weight _dash_gpie_vars _dash_gpie_sums _dash_gpie_values _dash_gpie_words _dash_gmatrix_opts _dash_gmatrix_subopts _dash_gm_options

    mata: st_local("_all", invtokens(tokens(st_local("_needed")) :+ "()"))
    quietly capture mata: mata describe `_all'
    if _rc == 0 exit

    // Each file is found as _dash_require_mata finds its own: on the
    // ado-path, else beside dash.ado.
    local _psrc ""
    capture findfile dash_parse.mata
    if _rc == 0 {
        local _psrc `"`r(fn)'"'
    }
    else {
        capture findfile dash.ado
        if _rc == 0 {
            local _ado `"`r(fn)'"'
            local _beside = substr(`"`_ado'"', 1, ///
                strlen(`"`_ado'"') - strlen("dash.ado")) + "dash_parse.mata"
            capture confirm file `"`_beside'"'
            if _rc == 0 local _psrc `"`_beside'"'
        }
    }
    local _gsrc ""
    capture findfile dash_graph.mata
    if _rc == 0 {
        local _gsrc `"`r(fn)'"'
    }
    else {
        capture findfile dash.ado
        if _rc == 0 {
            local _ado `"`r(fn)'"'
            local _beside = substr(`"`_ado'"', 1, ///
                strlen(`"`_ado'"') - strlen("dash.ado")) + "dash_graph.mata"
            capture confirm file `"`_beside'"'
            if _rc == 0 local _gsrc `"`_beside'"'
        }
    }
    if `"`_psrc'"' != "" & `"`_gsrc'"' != "" {
        // A function already defined stops `run' at its definition, so
        // what is there is dropped first; the runs are quiet, so no
        // compiler text is printed.
        capture mata: mata drop _dash_*()
        capture quietly run `"`_psrc'"'
        capture quietly run `"`_gsrc'"'
    }

    local _missing ""
    foreach f of local _needed {
        quietly capture mata: mata describe `f'()
        if _rc != 0 local _missing `"`_missing' `f'()"'
    }
    if `"`_missing'"' != "" {
        display as error "dash: dash's graph Mata library could not be loaded."
        display as error "      Missing:`_missing'"
        // The path is shown as text, _asis, never as SMCL.
        if `"`_gsrc'"' == "" {
            display as error "      dash_graph.mata is not on the ado-path and " ///
                "not beside dash.ado."
        }
        else if `"`_psrc'"' == "" {
            display as error "      dash_parse.mata is not on the ado-path and " ///
                "not beside dash.ado."
        }
        else {
            display as error "      dash_graph.mata was found but did not load completely."
            display as error "      It is an older or damaged copy, loaded from " _asis `"`_gsrc'"'
        }
        display as error "      Reinstall dash, or run {cmd:dash_setup}."
        exit 198
    }
end
