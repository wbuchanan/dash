*! dash_extra.mata  v0.8.0
*! Mata utilities for the graph types Stata does not have (hexbin and
*! its other word sunflower, heatmap, ridgeline, violin, ellipse, strip,
*! stackarea, streamgraph, donut, radialbar, treemap, waterfall,
*! candlestick, parallel; WP-59, TR-59.1).  The twoway commands' library
*! is dash_parse.mata, the graph families' dash_graph.mata, the command
*! forms' dash_cmd.mata.
*!
*! dash.ado loads this file beside the other three, and
*! _dash_require_extra_mata (_dash_extra.ado) checks it at the entry to
*! _dash_extra and repairs it.  dash's own repair drops every _dash_*()
*! function, so every function defined here begins _dash_.
*!
*! Public API: the functions _dash_extra.ado calls, which with the two
*! of dash_graph.mata it calls are the list _dash_require_extra_mata
*! checks (`_needed' in _dash_extra.ado).
*!
*!   _dash_extra_known(key)
*!       1 for the key of a first word whose entry program is
*!       _dash_extra.
*!   _dash_extra_type(key)
*!       the type a key draws: itself, and hexbin for sunflower.
*!   _dash_extra_num(x)
*!       a number as the text a plot's options carry.
*!   _dash_extra_plot(type, yvar, xvar, pairs, vars)
*!       one plot's JSON object and the variables it needs.
*!   _dash_extra_hexcount(yvar, xvar, touse, wvar, fw, size, asp, flat, mincount)
*!       the hexagons dash hexbin draws and the largest count in one.

version 19

local _dash_extra_strict = c(matastrict)
mata:
mata set matastrict on

// _dash_extra_known(key) -- 1 when key is the key of a row of the table
// of first words (_dash_first_words(), dash_parse.mata) whose entry
// program is _dash_extra, routed or not; else 0.  The table is the one
// list of these types' words.
real scalar _dash_extra_known(string scalar key)
{
    string matrix t

    if (key == "") return(0)
    t = _dash_first_words()
    return(any((t[., 5] :== key) :& (t[., 6] :== "_dash_extra")))
}

// _dash_extra_type(key) -- the type a key draws.  Every key is its own
// type but sunflower, which is hexbin's other word (ruled 24nov2026):
// one grammar, one mapper.
string scalar _dash_extra_type(string scalar key)
{
    return(key == "sunflower" ? "hexbin" : key)
}

// _dash_extra_num(x) -- a number as the text a plot's options carry it
// in: every digit of the double, no blanks ("" for missing).
string scalar _dash_extra_num(real scalar x)
{
    return(x >= . ? "" : strtrim(strofreal(x, "%21.0g")))
}

// _dash_extra_plot(type, yvar, xvar, pairs, vars) -- one plot's JSON
// object for a type of this file, and the variables it needs: sets the
// caller's locals _ex_plot and _ex_vars.  pairs is (name, value, name,
// value, ...), each value a text written as a JSON string; a pair whose
// value is "" is left out.  vars is the list of variables to export
// beside yvar and xvar; a name that is no variable is left out, and none
// is named twice.  A pair named zvar is the plot's zvar too (the key the
// renderer reads a third variable of a layer's rows from).
void _dash_extra_plot(string scalar type, string scalar yvar, string scalar xvar, string rowvector pairs, string scalar vars)
{
    string scalar    q, js, z
    string rowvector all, seen
    real scalar      i

    q  = char(34)
    js = ""
    z  = ""
    for (i = 1; i + 1 <= cols(pairs); i = i + 2) {
        if (pairs[i + 1] == "") continue
        if (pairs[i] == "zvar") z = "," + q + "zvar" + q + ":" + q + pairs[i + 1] + q
        js = js + (js == "" ? "" : ",") + q + pairs[i] + q + ":" + q + _dash_json_escape(pairs[i + 1]) + q
    }
    all  = tokens(yvar + " " + xvar + " " + vars)
    seen = J(1, 0, "")
    for (i = 1; i <= cols(all); i++) {
        if (_st_varindex(all[i], 0) >= . | anyof(seen, all[i])) continue
        seen = seen, all[i]
    }
    st_local("_ex_plot", "{" + q + "type" + q + ":" + q + type + q + "," + q + "yvar" + q + ":" + q + yvar + q + "," + q + "xvar" + q + ":" + q + xvar + q + z + "," + q + "options" + q + ":{" + js + "}}")
    st_local("_ex_vars", invtokens(seen))
}

// _dash_extra_hexcount(yvar, xvar, touse, wvar, size, asp, flat, mincount)
// -- the hexagons dash hexbin draws, counted as the page counts them
// (dash_x_hexbin and dash_x_hex_of, dash_render_filters.py: Bokeh's
// cartesian_to_axial and its rounding): sets the caller's locals
// _ex_nbins (the hexagons drawn) and _ex_max (the largest count in
// one).  A hexagon's count is its rows, or under an fweight (wvar named
// and fw 1) their weights' sum; one under mincount is not drawn.
void _dash_extra_hexcount(string scalar yvar, string scalar xvar, string scalar touse, string scalar wvar, real scalar fw, real scalar size, real scalar asp, real scalar flat, real scalar mincount)
{
    real matrix    d, qr, u
    real colvector a, b, q, r, rx, ry, rz, dx, dy, dz, first, w, cnt
    real scalar    i, j, s3, n

    d = st_data(., (xvar, yvar), touse)
    w = (wvar != "" & fw) ? st_data(., wvar, touse) : J(rows(d), 1, 1)
    st_local("_ex_nbins", "0")
    st_local("_ex_max", "0")
    if (rows(d) == 0) return
    s3 = sqrt(3)
    a  = d[., 1] :/ size :* (flat ? 1 : asp)
    b  = -d[., 2] :/ size :/ (flat ? asp : 1)
    q  = flat ? (2 / 3) :* a : (s3 / 3) :* a :- b :/ 3
    r  = flat ? -a :/ 3 :+ (s3 / 3) :* b : (2 / 3) :* b
    rx = round(q)
    rz = round(r)
    ry = round(-q :- r)
    dx = abs(rx :- q)
    dy = abs(ry :+ q :+ r)
    dz = abs(rz :- r)
    first = (dx :> dy) :& (dx :> dz)
    qr = (first :* (-(ry :+ rz)) :+ (!first) :* rx, ((!first) :& !(dy :> dz)) :* (-(rx :+ ry)) :+ (first :| (dy :> dz)) :* rz)
    u   = uniqrows(qr)
    cnt = J(rows(u), 1, 0)
    // (Sorted, the rows of one hexagon are together.)
    qr  = sort((qr, w), (1, 2))
    j   = 1
    for (i = 1; i <= rows(qr); i++) {
        while (u[j, 1] != qr[i, 1] | u[j, 2] != qr[i, 2]) j++
        cnt[j] = cnt[j] + qr[i, 3]
    }
    n = sum(cnt :>= mincount)
    st_local("_ex_nbins", strofreal(n))
    st_local("_ex_max", n ? _dash_extra_num(max(select(cnt, cnt :>= mincount))) : "0")
}

end
mata: mata set matastrict `_dash_extra_strict'
