* Graphs from a fitted model: the diagnostics of a regression, its
* margins and the ROC curve of a logistic model on one page.  Stata fits
* the models and computes every number; dash draws them.  Under the
* filter the points of the cars left out are hidden; the lines, the
* margins and the curve stay as fitted, and the page says so.
sysuse auto, clear
dash clear
quietly regress price mpg weight i.foreign
dash rvfplot, yline(0) name(resid) title("Residuals on fitted values")
dash avplots, name(added) title("Added-variable plots")
quietly margins foreign, at(mpg=(15(5)35))
dash marginsplot, name(margins) title("Predicted price")
quietly logistic foreign mpg weight
dash lroc, name(roc) title("ROC curve of a logistic model")
dash build, saving(model.html, replace) filter(rep78) ///
    layout(bs: resid=6 margins=6 / added=8 roc=4) ///
    title("Graphs from a fitted model") ///
    subtitle("Stata's rvfplot, avplots, marginsplot and lroc")
