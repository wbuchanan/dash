"""
test_corpus_pairs.py -- scripts/corpus/pairs.py, the measured image pairs a
BUGS.md difference of a drawn graph is filed with (21nov2026): the spec, the
do-file and its log, the key colours' ink, the D89 verdict and the picture.
Stata and Chrome are stood in for; the committed spec is checked whole.
"""
import json
import os
import sys

import numpy
import pytest
from PIL import Image

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
from scripts.corpus import pairs  # noqa: E402
from common_helpers import _Calls, _Context, _ViewportCalls  # noqa: E402,F401

_ROW = {"id": "a-1", "title": "T", "setup": ["sysuse auto, clear"],
        "twoway": 'scatter mpg weight, mcolor("255 0 255")', "kind": "image",
        "keys": [{"name": "markers", "colour": "magenta", "measure": "box"}]}


def _img(w, h, boxes=(), colour=(255, 0, 255)):
    a = numpy.full((h, w, 3), 255, dtype=numpy.uint8)
    for x0, y0, x1, y1 in boxes:
        a[y0:y1, x0:x1] = colour
    return a


class TestTheSpec:

    def test_the_committed_spec_reads(self):
        rows = pairs.read_spec(os.path.join(_ROOT, "scripts", "corpus", "bug_pairs.jsonl"))
        assert rows and len({r["id"] for r in rows}) == len(rows)

    @pytest.mark.parametrize("change, word", [
        ({"id": "A b"}, "id"), ({"kind": "svg"}, "kind"), ({"setup": "x"}, "setup"),
        ({"keys": []}, "key"), ({"keys": [{"name": "m", "colour": "red"}]}, "colour"),
        ({"keys": [{"name": "m", "colour": "cyan", "measure": "area"}]}, "measure"),
        ({"keys": [{"colour": "cyan"}]}, "name")])
    def test_check_row_refuses_a_bad_row(self, change, word):
        with pytest.raises(ValueError, match=word):
            pairs.check_row(dict(_ROW, **change))

    def test_check_row_needs_each_field(self):
        r = dict(_ROW)
        del r["twoway"]
        with pytest.raises(ValueError, match="twoway"):
            pairs.check_row(r)

    def test_read_spec_refuses_an_id_twice(self, tmp_path):
        p = tmp_path / "s.jsonl"
        p.write_text(json.dumps(_ROW) + "\n\n" + json.dumps(_ROW) + "\n")
        with pytest.raises(ValueError, match="twice"):
            pairs.read_spec(str(p))

    def test_dash_command_is_the_twin_or_its_own(self):
        assert pairs.dash_command(_ROW) == 'dash scatter mpg weight, mcolor("255 0 255")'
        assert pairs.dash_command(dict(_ROW, twoway="twoway line y x")) == "dash line y x"
        assert pairs.dash_command(dict(_ROW, dash="dash bar y x")) == "dash bar y x"


