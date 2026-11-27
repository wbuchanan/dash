"""The served application's tests of test_string_plot_variables.py.

Split from test_string_plot_variables.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_string_plot_variables.py.
"""
import pytest  # noqa: F401

from test_string_plot_variables import (  # noqa: F401
    _CASES, _plot, _with_string_column, dr, tp)


class TestAStringPlotVariableIsRefused:

    @pytest.mark.parametrize(
        "ptype,key,plot", _CASES,
        ids=[f"{t}-{k}" for t, k, _ in _CASES])
    def test_in_both_modes(self, monkeypatch, ptype, key, plot):
        _with_string_column(monkeypatch)
        spec = tp._spec(plots=[plot])

        with pytest.raises(dr.DashSpecError) as exc_saved:
            tp._standalone(spec)
        saved_msg = str(exc_saved.value)
        assert "'s'" in saved_msg
        assert ptype in saved_msg
        assert "r(109)" in saved_msg

        with pytest.raises(dr.DashSpecError) as exc_served:
            tp._served(spec)
        served_msg = str(exc_served.value)
        assert "'s'" in served_msg
        assert ptype in served_msg
        assert "r(109)" in served_msg


@pytest.mark.parametrize("key", ["colorvar", "mlabel", "hover", "by"])
def test_a_string_in_an_option_is_not_refused(monkeypatch, key):
    """Control: colorvar(), mlabel(), hover() and by() still take a
    string variable in both renderers -- BR-08.2."""
    _with_string_column(monkeypatch)
    plot = _plot("scatter", yvar="mpg", xvar="weight")
    go = {}
    if key in ("colorvar", "mlabel"):
        plot["options"][key] = "s"
    elif key == "hover":
        go["hover"] = "s"
    elif key == "by":
        go["by"] = "s"
    spec = tp._spec(plots=[plot], graph_options=go)
    r, _w = tp._standalone(spec)
    assert any(name == "g1" or name.startswith("g1__by__")
              for name in r.figures)
    doc, _w2 = tp._served(spec)
    assert doc.roots
