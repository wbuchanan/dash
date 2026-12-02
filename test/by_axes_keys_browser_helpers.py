"""Helpers of ``test/test_by_axes_keys_browser.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_by_axes_keys_browser`` takes
them back by name."""
import json
import os
import sys
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import responsive_probe  # noqa: E402
import by_grid_helpers as tg  # noqa: E402
import dash_render as dr  # noqa: E402
import by_axes_keys_helpers as bk_h  # noqa: E402


def _page(mode, spec):
    if mode == "saved":
        tag = next(bk_h._SEQ)
        a = os.path.join(bk_h._TMP, "b_%d.json" % tag)
        b = os.path.join(bk_h._TMP, "bd_%d.json" % tag)
        with open(a, "w") as fh:
            json.dump(spec, fh)
        with open(b, "w") as fh:
            json.dump(tg._data(), fh)
        return dr.DashRenderer(a, b).render()
    from bokeh.embed import file_html
    from bokeh.resources import INLINE
    _roots, _n, owner = bk_h._build(mode, spec)
    return file_html(owner, INLINE, "served")


def _measure(mode, spec, js, widths=(1400,)):
    mp = pytest.MonkeyPatch()
    mp.setattr(responsive_probe, "PROBE_JS", js)
    try:
        return responsive_probe.measure_many(_page(mode, spec), widths)
    finally:
        mp.undo()
