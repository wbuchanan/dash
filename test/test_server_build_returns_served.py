"""The served application's tests of test_server_build_returns.py.

Split from test_server_build_returns.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_build_returns.py.
"""
import pytest  # noqa: F401

from test_server_build_returns import (  # noqa: F401
    _run, os, spec_and_data, subprocess)


class TestBuildingDoesNotLaunch:

    def test_it_returns(self, spec_and_data):
        sp, dp, op = spec_and_data
        try:
            proc = _run(["--spec", sp, "--data", dp, "--output", op,
                         "--mode", "server"])
        except subprocess.TimeoutExpired:
            pytest.fail(
                "building a server app never returned: the renderer launched "
                "the app and waited on it, which is what blocks the Stata "
                "session forever"
            )
        assert proc.returncode == 0, proc.stderr[-2000:]

    def test_it_writes_the_file(self, spec_and_data):
        sp, dp, op = spec_and_data
        _run(["--spec", sp, "--data", dp, "--output", op, "--mode", "server"])
        assert os.path.exists(op)
        assert os.path.getsize(op) > 1000

    def test_the_file_it_writes_is_valid_python(self, spec_and_data):
        """Parsed, and the app bokeh serve expects: its entry point is
        defined."""
        import ast
        sp, dp, op = spec_and_data
        proc = _run(["--spec", sp, "--data", dp, "--output", op,
                     "--mode", "server"])
        assert proc.returncode == 0, proc.stderr[-2000:]
        with open(op, encoding="utf-8") as fh:
            tree = ast.parse(fh.read())
        assert "make_document" in {
            n.name for n in tree.body if isinstance(n, ast.FunctionDef)}

    def test_no_process_is_left_running(self, spec_and_data):
        """A build that leaves a server behind is a build that launched one.

        Matched on THIS build's app path, not on a port: a port check reads
        global machine state and would fail because of anything else
        listening, which is a flaky test rather than a strict one.
        """
        sp, dp, op = spec_and_data
        _run(["--spec", sp, "--data", dp, "--output", op, "--mode", "server"])
        found = subprocess.run(["pgrep", "-f", op], capture_output=True,
                               text=True)
        assert not found.stdout.strip(), (
            f"building left a process running for {op}: "
            f"pids {found.stdout.split()}"
        )
