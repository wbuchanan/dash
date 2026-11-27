"""The served application's tests of test_security_surface.py.

Split from test_security_surface.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_security_surface.py.
"""
import pytest  # noqa: F401

import test_security_surface as _src
from split_helpers import helpers_of
from test_security_surface import (  # noqa: F401
    _build_served_module, _sec_df, _sec_spec, _served_function_points,
    dr, re, warnings)


class TestServeBindsLoopbackByDefault(helpers_of(_src.TestServeBindsLoopbackByDefault)):
    def test_the_generated_app_binds_loopback_by_default(self, tmp_path):
        src = self._app_source(tmp_path)
        m = re.search(r"_kw = \{'address':([^}]*)\}", src)
        assert m, (
            "the address kwarg is no longer built where this looks for it, "
            "so this check would go blind"
        )
        assert "127.0.0.1" in m.group(1), (
            "the generated launcher passes no address unless one is given, "
            "so Bokeh binds every interface -- while --address's own help "
            "text says the default is loopback"
        )

    def test_an_operator_can_still_open_it_deliberately(self, tmp_path):
        """--address must still win, or the fix breaks a real deployment."""
        src = self._app_source(tmp_path)
        assert "address or '127.0.0.1'" in src, (
            "the address argument no longer overrides the default"
        )


class TestTheFunctionExpressionWhitelist(helpers_of(_src.TestTheFunctionExpressionWhitelist)):
    @pytest.mark.parametrize("expr", [
        "x.__class__", "x[0]", "lambda: x", "[c for c in (1,)]",
        "__import__('os')", "sin(*x)", "(w := x)", "f'{x}'", "'abc'", "True",
    ])
    def test_the_served_app_refuses_the_same_constructs(self, tmp_path, expr):
        """The served path is the SAME map_function, copied by source."""
        mod = _build_served_module(
            tmp_path,
            _sec_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                        "options": {}},
                       {"type": "function", "expr": expr, "options": {}}]),
            _sec_df())
        assert _served_function_points(mod) == 0, (
            f"the served app evaluated {expr!r}"
        )

    def test_nothing_executes_served(self, tmp_path):
        marker = tmp_path / "FN_SERVED"
        # Building AND importing the app runs make_document(curdoc()) once;
        # if the expression executed, the marker would exist before we look.
        mod = _build_served_module(
            tmp_path,
            _sec_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                        "options": {}},
                       {"type": "function",
                        "expr": self._ESCAPE % str(marker), "options": {}}]),
            _sec_df())
        assert _served_function_points(mod) == 0, (
            "the served app drew from the escape expression")
        assert not marker.exists(), (
            f"the served app wrote {marker} from a function expression"
        )
        # Positive control: the identical escape writes when eval'd with real
        # builtins, so the served absence is the sandbox, not an inert
        # payload.  (The served app's own two guards, whitelist and empty
        # builtins, must both fail for the marker to appear.  The whitelist
        # alone is test_the_served_app_refuses_the_same_constructs': with it
        # disabled, its comprehension and walrus cases fail -- measured
        # 24sep2026.)
        ctl = tmp_path / "FN_SERVED_CONTROL"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            eval(compile(dr._ast.parse(self._ESCAPE % str(ctl), mode="eval"),
                         "<control>", "eval"),
                 {"__builtins__": __builtins__}, {})
        assert ctl.exists(), (
            "the escape wrote nothing even with real builtins, so the served "
            "marker check proves nothing")


class TestTheIfQualifierWhitelist(helpers_of(_src.TestTheIfQualifierWhitelist)):
    def test_a_hostile_per_graph_if_does_not_execute_when_served(self, tmp_path):
        """The served app copies _dash_qualified_frame; a graph-level `if'
        with an injection must leave the dashboard intact and run nothing.

        The payload was ``__import__('pathlib').Path(m).touch() or mpg > 0``
        and the check ``assert not m.exists()``.  Measured 24sep2026:
        ``DataFrame.query(engine='python')`` refuses ``__import__`` itself
        ("'__import__' is not a supported function"), so the marker is never
        written whether the served whitelist is on or off -- the check could
        not fail.  A ``@name`` reference is what the whitelist uniquely
        stops: query resolves ``@name`` from the frame and CALLS it.  This
        now sets a sentinel in the served module and asserts the served
        ``@`` qualifier never calls it, with the whitelist bypassed as the
        control that it is the whitelist doing the stopping."""
        from bokeh.document import Document
        mod = _build_served_module(
            tmp_path,
            _sec_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                        "options": {}}],
                      if_expr="@_r5_served_if_sentinel()"),
            _sec_df())
        fired = []
        mod._r5_served_if_sentinel = lambda: fired.append(1) or True
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                doc = Document()
                mod.make_document(doc)
        finally:
            saved_sentinel = mod._r5_served_if_sentinel
            del mod._r5_served_if_sentinel
        assert not fired, "a served graph-level @ if qualifier was executed"
        # The dashboard is intact: the scatter still drew, both rows.
        from bokeh.models import ColumnDataSource
        drew = max((len(s.data.get("x", []))
                    for s in doc.select({"type": ColumnDataSource})),
                   default=0)
        assert drew == len(_sec_df()), (
            f"the refused qualifier changed the dashboard: {drew} rows drawn")
        # Positive control: bypass the served whitelist and the SAME sentinel
        # is called -- so it is the whitelist, not luck, that stopped it.
        mod._r5_served_if_sentinel = saved_sentinel
        saved_val = mod._validate_if_expr
        mod._validate_if_expr = lambda e, c: True
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                mod.make_document(Document())
        finally:
            mod._validate_if_expr = saved_val
            del mod._r5_served_if_sentinel
        assert fired, (
            "with the served whitelist bypassed the @ payload still did not "
            "run, so this proves nothing about the whitelist")


