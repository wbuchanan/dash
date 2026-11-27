"""The served application's tests of test_help_claims_2.py.

Split from test_help_claims_2.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_2.py.
"""
import pytest  # noqa: F401

import test_help_claims_2 as _src
from split_helpers import helpers_of
from test_help_claims_2 import (  # noqa: F401
    ButtonClick, ColumnDataSource, Div, HoverTool, Legend, Select,
    _COMPUTED, _DF, _MLS, _all_sources, _both, _button, _figure_models,
    _filtered_spec, _foreign_one, _mls_center, _move_dropdown, _naming,
    _parent_of, _saved, _saved_figure, _served, _served_figure,
    _served_source_with, _spec, _sub, dr, json, np, plot_for, tp,
    warnings)

pytestmark = pytest.mark.batch


class TestAStyleOptionGivenEmptyParenthesesIsReported(helpers_of(_src.TestAStyleOptionGivenEmptyParenthesesIsReported)):
    def test_one_note_naming_it_identical_in_both_modes(self, tmp_path,
                                                        ptype, opts, go,
                                                        option):
        spec = _spec([plot_for(ptype, opts)], go)
        _, _, sw, _, _, vw = _both(tmp_path, spec)
        assert sw == vw, (sw, vw)
        # Flipped (D80 batch 7, 0383b722): msize() is named in twoway's
        # symbolsize words by the marker readers (note_repeat_truth.json
        # msize scatter|bogus).
        cls = {"mlabgap": "gsize", "xsize": "graphsize",
               "ysize": "graphsize", "msize": "symbolsize"}.get(option)
        if cls:
            hits = [w for w in sw
                    if f"named style () not found in class {cls}" in w]
            assert len(hits) == 1, sw
            return
        # Flipped (D80 batch 8): the style options are named in twoway's
        # class sentence, as often as twoway prints it for a value it
        # cannot read (note_class_truth.json types <option>|scatter).
        klass = {"lwidth": ("linewidth", 2), "clwidth": ("linewidth", 1),
                 "mlwidth": ("linewidth", 1), "msangle": ("anglestyle", 1),
                 "mlabangle": ("anglestyle", 1), "mlabsize": ("gsize", 1),
                 "mlabposition": ("clockdir", 1),
                 "fintensity": ("intensity", 1)}.get(option)
        if klass:
            hits = [w for w in sw if "named style () not found in class "
                    "%s" % klass[0] in w]
            assert len(hits) == klass[1], sw
            assert not _naming(sw, option), sw
            return
        hits = _naming(sw, option)
        assert len(hits) == 1, hits
        assert f"{option}(())" in hits[0], hits[0]

    def test_the_figure_is_still_drawn(self, tmp_path, ptype, opts, go,
                                       option):
        spec = _spec([plot_for(ptype, opts)], go)
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        assert _saved_figure(r).renderers
        assert _served_figure(doc).renderers


class TestAStringColorvarIsDrawnAColourPerValue(helpers_of(_src.TestAStringColorvarIsDrawnAColourPerValue)):
    def test_both_modes(self, tmp_path):
        spec = _spec([plot_for("scatter", {"colorvar": "make"})])
        r, _, sw, doc, _, vw = _both(tmp_path, spec)
        for fig, where in ((_saved_figure(r), "saved"),
                           (_served_figure(doc), "served")):
            m = self._mapper(fig)
            assert m is not None, f"{where}: no categorical colour mapper"
            assert sorted(m.factors) == sorted(_DF["make"]), (where,
                                                              m.factors)
        assert sw == vw


class TestAColourWrittenWithCommasIsRefusedInStata(helpers_of(_src.TestAColourWrittenWithCommasIsRefusedInStata)):
    def test_a_hand_written_spec_is_noted_and_drawn_black(self, tmp_path):
        spec = _spec([plot_for("scatter", {"mcolor": "255,0,0"})])
        r, _, sw, doc, _, vw = _both(tmp_path, spec)
        for fig in (_saved_figure(r), _served_figure(doc)):
            g = fig.renderers[0].glyph
            assert str(g.fill_color).lower() == "#000000", g.fill_color
        assert sw == vw
        # Flipped (18oct2026): twoway's words, naming the colour.
        # Flipped (D80 batch 8): twice, as twoway prints mcolor()'s note
        # (note_class_truth.json types mcolor(bogus)|scatter).
        text = ("named style 255,0,0 not found in class color, default "
                "attributes used")
        assert sorted(w for w in sw if "class color" in w) == [
            "dash twoway#2: " + text, "dash: " + text]


