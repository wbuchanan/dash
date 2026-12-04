*! dash_graph.mata  v0.2.0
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
*!       (name, min, takes value, drawn 0/1).
mata:
// _dash_family_opts(key) -- a graph family's measured option table:
// (name, min, takes value, drawn 0/1).  No family has rows yet (WP-52 GW-3).
string matrix _dash_family_opts(string scalar key)
{
    return(J(0, 4, ""))
}
end