class TestAColourNeverBreaksOutOfItsRule(helpers_of(_src.TestAColourNeverBreaksOutOfItsRule)):
    _TRICKS = _src.TestAColourNeverBreaksOutOfItsRule._TRICKS

    @pytest.mark.parametrize("bad", _TRICKS)
    def test_the_served_app_returns_the_default_too(self, tmp_path, bad):
        mod = getattr(self, "_mod", None)
        if mod is None:
            mod = _build_served_module(
                tmp_path,
                _sec_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                            "options": {}}]),
                _sec_df())
            type(self)._mod = mod
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            assert mod._sanitize_css_color(bad, self._DEFAULT) == self._DEFAULT
            assert mod._resolve_kpi_color(bad, self._DEFAULT, "color") \
                == self._DEFAULT


class TestTheGeneratedAppBindsLoopbackAtRuntime:
    """``TestServeBindsLoopbackByDefault`` above pins the emitted SOURCE.  This
    pins the BEHAVIOUR: the generated app's own ``_dash_server_app()`` builds
    its Bokeh ``Server`` with ``address='127.0.0.1'`` when the operator gives
    no ``--address``, so ``dash serve`` on a laptop does not bind every
    interface.  The Server is inspected through a monkeypatched stand-in in the
    app's namespace; no server is ever started.
    """

    @staticmethod
    def _app_with_fake_server(tmp_path):
        mod = _build_served_module(
            tmp_path,
            _sec_spec([{"type": "scatter", "yvar": "y", "xvar": "x",
                        "options": {}}]),
            _sec_df())
        seen = []

        class _FakeServer:
            def __init__(self, *a, **k):
                seen.append(k)

            def start(self):
                raise AssertionError("the pin started a real server")

        mod.Server = _FakeServer
        # WP-29 P0.12a: a key installed, as dash serve's is, so a call
        # makes and announces none (test_every_server_gets_the_key_check
        # clears it to see the key made).
        mod._DASH_SERVE_TOKEN = "dashTestKey_0123456789abcdefghijklmnopqrstuvwxyz"
        return mod, seen

    def test_no_address_binds_loopback(self, tmp_path):
        mod, seen = self._app_with_fake_server(tmp_path)
        mod._dash_server_app()
        assert seen[-1].get("address") == "127.0.0.1", (
            f"the generated app bound {seen[-1].get('address')!r} with no "
            f"--address; Bokeh reads None as every interface"
        )

    def test_an_empty_address_still_binds_loopback(self, tmp_path):
        mod, seen = self._app_with_fake_server(tmp_path)
        mod._dash_server_app(address="")
        assert seen[-1].get("address") == "127.0.0.1"

    def test_an_operator_can_still_open_it_deliberately(self, tmp_path):
        mod, seen = self._app_with_fake_server(tmp_path)
        mod._dash_server_app(address="0.0.0.0")
        assert seen[-1].get("address") == "0.0.0.0", (
            "--address no longer overrides the loopback default"
        )


    def test_every_server_gets_the_key_check(self, tmp_path, monkeypatch):
        """WP-29 P0.12a: every Server the app builds carries Gate A, the
        per-launch key's provider.  Each call makes and announces a key, so
        its link folder goes under tmp_path."""
        import tempfile
        monkeypatch.delenv("DASH_SERVE_TOKEN", raising=False)
        monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
        mod, seen = self._app_with_fake_server(tmp_path)
        mod.Server.stop = lambda self: None
        for address in (None, "", "0.0.0.0"):
            mod._DASH_SERVE_TOKEN = None
            mod._dash_server_app(address=address)
            # WP-30 P1.31a: the key's provider inside the session cap's.
            assert seen[-1]["auth_provider"].__class__.__name__ == \
                "_DashCapAuth", address
