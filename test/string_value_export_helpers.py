"""Helpers of ``test/test_string_value_export.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_string_value_export`` takes
them back by name."""
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.join(_HERE, "..")
sys.path.insert(0, _ROOT)
import dash_render as dr  # noqa: E402
#: Every value test_string_values.cscript builds in Stata, and more.
ADVERSARIAL = [
    "`\"hi",                       # an unclosed compound double quote
    "\"'hi",                       # the closing pair
    "a`b",                         # a lone backtick
    "'tick",                       # a lone apostrophe
    "cost $HOME ${x} x",           # a global and a braced global
    "a\\b\\",                      # backslashes, one last
    "say \"hi\"",                  # double quotes
    "l1\r\nl2\n",                  # CR LF and LF
    "b\x01\x07\x1b\x1f\x7fe",      # control bytes
    "café 日本 \U0001F600",   # UTF-8 of two, three, four bytes
    "`c1'",                        # a local's name, which must not expand
    "`=1+1'",                      # an expression, which must not run
    "</script><script>alert(1)</script>",
    "\ttab",
    "`\"hi\"'",
    "\"},\"x\":1,{\\u0000  ",    # the JSON around it, and JS's
    "null",                        # the missing number's text
    "",
    "  x  ",
    "<!--&amp;&#60;",
    "NaN",
    "1e5",
    "﻿bom‮rlo",
    "``''\"\"",
]


class _BadText(UnicodeDecodeError):
    def __init__(self):
        super().__init__("utf-8", b"\xc8", 0, 1, "invalid continuation byte")