class TestAnUnknownStyleInsideAStructuredOption(helpers_of(_src.TestAnUnknownStyleInsideAStructuredOption)):
    def test_one_note_and_twoways_default_in_both_modes(
            self, tmp_path, scheme, option, text, sub, prop):
        """A bad colour draws black, as twoway draws title("T",
        color(bogus)) (WP-30 P1.13a; it kept the scheme's colour, which
        the flip corrects).  A bad size draws
        twoway's medium, 11 pt, in both modes and both schemes (WP-30
        P1.12a, P1.12.2): twoway falls back to medium for an unknown size,
        not to the scheme's title size, so the size rows no longer compare
        against the plain figure."""
        plain = _spec([plot_for("scatter")], {option: text},
                      {"scheme": scheme})
        bogus = _spec([plot_for("scatter")], {option: f"{text}, {sub}"},
                      {"scheme": scheme})
        r0, _, _, d0, _, _ = _both(_sub(tmp_path, "plain"), plain)
        r1, _, sw, d1, _, vw = _both(_sub(tmp_path, "bogus"), bogus)
        assert sw == vw
        # Flipped (18oct2026): an unknown colour's note is twoway's, which
        # names the colour, not the sub-option.
        # Flipped (WP-49 LT-25): an unknown size's note is twoway's gsize
        # note, which names the value (lt25 R_tsz).
        assert len([w for w in sw if sub in w or (
            sub == "color(bogus)" and "named style bogus not found in "
            "class color" in w) or (
            sub == "size(bogus)" and "named style bogus not found in "
            "class gsize" in w)]) == 1, sw
        if sub.startswith("size"):
            # WP-30 P1.12a: twoway draws an unknown size as medium, 11 pt
            # (it was the plain figure's size).
            assert prop(_saved_figure(r1)) == "11pt"
            assert prop(_served_figure(d1)) == "11pt"
            return
        # WP-30 P1.13a: twoway draws an unknown colour black (measured,
        # colour_grammar_truth.json site_05).
        assert prop(_saved_figure(r1)) == "#000000", \
            "saved: an unknown colour is not drawn black"
        assert prop(_served_figure(d1)) == "#000000", \
            "served: an unknown colour is not drawn black"

    def test_a_known_style_is_still_honoured(self, tmp_path, scheme, option,
                                             text, sub, prop):
        good = sub.replace("bogus", "red" if sub.startswith("color")
                           else "vlarge")
        spec = _spec([plot_for("scatter")], {option: f"{text}, {good}"},
                     {"scheme": scheme})
        plain = _spec([plot_for("scatter")], {option: text},
                      {"scheme": scheme})
        r1, _, sw, d1, _, _ = _both(_sub(tmp_path, "good"), spec)
        r0, _, _, _, _, _ = _both(_sub(tmp_path, "plain"), plain)
        assert not sw, sw
        assert prop(_saved_figure(r1)) != prop(_saved_figure(r0))
        assert prop(_saved_figure(r1)) == prop(_served_figure(d1))


class TestAnUnknownSubOptionWordIsNamedAndDrawnWithout(helpers_of(_src.TestAnUnknownSubOptionWordIsNamedAndDrawnWithout)):
    def test_named_once_in_both_modes(self, tmp_path, go, option, word):
        spec = _spec([plot_for("scatter"), plot_for("lfit")], go)
        r, _, sw, doc, _, vw = _both(tmp_path, spec)
        assert sw == vw
        hits = [w for w in sw if f"{option}() sub-option" in w]
        assert len(hits) == 1 and hits[0].endswith(word), hits
        assert _saved_figure(r).renderers and _served_figure(doc).renderers


