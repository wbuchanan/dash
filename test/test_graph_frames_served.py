"""The served application's tests of test_graph_frames.py.

Split from test_graph_frames.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_graph_frames.py.
"""
import pytest  # noqa: F401

import test_graph_frames as _src
from split_helpers import helpers_of
from test_graph_frames import (  # noqa: F401
    _MLS, _frames_files, _frames_spec, _mls_all, dr, load_app, os,
    plot_for, render_models)


class TestTheFramePage(helpers_of(_src.TestTheFramePage)):
    def test_the_served_app_keeps_each_frames_metadata(self):
        # The served app builds each graph from its frame's view too
        # (D-33-07.m): g2's labels are US/Abroad and its filter column its
        # own frame's values.
        from bokeh.document import Document
        from bokeh.models import LabelSet
        sp, dp = _frames_files(_frames_spec("foreign"))
        ap = os.path.join(os.path.dirname(sp), "app.py")
        dr.ServerAppBuilder(sp, dp).build(ap)
        mod = load_app(ap, "_frames_served_app", draw=False)
        doc = Document()
        mod.make_document(doc)
        texts = [sorted(set(m.source.data[m.text])) for m in _mls_all(doc.models)
                 if isinstance(m, _MLS)]
        assert ["Abroad", "US"] in texts and ["Domestic", "Foreign"] in texts
        fsrc = [list(m.source.data["foreign"]) for m in _mls_all(doc.models)
                if isinstance(m, _MLS)]
        assert [1.0, 0.0, 1.0, 0.0, 1.0] in fsrc

    def test_a_served_move_filters_each_graph_by_its_own_frame(self):
        # A filter move tests each graph's own frame's values (A-27): the
        # Foreign choice keeps g1's foreign == 1 rows and g2's rows whose
        # split column holds 1.
        from bokeh.document import Document
        from bokeh.models import LabelSet, Select
        from mode_parity_helpers import _fire, _widgets_of
        sp, dp = _frames_files(_frames_spec("foreign, type(dropdown)"))
        ap = os.path.join(os.path.dirname(sp), "app.py")
        dr.ServerAppBuilder(sp, dp).build(ap)
        mod = load_app(ap, "_frames_served_move", draw=False)
        doc = Document()
        mod.make_document(doc)
        w = [x for x in _widgets_of(doc) if isinstance(x, Select)][0]
        _fire(w, [v for v, lab in w.options if lab == "Foreign"][0])
        kept = sorted(len(m.source.data["foreign"]) for m in _mls_all(doc.models)
                      if isinstance(m, _MLS))
        assert kept == [2, 3]
        for m in _mls_all(doc.models):
            if isinstance(m, _MLS):
                assert set(m.source.data["foreign"]) == {1.0}

    def test_a_split_plotted_variable_keeps_its_rows(self):
        # The page plan (_ensure_embed) picks rows by qualifier column and
        # cells by column name, so a graph that plots a split variable --
        # missing in the stack's own column on its rows -- keeps every row,
        # drawn at its own frame's values, saved and served.
        from bokeh.document import Document
        from bokeh.models import GlyphRenderer
        spec = _frames_spec()
        for g in spec["graphs"]:
            p = plot_for("scatter", yvar="mpg", xvar="foreign")
            p["qual_col"] = g["qual_col"]
            g["plots"] = [p]
        sp, dp = _frames_files(spec)
        r = render_models(dr.DashRenderer(sp, dp))
        assert list(r.figures["g2"].renderers[0].data_source.data[
            "foreign"]) == [1.0, 0.0, 1.0, 0.0, 1.0]
        ap = os.path.join(os.path.dirname(sp), "app.py")
        dr.ServerAppBuilder(sp, dp).build(ap)
        doc = Document()
        load_app(ap, "_frames_served_plot", draw=False).make_document(doc)
        drawn = sorted(list(m.data_source.data.get("foreign", []))
                       for m in doc.models if isinstance(m, GlyphRenderer))
        assert [1.0, 0.0, 1.0, 0.0, 1.0] in drawn
        assert [0.0, 1.0, 0.0, 1.0, 0.0] in drawn

    def test_a_table_writes_each_frames_text(self):
        # A data table (table) of a graph reading a split variable shows
        # that frame's value labels on its rows, saved and served.
        from bokeh.document import Document
        from bokeh.models import DataTable
        spec = _frames_spec()
        for g in spec["graphs"]:
            g["graph_options"].update(table="on", hover="foreign")
        sp, dp = _frames_files(spec)
        r = dr.DashRenderer(sp, dp)
        col = list(r.df["__dash_tbl_foreign"])
        assert col[:5] == ["Domestic", "Foreign", "Domestic", "Foreign",
                           "Domestic"]
        assert col[5:] == ["Abroad", "US", "Abroad", "US", "Abroad"]
        ap = os.path.join(os.path.dirname(sp), "app.py")
        dr.ServerAppBuilder(sp, dp).build(ap)
        doc = Document()
        load_app(ap, "_frames_served_table", draw=False).make_document(doc)
        texts = [set(m.source.data.get("__dash_tbl_foreign", []))
                 for m in doc.models if isinstance(m, DataTable)]
        assert {"Abroad", "US"} in texts and {"Domestic", "Foreign"} in texts
