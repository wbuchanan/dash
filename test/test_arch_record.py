"""The output record's own functions (scripts/arch; .archplan/PLAN.md 3.1, 3.2).

The record is what proves a consolidation changed nothing, so each of its
normalisers, its comparison and its metrics is pinned here on small inputs.
Nothing in this file renders a dashboard or runs Stata.
"""
import ast
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, ".."))
sys.path.insert(0, _REPO)

from scripts.arch import inputs, metrics, normalise, pixels, record, stata  # noqa: E402


def _model(kind, i, **attrs):
    return {"type": "object", "name": kind, "id": i, "attributes": attrs}


def _ref(i):
    return {"id": i}


# ---------------------------------------------------------------------------
# normalise: the canonical form of a document
# ---------------------------------------------------------------------------

class TestCanon:

    def _doc(self, ids=("p1", "p2", "p3"), order=(0, 1), v=3):
        a, b, c = ids
        kids = [_model("B", b, v=2, up=_ref(a)), _model("B", c, v=v)]
        return [_model("A", a, x=1, kids=[kids[k] for k in order])]

    def test_the_ids_bokeh_handed_out_do_not_matter(self):
        one = normalise.canon(self._doc())
        two = normalise.canon(self._doc(ids=("p900", "p7", "p8")))
        assert normalise.digest(one) == normalise.digest(two)

    def test_which_reference_carries_the_definition_does_not_matter(self):
        inline = [_model("A", "p1", s=_model("S", "p2", n=1), t=_ref("p2"))]
        later = [_model("A", "p1", s=_ref("p2"), t=_model("S", "p2", n=1))]
        assert normalise.digest(normalise.canon(inline)) == \
            normalise.digest(normalise.canon(later))

    def test_a_changed_value_changes_the_digest(self):
        assert normalise.digest(normalise.canon(self._doc())) != \
            normalise.digest(normalise.canon(self._doc(v=4)))

    def test_the_order_of_an_ordinary_list_matters(self):
        assert normalise.digest(normalise.canon(self._doc())) != \
            normalise.digest(normalise.canon(self._doc(order=(1, 0))))

    def test_a_list_named_unordered_is_a_bag(self):
        bag = {("A", "kids")}
        assert normalise.digest(normalise.canon(self._doc(), unordered=bag)) == \
            normalise.digest(normalise.canon(self._doc(order=(1, 0)), unordered=bag))

    def test_an_id_held_as_a_plain_value_is_a_reference(self):
        def doc(a, b):
            return [_model("A", a, target=b, kid=_model("B", b, v=1))]
        assert normalise.digest(normalise.canon(doc("p1", "p2"))) == \
            normalise.digest(normalise.canon(doc("p55", "p77")))

    def test_two_models_alike_in_everything_keep_their_count(self):
        one = [_model("A", "p1", kids=[_model("B", "p2", v=1)])]
        two = [_model("A", "p1", kids=[_model("B", "p2", v=1), _model("B", "p3", v=1)])]
        assert normalise.digest(normalise.canon(one)) != normalise.digest(normalise.canon(two))

    def test_mask_code_hides_a_callback_body_and_nothing_else(self):
        def doc(code, arg):
            return [_model("CustomJS", "p1", code=code, args={"n": arg})]
        full = [normalise.digest(normalise.canon(doc(c, 1))) for c in ("a()", "b()")]
        masked = [normalise.digest(normalise.canon(doc(c, 1), mask_code=True))
                  for c in ("a()", "b()")]
        assert full[0] != full[1] and masked[0] == masked[1]
        assert normalise.digest(normalise.canon(doc("a()", 1), mask_code=True)) != \
            normalise.digest(normalise.canon(doc("a()", 2), mask_code=True))

    def test_mask_code_hides_a_transforms_functions(self):
        # a CustomJSTransform's func and v_func are script text too: the
        # date transform's carry the page's calendar (ARCH-4 task 5a), and
        # a change to that text alone is a change of code, as a callback's
        def doc(func, arg):
            return [_model("CustomJSTransform", "p1", func=func,
                           v_func="v" + func, args={"n": arg})]
        masked = [normalise.digest(normalise.canon(doc(f, 1), mask_code=True))
                  for f in ("a()", "b()")]
        assert masked[0] == masked[1]
        assert normalise.digest(normalise.canon(doc("a()", 1))) != \
            normalise.digest(normalise.canon(doc("b()", 1)))
        assert normalise.digest(normalise.canon(doc("a()", 1), mask_code=True)) != \
            normalise.digest(normalise.canon(doc("a()", 2), mask_code=True))

    def test_a_set_is_compared_as_a_set(self):
        def doc(entries):
            return [_model("A", "p1", s={"type": "set", "entries": entries})]
        assert normalise.digest(normalise.canon(doc([1, 2, 3]))) == \
            normalise.digest(normalise.canon(doc([3, 1, 2])))

    def test_a_gzipped_buffer_is_compared_by_its_bytes(self):
        import base64
        import gzip
        raw = b"\x01\x02\x03\x04"
        one = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
        two = base64.b64encode(gzip.compress(raw, compresslevel=1, mtime=5)).decode()
        assert one != two
        assert normalise.gunzip(one) == normalise.gunzip(two) == raw.hex()
        assert normalise.gunzip("plain") == "plain"