class TestLabelsUsedAutomatically(helpers_of(_src.TestLabelsUsedAutomatically)):
    def test_axis_titles_are_the_variable_labels(self, tmp_path):
        spec = _spec([plot_for("scatter")])
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        for fig in (_saved_figure(r), _served_figure(doc)):
            assert fig.xaxis[0].axis_label == "Weight (lbs.)"
            assert fig.yaxis[0].axis_label == "Mileage (mpg)"

    def test_a_filter_is_titled_by_its_variable_label_and_lists_labels(
            self, tmp_path):
        spec = _filtered_spec([plot_for("scatter")])
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        saved = [w for w in r.filter_widgets if isinstance(w, Select)]
        served = list(doc.select({"type": Select}))
        assert saved and served
        for w in (saved[0], served[0]):
            assert "Car origin" in w.title, w.title
            labels = [o[1] if isinstance(o, (list, tuple)) else o
                      for o in w.options]
            assert "Domestic" in labels and "Foreign" in labels, w.options

    def test_by_panels_are_titled_by_the_value_labels(self, tmp_path):
        spec = _spec([plot_for("scatter")], {"by": "foreign"})
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        # Flipped (WP-30 P1.15a): the value labels title each panel as a
        # row of its own, as twoway draws them, not as the figure's title.
        from by_panel_probe import panel_label
        saved = sorted(panel_label(f) for f in r.figures.values())
        served = sorted(panel_label(f) for f in _figure_models(doc)
                        if panel_label(f))
        assert saved == served == ["Domestic", "Foreign"], (saved, served)

    def test_marker_labels_of_a_labelled_variable_are_its_labels(self,
                                                                 tmp_path):
        spec = _spec([plot_for("scatter", {"mlabel": "foreign"})])
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        for fig in (_saved_figure(r), _served_figure(doc)):
            ls = [x for x in _mls_center(fig) if isinstance(x, _MLS)]
            assert len(ls) == 1
            text = set(str(t) for t in ls[0].source.data[ls[0].text])
            assert text == {"Domestic", "Foreign"}, text

    def test_a_discrete_colorvar_legend_shows_the_labels(self, tmp_path):
        # Flipped (WP-42 CV-3): a Legend of the two labels unasked; twoway
        # draws swatches beside a z axis labelled 0 .2 .. 1 (K2), and
        # Domestic and Foreign at the levels under zlabel(, valuelabel)
        # (K7).  The help says so.
        plot = plot_for("scatter", {"colorvar": "foreign",
                                    "colordiscrete": "colordiscrete"})
        for go, want in (({}, None),
                         ({"zlabel": ", valuelabel"},
                          ["Domestic", "Foreign"])):
            r, _, _, doc, _, _ = _both(tmp_path, _spec([plot], go))
            for fig in (_saved_figure(r), _served_figure(doc)):
                assert not [x for x in fig.renderers + list(fig.center)
                            + list(fig.right) if isinstance(x, Legend)]
                ovr = dict(fig._dash_key_cell._dash_key_axis
                           .major_label_overrides or {})
                got = [ovr[k] for k in sorted(ovr, key=float)]
                if want is None:
                    assert "Domestic" not in got and got[0] == "0", got
                else:
                    assert [t for t in got if t in want] == want, got

    def test_an_axis_is_labelled_with_numbers(self, tmp_path):
        """Flipped (WP-30 P1.5): BasicTickFormatter was wrong because
        twoway writes the axis in the variable's display format; the
        formatter is Stata's writer, and it writes 0 and 1."""
        spec = _spec([plot_for("scatter", xvar="foreign")])
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        for fig in (_saved_figure(r), _served_figure(doc)):
            ax = fig.xaxis[0]
            assert not dict(ax.major_label_overrides), ax.major_label_overrides
            # WP-30 P1.3a: BasicTicker was wrong because a default axis is
            # ticked by natscale (twoway's #5) on a FixedTicker.
            assert type(ax.ticker).__name__ == "FixedTicker", ax.ticker
            assert type(ax.formatter).__name__ == "CustomJSTickFormatter"
            fmt = ax.formatter.args["fmt"]
            assert "labels" not in ax.formatter.args
            assert [dr._dash_fmt_text(v, fmt) for v in (0, 1)] == ["0", "1"]

    def test_a_hover_tooltip_shows_the_label(self, tmp_path):
        """GAPS2 G16 (WP-28 S14): a hover() variable with value labels shows
        its label, as list and browse do -- the tooltip reads the derived
        column __dash_hover_foreign.  It showed the number (the raw
        @{foreign}) before, which this test used to pin."""
        spec = _spec([plot_for("scatter")], {"hover": "foreign"})
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        for fig in (_saved_figure(r), _served_figure(doc)):
            tools = [t for t in fig.tools if isinstance(t, HoverTool)]
            assert tools, "no hover tool"
            fields = [v for _k, v in tools[0].tooltips]
            assert "@{__dash_hover_foreign}" in fields, tools[0].tooltips
            assert "@{foreign}" not in fields, tools[0].tooltips
            assert not dict(tools[0].formatters), tools[0].formatters
            col = fig.renderers[0].data_source.data["__dash_hover_foreign"]
            assert set(col) == {"Domestic", "Foreign"}


