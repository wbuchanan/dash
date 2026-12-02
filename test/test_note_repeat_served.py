"""The served application's tests of test_note_repeat.py.

Split from test_note_repeat.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_note_repeat.py.
"""
import pytest  # noqa: F401

import test_note_repeat as _src
from split_helpers import helpers_of
from note_repeat_helpers import _modes
from test_note_repeat import (
    T,
    _ORDER_CASES,
    _drawn,
    _go,
    _held_rows,
    _in_order,
    _parse_cases,
    _plots,
    _texts,
    plot_for,
    tov,
    tsv)


class TestMsize(helpers_of(_src.TestMsize)):
    @pytest.mark.parametrize("raw", ("HUGE", "*abc", "inf"))
    def test_served_as_saved(self, raw):
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {"msize": raw})])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["msize"]["scatter|%s" % raw]["notes"])

    # Parametrized over both formats: written in test_note_repeat.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_number_past_the_bound_is_dashs_own_note = _src.TestMsize.test_a_number_past_the_bound_is_dashs_own_note
    test_a_number_past_the_largest_double = _src.TestMsize.test_a_number_past_the_largest_double


class TestRepeat(helpers_of(_src.TestRepeat)):
    @pytest.mark.parametrize("place", ("two_y", "two_plots", "by2",
                                       "by2_two_plots"))
    def test_served_as_saved(self, place):
        _, _, std_w, srv_w = tov._both(
            _plots(place, {"lalign": "bogus"}), _go(place))
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["repeat"]["lalign(bogus)|%s" % place]["notes"])


class TestParse(helpers_of(_src.TestParse)):
    @pytest.mark.parametrize("probe, place", _parse_cases())
    def test_twoways_count(self, probe, place):
        """dash.ado prints the first panel's notes (twoway's one-graph
        notes) and the renderer the later panels', in both modes."""
        first = T["repeat"]["%s|%s" % (
            probe, "two_plots" if place == "by2_two_plots" else "one")]
        plots = [plot_for("scatter", {})] + (
            [plot_for("scatter", {}, yvar="price")]
            if place == "by2_two_plots" else [])
        go = {"by": "foreign, total" if place == "by2_total" else "foreign"}
        saved, served = _modes(plots, go,
                               {"repeat_notes": _texts(first["notes"])})
        want = sorted(T["repeat"]["%s|%s" % (probe, place)]["notes"])
        for mode, warns in (("saved", saved), ("served", served)):
            assert sorted(first["notes"] + _in_order(warns)) == want, \
                (mode, warns)

    def test_each_panel_in_turn(self):
        """A later panel's copies come before that panel's own notes, so
        each panel prints the first panel's lines in the first panel's
        order, as twoway repeats its panels."""
        first = T["repeat"]["connect(bogus)|one"]["notes"]
        saved, served = _modes([plot_for("scatter", {"lalign": "bogus"})],
                               {"by": "foreign"},
                               {"repeat_notes": _texts(first)})
        for mode, warns in (("saved", saved), ("served", served)):
            seq = first + _in_order(warns)
            assert len(seq) == 6 and seq[:3] == seq[3:], (mode, seq)
            assert sorted(seq) == sorted(
                T["order"]["by2|connect_lalign"]["notes"]), (mode, seq)

    @pytest.mark.parametrize("key, go, by_key", (
        ("by2_total|by_ring", "foreign, total", "by_legend_ring|by2"),
        ("by2|by_ring_pos", "foreign", "by_legend_ring_pos|by2")))
    def test_bys_own_notes_once_and_last(self, key, go, by_key):
        """by()'s own legend() keys' notes (``by_notes``) are printed once,
        after every panel's, as twoway prints them."""
        row = T["order"][key]
        mine = T["repeat"][by_key]["notes"]
        rest = row["notes"][:-len(mine)]
        title = "title" in row["cmd"].split("),", 1)[-1]
        first = T["repeat"]["title(T,position(13))|one"]["notes"] \
            if title else []
        saved, served = _modes(
            [plot_for("scatter", {} if title else {"lalign": "bogus"})],
            {"by": go}, {"repeat_notes": _texts(first),
                         "by_notes": _texts(mine)})
        for mode, warns in (("saved", saved), ("served", served)):
            seq = first + _in_order(warns)
            assert seq[-len(mine):] == mine, (mode, seq)
            assert sorted(seq[:-len(mine)]) == sorted(rest), (mode, seq)

    def test_one_graph_prints_no_copy(self):
        """Without by() the renderer prints none of them again: dash.ado
        printed the graph's."""
        first = T["repeat"]["legend(ring(x))|one"]["notes"]
        saved, served = _modes([plot_for("scatter", {})], None,
                               {"repeat_notes": _texts(first)})
        assert _in_order(saved) == _in_order(served) == []


class TestDrawnOrder(helpers_of(_src.TestDrawnOrder)):
    @pytest.mark.parametrize("case", sorted(_ORDER_CASES))
    def test_one_graph(self, case):
        plots, go, keys = _ORDER_CASES[case]
        key = "one|" + case
        saved, served = _modes(plots, dict(go) or None,
                               {"held_notes": _held_rows(key, keys)})
        want = T["order"][key]["notes"]
        for mode, warns in (("saved", saved), ("served", served)):
            assert _in_order(warns) == want, (mode, _in_order(warns))

    @pytest.mark.parametrize("case", ("connect_lalign", "all"))
    def test_each_by_panel(self, case):
        """Each by() panel prints them all, in that order."""
        plots, go, keys = _ORDER_CASES[case]
        go = dict(go, by="foreign")
        saved, served = _modes(plots, go, {
            "held_notes": _held_rows("one|" + case, keys)})
        want = T["order"]["by2|" + case]["notes"]
        assert want == T["order"]["one|" + case]["notes"] * 2
        for mode, warns in (("saved", saved), ("served", served)):
            assert _in_order(warns) == want, (mode, _in_order(warns))

    def test_a_note_once_a_graph(self):
        """A held "note" (dash.ado's _dash_note, printed once a graph) is
        printed by the first panel alone."""
        held = _held_rows("one|connect_lalign", [(1, 1, 1, 3, 0)],
                          kind="note")
        saved, served = _modes([plot_for("scatter", {"lalign": "bogus"})],
                               {"by": "foreign"}, {"held_notes": held})
        one = T["order"]["one|connect_lalign"]["notes"]
        for mode, warns in (("saved", saved), ("served", served)):
            assert _in_order(warns) == one + one[:2], (mode, warns)

    def test_the_plots_before_the_titles(self):
        """With no notes handed over (a graph given name(), whose parse-time
        notes printed when it was defined) the drawn ones still come in
        twoway's order: the plot's alignstroke pair before note()'s gsize
        (one|all)."""
        saved, served = _modes([plot_for("scatter", {"lalign": "bogus"})],
                               {"title": "T", "note": "N, size(bogus)"}, {})
        want = [n for n in T["order"]["one|all"]["notes"] if _drawn(n)]
        assert len(want) == 3, want
        for mode, warns in (("saved", saved), ("served", served)):
            assert _in_order(warns) == want, (mode, _in_order(warns))
