"""Helpers of ``test/test_style_value_notes.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_style_value_notes`` takes
them back by name."""
import json
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))
import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
import option_validation_helpers as tov  # noqa: E402
from conftest import render_models  # noqa: E402
with open(os.path.join(_HERE, "fixtures", "style_value_note_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)
#: One type of each family dash draws: marker, line, bar, dot, range,
#: range marker, contour, paired, immediate, fit, fit with a band,
#: univariate and function.
_FAMILY = ("scatter", "line", "bar", "dot", "rcap", "rscatter", "contour",
           "pcarrow", "pcscatter", "pci", "pcarrowi", "scatteri", "lfit",
           "lfitci", "histogram", "function")
_NOTE = re.compile(r"(?:dash|dash twoway#[0-9]+): ((?:named style .* not "
                   r"found in class \S+|[a-z]+ not found in scheme), default "
                   r"attributes used)$")


def _lines(warns):
    """The class notes among *warns*, as twoway prints them, sorted."""
    out = []
    for w in warns:
        m = _NOTE.match(w)
        if m:
            out.append("(note:  %s)" % m.group(1))
    return sorted(out)


def _saved(plots):
    """The saved page's warnings for *plots*."""
    import warnings
    _, sp, dp = tov._write(tp._spec(plots, None, None))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return sorted(str(w.message) for w in caught)
