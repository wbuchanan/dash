"""Helpers of ``test/test_abbreviations.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_abbreviations`` takes
them back by name."""
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _read(path):
    # dash.ado and dash.sthlp ship with the package: missing is a defect.
    assert os.path.exists(path), "%s not found" % os.path.basename(path)
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _program_body(src, name):
    """The text of `program define <name>` up to its terminating `end`."""
    m = re.search(r"^program define %s\b.*?$" % re.escape(name), src,
                  re.MULTILINE)
    if not m:
        return None
    tail = src[m.end():]
    e = re.search(r"^end\s*$", tail, re.MULTILINE)
    return tail[:e.start()] if e else tail


def _syntax_options(body):
    """
    Option declarations of the first `syntax` command in `body`, in order.

    Returns [(declared_min, full_name), ...].  Stata's rule: the capitalised
    leading run of the declared name is the minimum abbreviation; a name with
    no lowercase tail (FMT, UPDATE) or no capitals at all (name, title)
    admits no abbreviation, so its minimum is the full name.

    The run is of capital LETTERS: a digit ends it.  Measured 23sep2026 with
    the console binary (StataNow 19.5), one `syntax' per probe:

        T1title(string)          t(A) t1(A) t1t(A) t1title(A)  -> t1title
        T1title() T2title()      t(A) -> t1title,  t2(A) -> t2title
        YTITLE2(string)          ytitle(A) -> ytitle2,  yt(A) -> r(198)
        X1y(string)              x(A) x1(A) x1y(A)             -> x1y

    This helper used to count the digit into the run, which made T1title's
    minimum t1 and YTITLE2's the whole name -- the wrong rule the old
    comment in dash.ado gave for declaring T(), B(), L() and R() separately.
    """
    lines = body.split("\n")
    start = None
    for i, ln in enumerate(lines):
        if re.match(r"^\s*syntax\b", ln):
            start = i
            break
    if start is None:
        return []
    # a Stata command continues while the line ends with ///
    chunk = []
    i = start
    while i < len(lines):
        chunk.append(re.sub(r"///.*$", " ", lines[i]))
        if not lines[i].rstrip().endswith("///"):
            break
        i += 1
    decl = " ".join(chunk)
    decl = re.sub(r"^\s*syntax\b", " ", decl)

    out, depth, tok = [], 0, ""
    for ch in decl:
        if ch == "(":
            depth += 1
            if depth == 1:
                if tok:
                    out.append(tok)
                tok = ""
            continue
        if ch == ")":
            depth -= 1
            continue
        if depth > 0:
            continue                             # inside (string asis) etc.
        if ch.isalnum() or ch == "_":
            tok += ch
        else:
            if tok:
                out.append(tok)
            tok = ""
    if tok:
        out.append(tok)

    SKIP = {"syntax", "anything", "if", "in", "using", "weight", "fweight",
            "aweight", "pweight", "iweight", "varlist", "varname", "namelist"}
    res, seen = [], set()
    for t in out:
        if t in SKIP or t in seen:
            continue
        seen.add(t)
        head = re.match(r"^[A-Z]*", t).group(0)
        full = t.lower()
        mn = head.lower() if head and head.lower() != full else full
        res.append((mn, full))
    return res


def _resolves_to(abbrev, decls):
    """
    Which option Stata's `syntax` would bind `abbrev` to.

    Measured behaviour, not a guess: with
        syntax [, MLABColor(string) MLABCuts(string) ]
    the call `mlabc(red)` fills mlabcolor, and swapping the declaration order
    makes the same call fill mlabcuts.  First match in declaration order wins,
    with no error.  Strictly, the first match that is still EMPTY: measured
    23sep2026, with T1title() T2title() declared, `t1title(B) t(A)' fills
    t2title with A.  This helper answers for a spelling's first use.
    """
    for mn, full in decls:
        if full.startswith(abbrev) and len(abbrev) >= len(mn):
            return full
    return None
#: `if `: length local a' & !`: length local t' local t : copy local a` --
#: alias a folded into t, read and copied by value.  The form it replaced
#: (24sep2026), `if `"`a'"' != "" & `"`t'"' == "" local t `"`a'"'`, put the
#: user's text back on a command line, where a macro in it was expanded a
#: second time (test_json_escaping.cscript JSE-65).  Both forms are matched,
#: so a fold written the old way is still one the checks below see.
_FOLD = re.compile(
    r"""if `: length local (\w+)' & !`: length local (\w+)' """
    r"""local \2 : copy local \1\b"""
    r"""|if `"`(\w+)'"' != "" & `"`(\w+)'"' == "" local \4 `"`\3'"'""")


def _folds(body):
    """[(alias, target), ...], one per fold statement in `body', in order."""
    return [(m.group(1) or m.group(3), m.group(2) or m.group(4))
            for m in _FOLD.finditer(body)]