class TestWhatTheServerRecomputes(helpers_of(_src.TestWhatTheServerRecomputes)):
    @pytest.mark.parametrize("ptype", _COMPUTED)
    def test_every_computed_layer_is_recomputed(self, tmp_path, ptype):
        doc, _, _ = _served(tmp_path, _filtered_spec([plot_for(ptype)]))
        before = _all_sources(doc)
        _move_dropdown(doc, _foreign_one(doc))
        assert _all_sources(doc) != before, \
            f"the served {ptype} layer did not change when rows were dropped"

    def test_a_histograms_bins_move(self, tmp_path):
        spec = _filtered_spec([plot_for("histogram", {"bin": "4"})])
        doc, _, _ = _served(tmp_path, spec)
        before = _served_source_with(doc, "left")
        _move_dropdown(doc, _foreign_one(doc))
        after = _served_source_with(doc, "left")
        assert before["left"][0] != after["left"][0] or \
            before["right"][-1] != after["right"][-1], (before, after)


class TestTitleAndSubtitle(helpers_of(_src.TestTitleAndSubtitle)):
    def test_both_modes(self, tmp_path):
        spec = _spec([plot_for("scatter")],
                     bo={"title": "Fleet", "subtitle": "By weight"})
        r, page, _, doc, _, _ = _both(tmp_path, spec)
        assert "<title>Fleet</title>" in page
        assert "Fleet" in page and "By weight" in page
        assert doc.title == "Fleet"
        texts = " ".join(m.text for m in tp._walk_models(doc)
                         if isinstance(m, Div))
        assert "Fleet" in texts and "By weight" in texts


class TestSchemeWinsOverTheme(helpers_of(_src.TestSchemeWinsOverTheme)):
    def test_both_modes_draw_the_scheme(self, tmp_path):
        both = _spec([plot_for("scatter")],
                     bo={"theme": "dark", "scheme": "economist"})
        econ = _spec([plot_for("scatter")], bo={"scheme": "economist"})
        r1, _, _, d1, _, _ = _both(_sub(tmp_path, "both"), both)
        r2, _, _, d2, _, _ = _both(_sub(tmp_path, "econ"), econ)
        assert _saved_figure(r1).background_fill_color == \
            _saved_figure(r2).background_fill_color
        assert _served_figure(d1).background_fill_color == \
            _served_figure(d2).background_fill_color


class TestTheLauncherBehindDashServe(helpers_of(_src.TestTheLauncherBehindDashServe)):
    def test_it_blocks_and_opens_a_browser_by_default(self, tmp_path,
                                                      monkeypatch):
        cmd, waited = self._launch(tmp_path, monkeypatch, ["--timeout", "0"])
        assert waited, "the launcher returned without waiting on the app"
        assert "--show" in cmd and "--timeout" not in cmd, cmd

    def test_no_browser_and_a_timeout(self, tmp_path, monkeypatch):
        cmd, waited = self._launch(tmp_path, monkeypatch,
                                   ["--timeout", "7", "--no-browser"])
        assert waited
        assert "--show" not in cmd, cmd
        assert cmd[cmd.index("--timeout") + 1] == "7", cmd


class TestTheCsvButton(helpers_of(_src.TestTheCsvButton)):
    def test_it_sits_with_the_filters_in_both_modes(self, tmp_path):
        spec = _filtered_spec([plot_for("scatter")], csv="1")
        r, _, _, doc, _, _ = _both(tmp_path, spec)
        saved_models = list(r._last_layout_root.references())
        served_models = tp._walk_models(doc)
        for models, root in ((saved_models, r._last_layout_root),
                             (served_models, doc)):
            btn = _button(root)
            sel = [m for m in models if isinstance(m, Select)][0]
            assert btn is not None
            assert _parent_of(models, btn) is _parent_of(models, sel)


