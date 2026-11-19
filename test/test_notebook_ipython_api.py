"""The IPython surface WP-51 relies on (TL-1, D-51-02.c): the tier's first
``notebook`` test, so that make test-notebook and CI's notebook step never
run an empty tier.

The magics (51-05) register a line-and-cell magic that sees the caller's
namespace and its line unexpanded, add a cleanup input transformer, hook
``post_execute``, and display a dict of ``text/html`` and ``text/plain``
raw.  Each test takes its shell from ``notebook_kernel.isolated_shell``
(R1-6), so nothing is written under ``~/.ipython``; the last test checks
that.  IPython is imported inside the tests: a run without DASH_NOTEBOOK=1
that names this file still imports it (pytest then deselects its tests),
also where IPython is missing.  On CI, IPython is the pinned 9.7 (P4-22);
here it is /opt/anaconda3's, which strict mode's baseline holds.
"""
import os
import sys
import time

import pytest

pytestmark = pytest.mark.notebook

#: The module's start: nothing under ~/.ipython may be newer.
_START = time.time()

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel  # noqa: E402


def _newer_than(folder, since):
    """The files and folders under *folder* modified after *since*."""
    found = []
    for base, dirs, names in os.walk(folder):
        for n in dirs + names:
            p = os.path.join(base, n)
            try:
                if os.lstat(p).st_mtime > since:
                    found.append(p)
            except OSError:
                pass
    return found


@pytest.fixture
def ip(tmp_path):
    with notebook_kernel.isolated_shell(str(tmp_path)) as shell:
        yield shell


@pytest.mark.xdist_group(name="notebook-ipython-api")
class TestTheSurface:

    def test_the_ipython_release(self):
        import IPython
        assert IPython.version_info >= (8, 0)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            assert IPython.version_info[:2] == (9, 7)

    def test_the_shell_is_isolated(self, ip, tmp_path):
        from IPython.core.interactiveshell import InteractiveShell
        from IPython.paths import get_ipython_dir
        assert InteractiveShell.initialized()
        assert InteractiveShell.instance() is ip
        assert get_ipython_dir() == str(tmp_path / "ipython")
        assert ip.profile_dir.location.startswith(str(tmp_path) + os.sep)
        assert ip.history_manager.enabled is False

    def test_a_cleanup_transformer_sees_the_raw_cell(self, ip):
        seen = []

        def spy(lines):
            seen.append("".join(lines))
            return lines
        assert isinstance(ip.input_transformers_cleanup, list)
        ip.input_transformers_cleanup.append(spy)
        try:
            ip.run_cell("t51 = 1 + 1\n")
        finally:
            ip.input_transformers_cleanup.remove(spy)
        assert seen and set(seen) == {"t51 = 1 + 1\n"}
        assert ip.user_ns["t51"] == 2

    def test_post_execute_is_registered_and_unregistered(self, ip):
        seen = []

        def after():
            seen.append("post")
        ip.events.register("post_execute", after)
        ip.run_cell("pass")
        assert seen == ["post"]
        ip.events.unregister("post_execute", after)
        ip.run_cell("pass")
        assert seen == ["post"]

    def test_a_line_and_cell_magic_registers(self, ip):
        from IPython.core.magic import (Magics, line_cell_magic,
                                        magics_class, needs_local_scope,
                                        no_var_expand)

        @magics_class
        class Probe(Magics):
            @no_var_expand
            @needs_local_scope
            @line_cell_magic
            def t51probe(self, line, cell=None, local_ns=None):
                return line, cell, local_ns is not None

        assert ip.find_line_magic("t51probe") is None
        ip.register_magics(Probe)
        assert ip.find_line_magic("t51probe") is not None
        assert ip.find_cell_magic("t51probe") is not None
        ip.user_ns["t51x"] = 5
        assert ip.run_line_magic("t51probe", "$t51x") == ("$t51x", None,
                                                           True)
        assert ip.run_cell_magic("t51probe", "-a", "body\n") == (
            "-a", "body\n", True)

    def test_display_publishes_a_raw_mime_dict(self, ip):
        from IPython.display import display
        from IPython.utils.capture import capture_output
        data = {"text/html": "<b>t51</b>", "text/plain": "t51"}
        with capture_output() as cap:
            display(data, raw=True)
        assert [o.data for o in cap.outputs] == [data]
        assert cap.stdout == ""

    def test_nothing_was_written_under_the_home_ipython_folder(self):
        home = os.path.join(os.path.expanduser("~"), ".ipython")
        assert _newer_than(home, _START) == []
