"""D80 batch 7: twoway's notes for four BUGS.md entries, measured in
test/fixtures/note_repeat_truth.json (scripts/extract_note_repeat_truth.do).

* "On scatteri without marker labels, mlabalignment(bogus) prints no note;
  twoway prints its class note" (layout): on scatteri, pci and pcarrowi,
  labels in the list or none, a layout word its class does not know prints
  the class line once, the horizontal line before the vertical_text one.
  dash.ado's side is test_wp49_truth.cscript S3B7-1; here the fixture.
* "recast() of two or more pc or rp names: twoway runs the names together
  in its note; dash names them apart" (recast): a value of several words is
  read by its class's flag names, which take their first copy; the words
  kept are the name, else the words taken run together in the flags'
  order.  dash.ado's side is S3B7-2; here the fixture, read with dash.ado's
  own flag tables.
* "msize() with a word twoway does not know on a marker type prints dash's
  own words; twoway names the class symbolsize" (msize): the marker readers
  print twoway's symbolsize sentence, naming the value as twoway names it,
  and a number past the largest double is drawn as msize(0), in silence.
"""
import json
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))

import dash_render as dr  # noqa: E402
import test_option_validation as tov  # noqa: E402
import test_style_value_notes as tsv  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402
from test_size_units import _figure_notes, _marker  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "note_repeat_truth.json"),
          encoding="utf-8") as _fh:
    T = json.load(_fh)

_ADO = os.path.join(os.path.dirname(_HERE), "dash.ado")
_NS = re.compile(r"\(note:  named style (.*) not found in class (\S+), "
                 r"default attributes used\)$")


def _named(row):
    """The (value, class) pairs of a probe's named-style notes, in order."""
    return [m.groups() for m in map(_NS.match, row["notes"]) if m]


