"""A date axis's ticks after a filter move, as a real browser places them
(ARCH-4, 28nov2026).

The date-tick model the page runs is generated from its one definition
(dates.ticks; first generated, the page's own text since ARCH-4's E4).  Node runs that script against
stand-ins of the page's models; this file loads the saved page in headless
Chrome, moves the filter there, and requires that no error is reported,
that the move takes effect and that the date axis is ticked again.  The
ticks themselves are the frame's (a browser re-places them from the drawn
ranges), so they are not compared with node's.  When dates.ticks was
generated (28nov2026) eleven such pages built from the code before and
after it were moved in Chrome and held the same ticks; that comparison
needs both trees and is not repeated here.

Chrome is found as ``test/responsive_probe.py`` finds it (``DASH_CHROME``
first).  Without it these tests skip, and a skip is red under
``DASH_STRICT=1``.
"""
import os
import sys
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import responsive_probe  # noqa: E402

#: Headless Chrome: the release tier, not the default run (WP-30 D).
pytestmark = pytest.mark.release
from mode_parity_helpers import _DF, _spec  # noqa: E402
from saved_filter_layers_helpers import _write  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
from stale_cue_browser_helpers import _run_chrome  # noqa: E402

_PROBE = r"""
<script>
(function () {
  const errors = [];
  window.addEventListener("error", (e) => errors.push(String(e.message)));
  function models(type) {
    const out = [];
    for (const doc of window.Bokeh.documents)
      for (const m of doc.all_models)
        if (m.type === type) out.push(m);
    return out;
  }
  function snap() {
    const ticks = models("FixedTicker").map((t) => Array.from(t.ticks))
      .filter((t) => t.length).map((t) => JSON.stringify(t)).sort();
    const status = [];
    for (const d of models("Div"))
      if ((d.tags || []).some((t) => String(t).indexOf("error") >= 0)
          && d.visible) status.push(d.text);
    let rows = 0;
    for (const src of models("ColumnDataSource"))
      for (const k of Object.keys(src.data))
        rows += (src.data[k] || []).length;
    return {ticks: ticks, status: status, errors: errors.slice(), rows: rows};
  }
  function wait() {
    if (!window.Bokeh || !window.Bokeh.documents ||
        !window.Bokeh.documents.length || !models("RangeSlider").length) {
      setTimeout(wait, 100);
      return;
    }
    setTimeout(function () {
      const res = {before: snap()};
      const w = models("RangeSlider")[0];
      w.value = @@VALUE@@;
      w.value_throttled = @@VALUE@@;
      setTimeout(function () {
        res.after = snap();
        const pre = document.createElement("pre");
        pre.id = "r";
        pre.textContent = JSON.stringify(res);
        document.body.appendChild(pre);
      }, 400);
    }, 500);
  }
  wait();
})();
</script>
"""

#: (name, the date variable's format, the move's price range).
CASES = [("daily", "%td", [4500.0, 11385.0]),
         ("daily, a narrow range", "%td", [4700.0, 5800.0]),
         ("weekly", "%tw", [4099.0, 5788.0]),
         ("monthly", "%tm", [4500.0, 11385.0]),
         ("quarterly", "%tq", [4099.0, 5788.0]),
         ("half-yearly", "%th", [4500.0, 11385.0])]


def _files(fmt):
    spec = _spec([plot_for("line", yvar="mpg", xvar="when")],
                 {"filter": "price, type(range)", "formats": {"when": fmt}}, {})
    return _write(spec, _DF)


def _moved(fmt, value):
    """{"before": ..., "after": ...} of the saved page in headless Chrome,
    the price filter moved to *value* in between."""
    import json
    sp, dp = _files(fmt)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        page = dr.DashRenderer(sp, dp).render()
    return _run_chrome(responsive_probe.admit_script(
        page, _PROBE.replace("@@VALUE@@", json.dumps(value))))


class TestInChrome:

    @pytest.mark.parametrize("name,fmt,value", CASES, ids=[c[0] for c in CASES])
    def test_a_move_replaces_the_date_ticks_without_an_error(self, name, fmt,
                                                             value):
        import json
        got = _moved(fmt, value)
        for when in ("before", "after"):
            assert got[when]["errors"] == [], when
            assert got[when]["status"] == [], when
        # the move happened: the page holds fewer rows, and other ticks
        assert got["after"]["rows"] < got["before"]["rows"]
        assert got["after"]["ticks"] != got["before"]["ticks"]
        for text in got["after"]["ticks"]:
            ticks = json.loads(text)
            assert ticks == sorted(ticks) and len(set(ticks)) == len(ticks)
            if fmt == "%td" and min(ticks) > 1e9:
                # a date axis holds epoch milliseconds: whole days
                assert all(t % 86400000 == 0 for t in ticks), ticks
