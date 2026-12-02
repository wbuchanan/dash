"""Small helpers that several test files held word for word (ARCH-6).

Each function here stood, with this text, in every file that now imports
it; it reads nothing of a test file but what it is given.  A helper that
one test file's tests share with other files is in that file's own
``<x>_helpers.py``."""
import os
import socket

from bokeh.models import LabelSet  # noqa: E402
from conftest import mlabel_sets  # noqa: E402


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


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()
