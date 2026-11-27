"""The served application's tests of test_unlabelled_variables.py.

Split from test_unlabelled_variables.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_unlabelled_variables.py.
"""
import pytest  # noqa: F401

import test_unlabelled_variables as _src
from split_helpers import helpers_of
from test_unlabelled_variables import (  # noqa: F401
    _app_module, _build, _dashboard, _filter, _fire, _key, _one,
    _profile, _saved, _sc, _served, _spec, _widget_titles, _write_data,
    re)


class TestBothModesNameAnUnlabelledVariable(helpers_of(_src.TestBothModesNameAnUnlabelledVariable)):
    def test_the_modes_agree(self, tmp_path):
        dp = _write_data(tmp_path)
        spec = _dashboard()
        saved = _saved(tmp_path, spec, dp)
        served = _served(tmp_path, spec, dp)
        a = sorted(_profile("saved", saved), key=_key)
        b = sorted(_profile("served", served), key=_key)
        assert len(a) == 5
        assert a == b
        assert _widget_titles("saved", saved) == \
            _widget_titles("served", served) == ["g", "x"]


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_names_survive_a_move(self, tmp_path):
        """Flipped (WP-30 P1.16): a y title 'y' was wrong because twoway
        draws none when the layers' labels differ (series_label_truth.json
        M08)."""
        spec = _spec([("g1", [_sc(), _sc("y2")], {"hover": "z"})],
                     filters=[_filter("x", "range")])
        doc = _build("served", tmp_path, spec)
        before = _profile("served", doc)
        assert before[0]["x"] == ["x"] and before[0]["y"] == [None]
        assert before[0]["legend"] == ["y", "y2"]
        _fire(doc, "x", (4.0, 24.0))
        assert _profile("served", doc) == before
        assert _widget_titles("served", doc) == ["x"]


class TestTheServedCopy(helpers_of(_src.TestTheServedCopy)):
    def test_the_app_defines_the_helpers(self, tmp_path):
        dp = _write_data(tmp_path)
        _mod, ap = _app_module(tmp_path, _one([_sc()]), dp)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        for name in ("_dash_var_label", "_dash_clean_var_labels",
                     "_dash_filter_base_title"):
            assert f"def {name}(" in src, name
        assert re.search(r"var_labels = _dash_clean_var_labels\(", src)