class TestTheFixture:

    def test_meta(self):
        m = T["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "keys", "notes"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_note_repeat_truth.do"
        for sec in ("layout", "recast", "msize", "repeat"):
            assert T[sec], sec
            assert {r["rc"] for k, r in T[sec].items()
                    if not k.startswith("by_title_pos")} == {0}, sec


# ===========================================================================
# layout: the immediate types, labels in the list or none
# ===========================================================================

class TestLayout:

    @pytest.mark.parametrize("ptype", ("scatteri", "pci", "pcarrowi"))
    @pytest.mark.parametrize("ctx", ("bare", "lab"))
    def test_an_unknown_word_is_one_class_line(self, ptype, ctx):
        rows = T["layout"]
        for o, cls in (("mlabalignment", "vertical_text"),
                       ("mlabjustification", "horizontal")):
            for w in {"mlabalignment": ("bogus", "t", "BOTTOM"),
                      "mlabjustification": ("bogus", "l", "Right")}[o]:
                row = rows["%s|%s|%s(%s)" % (ptype, ctx, o, w)]
                assert _named(row) == [(w, cls)], row
            ok = {"mlabalignment": "top", "mlabjustification": "right"}[o]
            assert rows["%s|%s|%s(%s)" % (ptype, ctx, o, ok)]["notes"] == []

    @pytest.mark.parametrize("ptype", ("scatteri", "pci", "pcarrowi",
                                       "scatter"))
    def test_the_horizontal_line_comes_first(self, ptype):
        assert _named(T["layout"]["%s|bare|both" % ptype]) == [
            ("bogus", "horizontal"), ("bogus", "vertical_text")]


# ===========================================================================
# recast: a value of several words, read by the class's flag names
# ===========================================================================

def _ado_classes():
    """{class: (flags [(name, minimum)], names read in full)} from dash.ado's
    _dash_recast_opt, its locals expanded."""
    with open(_ADO, encoding="utf-8") as fh:
        ado = fh.read()
    body = ado[ado.index("program define _dash_recast_opt"):]
    body = body[:body.index("\nend\n")]
    yx = re.search(r'local _yx +"([^"]*)"', body).group(1)
    out = {}
    for cls, blk in re.findall(
            r'"`_rc_class\'" == "(\w+)" \{\n(.*?)\n        \}', body, re.S):
        fl = re.search(r'local _rc_flags "([^"]*)"', blk)
        fu = re.search(r'local _rc_full "([^"]*)"', blk)
        if fl and fu:
            out[cls] = ([(e.split(":")[0], int(e.split(":")[1]))
                         for e in fl.group(1).split()],
                        fu.group(1).replace("`_yx'", yx).split())
    return out


def _read(words, flags, full):
    """(name noted or "", name drawn or "") for *words* under the rule."""
    taken, kept = [], []
    for w in words:
        hit = next((n for n, m in flags
                    if len(w) >= m and n[:len(w)] == w), "")
        if hit and hit not in taken:
            taken.append(hit)
        else:
            kept.append(w)
    if kept:
        v = " ".join(kept)
        return ("", v) if v in full else (v, "")
    v = "".join(n for n, _ in flags if n in taken)
    return ("", v) if len(taken) == 1 else (v, "")


_SOURCE_CLASS = {"pc": "yxyxtype", "pci": "yxyxtype", "pcarrowi": "yxyxtype",
                 "pcarrow": "yxyxtype", "rp": "y3xtype", "rps": "y3xtype",
                 "rl": "y2xtype"}


def _recast_rows():
    out = []
    for k, row in sorted(T["recast"].items()):
        if k.startswith("base-"):
            continue
        src = k.split("-", 1)[0]
        words = re.search(r"recast\(([^)]*)\)", row["cmd"]).group(1).split()
        out.append(pytest.param(k, _SOURCE_CLASS[src], words, id=k))
    return out


class TestRecast:

    def test_dash_reads_the_three_classes(self):
        assert set(_ado_classes()) == {"y2xtype", "yxyxtype", "y3xtype"}

    @pytest.mark.parametrize("key, cls, words", _recast_rows())
    def test_the_note_is_twoways(self, key, cls, words):
        flags, full = _ado_classes()[cls]
        noted, _ = _read(words, flags, full)
        row = T["recast"][key]
        if noted:
            assert row["notes"] == [
                "(note:  named style %s not found in class %s, default "
                "attributes used)" % (noted, cls),
                "(note:  %s not found in scheme, default attributes used)"
                % cls], (key, noted)
        else:
            assert row["notes"] == [], (key, row["notes"])

    @pytest.mark.parametrize("key, cls, words", _recast_rows())
    def test_an_unknown_name_falls_back(self, key, cls, words):
        """A name noted draws the class's fallback, as one unknown word
        draws it (pcspike, rpspike, rspike; pci's own spike)."""
        flags, full = _ado_classes()[cls]
        noted, _ = _read(words, flags, full)
        if noted:
            src = key.split("-", 1)[0]
            want = {"pc": "base-pcspike", "pcarrow": "base-pcspike",
                    "pci": "base-pci", "pcarrowi": "base-pci",
                    "rp": "base-rpspike", "rps": "base-rpspike",
                    "rl": "base-rspike"}[src]
            assert T["recast"][key]["equal_to"] == want, key


# ===========================================================================
# msize: the marker readers in twoway's words
# ===========================================================================

def _shown(raw):
    """The value twoway names (msize fixture): ``*abc`` as ``* abc``, a value
    of two words by its first."""
    s = raw.strip()
    if s.startswith("*"):
        return "* " + s[1:].strip()
    return s.split()[0]


_MSIZE_ROWS = [k for k in T["msize"] if not k.startswith("pic|")
               and k.split("|")[0] != "line"]


def _msize_plot(ptype, raw):
    return plot_for(ptype, {"msize": raw})


class TestMsize:

    def test_the_fixture_names_the_value(self):
        for k in _MSIZE_ROWS:
            raw = k.split("|", 1)[1].replace("-", " ") \
                if k.endswith("bogus-other") else k.split("|", 1)[1]
            row = T["msize"][k]
            if raw == "1e400":
                assert row["notes"] == [], k
            else:
                assert _named(row) == [(_shown(raw), "symbolsize")], k

    def test_1e400_draws_msize_0(self):
        p = {k.split("|")[1]: r for k, r in T["msize"].items()
             if k.startswith("pic|")}
        assert p["1e400"]["circle_r"] == p["0"]["circle_r"] \
            == p["*1e400"]["circle_r"] < p["default"]["circle_r"]
        assert p["HUGE"]["circle_r"] == p["medium"]["circle_r"]
        assert all(r["notes"] == [] for k, r in p.items() if k != "HUGE")

    @pytest.mark.parametrize("key", _MSIZE_ROWS)
    def test_twoways_note(self, key):
        ptype, raw = key.split("|", 1)
        if raw == "bogus-other":
            raw = "bogus other"
        warns = tsv._saved([_msize_plot(ptype, raw)])
        assert tsv._lines(warns) == sorted(T["msize"][key]["notes"]), warns
        assert not [w for w in warns if "is not a recognised" in w], warns

    @pytest.mark.parametrize("raw", ("HUGE", "*abc", "inf"))
    def test_served_as_saved(self, raw):
        _, _, std_w, srv_w = tov._both([plot_for("scatter", {"msize": raw})])
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["msize"]["scatter|%s" % raw]["notes"])

    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("raw", ("1e400", "*1e400"))
    def test_a_number_past_the_largest_double(self, mode, raw, tmp_path):
        fig0, _ = _figure_notes(mode, tmp_path,
                                [{"type": "scatter", "yvar": "mpg",
                                  "xvar": "weight",
                                  "options": {"msize": "0"}}])
        fig, notes = _figure_notes(mode, tmp_path,
                                   [{"type": "scatter", "yvar": "mpg",
                                     "xvar": "weight",
                                     "options": {"msize": raw}}])
        assert _marker(fig) == _marker(fig0)
        assert not [n for n in notes if "msize" in n or "symbolsize" in n], \
            notes

    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("raw", ("1500", "1001", "-1500"))
    def test_a_number_past_the_bound_is_dashs_own_note(self, mode, raw,
                                                       tmp_path):
        """twoway draws msize(1500), msize(1001) and msize(-1500), rc 0,
        with no note (note_value_truth.json msize); dash draws the
        scheme's default with its own note, the Resource limits bound
        (sil:SD-11, Q4002-7), never twoway's symbolsize sentence, which
        says twoway cannot read the value.  S3 batch 7 (0383b722) printed
        that sentence for these too."""
        with open(os.path.join(_HERE, "fixtures", "note_value_truth.json"),
                  encoding="utf-8") as fh:
            row = json.load(fh)["msize"]["scatter|%s" % raw]
        assert row["rc"] == 0 and row["notes"] == [], row
        fig0, _ = _figure_notes(mode, tmp_path,
                                [{"type": "scatter", "yvar": "mpg",
                                  "xvar": "weight", "options": {}}])
        fig, notes = _figure_notes(mode, tmp_path,
                                   [{"type": "scatter", "yvar": "mpg",
                                     "xvar": "weight",
                                     "options": {"msize": raw}}])
        assert _marker(fig) == _marker(fig0)
        assert not [n for n in notes if "symbolsize" in n], notes
        assert notes.count("dash: msize(%s) is not a recognised size; "
                           "using the scheme's default." % raw) == 1, notes


