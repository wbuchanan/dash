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
//                          <using_sc> <if_sc> <in_sc>
// (the last three, string scalars' names, are read by a type that takes
// a file: the file after using, and the if and in typed when they are
// the type's own to read)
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
    local _ex_own hexbin heatmap ridgeline violin ellipse strip stackarea streamgraph donut radialbar treemap waterfall candlestick parallel network map
    if !`: list _ex_type in _ex_own' capture program list _dash_extra_k_`_ex_type'
    else capture
    if _rc {
        display as error "dash: internal error: `_ex_type' has no drawing code yet."
        exit 198
    }
    // A network whose links are not the data in memory (using, edges()):
    // if and in are read on the link rows where they are, by its grammar,
    // and are no qualifier of the data in memory; -syntax- would check
    // them against those data, so the text is parted without it.
    local _ex_far 0
    if "`_ex_type'" == "network" {
        mata: _dash_extra_far(st_local("_ex_seg"), ustrregexm(st_local("_ex_opts"), "(^|[ ,])edges\("))
    }
    if `_ex_far' {
        local 0 : copy local _xf_any
        syntax [anything(equalok)] [aweight fweight pweight iweight]
        local using : copy local _xf_using
        local if : copy local _xf_if
        local in : copy local _xf_in
    }
    else {
        local 0 : copy local _ex_seg
        syntax [anything(equalok)] [if] [in] [using/] [aweight fweight pweight iweight]
    }
    // using is read by the types that take a file (WP-60): network, whose
    // links may be a dataset's rows, and map; another type refuses it in
    // Stata's words.
    if `: length local using' & !inlist("`_ex_type'", "network", "map") {
        display as error "using not allowed"
        exit 101
    }
    local _ex_if : copy local if
    local _ex_in : copy local in
    tempname text_sc opts_sc plot_sc vars_sc using_sc if_sc in_sc
    mata: st_strscalar(st_local("using_sc"), st_local("using"))
    mata: st_strscalar(st_local("if_sc"), strtoreal(st_local("_ex_far")) ? st_local("if") : "")
    mata: st_strscalar(st_local("in_sc"), strtoreal(st_local("_ex_far")) ? st_local("in") : "")
    if `_ex_far' {
        tempvar _ex_touse
        quietly generate byte `_ex_touse' = 1
        local _ex_if ""
        local _ex_in ""
    }
    else marksample _ex_touse, novarlist
    mata: st_strscalar(st_local("text_sc"), st_local("anything") + (st_local("weight") != "" ? " [" + st_local("weight") + st_local("exp") + "]" : ""))
    mata: st_strscalar(st_local("opts_sc"), st_local("_ex_opts"))
    mata: st_strscalar(st_local("plot_sc"), "")
    mata: st_strscalar(st_local("vars_sc"), "")
    capture noisily _dash_extra_k_`_ex_type' `text_sc' `opts_sc' `plot_sc' `vars_sc' `_ex_touse' `_ex_key' `using_sc' `if_sc' `in_sc'
    local _ex_rc = _rc
    capture scalar drop `using_sc' `if_sc' `in_sc'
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
// _dash_extra_places <lab_sc> <touse> <ridge> <missing> "<stat>" <desc>
//                    "<over>" <varlist>  -- the groups of a type that
// draws one thing a group along a group axis (ridgeline, violin, strip)
// ================================================================
// <over> is over()'s text as typed, "" for none: one variable, numeric or
// string, whose levels are the groups (r(111) not found, r(103) more
// than one, as graph box's over(); <missing> 1 keeps the rows with no
// level as a last group); without it each variable of <varlist> is a
// group.  <ridge> 1: over() with more than one variable is refused.
// <stat> (mean, median or "") orders the groups by that statistic, least
// first, and <desc> 1 reverses the order.  A row is drawn when it has a
// level and a value of at least one variable; none left is r(2000).
//
// Leaves the groups' labels, parted by tabs, in the string scalar
// <lab_sc> and sets the caller's locals _ex_vars (the variables in drawn
// order), _ex_vlabels (their labels, parted by tabs), _ex_over,
// _ex_olevels _ex_olabels _ex_otype _ex_omiss (_dash_extra_levels'; ""
// and 0 without over()), _ex_ngroups (the places on the group axis) and
// _ex_N (the rows drawn).
// ================================================================
program _dash_extra_places
    version 19
    gettoken lab_sc 0 : 0
    gettoken touse 0 : 0
    gettoken ridge 0 : 0
    gettoken keepmiss 0 : 0
    gettoken stat 0 : 0
    gettoken desc 0 : 0
    gettoken otext 0 : 0
    local vars `0'
    local nv : word count `vars'
    local over ""
    if `: length local otext' {
        capture unab over : `otext', max(1)
        if _rc == 103 {
            display as error "too many variables specified"
            exit 103
        }
        else if _rc unab over : `otext', max(1)
        if `ridge' & `nv' > 1 {
            display as error "over() may not be combined with more than one variable"
            exit 198
        }
        if !`keepmiss' markout `touse' `over', strok
    }
    tempvar any
    quietly generate byte `any' = 0
    foreach v of local vars {
        quietly replace `any' = 1 if !missing(`v')
    }
    quietly replace `touse' = 0 if !`any'
    _dash_extra_rows `touse'
    local N = r(N)
    local v1 : word 1 of `vars'
    if "`over'" != "" {
        mata: _dash_extra_levels("`over'", "`touse'", `keepmiss', "`stat'" != "" ? "`v1'" : "", "`stat'", `desc')
        local ngroups `_ex_nlev'
        mata: st_strscalar(st_local("lab_sc"), st_local("_ex_olabels") + (`_ex_omiss' ? (st_local("_ex_olabels") != "" ? char(9) : "") + "." : ""))
    }
    else {
        if "`stat'" != "" {
            // The variables in the order of their statistic.
            tempname sv
            matrix `sv' = J(`nv', 2, .)
            local i 0
            foreach v of local vars {
                local ++i
                quietly summarize `v' if `touse', detail
                matrix `sv'[`i', 1] = cond("`stat'" == "median", r(p50), r(mean))
                matrix `sv'[`i', 2] = `i'
            }
            mata: st_local("ord", invtokens(strofreal(order(st_matrix(st_local("sv")), (1, 2))')))
            local sorted ""
            foreach j of local ord {
                local sorted `sorted' `: word `j' of `vars''
            }
            local vars `sorted'
        }
        if `desc' {
            local rev ""
            foreach v of local vars {
                local rev `v' `rev'
            }
            local vars `rev'
        }
        local ngroups `nv'
        local _ex_olevels ""
        local _ex_olabels ""
        local _ex_otype ""
        local _ex_omiss 0
    }
    mata: _xl = J(1, 0, "")
    foreach v of local vars {
        mata: _xl = _xl, (st_varlabel("`v'") != "" ? st_varlabel("`v'") : "`v'")
    }
    mata: st_local("vlabels", invtokens(subinstr(_xl, char(9), " "), char(9)))
    mata: mata drop _xl
    if "`over'" == "" mata: st_strscalar(st_local("lab_sc"), st_local("vlabels"))
    c_local _ex_vars `vars'
    c_local _ex_vlabels : copy local vlabels
    c_local _ex_over `over'
    c_local _ex_olevels : copy local _ex_olevels
    c_local _ex_olabels : copy local _ex_olabels
    c_local _ex_otype `_ex_otype'
    c_local _ex_omiss `_ex_omiss'
    c_local _ex_ngroups `ngroups'
    c_local _ex_N `N'
end

// ================================================================
// _dash_extra_density <opts_sc> <lab_sc> <touse> <ridge> <wtype> <wvar>
//                     <varlist>  -- what dash ridgeline and dash violin
// share
// ================================================================
// Takes out of the string scalar <opts_sc> the options of a type that
// draws one kernel density a group: over(varname) (numeric or string;
// its levels the groups, missing keeps the rows with no level as a last
// group), kernel() (kdensity's names and abbreviations), bwidth(#),
// n(#) (the points of a curve, 100; below 2 takes that default, as
// kdensity takes its own), common (one bandwidth a variable for all
// groups), and the look: color() fcolor() lcolor() lwidth()
// fintensity().  <ridge> 1 (ridgeline): sort(mean|median) and descending
// order the groups, and over() with more than one variable is refused;
// 0 (violin): the variables stand side by side in each level.  Without
// over() each variable is a group.  A row is drawn when it has a level
// and a value of at least one variable.
//
// Refusals are kdensity's and graph box's own words (measured
// 15dec2026): "invalid kernel function" and "bandwidth must be
// positive", r(198); over()'s variable not found r(111), more than one
// r(103).  bwidth(0) takes the rule's bandwidth, as kdensity's does.
//
// Leaves the options to hand on in <opts_sc>, the groups' labels in
// <lab_sc> (_dash_extra_places), the plot's pairs in the Mata global
// _xp, and sets the caller's locals _ex_vars, _ex_over, _ex_ngroups,
// _ex_N (_dash_extra_places') and _ex_rbw (the bandwidth typed, or the
// one bandwidth of a graph of one group or under common -- kdensity's
// own -- else missing).
// ================================================================
program _dash_extra_density
    version 19
    gettoken opts_sc 0 : 0
    gettoken lab_sc 0 : 0
    gettoken touse 0 : 0
    gettoken ridge 0 : 0
    gettoken wtype 0 : 0
    gettoken wv 0 : 0
    local vars `0'
    local nv : word count `vars'
    local decl over:over kernel:kernel bwidth:bwidth n:n common:common! missing:missing! color:color fcolor:fcolor lcolor:lcolor lwidth:lwidth fintensity:fintensity
    if `ridge' local decl `decl' sort:sort descending:descending!
    else local _ct_n_sort 0
    if !`ridge' local _ct_n_descending 0
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), st_local("decl"))
    mata: st_strscalar(st_local("opts_sc"), st_local("_ct_rest"))
    local kernel epanechnikov
    if `_ct_n_kernel' {
        mata: st_local("kernel", ustrregexm(st_local("_ct_kernel"), "[A-Z]") ? "" : _dash_kernel_full(strtrim(st_local("_ct_kernel"))))
        mata: st_local("ok", strofreal(anyof(("epanechnikov", "epan2", "biweight", "cosine", "gaussian", "parzen", "rectangle", "triangle"), st_local("kernel"))))
        if !`ok' {
            display as error "invalid kernel function"
            exit 198
        }
    }
    local bw 0
    if `_ct_n_bwidth' {
        capture confirm number `_ct_bwidth'
        if _rc {
            display as error "option bwidth() incorrectly specified"
            exit 198
        }
        if `_ct_bwidth' < 0 {
            display as error "bandwidth must be positive"
            exit 198
        }
        // (bwidth(0) is the rule's bandwidth, as kdensity's is.)
        local bw = `_ct_bwidth'
    }
    local n 100
    if `_ct_n_n' {
        capture confirm integer number `_ct_n'
        if _rc {
            display as error "option n() incorrectly specified"
            exit 198
        }
        if `_ct_n' >= 2 local n = `_ct_n'
    }
    local stat ""
    if `_ct_n_sort' {
        local stat = strtrim(`"`_ct_sort'"')
        if !inlist(`"`stat'"', "mean", "median") {
            display as error "option sort() incorrectly specified"
            exit 198
        }
    }
    _dash_extra_places `lab_sc' `touse' `ridge' `_ct_n_missing' "`stat'" `_ct_n_descending' `"`_ct_over'"' `vars'
    local vars `_ex_vars'
    local over `_ex_over'
    local ngroups `_ex_ngroups'
    local N `_ex_N'
    local vlabels : copy local _ex_vlabels
    local w ""
    if "`wtype'" != "" local w [`wtype'=`wv']
    local v1 : word 1 of `vars'
    local rbw .
    if `bw' > 0 local rbw `bw'
    else if `nv' == 1 & (`_ct_n_common' | `ngroups' == 1) {
        capture quietly kdensity `v1' if `touse' `w', nograph kernel(`kernel')
        if !_rc local rbw = r(bwidth)
    }
    mata: _xp = ("vlist", "`vars'", "vlabels", st_local("vlabels"), "over", "`over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "kernel", "`kernel'", "bw", _dash_extra_num(`bw'), "n", "`n'", "common", "`_ct_n_common'", "weight", "`wtype'", "wexp", "`wv'", "colors", st_local("_ct_color"), "fcolors", st_local("_ct_fcolor"), "lcolors", st_local("_ct_lcolor"), "lwidth", st_local("_ct_lwidth"), "fintensity", st_local("_ct_fintensity"))
    c_local _ex_vars `vars'
    c_local _ex_over `over'
    c_local _ex_ngroups `ngroups'
    c_local _ex_N `N'
    c_local _ex_rbw `rbw'
end

// ================================================================
// _dash_extra_k_ridgeline  -- dash ridgeline varname, over(groupvar),
// or dash ridgeline varlist (a ridge a variable)
// ================================================================
// One ridge a group: the group's kernel density -- dash kdensity's, for
// the same rows -- standing on its row, the first group at the top and
// each ridge drawn over the one above.  Own options: overlap(#) the
// height of the tallest ridge in rows (1.5), and _dash_extra_density's.
// The rows are labelled with the groups' labels by a ylabel() written
// here unless one was typed; the y title is over()'s variable's label
// and the x title the variable's (none for several), unless typed.
// r(N) the rows drawn, r(n_groups) the ridges, r(bwidth) (see
// _dash_extra_density).
// ================================================================
program _dash_extra_k_ridgeline, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(numeric) [fweight aweight]
    _dash_extra_weight wv `weight' `exp'
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "overlap:overlap")
    local overlap 1.5
    if `_ct_n_overlap' {
        capture confirm number `_ct_overlap'
        if _rc local overlap 0
        else local overlap = `_ct_overlap'
        if !(`overlap' > 0) {
            display as error "option overlap() incorrectly specified"
            exit 198
        }
    }
    tempname rest_sc lab_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    capture noisily _dash_extra_density `rest_sc' `lab_sc' `touse' 1 "`weight'" "`wv'" `varlist'
    if _rc {
        local rc = _rc
        capture scalar drop `rest_sc' `lab_sc'
        exit `rc'
    }
    local v1 : word 1 of `_ex_vars'
    local onevar = cond(`: word count `_ex_vars'' == 1, "`v1'", "")
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "y", st_strscalar(st_local("lab_sc")), 1, "`_ex_over'"))
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "x", "", 0, "`onevar'"))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = _xp, ("overlap", _dash_extra_num(`overlap'), "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("ridgeline", "`v1'", "`v1'", _xp, "`_ex_vars' `_ex_over' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc' `lab_sc'
    return scalar N = `_ex_N'
    return scalar n_groups = `_ex_ngroups'
    return scalar bwidth = `_ex_rbw'
end

// ================================================================
// _dash_extra_k_violin  -- dash violin varlist [, over(groupvar)]
// ================================================================
// One violin a group: the group's kernel density mirrored about its
// place on the group axis, with a box inside (the adjacent values, the
// quartiles and the median, as graph box reckons them).  The places are
// over()'s levels, the variables side by side in each; without over()
// each variable has a place.  Own options: scale(area|count|width) (one
// density scale for all, so equal areas; the density times the group's
// rows; or every violin as wide as its place), side(both|left|right),
// horizontal, nobox, nomedian, and _dash_extra_density's.  The group
// axis is labelled with the groups' labels and titled with over()'s
// variable's label, the value axis with the variable's (none for
// several), unless typed.  r(N), r(n_groups) (the places), r(bwidth).
// ================================================================
program _dash_extra_k_violin, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(numeric) [fweight aweight]
    _dash_extra_weight wv `weight' `exp'
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "scale:scale side:side horizontal:horizontal! nobox:nobox! nomedian:nomedian!")
    local scale area
    if `_ct_n_scale' {
        local scale = strtrim(`"`_ct_scale'"')
        if !inlist(`"`scale'"', "area", "count", "width") {
            display as error "option scale() incorrectly specified"
            exit 198
        }
    }
    local side both
    if `_ct_n_side' {
        local side = strtrim(`"`_ct_side'"')
        if !inlist(`"`side'"', "both", "left", "right") {
            display as error "option side() incorrectly specified"
            exit 198
        }
    }
    local hz `_ct_n_horizontal'
    local nobox `_ct_n_nobox'
    local nomedian `_ct_n_nomedian'
    tempname rest_sc lab_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    capture noisily _dash_extra_density `rest_sc' `lab_sc' `touse' 0 "`weight'" "`wv'" `varlist'
    if _rc {
        local rc = _rc
        capture scalar drop `rest_sc' `lab_sc'
        exit `rc'
    }
    local v1 : word 1 of `_ex_vars'
    // The value axis is titled by the variable when it is the only one,
    // or when over() names the places.
    local onevar = cond(`: word count `_ex_vars'' == 1 & "`_ex_over'" != "", "`v1'", "")
    local ga = cond(`hz', "y", "x")
    local va = cond(`hz', "x", "y")
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "`ga'", st_strscalar(st_local("lab_sc")), `hz', "`_ex_over'"))
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "`va'", "", 0, "`onevar'"))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = _xp, ("scale", "`scale'", "side", "`side'", "horizontal", "`hz'", "nobox", "`nobox'", "nomedian", "`nomedian'", "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("violin", "`v1'", "`v1'", _xp, "`_ex_vars' `_ex_over' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc' `lab_sc'
    return scalar N = `_ex_N'
    return scalar n_groups = `_ex_ngroups'
    return scalar bwidth = `_ex_rbw'
end

// ================================================================
// _dash_extra_k_ellipse  -- dash ellipse yvar xvar [, over(groupvar)]
// ================================================================
// One ellipse a group over the group's points: the data's ellipse at
// level(#) percent (c(level); the points z with (z - m)' S^-1 (z - m)
// equal to the chi-squared quantile with 2 degrees of freedom), or under
// mean the ellipse of the means (Hotelling's).  Own options: over()
// (numeric or string; missing keeps the rows with no level as a last
// group), level(#) (refused outside 10 to 99.99 in Stata's words for a
// level, r(198)), mean, noscatter (no points), nofill, n(#) the vertices
// (100; below 8 takes that default), the look color() fcolor() lcolor()
// lwidth() fintensity() (a list a group) and the points' msymbol()
// msize().  r(N) the rows drawn, r(level), r(n_groups).
// ================================================================
program _dash_extra_k_ellipse, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=2 max=2 numeric) [fweight aweight]
    gettoken yv xv : varlist
    local xv `xv'
    _dash_extra_weight wv `weight' `exp'
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "over:over level:level mean:mean! noscatter:noscatter! nofill:nofill! n:n missing:missing! color:color fcolor:fcolor lcolor:lcolor lwidth:lwidth fintensity:fintensity msymbol:msymbol msize:msize")
    local level = c(level)
    if `_ct_n_level' {
        capture confirm number `_ct_level'
        if _rc local level 0
        else local level = `_ct_level'
        if !(`level' >= 10 & `level' <= 99.99) {
            display as error "level() must be between 10 and 99.99 inclusive"
            exit 198
        }
    }
    local n 100
    if `_ct_n_n' {
        capture confirm integer number `_ct_n'
        if _rc {
            display as error "option n() incorrectly specified"
            exit 198
        }
        if `_ct_n' >= 8 local n = `_ct_n'
    }
    local over ""
    if `_ct_n_over' {
        capture unab over : `_ct_over', max(1)
        if _rc == 103 {
            display as error "too many variables specified"
            exit 103
        }
        else if _rc unab over : `_ct_over', max(1)
        if !`_ct_n_missing' markout `touse' `over', strok
    }
    _dash_extra_rows `touse' `yv' `xv'
    local N = r(N)
    local ngroups 1
    local _ex_olevels ""
    local _ex_olabels ""
    local _ex_otype ""
    local _ex_omiss 0
    if "`over'" != "" {
        mata: _dash_extra_levels("`over'", "`touse'", `_ct_n_missing', "", "", 0)
        local ngroups `_ex_nlev'
    }
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    mata: _xp = ("over", "`over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "level", _dash_extra_num(`level'), "mean", "`_ct_n_mean'", "noscatter", "`_ct_n_noscatter'", "nofill", "`_ct_n_nofill'", "n", "`n'", "weight", "`weight'", "wexp", "`wv'", "colors", st_local("_ct_color"), "fcolors", st_local("_ct_fcolor"), "lcolors", st_local("_ct_lcolor"), "lwidth", st_local("_ct_lwidth"), "fintensity", st_local("_ct_fintensity"), "msymbol", st_local("_ct_msymbol"), "msize", st_local("_ct_msize"))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = _xp, ("byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("ellipse", "`yv'", "`xv'", _xp, "`over' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc'
    return scalar N = `N'
    return scalar level = `level'
    return scalar n_groups = `ngroups'
end

// ================================================================
// _dash_extra_k_strip  -- dash strip varlist [, over(groupvar)]
// ================================================================
// One point a row and variable, at its value along the value axis and at
// its group's place along the group axis: the places are over()'s
// levels, the variables side by side in each; without over() each
// variable has a place.  Own options: over() and missing
// (_dash_extra_places), jitter(#) (the points spread at random over #
// percent of the room a group has; 0, the default, in a line) with
// jitterseed(#), stack (the rows of one value side by side, no
// randomness), horizontal, mean and median (a mark across each group at
// that statistic), and the markers' mcolor() (a list a variable)
// msymbol() msize().  The group axis is labelled and the axes titled as
// dash violin's.  r(N) the rows drawn, r(n_groups) the places.
// ================================================================
program _dash_extra_k_strip, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(numeric)
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "over:over missing:missing! jitter:jitter jitterseed:jitterseed stack:stack! horizontal:horizontal! mean:mean! median:median! mcolor:mcolor msymbol:msymbol msize:msize")
    local jitter 0
    if `_ct_n_jitter' {
        capture confirm number `_ct_jitter'
        if _rc local jitter -1
        else local jitter = `_ct_jitter'
        if `jitter' < 0 {
            display as error "option jitter() incorrectly specified"
            exit 198
        }
    }
    local seed ""
    if `_ct_n_jitterseed' {
        capture confirm integer number `_ct_jitterseed'
        if _rc {
            display as error "option jitterseed() incorrectly specified"
            exit 198
        }
        local seed = `_ct_jitterseed'
    }
    local hz `_ct_n_horizontal'
    tempname rest_sc lab_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    mata: st_strscalar(st_local("lab_sc"), "")
    capture noisily _dash_extra_places `lab_sc' `touse' 0 `_ct_n_missing' "" 0 `"`_ct_over'"' `varlist'
    if _rc {
        local rc = _rc
        capture scalar drop `rest_sc' `lab_sc'
        exit `rc'
    }
    local v1 : word 1 of `_ex_vars'
    local onevar = cond(`: word count `_ex_vars'' == 1 & "`_ex_over'" != "", "`v1'", "")
    local ga = cond(`hz', "y", "x")
    local va = cond(`hz', "x", "y")
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "`ga'", st_strscalar(st_local("lab_sc")), `hz', "`_ex_over'"))
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "`va'", "", 0, "`onevar'"))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = ("vlist", "`_ex_vars'", "vlabels", st_local("_ex_vlabels"), "over", "`_ex_over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "jitter", _dash_extra_num(`jitter'), "jitterseed", "`seed'", "stack", "`_ct_n_stack'", "horizontal", "`hz'", "mean", "`_ct_n_mean'", "median", "`_ct_n_median'", "colors", st_local("_ct_mcolor"), "msymbol", st_local("_ct_msymbol"), "msize", st_local("_ct_msize"), "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("strip", "`v1'", "`v1'", _xp, "`_ex_vars' `_ex_over' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc' `lab_sc'
    return scalar N = `_ex_N'
    return scalar n_groups = `_ex_ngroups'
end

// ================================================================
// _dash_extra_stacked <stream> <text_sc> <opts_sc> <plot_sc> <vars_sc>
//                     <touse>  -- dash stackarea and dash streamgraph
// ================================================================
// yvars xvar: a series a y variable; or yvar xvar, over(groupvar): a
// series a level (numeric or string; missing keeps the rows with no
// level as a last series; over() with more than one y variable is
// refused, r(198)).  A series' value at an x is the sum of its rows
// there, which a note says when two rows of a series share an x.  Own
// options: reverse (the series in the other order), sort (the x are
// always in order; taken for a do-file that types it), the look color()
// fcolor() lcolor() lwidth() fintensity() (a list a series); <stream> 0
// (stackarea): percent (each x's shares); 1 (streamgraph): baseline(
// silhouette|wiggle) (silhouette) and smooth, and a value below zero is
// drawn as zero, which a note says.  The y axis is titled with the one
// variable's label, "Percent" under percent, nothing for several,
// unless typed.  r(N) the rows drawn, r(k) the series.
// ================================================================
program _dash_extra_stacked, rclass
    version 19
    args stream text_sc opts_sc plot_sc vars_sc touse
    local type = cond(`stream', "streamgraph", "stackarea")
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=2 numeric)
    local nv : word count `varlist'
    local xv : word `nv' of `varlist'
    local ny = `nv' - 1
    local yvars ""
    forvalues i = 1/`ny' {
        local yvars `yvars' `: word `i' of `varlist''
    }
    local decl over:over missing:missing! reverse:reverse! sort:sort! color:color fcolor:fcolor lcolor:lcolor lwidth:lwidth fintensity:fintensity
    if `stream' local decl `decl' baseline:baseline smooth:smooth!
    else local decl `decl' percent:percent!
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), st_local("decl"))
    local baseline ""
    local smooth 0
    local percent 0
    if `stream' {
        local baseline silhouette
        if `_ct_n_baseline' {
            local baseline = strtrim(`"`_ct_baseline'"')
            if !inlist(`"`baseline'"', "silhouette", "wiggle") {
                display as error "option baseline() incorrectly specified"
                exit 198
            }
        }
        local smooth `_ct_n_smooth'
    }
    else local percent `_ct_n_percent'
    local over ""
    if `_ct_n_over' {
        capture unab over : `_ct_over', max(1)
        if _rc == 103 {
            display as error "too many variables specified"
            exit 103
        }
        else if _rc unab over : `_ct_over', max(1)
        if `ny' > 1 {
            display as error "over() may not be combined with more than one variable"
            exit 198
        }
        if !`_ct_n_missing' markout `touse' `over', strok
    }
    tempvar any
    quietly generate byte `any' = 0
    foreach v of local yvars {
        quietly replace `any' = 1 if !missing(`v')
    }
    quietly replace `touse' = 0 if !`any'
    _dash_extra_rows `touse' `xv'
    local N = r(N)
    local k `ny'
    local _ex_olevels ""
    local _ex_olabels ""
    local _ex_otype ""
    local _ex_omiss 0
    if "`over'" != "" {
        mata: _dash_extra_levels("`over'", "`touse'", `_ct_n_missing', "", "", 0)
        local k `_ex_nlev'
    }
    // Two rows of one series at one x are summed.
    tempvar tag
    quietly egen byte `tag' = tag(`over' `xv') if `touse', missing
    quietly count if `touse' & !`tag'
    if r(N) display as text "dash: rows of one series with the same `xv' are summed"
    if `stream' {
        local below 0
        foreach v of local yvars {
            quietly count if `touse' & `v' < 0
            local below = `below' + r(N)
        }
        if `below' display as text "dash: `below' values below zero are drawn as zero by dash streamgraph"
    }
    mata: _xl = J(1, 0, "")
    foreach v of local yvars {
        mata: _xl = _xl, (st_varlabel("`v'") != "" ? st_varlabel("`v'") : "`v'")
    }
    mata: st_local("vlabels", invtokens(subinstr(_xl, char(9), " "), char(9)))
    mata: mata drop _xl
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    mata: st_local("typed", strofreal(ustrregexm(st_local("_ct_rest"), "(^|[ ,])yti(t|tl|tle)?\(")))
    if `percent' & !`typed' mata: st_strscalar(st_local("rest_sc"), st_strscalar(st_local("rest_sc")) + " ytitle(" + char(34) + "Percent" + char(34) + ")")
    else mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "y", "", 0, `ny' == 1 ? "`yvars'" : ""))
    _dash_extra_by `touse' 0 `rest_sc'
    local y1 : word 1 of `yvars'
    mata: _xp = ("vlist", "`yvars'", "vlabels", st_local("vlabels"), "over", "`over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "percent", "`percent'", "reverse", "`_ct_n_reverse'", "baseline", "`baseline'", "smooth", "`smooth'", "colors", st_local("_ct_color"), "fcolors", st_local("_ct_fcolor"), "lcolors", st_local("_ct_lcolor"), "lwidth", st_local("_ct_lwidth"), "fintensity", st_local("_ct_fintensity"), "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("`type'", "`y1'", "`xv'", _xp, "`yvars' `over' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc'
    return scalar N = `N'
    return scalar k = `k'
end

// _dash_extra_k_stackarea, _dash_extra_k_streamgraph  -- the two types'
// grammars: _dash_extra_stacked's.
program _dash_extra_k_stackarea, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    _dash_extra_stacked 0 `text_sc' `opts_sc' `plot_sc' `vars_sc' `touse'
    return add
end

program _dash_extra_k_streamgraph, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    _dash_extra_stacked 1 `text_sc' `opts_sc' `plot_sc' `vars_sc' `touse'
    return add
end

// ================================================================
// _dash_extra_k_donut  -- dash donut's grammar
// ================================================================
// graph pie's three forms and every option of graph pie, read by graph
// pie's own grammar (_dash_graph, its refusals in Stata's words and
// codes), plus two of dash donut's own: hole(#), the hole's radius in
// percent of the ring's (0 to under 100; 50 with none typed; 0 is the
// pie), and total or total(text), one text in the hole -- the text
// typed, or the slices' total.  The plot is graph pie's with the type
// donut and these.  With no positive slice nothing is drawn, as graph
// pie draws nothing.  r(N) the rows read.
// ================================================================
program _dash_extra_k_donut, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "hole:hole total:total totalword:total!")
    local hole 50
    if `_ct_n_hole' {
        capture confirm number `_ct_hole'
        if _rc | `_ct_n_hole' > 1 {
            display as error "option hole() incorrectly specified"
            exit 198
        }
        if !(`_ct_hole' >= 0 & `_ct_hole' < 100) {
            display as error "hole() must be 0 or more and less than 100"
            exit 198
        }
        local hole `_ct_hole'
    }
    local total = (`_ct_n_total' + `_ct_n_totalword') > 0
    mata: st_local("ttext", strtrim(st_local("_ct_total")))
    mata: st_local("ttext", ustrregexm(st_local("ttext"), "^" + char(34) + "(.*)" + char(34) + "$") ? ustrregexs(1) : st_local("ttext"))
    tempname cmd_sc
    mata: st_strscalar(st_local("cmd_sc"), "gpie " + st_strscalar(st_local("text_sc")) + " if " + st_local("touse") + (strtrim(st_local("_ct_rest")) != "" ? ", " + st_local("_ct_rest") : ""))
    mata: st_local("cmd", st_strscalar(st_local("cmd_sc")))
    capture scalar drop `cmd_sc'
    _dash_graph `cmd'
    mata: _dash_stg_get("_gf_key _gf_plot _gf_vars _gf_opts _gf_if _gf_in _gf_seg _gf_rest")
    // The rows read: those of if and in, less a row with no over()
    // value unless missing is typed.
    mata: _dash_cmd_take(st_local("_ct_rest"), "over:over missing:missing!")
    if `_ct_n_over' & !`_ct_n_missing' {
        capture unab _dn_over : `_ct_over'
        if !_rc markout `touse' `_dn_over', strok
    }
    quietly count if `touse'
    return scalar N = r(N)
    if `: length local _gf_plot' {
        mata: st_local("_gf_plot", subinstr(st_local("_gf_plot"), char(34) + "type" + char(34) + ":" + char(34) + "gpie" + char(34), char(34) + "type" + char(34) + ":" + char(34) + "donut" + char(34), 1))
        mata: st_local("_gf_plot", subinstr(st_local("_gf_plot"), char(34) + "options" + char(34) + ":{", char(34) + "options" + char(34) + ":{" + char(34) + "hole" + char(34) + ":" + char(34) + "`hole'" + char(34) + "," + char(34) + "total" + char(34) + ":" + char(34) + "`total'" + char(34) + "," + char(34) + "total_text" + char(34) + ":" + char(34) + _dash_json_escape(st_local("ttext")) + char(34) + ",", 1))
    }
    mata: st_strscalar(st_local("plot_sc"), st_local("_gf_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_gf_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_local("_gf_opts"))
end

// ================================================================
// _dash_extra_stat <text_sc> <default> <word> [more statistics]  -- the
// (stat) before a type's variable
// ================================================================
// _dash_extra_needs <module> <what>  -- an optional package (WP-60 60-02)
// ================================================================
// Passes when the Python package <module> can be imported in dash's own
// Python session; else stops with r(198), the code dash gives when a
// required package is missing, naming <what> needs it and the command
// that installs it (D142).  Nothing is run outside Stata's Python, and
// the working directory is kept off the import path while it is asked.
// ================================================================
program _dash_extra_needs
    version 19
    args mod what
    if !ustrregexm("`mod'", "^[a-z][a-z0-9_]*$") {
        display as error "dash: `mod' is not a package name"
        exit 198
    }
    python: import sys, os; _dash_xn_sp = list(sys.path); sys.path[:] = [p for p in sys.path if p not in ("", os.getcwd())]
    capture python: import `mod'
    local _xn_rc = _rc
    python: import sys; sys.path[:] = _dash_xn_sp
    if `_xn_rc' {
        display as error "dash: `what' needs the Python package `mod'; type {bf:dash_setup, optional(`mod')} to install it"
        exit 198
    }
end

// ================================================================
// Reads the string scalar <text_sc> ("(stat) varname ..."), takes a
// leading (stat) out of it and sets the caller's local _ex_stat to it,
// <default> with none typed.  The statistics known: mean median sum
// count min max sd semean sebinomial sepoisson iqr rawsum, p1 to p99
// and those named after <word>; another is refused, r(198).
// ================================================================
program _dash_extra_stat
    version 19
    gettoken text_sc 0 : 0
    gettoken dflt 0 : 0
    gettoken word more : 0
    mata: st_local("t", strtrim(st_strscalar(st_local("text_sc"))))
    local stat `dflt'
    mata: st_local("has", strofreal(ustrregexm(st_local("t"), "^\(([^()]*)\)(.*)$")))
    if `has' {
        mata: st_local("stat", strtrim(ustrregexs(1))); st_local("t", ustrregexs(2))
        local known mean median sum count min max sd semean sebinomial sepoisson iqr rawsum `more'
        mata: st_local("pct", strofreal(ustrregexm(st_local("stat"), "^p([1-9][0-9]?)$")))
        if !`pct' & !`: list stat in known' {
            mata: _dash_say("err", "(", st_local("stat"), ") is not a statistic dash " + st_local("word") + " knows")
            exit 198
        }
    }
    mata: st_strscalar(st_local("text_sc"), st_local("t"))
    c_local _ex_stat `stat'
end

// ================================================================
// _dash_extra_tally <touse> <stat> <yvar|.> <wtype|.> <wvar|.> <sort>
//                   <subtotal values|.> <byvars>  -- the statistic of
// each category, as Stata's collapse reckons it
// ================================================================
// Over the rows <touse> keeps: (stat) of <yvar> (. : a count of rows)
// under the weight, by <byvars> (one or two variables; a missing value
// is a category).  Sets the caller's locals _ex_tn (the categories),
// _ex_tpos (those whose value is above zero), _ex_tsum (the values'
// sum) and, for one variable, _ex_torder -- the categories' places
// among the variable's levels (from 0; the one of the rows with no
// level last), in the levels' order for <sort> 0, by value least first
// for 1, greatest first for 2 -- and _ex_tsub, the places of the
// values of <subtotal values> (a numlist; one that is no level of a
// numeric variable is refused, r(198)).  The work is done on a frame of
// the rows (_dash_extra_tally_in), so the data in memory are untouched.
// ================================================================
program _dash_extra_tally
    version 19
    gettoken touse 0 : 0
    gettoken stat 0 : 0
    gettoken yv 0 : 0
    gettoken wtype 0 : 0
    gettoken wv 0 : 0
    gettoken sort 0 : 0
    gettoken subs byvars : 0
    // (A frame of the rows, not preserve: the caller's data may be
    // preserved already.)
    tempname fr
    local keep `byvars'
    if "`yv'" != "." local keep `keep' `yv'
    if "`wtype'" != "." local keep `keep' `wv'
    local keep : list uniq keep
    frame put `keep' if `touse', into(`fr')
    capture noisily frame `fr': _dash_extra_tally_in `stat' `yv' `wtype' `wv' `sort' "`subs'" `byvars'
    local rc = _rc
    frame drop `fr'
    if `rc' exit `rc'
    foreach l in tn tpos tsum torder tsub {
        c_local _ex_`l' `_ex_`l''
    }
end

// _dash_extra_tally_in -- _dash_extra_tally's work, on the frame of the
// rows: the same arguments less <touse>, the same locals set.
program _dash_extra_tally_in
    version 19
    gettoken stat 0 : 0
    gettoken yv 0 : 0
    gettoken wtype 0 : 0
    gettoken wv 0 : 0
    gettoken sort 0 : 0
    gettoken subs byvars : 0
    local byvars : list retokenize byvars
    local nb : word count `byvars'
    tempvar v one idx
    local wgt ""
    if "`wtype'" != "." local wgt [`wtype' = `wv']
    foreach b of local byvars {
        capture confirm numeric variable `b'
        if !_rc quietly replace `b' = . if missing(`b')
    }
    if "`yv'" == "." {
        quietly generate byte `one' = 1
        quietly collapse (count) `v' = `one' `wgt', by(`byvars')
    }
    else quietly collapse (`stat') `v' = `yv' `wgt', by(`byvars')
    quietly count
    c_local _ex_tn `r(N)'
    quietly count if `v' > 0 & !missing(`v')
    c_local _ex_tpos `r(N)'
    quietly summarize `v', meanonly
    local sum = cond(r(N), r(sum), 0)
    c_local _ex_tsum `sum'
    c_local _ex_torder ""
    c_local _ex_tsub ""
    if `nb' != 1 exit
    sort `byvars'
    quietly count if !missing(`byvars')
    local k = r(N)
    quietly generate long `idx' = sum(!missing(`byvars')) - 1
    quietly replace `idx' = `k' if missing(`byvars')
    local found ""
    if "`subs'" != "." {
        capture confirm numeric variable `byvars'
        if _rc {
            display as error "subtotal() needs a numeric over() variable"
            exit 198
        }
        foreach s of numlist `subs' {
            quietly summarize `idx' if `byvars' == `s', meanonly
            if !r(N) {
                display as error "subtotal(): `s' is not a value of `byvars'"
                exit 198
            }
            local found `found' `=r(min)'
        }
    }
    c_local _ex_tsub `found'
    if `sort' == 1 sort `v' `idx'
    else if `sort' == 2 {
        gsort -`v' `idx'
    }
    else sort `idx'
    local order ""
    forvalues i = 1/`=_N' {
        local order `order' `=`idx'[`i']'
    }
    c_local _ex_torder `order'
end

// ================================================================
// _dash_extra_k_radialbar  -- dash radialbar [(stat)] yvar, over(catvar)
// ================================================================
// One bar a level of over() (one variable, numeric or string; required),
// its length (stat) of yvar over the level's rows: mean with none typed,
// or one of median sum count min max sd var cv semean sebinomial
// sepoisson iqr range rawsum skewness kurtosis p1 to p99.  Own options:
// group(var) gathers the bars by a second variable under a band a group;
// inner(#) the hole's radius in percent of the bars' (0 to 95; 30);
// scale(linear|sqrt|log); sort the bars by value (within a group),
// descending the other way round; angle0(#) where the first bar starts,
// degrees counter-clockwise from three o'clock (90); missing keeps the
// rows with no level (of over() and of group()) as a last bar or group;
// the look color() fcolor() lcolor() lwidth() fintensity() (a list a
// group).  r(N) the rows drawn, r(k) the bars.
// ================================================================
program _dash_extra_k_radialbar, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    _dash_extra_stat `text_sc' mean radialbar var cv range skewness kurtosis
    local stat `_ex_stat'
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=1 max=1 numeric) [fweight aweight pweight]
    local yv `varlist'
    _dash_extra_weight wv `weight' `exp'
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "over:over group:group inner:inner scale:scale angle0:angle0 sort:sort! descending:descending! missing:missing! color:color fcolor:fcolor lcolor:lcolor lwidth:lwidth fintensity:fintensity")
    if !`_ct_n_over' {
        display as error "option over() required"
        exit 198
    }
    foreach o in over group {
        local `o' ""
        if `_ct_n_`o'' {
            capture unab `o' : `_ct_`o'', max(1)
            if _rc == 103 {
                display as error "too many variables specified"
                exit 103
            }
            else if _rc unab `o' : `_ct_`o'', max(1)
            if !`_ct_n_missing' markout `touse' ``o'', strok
        }
    }
    local inner 30
    if `_ct_n_inner' {
        capture confirm number `_ct_inner'
        if _rc {
            display as error "option inner() incorrectly specified"
            exit 198
        }
        if !(`_ct_inner' >= 0 & `_ct_inner' <= 95) {
            display as error "inner() must be between 0 and 95"
            exit 198
        }
        local inner `_ct_inner'
    }
    local angle0 90
    if `_ct_n_angle0' {
        capture confirm number `_ct_angle0'
        if _rc {
            display as error "option angle0() incorrectly specified"
            exit 198
        }
        local angle0 `_ct_angle0'
    }
    local scale linear
    if `_ct_n_scale' {
        local scale = strtrim(`"`_ct_scale'"')
        if !inlist(`"`scale'"', "linear", "sqrt", "log") {
            display as error "option scale() incorrectly specified"
            exit 198
        }
    }
    _dash_extra_rows `touse' `yv' `wv'
    local N = r(N)
    mata: _dash_extra_levels("`over'", "`touse'", `_ct_n_missing', "", "", 0)
    local gl ""
    local gb ""
    local gt ""
    local gm 0
    if "`group'" != "" {
        local ol : copy local _ex_olevels
        local ob : copy local _ex_olabels
        local ot `_ex_otype'
        local om `_ex_omiss'
        mata: _dash_extra_levels("`group'", "`touse'", `_ct_n_missing', "", "", 0)
        local gl : copy local _ex_olevels
        local gb : copy local _ex_olabels
        local gt `_ex_otype'
        local gm `_ex_omiss'
        local _ex_olevels : copy local ol
        local _ex_olabels : copy local ob
        local _ex_otype `ot'
        local _ex_omiss `om'
    }
    tempvar tag
    quietly egen byte `tag' = tag(`group' `over') if `touse', missing
    quietly count if `tag' == 1 & `touse'
    local k = r(N)
    tempname rest_sc
    // A circle has no axis: no title is drawn for one.
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_local("_ct_rest"), "y", "", 0, ""))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = ("stat", "`stat'", "over", "`over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "group", "`group'", "glevels", st_local("gl"), "glabels", st_local("gb"), "gtype", "`gt'", "gmiss", "`gm'", "inner", _dash_extra_num(`inner'), "angle0", _dash_extra_num(`angle0'), "scale", "`scale'", "sort", "`_ct_n_sort'", "descending", "`_ct_n_descending'", "weight", "`weight'", "wexp", "`wv'", "colors", st_local("_ct_color"), "fcolors", st_local("_ct_fcolor"), "lcolors", st_local("_ct_lcolor"), "lwidth", st_local("_ct_lwidth"), "fintensity", st_local("_ct_fintensity"), "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("radialbar", "`yv'", "", _xp, "`yv' `over' `group' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc'
    return scalar N = `N'
    return scalar k = `k'
end

// ================================================================
// _dash_extra_k_treemap  -- dash treemap [(stat)] [yvar], over(var)
//                           [over(var2)]
// ================================================================
// One rectangle a level of over(), its area (stat) of yvar over the
// level's rows: sum with none typed (the statistics of
// _dash_extra_stat); with no yvar a count of rows.  A second over()
// is the groups the first's levels are nested in (as graph bar nests
// them).  A level whose value is not above zero is left out, which a
// note says.  Own options: labels(name|value|percent|none) the text in
// a rectangle (name), pad(#) the room round a group in percent of the
// region's height (0 to 10; 1), sort (the largest is always first:
// taken for a do-file that types it), missing, and the look color()
// fcolor() lcolor() lwidth() fintensity() (a list a group, or a level
// without groups).  r(N) the rows drawn, r(k) the rectangles.
// ================================================================
program _dash_extra_k_treemap, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    _dash_extra_stat `text_sc' sum treemap
    local stat `_ex_stat'
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax [varlist(max=1 numeric default=none)] [fweight aweight pweight]
    local yv `varlist'
    if "`yv'" == "" local stat count
    _dash_extra_weight wv `weight' `exp'
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "over:over labels:labels pad:pad sort:sort! missing:missing! color:color fcolor:fcolor lcolor:lcolor lwidth:lwidth fintensity:fintensity")
    if !`_ct_n_over' {
        display as error "option over() required"
        exit 198
    }
    if `_ct_n_over' > 2 {
        display as error "dash treemap takes one over() or two"
        exit 198
    }
    capture unab overs : `_ct_over', max(`_ct_n_over')
    if _rc == 103 | (!_rc & `: word count `overs'' != `_ct_n_over') {
        display as error "too many variables specified"
        exit 103
    }
    else if _rc unab overs : `_ct_over', max(`_ct_n_over')
    local over : word 1 of `overs'
    local group : word 2 of `overs'
    if !`_ct_n_missing' markout `touse' `overs', strok
    local show name
    if `_ct_n_labels' {
        local show = strtrim(`"`_ct_labels'"')
        if !inlist(`"`show'"', "name", "value", "percent", "none") {
            display as error "option labels() incorrectly specified"
            exit 198
        }
    }
    local pad 1
    if `_ct_n_pad' {
        capture confirm number `_ct_pad'
        if _rc {
            display as error "option pad() incorrectly specified"
            exit 198
        }
        if !(`_ct_pad' >= 0 & `_ct_pad' <= 10) {
            display as error "pad() must be between 0 and 10"
            exit 198
        }
        local pad `_ct_pad'
    }
    _dash_extra_rows `touse' `yv' `wv'
    local N = r(N)
    _dash_extra_tally `touse' `stat' `=cond("`yv'" == "", ".", "`yv'")' `=cond("`weight'" == "", ".", "`weight'")' `=cond("`wv'" == "", ".", "`wv'")' 0 . `group' `over'
    if `_ex_tpos' == 0 {
        display as error "dash treemap: no level has a value above zero"
        exit 2000
    }
    if `_ex_tn' > `_ex_tpos' display as text "dash: `=`_ex_tn' - `_ex_tpos'' levels with a value of zero or less are left out by dash treemap"
    local k `_ex_tpos'
    mata: _dash_extra_levels("`over'", "`touse'", `_ct_n_missing', "", "", 0)
    local gl ""
    local gb ""
    local gt ""
    local gm 0
    if "`group'" != "" {
        local ol : copy local _ex_olevels
        local ob : copy local _ex_olabels
        local ot `_ex_otype'
        local om `_ex_omiss'
        mata: _dash_extra_levels("`group'", "`touse'", `_ct_n_missing', "", "", 0)
        local gl : copy local _ex_olevels
        local gb : copy local _ex_olabels
        local gt `_ex_otype'
        local gm `_ex_omiss'
        local _ex_olevels : copy local ol
        local _ex_olabels : copy local ob
        local _ex_otype `ot'
        local _ex_omiss `om'
    }
    tempname rest_sc
    // The rectangles fill the plot region: no axis, no title of one.
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_local("_ct_rest"), "y", "", 0, ""))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = ("stat", "`stat'", "over", "`over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "group", "`group'", "glevels", st_local("gl"), "glabels", st_local("gb"), "gtype", "`gt'", "gmiss", "`gm'", "show", "`show'", "pad", _dash_extra_num(`pad'), "shape", _dash_extra_num(`_ex_shape'), "weight", "`weight'", "wexp", "`wv'", "colors", st_local("_ct_color"), "fcolors", st_local("_ct_fcolor"), "lcolors", st_local("_ct_lcolor"), "lwidth", st_local("_ct_lwidth"), "fintensity", st_local("_ct_fintensity"), "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("treemap", "`yv'", "", _xp, "`yv' `over' `group' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc'
    return scalar N = `N'
    return scalar k = `k'
end

// ================================================================
// _dash_extra_k_waterfall  -- dash waterfall [(stat)] yvar, over(stepvar)
// ================================================================
// One bar a level of over() (one variable), from the running total
// before it to the one after: the step's change is (stat) of yvar over
// the level's rows, sum with none typed (the statistics of
// _dash_extra_stat).  Own options: total or total(text) the last bar,
// from zero to the total ("Total"; drawn unless nototal); subtotal(
// numlist) a bar of the running total after each of those values of a
// numeric over(); sort(1) the steps by change, least first, descending
// greatest first; horizontal; noconnect (no line between two bars);
// blabel(bar|total|none) each bar's change or running total written at
// its end; risecolor() fallcolor() totalcolor(); missing.  The steps
// are named along the axis unless its label option is typed, and the
// value axis is titled with yvar's label.  r(N) the rows drawn,
// r(total) the total.
// ================================================================
program _dash_extra_k_waterfall, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    _dash_extra_stat `text_sc' sum waterfall
    local stat `_ex_stat'
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=1 max=1 numeric) [fweight aweight pweight]
    local yv `varlist'
    _dash_extra_weight wv `weight' `exp'
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "over:over total:total totalword:total! nototal:nototal! subtotal:subtotal sort:sort descending:descending! horizontal:horizontal! noconnect:noconnect! blabel:blabel risecolor:risecolor fallcolor:fallcolor totalcolor:totalcolor missing:missing!")
    if !`_ct_n_over' {
        display as error "option over() required"
        exit 198
    }
    capture unab over : `_ct_over', max(1)
    if _rc == 103 {
        display as error "too many variables specified"
        exit 103
    }
    else if _rc unab over : `_ct_over', max(1)
    if !`_ct_n_missing' markout `touse' `over', strok
    if (`_ct_n_total' | `_ct_n_totalword') & `_ct_n_nototal' {
        display as error "options total and nototal may not be combined"
        exit 198
    }
    mata: st_local("ttext", strtrim(st_local("_ct_total")))
    mata: st_local("ttext", ustrregexm(st_local("ttext"), "^" + char(34) + "(.*)" + char(34) + "$") ? ustrregexs(1) : st_local("ttext"))
    if `: length local ttext' == 0 local ttext Total
    local sort 0
    if `_ct_n_sort' {
        if strtrim(`"`_ct_sort'"') != "1" {
            display as error "option sort() incorrectly specified"
            exit 198
        }
        local sort = 1 + `_ct_n_descending'
    }
    local blabel ""
    if `_ct_n_blabel' {
        local blabel = strtrim(`"`_ct_blabel'"')
        if !inlist(`"`blabel'"', "bar", "total", "none") {
            display as error "option blabel() incorrectly specified"
            exit 198
        }
        if "`blabel'" == "none" local blabel ""
    }
    local subs .
    if `_ct_n_subtotal' {
        capture numlist `"`_ct_subtotal'"'
        if _rc {
            display as error "option subtotal() incorrectly specified"
            exit 198
        }
        local subs `r(numlist)'
    }
    _dash_extra_rows `touse' `yv' `wv'
    local N = r(N)
    _dash_extra_tally `touse' `stat' `yv' `=cond("`weight'" == "", ".", "`weight'")' `=cond("`wv'" == "", ".", "`wv'")' `sort' "`subs'" `over'
    local total `_ex_tsum'
    local order `_ex_torder'
    local subidx `_ex_tsub'
    mata: _dash_extra_levels("`over'", "`touse'", `_ct_n_missing', "", "", 0)
    // The bars' names along the axis, in drawn order.
    mata: _wl = tokens(st_local("_ex_olabels") + (`_ex_omiss' ? char(9) + "." : ""), char(9)); _wl = select(_wl, _wl :!= char(9)); _wt = J(1, 0, "")
    foreach i of local order {
        mata: _wt = _wt, _wl[`i' + 1]
        if `: list i in subidx' mata: _wt = _wt, "Subtotal"
    }
    if !`_ct_n_nototal' mata: _wt = _wt, st_local("ttext")
    mata: st_local("ticks", invtokens(_wt, char(9)))
    mata: mata drop _wl _wt
    tempname rest_sc
    local cat = cond(`_ct_n_horizontal', "y", "x")
    local val = cond(`_ct_n_horizontal', "x", "y")
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_local("_ct_rest"), "`cat'", st_local("ticks"), `_ct_n_horizontal', ""))
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "`val'", "", 0, "`yv'"))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = ("stat", "`stat'", "over", "`over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "order", "`order'", "subtotals", "`subidx'", "nototal", "`_ct_n_nototal'", "noconnect", "`_ct_n_noconnect'", "horizontal", "`_ct_n_horizontal'", "total_text", st_local("ttext"), "blabel", "`blabel'", "risecolor", st_local("_ct_risecolor"), "fallcolor", st_local("_ct_fallcolor"), "totalcolor", st_local("_ct_totalcolor"), "weight", "`weight'", "wexp", "`wv'", "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("waterfall", "`yv'", "", _xp, "`yv' `over' `wv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc'
    return scalar N = `N'
    return scalar total = `total'
end

// ================================================================
// _dash_extra_k_candlestick  -- dash candlestick open high low close
//                               [timevar]
// ================================================================
// One candle a row: a line from low to high, a body from open to
// close, at the row's time -- the fifth variable, else the time
// variable tsset names (none set: r(111), tsset's words).  Two rows of
// one time are refused in tsset's words, r(451).  Own options: ohlc
// (ticks at the opening and the close, no body), nogaps (the periods
// side by side in order of time, dates written at some of them unless
// xlabel() is typed), barwidth(#) the body's share of the least step
// between periods (above 0, to 1; 0.6), upcolor() and downcolor().
// A row whose high is below its low is drawn as given.  r(N) the rows
// drawn, r(up) those that close at or above their opening, r(down) the
// rest.
// ================================================================
program _dash_extra_k_candlestick, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=4 max=5 numeric)
    tokenize `varlist'
    local vo `1'
    local vh `2'
    local vl `3'
    local vc `4'
    local tv `5'
    if "`tv'" == "" {
        capture quietly tsset
        if !_rc local tv `r(timevar)'
        if "`tv'" == "" {
            display as error "time variable not set"
            display as error "    type the time variable after close, or use {bf:tsset} {it:varname} ..."
            exit 111
        }
    }
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "ohlc:ohlc! nogaps:nogaps! barwidth:barwidth upcolor:upcolor downcolor:downcolor")
    local bw 0.6
    if `_ct_n_barwidth' {
        capture confirm number `_ct_barwidth'
        if _rc {
            display as error "option barwidth() incorrectly specified"
            exit 198
        }
        if !(`_ct_barwidth' > 0 & `_ct_barwidth' <= 1) {
            display as error "barwidth() must be above 0 and at most 1"
            exit 198
        }
        local bw = strtrim("`_ct_barwidth'")
    }
    markout `touse' `vo' `vh' `vl' `vc' `tv'
    _dash_extra_rows `touse' `vo' `vh' `vl' `vc' `tv'
    local N = r(N)
    // (Counted in Mata: the data's sort order is not touched.)
    mata: st_local("dups", strofreal(rows(st_data(., "`tv'", "`touse'")) - rows(uniqrows(st_data(., "`tv'", "`touse'")))))
    if `dups' {
        display as error "repeated time values in sample"
        exit 451
    }
    quietly count if `touse' & `vc' >= `vo'
    local up = r(N)
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    _dash_extra_by `touse' 0 `rest_sc'
    if `_ct_n_nogaps' {
        // Some six of the periods are named, each at its place (three
        // in by()'s narrower panels).
        mata: _ct = sort(st_data(., "`tv'", "`touse'"), 1)
        local cstep = max(1, ceil(`N' / cond("`_ex_byvars'" == "", 6, 3)))
        local clab ""
        forvalues ci = 1(`cstep')`N' {
            mata: st_local("clab", st_local("clab") + " `ci' " + char(34) + strtrim(sprintf(st_varformat("`tv'"), _ct[`ci'])) + char(34))
        }
        mata: mata drop _ct
        mata: st_local("typed", strofreal(ustrregexm(st_strscalar(st_local("rest_sc")), "(^|[ ,])xlab(e|el)?\(")))
        if !`typed' mata: st_strscalar(st_local("rest_sc"), st_strscalar(st_local("rest_sc")) + " xlabel(" + st_local("clab") + ")")
        mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "x", "", 0, "`tv'"))
    }
    mata: _xp = ("open", "`vo'", "high", "`vh'", "low", "`vl'", "close", "`vc'", "time", "`tv'", "ohlc", "`_ct_n_ohlc'", "nogaps", "`_ct_n_nogaps'", "barwidth", "`bw'", "upcolor", st_local("_ct_upcolor"), "downcolor", st_local("_ct_downcolor"), "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("candlestick", "`vc'", (`_ct_n_nogaps' ? "" : "`tv'"), _xp, "`vo' `vh' `vl' `vc' `tv' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc'
    return scalar N = `N'
    return scalar up = `up'
    return scalar down = `N' - `up'
end

// ================================================================
// _dash_extra_k_parallel  -- dash parallel varlist, [over(groupvar)]
// ================================================================
// One line a row across the variables (two at least, numeric), each on
// an upright axis of its own.  Own options: standardize(range|z|none)
// (range), over(var) the lines' colours by group, alpha(#) their
// opacity (0 to 1; 0.5), reverse(varlist) the variables turned upside
// down (not with standardize(none)), order(varlist) the variables
// drawn first, in that order, missing (over()'s missing value a
// group), color() and lwidth().  A row with no value of one of the
// variables is left out.  The variables are named along the x axis
// unless xlabel() is typed.  r(N) the rows drawn, r(k) the variables.
// ================================================================
program _dash_extra_k_parallel, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    syntax varlist(min=2 numeric)
    local vl : list uniq varlist
    if `: word count `vl'' < 2 {
        display as error "too few variables specified"
        exit 102
    }
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "over:over standardize:standardize alpha:alpha reverse:reverse order:order missing:missing! color:color lwidth:lwidth")
    local over ""
    if `_ct_n_over' {
        capture unab over : `_ct_over', max(1)
        if _rc == 103 {
            display as error "too many variables specified"
            exit 103
        }
        else if _rc unab over : `_ct_over', max(1)
        if !`_ct_n_missing' markout `touse' `over', strok
    }
    local how range
    if `_ct_n_standardize' {
        local how = strtrim(`"`_ct_standardize'"')
        if !inlist(`"`how'"', "range", "z", "none") {
            display as error "option standardize() incorrectly specified"
            exit 198
        }
    }
    local alpha 0.5
    if `_ct_n_alpha' {
        capture confirm number `_ct_alpha'
        if _rc {
            display as error "option alpha() incorrectly specified"
            exit 198
        }
        if !(`_ct_alpha' >= 0 & `_ct_alpha' <= 1) {
            display as error "alpha() must be between 0 and 1"
            exit 198
        }
        local alpha = strtrim("`_ct_alpha'")
    }
    foreach o in reverse order {
        local `o' ""
        if `_ct_n_`o'' {
            unab `o' : `_ct_`o''
            local `o' : list uniq `o'
            local stray : list `o' - vl
            if "`stray'" != "" {
                display as error "`o'(): `: word 1 of `stray'' is not among the variables"
                exit 198
            }
        }
    }
    if "`reverse'" != "" & "`how'" == "none" {
        display as error "reverse() may not be combined with standardize(none)"
        exit 198
    }
    local rest : list vl - order
    local vl `order' `rest'
    markout `touse' `vl'
    _dash_extra_rows `touse' `vl'
    local N = r(N)
    local k : word count `vl'
    // Each variable's scale, over all the rows drawn: by()'s panels
    // share it.
    foreach st in min max mean sd {
        local p`st' ""
    }
    foreach v of local vl {
        quietly summarize `v' if `touse'
        foreach st in min max mean sd {
            mata: st_local("p`st'", st_local("p`st'") + " " + (st_numscalar("r(`st')") >= . ? "0" : _dash_extra_num(st_numscalar("r(`st')"))))
        }
    }
    if "`over'" != "" mata: _dash_extra_levels("`over'", "`touse'", `_ct_n_missing', "", "", 0)
    else {
        local _ex_olevels ""
        local _ex_olabels ""
        local _ex_otype ""
        local _ex_omiss ""
    }
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_local("_ct_rest"), "x", invtokens(tokens(st_local("vl")), char(9)), 0, ""))
    if "`how'" == "z" {
        mata: st_local("typed", strofreal(ustrregexm(st_local("_ct_rest"), "(^|[ ,])yti(t|tl|tle)?\(")))
        if !`typed' mata: st_strscalar(st_local("rest_sc"), st_strscalar(st_local("rest_sc")) + " ytitle(" + char(34) + "Standard deviations from the mean" + char(34) + ")")
    }
    else mata: st_strscalar(st_local("rest_sc"), _dash_extra_axis_text(st_strscalar(st_local("rest_sc")), "y", "", 0, ""))
    _dash_extra_by `touse' 0 `rest_sc'
    mata: _xp = ("vlist", "`vl'", "standardize", "`how'", "reverse", "`reverse'", "alpha", "`alpha'", "pmin", strtrim("`pmin'"), "pmax", strtrim("`pmax'"), "pmean", strtrim("`pmean'"), "psd", strtrim("`psd'"), "over", "`over'", "olevels", st_local("_ex_olevels"), "olabels", st_local("_ex_olabels"), "otype", "`_ex_otype'", "omiss", "`_ex_omiss'", "colors", st_local("_ct_color"), "lwidth", st_local("_ct_lwidth"), "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    mata: _dash_extra_plot("parallel", "`: word 1 of `vl''", "", _xp, "`vl' `over' `_ex_byvars'")
    mata: mata drop _xp
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    capture scalar drop `rest_sc'
    return scalar N = `N'
    return scalar k = `k'
end

// ================================================================
// _dash_extra_source <newframe> <if_sc> <in_sc> <source>  -- a table
// that is not the data in memory, read into a frame of its own
// ================================================================
// <source> is a frame's name, or a dataset's file: a text that is in
// double quotes, ends in .dta or holds a path separator.  Its rows that
// the if and in of the string scalars <if_sc> and <in_sc> keep ("" for a
// scalar's name: none) are put in the new frame <newframe> with every
// variable; the data in memory, the source frame and the file are as
// they were.  A frame or a file that is not found is refused as Stata
// refuses it (r(111), r(601)), and so is an if or in it cannot read.
// ================================================================
program _dash_extra_source
    version 19
    gettoken fr 0 : 0
    gettoken if_sc 0 : 0
    gettoken in_sc 0 : 0
    local qif ""
    local qin ""
    if "`if_sc'" != "." mata: st_local("qif", st_strscalar(st_local("if_sc")))
    if "`in_sc'" != "." mata: st_local("qin", st_strscalar(st_local("in_sc")))
    mata: st_local("src", strtrim(st_local("0")))
    mata: st_local("src", substr(st_local("src"), 1, 1) == char(96) ? substr(st_local("src"), 2, strlen(st_local("src")) - 2) : st_local("src"))
    mata: st_local("quoted", strofreal(substr(st_local("src"), 1, 1) == char(34)))
    if `quoted' mata: st_local("src", subinstr(st_local("src"), char(34), ""))
    mata: st_local("isfile", strofreal(strtoreal(st_local("quoted")) | ustrregexm(st_local("src"), "\.dta$") | strpos(st_local("src"), "/") > 0 | strpos(st_local("src"), char(92)) > 0))
    if `: length local src' == 0 {
        display as error "dash: a frame's name or a dataset's file is needed"
        exit 198
    }
    if `isfile' {
        frame create `fr'
        capture noisily frame `fr': use `macval(qif)' `macval(qin)' using `"`macval(src)'"'
        if _rc {
            local rc = _rc
            capture frame drop `fr'
            exit `rc'
        }
        exit
    }
    confirm name `src'
    confirm frame `src'
    frame `src': frame put * `macval(qif)' `macval(qin)', into(`fr')
end

// ================================================================
// _dash_extra_k_map  -- dash map, shaded areas and points on a map
// ================================================================
//   dash map [variable] [if] [in] using shapes.dta, id(var)
//       an area a row of the data in memory: id() names the area of the
//       shape dataset (its _ID; _X is the longitude and _Y the latitude,
//       in degrees, a part of an area ending at a row with a missing
//       coordinate), shaded by the variable
//   dash map [if] [in], points(latitude longitude)
//       points alone; points() joins the areas too
// Own options: id(var); label(var) the areas' names; the classes, under
// grmap's names and rules (measured 15dec2026): clmethod(quantile|eqint|
// stdev|boxplot|kmeans|custom|unique), clnumber(#) (4), clbreaks(numlist)
// with custom; continuous, a colour key in place of classes (with the
// colour-key options); fcolor() the classes' colours, ocolor() and
// osize() the outlines', ndfcolor() the colour of an area with no class;
// points(latitude longitude [, size(var) color(var) label(var) mcolor()
// msize() msymbol()]).
// The tables are filed beside the graph (_dash_map_build); the page
// tells a row by its observation number.  Coordinates that are not
// degrees are refused (D146).  r(N_areas), r(N_points), r(N_classes).
// ================================================================
program _dash_extra_k_map, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word using_sc if_sc in_sc
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    mata: st_local("usingf", st_strscalar(st_local("using_sc")))
    _dash_extra_colour
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "id:id points:points clmethod:clmethod clnumber:clnumber clbreaks:clbreaks continuous:continuous! fcolor:fcolor ocolor:ocolor osize:osize ndfcolor:ndfcolor label:label tiles:tiles scalebar:scalebar! " + st_local("_ex_colour_decl"))
    local rest : copy local _ct_rest
    syntax [varlist(max=1 numeric default=none)]
    local vv `varlist'
    // tiles(): a background from one of the listed services, by name.
    local tiles ""
    if `_ct_n_tiles' {
        local tiles = strtrim(stritrim(`"`macval(_ct_tiles)'"'))
        if !inlist(`"`macval(tiles)'"', "osm", "esri imagery", "esri street", "esri topo", "esri gray", "opentopomap", "usgs topo", "usgs imagery") {
            display as error "option tiles() incorrectly specified"
            display as error "    tiles() takes one of: osm, esri imagery, esri street, esri topo, esri gray, opentopomap, usgs topo, usgs imagery"
            exit 198
        }
    }
    local hasshp = `: length local usingf' > 0
    if !`hasshp' & !`_ct_n_points' {
        display as error "dash map: name the shape dataset after using, or give points()"
        exit 198
    }
    local idv ""
    local labv ""
    if !`hasshp' {
        if "`vv'" != "" {
            display as error "dash map: a variable shades the areas of a shape dataset, named after using"
            exit 198
        }
        foreach o in id label clmethod clnumber clbreaks continuous fcolor ocolor osize ndfcolor {
            if `_ct_n_`o'' {
                display as error "option `o' needs a shape dataset, named after using"
                exit 198
            }
        }
    }
    else {
        if !`_ct_n_id' {
            display as error "option id() required"
            exit 198
        }
        unab idv : `_ct_id', max(1)
        confirm numeric variable `idv'
        if `_ct_n_label' unab labv : `_ct_label', max(1)
    }
    // The classes.
    local method ""
    local k 4
    if "`vv'" == "" {
        foreach o in clmethod clnumber clbreaks continuous {
            if `_ct_n_`o'' {
                display as error "option `o' needs the variable the areas are shaded by"
                exit 198
            }
        }
    }
    else {
        local method quantile
        if `_ct_n_clmethod' {
            local method = strtrim(`"`_ct_clmethod'"')
            if !inlist(`"`method'"', "quantile", "eqint", "stdev", "boxplot", "kmeans", "custom", "unique") {
                display as error "option clmethod() incorrectly specified"
                exit 198
            }
            if `_ct_n_continuous' {
                display as error "continuous may not be combined with clmethod()"
                exit 198
            }
        }
        if `_ct_n_continuous' local method continuous
        if `_ct_n_clnumber' {
            local k = strtrim(`"`_ct_clnumber'"')
            capture confirm integer number `k'
            if _rc {
                display as error "option clnumber() incorrectly specified"
                exit 198
            }
            if `k' < 2 | `k' > 20 | ("`method'" == "stdev" & `k' > 9) {
                display as error "clnumber() must be from 2 to " cond("`method'" == "stdev", "9 with clmethod(stdev)", "20")
                exit 198
            }
        }
        if "`method'" == "custom" & !`_ct_n_clbreaks' {
            display as error "clmethod(custom) needs clbreaks()"
            exit 198
        }
        if "`method'" != "custom" & `_ct_n_clbreaks' {
            display as error "clbreaks() needs clmethod(custom)"
            exit 198
        }
    }
    // The points.
    local pts ""
    local pmcolor ""
    local pmsize ""
    local pmsymbol ""
    if `_ct_n_points' {
        local 0 : copy local _ct_points
        syntax varlist(min=2 max=2 numeric) [, size(varname numeric) color(varname) label(varname) mcolor(string) msize(string) msymbol(string)]
        foreach o in size color label {
            if "``o''" == "" local `o' .
        }
        local pts `varlist' `size' `color' `label'
        local pmcolor : copy local mcolor
        local pmsize : copy local msize
        local pmsymbol : copy local msymbol
    }
    _dash_extra_rows `touse' `idv'
    // The classes' bounds, as grmap cuts them: the lowest value, the
    // breaks and the highest.
    tempname B
    local bname ""
    if inlist("`method'", "quantile", "eqint", "stdev", "boxplot", "custom") {
        quietly summarize `vv' if `touse', detail
        if r(N) == 0 {
            display as error "no observations"
            exit 2000
        }
        tempname mn mx mean sd p25 p50 p75
        foreach s in mean sd p25 p50 p75 {
            scalar ``s'' = r(`s')
        }
        scalar `mn' = r(min)
        scalar `mx' = r(max)
        matrix `B' = (`mn')
        if "`method'" == "quantile" {
            _pctile `vv' if `touse', nquantiles(`k')
            forvalues j = 1/`=`k' - 1' {
                matrix `B' = `B', r(r`j')
            }
        }
        else if "`method'" == "eqint" {
            forvalues j = 1/`=`k' - 1' {
                matrix `B' = `B', `mn' + `j' * (`mx' - `mn') / `k'
            }
        }
        else if "`method'" == "stdev" {
            // The breaks stand a share of the standard deviation apart,
            // about the mean: 1.2 for three classes, 1 for four, 0.8 for
            // five to seven, 0.6 for eight and nine.
            local w : word `k' of 1 1 1.2 1 .8 .8 .8 .6 .6
            forvalues j = 1/`=`k' - 1' {
                tempname bj
                scalar `bj' = `mean' + (`j' - `k' / 2) * `w' * `sd'
                if `bj' < `mn' | `bj' > `mx' {
                    display as error "clmethod(stdev): a break of `k' classes falls outside the values; ask for fewer with clnumber()"
                    exit 198
                }
                matrix `B' = `B', `bj'
            }
        }
        else if "`method'" == "boxplot" {
            matrix `B' = `B', max(`mn', `p25' - 1.5 * (`p75' - `p25')), `p25', `p50', `p75', min(`mx', `p75' + 1.5 * (`p75' - `p25'))
        }
        if "`method'" == "custom" {
            numlist `"`_ct_clbreaks'"', ascending min(2)
            matrix drop `B'
            foreach b in `r(numlist)' {
                matrix `B' = nullmat(`B'), `b'
            }
        }
        else matrix `B' = `B', `mx'
        local bname `B'
    }
    // The shape dataset, read in a frame of its own.
    tempname sf
    local msf ""
    capture noisily {
        if `hasshp' {
            frame create `sf'
            frame `sf': use _ID _X _Y using `"`usingf'"'
            frame `sf': confirm numeric variable _ID _X _Y
            frame `sf': quietly summarize _X
            local bad = r(N) > 0 & (r(min) < -180 | r(max) > 180)
            frame `sf': quietly summarize _Y
            if `bad' | (r(N) > 0 & (r(min) < -90 | r(max) > 90)) {
                display as error "dash map: the shape dataset's coordinates are not a longitude and a latitude in degrees; dash grmap draws such a dataset"
                exit 198
            }
            local msf `sf'
        }
        mata: _dash_map_build("`msf'", "`idv'", "`vv'", "`labv'", "`touse'", "`method'", "`bname'", `k', "`pts'")
    }
    local rc = _rc
    capture frame drop `sf'
    if `rc' exit `rc'
    if "`_mp_rc'" != "" {
        mata: _dash_say("err", "", st_local("_mp_msg"), "")
        exit `_mp_rc'
    }
    if `_mp_lost' > 0 & `hasshp' {
        display as text "(note: `_mp_lost' " cond(`_mp_lost' == 1, "row's", "rows'") " `idv' is no area of the shape dataset: not drawn)"
    }
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("rest"))
    _dash_extra_by `touse' `=("`method'" == "continuous")' `rest_sc'
    mata: _xp = ("method", "`method'", "wexp", "_n", "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'", "shape", _dash_extra_num(`_ex_shape'), "map_fcolor", st_local("_ct_fcolor"), "map_ocolor", st_local("_ct_ocolor"), "map_osize", st_local("_ct_osize"), "map_ndfcolor", st_local("_ct_ndfcolor"), "map_mcolor", st_local("pmcolor"), "map_msize", st_local("pmsize"), "map_msymbol", st_local("pmsymbol"), "tiles", st_local("tiles"), "scalebar", (`_ct_n_scalebar' ? "1" : ""), "n_areas", "`_mp_na'", "n_points", "`_mp_np'", "n_vertices", "`_mp_nv'")
    foreach c of local _ex_colour_names {
        mata: _xp = _xp, "`c'", st_local("_ct_`c'")
    }
    mata: _dash_extra_plot("map", "", "", _xp, "`_ex_byvars'")
    mata: mata drop _xp
    mata: _dash_extra_table("map")
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    return scalar N_areas = `_mp_na'
    return scalar N_points = `_mp_np'
    return scalar N_classes = `_mp_nc'
end

// ================================================================
// _dash_extra_k_network  -- dash network, a diagram of nodes and links
// ================================================================
// Four input forms (D140):
//   dash network from to [if] [in]
//       the links are the rows of the data in memory
//   dash network from to [if] [in] using links.dta
//       the links are the rows of a dataset on disk
//   dash network [if] [in], edges(source, from(var) to(var))
//       the links are the rows of a frame, or of a dataset's file
//   dash network varlist [if] [in], adjacency
//       a square table: row i and variable i are node i, a cell that is
//       not zero a link weighted by its value
// if and in are read on the link rows, wherever they are.  A link with a
// missing end is left out.
// Own options: nodes(source, id(var)) a table of the nodes, a frame or a
// dataset's file (an end that is no row of it is a node with no
// attributes; a row with no link is drawn); nsize(var) ncolor(var)
// nlabel(var) variables of it (under adjacency of the data in memory);
// ewidth(var) ecolor(var) elabel(var) eweight(var) variables of the
// links (not under adjacency: a cell's value is its link's weight);
// directed; curved[(#)]; layout(circular|force|grid|random, or one of
// networkx's: spectral shell spiral planar kamadakawai, or
// xy(xvar yvar) of the node table); seed(#); iterations(#); the
// colour-key options, read when ncolor() is a number.
// The node and link tables are filed beside the graph
// (_dash_net_build); no variable of the data in memory is exported.
// r(N_nodes), r(N_edges), r(layout).
// ================================================================
program _dash_extra_k_network, rclass
    version 19
    args text_sc opts_sc plot_sc vars_sc touse word using_sc if_sc in_sc
    mata: st_local("0", st_strscalar(st_local("text_sc")))
    mata: st_local("usingf", st_strscalar(st_local("using_sc")))
    _dash_extra_colour
    mata: _dash_cmd_take(st_strscalar(st_local("opts_sc")), "nodes:nodes edges:edges adjacency:adjacency! directed:directed! curved:curved layout:layout seed:seed iterations:iterations nsize:nsize ncolor:ncolor nlabel:nlabel ewidth:ewidth ecolor:ecolor elabel:elabel eweight:eweight " + st_local("_ex_colour_decl"))
    // curved with no number: the bare word, taken here.
    local curved ""
    if `_ct_n_curved' local curved = strtrim(`"`_ct_curved'"')
    mata: st_local("_nk_bare", strofreal(ustrregexm(" " + st_local("_ct_rest") + " ", "[ ]curved[ ]")))
    if `_nk_bare' {
        mata: st_local("_ct_rest", strtrim(ustrregexrf(" " + st_local("_ct_rest") + " ", "[ ]curved[ ]", " ")))
        if "`curved'" == "" local curved 0.2
    }
    if "`curved'" != "" {
        capture confirm number `curved'
        if _rc {
            display as error "option curved() incorrectly specified"
            exit 198
        }
        if !(`curved' >= -1 & `curved' <= 1) {
            display as error "curved() must be between -1 and 1"
            exit 198
        }
    }
    foreach o in seed iterations {
        local `o' ""
        if `_ct_n_`o'' {
            local `o' = strtrim(`"`_ct_`o''"')
            capture confirm integer number ``o''
            if _rc {
                display as error "option `o'() incorrectly specified"
                exit 198
            }
            if ``o'' < 0 | ("`o'" == "iterations" & ``o'' < 1) {
                display as error "option `o'() incorrectly specified"
                exit 198
            }
        }
    }
    // layout(): a word, or xy(xvar yvar).
    local layout force
    local lxy ""
    if `_ct_n_layout' {
        local layout = strtrim(`"`_ct_layout'"')
        if ustrregexm(`"`layout'"', "^xy\((.*)\)$") {
            local lxy = ustrregexs(1)
            local layout xy
            if `: word count `lxy'' != 2 {
                display as error "layout(xy()) takes two variables: the nodes' x and y"
                exit 198
            }
        }
        else if !inlist(`"`layout'"', "circular", "force", "grid", "random", "spectral", "shell", "spiral", "planar", "kamadakawai") {
            display as error "option layout() incorrectly specified"
            exit 198
        }
    }
    if inlist("`layout'", "spectral", "shell", "spiral", "planar", "kamadakawai") {
        _dash_extra_needs networkx "layout(`layout')"
        if "`layout'" == "kamadakawai" {
            python: import sys, os; _dash_xn_sp = list(sys.path); sys.path[:] = [p for p in sys.path if p not in ("", os.getcwd())]
            capture python: import scipy
            local _nk_rc = _rc
            python: import sys; sys.path[:] = _dash_xn_sp
            if `_nk_rc' {
                display as error "dash: layout(kamadakawai) needs the Python package scipy as well as networkx; dash does not install scipy"
                exit 198
            }
        }
    }
    // Which form.
    local form 1
    if `_ct_n_adjacency' local form 4
    else if `_ct_n_edges' local form 2
    else if `: length local usingf' local form 3
    if `_ct_n_adjacency' & (`_ct_n_edges' | `: length local usingf') {
        display as error "adjacency may not be combined with " cond(`_ct_n_edges', "edges()", "using")
        exit 198
    }
    if `_ct_n_edges' & `: length local usingf' {
        display as error "edges() may not be combined with using"
        exit 198
    }
    if `form' == 4 {
        foreach o in ewidth ecolor elabel eweight {
            if `_ct_n_`o'' {
                display as error "`o'() may not be combined with adjacency: a cell's value is its link's weight"
                exit 198
            }
        }
        if `_ct_n_nodes' {
            display as error "nodes() may not be combined with adjacency: the nodes are the rows of the data in memory"
            exit 198
        }
    }
    else if !`_ct_n_nodes' {
        foreach o in nsize ncolor nlabel {
            if `_ct_n_`o'' {
                display as error "`o'() needs nodes(), the table its variable is in"
                exit 198
            }
        }
        if "`lxy'" != "" {
            display as error "layout(xy()) needs nodes(), the table its variables are in"
            exit 198
        }
    }
    local cur = c(frame)
    tempname lf nf
    local nt_lf ""
    local nt_nf ""
    local fromv ""
    local tov ""
    local idv ""
    local adj ""
    local lmem 0
    capture noisily {
        if `form' == 4 {
            syntax varlist(min=2 numeric)
            local adj `varlist'
            if `: word count `: list uniq adj'' != `: word count `adj'' {
                display as error "adjacency: a variable is named twice"
                exit 198
            }
            _dash_extra_rows `touse'
        }
        else if `form' == 1 {
            syntax varlist(min=2 max=2)
            gettoken fromv tov : varlist
            local tov = strtrim("`tov'")
            _dash_extra_rows `touse'
            // The link rows, in a frame of their own: the ends and the
            // links' attributes, read below as every form's are.
            local evars ""
            foreach o in ewidth ecolor elabel eweight {
                if `_ct_n_`o'' {
                    unab one : `_ct_`o'', max(1)
                    local _ct_`o' `one'
                    local evars `evars' `one'
                }
            }
            local put `fromv' `tov' `evars'
            local put : list uniq put
            frame put `put' if `touse', into(`lf')
            local nt_lf `lf'
            local lmem 1
        }
        else {
            if `form' == 3 {
                syntax namelist(min=2 max=2)
                gettoken fromv tov : namelist
                local tov = strtrim("`tov'")
                _dash_extra_source `lf' `if_sc' `in_sc' "`macval(usingf)'"
            }
            else {
                if `: length local 0' {
                    display as error "edges() names the links' ends: no variable is typed before the comma"
                    exit 198
                }
                gettoken esrc erest : _ct_edges, parse(",") quotes
                local 0 `"`macval(erest)'"'
                capture syntax , FROM(name) TO(name)
                if _rc {
                    display as error "option edges() incorrectly specified: edges(source, from(var) to(var))"
                    exit 198
                }
                local fromv `from'
                local tov `to'
                _dash_extra_source `lf' `if_sc' `in_sc' `macval(esrc)'
            }
            local nt_lf `lf'
            frame `lf' {
                confirm variable `fromv' `tov', exact
                foreach o in ewidth ecolor elabel eweight {
                    if `_ct_n_`o'' {
                        unab one : `_ct_`o'', max(1)
                        local _ct_`o' `one'
                    }
                }
            }
        }
        // The links' attributes, a number for a width and a weight.
        local ev ""
        foreach o in ewidth ecolor elabel eweight {
            local one .
            if `form' != 4 {
                if `_ct_n_`o'' local one `_ct_`o''
                if "`one'" != "." & inlist("`o'", "ewidth", "eweight") frame `lf': confirm numeric variable `one'
            }
            local ev `ev' `one'
        }
        // The node table.
        if `_ct_n_nodes' {
            gettoken nsrc nrest : _ct_nodes, parse(",") quotes
            local 0 `"`macval(nrest)'"'
            capture syntax , ID(name)
            if _rc {
                display as error "option nodes() incorrectly specified: nodes(source, id(var))"
                exit 198
            }
            local idv `id'
            _dash_extra_source `nf' . . `macval(nsrc)'
            local nt_nf `nf'
            frame `nf': confirm variable `idv', exact
        }
        // The nodes' attributes: variables of the node table, under
        // adjacency of the data in memory.
        local nv ""
        local where = cond(`form' == 4, "`cur'", "`nt_nf'")
        gettoken lx ly : lxy
        local ly = strtrim("`ly'")
        local _ct_n_lx = "`lx'" != ""
        local _ct_n_ly = "`ly'" != ""
        local _ct_lx `lx'
        local _ct_ly `ly'
        foreach o in nsize ncolor nlabel lx ly {
            local one .
            if `_ct_n_`o'' {
                frame `where' {
                    unab one : `_ct_`o'', max(1)
                    if inlist("`o'", "nsize", "lx", "ly") confirm numeric variable `one'
                }
            }
            local nv `nv' `one'
        }
        mata: _dash_net_build("`nt_lf'", "`fromv'", "`tov'", "`ev'", `lmem', "`nt_nf'", "`idv'", "`nv'", "`adj'", "`touse'", `_ct_n_directed')
    }
    local rc = _rc
    quietly frame change `cur'
    capture frame drop `lf'
    capture frame drop `nf'
    if `rc' exit `rc'
    if "`_nt_rc'" != "" {
        mata: _dash_say("err", "", st_local("_nt_msg"), "")
        exit `_nt_rc'
    }
    if `_nt_ne' == 0 {
        display as error "no observations"
        exit 2000
    }
    // by(): of the rows in memory, so of a network read from them.  The
    // page tells a link's (an adjacency node's) row by its observation
    // number, a column made at export ("wexp": _n).
    tempname rest_sc
    mata: st_strscalar(st_local("rest_sc"), st_local("_ct_rest"))
    local _ex_byvars ""
    local _ex_bytotal ""
    local obsexp ""
    if inlist(`form', 1, 4) {
        _dash_extra_by `touse' 0 `rest_sc'
        local obsexp _n
    }
    else {
        mata: _dash_cmd_take(st_strscalar(st_local("rest_sc")), "by:by")
        if `_ct_n_by' {
            display as error "option by() not allowed with using or edges(): its variables are the data's in memory"
            exit 198
        }
    }
    mata: _xp = ("layout", "`layout'", "seed", "`seed'", "iterations", "`iterations'", "curved", "`curved'", "directed", "`_ct_n_directed'", "form", "`form'", "n_nodes", "`_nt_nn'", "n_links", "`_nt_ne'", "wexp", "`obsexp'", "byvars", "`_ex_byvars'", "bytotal", "`_ex_bytotal'")
    foreach c of local _ex_colour_names {
        mata: _xp = _xp, "`c'", st_local("_ct_`c'")
    }
    mata: _dash_extra_plot("network", "", "", _xp, "`_ex_byvars'")
    mata: mata drop _xp
    mata: _dash_extra_table("network")
    mata: st_strscalar(st_local("plot_sc"), st_local("_ex_plot"))
    mata: st_strscalar(st_local("vars_sc"), st_local("_ex_vars"))
    mata: st_strscalar(st_local("opts_sc"), st_strscalar(st_local("rest_sc")))
    return scalar N_nodes = `_nt_nn'
    return scalar N_edges = `_nt_ne'
    return local layout "`layout'"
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
    local _needed _dash_map_build _dash_map_kmeans _dash_map_fmt _dash_net_build _dash_extra_table _dash_extra_far _dash_extra_known _dash_extra_type _dash_extra_num _dash_extra_plot _dash_extra_hexcount _dash_extra_levels _dash_extra_axis_text _dash_kernel_full _dash_graph_overlay _dash_graph_parens _dash_cmd_take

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
