*! graph_probe_helpers.do
*! The programs the measuring scripts share (extract_model_truth.do,
*! extract_tsst_truth.do): what a command left in r() and e(), the state of
*! the session, and what the graphs in memory and their sersets hold, each
*! printed as lines that start with ## for the script's reader.  The caller
*! sets the global MX_WORK (the working directory; svg, ser and chk under
*! it).  Run with -do- before the probes.  No persistent setting is changed.
*! ---------------------------------------------------------------------------

version 19
mata:
void mx_mat(string scalar nm)
{
    real matrix M
    real scalar i, j
    M = st_matrix(nm)
    for (i = 1; i <= rows(M); i++) {
        for (j = 1; j <= cols(M); j++) {
            printf("##RXE %s %g %g %21x\n", nm, i, j, M[i, j])
        }
    }
}
string scalar mx_hash(string scalar nm)
{
    return(strofreal(hash1(st_matrix(nm)), "%12.0f"))
}
end

* mx_data <which>: the data a probe starts from.
capture program drop mx_data
program mx_data
    args which
    if "`which'" == "auto" {
        sysuse auto, clear
        generate byte hi = headroom > 3
    }
    else if "`which'" == "nlsw" {
        sysuse nlsw88, clear
    }
    else {
        clear
        quietly set obs 10
        generate byte disease = _n > 5
        generate byte rating = mod(_n - 1, 5) + 1
        generate int pop = real(word("33 6 6 11 2 3 2 2 11 33", _n))
        if "`which'" == "hanley" {
            quietly expand pop
            drop pop
        }
    }
end

* mx_rdump: what the last command left in r().
capture program drop mx_rdump
program mx_rdump
    local sc : r(scalars)
    local ma : r(macros)
    local mt : r(matrices)
    foreach s of local sc {
        display "##RS `s' " %21x r(`s') " " %21.15g r(`s')
    }
    foreach m of local ma {
        display `"##RM `m' `=substr(`"`r(`m')'"', 1, 200)'"'
    }
    foreach m of local mt {
        display "##RX `m' " rowsof(r(`m')) " " colsof(r(`m'))
        mata: mx_mat("r(`m')")
    }
end

* mx_edump <tag>: a digest of e().
capture program drop mx_edump
program mx_edump
    args tag
    local sc : e(scalars)
    local ma : e(macros)
    local mt : e(matrices)
    foreach s of local sc {
        display "##E `tag' S `s' " %21x e(`s')
    }
    foreach m of local ma {
        display `"##E `tag' M `m' `=substr(`"`e(`m')'"', 1, 120)'"'
    }
    foreach m of local mt {
        mata: st_local("h", mx_hash("e(`m')"))
        display "##E `tag' X `m' `h'"
    }
    capture count if e(sample)
    if !_rc display "##E `tag' N sample " r(N)
end

* mx_state <tag>: the data, the graphs and the sersets in memory.
capture program drop mx_state
program mx_state
    args tag
    capture datasignature
    local sig `r(datasignature)'
    quietly describe, varlist
    local vl `r(varlist)'
    local sl `r(sortlist)'
    capture graph dir, memory
    local gl `r(list)'
    local ns 0
    forvalues k = 0/200 {
        capture serset set `k'
        if !_rc local ++ns
    }
    display `"##ST `tag' sig=`sig' | N=`=_N' | sort=`sl' | graphs=`gl' | sersets=`ns' | scheme=`c(scheme)' | graphics=`c(graphics)'"'
    display `"##SV `tag' `vl'"'
end

* mx_gdump <object path> <label>: what a graph object says of itself.
capture program drop mx_gdump
program mx_gdump
    args path lab
    local fam `"`.`path'.graphfamily'"'
    local n 0
    capture local n = `.`path'.n'
    display `"##G `lab' | `fam' | `n'"'
    display `"##GC `lab' `.`path'.command'"'
    foreach t in title subtitle note caption l1title l2title b1title b2title t1title t2title r1title r2title {
        local k 0
        capture local k = `.`path'.`t'.text.arrnels'
        forvalues i = 1/`k' {
            display `"##GT `lab' `t' `i' `.`path'.`t'.text[`i']'"'
        }
    }
    if `"`fam'"' == "twoway" {
        foreach a in xaxis1 xaxis2 yaxis1 yaxis2 {
            local k 0
            capture local k = `.`path'.`a'.title.text.arrnels'
            forvalues i = 1/`k' {
                display `"##GA `lab' `a' `i' `.`path'.`a'.title.text[`i']'"'
            }
        }
        forvalues p = 1/200 {
            if `"`.`path'.plotregion1.plot`p'.isa'"' == "" continue, break
            display `"##GP `lab' `p' type=`.`path'.plotregion1.plot`p'.type.setting' serset=`.`path'.plotregion1.plot`p'.serset.id'"'
            display "##GPD `lab' `p'"
            capture noisily classutil describe .`path'.plotregion1.plot`p'
            display "##GPE"
        }
    }
    else {
        forvalues i = 1/`n' {
            mx_gdump `path'.graphs[`i'] `lab'.`i'
        }
    }
