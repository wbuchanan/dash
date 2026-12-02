"""Helpers of ``test/test_statistical_helpers.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_statistical_helpers`` takes
them back by name."""
import os
import sys
import numpy as np
from bokeh.models import ColumnDataSource
from bokeh.plotting import figure
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import dash_render as dr  # noqa: E402
GM = dr.GlyphMapper
_ILLCOND_Y = [
    14.198068574746552, 13.747641004371854, 14.895638377904751, 15.636445238065521,
    16.424046532489644, 15.469706399321808, 14.879352679463768, 14.719219644655722,
    16.32474577073459, 17.282783042958577, 15.992768775844722, 14.558671335969228,
    14.905734794563912, 17.53601908899911, 16.21088244050861, 14.347865157560413,
    16.068303807182975, 15.06077402655525, 15.666711905938445, 15.879994176723141,
    15.726686628367757, 17.06537847035329, 16.52091402807471, 16.066568741967394,
    17.137637826557118, 17.629855307061323, 15.228976628594323, 16.687269873634506,
    16.035252643955985, 16.91484477513797, 15.870581253246142, 17.25269039403759,
    17.266114258955934, 17.071662249041513, 16.400073494879756, 17.123809669526906,
    16.500671098304288, 16.308791253795263, 17.960785732459893, 16.698650062108634,
    19.050296101178294, 18.668587655873836, 16.02618330755028, 18.368128869412487,
    17.066283372418955, 18.27305722015827, 18.35563199256942, 16.39557021176888,
    18.22257747623423, 18.272209968600606, 19.562000531843097, 17.490553192043784,
    19.482041897845683, 17.71702723696359, 18.55670910730008, 18.11952683157779,
    20.48073128892167, 19.672213099788294, 21.607732502845213, 19.889916379082322,
    20.164992733719174, 20.23268287626534, 18.857388464090448, 19.46597155336162,
    20.958388867744628, 19.283449234827028, 19.9407995312911, 19.80277653958271,
    20.50521649283274, 19.60309125805263, 19.887638111243152, 20.354381428672152]
# ======================================================================
# histogram, discrete: the top value folds into the last bar
# ======================================================================
# twoway__histogram_gen.ado:200-203: midbin = floor((v - min)/h), and a
# value landing one past the last bin is folded back into it (`replace
# midbin = bin-1 if midbin == bin').  With discrete the grid is min - h/2
# and int((max - min)/h + .5) bins, so a width() coarser than the data's
# spacing leaves the maximum past the last edge -- and dash dropped it:
# `histogram mpg, discrete width(3)' lost the 41-mpg car and drew every
# density bar 74/73 too tall (the WP-18 review, 23sep2026).
_AUTO_MPG = [22, 17, 22, 20, 15, 18, 26, 20, 16, 19, 14, 14, 21, 29, 16, 22,
             22, 24, 19, 30, 18, 16, 17, 28, 21, 12, 12, 14, 22, 14, 15, 18,
             14, 20, 21, 19, 19, 18, 19, 24, 16, 28, 34, 25, 26, 18, 18, 18,
             19, 19, 19, 24, 17, 23, 25, 23, 35, 24, 21, 21, 25, 28, 30, 14,
             26, 35, 18, 31, 18, 23, 41, 25, 25, 17]


def _hist(values, opts, weights=None):
    data = {"v": [float(v) for v in values]}
    if weights is not None:
        data["w"] = [float(w) for w in weights]
        opts = dict(opts, weight="fweight", wexp="w")
    r = GM().map_histogram(figure(), ColumnDataSource(data), "v", dict(opts))
    d = r.data_source.data
    return (np.asarray(d["top"], dtype=float), np.asarray(d["left"], dtype=float),
            np.asarray(d["right"], dtype=float), r)
# ======================================================================
# lowess at its edges, against Stata (the WP-18 review, 23sep2026)
# ======================================================================
_AUTO_WEIGHT = [2930, 3350, 2640, 3250, 4080, 3670, 2230, 3280, 3880, 3400,
                4330, 3900, 4290, 2110, 3690, 3180, 3220, 2750, 3430, 2120,
                3600, 3600, 3740, 1800, 2650, 4840, 4720, 3830, 2580, 4060,
                3720, 3370, 4130, 2830, 4060, 3310, 3300, 3690, 3370, 2730,
                4030, 3260, 1800, 2200, 2520, 3330, 3700, 3470, 3210, 3200,
                3420, 2690, 2830, 2070, 2650, 2370, 2020, 2280, 2750, 2130,
                2240, 1760, 1980, 3420, 1830, 2050, 2410, 2200, 2670, 2160,
                2040, 1930, 1990, 3170]
_AUTO_FOREIGN = [0] * 52 + [1] * 22
# ======================================================================
# lpoly's grid and its degree, against Stata (the WP-18 review, 23sep2026)
# ======================================================================
_AUTO_PRICE = [4099, 4749, 3799, 4816, 7827, 5788, 4453, 5189, 10372, 4082,
               11385, 14500, 15906, 3299, 5705, 4504, 5104, 3667, 3955, 3984,
               4010, 5886, 6342, 4389, 4187, 11497, 13594, 13466, 3829, 5379,
               6165, 4516, 6303, 3291, 8814, 5172, 4733, 4890, 4181, 4195,
               10371, 4647, 4425, 4482, 6486, 4060, 5798, 4934, 5222, 4723,
               4424, 4172, 9690, 6295, 9735, 6229, 4589, 5079, 8129, 4296,
               5799, 4499, 3995, 12990, 3895, 3798, 5899, 3748, 5719, 7140,
               5397, 4697, 6850, 11995]
_N = None
_AUTO_REP78 = [3, 3, _N, 3, 4, 3, _N, 3, 3, 3, 3, 2, 3, 3, 4, 3, 2, 2, 3, 5,
               2, 2, 2, 4, 3, 3, 3, 3, 4, 4, 3, 3, 4, 3, 4, 3, 3, 4, 3, 1, 3,
               3, 5, 3, _N, 2, 4, 1, 3, 3, _N, 2, 5, 3, 4, 4, 5, 4, 4, 3, 5, 4,
               4, _N, 3, 5, 5, 5, 5, 4, 5, 4, 4, 5]
_AUTO_REP78 = [np.nan if v is None else float(v) for v in _AUTO_REP78]


def _lp_xy(mapper, x, y, opts, view=None, dataset_rows=None):
    import pandas as pd
    gm = GM()
    if dataset_rows is not None:
        gm.dataset = pd.DataFrame({"row": np.arange(dataset_rows)})
    fig = figure()
    getattr(gm, mapper)(fig, ColumnDataSource({"x": list(x), "y": list(y)}),
                        "y", "x", dict(opts), view=view)
    for r in fig.renderers:
        d = r.data_source.data
        if "x_lp" in d and "y_lp" in d:
            return np.asarray(d["x_lp"], dtype=float), np.asarray(d["y_lp"], dtype=float)
    raise AssertionError("no lpoly line")
