*! cert_option_validation.do
*! Helpers shared by the certification scripts that check how dash takes
*! an option's value: test_option_validation.cscript (the full set, in the
*! release tier since 28nov2026) and test_option_validation_basic.cscript
*! (the everyday checks).  Moved here from the first, unchanged.
*!
*! _ov_case <id> <command> <rc> <option> [<needle> [<needle2>]] runs one
*! command with its output logged: the return code must be <rc>; a refusal
*! must name <option>() and not be the "unsupported option" note; an
*! accepted command must print no refusal; and the spec registered under
*! the name "ov" + the id's part after "OV-" must hold each needle.
*! _ov_said checks the last log for a text; _u46_rc checks a return code
*! alone; _ov_assert tallies one condition.  Failures are counted in the
*! globals ov_nfail and ov_faillist, which the calling script sets first.

// ----------------------------------------------------------------
// Log scanner: re-join "> " continuations, then count the logical lines
// that carry `needle' and hand back the first.
// ----------------------------------------------------------------
capture mata: mata drop _ov_scan()
capture mata: mata drop _ov_json_has()
capture mata: mata drop _ov_tlc()
mata:
void _ov_scan(string scalar fn, string scalar needle)
{
    real scalar   fh, n
    string scalar line, full, first
    fh = fopen(fn, "r")
    n = 0
    full = ""
    first = ""
    while ((line = fget(fh)) != J(0, 0, "")) {
        if (substr(line, 1, 2) == "> ") {
            full = full + substr(line, 3, .)
            continue
        }
        if (strpos(full, needle)) {
            n = n + 1
            if (first == "") first = full
        }
        full = line
    }
    if (strpos(full, needle)) {
        n = n + 1
        if (first == "") first = full
    }
    fclose(fh)
    st_local("_ov_n", strofreal(n))
    st_local("_ov_line", first)
}

// Does the registered spec for graph `g' carry the text `needle'?
real scalar _ov_json_has(string scalar g, string scalar needle)
{
    return(strpos(st_global("dash_json_" + g), needle) > 0)
}

// Does the command text carry a comma outside every parenthesis?  A
// segment's own comma (inside its parentheses) does not count: name() is
// then still the first graph-level option and needs the comma written.
real scalar _ov_tlc(string scalar s)
{
    real scalar   i, depth
    string scalar c
    depth = 0
    for (i = 1; i <= strlen(s); i++) {
        c = substr(s, i, 1)
        if (c == "(") depth = depth + 1
        else if (c == ")") depth = depth - 1
        else if (c == "," & depth == 0) return(1)
    }
    return(0)
}
end

capture program drop _ov_count
program define _ov_count, rclass
    version 16.0
    args logfile needle
    mata: _ov_scan(st_local("logfile"), st_local("needle"))
    return scalar n = `_ov_n'
    return local line `"`macval(_ov_line)'"'
end

capture program drop _ov_has
program define _ov_has, rclass
    version 16.0
    args g needle
    mata: st_local("_oh", strofreal(_ov_json_has(st_local("g"), st_local("needle"))))
    return scalar found = `_oh'
end

// Run one command with the log captured and judge it:
//   rc must equal `expected';
//   a refusal (expected != 0) must name `opt'() and must NOT be the
//   ignoring note;
//   an acceptance (expected == 0) must print no refusal at all.
// Every probe starts from an empty registry.
capture program drop _ov_probe
program define _ov_probe, rclass
    version 16.0
    args id cmdtext expected opt
    local logfile "`c(tmpdir)'dash_ov.log"
    set linesize 80
    capture log close _ovlog
    capture erase "`logfile'"
    capture dash clear
    log using "`logfile'", name(_ovlog) text replace
    capture noisily `cmdtext'
    local rc = _rc
    log close _ovlog
    local bad = 0
    if `rc' != `expected' {
        display as error `"`id' FAIL: expected rc `expected', got rc `rc': `macval(cmdtext)'"'
        local bad = 1
    }
    if `expected' != 0 {
        // With the blank before it: every refusal reads "dash: <opt>() ..."
        // (fmt()'s, "dash kpi: fmt() ..."), and without it "width()" was
        // found in "barwidth()" and "n()" in "bin()", so a refusal naming
        // the wrong option passed.
        _ov_count "`logfile'" " `opt'()"
        if r(n) == 0 {
            display as error `"`id' FAIL: the refusal does not name `opt'()"'
            local bad = 1
        }
        _ov_count "`logfile'" "unsupported option"
        if r(n) > 0 {
            display as error `"`id' FAIL: a refused value was reported as an unsupported option: `r(line)'"'
            local bad = 1
        }
    }
    else {
        _ov_count "`logfile'" "must be"
        if r(n) > 0 {
            display as error `"`id' FAIL: an accepted value was refused: `r(line)'"'
            local bad = 1
        }
        _ov_count "`logfile'" "not found"
        if r(n) > 0 {
            display as error `"`id' FAIL: an accepted value was refused: `r(line)'"'
            local bad = 1
        }
    }
    return scalar bad = `bad'
    return scalar rc  = `rc'
