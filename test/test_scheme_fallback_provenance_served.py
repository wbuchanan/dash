"""The served application's tests of test_scheme_fallback_provenance.py.

Split from test_scheme_fallback_provenance.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_fallback_provenance.py.
"""
import pytest  # noqa: F401

from test_scheme_fallback_provenance import (  # noqa: F401
    _CURDOC_ATTACH, _notices_when_run, _run_app_scheme, _server_source,
    warnings)


class TestAServedAppReportsHowItWasBuilt:

    def test_an_app_built_on_a_fallback_carries_a_notice(self, tmp_path):
        """FBP-05. Measured before: zero warnings at import, provenance lost.

        This asserts the RECORD.  That the app acts on it is FBP-10, which
        runs the app: a text search for ``warn(`` here passed with the
        notice deleted (WP-24), because every generated app carries 64
        other ``warn(`` calls in the source it copies from the renderer.
        """
        source = _server_source(tmp_path, "economist", break_schemes=True)
        assert "_DASH_SCHEME_IS_FALLBACK = True" in source, (
            "the generated app does not record that it was built on the "
            "fallback scheme"
        )

    def test_the_notice_names_the_scheme_that_was_asked_for(self, tmp_path):
        """FBP-06. ``self.scheme.name`` is 's2color' whenever is_fallback is
        true, so a message built from it tells the user they got what they
        asked for. The REQUESTED name is what has to appear.

        The app must carry the requested name as its own value.  This
        asserted only that "economist" occurs somewhere in the source, which
        every generated app satisfies thirteen times over -- the copied
        SchemeParser lists the built-in names -- so it passed with the notice
        naming s2color instead (WP-24).  FBP-10 reads the notice itself.
        """
        source = _server_source(tmp_path, "economist", break_schemes=True)
        assert "_DASH_SCHEME_REQUESTED = 'economist'" in source, (
            "the app does not record the scheme that was asked for, so its "
            "notice cannot tell the user what they did not get"
        )

    def test_a_healthy_app_carries_no_notice(self, tmp_path):
        """FBP-07. The note must be silent on a working install.

        The record says so here; FBP-12 runs the app and hears nothing.
        (This also asserted that "could not be read" was absent from the
        source, a phrase the notice does not contain, so it could not fail.)
        """
        source = _server_source(tmp_path, "economist", break_schemes=False)
        assert "_DASH_SCHEME_IS_FALLBACK = False" in source

    def test_the_rebuilt_scheme_does_not_misreport_its_provenance(self,
                                                                  tmp_path):
        """FBP-08. ``_s.is_fallback = False`` was written literally.

        The scheme the app rebuilds, run, says it IS the fallback, and the
        app still draws.  This asserted only that the literal line was
        absent, which any other spelling of the same bug passes (WP-24).
        """
        from bokeh.document import Document
        source = _server_source(tmp_path, "economist", break_schemes=True)
        assert _CURDOC_ATTACH in source, "the generated app's curdoc attach moved"
        ns = {"__name__": "dash_fbp_app_rebuilt"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec(compile(source.replace(_CURDOC_ATTACH, "pass"),
                         "dash_fbp_app_rebuilt.py", "exec"), ns)
        assert ns["_DASH_SCHEME"].is_fallback is True, (
            "the app's scheme reports a healthy provenance although the "
            "build fell back"
        )
        doc = Document()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ns["make_document"](doc)
        assert doc.roots, "an app built on the fallback drew nothing"
        # The control: a healthy build's scheme says it did not fall back,
        # and is the scheme asked for.  Dropping the assignment altogether
        # passed the literal's absence (measured 24sep2026).
        healthy = _server_source(tmp_path, "economist",
                                 break_schemes=False)
        scheme, _ = _run_app_scheme(healthy)
        assert scheme.is_fallback is False
        assert scheme.name == "economist"

    def test_the_generated_app_still_parses(self, tmp_path):
        """FBP-09. A notice that breaks the app is worse than no notice.

        Parsed, and read: the provenance flag is the real assignment, with
        the value the build had, and the entry point bokeh serve calls is
        still defined -- not just any text Python accepts.
        """
        import ast
        for broken in (True, False):
            source = _server_source(tmp_path, "economist",
                                    break_schemes=broken)
            tree = ast.parse(source)
            flags = [node.value.value for node in tree.body
                     if isinstance(node, ast.Assign)
                     and [getattr(t, "id", None) for t in node.targets]
                     == ["_DASH_SCHEME_IS_FALLBACK"]
                     and isinstance(node.value, ast.Constant)]
            assert flags == [broken], flags
            assert "make_document" in {
                node.name for node in tree.body
                if isinstance(node, ast.FunctionDef)}


class TestAServedAppSaysSoWhenItRuns:

    def test_an_app_built_on_the_fallback_warns_once_when_it_runs(
            self, tmp_path):
        """FBP-10. The provenance is acted on, not merely recorded."""
        source = _server_source(tmp_path, "economist", break_schemes=True)
        notices = _notices_when_run(source, "fallback")
        assert len(notices) == 1, (
            "an app built where no .scheme file could be read raised %d "
            "fallback notice(s) when run, not one: %r" % (len(notices), notices)
        )
        assert "You asked for economist" in notices[0], (
            "the notice does not name the scheme that was asked for: %r"
            % (notices[0],)
        )

    def test_the_notice_does_not_say_the_fallback_was_asked_for(self,
                                                                tmp_path):
        """FBP-11. The fallback is named s2color, so a notice built from the
        drawn scheme's name would tell the user they got what they asked for."""
        source = _server_source(tmp_path, "economist", break_schemes=True)
        for notice in _notices_when_run(source, "fallback_name"):
            assert "You asked for s2color" not in notice, notice

    def test_a_healthy_app_says_nothing_when_it_runs(self, tmp_path):
        """FBP-12. The notice is for a broken build only."""
        source = _server_source(tmp_path, "economist", break_schemes=False)
        assert _notices_when_run(source, "healthy") == [], (
            "an app built on the real economist scheme raised the fallback "
            "notice when run"
        )