end

* mx_objects <id>: every graph in memory, its object and its SVG.
capture program drop mx_objects
program mx_objects
    args id
    capture graph dir, memory
    local gl `r(list)'
    display `"##GRAPHS `gl'"'
    foreach g of local gl {
        * (A graph made with nodraw is exported only once it has been
        * displayed; with graphics off the display draws nothing.)
        set graphics off
        capture graph display `g'
        capture graph export "${MX_WORK}/svg/`id'__`g'.svg", name(`g') replace
        local rc = _rc
        set graphics on
        capture confirm file "${MX_WORK}/svg/`id'__`g'.svg"
        if _rc local rc = 601
        else local rc = `rc'
        display "##SVG `g' `rc'"
        mx_gdump `g' `g'
    }
end

* mx_ser <id>: every serset in memory, as %21x text.
capture program drop mx_ser
program mx_ser
    args id
    forvalues k = 0/200 {
        capture serset set `k'
        if _rc continue
        preserve
        capture serset use, clear
        if _rc {
            restore
            continue
        }
        quietly ds
        foreach v in `r(varlist)' {
            local t : type `v'
            local l : variable label `v'
            local f : format `v'
            display `"##SS `k' `v' `t' `f' `l'"'
            capture format `v' %21x
        }
        display "##SN `k' " _N
        if _N <= 2000 {
            quietly export delimited using "${MX_WORK}/ser/`id'_`k'.csv", replace datafmt
        }
        restore
    }
end

* mx_count: how many graphs and sersets are in memory.
capture program drop mx_count
program mx_count
    capture graph dir, memory
    display "##GRAPHS " wordcount(r(list))
    local n 0
    forvalues k = 0/200 {
        capture serset set `k'
        if !_rc local ++n
    }
    display "##SERSETS `n'"
end

* mx_chk <id>: the variables a check left (named mx_*), in the data's order.
capture program drop mx_chk
program mx_chk
    args id
    capture unab gl : mx_*
    if _rc exit
    preserve
    quietly keep if e(sample)
    format `gl' %21x
    quietly export delimited `gl' using "${MX_WORK}/chk/`id'.csv", replace datafmt
    restore
end

* mx_kinds <object path> <label>: how each plot of a graph is joined and
* how many rows it holds (##GK), and the panels of a by() or combined graph.
capture program drop mx_kinds
program mx_kinds
    args path lab
    local fam `"`.`path'.graphfamily'"'
    if `"`fam'"' == "twoway" {
        forvalues p = 1/200 {
            if `"`.`path'.plotregion1.plot`p'.isa'"' == "" continue, break
            display `"##GK `lab' `p' connect=`.`path'.plotregion1.plot`p'.style.connect.stylename' yaxis=`.`path'.plotregion1.plot`p'.yaxis' xaxis=`.`path'.plotregion1.plot`p'.xaxis'"'
        }
        display `"##GX `lab' xscales=`.`path'.x_scales' yscales=`.`path'.y_scales' aspect=`.`path'.style.aspect_ratio.val'"'
    }
    else {
        local n 0
        capture local n = `.`path'.n'
        forvalues i = 1/`n' {
            mx_kinds `path'.graphs[`i'] `lab'.`i'
        }
    }
end

* mx_case <id> <data> : <line>.  One case of a measuring script: the data
* program named by the global MX_DATAPROG sets the case up, the line is
* run, and what it left is printed.  The id's first letter is its part;
* a part not in the global MX_ONLY is skipped.
capture program drop mx_case
program mx_case
    gettoken id 0 : 0
    gettoken data 0 : 0
    gettoken colon 0 : 0
    if !strpos("${MX_ONLY}", substr("`id'", 1, 1)) exit
    capture graph drop _all
    capture serset clear
    capture quietly ${MX_DATAPROG} `data'
    if _rc {
        display "##P `id'"
        display "##SETUPRC " _rc
        display "##END"
        exit
    }
    display "##P `id'"
    display `"##L `macval(0)'"'
    display "##D `data'"
    mx_state before
    display "##RUN"
    timer clear 77
    timer on 77
    capture noisily `macval(0)'
    local rc = _rc
    timer off 77
    display "##RC `rc'"
    mx_rdump
    quietly timer list 77
    display "##TIME " r(t77)
    mx_objects `id'
    capture graph dir, memory
    foreach g in `r(list)' {
        capture noisily mx_kinds `g' `g'
    }
    mx_ser `id'
    capture graph drop _all
    mx_state after
    display "##END"
end