end

// One case: probe, then (when a needle is given) assert the registry
// carries the normalised pair -- two needles where two pairs must survive
// together.  Tallies into the two globals.
capture program drop _ov_case
program define _ov_case
    version 16.0
    args id cmdtext expected opt needle needle2
    _ov_probe "`id'" `"`macval(cmdtext)'"' `expected' "`opt'"
    local bad = r(bad)
    local rc  = r(rc)
    local nm = "ov" + subinstr("`id'", "OV-", "", 1)
    foreach nd in needle needle2 {
        if `"`macval(`nd')'"' != "" & `bad' == 0 {
            _ov_has "`nm'" `"`macval(`nd')'"'
            if r(found) != 1 {
                display as error `"`id' FAIL: the registered spec does not carry `macval(`nd')':"'
                mata: st_global("dash_json_" + st_local("nm"))
                local bad = 1
            }
        }
    }
    if `bad' {
        global ov_nfail    = ${ov_nfail} + 1
        global ov_faillist "${ov_faillist} `id'"
    }
    else {
        display as text `"`id' PASS: rc `rc' -- `macval(cmdtext)'"'
    }
end

// The log of the case just probed must carry `needle' (the wording of a
// refusal, beyond the option it names).  Its own id, so a case that fails
// on both counts is tallied twice, once per assertion.
capture program drop _ov_said
program define _ov_said
    version 16.0
    args id needle
    _ov_count "`c(tmpdir)'dash_ov.log" `"`macval(needle)'"'
    if r(n) == 0 {
        display as error `"`id' FAIL: the log does not say `macval(needle)'"'
        global ov_nfail    = ${ov_nfail} + 1
        global ov_faillist "${ov_faillist} `id'"
    }
    else display as text `"`id' PASS: the log says `macval(needle)'"'
end

// One hand-rolled assertion outside _ov_case (OV-125 keeps a registry
// across several commands, which _ov_probe would clear).
// _u46_rc id expected cmdtext (WP-31 C11): the command's return code
// alone, into the log _ov_said reads -- a refusal in twoway's words names
// no option the way dash's "dash: <opt>() ..." does.
capture program drop _u46_rc
program define _u46_rc
    version 16.0
    args id expected cmdtext
    local logfile "`c(tmpdir)'dash_ov.log"
    capture log close _ovlog
    capture erase "`logfile'"
    capture dash clear
    log using "`logfile'", name(_ovlog) text replace
    capture noisily `cmdtext'
    local rc = _rc
    log close _ovlog
    _ov_assert `id' "(`rc' == `expected')" `"rc `rc' (expected `expected') -- `macval(cmdtext)'"'
end

capture program drop _ov_assert
program define _ov_assert
    version 16.0
    args id cond what
    if `cond' {
        display as text `"`id' PASS: `macval(what)'"'
    }
    else {
        display as error `"`id' FAIL: `macval(what)'"'
        global ov_nfail    = ${ov_nfail} + 1
        global ov_faillist "${ov_faillist} `id'"
    }
end
