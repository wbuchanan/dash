"""The served application's tests of test_unicode_names.py.

Split from test_unicode_names.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_unicode_names.py.
"""
import pytest  # noqa: F401

import test_unicode_names as _src
from split_helpers import helpers_of
from test_unicode_names import (  # noqa: F401
    RangeSlider, Select, dr, drawn_renderers, make_spec, os, plot_for,
    tp, unicode_df)


class TestFilterOnAUnicodeName(helpers_of(_src.TestFilterOnAUnicodeName)):
    def test_a_range_widget_is_built_in_both_modes(self, unicode_df):
        spec = make_spec([plot_for("scatter")],
                         build_options={"filter": "größe, type(range)"})
        r, saved_w = tp._standalone(spec)
        [w] = [x for x in r.filter_widgets if isinstance(x, RangeSlider)]
        assert "größe" in w.title
        assert not [m for m in saved_w if "refused" in m or "not a valid" in m]
        doc, served_w = tp._served(spec)
        [sw] = list(doc.select({"type": RangeSlider}))
        assert "größe" in sw.title
        assert not [m for m in served_w
                   if "refused" in m or "not a valid" in m]

    def test_a_dropdown_is_built_in_both_modes(self, unicode_df):
        spec = make_spec([plot_for("scatter")],
                         build_options={"filter": "größe, type(dropdown)"})
        r, saved_w = tp._standalone(spec)
        [w] = [x for x in r.filter_widgets if isinstance(x, Select)]
        assert "größe" in w.title
        doc, served_w = tp._served(spec)
        [sw] = list(doc.select({"type": Select}))
        assert "größe" in sw.title
        assert not [m for m in saved_w + served_w
                   if "refused" in m or "not a valid" in m]


class TestByOnAUnicodeName(helpers_of(_src.TestByOnAUnicodeName)):
    def test_panels_are_drawn_in_both_modes(self, unicode_df):
        spec = make_spec([plot_for("scatter")],
                         graph_options={"by": "ausländisch"})
        r, saved_w = tp._standalone(spec)
        assert len(r.figures) == 2, r.figures
        assert not [m for m in saved_w if "drawn without panels" in m]
        doc, served_w = tp._served(spec)
        from bokeh.plotting import figure as _fig
        figs = [f for root in doc.roots for f in root.select({"type": _fig})]
        assert len(figs) == 2, figs
        assert not [m for m in served_w if "drawn without panels" in m]


class TestHoverOnAUnicodeName:

    def test_the_tooltip_field_is_kept_in_both_modes(self, unicode_df):
        spec = make_spec([plot_for("scatter")],
                         graph_options={"hover": "größe"})
        r, saved_w = tp._standalone(spec)
        [fig] = list(r.figures.values())
        from bokeh.models import HoverTool
        [ht] = [t for t in fig.tools if isinstance(t, HoverTool)]
        assert any("größe" in f for _lbl, f in ht.tooltips)
        assert not [m for m in saved_w if "not a plain name" in m]
        doc, served_w = tp._served(spec)
        from bokeh.plotting import figure as _fig
        [sfig] = [f for root in doc.roots for f in root.select({"type": _fig})]
        [sht] = [t for t in sfig.tools if isinstance(t, HoverTool)]
        assert any("größe" in f for _lbl, f in sht.tooltips)
        assert not [m for m in served_w if "not a plain name" in m]


class TestColorvarOnAUnicodeName:

    @staticmethod
    def _has_mapper(renderer):
        fc = renderer.glyph.fill_color
        if isinstance(fc, dict):
            return "transform" in fc
        return getattr(fc, "transform", None) is not None

    def test_colours_are_drawn_in_both_modes(self, unicode_df):
        spec = make_spec([plot_for("scatter",
                                   {"colorvar": "ausländisch"})])
        r, saved_w = tp._standalone(spec)
        [fig] = list(r.figures.values())
        # Flipped (WP-42 CV-7): not the layer's hidden legend proxy.
        [sc] = [rr for rr in drawn_renderers(fig)
               if type(rr.glyph).__name__ == "Scatter"]
        assert self._has_mapper(sc)
        doc, served_w = tp._served(spec)
        from bokeh.plotting import figure as _fig
        [sfig] = [f for root in doc.roots for f in root.select({"type": _fig})]
        [ssc] = [rr for rr in drawn_renderers(sfig)
                if type(rr.glyph).__name__ == "Scatter"]
        assert self._has_mapper(ssc)


class TestTheServedAppCarriesTheCheck:

    def test_the_generated_app_defines_dash_is_stata_name(self):
        spec = make_spec([plot_for("scatter")])
        _tag, sp, dp = tp._write(spec)
        ap = os.path.join(tp._TMP, "app_carries_check_%s.py" % _tag)
        dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert "_dash_is_stata_name" in src
        assert "_DASH_VARNAME_RE" not in src
