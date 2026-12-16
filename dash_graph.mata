*! dash_graph.mata  v0.11.0
*! Mata utilities for dash's graph families (graph bar, graph hbar and
*! graph dot; WP-52, PD-52.2).  The twoway commands' library is
*! dash_parse.mata.
*!
*! dash.ado loads this file beside dash_parse.mata, and
*! _dash_require_graph_mata (_dash_graph.ado) checks it at the entry to
*! every family command and repairs it.  dash's own repair drops every
*! _dash_*() function, so every function defined here begins _dash_.
*!
*! Public API: the functions _dash_graph.ado calls, which are the list
*! _dash_require_graph_mata checks (`_needed' in _dash_graph.ado).
*!
*!   _dash_family_opts(key)
*!       a graph family's measured option table, one row per option:
*!       (name, min, takes value, drawn 0/1, route).
*!   _dash_family_overlay(key)
*!       Stata's refusal of a family graph joined to another plot with
*!       ||: (line when || follows the comma, line when no comma comes
*!       before it, return code).
*!   _dash_graph_overlay(text, key)
*!       finds a || outside quotes and parentheses in a family command
*!       and sets the caller's _go_msg and _go_rc (both empty for none).
*!   _dash_graph_parens(text)
*!       Stata's refusal of unbalanced parentheses before the comma.
*!   _dash_gbar_options(opts, key), _dash_gbar_yvars(text, nover),
*!   _dash_gbar_over(text, k), _dash_gbar_plot(key), _dash_gbar_subs(text, fam),
*!   _dash_gbar_amount(text, name), _dash_gbar_levelopts(sub, k, isy),
*!   _dash_gbar_values()
*!       graph bar's, graph hbar's and graph dot's grammar: the options
*!       sorted by the family's table, the (stat) yvars, one over(), and
*!       the plot.
mata:
// _dash_gm_options() -- a matrix's own options (WP-53 MO-1) out of the
// caller's _gb_nval, _gb_vname<k> and _gb_vtext<k>, as the members that
// follow "vars" and "half" in the matrix's JSON member gm (local
// _gm_more, each led by a comma):
//   "jitter", "seed", "iscale", "bms"   the texts typed (the last typed)
//   "diag"   diagonal()'s strings, in order
//   "dopt"   diagonal()'s and diagopts()'s text-box suboptions,
//            [[name, value | true], ...] (table gmatrix.diag)
//   "maxes"  every maxes()'s axis options, [[name, value], ...] (table
//            gmatrix.maxes)
//   "ax"     the axis options typed bare, [[name, value], ...]
// Stata's refusals (_dash_gbar_fail), measured 09dec2026: an unknown
// suboption is "option <word> not allowed", iscale() typed twice
// "option iscale() not allowed", and a negative iscale() the line
// width's range.
void _dash_gm_options()
{
    string scalar    nm, tx, q, a, b, sj, out, diag, dopt, mx, ax
    string rowvector w, one
    real scalar      i, j, n, cp, nis, v

    _dash_gbar_fail(0, "")
    q = char(34)
    st_local("_gm_more", "")
    n = strtoreal(st_local("_gb_nval"))
    out = diag = dopt = mx = ax = ""
    nis = 0
    one = ("", "", "", "")
    for (i = 1; i <= n; i++) {
        nm = st_local("_gb_vname" + strofreal(i))
        tx = st_local("_gb_vtext" + strofreal(i))
        if (nm == "jitter") one[1] = tx
        else if (nm == "jitterseed") one[2] = tx
        else if (nm == "iscale") {
            if (++nis > 1) {
                _dash_gbar_fail(198, "option iscale() not allowed")
                return
            }
            a = strtrim(tx)
            v = strtoreal(substr(a, 1, 1) == "*" ? substr(a, 2, .) : a)
            if (v < 0) {
                _dash_gbar_fail(198, "gm_linewidth must be between 0.000 and  1.0e+04")
                return
            }
            one[3] = a
        }
        else if (nm == "bmsymbol" | nm == "bsymbol") one[4] = tx
        else if (nm == "diagonal" | nm == "diagopts") {
            a = ""
            b = tx
            if (nm == "diagonal") {
                _dash_comma_pos(tx, "_gb_cp")
                cp = strtoreal(st_local("_gb_cp"))
                a = strtrim(cp ? substr(tx, 1, cp - 1) : tx)
                b = cp ? substr(tx, cp + 1, .) : ""
                w = _dash_gbar_words(a)
                diag = ""
                for (j = 1; j <= cols(w); j++) diag = diag + (j > 1 ? "," : "") + q + _dash_json_escape(_dash_gbar_unquote(w[j])) + q
                diag = "[" + diag + "]"
            }
            sj = _dash_gbar_subs(b, "gmatrix.diag")
            if (st_local("_gb_rc") != "0") return
            if (strlen(sj) > 2) dopt = dopt + (dopt == "" ? "" : ",") + substr(sj, 2, strlen(sj) - 2)
        }
        else if (nm == "maxes") {
            sj = _dash_gbar_subs(tx, "gmatrix.maxes")
            if (st_local("_gb_rc") != "0") return
            if (strlen(sj) > 2) mx = mx + (mx == "" ? "" : ",") + substr(sj, 2, strlen(sj) - 2)
        }
        else if (anyof(("ylabel", "ytick", "ymtick", "ymlabel", "tlabel", "ttick", "tmlabel", "tmtick", "ttitle", "tline", "tscale", "yscale", "xscale", "xtick", "xmtick", "xlabel", "xmlabel", "yvarlabel", "yvarformat", "xvarformat"), nm)) {
            ax = ax + (ax == "" ? "" : ",") + "[" + q + nm + q + "," + q + _dash_json_escape(strtrim(tx)) + q + "]"
        }
    }
    w = ("jitter", "seed", "iscale", "bms")
    for (j = 1; j <= 4; j++) {
        if (strtrim(one[j]) != "") out = out + "," + q + w[j] + q + ":" + q + _dash_json_escape(strtrim(one[j])) + q
    }
    if (diag != "") out = out + "," + q + "diag" + q + ":" + diag
    if (dopt != "") out = out + "," + q + "dopt" + q + ":[" + dopt + "]"
    if (mx != "") out = out + "," + q + "maxes" + q + ":[" + mx + "]"
    if (ax != "") out = out + "," + q + "ax" + q + ":[" + ax + "]"
    st_local("_gm_more", out)
}

// _dash_gmatrix_subopts(key) -- the suboptions of a matrix's diagonal()
// and diagopts() (key gmatrix.diag, a text box's) and of its maxes()
// (key gmatrix.maxes), the rows of _dash_family_opts(key) (WP-53 MO-1).
string matrix _dash_gmatrix_subopts(string scalar key)
{
    string matrix t

    t = J(0, 5, "")
    if (key == "gmatrix.diag") {
        // BEGIN table family_options.gmatrix.diag (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("alignment", "a", "required", "1", "na" \
                 "angle", "angle", "required", "1", "na" \
                 "bcolor", "bc", "required", "1", "na" \
                 "bexpand", "bex", "never", "1", "none" \
                 "bfcolor", "bfc", "required", "1", "na" \
                 "blalign", "bla", "required", "1", "na")
        t = t \ ("blpattern", "blp", "required", "1", "na" \
                 "blwidth", "blw", "required", "1", "na" \
                 "bmargin", "bm", "required", "1", "na" \
                 "box", "box", "never", "1", "none" \
                 "color", "c", "required", "1", "na" \
                 "fcolor", "fc", "required", "1", "na")
        t = t \ ("height", "height", "required", "1", "na" \
                 "justification", "j", "required", "1", "na" \
                 "lalign", "la", "required", "1", "na" \
                 "lcolor", "lc", "required", "1", "na" \
                 "linegap", "linegap", "required", "1", "na" \
                 "lpattern", "lp", "required", "1", "na")
        t = t \ ("lstyle", "lst", "required", "1", "na" \
                 "lwidth", "lw", "required", "1", "na" \
                 "margin", "m", "required", "1", "na" \
                 "nobox", "nob", "never", "1", "none" \
                 "orientation", "orient", "required", "1", "na" \
                 "placement", "place", "required", "1", "na")
        t = t \ ("size", "s", "required", "1", "na" \
                 "tstyle", "tsty", "required", "1", "na" \
                 "width", "width", "required", "1", "na")
        // END table family_options.gmatrix.diag
    }
    else {
        // BEGIN table family_options.gmatrix.maxes (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("ylabel", "yl", "required", "1", "na" \
                 "xlabel", "xl", "required", "1", "na" \
                 "ytick", "ytic", "required", "1", "na" \
                 "xtick", "xtic", "required", "1", "na" \
                 "ymlabel", "yml", "required", "1", "na" \
                 "xmlabel", "xml", "required", "1", "na")
        t = t \ ("ymtick", "ymt", "required", "1", "na" \
                 "xmtick", "xmt", "required", "1", "na" \
                 "yscale", "ysc", "required", "1", "na" \
                 "xscale", "xsc", "required", "1", "na")
        // END table family_options.gmatrix.maxes
    }
    return(t)
}

// _dash_gmatrix_opts() -- graph matrix's table of options, the rows of
// _dash_family_opts("gmatrix") (WP-53 MG-1): a function of its own, since
// one Mata function holds only so many string literals.
string matrix _dash_gmatrix_opts()
{
    string matrix t

    t = J(0, 5, "")
    // BEGIN table family_options.gmatrix (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
    t = t \ ("half", "half", "never", "1", "flag" \
             "nohalf", "nohalf", "never", "1", "flag" \
             "msymbol", "m", "required", "1", "graph" \
             "mcolor", "mc", "required", "1", "graph" \
             "msize", "msi", "required", "1", "graph" \
             "msangle", "msa", "required", "1", "graph")
    t = t \ ("mfcolor", "mfc", "required", "1", "graph" \
             "mlcolor", "mlc", "required", "1", "graph" \
             "mlwidth", "mlw", "required", "1", "graph" \
             "mlstyle", "mls", "required", "1", "graph" \
             "mstyle", "mst", "required", "1", "graph" \
             "pstyle", "psty", "required", "1", "graph")
    t = t \ ("color", "col", "required", "1", "graph" \
             "mlabel", "ml", "required", "1", "graph" \
             "mlabcolor", "mlabc", "required", "1", "graph" \
             "mlabvposition", "mlabv", "required", "1", "graph" \
             "mlabgap", "mlabg", "required", "1", "graph" \
             "mlabangle", "mlabang", "required", "1", "graph")
    t = t \ ("mlabformat", "mlabf", "required", "1", "graph" \
             "mlabtextstyle", "mlabt", "required", "1", "graph" \
             "mlabstyle", "mlabsty", "required", "1", "graph" \
             "mlabprefix", "mlabpre", "required", "1", "graph" \
             "mlabsuffix", "mlabsuff", "required", "1", "graph" \
             "mlabalignment", "mlabalign", "required", "1", "graph")
    t = t \ ("mlabjustification", "mlabjust", "required", "1", "graph" \
             "title", "ti", "required", "1", "graph" \
             "subtitle", "sub", "required", "1", "graph" \
             "note", "note", "required", "1", "graph" \
             "caption", "cap", "required", "1", "graph" \
             "xsize", "xsiz", "required", "1", "graph")
    t = t \ ("ysize", "ysiz", "required", "1", "graph" \
             "fxsize", "fxsiz", "required", "1", "graph" \
             "fysize", "fysiz", "required", "1", "graph" \
             "graphregion", "graphr", "required", "1", "graph" \
             "plotregion", "plotr", "required", "1", "graph" \
             "name", "name", "required", "1", "graph")
    t = t \ ("scheme", "sch", "required", "1", "graph" \
             "saving", "sav", "required", "1", "graph" \
             "nodraw", "nodraw", "never", "1", "graph" \
             "t1title", "t1title", "required", "1", "graph" \
             "t2title", "t2title", "required", "1", "graph" \
             "b1title", "b1title", "required", "1", "graph")
    t = t \ ("b2title", "b2title", "required", "1", "graph" \
             "l1title", "l1title", "required", "1", "graph" \
             "l2title", "l2title", "required", "1", "graph" \
             "r1title", "r1title", "required", "1", "graph" \
             "r2title", "r2title", "required", "1", "graph" \
             "hover", "hov", "required", "1", "graph")
    t = t \ ("table", "table", "optional", "1", "graph" \
             "table2", "table2", "required", "1", "graph" \
             "link", "link", "required", "1", "graph" \
             "filter", "filt", "required", "1", "graph" \
             "malpha", "mal", "required", "1", "graph" \
             "jitter", "jitter", "required", "1", "value")
    t = t \ ("jitterseed", "jitterseed", "required", "1", "value" \
             "diagonal", "diag", "required", "1", "value" \
             "diagopts", "diagopt", "required", "1", "value" \
             "maxes", "max", "required", "1", "value" \
             "iscale", "iscale", "required", "1", "value" \
             "scale", "scale", "required", "1", "graph")
    t = t \ ("by", "by", "required", "1", "graph" \
             "ylabel", "yl", "required", "1", "value" \
             "ytick", "ytic", "required", "1", "value" \
             "ymtick", "ymt", "required", "1", "value" \
             "ymlabel", "yml", "required", "1", "value" \
             "tlabel", "tl", "required", "1", "value")
    t = t \ ("ttick", "ttic", "required", "1", "value" \
             "tmlabel", "tml", "required", "1", "value" \
             "tmtick", "tmt", "required", "1", "value" \
             "ttitle", "tt", "required", "1", "value" \
             "tline", "tli", "required", "1", "value" \
             "tscale", "tsc", "required", "1", "value")
    t = t \ ("yscale", "ysc", "required", "1", "value" \
             "xscale", "xsc", "required", "1", "value" \
             "xtick", "xtic", "required", "1", "value" \
             "xmtick", "xmt", "required", "1", "value" \
             "yvarlabel", "yvarl", "required", "1", "value" \
             "bmsymbol", "bms", "required", "1", "value")
    t = t \ ("bsymbol", "bs", "required", "1", "value" \
             "symbol", "s", "required", "1", "value" \
             "msymangle", "msyman", "required", "1", "value" \
             "mlabels", "mlabels", "required", "1", "value" \
             "p1", "p1", "required", "1", "value" \
             "p2", "p2", "required", "1", "none")
    t = t \ ("p3", "p3", "required", "1", "none" \
             "p4", "p4", "required", "1", "none" \
             "p5", "p5", "required", "1", "none" \
             "p6", "p6", "required", "1", "none" \
             "p7", "p7", "required", "1", "none" \
             "p8", "p8", "required", "1", "none")
    t = t \ ("p9", "p9", "required", "1", "none" \
             "p10", "p10", "required", "1", "none" \
             "p11", "p11", "required", "1", "none" \
             "p12", "p12", "required", "1", "none" \
             "p13", "p13", "required", "1", "none" \
             "p14", "p14", "required", "1", "none")
    t = t \ ("p15", "p15", "required", "1", "none" \
             "p16", "p16", "required", "1", "none" \
             "p17", "p17", "required", "1", "none" \
             "p18", "p18", "required", "1", "none" \
             "p19", "p19", "required", "1", "none" \
             "p20", "p20", "required", "1", "none")
    t = t \ ("mlabposition", "mlabp", "required", "1", "none" \
             "mlabsize", "mlabs", "required", "1", "none" \
             "mlalign", "mlal", "required", "1", "none" \
             "mangle", "mang", "required", "1", "none" \
             "draw", "draw", "never", "1", "none" \
             "sort", "sort", "optional", "1", "none")
    t = t \ ("nosort", "nosort", "never", "1", "none" \
             "xlabel", "xl", "required", "1", "value" \
             "xmlabel", "xml", "required", "1", "value" \
             "legend", "leg", "required", "1", "none" \
             "recast", "recast", "required", "1", "none" \
             "afcolor", "afc", "required", "1", "none")
    t = t \ ("afintensity", "afi", "required", "1", "none" \
             "alalign", "al", "required", "1", "none" \
             "astyle", "ast", "required", "1", "none" \
             "barbsize", "barbs", "required", "1", "none" \
             "bcolor", "bc", "required", "1", "none" \
             "bfcolor", "bfc", "required", "1", "none")
    t = t \ ("bfintensity", "bfi", "required", "1", "none" \
             "blalign", "bl", "required", "1", "none" \
             "blpattern", "bl", "required", "1", "none" \
             "blwidth", "bl", "required", "1", "none" \
             "bmcolor", "bmc", "required", "1", "none" \
             "bmlalign", "bml", "required", "1", "none")
    t = t \ ("bmlcolor", "bml", "required", "1", "none" \
             "bmlpattern", "bml", "required", "1", "none" \
             "bmlwidth", "bml", "required", "1", "none" \
             "bmsize", "bmsi", "required", "1", "none" \
             "clalign", "cla", "required", "1", "none" \
             "clegend", "cleg", "required", "1", "none")
    t = t \ ("colorallowmultiple", "colorallowmultiple", "required", "1", "none" \
             "colorend", "colore", "required", "1", "none" \
             "colorfillonly", "colorfillonly", "required", "1", "none" \
             "colorformissing", "colorformiss", "required", "1", "none" \
             "colorkeysrange", "colorkeysran", "required", "1", "none" \
             "colorkeysreverse", "colorkeysrev", "required", "1", "none")
    t = t \ ("colorotherlabel", "colorotherlab", "required", "1", "none" \
             "colorrule", "colorr", "required", "1", "none" \
             "colorstart", "colorst", "required", "1", "none" \
             "copyscheme", "copysch", "required", "1", "none" \
             "dcolor", "d", "required", "1", "none" \
             "dfcolor", "dfc", "required", "1", "none")
    t = t \ ("dlcolor", "d", "required", "1", "none" \
             "dlpattern", "d", "required", "1", "none" \
             "dlstyle", "d", "required", "1", "none" \
             "dlwidth", "d", "required", "1", "none" \
             "dropbase", "dropb", "required", "1", "none" \
             "dsize", "d", "required", "1", "none")
    t = t \ ("dstyle", "d", "required", "1", "none" \
             "dsymbol", "d", "required", "1", "none" \
             "fcolor", "fc", "required", "1", "none" \
             "fintensity", "fi", "required", "1", "none" \
             "lalign", "la", "required", "1", "none" \
             "lcolor", "lc", "required", "1", "none")
    t = t \ ("lpattern", "lp", "required", "1", "none" \
             "lstyle", "ls", "required", "1", "none" \
             "lwidth", "lw", "required", "1", "none" \
             "nodropbase", "nodropb", "required", "1", "none" \
             "norefscheme", "norefsch", "required", "1", "none" \
             "numkeys", "numkey", "required", "1", "none")
    t = t \ ("omitallmiss", "omitallm", "required", "1", "none" \
             "omitanymiss", "omitanym", "required", "1", "none" \
             "omitdupmiss", "omitdup", "required", "1", "none" \
             "omitnothing", "omitn", "required", "1", "none" \
             "plegend", "pleg", "required", "1", "none" \
             "refscheme", "refsch", "required", "1", "none")
    t = t \ ("xvarlabel", "xvarl", "required", "1", "none" \
             "zvarformat", "zvarf", "required", "1", "none" \
             "zvarlabel", "zvarl", "required", "1", "none" \
             "acolor", "ac", "required", "1", "none" \
             "alcolor", "alc", "required", "1", "none" \
             "alwidth", "alw", "required", "1", "none")
    t = t \ ("alpattern", "alp", "required", "1", "none" \
             "blcolor", "blc", "required", "1", "none" \
             "colordiscrete", "colordis", "never", "1", "none" \
             "coloruseplegend", "colorusepleg", "never", "1", "none" \
             "colorcuts", "colorcut", "required", "1", "none" \
             "colorlevels", "colorlev", "required", "1", "none")
    t = t \ ("colorvarminmax", "colorvarminm", "never", "1", "none" \
             "cmissing", "cmiss", "required", "1", "none" \
             "cmissings", "cmissings", "required", "1", "none" \
             "recastas", "recasta", "required", "1", "none" \
             "type", "ty", "required", "1", "none" \
             "mlpattern", "mlp", "required", "1", "none")
    t = t \ ("alstyle", "al", "required", "1", "none" \
             "bstyle", "bst", "required", "1", "none" \
             "blstyle", "bl", "required", "1", "none" \
             "clstyle", "cls", "required", "1", "none" \
             "bmlinestyle", "bml", "required", "1", "none" \
             "dlalign", "dla", "required", "1", "none")
    t = t \ ("colorlist", "colorli", "required", "1", "none" \
             "clcolor", "clc", "required", "1", "none" \
             "clpattern", "clp", "required", "1", "none" \
             "clwidth", "clw", "required", "1", "none" \
             "xvarformat", "xvarf", "required", "1", "value" \
             "yvarformat", "yvarf", "required", "1", "value")
    t = t \ ("overview", "overview", "optional", "1", "graph" \
             "crosshair", "crosshair", "optional", "1", "graph" \
             "click", "click", "required", "1", "graph" \
             "polyselect", "polyselect", "never", "1", "graph")
    // END table family_options.gmatrix
    return(t)
}

// _dash_family_opts(key) -- a graph family's measured option table, one
// row per option Stata's command takes: (name, min, takes value, drawn
// 0/1, route).  takes value is never, required or optional; route says
// who reads the option: over, flag and noflag (a word and the word that
// takes it back), value (an option of the family with a value), graph
// (dash's graph-wide option of the same name), gaxis (a graph-wide
// option of the value axis) and none (Stata takes it and draws nothing
// different).  graph bar and graph hbar take the same options
// (test/fixtures/gbar_options_truth.json), and graph dot takes their
// names (gdot_options_truth.json), its own read under the key gdot;
// graph pie's are under gpie (pie_options_truth.json), graph box's and
// graph hbox's under gbox (box_options_truth.json).  A
// key with a point is an option's table of suboptions (gbar.blabel,
// gdot.marker): (name, shortest spelling, takes a value, drawn 0/1,
// "is" when Stata refuses the bare name as incorrectly specified).
string matrix _dash_family_opts(string scalar key)
{
    string matrix t

    t = J(0, 5, "")
    if (key == "gbar" | key == "ghbar") {
        // BEGIN table family_options.gbar (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("allcategories", "allc", "never", "1", "flag" \
                 "ascategory", "asc", "never", "1", "flag" \
                 "aspect", "aspect", "required", "1", "graph" \
                 "aspectratio", "aspect", "required", "1", "graph" \
                 "assecondcategory", "assecondc", "never", "1", "flag" \
                 "asyvars", "asy", "never", "1", "flag")
        t = t \ ("bar", "bar", "required", "1", "value" \
                 "bargap", "bargap", "required", "1", "value" \
                 "bgcolor", "bgc", "required", "1", "graph" \
                 "blabel", "blab", "required", "1", "value" \
                 "box", "box", "required", "1", "none" \
                 "by", "by", "required", "1", "graph")
        t = t \ ("caption", "capt", "required", "1", "graph" \
                 "cilevel", "cilevel", "required", "1", "value" \
                 "ciline", "ciline", "required", "1", "value" \
                 "clegend", "cleg", "required", "1", "graph" \
                 "copyscheme", "copysch", "never", "1", "none" \
                 "cw", "cw", "never", "1", "flag")
        t = t \ ("dots", "dot", "required", "1", "none" \
                 "draw", "draw", "never", "1", "none" \
                 "exclude0", "exclude", "never", "1", "flag" \
                 "extend", "ext", "never", "1", "none" \
                 "extendline", "ext", "never", "1", "none" \
                 "fill", "fill", "never", "1", "noflag")
        t = t \ ("fxsize", "fxsiz", "required", "1", "graph" \
                 "fysize", "fysiz", "required", "1", "graph" \
                 "graphregion", "graphr", "required", "1", "graph" \
                 "groupyvars", "groupyvars", "never", "1", "flag" \
                 "highextension", "highex", "required", "1", "none" \
                 "intensity", "inten", "required", "1", "value")
        t = t \ ("label", "lab", "never", "1", "noflag" \
                 "legend", "leg", "required", "1", "graph" \
                 "linegap", "lineg", "required", "1", "none" \
                 "lines", "line", "required", "1", "none" \
                 "linetype", "linet", "required", "1", "none" \
                 "lintensity", "linten", "required", "1", "value")
        t = t \ ("lowextension", "lowex", "required", "1", "none" \
                 "marker", "m", "required", "1", "none" \
                 "missing", "miss", "never", "1", "flag" \
                 "name", "name", "required", "1", "graph" \
                 "ndots", "ndot", "required", "1", "none" \
                 "noallcategories", "noallc", "never", "1", "noflag")
        t = t \ ("noascategory", "noasc", "never", "1", "noflag" \
                 "noassecondcategory", "noassecondc", "never", "1", "noflag" \
                 "noasyvars", "noasy", "never", "1", "noflag" \
                 "nocw", "nocw", "never", "1", "noflag" \
                 "nodraw", "nodraw", "never", "1", "graph" \
                 "noexclude0", "noexclude", "never", "1", "noflag")
        t = t \ ("noextend", "noext", "never", "1", "none" \
                 "noextendline", "noext", "never", "1", "none" \
                 "nofill", "nofill", "never", "1", "flag" \
                 "nogroupyvars", "nogroupyvars", "never", "1", "noflag" \
                 "nolabel", "nolab", "never", "1", "flag" \
                 "nomissing", "nomiss", "never", "1", "noflag")
        t = t \ ("nooutside", "noout", "never", "1", "none" \
                 "nopercentages", "noper", "never", "1", "noflag" \
                 "norefscheme", "norefsch", "never", "1", "none" \
                 "noshowyvars", "noshowyvar", "never", "1", "noflag" \
                 "nostack", "nostack", "never", "1", "noflag" \
                 "note", "note", "required", "1", "graph")
        t = t \ ("noxalternate", "noxalt", "never", "1", "noflag" \
                 "noyalternate", "noyalt", "never", "1", "noflag" \
                 "noyreverse", "noyrev", "never", "1", "noflag" \
                 "omitallmiss", "omitallm", "never", "1", "none" \
                 "omitanymiss", "omitanym", "never", "1", "none" \
                 "omitdupmiss", "omitdup", "never", "1", "none")
        t = t \ ("omitnothing", "omitn", "never", "1", "none" \
                 "outergap", "outergap", "required", "1", "value" \
                 "outside", "out", "never", "1", "none" \
                 "over", "o", "required", "1", "over" \
                 "pcycle", "pcyc", "required", "1", "graph" \
                 "percent", "per", "never", "1", "flag")
        t = t \ ("percentages", "per", "never", "1", "flag" \
                 "plegend", "pleg", "required", "1", "graph" \
                 "plotregion", "plotr", "required", "1", "graph" \
                 "rectangles", "rect", "required", "1", "none" \
                 "refscheme", "refsch", "never", "1", "none" \
                 "rwidth", "rwid", "required", "1", "none")
        t = t \ ("saving", "sav", "required", "1", "graph" \
                 "scale", "scale", "required", "1", "graph" \
                 "scheme", "sch", "required", "1", "graph" \
                 "showyvars", "showyvar", "never", "1", "flag" \
                 "stack", "stack", "never", "1", "flag" \
                 "subtitle", "sub", "required", "1", "graph")
        t = t \ ("table", "table", "optional", "1", "graph" \
                 "text", "text", "required", "1", "graph" \
                 "title", "ti", "required", "1", "graph" \
                 "ttext", "ttext", "required", "1", "graph" \
                 "usescheme", "usescheme", "required", "1", "none" \
                 "xalternate", "xalt", "never", "1", "flag")
        t = t \ ("xoverhangs", "xoverhang", "never", "1", "graph" \
                 "xsize", "xsiz", "required", "1", "graph" \
                 "yalternate", "yalt", "never", "1", "flag" \
                 "ylabel", "yl", "required", "1", "gaxis" \
                 "yline", "yli", "required", "1", "gaxis" \
                 "ymlabel", "yml", "required", "1", "gaxis")
        t = t \ ("ymtick", "ymt", "required", "1", "gaxis" \
                 "yoverhangs", "yoverhang", "never", "1", "graph" \
                 "yreverse", "yrev", "never", "1", "flag" \
                 "yscale", "ysc", "required", "1", "gaxis" \
                 "ysize", "ysiz", "required", "1", "graph" \
                 "ytick", "ytic", "required", "1", "gaxis")
        t = t \ ("ytitle", "yt", "required", "1", "gaxis" \
                 "yvaroptions", "yvar", "required", "1", "value" \
                 "overview", "overview", "optional", "1", "graph" \
                 "crosshair", "crosshair", "optional", "1", "graph" \
                 "click", "click", "required", "1", "graph" \
                 "polyselect", "polyselect", "never", "1", "graph")
        // END table family_options.gbar
    }
    else if (key == "gbar.bar") {
        // BEGIN table family_options.gbar.bar (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("bcolor", "bc", "required", "1", "is" \
                 "bfintensity", "bfi", "required", "1", "is" \
                 "blalign", "bla", "required", "1", "is" \
                 "blpattern", "blp", "required", "1", "is" \
                 "blwidth", "blw", "required", "1", "is" \
                 "color", "c", "required", "1", "is")
        t = t \ ("lalign", "la", "required", "1", "is" \
                 "lcolor", "lc", "required", "1", "is" \
                 "lpattern", "lp", "required", "1", "is" \
                 "lstyle", "ls", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is" \
                 "fcolor", "fc", "required", "1", "is")
        t = t \ ("fintensity", "fi", "required", "1", "is" \
                 "bstyle", "bstyle", "required", "1", "is" \
                 "blcolor", "blc", "required", "1", "is" \
                 "bfcolor", "bfc", "required", "1", "is" \
                 "blstyle", "blstyle", "required", "1", "is")
        // END table family_options.gbar.bar
    }
    else if (key == "gbar.blabel") {
        // BEGIN table family_options.gbar.blabel (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("angle", "angle", "required", "1", "na" \
                 "bcolor", "bc", "required", "1", "na" \
                 "blalign", "bla", "required", "1", "na" \
                 "blpattern", "blp", "required", "1", "na" \
                 "blwidth", "blw", "required", "1", "na" \
                 "box", "box", "never", "1", "none")
        t = t \ ("cilower", "cilower", "never", "1", "none" \
                 "ciupper", "ciupper", "never", "1", "none" \
                 "color", "c", "required", "1", "na" \
                 "format", "format", "required", "1", "na" \
                 "gap", "gap", "required", "1", "na" \
                 "lalign", "la", "required", "1", "na")
        t = t \ ("lcolor", "lc", "required", "1", "na" \
                 "linegap", "linegap", "required", "1", "na" \
                 "lpattern", "lp", "required", "1", "na" \
                 "lstyle", "lst", "required", "1", "na" \
                 "lwidth", "lw", "required", "1", "na" \
                 "margin", "m", "required", "1", "na")
        t = t \ ("position", "pos", "required", "1", "na" \
                 "prefix", "prefix", "required", "1", "na" \
                 "size", "s", "required", "1", "na" \
                 "suffix", "suffix", "required", "1", "na" \
                 "tstyle", "tsty", "required", "1", "na" \
                 "fcolor", "fc", "required", "1", "na")
        t = t \ ("placement", "place", "required", "1", "na" \
                 "justification", "j", "required", "1", "na" \
                 "alignment", "a", "required", "1", "na" \
                 "orientation", "orientation", "required", "1", "na" \
                 "width", "width", "required", "1", "na" \
                 "height", "height", "required", "1", "na")
        t = t \ ("bmargin", "bmargin", "required", "1", "na" \
                 "blcolor", "blcolor", "required", "1", "na" \
                 "bfcolor", "bfcolor", "required", "1", "na" \
                 "blstyle", "blstyle", "required", "1", "na" \
                 "bexpand", "b", "never", "1", "none" \
                 "nobox", "nobox", "never", "1", "none")
        t = t \ ("nobexpand", "nob", "never", "1", "none")
        // END table family_options.gbar.blabel
    }
    else if (key == "gbar.ciline") {
        // BEGIN table family_options.gbar.ciline (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("lalign", "la", "required", "1", "is" \
                 "lcolor", "lc", "required", "1", "is" \
                 "lpattern", "lp", "required", "1", "is" \
                 "lstyle", "lsty", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is")
        // END table family_options.gbar.ciline
    }
    else if (key == "gbar.axis") {
        // BEGIN table family_options.gbar.axis (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("alternate", "alt", "never", "1", "none" \
                 "axis", "ax", "required", "1", "na" \
                 "extend", "ex", "never", "1", "none" \
                 "fextend", "fex", "never", "1", "none" \
                 "fill", "fill", "never", "1", "none" \
                 "lcolor", "lc", "required", "1", "na")
        t = t \ ("line", "li", "never", "1", "none" \
                 "lpattern", "lp", "required", "1", "na" \
                 "lstyle", "lst", "required", "1", "na" \
                 "lwidth", "lw", "required", "1", "na" \
                 "noextend", "noex", "never", "1", "none" \
                 "nofill", "nofill", "never", "1", "none")
        t = t \ ("noline", "noli", "never", "1", "none" \
                 "off", "off", "never", "1", "none" \
                 "on", "on", "never", "1", "none" \
                 "outergap", "outerg", "required", "1", "na" \
                 "reverse", "rev", "never", "1", "none" \
                 "titlegap", "titleg", "required", "1", "na")
        t = t \ ("style", "sty", "required", "1", "na" \
                 "range", "r", "required", "1", "na")
        // END table family_options.gbar.axis
    }
    else if (key == "gbar.label") {
        // BEGIN table family_options.gbar.label (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("add", "add", "never", "1", "none" \
                 "alternate", "alt", "never", "1", "none" \
                 "angle", "ang", "required", "1", "is" \
                 "axis", "ax", "required", "1", "is" \
                 "format", "for", "required", "1", "is" \
                 "labcolor", "labc", "required", "1", "is")
        t = t \ ("labels", "labels", "never", "1", "none" \
                 "labgap", "labgap", "required", "1", "is" \
                 "labsize", "labs", "required", "1", "is" \
                 "labstyle", "labsty", "required", "1", "is" \
                 "nolabel", "nolab", "never", "1", "none" \
                 "nolabels", "nolab", "never", "1", "none")
        t = t \ ("ticks", "tick", "never", "1", "none" \
                 "tlcolor", "tl", "required", "1", "is" \
                 "tlength", "tl", "required", "1", "is" \
                 "tlstyle", "tlsty", "required", "1", "is" \
                 "tlwidth", "tl", "required", "1", "is" \
                 "tposition", "tp", "required", "1", "is")
        t = t \ ("tstyle", "tsty", "required", "1", "is" \
                 "noticks", "noticks", "never", "1", "none" \
                 "grid", "g", "never", "1", "none" \
                 "nogrid", "nog", "never", "1", "none" \
                 "valuelabel", "val", "never", "1", "none" \
                 "custom", "custom", "never", "1", "none")
        t = t \ ("glcolor", "glc", "required", "1", "is" \
                 "glwidth", "glw", "required", "1", "is" \
                 "glpattern", "glp", "required", "1", "is" \
                 "glstyle", "gls", "required", "1", "is" \
                 "gmin", "gmin", "never", "1", "none" \
                 "gmax", "gmax", "never", "1", "none")
        t = t \ ("gextend", "gex", "never", "1", "none" \
                 "nogmin", "nogmin", "never", "1", "none" \
                 "nogmax", "nogmax", "never", "1", "none" \
                 "nogextend", "nogex", "never", "1", "none" \
                 "norescale", "norescale", "never", "1", "none")
        // END table family_options.gbar.label
    }
    else if (key == "gdot") {
        // BEGIN table family_options.gdot (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("allcategories", "allc", "never", "1", "flag" \
                 "ascategory", "asc", "never", "1", "flag" \
                 "aspect", "aspect", "required", "1", "graph" \
                 "aspectratio", "aspect", "required", "1", "graph" \
                 "assecondcategory", "assecondc", "never", "1", "flag" \
                 "asyvars", "asy", "never", "1", "flag")
        t = t \ ("bar", "bar", "required", "1", "none" \
                 "bargap", "bargap", "required", "1", "value" \
                 "bgcolor", "bgc", "required", "1", "graph" \
                 "blabel", "blab", "required", "1", "value" \
                 "box", "box", "required", "1", "none" \
                 "by", "by", "required", "1", "graph")
        t = t \ ("caption", "capt", "required", "1", "graph" \
                 "cilevel", "cilevel", "required", "1", "value" \
                 "ciline", "ciline", "required", "1", "value" \
                 "clegend", "cleg", "required", "1", "graph" \
                 "copyscheme", "copysch", "never", "1", "none" \
                 "cw", "cw", "never", "1", "flag")
        t = t \ ("dots", "dot", "required", "1", "value" \
                 "draw", "draw", "never", "1", "none" \
                 "exclude0", "exclude", "never", "1", "flag" \
                 "extend", "ext", "never", "1", "noflag" \
                 "extendline", "ext", "never", "1", "noflag" \
                 "fill", "fill", "never", "1", "noflag")
        t = t \ ("fxsize", "fxsiz", "required", "1", "graph" \
                 "fysize", "fysiz", "required", "1", "graph" \
                 "graphregion", "graphr", "required", "1", "graph" \
                 "groupyvars", "groupyvars", "never", "1", "flag" \
                 "highextension", "highex", "required", "1", "value" \
                 "intensity", "inten", "required", "1", "none")
        t = t \ ("label", "lab", "never", "1", "noflag" \
                 "legend", "leg", "required", "1", "graph" \
                 "linegap", "lineg", "required", "1", "value" \
                 "lines", "line", "required", "1", "value" \
                 "linetype", "linet", "required", "1", "value" \
                 "lintensity", "linten", "required", "1", "none")
        t = t \ ("lowextension", "lowex", "required", "1", "value" \
                 "marker", "m", "required", "1", "value" \
                 "missing", "miss", "never", "1", "flag" \
                 "name", "name", "required", "1", "graph" \
                 "ndots", "ndot", "required", "1", "value" \
                 "noallcategories", "noallc", "never", "1", "noflag")
        t = t \ ("noascategory", "noasc", "never", "1", "noflag" \
                 "noassecondcategory", "noassecondc", "never", "1", "noflag" \
                 "noasyvars", "noasy", "never", "1", "noflag" \
                 "nocw", "nocw", "never", "1", "noflag" \
                 "nodraw", "nodraw", "never", "1", "graph" \
                 "noexclude0", "noexclude", "never", "1", "noflag")
        t = t \ ("noextend", "noext", "never", "1", "flag" \
                 "noextendline", "noext", "never", "1", "flag" \
                 "nofill", "nofill", "never", "1", "flag" \
                 "nogroupyvars", "nogroupyvars", "never", "1", "noflag" \
                 "nolabel", "nolab", "never", "1", "flag" \
                 "nomissing", "nomiss", "never", "1", "noflag")
        t = t \ ("nooutside", "noout", "never", "1", "none" \
                 "nopercentages", "noper", "never", "1", "noflag" \
                 "norefscheme", "norefsch", "never", "1", "none" \
                 "noshowyvars", "noshowyvar", "never", "1", "noflag" \
                 "nostack", "nostack", "never", "1", "noflag" \
                 "note", "note", "required", "1", "graph")
        t = t \ ("noxalternate", "noxalt", "never", "1", "noflag" \
                 "noyalternate", "noyalt", "never", "1", "noflag" \
                 "noyreverse", "noyrev", "never", "1", "noflag" \
                 "omitallmiss", "omitallm", "never", "1", "none" \
                 "omitanymiss", "omitanym", "never", "1", "none" \
                 "omitdupmiss", "omitdup", "never", "1", "none")
        t = t \ ("omitnothing", "omitn", "never", "1", "none" \
                 "outergap", "outergap", "required", "1", "value" \
                 "outside", "out", "never", "1", "none" \
                 "over", "o", "required", "1", "over" \
                 "pcycle", "pcyc", "required", "1", "graph" \
                 "percent", "per", "never", "1", "flag")
        t = t \ ("percentages", "per", "never", "1", "flag" \
                 "plegend", "pleg", "required", "1", "graph" \
                 "plotregion", "plotr", "required", "1", "graph" \
                 "rectangles", "rect", "required", "1", "value" \
                 "refscheme", "refsch", "never", "1", "none" \
                 "rwidth", "rwid", "required", "1", "value")
        t = t \ ("saving", "sav", "required", "1", "graph" \
                 "scale", "scale", "required", "1", "graph" \
                 "scheme", "sch", "required", "1", "graph" \
                 "showyvars", "showyvar", "never", "1", "flag" \
                 "stack", "stack", "never", "1", "flag" \
                 "subtitle", "sub", "required", "1", "graph")
        t = t \ ("table", "table", "optional", "1", "graph" \
                 "text", "text", "required", "1", "graph" \
                 "title", "ti", "required", "1", "graph" \
                 "ttext", "ttext", "required", "1", "graph" \
                 "usescheme", "usescheme", "required", "1", "none" \
                 "xalternate", "xalt", "never", "1", "flag")
        t = t \ ("xoverhangs", "xoverhang", "never", "1", "graph" \
                 "xsize", "xsiz", "required", "1", "graph" \
                 "yalternate", "yalt", "never", "1", "flag" \
                 "ylabel", "yl", "required", "1", "gaxis" \
                 "yline", "yli", "required", "1", "gaxis" \
                 "ymlabel", "yml", "required", "1", "gaxis")
        t = t \ ("ymtick", "ymt", "required", "1", "gaxis" \
                 "yoverhangs", "yoverhang", "never", "1", "graph" \
                 "yreverse", "yrev", "never", "1", "flag" \
                 "yscale", "ysc", "required", "1", "gaxis" \
                 "ysize", "ysiz", "required", "1", "graph" \
                 "ytick", "ytic", "required", "1", "gaxis")
        t = t \ ("ytitle", "yt", "required", "1", "gaxis" \
                 "yvaroptions", "yvar", "required", "1", "value" \
                 "overview", "overview", "optional", "1", "graph" \
                 "crosshair", "crosshair", "optional", "1", "graph" \
                 "click", "click", "required", "1", "graph" \
                 "polyselect", "polyselect", "never", "1", "graph")
        // END table family_options.gdot
    }
    else if (key == "gdot.marker") {
        // BEGIN table family_options.gdot.marker (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("msymbol", "m", "required", "1", "is" \
                 "symbol", "s", "required", "1", "is" \
                 "mcolor", "mc", "required", "1", "is" \
                 "msize", "msi", "required", "1", "is" \
                 "msangle", "msa", "required", "0", "is" \
                 "msymangle", "msymang", "required", "0", "is")
        t = t \ ("mfcolor", "mfc", "required", "1", "is" \
                 "mlcolor", "mlc", "required", "1", "is" \
                 "mlwidth", "mlw", "required", "1", "is" \
                 "mlalign", "mla", "required", "0", "is" \
                 "mlstyle", "mls", "required", "1", "is" \
                 "mstyle", "msty", "required", "1", "is")
        t = t \ ("mlpattern", "mlp", "required", "0", "is" \
                 "mlabel", "mlab", "required", "0", "is" \
                 "mlabstyle", "mlabst", "required", "0", "is" \
                 "mlabposition", "mlabp", "required", "0", "is" \
                 "mlabgap", "mlabg", "required", "0", "is" \
                 "mlabangle", "mlabang", "required", "0", "is")
        t = t \ ("mlabtextstyle", "mlabt", "required", "0", "is" \
                 "mlabsize", "mlabs", "required", "0", "is" \
                 "mlabcolor", "mlabc", "required", "0", "is")
        // END table family_options.gdot.marker
    }
    else if (key == "gdot.dots") {
        // BEGIN table family_options.gdot.dots (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("msymbol", "m", "required", "1", "is" \
                 "symbol", "s", "required", "1", "is" \
                 "mcolor", "mc", "required", "1", "is" \
                 "msize", "msi", "required", "1", "is" \
                 "msangle", "msa", "required", "0", "is" \
                 "msymangle", "msymang", "required", "0", "is")
        t = t \ ("mfcolor", "mfc", "required", "1", "is" \
                 "mlcolor", "mlc", "required", "1", "is" \
                 "mlwidth", "mlw", "required", "1", "is" \
                 "mlalign", "mla", "required", "0", "is" \
                 "mlstyle", "mls", "required", "1", "is" \
                 "mstyle", "msty", "required", "1", "is")
        t = t \ ("mlpattern", "mlp", "required", "0", "is" \
                 "mlabel", "mlab", "required", "0", "is" \
                 "mlabstyle", "mlabst", "required", "0", "is" \
                 "mlabposition", "mlabp", "required", "0", "is" \
                 "mlabgap", "mlabg", "required", "0", "is" \
                 "mlabangle", "mlabang", "required", "0", "is")
        t = t \ ("mlabtextstyle", "mlabt", "required", "0", "is" \
                 "mlabsize", "mlabs", "required", "0", "is" \
                 "mlabcolor", "mlabc", "required", "0", "is" \
                 "mlabalignment", "mlabal", "required", "0", "is" \
                 "mlabjustification", "mlabj", "required", "0", "is" \
                 "mlabfontface", "mlabf", "required", "0", "is")
        // END table family_options.gdot.dots
    }
    else if (key == "gdot.lines") {
        // BEGIN table family_options.gdot.lines (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("lcolor", "lc", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is" \
                 "lpattern", "lp", "required", "1", "is" \
                 "lalign", "la", "required", "0", "is" \
                 "lstyle", "lsty", "required", "1", "is")
        // END table family_options.gdot.lines
    }
    else if (key == "gdot.rectangles") {
        // BEGIN table family_options.gdot.rectangles (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("color", "c", "required", "1", "is" \
                 "fcolor", "fc", "required", "1", "is" \
                 "fintensity", "fin", "required", "1", "is" \
                 "lcolor", "lc", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is" \
                 "lpattern", "l", "required", "1", "is")
        t = t \ ("lalign", "la", "required", "0", "is" \
                 "lstyle", "lsty", "required", "1", "is")
        // END table family_options.gdot.rectangles
    }
    else if (key == "gpie") {
        // BEGIN table family_options.gpie (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("allcategories", "allc", "never", "1", "flag" \
                 "angle", "ang", "required", "1", "value" \
                 "angle0", "angle0", "required", "1", "value" \
                 "bgcolor", "bgc", "required", "1", "graph" \
                 "by", "by", "required", "1", "graph" \
                 "caption", "cap", "required", "1", "graph")
        t = t \ ("clegend", "cleg", "required", "1", "graph" \
                 "copyscheme", "copysch", "never", "1", "none" \
                 "cw", "cw", "never", "1", "flag" \
                 "descending", "des", "never", "1", "flag" \
                 "draw", "draw", "never", "1", "none" \
                 "fxsize", "fxsiz", "required", "1", "graph")
        t = t \ ("fysize", "fysiz", "required", "1", "graph" \
                 "graphregion", "graphr", "required", "1", "graph" \
                 "intensity", "i", "required", "1", "value" \
                 "legend", "leg", "required", "1", "graph" \
                 "line", "li", "required", "1", "value" \
                 "missing", "miss", "never", "1", "flag")
        t = t \ ("name", "name", "required", "1", "graph" \
                 "noallcategories", "noallcategories", "never", "1", "noflag" \
                 "noclockwise", "nocl", "never", "1", "flag" \
                 "nocw", "nocw", "never", "1", "noflag" \
                 "nodescending", "nodescending", "never", "1", "noflag" \
                 "nodraw", "nodraw", "never", "1", "graph")
        t = t \ ("nomissing", "nomissing", "never", "1", "noflag" \
                 "norefscheme", "norefsch", "never", "1", "none" \
                 "nosort", "nosort", "never", "1", "value" \
                 "note", "note", "required", "1", "graph" \
                 "omitallmiss", "omitallm", "never", "1", "none" \
                 "omitanymiss", "omitanym", "never", "1", "none")
        t = t \ ("omitdupmiss", "omitdup", "never", "1", "none" \
                 "omitnothing", "omitn", "never", "1", "none" \
                 "over", "over", "required", "1", "over" \
                 "pcycle", "pcyc", "required", "1", "graph" \
                 "pie", "p", "required", "1", "value" \
                 "plabel", "pl", "required", "1", "value")
        t = t \ ("plegend", "pleg", "required", "1", "graph" \
                 "plotregion", "plotr", "required", "1", "graph" \
                 "ptext", "pt", "required", "1", "value" \
                 "refscheme", "refsch", "never", "1", "none" \
                 "saving", "saving", "required", "1", "graph" \
                 "scheme", "scheme", "required", "1", "graph")
        t = t \ ("sort", "sort", "optional", "1", "value" \
                 "subtitle", "sub", "required", "1", "graph" \
                 "title", "ti", "required", "1", "graph" \
                 "usescheme", "usescheme", "required", "1", "none" \
                 "xsize", "xsiz", "required", "1", "graph" \
                 "ysize", "ysiz", "required", "1", "graph")
        t = t \ ("overview", "overview", "optional", "1", "graph" \
                 "crosshair", "crosshair", "optional", "1", "graph" \
                 "click", "click", "required", "1", "graph" \
                 "polyselect", "polyselect", "never", "1", "graph")
        // END table family_options.gpie
    }
    else if (key == "gpie.pie") {
        // BEGIN table family_options.gpie.pie (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("color", "c", "required", "1", "is" \
                 "explode", "explode", "optional", "1", "none")
        // END table family_options.gpie.pie
    }
    else if (key == "gpie.plabel") {
        // BEGIN table family_options.gpie.plabel (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("alignment", "a", "required", "1", "na" \
                 "angle", "angle", "required", "1", "na" \
                 "bcolor", "bc", "required", "1", "na" \
                 "bexpand", "bex", "never", "1", "none" \
                 "bfcolor", "bfc", "required", "1", "na" \
                 "blalign", "bla", "required", "1", "na")
        t = t \ ("blpattern", "blp", "required", "1", "na" \
                 "blwidth", "blw", "required", "1", "na" \
                 "bmargin", "bm", "required", "1", "na" \
                 "box", "box", "never", "1", "none" \
                 "color", "c", "required", "1", "na" \
                 "fcolor", "fc", "required", "1", "na")
        t = t \ ("format", "for", "required", "1", "na" \
                 "gap", "gap", "required", "1", "na" \
                 "height", "height", "required", "1", "na" \
                 "justification", "j", "required", "1", "na" \
                 "lalign", "la", "required", "1", "na" \
                 "lcolor", "lc", "required", "1", "na")
        t = t \ ("linegap", "linegap", "required", "1", "na" \
                 "lpattern", "lp", "required", "1", "na" \
                 "lstyle", "lst", "required", "1", "na" \
                 "lwidth", "lw", "required", "1", "na" \
                 "margin", "m", "required", "1", "na" \
                 "nobox", "nob", "never", "1", "none")
        t = t \ ("orientation", "orient", "required", "1", "na" \
                 "placement", "place", "required", "1", "na" \
                 "position", "pos", "required", "1", "na" \
                 "size", "s", "required", "1", "na" \
                 "tstyle", "tsty", "required", "1", "na" \
                 "width", "width", "required", "1", "na")
        // END table family_options.gpie.plabel
    }
    else if (key == "gpie.ptext") {
        // BEGIN table family_options.gpie.ptext (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("alignment", "a", "required", "1", "na" \
                 "angle", "angle", "required", "1", "na" \
                 "bcolor", "bc", "required", "1", "na" \
                 "bexpand", "bex", "never", "1", "none" \
                 "bfcolor", "bfc", "required", "1", "na" \
                 "blalign", "bla", "required", "1", "na")
        t = t \ ("blpattern", "blp", "required", "1", "na" \
                 "blwidth", "blw", "required", "1", "na" \
                 "bmargin", "bm", "required", "1", "na" \
                 "box", "box", "never", "1", "none" \
                 "color", "c", "required", "1", "na" \
                 "fcolor", "fc", "required", "1", "na")
        t = t \ ("height", "height", "required", "1", "na" \
                 "justification", "j", "required", "1", "na" \
                 "lalign", "la", "required", "1", "na" \
                 "lcolor", "lc", "required", "1", "na" \
                 "linegap", "linegap", "required", "1", "na" \
                 "lpattern", "lp", "required", "1", "na")
        t = t \ ("lstyle", "lst", "required", "1", "na" \
                 "lwidth", "lw", "required", "1", "na" \
                 "margin", "m", "required", "1", "na" \
                 "nobox", "nob", "never", "1", "none" \
                 "orientation", "orient", "required", "1", "na" \
                 "placement", "place", "required", "1", "na")
        t = t \ ("size", "s", "required", "1", "na" \
                 "tstyle", "tsty", "required", "1", "na" \
                 "width", "width", "required", "1", "na")
        // END table family_options.gpie.ptext
    }
    else if (key == "gpie.line") {
        // BEGIN table family_options.gpie.line (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("lalign", "la", "required", "1", "is" \
                 "lcolor", "lc", "required", "1", "is" \
                 "lstyle", "lsty", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is")
        // END table family_options.gpie.line
    }
    else if (key == "gmatrix") t = _dash_gmatrix_opts()
    else if (key == "gmatrix.diag" | key == "gmatrix.maxes") t = _dash_gmatrix_subopts(key)
    else if (key == "gbox" | key == "ghbox") {
        // BEGIN table family_options.gbox (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("allcategories", "allc", "never", "1", "flag" \
                 "alsize", "al", "required", "1", "value" \
                 "ascategory", "asc", "never", "1", "flag" \
                 "aspect", "aspect", "required", "1", "graph" \
                 "aspectratio", "aspect", "required", "1", "graph" \
                 "assecondcategory", "assecondc", "never", "1", "flag")
        t = t \ ("asyvars", "asy", "never", "1", "flag" \
                 "bar", "bar", "required", "1", "none" \
                 "bargap", "bargap", "required", "1", "value" \
                 "bgcolor", "bgc", "required", "1", "graph" \
                 "blabel", "blab", "required", "1", "none" \
                 "box", "box", "required", "1", "value")
        t = t \ ("boxgap", "boxgap", "required", "1", "value" \
                 "by", "by", "required", "1", "graph" \
                 "capsize", "cap", "required", "1", "value" \
                 "caption", "capt", "required", "1", "graph" \
                 "clegend", "cleg", "required", "1", "graph" \
                 "copyscheme", "copysch", "never", "1", "none")
        t = t \ ("cw", "cw", "never", "1", "flag" \
                 "cwhiskers", "cwh", "never", "1", "flag" \
                 "draw", "draw", "never", "1", "none" \
                 "extend", "ext", "never", "1", "none" \
                 "fill", "fill", "never", "1", "noflag" \
                 "fxsize", "fxsiz", "required", "1", "graph")
        t = t \ ("fysize", "fysiz", "required", "1", "graph" \
                 "graphregion", "graphr", "required", "1", "graph" \
                 "groupyvars", "groupyvars", "never", "1", "flag" \
                 "intensity", "inten", "required", "1", "value" \
                 "label", "lab", "never", "1", "noflag" \
                 "legend", "leg", "required", "1", "graph")
        t = t \ ("line", "line", "required", "1", "value" \
                 "linegap", "lineg", "required", "1", "none" \
                 "lines", "line", "required", "1", "value" \
                 "linetype", "linet", "required", "1", "none" \
                 "lintensity", "linten", "required", "1", "value" \
                 "marker", "m", "required", "1", "value")
        t = t \ ("medline", "medl", "required", "1", "value" \
                 "medmarker", "medm", "required", "1", "value" \
                 "medtype", "medt", "required", "1", "value" \
                 "missing", "miss", "never", "1", "flag" \
                 "name", "name", "required", "1", "graph" \
                 "ndots", "ndot", "required", "1", "none")
        t = t \ ("noallcategories", "noallc", "never", "1", "noflag" \
                 "noascategory", "noasc", "never", "1", "noflag" \
                 "noassecondcategory", "noassecondc", "never", "1", "noflag" \
                 "noasyvars", "noasy", "never", "1", "noflag" \
                 "nocw", "nocw", "never", "1", "noflag" \
                 "nocwhiskers", "nocw", "never", "1", "noflag")
        t = t \ ("nodraw", "nodraw", "never", "1", "graph" \
                 "noextend", "noext", "never", "1", "none" \
                 "nofill", "nofill", "never", "1", "flag" \
                 "nogroupyvars", "nogroupyvars", "never", "1", "noflag" \
                 "nolabel", "nolab", "never", "1", "flag" \
                 "nomissing", "nomiss", "never", "1", "noflag")
        t = t \ ("nooutside", "noout", "never", "1", "flag" \
                 "nooutsides", "noout", "never", "1", "flag" \
                 "nopercent", "noper", "never", "1", "none" \
                 "norefscheme", "norefsch", "never", "1", "none" \
                 "noshowyvars", "noshowyvar", "never", "1", "noflag" \
                 "note", "note", "required", "1", "graph")
        t = t \ ("noxalternate", "noxalt", "never", "1", "noflag" \
                 "noyalternate", "noyalt", "never", "1", "noflag" \
                 "noyreverse", "noyrev", "never", "1", "noflag" \
                 "omitallmiss", "omitallm", "never", "1", "none" \
                 "omitanymiss", "omitanym", "never", "1", "none" \
                 "omitdupmiss", "omitdup", "never", "1", "none")
        t = t \ ("omitnothing", "omitn", "never", "1", "none" \
                 "outergap", "outergap", "required", "1", "value" \
                 "outside", "out", "never", "1", "noflag" \
                 "over", "o", "required", "1", "over" \
                 "pcycle", "pcyc", "required", "1", "graph" \
                 "plegend", "pleg", "required", "1", "graph")
        t = t \ ("plotregion", "plotr", "required", "1", "graph" \
                 "refscheme", "refsch", "never", "1", "none" \
                 "saving", "sav", "required", "1", "graph" \
                 "scale", "scale", "required", "1", "graph" \
                 "scheme", "sch", "required", "1", "graph" \
                 "showyvars", "showyvar", "never", "1", "flag")
        t = t \ ("subtitle", "sub", "required", "1", "graph" \
                 "table", "table", "optional", "1", "graph" \
                 "text", "text", "required", "1", "graph" \
                 "title", "ti", "required", "1", "graph" \
                 "ttext", "ttext", "required", "1", "graph" \
                 "usescheme", "usescheme", "required", "1", "none")
        t = t \ ("xalternate", "xalt", "never", "1", "flag" \
                 "xoverhangs", "xoverhang", "never", "1", "graph" \
                 "xsize", "xsiz", "required", "1", "graph" \
                 "yalternate", "yalt", "never", "1", "flag" \
                 "ylabel", "yl", "required", "1", "gaxis" \
                 "yline", "yli", "required", "1", "gaxis")
        t = t \ ("ymlabel", "yml", "required", "1", "gaxis" \
                 "ymtick", "ymt", "required", "1", "gaxis" \
                 "yoverhangs", "yoverhang", "never", "1", "graph" \
                 "yreverse", "yrev", "never", "1", "flag" \
                 "yscale", "ysc", "required", "1", "gaxis" \
                 "ysize", "ysiz", "required", "1", "graph")
        t = t \ ("ytick", "ytic", "required", "1", "gaxis" \
                 "ytitle", "yt", "required", "1", "gaxis" \
                 "yvaroptions", "yvar", "required", "1", "value" \
                 "overview", "overview", "optional", "1", "graph" \
                 "crosshair", "crosshair", "optional", "1", "graph" \
                 "click", "click", "required", "1", "graph")
        t = t \ ("polyselect", "polyselect", "never", "1", "graph")
        // END table family_options.gbox
    }
    else if (key == "gbox.box") {
        // BEGIN table family_options.gbox.box (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("bcolor", "bc", "required", "1", "is" \
                 "bfcolor", "bfc", "required", "1", "is" \
                 "bfintensity", "bfi", "required", "1", "is" \
                 "blalign", "bla", "required", "0", "is" \
                 "blpattern", "blp", "required", "1", "is" \
                 "blwidth", "blw", "required", "1", "is")
        t = t \ ("color", "c", "required", "1", "is" \
                 "fcolor", "fc", "required", "1", "is" \
                 "fintensity", "fi", "required", "1", "is" \
                 "lalign", "la", "required", "0", "is" \
                 "lcolor", "lc", "required", "1", "is" \
                 "lpattern", "lp", "required", "1", "is")
        t = t \ ("lstyle", "ls", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is")
        // END table family_options.gbox.box
    }
    else if (key == "gbox.lines") {
        // BEGIN table family_options.gbox.lines (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("lalign", "la", "required", "0", "is" \
                 "lcolor", "lc", "required", "1", "is" \
                 "lpattern", "lp", "required", "1", "is" \
                 "lstyle", "lsty", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is")
        // END table family_options.gbox.lines
    }
    else if (key == "gbox.medline") {
        // BEGIN table family_options.gbox.medline (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("lalign", "la", "required", "0", "is" \
                 "lcolor", "lc", "required", "1", "is" \
                 "lpattern", "lp", "required", "1", "is" \
                 "lstyle", "lsty", "required", "1", "is" \
                 "lwidth", "lw", "required", "1", "is")
        // END table family_options.gbox.medline
    }
    else if (key == "gbox.marker") {
        // BEGIN table family_options.gbox.marker (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("msymbol", "m", "required", "1", "is" \
                 "symbol", "s", "required", "1", "is" \
                 "mcolor", "mc", "required", "1", "is" \
                 "msize", "msi", "required", "1", "is" \
                 "msangle", "msa", "required", "0", "is" \
                 "msymangle", "msymang", "required", "0", "is")
        t = t \ ("mfcolor", "mfc", "required", "1", "is" \
                 "mlcolor", "mlc", "required", "1", "is" \
                 "mlwidth", "mlw", "required", "1", "is" \
                 "mlalign", "mla", "required", "0", "is" \
                 "mlstyle", "mls", "required", "1", "is" \
                 "mstyle", "msty", "required", "1", "is")
        t = t \ ("mlabel", "mlab", "required", "0", "is" \
                 "mlabstyle", "mlabst", "required", "0", "is")
        // END table family_options.gbox.marker
    }
    else if (key == "gbox.medmarker") {
        // BEGIN table family_options.gbox.medmarker (generated by scripts/gen_tables.py from tables/; edit the table, not this text)
        t = t \ ("msymbol", "m", "required", "1", "is" \
                 "symbol", "s", "required", "1", "is" \
                 "mcolor", "mc", "required", "1", "is" \
                 "msize", "msi", "required", "1", "is" \
                 "msangle", "msa", "required", "0", "is" \
                 "msymangle", "msymang", "required", "0", "is")
        t = t \ ("mfcolor", "mfc", "required", "1", "is" \
                 "mlcolor", "mlc", "required", "1", "is" \
                 "mlwidth", "mlw", "required", "1", "is" \
                 "mlalign", "mla", "required", "0", "is" \
                 "mlstyle", "mls", "required", "1", "is" \
                 "mstyle", "msty", "required", "1", "is")
        t = t \ ("mlabel", "mlab", "required", "0", "is" \
                 "mlabstyle", "mlabst", "required", "0", "is" \
                 "mlabalignment", "mlabalign", "required", "0", "is" \
                 "mlabfontface", "mlabfontface", "required", "0", "is" \
                 "mlabjustification", "mlabjust", "required", "0", "is")
        // END table family_options.gbox.medmarker
    }
    return(t)
}

// _dash_family_overlay(key) -- Stata's refusal of a family graph joined
// to another plot with || (WP-52 EN-3, PD-52.17): (the line when || comes
// after the command's comma, the line when no comma comes before it, the
// return code).  Measured 03dec2026 for graph bar, graph hbar and graph
// dot, the same for the three (test/fixtures/
// wp52_command_words_truth.json, overlay); a key with no measurement
// takes the same lines.  The fourth is the code when no comma comes
// before the ||.  Measured 13dec2026 (WP-57b 57b-02) for the overlap and
// density plots after the treatment-effects estimators: Stata's twoway
// reads the || after the comma, and teffects overlap, teoverlap and
// lateoverlap, which take no variable, refuse one before it, r(101).
string rowvector _dash_family_overlay(string scalar key)
{
    if (anyof(("c_teffects_overlap", "c_teoverlap", "c_lateoverlap"), key)) return(("| is not a twoway plot type", "varlist not allowed", "198", "101"))
    // (WP-57b 57b-03, measured 13dec2026.)
    if (anyof(("c_estat_trendplots", "c_estat_grangerplot", "c_estat_aggregation", "c_estat_effectsplot", "c_categraph"), key)) return(("option | not allowed", "varlist not allowed", "198", "101"))
    if (key == "c_estat_atetplot") return(("| is not a twoway plot type", "cohort || not found", "198", "198"))
    if (anyof(("c_tebalance_density", "c_latebal_density"), key)) return(("| is not a twoway plot type", "| invalid name", "198", "198"))
    return(("option | not allowed", "| invalid name", "198", "198"))
}

// _dash_graph_overlay(text, key) -- the first || of a family command
// outside quotes and parentheses (WP-52 EN-3).  Sets the caller's locals
// _go_msg and _go_rc, both empty when there is none.  After the || a
// comma and a word, `|| , title("x")', is Stata's "invalid 'title'"
// (measured, the same fixture).  The text is read once, by value.
void _dash_graph_overlay(string scalar text, string scalar key)
{
    real scalar      i, len, depth, in_dq, in_cq, c, nxt, comma
    string scalar    rest
    string rowvector r

    st_local("_go_msg", "")
    st_local("_go_rc", "")
    len   = strlen(text)
    depth = 0
    in_dq = 0
    in_cq = 0
    comma = 0
    i     = 1
    while (i <= len) {
        nxt = _dash_quote_step(text, len, i, in_dq, in_cq)
        if (nxt) {
            i = nxt
            continue
        }
        c = ascii(substr(text, i, 1))
        if (c == 40) depth++
        else if (c == 41 & depth > 0) depth--
        else if (c == 44 & depth == 0) comma = 1
        else if (c == 124 & depth == 0 & substr(text, i, 2) == "||") {
            r    = _dash_family_overlay(key)
            rest = strtrim(substr(text, i + 2, .))
            if (key == "c_bmagraph") {
                // Measured 14dec2026: after a comma twoway's own
                // refusal of the bar; coefdensity reads the bars as a
                // coefficient's name; the other kinds take no varlist.
                if (comma) {
                    st_local("_go_msg", "| is not a twoway plot type")
                    st_local("_go_rc", "198")
                }
                else if (ustrregexm(strtrim(text), "^coefdens")) {
                    st_local("_go_msg", "invalid name ||")
                    st_local("_go_rc", "198")
                }
                else {
                    st_local("_go_msg", "varlist not allowed")
                    st_local("_go_rc", "101")
                }
                return
            }
            if (key == "c_irtgraph") {
                // irtgraph reads what follows as its items (measured
                // 13dec2026): tcc and tif take none, "varlist not
                // allowed" r(101); icc and iif look the word up,
                // "variable scatter not found" r(111); with or without
                // a comma before the ||.
                if (ustrregexm(strtrim(text), "^(tcc|tif)([^A-Za-z0-9_]|$)") | !ustrregexm(rest, "^([A-Za-z_][A-Za-z0-9_]*)")) {
                    st_local("_go_msg", "varlist not allowed")
                    st_local("_go_rc", "101")
                }
                else {
                    st_local("_go_msg", "variable " + ustrregexs(1) + " not found")
                    st_local("_go_rc", "111")
                }
                return
            }
            if (!comma) st_local("_go_msg", r[2])
            else if (ustrregexm(rest, "^,[ ]*([A-Za-z_][A-Za-z0-9_]*)")) {
                st_local("_go_msg", "invalid '" + ustrregexs(1) + "'")
            }
            else st_local("_go_msg", r[1])
            st_local("_go_rc", comma ? r[3] : r[4])
            return
        }
        i++
    }
}
// _dash_graph_parens(text) -- the parentheses of a family command's text
// before its comma, outside quotes (WP-52 GB-1): a closing one with none
// open is Stata's "invalid varlist: unmatched close parenthesis or
// bracket", one left open "parentheses do not balance", both r(198)
// (measured 07dec2026 on graph bar).  Sets the caller's locals _go_msg
// and _go_rc, both empty for balanced text.
void _dash_graph_parens(string scalar text)
{
    real scalar i, len, depth, in_dq, in_cq, c, nxt

    st_local("_go_msg", "")
    st_local("_go_rc", "")
    len   = strlen(text)
    depth = 0
    in_dq = 0
    in_cq = 0
    i     = 1
    while (i <= len) {
        nxt = _dash_quote_step(text, len, i, in_dq, in_cq)
        if (nxt) {
            i = nxt
            continue
        }
        c = ascii(substr(text, i, 1))
        if (c == 40) depth++
        else if (c == 41) {
            if (!depth) {
                st_local("_go_msg", "invalid varlist: unmatched close parenthesis or bracket")
                st_local("_go_rc", "198")
                return
            }
            depth--
        }
        i++
    }
    if (depth) {
        st_local("_go_msg", "parentheses do not balance")
        st_local("_go_rc", "198")
    }
}

// ------------------------------------------------------------
// graph bar and graph hbar: Stata's grammar (WP-52 GB-1)
// ------------------------------------------------------------
// Every function reads its text by value and answers in the caller's
// locals: _gb_rc (0 for good) and _gb_msg, Stata's own line for the
// refusal (measured: test/fixtures/wp52_command_words_truth.json, errors,
// and the probes of scripts/extract_graph_family_truth.do).

// _dash_gbar_fail(rc, msg) -- the refusal the caller raises.
void _dash_gbar_fail(real scalar rc, string scalar msg)
{
    st_local("_gb_rc", strofreal(rc))
    st_local("_gb_msg", msg)
}

// _dash_gbar_stat(word) -- "" when word is a statistic graph bar takes
// (collapse's, and meanci), else Stata's refusal: "(med) invalid
// statistic"; a percentile outside 1 to 99 is named by its number alone,
// "(0) invalid statistic".  No word has a shorter spelling.
string scalar _dash_gbar_stat(string scalar w)
{
    real scalar p

    if (anyof(("mean", "median", "sd", "semean", "sebinomial", "sepoisson",
               "sum", "rawsum", "count", "percent", "max", "min", "iqr",
               "first", "last", "firstnm", "lastnm", "meanci"), w)) return("")
    if (ustrregexm(w, "^p([0-9]+)$")) {
        p = strtoreal(ustrregexs(1))
        if (p >= 1 & p <= 99) return("")
        return("(" + ustrregexs(1) + ") invalid statistic")
    }
    return("(" + w + ") invalid statistic")
}

// _dash_gbar_weight(text) -- a family's text before the comma less the
// weight _dash_graph wrote at its end, " [<type>=<exp>]": sets _gb_wtype
// and _gb_wexp (empty for none) and returns the rest, trimmed.
string scalar _dash_gbar_weight(string scalar text)
{
    string scalar    t, wt
    string rowvector kinds
    real scalar      j, p, q

    st_local("_gb_wtype", "")
    st_local("_gb_wexp", "")
    t = strtrim(text)
    if (substr(t, -1, 1) != "]") return(t)
    kinds = ("aweight", "fweight", "pweight")
    p = 0
    for (j = 1; j <= 3; j++) {
        q = strrpos(t, "[" + kinds[j] + "=")
        if (q > p) {
            p  = q
            wt = kinds[j]
        }
    }
    if (!p) return(t)
    st_local("_gb_wtype", wt)
    st_local("_gb_wexp", strtrim(substr(t, p + strlen(wt) + 2, strlen(t) - p - strlen(wt) - 2)))
    return(strtrim(substr(t, 1, p - 1)))
}

// _dash_gbar_yvars(text, nover) -- the yvars of a graph bar command:
// [(stat)] [name=]varname ..., (asis) varlist, (percent) or (count) with
// or without variables, and a weight at the end as _dash_graph wrote it,
// " [<type>= <exp>]".  nover is the number of over() options (with none,
// no variable is "graph specification required").  Sets _gb_n and, for k
// from 1, _gb_stat<k> (a statistic stays in force until the next one;
// mean when none was typed; asis), _gb_pat<k> (one variable or a pattern
// for -unab-; empty for the (percent) and (count) of no variable) and
// _gb_name<k> (the name= target); _gb_wtype and _gb_wexp.
void _dash_gbar_yvars(string scalar text, real scalar nover)
{
    string scalar    t, c, w, tok, nm, cur, bad
    real scalar      i, len, k, p, q, pending, asis, nstat

    _dash_gbar_fail(0, "")
    st_local("_gb_n", "0")
    t = _dash_gbar_weight(text)
    len = strlen(t)
    k = 0
    cur = "mean"
    pending = 0
    asis = 0
    nstat = 0
    i = 1
    while (i <= len) {
        c = substr(t, i, 1)
        if (c == " ") {
            i++
            continue
        }
        if (c == ")") {
            _dash_gbar_fail(198, "invalid varlist: unmatched close parenthesis or bracket")
            return
        }
        if (c == "(") {
            p = strpos(substr(t, i, .), ")")
            if (!p) {
                _dash_gbar_fail(198, "parentheses do not balance")
                return
            }
            w = strtrim(substr(t, i + 1, p - 2))
            i = i + p
            if (w == "asis" & k == 0 & nstat == 0) {
                asis = 1
                cur = "asis"
                nstat++
                continue
            }
            if (pending & !asis) {
                _dash_gbar_fail(111, "variable " + w + " not found")
                return
            }
            bad = asis ? "(" + w + ") invalid statistic" : _dash_gbar_stat(w)
            if (bad != "") {
                _dash_gbar_fail(198, bad)
                return
            }
            cur = ustrregexm(w, "^p([0-9]+)$") ? "p" + strofreal(strtoreal(ustrregexs(1))) : w
            pending = 1
            nstat++
            continue
        }
        p = i
        while (p <= len & !anyof((" ", "(", ")"), substr(t, p, 1))) p++
        tok = substr(t, i, p - i)
        i = p
        nm = ""
        w = tok
        q = strpos(tok, "=")
        if (q) {
            nm = substr(tok, 1, q - 1)
            w  = substr(tok, q + 1, .)
        }
        if (!ustrregexm(w, "^[A-Za-z_*?~][A-Za-z0-9_*?~-]*$") | (q & !ustrregexm(nm, "^[A-Za-z_][A-Za-z0-9_]*$"))) {
            _dash_gbar_fail(198, tok + " invalid name")
            return
        }
        k++
        st_local("_gb_stat" + strofreal(k), cur)
        st_local("_gb_pat" + strofreal(k), w)
        st_local("_gb_name" + strofreal(k), nm)
        pending = 0
    }
    if (asis & k == 0) {
        _dash_gbar_fail(100, "varlist, if exp, or in range required")
        return
    }
    if (pending) {
        if (!(k == 0 & nstat == 1 & (cur == "percent" | cur == "count"))) {
            _dash_gbar_fail(100, "varlist required")
            return
        }
    }
    else if (k == 0) {
        if (nover < 1) {
            _dash_gbar_fail(198, "graph specification required")
            return
        }
        cur = "percent"
    }
    if (k == 0) {
        k = 1
        st_local("_gb_stat1", cur)
        st_local("_gb_pat1", "")
        st_local("_gb_name1", "")
    }
    st_local("_gb_n", strofreal(k))
}

// _dash_gbar_unquote(s) -- s without one pair of quotes around it, plain
// or compound.
string scalar _dash_gbar_unquote(string scalar s)
{
    s = strtrim(s)
    if (substr(s, 1, 2) == char(96) + char(34) & substr(s, -2, 2) == char(34) + char(39)) return(substr(s, 3, strlen(s) - 4))
    if (strlen(s) >= 2 & substr(s, 1, 1) == char(34) & substr(s, -1, 1) == char(34)) return(substr(s, 2, strlen(s) - 2))
    return(s)
}

// _dash_gbar_word(tok, name, arg, has) -- one option as typed, cut into
// its name and, when it has parentheses (has = 1), what they hold.
// Returns 0 for text that is no option.
real scalar _dash_gbar_word(string scalar tok, string scalar name,
                            string scalar arg, real scalar has)
{
    string scalar rest

    name = ""
    arg  = ""
    has  = 0
    if (!ustrregexm(tok, "^([A-Za-z_][A-Za-z0-9_]*)")) return(0)
    name = ustrregexs(1)
    rest = strtrim(substr(tok, strlen(name) + 1, .))
    if (rest == "") return(1)
    if (substr(rest, 1, 1) != "(" | substr(rest, -1, 1) != ")") return(0)
    has = 1
    arg = substr(rest, 2, strlen(rest) - 2)
    return(1)
}

// _dash_gbar_words(opts) -- the options of opts, each one token: a
// parenthesis typed after a blank belongs to the word before it.
string rowvector _dash_gbar_words(string scalar opts)
{
    string rowvector toks, out
    real scalar      i

    toks = _dash_opt_tokens(opts)
    out  = J(1, 0, "")
    for (i = 1; i <= cols(toks); i++) {
        if (substr(toks[i], 1, 1) == "(" & cols(out)) out[cols(out)] = out[cols(out)] + toks[i]
        else out = out, toks[i]
    }
    return(out)
}

// _dash_gbar_options(opts, key) -- a bar command's options sorted by the
// family's table (_dash_family_opts): a word the table does not hold is
// Stata's "option <word> not allowed", r(198).  Sets _gb_nover and
// _gb_over<k> (each over()'s text, in the order typed), _gb_flags (the
// words in force, a no-word taking its word back), _gb_nval with
// _gb_vname<k> and _gb_vtext<k> (the family's options with a value, in
// the order typed), _gb_pass (the graph-wide options, each under its
// full name; for hbar and dot the value axis's y options under their x
// names, since that axis is drawn across) and _gb_notes (the options
// taken and not drawn).  A dot graph's noextendline is the one flag of
// noextend and noextendline, which extend and extendline take back.
void _dash_gbar_options(string scalar opts, string scalar key)
{
    string matrix    T
    string rowvector toks, flags, notes
    string scalar    nm, arg, pass, full, route
    real scalar      i, j, r, has, nover, nval

    _dash_gbar_fail(0, "")
    T = _dash_family_opts(key)
    toks = _dash_gbar_words(opts)
    flags = J(1, 0, "")
    notes = J(1, 0, "")
    pass = ""
    nover = 0
    nval = 0
    for (i = 1; i <= cols(toks); i++) {
        if (!_dash_gbar_word(toks[i], nm, arg, has)) {
            _dash_gbar_fail(198, "option " + substr(toks[i], 1, 80) + " not allowed")
            return
        }
        r = 0
        for (j = 1; j <= rows(T) & !r; j++) {
            if (T[j, 1] == nm) r = j
        }
        for (j = 1; j <= rows(T) & !r; j++) {
            if (strlen(nm) >= strlen(T[j, 2]) & substr(T[j, 1], 1, strlen(nm)) == nm) r = j
        }
        if (!r) {
            // An option of twoway's x axis: a bar graph has none.
            // A pie has no axis at all: Stata's line is the option's
            // (measured, er-pie-xtitle and er-pie-ytitle).
            if (key == "gpie" & has & ustrregexm(nm, "^[xy](ti|la|tic|ml|mt|sc)")) _dash_gbar_fail(198, "option " + nm + "() not allowed")
            // A matrix refuses an option of twoway's it does not take
            // by name, with its parentheses when it has them; five of
            // them without the word "option" (measured 09dec2026).
            else if (key == "gmatrix") _dash_gbar_fail(198, (has & anyof(("connect", "xtitle", "ytitle", "xline", "yline"), nm) ? "" : "option ") + nm + (has ? "()" : "") + " not allowed")
            else if (has & ustrregexm(nm, "^x(ti|la|tic|ml|mt|sc)")) _dash_gbar_fail(198, substr(toks[i], 1, 80) + " not allowed, xaxis1 does not exist")
            else _dash_gbar_fail(198, "option " + nm + " not allowed")
            return
        }
        full  = T[r, 1]
        route = T[r, 5]
        if (T[r, 3] == "never" & has) {
            _dash_gbar_fail(198, "option " + full + "() not allowed")
            return
        }
        if (T[r, 3] == "required" & !has) {
            // Stata's line for a bare clegend or plegend is its own
            // (gbar_options_truth.json, line_bare).
            if (T[r, 1] == "clegend" | T[r, 1] == "plegend") _dash_gbar_fail(198, "option " + T[r, 1] + " incorrectly specified")
            else _dash_gbar_fail(198, "option " + nm + " not allowed")
            return
        }
        if (T[r, 4] == "0" & !anyof(notes, full + (has ? "()" : ""))) notes = notes, full + (has ? "()" : "")
        if (route == "over") {
            nover++
            st_local("_gb_over" + strofreal(nover), arg)
        }
        else if (route == "flag") {
            if (full == "percent") full = "percentages"
            if (full == "nooutside") full = "nooutsides"
            if (full == "noextend") full = "noextendline"
            if (!anyof(flags, full)) flags = flags, full
        }
        else if (route == "noflag") {
            full = full == "fill" ? "nofill" : (full == "label" ? "nolabel" : (full == "extend" | full == "extendline" ? "noextendline" : (full == "outside" ? "nooutsides" : substr(full, 3, .))))
            flags = select(flags, flags :!= full)
            // select() of a word's only flag answers 0 x 0.
            if (!cols(flags)) flags = J(1, 0, "")
        }
        else if (route == "value") {
            nval++
            st_local("_gb_vname" + strofreal(nval), full)
            st_local("_gb_vtext" + strofreal(nval), arg)
        }
        else if (route == "graph" | route == "gaxis") {
            if (full == "pcycle") {
                // The bars' colours cycle by it too.
                nval++
                st_local("_gb_vname" + strofreal(nval), full)
                st_local("_gb_vtext" + strofreal(nval), arg)
            }
            if (full == "aspect") full = "aspectratio"
            if (route == "gaxis" & key != "gbar" & key != "gbox") full = "x" + substr(full, 2, .)
            pass = pass + " " + full + (has ? "(" + arg + ")" : "")
        }
    }
    // The value axis on the other side, or running the other way: the
    // graph-wide scale option of the letter that axis has.
    nm = key != "gbar" & key != "gbox" ? "x" : "y"
    if (anyof(flags, "yalternate")) pass = pass + " " + nm + "scale(alternate)"
    if (anyof(flags, "yreverse")) pass = pass + " " + nm + "scale(reverse)"
    st_local("_gb_nover", strofreal(nover))
    st_local("_gb_nval", strofreal(nval))
    st_local("_gb_flags", invtokens(flags))
    st_local("_gb_notes", invtokens(notes))
    st_local("_gb_pass", strtrim(pass))
}

// _dash_gbar_subs(text, fam) -- the suboptions of bar(), blabel(),
// ciline(), an over()'s axis() or its label() (fam: bar, blabel, ciline,
// axis, label), or of a dot graph's marker(), dots(), lines() or
// rectangles() (fam: gdot.marker, gdot.dots, gdot.lines,
// gdot.rectangles), read by the family's measured table
// (_dash_family_opts("gbar." + fam), or of fam itself when it names its
// family: name, shortest spelling, takes a value, drawn, how Stata
// refuses the name typed bare).  Returns the JSON
// list [["<full name>","<value>" | true], ...] in the order typed; sets
// Stata's refusal (_dash_gbar_fail) for a word the table does not hold,
// a value on a word that takes none and a bare word that needs one.
string scalar _dash_gbar_subs(string scalar text, string scalar fam)
{
    string matrix    T
    string rowvector toks
    string scalar    nm, arg, out, q
    real scalar      i, j, r, has

    _dash_gbar_fail(0, "")
    q = char(34)
    T = _dash_family_opts(strpos(fam, ".") ? fam : "gbar." + fam)
    toks = _dash_gbar_words(text)
    out = ""
    for (i = 1; i <= cols(toks); i++) {
        if (!_dash_gbar_word(toks[i], nm, arg, has)) {
            _dash_gbar_fail(198, "option " + substr(toks[i], 1, 80) + " not allowed")
            return("[]")
        }
        r = 0
        for (j = 1; j <= rows(T) & !r; j++) {
            if (T[j, 1] == nm) r = j
        }
        for (j = 1; j <= rows(T) & !r; j++) {
            if (strlen(nm) >= strlen(T[j, 2]) & substr(T[j, 1], 1, strlen(nm)) == nm) r = j
        }
        if (!r) {
            // graph matrix names a word typed with a value with its
            // parentheses (measured: maxes(ytitle("a")) is "option
            // ytitle() not allowed").
            _dash_gbar_fail(198, "option " + nm + (has & strpos(fam, "gmatrix.") == 1 ? "()" : "") + " not allowed")
            return("[]")
        }
        if (T[r, 3] == "never" & has) {
            _dash_gbar_fail(198, "option " + T[r, 1] + "() not allowed")
            return("[]")
        }
        if (T[r, 3] == "required" & !has) {
            _dash_gbar_fail(198, T[r, 5] == "is" ? "option " + T[r, 1] + " incorrectly specified" : "option " + nm + " not allowed")
            return("[]")
        }
        out = out + (out == "" ? "" : ",") + "[" + q + T[r, 1] + q + "," + (has ? q + _dash_json_escape(_dash_gbar_unquote(strtrim(arg))) + q : "true") + "]"
    }
    return("[" + out + "]")
}

// _dash_gbar_amount(text, name) -- a size typed as # or *#, as
// ["abs",#] or ["mul",#]; Stata's refusal of name for anything else.
string scalar _dash_gbar_amount(string scalar text, string scalar name)
{
    string scalar a
    real scalar   mul, v

    a = strtrim(text)
    mul = substr(a, 1, 1) == "*"
    v = strtoreal(mul ? substr(a, 2, .) : a)
    if (v >= .) {
        _dash_gbar_fail(198, "option " + name + "() incorrectly specified")
        return("null")
    }
    return("[" + char(34) + (mul ? "mul" : "abs") + char(34) + "," + _dash_json_number(v) + "]")
}

// _dash_gbar_levelopts(sub, k, isy) -- the suboptions of one over()
// (isy 0) or of yvaroptions() (isy 1, which takes eight of them), as the
// text that follows the level's first keys: ,"desc":true ,"rev":true
// ,"gap":["mul",#] | ["abs",#] ,"relab":{"<#>":"<text>"} ,"sort":{"by":
// "var","var":"v"} | {"by":"st","st":"<stat>","var":"v"} | {"by":"index",
// "k":#} ,"ax":[<axis() suboptions>] ,"lbl":[<label() suboptions>]
// ,"cfmt":"<catlabelformat>" ,"clist":[<catlabellist>] ,"nolab":true.
// ,"total":true (a box graph's extra group of every row; a bar graph
// takes it and changes nothing, measured 07dec2026).  catlabeladdmax
// is taken and changes nothing, as in Stata.  Sets _gb_osort<k>, a sort() variable to send
// with the data; one that does not exist is no sort, as in Stata.
string scalar _dash_gbar_levelopts(string scalar sub, real scalar k, real scalar isy)
{
    string rowvector toks, parts
    string scalar    js, nm, arg, sj, q, a, sv
    real scalar      i, j, has, six
    string matrix    S

    q = char(34)
    js = ""
    // (name, shortest spelling, takes a value 0 no / 1 yes / 2 either,
    // a level of yvaroptions() too, refused bare as "incorrectly
    // specified").
    S = ("axis", "ax", "1", "1", "1" \ "catlabeladdmax", "catlabeladdmax", "0", "0", "0" \
         "catlabelformat", "catlabelformat", "1", "0", "0" \ "catlabellist", "catlabellist", "1", "0", "0" \
         "descending", "des", "0", "1", "0" \ "gap", "gap", "1", "1", "1" \
         "label", "lab", "2", "1", "1" \ "nolabel", "nolab", "0", "0", "0" \
         "relabel", "rel", "1", "1", "0" \ "reverse", "rev", "0", "1", "0" \
         "sort", "sort", "1", "1", "0" \ "total", "tot", "0", "1", "0")
    if (isy) S = select(S, S[., 4] :== "1")
    toks = _dash_gbar_words(sub)
    for (i = 1; i <= cols(toks); i++) {
        if (!_dash_gbar_word(toks[i], nm, arg, has)) {
            _dash_gbar_fail(198, "option " + substr(toks[i], 1, 80) + " not allowed")
            return("")
        }
        six = 0
        for (j = 1; j <= rows(S) & !six; j++) {
            if (S[j, 1] == nm) six = j
        }
        for (j = 1; j <= rows(S) & !six; j++) {
            if (strlen(nm) >= strlen(S[j, 2]) & substr(S[j, 1], 1, strlen(nm)) == nm) six = j
        }
        if (!six) {
            _dash_gbar_fail(198, "option " + nm + " not allowed")
            return("")
        }
        if (S[six, 3] == "0" & has) {
            _dash_gbar_fail(198, "option " + S[six, 1] + "() not allowed")
            return("")
        }
        if ((S[six, 3] == "1" | (isy & S[six, 1] == "label")) & !has) {
            _dash_gbar_fail(198, S[six, 5] == "1" ? "option " + S[six, 1] + " incorrectly specified" : "option " + nm + " not allowed")
            return("")
        }
        nm = S[six, 1]
        if (nm == "descending") js = js + "," + q + "desc" + q + ":true"
        else if (nm == "reverse") js = js + "," + q + "rev" + q + ":true"
        else if (nm == "nolabel") js = js + "," + q + "nolab" + q + ":true"
        else if (nm == "total") js = js + "," + q + "total" + q + ":true"
        else if (nm == "axis" | nm == "label") {
            sj = _dash_gbar_subs(has ? arg : "", nm)
            if (st_local("_gb_rc") != "0") return("")
            js = js + "," + q + (nm == "axis" ? "ax" : "lbl") + q + ":" + sj
        }
        else if (nm == "catlabelformat") js = js + "," + q + "cfmt" + q + ":" + q + _dash_json_escape(strtrim(arg)) + q
        else if (nm == "catlabellist") {
            parts = tokens(arg)
            sj = ""
            for (j = 1; j <= cols(parts); j++) {
                if (strtoreal(parts[j]) >= .) {
                    _dash_gbar_fail(121, "invalid numlist")
                    return("")
                }
                sj = sj + (sj == "" ? "" : ",") + _dash_json_number(strtoreal(parts[j]))
            }
            js = js + "," + q + "clist" + q + ":[" + sj + "]"
        }
        else if (nm == "gap") {
            sj = _dash_gbar_amount(arg, "gap")
            if (st_local("_gb_rc") != "0") return("")
            js = js + "," + q + "gap" + q + ":" + sj
        }
        else if (nm == "relabel") {
            parts = tokens(arg)
            sj = ""
            for (j = 1; j + 1 <= cols(parts); j = j + 2) {
                if (strtoreal(parts[j]) >= .) {
                    _dash_gbar_fail(198, "option relabel() incorrectly specified")
                    return("")
                }
                sj = sj + (sj == "" ? "" : ",") + q + strofreal(strtoreal(parts[j])) + q + ":" + q + _dash_json_escape(_dash_gbar_unquote(parts[j + 1])) + q
            }
            js = js + "," + q + "relab" + q + ":{" + sj + "}"
        }
        else if (nm == "sort") {
            a = strtrim(arg)
            if (ustrregexm(a, "^[0-9]+$")) js = js + "," + q + "sort" + q + ":{" + q + "by" + q + ":" + q + "index" + q + "," + q + "k" + q + ":" + a + "}"
            else {
                sv = a
                sj = ""
                if (ustrregexm(a, "^\(([a-z0-9]+)\)[ ]*(.*)$")) {
                    sj = ustrregexs(1)
                    sv = strtrim(ustrregexs(2))
                    if (_dash_gbar_stat(sj) != "") {
                        _dash_gbar_fail(198, _dash_gbar_stat(sj))
                        return("")
                    }
                }
                six = ustrregexm(sv, "^[A-Za-z_][A-Za-z0-9_~]*$") ? _st_varindex(sv, 1) : .
                if (six < .) {
                    sv = st_varname(six)
                    st_local("_gb_osort" + strofreal(k), sv)
                    js = js + "," + q + "sort" + q + ":{" + q + "by" + q + ":" + q + (sj == "" ? "var" : "st") + q + (sj == "" ? "" : "," + q + "st" + q + ":" + q + sj + q) + "," + q + "var" + q + ":" + q + sv + q + "}"
                }
            }
        }
    }
    return(js)
}

// _dash_gbar_values() -- the family's options with a value, from the
// caller's _gb_nval, _gb_vname<k> and _gb_vtext<k>, read as Stata reads
// them.  Sets _gb_vjson, the plot's "gb_opts" object: "bar":[[#,
// [<suboptions>]], ...] one entry a bar() typed; "blabel":["<what>",
// [<suboptions>]] (the last typed); "ciline":[<suboptions>];
// "yvar":{<a level's suboptions, _dash_gbar_levelopts>}; "bargap":#;
// "outergap", "intensity" and "lintensity": ["abs",#] | ["mul",#];
// "cilevel":#; "pcycle":#.  A dot graph's own (gdot_truth.json):
// "marker":[[#, [<suboptions>]], ...] one entry a marker() typed;
// "dots", "lines" and "rectangles": [<suboptions>], those of every one
// typed; "linetype":"dot" | "line" | "rectangle" (another word is
// Stata's note, in _gb_ltnote, and the default); "ndots":# (a whole
// number); "linegap":#; "lowextension":# and "highextension":#;
// "rwidth":"<size>".  A box graph's own (the caller's key gbox or
// ghbox; box_options_truth.json): "box":[[#, [<suboptions>]], ...];
// "marker" as a dot graph's; "lines", "medline" and "medmarker":
// [<suboptions>]; "medtype":"line" | "cline" | "marker" (another word is
// Stata's note and the default); "alsize":# and "capsize":# (another
// word is Stata's note and the default); boxgap() as "bargap".  Sets
// _gb_osort0, a sort() variable of yvaroptions().
void _dash_gbar_values()
{
    string scalar nm, tx, q, bars, bl, ci, yv, rest, a, b, sj, mk, lt
    string scalar bx, bln, mdl, mdm, mdt
    string rowvector look
    real scalar   i, n, cp, v, isbox

    _dash_gbar_fail(0, "")
    q = char(34)
    st_local("_gb_osort0", "")
    st_local("_gb_vjson", "{}")
    st_local("_gb_ltnote", "")
    n = strtoreal(st_local("_gb_nval"))
    bars = bl = ci = yv = rest = mk = lt = ""
    bx = bln = mdl = mdm = mdt = ""
    isbox = st_local("key") == "gbox" | st_local("key") == "ghbox"
    look = ("", "", "")
    for (i = 1; i <= n; i++) {
        nm = st_local("_gb_vname" + strofreal(i))
        tx = st_local("_gb_vtext" + strofreal(i))
        _dash_comma_pos(tx, "_gb_cp")
        cp = strtoreal(st_local("_gb_cp"))
        a = strtrim(cp ? substr(tx, 1, cp - 1) : tx)
        b = cp ? substr(tx, cp + 1, .) : ""
        if (nm == "bar") {
            v = strtoreal(a)
            if (v >= . | v < 1 | v != floor(v)) {
                _dash_gbar_fail(198, "option bar() incorrectly specified")
                return
            }
            sj = _dash_gbar_subs(b, "bar")
            if (st_local("_gb_rc") != "0") return
            bars = bars + (bars == "" ? "" : ",") + "[" + strofreal(v) + "," + sj + "]"
        }
        else if (nm == "blabel") {
            sj = _dash_gbar_subs(b, "blabel")
            if (st_local("_gb_rc") != "0") return
            bl = "[" + q + _dash_json_escape(a) + q + "," + sj + "]"
        }
        else if (nm == "ciline") {
            ci = _dash_gbar_subs(tx, "ciline")
            if (st_local("_gb_rc") != "0") return
        }
        else if (nm == "yvaroptions") {
            sj = _dash_gbar_levelopts(tx, 0, 1)
            if (st_local("_gb_rc") != "0") return
            yv = yv + sj
        }
        else if (nm == "pcycle") {
            // Refused or noted by the graph-wide option; kept when a number.
            if (strtoreal(strtrim(tx)) < .) rest = rest + "," + q + nm + q + ":" + _dash_json_number(strtoreal(strtrim(tx)))
        }
        else if (isbox & nm == "box") {
            v = strtoreal(a)
            if (v >= . | v < 1 | v != floor(v)) {
                _dash_gbar_fail(198, "invalid bar number, " + substr(a, 1, 80))
                return
            }
            sj = _dash_gbar_subs(b, "gbox.box")
            if (st_local("_gb_rc") != "0") return
            bx = bx + (bx == "" ? "" : ",") + "[" + strofreal(v) + "," + sj + "]"
        }
        else if (isbox & (nm == "lines" | nm == "line" | nm == "medline" | nm == "medmarker")) {
            sj = _dash_gbar_subs(tx, "gbox." + (nm == "line" ? "lines" : nm))
            if (st_local("_gb_rc") != "0") return
            sj = substr(sj, 2, strlen(sj) - 2)
            if (sj == "") continue
            if (nm == "medline") mdl = mdl + (mdl == "" ? "" : ",") + sj
            else if (nm == "medmarker") mdm = mdm + (mdm == "" ? "" : ",") + sj
            else bln = bln + (bln == "" ? "" : ",") + sj
        }
        else if (nm == "medtype") {
            mdt = strtrim(tx)
            if (mdt != "line" & mdt != "cline" & mdt != "marker") {
                _dash_say("txt", "(note:  named style ", mdt, " not found in class medtypestyle, default attributes used)")
                mdt = ""
            }
        }
        else if (nm == "alsize" | nm == "capsize") {
            v = strtoreal(strtrim(tx))
            if (v >= .) _dash_say("txt", "(note:  named style ", strtrim(tx), " not found in class relsize, default attributes used)")
            else rest = rest + "," + q + nm + q + ":" + _dash_json_number(v)
        }
        else if (isbox & (nm == "boxgap" | nm == "bargap")) {
            v = strtoreal(strtrim(tx))
            if (v >= .) _dash_say("txt", "(note:  named style ", strtrim(tx), " not found in class relsize, default attributes used)")
            else rest = rest + "," + q + "bargap" + q + ":" + _dash_json_number(v)
        }
        else if (isbox & (nm == "outergap" | nm == "intensity" | nm == "lintensity")) {
            // A word that is no amount is Stata's note and the default.
            a = strtrim(tx)
            if (strtoreal(substr(a, 1, 1) == "*" ? substr(a, 2, .) : a) >= .) {
                _dash_say("txt", "(note:  named style ", a, " not found in class " + (nm == "outergap" ? "relsize" : "intensity") + ", default attributes used)")
                continue
            }
            sj = _dash_gbar_amount(tx, nm)
            rest = rest + "," + q + nm + q + ":" + sj
        }
        else if (nm == "bargap" | nm == "cilevel") {
            v = strtoreal(strtrim(tx))
            if (v >= .) {
                _dash_gbar_fail(198, "option " + nm + "() incorrectly specified")
                return
            }
            rest = rest + "," + q + nm + q + ":" + _dash_json_number(v)
        }
        else if (nm == "outergap" | nm == "intensity" | nm == "lintensity") {
            sj = _dash_gbar_amount(tx, nm)
            if (st_local("_gb_rc") != "0") return
            rest = rest + "," + q + nm + q + ":" + sj
        }
        else if (nm == "marker") {
            v = strtoreal(a)
            if (v >= . | v < 1 | v != floor(v)) {
                _dash_gbar_fail(198, "invalid marker number, " + substr(a, 1, 80))
                return
            }
            sj = _dash_gbar_subs(b, isbox ? "gbox.marker" : "gdot.marker")
            if (st_local("_gb_rc") != "0") return
            mk = mk + (mk == "" ? "" : ",") + "[" + strofreal(v) + "," + sj + "]"
        }
        else if (nm == "dots" | nm == "lines" | nm == "rectangles") {
            sj = _dash_gbar_subs(tx, "gdot." + nm)
            if (st_local("_gb_rc") != "0") return
            v = nm == "dots" ? 1 : (nm == "lines" ? 2 : 3)
            sj = substr(sj, 2, strlen(sj) - 2)
            if (sj != "") look[v] = look[v] + (look[v] == "" ? "" : ",") + sj
        }
        else if (nm == "linetype") {
            lt = strtrim(tx)
            if (lt != "dot" & lt != "line" & lt != "rectangle") {
                st_local("_gb_ltnote", lt)
                lt = ""
            }
        }
        else if (nm == "ndots" | nm == "lowextension" | nm == "highextension") {
            v = strtoreal(strtrim(tx))
            if (v >= . | (nm == "ndots" & v != floor(v))) {
                _dash_gbar_fail(198, "option " + nm + "() not allowed")
                return
            }
            rest = rest + "," + q + nm + q + ":" + _dash_json_number(v)
        }
        else if (nm == "linegap") {
            v = strtoreal(strtrim(tx))
            if (v >= .) {
                _dash_gbar_fail(198, "linegap() invalid")
                return
            }
            rest = rest + "," + q + nm + q + ":" + _dash_json_number(v)
        }
        else if (nm == "rwidth") rest = rest + "," + q + nm + q + ":" + q + _dash_json_escape(strtrim(tx)) + q
    }
    if (mk != "") rest = rest + "," + q + "marker" + q + ":[" + mk + "]"
    if (bx != "") rest = rest + "," + q + "box" + q + ":[" + bx + "]"
    if (bln != "") rest = rest + "," + q + "lines" + q + ":[" + bln + "]"
    if (mdl != "") rest = rest + "," + q + "medline" + q + ":[" + mdl + "]"
    if (mdm != "") rest = rest + "," + q + "medmarker" + q + ":[" + mdm + "]"
    if (mdt != "") rest = rest + "," + q + "medtype" + q + ":" + q + mdt + q
    if (lt != "") rest = rest + "," + q + "linetype" + q + ":" + q + lt + q
    if (look[1] != "") rest = rest + "," + q + "dots" + q + ":[" + look[1] + "]"
    if (look[2] != "") rest = rest + "," + q + "lines" + q + ":[" + look[2] + "]"
    if (look[3] != "") rest = rest + "," + q + "rectangles" + q + ":[" + look[3] + "]"
    if (bars != "") rest = rest + "," + q + "bar" + q + ":[" + bars + "]"
    if (bl != "") rest = rest + "," + q + "blabel" + q + ":" + bl
    if (ci != "") rest = rest + "," + q + "ciline" + q + ":" + ci
    if (yv != "") rest = rest + "," + q + "yvar" + q + ":{" + substr(yv, 2, .) + "}"
    st_local("_gb_vjson", "{" + substr(rest, 2, .) + "}")
}

// _dash_gbar_over(text, k) -- one over(): varname [, suboptions].  Sets
// _gb_ovar<k> (the variable, written out; empty for an over() that names
// none, which Stata takes and ignores), _gb_osort<k> (a sort() variable
// to send with the data) and _gb_ojson<k>, the level as the plot holds
// it: ["<var>",{"ttl":"<variable label>","lab":{"<value>":"<label>"},
// "sort":{"by":"var","var":"v"} | {"by":"st","st":"<stat>","var":"v"} |
// {"by":"index","k":#},"desc":true,"rev":true,"relab":{"<#>":"<text>"},
// "gap":["mul",#] | ["abs",#], ...}], the suboptions as
// _dash_gbar_levelopts writes them.
void _dash_gbar_over(string scalar text, real scalar k)
{
    string scalar    vpart, sub, var, js, lab, sj, q
    real scalar      ix, i, j
    real colvector   vals
    string colvector txts

    _dash_gbar_fail(0, "")
    q = char(34)
    st_local("_gb_ovar" + strofreal(k), "")
    st_local("_gb_osort" + strofreal(k), "")
    st_local("_gb_ojson" + strofreal(k), "")
    _dash_comma_pos(text, "_gb_cp")
    i = strtoreal(st_local("_gb_cp"))
    vpart = strtrim(i ? substr(text, 1, i - 1) : text)
    sub   = i ? substr(text, i + 1, .) : ""
    if (vpart == "") return
    if (cols(tokens(vpart)) > 1) {
        _dash_gbar_fail(103, "too many variables specified")
        return
    }
    ix = ustrregexm(vpart, "^[A-Za-z_][A-Za-z0-9_~]*$") ? _st_varindex(vpart, 1) : .
    if (ix >= .) {
        _dash_gbar_fail(111, "variable " + vpart + " not found")
        return
    }
    var = st_varname(ix)
    js = q + "ttl" + q + ":" + q + _dash_json_escape(st_varlabel(ix) != "" ? st_varlabel(ix) : var) + q
    if (st_isnumvar(ix)) {
        lab = st_varvaluelabel(ix)
        if (lab != "") {
            if (st_vlexists(lab)) {
                st_vlload(lab, vals, txts)
                sj = ""
                for (j = 1; j <= rows(vals); j++) {
                    if (vals[j] >= .) continue
                    sj = sj + (sj == "" ? "" : ",") + q + strofreal(vals[j], "%18.0g") + q + ":" + q + _dash_json_escape(txts[j]) + q
                }
                js = js + "," + q + "lab" + q + ":{" + sj + "}"
            }
        }
    }
    sj = _dash_gbar_levelopts(sub, k, 0)
    if (st_local("_gb_rc") != "0") return
    js = js + sj
    st_local("_gb_ovar" + strofreal(k), var)
    st_local("_gb_ojson" + strofreal(k), "[" + q + var + q + ",{" + js + "}]")
}

// _dash_gbar_plot(key) -- the one plot of a bar graph, from the caller's
// locals: _gb_ny with _gb_ystat<i>, _gb_yvar<i>, _gb_yname<i> (the y
// variables written out), _gb_nover with _gb_ovar<k>, _gb_osort<k>,
// _gb_ojson<k>, _gb_flags, _gb_wtype, _gb_wexp, _gb_nval with
// _gb_vname<k>, _gb_vtext<k>.  Sets _gb_plot: {"type":"<key>",
// "yvar":"<first y variable>","xvar":"","options":{"gb_stats":[[stat,
// var, name= target], ...],"gb_over":[<level>, ...] (the first typed
// first: Stata's innermost),"gb_flags":{"<word>":true},"gb_look":
// {"<option>":["<text>", ...]},"gb_opts":{<_dash_gbar_values>},
// "gb_labels":{"<y variable>":"<label>"},
// "gb_formats":{"<variable>":"<format>"},"gb_types":{"<variable>":
// "<storage type>"},"weight":"<type>","wexp":"<expression>"}}, the
// weight under twoway's two keys; and _gb_vars, every variable the plot
// reads.
void _dash_gbar_plot(string scalar key)
{
    string rowvector vars, flags, names, seen
    string scalar    q, js, a, b, c, d, v, nm
    real scalar      i, j, n, ix

    q = char(34)
    vars = J(1, 0, "")
    n = strtoreal(st_local("_gb_ny"))
    a = ""
    b = ""
    for (i = 1; i <= n; i++) {
        v = st_local("_gb_yvar" + strofreal(i))
        a = a + (i > 1 ? "," : "") + "[" + q + st_local("_gb_ystat" + strofreal(i)) + q + "," + q + v + q + "," + q + st_local("_gb_yname" + strofreal(i)) + q + "]"
        if (v != "" & !anyof(vars, v)) {
            vars = vars, v
            ix = _st_varindex(v, 0)
            b = b + (b == "" ? "" : ",") + q + v + q + ":" + q + _dash_json_escape(st_varlabel(ix)) + q
        }
    }
    js = q + "gb_stats" + q + ":[" + a + "]"
    n = strtoreal(st_local("_gb_nover"))
    a = ""
    for (i = 1; i <= n; i++) {
        v = st_local("_gb_ovar" + strofreal(i))
        if (v == "") continue
        a = a + (a == "" ? "" : ",") + st_local("_gb_ojson" + strofreal(i))
        if (!anyof(vars, v)) vars = vars, v
        v = st_local("_gb_osort" + strofreal(i))
        if (v != "" & !anyof(vars, v)) vars = vars, v
    }
    js = js + "," + q + "gb_over" + q + ":[" + a + "]"
    flags = tokens(st_local("_gb_flags"))
    a = ""
    for (i = 1; i <= cols(flags); i++) a = a + (i > 1 ? "," : "") + q + flags[i] + q + ":true"
    js = js + "," + q + "gb_flags" + q + ":{" + a + "}"
    n = strtoreal(st_local("_gb_nval"))
    names = J(1, 0, "")
    for (i = 1; i <= n; i++) {
        nm = st_local("_gb_vname" + strofreal(i))
        if (!anyof(names, nm)) names = names, nm
    }
    a = ""
    for (j = 1; j <= cols(names); j++) {
        c = ""
        for (i = 1; i <= n; i++) {
            if (st_local("_gb_vname" + strofreal(i)) != names[j]) continue
            c = c + (c == "" ? "" : ",") + q + _dash_json_escape(st_local("_gb_vtext" + strofreal(i))) + q
        }
        a = a + (j > 1 ? "," : "") + q + names[j] + q + ":[" + c + "]"
    }
    js = js + "," + q + "gb_look" + q + ":{" + a + "}"
    js = js + "," + q + "gb_opts" + q + ":" + (st_local("_gb_vjson") == "" ? "{}" : st_local("_gb_vjson"))
    v = st_local("_gb_osort0")
    if (v != "" & !anyof(vars, v)) vars = vars, v
    js = js + "," + q + "gb_labels" + q + ":{" + b + "}"
    c = ""
    d = ""
    seen = J(1, 0, "")
    for (i = 1; i <= cols(vars); i++) {
        ix = _st_varindex(vars[i], 0)
        if (ix >= . | anyof(seen, vars[i])) continue
        seen = seen, vars[i]
        c = c + (c == "" ? "" : ",") + q + vars[i] + q + ":" + q + _dash_json_escape(st_varformat(ix)) + q
        d = d + (d == "" ? "" : ",") + q + vars[i] + q + ":" + q + st_vartype(ix) + q
    }
    js = js + "," + q + "gb_formats" + q + ":{" + c + "}," + q + "gb_types" + q + ":{" + d + "}"
    if (st_local("_gb_wtype") != "") {
        js = js + "," + q + "weight" + q + ":" + q + st_local("_gb_wtype") + q + "," + q + "wexp" + q + ":" + q + _dash_json_escape(st_local("_gb_wexp")) + q
        v = st_local("_gb_wexp")
        if (ustrregexm(v, "^[A-Za-z_][A-Za-z0-9_]*$")) {
            if (_st_varindex(v, 0) < . & !anyof(vars, v)) vars = vars, v
        }
    }
    st_local("_gb_plot", "{" + q + "type" + q + ":" + q + key + q + "," + q + "yvar" + q + ":" + q + st_local("_gb_yvar1") + q + "," + q + "xvar" + q + ":" + q + q + "," + q + "options" + q + ":{" + js + "}}")
    st_local("_gb_vars", invtokens(vars))
}

// ----------------------------------------------------------------
// graph pie (WP-53 PE-3)
// ----------------------------------------------------------------
// _dash_gpie_vars(text) -- the variables of a graph pie command as typed,
// the weight taken off (_dash_gbar_weight): sets _gp_list, for -unab-.
// A word in parentheses is no statistic here: Stata reads it as a
// variable ("variable mean not found", r(111); measured, er-pie-stat).
void _dash_gpie_vars(string scalar text)
{
    string scalar t

    _dash_gbar_fail(0, "")
    t = _dash_gbar_weight(text)
    st_local("_gp_list", t)
    if (ustrregexm(t, "\(([^()]*)\)")) {
        _dash_gbar_fail(111, "variable " + (cols(tokens(ustrregexs(1))) ? tokens(ustrregexs(1))[1] : "") + " not found")
        return
    }
    if (strpos(t, "(") | strpos(t, ")")) _dash_gbar_fail(198, "parentheses do not balance")
}

// _dash_gpie_sums(vars, overs, touse, wvar) -- the least and the
// greatest of a pie's slice sums over the rows touse marks: one slice a
// variable of vars, or a combination of the overs' values with the sum
// of the one variable (its frequency when vars is empty), each row
// weighted by wvar when one is named.  Sets _gp_min and _gp_max ("." for
// no slice).  Stata refuses a negative sum and draws nothing when no sum
// is positive (measured, wp53_command_words_truth.json).
void _dash_gpie_sums(string scalar vars, string scalar overs,
                     string scalar touse, string scalar wvar)
{
    string rowvector vs, os
    real matrix      X, O
    real colvector   w, x, ok
    string colvector S
    real scalar      j, i, lo, hi, v
    transmorphic     A
    string scalar    key

    vs = tokens(vars)
    os = tokens(overs)
    lo = .
    hi = .
    w = wvar == "" ? J(0, 1, .) : st_data(., wvar, touse)
    if (!cols(os)) {
        if (cols(vs)) X = st_data(., vs, touse)
        for (j = 1; j <= cols(vs); j++) {
            x  = X[., j]
            ok = x :< .
            v  = rows(w) ? sum(select(x :* w, ok)) : sum(select(x, ok))
            if (!any(ok)) v = 0
            lo = lo >= . ? v : min((lo, v))
            hi = hi >= . ? v : max((hi, v))
        }
    }
    else {
        x = cols(vs) ? st_data(., vs[1], touse) : J(0, 1, .)
        A = asarray_create()
        asarray_notfound(A, 0)
        // A string over() variable is read by its text.
        S = J(st_nobs() ? sum(st_data(., touse) :!= 0) : 0, 1, "")
        for (j = 1; j <= cols(os); j++) {
            if (st_isstrvar(os[j])) S = S :+ char(31) :+ st_sdata(., os[j], touse)
            else {
                O = st_data(., os[j], touse)
                S = S :+ char(31) :+ strofreal(O, "%21.0g")
            }
        }
        for (i = 1; i <= rows(S); i++) {
            v = rows(x) ? x[i] : 1
            if (v >= .) v = 0
            key = S[i]
            asarray(A, key, asarray(A, key) + v * (rows(w) ? w[i] : 1))
        }
        S = asarray_keys(A)
        for (i = 1; i <= rows(S); i++) {
            v  = asarray(A, S[i])
            lo = lo >= . ? v : min((lo, v))
            hi = hi >= . ? v : max((hi, v))
        }
    }
    st_local("_gp_min", strofreal(lo, "%21.0g"))
    st_local("_gp_max", strofreal(hi, "%21.0g"))
    st_local("_gp_nsl", strofreal(cols(os) ? rows(S) : cols(vs)))
}

// _dash_gpie_words(text) -- the words of a pie option's value, a quoted
// text one word with its quotes kept (tokens() drops them), so a text is
// told from a number and from a word.
string rowvector _dash_gpie_words(string scalar text)
{
    transmorphic t

    t = tokeninit(" ", "", (char(34) + char(34), "`" + char(34) + char(34) + "'"))
    tokenset(t, text)
    return(tokengetall(t))
}

// _dash_gpie_values() -- a pie's options with a value (WP-53 PO-1), read
// from _gb_vname<k> and _gb_vtext<k> as Stata reads them (measured
// 09dec2026; _gp_nsl is the number of slices, set by _dash_gpie_sums).
// Sets _gp_xjson, the text that follows the plot's first value keys:
//   ,"pie":[[#,[<suboptions>]], ...]     pie(numlist | _all, explode
//       explode(size) color()): one entry a slice's drawn place, 0 for
//       _all; a place beyond the slices is Stata's note and no entry
//   ,"plabel":[[#,"sum"|"percent"|"name"|"text",[<texts>],[<suboptions>]], ...]
//       plabel(# | _all sum | percent | name | "text" ...): 0 for _all
//   ,"ptext":[[[[#a,#r,[<texts>]], ...],[<suboptions>]], ...]
//       ptext(#a #r "text" ... [#a #r "text" ...]): a point with no
//       quoted text, and whatever follows it, draws nothing, as in Stata
//   ,"line":[<suboptions>]   ,"intensity":["abs"|"mul",#]   ,"pcycle":#
// Stata's refusals through _dash_gbar_fail, its notes through _dash_say.
void _dash_gpie_values()
{
    string scalar    nm, tx, q, a, b, sj, pies, labs, txts, lines, rest
    string scalar    w, ty, tl, pts, one, arg
    string rowvector toks, sizes
    real rowvector   nums
    real scalar      i, j, k, n, cp, v, nsl, isq, bad, lo, hi, has

    _dash_gbar_fail(0, "")
    q = char(34)
    st_local("_gp_xjson", "")
    n = strtoreal(st_local("_gb_nval"))
    nsl = strtoreal(st_local("_gp_nsl"))
    sizes = ("zero", "minuscule", "quarter_tiny", "third_tiny", "half_tiny", "tiny", "vsmall", "small", "medsmall", "medium", "medlarge", "large", "vlarge", "huge", "vhuge", "default")
    pies = labs = txts = lines = rest = ""
    for (i = 1; i <= n; i++) {
        nm = st_local("_gb_vname" + strofreal(i))
        tx = st_local("_gb_vtext" + strofreal(i))
        if (nm != "pie" & nm != "plabel" & nm != "ptext" & nm != "line" & nm != "intensity" & nm != "pcycle") continue
        _dash_comma_pos(tx, "_gb_cp")
        cp = strtoreal(st_local("_gb_cp"))
        a = strtrim(cp ? substr(tx, 1, cp - 1) : tx)
        b = cp ? substr(tx, cp + 1, .) : ""
        if (nm == "pie") {
            nums = J(1, 0, .)
            toks = _dash_gpie_words(a)
            bad = !cols(toks)
            if (a == "_all") nums = 0
            else {
                for (j = 1; j <= cols(toks) & !bad; j++) {
                    if (ustrregexm(toks[j], "^([0-9]+)/([0-9]+)$")) {
                        lo = strtoreal(ustrregexs(1))
                        hi = strtoreal(ustrregexs(2))
                        if (lo < 1 | hi < lo | hi - lo > 100000) bad = 1
                        else nums = nums, (lo..hi)
                    }
                    else if (ustrregexm(toks[j], "^[0-9]+$") & strtoreal(toks[j]) >= 1) nums = nums, strtoreal(toks[j])
                    else bad = 1
                }
            }
            if (bad) {
                _dash_gbar_fail(198, "invalid wedge numbers in pie(), " + substr(a, 1, 80))
                return
            }
            sj = _dash_gbar_subs(b, "gpie.pie")
            if (st_local("_gb_rc") != "0") return
            // explode(): a size, or Stata's refusal or note for another.
            toks = _dash_gbar_words(b)
            for (j = 1; j <= cols(toks); j++) {
                if (!_dash_gbar_word(toks[j], w, arg, has)) continue
                if (w != "explode" | !has) continue
                arg = strtrim(arg)
                v = strtoreal(substr(arg, 1, 1) == "*" ? substr(arg, 2, .) : arg)
                if (v < . & v < 0) {
                    _dash_gbar_fail(121, "invalid numlist")
                    return
                }
                if (v >= . & !anyof(sizes, arg)) _dash_say("txt", "(note:  named style ", arg, " not found in class gsize, default attributes used)")
            }
            for (j = 1; j <= cols(nums); j++) {
                if (nums[j] > nsl) _dash_say("txt", "(", strofreal(nums[j]), " exceeds number of pie wedges, ignored)")
                else pies = pies + (pies == "" ? "" : ",") + "[" + strofreal(nums[j]) + "," + sj + "]"
            }
        }
        else if (nm == "plabel") {
            toks = _dash_gpie_words(a)
            w = cols(toks) ? toks[1] : ""
            k = 0
            if (w != "_all") {
                v = strtoreal(w)
                if (v < . & v < 1 & v == floor(v)) {
                    _dash_gbar_fail(198, "invalid syntax")
                    return
                }
                if (v >= . | v != floor(v)) {
                    _dash_gbar_fail(198, "invalid pie # in plabel(), " + substr(w, 1, 80))
                    return
                }
                k = v
            }
            ty = tl = ""
            if (cols(toks) >= 2) {
                isq = substr(toks[2], 1, 1) == q | substr(toks[2], 1, 2) == "`" + q
                if (isq) {
                    ty = "text"
                    for (j = 2; j <= cols(toks); j++) tl = tl + (tl == "" ? "" : ",") + q + _dash_json_escape(_dash_gbar_unquote(toks[j])) + q
                }
                else if (cols(toks) == 2 & (toks[2] == "sum" | toks[2] == "name")) ty = toks[2]
                else if (cols(toks) == 2 & strlen(toks[2]) >= 3 & toks[2] == substr("percent", 1, strlen(toks[2]))) ty = "percent"
            }
            if (ty == "") {
                _dash_gbar_fail(198, "not a plabel() type , " + substr(strtrim(substr(a, strlen(w) + 1, .)), 1, 80))
                return
            }
            sj = _dash_gbar_subs(b, "gpie.plabel")
            if (st_local("_gb_rc") != "0") return
            if (k > nsl) _dash_say("txt", "", strofreal(k), " larger than number of pie wedges, ignored")
            else labs = labs + (labs == "" ? "" : ",") + "[" + strofreal(k) + "," + q + ty + q + ",[" + tl + "]," + sj + "]"
        }
        else if (nm == "ptext") {
            toks = _dash_gpie_words(a)
            pts = ""
            j = 1
            while (j < cols(toks)) {
                if (strtoreal(toks[j]) >= .) break
                if (strtoreal(toks[j + 1]) >= .) {
                    _dash_gbar_fail(198, "invalid point, " + toks[j] + " " + substr(_dash_gbar_unquote(toks[j + 1]), 1, 80))
                    return
                }
                one = ""
                k = j + 2
                while (k <= cols(toks)) {
                    isq = substr(toks[k], 1, 1) == q | substr(toks[k], 1, 2) == "`" + q
                    if (!isq) break
                    one = one + (one == "" ? "" : ",") + q + _dash_json_escape(_dash_gbar_unquote(toks[k])) + q
                    k++
                }
                if (one == "") break
                pts = pts + (pts == "" ? "" : ",") + "[" + _dash_json_number(strtoreal(toks[j])) + "," + _dash_json_number(strtoreal(toks[j + 1])) + ",[" + one + "]]"
                j = k
            }
            sj = _dash_gbar_subs(b, "gpie.ptext")
            if (st_local("_gb_rc") != "0") return
            if (pts != "") txts = txts + (txts == "" ? "" : ",") + "[[" + pts + "]," + sj + "]"
        }
        else if (nm == "line") {
            sj = _dash_gbar_subs(tx, "gpie.line")
            if (st_local("_gb_rc") != "0") return
            sj = substr(sj, 2, strlen(sj) - 2)
            if (sj != "") lines = lines + (lines == "" ? "" : ",") + sj
        }
        else if (nm == "intensity") {
            a = strtrim(tx)
            if (strtoreal(substr(a, 1, 1) == "*" ? substr(a, 2, .) : a) >= .) {
                _dash_say("txt", "(note:  named style ", a, " not found in class intensity, default attributes used)")
                continue
            }
            rest = rest + "," + q + nm + q + ":" + _dash_gbar_amount(tx, nm)
        }
        else if (strtoreal(strtrim(tx)) < .) rest = rest + "," + q + nm + q + ":" + _dash_json_number(strtoreal(strtrim(tx)))
    }
    if (pies != "") rest = rest + "," + q + "pie" + q + ":[" + pies + "]"
    if (labs != "") rest = rest + "," + q + "plabel" + q + ":[" + labs + "]"
    if (txts != "") rest = rest + "," + q + "ptext" + q + ":[" + txts + "]"
    if (lines != "") rest = rest + "," + q + "line" + q + ":[" + lines + "]"
    st_local("_gp_xjson", rest)
}

end
