"""The served application's tests of test_date_range.py.

Split from test_date_range.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_date_range.py.
"""
import pytest  # noqa: F401

import test_date_range as _src
from split_helpers import helpers_of
from date_range_helpers import (
    _DATES,
    _ISO,
    _MS,
    _PAST,
    _filter,
    _frame,
    _iso,
    _outside,
    _served,
    _spec,
    _write)
from test_date_range import (
    _LABELLED,
    _LABELS,
    _count,
    _drawn_date,
    _mls_select,
    dr,
    json,
    make_data_json,
    math,
    os,
    pd,
    warnings)


class TestHostileDateValues(helpers_of(_src.TestHostileDateValues)):
    def test_a_hostile_date_in_the_data_file_is_one_missing_point(
            self, tmp_path):
        """Through the real input, the data JSON: Infinity, -Infinity, NaN
        and 1e400 (which json reads as an infinity) are what a hand-made
        file can hold that Stata cannot, and a markup string is text where
        a date belongs.  Each is missing alone; the markup reaches no model
        of either mode's document."""
        bad = "<img src=x onerror=alert(1)>"
        data = make_data_json(_frame([14977.0 + i for i in range(8)]))
        rows = data["StataJSON"]["values"]
        rows[1]["date"], rows[2]["date"] = math.inf, -math.inf
        rows[3]["date"], rows[4]["date"] = 7.77e77, 1e300
        rows[5]["date"], rows[6]["date"] = math.nan, bad
        # json writes an infinity as Infinity and NaN as NaN, and reads
        # 1e400 back as an infinity.
        text = json.dumps(data).replace("7.77e+77", "1e400")
        spec = _spec([{"type": "scatter", "yvar": "close", "xvar": "date",
                       "options": {"mlabel": "date"}}],
                     filters=[_filter("range")], csv=True)
        sp, dp = _write(tmp_path, spec, {})
        with open(dp, "w", encoding="utf-8") as fh:
            fh.write(text)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            r = dr.DashRenderer(sp, dp, os.path.join(str(tmp_path), "o.html"))
            html = r.render()
        # `display %tdCCYY-NN-DD 14977' 2001-01-02, 14984 2001-01-09.  The
        # dataset holds each hostile value as a missing date, alone, and the
        # scatter draws the two dates, as twoway leaves out a missing x.
        assert [_iso(v) for v in r.df["date"]] == [
            "2001-01-02", None, None, None, None, None, None, "2001-01-09"]
        assert _drawn_date(r.figures["g1"]) == ["2001-01-02", "2001-01-09"]
        counts = _outside(str(w.message) for w in caught)
        # 1e300 alone: the data file's reader (_dash_read_data_json, S3
        # batch) reads Infinity, -Infinity and 1e400 as missing, as Stata,
        # which holds no infinity, would hold them, so only 1e300 reaches
        # the date conversion as a number outside Stata's range.  NaN and
        # the text are missing values, as text in a numeric column is.
        assert _count(counts) == 1
        assert "<html" in html.lower() and bad not in html
        doc, _w = _served(tmp_path, spec, json.loads(text))
        assert bad not in json.dumps(doc.to_json(), default=str)


class TestTheServedAppWritesThePlaceholder:

    def test_the_marker_labels_write_the_placeholder_as_a_date(self, tmp_path):
        # GAPS2 E3/G6, WP-28 S12: _LABELS is Stata's %td text now.
        doc, _w = _served(tmp_path, _spec(_LABELLED), _frame())
        (ls,) = list(_mls_select(doc))
        assert list(ls.source.data[ls.text]) == _LABELS

    def test_a_by_panel_of_the_placeholder_is_titled_with_its_date(
            self, tmp_path):
        from bokeh.models import Plot
        df = pd.DataFrame({"date": [14977.0, 14977.0, 2936549.0, 2936549.0],
                           "close": [1.0, 2.0, 3.0, 4.0],
                           "x": [1.0, 2.0, 3.0, 4.0]})
        spec = _spec([{"type": "scatter", "yvar": "close", "xvar": "x",
                       "options": {}}], graph_options={"by": "date"})
        doc, _w = _served(tmp_path, spec, df)
        # Flipped (WP-30 P1.15a): the date is the panel's label row.
        from by_panel_probe import panel_label
        titles = sorted(panel_label(p) for p in doc.select({"type": Plot})
                        if panel_label(p))
        # Flipped (WP-41 BY-16): twoway writes the number; a date past 2262
        # is no "(missing)".
        assert titles == ["14977", "2936549"]

    def test_the_download_writes_the_placeholder(self, tmp_path):
        """Under pandas 3 the click raised OverflowError out of
        Timestamp.value; under 2.3 every date downloaded empty."""
        from export_helpers import _csv_source, _served_file
        spec = _spec(_LABELLED, filters=[_filter("range", "close")], csv=True)
        doc, _w = _served(tmp_path, spec, _frame())
        lines = _served_file(doc, {}).split("\r\n")
        assert list(_csv_source(doc).data["date"]) == _MS
        assert [ln.split(",")[0] for ln in lines[1:6]] == _ISO

    def test_a_value_past_statas_range_downloads_empty_alone(self, tmp_path):
        from export_helpers import _csv_source, _served_file
        spec = _spec(_LABELLED, csv=True)
        doc, _w = _served(tmp_path, spec, _frame(_DATES[:4] + [_PAST]))
        lines = _served_file(doc, {}).split("\r\n")
        assert list(_csv_source(doc).data["date"]) == _MS[:4] + [None]
        assert [ln.split(",")[0] for ln in lines[1:6]] == _ISO[:4] + [""]


class TestADateColorvarUnderALayersIf(helpers_of(_src.TestADateColorvarUnderALayersIf)):
    # Parametrized over both formats: written in test_date_range.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_colorlevels_cut_the_layers_dates = _src.TestADateColorvarUnderALayersIf.test_colorlevels_cut_the_layers_dates
    test_the_key_spans_the_layers_dates = _src.TestADateColorvarUnderALayersIf.test_the_key_spans_the_layers_dates