# ===========================================================================
# repeat: a note once a by() panel and once a twoway plot
# ===========================================================================

def _saved_go(plots, go=None):
    """The saved page's warnings for *plots* under graph options *go*."""
    import warnings
    import test_mode_parity as tp
    from conftest import render_models
    _, sp, dp = tov._write(tp._spec(plots, None, go))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return sorted(str(w.message) for w in caught)


#: The places the fixture measures that the test data draws: one plot,
#: two y of one plot (dash.ado marks the second y ``seg_y``), two plots,
#: the second of two, under by(foreign), its Total panel added.
def _plots(place, opts):
    o = dict(opts)
    second = dict(o)
    # Flipped (D80 batch 14): the second y holds what dash.ado writes for
    # it -- a stylelist of one element gives it nothing
    # (_dash_stylelist_pick; note_count_truth.json mcolor|scatter|2|bogus)
    # -- where it held the first y's whole options, which dash noted once a
    # plot until a stylelist's note became each y's own.
    later = {k: v for k, v in o.items()
             if k not in dr._DASH_STYLELIST_NOTE_OPTS}
    return {
        "one": [plot_for("scatter", o)],
        "two_y": [plot_for("scatter", o),
                  plot_for("scatter", later, yvar="price", seg_y=2)],
        "two_plots": [plot_for("scatter", o),
                      plot_for("scatter", second, yvar="price")],
        "second_only": [plot_for("scatter", {}),
                        plot_for("scatter", second, yvar="price")],
    }[place.replace("by2_", "").replace("by2", "one")
      .replace("total", "one")]


