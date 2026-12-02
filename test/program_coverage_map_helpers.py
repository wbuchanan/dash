"""Helpers of ``test/test_program_coverage_map.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_program_coverage_map`` takes
them back by name."""
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _HERE)


from common_helpers import _read  # noqa: E402,F401


def _code_lines(text):
    """``[(number, code)]`` with comments removed: ``*`` and ``//`` comment
    lines, ``/* */`` blocks, and a ``//`` tail that follows a blank (a URL's
    ``//`` follows a colon and is kept).  A ``///`` continuation is kept for
    _logical_lines to join on."""
    out = []
    in_block = False
    for n, line in enumerate(text.split("\n"), 1):
        code = line
        if in_block:
            if "*/" not in code:
                continue
            code = code.split("*/", 1)[1]
            in_block = False
        while "/*" in code:
            head, tail = code.split("/*", 1)
            if "*/" in tail:
                code = head + tail.split("*/", 1)[1]
            else:
                code = head
                in_block = True
        stripped = code.lstrip()
        if stripped.startswith("*") or (stripped.startswith("//")
                                        and not stripped.startswith("///")):
            continue
        m = re.search(r"(^|\s)//(?!/)", code)
        if m:
            code = code[:m.start()]
        if code.strip():
            out.append((n, code))
    return out


def _logical_lines(text):
    """Code lines with ``///`` continuations joined, as Stata joins them."""
    out, buf, start = [], "", None
    for n, code in _code_lines(text):
        m = re.search(r"(^|\s)///", code)
        cont = m is not None
        if cont:
            code = code[:m.start()]
        if start is None:
            start = n
        buf += " " + code.strip()
        if not cont:
            out.append((start, buf.strip()))
            buf, start = "", None
    if buf.strip():
        out.append((start, buf.strip()))
    return out
_PROGRAM = re.compile(r"^\s*program\s+(?:define\s+)?([A-Za-z_]\w*)")
_MATA_FUNC = re.compile(
    r"^(?:real|string|void|transmorphic|pointer|numeric|complex|matrix|"
    r"struct|class)\b[^(=;]*?\b([A-Za-z_]\w*)\s*\(")


def _ado_programs(text):
    """``{name: (first line, last line)}`` of every program defined."""
    lines = text.split("\n")
    code = dict(_code_lines(text))
    out = {}
    for n in sorted(code):
        m = _PROGRAM.match(code[n])
        if not m or m.group(1) in ("drop", "dir", "list"):
            continue
        end = n
        while end < len(lines) and not re.match(r"^end\s*$", lines[end - 1]):
            end += 1
        out[m.group(1)] = (n, end)
    return out


def _mata_functions(text):
    """``{name: (first line, last line)}`` of every Mata function: from its
    signature to the closing brace at the start of a line."""
    lines = text.split("\n")
    out = {}
    for i, line in enumerate(lines):
        m = _MATA_FUNC.match(line)
        if not m:
            continue
        end = i
        while end < len(lines) and not re.match(r"^\}\s*$", lines[end]):
            end += 1
        out[m.group(1)] = (i + 1, end + 1)
    return out


def _needed_and_called():
    ado = _read(os.path.join(_ROOT, "dash.ado"))
    funcs = set(_mata_functions(_read(os.path.join(_ROOT, "dash_parse.mata"))))
    needed = None
    called = set()
    for _n, code in _logical_lines(ado):
        m = re.match(r"^local\s+_needed\s+(.*)$", code)
        if m:
            needed = set(m.group(1).split())
        if "mata" not in code:
            continue
        for f in funcs:
            if re.search(r"(?<![A-Za-z0-9_])" + re.escape(f) + r"\s*\(", code):
                called.add(f)
    return needed, called, funcs
sys.path.insert(0, os.path.join(_ROOT, "scripts"))