class TestNoListIsABagByDefault:
    """Four lists were bags until dash wrote them in a fixed order (BUGS.md
    "A page lists some of its models in an order that differs from one run
    to the next"); the record now sees the order of each."""

    def test_the_default_set_is_empty(self):
        assert normalise.UNORDERED == set()

    def test_a_tool_proxys_tools_are_compared_in_order(self):
        def doc(order):
            tools = [_model("PanTool", "p2", n=1), _model("PanTool", "p3", n=2)]
            return [_model("ToolProxy", "p1", tools=[tools[k] for k in order])]
        assert normalise.digest(normalise.canon(doc((0, 1)))) != \
            normalise.digest(normalise.canon(doc((1, 0))))

    def test_a_sources_columns_are_compared_in_order(self):
        def doc(entries):
            return [_model("ColumnDataSource", "p1",
                           data={"type": "map", "entries": entries})]
        assert normalise.digest(normalise.canon(doc([["x", [1]], ["y", [2]]]))) != \
            normalise.digest(normalise.canon(doc([["y", [2]], ["x", [1]]])))

    def test_a_callbacks_list_argument_is_compared_in_order(self):
        def doc(plots):
            args = {"type": "map", "entries": [
                ["anchor", _ref("p9")], ["entries", []], ["plots", plots],
                ["nominal", 720.0], ["unit", 1.0]]}
            return [_model("CustomJS", "p1", code="x", args=args),
                    _model("Plot", "p9", n=0), _model("Plot", "p8", n=1)]
        assert normalise.digest(normalise.canon(doc([_ref("p9"), _ref("p8")]))) != \
            normalise.digest(normalise.canon(doc([_ref("p8"), _ref("p9")])))

    def test_strict_mode_ignores_a_named_bag(self, monkeypatch):
        def doc(order):
            kids = [_model("B", "p2", v=1), _model("B", "p3", v=2)]
            return [_model("A", "p1", kids=[kids[k] for k in order])]
        monkeypatch.setattr(normalise, "UNORDERED", {("A", "kids")})
        assert normalise.digest(normalise.canon(doc((0, 1)))) == \
            normalise.digest(normalise.canon(doc((1, 0))))
        monkeypatch.setenv("DASH_ARCH_STRICT", "1")
        assert normalise.digest(normalise.canon(doc((0, 1)))) != \
            normalise.digest(normalise.canon(doc((1, 0))))


class TestDiff:

    def test_it_names_the_property_whose_value_differs(self):
        a = normalise.canon([_model("A", "p1", kid=_model("B", "p2", v=3, w="x"))])
        b = normalise.canon([_model("A", "p1", kid=_model("B", "p2", v=4, w="x"))])
        assert normalise.diff(a, b) == ["B.v: 3 -> 4"]

    def test_it_says_when_a_list_holds_the_same_items_in_another_order(self):
        a = normalise.canon([_model("A", "p1", xs=[1, 2, 3])])
        b = normalise.canon([_model("A", "p1", xs=[3, 2, 1])])
        assert normalise.diff(a, b) == ["A.xs: the same 3 items in another order"]

    def test_identical_documents_give_no_line(self):
        a = normalise.canon([_model("A", "p1", xs=[1, 2, 3])])
        assert normalise.diff(a, a) == []

    def test_it_counts_models_only_one_document_holds(self):
        a = normalise.canon([_model("A", "p1", kids=[_model("B", "p2", v=1)])])
        b = normalise.canon([_model("A", "p1", kids=[_model("B", "p2", v=1),
                                                     _model("B", "p3", v=2)])])
        assert "B: 0 differing models -> 1" in normalise.diff(a, b)


