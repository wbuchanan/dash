"""test_notebook_network_map.py -- WP-60: dash network and dash map in a
notebook.

A live kernel on ``.venv-notebook`` (test/notebook_kernel.py) runs the
end-to-end fixture's opening cells (pystata, the ado path, auto, the
notebook switch), then a cell with ``dash network`` and one with
``dash map, points()`` (no tiles: no test contacts a map tile service).
Each cell shows one sealed frame with the graph's title; the page inside
holds the network's nodes and links, and the map's points in Web
Mercator metres.  nbformat is imported inside the test, so that a run
without it can collect this file.
"""
import html
import math
import os
import re
import sys

import pytest

pytestmark = pytest.mark.notebook_e2e

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402
from notebook_e2e_helpers import (  # noqa: E402
    _FIXTURES, _frames, _joined, _outs, _substitute)

_OPENING = ("start", "setup", "on")
#: notshared: each cell's output holds its page whole, in a frame.
_NET = ('%%stata\n'
        'global dash_nbdisplay notshared\n'
        'generate str8 from = "r" + string(rep78)\n'
        'generate str8 to = cond(foreign, "Foreign", "Domestic")\n'
        'dash network from to if rep78 < ., title("Net inline")')
_MAP = ('%%stata\n'
        'generate double lat = mpg\n'
        'generate double lon = -weight / 50\n'
        'dash map, points(lat lon) title("Map inline")')


def _inner(out, cell):
    frame = next(
        _joined(o["data"]["text/html"]) for o in _outs(out, cell)
        if "<iframe" in _joined(o.get("data", {}).get("text/html", "")))
    return html.unescape(re.search(r'srcdoc="([^"]*)"', frame).group(1))


def test_inline(tmp_path):
    import nbformat
    from nbformat.v4 import new_code_cell
    work = os.path.realpath(str(tmp_path))
    nb = nbformat.read(os.path.join(_FIXTURES, "notebook_e2e.ipynb"),
                       as_version=4)
    nb.cells = [c for c in nb.cells
                if c.metadata.get("dash_e2e") in _OPENING]
    assert [c.metadata["dash_e2e"] for c in nb.cells] == list(_OPENING)
    for c in nb.cells:
        c.outputs, c.execution_count = [], None
    nb.cells.append(new_code_cell(_NET, metadata={"dash_e2e": "net"}))
    nb.cells.append(new_code_cell(_MAP, metadata={"dash_e2e": "map"}))
    with NK.stata_slot():
        out = NK.run_notebook(_substitute(nb, work), work, timeout=600)
    errors = [o for c in out.cells for o in c.outputs
              if o.get("output_type") == "error"]
    assert errors == []
    assert [t for _i, t in _frames(out, "net")] == ["Net inline"]
    assert [t for _i, t in _frames(out, "map")] == ["Map inline"]
    # The network's page: the seven nodes by name, and its link lines.
    net = _inner(out, "net")
    for name in ("r1", "r2", "r3", "r4", "r5", "Domestic", "Foreign"):
        assert '"%s"' % name in net, name
    assert '"name":"MultiLine"' in net
    # The map's page: no background, and the points in Web Mercator
    # metres (auto's first car: mpg 22, weight 2,930).
    mp = _inner(out, "map")
    assert '"name":"WMTSTileSource"' not in mp
    x = -2930 / 50 * math.pi * 6378137 / 180
    assert re.search(r"%d\.\d" % int(x), mp), x
    assert NK.opened_pages(work) == []
