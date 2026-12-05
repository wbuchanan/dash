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
*!   _dash_family_overlay(key)
*!       Stata's refusal of a family graph joined to another plot with
*!       ||: (line when || follows the comma, line when no comma comes
*!       before it, return code).
*!   _dash_graph_overlay(text, key)
*!       finds a || outside quotes and parentheses in a family command
*!       and sets the caller's _go_msg and _go_rc (both empty for none).
mata:
// _dash_family_opts(key) -- a graph family's measured option table:
// (name, min, takes value, drawn 0/1).  No family has rows yet (WP-52 GW-3).
string matrix _dash_family_opts(string scalar key)
{
    return(J(0, 4, ""))
}

// _dash_family_overlay(key) -- Stata's refusal of a family graph joined
// to another plot with || (WP-52 EN-3, PD-52.17): (the line when || comes
// after the command's comma, the line when no comma comes before it, the
// return code).  Measured 03dec2026 for graph bar, graph hbar and graph
// dot, the same for the three (test/fixtures/
// wp52_command_words_truth.json, overlay); a key with no measurement
// takes the same lines.
string rowvector _dash_family_overlay(string scalar key)
{
    return(("option | not allowed", "| invalid name", "198"))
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
            if (!comma) st_local("_go_msg", r[2])
            else if (ustrregexm(rest, "^,[ ]*([A-Za-z_][A-Za-z0-9_]*)")) {
                st_local("_go_msg", "invalid '" + ustrregexs(1) + "'")
            }
            else st_local("_go_msg", r[1])
            st_local("_go_rc", r[3])
            return
        }
        i++
    }
}
end
