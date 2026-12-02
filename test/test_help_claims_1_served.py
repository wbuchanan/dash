"""The served application's tests of test_help_claims_1.py.

Split from test_help_claims_1.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_1.py.
"""
import pytest  # noqa: F401

import test_help_claims_1 as _src
from split_helpers import helpers_of
from help_claims_1_helpers import _ROOT
from test_help_claims_1 import (
    HoverTool,
    _check_tooltips,
    _differences,
    _fields,
    _free_port,
    _health,
    _layer_mpgs,
    _move_to_foreign,
    _prose,
    _saved_figures,
    _served_figures,
    _warned,
    os,
    plot_for,
    signal,
    subprocess,
    sys,
    time,
    tp)

pytestmark = pytest.mark.batch


class TestServeBlocksUntilCtrlC(helpers_of(_src.TestServeBlocksUntilCtrlC)):
    def test_the_launcher_waits_and_ctrl_c_stops_the_server(self, tmp_path):
        _tag, sp, dp = tp._write(tp._spec([plot_for("scatter")]))
        port = _free_port()
        proc = subprocess.Popen(
            [sys.executable, os.path.join(_ROOT, "dash_render.py"),
             "--spec", sp, "--data", dp,
             "--output", str(tmp_path / "app.py"), "--mode", "server",
             "--launch", "--no-browser", "--port", str(port)],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            deadline = time.time() + 90
            up = False
            while time.time() < deadline:
                assert proc.poll() is None, (
                    "the launcher returned while it should be serving:\n"
                    + (proc.stdout.read() or "")[-2000:])
                try:
                    up = _health(port) == 200
                    break
                except Exception:
                    time.sleep(0.5)
            assert up, "the served app never answered /health"
            time.sleep(1.0)
            assert proc.poll() is None, "the launcher did not block"
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=30)
            time.sleep(0.5)
            with pytest.raises(Exception):
                _health(port)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)


class TestEveryFigureHasTooltips(helpers_of(_src.TestEveryFigureHasTooltips)):
    def test_served(self, ptype):
        doc, _w = tp._served(tp._spec([plot_for(ptype)]))
        _check_tooltips(_served_figures(doc), f"served {ptype}")

    def test_the_modes_word_them_alike(self, ptype):
        r, _w = tp._standalone(tp._spec([plot_for(ptype)]))
        doc, _w2 = tp._served(tp._spec([plot_for(ptype)]))
        saved = sorted(str(t.tooltips) for f in _saved_figures(r)
                       for t in f.tools if isinstance(t, HoverTool))
        served = sorted(str(t.tooltips) for f in _served_figures(doc)
                        for t in f.tools if isinstance(t, HoverTool))
        assert saved == served


