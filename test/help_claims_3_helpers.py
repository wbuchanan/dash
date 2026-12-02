"""Helpers of ``test/test_help_claims_3.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_help_claims_3`` takes
them back by name."""
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
import js_runner  # noqa: E402


def _kpi_card(name, stat="count", var="mpg"):
    return {"name": name, "stat": stat, "var": var, "fmt": "%9.0f",
            "title": name, "subtitle": "", "color": "", "bgcolor": "",
            "update": "filter", "if_expr": "", "in_expr": ""}


def _card_value(text, name):
    m = re.search(r'id="kpi_val_%s"[^>]*>([^<]*)<' % re.escape(name),
                  text or "")
    return m.group(1) if m else None


def _run_saved(args, code):
    """``(rows by source id, text by Div id)`` after *code* ran."""
    out = js_runner.JsSession([]).run_code(code, args, commit=False)
    sources, divs = {}, {}
    for mid, state in out.items():
        if "data" in state:
            cols = list(state["data"].keys())
            rows = len(state["data"][cols[0]]) if cols else 0
            sources[mid] = {"rows": rows,
                            "ids": state["data"].get(dr._ROW_ID_COLUMN)}
        elif "text" in state:
            divs[mid] = state["text"]
    return sources, divs
