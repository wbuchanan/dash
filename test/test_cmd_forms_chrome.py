"""A command form after a filter move, read in headless Chrome (WP-54
TR-54.6, D113): the saved page counts the command's columns again over
the kept rows with the function the build ran, for every layer, and the
table follows.  Without Chrome these tests skip.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import responsive_probe  # noqa: E402
import cmd_forms_helpers as cf  # noqa: E402
from range_probe import RangeProbe  # noqa: E402
from server_layer_defects_helpers import _DF, make_spec, standalone  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME); "
                "the browser check is skipped", allow_module_level=True)

# Headless Chrome: the release tier (WP-30 D), never the batch gate.
pytestmark = pytest.mark.release

_P = dr._DASH_RP + "_"

#: Each command layer's glyph, row count and reference column, and the
#: table's row count.
_READ = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const f = all.filter(m => m.type === 'Plot' || m.type === 'Figure')[0];
 const rs = f.renderers.filter(r => r.data_source.data['%(P)sref'] !== undefined);
 return JSON.stringify({
   layers: rs.map(r => [r.glyph.type, r.data_source.get_length(),
                        Array.from(r.data_source.data['%(P)sref']),
                        Array.from(r.data_source.data['%(P)sq'])]),
   table: all.filter(m => m.type === 'DataTable').map(t => t.source.get_length())}); })()
""" % {"P": _P}

#: Choose the filter's second value (foreign == 1).
_MOVE = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const w = all.find(m => /Select|Choice|Checkbox/.test(m.type));
 if (w.type === 'CheckboxGroup' || w.type === 'CheckboxButtonGroup') w.active = [1];
 else if (w.type === 'MultiChoice' || w.type === 'MultiSelect')
   w.value = [w.options[1] instanceof Array ? w.options[1][0] : w.options[1]];
 else w.value = (w.options[2] instanceof Array ? w.options[2][0] : w.options[2]);
 return w.type; })()
"""


def test_a_filter_move_counts_every_layer_again(tmp_path):
    spec = make_spec(cf.quantile_plots(),
                     build_options={"filter": "foreign"},
                     graph_options={"legend": "off", "table": "on"})
    _figs, html, _said = standalone(tmp_path, spec)
    page = tmp_path / "q.html"
    page.write_text(html, encoding="utf-8")

    def want(frame):
        got = dr._dash_cmd_data(
            "c_quantile",
            {"mpg": frame["mpg"], dr._ROW_ID_COLUMN: range(len(frame))},
            {"var": "mpg", "rows": None})
        return got[_P + "ref"], got[_P + "q"]

    with RangeProbe(str(page)) as p:
        p.wait_settled(3)
        before = json.loads(p._eval(_READ))
        p._eval(_MOVE)
        p.wait_settled(3)
        after = json.loads(p._eval(_READ))
        errors = p.js_errors()
    assert not errors, errors
    assert [k for k, *_ in before["layers"]] == ["Scatter", "Line"]
    ref, q = want(_DF)
    for _kind, n, got_ref, got_q in before["layers"]:
        assert (n, got_ref, got_q) == (len(q), ref, q)
    kept = _DF[_DF["foreign"] == 1]
    ref, q = want(kept)
    assert 0 < len(q) < len(_DF)
    for _kind, n, got_ref, got_q in after["layers"]:
        assert (n, got_ref, got_q) == (len(q), ref, q)
    assert after["table"] == [len(q)]
