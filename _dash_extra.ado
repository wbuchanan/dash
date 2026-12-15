*! _dash_extra.ado -- WP-59 TR-59.1, TR-59.3: the entry program of the
*! graph types Stata does not have (hexbin and its other word sunflower,
*! heatmap, ridgeline, violin, ellipse, strip, stackarea, streamgraph,
*! donut, radialbar, treemap, waterfall, candlestick, parallel),
*! _dash_extra, and its helpers.  _dash_extra reads what every type
*! shares and hands its pieces back; dash.ado's _dash_family runs dash's
*! stages on them, as it does for a graph family (_dash_graph.ado).
*! _dash_require_extra_mata is the guard of dash_extra.mata, as
*! _dash_require_mata (dash.ado) is of dash_parse.mata.
// ================================================================
// _dash_extra <word><rest as typed>  -- one of these types' commands
// parsed
// ================================================================
// <word> is the key of a row of the table of first words whose entry
// program is this one (tables/first_words.tsv); the type drawn is
// _dash_extra_type() of it (sunflower draws hexbin).  A type's own
// grammar is one program:
//     _dash_extra_k_<type> <text_sc> <opts_sc> <plot_sc> <vars_sc> <touse> <word>
// rclass, its first four arguments the names of string scalars read and
// written by value, its fifth a variable that is 1 on the rows if and in
// keep, its sixth the word as routed.  In: <text_sc> the text before the
// top-level comma without if and in, a typed weight as " [<type>=<exp>]"
// at its end; <opts_sc> the text after that comma.  Out: <opts_sc> with
// the type's own options taken out, <plot_sc> one plot's JSON object
// whose type is the type's name, <vars_sc> the variables it needs.  It
// refuses in Stata's words for the same fault (-syntax- writes them: a
// string variable r(109), too few or too many variables r(102) and
// r(103), a variable not found r(111), a weight not taken r(101)) and
// returns its r().
//
// Read here for every type: the text is UTF-8; joining another plot with
// || and a plot in parentheses are refused, r(198), in the words Stata's
// sunflower has for them (measured 15dec2026, .archplan/
// wp59-trial-run.md); if and in.  Handed back to _dash_family through the
// stage hand-over: _gf_key (the type) _gf_plot _gf_vars _gf_opts _gf_if
// _gf_in _gf_seg _gf_rest.  The text is read by value throughout.
// ================================================================
program _dash_extra, rclass
    version 19
    _dash_require_extra_mata
    mata: st_local("_ex_key", ustrregexm(st_local("0"), "^[ ]*([a-z_][a-z0-9_]*)") ? ustrregexs(1) : "")
    mata: st_local("_ex_rest", ustrregexm(st_local("0"), "^[ ]*[a-z_][a-z0-9_]*") ? substr(st_local("0"), strlen(ustrregexs(0)) + 1, .) : st_local("0"))
    mata: st_local("_ex_known", strofreal(_dash_extra_known(st_local("_ex_key"))))
    if !`_ex_known' {
        display as error "dash: internal error: _dash_extra was asked for a type that does not exist."
        exit 198
    }
    mata: st_local("_ex_type", _dash_extra_type(st_local("_ex_key")))
    mata: _dash_check_utf8(strtrim(st_local("_ex_rest")))
    mata: _dash_graph_overlay(st_local("_ex_rest"), st_local("_ex_type"))
    if "`_go_rc'" != "" {
        mata: _dash_say("err", "", st_local("_go_msg"), "")
        exit `_go_rc'
    }
    mata: _dash_comma_pos(st_local("_ex_rest"), "_ex_cp")
    mata: st_local("_ex_seg", strtoreal(st_local("_ex_cp")) ? substr(st_local("_ex_rest"), 1, strtoreal(st_local("_ex_cp")) - 1) : st_local("_ex_rest"))
    mata: st_local("_ex_opts", strtoreal(st_local("_ex_cp")) ? substr(st_local("_ex_rest"), strtoreal(st_local("_ex_cp")) + 1, .) : "")
    mata: _dash_graph_parens(st_local("_ex_seg"))
    if "`_go_rc'" != "" {
        mata: _dash_say("err", "", st_local("_go_msg"), "")
        exit `_go_rc'
    }
    // This file's own grammars are private to it, where -program list-
    // does not see them: they are named here.  Another type's grammar is
    // a program in memory.
    local _ex_own ""
    if !`: list _ex_type in _ex_own' capture program list _dash_extra_k_`_ex_type'
    else capture
    if _rc {
        display as error "dash: internal error: `_ex_type' has no drawing code yet."
        exit 198
    }
    local 0 : copy local _ex_seg
    syntax [anything(equalok)] [if] [in] [aweight fweight pweight iweight]
    local _ex_if : copy local if
    local _ex_in : copy local in
    marksample _ex_touse, novarlist
    tempname text_sc opts_sc plot_sc vars_sc
    mata: st_strscalar(st_local("text_sc"), st_local("anything") + (st_local("weight") != "" ? " [" + st_local("weight") + st_local("exp") + "]" : ""))
    mata: st_strscalar(st_local("opts_sc"), st_local("_ex_opts"))
    mata: st_strscalar(st_local("plot_sc"), "")
    mata: st_strscalar(st_local("vars_sc"), "")
    capture noisily _dash_extra_k_`_ex_type' `text_sc' `opts_sc' `plot_sc' `vars_sc' `_ex_touse' `_ex_key'
    local _ex_rc = _rc
    if `_ex_rc' {
        capture scalar drop `text_sc' `opts_sc' `plot_sc' `vars_sc'
        exit `_ex_rc'
    }
    return add
    local _gf_key  : copy local _ex_type
    local _gf_if   : copy local _ex_if
    local _gf_in   : copy local _ex_in
    local _gf_seg  : copy local _ex_seg
    local _gf_rest : copy local _ex_rest
    mata: st_local("_gf_plot", st_strscalar(st_local("plot_sc")))
    mata: st_local("_gf_vars", st_strscalar(st_local("vars_sc")))
    mata: st_local("_gf_opts", st_strscalar(st_local("opts_sc")))
    capture scalar drop `text_sc' `opts_sc' `plot_sc' `vars_sc'
    mata: _dash_stg_put("_gf_key _gf_plot _gf_vars _gf_opts _gf_if _gf_in _gf_seg _gf_rest")
end

// ================================================================
// _dash_require_extra_mata -- these types' Mata library is in memory, or
// is put back, or the command stops naming the file
// ================================================================
// `mata describe' of every function this file calls is the witness, as in
// _dash_require_mata (dash.ado).  dash's own repair drops every _dash_*()
// function and runs dash_parse.mata alone, so it removes this library
// too; the repair here therefore drops them all and runs every library
// found, and only when dash_parse.mata, dash_graph.mata (whose reading of
// || and parentheses this file calls) and this one were found, so that
// twoway's library is never left dropped with no file to load it back
// from.
// ================================================================
program _dash_require_extra_mata
    version 19

    // Every Mata function this file calls, named once.
    local _needed _dash_extra_known _dash_extra_type _dash_graph_overlay _dash_graph_parens

    mata: st_local("_all", invtokens(tokens(st_local("_needed")) :+ "()"))
    quietly capture mata: mata describe `_all'
    if _rc == 0 exit

    // Each file is found as _dash_require_mata finds its own: on the
    // ado-path, else beside dash.ado.
    local _k 0
    foreach _f in dash_parse.mata dash_graph.mata dash_cmd.mata dash_extra.mata {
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
    local _src_extra `"`_src_4'"'
    if `"`_src_1'"' != "" & `"`_src_2'"' != "" & `"`_src_extra'"' != "" {
        // A function already defined stops `run' at its definition, so
        // what is there is dropped first; the runs are quiet, so no
        // compiler text is printed.
        capture mata: mata drop _dash_*()
        capture quietly run `"`_src_1'"'
        capture quietly run `"`_src_2'"'
        if `"`_src_3'"' != "" capture quietly run `"`_src_3'"'
        capture quietly run `"`_src_extra'"'
    }

    local _missing ""
    foreach f of local _needed {
        quietly capture mata: mata describe `f'()
        if _rc != 0 local _missing `"`_missing' `f'()"'
    }
    if `"`_missing'"' != "" {
        display as error "dash: dash's Mata library of the graph types Stata does not have could not be loaded."
        display as error "      Missing:`_missing'"
        // The path is shown as text, _asis, never as SMCL.
        if `"`_src_extra'"' == "" {
            display as error "      dash_extra.mata is not on the ado-path and " ///
                "not beside dash.ado."
        }
        else if `"`_src_1'"' == "" {
            display as error "      dash_parse.mata is not on the ado-path and " ///
                "not beside dash.ado."
        }
        else if `"`_src_2'"' == "" {
            display as error "      dash_graph.mata is not on the ado-path and " ///
                "not beside dash.ado."
        }
        else {
            display as error "      dash_extra.mata was found but did not load completely."
            display as error "      It is an older or damaged copy, loaded from " _asis `"`_src_extra'"'
        }
        display as error "      Reinstall dash, or run {cmd:dash_setup}."
        exit 198
    }
end
