"""test_graph_bar_chrome.py -- WP-52 GB-6: dash graph bar in a browser.

The saved page of ``dash graph bar price, over(rep78)`` beside a scatter
of price on mpg, linked, with a dropdown filter on foreign, opened from
disk in headless Chrome: a click on a bar selects its rows in the
scatter and filters nothing; a filter move gives every bar Stata's mean
of the kept rows (``gbar_stats_truth.json``'s ``filtered`` rows) with the
groups and their order kept.  Without Chrome this test skips.
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import responsive_probe  # noqa: E402
import graph_shapes_helpers as gh  # noqa: E402
from graph_shapes_helpers import P  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("no Chrome binary (set DASH_CHROME)",
                allow_module_level=True)

pytestmark = pytest.mark.release

M = P + "members"


class TestPage:

    def test_click_and_filter_recount(self):
        t = gh.truth()
        scatter = {"type": "scatter", "yvar": "price", "xvar": "mpg",
                   "options": {}}
        out = gh.page_path()
        gh.family_page(["b2"], page=out, more=[("sc", [scatter])],
                       link="b2 sc", filters="foreign, type(dropdown)")
        with gh.ShapePage(out) as page:
            rep78 = page.read("Array.from(GS.src('mpg').data.rep78)")
            built = page.read("GS.shapes('%s')[0]" % P)
            rows = len(rep78)
            # -- a click selects the bar's rows and filters nothing ------
            page.click(M, built["pos"][1], built["value"][1] / 2)
            assert page.settle(
                "GS.src('mpg').selected.indices.length", 0) == 8
            assert sorted(page.read("GS.src('mpg').selected.indices")) == [
                i for i, v in enumerate(rep78) if v == 2.0]
            assert page.read("GS.src('mpg').data.rep78.length") == rows
            assert page.read("GS.shapes('%s')[0]" % P)["value"] == \
                built["value"]
            # -- the filter move: domestic cars --------------------------
            page.read("GS.pick('0')")
            now = page.settle("GS.shapes('%s')[0].value" % P, built["value"])
            got = page.read("GS.shapes('%s')[0]" % P)
            assert got["key"] == built["key"] and got["pos"] == built["pos"]
            at = {k: i for i, k in enumerate(got["key"])}
            want = next(f for f in t["filtered"]
                        if f["subset"] == 1 and f["stat"] == "mean")
            seen = 0
            for g in want["groups"]:
                i = at.get(gh.key_of(g["key"]))
                if i is None:       # the missing group: not drawn here
                    continue
                seen += 1
                assert gh.close(now[i], g["value"]), g["key"]
            assert seen == len(at)
            assert page.errors() == []