class TestPageParts:

    _DOC = {"d1": {"version": "3.9.0", "roots": [_model("A", "p1001", v=1)]}}

    def test_a_json_script_block_is_taken_out_of_the_shell(self):
        html = ('<div id="a1b2c3d4-0000-4000-8000-123456789abc"></div>'
                '<script type="application/json" id="p1002">%s</script>'
                % json.dumps(self._DOC))
        roots, shell = normalise.page_parts(html)
        assert roots == [self._DOC["d1"]["roots"]]
        assert "<docs>" in shell and "p1001" not in shell and "p1002" not in shell
        assert "<uuid>" in shell

    def test_a_layout_bs_pages_script_string_is_taken_out_too(self):
        body = json.dumps(self._DOC).replace("\\", "\\\\").replace("'", "\\'")
        html = "<script>const docs_json = '%s';</script>" % body
        roots, shell = normalise.page_parts(html)
        assert roots == [self._DOC["d1"]["roots"]]
        assert shell == "<script>const docs_json = '<docs>';</script>"

    def test_a_script_hash_is_masked(self):
        html = "<meta content=\"script-src 'sha256-AbC+/12=' 'self'\">"
        assert normalise.page_parts(html)[1] == \
            "<meta content=\"script-src 'sha-<hash>' 'self'\">"

    def test_two_pages_differing_only_in_ids_have_the_same_digests(self):
        def page(i):
            doc = {"d": {"roots": [_model("A", "p%d" % i, v=1)]}}
            return ('<script type="application/json" id="p%d">%s</script>'
                    % (i + 1, json.dumps(doc)))
        assert normalise.page_digests(page(1001)) == normalise.page_digests(page(4321))


def test_hide_paths_replaces_the_longest_path_first():
    pairs = [("/a/b", "<run>"), ("/a/b/c", "<chunk>")]
    assert normalise.hide_paths("see /a/b/c/x and /a/b/y", pairs) == \
        "see <chunk>/x and <run>/y"


def test_dumps_and_digest_do_not_depend_on_key_order():
    assert normalise.dumps({"b": 1, "a": 2}) == normalise.dumps({"a": 2, "b": 1})
    assert normalise.digest({"b": 1, "a": 2}) == normalise.digest({"a": 2, "b": 1})
    assert normalise.digest("text") != normalise.digest("texu")


# ---------------------------------------------------------------------------
# record: comparing two records
# ---------------------------------------------------------------------------

class TestCompare:

    _BASE = {"e1": {"saved": {"full": "a", "nocode": "b", "notes": []},
                    "served": {"full": "c", "nocode": "d", "notes": ["n"]}}}

    def _with(self, part, key, value):
        new = json.loads(json.dumps(self._BASE))
        new["e1"][part][key] = value
        return new

    def test_identical_records_give_no_line(self):
        assert record.compare(self._BASE, json.loads(json.dumps(self._BASE))) == []

    def test_a_changed_digest_is_named(self):
        assert record.compare(self._BASE, self._with("saved", "nocode", "z")) == \
            ["e1 [saved nocode]: b -> z"]

    def test_a_changed_note_is_named(self):
        got = record.compare(self._BASE, self._with("served", "notes", ["m"]))
        assert got == ['e1 [served notes]: ["n"] -> ["m"]']

    def test_allow_code_lets_only_the_callback_bodies_differ(self):
        new = self._with("saved", "full", "z")
        assert record.compare(self._BASE, new) == ["e1 [saved full]: a -> z"]
        assert record.compare(self._BASE, new, allow=("code",)) == []
        assert record.compare(self._BASE, self._with("saved", "nocode", "z"),
                              allow=("code",)) == ["e1 [saved nocode]: b -> z"]

    def test_a_missing_part_is_named(self):
        new = json.loads(json.dumps(self._BASE))
        del new["e1"]["served"]
        assert record.compare(self._BASE, new) == ["e1 [served]: missing"]

    def test_a_subset_run_is_compared_on_what_it_holds(self):
        assert record.compare(dict(self._BASE, e2={"saved": {"full": "q"}}),
                              json.loads(json.dumps(self._BASE))) == []

    def test_steps_are_compared_one_by_one(self):
        base = {"u": {"setup_rc": 0, "steps": [{"rc": 0, "out": "a"}, {"rc": 198, "out": "b"}]}}
        new = {"u": {"setup_rc": 0, "steps": [{"rc": 0, "out": "a"}, {"rc": 111, "out": "b"}]}}
        assert record.compare(base, new) == ["u [steps 2 rc]: 198 -> 111"]


