"""Comments that describe the code (WP-31 F5).

``map_qfitci``'s docstring described a 500-resample bootstrap where the band
is analytic, the module header narrated fpfitci's former bootstrap, and
``_dash_fold_typed``'s comment said dash always joins line types in x order
(false since WP-29 P0.1: the data's order, or x order under ``sort``).
"""
import inspect
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import dash_render as dr  # noqa: E402

_ROOT = os.path.join(os.path.dirname(__file__), "..")


from common_helpers import _repo_read as _read  # noqa: E402,F401
from common_helpers import _render_file_of  # noqa: E402


class TestComments:
    def test_qfitci_docstring(self):
        doc = inspect.getdoc(dr.GlyphMapper._fitci_qfitci)
        assert "500 resamples" not in doc
        assert "_dash_fitci_se" in doc
        assert "LinAlgError" in doc

    def test_header_no_bootstrap_narrative(self):
        # the file's head, to where its first imports end: since ARCH-7
        # the part that holds the optional scientific dependencies
        mark = "_N_BOOT_DEFAULT = "
        with open(dr.__file__, encoding="utf-8") as fh:
            src = fh.read() + _read(os.path.basename(_render_file_of(mark)))
        head = src[:src.index(mark) + len(mark)]
        assert "200-resample bootstrap" not in head
        # The resample count names the one function that still uses it.
        block = head[head.index("# Optional scientific dependencies"):
                     head.index("_N_BOOT_DEFAULT = ")]
        assert "_bootstrap_ci" in block and "LinAlgError" in block

    def test_fold_typed_comment(self):
        src = _read("dash.ado")
        assert "dash always joins line, connected, area" not in src
        i = src.index('local sort_types "line connected area tsline')
        comment = src[src.rindex("// A bare sort", 0, i):i]
        assert re.search(r"data's\s+(//\s*)?order", comment)
        assert "WP-29 P0.1" in comment
