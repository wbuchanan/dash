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
    local _ex_own hexbin heatmap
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
// _dash_extra_rows <touse> <varlist>  -- the rows a type draws
// ================================================================
// The rule for missing values common to every type: a row with a missing
// value in any variable of <varlist> is left out.  No row left is
// Stata's "no observations", r(2000).  r(N) is the rows kept.
// ================================================================
program _dash_extra_rows, rclass
    version 19
    gettoken touse vars : 0
    if `: length local vars' markout `touse' `vars'
    quietly count if `touse'
    if r(N) == 0 {
        display as error "no observations"
        exit 2000
    }
    return scalar N = r(N)
end

// ================================================================
// _dash_extra_weight <local> <weight> <exp>  -- a typed weight's one
// variable
// ================================================================
// <weight> and <exp> are -syntax-'s.  Sets the caller's local <local> to
// the weight's variable, written out, "" for no weight.  A weight that
// is not one variable is refused: the page counts the rows again and
// reads the weight from a column.
// ================================================================
program _dash_extra_weight
    version 19
    gettoken into 0 : 0
    gettoken wtype 0 : 0
    c_local `into' ""
    if "`wtype'" == "" exit
    mata: st_local("_xw_exp", strtrim(substr(strtrim(st_local("0")), 2, .)))
    capture unab _xw_var : `_xw_exp', max(1)
    if _rc {
        display as error "dash: the weight of this graph type must be one variable"
        exit 198
    }
    c_local `into' `_xw_var'
end

// ================================================================
// _dash_extra_colour  -- the colour-key options of a type whose shapes
// are coloured by a value
// ================================================================
// Sets the caller's locals _ex_colour_names (the options) and
// _ex_colour_decl (their declaration for _dash_cmd_take).
// ================================================================
program _dash_extra_colour
    version 19
    local colour colorcuts colorlevels colorrule colorlist colorstart colorend colormissing
    local d ""
    foreach c of local colour {
        local d `d' `c':`c'
    }
    c_local _ex_colour_decl `d' colorkeysrange:colorkeysrange!
    c_local _ex_colour_names `colour' colorkeysrange
end