class TestStable:

    def test_a_value_two_runs_disagree_on_is_marked_and_never_compared(self):
        a = {"saved": {"full": "x", "nocode": "y"}, "steps": [{"rc": 0, "out": "1"}]}
        b = {"saved": {"full": "z", "nocode": "y"}, "steps": [{"rc": 0, "out": "2"}]}
        merged = record.stable(a, b)
        assert merged == {"saved": {"full": record.VARIES, "nocode": "y"},
                          "steps": [{"rc": 0, "out": record.VARIES}]}
        assert record.varying(merged) == ["saved full", "steps 1 out"]
        other = {"saved": {"full": "anything", "nocode": "y"},
                 "steps": [{"rc": 0, "out": "anything"}]}
        assert record.compare({"e": merged}, {"e": other}) == []
        other["saved"]["nocode"] = "changed"
        assert record.compare({"e": merged}, {"e": other}) == \
            ["e [saved nocode]: y -> changed"]

    def test_two_runs_that_agree_are_kept_whole(self):
        a = {"saved": {"full": "x"}, "notes": ["n"]}
        assert record.stable(a, json.loads(json.dumps(a))) == a
        assert record.varying(a) == []


def test_a_baseline_is_named_for_its_bokeh_version():
    assert record.baseline_path("model", "3.9.0", fix="/f") == "/f/model-bokeh3.9.json"
    assert record.baseline_path("model", "3.8.1", fix="/f") == "/f/model-bokeh3.8.json"


# ---------------------------------------------------------------------------
# inputs: the frozen entries
# ---------------------------------------------------------------------------

class TestPlaceholders:

    def test_a_path_goes_out_and_comes_back(self, tmp_path):
        repo, fix, stata_dir, other = (tmp_path / n for n in ("repo", "fix", "st", "other"))
        for d in (repo / "test", fix, stata_dir / "ado", other):
            d.mkdir(parents=True)
        spec = {"a": [str(repo / "test"), str(stata_dir / "ado")], "b": str(other),
                "c": "/no/such/path", "d": "plain"}
        ext = {}
        out = inputs.to_placeholders(spec, str(repo), str(fix), str(stata_dir), ext)
        assert out == {"a": ["{REPO}/test", "{STATA}/ado"], "b": "{FIX}/ext/e0",
                       "c": "/no/such/path", "d": "plain"}
        assert ext == {str(other): "e0"}
        back = inputs.from_placeholders(out, str(repo), str(fix), str(stata_dir))
        assert back["a"] == spec["a"] and back["b"] == str(fix / "ext" / "e0")


class TestTheFrozenInputs:

    @pytest.fixture(scope="class")
    def entries(self):
        return inputs.load()

    def test_every_entry_has_its_parts_and_its_data(self, entries):
        assert len(entries) == len({e["id"] for e in entries}) >= 900
        for e in entries:
            assert set(e) == {"id", "group", "spec", "data", "move", "js"}
            assert e["group"] in inputs.GROUPS and e["id"].startswith(e["group"] + "/")
            assert os.path.exists(os.path.join(inputs.FIX, "data", e["data"] + ".json"))
            assert (e["move"] is not None) == (e["group"] == "move")

    def test_no_entry_holds_a_machine_path(self, entries):
        text = json.dumps(entries)
        for word in ("/Users/", "/var/folders/", "/private/", "/Applications/"):
            assert word not in text

    def test_the_fast_subset_is_fixed_and_covers_every_plot_type(self, entries):
        keep = inputs.fast_subset(entries)
        assert keep == inputs.fast_subset(entries) and len(keep) == len(set(keep))
        assert 80 <= len(keep) <= 200
        by_id = {e["id"]: e for e in entries}
        alone = {p["type"] for i in keep for g in by_id[i]["spec"]["graphs"]
                 for p in g["plots"] if len(by_id[i]["spec"]["graphs"]) == 1
                 and len(g["plots"]) == 1}
        drawn_alone = {p["type"] for e in entries if len(e["spec"]["graphs"]) == 1
                       and len(e["spec"]["graphs"][0]["plots"]) == 1
                       for p in e["spec"]["graphs"][0]["plots"]}
        assert len(drawn_alone) >= 40 and drawn_alone <= alone

    def test_the_fast_subset_holds_each_feature_some_entry_uses(self, entries):
        keep = set(inputs.fast_subset(entries))
        every = set().union(*(inputs.features(e["spec"]) for e in entries
                              if e["group"] in ("corpus", "date")))
        held = set().union(*(inputs.features(e["spec"]) for e in entries if e["id"] in keep))
        assert every <= held


