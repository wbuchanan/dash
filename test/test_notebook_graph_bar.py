"""test_notebook_graph_bar.py -- WP-52 GB-6: dash graph bar in a notebook.

A live kernel on ``.venv-notebook`` (test/notebook_kernel.py) runs the
end-to-end fixture's opening cells (pystata, the ado path, auto, the
notebook switch) and then ``dash graph bar price, over(rep78)``: the
cell shows one sealed frame with the graph's title, the page inside
holds the five bars at Stata's means, and no cell raises.  nbformat is imported
inside the test, so that a run without it can collect this file.
"""
import html
import os
import re
import sys

import pandas as pd
import pytest

pytestmark = pytest.mark.notebook_e2e

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402
import graph_shapes_helpers as gh  # noqa: E402
from notebook_e2e_helpers import (  # noqa: E402
    _FIXTURES, _frames, _joined, _outs, _substitute)

_OPENING = ("start", "setup", "on")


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
    nb.cells.append(new_code_cell(
        # notshared: the cell's output holds the page whole, in a frame.
        '%%stata\nglobal dash_nbdisplay notshared\n'
        'dash graph bar price, over(rep78) title("Bars inline")',
        metadata={"dash_e2e": "bars"}))
    with NK.stata_slot():
        out = NK.run_notebook(_substitute(nb, work), work, timeout=600)
    errors = [o for c in out.cells for o in c.outputs
              if o.get("output_type") == "error"]
    assert errors == []
    assert [t for _i, t in _frames(out, "bars")] == ["Bars inline"]
    frame = (next(
        _joined(o["data"]["text/html"]) for o in _outs(out, "bars")
        if "<iframe" in _joined(o.get("data", {}).get("text/html", ""))))
    # The page inside the frame holds the five bars at Stata's means.
    inner = html.unescape(re.search(r'srcdoc="([^"]*)"', frame).group(1))
    assert "mean of price" in inner
    path = os.path.join(work, "bars_inline.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(inner)
    figures, shapes = gh.page_shapes(path)
    assert figures == 1 and len(shapes) == 1
    df = pd.DataFrame(gh.family_samples()["data"]).dropna(subset=["rep78"])
    assert shapes[0][gh.P + "value"] == pytest.approx(
        list(df.groupby("rep78")["price"].mean()))
    assert NK.opened_pages(work) == []
