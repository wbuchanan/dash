"""The served application's tests of test_image_panel.py.

Split from test_image_panel.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_image_panel.py.
"""
import pytest  # noqa: F401

import test_image_panel as _src
from split_helpers import helpers_of
from test_image_panel import (  # noqa: F401
    _image_divs, _models, _served_doc, _spec, dr, render_models,
    warnings)


class TestTheServedApp(helpers_of(_src.TestTheServedApp)):
    def test_same_div(self, tmp_path):
        sp, dp = _spec(tmp_path, layout="1 2")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = render_models(dr.DashRenderer(sp, dp))
        saved = _image_divs(_models(r._last_layout_root))
        doc, src = _served_doc(tmp_path, sp, dp)
        served = _image_divs([m for root in doc.roots
                              for m in root.references()])
        assert len(saved) == len(served) == 1
        assert served[0].text == saved[0].text
        assert '<a href="scatter.html">' in served[0].text
        assert served[0].html_attributes == saved[0].html_attributes
        for fn in ("_dash_image_html", "_dash_image_div",
                   "_dash_image_link_ok"):
            assert f"def {fn}(" in src, fn
        # The app reads no file: the embedded spec carries the address.
        assert "svg_truth_smoke" not in src
        assert "def _dash_image_check(" not in src


class TestNoImage:

    def test_spec_and_page_unchanged(self, tmp_path):
        sp, dp = _spec(tmp_path, images=False, layout="1 1")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = render_models(dr.DashRenderer(sp, dp))
        assert "images" not in r.master_spec
        assert r.image_divs == {}
        assert _image_divs(_models(r._last_layout_root)) == []
        capped = dr._dash_cap_spec({"graphs": [], "kpis": [],
                                    "build_options": {}}, dr._dash_limits({}))
        assert "images" not in capped
        doc, _ = _served_doc(tmp_path, sp, dp)
        assert _image_divs([m for root in doc.roots
                            for m in root.references()]) == []
