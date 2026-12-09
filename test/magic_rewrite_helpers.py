"""The rewriter's fixture rows (test/fixtures/dash_magic_rewrite.tsv), read
once for the Python tests and for the truth script's block of the
graph families' lines (WP-52 DC-1)."""
import os

from dash_magic import Event

_HERE = os.path.dirname(os.path.abspath(__file__))
_TSV = os.path.join(_HERE, "fixtures", "dash_magic_rewrite.tsv")
_ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}
_HEADER = ["id", "family", "data", "parity", "input", "expected", "events"]


def _decode(s, where):
    """The TSV's escapes: \\n, \\r, \\t and \\\\ only (TR-51-03.6)."""
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "\\":
            nxt = s[i + 1:i + 2]
            if nxt not in _ESCAPES:
                raise ValueError("%s: unknown escape \\%s" % (where, nxt))
            out.append(_ESCAPES[nxt])
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _events(s):
    if s == "-":
        return ()
    out = []
    for part in s.split(";"):
        line, kind, detail = part.split(":", 2)
        out.append(Event(int(line), kind, detail))
    return tuple(out)


def _rows():
    """Every row of the TSV, decoded: dicts with the header's keys, input
    and expected as text (expected "=" is the input), events as Events."""
    with open(_TSV, encoding="utf-8", newline="") as fh:
        lines = fh.read().split("\n")
    assert lines[0].split("\t") == _HEADER, lines[0]
    rows = []
    for n, raw in enumerate(lines[1:], 2):
        if not raw:
            continue
        cols = raw.split("\t")
        assert len(cols) == len(_HEADER), (n, raw)
        r = dict(zip(_HEADER, cols))
        where = "%s line %d" % (os.path.basename(_TSV), n)
        r["input"] = _decode(r["input"], where)
        r["expected"] = (r["input"] if r["expected"] == "="
                         else _decode(r["expected"], where))
        r["events"] = _events(r["events"])
        rows.append(r)
    return rows


def family_cases(work, family="family", stem="q5208",
                 more=("untouched-2",)):
    """Write the family rows' lines for a truth cscript: a do-file
    ``<stem>_<k>.do`` in *work* for each row of the family *family* and
    for the rows *more* names -- the rewritten text of a row dash draws,
    the line as typed of a row left to Stata -- and ``<stem>_cases.txt``,
    two lines a case: the row's id, and ``bar``, ``dot`` or ``named``
    (what dash is to leave) or ``stata``.  Returns the number of cases."""
    rows = [r for r in _rows()
            if r["family"] == family or r["id"] in more]
    with open(os.path.join(work, stem + "_cases.txt"), "w",
              encoding="utf-8") as lst:
        for k, r in enumerate(rows, 1):
            text = r["expected"]
            kind = ("stata" if text == r["input"] else
                    "named" if "name(" in text else
                    "dot" if " dot " in text else "bar")
            with open(os.path.join(work, "%s_%d.do" % (stem, k)), "w",
                      encoding="utf-8") as fh:
                fh.write(text + "\n")
            lst.write("%s\n%s\n" % (r["id"], kind))
    return len(rows)
