"""twoway's older spellings, read as the options they stand for (WP-47
basic:PT-10, section 47-04).

twoway_yxview_parse.class factors symbol(), msymangle(), mlabels(),
bcolor(), bfintensity(), blwidth(), blpattern(), afcolor(),
afintensity(), bsymbol() and bmsize() onto the marker, label and area
edits of msymbol(), msangle(), mlabel(), acolor(), fintensity(),
alwidth(), alpattern(), fcolor(), bmsymbol() and barbsize(); dash named
every one in its "ignoring unsupported option(s)" note and drew the
default.  Measured in test/fixtures/alias_truth.json
(scripts/extract_alias_truth.do, graph export SVG): each alias draws its
target's picture (P1); of two options factored onto one edit the one the
class factors later is drawn whatever the typed order (P2, P3, pairs),
except mlabels(), which is mlabel()'s own full name, where the rightmost
copy is drawn; each alias is read from twoway's minimum spelling (P4); a
bad value is what the target makes of it (P5).

No pytest runs Stata: these pin the fixture, the fold's table in
dash.ado's _dash_fold_alias and its place in the pipeline, and that both
renderers draw each target on the alias's probe type.  The S04 block of
test/test_wp47_truth.cscript (Q4704-1 ..) runs the aliases through dash.
"""
import json
import os
import re
import sys

import pytest

import ado_reads

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import mode_parity_helpers as tp  # noqa: E402
from abbreviations_helpers import _program_body  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402

_ADO = os.path.join(_HERE, "..", "dash.ado")
_FIX = os.path.join(_HERE, "fixtures", "alias_truth.json")
_CATCH = os.path.join(_HERE, "fixtures", "catchall_options_truth.json")

#: The ten aliases _dash_fold_alias reads (symbol() is read by
#: _dash_fold_stat_words, WP-35 syn:SD-20c).
_ALIASES = ("msymangle", "mlabels", "bcolor", "bfintensity", "blwidth",
            "blpattern", "afcolor", "afintensity", "bsymbol", "bmsize")


from common_helpers import _read  # noqa: E402,F401
from common_helpers import json_reader  # noqa: E402,F401


_truth = json_reader(_FIX)


def _rows():
    """_dash_fold_alias's table: alias -> (minimum, target, yields), from
    its `local _fa_rows' line (alias:minimum:target:yields, the options
    the alias gives way to joined by '+', '-' for none, 'rightmost' for
    the typed order)."""
    body = _program_body(_read(_ADO), "_dash_fold_alias")
    assert body is not None, "_dash_fold_alias is not defined"
    m = re.search(r'^\s*local _fa_rows "([^"]*)"', body, re.M)
    assert m, "_dash_fold_alias has no _fa_rows table"
    out = {}
    for row in m.group(1).split():
        al, mn, tg, yl = row.split(":")
        out[al] = (mn, tg, () if yl == "-" else tuple(yl.split("+")))
    return out


class TestTheFixture:
    def test_meta(self):
        d = _truth()
        assert sorted(d["_meta"]) == ["born_date", "dash_commit", "extracted",
                                      "method", "source", "stata_version"]
        assert d["_meta"]["source"] == "scripts/extract_alias_truth.do"

    @pytest.mark.parametrize("alias", ("symbol",) + _ALIASES)
    def test_each_alias_draws_its_target(self, alias):
        e = _truth()[alias]
        assert e["P1"]["rc"] == 0
        assert e["P1"]["same_as_target"] is True
        assert e["P1"]["same_as_target_w"] is True
        assert e["P1"]["differs_from_base"] is True

    def test_on_the_other_types_too(self):
        for o in _truth()["others"]:
            assert o["rc"] == 0 and o["same_as_target"] is True, o


class TestTheFold:


    @pytest.mark.parametrize("alias", ("symbol",) + _ALIASES)
    def test_not_named(self, alias):
        """dash's note (catchall_options_truth.json, re-measured) no
        longer names a folded alias, and bmsize() off the arrows without a
        back symbol stays named (twoway draws nothing different with it).
        Flipped (WP-47 basic:PT-11): bsymbol() was named as bmsymbol(),
        which was wrong once 47-05 draws the back marker it asks for."""
        with open(_CATCH, encoding="utf-8") as fh:
            c = json.load(fh)
        noted = c["probes"][alias]["noted"]
        want = {"bmsize": ["bmsize"]}.get(alias, [])
        assert noted == want, (alias, noted)
        if not want:
            assert alias not in c["options"]


# What _dash_fold_typed writes for a bar's area options (af_fill).
_ON_BAR = {"acolor": "color", "alwidth": "lwidth", "alpattern": "lpattern"}


def _profile(mode, plot):
    spec = tp._spec([plot])
    if mode == "saved":
        r, _w = tp._standalone(spec)
        models = list(r._last_layout_root.references())
    else:
        doc, _w = tp._served(spec)
        models = [m for root in doc.roots for m in root.references()]
    figs = [m for m in models if type(m).__name__.lower() == "figure"]
    assert figs
    labels = sorted(str(getattr(m.text, "field", m.text)) for m in models
                    if type(m).__name__ == "LabelSet")
    return tp._figure_profile(figs[0]), labels


def _ptype(cmd):
    return cmd.split()[0]


@pytest.mark.parametrize("mode", ("saved", "served"))
@pytest.mark.parametrize("alias", tuple(a for a in _ALIASES if a != "bsymbol"))
def test_alias_draws_its_target(mode, alias):
    """The option the fold writes for each alias is one both renderers
    draw on the alias's probe type: its picture is not the plain one, as
    twoway's is not (P1 differs_from_base).  bsymbol() is bmsymbol(),
    drawn by 47-05."""
    e = _truth()[alias]
    tg = _rows()[alias][1]
    assert tg == e["target"]
    t = _ptype(e["command"])
    base = {"msymbol": "T"} if alias == "msymangle" else {}
    key = _ON_BAR.get(tg, tg) if t == "bar" else tg
    o = dict(base)
    o[key] = e["v"]
    if alias == "mlabels":
        o[key] = "price"  # a column of the test data
    assert _profile(mode, plot_for(t, o)) != _profile(mode, plot_for(t, base))


