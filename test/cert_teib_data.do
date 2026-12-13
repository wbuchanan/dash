*! cert_teib_data.do
*! tb_data <which>: the data and the model a case of the treatment-effect,
*! item-response, Bayesian and model-averaging graphs (WP-57b) starts from.
*! Read by scripts/extract_teib_truth.do, by the certification script
*! test_wp57b_truth.cscript and by the image pairs.  No file is fetched:
*! the data are -sysuse- files and rows drawn here with a set seed.  No
*! persistent setting is changed.
*! ---------------------------------------------------------------------------
capture program drop tb_data
program define tb_data
    version 19
    args which
    capture estimates clear
    capture ereturn clear
    if "`which'" == "none" {
        clear
    }
    else if "`which'" == "auto" {
        sysuse auto, clear
    }
    else if inlist("`which'", "nls", "psm", "nnm", "ipw", "ipw3", "ipwra", "aipw", "ra") | inlist("`which'", "tel", "stte", "late", "med", "cate", "categ") {
        * working women: wage, union membership and what may explain both
        sysuse nlsw88, clear
        keep if !missing(wage, age, grade, tenure, union, south, collgrad, race)
        if inlist("`which'", "cate", "categ") keep in 1/500
        if "`which'" == "psm" teffects psmatch (wage) (union age grade tenure)
        if "`which'" == "nnm" teffects nnmatch (wage age grade tenure) (union)
        if "`which'" == "ipw" teffects ipw (wage) (union age grade tenure)
        if "`which'" == "ipw3" teffects ipw (wage) (race age grade tenure)
        if "`which'" == "ipwra" teffects ipwra (wage age grade) (union age grade tenure)
        if "`which'" == "aipw" teffects aipw (wage age grade) (union age grade tenure)
        if "`which'" == "ra" teffects ra (wage age grade tenure) (union)
        if "`which'" == "tel" telasso (wage age grade tenure) (union age grade tenure), rseed(1)
        if "`which'" == "stte" {
            stset tenure, failure(collgrad)
            stteffects ipw (union age grade) (age grade)
        }
        if "`which'" == "late" lateffects ipwra (wage age grade) (union) (south age grade)
        if "`which'" == "med" mediate (wage age) (tenure age) (union)
        if "`which'" == "cate" cate po (wage age grade tenure) (union), rseed(1)
        if "`which'" == "categ" cate po (wage age grade tenure) (union), group(south) rseed(1)
    }
    else if inlist("`which'", "panel", "did", "xtdid", "hdid", "xthdid", "xthdidtwfe") {
        * forty groups in ten periods: twenty treated from period 6 (y),
        * fourteen from period 5 and fourteen from period 7 (ys)
        clear
        set seed 57
        set obs 40
        generate int g = _n
        generate byte cohort = cond(_n <= 14, 5, cond(_n <= 28, 7, 0))
        expand 10
        bysort g: generate int t = _n
        generate byte tr2 = g <= 20 & t >= 6
        generate byte trs = cohort > 0 & t >= cohort
        generate double x = rnormal()
        generate double y = 1 + .3 * t + .5 * (g <= 20) + 1.5 * tr2 + .5 * x + rnormal(0, .5)
        generate double ys = 1 + .3 * t + 1.5 * trs + .5 * x + rnormal(0, .5)
        if "`which'" == "did" didregress (y x) (tr2), group(g) time(t)
        if "`which'" == "hdid" hdidregress ra (ys x) (trs), group(g) time(t)
        if inlist("`which'", "xtdid", "xthdid", "xthdidtwfe") xtset g t
        if "`which'" == "xtdid" xtdidregress (y x) (tr2), group(g) time(t)
        if "`which'" == "xthdid" xthdidregress ra (ys x) (trs), group(g)
        if "`which'" == "xthdidtwfe" xthdidregress twfe (ys x) (trs), group(g)
    }
    else if inlist("`which'", "items", "irt1", "irt2", "irtg", "irth") {
        * four hundred people, six yes/no items and one item in four steps
        clear
        set seed 57
        set obs 400
        generate double th = rnormal()
        forvalues j = 1/6 {
            generate byte q`j' = runiform() < invlogit((.8 + .2 * `j') * (th - (`j' - 3.5) / 2))
        }
        generate byte r1 = 1 + (th + rnormal(0, .7) > -1) + (th + rnormal(0, .7) > 0) + (th + rnormal(0, .7) > 1)
        generate byte grp = 1 + (_n > 200)
        if "`which'" == "irt1" irt 1pl q1-q6
        if "`which'" == "irt2" irt 2pl q1-q6
        if "`which'" == "irtg" irt grm r1 q1 q2
        if "`which'" == "irth" irt (2pl q1-q4) (grm r1)
    }
    else if inlist("`which'", "bay", "bay2", "bmh", "bma", "bmaenum") {
        sysuse auto, clear
        if "`which'" == "bay" bayes, rseed(1) mcmcsize(500) burnin(200): regress mpg weight
        if "`which'" == "bay2" bayes, rseed(1) mcmcsize(500) burnin(200) nchains(2): regress mpg weight
        if "`which'" == "bmh" bayesmh mpg weight, likelihood(normal({var})) prior({mpg:}, normal(0, 10000)) prior({var}, igamma(.01, .01)) rseed(1) mcmcsize(500) burnin(200)
        if "`which'" == "bma" bmaregress price mpg weight length turn headroom, rseed(1) mcmcsize(1000) sampling
        if "`which'" == "bmaenum" bmaregress price mpg weight length turn headroom
    }
    else {
        display as error "tb_data: `which'?"
        exit 198
    }
end