def test_features_names_what_a_spec_uses():
    spec = {"build_options": {"layout": "bs: 6 6", "link": "g1 g2",
                              "filter": "foreign, type(dropdown)", "filter_position": "left"},
            "kpis": [{}],
            "graphs": [{"graph_options": {"by": "foreign"}, "if_expr": "mpg > 20",
                        "plots": [{"type": "scatter", "options": {"yaxis": "2"}}]}, {}]}
    assert inputs.features(spec) == {
        "layout:bs", "link", "filter:dropdown", "filter_position", "kpi",
        "several graphs", "by", "qualifier", "yaxis"}
    assert inputs.features({"graphs": [{"plots": [{"type": "line"}]}]}) == set()


# ---------------------------------------------------------------------------
# stata: the units, the do-file and the log
# ---------------------------------------------------------------------------

class TestNeverRun:

    @pytest.mark.parametrize("cmd", [
        "dash serve, port(5006)", "dash  serve", "dash notebook on",
        "dash_setup, install", "capture noisily dash serve"])
    def test_a_command_that_serves_or_changes_the_environment(self, cmd):
        assert stata.never_run(cmd)

    @pytest.mark.parametrize("cmd", [
        "dash scatter mpg weight", "dash build, saving(app.py) server replace",
        "dash line served date", "sysuse auto, clear"])
    def test_an_ordinary_command(self, cmd):
        assert not stata.never_run(cmd)

    def test_the_do_file_writer_refuses_one(self, tmp_path):
        unit = {"id": "u1", "group": "help", "setup": [], "steps": ["dash serve"]}
        with pytest.raises(ValueError, match="must never be run"):
            stata.do_text([unit], str(tmp_path), _REPO, str(tmp_path))

    def test_no_frozen_unit_holds_one(self):
        for u in stata.load():
            for cmd in u["steps"]:
                assert not stata.never_run(cmd), (u["id"], cmd)


def test_continued_lines_are_joined_under_their_first_lines_number():
    lines = ["a ///\n", "  b ///\n", "c\n", "d\n"]
    assert stata._join_continued(lines) == [(1, "a    b  c"), (4, "d")]


def test_cert_commands_keeps_only_self_contained_dash_lines(tmp_path):
    (tmp_path / "test").mkdir()
    (tmp_path / "test" / "t.cscript").write_text(
        "capture noisily dash scatter mpg weight, name(a)\n"
        "    cap n dash line mpg  weight\n"
        "dash scatter `y' weight\n"
        "dash scatter mpg weight, saving(\"/tmp/x.html\")\n"
        "dash serve, port(5006)\n"
        "dash bar mpg weight // a note\n"
        "display \"dash scatter\"\n"
        "dash scatter mpg weight, name(a)\n", encoding="utf-8")
    assert stata.cert_commands(str(tmp_path)) == [
        "dash line mpg weight", "dash scatter mpg weight, name(a)"]


