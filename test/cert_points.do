*! cert_points.do
*! The checks of a command whose points Stata computes (WP-55's route,
*! _dash_cmd_stata_points), shared by the truth scripts that use it
*! (test_wp55_truth.cscript, test_wp56_truth.cscript): cert_points,
*! cert_stored, cert_refused.  The caller names its tally program in the
*! global cert_pt_expect (_w55_expect, _w56_expect: <id> "<condition>"
*! "<message>") before a call.  Globals read: cert_pt_pick (one graph of
*! several: Stata's <name><pick>), cert_pt_rowvar (a plot Stata stores
*! sorted, stored a point an observation: the variable its x is),
*! cert_pt_inside (the command's own option that takes the graph's
*! options, as typed: graph, gr, graphbounds ...), cert_pt_nodraw ("off":
*! the command refuses nodraw and is run with graphics off).

// cert_points <id> <dash graph> : <Stata command>  -- Stata's own command
// is run with nodraw and each of its plots' serset is read as it stands;
// the graph dash stored under <dash graph> must hold, in the plots'
// order, each plot's type and its points (x, y; a range plot's second y),
// every number as dash writes numbers.  r(n) is the count of plots read.
capture program drop cert_points
program define cert_points, rclass
    version 19
    gettoken id 0 : 0
    gettoken gname 0 : 0
    gettoken colon 0 : 0, parse(":")
    tempname g fr
    local sep = cond(strpos(`"`0'"', ","), "", ",")
    local stcmd `"`0'`sep' nodraw name(`g')"'
    if "$cert_pt_inside" != "" {
        // A command that takes the graph's options inside an option of
        // its own (power, ciwidth: graph(); gsdesign, gsbounds:
        // graphbounds()): nodraw and name() go inside the word
        // $cert_pt_inside, as typed in the command.
        mata: cpt_c = st_local("0")
        mata: cpt_w = " " + st_global("cert_pt_inside")
        mata: cpt_i = strpos(cpt_c, cpt_w) + strlen(cpt_w)
        mata: cpt_a = substr(cpt_c, cpt_i, .)
        mata: cpt_n = "(nodraw name(" + st_local("g") + ")"
        mata: st_local("stcmd", substr(cpt_c, 1, cpt_i - 1) + (substr(cpt_a, 1, 1) == "(" ? cpt_n + " " + substr(cpt_a, 2, .) : cpt_n + ")" + cpt_a))
    }
    // A command that refuses nodraw (estat trendplots): drawn with
    // graphics off, $cert_pt_nodraw being "off".
    if "$cert_pt_nodraw" == "off" {
        local gfx `c(graphics)'
        set graphics off
        capture noisily quietly `0'`sep' name(`g')
        local grc = _rc
        set graphics `gfx'
        if `grc' exit `grc'
    }
    else quietly `stcmd'
    // One graph of several (marginsplot, graphdimension()): Stata's
    // <name>$cert_pt_pick.
    local gall `g'
    if "$cert_pt_pick" != "" {
        quietly graph dir `g'*
        local gall `r(list)'
        local g `g'$cert_pt_pick
    }
    mata: st_local("rest", st_global("dash_json_`gname'"))
    local np 0
    frame create `fr'
    // A combined graph (avplots) or a by() graph (marginsplot): its
    // panels in turn.
    local nq 1
    if inlist(`"`.`g'.graphfamily'"', "combine", "by") local nq = `.`g'.n'
    forvalues q = 1/`nq' {
    local gp .`g'
    if inlist(`"`.`g'.graphfamily'"', "combine", "by") local gp .`g'.graphs[`q']
    forvalues p = 1/200 {
        // (A plot on a second axis is in a plot region of its own.)
        local pr 0
        forvalues i = 1/9 {
            if `"``gp'.plotregion`i'.isa'"' == "" continue, break
            if `"``gp'.plotregion`i'.plot`p'.isa'"' != "" {
                local pr `i'
                continue, break
            }
        }
        if !`pr' continue, break
        local ++np
        local type `"``gp'.plotregion`pr'.plot`p'.type.setting'"'
        local sid = ``gp'.plotregion`pr'.plot`p'.serset.id'
        local x = ``gp'.plotregion`pr'.plot`p'.xvar'
        local y = ``gp'.plotregion`pr'.plot`p'.yvar'
        frame `fr' {
            serset set `sid'
            serset use, clear
            mata: st_local("want", char(34) + "base" + char(34) + ":" + char(34) + st_local("type") + char(34) + "," + char(34) + "points" + char(34) + ":{" + char(34) + "x" + char(34) + ":[" + invtokens(_dash_json_number17(st_data(., `x'))', ",") + "]," + char(34) + "y" + char(34) + ":[" + invtokens(_dash_json_number17(st_data(., `y'))', ",") + "]")
        }
        if "$cert_pt_rowvar" != "" & "`type'" == "scatter" {
            // A plot Stata stores sorted, stored a point an observation:
            // point k is observation k's (its x is the variable
            // $cert_pt_rowvar's), an observation with no point is missing,
            // and the points are Stata's.
            mata: cpt_head = char(34) + "base" + char(34) + ":" + char(34) + st_local("type") + char(34) + "," + char(34) + "points" + char(34) + ":{" + char(34) + "x" + char(34) + ":["
            mata: cpt_at = strpos(st_local("rest"), cpt_head)
            mata: cpt_t = substr(st_local("rest"), cpt_at + strlen(cpt_head), .)
            mata: cpt_xs = strtoreal(tokens(subinstr(substr(cpt_t, 1, strpos(cpt_t, "]") - 1), ",", " ")))'
            mata: cpt_t = substr(cpt_t, strpos(cpt_t, "[") + 1, .)
            mata: cpt_ys = strtoreal(tokens(subinstr(substr(cpt_t, 1, strpos(cpt_t, "]") - 1), ",", " ")))'
            frame `fr': mata: cpt_S = sort(st_data(., (`x', `y')), (1, 2))
            mata: cpt_v = st_data(., "$cert_pt_rowvar")
            mata: cpt_keep = selectindex(cpt_xs :< .)
            mata: st_local("at", strofreal(cpt_at > 0 & rows(cpt_xs) == st_nobs() & rows(cpt_ys) == st_nobs()))
            if `at' mata: st_local("at", strofreal(cpt_xs[cpt_keep] == cpt_v[cpt_keep] & sort((cpt_xs, cpt_ys)[cpt_keep, .], (1, 2)) == cpt_S))
            $cert_pt_expect `id' "(`at' == 1)" "plot `p' (`type') of `0' is not stored a point an observation, in the data's order, with Stata's points"
            mata: st_local("rest", cpt_t)
            continue
        }
        mata: st_local("at", strofreal(strpos(st_local("rest"), st_local("want"))))
        $cert_pt_expect `id' "(`at' > 0)" "plot `p' (`type') of `0' is not stored with Stata's points, after the plots before it"
        if `at' > 0 mata: st_local("rest", substr(st_local("rest"), `at' + strlen(st_local("want")), .))
    }
    }
    frame drop `fr'
    graph drop `gall'
    return scalar n = `np'
end

// cert_stored <id> <dash graph> <layers> "<text>" : <Stata command>  --
// dash's <command> draws, its layers are Stata's plots with Stata's
// points (cert_points), as many as <layers>, and the stored graph holds
// <text>.
capture program drop cert_stored
program define cert_stored
    version 19
    gettoken id 0 : 0
    gettoken gname 0 : 0
    gettoken n 0 : 0
    gettoken text 0 : 0
    gettoken colon 0 : 0, parse(":")
    local sep = cond(strpos(`"`0'"', ","), "", ",")
    // A sorted plot's tied rows fall in an order the sort seed sets
    // (rocplot's line holds two rows at x = 0): the same for both runs.
    // So is the seed: cusum moves each x by a random amount to break
    // ties.
    set sortseed 55
    set seed 55
    capture noisily dash `0'`sep' name(`gname')
    $cert_pt_expect `id' "(_rc == 0)" "dash `0' rc `=_rc'"
    set sortseed 55
    set seed 55
    cert_points `id' `gname' : `0'
    $cert_pt_expect `id' "(r(n) == `n')" "Stata's `0' has `=r(n)' plots, expected `n'"
    mata: st_local("j", st_global("dash_json_`gname'"))
    mata: st_local("ok", strofreal(length(ustrsplit(st_local("j"), char(34) + "points" + char(34))) - 1 == `n'))
    $cert_pt_expect `id' "(`ok' == 1)" "dash `0' did not store `n' layers of points"
    mata: st_local("ok", strofreal(strpos(st_local("j"), st_local("text")) > 0))
    $cert_pt_expect `id' "(`ok' == 1)" "dash `0' did not store the text `text'"
end

// cert_refused <id> <rc> "<line>" <log file> : <dash command>  -- dash
// refuses the command with Stata's code and Stata's line.
capture program drop cert_refused
program define cert_refused
    version 19
    gettoken id 0 : 0
    gettoken rc 0 : 0
    gettoken line 0 : 0
    gettoken log 0 : 0
    gettoken colon 0 : 0, parse(":")
    capture log close certref
    quietly log using `"`log'"', text replace name(certref)
    capture noisily dash `0'
    local got = _rc
    quietly log close certref
    $cert_pt_expect `id' "(`got' == `rc')" "dash `0' rc `got', expected `rc'"
    if `"`line'"' != "" {
        cert_file_has "`log'", needle(`"`line'"')
        $cert_pt_expect `id' "(r(found) == 1)" "dash `0' did not say: `line'"
    }
end
