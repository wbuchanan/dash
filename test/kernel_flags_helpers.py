"""Helpers of ``test/test_kernel_flags.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_kernel_flags`` takes them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import numpy as np  # noqa: E402
import json  # noqa: E402
from conftest import make_data_json  # noqa: E402


def _pick(sources, *cols):
    for d in sources:
        if set(cols) <= set(d) and len(d[cols[0]]) > 0:
            return {c: np.asarray(d[c], dtype=float) for c in cols}
    return None


def _write_with(df, seq, tmp_path, spec):
    """The spec and *df* written under the next tag of *seq*."""
    tag = next(seq)
    sp = tmp_path / f"s_{tag}.json"
    dp = tmp_path / f"d_{tag}.json"
    sp.write_text(json.dumps(spec))
    dp.write_text(json.dumps(make_data_json(df)))
    return tag, str(sp), str(dp)