class TestTheCsvCarriesEveryVariableTheDashboardUses(helpers_of(_src.TestTheCsvCarriesEveryVariableTheDashboardUses)):
    def test_the_card_variable_is_a_column_of_the_download(self, tmp_path):
        r, _, _ = _saved(_sub(tmp_path, "s"), self._spec("1"))
        a = _button(r._last_layout_root).js_event_callbacks[
            "button_click"][0].args
        assert "price" in json.loads(a["meta_json"])["columns"]
        doc, _, _ = _served(_sub(tmp_path, "v"), self._spec("1"))
        cb = _button(doc).js_property_callbacks["change:tags"][0]
        assert "price" in json.loads(cb.args["meta_json"])["columns"]

    def test_a_served_page_sends_only_what_it_draws(self, tmp_path):
        doc, _, _ = _served(tmp_path, self._spec(""))
        cols = set()
        for m in doc.select({"type": ColumnDataSource}):
            cols |= set(m.data)
        assert "price" not in cols and "make" not in cols, cols


class TestOnlyTheFiltersCount(helpers_of(_src.TestOnlyTheFiltersCount)):
    def test_the_served_download_ignores_a_brush_and_the_graphs_if(
            self, tmp_path):
        spec = _filtered_spec([plot_for("scatter")], csv="1")
        spec["graphs"][0]["if_expr"] = "foreign == 1"
        doc, _, _ = _served(tmp_path, spec)
        fig = _served_figure(doc)
        fig.renderers[0].data_source.selected.indices = [0]
        btn = _button(doc)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            btn._trigger_event(ButtonClick(btn))
        cb = btn.js_property_callbacks["change:tags"][0]
        rows = cb.args["src"].data
        assert len(rows["mpg"]) == len(_DF), len(rows["mpg"])


class TestTheServedDownloadRate(helpers_of(_src.TestTheServedDownloadRate)):
    def test_the_bucket_with_a_clock(self):
        now = [100.0]
        ran, timers = [], []

        class _Doc:
            def add_timeout_callback(self, fn, ms):
                timers.append(ms)

        f = dr._dash_event_throttle(_Doc(), lambda *a: ran.append(now[0]),
                                    rate=dr._DASH_CSV_RATE,
                                    burst=dr._DASH_CSV_BURST,
                                    clock=lambda: now[0])
        f("clicks", None, None)
        f("clicks", None, None)
        assert ran == [100.0, 100.0]
        f("clicks", None, None)
        assert ran == [100.0, 100.0] and timers == [5000]
        now[0] += 5.0
        g = dr._dash_event_throttle(_Doc(), lambda *a: ran.append(now[0]),
                                    rate=dr._DASH_CSV_RATE,
                                    burst=dr._DASH_CSV_BURST,
                                    clock=lambda: now[0])
        # A fresh bucket starts full; after five seconds an empty one holds
        # exactly one more token.
        for _ in range(2):
            g("clicks", None, None)
        now[0] += 5.0
        g("clicks", None, None)
        assert ran[-1] == now[0]

    def test_the_served_app_uses_them(self, tmp_path):
        doc, ns, _ = _served(tmp_path, _filtered_spec([plot_for("scatter")],
                                                      csv="1"))
        assert ns["_DASH_CSV_BURST"] == 2
        assert ns["_DASH_CSV_RATE"] == dr._DASH_CSV_RATE


class TestAnIfDropsAMissingValue(helpers_of(_src.TestAnIfDropsAMissingValue)):
    def test_both_modes_leave_the_missing_row_out(self, tmp_path):
        df = _DF.copy()
        df.loc[0, "mpg"] = np.nan          # weight and price still there
        spec = _spec([plot_for("scatter", yvar="price", xvar="weight")])
        spec["graphs"][0]["if_expr"] = "mpg >= 20"
        want = int((df["mpg"] >= 20).sum())
        r, _, _, doc, _, _ = _both(tmp_path, spec, df)
        for fig in (_saved_figure(r), _served_figure(doc)):
            rnd = fig.renderers[0]
            view = rnd.view
            n = len(rnd.data_source.data["price"])
            filt = getattr(view, "filter", None)
            idx = getattr(filt, "booleans", None)
            if idx is not None:
                n = sum(1 for b in idx if b)
            assert n == want, (n, want)
