"""The served application's tests of test_graph_text.py.

Split from test_graph_text.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_graph_text.py.
"""
import pytest  # noqa: F401

import test_graph_text as _src
from test_graph_text import (  # noqa: F401  (fixtures of the reused tests)
    sink_builds)
from split_helpers import helpers_of
from graph_text_helpers import MODES, _data, _df, _models, _saved, _served
from test_graph_text import (
    Select,
    _CTRL_PAYLOAD,
    _CTRL_RE,
    _DF,
    _SMCL_KEYS,
    _ctrl_spec,
    _ctrl_want,
    _fire,
    _gt_notes,
    _json_strings,
    _labelsets,
    _page_json,
    _sc,
    _spec,
    _widgets_of,
    ast,
    base64,
    dr,
    json,
    re)

pytestmark = pytest.mark.batch


class TestTheNote(helpers_of(_src.TestTheNote)):
    def test_one_note_per_graph_and_kind_naming_no_user_text(self):
        spec = _spec([_sc()], graph_options={
            "title": '"{bf:QZQ}x"', "xlabel": '3000 "{bf:QZQ}" 4000',
            "by": "foreign"})
        got = {}
        for mode in MODES:
            _, ws = _models(mode, spec, _data(_df()))
            notes = sorted(_gt_notes(ws))
            assert len(notes) == 2, notes
            assert all(n.startswith("dash: graph 'g1': ") for n in notes)
            assert not any("QZQ" in n for n in notes)
            assert any("part of a title" in n for n in notes)
            assert any("part of a tick label" in n for n in notes)
            got[mode] = notes
        assert got["standalone"] == got["served"]


class TestControlCodesAreEscapedAtEverySink(helpers_of(_src.TestControlCodesAreEscapedAtEverySink)):
    def test_the_served_wire_json_is_escaped(self):
        from bokeh.core.json_encoder import serialize_json
        doc, _, _ = _served(*_ctrl_spec(_CTRL_PAYLOAD))
        wire = serialize_json(doc.to_json())
        assert wire.isascii()
        strings = set(_json_strings(json.loads(wire)))
        assert _ctrl_want(_CTRL_PAYLOAD.replace('"', "")) in strings
        assert _ctrl_want() in strings

    def test_the_served_app_source_holds_no_raw_control(self):
        _, _, src = _served(*_ctrl_spec(_CTRL_PAYLOAD))
        tree = ast.parse(src)
        assert not _CTRL_RE.search(src)
        assert "</script><script>alert" not in src
        consts = {}
        for node in tree.body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id.startswith("_DASH_GT_")):
                consts[node.targets[0].id] = ast.literal_eval(node.value)
        for name, val in consts.items():
            assert val == getattr(dr, name), name
        # old -> new: 8 -> 11: WP-31 E9 adds _DASH_GT_SMCL,
        # _DASH_GT_LINE_WIDTH and _DASH_GT_TEXT_BUDGET.
        assert len(consts) == 11
        b64 = re.search(r'^_SPEC_B64 = "([A-Za-z0-9+/=]+)"', src, re.M)
        spec = json.loads(base64.b64decode(b64.group(1)).decode("utf-8"))
        assert spec["graphs"][0]["graph_options"]["title"] == (
            '"%s"' % _CTRL_PAYLOAD.replace('"', ""))

    def test_expanded_text_is_escaped(self):
        """SMCL expansions (WP-31 E9) reach every sink before escaping:
        a {dup} of a script tag is carried escaped in both modes."""
        payload = "{dup 2:</script><script>alert(1)//}{cmd:<img src=x>}"
        spec, data = _ctrl_spec(payload)
        _, _, page = _saved(spec, data)
        assert "<script>alert" not in page and "<img src=x" not in page
        assert page.count("alert(1)") >= 2
        want = "</script><script>alert(1)//" * 2 + "<img src=x>"
        assert want in set(_json_strings(_page_json(page, "auto")))
        from bokeh.core.json_encoder import serialize_json
        doc, _, _ = _served(spec, data)
        wire = json.loads(serialize_json(doc.to_json()))
        assert want in set(_json_strings(wire))

    def test_notes_hold_no_control_character(self):
        _, ws, _ = _saved(*_ctrl_spec(_CTRL_PAYLOAD))
        _, ws2, _ = _served(*_ctrl_spec(_CTRL_PAYLOAD))
        for w in ws + ws2:
            assert not _CTRL_RE.search(w) and "alert(" not in w, w