class TestTheDoFile:

    def _unit(self, **kw):
        u = {"id": "u1", "group": "cert", "setup": ["sysuse auto, clear"],
             "steps": ["dash scatter mpg weight"]}
        u.update(kw)
        return u

    def test_each_step_is_run_under_capture_between_markers(self, tmp_path):
        text = stata.do_text([self._unit()], "/chunk", "/repo", str(tmp_path))
        lines = text.splitlines()
        assert lines[0] == "version 19" and "global dash_nobrowser 1" in lines
        k = lines.index('display "##STEP u1 1"')
        assert lines[k + 1:k + 6] == [
            "capture noisily dash scatter mpg weight", "local _arch_rc = _rc",
            'display "##RC u1 1 " `_arch_rc\'', "return list",
            '_arch_after "/chunk" "u1" "1"']

    def test_a_corpus_step_is_saved_to_its_own_page(self, tmp_path):
        text = stata.do_text([self._unit(save=True)], "/chunk", "/repo", str(tmp_path))
        assert 'capture noisily dash scatter mpg weight, saving("/chunk/u1.html", replace)' \
            in text.splitlines()

    def test_units_are_chunked_and_a_do_file_unit_runs_alone(self):
        units = [self._unit(id="u%d" % k) for k in range(5)] + [self._unit(id="x", alone=True)]
        got = stata.chunks(units, size=2)
        assert [[u["id"] for u in ch] for ch in got] == \
            [["u0", "u1"], ["u2", "u3"], ["x"], ["u4"]]


_LOG = """\
. display "##UNIT u1"
##UNIT u1
. clear
. capture quietly dash clear
. capture noisily {
  2. sysuse auto, clear
(1978 automobile data)
  3. }
. display "##SETUP u1 " _rc
##SETUP u1 0
. if _rc == 0 {
. display "##STEP u1 1"
##STEP u1 1
. capture noisily dash scatter mpg weight, saving("/a/very/long/run/folder/c1/u1.html"
> , replace)
dash: dashboard saved to /run/c1/u1.html
. local _arch_rc = _rc
. display "##RC u1 1 " `_arch_rc'
##RC u1 1 0
. return list

macros:
           r(filename) : "/run/c1/u1.html"
. _arch_after "/run/c1" "u1" "1"
. display "##DONE u1 1"
##DONE u1 1
. display "##STEP u1 2"
##STEP u1 2
. capture noisily dash scatter mpg nosuchvar
variable nosuchvar not found
. local _arch_rc = _rc
. display "##RC u1 2 " `_arch_rc'
##RC u1 2 111
. return list
. _arch_after "/run/c1" "u1" "2"
. display "##DONE u1 2"
##DONE u1 2
. }
"""


class TestTheLog:

    def test_each_steps_code_output_and_results_are_read(self):
        got = stata.parse_log(_LOG)["u1"]
        assert got["setup_rc"] == 0
        one, two = got["steps"][1], got["steps"][2]
        assert (one["rc"], two["rc"]) == (0, 111)
        assert one["out"] == ["dash: dashboard saved to /run/c1/u1.html"]
        assert two["out"] == ["variable nosuchvar not found"]
        assert [ln for ln in one["r"] if ln] == \
            ["macros:", '           r(filename) : "/run/c1/u1.html"']
        assert two["r"] == []

    def test_the_harness_echo_and_its_continuation_are_left_out(self):
        out = stata.parse_log(_LOG)["u1"]["steps"][1]["out"]
        assert not [ln for ln in out if "saving(" in ln or ln.startswith(">")]

    def test_a_unit_the_log_does_not_reach_is_unreported(self):
        unit = {"id": "u2", "group": "cert", "setup": [], "steps": ["dash line mpg weight"]}
        assert stata.unit_record(unit, stata.parse_log(_LOG), "/run/c1", []) == \
            {"unreported": True}

    def test_a_units_record_hides_the_run_folder(self, tmp_path):
        unit = {"id": "u1", "group": "cert", "setup": [], "steps": ["a", "b"]}
        rec = stata.unit_record(unit, stata.parse_log(_LOG), str(tmp_path),
                                [("/run/c1", "<chunk>")])
        assert rec["steps"][0]["out"] == "dash: dashboard saved to <chunk>/u1.html"
        assert rec["steps"][1] == {"rc": 111, "out": "variable nosuchvar not found", "r": ""}


def test_run_dependent_names_are_masked():
    text = ("St12345.000007 /t/dash-501/previews/dash-preview-20261125-033706-34096-2dc1610a-q.html "
            "/t/dash-501/points-38606 /t/dash-501/run-34542-foodkvvq/link.html dash_ab12cd34.html")
    assert stata.norm_text([text], []) == (
        "<tempfile> /t/dash-<uid>/previews/dash-preview-<stamp>-q.html "
        "/t/dash-<uid>/points-<run> /t/dash-<uid>/run-<run>/link.html dash_<tmp>.html")


