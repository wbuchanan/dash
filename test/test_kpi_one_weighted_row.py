"""A weighted KPI's skewness and kurtosis over one row are missing (BUGS.md
"A weighted KPI's skewness and kurtosis over one row read 1 or -1").

Stata's summarize, detail gives r(skewness) missing over one observation
(test/fixtures/kpi_pctile_truth.json, scope "one"), and r(kurtosis) with
it.  DashRenderer._kpi_statistic divided m3 by m2^1.5 whatever the count:
with a weight the mean of one value carries the weight's rounding (an
aweight scaled to sum to 1, an iweight's w v / w), so the deviation was a
rounding residue and the ratio came out as 1 or -1 -- the card read 1
where Stata reads "." (found 01dec2026 by ARCH-4 option B's comparison of
the two copies: the page's dash_apply_kpis asks for two rows).
"""
import math
import os
import sys

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..")))

import dash_render as dr  # noqa: E402

# (value, weight, weight kind): each read 1 or -1 before the fix
_ROWS = [(9.0, 1.5403466578537677, "aweight"), (0.1, 0.37, "iweight"),
         (999999725.8621446, 2.3, "iweight")]


@pytest.mark.parametrize("stat", ["skewness", "kurtosis"])
@pytest.mark.parametrize("value,weight,kind", _ROWS)
def test_one_weighted_row_has_no_shape(stat, value, weight, kind):
    got = dr.DashRenderer._kpi_statistic(pd.Series([value]), stat,
                                         np.array([weight]), kind)
    assert math.isnan(got)
