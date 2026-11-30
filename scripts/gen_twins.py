#!/usr/bin/env python3
"""Write the saved page's JavaScript for the rules that have one definition
(ARCH-4, .archplan/PLAN.md TR-4.3).

A rule the page recomputes after a move used to be written twice by hand,
in Python and in JavaScript.  A rule with one definition is written once,
in ``dash_render.py``, in the restricted form of ``scripts/py2js.py``,
between the comment lines

    # BEGIN one definition <id> (...)
    # END one definition <id>

and its JavaScript stands in one of the file's script constants between

    // BEGIN generated <id> (...)
    // END generated <id>

This script translates the first and writes the second.  Run with no
argument to rewrite ``dash_render.py``; ``--check`` changes nothing and
exits 1 when the file differs from what its definitions give.
``test/test_twins_generated.py`` runs the same comparison, so the
JavaScript cannot drift from the Python.

A function ``_dash_x`` of a definition is ``dash_x`` in the page.  BLOCKS
names, per id, the tables and numbers the surrounding JavaScript already
declares (``extern``: names, or Python name to JavaScript name), the
hand-written functions the definition calls (``calls``: Python name to
JavaScript name), whether the block carries the two helper functions
(``prelude``) and whether it may use exp, log, log1p and sin (``libm``:
its two languages then agree closely, not bit for bit).

To change such a rule: edit the Python between the markers, run this
script, then the function record's check (scripts/arch/jsvec.py) and the
twin test (test/test_js_twins.py).
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts import py2js  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = "dash_render.py"
PY_NOTE = ("(the page's JavaScript is generated from this text by "
           "scripts/gen_twins.py; restricted form, see scripts/py2js.py)")
JS_NOTE = ("(by scripts/gen_twins.py from the one definition in "
           "dash_render.py; edit that, not this text)")
HELPERS = {"_dash_r_div": "div", "_dash_r_fdiv": "fdiv", "_dash_r_pmod": "pmod",
           "_dash_r_itext": "itext"}

BLOCKS = {
    "dates.calendar": {"extern": ("_DASH_FMT_RANGE",), "prelude": True},
    "dates.ticks": {
        "extern": {"_DASH_TS_PARAMS": "DASH_TS_PARAMS",
                   "_DASH_TS_PER": "DASH_TS_PER", "_DASH_TS_SUB": "DASH_TS_SUB",
                   "_DASH_TS_GRIDS": "DASH_TS_GRIDS",
                   "_DASH_TS_YEARS": "DASH_TS_YEARS",
                   "_MAX_AXIS_TICKS": "DASH_TS_MAXT"},
        "calls": {"_dash_natscale_ticks": "dash_natscale"},
        "prelude": True},
    "counts.percentile": {},
    "counts.cuts": {},
    "counts.minor": {"extern": {"_MAX_AXIS_TICKS": "DASH_TS_MAXT"}},
    "counts.key": {"libm": True,
                   "calls": {"_dash_r_sorted": "dash_r_sorted",
                             "_dash_r_unique_sorted": "dash_r_unique_sorted",
                             "_dash_count_ticks": "dash_count_ticks",
                             "_dash_fmt_text": "dash_fmt_text"}},
    "formats.text": {"extern": ("_DASH_FMT_CODES", "_DASH_FMT_WIDTHS",
                                "_DASH_FMT_MONTHS", "_DASH_FMT_DAYS")},
    "fits.tdist": {"libm": True},
    "fits.helpers": {"libm": True,
                     "calls": {"_dash_count_ticks": "dash_count_ticks"}},
}

_PY = re.compile(r"^# BEGIN one definition (\S+) \([^\n]*\)\n(.*?)^# END one definition \1\n",
                 re.S | re.M)
_JS = re.compile(r"^// BEGIN generated (\S+) \([^\n]*\)\n(.*?)^// END generated \1\n",
                 re.S | re.M)


def definitions(text):
    """{id: source} of the one-definition blocks of *text*."""
    return {m.group(1): m.group(2) for m in _PY.finditer(text)}


def js_name(name):
    """A definition's function in the page: _dash_x is dash_x."""
    if not name.startswith("_dash_"):
        raise py2js.Refused("%s: a definition's function is named _dash_..."
                            % name)
    return name[1:]


def generate(block_id, source, blocks=None):
    """The JavaScript of one definition, as the lines between its markers."""
    conf = (BLOCKS if blocks is None else blocks)[block_id]
    names = dict(conf.get("calls", {}))
    names.update({n: js_name(n)
                  for n in re.findall(r"^def (\w+)\(", source, re.M)})
    js = py2js.translate(source, names, extern=conf.get("extern", ()),
                         helpers=HELPERS, libm=bool(conf.get("libm")))
    if "\\" in js or '"""' in js:
        raise py2js.Refused("%s: the JavaScript holds a backslash or a "
                            "triple quote, which a script constant would "
                            "change" % block_id)
    return (py2js.PRELUDE_JS if conf.get("prelude") else "") + js


def render(text, blocks=None):
    """*text* (dash_render.py) with every generated block written from its
    definition.  A definition with no place for its JavaScript, a place
    with no definition and an id BLOCKS does not hold are errors."""
    blocks = BLOCKS if blocks is None else blocks
    defs = definitions(text)
    places = [m.group(1) for m in _JS.finditer(text)]
    for what, have in (("definitions", sorted(defs)),
                       ("generated blocks", sorted(places))):
        if have != sorted(blocks):
            raise ValueError("gen_twins: the %s are %s, BLOCKS holds %s"
                             % (what, have, sorted(blocks)))

    def put(m):
        return "// BEGIN generated %s %s\n%s// END generated %s\n" % (
            m.group(1), JS_NOTE,
            generate(m.group(1), defs[m.group(1)], blocks), m.group(1))
    return _JS.sub(put, text)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    path = os.path.join(REPO, FILE)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    new = render(text)
    if "--check" in argv:
        if new != text:
            print("gen_twins: %s differs from what its definitions give; "
                  "run scripts/gen_twins.py" % FILE)
            return 1
        print("gen_twins: %d blocks, up to date" % len(BLOCKS))
        return 0
    if new != text:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new)
    print("gen_twins: %d blocks written" % len(BLOCKS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
