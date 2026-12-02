"""The served application's tests of test_series_labels.py.

Split from test_series_labels.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_series_labels.py.
"""
import pytest  # noqa: F401

import test_series_labels as _src
from split_helpers import helpers_of
from series_labels_helpers import _summary
from test_series_labels import (
    Axis,
    Plot,
    _filter,
    _fire,
    _served_doc,
    _spec,
    _write_data,
    dr,
    json,
    load_app,
    plot_for,
    warnings)


#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


class TestKeysAfterAFilterMove:
    def test_served_keys_survive_a_move(self, tmp_path):
        spec = _spec([("g1", [plot_for("scatter", yvar="y", xvar="x"),
                              plot_for("lowess", yvar="y", xvar="x"),
                              plot_for("rcap", yvar1="y1", yvar2="y2",
                                       xvar="x")], {})],
                     filters=[_filter("x", "range")])
        doc = _served_doc(tmp_path, spec, _write_data(tmp_path), "mv")
        figs = [m for r in doc.roots for m in r.select({"type": Plot})]
        before = _summary(figs)
        assert before["keys"] == sorted(["y", "lowess y x", "y1/y2"])
        _fire(doc, "x", (4.0, 24.0))
        assert _summary(figs) == before


class TestTheServedCopy(helpers_of(_src.TestTheServedCopy)):
    def test_the_app_carries_the_key_names(self, tmp_path):
        spec = _spec([("g1", [plot_for("scatter", yvar="y", xvar="x")],
                       {})])
        sp = str(tmp_path / "spec.json")
        with open(sp, "w", encoding="utf-8") as fh:
            json.dump(spec, fh)
        ap = str(tmp_path / "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, _write_data(tmp_path)).build(ap)
        mod = load_app(ap, "_sl_copy_app")
        assert callable(mod._dash_layer_series)
        assert mod._DASH_FIT_KEYS == dr._DASH_FIT_KEYS
        assert callable(mod._dash_axis_default_titles)


class TestTitlesAfterAFilterMove:
    def test_served_titles_survive_a_move(self, tmp_path):
        spec = _spec([("g1", [plot_for("scatter", yvar="y", xvar="x"),
                              plot_for("scatter", yvar="y2", xvar="x")], {}),
                      ("g2", [plot_for("rcap", yvar1="y1", yvar2="y2",
                                       xvar="x")], {})],
                     filters=[_filter("x", "range")])
        doc = _served_doc(tmp_path, spec, _write_data(tmp_path), "tmv")
        figs = [m for r in doc.roots for m in r.select({"type": Plot})]

        def titles():
            return sorted((tuple(str(a.axis_label or "") for a in f.left
                                 if isinstance(a, Axis)),
                           tuple(str(a.axis_label or "") for a in f.below
                                 if isinstance(a, Axis)))
                          for f in figs)
        before = titles()
        assert before == [(("",), ("x",)), (("y1/y2",), ("x",))]
        _fire(doc, "x", (4.0, 24.0))
        assert titles() == before


class TestKeysMatchTwoway(helpers_of(_src.TestKeysMatchTwoway)):
    # Parametrized over both formats: written in test_series_labels.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_keys = _src.TestKeysMatchTwoway.test_keys
    test_the_residuals_still_differ = _src.TestKeysMatchTwoway.test_the_residuals_still_differ


class TestScatteriKeys(helpers_of(_src.TestScatteriKeys)):
    # Parametrized over both formats: written in test_series_labels.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alone_is_hidden_without_legend_on = _src.TestScatteriKeys.test_alone_is_hidden_without_legend_on


class TestTitlesMatchTwoway(helpers_of(_src.TestTitlesMatchTwoway)):
    # Parametrized over both formats: written in test_series_labels.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_titles = _src.TestTitlesMatchTwoway.test_titles
