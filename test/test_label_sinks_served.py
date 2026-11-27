"""The served application's tests of test_label_sinks.py.

Split from test_label_sinks.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_label_sinks.py.
"""
import pytest  # noqa: F401

import test_label_sinks as _src
from split_helpers import helpers_of
from test_label_sinks import (  # noqa: F401
    PAYLOADS, _TAG_RE, _bundle_allows_html, ast, built, io, tokenize)

pytestmark = pytest.mark.batch


class TestInventory(helpers_of(_src.TestInventory)):
    @pytest.mark.parametrize("pid", ["all"])
    def test_both_modes_reach_the_same_sinks(self, built, pid):
        """The served app copies the same helpers by source, so the same
        user text lands in the same places.  One difference is expected:
        the saved page alone rebuilds KPI cards in the browser (CustomJS).
        Both build date sliders for a %td filter (the served app built
        numeric ones before WP-27)."""
        std = {(c.kind, c.prop) for c in built("standalone", pid).carriers}
        srv = {(c.kind, c.prop) for c in built("served", pid).carriers}
        saved_only = {("CustomJS", "args")}
        assert std - saved_only == srv, (
            f"only saved: {sorted(std - srv)}; only served: {sorted(srv - std)}")


class TestPages(helpers_of(_src.TestPages)):
    @pytest.mark.parametrize("pid", list(PAYLOADS))
    def test_the_served_title_is_the_raw_text(self, built, pid):
        """Document.title is text: Bokeh's server template escapes it into
        <title> (``{{ title | e }}``) and BokehJS assigns document.title."""
        b = built("served", pid)
        assert b.doc.title == b.expected["dtitle"]


class TestServedSource(helpers_of(_src.TestServedSource)):
    @pytest.mark.parametrize("pid", list(PAYLOADS))
    def test_user_text_is_only_ever_inside_a_string_literal(self, built,
                                                            pid):
        """Spec and data travel base64-encoded; what the builder writes
        from them (the parsed filters) goes through repr().  So user text
        can appear in the app only inside a string literal."""
        src = built("served", pid).source
        ast.parse(src)
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if _TAG_RE.search(tok.string):
                assert tok.type == tokenize.STRING, (
                    f"user text outside a string literal: {tok.string[:120]!r}")


class TestMultiChoiceLabels(helpers_of(_src.TestMultiChoiceLabels)):
    def test_multichoice_labels_are_text(self, tmp_path):
        from test_filter_widgets_ext import _saved, _served, _served_filters
        from test_filter_widgets_ext import _spec as _fspec
        vl = {"rl": {"1": "<b>x</b>", "2": "Men's \"best\""}}
        vln = {"rep": "rl"}
        escaped = _bundle_allows_html()
        want_multi = (["&lt;b&gt;x&lt;/b&gt;", "Men's \"best\""] if escaped
                      else ["<b>x</b>", "Men's \"best\""])
        for ftype, want in (("multi", want_multi),
                            ("dropdown", ["<b>x</b>", "Men's \"best\""])):
            spec = _fspec([{"varname": "rep", "type": ftype}])
            r, _ = _saved(tmp_path, spec, vl=vl, vln=vln)
            doc = _served(tmp_path, spec, vl=vl, vln=vln)
            for w in (r.filter_widgets[0], _served_filters(doc)[0]):
                labels = [o[1] for o in w.options]
                assert labels[labels.index(want[0]):][:2] == want, (
                    ftype, labels)
