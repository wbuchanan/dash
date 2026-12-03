"""Small helpers that several test files held word for word (ARCH-6).

Each function here stood, with this text, in every file that now imports
it; it reads nothing of a test file but what it is given.  A helper that
one test file's tests share with other files is in that file's own
``<x>_helpers.py``.

Where files held one text that read each file's own path (a fixture, a
truth file), the text is here once as a function of that path and the
file binds it: ``_truth = json_reader(_FIXTURE)``."""
import functools
import io
import json
import os
import shutil
import socket
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "scripts"))
import render_parts  # noqa: E402

from bokeh.models import LabelSet  # noqa: E402
from conftest import mlabel_sets  # noqa: E402
from dash_render import GlyphMapper  # noqa: E402
from bokeh.models import Div  # noqa: E402
from conftest import MarkerLabels  # noqa: E402


def _bars(fig):
    # Flipped (WP-42 CV-3): dash's colour key was a Legend or ColorBar;
    # twoway draws swatches beside a z axis (CV-3): the figure's key cell,
    # read as its title, ticks, level edges and side (colour_bins.KeyView).
    import colour_bins
    return colour_bins.key_views(fig)


def _between(text, start, end):
    i = text.index(start)
    j = text.index(end, i + len(start))
    return text[i:j]


def _flat(text):
    return " ".join(text.split())


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _mls_all(objs):
    objs = list(objs)
    return objs + mlabel_sets(objs)


def _mls_center(fig):
    return list(fig.center) + mlabel_sets(fig)


def _mls_select(doc):
    return list(doc.select({"type": LabelSet})) + mlabel_sets(doc)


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


#: The repository's root (this folder's parent).
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: The renderer's first file.  The renderer is this file -- the import
#: guard and the loader -- and its parts, the files dash_render_<name>.py
#: beside it, which the loader runs in one namespace (ARCH-7).
RENDER = os.path.join(ROOT, "dash_render.py")


def _render_files():
    """The renderer's files, in load order: dash_render.py, then its
    parts (scripts/render_parts.py)."""
    return render_parts.files(ROOT)


def _render_text():
    """The renderer's source: the texts of its files, joined in load
    order.  A test that looks for a text or a definition "in
    dash_render.py" looks here, whichever part holds it.  It parses; it
    does not compile (each part states its own __future__ import)."""
    return render_parts.text(ROOT)


def _render_open(binary=False):
    """``_render_text()`` as an open file, for a test that read
    dash_render.py through ``open``."""
    text = _render_text()
    return io.BytesIO(text.encode("utf-8")) if binary else io.StringIO(text)


def _render_file_of(needle):
    """The path of the one file of the renderer whose text holds
    *needle*."""
    return render_parts.holder(needle, ROOT)


def _copy_renderer(folder, name="dash_render.py"):
    """Copy the renderer's files into *folder*, its first file as *name*
    (the parts keep their names: the loader looks for them by name beside
    itself); the path of the copy's first file."""
    for path in _render_files():
        base = os.path.basename(path)
        shutil.copy2(path, os.path.join(
            str(folder), name if base == "dash_render.py" else base))
    return os.path.join(str(folder), name)


def _read(path):
    """The text of the file at *path*; for the repository's dash_render.py,
    the renderer's whole source (``_render_text``)."""
    if os.path.abspath(str(path)) == RENDER:
        return _render_text()
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _repo_read(*parts):
    """The text of a file of the repository, named from its root."""
    return _read(os.path.join(ROOT, *parts))


def _read_in(name, root=None):
    """The text of *name* under *root* (the repository's root when none)."""
    return _read(os.path.join(root or ROOT, name))


def _ado():
    """The text of ``dash.ado``."""
    return _repo_read("dash.ado")


def _help():
    """The text of ``dash.sthlp``."""
    return _repo_read("dash.sthlp")


def _differences():
    """The help's section on the differences from ``twoway``."""
    return _between(_help(), "{marker differences}", "{marker subcommands}")


def _validate_value_src():
    """``_dash_validate_value`` of ``dash.ado``."""
    import ado_reads
    # With its stages (_dash_vv_*; ARCH-2) put back in place.
    return ado_reads.inlined(_ado(), "_dash_validate_value")


def _json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def json_reader(path, *keys):
    """A function of no arguments that reads the JSON file at *path* anew
    at each call and answers what stands under *keys* in it."""
    def read():
        out = _json(path)
        for k in keys:
            out = out[k]
        return out
    return read


def json_once(path):
    """As ``json_reader``, read once and kept."""
    return functools.lru_cache(maxsize=None)(json_reader(path))


def json_fixture(path, scope="module"):
    """A fixture that hands a test the JSON file at *path*.  The file that
    binds it names the fixture: ``truth = json_fixture(_FIXTURE)``."""
    @pytest.fixture(scope=scope)
    def loaded():
        return _json(path)
    return loaded


def keyed(reader, key):
    """A function of one id: ``reader()[key][id]``."""
    def get(i):
        return reader()[key][i]
    return get


@pytest.fixture
def gm():
    """A GlyphMapper given nothing."""
    return GlyphMapper()


class _Context:
    """A stand-in used in a ``with``: it enters as itself and swallows no
    exception."""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _Calls:
    """A stand-in that keeps what was called on it in ``calls``."""

    def __init__(self):
        self.calls = []


class _ViewportCalls:
    """A probe stand-in whose ``viewport`` only records the call."""

    def viewport(self, w=None, h=None):
        self.calls.append(("viewport", w, h))


class _HttpdStub:
    """A stand-in server in ``self.httpd``, shut down when its ``with``
    ends."""

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


class _Mismatch(Exception):
    """One fixture row that differs; collected, never swallowed: the
    loop that catches it fails naming every such row."""


def _expect(ok, why):
    if not ok:
        raise _Mismatch(why)


def _mismatches(ids, check):
    """``"id: why"`` for each id whose ``check(id)`` raised _Mismatch."""
    bad = []
    for i in ids:
        try:
            check(i)
        except _Mismatch as e:
            bad.append("%s: %s" % (i, str(e).splitlines()[0] if str(e)
                                   else "differs"))
    return bad


def _labelsets(fig):
    """The marker-label sets among a figure's centre renderers."""
    return [r for r in _mls_center(fig)
            if isinstance(r, (LabelSet, MarkerLabels))]


def _div_cards(cards, doc):
    """*cards* of the text of every Div of *doc*."""
    return cards(d.text for d in doc.select({"type": Div}))
