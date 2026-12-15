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

end
mata: mata set matastrict `_dash_extra_strict'