def test_a_printed_run_time_is_masked():
    """An example prints how long its build took; the seconds differ from
    run to run (3.00 at the baseline, 4.00 on 25nov2026)."""
    out = stata.norm_text(["Graphs: 4", "Render time:      3.00 seconds", "done"], [])
    assert out == "Graphs: 4\nRender time: <seconds> seconds\ndone"
    assert stata.norm_text(["Render time: 12 seconds elapsed"], []) == \
        "Render time: 12 seconds elapsed"


def test_a_written_app_is_recorded_as_written_only(tmp_path):
    app = tmp_path / "x.page"
    app.write_text("def make_document(doc):\n    pass\n", encoding="utf-8")
    assert stata._file_record(str(app), "/somewhere/app.py") == \
        {"app": "written", "defines_make_document": True}
    assert stata._file_record(str(tmp_path / "missing"), "a.html") is None


# ---------------------------------------------------------------------------
# pixels
# ---------------------------------------------------------------------------

def test_a_page_is_exported_at_twoways_size_or_its_default():
    units = [{"id": "a", "twoway": {"width_in": 5.5, "height_in": 4.0}},
             {"id": "b", "twoway": {"width_in": None, "height_in": None}}, {"id": "c"}]
    assert pixels.sizes_of(units) == {"a": (528, 384), "b": (720, 432), "c": (720, 432)}


def test_only_corpus_pages_of_a_run_are_exported(tmp_path):
    for name in ("c1/a.html", "c1/other.html", "c2/b.html", "c3/x.html"):
        p = tmp_path / name
        p.parent.mkdir(exist_ok=True)
        p.write_text("", encoding="utf-8")
    units = [{"id": "a", "group": "corpus"}, {"id": "b", "group": "corpus"},
             {"id": "x", "group": "examples"}]
    assert pixels.pages_of(str(tmp_path), units) == {
        "a": str(tmp_path / "c1" / "a.html"), "b": str(tmp_path / "c2" / "b.html")}


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------

def test_stata_code_lines_leave_out_blank_and_comment_lines():
    text = "* a note\n// another\n\nprogram define x\n    /* block\n    more */\n    display 1\nend\n"
    assert metrics.stata_code_lines(text) == 3


def test_python_code_lines_leave_out_comments_and_docstrings():
    text = '"""Module."""\n\n# note\nimport os\n\n\ndef f(x):\n    """Doc\n    more."""\n    return (x +\n            1)\n'
    assert metrics.python_code_lines(text) == 4


def test_program_lengths_are_counted_to_their_end():
    text = "program define _a\n    display 1\nend\n\nprogram _b, rclass\nend\nprogram drop _a\n"
    assert metrics.program_lengths(text) == {"_a": 3, "_b": 2}


_PY = '''
def helper():
    return 1


class Thing:
    def _dot_positions(self):
        return 2


def _dash_wls():
    return 3


def builder():
    """Doc."""
    lines = ["x = 1",
             "y = 2"]
    names = ["helper", "Thing", "not_a_name"]
    return lines, names


JS = """
function dash_wls(a) {
  const b = a;
  return b;
}
function dash_dot_positions(a) { return a; }
function dash_only_here(a) { return a; }
"""
'''


class TestTheSourceCounts:

    @pytest.fixture(scope="class")
    def tree(self):
        return ast.parse(_PY)

    def test_quoted_lines_count_a_functions_string_literals(self, tree):
        assert metrics.quoted_lines(tree, "builder") == 3
        assert metrics.quoted_lines(tree, "no_such") == 0

    def test_copy_list_names_are_the_module_level_names_a_function_lists(self, tree):
        assert metrics.copy_list_names(tree, funcs=("builder",)) == 2

    def test_javascript_counts_lines_functions_and_same_name_twins(self, tree):
        assert metrics.javascript(tree) == (8, 3, 2)

    def test_plot_types_are_the_mappers_map_methods(self):
        tree = ast.parse("class GlyphMapper:\n    def map_line(self): pass\n"
                         "    def map_bar(self): pass\n    def other(self): pass\n")
        assert metrics.plot_types(tree) == ["bar", "line"]


def test_plot_type_lists_count_lines_naming_three_types():
    text = ("local a line bar scatter\n// line bar scatter area\nlocal b line bar\n"
            "local c rline lines barx scatter\nlocal d tsline rarea area\n")
    assert metrics.plot_type_lists(text, ["line", "bar", "scatter", "area", "rarea",
                                          "tsline", "rline"], ("//", "*")) == 2