class TestTheStataHalf:

    def test_do_text_draws_each_side_and_exports_twoways(self):
        t = pairs.do_text([_ROW], "/o", repo="/r")
        assert 'adopath ++ "/r/"' in t and "global dash_nobrowser 1" in t
        assert '##BEGIN a-1 twoway' in t and '##BEGIN a-1 dash' in t
        assert 'graph export "/o/a-1-twoway.svg", as(svg)' in t
        assert 'width(%d)' % pairs.TWOWAY_PNG_W in t
        assert 'saving("/o/a-1.html", replace)' in t
        assert t.count("sysuse auto, clear") == 2

    def test_parse_log_keeps_output_and_drops_echoes(self):
        log = "\n".join([". display x", "##BEGIN a-1 twoway", ". capture noisily scatter",
                         "(note: one)", "> more", "", "##RC a-1 twoway 0",
                         "##BEGIN a-1 dash", "(note: one)", "(note: two)",
                         "dash: dashboard saved to /o/a-1.html", "invalid syntax",
                         "##RC a-1 dash 198"])
        got = pairs.parse_log(log)
        assert got[("a-1", "twoway")] == {"rc": 0, "lines": ["(note: one)"]}
        assert got[("a-1", "dash")] == {"rc": 198, "lines": ["(note: one)", "(note: two)",
                                                             "invalid syntax"]}

    def test_run_stata_runs_the_slot_and_reads_its_log(self, tmp_path, monkeypatch):
        fake = tmp_path / "slot.sh"
        fake.write_text('cd "$1" && printf "##BEGIN a-1 twoway\\n##RC a-1 twoway 0\\n" '
                        '> pairs.log\n')
        monkeypatch.setattr(pairs, "SLOT_CMD", ["sh", str(fake)])
        got = pairs.run_stata([_ROW], str(tmp_path / "o"))
        assert got[("a-1", "twoway")]["rc"] == 0
        assert (tmp_path / "o" / "pairs.do").exists()

    def test_twoway_size_and_png(self, tmp_path):
        (tmp_path / "a-1-twoway.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="5.5in" height="4in"></svg>')
        Image.fromarray(_img(1100, 800)).save(tmp_path / "a-1-twoway-big.png")
        assert pairs.twoway_size(str(tmp_path), "a-1") == (528, 384)
        path = pairs.twoway_png(str(tmp_path), "a-1")
        assert Image.open(path).size == (528, 384)
        assert not (tmp_path / "a-1-twoway-big.png").exists()
        assert pairs.twoway_size(str(tmp_path), "b") is None
        assert pairs.twoway_png(str(tmp_path), "b") is None


class _Probe(_ViewportCalls, _Calls, _Context):
    def __init__(self, path=None, timeout=None):
        _Calls.__init__(self)

    def __exit__(self, *a):
        self.calls.append("exit")

    def navigate(self, path):
        self.calls.append(("navigate", path))

    def eval_async(self, expr):
        if "toDataURL" in expr:
            return "data:image/png;base64,UE5H"
        if "getBoundingClientRect" in expr:
            return {"x": 8, "y": 8, "w": 528, "h": 384}
        return {}

    def _send(self, method, params=None):
        self.calls.append((method, params))
        return {"result": {"data": "U0hPVA=="}}


class TestTheChromeHalf:

    def test_shoot_clips_the_page_or_reads_the_png(self, monkeypatch):
        monkeypatch.setattr(pairs.time, "sleep", lambda s: None)
        p = _Probe()
        assert pairs.shoot(p, "/o/a.html", 528, 384, "image") == b"SHOT"
        shot = [c for c in p.calls if c[0] == "Page.captureScreenshot"][0][1]
        assert shot["clip"] == {"x": 8, "y": 8, "width": 528, "height": 384, "scale": 1}
        assert pairs.shoot(p, "/o/a.html", 528, 384, "png") == b"PNG"

    def test_run_chrome_shoots_each_drawn_page(self, tmp_path, monkeypatch):
        monkeypatch.setattr(pairs.time, "sleep", lambda s: None)
        monkeypatch.setattr(pairs.dash_run, "CorpusProbe", _Probe)
        (tmp_path / "a-1.html").write_text("x")
        rows = [_ROW, dict(_ROW, id="b-2"), dict(_ROW, id="c-3", kind="text")]
        parsed = {("a-1", "dash"): {"rc": 0}, ("b-2", "dash"): {"rc": 198}}
        got = pairs.run_chrome(rows, str(tmp_path), parsed)
        assert list(got) == ["a-1"]
        assert open(got["a-1"]["path"], "rb").read() == b"SHOT"


class TestMeasuring:

    def test_key_mask_takes_the_colour_and_its_light_edge(self):
        a = numpy.array([[[255, 0, 255], [255, 128, 255], [68, 1, 84], [255, 0, 0]],
                         [[0, 255, 255], [128, 255, 255], [234, 242, 243], [0, 0, 0]]],
                        dtype=numpy.uint8)
        assert pairs.key_mask(a, "magenta").tolist() == [[True, True, False, False],
                                                         [False, False, False, False]]
        assert pairs.key_mask(a, "cyan").tolist() == [[False, False, False, False],
                                                      [True, True, False, False]]
        # A scheme colour (a graph family's bars): itself and its light
        # edge, not the scheme's next colour and not white.
        b = numpy.array([[[26, 133, 255], [100, 170, 255], [212, 17, 89],
                          [255, 255, 255]]], dtype=numpy.uint8)
        assert pairs.key_mask(b, "stc1").tolist() == [[True, True, False, False]]
        assert pairs.key_mask(b, "stc2").tolist() == [[False, False, True, False]]
        with pytest.raises(ValueError):
            pairs.key_mask(a, "red")

    def test_ink_box_and_its_floor(self):
        m = numpy.zeros((10, 10), bool)
        assert pairs.ink_box(m) is None
        m[2:4, 3:6] = True
        assert pairs.ink_box(m) == [3, 2, 6, 4]

    def test_stroke_width_reads_a_bar_about_right(self):
        m = numpy.zeros((40, 100), bool)
        m[10:16, 5:95] = True
        assert 5 <= pairs.stroke_width(m) <= 8
        assert pairs.stroke_width(numpy.zeros((3, 3), bool)) is None

    def test_measure_a_small_move_cannot_be_seen(self):
        tw = pairs.key_mask(_img(500, 400, [(100, 100, 200, 150)]), "magenta")
        da = pairs.key_mask(_img(500, 400, [(102, 101, 202, 151)]), "magenta")
        m = pairs.measure(tw, da, (500, 400))
        assert m["edges_px"] == [2, 1, 2, 1] and m["seen"] is False

    def test_measure_a_large_move_can_be_seen(self):
        tw = pairs.key_mask(_img(500, 400, [(100, 100, 200, 150)]), "magenta")
        da = pairs.key_mask(_img(500, 400, [(120, 100, 220, 150)]), "magenta")
        m = pairs.measure(tw, da, (500, 400))
        assert m["move_px"] == [20.0, 0.0] and m["move_pct"][0] == 4.0 and m["seen"] is True

    def test_measure_within_two_percent_and_ten_percent_cannot_be_seen(self):
        tw = pairs.key_mask(_img(1000, 400, [(100, 100, 200, 150)]), "magenta")
        da = pairs.key_mask(_img(1000, 400, [(108, 100, 212, 150)]), "magenta")
        m = pairs.measure(tw, da, (1000, 400))
        assert max(m["move_pct"]) <= 2 and max(m["size_pct"]) <= 10 and m["seen"] is False

    def test_measure_one_side_draws_none(self):
        tw = pairs.key_mask(_img(100, 100, [(10, 10, 30, 30)]), "magenta")
        da = pairs.key_mask(_img(100, 100), "magenta")
        m = pairs.measure(tw, da, (100, 100))
        assert m["missing"] == "dash" and m["seen"] is True
        none = pairs.measure(da, da, (100, 100))
        assert none["seen"] is False and none["why"] == "neither draws it"

    def test_measure_ink_compares_the_amount(self):
        tw = pairs.key_mask(_img(200, 100, [(10, 10, 190, 20)]), "magenta")
        da = pairs.key_mask(_img(200, 100, [(10, 10, 190, 15)]), "magenta")
        m = pairs.measure(tw, da, (200, 100), "ink")
        assert m["ink_ratio"] == 0.5 and m["seen"] is True
        same = pairs.measure(tw, tw, (200, 100), "ink")
        assert same["seen"] is False

    def test_verdict(self):
        assert pairs.verdict([]) == "no drawn difference"
        assert pairs.verdict([{"seen": False}, {"seen": True}]) == "can be seen"
        assert pairs.verdict([{"seen": False}]) == "cannot be seen (D89)"

    def test_text_diff(self):
        t = pairs.text_diff({"rc": 0, "lines": ["a", "b"]}, {"rc": 0, "lines": ["a"]})
        assert t["only_twoway"] == ["b"] and t["only_dash"] == [] and t["same"] is False
        assert pairs.text_diff({"rc": 0, "lines": []}, {"rc": 0, "lines": []})["same"]


class TestThePicture:

    def test_wrap(self):
        assert pairs.wrap("aaa bbb ccc", 7) == ["aaa bbb", "ccc"]
        assert pairs.wrap("abcdefghij", 4) == ["abcd", "efgh", "ij"]

    def test_text_panel_is_the_size(self):
        assert pairs.text_panel(["x" * 300] * 50, (200, 100), "head").size == (200, 100)

    def test_overlay_colours_each_sides_ink(self):
        tw = Image.fromarray(_img(10, 10, [(0, 0, 5, 10)], (0, 0, 0)))
        da = Image.fromarray(_img(10, 10, [(5, 0, 10, 10)], (0, 0, 0)))
        o = numpy.asarray(pairs.overlay(tw, da))
        assert o[5, 2].tolist() == [255, 0, 0] and o[5, 7].tolist() == [0, 255, 255]

    def test_compose_lays_three_panels(self):
        tw = Image.fromarray(_img(100, 80))
        keys = [{"twoway_box": [1, 1, 5, 5], "dash_box": [2, 2, 6, 6]}]
        im = pairs.compose(_ROW, tw, tw, keys, ["a note"], (100, 80))
        assert im.size[0] == 12 + 3 * (100 + 12)
        im = pairs.compose(dict(_ROW, kind="text"), tw, None, [], [], (100, 80))
        assert im.size[0] == 12 + 2 * (100 + 12)

    def test_key_notes(self):
        got = pairs.key_notes([{"name": "m", "missing": "dash", "why": "w"},
                               {"name": "t", "twoway_box": [0, 0, 1, 1], "dash_box": [0, 0, 1, 1],
                                "why": "y", "seen": False}])
        assert got[0] == "m: w" and got[1].endswith("cannot be seen (D89)")


class TestOneRun:

    def _out(self, tmp_path, da_box):
        (tmp_path / "a-1-twoway.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="100px" height="80px"></svg>')
        Image.fromarray(_img(100, 80, [(10, 10, 30, 30)])).save(tmp_path / "a-1-twoway.png")
        Image.fromarray(_img(100, 80, [da_box])).save(tmp_path / "a-1-dash.png")
        return {"a-1": {"path": str(tmp_path / "a-1-dash.png")}}

    def test_judge_measures_and_draws(self, tmp_path):
        shots = self._out(tmp_path, (40, 10, 60, 30))
        parsed = {("a-1", "twoway"): {"rc": 0, "lines": []},
                  ("a-1", "dash"): {"rc": 0, "lines": []}}
        r = pairs.judge(_ROW, str(tmp_path), parsed, shots)
        assert r["verdict"] == "can be seen" and r["keys"][0]["move_px"] == [30.0, 0.0]
        assert (tmp_path / "a-1.png").exists()

    def test_judge_a_refusal_prints_both_outputs(self, tmp_path):
        self._out(tmp_path, (10, 10, 30, 30))
        parsed = {("a-1", "twoway"): {"rc": 0, "lines": []},
                  ("a-1", "dash"): {"rc": 198, "lines": ["invalid syntax"]}}
        r = pairs.judge(_ROW, str(tmp_path), parsed, {})
        assert r["verdict"] == "refused on one side"
        assert r["text"]["only_dash"] == ["invalid syntax"]

    def test_report_md(self):
        rows = [{"id": "a", "picture": "a.png", "title": "T|x", "verdict": "v",
                 "keys": [{"name": "m", "why": "w"}]},
                {"id": "b", "picture": "b.png", "title": "U", "verdict": "v", "keys": [],
                 "text": {"twoway_rc": 0, "dash_rc": 198, "twoway_lines": 1, "dash_lines": 2}}]
        md = pairs.report_md(rows)
        assert "| [a](a.png) | T/x | m: w | v |" in md
        assert "r(0) against r(198); 1 against 2 lines" in md

    def test_main_measures_a_run_already_drawn(self, tmp_path):
        shots = self._out(tmp_path, (10, 10, 30, 30))
        (tmp_path / "pairs.log").write_text("##BEGIN a-1 twoway\n##RC a-1 twoway 0\n"
                                            "##BEGIN a-1 dash\n##RC a-1 dash 0\n")
        (tmp_path / "shots.json").write_text(json.dumps(shots))
        spec = tmp_path / "s.jsonl"
        spec.write_text(json.dumps(_ROW) + "\n")
        assert pairs.main(["--spec", str(spec), "--out", str(tmp_path), "--measure-only"]) == 0
        got = json.load(open(tmp_path / "pairs.json"))
        assert got[0]["verdict"] == "cannot be seen (D89)"
        assert (tmp_path / "pairs.md").exists()


class TestTheCommittedPairs:
    """docs/bugs/pairs holds the pairs BUGS.md cites: each row's picture,
    and the verdict of the pairs whose entries are closed under D89."""

    def _rows(self):
        with open(os.path.join(_ROOT, "docs", "bugs", "pairs", "pairs.json")) as fh:
            return {r["id"]: r for r in json.load(fh)}

    def test_each_row_has_its_picture(self):
        rows = self._rows()
        assert rows
        for i, r in rows.items():
            assert os.path.exists(os.path.join(_ROOT, "docs", "bugs", "pairs", r["picture"])), i

    # old -> new: 3 -> 19: the 16 pairs of the 10 entries fixed by D80
    # batch 17 (22nov2026), redrawn on the merged head.
    # old -> new: 19 -> 20: pcarrow-mstyle-ci, fixed by D80 batch 18.
    @pytest.mark.parametrize("pair", [
        "y2-room-stcolor", "y2-left-legend-cut", "pcarrow-msize-1e400",
        "png-outline", "y2-title-1", "y2-title-2", "legend-pos-1e400",
        "legend-pos-1e308", "legend-box-height", "msize-1e300",
        "key-below-s2color", "key-below-stcolor", "key-left-s2color",
        "key-left-stcolor", "title-height-box", "economist-span",
        "arrowhead-outline", "arrowhead-outline-5in", "contourline-clwidths",
        "pcarrow-mstyle-ci"])
    def test_the_closed_pairs_cannot_be_seen(self, pair):
        assert self._rows()[pair]["verdict"] == "cannot be seen (D89)"