def _go(place):
    if place == "by2_total":
        return {"by": "foreign, total"}
    return {"by": "foreign"} if place.startswith("by2") else None


#: The plot options whose note dash prints as many times as twoway on one
#: plot (D80 batch 1; the msize() marker reader, batch 7).
_PLOT_FAMILIES = ("lalign(bogus)", "dlalign(bogus)", "mlalign(bogus)",
                  "lstyle(bogus)", "mstyle(bogus)", "msize(bogus)")
_PLOT_PLACES = ("one", "two_y", "two_plots", "by2", "by2_two_plots")


def _repeat_cases():
    out = []
    for probe in _PLOT_FAMILIES:
        for place in _PLOT_PLACES:
            out.append(pytest.param(probe, place, id="%s-%s" % (probe, place)))
    for place in ("second_only", "by2_second_only", "by2_total"):
        out.append(pytest.param("lalign(bogus)", place,
                                id="lalign(bogus)-%s" % place))
    return out


class TestRepeat:

    def test_the_rule(self):
        """Every note twoway prints for one graph it prints once a by()
        panel, and a plot's note once a plot, not once a y."""
        R = T["repeat"]
        for k, row in R.items():
            probe, place = k.split("|")
            one = R.get("%s|one" % probe)
            if one is None or place in ("one", "second_only"):
                continue
            n1 = len(one["notes"])
            panels = {"by2": 2, "by5": 5, "by2_two_plots": 2,
                      "by2_second_only": 2, "by2_total": 3}.get(place, 1)
            plots = 2 if place in ("two_plots", "by2_two_plots") \
                and probe.split("(")[0] not in (
                    "legend", "title", "xlabel", "plotregion",
                    "graphregion", "xtitle", "note") else 1
            if place == "two_y" and probe in ("recast(bogus)",):
                plots = 2  # recast() notes once a y (D80 batch 1)
            assert len(row["notes"]) == n1 * panels * plots, k

    @pytest.mark.parametrize("probe, place", _repeat_cases())
    def test_twoways_count(self, probe, place):
        name, value = probe[:-1].split("(", 1)
        warns = _saved_go(_plots(place, {name: value}), _go(place))
        assert tsv._lines(warns) == sorted(
            T["repeat"]["%s|%s" % (probe, place)]["notes"]), warns

    @pytest.mark.parametrize("probe, go", (
        ("note(N,size(bogus))", {"note": "N, size(bogus)"}),
        ("xlabel(,labcolor(bogus))", {"xlabel": ", labcolor(bogus)"}),
        ("xtitle(X,color(bogus))", {"xtitle": "X, color(bogus)"}),
        ("legend(color(bogus))", {"legend": "color(bogus)"}),
        ("plotregion(margin(bogus))", {"plotregion": "margin(bogus)"})))
    @pytest.mark.parametrize("place", ("one", "two_plots", "by2"))
    def test_a_graph_options_note(self, probe, go, place):
        """A graph option's note is printed once a by() panel and once
        whatever the plots, as twoway prints it."""
        g = dict(go)
        if place == "by2":
            g["by"] = "foreign"
        warns = _saved_go(_plots(place, {}), g)
        assert tsv._lines(warns) == sorted(
            T["repeat"]["%s|%s" % (probe, place)]["notes"]), warns

    @pytest.mark.parametrize("place", ("two_y", "two_plots", "by2",
                                       "by2_two_plots"))
    def test_served_as_saved(self, place):
        _, _, std_w, srv_w = tov._both(
            _plots(place, {"lalign": "bogus"}), _go(place))
        assert tsv._lines(std_w) == tsv._lines(srv_w) == sorted(
            T["repeat"]["lalign(bogus)|%s" % place]["notes"])

    def test_each_copy_is_its_own_text(self):
        """The note channel prints equal texts once (_dash_note_scope): the
        copies of one sentence are numbered, so each is printed."""
        warns = _saved_go(_plots("by2_two_plots", {"lalign": "bogus"}),
                          _go("by2_two_plots"))
        mine = [w for w in warns if "class alignstroke" in w]
        assert len(mine) == len(set(mine)) == 8, mine

    @pytest.mark.parametrize("place", ("one", "two_plots"))
    def test_an_area_style(self, place):
        o = {"astyle": "bogus"}
        plots = [plot_for("area", o)] + (
            [plot_for("area", dict(o), yvar="price")]
            if place == "two_plots" else [])
        warns = _saved_go(plots)
        assert tsv._lines(warns) == sorted(
            T["repeat"]["astyle(bogus)|%s" % place]["notes"]), warns


