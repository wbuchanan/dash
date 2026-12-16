*! dash_extra.mata  v0.11.0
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
*!   _dash_extra_levels(over, touse, keepmiss, sortvar, stat, desc)
*!       the groups over()'s variable makes, their order and labels.
*!   _dash_extra_axis_text(rest, letter, ticks, rev, titlevar)
*!       a group axis's labels and an axis's title, unless typed.
*!   _dash_net_build(lf, fromv, tov, ev, lmem, nf, idv, nv, adjvars, touse, directed)
*!       dash network's node and link tables, filed beside the graph.
*!   _dash_extra_far(seg, edges)
*!       the text before a dash network's comma, parted unread.
*!   _dash_extra_table(base)
*!       marks a plot as one whose table is filed beside the graph.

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

// _dash_extra_levels(over, touse, keepmiss, sortvar, stat, desc) -- the
// groups over()'s variable makes of the rows touse keeps, for a type
// that draws one shape a group (ridgeline, violin).  Sets the caller's
// locals _ex_olevels (the distinct values in order, parted by tabs: a
// number with every digit, a string as it is), _ex_olabels (their
// texts: a value label's, else the number in the variable's format),
// _ex_otype (num or str), _ex_omiss (1 when keepmiss and a row has no
// value: the page draws those rows as a last group ".") and _ex_nlev
// (the groups drawn).  With sortvar the levels are in the order of stat
// (mean or median) of sortvar's values in each, least first, a level
// with none last; desc reverses the order.  A tab in a text is written
// as a blank.
void _dash_extra_levels(string scalar over, string scalar touse, real scalar keepmiss, string scalar sortvar, string scalar stat, real scalar desc)
{
    real colvector   nv, lev, y, s, o, at, part
    string colvector sv, slev, texts, labels
    string scalar    vl
    real scalar      isstr, k, i, nmiss

    isstr = st_isstrvar(over)
    if (isstr) {
        sv    = st_sdata(., over, touse)
        nmiss = sum(sv :== "")
        slev  = (nmiss < rows(sv) ? uniqrows(select(sv, sv :!= "")) : J(0, 1, ""))
        k     = rows(slev)
        texts = labels = slev
    }
    else {
        nv    = st_data(., over, touse)
        nmiss = sum(nv :>= .)
        lev   = (nmiss < rows(nv) ? uniqrows(select(nv, nv :< .)) : J(0, 1, .))
        k     = rows(lev)
        texts = labels = J(k, 1, "")
        vl    = st_varvaluelabel(over)
        for (i = 1; i <= k; i++) {
            texts[i]  = _dash_extra_num(lev[i])
            labels[i] = strtrim(strofreal(lev[i], st_varformat(over)))
        }
        if (vl != "") {
            if (st_vlexists(vl) & k) {
                slev = st_vlmap(vl, lev)
                for (i = 1; i <= k; i++) if (slev[i] != "") labels[i] = slev[i]
            }
        }
    }
    o = (k ? (1::k) : J(0, 1, .))
    if (sortvar != "" & k) {
        y = st_data(., sortvar, touse)
        s = J(k, 1, .)
        for (i = 1; i <= k; i++) {
            at   = (isstr ? (sv :== slev[i]) : (nv :== lev[i])) :& (y :< .)
            if (!any(at)) continue
            part = sort(select(y, at), 1)
            if (stat == "median") s[i] = (mod(rows(part), 2) ? part[(rows(part) + 1) / 2] : (part[rows(part) / 2] + part[rows(part) / 2 + 1]) / 2)
            else s[i] = mean(part)
        }
        o = order((s, (1::k)), (1, 2))
    }
    if (desc & k) o = o[k::1]
    texts  = texts[o]
    labels = subinstr(labels[o], char(9), " ")
    st_local("_ex_olevels", k ? invtokens(texts', char(9)) : "")
    st_local("_ex_olabels", k ? invtokens(labels', char(9)) : "")
    st_local("_ex_otype", isstr ? "str" : "num")
    st_local("_ex_omiss", strofreal(keepmiss & nmiss > 0))
    st_local("_ex_nlev", strofreal(k + (keepmiss & nmiss > 0)))
}

// _dash_extra_axis_text(rest, letter, ticks, rev, titlevar) -- the
// options rest with the labels and the title of the axis letter ("x" or
// "y") of a type whose groups stand at 1, 2, ... along it.  ticks: the
// groups' labels in order, parted by tabs ("" writes no labels); rev: the
// first group at the highest place.  An xlabel() or ylabel() of them is
// added unless rest holds one, and the axis's title -- titlevar's
// variable label, else its name, none for "" -- unless rest holds one.
// A double quote in a text is written as an apostrophe.
string scalar _dash_extra_axis_text(string scalar rest, string scalar letter, string scalar ticks, real scalar rev, string scalar titlevar)
{
    string scalar    out, lab, text, q
    string rowvector t
    real scalar      i, k

    q   = char(34)
    out = rest
    if (ticks != "" & !ustrregexm(rest, "(^|[ ,])" + letter + "lab(e|el)?\(")) {
        t   = ustrsplit(ticks, char(9))
        k   = cols(t)
        lab = ""
        for (i = 1; i <= k; i++) {
            lab = lab + " " + strofreal(rev ? k - i + 1 : i) + " " + q + subinstr(t[i], q, "'") + q
        }
        out = out + " " + letter + "label(" + lab + (letter == "y" ? ", angle(horizontal)" : "") + ")"
    }
    if (!ustrregexm(rest, "(^|[ ,])" + letter + "ti(t|tl|tle)?\(")) {
        text = ""
        if (titlevar != "") text = (st_varlabel(titlevar) != "" ? st_varlabel(titlevar) : titlevar)
        out = out + " " + letter + "title(" + q + subinstr(text, q, "'") + q + ")"
    }
    return(out)
}

// _dash_net_ids(v) -- variable v of the current frame as node ids: a
// string variable's values; a numeric variable's as the text of the
// number, every digit, and "" for a missing value.
string colvector _dash_net_ids(string scalar v)
{
    real colvector   x
    string colvector s

    if (st_isstrvar(v)) return(st_sdata(., v))
    x = st_data(., v)
    s = strtrim(strofreal(x, "%21.0g"))
    if (rows(x)) s = s :* (x :< .)
    return(s)
}

// _dash_net_text(v) -- variable v of the current frame as the text a
// reader sees: a string variable's values; a numeric variable's value
// labels, and where it has none the number in the variable's format
// ("" for a missing value with no label).
string colvector _dash_net_text(string scalar v)
{
    real colvector   x, k
    string colvector s
    string scalar    vl

    if (st_isstrvar(v)) return(st_sdata(., v))
    x  = st_data(., v)
    s  = J(rows(x), 1, "")
    vl = st_varvaluelabel(v)
    if (vl != "") {
        if (st_vlexists(vl) & rows(x)) s = st_vlmap(vl, x)
    }
    k = selectindex((s :== "") :& (x :< .))
    if (rows(k)) s[k] = strtrim(strofreal(x[k], st_varformat(v)))
    return(s)
}

// _dash_net_jstr(s) -- a JSON array of strings.
string scalar _dash_net_jstr(string colvector s)
{
    string colvector t
    real scalar      i
    string scalar    q

    q = char(34)
    t = s
    for (i = 1; i <= rows(t); i++) t[i] = q + _dash_json_escape(t[i]) + q
    return("[" + (rows(t) ? invtokens(t', ",") : "") + "]")
}

// _dash_net_jnum(x [, fmt]) -- a JSON array of numbers, null for a
// missing value, written in fmt (%21.0g).  Stata writes .5 and -.5, which
// JSON does not allow, so the zero is put back.
string scalar _dash_net_jnum(real colvector x, | string scalar fmt)
{
    string colvector t
    real colvector   k

    if (!rows(x)) return("[]")
    t = strtrim(strofreal(x, args() > 1 ? fmt : "%21.0g"))
    k = selectindex(substr(t, 1, 1) :== ".")
    if (rows(k)) t[k] = "0" :+ t[k]
    k = selectindex(substr(t, 1, 2) :== "-.")
    if (rows(k)) t[k] = "-0" :+ substr(t[k], 2, .)
    k = selectindex(x :>= .)
    if (rows(k)) t[k] = J(rows(k), 1, "null")
    return("[" + invtokens(t', ",") + "]")
}

// _dash_net_in(a, b) -- for each text of a, 1 when it is among b's.
real colvector _dash_net_in(string colvector a, string colvector b)
{
    transmorphic   t
    real colvector out
    real scalar    i

    t = asarray_create()
    asarray_notfound(t, 0)
    for (i = 1; i <= rows(b); i++) asarray(t, b[i], 1)
    out = J(rows(a), 1, 0)
    for (i = 1; i <= rows(a); i++) out[i] = asarray(t, a[i])
    return(out)
}

// _dash_net_attr(v, name, keep) -- one attribute of the nodes or links,
// read from variable v of the current frame on the rows keep, as members
// of a JSON object: "<name>":[..] and, for a colour, "<name>_kind":"cat"
// (a string variable, or a numeric one with a value label: its texts) or
// "num" (its numbers).  A label is always texts; a size, a width, a
// weight and a place are numbers.  "<name>_title" is the variable's
// label, else its name.  "" for no variable (v is ".").
string scalar _dash_net_attr(string scalar v, string scalar name, real colvector keep)
{
    string scalar    q, out, title
    real scalar      cat
    string colvector lev
    real colvector   x, idx

    if (v == "." | v == "") return("")
    q     = char(34)
    title = st_varlabel(v) != "" ? st_varlabel(v) : v
    out   = "," + q + name + "_title" + q + ":" + q + _dash_json_escape(title) + q
    cat   = st_isstrvar(v)
    if (!cat & name == "color") cat = st_varvaluelabel(v) != ""
    if (name == "label") cat = 1
    if (name == "color") out = out + "," + q + "color_kind" + q + ":" + q + (cat ? "cat" : "num") + q
    if (cat & name == "color") {
        // Its levels in the order of the values (a value label's
        // numbers, a string's texts), each once.
        if (st_isstrvar(v)) lev = uniqrows(st_sdata(., v)[keep])
        else {
            x   = st_data(., v)
            idx = order(x, 1)
            lev = _dash_net_text(v)[idx]
            idx = selectindex(x[idx] :< .)
            lev = rows(idx) ? lev[idx] : J(0, 1, "")
            if (rows(keep)) lev = select(lev, _dash_net_in(lev, _dash_net_text(v)[keep]))
            if (rows(lev) > 1) lev = select(lev, (1 \ (lev[2::rows(lev)] :!= lev[1::(rows(lev) - 1)])))
        }
        lev = select(lev, lev :!= "")
        out = out + "," + q + "color_levels" + q + ":" + _dash_net_jstr(lev)
    }
    if (cat) return(out + "," + q + name + q + ":" + _dash_net_jstr(_dash_net_text(v)[keep]))
    return(out + "," + q + name + q + ":" + _dash_net_jnum(st_data(., v)[keep]))
}

// _dash_net_build(lf, fromv, tov, ev, lmem, nf, idv, nv, adjvars, touse,
// directed) -- the node table and the link table of dash network, filed
// beside the graph as its stored table (_dash_spts_add, layer 1, member
// "net"), from any of the input forms.
//   lf      the frame the link rows are in (every row of it is a link),
//           "" under adjacency
//   fromv, tov   the links' two ends there
//   ev      four words: the links' width, colour, label and weight
//           variables there, "." for none
//   lmem    1: the link rows are the rows of the data in memory that
//           touse marks, in order (their observation numbers are kept)
//   nf      the frame the node rows are in, "" for none
//   idv     the nodes' id there
//   nv      five words: the nodes' size, colour, label, x and y
//           variables (in nf; under adjacency in the data in memory),
//           "." for none
//   adjvars under adjacency, the table's variables: row i and variable i
//           are node i, a cell that is not zero and not missing a link
//           from its row's node to its variable's, weighted by its value
//           (undirected: one link a pair, the cell above the diagonal,
//           else the one below)
//   touse   the variable marking the rows of the data in memory
// Ids are compared as texts (_dash_net_ids), so the ends and the id are
// all strings or all numbers.  A link with a missing end is left out; a
// node row with a missing id is left out; an end that is no row of the
// node table is a node with no attributes, after the table's.
// Sets the caller's locals _nt_rc and _nt_msg (a refusal: "" for none),
// _nt_nn and _nt_ne (the nodes and the links).  The current frame is the
// caller's on return unless Mata stopped; the caller puts it back.
void _dash_net_build(string scalar lf, string scalar fromv, string scalar tov, string scalar ev, real scalar lmem, string scalar nf, string scalar idv, string scalar nv, string scalar adjvars, string scalar touse, real scalar directed)
{
    string scalar    cur, q, nodes, links, body
    string rowvector e, a, av
    string colvector fs, ts, fl, tl, nid, nlab, xid, xlab
    real colvector   lobs, nobs, keep, fi, ti, w, k, nkeep
    real matrix      A, U, W
    real scalar      i, n, m, nn, strs
    transmorphic     tab

    q = char(34)
    st_local("_nt_rc", "")
    st_local("_nt_msg", "")
    cur = st_framecurrent()
    e   = tokens(ev)
    a   = tokens(nv)
    nodes = ""
    links = ""
    if (adjvars != "") {
        av = tokens(adjvars)
        A  = st_data(., av, touse)
        n  = rows(A)
        if (n != cols(A)) {
            st_local("_nt_rc", "198")
            st_local("_nt_msg", "adjacency: " + strofreal(cols(A)) + " variables and " + strofreal(n) + " observations; the table must be square")
            return
        }
        nobs = selectindex(st_data(., touse) :!= 0)
        A = editmissing(A, 0)
        if (directed) W = A
        else {
            U = uppertriangle(A)
            W = U + (U :== 0) :* uppertriangle(A')
        }
        k  = selectindex(vec(W) :!= 0)
        fi = mod(k :- 1, n) :+ 1
        ti = floor((k :- 1) :/ n) :+ 1
        w  = rows(k) ? vec(W)[k] : J(0, 1, .)
        nid  = av'
        nlab = nid
        for (i = 1; i <= n; i++) {
            if (st_varlabel(av[i]) != "") nlab[i] = st_varlabel(av[i])
        }
        nn = n
        nodes = q + "obs" + q + ":" + _dash_net_jnum(nobs)
        if (a[3] == ".") nodes = nodes + "," + q + "label" + q + ":" + _dash_net_jstr(nlab)
        nodes = nodes + _dash_net_attr(a[1], "size", nobs) + _dash_net_attr(a[2], "color", nobs) + _dash_net_attr(a[3], "label", nobs) + _dash_net_attr(a[4], "x", nobs) + _dash_net_attr(a[5], "y", nobs)
        links = q + "weight" + q + ":" + _dash_net_jnum(w)
    }
    else {
        st_framecurrent(lf)
        strs = st_isstrvar(fromv)
        if (st_isstrvar(tov) != strs) {
            st_framecurrent(cur)
            st_local("_nt_rc", "109")
            st_local("_nt_msg", "type mismatch")
            return
        }
        fs = _dash_net_ids(fromv)
        ts = _dash_net_ids(tov)
        fl = _dash_net_text(fromv)
        tl = _dash_net_text(tov)
        keep = selectindex((fs :!= "") :& (ts :!= ""))
        links = substr(_dash_net_attr(e[1], "width", keep) + _dash_net_attr(e[2], "color", keep) + _dash_net_attr(e[3], "label", keep) + _dash_net_attr(e[4], "weight", keep), 2, .)
        st_framecurrent(cur)
        if (lmem) {
            lobs  = selectindex(st_data(., touse) :!= 0)
            links = links + (links == "" ? "" : ",") + q + "obs" + q + ":" + _dash_net_jnum(lobs[keep])
        }
        fs = fs[keep]
        ts = ts[keep]
        fl = fl[keep]
        tl = tl[keep]
        m  = rows(fs)
        nid  = J(0, 1, "")
        nlab = J(0, 1, "")
        tab  = asarray_create()
        asarray_notfound(tab, 0)
        if (nf != "") {
            st_framecurrent(nf)
            if (st_isstrvar(idv) != strs) {
                st_framecurrent(cur)
                st_local("_nt_rc", "109")
                st_local("_nt_msg", "type mismatch")
                return
            }
            nid   = _dash_net_ids(idv)
            nlab  = _dash_net_text(idv)
            nkeep = selectindex(nid :!= "")
            nid   = nid[nkeep]
            nlab  = nlab[nkeep]
            for (i = 1; i <= rows(nid); i++) {
                if (asarray(tab, nid[i])) {
                    st_framecurrent(cur)
                    st_local("_nt_rc", "459")
                    st_local("_nt_msg", "variable " + idv + " does not uniquely identify the observations")
                    return
                }
                asarray(tab, nid[i], i)
            }
            nodes = _dash_net_attr(a[1], "size", nkeep) + _dash_net_attr(a[2], "color", nkeep) + _dash_net_attr(a[3], "label", nkeep) + _dash_net_attr(a[4], "x", nkeep) + _dash_net_attr(a[5], "y", nkeep)
            if (a[3] == ".") nodes = nodes + "," + q + "label" + q + ":" + _dash_net_jstr(nlab)
            nodes = substr(nodes, 2, .)
            st_framecurrent(cur)
        }
        n  = rows(nid)
        // The ends that are no row of the node table, in the order met.
        xid  = J(2 * m, 1, "")
        xlab = J(2 * m, 1, "")
        nn = n
        fi = J(m, 1, .)
        ti = J(m, 1, .)
        for (i = 1; i <= m; i++) {
            fi[i] = asarray(tab, fs[i])
            if (!fi[i]) {
                nn = nn + 1
                asarray(tab, fs[i], nn)
                xid[nn - n]  = fs[i]
                xlab[nn - n] = fl[i]
                fi[i] = nn
            }
            ti[i] = asarray(tab, ts[i])
            if (!ti[i]) {
                nn = nn + 1
                asarray(tab, ts[i], nn)
                xid[nn - n]  = ts[i]
                xlab[nn - n] = tl[i]
                ti[i] = nn
            }
        }
        // The nodes after the table's "rows" have no row of it: their
        // texts are "extra_label", the ends' as a reader sees them.
        nodes = nodes + (nodes == "" ? "" : ",") + q + "rows" + q + ":" + strofreal(n) + "," + q + "extra_label" + q + ":" + _dash_net_jstr(nn > n ? xlab[1::(nn - n)] : J(0, 1, ""))
        if (nn > n) nid = nid \ xid[1::(nn - n)]
    }
    st_local("_nt_nn", strofreal(nn))
    st_local("_nt_ne", strofreal(rows(fi)))
    body = q + "net" + q + ":{" + q + "directed" + q + ":" + strofreal(directed != 0) + "," + q + "adjacency" + q + ":" + strofreal(adjvars != "") + "," +
           q + "nodes" + q + ":{" + q + "id" + q + ":" + _dash_net_jstr(nid) + (nodes == "" ? "" : "," + nodes) + "}," +
           q + "links" + q + ":{" + q + "from" + q + ":" + _dash_net_jnum(fi :- 1) + "," + q + "to" + q + ":" + _dash_net_jnum(ti :- 1) + (links == "" ? "" : "," + links) + "}}"
    _dash_spts_reset()
    _dash_spts_add(1, body)
}

// _dash_extra_far(seg, edges) -- the text before the comma of a dash
// network whose links are not the data in memory, parted without
// reading it against those data (-syntax- checks an if's variables and an
// in's range there): the words after if, in and using, each to the next
// of the three, a text in quotes one word.  edges: edges() was typed.
// Sets the caller's locals _ex_far (1 when using was typed, or edges
// is), _xf_any (the text that is none of the three), _xf_if and _xf_in
// (with their word, as -syntax- gives them) and _xf_using (the file,
// its quotes taken off).
void _dash_extra_far(string scalar seg, real scalar edges)
{
    transmorphic     t
    string rowvector w, part
    string scalar    mode
    real scalar      i, k

    t = tokeninit(" ", "", (char(34) + char(34), char(96) + char(34) + char(34) + char(39)))
    tokenset(t, seg)
    w    = tokengetall(t)
    part = ("", "", "", "")
    k    = 1
    for (i = 1; i <= cols(w); i++) {
        mode = w[i]
        if (mode == "if") k = 2
        else if (mode == "in") k = 3
        else if (mode == "using") k = 4
        else part[k] = part[k] + (part[k] == "" ? "" : " ") + w[i]
    }
    if (substr(part[4], 1, 1) == char(96)) part[4] = substr(part[4], 2, strlen(part[4]) - 2)
    part[4] = subinstr(part[4], char(34), "")
    st_local("_ex_far", strofreal(edges != 0 | part[4] != ""))
    st_local("_xf_any", part[1])
    st_local("_xf_if", part[2] == "" ? "" : "if " + part[2])
    st_local("_xf_in", part[3] == "" ? "" : "in " + part[3])
    st_local("_xf_using", part[4])
}

// _dash_extra_table(base) -- marks the plot in the caller's local
// _ex_plot as one whose table is filed beside the graph: its options
// gain "xtab":{"layer":1,"base":"<base>","off":1}, the member the
// renderer puts the table's members in (_dash_attach_stored_points) and
// the text dash.ado files a named graph's table by.
void _dash_extra_table(string scalar base)
{
    string scalar p, q, mark
    real scalar   at

    q    = char(34)
    p    = st_local("_ex_plot")
    mark = q + "options" + q + ":{"
    at   = strpos(p, mark)
    if (!at) return
    at = at + strlen(mark)
    st_local("_ex_plot", substr(p, 1, at - 1) + q + "xtab" + q + ":{" + q + "layer" + q + ":1," + q + "base" + q + ":" + q + base + q + "," + q + "off" + q + ":1}" + (substr(p, at, 1) == "}" ? "" : ",") + substr(p, at, .))
}

// ----------------------------------------------------------------
// dash map (WP-60 60-05)
// ----------------------------------------------------------------

// _dash_map_kmeans(x, k) -- the upper bounds of the k classes of x (in
// order, none missing) whose squares about the classes' means sum to
// the least: the one-dimensional k-means classes, found exactly (by
// the classes of the first j values, for each j) and so the same on
// every run.  k not under the number of values: each value a class.
real colvector _dash_map_kmeans(real colvector x, real scalar k)
{
    real scalar    n, c, j
    real colvector s1, s2, p1, p2, idx, cand, out, at, w
    real matrix    D, B

    n = rows(x)
    if (k >= n) return(x)
    s1 = runningsum(x)
    s2 = runningsum(x:^2)
    p1 = 0 \ s1[1::(n - 1)]
    p2 = 0 \ s2[1::(n - 1)]
    D  = J(n, k, .)
    B  = J(n, k, 1)
    for (j = 1; j <= n; j++) D[j, 1] = s2[j] - s1[j]^2 / j
    for (c = 2; c <= k; c++) {
        for (j = c; j <= n; j++) {
            idx  = (c::j)
            cand = D[idx :- 1, c - 1] + (s2[j] :- p2[idx]) - (s1[j] :- p1[idx]):^2 :/ (j :- idx :+ 1)
            at = J(0, 1, .)
            w  = J(0, 2, .)
            minindex(cand, 1, at, w)
            D[j, c] = cand[at[1]]
            B[j, c] = idx[at[1]]
        }
    }
    out = J(k, 1, .)
    j   = n
    for (c = k; c >= 1; c--) {
        out[c] = x[j]
        j = B[j, c] - 1
    }
    return(out)
}

// _dash_map_fmt(x) -- numbers as a class's bounds are written (grmap's
// legend: %9.0g, measured 15dec2026).
string colvector _dash_map_fmt(real colvector x)
{
    return(strtrim(strofreal(x, "%9.0g")))
}

// _dash_map_build(sf, idv, vv, labv, touse, method, bname, k, pts) --
// the tables of one map, filed beside the graph (_dash_spts_add, layer
// 1, member "map").
//   sf      the frame holding the shape dataset (_ID _X _Y; a part of
//           an area ends at a row with a missing coordinate), "" for a
//           map of points alone
//   idv     the variable of the data in memory that names a row's area
//   vv      the variable the areas are shaded by, "" for none
//   labv    the variable of the areas' names, "" for the ids
//   touse   the rows drawn
//   method  "" (no shading), continuous, kmeans, unique, or a method
//           whose bounds the caller reckoned: the Stata matrix bname, a
//           row of the lowest bound, the breaks between and the highest
//   k       the classes asked for (kmeans)
//   pts     "" or the points' five variables: latitude, longitude, and
//           size, colour and label, "." for one not given
// An area is a row whose id has shapes; a value under the lowest bound,
// over the highest, or missing has no class.  Sets the caller's locals
// _mp_rc and _mp_msg (a refusal), _mp_na (areas), _mp_nv (their
// vertices), _mp_np (points), _mp_lost (rows whose id has no shape) and
// _mp_nc (classes).
void _dash_map_build(string scalar sf, string scalar idv, string scalar vv, string scalar labv, string scalar touse, string scalar method, string scalar bname, real scalar k, string scalar pts)
{
    string scalar    q, cur, body, areas, classes, points, rx, ry
    string rowvector pv
    string colvector ar, ay, lab, clab
    real colvector   keep, id, has, pk, v, cls, o, brk, u, lat, lon, ok, idx, x
    real rowvector   b
    real matrix      S
    real scalar      i, j, n, na, nv, np, r0, gap, c, m
    transmorphic     tab

    q = char(34)
    st_local("_mp_rc", "")
    st_local("_mp_msg", "")
    areas   = ""
    classes = ""
    points  = ""
    na = 0
    nv = 0
    np = 0
    m  = 0
    keep = selectindex(st_data(., touse))
    st_local("_mp_lost", "0")
    if (sf != "") {
        id = st_data(keep, idv)
        if (rows(uniqrows(id)) < rows(id)) {
            st_local("_mp_rc", "459")
            st_local("_mp_msg", "variable " + idv + " does not uniquely identify the observations drawn")
            return
        }
        cur = st_framecurrent()
        st_framecurrent(sf)
        S = st_data(., ("_ID", "_X", "_Y"))
        st_framecurrent(cur)
        n = rows(S)
        if (n) {
            o = order((S[, 1], (1::n)), (1, 2))
            S = S[o, ]
        }
        // Where the rows of each area start and end.
        tab = asarray_create("real", 1)
        asarray_notfound(tab, J(1, 2, 0))
        i = 1
        while (i <= n) {
            j = i
            while (j < n) {
                if (S[j + 1, 1] != S[i, 1]) break
                j++
            }
            asarray(tab, S[i, 1], (i, j))
            i = j + 1
        }
        // An area's parts: runs of rows between missing coordinates, a
        // run of under three points left out.
        ar  = J(rows(id), 1, "")
        ay  = J(rows(id), 1, "")
        has = J(rows(id), 1, 0)
        for (i = 1; i <= rows(id); i++) {
            b = asarray(tab, id[i])
            if (!b[1]) continue
            rx = ""
            ry = ""
            r0 = 0
            for (j = b[1]; j <= b[2] + 1; j++) {
                gap = 1
                if (j <= b[2]) gap = (S[j, 2] >= . | S[j, 3] >= .)
                if (gap) {
                    if (r0) {
                        if (j - r0 >= 3) {
                            rx = rx + (rx == "" ? "" : ",") + _dash_net_jnum(S[|r0, 2 \ j - 1, 2|], "%10.0g")
                            ry = ry + (ry == "" ? "" : ",") + _dash_net_jnum(S[|r0, 3 \ j - 1, 3|], "%10.0g")
                            nv = nv + j - r0
                        }
                    }
                    r0 = 0
                }
                else if (!r0) r0 = j
            }
            if (rx != "") {
                has[i] = 1
                ar[i]  = "[" + rx + "]"
                ay[i]  = "[" + ry + "]"
            }
        }
        pk = selectindex(has)
        na = rows(pk)
        st_local("_mp_lost", strofreal(rows(id) - na))
        if (na) {
            lab = labv != "" ? _dash_net_text(labv)[keep[pk]] : strtrim(strofreal(id[pk], "%21.0g"))
            areas = q + "areas" + q + ":{" + q + "obs" + q + ":" + _dash_net_jnum(keep[pk]) + "," + q + "id" + q + ":" + _dash_net_jnum(id[pk]) + "," + q + "label" + q + ":" + _dash_net_jstr(lab) +
                    (labv != "" ? "," + q + "label_title" + q + ":" + q + _dash_json_escape(st_varlabel(labv) != "" ? st_varlabel(labv) : labv) + q : "")
            if (vv != "") {
                v = st_data(keep[pk], vv)
                areas = areas + "," + q + "value_title" + q + ":" + q + _dash_json_escape(st_varlabel(vv) != "" ? st_varlabel(vv) : vv) + q + "," +
                        q + "value" + q + ":" + _dash_net_jnum(v) + "," + q + "text" + q + ":" + _dash_net_jstr(_dash_net_text(vv)[keep[pk]])
                x = select(v, v :< .)
                if (!rows(x) & method != "") {
                    st_local("_mp_rc", "2000")
                    st_local("_mp_msg", "no observations")
                    return
                }
                cls = J(na, 1, .)
                if (method == "unique") {
                    u    = uniqrows(x)
                    m    = rows(u)
                    clab = J(m, 1, "")
                    for (c = 1; c <= m; c++) {
                        idx = selectindex(v :== u[c])
                        cls[idx] = J(rows(idx), 1, c)
                        clab[c]  = _dash_net_text(vv)[keep[pk[idx[1]]]]
                    }
                }
                else if (method != "" & method != "continuous") {
                    if (method == "kmeans") {
                        x   = sort(x, 1)
                        brk = x[1] \ _dash_map_kmeans(x, k)
                    }
                    else brk = st_matrix(bname)'
                    m    = rows(brk) - 1
                    clab = J(m, 1, "")
                    for (c = m; c >= 1; c--) {
                        idx = selectindex((v :<= brk[c + 1]) :& (v :>= brk[1]))
                        if (rows(idx)) cls[idx] = J(rows(idx), 1, c)
                        clab[c] = (c == 1 ? "[" : "(") + _dash_map_fmt(brk[c]) + "," + _dash_map_fmt(brk[c + 1]) + "]"
                    }
                }
                if (m) {
                    areas   = areas + "," + q + "class" + q + ":" + _dash_net_jnum(cls :- 1)
                    classes = "," + q + "classes" + q + ":{" + q + "labels" + q + ":" + _dash_net_jstr(clab) + "}"
                }
            }
            areas = areas + "," + q + "rx" + q + ":[" + invtokens(ar[pk]', ",") + "]," + q + "ry" + q + ":[" + invtokens(ay[pk]', ",") + "]}"
        }
    }
    if (pts != "") {
        pv  = tokens(pts)
        lat = st_data(keep, pv[1])
        lon = st_data(keep, pv[2])
        ok  = selectindex((lat :< .) :& (lon :< .))
        np  = rows(ok)
        if (np) {
            if (max(abs(lat[ok])) > 90 | max(abs(lon[ok])) > 180) {
                st_local("_mp_rc", "198")
                st_local("_mp_msg", "dash map: points() takes a latitude from -90 to 90 and a longitude from -180 to 180, in degrees")
                return
            }
            points = q + "points" + q + ":{" + q + "obs" + q + ":" + _dash_net_jnum(keep[ok]) + "," + q + "lon" + q + ":" + _dash_net_jnum(lon[ok]) + "," + q + "lat" + q + ":" + _dash_net_jnum(lat[ok]) +
                     _dash_net_attr(pv[3], "size", keep[ok]) + _dash_net_attr(pv[4], "color", keep[ok]) + _dash_net_attr(pv[5], "label", keep[ok]) + "}"
        }
    }
    st_local("_mp_na", strofreal(na))
    st_local("_mp_nv", strofreal(nv))
    st_local("_mp_np", strofreal(np))
    st_local("_mp_nc", strofreal(m))
    if (!na & !np) {
        st_local("_mp_rc", "2000")
        st_local("_mp_msg", sf != "" & !np ? "no observations: no row's " + idv + " is an area of the shape dataset" : "no observations")
        return
    }
    body = q + "map" + q + ":{" + areas + classes + (areas != "" & points != "" ? "," : "") + points + "}"
    _dash_spts_reset()
    _dash_spts_add(1, body)
}

end
mata: mata set matastrict `_dash_extra_strict'
