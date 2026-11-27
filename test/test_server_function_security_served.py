"""The served application's tests of test_server_function_security.py.

Split from test_server_function_security.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_function_security.py.
"""
import pytest  # noqa: F401

import test_server_function_security as _src
from split_helpers import helpers_of
from test_server_function_security import (  # noqa: F401
    _ESCAPE, _ValidatorVerdict, _build_and_run, _spec, dr, json,
    make_data_json, warnings)


class TestAKeywordArgumentCannotExecute(helpers_of(_src.TestAKeywordArgumentCannotExecute)):
    def test_the_served_app_does_not_run_a_keyword_payload(self, tmp_path):
        marker = tmp_path / "PWN_SERVER.txt"
        expr = "sin(x, out=" + (_ESCAPE % str(marker)) + ")"
        verdict = _ValidatorVerdict()
        _build_and_run(tmp_path, expr, verdict)
        assert not marker.exists(), (
            f"`dash serve' executed arbitrary Python from a function() "
            f"expression: {marker} was written with "
            f"{marker.read_text() if marker.exists() else ''!r}"
        )
        # The marker cannot fail on its own (see _ValidatorVerdict): the
        # served validator must REFUSE the expression, and -- the positive
        # control -- the same count must see it accept a plain one.
        assert verdict.accepted == 0, (
            "the served validator accepted a keyword argument; only the "
            "evaluation failing kept the payload from running")
        control = _ValidatorVerdict()
        _build_and_run(tmp_path, "sin(x)", control)
        assert control.accepted == 1, control.accepted

    @pytest.mark.parametrize("expr", [
        "sin(x, out=1)",
        "sin(x, out=().__class__)",
        "sin(x, **{'out': 1})",
        "abs(x, out=[c for c in ().__class__.__bases__[0].__subclasses__()][0])",
        # The one keyword call that DRAWS if accepted: `out=None' is numpy's
        # own default, so the curve check below is live for it.  The four
        # above raise inside numpy and draw nothing either way (24sep2026).
        "sin(x, out=None)",
    ])
    def test_no_call_with_keywords_is_accepted(self, tmp_path, expr):
        """A keyword value is an arbitrary expression; none may be walked."""
        verdict = _ValidatorVerdict()
        doc = _build_and_run(tmp_path, expr, verdict)
        from bokeh.models import ColumnDataSource
        fn = [m for m in doc.select({"type": ColumnDataSource})
              if "x_fn" in m.data and len(m.data["x_fn"])]
        assert not fn, (
            f"{expr!r} was accepted and evaluated by the served app"
        )
        assert verdict.accepted == 0, (
            f"{expr!r} was accepted by the served validator")

    def test_the_emitted_mapper_cannot_evaluate_python(self, tmp_path):
        """Source-level guard: no Python evaluation exists to be reached.

        Flipped and renamed (WP-29 P0.6) from
        ``test_the_emitted_validator_names_keywords``, which required the
        AST whitelist's ``node.keywords`` branch.  The whitelist and its
        eval() are gone: a spec Stata wrote carries the points, and one
        without is parsed by Stata's grammar, which has no keywords, no
        attributes and no names but x and _pi.  So the mapper, the parser
        and the evaluator hold no eval( and no compile(, and the parser is
        in the app both modes run.
        """
        import inspect
        import re
        pat = re.compile(r"(?<![A-Za-z0-9_.])(eval|compile|exec)\s*\(")
        for fn in (dr.GlyphMapper.map_function, dr._stata_fn_parse,
                   dr._stata_fn_eval):
            assert not pat.search(inspect.getsource(fn)), fn.__name__
        sp = tmp_path / "s_src.json"
        dp = tmp_path / "d_src.json"
        sp.write_text(json.dumps(_spec("x")))
        dp.write_text(json.dumps(make_data_json(
            __import__("pandas").DataFrame({"x": [0.0, 1.0],
                                            "yv": [1.0, 2.0]}))))
        ap = tmp_path / "a_src.py"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(str(sp), str(dp)).build(str(ap))
        src = ap.read_text()
        assert "def _stata_fn_parse(" in src and "def _stata_fn_eval(" in src, (
            "the grammar is not part of the source the server app runs")

    # Parametrized over both formats: written in test_server_function_security.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_verdict_count_sees_an_accepted_expression = _src.TestAKeywordArgumentCannotExecute.test_the_verdict_count_sees_an_accepted_expression


class TestOrdinaryFunctionPlotsStillWork:
    """The fix must not close the option it is protecting."""

    @pytest.mark.parametrize("expr", [
        "x", "x^2", "sin(x)", "exp(-x) * cos(x)",
        # 2*_pi*x: Stata's pi (WP-29 P0.6; `2*pi*x' is r(111) in twoway).
        "log(x + 1)", "sqrt(abs(x))", "2*_pi*x",
    ])
    def test_a_plain_expression_still_draws(self, tmp_path, expr):
        doc = _build_and_run(tmp_path, expr)
        from bokeh.models import ColumnDataSource
        fn = [m for m in doc.select({"type": ColumnDataSource})
              if "x_fn" in m.data and len(m.data["x_fn"])]
        assert fn, f"{expr!r} draws nothing in server mode"
