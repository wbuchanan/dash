"""Helpers of ``test/test_data_table.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_data_table`` takes
them back by name."""
import itertools
import json
import os
import sys
import tempfile
import numpy as np
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from conftest import make_data_json  # noqa: E402
from mode_parity_helpers import _spec  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_table_")
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
    "rep": [3.0, np.nan, 3.0, 5.0, 4.0, 3.0, 5.0, 4.0, 3.0, 4.0],
})
_VALUE_LABELS = {"origin": {"0": "Domestic", "1": "Foreign"}}
_LABEL_NAMES = {"foreign": "origin"}
_VAR_LABELS = {"mpg": "Mileage (mpg)", "foreign": "Car origin",
               "price": "Price"}
_FORMATS = {"price": "%8.0gc", "mpg": "%8.0g", "weight": "%8.0gc",
            "foreign": "%8.0g", "rep": "%8.0g"}


def _table_spec(go=None, bo=None, plots=None, if_expr=""):
    return _spec(plots or [plot_for("scatter")],
                 dict({"formats": dict(_FORMATS)}, **(bo or {})),
                 go, None, None, if_expr)


def _write(spec, df=_DF):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(df, _VALUE_LABELS, _LABEL_NAMES,
                                 _VAR_LABELS), fh)
    return tag, sp, dp
