*! cert_mvqc_data.do -- the data and the models the WP-57 commands are
*! measured and certified on (scripts/extract_mvqc_truth.do,
*! test/test_wp57_truth.cscript): the program mq_data.  Nothing is
*! fetched: sysuse auto and typed rows.
*!
* mq_data <which>: the data and the model a case starts from.
capture program drop mq_data
program mq_data
    args which
    capture estimates clear
    capture ereturn clear
    capture meta clear
    if "`which'" == "none" {
        clear
    }
    else if "`which'" == "qc" {
        * twenty inspection units: defects a unit, rejects of 100
        clear
        set obs 20
        generate int unit = _n
        generate int defects = real(word("4 7 3 5 9 2 6 4 8 5 3 12 6 4 5 7 2 6 5 4", _n))
        generate int rejects = real(word("6 9 4 7 12 5 8 6 10 7 5 16 8 6 7 9 4 8 7 6", _n))
        generate int ssize = 100
        generate int ssize2 = 80 + 10 * mod(_n, 4)
    }
    else if "`which'" == "qcx" {
        * twenty samples of five measurements
        clear
        set obs 20
        set seed 57
        forvalues j = 1/5 {
            generate double x`j' = round(rnormal(10, 1), .01)
        }
        generate int sample = _n
    }
    else if "`which'" == "serr" {
        sysuse auto, clear
        collapse (mean) m = mpg (semean) s = mpg, by(rep78)
        drop if missing(rep78)
    }
    else if inlist("`which'", "auto", "pca", "factor", "ca", "mca", "mds") | inlist("`which'", "proc", "lasso", "lassobic", "clus", "small") {
        sysuse auto, clear
        generate byte mcat = 1 + (mpg > 18) + (mpg > 22) + (mpg > 28)
        if inlist("`which'", "clus", "mds", "small") keep in 1/20
        if "`which'" == "pca" pca price mpg weight length turn
        if "`which'" == "factor" factor price mpg weight length turn, factors(2)
        if "`which'" == "ca" ca rep78 mcat
        if "`which'" == "mca" mca foreign rep78 mcat
        if "`which'" == "mds" mds price mpg weight length, id(make) std
        if "`which'" == "proc" procrustes (price mpg) (weight length)
        if "`which'" == "clus" cluster wardslinkage price mpg weight, name(w)
        if "`which'" == "lasso" lasso linear price mpg weight length turn headroom trunk displacement gear_ratio, rseed(1)
        if "`which'" == "lassobic" lasso linear price mpg weight length turn headroom trunk displacement gear_ratio, selection(bic)
    }
    else if inlist("`which'", "meta", "metareg") {
        * twelve studies: an effect size and its standard error
        clear
        set obs 12
        generate str8 study = "Study " + string(_n)
        generate double es = real(word("-.31 -.12 .05 -.42 -.20 -.08 -.55 .10 -.25 -.18 -.36 -.02", _n))
        generate double se = real(word(".12 .20 .25 .15 .09 .30 .22 .28 .11 .17 .19 .33", _n))
        generate double dose = real(word("10 20 30 10 20 30 10 20 30 10 20 30", _n))
        generate byte grp = 1 + mod(_n, 2)
        meta set es se, studylabel(study)
        if "`which'" == "metareg" meta regress dose
    }
    else if "`which'" == "metabin" {
        * ten trials: successes and failures, treated and control
        clear
        set obs 10
        generate int n11 = real(word("12 8 20 15 9 30 11 14 22 7", _n))
        generate int n12 = real(word("38 42 60 35 41 70 39 36 58 43", _n))
        generate int n21 = real(word("18 10 28 22 10 41 17 15 30 12", _n))
        generate int n22 = real(word("32 40 52 28 40 59 33 35 50 38", _n))
        meta esize n11 n12 n21 n22
    }
    else {
        display as error "mq_data: `which'?"
        exit 198
    }
end