def test_graph_option_list_copies_counts_the_full_list_only():
    head = metrics.GRAPH_OPTION_LIST
    full = "c_local _gk_all %s ///\n    ylabel xsize ztitle ///\n    hover table\n" % head
    short = "local _sr_1 %s ylabel ///\n    yline legend\n" % head
    assert metrics.graph_option_list_copies(full + short + full) == 2
    assert metrics.graph_option_list_copies(short) == 0


def test_the_two_fold_counters_read_this_tree():
    """ARCH-2's folds: one full graph-option list; the export run written
    twice (the full run and the per-frame part, kept by ruling)."""
    with open(os.path.join(_REPO, "dash.ado"), encoding="utf-8") as fh:
        ado = fh.read()
    assert metrics.graph_option_list_copies(ado) == 1
    assert ado.count(metrics.EXPORT_RUN_MARK) == 2


def test_hand_type_lists_leave_out_what_a_table_or_a_fixture_writes():
    types = ["line", "bar", "scatter", "area"]
    text = ("local a line bar scatter\n"                      # a list by hand
            "local b line bar scatter // types: x\n"          # written from the table
            "// BEGIN tw (generated)\nlocal c line bar area\n// END tw\n"
            "local d line:1 bar:2 area:3\n"                   # a map, not a list
            "// line bar scatter\n"
            "local e line bar\n"
            'x = ("line", "bar", "area")\n'
            "y = a@line|bar|area\n")
    assert metrics.hand_type_lists(text, types, ("//", "*")) == {"lists": 3, "other": 1}
    py = ('"""line, bar and\narea are types: line bar area"""\n'
          'A = ("line", "bar", "area")\n'
          'B = {"line": 1, "bar": 2, "area": 3}\n')
    assert metrics.hand_type_lists(py, types, ("#",), python=True) == \
        {"lists": 1, "other": 1}


@pytest.mark.batch  # reads all three source files: about four seconds
def test_the_static_metrics_of_this_tree_hold_every_plan_metric():
    got = metrics.static_metrics(_REPO)
    assert set(got) >= {"code_lines", "app_text_lines", "copy_list_names",
                        "javascript_twins_by_name", "graph_option_list_copies",
                        "export_run_copies", "longest_program",
                        "longest_python_function", "plot_type_lists",
                        "plot_type_lists_by_hand", "tests"}
    assert got["plot_types"] >= 44 and got["tests"]["files"] > 100


# ---------------------------------------------------------------------------
# names: what the hand-over's table of moved names reads (ARCH-8)
# ---------------------------------------------------------------------------

def test_names_reads_definitions_and_cited_words(tmp_path, monkeypatch):
    from scripts.arch import names
    py = ('def _a_fn(x):\n    pass\nclass Mapper:\n    def map_it(self): pass\n'
          '_LIMIT_MAX = 3\nx == _NOT_A_DEF\n_JS = "function dash_go(a) {}"\n')
    assert names.definitions("dash_render_axes.py", py) == {
        "_a_fn", "Mapper", "map_it", "_LIMIT_MAX", "_JS", "dash_go"} - {"_JS"}
    assert names.definitions("dash.ado", "program define _dash_p\nprogram _q, rclass\n") == {
        "_dash_p", "_q"}
    assert names.definitions("dash_parse.mata",
                             "real scalar _dash_m(string scalar s)\n    _dash_call(s)\n") == {"_dash_m"}
    assert names.cited("uses `_dash_plot` and `dash.ado:12` but not _bare") == {
        "_dash_plot", "dash"}
    # the report: a name the plan cites that went is in table 1 with its commit
    monkeypatch.setattr(names, "defined_at", lambda ref: (
        {"_gone": ["dash.ado"], "_kept": ["dash.ado"]} if ref == "base"
        else {"_kept": ["dash.ado"]}))
    monkeypatch.setattr(names, "removed_by", lambda name, base: ("abc1234", "fold"))
    (tmp_path / "p.md").write_text("`_gone` and `_kept`\n", encoding="utf-8")
    text = names.report("base", str(tmp_path))
    assert "| `_gone` | dash.ado | p.md | `abc1234` fold |" in text
    assert "1 cited name(s) are gone; 1 cited name(s) the code still defines." in text
    assert "| `_kept`" not in text