// ================================================================
// _dash_extra_by <touse> <key> <rest_sc>  -- by() of a type, read once
// ================================================================
// Reads the string scalar <rest_sc> (the options left after the type's
// own), writes the options to hand on back to it, and sets the caller's
// locals _ex_byvars (by()'s
// variables, "" without by()), _ex_bytotal (1 with by(, total)) and
// _ex_shape (the width over the height of one plot region: dash's own
// graph's, or a panel's of by()'s grid of ceil(sqrt(k)) columns, or of
// cols() or rows()).  <key> 1: the shapes are coloured by a value, so
// by() draws its one colour key unless clegend() was typed in it.
// ================================================================
program _dash_extra_by
    version 19
    args touse key rest_sc
    mata: _dash_cmd_take(st_strscalar(st_local("rest_sc")), "by:by")
    c_local _ex_byvars ""
    c_local _ex_bytotal 0
    // 1.45: a graph's plot region beside a colour key, 5.5 by 4.
    c_local _ex_shape 1.45
    if !`_ct_n_by' exit
    gettoken bv sub : _ct_by, parse(",")
    unab bv : `bv'
    local total = ustrregexm(`"`sub'"', "(^|[ ,])total( |$)")
    local miss = cond(ustrregexm(`"`sub'"', "(^|[ ,])missing( |$)"), "missing", "")
    tempvar g
    quietly egen long `g' = group(`bv') if `touse', `miss'
    quietly summarize `g', meanonly
    local k = max(1, r(max)) + `total'
    local c = ceil(sqrt(`k'))
    if ustrregexm(`"`sub'"', "(^|[ ,])c(ol|ols)?\(([0-9]+)\)") local c = max(1, real(ustrregexs(3)))
    else if ustrregexm(`"`sub'"', "(^|[ ,])r(ow|ows)?\(([0-9]+)\)") local c = ceil(`k' / max(1, real(ustrregexs(3))))
    local r = ceil(`k' / `c')
    if `key' & !ustrregexm(`"`sub'"', "cleg(end)?\(") {
        if strpos(`"`sub'"', ",") == 0 local sub ","
        local sub `"`sub' clegend(on)"'
    }
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest") + " by(" + st_local("bv") + st_local("sub") + ")")
    c_local _ex_byvars `bv'
    c_local _ex_bytotal `total'
    // (by()'s panels: the grid's width over its height is 1.87.)
    local shape = 1.87 * `r' / `c'
    c_local _ex_shape `shape'
end

// ================================================================
// _dash_extra_k_hexbin  -- dash hexbin yvar xvar, and dash sunflower
// ================================================================
// Own options: binwidth(#) a hexagon's width in x units (a thirtieth of
// x's range; a number not above zero takes that default, as Stata's
// sunflower takes one, measured 15dec2026), orientation(pointytop|
// flattop), statistic(stat zvar), mincount(#) and the colour-key
// options.  Typed as sunflower, the options of Stata's sunflower that
// draw its petals are taken and named in a note (D136).
//
// The hexagons are regular on a plot region of dash's own shape, or of
// a by() panel's (_dash_extra_by), whose axes run over the data's range:
// asp is the y units a pixel over the x units a pixel there.  r(N) the
// rows drawn, r(binwidth), r(n_bins) the hexagons drawn and r(max) the
// largest count in one (_dash_extra_hexcount).
// ================================================================
program _dash_extra_k_hexbin, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=2 max=2 numeric) [fweight aweight]
    gettoken yv xv : varlist
    local xv `xv'
    _dash_extra_weight wv `weight' `exp'
    _dash_extra_colour
    local petal ""
    if "`word'" == "sunflower" {
        local petal nograph! notable! flowersonly! nosinglepetal! binar xcenter ycenter light dark petalweight petallength lflstyle lflcolor lflwidth dflstyle dflcolor dflwidth lbstyle lbcolor lbfcolor lblstyle lblcolor lblwidth dbstyle dbcolor dbfcolor dblstyle dblcolor dblwidth
    }
    local decl binwidth:binwidth orientation:orientation statistic:statistic mincount:mincount `_ex_colour_decl'
    foreach p of local petal {
        mata: st_local("decl", st_local("decl") + " " + subinstr(st_local("p"), "!", "") + ":" + st_local("p"))
    }
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), st_local("decl"))
    foreach p of local petal {
        mata: st_local("p", subinstr(st_local("p"), "!", ""))
        if `_ct_n_`p'' display as text "dash: option `p' is not drawn by dash sunflower"
    }
    // orientation(), mincount(), statistic()
    local orient pointytop
    if `_ct_n_orientation' {
        local orient = strtrim(`"`_ct_orientation'"')
        if !inlist(`"`orient'"', "pointytop", "flattop") {
            display as error "option orientation() incorrectly specified"
            exit 198
        }
    }
    local minc 1
    if `_ct_n_mincount' {
        capture confirm integer number `_ct_mincount'
        if _rc local minc 0
        else local minc = `_ct_mincount'
        if `minc' < 1 {
            display as error "option mincount() incorrectly specified"
            exit 198
        }
    }
    local stat ""
    local zv ""
    if `_ct_n_statistic' {
        gettoken stat zrest : _ct_statistic
        if !inlist(`"`stat'"', "mean", "median", "sum", "min", "max", "sd", "count") | `: word count `zrest'' != 1 {
            display as error "option statistic() incorrectly specified"
            exit 198
        }
        unab zv : `zrest', max(1)
        confirm numeric variable `zv'
    }
    local bw .
    if `_ct_n_binwidth' {
        capture confirm number `_ct_binwidth'
        if _rc {
            display as error "option binwidth() incorrectly specified"
            exit 198
        }
        local bw = `_ct_binwidth'
        if !(`bw' > 0) local bw .
    }
    _dash_extra_rows `touse' `yv' `xv'
    local N = r(N)
    foreach a in x y {
        quietly summarize ``a'v' if `touse', meanonly
        local `a'span = r(max) - r(min)
    }
    if `bw' >= . local bw = cond(`xspan' > 0, `xspan' / 30, 1)
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    _dash_extra_by `touse' 1 `rest_sc'
    local flat = "`orient'" == "flattop"
    // Each axis runs half a hexagon past the data at both ends: a
    // binwidth along x, and along y a hexagon's height, which is asp's
    // own (so asp is solved for; a hexagon near the data's whole height
    // is held to a fifth).
    local den = 1 - `_ex_shape' * `bw' / (`xspan' + `bw') * cond(`flat', sqrt(3) / 2, 2 / sqrt(3))
    local asp = cond(`yspan' > 0 & `xspan' > 0, `_ex_shape' * `yspan' / (`xspan' + `bw') / max(`den', .2), 1)
    local size = cond(`flat', `bw' / 2, `bw' * `asp' / sqrt(3))
    mata: _dash_extra_hexcount("`yv'", "`xv'", "`touse'", "`wv'", "`weight'" == "fweight", `size', `asp', `flat', `minc')
    mata: _xp = ("binwidth", _dash_extra_num(`bw'), "size", _dash_extra_num(`size'), "asp", _dash_extra_num(`asp'), "orientation", "`orient'", "mincount", "`minc'", "stat", "`stat'", "zvar", "`zv'", "weight", "`weight'", "wexp", "`wv'", "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    foreach c of local _ex_colour_names {
        mata: _xp = _xp, "`c'", st_local("_ct_`c'")
    }
    mata: _dash_extra_plot("hexbin", "`yv'", "`xv'", _xp, "`zv' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    return scalar N = `N'
    return scalar binwidth = `bw'
    return scalar n_bins = `_ex_nbins'
    return scalar max = `_ex_max'
end

// ================================================================
// _dash_extra_k_heatmap  -- dash heatmap yvar xvar [zvar]
// ================================================================
// One rectangle a pair of cells of x and y, coloured by the rows in it
// (their count; statistic(stat) of zvar, the mean unless said).  An axis
// is cut into xbins(#) or ybins(#) equal bins, or has a cell a distinct
// value (xdiscrete, ydiscrete): with neither typed, a variable of more
// than 20 distinct values is cut into 10 bins and any other has a cell a
// value.  A cell a value sits at the value's place among the values (1,
// 2, ...), labelled with its value label or its formatted value by an
// xlabel() or ylabel() written here unless one was typed.  missing keeps
// the rows whose value on such an axis is missing, in a last cell ".".
// values prints the statistic in each cell.  r(N) the rows drawn,
// r(n_cells) the cells drawn.
// ================================================================
program _dash_extra_k_heatmap, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=2 max=3 numeric) [fweight aweight]
    tokenize `varlist'
    local yv `1'
    local xv `2'
    local zv `3'
    _dash_extra_weight wv `weight' `exp'
    _dash_extra_colour
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "statistic:statistic xbins:xbins ybins:ybins xdiscrete:xdiscrete! ydiscrete:ydiscrete! values:values! missing:missing! " + st_local("_ex_colour_decl"))
    local stat = cond("`zv'" == "", "count", "mean")
    if `_ct_n_statistic' {
        local stat = strtrim(`"`_ct_statistic'"')
        if !inlist(`"`stat'"', "mean", "median", "sum", "min", "max", "sd", "count") | ("`zv'" == "" & `"`stat'"' != "count") {
            display as error "option statistic() incorrectly specified"
            exit 198
        }
    }
    if "`zv'" != "" markout `touse' `zv'
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    foreach a in x y {
        local av ``a'v'
        local `a'mode levels
        local `a'n 10
        if `_ct_n_`a'bins' {
            if `_ct_n_`a'discrete' {
                display as error "options `a'bins() and `a'discrete may not be combined"
                exit 198
            }
            capture confirm integer number `_ct_`a'bins'
            if _rc local `a'n 0
            else local `a'n = `_ct_`a'bins'
            if ``a'n' < 1 {
                display as error "option `a'bins() incorrectly specified"
                exit 198
            }
            local `a'mode bins
        }
        else if !`_ct_n_`a'discrete' {
            tempvar ok
            quietly generate byte `ok' = `touse' & !missing(`av')
            mata: st_local("nd", strofreal(rows(uniqrows(st_data(., st_local("av"), st_local("ok"))))))
            if `nd' > 20 local `a'mode bins
            drop `ok'
        }
        if "``a'mode'" == "bins" | !`_ct_n_missing' markout `touse' `av'
    }
    _dash_extra_rows `touse'
    local N = r(N)
    foreach a in x y {
        local av ``a'v'
        tempvar c`a'
        local `a'levels ""
        local `a'miss 0
        local `a'lo .
        local `a'w .
        if "``a'mode'" == "bins" {
            quietly summarize `av' if `touse', meanonly
            local `a'lo = r(min)
            local `a'w = cond(r(max) > r(min), (r(max) - r(min)) / ``a'n', 1)
            quietly generate double `c`a'' = min(floor((`av' - ``a'lo') / ``a'w'), ``a'n' - 1) if `touse'
        }
        else {
            quietly generate double `c`a'' = `av' if `touse'
            quietly levelsof `av' if `touse', local(`a'levels)
            quietly count if `touse' & missing(`av')
            local `a'miss = r(N) > 0
            // The labels of the values' places, unless the axis's label
            // option was typed.
            mata: st_local("typed", strofreal(ustrregexm(st_strscalar(st_local("rest_sc")), "(^|[ ,])" + st_local("a") + "lab(e|el)?\(")))
            if !`typed' {
                local k : word count ``a'levels'
                // (As many labels as an axis has room for: 12 along x,
                // 30 up y.)
                local step = ceil((`k' + ``a'miss') / cond("`a'" == "x", 12, 30))
                local fmt : format `av'
                local vl : value label `av'
                local lab ""
                local i 0
                foreach l of local `a'levels {
                    local ++i
                    if mod(`i' - 1, `step') continue
                    local t = strtrim(string(`l', "`fmt'"))
                    if "`vl'" != "" local t : label `vl' `l'
                    mata: st_local("t", subinstr(st_local("t"), char(34), "'"))
                    local lab `"`lab' `i' "`t'""'
                }
                if ``a'miss' {
                    local ++i
                    local lab `"`lab' `i' ".""'
                }
                mata: st_strscalar(st_local("rest_sc"), st_strscalar(st_local("rest_sc")) + " " + st_local("a") + "label(" + st_local("lab") + (st_local("a") == "y" ? ", angle(horizontal)" : "") + ")")
            }
            // The axis runs from the first cell's edge to the last's.
            local top = `: word count ``a'levels'' + ``a'miss' + .5
            mata: st_strscalar(st_local("rest_sc"), st_strscalar(st_local("rest_sc")) + " " + st_local("a") + "scale(range(.5 " + st_local("top") + "))")
        }
    }
    mata: st_local("ncells", strofreal(rows(uniqrows(st_data(., (st_local("cx"), st_local("cy")), st_local("touse"))))))
    _dash_extra_by `touse' 1 `rest_sc'
    mata: _xp = ("stat", "`stat'", "zvar", "`zv'", "values", "`_ct_n_values'", "weight", "`weight'", "wexp", "`wv'", "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    foreach a in x y {
        mata: _xp = _xp, "`a'mode", "``a'mode'", "`a'levels", st_local("`a'levels"), "`a'miss", "``a'miss'", "`a'lo", _dash_extra_num(``a'lo'), "`a'w", _dash_extra_num(``a'w'), "`a'n", "``a'n'"
    }
    foreach c of local _ex_colour_names {
        mata: _xp = _xp, "`c'", st_local("_ct_`c'")
    }
    mata: _dash_extra_plot("heatmap", "`yv'", "`xv'", _xp, "`zv' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    return scalar N = `N'
    return scalar n_cells = `ncells'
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
// || and parentheses this file calls), dash_cmd.mata (whose taking of a
// command's own options it calls) and this one were found, so that
// twoway's library is never left dropped with no file to load it back
// from.
// ================================================================
program _dash_require_extra_mata
    version 19

    // Every Mata function this file calls, named once.
    local _needed _dash_extra_known _dash_extra_type _dash_extra_num _dash_extra_plot _dash_extra_hexcount _dash_graph_overlay _dash_graph_parens _dash_cmd_take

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
    if `"`_src_1'"' != "" & `"`_src_2'"' != "" & `"`_src_3'"' != "" & `"`_src_extra'"' != "" {
        // A function already defined stops `run' at its definition, so
        // what is there is dropped first; the runs are quiet, so no
        // compiler text is printed.
        capture mata: mata drop _dash_*()
        capture quietly run `"`_src_1'"'
        capture quietly run `"`_src_2'"'
        capture quietly run `"`_src_3'"'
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
        else if `"`_src_3'"' == "" {
            display as error "      dash_cmd.mata is not on the ado-path and " ///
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