class TestTheFallbackTooltipIsSafe(helpers_of(_src.TestTheFallbackTooltipIsSafe)):
    def test_no_field_holds_the_name(self, tmp_path, monkeypatch):
        # The control: the same pcspike with a plain name where the hostile
        # one goes is given the segment's tooltip, its four ends as fields,
        # in both modes -- so the reading below does see a segment's fields
        # when dash writes them.
        spec, df = self._spec_and_df("y2plain")
        monkeypatch.setattr(tp, "_DF", df)
        r, _w = tp._standalone(spec)
        doc, _w2 = tp._served(spec)
        for figs in (_saved_figures(r), _served_figures(doc)):
            tools = [t for f in figs for t in f.tools
                     if isinstance(t, HoverTool)]
            assert len(tools) == 1, tools
            assert _fields(tools[0]) == {"mpg", "weight", "y2plain",
                                         "foreign"}, tools[0].tooltips
        spec, df = self._spec_and_df()
        monkeypatch.setattr(tp, "_DF", df)
        r, _w = tp._standalone(spec)
        doc, _w2 = tp._served(spec)
        for figs in (_saved_figures(r), _served_figures(doc)):
            for fig in figs:
                for t in fig.tools:
                    if isinstance(t, HoverTool):
                        assert "<img" not in str(t.tooltips), t.tooltips
                        # `self._BAD not in _fields(t)' stood here, and
                        # could not fail: _fields reads up to the first
                        # `}', so it never returns a string holding one,
                        # and _BAD holds one.  A field built from the name
                        # reads what BokehJS would, "x" -- a column no
                        # renderer carries.  Every field must be one its
                        # renderers carry, and never the hostile column.
                        # (Measured 24sep2026 at a2c7502: dash built no
                        # tooltip for this figure at all, in either mode;
                        # it now builds one of the three plain ends --
                        # test_the_tooltip_is_kept_and_the_column_named.)
                        carried = set()
                        for rd in (t.renderers
                                   if isinstance(t.renderers, list) else []):
                            carried |= set(rd.data_source.data)
                        fields = _fields(t)
                        assert fields and fields <= carried - {self._BAD}, (
                            f"tooltip fields {sorted(fields)} beside the "
                            f"columns its renderers carry {sorted(carried)}"
                            f": {t.tooltips}")

    def test_the_tooltip_is_kept_and_the_column_named(self, monkeypatch):
        (r, w_saved, page), (doc, w_served) = self._run(monkeypatch,
                                                        self._BAD)
        for where, figs, warned in (("saved", _saved_figures(r), w_saved),
                                    ("served", _served_figures(doc),
                                     w_served)):
            tools = [t for f in figs for t in f.tools
                     if isinstance(t, HoverTool)]
            assert len(tools) == 1, f"{where}: {tools}"
            assert _fields(tools[0]) == {"mpg", "weight", "foreign"}, (
                f"{where}: {tools[0].tooltips}")
            notes = [w for w in warned if self._NOTE in w]
            assert len(notes) == 1, f"{where}: {warned}"
            assert "x}<img src=x onerror=alert(1)>" in notes[0], notes
        # Never markup on the page: the name is data there, not HTML.
        assert "<img src=x onerror" not in page

    def test_a_long_or_control_laden_name_is_named_bounded(self,
                                                           monkeypatch):
        """Adversarial (rule 18), resource exhaustion and injection: a
        100,000-character name holding a newline, an escape character and
        markup is named in a note of bounded length, with no control
        character, and the tooltip keeps the plain ends."""
        bad = "a}\n\x1b[31m<script>alert(1)</script>" + "z" * 100_000
        (r, w_saved, _page), (doc, w_served) = self._run(monkeypatch, bad)
        for where, figs, warned in (("saved", _saved_figures(r), w_saved),
                                    ("served", _served_figures(doc),
                                     w_served)):
            notes = [w for w in warned if self._NOTE in w]
            assert len(notes) == 1, f"{where}: {[w[:200] for w in warned]}"
            assert len(notes[0]) < 300, len(notes[0])
            assert "\n" not in notes[0] and "\x1b" not in notes[0]
            tools = [t for f in figs for t in f.tools
                     if isinstance(t, HoverTool)]
            assert len(tools) == 1
            assert _fields(tools[0]) == {"mpg", "weight", "foreign"}
            assert "<script" not in str(tools[0].tooltips)


class TestTooltipsBesideADataLayer(helpers_of(_src.TestTooltipsBesideADataLayer)):
    @pytest.mark.parametrize("fit", ["lowess", "lfitci"])
    def test_one_tooltip_bound_to_the_scatter(self, fit):
        spec = tp._spec([plot_for("scatter"), plot_for(fit)])
        r, _w = tp._standalone(spec)
        doc, _w2 = tp._served(spec)
        for figs in (_saved_figures(r), _served_figures(doc)):
            (fig,) = figs
            tools = [t for t in fig.tools if isinstance(t, HoverTool)]
            assert len(tools) == 1
            assert "mpg" in _fields(tools[0])

    def test_a_second_data_layer_names_its_own_variables(self):
        """A pcspike beside a scatter is a layer of observations with its
        own variables (mpg weight price foreign): it has a tooltip of its
        own naming them, where it was bound to the scatter's weight and
        mpg (BUGS.md, 24sep2026)."""
        spec = tp._spec([plot_for("scatter"), plot_for("pcspike")])
        r, _w = tp._standalone(spec)
        doc, _w2 = tp._served(spec)
        for figs in (_saved_figures(r), _served_figures(doc)):
            (fig,) = figs
            tools = [t for t in fig.tools if isinstance(t, HoverTool)]
            assert len(tools) == 2
            by_glyph = {type(t.renderers[0].glyph).__name__: _fields(t)
                        for t in tools}
            assert "mpg" in by_glyph["Scatter"]
            assert "price" not in by_glyph["Scatter"]
            for v in ("weight", "mpg", "foreign", "price"):
                assert v in by_glyph["Segment"], by_glyph


@pytest.mark.parametrize("option", ["title", "subtitle", "note", "caption"])
def test_a_textbox_suboption_dash_lacks_is_named(option):
    """title(), subtitle(), note() and caption() are in the help's list of
    options whose unimplemented sub-options are named; the textbox options
    had no test of their own."""
    # Flipped (WP-43 LT-18): orientation() is drawn on these four now;
    # astextbox is a textbox sub-option dash still lacks.
    # Flipped (WP-49 basic:PT-12): astextbox is taken in silence on title(),
    # as twoway draws the same picture with it and prints nothing
    # (noted_option_truth.json sub_probes title("T", astextbox)); drawview,
    # which no silent row holds, is the word named, on all four.
    spec = tp._spec([plot_for("scatter")],
                    graph_options={option: "T, drawview"})
    std_w, srv_w = _warned(spec)
    for where, ws in (("saved", std_w), ("served", srv_w)):
        hits = [w for w in ws if f"dash: {option}() sub-option(s) not "
                f"implemented and ignored: drawview" in w]
        assert len(hits) == 1, (where, ws)


