"""Helpers of ``test/test_option_validation.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_option_validation`` takes
them back by name."""
import itertools
import json
import os
import re
import sys
import tempfile
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from conftest import make_data_json  # noqa: E402
_ADO = os.path.join(_HERE, "..", "dash.ado")
_BEGIN = "// BEGIN option-validation table (WP-15)"
_END = "// END option-validation table (WP-15)"
# option=kind[,p1[,p2[,p3]]][@type1|type2]
# The kind is any word.  It listed the kinds this file knew, so a rule of
# any other kind was never parsed and the kind check could not fail: the
# real rule `scheme=scheme' was invisible to every test here (measured
# 24sep2026: 42 rules parsed, 43 tokens in the table).
_TOKEN = re.compile(
    r"(?<![\w`'\"])([a-z][a-z0-9]*)="
    r"([a-z]+)"
    r"((?:,[^\s\"'`@]*)?)((?:@[a-z0-9|]+)?)(?![\w])")


def _ado():
    with open(_ADO, encoding="utf-8") as fh:
        return fh.read()


def _parse_rules(text):
    """``[(option, kind, (p1, p2, ...), (type, ...)), ...]`` from rule text.

    Stata comments are dropped first: the table's own header spells the
    grammar as ``option=kind[,p1...]``, which is not a rule."""
    text = re.sub(r"(?m)(^|\s)//.*$", r"\1", text)
    out = []
    for opt, kind, params, types in _TOKEN.findall(text):
        ps = tuple(params[1:].split(",")) if params else ()
        ts = tuple(types[1:].split("|")) if types else ()
        out.append((opt, kind, ps, ts))
    return out


def _table_block():
    src = _ado()
    if _BEGIN not in src or _END not in src:
        return None
    i = src.index(_BEGIN)
    return src[i:src.index(_END, i)]
_BLOCK = _table_block()
#: The parity frame in test_mode_parity has no string variable, and the
#: cases below label with one (``mlabel(make)``), so the two modes are
#: rendered here the way test_suboption_warnings._both renders them, over a
#: frame that has ``make``.
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
    "make": ["AMC Concord", "AMC Pacer", "AMC Spirit", "Buick Century",
             "Buick Electra", "Buick LeSabre", "Buick Opel", "Buick Regal",
             "Buick Riviera", "Buick Skylark"],
})
_SEQ = itertools.count()
_TMP = tempfile.mkdtemp(prefix="dash_optval_")


def _write(spec):
    tag = next(_SEQ)
    sp = os.path.join(_TMP, f"spec_{tag}.json")
    dp = os.path.join(_TMP, f"data_{tag}.json")
    with open(sp, "w") as fh:
        json.dump(spec, fh)
    data = make_data_json(_DF)
    # make_data_json marks every column numeric; real jsonio marks make as
    # a string, and the served app coerces an unmarked column to NaN.
    for key in ("variableIsString", "variableTypeIsString"):
        data["StataJSON"][key]["make"] = True
    with open(dp, "w") as fh:
        json.dump(data, fh)
    return tag, sp, dp


def _class_count(warns, value, cls):
    """How many of *warns* are twoway's class sentence for *value*."""
    return len([w for w in warns if re.fullmatch(
        r"dash(?: twoway#[0-9]+)?: named style %s not found in class %s, "
        r"default attributes used" % (re.escape(value), cls), w)])
