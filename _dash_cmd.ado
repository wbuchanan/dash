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
// _dash_cmd <key><rest>       -- a command form parsed (section 54-03)
// ================================================================
// The first word is never the user's text: dash.ado writes it.  Not
// rclass: the split runs before the plot is read, and the user's r() must
// reach the plot's if expression as it stands (twoway scatter y x if x >
// r(mean)); a command form's own results are posted by the rclass program
// that parses it and pass through here.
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
    display as error "dash: internal error: _dash_cmd was asked for a command that does not exist."
    exit 198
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
    local _needed _dash_cmd_only _dash_cmd_decl _dash_cmd_row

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