@pytest.mark.parametrize("ptype, option, value", [
    ("scatter", "bwidth", "3"),
    ("scatter", "n", "50"),
    ("scatter", "bands", "4"),
    ("line", "base", "2"),
])
def test_an_option_on_a_plot_type_that_does_not_take_it_is_ignored(
        ptype, option, value):
    """Item 5 names the one kind of option still dropped without a word
    (WP-23): an option dash honours on some plot types, given on one that
    does not take it.  Measured 23sep2026 on the WP-23 tree: twoway refuses
    each of these with r(198); dash registers it (rc 0, no note), the spec
    carries it, and both renderers draw the layer and say nothing.  When
    dash is made to refuse or name them, this test and the help's sentence
    change together.

    Flipped (WP-31 C3): twoway refuses bwidth(), n() and bands() on
    scatter and base() on line, r(198) "option <opt>() not allowed", and
    dash now refuses them there before any spec is written
    (test_option_validation.cscript U04-01).  A hand-written spec carrying
    one is still drawn in silence by both renderers; the help's sentence
    says the option is refused, not dropped."""
    spec = tp._spec([dict(plot_for(ptype), options={option: value})])
    std_w, srv_w = _warned(spec)
    for where, ws in (("saved", std_w), ("served", srv_w)):
        assert not [w for w in ws if option in w], (where, ws)
    text = _prose(_differences())
    assert "One kind of option is still dropped without a word" not in text
    assert ("is accepted only on the plot types twoway accepts it on and "
            "refused on any other") in text
    assert "Nothing is ever dropped without being named" not in text


def test_legend_garbage_is_named_in_both_modes():
    """Option values item: twoway refuses legend(garbage), r(198)
    (HC1-15); dash names it in its sub-option note and draws without."""
    spec = tp._spec([plot_for("scatter"), plot_for("lfit")],
                    graph_options={"legend": "garbage"})
    std_w, srv_w = _warned(spec)
    for where, ws in (("saved", std_w), ("served", srv_w)):
        hits = [w for w in ws if "dash: legend() sub-option(s) not "
                "implemented and ignored: garbage" in w]
        assert len(hits) == 1, (where, ws)


class TestTheGraphQualifierReachesEveryLayer(helpers_of(_src.TestTheGraphQualifierReachesEveryLayer)):
    def test_an_if_after_the_plot_groups(self):
        spec = tp._spec([plot_for("scatter", if_expr="mpg>20"),
                         plot_for("line")], if_expr="foreign==1")
        for layers in self._both(spec):
            assert [17.0, 19.0, 23.0, 28.0, 30.0] in layers, layers
            assert [23.0, 28.0, 30.0] in layers, layers
            assert all(set(v) <= {17.0, 19.0, 23.0, 28.0, 30.0}
                       for v in layers), layers

    def test_an_in_after_the_plot_groups(self):
        """twoway (scatter y x in 1/5) (line y x) in 2/8: the scatter draws
        rows 2-5, the line rows 2-8 (HC1 measured 20 and 40 of auto's rows
        for in 1/30 and in 11/50)."""
        spec = tp._spec([plot_for("scatter", in_expr="1/5"),
                         plot_for("line")], in_expr="2/8")
        rows_2_8 = sorted(tp._DF["mpg"].iloc[1:8].tolist())
        rows_2_5 = sorted(tp._DF["mpg"].iloc[1:5].tolist())
        for layers in self._both(spec):
            assert rows_2_8 in layers, layers
            assert rows_2_5 in layers, layers


class TestAFilterMoveCountsObservations(helpers_of(_src.TestAFilterMoveCountsObservations)):
    def test_the_graphs_in(self):
        spec = tp._spec([plot_for("line")],
                        build_options={"filter": "foreign, type(dropdown)"},
                        in_expr="2/8")
        layers = _layer_mpgs(_served_figures(_move_to_foreign(spec)))
        assert self._FOREIGN_2_8 in layers, layers

    def test_a_layers_own_in(self):
        spec = tp._spec([plot_for("line", in_expr="1/5"),
                         plot_for("scatter")],
                        build_options={"filter": "foreign, type(dropdown)"})
        layers = _layer_mpgs(_served_figures(_move_to_foreign(spec)))
        assert self._FOREIGN_1_5 in layers, layers
