* Survival graphs: Stata's sts graph with its risk table, the cumulative
* hazard, the curves of a Cox model and its proportional-hazards plot on
* one page.  Stata computes every number; dash draws them.  Under the
* filter the Kaplan-Meier and Nelson-Aalen curves, their bands and the
* numbers at risk are counted again from the patients left; the graphs
* from the Cox model stay as built, and the page says so.
sysuse cancer, clear
stset studytime, failure(died)
dash clear
dash sts graph, by(drug) ci risktable name(km) ///
    title("Survival by drug")
dash sts graph, cumhaz by(drug) name(na) title("Cumulative hazard")
quietly stcox age i.drug
dash stcurve, survival at1(drug = 1) at2(drug = 2) at3(drug = 3) ///
    name(cox) title("Survival from a Cox model")
dash stphplot, by(drug) name(ph) title("Proportional-hazards check")
dash build, saving(survival.html, replace) filter(age, type(range)) ///
    layout(bs: km=7 na=5 / cox=6 ph=6) ///
    title("Survival graphs") ///
    subtitle("Stata's sts graph, stcurve and stphplot")
