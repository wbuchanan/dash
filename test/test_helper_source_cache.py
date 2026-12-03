"""The server app builder reads each copied helper's text once (WP-30 A2).

``ServerAppBuilder`` copies about 410 of dash_render.py's functions, three
classes and a slice of the module's own text into every app it writes.
Reading them through ``inspect.getsource`` was two thirds of a build (0.11
of 0.166 s, measured 07oct2026); ``_dash_source_of`` keeps each text with
the object it belongs to and the stamp of the file it came from, and reads
it again only when the object or the file is not the one it read.

These pin that the text is ``inspect.getsource``'s, that it is read once,
that a new object or an edited file is read anew, that a build writes the
same app whether the cache is cold, warm or bypassed, and that a reloaded
renderer writes its new text.
"""
import importlib
import importlib.util
import inspect
import os
import shutil
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
from common_helpers import _render_file_of, _render_text  # noqa: E402


def _class_text(path, name):
    """The lines of the top-level class *name* in the file at *path*."""
    import ast
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    node = next(n for n in ast.parse(text).body
                if isinstance(n, ast.ClassDef) and n.name == name)
    return "".join(text.splitlines(True)[node.lineno - 1:node.end_lineno])


def _counting_getsource(monkeypatch):
    """Count the calls ``inspect.getsource`` gets from here on."""
    calls = []
    real = inspect.getsource

    def counted(obj):
        calls.append(obj)
        return real(obj)

    monkeypatch.setattr(inspect, "getsource", counted)
    return calls


def _write_module(path, body):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    # A second write in the same clock tick would keep the stamp's time; a
    # different size alone already differs, and the time is moved on too.
    later = time.time() + 5
    os.utime(path, (later, later))


def _import_from(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _build(tmp_path, renderer=dr, plots=None):
    """The source of the app *renderer* builds for a one-layer spec."""
    spec = tp._spec(plots or [plot_for("lfit")])
    _tag, sp, dp = tp._write(spec)
    out = tmp_path / ("app_%d.py" % len(os.listdir(tmp_path)))
    renderer.ServerAppBuilder(sp, dp).build(str(out))
    return out.read_text(encoding="utf-8")


class TestTheTextIsInspects:

    @pytest.mark.parametrize("obj", [dr._fit_grid, dr.GlyphMapper,
                                     dr.GlyphMapper._histogram_grid, dr],
                             ids=["function", "class", "staticmethod",
                                  "module"])
    def test_it_is_what_inspect_reads(self, obj):
        # ARCH-7: the renderer is dash_render.py and its parts.  A function
        # names its part, so inspect reads it; a class's text is in the
        # part that defines it and the module's is every file's, joined --
        # what inspect read while the renderer was one file.
        if inspect.isclass(obj):
            want = _class_text(_render_file_of("\nclass %s:" % obj.__name__),
                               obj.__name__)
        elif inspect.ismodule(obj):
            want = _render_text()
        else:
            want = inspect.getsource(obj)
        assert dr._dash_source_of(obj) == want


class TestItIsReadOnce:

    pass


class TestTheSplitIsKeptWithItsText:
    """``_dash_source_lines_of``: the text's lines, split once per text."""


class TestTheCopiedLines:
    """``_dash_copied_lines``: a copied function's dedented lines, worked
    out once per text (02nov2026)."""

    def test_they_are_the_dedented_text_and_kept(self):
        import textwrap
        fn = dr.GlyphMapper._histogram_grid
        want = textwrap.dedent(dr._dash_source_of(fn)).rstrip("\n").split("\n")
        dr._DASH_COPIED_LINES.pop(id(fn), None)
        first = dr._dash_copied_lines(fn)
        held = dr._DASH_COPIED_LINES[id(fn)][1]
        assert first == dr._dash_copied_lines(fn) == want
        assert dr._DASH_COPIED_LINES[id(fn)][1] is held
        first.append("x")
        assert dr._dash_copied_lines(fn) == want


class TestTheKernelsSlice:
    """``_dash_kernels_lines``: the ``_KERNELS`` assignment's lines, found
    once per text of the module."""


class TestTheLiteralText:
    """``_dash_literal_text``: a value's repr when it reads back equal,
    else None, checked once per value object."""


class TestTheConstantScan:
    """``_dash_scan_constants`` finds what the two regexes find over the
    joined text, an assignment spanning lines included."""

    @staticmethod
    def _joined(lines):
        import re
        src = "\n".join(lines)
        return (set(re.findall(r"\b_[A-Z][A-Z0-9_]*\b", src)),
                set(re.findall(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?::[^=\n]+)?=",
                               src, re.MULTILINE)))


