"""The served application's tests of test_export.py.

Split from test_export.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_export.py.
"""
import pytest  # noqa: F401

import test_export as _src
from split_helpers import helpers_of
from export_helpers import (
    _DF,
    _button,
    _click,
    _csv_source,
    _export_spec,
    _saved,
    _saved_file,
    _served,
    _served_file)
from test_export import ColumnDataSource, _STATE, dr, pd


class TestTheButtonIsThereWhenAsked(helpers_of(_src.TestTheButtonIsThereWhenAsked)):
    def test_the_served_app_has_it_only_with_csv(self, tmp_path):
        assert _button(_served(tmp_path, _export_spec(csv=True))) is not None
        assert _button(_served(tmp_path, _export_spec(csv=False))) is None

    def test_a_dashboard_with_no_filter_downloads_every_row(self, tmp_path):
        r = _saved(tmp_path, _export_spec(csv=True, filters=False))
        text = _saved_file(r, {})
        assert text.count("\r\n") == len(_DF) + 1
        doc = _served(tmp_path, _export_spec(csv=True, filters=False))
        assert _served_file(doc, {}) == text


class TestTheFileHoldsTheFilteredRows(helpers_of(_src.TestTheFileHoldsTheFilteredRows)):
    def test_the_served_app(self, tmp_path):
        doc = _served(tmp_path, _export_spec())
        assert _served_file(doc, _STATE) == self._WANT

    def test_all_rows_before_any_filter_moves_and_the_modes_agree(
            self, tmp_path):
        saved = _saved_file(_saved(tmp_path, _export_spec()), {})
        served = _served_file(_served(tmp_path, _export_spec()), {})
        assert saved == served
        lines = saved.split("\r\n")
        assert lines[0] == "mpg,foreign,make,day"
        assert lines[1] == "22,Domestic,007,2020-01-16"
        assert lines[2] == "17,Foreign,'=cmd(),2020-01-17"
        # The missing mpg is an empty field, the empty string too.
        assert lines[3] == ',Foreign,"a,b",2020-01-18'
        assert lines[4] == "30,Domestic,,"

    @pytest.mark.parametrize("state", [
        {"mpg": (-1.0, 40.0)}, {"foreign": "0"}, {"mpg": (26.0, 40.0)},
        {"foreign": "1", "mpg": (0.0, 1.0)}])
    def test_the_modes_agree_on_every_filter_state(self, tmp_path, state):
        saved = _saved_file(_saved(tmp_path, _export_spec()), state)
        served = _served_file(_served(tmp_path, _export_spec()), state)
        assert saved == served


class TestTheServedDownload(helpers_of(_src.TestTheServedDownload)):
    def test_the_same_rows_twice_are_two_downloads(self, tmp_path):
        doc = _served(tmp_path, _export_spec())
        btn = _button(doc)
        _click(btn)
        first = list(btn.tags)
        _click(btn)
        assert list(btn.tags) != first

    def test_a_burst_of_clicks_is_held_to_the_bucket(self, tmp_path):
        doc = _served(tmp_path, _export_spec())
        btn = _button(doc)
        for _ in range(dr._DASH_CSV_BURST + 3):
            _click(btn)
        assert btn.tags == [dr._DASH_CSV_BURST]

    def test_the_rows_travel_in_the_document(self, tmp_path):
        """A source nothing on the page refers to never reaches the
        browser; the writer's args are what put it in the document."""
        doc = _served(tmp_path, _export_spec())
        src = _csv_source(doc)
        assert src is not None
        assert src in set(doc.select({"type": ColumnDataSource}))

    def test_the_rows_carry_raw_strings_and_epoch_dates(self, tmp_path):
        doc = _served(tmp_path, _export_spec())
        _click(_button(doc))
        data = _csv_source(doc).data
        assert data["make"][0] == "007" and data["make"][3] is None
        assert data["day"][0] == float(pd.Timestamp("2020-01-16").value
                                       // 1_000_000)
        assert data["mpg"][2] is None
        assert dr._ROW_ID_COLUMN not in data


class TestTheHelpers(helpers_of(_src.TestTheHelpers)):
    def test_csv_payload(self):
        m = dr._dash_csv_meta(["mpg", "make", "day"], {"day": "%td"},
                              {"make": True}, {}, {})
        got = dr._dash_csv_payload(_DF, m)
        assert list(got) == ["mpg", "make", "day"]
        assert got["make"][:2] == ["007", "=cmd()"]
        assert got["mpg"][2] is None
        assert got["day"][3] is None
        assert got["day"][0] == float(pd.Timestamp("2020-01-16").value
                                      // 1_000_000)

    def test_frame_filter_mask(self):
        class W:
            def __init__(self, var, kind, value, sentinel="__all__"):
                self._dash_var, self._dash_ftype = var, kind
                self.value, self._dash_sentinel = value, sentinel
        m = dr._dash_frame_filter_mask(_DF, [W("mpg", "range", (18.0, 26.0))])
        assert m.tolist() == [True, False, False, False, True, True]
        m = dr._dash_frame_filter_mask(_DF, [W("mpg", "slider", 25.0)])
        assert m.tolist() == [False, False, False, True, False, True]
        m = dr._dash_frame_filter_mask(_DF, [W("foreign", "dropdown", "0")])
        assert m.tolist() == [True, False, False, True, False, False]
        m = dr._dash_frame_filter_mask(_DF, [W("foreign", "dropdown", 0.0)])
        assert m.tolist() == [True, False, False, True, False, False]
        m = dr._dash_frame_filter_mask(_DF, [W("foreign", "dropdown",
                                               "__all__")])
        assert m.all()
        # A widget with no variable -- the button -- is skipped.
        m = dr._dash_frame_filter_mask(_DF, [object()])
        assert m.all()


class TestAFilterAtItsFullExtentRestrictsNothing(helpers_of(_src.TestAFilterAtItsFullExtentRestrictsNothing)):
    def test_the_served_mask_keeps_missing_values_at_full_extent(self):
        class W:
            def __init__(self, kind, value, start, end):
                self._dash_var, self._dash_ftype = "mpg", kind
                self.value, self.start, self.end = value, start, end
        full = dr._dash_frame_filter_mask(
            _DF, [W("range", (17.0, 30.0), 17.0, 30.0)])
        assert full.all()
        moved = dr._dash_frame_filter_mask(
            _DF, [W("range", (17.0, 29.0), 17.0, 30.0)])
        assert moved.tolist() == [True, True, False, False, True, True]
        assert dr._dash_frame_filter_mask(
            _DF, [W("slider", 17.0, 17.0, 30.0)]).all()

    def test_a_widget_whose_bounds_cannot_be_compared_still_filters(self):
        class W:
            _dash_var, _dash_ftype = "mpg", "range"
            value, start, end = (18.0, 26.0), "a", None
        m = dr._dash_frame_filter_mask(_DF, [W()])
        assert m.tolist() == [True, False, False, False, True, True]
