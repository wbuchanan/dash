*! _dash_graph.ado -- WP-52 PD-52.2: the entry program of dash's graph
*! families (graph bar, graph hbar and graph dot), _dash_graph, and its
*! helpers.  No family is registered yet (WP-52 GW-3): _dash_graph checks
*! its Mata library and stops.  _dash_require_graph_mata is the guard of
*! dash_graph.mata, as _dash_require_mata (dash.ado) is of dash_parse.mata.
program _dash_graph, rclass
    version 19
    _dash_require_graph_mata
    display as error "dash: internal error: no graph family is registered."
    exit 198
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
    local _needed _dash_family_opts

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
