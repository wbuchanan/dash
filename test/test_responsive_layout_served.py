"""The served application's tests of test_responsive_layout.py.

Split from test_responsive_layout.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_responsive_layout.py.
"""
import pytest  # noqa: F401

import test_responsive_layout as _src
from split_helpers import helpers_of
from test_responsive_layout import (  # noqa: F401
    FAMILIES, SERVED, WIDTHS, _SEQ, _TMP, _check, _chrome, _css,
    _saved_page, _served_doc, _served_page, _shares_the_width, _write,
    dr, os, rp, warnings)


class TestServedDocumentsFitInChrome(helpers_of(_src.TestServedDocumentsFitInChrome)):
    @pytest.mark.parametrize("name", SERVED)
    def test_served_document_fits(self, name):
        chrome = _chrome()
        page = _served_page(FAMILIES[name])
        _check("served " + name, rp.measure_many(page, WIDTHS, chrome))


class TestTheProbe(helpers_of(_src.TestTheProbe)):
    def test_with_probe_admits_itself_under_both_policies(self):
        """WP-30 P1.29: a saved page runs only the scripts its policy names
        by hash, a served page only those carrying its nonce; the probe is
        admitted on the page copy under test, and nothing else changes."""
        import base64
        import hashlib
        body = rp.PROBE_JS.split(">", 1)[1].rsplit("</script>", 1)[0]
        digest = base64.b64encode(hashlib.sha256(
            body.encode("utf-8")).digest()).decode("ascii")
        saved = ("<html><head>" + dr._dash_saved_head([])
                 + "</head><body>x</body></html>")
        out = rp.with_probe(saved)
        assert ("script-src 'sha256-%s' 'unsafe-eval'" % digest) in out
        assert out.replace("'sha256-%s' " % digest, "", 1) == \
            saved.replace("</body>", rp.PROBE_JS + "</body>")
        n = "Nonce_-" * 4
        served = ("<html><head>" + dr._dash_csp_meta(dr._dash_csp_served(n))
                  + "</head><body>x</body></html>")
        out = rp.with_probe(served)
        assert '<script nonce="%s">' % n in out
        assert out.count("nonce-%s" % n) == 1
        assert "sha256" not in out


class TestTheServedPageCarriesTheSavedPagesHead:
    """WP-28 E14: the served page declares the saved page's viewport meta,
    after its Content-Security-Policy meta -- no Chrome needed; this is
    what lets the Chrome measurements below trust the served template."""

    def test_viewport_and_policy(self):
        page = _served_page(FAMILIES["bs_cards"])
        assert page.count(dr._DASH_VIEWPORT_META) == 1
        csp_at = page.lower().find('http-equiv="content-security-policy"')
        assert csp_at >= 0
        assert csp_at < page.index(dr._DASH_VIEWPORT_META)


@pytest.mark.release  # headless Chrome (WP-30 D)
class TestTheServedBsGridReflowsAsTheSavedOne:
    """WP-28 E14: between 768 and 991 px a served layout(bs) grid takes the
    saved page's half rows and KPI cell minimum heights.  The saved page's
    flex-wrap CSS gets this for free; the served GridBox gets one
    stylesheet (_dash_bs_grid_css) built from the same numbers.  Measured
    25sep2026 (dash_render.py Evidence item 4): a served span-3 KPI card
    went from four across at every width to two per line at 768, four
    across again at 1440, and one per line at 375 -- matching the saved
    page's card and canvas counts and widths at every one.

    Cell HEIGHT is a floor (min-height), not a fixed height, and the two
    pages' cards are not byte-identical DOM (a saved card sits inside an
    extra .db-col wrapper; a served card's own host element carries the
    class): measured, the served cell sits almost exactly at the floor
    (130/130/122 at 1440/768/375) while the saved one is a few pixels
    above it at 768/1440 (132) and further above it at 375 (132, where the
    card's own content -- not the floor -- decides the height).  Both
    still meet AC-10.4's floor (>= 130 from 768, >= 120 below it) in both
    modes, which is what is asserted; a byte-identical height is not.
    """

    @pytest.mark.parametrize("name", ["bs_cards", "bs_facet"])
    def test_cards_and_canvases_agree(self, name):
        chrome = _chrome()
        saved = rp.measure_many(_saved_page(FAMILIES[name]), WIDTHS, chrome)
        served = rp.measure_many(_served_page(FAMILIES[name]), WIDTHS,
                                 chrome)
        for w in WIDTHS:
            s, v = saved[w], served[w]
            assert s["kpis"] == v["kpis"], (w, "kpis", s["kpis"], v["kpis"])
            assert s["canvases"] == v["canvases"], (
                w, "canvases", s["canvases"], v["canvases"])
            s_widths = sorted(c[0] for c in s["cells"])
            v_widths = sorted(c[0] for c in v["cells"])
            assert len(s_widths) == len(v_widths) == s["kpis"]
            for a, b in zip(s_widths, v_widths):
                assert abs(a - b) <= 24, (w, s_widths, v_widths)
            for mode, cells in (("saved", s["cells"]), ("served", v["cells"])):
                for cw, ch, cls in cells:
                    frac = cw / w
                    if w == 1440:
                        assert frac < 0.30, (w, mode, cw)
                    elif w == 768:
                        assert 0.40 <= frac <= 0.60, (w, mode, cw)
                    else:
                        assert frac > 0.90, (w, mode, cw)
                    min_h = 130 if w >= 768 else 120
                    assert ch >= min_h, (w, mode, ch)
                    assert cls == "db-cell-h-sm", (w, mode, cls)


class TestEveryGridIsReflowed(helpers_of(_src.TestEveryGridIsReflowed)):
    @pytest.mark.parametrize("name", ["grid_3x2_filters", "tabs_facet",
                                      "bs_facet", "grid_filters_left"])
    def test_served_grids(self, name):
        from bokeh.models import GridBox, GridPlot, Row
        doc = _served_doc(FAMILIES[name])
        models = [m for root in doc.roots for m in root.references()]
        grids = [m for m in models if isinstance(m, GridPlot)]
        for g in grids:
            assert _shares_the_width(g.cols), g.cols
        boxes = [m for m in models if type(m) is GridBox]
        for b in boxes:
            assert "@media (max-width: 767.98px)" in _css(b)
        assert grids or boxes
        for x in (m for m in models if isinstance(m, Row)):
            assert "flex-wrap: wrap" in _css(x)

    def test_the_app_copies_the_helper_and_its_constants(self):
        _, sp, dp = _write(FAMILIES["grid_3x2_filters"])
        ap = os.path.join(_TMP, "app_src_%d.py" % next(_SEQ))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        src = open(ap).read()
        assert "def _dash_reflow(" in src
        assert "_DASH_MIN_COLUMN_PX = 240" in src
        assert "_DASH_BS_STACK_BELOW_PX = 768" in src
        # the grid's tools in a fixed order since 09de8eee (BUGS.md, "A
        # page lists some of its models in an order that differs from one
        # run to the next")
        assert "_dash_reflow(_dash_tool_order(gridplot(grid_rows" in src
        assert "_dash_reflow(row(filter_widgets" in src


class TestTheSidebarPassesBokehValidation(helpers_of(_src.TestTheSidebarPassesBokehValidation)):
    # Parametrized over both formats: written in test_responsive_layout.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_validation_warning = _src.TestTheSidebarPassesBokehValidation.test_no_validation_warning
    test_the_sidebar_keeps_its_fixed_width = _src.TestTheSidebarPassesBokehValidation.test_the_sidebar_keeps_its_fixed_width
