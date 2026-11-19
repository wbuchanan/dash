"""A live kernel from test/notebook_kernel.py (WP-51 TL-1, D-51-02.c): the
tier's first ``notebook_e2e`` test.

``run_notebook`` starts a kernel from the temp kernelspec ``dash-nb`` on
``.venv-notebook``'s Python, with Jupyter's and IPython's folders under the
test's temp folder: the kernel's ``sys.executable`` is ``kernel_python()``,
its ``STATATMP`` and ``IPYTHONDIR`` are under the temp folder, its
connection file is under ``<tmp>/runtime``, and nothing under
``~/Library/Jupyter/runtime`` or ``~/.ipython`` is newer than the test's
start.  It runs no Stata.  nbformat and nbclient are imported inside the
test, so that CI's notebook step (IPython alone) can collect this file.
"""
import os
import sys
import time

import pytest

pytestmark = pytest.mark.notebook_e2e

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402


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


def _text(cell):
    return "".join(o.get("text", "") for o in cell["outputs"]
                   if o.get("output_type") == "stream")


class TestALiveKernel:

    def test_it_runs_on_the_venv_and_stays_in_the_temp_folder(
            self, tmp_path, monkeypatch):
        from nbformat.v4 import new_code_cell, new_notebook
        start = time.time()
        tmp = str(tmp_path)
        made = []
        real = NK.kernel_manager

        def recording(t):
            made.append(real(t))
            return made[-1]
        monkeypatch.setattr(NK, "kernel_manager", recording)
        nb = new_notebook(cells=[
            new_code_cell("import sys, os; print(sys.executable)"),
            new_code_cell('print(os.environ["STATATMP"], '
                          'os.environ["IPYTHONDIR"])'),
        ])
        out = NK.run_notebook(nb, tmp, timeout=120, allow_errors=False)
        first, second = out.cells
        assert _text(first) == NK.kernel_python() + "\n"
        assert _text(second) == "%s/ %s\n" % (tmp, os.path.join(tmp,
                                                                "ipython"))
        assert len(made) == 1
        assert made[0].connection_file.startswith(
            os.path.join(tmp, "runtime") + os.sep)
        assert NK.opened_pages(tmp) == []
        home = os.path.expanduser("~")
        assert _newer_than(os.path.join(home, "Library", "Jupyter",
                                        "runtime"), start) == []
        assert _newer_than(os.path.join(home, ".ipython"), start) == []
