"""Helpers of ``test/test_scheme_key_readers.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_scheme_key_readers`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)


def _span_items(fig):
    """[(model type, kind, side, location), ...] the span hook places."""
    import dash_render as dr
    cbs = {id(cb): cb for k in ("inner_width", "inner_height",
                                "outer_width", "outer_height")
           for cb in fig.js_property_callbacks.get("change:" + k, [])
           if getattr(cb, "code", None) == dr._DASH_SPAN_JS}
    assert len(cbs) <= 1
    out = []
    for cb in cbs.values():
        assert cb.args["fig"] is fig
        out += [(type(it[0]).__name__, it[1], it[2], it[3])
                for it in cb.args["items"]]
    return out