class FakeSfi:
    """The four sfi calls the writer makes, over columns held in Python.

    ``columns`` maps a name to its values; a string column is text, a
    numeric one numbers or None for a missing value.  ``types`` names each
    column's storage type ("str", "strL" or a numeric type).  ``bad`` holds
    (name, obs) cells whose text is not UTF-8; ``binary`` strL cells that
    hold binary data.
    """

    def __init__(self, columns, types, var_labels=None, label_names=None,
                 label_sets=None, bad=(), binary=(), bad_varlabel=(),
                 bad_labelset=()):
        self.columns, self.types = columns, types
        self.order = list(columns)
        self.var_labels = var_labels or {}
        self.label_names = label_names or {}
        self.label_sets = label_sets or {}
        self.bad, self.binary = set(bad), set(binary)
        self.bad_varlabel, self.bad_labelset = set(bad_varlabel), set(bad_labelset)
        fake = self

        class Data:
            @staticmethod
            def getObsTotal():
                return len(next(iter(fake.columns.values()))) if fake.columns else 0

            @staticmethod
            def isVarTypeString(v):
                return str(fake.types[v]).startswith("str")

            @staticmethod
            def getVarType(v):
                return fake.types[v]

            @staticmethod
            def isVarTypeStrL(v):
                return fake.types[v] == "strL"

            @staticmethod
            def getVarIndex(v):
                return fake.order.index(v)

            @staticmethod
            def get(var, missingval="default"):
                assert isinstance(var, str) and " " not in var, var
                if any(c[0] == var for c in fake.bad):
                    raise SystemError("returned a result with an exception set")
                vals = list(fake.columns[var])
                if str(fake.types[var]).startswith("str"):
                    return vals
                assert missingval is None, "missing values must come back as None"
                return vals

            @staticmethod
            def getAt(j, i):
                v = fake.order[j]
                if (v, i) in fake.bad:
                    raise _BadText()
                return fake.columns[v][i]

            @staticmethod
            def getVarLabel(v):
                if v in fake.bad_varlabel:
                    raise _BadText()
                return fake.var_labels.get(v, "")

        class ValueLabel:
            @staticmethod
            def getVarValueLabel(v):
                return fake.label_names.get(v, "")

            @staticmethod
            def getValueLabels(name):
                if name in fake.bad_labelset:
                    raise SystemError("returned a result with an exception set")
                return dict(fake.label_sets.get(name, {}))

        class StrLConnector:
            def __init__(self, v, i):
                fake.connectors += 1
                self.v, self.i = v, i

            def isBinary(self):
                return (self.v, self.i) in fake.binary

        self.globals, self.commands, self.shown = {}, [], []
        self.scalars, self.connectors = {}, 0

        class Scalar:
            @staticmethod
            def getValue(name):
                return fake.scalars[name]

        class Macro:
            @staticmethod
            def getGlobal(name):
                return fake.globals.get(name, "")

        class SFIToolkit:
            """The Stata commands the writer runs, as Stata would run them.
            A cell, variable label or label set held in ``bad*`` holds the
            text ustrfix() gives; only its direct read raises."""

            @staticmethod
            def displayln(text):
                fake.shown.append(text)

            @staticmethod
            def errprintln(text):
                # A note's channel since WP-30 P1.26a, as twoway's notes.
                fake.shown.append(text)

            @staticmethod
            def stata(cmd):
                fake.commands.append(cmd)
                m = re.fullmatch(r"quietly generate strL (\w+) = ustrfix\((\w+)\)", cmd)
                if m:
                    tmp, v = m.groups()
                    assert tmp not in fake.columns
                    fake.columns[tmp] = list(fake.columns[v])
                    fake.types[tmp] = "strL"
                    fake.order.append(tmp)
                    return
                m = re.fullmatch(r"capture drop (\w+)", cmd)
                if m:
                    fake.columns.pop(m.group(1), None)
                    fake.types.pop(m.group(1), None)
                    if m.group(1) in fake.order:
                        fake.order.remove(m.group(1))
                    return
                m = re.fullmatch(r'quietly mata: st_global\("(\w+)", '
                                 r'ustrfix\(st_varlabel\("(\w+)"\)\)\)', cmd)
                if m:
                    fake.globals[m.group(1)] = fake.var_labels.get(m.group(2), "")
                    return
                m = re.fullmatch(r"capture macro drop (\w+)", cmd)
                if m:
                    fake.globals.pop(m.group(1), None)
                    return
                m = re.fullmatch(r'quietly mata: (\w+) = \.; (\w+) = ""; '
                                 r'st_vlload\("(\w+)", \1, \2\); '
                                 r'st_vlmodify\("(\w+)", \1, ustrfix\(\2\)\)', cmd)
                if m:
                    fake.label_sets[m.group(4)] = dict(fake.label_sets[m.group(3)])
                    return
                m = re.fullmatch(r"capture label drop (\w+)", cmd)
                if m:
                    fake.label_sets.pop(m.group(1), None)
                    return
                if re.fullmatch(r"capture mata: mata drop \w+ \w+", cmd):
                    return
                # WP-31 G3c: the strL binary check, one Mata pass a variable.
                m = re.fullmatch(r'quietly mata: st_numscalar\("(\w+)", '
                                 r'min\(\(selectindex\(strpos\(st_sdata\(\., '
                                 r'"(\w+)"\), char\(0\)\) :> 0\) '
                                 r'\\ st_nobs\(\) \+ 1\)\)\)', cmd)
                if m:
                    n = len(fake.columns[m.group(2)])
                    hits = [i + 1 for i in range(n)
                            if (m.group(2), i) in fake.binary]
                    fake.scalars[m.group(1)] = float(min(hits + [n + 1]))
                    return
                m = re.fullmatch(r"capture scalar drop (\w+)", cmd)
                if m:
                    fake.scalars.pop(m.group(1), None)
                    return
                raise AssertionError("unexpected Stata command: %r" % cmd)

        self.Data, self.ValueLabel, self.StrLConnector = Data, ValueLabel, StrLConnector
        self.Macro, self.SFIToolkit, self.Scalar = Macro, SFIToolkit, Scalar


def _write(tmp_path, fake, names, fname="data.json"):
    path = str(tmp_path / fname)
    msg = dr._dash_write_stata_data(path, names, sfi=fake)
    return path, msg


def _fake_auto(values=None, strl=False):
    """rowid, a double y, a byte g with a value label and extended missing
    values, and a string s holding *values*."""
    values = list(ADVERSARIAL if values is None else values)
    n = len(values)
    g = [float(i % 3) for i in range(n)]
    g[1] = None                     # .a
    g[2] = None                     # .
    return FakeSfi(
        {"rowid": list(range(1, n + 1)), "y": [i / 3 for i in range(n)],
         "g": g, "s": values},
        {"rowid": "long", "y": "double", "g": "byte",
         "s": "strL" if strl else "str"},
        var_labels={"s": "`\"label\"' $x", "g": "Group"},
        label_names={"g": "gl"},
        label_sets={"gl": {0: "`\"zero", 1: "\"'one`", ".a": "missing `a",
                           ".z": "zz"}})