class TestMarkerLabels(helpers_of(_src.TestMarkerLabels)):
    def test_the_decision_reads_the_whole_dataset(self):
        ml = ["{&beta}b" if f == 1 else "plain" for f in _DF["foreign"]]
        spec = _spec([_sc(mlabel="ml")], graph_options={"by": "foreign"})
        for mode in MODES:
            models, _ = _models(mode, spec, _data(_df(ml)))
            names = {ls.text for ls in _labelsets(models)}
            assert names == {"__dash_mlabel_ml"}, (mode, names)

    def test_no_markup_no_new_column(self):
        ml = ["a", "b"] * (len(_DF) // 2)
        for mode in MODES:
            models, _ = _models(mode, _spec([_sc(mlabel="ml")]),
                                _data(_df(ml)))
            ls = _labelsets(models)[0]
            assert ls.text == "ml"
            assert not [c for c in ls.source.data
                        if c.startswith(("__dash_mlabel_",
                                         "__dash_mlabstyle_"))]

    # Parametrized over both formats: written in test_graph_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_string_variable_is_drawn_translated = _src.TestMarkerLabels.test_a_string_variable_is_drawn_translated
    test_immediate_labels_are_drawn_translated = _src.TestMarkerLabels.test_immediate_labels_are_drawn_translated
    test_value_labels_are_drawn_translated = _src.TestMarkerLabels.test_value_labels_are_drawn_translated


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_a_served_move_keeps_the_translated_column(self):
        ml = ["{bf:B}" if f == 1 else "plain" for f in _DF["foreign"]]
        spec = _spec([_sc(mlabel="ml")],
                     {"filter": "foreign, type(dropdown)"})
        doc, _, _ = _served(spec, _data(_df(ml)))
        w = [x for x in _widgets_of(doc) if isinstance(x, Select)][0]
        ls = _labelsets(doc.models)[0]
        for lab in ("Dom", "αFor", "All"):
            raw = [v for v, t in w.options if t == lab]
            _fire(w, raw[0])
            ls = _labelsets(doc.models)[0]
            assert {"__dash_mlabel_ml", "__dash_mlabstyle_ml"} <= set(
                ls.source.data), lab

    # Parametrized over both formats: written in test_graph_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_canvas_style_survives_a_move = _src.TestAfterAFilterMove.test_canvas_style_survives_a_move


class TestTheServedApp(helpers_of(_src.TestTheServedApp)):
    def test_the_translator_travels_by_source(self):
        _, _, src = _served(_spec([_sc()]), _data(_df()))
        import inspect
        for name in ("_dash_gt_char", "_dash_gt_head",
                     "_dash_graph_text_runs", "_dash_graph_text_parts",
                     "_dash_graph_text", "_dash_graph_text_plain",
                     "_dash_finish_text_runs", "_dash_graph_text_style",
                     "_dash_graph_text_note"):
            assert inspect.getsource(getattr(dr, name)) in src, name
        for name in ("_DASH_GT_SYMBOLS", "_DASH_GT_CNAMES",
                     "_DASH_GT_STSYMBOL", "_DASH_GT_SUP", "_DASH_GT_SUB",
                     "_DASH_GT_FONTS", "_DASH_GT_TAGS",
                     "_DASH_GT_STYLE_PROPS", "_DASH_MLABSTYLE_PREFIX"):
            assert re.search(r"^%s = " % name, src, re.M), name


class TestOtherSmclDirectives(helpers_of(_src.TestOtherSmclDirectives)):
    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("sink", ("title", "xlabel", "legend"))
    @pytest.mark.parametrize("key", [k for k in _SMCL_KEYS
                                     if k != "smcl.ccl"])
    def test_each_directive(self, smcl_sinks, mode, sink, key):
        d, quoted, out = smcl_sinks
        if sink != "title" and key in quoted:
            sink += "_q"
        want = d[key]["text"]
        got = out[(mode, sink)]
        if sink == "title":
            assert want in got.split("\n"), (want, got)
        else:
            assert want in got, (want, got)


class TestBounds(helpers_of(_src.TestBounds)):
    # Parametrized over both formats: written in test_graph_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_cut_note_once = _src.TestBounds.test_cut_note_once
    test_no_cut_note_past_a_bound = _src.TestBounds.test_no_cut_note_past_a_bound


class TestEverySinkBothModes(helpers_of(_src.TestEverySinkBothModes)):
    # Parametrized over both formats: written in test_graph_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_panel_labels_and_overall_text_are_translated = _src.TestEverySinkBothModes.test_by_panel_labels_and_overall_text_are_translated
    test_every_canvas_and_dom_sink_draws_the_translation = _src.TestEverySinkBothModes.test_every_canvas_and_dom_sink_draws_the_translation
    test_no_model_needs_mathjax = _src.TestEverySinkBothModes.test_no_model_needs_mathjax
    test_whole_text_style_reaches_each_sink = _src.TestEverySinkBothModes.test_whole_text_style_reaches_each_sink


class TestInlineLimitIsDocumented(helpers_of(_src.TestInlineLimitIsDocumented)):
    # Parametrized over both formats: written in test_graph_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_note_once = _src.TestInlineLimitIsDocumented.test_note_once
