*! _dash_graph.ado -- WP-52 PD-52.2: the entry program of dash's graph
*! families (graph bar, graph hbar and graph dot), _dash_graph, and its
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
//     _dash_graph_k_<key> <text_sc> <opts_sc> <plot_sc> <vars_sc>
// rclass, its four arguments the names of string scalars read and
// written by value.  In: <text_sc> the text before the top-level comma
// without if and in, a typed weight as " [<type>=<exp>]" at its end;
// <opts_sc> the text after that comma.  Out: <opts_sc> with the family's
// own options taken out, <plot_sc> one plot's JSON object, <vars_sc> the
// variables it needs.  It refuses in Stata's words and returns the Stata
// command's r().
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
    capture program list _dash_graph_k_`_gf_key'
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
    local 0 : copy local _gf_seg
    syntax [anything(equalok)] [if] [in] [aweight fweight pweight]
    local _gf_if : copy local if
    local _gf_in : copy local in
    tempname text_sc opts_sc plot_sc vars_sc
    mata: st_strscalar(st_local("text_sc"), st_local("anything") + (st_local("weight") != "" ? " [" + st_local("weight") + st_local("exp") + "]" : ""))
    mata: st_strscalar(st_local("opts_sc"), st_local("_gf_opts"))
    mata: st_strscalar(st_local("plot_sc"), "")
    mata: st_strscalar(st_local("vars_sc"), "")
    capture noisily _dash_graph_k_`_gf_key' `text_sc' `opts_sc' `plot_sc' `vars_sc'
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
    local _needed _dash_family_opts _dash_family_overlay _dash_graph_overlay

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