# ===========================================================================
# parse: the notes dash.ado prints as it parses, once a by() panel (batch 8)
# ===========================================================================

#: The notes dash.ado and dash_parse.mata print as they read the command
#: (D80 batch 8): connect(), recast(), the label layout without labels, a
#: legend()'s ring() and position() and a title's position().  dash.ado
#: prints them for the first panel and writes their texts to the graph's
#: ``repeat_notes``; the renderer prints them again on each later panel.
_PARSE_FAMILIES = ("connect(bogus)", "recast(bogus)", "mlabalignment(bogus)",
                   "legend(ring(x))", "title(T,position(13))",
                   "legend(position(13))")
_PLOT_PARSE = ("connect(bogus)", "recast(bogus)", "mlabalignment(bogus)")


def _texts(notes):
    """A probe's ``(note:  ...)`` lines as the note texts dash.ado writes."""
    return [n[len("(note:  "):-1] for n in notes]


def _in_order(warns):
    """The class notes among *warns*, as twoway prints them, in order."""
    out = []
    for w in warns:
        m = tsv._NOTE.match(w)
        if m:
            out.append("(note:  %s)" % m.group(1))
    return out


def _modes(plots, go, extra):
    """(saved, served): each mode's warnings in the order raised, for one
    graph with graph-level keys *extra* (``repeat_notes``, ``by_notes``)
    as dash.ado writes them.  The served app's are its document's."""
    import warnings
    from bokeh.document import Document
    import test_mode_parity as tp
    from conftest import load_app, render_models
    spec = tp._spec(graphs=[("g1", plots, go, extra)])
    _, sp, dp = tov._write(spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        render_models(dr.DashRenderer(sp, dp))
    saved = [str(w.message) for w in caught]
    tag, sp, dp = tov._write(spec)
    ap = os.path.join(tov._TMP, "app_nrep_%s.py" % tag)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(ap)
        mod = load_app(ap, "_nrep_%s" % tag, draw=False)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        mod.make_document(Document())
    return saved, [str(w.message) for w in caught]


def _parse_cases():
    out = []
    for probe in _PARSE_FAMILIES:
        places = ("by2", "by2_total") + (
            ("by2_two_plots",) if probe in _PLOT_PARSE else ())
        for place in places:
            out.append(pytest.param(probe, place, id="%s-%s" % (probe, place)))
    return out


class TestParse:

    def test_the_fixture(self):
        """twoway prints the parse-time notes once each panel -- one
        panel, two, five and a Total panel -- and by()'s own legend() keys'
        once (note_repeat_truth.json repeat; the rule over every row is
        TestRepeat.test_the_rule)."""
        R = T["repeat"]
        for probe in _PARSE_FAMILIES:
            n1 = len(R["%s|one" % probe]["notes"])
            assert n1, probe
            for place, k in (("by1", 1), ("by2", 2), ("by5", 5),
                             ("by2_total", 3)):
                assert R["%s|%s" % (probe, place)]["notes"] == \
                    R["%s|one" % probe]["notes"] * k, (probe, place)
        assert _named(R["by_legend_ring|by2"]) == [("x", "gridringstyle")]
        assert R["by_legend_ring|by2_total"]["notes"] == \
            R["by_legend_ring|by5"]["notes"] == R["by_legend_ring|by2"]["notes"]
        assert _named(R["by_legend_pos|by2"]) == [("13", "clockdir")]
        assert R["by_legend_ring_pos|by2"]["notes"] == (
            R["by_legend_pos|by2"]["notes"] + R["by_legend_ring|by2"]["notes"])

    @pytest.mark.parametrize("key, panels, tail", (
        ("by2|connect_lalign", 2, 0), ("by2|all", 2, 0), ("by2|two_y", 2, 0),
        ("by2|two_plots", 2, 0), ("by5|mlab_ring", 5, 0),
        ("by2_total|parse", 3, 0), ("by2|by_ring", 2, 2),
        ("by2_total|by_ring", 3, 2), ("by2|by_ring_pos", 2, 3)))
    def test_the_order(self, key, panels, tail):
        """twoway prints each panel's notes in turn, the same lines in the
        same order, and by()'s own last (note_repeat_truth.json order)."""
        row = T["order"][key]
        assert row["rc"] == 0, row
        body = row["notes"][:len(row["notes"]) - tail]
        n = len(body) // panels
        assert n and len(body) == n * panels, row
        assert body == body[:n] * panels, row
        if tail:
            assert all("gridringstyle" in s or "clockdir" in s
                       for s in row["notes"][-tail:]), row
        one = {"by2|connect_lalign": "one|connect_lalign",
               "by2|all": "one|all"}.get(key)
        if one:
            assert body[:n] == T["order"][one]["notes"], row

    def test_a_refusal_in_the_first_panel(self):
        """A refusal while the first panel is drawn comes after that
        panel's notes; no later panel's are printed."""
        row = T["order"]["by2|refused"]
        assert row["rc"] == 198, row
        assert _named(row) == [("bogus", "connectstyle"),
                               ("x", "gridringstyle")], row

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


# ===========================================================================
# order: the parse-time notes in twoway's order within a graph (batch 16)
# ===========================================================================

def _pair(value, cls):
    """twoway's class line for *value* and its scheme line."""
    return [(value, cls), ("", "%s:scheme" % cls)]


def _keyed(row):
    """A probe's notes as (value, class) pairs, a scheme line as
    ("", "<class>:scheme")."""
    out = []
    for n in row["notes"]:
        m = _NS.match(n)
        if m:
            out.append(m.groups())
            continue
        m = re.match(r"\(note:  (\S+) not found in scheme, default "
                     r"attributes used\)$", n)
        assert m, n
        out.append(("", "%s:scheme" % m.group(1)))
    return out


def _rounds(edges, four):
    """twoway's title notes: round 1 each edge title's position, then the
    four's (note, caption, subtitle, title, as listed) position; round 2
    each edge title's orientation lines, then each of the four's position
    again followed by its orientation lines.  *edges* and *four* are
    (position or None, orientation or None) in that order."""
    def ori(w):
        return [(w, "tb_orientstyle"), (w, "anglestyle")] if w else []
    r1 = [(p, "clockdir") for p, _ in edges + four if p]
    r2 = [x for _, o in edges for x in ori(o)]
    for p, o in four:
        r2 += ([(p, "clockdir")] if p else []) + ori(o)
    return r1 + r2


class TestParseOrder:
    """BUGS.md "Within a graph dash prints its notes in another order than
    twoway" (D80 batch 16): twoway prints the notes dash reads as it
    parses in its own order (note_repeat_truth.json order, the rows
    without a drawn note).  dash.ado holds a plot's and the titles' notes
    and prints them in that order (dash_parse.mata _dash_pn_start ..
    _dash_pn_flush); test_wp49_truth.cscript S3B16-ord-1 runs dash beside
    twoway on these commands, saved and served."""

    def test_each_y_in_turn(self):
        """A plot's y in turn: recast()'s pair, the label layout's line
        (the first y's), connect()'s, then cmissing()'s."""
        row = T["order"]["one|parse_two_y"]
        assert row["rc"] == 0, row
        y1 = _pair("bogus", "yxtype") + [("bogus", "vertical_text"),
                                         ("bogus", "connectstyle")]
        y2 = _pair("bogus", "yxtype") + [("bogus", "connectstyle")]
        assert _keyed(row) == y1 + y2, row
        row = T["order"]["one|parse_cmissing"]
        each = _pair("bogus", "yxtype") + [("bogus", "connectstyle")] + \
            _pair("bogus", "yesno")
        assert (row["rc"], row["message"]) == (101, "not allowed"), row
        assert _keyed(row) == each * 2, row

    @pytest.mark.parametrize("key, edges, four", (
        ("one|titles4", [], [("15", None), ("16", None), ("14", None),
                             ("13", None)]),
        ("one|titles_orient", [], [("15", "bogus"), ("13", "other")]),
        ("one|titles_edge", [("17", None)], [("16", None), ("13", None)]),
        ("one|titles_edge_last", [("18", "bogus"), ("17", None)],
         [("13", None)])))
    def test_the_title_rounds(self, key, edges, four):
        """The titles in two rounds over note(), caption(), subtitle() and
        title(), whatever the typed order; an edge title's position() in
        the first, before the four, its orientation() in the second
        (l1title() before b2title())."""
        row = T["order"][key]
        assert row["rc"] == 0, row
        assert _keyed(row) == _rounds(edges, four), row

    def test_a_title_refused_in_the_second_round(self):
        """ring() is read in the second round, after its title's
        position(): twoway prints the first round, the refused title's
        position again, ring()'s pair, then its message (dash prints the
        notes it read before the refusal, as read: BUGS.md)."""
        row = T["order"]["one|titles_refused"]
        assert (row["rc"], row["message"]) == (
            198, "option ring() incorrectly specified"), row
        assert _keyed(row) == [("14", "clockdir"), ("13", "clockdir"),
                               ("14", "clockdir")] + _pair("x",
                                                           "gridringstyle")


# ===========================================================================
# order: the drawn notes among the parse-time ones (batch 18)
# ===========================================================================

#: The classes of the notes dash prints as it draws in the order rows:
#: lalign()'s and a title's size().
_DRAWN = ("alignstroke", "gsize")


def _drawn(line):
    return any("not found in class %s," % c in line for c in _DRAWN)


def _held_rows(key, keys, kind="panel"):
    """The fixture row *key*'s notes dash.ado reads as it parses (every line
    but the drawn ones, in twoway's order), as dash.ado hands them to the
    renderer on the one-line form: ``[section, plot, a, b, c, kind,
    text]`` under *keys* (dash_parse.mata _dash_pn_graph .. _dash_pn_json;
    test_wp49_truth.cscript S3B18-ord5-1 runs dash.ado's side)."""
    texts = _texts([n for n in T["order"][key]["notes"] if not _drawn(n)])
    assert len(texts) == len(keys), (key, texts)
    return [list(k) + [kind, t] for k, t in zip(keys, texts)]


#: Each y: recast()'s pair (b 1), the label layout's line (b 2, the first
#: y's), connect()'s (b 3); the legend's after the plots (section 2); the
#: titles' rounds (section 3: round, rank, 1 position 2 orientation).
_Y1 = [(1, 1, 1, 1, 0), (1, 1, 1, 1, 0)]
_ORDER_CASES = {
    "connect_lalign": ([plot_for("scatter", {"lalign": "bogus"})], {},
                       [(1, 1, 1, 3, 0)]),
    "two_y": ([plot_for("scatter", {"lalign": "bogus"}),
               plot_for("scatter", {}, yvar="price", seg_y=2)], {},
              _Y1 + [(1, 1, 1, 2, 0), (1, 1, 1, 3, 0), (1, 1, 2, 1, 0),
                     (1, 1, 2, 1, 0), (1, 1, 2, 3, 0)]),
    "all": ([plot_for("scatter", {"lalign": "bogus"})],
            {"title": "T", "note": "N, size(bogus)"},
            _Y1 + [(1, 1, 1, 2, 0), (1, 1, 1, 3, 0)] + [(2, 0, 0, 0, 0)] * 4
            + [(3, 0, 1, 12, 1), (3, 0, 2, 12, 1)]),
    "titles": ([plot_for("scatter", {"lalign": "bogus"})],
               {"title": "T", "subtitle": "S"},
               [(2, 0, 0, 0, 0)] * 6
               + [(3, 0, 1, 11, 1), (3, 0, 1, 12, 1), (3, 0, 2, 11, 1),
                  (3, 0, 2, 12, 1), (3, 0, 2, 12, 2), (3, 0, 2, 12, 2)]),
}


class TestDrawnOrder:
    """BUGS.md "Within a graph dash prints its notes in another order than
    twoway" (D80 batch 18): twoway prints the notes dash prints as it draws
    among the ones it reads as it parses -- each y's alignstroke pair after
    its recast() pair and before its label layout's line, the plots'
    before the legend's and the titles', a title's size() in the second
    round after its position() (note_repeat_truth.json order).  On the
    one-line form dash.ado hands its notes to the renderer (``held_notes``)
    and the renderer prints them among its own, each figure's in turn
    (_dash_note_hold, _dash_note_release), saved and served alike."""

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

    def test_a_failure_before_any_figure(self, monkeypatch, tmp_path):
        """A render that fails before any figure is drawn still prints the
        notes dash.ado handed over, sorted, before the failure is reported;
        a graph whose figure printed them prints none again
        (_dash_main_noting, _dash_held_on_failure)."""
        import warnings
        import test_mode_parity as tp
        plots, _, keys = _ORDER_CASES["two_y"]
        spec = tp._spec(graphs=[("g1", plots, None, {
            "held_notes": _held_rows("one|two_y", keys)})])
        _, sp, dp = tov._write(spec)

        def boom(self, *args, **kwargs):
            raise RuntimeError("dash_render: boom")

        monkeypatch.setattr(dr.DashRenderer, "_make_figure", boom)
        out = str(tmp_path / "x.html")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with pytest.raises(RuntimeError, match="boom"):
                dr._dash_main_noting(sp, dp, out, "standalone", 5006)
        want = [n for n in T["order"]["one|two_y"]["notes"]
                if not _drawn(n)]
        got = _in_order([str(w.message) for w in caught])
        assert got == want, got
        dr._DASH_NOTE_PLACE.released = {"g1"}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            dr._dash_reset_notes()
            dr._DASH_NOTE_PLACE.released = {"g1"}
            dr._dash_held_on_failure(sp)
        assert _in_order([str(w.message) for w in caught]) == []
