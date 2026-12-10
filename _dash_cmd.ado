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
    local _dc_own c_quantile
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
    local _needed _dash_cmd_only _dash_cmd_decl _dash_cmd_row _dash_cmd_known _dash_cmd_take _dash_cmd_layer _dash_cmd_cq _dash_cmd_ride_two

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
